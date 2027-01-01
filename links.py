"""What's on the page in front of you, so "click the first video" can go to its address.

Shannon doesn't press buttons or fill anything in. It reads the links already on the page and opens one,
the same as if you'd followed the link. It stays off trading, banking and payment sites completely.
"""

import json
import re
from collections import namedtuple
from difflib import SequenceMatcher
from html import unescape
from html.parser import HTMLParser
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

import sounds

Link = namedtuple("Link", "kind title address by", defaults=("",))  # by: whose video it is, when the page says

HANDS_OFF = re.compile(  # sites where a wrong click could cost you money
    r"(?:^|\.)(?:tradingview|schwab|thinkorswim|topstep\w*|tradovate|ninjatrader|fidelity|vanguard|robinhood|webull|etrade|tastytrade|tastyworks|interactivebrokers|ibkr|coinbase|kraken|binance|gemini|"
    r"paypal|venmo|cash\.app|zellepay|stripe|chase|bankofamerica|wellsfargo|citi|citibank|capitalone|usbank|pnc|truist|discover|americanexpress|ally|sofi|navyfederal)\.\w+$|bank|creditunion|brokerage", re.I)
RISKY = re.compile(  # a short link with one of these in it does something, so you press it yourself
    r"\b(?:buy|sell|trade|check ?out|place (?:your )?order|order now|pay|purchase|add to (?:cart|bag|basket)|subscribe|unsubscribe|delete|remove|deactivate|cancel|log ?out|sign ?out|transfer|withdraw|deposit|confirm|send|submit|donate|upgrade|renew|install|download|accept|agree|follow|unfollow|like|post|publish|report|block)\b", re.I)
RISKY_ADDRESS = re.compile(r"/(?:log-?out|sign-?out|check-?out|cart/add|add-to-cart|buy|purchase|unsubscribe|delete|remove|cancel|payment)s?(?:[/?.#]|$)", re.I)
PRODUCT = re.compile(r"/(?:dp|gp/product|ip|itm|listing|pd|p|products?|item|prod|shop/product)/[\w\-%.]+", re.I)


STORY = re.compile(r"/20\d\d[/-]\d{1,2}[/-]|/(?:story|stories|articles?|news|videos?)/.*\w-\w+-\w+-\w|/\w+(?:-\w+){4,}(?:\.\w+)?/?$", re.I)  # what a headline's address looks like
DATED = re.compile(r"/20\d\d[/-]\d{1,2}[/-]|/(?:articles?|story|stories)/\S*\w|/id/\d{5,}|[-_/]\d{6,}(?:\.\w+)?/?$", re.I)
A_SHELF = re.compile(r"/(?:b|c|s|cat|category|categories|browse|collections?|dept|departments?|search|tags?|topics?|filters?)/", re.I)
NOT_A_STORY = re.compile(r"terms|privacy|polic(?:y|ies)|cookies?|careers?|advertis|accessib|contact|subscri|newsletter|sign-?(?:in|up)|log-?in|about-us|help-?cent|copyright", re.I)


def a_story(title, parts):
    """True for a headline that isn't marked as one: CNBC's front page is made of plain links."""
    return len(title.split()) >= 4 and bool(STORY.search(parts.path)) and not NOT_A_STORY.search(parts.path) and not A_SHELF.search(parts.path)


def host(address):
    return re.sub(r"^www\.", "", urlsplit(address).netloc.lower())


def hands_off(address):
    return bool(HANDS_OFF.search(host(address)))


# ---------------------------------------------------------------- reading the page


def words_of(part):
    """YouTube writes text three different ways."""
    if not isinstance(part, dict):
        return ""
    return part.get("simpleText") or part.get("content") or "".join(run.get("text", "") for run in part.get("runs", []) if isinstance(run, dict))


def deep(part, *keys):
    for key in keys:
        part = part.get(key) if isinstance(part, dict) else None
    return part


def youtube_data(source):
    start = re.search(r"\bytInitialData\s*=\s*(?=\{)", source)
    if not start:
        return None
    try:
        return json.JSONDecoder().raw_decode(source, start.end())[0]
    except ValueError:
        return None


def youtube(source):
    """Videos, Shorts and channels in the order you see them. Ads are left out."""
    return listed_in(youtube_data(source) or {})


AGE = re.compile(r"(?P<n>\d+) ?(?P<u>second|minute|hour|day|week|month|year|mo|[smhdwy])(?![a-rt-z])", re.I)  # "5 hours ago", and "5h ago" since 2026
MINUTES = {"second": 0.02, "minute": 1, "hour": 60, "day": 1440, "week": 10080, "month": 43200, "year": 525600, "s": 0.02, "m": 1, "h": 60, "d": 1440, "w": 10080, "mo": 43200, "y": 525600}


def age(part):
    """How many minutes ago a video went up, when the page says."""
    said = AGE.search(words_of(part.get("publishedTimeText")))
    return int(said["n"]) * MINUTES[said["u"].lower()] if said else float("inf")


def newest(source):
    """The newest video from the channel you searched for. YouTube lists a few right under it, as "Latest from ..."."""
    waiting, shelf = [youtube_data(source) or {}], None
    while waiting and shelf is None:
        part = waiting.pop()
        for key, value in part.items() if isinstance(part, dict) else enumerate(part):
            if key == "shelfRenderer" and isinstance(value, dict) and re.match("latest from ", words_of(value.get("title")), re.I):
                shelf = value
            elif isinstance(value, (dict, list)):
                waiting.append(value)
    videos, waiting = [], [shelf or {}]
    while waiting:
        part = waiting.pop(0)
        for key, value in part.items() if isinstance(part, dict) else enumerate(part):
            if key == "videoRenderer" and isinstance(value, dict):
                videos.append(value)
            elif isinstance(value, (dict, list)):
                waiting.append(value)
    return next(iter(listed_in({"videoRenderer": min(videos, key=age)})), None) if videos else None


def listed_in(data):
    found, base = [], "https://www.youtube.com"

    def add(kind, title, address, by=""):
        if address and title and address not in {link.address for link in found}:
            found.append(Link(kind, title.strip(), address if address.startswith("http") else base + address, by.strip()))

    def look(part):
        if isinstance(part, list):
            for piece in part:
                look(piece)
            return
        if not isinstance(part, dict):
            return
        for key, value in part.items():
            if re.match(r"(?:adSlot|promoted|searchPyv|inFeedAd|displayAd)\w*Renderer$", key):
                continue
            if key in ("videoRenderer", "gridVideoRenderer", "compactVideoRenderer", "playlistVideoRenderer") and isinstance(value, dict) and value.get("videoId"):
                add("video", words_of(value.get("title")), f"/watch?v={value['videoId']}", next((words_of(value.get(key)) for key in ("ownerText", "longBylineText", "shortBylineText") if value.get(key)), ""))
            elif key == "lockupViewModel" and isinstance(value, dict) and value.get("contentId"):
                title = words_of(deep(value, "metadata", "lockupMetadataViewModel", "title"))
                if "VIDEO" in str(value.get("contentType")):
                    rows = deep(value, "metadata", "lockupMetadataViewModel", "metadata", "contentMetadataViewModel", "metadataRows") or [{}]
                    add("video", title, f"/watch?v={value['contentId']}", words_of(deep((deep(rows[0], "metadataParts") or [{}])[0], "text")))
                elif re.search("PLAYLIST|ALBUM|PODCAST", str(value.get("contentType"))):
                    add("playlist", title, f"/playlist?list={value['contentId']}")
            elif key == "shortsLockupViewModel" and isinstance(value, dict):
                add("short", words_of(deep(value, "overlayMetadata", "primaryText")) or str(value.get("accessibilityText") or ""),
                    deep(value, "onTap", "innertubeCommand", "commandMetadata", "webCommandMetadata", "url"))
            elif key == "channelRenderer" and isinstance(value, dict):
                add("channel", words_of(value.get("title")), deep(value, "navigationEndpoint", "commandMetadata", "webCommandMetadata", "url") or f"/channel/{value.get('channelId')}")
            elif key == "videoOwnerRenderer" and isinstance(value, dict):  # whose video you're watching
                add("channel", words_of(value.get("title")), deep(value, "navigationEndpoint", "commandMetadata", "webCommandMetadata", "url"))
            else:
                look(value)

    look(data)
    return found


class Anchors(HTMLParser):
    """Collects each link with its words, and whether it's a headline."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.open, self.skip, self.heading, self.ad = [], None, 0, 0, 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div" and (self.ad or attrs.get("id") in ("tads", "tadsb", "bottomads") or "data-text-ad" in attrs):
            self.ad += 1  # how deep inside an ad this is
        if tag in ("script", "style", "noscript", "template", "svg"):
            self.skip += 1
        elif tag == "a" and attrs.get("href"):
            self.close_link()
            self.open = {"href": attrs["href"], "text": [], "label": attrs.get("aria-label") or attrs.get("title") or "", "headline": self.heading > 0, "ad": self.ad > 0 or any(re.search(r"/aclk\?|googleadservices", value or "") for value in attrs.values())}
        elif tag in ("h1", "h2", "h3", "h4"):
            self.heading += 1
            if self.open:
                self.open["headline"] = True
        elif tag == "img" and self.open and attrs.get("alt"):
            self.open["label"] = self.open["label"] or attrs["alt"]
        elif self.open and attrs.get("role") == "heading":
            self.open["headline"] = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "template", "svg"):
            self.skip = max(0, self.skip - 1)
        elif tag == "div":
            self.ad = max(0, self.ad - 1)
        elif tag == "a":
            self.close_link()
        elif tag in ("h1", "h2", "h3", "h4"):
            self.heading = max(0, self.heading - 1)

    def handle_data(self, data):
        if self.open and not self.skip and data.strip():
            self.open["text"].append(data.strip())

    def close_link(self):
        if self.open:
            self.links.append(self.open)
            self.open = None


def anchors(address, source):
    """Every ordinary link on any other site, in page order."""
    reader = Anchors()
    try:
        reader.feed(source)
        reader.close()
    except Exception:  # broken pages still have some links worth keeping
        pass
    reader.close_link()
    return sort_out(address, reader.links)


def in_view(address, seen):
    """The same, from the links you can see right now: (what it says, address, True for a headline)."""
    if not host(address).endswith("youtube.com"):
        return sort_out(address, [{"href": to, "text": [title], "label": "", "headline": headline} for title, to, headline in seen])
    names = {}
    for title, to, _ in seen:
        parts = urlsplit(to)
        query, first = parse_qs(parts.query), parts.path.strip("/").split("/")[0]
        if not host(to).endswith("youtube.com"):
            continue
        kind = "video" if first == "watch" and query.get("v") else "short" if first == "shorts" and "/" in parts.path.strip("/") else "playlist" if first == "playlist" else "channel" if first.startswith("@") or first in ("channel", "c", "user") else ""
        clean = f"https://www.youtube.com/watch?v={query['v'][0]}" if kind == "video" else f"https://www.youtube.com{parts.path}" + (f"?list={query['list'][0]}" if kind == "playlist" and query.get("list") else "")
        if kind and clean.partition("&")[0] != address.partition("&")[0]:
            title = re.sub(r"\s+", " ", title).strip()
            kept = names.setdefault((kind, clean), "")
            if len(tokens(re.sub(r"\b\d+(?::\d+)+\b|\bnow playing\b", "", title, flags=re.I))) > len(tokens(kept)):  # the picture's link only says how long it is
                names[kind, clean] = title
    return [Link(kind, title[:200], to) for (kind, to), title in names.items() if title]


NOT_ITS_NAME = re.compile(r"^(?:rating|rated)\b|\bout of 5\b|\bstars?\b.*\breviews?\b|^[(\[]?[\d,.:]+[)\]]?$|^\$|^(?:now|was|from|save|sale|current price)\b.*\$|^\W*[\d,]+ (?:ratings?|reviews?)\W*$", re.I)


def worth(title):
    """How good a name that is. "(886)" and "4.4 out of 5 stars" are links too, and they aren't what it's called."""
    return 0 if NOT_ITS_NAME.search(title) else len(tokens(title))


def sort_out(address, listed):
    """Drops ads and anything risky. Headlines and products are marked as results. Two links to one thing (its picture and its name) are one."""
    found, at, here = [], {}, host(address)
    google = here == "google.com"
    for link in listed:
        title = re.sub(r"\s+", " ", unescape(" ".join(link["text"]) or link["label"])).strip()
        title = re.sub(r"\s*\(?opens? in (?:a )?new (?:window|tab)\b.*$", "", title, flags=re.I)
        href = unescape(link["href"]).strip()
        if google and href.startswith("/url?"):
            href = parse_qs(href.partition("?")[2]).get("q", parse_qs(href.partition("?")[2]).get("url", [""]))[0]
        full = urljoin(address, href)
        parts = urlsplit(full)
        if parts.scheme not in ("http", "https") or not title or full.partition("#")[0] == address.partition("#")[0]:
            continue
        if link.get("ad") or re.search(r"/aclk\?|googleadservices|doubleclick|/sspa/click|[?&]ad_id=", full) or re.match(r"(?:sponsored|ad)\b|shop on ebay$", title, re.I):
            continue
        if RISKY_ADDRESS.search(parts.path) or len(title.split()) <= 4 and RISKY.search(title):
            continue
        product = PRODUCT.search(parts.path) if not google else None
        place = google and parts.path.startswith("/maps/place/")
        kind = "result" if (google and link["headline"] and host(full) != here) or product or place or not google and (link["headline"] or a_story(title, parts)) else "link"
        most = 500 if place else 200  # a place has its hours and what people say in there too
        same = product[0].lower() if product else full  # a product's picture, its name, "(886)" reviews and its price go to different spots on one page
        if same not in at:
            at[same] = len(found)
            found.append(Link(kind, title[:most], full))
        elif worth(title) > worth(found[at[same]].title):
            was = found[at[same]]
            found[at[same]] = Link("result" if "result" in (kind, was.kind) else kind, title[:most], full)
    stories = {link.address for link in found if link.kind == "result" and DATED.search(urlsplit(link.address).path)}
    if not google and len(stories) >= 3:  # a news site: its menus are made of headlines too, but the stories have a date or a number in the address
        found = [link if link.address in stories or link.kind != "result" or PRODUCT.search(urlsplit(link.address).path) else link._replace(kind="link") for link in found]
    return found


def on_page(address, source):
    return youtube(source) if host(address).endswith("youtube.com") else anchors(address, source)


def up_to_date(address, source):
    """False when you moved around inside YouTube, so the page we can read isn't the one you're looking at."""
    if not host(address).endswith("youtube.com"):
        return bool(source.strip())
    parts = urlsplit(address)
    query = parse_qs(parts.query)
    if parts.path == "/results":
        said = {unquote(q.replace("+", " ")).lower() for q in re.findall(r"/results\?search_query=([^\"&\\]+)", source)}
        wanted = (query.get("search_query") or query.get("q") or [""])[0].lower()
        # YouTube fixes spelling ("alex warden" becomes "alex warren"), so close is good enough
        return any(SequenceMatcher(None, wanted, query).ratio() >= 0.6 for query in said) or not said and bool(youtube(source))
    if parts.path == "/watch":
        return f'"videoId":"{(query.get("v") or ["?"])[0]}"' in source.replace(" ", "")[:4_000_000]
    if parts.path.startswith("/@") or parts.path.startswith(("/channel/", "/c/", "/user/")):  # Home, Videos and Shorts are all the same page to Safari
        up = tab_up(youtube_data(source) or {}).lower()
        here = parts.path.rstrip("/").lower()
        if up:
            return here == up or here == re.sub(r"/featured$", "", up)
    return parts.path in ("", "/") or parts.path.split("/")[1] in source


def tab_up(data):
    """The address of the tab a channel's page is on."""
    waiting = [data]
    while waiting:
        part = waiting.pop()
        for key, value in part.items() if isinstance(part, dict) else enumerate(part):
            if key == "tabRenderer" and isinstance(value, dict) and value.get("selected"):
                return (deep(value, "endpoint", "commandMetadata", "webCommandMetadata", "url") or "").rstrip("/")
            if isinstance(value, (dict, list)):
                waiting.append(value)
    return ""


# ---------------------------------------------------------------- choosing one

SMALL = set("the a an of for and or to in on at by with from my me it this that is one video videos link page button song clip please".split())


def tokens(text):
    return re.findall(r"[a-z0-9]+", re.sub(r"['’]", "", text.lower()))


def same_word(a, b):
    if a == b:
        return True
    if min(len(a), len(b)) < 4:
        return False
    if SequenceMatcher(None, a, b).ratio() >= 0.8:
        return True
    x, y = sounds.sounds(a), sounds.sounds(b)
    return bool(x and y) and sounds.distance(x, y, 99) <= 0.2 * max(len(x), len(y))


SHORT = {"avenue": "ave", "street": "st", "road": "rd", "drive": "dr", "highway": "hwy", "boulevard": "blvd", "lane": "ln", "court": "ct", "parkway": "pkwy", "place": "pl", "circle": "cir", "square": "sq", "north": "n", "south": "s", "east": "e", "west": "w"}


def in_short(text):
    """The words of an address the way a map writes them: "Oak Avenue" -> ["oak", "ave"]."""
    return [SHORT.get(word, word) for word in re.findall(r"[a-z0-9]+", text.lower())]


def is_from(name, link):
    """True when that's whose page it is: "Golf Digest" and golfdigest.com."""
    name = re.sub(r"^the|[^a-z0-9]", "", name.lower())
    return len(name) >= 4 and link.kind != "link" and name in re.sub(r"[^a-z0-9]", "", host(link.address))


def likeness(said, title):
    """How much of what you said is in this title, from 0 to 1. Misheard names still count."""
    title_words = tokens(title)
    wanted = [w for w in tokens(said) if w not in SMALL] or tokens(said)
    if not wanted or not title_words:
        return 0
    hits = sum(any(same_word(w, t) for t in title_words) for w in wanted)
    extras = [w for w in tokens(said) if w in SMALL and w in title_words]  # "official video" beats "official audio"
    unsaid = sum(not any(same_word(t, w) for w in tokens(said)) for t in title_words)
    return hits / len(wanted) + 0.02 * len(extras) - 0.004 * min(unsaid, 20)


GOES_WITH = set(  # what turns up when you put the cheapest first: things for what you searched for, and not the thing
    "stretcher holder rack case cover bag clip hook hanger keeper dryer display stand strap box storage organizer cleaner cleaning brush replacement adapter charger cable cord mount bracket protector sleeve sticker decal poster keychain ornament refill part "
    "kit tape insert insole lace spike screw tool tip cushion pad shelf tray wipe spray polish patch label tag skin shell lanyard carabiner marker repair accessory accessories headcover bundle".split())
NOT_THE_THING = set("under over below above less more than dollar dollars prime only with and for the a an of in cheap cheapest best rated new used size".split())


def one_word(word):
    return re.sub(r"(?<=\w{3})(?:ies$)", "y", word) if word.endswith("ies") else re.sub(r"(?<=(?:sh|ch|ss)|.x)es$", "", word) if re.search(r"(?:sh|ch|ss|x)es$", word) else re.sub(r"(?<=\w{2}[^s])s$", "", word)


def itself(found, query):
    """The first result that is what was searched for: golf gloves, and not a rack for them. The first of all when none is."""
    pool = [link for link in found if link.kind == "result"]
    words = [one_word(word) for word in re.findall(r"[a-z]+", query.lower()) if word not in NOT_THE_THING]

    def is_one(link):
        title = [one_word(word) for word in re.findall(r"[a-z]+", link.title.lower())]
        before_for = title[: title.index("for")] if "for" in title[1:] else title  # "laces for running shoes" are laces
        return bool(words) and words[-1] in before_for and sum(word in title for word in words) * 2 > len(words) and not (GOES_WITH & set(before_for[:12])) - set(words)
    return next((link for link in pool if is_one(link)), pool[0] if pool else None)


def pick(found, said="", number=0, kind="", skip=0):
    """The link you mean, or None. number is 1 for the first one, -1 for the last. skip passes over the ones you said no to."""
    best = re.fullmatch(r"best (rated|reviewed|cheapest|priciest|open|latest)", said)
    if best:  # "the one with the best reviews", on a map
        import spots

        return spots.pick([link for link in found if "/maps/place/" in link.address], best[1])
    if said.startswith("itself "):  # "open the cheapest one"
        return itself(found, said[7:])
    if said.lower().startswith("by "):  # "play the one by Rick Shiels": whose it is, then what it's called
        theirs = [link for link in found if link.by and likeness(said[3:], link.by) >= 0.8]
        if len(theirs) > skip:
            return theirs[skip]
        said = said[3:]
    if said.lower().startswith("from "):  # "the one from Golf Digest"
        theirs = [link for link in found if is_from(said[5:], link)]
        if len(theirs) > skip:
            return theirs[skip]
        said = said[5:]
    if said:
        mapped = any("/maps/place/" in link.address for link in found)  # "the one on Oak Avenue"
        said, called = (" ".join(in_short(said)), lambda link: " ".join(in_short(link.title))) if mapped else (said, lambda link: link.title)
        shorts = re.search(r"\b(?:shorts?|reels?)\b", said, re.I)
        ranked = sorted(((likeness(said, called(link)) - (0.05 if link.kind == "short" and not shorts else 0), -place, link) for place, link in enumerate(found)), reverse=True)
        if len(ranked) > skip and ranked[skip][0] >= 0.58:
            return ranked[skip][2]
        theirs = [link for link in found if is_from(said, link)]  # "the Reddit one"
        return theirs[skip] if len(theirs) > skip else None
    pool = [link for link in found if link.kind == kind and kind != "link"]
    if not pool and kind in ("video", "result", "link", ""):  # "the first one": videos on YouTube, headlines and products elsewhere. On Google the first link is the first result, not "Accessibility help"
        pool = [link for link in found if link.kind == "video"] or [link for link in found if link.kind == "result"]
    if not pool and kind == "link":
        pool = found
    if not pool or not number or number > len(pool):
        return None
    return pool[-1] if number < 0 else pool[number - 1]


def place_of(found, choice):
    """Which one that was, counted from 1 among the results. 0 when it isn't one."""
    pool = [link.address for link in found if link.kind == choice.kind]
    return pool.index(choice.address) + 1 if choice.kind != "link" and choice.address in pool else 0
