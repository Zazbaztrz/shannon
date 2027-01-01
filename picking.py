"""Picks one of the things on a page of results: "the second one", "go to the first one", "the one from Golf Digest", then "the next one". With places on a map, "directions to the second one".

"Click the second link" has its own rules in commands.py. These are the ways people put it when the list is right there in front of them. Nothing here opens anything, it only says which one. safari.py finds it on the page.
"""

import base64
import re
import struct
import time
from urllib.parse import parse_qs, unquote_plus, urlencode, urlparse

import controls
import links
import shopping
from onward import AFTER, full, plain

RECENT = 30 * 60  # "the next one" still means the list you were on
PICKED = {}  # the last one you opened: {"page": the list it was on, "number": 2, "kind": "", "time": when}
ORDER = {"first": 1, "1st": 1, "top": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4, "fifth": 5, "5th": 5, "sixth": 6, "6th": 6, "seventh": 7, "7th": 7, "eighth": 8, "8th": 8, "ninth": 9, "9th": 9, "tenth": 10, "10th": 10, "last": -1, "bottom": -1}
NUMBER = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
ORD, NUM = "|".join(ORDER), "|".join(NUMBER) + "|10|[1-9]"
KIND = r"one|result|link|video|clip|article|story|headline|listing|item|product|option|post|recipe|place|spot|restaurant|shop|store|hotel|book|thread|thumbnail|episode"
SMALL = (  # words that can come before "the second one" without changing what you want
    "and now then so ok okay also but well no nah nope wait actually please maybe oh uh um er hmm yeah yes yep cool great alright just only can could would will should you we i i'm i'll i'd we'll let let's lets me us go going gonna wanna want need like to get take bring open up pull "
    "show give put on throw start see look looking at hear check out view read watch do pick choose select use play try click tap press hit load move switch skip jump head back in into with for of down over ahead keep launch enter visit").split()
LEAD = (rf"(?!(?:should|do|did|does|(?:would|will|can|could) (?:you|i|we) (?:like|want|need)) )(?!(?:[\w',]+ )*?skip (?!(?:ahead |over |on |down |back )*(?:to|into)\b))"
    rf"(?P<lead>(?:(?:{'|'.join(SMALL)}|not (?:that|this) one|i (?:think|guess|say|said|mean|meant)|(?:how|what) about|what's|what is|the (?:list|results|search))[\s,]+)*)")
DOES = re.compile(r"\b(?:open|show|go|going|take|pull|bring|click|tap|press|hit|play|watch|read|see|look|check|view|get|give|put|try|pick|choose|select|use|start|load|jump|head|skip|switch|move|throw|hear|launch|visit)\b", re.I)
WHERE = r"(?: (?:down|there|here|on the (?:list|page|screen|map)|from the top|in the list|you see|up top))*"
GOOD = r"(?: (?:looks|sounds|seems) (?:good|great|right|fine|perfect|interesting|promising)| (?:will|would) (?:do|work)| works| is fine)?"
NEW_TAB = r"(?P<t>(?: in| into)? (?:a )?new tab)?"
THAT = r"(?:(?:the|that|this) )?(?:very )?"
WHICH = rf"(?:{THAT}(?P<n>{ORD}) (?P<k>{KIND})|number (?P<d>{NUM})|(?:the|that) (?P<n2>{'|'.join(name for name in ORDER if name[:1].isalpha() and name not in ('top', 'bottom', 'last'))}))"
BY_NUMBER = rf"{LEAD}{WHICH}{WHERE}(?: (?:up|on|out))?{GOOD}{NEW_TAB}{AFTER}"
NEXT = rf"{LEAD}{THAT}(?:(?P<w>next|following|previous) (?:{KIND})|(?P<w3>next)|(?:the )?one (?P<w2>after|before)(?: (?:that|this|it))?)(?: up| on)?{NEW_TAB}{AFTER}"
SAYS = r"(?:that |which |where (?:he|she|they) )?(?:talks? about|talking about|about|mentions?|covers?|explains?|explaining|shows?|showing|teaches|says|saying|reads)"
BY_WHAT = (rf"{LEAD}(?:(?:the|that|this) (?:very )?(?P<k>one)|{THAT}(?P<k2>{KIND.partition('|')[2]}|page|site|website)) (?:(?:that(?:'s| is| was)?|which is|who's) )?(?P<how>from|by|on|with|for|at|in|where|called|titled|named|featuring|{SAYS}) (?P<x>\S.*?){NEW_TAB}{AFTER}")
A_WORD = r"(?:(?:St|Dr|Mr|Mrs|Ms|Mt|Ft|Jr)\. |[\w'&-]+(?:\.[\w'&-]+)* )"
ITS_NAME = (rf"{LEAD}(?:the |that )(?P<x2>{A_WORD}{{1,4}}?)(?-i:[Oo]ne|video|article|story|result|link|recipe|post|thread){AFTER}|{LEAD.replace('?P<lead>', '?P<lead3>')}(?:whatever|what) (?P<x3>(?-i:[A-Z])[\w'&. -]{{2,30}}?) (?:has|says|wrote|has to say){AFTER}")
NOT_WHERE = re.compile(r"(?:the |my |its )?(?:start|beginning|very|phone|other|given|following|left|right|middle|top|bottom|side|screen|page|list|end|corner|way|market|chart|sale|time|general|fact|case|mind|there|here|it|that|this|them|me|you|him|her|us)\b", re.I)
# the way to one of them, with places on a map. Every word has to be one of these, so "how long is the wait?" isn't
A_WAY = re.compile(r"\b(?:directions?|navigat\w+|route|(?:the )?way (?:to|there)|(?:quickest|fastest|best|shortest) (?:way|route)|how (?:far|long|close)(?:'s)?|how many (?:minutes|miles)|how (?:do|can|would|could) (?:i|we) get (?:to|there|over)|drive|walk|bike|bus|train|distance|(?:is|was) (?:it|that|this|the (?:place|spot|store|restaurant|shop)) (?:very |too |really )?(?:far|close|near|nearby)|take me|get me there|let's go)\b", re.I)
NOT_A_WAY = re.compile(r"\d|\bwalk-?\s?in\b|\blet's go (?:with|for|ahead|on|over|back|down|up|to)\b|\b(?:open|show|for you|in how|how long will$|get (?:here|to me|that|it)|drive it|like|close it|which direction)\b|\b(?:take|get) (?:that|this|it)\b(?! there)", re.I)
ON_THE_WAY = {*SMALL, *("directions direction navigate navigation navigating route way how far far's long long's many minutes miles is it does would that this the from here there drive driving walk walking bike biking ride ride's drive's bus train transit quickest fastest best shortest distance "
    "what's what which away by car foot place spot store restaurant shop close near nearby how's a was very too really").split()} - {"wait", "keep", "read", "watch", "hear", "play", "back"}
MODES = ((r"walk\w*|foot", "walking"), (r"bik\w+|bike", "bicycling"), (r"bus|train|transit", "transit"))
ONE_OF_THE_PLACES = rf"(?P<before>.*?)\s*\b(?:{THAT}(?P<n>{ORD}) (?:{KIND})|number (?P<d>{NUM})|the (?P<near>closest|nearest) (?:{KIND})|(?:the |that )?one (?:on|in|at|by|near) (?P<x>\S.*?)|the (?P<x2>(?:[\w'&.-]+ ){{1,3}}?)one){WHERE}(?: from here)?{AFTER}"


def a_list(page):
    """True for a page that's a list of things to pick from: search results, a store's shelves, places on a map, YouTube."""
    import commands

    parts = urlparse(page or "")
    host = re.sub(r"^www\.", "", parts.netloc.lower())
    if not host or links.hands_off(page):
        return False
    if re.search(r"(?:^|\.)google\.\w+(?:\.\w+)?$", host):
        return parts.path == "/search" or parts.path.startswith("/maps/search") or host.startswith(("news.", "scholar.", "books."))
    if host.endswith("youtube.com"):
        return bool(re.match(r"/?$|/(?:results|@|c/|channel/|user/|feed/|playlist|hashtag/)", parts.path))
    asked = set(parse_qs(parts.query)) & set(commands.SEARCHED_FOR)
    return bool(shopping.last_search(page)) or bool(asked) and bool(re.search(r"^/?$|search|/s$|results|find|sch/|catalog", parts.path, re.I))


def on(text, by_name=False):
    """What to do for "the second one", or None when it's about something else."""
    said = plain(text)
    page = controls.FRONT.get("page") or ""
    if not 1 <= len(said.split()) <= 14 or controls.CLAUDE_APP.search(controls.FRONT["app"]) and not by_name:
        return None
    lately = bool(PICKED) and time.time() - PICKED["time"] < RECENT and bool(page) and not links.hands_off(page)
    here = a_list(page) or lately and page == PICKED["page"]
    from_it = not here and lately and same_place(page)
    if not here and not from_it:
        again = full(r"(?:\w+[\s,]+){0,3}?(?:go|head|jump|take me|get) back\b.*\b(?:open|click|play|try|pick|choose|check|look|watch|tap|press|hit|show)\b.*", said) and by_number(said)
        if again and again[1][0] == "" and page.startswith("http") and not links.hands_off(page):
            return "steps", [("tab", ("back", [], None)), again]  # one you opened by hand, so the list is the page before this one
        story = by_number(said) if page.startswith("http") and not full(r"(?:what's|what is|who|when|how|why)\b.*", said) and not links.hands_off(page) else None  # "the second story", on a front page
        story = story if story and story[1][2] == "result" and full(r".*\b(?:story|article|headline|post)\b.*", said) else None
        return ("steps", [story, ("read", "page")]) if story and full(r"(?:.*\b)?read me\b.+", said) else story
    click = here and "/maps/search" in page and the_way(said, page) or by_number(said) or following_on(said, page, here) or by_what(said, PICKED["page"] if from_it else page)
    if not click or click[0] != "click":
        return click or None
    steps = ([("back to", PICKED["page"])] if from_it else []) + [click] + ([("read", "page")] if full(r"(?:.*\b)?read me\b.+", said) else [])
    return ("steps", steps) if len(steps) > 1 else click


def same_place(page):
    """True when that's still the page you opened from the list, or one on the same site."""
    there = PICKED.get("there")
    return not there or urlparse(there).netloc.replace("www.", "") == urlparse(page).netloc.replace("www.", "")


def by_number(said):
    match = full(BY_NUMBER, said)
    does = bool(match) and DOES.search(match["lead"])
    if not match or match["d"] and (controls.NUMBERS or full(r"(?:.*\b)?(?:what's|what is)\W*", match["lead"])):  # those are the numbers on the screen
        return None
    number = ORDER[(match["n"] or match["n2"]).lower()] if match["n"] or match["n2"] else NUMBER.get(match["d"].lower()) or int(match["d"])
    if not does and (number < 0 or match["n2"]):  # "the last one" on its own is the one before this, and "the second" could be anything
        return None
    kind = (match["k"] or "one").lower()
    kind = {"one": "", "link": "link", "video": "video", "clip": "video", "thumbnail": ""}.get(kind, "result")
    return "click", ("", number, kind, *((0, "new tab") if match["t"] else ()))


def following_on(said, page, here):
    """"The next one", after you've opened one of them."""
    match = full(NEXT, said)
    if not match or not PICKED or time.time() - PICKED["time"] > RECENT or PICKED["number"] < 1 or re.search(r"youtube\.com/(?:watch|shorts)", page) and "youtube.com" in PICKED["page"] and not re.search(r"\bback\b", match["lead"], re.I):  # with a video on, that's the next video
        return None
    if match["w3"] and here and not DOES.search(match["lead"]):
        return None  # just "next", with the list itself up, could be anything
    number = PICKED["number"] + (1 if (match["w"] or match["w2"] or match["w3"]).lower() in ("next", "following", "after") else -1)
    return ("click", (PICKED.get("only") or "", number, PICKED["kind"], *((0, "new tab") if match["t"] else ()))) if number > 0 else None


def a_name(words):
    """True for "Golf Digest", not for "red", "best" or "second"."""
    return bool(re.search(r"(?-i:[A-Z])", words)) and not full(rf"(?:{ORD}|{NUM}|next|other|same|right|wrong|best|new|old|only|[A-Z]?)", words) and not full(r"I|I'm|I'll|That|This|What|Which|Is|Are|Was", words.split()[0])


def by_what(said, page):
    """"The one from Golf Digest", "the Rick Shiels one"."""
    tube, match = "youtube.com" in page, full(BY_WHAT, said)
    if match:
        how, words = match["how"].lower(), re.split(r"(?<=\w{3})[.?!]\s|\s-\s|,? because\b|,\s+(?=(?:there|this|it|they|that|we|i|so|cause|he|she|the)\b)", match["x"], flags=re.I)[0]
        about = full(SAYS, how) or how in ("from", "by", "called", "titled", "named")
        if NOT_WHERE.match(words) or len(words.split()) > 9 or how in ("from", "at", "in") and words[:1].isdigit() or not match["k"] and not about:
            return None  # "play the video from the start", "show me the page in Spanish"
        whose = "by " if tube and how in ("from", "by") else "from " if how in ("from", "by") else ""
        return "click", (whose + words, 0, "", *((0, "new tab") if match["t"] else ()))
    match = full(ITS_NAME, said)
    if match and match["x3"]:
        return "click", (f"{'by' if tube else 'from'} {match['x3'].strip()}", 0, "")
    if not match or not a_name(match["x2"].strip()) or shopping.last_search(page) and not DOES.search(match["lead"]):
        return None  # a store looks for "the Titleist one" itself
    return "click", (("by " if tube else "") + match["x2"].strip(), 0, "")


def the_way(said, page):
    """"Directions to the second one", "how far is the one on Main Street?", with places on a map."""
    match = full(ONE_OF_THE_PLACES, said)
    if not match or not A_WAY.search(match["before"] + " to") or not set(re.findall(r"[a-z']+", match["before"].lower())) <= ON_THE_WAY or full(r"(?:.*\b)?(?:want|like|need|let's|wanna) (?:to )?go to", match["before"]):
        return None
    where = " ".join(filter(None, ["directions", next((mode for words, mode in MODES if re.search(rf"\b(?:{words})\b", match["before"], re.I)), "")]))
    if match["near"]:  # the list isn't in that order, but asking the way to "coffee shops" is
        import commands

        return "url", shopping.directions(re.sub(r" (?:near me|nearby)$", "", commands.search_words(("url", page)), flags=re.I), where[11:])
    if match["x"] or match["x2"]:
        words = (match["x"] or match["x2"]).strip()
        return ("click", (words, 0, "", 0, where)) if match["x"] or a_name(words) else None
    return "click", ("", ORDER[match["n"].lower()] if match["n"] else NUMBER.get(match["d"].lower()) or int(match["d"]), "", 0, where)


def picked(action, page, there=""):
    """You're opening that one. page: the page it's on. there: where it goes."""
    steps = action[1] if action and action[0] == "steps" else [action] if action else []
    page = next((what for kind, what in steps if kind == "back to"), page)
    click = next((what for kind, what in reversed(steps) if kind == "click"), None)
    if click and isinstance(click[1], int) and click[1] and not str(click[4:]).startswith("('directions"):
        PICKED.clear()
        PICKED.update(page=page, number=click[1], kind=click[2], time=time.time(), there=there, only=click[0] if str(click[0]).startswith("itself ") else "")


# ---------------------------------------------------------------- the way to a place on the map


def place_id(address):
    """Google's own number for a place, out of the address of its page. It writes it two ways."""
    given = re.search(r"!19s(ChIJ[\w-]+)", address)
    if given:
        return given[1]
    halves = re.search(r"!1s0x([0-9a-f]{1,16}):0x([0-9a-f]{1,16})", address, re.I)
    return base64.urlsafe_b64encode(b"\x0a\x12\x09" + struct.pack("<Q", int(halves[1], 16)) + b"\x11" + struct.pack("<Q", int(halves[2], 16))).decode().rstrip("=") if halves else ""


def way_to(address, name="", mode=""):
    """Directions to that very place, and not another one of the same name."""
    called = re.search(r"/maps/place/([^/?]+)", address)
    name = unquote_plus(called[1]) if called else name
    where = place_id(address)
    return "https://www.google.com/maps/dir/?" + urlencode({"api": "1", "destination": name, **({"destination_place_id": where} if where else {}), **({"travelmode": mode} if mode else {})})


def to_it(text, by_name=False):
    """"Directions", "how far is it?", with a place up on the map: that one, whatever you talked about before."""
    page, said = controls.FRONT.get("page") or "", plain(text)
    if "google." not in urlparse(page).netloc or "/maps/place/" not in page or not 1 <= len(said.split()) <= 12:
        return None
    if not A_WAY.search(said) or NOT_A_WAY.search(said) or not set(re.findall(r"[a-z']+", said.lower())) <= ON_THE_WAY:
        return None
    return "url", way_to(page, mode=next((mode for words, mode in MODES if re.search(rf"\b(?:{words})\b", said, re.I)), ""))
