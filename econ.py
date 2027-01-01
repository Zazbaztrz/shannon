"""The economic calendar: what comes out when, which ones are red folder, and what the number was.

"When's CPI?", "any red folder news tomorrow?", "what did jobless claims come in at?", "what are they expecting for the jobs report?"
It opens Forex Factory's calendar and reads it there, so the times are the ones you've set on that site. tells.py says the answer.
"""

import json
import re
from collections import namedtuple
from datetime import datetime, timedelta

import controls

CALENDAR = "https://www.forexfactory.com/calendar"
News = namedtuple("News", "name money impact when label actual forecast previous")
WHOSE = {"JPY": "Japan", "GBP": "the UK", "EUR": "Europe", "CAD": "Canada", "AUD": "Australia", "NZD": "New Zealand", "CHF": "Switzerland", "CNY": "China"}

NAMES = (  # (what you'd call it, what the calendar calls it, how to say it back, whether that's more than one thing)
    (r"core cpi", r"^Core CPI", "core CPI", False), (r"cpi|c\.p\.i\.?|consumer price(?: index)?|inflation(?: (?:report|numbers?|data|reading))?", r"^(?:Core )?CPI\b", "CPI", False),
    (r"core ppi", r"^Core PPI", "core PPI", False), (r"ppi|p\.p\.i\.?|producer price(?: index)?", r"^(?:Core )?PPI\b", "PPI", False), (r"core pce(?: price index)?", r"^Core PCE", "core PCE", False), (r"pce(?: price index)?", r"PCE", "PCE", False),
    (r"adp(?: (?:report|numbers?|jobs?(?: (?:report|numbers?))?|payrolls?))?", r"^ADP", "ADP", False),
    (r"non[\s-]?farms?(?: payrolls?)?|n\.?f\.?p\.?|payrolls?|(?:jobs|employment) (?:report|numbers?|data|day)", r"^(?:Non-Farm Employment Change|Average Hourly Earnings|Unemployment Rate)", "the jobs report", False),
    (r"(?:(?:initial |weekly )?jobless|unemployment) claims?|claims", r"^Unemployment Claims", "jobless claims", True), (r"unemployment(?: rate)?", r"^Unemployment Rate", "the unemployment rate", False), (r"average hourly earnings|wages|wage (?:growth|numbers?)", r"^Average Hourly", "average hourly earnings", True),
    (r"(?:fomc|fed) minutes|(?:fomc|fed) meeting minutes", r"^FOMC Meeting Minutes", "the Fed minutes", True),
    (r"fomc(?: (?:meeting|decision|statement|announcement|day))?|fed(?: (?:meeting|decision|rate decision|day|statement|announcement))?|(?:interest )?rate (?:decision|cut|hike|announcement)|(?:fed|federal) funds(?: rate)?|(?:interest )?rates", r"^(?:Federal Funds Rate|FOMC Statement|FOMC Press Conference)", "the Fed decision", False),
    (r"(?:powell|(?:the )?fed chair(?:man)?|the chair(?:man)?)(?: (?:speech|testimony))?", r"^Fed Chair", "the Fed chair", False), (r"gdp|g\.d\.p\.?", r"\bGDP\b(?! Price)", "GDP", False), (r"core retail sales", r"^Core Retail Sales", "core retail sales", True), (r"retail sales", r"Retail Sales", "retail sales", True),
    (r"jolts(?: job openings)?|job openings", r"^JOLTS", "JOLTS", False), (r"ism services(?: pmi)?", r"^ISM Services PMI", "ISM services", False), (r"ism manufacturing(?: pmi)?", r"^ISM Manufacturing PMI", "ISM manufacturing", False), (r"ism(?: pmi)?", r"^ISM (?:Manufacturing|Services) PMI", "ISM", False), (r"pmis?|flash pmis?", r"PMI$", "the PMIs", True),
    (r"(?:(?:consumer|michigan|umich|u mich|uom) )+sentiment|umich|u mich", r"Consumer Sentiment", "consumer sentiment", False), (r"consumer confidence", r"Consumer Confidence", "consumer confidence", False),
    (r"(?:crude(?: oil)?|oil|eia)(?: (?:inventor(?:y|ies)|stockpiles?))(?: (?:report|numbers?|data))?|eia(?: (?:report|numbers?|data))?", r"^Crude Oil Inventories", "crude inventories", True), (r"nat(?:ural)? ?gas (?:storage|inventor(?:y|ies))(?: (?:report|numbers?|data))?", r"^Natural Gas Storage", "natural gas storage", False),
    (r"core durable goods(?: orders)?", r"^Core Durable", "core durable goods", True), (r"durable goods(?: orders)?", r"Durable Goods", "durable goods", True), (r"housing starts", r"^Housing Starts", "housing starts", True), (r"building permits", r"^Building Permits", "building permits", True), (r"new home sales", r"^New Home Sales", "new home sales", True), (r"existing home sales", r"^Existing Home Sales", "existing home sales", True), (r"pending home sales", r"^Pending Home", "pending home sales", True),
    (r"trade balance", r"Trade Balance", "the trade balance", False), (r"empire(?: state)?(?: (?:index|manufacturing(?: index)?))?", r"^Empire", "Empire State", False), (r"philly fed(?: (?:index|manufacturing(?: index)?))?", r"^Philly Fed", "the Philly Fed", False), (r"factory orders", r"^Factory Orders", "factory orders", True), (r"industrial production", r"^Industrial Production", "industrial production", False), (r"beige book", r"^Beige Book", "the Beige Book", False),
)
ONE = "|".join(f"(?:{said})" for said, *_ in NAMES)
SAID = r"(?:(?:the|today's|this (?:morning|week|month)'s|yesterday's|latest|last|next|new|us|u\.s\.) )*"
TAIL = r"(?: (?:report|numbers?|data|release|print|reading|figures?|meeting|decision))?"
DAY = r"today|tonight|tomorrow(?: morning| afternoon)?|yesterday|this (?:morning|afternoon|week|month)|next (?:week|month)|again|right now|now|just now"
ASK = r"(?:(?:hey|so|and|ok|okay|can you|could you|do you know|tell me|let me know|check|find out|see|wait|yo)[\s,]+)*"
WHEN_IS = re.compile(rf"{ASK}(?:(?:when|what (?:day|time|date))(?:'s|s| is| are| does| do| will)?(?: (?:we|they|i) (?:get|have|see|announce|release|report))?|how long (?:until|till|before)|how (?:soon|many days) (?:is|until|till)) {SAID}(?P<n>{ONE}){TAIL}(?: (?:meet|come|comes|coming|released|out|be|announced|happen|due|print|drop|drops|speak|speaks|speaking|talk|talks|talking|supposed to|gonna|going to))*(?P<w>(?: (?:{DAY}))*)", re.I)
IS_THERE = re.compile(rf"{ASK}(?:is|are|do we (?:have|get)|is there|are there|have we got) (?:any |a |an )?{SAID}(?P<n>{ONE}){TAIL}(?: (?:coming|out|released|due))*(?P<w>(?: (?:{DAY}))+)", re.I)
CAME_IN = re.compile(  # what the number was
    rf"{ASK}(?:(?:what|how)(?:'d| did| was| were)|how (?:hot|bad|good|high|low) (?:was|were)|where did) {SAID}(?P<n>{ONE}){TAIL}(?: (?:come|came|in|out|at|look|like|do|print|say|be))*(?P<w>(?: (?:{DAY}))*)"
    rf"|{ASK}(?:did|was|were) {SAID}(?P<n2>{ONE}){TAIL} (?:beat|miss|come in(?: (?:hot|high|low|cool|light|strong|weak|good|bad))?|hot|cool|good|bad|high|low|strong|weak|hotter than expected|lower than expected|higher than expected|any good)(?P<w2>(?: (?:{DAY}))*)"
    rf"|{ASK}(?:what's|what is|what are|give me|get me) {SAID}(?P<n3>{ONE}) (?:number|numbers|print|reading|results?)(?P<w3>(?: (?:{DAY}))*)"
    rf"|{ASK}what {SAID}(?P<n4>{ONE}){TAIL} (?:was|were|came in at|came in|did|came out at)(?P<w4>(?: (?:{DAY}))*)", re.I)
EXPECTING = r"(?:expecting|expected|expect|forecast(?:ed|ing)?|consensus|estimates?|expectations?|looking(?: for)?|predicting|predicted)"
THEY = r"(?:they|people|analysts|economists|we|the market|wall street|everyone|everybody)"
EXPECTED = re.compile(  # what they think it'll be
    rf"{ASK}(?:what|how much)(?:'s|s| is| are| do| does)?(?: {THEY})?(?: the)?(?: {EXPECTING})+ (?:for|on|from|in|with) {SAID}(?P<n>{ONE}){TAIL}(?P<w>(?: (?:{DAY}))*)"
    rf"|{ASK}(?:what's|what is|what are|what're) {SAID}(?P<n2>{ONE}){TAIL} (?:{EXPECTING}|supposed to be)(?: (?:to be|at|to come in at|to do))?(?P<w2>(?: (?:{DAY}))*)", re.I)
CAME_OUT = re.compile(rf"{ASK}what(?:'s| has| is)?(?: all)? (?P<k>(?:news|data|numbers|reports?|releases?) )?(?:came|come|dropped|was released|hit)(?: out)?(?: already)?(?: so far)?(?P<w>(?: (?:{DAY}))+)", re.I)
MARKETS_UP = re.compile(r"tradingview\.com|forexfactory\.com|finviz\.com|finance\.yahoo\.com|cnbc\.com|investing\.com|marketwatch\.com|bloomberg\.com|topstep|thinkorswim", re.I)


def period(words, otherwise):
    words = (words or "").lower()
    return "day=tomorrow" if "tomorrow" in words else "day=yesterday" if "yesterday" in words else "week=next" if "next week" in words else "month=next" if "next month" in words else "week=this" if "this week" in words else otherwise


def asked(text):
    """("url", the calendar page that has it) for a question about what comes out, or None."""
    text = re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!")
    if len(text.split()) > 16:
        return None
    found = WHEN_IS.fullmatch(text)
    if found:
        return "url", f"{CALENDAR}?{period(found['w'], 'day=today' if re.search(r'today|this morning|tonight', found['w'] or '', re.I) else 'month=this')}"
    found = IS_THERE.fullmatch(text)
    if found:
        return "url", f"{CALENDAR}?{period(found['w'], 'month=this' if 'month' in found['w'].lower() else 'day=today')}"
    if EXPECTED.fullmatch(text):
        return "url", f"{CALENDAR}?month=this"
    if CAME_IN.fullmatch(text):
        return "url", f"{CALENDAR}?week=this"
    found = CAME_OUT.fullmatch(text)
    if found and (found["k"] or MARKETS_UP.search(controls.FRONT.get("page") or "")):
        return "url", f"{CALENDAR}?{period(found['w'], 'day=today')}"
    return None


# ---------------------------------------------------------------- off the page

def events(source):
    """[News] in order. The page has them all in one place, as data."""
    found = []
    for start in re.finditer(r"\bdays:\s*(?=\[\s*\{)", source or ""):
        try:
            days = json.JSONDecoder().raw_decode(source, start.end())[0]
        except ValueError:
            continue
        for one in (one for day in days for one in day.get("events") or ()):
            text = lambda name: str(one.get(name) or "").strip()
            if one.get("name") and one.get("dateline"):
                when = datetime.fromtimestamp(one["dateline"])
                when = when if ":" in text("timeLabel") else when.replace(hour=23, minute=59)  # no set time: some time that day, after the ones that have one
                found.append(News(text("name"), text("currency"), {"high": 3, "medium": 2}.get(text("impactName").lower(), 1), when, text("timeLabel"), text("actual"), text("forecast"), text("previous")))
    return sorted(dict.fromkeys(found), key=lambda one: one.when)  # the page has some of them twice


def there(source):
    return bool(re.search(r"\bdays:\s*\[", source or ""))


# ---------------------------------------------------------------- saying it

def a_time(label):
    clock = re.match(r"(\d+):(\d\d)([ap])m", label)
    return f"at {clock[1]}{':' + clock[2] if clock[2] != '00' else ''} {clock[3].upper()}M" if clock else ""


def on_a_day(day, label):
    """"Friday at 8:30 AM", "sometime Friday" or "all day Friday"."""
    at = a_time(label)
    return f"{day} {at}".strip() if at else f"{'all day' if re.match(r'all day', label, re.I) else 'sometime'} {day}".strip()


def a_moment(one, now):
    """"tomorrow at 8:30 AM", "Friday at 8:30 AM" or "Wednesday, January 13 at 8:30 AM"."""
    days = (one.when.date() - now.date()).days
    day = {0: "today", 1: "tomorrow", -1: "yesterday"}.get(days) or (f"{one.when:%A}" if 0 < days < 7 else f"{one.when:%A}, {one.when:%B} {one.when.day}")
    minutes = round((one.when - now).total_seconds() / 60)
    soon = f", in {minutes} minute{'s' * (minutes != 1)}" if 0 < minutes < 60 and ":" in one.label else f", in {minutes // 60} hour{'s' * (minutes // 60 != 1)}" + (f" and {minutes % 60} minutes" if minutes % 60 > 1 else "") if 60 <= minutes < 180 and ":" in one.label else ""
    return f"{on_a_day(day, one.label)}{soon}"


def plain(name):
    return re.sub(r" [mqy]/[mqy]$", "", name)


def in_full(name):
    """"CPI y/y" -> "CPI for the year"."""
    return plain(name) + {"m/m": " for the month", "q/q": " for the quarter", "y/y": " for the year"}.get(name[-3:], "")


def capital(text):
    return text[:1].upper() + text[1:]


def result(one, name, now, before=True):
    """"JOLTS came in at 7.61M yesterday. They expected 7.70M, and last time it was 7.74M."."""
    days = (now.date() - one.when.date()).days
    day = "" if not days else " yesterday" if days == 1 else f" on {one.when:%A}" if days < 7 else f" on {one.when:%B} {one.when.day}"
    said = f"{capital(name)} came in at {one.actual}{day}"
    last = f"last time it was {one.previous}" if before and one.previous else ""
    if one.forecast and one.forecast == one.actual:
        return f"{said}, right where they expected." + (f" {capital(last)}." if last else "")
    if one.forecast:
        return f"{said}. They expected {one.forecast}{', and ' + last if last else ''}."
    return said + (f", and {last}." if last else ".")


def the_main_one(one):
    """What people mean first: payrolls in the jobs report, and the plain number before the core one."""
    return not one.name.startswith("Non-Farm"), one.name.startswith("Core ")


def expecting(group, asked=False):
    """What they expect for it: the main one, when there are several. asked: that was the question, so it says when nobody has put a number up yet."""
    one = min((one for one in group if one.forecast), key=the_main_one, default=None) or min(group, key=the_main_one)
    whole = len({plain(other.name) for other in group}) < len(group) and {"m/m": "For the month they", "q/q": "For the quarter they", "y/y": "For the year they"}.get(one.name[-3:]) or "They"
    last = f"last time it was {one.previous}" if one.previous else ""
    if one.forecast:
        return f" {whole} expect {one.forecast}{', and ' + last if last else ''}."
    return (" There's no forecast up yet." if asked else "") + (f" {capital(last)}." if last else "")


def named(asked):
    """(what the calendar calls it, how to say it back, plural, "when" / "is there" / "expected" / "result") for the one that was asked about by name."""
    text = re.sub(r"\s+", " ", (asked or "").replace("\u2019", "'")).strip(" ,.?!")
    for kind, pattern in (("when", WHEN_IS), ("is there", IS_THERE), ("expected", EXPECTED), ("result", CAME_IN)):
        found = pattern.fullmatch(text) or pattern.search(text)
        if found:
            name = next(value for key, value in found.groupdict().items() if key.startswith("n") and value)
            for said, on_it, called, many in NAMES:
                if re.fullmatch(said, name, re.I):
                    return on_it, called, many, kind
    return None


def about_one(which, found, asked, now):
    on_it, called, many, kind = named(asked)
    mine = [one for one in found if re.search(on_it, one.name)]
    if len({one.money for one in mine}) > 1 and any(one.money == "USD" for one in mine):
        mine = [one for one in mine if one.money == "USD"]
    out, ahead = [one for one in mine if one.when <= now], [one for one in mine if one.when > now]
    is_are, bare = "are" if many else "is", re.sub(r"^the ", "", called)
    span = {"day": which[1], "week": f"{which[1]} week", "month": f"{which[1]} month"}[which[0]]
    if kind == "is there" or which[0] == "day" and kind == "when":
        first = next(iter(ahead or mine), None)
        if not first:
            return f"No {bare} {span}."
        return f"{'Yes. ' if kind == 'is there' else ''}{capital(called)} {is_are if first.when > now else 'came out' if ':' in first.label else 'was'} {a_moment(first, now)}."
    if kind == "result":
        latest = [one for one in out if one.when == out[-1].when] if out else []
        if latest and any(one.actual for one in latest):
            lines = [one for one in latest if one.actual]
            return " ".join(result(one, called if len(lines) == 1 and called != "the jobs report" else in_full(one.name), now) for one in sorted(lines, key=lambda one: not one.name.startswith("Non-Farm"))[:4])
        if latest and latest[0].when.date() == now.date():
            return f"It came out {a_moment(latest[0], now)}, and the number isn't on the calendar yet."
        if ahead:
            return f"It isn't out yet. It comes out {a_moment(ahead[0], now)}.{expecting([one for one in ahead if one.when == ahead[0].when])}"
        return ("go", f"{CALENDAR}?month=this") if which == ("week", "this") else f"I don't see {called} on the calendar {span}."
    if ahead:
        return f"{capital(called)} {is_are} {a_moment(ahead[0], now)}." + (expecting([one for one in ahead if one.when == ahead[0].when], True) if kind == "expected" else "")
    return ("go", f"{CALENDAR}?month=next") if which == ("month", "this") else f"I don't see {called} on the calendar this month or next." if which[0] == "month" else f"No {bare} {span}."


def groups(rows, which, most=99):
    """["CPI and Core CPI at 8:30 AM", "Crude Oil Inventories at 10:30 AM"]: what comes out at the same time goes together. The biggest stay when there are too many."""
    everybodys, made = len({one.money for one in rows}) > 1, []
    for one in rows:
        name = f"{plain(one.name)} for {WHOSE[one.money]}" if everybodys and one.money in WHOSE else plain(one.name)
        if not made or (made[-1][0].when, made[-1][0].label) != (one.when, one.label):
            made.append([one, [], 0])
        made[-1][1] += [name] if name not in made[-1][1] else []
        made[-1][2] = max(made[-1][2], one.impact)
    kept = sorted(sorted(range(len(made)), key=lambda place: -made[place][2])[:most])
    day = lambda one: "" if which[0] == "day" else f"{one.when:%A}" if which[0] == "week" else f"{one.when:%B} {one.when.day}"
    listed = lambda names: names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return [f"{listed(names)} {on_a_day(day(one), one.label)}" for one, names, _ in (made[place] for place in kept)]


def in_a_row(parts):
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + ", and " + parts[-1] if parts else ""


def results(rows, now):
    """The numbers that are out, the biggest three."""
    rows = [one for one in rows if one.actual]
    big = sorted(sorted(rows, key=lambda one: -one.impact)[:3], key=lambda one: one.when)
    several = {plain(one.name) for one in rows if sum(plain(one.name) == plain(other.name) for other in rows) > 1}
    return " ".join(re.sub(r" (?:yesterday|on \w+(?: \d+)?)(?=[.,])", "", result(one, in_full(one.name) if plain(one.name) in several else plain(one.name), now, False)) for one in big)


def the_list(which, found, asked, now):
    called = which[1] if which[0] == "day" else f"{which[1]} {which[0]}"
    red, over = re.search(r"\bred\b|high[\s-]impact", asked, re.I), re.search(r"\b(?:came|did|was|were|has|dropped|hit)\b", asked, re.I) and not re.search(r"\bleft\b", asked, re.I)
    out, ahead = [one for one in found if one.when <= now], [one for one in found if one.when > now]
    if called == "yesterday" or which[1] == "last" or over and out:
        said = results(out, now)
        return said or f"{capital(called)}: {in_a_row(groups(out, which, 6))}." if out else f"Nothing came out {called}."
    if out and not ahead:
        return f"It's all out for {called}. {results(out, now)}".strip()
    if red:
        reds, before = [one for one in ahead if one.impact == 3], [one for one in out if one.impact == 3]
        if not reds:
            rest = groups([one for one in ahead], which, 2) if len(ahead) <= 2 else []
            return f"No {'more ' if before else ''}red folder news {called}." + (f" Only {in_a_row(rest)}." if rest else "")
        return f"Red folder {'left ' if before else ''}{called}: {in_a_row(groups(reds, which, 6))}."
    if not found:
        return f"Nothing's on the calendar {called}."
    if len(ahead) <= 5:
        return f"{'Still to come ' + called if out else capital(called)}: {in_a_row(groups(ahead, which))}."
    big = [one for one in ahead if one.impact >= 2]
    return f"The big ones {'left ' if out else ''}{called}: {in_a_row(groups(big, which, 6))}." if big else f"{len(ahead)} things {'left ' if out else ''}{called}, and none of them are the big ones."


def its_date(day, now):
    """The date in "day=tomorrow" or "day=jan8.2027", or None."""
    away = {"today": 0, "tomorrow": 1, "yesterday": -1}.get(day)
    exact = re.fullmatch(r"([a-z]{3})(\d{1,2})\.(\d{4})", day, re.I)
    return (now + timedelta(days=away)).date() if away is not None else datetime.strptime(f"{exact[1]} {exact[2]} {exact[3]}", "%b %d %Y").date() if exact else None


def still_the_last_one(source, date):
    """True while the page has another day's news on it: the address changes before what's on it does."""
    up = {found.groups() for found in re.finditer(r'"date":\s*"(?:[^"\\]|\\.)*?\b([A-Z][a-z]{2}) (\d{1,2})\b', source or "")}
    return bool(up) and (f"{date:%b}", str(date.day)) not in up


def read(page, source, asked, now=None):
    """What to say, ("go", another page of the calendar) when it's not on this one, or "" when the page isn't there yet."""
    if not there(source):
        return ""
    found, now = events(source), now or datetime.now()
    which = re.search(r"[?&](day|week|month)=([\w.]+)", page)
    which = which.groups() if which else ("week", "this")
    date = its_date(which[1], now) if which[0] == "day" else None
    if date and still_the_last_one(source, date):
        return ""
    if date:
        days = (date - now.date()).days
        which = "day", {0: "today", 1: "tomorrow", -1: "yesterday"}.get(days) or (f"{date:%A}" if 0 < days < 7 else f"{date:%A}, {date:%B} {date.day}")
    return about_one(which, found, asked, now) if named(asked) else the_list(which, found, asked or "", now)
