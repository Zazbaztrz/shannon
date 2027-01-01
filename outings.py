"""Trips, nights out, places to live and local help, however you put it:
"I need to find a bus for three people going to Portland", "I'm bored, find me something fun to do on Saturday",
"My hair is so long, find me a salon in San Jose".

look_up() opens the page where you'd look. Nothing is ever booked from here.
"""

import re
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import right_now


def google(query):
    return "https://www.google.com/search?" + urlencode({"q": re.sub(r"\s+", " ", query).strip()})


def maps(query):
    return "https://www.google.com/maps/search/?" + urlencode({"api": "1", "query": re.sub(r"\s+", " ", query).strip()})


def youtube(query):
    return "https://www.youtube.com/results?" + urlencode({"search_query": re.sub(r"\s+", " ", query).strip()})


UBER, LYFT = "https://m.uber.com", "https://www.lyft.com"

# ---------------------------------------------------------------- pieces of a sentence

DAYS = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
MONTHS = r"(?:january|february|march|april|may|june|july|august|september|october|november|december)"
DATE = re.compile(
    rf"\b(?:(?:the )?day after tomorrow|tonight|today|tomorrow(?: (?:morning|afternoon|evening|night))?|(?:this|next|the) weekend|(?:this |next |on )?{DAYS}(?: (?:this|next) week)?(?: (?:morning|afternoon|evening|night))?|"
    rf"(?:the )?\d{{1,2}}(?:st|nd|rd|th)(?: of)? (?:this month|next month|{MONTHS})|{MONTHS} (?:the )?\d{{1,2}}(?:st|nd|rd|th)?|the \d{{1,2}}(?:st|nd|rd|th)|\d{{1,2}}/\d{{1,2}}(?:/\d{{2,4}})?|"
    rf"(?:in|around|during|for|by|over) (?:early |mid[- ]?|late |the (?:beginning|start|middle|end) of )?(?:(?:the |this |next )?(?:spring(?! break)|summer|fall|winter)|(?-i:May)|{MONTHS.replace('may|', '').replace('|may', '')})(?! \d)|"
    r"christmas(?: eve| day)?|new year'?s(?: eve| day)?|thanksgiving|memorial day|labor day|(?:the )?fourth of july|valentine'?s day|easter|halloween|spring break|(?:this|next) (?:week|month|summer|winter|spring|fall))\b", re.I)
CAPITAL = r"(?-i:[A-Z][\w'&]*(?:-\w+)*)"
NOT_PLACES = (
    r"(?!(?-i:I|I'm|I'd|I'll|I've|A|An|The|My|We|We're|It|It's|Is|Are|Do|Does|Can|Could|Would|Will|Please|Find|Get|Show|What|Where|When|Which|Who|Any|And|But|Or|So|Also|There|This|That|These|Those|He|She|They|You|Your|Our|Some|One|Two|Three|Four|Five|"
    r"Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|January|February|March|April|May|June|July|August|September|October|November|December|Today|Tomorrow|Tonight|Christmas|Thanksgiving|Easter|Halloween|AM|PM|"
    r"Thai|Mexican|Italian|Chinese|Japanese|Indian|Korean|Vietnamese|Greek|Mediterranean|American|Cuban|Asian|Southern|Cajun|Caribbean|Lebanese|German|Irish|Brazilian|Peruvian|Ethiopian|Turkish|BBQ|Valentine's|Mother's|Father's|Easter|God|Mom|Dad|Claude?|"
    r"Economy|Premium|Business|First|Sedan|Hatchback|SUV|Compact|English|Spanish|Hindi|French|Uber|Lyft|Amtrak|Greyhound|Delta|United|Southwest|JetBlue|American Airlines|Spirit|Frontier)\b)")
CITIES = (  # typed or heard without a capital
    r"new york(?: city)?|nyc|los angeles|san francisco|san fran|san diego|san jose|santa rosa|santa clara|sacramento|oakland|fresno|berkeley|palo alto|mountain view|anaheim|long beach|las vegas|vegas|phoenix|seattle|portland|denver|dallas|houston|austin|"
    r"chicago|detroit|boston|philadelphia|philly|washington(?: d\.?c\.?)?|baltimore|atlanta|miami|orlando|tampa|nashville|new orleans|charlotte|raleigh|asheville|charleston|mount pleasant|summerville|north charleston|folly beach|isle of palms|kiawah|"
    r"lax|jfk|columbia|greenville|myrtle beach|hilton head|savannah|london|paris|toronto|vancouver|mexico city|cancun|sydney|berlin|rome|tokyo|dubai|delhi|new delhi|kuala lumpur|warsaw|nairobi")
NAME = rf"(?:(?:{CITIES})\b(?:, ?[a-z]{{2}}\b|,? {NOT_PLACES}{CAPITAL})?|{NOT_PLACES}{CAPITAL}(?:(?:,? | of | de | del )(?:{NOT_PLACES}{CAPITAL}))*(?: city| beach| island| springs| heights)?)"
FROM = re.compile(rf"\b(?:from|leaving(?: from| out of)?|departing(?: from)?|departs(?: from)?|out of|starting (?:from|in|at)|depart(?:ing)? in|leaves(?: from)?)\s+(?:the )?(?P<p>{NAME})", re.I)
TO = re.compile(rf"\b(?:to|towards?|into|(?:headed|heading|leaving|bound|depart(?:ing)?|flights?|buses|trains?) for|headed to|heading to|visit(?:ing)?|reach|arriving (?:in|at)|get to|destination(?: is)?)\s+(?:the )?(?P<p>{NAME})", re.I)
IN = re.compile(rf"\b(?:in|near|around|at|on|by|within|close to|outside(?: of)?|downtown|located (?:in|at|near)|across|over in)\s+(?:the )?(?:(?:city|town) of )?(?P<p>{NAME})(?P<more> (?:area|vicinity|neighborhood|region|downtown))?", re.I)
INSIDE = re.compile(rf"\bin\s+(?:the )?(?:(?:city|town) of )?(?P<p>{NAME})", re.I)
CITY_FIRST = re.compile(rf"\b(?P<p>{CITIES})\s+(?:(?:\w+ ){{0,2}})$", re.I)  # "some New York events"
NEARBY = re.compile(r"\b(?:near me|nearby|near here|close (?:by|to me)|around (?:here|me|town)|in (?:town|my area|the area)|local(?:ly)?|closest|nearest)\b", re.I)


def place_in(text, *patterns):
    for pattern in patterns:
        found = pattern.search(text)
        if found:
            return re.sub(r"[\s,]+$", "", found["p"])
    return ""


THE_WEEK_OF = re.compile(rf"\b(?:for|in|during|on|over)? ?(?:the )?(?P<n>first|1st|second|2nd|third|3rd|fourth|4th|last) week (?:of|in) (?P<m>{MONTHS})\b", re.I)


def a_week(match):
    """"The first week of February" is February 1 to February 7."""
    month, n = match["m"].capitalize(), match["n"].lower()
    long = {"february": 28, "april": 30, "june": 30, "september": 30, "november": 30}.get(month.lower(), 31)
    first = long - 6 if n == "last" else {"f": 1, "1": 1, "s": 8, "2": 8, "t": 15, "3": 15}.get("4" if n in ("fourth", "4th") else n[0], 22)
    return f" {month} {first} to {month} {first + 6}"


def when_in(text):
    found = DATE.search(text)
    return re.sub(r"^on ", "", found.group(), flags=re.I) if found else ""


ASK = (  # any of these before the thing you want
    r"(?:find|found|look(?:ing)?(?: up| into| around| at)?(?: for)?|search(?:ing)?(?: up)?(?: for)?|need(?:ing)?|want(?:ing)?|wanna|gotta|get(?:ting)?|book(?:ing)?|reserv(?:e|ing)|buy(?:ing)?|purchas(?:e|ing)|order(?:ing)?|rent(?:ing)?|"
    r"show|recommend|suggest|locat(?:e|ing)|pull(?:ing)? up|bring up|check(?:ing)?(?: out| on| for)?|see(?: if)?|seeing|(?:would|'d) (?:like|love|prefer)|interested in|in need of|in search of|after|browse|call(?:ing)?|contact|hail(?:ing)?|hire|give me|"
    r"is there|are there|any|where(?:'s| is| are| can| could)|know of|know|what|which|take(?: me)?|catch|grab|have|help(?: me)?(?: with| to)?|set up|schedule|visit|watch(?:ing)?|hear|listen(?:ing)?(?: to)?|go(?:ing)? (?:see|to|out|on)|require|set (?:me|us) up (?:with|for)|hop(?:e|ing) (?:for|to)|try(?:ing)?(?: to)?|ride|travel|play|in the mood for|finding|searching|hunt(?:ing)? for|request(?:ing)?|make (?:a |an |my )?(?:\w+ )?(?:reservations?|bookings?|appointments?)|making (?:a |an )?(?:reservation|booking|appointment))")
OPENING = re.compile(rf"\b{ASK}\b", re.I)

FOR_CLAUDE = re.compile(
    r"\b(?:write|rewrite|draft|explain|summari[sz]e|translate|essay|poem|story(?! \d| one| two| three| four)|joke|caption|slogan|e-?mails?|message|reply|respond|spreadsheet|(?:a|the) (?:table|list) of|budget|itinerary|(?:help me|can you|could you|please|let's|to|^) ?plan (?:a|an|my|our|the|out|me|for)|"
    r"codes?|coding|program(?:ming)?|function|apps?|website|web ?page|landing page|home ?page|dashboard|widget|charts?|graphs?|data(?:set|base)?|models?|machine learning|algorithm|api|reports?|memo|presentation|slides?|deck|clients?|advis[oe]rs?|advisory|portfolio|stocks?|shares?|etfs?|futures|"
    r"trades?|trading|earnings|markets?(?! (?:street|st\b|common))|economic|gdp|inflation|mortgage|interest rates?|calculate|compare|comparison|difference|pros and cons|should (?:i|we)(?! (?:go (?:to eat|for|out)|eat|get (?:food|dinner|lunch)|have dinner|grab dinner|do (?:in|around|for fun)))|how (?:do|does|did|can|could|should|would|to|come|is|are|was)|why|remind(?:er)?|calendar|meetings?(?! (?:with|up|my|a|some|friends?)\b)|homework|assignment|exam|quiz|study(?! (?:to|music|with|playlist|beats|songs)\b)|"
    r"names? for|ideas?|tips|advice|strategy|history of|definition|define|meaning of|recipes?|tabs?|window|files?|folder|documents?|photos?|screenshots?|desktop|button|settings|spam|inbox|logo|design|brand|resume|cover letter|interview|essay|paragraph|sentence|word|quote|reviews?|"
    r"handler|listener|simulation|simulator|tracker|planner|scraper|project|business(?! (?:conference|dinner|lunch|trip|class|travel|tickets?|seats?|hotel))|company|startup|industry|statistics|stats|percentage|average|probability|cancel(?:led)?|refund|delayed|late|missed|lost|status of|confirmation|receipt|invoice|did|was|were|had|used to|yesterday|last (?:night|week|month|year|time)|don't|didn't|doesn't|never|isn't|wasn't|won't|wouldn't|will not|do not|did not|not going to|decided not|decided against|no longer|cannot|can't|"
    r"(?:i|we) should|you think|news|brief me|update me|highlights|scores?|confirm(?:ed|ing)?|verify|get rid of|call off|gonna need|(?:have|got|there's|there is) (?:a|an|my) (?:\w+ )?reservation|do you (?:like|enjoy|do\b)|you like to|your (?:free|spare|own) time|due for|before i need|will i need|at what point|how (?:long|much time|far|many|often|soon|old|big|busy|low)|"
    r"(?:a|any|some|the best|an? easy|another) way to|in (?:my|the|this|that) (?:notes?|docs?|chat|code|sheet|table|conversation|thread|essay|story|scene)|afford|up to speed|caught up|job at|help me (?:pick|choose|decide|think)|couldn't|could not|shouldn't|haven't got|hasn't|aren't|weren't|ain't|"
    r"luggage|baggage|carry[- ]?ons?|polic(?:y|ies)|rules|restrictions|allowed|declined|transactions?|fraud\w*|account|track my|wait times?|"
    r"wake me|alert me|notify me|alarms?|timers?|let me know if|on my (?:list|calendar|schedule|agenda|phone|to do)|(?:do|did) (?:i|we) have|have i got|am i (?:going|doing|attending)|"
    r"(?:the|that|this) (?:first|second|third|other|last|same|previous) (?:one|option|place|restaurant|hotel|movie|event|flight)|(?:that|this|the) (?:restaurant|hotel|venue|landlord|apartment|property)(?! (?:in|near|on|at|closest|nearest)\b)|i find .+ (?:really|very|so|quite|pretty|too))\b", re.I)
MINE = re.compile(r"\b(?:my|our|his|her|their|this|that|these|those|given|following|provided|described|above|each|every|previous|first|second|upcoming earnings)\s+(?:\w+\s+){0,2}$", re.I)

# ---------------------------------------------------------------- the things themselves

BUS = r"(?:(?:grey ?hound|mega|flix|charter|shuttle|express|direct|city|one[- ]stop|night) ?)?(?:bus|buses|busses|coach)(?: (?:tickets?|trip|ride|schedules?|times?|routes?|seats?|passes|pass))?"
TRAIN = r"(?:amtrak|(?:(?:express|direct|commuter|night) )?trains?)(?: (?:tickets?|trip|ride|schedules?|times?|routes?|seats?|station))?"
FLIGHT = r"(?:flights?|fly(?:ing)?(?: me| us)?(?= (?:\w+ ){0,2}(?:to|from|out of|into) )|air ?fares?|(?:plane|airline|air|airplane) (?:tickets?|fares?|travel)|red[- ]?eyes?(?= (?:to|from|out of) )|(?:economy|premium economy|business|first)(?: class| premium)? (?:tickets?|seats?)|(?:one|1|round|two|return)[- ]?(?:way|trip) (?:\w+ ){0,2}tickets?)"
CLASS_WORDS = r"one[- ]?way|round[- ]?trip|return|non[- ]?stop|direct|first class|business(?: class)?|premium economy|economy(?: class)?|cheap(?:est)?|last minute|red ?eye"
CLASS = re.compile(rf"\b(?:{CLASS_WORDS})\b", re.I)
JUST_A_FLIGHT = re.compile(rf"(?:(?:{CLASS_WORDS}|a|an|\d+|one|two|three|four)\s+)+", re.I)
A_FEW = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "both": 2}
GOING = re.compile(rf"\b(?P<n>[2-9]|{'|'.join(A_FEW)})\s+(?:people|adults|passengers|travell?ers|tickets|seats|of us)\b|\bfor (?P<pair>(?:me and (?:my |a )?\w+|my \w+ and (?:me|i|myself)|a couple)(?! and\b|,))|\bfor (?P<k>[2-9]|{'|'.join(A_FEW)})(?=\s*(?:$|[,.?!]))", re.I)
AIRLINE = re.compile(r"\b(?:delta|southwest|american|united|jet ?blue|spirit|frontier|alaska|breeze|avelo|allegiant|air canada|british airways|lufthansa|emirates)(?: air(?:lines?|ways)?)?\b", re.I)
STAY = (
    r"(?:(?:\w+ star |cheap |nice |good |pet friendly |beachfront |luxury )?(?:hotels?|motels?|resorts?|hostels?|inns?|suites?|bed and breakfasts?|b and bs?|air ?bnbs?|vrbos?|vacation (?:rentals?|homes?|house)|beach house|cabins?|guest house|lodging|accommodations?)(?: rooms?| suites?)?|"
    r"(?:rooms?|houses?|homes?|places?|somewhere|someplace|property|apartment)(?: \w+){0,4}? (?:to stay|to sleep|to crash|to vacation|(?:where |that |which )?(?:i|we) can (?:stay|book|sleep))|(?:book|booking|reserve|reserving) (?:me |us )?(?:a |an |one |two )?(?:stay at a |stay in a |stay at an |nice |cheap |small |big )?(?:house|home|rooms?|place|stay|cottage|villa|condo)|stay (?:in|at) an? (?:nice |cheap |good )?(?:hotel|motel|resort|house|hostel|inn|cabin)|(?:a |one |two |three |1 |2 |3 )?(?:rooms?|bedrooms?) (?:at|in) (?:a |the )?(?:hotel|motel|resort|inn)|"
    r"(?:houses?|homes?|rooms?|places?) (?:for|to rent for|to accommodate) (?:\d+|one|two|three|four|five|six|a couple|me and|the two of us|just me)(?: (?:people|persons?|guests?|adults|of us|nights?))?|(?:houses?|homes?|places?) (?:to rent )?with (?:a |an )?(?:rating|\d\.\d|laundry service|[\w ]+ rating))")
RENTAL = (
    r"(?:(?:rental|hire) (?:cars?|vehicles?|vans?|trucks?|suvs?|sedan|convertible)|(?:car|truck|van|vehicle|suv) (?:rentals?|hire)|(?:cars?|trucks?|vans?|suvs?|vehicles?|sedans?|hatchbacks?|convertibles?|minivans?) (?:for rent|to rent|to hire|rental|rented|for my trip|for (?:a|the|my|our) (?:\w+ )?(?:trip|weekend|vacation))|"
    r"rent(?:ing)? (?:me |us |out )?(?:a |an |one |some )?(?:\w+[- ]){0,3}?(?:car|truck|van|suv|sedan|vehicle|hatchback|convertible|minivan|u-?haul|jeep|limo|limousine)|(?:car|truck|van) rented|(?:reserve|reserving|book|booking) (?:me |us )?(?:a |an |one |some )(?:\w+[- ]){0,2}?(?:car|van|suv|truck|sedan|vehicle|hatchback|convertible|minivan)|(?:car|truck|van|vehicle)(?= reservations?\b)|rent(?:ing)? (?:me |us )?(?:some |a set of )?wheels|(?<=reservation for a )(?:\w+ )?car|(?:cars?|vans?|trucks?|vehicles?) (?:available )?(?:for|to) rent(?:al)?|(?<=need a )car (?=(?:for|from|on|until|next|this|tomorrow|today)\b)|rental (?:\w+[- ]?(?:size)? )cars?|rented (?:\w+ )?cars?|cars? on rent|(?:compact|intermediate|full[- ]?size|mid[- ]?size|economy|standard) cars?(?= (?:in|at|from|for|on|to|near)\b))")
CAR_KIND = re.compile(r"\b(?:sedan|hatch ?back|suv|compact|economy|intermediate|mid[- ]?size|full[- ]?size|convertible|minivan|van|pickup truck|truck|jeep|luxury|electric|small|large|cheap)\b", re.I)
RIDE = r"(?:cabs?|taxi(?:s| cabs?)?|ubers?(?: ?(?:x|xl|pool|black|comfort))?|lyfts?|(?:car )?ride ?share|shared rides?|(?<!bike )(?<!bus )(?<!train )(?<!boat )(?<!cab )(?<!pony )(?<!horse )(?<!roller coaster )ride)(?: rides?)?"
HOME = (
    r"(?:(?:studio |loft |furnished |unfurnished |cheap |affordable |nice |new |spacious )*(?:apartments?|condos?|townhouses?|townhomes?|duplex(?:es)?|(?:flats?|studios?)(?= (?:for rent|to rent|in|near|under|downtown)\b))|places? (?:to (?:live|move into|(?:rent|buy|purchase)(?=[.,?!]|$| (?:in|near|with|under|that|around|for (?:me|us|under|less)|by|close)\b))|(?:that |where |in which )?(?:i|we) can (?:live|rent|buy|move into))|(?:somewhere|someplace) (?:new )?to live|"
    r"(?:rental |residential |new )?(?:house|houses|home|homes|property|properties|residence|residences|real estate|housing|pad|unit)(?: (?:listings?|for sale|for rent|to (?:buy|rent|live in|purchase|move into)))?|places? (?:for (?:rent|sale)|with (?:\w+ ){1,2}(?:bed|bath)(?:room)?s?|with (?:a )?garage)|places? buy|"
    r"(?:one|two|three|four|five|1|2|3|4|5)[- ]bed(?:room)?s?(?: \w+)?(?: (?:apartment|house|home|condo|place|unit))?)")
MOVIE = r"(?:movies?|films?|flicks?|cinema|documentar(?:y|ies)|rom[- ]?coms?|(?:comedy|drama|thriller|romance|horror|western|musical)(?= (?:to watch|starring|directed|with (?-i:[A-Z]))))"
GENRE_WORDS = r"(?:comedy|drama|horror|action|sci[- ]?fi|romance|romantic|thriller|mystery|animated|kids|family|country|pop|rock|jazz|christmas|sports?|music|live|art|food)"
GENRE = re.compile(r"\b(?:comedy|comed(?:ies|ic)|comic|funny|humou?rous|drama(?:tic)?|horror|scary|action|adventure|sci[- ]?fi|science fiction|romance|romantic|love story|rom ?coms?|thriller|suspense|mystery|animated|animation|anime|fantasy|family|kids|children'?s|documentary|western|war|musical|christmas|holiday|crime|superhero|sports?|classic|indie|foreign|biograph(?:y|ical)|biopic|new|old|imaginative|offbeat|black and white|spy|heist|zombie|martial arts|cartoon|non-?fiction|true story|feel ?good|sad|inspirational|mafia|gangster|courtroom|sports)\b", re.I)
SONG = r"(?:songs?|music|(?<!looney )(?<!loony )tunes?|(?:(?<=\ba )|(?<=some )|(?<=\bnew ))tracks?|albums?|playlists?)"
EVENT = (
    r"(?:(?:sports?|music|sporting|live|local|cultural|family|theater|theatre|free|fun|cool|interesting|good|upcoming|art|food|wine|beer|charity|community|kids|outdoor|comedy|jazz|rock|country|blues|pop|classical|hip hop|baseball|basketball|football|soccer|hockey|nba|nfl|mlb|nhl|college|minor league|entertaining|entertainment|exciting|nice|great|different|big) )*"
    r"(?:events?|concerts?|shows(?! (?:me|us|it|them|this|these|those|him|her|you|up|off|that|how|the|my|a|an|all|any)\b)|(?:comedy|live|magic|drag|light|fashion|art|talent|variety|broadway|music|theater|theatre|boat|car|air|dog|laser|holiday|christmas) show|(?:(?<=\ba )|(?<=\bthe )|(?<=another ))show(?! (?:me|us|it|them|this|that|how|of|on|about|up|notes|your)\b)|gigs?|festivals?|games?|match(?:es)?(?! (?:the|my|this|with|up)\b)|live music|theater|activities|(?:\ban? |\bfun |\bsome )activity|happenings|entertainment|(?:county|state|street|craft|book|art|renaissance|christmas) fairs?|fairs|parades?|fireworks|exhibits?|exhibitions?)|"
    r"what (?:can|could|should) (?:i|we|you|tourists|people) do(?: for fun)?(?= (?:in|around|near) )|what do (?:people|tourists|locals)(?: in [\w ]+)? do for fun|(?:things?|stuff|something|anything|somewhere|someplace)(?: (?:\w+ ){0,3}?)?(?: ?(?:to do|to go|to go and do|(?:i|we) (?:can|could) do|that's fun|fun for the kids))(?! list)|"
    r"(?:something|anything|somewhere) (?:(?:really |super |very )?(?:fun|interesting|exciting|entertaining)\b(?! (?:about|on|that happened|in (?:the|this|my)))|(?:cool|new|different|special)(?= (?:to (?:do|see|visit|try)|for (?:us|me|the kids)|tonight|this weekend|near|around)\b))|(?:anything|something|stuff|much|what(?:'s| is)?) (?:\w+ )?(?:going on|happening)(?= (?:in|near|around|tonight|this weekend|nearby|downtown)\b)|what (?:\w+ ){0,3}there is (?:\w+ )?to do|what (?:\w+ ){0,3}(?:is there|there is|are there) to do")
SIGHT = r"(?:(?:tourist |local |popular |free |famous |good |child[- ]friendly |kid[- ]friendly |family[- ]friendly |interesting |fun |cool |nice |museum |historical |beautiful )*(?:attractions?|sights|sightseeing|landmarks?|museums?|art galler(?:y|ies)|aquariums?|zoos?|theme parks?|amusement parks?|water parks?|botanical gardens?|national parks?|state parks?|(?:nice |good |local |new |big )?parks? (?:to|near|in|around|nearby)|(?<=visit a )park|(?<=visit some )parks|destinations?|tourist spots?|monuments?|historic(?:al)? (?:sites?|landmarks?|places)|plantations?)|places? of interest|places? (?:to (?:visit|see|go|explore|check out|tour|take (?:the )?(?:kids|family|my \w+))|worth (?:seeing|visiting)))"
FREE = re.compile(r"\b(?:free|no entry fee|without an? (?:entry|entrance) fee|free entry|child[- ]?friendly|kid[- ]?friendly|good for kids|family[- ]friendly|pet[- ]friendly|dog[- ]friendly|museums?|parks?|historical|outdoors?)\b", re.I)
EAT = (
    r"(?:(?:places?|spots?|somewhere|someplace|anywhere)(?: \w+){0,4}? (?:to (?:eat|dine|have (?:dinner|lunch|breakfast|brunch|a meal)|get (?:food|dinner|lunch|breakfast|a bite)|go (?:eat|for (?:dinner|lunch|food))|grab (?:food|dinner|lunch|a bite))|(?:where )?(?:i|we) can (?:eat|dine)(?: at)?)|"
    r"(?:\w+ )?(?:restaurants?|eater(?:y|ies)|diners?|steak ?houses?|bistros?|food (?:places?|spots?))|(?:go(?:ing)? |went )?out (?:to|for) (?:eat|dinner|lunch|brunch|breakfast|a meal|a bite)|(?:eat|dine|dining|eating) (?:out(?:side)?|somewhere)|(?:something|a bite|some food|anything)(?: \w+){0,3} to eat|eating (?:places?|spots?|establishments?|joints?)|(?<=some )(?:\w+ ){0,2}grub|(?:mexican|italian|chinese|japanese|thai|indian|korean|vietnamese|greek|mediterranean|french|southern|soul|cajun|asian|middle eastern|cuban|caribbean|spanish|vegan|vegetarian|cambodian|burmese|american) (?:food|cuisine|places?|spots?|joints?)|eat (?:some |a )?(?!out\b|at\b|in\b|somewhere\b|less\b|more\b|healthy|better\b|this\b|that\b|it\b)[a-z]+(?: [a-z]+){0,2}(?= (?:in|near|around) (?-i:[A-Z]))|where to (?:eat|dine|get (?:dinner|lunch|breakfast|food)|have (?:dinner|lunch|breakfast))|(?:get|grab|order|find) (?:me |us |myself |ourselves )?some (?:food|dinner|lunch|breakfast)|dining (?:places?|spots?)|places? where (?:i|we) can (?:get|have|eat|order|find|try)|where (?:can|could|should|would) (?:i|we|you) (?:go )?(?:to |for )?(?:eat|dine|get food|have dinner|grab dinner|dinner|lunch|breakfast|brunch))")
PRICE = [(r"\b(?:cheap|inexpensive|affordable|budget|low[- ]priced|not (?:too )?expensive)\b", "cheap"), (r"\b(?:average|moderate(?:ly)?|intermediate|medium|mid|reasonabl[ey])(?:[- ](?:priced?|range))?\b", "moderately priced"), (r"\b(?:fancy|upscale|expensive|high[- ]end|fine dining|luxurious)\b", "upscale"), (r"\bnice\b", "nice")]
FEATURE = re.compile(r"\b(?:outdoor seating|vegetarian|vegan|gluten[- ]free|live music|rooftop|waterfront|on the water|kid[- ]friendly|dog[- ]friendly|open late|take ?-?out|delivery|buffet|private room|happy hour|halal|kosher)\b", re.I)
CUISINE = re.compile(r"\b(?:mexican|italian|chinese|japanese|thai|indian|korean|vietnamese|greek|mediterranean|french|american|southern|soul food|cajun|seafood|sushi|pizza|bbq|barbecue|barbeque|burgers?|steak|tapas|ramen|pho|poke|breakfast|brunch|asian|oriental|middle eastern|lebanese|turkish|ethiopian|cuban|caribbean|jamaican|peruvian|brazilian|spanish|german|irish|filipino|latin|tex mex|fusion|noodles?|curry|dim sum|taqueria|bakery|dessert|wings|oysters?|vegetarian|vegan)\b", re.I)

# Everyday help nearby. The second list is personal enough that "I need a therapist" may be meant for a person or for
# Claude, so those only open Maps when you ask to find one or say where.
HELP = (
    r"(?:(?:hair|nail|beauty|tanning|unisex|barber) ?)?(?:salons?|barbers?|barber ?shops?)|hair ?(?:dressers?|stylists?|cutters?)|stylists?|hair ?cuts?|spas?|massages?|masseuses?|manicures?|pedicures?|facials|(?<=a )facial(?! \w)|tattoo (?:shops?|artists?|parlou?rs?)|"
    r"mechanics?|auto (?:shops?|repair)|body shops?|car wash(?:es)?|oil changes?|tire shops?|tow (?:trucks?|service)|locksmiths?|plumbers?|electricians?|handym[ae]n|roofers?|painters?|contractors?|landscapers?|lawn (?:service|care)|exterminators?|pest control|"
    r"house ?keepers?|(?:house |maid )?cleaning services?|cleaning lad(?:y|ies)|maids?|(?<!biggest )(?<!market )(?<!top )(?<!stock )(?<!big )movers?|moving compan(?:y|ies)|storage units?|dry cleaners?|laundromats?|tailors?|seamstress(?:es)?|cobblers?|shoe repair|(?:(?:phone|computer|screen|appliance|ac|a\.?c\.?|watch|shoe|bike|car|auto|jewelry|roof|tv) )?repair (?:shops?|places?|services?|compan(?:y|ies)|guys?|m[ae]n)|(?:phone|computer|screen|appliance|ac|watch|shoe|bike|jewelry) repairs?|(?:car|auto) detail(?:ing|ers?)|"
    r"photographers?|florists?|wedding (?:venues?|planners?)|venues?|caterers?|djs?|personal trainers?|gyms?|yoga (?:classes|studios?)|dance (?:classes|studios?)|martial arts|swim(?:ming)? lessons?|golf (?:lessons?|courses?)|driving ranges?|bowling alleys?|"
    r"tutors?|day ?cares?|babysitters?|nann(?:y|ies)|dog (?:walkers?|groomers?|sitters?|parks?|trainers?)|groomers?|pet (?:sitters?|boarding)|kennels?|vets?|veterinarians?|notar(?:y|ies)(?: public)?|gas stations?|atms?|car chargers?|charging stations?|parking(?: garages?| lots?| spots?)?|urgent care|pharmac(?:y|ies)")
PERSONAL_HELP = (
    r"(?:(?:family|marriage|couples?|mental health|physical|occupational|speech|massage) )?(?:therapists?|therapitsts?|therapy|counsel(?:l)?ors?|counseling)|psychologists?|psychiatrists?|doctors?|(?:primary care |family )?physicians?|dentists?|orthodontists?|dermatologists?|pediatricians?|optometrists?|ophthalmologists?|general practitioners?|neurologists?|urologists?|eye doctors?|"
    r"chiropractors?|cardiologists?|gynecologists?|ob ?-?gyns?|allergists?|podiatrists?|surgeons?|specialists?|clinics?|hospitals?|(?:\w+ )?lawyers?|attorneys?|accountants?|cpas?|churches|a church|mosques?|synagogues?")
LOCATE = re.compile(r"\b(?:find(?:ing)?|look(?:ing)? (?:up |around )?for|search(?:ing)?(?: for)?|locate|near me|nearby|close by|closest|nearest|around here|in (?:town|my area|the area)|is there|are there|know of|recommend|pull up|show)\b", re.I)
KIND_WORDS = re.compile(r"\b(?:unisex|family|good|great|best|cheap|affordable|female|male|kids?|children'?s|pediatric|emergency|mobile|24 hour|walk[- ]in|licensed|top rated|highly rated|nice|local|private|trusted|reliable|couples?|marriage|deep tissue)\b", re.I)


def sentences_of(text):
    return [part.strip(" ,.?!") for part in re.split(r"(?<=[.?!])\s+|(?<=\w)\?\s*", text) if part.strip(" ,.?!")]


SITE_NAMED = re.compile(r"\b(?:you ?tube|spotify|apple music|netflix|hulu|disney plus|prime video|hbo|google|safari|chrome|reddit|tik ?tok|instagram|facebook|twitter|amazon|tradingview|gmail|snapchat|linkedin|discord|slack|threads|wikipedia|pinterest|zillow|expedia|ticketmaster|stubhub)\b", re.I)
A_QUESTION = re.compile(r"^(?:(?:so|and|but|ok|okay|well|hey|hi)[\s,]+)*(?:what|which|who|whose|whom|when|how|why|is|are|am|was|were|do|does|did|has|have|had|should|shall|may|might|must|isn't|aren't|don't|doesn't|didn't)\b", re.I)
FINE_QUESTION = re.compile(  # "what are some good", "is there a", "do you know of any": the thing itself comes right after
    r"^(?:(?:so|and|but|ok|okay|well|hey|hi)[\s,]+)*(?:"
    rf"(?:what|which)(?: new)? {GENRE_WORDS}|"
    r"(?:what|which)(?:'s| is| are| would be| might be)?(?:(?: |^)(?:a|an|the|some|any|good|best|better|great|nice|fun|cool|other|kinds? of|sorts? of|types? of|popular|cheap|local|nearby|interesting|new|top|rated|different|free|are|really|very|closest|nearest|next|[a-z]+est|\d+|\w+ star|(?-i:[A-Z])\w+|cute|decent|famous|child[- ]friendly|family|kids?|round ?-?trip|one ?-?way|direct|cheap(?:est)?|touristy?|upcoming|\w+ friendly))*|am i able to\b.*|"
    r"(?:is|are) there(?: \w+){0,4}|(?:do|does|did) (?:you|anyone|anybody|we) (?:know|have|happen to know|see)\b.*|are you (?:able|going) to\b.*|(?:do|would|will|could|can|may|might) you\b.*|may i\b.*|have you (?:got|heard of|seen)\b.*|"
    r"(?:do|does) (?:i|we) (?:want|need)\b.*|when(?:'s| is| does| do)(?: the)?(?: next| first| last)?(?: \w+)?|(?:who|what)(?:'s| is| has| does)(?: a| an| the)?(?: good| best| top| closest| nearest)?|how about(?: \w+){0,3}|what about(?: \w+){0,3})\s*$", re.I)


# Someone who may be in danger is talking to Claude, whatever else the words say.
IN_TROUBLE = re.compile(r"\b(?:suicid\w*|kill(?:ing)? (?:my|her|him|them)sel\w+|hurt(?:ing)? myself|harm(?:ing)? myself|self[- ]harm\w*|cut(?:ting)? myself|end(?:ing)? (?:my life|it all)|(?:don't|do not) want to (?:live|be alive|be here|wake up)|(?:want|going) to die|overdos\w+|better off (?:dead|without me)|(?:no|any) reason to live|can't go on)\b", re.I)


PLAIN = set(  # words that say nothing about which movie or song
    "a an the some any more of for to me us my i i'd i'll i'm we you your it is are was be been find get got see watch watching hear listen listening play playing want wanna need like love enjoy look looking search searching show pull up put on good great best nice cool "
    "really very just please can could would will do does did have has had help with in at by from and or but so also maybe perhaps preferably something anything there this that these those what which who another other new one two few couple several bunch lot lots kind type sort "
    "out about around online if where when how make made give recommend suggest check discover explore interested mood hoping try trying buy purchase tickets ticket book reserve regular entire whole favorite top popular right now today tonight tomorrow".split())


def described(sentence, thing):
    """The telling words right before a thing: "find me some alternative country songs" -> "alternative country"."""
    best = ""
    for found in re.finditer(rf"\b{thing}(?![\w-])", sentence, re.I):
        words = re.sub(r"[^\w'&\- ]", " ", sentence[:found.start()]).split()[-5:]
        kept = []
        while words and words[-1].lower() not in PLAIN and not words[-1].isdigit():
            kept.insert(0, words.pop())
        while kept and re.search(r"(?:ed|ing)$", kept[0]) and kept[0].islower():
            kept.pop(0)
        best = max(best, re.sub(r"'s$", "", " ".join(kept)), key=len)
    return best


def city_before(ask):
    found = CITY_FIRST.search(ask[0][:ask[1].start()])
    return found["p"] if found else ""


BOOKING = re.compile(r"\s+(?:reservations?|bookings?|appointments?)\b", re.I)
MAKE = re.compile(r"\b(?:mak(?:e|ing)|do(?:ing)?|set(?:ting)?(?: up)?|schedul(?:e|ing)|need|want|get|book|have|like|plac(?:e|ing))\b", re.I)


def asked_for(sentences, thing, bare=6):
    """The sentence that asks for the thing, or None. A few words on their own ("cheap flights to Miami") count too."""
    pattern = re.compile(rf"\b(?P<it>{thing})(?![\w'-])", re.I)
    for sentence in sentences:
        for found in pattern.finditer(sentence):
            before = sentence[:found.start()]
            if re.match(r"(?:'s)? (?:titles?|names?|lyrics|quotes?|scripts?|plots?|posters?|themes?|review|ideas?|planning|planner|management|industry|business|software|systems?|apps?|website|owners?|managers?|stocks?|compan(?:y|ies)|chains?|franchises?|licen[sc]es?|jobs?|types?|genres?|logs?|handlers?|horizon|score|data|tables?|columns?|rows?|pages?|sections?|fields?|feeds?|streams?|loops?|queues?|schemas?|endpoints?|class(?:es)?|objects?|cards?|charts?|classification|description|recommendations?|features?|number|list)\b", sentence[found.end():], re.I) or re.search(r"\b(?:number|list|lists|sequence|order|names?|sort|series|set|winner|part|end|start|beginning|chronology|cause|date|outcome|result) of (?:\w+ ){0,2}$", before, re.I):
                continue
            after = sentence[found.end():]
            if A_QUESTION.match(sentence) and (re.match(r"\s*(?:where|that|who|in which) (?:the|a|he|she|they|everyone)\b|\s+(?:has|had|won|wins|made|makes|owns|did|was|were|holds|contains|should|would|will|(?:is|are) (?!playing|showing|out|available|on\b|good|there|in\b|near|at\b|currently|now|coming|open|being|best|closest|happening|going|nearby|around|better|worth|like|similar|free|cheap|this|tonight|running|scheduled|planned)\w+)\b", after, re.I) or re.search(r"^(?:what|which|who)(?:'s| is| was)? the$", before.strip(), re.I)):
                continue  # "what's the movie where the guy forgets everything", "which museum has the Mona Lisa"
            if MINE.search(before) and not re.search(r"\bfor (?:my|our|his|her) \w*\s*$", before, re.I):
                continue
            if FOR_CLAUDE.search(sentence) or A_QUESTION.match(sentence) and before.strip() and not FINE_QUESTION.match(before):
                continue
            if re.search(r"\b(?:booking|reservation)s? (?:for|at|in|on) (?:a |an |the |one |\d+ )?(?:\w+ )?$", before, re.I):
                return sentence, found
            if BOOKING.match(sentence[found.end():]) and (MAKE.search(before) or len(sentence.split()) <= 4):
                return sentence, found
            if bare and len(before.split()) <= 2 and len(sentence.split()) <= 14 and re.fullmatch(r"(?:(?:a|an|any|some|cheap|cheapest|good|nice|\d+|one|two)\s+)*", before, re.I) and re.match(r"\s+(?:in|near|to|from|for|at|on|around|by|under|with)\b", after, re.I) and not re.search(r"\b(?:is|are|was|were|has|have|will|would|should|can|costs?|seems?|went|got|made|makes?|need|needs)\b", after, re.I) and (IN.search(sentence) or TO.search(sentence) or FROM.search(sentence) or NEARBY.search(sentence) or DATE.search(sentence)):
                return sentence, found
            if OPENING.search(before) or re.match(rf"{ASK}\b", found["it"], re.I) or thing == FLIGHT and (len(sentence.split()) <= 5 or re.match(r"\s+(?:to|from)\s", after)) and JUST_A_FLIGHT.fullmatch(before) or (bare and len(sentence.split()) <= bare and (IN.search(sentence) or TO.search(sentence) or FROM.search(sentence) or NEARBY.search(sentence) or DATE.search(sentence))):
                return sentence, found
    return None


TASK = (  # "Describe ...", "Given a list of ...": work for Claude, never a search
    r"^(?:(?:hey|hi|ok|okay|so|well|please|now|and|also|can you|could you|would you|i want you to|i need you to|i'd like you to|as an? [\w' -]{3,40},)[\s,]+)*(?:"
    r"(?:re)?write|compose|create|generate|describe|explain|summari[sz]e|identify|determine|decide|classify|categori[sz]e|name|list|brainstorm|outline|analy[sz]e|evaluate|calculate|compute|convert|translate|define|discuss|contrast|predict|edit|proofread|"
    r"paraphrase|rephrase|given|in this|for this task|you(?:'ll| will| need| have| must| should| are)|ask the|tell me (?:about|why|how|more)|construct|design|develop|formulate|provide|produce|propose|come up with|imagine|pretend|think of|act as|draft|build|replace\b.+\b(?:with|by)|remember|remind|estimate|your task|the (?:input|output|task|goal)|order (?:the|these|those|all)|sort|rank|"
    r"give (?:me |us )?(?:a |an |some |the |\d+ |two |three |four |five |ten )?(?:\w+ )?(?:examples?|reasons?|ways?|ideas?|tips|facts|synonyms?|list|names?|summary|overview|explanation|suggestions? for)"
    r"%s)\b")
FOR_ASSISTANT = re.compile(TASK % "", re.I)
CHANGE_IT = re.compile(TASK % r"|change|update|fix|add|put(?! on (?:some |a |the )?(?:[\w']+ ){0,3}(?:music|songs?|tunes?|playlist|album|movie|show)\b)|compare|make (?:me )?(?:a|an|the)(?! (?:\w+ ){0,2}(?:reservations?|bookings?|appointments?)\b)", re.I)
OPINION = re.compile(r"^(?:(?:hey|hi|please|can you|could you|would you)[\s,]+)*(?:suggest|recommend|give me|propose)\b", re.I)


PLEASE = r"(?:(?:hey|hi|ok|okay|so|now|and|please|can you|could you|would you|will you|can i|could i|help me|go ahead and|just|quickly)[\s,]+)*"
FIND_ME = rf"{PLEASE}(?:(?:find|get|show|give|tell|bring|pull up|bring up|look up|look for|search(?: for)?|locate|check(?: for)?|see|list|read(?: me)?|provide(?: me with)?|have|what(?:'s|s| is| are)(?: on)?|when(?:'s|s| are)|i(?:'m| am) looking for|looking for|i (?:need|want)|i'd like|need|want|do you have)(?: me| us)?(?: a list of)?(?: up)? )?"
CLOSE_BY = r"(?:near ?by|near (?:me|here|by)|around (?:here|me|town)|close ?by|close to (?:me|here)|in (?:the|my|our|this) (?:area|neighborhood|city|town)|in town|locally|here)"
SCREEN = r"(?:(?:movie )?theat(?:er|re)s?|cinemas?|movie houses?|multiplex|movies|imax|big screen|drive-?in)"
A_THEATER = rf"(?:(?:{CAPITAL} |& )+(?-i:Theat(?:er|re)s?|Cinemas?|Cineplex|Drive-?[Ii]n|Drafthouse)(?: {CAPITAL})*|(?-i:AMC|Regal|Cinemark|IMAX|Alamo Drafthouse|Cinebarre)(?: (?:{CAPITAL}|\d+))*)"
AT_A_SCREEN = rf"(?:(?:at|in|on|near) (?:the |a |an |any |my |our )?(?:nearest |closest |local |nearby )*{SCREEN}(?: {CLOSE_BY})?|{CLOSE_BY}|anywhere {CLOSE_BY})"
MOVIE_TIMES = r"(?:movie|film|cinema|movie theat(?:er|re)) (?:times?|schedules?|show ?times?|listings?|showings?)|show ?times?|movies? show ?times?"
A_FILM = rf"(?:the |a |an )?{CAPITAL}(?:[\s:,-]+(?:(?-i:[A-Z\d])[\w':&.!-]*|of|the|and|in|to|a|an|for|on|with|at|is|it))*"
A_TITLE = rf"(?:(?:The|A|An) {CAPITAL}(?:[\s:,-]+(?:(?-i:[A-Z\d])[\w':&.!-]*|of|the|and|in|to|a|an|for|on|with|at|is|it))*|{CAPITAL}(?:[\s:,-]+(?:(?-i:[A-Z\d])[\w':&.!-]*|of|the|and|in|to|a|an|for|on|with|at|is|it)){{2,}})"  # long enough that it isn't a person or a team
SPAN = rf"(?:(?:on |for |at |around |this |in )?(?:{DATE.pattern}|right now|now|later|(?:\d{{1,2}}|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|noon)(?:[:.]\d\d)? ?(?:am|pm|a\.m\.?|p\.m\.?|o'?clock)?|(?:an|one|two|three|a few|\d+) (?:seconds?|minutes?|hours?|days?)))"


WRITTEN = r"(?:the |a |an )?[\w'][\w':&.!-]*(?: [\w':&.!-]+){0,9}?"  # a title that came out without capitals. Only next to a theater
NOT_A_TITLE = re.compile(  # "is he at the movies?"
    r"(?:it|he|she|they|we|i|you|that|this|there|here|any(?:one|body|thing)?|every(?:one|body|thing)|some(?:one|body|thing)?|what|who|my|your|our|his|her|their|these|those|people|kids|food|popcorn|parking|(?:the|a|an) (?:bathroom|restroom|popcorn|food|line|parking|kids?|party|date|seats?|tickets?|people|movie|film|show)|movies?|films?)\b(?!:).*", re.I)
THE_SCREEN = rf"(?:the |a |any |my |our )?(?:nearest |closest |local |nearby )*{SCREEN}(?: {CLOSE_BY})?"
A_BUILDING = rf"(?:the |a |any |my |our )?(?:nearest |closest |local |nearby )*(?:(?:movie )?theat(?:er|re)s?|cinemas?|movie houses?|multiplex(?:es)?|drive-?ins?)(?: {CLOSE_BY})?"
SOME_MOVIES = re.compile(rf"{FIND_ME}(?:the |a )?(?:(?:schedule|times|listings?|show ?times?|line-?up) (?:for|of) )?(?:the |some |any )?(?:(?:nearby|local) (?P<g>(?:[\w-]+ ){{0,3}})(?:movies|films)|(?P<g2>(?:[\w-]+ ){{0,3}})(?:movies|films) {CLOSE_BY})(?: (?:playing|showing))?(?: {SPAN})*", re.I)


def movie_times(text):
    """"What are the movie times nearby?", "Is Wicked playing near me?", "the schedule at Terrace Theater"."""
    text = text.strip(" .?!")
    when = when_in(text)
    some = SOME_MOVIES.fullmatch(text)
    if some and all(GENRE.fullmatch(word) for word in (some["g"] or some["g2"] or "").split()):
        return google(f"{some['g'] or some['g2'] or ''} movies playing near me {when}")
    text = re.sub(r"(?:,| )+(?:look )?like$", "", text)
    asked = re.fullmatch(rf"{FIND_ME}(?:the |some |today's |tonight's |local )*(?:(?P<x>{A_FILM}(?:'s)?) )?(?:{MOVIE_TIMES})(?P<rest>(?: .+)?)", text, re.I)
    if asked and not (asked["x"] and (NOT_NAMES.match(asked["x"]) or not re.search(r"(?-i:[A-Z\d])[\w'&.!-]*$", asked["x"]))):
        rest = re.sub(rf"\b(?:{SPAN}|movies?|films?)\b", " ", asked["rest"], flags=re.I)
        rest = re.sub(r"\s+", " ", re.sub(rf"^(?:\W|\b(?:{CLOSE_BY}|for|of|at|in|near|on|the|a)\b)+|(?:\W|\b(?:{CLOSE_BY}|for|at|in|on)\b)+$", "", rest, flags=re.I)).strip()
        name = asked["x"] or (rest if re.match(r"(?-i:[A-Z\d])", rest) else "")
        if not name:
            return google(f"{rest if re.fullmatch(GENRE.pattern + r'(?: .*)?', rest, re.I) else ''} movies playing near me {when}") if not rest or re.fullmatch(GENRE.pattern + r"(?: .*)?", rest, re.I) or re.fullmatch(rf"(?:nearest |closest |local )*{SCREEN}", rest, re.I) else None
        if re.search(r"\b(?:theat(?:er|re)s?|cinemas?|cineplex|amc|regal|cinemark|imax|drafthouse|cinebarre|drive-?in)\b", name, re.I):
            return google(f"movies playing at {name} {when}")
        return google(f"movies playing in {name} {when}" if re.search(rf"\b(?:in|near|around) (?:the )?{re.escape(name)}", asked["rest"]) else f"{name} showtimes {when}")
    there = (
        re.fullmatch(rf"{FIND_ME}(?:the |a )?(?:schedule|times|line-?up|listings?|movies|films) (?:for|of|at) (?:the )?(?P<t>{A_THEATER})(?: {SPAN})*", text, re.I)
        or re.fullmatch(rf"{PLEASE}(?:tell me |find out |check |see )?(?:what(?:'s|s| is)?|which|any)(?: (?:kind of |other )?(?:\w+ )?(?:movies|films))?(?: (?:are|is|do they have))?(?: (?:playing|showing|on|out))? (?:at|in) (?:the )?(?P<t>{A_THEATER})(?: {SPAN})*", text, re.I))
    if there:
        return google(f"movies playing at {there['t']} {when}")
    film = (
        re.fullmatch(rf"{PLEASE}(?:is|are) (?P<m>{A_FILM}) (?:still |even )?(?:(?:playing|showing|out|on)(?: {SPAN})* {AT_A_SCREEN}|(?:playing|showing)(?: {SPAN})* (?:at|in) (?:the )?(?P<t>{A_THEATER}))(?: {SPAN})*", text, re.I)
        or re.fullmatch(rf"{PLEASE}(?:(?:find|get|show|take|check)(?: me)?(?: to)? |(?:what|where|which)(?:'s|s| is| are)? )?(?:the |a |any )?(?:nearest |closest |local )*{SCREEN}(?: {CLOSE_BY})?,? (?:that |which |where |is |are |that's |currently )*(?:playing|showing|plays?|shows?|has|have|running|runs) (?P<m>{A_FILM})(?: {SPAN})*(?P<t>)", text, re.I)
        or re.fullmatch(rf"{PLEASE}(?:when|what times?|where)(?:'s|s| is| does| will) (?P<m>{A_TITLE})(?: be)? (?:playing|showing|play|start)(?: (?:at|in) (?:the )?(?P<t>{A_THEATER}))?(?: {SPAN})*", text, re.I)
        or re.fullmatch(rf"{PLEASE}(?:is|are) (?:any|there an?y?|a|an) (?:{SCREEN})(?: {CLOSE_BY})? (?:still )?(?:playing|showing) (?P<m>{A_FILM})(?: {SPAN})*(?P<t>)", text, re.I)
        or re.fullmatch(rf"{PLEASE}(?:when(?:'s|s| is| does| can i see)|what times?(?: is| does| can i see)|where(?:'s|s| is| can i (?:see|watch|catch))) (?P<m>{A_FILM})(?: (?:playing|showing|play|start|on))?(?: {SPAN})* {AT_A_SCREEN}(?: {SPAN})*(?P<t>)", text, re.I)
        or re.fullmatch(rf"{PLEASE}(?:(?:(?:i|we) (?:want|wanna|need|would (?:like|love)|'d (?:like|love))|i'd (?:like|love)|let's go|take me|going)(?: to)? )?(?:go )?(?:see|watch|catch) (?P<m>{A_FILM})(?: {SPAN})* (?:at|in|on) (?:the |a |any )?(?:nearest |closest |local |nearby )*{SCREEN}(?: {CLOSE_BY})?(?: {SPAN})*(?P<t>)", text, re.I))
    if not film:
        film = (
            re.fullmatch(rf"{PLEASE}(?:when|what times?|where)(?:'s|s| is| does| will| are) (?P<m>{WRITTEN})(?: be)? (?:playing|showing|play|start|starting) (?:at|in|on) {THE_SCREEN}(?: {SPAN})*(?P<t>)", text, re.I)
            or re.fullmatch(rf"{PLEASE}(?:is|are) (?P<m>{WRITTEN})(?: (?:still|even|out|already|playing|showing))* (?:in (?:the )?(?:(?:movie )?theat(?:er|re)s|cinemas)|at the (?P<at>movies|cinema|movie theater))(?: (?:yet|now|already|still|{CLOSE_BY}|{SPAN}))*(?P<t>)", text, re.I)
            or re.fullmatch(rf"{PLEASE}(?:(?:find|get|show|take|check)(?: me)?(?: to)? |(?:what|where|which)(?:'s|s| is| are)? )?{A_BUILDING},? (?:that |which |where |is |are |that's |currently )*(?:playing|showing|plays?|shows?) (?P<m>{WRITTEN})(?: {SPAN})*(?P<t>)", text, re.I))
        kind = film and re.fullmatch(r"(?:(?P<g>(?:[\w-]+ ){1,3}))?(?:movies|films)", film["m"], re.I)
        if kind and all(GENRE.fullmatch(word) for word in (kind["g"] or "").split()):  # "the nearest theater showing horror movies"
            return google(f"{kind['g'] or ''} movies playing near me {when}")
        if film and (NOT_A_TITLE.fullmatch(film["m"]) or re.fullmatch(rf"(?:{SPAN}|{CLOSE_BY})", film["m"], re.I) or film.groupdict().get("at") and len(film["m"].split()) < 2):  # "is Katie at the movies?"
            return None
    if not film or NOT_NAMES.match(film["m"]) or re.fullmatch(right_now.TEAM, film["m"], re.I):
        return None
    return google(f"{film['m']} showtimes {film['t'] or ''} {when}")


WORKS = {  # what it is: where to look, and what to add
    r"songs?|tracks?|tunes?": ("youtube", "song"), r"albums?|soundtracks?|e\.?p\.?|lp|mixtapes?|playlists?": ("youtube", None), r"trailers?|music videos?": ("youtube", None),
    r"movies?|films?": ("google", "movie"), r"(?:tv|television) (?:shows?|series|programs?|programmes?)|shows?|series|sitcoms?|documentar(?:y|ies)|docuseries|animes?|cartoons?": ("google", None),
    r"books?|novels?|biograph(?:y|ies)|memoirs?|autobiograph(?:y|ies)|textbooks?|audiobooks?|poems?|comics?|comic books?|manga|magazines?": ("google", None), r"sagas?|trilog(?:y|ies)": ("google", None), r"podcasts?": ("google", None),
    r"video ?games?|games?|board games?": ("google", None), r"musicals?|plays?|operas?": ("google", None),
    r"paintings?|photographs?|artworks?|sculptures?|album covers?|posters?": ("images", None), r"creative works?|works?(?: of art)?|titles?": ("google", ""),
}
KINDS_OF_WORK = "|".join(sorted(WORKS, key=len, reverse=True))
CALLED = r"(?:called|named|titled|entitled|by the (?:name|title)(?: of)?|(?:with|that has) the (?:name|title))"


WHERE_TO_WATCH = re.compile(rf"{PLEASE}(?:where|how) (?:can|could|do|would) (?:i|we|you|people) (?:watch|stream) (?:the (?:movie|film|show|tv show|series) )?(?P<n>{A_FILM})(?: online| for free| tonight| right now| at home)*", re.I)


def a_work(text):
    """"Find me the book called Project Hail Mary", "look up the song Tennessee Whiskey": something by its name, on the site that has it."""
    text = text.strip(" .?!")
    watch = WHERE_TO_WATCH.fullmatch(text)
    if watch and not NOT_NAMES.match(watch["n"]):
        return google(f"where to watch {watch['n']}")
    wants = rf"{PLEASE}(?:(?:find|get|show|look up|look for|search(?: for)?|locate|pull up|bring up|i(?:'m| am) looking (?:for|to find)|looking for|i (?:need|want|wish)|i'd like|we (?:need|want)|need|want|wish|where (?:can|could|do|would) i (?:find|get|see|watch|buy|read|play|view|stream|hear|listen to)|how (?:can|do) i (?:find|get|watch|see|play)|watch|see|hear|listen to|play|read|do you have)(?: me| us)?(?: to (?:find|see|get|look up|watch|read|hear|listen to|play|buy))?(?: up)?(?: for)?[\s,]+)"
    named = re.fullmatch(rf"{wants}(?:the |a |an |that |this )?(?:new |old |classic |latest |original )?(?P<k>{KINDS_OF_WORK})(?P<c>[\s,:]+{CALLED}|(?<=trailer) (?:of|for|to)|(?<=soundtrack) (?:of|for|to|from))?[\s,:]+(?P<n>\S.*)", text, re.I)
    if named and (named["c"] or re.match(r"(?:the |a |an )?(?-i:[A-Z\d])", named["n"])) and len(named["n"].split()) <= 12 and not re.match(r"(?:i|we|that|about|where|when|who|by|from|on|in|for|with|of|like|i'm|we're|I'm|I was|I've)\b", named["n"]):
        name, kind = named["n"], named["k"].lower()
        if re.fullmatch(r"series", kind) and re.match(r"\d", name) or re.fullmatch(r"games?", kind) and re.match(r"\d(?:\s|$)", name):
            return None  # "the Series 65 pass rate" and "game 7" are names already
    elif (game := re.fullmatch(  # "the extreme Ghostbusters game"
            rf"{wants}(?:the |that |a |an )(?P<n>(?!(?:next|last|first|latest|best|good|new|whole|full|right|same|other|final|current|big|home|away|upcoming|only|main|cool|fun|free|great|nice|entire)\b)(?:(?-i:[a-z])[\w'-]* ){{1,2}}(?-i:[A-Z])[\w'-]*(?: [\w'-]+){{0,4}}) (?P<k>(?:video )?game)", text, re.I)) and not re.search(rf"\b{right_now.TEAM}\b", game["n"], re.I):
        name, kind = game["n"], game["k"].lower()
    else:
        last = re.fullmatch(rf"{wants}(?:the |a |an |some |that )?(?P<n>(?:the |a |an )?(?-i:[A-Z\d]).*?)(?:'s)?,? (?:the (?P<the>)|(?=(?-i:[a-z])))(?P<k>{KINDS_OF_WORK})", text, re.I)  # "Looney Tunes" and "The Jungle Book" are whole names
        if not last or len(last["n"].split()) > 10 or re.search(r"\b(?:my|our|your|that|which|who|i|we)\b", last["n"]) or re.fullmatch(r"(?:works?|titles?|plays?|series)", last["k"], re.I):
            return None
        name, kind = last["n"], last["k"].lower()
    site, more = next(goes for kinds, goes in WORKS.items() if re.fullmatch(kinds, kind, re.I))
    if kind.startswith("e") and kind.replace(".", "") == "ep":
        kind = "EP"
    words = f"{name} {kind if more is None else more}".strip()
    return youtube(words) if site == "youtube" else "https://www.google.com/search?" + urlencode({"q": words, "udm": 2}) if site == "images" else google(words)


KIND_OF_TABLE = re.compile(
    r"\b(?P<k>(?P<spot>(?:oyster|sushi|wine|tapas|raw|sports|rooftop|cocktail|hotel|salad|dive) bar|brasserie|bistro|osteria|trattoria|taverna|tavern|pub|gastropub|brew ?pub|steak ?house|pizzeria|bakery|cafe|coffee ?shop|diner|brewery|winery|buffet|cafeteria|tea ?house|coffee ?house|deli(?:catessen)?|food truck|fast food place|pizza place|food court|bar(?= (?:in|near|for|on|at|close|by)\b|$))"
    r"|(?:thai|mexican|italian|chinese|japanese|indian|korean|vietnamese|greek|mediterranean|american|cuban|asian|southern|cajun|creole|caribbean|lebanese|german|irish|brazilian|peruvian|ethiopian|turkish|french|spanish|bbq|barbecue|seafood|sushi|ramen|pizza|vegan|vegetarian|gluten[- ]free|steak|tapas|brunch|breakfast|farm[- ]to[- ]table|fine dining|rooftop|waterfront|kid[- ]friendly|dog[- ]friendly|halal|kosher)(?= (?:restaurants?|places?|spots?|joints?|food|cuisine)\b))", re.I)


SERVING = re.compile(r"\b(?:that |which |who )?(?:serv(?:es|ing|ed)|sells?|selling|has|with) (?P<d>(?!(?:a |an |the |my |our |some )?(?:me|us|friends?|family|wife|husband|girlfriend|boyfriend|kids|people|party|good|great|table|reservation|seating for|\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|restaurants?|tavern|bar|places?)\b)[a-z][\w' -]{2,28}?)(?: (?:food|cuisine|dishes))?(?= (?:in|near|for|on|at|close|by|tonight|tomorrow|this)\b|[,.?!]|$)", re.I)
COMFORTS = re.compile(r"\b(?:that |which |who )?(?:has|have|with|offers?) (?P<a>(?:(?:free|good|live|outdoor|an?|some) )*(?:internet|wi-?fi|parking|seating|patio|music|pool(?: tables?)?|view|rooftop|playground|karaoke|trivia|tvs?|fire ?place|dance floor|darts|happy hour))\b", re.I)
A_PLACE_TO_EAT = re.compile(  # "book a pub for six in Denver", "I'd like to eat at a diner in Boston"
    rf"{PLEASE}(?:(?:(?:i|we)(?: would|'d)?|i'd|let's|me and \w+|my \w+ and i) (?:want|need|like|love|wanna|have)?(?: to)? ?)?(?:(?:book|reserve)(?: me| us)?|(?P<go>check out|try(?: out)?|go to|visit|hit up)|(?:go )?(?:eat|dine|have (?:dinner|lunch|brunch|breakfast)|grab (?:dinner|lunch|brunch|breakfast|a bite))(?: \w+)? at|(?:get|need|want|like|find)(?: me| us)? (?:a table|seats?|seating)(?: for \w+(?: \w+)?)? (?:at|in)) (?:a|an|the|some|any)\b(?P<r>.*)", re.I)


def a_place_to_eat(text):
    match = A_PLACE_TO_EAT.fullmatch(text.strip(" .?!"))
    kind = match and KIND_OF_TABLE.search(match["r"])
    if not kind or kind["spot"] and kind["spot"][0].isupper():  # "Grecian Coffee House" is a name
        return None
    comforts = COMFORTS.search(text)
    if match["go"] and not kind["spot"] and not comforts and not re.search(r"\b(?:places?|spots?|joints?)\b", match["r"], re.I):
        return None  # the longer rule below knows about "upscale" and "with a view"
    dish, where = None if comforts else SERVING.search(text), place_in(text, INSIDE, IN)
    where = "" if where and re.search(rf"\b(?:at|on|by) (?:the )?{re.escape(where)}", text) else where
    booking = re.search(r"\b(?:book|reserve|table|seats?|seating)\b", text, re.I)
    name = kind["k"].lower() + ("" if kind["spot"] else " restaurant")
    return google(f"{name} reservations {'serving ' + dish['d'] if dish else ''} {'in ' + where if where else 'near me'} {when_in(text)}") if booking else "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": re.sub(r"\s+", " ", f"{name} {'with ' + comforts['a'] if comforts else ''} {'serving ' + dish['d'] if dish else ''} {'in ' + where if where else 'near me'}")})


PARKING = re.compile(
    rf"{PLEASE}(?:(?:find|get|show|look for|search for|locate|pull up|i(?:'m| am) looking for|(?:i|we) (?:need|want)(?: to (?:find|get))?|where(?:'s|s| is| are| can (?:i|we) (?:find|get)| do (?:i|we) find)|is there|are there|any)(?: me| us)? )?(?:the |a |an |any |some )?"
    r"(?P<k>(?:(?:free|cheap|covered|public|street|valet|handicap(?:ped)?|accessible|overnight|long[- ]term|short[- ]term|nearest|closest|good|best|open|available|nearby) )*)(?P<p>parking(?: (?:garages?|lots?|decks?|spots?|spaces?|places?|structures?))?)(?P<r>(?: .+)?)", re.I)
WHERE_TO_PARK = re.compile(rf"{PLEASE}where (?:can|could|should|do|would) (?:i|we|you) park(?: (?:my|the|our) (?:car|truck))?(?P<k>(?: for free)?)(?P<r>(?: .+)?)", re.I)
BESIDE = re.compile(r"(?:near|next to|by|close(?:st)? to|around|at|for|in|on|across from|beside|outside(?: of)?|(?:in|within) walking distance (?:of|from|to)) (?P<w>.+)", re.I)


def parking(text):
    """"Find parking near the aquarium", "where can I park downtown?"."""
    text = text.strip(" .?!")
    match = PARKING.fullmatch(text) or WHERE_TO_PARK.fullmatch(text)
    if not match:
        return None
    rest = re.sub(rf"(?:,? (?:for (?:\d+|one|two|three|four|five|six|eight|ten)(?: (?:people|cars?|hours?|days?))?|please|{SPAN}))+$", "", " " + match["r"].strip(), flags=re.I).strip()
    kind = re.sub(r"\b(?:nearest|closest|good|best|open|available|nearby|for)\b", "", match["k"], flags=re.I).strip()
    name = f"{kind} {match.groupdict().get('p') or 'parking'}"
    if not rest or re.fullmatch(CLOSE_BY, rest, re.I):
        return maps(f"{name} near me")
    if re.match(r"(?:downtown|uptown|midtown)\b", rest, re.I):
        return maps(f"{name} {rest}")
    beside = BESIDE.fullmatch(rest)
    if not beside:  # "parking lot data"
        return None
    return maps(f"{name} near me" if re.match(r"(?:me|here|us|my|our|an?|some|any)\b", beside["w"], re.I) else f"{name} near {beside['w']}")


A_HOTEL = rf"(?P<n>(?:{CAPITAL} (?:(?:of|the|and|at|on) )?)*(?-i:Hotel|Inn|Resort|Lodge|Suites)(?: {CAPITAL})*)(?: (?:in|near) (?:the )?(?P<c>{NAME}))?"
A_GROUP = re.compile(rf"\bfor (?:me,? (?:and )?|my \w+,? (?:and )?)?{CAPITAL}(?: {CAPITAL})?(?:, {CAPITAL}(?: {CAPITAL})?)+,? and {CAPITAL}(?: {CAPITAL})?")  # "a reservation for Hillary, Dina and Alexis"


A_SONG = re.compile(
    r"(?i:(?:(?:can you|could you|please|just|hey|yo|now|okay|ok)[\s,]+)*(?:play|put on|listen to|queue(?: up)?|stream|blast|bump)(?: me)?(?: the song| some| that)? )"
    r"(?=[A-Z0-9])(?!(?i:golf|tennis|pickleball|basketball|mini|laser|trivia|bingo|poker|pool|cards|paintball|soccer|volleyball|disc|frisbee|bowling|a round|18|nine|eighteen)\b)")


def look_up(text):
    """The page for a trip, an outing, a home or a local service, or None if this isn't one."""
    text = re.sub(r"\bwhat'?s there (?=to (?:do|see|eat)\b)", "what is there ", re.sub(r"\s+", " ", text.replace("’", "'")).strip(), flags=re.I)
    text = re.sub(r"\bD\.? ?C\.(?=\W|$)", "DC", re.sub(r"\b(St|Mt|Ft|Dr|Mr|Mrs|Ms|Jr|Sr|U\.S)\.(?= )", r"\1", text))
    text = re.sub(r"\b(i|we) (?:was|were) (?=(?:just |also |really |actually )?(?:wondering|hoping|looking|searching|thinking|trying|interested|planning)\b)", r"\1 am ", text, flags=re.I)
    text = re.sub(r"\b(?:(?:with|having|(?:that|who|which) (?:has|have|had|got)|have|has) )(?:really |some )?(?:good|great|decent|awesome|excellent|the best|high|positive|solid|nice) (?:reviews|ratings)\b|\b(?:well|highly|best|top)[- ](?:reviewed|rated)\b", "highly rated", text, flags=re.I)
    if not 2 <= len(text.split()) <= 45 or SITE_NAMED.search(text):
        return None
    if CHANGE_IT.match(text):
        return None
    on = right_now.games(text)
    if on:  # on TV, not a night out
        return on[1]
    found = movie_times(text) or parking(text) or a_work(text)
    if found:
        return found
    if A_SONG.match(text) and not re.search(r"\bnear (?:me|here|by)\b|\bnearby\b|\baround (?:here|town)\b|\b(?:this|next) weekend\b|\btonight\b|\btickets?\b", text, re.I):
        return None  # "play Hotel California" isn't about hotels
    inside = re.search(rf"\b(?:table|dinner|lunch|brunch|breakfast)\b.*? (?:at|in) (?:the )?{A_HOTEL}", text, re.I)
    if inside and re.search(r"\b(?:book|booking|reserv\w+|get|need|want|find|table for)\b", text, re.I) and not re.search(r"\brooms?\b", text, re.I):  # "a table at the Irma Hotel" isn't a room
        return google(f"{inside['n']} {inside['c'] or ''} reservations {when_in(text)}")
    text = A_GROUP.sub("", text) if re.search(r"\breservations?\b", text, re.I) else text
    booked = re.fullmatch(rf"{PLEASE}(?:(?:i|we) (?:want|need|would like|'d like) to |i'd like to |let's )?(?:book|reserve)(?: me| us)? (?:the )?(?P<n>{CAPITAL}(?: (?:{CAPITAL}|and|of|the|&))*)(?: (?:in|at|near) (?:the )?(?P<c>{NAME}))?,? for (?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(?: (?:people|persons|guests|of us))?(?: {SPAN})*", text.strip(" .?!"), re.I)
    if booked and not re.search(r"\b(?:hotels?|inn|resort|flights?|airlines?|airbnb|marriott|hilton|hyatt)\b", booked["n"], re.I):  # "book Tupelo Honey in Denver for five"
        return google(f"{booked['n']} {booked['c'] or ''} reservations {when_in(text)}")
    found = a_place_to_eat(text)
    if found:
        return found
    text = re.sub(r"\b(?:in )?neighboring (?=(?-i:[A-Z]))|\b(?:not (?:too )?far (?:away )?from|in (?:the )?walking distance (?:of|from|to)|(?:close|near)[- ]?by(?: in)?) (?=(?:the )?(?-i:[A-Z]))", "near ", text, flags=re.I)
    text = re.sub(r"\b(book|reserve|get|need)(?: us| me)? (?:a |an )?(?:spot|party|seats?|place) (?:for|of) (?=(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b(?! (?:at|in|on) (?:the )?(?:airport|gym|class)))", r"\1 a table for ", text, flags=re.I)  # "book a spot for four at Cliff House"
    text = re.sub(r"\b(book|reserve)(?: us| me)? (?:a |an )?(?:dinner|lunch|brunch|breakfast)(?= (?:for (?:\d+|one|two|three|four|five|six|seven|eight|ten|us)\b|at (?:the )?(?-i:[A-Z])))", r"\1 a table", text, flags=re.I)  # "book dinner for two at Husk"
    text = THE_WEEK_OF.sub(a_week, text)
    parts = sentences_of(text)
    when, where, start, end = when_in(text), place_in(text, IN), place_in(text, FROM), place_in(text, TO)

    # a table
    takes = re.search(r"\b(?:do|does|if|whether|know if|out if) (?:the )?(?P<n>(?!you\b|i\b|we\b|they\b|it\b)[\w'&. ]{2,40}?) (?:in (?P<c>[\w ]+?) )?(?:take|accept|allow|do|does|offer|have)s? (?:dinner |lunch |walk[- ]?ins? or )?reservations?\b|\b(?:reservations? at|do they (?:take|accept) reservations at) (?:the )?(?P<n2>[\w'& ]{2,40})$", parts[0], re.I) if re.search(r"\b(?:take|accept|allow|offer|does)s?\b.*\breservations?\b", parts[0], re.I) else None
    if takes and not FOR_CLAUDE.search(text):
        return google(f"{takes['n'] or takes['n2']} {takes['c'] or ''} reservations")
    table = asked_for([re.sub(r"\b(?:make|making|set up|do)\b", "get", part, flags=re.I) for part in parts], r"(?:(?:dinner|lunch|brunch|restaurant|breakfast) )?reservations?(?: for (?:dinner|lunch|brunch|breakfast))?|table(?= (?:for|at|in|on|tonight|tomorrow|please|to eat)\b|$)", bare=0)
    town = place_in(text, INSIDE)
    if table and (table[1]["it"].lower() != "table" or re.search(r"\b(?:book|booking|reserv\w+)\b", table[0], re.I) or re.search(r"\btable (?:for (?:\d+|one|two|three|four|five|six|seven|eight|ten)|at (?:the )?(?-i:[A-Z]))", table[0], re.I)) and re.search(r"\b(?:make|making|book|booking|reserv\w+|get|getting|need|want|set up|set me up|set us up|give me|find|place|schedule|like|check|does|take|accept)\b", table[0], re.I) and not re.search(r"\b(?:hotels?|rooms?|cars?|flights?|bus|buses|trains?|cabs?|salons?|barber|hair|nails?|spa|massage|vet|therap\w+|psych\w+|campsites?|camping|tee times?|doctor|dentist|appointments?|rows?|columns?|contents|coffee table|pool table|dining table|end table|table of|the table)\b", text, re.I):
        spot = next((m for m in re.finditer(rf"\b(?:at|to|with|called|named|book|try|like|for)\s+(?:the )?(?P<p>{NAME}(?: (?:&|and|of|the|on|by) (?!{DAYS}|{MONTHS}){CAPITAL})*(?: restaurant| grill| bar| cafe)?)", text, re.I) if m["p"] != town), None)
        if spot:
            return google(f"{spot['p']} {town if town not in spot['p'] else ''} reservations {when}")
        plain = re.search(r"\b(?:at|to|for) (?:the )?(?P<p>(?!(?:a|an|me|us|my|tonight|today|tomorrow|this|next|noon|midnight|night|dinner|lunch|brunch|breakfast|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|some|people|a party|party|around|about|half|quarter|(?:mon|tues|wednes|thurs|fri|satur|sun)day|\w+ (?:people|person|guests|pm|am|o'?clock))\b|\d)[a-z][\w'& ]{2,30}?)(?= (?:for|at|on|in|under|tonight|tomorrow|today|from|by|this|next|please|around|about)\b|[,.?!]|$)", table[0], re.I)
        if plain and not re.search(r"\b(?:restaurants?|table|reservation|place|somewhere)\b", plain["p"], re.I):  # heard without a capital
            return google(f"{plain['p']} {town} reservations {when}")
        kind, near, dish = KIND_OF_TABLE.search(text), town or place_in(text, IN), SERVING.search(text)
        return google(f"{kind['k'].lower() + ('' if kind['spot'] else ' restaurant') if kind else 'restaurant'} reservations {'serving ' + dish['d'] if dish else ''} {'in ' + near if near else 'near me'} {when}")

    # getting there
    for thing, name in ((BUS, "bus"), (TRAIN, "train"), (FLIGHT, "flights")):
        ask = asked_for(parts, thing) if not re.match(r"(?:please |can you )*(?:play|put on|listen to|queue)\b", text, re.I) else None  # "play One Way Ticket"
        if not ask:
            continue
        sentence, found = ask
        before = sentence[:found.start()]
        if re.search(r"\bcheck(?:ing|ed)? (?:me )?in\b", text, re.I):
            continue  # you've already got the ticket
        if name == "train" and (re.search(r"\b(?:to|can|will|help me|how|help|i|we|you)\s*$", before, re.I) or not re.search(r"\b(?:an?|the|any|what|which|by|some|in|on|one|\d+|that|economy|value|find|book|for|of|premium|get|need|cheap|next|first|last|class|local|direct|express|purchase|buy|in|check)\s*$", before, re.I)):
            continue  # "train my dog"
        if name == "bus" and re.search(r"\b(?:school|tour|driver|magic|data|memory|serial|usb)\s*$", before, re.I) or re.search(r"\bbus (?:driver|stop|boy)|\btrain (?:of|my|the|your|a|an|for)\b(?! (?:trip|\d|one|two|three|me|us))", sentence, re.I):
            continue
        if name == "flights" and re.search(r"\bflight (?:number )?[a-z]{2,3} ?\d{2,4}\b|\b(?:status|update|news|arrived?|arrival|land(?:ed|ing)?|departed|on time|gate|track|check in|boarding)\b|\bflights? (?:of|simulator|club|suit|risk|attendant|number|path|time|school)\b", sentence, re.I):
            continue
        towards = end or (where if where != start else "")
        extra = " ".join(dict.fromkeys(m.group().lower() for m in CLASS.finditer(text))) if name == "flights" else "direct" if re.search(r"\bdirect\b", text, re.I) else ""
        airline = AIRLINE.search(text) if name == "flights" else None
        trip = " ".join(filter(None, [f"from {start}" if start else "", f"to {towards}" if towards else "", when]))
        if name == "flights":
            home = re.search(r"\b(?:(?:coming|flying|getting|heading|going) back|and back|return(?:ing)?)\b(?P<r>.*)$", text, re.I)
            back = when_in(home["r"]) if home else ""
            until = not back and re.search(rf"(?P<a>{DATE.pattern})\s+(?:to|through|thru|until|till)\s+(?P<b>{DATE.pattern}|\d{{1,2}}(?:st|nd|rd|th)?\b)", text, re.I)  # "January 15 to January 18", "Friday through Monday"
            if until:
                month = re.match(rf"{MONTHS}\b", until["a"], re.I) if until["b"][0].isdigit() and "/" not in until["b"] else None
                back = f"{month.group()} {until['b']}" if month else re.sub(r"^on ", "", until["b"], flags=re.I)
            going = GOING.search(text)
            if back and back.lower() != when.lower():
                trip += f" returning {back}"
            trip += f" for {2 if going['pair'] else A_FEW.get((going['n'] or going['k']).lower()) or going['n'] or going['k']} people" if going else ""
            extra = " ".join(filter(None, ["cheapest" if price_limit(text) and "cheap" not in extra else "", extra]))
            return "https://www.google.com/travel/flights?" + urlencode({"q": " ".join(filter(None, [extra, airline.group() if airline else "", "flights", trip]))})
        return google(" ".join(filter(None, [extra, name + " tickets", trip or "near me"])))
    ask = asked_for(parts, RENTAL) or (re.search(r"\b(?:travel\w*|trip|vacation|visiting|pick ?(?:it )?up|airport|until)\b", text, re.I) and asked_for(parts, r"(?:compact|economy|intermediate|full[- ]?size|mid[- ]?size|standard|small|large|big) (?:car|van|suv)", bare=0)) or None
    if ask:
        kind = CAR_KIND.search(re.sub(r"\b(?:short|long|small|large) (?:trip|journey|drive)", "", text, flags=re.I))
        kind = kind.group().lower() if kind and kind.group().lower() not in ("truck", "van") else ""
        what = "rental truck" if re.search(r"\b(?:truck|u-?haul)\b", ask[1].group(), re.I) else "rental van" if re.search(r"\bvan\b", ask[1].group(), re.I) else "rental car"
        spot = where or start or end
        return google(f"{kind} {what} {'in ' + spot if spot else 'near me'} {when}")
    ask = asked_for(parts, RIDE, bare=0)
    if ask and not re.search(r"\b(?:bike|bus|train|boat|horse|motorcycle|trail|give|gave|free|smooth|bumpy|fun|amusement|theme park|driver|stock|eats|joy|tag|low)\s+ride|\bride (?:my|the|a|an|this|it|on|out|along|or die|height)\b|\b(?:cab|taxi|uber|lyft) (?:driver|fare|job|stock|company|eats)", ask[0], re.I):
        if ask[1]["it"].lower() != "ride" or re.search(r"\b(?:need|want|get|find|book|order|call|request|schedule|looking for|like)(?: me| us)? (?:a|an|the|another) ride\b", ask[0], re.I):
            return LYFT if re.search(r"\blyft", ask[1].group(), re.I) else UBER

    typed = re.search(r"\b(?P<n>\w+(?: \w+)?) (?:vs?\.?|versus) (?:the )?(?P<m>\w+)", text) if re.search(r"\b(?:tickets?|games?|match(?:es)?)\b", text, re.I) else None
    versus = re.search(rf"\b(?P<n>{CAPITAL}(?: {CAPITAL})*) (?:vs?\.?|versus) (?:the )?(?P<m>{CAPITAL}(?: {CAPITAL})*)", text, re.I if not re.search(r"\b(?-i:[A-Z])\w+ (?:vs?\.?|versus)", text) else 0) or typed if len(text.split()) <= 30 else None
    if versus and re.search(r"\b(?:tickets?|games?|match(?:es)?|events?|dates?|when|watch|see|play(?:ing)?|score)\b", text, re.I) and not FOR_CLAUDE.search(text):
        return google(f"{versus['n']} vs {versus['m']} {'tickets' if re.search('ticket', text, re.I) else ''} {where if where and where not in versus.group() else ''} {when}")

    # somewhere to sleep, somewhere to live
    ask = asked_for(parts, STAY) or (where and asked_for(parts, r"(?:\w+ )?(?:rooms?|bedrooms?)(?= (?:in|near|at|for)\b)", bare=0)) or None
    if ask and not re.search(r"\b(?:reservation number|loyalty|points)\b", text, re.I):
        thing = ask[1].group().lower()
        house = re.search(r"\b(?:house|home|cabin|air ?bnb|vrbo|vacation|property)", thing)
        stars = re.search(r"\b(?:one|two|three|four|five|\d)[- ]star\b", text, re.I)
        named = re.search(rf"\b(?:at|in) (?:the )?{A_HOTEL}", text, re.I)
        if named and not house:
            return "https://www.google.com/travel/search?" + urlencode({"q": re.sub(r"\s+", " ", f"{named['n']} {named['c'] or ''} {when}").strip()})
        stay = re.search(r"\bfor (?:\d+|a|one|two|three|four|five|six|seven|a couple(?: of)?|a few) (?:nights?|weeks?)\b|\b(?:to|through|until|till) (?:mon|tues|wednes|thurs|fri|satur|sun)day\b", text, re.I)
        when = f"{when} {stay[0]}" if stay and stay[0].lower() not in str(when).lower() else when  # how long you're staying
        extras = " ".join(m.group().lower() for m in re.finditer(r"\b(?:cheap|affordable|pet[- ]friendly|beachfront|oceanfront|luxury|with (?:a )?pool|laundry service|free breakfast)\b", text, re.I))
        most = re.search(r"\b(?:under|below|less than|cheaper than|for under) \$?(?P<n>\d[\d,]*)\b(?! ?(?:miles?|minutes?|mins?|stars?))", text, re.I)
        return "https://www.google.com/travel/search?" + urlencode({"q": re.sub(r"\s+", " ", f"{stars.group() if stars else ''} {extras} {'vacation rentals' if house else 'hotels'} {'in ' + (where or end) if where or end else 'near me'} {when} {'under $' + most['n'] if most else ''}").strip()})
    visit = re.search(rf"\b(?:visit|tour|see|go to|appointment (?:at|to)|property (?:called|named)|viewing (?:at|of)|at|for)\s+(?:the )?(?P<n>(?:{CAPITAL} ){{1,4}}(?-i:Apartments?|Apts?|Condominiums?|Condos|Townhomes|Townhouses|Estates|Residences|Lofts|Village|Manor))\b", text)
    if visit and re.search(r"\b(?:visit|tour|viewing|appointment|schedule|see)\b", text, re.I):
        return google(visit["n"] + (f" {where}" if where and where not in visit["n"] and visit["n"] not in where else ""))
    ask = asked_for(parts, HOME)
    if ask and re.search(r"\b(?:tables?|reservations?|seats?|seating|to eat|for (?:dinner|lunch|brunch|breakfast))\b", text, re.I) or ask and re.search(rf"\b{NOT_PLACES}{CAPITAL} (?-i:House|Home|Property|Properties|Unit)\b", text) and not re.search(r"\b(?:buy|rent|sale|bedrooms?|live|move)\b", text, re.I):
        ask = None  # "a table at Cliff House"
    if ask and not re.search(r"\b(?:visit to a property|property visit|(?:not|i'm|be|get|getting|going|go|come|coming|back|stay|staying|am|was|leave|leaving|left|we're) home|(?:home|house) (?:run|page|screen|office|warming|hold|made|work|plant|remedy|team|depot|goods|cleaning|cleaner|keeping|of|insurance|value|prices?|decor)|white house|full house|open house|in[- ]house|go(?:ing)? home|get home|come home|at home|from home|take me home|way home|nursing home|funeral home|unit test|property (?:tax|management|line|of)|condo association)\b", text, re.I):
        thing = ask[1].group().lower()
        plain_house = re.fullmatch(r"(?:new )?(?:house|home|homes|houses|property|properties|unit|pad|residence|housing|real estate)", thing)
        size = re.search(r"\b(?P<n>one|two|three|four|five|\d)[- ]bed(?:room)?s?\b", text, re.I)
        details = re.search(r"\b(?:garage|in[- ]unit laundry|furnished|pets?|pool|\d+ baths?|(?:one|two|three) baths?(?:rooms?)?)\b", text, re.I)
        if not plain_house or re.search(r"\b(?:find|look(?:ing)? for|search(?:ing)?(?: for)?) (?:me |us )?(?:an?|some|new)\b", ask[0], re.I) or size or details or where or end or re.search(r"\b(?:buy|rent|purchase|sale|live|move|moving|for me)\b", text, re.I):
            sale = re.search(r"\b(?:buy|purchase|sale|own)\b", text, re.I)
            kind = next((k for k in ("apartments", "condos", "townhomes", "studios") if k[:5] in thing), "homes")
            return google(" ".join(filter(None, [f"{size['n']} bedroom" if size else "", kind, "for sale" if sale else "for rent" if kind != "homes" or re.search(r"\brent", text, re.I) else "for sale or rent", f"in {where or end}" if where or end else "near me", f"with {details.group().lower()}" if details else "", price_limit(text)])))

    showing = re.match(r"^(?:(?:hey|hi|ok|so|please|can you tell me|tell me),? )*(?:what times?|when) (?:can|could|do|does|is|are|will) (?:(?:i|we) (?:watch|see|catch) )?(?:the (?:movie|film) )?(?P<m>.+?)(?: (?:playing|showing|in theaters?|at the (?:movies|theater)|tonight|today|tomorrow|this weekend|on the .+|on [A-Z].+))*$", parts[0], re.I)
    if showing and re.search(r"\b(?:watch|see|catch|playing|showing)\b", parts[0], re.I) and not FOR_CLAUDE.search(text):
        if re.fullmatch(r"(?:it|a|the|a good|this|that)? ?(?:movie|film|flick)", showing["m"], re.I):
            return google(f"movies playing {'in ' + where if where else 'near me'} {when}")
        if re.match(r"(?-i:[A-Z])", showing["m"]) and re.search(r"\b(?:i|we) (?:watch|see|catch)\b", parts[0], re.I):
            return google(f"{showing['m']} showtimes")
    film = re.search(  # "see Gloria Bell at New Parkway Theater"
        rf"\b(?:see|watch|catch|tickets? (?:to|for)|showtimes? (?:for|of)|times? for|play(?:s|ing)?|find|show me) (?:the (?:movie|film) )?(?P<m>{NOT_PLACES}{CAPITAL}(?: (?:(?-i:[A-Z\d])[\w':&]*|of|the|and|in|to|a))*?) (?:at|in) (?:the )?(?P<t>(?:{CAPITAL} )*?(?:{CAPITAL} )?(?-i:Theat(?:er|re)s?|Cinemas?|Cineplex|AMC|Regal|Cinemark|IMAX|Century|Alamo Drafthouse|Terrace|Drive-?[Ii]n)\b(?: {CAPITAL})*)", text)
    if film and not FOR_CLAUDE.search(text):
        return google(f"{film['m']} showtimes {film['t']} {when}")
    playing = re.search(rf"\bwhat(?:'?s| is| movies are| is currently| do they have) (?:playing|showing|on)\b", text, re.I)
    theater = re.search(rf"\b(?:at|to|in) (?:the )?(?P<t>(?:{CAPITAL} )*?(?-i:AMC|Regal|Cinemark|IMAX|Terrace|Alamo|Cinebarre|Century|Citadel)(?: {CAPITAL})*|(?:{CAPITAL} )+(?-i:Theat(?:er|re)s?|Cinemas?|Cineplex))", text)
    if playing and theater and not FOR_CLAUDE.search(text):
        return google(f"movies playing at {theater['t']} {when}")
    live = re.search(rf"\b(?:see|catch|watch|tickets? (?:to|for)) (?:the )?(?P<n>{NOT_PLACES}{CAPITAL}(?: (?:{CAPITAL}|and|the|of|&))*) (?:live|in concert|perform|on tour|concert|show)\b", text, re.I)
    if live and not FOR_CLAUDE.search(text):
        return google(f"{live['n']} {'tickets' if re.search('ticket', text, re.I) else 'tour dates'}")

    # movies and music
    ask = asked_for(parts, MOVIE, bare=0)
    if ask and not re.search(r"\b(?:recommend|suggest|suggestions?|favou?rite|script|quotes?|maker|making|night|theme|about me|director of|who (?:directed|starred|played))\b", text, re.I):
        people = r"(?P<w>(?-i:[A-Z])[\w'.\-]*(?: (?:(?-i:[A-Z])[\w'.\-]*|(?:de|van|von|la|del|the)(?= (?-i:[A-Z]))))*)"
        director = re.search(rf"\bdirect(?:ed|or|ing)?(?: is|:)?(?: by)? {people}", text, re.I)
        before = re.search(rf"\b(?:an?|some|any|the|another|good|new|old|find|watch|see) (?P<w>(?:{NOT_PLACES}{CAPITAL} ){{2,3}})(?={MOVIE}\b)", text, re.I)  # "a Gladys Holland movie"
        star = re.search(rf"\b(?:starring|staring|stars?|featuring|features|featured|acted by|played by|acting|with|has|actor|starred)(?: in it)?(?: by| with)? {people}", text, re.I) or re.search(rf"\blike (?-i:(?P<w>[A-Z][\w'.\-]+ [A-Z][\w'.\-]+))", text)
        genres = " ".join(dict.fromkeys(m.group().lower() for m in GENRE.finditer(text) if not re.match(r"(?:new|family|old|war)$", m.group(), re.I) or re.match(r"\s+(?:genre|movies?|films?)", text[m.end():], re.I)))
        kind = described(text, MOVIE)
        genres = kind if kind and not before and len(kind.split()) <= 4 and not (director and director["w"] in kind) and kind.lower() not in genres else genres
        about = re.search(rf"\b{MOVIE} about (?P<a>[\w' ]{{3,40}})", text, re.I)
        called = re.search(r"\b(?:movie|film) (?:called |named |titled )?(?P<n>(?-i:[A-Z])[\w':\-]*(?: (?:(?-i:[A-Z\d])[\w':\-]*|of|the|and|in|to))*)", text)
        cinema = re.search(r"\b(?:tickets?|theaters?|theatres?|playing|showing|showings?|showtimes?|cinema|out (?:this|now|right now|today|tonight)|out right now|in theaters)\b", text, re.I) or re.search(r"\b(?:go (?:to )?(?:see|watch|to)|catch|see)\b[^.?!]{0,20}\b(?:movies?|film)\b", text, re.I) and not (director or star or genres)
        if called and not NOT_NAMES.match(called["n"]) and not (director or star):
            return google(f"{called['n']} {'showtimes' if cinema else 'movie'}")
        spot = IN.search(text)
        if (cinema or spot) and not (director or star):
            return google(f"{genres} movies playing {('at ' if re.match('at', spot.group(), re.I) else 'in ') + place_in(text, IN) if spot else 'near me'} {when}")
        credits = " ".join(filter(None, [f"directed by {director['w']}" if director else "", f"with {star['w']}" if star else "", f"about {about['a']}" if about else ""]))
        online = "to watch online" if re.search(r"\b(?:online|stream(?:ing)?|netflix|hulu|at home)\b", text, re.I) else "" if credits else "to watch"
        return google(f"{genres or ('' if credits else 'good')} movies {credits} {online}")
    ask = asked_for(parts, SONG, bare=0)
    if ask and not re.search(r"\b(?:recommend|suggest|suggestions?|lyrics?|chords|favou?rite|theory|teacher|lessons?|festivals?|events?|live|concerts?|sheet|playlist of my|producer|video|sing|sound ?track of my|next (?:song|track|one)|(?:this|that|my|the) (?:\w+ )?(?:playlist|list|song)|(?:what|which|what's the) (?:song|track)|(?:song|music)(?: is|'s)? (?:this|playing|that is playing|that's playing)|listening to|current(?:ly)?|volume|saved?|stop|pause|skip|repeat|shuffle|louder|turn (?:up|down|off|on)|player|race|record|truck|field|on track)\b", text, re.I) and re.search(r"\b(?:find|finding|locate|research|search|searching|look|looking|after|hear|listen|listening|play|pull up|want|like|need|in the mood|show|get)\b", ask[0], re.I):
        if re.search(r"\bthe song\b", text, re.I) and re.search(r"\b(?:play|hear|listen to|find|put on) (?:me )?the song (?:called |named )?(?P<t>.{2,60})$", parts[-1], re.I):
            return youtube(re.search(r"\bthe song (?:called |named )?(?P<t>.{2,60})$", parts[-1], re.I)["t"])
        artist = re.search(r"\b(?:by|from|of|like|love|enjoy|into|similar to) (?:the band |the singer |the artist |the album )?(?P<w>(?-i:[A-Z])[\w'.&\-]*(?: (?:(?-i:[A-Z])[\w'.&\-]*|and|the|of))*)", text)
        album = re.search(r"\b(?:album (?:called |named |is |titled )?(?P<a>(?-i:[A-Z])[\w']*(?: (?:(?-i:[A-Z\d])[\w']*|(?:of|the|and|in|to|a|my)(?= (?-i:[A-Z]))))*)|(?P<b>(?-i:[A-Z])[\w']*(?: (?-i:[A-Z])[\w']*)*) album)", text)
        style = re.search(r"\b(?P<g>pop|rock|jazz|country|classical|hip ?hop|rap|r&b|r and b|blues|electronic|electropop|edm|reggae|folk|indie|metal|punk|soul|funk|gospel|latin|k-?pop|christmas|workout|study|relaxing|chill|love|dance|party|asian|heavy metal|soundtrack|lo-?fi|upbeat|sad|happy|old|new|entertaining|ambient|opera|worship|christian)\b", text, re.I)
        artist = artist or re.search(r"\bby (?P<w>[\w'& ]{3,30})$", parts[-1], re.I)
        year = re.search(r"\b(?:(?:19|20)\d\d|'?\d0'?s|(?:seventies|eighties|nineties))\b", text, re.I)
        title = re.search(r"\b(?:songs?|track|play|hear|called|titled|named) (?:called |named |titled |the song )?(?P<t>(?-i:[A-Z])[\w']*(?: (?-i:[A-Z\d])[\w']*)*)", text)
        kind = described(text, r"(?:songs?|music|tunes?|tracks?)")
        if kind and len(kind.split()) <= 6 and not re.search(r"\b(?:album|songs?|music)\b", kind, re.I):
            style, artist = None, artist if artist and artist["w"].lower() not in kind.lower() else None
        else:
            kind = ""
        bits = [kind, style["g"] if style else "", (title["t"] if title and not NOT_NAMES.match(title["t"]) else ""), artist["w"] if artist and not NOT_NAMES.match(artist["w"]) else "", (album["a"] or album["b"]) if album and not NOT_NAMES.match(album["a"] or album["b"]) else "", year.group() if year else ""]
        kept = []
        for bit in filter(None, bits):
            if not any(re.sub(r"'s$", "", bit.lower()) in other.lower() for other in kept):
                kept.append(bit)
        return youtube(" ".join(kept) + (" songs" if not (title and title["t"] in kept) else "") if kept else "popular music")

    # food, fun and help nearby
    landmark = re.search(r"\b(?:near|by|around|close to|next to|across from) the (?:[\w'\-]+ ){0,2}?[\w'\-]+(?=[,.?!]|$| (?:that|for|which|with|tonight|today|tomorrow|on|at|please)\b)|\b(?:at|in|on) the (?:\w+ )?(?:city cent(?:er|re)|airport|beach|mall|waterfront|marina|harbor|river|lake|mountains|market)\b", text, re.I)
    around = f"in {'downtown ' * bool(re.search(rf'downtown {re.escape(where)}', text, re.I))}{where}" if where else f"in {end}" if end else landmark.group() if landmark else "near me"
    if around == "near me":
        for thing in (EAT, SIGHT, EVENT, HELP, PERSONAL_HELP):
            ask = asked_for(parts, thing, bare=0)
            around = f"in {city_before(ask)}" if ask and city_before(ask) else around
    ask = asked_for(parts, EAT, bare=5)
    if ask and not re.search(r"\b(?:open(?:ing)? a|own a|run a|start(?:ing)? a|menu (?:for|design)|owner|same|this|that|these|those|reservation (?:number|system)) (?:\w+ )?(?:restaurants?|places?)\b", text, re.I):
        if re.fullmatch(r"\w+ (?:food|cuisine)", ask[1]["it"], re.I) and not FEATURE.search(text) and not any(re.search(p, text, re.I) for p, _ in PRICE):
            return maps(f"{ask[1]['it']} {around}")
        price = next((label for pattern, label in PRICE if re.search(pattern, text, re.I)), "")
        food = " ".join(dict.fromkeys(m.group().lower() for m in CUISINE.finditer(text)))
        sort = re.search(r"\b(?:steak ?houses?|diners?|bistros?|cafes?|buffets?|food trucks?|brewer(?:y|ies)|gastropubs?|food halls?)\b", text, re.I)
        extras = " ".join(dict.fromkeys(m.group().lower() for m in FEATURE.finditer(text) if m.group().lower() not in food))
        return maps(f"{price} {food if not sort or food not in sort.group().lower() else ''} {sort.group().lower() if sort else 'restaurants'} {around} {'with ' + extras if extras else ''}")
    for thing, name in ((SIGHT, "attractions"), (EVENT, "events")):
        ask = asked_for(parts, thing, bare=6) if not re.search(r"\bgame \d\b", text, re.I) else None  # "game 7" is a certain one
        going_on = name == "events" and re.search(r"\bwhat(?:'s| is| all is)? (?:happening|going on)\b", text, re.I)
        if going_on and not ask and not FOR_CLAUDE.search(text) and (where and when or re.search(r"\b(?:tonight|(?:this|next) weekend)\b", text, re.I)):
            return google(f"events {around} {when}")
        if not ask or re.search(r"\b(?:calendar|economic|market|historical|current|life|corporate|company|team building|main|key|important|triggering|world|news|video|board|card|computer|pc|xbox|playstation|nintendo|switch|mobile|online|phone|drinking|tv|television|mind|end|ball|trade|talk|slide|side) (?:events?|games?|shows?)|\bgames? (?:(?:can|could|should|do) (?:we|i|you) play|to play|theory|plan|changer|on (?:my|the) (?:tv|phone|switch|xbox))|\b(?:events?|activit(?:y|ies)|games?) (?:of (?!any)|that led|leading|handler|listener|log|in history|at work|can be done|for (?:my|the|a) (?:class|team|kids' party|party|students?))|\bactivity (?:monitor|tracker|log|level)|\bto do list|\b(?:no|with) match|\bmatch(?:es)? (?:the|my|this|with)\b", ask[0], re.I):
            continue
        before = ask[0][:ask[1].start()]
        if re.search(r"\b(?:add|adding|put|insert|log|enter|delete|remove|reschedule|schedule|set(?: up)?)\b(?: \w+){0,4}\s*$", before, re.I) or re.match(r"\s+(?:to be (?:created|added|made)|to do with|with (?:only )?(?:these|those|the following))", ask[0][ask[1].end():], re.I) or re.search(r"\bto do with\b", ask[0], re.I):
            continue  # a calendar event, or "anything to do with quinoa"
        if re.fullmatch(r"(?:upcoming |good |new )?events?", ask[1].group(), re.I) and re.match(r"^(?:(?:so|ok|okay|hey),? )*(?:what|when|which|let me know|do i|are there|tell me)", ask[0], re.I) and around == "near me" and not NEARBY.search(text) and not re.search(r"\b(?:weekend|tonight|christmas|new year|halloween|fourth of july)\b", text, re.I):
            continue  # "what are the upcoming events" could be your own calendar
        if re.search(r"\b(?:play(?:ing|ed|s)?|watch(?:ing|ed)?|host(?:ing)?|organi[sz](?:e|ing)|throw(?:ing)?|run(?:ning)?|creat(?:e|ing)|mak(?:e|ing)|attended|won|lost|join(?:ing)?)\b(?: \w+){0,4}\s*$|(?<!tickets )(?<!ticket )(?<!looking )(?<!look )(?<!search )(?<!searching )(?<!check )(?<!mood )(?<!dates )(?<!lineup )(?<!schedule )(?<!passes )(?<!hunting )\b(?:for|about|at|during|after|before|from) (?:a|an|the|my|our|some)(?: \w+){0,2}\s*$", before, re.I) and not (where or end or when or NEARBY.search(text)):
            continue  # "playing a game", "a tagline for a special event"
        if OPINION.match(ask[0]) and not (where or end or when or NEARBY.search(text)):
            continue  # "suggest a fun activity": Claude is better at ideas
        found = ask[1].group()
        if name == "attractions":
            of = re.search(rf"\bof (?:the )?(?P<p>{NAME})", ask[0][ask[1].end():])
            around = f"in {of['p']}" if of and not where else around
            kinds = " ".join(dict.fromkeys(m.group().lower() for m in FREE.finditer(text)))
            what = re.search(r"\b(?:museums?|art galler(?:y|ies)|aquariums?|zoos?|theme parks?|amusement parks?|water parks?|botanical gardens?|national parks?|landmarks?|plantations?)\b", found, re.I)
            return google(f"{kinds if not what or kinds.lower() not in what.group().lower() else ''} {what.group().lower() if what else 'attractions'} {around}")
        style = re.search(r"\b(?:sports?|sporting|baseball|basketball|football|soccer|hockey|nba|nfl|mlb|nhl|music(?:al)?|jazz|rock|country|blues|pop|classical|hip hop|comedy|theater|theatre|art|food|wine|beer|kids|family|free|concerts?|festivals?|live music|fireworks|parades?|fairs?|exhibits?)\b", text, re.I)
        named = re.search(r"\b(?:tickets?|dates?|lineup|line up|schedule|passes) (?:to|for) (?:the |a |an )?(?P<n>(?-i:[A-Z])[\w']*(?: (?:(?-i:[A-Z\d])[\w']*|of|the|and|at|vs))*)", text)
        if named and not NOT_NAMES.match(named["n"]) and named["n"] != where:
            return google(f"{named['n']} {'dates' if re.search(r'dates?|lineup|line up|schedule', named.group(), re.I) else 'tickets'} {when}")
        act = re.search(rf"\b(?P<n>{NOT_PLACES}{CAPITAL}(?: {CAPITAL})*) (?P<k>concerts?|shows?|gigs?|tickets?|tour dates?)\b", text)
        if act and not NOT_NAMES.match(act["n"]) and act["n"] != where:
            return google(f"{act['n']} {act['k']} {'in ' + where if where else ''} {when}")
        if style and re.search(r"\b(?:games?|match)", text, re.I) and re.match(r"(?:sports?|baseball|basketball|football|soccer|hockey|nba|nfl|mlb|nhl)", style.group(), re.I):
            return google(f"{style.group().lower()} games {around} {when}")
        if style:
            return google(f"{style.group().lower()}{'' if re.search(r's$|music$', style.group(), re.I) and not re.match('sport', style.group(), re.I) else ' events'} {around} {when}")
        if re.search(r"\b(?:games?|match(?:es)?)$", found, re.I):  # "what games are on sale", "any games you'd recommend"
            if where or NEARBY.search(text):
                return google(f"games {around} {when}")
            continue
        return google(f"{'events' if re.search(r'events?|concert|show|festival', found, re.I) and not re.search('to do', found, re.I) else 'things to do'} {around} {when}")
    for thing in (HELP, PERSONAL_HELP):
        ask = asked_for(parts, thing, bare=5)
        if ask and re.match(r"(?:pull|bring|look) up\b|google\b|search\b(?! for)", text, re.I) and not NEARBY.search(text):
            return None  # "pull up golf courses": just a search
        if not ask or (thing is PERSONAL_HELP and not (LOCATE.search(text) or where)):
            continue
        sentence, found = ask
        if re.search(r"\b(?:make|making|be|become|becoming|being|talk(?:ed|ing)? to|told|saw|seen|seeing|ask(?:ed)?|as) (?:a|an|my|the)\s+(?:\w+ )?$", sentence[:found.start()], re.I) or re.search(r"\b(?:is|are|was) (?:a|an)\s*$", sentence[:found.start()], re.I) and not re.search(r"\b(?:which|that) is (?:a|an)\s*$", sentence[:found.start()], re.I):
            continue
        what = re.sub(r"therapitst", "therapist", found.group().lower())
        kinds = " ".join(k for k in dict.fromkeys(m.group().lower() for m in KIND_WORDS.finditer(text)) if k not in what)
        special = re.search(r"\b(?:psychologist|psychiatrist|family counselor|counselor)\b", text, re.I)
        return maps(f"{kinds} {special.group().lower() if special and 'therap' in what else what} {around}")
    return None


NOT_NAMES = re.compile(r"(?:I|I'm|I'd|We|My|The|A|An|It|Please|Can|Could|Find|Is|Are|What|Where|Any|Also|And|But|Or|So|To|In|On|At|For|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|January|February|March|April|May|June|July|August|September|October|November|December|Today|Tonight|Tomorrow|Hindi|Spanish|English|French)$|(?:I|I'm|I'd|We|It|Please|Can|Could|Find|What|Where|Also|And|But|So) ")


A_FARE = re.compile(r"\b(?:the )?(?:cheap(?:est|er)?|lowest(?: priced?)?)\b|(?:\bfor )?\b(?:under|below|less than|cheaper than|no more than|up to|max(?:imum)?(?: of)?) \$?\d[\d,]*(?: (?:dollars|bucks))?", re.I)


def fares(address):
    """Google Flights shows an empty page when you ask it for the cheapest, or for a price. So that comes out of the address, and then there's a button to press once the page is up: "Cheapest"."""
    parts = urlparse(address)
    if not parts.netloc.endswith("google.com") or parts.path.rstrip("/") != "/travel/flights":
        return address, ""
    asked = {name: values[0] for name, values in parse_qs(parts.query).items()}
    words = " ".join(asked.get("q", "").split())
    rest = " ".join(A_FARE.sub(" ", words).split())
    return (address, "") if rest == words else (urlunparse(parts._replace(query=urlencode({**asked, "q": rest}))), "Cheapest")


def price_limit(text):
    found = re.search(r"\b(?:under|below|less than|up to|max(?:imum)?(?: of)?)\s+\$?(?P<n>[\d,]{3,})", text, re.I)
    return f"under ${found['n']}" if found else ""


# ---------------------------------------------------------------- the next step: "what about Savannah?", "on Saturday instead"

INSTEAD = re.compile(
    r"^(?:(?:now|ok|okay|and|so|then|alright|actually|wait|no|or|hmm|yeah)[\s,]+)*(?:what about|how about|try|make it|do|change (?:it|that) to|switch (?:it|that) to|let's (?:do|try|say)|same (?:thing|search)(?: but)?|show me|look|(?=(?:in|on|for|to|near|from)\b)|(?=now\b))?\s*"
    r"(?:(?P<how>in|on|for|to|near|from|around)\s+)?(?:the )?(?P<x>.+?)(?: (?:instead|please|then|though|tickets?|flights?|hotels?|restaurants?))*$", re.I)


KIND_OF_PLACE = re.compile(r"(?:good |some |the |any )?(?:restaurants?|hotels?|things to do|bars|breweries|coffee(?: shops?)?|cafes|golf courses?|beaches|museums|parks|gyms|parking|gas stations?|airbnbs?|vacation rentals|events|concerts|live music|nightlife|breakfast|brunch|lunch|dinner|places to (?:eat|stay))", re.I)


def a_store(name):
    import shopping

    return shopping.KNOWN.get(shopping.squeeze(name))


HOME_LOOKED_FOR = re.compile(r"(?:(?P<n>\w+) bedroom )?(?P<k>apartments|condos|townhomes|studios?(?: apartments)?|homes) (?P<f>for (?:sale or rent|rent|sale)) (?P<w>near me|in .+?|downtown near me)(?P<x>(?: with .+?)?)(?P<p>(?: under .+)?)", re.I)
A_SIZE = re.compile(r"\b(?:an? )?(?:(?P<s>studios?)|(?P<n>one|two|three|four|five|\d)(?: or (?:two|three|four|\d))?[- ]bed(?:room)?s?)\b", re.I)
A_PRICE = re.compile(r"\b(?:for |that(?:'s| is|'re| are) )?(?:under|less than|below|cheaper than|up to|no more than|max(?:imum)?(?: of)?) \$?(?P<n>\d[\d,]{2,})(?: dollars| bucks)?(?: (?:a|per) month)?", re.I)
A_FEATURE = re.compile(
    r"\b(?:(?:with|that (?:has|have)|has|includes?) )?(?:an? )?(?P<h>(?:covered |free |street )?parking|garage|pool|gym|in[- ]unit (?:laundry|washer and dryer)|washer and dryer|laundry|balcony|yard|porch|fireplace|dishwasher|(?:one|two|three|\d) bath(?:room)?s?)\b"
    r"|\b(?P<p>(?:pet|pets|pat|het|tet|bet|pad)[- ]friendly|(?:that )?(?:allows?|takes?|accepts?) (?:pets|dogs|cats))\b|\b(?P<f>furnished)\b", re.I)


def another_home(text, query):
    """"What about one bedroom?", "under 1800", "and Capitol Hill", "pet friendly", after looking for a place to live."""
    home = HOME_LOOKED_FOR.fullmatch(query)
    if not home or len(text.split()) > 12:
        return None
    lead = re.match(r"(?:(?:and|or|ok|okay|now|so|actually|no|maybe|hmm|yeah|what about|how about|make (?:it|that)|try|only|just|something|anything|ones|let's (?:do|try|see)|change it to|is there|are there|any|some|show me|find(?: me)?)\b[\s,]*)*", text, re.I).group()
    left = re.sub(r"(?:[\s,]+(?:instead|please|too|as well|ones?|apartments?|places?))+$", "", text[len(lead):], flags=re.I)
    n, kind, for_, where, extra, price = home["n"] or "", home["k"], home["f"], home["w"], home["x"], home["p"]
    found = False
    for looks in (A_PRICE, A_SIZE, A_FEATURE):
        part = looks.search(left)
        if not part:
            continue
        found, left = True, re.sub(r"\s+", " ", left[: part.start()] + " " + left[part.end():]).strip(" ,")
        if looks is A_PRICE:
            price = f" under ${part['n']}"
        elif looks is A_SIZE:
            n, kind = ("", "studio apartments") if part["s"] else (part["n"].lower(), "apartments" if kind.lower().startswith("studio") else kind)
        else:
            extra += f" with {'pets allowed' if part['p'] else 'furniture' if part['f'] else part['h'].lower()}"
    if re.fullmatch(r"(?:for sale|to buy|for rent|to rent)", left, re.I):
        found, for_, left = True, "for sale" if re.search("sale|buy", left, re.I) else "for rent", ""
    place = re.fullmatch(rf"(?P<in>(?:in|near|around|on|over in|out in) )?(?:the )?(?P<c>downtown|(?i:{CITIES})|{NAME})", left, re.I) if left else None
    if place and (lead or place["in"] or found) and (place["c"][:1].isupper() or place["c"].lower() == "downtown" or place["c"].lower() in CITIES.split("|")):
        city = re.match(r"in (?:downtown )?(.+)", where)
        where, found, left = (f"in downtown {city[1]}" if city else "downtown near me") if place["c"].lower() == "downtown" else f"in {place['c']}", True, ""
    if not found or re.sub(r"\b(?:and|with|for|in|a|an|the)\b", "", left, flags=re.I).strip(" ,"):
        return None
    return " ".join(filter(None, [f"{n} bedroom" if n else "", kind, for_, where + extra + price]))


def follow_up(text, page, age):
    """Changes the place, the day or the kind of food in the trip or map you just looked up."""
    address, _, details = page.partition("?")
    key = "query" if "/maps/search" in address else "q"
    if age > 15 * 60 or not (address.startswith(("https://www.google.com/maps/search", "https://www.google.com/travel/")) or address == "https://www.google.com/search"):
        return None
    query = parse_qs(details).get(key, [""])[0]
    trip = re.search(r"\b(?:tickets|flights?|hotels?|vacation rentals|rental (?:car|truck|van)|events|things to do|attractions|restaurants?|movies playing|for rent|for sale|near me|reservations)\b", query, re.I)
    text = re.sub(r"\s+", " ", text.replace("’", "'")).strip(" ,.?!")
    home = another_home(text, query)
    if home:
        return address + "?" + urlencode({key: home})
    more, where = re.fullmatch(r"(?:(?:and|now|ok|okay|also|so|or|what about|how about|show me|any)[\s,]+)+(?P<k>.+?)(?: there)?", text, re.I), re.search(rf"\bin (?P<p>(?:downtown )?{NAME})", query)
    if trip and more and where and KIND_OF_PLACE.fullmatch(more["k"]):  # "and restaurants", after things to do in Savannah
        return look_up(f"find me {more['k']} in {where['p']}")
    match = INSTEAD.match(text)
    if not trip or not match or len(text.split()) > 8 or not re.match(r"^(?:(?:now|ok|okay|and|so|then|alright|actually|wait|no|or|hmm|yeah)[\s,]+)*(?:what about|how about|try|make it|do|change|switch|let's|same|in|on|for|to|near|from|around)\b|now\b", text, re.I):
        return None
    new, how = match["x"].strip(), (match["how"] or "").lower()
    if FOR_CLAUDE.search(text) or re.search(r"\b(?:tab|chart|page|chat)\b", text, re.I):
        return None
    if DATE.fullmatch(new) or DATE.fullmatch(f"{how} {new}".strip()):
        changed = DATE.sub(new, query, count=1) if DATE.search(query) else f"{query} {new}"
    elif a_store(new) and re.search(r"\bnear me\b", query) and not re.search(r"\b(?:flights?|hotels?|tickets|events|things to do|for rent|for sale)\b", query):  # "what about Publix?", after Harris Teeter
        changed = f"{new} near me"
    elif re.fullmatch(rf"{NAME}", new) or new.lower() in CITIES.split("|"):
        old = re.search(rf"\b(?P<w>{'from' if how == 'from' else 'to|in|near|around'}) (?P<p>{NAME})", query)
        if old:
            changed = query[:old.start("p")] + new + query[old.end("p"):]
        elif "near me" in query:
            changed = query.replace("near me", f"in {new}", 1)
        elif re.search(r"\b(?:flights?|tickets)\b", query):
            changed = f"{query} {'from' if how == 'from' else 'to'} {new}"
        else:
            changed = f"{query} in {new}"
    elif CUISINE.fullmatch(new) and re.search(r"\brestaurants?\b|\bfood\b|\bnear me\b", query):
        place = re.search(rf"\b(?:in {NAME}|near me)\b.*$", query)
        changed = f"{new} restaurants {place.group() if place else 'near me'}"
    else:
        return None
    return address + "?" + urlencode({**({"api": "1"} if key == "query" else {}), key: re.sub(r"\s+", " ", changed).strip()})
