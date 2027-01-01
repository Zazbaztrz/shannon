"""What Shannon does over and over: "every weekday at 9:15, pull up MNQ", "whenever the market opens, open TradingView", and how you stop it.

They're kept in my_speed.json, on this Mac. Shannon has to be running, and the Mac on. If it was asleep at the time, it's done when it wakes, up to two hours late.
Only you can set one up. Claude can't, so nothing it reads could leave something running here.
"""

import re
import threading
import time
from datetime import datetime, timedelta

import controls
import everyday
import moments
import right_now
import scripts
from hud import tell

NAMES = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
DAY = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
DAYS = (
    rf"(?:(?:every|each)(?: single)? (?:(?:trading|market|work(?:ing)?|business|school) ?day|week ?day|weekend|day|morning|afternoon|evening|night|{DAY}s?(?:(?:,? and |, ?)(?:every )?{DAY}s?)*)(?: (?:morning|afternoon|evening|night)s?)?"
    rf"|(?:on )?(?:weekdays|weekends|(?:trading|market) days|{DAY}s(?:(?:,? and |, ?)(?:on )?{DAY}s)*)(?: (?:morning|afternoon|evening|night)s?)?|daily|everyday|(?:every )?monday (?:through|to|thru|till) friday)"
)
CLOCK = rf"(?:(?:at|by|around)\s+)?(?:(?P<h>\d{{1,2}}|{'|'.join(controls.HOURS)})(?:[:.]\s?(?P<m>[0-5]\d)|\s(?P<w>{controls.MINUTES}|\d\d))?\s*(?P<ap>a\.?\s?m\b\.?|p\.?\s?m\b\.?|o'?\s?clock|in the (?:morning|afternoon|evening)|at night)?|(?P<named>noon|midnight))"
BELL = r"(?:when(?:ever)? (?:the )?(?:stock )?markets? (?P<b>opens?|closes?)|(?:right )?at (?:the )?(?:(?:stock )?market(?:'s)? )?(?:opening bell|closing bell|(?P<b2>open|close)))"
TOO_LATE = 2 * 3600  # it was asleep, or closed, for longer than this: skip it until next time


def full(pattern, text):
    return re.fullmatch(pattern, text, re.I)


def saved():
    return [dict(one) for one in scripts.settings().get("every") or [] if isinstance(one, dict) and {"days", "at", "does"} <= one.keys()]


def save(routines):
    scripts.remember(every=routines or None)


# ---------------------------------------------------------------- what you mean


def which_days(said):
    """"every weekday" -> [0, 1, 2, 3, 4]. "trading" for the days the market is open."""
    said = said.lower()
    named = [NAMES.index(name) for name in NAMES if name in said]
    if re.search(r"trading|market", said):
        return "trading"
    if re.search(r"monday (?:through|to|thru|till) friday|week ?days?\b|work|business|school", said):
        return [0, 1, 2, 3, 4]
    if "weekend" in said:
        return [5, 6]
    return sorted(set(named)) or [0, 1, 2, 3, 4, 5, 6]


def what_time(match, days):
    """"9:15" as (9, 15). Without AM or PM, 7 to 11 is the morning and the rest is the afternoon."""
    if match["named"]:
        return (12, 0) if match["named"].lower() == "noon" else (0, 0)
    hour = int(match["h"]) if match["h"].isdigit() else controls.HOURS[match["h"].lower()]
    past = match["w"] or ""
    minute = int(match["m"] or 0) or (int(past) if past.isdigit() else controls.minutes_in(past))
    part = f"{match['ap'] or ''} {days}".lower()
    if hour > 23 or minute > 59:
        return None
    if hour > 12:
        return hour, minute
    if re.search(r"\ba\.?\s?m\b|morning", part):
        return hour % 12, minute
    if re.search(r"\bp\.?\s?m\b|afternoon|evening|night", part):
        return (hour % 12 + 12) % 24 if not (hour == 12 and "night" in part) else 0, minute
    return hour % 12 + (0 if 7 <= hour <= 11 else 12), minute


def about(text, has_some=None):
    """("every", (days, time, what to do)), ("routines", ...) to list or stop them, or None."""
    import commands

    name = commands.BY_NAME.match(text)
    plain = re.sub(r"\s+", " ", (text[name.end():] if name else text).replace("\u2019", "'")).strip(" ,.?!")
    plain = re.sub(r"^(?:(?:can|could|will|would) you |please |from now on,? |i want you to |i need you to |just |go ahead and |start |okay |so |hey )+", "", plain, flags=re.I)
    plain = re.sub(r"[\s,]+(?:please|for me|from now on|thanks|thank you|okay|ok)$", "", plain, flags=re.I)
    plain = re.sub(r"^(?:(?:set (?:it|this|yourself) up|make (?:it|sure)|have it|arrange it) (?:so )?(?:that )?|i(?:'d| would)? (?:want|like|need) )", "", plain, flags=re.I)
    if not 2 <= len(plain.split()) <= 26:
        return None
    plain = everyday.clock_right(plain)
    managing = looking_after(plain, bool(saved()) if has_some is None else has_some) or moments.looking_after(plain, saved())
    if managing:
        return managing
    moment = moments.about(plain + ("?" if text.rstrip().endswith("?") else ""), bool(name))
    if moment:  # "whenever I open TradingView, turn on do not disturb"
        return moment
    when = rf"(?P<when>{CLOCK}|{BELL})"
    for shape in (rf"(?P<d>{DAYS}),? {when},? (?P<what>.+)", rf"{when},? (?P<d>{DAYS}),? (?P<what>.+)", rf"(?P<what>.+?),? (?P<d>{DAYS}),? {when}", rf"(?P<what>.+?),? {when},? (?P<d>{DAYS})",
                  r"(?:whenever|every time|each time|every day when|always when) (?P<when>(?:the )?(?:stock )?markets? (?P<b>opens?|closes?)),? (?P<what>.+)", r"(?P<what>.+?),? (?:whenever|every time|each time|every day when) (?P<when>(?:the )?(?:stock )?markets? (?P<b>opens?|closes?))"):
        match = full(shape, plain)
        if not match:
            continue
        said = match.groupdict()
        bell = said.get("b") or said.get("b2") or ("close" if "closing bell" in said["when"].lower() else "open" if "opening bell" in said["when"].lower() else "")
        days = which_days(said["d"]) if said.get("d") else "trading"
        if bell:
            at = "close" if "close" in bell.lower() else "open"
        else:
            if not re.match(r"(?:at|by|around)\b", said["when"], re.I) and not (said["ap"] or said["named"] or said["m"]):
                continue  # "every day two people call" has no time in it
            moment = what_time(match, said.get("d") or "")
            if not moment:
                continue
            at = f"{moment[0]}:{moment[1]:02}"
        what = re.sub(r"^(?:then|and|please|i want you to|you should|can you|you)[\s,]+", "", said["what"].strip(" ,"), flags=re.I)
        what = re.sub(r"^(?P<n>(?!(?:the )?(?:stock |futures )?markets?\b)\S.{1,40}?) (?:to (?:be )?)?(?:open(?:s|ed)?(?: up)?|comes? up|pops? up|pulled up|brought up|up)$", r"open \g<n>", what, flags=re.I)  # "I want MNQ pulled up", "TradingView opens"
        ready = everyday.later(f"In 10 minutes, {'Shannon, ' if name else ''}{what}")
        if ready and ready[0] == "refuse":
            return ready
        if not ready or ready[0] != "later":
            return None  # something Claude has to do, like reminders that repeat
        return "every", (days, at, re.sub(r"^Shannon, ", "", ready[1][1]))
    return None


OVER = r"(?:every ?day|every (?:single )?(?:day|morning|afternoon|evening|night|week|weekday|time|\w+day)|each (?:day|morning|night)|daily|on (?:weekdays|weekends|\w+days)|over and over|all the time)"


def looking_after(text, has_some):
    """Hearing what's set up, and stopping it."""
    if full(rf"(?:tell me |show me |remind me )?what (?:do|are) (?:you|shannon) (?:do|doing|set to do|scheduled to do|supposed to do)(?: for me)? {OVER}(?: for me)?|what(?:'s| is| are)? (?:my|the) routines?|(?:list|show me|tell me|read me) (?:all )?(?:my|the) routines|what routines (?:do i have|are there|have i set(?: up)?|did i set(?: up)?)|do i have any routines|what (?:happens|runs) (?:automatically|{OVER})", text):
        return "routines", "list"
    if full(r"what(?:'s| is| have i| did i)? (?:i )?(?:got )?set up(?: (?:for you|so far|already|right now))?|what(?: \w+)? (?:rules|automations|triggers) (?:do i have|have i (?:made|set up)|are (?:there|set up|on)|did i (?:make|set up))|(?:list|show me|tell me|read me|what are) (?:all )?(?:of )?my (?:rules|automations|triggers)", text) \
            or full(rf"what (?:happens|do you do|will you do|are you (?:going|set|supposed) to do)(?: for me)? (?:when(?:ever)?|every ?time) (?P<w>i .+|my .+)", text) and moments.what_happens("when " + re.split(r"\bwhen(?:ever)? |\bevery ?time ", text, maxsplit=1, flags=re.I)[1]):
        return "routines", "list"
    if not has_some:
        return None
    if full(r"(?:stop|cancel|delete|remove|forget|clear|turn off|get rid of|end) (?:all (?:of )?)?(?:my |the |your |those )?(?:routines|automations|rules|triggers)|(?:stop|cancel) (?:all of (?:that|those|them)|everything you do) (?:every ?day|automatically)", text):
        return "routines", ("stop", "<all>")
    if full(rf"(?:stop|quit|don't|do not|no more|you can stop|you don't (?:have|need) to)(?: (?:do|doing))?(?: (?:that|it|this|those))? {OVER}(?: (?:anymore|any more|now|again))*", text):
        return "routines", ("stop", "<last>")
    match = full(rf"(?:stop|quit|don't|do not|no more|you can stop|you don't (?:have|need) to) (?P<w>(?:open|pull|bring|show|play|ask|clos|lock|turn|start|putt|go|launch|mut|paus|set|keep|check)\w*\b.*?)(?:,? {OVER})(?: (?:anymore|any more|now|again))*", text) or full(
        r"(?:stop|cancel|delete|remove|forget|turn off|get rid of|end|quit)(?: doing)? (?:the |my |that |your )?(?:daily |weekly |every ?day |weekday )?(?P<w>.+?) (?:routine|thing|(?:one|thing) you do .+|every ?day thing)", text)
    return ("routines", ("stop", match["w"].strip())) if match else None


# ---------------------------------------------------------------- when it's next


def on_that_day(one, day):
    """When this is due on that day, on this Mac's own clock, or None if it isn't one of its days."""
    if one["days"] == "moment":
        return None  # that waits for something to happen, not for a time
    if one["at"] in ("open", "close") or one["days"] == "trading":
        if not right_now.open_day(day):
            return None
    if one["days"] != "trading" and day.weekday() not in one["days"]:
        return None
    if one["at"] in ("open", "close"):
        there = right_now.new_york()
        if there is None:
            return None
        ahead = timedelta(minutes=round((datetime.now() - there).total_seconds() / 60))
        hour, minute = (right_now.closing(day), 0) if one["at"] == "close" else (9, 30)
        return datetime(day.year, day.month, day.day, hour, minute) + ahead
    hour, minute = map(int, one["at"].split(":"))
    return datetime(day.year, day.month, day.day, hour, minute)


def next_time(one, now):
    for ahead in range(12):
        due = on_that_day(one, (now + timedelta(days=ahead)).date())
        if due and due > now:
            return due
    return None


def due_now(routines, now):
    """The ones to do right now, and every one with a note of when it was last looked after. One that's more than two hours late waits for next time."""
    ready = []
    for one in routines:
        due = on_that_day(one, now.date())
        if due and due <= now and one.get("done", 0) < due.timestamp():
            if (now - due).total_seconds() <= TOO_LATE:
                ready.append(one["does"])
            one["done"] = now.timestamp()
    return ready


# ---------------------------------------------------------------- saying it


def spoken_time(at):
    if at in ("open", "close"):
        return f"when the market {at}s"
    hour, minute = map(int, at.split(":"))
    return {(0, 0): "at midnight", (12, 0): "at noon"}.get((hour, minute), f"at {hour % 12 or 12}{f':{minute:02}' if minute else ''} {'AM' if hour < 12 else 'PM'}")


def spoken_days(days):
    if days == "trading":
        return "Every day the market is open"
    if len(days) == 7:
        return "Every day"
    if days == [0, 1, 2, 3, 4]:
        return "Every weekday"
    if days == [5, 6]:
        return "Every weekend day"
    names = [NAMES[day].capitalize() for day in days]
    return "Every " + (names[0] if len(names) == 1 else ", ".join(names[:-1]) + f" and {names[-1]}")


def spoken(one):
    if one["days"] == "moment":
        return moments.spoken(one)
    does = one["does"][:1].lower() + one["does"][1:]
    return f"{spoken_days(one['days'])}{',' if one['days'] == 'trading' else ''} {spoken_time(one['at'])}: {does}"


# ---------------------------------------------------------------- doing it


def every(what):
    """Sets one up. It starts the next time that time comes around."""
    days, at, does = what
    moments.AROUND.last = 0.0  # what's in front of you now was there already
    one = {"days": days, "at": at, "does": does, "done": time.time()}
    save([kept for kept in saved() if (kept["days"], kept["at"], kept["does"].lower()) != (days, at, does.lower())] + [one])
    tell(f"{spoken(one)}. As long as I'm running. Say \u201ccancel that\u201d if you change your mind.", 8)
    return True


def words_in(text):
    return {re.sub(r"(?:ing|s)$", "", word) for word in re.findall(r"[a-z0-9:]+", text.lower())} - {"the", "my", "a", "an", "up", "pull", "open", "to", "of", "at", "one", "chart", "show", "me", "go", "on", "it", "and", "routine"}


def routines(what):
    from mac import speak

    kept = saved()
    if what == "list":
        return speak(". ".join(spoken(one) for one in kept) + "." if kept else "Nothing repeats yet. Say something like: every weekday at 9:15, pull up a chart of Nvidia.")
    name = what[1]
    if name == "<all>":
        gone = kept
    elif name == "<last>":  # the one that just ran, or was just set up
        gone = [max(kept, key=lambda one: one.get("done", 0))] if kept else []
    else:
        wanted = words_in(name)
        match = re.search(r"(\d{1,2})(?::(\d\d))?", name)
        timed = [one for one in kept if isinstance(one["at"], str)]
        gone = [one for one in kept if moments.words_of(one) and wanted and wanted <= words_in(moments.words_of(one))] or [one for one in kept if wanted and wanted & words_in(one["does"])] or [one for one in timed if match and re.fullmatch(rf"(?:{match[1]}|{int(match[1]) + 12}):{match[2] or '00'}", one["at"])] or [
            one for one in timed if re.search(r"morning", name, re.I) and (one["at"] == "open" or one["at"][0].isdigit() and int(one["at"].split(":")[0]) < 12)] or (kept if len(kept) == 1 else [])
    if not gone:
        tell("I don't do that one. " + ("Here's what I do: " + ". ".join(spoken(one) for one in kept) + "." if kept else "Nothing repeats."), 8)
        return False
    save([one for one in kept if one not in gone])
    tell("Okay, I'll stop: " + ". ".join(spoken(one) for one in gone) + ".", 7)
    return True


def watch(do, pause=5, stop=None):
    """Runs beside everything else and does what's due. do(words) puts it in line with what you say."""
    def look():
        soon = False  # something other than the time could set one off, so look more often
        while not (stop and stop.is_set()):
            try:
                kept = saved()
                before = [one.get("done") for one in kept]
                ready = due_now(kept, datetime.now())
                if [one.get("done") for one in kept] != before:
                    save(kept)  # first, so a restart in between never does it twice
                for does in ready:
                    do(does)
                soon = moments.look(kept, do)
            except Exception as error:  # a file that's being saved, or a clock that's off. It looks again in a moment
                print(f"I couldn't check what repeats: {error}")
            time.sleep(min(pause, 3) if soon else pause)

    watcher = threading.Thread(target=look, daemon=True)
    watcher.start()
    return watcher


DOES = {"every": every, "routines": routines}
