"""What "this" and "that" point at: the words you've highlighted, the page you're on, or the last thing you looked up.

    "Look this up", "Google that"                     searches for the words you've highlighted
    "Find this on Amazon", "play this on Spotify"     the same, on that site. Nothing highlighted? Then it's what the page is called
    "Pull up a chart of this"                         the company you've highlighted, or the one the page is about

parse(text) -> ("this one", (what to do, which site, what you said)), None when it isn't one of these, or False when it's one for Claude.
do(what) does it, and is False when there's nothing to go by. Then voice.py gives what you said to Claude, who may know what "this" is
from the chat.
"""

import re
import time

import controls
import spotify
from hud import tell

A_THING = r"(?:words?|phrase|term|name|sentence|text|selection|song|track|video|clip|product|item|company|business|stock|ticker|place|restaurant|book|movie|film|show|series|article|headline|story|title|person|guy|player|team|one|thing|stuff|brand|quote|topic|question|address|city|school|artist|album|car|recipe|website|site)"
THIS = (rf"(?:(?:this|that|these|those)(?: (?:same |whole |exact )?{A_THING}s?)?|it|them|him|her|(?:the |that |this |my )?(?:highlighted|selected) (?:{A_THING}|part|bit)s?|the (?:selection|highlight)"
        r"|what(?:ever)? i(?:'ve| have|'m| am)?(?: just)? (?:selected|highlighted|highlighting)|what(?:'s| is) (?:selected|highlighted))")
ASKING = r"(?:(?:(?:can|could|would|will) you|please|just|now|okay|ok|yo|hey|go ahead and|let's|i (?:want|need) (?:you )?to|help me)[\s,]+)*"
AFTER = r"(?: (?:for me|please|real quick|quick|right now|now|too|as well|online|on the (?:web|internet)|on safari|in safari|in a new tab))*"
THE_WEB = re.compile(r"(?:google|the web|the internet|safari|online)", re.I)
GET_IT = r"(?:find|get|look for|look(?: up)?|search(?: up)?(?: for)?|pull(?: up)?|bring(?: up)?|show me|open|watch|play|buy|order|shop for|check|see|listen to|queue(?: up)?|price|google|stream|hear)"
CHART = re.compile(
    rf"{ASKING}(?:(?:pull(?: me)? up|bring(?: me)? up|show me|open(?: up)?|give me|get me|let me see|see|look at|go to|get|throw up) )?"
    rf"(?:(?:a |the |its |their )?(?:chart|graph) (?:of|for|on) {THIS}|(?:this|that|its|their)(?: (?:company|business|stock)'?s?)? (?:chart|graph|stock|stock chart|stock price|ticker))|{ASKING}(?:chart|graph) {THIS}"
    rf"|{ASKING}(?:look up|search(?: up| for)?|google|check(?: out)?|price) (?:this|that) (?:stock|ticker)", re.I)
MEANS = re.compile(
    rf"{ASKING}(?:define {THIS}|what(?:'s| is) the (?:definition|meaning) of {THIS}|what does (?:this|that) (?:word|term|phrase) mean|look {THIS} up in (?:the|a|my) dictionary|look up {THIS} in (?:the|a|my) dictionary|give me the definition(?: of {THIS})?)", re.I)
A_LINK = re.compile(rf"{ASKING}(?:open(?: up)?|go to|follow|visit|pull up|load) (?:this|that|the)(?: highlighted| selected)? (?:link|url|web address)(?: (?:here|right here|i(?:'ve)? (?:highlighted|selected)))?", re.I)
TOO_LONG = 160  # more than this is something to read, not something to search for


def full(pattern, text):
    return re.fullmatch(pattern, text, re.I)


def parse(text):
    """("this one", ("search", "amazon", what you said)) for "find this on Amazon"."""
    import commands

    said = text
    text = re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!")
    if len(text.split()) > 14:
        return None
    in_claude = bool(controls.CLAUDE_APP.search(controls.FRONT["app"]))
    for how, asks in (("chart", CHART), ("define", MEANS), ("open", A_LINK)):
        if re.fullmatch(f"(?:{asks.pattern}){AFTER}", text, re.I):
            return False if in_claude and how == "define" else ("this one", (how, "", said))
    there = full(rf"{ASKING}(?:(?:go|get|hop|head|jump)(?: over)? (?:to|on|onto)|open(?: up)?|pull up|use) (?P<s>{commands.SITE_NAMES})(?:,? (?:and|then|and then) (?:then )?(?:look(?: up)?(?: for)?|search(?: up)?(?: for)?|find|pull up|get|buy|play|watch|google|check(?: for)?)| for| to (?:find|look up|search for|get|buy|play|watch)) {THIS}(?: up)?{AFTER}", text)
    if there:  # "go to YouTube and look this up"
        return "this one", ("search", "" if THE_WEB.fullmatch(there["s"]) else there["s"].lower(), said)
    match = full(rf"{ASKING}(?P<v>{GET_IT}) (?P<w>{THIS})(?: up)?(?P<o>(?: again)?(?: (?:on|in|at|from|with|using) (?:the )?(?P<s>{commands.SITE_NAMES}|google|web|internet))?){AFTER}", text)
    if not match:
        return None
    verb, site = match["v"].lower(), (match["s"] or "").lower()
    if site and not THE_WEB.fullmatch(site) and site not in ("web", "internet"):
        return "this one", ("search", site, said)
    if not (verb == "google" or verb.startswith("search") or verb.startswith("look") and re.search(r"\bup\b|\bfor\b", text) or site):
        return None  # "open this", "play that" and "get it" have their own meanings
    if in_claude and verb != "google" and not site and not re.search(r"\b(?:highlight\w*|select\w*|online|web|internet)\b", text, re.I):
        return False  # "look that up", said to Claude, is for Claude
    return "this one", ("search", "", said)


def called(title):
    """What a page is about, without the site's name around it: "Nvidia shares rise - CNBC" is "Nvidia shares rise"."""
    title = re.sub(r"^\(\d+\+?\)\s*|^(?:Amazon|Walmart|eBay|Etsy)(?:\.com)?\s*:\s*", "", title.strip(), flags=re.I)
    for _ in range(3):
        shorter = re.sub(r"\s+[-|\u2013\u2014:\u00b7\u2022]\s+[^-|\u2013\u2014\u00b7\u2022]{2,32}$|\s*:\s+(?:Target|Amazon\.com|Walmart\.com|eBay|Books|Everything Else|[A-Z][\w &]{2,24})$", "", title).strip()
        if shorter == title or len(shorter) < 3:
            break
        title = shorter
    if len(title) > 90:  # a shop's whole description
        title = re.split(r"[,(|]\s| - ", title[:120])[0][:90]
    return title.strip(" -|:,")


def last_looked_up(within=600):
    """The words of the last search you made, if that wasn't long ago."""
    import commands

    for when, address in reversed(commands.OPENED):
        if time.time() - when > within:
            return ""
        words = commands.search_words(("url", address))
        if words:
            return words
    return ""


def company_in(words):
    """The ticker of the company named in "Nvidia shares rise as AI demand grows". None if there isn't one."""
    import commands
    import stocks

    whole = commands.one_market(words) if len(words.split()) <= 4 else None
    if whole:
        return whole
    ticker = re.search(r"\((?:NYSE|NASDAQ|Nasdaq|AMEX|OTC)?[:\s]*([A-Z]{1,5}(?:\.[A-Z])?)\)", words)  # "NVIDIA Corporation (NVDA)"
    if ticker and commands.one_market(ticker[1]):
        return commands.one_market(ticker[1])
    said = re.findall(r"[\w&'.\-]+", words.replace("\u2019", "'"))[:24]
    for start in range(len(said)):
        for size in (3, 2, 1):
            part = said[start : start + size]
            name = re.sub(r"'s$|\.$", "", " ".join(part))
            if len(part) == size and all(word[:1].isupper() or word[:1].isdigit() or word in ("of", "and", "&") for word in part) and not all(commands.norm(word) in commands.EVERYDAY for word in part):
                symbol = commands.one_market(name)
                if symbol and stocks.shares(symbol):
                    return symbol
    return None


def words_for(how, site, said):
    """(the words "this" stands for, whether they came from what you're looking at)."""
    import commands
    import companies
    import mac
    import stocks

    place = mac.front()
    closed = mac.private(place)  # nothing is read on a trading or banking page
    picked = "" if closed else " ".join(mac.selection().split())
    if picked and len(picked) <= TOO_LONG:
        return picked, True
    if picked:
        return "", False  # a whole paragraph is for Claude
    if controls.CLAUDE_APP.search(place["app"]):
        return "", False  # and so is anything about the chat
    page = place["page"] if place["page"].startswith("http") and not closed else ""
    searched = commands.search_words(("url", page)) if page else ""
    if searched:
        return searched, True
    if re.search(r"\b(?:it|that|them|those|him|her)\b", said, re.I) and last_looked_up():
        return last_looked_up(), False
    if page and re.sub(r"^https?://[^/]+/?", "", page) and not re.search(r"\b(?:highlight|select)", said, re.I):
        if "youtube.com" in page or "youtu.be" in page:  # "Alex Warren - Ordinary (Official Video) - YouTube": the song is after the dash
            title = re.sub(r"^\(\d+\+?\)\s*|\s+-\s+YouTube$", "", place["title"].strip())
            return re.sub(r"\s*[(\[][^)\]]*\b(?:official|video|audio|lyrics?|visuali[sz]er|hd|4k|remastered|live)\b[^)\]]*[)\]]", "", title, flags=re.I).strip() if site in commands.MUSIC_SITES else title, True
        return called(place["title"]), True
    here = stocks.in_front(place)
    if here and how == "search":  # on a chart, "this" is what it's a chart of
        return f"{companies.name_of(here.split(':')[-1]) or here.split(':')[-1]} stock", True
    return "", False


def a_link():
    """Opens the web address you've highlighted."""
    import mac
    import safari

    address = "" if mac.private(mac.front()) else mac.selection().strip()
    if not re.fullmatch(r"(?:https?://)?(?:[\w\-]+\.)+[a-z]{2,}(?::\d+)?(?:/\S*)?", address, re.I):
        return False
    return safari.open_page(address if address.lower().startswith("http") else f"https://{address}", new_tab=True)


def do(what):
    """Looks it up. False when there's nothing highlighted, no page that says, and no search to go by."""
    import commands
    import safari
    import stocks

    how, site, said = what
    if how == "chart":
        import mac

        place = mac.front()
        here = stocks.in_front({"app": place["app"], "page": place["page"], "title": place["title"]})
        words, _ = words_for(how, site, said)
        symbol = words and not (here and commands.search_words(("url", place["page"]))) and company_in(words) or here
        if not symbol:
            return False
        if symbol == here and place["page"].startswith(commands.CHART_PAGE):
            tell(f"That's the one you're on: {here.split(':')[-1]}.")
            return True
        page = commands.chart_url(symbol, None)
        commands.remember(("url", page))
        return safari.open_page(page)
    if how == "open":
        return a_link()
    words, from_here = words_for(how, site, said)
    if how == "define":
        import mac

        return bool(words) and from_here and len(words.split()) <= 3 and mac.define(words.strip(" ,.;:?!\"'\u201c\u201d()"))
    if not words:
        return False
    if site == "spotify" and re.search(r"\b(?:play|listen|hear|put|queue|stream)\b", said, re.I) and spotify.have():
        commands.remember(("spotify", ("play", words, False)))
        return spotify.do(("play", words, False))
    page = commands.search_site(site, words) if site else commands.search_site("google", words) if "google" in commands.SITE_SEARCH else "https://www.google.com/search?q=" + commands.quote_plus(words)
    commands.remember(("url", page))
    tell(f"Looking up \u201c{words[:70]}\u201d")
    return safari.open_page(page, new_tab=from_here)  # what you're reading stays where it is
