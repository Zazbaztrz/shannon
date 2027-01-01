"""Works with what's on your screen: presses the button you name, reads pages aloud, and shows things to Claude.

buttons.py finds things in the window; the rules about what Shannon won't press live there too.
Nothing on your screen goes to Claude unless you ask about it, and never a banking page, a trading account or your passwords.
"""

import re
import time
from urllib.parse import parse_qs, quote

import aware
import buttons
import controls
import hud
import links
import mac
import onward
import replies
import safari
import scripts
import stocks
import videos
from hud import tell

KEPT = globals()  # these survive when Shannon picks up new versions of its files
NUMBERED = KEPT.get("NUMBERED", [])  # what each number on the screen points at

SECRETS = re.compile(r"1password|passwords|keychain|lastpass|bitwarden|dashlane", re.I)


def in_safari():
    """True when you mean the page in Safari: you're in it, or in Claude or Terminal beside it."""
    return bool(re.search(r"safari|claude|terminal|^$", controls.FRONT["app"], re.I))


# ---------------------------------------------------------------- pressing


def ready(place):
    """The app in front, ready to look through. None, after saying why, if Shannon shouldn't or can't."""
    why = mac.private(place)
    if not why and place["page"] and mac.PAYING.search(place["page"]):
        why = "This looks like a checkout page, so the buttons here are yours to press."
    if not why and place["name"] in mac.BROWSERS and not place["page"] and place["name"] != "Safari":
        why = f"I can't tell what site this is in {place['name']}, so I'll leave the buttons to you. Safari works."
    if not why and not place["pid"]:
        why = "I can't tell which app you're in."
    if why:
        tell(why)
        return None
    if not buttons.allowed():
        tell(buttons.how_to_allow("To press buttons"), 9)
        return None
    return buttons.program(place["pid"], place["name"])


def fine_to_press(app, thing, place):
    """False, after saying why, for anything you should press yourself."""
    if buttons.risky(thing.name, place["app"], place["page"]):
        tell(f"\"{thing.name[:50]}\" is yours to press.")
        return False
    if thing.role in ("AXCheckBox", "AXSwitch") and re.search(r"settings|preferences", place["app"] + place["name"], re.I):
        tell("Your Mac's own settings are yours to switch. I can open the page for you.")
        return False
    said = buttons.warning(app)
    if said and buttons.UNDONE.search(said) and not buttons.WAY_OUT.search(thing.name):
        tell("That pop-up can't be undone, so I'll leave it to you.")
        return False
    return True


TAKE_OUT = re.compile(r"(?:delete|remove)\b[\s:,]*(?:item\b)?[\s:,]*(?P<a>.*)|(?P<b>.+?)[\s:,]*\b(?:delete|remove)(?: item)?", re.I)


def take_out(words):
    """Takes something out of a store's cart, with the cart's own Delete or Remove button. words: what it is, "2" for the second one, or "". It can always go back in."""
    from html import unescape

    import wording

    place = mac.front()
    if place["name"] == "Terminal":
        place = mac.to_browser()
    page = place["page"]
    why = mac.private(place) or ("" if wording.A_CART.search(page) and not re.search(r"/check-?out(?!cart)|payment|billing|place-?order", page, re.I) else "That only works on a store's cart. Say \u201cgo to my Amazon cart\u201d first.")
    if why:
        tell(why)
        return False
    if not buttons.allowed():
        tell(buttons.how_to_allow("To press buttons"), 9)
        return False
    app, start, inside = buttons.program(place["pid"], place["name"]), time.time(), {}
    while not inside and time.time() - start < 6:  # the page may have only just opened
        there = [(thing, " ".join(unescape(unescape(unescape(thing.name))).split())) for thing in buttons.things(app, everything=True) if thing.role in ("AXButton", "AXLink")]
        later = {re.sub(r"^move to (?:cart|bag|basket)[\s:,]*", "", name, flags=re.I) for _, name in there if re.match(r"move to (?:cart|bag|basket)\b", name, re.I)}  # saved for later, further down the page
        for thing, name in there:
            named = TAKE_OUT.fullmatch(name)
            what = (named["a"] or named["b"] or "").strip() if named else ""
            if named and what not in later:
                inside.setdefault(what, thing)
        if not inside:
            time.sleep(0.4)
    if len(inside) > 1:
        inside.pop("", None)  # Walmart has one with no name too
    short = lambda name: " ".join(re.split(r" [-\u2013|(] |, ", name)[0].split()[:7]) or "it"
    names = list(inside)
    wanted = links.tokens(words)
    fits = [name for name in names if wanted and all(any(links.same_word(word, other) for other in links.tokens(name)) for word in wanted)]
    choice = (names[int(words) - 1] if 0 < int(words) <= len(names) else None) if words.isdigit() else fits[0] if fits else names[0] if len(names) == 1 and not wanted else None
    if choice is None:
        there = ", ".join(short(name) for name in names[:4])
        tell("I don't see anything to take out of this cart." if not names else f"Which one? There's {there}." if not wanted else f"I don't see {words if not words.isdigit() else 'number ' + words} in this cart. There's {there}.", 8)
        return False
    mac.wait_for_your_hand()
    if not buttons.press(inside[choice]):
        return False
    tell(f"Took {short(choice)} out of your cart.", 6)
    return True


def press(what, quiet=False):
    """Presses the button, box, tab or menu command you named. Returns None if there's nothing like it here."""
    said, hint = what
    place = mac.front()
    if place["name"] == "Terminal":  # that's Shannon's own window, so you mean the page beside it
        place = mac.to_browser()
    app = ready(place)
    if app is None:
        return False
    found = buttons.things(app)
    choice = buttons.best(found, said, hint)
    if not choice and controls.CLAUDE_APP.search(place["app"]):  # not in Claude, so try the page
        scripts.command(["open", "-a", "Safari"], capture_output=True)
        time.sleep(0.4)
        place = mac.front()
        app = ready(place)
        if app is None:
            return False
        found = buttons.things(app)
        choice = buttons.best(found, said, hint)
    if not choice and hint == "ad":
        tell("There's no ad to skip right now, or it can't be skipped yet.")
        return False
    if not choice and not quiet:  # it might need scrolling to
        choice = buttons.best(buttons.things(app, everything=True), said, hint)
    if choice:
        if not fine_to_press(app, choice, place):
            return False
        tell(f"Pressing \"{re.sub(r'Fetching results ?| *Learn more .*', '', buttons.apart(choice.name, said))[:60]}\"" if choice.name else "Putting the cursor there")
        if place["page"]:
            safari.PRESSED.append((time.time(), place["page"]))
            del safari.PRESSED[:-10]
        mac.wait_for_your_hand()
        if choice.role in buttons.FIELDS:
            return buttons.put_cursor_in(app, choice) or bool(tell(f"I couldn't get the cursor into {choice.name[:40] or 'that box'}. Click in it, then say \u201ctype\u201d and the words.", 7))
        return buttons.press(choice)
    item = buttons.pick_menu(buttons.menus(app), said, exact=True)
    if item:
        return use_menu(item, place)
    if quiet:
        return None
    if blocked():
        return False
    names = list(dict.fromkeys(t.name[:28] for t in found if t.role in buttons.PRESS and 0 < len(t.name) < 40))
    tell(f"I don't see \"{said}\" here." + (" I can see: " + ", ".join(names[:6]) if names else "") + " Say \"show numbers\" to number everything.", 7)
    return False


def in_the_way():
    """What Safari or an app wants to know before anything else works: ("\u201chomedepot.com\u201d would like to use your current location.", the button that says no). ("", None) when nothing does."""
    place = mac.front()
    app = buttons.program(place["pid"], place["name"]) if place["pid"] and buttons.allowed() and not mac.private(place) else None
    said = buttons.warning(app) if app else ""
    return said, next((thing for thing in buttons.things(app) if thing.role in buttons.PRESS and buttons.SAYS_NO.fullmatch(thing.name.strip())), None) if said else None


def say_no(_=None):
    """"Don't allow": turns down what's being asked. None when nothing is. Saying yes is always yours."""
    said, no = in_the_way()
    if not no:
        return None
    tell(f"Said no to this: {said[:110]}")
    return buttons.press(no)


def blocked():
    """Says what's in the way, when that's why something didn't work."""
    said, no = in_the_way()
    if said:
        tell(f"This has to be answered first: {said[:130]}" + (" Say \u201cdon't allow\u201d to turn it down. Yes is yours to press." if no else ""), 9)
    return bool(said)


def press_when_there(what, tries=16):
    """Presses something on a page that's still filling itself in. Says nothing if it never shows up."""
    for _ in range(tries):
        if mac.HOLDING:  # you're saying something else already
            return False
        if press(what, quiet=True):
            return True
        time.sleep(0.4)
    return False


def the_way_there(page, seconds=9):
    """Directions are up: says how long it takes. When Google Maps found several and asks which one, it goes with the first, which is one near you, and says so. The rest are kept for "the second one"."""
    another = onward.still_these(page)  # "the second one"
    if not another:
        onward.SEVERAL.clear()
    asked = {name: values[0] for name, values in parse_qs(page.partition("?")[2]).items()}
    start = time.time()
    for _ in range(24):
        if mac.called_away() or time.time() - start > seconds:
            return False
        place = mac.front()
        app = buttons.program(place["pid"], place["name"]) if place["pid"] and "/maps/dir" in place["page"] and buttons.allowed() else None
        typed, rows = buttons.asks_which(app) if app else ("", [])
        said = aware.the_way([thing.name for thing in buttons.things(app)], page) if app and not rows else ""
        if said:
            took = onward.SEVERAL and not another and onward.name_of_each()[0]
            said = f"{took}. {said} For another one, say \u201cwhat are the others?\u201d" if took else said
            return mac.speak(said) if aware.HOW_FAR.match(aware.NOW.get("said", "")) else tell(said, 7) or True
        if rows and not onward.SEVERAL and not mac.HOLDING:
            words = onward.in_short(typed)
            which = next((name for name in ("waypoints", "origin", "destination") if any(onward.in_short(part) == words for part in asked.get(name, "").split("|"))), "destination")
            onward.SEVERAL.update(rows=[row.name for row in rows], taken=0, asked=which, said=typed, time=time.time())
            tell(f"There are {len(rows)}, so I'm going with the first: {onward.name_of_each()[0]}", 6)
            mac.wait_for_your_hand()
            buttons.press(rows[0])
        time.sleep(0.35)
    return False


def use_menu(item, place):
    if buttons.risky(item.name, place["app"], place["page"]):
        tell(f"\"{item.name}\" is yours to choose.")
        return False
    tell(f"{item.menu} > {item.name}")
    return buttons.choose(item)


def menu(what):
    """"File menu, export as PDF" -> ("File", "export as PDF")."""
    where, said = what
    place = mac.front()
    if place["name"] == "Terminal":
        place = mac.to_browser()
    app = ready(place)
    if app is None:
        return False
    item = buttons.pick_menu(buttons.menus(app), said, where) or buttons.pick_menu(buttons.menus(app, deep=True), said, where)
    if item:
        return use_menu(item, place)
    tell(f"I don't see \"{said}\" in {place['name']}'s {where + ' ' if where else ''}menu.")
    return False


def menu_named(said):
    """The menu command with exactly this name in the app you're in: "New Private Window". Quick, and quiet when there isn't one."""
    place = controls.FRONT if controls.FRONT.get("pid") else mac.front()  # noticed as you started to talk
    if not worth_reading(place) or buttons.not_in_the_menus(place["pid"], said):
        return False
    item = buttons.pick_menu(buttons.menus(buttons.program(place["pid"], place["name"])), said, exact=True)
    return bool(item) and use_menu(item, place)


def worth_reading(place):
    """True for an app whose menu commands you can say by name."""
    return bool(place["pid"]) and not mac.private(place) and not controls.CLAUDE_APP.search(place["app"]) and buttons.allowed()


def notice(place):
    """Has a look at the menus while you're still talking."""
    try:
        if worth_reading(place):
            buttons.notice_menus(place["pid"], place["name"])
    except Exception:  # it only saves time, so it never matters
        pass


def reveal(said):
    """"Scroll to the reviews": moves the page until you can see it."""
    place = mac.front()
    app = ready(place)
    if app is None:
        return False
    found = buttons.things(app, everything=True)
    heads = [t for t in found if t.role == "AXHeading"]
    choice = buttons.best(heads, said) or buttons.best(found, said)
    if choice and buttons.show(choice):
        tell(f"Here's \"{choice.name[:50]}\"")
        return True
    tell(f"I don't see \"{said}\" on this page.")
    return False


# ---------------------------------------------------------------- numbers on the screen


def numbers(on):
    """Puts a number on everything you can press, for when a button has no name you can say."""
    NUMBERED.clear()
    controls.NUMBERS = 0
    hud.number([])
    if not on:
        return True
    place = mac.front()
    if place["name"] == "Terminal":
        place = mac.to_browser()
    app = ready(place)
    if app is None:
        return False
    if not hud.working():
        tell("I can't draw on your screen right now. Say the name of the button instead.")
        return False
    NUMBERED.extend(buttons.in_order(buttons.things(app))[:180])
    if not NUMBERED:
        tell("I don't see anything to press here.")
        return False
    hud.number([(t.spot[0], t.spot[1], number) for number, t in enumerate(NUMBERED, 1)])
    controls.NUMBERS = time.time()
    tell(f"Say a number from 1 to {len(NUMBERED)}, or \"hide numbers\".", 6)
    return True


def press_number(number):
    if not 1 <= number <= len(NUMBERED):
        tell(f"There's no {number}. They go up to {len(NUMBERED)}.")
        return False
    thing, place = NUMBERED[number - 1], mac.front()
    numbers(False)
    app = ready(place)
    if app is None or not fine_to_press(app, thing, place):
        return False
    tell(f"Pressing {number}: {thing.name[:50]}" if thing.name else f"Pressing {number}")
    if place["page"]:
        safari.PRESSED.append((time.time(), place["page"]))
    mac.wait_for_your_hand()
    return buttons.press(thing)


# ---------------------------------------------------------------- reading aloud

PAGE_TEXT = 'tell application "Safari" to return text of current tab of front window'


def page_text():
    worked, said, _ = mac.run(PAGE_TEXT)
    return re.sub(r"\n{3,}", "\n\n", said).strip() if worked and said != "missing value" else ""


def main_part(text):
    """Skips the menus at the top: starts at the first real paragraph."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    start = next((i for i, line in enumerate(lines) if len(line.split()) >= 20), 0)
    return "\n".join(line for line in lines[max(0, start - 2):] if len(line.split()) >= 5) or text


def read(what):
    if what == "stop":
        mac.hush()
        return True
    if what == "claude":
        return replies.read_it()
    if what == "clipboard":
        import pyperclip

        if mac.secret_copied():
            tell("That was copied from a password manager, so I won't read it out.")
            return False
        copied = pyperclip.paste() or ""
        return mac.speak(copied[:3000] if copied.strip() else "There's nothing copied, or it isn't words.")
    if what == "selection":
        words = "" if mac.private(mac.front()) else mac.selection()
        return mac.speak(words[:20_000]) if words else read("page")
    if what == "results":
        tab = safari.front_tab()
        found = safari.read_page(tab) if tab else []
        listed = ([link for link in found if link.kind == "video"] or [link for link in found if link.kind == "result"] or found)[:5]
        if not listed:
            tell("I don't see a list on this page.")
            return False
        return mac.speak(". ".join(f"{number}: {link.title[:90]}" for number, link in enumerate(listed, 1)) + '. Say "click" and a number.')
    text = main_part(page_text())
    if not text:
        tell("I can't read this page.")
        return False
    return mac.speak(text[:20_000])


# ---------------------------------------------------------------- showing things to Claude


def new_chat(question=""):
    """Opens a fresh chat in Claude's app with the question typed in, using Claude's own link for it. voice.py presses Return."""
    return scripts.command(["open", "claude://claude.ai/new" + (f"?q={quote(question[:10_000])}" if question else "")], capture_output=True).returncode == 0


def off_limits(place):
    """Why this can't go to Claude, or "" if it can. A TradingView chart is fine; an account page isn't."""
    if place["page"] and links.hands_off(place["page"]) and "tradingview" not in links.host(place["page"]):
        return "That's a banking or trading account page, so I won't send any of it."
    if SECRETS.search(place["app"]) or SECRETS.search(place["name"]):
        return "Your passwords are on the screen, so I won't send any of it."
    return ""


def page_for_claude(said_in_it=False):
    """The title, address and words of the page you're on, to go with "summarize this article". said_in_it: what's said in the video too, off its transcript."""
    tab = safari.front_tab()
    if not tab or not tab["address"].startswith("http"):
        return ""
    host = links.host(tab["address"])
    if links.hands_off(tab["address"]) and "tradingview" not in host:
        tell("That's a banking or trading page, so I didn't send any of it.")
        return ""
    about = f"The page I'm on: {tab['title']}\n{tab['address']}"
    if mac.VIDEO_SITES.search(host) or "tradingview" in host:
        words = videos.its_words(tab) if said_in_it and videos.A_VIDEO.search(tab["address"]) else ""
        return about + (f"\n\n{words}" if words else "")
    text = main_part(page_text())[:12_000]
    return about + (f"\n\nWhat it says:\n{text}" if text else "")


def for_claude(text):
    """What to send along with your message, when it's about something on your screen. "" when it isn't."""
    place = controls.FRONT
    if controls.CLAUDE_APP.search(place["app"]) or controls.NO_TYPING.search(place["app"]) or off_limits({"name": "", **place}):
        return ""
    if controls.about_this(text):
        words = mac.selection()
        if words:
            return f"What I have selected:\n{words[:12_000]}"
    browsing = place["app"] == "com.apple.Safari"
    if browsing and videos.about_it(text):  # "what did he just say?"
        return page_for_claude(True)
    if browsing and (controls.about_page(text) or stocks.about_it(text, place)):  # "summarize this article", "why is this down today?"
        return page_for_claude()
    if not browsing and place["app"] and controls.about_document(text):
        now = mac.front()
        words = buttons.says(buttons.program(now["pid"], now["name"])) if now["pid"] and buttons.allowed() else ""
        if len(words) > 40:
            return f"What's open in {now['name']}:\n{words}"
    return ""


def look(_question):
    """Copies a picture of your screen, for voice.py to paste into Claude with your question."""
    place = mac.front()
    why = off_limits(place) or next((off_limits({"app": "", "name": "", "page": tab["address"]}) for tab in safari.read_tabs() or [] if tab["current"] and links.hands_off(tab["address"])), "")
    if why:
        tell(why)
        return False
    if not mac.can_see_screen():
        return False
    hud.clear()
    if controls.CLAUDE_APP.search(place["app"]):  # you want it to see what's behind Claude, not Claude
        mac.hide("Claude")
        time.sleep(0.5)
    if scripts.command(["screencapture", "-x", "-c"], capture_output=True).returncode:
        tell("I couldn't take the picture.")
        return False
    return True


DOES = {
    "press": press, "uncart": take_out, "menu": menu, "reveal": reveal, "numbers": numbers, "press number": press_number, "read": read, "look": look,
}
