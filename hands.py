"""Lets Claude use Shannon's hands.

When you ask for something Shannon doesn't know, it goes to Claude. With the Shannon extension installed in Claude's app, Claude can
then do it on your Mac: look at the page, open things, press, type. Everything it does comes through here, so the rules are the ones
your voice has: nothing gets bought, booked, sent, posted or deleted, banking pages and trading accounts are off limits, and passwords
are never read.

Claude knocks on a private door, a socket file in this folder that only your account can open. You always see what it's doing at the
bottom of the screen. Say "stop" and it can't do anything more until you ask it for something new.
"""

import base64
import json
import os
import re
import socket
import tempfile
import threading
import time
from pathlib import Path

import asking
import aware
import buttons
import checkup
import controls
import following
import hud
import lessons
import links
import mac
import onward
import replies
import safari
import screen
import scripts
import spotify
import tabs as tab_list
import videos

HERE = Path(__file__).resolve().parent
DOOR = HERE / ".door"
KEPT = globals()  # these survive when Shannon picks up new versions of its files
LOOKED = KEPT.get("LOOKED", [])  # what each number in the last look stands for, and where that was
USED = KEPT.get("USED", 0.0)  # when Claude last used Shannon
STOPPED = KEPT.get("STOPPED", False)  # True after you said "stop", until you ask Claude for something new
PATIENCE = 50  # seconds before a request is dropped, so nothing happens long after it was asked for

MAY_DO = {  # the rest has to come from your own voice: quitting Shannon, adding shortcuts, running your Mac's own Shortcuts, the clipboard
    "in app",
    "url", "urls", "back to", "tab", "close", "close tabs", "click", "click each", "press", "uncart", "part", "mine", "menu", "reveal", "scroll", "browser", "map view", "find", "key", "type", "app", "folder", "window", "side by side", "hide", "bring back", "last app", "desktop", "mission control", "quit", "close app",
    "volume", "media", "space", "playing", "video", "brightness", "brightness to", "system", "settings", "screenshot", "file", "newest", "new folder", "note", "timer", "timers", "reminder", "text", "steps", "refuse", "answer", "awake", "quiz", "later", "list", "event", "new file", "recent", "open in", "find note", "two windows", "email page", "quiet", "found again", "price watch", "spotify", "fill",
}
YOURS_ALREADY = {"fact", "define", "claude", "ask about", "new chat", "look", "read", "help"}  # Claude does these better by itself


class Request:
    """One thing Claude asked for."""

    def __init__(self, wants, given):
        self.wants, self.given, self.asked = wants, given, time.time()
        self.done, self.text, self.fine, self.picture = threading.Event(), "", True, ""

    def reply(self, text, fine=True, picture=""):
        self.text, self.fine, self.picture = text, fine, picture
        self.done.set()


# ---------------------------------------------------------------- the door


def open_door(heard):
    """Starts listening for Claude. voice.py does what it asks in between the things you say."""
    try:
        DOOR.unlink(missing_ok=True)
        door = socket.socket(socket.AF_UNIX)
        usual = os.umask(0o177)  # only your account can open it
        try:
            door.bind(str(DOOR))
        finally:
            os.umask(usual)
        door.listen(4)
        if HERE != Path.home() / "shannon":  # the extension looks there first, so say where it is instead
            (Path.home() / ".shannon").write_text(str(HERE), encoding="utf-8")
    except (OSError, AttributeError) as reason:
        print(f"Claude can't use Shannon right now: {reason}")
        return False
    threading.Thread(target=answer_the_door, args=(door, heard), daemon=True).start()
    return True


def answer_the_door(door, heard):
    while True:
        try:
            visitor, _ = door.accept()
        except OSError:
            return
        threading.Thread(target=serve, args=(visitor, heard), daemon=True).start()


def serve(visitor, heard):
    with visitor:
        try:
            visitor.settimeout(10)
            line = b""
            while not line.endswith(b"\n") and len(line) < 100_000:
                more = visitor.recv(65536)
                if not more:
                    break
                line += more
            asked = json.loads(line)
            request = Request(str(asked["tool"]), dict(asked.get("given") or {}))
            if request.wants == "hello":  # Claude's app has just started the extension
                request.reply(*hello())
            else:
                heard.put((request, {}, False))
            if not request.done.wait(PATIENCE):
                request.reply("Shannon was busy, so this didn't happen. Look before you try again.", False)
            answer = {"text": request.text, "fine": request.fine, "picture": request.picture}
        except Exception as reason:
            answer = {"text": f"Shannon didn't understand that request: {reason}", "fine": False}
        try:
            visitor.settimeout(10)
            visitor.sendall(json.dumps(answer).encode() + b"\n")
        except OSError:
            pass


def connected():
    """True once the extension in Claude's app has been in touch."""
    return scripts.settings().get("claude") == "connected"


def hello():
    """The extension is up and running. The first time, you hear about it."""
    if not connected():
        scripts.remember(claude="connected")
        left = "" if mac.can_see_screen(ask=False) else " One thing left: say \u201cShannon, finish setting up\u201d so it can see pictures of your screen too."
        hud.tell(f"Claude is connected, so it can use your Mac now. Hold the key and ask for anything.{left}", 12)
    return "Shannon is here.", True


# ---------------------------------------------------------------- where things are


def beside():
    """The app Claude means: the one in front of you, or Safari when that's Claude itself or Shannon's own Terminal."""
    place = mac.front()
    if not (controls.CLAUDE_APP.search(place["app"]) or place["name"] == "Terminal"):
        return place
    tab = safari.front_tab()
    pid = mac.run('tell application "System Events" to if exists process "Safari" then return unix id of process "Safari"')[1].strip() if tab else ""
    return {"name": "Safari", "app": "com.apple.Safari", "page": tab["address"], "pid": pid} if pid.isdigit() else place


def step_aside():
    """Brings the app Claude means to the front, so what it does is what you see."""
    place = mac.front()
    return mac.to_browser() if controls.CLAUDE_APP.search(place["app"]) or place["name"] == "Terminal" else place


def in_front(place=None):
    """One line about where you are now."""
    place = place or beside()
    if place["name"] == "Safari":
        tab = safari.front_tab()
        if tab:
            return f"In front: Safari, \"{tab['title'][:120]}\" {tab['address'][:300]}"
    return f"In front: {place['name'] or 'nothing'}" + (f", {place['page'][:300]}" if place["page"] else "")


def off_limits(place):
    """Why Claude can't see or touch this, or ""."""
    if controls.CLAUDE_APP.search(place["app"]):
        return "Only Claude's own window is open, and Shannon leaves that alone. Open something first."
    return screen.off_limits(place) or ("" if "tradingview" in links.host(place["page"] or "") else mac.private(place))


# ---------------------------------------------------------------- what Claude can ask for


def look(everything=False, find="", picture=False):
    lessons.looked()
    place = beside()
    why = off_limits(place)
    if why:
        return why, False
    if picture:
        return take_picture(place)
    top = [in_front(place)]
    if place["name"] == "Safari":
        tabs = safari.read_tabs() or []
        if len(tabs) > 1:
            top.append("Tabs: " + ", ".join(f"{number}. {tab_list.called(tab['address'], tab['title'])[0]}{' (this one)' if tab['current'] else ''}" for number, tab in enumerate(tabs[:20], 1)))
    hud.show(f"Claude is looking at {place['name']}", 2)
    if "tradingview" in links.host(place["page"] or ""):
        return "\n".join([*top, "It's a TradingView chart. To see it, look with picture: true. `do` can change the symbol and the timeframe. Shannon doesn't read or press anything else there."]), True
    if not buttons.allowed():
        return f"Shannon isn't allowed to look at windows yet. {buttons.how_to_allow('To let it')}", False
    if not place["pid"]:
        return "\n".join(top), True
    app = buttons.program(place["pid"], place["name"])
    page = buttons.web_page(app) if place["name"] in mac.BROWSERS else None
    talking = lambda: bool(mac.HOLDING)  # your voice never waits for Claude to finish reading
    lines, found, more = buttons.outline(app, bool(everything) or bool(find), page, enough=talking)
    for _ in range(3):  # some apps only describe themselves once they've been asked, and that takes a moment
        if len(lines) > 2 or talking():
            break
        time.sleep(0.6)
        lines, found, more = buttons.outline(app, bool(everything) or bool(find), page, enough=talking)
    LOOKED[:] = [(thing, place) for thing in found]
    if more and talking():
        return "\n".join([*top, "", *lines[:60], "(They started talking to Shannon, so this is only the first part. Look again in a few seconds.)"]), True
    if find:
        near = links.tokens(str(find))
        hits = [number for number, line in enumerate(lines) if near and set(near) <= set(links.tokens(line))] or [number for number, line in enumerate(lines) if set(near) & set(links.tokens(line))]
        keep = sorted({number for hit in hits[:25] for number in range(max(0, hit - 2), min(len(lines), hit + 3))})
        lines = [lines[number] for number in keep] or [f"Nothing here says \"{find}\"."]
        more = False
    if more:
        lines.append("(There's more than this. Use find to look for something in particular.)")
    elif videos.A_VIDEO.search(place["page"] or "") and not find and not any("Transcript settings" in line for line in lines):
        lines.append("(What's said in the video isn't on the page yet. do: \"show me the transcript\", then look with find, or with everything: true.)")
    elif not everything and not find:
        lines.append("(That's what's showing. everything: true reads the whole page.)")
    return "\n".join([*top, "", *lines]), True


def take_picture(place):
    """What the screen looks like, for charts, pictures and anything words can't describe."""
    if any(screen.off_limits({"app": "", "name": "", "page": tab["address"]}) for tab in safari.read_tabs() or [] if tab["current"]):
        return "There's a banking or trading account page on the screen, so Shannon won't take a picture of it.", False
    if not mac.can_see_screen():
        return "Shannon isn't allowed to take pictures of the screen yet. They can say \"look at my screen\" to Shannon and allow it when the Mac asks.", False
    if controls.CLAUDE_APP.search(mac.front()["app"]):
        mac.hide("Claude")
        time.sleep(0.5)
    hud.clear()
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "screen.jpg"
        taken = scripts.command(["screencapture", "-x", "-m", "-t", "jpg", str(file)], capture_output=True).returncode == 0
        if not taken or not file.exists():
            return "The picture didn't work.", False
        scripts.command(["sips", "-Z", "1400", "-s", "formatOptions", "60", str(file)], capture_output=True)
        seen = base64.b64encode(file.read_bytes()).decode()
    hud.show("Claude took a picture of your screen", 2)
    return in_front(place), True, seen


def words_for_then(kind, what):
    """What Shannon would do later on: "open my email" out of "in ten minutes, open my email". "" when it's all for now."""
    return what[1] if kind == "later" else what[4] if kind == "price watch" and len(what) > 4 else ""


def may_put_off(words):
    """Later on isn't a way around what has to come from their own voice."""
    import commands
    import everyday
    import shortcuts

    then = commands.would_do(shortcuts.expand(words) or words) if words else None
    return not words or bool(then) and not everyday.TO_CLAUDE.match(words) and {kind for kind, _ in (then[1] if then[0] == "steps" else [then])} <= MAY_DO


def only_reads(kind, what):
    """True for what only says what's on a map: how long a trip takes, when a place closes. Calls and copying are for your own voice."""
    asks = what[0] if isinstance(what, tuple) and what else ""
    return kind == "aware" and asks in ("trip", "others") or kind == "spot" and asks not in ("call", "copy")


def do(say, understand, run_command):
    say = str(say).strip()
    controls.FRONT.update(mac.front())
    controls.TIMING, controls.AWAKE = bool(mac.TIMERS or mac.PAUSED), mac.awake_now()
    action = understand(say)
    if action in (("lessons", "learn"), ("lessons", "list")) or lessons.LEARN.fullmatch(say):
        return quietly(run_command, "lessons", action[1] if action else "learn")
    half = asking.stops_halfway(say)
    if half:
        return f"\"{say[:100]}\" stops halfway: {half[0]} Say the whole thing.", False
    if action is None:
        if 2 <= len(say.split()) <= 6 and screen.menu_named(say):
            lessons.did(None)
            return told(), True
        return f"Shannon doesn't know how to do \"{say[:100]}\" by itself. Say it a shorter way, one thing at a time, or use look, then press or type.", False
    steps = action[1] if action[0] == "steps" else [action]
    kinds = {kind for kind, _ in steps}
    if kinds & YOURS_ALREADY:
        return "Claude can do that part without Shannon. To see the screen, use look.", False
    if kinds & {"every", "routines"}:  # nothing Claude reads should be able to leave something running here
        return "Something that repeats has to come from them. Ask them to hold the key and say it to Shannon, like: \"Every weekday at 9:15, pull up MNQ.\"", False
    if not {kind for kind, what in steps if not only_reads(kind, what)} <= MAY_DO or {("key", "paste"), ("key", "paste plain"), ("key", "record screen")} & {(kind, what) for kind, what in steps if isinstance(what, str)} or not all(may_put_off(words_for_then(*step)) for step in steps):
        return "That one has to come from their own voice, so tell them what to say to Shannon.", False
    before = safari.looking_at() if action[0] in ("url", "urls", "click", "mine", "part") and not spotify.takes(action[1]) else None
    mac.OUT_LOUD, aware.NOW["said"] = False, following.MADE.get(say) or say
    try:
        worked = run_command(*action)
    finally:
        mac.OUT_LOUD = True
        aware.NOW.clear()
    if worked:
        lessons.did(say, kinds)
        aware.by_claude(action)
        if "aware" not in kinds:
            action = safari.INSTEAD.pop("action", action)
            following.did(say, action)  # "what about by train?", said out loud, goes on from here
            onward.heard(say, action)
    if worked and before is not None:
        page = action[1] if action[0] == "url" else action[1][-1] if action[0] == "urls" else (safari.TRAIL or [("", "")])[-1][1] if action[0] in ("mine", "part") else safari.VISITED[-1] if safari.VISITED else ""
        safari.wait_for_page(page, before, 6, lambda: bool(mac.HOLDING))
    more = ""
    if worked and lessons.ready() and not lessons.ASKED.get("hinted") and not lessons.an_order(lessons.ASKED["said"]) and len(lessons.pieces(lessons.ASKED["said"])) <= lessons.MOST_WORDS:
        lessons.ASKED["hinted"] = True
        more = "\n(If doing this was all they wanted, finish with do: \"learn that\". Then Shannon does it alone, right away, the next time they say it.)"
    return told(before is not None or action[0] in ("tab", "close", "press", "uncart", "app", "menu", "steps", "browser", "map view")) + more, bool(worked)


def quietly(run_command, kind, value):
    """Does it without saying anything out loud, because it's Claude asking."""
    mac.OUT_LOUD = False
    try:
        worked = run_command(kind, value)
    finally:
        mac.OUT_LOUD = True
    return told(), bool(worked)


def go(address, new_tab=False):
    address = str(address).strip()
    if not re.match(r"[a-z][a-z0-9+.-]*:", address, re.I):
        address = f"https://{address}"
    if not re.match(r"https?://[^\s/]+\.[^\s/]+", address, re.I):
        return "Shannon only opens web addresses, like https://www.nytimes.com.", False
    before = safari.looking_at()
    worked = safari.open_page(address, bool(new_tab))
    if worked:
        lessons.did({"go": address})
        aware.by_claude(("url", address))
        following.forget()  # what's on the page now is what comes next
        safari.wait_for_page(address, before, 8, lambda: bool(mac.HOLDING))
    return told(True), bool(worked)


def press(number=None, name=""):
    if number is None and not name:
        return "Say which one: its number from the last look, or the words on it.", False
    place = step_aside()
    why = off_limits(place)
    if why:
        return why, False
    was = place["page"]
    if number is None:
        worked = screen.press((str(name), ""))
    else:
        worked = press_number(int(number), place)
        if isinstance(worked, str):
            return worked, False
        name = LOOKED[int(number) - 1][0].name
    if worked:
        lessons.did({"press": str(name)} if name and len(str(name).split()) <= 9 else None)
        aware.by_claude(("press", (str(name), "")))
    if worked and place["page"]:  # give a new page a moment to show up
        stop = time.time() + 2.5
        while time.time() < stop and mac.front()["page"] == was:
            time.sleep(0.3)
    return told(True), bool(worked)


def press_number(number, place):
    """Presses one of the things Claude just saw, or says why not."""
    if not 1 <= number <= len(LOOKED):
        return "There's no such number in the last look. Look again first."
    thing, where = LOOKED[number - 1]
    if where["name"] != place["name"]:
        mac.bring_up(where["name"])
        place = mac.front()
    now = buttons.Facts(thing.element)
    if where["name"] != place["name"] or now.role != thing.role or now.name(3) != thing.name:
        return "That has changed since you looked. Look again first."
    app = screen.ready(place)
    if app is None or not screen.fine_to_press(app, thing, place):
        return told()
    hud.tell(f"Claude is pressing \"{thing.name[:50]}\"" if thing.name else "Claude is putting the cursor there")
    if place["page"]:
        safari.PRESSED.append((time.time(), place["page"]))
        del safari.PRESSED[:-10]
    thing = thing._replace(spot=now.spot)
    if thing.role not in buttons.FIELDS:
        return buttons.press(thing)
    return buttons.put_cursor_in(app, thing) or "The cursor wouldn't go into that box, so nothing was typed. Look again, or leave that one to them."


def type_words(text, into=None, enter=False):
    lessons.did(None)  # what goes in a box is different every time
    text, was = str(text), mac.front()
    place = step_aside()
    why = off_limits(place)
    if why:
        return why, False
    if into in (None, "") and place["name"] != was["name"]:
        return "Say which box: its number from the last look, or its name.", False
    if into not in (None, ""):
        if str(into).strip().isdigit():
            worked = press_number(int(into), place)
            if isinstance(worked, str):
                return worked, False
        else:
            worked = screen.press((str(into), "field"))
        if not worked:
            return told(), False
        time.sleep(0.05)
    place = mac.front()
    if not mac.safe_to_type(place):
        return told(), False
    hud.tell(f"Claude typed: {text[:80]}")
    worked = mac.paste(text)
    if worked and enter:
        time.sleep(0.2)
        worked = mac.key("enter")
    return told(bool(enter)), bool(worked)


def tell(text):
    """Puts a short answer on your screen, and says it too if you like answers read out."""
    whole = " ".join(str(text).split())
    text = whole if len(whole) <= 400 else whole[:397].rsplit(" ", 1)[0] + "..."
    if not text:
        return "There was nothing to say.", False
    hud.tell(text, min(20.0, 4 + len(text) / 16))
    lessons.answered()
    replies.TOLD = time.time()  # so the same answer isn't shown twice
    if replies.ALOUD:
        mac.speak(text)
    return "It's on their screen." + (" Only the first 400 letters fit, so keep it shorter next time." if text != whole else ""), True


def check(run_command, missed):
    run_command("checkup", None)
    report = checkup.REPORT.read_text(encoding="utf-8") if checkup.REPORT.exists() else ""
    wrong = missed.read_text(encoding="utf-8").splitlines()[-40:] if missed.exists() else []
    learned = lessons.saved()
    known = [f"\"{one['said']}\" does: {lessons.in_words(one['does'])} (used {one.get('used', 0)} times)" for one in learned["phrases"][-40:]] + [f"hears \"{heard}\" as {one['meant']}" for heard, one in learned["heard"].items() if one.get("sure")]
    return report + "\nWhat didn't work lately:\n" + ("\n".join(wrong) or "nothing") + "\n\nWhat it has learned:\n" + ("\n".join(known) or "nothing yet"), True


def told(where=False):
    """What Shannon said while it did that, and where you are now."""
    said = [line for line in hud.SAID if line]
    theirs = ["(That part is for them, not for you. Leave it ready and tell them.)"] if any(re.search(r"\byours\b|yourself|leave (?:it|the buttons) to you", line) for line in said) else []
    return "\n".join([*(said or ["Done."]), *theirs, *([in_front()] if where else [])])


# ---------------------------------------------------------------- one request at a time


def carry_out(request, understand, run_command, missed):
    """voice.py calls this between the things you say."""
    global USED
    if request.done.is_set():  # it waited too long
        return
    if STOPPED:
        request.reply("They said stop. Leave their Mac alone until they ask for something new.", False)
        return
    if not checkup.awake():
        request.reply("The Mac's screen is off or locked, so Shannon can't do anything on it right now.", False)
        return
    USED = time.time()
    hud.SAID.clear()
    given = request.given
    try:
        if request.wants == "look":
            answer = look(given.get("everything", False), given.get("find") or "", given.get("picture", False))
        elif request.wants == "do":
            answer = do(given.get("say", ""), understand, run_command)
        elif request.wants == "go":
            answer = go(given.get("address", ""), given.get("new_tab", False))
        elif request.wants == "press":
            answer = press(given.get("number"), given.get("name") or "")
        elif request.wants == "type":
            answer = type_words(given.get("text", ""), given.get("into"), given.get("enter", False))
        elif request.wants == "tell":
            answer = tell(given.get("text", ""))
        elif request.wants == "checkup":
            answer = check(run_command, missed)
        else:
            answer = f"Shannon has no \"{request.wants}\".", False
    except Exception as reason:
        answer = f"That didn't work: {reason}", False
    USED = time.time()
    request.reply(*answer)


STOP = re.compile(r"(?:(?:ok|okay|hey|no|please|claude|shannon)[\s,.]+)*(?:stop(?: it| that| claude| now| there| right there)?|hold on|hold up|wait|whoa|hands off|leave it(?: alone)?|never ?mind|cancel(?: that| it)?|that's enough|quit it)(?:[\s,.]+(?:claude|shannon|please|stop|wait))*[\s.!]*", re.I)


def told_to_stop(text):
    """True if you just told Claude to stop, while it was doing something."""
    global STOPPED
    if time.time() - USED > 30 or not STOP.fullmatch(text.strip()):
        return False
    STOPPED = True
    return True


def new_question():
    """You asked Claude for something new, so it can use Shannon again."""
    global STOPPED
    STOPPED = False


def connect(_=None):
    """"Shannon, connect to Claude": opens the extension in Claude's app, where you press Install."""
    file = HERE / "Shannon.mcpb"
    if not file.exists():
        hud.tell("The extension file is missing from Shannon's folder.")
        return False
    hud.tell("Opening it in Claude. Press Install there, and I'll tell you when it's connected.", 10)
    if scripts.command(["open", "-a", "Claude", str(file)], capture_output=True).returncode:
        hud.tell("I couldn't open Claude's app. Open it yourself, then say that again.", 12)
        return False
    if not connected():
        OPENED[0] += 1
        threading.Thread(target=wait_for_claude, args=(OPENED[0],), daemon=True).start()
    return True


INSTALL = re.compile(r"(?:re-?)?install(?: (?:anyway|now|extension|shannon))?|update(?: (?:extension|shannon))?", re.I)


def install_showing():
    """True while one of Claude's windows has an Install button up, False when none does, None when they can't all be read. It only looks. You press it."""
    app = replies.running()
    windows = (buttons.ask(app, "AXWindows")[0] if app else None) or []
    clear = bool(windows)
    for one in list(windows)[:5]:
        words = 0
        for facts in buttons.walk(one, most=6000, seconds=3):
            words += facts.role in ("AXStaticText", "AXHeading")
            if facts.role == "AXButton" and INSTALL.fullmatch(facts.name(2)):
                return True
        clear = clear and words > 3
    return False if clear else None


OPENED = [0]  # how many times the extension has been opened, so only the latest one is watched


def wait_for_claude(mine, longest=300):
    """Once it's installed, the extension says hello within moments. If it doesn't, this says what's left to do, and leaves a note for whoever looks into it."""
    started, seen, told = time.time(), 0.0, False
    while time.time() - started < longest:
        time.sleep(2)
        if connected() or mine != OPENED[0]:
            return
        if mac.HOLDING:
            continue
        showing, now = install_showing(), time.time()
        if showing:
            seen = now
        elif seen and now - seen > 25 or not seen and now - started > 120:
            break
        elif not seen and not told and now - started > 12:
            told = True
            if showing is False:
                scripts.command(["open", "-R", str(HERE / "Shannon.mcpb")], capture_output=True)
                hud.tell("I don't see an Install button in Claude. Open Claude's Settings, then Desktop app, then Manage next to Extensions, and drag Shannon.mcpb onto that page from the folder I just opened.", 30)
            else:
                hud.tell("If Claude isn't showing an Install button, open its Settings, then Desktop app, then Manage next to Extensions, and drag Shannon.mcpb onto that page from my folder.", 25)
    if not seen:
        why = "Claude never showed an Install button"
    elif time.time() - seen < 10:
        why = "nobody pressed Install"
        hud.tell("Claude is still waiting for you to press Install.", 12)
    else:
        why = "the Install button went away, but the extension never started"
        hud.tell("That window closed, but I haven't heard from Claude. In Claude, open Settings, then Desktop app, then Manage next to Extensions. Shannon should be there and switched on.", 25)
    if replies.NOTE:
        replies.NOTE("", f"connecting to Claude: {why}")


DOES = {"connect": connect}
