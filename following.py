"""The last thing you said, with one part changed.

    "What time is it in Tokyo?"  ...  "What about London?"        the same question about another place
    "Is the market open tomorrow?"  ...  "And Friday?"            or another day
    "Remind me at 5 to call mom"  ...  "Make that 6"              changes the one you just made
    "How far is Savannah?"  ...  "Get me directions there"        "there", "they" and "it" are what you were talking about

It puts the new part in the place of the old one that's the same sort of thing, and keeps the result only if Shannon knows how to do that
whole sentence, and it does the same sort of thing as before. Anything else is still for Claude.

on(text) -> what to do, or None. did(text, action) is how voice.py says what worked. forget() is for when something went to Claude.
"""

import re
import time
from datetime import timedelta
from urllib.parse import parse_qs, quote_plus, unquote_plus, urlencode, urlparse

import controls
import money
import outings
import right_now

KEPT = globals()  # these survive when Shannon picks up new versions of its files
BEFORE = KEPT.get("BEFORE", {})  # {"time", "text": the whole sentence, "action"}
MADE = KEPT.get("MADE", {})  # {what you said, without "Shannon": the whole sentence it stood for}
RECENT = 120  # seconds

DAYS = r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
A_DAY = (rf"(?:(?:on |this |next |last |for |the )?(?:{DAYS}|weekend|week|month|quarter|year|morning|afternoon|evening|night)(?: (?:morning|afternoon|evening|night))?|(?:for )?(?:today|tonight|tomorrow|yesterday)(?: (?:morning|afternoon|evening|night))?|the day after tomorrow"
         r"|(?:on |for )?(?:january|february|march|april|may|june|july|august|september|october|november|december) \d{1,2}(?:st|nd|rd|th)?|(?:on |until |till )?(?:christmas(?: eve| day)?|new year'?s(?: eve| day)?|thanksgiving|easter|halloween|the fourth of july))")
NUMBER = controls.NUMBER
UNIT = r"(?:an? |one )?(?:gallon|liter|litre|cup|pint|quart|ounce|fluid ounce|tablespoon|teaspoon|pound|kilogram|kilo|gram|mile|kilometer|yard|foot|meter|inch|centimeter|acre|ton)s?"
KINDS = (  # what sort of thing a few words are
    ("sum", rf"{NUMBER}(?: (?:times|plus|minus|divided by|over|multiplied by|x) {NUMBER})+"), ("range", rf"(?:from )?{NUMBER} to {NUMBER}"),
    ("percent", rf"{NUMBER} ?(?:%|percent)"), ("money", rf"\$\d[\d,.]*|{NUMBER} (?:dollars|bucks)"), ("length", rf"(?:{NUMBER}|an?|half an) (?:more )?(?:seconds?|minutes?|mins?|hours?|days|weeks|months|years)(?: and a half)?"),
    ("clock", rf"(?:{NUMBER}|\d{{1,2}}:\d\d) ?(?:[ap]\.?m\.?|o'?clock)|\d{{1,2}}:\d\d|noon|midnight"), ("day", A_DAY), ("nth", r"(?:the )?\d{1,2}(?:st|nd|rd|th)"), ("points", rf"{NUMBER} (?:points?|ticks?|handles?)"), ("contracts", rf"{NUMBER} (?:contracts?|shares?|lots?|micros?|minis?)"),
    ("report", right_now.REPORTS), ("night", r"(?:thursday|monday|sunday|saturday|friday) night (?:football|baseball|basketball|hockey)"),
    ("league", rf"(?:the )?{right_now.LEAGUES}"), ("media", r"(?:some )?(?:pictures|photos|images|videos|recipes|articles)"),
    ("currency", r"(?:us |u\.s\. |canadian |australian |british |japanese )?(?:dollars?|euros?|pounds?|yen|pesos?|francs?|yuan|rupees?|bitcoins?)"), ("unit", UNIT), ("number", NUMBER), ("person", r"(?:my )?(?:mom|dad|mother|father|brother|sister|girlfriend|boyfriend|wife|husband|boss|grandma|grandpa|roommate)"),
)
SLOTS = [re.compile(form, re.I) for form in (  # sentences with one place for anything: "how do you spell ...", "search YouTube for ..."
    r"(?P<a>(?:(?:how do (?:you|i)|how (?:would|should) (?:you|i)|can you|how's|how is) )?(?:spell|say|pronounce) )(?P<w>.+?)(?P<b>(?: in \w+)?)",
    r"(?P<a>define |what does |what do |what's the (?:definition|meaning|ticker|symbol) (?:of|for) |who (?:makes|owns|invented|runs) )(?P<w>.+?)(?P<b>(?: mean)?)",
    r"(?P<a>(?:add|put|throw) )(?P<w>.+?)(?P<b> (?:to|on|in) (?:my |the )?(?:[\w ]+ )?list)",
    r"(?P<a>(?:search|look on|go on) [\w ]+? for )(?P<w>.+)(?P<b>)",
    r"(?P<a>(?:go to|open|pull up|get on) [\w ]+? and (?:search|look)(?: it)?(?: up)?(?: for)? )(?P<w>.+)(?P<b>)",
    r"(?P<a>(?:find|get|show|look for|where can i (?:get|find))(?: me)? (?:some |a |the |good )*)(?P<w>.+?)(?P<b> (?:near me|nearby|around here|close by))",
    r"(?P<a>(?:find|open|show me|look for|search for|pull up) (?:the )?(?:one|ones|e-?mails?|messages?) from (?:the )?)(?P<w>.+)(?P<b>)",
    r"(?P<a>(?:pull up|show me|find(?: me)?|get me|bring up|look up|search for) (?:some )?(?:pictures|videos|images|photos|recipes) (?:of|about|for) )(?P<w>.+)(?P<b>)",
    r"(?P<a>(?:play|put on)(?: some)? )(?P<w>.+?)(?P<b>(?: by .+| on (?:spotify|youtube|apple music))?)",
    r"(?P<a>(?:open|launch|quit|hide)(?: up)? )(?P<w>.+)(?P<b>)",
    r"(?P<a>(?:go to|pull up|bring up|take me to|let's go to|get me to|head to) )(?P<w>.+)(?P<b>)",  # only from one site to another
    r"(?P<a>(?:look up|google|search up|search(?: the web)?(?: for)?) )(?P<w>.+)(?P<b>)",
)]
A_CLAUSE = re.compile(r"\b(?:is|are|was|were|am|be|been|has|have|had|do|does|did|will|would|can|could|should|don't|isn't|looks?|says?|means?|needs?|wants?|let's|let|make|fix|add|change|tell|think|know|see|take|remove|delete|cross|scratch|start|stop|put|turn|what|which|who|why|how|go|get|give|send|write|explain|show|try|use|it's|that's|i|you|we|they|it|this|that)\b", re.I)
ITS_OWN = re.compile(r"\b(?:weather|forecast|reminders?|timers?|alarms?|coin (?:flip|toss)|calendar|meetings?|appointments?|requests?|reservations?|question|idea|plan)\b", re.I)  # not one more of those
LITTLE = {"of", "the", "and", "de", "la", "at"}
MORE = re.compile(
    r"(?:(?:ok|okay|now|so|cool|yeah|alright|great|thanks|hm+)[\s,.]+)*(?:(?:and )?(?:what|how) about|(?:and )?what if (?:it's|it was|i say)|(?:do )?(?:the )?same (?:thing )?(?=(?:for|in|on|with|at)\b)|and(?: (?:also|then|now))?|also|or|now|then|plus|(?=(?:another|one more)\b))\s*\b(?:(?:another|one more)(?: one)?\s+(?=(?:for|at|on|in|with|of|to)\b))?(?P<x>\S.*?)(?:[\s,]+(?:instead|too|as well|then|please|now))*", re.I)
JUST_THAT = re.compile(r"(?:(?:no|actually|wait|sorry|oh|hm+)[\s,.]+)+(?P<x>\S.*?)(?:[\s,]+(?:instead|please|then))*", re.I)  # "actually 7"
INSTEAD = re.compile(
    r"(?:(?:no|actually|wait|sorry|oh|hm+|ok|okay)[\s,.]+)*(?:(?:make|change|switch|move|set|push|bump) (?:it|that|this)(?: (?:to|for|at|back to|up to))?|(?:let's|i) (?:do|say|said|meant?|make it)|do|say)\s+(?P<x>\S.*?)(?:[\s,]+(?:instead|please|then))*", re.I)
MODES = (("walking", r"walk(?:ing)?|on foot|by foot"), ("bicycling", r"bik(?:e|ing)|cycling|by bike"), ("transit", r"transit|public transport(?:ation)?|(?:by |the |tak(?:e|ing) the )?(?:bus|train|subway)"), ("driving", r"driv(?:e|ing)|by car|tak(?:e|ing) the car"))
MORE_ABOUT_THE_TRIP = re.compile(r"(?:(?:and|or|but|ok|okay|make it|what about|how about|i'm|we're|it's|with)[\s,]+)*(?P<x>(?:coming back|returning|leaving|flying back|back) (?:on |the |in the |around |at )*(?:{A_DAY}|{NUMBER}(?:st|nd|rd|th)?|noon|midnight)(?: .{0,24})?|non-?stop|one[ -]way|round[ -]trip|direct|for (?:two|three|four|five|six|\d)|(?:for )?(?:one|two|three|four|five|six|seven|\d+) (?:nights?|people|adults|of us|guests|rooms?|beds?)|(?:under|less than|cheaper than|below|up to) \$?\d[\d,]*(?: dollars| bucks)?(?: a night| per night| each)?|(?:with |has )?(?:a |an )?(?:pool|free breakfast|kitchen|hot tub|gym)|pet[ -]friendly|(?:on|near|by) the (?:beach|water|airport)|downtown|in (?:business|first|economy)(?: class)?|(?:business|first) class)".replace("{A_DAY}", A_DAY).replace("{NUMBER}", NUMBER), re.I)
SO = r"(?:(?:and|so|ok|okay|cool|great|now|then|yes|yeah|can you|could you|please)[\s,.]+)*"
SOON = rf"(?: (?:{A_DAY}|now|right now|again|next|from here|please|then))*"
ABOUT_THERE = re.compile(  # "get me directions there", "how far is it to there", "hotels there this weekend". Not "are there any"
    rf"{SO}(?:(?:what|how|when|get|give|show|find|pull|look|book|check|take|navigate|is it|will it|any)\b.*|(?:(?:the|some|a few|good|best|nice|great|cheap|cool|fun) )*(?:directions?|flights?|hotels?|weather|restaurants?|food|coffee|bars|tee times?|golf courses?|golf|things to do|stuff to do|places to (?:eat|stay|drink|play)|events|concerts|traffic|time)(?: like| over| near| in| to| around| down| up| out)*) "
    rf"(?<!is )(?<!are )(?<!was )(?<!were )(?P<w>(?:over )?there|(?<=in )that city|(?<=to )that city){SOON}", re.I)
OVER_THERE = re.compile(  # what you'd look for in a place, so "there" has to be the one you were just on about
    r"\b(?:hotels?|motels?|resorts?|airbnbs?|(?:places?|somewhere|spots?) to (?:stay|eat|go|play|drink)|(?:things?|stuff|what's there|anything) to do|restaurants?|food|coffee|bars?|golf|courses?|tee times?|weather|flights?|apartments?|homes|houses|jobs|internships|concerts?|events?"
    r"|beach(?:es)?|steak ?houses?|pizza|sushi|breakfast|brunch|lunch|dinner)\b", re.I)
ABOUT_THEM = re.compile(
    rf"{SO}(?:(?:when|what time|where|who|what day|what channel|how) (?:do|are|did|will|is) (?P<w>they)(?: (?:play|playing|open|close|closing|report|reporting|start|kick off|tip off|on|do|doing|facing|win|lose|beat))+{SOON}"
    rf"|(?:did|do|are|will|have) (?P<w2>they) (?:win|won|lose|lost|play|playing|open|closed?|report|winning|losing|good|up|down){SOON}"
    rf"|(?:what(?:'s|s| is| are)|show me|pull up|get me|open|give me|find|look up|check|bring up|go to) (?P<w3>their|its|his|her) (?:website|site|web page|linkedin|instagram|twitter|menu|hours|schedule|record|roster|score|scores|ticker|symbol|chart|stock|stock price|price|news|earnings|financials|filings|options|options chain|phone number|number|address|youtube|channel){SOON}"
    rf"|(?:(?:what|how) about )?(?P<w4>their|its) (?:website|site|linkedin|instagram|twitter|menu|hours|schedule|record|roster|score|ticker|chart|stock price|news|earnings|financials|filings|options chain|phone number|address|youtube)"
    rf"|(?:(?:what|how) about |show me |pull up |get me |open |find |bring up )?(?:the |any |some )?(?:latest |recent )?(?:news|chart|financials|filings|options chain|website|menu) (?:on|for|of|about) (?P<w5>it|them|that|this))", re.I)
ABOUT_A_PERSON = re.compile(rf"{SO}(?:call|text|email|message|facetime|tell) (?P<w>him|her|them)(?: .+)?", re.I)
NOT_A_PART = re.compile(r"(?=.*(?:\b[ap]\.m\b|\d ?[ap]m\b|\d:\d\d).*\bor\b)|(?:the |a |any |some )?(?:first|second|third|last|other|others|same|different|rest|specials|one|ones)\b|(?:me|you|it|that|this|him|her|them|us|what|who|why|how|when|where|which|then|yes|no|thanks|thank you|so|nothing|never ?mind|stop|again|more|less|better|worse|everything|anything|something|someone|now|just|i|we|he|she|they|if|because|maybe|not|preferably|probably|possibly|hopefully|at least|at most|only|also|really|very|any|another|later|earlier|both|either|neither|all|none|known|whatever|please|expanding|instead)\b", re.I)


def full(pattern, text):
    return re.fullmatch(pattern, text, re.I)


def sort_of(words, first=False):
    """"percent", "day", "name"... for a few words, or "thing". first: they begin a sentence, so a capital says nothing."""
    plain = words.strip(" ,.?!")
    for sort, looks in KINDS:
        if full(looks, plain):
            return sort
    said = plain.split()
    if said and not first and said[0][:1].isupper() and all(word[:1].isupper() or word[:1].isdigit() or word.lower() in LITTLE for word in said) and said[-1].lower() not in LITTLE and not any(full(rf"{DAYS}|i|i'(?:m|ll|ve|d)", word) for word in said):
        return "name"
    return "name" if len(plain) > 2 and a_market(plain) else "thing"


def a_market(plain):
    """"crude", "natural gas": said in small letters, but a name all the same."""
    import commands

    return plain.lower() in commands.MARKETS_BY_NAME or plain.lower() in money.SPOKEN


def nearest(old, new):
    """"7:30" after "7 AM" is 7:30 AM, and "1" after "11 AM" is 1 PM."""
    then, now = (re.match(r"(\w+)(?::(\d\d))?", each.strip()) for each in (old, new))
    hours = [controls.number(match[1]) if match else None for match in (then, now)]
    if None in hours or not all(1 <= hour <= 12 for hour in hours):
        return new
    was = hours[0] % 12 * 60 + int(then[2] or 0) + 720 * bool(re.search(r"p\.?m\.?$", old, re.I))
    ways = {half: (hours[1] % 12 * 60 + int(now[2] or 0) + 720 * (half == "PM") - was) % 1440 for half in ("AM", "PM")}
    return f"{new} {min(ways, key=lambda half: min(ways[half], 1440 - ways[half]))}"


def did(text, action):
    """That worked, so what you say next can build on it."""
    import commands

    text = commands.BY_NAME.sub("", text)
    whole = MADE.get(text)
    if not whole and action[0] not in ("window", "side by side") and (MORE.fullmatch(text.strip(" ,.?!")) or INSTEAD.fullmatch(text.strip(" ,.?!"))):  # charts, trips and shopping have their own way, so there's no whole sentence to build on
        forget()
        if action[0] == "url" and ("/travel/" in action[1] or "mail.google.com" in action[1]):  # the address is enough for "two nights" and "any from Volland"
            BEFORE.update(time=time.time(), text="", action=action)
        return
    whole = whole or text
    MADE.clear()
    if action[0] == "reminder moved":
        action = "reminder", action[1][2:]
    elif action[0] == "price watch" and action[1][0] == "instead":
        action = "price watch", ("set", *action[1][1:])
    elif action[0] == "steps" and len(action[1]) == 2 and action[1][0] == ("timers", ("cancel", "<last>")):
        action = action[1][1]
    BEFORE.clear()
    BEFORE.update(time=time.time(), text=re.sub(r"\s+", " ", whole.replace("\u2019", "'")).strip(" ,.?!"), action=action)


def stands_for(text, whole):
    """What you said meant this, for the ones another file worked out."""
    MADE[text] = whole


def forget():
    BEFORE.clear()
    MADE.clear()


def tried(whole, old):
    """What Shannon would do for that. Going by sound is slow, and it only helps with companies."""
    import commands

    before, commands.HOW["quickly"] = commands.HOW["quickly"], not re.search(r"tradingview\.com|finance\.yahoo|sec\.gov", str(old[1]))
    try:
        return commands.would_do(whole)
    finally:
        commands.HOW["quickly"] = before


def same_half(old, new, part):
    """"And dad at 6", after 5 in the afternoon, is in the afternoon too."""
    if not new or old[0] != "reminder" or new[0] != "reminder" or not old[1][1] or not new[1][1] or re.search(r"\d ?[ap]\.?\s?m\b|morning|afternoon|evening|night|noon|today|tomorrow|day\b|in an?\b|minutes?|hours?", part, re.I):
        return new
    was, now = old[1][1], new[1][1]
    later = now + timedelta(hours=12)
    return ("reminder", (new[1][0], later)) if was.hour >= 12 > now.hour and later.date() == was.date() and now < was < later else new


def alike(old, new, sort):
    """True when the new one does the same sort of thing as the old one, about something else."""
    if new and sort == "day" and (old == new == ("app", "Weather") or old[0] == new[0] == "answer"):
        return True  # it's all in there, or Friday is tomorrow
    if new and sort in ("unit", "report"):
        return new[0] == old[0] and (new != old or str(new[1]).startswith(right_now.CALENDAR))  # "when's the Fed meeting?", then "what about CPI?": the same page, and another answer off it
    if new and sort == "media":  # "what about videos?", after pictures
        return new != old and new[0] == "url"
    if new and sort == "thing":  # "and the chart", after the news
        return new != old and new[0] in ("url", "urls", "app", "folder", "media", "list") and "google.com/search" not in str(new[1])
    if not new or new == old or new[0] in ("claude", "look", "ask about", "refuse", "this one", "steps", "leave it", "file"):
        return False
    if new[0] == "url" and old[0] == "url":
        here, there = urlparse(old[1]), urlparse(new[1])
        if sort == "name" and not (here.path.strip("/") or here.query or there.path.strip("/") or there.query):
            return True  # "order from Domino's", then "what about Papa John's?"
        return here.netloc == there.netloc and (here.path == there.path or "google." not in here.netloc)
    if old == ("app", "Weather"):
        return new[0] == "url" and "weather" in new[1].lower()
    if new[0] == "answer" and old[0] == "answer":
        return new[1][0] == old[1][0]
    return new[0] == old[0]


LEADS = re.compile(r"(?P<p>in|on|at|for|of|from|to|by|with|about|near|until|till)\s+(?P<r>\S.*)", re.I)


def heart_of(part):
    """"in Denver" -> ("Denver", "name"). "on Friday" is a day as it is."""
    sort, leads = sort_of(part), LEADS.fullmatch(part)
    if sort == "thing" and re.match(r"the (?-i:[A-Z])", part) and sort_of(part[4:]) == "name":  # "the Hornets"
        return part[4:], "name"
    if sort in ("nth", "report"):
        return re.sub(r"^the ", "", part, flags=re.I), sort
    if sort == "thing" and re.match(r"the ", part, re.I) and sort_of(part[4:]) == "report":  # "the jobs report"
        return part[4:], "report"
    return (leads["r"], sort_of(leads["r"])) if leads and sort != "day" else (part, sort)


TIMELY = re.compile(r"\b(?:weather|forecast|rain\w*|snow\w*|hot|cold|warm|market|open|closed?|games?|play\w*|flights?|fly|hotels?|tee times?|movies?|events?|things to do|reserv\w+|book|concerts?|shows?|traffic|surf|tides?|sunset|sunrise|sun|calendar|meetings?|remind|schedule|temperature|earnings|report\w*|alarm|tickets?)\b", re.I)
PLACED = re.compile(r"\b(?:weather|forecast|rain\w*|snow\w*|hot|cold|temperature|time|restaurants?|hotels?|things to do|movies?|tee times?|golf courses?|events?|traffic|flights?|fly|apartments?|homes?|houses?|concerts?|stores?|shops?|coffee|food|pizza|gas|gyms?|near me|parking|airbnbs?|sunset|sunrise|tides?|surf)\b", re.I)


def candidates(before, part, anywhere=True):
    """The whole sentence with that part in it, for every place it could go. anywhere: a place can be added at the end, "the weather" and then "in Denver"."""
    words, sort, leads = before.split(), sort_of(part), LEADS.fullmatch(part)
    inner, inner_sort = heart_of(part)
    found, same_lead = [], []
    for size in range(min(5, len(words)), 0, -1):
        for start in range(len(words) - size, -1, -1):  # the last one first: "from 187 to 203", "from Denver to Denver"
            old = " ".join(words[start : start + size]).strip(",")
            first = start == 0
            same = sort_of(old, first) == inner_sort and inner_sort != "thing" or bool(full(UNIT, old) and full(UNIT, inner)) or start and not leads and {sort_of(old), inner_sort} == {"name", "person"} and inner.lower() not in outings.CITIES.split("|") and re.fullmatch(r"text|call|email|tell|message|to|and|facetime", words[start - 1], re.I) or {sort_of(old, first), inner_sort} == {"number", "clock"} and start and words[start - 1].lower() in ("at", "for", "by", "to", "until")
            if not same or old.lower() == inner.lower() or inner_sort == "name" and (start and sort_of(words[start - 1], start == 1) == "name" or start + size < len(words) and sort_of(words[start + size]) == "name"):
                continue
            ahead = words[start - 1].lower() if start else ""
            if inner_sort == "name" and inner.islower() and not a_market(old):
                continue  # "crude" goes where "ES" was, and nowhere else
            if sort_of(old, first) != inner_sort and start + size < len(words) and re.match(r"(?:seconds?|minutes?|mins?|hours?|days|weeks|percent|points?|ticks?|dollars|people|nights?)\b", words[start + size], re.I):
                continue  # "9:15" isn't how many minutes
            if leads and inner != part and ahead in ("in", "on", "at", "for", "of", "from", "to", "by", "with", "about", "near", "until", "till") and ahead != leads["p"].lower():
                continue  # "and from Boston" isn't instead of "to Denver"
            fits, lead = inner, re.match(r"(?:for|on) ", old, re.I)
            if inner_sort in ("clock", "number") and re.search(r"\d ?[ap]\.?m\.?$", old, re.I) and not re.search(r"[ap]\.?m\.?$|noon|midnight|clock", inner, re.I):
                fits = nearest(old, inner)
            elif inner_sort == "day" and lead and re.match(rf"(?:{DAYS}|january|february|march|april|may|june|july|august|september|october|november|december|christmas|new year|thanksgiving|easter|halloween)\b", inner, re.I):
                fits = lead[0] + inner
            whole = " ".join(words[:start] + [fits] + words[start + size :])
            found.append(whole)
            if leads and ahead == leads["p"].lower():
                same_lead.append(whole)
    anywhere = anywhere and bool(PLACED.search(before))
    has_a_day = bool(re.search(rf"\b{A_DAY}\b", before, re.I) or TIMELY.search(before))
    found = same_lead or found  # "and of 90" is instead of "of 80", not of "15 percent"
    if inner_sort == "thing":  # "and the chart", "and Notes": only in place of one like it
        head = re.match(r"(?:the|my|some|a|an) ", part, re.I)
        for size in range(1, 4):
            for start in range(1, len(words) - size + 1):
                old = " ".join(words[start : start + size])
                if head and re.match(r"(?:the|my|some|a|an) \S", old, re.I) and len(old.split()) <= 3 and not re.search(r"\b(?:on|in|of|for|to|at|with|from|about|and)\b", old, re.I):
                    found.append(" ".join(words[:start] + [part] + words[start + size :]))
    if sort == "day" and has_a_day or leads and sort != "day" and inner_sort not in ("thing", "day") and (anywhere or inner_sort != "name"):
        found.append(f"{before} {part}")
        if sort == "day" and not re.match(r"(?:on|for|this|next|the|last|today|tonight|tomorrow|yesterday)\b", part, re.I):
            found.append(f"{before} on {part}")
    elif sort == "name" and anywhere and not part.islower():
        found += [f"{before} {ahead} {part}" for ahead in ("in", "for")]
    elif sort == "contracts":  # "and 3 contracts?", after "what's 50 points on ES"
        found.append(f"{before} with {part}")
    return list(dict.fromkeys(found))


def two_parts(before, part):
    """"And dad at 6", after "remind me to call mom at 5"."""
    two = full(r"(?P<one>\S.*?) (?P<two>(?:at|on|in|for|by|this|next|tomorrow|tonight|today)\b.*)", part)
    if not two or sort_of(two["one"]) == "thing" or heart_of(two["two"])[1] == "thing":
        return []
    there = rf"\b(?:at|on|in|for|by) {re.escape(heart_of(two['two'])[0])}\b"  # "and dad at 6", when mom's is at 6 too
    return [whole for half in candidates(before, two["one"]) for whole in ([half] if re.search(there, half, re.I) else candidates(half, two["two"]))][:12]


def instead(old, new):
    """What to do when you're changing the last one, not asking for one more."""
    if old[0] == new[0] == "timer":
        return "steps", [("timers", ("cancel", "<last>")), new]
    if old[0] == new[0] == "reminder" and old[1][1] and new[1][1]:
        return "reminder moved", (*old[1], *new[1])
    if old[0] == new[0] == "answer":
        return new
    if old[0] == new[0] == "price watch" and old[1][0] == new[1][0] == "set":
        return "price watch", ("instead", *new[1][1:])
    return new


THAT_ONE = re.compile(r"(?:(?:and|actually|no|oh|wait|now|please|can you)[\s,]+)*(?:cancel|delete|remove|get rid of|forget|scratch|undo|turn off|take back) (?:that|the|this|my last|the last|my)(?: (?:last|new))?(?: (?P<k>one|reminder|alarm|timer|alert|price alert))(?: (?:please|i just (?:made|set)|you just (?:made|set)))*", re.I)


AT_RANDOM = re.compile(r"\b(?:flip|toss|roll|dice|die|coin|random|pick a number|heads or tails)\b", re.I)


def more_of_it(said, old, before):
    """"And take off the milk", after adding to a list. "And if it drops below 180", after a price alert. "Cancel that reminder"."""
    import commands

    if old[0] in ("timer", "timers") and full(rf"(?:(?:and|now|ok|okay|actually|can you|please)[\s,]+)*(?:add|at|had|give me|put on|take off|take away|subtract) (?:another )?(?:{NUMBER}|an?|half an) (?:more )?(?:seconds?|minutes?|mins?|hours?)(?: more| to (?:it|that))*", said):
        whole = re.sub(r"(?: more| to (?:it|that))+$", "", re.sub(r"\bmore (?=\w+$)|\b(?:and|now|ok|okay|actually|can you|please)[\s,]+", "", re.sub(r"\b(?:give me|put on|at|had)\b", "add", said, count=1, flags=re.I), flags=re.I), flags=re.I) + " to the timer"
        new = tried(whole, old)
        if new and new[0] == "timers":  # "add five minutes"
            return new, whole
    if AT_RANDOM.search(before) and old[0] == "answer" and full(r"(?:(?:and|now|ok|okay|do it|roll|flip|pick|toss)[\s,]+)*(?:it )?(?:again|one more(?: time)?|another(?: one)?|once more)", said):
        return tried(before, old), before
    sum_so_far = old[0] == "answer" and old[1][0] == "say" and full(r"\$?(-?[\d,]+(?:\.\d+)?)", str(old[1][1]))
    then = sum_so_far and full(rf"(?:(?:and|now|then|ok|okay|so)[\s,]+)*(?P<o>times|plus|minus|divided by|multiplied by|add|subtract|over) (?P<n>{NUMBER})", said)
    if then:  # "and divided by 3"
        whole = f"what's {sum_so_far[1].replace(',', '')} {'plus' if then['o'].lower() == 'add' else 'minus' if then['o'].lower() == 'subtract' else then['o']} {then['n']}"
        return tried(whole, old), whole
    if old[0] in ("reminder", "timer", "price watch") and THAT_ONE.fullmatch(said):
        kind = (THAT_ONE.fullmatch(said)["k"] or "one").lower()
        if kind == "alarm" and old[0] == "reminder" and not re.match(r"alarm|wake", str(old[1][0]), re.I):
            return None, ""  # "turn off the alarm" isn't about calling mom
        return (commands.taken_back(old), "") if kind == "one" or kind in {"reminder": "reminder alarm", "timer": "timer", "price watch": "alert price alert"}[old[0]] else (None, "")
    other = full(r"(?:(?:and|also|plus)[\s,]+)*(?:another|one more)(?: one)?(?: reminder| timer| alarm)? (?P<r>(?:at|on|for|in|to|tomorrow|tonight|every)\b.+)", said) if old[0] in ("reminder", "timer") else None
    if other:  # "and another one at 3 to email Katie"
        whole = f"set a timer {other['r']}" if old[0] == "timer" else f"remind me {other['r']}"
        new = tried(whole, old)
        if new and new[0] == old[0]:
            return new, whole
    paper = full(r"(?:(?:and|also|now|then|what about|how about)\s+)+(?:the|my) (?P<f>(?:[\w'-]+ ){0,3}(?:resume|cover letter|essay|paper|notes|transcript|invoice|statement|report|spreadsheet|deck|slides|presentation|pdf|doc|lease|application|budget|form|file|syllabus|homework|assignment|memo|letter|contract|receipt))(?: too| as well)?", said) if old[0] == "file" else None
    if paper:  # "and my cover letter", after "where's my resume"
        return ("file", (paper["f"], old[1][1])), f"find my {paper['f']}"
    off = full(r"(?P<so>(?:(?:and|but|also|then|now|actually|oh|wait)[\s,]+)*)(?:(?:take off|cross (?:off|out)|scratch (?:off|out)) (?:the )?(?P<y>.+?)|(?:take|cross|scratch) (?:the )?(?P<y2>.+?) (?:off|out)|(?:remove|delete|get rid of|scratch) (?:the )?(?P<y3>.+?))", said) if old[0] == "list" and old[1][0] == "add" else None
    gone = off and (off["y"] or off["y2"] or off["y3"])
    if off and (re.search(r"\b(?:lists?|events?|calendar|alarms?|meetings?|reminders?|playlists?|items?|appointments?|contacts?|it|this|that|all)\b", gone, re.I) or off["y3"] and not off["so"] and gone.lower() not in " ".join(map(str, old[1][2])).lower()):
        off = None  # "delete the table" is about something else
    also = full(r"(?:(?:and|or|also)[\s,]+)*(?:(?:let me know|tell me|alert me)[\s,]+)?(?:if|when|once) (?:it|that)(?:'s|s)? (?P<r>.+)", said) if old[0] == "price watch" and old[1][0] == "set" else None
    whole = f"take {gone} off my {old[1][1]} list" if off else f"Let me know if {old[1][2]} {also['r']}" if also else ""
    new = tried(whole, old) if whole else None
    return (new, whole) if new and new[0] == old[0] else (None, "")


def the_trip_thats_up():
    """(how you'd ask for it, what opens it) for directions that are in front of you, whoever got them. None when there aren't any."""
    there = urlparse(controls.FRONT.get("page") or "")
    if "google." not in there.netloc or not there.path.startswith("/maps/dir"):
        return None
    asked, places = parse_qs(there.query), [unquote_plus(part) for part in there.path.split("/")[3:]]
    places = places[: next((at for at, part in enumerate(places) if part.startswith(("@", "data="))), len(places))]
    goal = asked.get("destination", places[-1:] or [""])[0].strip()
    origin = asked.get("origin", places[:1] if len(places) > 1 else [""])[0].strip()
    origin = "" if re.fullmatch(r"-?\d+\.\d+, ?-?\d+\.\d+|(?:your|my) location", origin, re.I) else origin  # from where you are
    more = {"origin": origin, "waypoints": asked.get("waypoints", ["|".join(filter(None, places[1:-1]))])[0], **{name: asked.get(name, [""])[0] for name in ("travelmode", "avoid", "destination_place_id")}}
    return (f"directions to {goal}", ("url", "https://www.google.com/maps/dir/?" + urlencode({"api": 1, "destination": goal, **{name: value for name, value in more.items() if value}}))) if goal else None


def the_search_thats_up():
    """The same for a search on YouTube or in a store, when you typed it yourself."""
    import shopping

    page = controls.FRONT.get("page") or ""
    there = urlparse(page)
    if there.netloc.endswith("youtube.com") and there.path == "/results":
        words = parse_qs(there.query).get("search_query", [""])[0]
        return (f"search YouTube for {words}", ("url", page)) if words else None
    if "google." in there.netloc and there.path.startswith("/maps/search"):
        words = parse_qs(there.query).get("query", [unquote_plus((there.path.split("/") + [""] * 4)[3])])[0]
        return (f"find {words}", ("url", "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": words}))) if words else None
    store, words = shopping.last_search(page) or ("", "")
    return (f"search {store} for {words}", ("url", page)) if store and words else None


def what_it_looks_for(address):
    """(where, what) for a page of results or a trip: ("youtube.com", "golf tips"). None for any other page."""
    import shopping

    there, asked = urlparse(address), parse_qs(urlparse(address).query)
    site = there.netloc.lower().replace("www.", "")
    if "google." in site and there.path.startswith("/maps/dir"):
        return "a trip", ""  # Google puts the whole address in, so two ways of writing one place would look like two places
    if "google." in site and there.path.startswith("/maps/search"):
        words = asked.get("query", [unquote_plus((there.path.split("/") + [""] * 4)[3])])[0]
    elif "google." in site and there.path == "/search":
        words = asked.get("q", [""])[0]
    elif site.endswith("youtube.com") and there.path == "/results":
        words = asked.get("search_query", [""])[0]
    else:
        words = (shopping.last_search(address) or ("", ""))[1]
    return (site + ("/maps" if "/maps/" in there.path else ""), re.sub(r"\W+", " ", words.lower()).strip()) if words else None


def went_elsewhere():
    """True when the page in front of you isn't the one the last thing was about: you've clicked your way to another tab since."""
    page = controls.FRONT.get("page") or ""
    if not BEFORE or not page.startswith("http"):
        return False
    if BEFORE.get("page"):  # that one was only taken from the page that was up
        return BEFORE["page"] != page
    action = BEFORE.get("action")
    if not action or action[0] != "url" or time.time() - BEFORE["time"] < 4:  # a page takes a moment to come up
        return False
    opened, up = what_it_looks_for(str(action[1])), what_it_looks_for(page)
    return opened != up if up else urlparse(str(action[1])).netloc.replace("www.", "") != urlparse(page).netloc.replace("www.", "")


def the_map_thats_up():
    """Directions or a search that's still on the screen counts as the last thing you asked for, however long ago that was and whoever made it."""
    if went_elsewhere():
        BEFORE.clear()
    if BEFORE and time.time() - BEFORE["time"] <= RECENT:
        return
    there = urlparse(controls.FRONT.get("page") or "")
    looked_up = parse_qs(there.query) if re.search(r"(?:^|\.)google\.\w+$", there.netloc) and there.path == "/search" else {}
    asked = looked_up["q"][0] if looked_up.get("q") and not {"tbm", "udm"} & set(looked_up) else ""
    up = (f"search for {asked}", ("url", "https://www.google.com/search?" + urlencode({"q": asked}))) if asked else the_trip_thats_up() or the_search_thats_up()
    if up:
        BEFORE.clear()
        BEFORE.update(time=time.time(), text=up[0], action=up[1], page=controls.FRONT["page"])


def a_trip(action):
    return bool(action) and action[0] == "url" and "/maps/dir" in str(action[1])


def on_the_way(text):
    """"What about by train?" after directions. Asked first, because on its own it sounds like tickets."""
    the_map_thats_up()
    asked, action = (BEFORE["text"], BEFORE["action"]) if BEFORE and time.time() - BEFORE["time"] <= RECENT and a_trip(BEFORE["action"]) else the_trip_thats_up() or ("", None)
    if not action:
        return None
    new, whole = about_the_trip(re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!"), action, asked)
    if new:
        MADE[text] = whole
    return new


WHAT_FOR = re.compile(
    r"(?:(?:and|oh|ok|okay|yeah|um+|so|now)[\s,]+)*(?:(?:it's|it is|that's|that is|this is|that one's|it should be|make it|make that|remind me)\s+)?"
    r"(?:(?:to|for|about)|(?:call|name|title|label)(?: (?:it|that|this))|called|named|titled|(?:make it |have it |it should )?say(?:ing)?)\s+(?P<x>\S.*)", re.I)


def what_for(text):
    """"To call Katie", right after a reminder that only had a time, or none at all."""
    old, said = BEFORE and BEFORE.get("action"), re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!")
    if not old or time.time() - BEFORE["time"] > 40 or not 2 <= len(said.split()) <= 16:
        return None
    if old == ("answer", ("say", controls.WHAT_FOR)):
        whole = f"remind me {re.sub('^remind me ', '', said, flags=re.I)}"
        new = re.match(r"(?:remind me )?(?:to|at|for|about|in|on|by|tomorrow|tonight|today|next|this)\b", said, re.I) and controls.reminders(whole)
        if new:
            MADE[text] = whole
        return new or None
    import everyday

    if old[0] == "reminder" and old[1][1] and everyday.ON_THE_CALENDAR_TOO.fullmatch(said):
        return everyday.on_the_calendar_too(*old[1])
    match = WHAT_FOR.fullmatch(said) if old[0] == "reminder" and old[1][0] == "Reminder" else None
    part = match["x"].strip(" ,") if match else ""
    if not part or sort_of(part) in ("clock", "day", "number", "length", "nth", "range", "sum", "percent", "money"):
        return None
    MADE[text] = f"{BEFORE['text'].rstrip(' .?!')} {'to' if re.search(r'^(?:.* )?to$', said[: match.start('x')].strip(), re.I) else 'about'} {part}"
    return "reminder moved", (*old[1], part[:1].upper() + part[1:], old[1][1])


def about_the_trip(said, old, before):
    """"What about walking?" after directions, "coming back Monday" after a flight."""
    if old[0] != "url" or "google." not in urlparse(old[1]).netloc:
        return None, ""
    way = full(r"(?:(?:and|or|but|ok|okay|make it|what about|how about|what if i(?:'m| am)?|if i(?:'m| am)?|how long(?: is it)?(?: if i(?:'m| am)?)?|show me|give me)[\s,]+)*(?P<x>.+?)(?: directions| there| instead)*", said)
    if "/maps/dir" in old[1] and way:
        mode = next((mode for mode, words in MODES if full(words, way["x"])), None)
        if mode:
            return ("url", re.sub(r"&travelmode=\w+", "", old[1]) + f"&travelmode={mode}"), before
    trip = MORE_ABOUT_THE_TRIP.fullmatch(said) if "/travel/" in old[1] else None
    if trip:
        whole = f"{before} {trip['x']}" if before else ""
        new = tried(whole, old) if before else None
        if alike(old, new, "trip"):
            return new, whole
        if "/travel/search" in old[1] or not before and not re.search(r"\d", trip["x"]):  # hotels take it as it is
            having = "with " if re.search(rf"\bwith {re.escape(trip['x'])}", said, re.I) else ""
            return ("url", old[1] + "+" + quote_plus(having + trip["x"])), f"{before} {having}{trip['x']}" if before else ""
    return None, ""


def in_its_slot(said, old, before):
    """"And eggs", after "add milk to my grocery list". "What about putting?", after "search YouTube for golf tips"."""
    match = re.fullmatch(r"(?:(?:ok|okay|now|so|cool)[\s,.]+)*(?:(?:and )?(?:what|how) about|and(?: (?:also|then|now))?|also|or|plus)\s+(?P<x>\S.*?)(?:[\s,]+(?:too|as well|please|instead|now))*", said, re.I)
    part = match["x"].strip(" ,") if match else ""
    if not part or len(part.split()) > 5 or NOT_A_PART.match(part) or sort_of(part) != "name" and (A_CLAUSE.search(part) or re.search(r"\b(?:at|by|on|for) \d", part)) or LEADS.fullmatch(part) or sort_of(part) not in ("thing", "name") or (ITS_OWN.search(part) or re.match(r"(?:my|your|our|their) ", part, re.I)) and not re.match(r"(?:open|launch|quit|hide|add|put)\b", before, re.I) or ITS_OWN.search(part) and old[0] == "list" or controls.CLAUDE_APP.search(controls.FRONT["app"]):
        return None, ""
    if re.search(r"\b(?:golf|swing|putt\w*|wedges?|driver|chipping|short game)\b", before, re.I):
        part = re.sub(r"\b(?:pudding|putty|puttin)\b", "putting", part, flags=re.I)
    for form in SLOTS:
        filled = form.fullmatch(before)
        if not filled or re.match(r"(?:the|my|your|our) ", part, re.I) and not re.search(r"\babout\b", said[: match.start("x")], re.I) and not re.match(r"(?:open|launch|quit|hide|add|put)\b", before, re.I):
            continue  # "also the logo" is about something else
        if re.match(r" in \w", filled["b"], re.I) and sort_of(part) == "name" and len(part.split()) == 1:
            continue  # "what about French?", after "how do you say thank you in Spanish"
        looked_up = form is SLOTS[-1]
        if form is SLOTS[-2]:
            new = tried(f"{filled['a']}{part}", old) if old[0] == "url" and not urlparse(old[1]).path.strip("/") and not urlparse(old[1]).query else None
            if new and new != old and new[0] == "url" and not urlparse(new[1]).query:
                return new, f"{filled['a']}{part}"
            continue
        if looked_up and sort_of(part) != "name" and not re.search(r"\babout\b", said[: match.start("x")], re.I):
            continue
        whole = f"{filled['a']}{part}{filled['b']}"
        new = tried(whole, old)
        if looked_up and new and new[0] == "url" and new != old:
            return new, whole
        same = bool(new) and (new != old or new[0] == "answer") and (new[0] == old[0] or {new[0], old[0]} <= {"url", "app", "folder", "settings", "steps"} and re.match(r"(?:open|launch)", before, re.I)) and (new[0] not in ("steps", "claude", "this one") or new[0] == "steps" and re.match(r"(?:open|launch)", before, re.I) and all(step[0] in ("app", "url", "folder") for step in new[1]))
        if same and (new[0] != "url" or not old[1] or urlparse(new[1]).netloc == urlparse(old[1]).netloc or re.match(r"(?:open|launch)", before, re.I) and "google.com/search" not in new[1]):
            return new, whole
    return None, ""


def on(text):
    """What to do for "what about London?" or "get me directions there", or None."""
    import commands

    the_map_thats_up()
    if not BEFORE or time.time() - BEFORE["time"] > (45 if controls.CLAUDE_APP.search(controls.FRONT["app"]) else RECENT) or not BEFORE["action"] or BEFORE["action"][0] == "steps":
        return None
    said = re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!")
    if not 1 <= len(said.split()) <= 14:
        return None
    old, before = BEFORE["action"], BEFORE["text"]
    kept, BEFORE["busy"] = BEFORE.pop("busy", False), True  # working one out never leads to working out another
    if kept:
        return None
    try:
        new, whole = about_the_trip(said, old, before)
        if new:
            if whole:
                MADE[text] = whole
            return new
        if not before:
            return None
        slot = more_of_it(said, old, before)
        slot = slot if slot[0] else in_its_slot(said, old, before)
        if slot[0]:
            MADE[text] = slot[1]
            return slot[0]
        change, more, just = INSTEAD.fullmatch(said), MORE.fullmatch(said), JUST_THAT.fullmatch(said)
        for match in (change, more, just):
            part = match and match["x"].strip(" ,")
            if part and old[0] == "text":  # "and tell dad"
                part = re.sub(r"^(?:text|tell|message|send (?:it|that|the same(?: thing)?) to) (?=\S)", "", part, flags=re.I)
            if not part or len(part.split()) > 6 or NOT_A_PART.match(part) and sort_of(part) != "day":
                continue
            if match is change and sort_of(part) == "thing" and not re.search(r"\b(?:make|change|switch|move|set|push|bump) (?:it|that|this)\b", said, re.I):
                continue  # "do my tires need air"
            both = two_parts(before, part)
            if not both and (match is just and sort_of(part) in ("thing", "name") or match is more and sort_of(part) == "thing" and not re.match(r"(?:the|my|in|on|at|for|of|from|to|by|with|near|until|till) \S", part, re.I) or sort_of(part) == "thing" and commands.COMMAND_WORDS.match(part)):
                continue
            for whole in both or candidates(before, part, old[0] in ("url", "answer", "app")):
                new = same_half(old, tried(whole, old), part)
                if alike(old, new, "two" if both else heart_of(part)[1]):
                    MADE[text] = whole
                    return new if match is more else instead(old, new)
        return pointing_back(text, said, before, old)
    finally:
        BEFORE.pop("busy", None)


def over_there(text, before=None, old=None):
    """"Find me a hotel there", after flights to Denver. On its own that would be a hotel near you. before, old: what was said before it and what that did, when it's not the last thing you asked."""
    said = re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!")
    if before is None and BEFORE and BEFORE.get("action") and time.time() - BEFORE["time"] < RECENT:
        before, old = BEFORE.get("text"), BEFORE["action"]
    if not before or not old or old[0] not in ("url", "urls", "app") or BEFORE.get("busy") or not ABOUT_THERE.fullmatch(said) or not OVER_THERE.search(said) or re.search(r"\b(?:around|near|by|close to|over) there\b", said, re.I):
        return None
    BEFORE["busy"] = True
    try:
        return pointing_back(text, said, before, old)
    finally:
        BEFORE.pop("busy", None)


def pointing_back(text, said, before, old):
    """"What's the weather there?" after a flight to Denver, "when do they play next?" after the Panthers."""
    there, them, person = ABOUT_THERE.fullmatch(said), ABOUT_THEM.fullmatch(said), ABOUT_A_PERSON.fullmatch(said)
    if not (there or them or person) or len(said.split()) > 12:
        return None
    which = next(group for group in ("w", "w2", "w3", "w4", "w5") if them[group]) if them and not there else "w"
    words = before.split()
    names = []
    for size in range(4, 0, -1):
        for start in range(1 if size < len(words) else 0, len(words) - size + 1):
            name = " ".join(words[start : start + size]).strip(",")
            if sort_of(name, start == 0) in ("name", "person") and not any(name in longer for longer in names) and not full(r"january|february|march|april|may|june|july|august|september|october|november|december", name):
                names.append(name)
    way = there and re.search(r"\bfrom (?:the )?[A-Z][\w.' ]+? to (?P<b>[A-Z][\w.']+(?: [A-Z][\w.']+)*)", before)
    names = [way["b"]] if way and len(names) > 1 else names  # "flights from Denver to Dallas": there is Dallas
    if len(names) != 1 or person and not (old[0] in ("text", "call", "email", "email to") or old[0] == "url" and "mail.google" in old[1]):
        return None
    name, match = re.sub(r"'s?$", "", names[0]), there or them or person
    begin, end = match.span(which)
    word = match[which].lower()
    if word.endswith("there"):
        ways = [f"in {name}", f"to {name}", name]
    elif word in ("its", "their", "his", "her") and not person:
        ways = [f"{name}'s"]
    elif word == "they":
        ways = [f"the {name}"] if re.search(r"s$", name) else [name]
    else:
        ways = [name]
    for way in ways:
        ahead = said[:begin]
        if which == "w4" or which == "w5" and not re.search(r"\b(?:show|pull|get|open|find|bring)\b", ahead, re.I):
            ahead = "pull up " + re.sub(rf"^{SO}(?:(?:what|how) about )?", "", ahead, flags=re.I)
        if word == "they" and not way.startswith("the "):  # "when does Clemson play next"
            ahead = re.sub(r"\bdo $", "does ", re.sub(r"\bare $", "is ", ahead, flags=re.I), flags=re.I)
        if word.endswith("there"):
            ahead = re.sub(r"\b(?:over|in|to|near|around|down|up|out) $", "", ahead, flags=re.I) if way != name else ahead
        whole = re.sub(r"\s+", " ", ahead + way + said[end:])
        new = tried(whole, old)
        if new and new[0] not in ("claude", "look", "ask about", "this one", "steps", "file", "close", "click") and not (new[0] == "url" and re.search(r"google\.com/search\?q=", new[1]) and not re.search(r"weather|score|schedule|next|hours|game|play|win|won|website|menu|linkedin|record|roster|tee\+times|things\+to|events|restaurants|movies|golf|traffic|reserv|homes|apartments|concerts|sunset|sunrise", new[1], re.I)):
            MADE[text] = whole
            return new
    return None
