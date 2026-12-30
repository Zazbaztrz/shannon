"""You asked something that opens a page. Once it's there, Shannon says what it says.

"What's coming out tomorrow?" opens Forex Factory and tells you: "Tomorrow: CPI at 8:30 AM, and Crude Oil Inventories at 10:30 AM."
"Did the tests pass?", "how's my post doing?", "who wants to connect?" and "how's the market doing?" work the same way.
Said as a question, the answer is out loud. "Show me tomorrow" only puts it on the screen.
"""

import re
import time
from datetime import datetime
from urllib.parse import urlsplit

import econ

FIRST = r"(?:(?:hey|hi|ok|okay|so|and|now|well|alright|um|uh|please|shannon|claude)[\s,]+)*"
YES_OR_NO = re.compile(FIRST + r"(?:is|are|was|were|did|has|have)\b", re.I)
ASKING = re.compile(FIRST + r"(?:what|which|who|whose|when|where|how|is|are|am|was|were|do|does|did|has|have|any|anything|anyone|anybody|tell me)\b", re.I)


def asking(said):
    return bool(ASKING.match((said or "").replace("\u2019", "'")))


def listed(names, most=5):
    """"A, B and C", or "A, B, C and 6 more"."""
    names = list(names)
    if len(names) > most:
        names = [*names[: most - 2], f"{len(names) - most + 2} more"]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1] if names else ""


def in_a_row(parts):
    """The same for parts with commas or "and" of their own: "A at 8, B and C at 10, and D at 2"."""
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + ", and " + parts[-1] if parts else ""


# ---------------------------------------------------------------- the news on Forex Factory

MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
A_DAY = rf"(?:Sun|Mon|Tue|Wed|Thu|Fri|Sat) (?:{MONTHS}) \d{{1,2}}"
A_ROW = rf"(?:(?P<d>{A_DAY}) )?(?:(?P<t>\d{{1,2}}:\d\d[ap]m|All Day|Tentative|Day \d) )?(?P<m>[A-Z]{{3}}) "
ONE_OF_THEM = re.compile(r'\[\d+\] link "Subscribe to \S+ (.+)"$')
WEEKDAYS = {"Sun": "Sunday", "Mon": "Monday", "Tue": "Tuesday", "Wed": "Wednesday", "Thu": "Thursday", "Fri": "Friday", "Sat": "Saturday"}
WHOLE_MONTH = dict(zip(MONTHS.split("|"), "January February March April May June July August September October November December".split()))
WHOSE = {"JPY": "Japan", "GBP": "the UK", "EUR": "Europe", "CAD": "Canada", "AUD": "Australia", "NZD": "New Zealand", "CHF": "Switzerland", "CNY": "China"}
HUGE = re.compile(r"^(?!adp).*non-farm|\bcpi\b|federal funds|fomc|core pce|fed chair|cash rate|bank rate|refinancing rate|policy rate|rate statement|overnight rate", re.I)
BIG = re.compile(r"\bppi\b|\bpce\b|\bgdp\b|retail sales|\bism\b|jolts|\badp\b|unemployment|average hourly|consumer sentiment|consumer confidence|employment change|press conference|monetary policy (?!report)|fed (?:governor|vice)|flash (?:manufacturing|services)", re.I)


def weight(name):
    return 3 if HUGE.search(name) else 2 if BIG.search(name) else 1


def the_news(lines):
    """[(day, time, money, name)] off the calendar."""
    found, day, when = [], "", ""
    for before, line in zip(lines, lines[1:]):
        name = ONE_OF_THEM.match(line)
        row = name and re.search(A_ROW + re.escape(name[1]) + "$", before)
        if not row:
            continue
        if row["d"]:
            day, when = row["d"], row["t"] or ""
        when = row["t"] or when
        found.append((day, when, row["m"], name[1]))
    return found


def at_time(when):
    hour = re.match(r"(\d+):(\d\d)([ap])m", when)
    return f"at {hour[1]}{':' + hour[2] if hour[2] != '00' else ''} {hour[3].upper()}M" if hour else "all day" if when == "All Day" else "at a time that isn't set" if when == "Tentative" else ""


def is_past(when, now):
    hour = re.match(r"(\d+):(\d\d)([ap])m", when)
    return bool(hour) and (int(hour[1]) % 12 + 12 * (hour[3] == "p"), int(hour[2])) <= (now.hour, now.minute)


def together(rows, period, everybodys, most=99):
    """["Core CPI and CPI at 8:30 AM", "Crude Oil Inventories at 10:30 AM"]: what comes out at the same time goes together. The biggest ones stay when there are too many."""
    groups = []
    for day, when, money, name in rows:
        plain = re.sub(r" [mqy]/[mqy]$", "", name)
        named = f"{plain} for {WHOSE[money]}" if everybodys and money in WHOSE else plain
        if not groups or groups[-1][:2] != [day, when]:
            groups.append([day, when, [], 0])
        groups[-1][2] += [named] if named not in groups[-1][2] else []
        groups[-1][3] = max(groups[-1][3], weight(name))
    kept = sorted(sorted(range(len(groups)), key=lambda place: -groups[place][3])[:most])
    label = lambda day: "" if period == "day" else f" {WEEKDAYS[day[:3]]}" if period == "week" else f" {WHOLE_MONTH[day.split()[1]]} {day.split()[2]}"
    return [f"{listed(names)}{label(day)} {at_time(when)}".rstrip() for day, when, names, _ in (groups[place] for place in kept)]


def say_news(page, lines, asked, now):
    asked_for = re.search(r"[?&](day|week|month)=(\w+)", page)
    period, which = asked_for.groups() if asked_for else ("week", "this")
    called = which if period == "day" else f"{which} {period}"
    if not any(re.match(rf"# {called}: ", line, re.I) for line in lines) or not any(re.search(rf"(?:^|\s)Date {A_DAY}|\"(?:Top of|Default) Page\"", line) for line in lines):
        return ""  # it isn't there yet
    rows = the_news(lines)
    if not rows:
        return f"Nothing's on the calendar {called}."
    everybodys = len({money for _, _, money, _ in rows}) > 1
    opening = f"{called.capitalize()}: "
    if called == "today":
        ahead = [row for row in rows if not is_past(row[1], now)]
        opening = "It's all out for today: " if not ahead else "Still to come today: " if len(ahead) < len(rows) else opening
        rows = ahead or rows
    if len(rows) > 5:
        rows, everything = [row for row in rows if weight(row[3]) >= 2], len(rows)
        if not rows:
            return f"{everything} things {called}, and none of them are the big ones."
        opening = f"The big ones {called}: "
    said = together(rows, period, everybodys, 6)
    return opening + in_a_row(said) + "."


# ---------------------------------------------------------------- GitHub

A_RUN = re.compile(r"(completed successfully|failed|cancelled|canceled|currently running|in progress|queued|waiting|skipped|timed out|startup failure)\b.*?: .+ #\d+", re.I)
WENT = {"completed successfully": "passed", "failed": "failed", "timed out": "failed", "startup failure": "failed", "cancelled": "was cancelled", "canceled": "was cancelled", "skipped": "was skipped"}


def say_runs(page, lines, asked, now):
    runs = []
    for line in lines:
        run = A_RUN.match(line)
        when = re.search(rf"\b(Today|Yesterday|(?:{MONTHS}) \d+(?:, \d+)?) at (\d+:\d\d [AP]M)", line)
        if run:
            runs.append([WENT.get(run[1].lower(), ""), ""])
        elif when and runs and not runs[-1][1]:
            day = when[1].lower() if when[1] in ("Today", "Yesterday") else f"{WHOLE_MONTH[when[1][:3]]}{when[1][3:]}"
            runs[-1][1] = f", {day} at {when[2]}"
    if not runs:
        return ""
    went, when = runs[0]
    if not went:
        return "It's still running." + (f" The one before it {runs[1][0]}." if len(runs) > 1 and runs[1][0] else "")
    good, bad = re.search(r"\b(?:pass\w*|green|go through|went through|okay|ok|work\w*|succeed\w*)\b", asked, re.I), re.search(r"\b(?:fail\w*|red|broken?|broke)\b", asked, re.I)
    yes = went == "passed" if good else went == "failed" if bad else None
    return ("" if yes is None or not asking(asked) else "Yes. " if yes else "No. ") + f"The last run {went}{when}."


def count(text):
    return int(re.sub(r"\D", "", text) or 0)


def say_traffic(page, lines, asked, now):
    views, people = (next((match[1] for match in (re.match(rf"([\d,]+) {name}\b", line) for line in lines) if match), None) for name in ("Views?", "Unique visitors?"))
    if views is None or people is None:
        return ""
    if not count(people):
        return "Nobody in the last 14 days."
    return f"{'One person' if count(people) == 1 else people + ' people'}, {'once' if count(views) == 1 else 'twice' if count(views) == 2 else views + ' times'} in the last 14 days."


def say_stars(page, lines, asked, now):
    many = next((match[1] for match in (re.search(r'link "All ([\d,]+)"', line) for line in lines) if match), None)
    return "" if many is None else "Nobody yet." if not count(many) else "It has one star." if count(many) == 1 else f"It has {many} stars."


def say_open(page, lines, asked, now):
    many = next((match[1] or match[2] for match in (re.search(r'link "(?:Open \(([\d,]+)\)|([\d,]+) Open)"', line) for line in lines) if match), None)
    what = "pull request" if "/pulls" in page else "issue"
    return "" if many is None else f"No open {what}s." if not count(many) else f"One open {what}." if count(many) == 1 else f"{many} open {what}s."


# ---------------------------------------------------------------- LinkedIn

def say_impressions(page, lines, asked, now):
    many = next((match[1] for match in (re.match(r"([\d.,]+[KM]?) Impressions?\b", line) for line in lines) if match), None)
    days = next((match[1] for match in (re.search(r'button "(\d+ days)"', line) for line in lines) if match), None)
    return f"{many} impression{'s' * (many != '1')}{' in the last ' + days if days else ''}." if many else ""


def say_viewers(page, lines, asked, now):
    found = next(filter(None, (re.match(r"([\d,]+\+?) Profile viewers? in the past (\d+ days)", line) for line in lines)), None)
    return f"{'One person' if found[1] == '1' else found[1] + ' people'} in the past {found[2]}." if found else ""


def say_invites(page, lines, asked, now):
    names = [match[1] for match in (re.search(r'"Accept (.+?)[\u2019\']s invitation"', line) for line in lines) if match]
    if names:
        return f"One person: {names[0]}." if len(names) == 1 else f"{len(names)} people: {listed(names)}."
    return "Nobody's waiting." if any(re.search(r"\bno (?:new |pending )?invitations\b", line, re.I) for line in lines) else ""


# ---------------------------------------------------------------- the market, on Yahoo Finance

NUMBERS = re.compile(r"(?P<p>[\d,]+(?:\.\d+)?) (?P<c>[+\-\u2212][\d,.]+|0\.00) (?P<x>[+\-\u2212]?[\d.]+)%")
INDEXES = {"S&P 500": ("the S&P 500", r"s ?(?:&|and|n) ?p|spx|spy"), "Dow 30": ("the Dow", r"dow"), "Nasdaq": ("the Nasdaq", r"nasdaq|nas ?dac|q ?q ?q"), "Russell 2000": ("the Russell 2000", r"russell"), "VIX": ("the VIX", r"vix")}


def off_the_page(lines, within=3):
    """[("AvePoint, Inc.", "21.82", 12.33)]: each name, its price, and how far it's up or down in percent."""
    found = []
    for place, line in enumerate(lines):
        name = re.match(r'\[\d+\] link "(.+)"$', line)
        if name and name[1] != "Advanced Chart":
            numbers = next(filter(None, (NUMBERS.match(later) for later in lines[place + 1 : place + 1 + within])), None)
            if numbers and name[1] not in [one[0] for one in found]:
                found.append((name[1], numbers["p"], float(numbers["x"].replace("\u2212", "-"))))
    return found


def short(name):
    return re.sub(r"(?:,? (?:Inc|Corp|Corporation|Ltd|Limited|Co|Company|Holdings?|Group|N\.V|S\.A|plc|PLC|LLC|L\.P|SE|AG)\.?)+$", "", name)


def percent(number, places=1):
    return f"{abs(number):.{places}f}%"


def say_movers(page, lines, asked, now):
    top = next((place for place, line in enumerate(lines) if re.match(r"# (?:Top |Most |Trending )?.*(?:Gainers|Losers|Active|Trending|Tickers)", line)), None)
    found = off_the_page(lines[top:])[:3] if top is not None else []
    if len(found) < 3:
        return ""
    way = lambda number: "up" if number > 0 else "down"
    if "gainers" in page or "losers" in page:
        first, *rest = found
        return f"{short(first[0])}'s {way(first[2])} {percent(first[2])}, " + " and ".join(f"{short(name)} {percent(number)}" for name, _, number in rest) + "."
    return in_a_row([f"{short(name)}, {way(number)} {percent(number)}" for name, _, number in found]) + "."


def say_market(page, lines, asked, now):
    numbers = {name: (price, change) for name, price, change in off_the_page(lines, 1) if name in INDEXES}
    if not {"S&P 500", "Dow 30", "Nasdaq"} <= set(numbers):
        return ""
    closed = any(re.search(r"markets? (?:are |is )?closed", line, re.I) for line in lines)
    wanted = [name for name, (_, called) in INDEXES.items() if name in numbers and re.search(rf"\b(?:{called})\b", asked, re.I)]
    did = lambda change: (" closed" if closed else "'s") + (" flat" if not change else f" {'up' if change > 0 else 'down'} {percent(change, 2)}")
    capital = lambda text: text[:1].upper() + text[1:]
    names = wanted or ["S&P 500", "Dow 30", "Nasdaq"]
    ups = [numbers[name][1] > 0 for name in names]
    yes_or_no = YES_OR_NO.match(asked) and re.search(r"\b(?:up|green|higher|rally\w*|down|red|lower|tank\w*|crash\w*)\b", asked, re.I) and not re.search(r"\bor\b", asked, re.I)  # "is it up or down?" isn't one
    opening = "" if not yes_or_no else "It's mixed. " if len(set(ups)) > 1 else "Yes. " if ups[0] == bool(re.search(r"\b(?:up|green|higher|rally\w*)\b", asked, re.I)) else "No. "
    if len(wanted) == 1:
        price, change = numbers[wanted[0]]
        return f"{opening}{capital(INDEXES[wanted[0]][0])}{did(change)}, at {price}."
    return opening + capital(in_a_row([f"{INDEXES[name][0]}{did(numbers[name][1])}" for name in names])) + "."


CONTRACTS = (("S&P 500 (Mini)", "S&P futures were"), ("NASDAQ (Mini)", "the Nasdaq's were"), ("Dow (mini)", "the Dow's were"))


def say_futures(page, lines, asked, now):
    """CNBC's futures, in points. They run about ten minutes behind, so the time goes first."""
    said, when, points = [], "", False
    for name, called in CONTRACTS:
        place = next((place for place, line in enumerate(lines) if line == f"# {name}"), None)
        words = " ".join(lines[place + 1 : place + 6]).split(" # ")[0] if place is not None else ""
        change, at = re.search(r"\bFUTURE [\d,.]+ CHANGE (UNCH|[+\-\u2212]?[\d,.]+)", words), re.search(r"Last updated: .*?\| (\d+:\d\d [AP]M)", words)
        if change:
            number = change[1].replace("\u2212", "-")
            flat = not re.search(r"[1-9]", number)
            said.append(f"{called} flat" if flat else f"{called} {'down' if number.startswith('-') else 'up'} {number.lstrip('+-')}{'' if points else ' points'}")
            points = points or not flat
            when = when or (at[1] if at else "")
    return f"{'At ' + when + ', ' if when else ''}{in_a_row(said)}." if len(said) == len(CONTRACTS) else ""


# ---------------------------------------------------------------- which page is which

READS = [(re.compile(pattern), reader) for pattern, reader in (
    (r"forexfactory\.com/calendar\?(?:day|week|month)=", say_news), (r"github\.com/[^/]+/[^/]+/actions/?$", say_runs), (r"github\.com/[^/]+/[^/]+/graphs/traffic", say_traffic), (r"github\.com/[^/]+/[^/]+/stargazers", say_stars), (r"github\.com/[^/]+/[^/]+/(?:issues|pulls)/?$", say_open),
    (r"linkedin\.com/analytics/creator/content", say_impressions), (r"linkedin\.com/analytics/profile-views", say_viewers), (r"linkedin\.com/mynetwork/invitation-manager", say_invites),
    (r"finance\.yahoo\.com/markets/stocks/(?:gainers|losers|most-active|trending)", say_movers), (r"finance\.yahoo\.com/markets/?$", say_market), (r"cnbc\.com/markets/pre-markets", say_futures))]


def knows(page):
    return next((reader for pattern, reader in READS if pattern.search(page or "")), None)


def read(page, lines, asked, now=None, source=""):
    """What to say about it, ("go", the page that has it) when it's on another one, or "" when the page isn't all there yet."""
    reader, now = knows(page), now or datetime.now()
    if reader is say_news and econ.there(source):
        return econ.read(page, source, asked or "", now)
    return reader(page, lines, asked or "", now) if reader else ""


# ---------------------------------------------------------------- on your Mac

def there(now, wanted):
    """True when that page is the one that's up. Sites add a little to an address once they load."""
    now, wanted = urlsplit(now), urlsplit(wanted)
    bare = lambda parts: re.sub(r"^www\.", "", parts.netloc) + parts.path.rstrip("/")
    return bare(now).startswith(bare(wanted)) and (not wanted.query or wanted.query in now.query)


def then(page, seconds=9):
    """Waits for the page you asked for, then says what it says. It stops the moment you hold the key again or go somewhere else."""
    import aware
    import buttons
    import mac
    import safari

    if not knows(page) or mac.MORE_TO_DO:
        return False
    asked, start, been_there, more = aware.NOW.get("said", ""), time.time(), False, 1
    while time.time() - start < seconds and not mac.called_away():
        place = mac.front()
        if there(place["page"], page):
            been_there = True
            app = buttons.program(place["pid"], place["name"]) if place["pid"] and buttons.allowed() else None
            tab = safari.front_tab() if knows(page) is say_news else None
            source = safari.page_source(tab) if tab and there(tab["address"], page) else ""
            lines = buttons.outline(app, everything=True, most=400, letters=24_000, enough=mac.called_away)[0] if app and not econ.there(source) else []
            said = read(page, lines, asked, None, source)
            if isinstance(said, tuple):  # "when's CPI?", and it isn't until next month
                if not more or not safari.go_to(tab, said[1]):
                    return False
                page, start, been_there, more = said[1], time.time(), False, more - 1
            elif said:
                return mac.speak(said) if asking(asked) else mac.tell(said, min(12, 4 + len(said) / 25)) or True
        elif been_there:
            return False  # you've gone on to something else
        time.sleep(0.4)
    return False


def price_when_up(symbol, seconds=16):
    """"What's IonQ at?", and its chart had to be opened: the price is in the tab's name once it's there."""
    import mac
    import price_watch

    start = time.time()
    while time.time() - start < seconds and not mac.called_away() and not mac.MORE_TO_DO:
        time.sleep(0.6)
        said = price_watch.off_a_tab(symbol)
        if said:
            return mac.speak(said)
    return False
