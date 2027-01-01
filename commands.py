"""Works out what you want from what you said, however you said it.

The rules, in order:
  1. "Claude, ..."                      -> goes to Claude
  2. Volume, scrolling, typing, timers  -> your Mac (see controls.py)
  3. "Safari, ..."                      -> Safari
  4. Questions, and "... and tell me"   -> Claude
  5. Anything with a chart              -> TradingView
  6. Shopping, food, tickets and travel -> the store, the map or a search (see shopping.py and outings.py)
  7. A site, app or folder it knows     -> opens it
  8. "Pull up / look up / search ..."   -> searches in Safari
  9. None of those, but it's put the way people put one of them, like "crank this up a hair" -> that one (see meaning.py)
 10. Everything else                    -> Claude

"Search YouTube for golf and play the first one" is split into its steps first, and "no, I meant..." redoes the last one.

parse("pull up a five minute chart of Nvidia") -> ("url", "https://www.tradingview.com/chart/?...")
parse("pull up pictures of dogs")              -> ("url", "https://www.google.com/search?...")
parse("open notes")                            -> ("app", "Notes")
parse("what's on my calendar tomorrow?")       -> None, so it goes to Claude
"""

import re
import threading
import time
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache, wraps
from itertools import product
from pathlib import Path
from urllib.parse import parse_qs, quote, quote_plus, unquote_plus, urlencode, urlparse, urlunparse

import apps
import aware
import companies
import controls
import everyday
import facts
import filling
import following
import tips
import lessons
import map_view
import meaning
import misheard
import money
import onward
import picking
import names
import outings
import pages
import inside
import people
import plainly
import pointing
import price_watch
import right_now
import routines
import shop_names
import shopping
import shortcuts
import stocks
import sounds
import spots
import spotify
import tabs
import terms
import videos
import vocab
import wording

try:  # your private words, kept out of GitHub: same names as in vocab.py
    import my_words
except ImportError:
    my_words = None


def words(name):
    return {**getattr(vocab, name), **getattr(my_words, name, {})}


def norm(text):
    """Lower case, no accents or punctuation: "McDonald's" -> "mcdonalds"."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"['’.]", "", text)).strip()


def any_of(*choices):
    return "(?:" + "|".join(choices) + ")"


FIXES = [(re.compile(rf"\b(?:{heard})\b", re.I), meant) for heard, meant in words("FIXES").items()]
IN_TURN = threading.RLock()  # what you said a moment ago may still be happening while the next thing is being worked out


def one_at_a_time(job):
    @wraps(job)
    def in_turn(*args, **more):
        with IN_TURN:
            return job(*args, **more)

    return in_turn


HINTS = vocab.HINTS + getattr(my_words, "HINTS", "") + shortcuts.hints()


def names_to_expect():
    """Names for the quick ear to be ready for: yours first, then the ones that get mixed up most."""
    mine = []
    if YOUR_LINES.exists():
        for line in YOUR_LINES.read_text(encoding="utf-8").splitlines():
            if not line.startswith("#"):  # the names inside a sentence: "How far is it to Catalina Island"
                mine += re.findall(r"(?<=\s)[A-Z][\w'.-]*(?: [A-Z][\w'.-]*)*", line.strip())
    usual = [name for symbol, name in lessons.favorites().items()]
    return [name.strip() for name in [*mine, *HINTS.split(","), *usual, *SPELLED, "TradingView", "LinkedIn", "Morgan Wallen", "Zach Bryan", "Yahoo Finance", "MarketWatch", "Barchart", "Finviz"] if name.strip() and name.strip() not in ("Claude", "I'm", "I")]
APPS, FOLDERS = words("APPS"), words("FOLDERS")
SITES = {**shopping.SITES, **words("SITES")}
SITES.update({n: words("SITES")[s] for n, s in shopping.NAMES.items() if n in SITES and s in words("SITES")})  # "the Apple Store" and "Apple Store"
SITE_SEARCH = {**shopping.SITE_SEARCH, **words("SITE_SEARCH")}
SYMBOLS = {**words("COMPANIES"), **words("MORE_COMPANIES"), **words("MARKETS")}
MARKETS_BY_NAME = set(words("MARKETS"))
MISHEARD = words("MISHEARD")
MENDS = [(re.compile(heard, re.I), meant) for heard, meant in words("MENDS").items()]
KNOWN_SYMBOLS = set(SYMBOLS.values())
HOME_PAGES = set(SITES.values())
BY_LENGTH = sorted(SYMBOLS, key=len, reverse=True)
TICKERS = {re.sub(r"^.*:|\d?!$", "", s): s for s in reversed(list(SYMBOLS.values()))}
TICKERS.update({n.upper(): s for n, s in SYMBOLS.items() if len(n) <= 4 and n.isalnum()})
CHART_PAGE = "https://www.tradingview.com/chart/"
LAST = globals().get("LAST", {})  # the last chart opened; survives a reload

# ---------------------------------------------------------------- how people ask

GAP = r"[\s,.:;\-]*"
POLITE = re.compile(
    r"^(?:(?:now|ok|okay|all right|alright|so|and|then|hey|hi|hello|hey there|hi there|hello there|yo|um+|uh+|er|well|oh|ah|aight|chill|damn|dang|jeez|geez|whoa|woah|ugh|please|just|next|also|dude|man|bro|good (?:morning|afternoon|evening)|basically|honestly|literally|"
    r"(?:cool|nice|great|perfect|awesome|sweet|bet|good|thanks|thank you|got it|love it|that works|there we go|there you go|that's (?:good|great|perfect|it|the one))(?=[\s,.!]+(?:(?:now|then|and|so|okay|can you|could you|let's|next)\b|(?:go|pull|open|close|scroll|turn|play|click|search|switch|show me|take me)\b(?=.{4})))|"
    r"go ahead and|real quick|quickly|let's|lets|try to|if you (?:can|could)|when you get a (?:chance|minute|second)|do me a favor and|"
    r"(?:would|do) you mind|do you think you (?:can|could)|(?:i was|i'm|i am) (?:just )?(?:wondering|hoping)(?: if)?(?: you)?(?: (?:can|could|might|would))?|i need you to|i want you to|"
    r"why don't (?:you|we)(?: just| maybe)?(?= (?:open|pull|bring|go|search|look|play|pause|close|turn|scroll|click|put|set|show|take|read|find|skip|start|switch|type|press|mute|remind|text|quit|hide|check|zoom)\b)|"
    r"(?:can|could|would|will) (?:you|we|ya)(?: please| just| maybe| possibly| go ahead and)*|i (?:want|need) (?:you )?to(?! see)|i(?:'d| would) like (?:you )?to(?! see)|"
    r"(?:i )?(?:wanna|gotta)(?! see))\b[\s,]*)+", re.I)
DOING = r"(?:pause|open|close|pull|bring|go|turn|scroll|mute|unmute|help|next|previous|take|skip|run|what's|what time|stop|play|show|click|press|search|look|find|type|read|set|remind|zoom|switch|start|refresh|reload|hide|quit|make|put|undo|louder|quieter)"
BY_NAME = re.compile(  # "Shannon", and what the speech model makes of it: "Janin", "Jan and", "channel and", "occasion and" for "okay Shannon"
    r"^(?:(?:hey|hi|ok|okay|so|now|yo)[\s,]+)*(?:shann?[aoei]n|shennon|channon|chann?[ae]n|chenan|shann?ah?|chana|sharon|shan|shen|jann?ine?|jenin|(?<=hey )(?:sean|shawn|shane)|"
    rf"(?:john|jan|jana|chan|chen|sean|shawn|shan|shen|jen|gen|shown|shine|channel|occasion) and(?=[\s,]+{DOING}\b))\b[\s,.:]*", re.I)
TENSE = re.compile(r"^(?:(open|help|scroll|pause|mute|unmute|turn|pull|play|click|search|show|type|start|refresh|reload|zoom|read|resume|minimize|hide|switch|check|copy|press|load|launch)(?:ed|d|es|s)|(skip|stop)(?:ped|s)|(close)(?:d|s)(?= (?:this |the other )?tabs?$))\b", re.I)  # "Shannon opened Spotify": the end of one word ran into the next
WAKE_WORD = re.compile(r"^(?:(?:hey|hi|ok|okay|yo)[\s,]+(?:google|siri|alexa|cortana|bixby|jarvis|claude|skydive|assistant|computer)|(?:alexa|siri|cortana|bixby|jarvis|skydive)|(?:google|assistant|computer),)[\s,.!]+(?=\S)", re.I)
TRAILING = re.compile(
    r"[\s,]+(?:for me|please|(?:real|really) (?:quick|fast)|quickly|right (?:now|quick)|(?<!\bof )(?<!\bsay )(?<!\bno )thanks|(?<!\ba )(?<!\bthe )(?<!\bsay )(?<!\bbig )(?<!\ban )thank you|if you can|"
    r"(?:in|on) a new (?:tab|window)|on (?:the|my) (?:screen|computer|mac|laptop))$", re.I)

# "Pull up" and everything the speech model turns it into: "pull-up", "bullup", "Paul up".
PULL = re.compile(
    rf"^(?:(?:pull|pul|poll|pool|pole|paul|bull)(?:s|ed|ing)?(?:[\s\-]+(?:me|us))?[\s\-]*(?:up+s?|out|op|app)\b|"
    rf"(?:(?:bring|throw|load)(?:ing)?(?:[\s\-]+(?:me|us))?[\s\-]*|pop(?:[\s\-]+(?:me|us))?[\s\-]+)up\b|"
    rf"look(?:ing)?[\s\-]*up\b|"
    rf"search(?:ing)?\b(?:[\s\-]+(?:up|for|online|the (?:web|internet)|on the (?:web|internet)|google))*|"
    rf"google\b(?! (?:is|has|was|just|did|will|earnings|stock|calendar)\b))(?:[\s\-]+(?:for )?(?:me|(?-i:us))\b)?{GAP}", re.I)
# Softer ways to ask. These only count when what follows is something Shannon knows.
ASK = re.compile(
    any_of(
        r"^open(?:ing|ed)?(?! (?:interest|positions?)\b)(?:[\s\-]*up)?", r"^(?:pull|pul|poll|bull|full|fill|fool|call|fire|put|hook|set)(?:[\s\-]+(?:me|us))?(?:[\s\-]+(?:up|of|with))?",
        r"^(?:launch|lunch|start(?: up)?|ring up|hold up|follow up|visit|display|play|watch|load|bring|grab|check(?: out)?|view)",
        r"^(?:go|head|switch|jump|navigate|hop|get)(?: over| back)?[\s\-]*(?:on ?to|into|to|on)", r"^take me(?: over)? to",
        r"^(?:show|give|get|find|hit|send)(?: me| us)?", r"^(?:let me|let's|lets|can i|could i|may i|i (?:want|need|wanna|would like|'d like) to|i'd like to|i wanna|wanna)(?: please)? (?:see|get|look at|have|check|watch)",
        r"^i (?:want|need)", r"^look(?:ing)?(?: at)?",
    ) + rf"\b{GAP}", re.I)
SAFARI = re.compile(
    rf"^(?:(?:open|launch|start|go(?: on)? ?to|go into|go on|go in|get on|hop on|jump on|jump into|head to|switch to|"
    rf"pull up|bring up|use|using|on|in|with)(?: up)? |search (?:on |in |with |using )?)?"
    rf"(?:safari|(?:the|my) browser)(?![\w'’]){GAP}", re.I)
IN_SAFARI = re.compile(r"[\s,]+(?:on|in|into|using|with|through) (?:safari|(?:the|my) browser)$", re.I)
NEW_TAB = r"(?:open(?: up)? |make |start )?(?:a |another )?(?:new |blank )?(?:tab|window)"
LEAD_IN = re.compile(
    rf"^(?:(?:and|then|please|just|to|{NEW_TAB}|(?:click|tap|go)(?: on| to| into| in)? the search bar|"
    r"(?:type )?(?:in|into|in to) the search bar|type(?: in)?|enter|"
    r"(?:do a |run a )?search(?: up)?(?: the web| the internet| online)?(?: for)?|look(?:ing)?(?: up| for| at)|"
    r"google(?! (?:finance|maps|drive|docs|sheets|slides|calendar|news|images?|photos|scholar|translate|flights|"
    r"stock|chart|shares|earnings)\b)|find(?: me)?|show(?: me)?|give me|get me|let me see|i want(?: to see)?|"
    r"pull up|bring up|take me to|check out|visit|navigate to|head (?:over )?to|"
    r"go (?:on to|onto|to|on|over to)|open(?! interest)(?: up)?|launch|for)\b[\s,]*)+", re.I)

# ---------------------------------------------------------------- what belongs to Claude

QUESTION = re.compile(
    r"^(?:what|why|how|who|whom|whose|when|where|which|is|are|am|was|were|do|does|did|should|has|have|had|"
    r"can i|could i|may i|isn't|aren't|don't|doesn't)(?:'s|'re|’s|’re)?\b", re.I)
THEN_THINK = re.compile(
    r"\b(?:and|then)\s+(?:then |also |please )*(?:schedule|set up|post|tweet|share|log|note|record|mark|delete|remove|fill|submit|upload|download|copy|paste|print|export|forward|remind|invite|confirm|cancel|message|rename|save|organi[sz]e|clean|fix|edit|update|ask|decide|determine|identify|rank|list|return|provide|extract|describe|calculate|suggest|recommend)\b|"
    r"(?<=\w )please (?:add|create|schedule|send|set|make|write)\b|(?<=\w )i (?:need|want) to (?:send|write|email|text|reply|post|schedule)\b|"
    r"(?:\b(?:and|then)|,)\s+(?:then |also |please )*(?:schedule|post|tweet|remind|invite|forward|submit|upload|i (?:need|want) to (?:send|write|email|text|reply|post|schedule)|(?:click|tap|press|hit) (?:on )?(?:compose|send|post|submit|the \w+ button))\b|"
    r"\b(?:and|then)\s+(?:then |also )?(?:tell|explain|summari[sz]e|compare|analy[sz]e|give|send|write|read|let me know|sort|"
    r"figure|pick|choose|make|create|add|check|reply|draft|see (?:if|what|how)|find out|help|start|put|email|text)\b|"
    r"\b(?:tell me|what do you|(?:do )?you think|explain|summari[sz]e|compare)\b", re.I)
MAKING = re.compile(r"^set (?:(?:a|an|the|my|up|another)\s+)*(?:\w+\s+)?(?:event|alarm|timer|reminder|meeting|appointment|goal|budget)\b|^(?:make|build|create|draw|design|write|add|fix|update|edit|email|text|send|remind|plan|draft)\b", re.I)
PERSONAL = re.compile(
    r"\b(?:my|our|mine|ours)\b|\bin (?:this|the|that) (?:file|document|doc|code|folder|spreadsheet|sheet|data|dataset|report|text|paragraph|paper|pdf|notes?|transcript|conversation|thread)\b|\b(?:you|we|i|he|she|they) (?:made|built|sent|wrote|did|gave|said|had|have|talked|asked)\b|"
    r"\b(?:last|latest|recent|unread|new) (?:e-?mails?|messages?|texts?)\b|\be-?mails? (?:from|to|about)\b|"
    r"\b(?:inbox|client list|clients|memo|drafts?|readme|attachment|transcript|(?:from|with|for|in) (?:the|our|that) (?:meeting|chat|call))\b|"
    r"^(?:it|that|this|them|those|these)(?: one)?$", re.I)

# ---------------------------------------------------------------- charts

NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30,
    "forty five": 45, "sixty": 60, "ninety": 90,
}
NUMBER = "|".join([r"\d+", r"half an", "half", *sorted(NUMBERS, key=len, reverse=True)])
FRAME = re.compile(
    rf"\b(?:({NUMBER})[\s\-]+)?(minutes?|mins?|hours?|hourly|daily|days?|dailies|weekly|weeks?|monthly|months?)\b(?! (?:yield|treasur|t bill|bill|bond|note|sofr|vix|tips))", re.I)
CHART = re.compile(r"\b(?:charts?|graphs?|candles?|candlesticks?)\b|\bdashboard (?:of|for)\b", re.I)
# "Pull up a cart of Nvidia": only believed when a market or company follows.
ALMOST_CHART = re.compile(
    r"^(?!(?:the )?start of the \w+$)(?:(?:a|an|the)\s+)?(?:\w+[\s\-]+){0,2}?(?:charter\s+(?=\w)|charge(?=\s+of\s)\s+of\s+|(?:charter|chartered|chard|cart|char|charred|chair|tar|chow|shirt|star|chore|shard|sharp|yard|charcoal|cherry|chalk|short|start|shot|church|chat|shark|card|tart|jar|chars|part|art|try)"
    r"\s+(?:of|for|on|off|a)\s+)", re.I)
TRADINGVIEW = re.compile(r"\btradingview\b(?!\.com)", re.I)
INSTEAD = re.compile(r"^.*\b(?:i mean|i meant|no wait|wait no|wait|sorry|actually|make that|or rather)\b[\s,]*(?=\S)", re.I)
NOT_TICKERS = {
    "A", "I", "L", "AI", "AM", "PM", "TV", "US", "OK", "ETF", "CEO", "THE", "S", "P", "ET", "EST", "RSI", "EMA", "OF", "ON", "UP", "GDP", "CPI", "USA",
}
ALSO_A_WORD = set(  # tickers that are words or names of their own, so they only count when a chart is plainly meant: "a chart of hood", "switch it to coin"
    "add ali all alle amp app are ares ark arm ball ben bro car carr cat coin coo cop cor corn cost dal dash deck dell dia dis doc doge dow echo ell erie euro "
    "exe fang fast fico fig fis fix flex ford fox gen gold golf hal has hog hogs hon hood hum ice inc key keys kim kiwi len lin lira lite low luv mar mara mas met "
    "mos move net now nue oats oil oke open otis peg pep pepe peso pins plug pork race reg riot roc rol ross rut sea shop skew snap snow spot spy ste sui tap "
    "tel ter tick total tron uri vici visa wat well yen yuan yum zoom".split())
NEVER_A_TICKER = set("add all are car cop cost day dis fast fix gen has high hon hum its key keys low mar mas met move now open reg sea tap tel ter that the this total wat well".split())
SAID_PLAINLY = set("coin hood snap plug shop cat dash pins net riot fig mara arm".split())  # these are worth believing after "switch it to" and "now", with a chart in front
CHART_WORDS = set(  # words that can sit around a name: "the current Apple stock chart"
    "a an the of for on in at me my up to and go look see stock stocks share shares price prices ticker tickers symbol future "
    "futures contract contracts micro micros e mini live current latest today todays index yield etf inc crypto full "
    "or actually sorry mean i dashboard graph trading view market s off with page right now please some both".split())
LETTERS = {  # letters the speech model writes as words
    "A": ("ay", "a", "eh"), "B": ("bee", "be", "b"), "C": ("see", "sea", "c", "cee"), "D": ("dee", "d"), "E": ("ee", "e"),
    "F": ("ef", "f", "eff"), "G": ("gee", "g", "jee"), "H": ("aitch", "h"), "I": ("eye", "i"), "J": ("jay", "j"), "K": ("kay", "k"),
    "L": ("el", "l", "elle", "ell"), "M": ("em", "m", "am", "um"), "N": ("en", "n", "and", "in", "an"), "O": ("oh", "o"),
    "P": ("pee", "p", "pea"), "Q": ("cue", "queue", "q", "kew", "hue"), "R": ("are", "r", "ar"), "S": ("es", "s", "ess"),
    "T": ("tea", "tee", "t"), "U": ("you", "u"), "V": ("vee", "v"), "W": ("w",), "X": ("ex", "x"), "Y": ("why", "y"), "Z": ("zee", "z"),
    "ES": ("yes", "es", "ess"), "NQ": ("nq",), "CL": ("cl",), "QQ": ("qq",),
}
SPOKEN = {}
for _letter, _sounds in LETTERS.items():
    for _sound in _sounds:
        SPOKEN.setdefault(_sound, []).append(_letter)


def sound(text):
    """A rough spelling of how something sounds, so "palanteer" and "palantir" come out alike."""
    text = text.replace(" ", "")
    for old, new in (("ph", "f"), ("gh", "g"), ("ck", "k"), ("sch", "sk"), ("tch", "ch"), ("dg", "j"), ("wh", "w"), ("qu", "kw"), ("x", "ks")):
        text = text.replace(old, new)
    text = re.sub(r"c(?=[eiy])", "s", text)
    text = re.sub(r"c(?!h)", "k", text).replace("q", "k").replace("z", "s").replace("v", "f").replace("d", "t").replace("b", "p")
    text = text[:1] + re.sub(r"[aeiouyhw]", "", text[1:])
    return re.sub(r"(.)\1+", r"\1", re.sub(r"^[aeiouy]", "a", text))


BY_SOUND = sounds.Names({name: SYMBOLS[name] for name in SYMBOLS if len(name.replace(" ", "")) >= 3 and not name.isdigit()})
SOUNDS = [(name, name.replace(" ", ""), sound(name)) for name in SYMBOLS if len(name.replace(" ", "")) >= 3 and not name.isdigit()]


@lru_cache(maxsize=4096)
def sounds_like(phrase):
    """The closest market or company name, or None if nothing is close."""
    joined, heard = phrase.replace(" ", ""), sound(phrase)
    if len(joined) < 4 or len(heard) < 2:
        return None
    best, name = 0, None
    for candidate, spelled, said in SOUNDS:
        if abs(len(spelled) - len(joined)) > 4:
            continue
        spelling = SequenceMatcher(None, joined, spelled).ratio()
        if spelling < 0.5:
            continue
        if len(spelled) == 3 and not (heard == said and len(said) == 3):  # "vayix" -> "vix"
            continue
        score = 0.5 * spelling + 0.5 * SequenceMatcher(None, heard, said).ratio()
        if heard == said and len(said) >= 3:
            score = max(score, 0.87)
        if score > best:
            best, name = score, candidate
    return name if best >= (0.8 if len(joined) > 5 else 0.86) else None


def spelled_out(tokens):
    """["em", "yes"] -> MES. Only returns tickers Shannon knows."""
    if not 1 < len(tokens) <= 5 or any(t not in SPOKEN for t in tokens):
        return None
    for letters in product(*(SPOKEN[t] for t in tokens)):
        if "".join(letters) in TICKERS:
            return TICKERS["".join(letters)]
    return None


def interval(match):
    count, unit = (match.group(1) or "1").lower(), match.group(2).lower()
    if count.startswith("half"):
        return "30"
    count = NUMBERS.get(count) or int(count)
    if unit.startswith("min"):
        return str(count)
    if unit.startswith("hour"):
        return str(count * 60)
    return ("" if count == 1 else str(count)) + unit[0].upper()


def to_future(symbol, plain):
    if re.search(r"\b(?:futures?|e ?mini|micros?)\b", plain):
        symbol = vocab.FUTURES.get(symbol, symbol)
        if re.search(r"\bmicros?\b", plain):
            symbol = vocab.MICROS.get(symbol, symbol)
    return symbol


TIMELY = sorted((name for name in SYMBOLS if FRAME.search(name)), key=len, reverse=True)  # "months supply of houses" isn't a monthly chart
AND_ALSO = re.compile(r"\s*(?:,|\b(?:and|versus|vs|against|compared (?:to|with)|or|plus)\b)[\s,]*", re.I)


def one_company(plain):
    """The symbol when all of the words together are one company's name: "Southern Copper" isn't Southern Company and copper."""
    plain = re.sub(r"^(?:the|a|an) ", "", plain)
    if plain in SYMBOLS or " " not in plain or plain in companies.EVERYDAY or all(norm(part) in SYMBOLS for part in AND_ALSO.split(plain) if part.strip()):
        return None
    return companies.BY_STOCK.get(plain) or companies.BY_THEME.get(plain) or companies.BY_FUND.get(plain)


LETTERS_AND = re.compile(r"(?<![\w&'])((?:[A-Z][\s,.\-]{0,2}){1,3}(?:and |& ?)[A-Z])(?![\w&'])")


def with_an_and(letters):
    """The company for "P, J, and E" or "A, T and T": letters with an "and" in them are one name, not three charts."""
    heard = aloud(re.sub(r"[,.\-]", " ", letters.replace("&", " and ")))
    away, name = min((min(sounds.distance(a, b, 99) / max(len(a), len(b), 1) for a in heard for b in aloud(said)), name) for name, said in SAID_ALOUD.items() if " and " in said)
    return one_market(name) if away <= 0.25 else None


def read_chart(text, guess=True):
    """Returns (symbols, timeframe, the words we don't recognize)."""
    if re.search(r"\bzoom (?:in|out)\b", text, re.I):
        return [], None, ["zoom"]  # not Zoom's chart
    text = re.sub(r"[\"“”?!]", " ", text)
    plainly = re.search(r"\b(?:charts?|graphs?) (?:of|for) (AI|ET|ON|PM)[\s.!]*$", text)  # said this way they're stocks: C3.ai, Energy Transfer, ON Semi and Philip Morris
    said = f" {norm(text)} "
    timely = next((name for name in TIMELY if f" {name} " in said), None)
    if timely:
        around = said.replace(f" {timely} ", " ")
        frame, left = FRAME.search(around), FRAME.sub(" ", around).split()
        if all(w in CHART_WORDS or w in ("chart", "charts", "graph", "tradingview", "candles") for w in left):
            return [SYMBOLS[timely]], frame and interval(frame), []
    frame = FRAME.search(text)
    text = FRAME.sub(" ", text)
    text = re.sub(r"\b(?:tradingview|charts?|graphs?|candles?|candlesticks?|time ?frame)\b", " ", text, flags=re.I)
    text = re.sub(r"\b[A-Z](?:[\s.\-]+[A-Z]\b){1,4}\.?", lambda m: re.sub(r"[^A-Z]", "", m.group()), text)  # "M-C-L"
    plain = f" {norm(text)} "
    everything, found = plain, []
    odd = " ".join(w for w in re.sub(r"^\s*(?:(?:a|an|the|of|for|on|me|up)\s+)+", "", plain).split())
    if guess and odd in MISHEARD:
        return [MISHEARD[odd]], frame and interval(frame), []
    whole = one_company(odd) or stocks.fund_by_ear(odd)  # "P. Jan" is PJAN
    if whole:
        return [whole], frame and interval(frame), []
    without_s = norm(re.sub(r"[’']s\b", "", text))
    for plain in (plain, f" {without_s} "):  # then without 's: "Apple's chart"
        for name in BY_LENGTH:
            if f" {name} " in plain:
                found.append((plain.index(f" {name} "), to_future(SYMBOLS[name], everything)))
                while f" {name} " in plain:
                    plain = plain.replace(f" {name} ", " | ")
        if found:
            break
    letters = None if found else LETTERS_AND.search(text)
    if letters:
        named = with_an_and(letters[1])
        if named or len(re.findall(r"[A-Z]", letters[1])) > 2:
            return [named] if named else [], frame and interval(frame), [] if named else norm(letters[1]).split()
    if not found:
        found = [(text.index(t), TICKERS.get(t, t)) for t in re.findall(r"\b[A-Z]{1,5}\b", text) if (t not in NOT_TICKERS or plainly and t == plainly[1]) and (t in TICKERS or t not in companies.ACRONYMS)]
        plain = " ".join(w for w in plain.split() if w.upper() not in {t for t in re.findall(r"\b[A-Z]{1,5}\b", text)} or w.upper() in NOT_TICKERS)
    extra = [w for w in plain.split() if w not in CHART_WORDS and w != "|"]
    if not found and len(extra) == 1 and len(extra[0]) >= 3 and extra[0].upper() in TICKERS and extra[0] not in ALSO_A_WORD:  # "nvda"
        return [to_future(TICKERS[extra[0].upper()], everything)], frame and interval(frame), []
    if found and extra and guess:  # "microcrude oil" is one name, not "oil" and something else
        name = sounds_like(" ".join(w for w in everything.split() if w in SYMBOLS or w not in CHART_WORDS or w == "micro"))
        if name and len(name.split()) > 1 and not extra[1:]:
            return [to_future(SYMBOLS[name], everything)], frame and interval(frame), []
    if not found and guess:
        tokens = plain.split()
        while tokens and tokens[0] in {"a", "an", "the", "of", "for", "on", "off", "me", "up"} and len(tokens) > 1:
            tokens.pop(0)
        while tokens and tokens[-1] in {"stock", "stocks", "share", "shares", "futures", "future", "please", "now", "price"}:
            tokens.pop()
        symbol = MISHEARD.get(" ".join(tokens)) or MISHEARD.get(norm(text)) or spelled_out(tokens)
        symbol = symbol and to_future(symbol, everything)
        if not symbol and tokens and len(tokens) <= 4:
            name, just_like = sounds_like(" ".join(tokens)), by_sound(" ".join(tokens), sure=0.97)
            if just_like and just_like[0] and not (name and sounds.sounds(name) == sounds.sounds(" ".join(tokens))):  # "Kamiko" sounds just like Cameco, and only a bit like Kimco
                return [to_future(just_like[0], everything)], frame and interval(frame), []
            symbol = name and to_future(SYMBOLS[name], everything)
            if not symbol and len(" ".join(tokens)) >= 4:  # nothing close in spelling, so go by sound
                tail = re.search(r"([A-Z][\w'&.\-]*(?: [\w'&.\-]+)*)[\s.,!?]*$", text)
                capital = bool(tail and norm(tail[1]) == " ".join(tokens))
                symbol = BY_SOUND.match(" ".join(tokens).capitalize() if capital else " ".join(tokens), 0.86, 0.92, 0.05)
                symbol = symbol and to_future(symbol, everything)
        if symbol:
            return [symbol], frame and interval(frame), []
    return list(dict.fromkeys(s for _, s in sorted(found))), frame and interval(frame), extra


LOOKING = (  # "show me", "let me see", "I want to look at", "pull up"
    r"(?:(?:(?:can|could|may) i|let me|let's|lets|i (?:kind of |kinda |sort of |just |really )?(?:want|need|would like|'d like) to|i'd like to|i wanna|wanna)? ?(?:see|look at|check(?: out)?|get|have|watch|pull up|bring up|go to)|(?:show|give|get|find|hit)(?: me| us)?(?: with)?|gimm(?:e|ie)|"
    r"(?:pull|bring|put|throw|load|get)(?: me)? up|(?:pull|bring|hand|throw|find|load) (?:me|us)|(?:go|switch|flip|jump|head|move|hop)(?: over| back)? to|open(?: up)?|take me to|do|try|chart|i (?:want|need))"
)
A_FRAME = rf"(?:(?:{NUMBER})[\s\-]+(?:minutes?|mins?|hours?|days?|weeks?|months?)|hourly|daily|dailies|weekly|monthly)"
ON_A_FRAME = re.compile(rf"^(?:{LOOKING}[\s,]+)?(?:(?:the |a |an |it on the )?(?P<f>{A_FRAME})(?: (?:charts?|candles?|time ?frame|view))?(?: (?:on|for|of|in|with))? (?P<n>.+)|(?P<n2>.+?)(?: (?:on|at|in|with))? (?:the |a |an )?(?P<f2>{A_FRAME})(?: (?:charts?|candles?|time ?frame|view))?)$", re.I)
WHAT_IT_LOOKS_LIKE = re.compile(rf"^{LOOKING}[\s,]+(?:what|how|where)\s+(?P<n>.+?)(?:'s|\s+is|\s+are|\s+has been|\s+have been)?\s+(?:look(?:s|ing)?(?: like)?|doing|done|trading(?: at)?|moving|holding up|acting|at|did)(?:\s+(?P<w>.+))?$", re.I)
PULL_IT_UP = re.compile(r"^(?P<n>.{3,70}?)[\s,.!?]+(?:(?:can you|could you|please|just|go ahead and|so|and)\s+)*(?:(?:pull|bring|put|throw|load|get) (?:it|that|this|one|them|those) up|show (?:it to )?me|let me see(?: it)?)(?: (?:for me|please|real quick|on (?:the|my) screen|on tradingview))*$", re.I)


SHOWS = re.compile(rf"^{LOOKING}[\s,]+(?P<n>.*\b(?:charts?|graphs?)\b.*)$|^(?:what|how)(?:'s| does| do| is)? (?P<n2>.*\b(?:chart|graph)\b.*?) (?:look(?:s|ing)?(?: like)?|doing)(?: (?:today|now|right now|on .+))?$|^(?:type|put|enter|plug|throw|search)(?: in| up)? (?P<n3>.+?) (?:into|in|on|onto) (?:the |my )?(?:tradingview|charts?)$|^(?:put|throw|load|get|have) (?:the |a |up )?(?P<n4>.+\b(?:chart|graph)) up$", re.I)
THE_STOCK = re.compile(r"^(?:(?:let me|can i|i (?:want|need|wanna)(?: to)?|i'd like to) (?:see|look at|check|get)|(?:show|give|get)(?: me)?|(?:pull|bring)(?: me)? up|check(?: out)?|look at) (?P<n>.{2,60}?)(?:[’']s)? (?:stock|shares|ticker)(?: (?:now|please|for me|real quick))?$", re.I)  # "show me Hoka's stock"
ON_THAT_FRAME = re.compile(rf"^(?:what|how)(?:'s| does| do| is| are|s)? (?P<n>.{{2,60}}?) (?:look(?:s|ing)?(?: like)?|doing|trading) on (?:the|a) (?P<f>{A_FRAME})(?: (?:chart|time ?frame|candles?))?$", re.I)  # "what does Dutch Bros look like on the daily"
SOUNDS_LIKE_CHART = re.compile(r"^(?:a |the )?(?:start|chard|char|chart|cart|shard|sharp) (?:of|for|on) (?P<n>(?!(?:the|a|my|our|this|that|it)\b).+)$", re.I)  # "start of JP Morgan"
SHORT_FRAME = r"(?:1|2|3|5|10|15|30|45|one|two|three|five|ten|fifteen|thirty|forty[\s\-]five)"
ON_THE_FIVE = re.compile(rf"^(?P<n>.+?) on (?:the|a) (?P<f>{SHORT_FRAME})$", re.I)  # "SPY on the 15"
CHART_OPENER = re.compile(
    rf"^(?:(?:actually|okay|ok|and|then|now|next|so|also|alright|cool|nice|great|perfect|good|yeah|no|nah|wait|let's|please)[\s,]+)*"
    rf"(?P<o>(?:do |show me |give me )?(?:the )?same(?: (?:thing|chart|one|time ?frame|view|set ?up|interval))?(?: (?:for|but|with|on|in))+|{LOOKING}|(?:(?:go|flip|switch|jump|take it|take me) )?back (?:to|on)|(?:what|how) about|what if (?:we do|it's|you do)|(?:pull|show me|get|open|throw)(?: up)? (?:it|this|that|the chart)(?: up)? on|(?:make|change|switch|set|turn|put|flip|move|bump|take|drop|bring|kick|swap|update|run)(?: (?:it|this|that|them|(?:the|this|that) (?:chart|ticker|symbol|stock|time ?frame|interval|graph)))?(?: (?:over|back|up|down|out))*(?: (?:to|on|onto|into|for|with|at))?|same (?:thing|chart|one)|try|do|on|to|now|next|actually)[\s,]+"
    r"(?P<r>(?:the |a |an )?.+?)(?:\s+(?:now|instead|next|please|chart|time ?frame|candles?|view|again|real quick|for me|over here))*$", re.I)


PRICE_OF = {}  # {a chart's address: its symbol} when you asked what it's at, so the answer can come off a chart that's open already
NOTES = {}  # what to say when a page opens, instead of its address: "Ozempic is Novo Nordisk (NVO)"
JUST_THE_NAME = re.compile(  # what's around the name: "a chart of", "'s stock", "for me"
    r"^(?:(?:a|an|the|me|us|up|of|for|on|off|to|with|stock|stocks|share price|price|ticker|company (?:called|named)|live|current|tradingview|charts?|graphs?|candles?|candlesticks?|show|see|look at|pull up)\b[\s,.:]*)+(?=\S)|"
    r"[\s,.]+(?:(?:stock|stocks|shares?|ticker|price|prices|chart|charts|graph|graphs|now|please|on tradingview|in tradingview|tradingview|today|right now|for me)\b[\s,.?!]*)+$", re.I)


HOW = {"exactly": False, "sounded": False, "quickly": False, "live": False}  # how the last company was recognized. quickly: skip going by sound, while comparing guesses


@lru_cache(maxsize=1)
def by_their_sound():
    """Every name worth guessing at, for when the speech model wrote something close: "Calloway", "Duchess Bros", "astrolabs"."""
    names = {name: (symbol, "") for name, symbol in companies.BY_STOCK.items() if symbol in companies.WELL_KNOWN}
    products = {**{name: (None, company) for name, company in companies.NO_STOCK.items()}, **{name: (symbol, "") for name, symbol in companies.MADE_BY.items()}}
    names.update({name: (symbol, "") for each in (companies.BY_THEME, companies.RUN_BY) for name, symbol in each.items()})
    return [sounds.Names({name: meant for name, meant in each.items() if len(name.replace(" ", "")) >= 4}) for each in ({**names, **products}, products)]


def by_sound(name, products=False, sure=0.88):
    """(the ticker, or None and the company if it's private), when a name sounds close enough to one Shannon knows."""
    bare = re.sub(r"^(?:the|a|an) ", "", name)
    if not 4 <= len(name.replace(" ", "")) <= 40 or len(name.split()) > 7 or bare in companies.NOT_NAMES and bare == name:
        return None
    names = by_their_sound()[products]
    meant, score, lead = max((names.closest(each) for each in {name, bare} if each not in companies.NOT_NAMES), key=lambda found: found[1], default=(None, 0, 0))
    close = score >= sure and lead >= 0.05 or score >= 0.97 and lead >= 0.02 or sure <= 0.88 and " " in name and score >= 0.83 and lead >= 0.2
    return meant if meant and close else None


def company_by_sound(text, sure=0.88, usual=None):
    """The chart for a company whose name came out a little wrong. Only for when you've said "chart"."""
    if simple_name(text) in SITES:
        return None  # "Volland" isn't Poland
    if HOW["quickly"]:
        return None
    name, frame = company_name(text)
    plain = norm(name)
    if all(word in CHART_WORDS or word in ("chart", "charts", "graph", "graphs") for word in plain.split()):  # just "pull up a chart"
        return None
    made = next((match["n"] for match in (ask.fullmatch(plain) for ask in companies.ASKS[:3]) if match), None)
    meant = by_sound(made, products=True, sure=sure - 0.04) if made else by_sound(plain, sure=sure)
    if not meant:
        return None
    HOW["sounded"] = True
    symbol, called = meant
    if not symbol:
        return "refuse", f"There's no stock for {companies.spelled(called)}. The company is private."
    opened = open_charts([symbol], frame or usual)
    NOTES[opened[1]] = f"{companies.name_of(symbol) or symbol} ({symbol})"
    return opened


def company_name(text):
    """(the name in "a five minute chart of the company that makes Ozempic", the time frame)."""
    text = re.sub(r"[\"“”?!]", " ", text)
    frame = FRAME.search(text)
    text = re.sub(r"\s+", " ", FRAME.sub(" ", text)).strip(" ,.")
    tail = re.search(r"\b(?:charts?|graphs?|stock|ticker)\s+(?:of|for|on)\s+(.+)$", text, re.I)
    if tail:
        text = tail[1]
    if companies.exactly(norm(text)):  # "Live Ventures", "On Running"
        return text, frame and interval(frame)
    text = re.sub(r"[’']s$", "", JUST_THE_NAME.sub("", JUST_THE_NAME.sub("", text)).strip(" ,.'"))
    return text, frame and interval(frame)


def each_company(names):
    """The symbol of each one, keeping "Bath and Body Works" whole. None for a name that isn't a company."""
    found, at = [], 0
    while at < len(names):
        both = norm(" and ".join(names[at : at + 2])) if at + 1 < len(names) else ""
        together = both and (SYMBOLS.get(both) or (companies.look_up(both) or companies.Known(None, "")).symbol)
        found.append(together or one_market(names[at]) or None)
        at += 2 if together else 1
    return found


def company_chart(text, strict=False, usual=None):
    """Charts by what a company makes, who runs it, or what it's called: "the maker of the iPhone", "Taco Bell", "Nike and Adidas"."""
    name, frame = company_name(text)
    frame = frame or usual
    plain = norm(name)
    if not plain or plain in SYMBOLS or len(plain.split()) > 12 or spelled_out(plain.split()):
        return None
    found = companies.look_up(plain, strict)
    if not found and not strict:
        each = each_company([part.strip() for part in AND_ALSO.split(name) if part.strip()])
        return open_charts(list(dict.fromkeys(each)), frame) if 2 <= len(each) <= 4 and all(each) else None
    if not found:
        return None
    HOW["exactly"] = True
    if not found.symbol:
        return "refuse", f"There's no stock for {companies.proper(plain) or name}. " + (f"{found.who} {'are' if found.who.endswith('companies') else 'is'} private." if found.who else "The company is private.")
    opened = open_charts([found.symbol], frame)
    if found.who and norm(found.who) != plain:
        NOTES[opened[1]] = f"{name[:1].upper() + name[1:]}: that's {found.who} ({found.symbol})"
        if len(NOTES) > 20:
            NOTES.pop(next(iter(NOTES)))
    return opened


def one_market(name):
    """The one symbol this is the name of, and nothing else."""
    if re.fullmatch(r"(?:my|your|our|the) bank", name.strip(" ,.?!"), re.I):
        return None  # where your money is, and not a ticker that sounds like it
    if norm(name) in MISHEARD:
        return MISHEARD[norm(name)]
    symbols, frame, extra = read_chart(name, guess=False)
    if len(symbols) == 1 and not extra and not frame:
        return symbols[0]
    known = companies.look_up(norm(name)) if name.strip() else None
    return known and known.symbol


ONE_OVER_ANOTHER = [re.compile(ask, re.I) for ask in (  # "the gold to silver ratio", "the spread between the 2 year and the 10 year"
    r"(?P<how>ratio|spread|difference)(?: (?:of|between|for|on))? (?P<a>.+?)(?: (?:to|and|over|versus|vs\.?|against|divided by|minus) |\s*/\s*)(?P<b>.+)",
    r"(?P<a>.+?)(?: (?:to|over|versus|vs\.?|against) |\s*[/\-]\s*)(?P<b>.+?) (?P<how>ratio|spread)",
    r"(?P<a>.+?) (?P<how>over|divided by|minus) (?P<b>.+)",
)]


def two_markets(name):
    """"gold oil", heard without its comma: ["gold", "oil"]. None when it's one thing, or when either half isn't."""
    words = name.split()
    if not 2 <= len(words) <= 9 or one_market(name):
        return None

    def each(words):
        for at in range(min(4, len(words)), 0, -1):
            one_of_them = " ".join(words[:at])
            if norm(re.sub(r"^the ", "", one_of_them, flags=re.I)) in SYMBOLS or re.fullmatch(r"[A-Z]{2,5}", one_of_them) and one_of_them in TICKERS:
                rest = each(words[at:]) if words[at:] else []
                if rest is not None:
                    return [one_of_them, *rest]
        return None
    found = each(words)
    return found if found and len(found) > 1 else None


def ratio(text, usual=None):
    """One market divided by another, or minus another for a spread. TradingView draws those as "NVDA/AMD"."""
    name, frame = company_name(text)
    name = re.sub(r"^(?:the|a|an) ", "", name, flags=re.I)
    if norm(name) in SYMBOLS:  # "2s10s spread" has a chart of its own
        return None
    pairs = [(match["a"], match["b"], match["how"]) for match in (ask.fullmatch(name) for ask in ONE_OVER_ANOTHER) if match]
    words, how = name.split()[:-1], name.split()[-1:]
    if how and how[0].lower() in ("ratio", "spread") and 2 <= len(words) <= 6:  # "gold silver ratio"
        pairs += [(" ".join(words[:i]), " ".join(words[i:]), how[0]) for i in range(1, len(words))]
    for a, b, how in pairs:
        first, second = one_market(a), one_market(b)
        if first and second and first != second:
            years = [re.fullmatch(r"TVC:US(\d\d)(M?)Y", each) for each in (first, second)]
            if how.lower() in ("spread", "difference") and all(years):  # a yield spread is always the longer one minus the shorter
                first, second = sorted((first, second), key=lambda each: -int(each[6:8]) / (12 if "MY" in each else 1))
            return open_charts([f"{first}{'-' if how.lower() in ('spread', 'difference', 'minus') else '/'}{second}"], frame or usual)
    return None


def heard_as(name):
    """The market for what the speech model wrote, when it isn't one by itself: "MD" -> AMD, "Carfan" -> Carvana. None if nothing Shannon knows is close."""
    symbols, frame, extra = read_chart(name, guess=False)
    if symbols and not extra and all(symbol in KNOWN_SYMBOLS for symbol in symbols):
        return symbols, frame
    plain = re.sub(r"^(?:the|a|an) ", "", norm(re.sub(r"\b(?:charts?|graphs?|stock)\b", " ", name, flags=re.I)))
    if plain in MISHEARD:
        return [MISHEARD[plain]], frame
    known = company_chart(name)
    if known and known[0] == "url":
        return [parse_qs(urlparse(known[1]).query)["symbol"][0]], frame
    symbols, frame, extra = read_chart(name, guess=True)
    return (symbols, frame) if symbols and not extra and all(symbol in KNOWN_SYMBOLS for symbol in symbols) else None


def ticker_word(name, words=None):
    """The symbol for a ticker that's also a word: "hood" -> HOOD. words: only these."""
    word = norm(re.sub(r"^(?:a|of|for|on|to)\s+", "", name.strip(), flags=re.I))
    return TICKERS.get(word.upper()) if len(word) >= 3 and word.isalpha() and (word in words if words else word not in NEVER_A_TICKER) else None


MARKETS_IN = re.compile(r"\s*,\s*(?:and\s+)?|\s+(?:and|&|versus|vs\.?|next to|beside)\s+", re.I)
NOT_BY_HAND = re.compile(  # what TradingView does with a key of its own: (what you'd call it, the key)
    r"^(?:(?:can you |could you |please |now |let's )*(?:add|put|throw|turn on|show(?: me)?|give me|include|insert|apply|use|draw|make|set(?: up)?|create|place|remove|take off|turn off|hide|delete|get rid of|clear|lose|ditch|reset|(?:switch|change|flip|turn|set|put)(?: (?:it|this|that|the chart|this chart))?(?: back)? (?:to|into|in)|make (?:it|this|the chart)|go (?:back )?to))\b(?: (?:up|on|in|a|an|the|my|some|all(?: of)?|those|these|it|me|new|price))*\s*"
    r"(?P<w>(?:\d+(?:,? (?:and )?\d+)* )?(?:(?:day|period|simple|exponential|weighted|volume weighted|anchored) )*(?:moving averages?|smas?|emas?|vwap|v wap|rsi|r s i|macd|mac d|bollinger(?: bands?)?|volume profile|keltner(?: channels?)?|atr|stochastics?|ichimoku(?: cloud)?|indicators?|super ?trend)|(?P<t>trend ?lines?)|(?P<h>horizontal lines?|lines? (?:at|on) [\d,. a-z]+|(?:support|resistance)(?: (?:line|level)s?)?)|(?P<f>fib(?:onacci)?s?(?: \w+)?)|(?P<a>(?:price )?alerts?)|(?P<r>chart(?= *$)|(?:the )?chart layout)|(?P<k>(?:a )?(?:line|bar|area|candle(?:stick)?|heikin ashi|renko|hollow candle)s? charts?|candles|candlesticks|bars|heikin ashi))\b(?: .{1,40})?$", re.I)


OFF_THE_CHART = re.compile(r"^(?!turn\b.*\bvolume)(?:take|turn|get|remove|hide|delete|lose|clear|get rid of|drop) (?:(?:off )?(?:all |all of )?(?:the|my|those|these) (?P<w>indicators?|lines?|drawings?|studies|trend ?lines?|moving averages?|emas?|smas?|volume(?: bars?)?|vwap|rsi|macd)(?: off)?)(?: (?:the|this|my) chart)?$", re.I)


def what_to_type(indicator):
    """What you'd do on TradingView to put that on: "the 200 day moving average" is called Moving Average there, and 200 is its length."""
    lengths = re.findall(r"[0-9]+", indicator) if re.search(r"average|sma|ema", indicator, re.I) else []
    name = re.sub(r"^(?:[0-9]+(?:,? (?:and )?[0-9]+)* )?(?:(?:day|period|week)s? )?", "", indicator.strip(), flags=re.I)
    return f"press / and type {name}" + (f". Then set its length to {lengths[0]}" + "".join(f", and add it again for {length}" for length in lengths[1:]) if lengths else "")


def more_about_charts(text):
    """Several charts at once, the one before this, seconds, and what only you can press on TradingView."""
    said = re.sub(r"^(?:now|then|okay|ok|and|so)[\s,]+", "", text.strip(" ,.?!"), flags=re.I)
    on_one = on_charts()
    back = how_far_back(said)
    if back:
        return back
    several = re.fullmatch(rf"(?:(?:{OPENING}|give me|let me see|get me)(?: me)?(?: up)?\s+)(?P<l>\S.*(?:,| and ).*\S)", said, re.I)
    names = [re.sub(r"^(?:the|a|my) ", "", norm(name)) for name in re.split(r"\s*(?:,\s*(?:and\s+)?|\band\b)\s*", several["l"]) if name.strip()] if several else []
    names = [norm(re.sub(r"^the ", "", part)) for name in names for part in (None if name in TRADED else two_markets(name)) or [name]]  # "gold silver crude and natural gas"
    if 2 <= len(names) <= 6 and all(name in TRADED for name in names) and not re.search(r"\b(?:color|colour|paint|jewelry|ring|coins?)\b", said, re.I):  # "pull up gold, silver and copper"
        return open_charts([one_market(name) for name in names], None)
    if re.fullmatch(r"(?:open|launch|visit|(?:go|take me|head)(?: over)? to)(?: up)? (?:the )?bar ?chart(?:\.com|'s)?(?: (?:website|site))?", said, re.I):
        return "url", "https://www.barchart.com"  # "a bar chart" is a kind, and Barchart is a site
    if re.fullmatch(r"(?:(?:go|switch|jump|flip|take me) (?:back )?to|show me|pull up|back to|bring back|open|bring up) (?:the |my )?(?:last|previous|other) chart(?: (?:again|i was on|i had(?: up| open)?|up|back up))*|(?:the )?previous chart|(?:the )?last chart|go back (?:a|one) chart", said, re.I):
        now = parse_qs(controls.FRONT["page"].partition("?")[2]).get("symbol", [LAST.get("symbol") or ""])[0]
        before = next((page for _, page in reversed(OPENED) if page.startswith(CHART_PAGE + "?") and parse_qs(page.partition("?")[2]).get("symbol", [""])[0] not in ("", now)), None)
        return ("url", before) if before else ("tab", ("find", ["tradingview.com/chart"], CHART_PAGE))
    if re.fullmatch(r"(?:open|pull up|show me|bring up|go to|let me see)(?: up)? all (?:of )?(?:my |the )?charts", said, re.I):
        return "tab", ("find", ["tradingview.com/chart"], CHART_PAGE)
    if on_one and re.fullmatch(r"(?:make |put |turn |open )?(?:the |this |my )?(?:chart |it )?(?:in |into |on )?full[\s-]?screen(?: (?:the |this |my )?chart)?(?: mode)?|(?:make|blow up|enlarge|expand) (?:the |this |my )?chart(?: (?:bigger|full size|fill the (?:whole )?screen|up))?", said, re.I):
        return "video", ("full screen", True)
    together = re.fullmatch(rf"(?:(?:{OPENING}|put|place|give me|let me see)(?: me)?(?: up)?\s+)?(?:the |a )?(?P<n>.+?)(?: charts?)?(?: (?:right )?(?:side by side|next to each other|beside each other|in split screen|on a split screen))|split (?:the |my )?screen (?:with |between |for )?(?P<n2>.+)|(?:put|show(?: me)?|open|place) (?P<n3>.+? (?:next to|beside) .+)", said, re.I)
    tabs = together or re.fullmatch(rf"{OPENING}\s+(?P<n>.+?)(?: charts?)? in (?:two|three|four|five|\d|separate|different|their own|new|other)(?: (?:separate|different|new))? tabs", said, re.I) or re.fullmatch(rf"(?:{OPENING}|give me|let me see)\s+(?:me )?(?:(?:two|three|four|five|six|\d) )?charts?(?: (?:of|for))?[\s,:]+(?P<n>.+)", said, re.I)
    if tabs:
        names = [re.sub(r"^(?:the|a|and)\s+|(?:'s)?\s+charts?$", "", name.strip(), flags=re.I) for name in MARKETS_IN.split(next(found for found in tabs.groupdict().values() if found)) if name.strip()]
        names = [part for name in names for part in (two_markets(name) or [name])]  # "gold oil, the dollar and bitcoin"
        found = [one_market(name) for name in names] if 2 <= len(names) <= 6 else []
        if found and all(found) and len(set(found)) == len(found):
            pages = [chart_url(symbol, LAST.get("frame") if on_one else None) for symbol in found]
            return ("two windows", pages) if together and len(pages) == 2 else ("urls", pages)
    said = re.sub(r"^compared (?=(?:to|with|against) )", "compare it ", said, flags=re.I) if on_one else said  # "compare it to the S&P", run together
    against = on_one and re.fullmatch(r"(?:(?:can you |let's |please )*compare|(?:put|show me|pull up|give me)) (?:the )?(?P<a>.+?)(?: charts?)? (?:and|to|with|versus|vs\.?|against|next to|beside) (?:the )?(?P<b>.+?)(?: charts?)?", said, re.I)
    with_this = against and LAST.get("symbol") and [LAST["symbol"] if re.fullmatch(r"(?:it|this|that|these)(?: (?:one|chart|stock))?|what i have up", against[side], re.I) else one_market(against[side]) for side in "ab"]
    if with_this and LAST["symbol"] in with_this and all(with_this) and with_this[0] != with_this[1]:  # "compare it to the S&P": the one you're on stays on the left
        return "two windows", [chart_url(symbol, LAST.get("frame")) for symbol in sorted(with_this, key=lambda symbol: symbol != LAST["symbol"])]
    if against and one_market(against["a"]) and one_market(against["b"]) and one_market(against["a"]) != one_market(against["b"]):
        return "two windows", [chart_url(one_market(against[side]), LAST.get("frame")) for side in "ab"]
    seconds = re.fullmatch(rf"(?:(?:go|switch|flip|jump|change|move|drop|take)(?: it| the chart| me)?(?: down| over| back)? to |make it |put it on |show me |pull up |give me |on )?(?:the |a )?(?P<n>1|5|10|15|30|45|one|five|ten|fifteen|thirty|forty[\s-]five)[\s-]seconds?(?: (?:charts?|time ?frame|candles?))?(?: (?:of|for|on) (?P<m>.+))?", said, re.I)
    if seconds and (on_one or seconds["m"]) and (seconds["m"] or re.search(r"\bchart|candle|frame\b|^(?:go|switch|flip|make|put|on|change|drop|the)\b", said, re.I)):
        symbol = one_market(seconds["m"]) if seconds["m"] else LAST.get("symbol")
        if symbol:
            return open_charts([symbol], f"{int(controls.number(seconds['n'].replace('-', ' ')))}S")
    if on_one and re.fullmatch(r"(?:draw|put|add|make|mark|drop)(?: me)?(?: (?:a|an|the|this|that|my))?(?: (?:horizontal|vertical|straight|red|green|new))* ?(?:line|level|spot|price|zone|box|rectangle|arrow)s?(?: (?:here|there|at .+|on (?:this|the|that) .+|right (?:here|there)|for me|off|up))*", said, re.I):
        kind = "Option-V draws a line down through the time you're pointing at" if re.search(r"vertical", said, re.I) else "Option-Shift-R draws a box" if re.search(r"zone|box|rectangle", said, re.I) else "Option-H draws a line at the price you're pointing at"
        return "refuse", f"I don't press anything on TradingView, so nothing gets traded by accident. On the chart, {kind}."
    ticker_five = re.fullmatch(rf"(?P<n>[A-Za-z][\w&. -]{{0,24}}?)(?: on)?(?: the| a)? (?P<f>{SHORT_FRAME})(?: (?:please|now|chart))?", said, re.I)
    if ticker_five and on_one and not re.match(r"(?:go|switch|flip|make|put|set|now|the|to|on|in|at|top|page|tab|number|question|zoom|skip|back|volume|channel|step|chapter|last|first|next)\b", ticker_five["n"], re.I) and not one_market(said):  # "MNQ five"
        symbol = one_market(ticker_five["n"])
        if symbol:
            return open_charts([symbol], str(int(controls.number(ticker_five["f"].replace("-", " ")))))
    if on_one and re.fullmatch(r"(?:save|keep) (?:this|the|my|that)(?: (?:chart|layout|drawings?|lines?|markup|setup))+(?: (?:layout|please|for later|as it is))*", said, re.I):
        return "refuse", "I don't press anything on TradingView, so nothing gets traded by accident. On the chart, Command-S saves the layout with your drawings."
    if on_one and re.fullmatch(r"(?:add|show(?: me)?)(?: the)? volume(?: bars?| indicator)?(?: back)?(?: (?:on|to) (?:the|this|my) chart)?", said, re.I):  # "turn the volume up" is your Mac's
        return "refuse", "I don't press anything on TradingView, so nothing gets traded by accident. On the chart, press / and type Volume."
    if on_one and OFF_THE_CHART.match(said):
        return "refuse", "I don't press anything on TradingView, so nothing gets traded by accident. Right-click the chart and pick Remove, for the indicators or the drawings."
    looks = on_one and re.fullmatch(r"(?:(?:turn|switch|put|set|change|make|use|show(?: me)?|give me|toggle|add|enable|disable|go to)(?: (?:it|this|the chart))?(?: (?:on|off|to|in|into|back to))? )?(?:the |a )?(?P<w>(?P<l>log(?:arithmic)?)(?: (?:scale|chart|mode|view))?|(?P<l2>lock|long|love|lab) scale|(?P<p>percent(?:age)?) (?:scale|chart|change|view)|(?P<i>invert(?:ed)?)(?: (?:scale|chart|it|the chart))?|(?P<e>(?:extended|electronic|overnight|after|regular) (?:trading )?(?:hours?|sessions?)|eth|rth))(?: (?:on|off|please|on this(?: chart)?))*", said, re.I)
    if looks and not re.fullmatch(r"log", said, re.I):
        key = "Option-L switches the log scale on and off" if looks["l"] or looks["l2"] else "Option-P switches to percent and back" if looks["p"] else "Option-I turns it upside down and back" if looks["i"] else "the switch for extended hours is in the bar under it"
        return "refuse", f"I don't press anything on TradingView, so nothing gets traded by accident. On the chart, {key}."
    if on_one and re.fullmatch(r"(?:add|put|save|throw|stick)(?: (?:this|it|that))?(?: (?:one|stock|ticker|symbol|chart|name))? (?:to|on|in|onto|into) (?:my |the )?(?:tradingview )?watch ?list", said, re.I):
        return "refuse", "I don't press anything on TradingView, so nothing gets traded by accident. On the chart, Option-W adds it to your watchlist."
    by_hand = on_one and NOT_BY_HAND.match(said)
    if by_hand:
        key = "double-click a candle to change the colors" if by_hand["k"] and re.search(r"\b(?:colou?r|green|red|blue|white|black)\b", said, re.I) else "Option-T draws a trend line" if by_hand["t"] else "Option-H draws a line at a price" if by_hand["h"] else "Option-F draws the levels" if by_hand["f"] else "Option-A sets an alert" if by_hand["a"] else "Option-R resets the chart" if by_hand["r"] else "the chart types are in the bar along the top" if by_hand["k"] else what_to_type(by_hand["w"])
        return "refuse", f"I don't press anything on TradingView, so nothing gets traded by accident. On the chart, {key}."
    over = on_one and re.fullmatch(r"(?:compare|overlay|lay)(?: (?:it|this|that|the chart))?(?: (?:with|to|against|over|on top of))? (?P<n>.+?)(?: (?:on top|over (?:it|this|that)|to (?:the|this) chart|on (?:the|this) chart))?|(?:add|put) (?P<n2>.+?) (?:on top(?: of (?:it|this|that))?|over (?:it|this|that)|to (?:the|this) chart|as a comparison)", said, re.I)
    if over and one_market(over["n"] or over["n2"]):
        return "refuse", f"I don't press anything on TradingView, so nothing gets traded by accident. The plus next to the ticker, at the top left, lays {over['n'] or over['n2']} over this chart."
    if on_one and re.fullmatch(r"(?:(?:make|set|switch|change|put|turn) )?(?:the |this |my )?(?:chart|tradingview)(?: (?:to|in|into|on))? (?:dark|light|night|black|white)(?: (?:mode|theme))?|(?:dark|light|night) (?:mode|theme) (?:on|for|in) (?:the |this |my )?(?:chart|tradingview)", said, re.I):
        return "refuse", "I don't press anything on TradingView, so nothing gets traded by accident. The theme is in the menu under your picture, at the top left."
    return None


def on_the_chart(text):
    """While you're looking at a chart: "what about Apple", "back to the five minute", "bump it to the fifteen", "how about silver"."""
    if not on_charts() or controls.CLAUDE_APP.search(controls.FRONT["app"]) or len(text.split()) > (14 if re.search(r"\b(?:ratio|spread)\b", text, re.I) else 10) or re.search(r"\b(?:one|a|1) (?:minute|min|sec|second) please$|^(?:just|wait|give me|hold on) (?:a|one|1) (?:min|sec)", text, re.I):
        return None
    if re.fullmatch(r"(?:(?:go|skip|move|switch|jump)(?: on)? to |show me |pull up )?(?:the )?(?:next|previous) (?:ticker|symbol|stock|name|one (?:on|in) (?:my|the) (?:watch ?)?list)(?: (?:on|in) (?:my|the) (?:watch ?)?list)?", text.strip(" ,.?!"), re.I):
        return "refuse", "I don't press anything on TradingView, so nothing gets traded by accident. In your watchlist, the up and down arrows go from one to the next."
    alone = re.fullmatch(r"the (?P<m>2|3|5|10|15|30|45|five|ten|fifteen|thirty|forty[\s\-]five)(?: (?:now|please|again|instead))*", text, re.I)
    if alone and LAST.get("symbol"):  # "the five"
        return open_charts([LAST["symbol"]], str(int(controls.number(alone["m"].replace("-", " ")))))
    match = CHART_OPENER.match(text)
    if not match:
        return None
    rest, minutes = match["r"].strip(), None
    if re.match(r"zoom (?:in|out)\b", rest, re.I) or re.fullmatch(r"it|this|that|them|me|you", rest, re.I) and re.search(r"about$", match["o"], re.I):
        return None  # "now zoom in" isn't Zoom's chart, and "what about it?" is a question
    short = re.fullmatch(rf"the (?P<m>{SHORT_FRAME})", rest, re.I) or re.search(r"\b(?:to|on)$", match["o"], re.I) and re.fullmatch(rf"(?P<m>{SHORT_FRAME})", rest, re.I)
    if short:
        return open_charts([LAST.get("symbol")] if LAST.get("symbol") else [], str(int(controls.number(short["m"].replace("-", " ")))))
    if re.match(r"(?:put|throw|turn) on\b", match["o"] + " " + rest, re.I) and simple_name(rest) in ("spotify", "netflix", "hulu", "youtube", "disney", "disney plus", "peacock", "paramount", "max", "hbo", "espn", "apple music", "pandora", "youtube music", "amazon music", "prime video"):
        return None  # "put on Spotify" is the app, not its stock
    if simple_name(rest) in ("spotify", "zoom", "discord", "slack") and re.search(r"\bto$", match["o"], re.I) and not re.search(r"\b(?:it|this|that|chart|ticker|symbol|stock|back)\b", match["o"], re.I) and app_named(rest):
        return None  # and so is "switch to Spotify"
    if simple_name(rest) in SITES and re.search(r"\b(?:to|open|up)$", match["o"], re.I) and re.match(r"(?:go|head|hop|jump|take me|open)\b", match["o"], re.I) and not re.search(r"\bback\b", match["o"], re.I) or all(word in EVERYDAY or word in ("it", "that", "this", "the", "one") for word in norm(rest).split()):
        return None  # "go to Amazon" is the site
    compared = re.search(r"\b(?:ratio|spread|over|divided by|minus)\b", rest, re.I) and ratio(rest, LAST.get("frame"))
    if compared:
        return compared
    symbols, frame, extra = read_chart(rest, guess=False)
    if extra or not symbols and not frame:
        # What it knows about companies only counts when you're plainly changing the chart: "what about Taco Bell", "switch it to Hoka".
        plainly = re.match(r"(?:what|how) about|what if|same\b|(?:make|change|switch|set|turn|put|flip|move|swap|update)\b.*\b(?:it|this|that|them|chart|ticker|symbol|stock|graph)\b", match["o"], re.I)
        maybe = re.fullmatch(r"(?:now|next|actually|try|do|(?:switch|change|flip|move|jump)(?: over)?(?: to)?)", match["o"].strip(), re.I) and not {simple_name(rest), norm(rest)} & {*SITES, *APPS}
        plug = (plainly or maybe or re.fullmatch(r"(?:show me|pull up|bring up|let me see|let's see|go to)", match["o"].strip(), re.I) and rest[:1].isupper()) and ticker_word(rest, SAID_PLAINLY)
        if plug:  # "switch it to coin", "now hood"
            return open_charts([plug], LAST.get("frame"))
        known = (plainly or maybe) and not re.match(r"(?:my|our|his|her|their) ", rest, re.I) and company_chart(rest, strict=norm(rest) not in companies.MADE_BY, usual=LAST.get("frame"))
        if not known and (plainly or re.match(r"now|next|try", match["o"], re.I)) and rest[:1].isupper() and simple_name(rest) in SITES and not app_named(rest):  # "what about United?", "now DocuSign"
            known = open_charts([one_market(rest)], LAST.get("frame")) if not a_page(rest) else company_chart(rest) if norm(rest) in companies.NO_STOCK else None  # there's no stock for Stripe
        if not known and plainly and rest[:1].isupper():  # "what about Calloway?"
            known = company_by_sound(rest, 0.93, LAST.get("frame"))
        if known:
            return known
    if extra or not (symbols or frame) or symbols and re.search(r"\bback\b", match["o"], re.I) or frame and re.search(r"\b(?:minutes|hours|days)$", rest, re.I):
        return None
    return open_charts(symbols or [name for name in [LAST.get("symbol")] if name], frame or LAST.get("frame"))


FUTURES_OF = re.compile(rf"^(?:{LOOKING}|(?:how|what|where)(?:'s|s| is| are)?)[\s,]+(?:the |a |an |some )?(?P<n>\S.{{0,30}}? futures?)(?: contracts?)?(?: (?:at|doing|looking|trading(?: at)?|up|down))?(?: (?:for me|please|real quick|today|now|right now|this morning|tonight|overnight))*$", re.I)


def market_group(text):
    """"Show me the chip stocks", "pull up some defense names": the fund that holds them."""
    match = re.fullmatch(rf"(?:{LOOKING})\s+(?:(?:the|some|all the|all of the|those|a few)\s+)*(?P<n>[a-z][\w' \-]{{1,28}}?) (?:stocks|names|companies|etfs?|sector)(?: (?:for me|please|today|right now|now))*", text, re.I)
    kind = match and norm(match["n"])
    symbol = kind and next((companies.BY_THEME[name] for name in (f"{kind} stocks", f"{kind} etf", kind) if name in companies.BY_THEME), None)
    return open_charts([symbol], None) if symbol else None


def put_it_on(text):
    """"Put Nvidia on the one minute" and "throw Tesla on the daily" ask for the same as "pull up"."""
    match = re.fullmatch(rf"(?i:put|throw|stick|get|set) (?P<n>(?!(?i:it|that|this|them|me|us|you|him|her|an?|my|our|your) )[\w&'.,\- ]{{2,60}}?) on (?P<f>(?i:(?:the |an? ){A_FRAME}))(?i: (?:charts?|candles?|time ?frame))?", text)
    if not match:
        return None
    frame = interval(FRAME.search(match["f"]))
    symbols, other, extra = read_chart(match["n"], guess=False)
    if extra or other or not symbols:
        symbols = each_company([part.strip() for part in AND_ALSO.split(match["n"]) if part.strip()]) if match["n"][:1].isupper() else []
    return open_charts(symbols, frame) if symbols and all(symbols) else None


def market_view(text):
    """Asking for a chart without saying "chart": "let me see the daily on Apple", "show me what SPY looks like", "how's the Nasdaq looking, pull it up"."""
    if len(text.split()) > 14 or re.match(r"(?:\w+ ){0,2}back (?:to|on)\b", text, re.I):  # "go back to the IonQ chart" is a tab
        return None
    match = re.fullmatch(rf"(?:(?:{OPENING}|give me|let me see|see|who are|what are)(?: me)?(?: up)?\s+)?(?:(?:the|today'?s|this morning'?s|all the)\s+)+(?:(?:big|biggest|top|stock|market)\s+)*(?P<w>movers|gainers|losers|winners)(?: (?:today|right now|in the (?:market|s&p|nasdaq)|this morning|on the day))*", text, re.I)
    if match:  # not the ones with a truck
        return "url", SITES["top losers" if match["w"].lower() == "losers" else "top gainers"]
    match = FUTURES_OF.match(text)
    if match:  # "pull up Nasdaq futures"
        symbols, frame, extra = read_chart(match["n"], guess=False)
        if symbols and not extra and all(symbol in KNOWN_SYMBOLS or symbol in vocab.FUTURES.values() for symbol in symbols):
            return open_charts(symbols, frame)
    match = ON_A_FRAME.match(text)
    if match:
        name, frame = match["n"] or match["n2"], match["f"] or match["f2"]
        symbols, other, extra = read_chart(name, guess=False)
        if (extra or not symbols or any(symbol not in KNOWN_SYMBOLS for symbol in symbols)) and re.search(rf"\b(?:on|at) (?:the |a )?{re.escape(frame)}$|\b(?:the|a) {re.escape(frame)} (?:chart )?(?:of|for|on)\b", text, re.I):
            close = heard_as(re.sub(rf"^(?:{LOOKING})\s+", "", name, flags=re.I))
            symbols, other, extra = (*close, []) if close else (symbols, other, extra)
        plain = re.sub(rf"^(?:{LOOKING})\b", "", name, flags=re.I)
        if symbols and not extra and not other and not (re.search(r"\d.*(?:s|ths)$", frame, re.I) and not re.search(rf"\b(?:on|at) (?:the |a )?{re.escape(frame)}", text, re.I)) and not re.fullmatch(r"\W*(?:up|it|that|this)\W*", plain, re.I):
            return open_charts(symbols, interval(FRAME.search(frame)))
    match = ON_THE_FIVE.match(text)
    if match:
        symbols, frame, extra = read_chart(re.sub(rf"^(?:{LOOKING})\s+", "", match["n"], flags=re.I), guess=False)
        if symbols and not extra and not frame:
            return open_charts(symbols, str(int(controls.number(match["f"].replace("-", " ")))))
    match = SHOWS.match(text)
    if match:
        found = heard_as(next(name for name in match.groupdict().values() if name))
        if found:
            return open_charts(*found)
    match = THE_STOCK.match(text) or ON_THAT_FRAME.match(text)
    if match:
        frame = match.groupdict().get("f")
        symbols, _, extra = read_chart(match["n"], guess=False)
        if symbols and not extra and all(symbol in KNOWN_SYMBOLS for symbol in symbols):
            return open_charts(symbols, frame and interval(FRAME.search(frame)))
        known = company_chart(match["n"], usual=frame and interval(FRAME.search(frame)))
        if known:
            return known
    match = SOUNDS_LIKE_CHART.match(text)
    if match:
        found = heard_as(match["n"])
        if found:
            return open_charts(*found)
    match = WHAT_IT_LOOKS_LIKE.match(text)
    if match:
        symbols, frame, extra = read_chart(match["n"], guess=False)
        when = match["w"] and FRAME.search(match["w"])
        if symbols and not extra:
            return open_charts(symbols, frame or when and interval(when) or None)
        known = when and company_chart(match["n"], usual=interval(when))
        if known:
            return known
    match = PULL_IT_UP.match(text)
    if match:
        named = re.sub(r"^(?:(?:how|what|where)(?:'s|'re| is| are| does| did| do)?|i (?:want|need|wanna)(?: to)?(?: see| look at)?|let's (?:see|look at)|check(?: out)?|there's|so|and|see)\b\s*", "", match["n"], flags=re.I)
        named = re.sub(r"\s+(?:look(?:s|ing)?(?: like)?|doing|at|trading(?: at)?|today|right now|now|going|did|been|has been|moving)\b", "", re.sub(r"\s+(?:look(?:s|ing)?(?: like)?|doing|at|trading(?: at)?|today|right now|now|going|did|been|has been|moving)$", "", named, flags=re.I), flags=re.I)
        symbols, frame, extra = read_chart(named, guess=False)
        if symbols and not extra:
            return open_charts(symbols, frame)
    return None


LIKE_A_CHART = [sounds.sounds(words) for words in ("pull up a graph", "pull up a chart", "pull up the graph", "pull up the chart")]


def mangled_chart(text):
    """"Pullupograph of MNQ": run together or misheard, but it sounds like "pull up a graph" and MNQ is a real chart."""
    words = text.strip(" ,.?!").split()
    for i in range(1, min(6, len(words))):
        start, rest = " ".join(words[:i]), re.sub(r"^(?:(?:of|for|on|the)\s+)+", "", " ".join(words[i:]), flags=re.I)
        if not rest or len(rest.split()) > 4 or re.search(r"\b(?:charts?|graphs?)\b", start, re.I) and PULL.match(text):
            continue
        said = sounds.sounds(start)
        if any(1 - sounds.distance(said, goal, 99) / max(len(said), len(goal)) >= 0.84 for goal in LIKE_A_CHART):
            symbols, _, extra = read_chart(rest, guess=False)
            if symbols and not extra:
                return f"pull up a chart of {rest}"
    return None


def chart_url(symbol, frame):
    if symbol and re.search(r"(?:FRED|ECONOMICS):", symbol) and not re.fullmatch(r"\d*[DWM]", frame or ""):
        frame = "D"  # economic data comes out weekly or monthly, so there's nothing to see on a five minute chart
    query = {k: v for k, v in (("symbol", symbol), ("interval", frame)) if v}
    return CHART_PAGE + (f"?{urlencode(query)}" if query else "")


def open_charts(symbols, frame):
    if len(symbols) > 1:
        return "urls", [chart_url(s, frame) for s in symbols[:4]]
    return "url", chart_url(symbols[0] if symbols else None, frame)


THE_CHART = (
    r"(?:the |that |this |my )?(?:(?:tradingview|current|stock|trading) )?"
    r"(?:charts?|graphs?|stocks?|tickers?|symbols?|tradingview|company|time ?frame|interval)"
)
ALMOST_STOCK = re.compile(r"^(?P<go>(?:switch|change|turn|set|flip|move|swap|make)(?: over)?) (?:the|this|that|to|it|a) ?(?:stop|dock|stat|star|start|stalk|stuff|sock|stark|stack|stork|talk|clock|block|chalk|doc|chart|chock) (?:to|into|for|with|two|too) (?P<n>.+)$", re.I)  # "switch this dock to Carvana"
CHANGE = r"(?:make|change|switch|set|turn|put|flip|move|update|swap|replace|convert)(?:ed|d|ing)?"
LEADING_TO = r"(?:[\s,]+(?:to|into|on|in|be|but|for|with|over|out|back|show|show me|a|an|the|say|from))*[\s,]+"
FOLLOW_UP = re.compile(
    rf"^(?:{CHANGE}(?: over| out)?\s+(?:(?P<chart>{THE_CHART})(?: on tradingview)?|it|that|them|this)\b"
    r"|(?P<go>go|zoom out|zoom in|zoom) (?:over |back )?(?:to|into)\b|(?:switch|change|flip|swap)(?:ed)? (?:over |back )?(?:to|into)\b"
    rf"|(?:now )?do\b|same (?:chart|thing)\b|try\b){LEADING_TO}(?P<rest>.+)$", re.I)
EVERYDAY = set(  # ordinary words that sound like company names
    "stop wait save yes yeah no nope thanks great cool perfect good nice zoom done continue explain why send help undo hello test okay sure "
    "right next back again start finish pause resume louder quiet faster slower bigger smaller lunch dinner tomorrow today tonight buy sell hold "
    "working listen looking talking running better worse check water break home school class range driver homework meeting weather monday tuesday "
    "wednesday thursday friday saturday sunday morning evening afternoon message answer question reply project website picture window screen volume "
    "record delete remove cancel close open fix four 4 video goal goals doubt spice what everything nothing something here there".split())
COMMAND_WORDS = re.compile(  # "now fix the bug" is for Claude, not a search
    r"^(?:add|make|fix|save|send|stop|wait|work|let|let's|help|tell|explain|write|build|post|push|read|check|give|test|run|continue|keep|move|change|"
    r"delete|remove|undo|redo|reorganize|organize|clean|sort|rename|copy|paste|type|say|think|use|update|create|draft|email|text|call|remind|schedule|tweet|mute|unmute|pause|resume|skip|increase|decrease|lower|raise|dim|cancel|"
    r"commit|upload|download|install|restart|turn|set|put|take|start|finish|close|buy|sell|order|book|reply|answer|teach|improve|"
    r"i|i'm|i'd|i'll|we|we're|you|it|it's|that|that's|this|there|he|she|they|if|but|because|when|after|before|with|"
    r"yes|no|okay|great|good|nice|perfect|thanks|thank)\b", re.I)
FROM_TO = re.compile(  # "switch from MCL to Nvidia", "change Apple to Nvidia"
    rf"^{CHANGE}(?: over)?\s+(?:(?:{THE_CHART}|it)\s+)?(?:from\s+)?(?P<old>.+?)\s+(?:to|into|with|for|over to)\s+(?P<new>.+)$", re.I)


def next_chart(text, now=False):
    """Changes the last chart: "make the chart MCL", "switch it to the five minute", or just "Nvidia"."""
    age = time.time() - LAST.get("time", 0)
    almost = ALMOST_STOCK.match(text)
    if almost and not read_chart(almost["n"], guess=False)[2] and read_chart(almost["n"], guess=False)[0]:
        text = f"{almost['go']} the stock to {almost['n']}"
    text = tidy(re.sub(r"\s+(?:instead|now|this time|on (?:the )?(?:tradingview|chart))$", "", text, flags=re.I))
    swap = FROM_TO.match(text)
    if re.fullmatch(r"zoom (?:in|out)(?: (?:a (?:little|bit|lot)|some|more|again|on (?:it|this|that)))*", text, re.I):
        return None  # not Zoom's chart
    if swap:
        (old, _, junk), (new, frame, extra) = read_chart(swap["old"], guess=False), read_chart(swap["new"], guess=False)
        if old and new and not junk and not extra:
            return open_charts(new, frame or (LAST.get("frame") if age < 15 * 60 else None))
        known = old and not junk and company_chart(swap["new"], strict=True, usual=LAST.get("frame"))
        if known:
            return known
    match = FOLLOW_UP.match(text)
    if match:
        thing = simple_name(match["rest"])
        if match["go"] and (thing in SITES or thing in APPS):  # "go to Amazon" means the site
            return None
        if thing in ("spotify", "zoom", "discord", "slack") and re.match(r"(?:(?:now|okay|ok|and|then)[\s,]+)*(?:switch|flip|jump|change|hop|go)(?: back| over)? to\b", text, re.I) and app_named(thing):  # and "switch to Spotify" the app
            return None
        if age > 15 * 60 and not match["chart"]:  # "make it gold" could be about anything
            return None
        symbols, frame, extra = read_chart(match["rest"], guess=False)
        whole = match["chart"] and re.search(r"\b(?:to|into|say|show|show me) (?P<n>.+)$", text[match.end("chart"):], re.I) or match["chart"] and match
        if whole and (extra or not symbols and not frame or re.match(r"on ", whole.groupdict().get("n") or "", re.I)):  # "switch the chart to Duolingo", "... to ON Semiconductor"
            known = company_chart(whole.groupdict().get("n") or match["rest"], strict=True, usual=LAST.get("frame") if age < 15 * 60 else None)
            if known:
                return known
        if match["chart"] and (extra or not symbols and not frame):
            symbols, frame, extra = read_chart(match["rest"], guess=True)
    elif len(text.split()) <= 6 and (age < 60 or on_charts()):  # just a name: "MCL", or "now IonQ"
        guess = now or (age < 60 and LAST.get("symbol") is None)
        name = re.sub(r"^(?:of|for|the|a)\s+", "", text, flags=re.I)
        if all(w in EVERYDAY or w in ("it", "that", "this", "the") for w in norm(name).split()) or re.match(r"(?:in|for|after|within|every|about|only|like|maybe|another) (?:about |like )?(?:\d|a |an |one |two |three |five |ten |fifteen |thirty |half )", name, re.I):
            return None  # "in 15 minutes" is a time, not a time frame
        symbols, frame, extra = read_chart(name, guess=False)
        if guess and not symbols and not frame:  # not a name it knows, so only accept a near-perfect match
            close = sounds_like(norm(name))
            if close and SequenceMatcher(None, close.replace(" ", ""), norm(name).replace(" ", "")).ratio() >= 0.75:
                symbols, extra = [SYMBOLS[close]], []
            elif spelled_out(norm(name).split()) or norm(name) in MISHEARD:
                symbols, extra = [spelled_out(norm(name).split()) or MISHEARD[norm(name)]], []
    else:
        return None
    if extra or not (symbols or frame):
        return None
    if age < 15 * 60:
        symbols, frame = symbols or [s for s in [LAST.get("symbol")] if s], frame or LAST.get("frame")
    return open_charts(symbols, frame) if symbols or frame and on_charts() else None


def joined(text):
    """"a chart of work day" -> "a chart of workday"."""
    words = text.split()
    for i in range(len(words) - 1):
        first, second = words[i], words[i + 1].rstrip(" ,.?!")
        both = (first + second).lower()
        if len(both) >= 6 and first.isalpha() and second.isalpha() and both in companies.BY_STOCK and companies.BY_STOCK[both] in companies.WELL_KNOWN and norm(f"{first} {second}") not in SYMBOLS and norm(f"{first} {second}") not in companies.BY_STOCK:
            return " ".join([*words[:i], first + second, *words[i + 2:]])
    return text


HOW_IT_LOOKS = re.compile(r"\b(?:dark|light|black|white|red|green|blue|grey|gray|big(?:ger)?|small(?:er)?|wider?|tall(?:er)?|short(?:er)?|clean(?:er)?|simpler?|better|nicer|prettier|clearer|readable|interactive)\W*$", re.I)  # "make the chart bigger" is about a chart that's there already


def chart(rest, asked):
    """rest is what came after the "pull up". asked is False if there was no "pull up" at all."""
    rest = joined(rest) if asked or CHART.search(rest) else rest
    named = TRADINGVIEW.search(rest)
    if not named and not CHART.search(rest):
        almost = asked and ALMOST_CHART.match(rest)
        if almost:
            symbols, frame, extra = read_chart(rest[almost.end():])
            if symbols and not extra:
                return open_charts(symbols, frame)
        return None
    instead = INSTEAD.sub("", rest)
    if instead != rest and instead.strip():
        symbols, frame, extra = read_chart(instead)
        if symbols and not extra:
            return open_charts(symbols, frame or (FRAME.search(rest) and interval(FRAME.search(rest))))
    compared = ratio(rest)
    if compared:
        return compared
    symbols, frame, extra = read_chart(rest, guess=False)
    if symbols and not extra:
        return open_charts(symbols, frame)
    known = company_chart(rest)
    if known:
        return known
    by_itself = re.search(r"\b(?:charts?|graphs?|candles?) (?:of|for|on) ([a-z]{3,5})$", rest, re.I)
    if by_itself and ticker_word(by_itself[1]):  # "a chart of hood"
        return open_charts([ticker_word(by_itself[1])], frame)
    close = company_by_sound(rest, 0.95)
    if close:
        return close
    symbols, frame, extra = read_chart(rest)
    if symbols and not extra:
        return open_charts(symbols, frame)
    # Garbled at the start, clear at the end: "Hit me, a chart of Goldman Sachs".
    tail = re.search(r"\b(?:charts?|graphs?|tradingview)[\s,.]+(?:of|for|on|to)[\s,.]+(.+)$", rest, re.I)
    if tail:
        end_symbols, end_frame, end_extra = read_chart(tail[1])
        if end_symbols and not end_extra:
            return open_charts(end_symbols, end_frame or frame)
    close = company_by_sound(rest)
    if close:
        return close
    if asked and symbols and all(len(w) <= 3 for w in extra) and len(extra) <= 2:
        return open_charts(symbols, frame)  # "the hourly yon gold futures chart"
    if not symbols and len(extra) <= 1 and (asked or named) and not HOW_IT_LOOKS.search(rest) and not PERSONAL.search(rest) and not re.search(r"\b(?:in|to|into|on|for) (?:the|this|that|our|a) (?!tradingview|chart|screen)\w+$", rest, re.I):
        # Just "pull up a chart", or a name it didn't catch: open TradingView, then say the name.
        if extra:
            called = next((word for word in re.findall(r"[\w'&.\-]+", rest) if norm(word) == extra[0]), extra[0])
            NOTES[CHART_PAGE] = f"I don't know a stock called {called.strip('.')}. Say the name again, or its ticker."
        return open_charts([], frame)
    if named and symbols:
        return open_charts(symbols, frame)
    return None


# ---------------------------------------------------------------- sites, apps and searches


MUSIC_SITES = {"spotify", "apple music", "itunes", "soundcloud", "pandora", "deezer", "tidal", "amazon music", "youtube music", "last fm", "last.fm", "iheart", "iheartradio"}


def just_the_music(query):
    """"some jazz" -> "jazz", "a song by Drake" -> "Drake": what a music app wants in its search box."""
    by = re.match(r"^(?:some |a |an |any |the )?(?:something|anything|songs?|music|tunes?|tracks?|stuff)(?: (?:by|from) )(?P<n>.+)$", query, re.I)
    if by:
        return by["n"]
    named = re.match(r"^(?:some |the )?(?:(?:new|newest|latest|best|top|good) )*(?P<n>(?!(?:new|newest|latest|best|top|good|country|christmas|holiday|dance|party|workout|study|sad|happy|slow|love|classical|gospel|house|live|movie|game)\b)\S.*?) (?:music|songs?|tunes?|tracks?)$", query, re.I)
    if named and re.search(r"(?-i:[A-Z])", named["n"]):
        return named["n"]
    return re.sub(r"^(?:some|a little|a bit of|any|the (?=(?:new|latest|best)\b))\s*(?=\S)", "", query, flags=re.I)


def search_site(site, query):
    query = re.sub(r"\s*,\s*", " ", query).strip()
    query = re.sub(r"^(?:me|us) (?!and\b|too\b|against\b|vs\b|or\b)(?=\S)", "", query)  # "play me some jazz on Spotify"
    if site in MUSIC_SITES:
        query = just_the_music(query)
    if site.endswith("gmail"):
        query = re.sub(r"^(?:the|my|an?|any|all)\s+(?=\S)", "", query, flags=re.I)
    base = SITE_SEARCH[site]
    return base + (quote(query) if base.endswith(("/", "/q=")) else quote_plus(query))


SITE_NAMES = "|".join(re.escape(n) for n in sorted(SITE_SEARCH, key=len, reverse=True))


def site_search(text, loose):
    tries = [
        rf"^(?:search|look)(?: on| in| through)? (?:the )?(?P<s>{SITE_NAMES})(?:'s|\.com)?(?: up)?(?: for)? (?P<q>.+)$",
        rf"^(?:go )?(?:on |to |onto )?(?P<s>{SITE_NAMES})[\s,.]+(?:and )?(?:then )?(?:search(?: up)?(?: for)?|look(?: up| for)|find(?: me)?|type(?: in)?|pull up)[\s,]+(?P<q>.+)$",
        rf"^(?:search(?: for)?|look up|find(?: me)?) (?P<q>.+) on (?P<s>{SITE_NAMES})$",
    ]
    if loose:
        tries += [
            rf"^(?P<q>.+) on (?P<s>{SITE_NAMES})$",
            rf"^(?P<s>(?!x\b|google\b(?! (?:maps|news|images|scholar)))(?:{SITE_NAMES}))[\s,]+(?:(?:and|then|for)\s+)*(?P<q>.+)$",
        ]
    for pattern in tries:
        match = re.match(pattern, text, re.I)
        if match and not (loose and re.search(r"\b(?:stock|shares?|price|earnings)\b", match["q"], re.I)):
            return search_site(match["s"].lower(), match["q"].strip())
    return None


ANY_SITE = "|".join(re.escape(n) for n in sorted({*SITES, *SITE_SEARCH} - {"tradingview"}, key=len, reverse=True))
NEXT_STEP = (
    r"(?:search(?: up)?(?: for)?|look(?:ing)?(?: up| for| at)|find(?! out)(?: me)?|type(?: in)?|pull(?:ed)?[\s\-]*up|bring up|put on|"
    r"go(?: over)?[\s\-]*(?:on ?to|into|to|on)|open(?: up)?|watch|play|show(?: me)?|get(?: me)?|see|view|visit|click(?: on)?|"
    r"check out|take me to|i want(?: to (?:see|watch))?)"
)


SEARCH_FIRST = MUSIC_SITES | {  # places full of things to find, where what you want to click isn't on the first page
    "youtube", "you tube", "google", "google images", "google maps", "maps", "amazon", "walmart", "target", "ebay", "etsy", "best buy", "costco", "home depot", "lowe's", "lowes", "netflix", "hulu", "disney plus", "disney", "prime video", "peacock", "paramount", "paramount plus", "max", "hbo",
    "twitch", "tiktok", "tik tok", "reddit", "pinterest", "wikipedia", "instagram", "facebook", "twitter", "x", "app store", "the app store"}


def site_then(text):
    """Two steps in one breath: "go to YouTube and go to MrBeast", "in the YouTube tab, search for MrBeast"."""
    text = re.sub(  # "while on Amazon", also heard as "wall and Amazon"
        r"^(?:while|whilst|when|once|since|as long as|wall|well|whale|why|will|wild|still)\s+(?:(?:we're|you're|i'm|we are|you are|i am|still|already)\s+)*(?:on|in|and|an|at|own|under)\s+(?=(?:the )?\S)",
        "on ", text, flags=re.I)
    start = ASK.match(text) or PULL.match(text) or re.match(r"^(?:(?:back |over )?(?:on|in|into|to|from|using|with)) ", text, re.I)
    rest = tidy(text[start.end():]) if start else text
    match = re.match(rf"^(?:up )?(?:the |my |that )?(?P<s>{ANY_SITE})(?:'s|\.com)?(?: (?:app|website|site|tab|page|window|search bar|search))?(?: (?:in|on) (?:safari|(?:the|my) browser))?[\s,.]+(?:(?:and|then)[\s,]+)*{NEXT_STEP}\b[\s,]+(?P<q>.+)$", rest, re.I)
    if not match:  # a garbled word or two first: "wall amazon search for TVs"
        match = re.match(
            rf"^(?!(?:claude?|what|why|how|who|did|does|do|is|are|can|should|the|a|my|yes|no|don't|i|we|you|he|she|they|it|that|this|make|add|build|write|fix)\b)(?:[\w']+ ){{1,3}}"
            rf"(?P<s>{SITE_NAMES})[\s,.]+(?:and )?(?:then )?(?:search(?: up)?(?: for)?|look up)\b[\s,]+(?P<q>.+)$", text, re.I)
        if match and match["s"].lower() in ("x", "google", "maps", "target"):  # too easy to say by accident
            match = None
    if not match:  # a site Shannon doesn't know: "go to Sweetwater and search for guitars"
        match = start and re.match(
            r"^(?:the )?(?P<s>(?!out\b)[\w'&.]+(?: [\w'&.]+){0,3}?)(?: (?:app|website|site|page|store))?[\s,.]+(?:(?:and|then)[\s,]+)*"
            r"(?:search(?: up)?(?: for)?|look(?:ing)?(?: up| for)|shop for|browse(?: for)?|type(?: in)?(?! of\b))\b[\s,]+(?P<q>.+)$", rest, re.I)
        if not match or THEN_THINK.search(match["q"]) or PERSONAL.search(rest) or simple_name(match["s"]) in {**APPS, **FOLDERS, **{n: 1 for n in SITES}}:
            return None
        if re.search(r"\b(?:tradingview|safari|browser|claude?|shannon|chat|tab|readme|memo|docs?|files?|sheet|folder|notes?|emails?|inbox|dashboard|desktop|report|it|that|this|and|a|an|to|for|how|someone|about|with|of|tips|advice|ideas)\b", match["s"], re.I):
            return None
        return google(f"{match['s']} {tidy(match['q'])}")
    if THEN_THINK.search(match["q"]) or PERSONAL.search(match["q"]) or re.search(r"\b(?:click|tap|press|hit)(?: on)? (?:the )?(?:compose|send|post|submit|reply|\w+ button)\b", text, re.I):
        return None
    if CAN_CLICK and re.search(rf"\bclick(?: on)?[\s,]+{re.escape(match['q'])}$", rest, re.I) and simple_name(match["s"]) not in SEARCH_FIRST:
        return None  # "go to GitHub and click issues" is a button there. On YouTube, MrBeast has to be found first
    site, query = match["s"].lower(), channel(tidy(match["q"]))
    if site == "google":
        return media(query) or google(query)
    return search_site(site, query) if site in SITE_SEARCH else google(f"{site} {query}")


CAN_CLOSE = globals().get("CAN_CLOSE", False)  # voice.py turns this on
CLOSE = re.compile(
    r"^(?:close(?:d)?(?: out)?(?: of)?|get rid of|shut|exit(?: out)?(?: of)?|x out(?: of)?)\s+(?P<all>all(?: of)?\s+)?(?:the |my |this |that |these |those )?"
    r"(?P<n>both|all|every|\d+|one|two|three|four|five|six|to|too)?\s*(?:of the |of my |the )?(?:(?P<s>.+?)\s+)?(?P<tab>tabs?|windows?|pages?)$", re.I)


OPENED = globals().get("OPENED", [])  # (time, address) of pages Shannon opened; survives a reload
CLOSING = r"(?:close(?:d)?|shut|exit|get rid of|x out)(?: out)?(?: of)?"
JUST_OPENED = re.compile(
    r"[\s,]+(?:(?:that|which) )?(?:(?:you(?:'ve)?|we(?:'ve)?|i(?:'ve)?|shannon)(?: have)? (?:just |already )?(?:opened|pulled|brought|put|made|did|open|pull)(?: up| there)?|"
    r"i(?:'m| am) (?:on|in|looking at)(?: right now)?|from (?:just now|before|earlier)|(?:that's |that is )?(?:open|up)(?: right now)?|just now)$", re.I)
THIS_ONE = re.compile(
    rf"^{CLOSING}\s+(?:(?P<just>it|that|this|that one|this one|the one|that thing|that out|it out)|"
    r"(?:the |that |this |my )(?:last |new |newest |latest |current |same |most recent |safari )*(?:tab|page|window)(?: out)?)$", re.I)


TAB_ABOUT = re.compile(
    rf"^{CLOSING}\s+(?:the |that |this |my |those |these )?(?P<n>both |all |every |\d+ |one |two |three |four |five )?(?:of )?(?:the |my )?(?P<tab>tabs?|windows?|pages?)\s+"
    r"(?:(?:that(?:'s| is)?|which(?: is)?|with|where) )?(?:on|with|about|for|of|showing|says|has|called|named|from|to) (?:the |a )?(?P<s>.+)$", re.I)
DESCRIBED = r"(?:'s)?(?: (?:youtube|profile|channel|search|google|main|home|pictures?|photos?|pics?|page|videos?|results?|website|site|on it|open|up))+$|'s$"


SHUT = r"(?:close(?:d)?|shut|exit|get rid of|x out|kill|clear|lose|drop)(?: out)?(?: of)?"
A_TAB = r"(?:tabs?|pages?|windows?|ones?)"
OF_THIS = r"(?: (?:of|from) (?:this|it|me|here|this (?:one|tab|page)|the (?:current|one i'm on)(?: (?:one|tab|page))?))?"
WHICH_TO_CLOSE = {name: re.compile(ask, re.I) for name, ask in {
    "ends": rf"{SHUT} (?:the |my )?(?P<end>first|last|left ?most|right ?most) (?P<many>\d+|two|three|four|five|six|seven|eight|nine|ten|couple(?: of)?|few) (?:open )?{A_TAB}",
    "number": rf"{SHUT} (?:(?:the |my |that )?(?P<nth>first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|1st|2nd|3rd|\dth) {A_TAB}|(?:the )?tabs? (?:number )?(?P<num>\d+|one|two|three|four|five|six|seven|eight|nine|ten)(?: and (?:tab )?(?P<num2>\d+|two|three|four|five|six|seven|eight|nine|ten))?)",
    "edge": rf"{SHUT} (?:the |my )?(?P<end>right ?most|left ?most|furthest right|furthest left|(?:very )?last|very first) {A_TAB}",
    "some": rf"{SHUT} (?:the |my )?(?P<one>first|second|third|fourth|fifth|sixth)(?: {A_TAB})?,? and (?:the |my )?(?P<two>second|third|fourth|fifth|sixth|seventh)(?: {A_TAB})?",
    "far": rf"{SHUT} (?:the |my )?{A_TAB} (?:(?:that's|that is|which is|all the way|way) )*(?:on|to|at) (?:the )?(?P<end>(?:far |very )?(?:right|left)|(?:very )?(?:end|beginning|start))(?: (?:hand )?(?:side|end))?",
    "side": rf"{SHUT} (?:(?:all|every(?:thing)?|any(?:thing)?)(?: of)? ?)?(?:the |my |other )*(?P<t>{A_TAB})? ?(?:(?:that's|that are|that is|which are) )?(?:to|on) (?:the |my )?(?P<side>right|left)(?: (?:hand )?side)?{OF_THIS}",
    "beside": rf"{SHUT} (?:the )?(?:(?P<w>next|previous|prior|following) {A_TAB}(?: over)?|{A_TAB} (?P<w2>next to|beside|after|before|right after|right before) (?:this|it)(?: (?:one|tab|page))?)",
    "but": rf"{SHUT} (?:all|every(?:thing| ?(?:one|tab|page))?)(?: (?:of |the |my |other |open |safari )*(?:{A_TAB}|others?))?(?: (?:that are|that aren't|which are))? (?:but|except(?: for)?|besides|other than|apart from|aside from|that (?:isn't|aren't|is not|are not)) (?:for )?(?:the |my )?(?P<keep>.+?)",
    "both": rf"{SHUT} (?:both )?(?:the |my )?(?P<a>.+?)(?: {A_TAB})? and (?:the |my )?(?P<b>.+?)(?P<t> {A_TAB})?",
    "chart": rf"{SHUT} (?:the |my |this |that )(?:(?:trading ?view|stock) )?chart(?: {A_TAB})?",
    "charts": rf"{SHUT} (?:all |both )?(?:of )?(?:the |my |these |those )?(?:(?:trading ?view|stock) )?charts",
    "mail": rf"{SHUT} (?:the |my )?(?:e-?mails?|inbox)(?: {A_TAB})?",
    "results": rf"{SHUT} (?:the |my |this |that |these )?(?:google |youtube )?search(?: (?:results?|page))*(?: {A_TAB})?",
    "a chart": rf"{SHUT} (?:the |my |this |that )?(?P<s>.+?)(?:'s)? chart(?: {A_TAB})?",
    "article": rf"{SHUT} (?:the|this|that) (?:news |blog )?(?:article|story|post|site|website|web ?page|web ?site)",
    "video": rf"{SHUT} (?:the |my |this |that )?(?:youtube )?video(?: {A_TAB})?",
    "kind": rf"{SHUT} (?:all |every one )?(?:of )?(?:the |my |those |these )?(?:open |other )?(?P<kind>shopping|store|news|social(?: media)?|videos?|streaming|stock(?: market)?|trading|finance|market|music) (?:tabs|pages|sites|websites)",
}.items()}
A_KIND = {"store": "shopping", "social media": "social", "videos": "video", "streaming": "video", "stock": "market", "stock market": "market", "trading": "market", "finance": "market"}


def tab_names(name):
    """What to look for in a tab's title or address, for a name you said: "YouTube" -> ["youtube.com"]."""
    if norm(re.sub(rf" {A_TAB}$", "", name, flags=re.I)) in ("", "this", "it", "current", "the current", "one i'm on", "the one i'm on"):
        return None
    found = switch_tab(f"go to the {re.sub(rf' {A_TAB}$', '', name.strip(), flags=re.I)} tab")
    return found[1][1] if found and found[0] == "tab" and found[1][0] == "find" and found[1][1] else None


def tabs_to_close(text):
    """Which tabs you mean by their place, by what's in them, or by what to keep: "close the first two tabs", "close all the tabs but YouTube"."""
    said = tidy(own_words(text))
    found = {name: match for name, match in ((name, ask.fullmatch(said)) for name, ask in WHICH_TO_CLOSE.items()) if match}
    count = {**NUMBERS, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "couple": 2, "couple of": 2, "few": 3}

    def number(word):
        word = word.lower()
        return ORDINALS.get(word) or count.get(word) or int(re.sub(r"\D", "", word) or 0)

    if "ends" in found:
        return "close tabs", ("first" if re.match(r"first|left", found["ends"]["end"], re.I) else "last", number(found["ends"]["many"]))
    if "edge" in found:
        end = found["edge"]["end"].lower()
        if end == "last" and OPENED and time.time() - OPENED[-1][0] < 5 * 60:
            return None  # the one that was just opened
        return "close tabs", ("first" if "left" in end or "first" in end else "last", 1)
    if "some" in found:
        return "close tabs", ("numbers", (number(found["some"]["one"]), number(found["some"]["two"])))
    if "number" in found:
        match = found["number"]
        return "close tabs", ("numbers", tuple(number(match[part]) for part in ("nth", "num", "num2") if match[part]))
    if "far" in found and not re.fullmatch(r"right|left", found["far"]["end"], re.I):
        return "close tabs", ("first" if re.search(r"left|beginning|start", found["far"]["end"], re.I) else "last", 1)
    if "side" in found:
        match = found["side"]
        return "close tabs", (match["side"].lower(), 1 if re.fullmatch(r"tab|page|window|one", match["t"] or "", re.I) else 0)
    if "beside" in found:
        return "close tabs", ("right" if re.search(r"next|following|beside|after", found["beside"]["w"] or found["beside"]["w2"], re.I) else "left", 1)
    if "but" in found:
        names = re.split(r",? and (?:the |my )?|, ", found["but"]["keep"])
        if len(names) > 1 and any(STARTS_LIKE_ONE.match(each) for each in names[1:]):
            return None  # "...and turn off the music"
        keep = [tab_names(each) for each in names]
        return ("close tabs", ("but", tuple(look for looks in keep for look in looks))) if all(keep) else None
    if "both" in found:
        one, other = found["both"]["a"], found["both"]["b"]
        if all(app_named(each) or simple_name(each) in SITES for each in (one, other)) and any(app_named(each) for each in (one, other)):  # "close Spotify and YouTube"
            each = [one_of_them for one_of_them in (globals()["one"](f"close {name}") for name in (one, other)) if one_of_them]
            return ("steps", each) if len(each) == 2 else None
        if found["both"]["t"] and "," in one:  # "close the Nvidia, AMD and Micron tabs"
            looks = [tab_names(re.sub(r"^(?:the|my) ", "", each.strip(), flags=re.I)) for each in [*one.split(","), other] if each.strip()]
            return ("close tabs", ("each", tuple(tuple(each) for each in looks))) if all(looks) and len(looks) <= 8 else None
        sites = all(simple_name(each) in SITES for each in (one, other))
        looks = [tab_names(each) for each in (one, other)] if sites or found["both"]["t"] and max(len(one.split()), len(other.split())) <= 5 and not re.search(rf"\b(?:{NEXT_STEP}|then|open|go|pull)\b", other, re.I) else [None]
        return ("close tabs", ("each", tuple(tuple(each) for each in looks))) if all(looks) and not (app_named(one) or app_named(other)) else None
    if "chart" in found:
        return "close tabs", ("each", (("tradingview.com",),))
    if "charts" in found:
        return "close", ("tradingview.com", 0, "tradingview")
    if "mail" in found:
        return "close tabs", ("each", (("mail.google.com", "outlook.live.com", "outlook.office"),))
    if "results" in found:
        return "close tabs", ("each", (("google.com/search", "youtube.com/results"),))
    if "kind" in found:
        kind = found["kind"]["kind"].lower()
        return "close tabs", ("kind", A_KIND.get(kind, kind))
    if "a chart" in found:
        looks = one_market(found["a chart"]["s"]) and tab_names(f"{found['a chart']['s']} chart")
        return ("close tabs", ("each", (tuple(looks),))) if looks else None
    if "article" in found and controls.FRONT["page"].startswith("http"):
        return "close", ("", 1, "current")
    if "video" in found and not re.search(r"\bwindow", said, re.I):
        return "close tabs", ("each", (("youtube.com/watch", "youtube.com/shorts", "netflix.com/watch", "vimeo.com", "twitch.tv"),))
    return None


def its_address(name):
    """What a tab's address has when it's on that site: "google.com/maps" for Google Maps, "mail.google.com" for Gmail."""
    host, _, path = re.sub(r"^https?://(?:www\.)?", "", SITES[name]).partition("/")
    part = path.split("?")[0].split("/")[0]
    return f"{host}/{part}" if host == "google.com" and part else host


def close_tabs(text):
    """"Close the two YouTube tabs" -> (what to look for, how many at most or 0 for all, name)."""
    text = re.sub(r"\s+(?:in|on) (?:safari|(?:the|my) browser)\b", "", text, flags=re.I)
    placed = tabs_to_close(text) if CAN_CLOSE and re.match(SHUT, own_words(text), re.I) else None
    if placed:
        return placed
    about = TAB_ABOUT.match(text)
    if about and not re.match(r"(?:i|we|you)\b", about["s"], re.I):  # "the tab on MrBeast's profile picture"
        subject = re.sub(DESCRIBED, "", tidy(JUST_OPENED.sub("", about["s"])), flags=re.I)
        text = f"close {about['n'] or ''} {subject} {about['tab']}".replace("  ", " ")
    trimmed = tidy(JUST_OPENED.sub("", text))
    this = THIS_ONE.match(trimmed)
    if this and CAN_CLOSE:
        # "Close it" only means a tab if Shannon opened one in the last few minutes.
        recent = OPENED and time.time() - OPENED[-1][0] < 5 * 60
        return ("close", ("", 1, "current")) if not this["just"] or trimmed != text or recent else None
    match = CLOSE.match(trimmed)
    if not match or not CAN_CLOSE or A_SECOND_THING.search(match["s"] or ""):  # "close this and open a new tab"
        return None
    count = (match["n"] or "").lower()
    many = {"both": 2, "to": 2, "too": 2, "six": 6, **NUMBERS}.get(count) or (int(count) if count.isdigit() else 0)
    if not many and not match["all"] and count not in ("all", "every") and not match["tab"].lower().endswith("s"):
        many = 1
    name = norm(match["s"] or "")
    if re.match(r"(?:and|or|but|then|in the|in this|on the)\b", name):
        return None  # "close this and the next two tabs"
    if name in ("", "current", "safari", "open", "browser"):  # only ever the tab you're looking at
        one = many == 1 and not match["all"]
        return ("close", ("", 1, "current")) if one else None
    if name in ("chart", "charts", "tradingview chart", "trading view"):
        name = "tradingview"
    if name not in SITES:  # "the MrBeast tab": a search Shannon did, or any tab with that in its title
        for _, address in reversed(OPENED):
            query = next((v[0] for k, v in parse_qs(address.partition("?")[2]).items() if k in ("q", "k", "search_query", "query")), "")
            if name and f" {name} " in f" {norm(query)} ":
                return "close", (quote_plus(query), many, match["s"])
        subject = re.sub(DESCRIBED, "", match["s"], flags=re.I)
        return ("close", (subject, many, subject)) if len(name) > 2 and not match["all"] else None
    return "close", (its_address(name), many, name)


def channel(text):
    """"MrBeast's YouTube channel" -> "MrBeast"."""
    return re.sub(r"^(?:the )?(.+?)(?:'s)?(?: youtube)? (?:channel|page|profile|account)$", r"\1", text, flags=re.I)


OVER_TO = r"(?: over| down| up| out| back)? to"
ASKS_THE_WAY = re.compile(
    rf"(?:how far(?: away)? am i from|how far(?: away)?(?: is| are)?(?: it)?(?: from here)?(?: to)?|how (?:do|can|would|could|should) (?:i|we|you) (?:get|drive|go){OVER_TO}"
    rf"|how long(?:'s|s| is) (?:the|a) (?:drive|ride|trip|(?P<how>walk|bike|train|bus|subway)(?: ride| trip)?){OVER_TO}|how long (?:does|will|would|should) (?:it|that) take(?: me| us| you)?(?: to)? (?:get|drive|go|(?P<how2>walk|run|bike|cycle|take the (?:train|bus|subway))){OVER_TO}|how long to (?:get|drive|(?P<how3>walk|bike)){OVER_TO}"
    rf"|how (?:far|long) (?:of )?a (?P<how4>walk|bike ride|run) is it{OVER_TO}"
    rf"|what(?:'s|s| is) the (?:fastest|best|quickest|shortest|easiest) (?:way|route)(?: to get)?{OVER_TO}|what(?:'s|s| is) the (?:drive|driving|travel)(?: time)?(?: like)?{OVER_TO}|(?:navigate|route)(?: me)?{OVER_TO})"
    r" (?P<p>.+?)(?: (?:from here|from me|by car|driving|in the car|from my (?:house|place|apartment|location)|right now|now|today|with traffic|in traffic|if (?:i|we) (?:leave|left) now))*", re.I)
AROUND_HERE = re.compile(
    r"(?:the )?(?:(?:nearest |closest )?(?:airport|beach|mall|hospital|er|emergency room|courthouse|post office|dmv|library|zoo|aquarium|stadium|train station|bus station|golf course|driving range|marina|gym)|lake|mountains|office|campus)|downtown|work|home|school|church", re.I)
ON_A_MAP = re.compile(  # how a place's name ends, or starts
    r"(?:cape|mount|mt|fort|ft|lake|port|saint|st|san|santa|isle|glen|punta|playa)\.? (?-i:[A-Z])[\w' -]+|.*\b(?:beach|islands?|airport|park|bridge|stadium|arena|coliseum|street|st|avenue|ave|road|rd|drive|boulevard|blvd|parkway|highway|hospital|mall|center|centre|university|college|school|church|cathedral|club|course|links|hotel|inn|resort|marina|harbou?r"
    r"|lake|mountains?|falls|canyon|plantation|museum|zoo|aquarium|station|plaza|square|corner|pier|point|creek|springs|gardens?|library|theater|theatre|city|county|village|campus|clinic|outlets|speedway|fort|trail|river|bay|courthouse|dunes|palms|hills?|heights|ferry)", re.I)
NOT_ON_A_MAP = re.compile(
    r"^(?:christmas|easter|halloween|thanksgiving|(?:mon|tues|wednes|thurs|fri|satur|sun)day|january|february|march|april|may|june|july|august|september|october|november|december)\b|\b(?:moon|sun|mars|venus|jupiter|saturn|mercury|neptune|uranus|pluto|earth|heaven|hell"
    r"|levels?|stages?|chapters?|phases?|tiers?|ranks?|diamond|platinum|gold|silver|bronze|prestige|mvp|settings?|preferences|modes?|tools?|menus?|pages?|tabs?|windows?|folders?|files?|consoles?|dashboards?|sections?|views?|screens?|monitor|options?|panels?|editor|inspector|terminal|desktop|downloads|zero|step|part|series|version)\b|\d", re.I)


GETS = r"(?:(?:can i |could i |i'd like to |i want to |let's )?(?:get|give|show|find|see|pull up|bring up|look up|need|i need|we need)(?: me| us)? )?"
DIRECTIONS = re.compile(rf"{GETS}(?:the |some )?(?:(?P<how>driving|walking|biking|bike|bicycling|cycling|(?:public )?transit|bus|train|subway) )?directions (?:from (?P<o>.+?) to|to|(?P<x>for)) (?P<p>.+?)(?: from (?P<f>.+))?|(?:show|tell|give)(?: me| us)? the (?:best |fastest |quickest )?(?P<w>way) to (?P<q>.+)", re.I)
A_MAP = re.compile(
    rf"{GETS}(?:a |the )?(?:google )?map of (?P<a>.+)|(?:show me|find|pull up|bring up|look up|where(?:'s| is)|see|check|open|locate|put)(?: me)? (?P<b>.+?) (?:on|in) (?:the |a |google |apple )*maps?"
    r"|(?:open|go to|pull up|bring up)(?: up)? (?:the )?(?:google |apple )?maps?(?: app)?,? (?:and |then |to )*(?:search(?: for)?|look up|look for|find|go to|show me|pull up|type(?: in)?)(?: me)? (?P<c>.+)|where(?:'s| is) (?P<d>.+)", re.I)
THE_NEAREST = re.compile(  # "take me to the closest Starbucks": the way there, not a list of them
    rf"(?:{GETS}(?:the |some )?(?:(?P<how>driving|walking|biking|bike|bicycling|cycling|(?:public )?transit|bus|train|subway) )?directions to|(?:take|drive|walk|bring|get) (?:me|us) to|navigate(?: me| us)? to|(?:let's |(?:i|we) (?:want|need|have) to )?(?:drive|walk|head) to"
    rf"|how (?:do|can|would|could|should) (?:i|we|you) get{OVER_TO}|what(?:'s|s| is) the (?:fastest|best|quickest|shortest|easiest) (?:way|route)(?: to get)?{OVER_TO}|how long(?:'s|s| is) (?:the|a) (?:drive|ride|trip|walk){OVER_TO}|how (?:far|long)(?: away)?(?: (?:is|are|to)|(?: (?:does|will|would) it take(?: me| us)?|(?: is)?(?: it)?)(?: to (?:get|drive|go))?{OVER_TO}))"
    r" (?:the |a |an |my )?(?:nearest|closest) (?P<p>\S.*?)(?: (?:to (?:me|here|us)|near (?:me|here)|from (?:here|me|my (?:house|place|apartment))|right now|now|today|by car|in the car|in traffic|with traffic))*", re.I)
BETWEEN = re.compile(  # "how long does it take to drive from Atlanta to Nashville?"
    r"(?:how (?:do|can|would|could|should) (?:i|we|you) (?:get|drive|go)|how (?:far|long)(?: (?:is|does|will|would))?(?: (?:it|that))?(?: take)?(?: (?:me|us))?(?: to (?:get|drive|go|travel))?|how long(?:'s|s| is) (?:the|a) (?:drive|ride|trip)|what(?:'s|s| is) the (?:drive|distance|driving time|drive time|trip|route|(?:fastest|best|quickest|shortest) (?:way|route)(?: to get)?)"
    r"|(?:navigate|route|drive|driving)(?: me)?|(?:the )?(?:distance|drive time|driving time)) from (?P<a>.+?) to (?P<b>.+?)|how far (?:is|are) (?P<b2>.+?) from (?P<a2>.+?)|how far apart are (?P<a3>.+?) and (?P<b3>.+?)|(?:what(?:'s|s| is) the |the )?distance between (?P<a4>.+?) and (?P<b4>.+?)", re.I)
NOT_THERE = re.compile(  # "directions to fix this", "a map of the code"
    r"(?:how|what|why|when|if|fix|cook|bake|assemble|build|make|install|use|set|do|play|write|complete|follow|solve|apply|create|open|change|add|remove|clean|get|put|take|turn|start|stop|finish|draw|fold|tie|wear|run|be)\b.*|.*\b(?:we|you|i|they|he|she) \w+.*|.*\b(?:assignment|homework|project|test|quiz|exam|essay|recipe|game|app|code|form|file|files|site|website|page|pages|menu|settings?|data|chart|this|that|it|answers?|problem|question|next step|goal|future|million|billion|success|top|bottom|end|point|team|process|plan)\b.*", re.I)
MARKET_MAP = re.compile(
    rf"{GETS}(?:(?:an?|the|today's|my) )*(?:(?:stock |the )?(?P<w>market|s ?(?:&|and) ?p(?: 500)?|nasdaq(?: 100)?|sectors?|stocks?)(?:'s)? )?(?P<h>heat ?)?map(?: (?:of|for) (?:the )?(?:whole |entire |full |stock )*(?P<v>market|s ?(?:&|and) ?p(?: 500)?|nasdaq(?: 100)?|sectors?|stocks?))?(?: (?:today|right now|now))*", re.I)
A_TOWN = re.compile(rf"(?-i:[A-Z])[\w'.]*(?: [\w'.-]+){{0,3}}, (?:{right_now.STATES}|(?-i:A[KLRZ]|C[AOT]|DC|DE|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY]))", re.I)
THE_WORLD = re.compile(r"(?:the )?(?:world|us|u\.s\.?|usa|united states|country|state|city|area|neighborhood|region|coast|east coast|west coast|midwest|south|middle east|low ?country|mountains|caribbean|campus)", re.I)
RIGHT_HERE = re.compile(r"(?:here|(?:my|our) (?:house|place|apartment|location|current location)|where (?:i am|i'm at|we are)|this location)", re.I)


def on_a_map(name):
    """True for "Capitol Hill" and "Cape May", not for "Jonah Hill"."""
    return bool(ON_A_MAP.fullmatch(name)) and not (re.search(r" hill$", name, re.I) and name.split()[0].lower() in vocab.FIRST_NAMES)


def looks_like_a_name(place):
    """True for "Cape May" and "123 Pine Street"."""
    return len(place.split()) <= 8 and all(word[:1].isupper() or word[:1].isdigit() or word.lower() in ("of", "the", "at", "on", "and", "in", "de", "la", "del") for word in re.sub(r"^(?:the|a|an) ", "", place, flags=re.I).split())


def on_the_map(text):
    """"Directions to Acadia National Park", "a map of Denver", "where's Cape May?". False when it's about a place only you'd know."""
    text = re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!")
    market = MARKET_MAP.fullmatch(text)
    if market and (market["w"] or market["v"]):
        return SITES["heat map"]
    if re.fullmatch(rf"{GETS}(?:the )?directions(?: back)? home|navigate(?: me)?(?: back)? home|(?:how (?:do|can) i get|(?:what's|what is) the (?:fastest|quickest|best) way|show me the way|(?:what's|what is) the way|(?:how (?:long|far)(?: (?:is it|will it take(?: me)?|does it take(?: me)?|would it take(?: me)?|till i|until i|is the drive|'s the drive))?(?: to)?(?: get)?))(?: back)? home(?: (?:from here|right now|now|with traffic|tonight|today))*", text, re.I) or re.fullmatch(r"(?:please )?take me (?:back )?home(?: please)?", text, re.I) and not controls.FRONT["page"] and not controls.CLAUDE_APP.search(controls.FRONT["app"]):
        return shopping.directions("home")
    text = re.sub(r",? and (?:then )?(?:tell me|show me|see|let me know|give me) (?:how (?:long|far)\b.{0,40}|the (?:time|eta|traffic|distance)\b.{0,20})$", "", text, flags=re.I) if re.search(r"\bdirections?\b|\bnavigate\b", text, re.I) else text  # the map says how long it takes
    nearest = THE_NEAREST.fullmatch(text)
    if nearest and re.fullmatch(r"(?:ones?|place|spot|location)", nearest["p"], re.I):  # of what you were looking for
        for_what = re.sub(r"\b(?:near (?:me|here)|nearby|close by|around here|the best|best|good|top)\b", " ", search_words(("url", controls.FRONT["page"])) or "", flags=re.I).split()
        return shopping.directions(" ".join(for_what), nearest["how"] or "") if for_what and len(for_what) <= 6 else None
    if nearest and len(nearest["p"].split()) <= 5 and not NOT_THERE.fullmatch(nearest["p"]) and not NOT_ON_A_MAP.search(nearest["p"]):
        return shopping.directions(nearest["p"], nearest["how"] or "")  # Google Maps lists the ones near you, and screen.py goes with the first
    apart = BETWEEN.fullmatch(re.sub(r" (?:like|by car|driving|right now|today|in traffic|with traffic)$", "", text, flags=re.I))
    if apart:
        start, goal = next((apart[a], apart[b]) for a, b in (("a", "b"), ("a2", "b2"), ("a3", "b3"), ("a4", "b4")) if apart[a])
        sure = [bool(AROUND_HERE.fullmatch(name) or re.fullmatch(rf"downtown (?:{outings.CITIES})", name, re.I) or on_a_map(name) or A_TOWN.fullmatch(name) or re.fullmatch(outings.CITIES, name, re.I) or shopping.a_real_place(name)) for name in (start, goal)]
        if any(sure) and all(known or looks_like_a_name(name) and not NOT_ON_A_MAP.search(name) and not trades(name) for name, known in zip((start, goal), sure)):
            return shopping.directions(goal) + "&" + urlencode({"origin": shopping.town(start)})
    match = DIRECTIONS.fullmatch(text)
    if match:
        goal, start = match["p"] or match["q"], match["o"] or match["f"] or ""
        if re.search(r"'s (?:house|place|apartment|home)$", goal, re.I):
            return False
        if (match["w"] or match["x"]) and not looks_like_a_name(goal) and not AROUND_HERE.fullmatch(goal) or any(mention.sure for mention in shopping.mentions(goal)):
            return None  # "directions for the assignment", and stores have their own rules
        if not looks_like_a_name(goal) and not AROUND_HERE.fullmatch(goal) and NOT_THERE.fullmatch(goal):
            return False
        some = re.fullmatch(r"(?:(?:the )?(?:nearest|closest)|an?|some|any) (.+)", goal, re.I)
        if some and not start:
            return shopping.maps(f"{some[1]} near me")
        return shopping.directions(goal, match["how"] or "") + ("" if not start or RIGHT_HERE.fullmatch(start) else "&" + urlencode({"origin": shopping.town(start)}))
    match = A_MAP.fullmatch(text)
    if not match:
        return None
    goal = match["a"] or match["b"] or match["c"] or match["d"]
    bare = re.sub(r"^the ", "", goal, flags=re.I)
    if match["d"] and A_TOWN.fullmatch(goal):  # "where's Worcester, Massachusetts?"
        return shopping.maps(goal)
    if match["d"] and (not looks_like_a_name(goal) or bare.lower() in vocab.FIRST_NAMES or not (len(bare.split()) > 1 and on_a_map(bare) or shopping.a_real_place(bare) or re.fullmatch(outings.CITIES, bare, re.I))) or match["a"] and not (looks_like_a_name(goal) or THE_WORLD.fullmatch(goal)):
        return None  # "where's Keith?", "a map of the project"
    if match["a"] and trades(bare) and not re.fullmatch(outings.CITIES, bare, re.I) or not looks_like_a_name(goal) and not THE_WORLD.fullmatch(goal) and NOT_THERE.fullmatch(goal) or re.fullmatch(r"(?:it|this|that|them|these|those|me|us)", goal, re.I):
        return None
    near = re.fullmatch(r"(?:(?:the |a )?(?:nearest|closest)|an?|some|any) (.+)", goal, re.I)
    return shopping.maps(f"{near[1]} near me" if near else bare if match["d"] or match["a"] else goal)


def place(text):
    """Where directions and maps come from, or None."""
    return on_the_map(text) or None


def searching_maps(text):
    """True for "open Maps and search for Cape May": one thing to do, not two."""
    match = A_MAP.fullmatch(tidy(POLITE.sub("", own_words(text))).strip(" ,.?!"))
    return bool(match and match["c"])


def way_there(text):
    """"How far is Cape May?", "how do I get to the airport?": the way there from where you are."""
    match = ASKS_THE_WAY.fullmatch(re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!"))
    if not match:
        return None
    name = match["p"]
    bare = re.sub(r"^(?:the|a|an) ", "", name, flags=re.I)
    how = re.sub(r"^take the ", "", next((match[one] for one in ("how", "how2", "how3", "how4") if match[one]), ""), flags=re.I)
    if AROUND_HERE.fullmatch(name):
        return "url", shopping.directions(name, how)
    if len(name.split()) > 7 or not all(word[:1].isupper() or word[:1].isdigit() or word.lower() in ("of", "the", "at", "on", "and", "in", "de", "la", "del") for word in bare.split()):
        return None
    sure = on_a_map(bare) or re.fullmatch(outings.CITIES, bare, re.I) or shopping.a_real_place(bare)
    if not sure and (NOT_ON_A_MAP.search(bare) or trades(bare) or simple_name(bare) in SITES or simple_name(bare) in APPS or simple_name(bare) in installed_apps() or re.sub(r"'s$", "", bare.split()[0].lower()) in vocab.FIRST_NAMES):
        return None  # "how do I get to Settings", "how far is Nvidia from its high"
    return "url", shopping.directions(bare, how)


def simple_name(text):
    name = norm(text)
    for _ in range(2):
        name = re.sub(r"^(?:the|my|a) | (?:website|web site|site|page|homepage|home page|app|application|folder|dot com)$", "", name)
    return name


def named_page(text, going=False):
    """An exact site name or web address. going: it came after "go to", so even an everyday word is a name."""
    for key in (norm(text), simple_name(text)):
        if key in SITES:
            return SITES[key]
    address = re.sub(r"^https?://", "", re.sub(r"\s+dot\s+", ".", text.strip(), flags=re.I), flags=re.I)
    local = re.fullmatch(r"local ?host(?:(?: ?: ?| (?:colon |port |on port )?)(?P<n>\d[\d,]{3,5}))?(?P<p>/[\w\-./]*)?", address, re.I)
    if local:  # something you're building
        return f"http://localhost{':' + local['n'].replace(',', '') if local['n'] else ''}{local['p'] or ''}"
    if re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[\w\-./]*)?", address, re.I):
        return "https://" + address.lower()
    spaced = re.fullmatch(r"(?:www\.? ?)?(?P<n>[a-z0-9][a-z0-9'’\- ]{1,40}?) ?\. ?(?P<t>com|org|net|edu|gov|io|co|ai|app|dev|us|tv|me|info)", address, re.I)
    if spaced and not re.search(r"\b(?:on|at|in|for|from|and|to|with|my|our|his|her|their|section|page|tab|store|careers?|login|sign)\b", spaced["n"], re.I):  # "blue heron books dot com"
        name = simple_name(spaced["n"])
        return SITES.get(name) or SITES_BY_SOUND.match(name, 0.86, 0.93, 0.05) or f"https://{re.sub(r'[^a-z0-9-]', '', name)}.{spaced['t'].lower()}"
    return shopping.site(text, going)


@lru_cache(maxsize=1)
def installed_apps():
    """Every app on this Mac, so "open Spotify" works without a list."""
    folders = ["/Applications", "/Applications/Utilities", "/System/Applications", "/System/Applications/Utilities", Path.home() / "Applications"]
    found = {norm(app.stem): app.stem for folder in folders if Path(folder).is_dir() for app in Path(folder).glob("*.app")}
    if found:
        found.setdefault("safari", "Safari")  # newer Macs keep it somewhere else
    return found


def closest(name, choices):
    if name in choices or len(name) < 5 or shopping.a_real_place(name):
        return choices.get(name)
    match, best = SequenceMatcher(None, "", name), (0.87, "")
    for choice in choices:
        match.set_seq1(choice)
        if match.real_quick_ratio() >= best[0] and match.quick_ratio() >= best[0]:  # most names are nowhere near, and these two can tell quickly
            best = max(best, (match.ratio(), choice))
    return choices.get(best[1])


def named_thing(rest, opening, going=False):
    """A site, app or folder. "Open" prefers apps; "pull up" prefers sites."""
    page, name = named_page(rest, going), simple_name(rest)
    if name in FOLDERS:
        return "folder", FOLDERS[name]
    app = APPS.get(name) or (opening and installed_apps().get(name))
    if app and (opening or not page):
        return "app", app
    if page:
        return "url", page
    if re.fullmatch(NEW_TAB, rest, re.I):
        return "url", ""
    app = opening and closest(name, {**installed_apps(), **APPS})
    if app:
        return "app", app
    page = None if one_market(rest) else closest(name, SITES) or shopping.site_by_sound(rest)  # "Boeing" isn't Ping heard wrong
    return ("url", page) if page else None


PICTURES = r"(?:pictures?|photos?|images?|pics?|photographs?|wallpapers?)"
VIDEOS = r"(?:youtube )?(?:videos?|clips?|highlights)"


def media(text):
    """Pictures go to Google Images, videos to YouTube."""
    if re.search(r"\bbig(?:ger)? picture$", text, re.I):
        return None
    text = re.sub(r"^(?:(?:some|a few|a bunch of|more|a|an|the)\s+)+", "", text, flags=re.I)
    if re.search(rf"\b(?:this|that|my|these|those|given|following|attached) {PICTURES}$", text, re.I):
        return None
    if re.fullmatch(PICTURES, text, re.I):
        return "https://images.google.com"
    if re.fullmatch(VIDEOS, text, re.I):
        return SITES["youtube"]
    if re.search(rf"\b{PICTURES} (?:of|for|with)\b|\b{PICTURES}$|^google images\b", text, re.I):
        wordy = re.match(rf"^.*\b(?:and|then|it|be|want|need|see|safari|web|internet)\b.*?\b(?P<p>{PICTURES} of .+)$", text, re.I)
        if wordy:  # "...then pull it up on Safari and it needs to be a picture of a cat"
            text = wordy["p"]
        return "https://www.google.com/search?" + urlencode({"q": text, "udm": "2"})
    video = re.match(rf"^(?:[\w']+ ){{0,2}}{VIDEOS} (?:of|about|on|for|with|showing)\s+(.+)$", text, re.I)
    if video or re.search(rf"\b{VIDEOS}$", text, re.I):
        return search_site("youtube", video[1] if video else text)
    return None


def google(text):
    text = re.sub(r"^(?:and|to|then)\s+(?:find(?: out)?|look (?:for|up)|search for|get|see|show me|check)\s+", "", text, flags=re.I)  # "search the web and find ..."
    query = {"q": text}
    if re.search(r"\bnews (?:about|on|for)\b|\b(?:latest|breaking) news\b", text, re.I):
        query["tbm"] = "nws"
    elif re.search(r"\bnear (?:me|here|by)\b|\bnearby\b", text, re.I):
        return search_site("maps", text)
    return "https://www.google.com/search?" + urlencode(query)


def in_browser(rest):
    raw = tidy(rest)
    first = re.sub(rf"^(?:(?:and|then|please|just|{NEW_TAB}|go (?:on to|onto|to|on)|open(?: up)?)\b[\s,]*)+", "", raw, flags=re.I)
    found = site_then(raw) or site_then(first) or site_search(first, loose=False)
    if found:
        return "url", found
    rest = tidy(LEAD_IN.sub("", raw))
    if not rest:
        return "url", ""
    found = chart(rest, asked=True)
    if found:
        return found
    return "url", named_page(rest) or place(rest) or media(rest) or site_search(rest, loose=True) or google(rest)


# ---------------------------------------------------------------- putting it together


YOUR_LINES = Path(__file__).resolve().parent / "my_voice_list.txt"
MY_VOICE = re.compile(  # "Chandler in my voice", "Shannon learned my voice": the name and the word after it ran together
    r"^\W*(?:(?:hey|hi|ok|okay|yo)[\s,]+)?(?:sh?[aeo]nn?[aoei]?n?|ch?ann?[aeo]n|chan[dn]?ler|chanel+e?|channel|channing|sean|shawn|shane|sharon|jann?[aio]?n?|jenin|cannon|shaman|shining|shannon'?s)[\s,]+"
    r"(?:(?P<test>(?:and )?(?:test|tests|tested|text|check|checked|taste))|(?:and |in |on )?(?:learn|learns|learned|learning|learnt|lend|loan|lorn|lauren|earn|burn|turn|in|and|on|let|line|run))[\s,]+my (?:voice|voices|boys?|choice)\W*$", re.I)


@lru_cache(maxsize=2)
def names_of_yours(changed):
    """[(the name, the ways it sounds)] from my_voice_list.txt: "Pinehurst", "Marblehead"."""
    found = []
    for line in YOUR_LINES.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("#"):
            continue
        for match in re.finditer(r"(?<=\S )(?-i:[A-Z][\w'&-]*(?: [A-Z][\w'&-]*)*)|^(?!(?:where|what|how|who|when|go|find|open|text|email|call|pull|show|put|look|search|book|play|ask|directions?)\b)(?-i:[A-Z][\w'&-]*(?: [A-Z][\w'&-]*)+)$", line.strip(" .?!"), re.I):
            name = match.group()
            if (len(name.split()) > 1 or len(name) >= 6 and not real_words(name)) and not re.search(r"\d", name) and norm(name) not in SYMBOLS and norm(name) not in SITES and norm(name) not in APPS:
                found.append((name, aloud(name)))
    return list(dict.fromkeys(found))


def spelled_your_way(text):
    """"Directions to stone of fairy" -> "Directions to Pebble Beach": a name from my_voice_list.txt, when something sounds just like it."""
    try:
        names = names_of_yours(YOUR_LINES.stat().st_mtime_ns)
    except OSError:
        return text
    words = list(re.finditer(r"[\w'&-]+", text))
    if not names or not 2 <= len(words) <= 40:
        return text
    for name, ways in names:
        if name.lower() in text.lower():
            continue
        size, best = len(name.split()), None
        for count in range(max(1, size - 1), size + 3):
            for i in range(len(words) - count + 1):
                start, end = words[i].start(), words[i + count - 1].end()
                said = text[start:end]
                if len(said) < 5 or re.search(r"\d|[.?!,]", said) or re.match(r"(?:the|a|an|to|in|on|at|of|for|is|it|near|by|and)\b", said, re.I):
                    continue
                away = min(sounds.distance(a, b, 0.2 * max(len(a), len(b), 1)) / max(len(a), len(b), 1) for a in aloud(said) for b in ways)
                odd = any(not real_words(word) and word.lower().strip("'s") not in vocab.FIRST_NAMES for word in said.split())
                if (away <= 0.1 or away <= 0.17 and odd) and not shopping.a_real_place(said) and not re.fullmatch(outings.CITIES, said, re.I) and (best is None or (away, -len(said)) < best[:2]):
                    best = away, -len(said), start, end
        if best:
            text = text[: best[2]] + name + text[best[3] :]
            words = list(re.finditer(r"[\w'&-]+", text))
    return text


NTHS = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth twenty-first twenty-second twenty-third twenty-fourth twenty-fifth twenty-sixth twenty-seventh twenty-eighth twenty-ninth thirtieth thirty-first".split()
A_DATE = re.compile(  # "March fifteenth", "the first of May"
    rf"\b(?P<m>(?:(?i:january|february|march|april|june|july|august|september|october|november|december)|(?<=\w )May) (?:the )?)(?P<n>{'|'.join(sorted((nth.replace('-', '[- ]') for nth in NTHS), key=len, reverse=True))})\b(?! (?:quarter|half|week|time|place))"
    rf"|\b(?P<the>the )(?P<n2>{'|'.join(sorted((nth.replace('-', '[- ]') for nth in NTHS), key=len, reverse=True))})(?= of (?:january|february|march|april|may|june|july|august|september|october|november|december)\b)", re.I)


def in_numbers(nth):
    """"fifteenth" is 15th."""
    number = NTHS.index(nth.lower().replace(" ", "-")) + 1
    return f"{number}{'th' if 10 < number < 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th')}"


PUT_AN_APP = re.compile(r"^(?P<so>(?:(?:shannon|hey|ok|okay|now|please|can you)[\s,]+)*)(?:put|food|quid|quits|kwit|pwit)[\s,]+(?P<x>[\w.]+(?: [\w.]+){0,2}?)[\s.!]*$", re.I)


GO_TO_IT = re.compile(r"^(?P<so>(?:(?:shannon|hey|ok|okay|now|please|can you)[\s,]+)*)(?:boot|voter|vote|goed|goad|goo to|go-to|goto|good to|gota|gotta|got to|go the|go two|go too|go do|coat|goat)[\s,]+(?P<x>[\w.'&]+(?: [\w.'&]+){0,3}?)[\s.!]*$", re.I)


def fix_words(text):
    ran_together = MY_VOICE.match(text)
    if ran_together:
        return f"Shannon, {'test' if ran_together['test'] else 'learn'} my voice"
    text = re.sub(r"\b(e)-(mail)", r"\1\2", text, flags=re.I)
    text = re.sub(r"\b(?:the|triple) Q(?:'|\u2019)?[sS]\b(?! (?:in|and A|on|from|of|for)\b)", "QQQ", text)  # "how are the Q's doing"
    text = re.sub(r"^((?:\W*(?:shannon|hey|okay|ok|now|can you|please|and)\b\W*)*)(?:full|fool|cool|hull|whole|cull|tool|puller|pool|paul|bull|poll|pole|pulp|pow) up(?= \w)", r"\1Pull up", text, flags=re.I)  # nobody starts with "cool up"
    text = re.sub(r"^((?:(?:Shannon|Hey|Okay|Now)\W+)*)(?:Pull|Bring)-?up (?=(?:[A-Z]|the |a |an |my |some ))", r"\1Pull up ", text)  # "Pullup Broadcom"
    text = re.sub(r"^((?:(?:Shannon|Hey|Okay|Now)\W+)*)(?:Hold|Fill|Fold|Old|Cold|Call) up (?=[A-Z]{2,5}\d?\b(?![\w']))", r"\1Pull up ", text)  # "Hold up MNQ"
    text = re.sub(r"^((?:hey |okay |ok )?(?:shannon[\s,]+)?)do not disturb(?: mode)?(?: (on|off))?(?=[\s.!,]*(?:please)?[\s.!]*$)", lambda match: f"{match[1]}turn {(match[2] or 'on').lower()} do not disturb", text, flags=re.I)  # "do not" usually means don't
    text = re.sub(r"^Open(?=[A-Z][a-z]|[A-Z]{4,6}\b)(?!Table|Sea|Door|Office|Source|Weather|Claw|Secrets|Evidence|SSL|API|BSD)", "Open ", text)  # "OpenGmail"
    text = re.sub(r"^show media (?=\S)", "Show me the ", text, flags=re.I)
    text = re.sub(r"^((?:Shannon[\s,]+)?)(?:You know|He mailed|We mailed|E-?mailed|Female|The mail) (?=[A-Z][a-z]+ (?:about|that|saying)\b)", r"\1Email ", text)  # "You know Keith about the website"
    text = re.sub(r"^((?:Shannon[\s,]+)?)(?:Line|Lined|Fine|Mind|Kind|Bind|Signed) (?=(?:some )?parking (?:near|at|by|around|close|downtown|in|for|on)\b)", r"\1Find ", text)
    text = re.sub(r"^Was (?=(?:[A-Z][\w&]*\s){1,3}worth(?: compared| right now| today|\W*$))", "What's ", text)
    text = re.sub(r"\b((?:show|give|get) me|pull up|bring up|open(?: up)?|let me see) (?:your|yet|you're|her) (chart|graph) (of|for)\b", r"\1 a \2 \3", text, flags=re.I)  # "a" is a short word
    text = re.sub(r"\bC ?(?:&|and|N) ?B[.,]? see\b", "CNBC", text, flags=re.I)
    text = re.sub(r"\bUS Bank\b", "U.S. Bank", text)  # not a bank for us
    if "github.com" not in (controls.FRONT.get("page") or ""):
        text = re.sub(r"\b((?:what|which|how many)(?: of)?(?: my| the| these)?(?: open| safari)?) (?:tag|tap)(s?)(?= (?:do i have|have i got|am i on|are open|is open|are up|is (?:playing|making|that|the|this)|has (?:the )?(?:sound|music))\b)", r"\1 tab\2", text, flags=re.I)
        text = re.sub(r"\b((?:open(?: up)?|pull up|bring up|show(?: me)?|list|read(?: me)?|count|close|see|go through|run through)(?: all)?(?: of)? my(?: open| other)?) (?:tags|taps)(?=\W*$)", r"\1 tabs", text, flags=re.I)
        if not controls.CLAUDE_APP.search(controls.FRONT.get("app") or ""):  # "close the header tag" could be about a web page you're writing
            text = re.sub(
                r"^((?:\W*(?:shannon|hey|okay|ok|now|can you|please|and|so)\b\W*)*(?:(?:(?:go|switch|flip|jump|hop|take me|get me)(?: back)?(?: over)? to|close(?: out)?|shut|mute|unmute|reopen|duplicate|pin|open(?: up)?) (?:(?:the|this|that|my|a|another) )?)?(?:(?!(?:price|name|dog|gift|luggage|toll|sales?|clearance|beer|water|hash|div|body|head|header|html|meta|title|script|span|image|img|closing|opening|end|skin)\b)[\w'.]+ ){0,3}?)(?:tag|tap)(?=(?:\W*(?:please|now|again))?\W*$)",
                lambda match: f"{match[1]}tab" if re.search(r"\b(?:go|switch|flip|jump|hop|take|get|close|shut|mute|unmute|reopen|duplicate|pin|open|next|previous)\b", match[1], re.I) else match[0], text, flags=re.I)
    ran_on = re.match(r"^Open(?P<x>[a-z]{3,})[\s.!]*$", text)  # "Opendell"
    if ran_on and (ran_on["x"] in SITES or app_named(ran_on["x"])) and ran_on["x"] not in ("sea", "table", "door", "weather", "office"):
        text = f"Open {ran_on['x']}"
    goes = GO_TO_IT.match(text)  # "Boot after pay" is "go to Afterpay"
    if goes and (simple_name(goes["x"]) in SITES or norm(goes["x"]) in SITES):
        text = f"{goes['so']}{'g' if goes['so'] else 'G'}o to {goes['x']}"
    quits = PUT_AN_APP.match(text)  # "Put Outlook" is "quit Outlook"
    if quits and app_named(quits["x"]):
        text = f"{quits['so']}{'q' if quits['so'] else 'Q'}uit {quits['x']}"
    text = re.sub(r"\b(how much time|how much|how long|what day|what date|what time|which one|which day|what year|what month)'s\b(?! (?:it|this|that) (?:been|take)\b)", r"\1 is", text, flags=re.I)  # "what day's the 20th?"
    text = re.sub(
        r"\b(what|where|when|how|why)'s (he|she|it|this|that|they|this (?:guy|one|page|video|thing)|that (?:guy|one|page|video|thing))(?= (?:say|mean|do|cost|want|need|think|work|open|close(?! to\b)|start|end|live|play|make|sell|talk|come|go|happen|take|know|call|use|recommend|suggest)\b)",
        lambda match: f"{match[1]} {'do' if match[2].lower() == 'they' else 'does'} {match[2]}", text, flags=re.I)  # "what's he say about the grip?"
    text = re.sub(r"\b(how long)'s (it|this|that) (been|take)\b", lambda match: f"{match[1]} {'has' if match[3].lower() == 'been' else 'does'} {match[2]} {match[3]}", text, flags=re.I)
    text = misheard.put_right(wording.in_numbers(A_DATE.sub(lambda match: f"{match['m'] or ''}{match['the'] or ''}{in_numbers(match['n'] or match['n2'])}", text)))
    for heard, meant in FIXES:
        text = heard.sub(meant, text)
    return lessons.put_right(spelled_your_way(names.put_right(terms.put_right(people.put_right(text, already_a_name), already_a_name), already_a_name)))


SHOPS = {*shop_names.STORES, *shop_names.SAME_STORE, *shop_names.RESTAURANTS, *shop_names.SAME_RESTAURANT, *shop_names.PLACES, *shop_names.BRANDS}


def already_a_name(words):
    """True for a company, a site, a shop or an app."""
    name = words.lower().replace("\u2019", "'")
    return name in SYMBOLS or name in SITES or name in APPS or name.replace("and", "&") in SYMBOLS or re.sub(r"[^a-z0-9 ]", "", name) in SHOPS


SCRATCH = re.compile(
    r"\b(?:scratch that|never ?mind|cancel that|forget (?:that|it)|(?:don't|do not) send (?:that|this|it))$"
    r"|(?<=[,.!?;] )(?:(?:no|wait|oh|actually|stop|hold on|you know what)[\s,.!]+)*(?:(?:don't|do not)(?: do (?:it|that|this))?|(?:actually|wait|oh)[\s,]+no|no[\s,]+wait|no no(?: no)*)$", re.I)  # "Quit Spotify. No, wait. Don't."


def cancelled(text):
    return bool(SCRATCH.search(text.rstrip(" .!?,").replace("’", "'")))


def only_cancelling(text):
    """True for a bare "scratch that", which can also mean the words Shannon just typed for you."""
    return bool(SCRATCH.fullmatch(re.sub(r"^(?:no|oh|wait|actually|shannon)[\s,]+", "", text.strip(" .!?,").replace("’", "'"), flags=re.I)))


YOUR_WORDS = re.compile(r"(?:(?:can you|please|and|then|okay|ok|now)[\s,]+)*(?:type|write(?: back)?|reply(?: back)?|respond|dictate|(?:text|message) (?:my \w+|[A-Z][\w']+|mom|dad)) (?!(?:an?|the|this|my) )(?=\S+ \S)", re.I)  # "type sounds good, thanks": the thanks is part of it
THE_MESSAGE = re.compile(r"(?:^|[\s,])(?:(?:text|message|tell|answer)(?: back)?(?: my)? [\w']+|(?:saying|says|say)(?: that)?|reply)$", re.I)  # "text Katie", and all that's left to send her is "thanks"


ASKS_THEM = re.compile(r"\b(?:can|could|will|would) (?:you|we|i)\b|^(?:please |just |hey |and )*(?:call|text|send|get|grab|pick|bring|let|tell|come|go|don't|do|be|wait|stop|help|give|make|meet|remind|check|buy|order|save|leave|take|turn|open|close|feed|move|find|look|ask|pay|watch|delete|forget|ignore|cancel|clean|wash|cook|drive|drop|put|keep|hold|hang|hurry|answer|reply|respond|read|write|show|play|sell|use|try|share|post|upload|venmo|zelle)\b"
                       r"|\b(?:works?|fine|good|great|perfect|better|easier|okay|ok|enough|hard|tough|new|weird|cheap|expensive|much|early|late) for me$", re.I)


def said_to_her(text):
    """What you dictate keeps every word. Only a "please" or a "for me" that can't be for them comes off: "text mom I'm on my way please"."""
    end = re.search(r"[\s,]+(?:please|for me)$", text, re.I)
    words = re.sub(r"^(?:(?:can you|please|and|then|okay|ok|now)[\s,]+)*(?:type|write(?: back)?|reply(?: back)?(?: (?:and say|saying))?|respond|dictate|(?:text|message) (?:my \w+|[A-Z][\w']+|mom|dad)(?: (?:that|saying|and (?:say|tell (?:him|her|them))))?)\s+", "", text, flags=re.I)
    return text[: end.start()] if end and not ASKS_THEM.search(words) else text


def spoken_marks(words):
    """"Are we still on for tonight question mark" -> "Are we still on for tonight?", in what you dictate."""
    words = re.sub(r"(?<=\w)[\s,]*\bquestion mark\b[.?,]*", "?", words, flags=re.I)
    words = re.sub(r"(?<=\w)[\s,]*\bexclamation (?:point|mark)\b[.!,]*", "!", words, flags=re.I)
    words = re.sub(r"(?<=\w)[\s,]*\bcomma\b,? +(?=\w)", ", ", words, flags=re.I)
    words = re.sub(r"(?<=\w)[\s,]+period(?=[\s,.]+new (?:line|paragraph)\b)", ".", words, flags=re.I)
    words = re.sub(r"(?P<m>[.?!]?)[\s,.]*\bnew (?P<k>line|paragraph)\b[\s,.]*(?=\S)", lambda found: found["m"] + ("\n" if found["k"].lower() == "line" else "\n\n"), words, flags=re.I)
    end = re.search(r"(?P<w>[\w'-]+)[\s,]+period[.]?$", words, re.I)
    return words[: end.start()] + end["w"] + "." if end and not re.fullmatch(r"a|an|the|this|that|each|every|per|first|second|third|fourth|last|next|same|one|trial|grace|time|outcome|holding|waiting|class|free|pay|billing|lock-?up|vesting|quiet|blackout|long|short|whole|entire|my|your|his|her|lunch|notice|cooling|probation|test|review", end["w"], re.I) else words


def tidy(text):
    previous = None
    while previous != text:
        previous = text
        text = text.strip().rstrip(" .!?,;:-")
        shorter = TRAILING.sub("", text) if not YOUR_WORDS.match(text) else said_to_her(text)
        if shorter != text and re.search(r"\s(?:thanks|thank you)$", text, re.I) and (THE_MESSAGE.search(shorter) or YOUR_WORDS.match(text)):
            return text.strip(" ,")
        text = shorter.strip(" ,")
    return text


OUT_LOUD = re.compile(  # an address said out loud: "reddit.com slash r slash golf"
    r"\b(?P<h>(?:[a-z0-9\-]+(?: ?\. ?| dot ))+(?:com|org|net|edu|gov|io|co|ai|app|dev|us|tv|me|info|xyz)|local ?host(?:(?: ?: ?| (?:colon |port |on port )?)\d[\d,]{3,5})?|reddit|r)(?P<p>(?: ?(?:/|\b(?:forward |front )?slash\b) ?[\w\-]+)+)(?: (?:on|in) reddit)?\b", re.I)
A_SUBREDDIT = re.compile(r"^(?P<v>(?:(?:can|could) you |please |shannon[, ]+)*(?:go to|open(?: up)?|pull up|show me|take me to|bring up|check(?: out)?|get me to))(?: the)? (?:(?P<r>(?!the\b)[\w'& ]{2,30}?) (?:sub ?-?reddit|reddit page|reddit community)|sub ?-?reddit (?:for|called|about) (?P<r2>[\w'& ]{2,30}?))(?: (?:on|in) reddit)?$", re.I)


def as_an_address(match):
    host = re.sub(r"\s*(?:\.|\bdot\b)\s*", ".", match["h"], flags=re.I)
    local = re.fullmatch(r"local ?host\D*([\d,]*)", host, re.I)
    host = f"localhost{':' + local[1].replace(',', '') if local[1] else ''}" if local else "reddit.com/r" if host.lower() == "r" else "reddit.com" if host.lower() == "reddit" else host
    return "/".join([host, *(part for part in re.split(r"\s*(?:/|\b(?:forward |front )?slash\b)\s*", match["p"], flags=re.I) if part)])


YOUR_OWN_WORDS = re.compile(r"^(?:\W*(?:shannon|hey|ok|okay|please|can you|and|now|just)\b[\s,]*)*(?:type|text|tell|write|send|message|say|note|take a note|make a note|jot|remind|reply|respond|email|e-mail|ask|dictate|add|put down|search|google|look up|play|spell|define|translate)\b", re.I)
SWEARING = re.compile(r"\b(?:(?:mother ?)?fuck(?:ing|in'?|en)?|freak(?:ing|in'?)|frigg(?:ing|in'?)|(?:god ?)?damn(?:ed)?|bloody|goddamn|(?:the |a )?hell(?= (?:out|up|off|is|are|do|does|did)\b)|the fuck|the heck(?= (?:is|are|do|does|did)\b))\s+", re.I)


def even_out(text):
    """Drop "um", repeated words and odd spellings."""
    if not YOUR_OWN_WORDS.match(text):  # what you type and send stays as you said it
        text = re.sub(r"\b(this|that|the|my) (?:shit|bitch|crap|motherfucker|mf|sucker|bad ?boy|puppy|bullshit)(?='?s?\b)(?! (?:is|was|in|on the|about|storm|show|hole|head)\b)", lambda match: "it" if match[1].lower() == "the" else match[1], SWEARING.sub("", text), flags=re.I)
    if re.search(r"/|\bslash\b", text, re.I):
        text = OUT_LOUD.sub(as_an_address, text)
    text = re.sub(r"\byields? (?:on|of|for) (?:the |a )?((?:\d+|one|two|three|five|seven|ten|twenty|thirty)[\s-](?:year|month))(?:[\s-](?:treasury|note|bond|bill|t[\s-]?bill|t[\s-]?bond)s?)*(?!\s+(?:chart|bar|old))\b", r"\1 yield", text, flags=re.I)  # "the yield on the 10 year"
    community = "reddit" in text.lower() and A_SUBREDDIT.match(text.strip(" .?!"))
    if community:  # "pull up the golf subreddit"
        text = f"{community['v']} reddit.com/r/{re.sub(r'[^a-z0-9_]', '', (community['r'] or community['r2']).lower())}"
    text = re.sub(r"[\"“”]", "", text.strip().replace("’", "'"))
    text = re.sub(r"\$(?= ?index\b)", "dollar", text)  # "the $ index"
    text = re.sub(r"[\s,]*\b(?:um+|uh+|erm*|hmm+|(?<!do )(?<!did )(?<!if )(?<!as )(?<!n't )(?<!to )(?<!that )(?<!\blet )(?<!\blets )(?<!letting )you know(?! (?:where|what|how|who|why|when|if|of|a|any|the|that|it|him|her|them)\b)|like,)(?=[\s,.]|$)[,.]?", " ", text, flags=re.I)
    text = re.sub(r"\b([a-z]+)(?:[\s,.\-]+\1\b)+", r"\1", text)  # "a, a chart"
    text = re.sub(r"\b(go|head|switch|jump|navigate)-to\b", r"\1 to", text, flags=re.I)
    text = re.sub(r"\bth(?:e|is|at) (?:sky|skies|skis|guys?)(?:'s|s')? (channel|profile|(?:other |last |next |latest |newest )?videos?)\b", r"this guy's \1", text, flags=re.I)  # "the Sky's channel"
    text = on_a_service(re.sub(r"^(pull|bring) (?!up\b|me\b)(.+?)(?<! back),? up$", r"\1 up \2", tidy(text), flags=re.I))  # "pull Apple's chart up"
    return re.sub(r"\s+", " ", text).strip(" ,")


WHICH_ONE = r"(?:the |my )?(?:very )?(?:first|second|third|fourth|fifth|last|next|top|newest|latest|\d(?:st|nd|rd|th))(?: (?:one|video|song|result|clip|short|thing|track))?(?:[\s,.]*$|[\s,]+(?:and|then|on|in|that|there)\b)"
MUSIC_ON = r"(?P<s>spotify|apple music|itunes|vimeo|pandora|sound ?cloud|tidal|deezer|amazon music|youtube music|i ?heart ?(?:radio)?|last ?\.?fm|youtube)(?: app)?"
FROM_SPOTIFY = re.compile(rf"\b(?P<v>play|put on|listen to|stream|throw on|queue(?: up)?)\b(?! (?:with|around)\b)(?:(?P<q>.+?) (?:from|through|off(?: of)?|via|using|with|over|in)|(?P<any> (?:some |a |any )?(?:music|songs?|something|tunes?)) on) (?:the |my )?{MUSIC_ON}\W*$", re.I)
USE_SPOTIFY = re.compile(rf"^(?P<p>(?:(?:please|can you|could you|shannon|hey|ok|okay)[\s,]+)*)(?:use|open(?: up)?|go to|pull up|launch|start) (?:the |my )?{MUSIC_ON}[\s,]+(?:and |to |then )+(?:play|put on|listen to|stream|throw on) (?P<q>(?!{WHICH_ONE}).+)$", re.I)


LET_ME_HEAR = re.compile(  # "let me hear some Drake", "I want to hear Dreams by Fleetwood Mac": only for something with a name, so "I want to hear your thoughts" stays put
    r"^(?P<p>(?:(?:please|can you|could you|shannon|hey|ok|okay)[\s,]+)*)(?:(?:let me|let's|lets|(?:can|could) (?:i|we)|i'd like to|i would like to|i(?:'m| am) in the mood to|(?:i|we) (?:want|wanna|need|would love)(?: to)?) )?(?:hear|listen to) (?:me )?"
    r"(?P<q>(?:some |the |a |an |that |my )?(?:(?:new|latest|old|best|greatest) )?(?:songs?|music|albums?|tracks?|something|anything|playlist)\b(?: (?:called|by|from|named) .+)|(?:some )?(?-i:[A-Z])[\w'.&-]*(?: .*)?(?:\b(?:songs?|music|album|playlist|hits|soundtrack|radio)|\bby (?-i:[A-Z]).*| (?:on|from|off) (?:spotify|youtube|apple music|pandora|soundcloud))|some (?-i:[A-Z])[\w'.&-]*(?: (?-i:[A-Z])[\w'.&-]*)*|some (?:music|country|rap|rock|jazz|hip[- ]hop|pop|r and b|r&b|classical|lo-?fi|edm|house|gospel|blues|reggae|christmas music))\W*$", re.I)


def on_a_service(text):
    """"Play Drake from Spotify", "use Apple Music to play Drake" -> "play Drake on ..."."""
    text = re.sub(r"^((?:please |can you |shannon,? )*(?:play|put on|listen to|stream|use|open|find|search)\b.*?) google (?:play music|music|play)\b(?! store| games| books)", r"\1 YouTube Music", text, flags=re.I)  # what it's called now
    text = LET_ME_HEAR.sub(lambda match: f"{match['p']}play {match['q']}", text)
    match = FROM_SPOTIFY.search(text)
    if match:
        service = re.sub(r"^i ?heart.*", "iheart", re.sub(r"^last.*", "last fm", match["s"].lower().replace("sound cloud", "soundcloud")))
        if re.fullmatch(r" (?:some |a |any )?(?:music|songs?|something|tunes?)", match["q"] or match["any"], re.I) and service not in ("spotify", "apple music", "youtube"):
            return f"{text[:match.start()]}open {service}"
        return f"{text[:match.start()]}play{match['q'] or match['any']} on {service}"
    match = USE_SPOTIFY.match(text)
    return on_a_service(f"{match['p']}play {match['q']} on {match['s']}") if match else re.sub(r"^((?:please |can you |shannon,? )*(?:play|put|throw)\b.+?) on (?:the|my) (?:stereo|speakers?|sound system|computer|laptop|mac)\W*$", r"\1", text, flags=re.I)


GARBLED = re.compile(  # what "go to", "open" and "pull up" turn into
    r"^(?:vote[sd]?|voter|photo|kota|cota|bota|sota|dota|toto|ode|goat|gote|goto|code|note|boat|coat|quota|rota|hula|hola|hollow|holop|holo|pula|pulla|pulp|bowl|fuller|filler|follow|full|fill|fold|hold|hall|haul|hollup|hoping|opened|oaken|opal|potty|voto|foto|bullet|volume|polo|pollock|pollack|poll|wall|whole|gotta|got|gonna|coda)"
    r"(?:[\s\-]+(?:to|too|two|at|up|out|of|a|as|the|it|on|in))?[\s,.]+(?P<n>(?:the )?[\w'&.\-]+(?: [\w'&.\-]+){0,4})[.!?]*$", re.I)


def garbled_open(text):
    """The page, when a mangled "go to" comes before a name in the lists."""
    match = GARBLED.match(text)
    if not match or len(text.split()) > 6:
        return None
    known = shopping.KNOWN.get(shopping.squeeze(match["n"]))
    if not re.match(r"(?:the )?[A-Z]", match["n"]) and not (known and known[2] and re.match(r"(?:vote[sd]?|voter|kota|cota|bota|hula|holop|pula|goto|gote|voto|foto)\b", text, re.I)):
        return None
    if simple_name(match["n"]) in SITES:
        return SITES[simple_name(match["n"])]
    return shopping.site(match["n"]) if known and known[2] else None


A_THING_TO_DO = re.compile(  # "Green shot this, ..." was something to do, misheard. Leaving it out without a word would be worse than asking Claude
    r"\b(?:this|that|it|them|these|those)[\s,.!?]*$|^(?:open|close|turn|set|play|pause|mute|put|make|show|go|find|search|text|call|save|copy|add|start|stop|skip|scroll|screenshot|read|send|fix|need|get|give|take|check|move|lower|raise)\b", re.I)


def skip_stray_words(text):
    """Drops a misheard start, such as "Q2, pull up a chart". Leaves "Claude, ..." and "Yes, ..." alone."""
    match = re.match(r"^(?!(?:claude|yes|yeah|yep|yup|sure|no|nope|on|in)\b)[\w'&]+(?: [\w'&]+){0,2}[,.!?]\s*", text, re.I)
    if match and not A_THING_TO_DO.search(match.group()):
        rest = POLITE.sub("", text[match.end():])
        follow_up = FOLLOW_UP.match(rest)
        if PULL.match(rest) or SAFARI.match(rest) or ASK.match(rest) or TRADINGVIEW.search(rest[:20]) or (follow_up and follow_up["chart"]):
            return rest
    # No comma, still clear: "Q2 pull up a chart", "and you pull up a picture".
    match = re.match(r"^(?!(?:claude|on|in)\b)[\w'&]+(?: [\w'&]+)? (?=(?:pull|bring) up \w)", text, re.I)
    talking = re.match(r"(?:i|he|she|we|they|to|don't|if|when|once|after|before|every|each|it|that|this|yes|no|please don't|you (?!pull|bring))\b", text, re.I)
    return text[match.end():] if match and not talking and not QUESTION.match(text) else text


ASKED_NEW = re.compile(r"\b(?:in|on|into|open|make|as) (?:its own|(?:a|another|one more) (?:(?:new|separate|different|second|fresh) )?)\s*(?:tab|window)\b", re.I)
CAN_SWITCH = globals().get("CAN_SWITCH", False)  # voice.py turns this on
SWITCH = (
    r"(?:(?:go|goes|going|switch|flip|jump|hop|move|head|get|return|change|toggle|swap|take me|bring me|get me|put me)(?: me| us)?(?: right)?(?: back| over)*(?: back)?"
    r"(?: and forth)?(?: (?:on ?to|into|to|on|in))?|(?:show|give)(?: me)?|pull(?:[\s\-]*up)?(?: back up)?|bring(?: back)?(?: up)?(?: back)?|open(?: back)?(?: up)?|click(?: on)?|select|back to|back)"
)
ORDINALS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9}
TAB = r"(?:tabs?|pages?|windows?)"


HAS_IT = r"(?:with|about|on|for|of|showing|(?:that|which)(?:'s| is| has| had| was| says| shows| said)?(?: (?:about|on|open to|showing|got|the one with))?|where (?:i|we)(?:'m|'ve| was| were| am| are| had| have| saw)?(?: (?:just|got|looking at|reading|watching|doing|working on|on|at))*|(?:i|we)(?:'ve| have| had) (?:with|for|on|about)|(?:i|we) (?:was|were) (?:looking at|reading|watching|doing) (?:with|about))"
WHICH_TAB = [re.compile(ask, re.I) for ask in (  # "find that tab with the Series 65 thing", "where's my IonQ tab", "which tab has the practice test"
    rf"(?:(?:i (?:need|want|have) to |help me |let me |can you |go )?(?:find|look for|locate|get(?: me)?(?: back)?(?: to)?|show me|{SWITCH})|i(?:'m| am) looking for|where(?:'s| is| are| was)|where did) (?:me )?(?:the |that |my |a )?tabs? {HAS_IT} (?:the |my |a |an |some |that |this )?(?P<s>.+?)(?: (?:on it|in it|open|up|go|at|before|earlier))*",
    rf"(?:which|what) tab (?:has|had|is|was|is it|was it|shows|says|did i have|do i have|got)(?: (?:on|in|for|with|about))? (?:the |my |a |an |some |that |this )?(?P<s>(?!(?:open|up|this|that|it|playing|making|using|the sound|loading)\b).+?)(?: (?:on it|in it|open|up|on|in))*",
    r"(?:(?:i (?:need|want|have) to |help me |let me |can you |go )?(?:find|look for|locate)|i(?:'m| am) looking for|where(?:'s| is)|where did) (?:me )?(?:the |that |my )?(?P<s>(?!(?:the|that|my|this|other|new|next|last|first)\b).+?) tab(?: (?:go|at|open|i had(?: open)?|i was (?:on|in|looking at)|again|now))*",
)]


def back_to_it(text):
    """"Bring the MrBeast video back up" and "show me the YouTube one" -> "go back to ..."."""
    text = re.sub(r"^((?:please |can you |could you )*)(?:bring|pull|get|put|throw) (?P<x>(?:the|my|that|our) (?!(?:tab|page|window|one|thing|last|closed|volume|sound|audio|brightness|music|windows)\b)\S.*?) back(?: up)?(?: (?:again|please|for me))*$", r"\1go back to \g<x>", text, flags=re.I)
    one = re.match(rf"^{SWITCH} (?:the |my |that )(?P<s>{ANY_SITE}|tradingview) one$", text, re.I)
    return f"go back to the {one['s']} tab" if one else text


RIGHT_NOW = r"(?:right now|now|currently|at the moment)"
OPEN_IN_SAFARI = re.compile(rf"(?:show me |tell me |let me see |list )?what(?:'s| is| all is| all do i have| do i have| have i got|(?: all)? i have)(?: all)? (?:open|up)(?: {RIGHT_NOW})? (?:in|on) safari(?: {RIGHT_NOW})?", re.I)


def switch_tab(text):
    """"Go back to the YouTube tab" -> ("find", what to look for, page to open if it's not there)."""
    if re.search(r"\b(?:next|first|last|other|previous) (?:two|three|four|five|few|couple|\d)\b(?: tabs?)?[\s.?!]*$", text, re.I):
        return None  # "the next two tabs" isn't what a tab is called
    if re.search(r"\b(?:charts?|graphs?) (?:of|for) (?:the )?(?:pages?|tabs?|windows?)\W*$", text, re.I):
        return None  # Paychex, heard as "a chart of pages"
    if not CAN_SWITCH:
        return None
    if OPEN_IN_SAFARI.fullmatch(tidy(text)):
        return "tab", ("list", [], None)
    text = back_to_it(tidy(re.sub(r"\s+(?:in|on) (?:safari|(?:the|my) browser)\b", "", text, flags=re.I)))
    over = re.fullmatch(rf"(?:{SWITCH}|scoot|tab)(?: over)? (?P<n>\d|two|three|four|five|six|a couple(?: of)?) {TAB}(?: (?:over|down|up))?(?: to the)?(?: (?P<w>left|right|back|forward|ahead))?|(?:{SWITCH}|scoot|tab)(?: over)? (?:to the )?(?P<w2>left|right) (?P<n2>\d|two|three|four|five|six|a couple(?: of)?) {TAB}", text, re.I)
    if over:
        many = {**NUMBERS, "a couple": 2, "a couple of": 2}.get((over["n"] or over["n2"]).lower()) or int(re.sub(r"\D", "", over["n"] or over["n2"]) or 0)
        return "tab", (f"over:{-many if (over['w'] or over['w2'] or '').lower() in ('left', 'back') or re.search(r'^go back|^back', text, re.I) else many}", [], None)
    near = re.fullmatch(rf"(?:{SWITCH} )?(?:the )?(?:tab|one|page) (?:(?:that's|that is|which is|right|just) )*(?P<w>next to|beside|after|before|to the (?:left|right) of|left of|right of) (?:this|it|me)(?: (?:one|tab|page))?", text, re.I)
    if near and re.search(r"\btab\b", text, re.I):
        return "tab", ("previous" if re.search(r"left|before", near["w"], re.I) else "next", [], None)
    if re.fullmatch(r"(?:(?:go|switch|flip|jump|hop|head|take me|bring me|get me)(?: right)?(?: back)?(?: over)? to|back to|return to) (?:the |my |that )(?:youtube )?video(?: (?:i was watching|we were watching|again|please))*", text, re.I):
        return "tab", ("find", ["youtube.com/watch", "youtube.com/shorts"], SITES["youtube"])
    end = re.fullmatch(rf"(?:{SWITCH} )?(?:the )?(?:(?P<w>right ?most|left ?most|furthest right|furthest left|very last|very first) {TAB}|{TAB} (?:(?:that's|that is|all the way|way) )*(?:on|to|at) (?:the )?(?P<w2>(?:far |very )(?:right|left|end|beginning)|end|beginning|(?<=all the way to the )(?:right|left))(?: (?:side|end))?)", text, re.I)
    if end:
        return "tab", ("1" if re.search(r"left|first|beginning", end["w"] or end["w2"], re.I) else "end", [], None)
    looking_for = next((match for match in (pattern.fullmatch(text) for pattern in WHICH_TAB) if match), None)
    if looking_for:
        text = f"go to the {re.sub(r' (?:thing|stuff|one|page|site|website)$', '', looking_for['s'], flags=re.I)} tab"
    if re.match(r"^get (?!back\b|to\b|on\b|(?:me|us) (?:back|to|on)\b)", text, re.I):  # "get the text from the web page"
        return None
    text = re.sub(rf"\b(tabs?|pages?|windows?) (?:that |which )?{ALREADY_OPEN}$", r"\1", text, flags=re.I)
    if re.fullmatch(rf"how many (?:safari )?(?:tabs|pages) (?:(?:do|have) (?:i|we)(?: (?:have|got))?|are|are there)(?: (?:open|up|{RIGHT_NOW}|in safari|altogether|in total|total))*|do i have (?:any|a lot of|many|too many) (?:safari )?tabs(?: (?:open|up|{RIGHT_NOW}|in safari))+", text, re.I):
        return "tab", ("count", [], None)
    if re.match(r"^(?:(?:what|which)(?: all)? (?:tabs|pages)\b.*\b(?:open|up)|(?:list|show(?: me)?|let me see|see|look at|read(?: me)?|tell me|open(?: up)?|pull up|bring up|go to) (?:all )?(?:of )?(?:the|my|(?<=all )) ?(?:open |safari )?tabs(?: (?:that are |i have )?open| in safari)?|(?:open(?: up)?|pull up|bring up|go to) (?:all (?:of )?)?my (?:open )?(?:tags|taps)|(?:show(?: me)?|give me|pull up|bring up|open|let me see|see|read(?: me)?) (?:a|the|my) list of (?:all )?(?:the |my |of my )?(?:open )?tabs(?: (?:i have )?open)?|what are (?:all )?(?:my|the) (?:open )?tabs"
                r")$", text, re.I):
        return "tab", ("list", [], None)
    match = re.match(rf"^(?:{SWITCH} )?(?:the |my |one )?(next|previous|prior|following)(?: one| {TAB})?$", text, re.I)
    if match and (re.search(TAB, text, re.I) or re.match(SWITCH, text, re.I)):
        return "tab", ("next" if match[1].lower() in ("next", "following") else "previous", [], None)
    if re.match(rf"^(?:(?:go|switch|flip|jump|toggle) back(?: and forth)?(?: (?:a|one) tab)?|(?:switch|flip|change|toggle) tabs|"
                rf"(?:{SWITCH} )?(?:the |my |that )?(?:last|other|old|previous|earlier) {TAB}(?: (?:that )?(?:i|we) (?:was|were) (?:on|in|looking at))?|{SWITCH} (?:the |my |that )?(?:last|other|old|previous|earlier) (?:{TAB}|one)(?: (?:that )?(?:i|we) (?:was|were) (?:on|in|looking at))?|"
                rf"(?:{SWITCH} )?(?:where|what) (?:i|we) (?:was|were)(?: (?:on|at|before|looking at))*|(?:{SWITCH} )?the tab (?:from )?before)$", text, re.I):
        return "tab", ("back", [], None)
    match = re.match(rf"^(?:{SWITCH} )?(?:the )?(?:({'|'.join(ORDINALS)}) tab|tab (?:number )?(\d|{'|'.join(NUMBERS)}))$", text, re.I)
    if match:
        number = ORDINALS.get((match[1] or "").lower()) or NUMBERS.get((match[2] or "").lower()) or int(match[2])
        return "tab", (str(number), [], None)
    # Correcting it: "it should be the Series 65 tab", "no, the YouTube tab", or just "the YouTube tab".
    text = re.sub(r"\.{2,}|…", " ", text)
    text = re.sub(r"\s+", " ", text)
    if re.search(rf"\b{TAB}\b", text, re.I) and not re.search(r"\b(?:looks?|is|isn't|was|are|aren't|has|needs?|won't|doesn't|says|loads?|works?)\b.*\b(?:pages?|windows?)\b|\b(?:pages?|windows?)\b.*\b(?:looks?|is|isn't|needs?|won't|doesn't|loads?|works?)\b", text, re.I):
        text = re.sub(
            r"^(?:(?:no|nope|not that(?: one)?|wrong (?:tab|one)|actually|sorry|i mean)[\s,.]+)*(?:(?:it|that) (?:should(?:'ve| have)? be(?:en)?|was supposed to be|needs to be)|it's|"
            r"i (?:meant?|wanted|want|need)|(?:it's )?supposed to be|should be)?[\s,]*(?:to )?(?:go (?:back )?to |switch to )?(?=(?:the|my) .*\b(?:tab|page|window)s?\b)", "go to ", text, flags=re.I)
    beside = re.match(
        rf"^{SWITCH} (?:the |my )?(?P<s>.*?)\s*\b(?P<t>{TAB}|one|that's|that is)?\s*(?:that's |that is |which is |right |just )*(?P<w>next to|beside|right by|after|before|to the (?:left|right) of|left of|right of) (?:the |my )?(?P<y>(?!(?:it|that|this|them)\b)\S+(?: \S+){{0,7}}?)(?: {TAB})?$", text, re.I)
    if beside and (beside["t"] or re.search(rf"\b{TAB}\b", text, re.I)) and (beside["s"] or beside["t"]):
        named = re.sub(rf"\s*\b{TAB}$", "", beside["s"], flags=re.I)
        if len(norm(named)) > 2:  # it has a name, so go by that
            text = f"go to the {named} tab"
        else:
            near = switch_tab(f"go to the {beside['y']} tab")
            where = beside["w"].lower()
            side = "left" if "left" in where or where == "before" else "right"
            return ("tab", (f"beside:{side}", near[1][1], None)) if near and near[1][1] else None
    # "the first tab of IonQ", "the second YouTube tab", "the other Nvidia tab"
    which, how = rf"(?P<n>{'|'.join(ORDINALS)}|1st|2nd|3rd|original|other|last|old|same|main)", "find"
    picked = re.match(rf"^(?P<go>{SWITCH}) (?:the |my |that )?{which} {TAB} (?:(?:that(?:'s| is| has| was)?|which(?: is| has)?|of|for|with|on|about|showing|from|in) )+(?:the |my )?(?P<s>.+)$", text, re.I) or re.match(
        rf"^(?P<go>{SWITCH}) (?:the |my |that )?{which} (?P<s>.+?) (?:{TAB}|charts?|one)$", text, re.I)
    if picked and simple_name(picked["s"]) not in ("", "safari", "open"):
        number = {**ORDINALS, "2nd": 2, "3rd": 3}.get("first" if picked["n"].lower() in ("1st", "original") else picked["n"].lower())
        how = f"find:{number}" if number else "find"
        text = f"{picked['go']} the {picked['s']} tab"
    text = re.sub(rf"^((?:go|switch|flip|jump|hop|head|take me|bring me|get me)(?: right)? back(?: over)? (?:on ?to|to|on)|back to|return to) (the |my |that )?(?!trading|stock|charts?$|(?:the|my|that) )(\S.*?) (?:charts?|one)$", r"\1 the \3 tab", text, flags=re.I)
    match = re.match(rf"^{SWITCH} (?:the |my |that |our )?(?P<s>.+?) {TAB}$", text, re.I) or re.match(
        rf"^(?:{SWITCH} )?(?:the |that |my )?{TAB} (?:(?:that(?:'s| has| says)?|with|on|about|for|of|showing) )+(?:the |my )?(?P<s>.+)$", text, re.I)
    if not match:  # "go back to YouTube": no "tab", but "back" says it's already open
        match = re.match(rf"^(?:(?:go|switch|flip|jump|hop|head|take me|bring me|get me)(?: right)? back(?: over)? (?:on ?to|to|on)|back to|return to) (?:the |my )?(?P<s>.+)$", text, re.I)
        if match and simple_name(match["s"]) not in SITES and not re.fullmatch(r"(?:tradingview )?charts?", match["s"], re.I):
            again = one_market(match["s"]) if len(match["s"].split()) <= 3 and re.match(r"[A-Z]", match["s"]) and norm(match["s"]) not in EVERYDAY else None  # "go back to IonQ"
            if not again:
                return None
    if not match:
        return None
    if len(match["s"].split()) > 7 and not re.search(r"\b(?:tab|window)\b", text, re.I) or re.match(r"give (?!me\b)", text, re.I):  # "give five tips for an effective landing page"
        return None
    said = re.sub(DESCRIBED, "", match["s"], flags=re.I) if simple_name(match["s"]) not in SITES else match["s"]
    said = re.sub(r"(?: (?:that|which))? (?:i|we)(?:'ve| have| had)?(?: just)? (?:was|were|been)(?: just)? (?:reading|looking at|watching|working on|using|on|in)(?: (?:earlier|before|just now|yesterday|last))?$", "", said, flags=re.I) or said
    name = simple_name(said)
    if not name or re.search(r"\b(?:new|another|blank|separate|different)\b|^(?:a|and) ", name) or re.search(rf"\band (?:{NEXT_STEP}|then|tell)\b", name) or re.search(r"\bin (?:a|the|that|safari)\b", name) or name in ("that", "this", "the", "same", "current", "it", "safari", "wrong", "right", "correct", "whole", "one"):
        return None
    if re.fullmatch(r"(?:the )?(?:tradingview )?(?:charts?|tradingview|trading view)", name):
        return "tab", (how, ["tradingview.com/chart"], CHART_PAGE)
    if name in SITES:
        looks = [its_address(name)]
        if name in SYMBOLS:  # "the Amazon tab" could be the store or its chart
            looks += ["symbol=" + quote_plus(SYMBOLS[name]), SYMBOLS[name].split(":")[-1]]
        return "tab", (how, looks, SITES[name])
    looks = [said, quote_plus(said)]
    symbols, _, extra = read_chart(said, guess=False)
    if symbols and not extra:  # TradingView titles say NVDA, not Nvidia
        looks = [re.sub(r"^.*:", "", symbols[0]), "symbol=" + quote_plus(symbols[0]), *looks]
    return "tab", (how, list(dict.fromkeys(looks)), chart_url(symbols[0], None) if symbols and not extra else None)


ALREADY_OPEN = (
    r"(?:(?:we|you|i)(?:'ve| have| had)?(?: just| already| still)? (?:have |had |got |left )?(?:open(?:ed)?|up|pulled up|there|on)|"
    r"(?:is|was|that's) (?:already |still )?(?:open|up)|from before|already open)"
)
OPEN_SITE = re.compile(rf"\b({ANY_SITE}|tradingview) (tabs?|pages?|windows?)(?: (?:that |which )?{ALREADY_OPEN})?\b", re.I)
SAME_TAB = re.compile(
    r"[\s,]*\b(?:(?:in|on|into|using|with|inside|at) )?(?:the |that |this )?(?:same |safari )?(?:tab|page|window|one)s? (?:that |which )?"
    rf"{ALREADY_OPEN}\b[\s,.:]*|"
    r"\s*\b(?:in|on|into|using|with|inside)(?: of)? (?:(?:that|this|the|my) (?:same |current |one |open )*|same |one )"
    r"(?:tab|window|page|search bar|search box|charts?|dashboard|site|website)(?: (?:on|of|in) (?:that|this|the) (?:same )?(?:tab|page|website|site))?\b[\s,.:]*", re.I)


# ---------------------------------------------------------------- clicking

CAN_CLICK = globals().get("CAN_CLICK", False)  # voice.py turns these on
CAN_CONTROL = globals().get("CAN_CONTROL", False)
SECTIONS = {site: dict(parts) for site, parts in words("SECTIONS").items()}
ON_PAGE = (  # "under Home", "on the left": where it is, not what it is
    r"(?:[\s,]+(?:that's |which is |it's |right |just )*(?:under|below|beneath|underneath|next to|beside|by|above|over|on|in|at|to|from)(?: the)? "
    r"(?:home(?: ?page| button| tab)?|left(?:[- ]hand)?(?: side)?|right(?:[- ]hand)?(?: side)?|side ?bar|side menu|menu|top|bottom|side)(?: of the (?:page|screen))?)*"
)
PRESS = r"(?:click(?:ing)?|tap|press|hit)(?: down)?(?: on)?"
GO_THERE = rf"(?:go(?: on| over| back)?(?: in)? ?to|go on|open(?: up)?|pull(?:[\s\-]*up)?|bring up|{PRESS}|select|switch(?: over)? to|take me to|show me|get me to|head to|navigate to|jump to)"


def lately_on(site):
    """True if Shannon opened a page on this site in the last hour."""
    return any(time.time() - when < 60 * 60 and urlparse(page).netloc.endswith(urlparse(SITES[site]).netloc.removeprefix("www.")) for when, page in OPENED[-3:])


def section(text):
    """"Go to the Shorts tab on YouTube under Home" -> its address."""
    text = re.sub(ON_PAGE + "$", "", text, flags=re.I)
    for site, parts in SECTIONS.items():
        names = "|".join(sorted(map(re.escape, parts), key=len, reverse=True)) + ("|shirts|short|shorts?'?s" if site == "youtube" else "")
        match = re.match(rf"^(?:(?:{GO_THERE}|check(?: out| on)?|see|look at) )?(?:the |my )?(?P<a>{site}(?:'?s)? )?(?:my )?(?P<p>{names})(?P<t> (?:tab|section|page|button|feed|icon))?(?P<b> (?:on|in|of|at|from) (?:the )?{site}(?: (?:tab|page|site|website|app))?)?$", text, re.I)
        if not match:
            continue
        named, name = match["a"] or match["b"], match["p"].lower()
        name = "shorts" if name.startswith("sh") and site == "youtube" else name
        if named and (match["t"] or re.match(rf"{GO_THERE}|check|see |look at", text, re.I) or name == "shorts") or not named and name != "home" and (match["t"] or re.match(PRESS, text, re.I)) and (lately_on(site) or name == "shorts"):
            return parts[name]
    last = OPENED[-1][1] if OPENED and time.time() - OPENED[-1][0] < 60 * 60 else ""
    if last.startswith("https://www.google.com/search?"):  # "click on Images" after a Google search
        match = re.match(rf"^{GO_THERE} (?:the )?(?:google )?(?P<p>images?|videos?|news|shopping|maps?|all)(?P<t> (?:tab|section|page|button|results))?$", text, re.I)
        query = parse_qs(last.partition("?")[2]).get("q", [""])[0]
        if match and query and (match["t"] or re.match(PRESS, text, re.I)):
            kind = match["p"].lower().rstrip("s") if match["p"].lower() != "news" else "news"
            if kind == "map":
                return search_site("maps", query)
            return "https://www.google.com/search?" + urlencode({"q": query, **{"image": {"udm": "2"}, "video": {"udm": "7"}, "shopping": {"udm": "28"}, "news": {"tbm": "nws"}}.get(kind, {})})
    return None


NTH = {**ORDINALS, "tenth": 10, "1st": 1, "2nd": 2, "3rd": 3, "4th": 4, "5th": 5, "6th": 6, "7th": 7, "8th": 8, "9th": 9, "10th": 10, "top": 1, "next": 1, "last": -1, "bottom": -1}
THINGS = {
    "video": "video", "clip": "video", "movie": "video", "song": "video", "short": "short", "reel": "short", "channel": "channel", "profile": "channel", "playlist": "playlist", "result": "result", "article": "result",
    "story": "result", "headline": "result", "product": "result", "listing": "result", "post": "result", "link": "link", "one": "", "item": "result", "thing": "", "option": "", "picture": "", "image": "",
}
THEN_PLAY = r"(?:,? (?:and|then|and then) (?:play|open|watch|start|pull up)(?: it| that(?: one)?| the video)?(?: up)?)?(?:,? please)?"
CLICK_NTH = re.compile(
    rf"^(?P<v>{PRESS}|select|choose|pick|open(?: up)?|play|watch|start|put on|go to|go into|get into|jump into|show me)(?: me)? (?:the |that |this )?(?:very )?(?:(?P<n>{'|'.join(NTH)})|(?:number|video|result) (?P<d>one|two|three|four|five|six|seven|eight|nine|ten|\d))"
    rf"(?: (?:youtube |search |music |suggested |recommended |google )?(?P<k>{'|'.join(THINGS)}|stories)s?)?(?: (?:that (?:pops|comes|came|shows|showed) up|(?:on|from) (?:the |this |that )?(?:page|list|screen|search|results?|search results)|on youtube|on google|in the (?:list|results|search)|there|up there|here|you see))?{THEN_PLAY}$", re.I)
CLICK_ON = re.compile(rf"^(?:click(?:ing)?(?: down)?(?: on)?|(?:tap|press|push) on) (?:the |that |this )?(?P<t>.+?){THEN_PLAY}$", re.I)
CHANNEL = re.compile(rf"^(?:{PRESS}|go to|open(?: up)?|show me|pull up|take me to) (?:on )?(?:the |this |that |his |her |their |its )?(?:youtube )?(?:profile(?: (?:picture|pic|photo|page))?|channel(?: page| name| icon)?|creator(?:'s)? (?:page|channel)|pfp|avatar)$", re.I)
NOT_A_LINK = re.compile(  # typing, buttons, and things you said to Claude
    r"^(?:it|that|this|here|there|him|her|them|ok|okay|yes|no|enter|return|escape|space(?: ?bar)?|send|submit|save|next|back|play|pause|done|cancel|close|compose|delete|reply|post|share|download|upload|refresh|reload|settings|menu|login|log ?in|sign ?in|sign ?up|register|continue|confirm|accept|agree|apply|start|stop|okay|the (?:button|mouse|trackpad)|[\w ]*button|(?-i:[a-z])\w*)$|"
    r"\b(?:search bar|search box|address bar|url bar|text box|chat|keyboard|my (?:app|code|site|website|email|file|folder|desktop)|in (?:the|my) (?:app|code|component|sidebar component|modal|form)|you (?:sent|gave|shared|made|wrote|just)|should|doesn't|don't|won't|isn't|nothing|and (?:type|enter|write|fill|tell|send|explain))\b", re.I)


NOT_A_THING = re.compile(  # with buttons to press as well as links, only these are left out
    r"^(?:it|that|this|here|there|him|her|them|away|around|through|bait|rate|ok|enter|return|escape|space(?: ?bar)?|back|play|pause|button|mouse|trackpad|the (?:button|mouse|trackpad))$|" + NOT_A_LINK.pattern.split("$|", 1)[1], re.I)


def click_on(text):
    """"Click on the first video and play it" -> ("click", (words in its title, which one, what kind)). voice.py finds it on the page."""
    if not CAN_CLICK or len(text.split()) > 22:
        return None
    if CHANNEL.match(text):
        return "click", ("", 1, "channel")
    match = CLICK_NTH.match(text)
    if match:
        verb, said, kind = match["v"].lower(), (match["k"] or "").lower(), THINGS.get((match["k"] or "").lower(), "result")
        number = NTH.get((match["n"] or "").lower()) or NUMBERS.get((match["d"] or "").lower()) or int(match["d"] or 0)
        pressed = re.match(PRESS, verb, re.I)
        if match["d"] and not said:
            said, kind = "video", "video" if re.search(r"\bvideo (?:\w+|\d)\b", text, re.I) else ""
        real = said in ("video", "clip", "short", "reel", "result", "link", "article", "headline", "channel", "playlist", "product", "listing", "song", "movie", "stories", "story")
        if (match["n"] or "").lower() == "next" and (said not in ("video", "short", "song") or said == "song" and not lately_on("youtube")):
            return None
        if pressed or real and (verb not in ("select", "choose", "pick", "go to", "show me") or said not in ("story", "stories", "movie", "song")) or said == "one" and re.match(r"(?:open|play|watch|start|put on)", verb) and OPENED and time.time() - OPENED[-1][0] < 30 * 60:
            return "click", ("", number, kind)
        return None
    match = CLICK_ON.match(text)
    if match and AND_THEN.search(match["t"]):
        return None  # "click submit and tell me if I got it right"
    if match and not (NOT_A_THING if CAN_CONTROL else NOT_A_LINK).search(re.sub(ON_PAGE + "$", "", match["t"], flags=re.I)):
        said = re.sub(r"\s+(?:one|link|video|result)$", "", re.sub(ON_PAGE + "$", "", match["t"], flags=re.I), flags=re.I) if len(match["t"].split()) > 2 and not re.search(r"\bofficial (?:music )?video$", match["t"], re.I) else match["t"]
        return "click", (said.strip(" ,.?!"), 0, "")
    return None


AND_THEN = re.compile(r"(?<!\bsave )\band (?:then |also )?(?:go (?:to|back)|tell|ask|scroll|click|press|type|take|pull up|search|read|show|explain|play|wait|let|give|see|check|open|refresh|copy|paste|send|close|switch|minimi[sz]e|zoom)\b", re.I)

SHOW_ME = re.compile(rf"^(?:show|give|get|find)(?: me| us)?\b{GAP}|^(?:let me|i want to|i wanna|can i) see\b{GAP}", re.I)


def on_charts():
    """True if there's a chart in front of you, or the last thing Shannon opened was one, in the last 15 minutes."""
    return controls.FRONT["page"].startswith(CHART_PAGE) or bool(time.time() - LAST.get("time", 0) < 15 * 60 and OPENED and OPENED[-1][1].startswith(CHART_PAGE))


def here(text, asked_here):
    """"Now Tiger Woods", "now search for Rory", "in that tab, look up putters": search the site you're already on."""
    if not asked_here or not OPENED or time.time() - OPENED[-1][0] > 15 * 60:
        return None
    page = OPENED[-1][1]
    if page.startswith(CHART_PAGE):
        return None  # charts have their own rules
    path = page.partition("?")[0]
    site = max((s for s, base in SITE_SEARCH.items() if page.startswith(base)), key=lambda s: len(SITE_SEARCH[s]), default=None)
    site = site or next((s for s, base in SITE_SEARCH.items() if base.partition("?")[0] == path and "site%3A" not in base), None) or next(
        (s for s, home in SITES.items() if home == page and s in SITE_SEARCH), None)
    if not site:
        return None
    start = PULL.match(text) or re.match(r"^(?:do|try|type(?: in)?|enter|how about|what about)\b\s*", text, re.I) or ASK.match(text)
    rest = tidy(text[start.end():]) if start else text
    known = CHART.search(rest) or TRADINGVIEW.search(rest) or named_page(rest) or media(rest) or place(rest) or simple_name(rest) in {**APPS, **FOLDERS}
    if not rest or known or PERSONAL.search(rest) or THEN_THINK.search(text):
        return None
    if re.search(r"\b(?:first|second|third|top|last|next|other|same) (?:one|result|video|link|tab|page)\b|^(?:it|that|this|them)\b|\b(?:stock|ticker|symbol|chart|graph)s? (?:to|over to)\b", rest, re.I):
        return None
    if not start and (len(rest.split()) > 6 or COMMAND_WORDS.match(rest) or QUESTION.match(rest) or all(w in EVERYDAY for w in norm(rest).split())):
        return None
    if site.startswith("google") or path.endswith("google.com/search"):
        kind = parse_qs(page.partition("?")[2])
        if "udm" in kind:  # still looking at pictures
            return "url", "https://www.google.com/search?" + urlencode({"q": rest, "udm": kind["udm"][0]})
    return "url", search_site(site, rest)


PLACES_NAMED = {terms.plain(entry.partition(":")[0]) for entry in re.split(r"[|\n]", terms.PLACES)}


@lru_cache(maxsize=4096)
def kinds_of_name(name):
    """What sorts of name this is: "Costco" is a company and a shop, "Pebble Beach" is a place, "Shaq" is a person."""
    plain = re.sub(r"[^a-z0-9' ]", "", name.lower().replace("\u2019", "'")).strip()
    if len(plain) < 2 or plain in EVERYDAY:
        return frozenset()
    squeezed = plain.replace(" ", "")
    return frozenset(kind for kind, is_it in (
        ("market", bool(one_market(name))), ("shop", plain in shop_names.STORES or plain in shop_names.SAME_STORE or plain in shop_names.RESTAURANTS or plain in shop_names.SAME_RESTAURANT),
        ("place", shopping.a_real_place(name) or bool(re.fullmatch(outings.CITIES, plain, re.I)) or squeezed in PLACES_NAMED or bool(re.search(r"\w (?:island|beach|dunes|pines|lakes?|springs|hills|falls|county|harbor|plantation|country club|golf club|national park)$", plain))), ("person", people.somebody(name))) if is_it)


NEXT_ONE = re.compile(r"^(?:(?:and|ok|okay|now|so|then|alright|cool|great|nice|shannon)[\s,]+)*(?:what|how) about (?P<x>\S.*?)(?: (?:instead|then|now|though))?[\s.?!]*$", re.I)


BUT_FOR = re.compile(r"^(?:(?:and|ok|okay|now|so|then|alright|cool|great|nice|shannon)[\s,]+)*(?:(?:try|do|run|search|look up|google|give me|show me)(?: me)? )?(?:(?:that|it|this|the same (?:thing|search|one)|same (?:thing|search|one))(?: (?:again|one more time|over))?|again)[\s,]*(?:(?:but|except|only)[\s,]+)?(?:(?:for|with|about) )?(?P<x>(?:(?:in|near|around) )?(?-i:[A-Z])\S*(?: \S+){0,3}?)(?: (?:instead|then|now|this time))?[\s.?!]*$", re.I)


def the_same_search(text):
    """"What about Pebble Beach?" with a search for Pinehurst tee times up is Pebble Beach tee times. None when nothing in that search is the same sort of name."""
    said, parts = NEXT_ONE.match(text.replace("\u2019", "'")), urlparse(controls.FRONT.get("page") or "")
    said = said or BUT_FOR.match(text.replace("\u2019", "'"))
    asked = parse_qs(parts.query)
    word = "q" if re.search(r"(?:^|\.)google\.\w+$", parts.netloc) and parts.path == "/search" else "search_query" if parts.netloc.endswith("youtube.com") and parts.path == "/results" else ""
    old = asked.get(word, [""])[0].split()
    if not said or not 2 <= len(old) <= 12 or len(said["x"].split()) > 4 or "tbm" in asked:  # the news has its own way, in following.py
        return None
    new = said["x"].strip(" ,")
    kinds = kinds_of_name(new)
    around = re.search(r"\b(?:near me|nearby|around (?:here|me)|close (?:by|to me))\b", " ".join(old), re.I)
    if around and (said.re is BUT_FOR or "place" in kinds) and re.match(r"(?:in |near |around )?(?-i:[A-Z])", new):  # "golf courses near me", and then "what about Savannah?"
        there = new if re.match(r"(?:in|near|around) ", new, re.I) else f"in {new}"
        return "url", urlunparse(parts._replace(query=urlencode({word: " ".join(old).replace(around[0], there), **{key: asked[key][0] for key in ("udm", "tbs") if key in asked}}), fragment=""))
    if kinds & kinds_of_name(" ".join(old)):
        return None  # that search was the name and nothing else
    for size in range(min(4, len(old) - 1), 0, -1) if kinds else ():
        for start in range(len(old) - size + 1):
            piece = " ".join(old[start : start + size])
            if kinds & kinds_of_name(piece) and norm(piece) != norm(new):
                query = " ".join([*old[:start], new, *old[start + size :]])
                kept = {key: asked[key][0] for key in ("udm", "tbm", "tbs") if key in asked}
                return "url", urlunparse(parts._replace(query=urlencode({word: query, **kept}), fragment=""))
    return None


def in_context(text, asked_here=False):
    """Right after a chart, "search for Nvidia" or "pull up Nvidia" means the next chart."""
    if not on_charts():
        return None
    start = re.match(r"^(?:type|put|enter)(?: in)?\b\s*", text, re.I) or PULL.match(text) or (asked_here and SHOW_ME.match(text))
    if not start:
        return None
    symbols, frame, extra = read_chart(text[start.end():], guess=False)
    return open_charts(symbols, frame or LAST.get("frame")) if symbols and not extra else None


# "In a new tab, find ...", "open another tab and go to Target", "find towels, new tab"
NEW_FIRST = re.compile(
    r"^(?:(?:and|then|please|ok|okay|alright|now|so|hey|shannon|can you|could you|will you|go ahead and|let's)[\s,]+)*(?:(?:in|on|into|open(?: up)?|make|start|pull up|bring up|give me|get me|create)\s+)?(?:(?:a|an|one)\s+)?"
    r"(?:brand )?(?:new|another|separate|different|fresh|blank|more)\s+(?:(?:browser|safari)\s+)?(?:tab|window)\b[\s,.:;]*(?:(?:and|then|with|to|for|please|showing)\b[\s,]*)*(?P<rest>\S.*)$", re.I)
NEW_LAST = re.compile(r"^(?P<rest>.+?)[\s,]+(?:(?:in|on|into)\s+)?(?:(?:a|an|one)\s+)?(?:brand )?(?:new|another|separate|different|fresh|its own)\s+(?:(?:browser|safari)\s+)?(?:tab|window)(?:[\s,]+please)?[.!?\s]*$", re.I)


def in_new_tab(text):
    """The page to open in a tab of its own, if you asked for one and the rest is something Shannon can open."""
    asked = NEW_FIRST.match(text) or NEW_LAST.match(text)
    rest = asked["rest"] if asked else ""
    if re.fullmatch(r"(?:(?:in|on|with) )?(?:the )?(?:safari|browser)[.!?]*", rest, re.I):  # just a new tab
        return None
    if simple_name(rest) in SITES:  # "open another tab with Gmail"
        return "urls", [SITES[simple_name(rest)]]
    action = read_command(rest) if rest else None
    if action and action[0] == "url" and action[1]:
        return "urls", [action[1]]
    return action if action and action[0] == "urls" else None


# ---------------------------------------------------------------- running the Mac, and several steps at once

DID = globals().get("DID", [])  # (when, what Shannon did), so "more" and "no, the second one" make sense
NOT_THAT = r"(?:no|nope|nah|wrong(?: one| video)?|not that(?: one)?|actually|sorry|wait|oops|that's (?:not (?:it|the (?:right )?one)|(?:the )?wrong(?: one)?))"
CORRECTION = re.compile(rf"^(?:{NOT_THAT}[\s,.]+)*(?:{NOT_THAT}|(?:(?:i (?:meant?|said|want(?:ed)?)|click(?: on)?|play|try|open|do|go to|the)\s+)*(?P<n>{'|'.join(NTH)}|other|one after(?: that)?)(?: (?:one|video|result|link|song|short))?)$", re.I)


def app_named(name):
    """"chrome" -> "Google Chrome", or None if that's not an app you have."""
    name = simple_name(name)
    return (APPS.get(name) or installed_apps().get(name)) if name else None


def do_on_mac(text, by_name):
    """Volume, scrolling, typing and the rest, including "more" and "no, the second one" about the last thing done."""
    when, last = DID[-1] if DID else (0, None)
    recent = last if time.time() - when < 90 else None
    if recent and recent[0] == "steps":
        recent = recent[1][-1]
    if recent and recent[0] == "click" and re.match(NOT_THAT, text, re.I) and not re.fullmatch(r"(?:no|nope|nah|actually|sorry|wait|oops)[\s,.!]*", text, re.I):
        match = CORRECTION.match(text.strip(" ,.?!"))
        if match:
            said, number, kind, skip = (*recent[1], 0)[:4]
            which = (match["n"] or "other").lower()
            if which in NTH and which != "next":
                target = ("", NTH[which], kind or "video") if not said else ("", NTH[which], "")
            else:
                target = (said, number, kind, skip + 1) if said else ("", number + 1, kind)
            return "steps", [("tab", ("back", [], None)), ("click", target)]
    leaving = re.match(rf"^(?:close|exit|leave|quit|shut|get (?:me )?(?:out of|off(?: of)?)|close out(?: of)?|x out(?: of)?)\s+(?:the |my )?(?P<s>{ANY_SITE}|tradingview)(?:\.com)?$", tidy(text), re.I)
    if leaving and CAN_CLOSE and simple_name(leaving["s"]) in SITES and not (app_named(leaving["s"]) and urlparse(SITES[simple_name(leaving["s"])]).netloc.replace("www.", "") not in controls.FRONT["page"]):
        host = re.sub(r"^https?://(?:www\.)?", "", SITES[simple_name(leaving["s"])]).split("/")[0]
        return "close", ("", 1, "current") if host in controls.FRONT["page"] else (host, 1, simple_name(leaving["s"]))
    if re.fullmatch(r"(?:(?:go|switch|jump|flip|get)(?: back)?(?: over)? to|take me (?:back )?to|show me|open(?: up)?|pull up|bring up|back to|let me see|bring back) my (?:trading ?view )?charts?(?: (?:again|back up))?|(?:(?:go|switch|jump|flip|get)(?: back)?(?: over)? to|take me (?:back )?to|show me|back to|(?:let me|can i|i want to|i wanna) (?:see|look at)|bring back) the (?:trading ?view )?charts?(?: (?:again|back up))?", text, re.I):
        return "tab", ("find", ["tradingview.com/chart"], CHART_PAGE)
    on_a_chart = re.match(r"^(?:what(?:'s| does| is) (?:the |a )?(?P<a>.+?)(?:'s)? (?:charts?|graph) look(?:ing)? like|(?:show|put|throw|get)(?: me)? (?P<b>.+?) (?:up )?on (?:the|a|my) (?:chart|graph))$", text, re.I)
    if on_a_chart:
        symbols, frame, extra = read_chart(on_a_chart["a"] or on_a_chart["b"], guess=False)
        if symbols and not extra:
            return open_charts(symbols, frame)
    playing = put_on(text)
    if playing:
        return playing
    text = re.sub(rf"(?<=\w) (?:(?:for|on|expiring(?: on| in)?) )?(?:(?:the|this|next) )?(?:{outings.DATE.pattern}|week|month|expiration|expiry)(?:'s expiration| expiration| expiry)?$", "", text, flags=re.I) if re.search(r"\bchain\b", text, re.I) else text  # "for Friday"
    chain = re.match(rf"^(?:{PULL.pattern[1:]}|(?:show|get|find|give|open|check)(?: me)?\s+)?(?:(?:the|an?)\s+)?(?:(?:(?:0|zero|o) ?d\.?t\.?e\.?s? |weekly |monthly |leaps? )?options? chain (?:for|on|of)\s+(?P<a>.+)|(?P<b>.+?)(?:'s)? (?:(?:0|zero|o) ?d\.?t\.?e\.?s? |weekly |monthly |leaps? )?(?:options? )?chain|(?:0|zero|o) ?d\.?t\.?e\.?s? (?:options? )?(?:for|on|in)\s+(?P<a2>.+))$", text, re.I)
    if chain:
        symbols, _, extra = read_chart(chain["a"] or chain["b"] or chain["a2"], guess=False)
        if len(symbols) == 1 and not extra and not re.search(r"!|FX|TVC|CRYPTO", symbols[0]):
            return "url", f"https://finance.yahoo.com/quote/{symbols[0].split(':')[-1].replace('.', '-')}/options/"
    on_this_site = re.match(r"^search (?:this|the) (?:web ?site|site|store|shop) for (?P<q>\S.*)$", text, re.I)
    if on_this_site and controls.FRONT["page"].startswith("http"):
        home = urlparse(controls.FRONT["page"]).netloc.replace("www.", "")
        site = next((s for s, base in SITE_SEARCH.items() if urlparse(base).netloc.replace("www.", "") == home and "site%3A" not in base), None)
        return "url", search_site(site, on_this_site["q"]) if site else google(f"site:{home} {on_this_site['q']}")
    found = controls.again(text, recent) or everyday.reminder_for_the_open(controls.control(text, app_named, by_name), text) or understood(text, by_name, 0.9)
    if found and not by_name and controls.about_the_chat(text, found):
        return None
    if found and found[0] == "type":  # "type candles into Chewy" is a search there, and "type in Netflix" opens it
        named = re.search(r"(?:^type(?: in)?|\b(?:in|into|on|at|to))\s+(?P<s>[^,]+)$", tidy(text), re.I) if not to_someone(text) else None  # "type I'll see you at Starbucks" is for somebody
        if named and (simple_name(named["s"]) in SITES or any(m.sure for m in shopping.mentions(named["s"]))):
            return None
    return found


# Apps whose names are everyday words. "Get rid of the music" isn't about the Music app, and "take me to my calendar" only means open it.
NOT_THE_APP = re.compile(r"(?:the |my |a |an |some )?(?:home|tips|books|news|texts?|music|tv|weather|word|numbers|pages|find my|console|passwords|chess|dictionary|journal|translate|the|my|app|and|on|to|it|a|in|up)", re.I)
OPEN_ONLY = re.compile(r"(?:the |my |a |an |some )?(?:notes|messages?|mail|calendar|reminders|photos|maps|stocks|clock|settings|contacts|preview|zoom|teams|slack|signal|cursor|shortcuts|terminal|calculator|stickies)", re.I)


NOT_MUSIC = re.compile(r"\b(?:mode|shift|disturb|air ?drop|blue ?tooth|wi-?fi|focus|speakers?|lights?|alarms?|timers?|voice|siri|captions?|subtitles?|hot ?spot|vpn|notifications?|sunday|monday|tuesday|wednesday|thursday|friday|saturday|shoes|makeup|calendar|clothes|nikes|jordans)\b", re.I)
AN_ARTIST = r"(?:(?-i:[A-Z])[\w.&'/\-]*|\d+|of|the|and|&|n')(?: (?:(?-i:[A-Z\d])[\w.&'\-]*|of|the|and|&|n')){0,4}"
SOME_ARTIST = re.compile(rf"^(?:(?:can you|could you|please|yo|hey|just|let's) )*(?:(?:put|throw|turn) on|bump|blast|crank(?: up)?|jam(?: out)?(?: to)?|queue(?: up)?|(?:start )?(?:playing|streaming)|start up) (?:me )?some (?P<x>{AN_ARTIST})(?: (?:for me|please|real quick|while i (?:study|work|drive|cook|clean|lift)|right quick))*$", re.I)
PUT_ON = re.compile(r"^(?:put|throw|turn|get)(?: me)? on (?P<x>\S.*)$|^(?:put|throw|turn|get)(?: me)? (?P<x2>\S.*?) on(?: for me| please)?$", re.I)
TO_PLAY = re.compile(r"\b(?:music|songs?|playlist|lo-?fi|jazz|rap|country|beats|mix|album|highlights|podcast|movie|trailer|episode|concert|interview|white noise|rain sounds|asmr|cartoons?)\b", re.I)


def some_artist(text):
    """"Put on some Morgan Wallen", "bump some Drake": on YouTube."""
    artist = SOME_ARTIST.match(text)
    if not artist or not re.search(r"(?-i:[A-Z])", artist["x"]) or NOT_MUSIC.search(artist["x"]) or opens(artist["x"]) or "/" not in artist["x"] and on_charts() and one_market(artist["x"]):
        return None
    return "url", search_site("youtube", artist["x"])


def put_on(text):
    """"Put on ESPN" opens it, and "put on some lofi" plays it on YouTube."""
    match = PUT_ON.match(text)
    wanted = tidy(match["x"] or match["x2"]) if match else ""
    if re.search(r"\b(?:and|then) (?:turn|play|put|mute|go|make|skip|pause|set|open|close|full|crank|scroll|click)\b", wanted, re.I):
        return None  # more than one step
    if not wanted or len(wanted.split()) > 10 or re.match(r"(?:(?:the )?(?:last|previous|next) |hold|mute|pause|repeat|loop|top|bottom|the (?:left|right|screen|table|desktop|calendar|list)|it|this|that|a|an|my|your|numbers|captions|subtitles)\b", wanted, re.I) or re.search(r"\b(?:on|in) (?:the|my|a) \w+$", wanted, re.I):
        return None
    there = opens(wanted)
    if there and not (there[0] == "app" and re.match(r"(?:turn|get)\b", text, re.I) and (NOT_THE_APP.fullmatch(wanted) or OPEN_ONLY.fullmatch(wanted))):
        return there
    wanted = re.sub(r"^(?:some|the|a little|a bit of)\s+", "", wanted, flags=re.I)
    where = re.match(rf"^(?P<q>.+?) on (?P<s>{SITE_NAMES})$", wanted, re.I)
    if where:
        return "url", search_site(where["s"].lower(), where["q"])
    named = re.match(r"(?:put|throw)\b", text, re.I) and re.fullmatch(rf"{AN_ARTIST}(?: (?:show|special|stream|live ?stream))?", wanted) and re.match(r"(?:The )?[A-Z]", wanted) and not NOT_MUSIC.search(wanted) and not one_market(wanted)  # "put on Morgan Wallen"
    return ("url", search_site("youtube", wanted)) if TO_PLAY.search(wanted) or named else None


def with_app_swapped(text):
    """"get rid of Spotify" -> ("get rid of appname", "Spotify"), trying the longest names first."""
    said = text.split()
    for size in range(min(3, len(said)), 0, -1):
        for start in range(len(said) - size + 1):
            name = " ".join(said[start : start + size]).strip(" ,.?!")
            app = app_named(name) if len(name) > 1 and not NOT_THE_APP.fullmatch(name) else None
            if app:
                return " ".join(said[:start] + ["appname"] + said[start + size :]), app, bool(OPEN_ONLY.fullmatch(name))
    return None, None, False


def own_words(text):
    """What you said without "Shannon, can you..." and "um"."""
    text = re.sub(r"[\s,]*\b(?:um+|uh+|erm*|hmm+)(?=[\s,.]|$)[,.]?", " ", text.replace("’", "'"), flags=re.I).strip(" ,.?!")
    return POLITE.sub("", BY_NAME.sub("", text)).strip(" ,.?!")


SORTING_OUT = re.compile(r"\b(?:clean|tidy|(?:re)?organi[sz]e|sort|straighten|declutter|group|arrange)\b.*\b(?:desktop|files?|downloads?|folders?|documents?|photos?|bookmarks?|inbox)\b", re.I)  # Claude can do that. Hiding the windows isn't it


A_SECOND_THING = re.compile(  # "mute it and minimize this" is two things, so half of it isn't what you meant
    r"(?<!go ahead )(?<!come on )\b(?:and|then) (?:then |also |please |just )*(?:open|close|shut|go|play|pause|turn|make|put|pull|show|search|scroll|zoom|minimi[sz]e|maximi[sz]e|hide|mute|unmute|skip|click|press|type|set|start|stop|take|copy|paste|refresh|reload|read|lock|quit|switch|bring|get|tell|ask|text|call|e-?mail"
    r"|remind|find|look|save|print|send|move|add|delete|undo|give|let|dim|crank|bump|raise|lower|write|summari[sz]e|explain|check)\b", re.I)


def understood(text, by_name=False, least=None):
    """What you most likely meant when no rule fits, worked out from how people put things: "crank this up a hair"."""
    global WORKING_IT_OUT
    if not CAN_CONTROL or WORKING_IT_OUT or not text or re.match(r"claude\b", text, re.I) or SORTING_OUT.search(text) or len(text.split()) > 8 and re.search(r"\b(?:and|then)\b", text, re.I) or A_SECOND_THING.search(re.sub(r"\s+and (?:(?:go|skip|move)(?: on)? to|play|give me|put on) (?:the )?next(?: (?:one|song|track|video))?$", "", text, flags=re.I)):
        return None  # a guess about a whole long sentence usually misses half of it
    import asking

    if asking.half(text):  # "set a timer" is missing how long. The nearest thing she knows is stopping one
        return None
    swapped, app, everyday = with_app_swapped(text)
    if app and not everyday and re.fullmatch(r"(?:i (?:need|want)|(?:let|get|give|show) me(?: (?:have|see|get|use))?) appname", swapped, re.I):
        return "app", app
    found = meaning.meant(swapped, controls.FRONT, by_name, max(least or 0, 0.9) if everyday else least, controls.TIMING) if app else None
    if not found or "appname" not in found[0] or everyday and (found[0] == "quit appname" or re.match(r"(?:show|let|give|read|tell|check)\b", text, re.I)):
        app, found = None, meaning.meant(text, controls.FRONT, by_name, least, controls.TIMING)
        if not found or "appname" in found[0]:
            return None
    if found[0] == "open appname":
        return "app", app
    WORKING_IT_OUT = True
    try:
        done = one(controls.with_details(found[0], text).replace("appname", app or ""))
    finally:
        WORKING_IT_OUT = False
    return None if done == ("desktop", None) and re.match(r"(?:move|put|save|copy|drag|send|drop|download)\b", own_words(text), re.I) else done  # "move this to my desktop" is about a file


WORKING_IT_OUT = False
BORROWS = rf"(?:(?:some|a|the)\s+)?(?:(?:closest|nearest) \w|{PICTURES}|{VIDEOS}|charts?|graphs?|news|directions|maps?|flights|hotels|restaurants|things to do|rental cars|car rentals)\b"  # "...and pictures of cats" uses the verb before it
JOIN = re.compile(r"(?P<strong>[\s,.;]+(?:and then|then|and after that|after that|and next|afterwards)\b[\s,]*)|[\s,]*\band\b(?! (?:a )?(?:half|quarter)\b)[\s,]*|[,;]\s+|\.\s+(?=[A-Z])", re.I)
PAGES = ("url", "urls")


ASK_CLAUDE = re.compile(r"^(?:(?:then|and|also)\s+)*(?:ask|tell|message|have|get|send(?: this| a message)? to) claude\b(?:'s chat)?[\s,:]*(?:to\s+|that\s+|for\s+)?(?P<q>\S.*)$", re.I)
OPENING = r"(?:(?:open|pull|bring|start|fire|boot|load|get|set)(?: me)? up|(?:open|launch|start|load|show|get|visit|check)(?: me)?|(?:go|head|hop|jump|switch|take me)(?: over)? to)"


HOW_FAR_BACK = (  # how far back you want to see, and the candles that fit it on one screen
    (r"(?:just |only )?today(?:'s)?(?: (?:session|action|move|candles))?|this morning|this afternoon|intraday|(?:the )?(?:last|past) (?:day|24 hours|few hours)", "5"),
    (r"this week|(?:the )?(?:last|past) week|(?:the )?(?:last|past) (?:few|couple(?: of)?|two|three|four|five|seven|[2-7]) days|(?:five|5)[\s-]days?", "30"),
    (r"this month|(?:the )?(?:last|past) month|(?:the )?(?:last|past) (?:few|couple(?: of)?|two|three|four|[2-4]) weeks|(?:the )?(?:last|past) (?:thirty|30) days", "60"),
    (r"this quarter|(?:the )?(?:last|past) quarter|quarter[\s-]to[\s-]date|(?:the )?(?:last|past) (?:few|couple(?: of)?|two|three|[23]) months|(?:the )?(?:last|past) (?:60|90|sixty|ninety) days", "240"),
    (r"this year|(?:the )?(?:last|past) year|year[\s-]to[\s-]date|y ?t ?d|(?:the )?(?:last|past) (?:four|five|six|seven|eight|nine|ten|eleven|twelve|[4-9]|1[0-2]|18|eighteen) months|(?:one|1|a)[\s-]year|(?:six|6|nine|9|twelve|12|eighteen|18)[\s-]months?|(?:the )?(?:last|past) (?:52|fifty[\s-]two) weeks", "D"),
    (r"(?:the )?(?:last|past) (?:few|couple(?: of)?|two|three|four|five|six|[2-6]) years|(?:two|three|four|five|six|[2-6])[\s-]years?|since (?:covid|the pandemic|20(?:19|2\d))", "W"),
    (r"(?:the )?(?:last|past) (?:seven|eight|nine|ten|fifteen|twenty|thirty|[7-9]|[1-9]\d) years|(?:the )?(?:last|past) decade|(?:seven|eight|nine|ten|fifteen|twenty|thirty|[7-9]|[1-9]\d)[\s-]years?|all[\s-]time(?: (?:chart|view|history))?|max(?:imum)? (?:chart|view|history|range)|(?:(?:the|its|their|all (?:of )?(?:the|its)) )?(?:whole|full|entire|complete|long[\s-]term) (?:history|picture|run|life)|since (?:(?:the|its|their) )?(?:ipo|inception|beginning|start)|since (?:it|they) (?:ipo'?d|went public|started trading)|(?:since|(?:all the way )?back (?:to|in)|in|from) (?:19\d\d|200\d|201[0-8])", "M"),
)
BACK_THAT_FAR = "|".join(f"(?:{words})" for words, _ in HOW_FAR_BACK)
A_VIEW = r"(?:charts?|graphs?|view|look|performance|returns?|history|candles|price action)"
OVER_THAT = re.compile(rf"^(?:(?:{OPENING}|give me|let me see|get me|what (?:does|do|did|has|have)|how(?:'s| has| have| did| is| are))(?: me)?(?: up)?\s+)(?:(?:the|a|an)\s+)?(?:(?P<t>{BACK_THAT_FAR})\s+{A_VIEW}\s+(?:of|for|on)\s+(?P<n>\S.{{0,40}}?)|(?P<n2>\S.{{0,40}}?)(?:'s|s')?(?: {A_VIEW})?(?: (?:look(?:s|ed)?(?: like)?|done?|doing|been doing|trad(?:e|ed|ing)))?\s+(?:(?:over|for|in|during|through|across|going back|from|back)\s+)?(?:the\s+)?(?P<t2>{BACK_THAT_FAR})(?: {A_VIEW})?)(?: (?:please|now|on tradingview))*$", re.I)
JUST_THAT = re.compile(rf"^(?:(?:okay|now|and|please|can you|let's)\s+)*(?:(?:(?:{OPENING}|give me|let me see|get me|make it|put it on|do|see)(?: me)?(?: it)?|(?:zoom|pull|go|scroll|back)(?: (?:it|the chart|this))?(?: (?:out|back|in|over|up))*|(?:switch|change|set|take|move)(?: (?:it|the chart|this))?(?: back)?)\s+)(?:(?:to|over|for|through|across)\s+)?(?:(?:the|a|an|just|only)\s+)*(?P<t>{BACK_THAT_FAR})(?: {A_VIEW})?(?: (?:please|now|again|instead|on (?:this|the) chart|for (?:this|it)))*$|^(?:the )?(?P<t2>{BACK_THAT_FAR}) {A_VIEW}$", re.I)


def fits_that(said):
    """The candles that show that much on one screen."""
    return next((frame for words, frame in HOW_FAR_BACK if re.fullmatch(words, said.strip(), re.I)), None)


TRADED = {"gold", "silver", "copper", "platinum", "palladium", "crude", "crude oil", "oil", "wti", "brent", "nat gas", "natural gas", "bitcoin", "ethereum", "btc", "eth", "solana", "wheat", "corn", "soybeans", "dollar", "euro", "yen", "bonds", "vix", "dow", "dow jones", "nasdaq", "s&p", "s&p 500", "russell", "russell 2000", "es", "nq", "gc", "cl", "mnq", "mes", "mcl", "mgc", "spy", "qqq", "iwm", "dia"}


def how_far_back(text):
    """"Show me Nvidia over the last five years", "pull up the one year chart", "zoom out to five years": bigger candles, so that much fits."""
    match = OVER_THAT.match(text)
    if match:
        name, back = (match["n"] or match["n2"]), (match["t"] or match["t2"])
        symbol = LAST.get("symbol") if on_charts() and re.fullmatch(r"(?:it|this|that)(?: (?:one|stock|chart))?", name, re.I) else one_market(name)
        spoken_for = re.match(r"how|what", text, re.I) and (not on_charts() or controls.CLAUDE_APP.search(controls.FRONT["app"]))  # a question is for Claude, unless you're looking at a chart
        if symbol and not spoken_for and not re.search(r"\bnews|earnings|headlines|results|report\b", name, re.I):
            return open_charts([symbol], fits_that(back))
    match = on_charts() and LAST.get("symbol") and not controls.CLAUDE_APP.search(controls.FRONT["app"]) and JUST_THAT.match(text)
    if not match:
        return None
    back = (match["t"] or match["t2"]).strip()
    if re.fullmatch(r"(?:one|1|two|2|three|3|five|5|seven|7|ten|10|twenty|20|thirty|30)[\s-]years?", back, re.I) and not re.search(r"\b(?:zoom|back|last|past|make|put|over|out)\b", text, re.I) and (re.fullmatch(r"(?:two|2|ten|10|thirty|30)[\s-]years?", back, re.I) or not re.search(rf"\b{A_VIEW}\b", text, re.I)):
        return None  # "the ten year" is the Treasury
    return open_charts([LAST["symbol"]], fits_that(back))


SEVERAL = re.compile(rf"^(?P<verb>{OPENING})\s+(?P<names>\S.*)$", re.I)


ABOUT_THE_CHART = re.compile(r"^(?:tell me|explain|analy[sz]e|break (?:it|that|this) down|describe|what do you (?:think|see)|what's your (?:take|read)|give me (?:your|a|an) (?:take|thoughts?|opinion|read|analysis|breakdown)|(?:see|check|let me know|find out) (?:if|whether|what)|does it|is it|how does it look)\b", re.I)


def question_for_claude(asked, before):
    """("claude", question), or ("ask about", question) when it's about the page that was just opened, so a picture goes along."""
    question = re.sub(r"^(?=(?:if|whether)\b)", "Tell me ", asked.strip(), flags=re.I)
    question = question[:1].upper() + question[1:]
    about_it = before[0] in (*PAGES, "click", "tab") and re.search(r"\b(?:it|this|that|these|those|the (?:chart|page|article|video|graph))\b|^(?:tell me what you (?:think|see)|what do you (?:think|see)|what's your|give me)\b", question, re.I) or str(before[1]).startswith(CHART_PAGE) and re.search(r"\b(?:you see|bullish|bearish|trend\w*|pattern|setup|support|resistance|levels?|break ?outs?|double (?:top|bottom)|head and shoulders|overbought|oversold|reversal|entry)\b", question, re.I)
    return ("ask about" if about_it else "claude"), question


def opens(name, app_first=True):
    """What an exact name opens: a site, an app, a folder or a store. None if it isn't one of those."""
    plain = simple_name(name)
    if not plain or len(plain) < 2:
        return None
    app = app_named(name)
    if app and (app_first or plain not in SITES or plain in APPS):
        return "app", app
    if plain in SITES:
        return "url", SITES[plain]
    if plain in FOLDERS:
        return "folder", FOLDERS[plain]
    known = shopping.KNOWN.get(shopping.squeeze(plain))
    page = shopping.site(name, True) if known and (known[2] or name[:1].isupper()) else None
    return ("url", page) if page else None


def chart_by_name(name):
    """("url", a chart) for "a chart of Nvidia", "MNQ" or "Palantir" in a list of things to open."""
    chart = re.fullmatch(r"(?:(?:a|an|the|my) )?(?:chart|graph) (?:of|for) (?:the )?(?P<n>.+)|(?:the |my )?(?P<n2>.+?)(?:'s)? (?:chart|graph)", name, re.I)
    called = chart and (chart["n"] or chart["n2"]) or name
    symbol = one_market(called) if chart or called[:1].isupper() and len(called.split()) <= 3 else None
    return ("url", chart_url(symbol, None)) if symbol and (chart or called.isupper() or stocks.shares(symbol)) else None


def a_page(name):
    """True for YouTube, Gmail, ESPN and Slack, which belong to a company with another name: "a chart of Nvidia and YouTube" is a chart and a page. Not for Tesla, Google, or Taco Bell."""
    symbol, plain = one_market(name), simple_name(name)
    if not symbol:
        return True
    company, in_one = norm(companies.name_of(symbol) or "").split(), plain.replace(" ", "")
    its_own = plain in SYMBOLS and plain != "instagram" or in_one == "fanduel" or in_one.upper() == symbol.split(":")[-1] or company and (set(plain.split()) <= set(company) or in_one.startswith(company[0]) or "".join(company).startswith(in_one))
    return (plain in SITES or plain in APPS) and not its_own and not shopping.KNOWN.get(shopping.squeeze(plain))


def ran_on(name, app_first):
    """["TradingView", "Gmail"] for "TradingView Gmail". None when it's one name, or something else."""
    said = name.split()
    if not 2 <= len(said) <= 6 or opens(name, app_first) or simple_name(name) in SITES or app_named(name):
        return None
    for cut in range(len(said) - 1, 0, -1):
        first, rest = " ".join(said[:cut]), " ".join(said[cut:])
        if all(simple_name(each) in SITES or app_named(each) or simple_name(each) == "tradingview" for each in (first,)):
            if simple_name(rest) in SITES or app_named(rest) or simple_name(rest) == "tradingview":
                return [first, rest]
            more = ran_on(rest, app_first)
            if more:
                return [first, *more]
    return None


def several(text):
    """"Open TradingView, Gmail and Notes" -> each of them, when every name is one Shannon knows."""
    charts = wording.first(tidy(POLITE.sub("", BY_NAME.sub("", text)))) if CAN_CONTROL and len(text.split()) < 14 and re.search(r"\b(?:and|,)", text) else None
    if charts and charts[0] == "do" and charts[1][0] == "urls":
        return charts[1]  # "pull up Tesla and Apple" is two charts
    text = tidy(POLITE.sub("", BY_NAME.sub("", text)))
    if re.search(r"\bside by side$", text, re.I):
        return None  # wording.py has the two of them in windows
    match = SEVERAL.match(text)
    if not match or re.match(r"claude\b", own_words(text), re.I) or opens(match["names"]):  # "go to Barnes and Noble" is one place
        return None
    if re.match(r"(?:(?:some|the|my|two|three|\d) )?charts\b(?!(?<=my charts)(?:,| and| then| plus))", match["names"], re.I):
        return None  # "charts of Apple and Tesla"
    charts = compared(text, bool(controls.CLAUDE_APP.search(controls.FRONT["app"])))
    if charts:  # "pull up Apple and Nvidia"
        return charts
    said = [re.sub(r"^(?:(?:also|then|both)\s+)+", "", name.strip(), flags=re.I) for name in re.split(r"\s*,\s*(?:and\s+)?(?:then\s+)?|\s+(?:and then|and also|and|then|plus|&)\s+", match["names"], flags=re.I)]
    names = [re.sub(rf"^{OPENING}\s+", "", name, flags=re.I) for name in said]
    verbs = {name for name, before in zip(names, said) if name != before}  # the ones with an "open" or a "go to" of their own
    switched = {name for name, before in zip(names, said) if re.match(r"(?:switch|change|flip|swap)\b", before, re.I)}
    if len(names) > 1 and not verbs and re.search(r"(?<!['’]s) (?:stocks?|shares|charts?|graphs?)$", names[-1], re.I) and not re.match(r"(?:the|my|an?)\b", names[-1], re.I) and not any(a_page(name) for name in names[:-1]):
        return None  # "Nike and Adidas stock" is two charts
    found, at, app_first, charting = [], 0, bool(re.match(r"(?:open|launch|start|fire|boot|load|get|set)", text.lower())), False
    if len(names) > 1:  # "TradingView Gmail and Google Calendar", without its comma
        names = [part for name in names for part in (ran_on(name, app_first) or (None if opens(name, app_first) else two_markets(name)) or [name])]
    while at < len(names):
        pair = opens(" and ".join(names[at : at + 2]), app_first) if at + 1 < len(names) else None  # "Target and Barnes and Noble"
        name = " and ".join(names[at : at + 2]) if pair else names[at]
        a_chart = re.match(r"(?:(?:an?|the|my) )?(?:chart|graph)s? (?:of|for) |.+ (?:chart|graph)$", name, re.I)
        charting = name not in verbs and (charting or bool(a_chart))
        on_there = ("url", CHART_PAGE) in found and simple_name(name) not in SITES  # Tesla, in "open TradingView and Tesla". Amazon is somewhere else to go
        if found and norm(name) in SYMBOLS:  # "pull up Nvidia and then Tesla", "go to TradingView and switch to Apple"
            on_there = on_there or name not in verbs and all(str(step[1]).startswith(CHART_PAGE + "?") for step in found) or name in switched and str(found[-1][1]).startswith(CHART_PAGE)
        symbol = (charting or on_there) and not a_chart and not re.match(r"(?:an?|the|my) ", name, re.I) and not a_page(name) and one_market(name)  # and in "a chart of Nvidia and Tesla"
        one_of_them = symbol and ("url", chart_url(symbol, None)) or pair or opens(names[at], app_first) or len(names) > 1 and chart_by_name(names[at])
        if not one_of_them and (found or names[at].lower() == "my charts") and re.match(r"my \w", names[at], re.I):  # "...and my sales dashboard"
            one_of_them = one(f"open {names[at]}") or something_of_yours(f"open {names[at]}")
        if not one_of_them:
            return None
        found.append(one_of_them)
        at += 2 if pair else 1
    if any(str(step[1]).startswith(CHART_PAGE + "?") for step in found):  # the chart is on TradingView
        found = [step for step in found if step != ("url", CHART_PAGE)]
    if any(step[0] == "url" for step in found):  # "open Safari and go to YouTube"
        found = [step for step in found if step != ("app", "Safari")]
    if len(found) == 1:
        return found[0]
    charts = [step[1] for step in found if str(step[1]).startswith(CHART_PAGE)]
    if len(charts) == len(found):
        return ("two windows" if on_charts() and len(charts) == 2 else "urls", charts) if len(set(charts)) == len(charts) <= 6 else None
    if not 2 <= len(found) <= 6 or len({str(one) for one in found}) < len(found):
        return None
    together = [("urls", charts) if step[1] in charts[:1] else step for step in found if step[1] not in charts[1:]] if len(charts) > 1 else found
    return "steps", together


AND_NOW = re.compile(r"(?:then )?(?:(?:set|start) (?:a|an|another|the|my) (?:[\w\-]+ ){0,4}?(?:timer|alarm)|pull up|open (?:my |the )?(?!garage|door|windows?|mail|letter|box|present|package|store|shop|gate)|play |pause|mute|go to (?:youtube|google|gmail|tradingview|amazon))\b", re.I)  # after a reminder, these are for now


def each_on_its_own(text):
    """"A daily chart of Nvidia and a five minute of Tesla", "Nvidia on the daily and Tesla on the five minute"."""
    match = re.match(rf"^(?:{OPENING}|{stocks.SHOW}|chart|{LOOKING})\s+(?P<r>.+)$", tidy(POLITE.sub("", BY_NAME.sub("", text))), re.I) if len(FRAME.findall(text)) > 1 else None
    each = []
    for part in re.split(r",? and (?:then |also )?|, ", match["r"]) if match else []:
        name, frame = company_name(re.sub(r" (?:on|with|at) (?:the |an? )?(?=\S+(?: \S+)?$)", " ", part) if FRAME.search(part) and part.rstrip().endswith(FRAME.search(part)[0]) else part)
        symbol = frame and one_market(name)
        if not symbol:
            return None
        each.append((symbol, frame))
    return ("urls", [chart_url(symbol, frame) for symbol, frame in each[:4]]) if len({frame for _, frame in each}) > 1 else None


THE_FRAME = rf"(?:(?:the|an?) )?(?:{A_FRAME}|{SHORT_FRAME})"
SOME_FRAMES = rf"(?:both )?{THE_FRAME}(?:(?:, and |,? and |, ){THE_FRAME})+(?: (?:charts?|graphs?|candles?|time ?frames?|views?))?"
ON_SOME_FRAMES = re.compile(rf"^(?:(?:{OPENING}|{stocks.SHOW}|{LOOKING}|(?:go|run|cycle|flip) through)\s+)?(?:(?P<fs>{SOME_FRAMES})(?: (?:of|on|for) (?P<n>\S.{{0,40}}))?|(?P<n2>\S.{{0,40}}?)(?: (?:charts?|graphs?))?,? on (?P<fs2>{SOME_FRAMES}))$", re.I)


def on_each_frame(text):
    """"The daily and the five minute on MNQ", "Tesla on the 5, the 15 and the hourly": the same market more than once. With a chart in front you needn't say which."""
    plain = tidy(POLITE.sub("", BY_NAME.sub("", text)))
    together = re.search(r",? (?:all )?(?:at once|at the same time|together|side by side|up at once)$", plain, re.I)
    match = ON_SOME_FRAMES.match(plain[: together.start()] if together else plain)
    if not match:
        return None
    called = match["n"] or match["n2"]
    called = None if called and re.fullmatch(r"(?:(?:pull|bring|put|open|show)(?: me)? )?(?:this|it|that)(?: (?:one|chart|stock))?(?: up)?", called, re.I) else called
    together = together or len(re.findall(r"\bthe [\d\w]+\b", match["fs"] or match["fs2"] or "", re.I)) > 2  # "give me the 1, the 5 and the 15"
    symbol = one_market(company_name(called)[0]) if called else stocks.in_front(controls.FRONT)
    said = [(FRAME.search(part), re.search(rf"\b{SHORT_FRAME}\b", part, re.I)) for part in re.split(r",? and |, ", match["fs"] or match["fs2"])]
    frames = [interval(whole) if whole else str(int(controls.number(short[0].replace("-", " ")))) for whole, short in said]
    return ("urls", [chart_url(symbol, frame) for frame in dict.fromkeys(frames)][:4]) if symbol and len(set(frames)) > 1 and (called or together or any(whole for whole, _ in said)) else None


def chart_and_more(text):
    """"Pull up a chart of Tesla and the news on it", "...and its earnings", "...and show me the option chain": the chart, and that page for the same stock."""
    text = tidy(POLITE.sub("", BY_NAME.sub("", text)))
    if len(text.split()) > 20:
        return None
    for join in re.finditer(r"(?:,? and(?: then| also)?|,? then|, | along with| plus| with) (?=\S)", text):
        left, right = text[: join.start()], re.sub(rf"^(?:(?:also|then|please) )*(?:(?:{stocks.SHOW}|search(?: for| up)?|look (?:up|for|at)|google|find)(?: me)? )?", "", text[join.end() :], flags=re.I)
        if stocks.and_its(f"and {right}", {"page": CHART_PAGE + "?symbol=NVDA"}):  # the news, earnings, options: something a stock has
            chart = one(left)
            page = chart and chart[0] == "url" and str(chart[1]).startswith(CHART_PAGE + "?") and stocks.and_its(f"and {right}", {"page": chart[1]})
            return ("steps", [chart, page]) if page else None
    return None


def something_of_yours(part):
    """One step that's a thing you probably have open: "...and open my practice test"."""
    return ("open mine", part) if CAN_SWITCH and re.search(r"\bmy\b", part, re.I) and not JOIN.search(part) and maybe_open(part) else None


ONE_MORE_CHART = re.compile(r"(?:(?:then|also|now|next|and) )*(?P<to>(?:switch|change|flip|swap|move)(?: it| that| this| over)* to )?(?:the )?(?P<n>\S+(?: \S+){0,3})", re.I)


def after_a_chart(said, page):
    """"Pull up Nvidia and then Tesla", "go to TradingView and switch to Apple": right after a chart, a name is a chart too, and not its website."""
    match = ONE_MORE_CHART.fullmatch(said.strip(" ,.?!")) if str(page).startswith(CHART_PAGE) else None
    return f"pull up a chart of {match['n']}" if match and norm(match["n"]) in SYMBOLS and (match["to"] or "symbol=" in page) else said


ONE_MORE_VERB = re.compile(r"(?<=[\w'%]) (?=(?:turn (?:on|off|up|down|it|the|my)|open(?: up)?|pull up|play|put on|set (?:a|an|my)|go to|close|start (?:a|my)|mute|pause|unmute|look up|search|bring up|show me|lock|dim)\b)")
NOT_A_START = re.compile(r"\b(?:and|then|to|can|could|you|please|i|we|they|he|she|don't|not|never|or|how|when|if|just|only|go|ahead|also|the|a|an|my|your|his|her|let's|should|would|will|wanna|gonna|me|that|this|it'll|did|do|does|who|which|now|for|of|in|on|with|like|called|named|about|by|says|saying|is|are|was)$", re.I)


def ran_together(text):
    """"Turn down the volume turn on dark mode and play some jazz": what a few things in a row come to when they're heard without their commas. None unless she knows each of them."""
    found, last = [], 0
    for gap in ONE_MORE_VERB.finditer(text):
        before = text[last : gap.start()]
        if len(before.split()) > 1 and not NOT_A_START.search(before) and not re.search(r"[,.;!?]\s*$", before):
            found.append(gap.start())
            last = gap.end()
    if not found or len(text.split()) > 30 or WORD_FOR_WORD.match(own_words(text)):
        return None
    pieces = [text[a:b].strip() for a, b in zip([0, *found], [*found, len(text)])]
    for at, piece in enumerate(pieces):
        sure = one(piece) or steps(piece)
        if not sure or sure[0] in ("refuse", "look", "claude", "note", "type", "text", "reminder") and at < len(pieces) - 1 or str(sure[1]).startswith("https://www.google.com/search?"):
            return None
    return steps(", ".join(pieces))


A_NEW_VERB = re.compile(  # where the next thing to do starts, when there's no comma: "AMD switch it to the weekly". Small letters, because it's the middle of a sentence
    r"(?<=[\w'%$]) (?=(?:turn (?:on|off|up|down|it|the|my)|open (?:up|my|the|it|that|a|[A-Z]\w+)|pull up|play (?:the|some|it|my|that|[A-Z]\w+)|put (?:on|it|this|that|the)|set (?:a|an|my|the|it)|go (?:to|back|full screen|forward|down|up|into)|close (?:it|this|that|the|my|[A-Z]\w+)"
    r"|start (?:a|my|the|it)|mute|unmute|pause|look up|search (?:for|up|[A-Z]\w+)|bring up|show me|lock (?:it|my|the)|dim|scroll (?:down|up|to)|skip (?:it|this|ahead|forward|back|the|to)|(?:sort|filter) (?:it|them|by|these|those)|click (?:on|the)|(?:hit|press) (?:enter|return|play|pause|the)|type (?!of\b)\w+"
    r"|take a (?:screen ?shot|picture)|screenshot (?:it|this|that|the)|switch (?:it|to|back|over|the)|make it|full ?screen (?:it|this)|minimize (?:it|this)|(?:slow|speed) (?:it|this|that)|subscribe|like (?:it|this)|kill the|(?:center|bold|copy|save|read|move|refresh|share|print) (?:it|this|that|them|me)|zoom (?:in|out)|add (?:it|the|this)|call [A-Z]\w+|text [A-Z]\w+"
    r"|remind me|find (?:me|the|it)|pick the|tell me|loop (?:it|this|that)|crank (?:it|the)|bump (?:it|the)|lower (?:it|the)|raise (?:it|the))\b)")
ENDS_A_PART = re.compile(  # "mute this", "zoom in": done, so what comes after it is the next thing
    r"(?:^(?:screen ?shot|full ?screen|mute|pause|minimize|maximize) (?:this|that|it)|\b(?:mute|like|pause|play|close|save|copy|skip|stop|share|minimize|hide|shuffle|repeat|center|bold|underline|screenshot|enlarge|refresh|print|archive|unmute|pin|star) (?:this|that|it)|\bzoom (?:in|out)|\b(?:turn|bump|crank|bring) (?:\w+ ){1,3}(?:on|up|down))$", re.I)
NEW_SENTENCE = re.compile(r"\.\s+(?P<w>[A-Z][^\s.]*)")
IT_DEPENDS = re.compile(r"\b(?:if|unless|when|whenever|once|until|in case|because|so that|while)\b", re.I)


ONE_OF_A_LIST = re.compile(r"\b(?:of|for|about|on|open|click) the (?:first|second|third|fourth|last|next) (?:one|two|three)\b|^(?:the )?(?:first|second|third|fourth|fifth|sixth|last) (?:one|video)$", re.I)
ONLY_A_PRONOUN = re.compile(r"(?:the |this |that |next )?(?:one|ones|it|that|this|them|those|these|thing)", re.I)
ONLY_ONE_OF_THEM = re.compile(r"(?:the )?(?:first|second|third|fourth|fifth|sixth|last) (?:one|video)", re.I)
AS_DICTATED = {"note", "type", "reminder", "text", "list", "event", "fill", "email to", "claude", "ask about", "later", "every", "price watch", "timer"}


TWO_QUESTIONS = re.compile(r"(?P<a>(?:who|what|how|when|where|is|does|did|which|what's|who's|how's|are|do)\b.{3,60}?)(?:,? and|,) (?P<b>(?:who|what|how|when|where|is|does|did|which|what's|who's|how's|are|do)\b.{3,60})", re.I)


def two_questions(raw, by_name):
    """"Who made this and how many views does it have": both, about what's up. None unless she can answer each of them off the page."""
    both = TWO_QUESTIONS.fullmatch(raw.strip())
    answers = [facts.on(both[each], by_name) or spots.on(both[each], by_name) for each in "ab"] if both else [None]
    return ("steps", [answers[0], *spots.after_that(answers[:1], answers[1:], both["b"])]) if all(answer and answer[0] in ("fact", "spot") for answer in answers) else None


def only_one_half(said, action):
    """Both steps, when what she'd do is only one half of the sentence and the other half means something too: "turn the speed down and the volume up", and only the volume would change. None otherwise."""
    if not action or action[0] in ("steps", *AS_DICTATED, "look", "refuse", "leave it", "answer", "urls") or IT_DEPENDS.search(said):
        return None
    for join in JOIN.finditer(said):
        left, right = said[: join.start()].strip(" ,."), said[join.end():].strip(" ,.?!")
        if len(left.split()) < 2 or len(right.split()) < 2 or re.fullmatch(r"(?:(?:and|then) )*(?:play|open|watch|pull up|show me|read|start|run|do) (?:it|that|this|them)(?: up)?(?: (?:for me|please|now))*", right, re.I):
            continue
        halves = one(left), one(right)
        if ("app", "Maps") in halves and any("/maps/" in str(half) for half in halves):
            return None  # "go to maps and get directions" is the directions
        if all(halves) and halves[0][0] != halves[1][0] and action in halves and not any(half[0] in ("look", "claude", "ask about", "refuse", "steps", "help", "call") for half in halves) and not all(half[0] in (*PAGES, "tab") for half in halves):
            return "steps", list(halves)
    return None


def taken_in(said, action):
    """Where a second thing to do got taken for more words of the first: "title it ideas and then start a list". None when nothing was. In what you dictate, a plain "and" is yours."""
    steps_of_it = action[1] if action and action[0] == "steps" else [action] if action else []
    done = " | ".join(" ".join(norm(unquote_plus(part)).split()) for step in steps_of_it for part in all_words(step))
    dictated = any(step[0] in AS_DICTATED for step in steps_of_it)
    for join in JOIN.finditer(said):
        right = said[join.end():]
        start = " ".join(norm(right).split()[:2])
        if start and f" {start} " in f" {done} " and A_NEW_VERB.match(f"x {right}", 1) and (join["strong"] or not dictated) and not A_WAY_TO.search(said[: join.start()]):
            return join
    return None


A_LIST_OF = re.compile(r"(?:(?:can you|please|okay|ok|so|and)[\s,]+)*(?:make|start|create|give me|write)\b.{0,60}?\blist\b", re.I)


def in_one_breath(text, action):
    """What a few things in a row come to when the microphone left the commas out, or wrote a period after each: "pull up AMD switch it to the weekly and screenshot it". action: what it came to as written, and that's what it stays unless one thing was taken for part of another, or got lost."""
    said = own_words(text)
    count = len(said.split())
    typing = re.match(r"type\b", said, re.I)
    if not 4 <= count <= 34 or IT_DEPENDS.search(said) or not (typing or STARTS_LIKE_ONE.match(said) or A_NEW_THING.match(said) or re.match(r"(?:bump|crank|kill|subscribe|minimize|maximize|enlarge|slow|speed|print|share|screen ?shot|full ?screen)\b", said, re.I)):
        return action
    if WORD_FOR_WORD.match(said) and not typing:
        return action
    a_list = wording.first(tidy(POLITE.sub("", said))) if A_LIST_OF.match(said) else None
    if a_list and a_list[0] == "do" and a_list[1][0] == "list":  # "make a to do list: call Keith, email Katie" is one list, and nobody gets an email
        return a_list[1]
    stops = [] if typing else [stop for stop in NEW_SENTENCE.finditer(said) if len(said[: stop.start()].split(". ")[-1].split()) <= 12]
    breaks, last = [], 0
    for gap in A_NEW_VERB.finditer(said):
        before = said[last : gap.start()]
        if typing and not re.match(r" (?:hit|press) (?:enter|return)\b", said[gap.start():]):
            continue
        if (len(before.split()) > 1 or gap.start() == 0) and (ENDS_A_PART.search(before) or not NOT_A_START.search(before)) and not re.search(r"[,.;!?]\s*$", before):
            breaks.append(gap.start())
            last = gap.end()
    join = taken_in(said, action) if action and not breaks and not WORD_FOR_WORD.match(said) else None
    if join:
        left, right = said[: join.start()].strip(" ,."), said[join.end():].strip(" ,.")
        first = parse_it(left)
        second = first and (one(right) or once_its_up(right, (pages_of(first[1][-1] if first[0] == "steps" else first) or [None])[-1]))
        second = ("read", "page") if second == ("read", "selection") and first[0] in ("click", "url", "tab") else second
        return ("steps", [*(first[1] if first[0] == "steps" else [first]), *(second[1] if second[0] == "steps" else [second])]) if second and second[0] not in ("claude", "ask about", "look", "refuse") else None
    if not breaks and not stops:
        return only_one_half(said, action) or action
    words = [part for step in (action[1] if action and action[0] == "steps" else [action] if action else []) for part in all_words(step)]
    done = " | ".join(" ".join(norm(unquote_plus(part)).split()) for part in words)
    starts = [" ".join(norm(said[at:]).split()[:2]) for at in [*breaks, *(stop.start("w") for stop in stops)]]
    swallowed = any(f" {start} " in f" {done} " for start in starts)
    parts = len(breaks) + len(stops) + len(JOIN.findall(NEW_SENTENCE.sub(" ", said))) + 1
    if action and not swallowed and (action[0] == "steps" and len(action[1]) or 1) >= min(parts, 3) or action and not swallowed and not breaks and action[0] != "url":
        return action
    better = said
    for stop in reversed(stops):
        word = stop["w"]
        small = word[:1].lower() + word[1:] if norm(word) in lessons.PLAIN_WORDS or A_NEW_THING.match(word) or norm(word) in ("something", "title", "the") else word
        better = better[: stop.start()] + ", " + small + better[stop.end():]
    added = 0
    for at in breaks:  # the stops above kept every length the same but for a small letter
        better = better[: at + added] + "," + better[at + added:]
        added += 1
    LEFT_OUT.clear()
    found = parse_it(better)
    again = " | ".join(" ".join(norm(unquote_plus(part)).split()) for step in (found[1] if found and found[0] == "steps" else [found] if found else []) for part in all_words(step))
    if found and not any(f" {start} " in f" {again} " for start in starts):
        return action if action and not breaks and not swallowed and found[0] == action[0] else found  # "a movie in Flint, Michigan. After 8": one thing either way
    return None if swallowed and breaks else action


IN_ITS_OWN_WORDS = {"in app", "key", "volume", "media", "window", "system", "browser", "brightness", "brightness to", "screenshot", "scroll", "aware", "answer", "settings", "refuse", "say", "look", "claude", "ask about", "this one", "teach me"}


def all_words(step):
    """Every piece of text in a step, however deep. Only for what takes your words as they are: "full screen" in a video's own control is no name."""
    if isinstance(step, tuple) and len(step) == 2 and (step[0] in IN_ITS_OWN_WORDS or step[0] == "video" and step[1][:1] != ("part",)):
        return []
    if isinstance(step, str):
        return [step]
    return [word for part in step for word in all_words(part)] if isinstance(step, (list, tuple)) else []


ABOUT_IT = re.compile(  # what comes next is about what the step before it brought up
    r"\b(?:it|this|that|them|these|those|ones?|first|second|third|last|best|closest|nearest|cheapest|next|top|newest|highest|lowest|results?|here|there|directions|the same)\b"
    r"|^(?:(?:and|then|also|but|just|only)\s+)*(?:only|just|sort|under|over|below|above|with|from|in|near|images?|pictures|the news|news|prime|cheaper|reviews?|posts?|look for|search for|call|read)\b", re.I)
ONE_OF_THESE = re.compile(r"\b(?:ones?|first|second|third|fourth|fifth|last|cheapest|best|closest|top|result|link)\b", re.I)
ONE_OF_THOSE = re.compile(
    r"(?:(?:and|then|now|ok|okay)[\s,]+)*(?:(?:go|switch|jump|flip|take me|bring me|get me|head|come)(?: back| over)*(?: to)?|back to|show me|put me on|bring up|pull up)(?: me)? the (?P<n>first|second|third|fourth|fifth|sixth|last|1st|2nd|3rd|4th|5th)"
    r" (?:one|tab|chart|page|site)(?: (?:again|now|please|you opened|i opened|back up))*", re.I)
BACK_HERE = re.compile(r"(?:(?:and|then)[\s,]+)*(?:(?:go|come|switch|get|bring me|take me|jump) back(?: to)?|back to|return to) (?:this|here|(?:this|the) (?:one|page|tab|article|site|story|video|chart)|where i (?:am|was)|what i'm (?:on|reading|looking at))(?: (?:again|after|when (?:you're|that's) done))*", re.I)
TEXT_WITH_WORDS = re.compile(r"(?:then )?(?:(?i:text|message|tell|let|shoot))\s+(?:my \w+|[A-Z][\w']+|mom|dad)(?i: a (?:text|message))?(?i: (?:know|that|saying|i'm|i'll|i am|i will|we're|we'll|happy|good|thanks|sorry|hey|hi))\b")
ENDS_WITH_A_TIME = re.compile(
    r"\b(?:(?:at|by|around|before|after|until) )?(?:tomorrow|tonight|today|noon|midnight|morning|afternoon|evening|night|o'?clock|[ap]\.?m\.?|(?:mon|tues|wednes|thurs|fri|satur|sun)day|weekend|week|month|later|minutes?|hours?|(?:at|by|around) \d{1,2}(?::\d\d)?|(?:at|by|around) (?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)(?: thirty| fifteen)?)[\s.]*$", re.I)
A_REMINDER_FOR_IT = re.compile(r"(?P<a>(?:then |also )*(?:set|make|give me|add|create|put)(?: me)? (?:a|another) (?:reminder|alarm)|(?:then |also )*remind me)(?: (?:for|about|to do|of) (?:it|that|this))?(?P<b>(?: .*)?)", re.I)


def pages_of(step):
    """The pages a step opens."""
    return [step[1]] if step[0] == "url" else list(step[1]) if step[0] in ("urls", "two windows") else [step[1][2]] if step[0] == "tab" and step[1][0] == "find" and step[1][2] else []


def its_tab(page):
    """Going back to a page that was just opened, by what its tab is called or its address."""
    symbol = parse_qs(urlparse(page).query).get("symbol", [""])[0] if page.startswith(CHART_PAGE) else ""
    name = re.sub(r"\d!$", "", symbol.split(":")[-1])
    return "tab", ("find", [name, f"symbol={quote(symbol)}"] if name else [urlparse(page).netloc.replace("www.", "")], page)


HOW_LONG_IT_TAKES = re.compile(r"(?:(?:and|then)[\s,]+)*(?:(?:tell|show|let) me (?:know )?)?(?:how (?:long|far)(?: (?:away|of a (?:drive|walk)))?(?: (?:is|will|does|would|it|that|it'll|it's|that's|going|to|take|takes|be|gonna|the|drive|walk|ride|there|get))*|(?:what's |what is |with )?(?:the |my )?(?:eta|drive time|travel time))(?: please)?", re.I)
ITS_NEW_TAB = re.compile(r"(?:(?:and|then)[\s,]+)*(?:go|switch|jump|flip|take me|bring me)(?: over)?(?: to)? (?:it|that(?: (?:one|tab))?|the new (?:one|tab)|there)", re.I)  # a new tab opens in front of you anyway
SAME_FRAME = re.compile(r"(?:(?:and|then)[\s,]+)*(?:do |make it |put it on )?the same(?: (?:thing|time ?frame))?(?: (?:there|with (?:it|that)|for (?:it|that)|to (?:it|that)|on (?:it|that)|too|again))*", re.I)
THAT_TIME = re.compile(r"\bthat (?P<p>morning|afternoon|evening|night)\b", re.I)
ITS_DAY = re.compile(r"\b(?:(?P<n>next) )?(?P<d>(?:mon|tues|wednes|thurs|fri|satur|sun)day|tomorrow)\b", re.I)
PRESS_ENTER = re.compile(r"(?:and |then )*(?:press|hit) (?:enter|return)(?: (?P<n>twice|two times|three times))?|send it", re.I)
BACK_TO_ONE = re.compile(r"(?:(?:and|then)[\s,]+)*(?:(?:go|come|switch|jump|flip) )?back to (?:the )?(?P<n>\S.{1,30}?)(?:'s)?(?: (?:chart|one|tab))?", re.I)
OFFICIAL_SITE = re.compile(r"(?:(?:and|then)[\s,]+)*(?:open|go to|click(?: on)?|pull up|take me to|show me|visit)(?: up)? (?:the|their|its|his|her) official (?:web ?site|site|page|one|link)", re.I)
CALL_IT = re.compile(r"(?:(?:and|then)[\s,]+)*(?:call|ring|dial|phone) (?:it|them|that(?: number)?|the number)(?: (?:for me|please|up))*", re.I)
GET_THERE = re.compile(r"(?:(?:and|then)[\s,]+)*(?:(?:get|give|show|pull up|open|bring up)(?: me)?(?: the)? directions(?: (?:to|for) (?:it|there|that one))?|take me there|navigate (?:there|to it)|start (?:the )?directions|directions(?: (?:there|to it))?)(?: (?:please|for me))*", re.I)
INTO_THE_CART = re.compile(r"(?:(?:and|then)[\s,]+)*(?:add|put|throw|drop|stick) (?:it|that|this|one|that one|one of them|this one) (?:to|in|into) (?:my |the )?(?:shopping )?(?:cart|basket|bag)(?: (?:for me|please))*", re.I)
CHECK_THERE = re.compile(rf"^(?:(?:then|also)[\s,]+)*(?:check|try|look (?:on|at|in)|see|search|do|compare it (?:to|with)) (?:if )?(?P<s>(?:{ANY_SITE}))(?:'s)?(?: (?:has|for|and look for|and search for|to see if they have))+ (?:the same(?: (?:thing|one|exact thing))?|it|that|one|them|this)[\s.?!]*$", re.I)
NTH_OF_THEM = {word: at for at, words_for in enumerate((("first", "1st"), ("second", "2nd"), ("third", "3rd"), ("fourth", "4th"), ("fifth", "5th"), ("sixth",))) for word in words_for}


TELL_ME = re.compile(r"(?:(?:and|then|also|like)[\s,]+)*(?:(?:can|could) you )?(?P<x>(?:tell me|let me know|see|find out|check|give me|get me|figure out)\b.+)", re.I)


def its_answer(left, right, chain):
    """"...and tell me which one has the best reviews": the steps that read it off the page the part before brings up. None when that isn't where the answer is."""
    page = pages_of(chain[-1])[-1:]
    asks = TELL_ME.fullmatch(right) if CAN_CONTROL and page and not page[0].startswith(CHART_PAGE) else None
    if asks and re.search(r"google\.com/search\?q=[^&]*\b(?:weather|forecast)\b", page[0]) and re.search(r"\b(?:rain\w*|snow\w*|cold|hot|warm|windy|sunny|humid|umbrella|jacket|temperature|degrees)\b", right, re.I):
        return chain  # it's on there
    for said in dict.fromkeys((spots.straight(asks["x"]), asks["x"])) if asks else ():
        found = once_its_up(said, page[0], (left, chain[-1]))
        if found and found[0] == "url" and same_search_but(page[0], found[1]):
            return [*chain[:-1], found]
        more = list(found[1]) if found and found[0] == "steps" else [found] if found else []
        if any(step[0] in ("spot", "fact") for step in more) and all(step[0] in ("spot", "fact", "click") for step in more):
            return chain + more
    return None


ASKS_ABOUT_IT = r"(?:tell me|let me know|see|find out|check|give me|get me|figure out|if|whether|is|are|does|do|how|what|what's|when|which|who|show me|call (?:it|them)|take me|directions)\b"
A_PLACE_THEN = re.compile(rf"(?:\s*,)?\s+(?:(?:and|then|also|like)\s+)+(?={ASKS_ABOUT_IT})|\s*,\s*(?={ASKS_ABOUT_IT})", re.I)


def about_the_place(text):
    """"Find a coffee shop near me, see if it's open, and get me directions": the place, and then everything you asked about it. None when any of it is about something else."""
    parts = A_PLACE_THEN.split(text.strip(" .?!,"))
    if not 2 <= len(parts) <= 5 or not 3 <= len(parts[0].split()) <= 14 or len(text.split()) > 34:
        return None
    first = once_its_up(parts[0])
    if first and first[0] == "url" and "/maps/" not in str(first[1]) and re.match(rf"(?:{OPENING}|look up|find)\s", parts[0], re.I):  # "pull up Costco and tell me if it's open"
        name = re.sub(rf"^(?:{OPENING}|look up|find)\s+", "", parts[0], flags=re.I)
        first = once_its_up(f"find the closest {name}") if shopping.name_of(name) else None
    if not first and re.match(r"(?:look up|find|pull up|google|search(?: for)?) (?:the )?(?-i:[A-Z])[\w'&]*(?: [\w'&]+){0,3}$", parts[0], re.I) and all(re.search(r"\b(?:number|address|open|opens?|close[sd]?|hours|call|directions|menu)\b", part, re.I) for part in parts[1:]):  # "look up Topgolf and give me their number"
        first = once_its_up(f"find the closest {re.sub(r'^(?:look up|find|pull up|google|search(?: for)?) (?:the )?', '', parts[0], flags=re.I)}")
    done = list(first[1]) if first and first[0] == "steps" else [first] if first else []
    page = next((page for step in reversed(done) for page in pages_of(step)), "")
    if "/maps/search" not in page or not all(step[0] in ("url", "spot") for step in done):
        return None
    for part in parts[1:]:
        said = spots.straight(part if TELL_ME.fullmatch(part) else f"tell me {part}")
        found = once_its_up(said, page, (parts[0], done[0])) or once_its_up(part, page, (parts[0], done[0]))
        more = list(found[1]) if found and found[0] == "steps" else [found] if found else []
        if not more or not all(step[0] == "spot" or step[0] == "click" and str(step[1][-1]).startswith("directions") for step in more):
            return None
        done += spots.after_that(done, more, part)
    return "steps", done


def one_of_those(text, pages):
    """"Go to the first one", after opening several pages."""
    match = ONE_OF_THOSE.fullmatch(text.strip(" ,.?!")) if len(pages) > 1 else None
    at = -1 if match and match["n"].lower() == "last" else NTH_OF_THEM[match["n"].lower()] if match else len(pages)
    return its_tab(pages[at]) if at < len(pages) else None


TOGETHER = {}  # {"pages": what the last sentence opened, when it was several, "time"}


def just_opened():
    """The pages from the last thing you asked for, when it was several. Going from one of them to another doesn't change which ones they are."""
    last, when = following.BEFORE.get("action") or ("", None), following.BEFORE.get("time", 0)
    pages = [page for step in (last[1] if last[0] == "steps" else [last]) if step[0] in ("url", "urls") for page in pages_of(step) if page] if last[1] else []
    if len(pages) > 1:
        TOGETHER.update(pages=pages, time=when)
    elif last[0] != "tab":
        TOGETHER.clear()
    return TOGETHER["pages"] if TOGETHER and time.time() - TOGETHER["time"] < 5 * 60 else []


def same_site(first, second):
    return urlparse(first).netloc.replace("www.", "") == urlparse(second).netloc.replace("www.", "")


def same_search_but(first, second):
    """True when the second page is the first one with something added to it: only Prime, under 40 dollars, from today."""
    one_page, other = urlparse(first), urlparse(second)
    before, after = parse_qs(one_page.query), parse_qs(other.query)
    if (one_page.netloc, one_page.path) != (other.netloc, other.path) or not before or first == second or first.startswith(CHART_PAGE):
        return False
    return all(name in after and (after[name] == value or name in SEARCHED_FOR and set(value[0].lower().split()) <= set(after[name][0].lower().split())) for name, value in before.items())


ITS_ID = {"Spotify": "com.spotify.client", "Notes": "com.apple.Notes", "Messages": "com.apple.MobileSMS", "Finder": "com.apple.finder", "Mail": "com.apple.mail", "Preview": "com.apple.Preview", "Photos": "com.apple.Photos", "Reminders": "com.apple.reminders"}


def once_its_up(text, page=None, after=None, whole_ones=False, app=""):
    """What the next part of a sentence does with that page in front: "open the best one", after a search on the map. None when it would only be a guess, or a web search for the words. Without a page, it's what's in front now. after: (what brought it up, what that did). whole_ones: only what's one thing in two halves, like two windows."""
    global EXACT_TAB, GUESSED
    front, kept = dict(controls.FRONT), [(each, each.copy()) for each in (OPENED, LAST, DID, HOW, WORKED_OUT, MEANT_IT, NOTES, PRICE_OF, REWORDED, following.BEFORE, onward.ABOUT, picking.PICKED, tabs.LISTED)]
    made = set(following.MADE)
    flags = EXACT_TAB, GUESSED
    if page:
        controls.FRONT.update(app="com.apple.Safari", name="Safari", page=page, title="")
        following.BEFORE.clear()  # not what you asked before this sentence
        following.BEFORE.update(time=time.time(), text=after[0], action=after[1]) if after else None
        OPENED.append((time.time(), page))
    elif app:
        controls.FRONT.update(app=ITS_ID[app], name=app, page="", title=app)
    SURE_ONLY.append(text)
    REWORDED.clear()
    try:
        places = bool(page) and "/maps/search" in page
        action = put_plainly(text, wording.first) if whole_ones else places and wording.ONE_OF_ITS.fullmatch(text) and wording.about_the_top_one(text) or parse_it(text) or places and wording.about_the_top_one(text) or None
        action = action if not whole_ones or action and action[0] == "two windows" else None
    finally:
        SURE_ONLY.pop()
        controls.FRONT.clear()
        controls.FRONT.update(front)
        EXACT_TAB, GUESSED = flags
        for each, was in kept:
            each.clear()
            each.extend(was) if isinstance(each, list) else each.update(was)
        for new in set(following.MADE) - made:
            following.MADE.pop(new, None)
    a_search = action and action[0] == "url" and str(action[1]).startswith("https://www.google.com/search?") and not (page and same_search_but(page, action[1]))
    return None if not action or a_search or action[0] in ("leave it", "refuse", "look", "claude", "part", "open mine", "nothing yet", "say no", "ask about", "new chat") else action


STARTS_LIKE_ONE = re.compile(
    r"(?:(?:please|can you|could you|now|then|and|also|just|only|ok|okay|go ahead and)\s+)*(?:open|go|pull|bring|show|play|put|turn|set|close|click|tap|press|search|look|find|get me|give me|take|make|scroll|skip|pause|stop|start|save|copy|read|add|check|switch|change"
    r"|move|mute|unmute|full screen|like this|subscribe|archive|mark|star|next(?! (?:(?:mon|tues|wednes|thurs|fri|satur|sun)day|week|weekend|month|year|quarter|summer|spring|fall|winter|january|february|march|april|may|june|july|august|september|october|november|december)\b)|previous|back|sort|the (?:news|first|next|last|best|map)|images|videos|news|zoom|refresh|reload|quit|hide|minimize|lock|dim|raise|lower|jump|fast forward|rewind|restart|watch|listen|shuffle|queue|bold|undo|select)\b", re.I)
A_NEW_THING = re.compile(rf"(?:{STARTS_LIKE_ONE.pattern}|(?:(?:then|also)\s+)*(?:filter|download|print|forward|like|tell|come|call|text|e-?mail|send|if|remind|use|write|explain|summari[sz]e|compare|help|see|reply|respond|answer|delete|archive|label|unsubscribe|dictate|title|name|rename|order|buy|book|reserve|schedule|invite|cancel"
    r"|export|convert|translate|define|calculate|count|measure|pick|choose|keep|leave|hold|wait|repeat|loop|record|draw|highlight|underline|center|italicize|paste|cut|drag|drop|resize|rotate|crop|expand|follow|unfollow|comment|post|share|upload|install|update|sign|log|enter|submit|confirm|accept|decline|block|report|snooze|dismiss|track|monitor|alert|notify|ping)\b)", re.I)
A_WAY_TO = re.compile(r"\b(?:how|ways?|places?|things?|time|apps?|tools?|something|someone|somewhere) to\b", re.I)
GOES_ON = re.compile(r"(?:(?:and|then|but|also|maybe)\s+)*(?:filter(?:ed)?|only|just|prime only|four stars|under|over|below|above|less than|more than|with|from|sorted|same thing|no more than|nothing over|in the last|call|directions|drive|navigate|which one|what's the|how)\b", re.I)
SURE_ONLY = []  # not empty while working out a part of a sentence, where a guess would be worse than asking Claude


def steps(text):
    """"Go to YouTube, search MrBeast and play the first video" -> each step in order. None if any part isn't for Shannon."""
    its_day = THAT_TIME.search(text) and ITS_DAY.search(text[: THAT_TIME.search(text).start()])
    if its_day:  # "the weather for Saturday, and a tee time for that morning"
        text = THAT_TIME.sub(lambda time_of_it: f"{its_day[0]} {time_of_it['p']}", text)
    for join in re.finditer(r"(?:,? and then|,? then|,? and|,)+ (?=(?:turn|set|put|dim|lower|raise|open|go|pull|start|close|make|mute|bring|crank|bump|come|switch|jump|text|remind|call|show|take)\b)", text, re.I) if CAN_CONTROL and USE_SPOTIFY.match(text) else []:
        first = exactly(text[: join.start()])[0]  # "open Spotify and play my liked songs, then turn it down a little"
        then = one(text[join.end():]) if first and first[0] == "spotify" else None
        if then and then[0] not in ("steps", "refuse", "spotify"):
            return "steps", [first, then]
    if not 4 <= len(text.split()) <= 45 or NEW_LAST.match(text) and not re.search(r"\b(?:and|then) (?:open|start|make|give me|get me|pull up|create)(?: up)? (?:a |an |another )?(?:new |blank |fresh |empty )*(?:tab|(?<=new )one)$", text, re.I) or searching_maps(text) or USE_SPOTIFY.match(text) or re.match(r"compare\b", tidy(POLITE.sub("", own_words(text))), re.I) and one(text) or re.search(r"\b(?:side by side|next to each other|in split screen)\W*$", text, re.I) and one(text):
        return None
    also = re.fullmatch(rf"(?P<a>{OPENING}\s+(?P<n>\S.{{1,24}}?)) in (?P<b>my (?!(?:browser|safari|chrome|window|other|new|work|personal|account|name)\b)\w.+)", text, re.I)
    if also and opens(also["n"]) and maybe_open(f"open {also['b']}"):  # "open TradingView and my practice test", heard as "in my"
        text = f"{also['a']} and {also['b']}"
    if CAN_CONTROL and pointing.parse(tidy(POLITE.sub("", text))):
        return None  # "go to YouTube and look this up" is one search
    if CAN_CONTROL and not REWORDED and wording.first(text):
        return None  # "open settings and go to Bluetooth" is one place
    alert = CAN_CONTROL and price_watch.parse(tidy(POLITE.sub("", text)))
    if alert and alert[0] == "price watch" and len(alert[1]) > 4:
        return None  # "when MNQ hits 22,000, turn it up and open TradingView" is all for then
    new_tab = NEW_FIRST.match(text)
    if new_tab:  # "in a new tab, go to YouTube and play..."
        found = steps(new_tab["rest"])
        if found and found[0] == "steps" and found[1][0][0] == "url":
            return "steps", [("urls", [found[1][0][1]]), *found[1][1:]]
        return None
    moved = re.fullmatch(rf"(?P<a>(?:{OPENING})\s+\S.{{1,30}}?) in (?:a|another) (?:brand )?(?:new |separate |different )?tab,? (?P<b>(?:and then|and|then) \S.+)", text, re.I)
    if moved:  # "open YouTube in a new tab and search for iron drills"
        rest = f"{moved['a']} {moved['b']}"
        found = steps(rest) or one(rest)
        if found and found[0] == "steps" and found[1][0][0] == "url":
            return "steps", [("urls", [found[1][0][1]]), *found[1][1:]]
        return ("urls", [found[1]]) if found and found[0] == "url" else None
    another = re.fullmatch(r"(?P<a>\S.+?),? (?:and then|and|then) (?:open|start|make|give me|get me|pull up|create)(?: up)? (?:a |an |another )?(?:new |blank |fresh |empty )*(?:tab|(?<=new )one)", text, re.I)
    if another and (text.lower().endswith("tab") or re.search(r"\btabs?\b", another["a"], re.I)):  # "close this and open a new tab"
        found = one(another["a"]) or steps(another["a"])
        return ("steps", [*(found[1] if found[0] == "steps" else [found]), ("browser", "new tab")]) if found and found[0] not in ("note", "type", "claude", "ask about", "look", "refuse") else None
    before = list(OPENED), dict(LAST), list(DID)

    def reset(state):
        OPENED[:], DID[:] = state[0], state[2]
        LAST.clear()
        LAST.update(state[1])

    unknown = []  # parts that start like something to do, after one she knows

    def only_one(part):
        """What one part does, unless it's a search that took the next part for more words: "AMD, switch it to the weekly"."""
        found = one(part)
        words = norm(unquote_plus(str(found[1]))) if found and found[0] == "url" and CAN_CONTROL and JOIN.search(part) and not A_WAY_TO.search(part) else ""
        return None if words and any(A_NEW_THING.match(part[join.end():]) and " ".join(norm(part[join.end():]).split()[:2]) in words for join in JOIN.finditer(part)) else found

    put_together, worked_out = [], {}  # searches that took two parts to say, and what the parts came to

    def alone(part):
        """What a part does when it's all you say. Only for what starts like something to do, so a long message to Claude stays quick."""
        if part not in worked_out:
            worked_out[part] = once_its_up(part) if CAN_CONTROL and 2 <= len(part.split()) <= 14 and len(worked_out) < 8 and (STARTS_LIKE_ONE.match(own_words(part)) or GOES_ON.match(part) and search_words(("url", controls.FRONT["page"]))) else None
        return worked_out[part]

    def split(text, depth=0):
        framed = re.match(rf"^(?:{PULL.pattern[1:]})(?P<x>.+?)[\s,]+(?:and|then|and then) (?:make|switch|change|put|set) it (?:to |on )?(?:the |a )?(?P<f>[\w ]+?)(?: chart)?$", own_words(text), re.I)
        if framed and not depth:  # "pull up Nvidia and make it the hourly" is a chart
            chart_too = one(f"pull up a {framed['f']} chart of {framed['x']}")
            if chart_too and "interval=" in str(chart_too[1]):
                return [chart_too]
        joins = [m for m in JOIN.finditer(text) if m.start() > 2 and m.end() < len(text) - 2]
        for join in joins[:3] if CAN_CONTROL and not depth else []:  # "pull up Tesla, then put this on the left and the news for it on the right"
            left, right = text[: join.start()].strip(" ,."), text[join.end():].strip(" ,.")
            if not JOIN.search(right) or not STARTS_LIKE_ONE.match(own_words(left)) or not STARTS_LIKE_ONE.match(right) or JOIN.search(left):
                continue
            state = list(OPENED), dict(LAST), list(DID)
            first = one(left)
            page = pages_of(first)[-1:] if first else []
            in_one = first and first[0] not in ("note", "reminder", "type", "text", "steps") and once_its_up(right, page[0] if page else None, (left, first) if page else None, whole_ones=True)
            reset(state)
            if in_one:
                return [first, in_one]
        for join in reversed(joins[-6:]):
            left, right = text[: join.start()].strip(" ,."), text[join.end():].strip(" ,.")
            state = list(OPENED), dict(LAST), list(DID)
            chain = split(left, depth + 1) if depth < 3 and JOIN.search(left) else None  # its own parts first
            if chain and len(chain) == 2 and chain[0][0] == chain[1][0] == "url" and chain[0][1] in SITES.values():  # "go to Amazon and find a laptop stand", and then more
                together = one(left)
                if together and together[0] == "url" and together[1] != chain[0][1] and urlparse(together[1]).netloc == urlparse(chain[0][1]).netloc:
                    chain = [together]
                    put_together.append(together)
            if not chain or len(chain) < 2 and chain[0] not in put_together:
                reset(state)
                first = alone(left) if picking.a_list(controls.FRONT["page"]) and CAN_CONTROL and ONE_OF_THESE.search(left) else None  # "open the Wikipedia one"
                first = first or only_one(left) if len(left.split()) > 1 or not re.search(r"[.,]\s*$", text[: join.end()]) or re.match(r"(?:pause|play|mute|unmute|refresh|undo|next|louder|quieter)$", left, re.I) else None  # "Time. On TradingView, ..." starts with a stray word
                if first and first[0] == "url" and str(first[1]).startswith("https://www.google.com/search?"):
                    first = several(left) or first  # "pull up Nvidia AMD and Micron", without the comma
                first = first or several(left) or alone(left) or something_of_yours(left)
                chain = list(first[1]) if first and first[0] == "steps" else [first] if first else None
                for step in first[1] if first and first[0] == "steps" else [first]:
                    remember(step)
            if chain:
                an_alarm = chain[-1][0] == "reminder" and (chain[-1][1][0] in ("Alarm", "Wake up") or chain[-1][1][1] and (AND_NOW.match(right) or TEXT_WITH_WORDS.match(right) and ENDS_WITH_A_TIME.search(left)))  # "set an alarm for 6:30 and text Katie good night"
                for_it = chain[-1][0] == "note" and "\n" not in str(chain[-1][1]) and A_REMINDER_FOR_IT.fullmatch(right)
                if for_it:  # "make a note to call the bank and set a reminder for it at 10"
                    later = one(f"remind me to {chain[-1][1][:1].lower()}{chain[-1][1][1:]}{for_it['b']}")
                    if later and later[0] == "reminder" and later[1][1]:
                        return chain + [later]
                if chain[-1][0] in ("type", "note", "reminder", "claude", "ask about") and not an_alarm and not join["strong"] and not PRESS_ENTER.fullmatch(right):
                    reset(state)  # the rest is part of what you're typing or noting down
                    continue
                adding = shopping.CART.match(right) if chain[-1][0] == "url" else None
                if adding and re.search(r"google\.com/search", str((one(right) or ("", ""))[1])):  # "go to Walmart and add milk to my cart"
                    there = one(f"search {re.sub(rf'^{GO_THERE} ', '', left, flags=re.I)} for {adding['q']}")
                    if there and there[0] == "url" and urlparse(there[1]).netloc == urlparse(chain[-1][1]).netloc:
                        return chain[:-1] + [there]
                asking = ASK_CLAUDE.match(right)
                if asking:  # "open TradingView and ask Claude what's moving today"
                    return chain + [question_for_claude(asking["q"], chain[-1])]
                if ABOUT_THE_CHART.match(right) and chain[-1][0] == "url" and str(chain[-1][1]).startswith(CHART_PAGE + "?"):
                    return chain + [question_for_claude(right, chain[-1])]  # "pull up a chart of Nvidia and tell me what you think"
                on_yahoo = re.fullmatch(r"https://finance\.yahoo\.com/quote/([^/?]+)/?", str(chain[-1][1])) if chain[-1][0] == "url" else None
                if on_yahoo and re.fullmatch(r"(?:(?:and|then)[\s,]+)*(?:show me|pull up|open|see|go to|look at|let me see)(?: up)? (?:the|its) chart", right, re.I):
                    return [*chain[:-1], ("url", f"https://finance.yahoo.com/chart/{on_yahoo[1]}")]  # the chart on there
                answered = its_answer(left, right, chain)
                if answered:
                    return answered
                google_file = re.search(r"docs\.google\.com/(document|spreadsheets|presentation)", str(chain[-1][1])) if chain[-1][0] == "url" else None
                if google_file and re.fullmatch(r"(?:start|open|create|make|do|begin)(?: up)?(?: me)? (?:a |an )?(?:brand )?new (?:one|file|doc|document|spread ?sheet|sheet|presentation|deck|slide deck|google \w+)", right, re.I):  # "go to Google Docs and start a new document"
                    return chain[:-1] + [("url", {"document": "https://docs.new", "spreadsheets": "https://sheets.new", "presentation": "https://slides.new"}[google_file[1]])]
                if chain[-1][0] in ("read", "browser", "screenshot") and controls.FRONT["page"].startswith("http") and re.fullmatch(r"(?:close|exit|get rid of) (?:it|this|that|the (?:tab|page)|this (?:tab|page))", right, re.I):
                    return chain + [("close", ("", 1, "current"))]  # "read me this article and then close it"
                there = next((step for step in reversed(chain) if step[0] in ("app", "url", "urls", "tab", "folder", "file", "open mine", "last app", "claude", "new chat")), None)
                pages_up = [page for step in chain for page in pages_of(step)]
                back = one_of_those(right, pages_up) or (BACK_HERE.fullmatch(right) and pages_up and controls.FRONT["page"].startswith("http") and ("back to", controls.FRONT["page"]))
                if back:
                    return chain + [back]
                if chain[-1][0] == "scroll" and re.fullmatch(r"(?:(?:and|then)\s+)*(?:(?:go|come|scroll|all the way)\s+)*back up(?: (?:again|to the (?:top|start|beginning)))?", right, re.I):
                    return chain + [("scroll", ("up", "end"))]  # not a page back
                if chain[-1][0] in ("click", "press", "part") and re.fullmatch(r"(?:(?:and|then)\s+)*(?:go|come) back(?: (?:again|a page|to the (?:list|results|search)))?", right, re.I):
                    return chain + [("browser", "back")]
                if chain[-1][0] == "click" and len(chain[-1][1]) == 3 and "/maps/" in str(pages_up[-1:] or controls.FRONT["page"]) and GET_THERE.fullmatch(right):
                    return [*chain[:-1], ("click", (*chain[-1][1], 0, "directions"))]  # "open the best one and get me directions"
                make_it = re.fullmatch(r"(?:(?:and|then)[\s,]+)*(?:make|set|turn|change|switch|put|flip) (?:it|that|them)(?: (?:to|on|into))? (?P<x>\S.{0,24})", right, re.I) if chain[-1][0] == "tab" and CHART_PAGE in pages_of(chain[-1]) else None
                its_market = make_it and one_market(make_it["x"])
                if its_market:
                    return chain + [("url", chart_url(its_market, None))]  # "go back to my charts and make it MNQ"
                if chain[-1][0] in PAGES and re.fullmatch(r"(?:(?:and|then)[\s,]+)*(?:let's |let me |i want to )?see (?:how|what) (?:it's|it is|they're|they are|that's|that is)(?: all)? (?:doing|looking|at|up to)(?: (?:today|now|right now))?", right, re.I) and all(str(page).startswith(CHART_PAGE) for page in pages_of(chain[-1])):
                    return chain  # it's on the chart
                by_its_name = re.fullmatch(r"(?:(?:and|then)[\s,]+)*(?i:open|click(?: on)?|go to|pull up|show me) the (?P<x>[A-Z][\w.&']+(?: [A-Z][\w.&']+){0,2}) (?:one|result|link|article|page)", right)
                if by_its_name and chain[-1][0] == "url" and re.match(r"https://www\.google\.com/search\?", str(chain[-1][1])):
                    return chain + [("click", (by_its_name["x"], 0, ""))]  # "Google how to calculate duration and open the Investopedia one"
                his_page = re.fullmatch(r"(?:(?:and|then)[\s,]+)*(?:open|go to|click(?: on)?|pull up|show me) (?:up )?(?:his|her|their|the|its) (?P<x>instagram|twitter|x|linkedin|facebook|tiktok|youtube|wikipedia|website|web ?site|site)(?: page| profile| account| channel)?", right, re.I)
                if his_page and chain[-1][0] == "url" and re.match(r"https://www\.google\.com/search\?q=[^&]+$", str(chain[-1][1])):  # "Google Colt Knost and open his Instagram"
                    return chain + [("click", ("", 1, "result") if re.search("site", his_page["x"], re.I) else (his_page["x"][:1].upper() + his_page["x"][1:], 0, ""))]
                on_the_site = re.fullmatch(r"(?:(?:and|then)[\s,]+)*(?:find|look for|go to|open|click(?: on)?|show me|pull up) (?:the|their) (?P<x>(?!(?:first|second|third|last|next|best|top|cheapest|newest|latest|app|window|news)\b)[a-z][\w ]{3,24})", right, re.I)
                if on_the_site and chain[-1][0] == "url" and not urlparse(str(chain[-1][1])).query and urlparse(str(chain[-1][1])).path.strip("/") == "" and not re.search(r"google\.|youtube\.", str(chain[-1][1])) and (one(right) or ("part",))[0] == "part":
                    return chain + [("part", on_the_site["x"].lower())]  # "go to the PGA Tour and find the schedule"
                if chain[-1][0] == "newest" and re.fullmatch(r"(?:(?:and|then)[\s,]+)*(?:open|show me|pull up) (?:it|that)(?: up)?", right, re.I):
                    return chain  # it's opened already
                if chain[-1][0] == "url" and re.match(r"https://www\.google\.com/search\?", str(chain[-1][1])) and OFFICIAL_SITE.fullmatch(right):
                    return chain + [("click", ("", 1, "result"))]  # "Google the green fees and open the official site"
                back_to = BACK_TO_ONE.fullmatch(right)
                its_symbol = back_to and one_market(back_to["n"])
                its_chart = its_symbol and next((page for page in pages_up if parse_qs(page.partition("?")[2]).get("symbol", [""])[0] == its_symbol), None)
                if its_chart:
                    return chain + [its_tab(its_chart)]  # "switch to gold, then silver, then back to gold"
                over_there = following.over_there(right, left, chain[-1]) if chain[-1][0] in ("url", "app") and re.search(r"\bthere\b", right, re.I) else None
                if over_there and over_there[0] == "url":
                    return chain + [over_there]  # "find flights to Denver and then look at hotels there"
                if chain[-1][0] == "spot" and chain[-1][1][0] == "number" and CALL_IT.fullmatch(right):
                    return [*chain[:-1], ("spot", ("call", *chain[-1][1][1:]))]  # "get the number for the first one and call it"
                its_hours = once_its_up(right, page="https://www.google.com/maps/place/it/") if chain[-1][0] == "click" and len(chain[-1][1]) == 3 and "/maps/search" in str(pages_up[-1:] or controls.FRONT["page"]) and re.search(r"\b(?:it|it's|they|they're|(?:the|their|its) (?:menu|photos?|pictures?|reviews?|hours|phone number|number|address|website))\b", right, re.I) else None
                if its_hours and its_hours[0] == "spot":
                    return chain + [("spot", (its_hours[1][0], "", 0))]  # "open the second one and see what time it closes"
                if its_hours and its_hours[0] == "steps" and all(step[0] == "spot" for step in its_hours[1]):
                    return chain + [("spot", (step[1][0], "", 0)) for step in its_hours[1]]  # "...and show me the menu and the photos"
                about_it = re.fullmatch(r"(?:(?:and|then|also) )*(?:the |its |their )?(?P<w>news|earnings|options(?: chain)?|financials|stats)", right, re.I) if re.search(r"\b(?:for|on|of|about) (?:this|it|that)$", left, re.I) else None
                its_page = about_it and stocks.and_its(f"and the {about_it['w']}", controls.FRONT)
                if its_page and its_page[0] == "url":
                    return chain + [its_page]  # "pull up the options chain for this and the news"
                if chain[-1][0] == "url" and "/maps/dir" in str(chain[-1][1]) and HOW_LONG_IT_TAKES.fullmatch(right.strip(" ?.!")):
                    return chain  # she says that anyway, once the way's up
                if chain[-1][0] == "click" and str(chain[-1][1][-1]).startswith("directions") and HOW_LONG_IT_TAKES.fullmatch(right.strip(" ?.!")):
                    return chain + [("aware", ("trip", ""))]  # "get me directions to the first one and tell me how long it takes"
                if chain[-1][0] == "click" and chain[-1][1][-1] == "new tab" and ITS_NEW_TAB.fullmatch(right):
                    return chain
                its_frame = next((re.search(r"&interval=\w+", page)[0] for step in reversed(chain[:-1]) for page in pages_of(step) if "&interval=" in page), "") if SAME_FRAME.fullmatch(right) else ""
                if its_frame and chain[-1][0] == "url" and chain[-1][1].startswith(CHART_PAGE):
                    return chain if "interval=" in chain[-1][1] else [*chain[:-1], ("url", chain[-1][1] + its_frame)]  # "switch to the 15 minute, then go to oil and do the same"
                if chain[-1][0] == "list" and chain[-1][1][0] in ("add", "make") and re.fullmatch(r"(?:(?:and|then)\s+)*(?:read|show|tell)(?: me)? (?:it|the (?:whole |full |entire )?(?:thing|list)|what's on (?:it|there|the list)|everything(?: on it)?)(?: (?:back|to me|out loud|out))*", right, re.I):
                    return chain + [("list", ("read", chain[-1][1][1], None))]  # "add eggs to my grocery list and read me the whole thing"
                if chain[-1][0] == "click" and INTO_THE_CART.fullmatch(right):
                    return chain + [("press", ("add to cart", "button"))]  # "open the first one and add it to my cart"
                right = CHECK_THERE.sub(r"same thing on \g<s>", right)
                one_more = after_a_chart(right, chain[-1][1]) if chain[-1][0] == "url" else right
                if one_more != right and one(one_more):
                    second = one(one_more)
                    remember(second)
                    return [*chain[:-1], second] if chain[-1][1] == CHART_PAGE else chain + [second]
                in_there = CAN_CONTROL and there and apps.after(there)
                MOVED_ON[:] = [there] if there else []
                try:
                    second = in_there and apps.parse(right, {}, in_there) or one(right) or something_of_yours(right)  # "open Excel and add a row"
                finally:
                    MOVED_ON.clear()
                if not second and re.match(r"(?:then |also )*my \w", right, re.I) and chain[-1][0] in ("url", "urls", "app", "tab", "open mine", "file") and re.match(rf"(?:(?:can|could) you |please |now |okay |just )*(?:{OPENING}|find)\b", own_words(left), re.I) and not search_words(chain[-1]):  # "open TradingView and my practice test"
                    asked = re.sub(r"^(?:(?:then|also) )*", "open ", right, flags=re.I)
                    second = one(asked) or something_of_yours(asked)
                its_start = ([0, *(each.end() for each in JOIN.finditer(left))])[-1]  # "open CNBC", in "close this tab, then open CNBC and ESPN"
                if not second and chain[-1][0] in ("url", "urls") and len(right.split()) <= 6 and re.match(rf"(?:(?:can|could) you |please |now |okay |just |then )*{OPENING}\b", own_words(left[its_start:]), re.I):
                    second = opens(re.sub(r"^(?:then |also )+", "", right, flags=re.I))  # "bring up the economic calendar, then the fear and greed index"
                borrowed = "pull up " if re.match(BORROWS, right, re.I) else "find " if all(re.search(rf"\s(?:on|at)\s(?:{ANY_SITE})$", part, re.I) for part in (left, right)) else ""
                if borrowed == "pull up " and len(left.split()) <= 3 and not re.search(r"\b(?:of|on|to|in|for|about)\b", left, re.I):
                    borrowed = ""  # "find flights and hotels in Miami"
                if borrowed and chain[-1][0] == "url" and not (second and second[0] == "urls"):  # "pictures of dogs and pictures of cats", "golf videos on YouTube and golf shoes on Amazon"
                    second, right = one(borrowed + right), borrowed + right
                results = chain[-1][0] == "url" and re.search(r"/results\?|/search\?|/s\?", str(chain[-1][1]))
                if results and re.match(r"(?:play|watch|open|start|click) (?:it|that|that one|one|the video)\b", right, re.I):  # "...and play it" means the first one
                    remember(("click", ("", 1, "")))
                    return chain + [("click", ("", 1, ""))] + ([second] if second and second[0] == "video" else [])
                if second == ("media", "play") and chain[-1][0] == "click":  # it plays by itself, and "play" again would pause it
                    return chain
                more_than_once = chain[-1][0] == "type" and PRESS_ENTER.fullmatch(right)
                if more_than_once and more_than_once["n"]:  # "type January Plan and press enter twice"
                    return chain + [("key", ("enter", min(controls.number({"twice": "two", "two times": "two", "three times": "three"}.get(more_than_once["n"].lower(), "two")) or 2, 5)))]
                if chain[-1][0] == "type" and re.fullmatch(r"(?:press|hit) (?:enter|return)|send it", right, re.I):
                    return chain + [("key", "enter")]
                if chain[-1][0] == "app" and not second and app_named(right):  # "open Spotify and Notes"
                    return chain + [("app", app_named(right))]
                if second and second[0] == "steps" and not JOIN.search(right) and {kind for kind, _ in second[1]} <= {"browser", "quit", "hide", "close app", "screenshot", "text"}:  # "...and zoom in twice"
                    return chain + list(second[1])
                if second and second[0] == chain[-1][0] in ("volume", "brightness") and re.match(r"(?:it's|it is|that's|this is|i can't|i can barely)\b", right, re.I):
                    return chain  # "turn it down, it's way too loud"
                if chain[-1][0] == "url" and "youtube.com/results" in str(chain[-1][1]) and re.fullmatch(r"(?:(?:and|then)[\s,]+)*(?:play|watch|put on|start|open) the (?:newest|latest|most recent|first|top|last) episode", right, re.I):
                    return chain + [("click", ("", 1, ""))]  # "find a podcast about options and play the newest episode"
                if chain[-1][0] == "call" and re.match(r"(?:(?:and|then)[\s,]+)*(?:order|ask|see|tell|book|reserve|make|get|find out|check)\b", right, re.I):
                    return chain  # what you say on the phone is yours
                if second and second[0] == "url" and "youtube.com/results" in second[1] and re.fullmatch(r"(?:the |his |her |their )?(?:most popular|latest|newest|first|last|top|best|oldest)(?: \w+)? (?:videos?|ones?|episodes?|uploads?)", search_words(second), re.I):
                    second = None  # "go to the channel and play the most popular video"
                if second and any(right.endswith(part) and only_half(second, part) for part in unknown):
                    reset(state)  # "search for internships and filter by past week", taken for one long search
                    continue
                if second == ("read", "selection") and chain[-1][0] in ("newest", "file", "recent", "folder", "app", "find note"):
                    return None  # "open the newest PDF and read it to me": she can't read those, and Claude can
                if second == ("read", "selection") and next((step[0] for step in reversed(chain) if step[0] != "scroll"), "") in ("click", "url", "tab", "part", "nth tab"):
                    second = "read", "page"  # "open the first one and read it to me"
                opened = next((step[1] for step in reversed(chain) if step[0] in ("app", "url", "urls", "tab", "click")), None)
                if CAN_CONTROL and isinstance(opened, str) and opened in ITS_ID and len(right.split()) > 1:  # "open Spotify, turn it up and skip this song"
                    in_it = once_its_up(right, app=opened)
                    second = in_it if in_it and (in_it[0] in ("spotify", "in app", "key", "menu", "note") or in_it[0] == "url" and "open.spotify.com" in in_it[1]) or in_it and not second else second
                    if second and second[0] == "steps":
                        return chain + list(second[1])
                brought_up = next((step for step in reversed(chain) if step[0] not in ("scroll", "volume", "brightness", "window")), chain[-1])
                its_page = pages_of(brought_up)[-1:] if CAN_CONTROL and brought_up[0] in ("url", "tab") else []
                if its_page and not str(its_page[0]).startswith(CHART_PAGE) and (not second or ABOUT_IT.search(right)) and len(right.split()) > 1 and not wording.THEN_MORE.search(right) and (STARTS_LIKE_ONE.match(own_words(left)) or GOES_ON.match(left)) and (STARTS_LIKE_ONE.match(right) or GOES_ON.match(right)):
                    here = once_its_up(right, its_page[0], (left, brought_up))
                    if here and here[0] == "url" and same_search_but(its_page[0], here[1]):
                        remember(here)
                        put_together.append(here)
                        return [*chain[:-1], here]  # "golf shirts on Amazon, only Prime" is one search
                    if here and (here != second or here[0] == "video" and "/results" in its_page[0]) and not (here[0] == "url" and here[1] == its_page[0]):
                        if here[0] == "url" and same_site(here[1], its_page[0]) and not search_words(("url", its_page[0])):
                            put_together.append(here)
                            remember(here)
                            return [*chain[:-1], here]  # "go to YouTube and search for MrBeast"
                        more = list(here[1]) if here[0] == "steps" else [here]
                        if here[0] == "video" and "/results" in its_page[0]:
                            more.insert(0, ("click", ("", 1, "")))  # "find me a video on putting and make it full screen"
                        remember(here)
                        return chain + more
                if its_page and second and second[0] == "url" and re.match(r"(?:(?:and|then)\s+)*(?:search|look|find)\b", right, re.I) and same_site(its_page[0], second[1]) and chain[-1][0] == "url" and not search_words(chain[-1]):
                    put_together.append(second)
                    remember(second)
                    return [*chain[:-1], second]  # "go back to my feed and look for posts about buffer ETFs": where that ends up
                if second and fits(chain[-1], second, bool(join["strong"]), right):
                    remember(second)
                    return chain + [second]
                if (not second or second[0] == "steps") and len(right.split()) > 1 and A_NEW_THING.match(right) and not A_WAY_TO.search(left):
                    unknown.append(right)
            reset(state)
        return None

    whole = only_one(text)
    its_own = re.split(r",? and ", text, maxsplit=1)
    another_one = whole and len(its_own) == 2 and (whole[0] == "reminder" and TEXT_WITH_WORDS.match(its_own[1]) and ENDS_WITH_A_TIME.search(its_own[0]) or whole[0] == "note" and A_REMINDER_FOR_IT.fullmatch(its_own[1].strip(" .,?!")))
    if whole and whole[0] in ("note", "reminder") and not another_one and not re.search(r"\b(?:and then|after that)\b", text, re.I) and not (whole[0] == "reminder" and re.search(rf"\band {AND_NOW.pattern}", text, re.I)) or whole and whole[0] in ("steps", "screenshot", "look", "menu", "answer", "side by side", "reveal", "file", "new folder", "paste into"):
        return None

    def fits(first, second, strong, right):
        if second[0] in ("steps", "refuse") or first[0] == "find" and second[0] == "key":  # what's found isn't picked, so "make it bold" would be about something else
            return False
        if second[0] == "url" and re.match(r"(?:give|tell|make|send|write|explain)\b", right, re.I) and second[1].startswith("https://www.google.com/search?"):
            return False  # "zoom out and give me the big picture"
        if first[0] == second[0] == "url" and (first[1] in SITES.values() or first[1] == CHART_PAGE) and urlparse(first[1]).netloc == urlparse(second[1]).netloc:
            return False  # "on TradingView, pull up a chart of MCL" is one thing
        if first[0] == second[0] == "url":
            if str(first[1]).startswith(CHART_PAGE) and re.match(r"(?:play|put on|listen to|watch) ", right, re.I):
                return True  # "pull up a chart of Tesla and play some jazz"
            hosts = [urlparse(page[1]).netloc for page in (first, second)]
            if re.match(r"(?:(?:yeah|yes|and|but|maybe|preferably|please|thanks|thank you)[\s,.]+)*(?:i'm|i am|i'd|i want|i need|i would|how about|what about)\b", right, re.I):
                return False  # "I'm hungry for pizza. How about Domino's?" isn't two errands
            named = re.fullmatch(rf"(?:{OPENING})\s+(?P<a>.+)|(?:search|check|look (?:on|at|in))\s+(?P<b>.+?)\s+for\s+.+|(?:search|look|find|get|check|shop|pull up|bring up|show me)\b.+\s(?:on|at|from)\s+(?P<c>[\w.'& ]+)", right, re.I)
            site = named and opens(next((n for n in (named["a"], named["b"], named["c"]) if n), ""))
            if site and site[0] == "url" and hosts[0] != hosts[1] and urlparse(site[1]).netloc.split(".")[-2:] == hosts[1].split(".")[-2:]:
                return True  # "go to YouTube then go to Amazon", "search Amazon for TVs and search Target for TVs"
            if second[1] != first[1] and (re.match("pull up " + BORROWS, right, re.I) or strong and whole == second and hosts[0] == "www.google.com"):
                return True  # "pictures of dogs and pictures of cats", "pull up Nvidia, then pull up the news on Nvidia"
        there = first[1] if first[0] == "url" else first[1][2] or "" if first[0] == "tab" else ""
        if there and whole and whole[0] == "url" and whole[1] != there and urlparse(whole[1]).netloc == urlparse(there).netloc and (second[0] in (*PAGES, "type") or second[0] == "click" and second[1][0]):
            return False  # "go to YouTube and search for MrBeast" is one thing: a search on YouTube
        if second[0] not in PAGES:
            return True
        if first[0] not in PAGES:
            return first != ("app", "Safari") or not whole
        return (strong or not whole) and not (whole and re.match(r"(?:search|look|find|type|check|see|browse)\b", right, re.I))

    try:
        chain = split(text)
        if chain and len(chain) == 1:
            return chain[0]
        halves = whole and whole[0] == "url" and not chain and re.match(r"(?P<a>\S+(?: \S+){1,9}?),? (?:and then|and|then) (?P<b>(?:find|check|look|get|show|open|pull)\b.+)", text, re.I)
        first = one(halves["a"]) if halves else None
        if first and first[0] == "url" and first[1] not in SITES.values() and urlparse(first[1])[1:3] != urlparse(whole[1])[1:3] and re.search(r"\bthere\b|\bin (?:the same|that) (?:city|town|area|place)\b", halves["b"], re.I):
            chain = [first, whole]  # "check the weather in Scottsdale and find me a hotel there"
    finally:
        reset(before)
    if not chain:
        LEFT_OUT[:] = unknown
        return None
    tidy_chain = []
    for at, step in enumerate(chain):
        if at and step[0] == "tab" and step[1][0] == "find" and not step[1][2] and chain[at - 1][0] == "url" and str(chain[at - 1][1]).rstrip("/") in {str(page).rstrip("/") for page in SITES.values()}:
            step = "click", (step[1][1][0], 0, "")  # "go to CNBC and pull up the markets page" is a link there, not another tab
        if step[0] == "type" and tidy_chain and tidy_chain[-1] == ("app", "Notes"):  # typing in Notes is a new note
            tidy_chain[-1] = ("note", step[1])
        elif step[0] == "url" and tidy_chain and tidy_chain[-1][0] == "url" and all(str(page).startswith(CHART_PAGE + "?") for page in (step[1], tidy_chain[-1][1])) and len({parse_qs(page.partition("?")[2]).get("symbol", [""])[0] for page in (step[1], tidy_chain[-1][1])}) == 1:
            tidy_chain[-1] = step  # "pull up Nvidia and then switch to the hourly" is one chart
        elif step[0] == "url" and tidy_chain and tidy_chain[-1][0] == "url" and "?" in tidy_chain[-1][1] and step[1].startswith(tidy_chain[-1][1] + "&"):
            tidy_chain[-1] = step  # "search Amazon for golf gloves and sort by price" is one search
        elif step[0] == "url" and "&s=" in str(step[1]) and tidy_chain and tidy_chain[-1] == ("click", ("4 Stars & Up", 0, "")):
            tidy_chain.insert(-1, step)  # the order first, because choosing it again would drop the stars
        elif step[0] == "url" and tidy_chain and tidy_chain[-1][0] == "url" and narrower(tidy_chain[-1][1], step[1]):
            in_order = next((code for codes in shopping.SORTS.values() for code in codes.values() if str(tidy_chain[-1][1]).endswith(code)), "")
            tidy_chain[-1] = ("url", step[1] + (in_order if in_order not in step[1] else ""))  # "search Amazon for golf shoes, filter by size 11" is one search, in the order you asked for
        elif step[0] == "type" and tidy_chain and tidy_chain[-1][0] == "url" and re.match(r"https://(?:docs|sheets|slides)\.new", str(tidy_chain[-1][1])):
            tidy_chain.append(("type", re.sub(r" (?:up |right )?at (?:the )?(?:very )?top(?: of (?:the |this |it)?(?:doc|document|page)?)?$", "", step[1], flags=re.I)))  # it's empty, so that's where it goes
        elif step[0] == "note" and tidy_chain and tidy_chain[-1] == ("app", "Notes"):
            tidy_chain[-1] = step
        elif step[0] == "url" and tidy_chain and tidy_chain[-1] == ("browser", "new tab"):  # one new tab, not two
            tidy_chain[-1] = ("urls", [step[1]])
        elif step[0] == "url" and tidy_chain and tidy_chain[-1][0] in PAGES and urlparse(tidy_chain[-1][1] if tidy_chain[-1][0] == "url" else tidy_chain[-1][1][-1]).netloc == urlparse(step[1]).netloc:  # two from one site: side by side in their own tabs
            tidy_chain[-1] = ("urls", [*([tidy_chain[-1][1]] if tidy_chain[-1][0] == "url" else tidy_chain[-1][1]), step[1]])
        elif step == ("media", "play") and tidy_chain and (tidy_chain[-1][0] == "video" and tidy_chain[-1][1][0] == "newest" or tidy_chain[-1] in (("media", "next"), ("media", "previous")) or tidy_chain[-1][0] == "spotify" and tidy_chain[-1][1][0] in ("play", "next", "previous", "nth")):
            continue  # it plays by itself, and "play" again would pause it
        elif step[0] == "video" and step[1][0] == "newest" and tidy_chain and tidy_chain[-1] == ("url", SITES["youtube"]):
            tidy_chain[-1] = step  # "go to YouTube and find Rick Shiels' newest video"
        elif tidy_chain and step == tidy_chain[-1] and step[0] in ("app", "url", "settings", "folder", "system", "answer", "playing"):
            continue  # "what's the weather, and do I need a jacket"
        else:
            tidy_chain.append(step)
    return ("steps", tidy_chain) if len(tidy_chain) > 1 else tidy_chain[0]


EXACT_TAB = False  # True when you said "in that tab", so voice.py uses it whatever it's showing


SEARCHED_AT = {}  # {the site's address: what it's called}, for the ones she knows how to search
for its_name, its_search in SITE_SEARCH.items():
    if "site%3A" not in its_search:
        SEARCHED_AT.setdefault(urlparse(its_search).netloc.lower().replace("www.", ""), its_name)


def site_in_front():
    """The site you're looking at, if Shannon knows how to search it: "youtube"."""
    home = urlparse(controls.FRONT["page"]).netloc.lower().replace("www.", "")
    return None if not home or home.endswith("google.com") or "tradingview" in home else SEARCHED_AT.get(home)


def notice():
    """A chart or a search you're looking at counts as the last thing opened, even if you got there yourself or Shannon was restarted."""
    page = controls.FRONT["page"]
    if not CAN_CONTROL or not page.startswith("http"):
        return
    ago = time.time() - OPENED[-1][0] if OPENED else 99
    now, last = following.what_it_looks_for(page), OPENED and following.what_it_looks_for(OPENED[-1][1])
    if ago < 4 or ago < 20 and (not now or now == last):  # a page takes a moment to come up. But a search that's up now, and wasn't hers, is where you went since
        return
    if re.match(r"https://(?:www\.)?tradingview\.com/chart/", page):
        query = parse_qs(page.partition("?")[2])
        symbol = query.get("symbol", [None])[0]
        same = OPENED and OPENED[-1][1].startswith(CHART_PAGE)
        LAST.update(symbol=symbol or (LAST.get("symbol") if same else None), frame=query.get("interval", [LAST.get("frame") if same else None])[0], time=time.time())
        OPENED.append((time.time(), page.replace("https://tradingview", "https://www.tradingview", 1)))
    elif (shopping.last_search(page) or any(page.startswith(base) for base in SITE_SEARCH.values())) and "google.com/maps" not in page:
        OPENED.append((time.time(), page))
    del OPENED[:-20]


MEANT = re.compile(rf"^(?:(?:{NOT_THAT}|shannon|hey|no no|well|oh)[\s,.]+)*(?:i (?:meant?|said|was saying|was asking for|was talking about|wanted)|i'm (?:saying|talking about)|not \S+(?: \S+){{0,4}}?[,.])(?: to say| you to| was)?[\s,:]+(?P<x>\S.*)$", re.I)
NO_THEN = re.compile(r"^(?:no|nope|not that|wrong one|wrong|that's wrong|that's not it|that's not right)[\s,.]+(?P<x>\S.*)$", re.I)


MEANT_IT = []  # what you corrected the last thing to, so lessons.py can remember it


def meant_by(text):
    """"No, I meant Alex Warren" -> "Alex Warren". "" if you're not fixing anything."""
    age = time.time() - (DID[-1][0] if DID else 0)
    if age > 180:
        return ""
    said = own_words(re.sub(r"^shannon[\s,]+", "", text, flags=re.I))
    match = MEANT.match(said) or age < 45 and not controls.CLAUDE_APP.search(controls.FRONT["app"]) and len(said.split()) <= 7 and NO_THEN.match(said)
    meant = tidy(match["x"]) if match else ""
    if not meant or len(meant.split()) > 9 or CORRECTION.match(said.strip(" ,.?!")) or THEN_THINK.search(meant) or match.re is NO_THEN and (COMMAND_WORDS.match(meant) or QUESTION.match(meant) or SHORT_REPLY.match(meant)):
        return ""
    return meant


def corrected(text):
    """"No, I meant Alex Warren": does the last thing again with what you meant. None if you're not fixing anything."""
    meant = meant_by(text)
    if not meant:
        return None
    MEANT_IT[:] = [meant]
    when, last = DID[-1]
    age = time.time() - when
    last = last[1][-1] if last[0] == "steps" else last
    if PULL.match(meant) or re.match(r"(?:open|go to|click|search|play|close|scroll|type|turn|show|find)\b", meant, re.I):
        return one(meant)  # "I said go to Amazon"
    if last[0] == "app":
        return opens(meant)
    if last[0] == "click" and last[1][0]:
        return "steps", [("tab", ("back", [], None)), ("click", (meant, 0, ""))]
    page = last[1] if last[0] == "url" else last[1][-1] if last[0] == "urls" else ""
    if not page:
        return None
    if page.startswith(CHART_PAGE):
        symbols, frame, extra = read_chart(meant)
        return open_charts(symbols or [LAST.get("symbol")], frame or LAST.get("frame")) if (symbols or frame) and not extra else None
    if any(m.kind == "store" for m in shopping.mentions(meant)):
        elsewhere = shopping.follow_up(f"what about {meant}", page, age)
        if elsewhere:
            return pages_for(elsewhere)
    if not parse_qs(page.partition("?")[2]) and opens(meant):  # "go to..." the wrong site
        return opens(meant)
    return here(f"type in {meant}", True) or in_context(f"type in {meant}", True)


def can_do(text):
    """True if Shannon can do this without Claude. Changes nothing."""
    global TEACHING
    if good_manners(text):
        return False  # "good night" is free to mean something of your own
    before, TEACHING = TEACHING, True
    try:
        return how_sure(text) == 2 or bool(ASK_CLAUDE.match(text))
    finally:
        TEACHING = before


ABOUT_SHANNON = re.compile(  # "Shannon opened the wrong page": something to fix, so it's for Claude
    r"^(?:(?:hey|ok|okay|so|and|but|well|look|um|uh)[\s,]+)*shannon (?:just |also |still |even |always |sometimes )?(?:(?:didn't|doesn't|did not|does not|won't|isn't|is not|wasn't|keeps?(?! (?:my|the|it|this|that|these|everything|me|an?)\b)|kept|should(?:n't)?(?: have)?|was supposed|is supposed|missed|froze|crashed|broke)\b(?! (?:reading|going|scrolling|playing)\b)"
    r"|(?:opened|opens|closed|closes|clicked|clicks|pulled|pulls|searched|searches|played|plays|typed|types|went|goes|took|takes|scrolled|scrolls|switched|switches|turned|turns|started|starts|stopped|stops|sent|sends|brought|brings|found|finds|skipped|skips|picked|chose|"
    r"heard|hears|thought|thinks|did|does|made|makes|showed|shows|got|gets|gave|gives|tried|tries|said|says|put|read)\b.*\b(?:the wrong|a wrong|it wrong|wrong|instead|didn't|doesn't|should|supposed|rather than|for no reason|by itself|every time|working|twice)\b)", re.I)


HOW_IT_WORKS = re.compile(  # "can you open it through the app or only on Safari?", "make it so I can say play music": about what Shannon does, not something to do now
    r"^(?:(?:hey|ok|okay|so|and|but|well|wait|also|um|uh|yeah|shannon|claude)[\s,]+)*(?:(?:can|could|does|do|will|would|is|are) (?:you|it|this|that|we|shannon|i)\b.*\bor (?:only|just|do|does|is it|should|would|can|will)\b.*\?\s*$"
    r"|(?:(?:can|could|will|would|should) (?:you|we) |let's |lets |please |i (?:want|need|would like) (?:you |us )?to |we should |you should )*(?:make|have|set|fix) it (?:so\b|to where|where) (?:that |when |if )?(?:i|you|we|it|shannon|when|every|the)\b)", re.I)


ME_AWAKE = re.compile(r"\bi(?:'m| am| was|'ve|'d| have| had)?(?: \w+){0,2} (?:need|want|have|got|trying|gotta|wanna|can't|cannot|struggling|has)(?: to)? (?:stay|stayed|staying|keep) (?:awake|up)\b|\bi (?:need|have|want|got|gotta|wanna)(?: to)? stay awake\b", re.I)  # that's about you, not your Mac


SEE_ONE = re.compile(
    r"^(?P<v>show me|let me see|let's see|lemme see|give me|get me|(?:go|get|head|jump|hop|switch|flip)(?: me)?(?: over| back)? to|take me (?:back )?to|open(?: up)?|check(?: out| on)?|(?:i )?(?:want|need|wanna)(?: to)? see|(?:i'd like|i want|i need) to see|look at|see|view|watch|pull (?:me )?up|bring (?:me )?up|throw up|put up|put on|load(?: up)?)"
    r"\s+(?:a |an |the |my )?(?P<n>(?-i:[A-Z][A-Z0-9]{1,4}|\d?[A-Z]{1,3}\d?!))(?:'s)?(?: (?:chart|futures|ticker|symbol|again|real quick|for me|please|right now|now))*$", re.I)


def one_ticker(text, in_claude=False):
    """"Show me MNQ", "let me see the VIX", "go to NQ", wherever you are. A less known one has to be asked for like something to look at."""
    match = SEE_ONE.match(text)
    if not match or text.isupper():
        return None
    name = match["n"]
    plain = simple_name(name)
    if plain in SITES or name in NOT_TICKERS or name in companies.ACRONYMS or name in ("AMC", "BP", "CVS", "KFC", "UPS", "GAP", "ROSS") and re.match(r"(?:go|get|take|head|hop|open|jump)\b", match["v"], re.I):
        return None  # "go to AMC" is the movies
    if plain in vocab.MARKETS:
        return open_charts([SYMBOLS[plain]], None)
    if plain in ALSO_A_WORD or plain in NEVER_A_TICKER or re.search(r"\b(?:the|my|an?)\s+\S+$", text[: match.end("n")], re.I):
        return None  # "show me the API"
    if name in KNOWN_SYMBOLS or TICKERS.get(name) in KNOWN_SYMBOLS:
        return open_charts([TICKERS.get(name) or name], None)
    looking = re.match(r"(?:show|let|lemme|pull|bring|(?:i )?(?:want|need|wanna))\b", match["v"], re.I)
    return open_charts([name], None) if looking and not in_claude and len(name) >= 3 and companies.is_ticker(name) else None


ONE_FRAME = rf"(?:{A_FRAME}|(?:the |a )?(?:{SHORT_FRAME}))"
THE_ONE_UP = r"(?:this|it|that|here|this one|that one|(?:this|the|that) (?:stock|chart|one|ticker|name))"
ON_THIS = re.compile(  # "let me see the daily on this", "show me that on the five", "what does it look like on the weekly"
    rf"^(?:(?:{LOOKING}|what about|how about|and|now|just|go to)[\s,]+)*(?:(?:the |a )?(?P<f>{ONE_FRAME})(?: (?:charts?|candles?|view|time ?frame))? (?:on|for|of) {THE_ONE_UP}|{THE_ONE_UP}(?: up)? (?:on|at|in) (?:the |a |an )?(?P<f2>{ONE_FRAME})(?: (?:charts?|candles?|view|time ?frame))?)$|"
    rf"^(?:(?:and|now|so)[\s,]+)*(?:what|how)(?:'s| does| do| is| would| did)? (?:(?:{THE_ONE_UP}|things?) )?look(?:s|ing)?(?: like)? (?:on|at) (?:the |a )(?P<f3>{ONE_FRAME})(?: (?:charts?|candles?|view|time ?frame))?$", re.I)


def on_this(text):
    """The chart in front of you, on another time frame."""
    match = on_charts() and ON_THIS.match(text)
    if not match or not LAST.get("symbol"):
        return None
    frame = next(found for found in (match["f"], match["f2"], match["f3"]) if found)
    short = re.fullmatch(rf"(?:the |a )?(?P<m>{SHORT_FRAME})", frame, re.I)
    if short and match["f"]:
        return None  # "five of these"
    return open_charts([LAST["symbol"]], str(int(controls.number(short["m"].replace("-", " ")))) if short else interval(FRAME.search(frame)))


SEEING = (  # words for looking at something
    r"(?:show me|let me(?: just)? see|let's see|lemme see|(?:let me |let's |lemme )?(?:take (?:a|another) (?:quick |good )?look at|have a look at|look at|check(?: out| on| in on)?|see|view|watch|get a look at)|(?:i )?(?:want|need|wanna|gotta|have|would like|'d like)(?: to)? (?:see|look at|take a look at|check(?: out| on)?)|"
    r"i'd like to (?:see|look at|take a look at|check(?: out| on)?)|(?:can|could|may) (?:i|we) (?:see|get|look at|take a look at|check(?: out| on)?|have a look at))"
)
GOING_TO = r"(?:(?:go|get|head|jump|hop|switch|flip|move|change)(?: me)?(?: over| back)? to|take me (?:back |over )?to|open(?: up)?|pull (?:me )?(?:up|out)|bring (?:me )?up|throw up|put up|put on|load(?: up)?|launch)"
A_LOOK_AT = re.compile(rf"^(?:(?P<see>{SEEING})|(?P<go>{GOING_TO})|(?P<get>give me|get me|get|i (?:want|need)))\s+(?P<the>the |a |an |my |some )?(?P<n>\S.*?)(?:'s)?(?: (?:real quick|for me|please|again|now|right now|today|this morning|tonight|real fast|up))*$", re.I)


def a_market(text, in_claude=False):
    """"Pull up the S&P", "let me see gold", "take a look at the ten year": a market's own name is enough. "Coffee" or "a dollar" isn't."""
    match = A_LOOK_AT.match(text)
    asks = not match and not in_claude and re.fullmatch(r"what(?:'s|s| is| are)(?: (?:the|our))? (?P<n>.+?)(?: (?:at|now|right now|today|doing))*", text, re.I)
    if asks:  # "what's the VIX?", "what's the ten year?"
        name = norm(asks["n"])
        if re.fullmatch(r"(?:the )?(?:stock |overall )?markets?", name):
            return "url", right_now.AT_A_GLANCE
        name = "vix" if re.fullmatch(r"(?:the )?(?:v[aeiou]x+|vick?s|big's|vix's|v i x)", name) else name
        symbol = vocab.MARKETS.get(name) or vocab.MARKETS.get(f"the {name}")
        known = symbol and (re.search(r"\bthe\b", text, re.I) or re.search(r"\b(?:ratio|index|yield|spread|curve|vix)\b", name)) and name not in vocab.OTHER_THINGS_TOO and not symbol.startswith(("ECONOMICS:", "FRED:"))
        chart = open_charts([symbol], None) if known and len(name) > 2 else None
        if chart and chart[0] == "url":
            PRICE_OF[chart[1]] = symbol
        return chart
    name = norm(match["n"]) if match else ""
    the = bool(match) and (match["the"] or "").lower() == "the "
    whole = f"the {name}" if the and f"the {name}" in vocab.MARKETS else name
    symbol = vocab.MARKETS.get(whole) if match and len(name) > 2 else None
    if not symbol or in_claude and not match["go"] and not re.match(r"show me|let me see|let's see", match["see"] or "", re.I):
        return None
    if {name, whole} & vocab.OTHER_THINGS_TOO or name in vocab.WITH_THE and not the or match["get"] and name in vocab.NOT_TO_OWN and not the:
        return None
    if symbol.startswith(("ECONOMICS:", "FRED:")) and not match["see"]:
        return None  # "pull up mortgage rates" is a search
    return open_charts([symbol], None)


FAMILIES = (  # the buffer funds that start over in a month you name
    (r"(?:first trust(?:'s)?|ft|vest)", "F"), (r"deep", "D"), (r"ultra", "U"), (r"power", "P"), (r"innovator(?:'s)?", "P"), (r"buffer", "B"))


def fund_by_month(name):
    """"The January power buffer" is PJAN, "the Innovator January fund" too, and "First Trust's January fund" is FJAN."""
    plain = re.sub(r"\bs\b ?", "", norm(name)).strip()
    month = next((code for code, ways in stocks.MONTHS.items() if re.search(rf"\b(?:{ways.split('|', 1)[1] if '|' in ways else ways})\b", plain)), None)
    if not month or not re.search(r"\b(?:buffers?|innovators?|first trusts?|ft vest)\b", plain) or len(plain.split()) > 7 or not re.fullmatch(r"(?:the|a|an|innovators?|first|trusts?|ft|vest|us|u|s|equity|large|cap|power|ultra|deep|moderate|buffer|buffers|etf|fund|one|series|[a-z]{3,9})(?: (?:the|innovators?|first|trusts?|ft|vest|us|equity|power|ultra|deep|buffer|buffers|etf|fund|one|series|january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sept?|oct|nov|dec))*", plain):
        return None
    letter = next(code for words_, code in FAMILIES if re.search(words_, plain))
    return letter + month if stocks.fund_page(letter + month) else None


def compared(text, in_claude=False):
    """"Compare BJAN and SPY": both charts, side by side. Two names that aren't tickers could be anything, so those are for Claude."""
    match = not in_claude and re.fullmatch(r"(?i:(?:can you |let's |please |let me )*compare) (?P<a>[A-Z]{2,5}|[A-Z][ -][A-Z][a-z]{2,4}) (?:and|to|with|versus|vs\.?|against|next to|beside) (?P<b>[A-Z]{2,5}|[A-Z][ -][A-Z][a-z]{2,4})", tidy(text))
    if match:
        pair = [one_market(match[part]) for part in "ab"]
        return ("two windows", [chart_url(symbol, None) for symbol in pair]) if all(pair) and pair[0] != pair[1] else None
    match = re.fullmatch(rf"(?i:(?:can you |let's |please |let me )*(?:(?:pull|bring|put|throw|open)(?: me)? up|open{'' if in_claude else '|show me|give me|let me see'})) (?P<n>[A-Z][\w'&.\-]*(?: [A-Z][\w'&.\-]*)?(?:(?:,| and|, and) [A-Z][\w'&.\-]*(?: [A-Z][\w'&.\-]*)?){{1,3}})", re.sub(r"(?<=\w) (?:in|and)(?: a)? video$", " and Nvidia", re.sub(r"(?i)^((?:pull|bring|put|throw|open) up|show me|open) apple\b", r"\1 Apple", tidy(text))))
    names = [name.strip() for name in re.split(r",? and |, ", match["n"]) if name.strip()] if match else []
    pages_too = [name for name in names if (not name.isupper() or not companies.name_of(name)) and (simple_name(name) in SITES or shopping.KNOWN.get(shopping.squeeze(name)) or simple_name(name) in installed_apps())]
    if len(names) < 2 or len(pages_too) == len(names):  # "pull up Apple and Nvidia" is two charts, "open Amazon and Target" two stores
        return None
    found = [one_market(name) for name in names]
    if not all(found) or len(set(found)) < len(found) or not all(stocks.shares(symbol) or name.isupper() for symbol, name in zip(found, names)):
        return None
    if any(not norm(companies.name_of(symbol) or "").startswith(norm(name)) for symbol, name in zip(found, names) if name in pages_too):
        return None  # "Gmail and Nvidia": Gmail's the page, not Alphabet
    return "two windows" if on_charts() and len(found) == 2 else "urls", [chart_url(symbol, None) for symbol in found]


def a_spread(text, in_claude=False):
    """"Pull up the spread between NQ and ES", "what's the gold to silver ratio?"."""
    match = re.match(rf"^(?:(?P<see>{SEEING}|{GOING_TO})|what(?:'s|s| is)|how(?:'s|s| is)|where(?:'s|s| is)) (?P<r>.*\b(?:spread|ratio)\b.*?)(?: (?:right now|now|today|at|doing|looking|trading at))*$", text, re.I)
    return ratio(match["r"]) if match and (match["see"] or not in_claude) and len(text.split()) <= 14 else None


def a_buffer_fund(text, in_claude=False):
    """"Pull up P. Jan", "show me B July": the month in its name gives it away. "What about you, John?" only means UJAN when you're looking at a chart."""
    match = re.match(rf"^(?:(?P<see>{SEEING}|{GOING_TO})|now|what about|how about|(?:switch|change|flip)(?: it| the chart)? to|make it)\s+(?:a chart of |the chart of )?(?P<n>\S.{{1,44}}?)(?:'s chart| chart)?(?: (?:real quick|for me|please|again|now))*$", text, re.I)
    charting = on_charts() and not in_claude
    if not match or not charting and (not match["see"] or re.match(r"(?:you|be|if|and|see)\b", match["n"], re.I) and not re.search(r"\bchart\b", text, re.I)):
        return None
    fund = stocks.fund_by_ear(match["n"]) or fund_by_month(match["n"])
    return open_charts([fund], LAST.get("frame") if charting else None) if fund else None


STILL_CALLED = {"hewlett packard", "hersheys", "microstrategy", "nubank", "pinduoduo", "raytheon", "smuckers", "vw", "weightwatchers"}


def its_own_name(name, symbol):
    """True for Sanofi and SpaceX. False for what a company makes: "watch SpongeBob" isn't about a stock."""
    name, called = norm(name), norm(companies.name_of(symbol) or "")
    if name not in companies.MADE_BY or name in companies.BY_STOCK or name in STILL_CALLED:
        return True
    return name.replace(" ", "") in called.replace(" ", "") or any(len(word) > 3 and word in called.split() for word in name.split())


ONLY_A_STOCK = {"sofi", "citi", "roblox", "salesforce", "workday", "equifax", "hilton", "royal caribbean", "american express", "amex", "d wave", "dwave", "super micro", "supermicro", "lam research", "taiwan semi", "taiwan semiconductor", "applied digital", "applied materials", "intel", "oracle", "texas instruments", "micron technology", "morgan stanley", "general electric", "lockheed martin", "lockheed", "archer aviation", "joby", "rocket lab", "arista", "first solar", "enphase"}  # nobody pulls these up for anything else


def a_company(text):
    """"Take a look at IonQ", "check Palantir": a company you'd only look up for its stock."""
    match = A_LOOK_AT.match(text)
    if match and on_charts() and MISHEARD.get(norm(match["n"])) == "RGTI":  # "pull up Regetti"
        return open_charts(["RGTI"], None)
    pulls_up = match and re.match(r"(?:pull|bring|put|throw)(?: me)? up\b", text, re.I)  # "pull up Micron", from anywhere
    if not match or not match["see"] and not pulls_up or match["the"] or not match["n"][:1].isupper() and not (pulls_up and re.fullmatch(r"(?!snowflakes?|caterpillars?|robins?|lemonades?|roots?|chewy|zillow|unity)[a-z]{5,}", match["n"])) or len(match["n"].split()) > 3 or not pulls_up and controls.CLAUDE_APP.search(controls.FRONT["app"]):
        return None
    name = match["n"]
    if re.fullmatch(r"(?:i'?m|i|eye|ion|iron|i own|i am) ?(?:on )?(?:q|cue|queue|hue)", norm(name)):
        return open_charts(["IONQ"], None)
    plain, symbol = re.sub(r"[\s\-]+", " ", norm(name)), one_market(name)
    if plain in ONLY_A_STOCK and symbol:
        return open_charts([symbol], None)
    looking = symbol and simple_name(name) in SITES and (on_charts() or re.match(r"(?:.* )?(?:look at|check out) ", text, re.I)) and not a_page(name)  # "take a look at DocuSign", with a website of its own
    if not looking and (simple_name(name) in SITES or simple_name(text[match.start("n") :]) in SITES or norm(name) in COULD_BE_A_WORD) or simple_name(name) in installed_apps() or shopping.KNOWN.get(shopping.squeeze(name)) or any(shopping.everyday(word) or word in lessons.PLAIN_WORDS for word in norm(name).split()):
        return None
    return open_charts([symbol], None) if symbol and stocks.shares(symbol) and its_own_name(name, symbol) else None


def see_the_chart():
    """The chart in front of you is the one you mean, even if you opened it or changed it by hand."""
    page, now = controls.FRONT["page"], time.time()
    symbol = page.startswith(CHART_PAGE) and stocks.in_front(controls.FRONT)
    known = LAST.get("symbol") or ""
    if symbol and (symbol.split(":")[-1] != known.split(":")[-1] or now - LAST.get("time", 0) > 15 * 60):
        LAST.update(symbol=symbol, frame=parse_qs(page.partition("?")[2]).get("interval", [LAST.get("frame") if now - LAST.get("time", 0) < 15 * 60 else None])[0], time=now)


def exactly(text):
    """(what this asks for, whether that settles it) going by the words alone, with no guessing. Settled and None means it's for Claude."""
    global EXACT_TAB
    EXACT_TAB = bool(SAME_TAB.search(even_out(text)) or OPEN_SITE.search(text)) and not re.match(CLOSING, POLITE.sub("", text), re.I)
    text = without_the_other(mind_changed(NEVER_MIND_THAT.sub("", text)))
    repeats = CAN_CONTROL and routines.about(text)  # "don't open that every morning" isn't about the page in front of you
    if repeats:
        return repeats, True
    but_not = BUT_NOT.match(own_words(text))
    if but_not and (TELLS_IT_TO.match(but_not["x"]) or BY_NAME.match(text)):
        text = ("Shannon, " if BY_NAME.match(text) else "") + but_not["x"]
    action = told_not_to(text)
    if action is not False:
        return action, True
    placed = CAN_CONTROL and CAN_CLOSE and tabs_to_close(text)
    if placed:
        return placed, False
    LEFT_OUT.clear()
    calendar_too = CAN_CONTROL and re.fullmatch(rf"(?P<x>.+?)(?P<c>(?:,|,? and|,? then) (?:{everyday.ON_THE_CALENDAR_TOO.pattern}))[\s.?!]*", text, re.I)
    reminder = one(calendar_too["x"]) if calendar_too else None
    event = reminder and reminder[0] == "reminder" and reminder[1][1] and everyday.on_the_calendar_too(*reminder[1])
    if event:
        return ("steps", [reminder, event]), False
    found = CAN_CONTROL and (corrected(text) or everyday.later(text) or each_on_its_own(text) or on_each_frame(text) or chart_and_more(text) or not (not REWORDED and wording.first(text)) and several(text) or with_the_picture(steps(text)))
    left_out = [] if found else list(LEFT_OUT)
    found = found or one(text) or None
    order_there = CAN_CONTROL and AND_ORDER_THERE.fullmatch(own_words(text))
    two_pages = found and found[0] == "steps" and len(found[1]) == 2 and all(step[0] == "url" for step in found[1]) and A_SEARCH_FOR.search(str(found[1][1][1]))
    if order_there and (not found or two_pages or found[0] == "url" and A_SEARCH_FOR.search(str(found[1])) and not any(word in norm(unquote_plus(str(found[1]))) for word in norm(order_there["site"]).split())):
        its_page = one(order_there["open"])
        if its_page and its_page[0] == "url" and not A_SEARCH_FOR.search(str(its_page[1])):
            return its_page, False  # "open TopGolf and book a bay": the booking is yours to do, and that's where
    if found and found[0] in TAKES_ANY_WORDS and CAN_CONTROL and (any(only_half(found, part) for part in left_out) or two_in_one(text, found)):
        return None, True  # "skip this song and like the next one": she'd only do the first half, so Claude gets it whole
    return found, False


JUST_AN_ASIDE = re.compile(  # "like a burger", "if I could", "sort of high-end": more about the same thing, not another thing to do
    r"(?:(?:and|or|so|maybe|something|anything)\s+)*(?:like (?!(?:it|this|that|these|those|them|him|her|the (?:\w+ )?(?:video|post|song|one|track|picture|photo|comment|reel|tweet)s?)\b)\S.*|sort of\b.*|kind of\b.*"
    r"|if (?:i (?:could|can|may)|you (?:can|could|don't mind|would)|possible|it's (?:possible|available|not (?:too much|a) (?:trouble|bother|problem)))|(?:the )?next (?:showing|show|one)s?\b.*|open (?:till|until|'til|late|past|now|after)\b.*"
    r"|(?:can|could|would) you (?:please )?(?:find|get|help) me (?:(?:find|get) )?(?:one|that|it|some))(?:,? please)?[\s.?!]*", re.I)


def only_half(action, part):
    """True when that part of the sentence is nowhere in what she'd do, or only as more words to look for: "internships and filter by past week"."""
    words = [word for word in norm(re.sub(r"['\u2019]", "", part)).split() if word not in lessons.PLAIN_WORDS and len(word) > 2]
    if re.fullmatch(r"(?:(?:and|then|also)\s+)*(?:pull|bring|show|open|put|get|find|give)(?: me)? (?:it|that|this|them)(?: (?:up|on|out))?[\s.?!]*", part, re.I):
        return f" {' '.join(norm(part).split())} " in f" {' '.join(norm(unquote_plus(str(action[1]))).split())} "  # "how's the Nasdaq chart looking, pull it up", and not "from:Katie and open it"
    if JUST_AN_ASIDE.fullmatch(part.strip()):
        return False
    if re.match(r"(?:(?:and|then|also|just)\s+)*(?:order|buy|book|reserve)\b", part, re.I) and not A_SEARCH_FOR.search(str(action[1])):
        return False  # "go to Shake Shack and order fries": that's the page to do it on, and ordering is yours to do
    if "/maps/dir" in str(action[1]) and re.search(r"\b(?:how (?:long|far)|eta|traffic|distance|what time)\b", part, re.I):
        return False  # that's on the map
    if "interval=" in str(action[1]) and re.search(r"\b(?:hourly|daily|weekly|monthly|minutes?|hours?)\b", part, re.I):
        return False
    done = norm(unquote_plus(str(action[1]))).split()
    verb = norm(re.sub(r"^(?:(?:and|then|also|just|please)\s+)+", "", part, flags=re.I)).split()[:2]
    return not any(word in done for word in words[1:] or words) or len(verb) == 2 and " ".join(verb) in " ".join(done)


A_SEARCH_FOR = re.compile(r"google\.com/(?:search|travel|maps/search)|/results\?|#search/|[?&](?:q|k|s|query|search\w*|keywords?|_nkw)=", re.I)
ANOTHER_THING = re.compile(r".*?(?:,? and(?: then| also)?|,? then|,) (?P<r>(?:an?|another|the same|some) (?!(?:bit|little|lot|few|half|quarter|cheap|good|nice|quick|big|small|new|old|better|second|minute|couple|friend|buddy|moderate|reasonable|decent|low|high|great)\b).{6,60})", re.I)


def two_in_one(text, action):
    """True for a search that took two things for one: "his net worth and then his caddie", or that only has the first of them: "a hotel in Hilton Head and a tee time at Harbour Town"."""
    if action[0] != "url" or not A_SEARCH_FOR.search(str(action[1])) or A_WAY_TO.search(text):
        return False
    looked_for = search_words(action).lower()
    if re.search(r"\b(?:and|then) the same (?:ones?|things?|stuff)\b", looked_for):
        return True
    if re.search(r"(?:,|\band)? then \S", looked_for) and re.search(r"(?:,|\band) then \S", text, re.I):
        return True
    more = ANOTHER_THING.fullmatch(own_words(text))
    words = [word for word in norm(re.sub(r"['\u2019]", "", more["r"])).split() if len(word) > 2 and word not in lessons.PLAIN_WORDS] if more else []
    done = norm(unquote_plus(str(action[1]))).split()
    return len(words) >= 2 and not any(word in done or word.rstrip("s") in done or f"{word}s" in done for word in words)


AND_ORDER_THERE = re.compile(r"(?P<open>(?:open|go to|pull up|bring up|head to|take me to|get on|go on|hop on) (?P<site>[\w.'& -]{2,30}?)),? (?:and|then|and then|to) (?:order|buy|book|reserve|get me) \S.{1,60}", re.I)
def narrower(before, after):
    """True when that's the same store's search with more words in it: golf shoes, and then golf shoes size 11."""
    was, now = shopping.last_search(before), shopping.last_search(after)
    return bool(was and now and was[0] == now[0] and was[1] and now[1] != was[1] and now[1].lower().startswith(was[1].lower() + " "))


LEFT_OUT = []  # parts of the last sentence that start like something to do, and that she doesn't know
TAKES_ANY_WORDS = {"url", "urls", "find", "close tabs", "media", "spotify", "video", "part", "click", "volume", "tab", "app", "browser", "scroll", "system", "two windows"}


MARKET_TALK = re.compile(r"\b(?:points?|ticks?|contracts?|expires?|expiring|expiration|margins?|roll(?:s|over)?|stops?|trading at|(?:open(?:ed)?|close[ds]?) at|worth|reports?|reporting|earnings|market cap|short interest|float|(?:short interest|news|volume|alert|chart|high|low) (?:on|of|for)|doing|at right now)\b", re.I)
SPELLED_WRONG = [(re.compile(rf"\b(?:an? |the )?(?:{ways})(?![\w'-])", re.I), name) for ways, name in (  # what a ticker's letters turn into in the middle of a sentence
    (r"(?:it )?makes? (?:it )?you|(?:min|mink|men|man|m|em|am|mn|mm|m and|em and|m in|em in|them and|them in|men and|men in|man and|i'm in|in and|and then)[\s-]?(?:q|cue|queue)|mink you|min kyu|minkuit", "MNQ"),
    (r"un ?seal|m[\s-]?c[\s.-]?l|emcee ?l|(?:(?<=on )|(?<=of ))(?:himself|him sale|him sell|conceal)|m ?sel+|imsel+|ncl", "MCL"),
    (r"amias|amyas|amidas|me,? yes|m,? yes|emmy s", "MES"), (r"ngc|m[\s-]g[\s-]?c|mgz", "MGC"), (r"(?:i|eye|i'm|ion|iron|on) (?:on|own) (?:q|cue|queue)|(?:ion|iron|i on|eye on) (?:q|cue|queue)", "IonQ"),
    (r"rai?j[dh]*i|raichi|rai?jh?i|reisti|reichty|rijdhi|r[iey]?g?gett?[iy]|righett?[iy]|ricketti|rigott?i|r[ie] getty|(?:ride|ryde) (?:she|jetty)|rijett?i", "Rigetti"))]


def spelled_right(text):
    """"When does it make you expire?" -> "When does MNQ expire?", when the rest is about a market and that's one you'd ask about."""
    text = re.sub(r"^how much (?:does|is) (?:it|a|the) take on (?=(?:the |an? )?[A-Z0-9]{2,4}\b)", "How much is a tick on ", text, flags=re.I)
    if not MARKET_TALK.search(text) or len(text.split()) > 14:
        return text
    yours = lessons.favorites()
    for wrong, name in SPELLED_WRONG:
        better = wrong.sub(name, text) if name == "Rigetti" or TICKERS.get(name.upper()) in yours else text
        if better != text:
            return re.sub(rf"\b(points?|ticks?|stop|margin|news) (?={name}\b)", r"\1 on ", better, flags=re.I)  # "25 points I'm in Q"
    return text


def with_the_picture(action):
    """"Screenshot this and send it to Katie" sends the picture, not a link."""
    if action and action[0] == "steps" and len(action[1]) > 1 and action[1][-2][0] == "newest" and action[1][-1][0] == "text" and action[1][-1][1][1] == "<this page>":
        return ("steps", [*action[1][:-1], ("copy newest", "screenshot"), ("text", (action[1][-1][1][0], "<picture>"))]) if action[1][-2][1] == "screenshot" else None  # a file can't go along with a text from here
    if not action or action[0] != "steps" or len(action[1]) < 2 or action[1][-2][0] != "screenshot" or action[1][-1][0] != "text" or action[1][-1][1][1] != "<this page>":
        return action
    return "steps", [*action[1][:-2], ("screenshot", "clipboard"), ("text", (action[1][-1][1][0], "<picture>"))]


REWORDING = []


def in_other_words(text):
    """What it comes to in the words the rules know: "can you find out who wrote this" is "who wrote this"."""
    if REWORDING or len(text.split()) > 20:
        return None
    by_name = BY_NAME.match(text)
    REWORDING.append(text)
    try:
        said = text[by_name.end():] if by_name else text
        ending = plainly.after_a_remark(said) if by_name or not controls.CLAUDE_APP.search(controls.FRONT["app"]) else ""
        for words in [*plainly.other_ways(said), *([ending] if ending else [])]:
            found = parse_it(("Shannon, " if by_name else "") + words)
            if found:
                return found
    finally:
        REWORDING.clear()
    return None


BACK_THEN = re.compile(r"\bwhere (?:we|it|i|the price|things) (?:was|were) (?:last (?:week|month|year|quarter|night)|yesterday|(?:a|two|three|four|five|six|\d+) (?:days?|weeks?|months?|years?) ago|(?:back )?(?:on|in) (?:mon|tues|wednes|thurs|fri|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|20\d\d))", re.I)
NOT_WHAT_IT_SAYS = re.compile(r"\b(?:add|insert|put(?: in)?|number)\b.*\bpage(?:s| numbers?)\b", re.I)  # in a document: not the app called Numbers
THE_SAME_THING = re.compile(r"\b(?:the )?same (?:thing|search|ones?|stuff)\b(?: (?:on|in|at|from) [\w .]+)?[\s.!?]*$", re.I)
SINCE_WHEN = re.compile(r"how long has it been[\s.!?]*", re.I)
NEEDS_EYES = re.compile(  # "click the one with the red thumbnail": nothing on the page says so, so Claude has a look
    r"(?:(?:can you|please|just|and|ok|okay|now)[\s,]+)*(?:click(?: on)?|open(?: up)?|play|press|pick|select|choose|go to|tap(?: on)?|hit|watch|show me|pull up)(?: me)? (?:the |that )(?:\w+ ){0,2}?(?:ones?|videos?|pictures?|photos?|results?|thumbnails?|posts?|items?|thing|guy|girl|lady|man|woman|dude) (?:with|that has|that's got|in|wearing|holding) "
    r"(?:(?:the|a|an|his|her|all the) )?(?:.* )?(?:thumbnail|picture|photo|shirt|hat|cap|hair|beard|glasses|sunglasses|background|logo|jacket|hoodie|dress|suit|tie|car|truck|dog|cat|club|flag|smile|face|arrow|border|outline)(?: .*)?", re.I)


def at_a_guess(text):
    """What this most likely means, when the words alone don't say: put another way, misheard, or cut off."""
    said, by_name = own_words(text), bool(BY_NAME.match(text))
    better = spelled_right(said) if CAN_CONTROL and not controls.CLAUDE_APP.search(controls.FRONT["app"]) else said
    action = better != said and exactly(better)[0]
    if action:
        return action
    heard = understood(said, by_name)
    return by_ear(text) or mended(text) if not heard or not by_name and controls.about_the_chat(said, heard) else heard


LOOKS_FOR = re.compile(r"(?:search|google|look ?up|(?:pull up|find|show)(?: me)? (?:(?:some|a|the|a few) )?(?:pictures?|photos?|images?|pics?|videos?))\b", re.I)
SEARCHED_FOR = ("q", "search_query", "k", "query", "searchTerm", "_nkw", "st", "keyword", "text", "term", "search", "w")


def search_words(action):
    """What a search page was opened for, or something was clicked by, or "" when it isn't one of those."""
    if action and action[0] in ("click", "press"):
        return str(action[1][0])
    if action and action[0] in ("part", "find note"):
        return str(action[1])
    page = action[1] if action and action[0] == "url" and isinstance(action[1], str) and not action[1].startswith(CHART_PAGE) else ""
    query = parse_qs(page.partition("?")[2])
    place = re.search(r"/maps/(?:search|place|dir/)/?([^/?]+)|/search/([^/?]+)", page)
    return next((query[name][0] for name in SEARCHED_FOR if name in query), unquote_plus(place[1] or place[2]) if place else "")


def plainer(text, action):
    """What it comes to without "hold on", "do me a favor and" and "or something", when it doesn't work out the way it was said."""
    global EXACT_TAB
    by_name = BY_NAME.match(text)
    before = EXACT_TAB, dict(HOW)
    searched = search_words(action).lower().split()
    for words, how in plainly.ways(text[by_name.end():] if by_name else text, not by_name and bool(controls.CLAUDE_APP.search(controls.FRONT["app"]))):
        dropped = set(norm(text).split()) - set(norm(words).split())
        if action and not dropped & set(norm(" ".join(searched)).split()):
            continue  # it searched for the right thing already
        HOW.update(before[1])
        found, settled = exactly(("Shannon, " if by_name else "") + words)
        looked_for = search_words(found)
        on_page = bool(action) and action[0] in ("part", "find note")
        only_a_name = (not action or on_page) and dropped <= {"man", "bro", "dude", "buddy", "boss", "chief"}  # "what's the margin on MCL man"
        if not found or how == "chart" and not opens_a_chart(found) or how == "sure" and not only_a_name and (looked_for and not (LOOKS_FOR.match(words) or found[0] == "click") or found[0] in ("tab", "close") and found[1][0] == "find" and not found[1][-1] or found[0] in ("type", "press", "leave it")):
            continue
        if action and not on_page and looked_for and found[0] == "url" and not (how == "search" and action[0] == "url" and urlparse(found[1]).netloc == urlparse(action[1]).netloc):
            continue  # both are only searches, so what you said stands
        return found
    EXACT_TAB = before[0]
    HOW.update(before[1])
    return None


SAY_NO = re.compile(  # to whatever's being asked: your location, notifications, the camera
    r"(?:(?:no|nope|nah|ok|okay|please|just|and)[\s,]+)*(?:(?:click(?: on)?|press|hit|tap|choose|say) )?(?:(?:don't|do not|never) (?:allow|let)(?: (?:it|that|this|them|him|access|location|notifications|the (?:location|camera|microphone|mic|notifications?|site|website)))*|deny(?: (?:it|that|this|them|access|the request))*|say no(?: to (?:it|that|this|them))?)", re.I)


def only_a_guess(action, text):
    """True for what a name was taken to be, so what the site up calls its own goes first: a tab or a link with that name, or an app that sounds like it (Tips, for "my trips")."""
    kind, what = action
    return kind == "tab" and what[0] == "find" or kind == "part" or kind == "app" and str(what).lower() not in text.lower() or action == ("url", "https://finance.yahoo.com/markets/")


FOR_IT = re.compile(r"google\.com/search\?(?:.*&)?q=(?:[^&]*\+)?(?:about|for|of|answer\+to|solution\+to|answers\+to)\+(?:it|that|this|them)(?:\+(?:on|to|in|at)\+(?:the|my)\+\w+)?(?:&|$)", re.I)
NOT_LOUD = re.compile(r"(?P<p>(?:shannon[\s,]+)?(?:(?:can|could) you |please )*(?:play|put on|throw on|turn on) .{2,50}?),? but (?:not (?:too|so|that|very) loud|(?:keep it|make it|turn it) (?:low|quiet|down|soft)|quietly|not loud|low|quiet)[\s.!]*", re.I)
FRAME_THEN_NAME = re.compile(r"\b((?i:on|at) the (?:daily|weekly|monthly|hourly|(?:one|two|four|five|fifteen|thirty|\d+)[- ](?:minute|hour)))\s+(?=the [A-Z])")  # "the S&P on the daily the Nasdaq on the hourly"
THEN_DO = re.compile(r"(?<=[\w'%$]) (?:and )?then (?=(?:click|open|play|pull up|go to|sort|filter|scroll|add|read me|close|text|show me|turn|pause|mute|take|put|set|search|look up|find|call|save|copy|skip|make)\b)", re.I)  # "only Prime then click the second one": two things, without a comma
SHOW_PRIME = re.compile(r"(?<=\bonly show me )prime\b|(?<=\bjust show me )prime\b|\bprime(?= only\b)", re.I)
PRIME_ONLY = re.compile(r"^((?:(?:shannon|and|then|also|ok|okay|now)[\s,]+)*)(prime|four stars(?: and up)?|4 stars(?: and up)?|free shipping|used ones|new ones)(?: items| stuff)? only(?=[\s.!?]*$)", re.I)
SAFARI_FIRST = re.compile(r"^((?:(?:can|could) you |please |shannon[\s,]+)*)(?:open|go to|pull up|launch|start)(?: up)? safari(?:,? and then|,? and|,? then|,|\.(?: and| then)?)* (?=(?:go (?:to|on)|open|pull up|search|look|find|play|watch|show me|get)\b.*(?:,| and | then ))", re.I)


A_START = r"(?:open|go|pull|bring|show|play|put|turn|set|close|click|tap|press|search|look|find|get|give|take|make|scroll|skip|pause|stop|start|save|copy|read|add|check|switch|change|move|mute|unmute|sort|filter|zoom|refresh|hide|minimize|lock|dim|raise|lower|jump|rewind|restart|watch|listen|shuffle|queue|text|call|remind|can you|could you|let's|help me|tell me|compare|drop|throw|crank|bump)"
FILLER = [(re.compile(said, re.I), instead) for said, instead in (  # what's said while you think, and means nothing: "bro pull up Nvidia and like put it on the hourly"
    (r"(?:,\s*)?\b(?:um+|uh+|uhm+|erm?)\b(?:\s*,)?\s*", " "),
    (r"^((?:can|could|would|will) you) (?:just |like |just like |like just |maybe )+(?=\w)", r"\1 "),
    (rf"\b(and|then|so|but|now) (?:like|just|basically|kinda|kind of|literally|actually|maybe)(?: (?:like|just))?,? (?={A_START}\b)", r"\1 "),
    (rf"^(?:(?:yeah|yep|yup|yo|bro|bruh|dude|man|nah|okay|ok|alright|all right|cool|so|well|like|basically|real quick)[\s,.]+)+(?={A_START}\b)", ""),
    (r"^(?:(?:yo|bro|bruh|dude)[\s,.]+)+(?=(?:what|who|when|where|why|how|which|is|are|does|did|do|was|were|has|have)\b)", ""),
    (r"^(?:let's get (?:to work|started|going|into it|to it)|time (?:to (?:work|get to work|lock in)|for work)|here we go|let's (?:go|do (?:this|it))|back to work)[,.!]+\s*(?=\w+ \w)", ""),
    (rf"^(?:(?:now |no |nah )?(?:let's |can you |i want to )?(?:search(?: for)?|look(?: up| for)?|find|google|try|do)(?: me)? something (?:else|different)|try again|(?:(?:actually|oh|no|nah|ok|okay|wait|hm+|um+|well)[\s,]+)*(?:never ?mind(?: that)?|forget (?:it|that|about (?:it|that)))|scratch that)[\s,.:;]+(?={A_START}\b)", ""),
    (r"[\s,]+(?:real|right|really) quick(?=[\s.?!]*$|,? (?:and|then)\b)", ""),
    (rf"\b(in|at|for|about|by|around|every|after|under|over|up|down) like (?=(?:an?|half|\d+|{'|'.join(controls.HOURS)}|fifteen|twenty|thirty|forty|fifty|sixty|ninety|a couple|a few)\b)", r"\1 "),  # "in like an hour"
    (r"\bin (?:about|around|roughly|maybe) (?=(?:an?|half an?|\d+|one|two|three|four|five|ten|fifteen|twenty|thirty|forty|forty[- ]five) (?:hours?|minutes?|mins?|half|seconds?)\b)", "in "), (r"\bdo (i|we|you) got\b", r"do \1 have"), (r"\bnew (chat|conversation) with (?:you|claude)\b", r"new \1"),
)]


TOO = re.compile(r"^((?:(?:and|also|then|ok|okay|now|please|can you)[\s,]+)*(?:remind me|set (?:a |an |another )?(?:reminder|timer|alarm)|play|put on|pull up|open|search|look up|add)\b.*?\w)(?<!\bme)(?<!\byou)(?<!\bus)(?<! and)(?<! to)[\s,]+(?:too|as well|also)(?=[\s.?!]*$)", re.I)
PLAY_INSTEAD = re.compile(r"^((?:(?:no|nah|and|ok|okay|now|actually)[\s,]+)*(?:play|put on)\b.*?\w)[\s,]+instead(?=[\s.?!]*$)", re.I)
NOT_THAT_ONE = re.compile(r"^(?:(?:no|nah|nope)[\s,]+)*(?:that's not (?:it|right|the one|what i (?:want|wanted|meant|said))|not that(?: one)?|wrong one)[\s,.]+(?=(?:search|look up|google|open|go to|pull up|play|show me|find)\b)", re.I)
LEADS_IN = next(said for said, _ in FILLER if said.pattern.startswith("^(?:(?:yeah"))


def without_filler(text):
    """The same request without the "um", the "like" and the "bro". What you dictate stays as you said it."""
    named = BY_NAME.match(text)
    name, rest = (text[: named.end()], text[named.end():]) if named else ("", text)
    if WORD_FOR_WORD.match(own_words(re.sub(LEADS_IN, "", rest))) or len(rest.split()) > 40:
        return text
    for said, instead in FILLER:
        rest = said.sub(instead, rest).strip() if rest else rest
    rest = PLAY_INSTEAD.sub(r"\1", TOO.sub(r"\1", NOT_THAT_ONE.sub("", rest)))  # "and remind me to email Katie too"
    return name + rest


def to_someone(text):
    """True for "type hey Sam, just following up on the website": a message, and not "type candles into Chewy"."""
    return len(text.split()) > 9 or bool(re.search(r"\b(?:i|i'm|i'll|i've|you|your|my|we|let's|me|us|hey|hi|hello|thanks|just|is|are|was|be)\b", re.sub(r"^.*?\btype\b", "", text, count=1, flags=re.I), re.I))


def with_marks(action):
    """The same, with "question mark" and "comma" turned into what they are, in the parts that are your own words."""
    kind, what = action
    if kind == "steps":
        return kind, [with_marks(step) if isinstance(step, tuple) and len(step) == 2 else step for step in what]
    if kind in ("type", "note") and isinstance(what, str) and len(what.split()) > 1:
        return kind, spoken_marks(what)
    if kind == "text" and isinstance(what, tuple) and isinstance(what[1], str) and not what[1].startswith("<"):
        return kind, (what[0], spoken_marks(what[1]), *what[2:])
    if kind == "fill" and isinstance(what, tuple) and isinstance(what[1], str):
        return kind, (what[0], spoken_marks(what[1]), *what[2:])
    return action


@one_at_a_time
def parse(text):
    text = without_filler(text) if CAN_CONTROL else text
    text = SAFARI_FIRST.sub(r"\1", text)  # "open Safari, go to Gmail, and find the email from Schwab"
    softly = CAN_CONTROL and NOT_LOUD.fullmatch(text)  # "play Luke Combs, but not too loud"
    action = parse_it(softly["p"] if softly else text)
    if softly and action and action[0] in ("spotify", "url", "video", "media", "steps"):
        remember(("volume", ("by", -15)))
        return "steps", [*(action[1] if action[0] == "steps" else [action]), ("volume", ("by", -15))]
    if CAN_CONTROL and not REWORDED and not SURE_ONLY:
        action = in_one_breath(softly["p"] if softly else text, action)
    if CAN_CONTROL and not action:
        action = videos.after_all(BY_NAME.sub("", text), bool(BY_NAME.match(text))) or inside.second_look(BY_NAME.sub("", text)) or inside.of_yours(BY_NAME.sub("", text)) or wording.about_the_top_one(own_words(text))
    elif CAN_CONTROL and only_a_guess(action, text):  # "open up my account page": the site's own, before any tab called that
        action = inside.second_look(BY_NAME.sub("", text)) or inside.of_yours(BY_NAME.sub("", text)) or action
    if action and action[0] == "steps" and action[1][0][0] == "video" and all(step == action[1][0] for step in action[1]):
        action = action[1][0]  # "I'll watch this later, save it"
    if CAN_CONTROL and any(map(videos.not_a_search, action[1] if action and action[0] == "steps" else [action])):
        return None  # "play this on the speaker"
    if CAN_CONTROL and any(map(videos.newest_in_the_mail, action[1] if action and action[0] == "steps" else [action])):
        return None
    action = wording.on_those_days(own_words(text), action) if CAN_CONTROL else action
    if CAN_CONTROL and action and action[0] == "text" and re.search(r"(?:,|\b(?:and|then))\s+(?:then |also )*(?:text|message) (?:my \w+|mom|dad|[A-Z]\w+)\b", str(action[1][1])):
        return None  # "text Casey happy new year and then text mom the same thing": two of them
    if CAN_CONTROL and any(step and step[0] == "url" and A_SEARCH_FOR.search(str(step[1])) and ONE_OF_A_LIST.search(search_words(step)) for step in (action[1] if action and action[0] == "steps" else [action])):
        number = [picking.on(re.sub(r"\+", " ", search_words(step)).join(("play ", ""))) if step[0] == "url" and ONLY_ONE_OF_THEM.fullmatch(search_words(step)) and re.search(rf"\b(?:play|open|watch|click|put on|show me|check out|go to|pull up)\b[^,]{{0,12}}{re.escape(search_words(step))}", text, re.I) else step for step in (action[1] if action[0] == "steps" else [action])]
        if all(number) and not any(step[0] == "url" and ONE_OF_A_LIST.search(search_words(step)) for step in number if A_SEARCH_FOR.search(str(step[1]))):
            return ("steps", number) if len(number) > 1 else number[0]  # "scroll down and play the fourth one"
        return None  # "photos of the first one and the menu": nobody searches the web for "the first one"
    if CAN_CONTROL and any(step and step[0] == "url" and re.search(r"/maps/dir/\?.*destination=(?:the\+)?(?:first|second|third|fourth|last|next|other|closest|nearest|best|cheapest)(?:\+(?:one|place|spot|option))?(?:&|$)", str(step[1]), re.I) for step in (action[1] if action and action[0] == "steps" else [action])):
        return None  # and there's no street called "the first one"
    if CAN_CONTROL and action and action[0] == "url" and re.search(r"q=(?:the\+)?(?:answers?|solution)\+to\+(?:it|this|that|these)(?:&|$)", str(action[1])):
        return None  # Claude can see what "this" is
    if CAN_CONTROL and action and action[0] == "steps" and any(step[0] == "url" and FOR_IT.search(str(step[1])) for step in action[1]):
        return None  # "the news for it on the right": nobody searches the web for "it"
    if CAN_CONTROL and action and action[0] in ("type", "text", "note", "fill", "steps"):
        action = with_marks(action)
    if CAN_CONTROL and action and action[0] == "url" and A_SEARCH_FOR.search(str(action[1])) and ONLY_A_PRONOUN.fullmatch(search_words(action) or "-"):
        return None  # "next one", over pictures: nobody searches for "one"
    return spots.and_answer(BY_NAME.sub("", text), action) if CAN_CONTROL else action


def parse_it(text):
    global EXACT_TAB, GUESSED
    HOW["exactly"] = HOW["sounded"] = HOW["live"] = False
    WORKED_OUT.clear()
    MEANT_IT.clear()
    EXACT_TAB = GUESSED = False
    NOTES.pop(CHART_PAGE, None)
    PRICE_OF.clear()
    text = re.sub(r"(?<=\w) (?=only prime\b)", ", ", FRAME_THEN_NAME.sub(r"\1, ", text), flags=re.I) if re.search(r"amazon", text, re.I) or "amazon." in (controls.FRONT.get("page") or "") else FRAME_THEN_NAME.sub(r"\1, ", text)
    text = PRIME_ONLY.sub(r"\1only \2", SHOW_PRIME.sub("Prime", text))
    raw = BY_NAME.sub("", text)
    text = re.sub(r"(?<=\w)[\s,]+please and thank you[\s.!]*$", "", text.replace("\u2019", "'"), flags=re.I)
    here = controls.FRONT.get("page") or ""
    if CAN_CONTROL and (SINCE_WHEN.fullmatch(text) or "docs.google.com/" in here and NOT_WHAT_IT_SAYS.search(text)):
        return None
    together = CAN_CONTROL and not REWORDED and not SURE_ONLY and ran_together(own_words(raw))
    if together:
        for step in together[1] if together[0] == "steps" else [together]:
            remember(step)
        return together
    among = CAN_CONTROL and one_of_those(own_words(raw), just_opened())
    if among:
        remember(among)
        return among
    on_this_page = CAN_CONTROL and not REWORDED and (not controls.CLAUDE_APP.search(controls.FRONT["app"]) or BY_NAME.match(text)) and wording.on_this_page(onward.plain(own_words(raw)))
    if on_this_page:
        return on_this_page
    known = CAN_CONTROL and (spots.on(raw, bool(BY_NAME.match(text))) or facts.on(raw, bool(BY_NAME.match(text))) or videos.on(raw, bool(BY_NAME.match(text))) or inside.asked(raw, bool(BY_NAME.match(text))) or price_watch.price_here(raw) or aware.asked(raw, bool(BY_NAME.match(text))) or good_manners(text) or tips.asked(raw, bool(BY_NAME.match(text))) or CAN_SWITCH and tabs.asked(raw))
    known = known or CAN_CONTROL and (not REWORDED and not SURE_ONLY and about_the_place(own_words(raw)) or two_questions(raw, bool(BY_NAME.match(text))))
    if known:
        return known if known != tips.FOR_CLAUDE_TOO else None
    if CAN_CONTROL and (BACK_THEN.search(text) or THE_SAME_THING.search(text) and not JOIN.search(text[:THE_SAME_THING.search(text).start()]) and not OPENED and not search_words(("url", here))) and not (on_charts() and re.match(r"\W*(?:show me|let me see|see|where|what|look at|pull up|do|try|now|switch|check)\b", text, re.I) and wording.first(text)):  # a chart can't be sent back to a day, and the same as what?
        return None
    if CAN_CONTROL and NEEDS_EYES.fullmatch(tidy(own_words(text))) and (BY_NAME.match(text) or not controls.CLAUDE_APP.search(controls.FRONT["app"])):
        return "look", own_words(text)
    if ABOUT_SHANNON.match(text) or HOW_IT_WORKS.match(text) or NEXT_TIME.fullmatch(text.strip()) or ME_AWAKE.search(text):
        return None
    if CAN_CONTROL and SAY_NO.fullmatch(onward.plain(raw)) and not controls.CLAUDE_APP.search(controls.FRONT["app"]):
        return "say no", onward.plain(raw)
    lesson = CAN_CONTROL and not TEACHING and (shortcuts.lesson(BY_NAME.sub("", text), bool(BY_NAME.match(text)), can_do) or lessons.about(BY_NAME.sub("", text), bool(BY_NAME.match(text))))
    if lesson:
        return lesson
    if CAN_CONTROL and onward.TO_ONE_OF_THEM.fullmatch(onward.plain(raw)) and "/maps" in controls.FRONT["page"]:
        to_it = onward.on(raw, bool(BY_NAME.match(text))) or picking.on(raw, bool(BY_NAME.match(text)))
        if to_it or not JOIN.search(raw):
            return to_it  # with more after it ("and tell me how long it takes"), each part gets its turn below
    onwards = CAN_CONTROL and not HOW["quickly"] and not THEN_DO.search(raw) and (wording.just_the_best(raw) or wording.in_the_cart(raw) or map_view.on(raw) or picking.to_it(raw) or the_same_search(raw) or onward.on(raw, bool(BY_NAME.match(text))) or picking.on(raw, bool(BY_NAME.match(text))))
    if onwards:  # "three more times", "same thing on Amazon", "how tall is he?"
        for step in onwards[1] if onwards[0] == "steps" else [onwards]:
            remember(step)
        return onwards
    whole = CAN_CONTROL and (filling.parse(own_words(text)) or (apps.here(controls.FRONT) == "Spotify" or apps.here(controls.FRONT) == "Finder" and re.match(r"(?:go |take me |get me |jump )?(?:back|forward)\b", own_words(text), re.I)) and apps.parse(raw, controls.FRONT) or spotify.parse(BY_NAME.sub("", text)))
    if whole:  # "make the subject stocks and in the message write...", "go to Spotify and search for Drake"
        for step in whole[1] if whole[0] == "steps" else [whole]:
            remember(step)
        return whole
    notice()
    see_the_chart()
    more = CAN_CONTROL and not HOW["quickly"] and (following.what_for(raw) or following.over_there(raw) or following.on_the_way(raw) or not controls.CLAUDE_APP.search(controls.FRONT["app"]) and stocks.and_its(raw, controls.FRONT))
    if more:  # "what about by train?", "and the options"
        here = stocks.in_front(controls.FRONT)
        if here and not following.MADE.get(raw):
            part, name = stocks.AND_ITS.fullmatch(raw.replace("\u2019", "'").strip(" ,.?!"))["x"], re.sub(r"\d!$", "", here.split(":")[-1])
            following.stands_for(raw, f"When does {name} report earnings" if "earnings" in part.lower() else f"Pull up the {part} on {name}")
        remember(more)
        return more
    replying = bool(plainly.REPLY.match(text)) and (not controls.FRONT["app"] or controls.SHOWING)  # "yes, close it", right after Claude asked you something
    if CAN_CONTROL:
        text = plainly.without_end(text)
        by_name = BY_NAME.match(text)
        if by_name or not replying and not controls.CLAUDE_APP.search(controls.FRONT["app"]):
            text = "Shannon, " + plainly.without_start(text[by_name.end():]) if by_name else plainly.without_start(text)
    action, settled = exactly(text)
    if settled:
        if action and action[0] not in ("leave it", "every", "routines"):
            remember(action)
        return action
    if CAN_CONTROL and not replying and (not action or search_words(action)) and not outings.IN_TROUBLE.search(text):
        action = plainer(text, action) or action
    if CAN_CONTROL and action and action[0] == "url" and "tbm=nws" in str(action[1]):  # "any news on him sale?"
        better = spelled_right(own_words(text))
        action = better != own_words(text) and exactly(better)[0] or action
    if not action and not replying and CAN_CONTROL and (BY_NAME.match(text) or not controls.CLAUDE_APP.search(controls.FRONT["app"])):
        better = None if SURE_ONLY else in_other_words(text)
        if better:
            return better
    if not action and not replying and not SURE_ONLY:
        action = at_a_guess(text)
        GUESSED = bool(action)
    if action and action[0] == "url" and re.search(r"[?&]q=(?:(?:\w+\+)?news\+(?:about|on|for)\+(?:it|that|this|them|him|her)(?:&|$)|(?:the\+)?(?:their|its|his|her)\+\w+(?:\+\w+)?(?:&|$))", str(action[1])):
        action = None  # nothing says what "it" is
    if not action and CAN_CONTROL and not HOW["quickly"]:  # not while choosing between guesses: "Thanks" could sound like a site
        action = following.on(raw) or just_a_name(text)
    for step in action[1] if action and action[0] == "steps" else [action]:
        remember(step)
    return action


COULD_BE_A_WORD = set(  # said alone, these could mean something else
    """apartments apple athletic atlantic booking canvas dell delta dicks fred futures gemini genius guardian handshake indeed innovator kayak masters medium meetup nitrogen notion orion peacock pandora sec target threads ups verge watchlist
    watchlists wired x axios altruist realtor premium cash app home games preview keynote finder books podcasts contacts clock numbers pages journal chess freeform chase unity shell phone uber lyft
    kick sling pluto regal kindle economist fortune guardian ringer connections thesaurus discover ally breeze sleeper underdog rivals united polygon stripe azure gusto copilot lovable suno kraken binance whoop achievable greyhound avis medicare workday""".split()) | {"the fed", "first trust", "right capital", "e money", "blue sky", "cash app", "find my", "the masters"}


def just_a_name(text):
    """"YouTube", "MNQ", "the heat map", with nothing around it: that's enough to open it. Not in Claude, and not right after an answer of Claude's, where it could be your reply."""
    name = tidy(BY_NAME.sub("", text))
    if not name or not controls.FRONT["app"] or controls.CLAUDE_APP.search(controls.FRONT["app"]) or controls.SHOWING or text.rstrip().endswith("?") or len(name.split()) > 5:
        return None
    plain = re.sub(r"^(?:my|the) ", "", simple_name(name))
    if plain in COULD_BE_A_WORD or simple_name(name) in COULD_BE_A_WORD:
        return None
    if re.fullmatch(r"(?:the )?[A-Z][A-Z0-9]{1,4}", name) and (plain in vocab.MARKETS or name in KNOWN_SYMBOLS):
        return open_charts([SYMBOLS.get(plain, name)], None)
    if plain in vocab.SITES or plain in installed_apps() or plain in ("email", "charts", "downloads", "messages", "calendar"):
        return one("open " + {"email": "my email", "charts": "my charts"}.get(plain, re.sub(r"^(The|My) ", lambda m: m[0].lower(), name)))
    if plain not in SITES and name[:1].isupper() and not name.lower().startswith(("my ", "the ")) and not any(word in lessons.PLAIN_WORDS or shopping.everyday(word) for word in plain.split()):
        symbol = one_market(name)
        if symbol:
            return open_charts([symbol], None)
    if site_in_front() == "youtube" and 2 <= len(name.split()) <= 3 and all(word[:1].isupper() for word in name.split()) and plain.split()[0] in vocab.FIRST_NAMES:
        return "url", search_site("youtube", name)  # "Rick Shiels"
    return None


CHANGED = re.compile(  # "Nvidia, I mean Tesla", "five minutes, no, ten"
    r"(?:[\s,.;:\-\u2013\u2014]+(?:(?:uh|um|oh|oops|whoops|ah|er|well|okay|ok)[\s,.]+)*(?:(?:no|wait|sorry|actually|oh)[\s,.]+)*(?:no wait|wait no|i mean(?:t)?(?: to say)?|or rather|(?:actually )?make (?:that|it)(?= (?:the |a |an )?[\w$&]+(?: [\w$&]+){0,2}$)|scratch that|correction|no no|actually no|no actually|wait actually|sorry i mean(?:t)?|excuse me)"
    r"|\s*[,.;:\u2013\u2014]+\s*(?:(?:uh|um|oh|oops|whoops|ah|er|well|okay|ok)[\s,.]+)*(?:no|nope|sorry|actually|wait|rather|oops|whoops|not that))(?:[\s,.]+(?:no|wait|sorry|actually|i mean(?:t)?|make that|rather|uh|um))*[\s,.:]+(?=\S)", re.I)
WORD_FOR_WORD = re.compile(r"(?:type|text|note|message|tell|ask|say|write|make a note|take a note|dictate|send|claude|(?:in|for) the (?:message|body|email|reply|note|comment) (?:say|put|write|type))\b", re.I)  # everything after these is yours
ORDER = re.compile(rf"(?:{'|'.join(ORDINALS)}|last|next|previous|\d+(?:st|nd|rd|th))$", re.I)
AMOUNT = re.compile(rf"(?:\d[\d.,:]*%?|{controls.NUMBER}|half|hourly|daily|weekly|monthly|yearly|left|right|top|bottom|up|down|first|second|third)$", re.I)
BROKEN_OFF = re.compile(r"\b(?:a|an|the|to|of|my|for|in|on|at|up|with|um|uh|er|this|that|is|me|you|can|go|pull|open)$|[\-\u2013\u2014]$|\.\.$", re.I)


def started_over(text):
    """"Pull up a, pull up a chart of Nvidia": only the second try counts."""
    words = text.split()
    plain = [word.strip(",.?!;:-\u2013\u2014").lower() for word in words]
    for same in range(min(5, len(words) // 2), 1, -1):
        for again in range(same, same + 3):
            if plain[:same] == plain[again : again + same] and len(words) > again + same and (again == same or BROKEN_OFF.search(words[again - 1].rstrip(",.?!;:"))):
                return " ".join(words[again:])
    return text


def mind_changed(text):
    """What you ended up asking for, in one plain sentence, when you changed your mind halfway: "a chart of Nvidia, I mean Tesla". The same text if you didn't."""
    by_name = BY_NAME.match(text)
    front, said = (text[: by_name.end()], text[by_name.end():]) if by_name else ("", text)
    said = started_over(said)
    places = [match for match in CHANGED.finditer(said) if match.start() > 2 and not re.search(r"\b(?:and|then|now|please|just|to|you|can|could|or)$", said[: match.start()], re.I)]
    if not places or WORD_FOR_WORD.match(own_words(said)):
        return front + said if said != text[len(front):] else text
    before, after = said[: places[-1].start()].strip(" ,.;:-"), re.sub(r"[\s,]+instead$", "", said[places[-1].end():].strip(" ,.?!"), flags=re.I)
    if CHANGED.search(before):
        before = own_words(mind_changed(before))  # twice in one breath
    if not after or len(after.split()) > 12:
        return text

    def reads(words):
        return one(words) or understood(own_words(words), bool(by_name))

    def searching(action):  # just a web search for the words, which anything can be
        return bool(action) and action[0] == "url" and str(action[1]).startswith("https://www.google.com/search?") and "&" not in action[1]

    def kind(action):
        return action and ("page" if action[0] in PAGES else action[0], str(action[1][0] if action[0] in PAGES[1:] else action[1]).startswith(CHART_PAGE) if action[0] in PAGES else "")

    first = reads(before)
    if len(before.split()) > 16 or not first and (not TELLS_IT_TO.match(own_words(before)) and not CHART.search(before) or len(before.split()) < 2):
        return text  # it's something you're telling Claude
    if first and re.match(r"(?:make|switch|change|set|put) (?:it|that)\b", after, re.I) and kind(first) == ("page", True):
        return f"{front}{before} and {after}"  # "pull up Nvidia. Actually, make it the hourly"
    if TELLS_IT_TO.match(own_words(after)):
        return front + after if reads(after) else text  # "go to Amazon, no wait, go to Target"
    old, new = before.split(), after.split()
    if re.fullmatch(r"ones?", new[-1], re.I) and len(new) > 1 and ORDER.match(new[-2]):  # "the first tab, I mean the second one"
        new[-1] = old[-1]
    tries = []
    if len(new) <= 3 and AMOUNT.match(new[-1]):  # "a five minute timer, no, ten"
        tries += [[*old[: at - (len(new) - 1 if new[0].lower() == "the" and at and old[at - 1].lower() == "the" else 0)], *new, *old[at + 1 :]] for at in range(len(old) - 1, 0, -1) if AMOUNT.match(old[at])]
    tries += [[*old[: len(old) - many], *new] for many in dict.fromkeys((min(len(new), len(old) - 1), *range(1, len(old)), 0))]
    for words in tries[:12]:
        action = reads(" ".join(words))
        if action and action != first and (not searching(action) or searching(first)) and (not first or kind(action) == kind(first)):
            return front + " ".join(words)
    return text


NOT_THIS = re.compile(r"^(?P<x>\S.+?)(?:\s*[,.;]\s*(?:and |but )?not |\s+(?:and|but) not | instead of | rather than )(?:(?:the|a|my|on|to|in|go(?:ing)? to|open(?:ing)?|pull(?:ing)? up) )*[\w'&.$]+(?: [\w'&.$]+){0,3}$", re.I)  # "pull up Tesla, not Nvidia"


def without_the_other(text):
    """"Go to the second tab, not the first" -> "go to the second tab"."""
    match = NOT_THIS.match(text.strip(" ,.?!"))
    said = own_words(match["x"]) if match else ""
    return match["x"] if said and TELLS_IT_TO.match(said) and not WORD_FOR_WORD.match(said) and one(match["x"]) else text


NOT_TO = re.compile(  # "don't close that", "I didn't say Amazon", "you don't need to open it"
    r"^(?:(?:no|nope|wait|whoa|woah|hey|hold on|stop|ok|okay|oh|actually|please|well|but|and|so|yeah|yo|dude|bro|man|then|now|shannon)[\s,.!]+)*"
    r"(?P<how>(?:please )?(?:do not|don't|dont|never)(?: (?:you dare|ever|even|just|please|actually|go ahead and|go and|try to|try and|start))*"
    r"|i (?:didn't|did not|never) (?:say|said|mean|meant|ask|asked|tell|told|want|wanted)(?: for)?(?: you)?(?: to)?"
    r"|i (?:don't|do not) (?:want|need)(?: you)? to|i'd rather (?:you )?(?:not|didn't|don't)|(?:you )?(?:don't|do not|didn't|did not) (?:have|need) to|(?:there's |there is )?no need to|(?:you )?(?:should not|shouldn't)(?: have)?)"
    r"\s+(?P<x>(?!(?:let me |you |let us )?forget\b|(?:mind|you|we|i|they|he|she|it|worry|know|think|care|see|like|have|need|want|understand|get it|believe|be|trust|gonna|going|let)\b)\S.*)$", re.I)
SECOND_THOUGHT = re.compile(r"^(?P<x>.+?)(?:\s*[,.;]\s*|\s+(?=(?:just|but|instead)\b))(?:(?:just|but|instead|only|rather|and|i (?:want|need|meant|said)(?: you)?(?: to)?|please|you can|can you|let's)[\s,]+)*(?P<y>\S.*)$", re.I)  # "don't close it, minimize it"
TAKES_BACK = {("media", "pause"): ("media", "play"), ("media", "play"): ("media", "pause"), ("media", "next"): ("media", "previous"), ("media", "previous"): ("media", "next"), ("volume", ("mute", True)): ("volume", ("mute", False)), ("volume", ("mute", False)): ("volume", ("mute", True)), ("close", ("", 1, "current")): ("browser", "reopen")}


def taken_back(action):
    """What puts things back the way they were, for the ones where that's certain."""
    try:
        usual = TAKES_BACK.get(action)
    except TypeError:
        usual = None
    kind = action[0]
    if kind == "spotify":
        return spotify.taken_back(action)
    if kind == "price watch" and action[1][0] in ("set", "instead"):
        return "price watch", ("stop", action[1][1])
    if kind in ("reminder", "reminder moved"):
        return "reminder off", tuple(action[1][-2:])
    if kind == "list" and action[1][0] == "add":
        return "list", ("undo", *action[1][1:])
    if kind in ("window", "side by side") and action[1][0] not in ("other screen", "back"):
        return ("bring back", None) if action[1][0] == "minimize" else ("window", ("back", None))
    return usual or controls.opposite(action) or (("tab", ("back", [], None)) if kind in ("tab", "click", *PAGES) else ("last app", None) if kind == "app" else ("timers", ("cancel", "<last>")) if kind in ("timer", "later") else ("routines", ("stop", "<last>")) if kind == "every" else None)


NEVER_MIND_THAT = re.compile(r"^(?:(?:no|nope|wait|stop|oh|ok|okay|shannon|please)[\s,.!]+)*(?:don't|do not)[.,!]+\s+(?=\S)", re.I)  # "No, don't. Go to Amazon."
BUT_NOT = re.compile(  # "open Spotify but don't play anything". It wasn't going to
    r"^(?P<x>(?!(?:type|text|note|message|tell|ask|say|write|remind|make a note|dictate|add|copy)\b)\S.{4,80}?)[\s,.]+(?:(?:but|and|just|though|only|please)[\s,]+)*(?:(?:don't|do not) (?:actually |even |go and |try to )?(?:play|open|click|start|do|press|buy|order|book|close|switch|change|touch|leave|move|scroll|read|sign|add|pick|choose|select)|without (?:actually |even )?(?:playing|opening|clicking|starting|doing|pressing|buying|ordering|booking|closing|switching|changing|touching|leaving|moving|scrolling|reading|signing|adding))\b(?: [\w']+){0,6}$", re.I)
TELLS_IT_TO = re.compile(r"^(?:remind|cancel|get|give|check|jump|head|directions|show|bring|move|open|pull|bring|go|search|look|google|find|play|pause|stop|close|turn|scroll|click|press|hit|tap|put|set|show|take|read|skip|start|switch|type|mute|quit|hide|minimize|maximize|make|use|add|zoom|refresh|reload)\b", re.I)


def told_not_to(text):
    """("leave it", None) for "don't close that", or what undoes it if Shannon just did. False when nobody said "don't", and None when it's something for Claude."""
    said = own_words(even_out(text))
    said = re.sub(r"\b(don't|do not)$", r"\1 do that", said, flags=re.I) if len(said.split()) <= 4 else said  # just "Don't!"
    match = NOT_TO.match(said)
    if not match or re.match(r"do not disturb\b|i (?:didn't|did not) mean to close (?:that|this|it|the)\b", said, re.I) or CAN_CONTROL and any(part(said) for part in (controls.staying_awake, controls.while_talking, controls.answers_shown, controls.aloud)) or re.search(r"\bwhen(?:ever)? (?:i|my (?:mac|computer|laptop)) (?:log|sign|start|turn|boot|restart)|\bat (?:login|startup|boot)\b", said, re.I):
        return False
    by_name = bool(BY_NAME.match(text))
    if CAN_CONTROL and controls.CLAUDE_APP.search(controls.FRONT["app"]) and not by_name and not controls.ON_YOUR_MAC.search(said):
        return None  # you're talking to Claude
    when, last = DID[-1] if DID else (0, None)
    last = last[1][-1] if last and last[0] == "steps" else last
    just_did = last if time.time() - when < 60 else None
    asked = match["x"].strip(" ,.?!")
    if re.fullmatch(r"(?:do|done|did) (?:that|it|this|anything)(?: again)?|(?:that|this|it)", asked, re.I):
        return (just_did and taken_back(just_did) or ("leave it", None)) if just_did or by_name else None
    denied = bool(re.match(r"i (?:didn't|did not|never)\b", match["how"], re.I))  # "I didn't say..."
    more = SECOND_THOUGHT.match(asked)
    if more:  # "don't close it, just minimize it"
        rest = re.sub(r"[\s,]+instead$", "", more["y"], flags=re.I)
        instead = just_did and denied and corrected(f"I meant {rest}") or one(rest) or understood(rest, by_name)
        return instead if instead and (denied or TELLS_IT_TO.match(more["x"])) else None
    if len(asked.split()) > 10:
        return None
    meant = one(asked) or understood(asked, by_name)
    if denied and just_did and len(asked.split()) <= 4 and (not meant or not TELLS_IT_TO.match(asked)):
        return taken_back(just_did) or ("leave it", None)  # "I didn't say Amazon"
    if not meant:
        return None
    if just_did and just_did[0] == meant[0] and (just_did == meant or meant[0] in (*PAGES, "tab", "click", "app", "scroll", "volume", "close")):
        return taken_back(just_did) or ("leave it", None)
    return "leave it", None


TEACHING = False  # True while checking what a shortcut would do
CLEARLY = True  # False when the speech model wasn't sure of what it heard. voice.py sets this.
GUESSED = False  # True when the last command was worked out from its sound
SHORT_REPLY = re.compile(r"^(?:(?:yes|yeah|yep|no|nope|not|ok|okay|sure|thanks?|thank you|please|right|great|good|nice|cool|perfect|awesome|got it|come on|stop it|only|never|sorry|hello|hi|hey|bye|wait|why|how|what|who|i|we|you|he|she|they|it's|that's|this is|let's|don't|do|does|is|are|was|and|but|so|because|if|maybe|actually|well)\b.*)$", re.I)
ALOUD = []  # (its sound, the phrase), filled the first time it's needed


def by_ear(text):
    """A short command the speech model misheard: "hide the sap" -> "hide this app". Only when nothing else fits."""
    plain = tidy(text).lower()
    if CLEARLY or not CAN_CONTROL or controls.CLAUDE_APP.search(controls.FRONT["app"]) or not 1 <= len(plain.split()) <= 7 or SHORT_REPLY.match(plain) and not re.match(r"(?:we|you) (?:open|re)", plain) or text.rstrip().endswith("?"):
        return None
    if not ALOUD:
        ALOUD.extend((sounds.sounds(phrase), phrase) for phrase in re.sub(r"\s*\n", "", vocab.HEARD_LIKE).split("|"))
    number = re.search(r"\d+", plain)
    said = sounds.sounds(re.sub(r"\d+", "0", plain))
    if len(said) < 5:
        return None
    ranked = sorted((sounds.distance(said, sound, 0.25 * max(len(said), len(sound))) / max(len(said), len(sound)), phrase) for sound, phrase in ALOUD if ("0" in sound) == bool(number) and abs(len(sound) - len(said)) <= 4)
    if not ranked or ranked[0][0] > (0.2 if len(said) > 5 else 0.12):
        return None

    def action(phrase):
        return controls.control(phrase.replace("0", number.group()) if number else phrase, app_named)

    best = action(ranked[0][1])
    rival = next((away for away, phrase in ranked[1:6] if action(phrase) != best), 1)
    return best if rival - ranked[0][0] >= 0.05 else None


CLOSES = re.compile(r"^(?:close|quit|hide everything|delete)\b")


def near_commands(guesses, most=24):
    """Short commands that sound close to any of these guesses: [(how far off, the command)]. ears.py checks them against what you actually said."""
    if not CAN_CONTROL or controls.CLAUDE_APP.search(controls.FRONT["app"]):
        return []
    plain = [tidy(guess).lower() for guess in guesses]
    plain = [guess for guess in plain if guess and len(guess.split()) <= 9]
    numbers = list(dict.fromkeys(n for guess in plain for n in re.findall(r"\d+", guess)))[:3] or ["10"]
    if len(ALOUD) < 10:
        ALOUD.extend((sounds.sounds(phrase), phrase) for phrase in re.sub(r"\s*\n", "", vocab.HEARD_LIKE).split("|"))
    mine = [(sounds.sounds(f"{verb} {name}"), f"{verb} {name}") for name in dict.fromkeys(app for guess in plain for app in apps_like(guess)) for verb in ("open", "close", "quit", "hide", "switch to")]
    near = {}
    for said in {sounds.sounds(re.sub(r"\d+", "0", guess)) for guess in plain}:
        for sound, phrase in ALOUD + mine:
            longest = max(len(said), len(sound), 1)
            if abs(len(said) - len(sound)) <= max(2, 0.4 * longest):
                away = sounds.distance(said, sound, 0.42 * longest) / longest
                if away <= 0.4:
                    near[phrase] = min(away, near.get(phrase, 1))
    ranked = sorted((away, phrase) for phrase, away in near.items())[:most]
    return [(away, phrase.replace("0", number)) for away, phrase in ranked for number in (numbers if "0" in phrase else [""])]


A_CHART = re.compile(r"\b(?:charts?|graphs?|stocks?|ticker|candles?|on trading ?view|(?:chat|shot|trap|start|chart?|chard|cart|charge|chance|choice|shard|sharp|short|chartered) (?:of|for|at)|on the (?:\d+|five|fifteen|one|hourly|daily|weekly|four)\b)", re.I)
TO_A_CHART = ("Now {}", "Make it {}", "Switch it to {}", "Go to {}", "Show me {}", "Let me see {}", "Pull up {}", "What about {}", "Pull up a chart of {}", "Pull up {} on the 5 minute")
SPELLED = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL NFLX AMD INTC MU QCOM TXN CRM ADBE IBM CSCO ARM SMCI DELL MRVL AMAT LRCX KLAC ASML TSM PLTR SNOW CRWD PANW NET DDOG ZS SHOP UBER LYFT ABNB DASH RBLX COIN HOOD SOFI PYPL MSTR MARA RIOT
JPM BAC WFC GS MS MA AXP KO PEP MCD SBUX NKE DIS WMT COST TGT HD CVS UNH LLY JNJ PFE MRNA NVO ABBV MRK XOM CVX OXY CAT DE GE BA LMT RTX GM RIVN LCID NIO BABA SNAP PINS SPOT RDDT DKNG GME AMC CVNA AFRM UPST CHWY PLUG ENPH FSLR CCL NCLH RCL DAL UAL AAL VZ TMUS
SPY QQQ IWM DIA VOO VTI ARKK TQQQ SQQQ SOXL SOXS SPXL UVXY VXX SMH XLF XLE XLK XLV GLD SLV GDX USO UNG TLT HYG IBIT ES NQ YM RTY MES MNQ MYM M2K CL MCL NG GC MGC SI HG ZB ZN SPX NDX VIX DXY RUT DJI BTC ETH SOL XRP IONQ RGTI QBTS QUBT MNST CLF SPCE""".split()  # what people spell out loud
CHART_PHRASES = {}  # {the favorites: [(the sentence, the symbol)]}
LETTERS_ALOUD = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "ay bee see dee ee eff gee aitch eye jay kay ell em en oh pee queue are ess tee you vee double_you ex why zee".split()))
SAID_AS_WORDS = {"SPY", "META", "COIN", "SNAP", "PLUG", "HOOD", "SOFI", "GOLD", "ARM", "CAT", "SHOP", "UBER", "ROKU", "GLD", "OIL", "ON", "NOW", "OPEN", "I", "A"}


@lru_cache(8000)
def aloud(text):
    """How it sounds, two ways: as it's written, and with the tickers read out letter by letter. "MCL" is "em see ell", which is how it turns into "himself"."""
    spelled = re.sub(r"\b[A-Z]{1,5}\b", lambda m: m[0] if m[0] in SAID_AS_WORDS else " ".join(LETTERS_ALOUD[letter] for letter in m[0]).replace("_", " "), text)
    return tuple(dict.fromkeys((sounds.sounds(text), sounds.sounds(spelled))))


def apart_by_ear(one, other, most=0.7):
    """How different two sentences sound, from 0 to 1."""
    return min(sounds.distance(a, b, most * max(len(a), len(b), 1)) / max(len(a), len(b), 1) for a in aloud(one) for b in aloud(other))


def chart_phrases():
    """Every short way of asking for one of your usual charts."""
    names = lessons.favorites()
    key = tuple(names.items())
    if key not in CHART_PHRASES:
        CHART_PHRASES.clear()
        CHART_PHRASES[key] = [(way.format(name), symbol) for way in TO_A_CHART for symbol, name in names.items()]
    return CHART_PHRASES[key]


def charts_like(text, most=4):
    """Your usual charts that sound like the one named here, for when it wasn't that one: [(how far off, the sentence with the other one in it)]."""
    done = would_do(text)
    page = str(done[1]) if done and done[0] == "url" else ""
    symbol = parse_qs(page.partition("?")[2]).get("symbol", [""])[0] if page.startswith(CHART_PAGE + "?") else ""
    words = text.split()
    spot = symbol and next(((i, i + size) for size in range(1, min(5, len(words)) + 1) for i in range(len(words) - size + 1) if one_market(" ".join(words[i : i + size]).strip(" .,?!")) == symbol), None)
    if not spot:
        return []
    heard = " ".join(words[slice(*spot)]).strip(" .,?!")
    near = sorted((apart_by_ear(heard, name, 0.5), name) for its, name in lessons.favorites().items() if its != symbol)
    return [(away, " ".join([*words[: spot[0]], name, *words[spot[1] :]])) for away, name in near[:most] if away <= 0.45]


def ways_heard(guesses):
    """The ways of asking that these guesses start like: "Switch it to {}" for "switch it to item 1". At most two."""
    found = {}
    for guess in guesses:
        said = f" {re.sub(r'[^a-z0-9]+', ' ', guess.lower()).strip()} ".replace(" five ", " 5 ").replace(" minutes ", " minute ")
        fits = []
        for way in TO_A_CHART:
            before, after = (part.strip().lower() for part in way.split("{}"))
            if said.startswith(f" {before} ") and (not after or re.search(r" (?:on |in |under )?(?:the )?5 minute $", said)):
                fits.append(way)
        if fits:
            longest = max(len(way) for way in fits)
            found.update({way: None for way in fits if len(way) == longest})
    return list(found)[:2]


def spelled_phrases(guesses):
    """The same ways of asking, with the tickers people spell out: "Switch it to IWM"."""
    return [(way.format(name), TICKERS.get(name, name)) for way in ways_heard(guesses) for name in SPELLED]


A_NAMED_CHART = re.compile(  # what comes before a company, its name, and what comes after
    r"^(?P<a>.*?\b(?P<c>charts?|graphs?|chat|shot|trap|start|char|chard|cart|charge|chance|choice|shard|sharp|short|chartered) (?:of|for|on|from|at) (?:the )?)(?P<n>\S.*?)(?P<z>(?: on trading ?view)?[.?!,]*)$"
    r"|^(?P<a2>(?:.*\b(?:up|me|see|open|now|it|to|about|at) )?(?:the |a )?)(?P<n2>\S.*?)(?P<z2>(?: (?:in|of the|and|on the))? (?:charts?|chop|chat|on trading ?view)[.?!,]*)$", re.I)
WAYS_TO_A_CHART = ("Pull up a chart of {}", "Show me a chart of {}", "Open the chart for {}", "Let me see the {} chart", "Pull up {} on TradingView")
SAID_ALOUD = {"3M": "three em", "L3Harris": "ell three harris", "AT&T": "A T and T", "PG&E": "P G and E", "M&T Bank": "M and T bank", "S&P Global": "S and P global", "C.H. Robinson": "C H robinson", "J.B. Hunt": "J B hunt", "D. R. Horton": "D R horton", "A. O. Smith": "A O smith"}


@lru_cache(maxsize=1)
def big_ones():
    """[(the ways it sounds, its name, its ticker)] for the biggest companies."""
    found = [(name, one_market(name)) for name in companies.BIG]
    return [(aloud(SAID_ALOUD.get(name, name)), name, symbol) for name, symbol in found if symbol]


@lru_cache(maxsize=8)
def in_a_sentence(way):
    return [(aloud(way.format(SAID_ALOUD.get(name, name))), name, symbol) for _, name, symbol in big_ones()]


def named_phrases(guesses, most=12):
    """The same sentences with the big companies that sound most like what it heard: "a chart of comments" -> "a chart of Cummins". [(the sentence, the ticker)]."""
    found, as_said = {}, False

    def add(phrase, away, symbol):
        if away < found.get(phrase, (1,))[0]:
            found[phrase] = away, symbol

    for guess in guesses:
        match = A_NAMED_CHART.match(guess.strip())
        if not match:
            continue
        before, name, after = (match["a"].replace(match["c"], "chart"), match["n"], match["z"]) if match["n"] else (match["a2"], match["n2"], " chart" if re.search(r"ch[ao][rt]?[pt]?s?\W*$", match["z2"], re.I) else " on TradingView")
        if len(name.split()) > 6:
            continue
        plainly_said = real_words(name) and bool(re.match(r"(?:my|our|your|this|that|these|those|his|her|their|some|all|each|every|what|how|an?) ", name, re.I))  # "a chart of my progress"
        the_something = re.search(r"\bthe $", before, re.I) and real_words(name)  # "a chart of the data"
        as_said = as_said or plainly_said or bool(the_something)
        if the_something:
            continue
        before = re.sub(r"\bthe $", "", before, flags=re.I)
        heard = aloud(re.sub(r"^(?:an?|the) ", "", name))
        near = sorted((min(sounds.distance(a, b, 0.5 * max(len(a), len(b), 1)) / max(len(a), len(b), 1) for a in heard for b in ways), called, symbol) for ways, called, symbol in big_ones())[:8]
        for away, called, symbol in near:
            if away <= (0.12 if plainly_said else 0.5):
                add(f"{before}{called}{after}", away, symbol)
    if not as_said and min((away for away, _ in found.values()), default=1) > 0.2:  # "full of the chart of a ralto": the words around the name got mangled too
        for guess in guesses[:2]:
            heard = aloud(guess)
            for way in WAYS_TO_A_CHART:
                near = sorted((min(sounds.distance(a, b, 0.3 * max(len(a), len(b), 1)) / max(len(a), len(b), 1) for a in heard for b in ways), called, symbol) for ways, called, symbol in in_a_sentence(way))[:4]
                for away, called, symbol in near:
                    if away <= 0.3:
                        add(way.format(called), away + 0.1, symbol)
    return [(phrase, symbol) for phrase, (_, symbol) in sorted(found.items(), key=lambda one: one[1][0])[:most]]


ODDLY = re.compile(r"\b(?:in|an|on|to|a|and|am|I'm|I'm in|at) [A-Z]{1,4}[.,?!]?(?: (?:on|in|under) (?:the |a )?(?:5|five)[\s-]minutes?)?[.?!]?$")  # nobody says "make it in Q"


SAYS_CHART = re.compile(r"\b(?:pull|show|open|bring|see|give|get|put|look|take)\b.*\b(?:(?:charts?|graphs?) (?:of|for) \S|on trading ?view\W*$)", re.I)


def by_company(guesses, choice, already):
    """The sentences with a big company in them that sounds like what it heard, and a note of which those are."""
    named = [(min(apart_by_ear(guess, phrase) for guess in guesses), phrase, symbol, False) for phrase, symbol in named_phrases(guesses)]
    name = A_NAMED_CHART.match(choice.strip())
    A_NAME_ITSELF["words"] = bool(name) and real_words(name["n"] or name["n2"])
    name = norm((name["n"] or name["n2"]) if name else "")
    BY_NAME_ALONE.clear()
    A_NAME_ITSELF["is"] = bool(name) and (name in SYMBOLS or name.upper() in TICKERS or bool(companies.exactly(name)))  # whether what it heard is a name by itself. "EcoStar" isn't
    for _, phrase, _, _ in named:
        if phrase not in already:
            found = A_NAMED_CHART.match(phrase)
            BY_NAME_ALONE[phrase] = sum(len(word) > 1 for word in re.findall(r"[A-Za-z]+", (found["n"] or found["n2"]) if found else ""))
    return named


JUST_A_CHART = re.compile(r"(?:.*\b)?(?:charts?|graphs?|tradingview)[\s.?!,]*", re.I)  # "Pull up a chart", with no name after it


def near_charts(guesses, choice):
    """What you may have asked for, with a chart in it: ("nothing", "letters", "oddly", "a video" or "another": what Shannon makes of what it heard, [(how far off by ear, the sentence, the chart, is it one of your usual ones)]). An empty list when it's clearly about something else."""
    BY_NAME_ALONE.clear()
    if not CAN_CONTROL or not guesses:
        return "", []
    def put_back(near, change):
        """The same sentences with the part that was taken out."""
        BY_NAME_ALONE.update({change(phrase): size for phrase, size in list(BY_NAME_ALONE.items())})
        return [(away, change(phrase), symbol, yours) for away, phrase, symbol, yours in near]

    when, what = the_time_first(choice)
    if when:  # "At 9:25, pull up a min-Q": the same, for the part after the time
        made_of, near = near_charts([the_time_first(guess)[1] for guess in guesses], what)
        return made_of, put_back(near, lambda phrase: f"{when}{phrase[:1].lower()}{phrase[1:]}")
    what, frame = the_frame_last(choice)
    if frame:  # "Pull up a main queue on the one minute"
        made_of, near = near_charts([the_frame_last(guess)[0] for guess in guesses], what)
        return made_of, put_back(near, lambda phrase: phrase + frame)
    inside = FRAME_INSIDE.search(choice)
    if inside:  # "Pull up a 15-minute chart of them in queue"
        without = [FRAME_INSIDE.sub(r"\g<a> \g<c>", each) for each in (*guesses, choice)]
        made_of, near = near_charts(without[:-1], without[-1])
        return made_of, put_back([one for one in near if A_CHART_OF.search(one[1])], lambda phrase: A_CHART_OF.sub(rf"a {inside['f']} \1", phrase, count=1))
    in_claude = bool(controls.CLAUDE_APP.search(controls.FRONT["app"]))
    about_charts = on_charts() and not in_claude
    done = would_do(choice)
    done = None if done and done[0] == "refuse" and "no stock for" in str(done[1]) else done  # "a chart of Chanel" could be Ciena
    page = done[1] if done and done[0] == "url" else ""
    searching = page.startswith(("https://www.google.com/search?", "https://www.youtube.com/results?"))
    if in_claude or not about_charts and (searching or not A_CHART.search(choice)):  # "a chart of a main queue" is a web search so far
        made_of, near = near_your_charts(guesses, choice)
        if not SAYS_CHART.search(choice) or done and not searching and not page.startswith(CHART_PAGE) or cancelled(choice):
            return made_of, near
        heard = lessons.names_in(done) if page.startswith(CHART_PAGE) else []
        if any(symbol in lessons.favorites() for symbol in heard):
            return made_of, near
        return made_of or ("another" if heard else "nothing"), near + by_company(guesses[:6], choice, {phrase for _, phrase, _, _ in near})
    if done and not (page.startswith(CHART_PAGE) or searching and about_charts) or cancelled(choice):
        return "", []  # it's something else, and Shannon knows what
    names, sounded = lessons.favorites(), HOW["sounded"]
    heard = lessons.names_in(done) if done and page.startswith(CHART_PAGE) else []
    if any(symbol in names for symbol in heard):
        return "", []  # it's one of yours already
    made_of = "a video" if "youtube.com" in page else "just a chart" if page == CHART_PAGE and JUST_A_CHART.fullmatch(choice) else "the something" if not heard and re.search(r"\b(?:charts?|graphs?) (?:of|for) the (?P<n>[\w' ]+)", choice, re.I) and real_words(re.search(r"\b(?:charts?|graphs?) (?:of|for) the (?P<n>[\w' ]+)", choice, re.I)["n"]) else "nothing" if not heard or sounded else "letters" if any(symbol not in KNOWN_SYMBOLS for symbol in heard) else "oddly" if ODDLY.search(choice) else "another"
    guesses = guesses[:6]
    yours = dict((phrase, symbol) for phrase, symbol in chart_phrases() if about_charts or A_CHART.search(phrase))
    others = dict((phrase, symbol) for phrase, symbol in spelled_phrases(guesses) if (about_charts or A_CHART.search(phrase)) and phrase not in yours)
    near = sorted((min(apart_by_ear(guess, phrase) for guess in guesses), phrase, symbol, phrase in yours) for phrase, symbol in {**yours, **others}.items())
    most, mine = (14, 8) if made_of == "another" else (24, 16)  # it probably did mean that one, so don't spend long on it
    return made_of, list(dict.fromkeys(near[:most] + [one for one in near if one[3]][:mine] + by_company(guesses, choice, {*yours, *others})))


FRAME_INSIDE = re.compile(r"\b(?P<a>an?|the|my) (?P<f>(?:\d{1,2}|one|two|three|four|five|ten|fifteen|thirty|forty[ -]five|sixty)[\s-]?(?:minutes?|mins?|hours?)|hourly|daily|weekly|monthly) (?P<c>charts?|graphs?)(?= (?:of|for)\b)", re.I)
A_CHART_OF = re.compile(r"\b(?:a|the) (charts?|graphs?)\b", re.I)


def the_time_first(text):
    """("At 9:25, ", "pull up MNQ") for "At 9:25, pull up MNQ". ("", text) when there's no time in front."""
    plain = everyday.clock_right(text.strip())
    daily = re.match(rf"(?:{routines.DAYS}),? (?:{routines.CLOCK}|{routines.BELL}),? (?=\S+ \S)", plain, re.I)
    if daily:  # "Every weekday at 9:15, pull up in queue"
        return plain[: daily.end()], plain[daily.end() :]
    ring = everyday.BELL.match(plain)
    rest = plain[ring.end():].strip(" ,") if ring else everyday.split_time(plain)[0] if re.match(r"(?:at|in|by|around|tomorrow|tonight)\b", plain, re.I) and everyday.split_time(plain)[2] else ""
    return (plain[: len(plain) - len(rest)], rest) if rest and plain.endswith(rest) and len(rest.split()) >= 2 else ("", text)


THE_FRAME_LAST = re.compile(r"^(?P<what>\S.{4,40}?),?(?P<frame>,? (?:on|in|with) (?:to )?(?:the |a )?(?:(?:\d{1,2}|one|two|three|five|ten|fifteen|thirty|four)[\s-]?(?:minutes?|mins?|hours?)|hourly|daily|weekly|monthly)(?: (?:chart|candles?|time ?frame))?)\W*$", re.I)


def the_frame_last(text):
    """("Pull up MNQ", " on the one minute"), so the name can be checked on its own."""
    match = THE_FRAME_LAST.match(text.strip())
    if not match or re.match(r",? in (?:\d|a|one|two|three|five|ten|fifteen|thirty|four)", match["frame"], re.I):
        return text, ""  # "in ten minutes" is when
    return match["what"], re.sub(r"^,? (?:on|in|with) (?:to )?(?:the |a )?", " on the ", match["frame"], flags=re.I)


ASKING_FOR_ONE = ("Show me {}", "Pull up {}", "Pull up a chart of {}", "Show me a chart of {}")


def near_your_charts(guesses, choice):
    """The same when you're somewhere else, or in Claude: only the charts you usually open, and only when you ask to see one: "Pull up in queue" -> "Pull up NQ"."""
    done = would_do(choice)
    page = done[1] if done and done[0] == "url" else ""
    if done and not page.startswith("https://www.google.com/search?q=") or cancelled(choice) or re.match(r"(?:search|look|google|find)\b", choice, re.I):
        return "", []
    near = sorted((min(apart_by_ear(guess, phrase) for guess in guesses[:6]), phrase, symbol, True) for symbol, name in lessons.favorites().items() for phrase in (way.format(name) for way in ASKING_FOR_ONE))
    return ("elsewhere", near[:24]) if near and near[0][0] <= 0.35 else ("", [])


ASKED_ABOUT_ONE = ("What's {} at?", "Where's {} at?", "How's {} doing?", "How is {} doing?", "What's {} doing?", "Any news on {}?")
NOT_A_NAMES_START = {"on", "of", "for", "at", "to", "is", "does", "did", "what", "how", "when", "where", "news", "what's", "how's", "where's", "who", "who's"}


@lru_cache(4000)
def real_words(part):
    """True for "my mom", "Emma" and "NBC", which are something else than one of your charts. "Amias" and "them in Q" aren't words, so they're a name that got misheard."""
    letters = re.sub(r"[^A-Za-z]", "", part)
    if letters.isupper() and 2 <= len(letters) <= 5:
        return letters in companies.ACRONYMS or letters.lower() in SITES or shopping.everyday(letters)
    each = [re.sub(r"'(?:s|m|re|ll|ve|d|t)$", "", word) for word in re.findall(r"[a-z][a-z']*", part.lower())]
    return all(len(word) > 1 or word in "ai" for word in each) and all(
        word in ("a", "i", "an", "the") or word in lessons.PLAIN_WORDS or word in vocab.FIRST_NAMES or word in companies.EVERYDAY or word in companies.NOT_NAMES or shopping.everyday(word) for word in each)


def quickly(text):
    """What it would do, without looking for a store that sounds like it."""
    before, HOW["quickly"] = HOW["quickly"], True
    try:
        return would_do(text)
    finally:
        HOW["quickly"] = before


def near_questions(guesses, choice):
    """What you may have asked about one of your usual charts, when it makes no sense as heard: "How's Amias doing?" -> "How's MES doing?", "a 30 tick stop on unseal" -> "a 30 tick stop on MCL". [(how far off by ear, the sentence, the chart)]."""
    if not CAN_CONTROL or not guesses or controls.CLAUDE_APP.search(controls.FRONT["app"]) or not 1 <= len(choice.split()) <= 12 or real_words(choice) or cancelled(choice):
        return []  # when every word of it is a word, that's what you said
    done = quickly(choice)
    if done and not (done[0] == "url" and str(done[1]).startswith("https://www.google.com/search?")):
        return []
    names, found = lessons.favorites(), {}
    yours = {norm(name) for name in names.values()}
    if done and yours & set(norm(choice).split()):
        return []  # it's about one of yours already
    each = [(symbol, name, way) for symbol, name in names.items() for way in set(aloud(name))]
    for guess in list(dict.fromkeys(guesses))[:3]:
        heard = guess.split()
        if real_words(guess):
            continue
        long = max(len(sounds.sounds(guess)), 1)
        for i in range(len(heard)):
            if heard[i].lower().strip(".,?!") in NOT_A_NAMES_START:
                continue
            for size in range(1, min(4, len(heard) - i, len(heard) - 1) + 1):  # never the whole sentence
                part = " ".join(heard[i : i + size])
                mark = re.search(r"(?:'s)?[.,?!]*$", part)[0]
                part = part[: len(part) - len(mark)]
                again = re.fullmatch(r"(?:a|an|the) (\S+)", norm(part))
                again = bool(again and again[1] in yours)  # "what's a MNQ at?"
                if not part or norm(part) in yours or not again and real_words(part):
                    continue
                for sound in set(aloud(part)):
                    for symbol, name, way in each:
                        longest = max(len(sound), len(way))
                        if not sound or abs(len(sound) - len(way)) > 0.47 * longest or again and norm(name) != norm(part).split()[-1]:
                            continue
                        away = sounds.distance(sound, way, 0.47 * longest)
                        if away <= 0.47 * longest:
                            phrase = " ".join([*heard[:i], name + mark, *heard[i + size :]])
                            if phrase not in found or away / long < found[phrase][0]:
                                found[phrase] = away / long, symbol
        if len(heard) <= 6:
            for way in ASKED_ABOUT_ONE:
                for symbol, name in names.items():
                    phrase = way.format(name)
                    away = apart_by_ear(guess, phrase, 0.3)
                    if away <= 0.3 and (phrase not in found or away < found[phrase][0]):
                        found[phrase] = away, symbol
    near = sorted((away, phrase, symbol) for phrase, (away, symbol) in found.items())[:24]
    good = []
    for away, phrase, symbol in near:
        meant = len(good) < 10 and quickly(phrase)
        if meant and not (meant[0] == "url" and re.search(r"udm=28|google\.com/maps", str(meant[1]))):  # not "how much is a Tesla of gravel"
            good.append((away, phrase, symbol))
    return good


def fits_a_question(margin, lead, away):
    """The same for a question about one of your charts: how much better the recording fits it than what the speech model heard, how far ahead it is of the same thing about another chart, and how far off by ear."""
    return margin >= -32 and lead >= 1.8 and away <= 0.2


A_NAME_ITSELF = {"is": False, "words": True}  # words: what it heard is made of ordinary ones
BY_NAME_ALONE = {}  # the sentences that are only on the list because a big company's name sounds like it, and how many words that name has


def fits_a_chart(made_of, margin, lead, away, phrase=""):
    """Whether to go with that chart over what the speech model heard. margin: how much better the recording fits it than the model's own guess, with the common phrases discounted. lead: how far ahead of the next chart."""
    if phrase in BY_NAME_ALONE:  # there are 500 of those, so it has to fit well. "A chart of rainfall" is 17 short of Carnival, and real ones are rarely more than 12
        long_name = BY_NAME_ALONE[phrase] >= 2
        if made_of == "another" and A_NAME_ITSELF["is"]:  # copper is copper, unless the recording says Cooper just as clearly
            return away <= 0.25 and (margin >= -5 and lead >= 8 or long_name and margin >= -12 and lead >= 15)
        if made_of == "another":  # it took it for one, though not by its exact name
            return away <= 0.25 and margin >= -12.5 and lead >= 8
        return away <= 0.25 and (margin >= -12.5 and lead >= 2.4 or long_name and margin >= -28 and lead >= 7 or not A_NAME_ITSELF["words"] and margin >= -21 and lead >= 8)  # "insulip" is nothing, so it was a name
    if made_of == "elsewhere":  # nowhere near a chart, so it has to fit well, or sound just like it. The closest of 188 traps ("show me the sale") was 4 short
        return lead >= 1 and (margin >= -18 and away <= 0.2 or margin >= -27 and away <= 0.1)
    least, ahead, by_ear = {"nothing": (-26, 1, 0.25), "just a chart": (-9, 3, 0.25), "the something": (-12, 2, 0.2), "letters": (-26, 1, 0.25), "oddly": (-21, 1.5, 0.25), "a video": (-24, 8, 0.17), "another": (-10, 8, 0.25)}[made_of]  # nothing: it isn't a command. letters: a ticker Shannon doesn't know. another: one it does
    return margin >= least and lead >= ahead and away <= by_ear


GOES_THERE = re.compile(  # "full of" and "call up" are "pull up", misheard
    r"^\W*(?:(?:shannon|hey|ok|okay|now|can you|could you|please|and|then)[\s,]+)*(?P<v>open(?: up)?|go(?: back| over)? to|pull up|take me to|bring up|get (?:on|me to)|launch|load(?: up)?|head to|switch to|log in ?to|full of|call up|bull up|pool up|pop up)[\s,]+(?P<x>\S.*?)[\s.!?,]*$", re.I)
SITE_SOUNDS = []  # [(how it sounds, its name, its address)]


def everyday_place(text):
    """True when what came after "open" or "go to" is made of ordinary words: "go to sleep" isn't Sleeper."""
    said = GOES_THERE.match(text)
    return not said or terms.ordinary(said["x"])


def sites_aloud():
    if not SITE_SOUNDS:
        SITE_SOUNDS.extend((sounds.sounds(name), name, address) for name, address in SITES.items() if len(sounds.sounds(name)) >= 3)
    return SITE_SOUNDS


def near_sites(guesses, choice, most=14, known=False):
    """Sites that sound like what came after "open" or "go to": [(how far off, "Open redfin", its address)]. ears.py asks the recording which it was. [] when that's something Shannon knows already, unless
    known says that one was wrong: then it's what else it could have been."""
    said = GOES_THERE.match(choice)
    if not said or not CAN_CONTROL or controls.CLAUDE_APP.search(controls.FRONT["app"]) or len(said["x"].split()) > 5:
        return []
    done = would_do(choice)
    its_name = re.sub(r"^(?:the|my) ", "", said["x"], flags=re.I)
    if done and done[0] not in ("url", "part", "app") or done == ("url", "") or done and JUST_A_CHART.fullmatch(choice) and not known:
        return []
    if not known and any(simple_name(name) in SITES or norm(name) in SITES or norm(name) in APPS or shopping.KNOWN.get(shopping.squeeze(name)) or terms.plain(name) in terms.SITES_NAMED or app_named(name) for name in (said["x"], its_name)):
        return []  # it's written just like one she knows, so that's the one
    best = {}
    for words in dict.fromkeys(match["x"] for match in map(GOES_THERE.match, [choice, *guesses]) if match):
        for heard in {sounds.sounds(words), sounds.sounds(re.sub(r"^(?:the|a|my) ", "", words, flags=re.I))}:
            for sound, name, address in sites_aloud():
                longest = max(len(heard), len(sound), 1)
                if abs(len(heard) - len(sound)) <= max(2, 0.45 * longest):
                    away = sounds.distance(heard, sound, 0.36 * longest) / longest
                    if away <= 0.36 and away < best.get(name, (9,))[0]:
                        best[name] = away, address
    verb = {"full of": "pull up", "call up": "pull up", "bull up": "pull up", "pool up": "pull up", "pop up": "pull up"}.get(said["v"].lower(), said["v"].lower()).capitalize()
    return [(away, f"{verb} {name}", address) for away, name, address in sorted((away, name, address) for name, (away, address) in best.items())[:most]]


def names_something(text):
    """True when it's a page or a search, or nothing she knows, so a name in it could have been heard wrong. "Play my liked songs" is a command, and in Claude's window anything else is for him."""
    action = would_do(text)
    return action[0] in ("url", "urls", "part") if action else not controls.CLAUDE_APP.search(controls.FRONT["app"])


def fits_a_site(margin, lead, away):
    """Whether to go with that site over what the speech model heard. margin: how much better the recording fits it, with common phrases discounted. lead: how far ahead of the next site. Measured on 740 recordings."""
    return margin >= -10 and lead >= 4 and away <= 0.33 or margin >= -15 and lead >= 5 and away <= 0.1


def apps_like(guess):
    """Apps on this Mac whose name sounds like the end of this: "first Spotify" -> Spotify."""
    if len(guess.split()) > 4:
        return []
    names = {name for name in {**APPS, **installed_apps()} if len(name) >= 4}
    ends = {sounds.sounds(" ".join(guess.split()[-n:])) for n in (1, 2) if len(guess.split()) >= n}
    found = [(sounds.distance(end, sounds.sounds(name), 0.3 * len(end)) / len(end), name) for name in names for end in ends if len(end) >= 4 and abs(len(sounds.sounds(name)) - len(end)) <= 2]
    return [name for away, name in sorted(found)[:3] if away <= 0.25]


def fits_the_sound(command, away, margin, lead, clearness):
    """Whether to go with a command over the speech model's own guess.

    away: how different they sound on paper, from 0 to 1. margin: how much likelier the command is than the guess, going by the
    recording (in logs, so -5 is 150 times less likely). lead: how far ahead of the next command. clearness: how sure the model was of its guess."""
    if CLOSES.match(command):
        return lead >= 3 and away <= 0.3 and margin >= -8 + 24 * away
    return lead >= 2 and away <= 0.33 and margin >= -12 + 33 * away or lead >= 3 and clearness < -2 and away <= 0.35 and margin >= -4.5


def mended(text):
    """A short command whose first word was cut off or swapped for one that sounds like it: "plus the other tabs" -> "close the other tabs"."""
    said = tidy(BY_NAME.sub("", even_out(text)))
    if not CAN_CONTROL or controls.CLAUDE_APP.search(controls.FRONT["app"]) or not said or len(said.split()) > 9:
        return None
    for heard, meant in MENDS:
        better = heard.sub(meant, said)
        found = one(better) if better != said else None
        if found and not (found[0] == "url" and "google.com/search" in found[1]):
            return found
    return None


@one_at_a_time
def would_do(text, clearly=True):
    """What parse() would say, without remembering it as something that happened."""
    global EXACT_TAB, CLEARLY
    before = list(OPENED), dict(LAST), list(DID), EXACT_TAB, CLEARLY
    CLEARLY = clearly
    try:
        return parse(text)
    except Exception:
        return None
    finally:
        OPENED[:], DID[:], EXACT_TAB, CLEARLY = before[0], *before[2:]
        LAST.clear()
        LAST.update(before[1])


@one_at_a_time
def how_sure(text, clearly=True):
    """2 if Shannon knows exactly what to do with this, 1 if it's a guess, 0 if it's for Claude. Changes nothing."""
    try:
        if cancelled(text) or CAN_CONTROL and (shortcuts.expand(text) or lessons.recall(text) or spots.on(BY_NAME.sub("", text)) or facts.on(BY_NAME.sub("", text)) or videos.on(BY_NAME.sub("", text)) or inside.asked(BY_NAME.sub("", text)) or picking.to_it(BY_NAME.sub("", text)) or following.on(BY_NAME.sub("", text)) or onward.on(BY_NAME.sub("", text), bool(BY_NAME.match(text))) or picking.on(BY_NAME.sub("", text), bool(BY_NAME.match(text)))):
            return 2
        HOW["quickly"] = True
        try:
            action = would_do(text, clearly)
        finally:
            HOW["quickly"] = False
        if not action:
            return 0
        pages = [page for step in (action[1] if action[0] == "steps" else [action]) if step[0] in PAGES for page in ([step[1]] if step[0] == "url" else step[1])]
        charts = [parse_qs(page.partition("?")[2]).get("symbol", [""])[0] for page in pages if page.startswith(CHART_PAGE)]
        unknown = False  # a web search for something Shannon has never heard of is a guess too
        if not HOW["live"] and not re.search(r"\b(?:google|search|look up|find|show me|pictures?|photos?|images?|news)\b", text, re.I):
            asked = [norm(parse_qs(page.partition("?")[2]).get("q", [""])[0]) for page in pages if page.startswith("https://www.google.com/search?")]
            unknown = any(name not in SYMBOLS and name not in SITES and shopping.squeeze(name) not in shopping.KNOWN for name in asked)
        about = [parse_qs(page.partition("?")[2]).get("q", [""])[0] for page in pages if "tbm=nws" in page]
        unknown = unknown or any(not real_words(re.sub(r"^(?:news|articles) about ", "", words_)) for words_ in about)  # "any news on Raichi?"
        return 1 if GUESSED or unknown or not HOW["exactly"] and any(symbol and symbol not in KNOWN_SYMBOLS for symbol in charts) else 2
    except Exception:
        return 0


LIKE_A_COMMAND = re.compile(r"^(?:(?:ok|okay|now|hey|please|can you)[\s,]+)*(?:shannon|open|pull|bring|play|pause|click|press|hit|tap|go|close|switch|scroll|turn|show|find|search|look up|start|stop|skip|type|set|put|move|make it|zoom|mute|next|previous|back|text|call|email|remind|watch|read|copy|change|save|like|shuffle|resume|pause|unpause|minimize|maximize|hide|quit|restart|delete|add|make the|tell shannon|on spotify|in the (?:subject|message|body)|on youtube)\b", re.I)
SET_THINGS = {  # these come from a short list of words, so they can't quietly turn into something else
    "media", "volume", "scroll", "browser", "close", "close tabs", "key", "window", "space", "system", "settings", "brightness", "brightness to", "screenshot", "desktop", "bring back", "last app", "app", "quit", "folder", "numbers", "press number", "playing", "quiet",
    "video", "read", "checkup", "say again", "restart", "leave it", "two windows", "speed", "help", "press any", "nothing yet", "awake", "hide", "side by side", "quit shannon", "show answers", "read answers", "dictation", "take back", "set up", "shortcuts", "flow", "in app", "click each", "aware", "spot", "fact"}


def nameless_chart(text):
    """True for "a chart of comments": it's a chart, and not of anything she knows."""
    return would_do(text) == ("url", CHART_PAGE) and bool(re.search(r"\b(?:for|of|on)\b", text, re.I))


@lru_cache(maxsize=256)
def names_of(page):
    """What a site is called, letters only: {"cnbc"}."""
    return {re.sub(r"[^a-z0-9]", "", name.lower()) for name, its in SITES.items() if its == page} - {""}


def practice():
    """Goes through a few things people say, without doing any of them. Each of the 2,800 rules has to be worked out the first time it's used, and this way that's over before you say anything."""
    for text in ("Show me the thing we talked about", "Go to CNBC and scroll down", "What's 20% of 350", "Tell me what you think about this", "How's the weather in Denver tomorrow"):
        sort_of(fix_words(text))
    sites_aloud()


@one_at_a_time
def sort_of(text):
    """How easily this could have been something else: "set" for set words like "next tab", "chart" for one of your usual charts, "words" when the words matter, like a search, "claude" for a message. None is better looked at twice."""
    sure = how_sure(text)
    if sure == 1:
        return None
    if sure == 0:
        to_claude = CAN_CONTROL and controls.CLAUDE_APP.search(controls.FRONT["app"])
        return "claude" if to_claude and len(text.split()) > 2 or len(text.split()) >= 7 and not LIKE_A_COMMAND.match(text) else None

    def one_of(step):
        kind, value = step
        if kind == "app" and not re.search(rf"\b{re.escape(str(value).split()[0])}", text, re.I):  # not by its name, so it was a guess
            return None
        if kind in SET_THINGS or kind == "tab" and value[0] != "find" or kind == "spotify" and value[0] not in ("play", "mine", "list"):
            return "set"
        if kind == "url" and str(value).startswith(CHART_PAGE):
            symbol = parse_qs(str(value).partition("?")[2]).get("symbol", [""])[0]
            return (None if nameless_chart(text) else "set") if not symbol else "chart" if symbol in lessons.favorites() else None
        if kind in ("url", "urls") and all(page in HOME_PAGES for page in ([value] if kind == "url" else value)):
            said = re.sub(r"[^a-z0-9]", "", text.lower())
            return "set" if all(any(name in said for name in names_of(page)) for page in ([value] if kind == "url" else value)) else None  # a name that only sounded like it is worth another listen
        return None if kind == "urls" and any(str(page).startswith(CHART_PAGE) for page in value) else "words"

    action = would_do(text)
    kinds = {one_of(step) for step in (action[1] if action and action[0] == "steps" else [action])} if action else {"words"}
    if re.search(r"\b(?:charts?|graphs?) (?:of|for|on)\b", text, re.I) and "chart" not in kinds:
        return None  # it knows it's a chart, and not whose
    return None if None in kinds else "words" if "words" in kinds else "chart" if "chart" in kinds else "set"


PUT_UP = re.compile(r"^(?:put|throw|get|bring|pull|have) (?:me )?(?P<n>(?!it\b|that\b|this\b|them\b|my\b|a\b|the (?:volume|sound|brightness|screen|window|tab|page)\b).+?) up(?: (?:here|there))?(?: (?:on|onto|in) (?:the|my) (?:screen|monitor|display|mac|computer|browser))?(?: (?:for me|please|real quick))*$", re.I)
ENDS_WITH = re.compile(  # "that's loud as hell turn it down": why, then what
    r"^(?:that's|that is|it's|it is|this is|this|i can't|i cannot|my|the|this shit|i hate|i don't|i'm|too|way too|hold up|hold on|wait|okay okay|no no)\b.{2,60}?[\s,.]+(?P<c>(?:turn|bring) (?:it|that|this|the (?:volume|music|sound|brightness)) (?:up|down)(?: (?:a (?:little|bit|lot)|some))?|(?:un)?mute (?:it|that|this)|(?:pause|skip|refresh|reload|close|minimize|hide) (?:it|that|this|the page|this (?:tab|page|song|window))|zoom (?:in|out)|scroll (?:up|down)|make it (?:bigger|smaller|louder|quieter|brighter|darker|full screen)|go back|next song|skip the ad)(?: (?:for me|please|a (?:little|bit)|real quick))*$", re.I)
STARTS_WITH = re.compile(  # "turn this down I'm on the phone": what, then why
    r"^(?P<c>(?:turn|bring) (?:it|that|this|the (?:volume|music|sound|brightness)) (?:up|down)(?: (?:a (?:little|bit|lot)|some))?|(?:un)?mute (?:it|that|this)|(?:pause|skip|refresh|reload|close|minimize|hide) (?:it|that|this|the page|this (?:tab|page|song|window))|zoom (?:in|out)|scroll (?:up|down)|make it (?:bigger|louder|quieter|brighter|full screen)|go back)"
    r"[\s,.;]+(?:because |cause |cuz |since |so )?(?:i'm|i am|i can't|i cannot|i don't|i gotta|i have to|i need to|it's|it is|that's|this is|they're|he's|she's|my \w+)\b.{2,60}$", re.I)
HUNGRY = re.compile(r"^(?:i (?:want|need|could go for|feel like)|i'm (?:craving|hungry for|in the mood for)|let's (?:get|do)) (?:some )?(?P<f>[\w' ]{3,25}?)(?: (?:tonight|today|for (?:lunch|dinner|breakfast)))?[\s,.]+(?:so )?(?:can you )?(?:find|get|show) (?:me|us) (?:a|some|the best) (?:good |nice )?(?:places?|spots?|restaurants?)(?: .*)?$", re.I)
LAST_ONE_I_WAS_ON = re.compile(r"^(?:(?:go|switch|flip|jump|take me|get me|bring me)(?: me)?(?: back)?(?: over)? to |back to |open )(?:the |that )?(?:last |previous |other )?(?:tab|page|one) (?:that )?(?:i|we) (?:was|were|had)(?: just)?(?: looking)?(?: (?:on|at|in|open))?(?: (?:before|before this|just now|a (?:second|minute) ago))?$", re.I)
ON_THAT_SITE = re.compile(rf"^(?:go|head|hop|get|take me|jump|get me|bring me)(?: over)? (?:to|on|onto|on to) (?P<s>{'|'.join(re.escape(n) for n in sorted(SITE_SEARCH, key=len, reverse=True))}) (?P<q>(?!(?:and|or|but|then|page|tabs?|app|site|website|settings|account|for|to|in|on|with|because|so|when|if|dot|slash|is|now|please|real|again|instead|too)\b)\S.*)$", re.I)
YOUTUBE_IT = re.compile(r"^youtube (?P<q>(?:how to|how do|how does|videos? (?:of|on|about)|a video (?:of|on|about))\b.+)$", re.I)
HOW_TO_GET_THERE = re.compile(r"^how (?:do|can|would|should) (?:i|we|you) (?:get|drive|walk) to (?P<p>.+?) from (?P<f>here|my (?:house|place|location|apartment)|home|where i(?: a|')m)$|^how (?:far|long)(?: (?:is|away is|will|does|would|is it))*(?: (?:it )?take(?: me)? to (?:get|drive|walk) to| to| the drive to)? (?P<q>.+?) from (?P<f2>here|my (?:house|place|location|apartment)|home|where i(?: a|')m)$", re.I)
NEXT_TO_THIS = re.compile(r"^(?:(?:go|switch|flip|jump|hop|move|take me|get me|show me|open|click|back)(?: over| back)?(?: to)? )?(?:the |my )?tab (?P<w>before|after|to the left of|to the right of|left of|right of) (?:this|it|that)(?: (?:one|tab))?$", re.I)


LOOK_UP = re.compile(r"^(?:(?:(?:who|what)(?:'s| is| are| was)|there's|i want to know about|tell me about) )?(?P<n>.{2,60}?)(?<!\bi)(?<!\bwe)(?<!\byou)[\s,.?!]+(?:(?:can you|could you|please|just|go ahead and|and|so)\s+)*(?:(?:look|search) (?:it|him|her|them|that|this) up|google (?:it|him|her|them|that|this)|search (?:for )?(?:it|him|her|them|that))(?: (?:for me|please|real quick|on google|online))*$", re.I)
NEWS = re.compile(r"^(?:(?:find|get|show|give|read|see|check|pull up|bring up|search|look up|look for)(?: me)?(?: for)? )?(?:(?:some|any|the|all the|today's|recent|latest|more) )*(?:news|headlines|articles) (?:about|on|for|from|around|with) (?P<q>.+)$", re.I)
SOMEONES = re.compile(r"^(?:go to|open|open up|pull up|take me to|bring up|show me|get me to|visit|check out)(?: me)? (?P<n>(?!(?:my|this|that|the|his|her|their|your|our)\b).+?)(?:'s|(?<=s)')? (?:youtube |yt )?channel$", re.I)
THEIR_SITE = re.compile(r"^(?:go to|open|open up|pull up|take me to|bring up|show me|get me to|visit|check out|get on|go on)(?: me)? (?:the )?(?P<n>(?!(?:my|this|that|his|her|their|your|our)\b).+?)(?:'s)? (?:web ?site|web ?page|home ?page)$", re.I)
TEE_TIME = re.compile(r"^(?:(?:can you |could you |please |i (?:want|need|would like) (?:to )?|i'd like (?:to )?|let's |help me )*(?:book|reserve|get|find|make|schedule|check|look for|look up|see|pull up|show me|search for|bring up|open|want|need|play)(?: me|(?-i: us))? )?(?:(?:a|an|some|any|the|open|available|my) )*(?P<q>tee[- ]?times?\b)(?P<r>(?: .*)?)$", re.I)


SITES_BY_SOUND = sounds.Names({name: address for name, address in words("SITES").items() if len(name) >= 5})  # stores have their own list, in shopping.py
MAYBE_A_SITE = re.compile(r"^(?:go to|open|open up|pull up|take me to|bring up|get me to|visit|check out|get on|go on|hop on)(?: me)? (?:the )?(?P<n>[A-Z][\w'&.\-]*(?: [\w'&.\-]+){0,2}?)(?:'s)?(?: (?:web ?site|home ?page|page|site))?$")


def site_by_sound(text):
    """"Go to investapedia", "open Bluemberg": a site Shannon knows, misheard."""
    match = MAYBE_A_SITE.match(text[:1].lower() + text[1:]) or THEIR_SITE.match(text)
    if not match or norm(match["n"]) in SYMBOLS or shopping.KNOWN.get(shopping.squeeze(match["n"])) or shopping.a_real_place(match["n"]):
        return None
    return SITES_BY_SOUND.match(match["n"], 0.88, 0.95, 0.08)


TODAY = rf"(?: (?:{right_now.WHEN}|per share|a share|(?:an|per) ounce|(?:a|per) barrel))*"
PRICES = [re.compile(ask, re.I) for ask in (  # "what's Nvidia trading at?" The chart has the price on it
    rf"(?:what(?:'s|s| is| are)|where(?:'s|s| is| are)|what|where)(?: the)? (?P<n>.+?)(?P<t> stock| shares| futures)? (?:at|trading(?: at| for)?|going for|priced at|sitting(?: at)?|doing){TODAY}",
    rf"(?:(?:what(?:'s|s| is| are| was)|give me|show me|get me|check|tell me) )?(?:the |a )?(?:current |latest |live |spot )*(?P<t>(?:share |stock |market )?(?:price|quote))(?: (?:of|for|on))(?: the)? (?P<n>.+?){TODAY}",
    rf"(?:(?:what(?:'s|s| is| are| was)|give me|show me|get me|check|tell me) )?(?:the )?(?P<n>.+?)(?:'s|s'|s)? (?P<t>(?:current |stock |share |spot |futures )*(?:price|quote)){TODAY}",
    rf"how much (?:is|are|does)(?: the)? (?P<n>.+?)(?P<t> stock| shares| futures)?(?: (?:cost|trading for|trading at|going for|up|down|trade for))?{TODAY}",
    rf"how(?:'s|s| is| are|'re)(?: the)? (?P<n>.+?)(?P<t> stock| shares| futures)? (?:doing|trading|looking|holding up|performing|moving){TODAY}",
    rf"(?:is|are)(?: the)? (?P<n>.+?)(?P<t> stock| shares| futures)? (?:up|down|green|red|higher|lower|rallying|dropping|falling|tanking|ripping)(?: or (?:up|down|green|red))?{TODAY}",
    rf"(?:what|where) did(?: the)? (?P<n>.+?)(?P<t> stock| shares| futures)? (?:close|open|finish|end)(?: (?:at|the day at))?{TODAY}",
)]
THINGS_YOU_PAY_FOR = {"netflix", "spotify", "disney", "hulu", "amazon", "costco", "peloton", "apple", "tesla", "uber", "lyft", "airbnb", "roblox", "microsoft", "adobe", "zoom", "youtube", "paramount", "peacock", "starbucks", "chipotle", "planet fitness", "gas", "silver", "ford", "target", "walmart"}


def price(said):
    """The chart, for a question about what something trades at. The name has to be one that trades, for certain."""
    for number, ask in enumerate(PRICES):
        match = ask.fullmatch(said)
        name = norm(match["n"]) if match else ""
        if not match or not name or len(name.split()) > 5 or re.search(r"\b(?:you|we|i|he|she|they|it|that|this|my|your|our|his|her|their|everyone|everybody|everything|things|people|kids?|mom|dad)\b", name):
            continue
        if not match["t"] and (name not in SYMBOLS and re.sub(r"^the ", "", name) not in SYMBOLS or number == 3 and name in THINGS_YOU_PAY_FOR):
            continue
        symbols, frame, extra = read_chart(match["n"] + (" futures" if "futures" in (match["t"] or "").lower() else ""), guess=False)
        if len(symbols) == 1 and not frame and not extra:
            chart = open_charts(symbols, None)
            if chart and chart[0] == "url":
                PRICE_OF[chart[1]] = symbols[0]
            return chart
    return None


def trades(name):
    """True for a company or a market Shannon knows."""
    plain = norm(name)
    known = companies.look_up(plain)
    return plain in SYMBOLS or bool(known and known.symbol) and plain not in companies.EVERYDAY


THANKS = re.compile(
    r"(?:(?:ok|okay|alright|cool|great|perfect|awesome|nice|sweet|yes|yeah)[\s,.!]+)*(?:thanks?(?: you)?|thank you|appreciate (?:it|you|that)|(?:good|great|nice|amazing|awesome) (?:job|work|one|stuff)|you're (?:(?:so|really|pretty) )?(?:the best|awesome|great|amazing|good|the goat|a legend|(?:doing|working) (?:great|good|well|amazing|awesome|a (?:great|good|amazing) job))|you rock|well done)"
    r"(?:[\s,.!]+(?:so much|very much|a lot|a bunch|a million|again|man|bro|dude|buddy|shannon|my man|for (?:that|this|the help|your help|everything)))*[\s.!]*", re.I)
HELLO = re.compile(r"(?:(?:hey|well|hi)[\s,]+)*good (?P<w>morning|afternoon|evening|night)(?:[\s,.!]+(?:shannon|to you|again|everyone))*[\s.!]*", re.I)


SORRY = re.compile(r"(?:(?:oh|ah|no|oops|whoops)[\s,]+)*(?:my bad|sorry(?: about that)?|oops|whoops|my mistake|my fault)(?:[\s,]+(?:shannon|man|bro|dude))*[\s.!]*", re.I)
THINKING = re.compile(r"(?:(?:um+|uh+|hmm+|er+|oh|ok|okay|so|well|no|nah|just)[\s,.]+)*(?:um+|uh+|hmm+|wait|hold on|hang on|hold up|(?:wait |hold on |hang on |give me |just )?(?:a|one|just a) (?:sec|second|minute|moment)|let me (?:think|think about it|see)|where was i|what was i (?:saying|doing|gonna say|going to say))(?:[\s,.]+(?:a (?:sec|second|minute|moment)|please|now|um+|uh+))*[\s.!?]*", re.I)


WHO = "I'm Shannon. You hold a key and say what you want, and I do it on your Mac. The harder questions go to Claude. I'm named after Claude Shannon, who worked out how information travels."
MAKER = "I was built with Claude, and I'm free. My code is on GitHub."
HEY = r"(?:(?:hey|hi|hello|yo|ok|okay|so|and|well|good (?:morning|afternoon|evening))[\s,.!]+)*(?:shannon[\s,.!]+)?"
HOW_ARE_YOU = re.compile(rf"{HEY}(?:how(?: are|'re|'s| is)? (?:you|ya|it|everything|things)(?: (?:doing|going|been|feeling|holding up))?|how have you been|what(?:'s|s| is) (?:up|good)|what(?:'s|s| is) (?:happening|new)(?=.*shannon)|(?<=shannon )what(?:'s|s| is) (?:happening|new)|(?<=shannon, )what(?:'s|s| is) (?:happening|new)|sup|you good|are you (?:good|well|doing (?:good|well|okay)))(?: (?:today|tonight|this (?:morning|afternoon|evening)|now|right now|buddy|man|bro|with you))*[\s,]*(?:shannon)?[\s.!?]*", re.I)
JUST_HELLO = re.compile(r"(?:hey|hi|hello|yo|hey there|hi there)[\s,]+shannon[\s.!?]*", re.I)
WHO_ARE_YOU = re.compile(rf"{HEY}(?:(?:can|could|will) you |please |go ahead and )*(?:who are you|what(?:'s| is) your name|introduce yourself(?: to .+)?|tell (?:me|us|them|everyone|everybody|people) (?:a (?:little|bit) (?:bit )?)?(?:about yourself|who you are|what you are)|say (?:hi|hello|hey) to (?!claude\b).+)[\s.!?]*", re.I)
WHO_MADE_YOU = re.compile(rf"{HEY}(?:who (?:made|built|created|designed|programmed|coded|wrote) (?:you|shannon)|who(?:'s| is) your (?:creator|maker|developer)|how were you (?:made|built))[\s.!?]*", re.I)


def good_manners(text):
    """"Thanks", "good morning": a word back, instead of a trip to Claude."""
    text = text.strip()
    if (not controls.FRONT["app"] or controls.SHOWING or controls.CLAUDE_APP.search(controls.FRONT["app"])) and not re.search(r"\bshannon\b", text, re.I):
        return None  # you're talking to Claude
    if THANKS.fullmatch(text):
        return "answer", ("say", ("Anytime.", "You got it.", "Happy to help.")[time.localtime().tm_min % 3])
    cheer = re.fullmatch(rf"{HEY}(?P<w>happy (?:new year|thanksgiving|halloween|easter|fourth of july|4th of july|valentine'?s day|hanukkah)|merry christmas)(?:'?s)?(?: (?:to you(?: too)?|everyone|everybody|shannon|girl))*[\\s.!]*", text, re.I)
    if cheer:
        return "answer", ("say", f"{cheer['w'].title()}!".replace("Of ", "of ").replace("'S", "'s"))
    if SORRY.fullmatch(text):
        return "answer", ("say", "No problem.")
    if THINKING.fullmatch(text) and re.search(r"\bminute", text) and onward.on(text):
        return onward.on(text)  # "one minute", while you're changing the time frame
    if THINKING.fullmatch(text):  # nothing Claude needs to hear
        return "nothing yet", None
    if HOW_ARE_YOU.fullmatch(text) and not (re.search(r"\bit\b.*\bdoing\b", text, re.I) and "tradingview." in controls.FRONT["page"]):
        return "answer", ("say", ("Doing well, thanks. What do you need?", "All good here, and ready when you are.")[time.localtime().tm_min % 2])
    if JUST_HELLO.fullmatch(text):
        return "answer", ("say", "Hi. What do you need?")
    if WHO_ARE_YOU.fullmatch(text):
        return "answer", ("say", WHO)
    if WHO_MADE_YOU.fullmatch(text):
        return "answer", ("say", MAKER)
    hello = HELLO.fullmatch(text)
    if not hello:
        return None
    opens = hello["w"].lower() == "morning" and right_now.look_up("How long until the market opens")
    opens = opens and re.match(r"(.+?)\. It opens today\b", opens[1][1])
    return "answer", ("say", f"Good {hello['w'].lower()}." + (f" The market opens in {opens[1]}." if opens else ""))


def another_way(text):
    """What's left once the usual rules have had a look."""
    said = tidy(POLITE.sub("", BY_NAME.sub("", even_out(text))))
    if not said or re.match(r"claude\b", said, re.I) or outings.IN_TROUBLE.search(text.replace("’", "'")):
        return None
    if CAN_CONTROL and (BY_NAME.match(text) or not controls.CLAUDE_APP.search(controls.FRONT["app"])):
        live = right_now.look_up(own_words(text), trades) or price(own_words(text)) or way_there(own_words(text))
        if live:
            HOW["live"] = True
            return live
    found = market_view(said)
    if found:
        return found
    if CAN_CONTROL and re.fullmatch(r"(?:(?:go|get|take me|bring me|send me|put me|switch|let's go) )?(?:right )?back(?: (?:to (?:what|where) (?:i|we) (?:was|were)(?: (?:doing|at|before|working on|looking at|reading|watching))?|there|again|now))?", said, re.I) and (controls.CLAUDE_APP.search(controls.FRONT["app"]) or re.search(r"\b(?:doing|working on)$", said, re.I)):
        return "last app", None
    match = NEXT_TO_THIS.match(said)
    if match and CAN_SWITCH:
        return "tab", ("previous" if match["w"].lower() in ("before", "to the left of", "left of") else "next", [], None)
    if place(said):
        return "url", place(said)
    match = NEWS.match(said)
    if match and not PERSONAL.search(said) and not THEN_THINK.search(said) and len(said.split()) <= 12:
        return "url", google(f"{'articles' if re.search(r'articles? (?:about|on|for|from|around|with)', said, re.I) else 'news'} about {match['q']}")
    match = SOMEONES.match(said)
    if match and len(match["n"].split()) <= 5:
        return "url", search_site("youtube", match["n"])
    site = site_by_sound(said)
    if site:
        return "url", site
    match = THEIR_SITE.match(said)
    if match and len(match["n"].split()) <= 6 and not PERSONAL.search(said):
        return "url", SITES.get(simple_name(match["n"])) or google(f"{match['n']} website")
    match = re.fullmatch(r"(?:go to|open|open up|pull up|take me to|bring up|show me|get me to|get on|go on|check)(?: me)? (?:the |my )?(?P<n>.+?)(?:'s)? (?:dashboard|portal|platform|log ?in page|sign ?in page)", said, re.I)
    if match and simple_name(match["n"]) in SITES:  # "go to Koyfin's dashboard"
        return "url", SITES[simple_name(match["n"])]
    match = re.fullmatch(r"(?i:(?:find|pull up|get|show|bring up|look for|play)(?: me)? (?:that|the|a|this|some) (?:clips?|videos?|interviews?|segments?) (?:from|on|by|with)) (?P<a>[A-Z][\w'&. ]{1,30}?) (?i:about|on|with|talking about|where (?:he|she|they) talks? about) (?P<b>.{3,60})", said)
    if match:  # "find that clip from CNBC about options"
        return "url", search_site("youtube", f"{match['a']} {match['b']}")
    match = LOOK_UP.match(said)
    if match and not re.fullmatch(r"(?:can you|please|just|i|you|we|let's|let me|maybe|then|and|don't|do not|that|this|it|he|she|they|him|her|them|those|these)(?: (?:guy|girl|person|thing|one|word))?", match["n"], re.I) and len(match["n"].split()) <= 8 and not re.match(r"(?:i|we|you|he|she|they|it|if|when|then|but|because)\b", match["n"], re.I) and not THEN_THINK.search(said):
        return "url", google(("what is " if re.match(r"what(?:'s| is) an?\b", said, re.I) else "") + match["n"])
    if re.match(r"look for (?!(?:a|an|the|any|some) (?:way|bug|error|typo|pattern|reason|problem|mistake|difference|better|new way)\b)", said, re.I) and not THEN_THINK.search(said):  # "look for black dress shoes", like "find me"
        bought = shop_or_trip(re.sub(r"^look for", "find me", said, flags=re.I))
        if bought:
            return pages_for(bought)
    match = HOW_TO_GET_THERE.match(said)
    if match and place(f"directions to {match['p'] or match['q']}"):
        return "url", place(f"directions to {match['p'] or match['q']}")
    match = YOUTUBE_IT.match(said)
    if match:
        return "url", search_site("youtube", match["q"])
    match = ON_THAT_SITE.match(said)
    if match and len(match["q"].split()) <= 6 and not QUESTION.match(match["q"]):
        return "url", search_site(match["s"].lower(), match["q"])
    match = CAN_CONTROL and (ENDS_WITH.match(said) or STARTS_WITH.match(said))
    if match and not (controls.CLAUDE_APP.search(controls.FRONT["app"]) and not controls.ON_YOUR_MAC.search(said)):
        return read_command(match["c"]) or understood(match["c"], True)
    match = HUNGRY.match(said)
    if match:
        found = shop_or_trip(f"find me a {match['f']} place near me")
        return pages_for(found) if found else None
    if CAN_CONTROL and not controls.CLAUDE_APP.search(controls.FRONT["app"]):
        if site_in_front() == "youtube":
            wanted = re.fullmatch(r"(?:show me|let me see|i (?:want to|wanna) (?:see|watch)|let's watch|put on|play me)(?: (?:some|another|more))* (?P<q>(?!(?:the|this|that|these|those|my|it|his|her|their|what|how|who|where|when|if|more|less|all|every|something|anything|everything|numbers?|up|down|back|around|an?|one)\b)[\w'&\- ]{3,60})", said, re.I)
            if wanted and len(wanted["q"].split()) <= 6 and not opens(wanted["q"]) and not re.search(r"\b(?:examples?|lists?|results?|hints?|options?|ideas?|facts?|info|updates?|times?|weather|forecast|purchases?|transactions?|balances?|bills?|steps|code|difference|purchased|calendar|reminders?|emails?|messages?|notes?|files?|settings|meetings?)\b", wanted["q"], re.I):
                return "url", search_site("youtube", wanted["q"])
        part = pages.a_part(said, controls.FRONT)
        if part:
            return part
    match = PUT_UP.match(said)
    if match and len(match["n"].split()) <= 5:
        name = match["n"]
        if norm(simple_name(name)) in SYMBOLS or simple_name(name) in SITES or opens(name):
            return read_command(f"pull up {name}")
    return None


JUST_AN_APP = re.compile(r"^(?P<n>[\w .&'+\-]{2,30}?)[\s,]+please\W*$", re.I)


A_STOCK = r"(?:stock|ticker|company|fund|etf|symbol)"
THE_TICKER = [re.compile(ask, re.I) for ask in (  # "what's the ticker for Taco Bell?"
    r"(?:(?:what(?:'s| is| was)|tell me|give me|do you know|i need) )?(?:the )?(?:stock )?(?:ticker|symbol)(?: symbol)? (?:for|of|on) (?P<n>.+)",
    r"(?:(?:what(?:'s| is| was)|tell me|give me|do you know|i need) )?(?P<n>.+?)(?:'s)? (?:stock )?(?:ticker(?: symbol)?|stock symbol)",
    r"what (?:ticker|symbol|does|do|did) (?P<n>.+?) (?:trade|trades|traded|go|goes|listed) (?:under|as|by)",
    r"what(?:'s| is)? (?:ticker|symbol|stock symbol) (?:is|for) (?P<n>.+)",
)]
WHOSE = re.compile(r"(?:(?:do you know|tell me) )?(?:who|whos|what company|which company)(?:'s| is)? (?P<v>makes?|owns?|manufactures?|sells?|produces?|(?:the )?(?:parent(?: company)?|owner|maker) of|is the (?:parent(?: company)?|owner|maker) of|behind) (?P<n>.+)", re.I)  # "who makes Ozempic?"
PUBLIC = [re.compile(ask, re.I) for ask in (  # "is Chick-fil-A publicly traded?"
    r"(?:is|are) (?P<n>.+?) (?:public(?:ly traded)?|a public(?:ly traded)? company|a publicly traded stock|on the stock (?:market|exchange)|traded publicly|privately held|a private(?:ly held)? company|a stock)(?: yet| now| or (?:private|public|not))?",
    r"(?:does|do) (?P<n>.+?) have (?:a |any )?(?:stock|ticker|shares)(?: symbol)?",
    r"(?:can|could) (?:i|you|we|people|someone|anyone) (?:buy|own|get|invest in|trade) (?:shares (?:of|in) |stock (?:of|in) )(?P<n>.+?)(?: yet| now)?",
    r"(?:can|could) (?:i|you|we|people|someone|anyone) (?:buy|own|trade) (?P<n>.+?) (?:stock|shares)(?: yet| now)?",
    r"(?:is|are) there (?:a |any )?(?:stock|shares|ticker) (?:for|of|in) (?P<n>.+)",
)]
WHOSE_TICKER = re.compile(  # "what company is CALY?" The ticker has to be in capitals
    rf"(?i:(?:what|which)(?: is|'s)? (?:the )?{A_STOCK}(?: symbol)? (?:is |has the (?:ticker|symbol) |called |named |with the (?:ticker|symbol) )?)(?P<s>[A-Z][A-Z.]{{0,5}})|"
    rf"(?i:what(?:'s| is) (?:the )?)(?P<s2>[A-Z]{{3,5}})(?i: (?:the )?{A_STOCK})|(?i:what (?:does|is) (?:the )?(?:ticker|symbol) )(?P<s3>[A-Z.]{{1,6}})(?i:(?: (?:stand for|mean))?)")


def company_fact(text):
    """A quick answer about a company or a ticker: "what's the ticker for Taco Bell?", "who makes Ozempic?", "is Chick-fil-A public?", "what company is CALY?"."""
    said = tidy(POLITE.sub("", BY_NAME.sub("", text.strip()))).rstrip("?. ").replace("’", "'")
    if len(said.split()) > 14:
        return None
    which = WHOSE_TICKER.fullmatch(said)
    if which:
        symbol = which["s"] or which["s2"] or which["s3"]
        name = companies.name_of(symbol)
        return name and ("answer", ("say", f"{symbol} is {name}.")) or None

    def look(name):
        plain = norm(name)
        usual = SYMBOLS.get(plain) or SYMBOLS.get(re.sub(r"^the ", "", plain), "")
        return plain, (None if ":" in usual else companies.Known(usual, "")) if usual else companies.look_up(plain)

    def whole(known, plain):
        """(the company's name, whether that's just what you called it)."""
        name = (known.who or companies.name_of(known.symbol) or known.symbol).rstrip(".")
        return name, plain in companies.BY_STOCK or norm(name) in (plain, f"the {plain}") or plain in norm(name).split() or norm(name).startswith(plain)

    for ask in THE_TICKER:
        match = ask.fullmatch(said)
        if match:
            market = SYMBOLS.get(re.sub(r"^the ", "", norm(match["n"])), "") or re.search(r"\b(?:micro|futures?|mini)\b", match["n"], re.I) and one_market(match["n"]) or ""
            if ":" in market and not market.startswith(("FRED:", "ECONOMICS:", "USI:")):  # "CME_MINI:MNQ1!" is MNQ
                short, future = (re.sub(r"^.*:|1!$", "", each) for each in (market, vocab.FUTURES.get(market, "")))
                return "answer", ("say", f"{short}." + (f" The futures are {future}." if future else ""))
            plain, known = look(match["n"])
            if not known:
                return None
            if not known.symbol:
                return "answer", ("say", f"{companies.proper(plain) or match['n'][:1].upper() + match['n'][1:]} is private, so it doesn't have one.")
            name, same = whole(known, plain)
            return "answer", ("say", f"{known.symbol}." if same else f"{known.symbol}. That's {name}.")
    match = WHOSE.fullmatch(said)
    if match:
        plain = norm(re.sub(r"^(?:the|a|an) ", "", match["n"]))
        symbol = companies.MADE_BY.get(plain)
        if companies.NO_STOCK.get(plain) and companies.exactly(plain).who:
            return "answer", ("say", f"{companies.exactly(plain).who}. It's private, so there's no ticker.")
        if not symbol or whole(companies.Known(symbol, ""), plain)[1]:
            return None  # who owns a whole company is a longer story, so that's for Claude
        return "answer", ("say", f"{companies.name_of(symbol)}. The ticker is {symbol}.")
    for ask in PUBLIC:
        match = ask.fullmatch(said)
        if match:
            plain, known = look(match["n"])
            for_sure = re.search(r"\b(?:stocks?|shares?|ticker|traded|company)\b", said, re.I) and not re.match(r"(?:the|a|an|my|our|this|that|these|those) ", match["n"], re.I)
            if not known or plain not in SYMBOLS and re.sub(r"^(?:the|a|an|my) ", "", plain) in companies.EVERYDAY and not for_sure:
                return None
            if not known.symbol:
                return "answer", ("say", f"No, {companies.proper(plain) or match['n']} is private.")
            name, same = whole(known, plain)
            return "answer", ("say", f"Yes. The ticker is {known.symbol}." if same else f"Only as part of {name}. The ticker is {known.symbol}.")
    return None


def one(text):
    """A single command. Working one out takes a few milliseconds, and a long sentence asks about the same words many times, so the answers are kept until the next sentence."""
    now = (text, bool(REWORDED), bool(MOVED_ON), EXACT_TAB, WORKING_IT_OUT, CLEARLY, HOW["quickly"], controls.FRONT["app"], controls.FRONT["page"], len(OPENED), OPENED[-1][1] if OPENED else "", LAST.get("symbol"), LAST.get("frame"), str(DID[-1][1]) if DID else "")
    if now not in WORKED_OUT:
        before = dict(HOW)
        WORKED_OUT[now] = work_out(text), {key: value for key, value in HOW.items() if before.get(key) != value}
    action, how = WORKED_OUT[now]
    HOW.update(how)
    return action


WORKED_OUT = {}
MOVED_ON = []  # not empty while working out a part of a sentence that comes after opening something else
FOR_NOTHING = re.compile(r"(?:[?&](?:q|search_query)=|/search/)(?:some|any)thing(?:\+|%20)(?:else|different|new)$", re.I)


def work_out(text):
    in_claude = bool(controls.CLAUDE_APP.search(controls.FRONT["app"]))
    music = CAN_CONTROL and (not MOVED_ON and apps.parse(BY_NAME.sub("", text), controls.FRONT) or spotify.parse(BY_NAME.sub("", text)) or filling.parse(own_words(text)))
    if music:
        return music
    with_the_video = CAN_CONTROL and not MOVED_ON and videos.on(BY_NAME.sub("", text))
    if with_the_video:  # "...and put it in 1080p"
        return with_the_video
    fact = CAN_CONTROL and (not in_claude and company_fact(text) or compared(own_words(text), in_claude))
    if fact:
        return fact
    found = put_plainly(text, wording.first)
    if found:
        return found
    action = in_new_tab(text) or read_command(text)
    if CAN_CONTROL and action and action[0] == "url" and str(action[1]).startswith("https://www.google.com/search?q=") and "&" not in action[1]:
        said = re.sub(r"^(?:(?:wait|actually|right|so|no|oh|well|okay|ok|hold on|like|maybe|first|for now|yeah|now|then|and|also|just)[\s,]+)+", "", own_words(text), flags=re.I)
        live = re.match(r"(?:show me|pull up|open|bring up|give me|check|let me see|see|go to)\b", said, re.I) and right_now.look_up(said, trades)  # "pull up the Clemson score", "show me the economic calendar for tomorrow"
        if live and (right_now.a_team(text) or "google.com/search" not in str(live[1]) or not pages.a_part(own_words(text), controls.FRONT)):  # "pull up the leaderboard" on the PGA's own site is a link there
            HOW["live"] = True
            return live
    if action and action[0] == "url" and action[1].startswith("https://www.google.com/search?q=") and "&" not in action[1]:  # "go to investapedia"
        site = site_by_sound(tidy(POLITE.sub("", BY_NAME.sub("", even_out(text)))))
        action = ("url", site) if site else action
    action = action or another_way(text)
    if CAN_CONTROL and CAN_CLICK and (not action or action[0] in ("click", "press") and SITES.get(simple_name(re.sub(r"\bmail$", "gmail", str(action[1][0]), flags=re.I).split(" ")[-1])) or action[0] == "tab" and action[1][0] == "find"):
        action = click_there(text) or action
    if not action and CAN_CONTROL and not controls.CLAUDE_APP.search(controls.FRONT["app"]) and JUST_AN_APP.match(text) and app_named(JUST_AN_APP.match(text)["n"]):  # "Spotify, please"
        return "app", app_named(JUST_AN_APP.match(text)["n"])
    if action and action[0] == "url" and action[1] and ASKED_NEW.search(text):
        action = "urls", [action[1]]  # voice.py gives each of these its own tab
    if CAN_CONTROL and action and action[0] == "tab" and action[1][0] == "find" and not action[1][2] and re.search(r"\bpage\b", text, re.I) and not re.search(r"\b(?:tab|back|window)\b", text, re.I):
        action = pages.a_part(own_words(text), controls.FRONT) or action  # "open the markets page": a tab you have, or a link right here
    if CAN_CONTROL and action and action[0] == "url" and action[1].startswith("https://www.google.com/search?q=") and "&" not in action[1] and not HOW["live"]:  # a score is a score, whatever's in front
        site = site_in_front()
        part = set(norm(search_words(action)).split()) <= set(norm(text).split()) and pages.a_part(own_words(text), controls.FRONT)  # not "PGA Tour leaderboard", worked out from "the PGA leaderboard"
        if part:
            return part
        if site and "q=site%3A" not in action[1] and re.match(r"(?:(?:wait|actually|right|so|no|oh|well|okay|ok|hold on)[\s,]+)*(?:search|look for|find|type|pull up|bring up|show me)\b" + (r"|(?:go to|take me to|open)\b" if site == "youtube" else ""), own_words(text), re.I) and not re.search(r"\b(?:web|internet|google|online|safari|browser)\b", text, re.I):
            action = "url", search_site(site, parse_qs(action[1].partition("?")[2])["q"][0])  # "search for golf tips" while you're on YouTube
    if CAN_CONTROL and action == ("tab", ("back", [], None)) and controls.CLAUDE_APP.search(controls.FRONT["app"]) and not re.search(r"\b(?:tab|page|site)\b", text, re.I):
        action = "last app", None  # from Claude, back means the app you were in
    if CAN_CONTROL and action and action[0] == "click" and ASKED_NEW.search(text):
        action = "click", (*(*action[1], 0)[:4], "new tab")
    if in_claude and action and action[0] == "url" and FOR_NOTHING.search(str(action[1])):
        return None  # "search for something else" is Claude's to do
    return action or put_plainly(text, wording.instead)


REWORDED = []  # not empty while working out a plainer way of saying the same thing


def put_plainly(text, way):
    """What it comes to in plainer words, or None: "map out a route to Savannah" is directions to Savannah."""
    if not CAN_CONTROL or REWORDED:
        return None
    REWORDED.append(text)
    try:
        better = way(text)
        return better[1] if isinstance(better, tuple) else one(better) if better else None
    finally:
        REWORDED.clear()


def remember(action):
    """Keeps what just happened, so the next thing you say can build on it."""
    if action:
        DID.append((time.time(), action))
        del DID[:-10]
    if action and action[0] == "close" and action[1][0] == "":
        OPENED[:] = OPENED[:-1]
    pages = [action[1]] if action and action[0] == "url" else action[1] if action and action[0] == "urls" else []
    OPENED.extend((time.time(), page) for page in pages if page)
    del OPENED[:-20]
    if pages and pages[-1].startswith(CHART_PAGE):
        query = parse_qs(pages[-1].partition("?")[2])
        LAST.update(symbol=query.get("symbol", [None])[0], frame=query.get("interval", [None])[0], time=time.time())


def click_there(text):
    """"Click compose in Gmail": that button, on that site, wherever you are now."""
    composing = re.fullmatch(r"(?:[\w']+, ?)?compose(?P<g> (?:in|on|into) (?:my |the )?(?:gmail|mail|g mail))?", own_words(text), re.I)
    if composing and (composing["g"] or "mail.google.com" in controls.FRONT["page"]):  # "click compose", with its first word lost
        text = "click compose in Gmail"
    text = re.sub(r"\b(?:into|in to|and|in) (?:mail|g mail|g-mail|jimail)$", "in Gmail", own_words(text), flags=re.I)  # what "in Gmail" gets heard as
    words = re.sub(r"(?<=\w) (?:tab|page|site|website|window|app)$", "", re.sub(r"^(?:(?:now|then|and|just|okay|ok|go ahead and)[\s,]+)+", "", own_words(text), flags=re.I), flags=re.I).split()
    if not words or not re.fullmatch(r"click|tap|press|hit|push|select|choose", words[0], re.I) or len(words) > 12:
        return None
    for size in (2, 1):
        site = SITES.get(simple_name(" ".join(words[-size:])))
        if site and len(words) > size + 1:
            break
    else:
        return None
    rest = " ".join(words[:-size])
    button = re.sub(r"(?: (?:in|on|inside|at|from|of))?(?: (?:my|the))?$", "", rest, flags=re.I)
    here = links_host(site) == links_host(controls.FRONT["page"])
    if button == rest and not here or len(button.split()) < 2 or re.search(r"\b(?:videos?|shorts?|songs?|results?|ones?|links?|channel|profile)\b", button, re.I):
        return None  # "click the first video on YouTube" has its own way
    if here:
        return one(button)
    there, then = one(f"go to {' '.join(words[-size:])}"), one(button)
    return ("steps", [there, then]) if there and there[0] in ("url", "tab") and then and then[0] in ("click", "press") else None


def links_host(address):
    return re.sub(r"^www\.", "", urlparse(address or "").netloc)


def for_claude(text):
    """True if there's a second step only Claude can do. "And see if they have milk" is still shopping."""
    text = re.sub(r"^compare\b|^(?:do )?you think\b|\b(?:and|then) (?:see|check|find out) (?:if|whether|what|how much) (?:they|it|you|\w+(?:'?s)?)\b", "", text, flags=re.I)
    return bool(THEN_THINK.search(text))


def shop_or_trip(text, said=""):
    """Stores, products, food, trips and nights out. A named store wins over "a bus" or "a movie"."""
    tee = TEE_TIME.match(re.sub(r",(?= )", "", text.strip(" .?!"))) if len(text.split()) <= 14 else None
    if tee and re.match(r"$| (?:at|near|around|for|in|on|close|this|next|tomorrow|today|tonight|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b", tee["r"], re.I) and not re.search(r"\b(?:calendar|reminder|is|was|got)\b", text, re.I):  # "find me a tee time at Bethpage"
        where = re.match(r" (?:at|in|on) (?!(?:the )?(?:morning|afternoon|evening|weekend|noon|\d))(?P<p>.+?)(?P<t> (?:for|on|this|next|tomorrow|today|tonight|in the|around|at|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b.*)?$", tee["r"], re.I)
        rest = re.sub(r"^ (?:for|on) ", " ", (where["t"] or "") if where else tee["r"], flags=re.I)
        return outings.google(f"{where['p']} tee times{rest}" if where else f"tee times{rest or ' near me'}{'' if re.search('near|around|close', rest or 'near', re.I) else ' near me'}")
    named = any(m.sure for m in shopping.mentions(text))
    trip = outings.look_up(text) or outings.look_up(said) if said else outings.look_up(text)  # "I want to stay in a hotel": the "want" counts
    if re.search(r"\b(?:Ryder|Presidents'?|Solheim|Walker|Curtis|World|Davis|America'?s) Cup\b", text) and not re.search(r"\b(?:buy|shop|order|shirts?|hats?|jersey|tickets?)\b", text, re.I):
        return trip  # a tournament, and not a truck or a drugstore
    return not named and trip or shopping.shop(text, SYMBOLS, on_charts()) or trip


def whats_on(text):
    """"Tell me what movies are playing" sounds like a question for Claude, but there's a page for it."""
    asked = re.match(r"^(?:(?:can|could|would|will) you |please )*tell me (?P<q>(?:what|which)(?:'s| is)? (?:movies?|films?|concerts?|shows?|events?|playing|showing)\b.+)$", text, re.I)
    return outings.look_up(asked["q"]) if asked else outings.movie_times(text)


MAYBE_OPEN = re.compile(  # "go back to my practice test", "pull up my sales dashboard", "open that article about Nvidia I was reading"
    r"^(?:(?P<b>(?:go|switch|flip|jump|hop|head|take me|bring me|get me)(?: right)? back(?: over)? to|back to|return to|bring back)|(?:(?P<p>pull up|bring up|open(?: up)?|put up|go(?: over)? to|switch(?: over)? to|take me to|get to)|(?P<l>show me|get(?: me)?|find(?: me)?|where's|where is)))"
    r" (?P<w>my|that|the|our) (?P<n>.+?)(?P<i>(?: (?:that |which )?(?:i|we)(?: (?:was|were|had|have|just|got)|'ve)*(?: (?:on|in|at|up|open|opened|reading|watching|looking at|working on|using|doing|before|earlier|pulled up|had))*)?)(?: (?:again|back|back up|real quick|please|(?:from )?(?:earlier|before|this morning|yesterday|last night)|right now|now))*$", re.I)
TOO_PLAIN = set("article articles page pages thing things site website video videos one ones tab tabs post story stuff link about on of for with the a an new old and in to from my that this i was screen desktop phone mouse keys keyboard computer mac laptop window windows file files folder folders place work job house home car room life day week night money mind point way friend friends mom dad name voice part parts section bit point points idea question topic beginning start top end step chapter plan conversation chat subject basics answer reply list code number numbers version draft one".split())


def maybe_open(text):
    """The words to look for among your open tabs, for something that would otherwise go to Claude. None when it isn't asking for something you'd have open."""
    text = back_to_it(tidy(POLITE.sub("", BY_NAME.sub("", even_out(text)))))
    named = re.match(r"^((?i:(?:go|switch|flip|jump|hop|head|take me|bring me)(?: right)? back(?: over)? to|back to|return to)) (?=[A-Z][\w'&.]{3,}(?: [\w'&.]+){0,3}$)", text)
    match = MAYBE_OPEN.match(f"{named[1]} the {text[named.end():]}" if named else text)
    if not match or not CAN_SWITCH or len(match["n"].split()) > 7 or re.search(r"\b(?:and|then|so|because|but|if|when)\b|^(?:part|section|bit|point|question|idea|topic)\b", match["n"], re.I):
        return None
    looking = match["i"].strip() and re.search(r"\b(?:reading|watching|looking|on|open|opened|using|working|had|pulled)\b", match["i"], re.I)
    if match["w"].lower() == "the" and not (match["b"] or looking) or match["l"] and controls.CLAUDE_APP.search(controls.FRONT["app"]) and not looking:
        return None
    found = [word for word in norm(match["n"]).split() if word not in TOO_PLAIN]
    return found if found and (len(found) > 1 or len(found[0]) >= 5) else None


MAYBE_CLOSE = re.compile(rf"^{SHUT} (?P<w>my |the |that |this )(?P<n>.+?)(?P<t> {A_TAB})?$", re.I)  # "close my practice test", "close the news article"


def maybe_close(text):
    """The words to look for among your open tabs, for something to close that isn't called a tab. None when it's about something else."""
    match = MAYBE_CLOSE.match(tidy(own_words(even_out(text))))
    if not match or not CAN_CLOSE or controls.CLAUDE_APP.search(controls.FRONT["app"]) and not match["t"] or len(match["n"].split()) > 6 or re.search(r"\b(?:and|then|so|because|but|if|when|deal|loop|gap|position|trade|account|ticket|issue|app|sidebar|panel|pop ?up|ad|menu|file|folder)\b", match["n"], re.I):
        return None
    found = [word for word in norm(match["n"]).split() if word not in TOO_PLAIN]
    return found if found and (len(found) > 1 or len(found[0]) >= 3) else None


ONE_THING = re.compile(r"^(?:(?:go|switch|flip|jump|hop|head|take me|bring me)(?: right)?(?: back)?(?: over)? to|back to|pull up|bring up|show me|open(?: up)?) (?:the|my|that) (?P<n>(?!(?:first|second|third|fourth|fifth|next|last|other|top|bottom|latest|newest|best|new)\b)\S.{2,40}?) (?:videos?|article|page|site|website|clip|post|story)$", re.I)


def one_thing(text, action):
    """The words to look for among your open tabs before searching for something new: "go to the MrBeast video"."""
    match = ONE_THING.match(tidy(own_words(text))) if CAN_SWITCH and action and action[0] == "url" and re.search(r"[?&](?:q|search_query|k|query)=", str(action[1])) else None
    found = [word for word in norm(match["n"]).split() if word not in TOO_PLAIN] if match else []
    return found if found and max(map(len, found)) >= 4 else None


def pages_for(found):
    return ("urls", found) if isinstance(found, list) else ("url", found)


MY_EMAIL = re.compile(r"(?:(?:open|pull|bring|load|get)(?: me)?(?: up)?|(?:go|take me|switch|head)(?: over)? to|show me|launch)(?: to)? (?:my|your|the|to|two|gee|g|jee|a) ?(?:(?<=my )(?:e-?mails?|inbox)|(?<=your )(?:e-?mail|mail|inbox)|(?:e-?mail )?inbox|(?<=to )mail|(?<=two )mail|(?<=gee )mail|(?<=g )mail|(?<=jee )mail|(?<=a )mail|(?<=my )mail)", re.I)


STRAIGHT_TO = re.compile(r"^(?P<v>(?:let's )?(?:go|head|hop|jump|switch|navigate|get)(?: over| on| back)*(?: ?to| onto| on)|take me (?:back )?to|open(?: up)?|pull (?:me )?up|bring up|visit|load|launch|check out)\s+(?:the |my )?(?P<n>\S.*?)(?:'s)?(?: (?:website|web site|site|home ?page|web ?page))?$", re.I)
NEXT_TIME = re.compile(  # "next" and "please" are dropped as filler words, and "time" would tell the time
    r"(?:(?:ok|okay|alright|maybe|until|till|yes|yeah)[\s,]+)*next time\W*|(?:(?:just|wait|ok|okay|hold on|give me)[\s,]+)*(?:one|a|1) (?:minute|min|moment|second|sec)[\s,]+please\W*|(?:just|wait|give me|hold on)[\s,]+(?:one|a|1) (?:minute|min|moment|second|sec)\W*", re.I)


def read_command(text):
    if outings.IN_TROUBLE.search(text.replace("’", "'")):
        return None  # goes to Claude, never to a search page
    if re.fullmatch(r"(?:press|hit|push|tap) (?:the )?tab(?: (?:key|again|twice))*", tidy(own_words(text)), re.I) and controls.CLAUDE_APP.search(controls.FRONT["app"]):
        return None  # the key, not a tab in Safari
    if CAN_CONTROL and re.search(r"\b(?:on|in) (?:(?:my|the) (?:computer|mac|laptop|macbook|screen)|(?:a|another) (?:new |separate )?tab)\W*$", text, re.I):  # before that's dropped as filler
        found = do_on_mac(own_words(text), bool(BY_NAME.match(text)))
        if found and (found[0] in ("file", "look", "numbers", "newest", "answer") or found == ("browser", "duplicate")):
            return found
    text = OPEN_SITE.sub(r"\1 \2", even_out(text))  # "the YouTube tab that we have open" -> "the YouTube tab"
    text = re.sub(r"^(?:inside(?: of)?|within|over (?:in|on)) (?=(?:the )?[\w.]+)", "in ", text, flags=re.I)
    text = re.sub(r"^((?:on|in) (?:the |my )?[\w'.]+(?: [\w'.]+)?),? (?:can|could|would|will) (?:you|we) (?:please |just )?(?=(?:search|find|look|pull|play|type|go|show|open)\b)", r"\1, ", text, flags=re.I)  # "on YouTube can you search for..."
    wake = WAKE_WORD.match(text)  # "Hey Google, ...": just a habit, unless it's "OK, Google pictures of cats"
    if wake and (not re.search("google", wake.group(), re.I) or QUESTION.match(POLITE.sub("", text[wake.end():])) or PULL.match(POLITE.sub("", text[wake.end():])) or ASK.match(POLITE.sub("", text[wake.end():])) or COMMAND_WORDS.match(POLITE.sub("", text[wake.end():]))):
        text = text[wake.end():]
    by_name = BY_NAME.match(text)  # "Shannon, ..." means: do it here if you can
    text = text[by_name.end():] if by_name else text
    if by_name and CAN_CONTROL and len(text.split()) <= 6 and not re.search(r"\b(?:wrong|instead|again|twice|but|when|because|already|didn't|yesterday|earlier)\b", text, re.I):
        text = TENSE.sub(lambda m: m[1] or m[2] or m[3], text)
    if CAN_CONTROL and re.fullmatch(r"(?:and|in|an|then) ?dictation\W*", text, re.I):  # "end dictation"
        return "dictation", False
    said_now = bool(re.match(r"^(?:(?:ok|okay|alright|and|so|hey|please)[\s,]+)*(?:now|next|then)\b", text, re.I))
    now = said_now and on_charts()
    added = said_now or bool(re.match(r"^(?:(?:ok|okay|alright|so|oh|yeah)[\s,]+)*(?:also|and|plus)\b", text, re.I))
    if CAN_CONTROL and on_charts() and re.fullmatch(r"(?:(?:go|switch|jump|flip|take me|move)(?: over| on)? to |show me |open )?(?:the |my )?next chart(?: tab| over)?", tidy(text), re.I):
        return "tab", ("next", [], None)
    found = CAN_CONTROL and not controls.FRONT["page"].startswith(CHART_PAGE) and (pages.asked(tidy(text), controls.FRONT) or pages.asked(tidy(POLITE.sub("", text)), controls.FRONT))  # YouTube's own pages, Gmail's folders, the next page of results
    if found:
        return found
    if re.search(r"\bnext (?:one|tab|page|window)$", tidy(text), re.I):  # before "next" is dropped as a filler word
        switching = switch_tab(re.sub(r"^.*?(?=\bnext \w+$)", "", tidy(text), flags=re.I)) if len(text.split()) <= 7 and not QUESTION.match(text) else None
        if switching:
            return switching
    said, text = text, tidy(POLITE.sub("", text))
    if CAN_SWITCH and (LAST_ONE_I_WAS_ON.match(text) or re.fullmatch(r"(?:what|which) (?:tab|page|site|website) (?:was|were) (?:i|we)(?: just)?(?: (?:on|in|at|looking at|reading))?(?: (?:before(?: (?:this|that))?|just now|a (?:second|minute) ago|last))*", text, re.I)):
        return "tab", ("back", [], None)
    if MY_EMAIL.fullmatch(text):
        return "url", vocab.MY_EMAIL
    text = mangled_chart(text) or text
    if re.match(r"(?:search|find|play|look ?up)(?:es|s|ing)? (?:is|was|isn't|wasn't|doesn't|does|bar|box|results?|function|feature|engine|volume|button)\b|click[\s\-]through\b", text, re.I) and not re.match(r"(?:search|find|play|look ?up)(?:es|s|ing)? (?:is|was|does|results?|volume) .*\b(?:youtube|google|amazon|safari)$", text, re.I):
        return None  # "search is broken on the site" is about something you're building
    in_claude = bool(controls.CLAUDE_APP.search(controls.FRONT["app"]))
    if CAN_CONTROL and not in_claude and stocks.looks_like(own_words(said), controls.FRONT):  # "is this bullish?"
        return "look", said
    trade = CAN_CONTROL and not in_claude and money.a_trade(own_words(said), one_market, on_charts() or bool(re.search(r"thinkorswim|topstep|tradovate|ninjatrader|schwab|robinhood|webull|fidelity|tradingview", f"{controls.FRONT['app']} {controls.FRONT['page']}", re.I)))
    if trade:
        return "refuse", trade
    if CAN_CONTROL and in_claude and money.without_its_condition(own_words(said)) != own_words(said) and money.a_trade(own_words(said), one_market):
        return None  # "buy Nvidia when it hits 180", said to Claude, isn't shopping
    alert = CAN_CONTROL and price_watch.parse(text)
    if alert:  # "let me know when MNQ hits 22,000"
        return alert
    pointed = CAN_CONTROL and not (stocks.in_front(controls.FRONT) and stocks.about(text, controls.FRONT, one_market, in_claude and not by_name)) and pointing.parse(text)
    if pointed:  # "look this up"
        return pointed
    if CAN_CONTROL and in_claude and pointed is False:
        return None  # said to Claude, "look that up" is for Claude
    show = CAN_CONTROL and not (on_charts() and re.search(r"\bdaily\b", text, re.I)) and terms.a_show(text)
    if show:  # "listen to The Daily"
        return "url", search_site("youtube", show)
    found = CAN_CONTROL and (put_it_on(text) or not in_claude and market_group(own_words(said)) or some_artist(text) or right_now.on_tv(text) or not in_claude and right_now.in_the_news(own_words(said)) or more_about_charts(text) or on_this(text) or stocks.about(text, controls.FRONT, one_market, in_claude and not by_name) or on_the_chart(said) or on_the_chart(text)) or market_view(text)
    if found:
        return found
    if CAN_CONTROL:
        found = do_on_mac(text, bool(by_name)) or re.match(r"next\b", said, re.I) and do_on_mac(tidy(said), bool(by_name))  # "next" was dropped as a filler word
        if found and found[0] == "type" and not to_someone(text) and (SAME_TAB.search(text) or in_context(text, said_now) or here(text, said_now)):
            found = None  # "now type in Nvidia" after a chart means the next chart
        if found:
            return found
    if re.match(r"(?:(?:in|on|into|to|inside)[\s\-]*(?:the )?(?:claude?|clawed|cloud|clod)(?:'?s)?(?: ai)?[\s\-]*(?:chat|app|window|conversation)|(?:in|to) claude|claud)\b", text, re.I):
        return None
    part = section(text)
    if part:
        return "url", part
    clicking = click_on(text) if CLICK_NTH.match(text) else None  # before tabs: "the last link on the page"
    switching = clicking or switch_tab(text) or click_on(text)
    if switching:
        return switching
    exact = STRAIGHT_TO.match(text)
    address = exact and re.fullmatch(r"(?:https?://)?(?:www\.)?(?P<h>[\w\-]+(?:\.[\w\-]+)*\.(?:com|org|net|edu|gov|io|co|ai|app|dev|tv|us|me|fm|gg|info))(?P<p>/\S*)?", exact["n"], re.I)
    if address:  # "go to Match.com" isn't a question about matches
        return "url", not address["p"] and SITES.get(simple_name(exact["n"])) or f"https://{address['h'].lower()}{address['p'] or ''}"
    what_for = exact and re.fullmatch(r"(?P<s>.+?) for (?!(?:this|next|last|the (?:next|last|week|weekend|month|day|year|rest)|today|tonight|tomorrow|yesterday|later|now|january|february|march|april|may|june|july|august|september|october|november|december|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b)(?:(?:the|my|a|an|some) )?(?P<w>\S+(?: \S+){0,4})", exact["n"], re.I)
    if what_for and re.fullmatch(r"(?:all|ball|bowl|vol|fall|call|hall)(?: |-)?(?:in|and|on)|holland|poland|volant?|volend|fallen|rolling", what_for["s"], re.I) and one_market(what_for["w"]):
        return "url", SITES["volland"]  # "Volland for SPX", misheard
    if what_for and simple_name(what_for["s"]) in SITE_SEARCH and not re.search(r"\b(?:this|that|it|me|you|us|him|her|them|sure|now|good|real|free|once|a (?:second|minute|bit|while|sec))\b", what_for["w"], re.I) and not shopping.mentions(what_for["s"]):
        return "url", search_site(simple_name(what_for["s"]), what_for["w"])  # "go to YouTube for golf tips"
    if what_for and simple_name(what_for["s"]) in SITES and simple_name(what_for["s"]) not in {simple_name(site) for site in SITE_SEARCH} and simple_name(what_for["s"]) not in ("news", "maps", "weather", "mail", "calendar", "notes", "music", "photos", "store", "docs", "sheets", "slides", "drive") and not shopping.mentions(what_for["s"]):
        if re.search(r"\b(?:scores?|news|prices?|odds|schedule|standings|stats|recipes?|reviews?|weather|forecast|results?|rankings?|hours|menu|jobs|tickets?|article|story|videos?|latest|highlights)\b", what_for["w"], re.I):
            return "url", google(f"{what_for['w']} {what_for['s']}")  # "pull up ESPN for the Clemson score"
        return "url", SITES[simple_name(what_for["s"])]  # "pull up Volland for SPX"
    its_chart = exact and simple_name(exact["n"]) in ONLY_A_STOCK and re.match(r"(?:pull|bring|put|throw)\b", exact["v"], re.I)  # "pull up SoFi". "Go to SoFi" is the website
    if exact and {norm(exact["n"]), simple_name(exact["n"])} & SITES.keys() and not its_chart and not (on_charts() and one_market(exact["n"])):  # a name Shannon has, before it starts to guess: "go to Epic Games"
        found = named_thing(exact["n"], opening=bool(re.match(r"(?:open|launch|switch)", text, re.I)), going=bool(re.search(r"\bto$", exact["v"], re.I)))
        if found:
            return found
    found = CAN_CONTROL and (one_ticker(text, in_claude) or a_market(text, in_claude) or a_company(text) or a_buffer_fund(text, in_claude) or a_spread(text, in_claude))
    if found:
        return found
    if not re.match(CLOSING, text, re.I) and SAME_TAB.search(text):  # "in that tab, search for Nvidia"
        shorter = tidy(POLITE.sub("", SAME_TAB.sub(" ", text, count=1).strip(" ,")))
        bare = OPENED and time.time() - OPENED[-1][0] < 15 * 60 and len(shorter.split()) <= 6
        if bare and not QUESTION.match(text) and not COMMAND_WORDS.match(shorter):
            said_now, now, text = True, on_charts(), shorter
        text = shorter if site_then(shorter) or PULL.match(shorter) or ASK.match(shorter) or FOLLOW_UP.match(shorter) or re.match(r"(?:type|enter)\b", shorter, re.I) else text
    if not THEN_THINK.search(text):
        found = in_context(text, said_now) or (None if site_then(text) else here(text, said_now))
        if found:
            return found
    found = None
    if OPENED and not for_claude(text) and not re.match(r"claude?\b", text, re.I):  # after a shopping search: "what about Target?", "in black", "also milk"
        age = time.time() - OPENED[-1][0]
        age = 9e9 if in_claude and age > 180 else age  # in Claude's window, "what about Denver?" is soon about something else
        found = shopping.follow_up(text, OPENED[-1][1], age) or shopping.another_item(text, OPENED[-1][1], age, added) or outings.follow_up(said, OPENED[-1][1], age)
    mapped = not found and on_the_map(text)
    if mapped is False and not found and DIRECTIONS.fullmatch(text):
        return None  # nobody knows where Keith lives
    found = found or mapped or not re.match(r"claude?\b", text, re.I) and (shop_or_trip(text, said) if not for_claude(text) else whats_on(text))
    if found:
        return pages_for(found)
    closing = close_tabs(text)
    if closing:
        return closing
    found = site_then(text) or site_then(re.sub(r"^[\w'&]+[,.!?]\s+", "", text))
    if found and not re.match(r"claude\b", text, re.I):
        return "url", found
    found = garbled_open(text)
    if found:
        return "url", found
    if not SAFARI.match(text):
        shorter = tidy(skip_stray_words(text))
        if shorter != text and CAN_CONTROL and not by_name:  # "Q2, play the first video": the rest is read like anything else
            return read_command(shorter)
        text = shorter
        found = site_then(text) or (not re.match(r"claude?\b", text, re.I) and not for_claude(text) and shop_or_trip(text))
        if found:
            return pages_for(found)
    if not text or re.match(r"claude\b", text, re.I):
        return None
    safari = SAFARI.match(text)
    if safari:
        return in_browser(text[safari.end():])
    pull, ask = PULL.match(text), ASK.match(text)
    if IN_SAFARI.search(text) and (pull or ask):
        return in_browser(IN_SAFARI.sub("", text))
    changed = next_chart(text) if FOLLOW_UP.match(text) or FROM_TO.match(text) or ALMOST_STOCK.match(text) else None
    if changed:
        return changed
    if THEN_THINK.search(text) or MAKING.match(text) or QUESTION.match(text) and not ask:
        return None

    asked = pull or ask
    rest = tidy(text[asked.end():]) if asked else text
    if re.match(r"google\b", text, re.I) and simple_name(text) in APPS and simple_name(text) not in SITES:  # "Google Chrome"
        return "app", APPS[simple_name(text)]
    if re.match(r"google\b", text, re.I) and simple_name(text) in SITES:  # "Google Maps"
        return "url", SITES[simple_name(text)]
    if re.match(r"(?:safari|(?:the|my) browser)\b(?!')", rest, re.I):
        return in_browser(re.sub(rf"^(?:safari|(?:the|my) browser)\b{GAP}", "", rest, flags=re.I))
    if not re.search(r"\b(?:my|our)\b", rest, re.I) or TRADINGVIEW.search(rest):
        on_tv = re.match(rf"^(?:over )?(?:on|in|using|to|into)?\s*tradingview\b{GAP}", rest, re.I)
        if on_tv:
            inner = POLITE.sub("", rest[on_tv.end():])
            changed = next_chart(inner) if FOLLOW_UP.match(inner) else None
            if changed:
                return changed
            again = PULL.match(inner) or ASK.match(inner)
            symbols, frame, extra = read_chart(inner[again.end():] if again else inner)
            if not extra:
                return open_charts(symbols, frame)
            if QUESTION.match(inner):
                return None
        found = chart(rest, asked=bool(asked))
        if found and (asked or len(text.split()) <= 10):
            return found
    found = next_chart(text, now)
    if found:
        return found
    if not asked:
        found = site_search(re.sub(r"^on ", "", text, flags=re.I), loose=False)
        return ("url", found) if found else None

    found = site_search(text, loose=False) or site_search(rest, loose=False) or place(rest)
    if found and not PERSONAL.search(rest):
        return "url", found
    if not re.match(r"(?:search|look|google|find|give|want|i |(?:show|get|let) .*\bmy\b)", text, re.I) or by_name:
        found = named_thing(rest, opening=bool(re.match(r"(?:open|launch|lunch|start|fire|switch|go)", text, re.I)), going=bool(re.match(r"(?:go|head|hop|jump|get|navigate) (?:over |on |back )?(?:on ?)?to\b|take me|visit", text, re.I)))
        if found:
            return found
    if PERSONAL.search(rest) or not rest:
        return None
    found = media(rest)
    if found:
        return "url", found
    on_site = re.match(rf"^(?P<q>.+?)(?:'s)?(?: (?:channel|page|profile|account))? on (?:the )?(?P<s>{SITE_NAMES})(?:\.com|'s website| website)?$", rest, re.I)
    part = re.match(rf"^(?:the )?(?P<q>.+?)(?: (?:page|section|tab|part|button|link))? (?:on|at|of) (?:the )?(?P<s>{ANY_SITE})(?:\.com|'s)?(?: (?:website|site|page|homepage))?$", rest, re.I)
    if part and f"{part['s'].lower()} {norm(part['q'])}" in SITES:  # "go into store on apple.com"
        return "url", SITES[f"{part['s'].lower()} {norm(part['q'])}"]
    if part and part["s"].lower() not in SITE_SEARCH and not QUESTION.match(rest) and len(part["q"].split()) <= 5:
        return "url", google(f"{part['s']} {part['q']}")
    if on_site and not QUESTION.match(rest):  # "go to MrBeast on YouTube"
        return "url", search_site(on_site["s"].lower(), on_site["q"])
    if re.search(r"\byoutube channel$", rest, re.I) or (pull and re.search(r"\bchannel$", rest, re.I)):
        return "url", search_site("youtube", channel(rest))
    if re.match(r"(?:watch|play)\b(?! (?:out|the role|devil|along|with|it(?!'s\b| (?-i:[A-Z]))|for)\b)", text, re.I) and len(rest.split()) <= 7 and not re.search(
            r"\b(?:games?|round of|chess|checkers|trivia|tic tac toe|hangman|(?:20|twenty) questions|rock paper|with me|next|previous|again|louder|where i left off|radio|podcast|playlist|audio ?book|alarm)\b", rest, re.I):
        return "url", search_site("youtube", re.sub(r"^(?:me |us )?(?:some |a |the )?(?=\S)", "", rest, flags=re.I) if re.match(r"(?:me|us|some)\b", rest, re.I) else rest)
    unknown = re.match(r"^(?:go|goes|head|hop|get|take me|jump)(?: over| on)?(?: ?to| onto) (?:the )?(?P<n>(?:(?:of|and|the|&|dot)\s+|(?-i:[A-Z\d])[\w'&.\-]*\s*){1,5})$", text, re.I)
    if unknown and not PERSONAL.search(rest) and not re.match(r"(?:step|slide|page|part|chapter|section|line|level|phase|day|week|number|question|problem|exercise|option|plan|bed|sleep|work|school|church|claude?|god|heaven|hell|i\b)", unknown["n"], re.I):
        return "url", google(unknown["n"].strip())
    if pull:
        ticker = re.fullmatch(r"(?:the )?([A-Z]{2,5})", rest)  # "pull up MCL"
        if ticker and ticker[1].lower() in vocab.MARKETS:
            return open_charts([SYMBOLS[ticker[1].lower()]], None)
        if ticker and len(ticker[1]) > 2 and companies.is_ticker(ticker[1]):  # "pull up PJAN"
            return open_charts([ticker[1]], None)
        if on_your_charts(rest):  # "pull up Micron", from someone who lives in charts
            return open_charts([one_market(rest)], None)
        return "url", site_search(rest, loose=True) or google(rest)
    if by_name and re.match(r"(?:show|find|play|watch|get|check)", text, re.I):
        return "url", google(rest)
    if re.match(r"(?:show me|let me see|give me|bring up|check)\b", text, re.I) and on_your_charts(rest):
        return open_charts([one_market(rest)], None)
    return None


def on_your_charts(name):
    """True for a company's name when it's one of your usual charts, or when you open enough charts that this is what you mean by a company."""
    if not CAN_CONTROL or len(name.split()) > 4 or simple_name(name) in SITES or norm(name) in COULD_BE_A_WORD:
        return False
    symbol = one_market(name)
    if symbol and lessons.usual(("url", chart_url(symbol, None))) > 1:
        return True  # one you've opened before, so "D wave" is D-Wave
    return bool(symbol) and name[:1].isupper() and not any(shopping.everyday(word) for word in norm(name).split()) and lessons.charts_often()


def opens_a_chart(action):
    """True for a chart, now or at a time you named."""
    if action and action[0] in ("later", "every"):
        action = would_do(action[1][-1] if action[0] == "every" else action[1][1])
    return bool(action) and action[0] == "url" and str(action[1]).startswith(CHART_PAGE + "?")
