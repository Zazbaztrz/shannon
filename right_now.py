"""Questions with an answer that's live: the weather, a score, when the market closes, when a company reports.

Claude could look these up, and it takes a while. The page is there in a second and it's always current. When the market opens and
closes, Shannon knows by itself: the holidays are the New York Stock Exchange's own list, https://www.nyse.com/trade/hours-calendars.
"""

import re
from datetime import date, datetime, timedelta
from urllib.parse import urlencode

import econ

import controls

DAYS = r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
WHEN = rf"(?:right now|now|currently|today|tonight|tomorrow(?: (?:night|morning|afternoon|evening))?|yesterday|last night|this (?:week|weekend|morning|afternoon|evening|month)|next (?:week|weekend|month|winter|spring|summer|fall)|next|(?:on |this |next |last )?{DAYS}(?: (?:night|morning|afternoon|evening))?|at the moment|later(?: today| tonight)?|so far|again|for (?:today|tomorrow|tonight|the week|the weekend|this week|{DAYS})|over the weekend|(?:at|around|by) (?:noon|midnight|\d{{1,2}}(?::\d\d)?(?: ?[ap]\.?m\.?)?|(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(?: (?:thirty|fifteen))?(?: ?[ap]\.?m\.?| o'?clock)?)|in the (?:morning|afternoon|evening)|in the forecast)"
ASK = r"(?:(?:hey|so|and|ok|okay|can you|could you|do you know|tell me|let me know|i need to know|i want to know|check|find out|see)[\s,]+)*"


def full(pattern, text):
    return re.fullmatch(pattern, text, re.I)


def google(words):
    return "url", "https://www.google.com/search?" + urlencode({"q": " ".join(words.split())})


# ---------------------------------------------------------------- the weather, the sun and the tide

SKY = r"(?:weather(?: conditions?)?|forecast|weather (?:forecast|report)|(?:seven|ten|7|10)[\s-]day(?: forecast)?|hourly forecast|temperature|temp|temps|radar|weather radar|uv index|humidity|wind(?: speed)?|air quality|chance of (?:rain|snow|storms?)|heat index|wind ?chill)"
FEELS = r"(?:hot|cold|warm|cool|chilly|windy|sunny|cloudy|humid|nice|rainy|snowy|icy|foggy|stormy|freezing|muggy|breezy|wet|dry|hott?er|colder|warmer|cooler|chillier|overcast|mild|temperate)"
KIND = rf"(?:rain|snow|storm|thunderstorm|snowstorm|hail|sleet|be {FEELS}|get {FEELS}|freeze|clear up)(?:ing|y)?"
IN_THE_SKY = r"(?:rain|snow|(?:snow|rain|ice |hail)?storms?|snow ?fall|rain ?fall|thunder(?:storms?)?|lightning|fog|hail|sleet|ice|wind|blizzards?|tornado(?:s|es)?|hurricanes?|tropical storms?|flood(?:ing|s)?|heat ?waves?|cold fronts?|frost|clouds?|sun(?:shine)?|showers?)"
A_DATE = r"(?:(?:on |by |starting |beginning )?(?:the )?(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec|january|february|march|april|june|july|august|september|october|november|december)\.? (?:the )?\d{1,2}(?:st|nd|rd|th)?|(?:in |for )?(?:(?:an?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|a few|a couple(?: of)?|\d+) (?:seconds?|minutes?|hours?|days?|weeks?)|half an hour)(?: from(?: now)?)?|(?:at|around|by|after|before) \d{1,2}(?::\d\d)? ?(?:o'?clock|hundred hours|am|pm)|(?:this |next |last |in |for |during )?(?:january|february|march|april|may|june|july|august|september|october|november|december|winter|spring|summer|fall)|(?:on |by )?\d{1,2}/\d{1,2}(?:/\d{2,4})?|next (?:month|year)|all (?:day|week|weekend)|(?:on |for )?(?:christmas(?: eve| day)?|new year'?s(?: eve| day)?|thanksgiving|halloween|easter|the fourth(?: of july)?|labor day|memorial day)|at night|overnight|(?:at|around|by) (?:sunrise|sunset|dawn|dusk|noon|midnight))"
CLOSE_BY = r"(?:(?:(?:at|in|for|near|around|nearby|close to|close by) )?(?:my|our) (?:current )?(?:location|area|city|town|neighborhood|position|spot|place)|(?:(?:right|around|near|for|close by|over) )?here|near(?: ?by| me)|around me|in my area|for (?:me|us)|where i am|at my (?:house|place)|locally)"
OUTSIDE = rf"(?:outside|out(?: there| here)?|today|tonight|tomorrow|right now|now|{CLOSE_BY}|{A_DATE})"
PLACE = r"(?:(?:down |up |out |over )?(?:in|for|at|near|around|on(?= (?-i:[A-Z][a-z]+)\b(?<!day)(?<!January)(?<!February)(?<!March)(?<!April)(?<!May)(?<!June)(?<!July)(?<!August)(?<!September)(?<!October)(?<!November)(?<!December)(?<!Christmas)(?<!Thanksgiving)(?<!Halloween)(?<!Easter)(?<!Mars)(?<!Venus)(?<!Jupiter)(?<!Saturn)(?<!Earth))) (?P<p>(?!(?:the (?:next|morning|afternoon|evening|car|house|room|model|water|pool|oven|forecast|day)|a|my|this|that|here|celsius|fahrenheit|general|noon|midnight|(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(?: (?:thirty|fifteen))?(?= ?[ap]\.?m| o'?clock| today| tonight| tomorrow|$)|(?:an?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|half|a few|a couple(?: of)?) (?:an )?(?:seconds?|hours?|days?|weeks?|minutes?))\b)[a-z][\w .,'-]{1,48}?))"
SPOT = r"(?:(?:the|my|our|this|that) )?(?:(?:[\w']+ ){0,2}(?:beach|lake|river|pool|park|game|match|tournament|wedding|party|event|concert|festival|course|golf course|driving range|field|stadium|office|school|campus|work|church|house|airport|race|parade|barbecue|cookout|picnic|ceremony|funeral|practice|game day))"  # where you'll be, and the Mac doesn't know where that is
CERTAIN = r"(?:rain|snow|(?:snow|rain|ice |hail)?storms?|snow ?fall|rain ?fall|thunder(?:storms?)?|hail|sleet|blizzards?|tornado(?:s|es)?|hurricanes?|tropical storms?|showers?)"  # it can't be anything but the weather


STATES = r"alabama|alaska|arizona|arkansas|california|colorado|connecticut|delaware|florida|georgia|hawaii|idaho|illinois|indiana|iowa|kansas|kentucky|louisiana|maine|maryland|massachusetts|michigan|minnesota|mississippi|missouri|montana|nebraska|nevada|new hampshire|new jersey|new mexico|new york|north carolina|north dakota|ohio|oklahoma|oregon|pennsylvania|rhode island|south carolina|south dakota|tennessee|texas|utah|vermont|virginia|washington|west virginia|wisconsin|wyoming"
SOMEWHERE = rf"(?:{STATES}|new york(?: city)?|nyc|los angeles|san francisco|san diego|san jose|sacramento|oakland|las vegas|vegas|phoenix|seattle|portland|denver|dallas|houston|austin|san antonio|chicago|detroit|boston|philadelphia|philly|washington dc|dc|baltimore|atlanta|miami|orlando|tampa|jacksonville|nashville|memphis|new orleans|charlotte|raleigh|asheville|charleston|savannah|columbia|greenville|myrtle beach|hilton head|cleveland|columbus|cincinnati|pittsburgh|buffalo|minneapolis|milwaukee|indianapolis|kansas city|st\.? louis|salt lake city|honolulu|anchorage|london|paris|toronto|vancouver|mexico city|cancun|sydney|berlin|rome|tokyo|dubai)"


def weather(text):
    """("app", "Weather") for where you are, and a page for anywhere else."""
    text = re.sub(r"^((?:tell me|let me know|see|check|find out|i (?:need|want) to (?:know|see)|do you know|can you tell me)) (?:if|whether|when) (it|there)(?:'s| is|'ll| will| would| is going to| might)(?: be)? (?=\S)", lambda m: f"will {m[2]} be " if m[2].lower() == "there" else "will it ", text, flags=re.I)  # "tell me if it'll rain"
    text = re.sub(rf"^will it (?={FEELS}\b)", "will it be ", text, flags=re.I)
    how_out = re.match(rf"^(?:what|how)(?:'s|s| is| will) it (?:(?:going to|gonna|supposed to) (?:be |look |feel )?|be |look(?:ing)? |feel(?:ing)? )*(?:like )?(?P<o>(?:out(?:side)?(?: there)?)?)\s*(?=$|{WHEN}|{A_DATE})", text, re.I)
    if how_out and (how_out["o"] or re.search(r"\blike\b", how_out[0], re.I) and how_out.end() < len(text)):  # "what's it gonna be like out tomorrow morning?"
        text = f"what's the weather {text[how_out.end():]}".strip()
    text = re.sub(rf"^(how (?:much )?{FEELS} is it) getting\b", r"\1 going to get", text, flags=re.I)
    if re.search(rf"\b(?:{IN_THE_SKY}|{FEELS}|{KIND})\b", text, re.I):  # "is there wind in the forecast for Denver?", "is the forecast stormy?"
        text = re.sub(r" (?:in|on) the (?:weather )?forecast\b", "", text, flags=re.I)
        text = re.sub(rf"\bforecast for {FEELS} weather\b", "forecast", text, flags=re.I)
        text = re.sub(rf"^(?:is|does) the (?:weather |local )?forecast (?:look(?:ing)? |going to be |supposed to be |expected to be |still )*(?={FEELS}\b)", "will it be ", text, flags=re.I)
        text = re.sub(rf"^(?:is|does) the (?:weather |local )?forecast (?:call(?:ing)? for|say(?:ing)?|show(?:ing)?|predict(?:ing)?) (?=(?:any |a |some |more |heavy )?{IN_THE_SKY}\b)", "will there be ", text, flags=re.I)
        text = re.sub(r"^((?:is|will) there(?: be| going to be)?) (?:any|an?|the|much)?(?: (?:good|big|small|slight|real|high|low))? ?(?:chance|risk|possibility|threat|sign)s? of ", r"\1 any ", text, flags=re.I)
    text = re.sub(rf"^(?:is|does) the (?:weather |local )?forecast (?:look(?:ing)? )?(?:any )?(?:good|bad|clear|great|okay|ok|better|worse)(?: for)?(?= (?:{WHEN}|{A_DATE})$)", "will it be nice", text, flags=re.I)
    text = re.sub(r"^(?:is|was) it (?:forecast(?:ed)?|expected|predicted|supposed|likely) to\b", "will it", text, flags=re.I)
    text = re.sub(r"^will (?:the |this )?(?:weather|temperature|temps?)\b(?: conditions)?", "will it", text, flags=re.I)
    named = full(rf"{ASK}(?:(?:what(?:'s|s| is)|how(?:'s|s| is)|give me|show me|get me|pull up|check|i need)(?: the)? )?(?P<n>{SOMEWHERE})(?:'s)? (?:weather|forecast|weather (?:forecast|report)|temperature)(?: (?:looking|like|doing))*(?P<w>(?: (?:{WHEN}|{A_DATE}))*)", text)
    if named:  # "what's the Denver forecast?"
        return google(f"weather in {named['n']}{named['w']}")
    text = re.sub(r"\b(?:in |just )?(?:not (?:too )?far (?:away )?from|close[- ]?by(?: to)?|close to|outside of|neighboring) (?=(?-i:[A-Z]))", "near ", text)
    match = (
        full(rf"{ASK}(?:(?:what(?:'s|s| is| will| does| are)|how(?:'s|s| is| will)|give me|show me|get me|get|pull up|bring up|look up|check|i need|i want|need|can i (?:get|have|see))(?: me)? )?(?:the |today's |tomorrow's |tonight's |this week's |current |local )*{SKY}(?: (?:be|look|looks|looking|like|going to be|gonna be|is|outside|doing))*(?: (?:{WHEN}|{A_DATE}|{CLOSE_BY}))*(?: {PLACE})?(?: (?:{WHEN}|outside|out|like|{CLOSE_BY}|{A_DATE}))*", text)
        or full(rf"{ASK}(?:is it|will it|is there|does it look like it(?:'s| is|'ll| will)?|is it supposed to|when(?:'s| is) it|when will it|what time will it|how much is it)(?: (?:going to|gonna|supposed to|still|even|ever|be|start|stop))* ?(?:{KIND})(?: (?:{OUTSIDE}|{WHEN}))*(?: {PLACE})?(?: (?:{OUTSIDE}|{WHEN}))*", text)
        or full(rf"{ASK}(?:is it|how) (?:really |still |too |that )?(?:{FEELS}|raining|snowing|storming|hailing)(?: (?:is it|will it be|does it get|is it going to be|is it gonna be))?(?=.* (?:{OUTSIDE}|{WHEN}|in|at)\b)(?: (?:{OUTSIDE}|{WHEN}))*(?: {PLACE})?(?: (?:{OUTSIDE}|{WHEN}))*", text)
        or full(rf"{ASK}(?:do i need|should i (?:bring|take|wear|grab|get)|will i need|do we need) (?:an umbrella|a (?:jacket|coat|sweater|hoodie|raincoat)|sunscreen|shorts)(?: (?:{OUTSIDE}|{WHEN}))*(?P<p>)", text)
    )
    if not match:
        match = (
            full(rf"{ASK}what (?:kind|sort|type) of weather (?:is|are|will|should|do|does|can)(?: (?:it|we|i|there|be|have|having|getting|get|expect|forecast(?:ed)?|expected|going to|gonna|supposed to))*(?: (?:{OUTSIDE}|{WHEN}))*(?: {PLACE})?(?: (?:{OUTSIDE}|{WHEN}))*", text)
            or full(rf"{ASK}how much (?:rain|snow|ice|wind|humidity|rain ?fall|snow ?fall|sun|sunshine)(?: (?:is|are|will|there|it|we|they|you|be|do|does|did|getting|get|going to|gonna|supposed to|expected|expecting|forecast(?:ed)?|have))*(?: (?:{OUTSIDE}|{WHEN}))*(?: {PLACE})?(?: (?:{OUTSIDE}|{WHEN}))*", text)
        or full(rf"{ASK}(?:is|are|will|was)(?: there| we)?(?: (?:be|going to be|gonna be|supposed to be|get|have|expecting|any|a|an|some|heavy|bad|big|much|more))* {IN_THE_SKY}(?: (?:coming|forecast(?:ed)?|expected|warnings?|watch|in the forecast))*(?: (?:{OUTSIDE}|{WHEN}))*(?: {PLACE})?(?: (?:{OUTSIDE}|{WHEN}))*", text)
            or full(rf"{ASK}how (?:much )?{FEELS} (?:will|is|does|did|would)(?: (?:it|this))?(?: (?:be|get|going to (?:be|get)|gonna (?:be|get)|supposed to (?:be|get)))*(?: (?:{OUTSIDE}|{WHEN}))*(?: {PLACE})?(?: (?:{OUTSIDE}|{WHEN}))*", text)
        )
        if match and match["p"] and not re.match(r"(?:the )?(?-i:[A-Z])", match["p"]) and not (re.search(rf"\b{CERTAIN}\b", text, re.I) and (full(SPOT, match["p"]) or re.search(rf"\b(?:in|at|near|around) {re.escape(match['p'])}", text, re.I) and len(match["p"].split()) <= 3 and not re.match(r"(?:the|my|our|your|his|her|their|this|that|these|those|an?|some|any)\b", match["p"], re.I))):
            return None  # "is there ice in the fridge?"
    if not match or full(r"(?:temperature|temp|temps|humidity|wind|radar|forecast)", text):
        return None
    where = (match["p"] or "").strip(" ,.")
    if where and re.search(r"\b(?:sales|revenue|earnings|markets?|stocks?|bonds?|economy|budget|model|kelvin|degrees|oven|room|gpu|cpu)\b", where, re.I):
        return None
    if full(r"(?:this |next )?(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day|tomorrow|the)? ?(?:morning|afternoon|evening|night)", where):  # "the forecast for Saturday morning"
        return "app", "Weather"
    if where and full(SPOT, where) and not re.search(r"(?-i:[A-Z])", re.sub(r"^The ", "", where)):  # "will it rain at the beach tomorrow?"
        return "app", "Weather"
    if where:
        when = re.search(rf"\b(?:{WHEN})\b", text[match.end("p"):] or text[: match.start("p")], re.I)
        return google(f"weather in {where}" + (f" {when.group()}" if when else ""))
    if re.search(r"\b(?:air quality|pollen)\b", text, re.I):
        return google("air quality near me")
    return "app", "Weather"


SUN = {"sunset": "sunset", "sun set": "sunset", "sun go down": "sunset", "sun goes down": "sunset", "sun down": "sunset", "get dark": "sunset", "dark": "sunset", "sunrise": "sunrise", "sun rise": "sunrise", "sun come up": "sunrise", "sun comes up": "sunrise", "sun up": "sunrise", "get light": "sunrise",
       "high tide": "high tide", "low tide": "low tide", "tide": "tide chart", "tides": "tide chart", "tide chart": "tide chart", "full moon": "next full moon", "golden hour": "golden hour"}


def sun_and_tide(text):
    match = full(rf"{ASK}(?:(?:what(?:'s| is| are)|how(?:'s| is| are)|check|show me|pull up|get me|look up) (?:the )(?:surf|waves|swell)(?: (?:report|forecast|conditions|like|looking|doing|good|size|height))*|(?:(?:what(?:'s| is)|check|show me|pull up|get me|look up) )?(?:the |a |my )?(?:surf|wave|swell) (?:report|forecast|conditions))(?: (?:{WHEN}|here|right now))*(?: {PLACE})?(?: (?:{WHEN}|here|right now))*", text)
    if match:
        return google(f"surf report {'in ' + match['p'].strip(' ,.') if match['p'] else 'near me'}")
    match = full(rf"{ASK}(?:(?:when|what time)(?:'s|s| is| are| does| do| will)?|how long (?:until|till|before)|show me|pull up|check|what(?:'s| is| are))(?: (?:the|it|is|next|today's|tonight's|tomorrow's|be))* (?P<w>{'|'.join(sorted(SUN, key=len, reverse=True))})(?: (?:{WHEN}|here|outside))*(?: {PLACE})?(?: (?:{WHEN}|here))*", text)
    if not match:
        return None
    where, when = (match["p"] or "").strip(" ,."), re.search(rf"\btomorrow\b|\b{DAYS}\b", text, re.I)
    what = SUN[match["w"].lower()]
    return google(f"{what}{' times' if what.endswith('tide') else ' time' if what in ('sunset', 'sunrise', 'golden hour') else ''} {f'in {where}' if where else 'near me' if 'tide' in what else ''}{' ' + when.group() if when else ' today' if what in ('sunset', 'sunrise') else ''}")


# ---------------------------------------------------------------- scores and games

TEAMS = """49ers|bears|bengals|bills|broncos|browns|buccaneers|bucs|cardinals|chargers|chiefs|colts|commanders|cowboys|dolphins|eagles|falcons|giants|jaguars|jags|jets|lions|packers|panthers|patriots|pats|raiders|rams|ravens|saints|seahawks|steelers|texans|titans|vikings|niners
76ers|sixers|bucks|bulls|cavaliers|cavs|celtics|clippers|grizzlies|hawks|heat|hornets|jazz|kings|knicks|lakers|magic|mavericks|mavs|nets|nuggets|pacers|pelicans|pistons|raptors|rockets|spurs|suns|thunder|timberwolves|wolves|trail blazers|blazers|warriors|wizards
angels|astros|athletics|blue jays|braves|brewers|cubs|diamondbacks|dodgers|guardians|mariners|marlins|mets|nationals|nats|orioles|padres|phillies|pirates|rangers|rays|red sox|reds|rockies|royals|tigers|twins|white sox|yankees
avalanche|blackhawks|blue jackets|blues|bruins|canadiens|canucks|capitals|caps|coyotes|devils|ducks|flames|flyers|golden knights|hurricanes|canes|islanders|kraken|lightning|maple leafs|oilers|penguins|pens|predators|preds|red wings|sabres|senators|sharks|stars|wild
clemson|gamecocks|south carolina|usc|citadel|college of charleston|coastal carolina|georgia bulldogs|bulldogs|crimson tide|alabama|bama|auburn|lsu|ole miss|florida gators|gators|florida state|seminoles|fsu|miami hurricanes|tennessee|volunteers|vols|kentucky|wildcats|vanderbilt|arkansas|razorbacks|texas longhorns|longhorns|texas a and m|aggies|oklahoma|sooners|missouri|tar heels|unc|north carolina|nc state|wolfpack|duke|blue devils|wake forest|virginia tech|hokies|louisville|notre dame|fighting irish|ohio state|buckeyes|michigan|wolverines|michigan state|spartans|penn state|nittany lions|wisconsin|badgers|iowa|hawkeyes|nebraska|cornhuskers|oregon|washington huskies|ucla|stanford|colorado buffaloes|gonzaga|uconn|huskies|villanova|kansas|jayhawks|baylor|georgia tech|yellow jackets|georgia|charleston battery|battery|stingrays|riverdogs
inter miami|atlanta united|charlotte fc|arsenal|chelsea|liverpool|manchester united|man united|manchester city|man city|tottenham|newcastle|barcelona|barca|real madrid|bayern munich|bayern|psg|juventus|ac milan|usa|united states|us men's team|us women's team""".replace("\n", "|")
LEAGUES = r"(?:nfl|nba|mlb|nhl|mls|wnba|ncaa|college football|college basketball|college baseball|premier league|champions league|world cup|world series|super bowl|stanley cup|nba finals|playoffs?|march madness|football|basketball|baseball|hockey|soccer|ufc|f1|formula (?:one|1)|nascar|tennis)"
GOLF = r"(?:masters|u ?s open|us open|pga championship|british open|open championship|the open|players championship|players|ryder cup|presidents cup|tour championship|fedex cup|pga tour|pga|liv|golf|heritage|rbc heritage|tournament|golf tournament)"
TEAM = rf"(?:the )?(?P<t>{TEAMS})(?:'s|s'|')?"
BIG_ONES = r"masters|(?:us|u\.s\.|british|open|french|australian) open|open championship|pga championship|pga tour championship|tour championship|ryder cup|presidents cup|players(?: championship)?|fedex ?cup|super bowl|world series|stanley cup|nba (?:finals|championship)|nfl mvp|heisman(?: trophy)?|college football playoffs?|national championship|march madness|final four|world cup|wimbledon|kentucky derby|daytona 500|indy 500|(?:formula one|f1) championship|oscars?|grammys?|emmys?"
GAME = r"(?:game|match|game score|score|series|matchup)"


def a_team(text):
    return bool(re.search(rf"\b{TEAM}\b", text, re.I))


ANY_GAMES = re.compile(  # "what NFL games are on tonight", "is there a game on", "college football games Saturday", "who's playing tonight"
    rf"{ASK}(?:(?:what|which|are there|is there|what(?:'s|s| is| are)|any|show me|pull up|give me)(?: me)?(?: (?:any|a|an|the|good|big|other|all|of|more))* )?(?:the )?(?:(?P<t>{LEAGUES}) )?(?P<g>games?|matches|matchups?|fights?|sports)"
    rf"(?: (?:are|is|do we have|we got|there))*(?P<on>(?: (?:on|playing|happening|coming up|being played))*)(?P<tv>(?: (?:on )?(?:tv|television|the tv))?)(?P<w>(?: {{WHEN}})*)|{ASK}who(?:'s|s| is|all is) playing(?: (?:on tv|in (?P<t2>{LEAGUES}|the (?:nfl|nba|mlb|nhl))))?(?P<w2>(?: {{WHEN}})+)".replace("{WHEN}", rf"(?:{WHEN}|(?:on )?(?:christmas|new year'?s|thanksgiving|xmas)(?: day| eve)?)"), re.I)


def games(text):
    """What's on, for any league or none. Not "any baseball games near me", which is an outing."""
    night = full(rf"{ASK}(?:(?:who(?:'s|s| is) (?:playing|on)|what(?:'s|s| is)(?: the game)?|what time (?:is|does)|when (?:is|does)|what game is|is there|what channel is|show me|pull up|check) )?(?:on |in |for |the )*(?P<n>(?:thursday|monday|sunday|saturday|friday) night (?:football|baseball|basketball|hockey))(?: (?:start|game|on|matchup|kick ?off|{WHEN}))*", text)
    if night and re.match(rf"{ASK}(?:who|what|when|is there|show|pull|check)", text, re.I):
        return google(f"{night['n']} game")
    major = full(rf"{ASK}(?:what time|when)(?: (?:does|do|is|are|will|'s))? (?:the )?(?P<g>{GOLF}) (?:start|starting|begin|tee off|on|on tv|end)(?: {WHEN})*", text)
    if major:
        return google(f"{major['g']} tee times and tv schedule")
    match = ANY_GAMES.fullmatch(text) if len(text.split()) <= 14 else None
    asking = re.match(rf"{ASK}(?:what|which|are there|is there|any)\b", text, re.I)
    if not match or not (match["w2"] or match["t"] and (match["on"] or match["w"]) or match["tv"] or (match["on"] or asking) and match["w"] or asking and re.search(r" (?:on|playing)\b", match["on"], re.I)):
        return None
    league, when = re.sub(r"^the ", "", match["t"] or match["t2"] or "", flags=re.I), re.sub(r"^ on ", " ", match["w"] or match["w2"] or "", flags=re.I)
    league = league if league.isupper() else league.lower()
    return google(f"{league} {'games' if league else 'fights on tv' if re.match('fight', match['g'] or '', re.I) else 'games on tv'}{when or ' today'}".strip())


def sports(text):
    if len(text.split()) > 14:
        return None
    if games(text):
        return games(text)
    if full(rf"{ASK}who (?:won|is winning|'s winning|is leading|'s leading) (?:the )?(?:\d{{4}} )?(?:{BIG_ONES})(?: (?:last year|this year|last night|yesterday|today|right now|last (?:month|week|time)|in \d{{4}}|\d{{4}}))*", text):
        return google(text.strip(" ?.!"))
    if (
        full(rf"{ASK}(?:(?:what(?:'s|s| is| was)|give me|show me|get me|pull up|check)(?: me)? )?(?:the )?(?:final |current |live |latest )?scores?(?: (?:of|for|in|on|from))? {TEAM}(?: {GAME})?(?: {WHEN})*", text)
        or full(rf"{ASK}(?:(?:what(?:'s|s| is| was)|give me|show me|check|pull up)(?: me)? )?{TEAM} (?:{GAME}|schedule|record|standings|roster|injury report|stats|scores?|box score|depth chart)(?: (?:score|schedule|stats))?(?: {WHEN})*", text)
        or full(rf"{ASK}(?:who won|who(?:'s|s| is) winning|who(?:'s|s| is) (?:up|ahead) in|did (?:we|they) win|how did)(?: the)? {TEAM}(?: (?:and|versus|vs|or) (?:the )?[\w ]+?)?(?: {GAME})?(?: (?:do|play|turn out|end|go))?(?: {WHEN})*", text)
        or full(rf"{ASK}(?:did|are|do|have|will|is|can|has) {TEAM} (?:win|won|lose|lost|winning|losing|play|playing|beat .{{3,20}}|up|down|good|make the playoffs|in the playoffs)(?: {WHEN})*", text)
        or full(rf"{ASK}(?:when|what time|what day|where)(?: do| does| did| is| are|'s|s|'re)?(?: the next)? {TEAM}(?: (?:next|play|playing|game|games|kick ?off|tip ?off|start|starts|on|home game|first pitch))+(?: {WHEN})*", text)
        or full(rf"{ASK}who (?:do|does|did|are|is) {TEAM} (?:play|playing|facing|up against)(?: {WHEN})*", text)
        or full(rf"{ASK}(?:what|which) (?:channel|station|network) (?:is|are) {TEAM}(?: {GAME})? on(?: {WHEN})*", text)
        or full(rf"{ASK}how(?:'d|'s|s| did| are| is|'re) {TEAM} (?:do|doing|playing|play|look|looking)(?: {WHEN})*", text)
        or full(rf"{ASK}(?:what|which|are there|is there|what(?:'s|s| is)|any)(?: (?:any|a))? (?P<t>{LEAGUES}) (?:games?|matches|match|fights?|race|scores?|standings|schedule|rankings|playoff picture|bracket)(?: (?:are|is))?(?: (?:on|playing|happening))?(?: (?:tv|{WHEN}))*", text)
        or full(rf"{ASK}(?:(?:show me|pull up|check|give me|get me|what(?:'s|s| is| are))(?: me)? )?(?:the |today's |tonight's |latest |current )*(?P<t>{LEAGUES}) (?:scores?|standings|schedule|rankings|playoff picture|bracket|power rankings)(?: {WHEN})*", text)
        or full(rf"{ASK}who(?:'s|s| is|'s going to be| won| will be)? (?:in|playing in|won) the (?P<t>super bowl|world series|stanley cup|nba finals|national championship|final four|masters|playoffs)(?: {WHEN})*(?: \d{{4}})?", text)
    ):
        return google(re.sub(rf"^{ASK}(?:(?:show me|pull up|check|give me|get me)(?: me)? )?(?:the )?", "", text, flags=re.I))
    if full(rf"{ASK}(?:(?:what(?:'s|s| is)|show me|pull up|check|give me|get me)(?: me)? )?(?:the )?(?:(?P<g>{GOLF}) )?leader ?board(?: (?:at|of|for|from) (?:the )?(?P<g2>{GOLF}))?(?: {WHEN})*", text) or full(
            rf"{ASK}who(?:'s|s| is) (?:winning|leading|in the lead|on top)(?: (?:at|in|of))?(?: the)? (?P<g>{GOLF})(?P<g2>)(?: {WHEN})*", text):
        match = re.search(rf"\b(?:{GOLF})\b", text, re.I)
        name = match.group() if match and not full(r"golf|tournament|golf tournament|pga|the open", match.group()) else "PGA Tour"
        return google(f"{name} leaderboard")
    return None


# ---------------------------------------------------------------- when things come out

REPORTS = r"(?:cpi|ppi|pce|fomc|gdp|nfp|ism|jolts|inflation (?:report|data|numbers)|(?:the )?fed(?: meeting| decision| announcement| minutes)?|fed meeting|fed decision|fed minutes|fomc minutes|fomc meeting|rate decision|interest rate decision|jobs (?:report|numbers|data)|non[\s-]?farm payrolls|payrolls|retail sales|jobless claims|unemployment (?:report|numbers|rate)|consumer confidence|consumer sentiment|housing starts|triple witching|quad witching|options expiration|opex|jackson hole|beige book|treasury auction|(?:ten|10|thirty|30|two|2) year auction)"


def coming_out(text, company):
    """When a report or a company's earnings come out. company(name) is True for one that trades."""
    match = full(rf"{ASK}(?:when|what (?:day|time|date))(?:'s|s| is| are| does| do| will)?(?: the)?(?: next)? (?P<r>{REPORTS})(?: (?:report|numbers|data|release|date|meeting|meet|come|comes|coming|released|out|be|announced|happen|due|print|again))*(?: {WHEN})*", text) or full(
        rf"{ASK}(?:is|are|do we (?:have|get)|is there)(?: (?:the|a|an|any))? (?P<r>{REPORTS})(?: (?:report|numbers|data|release|meeting|coming|out|released))*(?: {WHEN})+", text)
    if match:
        what = re.sub(r"^(?:the )?fed$", "Fed meeting", match["r"], flags=re.I)
        return google(f"next {what}{'' if re.search(r'witching|expiration|opex|jackson|auction|meeting|decision', what, re.I) else ' release'} date")
    match = full(rf"{ASK}(?:when|what (?:day|time|date))(?:'s|s| is| are| does| do| will)?(?: the)? (?P<n>[\w&.' -]{{2,30}}?)(?:'s|s'|')? (?:next )?(?:earnings|report(?:ing)?(?: earnings| their earnings| its earnings)?|announce(?: earnings)?|earnings (?:call|date|report|release))(?: (?:call|date|report|release|coming|come|out|next|again|due|be))*(?: {WHEN})*", text) or full(
        rf"{ASK}(?:is|are|does|do) (?P<n>[\w&.' -]{{2,30}}?) (?:report(?:ing)?|have earnings|having earnings)(?: earnings)?(?: {WHEN})+", text) or full(
        rf"{ASK}(?P<n>[\w&.' -]{{2,30}}?)(?:'s|s'|')? (?:next )?earnings (?:date|call date|report date)", text)
    if match and company(match["n"]):
        return google(f"{match['n']} next earnings date")
    if full(rf"{ASK}(?:who(?:'s|s| is|all is)?|what(?:'s| is)?|which|what)(?: (?:companies|stocks|earnings|names))?(?: (?:are|is|do we have|have))? (?:report(?:ing)?|earnings)(?: (?:earnings|coming out|coming up|are coming out|are there|are))?(?: (?:{WHEN}|(?:before|after) the (?:bell|open|close)|premarket|after hours))+", text) or full(rf"{ASK}(?:any|are there(?: any)?|is there(?: any)?|do we have(?: any)?|what)(?: (?:big|major|important))? (?:earnings|companies reporting)(?: (?:reports?|calls?|coming out|out|coming up|reporting|to watch))*(?: (?:{WHEN}|(?:before|after) the (?:bell|open|close)))+|{ASK}who(?:'s| is)? (?:reports?|has earnings|have earnings|got earnings)(?: earnings)?(?: (?:{WHEN}|(?:before|after) the (?:bell|open|close)))+", text) or full(rf"{ASK}(?:(?:show me|pull up|check|what(?:'s| is))(?: me)? )?(?:the |this week's |today's |tomorrow's )?earnings calendar(?: {WHEN})?", text):
        when = re.search(r"\b(?:today|tonight|tomorrow|this week|next week|" + DAYS[3:-1] + r")\b", text, re.I)
        return google(f"earnings calendar {when.group() if when else 'this week'}")
    return None


# ---------------------------------------------------------------- when the market opens and closes

CLOSED = {  # New York Stock Exchange
    "2026-01-01": "New Year's Day", "2026-01-19": "Martin Luther King Jr. Day", "2026-02-16": "Presidents' Day", "2026-04-03": "Good Friday", "2026-05-25": "Memorial Day", "2026-06-19": "Juneteenth", "2026-07-03": "Independence Day", "2026-09-07": "Labor Day", "2026-11-26": "Thanksgiving", "2026-12-25": "Christmas",
    "2027-01-01": "New Year's Day", "2027-01-18": "Martin Luther King Jr. Day", "2027-02-15": "Presidents' Day", "2027-03-26": "Good Friday", "2027-05-31": "Memorial Day", "2027-06-18": "Juneteenth", "2027-07-05": "Independence Day", "2027-09-06": "Labor Day", "2027-11-25": "Thanksgiving", "2027-12-24": "Christmas",
    "2028-01-17": "Martin Luther King Jr. Day", "2028-02-21": "Presidents' Day", "2028-04-14": "Good Friday", "2028-05-29": "Memorial Day", "2028-06-19": "Juneteenth", "2028-07-04": "Independence Day", "2028-09-04": "Labor Day", "2028-11-23": "Thanksgiving", "2028-12-25": "Christmas",
}
EARLY = {"2026-11-27": "the day after Thanksgiving", "2026-12-24": "Christmas Eve", "2027-11-26": "the day after Thanksgiving", "2028-07-03": "Independence Day", "2028-11-24": "the day after Thanksgiving"}
KNOWN_UNTIL = date(2028, 12, 31)
NAMED = {"christmas eve": (12, 24), "christmas": (12, 25), "christmas day": (12, 25), "the day after christmas": (12, 26), "new year's eve": (12, 31), "new years eve": (12, 31), "new year's day": (1, 1), "new years day": (1, 1), "new year's": (1, 1), "new years": (1, 1), "juneteenth": (6, 19), "the fourth of july": (7, 4), "july fourth": (7, 4), "july 4th": (7, 4), "independence day": (7, 4), "veterans day": (11, 11), "halloween": (10, 31), "valentine's day": (2, 14)}
MOVING = {"thanksgiving": "Thanksgiving", "good friday": "Good Friday", "labor day": "Labor Day", "memorial day": "Memorial Day", "mlk day": "Martin Luther King Jr. Day", "martin luther king day": "Martin Luther King Jr. Day", "presidents day": "Presidents' Day", "presidents' day": "Presidents' Day", "black friday": "Black Friday", "the day after thanksgiving": "Black Friday"}
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
DAY = rf"(?:today|tomorrow|(?:on |this |next )?{DAYS}|(?:on |the )*(?:{'|'.join(sorted((*NAMED, *MOVING), key=len, reverse=True))})|(?:on )?(?P<mon>{'|'.join(MONTHS)}) (?P<num>\d{{1,2}})(?:st|nd|rd|th)?)"
MARKET = r"(?:(?:stock |us |u\.s\. |american |equity |options )?markets?|stocks|(?:major |big |main )?(?:index(?:es)?|indices|averages)|nyse|nasdaq|new york stock exchange|stock exchange|wall street)"


def open_day(day):
    return day.weekday() < 5 and day.isoformat() not in CLOSED


def closing(day):
    return 13 if day.isoformat() in EARLY else 16


def next_open(day):
    while not open_day(day):
        day += timedelta(days=1)
    return day


def which_day(said, today):
    """The day you mean, starting from today, or None."""
    said = re.sub(r"^(?:on|this|next)\s+", "", said.lower())
    if said in ("", "today"):
        return today
    if said == "tomorrow":
        return today + timedelta(days=1)
    names = DAYS[3:-1].split("|")
    if said in names:
        return today + timedelta(days=(names.index(said) - today.weekday()) % 7 or 7)  # on a Monday, "Monday" is the next one
    said = said if said in NAMED or said in MOVING else re.sub(r"^the ", "", said)
    if said in MOVING:
        name = "Thanksgiving" if MOVING[said] == "Black Friday" else MOVING[said]
        found = next((date.fromisoformat(day) for day, what in sorted(CLOSED.items()) if what == name and day >= today.isoformat()), None)
        return found and found + timedelta(days=MOVING[said] == "Black Friday")
    month, number = NAMED.get(said, (None, None))
    match = re.fullmatch(rf"({'|'.join(MONTHS)}) (\d{{1,2}})(?:st|nd|rd|th)?", said)
    if match:
        month, number = MONTHS.index(match[1]) + 1, int(match[2])
    try:
        found = date(today.year, month, number)
        return found if found >= today else date(today.year + 1, month, number)
    except (TypeError, ValueError):
        return None


def spoken(day, today):
    """"today", "tomorrow", "Thursday" or "Monday, January 4"."""
    away = (day - today).days
    return "today" if away == 0 else "tomorrow" if away == 1 else f"{day:%A}" if away < 7 else f"{day:%A}, {day:%B} {day.day}"


def wait(until, now):
    minutes = max(1, round((until - now).total_seconds() / 60))
    hours, minutes = divmod(minutes, 60)
    if hours >= 36:
        days, hours = divmod(hours + (minutes >= 30), 24)
        return f"{days} day{'s' * (days != 1)}" + (f" and {hours} hour{'s' * (hours != 1)}" if hours else "")
    parts = [f"{hours} hour{'s' * (hours != 1)}"] * bool(hours) + [f"{minutes} minute{'s' * (minutes != 1)}"] * bool(minutes)
    return " and ".join(parts)


def new_york():
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("America/New_York")).replace(tzinfo=None)
    except Exception:  # no list of time zones here
        return None


def in_the_news(text):
    """What moved before the bell, and what's going on in the world. Asked before anything that could take "movers" for a truck or "going on" for a night out."""
    text = text.strip(" ,.?!")
    early = full(rf"{ASK}(?:(?:what(?:'s|s| is| are| stocks are)?|who(?:'s| is)?|which|show me|pull up|give me|open|see|find(?: me)?|let me see|bring up|check|any|how(?:'s| is| are)(?: the)? (?:market|stocks|things)(?: looking| doing)?)(?: (?:stocks|the|today's|this morning's|all the))*)? ?(?P<x>(?:(?:big|biggest|top|best|worst|largest|stock|moving|movers?|gainers?|losers?|winners?|gapp(?:ers|ing)(?: up| down)?|up|down|active|most) ?)*)(?:in |in the |at |during )?(?P<w>pre[\s-]?market|after[\s-]?hours|before the (?:bell|open)|after the (?:bell|close))(?: trading)?(?P<y>(?: (?:movers?|gainers?|losers?|winners?|gappers|stocks|moving|looking|doing|up|down|today|right now|this morning|tonight|list|scanner|screener))*)", text)
    if early and (re.search(r"mov|gain|los|winn|gapp|up|down|active|stocks|list|scan|screen", (early["x"] or "") + (early["y"] or ""), re.I) or re.search(r"how", text, re.I)):
        when = "pre-market" if re.match(r"pre|before", early["w"], re.I) else "after-hours"
        return "url", f"https://www.tradingview.com/markets/stocks-usa/market-movers-{when}-{'losers' if re.search(r'los|worst|down', text, re.I) else 'gainers'}/"
    if full(rf"{ASK}(?:what|which|any(?:thing)?|are any|are there any|is anything|got any)(?:'s|s| is| are)?(?: (?:stocks?|names|tickers|big|things))*(?: (?:is|are|that's|that are))?(?: (?:moving|mov(?:er|ers)|running|ripping|popping|flying|hot|in play|on the move|up big|down big|worth watching))(?: (?:big|a lot|hard|the most|in the market|{WHEN}))*", text) and re.search(r"stock|names|ticker|movers|market|in play", text, re.I):  # "what's moving today?" is one for Claude, who can say why
        there = new_york()
        if there and there.weekday() < 5 and (4, 0) <= (there.hour, there.minute) < (9, 30) and there.date().isoformat() not in CLOSED:
            return "url", "https://www.tradingview.com/markets/stocks-usa/market-movers-pre-market-gainers/"
        return "url", "https://finance.yahoo.com/markets/stocks/gainers/"
    if full(rf"{ASK}(?:what(?:'s|s| is)(?: all)? (?:going on|happening|new)|what (?:happened|did i miss)|catch me up(?: on what's (?:going on|happening))?|any (?:big )?news) (?:in|around|with) the (?:world|country|news|us|u\.?s\.?|united states|headlines)(?: {WHEN})*|{ASK}(?:what(?:'s|s| is| are)|show me|give me|check|see|pull up)(?: the| today's| the latest| the top| the big| this morning's)* (?:headlines|top stories|world news|news headlines|top news)(?: {WHEN})*|{ASK}(?:catch me up on|what's in) the news(?: {WHEN})*|{ASK}(?:show me|give me|check|see|pull up|open|bring up|let me see) (?:today's|this morning's|tonight's|this week's) news(?: {WHEN})*", text):
        return "app", "News"
    if full(rf"{ASK}(?:(?:show me|pull up|what|which|how(?:'s| are| is)|check|see|let me see|give me|open|what(?:'s|s| is| are))(?: (?:the|are|is|all the|today's))* )?(?:(?:leading|best|worst|top|hottest|strongest|weakest|market|stock|s&p) )*(?:sectors?|industries|industry groups?)(?: (?:performance|is|are|doing|looking|up|down|leading|lagging|the most|the best|the worst|most|today|right now|this week|moving|hot|strongest|weakest|best|worst|performing|heat ?map|rotation))*", text) and re.search(r"sector|industr", text, re.I) and not re.search(r"\betf\b|\bin the\b.*sector", text, re.I):
        return "url", "https://finviz.com/groups.ashx?g=sector&v=210&o=-change"
    if full(rf"{ASK}(?:(?:show me|pull up|open|check|see|let me see|go to)(?: the)? )?(?:futures|commodit(?:y|ies)) (?:heat ?map|map|board|overview|performance)(?: {WHEN})*", text):
        return "url", "https://finviz.com/futures.ashx"
    return None


AT_A_GLANCE = "https://finance.yahoo.com/markets/"  # the S&P, the Dow and the Nasdaq are at the top, and tells.py reads them out
AN_INDEX = r"(?:(?:the )?(?:nasdaq|dow(?: jones)?|s ?(?:&|and|n) ?p(?: 500| five hundred)?|russell(?: 2000)?))"
WAY = r"(?:up|down|green|red|higher|lower|mixed|flat|rallying|tanking|crashing|selling off|in the (?:green|red))"


def how_is_it(text):
    """"How's the market doing?": the big indexes, and she says how far they're up or down."""
    ago = re.search(r"\b(?:yesterday|last (?:week|month|year|night)|monday|tuesday|wednesday|thursday|friday)\b", text, re.I)
    if full(rf"{ASK}(?:how|what)(?:'s|s| is| are|'re)(?: the)? (?:overall )?{MARKET} (?:doing|looking(?: like)?|holding up|been doing|performing|moving|at)(?: {WHEN})*|{ASK}how(?:'s|s| is| are|'re| bad is| good is| bad are| green is| red is)(?: the)? (?:overall |stock )?markets?(?: {WHEN})*|{ASK}did(?: the)? (?:{MARKET}|{AN_INDEX}) (?:close|end|finish|go|do)(?: the day)? (?:{WAY}|well|good|bad|okay|ok)(?: {WHEN})*|{ASK}(?:are|is) (?:we|the market|the markets|stocks|everything|{AN_INDEX}) {WAY}(?: (?:or {WAY}|a lot|a little|much|big|bad|hard|a ton))?(?: {WHEN})*", text) and not ago:
        return "url", AT_A_GLANCE
    if full(rf"{ASK}what(?:'s|s| is| does)(?: the)? (?:overall |stock )?market look like(?: {WHEN})*|{ASK}how (?:much|far)(?:'s|s| is| are) (?:the )?(?:{MARKET}|{AN_INDEX}) (?:up|down|off)(?: {WHEN})*", text) and not ago:
        return "url", AT_A_GLANCE
    if full(rf"{ASK}(?:how|where|what) did(?: the)? (?:{MARKET}|{AN_INDEX}) (?:do|close|end|finish|end up|end the day|look)(?: at)?(?: {WHEN})*", text):
        return "url", "https://finviz.com/map.ashx" if ago else AT_A_GLANCE
    best = full(rf"{ASK}(?:(?:what|who|which)(?: stocks| ones)?(?: are| were|'s|s| is)|show me|pull up|give me|open|see|find(?: me)?|let me see|bring up)?(?: (?:the|today's|this morning's))*(?: ?(?:top|biggest|best|worst|largest|big))+ (?:(?:stock )?(?P<w>gainers?|winners?|movers?|losers?|decliners?|performers?|performing stocks|stocks))(?: (?:on the (?:day|market)|in the (?:market|s&p|nasdaq)|so far|{WHEN}))*", text)
    if full(rf"{ASK}(?:what(?:'s|s| is| are)|show me|which is|which are)(?: the)? (?:most active|most traded|busiest)(?: (?:stocks?|names?|ones?|tickers?))?(?: {WHEN})*", text):
        return "url", f"{AT_A_GLANCE}stocks/most-active/"
    most = full(rf"{ASK}(?:(?:what|which)(?:'s| is| are)?(?: (?:stocks?|names|ones|tickers))|who(?:'s| is)?)(?: (?:is|are|went|have gone|moved|has))? (?P<w>up|down|dropped|fell|gained|lost|fallen|climbed|jumped)(?: the)? (?:most|biggest|the most)(?: {WHEN})*", text)
    if most:
        return "url", f"{AT_A_GLANCE}stocks/{'losers' if re.match('down|dropped|fell|lost|fallen', most['w'], re.I) else 'gainers'}/"
    if best and not (best["w"].lower() == "stocks" and not re.search(r"today|right now|this morning|on the day", text, re.I)):
        down = re.search(r"\bworst\b|loser|decliner", text, re.I)
        return "url", f"https://finance.yahoo.com/markets/stocks/{'losers' if down else 'gainers'}/"
    if full(rf"{ASK}(?:turn on|put on|watch|play|show me|pull up)(?: some| the)? (?:live |tv |cable )?news(?: channel| on tv| live)?(?: {WHEN})*", text) and not re.search(r"pull up|show me", text, re.I):
        return "url", "https://www.youtube.com/results?search_query=live+news"
    return None


def market(text, now=None):
    """"Is the market open?", "what time does it close on Thursday?" In New York time, which is said if that isn't yours."""
    text = re.sub(r"\b(until|till|to|before) the (?:market )?(clos|open)(?:e|ing)?(?: bell)?(?= |$)", lambda m: f"{m[1]} the market {'closes' if m[2].lower() == 'clos' else 'opens'}", text, flags=re.I)  # "how long till the close"
    text = re.sub(r"\bis (the (?:stock )?market) (closing|opening) (early|late)\b", lambda m: f"does {m[1]} {'close' if m[2].lower() == 'closing' else 'open'} {m[3]}", text, flags=re.I)
    match = (
        full(rf"{ASK}(?:when|what time|how late|until when|till when)(?: does| do| is| are| will|'s|s)?(?: the)? {MARKET} (?:be )?(?P<w>opens?|opening|clos(?:es?|ing|ed)|open (?:until|till))(?: (?:up|back up|for trading|again|bell|at))*(?: (?P<d>{DAY}))?", text)
        or full(rf"{ASK}(?:is|are|will)(?: the)? {MARKET} (?:be )?(?:still )?(?P<w>open|closed)(?: (?:right now|now|yet|still|for (?:trading|business)))*(?: (?P<d>{DAY}))?", text)
        or full(rf"{ASK}(?:does|do)(?: the)? {MARKET} (?P<w>open|close) (?:early|late)?(?: ?(?P<d>{DAY}))?", text)
        or full(rf"{ASK}(?:how (?:long|much (?:time|longer))(?: (?:is|do (?:i|we) have|is left|left))*|how many (?:hours|minutes))(?: (?:until|till|before|to))?(?: the)? {MARKET} (?P<w>opens?|closes?|closing)(?P<d>)(?P<mon>)(?P<num>)", text)
        or full(rf"{ASK}(?:when(?:'s|s| is)|what time(?:'s| is))(?: the)? (?P<w>opening|closing) bell(?: (?P<d>{DAY}))?", text)
        or full(rf"{ASK}(?:is (?:it|today|tomorrow|{DAYS})|are we (?:on|having))(?: an?)? (?:market )?(?P<w>half day|holiday|early close)(?: for (?:the )?{MARKET})?(?: (?P<d>{DAY}))?", text)
        or full(rf"{ASK}(?:when(?:'s|s| is)|what(?:'s|s| is))(?: the)? next (?P<w>market holiday|day off for the market|half day|early close)(?P<d>)(?P<mon>)(?P<num>)", text)
    )
    if not match:
        return None
    there = new_york()
    now = now or there
    if now is None or now.date() > KNOWN_UNTIL - timedelta(days=40):
        return None
    zone = "" if there and abs((datetime.now() - there).total_seconds()) < 90 else " Eastern"
    word, today = match["w"].lower(), now.date()
    if "next" in text.lower() and re.search(r"holiday|day off|half day|early close", word):
        early = "half" in word or "early" in word
        day, name = next((date.fromisoformat(day), name) for day, name in sorted((EARLY if early else CLOSED).items()) if day > today.isoformat())
        return f"{spoken(day, today)[:1].upper()}{spoken(day, today)[1:]}. " + (f"The market closes at 1 PM{zone} for {name}." if early else f"It's closed for {name}.")
    day = which_day(match["d"] or "", today)
    if re.match(rf"{ASK}(?:is|will) (?:today|tomorrow|{DAYS})\b", text, re.I) and not match["d"]:
        day = which_day(re.search(rf"today|tomorrow|{DAYS}", text, re.I).group(), today)
    if day is None:
        return None
    when, iso = spoken(day, today), day.isoformat()
    opens_at, closes_at = datetime(day.year, day.month, day.day, 9, 30), datetime(day.year, day.month, day.day, closing(day))
    shut = "1 PM" if closing(day) == 13 else "4 PM"
    why = f" It closes early for {EARLY[iso]}." if iso in EARLY else ""

    def later(after):  # the next time it opens
        soon = next_open(after)
        return f"It opens {spoken(soon, today)} at 9:30 AM{zone}."

    if re.match(rf"{ASK}how (?:long|much|many)", text, re.I):  # "how long until it opens?"
        soon = next_open(today if now < datetime(today.year, today.month, today.day, 9, 30) or not open_day(today) else today + timedelta(days=1))
        opening = datetime(soon.year, soon.month, soon.day, 9, 30)
        if open_day(today) and opens_at <= now < closes_at:
            return f"It's open now, until {shut}{zone}." if word.startswith("open") else f"{wait(closes_at, now)}. It closes at {shut}{zone}.{why}"
        if word.startswith("open"):
            return f"{wait(opening, now)}. It opens {spoken(soon, today)} at 9:30 AM{zone}."
        return f"It's closed now. {later(soon)}" if soon != today else f"{wait(closes_at, now)}. It closes at {shut}{zone}.{why}"
    if not open_day(day):
        reason = f"for {CLOSED[iso]}" if iso in CLOSED else "because it's the weekend"
        lead = "No, it's" if word in ("open",) and re.match(rf"{ASK}(?:is|are|will)", text, re.I) else "Yes, it's" if word == "closed" or "holiday" in word else "It's"
        return f"{lead} closed {when} {reason}. {later(day + timedelta(days=1))}"
    if day == today:
        if now < opens_at:
            left = f" That's in {wait(opens_at, now)}."
            if word.startswith("open") and "until" not in word and "till" not in word:
                return (("Not yet. " if re.match(rf"{ASK}(?:is|are|will)", text, re.I) else "") + f"It opens today at 9:30 AM{zone}.{left}{why}").strip()
        elif now >= closes_at:
            if word.startswith("open") or word == "closed":
                said = "Yes, it" if word == "closed" else "No, it" if re.match(rf"{ASK}(?:is|are|will)", text, re.I) else "It"
                return f"{said} closed today at {shut}{zone}. {later(day + timedelta(days=1))}"
            return f"It closed today at {shut}{zone}. {later(day + timedelta(days=1))}"
        elif word in ("open", "closed") and re.match(rf"{ASK}(?:is|are|will)", text, re.I):
            return f"{'Yes, it' if word == 'open' else 'No, it'}'s open until {shut}{zone}, for another {wait(closes_at, now)}.{why}"
        elif word.startswith("open") and "until" not in word and "till" not in word:
            return f"It's open now, until {shut}{zone}."
        elif word.startswith("clos"):
            return f"{shut}{zone}, in {wait(closes_at, now)}.{why}"
    if "half" in word or "early" in word or "early" in text.lower():
        return f"Yes. It closes at 1 PM{zone} {when}, for {EARLY[iso]}." if iso in EARLY else f"No, {when} is a normal day, 9:30 to 4{zone}."
    if "holiday" in word:
        return f"No, the market's open {when}, 9:30 to {shut}{zone}.{why}"
    if word.startswith("clos"):
        return f"No, it's open {when}, 9:30 to {shut}{zone}.{why}" if word == "closed" else f"{when[:1].upper()}{when[1:]} at {shut}{zone}.{why}"
    return f"{'Yes. ' if re.match(rf'{ASK}(?:is|are|will)', text, re.I) else ''}It's open {when} from 9:30 AM to {shut}{zone}.{why}"


FUTURES = r"(?:(?:index |the |s&p |nasdaq |dow |oil |gold |micro |cme |es |nq )*futures?(?: markets?)?|globex|(?:the )?cme)"
CME_HOURS = "https://www.cmegroup.com/trading-hours.html"


def futures(text, now=None):
    """Futures trade nearly around the clock: Sunday at 6 PM to Friday at 5 PM, with an hour off each day at 5. Around holidays they don't, and CME has a page for that."""
    if full(rf"{ASK}(?:how|what) do(?: the)? (?:stock |index |overnight |market )*futures look(?: like)?(?: {WHEN})*|{ASK}(?:how|what|where)(?:'s|s| is| are|'re)?(?: the)? (?:stock |index |overnight |market )*futures?(?: markets?)?(?: (?:doing|looking|look|trading|at|up to|moving|like))*(?: {WHEN})*|{ASK}(?:are|is)(?: the)? (?:stock |index |overnight )*futures?(?: markets?)? (?:up|down|green|red|higher|lower)(?: or (?:up|down|green|red))?(?: {WHEN})*", text):
        return "url", "https://www.cnbc.com/markets/pre-markets/"  # ten minutes behind. Yahoo's are more like forty
    match = full(rf"{ASK}(?:when|what time|until when)(?: do| does| is| are|'s|s)?(?: the)? {FUTURES} (?P<w>opens?|closes?|reopens?|start|stop|halt)(?: (?:trading|back up|up|again))*(?: (?P<d>{DAY}))?", text) or full(
        rf"{ASK}(?:are|is|do|does)(?: the)? {FUTURES} (?P<w>open|closed|trading|trade)(?: (?:right now|now|still|yet))*(?: (?P<d>{DAY}))?", text)
    now = now or new_york()
    if not match or now is None:
        return None
    today = now.date()
    day = which_day(match["d"] or "", today)
    if day is None:
        return None
    if any((day + timedelta(days=away)).isoformat() in {**CLOSED, **EARLY} for away in (-1, 0, 1)):
        return "url", CME_HOURS
    zone = "" if (there := new_york()) and abs((datetime.now() - there).total_seconds()) < 90 else " Eastern"
    if match["d"] and day != today:
        return "answer", ("say", f"On {day:%A} futures " + ("don't trade." if day.weekday() == 5 else f"open at 6 PM{zone}." if day.weekday() == 6 else f"trade until 5 PM{zone}." + ("" if day.weekday() == 4 else " They're back at 6.")))
    week, hour = today.weekday(), now.hour + now.minute / 60
    trading = week < 4 and not 17 <= hour < 18 or week == 4 and hour < 17 or week == 6 and hour >= 18
    if trading:
        return "answer", ("say", f"Futures are open. They stop at 5 PM{zone} {'today' if hour < 17 else 'tomorrow'}" + (" for the weekend." if week == 4 or week == 3 and hour >= 18 else ", for an hour."))
    return "answer", ("say", f"Futures are closed. They open {'today' if week in (0, 1, 2, 3, 6) else 'on Sunday'} at 6 PM{zone}.")


# ---------------------------------------------------------------- other languages, and words

LANGUAGES = {"spanish": "es", "french": "fr", "german": "de", "italian": "it", "portuguese": "pt", "chinese": "zh-CN", "mandarin": "zh-CN", "japanese": "ja", "korean": "ko", "russian": "ru", "arabic": "ar", "hindi": "hi", "greek": "el", "latin": "la", "dutch": "nl", "swedish": "sv", "polish": "pl", "hebrew": "iw", "turkish": "tr", "vietnamese": "vi", "thai": "th", "ukrainian": "uk", "irish": "ga", "tagalog": "tl", "filipino": "tl", "norwegian": "no", "danish": "da", "finnish": "fi", "czech": "cs", "hungarian": "hu", "swahili": "sw", "indonesian": "id", "english": "en"}


COINS = r"(?:(?:us |american |canadian |australian |hong kong |singapore )?dollars?|usd|euros?|eur|(?:british )?pounds?(?: sterling)?|gbp|(?:japanese )?yen|jpy|(?:mexican )?pesos?|mxn|(?:swiss )?francs?|chf|yuan|rmb|cny|(?:indian )?rupees?|inr|won|krw|kronor|krona|kroner|shekels?|dirhams?|rand|reais|cad|aud|bitcoins?|btc|ethereum|ether|eth)"


def exchanged(text):
    """"Convert 100 euros to dollars": it changes all day, so it's looked up."""
    match = full(rf"{ASK}(?:(?:convert|change|exchange|what(?:'s|s| is)|how much (?:is|are)|turn) )?(?P<n>\$?[\d,.]+(?: (?:thousand|million|billion))?|an?|one|(?:a )?hundred|(?:a )?thousand|{controls.NUMBER}) (?P<a>{COINS}) (?:in|to|into|worth in|is how many) (?P<b>{COINS})(?: (?:right now|today|worth))*", text) or full(rf"{ASK}(?:what(?:'s|s| is) )?(?:the )?(?:exchange rate|conversion rate|rate)(?: (?:for|from|between|of))? (?P<n>)(?:the )?(?P<a>{COINS}) (?:to|and|versus|in) (?:the )?(?P<b>{COINS})(?: {WHEN})*", text)
    against = full(rf"{ASK}(?:what(?:'s|s| is) )?(?:the )?(?:exchange|conversion) rate (?:for|on|of) (?:the )?(?P<a>{COINS})(?: {WHEN})*", text) if not match else None
    if against and not re.fullmatch(r"(?:us |american )?dollars?|usd", against["a"], re.I):
        return google(f"1 {against['a']} to dollars")
    if not match or match["a"].lower().rstrip("s") == match["b"].lower().rstrip("s"):
        return None
    many = (match["n"] or "1").strip()
    words = re.fullmatch(r"[a-z -]+", many, re.I) and not re.fullmatch(r"an?|one|(?:a )?hundred|(?:a )?thousand", many, re.I)
    return google(f"{f'{controls.number(many):g}' if words else many} {match['a']} to {match['b']}")


QUARTERS = {3: ("March", "H"), 6: ("June", "M"), 9: ("September", "U"), 12: ("December", "Z")}
INDEX_FUTURES = r"(?:mnq|nq|mes|es|rty|m2k|ym|mym|(?:the )?(?:micro |mini |e-?mini )*(?:nasdaq|s ?(?:&|and) ?p(?: 500)?|dow|russell)(?: 2000| 100)?(?: futures| contracts?)?|(?:equity |stock )?index futures|(?:the |these |this |my |our )?(?:futures|(?:current |front month |front-month )?(?:futures )?contracts?|minis|micros|e-?minis))"
OTHER_FUTURES = r"(?:mcl|cl|mgc|gc|si|sil|hg|mhg|ng|mng|zb|zn|zf|6e|m6e|crude(?: oil)?|gold|silver|copper|natural gas|nat gas)(?: futures| contracts?)?"


def third_friday(year, month):
    """When monthly options and index futures expire. The day before, if that Friday's a holiday."""
    first = date(year, month, 1)
    day = first + timedelta(days=(4 - first.weekday()) % 7 + 14)
    return day - timedelta(days=1) if day.isoformat() in CLOSED else day


def expirations(text, today=None):
    """"When does MNQ expire?", "when's the next rollover?", "when is opex?" CME's roll date is the Monday before the third Friday."""
    today = today or (new_york() or datetime.now()).date()
    if today > KNOWN_UNTIL - timedelta(days=200):
        return None
    months = [(today.year + (today.month - 1 + ahead) // 12, (today.month - 1 + ahead) % 12 + 1) for ahead in range(8)]
    quarters = [(year, month, third_friday(year, month)) for year, month in months if month in QUARTERS]
    said = lambda day: re.sub(r"^today$", "today", spoken(day, today)) + ("" if (day - today).days >= 7 or (day - today).days < 2 else f", {day:%B} {day.day}")
    up = lambda words: words[:1].upper() + words[1:]
    rolls = lambda expires: expires - timedelta(days=expires.weekday())
    if full(rf"{ASK}(?:when(?:'s|s| is| does| do| are)|what(?:'s|s| is)|how (?:long|many days)(?: is it| are left| left)? (?:until|till|to)|is|what day(?:'s| is))?(?: (?:the|my|our))?(?: (?:next|monthly|options|option|today|it|this friday))* ?(?:op-?ex|expiration (?:friday|day)|options? expirations?|options? expir(?:y|e|es|ing)|monthly (?:expiration|expiry|options))(?: (?:day|week|date|again|this month|coming up|today|friday|this week))*", text):
        day = next(day for day in (third_friday(*month) for month in months) if day >= today)
        also = " It's a triple witching." if day.month in QUARTERS else ""
        if re.search(r"how many days", text, re.I):
            left = (day - today).days
            return f"{left} day{'s' * (left != 1)}. It's {said(day)}.{also}"
        return f"{'Yes, today' if day == today and re.match(rf'{ASK}is', text, re.I) else 'No. ' + up(said(day)) if re.match(rf'{ASK}is', text, re.I) else up(said(day))}.{also}"
    if full(rf"{ASK}(?:when(?:'s|s| is)|what(?:'s| is)|how long (?:until|till))(?: the)?(?: next)? (?:triple|quad|quadruple) ?witching(?: (?:day|date|again|hour))*", text):
        return f"{up(said(next(day for _, _, day in quarters if day >= today)))}."
    rolling = full(rf"{ASK}(?:when(?:'s|s| is| does| do| should| will)?|what(?:'s| is| day is)?|how long (?:until|till))(?: (?:the|i|we|you|my|our))*(?: (?:next|futures|need to|have to|index|contract))*(?: (?P<n>{INDEX_FUTURES}))?(?: (?:next|contract))* ?(?:roll(?:s|ing)?(?: ?over)?s?)(?: (?:date|day|over|week|my contracts?|the contracts?|to the next (?:contract|month)|again|coming up))*(?: (?:for|on|of) (?P<n2>{INDEX_FUTURES}))?", text)
    expiring = full(rf"{ASK}(?:when|what day)(?: does| do| is| are|'s| will)(?: the)? (?P<n>{INDEX_FUTURES}) (?:expir\w*|run out|end)(?: (?:next|again|date|day))*", text) or full(rf"{ASK}(?:when(?:'s| is)|what(?:'s| is))(?: the)? (?P<n>{INDEX_FUTURES}) (?:expiration|expiry)(?: date| day)?", text)
    lead = full(rf"{ASK}(?:what|which)(?:'s| is)?(?: the)? (?:(?:contract )?month (?:are we (?:on|in|trading)|is (?P<n>{INDEX_FUTURES})(?: (?:on|in))?)|contract (?:are we (?:on|in|trading)|should i (?:be trading|trade|be in|be on)|is (?:the )?(?:front month|lead month|active|current))|(?:front|lead|current|active) (?:month|contract)(?: contract)?(?: (?:for|on|in) (?P<n2>{INDEX_FUTURES}))?)(?: (?:right )?now| today)?", text)
    if rolling or expiring or lead:
        now = next((year, month, day) for year, month, day in quarters if rolls(day) > today or rolls(day) == today and rolling or day >= today and expiring)
        (year, month, day), after = now, QUARTERS[now[1] % 12 + 3][0]
        name, code = QUARTERS[month]
        if lead:
            return f"{name} {year}, the {code}{year % 10} contract. It rolls to {after} {said(rolls(day))}."
        if expiring:
            return f"The {name} contract expires {said(day)}. The roll to {after} {'was' if rolls(day) < today else 'is'} {said(rolls(day))}."
        return f"{up(said(rolls(day)))}, from {name} to {after}. {name} expires that {day:%A}."
    return None


def trading_days(text, today=None):
    """"How many trading days are left this year?", holidays taken out."""
    today = today or (new_york() or datetime.now()).date()
    match = full(rf"{ASK}how many (?:(?:more )?(?:trading|market) days)(?: (?:are|do we have|is))?(?: there)?(?: (?:left|remaining|still left))?(?: (?:in|this|until|till|before|to|through|for))*(?: the| end of| rest of)* ?(?P<w>.*?)(?: (?:left|remaining))?", text)
    if not match:
        return None
    said = match["w"].lower().strip() or "year"
    if said in ("year", "the year", "end of the year", "this year", "the end of the year"):
        last, name = date(today.year, 12, 31), "this year"
    elif said in ("month", "the month", "this month", "end of the month", "the end of the month"):
        last, name = date(today.year + today.month // 12, today.month % 12 + 1, 1) - timedelta(days=1), "this month"
    elif said in ("week", "the week", "this week"):
        last, name = today + timedelta(days=max(0, 4 - today.weekday())), "this week"
    else:
        last = which_day(said, today)
        name = last and f"before {spoken(last, today)}"
        last = last and last - timedelta(days=1)
    if not last or last > KNOWN_UNTIL:
        return None
    days = sum(open_day(today + timedelta(days=ahead)) for ahead in range((last - today).days + 1))
    also = " Today is one of them." if open_day(today) and days else ""
    return "answer", ("say", f"{days} trading day{'s' * (days != 1)} {name if name.startswith('before') else 'left ' + name}.{also}")


def language(text):
    names = "|".join(LANGUAGES)
    match = full(rf"{ASK}how (?:do|would|can|should|does) (?:you|i|we|one|someone) say (?P<x>.{{1,120}}?) in (?P<l>{names})", text) or full(rf"{ASK}(?:what(?:'s|s| is) )(?P<x>.{{1,80}}?) in (?P<l>{names})", text) or full(rf"{ASK}translate (?P<x>.{{1,200}}?) (?:to|into|in) (?P<l>{names})", text)
    if not match or full(r"(?:this|that|it|these|this (?:page|article|email|document|text|paragraph|selection)|the (?:page|article|email|document|text|word|difference) ?.*|what i .*)", match["x"]):
        return None
    words = re.sub(r"^(?:the (?:word|phrase) )", "", match["x"].strip(" \"'"), flags=re.I)
    return "url", "https://translate.google.com/?" + urlencode({"sl": "auto", "tl": LANGUAGES[match["l"].lower()], "text": words, "op": "translate"})


def words(text):
    match = full(rf"{ASK}how (?:do|would|does|is) (?:you|i|we|one|someone)? ?(?:spell|spelled)(?: the word)? (?P<x>(?!(?:it|that|this|them|out|my|your|his|her)\b)[\w'-]+(?: [\w'-]+){{0,3}})", text) or full(rf"{ASK}spell(?: out)?(?: the words?)? (?P<x>(?!check|it|that|out)[\w'-]+(?: (?!(?:out|for|please)\b)[\w'-]+){{0,3}})(?: (?:out|for me|please))*", text)
    if match:
        said = match["x"]
        return "answer", ("say", f"{said}: " + " ".join(f"{', '.join(letter.upper() for letter in word if letter.isalnum())}." for word in said.split()))
    match = full(rf"{ASK}(?:define|what(?:'s|s| is) the definition of|(?:give me |show me )?(?:the |a )?definition of|look up the word)(?: the word)? (?P<x>(?!it\b|that\b|this\b|my\b|our\b)[\w'-]+(?: [\w'-]+)?)", text)
    if match:
        return "define", match["x"].lower()
    return None


# ---------------------------------------------------------------- all of them


CHANNELS = {"cnbc": "https://www.cnbc.com/live-tv/", "bloomberg": "https://www.bloomberg.com/live/us", "espn": "https://www.espn.com/watch/"}
STATION = r"(?P<c>cnbc|bloomberg|fox (?:business|news)|cnn|msnbc|ms now|abc news|nbc news|cbs news|c-?span|newsmax|bbc news|sky news|yahoo finance|espn|the (?:golf|weather|history|discovery) channel|golf channel|weather channel)"


def on_tv(text):
    """"Turn on CNBC": the channel, live."""
    match = full(rf"{ASK}(?:please )?(?:watch|put on|turn on|throw on|play|stream|tune (?:in )?to|flip to|i want to watch|let's watch)(?: me)?(?: some| the)? {STATION}(?: (?:live|tv|channel|on|network|stream|{WHEN}))*", text) or full(rf"{ASK}(?:put|turn|throw|get) {STATION}(?: tv| live)? on(?: {WHEN})*", text)
    if not match:
        return None
    name = match["c"].lower()
    return "url", CHANNELS.get(name) or "https://www.youtube.com/results?" + urlencode({"search_query": f"{re.sub(r'^the ', '', name)} live"})


CALENDAR = "https://www.forexfactory.com/calendar"
INTERSTATES = {5, 10, 15, 16, 20, 25, 26, 35, 40, 45, 55, 65, 70, 75, 77, 80, 85, 90, 94, 95}  # what people mean by just the number
BIG_ROADS = {*INTERSTATES, 4, 8, 24, 27, 29, 30, 37, 39, 43, 44, 49, 57, 59, 64, 66, 68, 69, 71, 72, 74, 76, 78, 79, 81, 82, 83, 84, 86, 87, 88, 89, 91, 93, 96, 97}  # and 405 is a loop off I-5


def traffic(text):
    """"How's the traffic?" is a map with the slow roads in red. A road or a bridge by name is a search, and work or home is the way there."""
    match = full(rf"{ASK}(?:how(?:'s|s| is| bad is)|what(?:'s|s| is)|check|show me|pull up|see|look up|is there(?: any| a lot of| bad| much| a bunch of)?|is|any|are there any)(?: the)? (?:traffic|roads|accidents?)(?P<l>(?: (?:like|looking|bad|look|backed up|heavy|clear|jammed|moving))*)(?: (?P<h>on|at|over|across|through|in|near|by|around|to|into|going to|heading to|getting to|on the way to) (?P<w>.+?))?(?: (?:like|looking|bad|backed up|heavy))*(?: {WHEN}| out there| around here| near me)*", text)
    if not match or not re.search(r"traffic|accident", text, re.I) and not match["l"]:
        return None
    where = re.sub(rf"(?: (?:{WHEN}|like|looking|bad))+$", "", (match["w"] or "").strip(), flags=re.I)
    if not where or full(r"the (?:road|roads|way|highway|interstate)|town|here|my area|the area|general", where) or re.fullmatch(WHEN, where, re.I):
        return "url", "https://www.google.com/maps/@?api=1&map_action=map&layer=traffic"
    if re.search(r"\b(?:(?:web)?sites?|web ?page|page|pages|app|blog|store|shop|server|channel|substack|newsletter|account|network|api)\b", where, re.I):
        return None  # that's another kind of traffic
    if full(r"(?:to|into|going to|heading to|getting to|on the way to)", match["h"]):
        return "url", "https://www.google.com/maps/dir/?" + urlencode({"api": 1, "destination": where, "travelmode": "driving"})
    road = re.fullmatch(r"(?:the )?(?:i|interstate|highway|hwy|route|us|u\.s\.)?[\s-]*(\d{1,3})", where, re.I)
    if road:  # "how's traffic on 405"
        number = int(road[1])
        where = ("I-" if re.match(r"(?:the )?i\b|interstate", where, re.I) or number in INTERSTATES or number > 100 and number % 100 in BIG_ROADS else "Highway ") + road[1]
    return google(f"{re.sub(r'^the ', '', where, flags=re.I)} traffic")


def on_the_calendar(text):
    """"What news is coming out today?", "pull up the economic calendar for tomorrow": the reports that move the market, on a calendar."""
    shown = full(rf"{ASK}(?:show me|pull up|open(?: up)?|check|go to|let me see|see|look at|bring up|give me) (?:the |today's |tomorrow's |this week's )*(?:economic|econ|news) calendar(?P<w>(?: (?:for |on )?(?:{WHEN}))+)", text)
    match = full(rf"{ASK}(?:what|which|any|is there(?: any| a)?|are there(?: any)?|do we have(?: any| a)?|what kind of|what(?:'s|s| is| are)(?: the| any)?)(?P<x>(?: (?:big|major|important|high[\s-]impact|red[\s-]folder|economic|econ|macro|market[\s-]moving|market))*) (?P<n>news(?: events?)?|data|reports?|releases?|numbers|events?|folders?)"
                 rf"(?P<y>(?: (?:is|are|are there|is there|do we have|coming out|comes? out|out|coming|due|dropping|on the (?:economic )?calendar|scheduled|releasing|being released|hitting|to watch(?: out)?(?: for)?|for the market|in the morning))*)(?P<w>(?: (?:{WHEN}|before the (?:open|bell)|at {{0,1}}\d{{1,2}}(?::\d\d)?(?: ?[ap]\.?m\.?)?))*)", text) or full(
        rf"{ASK}what(?:'s|s| is)?(?P<x> on) the (?P<n>economic|econ|news) calendar(?P<y>)(?P<w>(?: (?:for |on )?(?:{WHEN}))*)", text)
    if not shown:
        if not match or not (match["x"].strip() or re.search(r"coming|comes? out|due|dropping|calendar|scheduled|releas|hitting", match["y"], re.I) or re.search(r"\bat \d|before the", match["w"], re.I) and match["n"].lower() != "events"):
            return None  # "any news today?" could be about anything
        if match["n"].lower() in ("events", "event", "numbers") and not re.search(r"econ|macro|market|impact|folder", match["x"], re.I):
            return None
    when = (shown or match)["w"].lower()
    day = re.search(r"\b(?P<n>next )?(?P<d>mon|tues|wednes|thurs|fri|satur|sun)day\b", when)
    if day:  # "what news is coming out Monday?"
        date = datetime.now() + timedelta(days=(["mon", "tues", "wednes", "thurs", "fri", "satur", "sun"].index(day["d"]) - datetime.now().weekday()) % 7)
        return "url", CALENDAR + f"?day={date:%b}{date.day}.{date.year}".lower()
    return "url", CALENDAR + ("?day=tomorrow" if "tomorrow" in when else "?week=next" if "next week" in when else "?week=this" if "week" in when else "?day=today")


def look_up(text, company=lambda name: False, now=None):
    """What to open or say, or None. text is what you said without "Shannon" and "please"."""
    text = re.sub(r"\s+", " ", text.replace("’", "'")).strip(" ,.?!")
    if not text or len(text.split()) > 24:
        return None
    hours = market(text, now)
    if hours:
        return "answer", ("say", hours)
    expires = expirations(text)
    if expires:
        return "answer", ("say", expires)
    levels = full(rf"{ASK}(?:(?:what(?:'s|s| is| are)|where(?:'s| is| are)|show me|pull up|check|look up|find)(?: the| today's)? )?(?P<w>max(?:imum)? pain|gamma (?:exposure|levels?|flip|walls?)|gex(?: levels?)?|dealer (?:gamma|positioning)|(?:call|put) walls?|zero gamma|vanna|charm|dark pool (?:prints|levels|activity)|open interest)(?: (?:at|today|right now|levels?))*(?: (?:on|for|in) (?P<n>[\w&. ]{{1,20}}?))?(?: (?:at|today|right now|for (?:today|this week|friday)))*", text)
    if levels and (not levels["n"] or company(levels["n"]) or re.fullmatch(r"SPX|SPY|QQQ|NDX|ES|NQ|IWM|VIX|the (?:s ?& ?p|nasdaq|market)|s ?& ?p(?: 500)?", levels["n"], re.I)):  # nobody has these but the sites that work them out
        name = levels["n"] or "SPX"
        return google(f"{name} {levels['w']} today")
    other = full(rf"{ASK}(?:when|what day)(?: does| do| is| are|'s| will)(?: the)? (?P<n>{OTHER_FUTURES}) (?:expir\w*|roll\w*)(?: over)?(?: (?:next|again|date|day))*", text) or full(rf"{ASK}(?:what(?:'s| is)|show me|check|look up) (?:the )?(?:(?:initial|day|intraday|maintenance|overnight) )*margins?(?: requirements?)? (?:on|for|to trade) (?P<n>{OTHER_FUTURES}|{INDEX_FUTURES})", text)
    if other:
        return google(f"{other['n']} futures {'margin requirement' if 'margin' in text.lower() else 'expiration date'}")
    return futures(text, now) or econ.asked(text) or how_is_it(text) or on_tv(text) or on_the_calendar(text) or weather(text) or traffic(text) or sun_and_tide(text) or sports(text) or coming_out(text, company) or exchanged(text) or trading_days(text) or language(text) or words(text)
