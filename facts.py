"""What the page in front of you says about itself, so you don't have to look for it.

    "How long is this video?"  "How much is left?"  "Who made this?"                     with a video up
    "How much is it?"  "How are the reviews?"  "When would it get here?"                 with something in a store up
    "What are the ingredients?"  "Read me the first step"  "What's next?"                with a recipe up, for when your hands are full
    "Who wrote this?"  "How long would it take to read?"                                 with an article up

A page's own notes for search engines have most of it. The rest is read the way VoiceOver reads it. When the page doesn't say, your question goes to Claude with the page's words.
"""

import html
import json
import re
import time
from datetime import datetime
from urllib.parse import parse_qs, quote_plus, urlparse

import controls
import links
from onward import AFTER, plain
from spots import ABOUT, LITTLE, NUM, NUMBER, SO, straight, tell_you

KEPT = globals()  # this survives when Shannon picks up new versions of its files
STEP = KEPT.get("STEP", {})  # the step of a recipe you're on: {"page", "at": 2, "time"}
RECIPES = r"allrecipes|foodnetwork|seriouseats|bonappetit|epicurious|budgetbytes|tasty\.co|delish|simplyrecipes|loveandlemons|cooking\.nytimes|food52|thekitchn|halfbakedharvest|skinnytaste|minimalistbaker|recipetineats|damndelicious|gimmesomeoven|kingarthurbaking|sallysbakingaddiction|tasteofhome|eatingwell|bettycrocker|pillsbury"
ITEMS = (r"amazon\.[a-z.]+/(?:.*/)?(?:dp|gp/product)/|walmart\.com/ip/|target\.com/p/|bestbuy\.com/(?:site/.+\.p\b|product/)|ebay\.com/itm/|homedepot\.com/p/|lowes\.com/pd/|costco\.com/.+\.product\.|etsy\.com/(?:[a-z-]+/)?listing/|nike\.com/(?:[a-z]{2}/)?t/|dickssportinggoods\.com/p/|"
    r"(?:golfgalaxy|kohls|macys|nordstrom|wayfair|chewy|sephora|ulta|rei|zappos|academy|pgatoursuperstore|rockbottomgolf|globalgolf|2ndswing|samsclub|publix|harristeeter|instacart|newegg|bhphotovideo|adidas|lululemon|underarmour|ikea|crateandbarrel|williams-sonoma|potterybarn)\.com/.*(?:/p/|/pd/|/product|/pdp/|\.html|/ip/|\d{5})|/products/[\w-]+")
A_STORY = r"/\d{4}/\d{2}/|[a-z0-9]+(?:-[a-z0-9]+){3,}"  # an address like the ones articles have
NOT_A_STORY = r"google\.|youtube\.|youtu\.be|tradingview\.|mail\.|calendar\.|docs\.|claude\.ai|chatgpt\.|linkedin\.com/(?:feed|in|messaging)|facebook\.|instagram\.|x\.com|twitter\.|reddit\.com/?$|/search|/login|/signin|/checkout|/cart|/account"

LITTLE_MORE = LITTLE | set("it its this that these they them their thing things gonna going total by here s".split())
THINGS = {"video": "video clip short episode movie", "item": "item product one", "recipe": "recipe dish meal", "story": "article story post piece page blog report"}
TIME = r"(?:today|tomorrow|(?:mon|tues|wednes|thurs|fri|satur|sun)day|this week|this weekend|the weekend|christmas|next week)"
QUESTIONS = {  # {what's up: ((what it asks, ways to ask it. <it> is the thing on the page), ...)}
    "video": (
        ("left", r"how much(?: more)?(?: time| longer| of <it>)? is (?:left|<it>|there|there left)(?: (?:left|in|of|on|to) ?<it>?)?|how (?:much time|many minutes) (?:is|are|do i have) left(?: (?:in|on|of) <it>)?|how much longer (?:is|does|will|until|till)(?: <it>)?(?: (?:go|be|last|run|going to be|over|ends?|is over))*|how (?:far|much further) (?:(?:in|into|along|through) )*(?:<it> )?(?:am i|are we|is it)(?: (?:in|along|into|through)(?: <it>)?)?|when (?:does|will|is) <it> (?:end|be over|finish|be done|over|done)|how much is left"),
        ("length", r"how long (?:is|does|will|was)(?: <it>)(?: (?:run|go|last|be|go on|go for|take|supposed to be))*|how long (?:of )?an? (?:video|clip|movie|episode) is (?:this|it)|how many (?:minutes|hours) (?:is|does) <it>(?: (?:long|run|last|go))?|what is (?:the|its) (?:length|run ?time|running time|duration)(?: of <it>)?"),
        ("who", r"who (?:made|posted|uploaded|put (?:up|out)|filmed|created|runs) (?:<it>|this channel)|who (?:is|are) (?:this|(?:this|that) (?:guy|girl|person|dude|man|woman|lady|kid|host)|these (?:guys|people)|that|he|she|the (?:channel|creator|guy|person|host)|(?:the (?:guy|girl|person|one) )?in <it>)(?: in <it>)?|whose (?:video|channel) is (?:this|it)|what channel (?:is (?:this|it)|am i (?:on|watching))(?: (?:on|from|by))?|what is (?:the|this|their) (?:channel|channel's name|name of (?:this|the) channel)(?: called)?|whose is (?:this|it)|who is <it> (?:by|from)"),
        ("subscribers", r"how many (?:subscribers|subs|followers)(?: (?:do|does) (?:they|he|she|this channel|the channel|this guy|this person|it) have| has (?:he|she|this channel) got)?|how (?:big|popular) is (?:this|the|their|his|her) channel"),
        ("views", r"how many (?:views|times)(?: (?:does|did) <it> (?:have|get|got)| is <it> at| are there| has <it> (?:got|gotten|been (?:watched|viewed|seen)|had))?|how many people (?:have )?(?:watched|seen|viewed|saw) <it>|what is <it> at for views"),
        ("likes", r"how many (?:likes|thumbs up)(?: (?:does|did) <it> (?:have|get|got)| is <it> at| are there| has <it> (?:got|gotten))?|how many people (?:have )?like[ds]? <it>"),
        ("when", r"when (?:was|did|is|were) <it> (?:posted|uploaded|published|made|filmed|put up|put out|released|come out|go up|drop|from)|how (?:old|new|recent) is <it>|how long ago (?:was|did) <it> (?:posted|uploaded|published|made|come out|go up|released)|is <it> (?:new|old|recent)|what year (?:is|was) <it> (?:from|made|posted)"),
        ("title", r"what is <it>(?: (?:called|named|titled))?|what is (?:the )?(?:name|title)(?: of <it>)?|what video is (?:this|it)|what am i (?:watching|looking at)"),
    ),
    "item": (
        ("sale", r"(?:is|are) <it> (?:on sale|discounted|marked down|on clearance|a (?:good )?deal|(?:on|a) (?:special|a deal))|how much (?:off|cheaper) (?:is|are) <it>|how much is <it> (?:off|marked down)|(?:is there|are there|does <it> have|do they have) (?:a |any )?(?:discounts?|deals?|coupons?|sale)(?: (?:on|for) <it>)?|what is the (?:discount|deal|(?:regular|original|normal|list|full) price)(?: (?:on|of|for) <it>)?|what (?:was|is) <it> (?:originally|normally|before|usually)(?: (?:cost|priced at))?|how much (?:was|is) <it> (?:originally|normally|usually|before)"),
        ("prime", r"(?:is|are|does|do) <it> (?:on |have |come with |get |a )?(?:amazon )?prime(?: (?:eligible|shipping|delivery|item))?"),
        ("returns", r"(?:can|could) (?:i|you|we) (?:return|send back|bring back|take back|exchange) <it>|(?:can|could) (?:i|you|we) (?:send|bring|take) <it> back|what is (?:the|their) return (?:policy|window)(?: (?:on|for) <it>)?|(?:is|are) <it> (?:returnable|refundable)|(?:are|is) (?:the )?returns? free|how (?:long|many days) do i have to (?:return|send back) <it>|do they (?:take|do|have) (?:free )?returns"),
        ("delivery", r"(?:when|how (?:soon|fast|quickly|quick|long)) (?:would|will|can|could|does|do|until|till|before) (?:<it>|i|we|shipping|delivery)(?: (?:usually |normally )?(?:get here|get <it>|have <it>|come|come in|arrive|be here|gets here|ship|ships|be delivered|take|take to (?:get here|ship|arrive|come)|be delivered|show up))+|when is <it> (?:getting here|coming|arriving|delivered|supposed to (?:get here|come|arrive))|(?:can|could|will|would) (?:i (?:get|have)|we (?:get|have))?(?: ?<it>) ?(?:get here |be here |arrive |come )?(?:by |on |before )?"
            + TIME + r"|(?:is|are) (?:the )?(?:shipping|delivery) free|(?:how much|what) is (?:the )?(?:shipping|delivery)(?: (?:cost|on <it>|for <it>|time|date))?|(?:does|do|is there) (?:<it> )?(?:come with |have |get )?(?:free )?(?:shipping|delivery)(?: (?:on|for) <it>)?|how long (?:is|does) (?:the )?(?:shipping|delivery)(?: take)?|when does <it> ship"),
        ("seller", r"who is the seller|who is <it> sold by|who (?:sells|is selling|ships) <it>|(?:is|are) <it> sold by \S.*"),
        ("brand", r"(?:who|what company|what brand) (?:makes|made|manufactures) <it>|what (?:brand|make) (?:is|are) <it>|who (?:is|are) <it> (?:made )?by|what is the brand"),
        ("stock", r"(?:is|are) <it> (?:still |even |currently )?(?:in stock|available|sold out|out of stock|out|back in stock)(?: (?:right now|now|anymore|still))?|do they (?:still )?have (?:<it>|any|more)(?: (?:of these|of them))?(?: (?:in stock|left|available))+|(?:is|are) there any(?: (?:left|more|in stock|available))+|how many (?:are|do they have) (?:left|in stock)(?: in stock)?|any left"),
        ("price", r"how much (?:money )?(?:is|are|for|does|do|would|will|did) <it>(?: (?:be|run|cost|go for|going for|set me back|sell for|run me|cost me|costing))*(?: right now| today)?|what (?:does|do|would|will) <it> (?:run|cost|go for)(?: me)?|what are they (?:charging|asking)(?: for <it>)?|what is (?:the |its )?(?:price|cost)(?: (?:of|on|for) <it>)?|what is <it> (?:cost|going for|priced at|running|run)|price|how much"),
        ("title", r"what (?:is|are) <it>(?: (?:called|named))?|what am i looking at|what is the name of <it>"),
    ),
    "recipe": (
        ("calories", r"how many calories(?: (?:are|is|does|do)(?: there)?(?: in)?(?: <it>)?(?: have)?)?(?: (?:per serving|in (?:a|one) serving|a serving|each))?|what are the calories(?: (?:in|on|for|of) <it>)?|how many calories per serving"),
        ("heat", r"what (?:temperature|temp|heat|degrees?)(?! is it$)(?: (?:do|does|should|is|for|to)(?: (?:i|we|you|it|the oven))?(?: (?:set|bake|cook|preheat|put|heat|be))?(?: (?:it|this|the oven|<it>))?(?: (?:to|at|on|for))?)?|(?:how hot|what) (?:should|does|do|is) (?:i |we |you )?(?:set |preheat |heat |put )?the oven(?: (?:need to )?(?:be|to|at|on))*|what is the oven (?:temperature|temp)|how many degrees"),
        ("ingredients", r"(?:(?:can you |could you )?(?:read|show|list|give|tell|run)(?: me)?(?: (?:off|down|out))? |what are |go over )(?:all )?(?:the |of the )*ingredients(?: (?:list|for <it>|in <it>|to me|out loud|again))*|what ingredients (?:do (?:i|we|you) need|are in <it>|does <it> (?:need|have|use|take)|go in <it>)|what (?:do|will|would) (?:i|we|you) need(?: (?:for|to make) <it>| to (?:buy|get|have))?|what (?:goes|is) in <it>|ingredients"),
        ("serves", r"how many (?:people |servings? |plates |portions )?(?:does|do|will|is|are|would)(?: there)?(?: <it>)?(?: (?:serve|feed|make|for|yield))?|how many servings(?: (?:does|do|is|are) <it>(?: (?:make|have))?)?|how much (?:does|will) <it> (?:make|serve|yield)|what is the (?:yield|serving size)|how many (?:people )?(?:will|does|can) <it> feed"),
        ("time", r"how (?:long|much time) (?:does|will|would|is|do(?: i| we| you)?|should(?: i| we)?|did)(?: (?:the (?:prep|cooking|baking|cook|bake|whole thing)|<it>))?(?: (?:need to |have to |supposed to )?(?:take|cook|bake|make|be|go|prepare|prep))*(?: <it>)?(?: to (?:make|cook|bake|prepare|prep|finish|do|be (?:done|ready))(?: <it>)?)?(?: (?:for|in the oven|in total|altogether|total|all together|in all))*|what is the (?:total|cook|cooking|prep|bake|baking|oven) ?time|how long is the (?:prep|bake|cook)(?: time)?"),
        ("title", r"what (?:is|recipe is) <it>(?: called)?|what am i (?:making|cooking)|what is the name of <it>"),
        ("steps", r"(?:(?:can you |could you )?(?:read|give|tell|show)(?: me)?|what (?:are|is)|go (?:over|through)) (?:the |all the |all of the )?(?:whole |entire |full )?(?:steps|instructions|directions|recipe|method|thing)(?: (?:to me|out loud|again|for <it>))*|how (?:do|would) (?:i|you|we) (?:make|cook|bake|do|prepare) <it>"),
    ),
    "story": (
        ("reading", r"how long (?:is|was) <it>|how long (?:of )?an? (?:article|read|story|piece) is (?:this|it)|how long (?:would|will|does|is) <it> (?:going to )?(?:be|take)(?: me)?(?: to (?:read|get through|finish)(?: <it>)?)?|how long (?:would|will|does) it take(?: me)? to (?:read|get through) <it>|how many (?:words|pages) is <it>|how long (?:will|would) (?:reading )?<it> take"),
        ("author", r"who (?:wrote|authored|published|is writing) <it>|who is the (?:author|writer|journalist|reporter)(?: (?:of|on|for) <it>)?|who (?:is|was) <it> (?:written )?by|whose article is this"),
        ("when", r"when (?:was|did|is|were) <it> (?:written|published|posted|updated|last updated|come out|from|put out|dated)|how (?:old|new|recent) is <it>|what is the (?:publish(?:ed|ing)? )?date (?:on|of|for) <it>|how long ago was <it> (?:written|published|posted)|is <it> (?:new|old|recent)"),
        ("title", r"what is <it> (?:called|titled)|what is the (?:headline|title|name)(?: (?:of|on) <it>)?"),
    ),
}


def forms_for(kind):
    """The ways to ask, with every way to say "it" put in. A noun of your own ("that putter") has to be on the page, and each one needs its own number."""
    built = []
    for what, form in QUESTIONS[kind]:
        count = iter(range(99))
        one = lambda _: rf"(?:it|(?:this|that)(?: one)?|these(?: ones)?|those|them|they|(?:this|that|the|these|those) (?:whole |entire )?(?:things?|{THINGS[kind].replace(' ', 's?|')}s?|(?P<n{next(count)}>[a-z][\w-]*)))"
        built.append((what, re.compile(re.sub(r"<it>", one, form), re.I)))
    return built


FORMS = {kind: forms_for(kind) for kind in QUESTIONS}
IN_IT = {"protein": "protein", "carbs": "carbs?|carbohydrates?", "fat": "fat", "sugar": "sugar", "sodium": "sodium|salt", "fiber": "fiber"}  # what's in a serving, and the ways to say it
STEPS = (  # {the step that's asked for: how}. Only while a recipe is up
    (re.compile(rf"{SO}(?:(?:read|tell|give)(?: me)? |go to |start (?:with|at|on) |what is |do |let us (?:do|start with) )?(?:the )?(?:step (?:number )?(?P<n>{NUM}|1\d)|(?P<o>first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth) step)(?: again)?{AFTER}", re.I), "that"),
    (re.compile(rf"{SO}(?:what do (?:i|we) do (?:first|to start)|what is the first thing (?:i|we) do|where do (?:i|we) (?:start|begin)|how do (?:i|we) start|start (?:me off|cooking|the recipe)|let us (?:start|begin|cook|get started)){AFTER}", re.I), "first"),
    (re.compile(rf"{SO}(?:done[\s,.]+|i did (?:that|it)[\s,.]+|finished[\s,.]+|got it[\s,.]+)?(?:next(?: (?:step|one|part))?|what (?:is|do (?:i|we) do|comes) (?:next|after that|now|then)|(?:and |okay |so )?then(?: what)?|now what|go on|keep going|continue|and then|what then|read (?:me )?the next (?:step|one)|(?:the )?next step|move on|go to the next (?:step|one)){AFTER}", re.I), "next"),
    (re.compile(rf"{SO}(?:(?:can you |could you )?(?:say|read|tell me|repeat|do|run)(?: me)? (?:that|it|that step|the step|this step)(?: (?:again|one more time|back))?|repeat(?: (?:that|it|the step))?|again|what was that(?: again)?|one more time|what did you say|come again){AFTER}", re.I), "again"),
    (re.compile(rf"{SO}(?:(?:go )?back(?: (?:a|one) step)?|(?:the )?previous (?:step|one)|what was the (?:last|previous) (?:step|one)|what was the (?:step|one) before(?: that)?|(?:the )?(?:last|previous) step|before that){AFTER}", re.I), "before"),
)
ORDERED = dict(zip("first second third fourth fifth sixth seventh eighth ninth tenth".split(), range(1, 11)))


def kind_of(page, title=""):
    """"video", "item", "recipe", "story", or "" when it's none of those or a page she stays off."""
    there = urlparse(page)
    where = there.netloc.lower().replace("www.", "") + there.path
    if not page.startswith("http") or links.hands_off(page):
        return ""
    if re.search(r"youtube\.com/(?:watch|shorts/)", where):
        return "video"
    if re.search(ITEMS, where, re.I):
        return "item"
    if re.search(r"recipe", where + " " + title, re.I) and not re.search(r"google\.|youtube\.|/search|recipes?/?$", where, re.I) or re.search(RECIPES, there.netloc) and len(there.path) > 12:
        return "recipe"
    return "story" if re.search(A_STORY, there.path, re.I) and not re.search(NOT_A_STORY, where, re.I) else ""


def on(text, by_name=False):
    """What to do for "how much is it?" or "what's the next step?", or None when it's about something else."""
    page = controls.FRONT.get("page") or ""
    kind = page and (by_name or not controls.CLAUDE_APP.search(controls.FRONT["app"])) and kind_of(page, controls.FRONT.get("title") or "")
    said = re.sub(r"\b(when|how|where|why|what|who)'d\b", r"\1 did", straight(plain(text)), flags=re.I)
    if not kind or not 1 <= len(said.split()) <= 14:
        return None
    if kind == "item":
        other = elsewhere(re.sub(rf"^{SO}|{AFTER}$", "", said, flags=re.I).strip(" ,.?!"), controls.FRONT.get("title") or "")
        if other:
            return other
    if kind == "recipe":
        step = the_step(said, page)
        if step:
            return "fact", ("step", step, text)
    said = re.sub(r",? (?:though|on here|actually|you think|do you think)(?=\W*$)", "", said, flags=re.I)
    said = re.sub(rf"^{SO}|{AFTER}$", "", re.sub(r"\bright now\b", "now", said, flags=re.I), flags=re.I).strip(" ,.?!")
    if re.search(r"\b(?:stock price|share price|shares|ticker|earnings|revenue)\b", said, re.I):
        return None  # "how much is Nvidia?"
    title = (controls.FRONT.get("title") or urlparse(page).path).lower()
    controls.FRONT["asked"] = re.sub(r"^.*?\b(?:is|are) (?:this|it|these|they) (?:a |an |by )?", "", said, flags=re.I)  # the brand in "is this Titleist?", as it was written
    for what, form in FORMS[kind]:
        match = form.fullmatch(said)
        if not match or what == "left" and controls.TIMING:  # "how much time is left?", with a timer going
            continue
        if what == "title" and kind == "story" and re.search(r"\b(?:page|site|website)\b", said, re.I):  # that's what the tab is called
            return None
        if all(name.lower().rstrip("s") in title for name in match.groupdict().values() if name):  # "how much is that putter?", but not "how much is the flight?"
            return "fact", (what, 0, text)
    if re.match(r"(?:(?:can|could) (?:you|i) )?(?:show|read|open|pull up|go to|see|look at|let me see|scroll|take me to|bring up)\b.*\b(?:reviews|ratings|comments|photos|pictures)\b", said, re.I):
        return None  # those are for looking at
    what = by_words(kind, said, title)
    return ("fact", (what, 0, text)) if what else None


# No list of sentences has every way to ask. So what's left is weighed word by word: every one of them has to belong to the same question
ANY_KIND = LITTLE - set("location find know send nearby near around".split()) | set("it its this that these they them their thing things going gonna supposed lot anything am were than usual more less want need there".split())
HEARS = {  # {what's up: ((what it asks, words that say so, words that can come with them), ...)}
    "video": (
        ("left", "left almost nearly close remaining", "over done end finished through longer time minutes until video go"), ("length", "long runtime length duration short lengthy total", "run last video clip movie minutes hours take time"), ("subscribers", "subscribers subs followers", "channel he she big"), ("views", "views watched viewed viral popular hits", "people times video seen big million thousand hundred"), ("likes", "likes liked", "people video"),
        ("who", "channel creator behind who whose", "guy guys person made posted uploaded put out from by called name video filmed runs"), ("when", "old new recent posted uploaded published released year recently", "come came out ago long made video from date put up when filmed"),
    ),
    "item": (
        ("returns", "return returns returnable refund refunds refundable exchange bring", "back policy days long free window like don doesn t money send if fit work they accept take"), ("seller", "seller third party sold", "by amazon walmart target directly ships company who from"), ("sale", "sale discount discounts discounted deal deals coupon coupons promo code codes clearance saving savings save cheaper originally", "off was price down before regular percent money usually normally"), ("delivery", "shipping ship ships shipped delivery delivered deliver arrive arrives", "when soon fast quick long until free cost run date by come take friday saturday sunday monday tuesday wednesday thursday tomorrow week"),
        ("stock", "stock available availability", "still out left sold back yet one now"), ("brand", "brand manufacturer manufactures manufactured company", "whose who made makes make by from"), ("price", "price cost costs expensive cheap pricey priced damage pay total", "tag selling run back money dollars charge charging asking pay paying total talking asked"),
    ),
    "recipe": (
        ("calories", "calories calorie", "count serving per wise bad each healthy"), ("heat", "temperature temp degrees preheat", "oven hot set at bake cook put turn heat"), ("serves", "serve serves servings serving feed feeds yield portions mouths", "people big enough make makes recipe two three four five six seven eight ten family person each"), ("ingredients", "ingredients ingredient", "list recipe buy goes read show need"),
        ("time", "long quick minutes hours", "bake cook take takes make making oven prep total start finish done ready whole recipe time fast dish"), ("steps", "steps instructions directions walk", "through recipe read show make step"),
    ),
    "story": (
        ("reading", "long short quick words read", "minutes take article story piece time"), ("author", "author writer reporter reported journalist wrote written byline", "who whose name by article story piece"), ("when", "published posted old recent dated updated update new today write", "last up they day date when ago article story from long news written"), ("title", "headline title", "say says article story read show"),
    ),
}
ITSELF = r"\b(?:it|this|that|these|they|them|its|thing)\b"


def by_words(kind, said, title):
    said = re.sub(r"^(?:can|could|would|will) you (?:please )?(?:tell me |show me |read me )?|^(?:tell|give|show|read) me ", "", said.lower())
    said = re.sub(r"\b(\w+)['\u2019](?:s|d|re|ll|ve)\b", r"\1", re.sub(r"\bgonna\b", "going to", said))
    words = set(re.findall(r"[a-z]+", said))
    if words & {"you", "your", "my", "he", "she", "we"} and not re.search(r"\bare we\b", said) or re.match(r"(?:i|we|it|this|that|these|they|he|she|there|here|not|let)\b", said) and not re.match(r"let me see the|they (?:still )?(?:got|have) (?:it|this|these|any|them)$", said):
        return ""  # telling, not asking
    asks = bool(re.match(r"(?:they still|they got|they have|what|how|who|whose|which|where|when|is|are|does|do|did|has|have|was|were|will|would|can|could|any|walk|take|talk|run|go through|the (?:price|brand|rating|reviews|ingredients|steps|instructions|directions|author|headline|total|whole)|all|if|oven|ingredients|servings|calories|shipping|reviews|rating)\b", said))
    about_it = bool(re.search(ITSELF, said)) or bool(words & set(THINGS[kind].split()))
    if not asks or re.fullmatch(r"what (?:year|day|date|month|temperature|temp|time) is it(?: .*)?|(?:is|was) it (?:a |an )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|is it (?:late|early|morning|night|noon|cold|warm|sunny|raining|christmas)(?: .*)?", said) or re.search(r"\b(?:get (?:to|there|home)|to (?:know|do)|right(?! now)|time (?:is it|to (?:buy|post|go|sell))|today)\b", said) and not (kind == "story" and re.search(r"\bfrom today\b", said)):
        return ""
    if kind in ("item", "recipe"):  # what people think of it
        strong, more = next((set(strong.split()), set(more.split())) for what, strong, more in ABOUT if what == "stars")
        opinion = words & {"people", "folks", "everyone"} and words & {"like", "think", "say", "saying", "love", "happy", "satisfied", "rate"} or words & {"complaints", "complaint", "complain"}
        if (words & (strong - {"good", "bad", "nice", "decent"}) or "reviewed" in words or opinion or re.search(r"\b(?:is|are) (?:it|this|they|these|this recipe) (?:any |actually |really )?(?:good|bad|worthwhile|decent|a good (?:recipe|one))$", said)) and words <= ANY_KIND | strong | more | {"well", "reviewed", "score", "happy", "satisfied", "recipe", "ratings", "rate", "complaints", "complaint", "complain", "say"} and (about_it or words & {"reviews", "rating", "ratings", "rated"}):
            return "reviews"
    if kind == "video":
        if re.search(r"\bwhere am i\b.*\b(?:in|on) (?:this|it|the video|this video)|\bnear the end\b|\bhow much of (?:it|this|the video|this video) (?:have i|did i) (?:watch|watched|seen|see)", said):
            return "left"
        if re.fullmatch(r"how (?:long|much longer|many minutes|many more minutes) (?:until|till|before) (?:it|this|the video|this video)(?: is| s)? ?(?:over|done|ends?|finished)|how much longer (?:do i have|is there|have i got)(?: (?:on|of|in|left|with))* ?(?:this|it|the video|this video)?|what is left (?:on|of|in) (?:this|it|the video|this video)|how much (?:time |more )?is left(?: (?:to watch|to go))?", said):
            return "left" if not controls.TIMING else ""
        if re.search(r"\bhow long ago did (?:they|he|she) ", said):
            return "when"
        if re.search(r"\bhow long has (?:this|it|the video|this video) been (?:up|out|online|there)|\b(?:date|day) (?:on|of|for) (?:this|it|the video|this video)|\bwhen did (?:they|he|she|this guy) (?:post|make|upload|film|put)", said):
            return "when"
        if re.search(r"\bhow many people (?:follow|subscribe)\b|\bhow many (?:follow|subscribe)\b", said):
            return "subscribers"
        if re.search(r"\b(?:do|doing) well\b|\bblow up\b|\b(?:anybody|anyone|a lot of people|many people) (?:watched|seen|watch)\b", said) and about_it:
            return "views"
        if "channel" in words and re.search(r"\bbelongs? to\b", said) or "youtuber" in words:
            return "who"
    if kind == "video" and words & {"people", "folks"} and re.search(r"\b(?:do|did) (?:people|folks) (?:like|love) (?:this|it|the video)", said):
        return "likes"
    if kind == "item":
        if re.match(r"how much\b.*\bdo i have\b", said):
            return ""
        if re.search(r"\bhow much (?:is|are|do|does|for|would|will)\b|\bhow much (?:it|this|that|they|these) (?:is|are|was)\b", said) and words <= ANY_KIND | {"money", "talking", "set", "back", "run", "cost", "want"} and (about_it or "talking" in words):
            return "price"
        if re.fullmatch(r"(?:do|can|could) (?:they|i) (?:still )?(?:have|get|find) (?:it|any|one|this|these|them)(?: (?:still|anymore|right now|now))?", said):
            return "stock"
        if re.search(r"\b(?:be|get|come) here\b", said) and about_it and words <= ANY_KIND | {"here", "by", "soon", "fast", "before", "come", "tomorrow", "friday", "saturday", "sunday", "monday", "tuesday", "wednesday", "thursday", "christmas"}:
            return "delivery"
        if re.search(r"\bsend (?:it|them|this) back\b", said) and words <= ANY_KIND | {"send", "back", "long", "days", "if", "free"}:
            return "returns"
        if re.fullmatch(r"(?:was|were) (?:it|this|these|they) (?:more|less|cheaper|higher)(?: \w+)?", said):
            return "sale"
        if re.fullmatch(r"(?:do they |they )?(?:still )?(?:got|have) (?:it|this|these|any|them|one)(?: (?:left|in stock))?|(?:is|are) (?:it|this|they|these) unavailable", said):
            return "stock"
        if re.fullmatch(r"what is (?:it|this|that) (?:going to )?(?:run|cost|set)(?: me)?(?: back)?|how much (?:is|are) (?:it|this|they|these) here", said):
            return "price"
        if re.search(r"\bhow many days\b.*\b(?:shipping|delivery|gets? here|arrives?|comes?)\b", said):
            return "delivery"
        if re.fullmatch(r"who is the brand|what is the brand(?: name)?", said):
            return "brand"
        if re.fullmatch(r"(?:can|could) i (?:still )?(?:order|buy|get) (?:it|one|this|these|them|some)(?: now| today| still)?|(?:did|have|has) (?:they|it|these|this) (?:run|ran|sold|sell) out(?: of (?:it|these|them|this))?|(?:is|are) (?:it|they|these|this) (?:all )?gone", said):
            return "stock"
        if re.fullmatch(r"(?:what|how much) are they (?:selling|charging|asking)(?: (?:it|this|for it|for this|for))*", said):
            return "price"
        if words <= ANY_KIND | {"if", "order", "today", "tomorrow", "come", "here", "soon", "fast", "long", "arrive", "take"} and re.search(r"\bif i order\b.*\b(?:when|how (?:soon|long|fast))\b|\b(?:when|how (?:soon|long|fast))\b.*\bif i order\b", said):
            return "delivery"
        if re.fullmatch(r"(?:is|are|does) (?:amazon|walmart|target|best buy|ebay|costco|the store) (?:sell|selling|the seller)(?: (?:it|this|these))?(?: (?:itself|directly))?", said):
            return "seller"
        named = re.fullmatch(r"(?:is|are) (?:this|it|these|they) (?:a |an |by )?([a-z][\w' ]+)", said)  # "is this Titleist?"
        if named and re.fullmatch(r"(?:[A-Z][\w']*)(?: [A-Z][\w']*){0,2}", controls.FRONT.get("asked") or ""):
            return "brand"
    if kind == "recipe":
        part = next((name for name, form in IN_IT.items() if re.search(rf"\bhow (?:much|many) (?:{form})\b", said)), "")
        if part and words <= ANY_KIND | {"serving", "per", "each", "recipe", "salt", part, *re.findall(r"[a-z]+", said)[2:3]}:
            return part
        if re.fullmatch(r"how long (?:am i looking at|(?:until|till|before) (?:it|this|the \w+) (?:is )?(?:ready|done|finished))|what is the time (?:on|for) (?:this|it)", said):
            return "time"
        if re.fullmatch(r"(?:is|how) (?:it|this|this recipe) (?:healthy|bad for me)|how healthy is (?:it|this)", said):
            return "calories"
        if re.fullmatch(r"how is (?:it|this) made|(?:take|talk|walk|run) me through (?:it|this|the (?:steps|recipe|whole thing))|how (?:does|do) (?:this|it) get made", said):
            return "steps"
        if re.fullmatch(r"what (?:all |stuff |things |food )?(?:do|should|would|will) i (?:need|need to (?:get|buy|grab)|grab|get|buy|pick up)(?: (?:from|at) the (?:store|grocery store))?(?: (?:for|to make) (?:this|it))?|what is all in (?:this|it|here)", said):
            return "ingredients"
        if re.match(r"how much time\b", said) and about_it and words <= ANY_KIND | {"time", "need", "set", "aside", "take", "make", "cook", "recipe"}:
            return "time"
        if re.fullmatch(r"(?:what|what all) (?:do|am|will|would|should) i (?:need|buy|have to (?:buy|get|have)|going to need|get)(?: (?:for|to make) (?:this|it|the recipe))?|do i need anything(?: (?:else|special|for (?:this|it)))*", said):
            return "ingredients"
        if re.search(r"\d", said) and "oven" in words:
            return ""
        if "oven" in words and "long" not in words and re.match(r"(?:what|where|how|is|oven temp)", said) and words <= ANY_KIND | {"oven", "set", "at", "on", "preheat", "hot", "heat", "put", "turn", "where", "bake", "temperature", "temp"}:
            return "heat"
        if re.fullmatch(r"(?:is|will|does) (?:this|it|the recipe|this recipe) (?:be |make )?(?:enough|a lot|plenty|a big batch)(?: (?:for|of food).*)?|how (?:big|much) is (?:the|this) recipe", said):
            return "serves"
    if kind == "story" and re.search(r"\bupdate\b", said) and not re.match(r"when\b|what day\b", said):
        return ""
    if kind == "story" and re.fullmatch(r"is (?:it|this|this article|this story) (?:still )?up to date", said):
        return "when"
    for what, strong, more in HEARS[kind]:
        strong = set(strong.split())
        if not strong & words or not words <= ANY_KIND | strong | set(more.split()) | set(THINGS[kind].split()):
            continue
        if not about_it and not words & {"calorie", "calories", "ingredients", "ingredient", "runtime", "headline", "author", "reporter", "steps", "instructions", "directions", "shipping", "delivery", "damage", "price", "servings", "preheat", "portions", "discounts", "discount", "coupons", "promo", "refunds", "refund", "returns", "total", "byline", "update", "views", "degrees", "saving", "save", "length", "subscribers", "subs"} and not (what == "left" and re.search(r"\bhow (?:much|close|many)\b.*\b(?:left|end)\b|\balmost\b.*\b(?:done|over)\b", said)) and not (what == "time" and "oven" in words):
            continue
        if what == "left" and not re.search(r"\b(?:much|many|long|minutes|time)\b.*\bleft\b|\b(?:almost|nearly)\b.*\b(?:over|done|finished|through)\b|\bclose to the end\b", said) or what == "length" and words & {"ago", "left"} or what == "who" and not (words & {"channel", "creator"} or "who" in words or "whose" in words) or what == "price" and "not" in words or what == "left" and controls.TIMING or what == "time" and "when" in words or what == "sale" and words & {"save"} and (words & {"should"} or not words & {"i", "much", "anything", "any"}):
            continue
        return what
    if kind == "video" and re.search(r"\bhow much (?:more|longer) (?:of (?:this|it) )?(?:is (?:there|this|it|left)|(?:does|will) (?:this|it))", said):
        return "left"
    return ""


SHOP = r"(?P<s>[a-z][\w' .&-]{1,24}?)"
ITSELF_TOO = r"(?:it|this|that|these|them|they|(?:this|the same) (?:thing|one|item)|the same)"
ELSEWHERE = re.compile("|".join(form.replace("SHOP", SHOP.replace("<s>", f"<s{at}>")) for at, form in enumerate((
    r"(?:(?:and|or) )?(?:what|how) about (?:on |at )?SHOP", r"(?:check|try) (?:on |at |with )?SHOP", rf"(?:the )?same (?:thing|one)?,? ?(?:but )?(?:on|at|from) SHOP", rf"(?:is|are) {ITSELF_TOO} (?:any )?(?:cheaper|less|on sale|in stock|available|sold)?(?: |(?<= ))(?:on|at|from) SHOP", rf"(?:does|do|would|will) SHOP (?:have|carry|sell|got) {ITSELF_TOO}(?: (?:too|cheaper|for less|in stock))?",
    rf"(?:do they have|can i (?:get|find|buy)) {ITSELF_TOO}(?: (?:cheaper|for less))? (?:on|at|from) SHOP", rf"(?:see|check|find out) if SHOP (?:has|carries|sells|have) {ITSELF_TOO}(?: (?:too|cheaper|for less|in stock))?", rf"(?:look|search|shop|check) for {ITSELF_TOO} (?:on|at) SHOP", rf"(?:find|look up|pull up|price|show me|get) {ITSELF_TOO} (?:on|at|from) SHOP", rf"compare (?:{ITSELF_TOO}|(?:the |its )?prices?) (?:with|to|on|at|against) SHOP", rf"how much (?:is|are|does|do) {ITSELF_TOO}(?: cost| go for)? (?:on|at) SHOP",
))), re.I)
VIDEO_REVIEW = re.compile(rf"(?:(?:show me|find(?: me)?|look up|pull up|watch|are there|get me|is there|search for) )?(?:some |any |a )?(?:(?:video |youtube )?reviews? (?:of|for|on|about) {ITSELF_TOO}(?: on youtube)|(?:video|youtube) reviews? (?:of|for|on|about) {ITSELF_TOO}(?: on youtube)?|(?:videos?|a video) (?:of|on|about) {ITSELF_TOO}(?: on youtube)?)", re.I)


def short_name(title):
    """What it's called, without the store, the sizes and the rest: "Odyssey Golf DFX Putter"."""
    name = re.sub(r"^(?:Amazon\.com|Walmart\.com|eBay)\s*:\s*|\s+[-|]\s+[^-|]*$|\s+:\s+[^:]+$", "", title.strip())
    name = re.split(r"\s+[(|\u2013\u2014-]|\s*[,(\[|]\s*|\s+-\s+|\s+\d+[- ](?:Pack|Count|Piece|Inch|Oz)\b", name)[0]
    return " ".join(name.split()[:9]).strip(" -:")


def elsewhere(said, title):
    """"Is it cheaper at Walmart?" looks for the same thing there. None when that isn't a store she knows, or the page has no name."""
    import shopping

    name = short_name(title)
    if not name or len(name) < 4:
        return None
    if VIDEO_REVIEW.fullmatch(said):
        return "url", "https://www.youtube.com/results?search_query=" + quote_plus(name + " review")
    match = ELSEWHERE.fullmatch(said)
    shop = match and next(filter(None, match.groupdict().values()), "").strip().lower()
    store = shop and shopping.NAMES.get(re.sub(r"^the ", "", shop).replace("\u2019", "'"))
    return ("url", shopping.store_url(store, name)) if store and store in shopping.STORES else None


def the_step(said, page):
    """Which step "what's next?" is, or 0."""
    here = STEP and STEP["page"] == page and time.time() - STEP["time"] < 3600 and STEP["at"]
    for form, which in STEPS:
        match = form.fullmatch(said)
        if match and which == "that":
            return ORDERED[match["o"].lower()] if match["o"] else NUMBER.get(match["n"].lower()) or int(match["n"])
        if match and which == "first":
            return 1
        if match and here:
            return max(1, here + {"next": 1, "again": 0, "before": -1}[which])
    return 0


# ---------------------------------------------------------------- reading


def in_time(seconds):
    """2052 -> "34 minutes and 12 seconds"."""
    hours, minutes, left = seconds // 3600, seconds % 3600 // 60, seconds % 60
    parts = [f"{many} {name}{'' if many == 1 else 's'}" for many, name in ((hours, "hour"), (minutes, "minute"), (0 if hours else left, "second")) if many]
    return " and ".join(parts) or "0 seconds"


def in_ago(when):
    """"1y ago" -> "a year ago", "Premiered Dec 3, 2026" -> "on Dec 3, 2026"."""
    match = re.search(r"(\d+)\s*(y|yr|year|mo|month|w|wk|week|d|day|h|hr|hour|m|min|minute|s|sec|second)s? ago", when, re.I)
    if not match:
        return "on " + re.sub(r"^(?:premiered|streamed(?: live)?(?: on)?|started streaming on|published on)\s+", "", when, flags=re.I)
    name = {"y": "year", "yr": "year", "mo": "month", "w": "week", "wk": "week", "d": "day", "h": "hour", "hr": "hour", "m": "minute", "min": "minute", "s": "second", "sec": "second"}.get(match[2].lower(), match[2].lower())
    return f"{'an' if name == 'hour' else 'a'} {name} ago" if match[1] == "1" else f"{match[1]} {name}s ago"


def clock(words):
    """"34 Minutes 12 Seconds" in seconds."""
    return sum(int(many) * {"h": 3600, "m": 60, "s": 1}[unit[0].lower()] for many, unit in re.findall(r"(\d+) (hours?|minutes?|seconds?)", words, re.I))


def a_video(names, title):
    """What's under the player: {"title", "who", "subscribers", "views", "when", "likes", "length", "at"}."""
    found = {}
    title = re.sub(r"^\(\d+\)\s*|\s+-\s+YouTube$", "", title)
    at = next((at for at, name in enumerate(names) if title and links.likeness(title, name) > 0.8), None)
    if at is not None:
        found["title"] = names[at]
        who = next((name for name in names[at + 1 : at + 6] if not re.search(r"subscribers?$|^verified$|^subscribe|views\b|^#", name, re.I)), "")
        if who:
            found["who"] = who
    after = names[at + 1 :] if at is not None else names
    for name in after[:40]:
        for fact, form in (("subscribers", r"([\d.,]+[KMB]?) subscribers?"), ("likes", r"like this video along with ([\d.,]+[KMB]?) other .*"), ("views", r"([\d.,]+[KMB]?) views?(?:\s+.+)?"), ("when", r"(?:[\d.,]+[KMB]? views?\s+)?((?:Premiered |Streamed (?:live )?(?:on )?)?(?:\d+ ?\w+ ago|[A-Z][a-z]{2} \d{1,2}, \d{4}))")):
            match = re.fullmatch(form, name.strip(), re.I)
            if match and fact not in found:
                found[fact] = match[1]
    an_ad = any(re.match(r"skip ad|my ad center|visit advertiser", name, re.I) for name in names[: at or 0])
    playing = next((re.fullmatch(r"((?:\d+ \w+ ?)+) of ((?:\d+ \w+ ?)+)", name, re.I) for name in names if re.match(r"\d+ (?:hours?|minutes?|seconds?)\b.* of \d", name, re.I)), None)
    if playing and not an_ad:
        found.update(at=clock(playing[1]), length=clock(playing[2]))
    return found


def from_youtube(source, page):
    """The same from the page's own source, if it's this video's and not the one before it."""
    asked = parse_qs(urlparse(page).query).get("v", [page.rstrip("/").split("/")[-1]])[0]
    details = re.search(rf'"videoDetails":\{{"videoId":"{re.escape(asked)}"(.{{0,6000}})', source, re.S) if asked else None
    if not details:
        return {}
    got = {name: re.search(rf'"{key}":"((?:[^"\\]|\\.)*)"', details[1]) for name, key in (("length", "lengthSeconds"), ("title", "title"), ("who", "author"), ("views", "viewCount"))}
    found = {name: json.loads(f'"{match[1]}"') for name, match in got.items() if match}
    if "length" in found:
        found["length"] = int(found["length"])
    if "views" in found:
        found["views"] = f"{int(found['views']):,}"
    return found


def the_notes(source):
    """Every note a page leaves for search engines, in one flat list of dictionaries."""
    found, todo = [], []
    for written in re.findall(r"<script[^>]+application/ld\+json[^>]*>(.*?)</script>", source, re.S | re.I)[:30]:
        try:
            todo.append(json.loads(written.strip().rstrip(";"), strict=False))
        except ValueError:
            continue
    while todo and len(found) < 400:
        one = todo.pop(0)
        if isinstance(one, list):
            todo[:0] = one
        elif isinstance(one, dict):
            found.append(one)
            todo[:0] = [one[key] for key in ("@graph", "mainEntity", "mainEntityOfPage") if isinstance(one.get(key), (list, dict))]
    return found


def words_of(thing):
    """The words in "Titleist", {"name": "Titleist"} or a list of those."""
    if isinstance(thing, list):
        return " and ".join(filter(None, map(words_of, thing[:3])))
    if isinstance(thing, dict):
        thing = thing.get("name") or thing.get("text") or ""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(str(thing or ""))))).strip()


def length_of(written):
    """"PT2H30M" in minutes."""
    match = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:[\d.]+S)?)?", str(written or "").strip(), re.I)
    return (int(match[1] or 0) * 1440 + int(match[2] or 0) * 60 + int(match[3] or 0)) if match else 0


def the_steps(written):
    if isinstance(written, str):
        return [words_of(line) for line in re.split(r"\n+|</li>|</p>|<br ?/?>", written) if words_of(line)]
    if isinstance(written, dict):
        return the_steps(written.get("itemListElement") or written.get("text") or written.get("name") or "")
    return [step for one in written or () for step in (the_steps(one) if isinstance(one, dict) and one.get("itemListElement") else [words_of(one)]) if step]


def from_the_page(source, sort, title):
    """What the page's notes say about the thing on it. {} when there aren't any, or they're about the page that was up before."""
    sorts = {"Product": ("Product", "ProductGroup", "IndividualProduct"), "Recipe": ("Recipe",), "Article": ("NewsArticle", "Article", "BlogPosting", "ReportageNewsArticle", "AnalysisNewsArticle", "OpinionNewsArticle", "Report", "TechArticle", "LiveBlogPosting")}[sort]
    for note in the_notes(source):
        of = note.get("@type")
        name = words_of(note.get("headline") or note.get("name"))
        if not set(of if isinstance(of, list) else [of]) & set(sorts):
            continue
        same = set(re.findall(r"\w{3,}", name.lower())) & set(re.findall(r"\w{3,}", title.lower()))
        if title and name and len(same) < min(2, len(set(re.findall(r"\w{3,}", name.lower())))):
            continue
        stars = note.get("aggregateRating") if isinstance(note.get("aggregateRating"), dict) else {}
        found = {"title": name}
        if stars.get("ratingValue"):
            many = str(stars.get("reviewCount") or stars.get("ratingCount") or "").replace(",", "")
            found.update(stars=f"{float(str(stars['ratingValue']).replace(',', '.')):.1f}", many=f"{int(float(many)):,}" if re.fullmatch(r"\d+(?:\.\d+)?", many) else "")
        if sort == "Product":
            offers = note.get("offers") or [variant.get("offers") for variant in note.get("hasVariant") or () if isinstance(variant, dict)]
            offers = [one for one in (offers if isinstance(offers, list) else [offers]) for one in (one if isinstance(one, list) else [one]) if isinstance(one, dict)]
            offers = [one for offer in offers for one in ([offer] if offer.get("price") or offer.get("lowPrice") or not isinstance(offer.get("offers"), list) else offer["offers"])]
            prices = [float(str(one[key]).replace(",", "").replace("$", "")) for one in offers for key in ("price", "lowPrice", "highPrice") if re.fullmatch(r"\$?[\d,]+(?:\.\d+)?", str(one.get(key) or "").strip())]
            stock = [str(one.get("availability") or "").split("/")[-1].lower() for one in offers if one.get("availability")]
            found["brand"] = words_of(note.get("brand"))
            if prices:
                found.update(price=min(prices), most=max(prices))
            if stock:
                found["stock"] = "In Stock" if any(re.search(r"instock|limited|onlineonly", one) for one in stock) else "Preorder" if any("preorder" in one for one in stock) else "Out of Stock"
        if sort == "Recipe":
            made = note.get("recipeYield")
            found.update(all=length_of(note.get("totalTime")), prep=length_of(note.get("prepTime")), cook=length_of(note.get("cookTime")), serves=re.search(r"\d+", str(made[0] if isinstance(made, list) and made else made or "")), ingredients=[words_of(one) for one in note.get("recipeIngredient") or () if words_of(one)], steps=the_steps(note.get("recipeInstructions")))
            found["serves"] = found["serves"][0] if found["serves"] else ""
            food = note.get("nutrition")
            calories = re.search(r"\d+", str(food.get("calories") or "")) if isinstance(food, dict) else None
            found["calories"] = calories[0] if calories else ""
            found["food"] = {name: str(food.get(key)) for name, key in (("protein", "proteinContent"), ("carbs", "carbohydrateContent"), ("fat", "fatContent"), ("sugar", "sugarContent"), ("sodium", "sodiumContent"), ("fiber", "fiberContent")) if food.get(key)} if isinstance(food, dict) else {}
        if sort == "Article":
            found.update(author=words_of(note.get("author")), when=str(note.get("datePublished") or ""), changed=str(note.get("dateModified") or ""))
        return found
    return {}


def an_item(names, title):
    """The same for a store that doesn't leave notes, from what's on its page: price, stars, stock, delivery, brand, who sells it."""
    found = {}
    title = re.sub(r"^Amazon\.com\s*:\s*|\s+:\s+[^:]+$", "", title)
    if title:
        found["title"] = title
    for name in names:
        name = re.sub(r"\s+", " ", name).strip()
        for fact, form in (
            ("price", r"(?:current price:? |now |price:? |sale price:? |US )?\$([\d,]+(?:\.\d\d)?)(?: with \d+ percent savings)?(?:/ea| each)?"), ("was", r"(?:List|Typical|Was|Regular|Original|Reg\.?)(?: price)?:? ?\$([\d,]+(?:\.\d\d)?)"), ("off", r".*?(\d+) percent savings|-(\d+)%"),
            ("stars", r"(?:Rating:? )?(\d(?:\.\d+)?)(?: stars?)? out of (?:5 stars|5|\d+ reviews?).*"), ("many", r"\(?([\d,]+)\)? (?:global )?(?:reviews?|ratings?)|.* out of ([\d,]+) reviews?.*|.*? with ([\d,]+) reviews?.*"),
            ("stock", r"(In stock(?: online)?|Only \d+ left in stock.*|Only \d+ left.*|Currently unavailable.*|Out of stock.*|Temporarily out of stock.*|Sold out.*|Usually ships within .+)\.?"), ("delivery", r"((?:FREE |Free )?(?:delivery|shipping),? .{4,60}|Get it (?:by|as soon as|today|tomorrow).{0,40}|Arrives (?:by )?.{3,40}|Ships (?:by|within) .{3,40})"),
            ("brand", r"Visit the (.+) Store|Brand: (.+)"), ("seller", r"(?:Ships from and sold by|Shipped and sold by|Sold and shipped by|Sold by) (.+?)\.?"), ("returns", r"(FREE (?:returns?|refund).*|Free (?:\d+-day )?returns?.*|.*\breturnable\b.*|\d+-day returns?.*|Eligible for return.*)"),
        ):
            match = re.fullmatch(form, name, re.I)
            got = match and next(filter(None, match.groups()), "")
            if got and (fact not in found or fact == "returns" and len(got) > len(found["returns"])):
                found[fact] = got
        if name.lower() == "prime":
            found["prime"] = True
    for fact in ("price", "was"):
        if fact in found:
            found[fact] = float(found[fact].replace(",", ""))
    if "price" in found:
        found["most"] = found["price"]
    return found


# ---------------------------------------------------------------- saying it


def dollars(price):
    return f"${price:,.2f}".replace(".00", "")


def say_video(what, seen):
    who, length, at = seen.get("who"), seen.get("length"), seen.get("at")
    if what == "length" and length:
        return f"It's {in_time(length)} long."
    if what == "left" and length and at is not None:
        return f"{in_time(max(0, length - at))} left."
    if what == "who" and who:
        return f"It's by {who}" + (f", with {seen['subscribers']} subscribers." if seen.get("subscribers") else ".")
    if what == "views" and seen.get("views"):
        return f"It has {seen['views']} views."
    if what == "likes" and seen.get("likes"):
        return f"{seen['likes']} people like it."
    if what == "when" and seen.get("when"):
        return f"It was posted {in_ago(seen['when'])}."
    if what == "subscribers" and seen.get("subscribers"):
        return f"{who or 'This channel'} has {seen['subscribers']} subscribers."
    if what == "title" and seen.get("title"):
        return f"It's \u201c{seen['title']}\u201d" + (f", by {who}." if who else ".")
    return ""


def say_item(what, seen):
    price, was = seen.get("price"), seen.get("was")
    cost = price and (f"{dollars(price)} to {dollars(seen['most'])}" if seen.get("most", price) > price else dollars(price))
    down = f", down from {dollars(was)}" if price and was and was > price else ""
    if what == "price" and price:
        return f"It's {cost}{down}."
    if what == "sale" and price:
        return f"Yes. It's {cost}{down}. That's {round(100 * (1 - price / was))}% off." if down else f"It doesn't look like it. It's {cost}."
    if what == "reviews" and seen.get("stars"):
        return f"It has {seen['stars']} stars" + (f" from {seen['many']} reviews." if seen.get("many") else ".")
    if what == "stock" and seen.get("stock"):
        stock = seen["stock"]
        few = re.match(r"only (\d+) left", stock, re.I)
        return f"Only {few[1]} left in stock." if few else "It's in stock." if re.match(r"in stock", stock, re.I) else "It's unavailable right now." if re.match(r"currently unavailable", stock, re.I) else "It's out of stock." if re.match(r"(?:temporarily )?out of stock|sold out", stock, re.I) else "You can order it before it's out." if stock == "Preorder" else f"{stock.rstrip('.')}."
    if what == "delivery" and seen.get("delivery"):
        return re.sub(r"^FREE\b", "Free", seen["delivery"]).rstrip(".") + "."
    if what == "brand" and seen.get("brand"):
        return f"It's made by {seen['brand']}."
    if what == "seller" and seen.get("seller"):
        return f"It's sold by {seen['seller']}."
    if what == "returns" and seen.get("returns"):
        return re.sub(r"^FREE\b", "Free", seen["returns"]).replace("refund/replacement", "refund or replacement").rstrip(".") + "."
    if what == "prime" and seen.get("prime"):
        return "Yes, it's on Prime."
    if what == "title" and seen.get("title"):
        return f"It's \u201c{re.split(r' [(|,]|, ', seen['title'])[0][:90]}\u201d."
    return ""


def say_recipe(what, number, seen):
    if what == "time" and (seen.get("all") or seen.get("cook") or seen.get("prep")):
        whole = seen.get("all") or seen.get("cook", 0) + seen.get("prep", 0)
        parts = " and ".join(filter(None, (f"{in_time(seen['prep'] * 60)} to prepare" if seen.get("prep") else "", f"{in_time(seen['cook'] * 60)} to cook" if seen.get("cook") else "")))
        return f"{in_time(whole * 60)} in all" + (f": {parts}." if parts and parts.count(" to ") == 2 else ".")
    if what == "serves" and seen.get("serves"):
        return f"It makes {seen['serves']} servings."
    if what == "calories" and seen.get("calories"):
        return f"{seen['calories']} calories a serving."
    if what in IN_IT:
        much = re.match(r"([\d.,]+)\s*(m?g|grams?|milligrams?)?", (seen.get("food") or {}).get(what, ""), re.I)
        return f"{much[1]} {'milligrams' if (much[2] or 'g').lower().startswith('m') else 'grams'} of {what} a serving." if much else ""
    if what == "reviews":
        return say_item("reviews", seen)
    if what == "title" and seen.get("title"):
        return f"It's \u201c{seen['title']}\u201d."
    steps = seen.get("steps") or []
    if what == "heat":
        heat = re.search(r"\b(\d{3})\s?(?:\u00b0|degrees|deg)", " ".join(steps), re.I)
        return f"{heat[1]} degrees." if heat else ""
    if what == "ingredients" and seen.get("ingredients"):
        return "\n".join([seen["title"], *seen["ingredients"][:30]])
    if what == "steps" and steps:
        return "\n".join([seen["title"], *(f"{at}. {step}" for at, step in enumerate(steps[:20], 1))])
    if what == "step" and steps:
        if number > len(steps):
            return "That was the last step."
        step = re.sub(r"\s*\(\d+ degrees C\)", "", steps[number - 1])
        return f"Step {number} of {len(steps)}: {step}" + (" That's the last one." if number == len(steps) else "")
    return ""


def say_story(what, seen, words, now):
    if what == "author" and seen.get("author"):
        return f"It's by {seen['author']}."
    if what == "title" and seen.get("title"):
        return f"It's \u201c{seen['title']}\u201d."
    if what == "reading" and words:
        minutes = max(1, round(words / 230))
        return f"About {minutes} minute{'' if minutes == 1 else 's'} to read. It's {words:,} words."
    if what == "when" and seen.get("when"):
        try:
            when = datetime.fromisoformat(seen["when"].replace("Z", "+00:00"))
        except ValueError:
            return f"It was published {seen['when'][:10]}." if re.match(r"\d{4}-\d\d-\d\d", seen["when"]) else ""
        when = when.astimezone() if when.tzinfo else when
        days = (datetime.fromtimestamp(now).date() - when.date()).days
        day = "today" if days == 0 else "yesterday" if days == 1 else f"{days} days ago, on {when:%B} {when.day}" if 1 < days < 14 else f"on {when:%B} {when.day}, {when.year}"
        clock_ = f" at {when.hour % 12 or 12}:{when:%M} {'AM' if when.hour < 12 else 'PM'}" if len(seen["when"]) > 10 and days < 2 else ""
        return f"It was published {day}{clock_}."
    return ""


# ---------------------------------------------------------------- on the Mac


def do(target):
    """Answers it. False when the page doesn't say, and then it's one for Claude."""
    import safari
    import spots
    import videos

    what, number, _ = target
    tab = safari.front_tab()
    kind = tab and kind_of(tab["address"], tab["title"])
    if not kind:
        return False
    said, source = "", safari.page_source(tab)
    if kind == "video":
        if what == "left":
            videos.where_it_is()  # its clock is only right once she's been to the bar
        seen = {**from_youtube(source, tab["address"]), **a_video([thing.name for thing in spots.look(lambda thing: re.search(r"^more actions$", thing.name, re.I) and what not in ("left", "length"), 2.0)], tab["title"])}
        said = say_video(what, seen)
    elif kind == "item":
        said = say_item(what, from_the_page(source, "Product", tab["title"]))
        said = said or say_item(what, an_item([thing.name for thing in spots.look(seconds=2.5)], tab["title"]))
    elif kind == "recipe":
        seen = from_the_page(source, "Recipe", tab["title"])
        said = say_recipe(what, number, seen)
        if said and what in ("step", "steps"):
            STEP.clear()
            STEP.update(page=tab["address"], at=number if what == "step" else 0, time=time.time())
    if not said and kind in ("story", "recipe") and what in ("author", "when", "title", "reading"):
        seen = from_the_page(source, "Article", tab["title"])
        words = len(re.findall(r"\w+", safari.page_words(tab))) if what == "reading" else 0
        said = say_story(what, seen, words if words > 120 else 0, time.time())
    if not said:
        return False
    return tell_you(said)


def can_tell(tab):
    """(what's up, how many things she could tell you about it), for the self-check. What they are stays on the page."""
    import safari
    import spots

    on_the_screen = lambda: [thing.name for thing in spots.look(seconds=2.5)]
    if spots.is_place(tab["address"]):
        return "a place on the map", len(spots.read(on_the_screen()))
    if spots.is_list(tab["address"]):
        return "a list of places", len(spots.the_rows(3))
    kind = kind_of(tab["address"], tab["title"])
    if not kind:
        return "", 0
    source = safari.page_source(tab)
    if kind == "video":
        seen = {**from_youtube(source, tab["address"]), **a_video(on_the_screen(), tab["title"])}
    elif kind == "item":
        seen = {**an_item(on_the_screen(), tab["title"]), **from_the_page(source, "Product", tab["title"])}
    else:
        seen = from_the_page(source, "Recipe" if kind == "recipe" else "Article", tab["title"])
    return {"video": "a video", "item": "something in a store", "recipe": "a recipe", "story": "an article"}[kind], sum(1 for value in seen.values() if value)


DOES = {}  # voice.py sends "fact" here itself, so that what a page doesn't say can go to Claude
