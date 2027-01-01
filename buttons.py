"""Buttons, boxes, tabs and menus of the app in front of you, so "click Save" and "File menu, export as PDF" work.

It reads them through the Mac's accessibility features, the way VoiceOver does, and presses only the one you named.
It never presses anything that buys, sells, sends, posts, submits, deletes or signs out, and it stays off trading, banking
and checkout pages, Terminal and password managers. Those are yours to press.
"""

import re
import time
from collections import namedtuple

import links
import scripts

Thing = namedtuple("Thing", "role name spot element")  # spot is (left, top, width, height) on the screen
Item = namedtuple("Item", "menu name element")

PRESS = {"AXButton", "AXLink", "AXMenuButton", "AXPopUpButton", "AXCheckBox", "AXRadioButton", "AXDisclosureTriangle", "AXMenuItem", "AXIncrementor", "AXSwitch", "AXTab"}
FIELDS = {"AXTextField", "AXTextArea", "AXComboBox", "AXSearchField"}
OTHER = {"AXRow", "AXCell", "AXStaticText", "AXImage", "AXHeading"}  # things you click even though they aren't buttons
KINDS = {  # what you called it -> what the Mac calls it
    "button": {"AXButton", "AXMenuButton", "AXPopUpButton", "AXLink"}, "icon": {"AXButton", "AXImage", "AXMenuButton"}, "link": {"AXLink"}, "tab": {"AXRadioButton", "AXTab", "AXButton"},
    "box": {"AXCheckBox", "AXTextField", "AXTextArea", "AXComboBox", "AXSearchField", "AXSwitch"}, "field": FIELDS, "bar": FIELDS, "switch": {"AXCheckBox", "AXSwitch"}, "menu": {"AXPopUpButton", "AXMenuButton", "AXButton"},
}

NEVER = (  # you press these yourself
    r"buy|sell|trade|short|order|re-?order|check ?out|pay|purchase|place|bid|book|reserve|rent|donate|tip|send|submit|post|repost|publish|tweet|comment|delete|remove|erase|discard|empty|trash|move to (?:the )?(?:trash|bin)|"
    r"unsubscribe|deactivate|close (?:my |your )?account|close all|sign ?out|log ?(?:out|off)|transfer|withdraw|deposit|wire|cash ?out|confirm|allow|always allow|approve|authori[sz]e|grant|accept (?:the )?terms|i agree|agree|"
    r"reset|clear (?:all |my |the )?(?:history|data|everything)|restart|reboot|shut ?down|uninstall|install|format|reveal|show password|upgrade|renew|start (?:my |your )?(?:free )?trial|add (?:a )?(?:card|payment)|cancel (?:my |your )?(?:subscription|membership|order|plan|trip|reservation)|call|facetime")
STARTS = re.compile(rf"^(?:{NEVER})\b", re.I)
HOLDS = re.compile(rf"\b(?:{NEVER})\b", re.I)
FINE = re.compile(r"^(?:(?:don['\u2019]?t|do not|never) allow\b|deny\b|order(?:ed)? by|sort|short(?:s|cuts?|er)\b|post(?:s|ed)\b|orders\b|comments\b|bookmarks?\b|place ?holder|places\b|call log|formatting|book club|tips\b|trade ?marks?|trending|log in|sign in|add a comment|(?:post|order|purchase|payment|trade|call|booking|transfer) (?:history|status|details|summary|number|tracking|info)\b|(?:view|see|show|read|open|sort|hide|track|find|search|filter)\b)", re.I)
SAYS_NO = re.compile(r"(?:(?:don['\u2019]?t|do not|never) allow|deny|block|decline|never for this website|not now|no,? thanks|no)", re.I)  # on the buttons of something that's asking for your location, your camera, notifications
UNDONE = re.compile(r"\b(?:delet\w+|eras\w+|permanent\w*|can(?:'|’)?t be undone|cannot be undone|undo this|lose|lost|discard\w*|purchas\w+|charged?|pay(?:ment)?|buy|order|send|submit\w*|remov\w+|sign(?:ed)? out|log(?:ged)? out|replace|overwrit\w+)\b", re.I)
WAY_OUT = re.compile(r"^(?:cancel|close|no\b|not now|don(?:'|’)?t (?!save)\w*|go back|back|keep|dismiss|later|maybe later|stay)", re.I)
MAILS = re.compile(r"mail|outlook|spark|superhuman", re.I)


def risky(name, app="", page=""):
    """True for a button you should press yourself."""
    plain = re.sub(r"\s+", " ", name).strip()
    if re.search(r"\b(?:show|reveal|view|copy|see) (?:the |my |your )?(?:password|passcode|card number)", plain, re.I):
        return True
    if re.match(r"add to (?:cart|bag|basket|queue|playlist|library|favou?rites|reading list)\b", plain, re.I) or FINE.match(plain):
        return False
    if re.match(r"reply\b", plain, re.I):
        return not (MAILS.search(app) or MAILS.search(links.host(page)))
    if re.match(r"subscribe\b", plain, re.I):
        return not links.host(page).endswith("youtube.com")
    return bool(STARTS.match(plain) or len(plain.split()) <= 4 and HOLDS.search(plain))


# ---------------------------------------------------------------- asking the Mac about one element

READ = ("AXRole", "AXSubrole", "AXTitle", "AXDescription", "AXValue", "AXHelp", "AXPlaceholderValue", "AXEnabled", "AXPosition", "AXSize", "AXChildren")


def plain(value):
    """Points and sizes become pairs. "It doesn't have one" becomes None."""
    kind = type(value).__name__
    if "AXValue" not in kind and not ("CFType" in kind and "AXValue " in str(value)):
        return value
    from ApplicationServices import AXValueGetType, AXValueGetValue

    kind = AXValueGetType(value)
    if kind not in (1, 2):  # 1 is a point, 2 is a size
        return None
    worked, pair = AXValueGetValue(value, kind, None)
    return tuple(pair) if worked else None


def ask(element, *names):
    """Several facts about one element, in one trip."""
    from ApplicationServices import AXUIElementCopyAttributeValue, AXUIElementCopyMultipleAttributeValues

    error, values = AXUIElementCopyMultipleAttributeValues(element, list(names), 0, None)
    if not error and values is not None and len(values) == len(names):
        return [plain(value) for value in values]
    if error in (-25202, -25204, -25211):  # it's gone, it's busy, or Shannon isn't allowed to look
        return [None] * len(names)
    answers = [AXUIElementCopyAttributeValue(element, name, None) for name in names]
    return [None if error else plain(value) for error, value in answers]


def words(value):
    return re.sub(r"\s+", " ", value).strip() if isinstance(value, str) else ""


class Facts:
    def __init__(self, element):
        role, kind, title, about, value, tip, hint, enabled, place, size, inside = ask(element, *READ)
        self.element, self.role, self.kind, self.enabled = element, role or "", kind or "", enabled is not False and enabled != 0
        self.title, self.about, self.value, self.tip, self.hint = words(title), words(about), value, words(tip), words(hint)
        self.spot = (*place, *size) if place and size else None
        self.inside = list(inside) if inside and not isinstance(inside, str) else []

    def name(self, deep=3):
        """What it says on it. Looks inside for the words when the button itself has none."""
        own = self.title or self.about or (words(self.value) if self.role not in FIELDS else "") or self.hint or self.tip
        if own or not deep:
            return own
        return " ".join(filter(None, (Facts(child).name(deep - 1) for child in self.inside[:6])))[:200]


def touches(spot, room):
    """True if any of it is inside that part of the screen."""
    left, top, wide, tall = spot
    return left < room[0] + room[2] and left + wide > room[0] and top < room[1] + room[3] and top + tall > room[1]


def walk(top, room=None, most=4000, seconds=2.5, backwards=False):
    """Everything under this element, in reading order. With a room, only what you can see. backwards: from the end, where pages put the menus that pop up."""
    waiting, seen, stop = [top], 0, time.time() + seconds
    while waiting and seen < most and time.time() < stop:
        facts = Facts(waiting.pop())
        seen += 1
        if room and facts.spot and facts.spot[2] > 0 and facts.spot[3] > 0 and not touches(facts.spot, room):
            continue
        yield facts
        waiting.extend(facts.inside if backwards else reversed(facts.inside))


# ---------------------------------------------------------------- what's in the window


MACOS = {}  # which macOS this is, looked up once


def version():
    """(27, 2) on macOS 27.2.1."""
    if "version" not in MACOS:
        try:
            said = scripts.command(["sw_vers", "-productVersion"], capture_output=True, text=True).stdout
        except OSError:
            said = ""
        MACOS["version"] = tuple(int(number) for number in re.findall(r"\d+", str(said or ""))[:2])
    return MACOS["version"]


def its_page():
    """What System Settings calls the page where you allow this. Apple has renamed it twice."""
    return "System & App Protection Override" if version() >= (27, 3) else "Device Control and Data Access" if version() >= (27,) else "Accessibility"


def allowed():
    """True if the Mac lets Shannon see, press and type."""
    from ApplicationServices import AXIsProcessTrusted

    return bool(AXIsProcessTrusted()) and not only_some_apps()


def only_some_apps():
    """From macOS 27.3 on there's also "Choose Apps". With that the Mac says yes when it's asked, but nothing Shannon types gets anywhere."""
    if version() < (27, 3):
        return False
    from ApplicationServices import AXIsProcessTrusted
    from Quartz import CGPreflightPostEventAccess

    return bool(AXIsProcessTrusted()) and not CGPreflightPostEventAccess()


def how_to_allow(why):
    """"To press buttons, turn Terminal on in System Settings > ...". From macOS 27.3 on, it has to be added there by hand."""
    if version() < (27, 3):
        return f"{why}, turn Terminal on in System Settings > Privacy & Security > {its_page()}."
    if only_some_apps():
        return f"{why}, I need more than Choose Apps. In System Settings > Privacy & Security > {its_page()}, take Terminal out with \u2212, add it again with +, and choose Override System Protections."
    return f"{why}, open System Settings > Privacy & Security > {its_page()}, press +, add Terminal, and choose Override System Protections."


def ask_for_it():
    """Makes the Mac ask you. From macOS 27.3 on it doesn't, so this opens the page where you add it."""
    if version() >= (27, 3):
        return scripts.command(["open", "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"], capture_output=True).returncode == 0
    from ApplicationServices import AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt

    AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: True})
    return True


def program(pid, name=""):
    from ApplicationServices import AXUIElementCreateApplication, AXUIElementSetAttributeValue, AXUIElementSetMessagingTimeout

    app = AXUIElementCreateApplication(int(pid))
    AXUIElementSetMessagingTimeout(app, 2.0)
    if re.search(r"chrome|edge|brave|arc|vivaldi|opera|spotify", name, re.I):
        AXUIElementSetAttributeValue(app, "AXEnhancedUserInterface", True)
    elif not re.search(r"safari|finder|notes|preview|settings|mail|messages|calendar", name, re.I):
        AXUIElementSetAttributeValue(app, "AXManualAccessibility", True)  # apps like Slack and Claude only describe themselves when asked
    return app


def window(app):
    """(the window you're in, its place on the screen)."""
    main, all_of_them = ask(app, "AXFocusedWindow", "AXWindows")
    if not main or Facts(main).role == "AXApplication":  # with the screen locked, the Mac hands back the app itself
        main = next(iter(all_of_them or []), None)
    return (main, Facts(main).spot) if main else (None, None)


def showing(pid):
    """How much of an app's biggest window you can see, from 0 to 1. None if it isn't on this desktop at all."""
    try:
        from Quartz import CGWindowListCopyWindowInfo, kCGNullWindowID, kCGWindowListExcludeDesktopElements, kCGWindowListOptionOnScreenOnly

        above, found = [], None
        for one in CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements, kCGNullWindowID) or []:  # from the front to the back
            place = one.get("kCGWindowBounds") or {}
            left, top, wide, tall = (float(place.get(side, 0)) for side in ("X", "Y", "Width", "Height"))
            if one.get("kCGWindowLayer") != 0 or not one.get("kCGWindowAlpha", 1) or wide * tall < 10_000:
                continue
            if int(one.get("kCGWindowOwnerPID", 0)) == int(pid):
                if found is None or wide * tall > found[0][2] * found[0][3]:
                    found = (left, top, wide, tall), list(above)
            else:
                above.append((left, top, wide, tall))
        if found is None:
            return None
        (left, top, wide, tall), covers = found
        spots = [(left + wide * (x + 0.5) / 24, top + tall * (y + 0.5) / 24) for x in range(24) for y in range(24)]
        return sum(not any(l <= x < l + w and t <= y < t + h for l, t, w, h in covers) for x, y in spots) / len(spots)
    except Exception:
        return None


def things(app, everything=False):
    """The buttons, links, boxes and rows in the window you're in. everything includes what you'd have to scroll to."""
    main, room = window(app)
    if not main:
        return []
    found = []
    for facts in walk(main, None if everything else room, most=9000 if everything else 4000, seconds=5 if everything else 2.5):
        if facts.role in PRESS | FIELDS | OTHER and facts.enabled:
            name = facts.name(3 if facts.role in PRESS | FIELDS else 2 if facts.role in ("AXRow", "AXCell") else 0)
            if name or facts.role in FIELDS:
                found.append(Thing(facts.role, name, facts.spot, facts.element))
    return found


def dropped(box, deep=2):
    """The rows of the list that's dropped down under a box: [Thing]. [] when there isn't one."""
    for part in map(Facts, box.inside if deep else ()):
        if part.role in ("AXTable", "AXOutline"):
            rows = [Thing("AXRow", row.name(2), row.spot, row.element) for row in map(Facts, part.inside) if row.role == "AXRow"]
            return [row for row in rows if row.name]
    return []


def asks_which(app):
    """(what's in the box, the rows under it) when a page wants to know which one you mean: "Did you mean Chick-fil-A, 12 Main St ...". ("", []) otherwise."""
    main, room = window(app)
    for facts in walk(main, room, most=2500, seconds=1.5) if main else ():
        rows = dropped(facts) if facts.role == "AXComboBox" else []
        if rows:
            typed = next((words(part.value) or part.name(0) for part in map(Facts, facts.inside) if part.role in FIELDS), "")
            return typed, rows
    return "", []


PLAYS = re.compile(r"(play|pause|replay)(?: keyboard shortcut k| \(k\))$", re.I)
CAPTIONS = re.compile(r"subtitles/closed captions(?: keyboard shortcut c| \(c\))?$", re.I)


def in_the_player(app, called, seconds=0.35):
    """A button in YouTube's player: (what it's called, True or False for on or off, None if it isn't that kind). None if it doesn't turn up that quickly."""
    main, room = window(app)
    for facts in walk(main, room, most=3000, seconds=seconds) if main else ():
        match = called.match(facts.name(0)) if facts.role in ("AXButton", "AXCheckBox") else None
        if match:
            return match, facts.value in (1, True, "1") if facts.role == "AXCheckBox" else None
    return None


def web_address(element):
    """Where a link goes. "" when it isn't a page."""
    address, = ask(element, "AXURL")
    address = str(address.absoluteString() if hasattr(address, "absoluteString") else address or "")
    return address if address.startswith("http") else ""


def links_in_view(app, places=False, whole=False):
    """[(what it says, its address, True for a headline)] for every link you can see right now, in reading order. places: the whole list beside a map, with the address and hours under each name. whole: what you'd have to scroll to as well."""
    main, room = window(app)
    room = None if places or whole else room
    waiting, found, stop = [(main, False)] if main else [], [], time.time() + 2.5
    while waiting and time.time() < stop:
        element, headline = waiting.pop()
        facts = Facts(element)
        if room and facts.spot and facts.spot[2] > 0 and facts.spot[3] > 0 and not touches(facts.spot, room):
            continue
        headline = headline or facts.role == "AXHeading"
        if facts.role in PRESS and re.match(r"why this ad\b", facts.name(4), re.I):  # Google puts that right after an ad, so the headline before it was one
            while found and not found.pop()[2]:
                pass
        if places and facts.kind == "AXDocumentArticle":
            parts = list(walk(element, most=90, seconds=0.6))
            link = next((part for part in parts if part.role == "AXLink"), None)
            address = web_address(link.element) if link else ""
            if address:
                found.append((" \u00b7 ".join(dict.fromkeys(filter(None, [link.name(4), *(words(part.value) or part.name(0) for part in parts if part.role in ("AXStaticText", "AXImage"))]))), address, True))
            continue
        if facts.role != "AXLink":
            waiting.extend((child, headline) for child in reversed(facts.inside))
            continue
        address = web_address(element)
        if address:
            found.append((facts.name(4), address, headline or any(Facts(child).role == "AXHeading" for child in facts.inside[:4])))
    return found


def after_heading(app, said, address):
    """(what it says, its address) for the first link of that kind under a heading: the top one of "Latest from Rick Shiels Golf"."""
    main, _ = window(app)
    under = False
    for facts in walk(main, most=9000, seconds=2.5) if main else ():
        if facts.role == "AXHeading" and re.match(said, facts.name(3), re.I):
            under = True
        elif under and facts.role == "AXLink":
            there = web_address(facts.element)
            if there and address in there:
                return facts.name(4), there
    return None


CALLED = {
    "AXButton": "button", "AXLink": "link", "AXMenuButton": "menu", "AXPopUpButton": "menu", "AXCheckBox": "checkbox", "AXSwitch": "switch", "AXRadioButton": "choice", "AXTab": "tab", "AXDisclosureTriangle": "arrow", "AXMenuItem": "menu command", "AXIncrementor": "stepper",
    "AXTextField": "box", "AXTextArea": "box", "AXComboBox": "box", "AXSearchField": "search box", "AXRow": "row",
}


def state(facts):
    """What's in a box, or whether something is ticked. A password box never says."""
    if facts.kind == "AXSecureTextField":
        return " (a password box)"
    if facts.role in ("AXCheckBox", "AXSwitch", "AXRadioButton"):
        return " (on)" if facts.value in (1, True, "1") else ""
    value = words(facts.value) if facts.role in FIELDS or facts.role == "AXPopUpButton" else ""
    if not value or value == facts.title:
        return ""
    most = 1500 if facts.role == "AXTextArea" else 200
    return f": {value[:most]}" + ("..." if len(value) > most else "")


def web_page(app):
    """The page inside a browser's window, without the browser's own buttons. None if there isn't one."""
    main, room = window(app)
    return next((facts.element for facts in walk(main, room, most=800, seconds=1.5) if facts.role == "AXWebArea"), None) if main else None


def page_area(app):
    """The part of a browser's window that shows the page: (left, top, width, height). The page itself can be much longer. None if there isn't one."""
    main, room = window(app)
    seen = None
    for facts in walk(main, room, most=800, seconds=1.5) if main else ():
        if facts.role == "AXScrollArea" and facts.spot:
            seen = facts.spot
        if facts.role == "AXWebArea":
            return seen or facts.spot and room and (max(facts.spot[0], room[0]), max(facts.spot[1], room[1]), min(facts.spot[2], room[2]), min(facts.spot[3], room[3]))
    return None


def outline(app, everything=False, top=None, most=180, letters=12_000, enough=lambda: False):
    """The window in reading order: its words, with a number in front of everything you can press or type in.

    Returns (lines, the things the numbers stand for, True if some was left out). Only what you can see, unless you ask for everything. enough() ends it early.
    """
    main, room = window(app)
    waiting = [(top or main, bool(top))] if main else []
    lines, found, used, talking, stop = [], [], 0, False, time.time() + (7 if everything else 3.5)
    while waiting and time.time() < stop and used < letters and not enough():
        element, on_a_page = waiting.pop()
        facts = Facts(element)
        if not everything and room and facts.spot and facts.spot[2] > 0 and facts.spot[3] > 0 and not touches(facts.spot, room):
            continue
        on_a_page = on_a_page or facts.role == "AXWebArea"
        if facts.role in PRESS | FIELDS or facts.role == "AXRow" and not on_a_page:
            name = facts.name(3)
            if facts.enabled and (name or facts.role in FIELDS) and len(found) < most:
                found.append(Thing(facts.role, name, facts.spot, facts.element))
                lines.append(f"[{len(found)}] {CALLED.get(facts.role, 'button')}" + (f' "{name}"' if name else "") + state(facts))
                used, talking = used + len(lines[-1]), False
                for row in dropped(facts) if facts.role == "AXComboBox" else ():
                    found.append(row)
                    lines.append(f"[{len(found)}] choice \"{row.name}\"")
                    used += len(lines[-1])
            continue
        if facts.role in ("AXStaticText", "AXHeading"):
            text = words(facts.value) or facts.name(3)
            if text and facts.role == "AXHeading":
                lines.append(f"# {text}")
            elif text and talking and len(lines[-1]) < 300:
                lines[-1] += f" {text}"
            elif text:
                lines.append(text)
            used, talking = used + len(text), bool(text) and facts.role != "AXHeading"
            continue
        if facts.role == "AXImage" and facts.name(0):
            lines.append(f"(picture: {facts.name(0)[:100]})")
            used, talking = used + len(lines[-1]), False
        waiting.extend((child, on_a_page) for child in reversed(facts.inside))
    return lines, found, bool(waiting)


def scrolled(app):
    """True if you've scrolled down the page you're on."""
    main, _ = window(app)
    for facts in walk(main, most=60, seconds=0.6) if main else ():
        if facts.role == "AXScrollArea":
            bar, = ask(facts.element, "AXVerticalScrollBar")
            value, = ask(bar, "AXValue") if bar else (None,)
            if isinstance(value, (int, float)):
                return value > 0.01
    return False


def to_the_top(app):
    """Goes back to the top of the page, by its own scroll bar. False when it doesn't have one."""
    from ApplicationServices import AXUIElementSetAttributeValue

    main, _ = window(app)
    for facts in walk(main, most=200, seconds=0.8) if main else ():
        if facts.role == "AXScrollArea":
            bar, = ask(facts.element, "AXVerticalScrollBar")
            return bool(bar) and AXUIElementSetAttributeValue(bar, "AXValue", 0.0) == 0
    return False


SKIP_AD = re.compile(r"skip(?: (?:the )?(?:ads?|advert\w*|video ad))?", re.I)


def apart(name, said):
    """"Cheapestfrom 423 US dollars" -> "Cheapest from 423 US dollars", when that's what was said. Some pages run the words on a button together. "Saved" isn't "save"."""
    rest = name[len(said) :]
    return f"{name[: len(said)]} {rest}" if len(said) >= 4 and name.lower().startswith(said.lower()) and re.match(r"[A-Z$\d]|(?:from|to|with|off|per|for|and|opens|more|new)\b", rest) else name


def best(found, said, hint=""):
    """The one you named, or None if nothing is close enough. Wrong presses cost more than a miss, so it's strict."""
    said = said.strip(" ,.?!")
    wanted, choice, top = links.tokens(said), None, 0.0
    if hint == "ad":  # not YouTube's "Skip navigation"
        return next((thing for thing in found if thing.role in PRESS and SKIP_AD.fullmatch(thing.name.strip())), None)
    if hint in ("field", "bar", "box") and re.fullmatch(r"(?:the )?(?:search|text|message|input|address)?", said, re.I):
        fields = [t for t in found if t.role in FIELDS]
        named = [t for t in fields if said and links.likeness(said, t.name) > 0.7]
        return (named or fields or [None])[0]
    for thing in found:
        called = apart(thing.name, said)
        name = links.tokens(called)
        if not name:
            continue
        score = links.likeness(said, called)
        score += 0.3 if name == wanted else 0.1 if name[: len(wanted)] == wanted else 0
        score -= 0.12 if thing.role in OTHER else 0
        score -= 0.3 if len(wanted) < 3 and len(name) > len(wanted) + 3 and name[: len(wanted)] != wanted else 0  # "next" isn't "What comes next for the Fed"
        score += 0.06 if hint and thing.role in KINDS.get(hint, ()) else 0
        if score > top + 1e-9:
            choice, top = thing, score
    return choice if top >= 0.78 else None


def warning(app):
    """What a pop-up in front of you says, or "" if there isn't one."""
    main, _ = window(app)
    if not main:
        return ""
    here = Facts(main)
    boxes = [here] if here.kind in ("AXDialog", "AXSystemDialog", "AXFloatingWindow") else [f for f in (Facts(child) for child in here.inside[:40]) if f.role == "AXSheet" or f.kind in ("AXDialog", "AXApplicationAlert", "AXApplicationAlertDialog", "AXApplicationDialog")]
    said = []
    for box in boxes[:2]:
        said += [f.name(0) for f in walk(box.element, most=300, seconds=1) if f.role in ("AXStaticText", "AXHeading")]
    return " ".join(said)[:2000]


def press(thing):
    """Presses it, or clicks right on it when it isn't really a button. Fields get the cursor."""
    from ApplicationServices import AXUIElementPerformAction, AXUIElementSetAttributeValue

    if thing.role in FIELDS:
        if AXUIElementSetAttributeValue(thing.element, "AXFocused", True) == 0:
            return True
    elif thing.role not in OTHER:
        error = AXUIElementPerformAction(thing.element, "AXPress")
        if error == 0 or error == -25204 and thing.role in ("AXPopUpButton", "AXMenuButton"):  # a menu that opens keeps the Mac busy
            return True
    return click_at(thing.spot)


def is_on(thing):
    """True or False for a switch, or for something on a menu that gets a check mark. None when it isn't that kind."""
    value, mark = ask(thing.element, "AXValue", "AXMenuItemMarkChar")
    return bool(mark) if isinstance(mark, str) and mark else value in (1, True, "1") if isinstance(value, (int, bool)) or value in ("0", "1") else None


def pass_over(spot):
    """Moves the pointer across a spot and puts it back, for things that only show when it's there."""
    from pynput.mouse import Controller

    mouse = Controller()
    before = mouse.position
    middle = spot[0] + spot[2] / 2, spot[1] + spot[3] / 2
    for away in (0, 4, 8):
        mouse.position = (middle[0] + away, middle[1] + away)
        time.sleep(0.03)
    time.sleep(0.12)
    mouse.position = before


def click_at(spot, right=False):
    if not spot or spot[2] <= 0 or spot[3] <= 0:
        return False
    from pynput.mouse import Button, Controller

    mouse = Controller()
    before = mouse.position
    mouse.position = (spot[0] + spot[2] / 2, spot[1] + spot[3] / 2)
    time.sleep(0.08)
    mouse.click(Button.right if right else Button.left)
    time.sleep(0.08)
    mouse.position = before
    return True


def cursor_in(app, thing):
    """True when the cursor is in that box. None when the app won't say where it is."""
    here, = ask(app, "AXFocusedUIElement")
    if here is None:
        return None
    if here == thing.element:
        return True
    facts = Facts(here)
    if facts.role not in FIELDS or not facts.spot or not thing.spot:
        return facts.role == thing.role and facts.name(3) == thing.name
    inside = lambda one, other: other[0] - 4 <= one[0] + one[2] / 2 <= other[0] + other[2] + 4 and other[1] - 4 <= one[1] + one[3] / 2 <= other[1] + other[3] + 4
    return inside(facts.spot, thing.spot) or inside(thing.spot, facts.spot)


def put_cursor_in(app, thing, seconds=0.6):
    """Puts the cursor in a box and waits until it's there. Pages can take a moment, and words typed too early land in the box you were in before."""
    room = window(app)[1]
    for way in (press, lambda one: bool(one.spot) and (not room or touches(one.spot, room)) and click_at(one.spot)):
        if not way(thing):
            continue
        until = time.time() + seconds
        there = cursor_in(app, thing)
        while not there and time.time() < until:
            time.sleep(0.04)
            there = cursor_in(app, thing)
        if there or there is None:
            return True
    return False


def show(thing):
    """Scrolls the page until you can see it."""
    from ApplicationServices import AXUIElementPerformAction

    return AXUIElementPerformAction(thing.element, "AXScrollToVisible") == 0


def in_order(found):
    """What gets a number: things you can press or type in, top to bottom, one number for each spot."""
    kept = []
    for thing in found:
        if thing.role in OTHER and thing.role not in ("AXRow",) or not thing.spot or thing.spot[2] < 5 or thing.spot[3] < 5:
            continue
        middle = (thing.spot[0] + thing.spot[2] / 2, thing.spot[1] + thing.spot[3] / 2)
        if not any(abs(middle[0] - k[0]) < 8 and abs(middle[1] - k[1]) < 8 for k, _ in kept):
            kept.append((middle, thing))
    return [thing for _, thing in sorted(kept, key=lambda pair: (round(pair[1].spot[1] / 14), pair[1].spot[0]))]


# ---------------------------------------------------------------- where you're typing, and what it says


def typing_in(app):
    """The box your cursor is in: (kind of box, True if it's for a password)."""
    here, = ask(app, "AXFocusedUIElement") if app else (None,)
    if here is None:
        return "", False
    role, kind = ask(here, "AXRole", "AXSubrole")
    return role or "", kind == "AXSecureTextField"


def says(app, most=12_000):
    """The words in the window: the document you're in, or everything written there."""
    main, _ = window(app)
    if not main:
        return ""
    lines, areas = [], []
    for facts in walk(main, most=6000, seconds=3):
        if facts.role == "AXTextArea" and isinstance(facts.value, str) and facts.kind != "AXSecureTextField":
            areas.append(facts.value)
        elif facts.role in ("AXStaticText", "AXHeading"):
            lines.append(words(facts.value) or facts.name(0))
    longest = max(areas, key=len, default="")
    return (longest if len(longest) > 200 else "\n".join(line for line in lines if line))[:most]


# ---------------------------------------------------------------- menus


def menus(app, deep=False, only=""):
    """Every command in the menu bar you could choose right now, except the Apple menu's. only: just that menu."""
    for _ in range(2):  # a busy app doesn't answer the first time
        bar, = ask(app, "AXMenuBar")
        heads = (ask(bar, "AXChildren")[0] or [])[1:] if bar else []
        if heads:
            break
    found, stop = [], time.time() + 2.5

    def read(menu, element, depth):
        for piece in ask(element, "AXChildren")[0] or []:
            if time.time() > stop:
                return
            role, title, enabled, inside = ask(piece, "AXRole", "AXTitle", "AXEnabled", "AXChildren")
            if role == "AXMenu":
                read(menu, piece, depth)
            elif role == "AXMenuItem" and words(title):
                if inside and depth < (2 if deep else 1):
                    read(f"{menu} {words(title)}", piece, depth + 1)
                elif enabled is not False and enabled != 0 and not inside:
                    found.append(Item(menu, words(title), piece))

    for head in heads:
        name = words(ask(head, "AXTitle")[0])
        if not only or name == only:
            read(name, head, 0)
    return found


def tidy(name):
    return " ".join(links.tokens(re.sub(r"&", " and ", name)))


def bare(name):
    """Without the little words, so "merge all my windows" is Merge All Windows, and "pin this tab" is Pin Tab."""
    return " ".join(word for word in tidy(name).split() if word not in ("the", "a", "an", "my", "this", "that", "these", "current", "to", "for", "me", "please"))


NOTICED = {}  # {an app: (when, the names of its menu commands)}


def notice_menus(pid, name):
    """Reads an app's menus while you're still talking, so a message for Claude doesn't have to wait for that."""
    if time.time() - NOTICED.get(pid, (0,))[0] > 120:
        start = time.time()
        found = menus(program(pid, name))
        if found and time.time() - start < 2.5:  # longer than that and it didn't get to the end
            NOTICED[pid] = time.time(), {name for item in found for name in (tidy(item.name), bare(item.name))}


def not_in_the_menus(pid, said):
    """True if Shannon has just read this app's menus and nothing in them has that name."""
    when, names = NOTICED.get(pid, (0, ()))
    return time.time() - when < 300 and tidy(said) not in names and bare(said) not in names


def pick_menu(found, said, menu="", exact=False):
    """The menu command you named. exact means every word has to match, for when you didn't say it was a menu."""
    wanted = tidy(said)
    pool = [item for item in found if not menu or tidy(menu) in tidy(item.menu).split() or tidy(menu) == tidy(item.menu)]
    same = [item for item in pool if tidy(item.name) == wanted] or [item for item in pool if len(bare(said).split()) > 1 and bare(item.name) == bare(said)]
    if same or exact or not wanted:
        return same[0] if same and (len(same) == 1 or menu or not exact) else None
    ranked = sorted(((links.likeness(said, item.name), -place, item) for place, item in enumerate(pool)), key=lambda r: r[:2], reverse=True)
    return ranked[0][2] if ranked and ranked[0][0] >= 0.8 else None


def choose(item):
    from ApplicationServices import AXUIElementPerformAction

    return AXUIElementPerformAction(item.element, "AXPress") == 0
