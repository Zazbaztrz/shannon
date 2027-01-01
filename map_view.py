"""What you say about the map itself, with Google Maps up: "zoom in on the map", "satellite view", "show the traffic", "street view".

The places on it are in spots.py and picking.py. Google has an address for every kind of map, so most of these just open it:
https://developers.google.com/maps/documentation/urls/get-started
"""

import re
from urllib.parse import parse_qs, quote_plus, urlencode, urlsplit

import controls

MAPS = "https://www.google.com/maps/"
LEAD = r"(?:(?:can|could|would) (?:you|i|we) |please |let me |let's |i (?:want|wanna|need|would like)(?: to)? |now |okay |ok |and |just )*"
TAIL = r"(?: (?:please|now|for me|real quick|again))*"
SEE = r"(?:show(?: me)?|see|view|check|pull up|bring up|open|look at|give me|get me|display|turn on|switch on|switch (?:over )?to|go (?:in)?to|put on|add|use|try)"
IT = r"(?:it|this|that|the map|this map|everything|this place|this area|the area)"
MUCH = r"(?: (?:a (?:little|bit|lot|tad|touch)(?: (?:bit|more|closer|further|farther))?|some(?: more)?|more|closer|further|farther|all the way))?"
SATELLITE = r"(?:satellite|aerial|overhead|bird'?s[- ]eye)"
LAYERS = (  # what Google's address calls each one
    (r"traffic", "layer=traffic"), (r"(?:public )?transit|bus(?:es)?|trains?|subway|metro|transit", "layer=transit"), (r"bik(?:e|es|ing)|bicycl(?:e|es|ing)", "layer=bicycling"), (r"terrain|hills|elevation|topograph\w*|mountains", "basemap=terrain"),
)
KIND = r"(?P<k>traffic|(?:public )?transit|bus(?:es)?|trains?|subway|metro|bik(?:es?|ing)|bicycl(?:es?|ing)|terrain|hills|elevation|topograph\w*)"


def ready(words):
    return re.compile(rf"{LEAD}(?:{words}){TAIL}", re.I)


CLOSER = ready(
    rf"zoom(?: {IT})?(?P<a> way| all the way)? (?P<d>in|out)(?P<b>{MUCH})(?: (?:on|of|in|from) (?:the|this|that) map)?|make (?:the|this|that) map (?:a (?:little|bit|lot) )?(?P<d2>bigger|larger|smaller)"
    r"|(?:get|take|have) (?:me )?(?P<d3>a closer look) at (?:the|this|that) map|(?:get|move|go) (?P<d4>closer)(?: (?:in|up))?(?: on (?:the|this|that) map)?")
OVER = ready(r"(?:zoom in (?:on|to|over)|center (?:it |the map |this )?(?:on|over)|move (?:it|the map) (?:over )?to) (?P<p>\S.{1,50}?)")
ABOVE = ready(
    rf"(?:(?:{SEE}|(?:switch|change|turn|make|put|set)(?: {IT})?(?: (?:over|back))?(?: (?:in)?to| on| in)?|show me {IT}|see {IT}|show {IT}) )?(?:in |on |as )?(?:the |a |an )?{SATELLITE}(?: (?:view|mode|map|maps|image|imagery|picture|photo|layer|version))?(?: on)?(?: of {IT})?"
    rf"|(?:show me|see|show|what does|what's)(?: {IT})?(?: looks?(?: like)?)? from (?:above|space|the (?:sky|air))")
FLAT = ready(
    rf"(?:(?:{SEE}|(?:switch|change|turn|go|put|take)(?: {IT})?(?: (?:over|back))? (?:in)?to|back to) )?(?:the |a )?(?:(?:regular|normal|default|standard|plain|road|original|ordinary) (?:map|view)(?: view)?|map (?:view|mode))(?: back)?"
    rf"|(?:switch|change|turn|go)(?: it)? back to (?:the )?map|(?:turn off|get rid of|exit|leave|hide|remove|no(?: more)?|switch off|undo)(?: the)? {SATELLITE}(?: (?:view|mode|map))?|turn(?: the)? {SATELLITE}(?: (?:view|mode|map))? off")
LAYER = ready(
    rf"(?:{SEE} |how(?:'s| is) |what(?:'s| is) )?(?:the |any |all the )?(?:live |current |local )?{KIND}(?: (?:layer|view|map|lines?|lanes?|paths?|trails?|routes?|conditions|info|stops))?(?: like)?(?: (?:looking|on|here|around here|there|on (?:the|this|that) map|right now|now|today))*")
NO_LAYER = ready(rf"(?:(?:turn off|switch off|hide|remove|get rid of|take off|clear|no(?: more)?)(?: the)? {KIND}|turn(?: the)? {KIND.replace('<k>', '<k2>')} off)(?: (?:layer|view|lines?|lanes?|map))?(?: on (?:the|this) map)?")
STREET = ready(rf"(?:{SEE} )?(?:the |a )?street[- ]?view(?: of (?:{IT}|here))?|what(?:'s| does) (?:{IT})(?: looks?)?(?: like)? (?:from|on) the (?:street|road|outside|front)")
THIS_AREA = ready(r"search(?: for (?:it|that|them))?(?: again)? (?:in )?(?:(?:this|that) (?:area|part|spot|neighborhood)(?: of (?:the|this) map)?|(?:around |over )?here)|(?:redo|do|run|try|update|refresh)(?: (?:the|that|this|my))? (?:search|results)(?: again)?(?: (?:(?:around |over )?here|in this area|for this area))?")
ON_ME = ready(r"(?:center|zoom in|zoom|focus)(?: (?:it|the map|this))? (?:on|to|in on|over) (?:me|my location|where i am)|(?:(?:show(?: me)?|go (?:back )?to|see|take me (?:back )?to|jump to|where's) )?my (?:current )?location(?: on (?:the|this) map)?|where am i on (?:the|this) map")
BY_STARS = ready(r"(?:sort|order|rank|filter|list|put)(?: (?:it|these|them|those|the results))? by (?:the )?(?:rating|ratings|review|reviews|stars|best|highest rated|best rated)|(?:the )?(?:highest|best|top)[- ]rated(?: (?:ones?|places?|spots?))?(?: first)?")
IN_PLACE = re.compile(
    r"(?:(?:ok|okay|no|nah|actually|and|now|let's|lets|wait)[\s,]+)*(?:(?:try|do|show me|look for|find(?: me)?|search(?: for)?|how about|what about)(?: (?:a|an|some))? )?"
    r"(?P<q>(?!.*\b(?:i|i'll|we|you|they|he|she|it|this|that|one|do|take|have|make|go|get|can|will|at|to|then|the|walk\w*|driv\w*|bik\w*|train|bus|there|here|home|number|what|how|when)\b)[a-z][\w'&-]*(?: [\w'&-]+){0,2}) instead", re.I)
LINK_TO_IT = ready(r"(?:share|copy|(?:send me|get(?: me)?|grab) (?:a|the) link (?:to|for|of))(?: (?:a|the) link (?:to|for|of))? (?:this|that|the) (?:place|spot|restaurant|location|map|route|business|shop|store)")
FROM_ABOVE = ready(rf"(?:(?:{SEE}|find(?: me)?) )?(?:the |a |an )?{SATELLITE} (?:view|map) (?:of|for|over) (?P<p>\S.{{1,50}}?)|what does (?P<p2>\S.{{1,50}}?) look like from (?:above|space|the (?:sky|air))")
A_MAP = ready(r"(?:show(?: me)?|pull up|bring up|open(?: up)?|give me|get me|i need|look at) (?:a|the) map")
TRAFFIC_MAP = ready(r"(?:show(?: me)?|pull up|bring up|open(?: up)?|check|look at) (?:a |the )?(?:live |local )?traffic(?: map| conditions)")
NOT_A_PLACE = re.compile(r"(?:this|that|it|them|me|us|the (?:map|screen|page|chart|picture|image|text|words?|first|second|third|next|last|other|top|bottom|left|right|middle|corner|details?|numbers?))\b", re.I)
WORTH_A_LOOK = re.compile(r"satellite|aerial|overhead|from (?:above|space|the sky)|bird'?s|traffic|\bmap\b", re.I)


def there(page):
    """Where the map is: {"center": "32.78,-79.93", "zoom": "13"}. From above, the address has how high up it is and no zoom."""
    at = re.search(r"@(-?\d+\.?\d*),(-?\d+\.?\d*),(\d+\.?\d*)([a-z])", page)
    return {"center": f"{at[1]},{at[2]}", **({"zoom": str(round(float(at[3])))} if at[4] == "z" else {})} if at else {}


def a_map(page, **more):
    return "url", f"{MAPS}@?" + urlencode({"api": "1", "map_action": "map", **there(page), **more})


def from_the_street(page):
    """The address of street view at the place that's up, or ""."""
    spot = "/maps/place/" in page and (re.search(r"!3d(-?\d+\.?\d*)!4d(-?\d+\.?\d*)", page) or re.search(r"@(-?\d+\.?\d*),(-?\d+\.?\d*)", page))
    return f"{MAPS}@?" + urlencode({"api": "1", "map_action": "pano", "viewpoint": f"{spot[1]},{spot[2]}"}) if spot else ""


def say(words):
    return "answer", ("say", words)


def find(place):
    return "url", f"{MAPS}search/?api=1&query={quote_plus(place)}"


def a_name(words):
    """Somewhere by name: "Springfield", "the Old Mill". Not "the details"."""
    return bool(words) and not NOT_A_PLACE.match(words) and bool(re.search(r"(?:^|\s)[A-Z]", words))


def on(text):
    """The action for what you said about the map, or None when it's about something else."""
    page, app = controls.FRONT.get("page") or "", controls.FRONT.get("app") or ""
    here = "google.com/maps" in page
    if not here and not WORTH_A_LOOK.search(text) or controls.CLAUDE_APP.search(app):
        return None
    said = re.sub(r"[\s,.!?]+$", "", text.replace("\u2019", "'").strip())
    from_above = FROM_ABOVE.fullmatch(said)
    if from_above and a_name(from_above["p"] or from_above["p2"]):
        return "steps", [find(from_above["p"] or from_above["p2"]), ("map view", "satellite")]
    if TRAFFIC_MAP.fullmatch(said) and not here:
        return a_map("", layer="traffic")
    if A_MAP.fullmatch(said) and not here and not re.search(r"tradingview\.com|google\.com/(?:search|travel)|/maps\b", page):  # on a search, it's those places on the map
        return "url", MAPS.rstrip("/")
    return on_it(said, page) if here else None


def on_it(said, page):
    """The same, with a map in front of you."""
    above, route = bool(re.search(r"!3m\d+!1e3", page.partition("/data=")[2].partition("?")[0])), "/maps/dir/" in page  # !5m1!1e3 is only the bike lanes
    match = CLOSER.fullmatch(said)
    if match:
        out = match["d"] == "out" or (match["d2"] or "").lower() == "smaller"
        return "browser", f"zoom {'out' if out else 'in'}" + (" a lot" if match["a"] or re.search(r"a lot|all the way", match["b"] or "", re.I) else "")
    if ON_ME.fullmatch(said):
        return "press", ("show your location", "")
    match = OVER.fullmatch(said)
    if match and a_name(match["p"]):
        return find(match["p"])
    if ABOVE.fullmatch(said):
        return say("It's on satellite already.") if above else ("map view", "satellite")
    if FLAT.fullmatch(said):
        return ("map view", "map") if above else say("It's on the regular map already.")
    if NO_LAYER.fullmatch(said):
        return None if route else a_map(page)
    match = LAYER.fullmatch(said)
    if match:
        which = next(name for words, name in LAYERS if re.fullmatch(words, match["k"], re.I))
        if route:
            return say("The colors on the route are the traffic: blue is clear, orange is slow, and red is barely moving.") if "traffic" in which else None
        return a_map(page, **dict([which.split("=")]))
    if STREET.fullmatch(said):
        seen = from_the_street(page)
        return ("url", seen) if seen else ("map view", "street") if "/maps/search" in page else None
    if LINK_TO_IT.fullmatch(said):
        return "browser", "copy link"
    if "/maps/search" not in page:
        return None
    if THIS_AREA.fullmatch(said):
        return "press", ("search this area", "button")
    if BY_STARS.fullmatch(said):
        return "spot", ("best", "rated", 0)
    match = IN_PLACE.fullmatch(said)
    if match:
        near = re.search(r"near me|nearby", " ".join([urlsplit(page).path.replace("+", " "), *parse_qs(urlsplit(page).query).get("query", [])]), re.I)
        what = match["q"] if match.start("q") or re.search(r"[A-Z]", match["q"][1:]) else match["q"][:1].lower() + match["q"][1:]
        return find(what + (" near me" if near else ""))
    return None
