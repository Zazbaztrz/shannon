"""The same request, put another way. "Show me where the VIX is" is a chart of the VIX, and "map out a route to Savannah" is directions.

first(text) is for sentences that would be taken for something else, so it goes ahead of the rest. instead(text) is for the ones nothing
else knows what to do with. Both give back a plainer sentence that Shannon knows already (or what to do), and all her usual rules apply to it.
To teach her another way of saying something, add a line to FIRST or INSTEAD.
"""

import re
import time
from urllib.parse import parse_qs, quote, quote_plus, urlencode, urlsplit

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
    name = re.sub(r" (?:cost|costs|go for|goes for|run)$", "", match["n"], flags=re.I)
    words = re.sub(r"^(?:a|an|the|some) ", "", name, flags=re.I)
    return None if re.fullmatch(THIS, name, re.I) or FOR_CLAUDE.search(words) or len(words.split()) > 7 else f"how much is {name}" if knows(f"how much is {name}") else f"search for {words} price"


ABOUT_YOU = re.compile(r"\b(?:my|our|your|this|that|these|those|it|its|he|she|they|them|we|us|you|i|i'm|me|him|her|his|their|here)\b", re.I)
YOURS_TO_KNOW = re.compile(r"\b(?:meeting|class|appointment|practice|interview|party|dinner|lunch|breakfast|brunch|call|shift|lesson|exam|test|quiz|due|deadline|reservation|flight|train|bus|ride|pickup|delivery|package|wedding|service|mass|rehearsal)\b", re.I)


def find_out(match):
    turned = re.fullmatch(r"(?P<w>when|where|who|what time|how \w+) (?P<n>(?:the |my |this |their |its )?[\w' ]{2,30}?) (?P<v>is|are|was|were|does|do|did)(?P<r> .+)?", match["q"], re.I)
    if turned and page_up().startswith(ON_A_CHART):  # "find out when earnings are", with a chart up
        return f"{turned['w']} {turned['v']} {turned['n']}{turned['r'] or ''}"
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
    import spotify

    wanted = MOODS[match["m"].lower()]
    if re.search(r" (?:music|songs)$", wanted) and spotify.have() and "youtube" not in page_up():  # your own app plays it right away
        return "do", ("spotify", ("play", wanted, False))
    return f"search YouTube for {wanted}"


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


def at_the_pump(match):
    """"How much is gas in Denver", "find me cheap gas", "I need gas"."""
    kind = match["x"].lower()
    if re.fullmatch(r"what(?:'s| is| are)(?: the)? (?:gas|gasoline)|(?:pull|look) up (?:gas|gasoline)(?: prices)?", match[0], re.I):
        return "do", None  # a question about what it is, or something to look up
    words = "cheap gas" if "cheap" in kind else "gas stations" if re.match(r"(?:i (?:need|want)|get|find|where)\b", match[0], re.I) else "gas prices"
    words = f"{re.sub(r'^ at (?:the |a )?', '', match['s'])} {words}" if match["s"] else words
    page = "url", maps(words + (match["w"] or " near me"))
    return "do", page if words.endswith("gas stations") else ("steps", [page, ("spot", ("best", "cheapest", 0))])  # and then she says who has it for the least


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


def something_to_buy(words):
    import shopping

    return bool(shopping.mentions(words)) or shopping.product_level(shopping.item(words)) == 2


def done_as(said):
    """The same as saying that instead."""
    import commands

    return "do", commands.parse(said)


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
    if not page.startswith("http") or links.hands_off(page) and "tradingview.com" not in page or NOT_TO_SHARE.search(page) or re.search(rf"//(?:[\w-]+\.)*{where}\.com", page):
        return None  # on LinkedIn, "share this on LinkedIn" is about the post there
    there = SHARE_ON[where] + quote(page, safe="")
    commands.NOTES[there] = "It's ready to share. Write what you like, and the Post button is yours."
    return "do", ("url", there)


NOT_A_CHANNEL = re.compile(rf"(?:{THIS}|my|his|her|their|your|our|music|news|live|new|first|second|third|next|one)\b", re.I)


def newest_video(match):
    """"Play the newest Rick Shiels video". It has to be a name, so "the latest stock market video" is still a search."""
    import known_names

    name = re.sub(r"^(?:the )?(?:youtube |yt )?|(?:(?<=s)['\u2019]|['\u2019]s)$", "", match["n"].strip(), flags=re.I)
    import commands

    right = commands.fix_words(f"Play {name}")  # "Rickshield"
    name = right[5:] if right.startswith("Play ") and len(right) > 6 else name
    a_name = re.match(r"(?-i:[A-Z])", name) or name.lower() in {known.lower() for known in known_names.WATCH.replace("\n", "|").split("|")}
    return ("do", ("video", ("newest", name))) if a_name and len(name.split()) <= 5 and not NOT_A_CHANNEL.match(name) and not re.search(r"\b(?:game|movie|trailer|episode|highlights?|song|music|news|tutorial|lesson|review)\b", name, re.I) else None


WHICH_ONE = {"first": 1, "1st": 1, "one": 1, "top": 1, "second": 2, "2nd": 2, "two": 2, "third": 3, "3rd": 3, "three": 3, "fourth": 4, "4th": 4, "four": 4, "fifth": 5, "5th": 5, "five": 5}


def add_that_one(match):
    """"Add the first one to my cart", on a store's results: its page, then its own button. Checking out is yours."""
    import shopping

    there = shopping.last_search(page_up())
    return ("do", ("steps", [("click", ("", WHICH_ONE.get(match["n"].lower()) or int(match["n"]), "")), ("press", ("add to cart", "button"))])) if there and there[0] else None


A_CART = re.compile(r"//(?:www\.)?[^/?#]+/(?:[\w-]+/)*(?:my|shopping)?-?(?:cart|basket|bag)\b|checkoutcartdisplayview|//cart\.", re.I)
NOT_IN_A_CART = re.compile(r"\b(?:accounts?|address|cards?|payments?|passwords?|tabs?|windows?|pages?|sites?|apps?|orders?|coupons?|codes?|histor\w+|e-?mails?|messages?|notes?|reminders?|timers?|alarms?|alerts?|me|us|you|everything|all|volume|ads?|sentences?|words?|paragraphs?|text|voice|letters?|lines?|pins?|from|in|and|break|picture|lists?|appointments?|events?|calendar|meetings?|trips?|songs?|playlists?|files?|folders?|photos?)\b", re.I)


def out_of_my_cart(match):
    """"Take the golf balls out of my cart": its own Delete button there. It can always go back in."""
    import links
    import shopping

    page, named = page_up(), (match.groupdict().get("s") or "").lower()
    said = (match["w"] or match.groupdict().get("w2") or "").strip()
    what = re.sub(r"^(?:the|those|these|that|this|my|a|an|some)\b ?| ?\bones?$", "", re.sub(rf"^(?:{THIS}|(?:this|that) one|them|those|these)$", "", said, flags=re.I), flags=re.I).strip()
    what = re.sub(r"^(?:number|item|product) (?=\w+$)", "", what, flags=re.I)
    what = str(WHICH_ONE[what.lower()]) if what.lower() in WHICH_ONE else what
    here = bool(A_CART.search(page))
    if NOT_IN_A_CART.search(what) or not here and "s" not in match.groupdict():
        return None
    theirs = named or next((store for store, cart in shopping.CARTS.items() if page.startswith("http") and links.host(cart) == links.host(page)), "")
    if here and (not named or theirs == named and links.host(shopping.CARTS.get(named, "")) == links.host(page)):
        return "do", ("uncart", what)
    return ("do", ("steps", [("url", shopping.CARTS[theirs]), ("uncart", what)])) if theirs in shopping.CARTS else None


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


def put_away(match):
    """"Put Spotify away" hides it."""
    import commands

    return f"hide {match['a']}" if commands.app_named(match["a"]) else None


def on_the_line(match):
    """"What's the spread on the Clemson game?" It's a look-up, and the top of Google has it."""
    import commands

    if re.fullmatch(r"(?:the |this |that |tonight's )?(?:game|match|fight)", match["g"], re.I):
        return None  # which one?
    what = {"over under": "over under", "over/under": "over under", "money line": "moneyline", "moneyline": "moneyline", "line": "betting line", "odds": "odds"}.get(match["k"].lower(), match["k"].lower())
    return "do", ("url", commands.google(f"{match['g']} {what}"))


def the_news_on(match):
    import commands

    name = re.sub(r"[\s,]+(?:please|happening|for me)$", "", match["n"], flags=re.I)
    its_own = commands.SITES.get(commands.simple_name(name)) if re.search(r"\b(?:from|on)\b", match[0], re.I) else None  # "what's the latest from CNN?"
    return "do", ("url", its_own or commands.google(name) + "&tbm=nws")


def who_runs_it(match):
    """"Who's the CEO of this company?", with its chart up."""
    import commands

    name = (commands.LAST.get("symbol") or "").split(":")[-1]
    return ("do", ("url", commands.google(f"{name} stock {'CEO' if match['r'].lower() == 'ceo' else 'CFO' if match['r'].lower() == 'cfo' else match['r'].lower()}"))) if name else None


def longer_bars(match):
    """Every bar a year, or a quarter. TradingView has those, and there's no word for them in the charts' own list."""
    import commands

    symbol = commands.LAST.get("symbol")
    return ("do", ("url", commands.chart_url(symbol, "3M" if re.match("quarter|three|3", match["t"], re.I) else "12M"))) if symbol else None


def look_at_it(match):
    return ("do", ("look", match[0])) if page_up().startswith(ON_A_CHART) else None


def their_linkedin(match):
    """"Open Sam's LinkedIn": everybody by that name. Anywhere else, "Sam's profile" could be on any site."""
    import vocab

    if not re.search("linkedin", match[0], re.I) and "linkedin.com" not in page_up() or match["n"].split()[0].lower() not in vocab.FIRST_NAMES:
        return None  # "Fidelity's LinkedIn" is a company's own page
    return "do", ("url", "https://www.linkedin.com/search/results/people/?keywords=" + quote(match["n"]))


IN_MAIL = re.compile(r"\b(?:receipts?|invoices?|confirmations?|orders?|itinerar\w+|tickets?|reservations?|statements?|e-?mails?|messages?|attachments?|pdfs?|contracts?|offer(?: letter)?s?|applications?|interviews?|newsletters?|codes?|shipping|tracking|deliver\w*|packages?|bills?|payments?|refunds?|invit\w+|rsvps?|forms?|w-?2s?|1099s?|resumes?|transcripts?|subscriptions?|renewals?|bookings?|thread|memo|agenda|notes? from)\b|^from\b", re.I)


def find_in_mail(match):
    """"Search for the receipt from Apple", with Gmail up, is in your mail. "Google it" and "on the web" aren't."""
    words = re.sub(r"^(?:(?:the|an?|any|all|my|that|some) )+(?=\S)", "", match["q"], flags=re.I)
    if not re.match(r"search", match[0], re.I) and not IN_MAIL.search(words):
        return None  # "find the capital of Spain"
    if "mail.google.com" not in page_up() or re.search(r"\b(?:web|internet|google|online|youtube|(?<!from )amazon|near me|directions|weather|price of|chart|stock)\b", match["q"], re.I) or re.fullmatch(THIS, words, re.I):
        return None
    return "do", ("url", "https://mail.google.com/mail/u/0/#search/" + quote(words).replace("%20", "+"))


def your_folder(match):
    import commands

    name = re.sub(r" folder$", "", match["f"], flags=re.I)
    return f"open my {name}" if name.lower() in commands.FOLDERS else None


MEANT_TO_BE_WRITTEN = re.compile(  # "write buy new wedges", and not "write three sentences about Rome"
    r"(?!.*\b(?:about the|describing|explaining|using the|based on|paragraphs?|sentences?|essay|poem|story)\b)(?:i(?:'m|'ll|'ve|'d)?|we(?:'re|'ll|'ve)?|you(?:'re|'ll)?|he(?:'s|'ll)?|she(?:'s|'ll)?|they(?:'re|'ll)?|hey|hi|hello|dear|good (?:morning|afternoon|evening)|thanks?|thank you|yes|yeah|no|sure|sounds|see you|let's|let me|are|is|do|did|can|could|will|would|what|when|where|how's|who|sorry|just|happy|looking forward|"
    r"following up|buy|call|pick up|get|don't|remember|meet|go|pay|finish|study|order|send|ask|tell|check|book|schedule|take|bring|work|practice|clean|wash|fix|return|renew|print|drop|cancel|turn in|read|watch|milk|eggs|todo|to do)\b", re.I)


def write_it_here(match):
    """"Say are we still on for Thursday", with a new message open, goes in the message. In a note or a document it's typed. "Write a poem about golf" is Claude's."""
    words = match["q"]
    if re.match(r"(?:an? |the |some |me\b|my |something|this|that|it\b|up\b|down\b|out\b|about |back|to |like |more|code|please|together)", words, re.I) or not re.match("say|tell", match["v"], re.I) and not MEANT_TO_BE_WRITTEN.match(words):
        return None
    if re.search(r"mail\.google\.com.*(?:compose=|view=cm)", page_up()):
        return "do", ("fill", ("message", words[:1].upper() + words[1:], False))
    here = re.search(r"apple\.Notes|TextEdit|Stickies|microsoft\.Word|iWork\.Pages", controls.FRONT.get("app") or "") or re.search(r"docs\.google\.com/document", page_up())
    return ("do", ("type", words)) if here and re.match("write|type|put", match["v"], re.I) else None


def near_that_place(match):
    """"Find parking near there", with a place up on Google Maps."""
    import commands
    import spots

    place = spots.name_on(page_up()) if re.search(r"google\.\w+/maps/(?:dir|place|search)", page_up()) else ""
    return ("do", ("url", "https://www.google.com/maps/search/?api=1&query=" + quote(f"{match['q'][:1].lower()}{match['q'][1:]} near {place}").replace("%20", "+"))) if place else None


def name_up():
    """The place that's up on Google Maps."""
    import spots

    return spots.name_on(page_up())


def over_at_gmail(plainer):
    return lambda match: plainer(match) if "mail.google.com" in page_up() else None


def in_an_app(app, plainer):
    return lambda match: plainer(match) if re.search(app, controls.FRONT.get("app") or "", re.I) else None


def not_a_video(match):
    if re.match(r"(?:i|we|it|he|she|they|you|i'd|we'd) (?:was|were|am|are|is|left|stopped|had|just)\b|left off", match["q"], re.I):
        return "go back"  # "take me back to where I was"
    return None if re.search(r"youtube\.com/watch|netflix|hulu", page_up()) else f"scroll to {match['q']}"


def emailed_when(match):
    """"Emails from this week" is a stretch of time, and not somebody called This."""
    when = {"today": "newer_than:1d", "yesterday": "older_than:1d newer_than:2d", "this week": "newer_than:7d", "last week": "older_than:7d newer_than:14d", "this month": "newer_than:1m", "last month": "older_than:1m newer_than:2m", "this morning": "newer_than:1d", "tonight": "newer_than:1d", "last night": "newer_than:1d"}
    said = re.sub(r"^the ", "", match["w"].lower())
    few = re.fullmatch(r"(?:past|last) (?P<n>\d+|two|three|four|five|six|seven|few|couple(?: of)?) (?P<u>days?|weeks?|months?)", said)
    asked = f"newer_than:{({'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'few': 3}.get(few['n']) or (2 if 'couple' in few['n'] else int(few['n']))) * (7 if few['u'].startswith('week') else 1)}{'m' if few['u'].startswith('month') else 'd'}" if few else when.get(said)
    return asked and ("do", ("url", "https://mail.google.com/mail/u/0/#search/" + quote(asked).replace("%20", "+")))


def unread_when(match):
    """"Unread emails from this week"."""
    found = emailed_when(match)
    return found and ("do", ("url", found[1][1].replace("#search/", "#search/is%3Aunread+")))


def on_those_days(said, action):
    """"Anything from Schwab this week": the search in Gmail, with the days you said. action: what it came to without them."""
    page = str(action[1]) if action and action[0] == "url" else ""
    when = re.search(rf"\b{WHEN_MAILED}[\s.?!]*$", said, re.I) if "mail.google.com" in page and "#search/" in page and "_than" not in page else None
    found = emailed_when(when) if when else None
    if not found:
        return action
    days = re.sub(rf"(?:\+|%20)?(?:from|since|in)?(?:\+|%20)*{re.sub(' ', '+', re.escape(when['w'])).replace(chr(92) + '+', '(?:%20|[+])')}$", "", page, flags=re.I)
    return "url", days + "+" + found[1][1].partition("#search/")[2]


def with_a_file(match):
    """"Emails with attachments from last week"."""
    found = emailed_when(match)
    return found and ("do", ("url", found[1][1].replace("#search/", "#search/has%3Aattachment+")))


def all_on_it(match):
    """"Show me NVDA, AMD and INTC on the weekly": every one of them on the weekly."""
    import commands

    found, frame = commands.parse(match["x"]), commands.company_name(f"SPY on the {match['f']}")[1]
    pages = found[1] if frame and found and found[0] == "urls" else []
    return ("do", ("urls", [f"{page}&interval={frame}" for page in pages])) if pages and all(str(page).startswith(commands.CHART_PAGE + "?symbol=") and "interval=" not in page for page in pages) else None


def two_dials(match):
    """"Turn the volume down and the speed up"."""
    import commands

    each = [commands.parse(f"turn the {match[dial]} {match[way]}") for dial, way in ("ax", "by")]
    return ("do", ("steps", each)) if all(each) and match["a"] != match["b"] else None


def next_to_it(match):
    """"Pull this up next to bitcoin on the daily", with a chart up."""
    import commands

    both = commands.parse(f"put {match['x']} next to this")
    frame = commands.company_name(f"SPY on the {match['f']}")[1] if match["f"] else ""
    if not both or both[0] != "two windows" or match["f"] and not frame:
        return None
    return "do", ("two windows", [re.sub(r"&interval=\w+", "", page) + (f"&interval={frame}" if frame else "") for page in both[1]] if frame else both[1])


def at_the_top(match):
    """"Type meeting notes at the top" of the document you're in."""
    if not re.search(r"docs\.google|Notes|TextEdit|Pages|Word", f"{controls.FRONT.get('app')} {page_up()}") or re.search(r"\b(?:you|me|us|them|him|her|be|is|are|was)$", match["x"], re.I):
        return None  # "see you at the top" is what it says
    return "do", ("steps", [("key", "text end" if match["e"] else "text start"), ("type", match["x"])])


def two_about_it(match):
    """"Pull up the analyst ratings and the short interest", with a chart up: both, for that stock."""
    import stocks

    pages = [stocks.and_its(f"and the {match[each]}", controls.FRONT) for each in "ab"]
    return ("do", ("urls", [page[1] for page in pages])) if all(page and page[0] == "url" for page in pages) and pages[0] != pages[1] else None


def a_checklist(match):
    """"Make a checklist with eggs, milk, bread and chicken"."""
    import commands

    kind = "check" if match["k"].lower().startswith("check") else "to do"
    made = commands.parse(f"make a grocery list with {match['x']}")
    return ("do", ("list", ("make", kind, made[1][2]))) if made and made[0] == "list" and made[1][0] == "make" else None


NEEDED_FOR = r"(?:(?:the |all the |all of the )?(?:what|things?|stuff|everything|items?)(?: (?:that )?(?:i|we)(?:'ll)? (?:need|have|want|gotta|got)(?: to (?:get|do|bring|pack|buy|have|take))?)?(?: to (?:get|bring|pack|buy|take))? (?:for|on|from|at) )?(?:the |my |our |a |an )?"


def a_named_list(match):
    """"Make a packing list: socks, shoes and a charger", "a list of what I need for the trip: ..."."""
    import everyday

    name = re.sub(r"^(?:check ?|new |short |quick )+$", "", (match["n"] or match["n2"] or match["n3"] or "").strip(" ,:"), flags=re.I).lower()
    name = {"to-do": "to do", "check": "to do", "task": "to do", "grocery": "grocery", "groceries": "grocery", "shopping": "shopping", "things to do": "to do", "stuff to do": "to do", "to dos": "to do", "to-do": "to do", "todo": "to do"}.get(name, name)
    if not name or len(name.split()) > 4 or re.search(r"\b(?:best|top|worst|all|every|ideas?|reasons?|ways?|names?|pros|stocks?|companies)\b", name):
        return None
    things = everyday.items_in(controls.spelled_right(match["x"]), "to do" if name == "to do" else "packing")
    return ("do", ("list", ("make", name, things))) if things and not controls.CLAUDE_APP.search(controls.FRONT.get("app") or "") else None


def something_attached(match):
    """"Emails from Topstep with attachments", "emails with attachments from Sam this week"."""
    import commands

    rest = re.sub(r"\b(?:anything|everything|something|(?:the |that )?ones?)\b", "emails", f"{match['a']}{match['b'] or ''}".strip(), flags=re.I)
    found = commands.parse(rest if re.match(r"(?:can you )?(?:show|find|open|pull|get|give|search|look|see|any|are|do|is)\b", rest, re.I) else f"find {rest}")
    if not found or found[0] != "url" or "mail.google.com" not in str(found[1]) or "#search/" not in found[1]:
        return None
    return "do", ("url", found[1].replace("#search/", "#search/filename%3Apdf+" if re.search(r"\bpdfs?\b", match[0], re.I) else "#search/has%3Aattachment+"))


def best_and_there(match):
    """"Which one's the highest rated and how do I get there", with places on a map: which, and then the way to it."""
    import commands

    best = commands.parse(match["q"]) if "/maps/search" in page_up() else None
    return ("do", ("steps", [best, ("click", (f"best {best[1][1]}", 0, "", 0, "directions"))])) if best and best[0] == "spot" and best[1][0] == "best" else None


def on_and_full(match):
    """"Go to YouTube and put on a Scottie Scheffler interview and make it full screen"."""
    import commands

    return "do", ("steps", [("url", commands.search_site("youtube", match["x"])), ("click", ("", 1, "")), ("video", ("full screen", True))])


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
NEW_FROM = re.compile(r"(?:(?:(?:what|who)(?:'s| is| has)?|(?:is there |do we have |got )?anything|something|show me (?:what's|something|anything|the)) )?(?:new|newest|latest|recent) (?:from|by|with|on) (?P<n>(?-i:[A-Z]).*?)(?:'s channel| channel)?", re.I)
THE_NEWEST = [(re.compile(said, re.I), newest_video) for said in (
    rf"{LOOK_AT} (?:the )?{NEWEST} (?P<n>\S.*?)(?:'s?)? (?:(?:youtube|yt) )?(?:video|vid|upload)(?: (?:on|from) youtube)?",
    rf"(?:{LOOK_AT} (?:the )?{NEWEST} (?:(?:youtube|yt) )?(?:video|vid|upload|one)|(?:the )?{NEWEST} (?:(?:youtube|yt) )?(?:video|vid|upload)) (?:from|by) (?P<n>\S.*?)(?:'s? channel| channel)?(?: (?:on|from) youtube)?",
    rf"(?:{LOOK_AT} )?(?P<n>(?!{LOOK_AT} )(?-i:[A-Z])\S*(?: \S+){{0,3}}?)(?:'s?)? {NEWEST} (?:(?:youtube|yt) )?(?:video|vid|upload)(?: (?:on|from) youtube)?",
)]
WHEN_MAILED = r"(?P<w>today|yesterday|tonight|this (?:morning|week|month)|last (?:night|week|month)|the (?:past|last) (?:\d+|two|three|four|five|six|seven|few|couple(?: of)?) (?:days|weeks|months))"
WITH_A_FILE = re.compile(rf"(?:(?:show me|see|pull up|find|open|check|any|get|look for|search for|look at)(?: me)? )?(?:(?:all|my|the|any) )*(?:(?:e-?mails?|mail|messages?|ones?) )?with (?:an? |the )?(?:attachments?|files?|pdfs?)(?: from| in)? {WHEN_MAILED}", re.I)
UNREAD_WHEN = [(WITH_A_FILE, lambda match: with_a_file(match)), (re.compile(rf"(?:(?:show me|see|pull up|find|open|check|any|get|do i have any|are there any|look at)(?: me)? )?(?:(?:all|my|the|new|any) )*unread(?: (?:e-?mails?|mail|messages?|ones?))?(?: from| in)? {WHEN_MAILED}", re.I), unread_when)]
EMAILED_WHEN = [(re.compile(said, re.I), over_at_gmail(emailed_when)) for said in (
    rf"(?:(?:show me|see|pull up|find|open|check|any|all|get|do i have any|are there any|look at)(?: me)? )?(?:all )?(?:my |the )?(?:new )?(?:e-?mails?|mail|messages?|ones?|everything)(?: (?:that )?(?:i got|i've gotten|came in))? (?:from |in )?{WHEN_MAILED}",
    rf"(?:who|what)(?: all)? (?:e-?mailed|wrote|has e-?mailed|has written)(?: me)? {WHEN_MAILED}|what (?:e-?mails?|mail) (?:did i get|came in|have i gotten) (?P<w2>{WHEN_MAILED[5:-1]})",
)]
IN_YOUR_MAIL = [(re.compile(said, re.I), find_in_mail) for said in (    r"(?:search(?: up)?(?: for)?|look(?: up| for)|find(?: me)?|pull up) (?P<q>(?!(?:my|the|this) (?:inbox|drafts?|spam|sent|trash|e-?mail|calendar|files?|folder)\b)\S.{2,60})",
)]
BEST_ONLY = [(re.compile(said, re.I), four_stars) for said in (
    r"(?:(?:show(?: me)?|give me|only|just|filter(?: it| them)?(?: by| to)?|i (?:only )?want) )*(?:the )?(?:ones? |things |stuff )?(?:with |rated |that (?:have|are|got) )?(?:at least |over )?(?:four|4) stars?(?: (?:and|&|or) (?:up|above|higher|more|better|over))?(?: only)?",
)]
BEST_ONLY.append((re.compile(r"(?:open|show me|click(?: on)?|pick|get|see|pull up|find)(?: me)? the (?:one|ones) with (?:the )?(?:best|highest|most|top) (?:reviews?|ratings?|stars|rated)", re.I), lambda match: best_reviewed(match)))
BEST_ONLY.append((re.compile(r"(?:(?:only|just|show me|i want|find me|give me)\s+)*(?:the )?(?:ones? |anything |something |stuff )?(?:with|that (?:have|has)) (?:good|great|high|decent) (?:reviews?|ratings?)", re.I), four_stars))
OUT_OF_A_CART = [(re.compile(said, re.I), out_of_my_cart) for said in (
    r"(?:(?:can you |please |just |go ahead and )*)(?:take|remove|delete|drop|pull|get rid of|get|cut) (?P<w>.{1,60}?)(?: (?:out|off|away))? (?:of|from|in|out of) (?:my |the |this )?(?:(?P<s>[\w' ]{2,20}?) )?(?:shopping )?(?:cart|basket|bag)",
    r"(?:(?:can you |please |just |go ahead and )*)(?:(?:take|pull) (?P<w>\S+(?: \S+){0,4}?) (?:out|off)|(?:remove|delete|get rid of|drop) (?P<w2>\S+(?: \S+){0,4}?)(?: (?:out|off))?)(?: of (?:there|here|it|this))?",
    r"i (?:don't|do not) (?:want|need) (?P<w>.{1,60}?) (?:anymore|any more|after all|in there)",
)]
NUMBERS_TO_12 = "one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|noon"
OUTSIDE = r"(?:golf|round|tee time|beach|game|match|run|hike|hiking|walk|boat|boating|fishing|tennis|pickleball|pool|wedding|party|trip|drive|cookout|barbecue|bbq|picnic|parade|concert|race|practice|lake|ride)"
TO_EAT = r"(?:brunch|breakfast|lunch|dinner|supper|drinks?|a drink|coffee|dessert|a date(?: night)?|date night|wings|pizza|sushi|tacos|burgers?|barbecue|bbq|seafood|steak|ramen|ice cream|a beer|beer|a bite(?: to eat)?|food|happy hour|oysters|mexican|italian|chinese|thai|indian)"


def somewhere_for(match):
    """"What's a good place for brunch tomorrow": on the map, near you."""
    for_what = re.sub(r"^(?:a|an|some) ", "", (match.groupdict().get("q") or "").lower())
    words = "restaurants" if for_what in ("", "bite", "bite to eat", "food") else "date night restaurants" if for_what in ("date", "date night") else for_what
    return "do", ("url", "https://www.google.com/maps/search/?api=1&query=" + quote_plus(f"{words} near me"))


def born(match):
    """"How old is someone born in 1998": by the calendar."""
    from datetime import date

    year, mine = int(match.groupdict().get("y") or match["y2"]), bool(re.match(r"(?:how old (?:am|would) i|if i was)\b", match[0], re.I))
    age = date.today().year - year
    return ("do", ("answer", ("say", f"{age}, or {age - 1} if {'your' if mine else 'their'} birthday's still to come this year."))) if 0 < age < 125 else None


def on_that_service(match):
    """"What's on Netflix": its own front page says."""
    import commands

    return "do", ("url", commands.SITES[re.sub(r" ?\+| plus$", " plus", match["s"].lower()).strip()]) if re.sub(r" ?\+| plus$", " plus", match["s"].lower()).strip() in commands.SITES else ("url", google(f"what's new on {match['s']}"))


DOC = re.compile(r"(https://docs\.google\.com/(?P<k>document|spreadsheets|presentation)/(?:u/\d+/)?d/[\w-]+)")


def save_the_doc(match):
    """"Download it as a PDF": Google's own download of the document. Safari's would be a picture of the page."""
    doc = DOC.match(page_up())
    if not doc:
        return None
    kind = (match["k"] or "").lower()
    ends = "pdf" if "pdf" in kind else "csv" if "csv" in kind else {"document": "docx", "spreadsheets": "xlsx", "presentation": "pptx"}[doc["k"]] if re.search(r"word|docx?|excel|xlsx?|power ?point|pptx?|microsoft", kind) else ""
    if not ends:
        return None
    return "do", ("url", f"{doc[1]}/export/{ends}" if doc["k"] == "presentation" else f"{doc[1]}/export?format={ends}")


def on_youtube(action):
    return lambda match: ("do", action) if re.search(r"youtube\.com/(?:watch|shorts)", page_up()) else None


def on_linkedin(means):
    return lambda match: means(match) if "linkedin.com" in page_up() else None


def news_about(match):
    """"What's going on with Tesla": its news, for a company with a stock."""
    import commands

    return f"news on {match['n']}" if re.search(r"(?:^|\s)[A-Z]", match["n"]) and commands.one_market(match["n"]) else None


def best_reviewed(match):
    """"Open the one with the best reviews", on a store that can sort by them."""
    import shopping

    store, query = shopping.last_search(page_up()) or ("", "")
    extra = shopping.SORTS.get(store, {}).get("rated")
    return ("do", ("steps", [("url", shopping.search_again(store, query) + extra), ("click", ("", 1, "result"))])) if extra and query else None


def narrowed(more):
    """The same search with a word more: "any on sale"."""
    def means(match):
        import shopping

        store, query = shopping.last_search(page_up()) or ("", "")
        return ("do", ("url", shopping.search_again(store, f"{query} {more}"))) if store and query else None

    return means


def only_pdfs(match):
    from urllib.parse import parse_qs, urlsplit

    page = urlsplit(page_up())
    asked = parse_qs(page.query).get("q", [""])[0] if re.search(r"(?:^|\.)google\.\w+$", page.netloc) and page.path == "/search" else ""
    asked = re.sub(r" near me$", "", asked)  # a search near you is a map
    return ("do", ("url", google(f"{asked} filetype:pdf"))) if asked and "filetype:" not in asked else None


def my_order(match):
    """"Pull up my Allbirds order": the store's own orders page, or the mail about it."""
    import shopping

    store = match["n"].lower()
    if store in shopping.ORDERS:
        return "do", ("url", shopping.ORDERS[store])
    return ("do", ("url", "https://mail.google.com/mail/u/0/#search/" + quote_plus(f"{match['n']} order"))) if re.match(r"[A-Z]", match["n"]) else None


def a_name(words):
    """True for "Titleist GT3" and "Halls Chophouse": every word has a capital or a number, apart from the small ones in between."""
    found = words.strip(" .,?!").split()
    return bool(found) and all(re.match(r"[A-Z0-9]", word) or re.fullmatch(r"(?:of|the|and|at|on|in|for|by|&|n|de|la)", word) and 0 < place < len(found) - 1 for place, word in enumerate(found)) and not re.match(
        r"(?:a|an|under|over|with|only|any\w*|some\w*|good|best|more|most|read|show|open|see|find|look|check|scroll|go|click|sort|the|just|my|your|our|their|his|her|all|no|yes|yeah|ok|okay|thanks?|please|sorry|and|also|what|how|who|where|when|why|which|are|is|do|does|did|can|could|get|give|make|book|new|write|leave|these|those|this|that|i|we|they|it)\b(?! [A-Z]\w* \d)", " ".join(found), re.I)


def about_a_name(what):
    """"Titleist GT3 reviews", "TopGolf reservations": only for a name."""
    def look(match):
        name = (match["q"] or match["q2"]).strip()
        return ("do", ("url", google(f"{name} {what}"))) if a_name(name) else None
    return look


def a_recipe(match):
    name = (match["q"] or match["q2"]).strip()
    name = re.sub(r"^(?:a|an|some|the) (?=\S)", "", name, flags=re.I)
    if re.search(r"(?:^|\s)(?:this|that|the|my|your|our|a|an|it|them|these|those)$", name, re.I) or re.match(
            r"(?:this|that|it|my|our|your|his|her|read|save|write|open|close|send|print|what|how|is|are|do|does|can|could|next|pull|show|find|look|search|go|scroll|click|see|get|give|more|other|all|any|good|new|best|some|design|generate|create|make|develop|come|build|invent|suggest|turn|convert|double|halve|scale|share|add|put|try|use|follow|i|i'm|we|you|yes|no|ok|okay|thanks|and|also|same|another|which|where|who|why|when|here|there|please|list|help|explain|tell|name|describe|teach|check|review|rate|edit|fix|change|update|scan|photograph|for|in|on|from|with|of|about)\b", name, re.I):
        return None
    return "do", ("url", google(f"{name[:1].lower()}{name[1:]} recipe"))


def by_price(match):
    """"Search Amazon for golf gloves, sort by price, and open the first one": a search that's already in order, then the rest."""
    import commands
    import shopping

    found = commands.exactly(match["a"])[0] or commands.parse(match["a"])
    store, _ = shopping.last_search(found[1]) or ("", "") if found and found[0] == "url" else ("", "")
    said = match["s"].lower()
    how = "rated" if re.search(r"rating|review", said) else "new" if said == "newest" else "dear" if "high to low" in said else "cheap"
    extra = shopping.SORTS.get(store, {}).get(how)
    if not extra:
        return None
    then = re.sub(r"^(?:,|\s|and\b|then\b|low to high\b|high to low\b)+", "", match["r"] or "", flags=re.I).strip()
    after = commands.parse(then) if then else None
    if then and not after:
        return None
    there = ("url", found[1] + extra)
    return ("do", ("steps", [there, *(after[1] if after[0] == "steps" else [after])])) if after else ("do", there)


def how_it_has_done(match):
    import commands

    return f"show me {match['n']} for the last {match['t']}" if commands.one_market(match["n"]) else None


def its_number(match):
    """"What's the number for Halls Chophouse": its place on the map has it."""
    name = (match["q"] or match["q2"]).strip()
    return ("do", ("steps", [("url", "https://www.google.com/maps/search/?api=1&query=" + quote_plus(name)), ("spot", ("number", "", 1))])) if a_name(name) else None


def rated_under(match):
    """"Under 50 with good reviews": for less, with the best liked ones first."""
    import shopping

    store, query = shopping.last_search(page_up()) or ("", "")
    extra = shopping.SORTS.get(store, {}).get("rated")
    return ("do", ("url", shopping.search_again(store, f"{query} {match['a'].lower()}") + extra)) if extra and query else None


def nudge(when):
    """"Ding me at the open": a reminder for then."""
    import everyday

    action = everyday.later(f"remind me {when}") or controls.reminders(f"remind me {when}")
    return action if action and action[0] in ("reminder", "timer", "later") else None


def my_charts_then(match):
    """"Go to my charts, switch it to Nvidia and give me the hourly": there's no chart in front yet for "it"."""
    import commands

    action = commands.parse(f"{match['a']}{match['j']} switch to " + re.sub(r"(,|,? and|,? then) (?:give|show) me the ", r"\1 go to the ", match["b"]))
    return ("do", action) if action else None


def several_tabs(match):
    """"Open three tabs, CNBC, Bloomberg and the Journal"."""
    import commands

    names = [re.sub(r"^(?:the )?journal$", "the Wall Street Journal", name.strip(), flags=re.I) for name in re.split(r",? and |, ?", match["n"]) if name.strip()]
    pages = [commands.opens(name) for name in names]
    return ("do", ("urls", [page[1] for page in pages])) if 2 <= len(pages) <= 6 and all(page and page[0] == "url" and page[1] for page in pages) else None


def more_to_it(match):
    """"Any with a driving range", with a Google search up: the same search, with that added."""
    page = urlsplit(page_up())
    query = parse_qs(page.query).get("q", [""])[0] if re.fullmatch(r"(?:www\.)?google\.com", page.netloc) and page.path == "/search" else ""
    return ("do", ("url", google(f"{query} {match['w'].lower()} {match['x']}"))) if query and "site:" not in query else None


def their_posts(match):
    someone = re.match(r"https://www\.linkedin\.com/in/(?!me(?:/|$))[^/?#]+", page_up())
    return ("do", ("url", f"{someone.group()}/recent-activity/all/")) if someone else None


def just_asked(action):
    """True when that's the last thing she did, a moment ago."""
    import time

    import commands

    return bool(commands.DID) and commands.DID[-1][1] == action and time.time() - commands.DID[-1][0] < 90


WHERE_IT_IS = {  # what you'd call them, and the page to put in a window
    "email": "https://mail.google.com", "mail": "https://mail.google.com", "inbox": "https://mail.google.com", "gmail": "https://mail.google.com", "calendar": "https://calendar.google.com", "google calendar": "https://calendar.google.com",
    "charts": "https://www.tradingview.com/chart/", "chart": "https://www.tradingview.com/chart/"}


def both_in_windows(match):
    """"Open my email and my calendar side by side": the two pages, each in half the screen."""
    import commands

    if all(commands.one_market(name.strip(" ,")) for name in (match["a"], match["b"])):
        return ("do", ("two windows", [commands.chart_url(commands.one_market(name.strip(" ,")), None) for name in (match["a"], match["b"])]))

    def page_for(name):
        name = name.strip(" ,")
        known = WHERE_IT_IS.get(re.sub(r"^(?:my|the) ", "", name.lower()))
        found = None if known else commands.opens(name)
        return known or (found[1] if found and found[0] == "url" else "")
    pages = [page_for(match["a"]), page_for(match["b"])]
    return ("do", ("two windows", pages)) if all(pages) and pages[0] != pages[1] else None


def chart_and_its(match):
    """"Put this on the left and the news for it on the right", with a chart up."""
    import commands
    import stocks

    page = stocks.and_its(f"and the {match['n']}", controls.FRONT)
    symbol = stocks.in_front(controls.FRONT)
    chart = symbol and commands.chart_url(symbol, commands.LAST.get("frame"))
    return ("do", ("two windows", [chart, page[1]] if match["s"].lower() == "left" else [page[1], chart])) if chart and page and page[0] == "url" else None


def a_chart_and_its(match):
    """"Put the chart for Micron on the left and the news on the right", from anywhere."""
    import commands
    import stocks

    symbol = commands.one_market((match["n"] or match["n2"] or match["n3"] or "").strip(" ,"))
    chart = symbol and commands.chart_url(symbol, None)
    page = chart and stocks.and_its(f"and the {match['w'] or match['w2']}", {"page": chart})
    chart_first = (match["s"] or "right").lower() == "left" if match["w"] else (match["s2"] or "left").lower() != "left"
    return ("do", ("two windows", [chart, page[1]] if chart_first else [page[1], chart])) if page and page[0] == "url" else None


def both_on_it(match):
    """"Put the S&P next to this and make both the 5 minute", or "make both the 5 minute" with two charts up."""
    import commands
    import following

    before = commands.parse(match["x"]) if match["x"] else following.BEFORE.get("action")
    frame = commands.company_name(f"SPY on the {match['f']}")[1]
    if not before or before[0] != "two windows" or not frame or not all(str(page).startswith(commands.CHART_PAGE + "?symbol=") for page in before[1]):
        return None
    return "do", ("two windows", [re.sub(r"&interval=\w+", "", page) + f"&interval={frame}" for page in before[1]])


def with_good_reviews(match):
    """"Black ones under 50 with good reviews", on Amazon."""
    import commands
    import shopping

    if (shopping.last_search(page_up()) or ("",))[0] != "amazon":
        return None
    found = commands.parse(match["x"])
    return ("do", ("steps", [found, ("click", ("4 Stars & Up", 0, ""))])) if found and found[0] == "url" and "amazon." in found[1] else None


def two_nearest(match):
    """"Find the closest gas station and the closest coffee shop": a map of each."""
    import commands

    found = [commands.one(f"find {match[each]}") for each in "ab"]
    return ("do", ("urls", [page[1] for page in found])) if all(page and page[0] == "url" for page in found) else None


def two_frames(match):
    """"Show me the hourly and the five minute next to each other", with a chart up."""
    import commands

    action = commands.on_each_frame(f"show me {match['fs']}")
    return ("do", ("two windows", action[1])) if action and action[0] == "urls" and len(action[1]) == 2 else None


def one_frame_after_another(match):
    """"Pull this up on the daily, then the weekly, then the monthly": all of them, each in its own tab."""
    import commands

    frames = [part for part in re.split(r"(?:,|\band\b|\bthen\b|\bon\b|\s)*\bthe ", match["f"]) if part.strip(" ,")]
    return ("do", commands.on_each_frame("show me " + " and ".join(f"the {part.strip(' ,')}" for part in frames))) if len(frames) > 1 else None


def stars_then_price(match):
    """"Four stars, sorted by price, and open the first one", on Amazon. The order comes first, because choosing it again would drop the stars."""
    import commands
    import shopping

    page = page_up()
    store, query = shopping.last_search(page) or ("", "")
    if store != "amazon":
        return None
    in_order = [] if shopping.SORTS["amazon"]["cheap"] in page else [commands.parse("sort by price")]
    return ("do", ("steps", [*in_order, ("click", ("4 Stars & Up", 0, "")), *([("click", (f"itself {query}" if "cheapest" in match["o"].lower() else "", 1, ""))] if match["o"] else [])])) if all(in_order) else None


def first_in_order(match):
    """"Open the cheapest one", with a store's search up: the results in that order, and then the first of them."""
    import commands
    import shopping

    page = page_up()
    store, query = shopping.last_search(page) or ("", "")
    if not store or not query or match["s"] and store != "amazon":
        return None
    how = "cheap" if match["c"] else "rated" if match["r"] else "dear"
    in_order = [] if shopping.SORTS.get(store, {}).get(how, "?") in page else [commands.parse({"cheap": "sort by price", "rated": "sort by best reviews", "dear": "sort by price high to low"}[how])]
    steps = [*in_order, *([("click", ("4 Stars & Up", 0, ""))] if match["s"] else []), ("click", (f"itself {query}", 1, ""))]  # the cheapest golf gloves, and not a rack for them
    return ("do", ("steps", steps) if len(steps) > 1 else steps[0]) if all(steps) and steps[0][0] in ("url", "click") else None


def charts_in_windows(match):
    """"Show me gold and silver side by side on the one hour", "the one hour on gold and the one hour on silver side by side"."""
    import commands

    asked = re.sub(r"^(?:put(?! up)|go to|switch to|take me to)\b", "show me", match["q"], flags=re.I)
    found = commands.parse(f"{asked} on the {match['t']}" if match["t"] else asked)
    pages = found[1] if found and found[0] in ("urls", "two windows") else []
    return ("do", ("two windows", pages)) if len(pages) == 2 and all("tradingview.com/chart" in page and "interval=" in page for page in pages) else None


def from_the_top_at(match):
    """"Play it from the beginning at double speed"."""
    import commands

    rate = commands.parse(f"play it at {match['s']}")
    return ("do", ("steps", [("video", ("restart", None)), rate])) if rate and rate[0] == "video" and "youtube.com/watch" in page_up() else None


def at_that_speed(match):
    """"Put on Rick Shiels' newest video at one and a half speed"."""
    import commands

    video, rate = commands.parse(match["v"]), commands.parse(f"play it at {match['s']}")
    return ("do", ("steps", [video, rate])) if video and video[0] == "video" and rate and rate[0] == "video" else None


def charts_on_frames(match):
    """"Pull up the S&P on the daily, the Nasdaq on the hourly, and the VIX"."""
    import commands

    parts = [part.strip() for part in re.split(r",? and |, ", match["n"]) if part.strip()]
    framed = [re.fullmatch(r"(?:the |a )?(?P<m>.+?)(?: (?:on|at) (?:the |a )?(?P<f>[\w -]+?)(?: chart| candles?)?)?", part, re.I) for part in parts]
    charts = [commands.one(f"pull up a {part['f'] + ' ' if part['f'] else ''}chart of {part['m']}") for part in framed]
    known = all(part and commands.one_market(part["m"]) for part in framed) and all(chart and chart[0] == "url" and ("interval=" in chart[1]) == bool(part["f"]) for chart, part in zip(charts, framed))
    return ("do", ("urls", [chart[1] for chart in charts])) if 2 <= len(parts) <= 6 and known else None


def with_a_doc(action):
    return lambda match: ("do", action) if DOC.match(page_up()) else None


def at_amazon(action):
    return lambda match: ("do", action) if re.search(r"//(?:www\.)?amazon\.com", page_up()) else None


def in_that_order(match):
    """"Put these in order from cheapest to most expensive", with a store's search up."""
    import commands
    import shopping

    store = (shopping.last_search(page_up()) or ("",))[0]
    said = match[0].lower()
    how = "rated" if re.search(r"rating|review|best|rated", said) else "dear" if re.search(r"(?:from |by |with )(?:the )?(?:most expensive|highest|priciest|high) |expensive first|high to low|highest first", said) else "cheap"
    return ("do", commands.parse({"cheap": "sort by price", "rated": "sort by best reviews", "dear": "sort by price high to low"}[how])) if shopping.SORTS.get(store, {}).get(how) else None


def over_that_long(match):
    """"Show me where it was a year ago", with a chart up: as far back as that."""
    few = match["n"].lower() in ("a", "an", "one", "1")
    return "do", __import__("commands").parse(f"show me this over the last {match['u'].lower() if few else match['n'] + ' ' + match['u'].lower() + 's'}")


STOCKS_WITH_A_SHOP = {"tesla", "apple", "microsoft", "dell", "intel", "ford", "sony", "disney", "gm", "general motors", "honda", "toyota"}


def two_stocks(match):
    """"Pull up Tesla and Apple": one of them could be its website. Two of them are charts."""
    import commands

    names = [re.sub(r"^the ", "", name.strip(), flags=re.I) for name in re.split(r",(?: and)?|\band\b", match["l"]) if name.strip()]
    markets = [commands.one_market(name) for name in names]
    return ("do", ("urls", [commands.chart_url(market, None) for market in markets])) if 2 <= len(names) <= 4 and all(markets) and all(name.lower() in STOCKS_WITH_A_SHOP for name in names) else None


def on_your_calendar(match):
    """"Add golf on Saturday at 9", with a calendar up."""
    import following

    last = following.BEFORE.get("action") if time.time() - following.BEFORE.get("time", 0) < 600 else None
    if not re.search(r"ical|calendar", (controls.FRONT.get("app") or "") + page_up(), re.I) and last not in (("app", "Calendar"), ("url", "https://calendar.google.com")):
        return None
    made = __import__("commands").parse(f"add {match['x']} to my calendar")
    return ("do", made) if made and made[0] == "event" else None


def like_it(match):
    """"I like this one", with music on."""
    import following

    last = following.BEFORE.get("action") if time.time() - following.BEFORE.get("time", 0) < 1200 else None
    return "like this song" if last and last[0] in ("spotify", "playing", "media") or "spotify" in (controls.FRONT.get("app") or "") else None


def what_it_costs(match):
    """"How much is the second one?", with a store's search up: opens it, and reads the price."""
    import picking
    import shopping

    number = picking.ORDER.get((match["n"] or match["n2"]).lower())
    return ("do", ("steps", [("click", ("", number, "")), ("fact", ("price", 0, match["h"] or match[0]))])) if number and (shopping.last_search(page_up()) or ("",))[0] else None


def open_now(words):
    """"Find me a coffee shop that's open right now"."""
    import commands

    found = commands.parse(f"find me {words}" + ("" if re.search(r"\b(?:in|near|by|around|downtown|at|on)\b", words, re.I) else " near me"))
    return ("do", ("url", found[1] + "+open+now")) if found and found[0] == "url" and "/maps/search/" in found[1] and "open+now" not in found[1] else None


def the_last_two(match):
    """"Put them next to each other", after you've pulled up two charts."""
    import commands

    lately = [page for when, page in commands.OPENED if time.time() - when < 900]
    two = list(dict.fromkeys(reversed(lately)))[:2]
    return ("do", ("two windows", two[::-1])) if len(two) == 2 and all(page.startswith(commands.CHART_PAGE) for page in two) else "put those side by side"


def one_more_line(match):
    """"Add that I'll be there in ten", with the text you just made up in front of you. "Add lag putting drill", in the note you just started."""
    import following

    last = following.BEFORE if time.time() - following.BEFORE.get("time", 0) < 600 else {}
    kind, what = last.get("action") or ("", None)
    app, words = controls.FRONT.get("app") or "", match["x"].strip(" ,.")
    words = words[:1].upper() + words[1:]
    if app == "com.apple.MobileSMS" and (kind == "text" and isinstance(what, tuple) or kind == "type"):
        before = str(what[1] if kind == "text" else what)
        return "do", ("type", ("" if not before or before.startswith("<") else " " if re.search(r"[.?!]$", before) else ". ") + words)
    if "Notes" in app and not match["t"] and not re.search(r"\b(?:to|on|in) (?:my|the)\b.*\b(?:list|calendar|reminders?|note)\b|^(?:a|an|another) (?:note|reminder|timer|photo|picture|link|table|checklist)\b", words, re.I) and (kind, what) == ("note", "") or kind == "steps" and "Notes" in app and what[-1] == ("key", "enter") and what[0][0] == "type" and not match["t"] and not re.search(r"\b(?:to|on|in) (?:my|the)\b.*\blist\b", words, re.I):
        return "do", ("steps", [("type", words), ("key", "enter")])
    return None


THE_TOP_ONE = re.compile(r"(?:how (?:do|can|would|could) (?:i|we) get (?:there|to it)|(?:get me |give me )?directions(?: (?:there|to it))?|(?:take|get) me there|what(?:'s| is) (?:the|its|their) (?:phone )?number(?: for (?:it|them))?|(?:get|give|find) me (?:the|its|their) (?:phone )?number(?: (?:for|to) (?:it|them))?|(?:what time|when) (?:does|do) (?:it|they) (?:close|open)(?: (?:today|tonight|tomorrow))?)", re.I)


ON_LINKEDIN_TOO = {"people": "people", "person": "people", "profiles": "people", "connections": "people", "companies": "companies", "company": "companies", "posts": "content", "groups": "groups", "schools": "schools", "events": "events"}
THE_NAMED_ONE = re.compile(r"(?:(?:and|then|ok|okay|now|just)[\s,]+)*(?:click(?: on)?|open(?: up)?|go to|pull up|try|show me|read|check out) the (?P<x>(?!(?:first|second|third|fourth|fifth|last|next|previous|other|same|right|left|top|bottom|best|cheapest|closest|nearest|newest|latest|new|old|big|little|blue|red|green|white|black|whole|only|main|wrong)\b)[a-z][\w.]{1,20}(?: [a-z][\w.]{1,20})?) (?P<k>one|link|result|article|thread|repo|repository|project)", re.I)


def on_this_page(text):
    """What's plain once you see which page is up: "only people" on LinkedIn, "remote ones" with jobs up, "the reddit one" in a list of results, "what's this one called" after a song."""
    import commands
    import following

    page = page_up()
    last, when = following.BEFORE.get("action") or ("", None), following.BEFORE.get("time", 0)
    if re.fullmatch(r"(?:(?:and|ok|okay|wait|yo)[\s,]+)*(?:what(?:'s| is| was)|who(?:'s| is)) (?:this|that|it)(?: (?:one|song|track)(?: (?:called|by|again))*| (?:called|by)(?: again)?)", text, re.I) and time.time() - when < following.RECENT:
        what = last[1][-1] if last[0] == "steps" and last[1] else last
        return ("playing", None) if what[0] == "spotify" and "youtube.com" not in page else None
    only = re.fullmatch(r"(?:(?:and|ok|okay|now|can you)[\s,]+)*(?:(?:only|just|show me|filter (?:it )?(?:by|to|for)|switch to|go to) )?(?:me )?(?:(?:only|just) )?(?:the )?(?P<k>people|person|profiles|companies|company|posts|groups|schools|events)(?: only)?|(?P<k2>people|companies|posts|groups|schools|events) only", text, re.I) if re.match(r"https://www\.linkedin\.com/search/results/", page) else None
    asked = parse_qs(urlsplit(page).query).get("keywords" if only else "q", [""])[0] if only or "udm=8" in page else ""
    if only:
        return "url", f"https://www.linkedin.com/search/results/{ON_LINKEDIN_TOO[(only['k'] or only['k2']).lower()]}/?keywords={quote_plus(asked)}"
    jobs = "google" if "google.com/search" in page and "udm=8" in page and asked else "linkedin" if "linkedin.com/jobs/search" in page else "indeed" if "indeed.com/jobs" in page else ""
    if jobs:  # a list of them is up
        kind = re.fullmatch(r"(?:(?:and|ok|okay|now|can you|but|maybe)[\s,]+)*(?:only|just|show me(?: only| just)?|filter (?:it )?(?:by|to|for)|what about|how about|any)?(?: the)? ?(?P<k>remote|hybrid|part[- ]time|full[- ]time|entry[- ]level|paid|summer)(?: (?:ones?|jobs|only|positions|roles|work))*", text, re.I)
        posted = re.fullmatch(r"(?:(?:and|ok|okay|now|only|just)[\s,]+)*(?:show me )?(?:the )?(?:ones )?(?:that (?:were|are|got) )?(?:posted|from|new|added)(?: (?:in|within|from))?(?: the)? (?P<w>today|this week|past week|last week|last (?:24 hours|few days|3 days|three days)|this month|past month|yesterday)", text, re.I)
        sort = re.sub(r"[- ]", " ", kind["k"].lower()) if kind else ""
        days = 0 if not posted else 1 if re.search(r"today|24|yesterday", posted["w"], re.I) else 30 if "month" in posted["w"].lower() else 3 if re.search(r"few|3|three", posted["w"], re.I) else 7
        if jobs == "google":
            return ("url", page.replace(quote_plus(asked), quote_plus(f"{sort} {asked}" if sort else f"{asked} posted {posted['w'].lower()}"))) if sort and sort not in asked.lower() or posted else None
        asked = {key: value[0] for key, value in parse_qs(urlsplit(page).query).items()}
        if jobs == "linkedin":
            sort = {"remote": {"f_WT": "2"}, "hybrid": {"f_WT": "3"}, "full time": {"f_JT": "F"}, "part time": {"f_JT": "P"}, "entry level": {"f_E": "2"}}.get(sort) if sort else {"f_TPR": f"r{days * 86400}"} if days else None
            return ("url", f"https://www.linkedin.com/jobs/search/?{urlencode({**{key: asked[key] for key in asked if key in ('keywords', 'location') or key.startswith('f_')}, **sort})}") if sort else None
        more = {"q": f"{sort} {asked.get('q', '')}".strip()} if sort else {"fromage": str({30: 14}.get(days, days))} if days else None
        return ("url", f"https://www.indeed.com/jobs?{urlencode({**{key: asked[key] for key in asked if key in ('q', 'l', 'fromage')}, **more})}") if more else None
    named = THE_NAMED_ONE.fullmatch(text)
    if named and (re.match(r"https://(?:www\.)?github\.com(?:/|$)", page) or re.match(r"https://(?:www\.)?(?:google\.com/search\?(?!.*udm=)|duckduckgo\.com/|bing\.com/search)", page) and not re.fullmatch(r"google|news|images?|videos?|maps?|shopping|web", named["x"], re.I) and commands.simple_name(named["x"]) in commands.SITES):
        return "click", (named["x"], 0, "")  # a site's name, in a list of results
    return None


ONE_OF_ITS = re.compile(r"(?:(?:(?:show|get|give|find|tell|read) me|open|pull up|see|check|read|look at|what(?:'s| is| are)) )(?:the|its|their) (?:menu|address|(?:phone )?number|website|hours|photos|pictures|reviews)", re.I)


def about_the_top_one(text):
    """"How do I get there?", "what's the number?", with a list of places up: that's about the one at the top."""
    import commands

    if "/maps/search" not in page_up():
        return None
    import spots

    match = THE_TOP_ONE.fullmatch(text) or THE_TOP_ONE.fullmatch(spots.straight(text))
    if not match:
        said = spots.straight(text)
        if re.fullmatch(r"(?:show me|read me|read|see|check|look at|what are|open|pull up) (?:the|its|their) reviews", said, re.I):
            return "spot", ("stars", "", 1)
        asked = f"{said} for the first one" if ONE_OF_ITS.fullmatch(said) else re.sub(r"(?<=\bis )it\b", "the first one", said, count=1, flags=re.I) if re.match(r"how (?:far|close|long of a)\b", said, re.I) else said
        found = commands.parse(asked) if asked != said else None
        return found if found and (found[0] == "spot" and found[1][2] == 1 or found[0] == "click" and found[1][-1] == "directions") else None
    said = match[0].lower()
    return commands.parse("what's the number for the first one" if "number" in said else "directions to the first one" if re.search(r"get|direction|take me", said) else "what time does the first one close" if "close" in said else "what time does the first one open")


def narrowed_to(match):
    """"Show me ones with free shipping", "just ones under 30 with Prime"."""
    import commands
    import shopping

    if "google.com/travel/search" in page_up():
        return "do", commands.parse(match["x"])
    return ("do", commands.parse(f"only the ones {match['x']}")) if (shopping.last_search(page_up()) or ("",))[0] else None


def your_picture(match):
    """"Send my last screenshot to Sam": it's copied, and her message is up for you to paste it in."""
    who = match["w"] or match["w2"]
    return ("do", ("steps", [("copy newest", "screenshot"), ("text", (who, "<picture>"))])) if who.lower() not in ("claude", "you", "shannon", "me") else None


def with_that_on_it(match):
    """"Get me a chart of SPY and throw VWAP on there": the chart, and how to put that on it, which is yours to do."""
    import commands

    chart = commands.parse(match["c"])
    if not chart or chart[0] != "url" or not str(chart[1]).startswith(commands.CHART_PAGE):
        return None
    before = controls.FRONT["page"]
    controls.FRONT["page"] = chart[1]
    try:
        how = commands.more_about_charts(f"add {match['w']}")
    finally:
        controls.FRONT["page"] = before
    return ("do", ("steps", [chart, ("answer", ("say", how[1].split("by accident. ")[1]))])) if how and how[0] == "refuse" and "press /" in how[1] else None


def best_of_these(match):
    """"Which one has the best reviews?", with a store's search up: the same search, best first."""
    import commands
    import shopping

    store = (shopping.last_search(page_up()) or ("",))[0]
    return ("do", commands.parse("sort by best reviews")) if shopping.SORTS.get(store, {}).get("rated") else None


def with_a_chart_up(means):
    return lambda match: means(match) if "tradingview.com/chart" in page_up() else None


def then_quiet(match):
    """A sleep timer: the music stops when it's up."""
    import everyday

    length = match["t"] or match["t2"]
    action = everyday.later(f"pause the music in {length}") if controls.seconds(length) else None
    return ("do", action) if action else None


def the_part_about(match):
    """"Find the part about interest rates": in a video, that's where it's said, and on a page, where it's written."""
    if not page_up().startswith("http") or re.search(r"\band (?:then )?(?:make|bold|highlight|delete|remove|replace|change|copy|read|go|tell|click|fix|underline|play|send|text)\b", match["q"], re.I):
        return None  # "find where it says revenue and make it bold"
    return "do", ("video", ("part", match["q"])) if re.search(r"youtube\.com/watch", page_up()) else ("find", match["q"])


FIRST = [(re.compile(said, re.I), means) for said, means in (
    (r"(?:(?:can|could) you )?(?:show me|pull up|open|put up|give me|let me see)(?: the)? (?P<a>\d+ ?(?:minute|min|hour)|daily|weekly|monthly|hourly)(?: chart)? (?:on|of|for) (?P<n>\S.{0,24}?),? and then(?: the| also the)? (?P<b>\d+ ?(?:minute|min|hour)|daily|weekly|monthly|hourly)(?: chart)?", lambda match: done_as(f"show me the {match['a']} and the {match['b']} on {match['n']}")),
    (r"(?:(?:can|could) you )?(?:pull up|open|bring up|go to|show me|get me to)(?: up)? my charts?(?: (?:real quick|please|for me))*[\s,.]+(?:because |cause |so |and )?(?:i |let me |i just )(?:wanna|want to|need to|gotta|have to|can|see|check)(?: see| look at| check(?: on)?)?(?: what| how)? ?(?P<n>[\w&]+(?: [\w&]+)?)(?: (?:is|'s))?(?: (?:doing|up to|at|looking|trading))*(?: (?:today|right now|now))?", lambda match: done_as(f"pull up a chart of {re.sub(r'^(?:what|how) |(?: is|.s)$', '', match['n'], flags=re.I)}") if __import__("commands").one_market(re.sub(r"^(?:what|how) |(?: is|'s)$", "", match["n"], flags=re.I)) else None),
    (r"if (?:i|we) (?:make|made|get|got|earn|earned|average|averaged|return) (?P<p>[\d.]+) ?(?:percent|%)(?: (?:a|per|each|every) (?P<e>year|month))? on (?:a )?\$?(?P<n>[\d,]+k?)(?: dollars| bucks)? for (?P<y>\d+|\w+) years?,? (?:what|how much)(?: money)? (?:do|would|will) (?:i|we) (?:have|end up with|make|get)(?: (?:at the end|then|left))*", lambda match: done_as(f"{match['n']} dollars at {match['p']} percent a {match['e'] or 'year'} for {match['y']} years")),
    (r"how far(?: away)?", lambda match: ("do", ("click", ("", 1, "", 0, "directions"))) if "/maps/search" in page_up() else None),
    (r"(?P<a>(?:find|search for|look for|show me|look up|get me|pull up)(?: me)? .{2,40}? (?:internships?|jobs)) on (?P<s>linked ?in|indeed) (?P<c>(?:in|near) (?-i:[A-Z])[\w .]{1,24})", lambda match: done_as(f"{match['a']} {match['c']} on {match['s']}")),
    (r"(?:go to|open|pull up)(?: up)? canva(?:,? and(?: then)?| then|,)+ (?:search(?: for)?|look for|find)(?: me)?(?: a| an| some)? (?P<q>\S.{2,40})|(?:search|look on) canva for (?:a |an |some )?(?P<q2>\S.{2,40})", lambda match: ("do", ("url", "https://www.canva.com/templates/?query=" + quote_plus(match["q"] or match["q2"])))),
    (r"(?:(?:can|could|will) you |do you |please )*(?:start(?: up)?|open|launch|run|turn on|come on)(?: yourself| up)? automatically (?P<w>(?:when|whenever|every time) .{5,40})", lambda match: done_as("Shannon, start yourself " + re.sub(r"\bturn (my (?:mac|computer|laptop)|it) on\b", r"turn on \1", match["w"], flags=re.I))),
    (r"(?:go to|open|pull up)(?: up)? forex factory(?:,? and(?: then)?| then|,)+ (?:show me|filter(?: it)?(?: to| by| for)?|only show(?: me)?|just show(?: me)?|give me|see|find)(?: only| just)?(?: the)? (?:red(?: folder)?|high[- ]impact)(?: (?:stuff|news|events?|ones?|things|only))*(?: (?:for )?(?P<w>today|tomorrow|this week|next week))?", lambda match: f"any red folder news {match['w'] or 'this week'}"),
    (r"(?:(?:open|pull up|go to|go on|get on|check|look on)(?: up)? (?P<s>x|twitter|reddit)(?:,? and(?: then)?| to|,)+ )?(?:see|check|look at|show me|find out|look up) what (?:people|everyone|everybody|folks|traders|they|twitter|reddit)(?:'re|'s| are| is) (?:saying|talking|posting) about (?P<q>\S.{1,40}?)(?: on (?P<s2>x|twitter|reddit))?", lambda match: f"search {'Reddit' if 'reddit' in (match['s'] or match['s2']).lower() else 'X'} for {match['q']}" if match["s"] or match["s2"] else None),
    (r"(?:go to|open|pull up)(?: up)? yahoo(?: finance)?(?:,? and(?: then)?| then|,| to)+ (?:pull up|show me|open|find|look up|look at|search(?: for)?|get)(?: me)?(?: up)?(?: the| a)?(?: chart (?:for|of|on))? (?P<n>\S.{1,24}?)(?:'s)?(?: chart| stock)?", lambda match: done_as(f"pull up {match['n']} on Yahoo Finance") if __import__("commands").one_market(match["n"]) else None),
    (r"(?:start|write|compose|open|make|draft|send|new)(?: me)?(?: up)? ?(?:a |an )?(?:new )?(?:email|message) to (?P<w>(?-i:[A-Z])\w+(?: (?-i:[A-Z])\w+)?|my \w+)(?:,)? (?:with (?:the |a )?)?subject(?: line)?(?: of| is|:|,)? (?P<s>\S.+)|e-?mail (?P<w2>(?-i:[A-Z])\w+(?: (?-i:[A-Z])\w+)?|my \w+)(?:,)? (?:with (?:the |a )?)?subject(?: line)?(?: of| is|:|,)? (?P<s2>\S.+)", lambda match: done_as(f"email {match['w'] or match['w2']} and put " + " in the subject and put ".join(re.split(r",? (?:and|then) (?:say|write|put|tell (?:him|her|them))(?: that)? ", match["s"] or match["s2"], maxsplit=1)) + (" in the body" if re.search(r",? (?:and|then) (?:say|write|put|tell (?:him|her|them))(?: that)? ", match["s"] or match["s2"]) else " in the subject"))),
    (r"(?:open|go to|pull up)(?: up)? google (?:docs|drive|sheets|slides)(?:,? and(?: then)?| then|,)+ (?:pull up|open|find|look for|search for|get|show me)(?: me)?(?: up)? (?:my |the )(?P<q>(?!(?:new|first|second|third|last|latest|newest)\b)\S.{2,40})|(?:find|pull up|open|look for|show me|get)(?: me)?(?: up)? (?:my |the )(?P<q2>(?!(?:new|first|second|third|last|latest|newest)\b)\S.{2,40}?) (?:in|on|from) (?:my )?google (?:docs|drive|sheets|slides)", lambda match: done_as(f"search Google Drive for {match['q'] or match['q2']}")),
    (r"(?:check|open|go to|show me|pull up|see|look (?:in|at|through)|take me to)(?: up)? (?:my |the )?(?:gmail |e-?mail )?(?P<f>spam|junk|drafts)(?: (?:folder|mail|e-?mails?|box|in gmail))*", lambda match: ("do", ("url", f"https://mail.google.com/mail/u/0/#{'drafts' if 'draft' in match['f'].lower() else 'spam'}")) if not re.search(r"substack|linkedin|medium\.com|wordpress", page_up()) and (not re.search("draft", match["f"], re.I) or "mail.google" in page_up() or re.search(r"\b(?:my|gmail|e-?mail)\b", match[0], re.I)) else None),
    (r"(?:what(?:'s| is| would be) my (?:max(?:imum)? )?(?:loss|risk)|how much (?:am i risking|(?:do|would|will|can|could) i lose|is my risk|would i be down))(?: if)? (?:i'm |i am |i go |i went |going )?(?P<d>long|short) (?:(?P<n>\d+) (?:contracts? (?:of |on )?)?)?(?P<s>[a-z]{2,4}|gold|oil|crude) (?:at|from) (?P<a>[\d,.]+),? (?:with|and) (?:a |my )?stop(?: loss)? (?:at|of) (?P<b>[\d,.]+)", lambda match: f"how much do I lose if {match['n'] + ' ' if match['n'] else ''}{match['s']} goes from {match['a']} to {match['b']}"),
    (r"if (?:i'm |i am |i go |i went )(?P<d>long|short) (?:(?P<n>\d+) (?:contracts? (?:of |on )?)?)?(?P<s>[a-z]{2,4}|gold|oil|crude) (?:at|from) (?P<a>[\d,.]+),? (?:with|and) (?:a |my )?stop(?: loss)? (?:at|of) (?P<b>[\d,.]+),? (?:what(?:'s| is) my (?:max(?:imum)? )?(?:loss|risk)|how much (?:am i risking|(?:do|would|will|can|could) i lose|is my risk|is that))", lambda match: f"how much do I lose if {match['n'] + ' ' if match['n'] else ''}{match['s']} goes from {match['a']} to {match['b']}"),
    (r"(?:(?:pull up|show me|open|get me|find(?: me)?|see|let me see|look up) )?(?P<q>(?:the |a )?(?:score ?card|course (?:map|layout|guide)|yardage (?:book|guide)|green fees|dress code|seating chart|depth chart|floor plan) (?:for|at|of) (?!(?:this|that|it|these|today|tomorrow)\b)(?:the )?(?-i:[A-Z])[\w .'&]{1,40})", lambda match: ("do", ("url", google(match["q"])))),
    (r"(?:(?P<t>(?:go to|open|pull up)(?: up)? youtube(?:,? and(?: then)?|,| then)+ )(?:put on|play|pull up|watch|find(?: me)?|show me|throw on|look up|search(?: for)?)|put on|play|watch|throw on)(?: me)? something (?:about|on) (?P<q>(?!(?:this|that|it|the (?:tv|screen|left|right|other))\b)\S.{1,50}?)(?P<y> on youtube)?", lambda match: f"search YouTube for {match['q']}"),
    (r"(?:open|pull up|go to|go into|bring up)(?: up)? (?:my |the )?notes(?: app)?(?:,? and(?: then)?|,? then|,)+ (?:search(?: for)?|look for|find)(?: me)? (?:the (?:one|note) (?:about|on|for|called) )?(?P<q>(?!(?:on|in|google|youtube|amazon)\b)(?!.*\b(?:and|then)\b)\S.{1,40})", lambda match: f"search my notes for {match['q']}"),
    (r"search(?: for)? (?P<q>(?!(?:on|in|google|youtube|amazon|the (?:web|internet)|my|for|this|that|it|these|those|them|him|her|up|again|the (?:selected|highlighted|copied)|what|how|why|when|who|where)\b)(?!.* (?:on|in) (?:google|youtube|amazon|safari|the (?:web|internet)|spotify|maps|linked ?in)$)\S.{1,40})", in_an_app("apple.notes", lambda match: None if something_to_buy(match["q"]) else f"search my notes for {match['q']}")),
    (rf"(?:what(?:'s| is|s)?|how(?:'s| is|s)?) the weather(?: (?:gonna|going to|supposed to|looking|look))*(?: be)?(?: look(?:ing)?)?(?: like)? for (?:my |the |our |a |some |this )?{OUTSIDE}(?: of golf)?(?P<w> \S.*)?", lambda match: f"what's the weather{match['w'] or ''}"),
    (rf"(?P<a>(?:is it (?:gonna|going to|supposed to)|will it) (?:rain|storm|snow|be (?:windy|cold|hot|nice|wet|sunny|humid|warm)))(?: (?:during|for|on|at)) (?:my |the |our |a )?{OUTSIDE}(?: of golf)?(?P<w> (?:on |this |next |to|at )\S.*)?", lambda match: f"{match['a']}{match['w'] or ''}"),
    (r"(?:what(?:'s| is)?|what (?:places|stores|restaurants)(?: are)?|which (?:places|stores|restaurants)(?: are)?)(?: (?:gonna|going to|still|even))*(?: be)? open (?:on )?(?P<q>(?:new year'?s|christmas|thanksgiving|easter|memorial day|labor day|independence day|the (?:fourth|4th)|july (?:fourth|4th)|veterans day|presidents day|mlk)\b.*)", lambda match: ("do", ("url", google(f"what's open on {match['q']}")))),
    (r"(?:give me|get me|i want(?: to see)?|any|are there any|let's see) (?:the |some |all the )?(?P<h>highlights?|recap|replay) (?:from|of|for) (?:the )?(?P<q>(?!(?:my|this|that|our|it)\b).+)", lambda match: ("do", ("url", youtube(f"{match['q']} {match['h'].lower()}")))),
    (rf"(?:what(?:'s| is)|where(?:'s| is)|any|are there any|know(?: of)?(?: any)?|do you know(?: of)?(?: any)?|got any|i need|find me|what are some|where are some) ?(?:a |some |any )?(?:really )?(?:good|nice|great|decent|fun|solid|cheap) (?:places?|spots?|restaurants?)(?: (?:for|to (?:get|have|grab|eat|go for)))? (?P<q>{TO_EAT})(?: (?:tomorrow|tonight|today|this \w+|on \w+|around here|near me|nearby|in town|right now|later))*", somewhere_for),
    (r"what(?:'s| is) (?:good|there) (?:to eat )?(?:around here|near(?:by| me| here)|in the area)", somewhere_for),
    (r"(?:find|show me|where(?:'s| is)|look for)(?: me)? (?:the |any )?(?:part|section|bit|paragraph|place|spot|line)s? (?:about|on|with|where (?:it|he|she|they) (?:says?|talks? about|mentions?|said|discusse?s?)) (?P<q>\S.{1,50})", the_part_about),
    (r"find (?:me )?where (?:it|he|she|they|this|the article) (?:says?|talks? about|mentions?|said|talked about|discusse?s?) (?P<q>\S.{1,50})", the_part_about),
    (r"(?:(?:let me see|show me|tell me|see|check) )?what(?:'s| is) (?:going on|happening|up|new|the (?:latest|deal|story|word)) (?:with|on|at) (?P<n>\S.{1,30})", news_about),
    (r"(?:(?:give|get|show)(?: me)? |i (?:want|need) |what's )?(?:a |the )?(?:quick |daily |morning |brief )?(?:(?:market )?(?:rundown|recap|summary|update|overview) (?:of|on|for) the markets?|market (?:rundown|recap|summary|update|overview))(?: (?:today|right now|for today))?", lambda match: "how's the market doing"),
    (r"(?:let me hear|i (?:want|wanna)(?: to)? hear|put me on(?: to)?) (?P<q>some .+)", lambda match: f"play {match['q']}"),
    (r"(?:pop|break|pull|move|take|drag) (?:this|that|it|the tab|this tab)(?: tab)?(?: (?:out|over))?(?: (?:in)?to (?:a new|its own|another|a separate) window)|(?:make|give) (?:this|the) tab its own window|pop (?:this|it)(?: tab)? out", lambda match: "put this tab in its own window"),
    (r"(?:(?:go |put it |make it )?back to )?(?:the )?(?:normal|regular|original|default|actual) size", lambda match: "reset the zoom"),
    (r"how (?:do|can|would) i (?:turn|shut|switch) you (?:off|down)|how (?:do|can|would) i (?:quit|close|stop|exit) (?:you|shannon)", lambda match: ("do", ("answer", ("say", "Say \u201cquit Shannon\u201d. To bring me back, open Start Shannon in my folder.")))),
    (r"(?:what(?:'s| was)|show me|open|pull up|find|read me)(?: me)? (?:that|the|my) (?:last )?note (?:that )?(?:i|we) (?:just )?(?:made|wrote|took|added)", lambda match: "open my last note"),
    (r"how (?:far|much)(?: (?:are we|is it|is this|are they|is price))? (?:off|from|below|under|above|away from)(?: of)? (?:the |our |its |today's )?(?:highs?|lows?|open|close|top|bottom|high of (?:the )?day|low of (?:the )?day)(?: (?:are we|is it|is this|is price))?|is (?:the )?(?:volume|momentum|buying|selling|volatility) (?:picking up|slowing(?: down)?|dying(?: (?:down|off))?|drying up|increasing|decreasing|going (?:up|down)|high|low|above average|below average)(?: (?:today|now|right now))?", with_a_chart_up(lambda match: ("do", ("look", match.string)))),
    (r"(?:wait[\s,]+)?(?:what was (?:that|he saying|she saying|they saying)|i (?:missed|didn't (?:catch|hear|get)) (?:that|it)|what(?:'d| did) i miss)", on_youtube(("video", ("skip", -10)))),
    (r"how (?:long|much)(?: longer)? (?:is|do we have|have we got) left", lambda match: ("do", ("fact", ("left", 0, match.string))) if re.search(r"youtube\.com/watch", page_up()) else None),
    (r"(?:subscribe|sub) to (?:this|that|the) (?:guy|channel|person|dude|girl|lady|creator|one)|(?:subscribe|sub) to (?:him|her|them)", on_youtube(("press", ("subscribe", "button")))),
    (r"(?:something |anything |one |ones )?cheaper than (?:that|this|those|these|it)(?: one)?", lambda match: "cheaper ones"),
    (r"(?:(?:are there |is there |show me |do they have |got )?(?:any|anything|something|ones?|the ones?|what's)(?: (?:that's|that are|ones?))? )?on sale(?: (?:right now|today))?", narrowed("on sale")),
    (r"(?:(?:only|just|show me(?: only| just)?) )?(?:the )?pdfs?(?: (?:only|files))?|(?:only|just) pdf files", only_pdfs),
    (r"(?:scroll|go|skip|move)(?: down)? (?:past|below|under|by) (?:the |all the |these )?(?:ads?|sponsored(?: (?:ones|results|stuff))?|ai (?:overview|answer|summary))", lambda match: "scroll down"),
    (r"forward (?:this|it|that|this (?:e-?mail|one|message))(?: on)? to (?P<w>(?!.*\b(?:and (?:say|tell|write|add|ask)|saying|that says|with)\b)\S.{1,40})", lambda match: ("do", ("steps", [("press", ("forward", "button")), ("type", match["w"])])) if "mail.google.com" in page_up() else None),
    (r"snooze (?:this|it|that|this (?:e-?mail|one))(?: .+)?", lambda match: ("do", ("press", ("snooze", "button"))) if "mail.google.com" in page_up() else None),
    (r"(?:(?:scroll|go|jump|take me|skip|get me)(?: down| over)? to|show me|see|what's) (?:his|her|their|the) (?P<w>experience|education|skills|about(?: section)?|activity|recommendations|certifications|licenses|honors|interests|volunteering)(?: section)?", on_linkedin(lambda match: ("do", ("reveal", match["w"].split()[0].capitalize())))),
    (r"(?:(?:are there |does .{2,30} have |show me |find(?: me)? |search for |look for |see )?(?:any |some |the )?(?:open )?(?:jobs|positions|roles|openings|internships) (?:at|with|for) (?P<n>(?-i:[A-Z])[\w&. ]{1,30})|is (?P<n2>(?-i:[A-Z])[\w&. ]{1,30}?) hiring)", on_linkedin(lambda match: ("do", ("url", "https://www.linkedin.com/jobs/search/?keywords=" + quote_plus(match["n"] or match["n2"]))))),
    (r"(?:stop|pause|turn it off|cut it off)(?: (?:it|the music|playing))? (?:after|when|once) (?:this|the)(?: (?:song|one|track))?(?: (?:ends?|is over|is done|finishes|stops))?", lambda match: ("do", ("spotify", ("stop after", "", False))) if "spotify" in (controls.FRONT.get("app") or "").lower() or re.search("song|track|music", match[0], re.I) else None),
    (r"(?:(?:make|turn|put|change) (?:this|it|that|these|them)(?: (?:into|in|to))? )?(?:a |an )?(?P<k>bullet(?:ed)?(?: point(?:s|ed)?)?(?: list)?|(?<= )list|numbered list|dashed list)", in_an_app("notes", lambda match: ("do", ("menu", ("", "numbered list" if "number" in match["k"].lower() else "dashed list" if "dash" in match["k"].lower() else "bulleted list"))))),
    (r"pin (?:it|this|that)", in_an_app("notes", lambda match: "pin this note")),
    (r"delete (?:this|that|the|my)(?: (?:whole|entire))? note", in_an_app("notes", lambda match: ("do", ("refuse", "Deleting a note is yours to do. Right-click it in the list, then Delete.")))),
    (r"(?:(?:can you |please )?(?:pull up|find|show me|check(?: on)?|open|see|track|look up|check if|see if|did)(?: (?:the|my|that))+|where(?:'s| is)(?: my| the)|(?:my|the)) (?P<n>[A-Z][\w&'. ]{1,24}?)(?: orders?| package| purchase)(?: (?:has )?(?:shipped|come|came|arrived?|gone out|went out|ship)(?: yet)?)?", my_order),
    (r"how(?:'s| has| have| did| is) (?:the |my )?(?P<n>[\w&. ]{1,24}?) (?:done|doing|do|performed|perform|been doing|been|traded)(?: (?:over|in|so far))?(?: (?:this|last|the (?:last|past))) (?P<t>year|month|week)", how_it_has_done),
    (r"how(?:'s| is| are) my (?P<n>[\w&. ]{1,24}?)(?: (?:stock|shares|position))? (?:doing|looking|holding up)(?: (?:today|right now|now))?", lambda match: f"how's {match['n']} doing" if __import__("commands").one_market(match["n"]) else None),
    (r"(?P<a>under \$?\d+(?: (?:dollars|bucks))?) (?:with|and|that (?:have|has)) (?:good|great|high|the best|decent) (?:reviews?|ratings?|stars)", rated_under),
    (r"(?:(?:show me|pull up|read(?: me)?|what are|get me|any) )?(?:the )?reviews? (?:for|of|on|about) (?:the |a |an )?(?P<q>(?!(?:this|that|it|these|those|my)\b)[\w&'. -]{2,50})|(?:the )?(?P<q2>[\w&'.-]+(?: [\w&'.-]+){0,5}) reviews", about_a_name("reviews")),
    (r"(?:reserve|get|book|make)(?: me| us)? (?:a |an |some )?(?:spot|bay|lane|time|slot)s? (?:at|for) (?P<q>[\w&'. -]{2,30}?)|(?P<q2>[\w&'.-]+(?: [\w&'.-]+){0,3}) reservations?", about_a_name("reservations")),
    (r"how(?:'s| is) (?:the |my )?(?:drive|traffic|commute|trip|ride|way) home(?: (?:looking|right now|today|now))*|how long(?: is| will it take to get| to get| does it take to get)?(?: (?:the|my) (?:drive|trip|ride|commute))? home(?: (?:right now|from here|now))?", lambda match: "directions home"),
    (r"(?:(?:give|get|find|show)(?: me)? |i (?:want|need) |look up |pull up |search for )?(?:a |the |some )?(?:good |easy |best |quick )?recipes? (?:for|to make) (?P<q>\S.{1,40})|(?:(?:give|get|find|show)(?: me)? |i (?:want|need) |look up |pull up |search for )?(?:a |the |some )?(?P<q2>[\w' -]{2,40}?) recipes?", a_recipe),
    (r"what(?: else)?(?: (?:do|did) (?:i|we) (?:still )?need| (?:am i|are we) (?:still )?(?:missing|getting|picking up))(?: to (?:get|buy|pick up))? (?:from|at) the (?:store|grocery store|supermarket)|what(?:'s| is) (?:still )?left on my grocery list", lambda match: ("do", ("list", ("read", "grocery", None)))),
    (r"(?:is|why is) (?:my |the )?(?:internet|wi-?fi|connection|network)(?: (?:running|being|so|really|too))* (?:slow|fast|bad|laggy|lagging)(?: (?:today|right now|now))?|how (?:fast|slow) is (?:my |the )?(?:internet|wi-?fi|connection)", lambda match: ("do", ("answer", ("speed test", "")))),
    (r"(?:what(?:'s| is)|find(?: me)?|get me|give me|look up|do you have) (?:the )?(?:phone )?number (?:for|to|of|at) (?P<q>\S.{1,40})|(?P<q2>[A-Z][\w&'.-]*(?: [\w&'.-]+){0,4}?)(?:'s)? phone number", its_number),
    (r"(?:ding|buzz|ping|nudge|poke|holler at|hit)(?: me)?(?: up)? (?P<r>(?:at|before|after|when) .{2,40})", lambda match: ("do", nudge(match["r"])) if nudge(match["r"]) else None),
    (r"(?:go to |show me |take me to |open |pull up |see )(?:the )?(?P<n>[A-Z][\w&. ]{1,30}?)(?:'s?)? page(?: on (?:here|linked ?in))?", on_linkedin(lambda match: ("do", ("url", "https://www.linkedin.com/search/results/companies/?keywords=" + quote_plus(match["n"]))))),
    (r"(?:search for|find(?: me)?|look for|show me|who are the|see)(?: the)? (?:people|employees|recruiters|folks|everyone|everybody)(?: (?:who|that) works?)? (?:at|from|in|with) (?P<n>[A-Z][\w&. ]{1,30})", on_linkedin(lambda match: ("do", ("url", "https://www.linkedin.com/search/results/people/?keywords=" + quote_plus(match["n"]))))),
    (r"(?:put|throw|get|show me|pull up|open|stick) (?P<s>[\w&. ]{1,24}?) on the other (?:half|side)(?: of the screen)?", with_a_chart_up(lambda match: f"show me {match['s']} next to it")),
    (r"how(?:'s| is) (?:the )?volume(?: (?:looking|doing))? (?:compared to|versus|vs\.?|against|relative to) .{2,30}", with_a_chart_up(lambda match: ("do", ("look", match.string)))),
    (r"what(?:'s| is| was) (?:the |its )?(?:high|low)(?: and low)? (?:of|for|on) the year|what(?:'s| is| was) (?:the |its )?(?:yearly|year) (?:high|low)", with_a_chart_up(lambda match: "what's the 52 week high")),
    (r"(?:anything|something|any|got any|show me (?:some|any)|just|only) (?:from|by|made by) (?P<b>[A-Z][\w&' -]{1,24})", lambda match: f"{match['b']} ones" if page_up().startswith("http") and "/s?k=" in page_up() else None),
    (r"(?:(?:just|only|show me|give me|let me see|pull up|zoom (?:in )?(?:to|on)) )+(?:just |only )?the (?:last|past) (?:hour|60 minutes|sixty minutes)", with_a_chart_up(lambda match: "show me the one minute")),
    (r"(?:(?:take|bring|get|send) (?:me|us)(?: back)?|(?:go|scroll|jump|get|head|run)(?: back| all the way| up| down)*)(?: up| down)? to the (?P<w>top|bottom|end|start|beginning) of (?:this|it|that|the page|this (?:page|article|thing|post|story)|the (?:article|post|story))", lambda match: "scroll to the " + ("bottom" if match["w"].lower() in ("bottom", "end") else "top")),
    (r"(?:copy|grab|get)(?: me)? (?:the|this|its|that) (?:title|headline|page title|headline of this|title of this)(?: (?:for me|please|to (?:my|the) clipboard))*", lambda match: ("do", ("browser", "copy title")) if page_up().startswith("http") else None),
    (r"(?:open|put|pull up|pop|move|throw|show me|get)(?: up)? (?:this|it|that|this (?:page|one|tab|site|article|chart)|the (?:page|tab|chart))(?: up)? in(?:to)? (?:a (?:new|separate|different|fresh)|its own|another) window|(?:open|make|start) (?:a |another )?(?:new |separate )?window with (?:this|it|that)(?: (?:page|tab|site|article|chart))?(?: in it)?", lambda match: "put this tab in its own window" if page_up().startswith("http") else None),
    (r"(?:open|go to|pull up|bring up)(?: up)? (?:my |the )?notes(?: app)?(?:,? and|,? then|,)+ (?:start|make|create|open|add|write)(?: me)? (?:a |another )?(?:new|fresh|blank) (?:one|note)(?: (?:called|named|titled|for|about|on|that says|saying|to)|, call it| and call it)+ (?P<n>\S.{1,60})", lambda match: ("do", ("steps", [("app", "Notes"), ("note", match["n"][:1].upper() + match["n"][1:])])) if not re.search(r",| and (?:add|put|write|then)\b", match["n"]) else None),
    (r"(?:(?:can you |please )?(?:open|pull up|bring up|get|give me|start)(?: up)?(?: me)?) (?:(?:two|three|four|five|six|2|3|4|5|6|some|a few|these|new)(?: new| separate)* )?tabs?(?: (?:with|for|of)|,|:)+ (?!one\b)(?P<n>\S.{4,90})", several_tabs),
    (r"(?:open|pull up|bring up|go to|get)(?: up)? (?P<n>[\w&. ]+(?:, [\w&. ]+)*,? and the journal)", lambda match: ("do", ("steps", [("url", page) for page in several_tabs(match)[1][1]])) if several_tabs(match) else None),
    (r"(?P<a>(?:search|go to|look on|check|open)(?: up)? .{2,30}? (?:for|and (?:search|look) for) .{2,50}?)(?:,? and then|,? and|,? then|,)+ (?:sort|put|order|rank|arrange|list)(?: (?:it|them|those|these|that|the results))? (?:by|from|in order of) (?P<s>price|cheapest|lowest price|price low to high|low to high|cheapest to (?:most expensive|highest)|lowest to highest|rating|reviews?|best reviews?|price high to low|high to low|newest)(?P<r>(?:,|\b).*)?", by_price),
    (r"(?P<a>(?:go|take me|switch|jump)(?: back| over)* to my charts?|(?:open|pull up|bring up)(?: up)? my charts?)(?P<j>(?:,|,? and|,? then)+) (?:switch|change|flip|set|move|turn) (?:it|that|them) (?:to|over to) (?P<b>.{2,70})", my_charts_then),
    (rf"(?:(?:what(?:'s| is)|how(?:'s| is)) (?:the )?weather(?: (?:looking|look|going to be|gonna be|like|supposed to be))* for|is it (?:good|nice|going to be good|gonna be good)) (?:(?:a|an|my|our|the) )?(?:(?:\d{{1,2}}(?::\d\d)?|{NUMBERS_TO_12})(?: ?(?:o'?clock|a\.?m\.?|p\.?m\.?|thirty|fifteen))* )?(?:tee time|golf(?: weather)?|round)(?: (?:today|tomorrow|tonight|this weekend|(?:this |next |on )?\w+day|morning|afternoon|at \d{{1,2}}(?::\d\d)?(?: ?[ap]\.?m\.?)?))*", lambda match: ("do", ("app", "Weather"))),
    (r"(?:(?:what(?:'s| is)|show me|pull up|check|give me|see) )?(?:the |an? )?hourly (?:weather|forecast)(?: (?:for )?(?:today|tomorrow|tonight|right now|outside))*", lambda match: ("do", ("app", "Weather"))),
    (r"what(?:'s| is| was)? (?:the )?(?:last|latest|newest|most recent)(?: (?:thing|file|download|one))?(?: (?:i|that i|i've|that's))? ?(?:just |ever |recently )?(?:downloaded|in my downloads|in (?:my |the )?downloads folder|i downloaded)|what did i(?: just| last)? download(?: last)?|what(?:'s| is) (?:the )?(?:newest|latest|last) (?:thing|file) in my downloads(?: folder)?", lambda match: ("do", ("answer", ("last download", "")))),
    (r"(?:(?:only|just|show me|find(?: me)?|give me|what about|how about|are there|got|do any|is there|see) )*(?:the ones|some ones|ones|any(?: ones| of them| of these)?|(?<=is there )one|(?<=find me )one|(?<=find )one)(?: (?:that|which))?(?: (?:have|has|are|is|do|does|come))? (?P<w>with|near|by|under|open(?= (?:now|right|today|tonight|late|on|until|till|past|after|tomorrow|this|early|24)\b)|that have|have) (?P<x>(?!(?:the )?(?:best|highest|lowest|most|top|good|great)\b)(?:an? |the |free |live )?[\w' -]{3,40})", more_to_it),
    (r"(?:open|pull up|show me|bring up|let me see|see)(?: up)? (?:it|that|that one|that file|the file)(?: (?:up|for me|please|now))*", lambda match: ("do", ("newest", "download")) if just_asked(("answer", ("last download", ""))) else None),
    (r"look (?:up|for) (?P<q>(?:some |any |the )?(?:posts?|people|jobs?|companies|articles|creators|groups|events)\b.{0,60})", on_linkedin(lambda match: f"search for {match['q']}")),
    (r"(?:look|search|shop|go|hunt) for (?P<q>[\w' -]{2,40}) instead", lambda match: f"search for {match['q']}" if page_up().startswith("http") else None),
    (r"(?:(?:show me|just|only|give me|find|pull up|see|let me see) )*(?:just |only )?(?:the )?(?:ones?|emails?|messages?) (?:with|that have|that has|that had) (?:an? )?(?:attachments?|files?|pdfs?)(?: (?:on|in|attached to) (?:them|it))?", lambda match: ("do", ("url", "https://mail.google.com/mail/u/0/#search/has%3Aattachment")) if "mail.google.com" in page_up() else None),
    (r"(?P<p>play |put on |throw on |give me |how about |let's (?:hear|do|try) )?something (?:(?:a (?:little|bit|little bit|lot)|way|much|even) )*more (?P<m>chill|mellow|upbeat|relax(?:ing|ed)|energetic|hype|calm|happy|sad|quiet|soft|acoustic|modern|old[- ]school|lively|soothing|peaceful|fun|country|upbeat|rock|jazzy|classic|low[- ]key|laid[- ]back)(?: (?:than (?:this|that)|please|instead|now))*", lambda match: f"play something {match['m']}" if match["p"] or "spotify" in controls.FRONT.get("app", "") else None),
    (r"(?:go to|show me|see|open|pull up|look at|check out|view|let me see|let's see|read)(?: up)? (?:all (?:of )?)?(?:his|her|their|this (?:guy|person|girl|woman|man|dude)'s) (?:(?:recent|latest|last|other|past|old|newest) )*(?:posts?|activity|linked ?in posts?)|what(?:'s| has| have|'ve)? (?:he|she|they)(?:'s|'ve)?(?: been)? post(?:ing|ed)(?: (?:lately|recently|about|on here))*", their_posts),
    (r"(?:(?:can you |please )?(?:open|put|pull up|bring up|show me|get|set up)(?: up)?) (?P<a>[\w' ]{2,24}?)(?:,? and| next to| beside| with) (?P<b>[\w' ]{2,24}?) (?:side by side|next to each other|in two windows|on one screen|on the same screen)", both_in_windows),
    (r"(?:put|open|show me|pull up|have|throw) (?:the |a )?(?:chart (?:for|of|on) (?P<n>[\w&.' -]{1,30}?)|(?P<n2>[\w&.' -]{1,30}?)(?:'s)? chart) on the (?P<s>left|right)(?:,? and|,? with|,)+ (?:put |have )?(?:the |its |their )?(?P<w>news|earnings|options(?: chain)?|financials|stats)(?: (?:for|on|about|of) (?:it|them|that|this))? on the (?:left|right|other side|other half)"
     r"|(?:put|open|show me|pull up|have|throw) (?:the )?(?P<w2>news|earnings|options(?: chain)?|financials|stats) (?:for|on|about|of) (?P<n3>[\w&.' -]{1,30}?) on the (?P<s2>left|right)(?:,? and|,? with|,)+ (?:put |have )?(?:the |its |their )?chart(?: (?:for|of) (?:it|them|that))? on the (?:left|right|other side|other half)", a_chart_and_its),
    (r"(?P<v>(?:show me|see|pull up|find|open|check|any|all|get|look for|search for|do i have(?: any)?|are there any)(?: me)? )?(?:(?:all|my|the|any|new) )*(?:e-?mails?|messages?|mail|anything|everything|something) from (?P<x>(?!the (?:past|last)\b)(?!(?:today|yesterday|tonight|this|last)\b)\S.{1,30}?) (?P<w>(?:from |since )?(?:today|yesterday|this (?:week|month)|last (?:week|month)|the (?:past|last) \S+ (?:days|weeks|months)))", lambda match: ("do", on_those_days(match["w"], ("url", "https://mail.google.com/mail/u/0/#search/from%3A" + quote(match["x"] if " " not in match["x"] else f"({match['x']})").replace("%20", "+")))) if "mail.google.com" in page_up() else None),
    (r"(?:(?:can you|please) )*(?:go (?:to|in|into)|open|search|look (?:in|through)|check)(?: (?:my|the))? sent(?: (?:mail|folder|items|e-?mails|messages|box))?(?:,? and then|,? and|,? then|,)? ?(?:search |look |find )?(?:for )?(?P<q>\S.{1,50})", lambda match: ("do", ("url", "https://mail.google.com/mail/u/0/#search/in%3Asent+" + quote(match["q"]).replace("%20", "+"))) if "mail.google.com" in page_up() and not re.match(r"(?:mail|folder|items|and|then)\b", match["q"], re.I) else None),
    (r"(?:what's|what is|show me|pull up)?\s*the news behind (?P<x>it|this|that)(?: (?:move|drop|pop))?", lambda match: ("do", __import__("commands").parse(f"the news on {match['x']}"))),
    (r"(?:pull up|show me|open|go to|look up|check|find|see)(?: me)?(?: up)? the (?P<x>(?!.*\b(?:and|then)\b)(?-i:[A-Z])\S* .{2,40}? (?:leaderboard|standings|schedule|bracket|roster|scores?|rankings|results|line ?up|field|tee times))", lambda match: ("do", ("url", google(match["x"])))),
    (r"(?:pull up|show me|open(?: up)?|let me see|see|bring up|go to|take me to|check(?: on| out)?|look at)(?: the)?(?: (?:stock|overall|whole))? markets?(?: (?:today|now|right now))?", lambda match: "how's the market doing"),
    (r"(?P<c>(?=.*\b(?:charts?|show|pull|bring|open|get|give|go to)\b)\S.{5,60}?)(?:,? and then|,? and|,? then|,) (?:throw|put|add|slap|get|turn on|show)(?: me)?(?: on)? (?:the |a |an )?(?P<w>\S.{2,40}?)(?: on)?(?: (?:there|it|that|the chart|this|that chart|too|as well))*", with_that_on_it),
    (r"(?:can you )?(?:put|arrange|order|rank|list|organi[sz]e|sort) (?:these|them|those|it|this|everything|the results)(?: all)?(?: in (?:the )?order)?(?: (?:of|by|from|based on|in|with)(?: the)?)? (?:the )?(?:price|cost|cheap(?:est)?|low(?:est)?|high(?:est)?|most expensive|expensive|priciest|ratings?|reviews?|best(?: rated)?)\b(?:,? (?:to|first|rated|the|(?:most )?expensive|priciest|low(?:est)?|high(?:est)?|cheap(?:est)?|stars?|please|for me|going (?:up|down)))*", in_that_order),
    (r"(?:show me|give me|only|just|find(?: me)?|let me see|see|i (?:only |just )?want)(?: only| just)?(?: the)? ones (?P<x>(?:with|that|from|in|for)\b.{2,40})|(?:show me|find(?: me)?|get me) one (?P<x2>with (?:free shipping|prime|free returns|same day delivery))", lambda match: narrowed_to(match if match["x"] else {"x": match["x2"]})),
    (r"(?:text|send|message|share)(?: (?P<w>my \w+|(?!(?:claude|shannon|me|you|the|a|this|that|it|my)\b)[a-z][\w']+|mom|dad))? (?:my|the) (?:last|latest|newest|most recent) (?:screen ?shot|screen ?grab)(?: (?:to|with|over to) (?P<w2>my \w+|[a-z][\w']+))?", lambda match: your_picture(match) if match["w"] or match["w2"] else None),
    (r"(?:open(?: up)?|go to|pull up|bring up|get on|use) (?:google |apple )?maps(?:,? and then|,? and|,? then|,| to) (?P<x>(?:get|give|find|show|pull up|look up|map|plot)(?: me)?(?: out)?(?: the| a)? (?:directions?|route|way|drive) (?:to|from) .+)", lambda match: match["x"]),
    (r"(?:go (?:to|in|into|on)|open(?: up)?|pull up|check) (?:my |the )?(?:google drive|drive)(?:,? and then|,? and|,? then|,| to) (?:search(?: for)?|find|look for|look up|pull up|open|get)(?: me)? (?:my |the |that )?(?P<x>\S.{1,50})", lambda match: f"search Google Drive for {match['x']}"),
    (r"(?:find|search(?: for)?|look for|pull up|open|get)(?: me)? (?:my |the |that )?(?P<x>\S.{1,50}?) (?:in|on|from) (?:my |the )?(?:google )?drive", lambda match: f"search Google Drive for {match['x']}"),
    (r"(?:search|look (?:in|through)|check) (?:my |the )?(?:google )?drive for (?:my |the |that )?(?P<x>\S.{1,50})", lambda match: f"search Google Drive for {match['x']}"),
    (r"(?:write|jot|put) (?:that )?down (?!this\b|that\b|what\b|it\b|everything\b|all\b|the (?:page|article|answer)\b)(?P<x>\S.{2,200})", lambda match: f"make a note that says {match['x']}" if not re.search(r"docs\.google|com\.apple\.(?:Notes|TextEdit|iWork)|Word", page_up() + (controls.FRONT.get("app") or "")) else None),
    (r"(?:go|switch|jump|flip|hop)(?: back)?(?: over)? to (?:number )?(?P<n>\d{1,2})", lambda match: f"go to tab {match['n']}" if "tradingview.com/chart" not in page_up() else None),
    (r"(?:(?:how (?:much|are|is)(?: (?:is|are|does))?|what(?:'s| is| are)(?: the)?(?: prices? of)?|check(?: the| on)?|show me(?: the)?|find(?: me)?(?: the| some)?|where(?:'s| is| can i (?:get|find))(?: the| some)?|who(?:'s got| has| sells)(?: the)?|i (?:need|want)(?: to (?:get|find))?(?: the| some)?|get(?: me)?(?: some)?|pull up|look up)(?: prices? (?:of|for))? )?(?P<x>(?:cheap|cheaper|cheapest) gas|gas prices|(?<= )(?:gas|gasoline))(?: (?:cost|prices?|at|going for|like|looking))*(?: (?:around here|near me|here|right now|today|nearby|these days|in town))*(?P<s> at (?:the |a )?(?-i:[A-Z])[\w']{2,14}(?: (?-i:[A-Z])[\w']+)?)?(?P<w> (?:in|near|around) (?-i:[A-Z])[\w .']{2,30})?", at_the_pump),
    (r"(?:look up|find(?: me)?|search(?: up| for)?|get me|show me|pull up|google|check(?: for)?) (?P<q>(?!(?:concert|movie|event|show|sports?|plane|train|bus|airline|flight|cheap|any|some)\b)\S.{2,40}? tickets (?:in|at) (?-i:[A-Z])[\w .']{2,30})", lambda match: ("do", ("url", google(match["q"])))),
    (r"i (?:need|want) (?:some |the )?(?P<x>(?:directions|the way|a route) to .+)", lambda match: f"get me {match['x']}"),
    (r"(?:go to|open(?: up)?|pull up|check|look up|get on) (?P<x>\w[\w&' .-]{1,24}?)(?:,? and then|,? and|,? then|,) (?:get|look at|check(?: out)?|show me|pull up|find|see|read|go to)(?: me)? (?:the|their) menu|(?:pull up|show me|open|let me see|get me|find(?: me)?|look up) (?:the )?(?P<x2>(?-i:[A-Z])[\w&'. -]{1,24}?)(?:'s)? menu", lambda match: ("do", __import__("commands").parse(f"{match['x'] or match['x2']} menu"))),
    (r"(?:open|show me|pull up|go to|look at|check|find) (?:my |the )?notes from (?:yesterday|today|this morning|last (?:night|week|month)|earlier|this week|(?:mon|tues|wednes|thurs|fri|satur|sun)day)", lambda match: ("do", ("app", "Notes"))),
    (r"(?:go |take me |switch |get me )?back to (?:what|the one|the chart|whatever) i (?:had|was on|was looking at)(?: up)?(?: (?:before|earlier|a second ago|a minute ago|just now))*", with_a_chart_up(lambda match: "go back")),
    (r"(?P<a>.{2,40}?\bon|the 1|give me|show me|do|go to) the (?P<l>\d{1,3}(?:,? and \d{1,3}|,? \d{1,3}){1,3})(?: minutes?)?(?P<b>(?: all)?(?: at once| at the same time| together| side by side))?", with_a_chart_up(lambda match: ("do", __import__("commands").parse(f"{match['a']} " + ", ".join(f"the {n}" for n in re.findall(r"\d+", match["l"])[:-1]) + f" and the {re.findall(r'[0-9]+', match['l'])[-1]} all at once")))),
    (r"(?:(?:can you )?(?:google|apple) maps|maps?)(?: me)? to (?:the |my )?(?P<x>\S.{1,50})", lambda match: f"directions to {match['x']}"),
    (r"(?:look|hunt|browse)(?: around)? for (?P<x>\S.{1,60})", lambda match: f"search YouTube for {match['x']}" if re.match(r"https?://(?:www\.)?youtube\.com", page_up()) else None),
    (r"(?:get rid of|lose|ditch|clear out|shut(?: down)?|x out(?: of)?) (?:all of |all )?(?:everything|every ?thing) else(?: (?:that's )?open)?", lambda match: "close everything else"),
    (r"(?:find|show|pull up|get|look for|give|play)(?: me)?(?: up)?(?: (?:a|an|some|the|any|good|best|short|quick|easy|simple|great|decent))* (?:youtube )?(?:videos?|clips?|tutorials?)(?: that(?:'s)?| which| where (?:he|she|they|someone|somebody))? (?:explain(?:s|ing)?|show(?:s|ing)?|teach(?:es|ing)?|break(?:s|ing) down|go(?:es|ing) over|cover(?:s|ing)?|talk(?:s|ing)? about|walk(?:s|ing)? (?:me )?through|demonstrat(?:es|ing)) (?P<x>\S.{2,60})", lambda match: f"find me a video on {match['x']}"),
    (r"(?P<a>how(?:'s| many (?:views|likes|impressions|comments|people|reactions|reposts)| much| well| is| did| are) (?:.{0,24} )?)my (?P<k>last |latest |newest |new |recent |most recent )?posts?(?P<b>(?: (?:get|got|doing|do|have|has|reach|reached|did|going|so far|now|today|on there))*)", lambda match: ("do", __import__("commands").parse(f"{match['a']}my {match['k'] or ''}LinkedIn post{match['b'] or ''}")) if not re.search(r"x\.com|substack|reddit|instagram|facebook|tiktok|threads", page_up()) else None),
    (r"(?:show me|let me see|pull up|find(?: me)?|i want to see|watch|look at) (?P<x>(?-i:[A-Z])[\w.-]*(?: (?-i:[A-Z])[\w.-]*){0,2}'s? (?:golf |driver |iron |full )?(?:swing|putting stroke|stroke|short game|grip|tempo|bunker shot|wedge shot)s?(?: in (?:slow ?-?mo(?:tion)?|super slow ?-?mo(?:tion)?))?)", lambda match: ("do", ("url", __import__("commands").search_site("youtube", match["x"])))),
    (r"(?:put on|watch|play|throw on|let me watch|i want to watch)(?: the)?(?: live)? news(?: channel)?(?: live)?|(?:put|turn) the news on", lambda match: "turn on the news"),
    (r"(?P<a>.{0,40}\b)this thing\b(?P<b>.{0,40})", with_a_chart_up(lambda match: ("do", __import__("commands").parse(f"{match['a']}this{match['b']}")))),
    (r"(?:(?:look at|show me|pull up|do|try|switch to|go to|check|now|let me see|see|give me) )?(?P<x>\S.{0,24}?) (?:on|with|in) the same (?:one|frame|thing|interval|candles?)", with_a_chart_up(lambda match: ("do", __import__("commands").parse(f"same time frame on {match['x']}")))),
    (r"(?:show me |let me see |see |go back to )?(?:where|what) (?:it|this|that|the (?:price|stock|chart)) (?:was|looked like)(?: at| trading)? (?:about |around )?(?P<n>a|an|one|two|three|four|five|six|ten|\d+) (?P<u>year|month|week)s? ago|(?:where|what) was (?:it|this|that)(?: at| trading)? (?:about |around )?(?P<n2>a|an|one|two|three|four|five|six|ten|\d+) (?P<u2>year|month|week)s? ago", with_a_chart_up(lambda match: over_that_long(match if match["n"] else {"n": match["n2"], "u": match["u2"]}))),
    (r"open(?: up)? (?:all|every one|each)(?: one)?(?: of)?(?: the| these| those| them)?(?: (?:results|links|ones|videos|articles|pages))?(?:(?: up)?(?: (?:in|into))? (?:new|separate|their own|different) tabs?)?", lambda match: "open the first six" if re.search(r"google\.com/search|youtube\.com/results", page_up()) else None),
    (r"(?:(?:can you )?(?:put|show me|get|see|let me see|open|pull up|line|bring up) )?(?:them|those|these|both|both of (?:them|those|these)|(?:those|these|the) two(?: of them)?|all of them|the charts|both charts)?(?: up)? ?(?:side by side|next to (?:each other|one another)|beside (?:each other|one another))", the_last_two),
    (r"(?:(?:and|also|then|oh|okay|ok)[\s,]+)*(?:add|put|jot|include|also say|say|tell (?:him|her|them))(?: down| in)? (?P<t>that )?(?P<x>\S.{1,200})", one_more_line),
    (r"(?:pull up|show me|bring up|put up|let me see|open|give me) (?P<l>\w[\w ]{1,20}(?:,(?: and)? | and )\w[\w ,]{1,50})", two_stocks),
    (r"(?:add|put|create|schedule|make|set up)(?: in| down)?(?: an?(?: new)? (?:event|thing|meeting)(?: for| called)?)? (?P<x>\S.{2,80})", on_your_calendar),
    (r"(?:i (?:really |kinda )?like|save|keep|heart) (?:this|that)(?: (?:one|song|track))", like_it),
    (r"how much (?:is|are|does|for|would) (?:the )?(?P<n>first|second|third|fourth|fifth|1st|2nd|3rd|4th|5th|top) (?:one|thing|item|result|pair)(?: (?:cost|go for|be|run))?|(?:open|click(?: on)?|go to|look at|check(?: out)?|pull up) (?:the )?(?P<n2>first|second|third|fourth|fifth|1st|2nd|3rd|4th|5th|top) (?:one|thing|item|result|pair)(?:,? and then|,? and|,? then|,) (?:tell me|see|check|find out|show me|let me know|read me)?(?: me)? ?(?P<h>how much (?:it is|is it|it costs|it's going for)|(?:the|its) price|what (?:it costs|the price is))", what_it_costs),
    (r"(?:find|show|get|pull up|look up|look for)(?: me)?(?: up)? (?P<x>(?:a |an |some |any |the )?\S.{2,40}?)(?: near me| nearby| around here)? (?:that(?:'s| is| are|'re) |which (?:is|are) |who's )?(?:still )?open(?:(?: right)? now| at this hour)?(?: (?:near me|nearby|around here))?", lambda match: open_now(match["x"])),
    (r"which (?:one|of these|of them)(?:'s| is| has| have| got)*(?: the)? (?:best|highest|top|better)(?: (?:rated|rating|ratings|reviews?|reviewed|one))*|which (?:one|of these|of them)(?:'s| is) (?:rated|reviewed) (?:the )?(?:best|highest)|what(?:'s| is) the (?:best|highest|top)[\s-](?:rated|reviewed)(?: one)?", best_of_these),
    (r"(?:open|make|create|start|pull up|get|give me)(?: up)?(?: me)? (?:a |an )?(?:new |blank )*(?P<k>google (?:docs?|documents?|sheets?|spreadsheets?|slides?|slide ?show|presentation|forms?))(?:,? and then|,? and|,? then|,) (?:title|call|name|label) (?:it|that|this) (?P<x>\S.{1,80})", lambda match: f"make a {re.sub('s$', '', match['k'])} called {match['x']}"),
    (r"(?:.{2,20} )?something (?:else|different|new)[,.:;]+ (?:like |maybe |how about )?(?P<x>\S.{2,100})", lambda match: match["x"] if re.match(rf"{__import__('commands').A_START}\b", match["x"], re.I) else f"search for {match['x']}"),
    (r"(?:can you )?show me how (?:to|you) (?P<x>(?!(?:use you|talk to you|this|it)\b)(?!.*\b(?:this|these|it|that|those|them)$)(?!.*\b(?:write|code|python|excel|formula|function|script|sql|website|app|letter|essay|calculate|solve|you|your|claude|shannon)\b)\S.{3,50})", lambda match: ("do", ("url", __import__("commands").search_site("youtube", f"how to {match['x']}")))),
    (rf"(?:make|start|create|give me|write)(?: me)? (?:a |an |my )?(?:new )?(?:(?P<n>(?!(?:a|an|my|me|the|new|check|(?:\w+ )?(?:grocery|shopping))\b)\w[\w-]*(?: (?!(?:grocery|shopping|check)\b)\w+)?)[ -]list(?: (?:with|that has|that says)|[:,])|list (?:for|of) {NEEDED_FOR}(?P<n2>[\w' -]{{2,30}}?)(?::| with)|list (?:called|named) (?P<n3>[\w' -]{{2,30}}?)(?: with|:)) (?P<x>\S.+)", a_named_list),
    (r"(?:find|show|get|give|pull up|search(?: for)?|look for)(?: me)?(?: up)? (?P<x>(?:anything|everything|something|whatever|all the stuff|stuff)(?: i (?:got|have))? from \S.{1,40})", lambda match: f"find emails from {match['x'].partition(' from ')[2]}" if "mail.google.com" in page_up() else None),
    (r"(?:(?:the|my|any|all|some|those) )?(?:e-?mails?|messages?|mail) (?P<x>(?:from|about|with) (?!(?:an? |any )?(?:attachments?|pdfs?|files?)\b)(?!.*\bwith (?:an? |any )?(?:attachments?|pdfs?|files?)\b)\S.{1,40})", lambda match: f"find emails {match['x']}" if "mail.google.com" in page_up() else None),
    (r"(?P<a>(?:.{0,30} )?(?:e-?mails?|messages?|mail|anything|everything|something|(?:the |that )one)\b.{0,60}?) (?:with|that (?:have|has|had|came with)) (?:an? |any |the )?(?:attachments?|pdfs?|files? attached|something attached)(?P<b> .{2,60})?", something_attached),
    (r"(?:make|start|create|give me)(?: me)? (?:a |an )?(?:new )?(?P<k>check ?list|list)(?: (?:with|that has|that says)|:| of(?=.*,)) (?P<x>(?!(?:the|all|every|any|some|things|ideas|reasons|ways|places|names)\b)\S.+)", a_checklist),
    (r"(?:pull up|show me|open|give me|get me|let me see)(?: up)? (?:the |its )?(?P<a>\w[\w ]{2,18}?)(?: (?:for|on|of) (?:this|it|that))? and (?:the |its )?(?P<b>\w[\w ]{2,18}?)(?: (?:for|on|of) (?:this|it|that))?", with_a_chart_up(two_about_it)),
    (r"(?P<x>(?:show me|pull up|open|give me|let me see|bring up|get me)\b .{3,70}(?:,| and ).{2,30}?),? (?:all )?(?:on|at|in) the (?P<f>[\w -]{3,12}?)(?: charts?| time ?frames?)?", all_on_it),
    (r"(?:move|put|snap|send|slide|shift) (?:this|the|my)(?: (?:window|one|page))? (?:over )?(?:to|on) the (?P<a>left|right)(?: side)?(?:,? and then|,? and|,? then|,) (?:open|put|pull up|have|bring up|show me) (?P<x>\S.{1,30}?) (?:to|on) the (?P<b>left|right|other side)(?: side)?", lambda match: f"put this on the {match['a']} and {match['x']} on the {'right' if match['a'].lower() == 'left' else 'left'}"),
    (r"(?:search|look)(?: for| up)? (?:this|that|it)(?: up)? again(?:,? but)?(?: this time)? on (?P<s>\w[\w ]{1,20})", lambda match: ("do", __import__("commands").parse(f"same search on {match['s']}"))),
    (r"(?:add|put|make|start|write)(?: in)? a new line(?: at the (?:end|bottom))?(?:,? and| that|,)? (?:that says|says|saying|say|type|write|with) (?P<x>\S.+)", lambda match: ("do", ("steps", [("key", "text end"), ("key", "enter"), ("type", match["x"][:1].upper() + match["x"][1:])])) if re.search(r"Notes|TextEdit|docs\.google", f"{controls.FRONT.get('app')} {page_up()}") else None),
    (r"(?P<x>(?:(?:check|see|tell me|find out) (?:if|whether) )?(?:is |the )?(?:the )?(?:stock )?market(?:'s| is)? (?:open|closed)(?: (?:on |this |next )?\w+)?),? and (?:when|what time|until when)(?: does)? (?:it|they) (?:opens?|closes?)", lambda match: ("do", __import__("commands").parse(match["x"]))),
    (r"(?P<x>(?:find|get|look for|pull up)(?: me)? the .{2,30}? (?:i|we)(?: just)? (?:downloaded|saved|got)\b.{0,20}?),? and(?: then)? open (?:it|that)(?: up)?", lambda match: ("do", __import__("commands").parse(match["x"]))),
    (r"(?:turn|put|bring|take) the (?P<a>volume|speed|sound|brightness) (?P<x>up|down)(?:,? and|,) (?:turn |put |bring |take )?(?:the )?(?P<b>volume|speed|sound|brightness) (?P<y>up|down)", two_dials),
    (r"(?:go to youtube(?:,? and then|,? and|,? then|,)? )?(?:find|go to|open|pull up|look up)(?: me)? (?P<n>[\w.&' -]{2,30}?)(?:'s|'|\u2019s)? (?:youtube )?channel(?: on youtube)?(?:,? and then|,? and|,? then|,) (?:play|watch|open|put on|start) (?:the |his |her |their )?(?:newest|latest|most recent|last)(?: (?:video|one|upload))?", lambda match: ("do", __import__("commands").parse(f"play {match['n']}'s newest video"))),
    (r"(?:pull|put|bring|have|show me|open) (?:this|it)(?: chart)?(?: up)? (?:next to|beside|alongside|with|against) (?P<x>(?!it\b|this\b)\S.{1,24}?)(?: on the (?P<f>[\w -]{2,12}?))?", with_a_chart_up(next_to_it)),
    (r"(?:put|have|pull up|open|show me|throw) (?P<x>(?!(?:it|this)\b)\S.{1,24}?) (?:next to|beside|alongside) (?:this|it)(?: chart| one)? on the (?P<f>[\w -]{2,12}?)", with_a_chart_up(next_to_it)),
    (r"(?:watch|keep an eye on|track|monitor) (?:this|it)(?: one| chart| stock)?(?: for me)?(?:,? and then|,? and|,) (?P<x>(?:tell me|let me know|alert me|ping me|warn me) (?:if|when) .+)", lambda match: ("do", __import__("commands").parse(match["x"]))),
    (r"(?:make|start|create|open|take)?(?: me)?\s*(?:a |another )?new note (?:with|called|titled|named|for) (?:today's date|today|the date)(?: (?:as|for|in) the (?:title|name))?", lambda match: ("do", ("note", f"{__import__('datetime').date.today():%B} {__import__('datetime').date.today().day}, {__import__('datetime').date.today().year}"))),
    (r"(?:go|scroll|move|jump|skip)(?: on)? down to (?:the )?(?P<x>videos|images|pictures|news|shopping|maps?)", lambda match: f"go to the {match['x']}" if re.match(r"https://www\.google\.com/search\?", page_up()) else None),
    (r"(?:filter|narrow)(?: it| them| these| this)?(?: down)? (?:for|by|to) (?P<x>(?!(?:price|date|size|week|month|year|this|last|past|the)\b)[\w' -]{3,24})", lambda match: ("do", __import__("commands").parse(f"only {match['x']}")) if (__import__("shopping").last_search(page_up()) or ("",))[0] else None),
    (r"(?P<x>\S.{4,60}? (?:on|at|from) (?:amazon|e ?bay|walmart|target|etsy|best buy|costco|home depot|lowe'?s|nike)),? (?:but )?(?:(?:the|only|just|in) )+(?P<a>[\w-]+(?: [\w-]+)?) ones?(?: please)?", lambda match: f"{match['x']} {match['a']}"),
    (r"(?:search|look (?:in|through)|check)(?: in| through)? my (?P<f>downloads|documents|desktop)(?: folder)? for (?:the |my |a |an )?(?P<x>\S.{1,40})", lambda match: f"find the {match['x']} in my {match['f']}"),
    (r"(?:type|write|put|add) (?P<x>\S.{1,60}?) (?:(?:up |right )?at (?:the )?(?:very )?top(?: of (?:the |this )?(?:doc|document|page|note))?|(?:down |right )?at (?:the )?(?:very )?(?P<e>bottom|end)(?: of (?:the |this )?(?:doc|document|page|note))?)", at_the_top),
    (r"(?:(?:reply|respond) (?:to )?(?:all|everyone|everybody)|reply[- ]all)(?: (?:to|on) (?:this|it))?,? (?:and |to )?(?:say(?:ing)?|tell (?:them|everyone)|write|with) (?P<x>\S.{1,200})", lambda match: ("do", ("steps", [("press", ("reply all", "button")), ("type", match["x"][:1].upper() + match["x"][1:])])) if "mail.google.com" in page_up() else None),
    (r"(?P<x>(?:switch|go|change|flip|move)(?: it)? (?:over )?to \S.{0,24}?|(?:now|try|show me|pull up|do|let's see|let me see|see|give me) \S.{0,24}?),? (?:but )?(?:(?:on|with|in|at|keep) )?(?:the )?same time ?frame", with_a_chart_up(lambda match: ("do", __import__("commands").parse(f"same time frame on {re.sub(r'^(?:(?:switch|go|change|flip|move)(?: it)? (?:over )?to|now|try|show me|pull up|do|let.s see|let me see|see|give me) | now$', '', match['x'], flags=re.I)}")))),
    (r"(?P<q>which (?:one|place)(?:'s| is| has)? (?:the )?\S.{2,30}?)(?:,? and then|,? and|,) (?:how do i get (?:there|to it)|(?:get me |give me )?directions(?: (?:there|to it))?|take me (?:there|to it))", best_and_there),
    (r"(?:go to|open|on|pull up) youtube(?:,? and then|,? and|,? then|,)? (?:put on|play|throw on|find(?: me)?|pull up) (?P<x>(?:a |an |some |the )?\S.{3,60}?)(?:,? and then|,? and|,) (?:make it |put it (?:in|on) |go )?full ?screen(?: it)?", on_and_full),
    (r"(?:put on|throw on) an? (?P<x>\S.{3,60}?) on youtube", lambda match: ("do", ("url", __import__("commands").search_site("youtube", match["x"])))),
    (r"(?:what time|when) (?:does|do|will|is) the (?:closest|nearest) (?P<n>\S.{1,30}?) (?P<v>close|closing|open|opening)(?: (?:today|tonight|tomorrow))?", lambda match: ("do", __import__("commands").parse(f"what time does {match['n']} {match['v'].replace('closing', 'close').replace('opening', 'open')}"))),
    (r"(?:find|show me|where's|look up|pull up)(?: me)? the (?:closest|nearest) (?P<n>\S.{1,30}?)(?:,? and then|,? and|,) (?:tell me|see|check|find out|let me know) (?:when|what time) (?:it|they) (?P<v>close|open)s?", lambda match: ("do", __import__("commands").parse(f"what time does {match['n']} {match['v']}"))),
    (r"(?:(?P<x>\S.{8,70}?)(?:,? and then|,? and|,? then|,) )?(?:make|put|switch|set|change) (?:(?:them )?both(?: of them)?|both charts|the two of them)(?: (?:on|to))? (?:the )?(?P<f>[\w -]{2,14}?)(?: charts?)?", both_on_it),
    (r"(?P<x>(?:(?:show me|find|only|just|the|some|any) )*\S.{2,40}?),? (?:with|and|that have) (?:good|great|high|the best) (?:reviews|ratings)", with_good_reviews),
    (r"(?:(?:can you|please|now|just) )*(?:play|watch|open|click(?: on)?|put on|start) the (?:newest|latest|most recent)(?: (?:one|video|upload))?", lambda match: ("do", ("click", ("", 1, ""))) if re.search(r"youtube\.com/(?:feed/subscriptions|(?:@|c/|channel/|user/)[^/]+/videos)", page_up()) else None),
    (r"(?P<x>(?:(?:get|give|show)(?: me)? )?(?:the )?directions to|take me to|navigate to|how far is) the (?P<w>closest|nearest)", lambda match: ("do", __import__("commands").parse(f"{match['x']} the {match['w']} one")) if "/maps" in page_up() else None),
    (r"(?:put|keep|leave|have|throw) (?:this|it|the chart|this chart) on the (?P<s>left|right)(?:,? and|,? with|,)+ (?:put |throw |have )?(?:the |its |their )?(?P<n>news|earnings|options(?: chain)?|financials|stats)(?: (?:for|on|about|of) (?:it|them|this|that))? on the (?:right|left|other side|other half)", with_a_chart_up(chart_and_its)),
    (r"(?:put|throw|have|pull up|open|show me) (?:the |its |their )?(?P<n>news|earnings|options(?: chain)?|financials|stats)(?: (?:for|on|about|of) (?:it|them|this|that))? on the (?P<o>left|right)(?:,? and|,? with|,)+ (?:put |keep |leave |have )?(?:this|it|the chart|this chart) on the (?P<s>left|right)", with_a_chart_up(chart_and_its)),
    (r"(?:show me|give me|pull up|put up|open|let me see|put) (?P<fs>(?:the |a )?[\w -]{2,14}? and (?:the |a )?[\w -]{2,20}?) (?:side by side|next to each other|in two windows)", with_a_chart_up(two_frames)),
    (r"(?:play|put on|throw on|turn on)(?: me)? (?:some )?(?:music|tunes|songs),? (?P<q>something \w+)", lambda match: f"play {__import__('spotify').in_that_mood(match['q'])}"),
    (r"(?:(?:can you |please )?(?:find|show me|where(?:'s| is| are)|look for|search for|pull up|look up)(?: me)?) (?P<a>(?:the |a )?(?:closest|nearest) [\w' ]{3,30}?)(?:,? and|,)+ (?P<b>(?:the |a )?(?:closest|nearest) [\w' ]{3,30})", two_nearest),
    (r"(?P<v>(?:play|put on|watch|start|pull up) .{4,60}? video) (?:at|in|on) (?P<s>(?:[\w.]+ (?:and a (?:half|quarter) )?|half |double |normal )(?:times )?(?:speed|x))", at_that_speed),
    (r"(?:pull up|show me|open|give me|bring up|let me see|i need|get me)(?: up)? (?P<n>\S.{1,40}? (?:on|at) (?:the |a )?[\w -]{2,14}(?:,? and |, ).{2,80})", charts_on_frames),
    (r"(?:open|pull up|show me|bring up|go to|get)(?: up)? my (?P<l>(?:[\w-]+ ){0,3}list)(?:,? and then|,? and|,? then|,)+ read (?:it|them|that|what's on it)(?: (?:to me|out loud|out|back|off))*", lambda match: f"read me my {match['l']}"),
    (r"(?:(?:can you |please )?(?:make|put|get|throw|take|open|have)) (?:this|the|my|that) (?:whole )?(?:window|browser)(?: go)?(?: (?:into|in|to))?(?: a)? full ?screen(?: mode)?|full ?screen (?:this|the|my) (?:window|browser)", lambda match: ("do", ("window", ("full screen", None)))),
    (r"(?:take|get|bring|pull) (?:this|the|my|that) (?:window|browser) (?:back )?out of full ?screen(?: mode)?", lambda match: ("do", ("window", ("out of full screen", None)))),
    (r"(?:put|have|throw|open) (?P<a>[\w' ]{2,24}?) on (?:one|the left|the right) side(?:,? and|,? with|,)+ (?P<b>[\w' ]{2,24}?) on the (?:other|left|right)(?: (?:side|one|half))?", both_in_windows),
    (r"(?:open|make|start|give me|get me)(?: up)? (?:a |one )?(?:new )?tab (?:for|with) (?P<a>\S.{1,30}?)(?:,? and|,)+ (?:another|one|one more|a second|a new one)(?: (?:one|tab))? (?:for|with) (?P<b>\S.{1,30})", lambda match: several_tabs(re.fullmatch(r"(?P<n>.+)", f"{match['a']}, {match['b']}"))),
    (r"(?:text|send|message) (?P<w>(?:my \w+|(?!(?:claude|shannon|me)\b)(?-i:[A-Z][\w']+)|mom|dad)) (?:a |the )?(?:screen ?shot|picture|pic)(?: of (?:it|this|that|the (?:chart|page|screen)|my screen))?", lambda match: ("do", ("steps", [("screenshot", "clipboard"), ("text", (re.sub(r"^my ", "", match["w"]), "<picture>"))]))),
    (r"(?:play|put on) (?:this|the) (?:album|playlist|artist) (?:on shuffle|shuffled)", lambda match: ("do", ("steps", [("spotify", ("from", (1, ""), False)), ("spotify", ("shuffle", "on", False))])) if "spotify" in controls.FRONT.get("app", "") else None),
    (r"(?:(?:get|give|show|pull up|open|bring up)(?: me)?(?: the)? directions(?: (?:there|to it|to (?:the )?(?:first|top) one))?|take me there|navigate there)(?: (?:please|for me))*", lambda match: ("do", ("click", ("", 1, "", 0, "directions"))) if "/maps/search" in page_up() else None),
    (r"(?:look up|google|search(?: up| for)?|find out) (?P<q>(?:how to|(?:(?:a|an|some|the|good|best|nice|quiet|easy|fun) )*(?:places?|spots?|things?|ways?|apps?|tools?) to) (?!.*\b(?:and|then) (?:then )?(?:play|open|click|read me|tell|show|pull|text|send|e-?mail|save|summari[sz]e|explain|give|make me|compare|write|sort|go to)\b).{4,80})", lambda match: ("do", ("url", google(match["q"]))) if " and " in match["q"] and not page_up().startswith("https://www.youtube") else None),
    (r"(?:open|click(?: on)?|pull up|go to|go with|pick|view|take me to|bring up)(?: up)? the (?:(?P<c>cheapest|lowest[- ]priced|least expensive)|(?P<r>best[- ](?:rated|reviewed)|(?:highest|top)[- ]rated)|(?P<d>most expensive|priciest))(?: (?:one|item|option|pair|set|result))?(?P<s>(?: (?:with|that has|that's got|that have|and has))? (?:at least )?(?:four|4)(?: or more)?(?: plus)? stars?(?: (?:and|or) (?:up|above|more|better))?)?", first_in_order),
    (r"(?P<q>(?:show me|give me|pull up|put(?: up)?|open|bring up|let me see|get me|go to|switch to|take me to)(?: up)? \S.{4,70}?) (?:side by side|next to each other|beside each other|in two windows)(?: (?:on|at|in) (?:the |a )?(?P<t>[\w -]{2,14}?)(?: (?:charts?|time ?frame))?)?", charts_in_windows),
    (r"(?:(?:can you |please )?(?:start|make|open|create|begin|give me))(?: me)? (?:a |another )?(?:new|blank|fresh) one", lambda match: ("do", ("note", "")) if controls.FRONT.get("app") == "com.apple.Notes" else None),
    (r"(?P<a>(?:show me|pull up|give me|put up|open|bring up|let me see|get me)\b.{5,80}?),? (?:and )?all (?:of them |three |four |two )?(?:on|at|in) (?P<b>the [\w -]{3,14})", lambda match: f"{match['a']} on {match['b']}"),
    (r"(?:open|go to|click(?: on)?|pull up|take me to|show me|visit)(?: up)? (?:the|their|its|his|her) official (?:web ?site|site|page|one|link)", lambda match: ("do", ("click", ("", 1, "result"))) if re.match(r"https://www\.google\.com/search\?", page_up()) else None),
    (r"(?:(?:make|start|create|open|take|begin)(?: me)? )?(?:a |another )?(?:new|quick) note,? (?:and )?(?:call|name|title) it (?P<t>\S.{1,40}?)(?:(?:,? and then|,? and|,? then|,) (?:add|put|write(?: down)?|list|include|type)(?: in| down)? (?P<x>\S.+))?", lambda match: f"make a new note called {match['t']}" + (f" and add {match['x']}" if match["x"] else "")),
    (r"(?:pull|show me|put|bring|give me|open|let me see) (?:this|it|that|the chart|this chart)(?: up)? (?:on|in|at) (?P<f>the [\w -]{3,14}?(?:(?:,? and then|,? then|,? and|,)(?: on)? the [\w -]{3,14}?){1,4})", with_a_chart_up(one_frame_after_another)),
    (r"(?:save|take|get|snap|grab)(?: me)? (?:(?:this|the|my) (?:chart|page|screen) as a (?:picture|photo|image|screen ?shot|pic)|(?:a )?(?:picture|photo|pic|image|screen ?shot) of (?:this|the|my|it)(?: chart| page| screen)?),? (?:and|then|and then) (?:then )?(?:open|show me|pull up) (?:it|that)(?: up)?", lambda match: "take a screenshot and open it"),
    (r"(?P<x>(?:is|was) (?:it|this|that)(?: one| chart| stock)? (?:up|down|green|red)\b[\w ]{0,20}?),? (?:and|or) (?:if so,? )?(?:by )?(?:how much|what percent(?:age)?)(?: is it)?", lambda match: ("do", __import__("commands").parse(match["x"]))),
    (r"(?:(?:filter|sort) by |only |just |show me |with )*(?:at least )?(?:four|4)(?: or more)?(?: plus)? stars?(?: (?:and|or) (?:up|above|more|better))?(?:,? and then|,? and|,? then|,)* (?:sort(?:ed)?(?: it| them| these)? by price|cheapest first)(?P<o>(?:,? and then|,? and|,? then|,) (?:open|click(?: on)?|pull up) the (?:first|top|cheapest) one)?", stars_then_price),
    (r"(?P<x>(?:open|click(?: on)?|pull up|show me|put) .{3,60}? in (?:a |another |its own )?(?:new )?tab),? (?:and|then|and then) (?:go|switch|jump|flip|take me)(?: over)?(?: to)? (?:it|that(?: (?:one|tab))?|the new (?:one|tab)|there)", lambda match: match["x"]),
    (r"(?:make|take|write|add|start)(?: me)? (?:a |another )?(?:new |quick )?note (?:that says|saying|to|about) (?P<a>\S.{1,60}?)(?:,? and|,)+ (?:another|one more|a second)(?: (?:one|note))? (?:that says|saying|to|about) (?P<b>\S.{1,60})", lambda match: ("do", ("steps", [("note", match[each][:1].upper() + match[each][1:]) for each in "ab"]))),
    (r"(?:start|make|open|create|take|begin)(?: me)? (?:a |another )?(?:new |blank )?note(?:,? and|,? then|,)+ (?:start |begin )?(?:dictat(?:e|ing|ion)|(?:let me )?talk(?:ing)?)(?: (?:it|into it|in it))?", lambda match: ("do", ("steps", [("note", ""), ("dictation", True)]))),
    (r"(?:play|start|watch|run)(?: (?:it|this|that|the video|this video))?(?: (?:over|again|back))* from the (?:beginning|start|top)(?: again)? (?:at|in|on) (?P<s>(?:[\w.]+ (?:and a (?:half|quarter) )?|half |double |normal )(?:times )?(?:speed|x))", from_the_top_at),
    (r"(?:show me|give me|switch to|go to|change to|i want|make it) (?:just )?the news(?: (?:instead|tab|results|about it|on it))*", lambda match: "just the news" if re.match(r"https://www\.google\.com/search\?", page_up()) else None),
    (r"how old (?:is|would|will) (?:someone|somebody|a person|he|she|a guy|a girl|anyone)(?: be)?(?: (?:if|who(?:'s| was| is)|that(?:'s| was)|when))?(?: (?:they|he|she)(?: was|'s| were)?)? born in (?P<y>(?:19|20)\d\d)|(?:how old (?:am i|would i be)(?: if)? (?:i was |i'm )?born in|if i was born in) (?P<y2>(?:19|20)\d\d)(?:,? how old am i)?", born),
    (r"(?:what(?:'s| is)|is there anything|anything|see what(?:'s| is)|show me what(?:'s| is)|what can i watch)(?: (?:good|new|playing|streaming))?(?: to watch)? on (?P<s>netflix|hulu|disney ?(?:\+|plus)|hbo(?: max)?|max|peacock|paramount ?(?:\+|plus)|prime video|apple tv|espn ?(?:\+|plus)|youtube tv)(?: (?:tonight|right now|now|today))?", on_that_service),
    (r"(?:is there )?(?:anything|something)(?: (?:good|worth watching|interesting))?(?: to watch)?(?: playing)? on (?:the )?(?:tv|television)(?: (?:tonight|right now|now))?|what(?:'s| is)(?: (?:good|playing))? on (?:the )?(?:tv|television)(?: (?:tonight|right now|now))?", lambda match: ("do", ("url", google("what's on TV tonight")))),
    (r"(?:what(?:'s| is)|how(?:'s| is)|how (?:high|bad|strong) is) the uv(?: (?:index|like|looking))?(?: (?:today|right now|outside|now))*", lambda match: "what's the uv index today"),
    (r"(?:what(?:'s| is)|when(?:'s| is)|show me) (?:the )?next (?:red[- ]folder|high[- ]impact|big)(?: (?:news|event|release|number|one|thing|report|data))?(?: (?:event|release))?", lambda match: "any red folder news this week" if re.search("red|impact", match[0], re.I) or "tradingview" in page_up() else None),
    (r"(?:go )?(?:back to |just |only |show me (?:just )?)?(?:one|a single|the one) chart(?: (?:again|please|on the screen))?|(?:unsplit|stop splitting)(?: (?:it|this|the screen|the charts?))?", with_a_chart_up(lambda match: ("do", ("window", ("maximize", None))))),
    (r"split (?:it|this|the screen|the chart|this chart|my screen)(?: up)? (?:with|and) (?P<s>\S.{0,24})", with_a_chart_up(lambda match: f"show me {match['s']} next to it")),
    (r"(?:(?:i (?:want|need) to |can i |how do i |let me |start a )?return (?:something|an order|an item|a package|this order|that order|a thing)(?: (?:i|that i) (?:bought|ordered|got))?)", at_amazon(("url", "https://www.amazon.com/gp/css/order-history"))),
    (r"(?:(?:are there |is there |do they have |got |show me |find(?: me)? )?(?:any |some |the )?coupons?(?: (?:on (?:here|amazon)|today))?)", at_amazon(("url", "https://www.amazon.com/coupons"))),
    (r"(?:go to |proceed to |let's |start )?(?:the )?check ?out|(?:buy|purchase|order) (?:everything|it all|what's) in my cart|place (?:my|the) order", lambda match: ("do", ("refuse", "Checking out is yours to do. Say \u201cgo to my cart\u201d and I'll open it.")) if re.search(r"amazon|walmart|target\.com|ebay|etsy|bestbuy|/cart\b", page_up()) else None),
    (r"(?:(?:can you |please )?(?:download|save|export|get me|send me|turn|make|convert)(?: (?:it|this|that|the (?:doc|document|sheet|spreadsheet|slides|deck|presentation|file)))?(?: (?:as|in|into|to))? (?:an? |the )?(?P<k>pdf|word(?: (?:doc(?:ument)?|file))?|docx|excel(?: (?:file|sheet|spreadsheet))?|xlsx|csv|power ?point(?: file)?|pptx)(?: (?:file|version|copy))?)", save_the_doc),
    (r"(?:go to |turn to |flip to |scroll to )?(?:the )?next page|(?:go )?(?:down|forward) a page", with_a_doc(("scroll", ("down", 1)))),
    (r"(?:go (?:back )?to |turn (?:back )?to |flip (?:back )?to |scroll (?:back )?to )?(?:the )?(?:previous|last) page|(?:go )?(?:up|back) a page", with_a_doc(("scroll", ("up", 1)))),
    (r"share (?:it|this|that|the (?:doc|document|sheet|spreadsheet|slides|deck))(?: (?:with|to) .{2,40})?", with_a_doc(("press", ("share", "button")))),
    (r"(?:(?:turn|switch|put) (?:on|off) )?(?:air ?plane|flight) mode(?: (?:on|off))?", lambda match: ("do", ("answer", ("say", "A Mac has no airplane mode. \u201cTurn off Wi-Fi\u201d comes closest.")))),
    (r"(?:title it|call it|name it|label it|name (?:this|the) note|call (?:this|the) note|title (?:this|the) note|(?:the )?title(?: is|:)|make the title) (?P<q>(?!(?:off|a day|quits|back|down|up|again|in)\b)\S.{1,60})", in_an_app("notes", lambda match: ("do", ("steps", [("type", match["q"][:1].upper() + match["q"][1:]), ("key", "enter")])))),
    (r"(?:set |start |put on |give me )?(?:a |the )?sleep timer (?:for|to|of) (?P<t>.+)|(?:set |start |put on |give me )(?:a |an )?(?P<t2>.+?) sleep timer", then_quiet),
    (r"(?:set |start |do |give me |make )?(?:a |the )?count ?down (?:to|until|till) (?P<t>.+)|count down (?:to|until|till) (?P<t2>.+)", lambda match: f"set a timer until {match['t'] or match['t2']}"),
    (r"(?:move|slide|put|drag) (?:this|that|the) tab (?:(?:all the way )?(?:to|on|at) the (?:end|front|start|beginning|left|right|far left|far right|first spot)|over|left|right|first|last)(?: of the (?:row|line|tabs|window))?", lambda match: ("do", ("refuse", "Safari has no command for moving a tab, so you'd drag that one where you want it. \u201cPut this tab in its own window\u201d works."))),
    (r"(?:find|open|show me|pull up|where are|look at|get)(?: me)? (?:the |my |those |that )?notes? (?:that )?(?:i|we) (?:took|made|wrote|had)(?: .{2,30})?", lambda match: "open Notes"),
    (r"copy (?:that|this|it)(?: (?:for me|to my clipboard))?", in_an_app("claude", lambda match: ("do", ("copy answer", None)))),
    (r"(?P<v>watch|put on|play|show me|find(?: me)?|i (?:want|wanna)(?: to)? watch|let's watch) (?:something|stuff|anything|a video|some videos) (?:about|on) (?P<q>(?!(?:this|that|it)\b)(?!.* and (?:then |make|play|open|turn|put|send|text|save|tell|go|skip|full)\b)\S.{2,50})", lambda match: f"search YouTube for {match['q']}"),
    (r"(?:scroll|go|jump|skip|take me|get me|bring me|move)(?: me)?(?: down| up| over| back)? to (?:the )?(?:where|(?:part|section|bit|place|spot|paragraph) (?:where|that|about|on|with))(?: (?:it|he|she|they|this|the (?:page|article|author|writer))\b)?(?: (?:starts? )?(?:talk(?:s|ing)?|says?|mentions?|goes|gets|writes?|discuss(?:es)?|covers?|explains?|is)(?: about| into| to| on)?\b)?(?: about)? (?P<q>\S.*)", not_a_video),
    (r"(?:who(?:'s| is| was)|what(?:'s| is)) (?:this|that|the) (?:song|track|tune) (?:by|from)|who (?:sang|sings|did|does|made) (?:this|that) (?:song|track|tune)", lambda match: "who sings this song"),
    (r"(?P<v>(?:(?:actually|no|wait|never mind|nah|okay|ok)[\s,]+)*(?:search(?: for)?|look up|google|pull up|show me|go to) \S.{2,60}?) instead", lambda match: re.sub(r"^(?:(?:actually|no|wait|never mind|nah|okay|ok)[\s,]+)+", "", match["v"], flags=re.I)),
    (r"zoom (?:it |this )?(?:all the way )?out(?:,? so| to| and| until)?(?: (?:i|we|you))?(?: can)?(?: (?:see|show me|show))? (?:the )?(?:whole |entire |full |past |last )*(?P<t>year|month|week|quarter|(?:\w+ )(?:years|months|weeks))", on_the_chart(lambda match: f"show me the last {match['t']}")),
    (r"(?:find(?: me)?|show me|look for|search for|any|are there any|what about|where can i find)? ?(?:some |a |any |the )?(?P<q>(?:good |cheap |nice |free )?(?:" + SPOTS + r"|hotels?|motels?|parking(?: garages?| lots?| spots?)?|food|gas(?: stations?)?|coffee|starbucks|things to do|atms?|groceries|(?:grocery |liquor |convenience )?stores?|shops?|(?:places?|somewhere) to (?:eat|stay|park)|lunch|dinner|breakfast|brunch|pizza|hospitals?|urgent care|car wash(?:es)?|walmart|target|costco|publix)) (?:near|around|by|close to|next to|in) (?:there|that place|that area|this place)", near_that_place),
    (r"(?:what|which|who) (?:this|that) (?:song|track|tune|music) is(?: (?:called|by))?", lambda match: "what song is this"),
    (r"(?:go to|play|skip to|jump to|put on|move on to) the (?P<k>song|track|tune|video) (?P<w>right after|after|before|right before) (?:this|that)(?: (?:one|song|video))?", lambda match: f"{'previous' if 'before' in match['w'].lower() else 'next'} {match['k']}"),
    (r"(?:copy|grab)(?: me)? (?:(?:this|the) (?:whole|entire|full) (?:page|thing|article|document|doc|site|post)|(?:all (?:of )?|everything on |the whole )(?:this |the )?(?:page|article|document|doc|site)|everything)(?: (?:on|from) (?:here|this page|the page))?", lambda match: "copy everything on this page"),
    (r"(?:what|anything)(?:'s| is| has| did|'d)?(?: the)? (?P<n>fed|f\.?o\.?m\.?c\.?|federal reserve|(?:jerome )?powell|president|white house|supreme court) (?:say|said|saying|announce|announced|put out)(?: (?:today|yesterday|this (?:morning|week|afternoon)|about .{2,30}))*", the_news_on),
    (r"(?:go to|open|open up|pull up|take me to|bring up|show me|get me to|visit|check out|find|view|see|look at) (?P<n>(?-i:[A-Z])[\w'.-]*?(?: (?-i:[A-Z])[\w'.-]*?){0,2})'s? (?:linked ?in(?: (?:profile|page))?|profile|page)(?: on linked ?in)?", their_linkedin),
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
    (rf"(?:i'm (?:bored|sad|tired|stressed)[\s,]+)?(?:(?:can you |please )?(?:put on|play|show me|find me|find|watch|let's watch|let me hear|hear|listen to|i (?:want|need|wanna)(?: to)? (?:hear|watch|see)))(?: me)? something (?P<m>{'|'.join(MOODS)})", in_the_mood),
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
A_NAME_OF_IT = re.compile(r"(?!.*\b(?:i|i'm|you|he|she|it|we|they|me|my|your|his|her|our|their|these|those|this|that|that's|it's|there's|the|a|an|is|are|was|were|be|do|does|did|have|has|had|no|not|too|many|more|some|any|good|bad|big|great|nice|cool|sad|crazy|amazing|love|like|hate|need|want|"
                          r"delete|close|save|send|share|post|make|take|upload|download|record|edit|add|remove|move|copy|hide|mute|stop|pause|watch|see|check|show|play|open|find|search|look|get|give|put|pull|and|or|but|if|of|for|to|in|on|at|with|from|about|what|which|who|when|where|why|how|all|other|old|last|first|next|same|another|breaking|fake)\b)[\w'&.-]+(?: [\w'&.-]+){0,3}", re.I)


def only_its_name(match):
    """"Golf videos", "IonQ news", "sports scores": said on their own, outside of Claude's chat, you want to see them."""
    if not A_NAME_OF_IT.fullmatch(match["x"]) or controls.CLAUDE_APP.search(controls.FRONT.get("app") or ""):
        return None
    kind = match["k"].lower()
    return f"show me the news about {the_market(match['x'])}" if kind in ("news", "headlines") else f"{'pull up' if kind == 'scores' else 'show me'} {match[0]}"


def the_market(words):
    return "the market" if re.fullmatch(r"(?:stock )?markets?", words, re.I) else words


INSTEAD = [(re.compile(said, re.I), means) for said, means in (
    (r"(?P<q>who(?:'s| is| was) (?:winning|leading|ahead in|up in)|who won) (?:the |last night's |today's |tonight's )?(?P<n>(?!.*\b(?:war|race|debate|argument|lottery|ai|election)\b)(?:(?-i:[A-Z])[\w']*(?: [\w']+)*? (?:bowl|game|match|open|cup|series|championship|tournament|fight|finals?|playoffs?|derby|grand prix)|masters|super bowl|heisman|pga)\b(?: (?:today|last night|yesterday|last year|this year|right now|in \d{4}))?)", lambda match: ("do", ("url", google(match[0])))),
    (r"(?:(?:show me|pull up|open|check|see|what(?:'s| is)(?: on)?|look up) )?(?:the )?earnings (?:calendar|schedule)(?: for| on)? (?P<w>today|tomorrow|this week|next week|(?:mon|tues|wednes|thurs|fri)day)|what(?: kind of)? earnings (?:are|do we have|is)(?: (?:coming up|coming|there|on))* (?P<w2>today|tomorrow|this week|next week|(?:mon|tues|wednes|thurs|fri)day)", lambda match: f"who reports {match['w'] or match['w2']}"),
    (r"(?:(?:oh|ok|okay|no|nah|actually|you know what)[\s,]+)*(?:never ?mind|forget (?:it|about it|that)|don't worry about it)(?: (?:then|now|shannon))?", lambda match: ("do", ("answer", ("say", "Okay.")))),
    (r"(?:show me |check |open |see |how(?:'s| is) |what(?:'s| is) )?my screen ?time(?: (?:today|this week|like|looking))*", lambda match: ("do", ("settings", "com.apple.Screen-Time-Settings.extension"))),
    (r"(?:can you )?track (?:my |the |that )?(?:package|order|delivery|amazon (?:package|order))s?|where(?:'s| is| are) my (?:package|order|delivery|stuff)s?(?: (?:at|now|right now))?", lambda match: ("do", ("url", "https://www.amazon.com/gp/css/order-history"))),
    (r"(?:what(?:'s| is| stocks are|'re| are the)?|which stocks are) (?:moving|running|ripping|popping|hot)(?: (?:today|now|right now|this morning|premarket|in the market))*|(?:show me |any )?(?:big |the biggest )?movers(?: (?:today|this morning))?", lambda match: "what are the biggest movers today"),
    (r"(?:is there |are there |do we have |anything from )?(?:any |the )?(?:fed|fomc)(?: (?:speakers?|speeches|news|events?|announcements?|meetings?|speak(?:ing)?|talking))*(?: (?:today|this morning|this afternoon))", lambda match: "what's on the economic calendar today"),
    (r"(?:go|jump|take me|head|switch)(?: over)? to (?:the )?(?P<x>golf|nfl|nba|mlb|nhl|soccer|tennis|football|college football|basketball|college basketball|baseball|hockey|racing|boxing|mma|politics|markets|business|tech|technology|investing|world|opinion|sports|entertainment|science|health|scores|standings|schedule|pricing|careers|about us|contact|contact us)", lambda match: ("do", ("part", match["x"].lower())) if page_up().startswith("http") and not re.search(r"//(?:www\.)?(?:google|youtube|tradingview)\.|mail\.google|docs\.google", page_up()) else None),
    (r"(?P<x>\S.{1,40}?) (?P<k>videos|highlights|clips|memes|pictures|photos|pics|news|headlines|scores)", only_its_name),
    (r"(?:show me|find(?: me)?|give me|get me|let me see|see|check)(?: some| any| the)?(?: latest| newest| recent)? (?P<x>\S.{1,40}?) (?P<k>news|headlines)", only_its_name),
    (r"(?:show me|give me|get me|let me see|see|check|what are)(?: the)?(?: latest)? (?P<x>\S.{1,30}?) (?P<k>scores)", lambda match: f"pull up {match['x']} scores" if A_NAME_OF_IT.fullmatch(match["x"]) else None),
    (r"(?:what|all) i(?:'m| am)? (?:really |actually |just )*(?:want|need|looking for|would like|'d like)(?: (?:right now|now|here|today))? is(?: for you)?(?: to)? (?P<x>\S.{3,160})", lambda match: match["x"] if re.match(rf"{__import__('commands').A_START}\b", match["x"], re.I) else f"open {match['x']}" if re.match(r"my\b", match["x"], re.I) else f"I want {match['x']}"),
    (r"(?:what(?:'s| is|'re| are)?|anything|is there anything|is anything|any(?: news| data| reports?)?)(?: (?:news|data|reports?|numbers?))? (?:coming out|dropping|releasing|on the calendar|scheduled) (?P<d>today|tomorrow|tonight|(?:on )?(?:mon|tues|wednes|thurs|fri)day)(?: (?:morning|afternoon|premarket|before the open|at (?:8|eight)[: ]?(?:30|thirty)))*", lambda match: f"any red folder news {re.sub('^on ', '', match['d'], flags=re.I)}"),
    (r"(?:how (?:many days|long)(?: (?:is it|do i have|are left|left))*|days)(?: (?:till|until|to|before)) (?:the )?(?:expiration|expiry|opex|options? expir\w+|monthly expiration)(?: (?:day|date|friday))?", lambda match: "how many days until options expiration"),
    (r"i(?:'m| am)? ?(?:need|want|looking for|gotta have|could use|have to find) (?P<q>(?:a|an|some|the) (?:\w+ )?recipes? (?:for|with) .+)", lambda match: ("do", ("url", google(match["q"])))),
    (r"(?:this|that) (?:song|one|track) (?:really |just |kinda )?(?:sucks|blows|stinks|is (?:so |really |just )?(?:trash|terrible|awful|bad|whack|garbage|annoying|boring|not it|old))|(?:i )?can't stand this (?:song|one)|not this (?:song|one)(?: again)?", lambda match: "next song"),
    (r"sh+(?:ush|h)?|hush(?: up| now)?|zip it", lambda match: "be quiet"),
    (r"(?:find|where(?:'s| is)|which (?:one )?is) (?:the |that )?(?:one|video|link|article|result) (?:about|on|with|for|that talks about|that's about) (?P<q>\S.{1,50})", lambda match: f"click the one about {match['q']}" if re.search(r"youtube\.com|google\.com/search", page_up()) else None),
    (r"who(?:'s| is| all is|'s all)? hiring(?: (?:for|a|an|some))* (?P<q>\S.{2,50})", lambda match: ("do", ("url", "https://www.linkedin.com/jobs/search/?keywords=" + quote(re.sub(" interns?$", " internship", re.sub("s$", "", match["q"]))).replace("%20", "+")))),
    (r"(?:show me|what(?:'s| is)|which (?:files?|ones?|things?) (?:is|are)|find|see) (?:the |my )?(?:biggest|largest|heaviest)(?: (?:files?|ones?|things?|stuff|items?))*(?: (?:in here|here|first))?", in_an_app("finder", lambda match: "sort by size")),
    (r"(?:show me|what(?:'s| is)|give me|get me|find(?: me)?) (?:the )?(?:fastest|quickest|best|shortest|easiest) (?:way|route)(?: (?:there|to get there|to (?:this|that) (?:place|one)|over there))?|how do (?:i|we) get (?:there|here|to (?:this|that) (?:place|one))", lambda match: ("do", ("url", "https://www.google.com/maps/dir/?api=1&destination=" + quote(name_up()).replace("%20", "+"))) if re.search(r"google\.\w+/maps/(?:place|dir)", page_up()) and name_up() else None),
    (r"(?:add|save|put) (?:this|it|that)(?: (?:page|site|one|article))? (?:to|in|on) (?:my )?(?:favou?rites|bookmarks?(?: bar)?)", lambda match: "bookmark this page"),
    (r"(?:where(?:'s| is| did|'d)|what happened to|find|show me) (?:that |the |my )?(?:last |latest )?(?P<k>screen ?shot|download)(?: (?:go|end up|get saved|save|at|i (?:just )?took))*", lambda match: f"open my last {'screenshot' if match['k'].lower().startswith('screen') else 'download'}"),
    (r"(?:show me |let me see |see |check )?(?:what(?:'s| is| all is| do i have)|everything) in (?:my |the )?(?P<f>downloads|documents|desktop|pictures|screenshots|trash)(?: folder)?", your_folder),
    (r"(?:make|create|start|add)(?: me)? (?:a |another )?(?:new )?folder (?:for|about|for all) (?:my |the )?(?P<n>[\w' ]{2,40})", lambda match: f"make a new folder called {match['n']}"),
    (r"(?:do i have |have i got |is there |got |check for )?(?:anything new|any new ones|new stuff)(?: (?:today|in here|in my (?:inbox|mail|email)))*", over_at_gmail(lambda match: "any new emails")),
    (r"(?:show me|see|find|pull up|open|what(?: did| has)?)(?: me)? (?:what |everything |the stuff |anything )?(?P<w>(?-i:[A-Z])[\w'.-]+(?: (?-i:[A-Z])[\w'.-]+)?) (?:sent|send|wrote|emailed|write|e-?mail)(?: (?:me|us))?(?: (?:today|yesterday|lately|this week))*", over_at_gmail(lambda match: f"any emails from {match['w']}")),
    (r"(?:start|begin|open|let me start)(?: up)? (?:writing |composing |a |an )*(?:new )?(?:e-?mail|message)", over_at_gmail(lambda match: "write a new email")),
    (r"(?P<v>say|write|type|tell (?:him|her|them))(?: in (?:it|the (?:message|e-?mail|body)))?[\s,:]+(?P<q>\S.{2,300})", write_it_here),
    (r"(?:put|add|insert|make|give me|start)(?: me)? (?:an? |another |some )?check ?(?:box(?:es)?|list)(?: (?:here|in here|there|next to (?:it|this)|on this))*", in_an_app("notes", lambda match: "make this a checklist")),
    (r"(?:put|tuck|send) (?P<a>\S.{1,24}?) away", put_away),
    (r"(?:(?:ring|ping|find|locate|call|buzz|page|track(?: down)?) my (?:phone|iphone|cell ?phone|ipad|air ?pods|watch|keys)|(?:where(?:'s| is| did i (?:put|leave))|i (?:lost|can't find)|help me find) my (?:phone|iphone|cell ?phone|ipad|air ?pods|watch))(?: (?:at|for me|please))*", lambda match: ("do", ("app", "FindMy"))),
    (r"(?:what(?:'s| is| are)|show me|look up|check|pull up|give me|see|find)(?: me)? (?:the )?(?P<k>spreads?|point spread|(?:betting )?line|odds|over[ /]under|money ?line)(?: (?:on|for|in|of))+ (?:the )?(?P<g>\S.*?(?:game|match|matchup|fight|bowl|race|series|super bowl|masters|open|derby|championship))(?: (?:tonight|today|tomorrow|this (?:week|weekend)|on \w+day))*", on_the_line),
    (r"(?:what(?:'s| is)|tell me|show me|give me|catch me up on|get me|pull up)(?: me)? (?:the |any )?(?:latest|newest|recent)(?: (?:news|headlines|stuff|word))?(?: (?:on|about|with|from|for))+ (?:the )?(?P<n>(?!(?:my|this|that|it|him|her|them|our)\b)\S.{1,40}?)(?: (?:today|right now|this week))*", the_news_on),
    (r"(?:who(?:'s| is| are)|tell me who(?:'s| is)?|show me|look up) (?:the )?(?P<r>ceo|cfo|founders?|chairman|president|owners?|competitors?|competition)(?: (?:of|for|at|is))* (?:this|it|that|here|this one|them)?(?: (?:company|stock|one|ticker))?", on_the_chart(who_runs_it)),
    (r"(?:run|take|bring|move|switch|flip|get|put|throw|kick|bump|slide|stretch|go|zoom|blow|pull)(?: me| it| this| us| that)? (?:over |up |down |out |back |all the way )*(?:to|on|onto) (?:the |an? )?(?P<t>yearly|annual|twelve months?|12 months?|one year|quarterly|three months?|3 months?)(?: (?:chart|timeframe|time frame|view|bars?|candles?))?|(?:the )?(?P<t2>yearly|quarterly)(?: (?:chart|view))?", on_the_chart(lambda match: longer_bars(match if match["t"] else re.fullmatch("(?P<t>.+)", match["t2"])))),
    (r"(?:where|what)(?:'d| did) (?:we|it|this|she|he) (?:open|close|start|top out|bottom(?: out)?|peak|finish|hit)(?: at)?(?: (?:today|yesterday|this morning|on the day|overnight|premarket|last night))*", look_at_it),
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
        if better and isinstance(better, tuple) and better[1]:  # ("do", None) is a rule that found nothing after all
            return better
    return None


def the_newest(text):
    """("video", ("newest", "Rick Shiels")) for the newest video from someone's channel. It goes ahead of the page you're on, where "play the newest ..." would be a link."""
    said = re.sub(r"[\s,.!?]+$", "", text)
    found = look(THE_NEWEST, said) or "youtube.com" in page_up() and look([(NEW_FROM, newest_video)], said)
    return found[1] if found else None


def just_the_best(text):
    """("click", ...) for "only four stars and up" on Amazon's results. It goes ahead of narrowing the search, which would only add the words to it."""
    found = look(BEST_ONLY, re.sub(r"[\s,.!?]+$", "", text))
    return found[1] if found else None


def in_the_cart(text):
    """("uncart", ...) for "take that out of my cart", and for "remove the golf balls" with a cart up. It goes ahead of closing tabs: "get rid of the first one"."""
    found = look(OUT_OF_A_CART, re.sub(r"[\s,.!?]+$", "", text))
    return found[1] if found else None


def in_the_mail(text):
    """The search in Gmail, for "search for receipts" while you're in it."""
    found = look(IN_YOUR_MAIL, re.sub(r"[\s,.!?]+$", "", text))
    return found[1] if found else None


def mailed(text):
    """The same for "emails from this week" and "who emailed me today?"."""
    found = look(UNREAD_WHEN + EMAILED_WHEN, re.sub(r"[\s,.!?]+$", "", text))
    return found[1] if found else None


def first(text):
    """A plainer sentence for what would be taken for something else, ("do", what to do), or None."""
    return look(FIRST, text)


def instead(text):
    """The same for a sentence that nothing else knows what to do with."""
    return look(INSTEAD, text, anywhere=False)
