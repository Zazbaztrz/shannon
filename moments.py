"""What Shannon does when something else happens: "whenever I open TradingView, turn on do not disturb", "when I open my laptop in the morning, pull up my charts",
"when I close Zoom, play my liked songs", "remind me to check my stops when I open TradingView", "when my battery gets to 20 percent, let me know".

They're kept with the routines (routines.py), so "what do you do every day?", "cancel that" and "stop doing that when I open Zoom" work on them too.
Nothing gets looked at unless you've set one up. Only you can: Claude can't, so nothing it reads could leave something running here.
"""

import re
import subprocess
import time
from datetime import datetime
from urllib.parse import urlparse

import controls

KEPT = globals()  # these survive when Shannon picks up new versions of its files
WHENEVER = r"(?:when(?:ever)?|every ?time|each time|any ?time|as soon as|once|if|the (?:second|minute|moment)(?: that)?|(?P<next>(?:the )?next time)(?: that)?)"
OPENS = r"(?:open(?: up)?|launch|start(?: up)?|go (?:to|on(?:to)?)|pull up|bring up|get on(?:to)?|hop on(?:to)?|log ?(?:in ?to|on ?to)|switch to|am (?:on|in)|'m (?:on|in))"
SHUTS = r"(?:close(?: out)?(?: of)?|quit|exit|leave|get (?:off|out)(?: of)?|shut(?: down)?|am done (?:with|on|in)|'m done (?:with|on|in)|finish(?: up)?(?: with)?)"
MAC = r"(?:(?:my|the|this) )?(?:mac(?: ?book)?(?: air| pro)?|laptop|computer)"
MORNING = r"(?P<am>(?:,? (?:in the morning|each morning|every morning|(?:for the )?first (?:thing|time)(?: (?:in the morning|each day|that day|every day|of the day))?|first))?)"
AMOUNT = r"(?P<n>low|\d{1,2}|ten|fifteen|twenty(?:[ -]five)?|thirty(?:[ -]five)?|forty|fifty|sixty|seventy|eighty|ninety)(?: ?%| percent)?"
SETS_OFF = [(re.compile(rf"{WHENEVER} {words}", re.I), when) for words, when in (  # what has to happen
    (rf"i (?:open(?: up)?|wake(?: up)?|start(?: up)?|turn on|get (?:on|back on)|log ?(?:in ?to|on ?to)|unlock|come back to|sit down at) {MAC}(?: up)?{MORNING}", "wake"),
    (rf"{MAC} (?:wakes(?: up)?|turns on|comes on|starts(?: up)?|opens){MORNING}", "wake"),
    (rf"(?:(?:my|the) battery|{MAC}(?:'s battery)?)(?: level| life)? (?:is|gets?|goes|drops?|falls?|hits?|reaches|runs)(?: down)?(?: to| below| under| at| past| less than)? {AMOUNT}(?: (?:battery|left|charge))?", "battery"),
    (rf"i plug(?: in)?(?: {MAC}| (?:my|the) charger| it)?(?: in)?|{MAC} (?:is|gets) plugged in", "plugged in"),
    (rf"i unplug(?: {MAC}| (?:my|the) charger| it)?|{MAC} (?:is|gets) unplugged", "unplugged"),
    (rf"i ?{SHUTS} (?P<x>\S.{{0,38}}?)", "close"),
    (rf"i ?{OPENS} (?P<x>\S.{{0,38}}?)", "open"),
)]
SAY_SO = re.compile(r"(?:(?:please|just|then)[\s,]+)*(?:let me know|tell me|warn me|notify me|give me a heads[- ]?up|say so|say something|alert me|remind me)(?: (?:about it|that|please))*", re.I)
A_REMINDER = re.compile(r"(?:(?:please|then|can you|could you)[\s,]+)*remind me (?:to|about|that) (?P<x>\S.+)", re.I)
RUNS_AS = {"visualstudiocode": "code", "zoom": "zoomus", "iterm": "iterm2", "finalcut": "finalcutpro"}  # what an app is called while it's running, where that's different
AGAIN = 10 * 60  # seconds away from an app or a site before going there counts as opening it again
ASLEEP = 120  # a gap this long between two looks means the Mac was asleep
POWER_EVERY = 60


def full(pattern, text):
    return re.fullmatch(pattern, text, re.I)


def plain(name):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\.app$", "", name.lower()))


# ---------------------------------------------------------------- what you mean


def what_opens(name):
    """{"name": "Zoom"} for an app you have, {"name": "TradingView", "site": "www.tradingview.com"} for a site, or None."""
    import commands

    name = re.sub(r"^(?:the|my) |(?: (?:app|website|site|page|tab|up|again))+$", "", name.strip(" ,."), flags=re.I)
    if not name or re.fullmatch(r"(?:it|this|that|them|a|an|one|something|anything|everything|mouth|eyes|door|window|tab|file|position|trade|safari)", name, re.I):
        return {"name": "Safari"} if name.lower() == "safari" else None
    app = commands.app_named(name)
    if app:
        return {"name": "Zoom" if app == "zoom.us" else app}
    there = commands.opens(name)
    if there and there[0] == "app":
        return {"name": there[1]}
    if there and there[0] == "url" and "google.com/search" not in there[1]:
        address = urlparse(there[1])
        path = "/" + address.path.strip("/").split("/")[0] if re.search(r"(?:^|\.)google\.com$", address.netloc) and address.path.strip("/") else ""  # Google Docs and Google Sheets are on one site
        return {"name": name if name[:1].isupper() or " " in name else name.capitalize(), "site": address.netloc + path}
    return None


def what_happens(words):
    """The thing that sets it off: {"when": "open", "name": "Zoom"}, or None."""
    for shape, when in SETS_OFF:
        match = shape.fullmatch(words.strip(" ,"))
        if not match:
            continue
        said, once = match.groupdict(), {"once": True} if match["next"] else {}
        if when in ("open", "close"):
            thing = what_opens(said["x"])
            if not thing or when == "close" and "site" in thing:
                return None
            return {"when": when, **thing, **once}
        if when == "battery":
            level = 20 if said["n"].lower() == "low" else int(controls.number(said["n"]) or 0)
            return {"when": when, "at": level, **once} if 1 <= level <= 95 else None
        return {"when": when, **({"morning": True} if said.get("am") else {}), **once}
    return None


def about(text, by_name=False):
    """("every", ("moment", what sets it off, what to do)), ("refuse", why), or None when that isn't what you're asking."""
    import everyday

    if not re.search(rf"\b{WHENEVER.replace('?P<next>', '?:')} (?:i\b|(?:my|the|this) (?:mac|laptop|computer|battery))", text, re.I) or re.search(r"\?\s*$", text) or not 5 <= len(text.split()) <= 26:
        return None
    halves = []
    for gap in re.finditer(r"[\s,]+", text):
        before, after = text[: gap.start()], text[gap.end():]
        if re.match(rf"{WHENEVER} ", after, re.I):
            halves.append((after, before))
        elif re.match(rf"{WHENEVER} ", before, re.I):
            halves.append((before, after))
    refusal = None
    for when, does in sorted(halves, key=lambda half: -len(half[0])):  # "open Google Drive" before "open Google"
        doing = everyday.DOING.match(does) or everyday.TO_CLAUDE.match(does)
        if not doing and not SAY_SO.fullmatch(does) and not A_REMINDER.fullmatch(does) or re.match(r"(?:and|then|also)\b", does, re.I):
            continue
        trigger = what_happens(when)
        if not trigger:
            continue
        if A_REMINDER.fullmatch(does):
            return "every", ("moment", trigger, does)
        if SAY_SO.fullmatch(does):
            if trigger["when"] in ("battery", "plugged in", "unplugged"):
                return "every", ("moment", trigger, does)
            continue
        waits, said, _ = everyday.can_wait(does, by_name) or (None, None, None)
        if waits == "do":
            return "every", ("moment", trigger, re.sub(r"^Shannon, ", "", said))
        refusal = refusal or waits and (waits, said)
    return refusal


ANYMORE = r"(?:[\s,]+(?:anymore|any more|now|again|please))*"
STOP = r"(?:stop|quit|don't|do not|no more|you can stop|you don't (?:have|need) to|cancel|forget|delete|remove|get rid of)"


def looking_after(text, kept):
    """"Stop doing that when I open Slack", for one that's set up."""
    names = [one["at"].get("name", "") for one in kept if isinstance(one["at"], dict)]
    if not names:
        return None
    match = full(rf"{STOP}\b.*?\b(?:when(?:ever)?|every ?time|each time|any ?time) (?P<w>i .+?|my .+?){ANYMORE}", text)
    trigger = match and what_happens(f"when {match['w']}")
    if not trigger:
        return None
    if trigger.get("name"):
        return ("routines", ("stop", trigger["name"])) if trigger["name"] in names else None
    same = [one for one in kept if isinstance(one["at"], dict) and one["at"]["when"] == trigger["when"]]
    return ("routines", ("stop", same[0]["does"])) if same else None


# ---------------------------------------------------------------- saying it


def spoken(one):
    at, does = one["at"], one["does"][:1].lower() + one["does"][1:]
    start = "The next time" if at.get("once") else "Whenever"
    happens = {
        "open": f"you open {at.get('name')}", "close": f"you close {at.get('name')}", "wake": "you open your Mac" + (" in the morning" if at.get("morning") else ""),
        "battery": f"your battery gets down to {at.get('at')} percent", "plugged in": "you plug in your Mac", "unplugged": "you unplug your Mac",
    }[at["when"]]
    return f"{start} {happens}: {does}"


def words_of(one):
    """What you might call it when you want it to stop."""
    return f"{one['at'].get('name', '')} {one['at']['when']}" if isinstance(one["at"], dict) else ""


# ---------------------------------------------------------------- noticing


def same_app(wanted, running):
    """"Zoom" is "zoom.us" while it runs, and "Visual Studio Code" is "Code"."""
    one, other = plain(wanted), plain(running)
    return bool(one and other) and (one == other or RUNS_AS.get(one) == other or len(one) >= 4 and other.startswith(one) or len(other) >= 5 and one.endswith(other))


def there(at, front):
    """True when that app or site is what's in front of you."""
    if "site" in at:
        page = urlparse(front.get("page") or "")
        host, _, path = at["site"].partition("/")
        bare = lambda name: re.sub(r"^www\.", "", name.lower())
        return bare(page.netloc) == bare(host) and (not path or page.path.lstrip("/").startswith(path))
    return same_app(at["name"], front.get("name") or "")


class Around:
    """What was going on at the last look, so it can tell what's new."""

    def __init__(self):
        self.last = 0.0  # when it last looked
        self.seen = {}  # {what it's waiting for: when that was last in front of you}
        self.running, self.slept, self.power = None, False, None

    def look(self, kept, now, front, running, idle, power):
        """The ones to do now. It never goes off for what was there already when it started looking."""
        first, gap = not self.last, now - self.last
        self.slept = not first and (self.slept or gap >= ASLEEP)
        opened_up = self.slept and idle < 20  # it can wake for a minute by itself with the lid closed, so wait until you touch it
        ready = []
        for one in kept:
            at = one["at"]
            if not isinstance(at, dict):
                continue
            if at["when"] == "open":
                key = at.get("site") or at["name"]
                if there(at, front):
                    fresh = "site" not in at and self.running is not None and running and not any(same_app(at["name"], name) for name in self.running)
                    if not first and key in self.seen and (now - self.seen[key] >= AGAIN or fresh):
                        ready.append(one)
                    self.seen[key] = now
                else:
                    self.seen.setdefault(key, -AGAIN)
            elif at["when"] == "close" and self.running and running:
                if any(same_app(at["name"], name) for name in self.running) and not any(same_app(at["name"], name) for name in running):
                    ready.append(one)
            elif at["when"] == "wake" and opened_up:
                day, hour = datetime.fromtimestamp(now), datetime.fromtimestamp(now).hour
                if not at.get("morning") or 4 <= hour < 12 and datetime.fromtimestamp(one.get("done") or 0).date() != day.date():
                    ready.append(one)
            elif at["when"] == "battery" and power and self.power:
                if not power[1] and power[0] <= at["at"] and (self.power[0] > at["at"] or self.power[1]):
                    ready.append(one)
            elif at["when"] in ("plugged in", "unplugged") and power and self.power and power[1] != self.power[1] and power[1] == (at["when"] == "plugged in"):
                ready.append(one)
        if opened_up:
            self.slept = False
        self.last, self.running, self.power = now, running or self.running, power or self.power
        for one in ready:
            one["done"] = now
        return ready


AROUND = KEPT.get("AROUND") or Around()
CHECKED = KEPT.get("CHECKED", {})  # when the battery was last read, and what it said


def battery_of(said):
    """(percent, plugged in) from what the Mac says about its power, or None without a battery."""
    level = re.search(r"\b(\d{1,3})%", said)
    return (int(level[1]), "'AC Power'" in said) if level else None


def names_of(said):
    """{"Finder", "zoom.us"} from the list of programs that are running."""
    return {match[1] for match in re.finditer(r"^(?:/System|/Applications|/Users/[^/\n]+/Applications)(?:/[^/\n]+)*?/([^/\n]+)\.app/Contents/MacOS/[^/\n]+$", said, re.M) if ".app/" not in match[0].partition(f"/{match[1]}.app/")[0] and "/Frameworks/" not in match[0]}


def asked_of(*command):
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def out_loud(words):
    import mac

    mac.speak(words)


def carry_out(ready, do):
    """Does each one the way it would if you'd said it. A reminder gets told, and one for "the next time" is over after that."""
    import routines

    over = [(one["at"], one["does"]) for one in ready if one["at"].get("once")]
    if over:
        routines.save([one for one in routines.saved() if (one["at"], one["does"]) not in over])
    for one in ready:
        reminder = A_REMINDER.fullmatch(one["does"])
        if reminder:
            out_loud(f"You wanted me to remind you: {reminder['x'].strip(' .')}.")
        elif SAY_SO.fullmatch(one["does"]):
            level = AROUND.power[0] if AROUND.power else one["at"].get("at")
            out_loud({"battery": f"Your battery is down to {level} percent.", "plugged in": "Your Mac is plugged in.", "unplugged": "Your Mac is on battery now."}.get(one["at"]["when"], "It's time."))
        else:
            do(one["does"])


def whats_in_front(sites):
    """What's in front of you. Asking Safari which page it's on takes a fifth of a second, so that's only done when another app has come forward, or when you're in a browser and it's a site that matters."""
    import mac

    which, before = asked_of("lsappinfo", "front").strip(), CHECKED.get("front") or {}
    browsing = re.search(r"safari|chrome|firefox|edgemac|thebrowser|brave", before.get("app") or "", re.I)
    if not which or which != CHECKED.get("app in front") or sites and browsing:
        CHECKED.update({"app in front": which, "front": mac.front()})
    return CHECKED["front"]


def look(kept, do):
    """One look around, if there's anything to look for. True when there is, so the next look comes sooner."""
    mine = [one for one in kept if isinstance(one["at"], dict)]
    if not mine:
        AROUND.last = 0.0
        return False
    import mac

    kinds = {one["at"]["when"] for one in mine}
    now, idle = time.time(), mac.idle_for() or 0.0
    if kinds & {"battery", "plugged in", "unplugged"} and now - CHECKED.get("at", 0) >= (POWER_EVERY if kinds & {"battery"} and not kinds & {"plugged in", "unplugged"} else 5):
        CHECKED.update(at=now, power=battery_of(asked_of("pmset", "-g", "batt")))
    front = whats_in_front(any("site" in one["at"] for one in mine)) if "open" in kinds and idle < 60 else {}
    running = names_of(asked_of("ps", "-axww", "-o", "comm=")) if kinds & {"close"} or any(one["at"]["when"] == "open" and "site" not in one["at"] for one in mine) else set()
    ready = AROUND.look(mine, now, front, running, idle, CHECKED.get("power"))
    if ready:
        import routines

        routines.save(kept)  # first, so a restart in between never does it twice
        carry_out(ready, do)
    return True
