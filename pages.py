"""pages.py: what you can ask for on the page in front of you. "Go to my watch later", "jump to ten thirty", "next page", "show me my drafts", "reject the cookies".

asked(text, front) gives the same kind of answer commands.py does, or None. Nothing here sends, posts, deletes or buys.
"""
import re
from urllib.parse import parse_qs, quote, urlencode, urlsplit

import controls
import links
import tabs
import wording

GO = r"(?:(?:go|take me|get me|head|jump|switch|bring me|hop)(?: back| over)*(?: (?:to|on|in|into|onto))?|open(?: up)?|show me|pull up|bring up|check(?: out)?|let me see|see|visit|view|click(?: on)?|look at|give me)"
MY = r"(?:the |my |your |our )?"
PRESS = r"(?:click(?: on)?|press|hit|tap(?: on)?|open(?: up)?|play|watch|put on|pick|choose|select|go to|start|show me|pull up)"
YOUTUBE = "https://www.youtube.com"
FEEDS = {  # YouTube's own pages
    r"subscriptions?|subs|subscription feed|sub feed|channels i(?:'m| am) subscribed to": "/feed/subscriptions", r"watch later(?: list| playlist| videos)?|(?:the )?videos i saved(?: for later)?|saved videos": "/playlist?list=WL", r"(?:watch |viewing )?history|(?:the )?videos i(?:'ve)? watched": "/feed/history",
    r"liked videos|likes|videos i(?:'ve)? liked": "/playlist?list=LL", r"playlists?": "/feed/playlists", r"library|you (?:tab|page)": "/feed/you", r"shorts(?: feed)?": "/shorts", r"home(?: ?page| screen| feed)?|main page|front page|feed|recommended(?: videos)?|recommendations": "",
}
MAIL = "https://mail.google.com/mail/u/0/"
FOLDERS = {
    r"sent(?: mail| e?-?mails?| messages?| folder| items| box)?|(?:e?-?mails?|messages) i(?:'ve)? sent|outbox": "#sent", r"drafts?(?: folder| e?-?mails?)?|unfinished e?-?mails": "#drafts", r"(?:spam|junk)(?: mail| folder| e?-?mails?)?": "#spam", r"trash(?: folder| can)?|deleted e?-?mails|bin": "#trash",
    r"starred(?: e?-?mails?| mail| messages)?": "#starred", r"unread(?: e?-?mails?| mail| messages| ones)?|new e?-?mails": "#search/is%3Aunread", r"all mail|archived? ?(?:e?-?mails?|mail|folder)?": "#all", r"snoozed(?: e?-?mails?)?": "#snoozed", r"scheduled(?: e?-?mails?)?": "#scheduled",
    r"important(?: e?-?mails?| mail)?": "#imp", r"promotions?(?: tab| e?-?mails?)?": "#category/promotions", r"social(?: tab| e?-?mails?)": "#category/social", r"updates tab": "#category/updates", r"inbox|(?:main |primary )?(?:e?-?mails|mail)": "#inbox",
    r"e?-?mails? with attachments|attachments": "#search/has%3Aattachment", r"(?:today's e?-?mails?|e?-?mails? from today)": "#search/newer_than%3A1d",
}
PAGE_NUMBER = [  # how each site writes "page 2" in the address: which site, the word for it, how many to a page (0 when it just counts pages)
    (re.compile(r"(?:^|\.)google\.\w+$"), "/search", "start", 10), (re.compile(r"(?:^|\.)amazon\.\w+$"), "/s", "page", 0), (re.compile(r"(?:^|\.)walmart\.com$"), "/search", "page", 0), (re.compile(r"(?:^|\.)ebay\.com$"), "/sch", "_pgn", 0),
    (re.compile(r"(?:^|\.)etsy\.com$"), "/search", "page", 0), (re.compile(r"(?:^|\.)bestbuy\.com$"), "/site", "cp", 0), (re.compile(r"(?:^|\.)bing\.com$"), "/search", "first", 10), (re.compile(r"(?:^|\.)indeed\.com$"), "/jobs", "start", 10),
    (re.compile(r"(?:^|\.)homedepot\.com$"), "/s/", "Nao", 24), (re.compile(r"(?:^|\.)target\.com$"), "/s", "Nao", 24), (re.compile(r"(?:^|\.)linkedin\.com$"), "/jobs/search", "start", 25),
]
COUNT = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
NTH = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10, "1st": 1, "2nd": 2, "3rd": 3, "4th": 4, "5th": 5, "6th": 6, "last": -1, "bottom": -1, "top": 1}
THING = r"(?:one|video|clip|result|link|article|story|option|item|headline|song|post)"
LANGUAGES = {"english": "en", "spanish": "es", "french": "fr", "german": "de", "italian": "it", "portuguese": "pt", "chinese": "zh-CN", "japanese": "ja", "korean": "ko", "russian": "ru", "arabic": "ar", "hindi": "hi", "dutch": "nl", "polish": "pl"}


def full(pattern, text):
    return re.fullmatch(pattern, text, re.I)


def host(page):
    return re.sub(r"^www\.", "", urlsplit(page).netloc.lower())


def with_query(address, **new):
    """The same address with something in it changed: with_query(address, t="90s")."""
    parts = urlsplit(address)
    query = {name: values[0] for name, values in parse_qs(parts.query).items()}
    query.update({name: str(value) for name, value in new.items()})
    return parts._replace(query=urlencode(query), fragment="").geturl()


# ---------------------------------------------------------------- YouTube

SMALL_NUMBER = r"(?:\d{1,3}|(?:twenty|thirty|forty|fifty)(?:[\s-](?:one|two|three|four|five|six|seven|eight|nine))?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen)"
A_TIME = re.compile(  # "10:30", "ten thirty", "two minutes", "an hour and five minutes", "minute five"
    rf"(?:the )?(?:(?P<c>\d{{1,2}}:\d\d(?::\d\d)?)|(?:(?P<h>{SMALL_NUMBER}|an?) hours?(?: and)? ?)?(?:(?P<m>{SMALL_NUMBER}|a) ?-?min(?:ute)?s?(?: and)? ?)?(?:(?P<s>{SMALL_NUMBER}) ?-?sec(?:ond)?s?)?|minute (?P<m2>{SMALL_NUMBER})|(?P<m3>{SMALL_NUMBER})[\s:]+(?P<s3>oh (?:one|two|three|four|five|six|seven|eight|nine)|{SMALL_NUMBER}))"
    r"(?: (?:mark|in|into (?:it|the video|this)|point|of (?:it|the video|this)))*", re.I)


def the_time(said):
    """Seconds into the video, or None."""
    match = A_TIME.fullmatch(said.strip())
    if not match:
        return None

    def number(word):
        word = re.sub(r"^oh ", "", (word or "").lower())
        return 1 if word in ("a", "an") else int(controls.number(word.replace("-", " ")) or 0) if word else 0

    if match["c"]:
        total = 0
        for part in match["c"].split(":"):
            total = total * 60 + int(part)
        return total
    if match["m3"]:
        return number(match["m3"]) * 60 + number(match["s3"])
    return (number(match["h"]) * 3600 + number(match["m"] or match["m2"]) * 60 + number(match["s"])) or None


WATCHED = re.compile(r"\b(?:videos?|clips?|tutorials?|highlights?|drills?|lessons?|reviews?|trailers?|episodes?|songs?|music|playlists?|channels?|podcasts?|interviews?|documentar(?:y|ies)|vlogs?|workouts?|reactions?|compilations?|walk ?throughs?|play ?throughs?|live ?streams?|shorts|covers?|remix(?:es)?|full (?:game|movie|round))\b", re.I)


def on_youtube(text, page):
    match = full(rf"{GO} {MY}(?:youtube )?(?P<p>.+?)(?: (?:tab|page|section|feed|list))?(?: on (?:you ?tube|here))?(?: again)?", text)
    if match:
        address = next((there for names, there in FEEDS.items() if full(names, match["p"])), None)
        if address is not None:
            return "url", YOUTUBE + address
    if full(r"(?:play|start|put on|watch) (?:that|this)(?: (?:song|video|one|clip|track|music video|mix|episode|podcast))?", text):
        return ("media", "play") if "/watch" in page or "/shorts/" in page else ("click", ("", 1, "video"))
    if full(r"(?:play|start|watch|run) (?:it|that|this)(?: (?:song|video|one|clip|track|whole thing))? (?:again|over again|one more time|once more|over)(?: from the (?:start|beginning|top))?", text):
        return "video", ("restart", None)
    if full(r"(?:(?:watch|play|put|view|see|show|open|make|go|switch|turn on)(?: (?:this|it|the video|me))*(?: (?:in|into|on|to))*(?: the)? )?(?:theater|theatre|cinema|wide ?screen)(?: (?:mode|view))?(?: on)?", text):
        return "video", ("theater", None)
    if full(rf"(?:go|scroll|take me|jump|get|head|skip|bring me)(?: (?:me|down|right))*(?: to)? {MY}(?:video's )?comments?(?: section)?|(?:show|see|open|view|pull up|let me see)(?: me)? {MY}comments?(?: section)?|what are (?:people|they|the comments) saying", text):
        return "reveal", "comments"
    if full(rf"(?:open|expand|show(?: me)?|read|see|let me see|pull up|click(?: on)?) {MY}(?:full |whole |video's |video )?description(?: box)?|show more|(?:click|press|hit)(?: on)? (?:show )?more", text):
        return "press", ("...more", "button")
    if full(r"(?:turn|switch|toggle)(?: (?:on|off))? (?:the )?auto ?-?play(?: (?:on|off))?|auto ?-?play (?:on|off)|(?:stop|disable|enable|cancel|kill) (?:the )?auto ?-?play(?:ing)?|(?:stop|don't let it) auto ?-?playing", text):
        return "press", ("autoplay", "button")
    match = full(rf"(?:{GO}|play|watch|put on|start) (?:this|that|his|her|their|the)(?: (?:guy|person|girl|lady|dude|man|woman|creator|channel|youtuber|artist|singer|band|group)(?:'s|s)?)?(?: (?:youtube|main|own))? (?:channel(?: page)?|page|profile|(?:other|rest of (?:his|her|their|the)|all(?: of)?(?: (?:his|her|their|the))?|more)(?: of (?:his|her|their))? (?:videos|stuff|content|clips|uploads|work)|(?:latest|newest|most recent|newer|recent|last few|new) (?:videos?|uploads?|stuff|content))|(?:more|other (?:videos|stuff)|everything) (?:from|by) (?:this|that|the same) (?:guy|person|girl|dude|channel|creator|youtuber|artist)|(?:more|see more) (?:from|by|of) (?:him|her|them)|who (?:made|posted|uploaded) this(?: video)?", text)
    if match:
        return "click", ("", 1, "channel")
    match = re.fullmatch(r"(?:[Gg]o to|[Oo]pen|[Pp]ull up|[Tt]ake me to|[Ss]how me|[Cc]heck out|[Ff]ind) [Tt]he (?P<c>[A-Z][\w'&.]*(?: [\w'&.]+){0,3}?)(?: [Yy]ou[Tt]ube)? [Cc]hannel", text.strip(" .?!"))
    if match:  # "go to the Sky Sports channel"
        return "url", YOUTUBE + "/results?" + urlencode({"search_query": match["c"]})
    match = full(r"(?:(?:go|jump|skip|fast[\s-]?forward|take me|move|scrub|seek|get|start(?: it| this| the video)?|play(?: it| this| the video)?|put it|rewind|back)(?: (?:ahead|forward|back|over|up|me))*(?: (?:to|at|from))) (?P<t>.+)", text)
    if match and "/watch" in page:
        seconds = the_time(match["t"])
        if seconds and (re.search(r":|min|sec|hour|\bin\b|mark|point", match["t"], re.I) or len(match["t"].split()) == 2):
            return "url", with_query(page, t=f"{seconds}s")
    match = full(rf"(?:look up|find)(?: (?:me|some|an?|videos? (?:of|on|about)))* (?P<q>(?!(?:the|this|that|my|it|his|her|their|out|if|whether|who|which|what|pictures?|photos?|images?|charts?|graphs?|something else)\b)\S.*)", text)
    if match and len(match["q"].split()) <= 8 and (re.match(r"look up", text, re.I) or WATCHED.search(text) or re.fullmatch(r"[A-Z][\w'.&\-]*(?: (?:[A-Z][\w'.&\-]*|of|the|and))*", match["q"])) and not re.search(r"\b(?:on|in) (?:google|safari|amazon|the (?:web|internet)|maps|spotify|chrome)\b|\btabs?\b|\bnear (?:me|here|by)\b", text, re.I):
        return "url", YOUTUBE + "/results?" + urlencode({"search_query": match["q"]})
    if full(r"(?:dislike|thumbs down|don't like)(?: (?:this|it|that|the video|this video))?|(?:give|hit) (?:it|this|the) ?(?:a )?(?:thumbs down|dislike(?: button)?)", text):
        return "press", ("dislike this video", "button")
    return None


# ---------------------------------------------------------------- Gmail

def in_gmail(text, page):
    """Its folders from anywhere, once you say "mail". Its buttons only while you're in it. Sending and deleting stay yours."""
    there = host(page) == "mail.google.com"
    match = full(rf"(?:{GO}|(?:i (?:need|want) to (?:see|check)|check on|what's in|do i have any|any)) {MY}(?:gmail )?(?P<p>.+?)(?: (?:in|on|from) (?:my )?(?:gmail|e?-?mail|inbox))?(?: again)?", text)
    if match and (there or re.search(r"e-?mail|gmail|\bmail\b|inbox", text, re.I)):
        folder = next((there_ for names, there_ in FOLDERS.items() if full(names, match["p"])), None)
        if folder and (there or folder != "#inbox"):
            return "url", MAIL + folder
    if not there:
        return None
    if full(r"(?:go |get |take me )?back(?: to)?(?: (?:the|my))? (?:inbox|list|e-?mails)|(?:close|exit|leave|get out of) (?:this|the) (?:e-?mail|message)", text):
        return "url", MAIL + "#inbox"
    says = full(r"(?:reply|respond|write back|email back|answer)(?: (?:back|to (?:this|that|it|him|her|them|(?:this|the|that) (?:e-?mail|message|one))))*[\s,:]+(?:(?:and|with|by)[\s,]+)*(?:(?:saying|say|that says|tell (?:him|her|them)|telling (?:him|her|them)|write|type)[\s,:]+)*(?:that (?=(?:i|we|it|he|she|they|the|my)\b))?(?P<q>(?!(?:all|to|everyone|everybody|button|please|now)\b)\S.*)", text)
    if says:  # opens the reply and writes it. Sending is yours
        return "steps", [("press", ("reply", "button")), ("type", says["q"][:1].upper() + says["q"][1:])]
    if full(r"(?:reply|respond|write back)(?: (?:back|to (?:this|that|it|him|her|them|(?:this|the|that) (?:e-?mail|message|one))))*|(?:hit|click|press)(?: on)? reply", text):
        return "press", ("reply", "button")
    if full(r"(?:reply|respond)(?: to)? (?:all|everyone|everybody)(?: (?:on|to) (?:this|it|that))?|(?:hit|click|press)(?: on)? reply all", text):
        return "press", ("reply all", "button")
    if full(r"forward(?: (?:this|that|it|(?:this|the|that) (?:e-?mail|message)))?(?: to (?:someone|somebody|him|her|them))?", text):
        return "press", ("forward", "button")
    if full(r"archive(?: (?:this|that|it|(?:this|the|that) (?:e-?mail|message|one)))?", text):
        return "press", ("archive", "button")
    match = full(r"mark(?: (?:this|that|it|(?:this|the|that) (?:e-?mail|message|one)))?(?: as)? (?P<w>unread|read|important|not important)", text)
    if match:
        return "press", (f"mark as {match['w'].lower()}", "button")
    if full(r"(?:attach|add|upload|include)(?: me)? (?:a |an |the |this |some |my )?(?:file|attachment|document|doc|pdf|picture|photo|image|resume|something)s?(?: (?:to (?:it|this|the e-?mail)|here))?|attach something", text):
        return "press", ("attach files", "button")  # your files come up, and you pick
    if full(r"snooze(?: (?:this|that|it|(?:this|the|that) (?:e-?mail|message|one)))?", text):
        return "press", ("snooze", "button")
    if full(r"(?:(?:go|skip|move)(?: on)? to )?(?:the )?(?:next|older) (?:e-?mail|message|one)|(?:open|show me|read) the next (?:e-?mail|message|one)", text):
        return "press", ("older", "button")
    if full(r"(?:(?:go|skip|move)(?: back)? to )?(?:the )?(?:previous|last|newer) (?:e-?mail|message|one)|(?:open|show me) the (?:previous|last) (?:e-?mail|message|one)", text):
        return "press", ("newer", "button")
    if full(r"(?:check for|get|any) new (?:e-?mails?|mail|messages)|(?:refresh|reload|update) (?:my |the )?(?:inbox|e-?mails?|mail)", text):
        return "browser", "reload"
    if full(r"(?:delete|trash|throw away|get rid of|remove|erase)(?: (?:this|that|it|(?:this|the|that|these|all) (?:\w+ )?(?:e-?mails?|messages?|ones?)))", text):
        return "refuse", "Deleting mail is yours to do. The trash can is at the top of the message."
    if full(r"(?:compose|write|start|new|draft|send|create|make)(?: me)?(?: (?:a|an|another|new))* (?:e-?mail|message)(?: to (?:someone|somebody))?|compose", text):
        return "url", "https://mail.google.com/mail/?view=cm&fs=1&tf=1"
    return None


# ---------------------------------------------------------------- any page

def another_page(page, move=0, number=0):
    """The address of the next page of results, or a page you number. None for a site whose addresses don't say."""
    parts = urlsplit(page)
    for name, path, word, each in PAGE_NUMBER:
        if name.search(parts.netloc.lower()) and parts.path.startswith(path) and not (word == "start" and "udm=2" in parts.query):
            now = int(re.sub(r"\D", "", parse_qs(parts.query).get(word, ["0"])[0]) or 0)
            at = (now // each + 1 if each else now or 1) if not number else number - move
            wanted = at + move
            if wanted < 1:
                return None
            return with_query(page, **{word: (wanted - 1) * each + (1 if word == "first" else 0) if each else wanted})
    return None


RESULTS = (  # the tabs above Google's results, and how they look in the address
    (r"(?:images?|pictures?|photos?|pics)", {"udm": "2"}), (r"news", {"tbm": "nws"}), (r"videos?", {"udm": "7"}), (r"(?:shopping|products?)", {"udm": "28"}), (r"(?:all|web|every|normal|regular)", {}))
ONLY = rf"(?:(?:{GO}|just|only|now|only show(?: me)?|just show(?: me)?|filter (?:it )?(?:to|by|for)|limit it to|narrow it (?:down )?to|give me) )*"
SINCE = {"hour": "h", "24 hours": "d", "twenty four hours": "d", "day": "d", "today": "d", "week": "w", "month": "m", "year": "y"}


def on_google(text, page):
    """The tabs above the results, how recent they are, and the map, for the search that's up."""
    parts = urlsplit(page)
    now = parse_qs(parts.query)
    if not re.search(r"(?:^|\.)google\.\w+$", parts.netloc.lower()) or parts.path != "/search" or not now.get("q"):
        return None
    query, search = now["q"][0], lambda more: ("url", "https://www.google.com/search?" + urlencode({"q": query, **more}))
    for words, kind in RESULTS:
        match = full(rf"(?P<o>{ONLY})(?:the |some |its |their )?{words}(?P<k>(?: (?:results?|tab|section|search|only|instead|of (?:it|that|this|them)))*)", text)
        if match and not (words == "news" and re.search(r"\b(?:show|see|give|check|pull|open|bring)\b", match["o"], re.I) and not re.search(r"\b(?:just|only)\b", match["o"], re.I) and not match["k"]) and (kind or match["k"]):  # "show me the news" is the news
            return search(kind)
    if full(r"(?:(?:show|see|put|find|open|view|pull)(?: me)?(?: up)? )?(?:(?:it|this|that|them|these|those) )?(?:on|in) (?:the |a |google )?maps?|(?:(?:go to|open|show me|let me see|see|view|pull up|bring up) )?(?:the )?maps?(?: results| view)?", text):
        return "url", "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": query})
    still_open = full(rf"(?:(?:{ONLY}|(?:show|give|find)(?: me)? |(?:which|what)(?: (?:ones?|places|of (?:these|them|those)))?(?:'s| is| are|'re) |(?:are |is )?any(?: of (?:these|them|those))? )(?:the |any )?)?(?:(?:ones?|places|those|spots)(?: (?:that|which))?(?: is| are|'s|'re)? )?(?:still )?open(?P<w>(?: (?:right now|now|today|tonight|late|24 hours|at the moment|currently))+)", text)
    still_open = still_open or full(rf"(?:(?:which|what)(?: (?:ones?|places|of (?:these|them|those)))(?:'s| is| are|'re)|(?:are |is )?any(?: of (?:these|them|those)| ones?| places)?|{ONLY}(?:the )?(?:ones?|places)(?: that are| that's)?) (?:still )?open(?P<w>)", text)
    if still_open and not re.search(r"\bopen\b", query, re.I) and re.search(rf"\bnear\b|\bnearby\b|\baround here\b|\b{wording.SPOTS}\b|\b(?:food|pizza|stores?|shops?|lunch|dinner|breakfast|brunch|coffee)\b", query, re.I):
        return "url", "https://www.google.com/search?" + urlencode({"q": f"{query} open{re.sub(' (?:right now|at the moment|currently)', ' now', still_open['w'] or ' now', flags=re.I)}"})
    if full(r"(?:(?:just|only|show(?: me)?|give me|find(?: me)?|i want|what about|how about|got|is there|are there) )*(?:the |some |any)?(?:thing |something |anything )?(?:(?:more|most) recent|newer|recent|up to date|more up to date)(?: (?:ones?|results?|stuff|things?|articles?|stories))?(?: (?:only|please))?", text):
        return search({**{key: now[key][0] for key in ("udm", "tbm") if key in now}, "tbs": "qdr:m"})  # the past month
    recent = full(rf"{ONLY}(?:(?:the |some )?(?:results?|things|stuff|ones|articles|stories|anything) )?(?:from |in |within |for )?(?:(?:the |this )?(?:last |past )?(?P<t>{'|'.join(SINCE)}))(?: only)?", text)
    if recent and re.search(r"\b(?:last|past|this|today|only|just|from)\b", text, re.I):
        return search({**{key: now[key][0] for key in ("udm", "tbm") if key in now}, "tbs": f"qdr:{SINCE[recent['t'].lower()]}"})
    return None


SEVERAL = re.compile(
    rf"(?:(?:can|could|would) you |please |just |go ahead and )*(?:open(?: up)?|pull up|bring up|click(?: on)?|launch|show me) (?:up )?(?:the )?(?:first|top) (?P<n>\d{{1,2}}|{'|'.join(COUNT)}|eleven|twelve|fifteen|twenty|couple(?: of)?|few)"
    r"(?: (?:of (?:these|those|them|the) ?)?(?P<k>(?:search )?results?|links?|videos?|articles?|stories|headlines|products?|items?|sites|web ?sites|pages|ones))?(?: (?:in|on|as) (?:(?:new|separate|different|their own|other|some) )?tabs?| (?:all )?at (?:once|the same time)| for me| here| there| on (?:here|(?:this|the) page)| please)*", re.I)
YOURS_THERE = {  # your own pages on a store's site
    "amazon.com": {"orders": "/gp/css/order-history", "lists": "/hz/wishlist/ls", "again": "/gp/buyagain", "deals": "/deals", "account": "/gp/css/homepage.html"}, "walmart.com": {"orders": "/orders", "lists": "/lists", "account": "/account", "deals": "/shop/deals"},
    "target.com": {"orders": "/orders", "account": "/account"}, "ebay.com": {"orders": "/mye/myebay/purchase", "lists": "/mye/myebay/watchlist", "deals": "/deals"}, "bestbuy.com": {"orders": "/purchasehistory/purchases"},
}
OF_YOURS = {
    "orders": rf"(?:{GO} )?{MY}(?:(?:recent|past|last|old|latest) )?(?:STORE )?(?:orders?(?: (?:history|page|status|list))?|purchases|purchase history|deliver(?:y|ies))|(?:where(?:'s| is| are)|track|check on|find) {MY}(?:STORE )?(?:orders?|packages?|stuff|deliver(?:y|ies))(?: at)?|(?:return|send back) (?:something|an item|my order)|(?:start|make) a return",
    "lists": rf"(?:{GO} )?{MY}(?:STORE )?(?:wish ?lists?|lists|saved items|watch ?list)", "again": rf"(?:{GO} )?(?:the )?(?:STORE )?buy (?:it )?again(?: page)?", "deals": rf"(?:{GO} )?(?:the |any |some )?(?:STORE )?(?:(?:today's|daily|lightning|current) )?deals(?: (?:page|of the day|today))?|(?:{GO} )?(?:the )?deals? of the day",
    "account": rf"(?:{GO} )?{MY}(?:STORE )?account(?: (?:page|settings))?",
}


def of_yours(text, page):
    """"Go to my orders" on Amazon, or "go to my Amazon wish list" from anywhere."""
    for site, own in YOURS_THERE.items():
        store = site.partition(".")[0].replace("bestbuy", "best buy")
        here, named = host(page).endswith(site), re.search(rf"\b{store}(?:'s)?\b", text, re.I)
        if here or named:
            for which, address in own.items():
                if full(OF_YOURS[which].replace("STORE", rf"{store}(?:'s)?"), re.sub(rf"\s+(?:on|at|from) {store}$", "", text, flags=re.I)) and (here or named):
                    return "url", f"https://www.{site}{address}"
    return None


NEXT = ("next page", "next", "next \u2192", "next \u00bb", "next \u203a", "older posts", "older", "\u203a", "\u00bb", "go to next page")


def anywhere(text, page):
    several = SEVERAL.fullmatch(text)
    if several and several["n"].lower() not in ("one", "1") and (several["k"] or not re.search(r"\bpull up|show me\b", text, re.I) or re.search(r"\btabs?\b", text, re.I)):
        many = several["n"].lower()
        kind = {"video": "video", "link": "link"}.get(re.sub(r"s$", "", (several["k"] or "").lower()), "result" if several["k"] and several["k"].lower() != "ones" else "")
        return "click each", (min(6, COUNT.get(many) or (int(many) if many.isdigit() else 2 if many.startswith("couple") else 3 if many == "few" else 6)), kind)
    said = full(r"(?:(?:let me|i want to|i wanna|can you|can i) )?(?:read|see|look at|check(?: out)?|go through)(?: me)? (?:the |some |some of the |its |their )?(?:customer |product |user )?(?P<w>reviews?|comments?|ratings)", text)
    if said:
        return "reveal", said["w"].lower()
    match = full(rf"(?:{GO} )?(?:the )?(?P<w>next|previous|last|following|prior) page(?: of (?:the )?(?:results|search|this|items|products|videos))?|(?:{GO} )?(?:the )?(?P<w2>next|previous) (?:results?|set|batch|10|ten)", text) or full(rf"(?:{GO} )?page (?:number )?(?P<n>\d{{1,2}}|{'|'.join(COUNT)})(?: of (?:the )?(?:results|search))?", text) or full(rf"(?:(?:{GO}|take me to) )?(?:the )?(?P<n>{'|'.join(name for name in NTH if NTH[name] > 0)}) page(?: of (?:the )?(?:results|search))?", text)
    if match:
        found = match.groupdict()
        said_as = (found.get("n") or "").lower()
        number = COUNT.get(said_as) or NTH.get(said_as) or int(said_as or 0)
        back = re.match(r"previous|last|prior", found.get("w") or found.get("w2") or "", re.I)
        there = another_page(page, -1 if back else 1 if not number else 0, number)
        if there:
            return "url", there
        if number and number > 1:
            return "click", (str(number), 0, "")
        if "docs.google.com/" in page and not number:  # a document's pages are one long page here
            return "scroll", ("up" if back else "down", 1)
        if not number and not back and not found.get("w2") and page.startswith("http"):
            return "press any", (*NEXT, "<next tab>")
    if full(r"(?:turn|flip) (?:the |to the next )?page|(?:go )?(?:on )?to the page after(?: this)?", text):
        return "press any", (*NEXT, "<down>")
    if full(r"(?:(?:show|give|get|let me see|see|load|pull up)(?: me)? )?(?:some )?more(?: (?:results?|of (?:them|these|those)|articles|stories|posts|items|products|listings|comments|reviews|jobs))?(?: please)?|(?:click|press|hit)(?: on)? (?:show|load|see|view) more", text) and re.match(r"show|load|see|click|press|hit|give|get|let|pull", text, re.I):
        return "press any", (*(("load more", "show more") if re.search(r"\bload\b", text, re.I) else ("show more", "load more")), "see more", "view more", "more results", "show more results", "load more results", "read more", "<down>")
    after = full(rf"(?:{GO} )?(?:the )?next (?P<w>article|story|post|chapter|lesson)(?: please)?", text)
    if after:
        return "press any", (f"next {after['w'].lower()}", "next post" if after["w"].lower() in ("article", "story") else "continue", "next", "next \u2192", "<down>")
    if full(rf"{GO} (?:the |this |that |their |its |this site's |the site's )?(?:site's |website's )?(?:home ?page|main page|front page|landing page|homepage)(?: (?:of|on|for) (?:this|the|that) (?:site|website|page))?|(?:click|press|hit)(?: on)? (?:the )?(?:site )?logo", text):
        parts = urlsplit(page)
        return "url", f"{parts.scheme}://{parts.netloc}/"
    if full(r"(?:accept|allow|agree to|okay|ok|say yes to)(?: (?:the|all|all the|their|these|those|this))? (?:cookies?(?: (?:thing|banner|pop ?-?up|notice|policy))?|cookie (?:thing|banner|pop ?-?up|notice))", text):
        return "press any", ("accept all cookies", "accept all", "accept cookies", "allow all cookies", "allow all", "i accept", "accept", "i agree", "agree", "got it", "ok")
    if full(r"(?:reject|decline|deny|refuse|say no to|no|don't (?:accept|allow)|turn down|block)(?: (?:the|all|all the|their|these|those|this|to))* (?:cookies?(?: (?:thing|banner|pop ?-?up|notice))?|cookie (?:thing|banner|pop ?-?up|notice))", text):
        return "press any", ("reject all cookies", "reject all", "decline all", "reject cookies", "necessary cookies only", "only necessary", "use necessary cookies only", "necessary only", "reject", "decline", "deny", "disagree", "continue without accepting")
    if full(r"(?:close|get rid of|dismiss|exit|x out(?: of)?|kill|hide|remove|get|make|clear|shut)(?: out)?(?: of)? (?:this|that|the|these|those)(?: (?:annoying|stupid|dumb|damn|little|big|whole))*(?: (?:pop ?-?ups?|box|banner|window that (?:just )?popped up|thing that (?:just )?popped up|dialog(?: box)?|overlay|modal|newsletter(?: thing| pop ?-?up| box)?|sign ?up (?:thing|box|pop ?-?up)|survey|chat (?:box|bubble|window)|message that popped up))(?: (?:out of (?:the|my) way|go away|off(?: (?:the|my) screen)?|away))?", text):
        return "press any", ("close", "close dialog", "dismiss", "no thanks", "no, thanks", "not now", "maybe later", "skip", "close this dialog", "close modal", "continue without", "x", "<escape>")
    if full(r"(?:close|get rid of|hide|x out(?: of)?|remove|exit|kill|shut) (?:this|that|the|these|those)(?: \w+)? (?:ads?|adverts?|advertisements?|commercials?)(?: (?:away|off))?", text) and not host(page).endswith("youtube.com"):
        return "press any", ("close ad", "close advertisement", "close this ad", "hide ad", "close", "dismiss", "x")
    if full(r"(?:save|bookmark|keep) (?:this|the|that) (?:article|story|post|link)", text):
        return "browser", "reading list"
    if full(r"(?:search(?: for)?|look(?: up| for)?|find|watch|show me|pull up)(?: me)? (?:something|anything) (?:else|different|new)|(?:do |try )?(?:another|a different|a new) search|search again", text):
        return "answer", ("say", "Say what to look for, like \u201csearch for putting drills\u201d.")
    if full(r"(?:save|bookmark|keep|put) (?:this|it|that|(?:this|the|that) (?:page|article|story|post|link))(?: (?:for later|to read later|for (?:tonight|tomorrow|the weekend)|away for later|aside))|(?:i'll |let me |i want to )?read (?:this|it|that|(?:this|the) (?:article|page|story)) (?:later|tonight|tomorrow)|save for later", text) and not re.search(r"cart|checkout|basket", page, re.I):
        return "browser", "reading list"
    if full(r"(?:add|put|throw|toss) (?:this|it|that|one|(?:this|the) (?:one|item|product))(?: of (?:these|those|them))? (?:to|in|into) (?:my |the )?(?:shopping )?(?:cart|bag|basket)", text) and links.PRODUCT.search(urlsplit(page).path):
        return "press", (f"add to {'bag' if re.search(r'nike|apple|sephora|ulta|nordstrom|macys|gap', host(page)) else 'cart'}", "button")
    match = full(rf"(?:translate|put|turn|read|show|give|get)(?: me)? (?:this|the|that)(?: (?:whole|entire))? (?:page|site|website|article|story|post)(?: (?:to|into|in) (?P<l>{'|'.join(LANGUAGES)}))?", text)
    if match and (re.match(r"translate", text, re.I) or match["l"]):
        return "url", "https://translate.google.com/translate?" + urlencode({"sl": "auto", "tl": LANGUAGES.get((match["l"] or "english").lower(), "en"), "u": page})
    match = full(rf"{PRESS} (?:me )?(?:the |that )?(?P<n>{'|'.join(NTH)})(?: {THING})?(?: (?:down|from the top|on the (?:list|page|screen|left|right)|in the list|up top|there|here|you see|on here|one down))+(?: from the top)?", text)
    if match:
        kind = "video" if host(page).endswith("youtube.com") else "result"
        return "click", ("", NTH[match["n"].lower()], kind)
    match = full(rf"{PRESS} (?:on )?(?:the |that )?(?:{THING}|channel|playlist|page|button|tab)(?: (?:that(?:'s| is| was)?|which(?: is| was)?|it))?(?: (?:titled|called|named|labeled|says|say|saying|said|about|with|where|by|from(?= (?-i:[A-Z]))|reads|talks? about|talking about|title|starts? with|in the title|the (?:words?|title|name)|name))+ (?P<q>\S.*?)(?: (?:in it|in the title|on it))?", text)
    if match and not re.match(r"(?:go to|open|show me|pull up|start) (?:the |that )?(?:tab|page|channel|playlist)\b", text, re.I) and not re.match(r"(?:the )?(?:left|right|top|bottom|side|screen|page|list)\b|(?:it|this|that|them|me|here|there)$", match["q"], re.I):
        by = re.search(rf"\b{THING}(?: (?:that(?:'s| is)?|which is))? (?:by|from) ", text, re.I) and host(page).endswith("youtube.com")
        return "click", (("by " if by else "") + match["q"].strip(" ,.?!\"'"), 0, "")
    return None


NOT_A_PART = re.compile(  # places and things that aren't a link on the page
    r"\b(?:tab|tabs|window|app|chart|charts|graph|gym|store|bank|bathroom|beach|movies|doctor|dentist|airport|office|moon|mall|park|market|next|previous|last|first|second|third|other|one|top|bottom|end|beginning|start|back|cursor|desktop|dock|finder|folder|file|files|downloads|trash|screen|"
    r"computer|mac|volume|brightness|mute|sleep|bed|point|part where|house|kitchen|club|bar|restaurant|airport|code|report|reports|spread ?sheets?|sheets?|docs?|documents?|deck|slides?|presentation|e?-?mails?|memo|draft|pdf|resume|invoice|contract|clients?|project|script|readme|repo|plan|error|errors|bug|bugs|data|table|answer|list|difference|example|examples|idea|ideas|steps|math|work|conversation|transcript|recording|meeting|hospital|library|lake|pool|post office|grocery|time|minutes?|hours?|hourly|daily|weekly|monthly|yearly|weather|date|news|notes?|calendar|messages?|settings|wifi|clipboard|numbers|keyboard)\b", re.I)


WATCH_LATER = r"(?:(?:open|show me|show|pull up|bring up|go to|take me to|play|check)(?: up)? )?(?:my |the )?(?:youtube )?watch later(?: list| playlist| videos)?(?: (?:on|in) youtube)?"


ON_A_SITE = re.compile(  # what sites really have in their menus, so "show me the scores" is enough
    r"(?:(?:live|full|latest|current|today's|top|new|pga|lpga|nfl|nba|mlb|nhl|ncaa|college|fantasy|power|world|us|local|the) )*(?:leader ?boards?|scores?|score ?boards?|standings|schedules?|fixtures|rankings?|rosters?|stats|brackets?|odds|injur(?:y|ies)(?: report)?|depth charts?|box scores?|menu|pricing|careers?|job openings|openings|contact(?: us)?|about(?: us)?|blog|"
    r"documentation|locations|store locator|rooms|amenities|tickets|gallery|podcasts?|clearance|new arrivals|best sellers|gift cards?|syllabus|assignments?|grades|quizzes|modules|announcements|discussions?|sign ?up|log ?in|help center)", re.I)


def a_part(text, front):
    """"Go to the leaderboard" on ESPN, "pull up the careers page": a link on the page, when nothing else fits. Asked last."""
    page = front.get("page") or ""
    if not page.startswith("http") or controls.CLAUDE_APP.search(front.get("app") or "") or host(page) in ("google.com", "tradingview.com", "youtube.com", "mail.google.com", "docs.google.com"):
        return None
    match = full(rf"(?:(?:go|take me|get me|jump|head|bring me)(?: back| over| down)* to|open(?: up)?|pull up|bring up|show me|let me see|check(?: out)?) (?:the|their|its|this site's) (?P<w>(?:[\w&'+\-]+ ){{0,3}}?[\w&'+\-]+?)(?P<k> (?:page|section|part|heading|chapter|paragraph|table|tab|menu|link))?(?: (?:on|of|in) (?:this|the|here)(?: (?:page|site|article|website))?| here)?", text)
    if not match or NOT_A_PART.search(match["w"]) and not ON_A_SITE.fullmatch(match["w"]) or re.match(r"show|let|check", text, re.I) and not match["k"] and not ON_A_SITE.fullmatch(match["w"]) and not full(r"(?:customer )?(?:reviews?|comments?|description|specs|details|ingredients|references|faqs?|table of contents)", match["w"]):
        return None
    if re.search(r"section|part|heading|chapter|paragraph|table", match["k"] or "", re.I) or full(r"(?:customer )?(?:reviews?|comments?|descriptions?|specs|specifications|details|ingredients|directions|instructions|references|footnotes|questions|q ?& ?a|faqs?|summary|conclusion|introduction|abstract|bibliography|sources|table of contents|contents)", match["w"]):
        return "reveal", match["w"].lower()
    return "part", match["w"].lower()


def asked(text, front):
    """What to do for something about the page in front of you, or None."""
    page = front.get("page") or ""
    text = text.strip(" ,.?!")
    if full(WATCH_LATER, text):
        return "url", YOUTUBE + "/playlist?list=WL"
    if controls.CLAUDE_APP.search(front.get("app") or "") or not text or len(text.split()) > 18:
        return None
    if host(page) == "mail.google.com" or not host(page).endswith("youtube.com") and re.search(r"mail|inbox", text, re.I):
        found = in_gmail(text, page)
        if found:
            return found
    found = of_yours(text, page)
    if found:
        return found
    if not page.startswith("http"):
        return None
    found = on_google(text, page)
    if found:
        return found
    if host(page).endswith("youtube.com"):
        found = on_youtube(text, page)
        if found:
            return found
    return anywhere(text, page)


# ---------------------------------------------------------------- doing it

def press_any(names):
    """The first of these that's really on the page. "<escape>", "<down>" and "<next tab>" are what's left when there's no button for it."""
    import mac
    import screen

    for name in names:
        if name == "<escape>":
            mac.press("escape")
            mac.tell("I pressed Escape.")
            return True
        if name == "<down>":
            return mac.scroll(("down", 1))
        if name == "<next tab>":
            import safari

            return safari.switch_tab("next", [], None)
        pressed = screen.press((name, "button"), quiet=True)
        if pressed is not None:
            return pressed
    mac.tell("I don't see a button for that here. Say \"show numbers\" to number everything.")
    return False


def go_to_part(name):
    """Follows the link with this name. If the page hasn't got one, looks for it on the same site with Google."""
    import buttons
    import mac
    import safari
    import screen

    tab = safari.front_tab()
    if not tab or not tab["address"].startswith("http") or links.hands_off(tab["address"]):
        mac.tell("I don't press things on trading or banking sites. That one's yours." if tab else "Open the page in Safari first.")
        return False
    if buttons.risky(name, "Safari", tab["address"]):
        mac.tell(f"\"{name}\" is yours to press.")
        return False
    open_already = next((one for one in safari.read_tabs() or [] if not one["current"] and re.search(rf"(?<!\w){re.escape(name)}(?!\w)", one["title"], re.I)), None)
    if open_already and safari.go_to(open_already):
        mac.tell(f"Switched to {tabs.called(open_already['address'], open_already['title'])[0]}")
        safari.VISITED.append(open_already["address"])
        return True
    there = [link for link in safari.read_page(tab) if len(link.title.split()) <= len(name.split()) + 3]  # a menu's words are short. "The leaderboard" isn't a headline with it in the middle
    choice = links.pick(there, name)
    if choice and not links.hands_off(choice.address) and safari.go_to(tab, choice.address):
        mac.tell(f"Opening {choice.title[:60]}")
        safari.TRAIL.append((tab["address"], choice.address))
        return True
    pressed = screen.press((name, ""), quiet=True)
    if pressed is not None:
        return pressed
    mac.tell("I don't see that on this page, so here's what Google finds on the site.")
    return safari.open_page("https://www.google.com/search?" + urlencode({"q": f"site:{host(tab['address'])} {name}"}))


DOES = {"press any": press_any, "part": go_to_part}
