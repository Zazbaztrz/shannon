"""Does the everyday Mac things: sound, videos, scrolling, windows, typing, files, notes, timers and reading aloud.

controls.py works out what you meant. This does it, with ordinary Mac commands or a key press in the app in front.
Rules it keeps, whatever you say:
- No letter keys on trading or banking pages, and no typing into Terminal, trading apps, password managers or password boxes.
- Enter is never pressed on a checkout page, or where it would send a message to someone.
- Nothing is deleted or bought, and the computer is never shut down.
"""

import html
import os
import re
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import buttons
import controls
import hud
import links
import scripts
import sounds
import spotify
from hud import tell

KEPT = globals()  # these survive when Shannon picks up new versions of its files
SPEAKING = KEPT.get("SPEAKING")  # the voice reading aloud right now
TIMERS = KEPT.get("TIMERS", [])  # (when it goes off, what it's for, the timer)
PAUSED = KEPT.get("PAUSED", [])  # (seconds left, what it's for, how long it was set for)
AWAKE = KEPT.get("AWAKE", {})  # {"pid": the Mac's own caffeinate, "until": when it stops, or None}
ALSO_AWAKE = KEPT.get("ALSO_AWAKE", set())  # other caffeinates of Shannon's own, for a price it's watching
TYPED = KEPT.get("TYPED", 0.0)  # when Shannon last typed for you, so "scratch that" can undo it
DICTATING = KEPT.get("DICTATING", False)
HOLDING = KEPT.get("HOLDING", False)  # True while you hold the talk key
LET_GO = KEPT.get("LET_GO", 0.0)  # when you last let go of it. 0 once Shannon has done what you said
CAME_UP = KEPT.get("CAME_UP", {})  # {"Claude": "asking"}: what brought an app up last time, when opening it didn't
CAME_FROM = KEPT.get("CAME_FROM", "")  # the app you asked Claude something from, when Shannon left you in Claude
QUITTING = False
GLIDING = 0.0  # when the slow scrolling started, or 0
PACE = KEPT.get("PACE", 24)  # how many dots it moves a second. A line of text is about 24
HOME = Path.home()

VIDEO_SITES = re.compile(r"(?:youtube|netflix|hulu|disneyplus|vimeo|twitch|max|primevideo|peacocktv|paramountplus)\.(?:com|tv)")
BROWSERS = ("Safari", "Google Chrome", "Arc", "Firefox", "Microsoft Edge", "Brave Browser")
PAYING = re.compile(r"check-?out|payment|/pay\b|/buy\b|/cart|billing|place-?order|/order/|purchase|/spc/", re.I)
CHATS = re.compile(r"messages|mobilesms|slack|discord|whatsapp|telegram|signal|teams|messenger|facetime|\bmail\b|com\.apple\.mail|outlook|spark|superhuman|zoom", re.I)
CHAT_PAGES = re.compile(r"web\.whatsapp|messenger\.com|instagram\.com/direct|discord\.com|slack\.com|mail\.google|outlook\.(?:live|office)|messages\.google|(?:twitter|x)\.com/(?:messages|compose)|linkedin\.com/messaging|facebook\.com/messages|reddit\.com/chat", re.I)


def run(code, *words):
    """Runs AppleScript without complaining. Returns (worked, what it said, what went wrong)."""
    return scripts.run(code, *words)


def script(code, *words):
    """Runs AppleScript. Returns (worked, what it said)."""
    worked, said, complaint = run(code, *words)
    if not worked and re.search(r"not allowed|not authori[sz]ed|-1743|-25211|-1719|assistive", complaint):
        if re.search(r"-1743|Apple events", complaint):
            tell("Your Mac blocked that. In System Settings > Privacy & Security > Automation, switch on what's under Terminal, then try again.", 9)
        else:
            tell(f"Your Mac blocked that. {buttons.how_to_allow('To let me do it')}", 9)
    elif not worked:
        tell(f"That didn't work: {complaint[-160:]}")
    return worked, said


FRONT = """
set theName to ""
set theID to ""
set theURL to ""
set theTitle to ""
set theNumber to 0
tell application "System Events"
    set p to first process whose frontmost is true
    set theName to name of p
    set theNumber to unix id of p
    try
        set theID to bundle identifier of p
    end try
end tell
if theID is "com.apple.Safari" then
    try
        with timeout of 4 seconds
            tell application "Safari" to set theURL to URL of current tab of front window
            tell application "Safari" to set theTitle to name of current tab of front window
        end timeout
    on error number why
        if why is -1712 then set theURL to "busy"
    end try
else if theID is in {"com.google.Chrome", "com.microsoft.edgemac", "com.brave.Browser", "company.thebrowser.Browser"} then
    try
        set theURL to run script "tell application id \\"" & theID & "\\" to return URL of active tab of front window"
        set theTitle to run script "tell application id \\"" & theID & "\\" to return title of active tab of front window"
    end try
else if theID is "com.apple.finder" then
    try
        tell application "System Events" to set theTitle to name of front window of p
    end try
end if
set sep to character id 9
return theName & sep & theID & sep & theURL & sep & theNumber & sep & theTitle
"""


def front():
    """What's in front of you: {"name": "Safari", "app": "com.apple.Safari", "page": "https://...", "title": "NVDA 187.54", "pid": "501"}."""
    name, app, page, pid, title = (run(FRONT)[1].split("\t", 4) + ["", "", "", "", ""])[:5]
    place = {"name": name, "app": app or name, "page": "" if page in ("missing value", "busy") else page, "pid": pid if pid.isdigit() else "", "title": "" if title == "missing value" else title}
    return {**place, "stuck": True} if page == "busy" else place  # a menu is open in it, or a page hangs


# ---------------------------------------------------------------- the clipboard


def copied():
    """Everything on the clipboard, pictures and files included, so Shannon can put it back."""
    try:
        from AppKit import NSPasteboard, NSPasteboardItem

        kept = []
        for item in NSPasteboard.generalPasteboard().pasteboardItems() or []:
            same = NSPasteboardItem.alloc().init()
            for kind in item.types():
                data = item.dataForType_(kind)
                if data is not None:
                    same.setData_forType_(data, kind)
            kept.append(same)
        return kept
    except Exception:
        import pyperclip

        return pyperclip.paste() or ""


def secret_copied():
    """True when a password manager marked what you copied as secret."""
    try:
        from AppKit import NSPasteboard

        return any("concealed" in str(kind).lower() for kind in NSPasteboard.generalPasteboard().types() or [])
    except Exception:
        return False


def put_back(kept):
    import pyperclip

    if isinstance(kept, str):
        pyperclip.copy(kept)
        return
    from AppKit import NSPasteboard

    board = NSPasteboard.generalPasteboard()
    board.clearContents()
    if kept:
        board.writeObjects_(kept)


def paste(words):
    """Puts words at the cursor, then gives you back what you had copied."""
    import pyperclip

    kept = copied()
    pyperclip.copy(words)
    worked = press("v", "command")
    time.sleep(0.35)
    put_back(kept)
    return worked


def selection():
    """The words you have highlighted, or ""."""
    import pyperclip

    kept = copied()
    pyperclip.copy("")
    press("c", "command")
    words = ""
    for _ in range(6):
        time.sleep(0.08)
        words = pyperclip.paste() or ""
        if words:
            break
    put_back(kept)
    return words.strip()


# ---------------------------------------------------------------- pressing keys

CODES = {"page down": 121, "page up": 116, "home": 115, "end": 119, "escape": 53, "enter": 36, "tab": 48, "space": 49, "down": 125, "up": 126, "left": 123, "right": 124, "delete": 51, "brighter": 144, "dimmer": 145}


def your_turn():
    """True while you're talking, and until Shannon has done what you said. Slow work in the background waits for that."""
    return HOLDING or time.time() - LET_GO < 8


def called_away():
    """True when you want something else already: you're holding the key, or, in free flow, you've said the next thing."""
    return bool(HOLDING) or any(not waiting.empty() for waiting in SAID_NEXT)


def wait_for_your_hand(limit=20):
    """Holds off while you're holding the talk key. Pressing V with Option down isn't a paste."""
    start = time.time()
    while HOLDING and time.time() - start < limit:
        time.sleep(0.03)


STILL_SLIDING = [0.0]  # until when something's sliding in or out of full screen. A key pressed in the meantime gets lost


def press(key, *held, times=1):
    """press("r", "command") or press("page down", times=3)."""
    wait_for_your_hand()
    if STILL_SLIDING[0] > time.time():
        time.sleep(min(STILL_SLIDING[0] - time.time(), 2))
    held = "" if not held else " using " + (f"{held[0]} down" if len(held) == 1 else "{" + ", ".join(f"{h} down" for h in held) + "}")
    one = f"key code {CODES[key]}" if key in CODES else 'keystroke "' + key.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if times == 1:
        return script(f'tell application "System Events" to {one}{held}')[0]
    return script(f'tell application "System Events"\nrepeat {int(times)} times\n{one}{held}\ndelay 0.04\nend repeat\nend tell')[0]


def media_key(name):
    """The play, next and previous keys on your keyboard. They reach whatever is playing, in any app."""
    from pynput.keyboard import Controller, Key

    Controller().tap({"play": Key.media_play_pause, "next": Key.media_next, "previous": Key.media_previous}[name])
    return True


def typing_in(place):
    """(the kind of box your cursor is in, True if it's a password box)."""
    try:
        return buttons.typing_in(buttons.program(place["pid"], place["name"])) if place["pid"] else ("", False)
    except Exception:  # the Mac won't say, so go by the page alone
        return "", False


def private(place):
    """Why Shannon stays out of here, or "" if it's fine."""
    if place.get("stuck"):  # there's no telling which page it is
        return f"{place['name']} isn't answering right now, so I left it alone. If a menu is open in it, press Escape."
    if controls.NO_TYPING.search(place["app"]) or controls.NO_TYPING.search(place["name"]):
        return f"I don't type or press things in {place['name']}. That one's yours."
    if place["page"] and links.hands_off(place["page"]):
        return "I don't type or press things on trading or banking pages. That one's yours."
    return ""


def safe_to_type(place, pressing_enter=False):
    """Says why not, and returns False, anywhere a stray key could cost you something."""
    why = private(place)
    if not why and typing_in(place)[1]:
        why = "That's a password box, so type that one yourself."
    if not why and pressing_enter and (PAYING.search(place["page"]) or place["name"] in BROWSERS and not place["page"]):
        why = "This could be a checkout page, so pressing Enter is yours to do."
    if not why and pressing_enter and (CHATS.search(place["app"]) or CHATS.search(place["name"]) or CHAT_PAGES.search(place["page"])):
        why = "That would send it, so press Return yourself when it looks right."
    if why:
        tell(why)
    return not why


def to_browser():
    """Brings a browser to the front if it isn't already. Returns what's in front."""
    place = front()
    if place["name"] not in BROWSERS:
        scripts.command(["open", "-a", "Safari"], capture_output=True)
        time.sleep(0.3)
        place = front()
    return place


# ---------------------------------------------------------------- sound and video


def volume(what):
    how, amount = what
    if how == "mute":
        tell("Muted." if amount else "Sound's back on.")
        return script(f"set volume output muted {'true' if amount else 'false'}")[0]
    if how == "by":
        now = run("output volume of (get volume settings)")[1]
        if not now.isdigit():
            tell("This speaker sets its own volume, so I can't change it from here.")
            return False
        amount = max(0, min(100, int(now) + amount))
    tell(f"Volume {int(amount)}%")
    return script(f"set volume output volume {int(amount)}\nset volume output muted false")[0]


HELD_AT = 0.0  # when Shannon last paused a video, or 0 after playing one


def already(place, what):
    """True when YouTube is already doing that, going by the player's own buttons. The keys only flip things, so "pause" twice would play it again. False too when Shannon can't tell."""
    if "youtube.com/watch" not in place["page"] or not place["pid"] or not buttons.allowed():
        return False
    try:
        found = buttons.in_the_player(buttons.program(place["pid"], place["name"]), buttons.PLAYS if what in ("pause", "play") else buttons.CAPTIONS)
    except Exception:
        return False
    if not found:
        return False
    if what in ("pause", "play"):  # the button says what it would do
        return (found[0][1].lower() == "pause") == (what == "play")
    return found[1] is not None and found[1] == what


def media(what):
    global HELD_AT
    place = front()
    page = place["page"]
    if place["name"] == "Safari" and (VIDEO_SITES.search(page) or controls.SHORTS.search(page)) and typing_in(place)[0] not in buttons.FIELDS:
        if what == "skip":  # an ad if there is one, otherwise the video
            app = buttons.program(place["pid"], place["name"]) if buttons.allowed() else None
            ad = app and "youtube.com/watch" in page and buttons.best(buttons.things(app), "skip", "ad")
            if ad:
                tell("Skipping the ad.")
                return buttons.press(ad)
        if controls.SHORTS.search(page) and what in ("next", "skip", "previous"):
            return press("up" if what == "previous" else "down")
        if what in ("pause", "play"):
            again, HELD_AT = what == "pause" and time.time() - HELD_AT < 1800, time.time() if what == "pause" else 0.0
            if (again or what == "play") and already(place, what):  # looking takes a moment, and a pause should be instant
                tell("It's already paused." if what == "pause" else "It's already playing.")
                return True
            return press("k" if "youtube.com/watch" in page else "space")
        if "youtube.com" in page:
            return press("P" if what == "previous" else "N", "shift")
    return media_key({"pause": "play", "play": "play", "skip": "next"}.get(what, what))


SOUND_ON = re.compile(r"com\.apple\.audio\.\S*\.context\.preventuseridlesleep", re.I)  # the Mac notes this while anything is playing out loud


def making_sound():
    """True while something's playing, in any app or tab."""
    return bool(SOUND_ON.search(scripts.command(["pmset", "-g", "assertions"], capture_output=True, text=True).stdout or ""))


def quiet(what=None):
    """"Stop": pauses whatever's playing. The play key would start something if nothing was, so it looks first."""
    if making_sound():
        return media("pause")
    tell("Nothing's playing right now.")
    return True


def video(what):
    import videos

    how, amount = what
    place = front()
    if how == "newest":  # from anywhere
        return videos.do_newest(amount)
    if how in videos.DOES:
        if place["name"] == "Safari" and (videos.A_VIDEO.search(place["page"]) or how == "corner" and "youtube.com" in place["page"]):
            return videos.DOES[how](amount)
        tell("That one works with a YouTube video up.")
        return False
    if place["name"] != "Safari" or not VIDEO_SITES.search(place["page"]):
        if how == "full screen":
            return press("f", "control", "command")
        if how == "restart":
            return media_key("previous")
        tell("That one works on a video page, like YouTube.")
        return False
    if typing_in(place)[0] in buttons.FIELDS:
        press("escape")
    youtube = "youtube.com" in place["page"]
    if how == "skip":
        size = abs(amount)
        worked = True
        if youtube and size >= 10:
            worked = press("l" if amount > 0 else "j", times=min(size // 10, 180))
            size %= 10
        if size >= 5 or not youtube:
            worked = press("right" if amount > 0 else "left", times=max(1, min(round(size / (5 if youtube else 10)), 90))) and worked
        return worked
    if how == "full screen":
        done = press("f") if amount else press("escape")
        STILL_SLIDING[0] = time.time() + 1.3
        return done
    if how == "restart":
        return press("0") if youtube else press("left", times=60)
    if how == "speed":
        return press(">" if amount > 0 else "<", times=abs(amount)) if youtube else False
    if how == "rate":  # down to the slowest, then up a quarter at a time
        return press("<", times=7) and press(">", times=round((amount - 0.25) * 4)) if youtube else False
    if how == "captions" and amount is not None and already(place, amount):
        tell(f"Captions are already {'on' if amount else 'off'}.")
        return True
    return press({"captions": "c", "theater": "t"}[how])


# ---------------------------------------------------------------- moving around

WINDOW_SPOT = """
tell application "System Events" to tell (first process whose frontmost is true)
    set spot to position of window 1
    set room to size of window 1
end tell
return ((item 1 of spot) as text) & " " & (item 2 of spot) & " " & (item 1 of room) & " " & (item 2 of room)
"""


def scroll_slowly(way):
    """Keeps turning the wheel a little at a time until you press the key, move the mouse, or three minutes pass."""
    global GLIDING
    import Quartz
    from pynput.mouse import Controller

    spot = [int(n) for n in re.findall(r"-?\d+", run(WINDOW_SPOT)[1])]
    if len(spot) != 4:
        return False
    wait_for_your_hand()
    mouse = Controller()
    before, GLIDING = mouse.position, time.time()
    mine = GLIDING
    mouse.position = (spot[0] + spot[2] / 2, spot[1] + spot[3] * 0.6)
    resting = mouse.position
    tell("Scrolling slowly. Tap the key or move the mouse to stop.")

    def glide():
        while GLIDING == mine and not HOLDING and time.time() - mine < 180:
            at = mouse.position
            if abs(at[0] - resting[0]) + abs(at[1] - resting[1]) > 40:
                return
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, Quartz.CGEventCreateScrollWheelEvent(None, Quartz.kCGScrollEventUnitPixel, 1, 1 if way == "up" else -1))
            time.sleep(1 / PACE)
        mouse.position = before

    threading.Thread(target=glide, daemon=True).start()
    return True


def scroll(what):
    """Turns the wheel over the middle of the window you're in, then puts the pointer back."""
    global GLIDING, PACE
    way, amount = what
    GLIDING = 0.0
    if amount in ("faster", "slower"):  # after "scroll slowly"
        PACE = max(6, min(150, PACE * (1.6 if amount == "faster" else 0.6)))
        amount = "slowly"
    if amount == "stop":
        return True
    if front()["name"] == "Terminal":  # that's Shannon's own window
        to_browser()
    if amount == "slowly":
        return scroll_slowly(way)
    spot = [int(n) for n in re.findall(r"-?\d+", run(WINDOW_SPOT)[1])]
    if len(spot) != 4 or spot[3] < 80:
        return press("end" if way == "down" else "home") if amount == "end" else press(f"page {way}", times=max(1, min(int(amount), 20)))
    from pynput.mouse import Controller

    wait_for_your_hand()
    mouse = Controller()
    before = mouse.position
    mouse.position = (spot[0] + spot[2] / 2, spot[1] + spot[3] * 0.6)
    time.sleep(0.05)
    turns = 30 if amount == "end" else 12
    far = 90_000 if amount == "end" else amount * spot[3] * 0.8
    for _ in range(turns):
        mouse.scroll(0, (1 if way == "up" else -1) * max(1, round(far / turns / 10)))  # each step is 10 pixels
        time.sleep(0.012)
    time.sleep(0.04)
    mouse.position = before
    return True


CLOSE_OTHERS = """
tell application "Safari"
    set w to front window
    set keep to index of current tab of w
    set many to count of tabs of w
    repeat with i from many to 1 by -1
        if i is not keep then close tab i of w
    end repeat
    return many - 1
end tell
"""


def on_the_map(name, times=1, seconds=5):
    """Presses one of Google Maps' own buttons, by its exact name, once the map has come up. False if it doesn't."""
    place, stop = front(), time.time() + seconds
    app = buttons.program(int(place["pid"]), place["name"]) if place["pid"] and buttons.allowed() else None
    while app:
        button = next((thing for thing in buttons.things(app) if thing.role == "AXButton" and thing.name.lower() == name), None)
        if button:
            return all([buttons.press(button) and (time.sleep(0.25) or True) for _ in range(times)])
        if time.time() > stop:
            return False
        time.sleep(0.4)
    return False


def zoom_the_map(what):
    """On Google Maps, zooming is its own button. The keys would only make the words on the page bigger."""
    return on_the_map("zoom in" if "zoom in" in what else "zoom out", 3 if "a lot" in what else 1)


def map_view(which):
    """Google Maps from above, from the street, or the regular map again."""
    if which == "street":
        import map_view as maps
        import safari

        stop = time.time() + 4
        while time.time() < stop:  # a search for one place turns into that place's page after a moment
            seen = maps.from_the_street(front()["page"])
            if seen:
                return safari.open_page(seen)
            time.sleep(0.4)
        tell("Open one of the places first, then say \u201cstreet view\u201d.")
        return False
    above = which == "satellite"
    if not on_the_map("layers" if above else "map"):
        tell("The map isn't ready yet. Say that again in a second.")
        return False
    tell("That's from above. Say \u201cregular map\u201d to go back." if above else "Back to the regular map.")
    return True


def browser(what):
    if what.startswith("zoom") and "google.com/maps" in front()["page"] and zoom_the_map(what):
        return True
    if what == "close others":
        worked, said, _ = run(CLOSE_OTHERS)
        tell(f"Closed the other {said.strip()} tab{'' if said.strip() == '1' else 's'}." if worked and said.strip() not in ("", "0") else "This is the only tab." if worked else "I couldn't close them.")
        return worked
    if what == "duplicate":
        import safari  # it needs this file too

        tab = safari.front_tab()
        return bool(tab and tab["address"]) and safari.open_page(tab["address"], new_tab=True)
    if what == "copy link":
        place = to_browser()
        if not place["page"]:
            tell("Open the page in Safari and I'll copy its link.")
            return False
        import pyperclip

        pyperclip.copy(place["page"])
        tell(f"Copied {place['page'][:80]}")
        return True
    if what == "copy title":
        import safari

        to_browser()
        tab = safari.front_tab()
        if not (tab and tab.get("title")):
            tell("Open the page in Safari and I'll copy its title.")
            return False
        import pyperclip

        pyperclip.copy(tab["title"])
        tell(f"Copied \u201c{tab['title'][:80]}\u201d")
        return True
    place = to_browser()
    if what == "reload" and "tradingview.com/chart" in place["page"]:
        import safari

        tab = safari.front_tab()
        again = safari.same_chart(tab) if tab else ""
        if again:
            return safari.go_to(tab, again)
    if what == "reader" and place["name"] == "Safari":
        return reader_view(place)
    much = 3 if what.endswith("a lot") else 1
    what = what.replace(" a lot", "")
    key, *held = {"reader": ("r", "command", "shift"), "reload": ("r", "command"), "back": ("[", "command"), "forward": ("]", "command"), "reopen": ("t", "command", "shift"), "new tab": ("t", "command"), "new window": ("n", "command"), "private window": ("n", "command", "shift"), "bookmark": ("d", "command"), "reading list": ("d", "command", "shift"), "history": ("y", "command"), "bookmarks": ("b", "command", "option"), "show reading list": ("2", "command", "control"), "address bar": ("l", "command"), "stop": (".", "command"), "favorites bar": ("b", "command", "shift"), "zoom in": ("=", "command"), "zoom out": ("-", "command"), "zoom reset": ("0", "command")}[what]
    return press(key, *held, times=much)


def reader_view(place):
    """Safari's reader view, on or off. Its menu says Hide Reader while it's up, and only an article has one."""

    def in_the_menu():
        return " ".join(item.name for item in buttons.menus(buttons.program(int(place["pid"]), place["name"]), only="View") if "Reader" in item.name)

    before = in_the_menu()
    if not press("r", "command", "shift"):
        return False
    if "Show" not in before:
        return True
    stop = time.time() + 2.5
    while time.time() < stop:
        time.sleep(0.25)
        if "Hide" in in_the_menu():
            tell("Just the words. Say \"reader view\" to go back.")
            return True
    tell("This page has no reader view. That's for articles.")
    return False


def as_written(words, page):
    """The words as this page has them: "gum" on a page about gamma was gamma, misheard."""
    said, size = sounds.sounds(words), len(words.split())
    if words.lower() in page.lower() or len(said) < 3 or size > 3:
        return words
    terms = re.findall(r"[\w'&.\-]+", page)[:9000]
    there = {" ".join(terms[i : i + size]).strip(".-'") for i in range(len(terms) - size + 1)}
    near = [(sounds.distance(said, sounds.sounds(term), 0.4 * len(said)) / max(len(said), len(sounds.sounds(term))), term) for term in there if abs(len(term) - len(words)) <= 3 and len(sounds.sounds(term)) >= 3]
    away, term = min(near, default=(1, ""))
    return term if away <= 0.25 else words


def find(words):
    place = to_browser()
    if private(place):
        tell(private(place))
        return False
    if not words:
        tell("What should I find? Say \"type\" and the word.")
        return press("f", "command")
    if place["name"] == "Safari":
        words = as_written(words, run('tell application "Safari" to return text of current tab of front window')[1])
    tell(f"Finding \"{words}\" on this page")
    return press("f", "command") and (time.sleep(0.25) or paste(words))


def key(name):
    place = front()
    if name == "escape" and place.get("stuck"):  # that's what closes the menu it's stuck on
        return press("escape")
    if not safe_to_type(place, pressing_enter=name == "enter" or name[0] == "enter"):
        return False
    if name == "hide others":  # by name, so they can come back
        worked, shown = script(OTHERS_AWAY)
        if worked:
            PUT_AWAY[:] = [one for one in shown.strip().splitlines() if one]
            return True
    if name in ("enter", "escape", "tab", "space", "down", "up"):
        return press(name)
    if name in ("new line", "new paragraph"):
        chatting = CHATS.search(place["app"]) or CHAT_PAGES.search(place["page"]) or controls.CLAUDE_APP.search(place["app"])
        return press("enter", *(["shift"] if chatting else []), times=1 if name == "new line" else 2)
    if isinstance(name, tuple):  # ("delete word", 3)
        name, many = name
        if name == "delete letter" and "docs.google.com" not in place["page"] and typing_in(place)[0] not in buttons.FIELDS:  # in a list of messages or files, Delete would delete one
            tell("Click where you're writing first, and I'll do that.")
            return False
        if name in CODES:  # "press down three times"
            return press(name, times=many)
        if name in ("undo", "redo"):
            return press("z", *(("command",) if name == "undo" else ("command", "shift")), times=many)
        way = {"select word": ("left", "option", "shift"), "delete word": ("delete", "option"), "select letter": ("left", "shift"), "delete letter": ("delete",)}[name]
        return press(*way, times=many)
    moves = {
        "right": [("right",)], "left": [("left",)], "line end": [("right", "command")], "line start": [("left", "command")], "text end": [("down", "command")], "text start": [("up", "command")], "delete word": [("delete", "option")],
        "select line": [("left", "command"), ("right", "command", "shift")], "delete line": [("right", "command"), ("delete", "command")], "select paragraph": [("up", "option"), ("down", "option", "shift")], "delete paragraph": [("up", "option"), ("down", "option", "shift"), ("delete",)],
        "new folder": [("n", "command", "shift")], "record screen": [("5", "command", "shift")], "stop recording": [("escape", "command", "control")], "paste plain": [("v", "command", "option", "shift")],
        "italic": [("i", "command")], "underline": [("u", "command")], "hide others": [("h", "command", "option")], "new": [("n", "command")], "hidden files": [(".", "command", "shift")], "force quit": [("escape", "command", "option")],
        "docs bullets": [("8", "command", "shift")], "docs numbers": [("7", "command", "shift")], "docs checklist": [("9", "command", "shift")], "docs heading": [("1", "command", "option")], "docs subheading": [("2", "command", "option")], "docs normal": [("0", "command", "option")], "docs center": [("e", "command", "shift")],
    }
    if name in moves:
        return all([press(*way) for way in moves[name]])
    letter, *held = {"copy": ("c", "command"), "cut": ("x", "command"), "paste": ("v", "command"), "undo": ("z", "command"), "redo": ("z", "command", "shift"), "select all": ("a", "command"), "save": ("s", "command"), "print": ("p", "command"), "bold": ("b", "command")}[name]
    return press(letter, *held)


def with_lines(words):
    """"new line" and "new paragraph" inside what you say become real ones."""
    return re.sub(r"[\s,.]*\bnew line\b[\s,.]*", "\n", re.sub(r"[\s,.]*\bnew paragraph\b[\s,.]*", "\n\n", words, flags=re.I), flags=re.I)


def type_words(words):
    global TYPED
    if not safe_to_type(front()):
        return False
    words = with_lines(words)
    TYPED = time.time()
    tell(f"Typed: {words[:80]}")
    return paste(words)


def scratch(_=None):
    """Undoes what Shannon just typed, if it was in the last two minutes."""
    global TYPED
    if time.time() - TYPED > 120 or not safe_to_type(front()):
        return False
    TYPED = 0
    tell("Took that back out.")
    return press("z", "command")


def dictation(on):
    global DICTATING
    DICTATING = on
    tell('Dictation is on. Everything you say is typed at the cursor until you say "stop dictation".' if on else "Dictation is off.")
    return True


# ---------------------------------------------------------------- apps and windows


def quit_app(name):
    name = name or front()["name"]  # "quit this app"
    if name in ("Terminal", "iTerm", "Finder"):
        tell(f"Shannon runs in {name}, so I'll leave it open. Say \"stop listening\" to turn me off." if name != "Finder" else "Finder always stays open.")
        return False
    tell(f"Quitting {name}")
    return script('on run argv\nset n to item 1 of argv\nif application n is running then tell application n to quit\nend run', name)[0]


PUT_AWAY = []  # what "hide everything", "hide this" or "minimize this" put away, so "bring it back" knows
MOVED = KEPT.get("MOVED", [])  # where windows were before she moved them, the latest last: [[("Safari", [left, top, width, height])], ...]
SHOW_AGAIN = """
on run argv
    tell application "System Events"
        repeat with oneName in argv
            try
                set visible of process (oneName as text) to true
            end try
        end repeat
    end tell
end run
"""
ALL_BACK = """
set hiddenOnes to {}
tell application "System Events"
    try
        set hiddenOnes to name of every process whose visible is false and background only is false
    end try
    set visible of (every process whose visible is false and background only is false) to true
end tell
set AppleScript's text item delimiters to linefeed
return hiddenOnes as text
"""
OTHERS_AWAY = """
set shown to {}
tell application "System Events"
    try
        set shown to name of every process whose visible is true and frontmost is false and background only is false
    end try
    set visible of (every process whose visible is true and frontmost is false and background only is false) to false
end tell
set AppleScript's text item delimiters to linefeed
return shown as text
"""
UN_MINIMIZE = """
tell application "System Events" to tell (first process whose frontmost is true)
    repeat with oneWindow in windows
        if value of attribute "AXMinimized" of oneWindow is true then
            set value of attribute "AXMinimized" of oneWindow to false
            exit repeat
        end if
    end repeat
end tell
"""


def bring_back(_):
    """Shows what Shannon last put out of the way."""
    away, PUT_AWAY[:] = PUT_AWAY[:], []
    if not away:
        worked, shown = script(ALL_BACK)
        return bool(worked and shown.strip()) or last_app(None)
    if len(away) > 1:
        return script(SHOW_AGAIN, *away)[0]
    worked = any(scripts.command(["open", flag, away[0]], capture_output=True).returncode == 0 for flag in ("-b", "-a"))
    if worked:
        time.sleep(0.3)
        run(UN_MINIMIZE)  # opening an app leaves a minimized window where it is when another one is showing
    return worked


def hide(name):
    PUT_AWAY[:] = [name or controls.FRONT["app"]] if name or controls.FRONT["app"] else []
    if not name:
        return press("h", "command")
    return script('on run argv\ntell application "System Events" to set visible of process (item 1 of argv) to false\nend run', name)[0]


def screen_space():
    """The part of the screen windows can use: (left, top, width, height)."""
    try:
        from AppKit import NSScreen

        whole, room = NSScreen.screens()[0].frame(), NSScreen.screens()[0].visibleFrame()
        return int(room.origin.x), int(whole.size.height - room.origin.y - room.size.height), int(room.size.width), int(room.size.height)
    except Exception:
        return 0, 25, 1440, 850


PLACE = """
on run argv
    set leftEdge to (item 2 of argv) as integer
    set topEdge to (item 3 of argv) as integer
    set newWidth to (item 4 of argv) as integer
    set newHeight to (item 5 of argv) as integer
    tell application "System Events"
        if (item 1 of argv) is "" then
            set p to first process whose frontmost is true
        else
            set p to process (item 1 of argv)
        end if
        tell p
            set position of window 1 to {leftEdge, topEdge}
            set size of window 1 to {newWidth, newHeight}
            set position of window 1 to {leftEdge, topEdge}
        end tell
    end tell
end run
"""


def number_of(name):
    """The number your Mac gave an app, or 0 if nothing's open under that name."""
    name = name.replace('"', "")
    found = run(f'tell application "System Events" to if exists process "{name}" then return unix id of process "{name}"')[1].strip()
    return int(found) if found.isdigit() else 0


def is_up(name, seen=True):
    """True when it's the app you're in. With seen, also that one of its windows is showing, if it has any."""
    here = front()
    if links.likeness(name, here["name"]) <= 0.6 or not seen:
        return links.likeness(name, here["name"]) > 0.6
    try:
        return not here["pid"] or buttons.showing(here["pid"]) is not None or buttons.window(buttons.program(here["pid"], here["name"]))[0] is None
    except Exception:
        return True


def goes_away(name, seconds):
    """Waits until an app has quit. False if it's still open after that, like when it's asking whether to save."""
    until = time.time() + seconds
    while number_of(name):
        if time.time() > until:
            return False
        time.sleep(0.2)
    return True


def comes_up(name, seconds, seen):
    until = time.time() + seconds
    while not is_up(name, seen):
        if time.time() > until:
            return False
        time.sleep(0.1)
    return True


def ask_to_come_up(name, number):
    """Asks the app and its window themselves, the way VoiceOver does."""
    from ApplicationServices import AXUIElementPerformAction, AXUIElementSetAttributeValue

    app = buttons.program(number, name)
    AXUIElementSetAttributeValue(app, "AXFrontmost", True)
    main = buttons.window(app)[0]
    if main:
        AXUIElementPerformAction(main, "AXRaise")
    return True


def press_in_the_dock(name, number):
    """Presses its picture in the Dock, like you would. None if it doesn't have one."""
    from ApplicationServices import AXUIElementPerformAction

    there = next((one for one in buttons.walk(buttons.program(number_of("Dock"), "Dock"), most=300) if one.role == "AXDockItem" and one.title.lower() == name.lower()), None)
    return AXUIElementPerformAction(there.element, "AXPress") == 0 if there else None


def open_up(name, limit):
    """Asks your Mac to open an app. False if there's no such app. A big one can take ten seconds the first time, and there's no need to wait for that."""
    asked = subprocess.Popen(["open", "-a", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        return asked.wait(limit) == 0
    except subprocess.TimeoutExpired:
        return True


def bring_up(name, seen=True):
    """Opens an app, or brings it forward, and makes sure you're in it. None if there's no such app, and False if it stays behind, which one in full screen on its own desktop can.
    seen=False is for typing into it: being in it is enough, whether or not its window shows."""
    running = number_of(name)
    if not open_up(name, 15 if running else 2):
        return None
    usual = CAME_UP.get(name)
    if not running or comes_up(name, 0.15 if usual else 1.0, seen):  # not running: it's starting, and comes up by itself
        return True
    story, shy = [f"Opening it left {front()['name']} in front."], False
    for how, way in sorted([("asking", ask_to_come_up), ("the Dock", press_in_the_dock)], key=lambda each: each[0] != usual):
        try:
            tried = way(name, running)
        except Exception as reason:
            tried = False
            story.append(f"{how.capitalize()} didn't work ({type(reason).__name__}).")
        shy = shy or tried is None
        if tried and comes_up(name, 1.2, seen):
            CAME_UP[name] = how
            scripts.remember(came_up={**(scripts.settings().get("came_up") or {}), name: " ".join([*story, f"{how[:1].upper()}{how[1:]} worked."])})
            return True
        if tried:
            story.append(f"{how[:1].upper()}{how[1:]} left {front()['name']} in front.")
    if shy or is_up(name, False):  # shy: it lives in the menu bar, so it never comes to the front
        return True
    CAME_UP.pop(name, None)
    scripts.remember(came_up={**(scripts.settings().get("came_up") or {}), name: " ".join(story)})
    return False


def next_screen():
    """Moves the window you're in to the next screen, keeping its place and size as well as they fit."""
    from AppKit import NSScreen

    screens = NSScreen.screens()
    if len(screens) < 2:
        tell("I only see one screen.")
        return False
    tall = screens[0].frame().size.height  # the Mac measures from the bottom of the first screen, windows from the top
    rooms = [(int(s.visibleFrame().origin.x), int(tall - s.visibleFrame().origin.y - s.visibleFrame().size.height), int(s.visibleFrame().size.width), int(s.visibleFrame().size.height)) for s in screens]
    spot = [int(n) for n in re.findall(r"-?\d+", run(WINDOW_SPOT)[1])]
    if len(spot) != 4:
        return False
    middle = spot[0] + spot[2] / 2, spot[1] + spot[3] / 2
    here = min(range(len(rooms)), key=lambda i: abs(rooms[i][0] + rooms[i][2] / 2 - middle[0]) + abs(rooms[i][1] + rooms[i][3] / 2 - middle[1]))
    old, new = rooms[here], rooms[(here + 1) % len(rooms)]
    wide, high = min(spot[2], new[2]), min(spot[3], new[3])
    left = new[0] + round((spot[0] - old[0]) / max(1, old[2] - spot[2]) * (new[2] - wide)) if old[2] > spot[2] else new[0]
    top = new[1] + round((spot[1] - old[1]) / max(1, old[3] - spot[3]) * (new[3] - high)) if old[3] > spot[3] else new[1]
    return script(PLACE, "", max(new[0], min(left, new[0] + new[2] - wide)), max(new[1], min(top, new[1] + new[3] - high)), wide, high)[0]


def its_spot():
    """[left, top, width, height] of the window you're in, or []."""
    spot = [int(number) for number in re.findall(r"-?\d+", run(WINDOW_SPOT)[1])]
    return spot if len(spot) == 4 else []


def windows_back():
    """Puts the last windows she moved back where they were."""
    if not MOVED and PUT_AWAY:
        return bring_back(None)
    if not MOVED:
        tell("I haven't moved any windows.")
        return False
    if not any([script(PLACE, app, *spot)[0] for app, spot in MOVED.pop()]):
        tell("I couldn't put it back.")
        return False
    return True


def place_it(*spot):
    """Moves the window you're in, and remembers where it was."""
    app, was = front()["name"], its_spot()
    moved = script(PLACE, "", *spot)[0]
    if moved and was and its_spot() == was and any(abs(old - new) > 20 for old, new in zip(was, spot)):
        tell("This window won't let me move it.")
        return False
    if moved and was:
        MOVED.append([(app, was)])
        del MOVED[:-8]
    return moved


def swap_windows():
    """The two windows in front trade places."""
    from Quartz import CGWindowListCopyWindowInfo

    seen = []
    for one in CGWindowListCopyWindowInfo(1 | 16, 0) or []:
        spot, whose = one.get("kCGWindowBounds") or {}, one.get("kCGWindowOwnerName") or ""
        if one.get("kCGWindowLayer") == 0 and spot.get("Width", 0) > 200 and spot.get("Height", 0) > 150 and whose and whose not in [name for name, _ in seen]:
            seen.append((whose, tuple(int(spot[key]) for key in ("X", "Y", "Width", "Height"))))
    if len(seen) < 2:
        tell("I only see one window, so there's nothing to swap it with.")
        return False
    (one, here), (other, there) = seen[:2]
    if not (script(PLACE, one, *there)[0] and script(PLACE, other, *here)[0]):
        return False
    MOVED.append([(one, here), (other, there)])
    del MOVED[:-8]
    tell(f"Swapped {one} and {other}.")
    return True


def in_full_screen():
    """True when the window you're in has a desktop to itself. It can't be moved, minimized or made smaller there."""
    place = front()
    main = buttons.window(buttons.program(int(place["pid"]), place["name"]))[0] if place["pid"] and buttons.allowed() else None
    return bool(main) and buttons.ask(main, "AXFullScreen")[0] in (True, 1)


def window(what):
    how, name = what
    if how == "back":
        return windows_back()
    if name and not bring_up(name):
        tell(f"I couldn't open {name}.")
        return False
    if how in ("full screen", "out of full screen"):
        already_so = in_full_screen() == (how == "full screen")
        if already_so:
            tell("It's already in full screen." if how == "full screen" else "It isn't in full screen.")
            return True
        done = press("f", "control", "command")
        STILL_SLIDING[0] = time.time() + 1.3
        return done
    if in_full_screen():
        if how == "maximize":
            tell("It's already in full screen. Say \u201cexit full screen\u201d to get out of it.")
            return True
        tell("Taking it out of full screen first.")
        press("f", "control", "command")
        stop = time.time() + 3
        while in_full_screen() and time.time() < stop:
            time.sleep(0.25)
        time.sleep(0.6)  # it's still sliding back to its desktop
    if how == "swap":
        return swap_windows()
    if how == "minimize":
        PUT_AWAY[:] = [name or controls.FRONT["app"]] if name or controls.FRONT["app"] else []
        return press("m", "command")
    if how == "other screen":
        return next_screen()
    if how == "smaller":
        spot = its_spot()
        return bool(spot) and place_it(spot[0] + spot[2] // 10, spot[1] + spot[3] // 10, spot[2] * 4 // 5, spot[3] * 4 // 5)
    left, top, wide, tall = screen_space()
    if how == "other side":  # from the left half to the right, or the other way around
        now = its_spot()
        how = "left" if now and now[0] + now[2] / 2 > left + wide / 2 else "right"
    spot = {
        "left": (left, top, wide // 2, tall), "right": (left + wide // 2, top, wide - wide // 2, tall), "top": (left, top, wide, tall // 2), "bottom": (left, top + tall // 2, wide, tall - tall // 2),
        "top left": (left, top, wide // 2, tall // 2), "top right": (left + wide // 2, top, wide - wide // 2, tall // 2), "bottom left": (left, top + tall // 2, wide // 2, tall - tall // 2), "bottom right": (left + wide // 2, top + tall // 2, wide - wide // 2, tall - tall // 2),
        "maximize": (left, top, wide, tall), "center": (left + wide // 6, top + tall // 10, wide * 2 // 3, tall * 4 // 5),
    }[how]
    return place_it(*spot)


def paste_into(name):
    """"Copy this and paste it into Notes". In Notes it becomes a new note."""
    if name == "Notes":
        import pyperclip

        words = pyperclip.paste() or ""
        return note(words) if words.strip() else refuse("There's nothing copied yet.")
    if not bring_up(name) or not safe_to_type(front()):
        return False
    return press("v", "command")


def side_by_side(pair):
    here = pair[0] or front()["name"]  # "put this side by side with Notes"
    there = pair[1] or app_before(here)  # "split the screen": with the app you were in before
    if not there:
        tell("There's only one app open. Say \u201csplit screen with\u201d and the other one.")
        return False
    before = len(MOVED)
    done = window(("right", there)) and window(("left", here))
    if done and len(MOVED) > 1 and before < 8:
        MOVED[-2:] = [MOVED[-2] + MOVED[-1]]  # they go back together
    return done


ALL_AWAY = """
set shown to {}
tell application "System Events"
    try
        set shown to name of every process whose visible is true and name is not "Finder"
    end try
    set visible of (every process whose visible is true and name is not "Finder") to false
end tell
set AppleScript's text item delimiters to linefeed
return shown as text
"""


def desktop(_):
    worked, shown = script(ALL_AWAY)
    if worked and shown.strip():
        PUT_AWAY[:] = shown.strip().splitlines()
    return worked


def space(way):
    return press("right" if way > 0 else "left", "control")


def app_before(here):
    """The app behind this one, or "" when there isn't another. Skips Shannon's own window."""
    from Quartz import CGWindowListCopyWindowInfo

    windows = CGWindowListCopyWindowInfo(1 | 16, 0) or []  # front to back, without the desktop's own pieces
    return next((each.get("kCGWindowOwnerName") for each in windows if each.get("kCGWindowLayer") == 0 and each.get("kCGWindowOwnerName") not in (None, "", here, "Terminal")), "")


def last_app(_):
    """The app you were in before this one."""
    global CAME_FROM
    here = front()["name"]
    if CAME_FROM and here == "Claude":  # you asked something from there, and it may be on another desktop
        there, CAME_FROM = CAME_FROM, ""
        return scripts.command(["open", "-b", there], capture_output=True).returncode == 0
    name = app_before(here)
    if name:
        tell(f"Going to {name}")
        return bring_up(name)
    tell("Nothing else is open.")
    return False


def system(what):
    if what == "lock":
        return press("q", "control", "command")
    if what == "sleep":
        tell("Going to sleep.")
        time.sleep(0.6)
        return scripts.command(["pmset", "sleepnow"], capture_output=True).returncode == 0
    if what == "screen off":
        return scripts.command(["pmset", "displaysleepnow"], capture_output=True).returncode == 0
    if what == "screen saver":
        return scripts.command(["open", "-a", "ScreenSaverEngine"], capture_output=True).returncode == 0
    return script(f'tell application "System Events" to tell appearance preferences to set dark mode to {"true" if what == "dark on" else "false"}')[0]


def settings(pane):
    tell("Opening System Settings")
    return scripts.command(["open", f"x-apple.systempreferences:{pane}"], capture_output=True).returncode == 0


def brightness(steps):
    return press("brighter" if steps > 0 else "dimmer", times=abs(steps))


def brightness_to(percent):
    """There are 16 steps. It goes all the way up first and down from there, so the screen never goes black."""
    down = min(15, 16 - round(16 * percent / 100))
    return press("brighter", times=16) and (not down or press("dimmer", times=down))


# ---------------------------------------------------------------- files, notes and pictures


def picture_folder():
    tidy = HOME / "Desktop" / "Screenshots"
    return tidy if tidy.is_dir() else HOME / "Desktop"


def can_see_screen(ask=True):
    """True if the Mac lets Shannon take pictures of the screen. The first time, the Mac asks you."""
    try:
        from Quartz import CGPreflightScreenCaptureAccess, CGRequestScreenCaptureAccess

        if CGPreflightScreenCaptureAccess() or ask and CGRequestScreenCaptureAccess():
            return True
    except Exception:
        return True
    if not ask:
        return False
    tell("To take pictures of your screen, turn Terminal on in System Settings > Privacy & Security > Screen & System Audio Recording, then start Shannon again.", 9)
    return False


def window_number():
    """The Mac's own number for the window you're in. None when it won't say."""
    try:
        from Quartz import CGWindowListCopyWindowInfo

        pid = int(front()["pid"] or 0)
        return next((int(one["kCGWindowNumber"]) for one in CGWindowListCopyWindowInfo(1 | 16, 0) or [] if one.get("kCGWindowLayer") == 0 and int(one.get("kCGWindowOwnerPID", 0)) == pid and float((one.get("kCGWindowBounds") or {}).get("Height", 0)) > 60), None)
    except Exception as error:
        print(f"I couldn't tell which window that is: {error}")
        return None


def screenshot(where):
    if not can_see_screen():
        return False
    if where == "clipboard":
        done = scripts.command(["screencapture", "-x", "-c"], capture_output=True)
        tell("Screenshot copied. Paste it wherever you like.")
        return done.returncode == 0
    path = picture_folder() / datetime.now().strftime("Screenshot %Y-%m-%d at %I.%M.%S %p.png")
    only = window_number() if where == "window" else None
    done = scripts.command(["screencapture", "-x", *(["-o", f"-l{only}"] if only else []), str(path)], capture_output=True)
    if done.returncode or not path.exists():
        tell("I couldn't take the screenshot.")
        return False
    tell(f"Saved to {path.parent.name}: {path.name}")
    return True


SKIP_FOLDERS = re.compile(r"/(?:Library(?!/Mobile Documents/com~apple~CloudDocs/|/CloudStorage/)|node_modules|\.\w[^/]*|__pycache__|site-packages|Applications)/|\.app/", re.I)  # iCloud Drive and Google Drive keep theirs in Library
PICTURES = (".jpg", ".jpeg", ".heic", ".png")
SORTS = (  # what people call a file, and how one ends
    (r"spreadsheets?|excel(?: (?:files?|sheets?))?|work ?books?", (".xlsx", ".xls", ".xlsm", ".csv", ".numbers", ".gsheet")), (r"pdfs?", (".pdf",)), (r"word docs?|word documents?", (".docx", ".doc")),
    (r"power ?points?|(?:slide |pitch )?decks?|slides|presentations?|keynotes?", (".pptx", ".ppt", ".key", ".gslides", ".pdf")), (r"docs?|documents?|memos?|papers?|files?", ()), (r"pictures?|photos?|images?", PICTURES), (r"videos?|movies?|clips?", (".mov", ".mp4", ".m4v")),
)


def look_for(words, ends=()):
    """Files with every one of these words in their name, the best and newest first."""
    wanted = links.tokens(words)
    if not wanted:
        return []
    done = scripts.command(["mdfind", "-onlyin", str(HOME), " && ".join(f'kMDItemFSName == "*{word}*"cd' for word in wanted)], capture_output=True, text=True)
    found = []
    for line in done.stdout.splitlines():
        path = Path(line)
        if SKIP_FOLDERS.search(line + ("/" if path.is_dir() else "")) or ends and path.suffix.lower() not in ends or not path.exists():
            continue
        name = links.tokens(re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", path.stem))
        if any(len(word) <= 3 and not any(part.startswith(word) for part in name) for word in wanted):
            continue  # "CV" isn't in "recvlog"
        close = sum(w in name for w in wanted) / len(wanted) - 0.03 * max(0, len(name) - len(wanted))
        found.append((round(close, 2), path.stat().st_mtime, path))
    return [path for _, _, path in sorted(found, reverse=True)]


def by_its_sort(words):
    """"The buffer ETF spreadsheet" may only be called "Buffer ETF.xlsx"."""
    for sort, ends in SORTS:
        name = re.sub(rf"\b(?:{sort})\b", " ", words, flags=re.I)
        if name != words and any(len(word) > 2 for word in links.tokens(name)):
            return look_for(name, ends)
    return []


RUNS = re.compile(  # opening one of these would run something or change the Mac
    r"\.(?:app|command|tool|sh|bash|zsh|csh|ksh|fish|scptd?|applescript|workflow|action|terminal|shortcut|py[cw]?|rb|pl|php|js|jar|jnlp|pkg|mpkg|mcpb|dxt|mobileconfig|prefpane|osax|kext|plugin|saver|inetloc|fileloc|webloc|url)$", re.I)


def show_file(path, how="open"):
    controls.FOUND.update(path=str(path), when=time.time())
    if how == "open" and RUNS.search(path.name):
        tell(f"{path.name} is something that runs, so that one's yours to open. Here it is.", 6)
        return scripts.command(["open", "-R", str(path)], capture_output=True).returncode == 0
    tell(f"{'Opening' if how == 'open' else 'Here it is:'} {path.name}  ({str(path.parent).replace(str(HOME), '~')})")
    return scripts.command(["open", str(path)] if how == "open" else ["open", "-R", str(path)], capture_output=True).returncode == 0


def file(what):
    words, how = what
    found = look_for(words) or by_its_sort(words)
    if not found and how == "open":  # it could be a page instead: "pull up my practice test"
        import commands
        import safari

        looking_for = commands.maybe_open(f"pull up my {words}")
        if looking_for and safari.open_if_there(looking_for):
            return True
    found = found or (look_for(words.split()[-1]) if len(words.split()) > 1 and len(words.split()[-1]) > 3 and not any(re.fullmatch(sort, words.split()[-1], re.I) for sort, _ in SORTS) else [])
    if not found:
        tell(f"I couldn't find a file with \"{words}\" in its name.")
        return False
    if len(found) > 1:
        print("Also: " + ", ".join(p.name for p in found[1:4]))
    return show_file(found[0], how)


def found_again(how):
    """"Open it", about the file you were just shown."""
    path = Path(controls.FOUND["path"])
    if not path.exists():
        tell("That file isn't there any more.")
        return False
    return show_file(path, how)


COPY_PICTURE = """
on run argv
    set the clipboard to (read (POSIX file (item 1 of argv)) as \u00abclass PNGf\u00bb)
end run"""


PARTLY = re.compile(r"\.(?:crdownload|download|part|partial|opdownload|tmp)$", re.I)  # still coming in


def last_download():
    """"What was the last thing I downloaded?": what it's called, and how long ago."""
    import right_now

    place = HOME / "Downloads"
    found = [path for path in place.iterdir() if not path.name.startswith(".") and not PARTLY.search(path.name)] if place.is_dir() else []
    if not found:
        return speak("There's nothing in your Downloads folder.")
    latest = max(found, key=lambda path: path.stat().st_mtime)
    controls.FOUND.update(path=str(latest), when=time.time())
    return speak(f"{latest.name}, {right_now.wait(datetime.now(), datetime.fromtimestamp(latest.stat().st_mtime))} ago. Say \u201copen it\u201d to see it.")


def newest(kind):
    a_few = re.fullmatch(r"(\d) (\w+?)s", kind)  # "my last three screenshots"
    many, kind = (int(a_few[1]), a_few[2]) if a_few else (1, kind)
    places = {"screenshot": [picture_folder(), HOME / "Desktop", HOME / "Pictures" / "Screenshots"], "download": [HOME / "Downloads"]}.get(kind, [HOME / "Desktop", HOME / "Documents", HOME / "Downloads"])
    endings = {"pdf": (".pdf",), "photo": PICTURES, "picture": PICTURES, "image": PICTURES, "spreadsheet": (".xlsx", ".csv", ".numbers"), "presentation": (".pptx", ".key"), "video": (".mov", ".mp4")}.get(kind)
    found = [p for place in places if place.is_dir() for p in place.iterdir() if p.is_file() and not p.name.startswith(".")]
    found = [p for p in found if not PARTLY.search(p.name) and (not endings or p.suffix.lower() in endings) and (kind != "screenshot" or re.match(r"screen ?shot|screen ?recording", p.name, re.I))]
    if not found:
        tell(f"I couldn't find a {kind}.")
        return False
    latest = sorted(found, key=lambda p: p.stat().st_mtime, reverse=True)[:many]
    return all([show_file(path) for path in reversed(latest)])  # the newest one last, so it's in front


def copy_newest(kind):
    """"Copy my last screenshot", ready to paste anywhere."""
    places = [picture_folder(), HOME / "Desktop", HOME / "Pictures" / "Screenshots"]
    found = [p for place in places if place.is_dir() for p in place.iterdir() if p.suffix.lower() == ".png" and re.match(r"screen ?shot", p.name, re.I)]
    if not found:
        tell("I couldn't find a screenshot.")
        return False
    path = max(found, key=lambda p: p.stat().st_mtime)
    if not run(COPY_PICTURE, str(path))[0]:
        tell("I couldn't copy it.")
        return False
    tell(f"Copied {path.name}. Paste it wherever you like.")
    return True


def new_folder(what):
    name, where = what
    name = re.sub(r"[/:\\]", " ", name).strip(" .")[:80]
    path = HOME / where / name
    if not name or path.exists():
        tell(f"There's already a \"{name}\" there." if name else "What should I call it?")
        return bool(name) and show_file(path, "show")
    path.mkdir(parents=True)
    tell(f"Made \"{name}\" in {where}")
    return show_file(path, "show")


def note_this():
    """"Save this to my notes": the words you have selected, or the page you're on, with its address."""
    place = front()
    if private(place):
        tell("I don't copy from trading, banking or password apps.")
        return False
    picked, page = selection(), place["page"] if place["page"].startswith("http") else ""
    title = re.sub(r"\s+[-|\u2013\u2014]\s+[^-|\u2013\u2014]{2,30}$", "", place["title"]).strip()
    if not picked and not page:
        tell("Select what you want to keep first, then say that again.")
        return False
    parts = [f"<div><b>{html.escape(title or 'Saved')}</b></div>"] if page else []
    parts += [f"<div>{html.escape(line) or '<br>'}</div>" for line in picked.splitlines()[:400]]
    parts += [f'<div><a href="{html.escape(page)}">{html.escape(page)}</a></div>'] if page else []
    tell(f"Saved to Notes: {(' '.join(picked.split()) or title or page)[:70]}")
    return script('on run argv\ntell application "Notes" to make new note with properties {body:(item 1 of argv)}\nend run', "".join(parts))[0]


def note(words):
    if words == "<this>":
        return note_this()
    if not words:
        tell("A new note. Say \"start dictation\" to fill it in.")
        return script('tell application "Notes"\nactivate\nshow (make new note)\nend tell')[0]
    tell(f"Note: {' '.join(words.split())[:80]}")
    lines = words.splitlines()
    body = html.escape(words) if len(lines) < 2 else "".join(f"<div>{html.escape(line) or '<br>'}</div>" for line in lines)
    return script('on run argv\ntell application "Notes" to make new note with properties {body:(item 1 of argv)}\nend run', body)[0]


# ---------------------------------------------------------------- timers and reminders


def spoken_length(seconds):
    hours, rest = divmod(int(seconds), 3600)
    minutes, seconds = divmod(rest, 60)
    parts = [f"{n} {word}{'' if n == 1 else 's'}" for n, word in ((hours, "hour"), (minutes, "minute"), (seconds, "second")) if n]
    return " and ".join(parts[:2]) or "no time"


def spoken_time(when):
    return f"{when.hour % 12 or 12}" + (f":{when:%M}" if when.minute else "") + (" AM" if when.hour < 12 else " PM")


def spoken_moment(when):
    days = (when.date() - datetime.now().date()).days
    day = "today" if days == 0 else "tomorrow" if days == 1 else f"{when:%A}" if days < 7 else f"{when:%A}, {when:%B} {when.day}"
    return f"{day} at {spoken_time(when)}"


WHEN_DUE = KEPT.get("WHEN_DUE")  # voice.py's way of doing something you asked for earlier: WHEN_DUE(what to do, how late it is)


class Alarm(threading.Thread):
    """Goes by the clock on the wall, so a Mac that dozed off for a while still rings on time or right after. It asks the Mac not to doze off by itself until then."""

    def __init__(self, length, label, does=""):
        super().__init__(daemon=True)
        self.interval, self.at, self.label, self.does, self.off, self.up = length, time.time() + length, label, does, threading.Event(), None

    def start(self):
        if self.interval <= (2 if self.does else 4) * 3600:  # not all night, for something in the morning
            try:
                self.up = subprocess.Popen(["caffeinate", "-i", "-t", str(int(self.interval) + 30)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:  # not on a Mac
                pass
        super().start()

    def cancel(self):
        self.off.set()
        up, self.up = self.up, None
        if up:
            try:
                up.terminate()
                up.wait(1)
            except (OSError, subprocess.SubprocessError):
                pass

    def run(self):
        while (left := self.at - time.time()) > 0:
            if self.off.wait(min(left, 5)):
                return
        if not self.off.is_set():
            late = time.time() - self.at
            self.cancel()
            TIMERS[:] = [t for t in TIMERS if t[2] is not self]
            due(self.does, late) if self.does else ring(self.label)


def due(does, late=0):
    """The time has come for something you asked for earlier."""
    TIMERS[:] = [t for t in TIMERS if t[0] > time.time() + 0.5]
    write_down_plans()
    if WHEN_DUE:
        WHEN_DUE(does, late)


def write_down_plans():
    """Keeps what you asked for later in my_speed.json, so it still happens if Shannon was closed in between."""
    plans = [[when, alarm.does] for when, _, alarm in TIMERS if alarm.does]
    if plans or scripts.settings().get("later"):
        scripts.remember(later=plans or None)


def pick_up_plans():
    """After a fresh start: what you had asked for later."""
    for when, does in scripts.settings().get("later") or []:
        plain = re.sub(r"^Shannon, ", "", does)
        if when > time.time() - 180:
            start_timer(when - time.time(), plain, does=does)
        elif when > time.time() - 12 * 3600:
            tell(f"It's past the time you wanted me to {plain[:1].lower() + plain[1:]}. Say it again if you still want it.", 8)
    write_down_plans()


def ring(label):
    TIMERS[:] = [t for t in TIMERS if t[0] > time.time() + 0.5]
    hud.show(f"Time's up. {label}".strip(), 20)
    for _ in range(3):
        scripts.command(["afplay", "/System/Library/Sounds/Glass.aiff"], capture_output=True)
    run('on run argv\ndisplay notification (item 1 of argv) with title "Shannon"\nend run', label or "Time's up")
    speak(f"Time's up. {label}" if label else "Time's up.")


def timer(what):
    length, label = what
    start_timer(length, label)
    tell(f"Timer set for {spoken_length(length)}{': ' + label if label else ''}. It runs as long as Shannon does.")
    return True


def later(what):
    """Does it when the time comes: "at 9:25 pull up MNQ"."""
    when, does = what
    wait = max(1, when - time.time())
    plain = re.sub(r"^Shannon, ", "", does)
    start_timer(wait, plain, does=does)
    at = datetime.fromtimestamp(when)
    soon = f"In {spoken_length(round(wait / 60) * 60)}" if wait >= 90 and wait <= 3600 and abs(wait - round(wait / 60) * 60) < 5 else f"In {spoken_length(round(wait))}" if wait < 90 else f"At {spoken_time(at)}" + (" tomorrow" if at.date() > datetime.now().date() else "")
    tell(f"{soon}: {plain[:1].lower() + plain[1:]}. Say \u201ccancel that\u201d if you change your mind.", 6)
    return True


def named_timers(name):
    """All of them, or just the "pasta" one, or the "5 minute" one."""
    length = controls.seconds(name) if name else None
    return [t for t in TIMERS if not name or length and round(t[2].interval) == length or t[1] and (name.lower() in t[1].lower() or t[1].lower() in name.lower())]


def start_timer(length, label, made_for=None, does=""):
    alarm = Alarm(max(1, length), label, does)
    alarm.start()
    if made_for:
        alarm.interval = made_for  # so "the 5 minute timer" still finds it after you add time
    TIMERS.append((time.time() + max(1, length), label, alarm))
    if does:
        write_down_plans()


def timers(what):
    how, name, amount = (what, "", 0) if isinstance(what, str) else (*what, 0)[:3]
    TIMERS[:] = [t for t in TIMERS if t[0] > time.time()]
    if (how == "resume" or how == "restart" and not TIMERS) and PAUSED:
        for left, label, made_for, *does in PAUSED:
            start_timer(left, label, made_for, *does)
        PAUSED.clear()
        return speak("Timer's running again.")
    if not TIMERS:
        return speak("Your timer is paused." if PAUSED else "There's no timer running.") if how != "cancel" or not PAUSED else (PAUSED.clear() or speak("Timer canceled."))
    chosen = [TIMERS[-1]] if name == "<last>" else named_timers(name)
    if not name and how != "left" and any(not t[2].does for t in chosen):  # "cancel the timer" isn't about what you asked for later
        chosen = [t for t in chosen if not t[2].does]
    if not chosen:
        if len(TIMERS) > 1:
            return speak(f"I don't have a {name} timer.")
        chosen = list(TIMERS)
    if how == "left":
        return speak(". ".join(f"In {spoken_length(when - time.time())} I'll {label[:1].lower() + label[1:]}" if alarm.does else f"{spoken_length(when - time.time())} left{' for ' + label if label else ''}" for when, label, alarm in sorted(chosen, key=lambda t: t[0])))
    for one in chosen:
        one[2].cancel()
        TIMERS.remove(one)
        left = one[0] - time.time()
        if how == "pause":
            PAUSED.append((left, one[1], one[2].interval, one[2].does))
        elif how == "add" and left + amount > 0:
            start_timer(left + amount, one[1], one[2].interval, one[2].does)
        elif how == "restart":
            start_timer(one[2].interval, one[1], one[2].interval, one[2].does)
        elif how == "resume":  # it's running already
            start_timer(left, one[1], one[2].interval, one[2].does)
    write_down_plans()
    if how == "pause":
        return speak("Timer paused.")
    if how == "resume":
        return speak("It's already running.")
    if how in ("add", "restart"):
        return speak(f"{spoken_length(max(0, TIMERS[-1][0] - time.time() + 0.5))} left." if TIMERS else "Time's up.")
    if all(one[2].does for one in chosen):
        return speak("Okay, I won't." if len(chosen) == 1 else f"Okay, I won't do any of those {len(chosen)}.")
    return speak("Timer canceled." if len(chosen) == 1 else f"All {len(chosen)} timers canceled.")


# ---------------------------------------------------------------- staying awake


def idle_for():
    """Seconds since you last touched the keyboard, the mouse or the trackpad. None when the Mac won't say."""
    try:
        import Quartz

        return float(Quartz.CGEventSourceSecondsSinceLastEventType(Quartz.kCGEventSourceStateCombinedSessionState, Quartz.kCGAnyInputEventType))
    except Exception:
        return None


def awake_now():
    """True while Shannon is keeping the Mac from going to sleep."""
    return bool(AWAKE) and (AWAKE["until"] is None or AWAKE["until"] > time.time())


def caffeinating(pid):
    """True if that's still the Mac's caffeinate and it hasn't stopped."""
    try:
        os.waitpid(pid, os.WNOHANG)  # clears it away if it ended
    except OSError:
        pass
    return "caffeinate" in scripts.command(["ps", "-o", "comm=", "-p", str(pid)], capture_output=True, text=True).stdout.replace("(caffeinate)", "")


def stay_awake(length=None):
    """Starts the Mac's own caffeinate. It ends by itself after that long, or when Shannon quits."""
    let_it_sleep()
    how_long = ["-t", str(int(length))] if length else ["-w", str(os.getpid())]
    try:
        started = subprocess.Popen(["caffeinate", "-dims", *how_long], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    AWAKE.update(pid=started.pid, until=time.time() + length if length else None)
    scripts.remember(awake={**AWAKE, "since": time.time()})  # so it picks up again if Terminal is closed on it
    return True


def let_it_sleep():
    """Stops keeping it awake. True if it was."""
    was = awake_now() and caffeinating(AWAKE["pid"])
    if was:
        try:
            os.kill(AWAKE["pid"], 15)
        except OSError:
            pass
    AWAKE.clear()
    if scripts.settings().get("awake"):
        scripts.remember(awake=None)
    return was


def still_awake(kept):
    """After a restart: carries on keeping the Mac awake, if that's what it was doing. Says so only if it had stopped."""
    if not isinstance(kept, dict) or not isinstance(kept.get("pid"), int):
        return
    until = kept.get("until")
    left = until - time.time() if until else None
    if left is not None and left < 60 or time.time() - kept.get("since", 0) > 24 * 3600:
        scripts.remember(awake=None)
    elif caffeinating(kept["pid"]):
        AWAKE.update(pid=kept["pid"], until=until)
    elif stay_awake(left):
        tell("I'm keeping your Mac awake again, like before.")


def until_when(until):
    """"until 8 AM tomorrow", "until you say so"."""
    if not until:
        return "until you say \u201clet it sleep\u201d"
    when = datetime.fromtimestamp(round(until / 60) * 60)
    return f"until {spoken_time(when)}" if when.date() == datetime.now().date() else f"until {spoken_moment(when)}"


def awake(what):
    how, length = what if isinstance(what, tuple) else (what, None)
    if how == "on":
        if not stay_awake(length):
            tell("I couldn't keep your Mac awake.")
            return False
        plug_in = " Plug it in if you can." if (length or 9999) > 3600 and "Battery Power" in scripts.command(["pmset", "-g", "batt"], capture_output=True, text=True).stdout else ""
        tell(f"Your Mac will stay awake {until_when(AWAKE['until'])}, as long as the lid is open.{plug_in}", 7)
        return True
    if how == "off":
        was = let_it_sleep()
        for_timers = {str(alarm.up.pid) for _, _, alarm in TIMERS if alarm.up} | {str(pid) for pid in ALSO_AWAKE}
        others = [pid for pid in scripts.command(["pgrep", "-x", "caffeinate"], capture_output=True, text=True).stdout.split() if pid not in for_timers]
        done = "Okay, your Mac can sleep again." if was else "I wasn't keeping it awake."
        tell(done + (" A caffeinate command in Terminal still is, though. Press Control-C in that window to stop it." if others else "" if was else " It goes to sleep like it normally does."), 7 if others else None)
        return True
    if not awake_now() or not caffeinating(AWAKE["pid"]):
        return speak("I'm not keeping it awake, so it goes to sleep like it normally does.")
    return speak(f"Your Mac stays awake {until_when(AWAKE['until'])}.")


REMIND = """
on run argv
    set theWait to (item 2 of argv) as integer
    set theMoment to (current date) + theWait
    set theWords to item 1 of argv
    tell application "Reminders"
        if theWait is 0 then
            make new reminder with properties {name:theWords}
        else
            make new reminder with properties {name:theWords, remind me date:theMoment}
        end if
    end tell
end run
"""


def reminder(what):
    """Goes in the Reminders app, so it reaches your phone and works even when Shannon is off."""
    words, when = what
    wait = max(1, int((when - datetime.now()).total_seconds())) if when else 0
    if run(REMIND, words, wait)[0]:
        tell(f"I'll remind you {spoken_moment(when)}. What's it for? Say \u201cto\u201d and the rest, like \u201cto call mom\u201d." if words == "Reminder" and when else f"I'll remind you {spoken_moment(when)}: {words}" if when else f"Added to Reminders: {words}", 8 if words == "Reminder" else None)
        return True
    if when and wait <= 12 * 3600:
        tell("I couldn't reach the Reminders app, so I'm using a timer. It runs as long as Shannon does.")
        return timer((wait, words))
    tell("I couldn't reach the Reminders app. In System Settings > Privacy & Security > Automation, let Terminal control Reminders.")
    return False


MOVE_IT = """
on run argv
    set theMoment to (current date) + ((item 2 of argv) as integer)
    set oldMoment to (current date) + ((item 3 of argv) as integer)
    tell application "Reminders"
        repeat with one in (every reminder whose name is (item 1 of argv) and completed is false)
            set itsMoment to remind me date of one
            if itsMoment is not missing value then
                if itsMoment > oldMoment - 90 and itsMoment < oldMoment + 90 then
                    set remind me date of one to theMoment
                    if (item 4 of argv) is not "" then set name of one to (item 4 of argv)
                    return "moved"
                end if
            end if
        end repeat
    end tell
    return ""
end run
"""


TURN_OFF = """
on run argv
    set theMoment to (current date) + ((item 2 of argv) as integer)
    tell application "Reminders"
        repeat with one in (every reminder whose name is (item 1 of argv) and completed is false)
            set itsMoment to remind me date of one
            if (item 3 of argv) is "" then
                if itsMoment is missing value and (creation date of one) > (current date) - 300 then
                    set completed of one to true
                    return "off"
                end if
            else if itsMoment is not missing value then
                if itsMoment > theMoment - 90 and itsMoment < theMoment + 90 then
                    set completed of one to true
                    return "off"
                end if
            end if
        end repeat
    end tell
    return ""
end run
"""


def reminder_off(what):
    """"Cancel that", about the reminder you just asked for. It's checked off, not deleted."""
    words, when = what
    if run(TURN_OFF, words, int((when - datetime.now()).total_seconds()) if when else 0, "yes" if when else "")[1].strip() == "off":
        tell(f"Okay, that one's off: {words}")
        return True
    tell("I couldn't find that one, so check Reminders to be sure.")
    return False


def reminder_moved(what):
    """"Make that 6", about the reminder you just asked for. If it can't be found, it's a new one, and it says the old one is still there."""
    words, old, now, new = what
    wait = lambda when: int((when - datetime.now()).total_seconds())
    if run(MOVE_IT, words, max(1, wait(new)), wait(old), now if now != words else "")[1].strip() == "moved":
        tell(f"Got it. I'll remind you {spoken_moment(new)}: {now}" if now != words else f"Changed it. I'll remind you {spoken_moment(new)}: {words}")
        return True
    if not reminder((now, new)):
        return False
    tell(f"I'll remind you {spoken_moment(new)}. The one for {spoken_moment(old)} is still in Reminders.", 8)
    return True


# ---------------------------------------------------------------- talking


def hush():
    """Stops reading aloud. True if something was being read."""
    global SPEAKING
    talking = bool(SPEAKING and SPEAKING.poll() is None)
    if talking:
        SPEAKING.terminate()
    SPEAKING = None
    return talking


SAID_NEXT = KEPT.get("SAID_NEXT", [])  # in free flow, where what you say next waits its turn
MORE_TO_DO = False  # True while there's another step after the one she's on, so nothing waits around to tell you something
OUT_LOUD = True  # False while Claude is the one asking. Then the answer goes to Claude, and shows on the screen


def say_again(what=None):
    """"What did you say?" about the last thing Shannon told you."""
    if not hud.SAID:
        tell("I haven't said anything yet.")
        return False
    return speak(hud.SAID[-1])


def speak(words, shown=""):
    """Says it out loud, and shows it too. shown: a list to put on the screen in its place."""
    global SPEAKING
    if not OUT_LOUD:
        hud.tell(shown or words, min(12, 3 + len(words) / 25))
        return True
    hush()
    print(words if len(words) < 300 else words[:300] + "...")
    hud.show(shown or words, 6 + 1.2 * len(shown.splitlines()) if shown else min(12, 3 + len(words) / 25), *([True] if shown else []))
    SPEAKING = subprocess.Popen(["say"], stdin=subprocess.PIPE, text=True)
    SPEAKING.stdin.write(words)
    SPEAKING.stdin.close()
    return True


def answer(what):
    kind, detail = what
    if kind == "say":
        return speak(detail)
    if kind == "on the chart":
        return off_the_chart(detail)
    import everyday  # it needs this file too

    if kind in everyday.ANSWERS:
        return everyday.about_this_mac(what)
    now = datetime.now()
    if kind == "date":
        return speak(f"It's {now:%A}, {now:%B} {now.day}, {now.year}.")
    if kind == "time":
        if detail:
            from zoneinfo import ZoneInfo

            places = [detail] if controls.clock_for(detail) else re.split(r",? and (?:in )?|, (?:in )?", detail, flags=re.I)
            if len(places) > 1:  # "what time is it in Tokyo and London"
                clocks = [(datetime.now(ZoneInfo(controls.clock_for(place))), place.strip()) for place in places]
                return speak("It's " + ", ".join(f"{one.hour % 12 or 12}:{one:%M} {'AM' if one.hour < 12 else 'PM'} in {place.title()}" for one, place in clocks[:-1]) + " and {0}:{1:%M} {2} in {3}.".format(clocks[-1][0].hour % 12 or 12, clocks[-1][0], "AM" if clocks[-1][0].hour < 12 else "PM", clocks[-1][1].title()))
            now = datetime.now(ZoneInfo(controls.clock_for(detail)))
        return speak(f"It's {now.hour % 12 or 12}:{now:%M} {'AM' if now.hour < 12 else 'PM'}" + (f" in {detail.title()}" if detail else "") + ".")
    if kind == "storage":
        import shutil

        room = shutil.disk_usage("/System/Volumes/Data" if Path("/System/Volumes/Data").exists() else "/")
        return speak(f"You have {room.free / 1e9:.0f} gigabytes free out of {room.total / 1e9:.0f}.")
    if kind == "apps":
        names = [n.strip() for n in run('tell application "System Events" to get name of (every process whose background only is false)')[1].split(",") if n.strip()]
        return speak("You have " + ", ".join(names[:-1]) + (" and " if len(names) > 1 else "") + names[-1] + " open." if names else "I can't tell which apps are open.")
    done = scripts.command(["pmset", "-g", "batt"], capture_output=True, text=True)
    level = re.search(r"(\d+)%", done.stdout)
    if not level:
        return speak("I can't see a battery on this Mac.")
    left = re.search(r"(\d+):(\d\d) remaining", done.stdout)
    full = left and left.group() != "0:00 remaining" and "; charging" in done.stdout
    state = f"and it'll be full in about {spoken_length(int(left[1]) * 3600 + int(left[2]) * 60)}" if full else "and plugged in" if "AC Power" in done.stdout else f"with about {spoken_length(int(left[1]) * 3600 + int(left[2]) * 60)} left" if left and left.group() != "0:00 remaining" else "on battery"
    return speak(f"Your battery is at {level[1]} percent, {state}.")


def off_the_chart(asked):
    """A question about the price, when the chart was still loading: the price goes in the tab's name once it's up."""
    import price_watch
    import safari

    stop = time.time() + 5
    while time.time() < stop:
        controls.FRONT["title"] = (safari.front_tab() or {}).get("title", "")
        found = price_watch.price_here(asked)
        if found and found[1][0] == "say":
            return speak(found[1][1])
        time.sleep(0.3)
    tell("The chart's still loading. Ask me again in a second.")
    return False


def dictionary(word):
    """What your Mac's own dictionary says about a word, or ""."""
    try:
        import objc
        from Foundation import NSBundle

        found = {}
        services = NSBundle.bundleWithPath_("/System/Library/Frameworks/CoreServices.framework/Frameworks/DictionaryServices.framework")
        services.load()
        objc.loadBundleFunctions(services, found, [("DCSCopyTextDefinition", b"@@@{_NSRange=QQ}")])
        said = str(found["DCSCopyTextDefinition"](None, word, (0, len(word))) or "")
        DICTIONARY["problem"] = "" if said else "it has no entry"
        return said
    except Exception as reason:
        DICTIONARY["problem"] = f"{type(reason).__name__}: {reason}"
        return ""


DICTIONARY = {"problem": ""}


def define(word):
    """"Define contango": the first meaning, out loud and on the screen. False if it isn't in there."""
    entry = re.sub(r"\s+", " ", dictionary(word))
    if not entry:
        return False
    parts = [part.strip() for part in entry.split("|")]
    meaning = parts[2] if len(parts) > 2 else entry
    if len(meaning) > 260:
        meaning = re.split(r"(?<=[.:]) (?=[A-Z\u2022\u25b6]|2 )|\s*(?:\u2022|\u25b6|ORIGIN|PHRASES|DERIVATIVES)", meaning[:600])[0][:260].rsplit(" ", 1)[0] if " " in meaning[:260] else meaning[:260]
    return speak(f"{word}: {meaning}")


PLAYING = """
set gap to character id 9
tell application "%s"
    if player state is playing then return (name of current track) & gap & (artist of current track)
end tell
return ""
"""


def playing(_):
    here = spotify.playing()
    if here and here[2]:
        return speak(f"{here[0]} by {here[1]}." if here[1] else f"{here[0]}.")
    for player in ("Music",) if here else ("Spotify", "Music"):  # asking one that isn't open would open it
        if run(f'application "{player}" is running')[1].strip() == "true":
            song, _, artist = run(PLAYING % player)[1].strip().partition("\t")
            if song:
                return speak(f"{song} by {artist}." if artist else f"{song}.")
    import safari  # it needs this file too

    tab = next((t for t in safari.read_tabs() or [] if VIDEO_SITES.search(t["address"])), None)
    if not tab and here:
        return speak(f"Nothing's playing. Spotify is paused on {here[0]}" + (f" by {here[1]}." if here[1] else "."))
    if not tab:
        return speak("I can't tell what's playing.")
    return speak(re.sub(r"^\(\d+\) | - YouTube$", "", tab["title"]) or "I can't tell what's playing.")


def clipboard(_):
    import pyperclip

    pyperclip.copy("")
    tell("Clipboard cleared.")
    return True


NUMBER_OF = """
on run argv
    set theName to item 1 of argv
    set gap to character id 9
    set found to ""
    tell application "Contacts"
        set matches to every person whose name contains theName or nickname is theName
        repeat with p in matches
            if (count of phones of p) > 0 then set found to found & (name of p) & gap & (value of phone 1 of p) & (character id 10)
        end repeat
    end tell
    return found
end run
"""


EMAIL_OF = """
on run argv
    set theName to item 1 of argv
    set gap to character id 9
    set found to ""
    tell application "Contacts"
        set matches to every person whose name contains theName or nickname is theName
        repeat with p in matches
            if (count of emails of p) > 0 then set found to found & (name of p) & gap & (value of email 1 of p) & (character id 10)
        end repeat
    end tell
    return found
end run
"""


MINE = """
on run argv
    set wanted to item 1 of argv
    tell application "Contacts"
        set mine to my card
        if wanted is "email" then return value of email 1 of mine
        if wanted is "phone" then return value of phone 1 of mine
        if wanted is "address" then return formatted address of address 1 of mine
        return name of mine
    end tell
end run
"""


def type_mine(what):
    """"Type my email address": yours, from your own card in Contacts."""
    if not safe_to_type(front()):
        return False
    worked, said, _ = run(MINE, what)
    if not worked or not said.strip() or said.strip() == "missing value":
        tell(f"Your own card in Contacts doesn't have your {what}. You can teach me instead: \u201cwhen I say my {what}, type\u201d and then what it is.", 9)
        return False
    return type_words(said.strip())


EVERYONE = """
set AppleScript's text item delimiters to linefeed
tell application "Contacts" to return (name of every person) as text
"""


def sounds_like_them(who):
    """The person in Contacts whose name sounds like this: "Katy" when they're "Katie". None if nobody does, or two do."""
    import sounds

    said, named = sounds.sounds(who), []
    for name in {line.strip() for line in run(EVERYONE)[1].splitlines() if line.strip()}:
        parts = [sounds.sounds(part) for part in (name, name.split()[0])]
        away = min(0 if part == said else sounds.distance(part, said, 9) / max(len(part), len(said), 1) if min(len(part), len(said)) >= 4 else 1 for part in parts)
        if away <= 0.17:
            named.append((away, name))
    named.sort()
    return named[0][1] if named and (len(named) == 1 or named[1][0] - named[0][0] >= 0.08) else None


def number_for(who, what_for="text", quietly=False):
    """(their name, their number) from Contacts. (None, None) when there's nobody by that name, and (their name or who, None) when it isn't clear. Says why, unless it's quietly and nobody was found."""
    worked, said, _ = run(NUMBER_OF, who)
    if worked and not said.strip():
        meant = sounds_like_them(who)
        if meant:
            who = meant
            worked, said, _ = run(NUMBER_OF, who)
    people = [line.split("\t") for line in said.splitlines() if "\t" in line]
    exact = [p for p in people if p[0].lower().split()[0] == who.lower().split()[0] or p[0].lower() == who.lower()] or people
    if not worked:
        tell(f"To {what_for} someone, let Terminal use Contacts in System Settings > Privacy & Security.")
        return who, None
    if not exact:
        if not quietly:
            tell(f"I don't see a number for {who} in Contacts.")
        return None, None
    if len({p[0] for p in exact}) > 1:
        tell("More than one match: " + ", ".join(sorted({p[0] for p in exact})[:4]) + ". Say the full name.")
        return who, None
    number = re.sub(r"[^\d+]", "", exact[0][1])
    return exact[0][0], f"+1{number}" if re.fullmatch(r"\d{10}", number) else number


def email_for(who):
    """(their name, their email) from Contacts, or (None, None) when that isn't clear."""
    for name in (who, None):
        name = name or sounds_like_them(who)
        said = run(EMAIL_OF, name)[1] if name else ""
        people = [line.split("\t") for line in said.splitlines() if "\t" in line and "@" in line]
        exact = [p for p in people if p[0].lower().split()[0] == name.lower().split()[0] or p[0].lower() == name.lower()] or people
        if len({p[0] for p in exact}) == 1:
            return exact[0][0], exact[0][1].strip()
        if people:
            return None, None
    return None, None


def text_message(what):
    """Gets a text ready in Messages. You press Return to send it."""
    import pyperclip

    who, words = what
    if words == "<this page>":
        import safari  # it needs this file too

        tab = safari.front_tab()
        if not tab or not tab["address"].startswith("http") or links.hands_off(tab["address"]) and "tradingview" not in tab["address"]:
            tell("Open the page in Safari first.")
            return False
        words = tab["address"]
    name, number = number_for(who)
    if not number:
        return False
    if words == "<picture>":  # it's on the clipboard, and a link can't carry one
        if scripts.command(["open", f"sms:{number}"], capture_output=True).returncode:
            return False
        tell(f"The picture's copied. Press Cmd+V to put it in your text to {name}, then Return to send it.", 8)
        return True
    if not words:  # "text mom": you write it
        if scripts.command(["open", f"sms:{number}"], capture_output=True).returncode:
            return False
        tell(f"Your texts with {name}. Say \u201ctype\u201d and then what you want to say. Return is yours to press.", 7)
        return True
    pyperclip.copy(words)
    if scripts.command(["open", f"sms:{number}&body={quote(words)}"], capture_output=True).returncode:
        return False
    tell(f"Your text to {name} is ready. Press Return to send it. If the box is empty, press Cmd+V first.", 8)
    return True


def apple_shortcut(name):
    """Runs something you made in the Mac's own Shortcuts app."""
    listed = [line for line in scripts.command(["shortcuts", "list"], capture_output=True, text=True).stdout.splitlines() if line.strip()]
    choice = max(listed, key=lambda each: links.likeness(name, each) + (0.3 if each.lower() == name.lower() else 0), default="")
    if not choice or links.likeness(name, choice) < 0.75:
        tell(f"There's no shortcut called {name} in the Shortcuts app.")
        return False
    tell(f"Running {choice}")
    subprocess.Popen(["shortcuts", "run", choice], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def refuse(why):
    tell(why)
    return False


def stop_shannon(_):
    global QUITTING
    QUITTING = True
    return True


def restart(_):
    """voice.py sees this and starts itself again with the newest files."""
    global QUITTING
    tell("Restarting. Give me a few seconds.")
    QUITTING = "restart"
    return True


AT_LOGIN = """
on run argv
    set theFile to item 1 of argv
    tell application "System Events"
        set mine to every login item whose path is theFile
        if item 2 of argv is "on" then
            if (count of mine) is 0 then make login item at end with properties {path:theFile, hidden:false}
        else
            repeat with one in mine
                delete one
            end repeat
        end if
        return (count of (every login item whose path is theFile)) as text
    end tell
end run
"""


def at_login(on):
    """"Shannon, start when I log in": puts Start Shannon in your Mac's list of things to open, or takes it out."""
    file = Path(__file__).resolve().parent / "Start Shannon.command"
    if not file.exists():
        tell("The Start Shannon file is missing from my folder, so I can't.")
        return False
    worked, count, _ = run(AT_LOGIN, file, "on" if on else "off")
    if worked and count.strip() == ("1" if on else "0"):
        tell("Done. I'll start when you log in." if on else "Okay, I won't start by myself anymore.")
        return True
    scripts.command(["open", "x-apple.systempreferences:com.apple.LoginItems-Settings.extension"], capture_output=True)
    tell("Your Mac wants you to do this one. Press + under Open at Login and pick Start Shannon in the shannon folder." if on else "Your Mac wants you to do this one. Pick Start Shannon under Open at Login and press the minus.", 12)
    return False


def show_help(what):
    """The whole list, or a few things that work where you are: "What can I say here?"."""
    if what:
        import tips

        menus = []
        if what == "here" and tips.place(controls.FRONT["app"], controls.FRONT["page"]) == "an app" and str(controls.FRONT.get("pid", "")).isdigit():
            try:
                menus = [item.name for item in buttons.menus(buttons.program(int(controls.FRONT["pid"]), controls.FRONT.get("name", "")))]
            except Exception:  # without its menus, the usual list will do
                pass
        words = tips.message(what, menus)
        hud.SAID.append(words)
        print(words)
        return hud.show(words, 25, lines=True)
    guide = Path(__file__).resolve().parent / "WHAT_TO_SAY.md"
    if guide.exists():
        scripts.command(["open", "-a", "TextEdit", str(guide)], capture_output=True)
    return speak("Here's the full list. You can ask me to open things, search, click, scroll, play, type, set timers and reminders, and show Claude what's on your screen.")


DOES = {
    "volume": volume, "media": media, "space": space, "playing": playing, "clipboard": clipboard, "text": text_message, "apple shortcut": apple_shortcut, "video": video, "scroll": scroll, "browser": browser, "map view": map_view, "find": find, "key": key, "type": type_words, "type mine": type_mine, "scratch": scratch, "dictation": dictation, "quit": quit_app, "close app": quit_app, "hide": hide,
    "window": window, "side by side": side_by_side, "paste into": paste_into, "desktop": desktop, "mission control": lambda _: scripts.command(["open", "-a", "Mission Control"], capture_output=True).returncode == 0, "last app": last_app, "bring back": bring_back,
    "system": system, "settings": settings, "brightness": brightness, "brightness to": brightness_to, "screenshot": screenshot, "file": file, "found again": found_again, "newest": newest, "copy newest": copy_newest, "say again": say_again, "quiet": quiet, "new folder": new_folder, "note": note, "timer": timer, "timers": timers, "later": later, "reminder": reminder, "reminder moved": reminder_moved, "reminder off": reminder_off,
    "awake": awake, "answer": answer, "refuse": refuse, "quit shannon": stop_shannon, "restart": restart, "help": show_help, "at login": at_login,
}
