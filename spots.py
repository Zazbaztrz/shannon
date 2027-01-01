"""What Google Maps says about the place in front of you, or about a list of them, so you don't have to look for it.

    "What time do they close?"  "What's their number?"  "Do they have outdoor seating?"  "Call them"      with a place up
    "Which one has the best reviews?"  "Which ones are open?"  "Take me to the best one"                 with a list up
    "What time does Costco close?"                                                                        with nothing up: she finds it first

It reads the page the way VoiceOver does. The only things it presses are the page's own tabs and arrows. A call only gets as far as your Mac asking you.
"""

import re
import time
from datetime import datetime, timedelta
from urllib.parse import parse_qs, unquote_plus, urlencode, urlparse

import controls
import links
from picking import A_WAY, KIND, LEAD, NOT_A_WAY, NUM, NUMBER, ON_THE_WAY, ORD, ORDER, way_to
from onward import AFTER, full, plain

KEPT = globals()  # this survives when Shannon picks up new versions of its files
CHOSEN = KEPT.get("CHOSEN", {})  # the one she just told you about: {"page": the list it's on, "name", "address", "time"}. "Take me there" is that one
ASKED = KEPT.get("ASKED", {})  # the last thing you asked: {"target": ("closes", "", 0), "time"}, for "what about Saturday?"
RECENT = 5 * 60
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
HOLIDAYS = r"new year'?s(?: eve| day)?|christmas(?: eve| day)?|thanksgiving(?: day)?|easter(?: sunday)?|memorial day|labor day|independence day|the (?:fourth|4th) of july|presidents'? day|veterans day|mother'?s day|father'?s day|halloween|valentine'?s day"

# ---------------------------------------------------------------- the questions

SO = r"(?:(?:and|so|yo|ok|okay|cool|great|now|then|yes|yeah|yep|hey|oh|um+|uh+|alright|please|wait|well|actually|shannon|perfect|awesome|sweet|sure|thanks|thank you|(?:sounds|looks) (?:good|great)|got it|no|nope|also|but)[\s,.!]+)*"
PLACE_NAMES = "place spot store shop restaurant bar cafe café hotel gym kitchen pharmacy pool location branch theater theatre diner bakery pub club salon clinic hospital school church park museum mall bank library office course range brewery deli grill pizzeria steakhouse".split()
A_PLACE = rf"(?:{'|'.join(PLACE_NAMES)})"
NOT_A_NAME = rf"(?!(?:the )?(?:{'|'.join(DAYS)}|{HOLIDAYS}|today|tomorrow|tonight|weekends?|weekdays?|they|them|it|there|market|stock market|i|you|we|he|she|i'm|you're)s?\b)"
STRICT = rf"{NOT_A_NAME}(?:the |that )?(?-i:[A-Z])[\w&.-]*(?:'[a-z]+)??(?: (?:(?-i:[A-Z&])[\w&.-]*(?:'[a-z]+)??|and|of|the|on|n)){{0,4}}?"  # a name, when a place or a list is up: "the Starbucks", "Trader Joe's"
LOOSE = rf"{NOT_A_NAME}(?:the |my )?(?:closest |nearest )?\S.*?"  # and anything at all, once it's known to be about a place
WHEN = (rf"(?P<w>(?: (?:right now|now|currently|today|tonight|tomorrow|still|at the moment|already|again|next|this (?:morning|afternoon|evening|weekend|week)|(?:on |for |in |over |during )?(?:the )?(?:(?:{'|'.join(DAYS)})s?|weekends?|weekdays?|{HOLIDAYS})(?: (?:mornings?|afternoons?|evenings?|nights?))?"
    r"|morning|for me|there|here|then|exactly|anymore|yet|late|early|normally|usually))*)")
CLOCK = r"(?:\d{1,2}(?::\d\d)?|noon|midnight|ten|eleven|nine|eight|seven|six|twelve)(?: ?(?:[ap]\.?m\.?|o'?clock|tonight|today|at night))*"
FEATURES = {  # {what it is: (how you'd ask, how Google puts it)}
    "drive-through": (r"drive[- ]?(?:through|thru)s?", r"drive-?\s?(?:through|thru)"), "outdoor seating": (r"(?:outdoor|outside|patio) (?:seating|sitting|seats|tables|dining|area)|patio|outdoor", r"outdoor seating|patio|rooftop"), "wi-fi": (r"wi-?fi|internet", r"wi-?fi"),
    "delivery": (r"deliver(?:y|ies)?", r"deliver"), "takeout": (r"take[- ]?out|take[- ]?away|carry[- ]?out|to[- ]go(?: orders)?|pick[- ]?up|curbside(?: pick-?up)?", r"takeout|take-?away|curbside pickup|in-store pickup"), "dine-in": (r"dine[- ]?in|indoor (?:seating|dining)|sit[- ]down", r"dine-in"),
    "reservations": (r"reservations?|bookings?|walk-?ins", r"reservations?\b|(?:reserve|book|find) a table"), "parking": (r"parking(?: lot| garage| spots?| spaces?)?", r"parking"), "credit cards": (r"(?:credit |debit |credit and debit )?cards?|visa|mastercard|amex|american express", r"(?:credit|debit) cards"),
    "apple pay": (r"apple pay|google pay|tap to pay|contactless(?: payments?)?", r"nfc|mobile payments|apple pay"), "cash": (r"cash", r"cash[- ]only"), "vegan": (r"vegan", r"vegan"), "vegetarian": (r"vegetarian", r"vegetarian"), "gluten-free": (r"gluten[- ]free", r"gluten"), "halal": (r"halal", r"halal"), "kosher": (r"kosher", r"kosher"), "organic": (r"organic", r"organic"),
    "dogs": (r"dogs?|pets?", r"dogs?\b|pet[- ]friendly"), "kids": (r"kid'?s'? menu|high ?chairs?|kids?|children|changing tables?", r"good for kids|kids' menu|high chairs?|family-friendly|changing table"), "wheelchair": (r"(?:wheelchair|handicapp?(?:ed)?)(?: (?:access|ramps?|accessible|entrance|parking))?", r"wheelchair"),
    "restroom": (r"(?:public )?(?:rest|bath)rooms?|toilets?", r"restroom|toilet"), "live music": (r"live (?:music|bands?|entertainment)|karaoke", r"live (?:music|performances)|karaoke"), "happy hour": (r"happy hours?", r"happy[- ]hour"), "breakfast": (r"breakfast", r"breakfast"), "brunch": (r"brunch", r"brunch"), "lunch": (r"lunch", r"lunch"), "dinner": (r"dinner", r"dinner"),
    "dessert": (r"desserts?", r"dessert"), "coffee": (r"coffee|espresso", r"coffee"), "alcohol": (r"alcohol|beers?|wine|cocktails?|liquor|drinks|(?:full )?bar", r"alcohol|beer|wine|cocktails|liquor|bar onsite"), "tvs": (r"tvs?|sports on(?: tv)?|the game on", r"sports|\btvs?\b"), "catering": (r"catering|cater", r"catering"),
    "a private room": (r"private (?:dining )?rooms?", r"private dining"), "a rooftop": (r"rooftop", r"rooftop"), "a fireplace": (r"fireplace", r"fireplace"), "a play area": (r"play ?(?:area|ground|place)", r"play ?(?:area|ground|place)"), "healthy options": (r"healthy (?:options|food)|salads?", r"healthy|salad"),
}
ONES = r"(?:one|place|spot|store|shop|restaurant|coffee shop|cafe|bar|hotel|option)"
BEST_WORDS = rf"best(?:[- ](?:rated|reviewed|ranked))?|(?:top|highest)[- ](?:rated|reviewed|ranked|rating)|most (?:highly|well)[- ](?:rated|reviewed)|(?:top|highest)(?= (?:{ONES}) by )"
MOST_WORDS = r"most (?:popular|reviewed)|busiest"
HOW = {  # which one of a list: {how: what it's called}
    "rated": rf"(?:{BEST_WORDS})", "reviewed": rf"(?:{MOST_WORDS})", "cheapest": r"(?:cheapest|least expensive|most affordable|least pricey)", "priciest": r"(?:most expensive|fanciest|priciest|most upscale)",
}
WITH_THE = {"rated": r"(?:best|highest|top|better|greatest) (?:google |customer )?(?:reviews?|ratings?|stars?|scores?)|most stars", "reviewed": r"most (?:reviews?|ratings?)", "cheapest": r"(?:lowest|best|cheapest) prices?", "priciest": r"highest prices?"}
WHICH = r"(?:which|what|who)(?: (?:one|place|spot|store|shop|restaurant|coffee shop|cafe|bar|hotel|of (?:these|them|those|the (?:places|options))))?"


def ways(who):
    """[(a pattern, what it asks)]. who: what a place can be called."""
    def w(tag=""):  # who it's about. The names can only be used once in a pattern, so a second one gets a tag
        return rf"(?:(?P<they{tag}>they|them|it|this(?: {A_PLACE}| one)?|that(?: {A_PLACE}| one)?|the {A_PLACE})|(?:the |that )?(?P<n{tag}>{ORD}) (?:{KIND})|number (?P<d{tag}>{NUM})|(?P<x{tag}>{who}))"

    their = rf"(?:their|its|the|(?:the |that )?(?P<n2>{ORD}) (?:{KIND})'s|number (?P<d2>{NUM})'s|(?P<x2>{who})'s?)"
    of = rf"(?: (?:for|of|at|on|to) {w('3')})?"
    a, feature = r"(?:any |a |an |free |some |good |decent |much |the )*", "|".join(f"(?:{asks})" for asks, _ in FEATURES.values())
    kind_of_hours = rf"(?:(?P<w2>today|tomorrow|(?:{'|'.join(DAYS)})|weekend|weekday|holiday|{HOLIDAYS})(?:'s)? )?(?:store |opening |business |working |regular |normal |operating |open )?"
    get = r"(?:what is|what are|show me|tell me|give me|get me|get|find|find me|read me|pull up|bring up|check|look up|see|i need|(?:can|could|may) (?:i|you|we) (?:please )?(?:get|have|see|find|give me|look up|show me|tell me))"
    show = r"(?:show me|let me see|let us see|let us look at|pull up|open(?: up)?|bring up|look at|check(?: out)?|see|go to|take me to|read(?: me)?|get me|give me|(?:can|could) (?:i|we|you) (?:please )?(?:see|look at|open|pull up|show me|get|read(?: me)?|go to)|visit|view|find(?: me)?|i want to see|i would like to see)"
    return [
        (rf"{get} {their} {kind_of_hours}(?:hours|schedule){of}{WHEN}", "hours"), (rf"what (?:hours|days|times?) (?:is|are) {w()} open{WHEN}", "hours"), (rf"(?:their |the |its )?{kind_of_hours}hours{of}{WHEN}", "hours"),
        (rf"(?:(?:what|which) time|when) (?:do|does|will|is|are|did) {w()} (?:close|closing|shut|closed|shutting)(?: up| down)?{WHEN}", "closes"), (rf"(?:how late|how long|(?:un)?till? (?:when|what time)) (?:is|are|do|does|will) {w()} (?:be |stay |staying )?open(?: (?:till?|until|for))?{WHEN}", "closes"), (rf"(?:what time|when) (?:is|are|do|does) {w()} (?:be |stay )?open (?:till?|until){WHEN}", "closes"),
        (rf"how late (?:do|does) {w()} close{WHEN}", "closes"), (rf"(?:is|are|will|do|does) {w()} (?:still |be |stay )*open (?:(?:until|till?|after|past|at|by|around) {CLOCK}|late){WHEN}", "closes"), (rf"(?:at )?(?:what time|when) {w()} (?:will )?(?:closes?|shuts?|closing){WHEN}", "closes"), (rf"(?:at )?(?:what time|when) {w()} (?:will )?(?:opens?|opening){WHEN}", "opens"), (rf"(?:when) (?:is|are) {w()} open{WHEN}", "opens"), (rf"(?:what|when|what time) is {their} ?(?:closing time){of}{WHEN}|(?:what|when) is closing time(?P<w9>)", "closes"),
        (rf"(?:(?:what|which) time|when|how early|how soon) (?:do|does|will|is|are) {w()} (?:open|opening|reopen)(?: up| back up)?{WHEN}", "opens"), (rf"(?:what|when) is {their} opening time{of}{WHEN}", "opens"),
        (rf"(?:is|are) {w()} (?:still |already |even |currently |usually |normally )*(?:open|closed|closing)(?: up)?{WHEN}", "open"), (rf"(?:do|does) {w()} (?:open|close)(?: up)?{WHEN}", "open day"),
        (rf"(?:{get}|do they have|is there) (?:{their}|a|any) (?:phone |telephone |contact |cell |store |direct )?number{of}(?: to call)?", "number"), (r"what number (?:do|should|can|would) i (?:call|dial|use)", "number"), (rf"how (?:do|can|would|should) i (?:call|reach|contact|get (?:a )?hold of|get ahold of) {w()}", "number"), (rf"(?:their |the |its )?(?:phone|telephone) number{of}", "number"),
        (rf"{get} {their} (?:street |exact |full |physical )?(?:address|location){of}", "address"), (rf"where(?: exactly)? (?:is|are) {w()}(?: (?:at|located|exactly|again))*", "address"), (rf"(?:what|which) (?:street|road|part of town|side of town|city|town|neighborhood) (?:is|are) {w()} (?:on|in)", "address"), (r"(?:their |the |its )?(?:street )?address", "address"),
        (rf"how many (?:stars|reviews|ratings) (?:do|does|did) {w()} (?:have|get|got)", "stars"), (rf"(?:{get}) {their} (?:star |google |yelp |average |overall |customer |user )*(?:rating|score){of}", "stars"), (rf"how (?:is|are) {their} (?:reviews?|ratings?|food|service){of}", "stars"),
        (rf"(?:is|are) {w()} (?:really |actually |supposed to be |even |pretty )*(?:any good|good|worth it|nice|decent|bad|recommended|(?:highly|well)[- ](?:rated|reviewed|liked|recommended)|a good (?:{ONES}))", "stars"), (rf"how (?:good|bad) (?:is|are) {w()}", "stars"), (rf"how (?:is|are) {w()}(?: (?:rated|reviewed))?", "stars"), (rf"what (?:is|are) {w()} like", "stars"),
        (rf"what (?:is|are|do) {their} (?:yelp |google |customer |online )?reviews (?:like|say|saying|look like){of}", "stars"), (rf"what (?:do|are|does) (?:the )?(?:people|folks|customers|others|everyone|reviews|reviewers|locals) (?:think|say|saying|thinking)(?: (?:of|about) {w()})?", "stars"), (rf"(?:is|are) {their} (?:reviews?|food|service|ratings?) (?:any )?(?:good|bad|decent|great){of}", "stars"),
        (rf"(?:do|does) (?:people|folks|everyone|locals) (?:like|love|recommend) {w()}", "stars"), (rf"(?:do|does|did) {w()} (?:have|get) (?:a )?(?:good|bad|great|decent|any|high|low) (?:star |google |yelp |customer )*(?:reviews?|ratings?)", "stars"), (rf"(?:sum up|summarize|sum|recap) {their} reviews{of}", "stars"),
        (rf"(?:is|are) {w()} (?:really |usually |pretty |super |very |always |ever |gonna be |going to be )*(?:busy|crowded|packed|slammed){WHEN}", "busy"), (rf"how (?:busy|crowded|packed) (?:is|are|does|do) {w()}(?: get)?{WHEN}", "busy"),
        (rf"(?:is|are) {w()} (?:really |pretty |super |very |kind of |too )*(?:expensive|pricey|cheap|affordable|fancy|overpriced)", "price"), (rf"how (?:expensive|pricey|cheap|fancy) (?:is|are) {w()}", "price"), (r"how much (?:do|does|is|would|will) (?:it|they)(?: cost)? (?:to eat (?:there|here)|a person|per person)", "price"), (rf"what (?:is|are) {their} (?:price ranges?|prices?|pricing)(?: like)?{of}", "price"),
        (rf"what (?:kind|type|sort) of (?:place|food|restaurant|store|spot|shop|cuisine|bar) (?:is|are|do|does) {w()}(?: (?:have|serve|make|do|sell))?", "kind"), (r"what is (?:this|that) place", "kind"),
        (rf"(?:do|does) {w()} (?:have|offer|do|serve|take|accept|allow|require|need|provide|sell|make|got) (?:anything )?{a}(?P<f>{feature})(?: (?:options?|food|menu|access|there|here|items?|stuff|meals|dishes|orders?|customers))*", "has"), (rf"(?:do|does) {w()} (?P<f>deliver|cater)", "has"), (rf"(?:is|are) there {a}(?P<f>{feature})(?: (?:options?|there|here|onsite|on site|available|allowed))*", "has"),
        (rf"(?:is there|do they have) (?:anything|something) (?P<f>{feature})(?: (?:there|here|on the menu))*", "has"), (r"(?:can|could) (?:i|we|you) (?:sit|eat|dine) (?P<f>outside|outdoors)(?: there| here)?", "has"), (r"(?:can|could) (?:i|we|you) (?:bring|take) (?:my|a|our|the) (?P<f>dogs?|pets?|kids?)(?: (?:there|in|inside|here|with me|with us))*", "has"),
        (rf"(?:is|are) {w()} (?:good for |okay for |ok for )(?P<f>kids|children|families|dogs|vegans|vegetarians)", "has"), (rf"(?:is|are) {w()} (?:a )?(?P<f>dog|pet|kid|family|vegan|vegetarian|wheelchair|handicapped|handicap)[- ]?(?:friendly|accessible)(?: place)?", "has"), (r"(?:are|is) (?P<f>dogs|pets|kids)(?: allowed| welcome| okay| ok)(?: there| here)?", "has"),
        (r"(?:do|can|should|would|will) (?:i|we|you) (?:need|make|get|have to (?:make|have|get)|book) (?:a )?(?P<f>reservations?)(?: (?:there|here|for (?:it|them)))?", "has"), (r"where (?:do|can|should|would) (?:i|we|you) (?P<f>park)(?: (?:there|at))?", "has"), (r"how is (?:the )?(?P<f>parking)(?: (?:there|situation|like))*", "has"), (r"is there (?:anywhere|somewhere|a place|room) to (?P<f>park)(?: there)?", "has"),
        (r"(?:can|could|do) (?:i|we|you) (?:pay with|use|pay by) (?:a |my )?(?P<f>(?:credit |debit )?cards?|apple pay|cash)(?: there| here)?", "has"), (r"(?:can|could) (?:i|we|you) get (?:it |food |something )?(?P<f>to go|takeout|delivered|delivery|a drink|drinks|a beer|a cocktail)(?: there| here| from there)?", "has"),
        (rf"(?:(?:{show}|click(?: on)?) )?{their} (?:web ?site|web ?page|home ?page|site){of}", "website"), (rf"what is {their} (?:web ?site|site|url|web address){of}", "website"), (r"(?:do|does) (?:they|it|this place) have (?:a |any )?(?:web ?site|web ?page)", "website"),
        (rf"(?:{show} )?{their} (?:food |drink |lunch |dinner |full )?menu{of}", "menu"), (rf"what is on {their} menu{of}", "menu"), (r"what do they (?:serve|sell|have(?: (?:to eat|there|on the menu))?)", "menu"), (r"(?:do|does) (?:they|it|this place) have a menu(?: online)?", "menu"), (r"menu", "menu"),
        (rf"{show} (?:some |a few )?(?:{their} )?reviews{of}", "reviews"), (rf"{show} (?:some |any |a few |more )?(?:{their} )?(?:pictures|photos|pics|images)(?: (?:of|from|at) (?:it|them|there|this|the (?:{A_PLACE}|food|inside|outside|menu|interior|dishes)|inside|{w('3')}))?", "pictures"), (r"(?:do they have|are there|got) (?:any |some )?(?:pictures|photos|pics|images)(?: of (?:it|the (?:food|place|inside)))?", "pictures"),
        (rf"(?:show me |let me see )?what (?:does )?{w()} looks? like(?: inside| on the inside)?", "pictures"),
        (rf"(?:(?:can|could|will|would) you )?(?:please |just |go ahead and |let us )*(?:call|phone|ring|dial)(?: up)? (?:{w()}|the (?:phone )?number|them|and (?:see|ask|check|find out) (?:if|when|what|whether|how)\b.+)(?: (?:up|for me|please|now))*", "call"), (rf"(?:(?:can|could|will|would) you )?(?:please |go ahead and |let us )*(?:place|make) (?:a |the )?(?:phone )?call to {w()}", "call"), (rf"(?:(?:can|could|will|would) you )?give (?:{w()}|them) a (?:call|ring)(?: for me)?", "call"),
        (rf"copy {their} (?P<c>address|(?:phone )?number){of}", "copy"),
    ]


def patterns(who):
    return [(re.compile(SO + pattern + AFTER, re.I), what) for pattern, what in ways(who)]


STRICTLY, LOOSELY = patterns(STRICT), patterns(LOOSE)
OF_THEM = r"(?: (?:of (?:them|these|those)|on (?:the|this) list|here|there|around here|nearby|near me|in the area))*"
A_LIST = [(re.compile(SO + pattern + AFTER, re.I), what) for pattern, what in (
    *((rf"{WHICH} (?:is|are) (?:the )?{words}(?: (?:{ONES}))?{OF_THEM}", ("best", how)) for how, words in HOW.items()), *((rf"{WHICH} (?:has|have|got|gets) (?:the )?(?:{words}){OF_THEM}", ("best", how)) for how, words in WITH_THE.items()),
    (rf"{WHICH} is (?:better|best|good|worth it|rated (?:the )?(?:highest|best)){OF_THEM}", ("best", "rated")), (rf"(?:which|what)(?: (?:{ONES}|of (?:these|them)))? (?:would you|should i|should we|do you|would people|do people) (?:go to|pick|choose|recommend|go with|try|get|like(?: (?:the )?(?:best|most))?|suggest|check out|eat at)", ("best", "rated")),
    (rf"{WHICH} (?:(?:is|are|will be|stays?) open|closes?) (?:the )?latest{OF_THEM}", ("best", "latest")),
    (rf"(?:which|what|who|how many)(?: (?:ones?|places?|spots?|stores?|shops?|restaurants?|of (?:these|them|those)))? (?:is|are) (?:still |currently |actually )?open{OF_THEM}{WHEN}", ("ones open", "")), (rf"(?:(?:is|are) )?(?:any|any of (?:them|these|those)|anything|anywhere|anyone|any (?:places|spots|stores|restaurants)|either of them|all of them|they(?: all)?)(?: (?:here|there))? (?:still |currently )?open{OF_THEM}{WHEN}", ("ones open", "")),
    (r"what are (?:they|(?:my|the|our) (?:options|choices)|the (?:names|places|results|options here))(?: called)?", ("names", "")), (r"(?:read|list|give|tell|show)(?: me)?(?: off)? (?:the |my |all (?:of )?(?:the )?|all (?:my )?)*(?:list|names|options|choices|results|places)(?: (?:to me|out loud|out|again))*", ("names", "")), (r"(?:read|list|name) (?:them|those|these|all of them)(?: (?:to me|out loud|out|off|all|for me))*", ("names", "")), (r"(?:read|list|give|tell|show)(?: me)?(?: off)? their names", ("names", "")),
    (r"(?:(?:can|could) you )?(?:read|list|give|tell|show)(?: me)?(?: off)? the (?:names|list|options|choices)(?: again)?", ("names", "")), (r"what all (?:is|are) (?:there|here|on (?:the|this) list|they)", ("names", "")), (r"(?:go|run) (?:through|over|down) (?:the list|them|these)(?: (?:for me|with me))?", ("names", "")), (r"what are (?:my|the|our) (?:choices|options) here", ("names", "")), (r"what (?:do (?:we|you|i) have (?:here|there)|came (?:back|up))", ("names", "")), (r"how many (?:options|choices|places|results) do i have", ("how many", "")), (r"what (?:did you find|(?:do we|do i|have we) (?:have|got)|have you got|is on (?:the|this) list|places are (?:there|these)|came up)", ("names", "")), (rf"how many (?:places |spots |of (?:them|these) |results |options |{ONES}s )?(?:are there|did you find|do you see|are on (?:the|this) list|came up|are these){OF_THEM}", ("how many", "")),
)]
THE_BEST = "|".join([*(rf"(?P<{how}>(?!best\W*$){words}(?: (?:{ONES}))?(?: by (?:ratings?|reviews?|stars))?)" for how, words in HOW.items()), *(rf"(?P<{how}2>(?:{ONES}) (?:with|that has|which has|that has got) (?:the )?(?:{words}))" for how, words in WITH_THE.items()),
    rf"(?P<open>(?:{ONES}|somewhere|someplace|something) that is (?:still |actually )?open(?: (?:right )?now| late| today)?)"])
PICK_THE_BEST = re.compile(rf"(?:{SO}find(?: me)? )?{LEAD}(?:the |that |a |an )?(?:{THE_BEST}){OF_THEM}{AFTER}", re.I)
WAY_TO_THE_BEST = re.compile(rf"(?P<before>.*?)\s*\b(?:the |that |a )?(?:{THE_BEST}){OF_THEM}{AFTER}", re.I)
OPEN_IT = re.compile(rf"{SO}(?:(?:open|show me|pull up|bring up|click(?: on)?|go to|let us see|let me see|see|pick|choose|select|go with|let us go with|look at)(?: (?:it|that|that one|this one|them|that place))?(?: up)?){AFTER}", re.I)
WAS = (  # "they're" and "which one's" are two words each. "The first one's number" isn't
    (r"\b(they|we|you)'re\b", r"\1 are"), (r"\b(it|they)'ll\b", r"\1 will"), (r"\bthere (?=(?:physical |exact |phone |street |business )?(?:number|address|hours|menu|website|ratings?|reviews|prices|schedule|location)\b)", "their "), (r"\b(what|where|who|how|when|it|that|there|here|this|which|he|she)'s\b", r"\1 is"), (r"\b((?:which|what)(?: (?:one|place|spot))?)'s\b", r"\1 is"), (r"\bone's (?=open|closed|the |good|best|cheap)", "one is "), (r"\blet's\b", "let us"), (r"\bi'd\b", "i would"), (r"\b(which|what) one's\b", r"\1 one is"), (r"\bwhat're\b", "what are"), (r"\bwhat (?:is|'s) (?=their hours|the hours)", "what are "))
ROUNDABOUT = re.compile(rf"{SO}(?:(?:can|could|would|will) you (?:please )?)?(?:tell me|let me know|find out|check|look up|see|figure out|do you(?: happen to)? know|i (?:want|need|would like|am trying) to (?:know|find out|see)|i (?:am )?wonder(?:ing)?)[\s,]+(?:at )?(?P<r>\S.+)", re.I)
TURNED = (  # what comes after "do you know"
    (r"(?:if|whether) (?P<a>they|it|this \w+|that \w+|the [\w ]+?|[A-Z][\w'&. -]*?) (?P<b>are|is)\b(?P<c>.*)", r"\g<b> \g<a>\g<c>"), (r"(?:if|whether) (?P<a>they|it|this \w+|the [\w ]+?|[A-Z][\w'&. -]*?) (?P<b>takes?|has|have|delivers?|serves?|does|do|accepts?|offers?|allows?|opens?|closes?)\b(?P<c>.*)", r"do \g<a> \g<b>\g<c>"),
    (r"(?P<w>what time|when|how late|how early) (?P<a>they|it|this \w+|the [\w ]+?|[A-Z][\w'&. -]*?) (?P<b>opens?|closes?|stays? open|(?:are|is) open)\b(?P<c>.*)", r"\g<w> do \g<a> \g<b>\g<c>"), (r"what (?P<a>(?:their|the|its) .+?) (?P<b>is|are)", r"what \g<b> \g<a>"), (r"(?P<w>how many (?:stars|reviews)) (?P<a>they|it) (?:has|have)", r"\g<w> do \g<a> have"),
    (r"(?P<w>what|where|who|how (?:busy|good|expensive|far|much|long|big|old)) (?P<a>they|it|this \w+|the \w+(?: (?:one|place|spot|pair|video|thing|item))?) (?P<b>is|are)\b(?P<c>.*)", r"\g<w> \g<b> \g<a>\g<c>"),
    (rf"(?P<c>the (?:{BEST_WORDS}|{MOST_WORDS}|cheapest|least expensive|most expensive|closest|nearest) (?:{ONES}|of (?:them|these|those)))", r"what is \g<c>"), (r"(?P<c>what .+|which .+|when .+|where .+|how .+|(?:is|are|do|does) .+)", r"\g<c>"))
NEVER_MIND = (  # words that don't change what you're asking
    (r"[\s,]+(?:by any chance|or (?:no|not|nah|what|anything|something)|as well|at all|too|do you know|if you know|online|or so)(?=\W*$)", ""), (r"\bhours of (?:operation|business)\b", "hours"), (r"\bhours (?:like|look like)\b", "hours"), (r"\b(?:breakfast|brunch|lunch|dinner|meal) hours\b", "hours"), (r"(?<=[a-z]) (?:for|during|at) (?:breakfast|brunch|lunch|dinner|service|business|dine[- ]in|a meal)(?: ?time| hours?)?(?=(?:\W*$| (?:on|this|today|tomorrow|tonight|right|now|mon|tues|wednes|thurs|fri|satur|sun)))", ""),
    (r"\b(?:would|do) you mind (?:giving|telling|showing|sending|getting) me\b", "give me"), (r"\bsend me\b", "give me"), (r"\b(?:make sure|confirm|verify|check|ask(?: them)?|see|find out)(?: that| if| whether)? (?=(?:they|it|the \w+) (?:has|have|takes?|delivers?|is|are|does|do|serves?|offers?|allows?|accepts?)\b)", "find out if "))
AS_SAID = {"has": "have", "takes": "take", "delivers": "deliver", "serves": "serve", "accepts": "accept", "offers": "offer", "allows": "allow", "opens": "open", "closes": "close", "stays": "stay", "are open": "stay open", "is open": "stay open"}


def straight(said):
    """"Do you know if they're open?" -> "are they open", "what time they close" -> "what time do they close"."""
    for short, long in WAS + NEVER_MIND:
        said = re.sub(short, long, said, flags=re.I)
    asks = ROUNDABOUT.fullmatch(said)
    for form, turned in TURNED if asks else ():
        match = re.fullmatch(form, asks["r"], re.I)
        if match:
            verb = (match.groupdict().get("b") or "").lower()
            return match.expand(turned).replace(f" {match['b']}", f" {AS_SAID[verb]}", 1) if verb in AS_SAID else match.expand(turned)
    return said


def a_day(words):
    """The day in "on Saturday morning", "" when it's today or there isn't one."""
    found = re.search(rf"\b(?:(?P<d>{'|'.join(DAYS)})s?|(?P<t>tomorrow)|(?P<w>weekends?|this weekend)|(?P<h>{HOLIDAYS}))\b", words or "", re.I)
    if not found:
        return ""
    return (found["d"] or found["t"] or found["w"] and "weekend" or re.sub(r"\bnew years\b", "new year's", found["h"], flags=re.I)).lower()


def matched(said, forms):
    """(what it asks, the details, who it's about), or None. who: 0 for "they", 2 for "the second one", or a name."""
    for form, what in forms:
        match = form.fullmatch(said)
        if not match:
            continue
        got = {name: value for name, value in match.groupdict().items() if value}
        if what == "stars" and got.get("they", "").lower() in ("this", "that"):  # "is that good?" could be about anything
            continue
        number, count, name = (next((got[key] for key in got if re.fullmatch(rf"{letter}\d?", key)), "") for letter in "ndx")
        who = ORDER[number.lower()] if number else NUMBER.get(count.lower()) or int(count) if count else re.sub(r"^(?:the|that|my) ", "", name.strip(), flags=re.I)
        day = a_day(f"{got.get('w', '')} {got.get('w2', '')}")
        if what == "open day":  # "do they open on Sundays?", but not "do they open?"
            if not day:
                continue
            what = "open"
        if day and what in ("hours", "open", "opens", "closes"):
            return "hours", day, who or 0
        if what == "has":
            asked = got["f"].lower()
            asked = {"outside": "patio", "outdoors": "patio", "park": "parking", "family": "kids", "families": "kids", "a drink": "alcohol", "drinks": "alcohol", "a beer": "beer", "a cocktail": "cocktails", "delivered": "delivery", "vegans": "vegan", "vegetarians": "vegetarian", "kid": "kids"}.get(asked, asked)
            return what, next(name for name, (asks, _) in FEATURES.items() if full(asks, asked)), who or 0
        return what, "address" if got.get("c", "").lower() == "address" else "phone number" if what == "copy" else "", who or 0
    return None


# People have endless ways of asking the same few things. So when none of the sentences above fit, she looks at what every single word is about:
# "how much longer are they open?" has nothing in it but opening hours. One word that belongs to something else ("is it good news?"), and it isn't hers.

THE_PLACE = {*PLACE_NAMES, *"they them their theirs it its this here there places spots joint guys folks these".split()}
LITTLE = set("a an the is are was be been being do does did can could would will should may might have has had got get gets getting to of for on in at with about from and or if so just really very pretty any some please now right today tonight currently usually normally generally typically again still already yet ever always me i we us our what which who when where how whether "
    "like know tell see look check find out give go ahead let pull up kind sort type much many also then ok okay well hey um uh yeah actually maybe even all day time that those one ones as super too chance by both either near nearby around location enough little bit however currently evening send online".split())
ABOUT = (  # (what it asks, words that say so, words that can come with them)
    ("website", "website site webpage homepage", "web page visit hit open show online link you bring"), ("menu", "menu serving serve serves", "food good eat drink order dishes show open read you bring sell special specials wine cocktail dessert kids lunch dinner breakfast full"),
    ("pictures", "photos photo pictures picture pics images", "inside outside food show open you bring interior"), ("number", "number reach contact touch hold", "phone telephone call best good direct dial show you use"),
    ("hours", "open opens opening close closes closing closed shut shuts shutting hours", "done night late later early earlier long longer until till keep keeps stay stays schedule days operating business down show"),
    ("address", "address located location whereabouts street neighborhood area", "exact exactly part town side city road show you again downtown inside within limits theirs"), ("busy", "busy crowded packed slammed wait line", "long people rush full table bad night nights weekend weekends during often week"),
    ("price", "expensive pricey price prices priced cost costs cheap affordable spend overpriced inexpensive reasonable", "considered food things stuff per person eat side looking range money head each end people dinner lunch"),
    ("stars", "good legit worthwhile recommend recommended recommends rated rating ratings stars reviews nice decent bad popular opinion word liked", "review star people everyone locals like likes love loves think thinks say says saying great quality best food service summary summarize sum highly thoughts bother read through you enjoy average google"),
)
ASKED_ABOUT = {"outdoor seating": r"(?:sit|eat|dine|drink|seat\w*|tables?|booths?|somewhere|area)\b.*\b(?:outside|outdoors)\b|(?:outdoor|outside) (?:patio|tables?|seat\w*)", "wi-fi": r"laptop|wi-?fi", "tvs": r"(?:watch|show|have|play|catch|see|got|on)\b(?: \w+){0,2} (?:games?|sports)|(?:games?|sports) on", "alcohol": r"booze", "takeout": r"pick (?:it|them|that|food|something|an order) up|take (?:it|food) (?:home|to go)", "drive-through": r"drive[- ]?(?:up|in)(?: window)?", "wheelchair": r"handicap\w*", "kids": r"kids?|child(?:ren)?|toddlers?|famil(?:y|ies)|bab(?:y|ies)", "dogs": r"dogs?|pupp(?:y|ies)|pets?", "cash": r"cash"}
WITH_THOSE = set("options option food menu available stuff offered offer somewhere anywhere anything something free good allowed allow accept take takes serve sell need necessary required welcome come bring use pay only sit eat work watch play order make show access accessible friendly my our people items item seats seat seating section spots booths tables valet facilities least else special open have menus plenty entree entrees dish dishes meals plates choices service services situation require requires".split())
THE_NTH = re.compile(rf"(?:\b(?:at|for|of|on|with|to) )?(?:\bthe |\bthat )?\b(?:(?P<n>{ORD}) (?:{KIND})|number (?P<d>{NUM}))\b(?P<s>'s)?", re.I)
WHICHEVER = ((r"\b(?:whichever|whatever)(?: one| place| spot)? (?:is|are) (?:the )?(.+)$", r"the \1 one"), (r"\b(?:whichever|whatever)(?: one| place| spot)? (?:has|have|got) (?:the )?(.+)$", r"the one with the \1"))


def by_words(said):
    """(what it asks, the details), going by what every word in it is about. None when there's a word that's about something else."""
    said = re.sub(rf"^{SO}", "", said, flags=re.I)
    said = re.sub(r"\bworth (?:it|going|a (?:visit|try|shot)|the (?:trip|drive|money|wait))\b", "worthwhile", said.lower())
    words = re.findall(r"[a-z]+(?:-[a-z]+)?", re.sub(r"['\u2019]s\b", "", said))
    if "you" in words and not re.match(r"(?:(?:can|could|would|will) you|do you (?:have to|need)|how do you)\b", said):
        return None
    if re.search(r"\d{3}", said) or re.match(r"(?:it|this|that|i|we|he|she|there|those|these|has|have|had)\b", said):  # telling, not asking
        return None
    if not words or "my" in words and not re.search(r"\bmy (?:dog|kid|laptop|pet|son|daughter|puppy)", said):
        return None
    for feature, (asks, _) in FEATURES.items():
        for form in filter(None, (asks, ASKED_ABOUT.get(feature))):
            found = re.search(rf"\b(?:{form})(?!\w)", said)
            rest = set(re.findall(r"[a-z]+", re.sub(rf"\b(?:{form})(?!\w)(?:['\u2019]s\b)?|['\u2019]s\b", " ", said))) if found else set()
            if not found or not rest <= LITTLE | THE_PLACE | WITH_THOSE or not re.match(r"(?:is|are|do|does|can|could|will|would|should|what about|how about|any|did|what(?: is|'s)?(?: the)? (?:kind|sort|\w+ situation))\b" + r"|(?:where|how)\b" * (feature == "parking"), said):
                continue
            if feature in ("cash", "credit cards", "apple pay") and not rest & {"only", "take", "takes", "accept", "use", "pay"} or not rest & THE_PLACE and not re.match(r"(?:any|(?:is|are) there|can|could|where|how|is|are|(?:do|should) (?:i|we|you) (?:need|have))\b", said):
                continue
            return "has", feature
    looks = re.search(r"\blooks? like\b", said) and {"inside", "it", "place", "interior", "there"} & set(words)
    if looks and set(words) <= LITTLE | THE_PLACE | {"inside", "interior", "show", "outside", "looks"}:
        return "pictures", ""
    for what, strong, more in ABOUT:
        strong = set(strong.split())
        if what == "hours" and re.search(r"\bdone for the (?:day|night)\b", said):
            strong |= {"done"}
        if what == "stars" and {"people", "folks", "everyone", "locals"} & set(words) and {"like", "likes", "love", "loves", "think", "say", "saying", "enjoy"} & set(words) or what == "price" and {"per", "person"} <= set(words):
            strong |= {"people", "person"} & set(words) or strong
        when = set(re.findall(r"[a-z]+", " ".join(match[0] for match in re.finditer(rf"\b(?:(?:on|this|next|for) )?(?:the )?(?:(?:{'|'.join(DAYS)})s?|weekends?|weekdays?|{HOLIDAYS}|tomorrow)(?: (?:mornings?|afternoons?|evenings?|nights?))?\b", said)))) if what == "hours" else set()
        if not strong & set(words) or not set(words) <= LITTLE | THE_PLACE | strong | when | set(more.split()):
            continue
        if what == "hours":
            if re.search(r"\ban? opening\b|\bopen (?:bar|table|spot|seat)|\bhow close\b|\b(?:is|are) (?:it|that|this|they|the \w+) (?:very |too |really |that )?close\b(?!d)", said) or re.match(r"(?:open|close|shut|let|go|get|pull)\b|(?:can|could|will|would) (?:i|we)\b|when did\b", said) or not ({"hours"} | THE_PLACE) & set(words):
                return None
            day = a_day(said)
            asks = re.search(r"\b(?:when|what time|how)\b", said)
            if day or "hours" in words or "days" in words:
                return "hours", day
            if re.search(r"\b(?:longer|until|till|shuts?|clos(?:e|es|ing))\b", said) and (asks or "early" in words or "late" in words) or asks and "late" in words:
                return "closes", ""
            return "opens" if asks or "early" in words else "open", ""
        if what == "stars":
            if "you" in words and not {"recommend", "recommended"} & set(words):
                return None
            if not (THE_PLACE | {"food", "service", "reviews"}) & set(words) and (len(words) > 3 or {"that", "those", "one"} & set(words)) or set(words) & {"i", "we"} and "should" not in words and "worthwhile" not in words:
                return None
            if not re.match(r"(?:is|are|how|any|do|does|would|should|people|worth|whats?|give|sum|summarize|tell|can you|show|let|read|see|pull|open|look|go|can (?:i|we))\b", said) or re.match(r"what\b", said) and not (THE_PLACE | {"reviews", "people"}) & set(words):
                return None
            if re.match(r"(?:show|let|read|see|pull|open|look|go|can (?:i|we) (?:see|read))\b", said):
                return ("reviews", "") if "reviews" in words else None
        if what == "number" and re.search(rf"\bnumber (?:{NUM})\b", said):
            return None
        if what == "price" and not re.match(r"(?:how|what|is|are|do|does|can|could|give|tell|any)\b", said):
            return None
        if what == "number" and not {"number", "reach", "contact"} & set(words) and not re.search(r"in touch with|hold of", said):
            return None
        if what == "address" and ({"i", "we", "look", "looks"} & set(words) or not re.match(r"(?:what|which|where\w*|give|tell|show|get|can you|could you|(?:is|are)\b.*\blocated|(?:the |their |its )?(?:address|location))\b", said) or not {"address", "located", "location", "whereabouts"} & set(words) and not re.match(r"(?:what|which)\b", said)):
            return None
        if what == "menu" and not re.match(r"(?:what|show|let|can|could|do|does|see|open|pull|is|are|(?:the |their |its |a )?menu|give|look|how|i want)\b", said):
            return None
        if what == "busy" and not re.match(r"(?:is|are|how|what|do|does|any|will|would|can you|could you)\b", said):
            return None
        if what in ("busy", "price") and not (THE_PLACE | {"line", "wait", "per"}) & set(words):
            return None
        return what, ""
    return None


def which_by_words(said):
    """The same for a list: "which one won't break the bank?", "anybody open right now?"."""
    words = set(re.findall(r"[a-z]+", said.lower()))
    know = LITTLE | {"whichever", "anybody", "anyone", "anywhere", "anything", "somewhere", "someone", "everybody", "everyone", "nobody", "them", "these", "they", "it", "there", "here", "place", "places", "people", "folks", "most", "list", "for", "eat", "pick", "choose", "try", "visit", "you", "show", "take"}
    if not re.match(r"(?:which|where|who|what|is|are|any\w*|some\w*|do|does|how many)\b", said, re.I) or re.match(r"(?:what|who|is|are|do|does)\b", said, re.I) and not words & {"one", "ones", "any", "anybody", "anyone", "anywhere", "them", "these", "those", "all", "place", "places"}:
        return None
    if words & {"open", "closed"} and not a_day(said) and words <= know | {"open", "closed", "still", "late", "latest"}:
        return ("best", "latest") if words & {"late", "latest"} else ("ones open", "")
    if words & {"still"} and "go" in words and words <= know:
        return "ones open", ""
    if (words & {"cheapest", "cheaper", "cheap", "affordable"} or {"break", "bank"} <= words or words & {"least", "less", "lowest"} and words & {"cost", "costs", "expensive", "price", "prices", "money", "pay"}) and words <= know | {"cheapest", "cheaper", "cheap", "affordable", "break", "bank", "won", "wouldn", "t", "least", "less", "lowest", "cost", "costs", "expensive", "price", "prices", "money", "pay"}:
        return "best", "cheapest"
    if words & {"popular", "known", "famous", "visited", "busiest"} and "most" in words or "most" in words and "people" in words and words & {"go", "visit", "pick", "choose"}:
        return ("best", "reviewed") if words <= know | {"popular", "known", "famous", "visited", "busiest"} else None
    rated = {"best", "better", "highest", "rated", "reviews", "rating", "ratings", "stars", "recommend", "favorite", "good", "nicest", "greatest"}
    if (words & rated or re.match(r"where (?:should|would) (?:i|we|you) (?:go|eat|try)\b", said, re.I) or "most" in words and words & {"like", "likes", "love"}) and words <= know | rated | {"five", "four", "star", "google", "top", "like", "likes", "love", "review", "reviewed", "food", "coffee"}:
        return "best", "rated"
    return None


def is_place(page):
    return "google." in urlparse(page).netloc and "/maps/place/" in page


def is_list(page):
    return "google." in urlparse(page).netloc and urlparse(page).path.startswith("/maps/search")


def the_place(page):
    """The page of the place these directions go to."""
    asked = parse_qs(urlparse(page).query)
    name, number = asked.get("destination", [""])[0], asked.get("destination_place_id", [""])[0]
    return "https://www.google.com/maps/search/?" + urlencode({"api": "1", "query": name, **({"query_place_id": number} if number else {})}) if name else ""


def chosen(page):
    """The one she just told you about, while its list is still up."""
    return CHOSEN if CHOSEN and CHOSEN["page"].split("/@")[0] == page.split("/@")[0] and time.time() - CHOSEN["time"] < RECENT else None


def about_what(said):
    """(what it asks, the details, who it's about): the sentences first, and then the words."""
    asked = matched(said, STRICTLY)
    halves = not asked and re.split(r"\s*,?\s+(?:and|or)\s+(?:also )?(?=(?:what|when|how|is|are|do|does|where|can|could)\b)", said, flags=re.I)
    if halves and 2 <= len(halves) <= 3:  # "what's their address, and how late are they open?"
        both = [about_what(half) for half in halves]
        if all(both) and len({one[2] for one in both}) == 1 and not {one[0] for one in both} & {"call", "copy", "website", "menu", "reviews", "pictures", "several"}:
            return "several", tuple(one[:2] for one in both), both[0][2]
    if asked:
        return None if asked[0] == "call" and isinstance(asked[2], str) and len(asked[2].split()) > 5 else asked
    words = by_words(said)
    return words and (*words, 0)


def on(text, by_name=False):
    """What to do for "what time do they close?" or "which one's the best?", or None when it's about something else."""
    page = controls.FRONT.get("page") or ""
    way = "google." in urlparse(page).netloc and urlparse(page).path.startswith("/maps/dir")
    first, _, more = plain(text).partition("? ")
    said = straight(first if more and not re.search(r"\?|^(?:open|show|go|call|take|pull|get|give|find|tell)\b", more, re.I) else plain(text))  # "Do they have vegan options? My sister's vegan."
    if not (is_place(page) or is_list(page) or way) or not 1 <= len(said.split()) <= 16:
        return None
    and_call = re.fullmatch(r"(?P<x>.*\bnumber\b.*?),? (?:and then|and|then) (?:call|ring|dial|phone) (?:it|them|that(?: number)?|the number)(?: (?:please|for me))*", said, re.I)
    both = re.fullmatch(r"(?P<v>(?:show me|pull up|open|let me see|get me|what's|what are) )(?P<a>the [a-z]+) and (?P<b>the [a-z]+)", said, re.I)
    of_each = [on(both["v"] + both[each], by_name) for each in "ab"] if both else [None]
    if all(answer and answer[0] == "spot" for answer in of_each):  # "show me the menu and the photos"
        return "steps", of_each
    and_there = re.fullmatch(r"(?P<x>which (?:one|place)\b.{3,40}?)(?:,? and then|,? and|,) (?:how do i get (?:there|to it)|(?:get me |give me |show me )?directions(?: (?:there|to it))?|take me (?:there|to it))", said, re.I)
    best = on(and_there["x"], by_name) if and_there else None
    if best and best[0] == "spot" and best[1][0] == "best":  # "which one's the highest rated and how do I get there"
        return "steps", [best, ("click", (f"best {best[1][1]}", 0, "", 0, "directions"))]
    if and_call:  # "get the number for the first one and call it"
        number = on(and_call["x"], by_name)
        return ("spot", ("call", *number[1][1:])) if number and number[0] == "spot" and number[1][0] == "number" else None
    once_more = the_same_again(said, page)
    if once_more:
        return once_more
    if is_list(page):
        listed = on_a_list(said, plain(text), page)
        if listed:
            return listed
        nth = THE_NTH.search(said)
        one = chosen(page)
        rest = re.sub(r"\s+", " ", said[: nth.start()] + (" its" if nth["s"] else " it" if re.match(r"(?:the|that|number|\w+ (?:one|place|spot))\b", nth[0], re.I) else "") + said[nth.end() :]).strip(" ,") if nth else said
        asked = about_what(re.sub(r"^(?:and )?(?:how|what) about (?:it|them)[\s,]+(?=\S)", "", rest, flags=re.I))
        if asked and nth:
            return "spot", (asked[0], asked[1], ORDER[nth["n"].lower()] if nth["n"] else NUMBER.get(nth["d"].lower()) or int(nth["d"]))
        if asked and asked[2] and asked[0] not in ("open", "closes", "opens", "hours", "number", "address", "call"):
            return None  # "what's the price of Bitcoin?" isn't about one of these
        if asked and (asked[2] or one):
            return None if asked[0] == "call" and asked[2] and not re.search(r"\bthe ", said, re.I) else ("spot", (asked[0], asked[1], asked[2] or one["name"]))
        if asked and (re.search(r"\b(?:is|does|do|did|has|will|would|can|for|about|of|at|to) it\b", said, re.I) or asked[0] == "call" or asked[0] == "has" and re.search(r"\bdo they\b", said, re.I)):
            return "spot", (asked[0], asked[1], 1)  # "is it open?": the one at the top
        words = which_by_words(said)
        return words and ("spot", (*words, 0))
    asked = about_what(said)
    if not asked:
        return None
    what, detail, who = asked
    if isinstance(who, int) and who or who and links.likeness(who, name_on(page)) < 0.6:
        return None  # "the second one" isn't here, and "is Costco open?" isn't about this place
    if way:
        there = the_place(page)
        return ("steps", [("url", there), ("spot", (what, detail, 0))]) if there else None
    return "spot", (what, detail, 0)


def the_same_again(said, page):
    """"What about Saturday?", "and the second one?", "and parking?", right after a question about the place."""
    more = re.fullmatch(rf"{SO}(?:(?:and|or|but) )?(?:(?:what|how) about )?(?P<x>\S.*?){AFTER}", said, re.I)
    if not more or not ASKED or time.time() - ASKED["time"] > 120 or not re.match(rf"{SO}(?:and|or|what about|how about)\b", said + " ", re.I) and not re.match(r"(?:and|what about|how about)\b", said, re.I):
        return None
    what, detail, which = ASKED["target"]
    if is_place(page) and which:
        which = 0
    when = re.fullmatch(rf"(?:on |for |over |during )?(?:the )?(?:(?:{'|'.join(DAYS)})s?|weekends?|{HOLIDAYS}|tomorrow)(?: (?:morning|afternoon|evening|night))?", more["x"], re.I)
    if when and what in ("hours", "open", "closes", "opens"):
        return "spot", ("hours", a_day(when[0]), which)
    feature = what == "has" and next((name for name, (asks, _) in FEATURES.items() if full(rf"(?:a |an |any )?(?:{asks})", more["x"])), None)
    if feature:
        return "spot", ("has", feature, which)
    nth = THE_NTH.fullmatch(more["x"])
    if nth and which and is_list(page) and what not in ("best", "names", "ones open", "how many"):
        return "spot", (what, detail, ORDER[nth["n"].lower()] if nth["n"] else NUMBER.get(nth["d"].lower()) or int(nth["d"]))
    return None


def on_a_list(said, as_said, page):
    for form, better in WHICHEVER:
        said = re.sub(form, better, said, flags=re.I)
    one = chosen(page)
    if one and OPEN_IT.fullmatch(said):
        return "url", one["address"]
    if one and A_WAY.search(as_said) and not NOT_A_WAY.search(as_said) and set(re.findall(r"[a-z']+", as_said.lower())) <= ON_THE_WAY:
        return "url", way_to(one["address"], one["name"])
    for form, (what, detail) in A_LIST:
        if form.fullmatch(said):
            if what == "ones open" and a_day(said):  # the list only says what's open now
                return None
            return "spot", ("best", "latest", 0) if what == "ones open" and re.search(r" late\b", said, re.I) else (what, detail, 0)
    match = WAY_TO_THE_BEST.fullmatch(said)
    how = match and next((re.sub(r"\d", "", name) for name, value in match.groupdict().items() if value and name != "before"), "")
    before = match and match["before"].strip()
    if match and before and A_WAY.search(before + " to") and set(re.findall(r"[a-z']+", before.lower())) <= ON_THE_WAY and not full(r"(?:.*\b)?(?:want|like|need|let us|let's|wanna)(?: to)? go (?:to|with)", before):
        return "click", (f"best {how}", 0, "", 0, "directions")
    match = PICK_THE_BEST.fullmatch(said)
    how = match and next((re.sub(r"\d", "", name) for name, value in match.groupdict().items() if value and name != "lead"), "")
    return ("click", (f"best {how}", 0, "")) if match else None


THAT_ONE = "<that one>"  # whichever one she picks, once she knows


def after_that(done, more, said):
    """The steps after "which one has the best reviews": in "and is it open?", "it" is that one, and not the one at the top."""
    best = next((step[1] for step in reversed(done) if step[0] == "spot" and step[1][0] == "best"), None)
    if not best or re.search(rf"\b(?:{ORD}|top|number \w+) (?:one|place|spot|result)\b", said, re.I):
        return more
    return [("spot", (*step[1][:2], THAT_ONE)) if step[0] == "spot" and step[1][2] == 1 else ("click", (f"best {best[1]}", 0, "", 0, "directions")) if step == ("click", ("", 1, "", 0, "directions")) else step for step in more]


STILL_OPEN = re.compile(r"\b(?:open (?:right now|now|at this hour|late)|(?:that's|that is|that are|that're|which is|which are|who's) (?:still |currently )?open)\b(?! until| till| on | for)", re.I)


def and_answer(text, action):
    """"What time does Costco close?" opened the map. This has her read the answer off it too."""
    if not action or action[0] != "url" or "/maps/search" not in str(action[1]) or "near+me" not in str(action[1]):
        return action
    if STILL_OPEN.search(plain(text)) and not re.match(r"(?:is|are|when|what time|how late)\b", plain(text), re.I) and "open" not in str(action[1]):  # "the closest Starbucks that's open"
        return "url", f"{action[1]}+open+now"
    asked = matched(straight(plain(text)), LOOSELY)
    if not asked or not isinstance(asked[2], str) or re.search(r"\b(?:cheap\w*|best|good|top)\b", asked[2], re.I) or asked[0] not in ("hours", "closes", "opens", "open", "number", "address"):
        return action
    return "steps", [action, ("spot", (asked[0], asked[1], 1))]


def name_on(page):
    called = re.search(r"/maps/place/([^/?@]+)", page)
    where = parse_qs(urlparse(page).query).get("destination", [""])[0]
    return unquote_plus(called[1]) if called else where or re.sub(r"\s+-\s+Google Maps.*$", "", controls.FRONT.get("title") or "")


# ---------------------------------------------------------------- what the page says


def read(names):
    """The facts on a place's own page, from what's on its buttons and pictures: {"stars", "many", "price", "kind", "address", "phone", "site", "hours", "week", "says"}."""
    found, week = {}, {}
    names = [re.sub(r"\s+", " ", name.replace("\u202f", " ")).strip() for name in names]
    for at, name in enumerate(names):
        for fact, form in (("stars", r"(\d(?:\.\d)?) stars?"), ("many", r"([\d,]+) reviews?"), ("price", r"(\$[\d,]+(?:\+|(?: to |\u2013|-)\$?[\d,]+)|\${1,4})"), ("address", r"Address: (.+)"), ("phone", r"Phone: (.+)"), ("site", r"Website: (.+)"), ("hours", r"Hours (.+?)(?: (?:Show|Hide) open hours.*)?")):
            match = re.fullmatch(form, name, re.I)
            if match and fact not in found:
                found[fact] = match[1].strip()
                if fact in ("many", "price") and "kind" not in found and "stars" in found:  # what sort of place it is comes right after
                    after = names[at + 1] if at + 1 < len(names) else ""
                    if after and not re.search(r"\d|\$|^(?:save|share|directions|overview)\b", after, re.I) and len(after.split()) <= 5:
                        found["kind"] = after
        day = re.fullmatch(r"((?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day(?: \([^)]+\))?), (.+), Copy open hours", name, re.I)
        if day:
            week[day[1]] = day[2]
        if len(name) > 80 and "says" not in found and "many" in found and not re.search(r"\b(?:Serves|Offers|Has) [a-z]|Copy open hours|Response from the owner", name) and any("Gemini" in after or after == "Write a review" for after in names[at + 1 : at + 6]):
            found["says"] = name
    if week:
        found["week"] = week
    return found


def in_words(when):
    """"5 PM Wed" -> "5 PM on Wednesday", "12 AM" -> "midnight"."""
    day = re.search(r"\s+(mon|tue|wed|thu|fri|sat|sun)\w*$", when, re.I)
    time_ = when[: day.start()] if day else when
    time_ = {"12 am": "midnight", "12 pm": "noon"}.get(time_.lower().strip(), time_.strip())
    return time_ + (f" on {next(name for name in DAYS if name.startswith(day[1].lower())).capitalize()}" if day else "")


def right_now(hours, name, what="open"):
    """"Second Cup is closed right now. It opens at 5 PM on Wednesday.", from "Closed · Opens 5 PM Wed"."""
    parts = [part.strip() for part in re.split(r"\s*\u00b7\s*", hours) if part.strip()]
    status, rest = parts[0].lower() if parts else "", parts[1:]
    closes, opens = (next((re.sub(rf"^{word}s?(?: at)? ", "", part, flags=re.I) for part in rest if re.match(rf"{word}s? ", part, re.I)), "") for word in ("close", "open"))
    if status.startswith("open 24"):
        return f"{name} is open 24 hours."
    if status in ("closes soon", "opens soon"):
        return f"{name} {status}, at {in_words(rest[0])}." if rest else f"{name} {status}."
    if "closed" in status and status != "closed":
        return f"{name} is {status}."
    if status == "open":
        if what == "closes" and closes:
            return f"{name} closes at {in_words(closes)}."
        return f"{name} is open{' now' if what == 'opens' else ''}." + (f" It closes at {in_words(closes)}." if closes else "")
    if status == "closed":
        if what == "opens" and opens:
            return f"{name} opens at {in_words(opens)}."
        return f"{name} is closed right now." + (f" It opens at {in_words(opens)}." if opens else "")
    return ""


def that_day(day, name, week, now):
    """"On Saturday, Second Cup is open 11 AM to 11 PM.\""""
    if day == "weekend":
        return re.sub(rf"(?<=\. On Sunday, ){re.escape(name)} is", "it's", " ".join(that_day(one, name, week, now) for one in ("saturday", "sunday")))
    today = datetime.fromtimestamp(now)
    wanted = {"today": today, "tomorrow": today + timedelta(days=1)}.get(day)
    look = wanted.strftime("%A").lower() if wanted else day
    row = next((row for row in week if row.lower().startswith(look)), None) if look in DAYS else next((row for row in week if re.sub(r" day$", "", look) in row.lower() and (" eve" in look) == (" eve" in row.lower())), None)
    spoken = re.sub(r"\b[a-z]", lambda letter: letter[0].upper(), re.sub(r"'s\b", "\x00", day)).replace("\x00", "'s")
    if not row:
        return f"Google doesn't have {name}'s hours for {spoken} yet."
    times = week[row]
    differ = "might differ" in times.lower()
    times = re.sub(r",? *hours might differ", "", times, flags=re.I).strip(" ,")
    says = "closed" if times.lower() == "closed" else times.lower() if "24" in times else f"open {times}"
    return f"{'' if wanted else 'On '}{spoken}, {name} is {says}." + (" Google says its hours might differ." if differ else "")


def reply(what, detail, name, facts, names, now):
    """The answer in a sentence, from what's on the page. "" when it isn't there."""
    if what == "several":
        said = [reply(*one, name, facts, names, now) or f"Google's page for {name} doesn't mention {one[1]}." for one in detail]
        return " ".join([said[0], *(re.sub(rf"(?<![\w'])(?:{re.escape(name)}) (is|has|closes|opens)\b", lambda found: {"is": "It's"}.get(found[1], f"It {found[1]}"), one, count=1).replace(f" for {name}", "") for one in said[1:])])
    week = facts.get("week") or {}
    if what == "hours":
        if detail:
            return that_day(detail, name, week, now) if week else ""
        today = datetime.fromtimestamp(now).strftime("%A")
        return "\n".join([name, *(f"{day}{' (today)' if day.startswith(today) else ''}: {re.sub(r', *hours might differ', ' (might differ)', times, flags=re.I)}" for day, times in week.items())]) if week else right_now(facts.get("hours", ""), name)
    if what in ("open", "closes", "opens"):
        return right_now(facts.get("hours", ""), name, what) or f"Google doesn't have {name}'s hours."
    if what == "number":
        return f"{name}: {facts['phone']}." if facts.get("phone") else f"Google doesn't have a phone number for {name}."
    if what == "address":
        where = re.sub(r",? [A-Z]{2}(?: \d{5}(?:-\d{4})?)?(?:, (?:USA|United States))?$", "", facts.get("address", ""))
        return f"{name} is at {where}." if where else f"Google doesn't have an address for {name}."
    if what == "stars":
        if not facts.get("stars"):
            return f"{name} doesn't have any reviews yet."
        first = re.match(r".{30,260}?[.!](?=\s|$)", facts.get("says", ""))
        return f"{name} has {facts['stars']} stars{' from ' + facts['many'] + ' reviews' if facts.get('many') else ''}." + (f" {first[0]}" if first else "")
    if what == "price":
        price = re.sub(r"\u2013\$?|-\$?| to \$?", " to $", facts.get("price", ""))
        if price.endswith(" a gallon"):
            return f"{name} is {price}."
        return (f"{name} is {price} a person." if re.search(r"\d", price) else f"{name} is {['inexpensive', 'in the middle', 'expensive', 'very expensive'][min(len(price), 4) - 1]}: {price}.") if price else f"Google doesn't say what {name} costs."
    if what == "kind":
        kind = facts.get("kind", "")
        return f"{name} is a{'n' * bool(re.match('[aeiou]', kind, re.I))} {kind[0].lower() + kind[1:]}." if kind else f"Google doesn't say what sort of place {name} is."
    if what == "busy":
        busy = next((match for match in (re.search(r"currently (\d+)% busy(?:, usually (\d+)% busy)?", name_, re.I) for name_ in names) if match), None)
        if not busy:
            return f"Google doesn't say how busy {name} is right now."
        usual = busy[2] and int(busy[2])
        return f"{name} is about {busy[1]}% as busy as it gets" + (f", {'less than' if int(busy[1]) < usual - 5 else 'more than' if int(busy[1]) > usual + 5 else 'about as'} usual." if usual else ".")
    if what == "has":
        shows = re.compile(FEATURES[detail][1], re.I)
        for name_ in names:
            if len(name_) > 220 or re.search(r"mentioned in|\breviews?\b|photo|ago\b|\?$", name_, re.I) or name_ == name:
                continue
            for part in re.split(r"(?<=[a-z.]) (?=(?:Serves|Offers|Has|No|Good|Free|Paid|Accepts) )", name_):
                if shows.search(part) and len(part) < 60:
                    return f"{'No' if re.match(r'no |not |doesn', part, re.I) else 'Yes'}: \u201c{part.strip()}\u201d."
        return ""
    return ""


# ---------------------------------------------------------------- what a list says


def a_row(title):
    """One place on the list: {"name", "stars", "many", "low", "high", "price", "status": "Open", "when": "Closes 9 PM", "address", "kind"}."""
    parts = list(dict.fromkeys(part.strip() for part in title.replace("\u202f", " ").split("\u00b7") if part.strip()))
    row = {"name": parts[0] if parts else "", "stars": 0.0, "many": 0, "low": 0, "high": 0, "price": "", "status": "", "when": "", "address": "", "kind": ""}
    for part in parts[1:]:
        if part[:1] in "\"\u201c":  # what somebody wrote about it
            break
        stars, price = re.fullmatch(r"(\d(?:\.\d)?)(?: stars?)?(?:[ (]+([\d,]+)\)?(?: reviews?)?)?", part, re.I), re.fullmatch(r"\$([\d,]+)(?:\+|(?: to |\u2013|-)\$?([\d,]+))|(\${1,4})", part)
        if stars and not row["stars"]:
            row.update(stars=float(stars[1]), many=int((stars[2] or "0").replace(",", "")))
        elif re.fullmatch(r"\$\d{1,2}\.\d\d\d?(?: ?/ ?(?:regular|gal(?:lon)?|unleaded))?[ *]*", part, re.I) and not row["price"]:  # a gas station: "$2.55/Regular *"
            each = re.match(r"\$(\d+\.\d\d)", part)[1]
            row.update(price=f"${each} a gallon", low=float(each), high=float(each))
        elif price and not row["price"]:
            low = int(price[1].replace(",", "")) if price[1] else {1: 1, 2: 15, 3: 35, 4: 70}[len(price[3])]
            row.update(price=part, low=low, high=int((price[2] or price[1]).replace(",", "")) if price[1] else low)
        elif re.fullmatch(r"open(?: 24 hours)?|closed|(?:closes|opens) soon|(?:temporarily|permanently) closed", part, re.I):
            row["status"] = row["status"] or part
        elif re.match(r"(?:closes|opens|reopens) \S", part, re.I) or row["status"].lower().endswith("soon") and re.match(r"\d", part) and not row["when"]:
            row["when"] = row["when"] or re.sub(r"\s*(?:\+?1[ -.]?)?\(?\d{3}\)?[ -.]\d{3}[ -.]\d{4}$", "", part)
        elif re.match(r"\d+[\w-]* [A-Za-z0-9]", part) and not row["address"]:
            row["address"] = part
        elif not row["kind"] and not row["status"] and not re.search(r"\d|sponsored|wheelchair|^ad$", part, re.I) and len(part.split()) <= 5:
            row["kind"] = part
    return row


def is_open(row):
    return row["status"].lower() in ("open", "open 24 hours", "closes soon")


def until(row):
    """How late it's open, in hours from midnight. After midnight counts as later still."""
    at = re.search(r"(\d+)(?::(\d\d))? ?([ap])", row["when"], re.I)
    if not is_open(row) or not at:
        return 99 if "24" in row["status"] else -1
    hour = int(at[1]) % 12 + 12 * (at[3].lower() == "p") + int(at[2] or 0) / 60
    return hour + 24 * (hour < 5)


def worth_it(row):
    """Its stars, held back a little when only a few people have said so: 5.0 from 2 reviews isn't better than 4.9 from 200."""
    return (row["stars"] * row["many"] + 4.2 * 15) / (row["many"] + 15) if row["stars"] else 0


def in_order(rows, how):
    """Which of them come first, best first, counted from 0. The ones that don't say are left out."""
    has, by = {
        "rated": (lambda row: row["stars"], lambda row: -worth_it(row)), "reviewed": (lambda row: row["many"], lambda row: -row["many"]), "cheapest": (lambda row: row["low"], lambda row: (row["low"], row["high"], -worth_it(row))),
        "priciest": (lambda row: row["low"], lambda row: (-row["high"], -row["low"], -worth_it(row))), "open": (is_open, lambda row: 0), "latest": (lambda row: until(row) >= 0, lambda row: -until(row)),
    }[how]
    return sorted((at for at, row in enumerate(rows) if has(row)), key=lambda at: by(rows[at]))


def say_which(rows, how):
    order = [rows[at] for at in in_order(rows, how)]
    if not order:
        return {"rated": "I can't see how these are rated.", "reviewed": "I can't see how many reviews these have.", "latest": "None of these are open right now."}.get(how, "I can't see what these cost.")
    first, second = order[0], order[1] if len(order) > 1 else None
    many = f"{first['many']:,}"
    if how == "rated":
        return f"{first['name']} has the best reviews: {first['stars']} stars{f' from {many}' if first['many'] else ''}." + (f" {second['name']} is next, with {second['stars']}{' from ' + format(second['many'], ',') if second['many'] else ''}." if second else "")
    if how == "reviewed":
        return f"{first['name']} has the most: {many} reviews, {first['stars']} stars."
    if how == "latest":
        return f"{first['name']} is open the latest: " + ("it's open 24 hours." if "24" in first["status"] else f"until {in_words(re.sub(r'^closes ', '', first['when'], flags=re.I))}.")
    said = f"{first['name']} is the {'cheapest' if how == 'cheapest' else 'most expensive'}, at {first['price']}."
    if how == "cheapest" and first["price"].endswith(" a gallon") and first["status"] and not is_open(first):  # no use driving there now
        other = next((row for row in order if is_open(row)), None)
        return said[:-1] + ", but it's closed right now." + (f" {other['name']} is open, at {other['price'].split()[0]}." if other else "")
    return said


def and_so_on(names):
    return names[0] if len(names) == 1 else f"{names[0]} and {names[1]}" if len(names) == 2 else ", ".join(names[:-1]) + f", and {names[-1]}"


def say_open(rows):
    told = [row for row in rows if row["status"]]
    if not told:
        return "The list doesn't say which are open."
    now = [row for row in told if is_open(row)]
    if not now:
        nobody = "It isn't open." if len(told) == 1 else "Neither of them is open." if len(told) == 2 else f"None of these {len(told)} are open."
        first = next((row for row in told if re.match(r"opens ", row["when"], re.I)), None)
        soonest = min((row for row in told if re.match(r"opens ", row["when"], re.I)), key=opens_at, default=first)
        return nobody + (f" {soonest['name']} opens first, at {in_words(re.sub(r'^opens ', '', soonest['when'], flags=re.I))}." if soonest else "")
    each = [f"{row['name']} ({'open 24 hours' if '24' in row['status'] else 'closes at ' + in_words(re.sub(r'^closes ', '', row['when'], flags=re.I)) if row['when'] else 'open'})" for row in now[:5]]
    many = "They're both open" if len(now) == len(told) == 2 else "They're all open" if len(now) == len(told) > 2 else f"{len(now)} of these {len(told)} {'is' if len(now) == 1 else 'are'} open"
    return f"{many}: {and_so_on(each)}."


def opens_at(row):
    """How soon that is, in hours, from "Opens 5:30 AM Wed". The day it says is the next time, so only the clock matters for ones on the same day."""
    at = re.search(r"(\d+)(?::(\d\d))? ?([ap])\w*(?: (\w{3}))?", row["when"], re.I)
    if not at:
        return 999
    day = next((number for number, name in enumerate(DAYS) if at[4] and name.startswith(at[4].lower())), None)
    ahead = (day - datetime.now().weekday()) % 7 if day is not None else 0
    return ahead * 24 + int(at[1]) % 12 + 12 * (at[3].lower() == "p") + int(at[2] or 0) / 60


def say_names(rows):
    return "\n".join([*(", ".join(filter(None, (f"{at}. {row['name']}", f"{row['stars']} stars" if row["stars"] else "", row["price"], row["status"].lower()))) for at, row in enumerate(rows[:12], 1)), "Say \u201cthe second one\u201d, or \u201cwhich one's the best?\u201d"])


# ---------------------------------------------------------------- on the Mac


def the_app():
    import buttons
    import mac

    place = mac.front()
    return buttons.program(place["pid"], place["name"]) if place["name"] == "Safari" and place["pid"] and buttons.allowed() else None


def look(enough=lambda thing: False, seconds=2.5):
    """What's on the page, in order: [Thing]. enough(thing) ends it early."""
    import buttons

    app = the_app()
    top = app and buttons.web_page(app)
    found = []
    for facts in buttons.walk(top, most=6000, seconds=seconds) if top else ():
        if facts.role in buttons.PRESS | buttons.OTHER:
            name = facts.name(3 if facts.role in buttons.PRESS else 0)
            if name:
                found.append(buttons.Thing(facts.role, name, facts.spot, facts.element))
                if enough(found[-1]):
                    break
    return found


UNTIL = {"open": r"Hours .+", "closes": r"Hours .+", "opens": r"Hours .+", "number": r"Phone: .+", "call": r"Phone: .+", "address": r"Address: .+", "price": r"Address: .+", "kind": r"Address: .+", "website": r"Website: .+", "stars": r"Write a review", "copy": r"Copy phone number|Plus code: .+", "hours": r"Hours .+"}


ITS_EXTRAS = ("Service options", "Accessibility", "Amenities", "Payments")  # what the About tab is divided into


def the_page(what, seconds=8):
    """What's on the place's page, once it has filled in. Its other tabs, like About, don't have the address and the hours, so she goes back to the first one for those."""
    import buttons
    import mac

    needed, stop, found, went_back = re.compile(UNTIL.get(what, r"Suggest an edit"), re.I), time.time() + seconds, [], False
    while time.time() < stop and not mac.HOLDING:
        found = look(lambda thing: needed.fullmatch(thing.name))
        names = [thing.name for thing in found]
        if found and needed.fullmatch(names[-1]) or what == "has" and any(heading in names for heading in ITS_EXTRAS):
            break
        on_it = re.search(r"^(?:Address: |Hours |Phone: |Suggest an edit$)", "\n".join(names), re.M)
        if on_it and time.time() > stop - seconds / 2:
            break
        first = next((thing for thing in found if re.match(r"Overview of .", thing.name)), None)
        if first and not on_it and not went_back:
            went_back = buttons.press(first)
        time.sleep(0.35)
    return found


def the_rows(seconds=8):
    """[(the link, what the list says about it)], once the list has filled in."""
    import mac
    import safari

    stop = time.time() + seconds
    while time.time() < stop and not mac.HOLDING:
        tab = safari.front_tab()
        if tab and is_place(tab["address"]):  # there was only one, so it's already open
            return []
        found = [link for link in safari.in_view(tab, True) if "/maps/place/" in link.address] if tab and is_list(tab["address"]) else []
        if found:
            return [(link, a_row(link.title)) for link in found]
        time.sleep(0.4)
    return []


def about(link, row, page):
    CHOSEN.clear()
    CHOSEN.update(page=page, name=row["name"], address=link.address, time=time.time())


def pick(found, how):
    """The best one on the list, for "open the best one": a link, or None."""
    rows = [a_row(link.title) for link in found]
    order = in_order(rows, how)
    return found[order[0]] if order else None


def why(title, how):
    """What it says about the one that was picked: "4.9 stars from 214 reviews"."""
    row = a_row(title)
    return {"rated": f"{row['stars']} stars from {row['many']:,} reviews", "reviewed": f"{row['many']:,} reviews, {row['stars']} stars", "cheapest": row["price"], "priciest": row["price"], "open": f"open, {row['when'].lower()}" if row["when"] else "open", "latest": row["when"].lower()}.get(how, "")


def tell_you(said):
    """Says it out loud, like any other answer. A list is for reading."""
    import hud
    import mac

    if "\n" in said:
        print(said)
        hud.SAID.append(said)
        hud.show(said, 6 + 1.6 * len(said.splitlines()), lines=True)
        return True
    return mac.speak(said)


def do(target):
    import mac
    import safari
    from hud import tell

    what, detail, which = target
    tab = safari.front_tab()
    if not tab:
        return False
    if which == THAT_ONE:
        which = (chosen(tab["address"]) or {"name": 1})["name"]
    ASKED.clear()
    ASKED.update(target=target, time=time.time())
    if what in ("best", "ones open", "names", "how many") or which and not is_place(tab["address"]):
        listed = the_rows()
        rows = [row for _, row in listed]
        page = (safari.front_tab() or tab)["address"]
        if not listed and not is_place(page):
            tell("I can't see the list yet. Ask me again in a second.")
            return False
        if what == "best" and listed:
            order = in_order(rows, detail)
            if order:
                about(*listed[order[0]], page)
            return tell_you(say_which(rows, detail) + (" Say \u201copen it\u201d or \u201ctake me there\u201d." if order and mac.OUT_LOUD is False else ""))
        if what in ("ones open", "names", "how many") and listed:
            return tell_you({"ones open": say_open, "names": say_names, "how many": lambda rows: f"There are {len(rows)} on the list."}[what](rows))
        if listed:
            at = which - 1 if isinstance(which, int) else max(range(len(rows)), key=lambda at: links.likeness(which, rows[at]["name"]))
            if isinstance(which, str) and links.likeness(which, rows[at]["name"]) < 0.6:  # "is Costco open?", with coffee shops up
                return safari.open_page("https://www.google.com/maps/search/?" + urlencode({"api": "1", "query": f"{which} near me"})) and do((what, detail, 1))
            if at >= len(rows):
                tell(f"There are only {len(rows)} here.")
                return False
            link, row = listed[at]
            about(link, row, page)
            called = row["name"] + (f" on {re.sub(r'^[0-9-]+ ', '', row['address'])}" if row["address"] and what in ("open", "closes", "opens") else "")
            said = from_the_row(what, detail, called, row)
            if said:
                return tell_you(said)
            if not safari.go_to(tab, link.address):
                tell("I couldn't open that one. Say it again.")
                return False
            time.sleep(0.6)
    return at_the_place(what, detail)


def from_the_row(what, detail, name, row):
    """The answer, when the list has it already."""
    if what in ("open", "closes", "opens") and row["status"]:
        return right_now(" \u00b7 ".join(filter(None, (row["status"], row["when"]))), name, what)
    if what == "stars" and row["stars"]:
        return f"{name} has {row['stars']} stars from {row['many']:,} reviews."
    if what == "price" and row["price"] or what == "address" and row["address"] or what == "kind" and row["kind"]:
        return reply(what, detail, name, row, [], time.time())
    return ""


def at_the_place(what, detail):
    import buttons
    import everyday
    import mac
    import safari
    from hud import tell

    seen = the_page(what)
    names = [thing.name for thing in seen]
    facts, tab = read(names), safari.front_tab()
    name = name_on(tab["address"]) if tab else ""
    if not seen or not name:
        tell("I can't read that page yet. Ask me again in a second.")
        return False

    def press(role, called):
        that = lambda thing: thing.role in role and bool(re.fullmatch(called, thing.name, re.I))
        thing = next(filter(that, reversed(look(that))), None)
        return bool(thing) and buttons.press(thing)

    tabs = {"AXRadioButton", "AXTab", "AXButton"}
    if what == "website":
        link = next((thing for thing in seen if thing.name.startswith("Website: ")), None)
        address = link and buttons.web_address(link.element)
        if not address or links.hands_off(address):
            tell(f"Google doesn't have a website for {name}." if not address else "That one's yours to open.")
            return False
        return safari.open_page(address)
    if what == "menu":
        if press(tabs - {"AXButton"}, "Menu") or press({"AXLink"}, r"Menu: .+"):
            tell(f"{name}'s menu")
            return True
        tell(f"Google doesn't have a menu for {name}. Their website might: say \u201cgo to their website\u201d.")
        return False
    if what == "reviews":
        seen_reviews = press(tabs, r"Reviews(?: for .+)?") or press({"AXButton"}, r"[\d,]+ reviews?")
        tell(f"Reviews of {name}" + (f": {facts['stars']} stars from {facts['many']}" if facts.get("stars") and facts.get("many") else "") if seen_reviews else f"I don't see any reviews for {name}.")
        return seen_reviews
    if what == "pictures":
        if press({"AXButton"}, r"See photos|Photos? of .+|All photos"):
            tell(f"Photos of {name}")
            return True
        tell(f"Google doesn't have photos of {name}.")
        return False
    if what == "call":
        if not facts.get("phone"):
            tell(f"Google doesn't have a phone number for {name}.")
            return False
        return everyday.dial(name, facts["phone"])
    if what == "copy":
        done = press({"AXButton"}, f"Copy {detail}")
        tell(f"Copied: {facts.get('address' if detail == 'address' else 'phone', 'the ' + detail)}" if done else f"I don't see {'an' if detail == 'address' else 'a'} {detail} to copy.")
        return done
    if what == "hours" and facts.get("hours"):  # the days are folded away under today's
        if "week" not in facts:
            press({"AXButton"}, r"Hours .+")
            for _ in range(8):
                time.sleep(0.3)
                names = [thing.name for thing in look(lambda thing: re.match(r"Suggest (?:.*hours|an edit)", thing.name))]
                facts = {**facts, **read(names)}
                if "week" in facts:
                    break
        return tell_you(reply(what, detail, name, facts, names, time.time()) or reply("open", "", name, facts, names, time.time()))
    if what == "has":
        said = reply(what, detail, name, facts, names, time.time())
        if not said and press(tabs, r"About(?: .+)?"):  # the rest is on its own tab
            for _ in range(10):
                time.sleep(0.3)
                names = [thing.name for thing in look()]
                said = reply(what, detail, name, facts, names, time.time())
                if said or any(heading in names for heading in ITS_EXTRAS):
                    break
        return tell_you(said or f"Google's page for {name} doesn't mention {detail}.")
    return tell_you(reply(what, detail, name, facts, names, time.time()))


DOES = {"spot": do}
