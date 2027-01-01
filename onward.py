"""Goes on from the last thing: the same somewhere else, more of it, back the way it was, and who "he" is.

    "Search YouTube for golf tips"  ...  "Same thing on Amazon"         what you looked for, on another site
    "Next tab"  ...  "Do that three more times"                         the last thing again
    "Turn it down"  ...  "Put it back"                                  the way it was
    "What's the weather in Denver?"  ...  "This weekend"                only the new part
    "Look up Scottie Scheffler"  ...  "Pictures of him", "How tall is he?"

following.py swaps one part for another of the same sort: "What about Austin?". This is for the rest. A question she'd leave to Claude goes there with the
name in it, because Claude didn't see what "he" was.

on(text) -> what to do, or None. heard(text, action) is how voice.py says what you were just talking about, whoever took care of it.
"""

import re
import time
from urllib.parse import parse_qs, quote_plus, unquote_plus, urlencode, urlparse, urlunparse

import companies
import controls
import following
import names
import shopping
import stocks
import tabs
from links import in_short

KEPT = globals()  # this survives when Shannon picks up new versions of its files
ABOUT = KEPT.get("ABOUT", {})  # {"time", "name": "Scottie Scheffler", "claude": True when Claude took that one}
RECENT = 180  # seconds
WORDS = {"once": 1, "one": 1, "twice": 2, "two": 2, "a couple": 2, "a couple of": 2, "couple": 2, "three": 3, "a few": 3, "few": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, **{str(n): n for n in range(1, 11)}}
MANY = "|".join(sorted(WORDS, key=len, reverse=True))
SO = r"(?:(?:and|now|then|so|ok|okay|also|but|well|no|wait|actually|please|maybe|oh|cool|great|alright|can you|could you|let's|let me)[\s,]+)*"
AFTER = r"(?:[\s,]+(?:please|now|then|instead|too|as well|also|for me|real quick|again))*"
AGAIN = {"media", "scroll", "browser", "brightness", "space", "key", "tab", "video", "volume"}  # what can be done over and over
NOT_AGAIN = [("key", "paste"), ("key", "enter"), ("key", "new"), ("key", "save"), ("media", "pause"), ("media", "play")]


def plain(text):
    return re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!")


def full(pattern, text):
    return re.fullmatch(pattern, text, re.I)


def would(whole):
    """What she'd do for that, or what Claude gets when it's for Claude: with the names in it, it makes sense on its own."""
    import commands

    return commands.would_do(whole) or ("claude", whole[:1].upper() + whole[1:])


# ---------------------------------------------------------------- what you were talking about


def heard(text, action):
    """You just asked for that. action: what she did, or None when it went to Claude."""
    said = plain(text)
    if ABOUT and BACK_TO_SOMEONE.search(said):  # still about the same one
        ABOUT.update(time=time.time(), claude=not action or action[0] == "claude")
        return
    name = the_one_in(said, action)
    if name:
        ABOUT.clear()
        ABOUT.update(time=time.time(), name=name, claude=not action or action[0] == "claude")
    elif ABOUT and action and action[0] in ("url", "urls") and "tradingview." in str(action[1]):
        ABOUT.clear()  # the chart is what "it" is now
    elif ABOUT:
        ABOUT["claude"] = not action or action[0] == "claude"


def the_one_in(said, action=None):
    """Who or what that was about: "Scottie Scheffler", "the Panthers", "Nvidia" for its chart. "" when it isn't plain."""
    page = action[1] if action and action[0] == "url" and isinstance(action[1], str) else ""
    if "tradingview." in page:
        symbol = parse_qs(urlparse(page).query).get("symbol", [""])[0]
        return companies.name_of(symbol) or stocks.shares(symbol) and companies.name_of(symbol.split(":")[-1]) or ""  # TVC:GOLD is the metal, and not Gold.com
    if "/maps/dir" in page:
        return re.sub(r"^city of ", "", parse_qs(urlparse(page).query).get("destination", [""])[0])  # that's only how Google likes it
    name = names.knows(said) or names.knows(f"Look up {said}")
    if name:
        written = re.search(rf"\b(?:the )?{re.escape(name)}(?:e?s)?\b", said, re.I)
        as_said = written[0] if written else name  # "golden retrievers", when that's how it was put
        return f"the {as_said}" if names.ready()["kind_of"].get(name) == "TEAMS" and not as_said.lower().startswith("the ") else as_said
    found = re.findall(r"(?<![.?!] )(?<!^)\b(?:the )?[A-Z][\w'&.-]*(?:(?: (?:of|the|and|de|la))? [A-Z][\w'&.-]*)*", said)
    found = [re.sub(r"'s$", "", one) for one in found if not full(rf"(?:the )?(?:{following.DAYS}|I(?:'\w+)?|Claude|Shannon|YouTube|Google|Amazon|Safari|Spotify)", one)]
    return found[0] if len(found) == 1 else ""


# ---------------------------------------------------------------- the same thing somewhere else


def somewhere_else(said, old, before):
    """"Same thing on Amazon", "try eBay", "now on YouTube"."""
    import commands

    words = commands.search_words(old) if old[0] == "url" else str(old[1][1]) if old[0] == "spotify" and old[1][0] == "play" else ""
    words = re.sub(r"\s*\bsite:\S+\s*", " ", words).strip()
    if not words or words.startswith("http") or len(words.split()) > 12:
        return None
    videos = full(rf"{SO}(?:(?:are there|is there|do they have|show me|find(?: me)?|got|get me|how about|what about) )?(?:any |some |a )?(?P<k>videos?|pictures?|photos?|images?|reviews?|news)(?: (?:of|on|about|for) (?:it|that|this|them|those))?{AFTER}", said)
    if videos and old[0] == "url" and "google." in urlparse(old[1]).netloc and not re.search(r"/maps/|/travel/|tbm=", old[1]):
        words = re.sub(r"^(?:some |the )?(?:pictures|photos|images|videos) (?:of|about) ", "", words, flags=re.I)
        kind = {"vid": "videos", "rev": "reviews", "new": "news"}.get(videos["k"][:3].lower(), "pictures")
        if kind == "videos" and "udm=2" in old[1]:  # from pictures of a place to videos of it
            return ("url", commands.search_site("youtube", words)), f"search YouTube for {words}"
        page = f"https://www.google.com/search?{urlencode({'q': words, 'udm': 7 if kind == 'videos' else 2})}" if kind in ("videos", "pictures") else commands.google(f"{words} {kind}")
        return ("url", page), f"search for {kind} {'about' if kind == 'news' else 'of'} {words}"
    match = full(
        rf"{SO}(?:(?P<v>do|try|run|search|look|check|pull|bring|find|show|get|see|use|go|put)(?: me)?(?: (?:up|for))?(?: (?P<o>the same(?: (?:thing|search|one))?|that(?: one)?|it|this|them|those|some|one))?(?: up)?|(?:the |that )?same(?: (?:thing|search|one))?|(?P<w>(?:what|how) about)|it|that)?\s*"
        rf"(?:(?P<p>on|at|in|with|using|from|over on|over at|through) )?(?:the )?(?P<s>{commands.SITE_NAMES})(?: (?:for (?:it|that|them|those)|search))?{AFTER}", said)
    if not match or match["v"] and match["v"].lower() in ("pull", "bring", "show", "get", "go", "find", "put", "see") and not match["o"] or not (match["v"] or match["w"] or match["p"] or re.search(r"\bsame\b", said, re.I)):
        return None  # "open Amazon", "pull up YouTube" and "Google" are only what they say
    site = match["s"].lower()
    if match["w"] and not match["p"] and site not in ("google", "youtube", "reddit") and (old[0] != "url" or "/maps/" in old[1] or "site%3A" in old[1] or any(one.kind in ("store", "food") for one in shopping.mentions(before))):
        return None  # "what about Publix?", after Harris Teeter's hours, is about its hours
    if site == "spotify" if old[0] == "spotify" else commands.names_of(old[1]) & {commands.norm(site).replace(" ", "")}:
        return None  # it's there already
    words = re.sub(r"^(?:pictures|photos|images|videos) of ", "", words if site in ("google", "bing", "duckduckgo", "duck duck go") else re.sub(r" near me$", "", words), flags=re.I)
    return ("url", commands.google(words) if site == "google" else commands.search_site(site, words)), f"search {site} for {words}"


FILTERS = [(re.compile(rf"{SO}(?:(?:find|show|give|get)(?: me)?|i want|just|only(?: show me)?|(?:sort|filter)(?: it| them| these)?(?: by)?|from|put|do you have|are there|any|some|something|anything|the ones|ones|the|with)?(?: (?:just|only|something|anything|some|any|the|ones?|by|from|with|that are|that's))*\s*(?:{asks})"
    rf"(?: (?:ones?|videos?|first|at the top|instead|only))*{AFTER}|{SO}(?:play |watch |put on |open |click |show me )?(?:the )?(?:one with the )?(?:{alone})(?: one| video)?{AFTER}", re.I), code) for asks, alone, code in (  # YouTube's own filters, the way it writes them in the address. It can't sort by date anymore, so the newest are this month's
    (r"longer|long(?= )|full[- ]length", r"long(?:est|er)", "EgIYAg"), (r"shorter|short(?= )|quick(?:er)?(?= )", r"short(?:est|er)", "EgIYAQ"), (r"newest|most recent|latest|newer|upload date|date uploaded|recent", r"newest|latest|most recent", "EgIIBA"),
    (r"most popular|most viewed|most views|most watched|popular(?:ity)?|view count|views", r"most (?:popular|viewed|watched|views)", "CAM"),
    (r"today", r"(?!)", "EgIIAg"), (r"this week", r"(?!)", "EgIIAw"), (r"this month", r"(?!)", "EgIIBA"), (r"this year", r"(?!)", "EgIIBQ"))]


def on_youtube(said, old, before):
    """"Something longer", "newest first", with YouTube's results up."""
    page = urlparse(old[1]) if old[0] == "url" else None
    if not page or not page.netloc.endswith("youtube.com") or page.path != "/results":
        return None
    code = next((code for asks, code in FILTERS if asks.fullmatch(said)), None)
    words = parse_qs(page.query).get("search_query", [""])[0]
    if not code or not words:
        return None
    filtered = ("url", f"https://www.youtube.com/results?{urlencode({'search_query': words})}&sp={code}{'%253D' * (-len(code) % 4)}")
    play_it = re.match(r"(?:(?:and|then|now|okay|ok|just|can you|please)\s+)*(?:play|watch|put on|open|click(?: on)?|start)\b(?! (?:only|just)\b)", said, re.I)  # "play the newest one"
    return (("steps", [filtered, ("click", ("", 1, ""))]) if play_it else filtered), before


KIND_OF = rf"{SO}(?:(?:just|only|any|some|show me|find(?: me)?|what about|how about|do they have|are there|got)\s+)*(?P<x>used|new|refurbished|free|left[- ]handed|right[- ]handed|lefty|vintage|official|better|nicer|smaller|bigger|lighter)(?: (?:ones?|versions?|models?))?{AFTER}"


def of_a_kind(said, old, before):
    """"Used ones", "left handed", with a store's search up. "Any free ones?", after a search."""
    import commands

    match = full(KIND_OF, said)
    if not match or old[0] != "url":
        return None
    kind = match["x"].lower().replace("-", " ").replace("lefty", "left handed")
    store, words = shopping.last_search(old[1]) or ("", "")
    if words:
        return ("url", shopping.search_again(store, f"{words} {kind}" if "handed" in kind else f"{kind} {words}")), f"{before} {kind}"
    words = commands.search_words(old) if "google.com/search?" in old[1] and "udm=" not in old[1] else ""
    return (("url", commands.google(f"{kind} {words}")), f"search for {kind} {words}") if words and kind in ("free", "official", "used", "new", "vintage") and full(rf".*\b(?:ones?|versions?|any)\b.*", said) else None


def only_those(said, old, before):
    """"Only the Nikes", "just Titleist", with a store's search up."""
    match = full(rf"{SO}(?:only|just)(?: (?:show me|the|want|the ones (?:from|by|made by)|(?:the )?ones?(?= (?:with|under|over|below|above|between|for|in)\b)))* (?P<x>[\w'& -]{{3,30}}?)(?: (?:ones?|stuff|brand))?{AFTER}", said)
    store, words = (shopping.last_search(old[1]) or ("", "")) if match and old[0] == "url" else ("", "")
    if not words or full(r"(?:one|this|that|those|these|for now|a second|a minute|kidding)", match["x"]):
        return None
    brand = names.knows(f"Look up {match['x']}") or names.knows(f"Look up {re.sub('s$', '', match['x'])}") or match["x"]
    return ("url", shopping.search_again(store, f"{words} {brand}")), f"{before} {brand}"


def swapped(page, words, new):
    """The same page, asked for something a little different."""
    import commands

    parts = urlparse(page)
    asked = {key: value[0] for key, value in parse_qs(parts.query, keep_blank_values=True).items()}
    key = next((key for key in commands.SEARCHED_FOR if asked.get(key) == words), None)
    return urlunparse(parts._replace(query=urlencode({**asked, key: new}))) if key else page.replace(urlencode({"q": words})[2:], urlencode({"q": new})[2:])


# ---------------------------------------------------------------- more of it, and back


def more_times(said, old, before):
    """"Do that three more times", "twice more", "two more"."""
    match = full(rf"{SO}(?:(?:do|run|hit|press|go|make it) )?(?:(?:that|it|this|the same(?: thing)?)[\s,]+)?(?P<again>again[\s,]+)?(?P<n>{MANY})(?P<more> more)?(?P<times> times?)?(?P<row>(?: (?:more|again|in a row|over))*){AFTER}", said)
    one = old[1][0] if old[0] == "steps" and len({str(step) for step in old[1]}) == 1 else old
    if full(rf"{SO}(?:(?:do|run) (?:that|it|this|the same(?: thing)?)(?: (?:one more time|once more|over))?(?: again)?|again|one more time|once more){AFTER}", said) and (one[0] in ("url", "app", "key") and one[1]) and one not in NOT_AGAIN:
        return one, before
    if not match or one[0] not in AGAIN or one in NOT_AGAIN or not (match["again"] or match["more"] or match["times"] or match["row"].strip() or full("twice|once", match["n"])):
        return None
    times = WORDS[match["n"].lower()]
    return (("steps", [one] * times) if times > 1 else one), before


def a_lot_more(said, old, before):
    """"A lot more", after scrolling or turning it up."""
    if not full(rf"{SO}(?:go |scroll |keep going )?(?:a (?:lot|whole lot|bunch|ton)|way|much|lots)(?: (?:more|further|farther|down|up|louder|quieter))+{AFTER}", said):
        return None
    if old[0] == "scroll":
        return ("scroll", (old[1][0], 3)), before
    return (("volume", ("by", 30 if old[1][1] > 0 else -30)), before) if old[0] == "volume" and old[1][0] == "by" else None


BACK = (rf"{SO}(?:never ?mind[\s,]+)?(?:(?:put|turn|change|switch|set|bring|take|get|move) (?:it|that|this|them|everything)(?: all)? back(?: up| down| on| off)?(?: (?:to )?(?:how|where|what|the way) (?:it|they|that|things) (?:was|were)(?: before)?| to normal| again)?|"
    rf"(?:go |put it |take it |get it |change it )?back to (?:how|where|what|the way) (?:it|that|things|they) (?:was|were)(?: before)?|(?:go )?back to normal|reverse (?:that|it)|make it (?:how|the way|like) it was(?: before)?){AFTER}")
UP_AGAIN = rf"{SO}(?:(?:go|scroll|move|come|bring it|turn it|take it) )?(?:back )?up(?P<little> (?:a (?:little|bit|hair|tad|touch)|slightly|some)(?: (?:more|bit))?)?{AFTER}"
ONE_BACK = rf"{SO}(?:go back(?: (?:one|a song|a track))?|back one|(?:play |go to )?(?:the )?(?:last|previous) (?:one|song|track)|(?:play )?the one before(?: (?:that|this))?|play that (?:one|last one) again){AFTER}"


def back_as_it_was(said, old, before):
    """"Put it back", after she changed something. "Back up", after scrolling down. "Go back", after skipping a song."""
    import commands

    steps = old[1] if old[0] == "steps" else [old]
    last = steps[-1]
    if full(BACK, said) or last[0] in ("window", "side by side") and full(rf"{SO}undo (?:that|it|this){AFTER}", said):
        if last[0] == "volume" and last[1][0] == "by":
            return ("volume", ("by", -sum(step[1][1] for step in steps if step[0] == "volume" and step[1][0] == "by"))), ""
        undo = commands.taken_back(last) if last[0] not in ("app", "note", "text", "call", "event") else None
        return undo and (undo, "")
    up = full(UP_AGAIN, said) if re.search(r"\bback\b", said, re.I) else None
    if up and last[0] == "scroll" and last[1][0] == "down":
        return ("scroll", ("up", 0.4 if up["little"] else last[1][1] if isinstance(last[1][1], (int, float)) else 1)), ""
    if up and last[0] == "volume" and last[1][0] == "by" and last[1][1] < 0:
        return ("volume", ("by", 7 if up["little"] else -last[1][1])), ""
    if last == ("media", "next") and full(ONE_BACK, said):
        return ("media", "previous"), ""
    several = full(rf"{SO}(?:go )?back (?P<n>{MANY})(?: (?:songs?|tracks?|more))?{AFTER}", said) if last == ("media", "next") else None
    if several:
        return ("steps", [("media", "previous")] * WORDS[several["n"].lower()]), ""
    return None


# ---------------------------------------------------------------- a trip, a flight, somewhere to eat


FROM = rf"{SO}(?:(?:(?:what|how) (?:about|if)|(?:i'm |i'll be |we're |if i(?:'m)? |i )?(?:start(?:ing)?|leav(?:e|ing)|com(?:e|ing)|go(?:ing)?|driv(?:e|ing))|make it|directions?|start it|do it|it's)\s+)*from (?P<x>(?!the (?:top|start|beginning|bottom|end)\b|scratch|there|now)\S.*?){AFTER}"
WITHOUT = rf"{SO}(?:(?:what about|how about|can we|is there a way|try to|a way)\s+)*(?:avoid(?:ing)?|without(?: any)?|with no|no|skip(?: the)?|don't (?:take|use)|not on|stay off)(?: the| any)? (?P<a>tolls?|toll roads?|highways?|freeways?|interstates?|ferr(?:y|ies)){AFTER}"
STOP = rf"{SO}(?:(?:i (?:want|need) to |we need to |let's )?(?:add|make|with)? ?(?:a )?stops?(?: off)? (?:at|in|by|for|through)|go(?:ing)? through|swing by|by way of|via) (?P<x>\S.*?)(?: (?:on the way|along the way|first|on the way there))?{AFTER}"
HOW_FAR = rf"{SO}(?:how (?:far|long)(?: (?:is|does|will|would|of a (?:drive|trip) is))?(?: (?:it|that|this|the (?:drive|trip|ride)))?(?: (?:take|be|going to take|gonna take))?(?: (?:me|us))?(?: (?:to get there|by car|from here|to drive(?: (?:it|there))?|with(?:out)?(?: any)? traffic|right now|today))*|what(?:'s| is) the (?:distance|drive time|drive|eta)|when (?:would|will) (?:i|we) get there|how many miles(?: is (?:it|that))?){AFTER}"
BETTER_FLIGHT = (rf"{SO}(?:(?:make it|make that|it's|just|only|for|with|i want|i need|what about|how about|show me|find me|are there any|any)\s+)*(?P<x>(?P<n>{MANY}|\d+) (?:people|adults?|passengers?|of us|tickets?|travelers?|seats?)|(?:non-?stops?|direct)(?: (?:flights?|ones?))?(?: only)?|"
    rf"(?:without|no) (?:any )?(?:layovers?|stops?|connections?)|one[- ]way|round[- ]trip|(?:first|business|economy|premium economy) class|(?:on |with )(?:delta|american|united|southwest|jetblue|spirit|frontier|alaska|allegiant|breeze|avelo)(?: airlines)?)(?: only)?{AFTER}")
ON_THE_FLIGHTS = [(re.compile(rf"{SO}(?:(?:make it|just|only|sort(?: it| them)? by|with|for|i want|what about|how about|show me|find me|are there any|any|something|anything|which(?: one)?(?: is|'s)?|what's|in|the|a)\s+)*(?:{asks})(?: (?:flights?|ones?|one|first|departures?))?{AFTER}", re.I), button) for asks, button in (  # Google's address
    (r"cheap(?:est|er)|lowest price|best price|less expensive", "Cheapest"), (r"(?:under|below|less than|cheaper than|max(?:imum)?) \$?\d[\d,]*(?: dollars| bucks)?", "Price"),  # doesn't take these, so it's the page's own buttons
    (r"(?:early |late )?(?:morning|afternoon|evening|night)|red[- ]eyes?|early|late|(?:leaving|arriving) (?:before|after|by|around) .+", "Times"), (r"(?:checked |carry[- ]on )?(?:bags?|luggage)(?: included)?", "Bags"))]
AIRLINES = {"delta": "Delta", "american": "American", "united": "United", "southwest": "Southwest", "jetblue": "JetBlue", "spirit": "Spirit", "frontier": "Frontier", "alaska": "Alaska", "allegiant": "Allegiant", "breeze": "Breeze", "avelo": "Avelo"}
PLACES_TO_GO = (rf"{SO}(?:(?:what about|how about|find(?: me)?|show me|is there|are there|is|are|which(?: ones?(?:'s)?)?|the(?= (?:clos|cheap|near|best))|any(?:thing|where)?|some(?:thing|where)|one|ones|that|it|of them|a place|places|has|have|with|open|got|just|only|the ones|what's|i want)\s+)*"
    r"(?P<x>cheap(?:er)?|less expensive|not (?:so|too|that) expensive|closer|closest|nearer|nicer|fancier|better|best|good|highest rated|top rated|kid friendly|dog friendly|pet friendly|vegan|vegetarian|gluten[- ]free|quiet(?:er)?|romantic|"
    rf"open (?:now|late|right now|today|tonight|tomorrow|24 hours|for (?:lunch|dinner|breakfast|brunch))|(?:outdoor|outside) (?:seating|dining|tables)|a (?:patio|view|bar|kids menu|playground)|live music|parking|takeout|delivery|happy hour|on the water|downtown|late)(?: (?:ones?|places?|spots?|options?))?{AFTER}")
HOW = {"cheaper": "cheap", "less expensive": "cheap", "not so expensive": "cheap", "not too expensive": "cheap", "not that expensive": "cheap", "closer": "closest", "nearer": "closest", "nicer": "nice", "fancier": "fancy", "better": "best", "quieter": "quiet", "good": "good"}


def on_the_road(said, old, before):
    """"From Columbia instead", "avoid tolls", "how long will it take?" with directions up."""
    old, before = the_trip(old, before)
    if not old:
        return None
    parts = urlparse(old[1])
    asked = {key: value[0] for key, value in parse_qs(parts.query).items()}
    core = re.sub(rf"(?: there| it)?{AFTER}$", "", said, flags=re.I)
    mode = next((mode for mode, words in following.MODES if re.search(rf"\b(?:{words})$", core, re.I)), None) if full(rf"{SO}(?:how (?:long|far)|what (?:about|if))\b.+", core) else None
    if mode:
        return ("url", urlunparse(parts._replace(query=urlencode({**asked, "travelmode": mode})))), before
    if full(HOW_FAR, said):
        return ("aware", ("trip", "")), before
    start, skip, stop = full(FROM, said), full(WITHOUT, said), full(STOP, said)
    if start:
        if full(r"(?:here|my (?:house|place|location|current location)|where i am|home)", start["x"]):
            asked.pop("origin", None)
        else:
            asked["origin"] = shopping.town(start["x"][:1].upper() + start["x"][1:])
    elif stop:
        asked["waypoints"] = "|".join(filter(None, (asked.get("waypoints"), shopping.town(re.sub(r"^(?:a|an|the|some|any) ", "", stop["x"], flags=re.I)))))
    elif skip:
        what = "tolls" if skip["a"].lower().startswith("toll") else "ferries" if skip["a"].lower().startswith("ferr") else "highways"
        asked["avoid"] = ",".join(sorted({*filter(None, asked.get("avoid", "").split(",")), what}))
    else:
        return None
    return ("url", urlunparse(parts._replace(query=urlencode(asked)))), before


def the_trip(old, before):
    """The directions you had before, or the ones in front of you when you've only turned something down since. (None, "") without any."""
    if following.a_trip(old):
        return old, before
    asked, action = following.the_trip_thats_up() or ("", None)
    return action, asked


SEVERAL = {}  # what Google Maps found when there are several: {"rows": ["Chick-fil-A 12 Main St, ...", ...], "taken": 0, "asked": "destination", "said": "chick fil a", "time": when}
PLACE = {"first": 0, "1st": 0, "second": 1, "2nd": 1, "third": 2, "3rd": 2, "fourth": 3, "4th": 3, "fifth": 4, "5th": 4, "last": -1}
ANOTHER = (rf"{SO}(?:(?:not (?:that|this) one|nope|nah|i (?:meant|want(?:ed)?|need(?:ed)?)|make it|(?:do|try|go) (?:to|with)|go to|take me(?: to)?|take|pick|choose|use|click(?: on)?|try|what about|how about|(?:get |give |show )?(?:me )?directions to|do|navigate to|show me)[\s,]+)*"
    r"(?:(?:the |a |an )?(?P<n>first|second|third|fourth|fifth|1st|2nd|3rd|4th|5th|last|next|other|another|different) (?:one|option|location|store|place|result|address)|(?:the |that )?(?:one|store|location|place) (?P<how>on|in|at|by|near|off) (?P<x>\S.*?)|(?:not (?:that|this)|that's (?:not(?: the right)?|the wrong)|wrong) one)"
    rf"(?: on the list| there)?{AFTER}")
THE_OTHERS = (rf"{SO}(?:(?:what|where|who) (?:are|were) (?:the |my )?(?:others?|other ones|options|choices|rest)|(?:show me|list|read me|tell me|give me) (?:the |my |all (?:of )?(?:the )?)?(?:others?|other ones|options|choices|rest|list)|(?:are|is) there (?:any )?(?:others?|other ones?|another(?: one)?|more)(?: (?:nearby|around here|near me))?"
    rf"|what else is there|which one(?: is (?:it|this|that)| did you (?:pick|choose|go with))|what are they)(?: (?:of them|for me))?{AFTER}")


def one_of_several(said, old, before):
    """"The second one", "the one on Oak Avenue", "what are the others?", when Google Maps found several and she went with the first."""
    old, before = the_trip(old, before)
    if not SEVERAL or time.time() - SEVERAL["time"] > following.RECENT or not old or "/maps/dir" not in controls.FRONT["page"]:
        return None
    if full(THE_OTHERS, said):
        return ("aware", ("others", "")), before
    match = full(ANOTHER, said)
    if not match:
        return None
    rows, here = SEVERAL["rows"], the_one_up()
    if match["x"]:
        wanted = set(in_short(match["x"])) - {"the", "n", "s", "e", "w"}
        number = next((number for number, row in enumerate(rows) if wanted and wanted <= set(in_short(row))), None)
    else:
        number = PLACE.get((match["n"] or "").lower(), (here + 1) % len(rows))
    if number is None or not -len(rows) <= number < len(rows):
        return None
    parts = urlparse(old[1])
    asked = {key: value[0] for key, value in parse_qs(parts.query).items()}
    stops = asked.get("waypoints", "").split("|")
    if SEVERAL["asked"] == "waypoints":
        at = next((at for at, stop in enumerate(stops) if in_short(stop) in (in_short(SEVERAL.get("said", "")), in_short(rows[here]))), len(stops) - 1)
        stops[at] = rows[number]
    asked[SEVERAL["asked"]] = "|".join(stops) if SEVERAL["asked"] == "waypoints" else rows[number]
    return ("url", urlunparse(parts._replace(query=urlencode(asked)))), before


def still_these(page):
    """True when that's the way to one of them."""
    words = set(in_short(unquote_plus(page)))
    return bool(SEVERAL) and any(set(in_short(row)) <= words for row in SEVERAL["rows"])


def the_one_up():
    """Which of them the directions in front of you go to, counted from 0."""
    page = set(in_short(unquote_plus(controls.FRONT["page"])))
    return next((number for number, row in enumerate(SEVERAL["rows"]) if set(in_short(row)) <= page), SEVERAL["taken"])


def name_of_each():
    """["12 Main St, Springfield", ...]: what tells them apart."""
    rows = [re.sub(r",? [A-Z]{2}(?: \d{5}(?:-\d{4})?)?$", "", row) for row in SEVERAL["rows"]]
    same = re.match(r"\D+", rows[0])
    return [row[len(same[0]) :] for row in rows] if same and all(row.startswith(same[0]) for row in rows) else rows


def the_others():
    """What she says to "what are the others?"."""
    if not SEVERAL:
        return "That's the only one I know of."
    here = the_one_up()
    return "\n".join([*(f"{number + 1}. {name}{' (this one)' if number == here else ''}" for number, name in enumerate(name_of_each())), "Say \u201cthe second one\u201d, or the street it's on."])


def finer(said, old, before):
    """"Make it two people", "nonstop only" for a flight. "Something cheaper", "with outdoor seating" for somewhere to eat."""
    import commands

    words = commands.search_words(old) if old[0] == "url" and "google." in urlparse(old[1]).netloc else ""
    if not words:
        return None
    if "/travel/" in old[1]:
        button = "/flights" in old[1] and next((button for asks, button in ON_THE_FLIGHTS if asks.fullmatch(said)), None)
        if button:
            return ("press", (button, "")), before
        match = full(BETTER_FLIGHT, said)
        if not match:
            return None
        more = re.sub(r"^(on |with )?(\w+)", lambda found: (found[1] or "").lower() + AIRLINES.get(found[2].lower(), found[2]), match["x"].lower())
        more = re.sub(rf"^(?:{MANY})\b", lambda found: str(WORDS[found[0].lower()]), more) if match["n"] else more
        more = f"for {more}" if match["n"] else "nonstop" if re.match(r"non|direct|without|no ", more) else re.sub(r" only$", "", more)
        kind = re.compile(r"for \d+ people|\d+ (?:people|adults?|passengers?)") if match["n"] else None
        return ("url", swapped(old[1], words, f"{kind.sub('', words).strip() if kind else words} {more}")), f"{before} {more}"
    if urlparse(old[1]).path.startswith("/maps/search"):
        said = re.sub(r"\b(ones|places|spots)(?: (?:that|which) are| that're)? (?:still )?open(?: right now)?$", r"\1 open now", said, flags=re.I)  # "just the ones that are open"
        match = full(PLACES_TO_GO, said)
        if not match or full(r"(?:good|best|better|open|parking|a bar|late|downtown)", said) or re.match(r"(?:is|does|do|will|are) (?:it|they)\b", said, re.I):
            return None
        how = re.sub(r" (?:right )?now$", " now", match["x"].lower())
        new = f"{words} {how}" if how.startswith("open") or how in ("downtown", "on the water") else f"{HOW.get(how, how)} {words}" if re.match(r"(?:cheap|less|not|close|near|nice|fanc|bett|best|good|highest|top|kid|dog|pet|veg|glut|quiet|roman)", how) else re.sub(r"^(.*?)( near me| in .+)?$", rf"\1 with {how}\2", words)
        if how == "late":
            new = f"{words} open late"
        return ("url", swapped(old[1], words, new)), f"search for {new}"
    return None


def on_a_day(said, old, before):
    """"This weekend", after the weather in Denver. "Actually tomorrow", after a reminder."""
    match = full(rf"{SO}(?:(?:make|change|move|switch|do|push) (?:it|that)(?: to| for)? |(?:how|what) about |do |let's (?:do|say) )?(?P<x>\S.*?){AFTER}", said)
    if old[0] in ("reminder", "reminder moved") and match and full(r"every (?:day|week|month|morning|night|other day|weekday|\w+day)|daily|weekly|on weekdays", match["x"]):
        return ("claude", f"{before[:1].upper()}{before[1:]}, {match['x'].lower()}"), before  # Reminders repeats those, and Claude knows how to ask it
    day = re.sub(r"^(?:This|Next|On|The|For|Today|Tomorrow|Tonight|In|Over)\b", lambda first: first[0].lower(), match["x"]) if match else ""
    if not day or len(day.split()) > 4 or following.sort_of(day) != "day":
        return None
    if old[0] in ("reminder", "reminder moved"):
        start = re.match(r"(.*?\bremind me)\b(.*)", before, re.I)
        when = full(rf"(?:on |this |next )?(?:{following.DAYS})|(?:for )?(?:today|tomorrow|tonight)", day)
        if not start or not when:
            return None
        rest = re.sub(rf"\s+(?:(?:on |this |next )?(?:{following.DAYS})|today|tomorrow|tonight)\b", "", start[2], flags=re.I)
        whole = f"{start[1]} {day if re.match(r'on |this |next |today|tomorrow|tonight', day, re.I) else 'on ' + day}{rest}"
        new = following.tried(whole, old)
        return (following.instead(old if old[0] == "reminder" else ("reminder", old[1][2:]), new), whole) if new and new[0] == "reminder" else None
    if re.search(r"\b(?:make|change|move|switch|push)\b", said, re.I) or not following.TIMELY.search(before):
        return None
    for whole in following.candidates(before, day):
        new = following.tried(whole, old)
        if following.alike(old, new, "day"):
            return new, whole
    return None


def the_list(said, old, before):
    """"What's on it?", after adding to a list."""
    if old[0] != "list" or old[1][0] not in ("add", "read", "done"):
        return None
    asks = full(rf"{SO}(?:what(?:'s| is| all is| do i have| have i got| else is)(?: (?:on|in))?(?: (?:it|there|that|the list|that list|my list|so far|now|already))*|(?:read|show)(?: me)?(?: back)? (?:it|that|the (?:whole |full )?list|them|what's on (?:it|there))(?: (?:back|to me|out loud))*|(?:read|show)(?: me)? (?:the )?(?:whole |full )?list|what do (?:i|we) (?:have|need)(?: (?:so far|on there|now|to (?:get|buy)))*){AFTER}", said)
    return (("list", ("read", old[1][1], None)), f"what's on my {old[1][1]} list") if asks else None


def one_more(said, old, before):
    """"Bread too", after adding to a list. "And one at noon to call Katie", after a reminder. "Add another five", after a timer."""
    import commands

    if old[0] == "list" and old[1][0] in ("add", "done", "read"):
        also = full(rf"{SO}(?:also )?(?:some |a |an |more )?(?P<x>[\w'&][\w'& -]{{1,40}}?)[\s,]+(?:too|as well|also)", said)
        whole = f"add {also['x']} to my {old[1][1]} list" if also and not full(r"(?:me|that|this|it|you|he|she|they|we|i) .*|(?:me|that|this|it|you)", also["x"]) else ""
    elif old[0] in ("reminder", "reminder moved"):
        also = full(rf"{SO}(?:plus )?(?:another|one|one more)(?: one)?(?: reminder)? (?P<w>(?:at|on|for|in|tomorrow|tonight)\b.*? )(?:to|about|for) (?P<x>.+)", said)
        also = also or full(rf"(?:(?:and|also|then|plus)[\s,]+)+(?P<w>(?:at|on|in|tomorrow|tonight)\b.*? )to (?P<x>.+)", said)
        whole = f"remind me {re.sub('^for ', 'at ', also['w'], flags=re.I)}to {also['x']}" if also else ""
    elif old[0] == "timer" or old[0] == "timers" or old[0] == "steps" and old[1][-1][0] == "timer":
        if full(rf"{SO}(?:how (?:much|long)(?: (?:time|longer|more))?(?: (?:is|do i have|have i got|is there))?(?: (?:left|remaining|to go))?|how much longer|what's left|time left|how are we doing on time){AFTER}", said):
            return ("timers", "left"), before
        also = full(rf"{SO}(?:add|give me|put on|throw on|tack on)(?: (?:it|another))?(?: (?:another))? (?P<n>{controls.NUMBER})(?: more)?(?: (?P<u>minutes?|mins?|seconds?|hours?))?(?: more)?{AFTER}", said)
        whole = f"add {also['n']} {also['u'] or 'minutes'} to the timer" if also else ""
    else:
        return None
    new = commands.would_do(whole) if whole else None
    return new and (new, whole)


ITS_PARTS = (rf"{SO}(?:(?:what about|how about|show me|pull up|find(?: me)?|get me|where (?:can|do) i (?:get|buy|find)|how (?:do|can) i (?:get|buy)|how much are|i (?:need|want)|what(?:'s| are| is)|any)\s+)*(?:the |some )?(?P<p>tickets?|schedule|roster|standings|hours|menu|address|phone number|website|reviews?|"
    rf"stats|tour dates|lyrics|trailer|cast|net worth|calories|ingredients|side effects|dosage|parking|recipe|reservations?|location|directions|facebook page|instagram|twitter|linkedin){AFTER}")


def a_part_of_it(said, old, before):
    """"How do I get tickets?", "the schedule", after looking up a team. "Pull up the chart", after a company."""
    import commands

    name = ABOUT.get("name", "") if ABOUT and time.time() - ABOUT["time"] < RECENT else ""
    if not name or old[0] != "url" or "google.com/search" not in old[1]:
        return None
    part = full(ITS_PARTS, said)
    if part:
        whole = f"directions to {name}" if part["p"].lower() == "directions" else f"look up {name} {part['p'].lower()}"
        return commands.would_do(whole), whole
    if full(rf"{SO}(?:pull up |show me |open |bring up |let me see )?(?:the |its |their )?(?:stock )?chart(?: (?:for|of|on) (?:it|that|them))?{AFTER}", said):
        whole = f"pull up a chart of {name}"
        chart = commands.would_do(whole)
        return chart and chart[0] == "url" and "symbol=" in chart[1] and (chart, whole)
    return None


def a_new_one(said, old, before):
    """"Write a new one", with your inbox in front."""
    import commands

    match = full(rf"{SO}(?:(?:write|make|start|create|open|compose|begin|add|do)(?: me)? )?(?:a |an )?(?:new|another|fresh|blank)(?: (?:one|1))(?: to (?P<who>[A-Z][\w' ]+?))?{AFTER}", said)
    if not match:
        return None
    front = f"{controls.FRONT['app']} {controls.FRONT['page']}"
    whole = next((whole for where, whole in ((r"mail\.google\.|com\.apple\.mail|outlook", "new email"), (r"docs\.google\.com/document", "make a new Google Doc"), (r"docs\.google\.com/spreadsheets", "make a new Google Sheet"), (r"docs\.google\.com/presentation", "make a new Google Slides"),
        (r"com\.apple\.Notes|^Notes", "new note"), (r"calendar\.google", "new event on my calendar")) if re.search(where, front, re.I)), "")
    if match["who"]:
        whole = f"email {match['who']}" if whole == "new email" else ""
    action = commands.would_do(whole) if whole else None
    return action and (action, whole)


def small_ones(said, old, before):
    """"Of 100", after "15 percent of 86". "Use it in a sentence", after a word. "What was the score?", after a game. "Play something else by him"."""
    import commands

    of = full(rf"{SO}(?:(?:what|how) about )?of (?P<n>\$?{controls.NUMBER})", said) if re.search(r"\bpercent of\b|% of\b", before, re.I) else None
    if of:
        whole = re.sub(r"((?:percent|%) of) .*", lambda match: f"{match[1]} {of['n']}", before, flags=re.I)
        new = commands.would_do(whole)
        return new and new[0] == "answer" and (new, whole)
    word = full(r"(?:define|what does|what is|what's|look up|spell|how do you (?:spell|say|pronounce)) (?P<w>[\w-]+)(?: mean)?", before)
    asks = word and full(rf"{SO}(?:(?P<use>(?:can you )?use (?:it|that) in a sentence|give me an example(?: sentence)?)|(?:how do (?:you|i) |can you )?(?P<v>spell|pronounce|say) (?:it|that)|(?P<m>what(?:'s| is| does) (?:it|that) mean|define (?:it|that))){AFTER}", said)
    if asks:
        if asks["m"]:
            return ("define", word["w"].lower()), f"define {word['w']}"
        whole = f"use {word['w']} in a sentence" if asks["use"] else f"how do you {asks['v'].lower()} {word['w']}"
        return would(whole), whole
    if old[0] == "url" and full(rf"{SO}(?:what(?:'s| was| is) the (?:final )?score|who(?:'s| is) winning|who won|did they win|what was it){AFTER}", said):
        team = re.search(rf"\bthe (?:{following.right_now.TEAMS})\b", before, re.I)
        if team:
            whole = f"what was the score of {team[0]} game"
            return would(whole), whole
    if (old[0] == "spotify" or re.search(r"spotify\.com/(?:search|artist)", str(old[1]))) and full(rf"{SO}(?:play |put on )?(?:something|anything|another (?:one|song)|a different (?:one|song)) ?(?:else )?(?:by|from) (?:him|her|them|the same (?:guy|person|artist|band)){AFTER}", said):
        return ("media", "next"), before
    version = full(rf"{SO}(?:play |put on |find |i want |give me )?(?:the )?(?P<a>(?!(?:go|head|jump|take|get|come|skip|switch|open|click|no|nah|i|i'm|this|that|save|like|love|hate|add|my|his|her|a|an|the|one|next|other|last|first|second|third|same|new|old)\b)(?-i:[A-Z])[\w'&. ]+?)(?:'s)? (?:version|cover|one){AFTER}", said) if old[0] != "click" else None
    song = version and full(r"(?:play|put on)(?: me)?(?: some)? (?P<s>.+?)(?: by .+?)?(?P<on> on (?:spotify|youtube|apple music))?", before)
    if song:
        whole = f"play {song['s']} by {version['a']}{song['on'] or ''}"
        return commands.would_do(whole), whole
    if old[0] == "tab" and old[1][0] in ("next", "previous") and full(rf"{SO}(?:(?:the |go the )?(?:other|wrong|opposite) (?:way|direction)|no,? back|the one on the other side){AFTER}", said):
        return ("tab", ("previous" if old[1][0] == "next" else "next", *old[1][1:])), before
    if old[0] == "spotify" and full(rf"{SO}(?:loop|repeat)(?: (?:it|this|that|this song|the song))?|{SO}(?:put|play|keep) (?:it|this|that)(?: song)?(?: playing)? on (?:repeat|loop){AFTER}", said):
        return commands.would_do("turn on repeat on Spotify") or ("spotify", ("repeat", "on", False)), before
    button = full(rf"{SO}(?:(?:turn on |put (?:it )?on )?(?P<mix>shuffle)(?: (?:it|that|this|them))?|(?P<on>skip|next)(?: (?:it|this|that|one|song|track|this one|that one))?){AFTER}", said) if old[0] == "spotify" else None
    if button:
        whole = f"{'shuffle' if button['mix'] else 'skip'} Spotify"
        return commands.would_do(whole), whole
    page = controls.FRONT.get("page") or ""
    boss = full(rf"{SO}who(?:'s| is| are|s)? (?:the |its |their )?(?P<w>ceo|cfo|founders?|chairman|boss|president|biggest (?:shareholder|competitor)s?|competitors?|biggest customers?){AFTER}", said)
    name = boss and "tradingview." in page and the_one_in(said, ("url", page))
    if name:
        whole = f"who's the {boss['w'] if not boss['w'].lower() in ('ceo', 'cfo') else boss['w'].upper()} of {name}"
        return would(whole), whole
    thing = full(rf"(?:(?:ok|okay|now|please|can you)[\s,]+)*(?:show me|pull up|see|let me see|open) (?:the |its |their )?(?P<w>options(?: chain)?|financials|filings|dividends?|holders|profile|statistics|stats){AFTER}", said) if "tradingview." in page and stocks.in_front(controls.FRONT) else None
    new = thing and stocks.and_its(f"and the {thing['w']}", controls.FRONT)
    return new and (new, f"Pull up the {thing['w']} on {re.sub(r'(?<=[A-Z])[0-9]!$', '', stocks.in_front(controls.FRONT).split(':')[-1])}")


# ---------------------------------------------------------------- who "he" is, and where "there" is


BACK_TO_SOMEONE = re.compile(r"\b(?:he|she|him|her|his|hers|they|them|their|theirs|it|its|there)\b", re.I)
ASKS = (r"(?:who(?:'s|s)?|what(?:'s|s)?|when(?:'s|s)?|where(?:'s|s)?|why|how(?:'s)?|which|is|are|was|were|does|do|did|has|have|had|can|will|would|should|tell me|show me|pull up|bring up|find(?: me)?|look up|search|google|get me|play|put on|watch|pictures?|photos?|videos?|"
    r"any|directions|hotels?|restaurants?|flights?|more|the)")
A_QUESTION = re.compile(r"(?:what time|when|is|are|does|do|did|has|have|who|how (?:late|early|long|much|many|old|big|tall))\b", re.I)
FOR_THE_MAC = re.compile(r"\b(?:turn|close|open|click|press|save|send|print|copy|paste|delete|move|minimize|maximize|hide|quit|stop|pause|mute|zoom|scroll|type|text|email|e-mail|message|call|facetime|remind|bigger|smaller|full screen|share|post|buy|order)\b", re.I)
SENDS = re.compile(r"\b(?:send|text|email|e-mail|message|call|facetime|remind|share|post|print|save|delete)\b", re.I)


A_THING = re.compile(  # when "it" is what you were talking about, and not the time, the weather or the Mac
    r"(?:who|what (?:company|person)) (?:owns|makes|made|built|invented|runs|founded|started|wrote|directed|sells|sings|created|discovered|designed|won|is in|stars in|bought) it(?: (?:last year|this year|last time|first|originally|in \d{4}|the most))?|how (?:old|big|tall|deep|wide|high|heavy|good|expensive|popular|hard|safe|far|long|much|dangerous) is it(?: worth)?(?: (?:from here|now))?|"
    r"where(?:'s| is| was) it(?: (?:located|at|from|made|filmed|playing|streaming))?|(?:when|what time) (?:was|is|were) it (?:built|made|founded|invented|written|released|open(?:ed)?|clos(?:ed|ing)|started|finished|signed|discovered|coming out|out)|(?:when|what time) (?:does|did|will) it (?:open|close|start|end|come out|air|begin|happen|go public|get here)|"
    r"(?:is|was) it (?:open|closed|free|worth it|good|expensive|safe|real|true|popular|dangerous|haunted|still .+|a .+|any good|on (?:netflix|hulu|disney plus|max|prime(?: video)?|peacock|amazon))(?: (?:today|now|right now|tomorrow|on \w+day))?|what(?:'s| is| was) it (?:known for|famous for|made of|about|worth|called|like|used for|good for|based on)|"
    r"what (?:does|did|do) it (?:do|cost|mean|look like|treat|sell|make)|how (?:much|long) (?:does|did|is) it (?:cost|take|last)|how (?:does|did) it (?:work|end|start)|(?:(?:show me|find|pull up|get me|any|are there any) )?(?:(?:some|the|any) )?(?:pictures?|photos?|videos?|reviews?|news|a map|the trailer|trailer|directions|tickets?|history|the history|facts) (?:of|for|on|about|to) it|"
    r"(?:tell me |show me |find out |read )?(?:(?:more|something|everything) )?about it|(?:show|find) (?:me )?it on (?:the|a|google) maps?|(?:look|search)(?: for)? it up|search (?:youtube|google|amazon|ebay|reddit|the web) for it|(?:does|did|can|will|has) it (?:have|come|cost|cause|need|take|include|make|sell|win|won|been) .+", re.I)


def someone(said, old=None):
    """"How tall is he?", "pictures of him", "her new album", "what's there to do there?": with the name in its place."""
    name = ABOUT.get("name") if ABOUT and time.time() - ABOUT["time"] < RECENT else ""
    if not name or not full(rf"{SO}{ASKS}\b.*|(?:his|her|their|its) \S.*", said) or len(said.split()) > 12:
        return None
    asked = said[re.match(SO, said, re.I).end() :]
    if (SENDS if A_QUESTION.match(asked) else FOR_THE_MAC).search(asked):
        return None  # "close it", "text her"
    found = BACK_TO_SOMEONE.search(asked)
    if not found or len(BACK_TO_SOMEONE.findall(asked)) > 2:
        return None
    word = found[0].lower()
    ahead, behind = asked[: found.start()], asked[found.end() :]
    own = name + ("'" if name.endswith("s") else "'s")
    if word == "there":
        if re.match(r"(?:is|are|was|were|will|has|have)\s*$", ahead, re.I) or re.match(r"(?:'s| is| are|'re| any| a)\b", behind, re.I) or full(r"(?:what|who|where|how|is|are)(?:'s|s)?\s*", ahead):  # "is there a table?", "what's there to do there"
            later = BACK_TO_SOMEONE.search(behind)
            if not later or later[0].lower() != "there":
                return None
            ahead, behind = asked[: found.end() + later.start()], behind[later.end() :]
        where = "to" if re.search(r"\b(?:get|go|directions?|drive|fly|flights?|walk|navigate|trip)\b", ahead, re.I) else "in"
        whole = re.sub(r"\b(?:over|in|to|at|near|around) $", "", ahead, flags=re.I) + f"{where} {name}{behind}"
    elif word in ("his", "their", "its", "hers", "theirs") or word == "her" and re.match(r" (?!(?:on|in|at|with|for|and|or|do|to|from|about)\b)\w", behind, re.I):
        whole = f"{ahead}{own}{behind}"
    else:
        plural = word in ("they", "them") or bool(re.search(r"s$", name.split()[-1]) and names.ready()["kind_of"].get(re.sub("^the ", "", name)) in ("TEAMS", "ANIMALS"))
        if word == "it" and not A_THING.fullmatch(asked):
            return None  # "what time is it", "is it cold out", "how's it going"
        if word == "they" and not plural or word == "they" and not re.search(r"s$", name):  # "when does Clemson play next"
            ahead = re.sub(r"\bdo $", "does ", re.sub(r"\bare $", "is ", re.sub(r"\bhave $", "has ", ahead, flags=re.I), flags=re.I), flags=re.I)
        whole = f"{ahead}{name}{behind}"
    whole = re.sub(r"\s+", " ", whole).strip()
    if re.match(r"(?:his|her|their|its|more|the)\b", asked, re.I):
        return f"look up {whole}"
    return f"show me {whole}" if re.match(r"(?:pictures?|photos?|videos?)\b", asked, re.I) else whole


def back_to_someone(text, said, old):
    import commands

    whole = someone(said, old)
    if not whole:
        return None
    new = commands.would_do(whole)
    if not new and re.match(r"(?:show me|pull up|bring up|find(?: me)?|get me) ", whole, re.I):
        new = commands.would_do(re.sub(r"^(?:show me|pull up|bring up|find(?: me)?|get me) ", "look up ", whole, flags=re.I))
    if not new and full(r"(?:is|are|when|what time)\b.+\b(?:open|close[sd]?|closing)\b.*", whole):
        new = "url", commands.google(whole)  # hours change, and Google has today's
    if ABOUT.get("claude"):  # Claude knows who that is. It's only hers when it's something she does
        return (new, whole) if new and new[0] not in ("claude", "look", "ask about") else None
    return new or ("claude", whole[:1].upper() + whole[1:]), whole


# ----------------------------------------------------------------


WORKING = []  # working one out never leads to working out another


def on(text, by_name=False):
    """What to do for something that goes on from the last thing you asked, or None."""
    said = plain(text)
    if WORKING or not 1 <= len(said.split()) <= 14:
        return None
    following.the_map_thats_up()
    last = following.BEFORE
    since = time.time() - last.get("time", 0)
    to_claude = controls.CLAUDE_APP.search(controls.FRONT["app"]) and not by_name
    old = last.get("action") if since <= following.RECENT else None
    if last.get("busy") or to_claude and not (old and since < 45 and old[0] in ("reminder", "reminder moved", "list", "volume", "media", "scroll", "tab", "answer")):
        return None
    WORKING.append(text)
    try:
        found = next(filter(None, (part(said, old, last.get("text", "")) for part in PARTS)), None) if old else None
        leads = full(rf"(?P<p>on|for|with|in) (?P<x>.+)", said) if not found and old and old[0] == "answer" else None
        if leads:  # "on ES", "with 3 contracts", after "what's 20 points on MNQ"
            return following.on(f"and {leads['x']}" if re.match(rf"(?:{controls.NUMBER}) contracts?\b", leads["x"], re.I) else f"what about {said}")
        if not found and old and full(rf"{SO}(?:what|how) about (?:the )?(?:{following.right_now.TEAMS})", said) and re.search(rf"\b(?:{following.right_now.TEAMS})\b", last["text"], re.I):
            return following.on(text)  # before Google takes it as a search of its own
        import wording

        of_the_list = "/maps/search" in (controls.FRONT.get("page") or "") and wording.THE_TOP_ONE.fullmatch(said)  # with a list of places up, "it" is the one at the top, and not the city
        found = found or (None if to_claude or of_the_list else back_to_someone(text, said, old))
        if found and found[1]:
            following.stands_for(text, found[1])
        return found[0] if found else None
    finally:
        WORKING.clear()


def about_what_you_made(said, old, before):
    """"Open it" and "send it to Katie", after a screenshot. "Remind me about it tomorrow at 9", after a note."""
    import commands

    if old[0] == "screenshot" and old[1] != "clipboard" or tuple(old) == ("newest", "screenshot"):
        sends = full(rf"{SO}(?:text|send|message|share)(?: (?:it|that|this))? (?:to |with )?(?P<w>(?!(?:it|that|this|you|claude|me)\b)(?:my )?[\w']+)(?: (?:it|that|this))?{AFTER}", said)
        if sends:
            return ("steps", [("copy newest", "screenshot"), ("text", (sends["w"], "<picture>"))]), f"send my last screenshot to {sends['w']}"
        if full(rf"{SO}(?:(?:open|show me|pull up|bring up|let me see|look at|see)(?: (?:it|that|the (?:picture|screen ?shot)))?(?: up)?){AFTER}", said):
            return ("newest", "screenshot"), "open my last screenshot"
        if full(rf"{SO}copy (?:it|that|the (?:picture|screen ?shot)){AFTER}", said):
            return ("copy newest", "screenshot"), "copy my last screenshot"
    reminds = full(rf"{SO}(?P<a>remind me|(?:set|make|add|create)(?: me)? (?:a |another )?reminder)(?P<b> .*?)? (?:about|for|of|to do) (?:it|this|that)(?P<c> .*?)?{AFTER}", said) if old[0] == "note" and old[1] else None
    made = reminds and commands.would_do(f"remind me to do it{reminds['b'] or ''}{reminds['c'] or ''}")
    if made and made[0] == "reminder":
        return ("reminder", (old[1], *made[1][1:])), f"remind me to {old[1][:1].lower()}{old[1][1:]}{reminds['b'] or ''}{reminds['c'] or ''}"
    return None


def other_hotels(said, old, before):
    """"Cheaper ones", "show me the map", with Google's hotels up."""
    import commands

    words = parse_qs(urlparse(str(old[1])).query).get("q", [""])[0] if old[0] == "url" and "google.com/travel/search" in str(old[1]) else ""
    if not words:
        return None
    if full(rf"{SO}(?:show (?:me )?|let me see |open |pull up |see |put |view )?(?:(?:it|them|these|those|that) )?(?:on |in )?(?:the |a )?map(?: view)?(?: of (?:them|it))?{AFTER}", said):
        where = re.sub(r"(?: (?:for |on |from )?(?:next|this|tonight|tomorrow|today|the (?:\d|first|second|third|fourth)|mon|tues|wednes|thurs|fri|satur|sun|january|february|march|april|may|june|july|august|september|october|november|december)\b.*| under \$?\d+.*)$", "", words, flags=re.I)
        return ("url", f"https://www.google.com/maps/search/?api=1&query={quote_plus(where)}"), f"show me {where} on a map"
    kind = full(rf"{SO}(?:(?:show me|find(?: me)?|give me|i want|what about|how about|any|are there any|do they have|got) )?(?:the |some |any |something |anything |somewhere )*(?:(?P<c>cheaper|cheapest|less expensive|more affordable|affordable|budget|cheap)|(?P<n>nicer|nicest|fancier|fanciest|better|best|luxury|upscale|more expensive))(?: (?:ones?|hotels?|places?|options?))?{AFTER}", said)
    if not kind:
        return None
    plain_words = re.sub(r"^(?:cheap|luxury|best|budget) ", "", words, flags=re.I)
    new = f"{'cheap' if kind['c'] else 'luxury'} {plain_words}"
    return ("url", f"https://www.google.com/travel/search?q={quote_plus(new)}"), f"find {new}"


def that_timer(said, old, before):
    """"Cancel it", after a timer."""
    about = old[0] == "timer" or old[0] == "timers" and isinstance(old[1], tuple) and old[1][0] == "add"
    if about and full(rf"(?:(?:never ?mind|actually|wait|ok|okay|no|nah)[\s,.]+)*(?:cancel|stop|kill|forget(?: about)?|scratch|end|turn off|get rid of|delete) (?:it|that|this|that one){AFTER}", said):
        return ("timers", ("cancel", "<last>")), before
    return None


def only_a_number(said, old, before):
    """"Five", "one minute", when it's the time frame you've been changing."""
    import commands

    frame = full(r"(?:(?:ok|okay|now|and|then)[\s,]+)*(?P<n>one|two|three|five|ten|fifteen|thirty|forty[- ]five|1|2|3|5|10|15|30|45)(?:[- ]?min(?:ute)?s?)?", said)
    if not frame or old[0] != "url" or "interval=" not in str(old[1]) or not str(old[1]).startswith(commands.CHART_PAGE) or "tradingview.com/chart" not in (controls.FRONT.get("page") or "") or time.time() - following.BEFORE.get("time", 0) > 180:
        return None
    minutes = str(int(controls.number(frame["n"].replace("-", " "))))
    return ("url", re.sub(r"interval=\w+", f"interval={minutes}", old[1])), re.sub(r"$", f" on the {minutes} minute", before)


def moved_to_one(said, old, before):
    """"Change it to one", after a reminder at noon: one o'clock."""
    import commands

    asks = full(rf"{SO}(?:change|move|switch|push|set|make|bump) (?:it|that|this) (?:to )?(?P<n>one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(?: (?:instead|o'clock|o clock))?{AFTER}", said) if old[0] in ("reminder", "reminder moved") else None
    return (following.on(f"make that {int(controls.number(asks['n']))}"), before) if asks else None


def one_of_those_charts(said, old, before):
    """"Close Google", "close the Apple one", after you've pulled up a few: that chart, and not the site."""
    import commands

    pages = old[1] if old[0] in ("urls", "two windows") and isinstance(old[1], (list, tuple)) else []
    asks = full(rf"{SO}(?:close|get rid of|x out(?: of)?|drop) (?:the )?(?P<x>\S.{{1,24}}?)(?: (?:one|chart|tab|window))?{AFTER}", said) if len(pages) > 1 and all(str(page).startswith(commands.CHART_PAGE) for page in pages) else None
    market = asks and commands.one_market(asks["x"])
    if not market or not any(f"symbol={quote_plus(market)}" in page for page in pages):
        return None
    whole = f"close the {asks['x']} chart"
    return commands.would_do(whole), whole


def on_that_list(said, old, before):
    """"Add garlic", "take off the rice", "read it back", after "make a grocery list with chicken and rice"."""
    import commands

    if old[0] != "list" or not isinstance(old[1], tuple) or len(old[1]) < 2 or old[1][0] not in ("make", "add", "done", "read") or not old[1][1] or old[1][1] == "reminders":
        return None
    name, whole = old[1][1], ""
    adds = full(rf"{SO}(?:also )?(?:add|put|throw(?: in)?|include|toss(?: in)?)(?: in)? (?P<x>\S.{{1,80}}?)(?: (?:(?:on|to|in|onto) (?:there|it|that|the list)|on))?(?: (?:too|as well))?{AFTER}", said)
    drops = full(rf"{SO}(?:take off|take out|remove|cross off|cross out|delete|scratch|drop|lose|get rid of|check off) (?:the )?(?P<x>\S.{{1,40}}?)(?: (?:from|off|on) (?:there|it|that|the list))?{AFTER}|{SO}(?:take|cross|check) (?:the )?(?P<x2>\S.{{1,40}}?) (?:off|out)(?: (?:of )?(?:there|it|that|the list))?{AFTER}", said)
    if full(rf"{SO}(?:read|say|tell me|show me|give me)(?: me)? (?:it|that|the list|everything)(?: back)?(?: to me)?(?: again)?{AFTER}|what(?:'s| is) (?:on|in) (?:it|there|the list)(?: (?:now|so far))?{AFTER}", said):
        return ("list", ("read", name, None)), f"read my {name} list"
    if drops and not re.search(r"\b(?:first|second|third|last) one\b|^(?:it|that|this|everything|all of (?:it|them))$", drops["x"] or drops["x2"], re.I):
        whole = f"take {drops['x'] or drops['x2']} off my {name} list"
    elif adds and not re.search(r"\b(?:calendar|cart|reminders?|note|notes|doc)\b", adds["x"], re.I):
        whole = f"add {adds['x']} to my {name} list"
    new = commands.would_do(whole) if whole else None
    return (new, whole) if new and new[0] == "list" else None


def the_highlights(said, old, before):
    """"Show me the highlights", after looking up a game."""
    import commands

    if old[0] != "url" or "google.com/search" not in str(old[1]) or not full(rf"{SO}(?:(?:show me|play|watch|find(?: me)?|pull up|let me see|i want to see|put on|any) )?(?:the |some )?highlights?(?: (?:of|from|for) (?:it|that|that one|the game))?{AFTER}", said):
        return None
    words = parse_qs(urlparse(old[1]).query).get("q", [""])[0]
    words = re.sub(r"^(?:who (?:won|is winning|'s winning|plays|is playing in)|(?:the )?(?:final )?score (?:of|for)|what(?:'s| is| was) the (?:final )?score (?:of|for)|when (?:is|was)|how did|results? (?:of|for)) ", "", re.sub(r"^site:\S+ ", "", words), flags=re.I)
    words = re.sub(r" (?:score|scores|results?|leaderboard|standings|highlights?)$", "", words, flags=re.I).strip(" ?")
    return (("url", commands.search_site("youtube", f"{words} highlights")), f"search YouTube for {words} highlights") if words else None


def with_that_too(said, old, before):
    """"With a washer and dryer", after a search of one site."""
    import commands

    asks = full(rf"{SO}(?:(?:only |just )?(?:ones )?)?(?P<x>with(?:out)? (?!(?:me|you|him|her|them|it|this|that|claude)\b)\S.{{2,40}}){AFTER}", said) if old[0] == "url" and "google.com/search?q=site%3A" in str(old[1]) and "&" not in str(old[1]) else None
    return (("url", f"{old[1]}+{quote_plus(asks['x'][:1].lower() + asks['x'][1:])}"), f"{before} {asks['x']}") if asks else None


def all_of_those(said, old, before):
    """"Make them both the daily", after a chart of this and a chart of that."""
    import commands

    pages = old[1] if old[0] in ("urls", "two windows") and isinstance(old[1], (list, tuple)) else []
    asks = full(rf"{SO}(?:make|put|switch|change|set|flip|turn|do|show me|give me) (?:(?:them|these|those)(?: (?:both|all))?|both(?: of (?:them|these|those))?|all(?: of (?:them|these|those))?|each(?: of them)?)(?: (?:on|to|in|into))?(?: the| a)? (?P<x>\S.{{1,20}}?)(?: (?:chart|charts|time ?frame))?{AFTER}", said) if len(pages) > 1 and all(str(page).startswith(commands.CHART_PAGE) for page in pages) else None
    one = asks and commands.would_do(f"pull up a {asks['x']} chart of SPY")
    frame = parse_qs(urlparse(str(one[1])).query).get("interval", [None])[0] if one and one[0] == "url" else None
    if not frame:
        return None
    return (old[0], [re.sub(r"&interval=\w+", "", page) + f"&interval={frame}" for page in pages]), f"{before} on the {asks['x']}"


MONTH = r"(?:january|february|march|april|may|june|july|august|september|october|november|december)"


def leaving_then(said, old, before):
    """"What about leaving on the 6th?", after flights there and back."""
    asks = full(rf"{SO}(?:(?:what|how) (?:about|if (?:i|we))|make it|try)? ?(?:leav(?:e|ing)|depart(?:ing)?|fly(?:ing)? out|going)(?: on)? (?:the )?(?:(?P<m>{MONTH}) )?(?:the )?(?P<d>\d{{1,2}}(?:st|nd|rd|th)?)(?: instead)?{AFTER}", said) if old[0] == "url" and "/travel/flights" in str(old[1]) else None
    words = parse_qs(urlparse(str(old[1])).query).get("q", [""])[0] if asks else ""
    day = re.search(rf"\b({MONTH}) \d{{1,2}}(?:st|nd|rd|th)?\b", words.split(" returning")[0], re.I) if words else None
    if not day:
        return None
    new = f"{words[: day.start()]}{(asks['m'] or day[1]).capitalize()} {asks['d']}{words[day.end():]}"
    return ("url", f"https://www.google.com/travel/flights?q={quote_plus(new)}"), f"find {new}"


def mail_from_them(said, old, before):
    """"Any from Volland?", after "do I have any emails from Topstep?"."""
    import commands

    if old[0] != "url" or "mail.google.com" not in str(old[1]) or "#search/from%3A" not in str(old[1]):
        return None
    asks = full(rf"{SO}(?:(?:(?:what|how) about|and|or|any(?:thing)?|do i have any(?:thing)?|are there any|is there anything|see if there(?:'s| is| are) any(?:thing)?)\s+)+(?:(?:emails?|ones?|messages?|mail) )?(?:from )?(?P<x>(?!(?:the|this|that|my|new|unread|last|attachments?|with)\b)[\w@.'-]+(?: [\w@.'-]+)?){AFTER}", said)
    whole = f"find emails from {asks['x']}" if asks else ""
    new = commands.would_do(whole) if whole else None
    return (new, whole) if new and new[0] == "url" and "mail.google.com" in new[1] else None


def undone_again(said, old, before):
    """"Open it", after a new folder. "Bring it all back", after everything else was hidden."""
    if old[0] == "new folder" and full(rf"{SO}(?:open|show me|go (?:to|into|in)|pull up) (?:it|that|the folder|that folder){AFTER}", said):
        return ("found again", "open"), before
    hid = old[0] in ("hide", "minimize") or "hide others" in str(old[1])
    if hid and full(rf"{SO}(?:bring|get|put) (?:(?:it|them|those|these|everything|everyone)(?: all)?|all (?:of )?(?:it|them|those)) back(?: up)?{AFTER}|{SO}(?:un ?hide|show) (?:it|them|those|everything)(?: all)?(?: again)?{AFTER}", said):
        return ("bring back", None), before
    return None


def no_more_than(said, old, before):
    """"Nothing over 50", after a search of a store: under 50."""
    import commands

    asks = full(rf"{SO}(?:but )?(?:nothing (?:over|above|more than|past)|no more than|not (?:over|above|more than)|at most|max(?:imum)?(?: of)?) (?P<n>\$?\d[\d,]*(?: (?:bucks|dollars))?){AFTER}", said)
    return (commands.would_do(f"under {asks['n']}"), f"{before} under {asks['n']}") if asks and old[0] == "url" and not str(old[1]).startswith(commands.CHART_PAGE) else None


def a_market_too(said, old, before):
    """"How about gold?", "and oil", after "how's the market doing?"."""
    import commands

    if old[0] != "url" or not full(r"https://finance\.yahoo\.com/markets/?|https://www\.cnbc\.com/markets/pre-markets/?", str(old[1])):
        return None
    other = full(rf"(?:(?:and|or|but|ok|okay|so|then)[\s,]+)*(?:(?:what|how) about|how(?:'s| is)|and|what(?:'s| is))\s+(?:the )?(?P<x>\S.{{1,24}}?)(?: (?:today|now|right now|doing|looking|at))*{AFTER}", said) or full(r"and (?:the )?(?P<x>\S.{1,24})", said)
    market = other and commands.one_market(other["x"])
    return (("url", commands.chart_url(market, None)), f"how's {other['x']} doing") if market else None


def another_alert(said, old, before):
    """"And one at 21500", after "set a price alert for 22000 on NQ"."""
    if old[0] != "price watch" or not old[1] or old[1][0] != "set" or len(old[1]) != 4:
        return None
    more = full(rf"{SO}(?:(?:set|add|make|do|put)(?: me)? )?(?:another|a second|one|one more|also)?(?: (?:one|alert|price alert))? ?(?:at|for|on) (?P<n>\$?\d[\d,]*(?:\.\d+)?){AFTER}", said)
    return (("price watch", (*old[1][:3], [(old[1][3][0][0], more["n"].strip("$").replace(",", ""))])), f"let me know when {old[1][2]} hits {more['n']}") if more else None


PARTS = (another_alert, no_more_than, all_of_those, leaving_then, mail_from_them, undone_again, one_of_those_charts, on_that_list, the_highlights, with_that_too, about_what_you_made, a_market_too, other_hotels, that_timer, only_a_number, moved_to_one, tabs.after, somewhere_else, on_youtube, of_a_kind, more_times, a_lot_more, back_as_it_was, one_of_several, on_the_road, finer, only_those, on_a_day, the_list, one_more, a_part_of_it, a_new_one, small_ones)
TO_ONE_OF_THEM = re.compile(rf"{SO}(?:(?:get|give|show) me )?(?:directions|take me|navigate|how do i get|drive|route)\b.* to (?:the )?(?:first|second|third|fourth|fifth|last|top|bottom|other|closest|nearest|next) (?:one|place|result|spot|option)\b.*|{SO}(?:take me|get me|navigate|go) to (?:the )?(?:first|second|third|fourth|fifth|last|top|bottom|other|closest|nearest) (?:place|spot|one)(?: on (?:the|this) (?:list|map))?", re.I)  # Claude can see which one that is
