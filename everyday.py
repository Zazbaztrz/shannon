"""Everyday things: doing something later, your lists, calls, new documents, and what you were working on.

"At 9:25 pull up MNQ", "pause the music in ten minutes", "add milk to my grocery list", "call mom", "open the spreadsheet I was working on".
The first half works out what you meant and changes nothing. The second half does it.

A call only gets as far as the button: you press Call. An event only gets as far as the form: you press Save.
"""

import re
import subprocess
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote, quote_plus, urlencode

import controls
import questions
import right_now
import scripts
import wording
from controls import full
from hud import tell

HOME = Path.home()

# ---------------------------------------------------------------- doing it later

BELL = re.compile(  # "when the market opens", "at the close"
    r"(?:(?:right )?(?:when|once|as soon as|the (?:second|minute|moment)(?: that)?) (?:the )?(?:stock |us |u\.s\. )?markets? (?P<w>opens?|closes?)(?: up)?|(?:right )?(?:at|on) (?:the )?(?:market(?:'s)? |stock market )?(?P<w2>opening bell|closing bell|opening|closing|open|close|bell)\b)(?: (?:today|tomorrow|in the morning))?", re.I)
ONE_AT_A_TIME = re.compile(r"\b(?:every|everyday|each|daily|weekly|weekdays|whenever|always|unless|if)\b", re.I)  # over and over is one for Claude
ITS_OWN_TIME = re.compile(  # here the time belongs to the thing, not to when to do it
    r"\b(?:remind\w*|timers?|alarms?|countdowns?|wake (?:me|us)|texts?|messages?|i?messages?|e-?mails?|notes?|types?|dictat\w+|write|weather|forecast|temperature|traffic|scores?|games?|matchup|meetings?|appointments?|reservations?|tables?|tickets?|flights?|trains?|tee ?times?|dinner|lunch|breakfast|class(?:es)?|movies?|showtimes?|calendar|schedule|agenda|events?|parking|haircut|directions|routes?)\b", re.I)
DOING = re.compile(r"^(?:(?:please|can you|could you|and|then|just|go ahead and|hey|shannon)[\s,]+)*(?:pull (?:me )?up|bring up|open|launch|start|play|put|pause|stop|resume|unpause|turn|shut|close|quit|exit|lock|mute|unmute|switch|change|go|take me|set|hide|run|let|dim|reload|refresh|get|throw|crank|lower|raise|skip|make|sleep|scroll|click|press|(?:ask|tell|have) claude)\b", re.I)
SEARCHING = re.compile(r"^(?:(?:please|can you|could you|just|shannon)[\s,]+)*(?:search|look|find|google|get me|go to the|directions?)\b", re.I)
CAN_WAIT = {"media", "volume", "system", "quit", "close app", "app", "url", "urls", "folder", "settings", "brightness", "brightness to", "awake", "side by side", "window", "desktop", "mission control", "tab", "file", "newest", "recent", "new chat", "claude", "apple shortcut", "screenshot", "browser", "hide", "bring back", "space", "last app", "new file", "open in", "quit shannon", "video", "ask about", "find note", "two windows", "spotify"}
ONLY_NOW = {"close", "close tabs", "click", "click each", "press", "press any", "part", "press number", "key", "scroll", "find", "menu", "quiz", "reveal"}  # these go by what's on the screen
TO_CLAUDE = re.compile(r"^(?:(?:please|can you|could you|and|then|just)[\s,]+)*(?:ask|tell|have) claude\b.{3,}", re.I)
AT_MOST = 36 * 3600  # "when the market opens" can be a weekend away. Anything else that far off is one for Claude


def bell(closing, now):
    """When the stock market next opens or closes, on this Mac's own clock."""
    there = right_now.new_york()
    if there is None:
        return None
    ahead = timedelta(minutes=round((datetime.now() - there).total_seconds() / 60))
    there = now - ahead
    day = right_now.next_open(there.date())
    while True:
        hour, minute = (right_now.closing(day), 0) if closing else (9, 30)
        when = datetime(day.year, day.month, day.day, hour, minute)
        if when > there:
            return when + ahead
        day = right_now.next_open(day + timedelta(days=1))


ABOUT_THE_MARKET = re.compile(r"\b(?:market|opening bell|the open|pre-?market|futures|charts?|stocks?|options|positions?|stops?|trades?|entry|entries|levels?|gap|watch ?list|(?-i:MNQ|NQ|ES|MES|YM|MYM|RTY|M2K|CL|MCL|GC|MGC|SPY|QQQ|SPX|VIX|TSLA|NVDA)|nasdaq|s&p|dow)\b", re.I)


def before_the_open(when, now):
    """"At 9:25", when it's about the market: the morning, just before it opens, rather than tonight."""
    opening = bell(False, now)
    return opening.replace(minute=when.minute) if opening and opening.hour == 9 and opening.replace(minute=when.minute) > now else when


def reminder_for_the_open(action, text, now=None):
    """"Remind me at 9:25 to check MNQ"."""
    if action and action[0] == "reminder" and action[1][1] and action[1][1].hour == 21 and ABOUT_THE_MARKET.search(action[1][0]) and not re.search(r"\b(?:[ap]\.?\s?m|tonight|today|evening|night|21)\b", text, re.I):
        return "reminder", (action[1][0], before_the_open(action[1][1], now or datetime.now().replace(microsecond=0)))
    return action


def split_time(text):
    """("pull up MNQ", {"h": "9", "m": "25"}, True) for "at 9:25 pull up MNQ". True when the time comes first. The times are the way controls.moment() wants them."""
    times, rest = {}, text
    for _ in range(3):
        for name, pattern in controls.PIECES.items():
            match = None if name in times else re.match(rf"^(?:{pattern})[\s,]+(?:(?:then|and|just|please)\s+)*(?P<rest>\S.*)$", rest, re.I)
            if not match or name == "clock" and not (re.match(r"(?:at|by|around)\b", rest, re.I) or match["ap"] or match["named"]):
                continue
            times[name] = {key: value for key, value in match.groupdict().items() if value and key != "rest"}
            rest = match["rest"]
    if {"len", "clock"} & times.keys():
        return rest, {key: value for piece in times.values() for key, value in piece.items()}, True
    found, rest = controls.when_and_what(text)
    return rest, found, False


clock_right = controls.clock_right


ROUND_THE_BELL = re.compile(  # "5 minutes before the close", "when the market opens tomorrow"
    rf"(?:(?:for |at )?(?P<n>{controls.NUMBER}|an?|a few|a couple(?: of)?|half an) (?P<u>minutes?|mins?|hours?) (?P<w>before|after|prior to|past) (?:the )?|(?:right )?(?:for|at|when|on|until|till|once|as soon as) (?:the )?|(?P<w2>before|after) (?:the )?)(?:stock )?(?:market(?:'s)? )?(?P<b>opens?|closes?|opening(?: bell)?|closing(?: bell)?|bell)\b(?! (?:day|night|house|mic|of|ceremony|costs?|date|act|line|party|weekend|game|up shop|season))(?P<t> tomorrow)?", re.I)


def round_the_bell(text, now):
    """"Remind me 5 minutes before the close to check my stops", "set a timer for the close"."""
    text = re.sub(r"(?:[\s,]+(?:please|real (?:quick|fast)|for me|right now|man|bro|dude|thanks?(?: you)?(?: man| bro| so much)?|if you can|when you (?:get|have) a (?:chance|sec|second|minute)))+$", "", text, flags=re.I)
    ask = re.match(r"(?:(?:can|could|would) you |please |hey |let's |i (?:need|want|'d like) you to |go ahead and |just |i need to )*(?:(?P<r>remind me|let me know|notify me|alert me|ping me|warn me|give me a (?:heads[- ]?up|shout|ping|warning))|set (?:me )?(?:a |an )?(?P<k>timer|alarm|reminder))\b", text, re.I)
    found = ask and ROUND_THE_BELL.search(text, ask.end())
    if not found or found["b"].lower() == "bell" and not found["w"]:
        return None
    if re.search(r"\b(?:at|by|around) (?:\d|noon|one\b|two\b|three\b|four\b|five\b|six\b|seven\b|eight\b|nine\b|ten\b|eleven\b|twelve\b)|\bin (?:an?|\d+|\w+) (?:minutes?|hours?)\b", text[ask.end() : found.start()] + text[found.end() :], re.I) and not found["n"]:
        return None  # "at 9:25 to get ready for the open" says when already
    closes = "clos" in found["b"].lower() or found["b"].lower() == "bell"
    count = {"a": 1, "an": 1, "half an": 0.5, "a few": 3, "a couple": 2, "a couple of": 2}.get((found["n"] or "").lower()) or controls.number(found["n"] or "0") or 0
    shift = timedelta(minutes=-15 if (found["w2"] or "").lower() == "before" else 5) if found["w2"] else timedelta(minutes=count * (60 if (found["u"] or "").lower().startswith("h") else 1) * (-1 if re.match(r"before|prior", found["w"] or "", re.I) else 1))
    start = datetime(now.year, now.month, now.day) + timedelta(days=1) if found["t"] else now
    when = bell(closes, max(now, start) - min(shift, timedelta(0)))
    when = when and when + shift
    if not when or when <= now:
        return None
    does = f"The market {'closes' if closes else 'opens'}" + (f" in {found['n']} {found['u']}" if shift < timedelta(0) else "")
    if (ask["k"] or "").lower() == "timer":
        return "timer", (round((when - now).total_seconds()), "")
    words = re.sub(r"^[\s,]*(?:to|about|that|for)\s+", "", (text[ask.end() : found.start()] + " " + text[found.end() :]).strip(" ,."), flags=re.I).strip(" ,.")
    words = re.sub(r"\b(?:today|please)$", "", words, flags=re.I).strip(" ,.")
    return "reminder", (words[0].upper() + words[1:] if words else does, when)


AN_ALERT = re.compile(
    r"(?:(?:can|could|would|will) you |please |hey |just )*(?:(?:set|make|create|put|give me)(?: me)?(?: up)?(?: an| the)? alerts? (?:for|at)|alert me at|(?:let me know|tell me|remind me|notify me|alert me|ping me) (?:when|once|as soon as) it(?:'s| is| gets to be| hits| turns)) "
    r"(?P<t>(?:\d{1,2}(?::\d\d)? ?[ap]\.? ?m\.?|\d{1,2}:\d\d|noon|midnight|\d{1,2} o'?clock|(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(?: (?:o'?clock|fifteen|thirty|forty[ -]five))(?: [ap]\.? ?m\.?)?)(?: (?:today|tomorrow|tonight|in the (?:morning|afternoon|evening)))?)", re.I)


def can_wait(rest, by_name=False):
    """What Shannon can do by itself later on: ("do", the words to do it by, what that is). ("refuse", why, None) for what goes by the screen in front of you, and None for the rest."""
    import commands
    import shortcuts

    said = ("Shannon, " if by_name else "") + rest
    if TO_CLAUDE.match(rest):
        return "do", rest, ("claude", rest)
    done = commands.would_do(shortcuts.expand(rest) or said)  # "at 9, do my morning routine"
    steps = done[1] if done and done[0] == "steps" else [done]
    only_opens = done and all(kind in ("app", "quit", "close app", "hide") or kind == "url" and re.fullmatch(r"https://[^/?#]+/?", value or "") for kind, value in steps)
    if ITS_OWN_TIME.search(rest) and not only_opens:  # "open Notes" is fine, and "write a note" isn't
        return None
    if done and any(kind in ONLY_NOW for kind, _ in steps):
        return "refuse", "I can't put that one off, because the screen could look different by then. Say it when you want it.", None
    return ("do", said, done) if done and all(kind in CAN_WAIT for kind, _ in steps) else None


def later(text, now=None):
    """("later", (when, what to do then)), or None when it's for right now, or not something Shannon can put off."""
    import commands
    import price_watch

    name = commands.BY_NAME.match(text)
    plain = re.sub(r"\s+", " ", (text[name.end():] if name else text).replace("\u2019", "'")).strip(" ,.?!")
    plain = re.sub(r"[\s,]+(?:please|for me|thanks|thank you|okay|ok)$", "", plain, flags=re.I)
    if len(plain.split()) < 3 or len(plain.split()) > 24 or ONE_AT_A_TIME.search(plain):
        return None
    plain = clock_right(plain)
    now = now or datetime.now().replace(microsecond=0)
    at_the_bell = round_the_bell(plain, now)
    if at_the_bell:
        return at_the_bell
    an_alarm = AN_ALERT.fullmatch(re.sub(r"\b(when it's|when it is|once it's|when it gets to be|when it hits) (1[0-2]|[1-9])[ .]([0-5]\d)\b", r"\1 \2:\3", plain, flags=re.I))
    if an_alarm and not price_watch.parse(text):  # "set an alert for 5 PM", "let me know when it's noon"
        return controls.reminders(f"set an alarm for {an_alarm['t']}", now)
    what = rf"(?: (?:{controls.IT}|{controls.THE}(?:{controls.PLAYING}|{controls.SOUND})|(?:my|the) (?:mac|computer|laptop|macbook)|yourself|everything))?"
    until = full(rf"(?:(?P<a>pause|mute|silence){what}|(?:keep|leave) (?:it|everything|the (?:music|sound)) (?P<b>paused|muted|quiet)) (?:until|till|'?til) (?P<t>.+?)", plain)
    if until and full(r"(?:i (?:say|tell you)(?: so| otherwise| to)?|i(?:'m| am) (?:back|done)|i (?:get|come) back|further notice|then)", until["t"]):
        return ("media", "pause") if (until["a"] or until["b"]).lower() in ("pause", "paused") else ("volume", ("mute", True))
    if until:  # "mute it until five"
        the_bell = full(r"(?:the )?(?:stock )?(?:market )?(?P<b>opens?|closes?|open|close|bell)", until["t"])
        when = bell("open" not in the_bell["b"].lower(), now) if the_bell else controls.moment(split_time(f"at {until['t']} mute it")[1], now) if {"h", "named"} & split_time(f"at {until['t']} mute it")[1].keys() else None
        if when and 60 <= (when - now).total_seconds() <= AT_MOST:
            quiet = (until["a"] or until["b"]).lower() not in ("pause", "paused")
            return "steps", [("volume", ("mute", True)) if quiet else ("media", "pause"), ("later", (when.timestamp(), "unmute" if quiet else "play"))]
    held = full(rf"(?P<a>pause|mute){what} for (?P<t>{controls.LENGTH})(?: please)?", plain)
    if held and not full(r"(?:a|an|one|a few|a couple(?: of)?) (?:seconds?|secs?|minutes?|mins?)", held["t"]) and 60 <= (controls.seconds(held["t"]) or 0) <= AT_MOST:  # "pause it for ten minutes". "Pause it for a second" is only a way of talking
        quiet = held["a"].lower() == "mute"
        return "steps", [("volume", ("mute", True)) if quiet else ("media", "pause"), ("later", ((now + timedelta(seconds=controls.seconds(held["t"]))).timestamp(), "unmute" if quiet else "play"))]
    if re.search(r"\bin (?:one|1) minute$", plain, re.I) and commands.opens_a_chart(commands.one(re.sub(r"\bin (?:one|1) minute$", "on the one minute", plain, flags=re.I))):
        return None  # "MNQ in one minute" is the one minute chart
    around = re.search(rf"\b(?P<n>{controls.NUMBER}|an?|a few|a couple(?: of)?) (?P<u>minutes?|mins?|hours?) (?P<w>before|after|past|prior to|until) (?=(?:the )?(?:stock )?market(?:'s)? |the (?:open|close|opening|closing|bell)\b)", plain, re.I)
    shift = 0
    if around:  # "five minutes before the market opens"
        many = {"a": 1, "an": 1, "a few": 3, "a couple": 2, "a couple of": 2}.get(around["n"].lower()) or controls.number(around["n"]) or 0
        shift = many * (60 if around["u"].lower().startswith("h") else 1) * (-1 if re.match("before|prior|until", around["w"], re.I) else 1)
        plain = plain[: around.start()] + ("when " if re.match(r"(?:the )?(?:stock )?market(?:'s)? (?:open|clos)", plain[around.end():], re.I) else "at ") + plain[around.end():]
    ring = BELL.search(plain)
    if ring and (not plain[: ring.start()].strip() or not plain[ring.end():].strip(" ,")):
        first = not plain[: ring.start()].strip()
        rest = (plain[ring.end():] if first else plain[: ring.start()]).strip(" ,")
        tomorrow = re.search(r"\btomorrow$", ring.group(), re.I)
        when = bell("clos" in ring.group().lower(), max(now, datetime(now.year, now.month, now.day) + timedelta(days=1)) if tomorrow else now - timedelta(minutes=min(0, shift)))
        when = when and when + timedelta(minutes=shift)
    else:
        rest, times, first = split_time(plain)
        if not {"len", "h", "named"} & times.keys():
            return None
        when = controls.moment(times, now)
        sure_time = {"len", "m", "w", "ap", "named"} & times.keys()
    call = calling(rest) if rest and when else None
    if call and (when - now).total_seconds() >= 3:  # nobody's at the Mac waiting for a phone call to come up
        return "reminder", (rest[:1].upper() + rest[1:], when)
    if not rest or not when or not first and not DOING.match(rest) or re.match(r"(?:to|that|about|for|i|we|you|he|she|they|it|is|are|was|what|when|how|why|who|where|which)\b", rest, re.I):
        return None
    if not 3 <= (when - now).total_seconds() <= (100 * 3600 if ring else AT_MOST):
        return None
    rest = re.sub(r"^(?:then|and|please)[\s,]+", "", rest, flags=re.I)
    waits, said, done = can_wait(rest, bool(name)) or (None, None, None)
    if waits != "do":
        return waits and (waits, said)
    if done[0] == "claude":
        return "later", (when.timestamp(), said)
    steps = done[1] if done[0] == "steps" else [done]
    if not ring and not sure_time and done[0] in ("volume", "brightness", "browser"):
        return None  # "set the volume at 10"
    if not ring and when.hour == 21 and not {"ap", "p1", "p2", "today", "len", "named"} & times.keys() and any("tradingview.com/chart" in str(what) for _, what in steps):
        when = before_the_open(when, now)
    if done[0] in ("url", "urls") and not first and (SEARCHING.match(rest) or re.search(r"[?&/](?:q|query|search_query|search|k)[=/]", str(done[1])) and not re.match(r"(?:(?:please|can you|could you|just)[\s,]+)*(?:play|put on|start)\b", rest, re.I)):
        return None  # "search for restaurants open at 9"
    return "later", (when.timestamp(), said)


# ---------------------------------------------------------------- lists

NAMED_LIST = r"(?:grocer(?:y|ies)|shopping|to[\s-]?do(?:s|'s)?|tasks?|packing|christmas|holiday|gifts?|wish|bucket|errands?|chores?|work|school|homework|reading|books?|movies?|costco|target|walmart|publix|harris teeter|home depot|lowe's|party|camping|golf|travel|vacation|house|car)"
A_LIST = rf"(?:(?:my|the|our) )?(?P<l>{NAMED_LIST}|(?<=my )(?!(?:watch|play|wait|mailing|e-?mail|contact|guest|black|white|drop|check|price|stock|bulleted|numbered|top|client|customer|lead|prospect|invit\w+|attendee|employee|vendor|holdings?|fund|etf|friends?|block|allow)[\s-]?list)[\w']+)[\s-]?list"
THEM = r"(?:it|this|that|these|those|them|one|something|everything|anything|(?:this|the|that) (?:page|site|link|article|video|song|chart|ticker|symbol))"
IN_REMINDERS = re.compile(r"grocer|shopping|to[\s-]?do|task|packing|errand|chore|reminder|gift|wish|bucket", re.I)
TOGETHER = re.compile(  # one thing, for all the "and"
    r"\b(?:(?:mac(?:aroni)?|ham|bacon|broccoli|egg|eggs) and cheese|peanut butter and jelly|half and half|salt and pepper|(?:chips|crackers) and (?:salsa|dip|queso|guac\w*|cheese)|(?:pork|rice|red beans|beans) and (?:beans|rice)|fish and chips|m and m'?s|oil and vinegar|head and shoulders|arm and hammer|ben and jerry'?s?|spaghetti and meatballs|biscuits and gravy|bread and butter pickles|cookies and cream|"
    r"salt and vinegar \w+|sour cream and onion \w+|bath and body \w+|johnson and johnson|black and decker|dolce and gabbana)\b", re.I)


TO_DO = (r"(?:(?:call|e-?mail|text|message|book|buy|get|pick|drop|send|finish|start|write|read|study|clean|wash|pay|order|schedule|ask|tell|check|fix|go|meet|print|return|cancel|renew|sign|submit|apply|practice|work|walk|feed|make|cook|do|review|update|post|register|"
         r"prepare|prep|pack|plan|find|look|research|watch|take|bring|set|talk|reply|respond|follow|confirm|organi[sz]e|download|install|back|charge|mow|vacuum|hit|stop|grab|turn|move|put|add|file|mail|visit|see|learn|edit|record|upload|reschedule|order|refill)\b)")


def items_in(said, which):
    """["Eggs", "Bacon"] from "eggs and bacon" for the store. Anywhere else "call mom and dad" is one thing."""
    kept = {}

    def hold(match):
        kept[f"\x00{len(kept)}\x00"] = match.group()
        return list(kept)[-1]

    parts = re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+(?:also\s+)?(?:(?:a|an|some|the)\s+)?" if re.search(r"grocer|shopping|packing|costco|target|walmart|publix|teeter|depot|lowe", which, re.I) else rf"\s*;\s*|\s*,\s*(?:and\s+|then\s+)*(?={TO_DO})|\s+and\s+(?:also\s+|then\s+)*(?={TO_DO})", TOGETHER.sub(hold, said))
    found = []
    if re.search(r"grocer|shopping|costco|target|walmart|publix|teeter", which, re.I):  # "eggs milk and chicken": said without a comma
        parts = [one.strip() for part in parts for one in re.sub(r"\b(eggs|bananas|apples|oranges|grapes|strawberries|blueberries|lemons|limes|avocados|tomatoes|potatoes|onions|carrots|cucumbers|mushrooms|noodles|cookies|crackers|chips|pretzels|almonds|tortillas|buns|bagels|snacks|napkins|paper towels|toilet paper|trash bags|batteries|sponges|vegetables|veggies|milk(?= (?:eggs|bread|butter|cheese|chicken|bacon|bananas|juice|coffee|cereal)\b)|bread(?= (?:milk|eggs|butter|cheese|chicken|bacon)\b)|butter(?= (?:milk|eggs|bread|cheese)\b)|(?<!cream )cheese(?= (?:milk|eggs|bread|butter|chicken|bacon)\b)|chicken(?= (?:milk|eggs|bread|butter|cheese|rice|bacon|pasta|broccoli|potatoes)\b)|rice(?= (?:milk eggs|eggs|bread|beans|chicken)\b)) (?=(?:" + FOOD.pattern[5:-3] + r")\b)", lambda one: one[1] + "\x01", part, flags=re.I).split("\x01")]
    for part in parts:
        for mark, words in kept.items():
            part = part.replace(mark, words)
        part = re.sub(r"^(?:some|also|and|a|an|the)\s+(?=\S)", "", part.strip(" ,."), flags=re.I) if len(parts) > 1 or re.match(r"(?:some|also)\b", part, re.I) else part.strip(" ,.")
        if part:
            found.append(part[:1].upper() + part[1:])
    return found


FOOD = re.compile(
    r"\b(?:milk|eggs?|bread|butter|cheese|yogurt|cream|chicken|beef|steak|pork|bacon|sausage|turkey|ham|fish|salmon|shrimp|tuna|rice|pasta|noodles|beans|cereal|oatmeal|granola|flour|sugar|salt|pepper|spices?|oil|vinegar|sauce|salsa|"
    r"ketchup|mustard|mayo|mayonnaise|ranch|syrup|honey|jam|jelly|peanut butter|nutella|coffee|creamer|tea|juice|soda|coke|sprite|water|gatorade|beer|wine|seltzer|ice cream|popsicles|ice|cookies?|crackers|chips|pretzels|popcorn|candy|"
    r"chocolate|gum|nuts|almonds|fruit|apples?|bananas?|oranges?|grapes?|strawberries|blueberries|berries|lemons?|limes?|avocados?|tomato(?:es)?|potato(?:es)?|onions?|garlic|carrots?|celery|cucumbers?|lettuce|spinach|broccoli|"
    r"peppers|mushrooms|corn|salad|vegetables|veggies|tortillas|buns|bagels|pizza|soup|snacks|protein (?:bars?|powder|shakes?)|paper towels|toilet paper|napkins|paper plates|trash bags|ziplocs?|foil|detergent|dish soap|soap|shampoo|"
    r"conditioner|toothpaste|deodorant|razors|tissues|dog food|cat food|cat litter|diapers|wipes|batteries|sponges|bleach)\b", re.I)
LATELY = {}  # the list you last said the name of
JUST_MY_LIST = re.compile(r"\bmy list\b(?! of\b)", re.I)


def lists(text):
    """("list", (how, which list, what)): the lists in the Reminders app."""
    found = the_lists(text)
    if found:
        if found[1][1]:
            LATELY.update(name=found[1][1], when=time.time())
        return found
    if JUST_MY_LIST.search(text) and not controls.CLAUDE_APP.search(controls.FRONT["app"]):
        lately = LATELY.get("name") if time.time() - LATELY.get("when", 0) < 900 else None
        groceries = re.match(r"\W*(?:(?:can|could|will) you |please |also |and )*(?:add|put|throw|stick|toss|write|take|cross|check|scratch)\b", text, re.I) and FOOD.search(text)
        which = "grocery" if groceries and lately not in ("shopping", "groceries") else lately
        found = the_lists(JUST_MY_LIST.sub(f"my {which or 'to do'} list", text))
        return found and (found[0], (found[1][0], which or "", found[1][2]))
    return None


def the_lists(text):
    in_claude = controls.CLAUDE_APP.search(controls.FRONT["app"])
    match = None if in_claude else full(r"(?:(?:can|could|will) you |please )*(?:make|create|start|add|set up)(?: me)?(?: up)? (?:a |an |another )?(?:new )?(?:(?:to[\s-]?do |reminders? |check)?list (?:called|named) (?:my |the )?(?P<a>[\w' \-]{2,30}?)|(?P<b>grocery|groceries|shopping|packing|christmas|gift|wish|reading|movie|watch|bucket|chores?|errands?|homework|study|party|camping|golf|work)(?: |-)?list)(?: (?:in|on) (?:my )?reminders)?(?: with (?P<i>\S.*?))?(?: (?:on|in) it)?(?: (?:please|for me))*", text)
    if match:
        which = (match["a"] or match["b"]).lower()
        return "list", ("make", re.sub(r" list$", "", which), items_in(controls.spelled_right(match["i"]), which) if match["i"] else [])
    match = full(rf"(?:(?:can|could|will) you |please |also |and |i need (?:you )?to )*(?:add|put|throw|stick|toss|jot|write|include|pop)(?: down)? (?P<i>\S.*?) (?:to|on|onto|in|into|down on) (?:{A_LIST}|(?:my |the )?(?P<r>reminders|to[\s-]?dos?|tasks|groceries)(?: app)?)(?: (?:please|for me|too|as well|real quick))*", text)
    if match and not full(THEM, match["i"]) and len(match["i"].split()) <= 25 and not (in_claude and not IN_REMINDERS.search(match["l"] or match["r"])):
        which = (match["l"] or match["r"]).lower()
        found = items_in(controls.spelled_right(match["i"]), which)
        return ("list", ("add", which, found)) if found else None
    match = full(rf"(?:(?:can|could|will) you |please |and |so )*(?:what(?:'s| is|s| do i have| have i got)(?: (?:left|all))?(?: on)?|read(?: me)?(?: out)?|show(?: me)?|tell me(?: what's on)?|pull up|bring up|check|let me (?:see|hear)|list)(?: everything on| what's on)? (?:{A_LIST}|(?:my |the )(?P<r>reminders|to[\s-]?dos|tasks))(?: (?:to me|out loud|aloud|please|for (?:me|today)|today|right now|again|look like))*", text) or full(
        r"what (?:are|were) (?:my |the )(?P<r>reminders|to[\s-]?dos|tasks|to[\s-]?do items)(?P<l>)(?: (?:for today|today|right now|again))*|what (?:do|did) (?:i|we) need (?:to (?:buy|get|pick up) )?(?:from|at) the (?P<s>grocery store|store|supermarket)", text)
    if match:
        found = match.groupdict()
        return "list", ("read", "grocery" if found.get("s") else (found.get("l") or found.get("r")).lower(), None)
    match = full(rf"(?:(?:can|could|will) you |please |and |okay |ok )*(?:check|cross|mark|tick|scratch|take|remove|delete|knock)(?P<o> off)? (?P<i>\S.*?)(?: (?P<d>as (?:done|complete|completed|finished|bought)|done|complete|completed)| (?:off|from|off of|off from|on)(?: of)? {A_LIST}| (?:off|from) (?:my |the )?(?P<r>reminders|to[\s-]?dos?|tasks))*", text)
    if match and not full(THEM, match["i"]) and not re.search(r"\b(?:box|check ?box|option|answer|row|column|cell|step|question|one)$", match["i"], re.I) and len(match["i"].split()) <= 10 and (match["l"] or match["r"] or match["d"] or match["o"] and re.match(r"(?:(?:can|could|will) you |please |and |okay |ok )*(?:check|cross|tick|mark)", text, re.I) and not in_claude) and not (in_claude and not IN_REMINDERS.search(match["l"] or match["r"] or "")) and not re.match(r"(?:the |this |that )?(?:box|email|message|page|tab|file|folder|photo|task \d)\b", match["i"], re.I):
        return "list", ("done", (match["l"] or match["r"] or "").lower(), re.sub(r"^(?:the|my|some) ", "", match["i"], flags=re.I))
    return None


# ---------------------------------------------------------------- calls

NOT_PEOPLE = re.compile(r"^(?:Claude|Shannon|Siri|Alexa|Google|It|This|That|Me|Us|Them|Him|Her|A|An|The|My|Your|On|For|Off|Out|Back|Up|Down|In|To|And|All|Every\w*|Some\w*|Any\w*|No\w*|Put|Call|Order|911|988|9 1 1|Nine)\b")
PEOPLE = controls.PEOPLE
DIGITS = r"\+?1?[\s.\-(]*\d{3}[\s.\-)]*\d{3}[\s.\-]*\d{4}"


def calling(text):
    """("call", (who, how)): "call mom", "FaceTime Katie", "give Kyle a ring"."""
    match = (re.match(rf"^(?i:(?:(?:can|could|will) you |please |hey )*(?P<v>call|phone|dial|ring|face ?time|video ?call|video chat(?: with)?))\s+(?P<w>{PEOPLE}|{DIGITS})(?P<m>(?i:\s+(?:back|up|now|please|for me|real quick|right now|on (?:the |my |a )?(?:phone|cell|speaker|speaker ?phone|face ?time|video)|on face ?time audio|audio))*)$", text)
             or re.match(rf"^(?i:(?:(?:can|could|will) you |please )*(?:give|make)(?: a)?(?P<v> face ?time| video)?)\s+(?:(?i:call to )(?P<w2>{PEOPLE})|(?P<w>{PEOPLE})\s+(?i:a (?:call|ring|buzz|shout|face ?time)(?P<m>(?: (?:back|now|please))*)))$", text)
             or re.match(rf"^(?i:(?:start|make|place|begin) an? (?:(?P<v>face ?time|video)(?: call)?|(?:phone )?call) (?:with|to))\s+(?P<w>{PEOPLE})(?P<m>)$", text))
    if not match:
        return None
    found = match.groupdict()
    who = (found.get("w") or found.get("w2") or "").strip()
    if not who or NOT_PEOPLE.match(who):
        return None
    on_video = re.search(r"face ?time|video", f"{found.get('v') or ''} {found.get('m') or ''} {'facetime' if re.search('a face ?time', text, re.I) else ''}", re.I)
    return "call", (re.sub(r"^my ", "", who, flags=re.I), "audio" if on_video and re.search(r"\baudio\b", text, re.I) else "video" if on_video else "phone")


SAYS = r"(?i:i'm|i am|i'll|i will|i've|i|we're|we'll|we|it's|it'll|he's|she's|they're|you|happy|merry|good|congrat\w*|thanks|thank you|hi|hey|hello|sorry|yes|yeah|no|the|my|dinner|lunch|to (?:call|text|meet|bring|come|wait|pick|grab|get|send|check|look|leave|be|give|hurry|answer|remember))"


def telling(text):
    """"Tell Katie I'm on my way", "let Kyle know I'll be late": a text, ready for you to send."""
    if controls.CLAUDE_APP.search(controls.FRONT["app"]):  # there it could be about an email you're writing with Claude
        return None
    match = re.match(rf"^(?i:(?:(?:can|could|will) you |please |and )*(?:tell\s+(?P<w>(?-i:{PEOPLE}))|let\s+(?P<w2>(?-i:{PEOPLE}))\s+know))\s+(?:(?i:that)\s+)?(?P<m>{SAYS}\b.*)$", text)
    who = match and (match["w"] or match["w2"])
    if not who or NOT_PEOPLE.match(who) or len(match["m"].split()) > 40:
        return None
    words = re.sub(r"^to\s+", "", match["m"].strip(" ,."), flags=re.I)
    words = questions.told_to(who, questions.and_then(words) or "")
    if not words:
        return None  # Claude can write that one
    return "text", (re.sub(r"^my ", "", who, flags=re.I), words[:1].upper() + words[1:])


# ---------------------------------------------------------------- new documents, emails and events

NEW = r"(?:(?:can you |could you |please |let's |i need to |i want to |go ahead and )*(?:open|make|create|start|begin|give me|get me|pull up|bring up|i need|i want|set up|compose|draft|write)(?: me| up)? )?(?:(?:a|an|another|one|my) )?"
FRESH = r"(?:(?:new|blank|empty|fresh|brand new) )+"
IN_APP = r"(?: (?:in|on|with|using) (?:google (?:docs|sheets|slides|drive)|(?P<a>[\w ]+?)))?(?: (?:please|for me|real quick))*"
KINDS = {  # what you'd call it: (the apps to make it in, the best first, and the website if you have none of them)
    r"(?:microsoft )?word (?:doc(?:ument)?|file)": (("Microsoft Word",), "https://word.new"), r"(?:excel|microsoft excel) (?:spreadsheet|sheet|file|workbook|doc(?:ument)?)|excel": (("Microsoft Excel",), "https://excel.new"), r"power ?point(?: (?:presentation|deck|file|slides?|slide deck))?": (("Microsoft PowerPoint",), "https://powerpoint.new"),
    r"google docs?(?: document)?": ((), "https://docs.new"), r"google (?:sheets?|spreadsheet)": ((), "https://sheets.new"), r"google (?:slides?|presentation|slide deck)": ((), "https://slides.new"), r"(?:google )?forms?": ((), "https://forms.new"),
    r"pages (?:doc(?:ument)?|file)": (("Pages",), ""), r"numbers (?:spreadsheet|sheet|file|doc(?:ument)?)": (("Numbers",), ""), r"keynote(?: (?:presentation|deck|file))?": (("Keynote",), ""), r"text ?edit (?:doc(?:ument)?|file)|text (?:file|document)": (("TextEdit",), ""), r"sticky(?: note)?|stickies(?: note)?": (("Stickies",), ""),
    r"doc(?:ument)?": (("Microsoft Word",), "https://docs.new"), r"(?:spread ?sheet|workbook)": (("Microsoft Excel",), "https://sheets.new"), r"(?:presentation|slide ?show|slide ?deck)": (("Microsoft PowerPoint",), "https://slides.new"), r"(?:free ?form |white)board": (("Freeform",), ""),
}
EMAIL = "https://mail.google.com/mail/?view=cm&fs=1&tf=1"
EVENT = "https://calendar.google.com/calendar/render?action=TEMPLATE"


def have(name):
    """True if that app is on this Mac."""
    import commands

    return bool(name) and name in commands.installed_apps().values()


def new_things(text, apps):
    """A new document, spreadsheet, email or calendar event, ready for you to fill in."""
    in_claude = controls.CLAUDE_APP.search(controls.FRONT["app"])
    import plainly

    text = re.sub(r"(?i)^((?:can you |could you |please )*)(?:send|write|shoot|drop) (?P<w>[A-Z][\w'-]+(?: [A-Z][\w'-]+)?|(?:my )?(?:mom|dad|boss|wife|girlfriend|brother|sister)) an e-?mail(?=\W*$)", r"\1email \g<w>", text) if re.search(r"(?:^|\s)(?:[A-Z][\w'-]+|mom|dad|boss|wife|girlfriend|brother|sister) an e-?mail\W*$", text) else text
    to_them = re.match(r"(?i)(?P<v>.*?\be-?mail(?: (?:to|for))?) (?P<w>\S.*)$", text)
    if to_them and len(text.split()) <= 14:  # "email Katie, please and thank you"
        them = re.sub(r"(?i)(?:[ ,]+(?:actually|i guess|i think|okay|ok|yeah|then|instead|now|(?:please )?and thank you))+$", "", to_them["w"])
        text = f"{to_them['v']} {plainly.without_end('call ' + them)[5:]}"
    match = re.fullmatch(rf"(?i:(?:can you |could you |please |let me |let's |i (?:want|need) to )*(?P<v>(?:start|open|create|make|begin|pull up|write|send|compose|draft|shoot)(?: up)? (?:a |an )?(?:new |blank )?e-?mail (?:to|for)|(?:a )?new e-?mail (?:to|for)|e-?mail)) (?P<w>{controls.PEOPLE})(?i:[\s,]+(?:please|real (?:quick|fast)|for me|now|right now|man|bro|dude|thanks?(?: you)?(?: man| bro| so much)?|if you can|when you (?:get|have) a (?:chance|sec|second|minute)))*", text)
    if match and (not in_claude or " " in match["v"]):
        return "email to", match["w"]
    if full(rf"{NEW}{FRESH}e-?mail(?: (?:message|draft))?(?: (?:in|on) (?:gmail|my (?:email|mail)))?(?: please)?|(?:compose|start|open)(?: up)? (?:a |an |my )?(?:new )?e-?mail(?: draft)?(?: please)?|new e-?mail", text) and (not in_claude or re.match(r"(?:open|new)\b", text, re.I)):
        return "url", EMAIL
    match = full(rf"{NEW}(?:{FRESH})?(?P<k>google (?:docs?|sheets?|slides?|spreadsheet|presentation)|doc(?:ument)?|spread ?sheet|presentation|slide deck) (?:called|named|titled|for) (?P<n>[^,]{{2,80}}?)(?: (?:for me|please))*", text)
    if match and not in_claude and not (match["k"].lower() in ("doc", "document") and have("Microsoft Word")) and (re.match("google", match["k"], re.I) or not re.search(r" for ", text, re.I)):  # a Google one can start with its name
        kind = "spreadsheets" if re.search("sheet", match["k"], re.I) else "presentation" if re.search("slide|presentation", match["k"], re.I) else "document"
        return "url", f"https://docs.google.com/{kind}/create?" + urlencode({"title": match["n"][:1].upper() + match["n"][1:]})
    for kinds, (names, page) in KINDS.items():
        match = full(rf"{NEW}{FRESH}(?P<k>{kinds}){IN_APP}", text) or full(rf"(?:open|start|create|make)(?: me| up)? (?:a|an) (?P<k>{kinds}){IN_APP}", text)
        if not match:
            continue
        if in_claude and not re.search(r"\b(?:google|word|excel|power ?point|pages|numbers|keynote|open)\b", text, re.I):
            return None  # "make a new document" in Claude's chat is for Claude
        chosen = match["a"] and apps(match["a"])
        if match["a"] and not chosen:
            return None
        if re.search(r"\bin google (?:docs|sheets|slides|drive)\b", text, re.I):
            return ("url", page) if page else None
        name = chosen if have(chosen) else next((name for name in names if have(name)), None)
        return ("new file", name) if name else ("url", page) if page else None
    return None


ON_THE_CALENDAR_TOO = re.compile(r"(?:(?:and|then|also|,)[\s,]*)*(?:(?:put|add|stick|throw) (?:it|that|this)(?: reminder)? (?:on|to|in) (?:my |the )?(?:google )?calendar|make (?:it|that) (?:a |an )?calendar (?:event|invite))(?: (?:too|also|as well|please|for me))*", re.I)


def on_the_calendar_too(what, when):
    """"Remind me tomorrow at 9 to email Katie and put it on my calendar": the same thing at the same time, on Google Calendar's form. You press Save."""
    return events(f"put {what} on my calendar on {when:%B} {when.day} at {when:%I:%M %p}".replace(" 0", " "))


HOURS_TO = rf"(?:from )?(?P<x>\d{{1,2}}(?::\d\d)?|{'|'.join(controls.HOURS)})(?P<xp> ?[ap]\.?m\.?)? (?:to|until|till|-) (?P<y>\d{{1,2}}(?::\d\d)?|{'|'.join(controls.HOURS)}|noon)(?P<yp> ?[ap]\.?m\.?)?"


MEETS = r"meetings?|calls?|lunch|dinner|breakfast|brunch|coffee|drinks|check[\s-]?in|catch[\s-]?up|interview|appointment|session|sync|one on one|1 on 1|review|study (?:session|time|block)|tee time|round of golf"


def events(text, now=None):
    """"Put lunch with Katie on my calendar tomorrow at noon": Google Calendar's own form, filled in. You press Save."""
    if full(rf"{NEW}(?:{FRESH})(?:calendar )?(?:event|appointment|meeting)(?: (?:on|in) (?:my |the )?(?:google )?calendar)?(?: please)?|(?:add|put)(?: something| an? (?:event|appointment))? (?:to|on) my calendar", text) and not controls.CLAUDE_APP.search(controls.FRONT["app"]):
        return "url", EVENT
    match = full(r"(?:(?:can you |could you |please )*(?:add|put|schedule|set up|create|make|book)) (?P<t>\S.*?) (?:to|on|onto|in|into) (?:my |the )?(?:google )?calendar(?P<r>(?:[\s,]+\S.*)?)", text) or full(
        r"(?:(?:can you |could you |please )*(?:add|put|schedule|create|make)) (?:a |an )?(?:new )?(?:calendar )?(?:event|appointment)(?: (?:for|called|named|to))?(?P<r>) (?P<t>\S.*)", text) or not controls.CLAUDE_APP.search(controls.FRONT["app"]) and full(
        rf"(?:(?:can you |could you |please )*(?:add|put|schedule|set up|create|book|plan|arrange))(?P<r>) (?P<t>(?:a |an |the |my )?(?:(?:quick|short|team|weekly|zoom|phone|video|lunch|coffee|client|review|check[\s-]?in|follow[\s-]?up|{controls.LENGTH}(?:[\s-]long)?|[a-z][\w']+(?= (?:[a-z][\w']+ )?appointment\b)) )*(?:{MEETS})\b.*)", text)  # "schedule a call with Keith tomorrow at 3"
    booking = match and re.match(r"(?:can you |could you |please )*(?:book|plan|arrange)\b", text, re.I)
    if booking and match["t"] and not re.search(r"\bcalendar\b", text, re.I) and not re.match(rf"(?:a |an |the |my )?(?:(?:quick|short|zoom|phone|video|client|review|{controls.LENGTH}(?:[\s-]long)?) )*(?:meetings?|calls?|interview|appointment|session|sync|check[\s-]?in|catch[\s-]?up|study \w+|one on one|1 on 1)\b", match["t"], re.I) and not (re.search(r"\bwith (?:my |[A-Z])", text) and not re.search(r"\bat (?:the )?[A-Z]", text)):
        return None  # "book dinner at Husk" and "book a tee time" are for the restaurant and the course
    if not match or full(THEM, match["t"]) or re.search(r"\b(?:every|each|weekly|daily|invite|with everyone|find (?:a )?time|free|available|zoom link)\b", text, re.I):
        return None
    now = now or datetime.now().replace(microsecond=0)
    said = controls.clock_right(" ".join(part.strip(" ,") for part in (match["t"], match["r"]) if part.strip(" ,")))
    length = re.search(rf"\s+for (?P<n>{controls.LENGTH})\b", said, re.I)
    minutes = 60
    long = re.match(rf"(?:a |an |the )?(?P<n>{controls.LENGTH})(?:[\s-]long)? (?=(?:\w+ )?(?:{MEETS})\b)", said, re.I)
    if long:  # "a 30 minute call with Keith"
        minutes, said = round((controls.seconds(long["n"]) or 3600) / 60), said[long.end():]
    if length:
        minutes, said = round((controls.seconds(length["n"]) or 3600) / 60), said[: length.start()] + said[length.end():]
    span = re.search(rf"\s+{HOURS_TO}(?=$|[\s,])", said, re.I)
    if span:  # "from 2 to 3:30"
        start, end = span["x"], span["y"]
        half = (span["xp"] or span["yp"] or "").strip()
        first = controls.moment({"h": start.split(":")[0], **({"m": start.split(":")[1]} if ":" in start else {}), **({"ap": half} if half else {})}, now)
        last = controls.moment({"named": "noon"} if end.lower() == "noon" else {"h": end.split(":")[0], **({"m": end.split(":")[1]} if ":" in end else {}), **({"ap": (span["yp"] or half).strip()} if half else {})}, now)
        if first and last:
            minutes = round(((last - first).total_seconds() / 60) % 720) or 60
        said = f"{said[: span.start()]} at {start}{' ' + half if half else ''}{said[span.end():]}"
    lunch = re.search(r"\b(?:at|from|around|by) (?:\d|noon|midnight|\w+ (?:thirty|fifteen|o'?clock))", said, re.I) and re.search(r"\blunch\b(?! ?time)", said, re.I)
    times, what = controls.when_and_what(re.sub(r"\blunch\b", "lunchh", said, flags=re.I) if lunch else said)  # "lunch at 12:30": lunch is what, not when
    what = re.sub(r"\blunchh\b", "lunch", what) if lunch else what or ("lunch" if (times or {}).get("named", "").lower().startswith("lunch") else what)
    when = controls.moment(times, now) if times else None
    what = re.sub(r"^(?:a|an|the|my|to|for)\s+|\s+(?:on|at|for|from|to)$", "", what.strip(" ,."), flags=re.I)
    if not when and what and controls.FRONT["app"] and len(what.split()) <= 8 and re.search(rf"\b(?:{MEETS})\b.*\bwith (?:[A-Z]|my |the )", what) and not re.match(r"(?:add|put)\b", text, re.I):  # "schedule a meeting with Keith": you pick when
        return "url", f"{EVENT}&{urlencode({'text': what[:1].upper() + what[1:]})}"
    if not when or not what or len(what.split()) > 12:
        return None
    all_day = not {"h", "named", "len", "p1", "p2"} & times.keys() and not re.search(r"\b(?:tonight|morning|afternoon|evening)\b", said, re.I)
    if all_day and " " not in what and not re.search(r"\bcalendar\b", text, re.I):
        return None  # "book a call for Thursday": who with, and when?
    dates = f"{when:%Y%m%d}/{when + timedelta(days=1):%Y%m%d}" if all_day else f"{when:%Y%m%dT%H%M%S}/{when + timedelta(minutes=minutes):%Y%m%dT%H%M%S}"
    return "event", (what[:1].upper() + what[1:], f"{EVENT}&{urlencode({'text': what[:1].upper() + what[1:], 'dates': dates}, safe='/')}", when.timestamp(), all_day)


# ---------------------------------------------------------------- what you were working on

WORK = {  # what you'd call it, and how the names of those files end
    r"spread ?sheet|excel(?: (?:file|sheet))?|sheet|workbook|csv": (".xlsx", ".xls", ".csv", ".numbers"), r"presentation|power ?point|slide ?(?:deck|show)?s?|deck|keynote": (".pptx", ".ppt", ".key"), r"pdf": (".pdf",),
    r"(?:word )?doc(?:ument)?|paper|essay|report|memo|letter|resume": (".docx", ".doc", ".pages", ".rtf", ".pdf", ".txt", ".md"), r"picture|photo|image": (".png", ".jpg", ".jpeg", ".heic"), r"video|movie|clip|(?:screen )?recording": (".mov", ".mp4", ".m4v", ".m4a"), r"code|script|program": (".py", ".js", ".html", ".css", ".ipynb"),
    r"file|thing|stuff|project|work": (".xlsx", ".xls", ".csv", ".numbers", ".pptx", ".ppt", ".key", ".pdf", ".docx", ".doc", ".pages", ".rtf", ".txt", ".md", ".html", ".py", ".ipynb"),
}
WORKED_ON = r"(?:(?:was|were|had been|'ve been|have been|am|'m) (?:just )?(?:working on|editing|writing|doing|in|making)|(?:just )?(?:worked on|edited|opened|used|had open|was in|wrote|made))"
SINCE = r"(?P<d>yesterday|last night|this morning|earlier(?: today)?|today|just now|before|last|a (?:minute|second|bit|while|few minutes) ago|the other day|last week|on (?:monday|tuesday|wednesday|thursday|friday|saturday|sunday))"


def worked_on(text):
    """("recent", (kind, day)): "open the spreadsheet I was working on yesterday"."""
    kinds = "|".join(WORK)
    match = full(rf"(?:(?:can|could) you |please )*(?:open|pull up|bring up|show me|find|get|go|take me)(?: back)?(?: up)?(?: to)? (?:(?:the|that|my) )?(?:(?:last|latest|most recent) )?(?P<k>{kinds}) (?:that |which )?i(?: |(?='))?{WORKED_ON}(?: (?:last|on|in))?(?: {SINCE})?(?: again| please)*", text) or full(
        rf"(?:(?:can|could) you |please )*(?:open|pull up|bring up|show me|go|take me|get)(?: me)?(?: back)?(?: up)?(?: to)? (?P<k>)(?:whatever|what) (?:i|we)(?: |(?='))?(?:(?:was|were|had been|'ve been|have been) (?:just )?(?:working on|editing|writing)|(?:just )?worked on)(?: {SINCE})?(?: again| please)*", text) or full(
        rf"(?:(?:can|could) you |please )*(?:open|pull up|bring up|show me|find|get)(?: me)?(?: back)?(?: up)? (?:the |that |my )(?P<k>(?!thing|stuff|work|code|picture|photo|image)(?:{kinds}))(?: i (?:had|did|made))? (?:from|of) {SINCE}", text) or full(
        rf"(?:open|pull up|bring up|show me|go back to|get)(?: me)? (?:the |my )(?:last|latest|most recent|previous) (?P<k>file|document|doc|project|thing)(?: (?:i|that i|we) (?!.*\b(?:download|save|took|take|screenshot|bought|sent|said|told|asked)).{{3,30}})?(?P<d>)(?: again| please)*", text)
    if not match:
        return None
    kind = (match["k"] or "file").lower()
    if kind == "thing" and not re.search(r"\b(?:work|edit|writ|open|sav|made|creat)", text, re.I):  # "go back to the last thing" is wherever you just were
        return "tab", ("back", [], None)
    return "recent", (kind, (match["d"] or "").lower())


PAPERS = r"(?:resume|r\u00e9sum\u00e9|cv|cover letter|transcript|budget|syllabus|essay|thesis|research paper|paper|report|memo|proposal|business plan|pitch deck|deck|spreadsheet|lease|contract|invoice|tax return|taxes|w-?2|1099|receipt|itinerary|boarding pass|homework|assignment|study guide|flash ?cards|outline|draft|letter|homework|worksheet|lab report|(?:trading )?(?:journal|playbook|log)|trading plan|checklist|tracker)"


def by_name(text):
    """"Open my resume" and "pull up my Series 65 notes": files and notes you'd call by what they are."""
    if re.search(r"\band (?:my|the) \w", text, re.I):
        return None  # "my resume and my cover letter" is two things
    if full(r"(?:(?:can|could) you |please )*(?:open|pull up|bring up|show me|go to|see)(?: up)? (?:my |the )?(?:recents|(?:recent|latest|last few) (?:files|documents|docs|things)|recently (?:used|opened) files)(?: folder)?", text):
        return "steps", [("app", "Finder"), ("menu", ("go", "recents"))]
    then = SINCE.replace("(?P<d>", "(?:")
    if full(rf"(?:(?:can|could) you |please )*(?:open|pull up|bring up|show me|let me see|see|look at)(?: up)? (?:my |the |all my )?(?:pictures?|photos?|pics?|selfies?) (?:(?:that )?i (?:took|got)(?: (?:from |of )?{then})?|(?:from|of) {then})", text):
        return "app", "Photos"
    if full(r"(?:(?:can|could) you |please |hey )*(?:(?:do|have) i (?:have|got|gotten)|are there|is there|did i get|check(?: if i have| for)?|got|see if i have)? ?(?:any |new |unread )+(?:new |unread )?(?:texts?|text messages?|i ?messages?|messages?)(?: (?:from .{2,25}|yet|today|waiting))?|did (?:my )?[\w']+ (?:text|message) (?:me )?(?:back|me|yet)(?: (?:back|yet))*", text):
        return "app", "Messages"
    match = full(rf"(?:(?:can|could) you |please )*(?:open|pull up|bring up|find|show me|get|go to)(?: me)?(?: up)? my (?!(?:(?:most )?recent|last|latest|newest)\b)(?P<q>(?:(?!(?:google|gmail|word|excel|files?|documents?|docs?|pdfs?|folders?|apps?|named|called|titled)\b)[\w&'.\-]+ ){{0,4}}{PAPERS})(?: (?:file|document|doc|pdf))?(?: (?:for me|please|again))*", text)
    if match:
        return "file", (match["q"], "open")
    match = full(r"(?:(?:can|could) you |please )*(?:open|pull up|bring up|find|show me|get|go to|look for|where(?:'s| is| are))(?: me)?(?: up)? (?!(?:rid|out) of\b)(?:my |the )?(?:(?P<q>[\w&'.\- ]{2,50}?) notes?|notes? (?:on|about|for|from|called|named|titled|that says|with) (?P<q2>[\w&'.\- ]{2,60}?))(?: (?:in|from) (?:my |the )?notes(?: app)?)?(?: (?:for me|please|again))*", text)
    if full(r"(?:open|pull up|show me|go to|bring up)(?: up)? (?:my |the )?(?:last|latest|most recent|newest) note(?: (?:i (?:made|wrote|took)|again|please))*", text):
        return "find note", ""
    lost = full(rf"where(?:'s| is| are| did i put) my (?P<q>(?:[\w&'.\-]+ ){{0,4}}{PAPERS})", text)
    if lost:
        return "file", (lost["q"], "show")
    inside = full(r"(?:(?:can|could) you |please )*(?:find|look for|search for|look up|where(?:'s| is))(?: me)? (?:the |my )?(?P<q>[\w&'.\- ]{2,50}?) in (?:my |the )?notes(?: app)?(?: (?:for me|please))*", text)
    inside = inside or full(r"(?:(?:can|could) you |please )*(?:search|look|check|go)(?: in| through| inside)? (?:my |the )?notes(?: app)? for (?:the |my |anything (?:about|on) )?(?P<q>[\w&'.\- ]{2,50}?)(?: (?:for me|please))*", text)
    if inside and not controls.CLAUDE_APP.search(controls.FRONT["app"]):
        return "find note", inside["q"]
    name = match and (match["q"] or match["q2"])
    if name and name.lower() != "up" and not re.match(r"(?:an?|new|some|any) ", name, re.I) and not controls.CLAUDE_APP.search(controls.FRONT["app"]) and not full(r"(?:(?:my|the|a|an|new|blank|sticky|apple|voice|release|last|latest|recent|all|cliff ?s?|spark|bank|treasury|t|patch|show|program|love|thank you|sick|doctor'?s|those|these|that|this|his|her|their|your|other) ?)+", name):
        return "find note", re.sub(r"^(?:my|the) ", "", name, flags=re.I)
    return None


def looked_at(text):
    """"Go back to the chart I was looking at": pages, not files."""
    match = full(rf"(?:(?:can|could) you |please )*(?:open|pull up|bring up|show me|go|take me|get|switch)(?: me)?(?: back)?(?: up)?(?: to)? (?:the |that |my )(?:last )?(?P<k>chart|tradingview|video|youtube video|article|page|site|website|tab|web ?page) (?:that |which )?i(?: |(?='))?(?:(?:was|were|'ve been|had been) (?:just )?(?:looking at|on|watching|reading|at|using|in)|(?:just )?(?:had (?:open|up)|was on|watched|read|looked at))(?: (?:before|just now|earlier|a (?:minute|second|bit|while) ago|today|this morning))?(?: again| please)*", text)
    if not match:
        return None
    kind = match["k"].lower()
    if kind in ("chart", "tradingview"):
        return "tab", ("find", ["tradingview.com/chart"], "https://www.tradingview.com/chart/")
    if "video" in kind and "youtube.com/watch" not in controls.FRONT["page"]:
        return "tab", ("find", ["youtube.com/watch"], "https://www.youtube.com")
    return "tab", ("previous", [], None)


def endings(kind):
    return next((ends for names, ends in WORK.items() if full(names, kind)), WORK[list(WORK)[-1]])


# ---------------------------------------------------------------- the rest

BROWSERS = {"chrome": "Google Chrome", "google chrome": "Google Chrome", "safari": "Safari", "firefox": "Firefox", "edge": "Microsoft Edge", "microsoft edge": "Microsoft Edge", "arc": "Arc", "brave": "Brave Browser"}


def here(apps):
    """The name of the app you're in: "Safari"."""
    front = controls.FRONT["app"]
    if front.startswith("com.") or "." in front:  # some places only have its address: com.apple.Safari
        return apps(front.rsplit(".", 1)[-1]) or ("Claude" if controls.CLAUDE_APP.search(front) else None)
    return front or None


def beside(text, apps):
    """"Claude on the right and TradingView on the left". A website goes in Safari."""
    import commands

    side = r"(?:on|to|onto) (?:the |my )?(?P<{0}>left|right)(?: (?:hand )?(?:side|half))?(?: of (?:the|my) screen)?"
    match = full(rf"(?:(?:can you |could you |please )*(?:put|show|open|have|set up|place|get|give me|move|snap|pull up)(?: me)?(?: up)? )?{controls.THE}(?P<a>[\w .&'\-]+?) {side.format('s')},? (?:and|with|then) (?:put |then )?{controls.THE}(?P<b>[\w .&'\-]+?) {side.format('t')}", text)
    both = match or full(rf"(?:(?:can you |could you |please )*(?:put|show|open(?: up)?|have|set up|pull up|bring up|give me)(?: me)? )?{controls.THE}(?P<a>[\w .&'\-]+?) (?:and|with|next to|beside) {controls.THE}(?P<b>[\w .&'\-]+?)(?: (?:right )?(?:side by side|next to each other|beside each other|in split screen))", text)
    if not match and both:
        pages = [commands.SITES.get(commands.simple_name(both[one])) for one in "ab"]
        return ("two windows", pages) if all(pages) and not any(have(apps(both[one]) or "") for one in "ab") and pages[0] != pages[1] else None
    if not match or match["s"].lower() == match["t"].lower():
        return None
    first, places = [], {}
    for name, where in ((match["a"], match["s"].lower()), (match["b"], match["t"].lower())):
        app = apps(name)
        if re.fullmatch(r"this|it|that|(?:this|that) window|what i'm (?:on|doing|looking at)", name, re.I):  # the app you're in
            app = here(apps)
        elif not app and re.fullmatch(r"(?:trading ?view )?charts?|(?:web ?|this |that )?(?:page|site|website|article|video|tab|test|quiz)|(?:my )?(?:practice test|(?:\w+ )?dashboard|browser)", name, re.I):
            app = "Safari"
        if not app and commands.simple_name(name) in commands.SITES or app and not have(app) and commands.simple_name(name) in commands.SITES:
            there = commands.would_do(f"go to {name}")
            app, first = "Safari", first + ([there] if there else [])
        if not app:
            return None
        places[where] = app
    if places["left"] == places["right"]:
        pages = [commands.SITES.get(commands.simple_name(name)) for _, name in sorted(((match["s"].lower(), match["a"]), (match["t"].lower(), match["b"])))]
        if places["left"] == "Safari" and all(pages) and pages[0] != pages[1]:  # each in a window of its own
            return "two windows", pages
        return "refuse", f"Both of those are in {places['left']}. Tell me another app to put next to it."
    pair = "side by side", (places["left"], places["right"])
    return ("steps", [*first, pair]) if first else pair


MAIL = r"(?:e-?mails?|gmail|inbox|mail|mailbox)"


def in_your_mail(text):
    """"Search my email for the audit", "find the email from Keith about buffer ETFs": the search in Gmail. In Claude's window it's for Claude, who can read them."""
    if full(r"(?:(?:can you |please )*(?:go to|open|pull up|get on)) (?:my )?(?:gmail|e-?mail) and (?:compose|write|start|draft|create|make|send)(?: me)?(?: a| an)?(?: new| blank)? (?:e-?mail|message|one)(?: please)?", text):
        return "url", EMAIL
    if controls.CLAUDE_APP.search(controls.FRONT["app"]):
        return None
    then = full(r"(?:(?:can you |could you |please )*(?:go to|open|pull up|get on|go (?:in|on)to|check)(?: up)?) (?:my )?(?:gmail|e-?mails?|inbox|mail) (?:and|then|and then) (?:find|look for|search for|show me|pull up|get|open)(?: me)? (?:the |any |all (?:the )?|that )?(?:ones?|e-?mails?|messages?) (?P<q>(?:from|about|regarding|with|that says|saying) .+)", text)
    if then:
        text = f"find the email {then['q']}"  # "open my email and find the one from Fidelity"
    one = "mail.google.com" in controls.FRONT["page"] and full(r"(?:(?:and|now|ok|okay|can you|could you|please)[\s,]+)*(?:(?:find|look for|search for|pull up|show me|open|get|where(?:'s| is)) )?(?:the |any |all the )?ones? (?P<q>(?:from|about|regarding) .+)", text)
    if one:  # "find the one from Fidelity", with your mail in front of you
        who = re.sub(r"^from (?:the |my )?(?=\S+ \S)", "from ", one["q"], flags=re.I)
        text = f"find the email {who}" if not re.match(r"from [a-z][\w'-]* \w", who) else f"search my email for from:({who[5:]})"
    there = "mail.google.com" in controls.FRONT["page"]
    heard_back = full(r"(?:(?:can you |could you |please |go |just )*(?:check|see|look|find out|tell me|let me know)(?: and see| to see)? (?:if|whether) |did |has |have )(?P<w>[\w'.\-]+?(?: (?-i:[A-Z])[\w'\-]+)?)(?: has| have|'s)?(?: ever| already| even)? (?P<v>e-?mail(?:ed)?|wrote|write|written|repl(?:y|ied)|respond(?:ed)?|got(?:ten)? back|get back|sen[dt])(?: (?:me|us|back|to me|to us|an?|any|e-?mails?|message|reply|response|something|anything|yet|again|today|this (?:morning|afternoon|week)))*", text)
    if heard_back and heard_back["w"].lower() not in ("i", "you", "we", "anyone", "anybody", "someone", "somebody", "he", "she", "they", "it", "this", "that") and (there or re.search(r"e-?mail", text, re.I)):
        text = f"did {heard_back['w']} email me"
    from_them = there and full(r"(?:(?:is there|do i have|did i get|have i got(?:ten)?|got) )?(?:anything|something|any word)(?: (?:new|else|recent))?(?: in (?:here|there))? from (?:the |my )?(?P<w>(?!(?:this|that|these|those|it|him|her|them|here|there|today|yesterday|last|earlier)\b)[\w'.\-]+(?: (?-i:[A-Z])[\w'\-]+)?)(?: (?:yet|today|lately|recently|this week))*", text)
    if from_them:
        text = f"did {from_them['w']} email me"
    looking = r"(?:(?:can you |could you |please )*(?:find|look for|search for|pull up|bring up|show me|open|get|where(?:'s| is)|look up)(?: me)?(?: up)?) "
    asked = full(rf"(?:do i have|have i got(?:ten)?|did i get|is there|are there|any)(?: any| an| a)?(?: new| recent)? ?e-?mails? (?:from|by) (?P<w>[\w'.\-]+(?: (?-i:[A-Z])[\w'\-]+)?)(?: (?:about|regarding|on) (?P<a>.+?))?(?: (?:today|yet|lately|recently|this week))*", text) or full(rf"(?:did|has) (?P<w>[\w'.\-]+(?: (?-i:[A-Z])[\w'\-]+)?) (?:e-?mail(?:ed)? me|send me an e-?mail|sent me an e-?mail)(?: (?:back|yet|today))*(?: (?:about|regarding) (?P<a>.+?))?", text) or full(
        rf"{looking}(?:the |that |an? )?e-?mail (?:that )?(?P<w>[\w'.\-]+(?: (?-i:[A-Z])[\w'\-]+)?) (?:sent|wrote)(?: me)?(?: (?:about|regarding|on|with) (?P<a>.+))?", text)
    if asked and asked["w"].lower() not in ("i", "you", "we", "anyone", "someone", "anybody", "he", "she", "they", "it"):
        about = re.sub(r"^(?:the|his|her|their|my|our) ", "", asked["a"] or "", flags=re.I)
        return "url", "https://mail.google.com/mail/u/0/#search/" + quote_plus((f"from:({asked['w']})" if " " in asked["w"] else f"from:{asked['w']}") + (f" {about}" if about else ""))
    match = full(rf"(?:(?:can you |could you |please )*(?:search|look (?:in|through)|check|go through)) (?:my |the )?{MAIL} for (?:the |an? |any(?:thing)? )?(?P<q>.+)", text) or full(rf"{looking}(?P<q>.+?) in (?:my |the )?{MAIL}", text) or full(rf"{looking}(?:the |that )(?P<q>(?!last|latest|new|next|first|right|same)[\w&'\- ]{{2,40}}?) e-?mails?(?: thread)?", text)
    if match and re.fullmatch(r"(?:any(?:thing)? |some(?:thing)? )?new(?: (?:e-?mails?|mail|messages?|ones?|stuff))?|(?:new )?updates", match["q"], re.I):
        return "url", "https://mail.google.com/mail/u/0/#inbox"  # "check my mail for new email"
    if match:
        words = re.sub(r"^(?:the |an? |any )?(?:(?:e-?mails?|mail|messages?|something|anything|stuff|one) (?=from|about))?", "", match["q"], flags=re.I)
    else:
        match = full(rf"{looking}(?:the |that |an? |any |all (?:the |my )?|my )?(?:last |latest |recent |new )?(?:e-?mails?|e-?mail thread) (?P<q>(?:from|about|regarding|with|that says|saying) .+)", text) or full(rf"{looking}(?:the |that )?(?P<q>(?-i:[A-Z])[\w'\-]+)'s (?:last |latest )?e-?mails?(?: about (?P<a>.+))?", text)
        if not match:
            return None
        words = match["q"] + (f" about {match['a']}" if match.groupdict().get("a") else "") if re.match(r"(?:from|about|regarding|with|that|saying)\b", match["q"], re.I) else f"from {match['q']}" + (f" about {match['a']}" if match.groupdict().get("a") else "")
    sender = re.match(r"from (?P<w>[\w'.\-]+(?: (?-i:[A-Z])[\w'\-]+)?)(?P<r>.*)$", words, re.I)
    if sender:
        words = f"from:{sender['w']}{re.sub(r'^ (?:about|regarding|with|saying|that says|on) (?:the |his |her |their )?', ' ', sender['r'])}" if " " not in sender["w"] else f"from:({sender['w']}){re.sub(r'^ (?:about|regarding|with|saying|on) (?:the |his |her |their )?', ' ', sender['r'])}"
    words = re.sub(r"^(?:about|regarding|with|saying|that says) (?:the )?", "", words, flags=re.I)
    return "url", "https://mail.google.com/mail/u/0/#search/" + quote_plus(words.strip())


def small_things(text, apps):
    if full(r"(?:(?:can you |could you |please |let me |i want to |i need to )*(?:start|begin|make|do|take)? ?(?:a |the )?(?:screen recording|recording (?:of )?(?:my|the) screen|recording my screen)|(?:(?:can you |could you |please |let me |i want to |i need to )*(?:record|video|capture a video of) (?:my|the|this) screen))(?: (?:please|now|for me))*", text):
        return "key", "record screen"  # the Mac's own recorder comes up, and Record is yours to press
    if full(r"(?:stop|end|finish)(?: (?:the|my|this))? (?:screen )?recording(?: (?:my|the) screen)?(?: (?:please|now))*", text) and not controls.TIMING:
        return "key", "stop recording"
    if full(r"paste (?:(?:it|this|that) )?(?:without (?:the )?(?:formatting|format|style|styles)|(?:as )?plain(?: text)?|as text(?: only)?|and match (?:the )?(?:style|formatting)|(?:the )?text only|unformatted)(?: (?:here|please))*", text):
        return "key", "paste plain"
    if full(r"(?:(?:can you |could you |please )*(?:highlight (?:it|this|that) and )?copy) (?:it|this|that|the (?:text|selection|highlighted (?:text|part|words)|word|phrase|name)),? (?:and|then|and then) (?:then )?(?:google|search(?: up)?(?: for)?|look(?: up)?(?: for)?|search (?:google|the web|online)(?: for)?) (?:it|that|this)(?: up)?(?: (?:on|in) (?:google|safari|the web)| online)?(?: (?:for me|please))*", text):
        return "steps", [("key", "copy"), ("copied", "search")]
    several = full(r"(?:(?:can you |could you |please )*(?:open|pull up|give me|make|start)(?: up)?) (?:(?:two|three|2|3|a couple(?: of)?|a few|some|new|more) )+tabs?,? (?:one (?:for|with|of|on|to) )(?P<a>.+?),? (?:and )?(?:one|another(?: one)?|the other(?: one)?|the second(?: one)?) (?:for|with|of|on|to) (?P<b>.+?)(?:,? (?:and )?(?:one|another(?: one)?|the other(?: one)?|the (?:third|last)(?: one)?) (?:for|with|of|on|to) (?P<c>.+))?", text)
    if several:  # "open two tabs, one for ESPN and one for Golf Digest"
        import commands

        pages = [commands.would_do(f"go to {one}") or commands.would_do(f"pull up {one}") for one in (several["a"], several["b"], several["c"]) if one]
        if all(page and page[0] == "url" for page in pages):
            return "urls", [page[1] for page in pages]
        return None
    mail = wording.mailed(text) or in_your_mail(text) or wording.in_the_mail(text)
    if mail:
        return mail
    if full(r"(?:open|go to|visit|load|follow|pull up|take me to)(?: up)? (?:the |that |this |my )?(?:copied (?:link|url|address|page)|(?:link|url|address|page|site|website) (?:that )?(?:i|we)(?: just|'ve| have)? copied|(?:link|url|address) (?:on|in|from) (?:my |the )?clipboard|what i(?: just)? copied|clipboard)", text):
        return "copied", "open"
    if full(r"(?:(?:search|look)(?: up)?(?: (?:for|up))?|google|look up)(?: for)? (?:what i(?: just|'ve| have)? copied|(?:the |my )?clipboard|the (?:copied )?(?:text|words?)(?: i(?: just)? copied)?|what's (?:on|in) (?:my |the )?clipboard)", text):
        return "copied", "search"
    if controls.FRONT["page"].startswith("http") and full(r"(?:e-?mail|send|mail) (?:this|the)(?: (?:page|article|link|site|website|video|story))?(?: link)? (?:to (?:me|myself|someone|somebody|my ?self|a friend)|by e-?mail|in an e-?mail)|(?:e-?mail|send) (?:me|myself) (?:this|the) (?:page|article|link|site|website|video|story)|(?:e-?mail|send) (?:this|the) (?:page|article|link|video|story) (?:to|with) (?-i:[A-Z])\w+ (?:by|in an|via) e-?mail", text):
        return "email page", None
    if controls.FRONT["page"].startswith("http") and not controls.CLAUDE_APP.search(controls.FRONT["app"]):
        a_page = r"(?i:this|it|that|(?:this|the|that) (?:page|link|article|video|site|website|story|post|clip|short|song|recipe|chart|listing|url|thing|one|tab)|a link to this|the link(?: to this)?)"
        for by_text in (
            re.fullmatch(rf"(?i:send|share|shoot|forward|text|message|send over) {a_page}(?i: over)? (?i:to|with|over to) (?P<w>{controls.PEOPLE})(?i: (?:in|on|by|as|via) (?:a )?(?:text|messages|message|imessage))?", text),
            re.fullmatch(rf"(?i:send|shoot|text|message|forward) (?P<w>{controls.PEOPLE}) (?!(?i:it|that|this)$){a_page}", text),
        ):
            if by_text and not (controls.SHOWING and re.search(r"\b(?:it|that)\b", text, re.I)) and not re.match(r"(?:Claude|Shannon|Google|YouTube|Notes|Drive|Discord|Slack|Outlook|Gmail|Safari|Notion|Obsidian)\b", by_text["w"], re.I):
                return "text", (re.sub(r"^my ", "", by_text["w"]), "<this page>")
        by_mail = re.fullmatch(rf"(?i:e-?mail|mail) {a_page}(?i: over)? (?i:to|over to) (?P<w>{controls.PEOPLE})", text) or re.fullmatch(rf"(?i:e-?mail|mail) (?P<w>{controls.PEOPLE}) (?!(?i:it|that|this)$){a_page}", text)
        if by_mail:
            return "email page", re.sub(r"^my ", "", by_mail["w"])
        if full(r"(?:can you |please )?(?:share|air ?drop) (?:this|it|that|(?:this|the|that) (?:page|link|article|video|site|website|story|post|clip|chart|recipe))", text):
            return "browser", "copy link"
    match = full(r"(?:(?:open|pull up|go to|check|show me|get|bring up|launch|switch to|look at|read)(?: up| on)? )?(?:my |the )?(?:(?:work|office|job|company|business) (?:e-?mails?|inbox|mail|calendar)|outlook (?:e-?mails?|inbox|mail|calendar))", text)
    if match and re.search(r"^(?:open|pull|go|check|show|get|bring|launch|switch|look|read)\b", text, re.I):
        return "app", "Microsoft Outlook"
    if full(r"(?:(?:open|start|run|use|pull up|show me|i need|give me|get me)(?: up)? )?(?:a |the |my )?stop ?watch", text):
        return "app", "Clock"
    if controls.FRONT["app"] == "com.apple.Safari" and full(r"(?:(?:turn|switch) (?:on|off) |(?:open|use|show|enter|go (?:in)?to|exit|leave|close) )?(?:the |safari'?s? )?reader(?: (?:mode|view))?(?: (?:on|off))?|(?:show|open|read) (?:this|the) (?:page|article) in reader(?: (?:mode|view))?|(?:clean up|declutter|simplify) (?:this|the) (?:page|article)", text):
        return "browser", "reader"
    match = full(r"(?:type|put|enter|write)(?: in)? (?P<q>.{1,80}?) (?:in|into|on|in to) (?:the |that |this )?(?P<b>search (?:bar|box|field)|address bar|text (?:box|field)|box|message box|comment box)", text)
    if match and controls.FRONT["page"].startswith("http") and not match["b"].lower().startswith("address"):
        return "steps", [("press", (re.sub(r" (?:bar|box|field)$", "", match["b"], flags=re.I), "field")), ("type", match["q"])]
    if not controls.CLAUDE_APP.search(controls.FRONT["app"]) and full(r"(?:let's )?(?:start|begin|kick off) (?:my|the) (?:day|morning|workday|trading day|session)|get (?:me|us|everything) (?:ready|set up|going)(?: (?:for|to) (?:the open|the market|work|school|trade|trading|class|the day|study(?:ing)?|the market open))?|(?:open|pull|bring|set)(?: up)? (?:up )?(?:my |all my )?(?:trading|work|school|study|morning|market) (?:stuff|setup|set up|workspace|things|apps|tabs|pages|screens?)|(?:my )?(?:(?:morning|trading|work|study|evening|bedtime) (?:routine|mode)|night routine)|(?:trading|work|study|focus) time", text):
        return "teach me", re.sub(r"^(?:let's )", "", text.lower())
    if controls.TIMING and full(r"(?:what(?:'s| is|s| are)|(?:do|did) (?:i|you|we) have anything|is there anything|(?:show|tell|remind) me what(?:'s| is)?|what (?:did i|do i|do you|have i|have you)(?: (?:ask|tell|have|got))*)(?: (?:you|i|to do|going to do|planning to do|set|got|me))* ?(?:coming up|scheduled|planned|set up|waiting|(?:for |to do )?later|next|lined up)(?: (?:for (?:me|later|today)|today|later))*", text):
        return "timers", "left"
    both = beside(text, apps)
    if both:
        return both
    if full(r"(?:what|which) (?:wi-?fi|network|wi-?fi network|internet)(?: network)? (?:am i|is this|are we|is my (?:mac|computer|laptop))(?: (?:on|connected to|using|connected))*|what(?:'s| is) (?:the|my|this) (?:wi-?fi|network)(?:'s)?(?: network)? (?:name|called)", text):
        return "settings", "com.apple.wifi-settings-extension"
    match = full(r"(?:(?:can you |could you |please )*(?:log|sign)(?: me)?(?: back)? ?(?:in ?to|in to|on ?to|in at|in on)|login to) (?:my |the )?(?P<s>[\w .&'\-]{2,40}?)(?: (?:account|website|site|for me|please))*", text)
    if match:  # the page is as far as it goes. Your password is yours to type
        import commands

        there = commands.would_do(f"go to {match['s']}")
        if there and there[0] in ("url", "tab") and "google.com/search" not in str(there):
            return there
    match = full(rf"(?:open|show|pull up|load|put|view|launch)(?: me)? (?:{controls.IT}|{controls.THE}{controls.PAGE}|{controls.THE}(?:link|url|same (?:page|thing))|what i'm (?:on|looking at))(?: up)? (?:in|on|with|using|into) (?P<b>{'|'.join(BROWSERS)})(?: (?:instead|please|browser))*|(?:switch|move|send) {controls.THE}(?:{controls.PAGE}|it|this) (?:over )?to (?P<b2>{'|'.join(BROWSERS)})", text)
    if match and controls.FRONT["page"]:
        name = apps((match["b"] or match["b2"]).lower())
        return ("open in", name) if name else None
    if full(rf"(?:(?:can you |could you |please )*(?:open|show|pull up|bring up|check|let me see|see|look at|go to|take me to)(?: me)?(?: up)? )(?:my |the )?(?:calendar|schedule|agenda)(?: (?:for |on |from )?(?:the )?(?:{right_now.WHEN}|(?:(?:rest of )?(?:the |this |next ))?(?:day|week|month|weekend|year)|{'|'.join(controls.MONTHS)}))+", text):
        return ("app", "Calendar") if apps("calendar") else None
    if full(r"(?:start|turn on|run|show|open|activate)(?: up)? (?:the |my )?screen ?saver", text):
        return "system", "screen saver"
    if full(r"(?:open|turn on|start|launch|pull up|use)(?: up)? (?:my |the )?(?:camera|web ?cam)(?: app)?|(?:take|snap) (?:a |my )?(?:selfie|photo of me|picture of me|(?:photo|picture) with (?:my|the) (?:camera|web ?cam))", text):
        return ("app", "Photo Booth") if apps("photo booth") else None
    if full(r"(?:open|show|pull up|find|see|let me see|go to|check|where are)(?: me)?(?: up)? (?:all )?(?:my |the )?(?:recent |latest |new )?downloads(?: folder)?(?: (?:from|for) .{2,20})?", text):
        return "folder", "Downloads"
    if full(r"(?:is|am i (?:in|on|using)|do i have|check if)(?: my)?(?: mac| computer| laptop)?(?: (?:in|on))? (?:the )?(?:low[- ]power|battery[- ]saver|power[- ]saving)(?: mode)?(?: (?:on|enabled|turned on|right now|still on))*", text):
        return "answer", ("low power", "")
    if full(r"(?:how (?:hot|warm) is|what(?:'s| is) the temperature of|is) (?:my |this |the )?(?:mac|computer|laptop|macbook|cpu|processor)(?: (?:running|getting))?(?: (?:hot|warm|too hot|overheating|overheated|right now))*", text) and re.search(r"hot|warm|heat|temperature", text, re.I):
        return "answer", ("heat", "")
    if (re.search(r"\b(?:mac|macos|os|computer|laptop|macbook|software|system)\b", text, re.I) or re.match(r"(?:check for|install)(?: any| the| my)?(?: new| pending)? updates?$", text.strip(" .?!"), re.I) and not controls.CLAUDE_APP.search(controls.FRONT["app"])) and full(r"(?:check for|are there|is there|do i have|show me|install|open|any|look for)(?: any| a| my| the)?(?: new| mac| software| system| macos| os| pending)* updates?(?: (?:for|on) (?:my|this|the) (?:mac|computer|laptop))?(?: (?:available|to install))?|(?:update|upgrade) (?:my |this |the )?(?:mac|computer|laptop|macbook|macos|software|system|operating system)|is my (?:mac|computer|laptop|software) up to date|software updates?", text):
        return "settings", "com.apple.Software-Update-Settings.extension"
    if full(r"(?:show|unhide|reveal|hide|toggle|let me see)(?: me)?(?: the| my| all| all the)? hidden files(?: (?:in|on) (?:finder|this folder|my mac))?", text) and apps("finder"):
        return "steps", [("app", "Finder"), ("key", "hidden files")]
    window = full(r"(?:open|make|start|give me|create|pull up)(?: me)?(?: up)? (?:a |another )(?:new |second )?(?P<a>(?!private|browser|incognito|chat|tab|safari|chrome)[\w ]{3,20}?) window", text)
    name = window and window["a"].lower() not in ("new", "second", "other", "different", "separate", "blank") and apps(window["a"])
    if name and name not in BROWSERS.values() and name not in ("Claude", "Terminal"):
        return "steps", [("app", name), ("key", "new")]
    if full(r"(?:(?:turn|switch) (?:on|off) (?:the |my )?(?:low power|battery saver|power saving)(?: mode)?|(?:turn|switch) (?:the |my )?(?:low power|battery saver|power saving)(?: mode)? (?:on|off)|(?:low power|battery saver) mode(?: (?:on|off))?)", text):
        return "settings", "com.apple.Battery-Settings.extension"
    if full(r"(?:(?:turn|switch) (?:on|off) (?:the |my )?(?:night shift|true tone)|(?:turn|switch) (?:the |my )?(?:night shift|true tone) (?:on|off)|night shift(?: (?:on|off))?|make (?:my |the )?(?:screen|display) (?:warmer|less blue|more orange))", text):
        return "settings", "com.apple.Displays-Settings.extension"
    if full(rf"(?:(?:turn|switch) (?:on|off) (?:my |the )?(?:do not disturb|focus)(?: mode)?|do not disturb|don't let anyone (?:bother|disturb) me|silence (?:my |all )?notifications|(?:turn off|mute|stop|hide|pause) (?:my |all |all my |the )?notifications)(?: (?:for|until|till) .{{2,30}})?", text):
        return "settings", "com.apple.Focus-Settings.extension"
    if full(r"(?:(?:connect|pair|hook up|link|disconnect|unpair)(?: (?:to|from|with))? (?:my |the |a )?(?:new )?(?:air ?pods?(?: (?:pro|max))?|head ?phones?|ear ?(?:buds?|phones?)|beats|(?:bluetooth )?(?:speaker|keyboard|mouse|headset|device)|controller|xbox controller|sound ?bar)|put (?:my )?air ?pods on|use my air ?pods)(?: (?:to|with|from) (?:my |this |the )?(?:mac|computer|laptop))?(?: (?:please|again|now))*", text):
        return "settings", "com.apple.BluetoothSettings"
    if full(r"(?:connect|join|switch|get|log|hop|sign)(?: me)?(?: on)?(?: to| into| onto| in to)? (?:the |my |a )?(?:(?:office|home|guest|other|new|school|work|hotel|coffee shop|different|another) )?(?:wi-?fi|hot ?spot|network)(?: network)?(?: (?:please|here|at \w+))*", text):
        return "settings", "com.apple.wifi-settings-extension"
    return None


def how_long(text, now=None):
    """"How many minutes until 3 o'clock", "what time will it be in 45 minutes"."""
    now = now or datetime.now().replace(microsecond=0)
    match = full(rf"(?:how (?:many (?P<u>minutes|hours)|long|much (?:time|longer))(?: (?:is it|do (?:i|we) have|is there|are there|have i got|left|is left))*(?: left)?|(?:the )?time) (?:until|till|til|'til|to|before) (?P<t>\S.*?)(?: (?:today|tonight|now))?", text)
    if match:
        times, rest = controls.when_and_what("at " + re.sub(r"^at ", "", match["t"], flags=re.I))
        when = None if rest.strip(" ,") or not {"h", "named"} & times.keys() else controls.moment(times, now)
        if when:
            minutes = max(1, round((when - now).total_seconds() / 60))
            if (match["u"] or "").lower() == "minutes" and minutes <= 600:
                return "answer", ("say", f"{minutes} minute{'s' * (minutes != 1)}.")
            return "answer", ("say", f"{right_now.wait(when, now)}.".capitalize())
    match = full(rf"what time (?:will it be|is it(?: going to be| gonna be)?|is|was it) (?:in )?(?P<n>{controls.LENGTH})(?P<w> ago| from now| back)?", text)
    if match and controls.seconds(match["n"]):
        when = now + timedelta(seconds=controls.seconds(match["n"]) * (-1 if re.search(r"ago|back", match["w"] or "", re.I) else 1))
        return "answer", ("say", f"{when.hour % 12 or 12}:{when:%M} {'AM' if when.hour < 12 else 'PM'}.")
    return None


def this_mac(text):
    if controls.CLAUDE_APP.search(controls.FRONT["app"]):
        pass  # "are you there?" is for whoever you're looking at
    elif full(r"(?:(?:hey|yo|hello|hi|shannon)[\s,]+)*(?:are you (?:still )?(?:listening|there|on|working|awake|running|up|alive|with me|here|ready)|(?:can you )?(?:still )?hear me|do you (?:hear|copy)(?: me)?|you there|is shannon (?:on|running|working|listening|there|awake))(?: (?:now|right now|or what|shannon))*", text):
        return "answer", ("say", "I'm here. Hold right Option and tell me what you need.")
    if full(r"(?:is (?:my |the )?(?:sound|volume|audio|it|mac|computer) (?:on|off|muted|on mute|up|down)|am i (?:muted|on mute)|what(?:'s| is) (?:my |the )?volume(?: (?:at|on|level|set to|right now))*|how loud is (?:it|my (?:mac|computer|volume)|the volume)|why is there no sound|why can't i hear anything)", text) and not re.search(r"\bit (?:on|off|up|down)$", text, re.I):
        return "answer", ("volume", "")
    if full(r"is (?:my (?:mac|computer|screen) (?:in|on) )?(?:dark|light) mode(?: on| off)?|am i (?:in|on) (?:dark|light) mode", text):
        return "answer", ("dark", "")
    if full(r"how long (?:has|have) (?:my|this|the) (?:mac|computer|laptop) been (?:on|up|running|awake)|when did (?:i|my (?:mac|computer|laptop)) last (?:restart|reboot|turn on)(?: (?:my|the|this) (?:mac|computer|laptop))?|(?:what(?:'s| is) )?(?:my |the )?(?:computer(?:'s)? |mac(?:'s)? )?uptime", text):
        return "answer", ("uptime", "")
    if full(r"what(?:'s| is) (?:my|this) (?:mac|computer|laptop)(?:'s)? (?:name|called)|what(?:'s| is) the name of (?:my|this) (?:mac|computer|laptop)|(?:what|which) (?:version of )?(?:mac ?os|software|os|operating system)(?: version)? (?:am i|is this|is my (?:mac|computer)|do i have|does (?:this|my mac|my computer) have)(?: (?:on|running|using|mac|computer))*|(?:what|which) (?:mac ?os )?version (?:am i on|is this|do i have|of mac ?os do i have)|what (?:kind of )?(?:mac|computer) (?:is this|do i have)", text):
        return "answer", ("about", "")
    if full(r"(?:(?:check for|are there|is there|do i have|any|install|open)(?: any| an| a)? ?(?:(?:software|system|mac ?os|mac|computer) updates?(?: (?:for|on) (?:my|this) (?:mac|computer|laptop))?|updates? (?:for|on) (?:my|this) (?:mac|computer|laptop))(?: available)?|(?:does|do) my (?:mac|computer) need (?:an |to be )?updat(?:e|ed)|(?:update|upgrade) (?:my|this) (?:mac|computer|laptop)|is my (?:mac|computer|laptop) up to date)", text):
        return "settings", "com.apple.Software-Update-Settings.extension"
    gadget = HOW_CHARGED.fullmatch(text.strip(" ,.?!"))
    if gadget:
        return "answer", ("airpods", re.sub(r"^air ?pods?.*", "", next(name for name in gadget.groups() if name), flags=re.I))
    many = HOW_MANY_UNREAD.fullmatch(text.strip(" ,.?!"))
    if many and (re.match("e-?mail", many["w"], re.I) or "mail.google.com" in (controls.FRONT["page"] or "")):  # "how many messages do I have" may be about your texts
        return "answer", ("unread", "")
    if full(r"what(?:'s| is|s) (?:my|this (?:mac|computer)'s|the) (?:local )?ip(?: address)?(?: (?:right now|on this (?:mac|computer|network)))?", text):
        return "answer", ("ip", "")
    if full(r"(?:what(?:'s|s| is)|who(?:'s| is)) (?:(?:slowing|bogging|dragging) (?:down )?(?:my |this |the )?(?:mac|computer|laptop|it|this thing)(?: down)?(?: so much)?|making (?:my |this |the )?(?:mac|computer|laptop|it|fan) (?:so |run (?:so )?)?(?:slow|hot|loud|laggy)|(?:using|taking(?: up)?|eating(?: up)?|hogging|draining) (?:all )?(?:of )?(?:my |the )?(?:cpu|processor|memory|ram|battery|power))|why(?:'s| is) (?:my |this |the )?(?:mac|computer|laptop|it|fan|everything) (?:so |being so |running so |getting so )(?:slow|hot|loud|laggy|sluggish)", text):
        return "answer", ("busy", "memory" if re.search(r"\b(?:memory|ram)\b", text, re.I) else "")
    if full(r"(?:am i|is (?:my|this|the) (?:mac|computer|laptop)|are we) (?:still )?(?:online|connected(?: to (?:the )?(?:internet|wi-?fi|web))?)|(?:is|do i have)(?: my| the)? (?:internet|wi-?fi|connection)(?: connection)?(?: (?:down|out|working|on|up|okay|ok|good|here|connected|still|right now))*|(?:do i have|have i got) (?:internet|wi-?fi|a connection)", text):
        return "answer", ("online", "")
    if full(r"(?:(?:run|do|start|take|give me)(?: me)? (?:a |an )?(?:internet |wi-?fi |network )?speed ?test|(?:test|check|measure) (?:my |the )?(?:internet|wi-?fi|connection|network|download)(?: connection)?(?: speeds?)?|(?:how fast|how slow|how good|how bad) is (?:my |the |this )?(?:internet|wi-?fi|connection|network)(?: (?:connection|right now|here|today))*|what(?:'s| is|s| are) my (?:internet|wi-?fi|download|upload|connection|network) speeds?|(?:internet|wi-?fi) speed(?: test)?)", text):
        return "answer", ("speed test", "")
    return None


def wants(text, apps=lambda name: None):
    """What this asks for, or None. controls.py calls it with the politeness already taken off."""
    text = re.sub(r"^but (?=.{3,80} (?:on|to|in) (?:my|the) (?:calendar|schedule|agenda|reminders|[\w\- ]{2,20} list)\b)", "put ", text, flags=re.I)  # heard wrong
    return new_things(text, apps) or lists(text) or calling(text) or telling(text) or events(text) or worked_on(text) or by_name(text) or looked_at(text) or small_things(text, apps) or how_long(text) or this_mac(text)


# ---------------------------------------------------------------- doing it: lists

LISTS = """
set AppleScript's text item delimiters to linefeed
tell application "Reminders" to set found to name of every list
return found as text
"""
ADD = """
on run argv
    set wanted to item 1 of argv
    tell application "Reminders"
        if wanted is "" then
            set target to default list
        else if exists list wanted then
            set target to list wanted
        else
            set target to make new list with properties {name:wanted}
        end if
        repeat with i from 2 to count of argv
            tell target to make new reminder with properties {name:(item i of argv)}
        end repeat
        return name of target
    end tell
end run
"""
LEFT = """
on run argv
    set AppleScript's text item delimiters to linefeed
    tell application "Reminders"
        if item 1 of argv is "" then
            set found to name of (every reminder of default list whose completed is false)
        else
            set found to name of (every reminder of list (item 1 of argv) whose completed is false)
        end if
    end tell
    return found as text
end run
"""
CHECK_OFF = """
on run argv
    set wanted to item 2 of argv
    tell application "Reminders"
        if item 1 of argv is "" then
            set found to (every reminder whose completed is false and name contains wanted)
        else
            set found to (every reminder of list (item 1 of argv) whose completed is false and name contains wanted)
        end if
        if (count of found) is 0 then return ""
        set completed of item 1 of found to true
        return name of item 1 of found
    end tell
end run
"""
TAKE_BACK = """
on run argv
    set gone to {}
    set AppleScript's text item delimiters to linefeed
    tell application "Reminders"
        repeat with i from 2 to count of argv
            if item 1 of argv is "" then
                set found to (every reminder of default list whose completed is false and name is (item i of argv))
            else
                set found to (every reminder of list (item 1 of argv) whose completed is false and name is (item i of argv))
            end if
            repeat with one in found
                if (creation date of one) > (current date) - 300 then
                    set completed of one to true
                    set end of gone to (item i of argv)
                    exit repeat
                end if
            end repeat
        end repeat
    end tell
    return gone as text
end run
"""
NO_LISTS = "I couldn't reach the Reminders app. In System Settings > Privacy & Security > Automation, let Terminal control Reminders."
ALIKE = ({"grocer", "shopping", "food", "store"}, {"gift", "christmas", "present"}, {"movie", "watch"}, {"book", "reading"}, {"packing", "travel", "trip"}, {"errand", "chore"})


def which_list(said, names):
    """(the list you have, or a good name for a new one, is it new). "" is the one that opens by default."""
    said = re.sub(r"[\s-]+", " ", said.lower()).strip()
    if not said or re.fullmatch(r"to ?do(?:s|'s| items)?|tasks?|reminders?", said):
        mine = next((name for name in names if re.fullmatch(r"to[\s-]?do'?s?(?: list)?|tasks?|reminders?", name, re.I)), "")
        return mine, False
    stem = re.sub(r"(?:ies|y|s)$", "", said)
    for wanted in ([stem], next((sorted(group) for group in ALIKE if any(stem.startswith(word) or word.startswith(stem) for word in group)), [])):
        for word in wanted:
            found = next((name for name in names if word in name.lower()), None)
            if found:
                return found, False
    return {"grocer": "Groceries", "shopping": "Shopping", "christma": "Christmas", "gift": "Gifts", "errand": "Errands", "chore": "Chores", "book": "Books", "movie": "Movies"}.get(stem, said[:1].upper() + said[1:]), True


def and_all(things):
    return things[0] if len(things) == 1 else ", ".join(things[:-1]) + (" and " if things else "") + (things[-1] if things else "")


def reminders_list(what):
    import mac

    how, said, things = what
    worked, found, _ = mac.run(LISTS)
    if not worked:
        tell(NO_LISTS)
        return False
    name, new = which_list(said, [line.strip() for line in found.splitlines() if line.strip()])
    called = f"your {re.sub(r's$|ies$', lambda m: 'y' if m.group() == 'ies' else '', name.lower())} list" if name and not name.lower().endswith("list") else f"your {name.lower()}" if name else "your list"
    called = "your to-do list" if not name or re.match(r"to[\s-]?do|task|reminder", name, re.I) else called
    if how == "make":
        if not new and not things:
            tell(f"You already have {called} in Reminders.")
            return True
        worked, where, _ = mac.run(ADD, name, *things)
        tell(f"{'Made' if new else 'Added to'} {called} in Reminders{', with ' * new + (': ' * (not new)) + and_all(things) if things else ''}." if worked else NO_LISTS)
        return worked
    if how == "add":
        worked, where, _ = mac.run(ADD, name, *things)
        tell(f"Added to {where.strip() or name or 'Reminders'}: {and_all(things)}" + ("  (a new list in Reminders)" if worked and new else "") if worked else NO_LISTS)
        return worked
    if how == "undo":  # "cancel that", right after adding something: only the ones from just now, and they're checked off, not deleted
        worked, gone, _ = mac.run(TAKE_BACK, name, *things)
        gone = [line.strip() for line in gone.splitlines() if line.strip()]
        tell(f"Okay, that's off {called}: {and_all(gone)}" if gone else f"I couldn't find that on {called}." if worked else NO_LISTS)
        return bool(gone)
    if how == "read":
        if new:
            return mac.speak(f"You don't have a {said} list in Reminders yet. Say \u201cadd milk to my {said} list\u201d to start one.")
        worked, found, _ = mac.run(LEFT, name)
        left = [line.strip() for line in found.splitlines() if line.strip()]
        if not worked:
            tell(NO_LISTS)
            return False
        if not left:
            return mac.speak(f"There's nothing on {called}.")
        shown = left[:12]
        return mac.speak(f"{len(left)} thing{'s' * (len(left) != 1)} on {called}: {and_all(shown)}" + (f", and {len(left) - 12} more." if len(left) > 12 else "."))
    worked, done, _ = mac.run(CHECK_OFF, "" if new or not said else name, things)
    done = done.strip()
    tell(f"Done: {done}" if done else f"I don't see \u201c{things}\u201d on {called if said and not new else 'your lists'}." if worked else NO_LISTS)
    return bool(done)


# ---------------------------------------------------------------- doing it: calls, documents, files, browsers


def call(what):
    """Gets a call ready. Your Mac asks first, and you press Call."""
    import mac

    who, how = what
    if re.search(r"\d", who):
        name, number = who, re.sub(r"[^\d+]", "", who)
        number = f"+1{number}" if re.fullmatch(r"\d{10}", number) else number
    else:
        name, number = mac.number_for(who, "call", quietly=bool(re.match(r"[A-Z]", who)))
        if not number:
            if name is None and re.match(r"[A-Z]", who):  # a name that isn't in Contacts could be a business
                import safari
                import shopping
                import spots

                if shopping.squeeze(who) in shopping.KNOWN:
                    tell(f"{who} isn't in your contacts, so I'm finding the nearest one.")
                    return bool(safari.DOES["url"]("https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": f"{who} near me"}))) and spots.do(("call", "", 1))
                tell(f"{who} isn't in your contacts, so here's the number to call.")
                return bool(safari.DOES["url"](f"https://www.google.com/search?q={quote(who + ' phone number')}"))
            return False
    return dial(name, number, how)


def dial(name, number, how="phone"):
    """Your Mac asks before it calls anyone, so the last press is yours."""
    number = re.sub(r"[^\d+]", "", number)
    number = f"+1{number}" if re.fullmatch(r"\d{10}", number) else number
    if scripts.command(["open", f"{ {'video': 'facetime', 'audio': 'facetime-audio'}.get(how, 'tel') }://{number}"], capture_output=True).returncode:
        tell("I couldn't start a call on this Mac.")
        return False
    tell(f"Press Call to {'FaceTime' if how != 'phone' else 'call'} {name}.", 8)
    return True


def new_file(name):
    import mac

    tell(f"A new one in {name.replace('Microsoft ', '')}")
    if mac.script(f'tell application "{name}"\nactivate\nmake new document\nend tell')[0]:
        return True
    if scripts.command(["open", "-a", name], capture_output=True).returncode:
        tell(f"I couldn't find {name} on this Mac.")
        return False
    if mac.bring_up(name) is False:
        return False
    time.sleep(1)
    mac.press("n", "command")
    return True


def event(what):
    import mac
    import safari

    name, address, when, all_day = what
    moment = mac.spoken_moment(datetime.fromtimestamp(when))
    tell(f"{name}, {moment.split(' at ')[0] if all_day else moment}. Check it and press Save.", 8)
    return bool(safari.DOES["url"](address))


NOTE = """
on run argv
    set wanted to item 1 of argv
    tell application "Notes"
        if wanted is "" then
            set found to {note 1}
        else
            set found to (every note whose name contains wanted)
        end if
        if (count of found) is 0 then set found to (every note whose body contains wanted)
        if (count of found) is 0 then
            repeat with word_ in words of wanted
                if length of word_ > 3 then
                    set found to (every note whose name contains word_)
                    if (count of found) > 0 then exit repeat
                end if
            end repeat
        end if
        if (count of found) is 0 then return ""
        show item 1 of found
        activate
        return name of item 1 of found
    end tell
end run
"""


def find_note(name):
    """A note by what it's called, or by what it says. If there isn't one, it could be a file."""
    import mac

    worked, found, _ = mac.run(NOTE, name)
    if found.strip():
        tell(f"Opening your note: {found.strip()[:80]}")
        return True
    files = mac.look_for(name) or mac.look_for(f"{name} notes")
    if files:
        return mac.show_file(files[0])
    tell(f"I don't see a note or a file called {name}." if worked else "I couldn't reach Notes. In System Settings > Privacy & Security > Automation, let Terminal control Notes.")
    return False


def last_used(paths):
    """[(when you last opened it, the file)], the latest first."""
    if not paths:
        return []
    said = scripts.command(["mdls", "-raw", "-name", "kMDItemLastUsedDate", *map(str, paths)], capture_output=True, text=True).stdout.split("\0")
    found = []
    for path, when in zip(paths, said + [""] * len(paths)):
        try:
            opened = datetime.strptime(when.strip(), "%Y-%m-%d %H:%M:%S %z").timestamp()
        except ValueError:
            opened = 0
        try:
            found.append((max(opened, path.stat().st_mtime), path))
        except OSError:
            pass
    return sorted(found, key=lambda one: -one[0])


def on_that_day(when, day, now):
    """True if that's when you said: "yesterday", "this morning", "on Friday"."""
    then, today = datetime.fromtimestamp(when), now.replace(hour=0, minute=0, second=0, microsecond=0)
    if day in ("yesterday", "last night"):
        return today - timedelta(days=1) <= then < today + timedelta(hours=5 if day == "last night" else 0)
    if day in ("today", "this morning", "earlier today", "earlier", "just now"):
        return then >= today
    if day.startswith("on "):
        return then < today and then.weekday() == controls.WEEKDAYS.index(day[3:])
    return True


def recent(what):
    """Opens the last thing of that sort you had open."""
    import mac

    kind, day = what
    ends = endings(kind)
    done = scripts.command(["mdfind", "-onlyin", str(HOME), "kMDItemLastUsedDate >= $time.now(-1209600) || kMDItemContentModificationDate >= $time.now(-1209600)"], capture_output=True, text=True)
    paths = [Path(line) for line in done.stdout.splitlines() if line.lower().endswith(ends) and not mac.SKIP_FOLDERS.search(line) and "/shannon/" not in line]
    paths = sorted((path for path in paths if path.exists()), key=lambda path: -path.stat().st_mtime)[:150]
    used, now = last_used(paths), datetime.now()
    found = next((path for when, path in used if on_that_day(when, day, now)), None) or (used[0][1] if used else None)
    if not found:
        tell(f"I couldn't find {'one' if kind != 'file' else 'anything recent'} on this Mac. If it's in Google Drive, say \u201copen Google Drive.\u201d", 6)
        return False
    return mac.show_file(found)


def open_in(name):
    """The page you're on, in another browser."""
    import safari

    page = controls.FRONT["page"]
    tab = safari.front_tab()
    address = tab["address"] if tab and tab["address"].startswith("http") else page if page.startswith("http") else ""
    if not address:
        tell("There's no page in front to open.")
        return False
    tell(f"Opening it in {name}")
    return scripts.command(["open", "-a", name, address], capture_output=True).returncode == 0


WINDOWS = """
on out_of_full_screen(its_number, expected)
    tell application "Safari"
        repeat 15 times -- until it's the one in front
            try
                if id of window 1 is its_number then exit repeat
            end try
            delay 0.15
        end repeat
    end tell
    if expected is "full" then delay 1.2 -- it's still sliding in
    tell application "System Events" to tell process "Safari"
        set its_window to window 1
        try
            set its_window to first window whose value of attribute "AXMain" is true
        end try
        set was to false
        repeat 12 times
            try
                if value of attribute "AXFullScreen" of its_window is not true then exit repeat
                set value of attribute "AXFullScreen" of its_window to false
                set was to true
            end try
            delay 0.3
        end repeat
        if was then delay 0.8
    end tell
end out_of_full_screen

on the_new_one(old_ids)
    tell application "Safari"
        repeat 20 times
            repeat with each_id in (get id of every window)
                if old_ids does not contain (contents of each_id) then return contents of each_id
            end repeat
            delay 0.15
        end repeat
        return id of window 1
    end tell
end the_new_one

on run argv
    set {l, t, w, h} to {(item 3 of argv) as integer, (item 4 of argv) as integer, (item 5 of argv) as integer, (item 6 of argv) as integer}
    tell application "Safari" to set old_ids to (get id of every window)
    tell application "Safari" to make new document with properties {URL:item 1 of argv}
    set on_the_left to my the_new_one(old_ids)
    my out_of_full_screen(on_the_left, item 7 of argv)
    tell application "Safari" to set old_ids to (get id of every window)
    tell application "Safari" to make new document with properties {URL:item 2 of argv}
    set on_the_right to my the_new_one(old_ids)
    my out_of_full_screen(on_the_right, "no")
    tell application "Safari"
        set bounds of window id on_the_left to {l, t, l + w div 2, t + h}
        set bounds of window id on_the_right to {l + w div 2, t, l + w, t + h}
        activate
    end tell
end run
"""


def two_windows(pages):
    """Two pages in windows of their own, side by side. New windows open in full screen when the one you're in is, and there each of them has the screen to itself, so they come out of it first."""
    import mac

    tell("Side by side")
    return mac.script(WINDOWS, *pages, *mac.screen_space(), "full" if mac.front()["name"] == "Safari" and mac.in_full_screen() else "no")[0]


# ---------------------------------------------------------------- doing it: answers about this Mac


def ip_address():
    for card in ("en0", "en1", "en2", "en5"):
        found = scripts.command(["ipconfig", "getifaddr", card], capture_output=True, text=True).stdout.strip()
        if found:
            return f"Your address on this network is {found}."
    return "This Mac isn't on a network right now."


def busy(memory=False):
    """What's using the processor or the memory the most."""
    said = scripts.command(["ps", "-Aceo", "rss=,comm=" if memory else "pcpu=,comm="], capture_output=True, text=True).stdout
    total = {}
    for line in said.splitlines():
        amount, _, name = line.strip().partition(" ")
        name = re.sub(r"\s*(?:Helper(?: \(\w+\))?|Web Content|Networking|Graphics and Media|\(\w+\))$", "", name.strip())
        name = {"com.apple.WebKit.WebContent": "Safari's pages", "com.apple.WebKit.GPU": "Safari's pages", "kernel_task": "macOS itself", "WindowServer": "drawing the screen", "mds_stores": "Spotlight", "mdworker_shared": "Spotlight", "mds": "Spotlight", "python3.13": "Shannon", "Python": "Shannon"}.get(name, name)
        try:
            total[name] = total.get(name, 0) + float(amount)
        except ValueError:
            pass
    ranked = sorted(total.items(), key=lambda one: -one[1])[:3]
    if not ranked:
        return "I can't tell right now."
    if memory:
        return "Using the most memory: " + and_all([f"{name}, {amount / 1e6:.1f} gigabytes" for name, amount in ranked]) + "."
    if ranked[0][1] < 25:
        return f"Nothing much. The busiest is {ranked[0][0]}, at {ranked[0][1]:.0f} percent of one processor core."
    return "The busiest right now: " + and_all([f"{name} at {amount:.0f} percent" for name, amount in ranked if amount >= 10 or name == ranked[0][0]]) + ". 100 percent is one processor core."


def online():
    """True if this Mac can reach the internet."""
    import socket

    for host in ("captive.apple.com", "www.google.com"):
        try:
            with socket.create_connection((host, 443), timeout=3):
                return True
        except OSError:
            continue
    return False


def speed_test():
    """The Mac's own test. It takes about 15 seconds."""
    import mac

    said = subprocess.run(["networkQuality", "-s"], capture_output=True, text=True, timeout=90).stdout
    down, up = (re.search(rf"{way}[\w ]*capacity: ([\d.]+) (\w)bps", said, re.I) for way in ("downlink", "uplink"))
    if not down:
        mac.speak("The speed test didn't work. You may not be online.")
        return

    def rate(found):
        amount = float(found[1]) * {"K": 0.001, "M": 1, "G": 1000}.get(found[2].upper(), 1)
        return f"{amount:.0f}" if amount >= 10 else f"{amount:.1f}"

    mac.speak(f"{rate(down)} megabits a second down" + (f" and {rate(up)} up." if up else "."))


def how_warm():
    """How hard the Mac is working to stay cool. It doesn't say the temperature itself."""
    try:
        from Foundation import NSProcessInfo

        state = int(NSProcessInfo.processInfo().thermalState())
    except Exception:
        return "I can't tell on this Mac."
    return ("It's fine. It isn't slowing down for the heat.", "It's a little warm, and still running at full speed.", "It's hot, so your Mac is slowing itself down. Closing what you don't need helps.",
            "It's very hot. Your Mac has slowed down a lot, so let it cool off.")[min(state, 3)]


HOW_MANY_UNREAD = re.compile(r"how many (?:(?:new|unread) )?(?P<w>e-?mails?|messages?|unread|new ones)(?: (?:e-?mails?|messages?|ones?))?(?: (?:do i have|have i got|are there|are (?:in )?(?:my |the )?(?:inbox)?|did i get|are waiting|came in))?(?: (?:in my inbox|right now|unread|waiting|now))*", re.I)


GADGET = r"(?P<g>air ?pods?(?: (?:pro|max))?|head ?phones|ear ?buds|beats|(?:magic )?(?:mouse|keyboard|trackpad))"
HOW_CHARGED = re.compile(
    rf"(?:how much (?:battery|charge|juice)(?: life)? (?:do|does) my {GADGET} have(?: left)?|how (?:charged|full|dead) (?:are|is) my {GADGET.replace('<g>', '<g2>')}|(?:what(?:'s| is)|check|show me) (?:the )?battery(?: (?:life|level|percentage))? (?:on|of|for|in) my {GADGET.replace('<g>', '<g3>')}"
    rf"|(?:what(?:'s| are| is)|check) my {GADGET.replace('<g>', '<g4>')}(?:'s?)?(?: battery(?: (?:life|level|percentage))?)?(?: at)?|(?:are|is) my {GADGET.replace('<g>', '<g5>')} (?:charged|dead|low|dying)|my {GADGET.replace('<g>', '<g6>')}(?:'s?)? battery)(?: (?:right now|now))?", re.I)


def batteries(said):
    """Every connected gadget that says how full it is: {"Sam's AirPods": {"left": "80%", "right": "75%", "case": "60%"}}. said: what system_profiler wrote."""
    import json

    try:
        parts = json.loads(said).get("SPBluetoothDataType") or []
    except ValueError:
        return {}
    found = {}
    for part in parts:
        for gadget in part.get("device_connected") or []:
            for name, facts in gadget.items():
                full_to = {which: facts[key] for which, key in (("left", "device_batteryLevelLeft"), ("right", "device_batteryLevelRight"), ("case", "device_batteryLevelCase"), ("", "device_batteryLevelMain")) if facts.get(key)}
                if full_to:
                    found[name] = full_to
    return found


def how_charged(which):
    import mac

    done = scripts.command(["system_profiler", "SPBluetoothDataType", "-json"], seconds=15, capture_output=True, text=True)
    found = batteries(done.stdout or "")
    kind = re.sub(r"\W|magic|pro|max|s$", "", which.lower())
    mine = {name: full_to for name, full_to in found.items() if kind in re.sub(r"\W", "", name.lower())} or (found if len(found) == 1 and kind in ("headphone", "earbud", "beat", "") else {})
    if not mine:
        return mac.speak(f"I don't see your {which or 'AirPods'} connected to this Mac, or they don't say how full they are.")
    name, full_to = next(iter(mine.items()))
    said = ", ".join(f"{part or 'battery'} {much}" for part, much in full_to.items())
    return mac.speak(f"{name}: {said}.")


def unread():
    """How many emails you haven't read: Gmail has it in its tab's name, so there's no need to look in your inbox."""
    import mac
    import safari

    for tab in safari.read_tabs(quietly=True) or []:
        if "mail.google.com" in tab["address"]:
            many = re.search(r"\bInbox \((?P<n>[\d,]+)\)", tab["title"])
            if many or re.match(r"\W*Inbox\b", tab["title"]):
                return mac.speak(f"You have {many['n']} unread email{'' if many['n'] == '1' else 's'}." if many else "Nothing unread in your inbox.")
    return safari.open_page("https://mail.google.com/mail/u/0/#search/is%3Aunread+in%3Ainbox")


def about_this_mac(what):
    """The answers controls.py sends here: ("ip", ""), ("busy", "memory"), ("online", ""), ("speed test", "")."""
    import mac

    kind, detail = what
    if kind == "unread":
        return unread()
    if kind == "airpods":
        return how_charged(detail)
    if kind == "last download":
        return mac.last_download()
    if kind == "volume":
        said = mac.run("output volume of (get volume settings) & \"|\" & output muted of (get volume settings)")[1].split("|")
        return mac.speak("You're on mute." if said[-1].strip() == "true" else f"Your volume is at {said[0].strip() or 'an unknown'} percent.")
    if kind == "dark":
        done = scripts.command(["defaults", "read", "-g", "AppleInterfaceStyle"], capture_output=True, text=True)
        return mac.speak("You're in dark mode." if "Dark" in done.stdout else "You're in light mode.")
    if kind == "low power":
        on = re.search(r"lowpowermode\s+1", scripts.command(["pmset", "-g"], capture_output=True, text=True).stdout or "")
        return mac.speak("Yes, Low Power Mode is on, so everything runs slower. It's in System Settings, under Battery." if on else "No, Low Power Mode is off.")
    if kind == "heat":
        return mac.speak(how_warm())
    if kind == "uptime":
        started = re.search(r"sec = (\d+)", scripts.command(["sysctl", "-n", "kern.boottime"], capture_output=True, text=True).stdout)
        since = datetime.fromtimestamp(int(started[1])) if started else None
        return mac.speak(f"It's been on for {right_now.wait(datetime.now(), since)}, since {since:%A}." if since else "I can't tell how long it's been on.")
    if kind == "about":
        name = scripts.command(["scutil", "--get", "ComputerName"], capture_output=True, text=True).stdout.strip()
        version = scripts.command(["sw_vers", "-productVersion"], capture_output=True, text=True).stdout.strip()
        chip = scripts.command(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
        memory = scripts.command(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout.strip()
        room = f" and {int(memory) / 2**30:.0f} gigabytes of memory" if memory.isdigit() else ""
        return mac.speak(f"This is {name or 'your Mac'}, on macOS {version}{f', with an {chip}{room}' if chip else ''}.")
    if kind == "ip":
        return mac.speak(ip_address())
    if kind == "busy":
        return mac.speak(busy(detail == "memory"))
    if kind == "online":
        return mac.speak("Yes, you're online." if online() else "No, this Mac can't reach the internet right now.")
    tell("Testing your internet. It takes about 15 seconds.", 15)
    threading.Thread(target=speed_test, daemon=True).start()
    return True


ANSWERS = ("ip", "busy", "online", "speed test", "volume", "dark", "uptime", "about", "low power", "heat", "unread", "airpods", "last download")


# ---------------------------------------------------------------- doing it: what you copied, and passing a page on


def copied(how):
    """Opens the link you copied, or searches for the words. Never something from a password manager."""
    import mac
    import pyperclip
    import safari

    words = "" if mac.secret_copied() else (pyperclip.paste() or "").strip()
    if mac.secret_copied():
        tell("That was copied from a password manager, so I'm leaving it alone.")
        return False
    if not words:
        tell("There's nothing copied, or it isn't words.")
        return False
    if re.fullmatch(r"https?://\S+|(?:www\.)[\w\-]+\.\S+|(?:[\w\-]+\.)+(?:com|org|net|edu|gov|io|co|ai|app|dev|us)(?:/\S*)?", words, re.I):
        return safari.open_page(words if words.lower().startswith("http") else f"https://{words}")
    if how == "open":
        tell("What you copied isn't a link.")
        return False
    if len(words) > 200 or re.search(r"\n", words):
        tell("That's a lot to search for. Copy a few words of it.")
        return False
    return safari.open_page("https://www.google.com/search?q=" + quote_plus(words))


def email_page(who):
    """A new email in Gmail with the page you're on. Who it goes to, and Send, are yours."""
    import links
    import safari

    tab = safari.front_tab()
    if not tab or not tab["address"].startswith("http") or links.hands_off(tab["address"]) and "tradingview" not in tab["address"]:
        tell("Open the page in Safari first.")
        return False
    opened = safari.open_page(EMAIL + "&" + urlencode({"su": tab["title"][:120], "body": tab["address"]}), new_tab=True)
    if opened and who:
        tell(f"The link's in it. Add {who[:1].upper() + who[1:]} at the top, and Send is yours.")
    return opened


def email_to(who):
    """A new email in Gmail, to someone in your Contacts. The words and Send are yours."""
    import mac
    import safari

    name, address = mac.email_for(re.sub(r"^my ", "", who))
    opened = safari.open_page(EMAIL + ("&" + urlencode({"to": address}) if address else ""), new_tab=True)
    if opened:
        tell(f"It's to {name}." if address else f"I don't have an email for {who}, so add that at the top.")
    return opened


def teach_me(phrase):
    tell(f"I don't know that one yet. Teach me: \u201cwhen I say {phrase}, open TradingView and Gmail.\u201d", 9)
    return True
DOES = {"list": reminders_list, "call": call, "new file": new_file, "event": event, "recent": recent, "open in": open_in, "find note": find_note, "two windows": two_windows, "copied": copied, "email page": email_page, "email to": email_to, "teach me": teach_me}
