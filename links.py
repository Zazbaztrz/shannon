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

    look(youtube_data(source) or {})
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


def sort_out(address, listed):
    """Drops ads and anything risky. Headlines and products are marked as results."""
    found, seen, here = [], set(), host(address)
    google = here == "google.com"
    for link in listed:
        title = re.sub(r"\s+", " ", unescape(" ".join(link["text"]) or link["label"])).strip()
        href = unescape(link["href"]).strip()
        if google and href.startswith("/url?"):
            href = parse_qs(href.partition("?")[2]).get("q", parse_qs(href.partition("?")[2]).get("url", [""]))[0]
        full = urljoin(address, href)
        parts = urlsplit(full)
        if parts.scheme not in ("http", "https") or not title or full.partition("#")[0] == address.partition("#")[0] or full in seen:
            continue
        if link.get("ad") or re.search(r"/aclk\?|googleadservices|doubleclick|/sspa/click|[?&]ad_id=", full) or re.match(r"(?:sponsored|ad)\b", title, re.I):
            continue
        if RISKY_ADDRESS.search(parts.path) or len(title.split()) <= 4 and RISKY.search(title):
            continue
        outside = host(full) != here
        product = bool(PRODUCT.search(parts.path)) and not google
        kind = "result" if (google and link["headline"] and outside) or product or (link["headline"] and not google) else "link"
        seen.add(full)
        found.append(Link(kind, title[:200], full))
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
    return parts.path in ("", "/") or parts.path.split("/")[1] in source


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


def pick(found, said="", number=0, kind="", skip=0):
    """The link you mean, or None. number is 1 for the first one, -1 for the last. skip passes over the ones you said no to."""
    if said.lower().startswith("by "):  # "play the one by Rick Shiels": whose it is, then what it's called
        theirs = [link for link in found if link.by and likeness(said[3:], link.by) >= 0.8]
        if len(theirs) > skip:
            return theirs[skip]
        said = said[3:]
    if said:
        shorts = re.search(r"\b(?:shorts?|reels?)\b", said, re.I)
        ranked = sorted(((likeness(said, link.title) - (0.05 if link.kind == "short" and not shorts else 0), -place, link) for place, link in enumerate(found)), reverse=True)
        return ranked[skip][2] if len(ranked) > skip and ranked[skip][0] >= 0.58 else None
    pool = [link for link in found if link.kind == kind]
    if not pool and kind in ("video", "result", ""):  # "the first one": videos on YouTube, headlines and products elsewhere
        pool = [link for link in found if link.kind == "video"] or [link for link in found if link.kind == "result"]
    if not pool and kind == "link":
        pool = found
    if not pool or not number or number > len(pool):
        return None
    return pool[-1] if number < 0 else pool[number - 1]
