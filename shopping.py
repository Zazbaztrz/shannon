"""Shopping by voice: stores, restaurants, products, and the many ways people ask for them.

How it works: find a store's name anywhere in the sentence, then read the words around it.
"find a drill at Lowe's", "does Lowe's have drills", "Lowe's, look up drills" all mean the same thing.

Shannon only ever opens a page. "Buy" and "order" never purchase anything, and anything that
sounds like a trade ("buy 100 shares") is left alone. The names live in shop_names.py.
"""

import re
import unicodedata
from functools import lru_cache
from urllib.parse import parse_qs, quote, quote_plus, unquote, unquote_plus, urlencode, urlsplit

import shop_names as known
import sounds
from outings import CITIES, FOR_ASSISTANT

STORES, RESTAURANTS, PLACES, ORDINARY = known.STORES, known.RESTAURANTS, known.PLACES, known.ORDINARY
NAMES = {**{n: n for n in STORES}, **known.SAME_STORE}
FOOD_NAMES = {**{n: n for n in RESTAURANTS}, **known.SAME_RESTAURANT}


# ---------------------------------------------------------------- text helpers


def plain(text):
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower().replace("&", " and ")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9$.% ]+", " ", re.sub(r"['’]", "", text))).strip(" .")


def squeeze(text):
    """"Wal-Mart", "wal mart" and "Walmart" all become "walmart"."""
    return re.sub(r"[^a-z0-9]", "", plain(text))


def any_of(*choices):
    return "(?:" + "|".join(choices) + ")"


# ---------------------------------------------------------------- addresses


def home(site):
    return f"https://www.{site}" if site.split("/")[0].count(".") == 1 else f"https://{site}"


def base_for(store):
    site, address = STORES[store]
    return address or f"https://www.google.com/search?q=site%3A{site.replace('/', '%2F')}+"


def store_url(store, query):
    base = base_for(store)
    return base + (quote(query) if base.endswith("/") else quote_plus(query))


def google_shopping(query):
    return "https://www.google.com/search?" + urlencode({"q": query, "udm": "28"})


def google(query):
    return "https://www.google.com/search?" + urlencode({"q": query})


def maps(query):
    return "https://www.google.com/maps/search/?" + urlencode({"api": "1", "query": query})


BY = re.compile(r"(?P<p>(?!(?:the|a|an|my)\b[^ ]*$).+?),? (?:(?:by|on|via|using|taking) (?:the |a |public )?(?P<m>train|rail|bus|subway|metro|transit|public transport(?:ation)?|transportation|car|bike|bicycle|foot)|(?P<m2>walking|driving|biking|cycling))", re.I)


A_CITY_TOO = ("columbia",)  # also the name of a lot of stores


def town(place):
    """"Columbia" -> "city of Columbia". On its own, Google Maps only offers the stores called that."""
    return f"city of {place[:1].upper()}{place[1:]}" if place.lower() in A_CITY_TOO else place


HOME = re.compile(r"(?:my|our) (?:house|place|apartment|home|condo|crib|own place)|back home", re.I)


def directions(place, way=""):
    place = re.sub(r" (?:from|near) (?:here|me)$", "", place, flags=re.I)
    place = "home" if HOME.fullmatch(place.strip()) else place  # Google Maps knows that word, once you've told it where that is
    by = BY.fullmatch(place)  # "to Charlotte by train"
    way = way.lower() or (by["m"] or by["m2"]).lower() if way or by else ""
    way = "walking" if way in ("foot", "walking", "walk", "run") else "bicycling" if way.startswith(("bik", "bicy", "cycl")) else "driving" if way in ("car", "driving", "drive") else "transit" if way else ""
    return "https://www.google.com/maps/dir/?" + urlencode({"api": "1", "destination": town(by["p"] if by else place), **({"travelmode": way} if way else {})})


# The best-known names can also be used by the "go to X" rules in commands.py.
FAMOUS = known.FAMOUS
SITES = {n: home(STORES[s][0]) for n, s in NAMES.items() if s in FAMOUS and n not in ORDINARY}
SITES.update({n: home(RESTAURANTS[r]) for n, r in FOOD_NAMES.items() if r in FAMOUS and n not in ORDINARY})
SITE_SEARCH = {n: base_for(s) for n, s in NAMES.items() if s in FAMOUS and n not in ORDINARY}

CARTS = {  # "go to my Walmart cart"
    "walmart": "https://www.walmart.com/cart", "target": "https://www.target.com/cart", "amazon": "https://www.amazon.com/gp/cart/view.html", "best buy": "https://www.bestbuy.com/cart",
    "ebay": "https://cart.ebay.com", "etsy": "https://www.etsy.com/cart", "nike": "https://www.nike.com/cart", "home depot": "https://www.homedepot.com/mycart/home", "lowes": "https://www.lowes.com/cart",
    "apple store": "https://www.apple.com/shop/bag", "costco": "https://www.costco.com/CheckoutCartDisplayView", "harris teeter": "https://www.harristeeter.com/cart", "kroger": "https://www.kroger.com/cart",
}
ORDERS = {  # "show me my Amazon orders"
    "amazon": "https://www.amazon.com/gp/css/order-history", "walmart": "https://www.walmart.com/orders", "target": "https://www.target.com/orders", "ebay": "https://www.ebay.com/mye/myebay/purchase",
    "etsy": "https://www.etsy.com/your/purchases", "apple store": "https://www.apple.com/shop/order/list",
}
WEEKLY_AD = {"publix": "https://www.publix.com/savings/weekly-ad"}
SORTS = {  # what each store adds to its address to put the results in order
    "amazon": {"cheap": "&s=price-asc-rank", "dear": "&s=price-desc-rank", "rated": "&s=review-rank", "new": "&s=date-desc-rank", "popular": "&s=exact-aware-popularity-rank"},
    "walmart": {"cheap": "&sort=price_low", "dear": "&sort=price_high", "rated": "&sort=rating_high", "new": "&sort=new", "popular": "&sort=best_seller"},
    "target": {"cheap": "&sortBy=PriceLow", "dear": "&sortBy=PriceHigh", "rated": "&sortBy=RatingHigh", "new": "&sortBy=newest", "popular": "&sortBy=bestselling"},
    "ebay": {"cheap": "&_sop=15", "dear": "&_sop=16", "new": "&_sop=10"},
    "etsy": {"cheap": "&order=price_asc", "dear": "&order=price_desc", "rated": "&order=highest_reviews", "new": "&order=date_desc"},
}
SORT_WORDS = {"cheap": "cheapest", "dear": "high end", "rated": "best rated", "new": "newest", "popular": "best selling"}

# ---------------------------------------------------------------- finding names

KNOWN = {}  # "walmart" -> ("walmart", "store", True); the last part is False for everyday words like "target"
for _kind, _table in (("store", NAMES), ("food", FOOD_NAMES), ("place", {n: n for n in PLACES})):
    for _name, _meant in _table.items():
        KNOWN.setdefault(squeeze(_name), (_meant, _kind, _name not in ORDINARY))
for _heard, (_meant, _kind, _sure) in known.HEARD.items():  # learned by listening to hundreds of voices
    KNOWN.setdefault(squeeze(_heard), (_meant, _kind, _sure))
NUMERALS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10", "first": "1st", "second": "2nd", "third": "3rd", "fourth": "4th", "fifth": "5th", "twenty four": "24", "twenty one": "21", "ninety nine": "99"}
for _name in [n for t in (NAMES, FOOD_NAMES, PLACES) for n in t]:  # "Six Flags" may be written "6 Flags", and "24 Hour Fitness" spelled out
    _words = " ".join(NUMERALS.get(w, w) for w in _name.split())
    _spelled = " ".join({v: k for k, v in NUMERALS.items()}.get(w, w) for w in _name.split())
    for _other in {_words, _spelled} - {_name}:
        KNOWN.setdefault(squeeze(_other), KNOWN[squeeze(_name)])
LONGEST = 6
WORD = re.compile(r"[A-Za-z0-9$\x80-\uffff](?:[\w'’.\-]*[\w'’])?")
S, E, P = "\x01", "\x02", "\x03"  # stand in for a store, a restaurant and any other place
MARK = {"store": S, "food": E, "place": P}


class Mention:
    """A known name somewhere in the sentence."""

    def __init__(self, start, end, name, kind, sure):
        self.start, self.end, self.kind, self.sure = start, end, kind, sure
        self.names = [name]

    def __repr__(self):
        return f"{self.names}{self.kind}{'' if self.sure else '?'}"


def mentions(text):
    """Every store, restaurant or place named in the text. Longer names win: "Apple Store", not "Apple"."""
    words = [(m.group(), m.start(), m.end()) for m in WORD.finditer(text)]
    taken, found = set(), []
    for size, clear_first in ((n, first) for n in range(min(LONGEST, len(words)), 0, -1) for first in (True, False)):
        for i in range(len(words) - size + 1):  # clear names first, so "at Home Depot" isn't the store called At Home
            if any(k in taken for k in range(i, i + size)):
                continue
            chunk = text[words[i][1]:words[i + size - 1][2]]
            if size > 1 and re.search(r"[,;:!?]", chunk):
                continue
            key = squeeze(chunk)
            entry = KNOWN.get(key) or ((len(key) > 4 or re.search(r"['’]s$", chunk)) and key.endswith("s") and not a_real_place(chunk) and KNOWN.get(key[:-1])) or None  # the Hamptons isn't Hampton Inn
            if not entry or clear_first and not entry[2]:
                continue
            name, kind, sure = entry
            before = words[i - 1][0].lower() if i else ""
            if words[i][0].lower() in ("at", "on", "in") and size < len(words) and before not in ("at", "from", "to", "on", "open", "search", "check", "visit", "try", "shop", "browse", "called"):
                continue  # "deals on running shoes" and "work at home" aren't the stores On Running and At Home
            if size > 1 and key in known.SPLIT:
                sure = False  # "good will" is only Goodwill after "at" or "from"
            if not sure and words[i][0][:1].isupper() and i > 0:
                sure = None  # "at Target": the capital letter helps, but it's not proof
            taken.update(range(i, i + size))
            found.append(Mention(words[i][1], words[i + size - 1][2], name, kind, sure))
    return sorted(found, key=lambda m: m.start)


JOINED = re.compile(r"^(?:\s*,\s*|\s+)(?:(?:and|or|versus|vs\.?|then|and then|and also|plus)\b\s*|(?<=, ))(?:(?:at|on|from|in|to|with|against)\s+)?(?:the )?$", re.I)
CORRECTED = re.compile(r"^[\s,.\-]*(?:no,? )?(?:i mean|i meant|no,? wait|wait,? no|wait|actually|make that|or rather|scratch that|sorry|no|not that|my bad)[\s,.]*(?:(?:at|on|from|in|to|check|search)\s+)?(?:the )?$", re.I)


def grouped(text, found):
    """"Walmart and Target" becomes one mention with two names; "Walmart, I mean Target" becomes Target."""
    groups = []
    for mention in found:
        if groups and groups[-1].kind == mention.kind and mention.kind in ("store", "food"):
            between = text[groups[-1].end:mention.start]
            last = groups[-1]
            if CORRECTED.match(between):
                last.names, last.end, last.sure = list(mention.names), mention.end, mention.sure or last.sure
                continue
            if JOINED.match(between) and between.strip() and last.sure is not False and mention.sure is not False and last.names != mention.names:
                last.names, last.end = last.names + mention.names, mention.end
                continue
        groups.append(mention)
    return groups


def name_of(text):
    """The store this is the whole name of, or None."""
    found = KNOWN.get(squeeze(text))
    return found[0] if found and found[1] == "store" else None


def site(text, going=False):
    """A website for "open X" when X is any name in the lists. Everyday words need a capital letter, "website" or "go to"."""
    trimmed = re.sub(r"^(?:the )?|(?:'s|’s)?(?: (?:website|web site|site|page|homepage|home page|app|store|online|dot com)|\.com)+$", "", text.strip(" .!?,"), flags=re.I)
    found = KNOWN.get(squeeze(trimmed)) or KNOWN.get(squeeze(text))
    if not found or len(squeeze(trimmed)) < 2:
        return None
    name, kind, sure = found
    if not sure and not going and trimmed == text.strip(" .!?,") and not text.strip()[:1].isupper():
        return None
    return home(STORES[name][0] if kind == "store" else RESTAURANTS[name] if kind == "food" else PLACES[name])


# ---------------------------------------------------------------- how people ask

PEOPLE = r"(?:mom|mother|dad|father|wife|husband|girlfriend|boyfriend|girl|son|daughter|brother|sister|grandma|grandpa|grandmother|grandfather|boss|friend|roommate|fianc[eé]e?|kids?|children|baby|nephew|niece|uncle|aunt|cousin|teacher|coworkers?|family|parents)"
ME = r"(?: me| us| myself| ourselves| yourself)?"
SOME = r"(?: some| any| a| an| the| new| more| another)?"
BUY = any_of(
    r"(?:go |window |do some )?(?:shop|shopping|browse|browsing)(?: around)?(?: online)? for", r"(?:run|do) a (?:quick |google )?search (?:for|on)", r"(?:go )?(?:shop|browse)(?= (?:at |on )?(?:the )?[\w\x01]+$)", r"(?:chop|show|shot|shaw|shops) for",
    rf"(?:re-?|we )?(?:buy|purchase|order){ME}(?: up)?", r"(?:place|put in|make|submit|start)(?: me| us)? (?:an?|another|my) (?:\w+ )?order (?:for|of)", r"(?:price|first|press|prize|prices) check(?: on)?", r"check (?:the )?prices? (?:on|of|for)", r"stock up on", r"(?:price(?: out)?|quote me|(?:get|give)(?: me)? (?:a |the )?(?:price|quote) (?:on|for))(?= )", r"refill", r"replenish", r"replace", r"re-?up on", r"re-?stock(?: up)?(?: on)?",
    r"(?:find|get|show|check)(?: me)? (?:the |any |some )?(?:prices?|deals?|sales?|coupons?|discounts?|best (?:price|deal)s?) (?:on|of|for)", r"(?:any |the |some |got any |what are the )*(?:good |great |decent |best |cheap |better )?(?:deals?|sales?|coupons?|discounts?|prices?) (?:on|for)",
    r"compare (?:the )?prices? (?:on|for|of)", r"(?:cop|snag|score)" + ME + r"(?= (?:some|a|an|the|me)\b)", r"treat (?:myself|yourself) to",
)
WANT = any_of(
    r"(?:i |we )?(?:really |still |also |just |only |kinda |desperately )*(?:need|want|could (?:really |definitely |sure |maybe )?use|gotta get|got to get|gotta have|have to get|need to (?:get|buy|order|pick up|grab|find)|want to (?:get|buy|order|find|see)|wanna (?:get|buy|order|see)|would like|would love|'d like|'d love)(?: some| a new| new)?",
    r"(?:i|we|he|she|they)'d (?:like|love|take)(?: some| a new| new)?", r"(?:i|we) (?:was|were|have been|am|are) (?:just )?(?:looking|searching|shopping|hunting) (?:for|at)", rf"(?:my|our|the) {PEOPLE} (?:needs|need|wants|want|is looking for|asked for|would like|could use|is out of)", r"(?:he|she|they) (?:needs?|wants?)",
    r"(?:i(?:'m| am)|we(?:'re| are)) (?:looking for|shopping for|in the market for|trying to (?:find|buy|get)|out of|all out of|fresh out of|running (?:low on|out of)|low on|almost out of|down to my last|in need of|hunting for|after|going to need|gonna need|interested in|thinking about(?: getting| buying)?|looking at)",
    r"(?:i |we )?(?:ran out of|run out of|been (?:looking for|wanting|needing|eyeing))", r"(?:i've |we've )?been (?:looking for|wanting|needing|eyeing)", r"(?:looking|searching|shopping|hunting) for", r"in the market for", r"in need of", r"interested in(?: buying| getting)?",
    r"(?:get|grab|find|show|give|bring|hit|pull up|hook|gimme|lemme get|snag|cop|score|locate|source|track down|hunt down|dig up|scrounge up|round up|rustle up|scare up|fetch|hand|(?:run|hunt|track|chase)(?: me| us)? (?:down|up))(?: me| us)?(?: up)?(?: with)?(?: to)?", r"pick(?: me| us)? (?:up|out)", r"(?:let me|let's|lets|lemme) (?:see|get|find|look at|grab|have|cop)",
    r"search(?: up)?(?: for)?", r"look(?:ing)?(?: up| for| at| around for| into)?", r"check(?: for| out| on)?", r"see", r"type in", r"(?:finding|getting|buying|ordering|grabbing|purchasing|picking up|picking out)", r"(?:have|has|got)", r"i'll (?:take|have|get)",
)
# Softer than "buy", so without a store these need a product, and not a word like "table" that could mean anything.
NEED = any_of(
    r"(?:i |we )?(?:really |still |also |just |only |kinda |desperately )*(?:need|want|could (?:really |definitely |sure |maybe )?use|gotta get|got to get|gotta have|have to get|need to (?:get|buy|order|pick up|grab|find)|want to (?:get|buy|order|find)|wanna (?:get|buy|order|find)|would like|would love|'d like|'d love)(?: some| a new| new)?",
    r"(?:i(?:'m| am)|we(?:'re| are)) (?:looking for|shopping for|in the market for|trying to (?:find|buy|get)|out of|all out of|fresh out of|running (?:low on|out of)|low on|almost out of|down to my last|in need of|hunting for|going to need|gonna need)",
    r"(?:i|we)'d (?:like|love|take)(?: some| a new| new)?", r"(?:i|we) (?:was|were|have been|am|are) (?:just )?(?:looking|shopping|hunting) for", rf"(?:my|our|the) {PEOPLE} (?:needs|need|wants|want|asked for|would like|could use|is out of)", r"(?:my|our|the) (?:dog|cat|puppy|kitten|car|truck|bike|house|kitchen|bathroom|bedroom|room|dorm|office|yard|lawn|garage|printer|grill|phone|laptop) (?:needs|could use|is out of|ran out of)", r"(?:running (?:low on|out of)|low on|almost out of|all out of|out of)",
    r"(?:i |we )?(?:ran out of|run out of)", r"(?:i've |we've )?been (?:looking for|wanting|needing|eyeing)", r"(?:looking|shopping|hunting) for", r"in the market for", r"in need of", r"interested in(?: buying| getting)?",
    r"(?:get|grab|hit|gimme|lemme get|snag|cop|score|bring|hook|fetch|rustle up|scare up|(?:run|hunt|track|chase)(?: me| us)? (?:down|up))(?: me| us)?(?: up)?(?: with)?(?: to)?", r"pick(?: me| us)? (?:up|out)", r"find (?:me|us)", r"(?:finding|getting|buying|ordering|purchasing|picking out)", r"i'll (?:take|get)", r"(?:let me|let's|lemme) (?:get|grab|cop|find)",
)
SOFT = any_of(r"(?:show|give|send)(?: me| us)", r"find", r"(?:let me|let's|lemme) (?:see|look at)", r"look at", r"check out", r"browse", r"see")  # these want a product and nothing vaguer
WHERE = any_of(
    r"where (?:i|we|you) (?:can|could|might|should) (?:buy|get|find|order|pick up|purchase)", r"(?:is there |are there )(?:anywhere|any ?place|somewhere|a (?:store|place|website|site)|any (?:stores|places|websites)) (?:near me |around here |online )?(?:that |which |where i can )?(?:sells?|selling|carry|carries|buy|get)",
    r"(?:is|are) (?:anybody|anyone|somebody|someone|people|there any(?:body|one)) (?:selling|carrying)", r"where (?:can|do|could|should|would|might) (?:i|we|you|they|somebody|someone|one|people|folks|y'?all|most people) (?:buy|get|find|order|pick up|purchase|sell|score|cop)", r"where to (?:buy|get|find|order|purchase)", r"who (?:sells|carries|stocks)", r"who(?:'s| has| got|'s got) (?:the )?(?:best|cheapest|lowest|good)?(?: ?(?:prices?|deals?|sales?))(?: on| for)?",
    r"who has the cheapest", r"where(?:'s| is| are) (?:the |a )?(?:best|good|cheapest|closest) (?:place|store|spot|site|website) to (?:buy|get|find|order)", r"(?:what|which) (?:stores?|websites?|sites?|places?) (?:sells?|has|have|carry|carries|stocks?)", r"(?:any|a) (?:stores?|places?|websites?) (?:that |which )?(?:sells?|selling|carry|carries|carrying)", r"anywhere (?:that )?(?:sells?|selling)",
)
COST = any_of(
    r"how much (?:is|are|does|do|for|would|will|did)(?: it cost for| it be for)?", r"how much(?=\s)", r"what(?:'s| is| are| was) (?:the |a |an )?(?:good |fair |best |average |normal |decent |usual )?(?:going rate|price|cost|damage|prices|deals?)(?: tag)? (?:of|on|for)", r"what (?:are people paying|do people pay|would i pay|will i pay) for", r"(?:(?:see|check|find out|look up) )?what(?= (?:a|an|the|some|one of|\d+) .*\b(?:goes? for|costs?|runs?|sells? for|is worth)\b)", r"what (?:does|do|would)(?= .*\b(?:costs?|runs?|go for|sell for|going for)\b)", r"what(?:'s| is| are)(?= .*\b(?:going for|cost|selling for|priced at|running|looking like)\b)",
    r"how (?:expensive|cheap|pricey) (?:is|are)", r"(?:the )?(?:cheapest |lowest |best |current )?prices? (?:of|on|for)", r"(?:is|are|was)(?= .+ (?:on sale|in stock|cheaper|available))", r"(?:is there|are there|got|do they have|do they sell|does it have)(?: any| some| a| an)?",
)
ASKING = any_of(BUY, WANT, WHERE, COST)
BEST = r"what(?:'s| is| are)(?: the| some)?(?= (?:best|cheapest|good|nicest|top|most popular|newest|latest)\b)"  # with a store: "what's the best air fryer at Target"
IN_STORE = any_of(ASKING, BEST, r"where(?:'s| is| are)", r"take me to", r"what(?: kinds?| types?| sorts?| brands?)? of(?=.+ (?:do they have|do they sell|is there|are there))", r"(?:they|you|y'?all|u) (?:got|have|sell|carry)(?: any| some)?")

START = re.compile(  # what people say before getting to the point
    r"^(?:(?:(?:and|can) (?:we|i)(?= (?:get|order|buy|find|see|look)\b)|hi|hello|hey|hiya|yo|ok|okay|alright|all right|so|well|and|also|then|now|please|just|maybe|actually|oh|hmm|yeah|yes|like|um|uh|(?:and|can) (?:we|i)(?= (?:get|order|buy|find|see|look)\b)|you'll(?= (?:check|look|find|search|pull|get|go)\b)|i'm(?= (?:look|find|search|order|buy|pull|check|go) )|i'll(?= (?:look|find|search|pull|check|go) )|basically|(?:you know )?what(?= (?:look|find|search|check|pull|go)\b)|(?:what|how) about|be able to|(?:do|did) you (?:see|have|got)(?= (?:any|some)\b)|(?:find|see|figure)(?: out)?(?= (?:who|where)\b)|(?:honey|dear|sweetie|bud|buddy|dude|bro|man|sir|ma'am)(?= \w)|do you (?:happen to )?know(?= (?:where|who|if|of|a|any|what)\b)(?: of| if)?|any idea|may i|might i|"
    r"(?:would|will|are) you (?:be )?able to|go(?= (?:find|look|see|check|get|grab|buy|search|shop|pick|order|ahead)\b)|(?:thinking|thought) (?:about|of)|"
    r"(?:trying|looking|fixing|fixin'?|about|planning|hoping|wanting|needing|going|need|want|have|got|gonna|ready) to(?= (?:find|look|see|check|get|grab|buy|search|shop|pick|order|cop|snag|purchase|browse)\b)|(?:finna|tryna|gonna|gotta|wanna|fittin'? to)(?= \w)|"
    r"(?:i|we) (?:should|might|could|may|can)(?: just| maybe| probably| as well)*(?= (?:find|look|see|check|get|grab|buy|search|shop|pick|order|try)\b)|good (?:morning|afternoon|evening)|there|everyone|"
    r"(?:(?:can|could|would|will|won't|can't|couldn't) (?:you|we|ya|u)|(?:can|could) i)(?: please| just| maybe| possibly| kindly| quickly| like| go ahead and)*|do you think you (?:can|could)|would you mind|do you mind|is it possible to|is there any way (?:you could |to )|any chance (?:you could |of )?|"
    r"(?:i was|i'm|i am|was) (?:just )?(?:wondering|hoping|thinking|curious)(?: if| that| about| of| maybe)*(?: (?:you|we|i))?(?: (?:could|can|might|would|should))?|i wonder if (?:you|we) (?:could|can)|"
    r"(?:i|we)(?:'d| would) (?:really )?(?:like|love|want|prefer)(?: for)?(?: you)? to|(?:i|we) (?:really |just |kinda |also )*(?:want|need|wanna|gotta|have|got|ought|wish|wanted|needed)(?: you)? to(?= \w)|(?:i|we) (?:wanna|gotta)|"
    r"(?:i|we) (?:was|were) (?:looking|wanting|trying|hoping|planning|going|fixing|interested in|calling|thinking (?:of|about)|just)(?: to|(?= \w+ing\b))|(?:i|we) just (?:want|need|wanted|needed) to|(?:i'm|we're|i am|we are) (?:just )?(?:looking|wanting|trying|hoping|planning|going|fixing|fixin'?|about|ready|needing|interested in|interested|fittin'?|finna)(?: to|(?= \w+ing))|(?:i'm|we're) (?:gonna|finna|tryna)|"
    r"(?:i|we) (?:think|guess|feel like|believe|suppose)(?: that)?(?: (?:i|we))?(?: (?:want|need|should|might|'d like|would like|could))?(?: to)?(?= (?:buy|get|order|find|look|shop|check|grab|need|want|go))|(?:let me|lemme|let's|lets|let us) (?:go ahead and |go )?(?=(?:buy|order|shop|search|look|check|find|grab|pick)\b)|go ahead and|"
    r"(?:please |kindly )?help(?: me| us)(?: out)?(?: to| with| in| by)?(?= \w)|(?:i|we) (?:could use|need|want|require)(?: your| some| a little| a)? help(?: to| with| in)?|(?:i|we)(?:'d| would) (?:like|love|appreciate)(?: your| some| a little)? help(?: to| with| in)?|"
    r"(?:i'm|i am|i was|we're) calling to|i wish to|i beg to|(?:i|we) like to(?= (?:order|buy|get|find|book|reserve)\b)|kindly|assistant|(?:hi|hello|hey) there|see if you can|try (?:to|and)|try(?= \w+ing\b)|(?:be|make) sure (?:to|you)|do me a favor and|when you get a (?:chance|minute|second)|if you (?:can|could|don't mind)|real quick|while you're at it|quick question|go(?: on)? and|"
    r"(?:one more|last|another|next|first) thing|next up|finally|lastly|wait|hold on|no wait|make that|scratch that|ooh+|surely|(?:i|we)'d rather|(?:take|have) a look(?= (?:at|for|on)\b)|see(?= (?:how much|what)\b)|do me a solid and|"
    r"(?:see|check) if (?:anybody|anyone|somebody|someone|people|folks|there)(?:'s| is| are| has| have)?(?: (?:got|selling|any))*|(?:isn't|aren't|is|are) there(?= (?:a|an|any) (?:sales?|deals?|coupons?)\b))\b[\s,.!]*)+", re.I)
PREP = r"(?:at|from|on|in|off|off of|over at|down at|up at|out at|through|via|with|by|thru|over on|out of|inside|within)"
STORE = (r"(?:the |a |my |our |any |your )?(?:local |nearest |closest )?\x01(?:'s|s)?(?: ?\.com| dot com| website| web site| stores?| app| site| online store| online| page| supermarket| grocery store| superstore| supercenter| down the street| nearby| around here)*")
EATERY = r"(?:the |a |my |our |any )?(?:local |nearest |closest )?\x02(?:'s|s)?(?: ?\.com| dot com| website| restaurant| app| site| online| down the street| nearby| near me| around here)*"
PLACE = r"(?:the |a |my |our |any )?(?:local |nearest |closest )?\x03(?:'s|s)?(?: branch| location| dealership| dealer| hotel| gym| near me| nearby| around here)*"
TAIL = (
    r"(?:[\s,]+(?:for me|online|near me|nearby|right now|today|tonight|tomorrow|this week|this weekend|if (?:they|you|it|that)\b.{0,28}|if possible|if available|please|thanks|thank you|real quick|instead|too|as well|or something(?: like that)?|"
    r"and stuff|in stock|on sale|for (?:pickup|delivery|pick up)|delivery|pickup|takeout|to go|delivered|to be delivered|by (?:tomorrow|tonight|christmas)|for (?:christmas|dinner|lunch|breakfast|tonight|tomorrow|later)))*")

TRADE = re.compile(
    r"\b(?:shares?|stocks?|contracts?|calls?|puts?|options?|futures?|position|positions|etfs?|bonds?|crypto|bitcoin|ethereum|lots?|spreads?|margin|limit order|market order|stop loss|"
    r"signal|dip|micros?|minis?|e-?minis?|orders?|the open|the close|at market|long|short|treasur(?:y|ies)|time|side|rumor|low|high|back in|in|into)\b", re.I)
FINANCE = re.compile(
    r"\b(?:charts?|graphs?|shares|stock (?:price|chart|split|ticker|is|has|was)|(?:the|'s|this|that|my|a|which|what) stocks?\b|stocks|earnings|ticker|revenues?|guidance|market cap|price target|dividends?|valuation|quarterly|fiscal|10-?k|10-?q|"
    r"ceo|cfo|investors?|investing|portfolio|options? (?:flow|chain)|calls|puts|futures|contracts|short interest|bullish|bearish|resistance level|support level|analysts?|competitors?|market share|business model|balance sheet|net income|sales growth|profit margins?)\b", re.I)
JOBS = re.compile(r"^(?:a |any |some |the |open )*(?:jobs?|careers?|job openings?|internships?)$", re.I)
NOT_ITEMS = re.compile(
    r"^(?:on|onto|in|into|at|back(?! to school)|and|then|rid|it|that|this|them|those|these|one|you|me|him|her|to|help|your|my|our|more of (?:it|that|them)|something|anything|everything|nothing|stuff|by|in order|out|what|who|how|why|when|if|whether|where|is|are|was|"
    r"better at|used to|started|ready|going|through|along|away|together|there|here|home|done|set up|up|down|over|off|"
    r"(?:the |a |an |all |any )?(?:following|given|specified|necessary|items?\b(?! number))|the (?:list|rows|columns|results|tabs|files|words?|sentences?|best way|reason|difference|answer|point|idea|job|bug|error|issue|problem|data|code|text|email|document|summary|meaning|definition|name|number|average|total|sum))\b", re.I)
NOT_GOODS = re.compile(  # "find information", "show me an example": never something you'd buy
    r"\b(?:information|distances?|addresses|address|locations?|totals?|items?|products? specified|info|examples?|ideas?|reasons?|advice|tips|help|answers?|questions?|ways?|jobs?|time|data|facts?|details?|definitions?|synonyms?|meanings?|solutions?|instructions?|directions|explanations?|summar(?:y|ies)|articles?|essays?|stor(?:y|ies)|poems?|songs?|lyrics|"
    r"words?|sentences?|code|mail|inbox|notifications?|receipts?|invoices?|confirmations?|refunds?|shipments?|alarms?(?: set)?|reminders?|events?|errors?|bugs?|api|functions?|algorithms?|strateg(?:y|ies)|forms?|w-? ?2s?|1099s?|paperwork|licen[sc]es?|permits?|passports?|transactions?|purchases|statements?|plans?|reports?|emails?|messages?|meetings?|appointments?|files?|folders?|documents?|spreadsheets?|recipes?|calories|weather|news|scores?|reviews? of|history|pictures?|photos?|images?|videos?|numbers?|percent(?:age)?|average|median|"
    r"love|sleep|rest|exercise|money|attention|friends?|people|person|someone|somebody|feedback|permission|access|clarity|motivation|inspiration|space|control|results?|updates?|status|progress|conclusion|point|sense|idea|understanding)\b", re.I)
AMOUNT = r"(?:couple|few|bunch|lot|lots|pairs?|(?:six |twelve |twenty four |\d+ )?packs?|cases?|box|boxes|bags?|(?:half )?gallons?|cartons?|dozen|bottles?|cans?|jars?|tubes?|rolls?|loaf|loaves|sets?|tubs?|sticks?|bars?|pounds?|ounces?|quarts?|pints?|cups?|slices?|bits?|bundles?|sheets?|tons?|handful|stack|case|crate|bucket|tray|order)"
FILLER = re.compile(
    rf"^(?:(?:(?:a |an |the |some |another |one |two |three |four |five |six |half a |\d+ )?(?:new |good |nice |big |small |large )?{AMOUNT}(?: more)? of|(?:a |another )?(?:couple|few|dozen)(?: more)?|"
    r"me|us|some|any|more|another|a|an|the|new|really|good|nice|decent|out|up|like|maybe|just|only|also|please|one of those|one of them|them|those|these|that|kind of|kinda|sort of|my|our)\s+)+", re.I)
LEFT_OVER = re.compile(
    r"[\s,]+(?:(?:the )?cheapest (?:one |ones )?(?:you can(?: find)?|there is|possible|available)|(?:the )?(?:cheaper|sooner|bigger) the better|nothing (?:too )?(?:fancy|expensive|crazy)|whatever(?:'s| is) cheapest|any kind|any brand|doesn't matter(?: which)?|(?:so |and |but |can you |could you |would you |will you |please )*(?:will|can|could|would|please)(?: you)?(?: please)? (?:order|get|buy|grab|pick|find)(?: me| us)?(?: up)?(?: some)?(?: more)?|(?:because |cause |since |so |and )?(?:i|we)(?:'m|'re| am| are) (?:all |almost |completely |running |fresh )?out(?: of (?:it|them|those))?|(?:so|and) (?:create|make|place|put in) an order|running|looking like|is|are|do they have|do they sell|does it have|have they got|are there|is there|online|please|for me|today|right now|if you can|if possible|real quick|quickly|asap|cost|costs|cost me|going for|goes for|run|runs|run me|sell for|sells for|go for|is worth|be|to buy|to purchase|to order|to wear|to eat|or something|or whatever|and stuff|for sale|in stock|on sale(?= now)|available|around here|in town|"
    r"section|department|aisle|selection|anywhere|somewhere|at all|as well|too|by the way|lying around|to be delivered|delivered|for (?:pickup|delivery|pick up)|from (?:somewhere|a store|the store|the grocery store|online)|at (?:the store|a store|the grocery store)|when you get a chance|for the house|for the week|for (?:just )?(?:me|us|myself|one|two|three|four|five|six|\d+)(?: people| persons?| of us)?|tonight|later(?: today| on)?|this (?:morning|afternoon|evening|weekend)|before work|after work|as soon as possible|right away|to pick ?up|to take ?out|to eat|for)$", re.I)
IS = {"what's", "where's", "who's", "when's", "how's", "it's", "that's", "let's", "he's", "she's", "here's", "there's", "men's", "women's", "kid's", "boy's", "girl's"}
DOLLARS = {
    "five": 5, "ten": 10, "fifteen": 15, "twenty": 20, "twenty five": 25, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "seventy five": 75, "eighty": 80, "ninety": 90, "a hundred": 100, "one hundred": 100, "a hundred and fifty": 150, "one fifty": 150,
    "two hundred": 200, "two fifty": 250, "three hundred": 300, "four hundred": 400, "five hundred": 500, "six hundred": 600, "seven hundred": 700, "eight hundred": 800, "a thousand": 1000, "one thousand": 1000, "fifteen hundred": 1500, "two thousand": 2000, "a grand": 1000, "two grand": 2000,
}
MONEY = [(re.compile(rf"\b{word} (?:dollars|bucks)\b", re.I), number) for word, number in sorted(DOLLARS.items(), key=lambda d: -len(d[0]))]
LIMIT = [(re.compile(rf"\b(under|below|less than|over|above|around|about|for) {word}$", re.I), number) for word, number in sorted(DOLLARS.items(), key=lambda d: -len(d[0]))]
HEARD_AS = {
    "genes": "jeans", r"range (?:of )?finders?": "rangefinder", "kaki": "khakis", "air pods?": "airpods", "air friar": "air fryer", "play station": "playstation", "ex box": "xbox",
    "cologne's": "colognes", "sun glasses": "sunglasses", "head phones": "headphones", "ear buds": "earbuds", "lap top": "laptop", "sweat pants": "sweatpants", "serial": "cereal", "doggers": "joggers", "deter gent": "detergent",
    "bow ties?": "bow tie", "card igan": "cardigan", "leg ins": "leggings", "tooth paste": "toothpaste", "dog foods?": "dog food", "key rig": "keurig", "cure ig": "keurig", "yetti": "yeti", "stanly": "stanley", "crocks": "crocs", "ugs": "uggs", "nikey": "nike", "air jordan's": "air jordans", "lulu lemons?": "lululemon",
}
HEARD_ITEMS = [(re.compile(rf"\b{heard}\b", re.I), meant) for heard, meant in HEARD_AS.items()]


def item(text):
    """"some more paper towels please" -> "paper towels", "a pair of Nikes under fifty dollars" -> "Nikes under $50"."""
    text = re.sub(r"\s+", " ", text.strip(" ,.?!"))
    text = re.sub(r"^.*\b(?:i mean|i meant|no,? wait|wait,? no|or rather|make that|scratch that|no,? actually)\b[\s,]*(?=\S)", "", text, flags=re.I)
    for pattern, number in MONEY:
        text = pattern.sub(f"${number}", text)
    for pattern, number in LIMIT:
        text = pattern.sub(rf"\1 ${number}", text)
    text = re.sub(r"\$?(\d+) (?:dollars|bucks)\b", r"$\1", text, flags=re.I)
    previous = None
    while previous != text:
        previous = text
        text = LEFT_OVER.sub("", text).strip(" ,")
    for heard, meant in HEARD_ITEMS:
        text = heard.sub(meant, text)
    text = FILLER.sub("", text).strip()
    purpose = re.match(r"^(?:something|anything|stuff) (?:to|for|that(?:'ll| will)?|good for) (?P<x>.+?)(?: with)?$", text, re.I)
    if purpose:
        text = purpose["x"]
        text = re.sub(r"^((?:[a-z]+ )?)(?:a|an|the|my|our) ", r"\1", text, flags=re.I)
        return text if product_level(text) else re.sub(r"^(?:clean|wash|remove|get rid of|get|fix|kill|unclog|polish|store|hang|carry|hold|cover|keep|organi[sz]e) (?:out )?", "", text, flags=re.I) + (" cleaner" if re.match(r"(?:clean|wash|remove|get rid of|get|polish|unclog)\b", text, re.I) else " remover" if re.match(r"kill\b", text, re.I) else "")
    owned = re.match(rf"^(?P<what>.+?) (?:for|to go (?:on|in|with)) (?:my|our|the|his|her) (?P<who>[\w ]+)$", text, re.I)  # "a case for my phone" -> "phone case"
    if owned and not re.match(rf"^{PEOPLE}\b", owned["who"], re.I):
        if len(owned["what"].split()) == 1 and len(owned["who"].split()) == 1:
            return f"{owned['who']} {owned['what']}"
        return f"{owned['what']} for {owned['who']}"
    return re.sub(r"\bfor (?:my|our|his|her) ", "for ", text, flags=re.I)


# ---------------------------------------------------------------- is it something you'd buy?

PRODUCTS, UNCLEAR, PHRASES, PLURAL_ONLY, DISHES, BRANDS = known.PRODUCTS, known.UNCLEAR, known.PHRASES, known.PLURAL_ONLY, known.DISHES, known.BRANDS
TELLING = set(  # words that turn "a table" into "a table to buy"
    "black white red blue navy green yellow purple pink brown gray grey beige tan cream gold silver khaki maroon burgundy teal turquoise camo leather wooden wood metal plastic stainless steel suede canvas linen wool cotton denim velvet marble glass "
    "queen king twin sized inch foot cheap cheaper cheapest affordable used refurbished wireless bluetooth waterproof portable cordless electric gaming ergonomic adjustable folding outdoor indoor patio kitchen dining coffee office bedroom bathroom living mens womens men women kids boys girls toddler baby "
    "nike adidas apple samsung sony lg dell hp lenovo logitech bose dyson yeti stanley callaway titleist taylormade ping footjoy dewalt milwaukee ryobi makita craftsman levis carhartt ikea".split())
CUT = re.compile(r"\s(?:for|under|over|below|less than|cheaper than|around|between|in|with|on sale|near|size|from|at|that|which|without|to|like|because|so|by|as|of|when|while|using|about|made|featuring)\b", re.I)


def singular(word):
    return re.sub(r"ies$", "y", word) if len(word) > 4 and word.endswith("ies") else re.sub(r"(ss|sh|ch|x|z)es$", r"\1", word) if re.search(r"(?:ss|sh|ch|x|z)es$", word) else word[:-1] if word.endswith("s") and not word.endswith(("ss", "us")) else word


AFTER = set("queen king twin full small medium large xl xxl black white red blue navy green pink purple gray grey brown beige tan gold silver mens womens kids used new cheap please".split())


@lru_cache(maxsize=4096)
def product_level(text):
    """2: surely something to buy ("running shoes"). 1: could be ("table"). 0: no idea."""
    words = plain(CUT.split(text)[0]).split()
    told = False
    while len(words) > 1 and words[-1] in AFTER:  # "sheets queen size" is about sheets
        told, words = True, words[:-1]
    if not words:
        return 0
    last = words[-1]
    for size in (3, 2):
        if len(words) >= size and " ".join([*words[-size:-1], singular(last)]) in PHRASES:
            return 2
    if NOT_GOODS.search(last) or last in ("drill", "drills") and re.search(r"\b(?:basketball|soccer|football|baseball|tennis|fire|golf|putting|chipping|practice|shooting|swing|tempo|passing)\b", " ".join(words)):
        return 0
    if last in ("cleaner", "remover", "protector", "opener", "holder", "organizer", "dispenser", "adapter", "charger") and len(words) > 1:
        return 2
    if last in ("present", "presents") and len(words) > 2:
        return 0
    if any(w in BRANDS or w.rstrip("s") in BRANDS for w in words) or (len(words) > 1 and any(" ".join(words[i:i + 2]) in BRANDS for i in range(len(words) - 1))):
        return 2
    if last in PLURAL_ONLY or (singular(last) in PRODUCTS and singular(last) + "s" not in PLURAL_ONLY) or last in PRODUCTS:
        return 2
    if last in UNCLEAR or singular(last) in UNCLEAR:
        return 2 if told or set(words[:-1]) & TELLING else 1
    return 0


def is_product(text):
    """True if it ends in something you'd buy: "red running shoes under $80"."""
    return product_level(text) >= 1


def is_dish(text):
    """Food you'd order rather than cook: "Chinese food", "a large pepperoni pizza"."""
    words = plain(CUT.split(text)[0]).split()
    if words == ["food"]:
        return True
    return bool(words) and (words[-1] in DISHES or singular(words[-1]) in DISHES or " ".join(words[-2:]) in DISHES) and not re.search(r"\b(?:frozen|oven|cutter|stone|pan|maker|dough|crust|sauce|mix|rolls|recipe|box|costume|shirt)\b", " ".join(words))


# ---------------------------------------------------------------- when the store's name was misheard


INITIALS = {  # said letter by letter
    "store": {"see vee ess": "cvs", "are ee eye": "rei", "queue vee see": "qvc", "gee en see": "gnc", "dee ess double you": "dsw", "aitch ee bee": "heb", "tee jay max": "tj maxx", "jay see penny": "jcpenney", "bee and aitch": "b and h", "aitch and em": "h and m", "eye kee uh": "ikea",
              "ell ell bean": "ll bean", "jay crew": "j crew", "bee jays": "bjs", "tee moo": "temu", "she in": "shein", "vee or ee": "vuori", "pee gee a tour superstore": "pga tour superstore"},
    "food": {"kay eff see": "kfc", "eye hop": "ihop", "pee eff changs": "pf changs", "dee queue": "dairy queen", "bee dubs": "buffalo wild wings", "chip oat lay": "chipotle", "bow jangles": "bojangles", "pop eyes": "popeyes"},
}
BY_SOUND = {
    "store": sounds.Names({**NAMES, **INITIALS["store"]}, FAMOUS),
    "food": sounds.Names({**FOOD_NAMES, **INITIALS["food"]}, FAMOUS),
    "any": sounds.Names({**{n: ("place", n) for n in PLACES}, **{n: ("food", r) for n, r in FOOD_NAMES.items()}, **{n: ("store", s) for n, s in NAMES.items()}}, [("store", n) for n in FAMOUS] + [("food", n) for n in FAMOUS]),
}
NEVER_NAMES = re.compile(r"\b(?:the|my|your|our|this|that|it|web|internet|google|youtube|reddit|online|store|sale|size|home|work|school|bulk|person|general|stock|bed|them|me|him|her)\b", re.I)


def everyday(text):
    """True for one ordinary word: "Release" was meant as "release", not as Chili's."""
    words = [w for w in plain(text).split() if w not in ("the", "a", "an")]
    return len(words) == 1 and (words[0] in known.EVERYDAY or singular(words[0]) in known.EVERYDAY or product_level(words[0]) > 0 or is_dish(words[0]))


def proper(text):
    """True for "Sunny's BBQ" and "Torchies Tacos": at least two words, each with a capital letter."""
    words = [w for w in text.split() if w.lower() not in ("and", "of", "the", "in", "n")]
    return len(words) > 1 and all(w[:1].isupper() for w in words)


def a_real_place(name):
    """True for Boise, Cedar Rapids and Pebble Beach."""
    return squeeze(name) in known.REAL_PLACES


def sounds_like(heard, kind="store", expected=False):
    """The store or restaurant a misheard name was probably meant to be: "Fred Mayer" -> fred meyer.

    expected: the sentence needs a store right here ("find batteries at ..."), so even an ordinary word may be one."""
    import commands

    if commands.simple_name(heard) in commands.SITES:
        return None  # "anything from Topstep" isn't about Toast
    heard = re.sub(r"^(?:the|a|an) ", "", heard.strip(), flags=re.I)
    if len(squeeze(heard)) < 4 or len(heard.split()) > 5 or not expected and (everyday(heard) or a_real_place(heard)):
        return None
    if len(squeeze(heard)) < 6 or everyday(heard):  # short names are easy to confuse
        return BY_SOUND[kind].match(heard, 0.9, 0.94, 0.08)
    return BY_SOUND[kind].match(heard) if kind != "food" else BY_SOUND[kind].match(heard, 0.8, 0.88, 0.05)


BEFORE_A_NAME = set("at from on in to up search check try browse shop visit open for of off by with and the that does do is if see use using order want get craving".split())


def mention_by_sound(text):
    """A store or restaurant whose name was misheard, anywhere in the sentence: "look at Men's Warehouse"."""
    words = [(m.group(), m.start(), m.end()) for m in WORD.finditer(text)]
    best = None
    for i in range(len(words)):
        for size in range(1, min(4, len(words) - i) + 1):
            chunk = text[words[i][1]:words[i + size - 1][2]]
            capital, before = words[i][0][:1].isupper() and i > 0, words[i - 1][0].lower() if i else ""
            if not (capital or before in BEFORE_A_NAME or i == 0) or re.search(r"[,;:!?]", chunk) or len(squeeze(chunk)) < 5 or everyday(chunk) or NEVER_NAMES.search(chunk) or KNOWN.get(squeeze(chunk)) or a_real_place(chunk):
                continue
            if words[i][0].lower() in BEFORE_A_NAME or words[i + size - 1][0].lower() in BEFORE_A_NAME | {"a", "an", "some", "any", "me", "have", "has"}:
                continue
            if product_level(chunk) and not proper(chunk):
                continue
            tokens = [w.lower() for w, _, _ in words[i:i + size]]
            if not proper(chunk) and all(plain(w) in known.EVERYDAY or len(w) < 4 for w in tokens) or tokens[0] in ("how", "what", "why", "who", "when", "where", "which", "is", "are", "i", "i'm", "we", "you", "he", "she", "they", "my", "not"):
                continue  # nothing unusual about these words, so nothing was misheard
            for kind in ("store", "food"):
                name, score, lead = BY_SOUND[kind].closest(chunk)
                needed = (0.86 if capital else 0.93) + (0.05 if len(squeeze(chunk)) < 7 else 0)
                if name and name in FAMOUS and score >= needed and lead >= (0.06 if score < 0.97 else 0.02) and (not best or score + 0.01 * size > best[0]):
                    best = (score + 0.01 * size, Mention(words[i][1], words[i + size - 1][2], name, kind, True if score >= (0.92 if size > 1 else 0.95) else None))
    return best and best[1]


FAMOUS_PEOPLE = set("drake madden yankees redbull einstein beyonce selena sonny blake casey carlo dewey darcy joanna carmine belmont".split())  # close to a store's name, and never the store


def site_by_sound(text):
    """"Kelly Blue Book" -> kbb.com, for "go to" and "open". Only for names heard with a capital letter."""
    trimmed = re.sub(r"(?: (?:website|web site|site|page|homepage|app|store|dot com)|\.com)+$", "", re.sub(r"^the ", "", text.strip(" .!?,"), flags=re.I), flags=re.I)
    if not trimmed[:1].isupper() or len(squeeze(trimmed)) < 5 or len(trimmed.split()) > 5 or re.search(r"\b(?:my|our|your|this|that|it|next|last|first|second|section|page|tab|chart|line|step|part|chapter|slide)\b", trimmed, re.I):
        return None
    if everyday(trimmed) or squeeze(trimmed) in FAMOUS_PEOPLE or a_real_place(trimmed):
        return None
    found = BY_SOUND["any"].match(trimmed, 0.9 if len(sounds.sounds(trimmed)) > 6 else 0.94, 2, 0.08)  # short names are too easy to mix up: Selena isn't Celine
    return found and home({"place": PLACES, "food": RESTAURANTS}[found[0]][found[1]] if found[0] != "store" else STORES[found[1]][0])


# ---------------------------------------------------------------- a store is named

# Each pattern finds <q>, the thing you want. "need" is how sure Shannon must be that <q> is a product:
# (for a clear name, for an everyday word with a capital letter, for an everyday word without one).
AND_THEN = r"(?: (?:real quick|right quick|please|for me|real fast))*(?:,| and| to| for|,? then| so (?:i|we) can|[.;:])+"
POLITELY = r"(?:(?:just|please|then|also|go ahead and|can you|could you|i want (?:you )?to|i need (?:you )?to|i'd like (?:you )?to|i wanna|help me|let's|try to|see if (?:they|you) (?:have|has|got|sell|carry|can find)(?: any| some| a)?|check if they (?:have|got|sell)(?: any| some)?) )*"
STORE_PATTERNS = [(re.compile(p, re.I), need) for p, need in [
    (rf"^{IN_STORE}\s+(?P<q>.+?) {PREP} {STORE}{TAIL}$", (0, 1, 1)),
    (rf"^(?:(?:hey|so|ok|does|do|did|is|are|has|have|can|will|would|if|whether|when|dose|doug|duh|this|that|the|see|check|find out|look|ask|tell me|know|wonder|curious|i|you|any idea|can you|could you|do you|think|reckon|and|as|go|bet|any chance|chance|odds|good chance) )+{STORE} (?:have|has|sells?|carry|carries|got|stock|stocks|offers?|still (?:have|has|sell|sells|carry)|even (?:have|sell|carry)|currently have|have got|do|got any|having)(?: any| some| a| an| the| those| these)* (?P<q>.+?){TAIL}$", (0, 1, 1)),
    (rf"^(?:is|are|was|were|do they have|do they sell|does it have|do you know if there(?:'s| is| are)|is there|are there|got|have they got)(?: there)?(?: any| some| a| an)? (?P<q>.+?) (?:at|on sale at|in stock at|available (?:at|from|on)|sold (?:at|in|by)|cheaper (?:at|on)|from|carried at|on) {STORE}{TAIL}$", (0, 1, 2)),
    (rf"^(?:(?:go|goes|going|head|run|hop|get|jump|swing by|stop by|log|look|search|check|browse|shop|try|see|pull up|open|open up|visit|bring up|launch|start|load|use|take me|take us|bring me|drive|scroll through|get on|hop on)(?: back| over| up)?(?: to| into| at| on| onto| in| through| on to| in to| over to)? )?{STORE}(?:{AND_THEN} (?:(?:{POLITELY})(?:see|check|find out) if (?:they|you|there) (?:have|got|sell|carry|can find|is|are)(?: any| some| a| an)? |{POLITELY}(?:(?:{IN_STORE}|for)\s+)+)|(?: real quick| right quick)? for )(?P<q>.+?){TAIL}$", (0, 1, 1)),
    (rf"^(?:(?:show|tell|see|check|find out|look at|look|let me see|let's see|me|us|and)\s+)*(?:what|which)(?: kinds?| types?| sorts?| brands?| styles?)?(?: of)? (?P<q>.+?) {STORE} (?:has|have|sells?|carry|carries|got|stocks?|offers?){TAIL}$", (1, 1, 2)),
    (rf"^(?:(?:show|tell|see|check|find out|look at|look|let me see|let's see|me|us|and)\s+)*what {STORE} (?:has|have|sells?|carries|got|offers?) (?:for|in|in the way of|as far as) (?P<q>.+?){TAIL}$", (0, 1, 1)),
    (rf"^(?:type|put|enter|plug|punch|throw|stick)(?: in)? (?P<q>.+?) (?:into|in|on|in to|onto)(?: the)?(?: search bar| search box| search)?(?: (?:on|at|in|of|for))? {STORE}(?: search(?: bar)?)?{TAIL}$", (0, 1, 1)),
    (rf"^(?:do |make |run |go on )?(?:a |an )?{STORE} (?:run|search|trip) for (?P<q>.+?){TAIL}$", (0, 1, 1)),
    (rf"^{STORE} (?:got|have|has|sells?|carry|carries|stock)(?: any| some| a| an)? (?P<q>.+?){TAIL}$", (1, 1, 2)),
    (rf"^(?:tell|ask|have|get|use|make|let) {STORE} (?:to )?(?:{ASKING})\s+(?P<q>.+?){TAIL}$", (0, 1, 1)),
    (rf"^(?:(?:do|run|take) a (?:quick |fast )?(?:search|look|check|scan)|check|search|browse|shop|try|look|scan|scour|hit up|hit|peruse|scroll|dig through|go through|searching|searched|see|search up)(?: up| on| in| at| through| over| around)*(?: the)? {STORE},? (?:for|four|or|far|fur|full|of|to find|to get|to see if they have)(?: any| some| a)? (?P<q>.+?){TAIL}$", (0, 1, 1)),
    (rf"^(?:over |down |up |while )?(?:on|at|in|from|off|with|using|through|via|inside|to) {STORE},? {POLITELY}(?:(?:{ASKING})\s+)+(?P<q>.+?){TAIL}$", (0, 1, 1)),
    (rf"^(?:what|which)(?: kinds?| types?| sorts?| brands?| styles?)?(?: of)? (?P<q>.+?) (?:does|do|did) {STORE} (?:have|sell|carry|got|stock|offer){TAIL}$", (1, 1, 2)),
    (rf"^what (?:does|do) {STORE} have (?:in|for|on sale for|in the way of) (?P<q>.+?){TAIL}$", (1, 2, 2)),
    (rf"^(?:how much|what) (?:does|do|is|are|would|will|did) {STORE} (?:charge|charging|want|sell|selling|ask|asking|have)(?: me)?(?: for)? (?P<q>.+?)(?: for)?{TAIL}$", (0, 1, 1)),
    (rf"^(?:what(?:'s| is| are) )?{STORE} (?:price|prices|pricing|deal|deals) (?:on|for|of) (?P<q>.+?){TAIL}$", (0, 1, 1)),
    (rf"^(?:(?:see|check|find out|tell me|look up|show me)\s+)?(?:what|how much) {STORE} (?:wants?|asks?|charges?|gets?|has|sells?|is (?:asking|charging|getting|selling|wanting)|would charge|will charge) (?:for )?(?P<q>.+?)(?: for)?{TAIL}$", (0, 1, 1)),
    (rf"^(?:{IN_STORE}\s+)?(?P<q>.+?) (?:check|try|look at|look on|maybe try|maybe check|go with|see) {STORE}{TAIL}$", (1, 2, 2)),
    (rf"^(?P<q>(?!(?:i|we|he|she|they|you|it|that|this|what|how|why|who|when|yes|no|ok|okay|well|so)\b).+?), (?:(?:check|try|look (?:at|on|in)|maybe(?: check| try)?|go with|use|at|from|on)\s+)?{STORE}{TAIL}$", (1, 2, 2)),
    (rf"^(?:have|get|let) {STORE} (?:deliver|send|ship|bring)(?: me| us)? (?P<q>.+?){TAIL}$", (1, 2, 2)),
    (rf"^(?:{ASKING}\s+)?(?:some |any |the |a )?\x01's (?P<q>.+?){TAIL}$", (1, 2, 2)),
    (rf"^{ASKING}\s+(?P<q>.+?) (?:that|it|add|at the|a|and|out|app|had|act|ad|as|of|to|for|off the) {STORE}{TAIL}$", (2, 2, 9)),
    (rf"^(?P<q>(?!(?:i|we|he|she|they|you|it|that|this|what|how|why|who|when|the best way|my|turn|switch|put|set)\b).+?) (?:at|from|over at|down at|at the) {STORE}{TAIL}$", (1, 2, 2)),
    (rf"^(?P<q>(?!(?:i|we|he|she|they|you|it|that|this|what|how|why|who|when|the best way|my|turn|switch|put|set)\b).+?) {PREP} {STORE}{TAIL}$", (2, 2, 2)),
    (rf"^{STORE},? (?:(?:please|can you|could you) )?(?:search|look|shop|find|browse|get|show|check)(?: me)?(?: up)?(?: for)? (?P<q>.+?){TAIL}$", (1, 2, 9)),
    (rf"^{STORE},? (?:for )?(?P<q>.+?){TAIL}$", (1, 2, 9)),
    (rf"^(?:{IN_STORE}\s+)?(?P<q>(?!(?:i|we|he|she|they|you|it|that|this|how|why|who|when|my)\b).+?) {STORE}{TAIL}$", (2, 9, 9)),
    (rf"^(?!(?:i|we|he|she|they|you|my|no|yes|not|why|how|what|when)\b)[\w']+(?: [\w']+)? {STORE},? (?:(?:and )?(?:search|look|shop|find|browse)(?: me)? )?(?:for )?(?P<q>.+?){TAIL}$", (1, 2, 9)),
]]
BRANDED_GOODS = {n for n in STORES if n not in known.RETAILERS}  # "a Titleist driver at Gulf Galaxy": Titleist is the thing, not the store
RETAILER = known.RETAILERS  # shops that sell many brands: "find Walmart TVs" means Walmart, but "find Nike shoes" could be anywhere
BRANDED = re.compile(rf"^{ASKING}\s+(?:some |any |the |a )?\x01 (?P<q>.+?){TAIL}$", re.I)
COMPARE = re.compile(rf"^compare (?:the )?(?:prices? (?:of|on|for) |cost of )?(?:(?P<q1>.+?) (?:prices? )?(?:at|on|from|between|in|with) )?{STORE}(?: (?:prices? )?(?:for|on|of|when it comes to) (?P<q2>.+?))?{TAIL}$", re.I)
CHEAPER = re.compile(rf"^(?:which|who|what|where)(?:'s| is| has| are|)?(?: the)? (?:cheaper|cheapest|better|best)(?: prices?| deals?)?(?: on| for)?(?: (?P<q1>.+?))?[\s,]+(?:at |between |from |on )?{STORE}(?: (?:for|on) (?P<q2>.+?))?$", re.I)
DEAL_WORDS = r"(?:(?:student|military|senior|teacher|employee|first responder|veterans?) discounts?|weekly (?:add|app|at)|weakly (?:ad|add)|deals?|sales?|coupons?(?: codes?)?|promo codes?|discount codes?|discounts?|specials?|bogos?(?: deals?)?|weekly ad|weekly ads|weekly specials|flyer|circular|clearance|rollbacks?|rebates?|black friday(?: deals)?|cyber monday(?: deals)?)"
DEALS = re.compile(rf"^(?:(?:[\w']+ )?(?:let|left|up|of|a) )?(?:(?:anything|something|stuff|items|browse|look at|shop|what|don't they have|isn't there|aren't there|are there|is there|any|find|show|get|look for|what(?:'s| are| is)|got|have|do they have|does|me|the|some|on|good|pull up|open|check|for|see)\s+)*(?:(?P<a>{DEAL_WORDS}|on sale) (?:at|for|from|on|in) {STORE}|{STORE} (?:have )?(?:any |some )?(?:have )?(?P<b>{DEAL_WORDS})){TAIL}$", re.I)
INFO_WORDS = r"(?:(?:membership|subscription) (?:price|cost|fee)s?|return policy|returns?|refund policy|gift ?cards?|customer service|phone number|credit card|membership|menu|catalog(?:ue)?|warranty|price match(?:ing)?|registry|rewards(?: program)?|pharmacy|optical|tire center|gas prices?|student discount|military discount|size chart|catering|nutrition(?: facts)?|calories|careers|jobs|delivery|pickup|curbside(?: pickup)?|holiday hours|app)"
WHERE_WORDS = r"(?:(?:store )?locator|locations?|near me|nearby|around here|address|directions|hours|store hours|opening hours)"
STORE_INFO = re.compile(rf"^(?:(?:pull up|open|show me|find|get|go to|what(?:'s| is)|check|see|look up|bring up|the|a|me|does|have|do)\s+)*(?P<n>[\x01\x02\x03])(?:'s|s)? (?:have )?(?:a |an |the )?(?:(?P<info>{INFO_WORDS})|(?P<where>{WHERE_WORDS})){TAIL}$", re.I)
INFO_FOR = re.compile(rf"^(?:(?:pull up|open|show me|find|get|go to|what(?:'s| is)|check|see|look up|bring up|me|the|a)\s+)*(?P<info>{INFO_WORDS}|{WHERE_WORDS}) (?:for|at|of|to) (?:the |my )?(?P<n>[\x01\x02\x03])(?:'s|s)?{TAIL}$", re.I)
CART_PAGE = re.compile(r"^(?:(?:go to|open|show me|take me to|view|pull up|see|check|bring up|let me see|what's in|what is in|back to)\s+)+(?:my |the |our )?(?:(?P<s>\x01)(?:'s|s)? )?(?:shopping )?(?:cart|basket|buggy|shopping bag|bag|trolley)(?: (?:at|on|from|in) (?P<at>\x01))?$", re.I)
ORDER_PAGE = re.compile(r"^(?:(?:go to|open|show me|take me to|view|pull up|see|check(?: on)?|bring up|let me see|track|where(?:'s| is| are))\s+)+(?:my |the |our )(?:(?:last|recent|past|previous|old) )?(?:(?P<s>\x01)(?:'s|s)? )?(?:orders?|order history|purchases|purchase history|past orders|packages?|deliver(?:y|ies))(?: (?:at|on|from|in|with) (?P<at>\x01))?$", re.I)

CART = re.compile(r"^(?:add|put|toss|throw|stick|drop|chuck|include|at|ad) (?P<q>.+?) (?:in|into|to|on|onto)(?: to)? (?P<whose>the |my |our |a )?(?P<which>.{0,20}? )?(?P<what>cart|basket|buggy|bag|trolley|carriage|order|bastet|card|car|kart)(?: (?:at|on|from) (?P<at>.+))?$", re.I)
HOURS = re.compile(rf"^(?:(?:what time|when|is|his|he's|has|as|us|are|this|it's|does|do|the|how late|how early|till when|until when|what are|what're|what|check if|see if)\s+)*(?P<n>[\x01\x02\x03])(?:'s|s)?(?: (?:near me|nearby|down the street|on [\w ]+))?(?: (?:hours|opened|opens?|close|closes|closing|opening|closed|still open|open till|open until|open late|gonna be open|going to be open|stay open|open on|closed on))(?: .{{0,20}})?$", re.I)

PLACE_WORDS = (
    r"(?:restaurants?|(?:coffee|sandwich|ice cream|barber|nail|repair|pawn|thrift|bike|tire|auto|body|smoothie|donut|doughnut|flower|gift|pet|book|shoe|golf|surf|skate|clothing|jewelry|antique|music|furniture|hardware|grocery|convenience|liquor|wine|drug|dollar|department|health food|craft|party|toy|electronics|appliance|mattress|sporting goods|outdoor|comic|game|video game|beauty supply|office supply|consignment|bridal|bait|butcher|cheese|cell phone|phone)[\s\-]?(?:shops?|stores?|salons?|places?)|"
    r"gas stations?|pharmac(?:y|ies)|drugstores?|supermarkets?|bakery|bakeries|delis?|cafes?|diners?|bars?|pubs?|brewer(?:y|ies)|winer(?:y|ies)|steakhouses?|pizzerias?|food trucks?|buffets?|gyms?|barbers?|barbershops?|hair ?salons?|salons?|nail salons?|spas?|massage places?|car wash(?:es)?|mechanics?|oil change(?: places?)?|tire shops?|dealerships?|car dealers?|hotels?|motels?|"
    r"atms?|banks?|post offices?|laundromats?|dry cleaners?|vets?|veterinarians?|dentists?|urgent cares?|movie theaters?|theaters?|cinemas?|bowling alleys?|arcades?|malls?|shopping centers?|outlet malls?|outlets?|outlet stores?|farmers markets?|flea markets?|markets?|golf courses?|driving ranges?|mini golf|putt putt|parks?|playgrounds?|dog parks?|beaches|libraries|library|airports?|car rentals?|storage units?|"
    r"taco places?|pizza places?|burger places?|wing places?|sushi places?|chinese places?|mexican places?|italian places?|thai places?|breakfast places?|brunch places?|brunch spots?|lunch spots?|breakfast spots?|dinner spots?|places? to eat|somewhere to eat|spots? to eat|place to eat|places? for (?:lunch|dinner|breakfast|brunch|dessert|coffee|drinks)|garden centers?|nurser(?:y|ies)|jewelers?|tailors?|seamstress|locksmiths?|plumbers?|electricians?|florists?|kitchens?|fast food|drive ?thrus?)")
PLACE_ASK = re.compile(
    rf"^(?:(?:find|show|get|where(?:'s| is| are)|take|pull up|look up|is there|are there|any|what(?:'s| is| are)|i need|we need|i want|i'm looking for|looking for|search for|look for|know|do you know|know of|recommend|suggest|got|can|could|i|we|you|find|get to|some|me|us|a|an|the|good|great|nice|best|cheap|decent|new|other|different|local|nearest|closest|nearby|top rated|highest rated|open|24 hour|\d-star|"
    rf"american|italian|mexican|chinese|japanese|thai|indian|french|greek|korean|vietnamese|mediterranean|spanish|cuban|southern|soul food|seafood|vegan|vegetarian|bbq|barbecue|sushi|ramen|taco|pizza|burger|steak|breakfast|brunch|fancy|romantic|family|kid friendly|dog friendly|outdoor|rooftop|sports|public|private|used|to|for)\s+)*(?P<q>{PLACE_WORDS})(?P<where>(?: (?:that(?:'s| is| are| serves?| has| have| sells?)|with|which|who|serving|open|in|near|around|on|by|at|close|down|within|nearby|here|downtown|for|to|right|still)\b.*)?)$", re.I)
PLACE_NOUN = (
    r"(?:restaurants?|steak ?houses?|cafes?|diners?|pizzerias?|bakery|bakeries|pharmac(?:y|ies)|brewer(?:y|ies)|grocery stores?|gas stations?|coffee shops?|sandwich shops?|ice cream (?:shops?|places?|parlors?)|hardware stores?|mechanics?|auto(?: repair)? shops?|repair shops?|barber ?shops?|nail salons?|hair salons?|car wash(?:es)?|dentists?|urgent cares?|"
    r"(?:pizza|taco|burger|wing|sushi|breakfast|brunch|lunch|dinner|dessert|seafood|bbq|barbecue|chicken|mexican|italian|chinese|thai|indian|korean|japanese|greek|food|donut|coffee|ice cream|smoothie|sandwich|ramen|noodle|steak|vegan) (?:places?|spots?|joints?|restaurants?|bars?)|"
    r"(?:places?|spots?|somewhere|someplace|anywhere)(?= (?:to (?:eat|get|have|buy|drink|grab|go (?:eat|and eat)|order|stay|park|watch)|for|(?:that|which) (?:serves?|sells?|has|have|does|do|makes?|fix(?:es)?|repairs?)|with (?:good|great|the best|really good|a))\b)|"
    r"plumbers?|electricians?|locksmiths?|handyman|roofers?|movers?|tailors?|florists?|jewelers?|optometrists?|eye doctors?|pediatric dentists?|vets?|laundromats?|dry cleaners?|tow trucks?|storage units?|(?:phone|screen|computer|laptop|shoe|watch|appliance|ac|a c) repair(?: shops?| places?)?)")
PLACE_LOOSE = re.compile(rf"^(?:{NEED}|find(?: me| us| out)?|finding(?: me| us)?|show me|look(?:ing)?(?: for| up)|search(?:ing)? for|know(?: of)?|where(?:'s| is)|is there|are there|any|recommend(?: me)?|suggest(?: me)?|take (?:me|us) to|(?:go|going|get|getting) to|want|need|like|(?=(?:somewhere|someplace|anywhere|a (?:good |nice |great )?(?:place|spot)|any (?:good )?(?:places?|spots?))\b))\s*(?P<q>(?:(?:a|an|some|any|the|out a|me a)\s+)?(?:[\w'\-]+ ){{0,4}}?{PLACE_NOUN}(?: .+)?)$", re.I)
NEAREST = re.compile(r"^(?:(?:find|show|get|where(?:'s| is| are)|with|were|we're|wears|worse|take|pull up|look up|is there|are there|what(?:'s| is)|how far(?: away)? is|directions to|go to|navigate to|map)(?: me| us)?(?: up)?(?: to)? )?(?:the |a |any )?(?:nearest|closest|closet|local) (?P<q>.+?)(?: (?:to me|near me|around me|around here|from here|by me|right now|open now|that's open))*$", re.I)
NAMED_NEAR = re.compile(rf"^(?:(?:is there|are there|where(?:'s| is| are)|find|show|get|any|look up|pull up|search for|look for|me|a|an|the|some|do (?:we|they|you) have)\s+)*(?P<n>[\x01\x02\x03])(?:'s|s)?(?: stores?| locations?| restaurants?)? (?P<where>near me|nearby|around here|close by|near here|in town|around me|close to me|(?:in|near|on|by|around|close to|off) (?!stock|sale|store)[\w' ]+)$", re.I)
CONTACT = re.compile(r"^(?:(?:what(?:'s| is)|find|get|show|look up|pull up|give|me|the|a|for|need|i)\s+)*(?:address|phone number|number|hours|location|contact info(?:rmation)?) (?:of|for|to|at) (?:the )?(?P<x>.+)$", re.I)
CALL = re.compile(r"^(?:call|ring|phone) (?:up )?(?:the |my )?(?P<x>.*[\x01\x02].*)$", re.I)
GO_THERE = re.compile(rf"^(?:how far(?: away)?(?: is| to)|how (?:do|can|would) i get to|how long (?:does it take |is the drive |will it take )?(?:to get )?to|(?:get |give |show |find )?(?:me )?directions to|navigate to|drive (?:me )?to|route to|map to|distance to|where(?:'s| is| are)) (?:the |a |my )?(?:nearest |closest |local )?(?P<n>[\x01\x02\x03])(?:'s|s)?(?P<where>(?: (?:on|in|near|by|at|from|around|off)\b[\w' ]+)?)$", re.I)

EAT = any_of(r"(?:i(?:'m| am) |we(?:'re| are) )?(?:craving|hungry for|in the mood for|jonesing for|dying for|feeling(?: like)?)", r"(?:i |we )?(?:(?:could|would) (?:really |totally |definitely |so |honestly |seriously )?(?:go for|eat|use)|(?:really |kinda |kind of )?feel like|could eat|(?:want|need|wanna) to eat|wanna eat|am feeling)(?: eating| having| getting| ordering)?", r"(?:let's|lets|let us) (?:get|do|order|grab|eat|go to|go get|hit|hit up|have)", r"(?:get|go) (?:pick up|grab|get)", r"i'll (?:have|take|do)", r"(?:can|could|may) i (?:get|have|please have|please get)", r"(?:have|do|eat|try|hit|hit up|grab)(?: some)?", r"go to", r"(?:place|start|put in|make|begin|placing|making|starting)(?: me| us)? (?:an?|my|another) (?:pick[\s\-]?up |delivery |take[\s\-]?out |online |food |coffee |pizza |lunch |dinner |drink )*(?:order|reservation)(?: for (?:pick ?up|delivery|takeout|take out))?(?: for)?")
FOOD_PATTERNS = [re.compile(p, re.I) for p in [
    rf"^(?:{EAT}|{BUY}|{WANT})\s+(?:(?P<q>(?!a? ?charts?\b).+?)\s+)?(?:from|at|off|off of|over at|on|to|with|in|for|form|front|of|through|by) {EATERY}{TAIL}$",
    rf"^(?:(?:go|head|run|swing by|stop by|get|drive|take me|hop|pull up|open|hit)(?: over| on| up)?(?: to| on| onto)? )?{EATERY}{AND_THEN} {POLITELY}(?:(?:{EAT}|{BUY}|{WANT})\s+)+(?P<q>.+?){TAIL}$",
    rf"^(?:{EAT}|{BUY}|(?:i|we)'d (?:like|love)|(?:i |we )?(?:want|need|wanna)|i'd like|gimme|get me|give me|bring me|pick(?: me)? up|(?:find|get)(?: me)?)(?: something| food| some| dinner| lunch| breakfast| a little)?(?: late night| good| quick| cheap| real| actual)?(?: on| from| at| to| for| form| front)? {EATERY}{TAIL}$",
    rf"^(?:place|start|put in|make|placing|making|starting|need|want|do)(?: me| us)? (?:an?|my|another) {EATERY} (?:(?:pick[\s\-]?up|delivery|take[\s\-]?out|mobile|online) )?(?:order|run)(?: for (?P<q>.+?))?{TAIL}$",
    rf"^(?:from|at|on) {EATERY},? {POLITELY}(?:(?:{EAT}|{BUY}|{WANT})\s+)+(?P<q>.+?){TAIL}$",
    rf"^(?P<q>(?!(?:i|we|he|she|they|you|it|that|this|what|how|why|who|when|is|are|was|my)\b).+?) from {EATERY}{TAIL}$",
]]
FOOD_ABOUT = re.compile(rf"^(?:(?:how much (?:is|are|does|for)|what(?:'s| is| are)|does|do|is|are|what)\s+)+(?:(?P<q>.+?) (?:at|from|on)? ?)?{EATERY}(?: (?:have|has|sell|serve|serves|got)(?: any| a)? (?P<q2>.+?))?(?: (?:cost|menu|right now|today))*$", re.I)

FLIGHT = re.compile(r"\b(?:flights?|plane tickets?|airline tickets?|airfares?|air fare|airplane tickets?)\b", re.I)
STAY = re.compile(r"\b(?:hotels?|motels?|hotel rooms?|resorts?|air ?bnbs?|vacation rentals?|places? to stay|somewhere to stay|bed and breakfasts?|beach house|cabin)\b", re.I)
TICKET = re.compile(r"\b(?:tickets?|(?:season|day|ski|park|annual|guest|museum|bus|train|lift|festival|weekend) pass(?:es)?)\b(?! (?:number|system|price target))", re.I)
MOVIE = re.compile(r"\b(?:movie tickets?|movie times?|movies?(?: are| is)? (?:playing|showing|out)|showtimes?|show times?|what(?:'s| is) playing (?:at|in|near)|tickets? (?:to|for) (?:a|the) movies?)\b", re.I)
RIDE = re.compile(
    r"^(?:(?:call|get|order|book|request|schedule|need|want|i need|i want|grab|hail|find|looking for|booking|ordering|getting|calling|set up|i'd like|i would like)(?: me| us| for)?(?: an?| the| some| another| shared| private| and| in| on| our)* (?P<r>uber(?: ?(?:x|xl|pool|black|comfort|share))?|lyft|cab|taxi)\b(?! (?:eats|on|stock|driver job))|"
    r"(?:call|get|order|book|request|schedule|need|i need|we need|i want|i'd like|i would like|find|(?:i'm |i am |we're )?looking for)(?: me| us)?(?: a| the) (?P<r2>ride)(?: (?:to|from|home|please|right now|now|tonight|for|at|on|with)\b.*)?$|(?:order|call)(?: me| us)? a (?P<r3>car)(?: (?:to|from|home|please|right now|right away|now|for)\b.*)?$)", re.I)
VEHICLE = re.compile(r"\b(?:(?:used|new|cheap|preowned|pre owned|certified) (?:\d{4} )?(?:cars?|trucks?|suvs?|vans?|minivans?|motorcycles?|boats?|jeeps?|vehicles?|toyota|honda|ford|chevy|chevrolet|bmw|mercedes|audi|nissan|hyundai|kia|tesla|lexus|subaru|mazda|dodge|ram|gmc|volkswagen|porsche)\b.*|(?:cars?|trucks?|suvs?|jeeps?|motorcycles?|boats?|campers?|rvs?) for sale\b.*|(?:rental car|car rental|rent a car)s?\b.*)", re.I)
HOUSING = re.compile(r"\b(?:(?:houses?|homes?|condos?|townhouses?|townhomes?|apartments?|land|lots?|duplex(?:es)?|studios?) (?:for (?:sale|rent)|to (?:buy|rent)|in|near|under|with)\b.*|(?:one|two|three|four|1|2|3|4)[\s\-]?bed(?:room)?s?\b.*|apartments?|a place to rent|rentals? (?:in|near)\b.*)", re.I)
RESERVE = re.compile(
    r"^(?:(?:i need|we need|i want|i'd like|need|want|looking for|i'm looking for|i am looking for|make|making|book|booking|get|getting|reserve|set up|schedule|place|find)(?: me| us)?(?: a| an| some| my)?(?: dinner| lunch| brunch| restaurant)? reservations?|(?:book|reserve|booking)(?: me| us)?(?: a| the| us a)? table|"
    r"(?:i need|we need|i want|i'd like|get|find)(?: me| us)? a table(?= (?:at (?!the (?:top|bottom|end|start)\b)[A-Zt]|for (?:\d+|two|three|four|five|six|seven|eight|ten)\b)))(?P<rest>(?: .+)?)$", re.I)


TO_CLAUDE = re.compile(  # signs of a statement, a thought or a job for Claude rather than a request to look something up
    r"\b(?:bought|went|was|were|had|spent|took|returned|saw|loved?|hated?|liked|ate|drove|worked|works|working|used to|yesterday|last (?:night|week|month|year|time)|ago|already|earlier|"
    r"how (?:do|does|did|can|should|would|long|many|is|are|to|come|about)|why|should|think|thinking|explain|write|wrote|draft|remind|compare|summari[sz]e|tell me|email|text|message|budget|recipes?|cook(?:ing)?|make|build|design|code|app|page|button|feature|reviews?|essay|story|"
    r"stocks?|shares?|earnings|invest(?:ing|ment)?|if i|because|instead of|than|favorite|orders?|refunds?|cancel|late|broken|jobs?|manager|employees?|ideas?|plan|help me (?:understand|write|decide)|calculate|total|average|percent|difference|better|worse|worth|legit|history|founded|owns?|owned|ceo|"
    r"change|changed|changing|update|updated|edit|fix|add|remove|delete|rename|move|replace|planner|spreadsheet|sheet|dashboard|widget|tracker|script|said|says|told|heard|asked|called|closed|crashed|isn't|doesn't|didn't|wasn't|won't|don't|can't|couldn't|not|never|no longer|i'm|i am|we're|you're|he's|she's|they're|it's|that's|there's|my|our|his|her|their|this|that|these|those|yours?)\b", re.I)
LITTLE_WORDS = set("at from on in off for to with by of the a an some any me us i we you they it is are has have and or find get look looking search see if there got want need let let's go going up out over about please can could would do does what which where who when how much many show pull bring check try buy order grab pick shop browse sell sells selling carry carries stock just now then also so but as be been will might need's want's like use using take give".split())


def by_cues(text, found):
    """When no pattern fits: a store, something you'd buy, and nothing that sounds like a message for Claude."""
    stores = [m for m in found if m.kind == "store" and m.sure is not False and (m.names[0] in RETAILER or re.search(rf"\b{PREP} (?:the )?$", text[:m.start], re.I))]
    if len(stores) != 1 or len(text.split()) > 16 or TO_CLAUDE.search(text) or FINANCE.search(text):
        return None
    store, best = stores[0], ""
    for part in (text[:store.start], text[store.end:]):
        words = re.sub(r"[^\w'$.\- ]", " ", part).split()
        for end in range(len(words), 0, -1):
            start = end
            while start > 0 and words[start - 1].lower() not in LITTLE_WORDS:
                start -= 1
            phrase = " ".join(words[start:end])
            if phrase and len(phrase.split()) <= 5 and product_level(phrase) == 2 and not NOT_GOODS.search(phrase):
                tail = re.match(r"(?: (?:for|under|in|with|size) [\w$ ]{2,24})?", " " + " ".join(words[end:]))
                phrase += (tail.group() if tail and not re.search(r"\bfor me\b", tail.group()) else "").rstrip()
                best = max(best, phrase, key=len)
                break
    return urls_for(store.names, item(best)) if best else None


def urls_for(names, query):
    pages = list(dict.fromkeys(store_url(n, query) for n in names))
    return pages[0] if len(pages) == 1 else pages[:4]


def level(sure):
    return 0 if sure else 1 if sure is None else 2


def good_query(query, need):
    """Is this a sensible thing to look for in a store?"""
    if not query or len(query.split()) > 12 or NOT_ITEMS.match(query) or FINANCE.search(query):
        return False
    return product_level(query) >= need if need else not NOT_GOODS.search(CUT.split(query)[0]) or product_level(query) > 0


MOVED = re.compile(  # "find boots at Belk under $80 in brown" -> "find boots under $80 in brown at Belk"
    rf"^(?P<a>(?!(?:stop|swing|run|head|go|hop|drive|drop|come|walk|roll|let's go|let's stop)\b(?: \w+)? ).+?) (?P<at>{PREP} {STORE})(?P<more>(?: (?:(?:for )?(?:under|below|less than|over|above|around|between|cheaper than) .+|in (?:a |an )?(?:size|{'|'.join('black white red blue navy green yellow orange purple pink brown gray grey beige tan cream gold silver khaki maroon teal camo'.split())}|small|medium|large|extra|x+l|leather|dark|light|bulk)\b.*|for (?:my|a|an|the|his|her|our|men|women|kids|boys|girls|him|her|them) .+|with .+|size .+))+)$", re.I)


def named_store(text, found, on_chart=False):
    """The page for a request that names a store, or None."""
    stores = [m for m in found if m.kind == "store"]
    for mention in stores:
        said = text[:mention.start] + S + text[mention.end:]
        if re.search(r"['’]s$", text[mention.start:mention.end]) and not re.search(r"^\s*$|^\s*(?:for|and|to|have|has|sell|website|store|app)\b", text[mention.end:]) and squeeze(text[mention.start:mention.end]) not in KNOWN:
            said = text[:mention.start] + S + "'s" + text[mention.end:]
        moved = MOVED.match(said)
        mention.said = f"{moved['a']}{moved['more']} {moved['at']}" if moved and S not in moved["more"] else said
    for mention in stores:  # compare two stores
        if len(mention.names) > 1:
            match = COMPARE.match(mention.said) or CHEAPER.match(mention.said)
            query = match and item(match["q1"] or match["q2"] or "")
            if query and good_query(query, 1):
                return urls_for(mention.names, query)
    for number, (pattern, need) in enumerate(STORE_PATTERNS):
        for mention in reversed(stores):
            match = pattern.match(mention.said)
            if not match:
                continue
            query = item(match["q"])
            if query == "" or S in query:
                continue
            if JOBS.match(query):
                return google(f"{mention.names[0]} careers")
            needed = need[level(mention.sure)]
            if needed == 9 and " " in text[mention.start:mention.end]:  # "find chips that food lions"
                needed = 2
            if good_query(query, needed):
                if on_chart and number >= 13 and product_level(query) < 2:
                    continue
                return urls_for(mention.names, query)
    for mention in stores:
        match = BRANDED.match(mention.said)
        if match and mention.names[0] in RETAILER and good_query(item(match["q"]), (1, 2, 9)[level(mention.sure)]):
            return urls_for(mention.names, item(match["q"]))
    return None


def named_any(text, found):
    """Deals, hours, carts, directions: things about a store, restaurant or place rather than something in it."""
    for mention in found:
        said = text[:mention.start] + MARK[mention.kind] + text[mention.end:]
        name = mention.names[0]
        match = mention.kind == "store" and CART_PAGE.match(said)
        if match and (match["s"] or match["at"]):
            return CARTS.get(name) or home(STORES[name][0])
        match = mention.kind == "store" and ORDER_PAGE.match(said)
        if match and (match["s"] or match["at"]) and name in ORDERS:
            return ORDERS[name]
        trusted = mention.sure is not False or name in FAMOUS
        match = trusted and DEALS.match(said.replace(E, S))
        if match:
            what = (match["a"] or match["b"]).lower()
            if "week" in what or "weak" in what or what in ("flyer", "circular") or (name == "publix" and what in ("on sale", "sales", "sale", "specials")):
                return WEEKLY_AD.get(name) or google(f"{name} weekly ad")
            return google(f"{name} {'deals' if what == 'on sale' else what}")
        match = HOURS.match(said)
        if match and (mention.sure is not False or name in FAMOUS):
            return maps(name + " near me")
        match = GO_THERE.match(said)
        if match and mention.sure is not False and not any(m is not mention and m.kind == "store" for m in found):
            if re.match(r"where", said, re.I):
                return maps(name + (match["where"] or " near me"))
            start = re.match(r" from (?!(?:here|me|my (?:house|place|apartment|location)|home)$)(?P<p>.+)", match["where"] or "", re.I)
            if start and not (re.fullmatch(CITIES, start["p"], re.I) or a_real_place(start["p"]) or re.fullmatch(r"(?:the |my )?(?:airport|office|beach|mall|campus|hotel|train station|bus station)|work|school|downtown(?: \w+)?", start["p"], re.I)):
                return None  # "how far is Tesla from its all-time high?"
            return directions(name) + "&" + urlencode({"origin": town(start["p"])}) if start else directions(name + (match["where"] or ""))
        match = STORE_INFO.match(said) or INFO_FOR.match(said)
        if trusted and len(said.split()) <= 9 and (re.search(r"^which [\x01\x02\x03](?:'s)? (?:is|are)? ?(?:the )?(?:closest|nearest|near)|\b(?:closest|nearest) (?:one|to me)\b|\bparking\b", said, re.I) or CALL.match(said) or CONTACT.match(said)):
            return maps(re.sub(r"\s+", " ", re.sub(r"^.*?(?=[\x01\x02\x03])", "", said).replace(MARK[mention.kind], name)) if re.search(r"[\x01\x02\x03](?:'s)? (?:on|in|near|by|downtown|at)\b", said) else name + " near me")
        fee = trusted and re.match(rf"^(?:how much (?:is|does|for)|what(?:'s| is| does)|price of) (?:the price of |the cost of )?(?:a |an |the )?[{S}{E}{P}](?:'s)? (?P<w>(?:gold |executive |plus |prime |premium |annual |monthly )?(?:membership|subscription|plan|pass|card))(?: (?:cost|a year|a month|per year|per month|run))*$", said, re.I)
        if fee:
            return google(f"{name} {fee['w']} cost")
        if match and trusted:
            groups = match.groupdict()
            info = groups.get("info")
            if groups.get("where") or (info and re.match(WHERE_WORDS, info, re.I)):
                return maps(name + " near me")
            return google(f"{name} {info}")
        if trusted and re.match(rf"^(?:find|locate|get me to|i need|show me)(?: me)? (?:a|an) [{S}{E}{P}]$", said, re.I):
            return maps(name + " near me")
        match = NAMED_NEAR.match(said)
        if match and not any(m is not mention and m.kind == "store" for m in found) and (mention.sure or mention.sure is None or re.search(r"near me|nearby|around", match["where"], re.I)):
            where = match["where"]
            return maps(f"{name} {'near me' if re.match(r'(?:near(?:by| me| here)|around|close|in town)', where, re.I) and not re.match(r'(?:near|around|close to) (?!me|here)', where, re.I) else where}")
    return None


def named_food(text, found):
    for mention in [m for m in found if m.kind == "food"]:
        said = text[:mention.start] + E + text[mention.end:]
        name = mention.names[0]
        for number, pattern in enumerate(FOOD_PATTERNS):
            match = pattern.match(said)
            if not match:
                continue
            query = item(match.groupdict().get("q") or "")
            if query and (NOT_ITEMS.match(query) or FINANCE.search(query) or NOT_GOODS.search(query)):
                continue
            if not mention.sure and query and not (is_dish(query) or product_level(query)):  # "take the subway"
                continue
            if mention.sure is False and not query:
                continue
            return home(RESTAURANTS[name])
        match = FOOD_ABOUT.match(said)
        if match and mention.sure is not False:
            query = item(match["q"] or match["q2"] or "")
            if re.search(r"\bmenu\b", query, re.I):
                return google(f"{name} menu")
            if query and not NOT_ITEMS.match(query) and not FINANCE.search(query) and (is_dish(query) or product_level(query) or re.search(r"\bcost|how much|menu|\x02 (?:have|sell|serve)", said, re.I)):
                return google(f"{name} {query}" + (" price" if re.search(r"how much|\bcost", said, re.I) else " menu"))
            if (not query or re.search(r"\bmenu\b", query, re.I)) and re.search(r"\bmenu\b", said, re.I):
                return google(f"{name} menu")
    return None


def travel(text):
    """Flights, hotels, tickets, cars, homes and tables: each has its own best place to look."""
    if re.search(r"\bcheck(?:ing|ed)? (?:me |us )?in\b.*\b(?:flight|hotel|airbnb|plane)\b", text, re.I):
        return None  # that one's booked already
    asked = re.match(rf"^(?:{BUY}|{WANT}|{WHERE}|{COST}|book|reserve|rent|get me on|i need|we need|find|any)(?: me| us)?\s+(?P<q>.+)$", text, re.I)
    ride = RIDE.match(text)
    if ride:
        return home(PLACES["lyft"] if (ride["r"] or "").lower() == "lyft" else PLACES["uber"])
    table = RESERVE.match(text)
    if table and not re.search(r"\b(?:hotel|room|car|flight|meeting|call|doctor|dentist|appointment|rows?|columns?|contents|data)\b", text, re.I):
        rest = re.sub(r"\b(?:tonight|tomorrow(?: (?:night|evening|morning))?|today|this (?:\w+day|weekend|evening)|(?:on |for )?(?:next )?(?:mon|tues|wednes|thurs|fri|satur|sun)day(?: night| evening)?|(?:at|for|around) \d[\w:. ]*|(?:at|for|around) (?:one|two|three|four|five|six|seven|eight|nine|ten)(?: (?:people|thirty|o'?clock|pm|p m))*|for \w+ people|please)\b", "", table["rest"], flags=re.I)
        where = re.search(r"\b(?:at|to|for|in|with) (?P<w>[\w'& \-]{3,45})", rest)
        where = re.sub(r"^(?:a|an|the|some) (?=.*\brestaurants?\b)", "", re.sub(r"\s+", " ", where["w"]).strip(), flags=re.I) if where else ""
        if re.match(r"(?:the |that |this |my )?(?:first|second|third|other|last|same|that|this|it|both|one|usual)\b", where, re.I) or table["rest"] == "" and re.search(r"\bthe table\b", text, re.I):
            return None
        return google(f"{where} reservations") if where and not re.fullmatch(r"(?:a |the )?(?:restaurant|place|me|us|dinner|lunch)", where, re.I) else google("restaurant reservations near me")
    if re.search(r"\b(?:average|total cost|each|how many|calculate|percent)\b", text, re.I):
        return None
    film = re.match(r"^(?:see|watch|catch|go see|go to see|find|where(?:'s| is)|(?:i |we )?(?:want|like|love) to see|tickets? (?:to|for)|showtimes? for|times? for)(?: me)? (?:the |that |a )?(?:new )?(?:movie|film)(?: called| named)? (?P<m>[A-Z\d].+?)(?: (?:in theaters?|tonight|today|tomorrow|at .+|this .+|near me))*$", text)
    if film:
        return google(f"{film['m']} showtimes")
    if MOVIE.search(text) and (asked or re.match(r"^(?:what|when|which|where|show|find|movie|check|look|any|pull)", text, re.I)) and len(text.split()) <= 14:
        named = re.search(r"\b(?:tickets?|showtimes?|times?|showings?) (?:to|for|of) (?!(?:a|the) movies?$)(?!tonight|today|tomorrow|this)(?P<m>.+)$", text, re.I)
        theater = re.search(r"\bat (?:the )?(?P<t>(?-i:[A-Z])[\w' ]+?)(?: (?:tonight|today|tomorrow|this weekend))?$", text)
        if theater and not named:
            return google(f"movies playing at {theater['t']}")
        return google(f"{item(named['m'])} showtimes" if named and not re.match(r"(?:a|the) movie", named["m"], re.I) else "movies playing near me")
    if re.match(r"^(?:fly|flying|travel) (?:to|from) \w+", text, re.I) and len(text.split()) <= 8:
        return "https://www.google.com/travel/flights?" + urlencode({"q": "flights " + re.sub(r"^\w+ ", "", text)})
    if re.match(r"^(?:rent|book|get|find|i need|reserve)(?: me| us)? a (?:rental )?(?:car|truck|van) (?:in|at|for|from) ", text, re.I) and re.search(r"^rent|rental", text, re.I):
        company = next((m for m in mentions(text) if m.sure and re.search(r"\b(?:from|at|with|through)\s+(?:the )?$", text[:m.start], re.I)), None)
        if company:
            return home(STORES[company.names[0]][0] if company.kind == "store" else PLACES[company.names[0]] if company.kind == "place" else RESTAURANTS[company.names[0]])
        return google("rental cars " + re.sub(r"^.*?\b(?:car|truck|van) ", "", text, flags=re.I))
    flight = re.search(r"\b(?:cheap |cheapest |last minute )?(?:flights?|plane tickets?) (?:to|from) (?-i:[A-Z])[\w' ]+$", text, re.I)
    if flight and len(text.split()) <= 12 and not re.search(r"\b(?:how long|delayed|status|cancel|refund|missed|landed|write|email|my flight|booked|wrote)\b", text, re.I):
        return "https://www.google.com/travel/flights?" + urlencode({"q": flight.group()})
    event = re.search(r"\b(?P<e>(?-i:[A-Z])[\w']+(?: (?-i:[A-Z\d])[\w']*){0,3} tickets)\b", text)
    if event and event.start() > 0 and len(text.split()) <= 9 and re.match(r"^(?:is|are|any|get|find|who|where|how much|what|see|show|check|look|got|do)\b", text, re.I) and not re.search(r"\b(?:support|jira|help ?desk|open|closed|write|my)\b", text, re.I):
        return google(event["e"])
    if not asked:
        bare = re.match(r"^(?:\d+|two|three|four|five|six|a couple(?: of)?) tickets? (?:to|for)\b|^(?:used|new|cheap) .+ for sale\b", text, re.I) or re.match(r"^(?:cheap |cheapest |last minute )?(?:flights?|plane tickets?|hotels?|houses? for sale|homes? for sale|apartments? for rent|used cars?|tickets?) (?:to|from|in|near|for|under)\b", text, re.I)
        if not bare:
            return None
    query = item(asked["q"]) if asked else text
    if not query or NOT_ITEMS.match(query) or NOT_GOODS.search(CUT.split(query)[0]) or len(query.split()) > 14 or re.search(r"\b(?:database|system|jira|support ticket|speeding|parking ticket|lottery|website|code|excel)\b", query, re.I):
        return None
    if FLIGHT.search(query) and not re.search(r"\b(?:flight (?:of|simulator|club|suit|time|path|number|attendant)|status|track|how long)\b", query, re.I):
        return "https://www.google.com/travel/flights?" + urlencode({"q": query})
    if STAY.search(query):
        return "https://www.google.com/travel/search?" + urlencode({"q": query})
    if TICKET.search(query):
        return google(query)
    if VEHICLE.search(query) or HOUSING.search(query) and not re.search(r"\b(?:stocks?|index|market|rates?|prices)\b", query, re.I):
        return google(query)
    return None


SIDE_NOTE = re.compile(  # sentences that only set the scene
    r"^(?:(?:hi|hello|hey|yo|yes|yeah|yep|ok|okay|sure|alright|please|thanks|thank you|assistant|there|so|well|good (?:morning|afternoon|evening|day)|how(?:'s it going| are you)(?: doing)?(?: today)?|what's up|quick question|i have a (?:quick )?question|can you help(?: me)?(?: out)?|i need (?:your |some )?help)[\s,]*)+$|"
    r"^(?:(?:so|well|yeah|okay|hey|hi)[\s,]+)*(?:i|we)(?:'m|'re| am| are) (?:(?:so|really|pretty|very|getting|kinda|a little|super|feeling) )*(?:hungry|starving|thirsty|bored|cold|hot|tired|sick|on the way|in a hurry|broke|running late|out)$|"
    r"^(?:so |well )?(?:i|we)(?:'m|'re| am| are) (?:(?:currently|over|right|down|here|outside|staying|just) )*(?:in|at|near|by|around|outside|downtown|close to|on) (?P<where>[\w' ,]+)$|"
    r"^(?:(?:and|just) )?(?:for (?:just )?(?:me|us|one|two|three|four|five|six|\d+)(?: people)?|no \w+(?: or \w+)?|that's (?:it|all)|as soon as possible|asap|right now|tonight|today|just one(?: \w+)?|real quick|my treat|if you can|do you (?:guys )?have any specials(?: today)?)$", re.I)
PREFER = re.compile(r"^(?:(?:and|but|maybe|preferably|probably|something like|just) )*(?:i(?:'m| am) thinking(?: of| about| maybe)?|maybe|preferably|i(?:'d| would) (?:prefer|like|want|love)(?: to have)?|i want(?: it to be)?|i like|i need|something like|how about|let's do|we should get)?(?: some| a| an)?\s*(?P<x>[\w'&\- ]{3,40})$", re.I)


def sentences(text, symbols, on_chart):
    """"I'm hungry. I'm in Boulder. Find me some tacos." -> tacos in Boulder."""
    parts = [p.strip(" ,.?!") for p in re.split(r"(?<=[.?!])\s+", text) if p.strip(" ,.?!")]
    if len(parts) == 1:
        clause = re.match(r"^(?P<a>[^,]{3,40}?(?:, [A-Z][\w ]+?)?),? (?:(?:and|so|but) )?(?P<b>(?:i|we|can|could|would|please|find|get|order|show|let's)\b.+)$", parts[0], re.I)
        if clause and SIDE_NOTE.match(clause["a"].strip(" ,")) and not re.fullmatch(r"(?:hi|hello|hey|yes|ok|okay|so|well)[\s,]*", clause["a"], re.I):
            parts = [clause["a"].strip(" ,"), clause["b"]]
    if not 2 <= len(parts) <= 4 or len(text.split()) > 30:
        return None
    where = next((m["where"] for m in map(SIDE_NOTE.match, parts) if m and m.groupdict().get("where")), None)
    asks = [p for p in parts if not SIDE_NOTE.match(p)]
    if not asks or len(asks) > 2:
        return None
    page = None
    if len(asks) == 2:  # "I need a coffee. I'm thinking Starbucks."
        first, second = shop(asks[0], symbols, on_chart), PREFER.match(asks[1])
        elsewhere = isinstance(first, str) and follow_up(asks[1], first, 0)  # "Can you find me a lamp? Try Target."
        if elsewhere:
            return elsewhere
        if not first or not second or isinstance(first, list):
            return None
        x = second["x"].strip()
        found = [m for m in mentions(x) if m.kind == "food" and m.sure is not False]
        if not found and not is_dish(x) and not product_level(x):
            return None
        page = home(RESTAURANTS[found[0].names[0]]) if found else shop("order " + x, symbols, on_chart) if is_dish(x) else first
    else:
        page = shop(asks[0], symbols, on_chart)
    if page and where and isinstance(page, str) and page.endswith("near+me") and not re.search(r"\b(?:home|work|the (?:mood|car|house|gym|office))\b", where, re.I):
        page = page[:-len("near+me")] + quote_plus("in " + re.sub(r",", "", where))
    elif page and where and isinstance(page, str) and re.search(r"google\.com/travel/search\?q=\w+$", page):
        page += quote_plus(" in " + re.sub(r",", "", where))
    return page


NOT_ABOUT_IT = re.compile(  # said after the store's name, and not about the thing: "...on Amazon because mine ripped"
    r"\b(?:is|are|was|were|because|cause|so|if|when|while|to|i|i'm|i'll|i've|we|you|it|they|he|she|my|your|have|has|need|want|can|could|would|should|do|does|did|get|go|let|tell|show|what|where|who|how|why|which|sort|open|play|search|look|find|compare|same|and|then|or|near|me|this|that|them|these|those)\b", re.I)
JUST_TALK = set("please now today tonight thanks thank right maybe actually just quickly real quick for the a an in with of com website site app store online instead too also again".split())


def shop(text, symbols=(), on_chart=False):
    """The same, with what you said about it after the store's name: "a dress shirt on Amazon slim fit white under 40"."""
    there = re.search(r"^(?P<x>.*\S (?:on|at|from) (?P<s>amazon|e ?bay|walmart|target|etsy|best buy|costco|home depot|lowe'?s))(?P<r>(?: [\w$-]+){1,4})$", text.strip(" .?!"), re.I)
    if there and len(mentions(there["x"])) > 1 and not NOT_ABOUT_IT.search(there["r"]):  # "Titleist Pro V1s on Amazon yellow": a brand that has a store of its own, and that's not the one you named
        found = shop_as_named(there["x"], symbols, on_chart)
        store, query = (last_search(found) or ("", "")) if isinstance(found, str) else ("", "")
        if store and squeeze(store) == squeeze(there["s"]):
            return search_again(store, f"{query}{there['r']}")
    found = shop_as_named(text, symbols, on_chart)
    store, query = (last_search(found) or ("", "")) if isinstance(found, str) else ("", "")
    day = re.search(r"\b(?:for|on|this|next) (?:this |next )?(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day|weekend|week|month)(?: night| afternoon| morning)?\b|\b(?:tomorrow|tonight)\b", text, re.I) if isinstance(found, str) and re.match(r"https://www\.google\.com/search\?q=[^&]*tickets$", found) else None
    if day and plain(day[0]).split()[-1] not in plain(unquote_plus(found)).split():
        return found + "+" + quote_plus(day[0])  # "Clemson tickets for Saturday"
    if not store or not query:
        return found
    named = [mention for mention in mentions(text) if store in mention.names]
    after = text[named[-1].end :] if len(named) == 1 else ""
    after = re.sub(r"\s+", " ", re.sub(r"[,;]+", " ", re.sub(r"^(?:'s|\u2019s|\.com)", "", after))).strip(" .?!")
    words = after.split()
    while words and words[0].lower() in JUST_TALK - {"in", "with"}:
        words = words[1:]
    while words and words[-1].lower() in JUST_TALK:
        words = words[:-1]
    known = plain(query).split()
    if not words or len(words) > 9 or NOT_ABOUT_IT.search(" ".join(words)) or all(word in known or word in JUST_TALK for word in plain(" ".join(words)).split()):
        return found
    more = [word for word in words if plain(word) not in known or re.fullmatch(r"[$\d.]+", word)]
    price = PRICE.search(" ".join(words))
    return search_again(store, f"{PRICE.sub('', query).strip() if price else query} {' '.join(more if not price else [word for word in words if plain(word) not in plain(PRICE.sub('', query)).split()])}".strip())


def shop_as_named(text, symbols=(), on_chart=False):
    """Returns the page to open if this is a shopping request (a list for several stores), otherwise None."""
    if re.match(r"google (?!(?:pixel|home|nest|maps?|chromecast|tv|watch|fit|glass|one|play|store|phones?|ads?|docs|drive|speakers?)\b)", text, re.I):
        return None  # "google golf courses near Savannah" is a web search
    if re.match(r"(?:so |and |hey )*(?:how (?:much|expensive|cheap) (?:is|are|does)|what(?:'s| is| are)(?: the)? (?:prices?|cost) (?:of|for)) (?:the |a gallon of )?(?:gas|gasoline|diesel)(?: (?:cost|going|prices?|right|now|today|around|near|in|at|here|these)\b.*)?$", text.strip(" .?!"), re.I):
        return None  # that's at the pump, not in a store
    if re.match(r"(?:so |and |hey )*how (?:much|many) (?:[\w'%]+ ){0,3}?(?:is|are|do i have|have i got|have i)\b.*\b(?:left|remaining|used|taken|free|got)\b", text, re.I) and re.search(r"\bmy\b|\bi\b", text, re.I):
        return None  # "how much room is left on my phone"
    if FOR_ASSISTANT.match(text) or re.search(
            r"\b(?:declined|in (?:my|this|the|that) (?:notes?|docs?|document|file|folder|e?-?mails?|inbox|chat|code|sheet|spreadsheet|table|dashboard|conversation|thread|essay)|my (?:debit |credit |visa )?card|fraud\w*|transactions?|my (?:\w+ )?(?:reservations?|bookings?|calendar|schedule|agenda|account|statement|luggage|baggage)|(?:have|did|do|had) (?:i|we) (?:\w+ )?(?:spen[dt]|spending)|(?:i|we) (?:have |did |do )?spen[dt]|afford|wait times?|how (?:long|busy|much (?:time|longer|sleep|water|of (?:my|the|a))))\b|"
            r"^buy(?:ing)? (?:versus|vs|or|and)\b", text, re.I) and not re.search(r"\bhow long (?:is|does|will|would) (?:it|the (?:drive|walk|trip))\b", text, re.I):
        return None
    parts = [part.strip(" ,.?!") for part in re.split(r"(?<=[.?!])\s+", text) if part.strip(" ,.?!")]
    page = sentences(text, symbols, on_chart) if re.search(r"[.?!]\s+\S|^(?:so |hey |hi )?(?:i|we)(?:'m|’m|'re| am| are)\b.*\b(?:and|so|i|can|could)\b", text, re.I) else None
    if page:
        return page
    clause = re.match(r"^(?P<a>(?!(?:what|which|why|how|should|is|are|do|does|did|who|when|can|could|if|write|make|add|put)\b)[^,;]{4,70})[,;.!]+ (?P<b>(?:(?:so|then|and|please|can you|could you|just|now) )*(?:find|get|pull up|look up|look for|search|show me|order|check|try|open|go to|take me|buy|grab|shop)\b[^,;?]+)[.!?]*$", text, re.I)
    if clause and not re.match(r"^(?:(?:so|well|ok|okay|hey|and|but|oh|man|dude|ugh|yeah),? )*(?:i|i'm|i've|i'd|we|we're|we've|my|our|the|his|her|it|it's|there|there's|whatever|got|just|no|all)\b", clause["a"], re.I) or clause and re.search(r"\b(?:tabs?|safari|you ?tube|google|chat|chart|browser|window|page|site)\b", clause["a"], re.I):
        clause = None  # "Head over to YouTube, find Tiger Woods" is a place to go, not a remark
    if clause and not name_of(clause["a"]) and not re.search(r"\b(?:tell me|explain|write|because|if)\b", clause["a"], re.I) and (not re.match(rf"^(?:{WANT}|{BUY}|on|at|in|from)\b", START.sub("", clause["a"]), re.I) or re.search(r"\b(?:something|anything|somewhere)\b", clause["a"], re.I)):
        there = SIDE_NOTE.match(clause["a"].strip(" ,"))  # "I'm in Aurora, find me a good burger"
        there = there and there.groupdict().get("where")
        page = there and not re.search(r"\b(?:in|near|at)\b", clause["b"]) and not mentions(clause["b"]) and shop(f"{clause['b']} in {there}", symbols, on_chart) or shop(clause["b"], symbols, on_chart)
        if page:
            return page
    if clause and name_of(clause["a"].split()[-1]) and not mentions(clause["b"]) and re.search(r"\b(?:on|at|from)\s+[\w']+$", clause["a"], re.I):
        page = shop(f"{clause['b']} at {name_of(clause['a'].split()[-1])}", symbols, on_chart)
        if page:
            return page
    if len(parts) > 1:  # "Go to Walmart. Search for towels." is one request; "I want a phone. What should I look for?" is a question
        if any(re.match(r"(?:what|which|why|how|should|is|are|do|does|did|who|when)\b", part, re.I) for part in parts[1:]) and not name_of(parts[0]):
            return None
        text = ", ".join(parts)
    last = re.match(r"^(?P<q>.{3,60}?)\s*[,.]\s*(?:(?:maybe )?(?:at|check|try|from|on|use|look (?:at|on)|go with)\s+)?(?P<s>[^,.]{2,30}?)[.?!]*$", text, re.I)
    if last and name_of(last["s"]) and not name_of(last["q"]) and product_level(item(START.sub("", last["q"]))) and not CORRECTED.match(last["q"][-12:]):  # "Paper towels. Target."
        text = f"{last['q']} at {last['s']}"
    text = re.sub(r"\s+", " ", re.sub(r"\.com\b", " dot com", text.replace("’", "'"), flags=re.I)).strip(" ,.?!")
    text = re.sub(r"[\"“”]|[,.](?=\s|$)(?<!\bvs\.)", "", re.sub(r"\s*&\s*", " and ", text)) if not re.search(r"\b(?:i mean|i meant|wait|actually|no|sorry)\b", text, re.I) else re.sub(r"[\"“”]|\.(?=\s|$)", "", re.sub(r"\s*&\s*", " and ", text))
    text = re.sub(r"\b(i|we) do (?=(?:need|want|like)\b)", r"\1 ", text, flags=re.I)
    text = re.sub(r"\b(i(?:'m| am)|we(?:'re| are)|i|we) (?:(?:actually|really|just|currently|also|still|kinda|honestly|definitely) )+(?=\w)", r"\1 ", text, flags=re.I)
    text = re.sub(r"^(?:(?:hi|hello|hey|yo|good \w+)[\s,]+)(?!(?:can|could|i|we|do|does|is|are|please|find|get|order|show|what|where|how)\b)(?-i:[A-Z][a-z]+)\s*[,!\-]\s*(?=\w)", "", text, flags=re.I)  # "Hey Emily, ..."
    text = re.sub(r"^(?:by|bye) (?=\S)", "buy ", text, flags=re.I) if re.match(r"(?:by|bye) ", text, re.I) and product_level(item(re.sub(r"^\w+ ", "", text))) == 2 and not re.match(r"by the\b", text, re.I) else text  # "by paper towels"
    if len(text.split()) > 24 or re.search(r"\b(?:tell me|explain|summari[sz]e|remind|email|spreadsheet|dashboard|code|website for|app that|the app|my app|in the chat|write|essay|poem|story|draft|calculate|translate|analy[sz]e|list of|make a list|make me a list|shopping list|grocery list|meal plan|recipe)\b", text, re.I):
        return None
    if re.match(r"^(?:(?:i )?(?:want to |wanna |let's |lets )?go )?(?:online )?shopping(?: online)?$", text, re.I):
        return "https://www.google.com/search?q=shopping&udm=28"
    start = START.match(text)
    if start and start.end() < len(text):
        found = _shop(text[start.end():], symbols, on_chart)
        if found:
            return found
    return _shop(text, symbols, on_chart)


JOB_HUNT = re.compile(r"\b(?:internships?|jobs?|job (?:openings|listings|postings|fairs?)|careers|positions) (?:(?:are|is) (?:there |open |available )?)?(?:in|near|around|at|nearby|close to|within)\b", re.I)


def _shop(text, symbols, on_chart):
    if FINANCE.search(re.sub(r"\b(?:in stock|stock ?pots?|stock up|re-?stock|leather portfolio)\b", "", text, flags=re.I)):
        return None
    if len(text.split()) > 18 or re.search(r"\b(?:charts?|graphs?|candles?ticks?|tradingview)\b", text, re.I):
        return None
    if JOB_HUNT.search(text):  # "finance internships near Savannah" isn't a place. inside.py has those
        return None
    cart = CART.match(text)
    if cart and not NOT_ITEMS.match(cart["q"]) and not TRADE.search(cart["q"]):
        which, at = (cart["which"] or "").strip(), cart["at"] or ""
        store = name_of(at) or name_of(which) or name_of(re.sub(r"^.*\b(?:my|the) ", "", which)) or name_of(re.sub(r" (?:shopping|online)$", "", which))
        clear = cart["what"].lower() in ("cart", "basket", "buggy", "trolley", "bastet")
        if store or (clear and (not which or re.fullmatch(r"(?:shopping|online|grocery)", which, re.I)) and (is_product(cart["q"]) or len(cart["q"].split()) <= 4)) or (is_product(cart["q"]) and cart["whose"] and not which and cart["what"].lower() != "car"):
            return store_url(store, item(cart["q"])) if store else google_shopping(item(cart["q"]))
    loose = IN_MY_CART.match(text)
    if loose and name_of(loose["s"]) and product_level(item(loose["q"])) == 2:
        return store_url(name_of(loose["s"]), item(loose["q"]))
    near = NEAREST.match(text)
    if near and len(near["q"].split()) <= 6 and (name_of(near["q"]) or not NOT_ITEMS.match(near["q"])) and (name_of(near["q"]) or not re.search(r"\b(?:integer|multiple|number|prime|neighbou?r|relative|friend|match|value|point|star|planet|galaxy|exchange|variable|news|weather|time|forecast|temperature|traffic)\b", near["q"], re.I)):
        a_kind = re.fullmatch(PLACE_NOUN, near["q"], re.I)  # "pizza place" isn't Pizza Boli's
        return maps((name_of(near["q"]) or not a_kind and (sounds_like(near["q"], "food") or sounds_like(near["q"])) or near["q"]) + " near me")

    found = grouped(text, mentions(text))
    if any(re.match(r"(?:'s)?\s+stock\b(?! (?:any|some|the)\b)", text[m.end:]) for m in found) and not re.match(r"(?:does|do|did)\b", text, re.I):
        return None  # "is Costco stock overvalued"
    if found:
        page = named_any(text, found) or named_store(text, found, on_chart) or named_food(text, found)
        if page:
            return page
        store = next((m for m in found if m.kind == "store" and m.sure is not False), None)
        if store and squeeze(text[store.start:store.end]) not in BRANDS:  # "order DoorDash", "open up Instacart"
            said = text[:store.start] + S + text[store.end:]
            if re.match(rf"^(?:rent|renting|hire|reserve|get|book)(?: me| us)? (?:a|an|one) {STORE}(?: (?:truck|van|trailer|car|for|on|this|next|tomorrow|today|tonight|from|in)\b.*)?$", said, re.I) and re.match(r"(?:u haul|penske|turo|zipcar|budget|ryder)", store.names[0]):
                return home(STORES[store.names[0]][0])
            if re.match(rf"^(?:{BUY}|let's (?:get|do|order|go to|hit)|open(?: up)?)(?: something| food)?(?: on| from| at| to)? {STORE}$", said, re.I):
                return home(STORES[store.names[0]][0])

    service = re.match(r"^(?:how much (?:is|does|are|for)|what does|what's|price of|cost of) (?:a |an )?(?P<w>[\w'+.& ]{2,30}?)(?: (?:cost|costs|run|a month|per month|monthly|a year|per year|subscription|membership|premium|plus|pro|go for))*$", text, re.I)
    if service and found and len(found) == 1 and found[0].kind == "store" and squeeze(service["w"]) == squeeze(text[found[0].start:found[0].end]) and re.match(r"(?:how much|price|cost)", text, re.I):
        return google(re.sub(r"^how much (?:is|does|are|for) ", "how much is ", re.sub(r"(?<=\w) (?:costs?|runs?|go for)$", "", text, flags=re.I), flags=re.I))
    # the address or phone number of a place nobody has heard of: "what's the address for Gibsons Steakhouse"
    contact = CONTACT.match(text)
    if contact and not found and re.match(r"(?-i:[A-Z])", contact["x"]) and len(contact["x"].split()) <= 6 and not re.search(r"\b(?:function|variable|email|ip|memory|web|server|array|object|pointer|page|site)\b", text, re.I):
        return maps(contact["x"])
    if not found or all(m.kind == "place" or m.names[0] in BRANDED_GOODS for m in found):
        guess = mention_by_sound(text)
        page = guess and (named_store(text, [guess], on_chart) or named_food(text, [guess]) or (named_any(text, [guess]) if guess.sure else None))
        if page:
            return page
    for pattern in MANGLED:  # a store name that got mangled: "search Walbrines for cold medicine"
        match = pattern.match(text)
        if match and not NEVER_NAMES.search(match["s"]) and not KNOWN.get(squeeze(match["s"])) and not re.fullmatch(COLORS_OR_SIZES, match["s"], re.I):
            query = item(match["q"])
            level_ = product_level(query)
            if level_ and good_query(query, 1):
                store = sounds_like(match["s"], expected=level_ == 2)
                if store:
                    return store_url(store, query)
    match = re.match(rf"^(?:{BUY}|{WANT}|{COST})\s+(?P<q>.+) (?:for|of|by|as|off|and|with|to) (?P<s>[\w']+(?: [\w']+){{0,3}}?)$", text, re.I)
    if match and not NEVER_NAMES.search(match["s"]) and not everyday(match["s"]) and product_level(item(match["q"])) == 2:
        store = BY_SOUND["store"].match(match["s"], 0.96, 0.96, 0.1)
        if store in FAMOUS:
            return store_url(store, item(match["q"]))
    for pattern in MANGLED_FOOD:
        match = pattern.match(text)
        if match and not NEVER_NAMES.search(match["s"]) and not KNOWN.get(squeeze(match["s"])) and (match["s"][:1].isupper() or match.groupdict().get("q")) and (proper(match["s"]) or not product_level(match["s"]) and not is_dish(match["s"])) and not NOT_GOODS.search(match["s"]):
            wanted = item(match.groupdict().get("q") or "")
            edible = is_dish(wanted) or re.search(r"\b(?:coffee|drinks?|food|chicken|fries|salad|soup|shakes?|tea|lemonade|something|anything|nuggets|tenders|biscuits?|combo|meal|cookies?|ice cream|wings?|subs?)\b", wanted, re.I)
            if wanted and not edible:
                continue
            place_ = sounds_like(match["s"], "food", expected=bool(wanted))
            if place_:
                return home(RESTAURANTS[place_])

    page = travel(text)
    if page:
        return page
    place = PLACE_ASK.match(text)
    if place and len(text.split()) <= 14 and (re.match(r"^(?:(?:a |an |any |some |the )?(?:good|best|nice|decent|great|cheap|top)|find|show|get|where|take|pull|look|is there|are there|any|what|i need|we need|i want|i'm looking|looking|search|know|do you|recommend|suggest|nearest|closest|best|good)", text, re.I)) and not re.search(r"\b(?:how|why|because|should|chart|code|excel|graph|task ?bar|side ?bar|nav ?bar|menu bar|search bar|scroll ?bar|progress bar|tool ?bar)\b", text, re.I):
        asked = re.match(r"^(?:(?:find|show|get|take|where|pull up|look up|look for|search for|is there|are there|any|what|i need|we need|i want|i'm looking for|looking for|know of|know|do you|recommend|suggest|'s|is|are|got|some|me|us|a|an|the|to)\b\s*)+", text, re.I)
        query = text[asked.end():] if asked else text
        near_words = re.search(r"\b(?:near|nearby|in|on|around|by|close|downtown|here|at)\b", place["where"] or "", re.I)
        if re.match(r"^(?:pull up|look up|search)\b", text, re.I) and not re.search(r"\b(?:near|nearby|closest|nearest|around here)\b", text, re.I):
            return google(query)
        if near_words or re.search(r"\b(?:nearest|closest|local|find|where|is there|any|need|looking|take me|recommend|know)\b", text, re.I):
            return maps(re.sub(r"^(?:nearest|closest|local) ", "", query, flags=re.I) if near_words else f"{query} near me")

    loose = PLACE_LOOSE.match(text)
    if loose and len(text.split()) <= 18 and not re.search(r"\b(?:how|why|because|should|code|website|app|name|names|design|logo|slogan|business|owner|open(?:ing)? a|start(?:ing)? a|marketing|menu for|idea|ideas|list|stock|(?:this|that|these|those|the same|menu items?) (?:\w+ )?(?:restaurants?|places?|spots?))\b", text, re.I):
        query = re.sub(r"^(?:(?:a|an|some|any|the|out|me|really|very)\s+)+", "", loose["q"], flags=re.I)
        dish = re.match(r"^(?:good |great |nice |decent )?(?:places?|spots?|somewhere|anywhere) (?:to (?:eat|get|have|buy|grab|order|go eat|go and eat)|(?:that|which) (?:serves?|sells?|has|have|does|makes?)|for|with) (?:a |an |some |good |really good |nice |great |the best |a slice of )*(?P<d>.+?)(?: and (?:a |an |some )?.+)?$", query, re.I)
        if re.match(r"(?:good |great |nice |decent )?(?:places?|spots?|somewhere|someplace|anywhere) for ", query, re.I) and not (dish and (is_dish(dish["d"]) or product_level(dish["d"]) or re.search(r"\b(?:breakfast|brunch|lunch|dinner|dessert|drinks?|coffee|food|parking|kids|a date|dates|events|parties|weddings?)\b", dish["d"], re.I))):
            return None
        if dish and (is_dish(dish["d"]) or product_level(dish["d"])):
            query = item(dish["d"])
        query = re.sub(r"\s+(?:at|please|for me)$", "", query, flags=re.I)
        there = re.search(r"\b(?:in|near|on|around|by|close to|outside|at) (?!me\b)(?:the )?[A-Z\w][\w' ]+$", query)
        return maps(query if there and not re.search(r"\bin (?:the )?(?:mood|morning|evening)", query) or re.search(r"\bnear(?:by| me)?\b", query, re.I) else f"{query} near me")
    unknown = re.match(r"^(?:(?:place|make|put in|start|do|placing|making)(?: me| us)? an? (?:[\w\-]+ )?order|order(?: me| us)?(?: something| food| dinner| lunch| breakfast| takeout| delivery)?|get(?: me| us)? (?:something|food|dinner|lunch|breakfast|takeout|take out|delivery)|(?:pick up|grab) (?:something|food|dinner|lunch|breakfast)) (?:from|at|with|over at) (?P<w>(?!(?:home|work|a|an|the store|somewhere|any|my|that|this|there|market|least|once|all|the market|the open)\b)[\w'&\- ]{3,45}?)(?: (?:for (?:pickup|pick up|delivery|dinner|lunch|me|us)|please|tonight|today))*$", text, re.I)
    if unknown and not TRADE.search(text.replace("order", "")) and not re.search(r"\b(?:supplier|vendor|distributor|warehouse|website|app)\b", unknown["w"], re.I):
        return google(f"{unknown['w']} order online")
    if re.match(r"^what(?:'s| is| restaurants? (?:is|are)| places? (?:is|are))? open\b", text, re.I) and re.search(r"\b(?:late|now|right now|tonight|around here|near me|nearby|food|eat|sunday|christmas|early)\b", text, re.I) and not re.search(r"\b(?:tab|tabs|file|files|position|positions|issue|issues|window|market|markets)\b", text, re.I):
        return maps("restaurants open " + ("late" if "late" in text.lower() else "now") + " near me")
    # "Barbecue near me", "what bookstores are near me"
    match = re.match(r"^(?:(?:what|which|any|show me|find(?: me)?|look up|look for|looking for|search for|search|google|pull up|get me|are there any|a|an|the|good|best|some|is there|are there)\s+)*(?P<q>(?!(?:will|would|should|can|could|if|may|might|how|why|should|i|we|he|she|they|it|what|tell|who|when|where|do|does|did|is|are)\b).{2,50}?)(?: (?:is|are|that are|that's)?(?: ?(?:going on|happening|playing|located))?)? (?:near me|nearby|around here|close to me|close by|near here|around me|in my area)(?: (?:right now|open now|that's open|that are open|tonight|today))?$", text, re.I)
    if match and not NOT_ITEMS.match(match["q"]) and not re.search(r"\b(?:chart|code|file|tab|window|text|button|weather|news)\b", match["q"], re.I):
        return maps(("best " if re.match(r"(?:the )?best\b", text, re.I) else "") + item(match["q"]) + " near me")
    match = re.match(r"^(?:(?:find|show|get|look for|look up|any|are there|is there|me|some|a|an|good|good places for)\s+)*(?P<q>(?!(?:will|would|should|can|could|if|may|might|how|why|should|i|we|he|she|they|it|what|tell|who|when|where|do|does|did|is|are)\b)[\w'\- ]{3,40}?) (?P<w>(?:near|around|close to) (?!me\b|here\b)(?:the )?(?-i:[A-Z])[\w' ]+|near the [\w' ]+)$", text, re.I) or re.match(
        r"^(?:(?:find|show|get|look for|look up|any|are there|is there|what are|what|me|some|a|an|good|the best|best)\s+)*(?P<q>tee times?|things to do|live music|events|concerts|festivals?|shows|attractions|museums?|hikes?|hiking trails?|trails|fishing charters?|boat rentals?|jet ski rentals?|golf lessons?|swing lessons?|nightlife|happy hours?)(?P<w>(?: (?:in|near|around|at|on|by|tonight|this weekend|today|tomorrow)\b.*)?)$", text, re.I)
    if match and not NOT_ITEMS.match(match["q"]) and not re.search(r"\b(?:chart|code|file|tab|window|text|button|price|support|resistance|level|high|low)\b", text, re.I):
        return maps(f"{match['q']} {match['w'].strip()}" if match["w"].strip() else f"{match['q']} near me") if re.search(r"near|around|close|\b(?:in|at|on|by)\b", match["w"], re.I) else google(f"{match['q']} near me {match['w'].strip()}".strip())
    match = re.match(r"^(?:who(?:'s| has| got|'s got| makes| serves)|where(?:'s| is| are| (?:can|could) (?:i|we|you) (?:get|find|eat|have|order|buy|pick up)| to (?:get|eat|find|order)| should (?:i|we) (?:get|eat|order))|what(?:'s| is) the best place (?:for|to get)|(?:the )?best|good)(?: (?:the |some |a |an ))?(?: ?(?:best|good|great|decent|cheap))?\s*(?P<q>.+?)(?P<near>(?: (?:in|near|around|on|by|downtown)\b.*)?)$", text, re.I)
    if match and is_dish(match["q"]) and len(text.split()) <= 12 and not re.search(r"\b(?:recipe|history|invented|world|calories)\b", text, re.I):
        return maps(("best " if "best" in text.lower() else "") + item(match["q"]) + (match["near"] if match["near"] and not re.search(r"around here|near me|near here", match["near"], re.I) else " near me"))
    match = re.match(r"^(?P<q>.+?) (?:delivery|takeout|take ?out|to go)(?: near me)?$", text, re.I)
    if match and is_dish(match["q"]) and len(text.split()) <= 6:
        return maps(item(match["q"]) + " delivery near me")

    match = re.match(rf"^(?:order(?: me| us)?|get (?:me|us)|grab(?: me| us)?|bring me|pick(?: me)? up|buy me|{EAT}|(?:i |we )?(?:want|need)|(?:i|we)'d like)(?: to order| to get)? (?:a|an|another|some|one|two|a cup of|a cup|my)?\s*(?P<q>(?:[\w'\-]+ ){{0,3}}(?:coffee|cup of joe|drip|americano|tea latte|chai|iced tea|hot chocolate))(?: (?:to go|to pick ?up|for me|before work|right now|please|drink))*$", text, re.I)
    if match and re.search(r"\b(?:a|an|another|order|craving|cup)\b", text, re.I) and not re.search(r"\b(?:beans?|ground|maker|table|pods?|bag of|buy (?!me))\b", text, re.I):
        return maps(item(match["q"]) + " near me")
    local = re.match(rf"^(?:{BUY}|{WANT}|{WHERE}|{COST})\s+(?P<q>.+?) (?:at|from|over at|by) (?:the )?(?P<s>(?-i:[A-Z])[\w'&\-]+(?: (?:and |of |the |on )?(?-i:[A-Z\d])[\w'&\-]*){{0,4}})$", text, re.I)
    if local and product_level(item(local["q"])) and not is_dish(item(local["q"])) and not NEVER_NAMES.search(local["s"]) and not FINANCE.search(text):
        return google(f"{local['s']} {item(local['q'])}")
    page = by_cues(text, found)
    if page:
        return page
    # No store named: food to eat now goes to the map, everything else to Google Shopping.
    match = re.match(r"^(?:i(?:'m| am) )?(?:craving|hungry for|in the mood for|jonesing for)\s+(?P<q>.+)$", text, re.I)
    if match and len(match["q"].split()) <= 5 and not NOT_GOODS.search(match["q"]):
        return maps(item(match["q"]) + " near me")
    match = re.match(rf"^(?:{EAT}|{NEED}|order(?: me| us)?(?: up)?|find|get|place an order for|deliver|have)\s+(?P<q>.+?)(?P<how>(?: (?:delivered|delivery|for delivery|to go|for pickup|takeout|take out|tonight|for (?:lunch|dinner|breakfast|two|three|four|the family|everyone|me and .+)|near me|nearby|in town|around here|from somewhere))*)$", text, re.I)
    if match and not is_dish(match["q"]) and re.search(r"take ?out", match["how"], re.I) and len(item(match["q"]).split()) <= 1:  # "order me some takeout"
        return maps("takeout near me")
    if match and is_dish(item(match["q"])) and len(match["q"].split()) <= 9 and not re.search(r"\b(?:help|making|cooking|baking|make|cook|bake|recipe|frozen|calories|how|list|picture|video|my|costume)\b", text, re.I):
        food = item(match["q"])
        named = re.match(r"^(?P<d>.+?) (?:from|at) (?P<w>(?!(?:home|work|a|the store|somewhere)\b).+)$", food, re.I)  # "a pizza from Bella Luna"
        if named and is_dish(named["d"]):
            food = f"{named['w']} {item(named['d'])}"
        return maps(f"{food} delivery near me" if re.search("deliver", match["how"], re.I) else food if re.search(r"\b(?:in|near|on|around) \w+", food) else f"{food} near me")
    amount = re.match(r"^(?:a |an |one |two |three |four |five |six |ten |\d+ )(?:(?:half )?dozen|(?:pounds?|lbs?|ounces?|oz|gallons?|quarts?|liters?|packs?|packages?|boxes|box|bags?|cans?|bottles?|jars?|cases?|rolls?|bunch(?:es)?|cartons?|loaf|loaves|pairs?|sets?|sticks?|tubs?|sleeves?)(?: of)?) (?P<q>[\w'\- ]{3,40})$", text, re.I)
    if amount and (product_level(amount["q"]) == 2 or re.search(r"\b(?:roses|tulips|flowers|eggs|donuts|bagels|oysters|crabs)$", amount["q"], re.I)) and not TRADE.search(text):
        return google_shopping(text)
    asked = re.match(rf"^(?:(?:i |we )?(?:want|need|wanna|like|would like|'d like)(?: to)? |let's |lets |(?:can|could) (?:i|we) )?(?P<v>{BUY}|{WHERE})\s+(?P<q>.+)$", text, re.I)
    if asked:
        query, verb = item(asked["q"]), asked["v"].lower()
        name = plain(query)
        if not query or NOT_ITEMS.match(query) or len(query.split()) > 10:
            return None
        product = product_level(query)
        bare = re.sub(r"^(?:\d+|one|two|three|four|five|six|ten|twenty|fifty|a hundred|some) (?:of )?", "", name)
        if bare in symbols and product < 2:  # "buy two MES"
            return None
        if TRADE.search(query) and product < 2 or re.search(r"\b(?:shares?|contracts?|futures|stocks?|calls|puts)\b", query, re.I):
            return None
        if name in symbols and (product < 2 or on_chart):  # "buy Nvidia" is a trade, not shopping
            return None
        if re.match(r"(?:re-?)?(?:order|buy|purchase)", verb) and re.match(r"^\d+\b", query) and not product:
            return None
        if re.match(r"(?:re-?)?order|place|put", verb) and not product:
            return None
        if re.match(r"who|where|what|which|any|is|are", verb) and not product and ("find" in verb or NOT_GOODS.search(query) or len(query.split()) > 5):
            return None
        if re.search(r"\bnear (?:me|here)\b", query, re.I):
            return maps(query)
        return google_shopping(query)
    wanted = re.match(rf"^(?:{NEED}|(?P<cost>{COST})|(?P<soft>{SOFT}))\s+(?P<q>.+)$", text, re.I)
    if wanted:
        query = item(wanted["q"])
        product = product_level(query)
        stuff = plain(query).split()[-1:] or [""]  # "some water", "more plates", but not "more light"
        some = re.search(r"\bmore\b|\bsome\b", text, re.I) and (stuff[0].endswith("s") or stuff[0] in ("pop", "water", "ice", "salt", "oil", "gas", "paper", "tape", "fruit", "corn", "wire", "rope", "bread", "cream"))
        if product < 2 and not (product and (some and not wanted["soft"] or wanted["cost"])):
            return None
        if NOT_ITEMS.match(query) or re.match(r"(?:my|our|the(?! [\w ]+ for my\b)(?! (?:cheapest|best|lowest|newest|latest|nicest|top|new|right|perfect)\b))\b", wanted["q"], re.I) and not wanted["cost"] or re.search(r"\b(?:list|recipe|pictures?|photos?|videos?|price of|chart|history|news|about|how|why|what|when|review of|names?|types|difference|synonyms?|facts?|rules?|parts of|ingredients?|calories|column|row|section|page|button|icon|logo|design|table of)\b", query, re.I):
            return None
        if plain(query) in symbols and (on_chart or wanted["cost"]):  # "how much is gold"
            return None
        if wanted["cost"] and re.match(r"(?:is|are|was|got|do they|does it)\b", wanted["cost"], re.I) and not re.search(r"\b(?:on sale|for sale|in stock|cheaper|cheap|available)\b", text, re.I):
            return None
        return maps(query) if re.search(r"\bnear (?:me|here)\b", query, re.I) else google_shopping(query)
    match = re.match(r"^(?:shop|browse|shopping)(?: online)? (?P<q>.+)$", text, re.I)
    if match and product_level(item(match["q"])) == 2:
        return google_shopping(item(match["q"]))
    match = re.match(r"^(?:the )?(?P<how>cheap|cheapest|best cheap|affordable|discount|on sale|best price on|best deals? on|deals on|used) (?P<q>.+)$", text, re.I)
    if match and product_level(match["q"]) == 2:
        return google_shopping(f"{match['how']} {match['q']}")
    return None


IN_MY_CART = re.compile(r"^(?:\w+ )?(?:a |an |some |the )?(?P<q>.+?) (?:in|into|to|on) (?:my|the) (?P<s>.+?) (?:cart|car|card|kart|court|basket|buggy|bag)$", re.I)  # "what a chicken in my Costco car"
COLORS_OR_SIZES = r"(?:black|white|red|blue|green|yellow|pink|purple|gray|grey|brown|gold|silver|small|medium|large|leather|bulk|stock|general|person|cash|order|advance|style|season)"
MANGLED_FOOD = [re.compile(p, re.I) for p in (
    rf"^(?:{EAT}|{BUY}|{WANT})\s+(?:(?P<q>(?!a? ?charts?\b).+?)\s+)?(?:from|at|off of|over at) (?P<s>[\w'&]+(?: [\w'&]+){{0,3}}?)(?: (?:for (?:lunch|dinner|breakfast|me|us)|tonight|please|near me))*$",
    rf"^(?:order from|{EAT}|(?:i |we )?(?:want|need|wanna)|i'd like|get me|order)\s+(?:some )?(?P<s>[\w'&]+(?: [\w'&]+){{0,3}}?)(?: (?:for (?:lunch|dinner|breakfast)|tonight|please|near me))*$",
)]
MANGLED = [re.compile(p, re.I) for p in (
    r"^(?:\w+ )?(?:search|check|browse|shop|look (?:on|in|at|through)|searching) (?P<s>[\w']+(?: [\w']+){0,3}?) for (?P<q>.+)$",
    rf"^(?:go|head|run) (?:to|on|onto|into) (?P<s>[\w']+(?: [\w']+){{0,3}}?) and (?:{BUY}|{WANT}) (?P<q>.+)$",
    rf"^(?:{BUY}|{WANT}) (?P<q>.+) (?:at|on|from|that|in) (?P<s>[\w']+(?: [\w']+){{0,3}}?)$",
    r"^(?:does|do|dose) (?P<s>[\w']+(?: [\w']+){0,2}?) (?:have|sell|carry)(?: any| some)? (?P<q>.+)$",
)]


# ---------------------------------------------------------------- what comes next: "what about Target?", "in black", "cheaper"

BASES = {}
for _store in sorted(STORES, key=lambda n: (n not in FAMOUS, len(n))):  # "amazon", not "amazon fresh"
    BASES.setdefault(base_for(_store), _store)
COLORS = "black white red blue navy green yellow orange purple pink brown gray grey beige tan cream gold silver khaki maroon burgundy teal turquoise camo multicolor clear"
KINDS = {
    "color": set(COLORS.split()),
    "size": set("small medium large xl xxl xs xxxl petite king queen twin full tall".split()),
    "who": set("mens womens boys girls kids toddler unisex men women boy girl kid".split()),
}
REFINE = set((
    COLORS + " dark light bright matte small medium large xl xxl xs xxxl extra double triple big bigger biggest smaller smallest tiny mini king queen twin full size sizes wide narrow long short longer shorter tall petite plus regular slim loose fit "
    "leather cotton wool denim wood wooden metal plastic glass steel stainless suede canvas linen silk cashmere fleece wireless bluetooth waterproof water resistant portable cordless electric gas rechargeable organic gluten free sugar vegan dairy low sodium fat fresh frozen "
    "new used refurbished renewed vintage mens womens men women boys girls boy girl kids kid toddler baby unisex youth adult cheap cheaper cheapest affordable expensive less more under over below above between around about than dollars bucks "
    "in a an for and or the one ones it them please only just instead not something anything some any version model pack bulk without with of but same thing maybe like that inch inches foot feet ounce ounces pound pounds gallon count").split())
PRICE = re.compile(r"\b(?:under|below|less than|over|above|around|between) \$?\d+(?: (?:and|to) \$?\d+)?\b", re.I)
AGAIN = r"(?:(?:now|ok|okay|and|or|but|so|then|well|also|alright|hmm|actually|yeah|no|wait|what if|maybe|please|can you|could you|let's|lets|let me)[\s,]+)*"
SAME_ELSEWHERE = re.compile(
    rf"^{AGAIN}(?:(?:what|how) about|try|check|see|look|search|and|or|(?:the )?same (?:thing|one|search|item)?|compare(?: (?:it|that|them|those|this|the prices?|prices))?|show me|see if|find (?:it|them|that|those|one|some)|look (?:it|them|that) up|get (?:it|them)|is (?:it|that|this)|are (?:they|those|these)|does|do|if|will|would|has|(?:see |show me )?what (?:does|do|about)?|"
    rf"how much (?:is it|are they|is that|are those|does it cost|do they cost)|what(?:'s| is) (?:it|the price)|cheaper|now|(?:is (?:it|that)|are they) cheaper)?(?: (?:it|them|that|those|the same thing|the same|same thing|one|some|any|that one|cheaper|the price|if))*(?:(?: |^)(?:at|on|in|from|to|with|for|against|versus|over at|available|in stock|cheaper))*(?: (?:if|does|do))? ?"
    rf"{STORE}(?: (?:have|has|sell|sells|carry|carries|got|charge)(?: (?:for )?(?:it|them|that|those|any|one|some|the same thing|that one))?)?(?: (?:for )?(?:cheaper|less|instead|too|as well|now|next|then|also|for (?:it|them|that|those)|have it|has it))*$", re.I)
LEAD = re.compile(
    rf"^{AGAIN}(?:show(?: me)?|find(?: me)?|get(?: me)?|give me|make (?:it|them|that)|i(?:'d)? (?:want|need|like|prefer|rather have)|do (?:you|they) have|does it come|do they come|are there|is there|got|(?:what|how) about|filter (?:it |them |by |for |to |that )*|narrow (?:it|that|them) (?:down )?(?:to)?|change (?:it|that|them) to|see|sort (?:it |them )?by|only show(?: me)?|just show(?: me)?)?\s*", re.I)
SORT = re.compile(
    rf"^{AGAIN}(?:(?:sort|order|arrange|rank|organize)(?: it| them| these| those| that| the results| results)?(?: by| from)?|show(?: me)?|put|what(?:'s| is)|which(?: one)?(?: is|'s)?|find(?: me)?|give me|see)?\s*(?:the )?(?:(?P<cheap>(?:price )?low(?:est)? to high(?:est)?|(?:from )?(?:the )?(?:cheapest|least expensive) to (?:the )?(?:most expensive|priciest)|(?:lowest |cheapest )?prices?(?: low to high)?|lowest price|cheapest|least expensive)|(?P<dear>(?:prices? )?(?:from )?high(?:est)? to low(?:est)?|(?:from )?(?:the )?(?:most expensive|priciest) to (?:the )?(?:cheapest|least expensive)|most expensive|highest price)|"
    r"(?P<rated>(?:best|top|highest)[\s\-](?:rated|reviewed|reviews?|ratings?)|(?:customer )?(?:reviews?|ratings?))|(?P<new>newest|new arrivals|latest|most recent)|(?P<popular>best[\s\-]?sell(?:ers?|ing)|most popular|popularity))(?: first| ones?| items?| products?| options?)?$", re.I)
OPEN_CART = re.compile(r"^(?:(?:go to|open|show me|take me to|view|pull up|see|bring up|let me see)\s+)+(?:my |the )?(?:shopping )?(?:cart|basket|bag|buggy)$", re.I)


def last_search(page):
    """("walmart", "paper towels") for a shopping page Shannon opened. The store is None for Google Shopping."""
    if not page:
        return None
    if page.startswith("https://www.google.com/search?") and "udm=28" in page:
        return None, parse_qs(page.partition("?")[2]).get("q", [""])[0]
    base = next((b for b in (page[:i] for i in range(len(page), 12, -1)) if b in BASES), None)
    if not base:
        return None
    rest = page[len(base):]
    rest = rest.partition("&")[0] if "?" in base else re.sub(r"[?&].*$", "", rest)  # the site adds its own things when you type a search yourself
    return BASES[base], unquote(rest) if base.endswith("/") else unquote_plus(rest)


def search_again(store, query):
    return store_url(store, query) if store else google_shopping(query)


def merge(query, change):
    """("running shoes in red", "black") -> "running shoes black": a new color replaces the old one."""
    change = re.sub(r"\s+", " ", change).strip()
    new = set(plain(change).split())
    if PRICE.search(change):
        query = PRICE.sub("", query)
    for kind in KINDS.values():
        if new & kind:
            query = re.sub(rf"\b(?:in )?(?:{'|'.join(sorted(kind))})\b", "", query, flags=re.I)
    if re.search(r"\bsize \d", change, re.I):
        query = re.sub(r"\b(?:in )?(?:a )?size \d+(?:\.\d)?\b", "", query, flags=re.I)
    front, words = [], re.sub(r"\b(?:the|a|an|one|ones|it|them|please|only|just|instead|something|anything|some|any|maybe|like|that|same|thing|in)\b", " ", change, flags=re.I).split()
    if words and all(w.lower() in {*KINDS["color"], *KINDS["who"], "cheap", "cheaper", "cheapest", "used", "new", "wireless", "leather", "organic", "refurbished", "waterproof", "bigger", "smaller", "dark", "light"} for w in words):
        front, words = words, []
    front = ["cheap" if w.lower() in ("cheaper",) else "large" if w.lower() == "bigger" else "small" if w.lower() == "smaller" else w for w in front]
    return re.sub(r"\s+", " ", " ".join([*front, query, *words])).strip()


def follow_up(text, page, age, opened_store=None):
    """The next step after a shopping search: another store, another color, a new order, or another item."""
    last = last_search(page)
    if not last or age > 15 * 60:
        return None
    store, query = last
    text = re.sub(r"\s+", " ", text.replace("’", "'").replace("&", " and ")).strip(" ,.?!")
    if len(text.split()) > 12 or FINANCE.search(text):
        return None
    if OPEN_CART.match(text) and store in CARTS:
        return CARTS[store]
    adding = CART.match(text)  # "go to Walmart and add milk to my cart": look for it there
    if adding and store and not (adding["at"] or (adding["which"] or "").strip()) and not NOT_ITEMS.match(adding["q"]):
        return search_again(store, item(adding["q"]))
    brand = query and re.fullmatch(r"(?:(?i:and|or|now|also|ok|okay|what about|how about|show me|try|just|only|any|the|some)[\s,]+)*(?P<b>[A-Z][\w'&\-]*(?: [A-Z][\w'&\-]*){0,2}?) (?i:ones?|once|1s|1's|brand)", text)
    if brand:  # "and FootJoy ones", after golf shoes
        return search_again(store, f"{brand['b']} " + re.sub(r"^(?:[A-Z][\w'&\-]*[a-z][\w'&\-]* )+(?=\S)", "", query))
    found = grouped(text, mentions(text))
    stores = [m for m in found if m.kind == "store"]
    if query and len(stores) == 1:
        mention = stores[0]
        said = text[:mention.start] + S + text[mention.end:]
        match = SAME_ELSEWHERE.match(said)
        if match and not re.search(r"\b(?:nearest|closest|local)\b", said, re.I) and mention.names[0] not in (store,) and (mention.sure is not False or re.search(r"\b(?:at|on|from|about|try|check)\b", said, re.I)) and not re.match(r"^(?:go to|open|pull up)\b", said, re.I):
            if store in RETAILER and mention.names[0] not in RETAILER and not re.search(rf"\b(?:{PREP}|from|try|check|go to|site|website|store)\b", said, re.I):
                return search_again(store, f"{text[mention.start:mention.end]} {query}")  # "how about Callaway?", on Amazon: that's who makes it
            pages = [store_url(n, query) for n in mention.names]
            return pages if re.search(r"\bcompare\b|\bversus\b", text, re.I) or len(pages) > 1 else pages[0]
    if stores or any(m.kind == "food" for m in found):
        return None
    if not query:
        return None
    match = SORT.match(text)
    if match:
        how = next(k for k, v in match.groupdict().items() if v)
        extra = SORTS.get(store, {}).get(how)
        if extra and store == "amazon" and "rh=" in page:  # four stars and up, or under 25 dollars, stays picked
            asked = parse_qs(urlsplit(page).query)
            return "https://www.amazon.com/s?" + urlencode({key: asked[key][0] for key in ("k", "i", "rh") if key in asked}) + extra
        return search_again(store, query) + extra if extra else search_again(store, re.sub(rf"^(?:{'|'.join(SORT_WORDS.values())}) ", "", query) and f"{SORT_WORDS[how]} {re.sub('^(?:' + '|'.join(SORT_WORDS.values()) + ') ', '', query)}")
    one_thats = re.fullmatch(r"(?:(?:is|are) there|do (?:they|you|we) have|have (?:they|you) got|got|any chance of) (?:any|one|ones|some|a|something)(?: (?:that(?:'s| is| are| come)|in|which (?:is|are)))+ (?P<c>[\w ]+)", text, re.I)
    text = f"in {one_thats['c']}" if one_thats else text  # "is there one that's blue?"
    lead = LEAD.match(text)
    change = item_change(text[lead.end():])
    change = change[:1].lower() + change[1:] if plain(change).split()[:1] and plain(change).split()[0] in REFINE else change
    words = plain(change).replace("$", " ").split()
    if words and len(words) <= 8 and all(w in REFINE or re.fullmatch(r"\d+(?:\.\d+)?", w) for w in words) and any(w not in FILL for w in words):
        return search_again(store, merge(query, change))
    return None


FILL = set("in a an for and or the one ones it them please only just instead something anything some any without with of but same thing maybe like that more less not version model new about long short full free fit around over water low big".split())


SIZES = {"six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "thirteen": "13", "fourteen": "14", "thirty": "30", "thirty two": "32", "thirty four": "34", "thirty six": "36", "thirty eight": "38", "forty": "40", "four": "4", "five": "5", "two": "2", "three": "3"}


def item_change(text):
    text = re.sub(r"^(?:(?:just|only) )?(?:the )?ones? (?=with\b)", "", text, flags=re.I)  # "only ones with free returns"
    text = re.sub(rf"\bsize ({'|'.join(sorted(SIZES, key=len, reverse=True))})\b( and a half)?", lambda m: f"size {SIZES[m[1].lower()]}{'.5' if m[2] else ''}", text, flags=re.I)
    for pattern, number in MONEY:
        text = pattern.sub(f"${number}", text)
    for pattern, number in LIMIT:
        text = pattern.sub(rf"\1 ${number}", text)
    text = re.sub(r"\$?(\d+) (?:dollars|bucks)\b", r"$\1", text, flags=re.I)
    return re.sub(r"'s\b", "s", re.sub(r"[\s,]+(?:please|instead|though|if you can|ones?)$", "", text.strip(" ,.?!"), flags=re.I))


def another_item(text, page, age, added=False):
    """"Also milk", "what about paper plates?", "now bread": the same store, something new. added: it began with "also" or "and"."""
    last = last_search(page)
    if not last or age > 15 * 60:
        return None
    store, _ = last
    text = ("also " if added else "") + re.sub(r"\s+", " ", text.replace("’", "'")).strip(" ,.?!")
    explicit = re.match(rf"^(?:(?:now|ok|okay|and|also|next|then|plus|so|alright|yeah)[\s,]+)*(?:(?:what|how) about|also|and|plus|now|next|then|do they have|do they sell|does it have|is there|are there|got|have they got|search(?: for)?|look(?: up| for)|find(?: me)?|show(?: me)?|get(?: me)?|i (?:also )?need|we (?:also )?need|try|check for|add)(?: any| some)?\s+(?P<q>.+)$", text, re.I)
    if not explicit or len(explicit["q"].split()) > 8:
        return None
    if age > 3 * 60 and not re.match(r"^(?:(?:ok|okay|so|and|alright|yeah)[\s,]+)*(?:now|also|and|plus|next|then|what about|how about|do they|does it)\b", text, re.I):
        return None
    for m in mentions(text):  # "steaks at Harris Teeter" names its own store; "also Nike socks" doesn't
        if m.kind != "place" and (m.names[0] in RETAILER or re.search(rf"\b{PREP} (?:the )?$", text[:m.start], re.I)):
            return None
    query = item(explicit["q"])
    if product_level(query) < 2 or NOT_ITEMS.match(query) or FINANCE.search(query) or re.search(r"\b(?:my|recipe|list|pictures?|videos?|photos?)\b", explicit["q"], re.I):
        return None
    return search_again(store, query)
