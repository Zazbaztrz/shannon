"""The same request, put another way. "Show me where the VIX is" is a chart of the VIX, and "map out a route to Savannah" is directions.

first(text) is for sentences that would be taken for something else, so it goes ahead of the rest. instead(text) is for the ones nothing
else knows what to do with. Both give back a plainer sentence that Shannon knows already (or what to do), and all her usual rules apply to it.
To teach her another way of saying something, add a line to FIRST or INSTEAD.
"""

import re
from urllib.parse import quote

import controls

THIS = r"(?:it|this|that|these|those|them|one|something|everything|anything|him|her|he|she|they|we|you|i)"  # nothing to go by
PLACES = (  # what you'd want directions to, rather than an answer
    r"airport|beach|mall|hospital|stadium|arena|station|terminal|ferry|harbor|marina|pier|port|bridge|park|zoo|aquarium|museum|library|church|school|college|university|campus|gym|bank|hotel|courthouse|dmv|post office|police station|"
    r"fire station|golf course|country club|driving range|coliseum|theater|theatre|cinema|downtown|plantation|lighthouse|fort|island|lake|trail|town|city|county|market|store|grocery store|gas station|pharmacy|office|dentist|barber|vet|restaurant|bar")
FOR_CLAUDE = re.compile(  # finding one of these takes thinking, or it's about what you're working on
    r"\b(?:way|bug|error|typo|pattern|reason|problem|mistake|difference|better|solution|fix|name|title|word|words|phrase|time|slot|day|date|balance|place in|out|cause|root|issue|gap|flaw|hole|loophole|edge|idea|angle|middle ground|compromise|examples?|definition|synonyms?|rhymes?|metaphor|analogy|quote|"
    r"my|our|this|that|these|those|it|its|them|their)\b", re.I)
PRIVATE = re.compile(  # "look up my order" is yours, and "look up a workout for my back" isn't
    r"^(?:for |up )?(?:my|our|mine)\b|\b(?:will|can|could|would) you\b|\b(?:in|on|from|through) (?:my|our)\b|\b(?:we|you|he|she|they) (?:made|built|sent|wrote|did|gave|said|had|have|talked|asked)\b|\bi (?:made|built|sent|wrote|gave|said|asked)\b|"
    r"\bmy (?:inbox|e-?mails?|files?|notes?|drafts?|messages?|texts?|resume|order|orders|account|calendar|schedule|client|clients|portfolio|positions?|code|project|repo|readme|memo|homework|class|professor|boss)\b", re.I)
THEN_MORE = re.compile(r"\b(?:and|then) (?:tell|explain|summari[sz]e|compare|write|send|give|let me know|add|save|put|email|text|make|create)\b", re.I)
MARKET = r"(?:the )?(?:whole |overall |stock )?(?:market|markets|stocks|stock market|indexes|indices)"
WHEN = r"(?: (?:today|yesterday|this (?:morning|week|afternoon)|last week|on the day|the day|the week|so far|after hours|overnight|at the close|right now))*"
CLOCK = r"(?:\d{1,2}(?::\d\d)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|noon|midnight)"
DAY = r"(?:today|tonight|tomorrow|(?:this |next )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|the \d{1,2}(?:st|nd|rd|th)|(?:january|february|march|april|may|june|july|august|september|october|november|december) \d{1,2}(?:st|nd|rd|th)?)"
KEEPS_YOUR_TABS = {"Safari", "Google Chrome", "Firefox", "Arc", "Microsoft Edge", "Brave Browser", "Opera", "Vivaldi"}


def trades(name):
    """What to call it on a chart, when it's something that trades for certain: "the VIX"."""
    import commands

    plain = commands.norm(name)
    return name if plain in commands.SYMBOLS or re.sub(r"^the ", "", plain) in commands.SYMBOLS else None


def a_chart(match):
    return trades(match["n"]) and f"pull up a chart of {match['n']}"


def a_company(name):
    """"Show me Constellation Energy": the full name of one that trades."""
    import commands
    import companies

    known = companies.look_up(commands.norm(name))
    return known and known.symbol and f"pull up a chart of {name}"


def its_day(match):
    return trades(match["n"]) and f"how's {match['n']} doing"


def its_earnings(match):
    return trades(match["n"]) and f"when does {match['n']} report earnings"


def its_ticker(match):
    return f"what's the ticker for {match['n']}"


def look_it_up(match):
    words = match["q"]
    return None if FOR_CLAUDE.search(words) or THEN_MORE.search(words) or len(words.split()) < 2 else f"search for {words}"


def on_that_site(match):
    import commands

    return commands.simple_name(match["s"]) in commands.SITE_SEARCH and f"search {match['s']} for {match['q']}"


def costs(match):
    words = re.sub(r"^(?:a|an|the|some) ", "", match["n"], flags=re.I)
    return None if re.fullmatch(THIS, match["n"], re.I) or FOR_CLAUDE.search(words) or len(words.split()) > 7 else f"how much is {match['n']}" if knows(f"how much is {match['n']}") else f"search for {words} price"


ABOUT_YOU = re.compile(r"\b(?:my|our|your|this|that|these|those|it|its|he|she|they|them|we|us|you|i|i'm|me|him|her|his|their|here)\b", re.I)
YOURS_TO_KNOW = re.compile(r"\b(?:meeting|class|appointment|practice|interview|party|dinner|lunch|breakfast|brunch|call|shift|lesson|exam|test|quiz|due|deadline|reservation|flight|train|bus|ride|pickup|delivery|package|wedding|service|mass|rehearsal)\b", re.I)


def find_out(match):
    return None if re.search(r"\bthe sun (?:sets?|rises?|goes|comes|going|coming)\b", match["q"], re.I) or ABOUT_YOU.search(match["q"]) or THEN_MORE.search(match["q"]) else f"look up {match['q']}"


def what_time(match):
    return None if ABOUT_YOU.search(match["q"]) or YOURS_TO_KNOW.search(match["q"]) else f"google what time {match['q']}"


def about_a_team(match):
    import right_now

    said = match.string
    team = re.search(rf"\b{right_now.TEAM}\b", said, re.I)
    named = team and re.sub(r"^the ", "", team.group(), flags=re.I)[:1].isupper()  # "50 bucks" isn't the Bucks
    return named and not ABOUT_YOU.search(said) and not re.search(r"\b(?:odds|spread|favou?red|bet|betting|line|money ?line|over ?under|why|think|should|will|would|could)\b", said, re.I) and f"google {said}"


MOODS = {
    "relaxing": "relaxing music", "chill": "chill music", "calm": "calm music", "calming": "calming music", "peaceful": "peaceful music", "soothing": "soothing music", "upbeat": "upbeat music", "happy": "happy music", "sad": "sad songs",
    "romantic": "romantic music", "energetic": "energetic music", "funny": "funny videos", "hilarious": "funny videos", "interesting": "interesting documentary", "educational": "educational videos", "motivational": "motivational video",
    "inspiring": "motivational video", "scary": "scary stories"}


def in_the_mood(match):
    return f"search YouTube for {MOODS[match['m'].lower()]}"


def why_then_remind(match):
    """"I gotta call my mom, remind me at six": what, and then when."""
    when = (match["w"] or "").strip()
    return f"remind me to {match['q']}{' ' + when if when else ''}"


def a_big_name(match):
    """"What's Warren Buffett buying": someone with a first and a last name, or one everybody knows by a single name."""
    import vocab

    name = match["n"]
    if not re.fullmatch(r"(?-i:[A-Z][\w.'\-]+(?: [A-Z][\w.'\-]+){1,3})", name) or ABOUT_YOU.search(name):
        return None
    return f"google {name} {match['w']}" if name.split()[0].lower() in vocab.FIRST_NAMES or len(name.split()) > 1 else None


def the_next_one(match):
    return None if ABOUT_YOU.search(match["q"]) or YOURS_TO_KNOW.search(match["q"]) or re.search(r"\b(?:step|one|time|update|version|release|message|call|payment|bill|shift|day off)\b", match["q"], re.I) else f"google when is the next {match['q']}"


def knows(words):
    import commands

    return commands.one(words)


def directions(match):
    """"How do I get to Pebble Beach", and not "how do I get to the next level"."""
    import commands
    import outings
    import shopping

    there = re.sub(r"^(?:the|my) ", "", match["p"].strip(" ,"), flags=re.I)
    named = re.search(rf"\b(?:{PLACES})$", there, re.I) and not re.search(r"\b(?:page|app|site|menu|screen|tab|settings?)\b", there, re.I)
    known = shopping.a_real_place(there) or re.fullmatch(outings.CITIES, there, re.I) or commands.kinds_of_name(there) & {"place", "shop"} and re.match(r"[A-Z]", there)
    return (named or known) and not re.match(rf"{THIS}\b", there, re.I) and f"directions to {match['p']}"


def a_route(match):
    return None if not re.match(r"(?:the |my )?[A-Z]", match["p"]) and not re.search(rf"\b(?:{PLACES}|home|work)$", match["p"], re.I) else f"directions to {match['p']}"


def play_it(match):
    """"Put on the Masters theme". Only for what you'd play, because people put on shoes and good shows for clients too."""
    words = f"play {match['q']}"
    found = knows(words)
    return words if found and found[0] in ("url", "spotify") else None


def a_podcast(match):
    words = re.sub(r"^(?:a|an|some|the|me|any) ", "", match["q"], flags=re.I)
    return f"search YouTube for {words}"


def on_the_calendar(match):
    """"Schedule a haircut for Saturday at eleven". Without a time, it's still a haircut to find."""
    if re.search(r"\b(?:post|tweet|e-?mail|message|text|send|upload|task|job|run|backup|update|restart|shut ?down)\b", match["x"], re.I) or THEN_MORE.search(match["x"]):
        return None
    return f"put {match['x']} on my calendar {match['w']}"


def the_website(match):
    """"Go to the Jefferson County website": one she doesn't know, so it's looked up. Never a link on the page you're on."""
    import commands

    name = re.sub(r"^(?:the|a) ", "", match["n"], flags=re.I)
    if re.match(rf"(?:my|our|his|her|their|this|that|{THIS})\b", name, re.I) or re.search(r"\b(?:on|in|at|for|page|from)\b", name, re.I) or len(name.split()) > 6 or commands.simple_name(name) in commands.SITES or commands.site_by_sound(match.string) or not re.search(r"[A-Z]", name):
        return None
    return "do", ("url", commands.google(f"{name} website"))


def someones_page(match):
    """"Pull up Investopedia's options page": the tab, if you have it open, and otherwise a search for it."""
    import commands

    done = knows(match.string)
    if done and done[0] == "tab" and done[1][0] == "find" and not done[1][2]:
        return "do", ("tab", ("find", done[1][1], commands.google(f"{match['n']} {match['q']} page")))
    return None


def start_over(match):
    """"Restart Spotify". A browser would lose your tabs, so that's left to you."""
    import commands

    name = commands.app_named(match["a"])
    if not name or name in ("Claude", "Terminal", "iTerm", "Finder", "Shannon"):
        return None
    if name in KEEPS_YOUR_TABS:
        return "do", ("refuse", f"Restarting {name} could lose what's open in it, so I'll leave that to you.")
    return "do", ("steps", [("quit", name), ("app", name)])


PUBLIC = re.compile(  # things with a date anyone can look up
    r"\b(?:fed|fomc|clocks|daylight savings?|tax(?:es)? (?:season|day)?|taxes|spring|summer|fall|winter|season|playoffs?|olympics|elections?|march madness|super bowl|hurricane season|eclipse|meteor shower|full moon|solstice|equinox|cpi|jobs report|black friday|cyber monday|prime day|mardi gras|"
    r"movie|show|episode|album|tour|draft|free agency|trade deadline|world series|world cup|masters|stimulus|student loans?|fafsa)\b", re.I)


def when_it_is(match):
    """"When does the PGA Tour start back up": something out in the world, and not "when does Jack get back"."""
    import vocab

    said = match["q"]
    if re.search(r"\breport(?:s|ing)?(?: (?:their )?(?:earnings|results|numbers))?[\s.?!]*$", said, re.I):
        return None  # that's a company, and stocks.py goes by how its name sounds
    if re.search(r"\bweather\b", said, re.I):
        return None  # right_now.py has the forecast, and the rest is a question for Claude
    names = [word for word in re.findall(r"(?-i:[A-Z])[\w'&.]*", said) if re.sub(r"'s$", "", word).lower() not in vocab.FIRST_NAMES and word != "I"]
    return f"google {match.string[:1].lower()}{match.string[1:]}" if (names or PUBLIC.search(said)) and not ABOUT_YOU.search(said) and not YOURS_TO_KNOW.search(said) and not THEN_MORE.search(said) else None


def you_need(match):
    """"I need the options chain for Tesla": when there's a page or a folder for it."""
    for words in (f"pull up {match['q']}", f"open {match['q']}"):
        found = knows(words)
        if found and (found[0] in ("folder", "app", "newest") or found[0] == "url" and not re.search(r"google\.com/search|/maps/|/results\?|[?&](?:q|k|s|query|search\w*|keywords?|_nkw|term)=", found[1])):  # not on YouTube, where "pull up a plan" looks for one
            return words
    return None


def on_sale(match):
    import commands
    import shopping

    store = re.sub(r"^(?:the|a) ", "", match["s"] or match["s2"], flags=re.I)
    named = shopping.KNOWN.get(shopping.squeeze(store)) or commands.simple_name(store) in commands.SITES
    return f"search for {store} sale" if named and not re.fullmatch(THIS, store, re.I) else None


ORDINAL = "first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|sixteenth|seventeenth|eighteenth|nineteenth|twentieth|twenty[ -]first|twenty[ -]second|twenty[ -]third|twenty[ -]fourth|twenty[ -]fifth|twenty[ -]sixth|twenty[ -]seventh|twenty[ -]eighth|twenty[ -]ninth|thirtieth|thirty[ -]first"
NTH = {word.replace("[ -]", " "): number for number, word in enumerate(ORDINAL.split("|"), 1)}


ON_THE_NTH = re.compile(rf"(?P<a>(?:(?:shannon|hey|ok|okay|please|and|then|also|can you|could you)[\s,]+)*(?:remind me|set (?:me )?a reminder|make a reminder|give me a reminder)\b.*?) on the (?P<d>{ORDINAL})(?P<b>|,? (?:to|at|of|in the|that|around|about|by)\b.*)", re.I)


def in_numbers(text):
    """"Remind me on the first to pay rent" is the 1st, and "to pay rent on the first" is too."""
    match = ON_THE_NTH.fullmatch(text.strip(" .!?"))
    if not match:
        return text
    number = NTH[re.sub(r"[ -]+", " ", match["d"].lower())]
    day = f"{number}{'th' if 10 < number < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th')}"
    rest = match["b"].strip()
    if rest:
        return f"{match['a']} on the {day} {rest}"
    ahead, to, what = re.match(r"(.*?)( to |$)(.*)", match["a"], re.I).groups()
    return f"{ahead} on the {day}{to}{what}"


SPOTS = r"(?:restaurants?|(?:golf |disc golf )?courses?|bars?|caf(?:e|\u00e9)s?|coffee shops?|parks?|gyms?|beach(?:es)?|trails?|brewer(?:y|ies)|pubs?|spas?|diners?|baker(?:y|ies)|churches|church|driving ranges?|steak ?houses?|playgrounds?|marinas?|campgrounds?|bowling alleys?|pools?|pharmac(?:y|ies)|vets?|dentists?|barbers?|salons?)"
WHAT_ITS_LIKE = r"(?:with (?!(?:my|our|me|us|him|her|them|friends?|family|everyone|people)\b)|that(?:'s|'re| is| are| has| have| allows?| serves?| takes?| accepts?| stays?| opens?| do| does)\b|where (?:you|i|we) can\b|which )"


def a_spot(match):
    """"A Mexican restaurant with a patio": Maps gets all of it, not only the restaurant."""
    words = re.sub(r"^(?:a|an|any|some|the|good) ", "", match["q"].strip(), flags=re.I)
    return "do", ("url", maps(words if re.search(r"\b(?:near|nearby|around|close to|downtown|in (?!(?:it|them)\b)|by the)\b", words, re.I) else f"{words} near me"))


def someone(match):
    """"Look at the Krebs cycle", when it's something she knows by name and that's all there is."""
    import names

    known, said = names.squeezed(names.knows(f"Look up {match['n']}")), names.squeezed(match["n"])
    return f"look up {match['n']}" if known and known.rstrip("s") == said.rstrip("s") else None


def by_name(match):
    """"Open up Notes for me"."""
    import commands

    return commands.app_named(match["a"]) and f"open {match['a']}"


def several_new(match):
    """"Open two Finder windows", "open three new tabs"."""
    import commands

    many = {"two": 2, "2": 2, "three": 3, "3": 3, "four": 4, "4": 4}.get(match["n"].lower().split()[0], 2)
    if match["k"].lower() == "tabs":
        return None if match["a"] or not match["new"] else ("do", ("steps", [("browser", "new tab")] * many))
    app = commands.app_named(match["a"]) if match["a"] else ""
    return None if match["a"] and not app else ("do", ("steps", [("app", app)] * bool(app) + [("key", "new")] * many))


def do(*what):
    return lambda match: ("do", what)


def maps(words):
    import outings

    return outings.maps(words)


# ---------------------------------------------------------------- what depends on the page you're on

ON_A_CHART = "https://www.tradingview.com/chart"
SHARE_ON = {"linkedin": "https://www.linkedin.com/sharing/share-offsite/?url=", "x": "https://twitter.com/intent/tweet?url=", "twitter": "https://twitter.com/intent/tweet?url=", "facebook": "https://www.facebook.com/sharer/sharer.php?u=", "reddit": "https://www.reddit.com/submit?url="}
NOT_TO_SHARE = re.compile(r"//(?:[\w-]+\.)*(?:claude\.ai|(?:mail|docs|drive|calendar|accounts|photos)\.google\.com|outlook\.\w+|icloud\.com)|/(?:messages|messaging|inbox|account|settings)\b", re.I)


def page_up():
    return controls.FRONT.get("page") or ""


def just_the_words(match):
    """"Get rid of the clutter on this page": Safari's reader view. Not where there's no article, like YouTube or a chart."""
    site = re.search(r"youtube|tradingview|google\.com|claude\.ai|netflix|spotify", page_up())
    return ("do", ("browser", "reader")) if controls.FRONT.get("app") == "com.apple.Safari" and page_up().startswith("http") and not site else None


def share_it(match):
    """The site's own page for sharing this one. Posting it is yours."""
    import commands
    import links

    page = page_up()
    where = match["s"].lower().replace(" ", "")
    if not page.startswith("http") or links.hands_off(page) or NOT_TO_SHARE.search(page) or re.search(rf"//(?:[\w-]+\.)*{where}\.com", page):
        return None  # on LinkedIn, "share this on LinkedIn" is about the post there
    there = SHARE_ON[where] + quote(page, safe="")
    commands.NOTES[there] = "It's ready to share. Write what you like, and the Post button is yours."
    return "do", ("url", there)


NOT_A_CHANNEL = re.compile(rf"(?:{THIS}|my|his|her|their|your|our|music|news|live|new|first|second|third|next|one)\b", re.I)


def newest_video(match):
    """"Play the newest Rick Shiels video". It has to be a name, so "the latest stock market video" is still a search."""
    import known_names

    name = re.sub(r"^(?:the )?(?:youtube |yt )?", "", match["n"].strip(), flags=re.I)
    a_name = re.match(r"(?-i:[A-Z])", name) or name.lower() in {known.lower() for known in known_names.WATCH.replace("\n", "|").split("|")}
    return ("do", ("video", ("newest", name))) if a_name and len(name.split()) <= 5 and not NOT_A_CHANNEL.match(name) and not re.search(r"\b(?:game|movie|trailer|episode|highlights?|song|music|news|tutorial|lesson|review)\b", name, re.I) else None


WHICH_ONE = {"first": 1, "1st": 1, "one": 1, "top": 1, "second": 2, "2nd": 2, "two": 2, "third": 3, "3rd": 3, "three": 3, "fourth": 4, "4th": 4, "four": 4, "fifth": 5, "5th": 5, "five": 5}


def add_that_one(match):
    """"Add the first one to my cart", on a store's results: its page, then its own button. Checking out is yours."""
    import shopping

    there = shopping.last_search(page_up())
    return ("do", ("steps", [("click", ("", WHICH_ONE.get(match["n"].lower()) or int(match["n"]), "")), ("press", ("add to cart", "button"))])) if there and there[0] else None


def four_stars(match):
    """The filter down the side of Amazon's results."""
    import shopping

    there = shopping.last_search(page_up())
    return ("do", ("click", ("4 Stars & Up", 0, ""))) if there and there[0] == "amazon" else None


def newest_here(match):
    """"Open the newest one", with a folder up."""
    folder = (controls.FRONT.get("title") or "").lower()
    kind = {"downloads": "download", "screenshots": "screenshot"}.get(folder)
    return ("do", ("newest", kind)) if "finder" in controls.FRONT.get("app", "") and kind else None


def open_ones(match):
    """"Which ones are open right now?", over Google's results."""
    import pages

    there = pages.on_google(match[0].strip(" ,.?!"), page_up())
    return there and ("do", there)


def on_the_chart(plainer):
    return lambda match: plainer(match) if page_up().startswith(ON_A_CHART) else None


LOOK_AT = r"(?:play|watch|put on|show me|open(?: up)?|pull up|bring up|see|let me see|find(?: me)?|go to|start|throw on)(?: me)?"
NEWEST = r"(?:newest|latest|most recent|last|new)"
VERBS = r"(?:(?:show|give|get|find|tell|play)(?: me)?|let me see|see|i (?:want|need) to see|pull up|bring up|look up|check|google|search for|search)"
THE_NEWEST = [(re.compile(said, re.I), newest_video) for said in (
    rf"{LOOK_AT} (?:the )?{NEWEST} (?P<n>\S.*?)(?:'s?)? (?:(?:youtube|yt) )?(?:video|vid|upload)(?: (?:on|from) youtube)?",
    rf"(?:{LOOK_AT} (?:the )?{NEWEST} (?:(?:youtube|yt) )?(?:video|vid|upload|one)|(?:the )?{NEWEST} (?:(?:youtube|yt) )?(?:video|vid|upload)) (?:from|by) (?P<n>\S.*?)(?:'s? channel| channel)?(?: (?:on|from) youtube)?",
    rf"(?:{LOOK_AT} )?(?P<n>(?!{LOOK_AT} )(?-i:[A-Z])\S*(?: \S+){{0,3}}?)(?:'s?)? {NEWEST} (?:(?:youtube|yt) )?(?:video|vid|upload)(?: (?:on|from) youtube)?",
)]
BEST_ONLY = [(re.compile(said, re.I), four_stars) for said in (
    r"(?:(?:show(?: me)?|give me|only|just|filter(?: it| them)?(?: by| to)?|i (?:only )?want) )*(?:the )?(?:ones? |things |stuff )?(?:with |rated |that (?:have|are|got) )?(?:at least |over )?(?:four|4) stars?(?: (?:and|&|or) (?:up|above|higher|more|better|over))?(?: only)?",
)]
FIRST = [(re.compile(said, re.I), means) for said, means in (
    (r"(?:get rid of|clear(?: away| out| off)?|remove|hide|take (?:away|off|out)|lose|ditch|turn off|kill|block|strip)(?: out)? (?:all (?:of )?)?(?:the |these |those |that )?(?:clutter|ads|adverts|advertisements|junk|distractions|side ?bars?|noise)(?: (?:and|or) (?:the )?(?:ads|clutter|stuff|junk|pop-?ups))?(?: (?:on|from|off|in|around|of) (?:this|the|here)(?: (?:page|site|article|screen|thing|post|one|story))?)?", just_the_words),
    (r"(?:share (?:this|that|it)(?: (?:page|article|link|story|video|post|site|website|one|chart|news))?|(?:post|put|send|throw|share) (?:this(?: (?:page|article|link|story|video|site|website|one|news))?|(?:that|the) (?:page|article|link|story|video|site|website)|(?:a |the )link(?: to (?:this|it))?)) (?:on|to|onto|up on|over to|out on) (?:my )?(?P<s>linked ?in|x|twitter|facebook|reddit)(?: (?:page|feed|profile|account|wall|timeline))?", share_it),
    (r"(?:add|put|throw|toss|drop|stick) (?:the |number |that )?(?P<n>first|second|third|fourth|fifth|top|1st|2nd|3rd|[45]th|one|two|three|four|five|[1-9])(?: (?:one|item|product|result|option|thing))? (?:in|into|to) (?:my |the )?(?:cart|basket|bag)", add_that_one),
    (rf"{VERBS}(?: for)? (?:the |a )?(?:stock )?(?:ticker|symbol|stock symbol|ticker symbol)(?: symbol)? (?:for|of) (?P<n>.+)", its_ticker),
    (r"(?P<v>pull up|bring up|show me|find(?: me)?|get me|look up|search for|google) (?:something|some stuff|stuff|anything) (?:about|on|for) (?P<q>(?!(?:this|the|that|my) (?:page|site|screen|tab|article|list|desktop|computer|mac)\b|(?:it|this|that|me|us|him|her|them)$).+)", lambda match: f"search for {match['q']}"),
    (r"find out (?P<q>(?:who|what (?:time|day|year)|when|where|how (?:much|many|long|far|old|tall|big|late|early)) .+)", find_out),
    (r"(?P<v>click|press|tap|hit|select)(?: on)? where (?:it|the page|this) says (?P<q>.+)", lambda match: f"click {match['q']}"),
    (r"(?:what(?:'s| is)|how(?:'s| is)) (?P<w>this|that|the) (?P<k>stock|company|ticker|chart) (?:at|trading(?: at)?|doing)(?: (?:right now|now|today))?", lambda match: f"pull up {match['w'] if match['w'].lower() != 'the' else 'this'} stock"),
    (r"(?:pull up|bring back|bring up|open|go back to|go to|show me|get back to|take me back to)(?: again)? (?:that|the) (?:thing|stuff) (?:that |which )?(?:i|we)(?: was| were|'d been| had been)? (?:just )?(?:looking at|on|reading|browsing|viewing|at)(?: (?:earlier|before|just now|a (?:minute|second) ago|again))*", lambda match: "go back to the last page I was on"),
    (r"(?:play|find|put on|search for|look up|pull up|what's|what is)(?: me)? (?:the|that|a) (?P<q>song (?:that goes|that says|with the (?:lyrics|words)|that's like) .+)", lambda match: ("do", ("url", youtube(match["q"])))),
    (rf"(?:i'm (?:bored|sad|tired|stressed)[\s,]+)?(?:(?:can you |please )?(?:put on|play|show me|find me|find|watch|let's watch|i (?:want|need) to (?:hear|watch|see)))(?: me)? something (?P<m>{'|'.join(MOODS)})", in_the_mood),
    (r"(?:open|pull up|get|start|take|give me|find|find me|show me|i (?:want|need)(?: to take)?|let me take) (?:a|an|another|some|the) (?:free )?practice (?P<k>tests?|exams?|quiz|quizzes|questions?|problems?) (?:for|on|about) (?:the |my )?(?P<q>.+)", lambda match: f"search for {match['q']} practice {match['k']}"),
    (r"(?:look up|look for|search for|search|find(?: me)?|google|show me|tell me about) (?P<q>(?:the )?(?!shoe carnival|way ?fair)(?-i:[A-Z])[\w'&]+(?: (?-i:[A-Z])[\w'&]+){0,3} (?:festival|fest|fair|parade|marathon|carnival|rodeo)\b.*)", lambda match: ("do", ("url", google(match["q"])))),
    (r"(?:watch|show me|see|pull up|bring up|play|let me see|find|put on|look up)(?: me)? (?:the |some |all the )?(?:best |full |latest )?(?P<h>highlights?|recap|replay) (?:from|of|for) (?:the )?(?P<q>(?!(?:my|this|that|our|it)\b).+)", lambda match: ("do", ("url", youtube(f"{match['q']} {match['h'].lower()}")))),
    (r"(?:open|make|create|start|write|take|begin)(?: me)?(?: up)? (?:a |another )?(?:new |blank )?note,?(?: and)? (?:call it|name it|title it|label it|titled|named) (?P<q>.+)", lambda match: f"make a note called {match['q']}"),
    (rf"(?:(?:find(?: me)?|search for|look(?:ing)? for|look up|show me|pull up|is there|are there|i'm looking for|i (?:need|want)|where(?:'s| is| can i find)|do you know of) )(?P<q>(?:a |an |any |some |the )?(?:[\w'&-]+ ){{0,4}}?{SPOTS} {WHAT_ITS_LIKE}.+)", a_spot),
    (r"(?:scroll|go|move|jump)(?: down| up)?(?: to)?(?: about| around)? (?:half ?way|the half ?way (?:point|mark)|the middle)(?: (?:down|up|through))?(?: (?:the|this) (?:page|article|site|post))?", lambda match: "scroll to the middle of the page"),
    (r"open up (?P<a>[\w .]+?)(?: (?:for me|please|real quick|right quick|now|again))+", by_name),
    (r"(?:(?:turn on|switch(?: over)? to|use|set|enable|go to|make it) )?(?:auto(?:matic)?(?:ally)? )?dark mode (?:only )?(?:at night|automatically|at sunset|after (?:dark|sunset)|when it(?:'s| gets) dark|in the evenings?|on a schedule)|(?:(?:turn on|set|enable|use) )?auto(?:matic)? dark mode|(?:automatically )(?:turn on|switch to) dark mode(?: at night)?",
     do("settings", "com.apple.Appearance-Settings.extension")),
    (r"open (?:up )?(?P<n>two|three|four|2|3|4|a couple(?: of)?)(?P<new>(?: (?:new|more|blank|empty|separate|extra))*)(?: (?P<a>(?!new|more|blank|empty)[\w. ]+?))? (?P<k>windows|tabs)", several_new),
    (r"(?:play|put on|listen to|throw on)(?: me)? (?:the )?podcast (?:called |named )?(?P<q>.+)", lambda match: ("do", ("url", youtube(f"{match['q']} podcast")))),
    (rf"schedule (?P<x>(?!a (?:meeting|call)\b)\S.{{2,50}}?) (?P<w>(?:for|on) {DAY}(?: (?:morning|afternoon|evening|night))? at {CLOCK}(?: ?(?:a\.?m\.?|p\.?m\.?|o'clock|thirty|fifteen|forty five))*|{DAY} at {CLOCK}(?: ?(?:a\.?m\.?|p\.?m\.?|o'clock|thirty|fifteen|forty five))*)", on_the_calendar),
    (r"(?:go to|open|open up|pull up|take me to|bring up|show me|get me to|visit|check out|get on|go on) (?P<n>.+?)(?:'s)? (?:web ?site|home ?page)", the_website),
    (r"(?:go to|open|open up|pull up|take me to|bring up|show me|get me to|visit|check out) (?P<n>[\w&. ]+?)'s (?P<q>[\w& ]{3,30}?) page", someones_page),
    (r"(?:restart|relaunch|reopen|reboot) (?:the )?(?P<a>.+?)(?: app)?|(?:quit|close) (?:the )?(?P<b>.+?)(?: app)? and (?:reopen|re-?open|restart|relaunch|open) it(?: (?:back up|again|up))*", lambda match: start_over(match) if match["a"] else None),
    (rf"(?:where|what)(?: did|'d) (?:the )?(?P<n>nasdaq(?: 100)?|dow(?: jones)?|s ?(?:&|and) ?p(?: 500)?|russell(?: 2000)?|vix) (?:close|finish|end|open|settle|land)(?: up)?(?: at)?{WHEN}", lambda match: f"pull up a chart of the {match['n']}"),
    (r"(?:open|go to|pull up|bring up|launch)(?: up)? (?:my |the )?(?:system |mac )?(?:settings|preferences)(?: app)?,? (?:and|then|and then) (?:go to|open|click(?: on)?|pull up|show me|find|select)(?: the| my)? (?P<q>[\w \-]{3,30}?)(?: settings)?", lambda match: f"open {match['q']} settings"),
    (r"hide (?:everything|all (?:of )?(?:the |my )?(?:apps|windows)|every other (?:app|window)) (?:else|but this|except (?:this|for this)(?: one)?)|hide (?:all (?:of )?)?(?:the |my )?other(?:s| apps| windows)", do("key", "hide others")),
    (r"(?:switch|go|flip|jump|cycle) (?:between|through) (?:all )?(?:of )?(?:my |the )?(?:open )?windows|(?:show|let me see)(?: me)? (?:my|the) (?:open )?windows", do("mission control", None)),
    (r"(?:(?:turn|set|put|crank|bring|make) )?(?:the |my )?(?:screen |display )?brightness (?:(?:all the way|way) (?P<u>up|down)|to (?:the )?(?P<m>max(?:imum)?|full|min(?:imum)?|lowest|highest))|(?:turn|crank|bring) (?P<v>up|down) (?:the |my )?(?:screen |display )?brightness all the way|"
     r"(?:put|set|turn|make) (?:the |my )?(?:screen|display|brightness) (?:on |at |to )?(?P<f>full|max(?:imum)?|the (?:brightest|dimmest))(?: brightness)?",
     lambda match: f"set the brightness to {0 if re.search(r'down|min|lowest|dimmest', ' '.join(filter(None, match.groups()))) else 100}"),
    (r"(?P<a>open (?:up )?(?:my |the )?notes(?: app)?),? (?:and|then|and then) (?:start|make|create|open|write|begin|take)(?: up)?(?: me)? (?:a |another )?(?:new |blank )?(?:one|note)", lambda match: "make a new note"),
    (r"(?P<a>(?:go to|open(?: up)?|get on|pull up) \S.{1,20}?,? (?:and|then|and then) (?:find|look for|search for|get|watch)) (?:me )?(?:a|an|some) (?P<q>\w+)", lambda match: f"{match['a']} {match['q']}" if re.search("netflix|hulu|youtube|spotify|disney|max", match["a"], re.I) else None),
)]
INSTEAD = [(re.compile(said, re.I), means) for said, means in (
    (r"(?:show me |pull up |see |tell me |let me see )?(?:what(?:'s| is| are)|the|what things are)(?: (?:everybody|everyone|people) (?:searching|googling|looking up))? ?(?:trending|trends|trending (?:topics|searches|stuff))(?: (?:right now|today|now|on google|in the (?:us|country|world|news)))*", lambda match: ("do", ("url", "https://trends.google.com/trending?geo=US"))),
    (r"(?:run|take|bring|move|switch|flip|get|put|throw|kick|bump|slide)(?: me| it| this| us| that)? (?:over |up |down |out |back )*(?:to|on|onto) (?:the )?(?P<t>daily|weekly|monthly|hourly)(?: (?:chart|timeframe|time frame|view))?", on_the_chart(lambda match: f"go to the {match['t']}")),
    (r"(?:pull|put|throw|bring|stick|open|get|show|drop|slap)(?: me)? (?:up )?(?P<n>\S.{1,30}?)(?: up| in| over| right)* (?:next to|beside|alongside|side by side with) (?:it|this|that|this one|that one|this chart|that chart|mine)", on_the_chart(lambda match: f"put {match['n']} next to this")),
    (r"(?:(?:what(?:'s| is| does)|how(?:'s| is)|where(?:'s| is)|check|show me|pull up|see|look at|tell me|give me)(?: on)? )(?:the )?(?:cnn )?fear (?:and|&|n|in) greed(?: (?:index|meter|gauge|score|number|reading|level))?(?: (?:at|right now|now|today|looking|doing|sitting|like|reading|say|saying))*", lambda match: ("do", ("url", "https://www.cnn.com/markets/fear-and-greed"))),
    (r"(?:(?:is|are) there |do we have |have we got |we got |got )?(?:any(?:thing)?|some(?:thing)?|what|what's|what is)?(?: (?:big|major|important|huge|high impact|market moving|worth watching))+ (?:(?:news|numbers?|data|reports?|events?|releases?|stuff|thing) )?(?:coming out|dropping|coming up|on the calendar|scheduled|releasing|hitting|due)(?P<w>(?: (?:today|tonight|tomorrow|this week|next week|this morning|this afternoon|(?:on )?(?:mon|tues|wednes|thurs|fri)day))*)", lambda match: f"any red folder news{re.sub(' (?:tonight|this (?:morning|afternoon)|on)', lambda said: ' today' if said[0] != ' on' else '', match['w'], flags=re.I) or ' today'}"),
    (r"(?:when|what time)(?:'s| is| does| do)? (?:the |they ring the )?bell(?: (?:ring|go off|today|tomorrow))*", lambda match: "when's the opening bell"),
    (r"(?:(?:which|what|are|is|any)\b.*|(?:the )?(?:ones?|places) (?:that are )?)\bopen\b.*", open_ones),
    (rf"(?:open|show me|pull up|get|bring up|see|let me see|look at)(?: up)? (?:the )?{NEWEST}(?: (?:one|file|thing|item))?(?: (?:in|from) (?:here|there|this folder))?", newest_here),
    (r"(?:let'?s |can we |i (?:want|need) to |let me |could we )?(?:take |have |get )?(?:a )?(?:quick |good |closer )?look at (?P<n>[\w'&. -]{3,60})", someone),
    (r"(?:show me|let me see|see|tell me) where (?P<n>.+?)(?:'s at|'s trading| is(?: (?:at|trading|sitting))?|'s)(?: (?:at|right now|now|today|trading at))*", a_chart),
    (rf"(?:what|how)(?: did|'d) {MARKET} (?:do|close|finish|end|look|perform){WHEN}", lambda match: "how's the market doing"),
    (rf"(?:how|what|where)(?: did|'d) (?P<n>.+?) (?:do|close|finish|end|open|perform|trade)(?: up)?(?: at)?{WHEN}", its_day),
    (r"what(?:'s| is| are) the most (?P<a>shorted|volatile|expensive|popular|traded|valuable|held|undervalued|overvalued|hated) (?:stocks?|compan(?:y|ies)|etfs?)(?: (?:right now|today|this week|on the market|in the (?:market|s ?(?:&|and) ?p)))*", lambda match: f"google the most {match['a']} stocks"),
    (r"(?:what(?:'s| is| are)|when(?:'s| is| are)) (?P<n>.+?)(?:'s|') (?:next |upcoming |latest )?earnings(?: (?:date|call|report|release|announcement))?(?: (?:coming up|next|again))*", its_earnings),
    (r"(?:find|get|show|give)(?: me)? (?:an?|some|a good|a recent) (?:news )?articles? (?:about|on) (?P<q>.+)", lambda match: f"find me articles about {match['q']}"),
    (r"(?:find out |tell me |show me |look up |what'?s )?(?:when|what time)(?: does)? the sun (?:sets?|goes? down)(?: (?:today|tonight))?", lambda match: "when does the sun go down"),
    (r"(?:find out |tell me |show me |look up |what'?s )?(?:when|what time)(?: does)? the sun (?:rises?|comes? up)(?: (?:today|tomorrow))?", lambda match: "when does the sun come up"),
    (rf"(?:check|look (?:on|through|around on|at)|browse|try|go through|dig through) (?P<s>[\w.& ]{{3,20}}?) (?:for|to find) (?P<q>.+)", on_that_site),
    (r"how much (?:does|do|would|will|did) (?P<n>.+?) (?:cost|run|go for|sell for|retail for|set me back)(?: (?:now|these days|today|right now|new|used))?", costs),
    (r"(?:map(?: out)?|plan(?: out)?|chart|plot|find(?: me)?|get me|give me|show me) (?:a|the|the best|the fastest|the quickest) (?:route|course|way|drive) to (?P<p>.+)|(?:navigate|route) (?:me |us )?to (?P<p2>.+)", lambda match: match["p"] and a_route(match) or None),
    (r"(?:show me |tell me )?how (?:do|can|would|should) (?:i|we|you) (?:get|drive|walk|go) (?:over |up |down |out |back )?to (?P<p>.+)|how to get to (?P<p2>.+)", lambda match: match["p"] and directions(match) or None),
    (r"(?:play|put on|listen to|throw on|find|watch)(?: me)? (?P<q>(?:a|an|some|any) (?:\S+ ){0,3}podcasts?(?: (?:about|on|for|with) .+)?)", a_podcast),
    (r"(?:put|throw) on (?P<q>(?:the|a|an|some) .*\b(?:theme(?: song| music)?|soundtrack|music|songs?|album|playlist|video|clip|trailer|episode|highlights|replay|radio|mix|beats|remix|concert|interview|documentary|lecture))", play_it),
    (r"(?:check|look at|read|go through|see) (?:my |the )?(?:e-?mails?|inbox|gmail)", lambda match: "open my email"),
    (r"(?:what(?:'s| is)|show me|tell me) (?:the |today's |tomorrow's |tonight's )?(?:high|low)(?: temp(?:erature)?)?(?P<w>(?: (?:for|today|tonight|tomorrow|this weekend|outside|on \w+day))+)|what(?:'s| is) (?:today's|tomorrow's|tonight's) (?:high|low)", lambda match: "what's the weather" + (match["w"] or "").replace(" for", "")),
    (r"(?:find|show me|go to|scroll to|see|check) where (?:it|this|the page|the article|this page) (?:says?|talks? about|mentions?) (?P<q>.+)|where (?:does|did) (?:it|this|the page|the article|this page) (?:say|talk about|mention) (?P<q2>.+)",
     lambda match: f"find the word{'s' * (len((match['q'] or match['q2']).split()) > 1)} {match['q'] or match['q2']} on this page"),
    (r"(?:pick|choose|check|select|go with|tick) (?:the )?(?P<n>first|second|third|fourth|fifth|last|1st|2nd|3rd|4th) (?P<w>option|answer|choice|box|one|button|circle)", lambda match: f"click the {match['n']} {match['w']}"),
    (r"what channel(?:'s| is) (?P<n>the .+?|.+? game) on(?: (?:tonight|today|right now|now))*", lambda match: f"google what channel {match['n']} is on tonight"),
    (r"(?:let's |let me |can we |we should )?(?:look at|see|check|check out|go over) the (?:news|headlines)", lambda match: "show me the news"),
    (r"(?:i(?:'ve)? (?:have|got|have got) )?(?P<q>(?:a|an|my|the) [^,]{3,60}?)[\s,.;]+(?:so |and |please |can you |could you )*(?:remind me|don't let me forget|do not let me forget)(?: about (?:it|that))?", lambda match: f"remind me about {match['q']}"),
    (r"(?:i(?:'ve)? (?:gotta|got to|have to|need to|must|should|want to|'d better) )?(?P<q>(?!(?:don't|do|can|could|will|would|please|and|just|what|when|how|why|i|to)\b)[^,]{4,60}?)[\s,.;]+(?:so |and |please |can you |could you )*(?:remind me|don't let me forget|do not let me forget)(?: about (?:it|that)| to(?: do (?:it|that))?)?(?P<w> (?:at|on|in|tomorrow|tonight|this|next|later|by|before|around)\b.{0,30})?", why_then_remind),
    (r"(?:i (?:lost|can't find) my tabs?|where(?: did|'d) (?:my|the|that) tabs? go|where(?:'s| is| are) my tabs?)", lambda match: "show me all my tabs"),
    (r"(?:i (?:lost|can't find) my windows?|where(?: did|'d) (?:my|the|that) (?:windows?|apps?) go|where(?:'s| is| are) my windows?)", lambda match: "show me all my open windows"),
    (r"i(?:'m| am) (?:so |really |super )?(?:hungry|starving|famished)", lambda match: "find a restaurant near me"),
    (r"(?:turn|put|throw) on the (?:ball ?)?game", lambda match: "who's playing tonight"),
    (r"when(?:'s| is| are) the next (?P<q>.+)", the_next_one),
    (r"when(?:'s|'re| is| are| does| do| did| will)? (?P<q>.+)", when_it_is),
    (r"i (?:need|want|could use|need to see|want to see|wanna see|gotta see|have to see|'d like to see|would like to see) (?P<q>(?:the|my|a|an) .+)", you_need),
    (r"(?:(?:see|check|look at|find out|show me|let me see|look up|tell me) )?what(?:(?:'s| is) on sale at (?P<s>.+?)|(?: does| do)? (?P<s2>.+?) (?:has|have)(?: got)? on (?:sale|clearance|special))(?: (?:right now|today|this week|this weekend))*", on_sale),
    (r"(?:what(?:'s| is|'re| are)) (?P<n>.+?) (?P<w>buying|selling|investing in|worth)(?: (?:right now|lately|these days|this (?:month|quarter)))?", lambda match: a_big_name(match) and f"google what is {match['n']} {match['w']}"),
    (r"(?:show me|pull up|look up|see|let me see|find|check) (?P<n>.+?)'s? (?P<w>portfolio|holdings|(?:latest |recent )?trades|net worth|(?:latest |recent )?(?:interview|speech|tweets?))", a_big_name),
    (r"(?:show me|let me see|pull up|bring up|check(?: on)?|open) (?P<n>(?-i:[A-Z])[\w&'.]+(?: (?-i:[A-Z])[\w&'.]+){1,3})(?: (?:real quick|please|for me))*", lambda match: a_company(match["n"])),
    (r"find(?: me)? (?P<q>(?:a|an|some|the best|a good|the cheapest|the closest|good) .+)", look_it_up),
    (r"find(?: me)? (?P<q>(?:(?:more|some|the best|any|good|recent|all the) )?(?:reviews?|information|info|details|facts|statistics|stats|tips|examples|tutorials|instructions|recipes|coupons|deals|tickets|jobs|internships|classes|courses|events|concerts|pictures|photos|videos|books|podcasts|tee times|directions) "
     r"(?:of|about|on|for|in|near|from|to|at|with|by) .+)", look_it_up),
    (r"find out (?P<q>(?:when|where|who|what (?:time|day|year)|how (?:much|many|long|far|old|tall|big|late|early)|which|what) .+)", find_out),
    (r"what time (?P<q>(?:is|does|do|are|did|will|was) .+)", what_time),
    (r"(?:who|what|when|where|which|how)(?:'s|'re| is| are| was| were| did| do| does| has| have| will| many| much| old| long)? .+", about_a_team),
    (r"(?:call|phone) (?:the |a )?(?P<q>(?:closest|nearest) .+)", lambda match: f"find the {match['q']}"),
    (r"(?:what(?:'s| is)|where(?:'s| is)|find|show me)(?: me)? (?:the )?cheap(?:est)? gas(?: prices?)?(?: (?:around|near|in|close to) (?:here|me|town|by))?", lambda match: "find cheap gas near me"),
    (r"(?:don't|do not) let me forget (?P<q>(?:to|about|that) .+)|(?:make sure|help me) (?:i |to )?(?:don't forget|remember) (?P<q2>(?:to|about|that) .+)", lambda match: f"remind me {match['q'] or match['q2']}"),
    (r"(?:what|which|do i have any|are there any|have i got any|any)(?: upcoming| other)? reminders(?: (?:do i have|have i got|are there|are left|set|today|for today|coming up))*", lambda match: "show me my reminders"),
    (r"(?:read|show|check|open|see|pull up)(?: me)? (?:my |the )?(?:last |latest |new |recent |unread )*(?:texts?|text messages?|imessages?)|(?:do i have |have i got |are there )?any (?:new |unread )*(?:texts?|text messages?|imessages?)", lambda match: "open Messages"),
    (r"(?P<v>look up|search for|search up|search|google|look for|search the web for|search online for) (?P<q>.*\b(?:my|our)\b.*)",
     lambda match: None if PRIVATE.search(match["q"]) or THEN_MORE.search(match["q"]) else ("do", ("url", google(match["q"])))),
)]


def youtube(words):
    import commands

    return commands.search_site("youtube", words)


def google(words):
    import commands

    return commands.google(words)


def look(rules, text, anywhere=True):
    import commands

    if not text or len(text.split()) > 24:
        return None
    by_name = bool(commands.BY_NAME.match(text))
    if (not anywhere and not controls.FRONT["app"] or controls.CLAUDE_APP.search(controls.FRONT["app"])) and not by_name:
        return None  # said to Claude, it's his
    said = re.sub(r"^(?:(?:ok|okay|now|then|and|so|also|alright|please|hey)[\s,]+)+", "", commands.own_words(text), flags=re.I)
    for pattern, means in rules:
        match = pattern.fullmatch(said)
        better = match and means(match)
        if better and isinstance(better, str) and commands.norm(better) != commands.norm(said):
            return f"Shannon, {better}" if by_name else better
        if better and isinstance(better, tuple):
            return better
    return None


def the_newest(text):
    """("video", ("newest", "Rick Shiels")) for the newest video from someone's channel. It goes ahead of the page you're on, where "play the newest ..." would be a link."""
    found = look(THE_NEWEST, re.sub(r"[\s,.!?]+$", "", text))
    return found[1] if found else None


def just_the_best(text):
    """("click", ...) for "only four stars and up" on Amazon's results. It goes ahead of narrowing the search, which would only add the words to it."""
    found = look(BEST_ONLY, re.sub(r"[\s,.!?]+$", "", text))
    return found[1] if found else None


def first(text):
    """A plainer sentence for what would be taken for something else, ("do", what to do), or None."""
    return look(FIRST, text)


def instead(text):
    """The same for a sentence that nothing else knows what to do with."""
    return look(INSTEAD, text, anywhere=False)
