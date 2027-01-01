"""What she knows about herself and what's going on.

    You: "What did you just do?"      You said "Pull up Nvidia", so I pulled up a chart of NVDA.
    You: "Why did you do that?"       I heard "Open nerd bullet", so I searched Google for "nerd bullet". ...
    You: "How often do you get it right?", "What page is this?", "Is Spotify open?", "Are you recording me?"

What you've asked her is only kept while she's running, and never written down. Said to Claude, all of these are for Claude, unless her name is in it.
"""

import json
import re
import subprocess
import time
from collections import deque
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, unquote_plus, urlparse

import controls

HERE = Path(__file__).resolve().parent
TIMES, MISSED = HERE / "times.txt", HERE / "missed.txt"
KEPT = globals()  # this survives when Shannon picks up new versions of its files
LATELY = KEPT.get("LATELY", deque(maxlen=60))  # {"when": 1767052800.0, "said": "Pull up Nvidia", "did": ("url", "https://..."), "went": "done"}, the latest one last
SINCE = KEPT.get("SINCE", time.time())  # when she started
AT_ONCE = 8

NEW = [  # what's new, newest first. test_aware.py tries every example
    "Music by name plays in your Spotify app: \u201cput on some Morgan Wallen\u201d, then \u201cplay something like this\u201d. And \u201cplay the newest Rick Shiels video\u201d goes straight to it",
    "With a chart up: \u201chow far are we from 200?\u201d. With a page up: \u201cshare this on LinkedIn\u201d. And \u201ctext mom and ask what time dinner is\u201d is written the way you'd send it",
    "Your tabs: \u201cwhat tabs do I have open?\u201d gives you a numbered list, then \u201cthe LinkedIn one\u201d or \u201cclose 3 and 5\u201d. And \u201cwhich tab is that sound coming from?\u201d, then \u201cmute it\u201d",
    "Ask, and I'll open it and tell you: \u201chow's the market doing?\u201d, \u201chow's my LinkedIn post doing?\u201d, \u201cwhat are the biggest gainers today?\u201d",
    "The numbers that move the market: \u201cany red folder news tomorrow?\u201d, \u201cwhen's CPI?\u201d, \u201cwhat did jobless claims come in at?\u201d",
    "The sites you live in: \u201cwho viewed my LinkedIn profile?\u201d, \u201cgo to my GitHub repos\u201d, \u201cshow me next week on Forex Factory\u201d, \u201cfind finance internships near Boston\u201d",
    "With a video up on YouTube: \u201cskip to the part about putting\u201d, \u201cwhat are the chapters?\u201d, \u201cloop this\u201d, \u201cput it in 1080p\u201d. Ask Claude \u201cwhat did he say about grip?\u201d, and it gets what's said in it",
    "Ask me about places: \u201cwhat time does Costco close?\u201d. Or \u201cfind coffee near me\u201d, then \u201cwhich one has the best reviews?\u201d, then \u201ctake me to the best one\u201d",
    "Ask what the page says: \u201chow long is this video?\u201d, \u201chow much is it?\u201d, \u201cwho wrote this?\u201d, or \u201cwhat are the ingredients?\u201d and then \u201cwhat's the first step?\u201d with a recipe up",
    "Pick what's on the page: \u201clook up putting drills\u201d, then \u201cthe second one\u201d, then \u201cthe next one\u201d",
    "I follow along: \u201clook up Scottie Scheffler\u201d, then \u201cpictures of him\u201d, then \u201cnow on YouTube\u201d",
    "After \u201cnext tab\u201d, say \u201cthree more times\u201d. After \u201cturn it down\u201d, say \u201cput it back\u201d",
    "Ask me about me: \u201cwhat did you just do?\u201d, \u201cwhy did you do that?\u201d, \u201cwhat have I asked you today?\u201d",
    "I know more than 9,000 names by ear: \u201clook up Nikola Jokic\u201d",
    "Got you wrong? Say \u201cno\u201d, and pick from a list of what else it could have been: \u201ctwo\u201d",
    "Talk without holding the key: tap right Option twice, or say \u201cfree flow\u201d",
    "\u201cWhat can I say here?\u201d shows what works in the app or site you're in",
    "\u201cWhat's the price?\u201d reads it off the chart, and \u201ctell me when it hits 200\u201d keeps an eye on it",
    "\u201cWhenever I open Zoom, pause the music\u201d: things that happen when something else does",
]
PRIVATE = ("I only listen while you hold the key, or while free flow is on. Your voice is turned into words on this Mac, and the sound isn't kept, apart from what you read out loud to teach me your voice. "
    "What you ask Claude goes to Claude. I also keep a short list of what I got wrong, and that stays on this Mac too.")
CANNOT = ("I never buy, book, send, post or delete anything: I get it ready and the last click is yours. I keep my hands off trading, banking and checkout pages, Terminal, and anything with a password in it. "
    "And when a question takes some thinking, I give it to Claude.")

# ---------------------------------------------------------------- what you're asking

LATER = r"(?: (?:just now|right now|now|then|there|that time|this time|just then|a (?:second|moment|minute) ago|exactly|again))*"
SO_FAR = r"(?: (?:today|so far|lately|recently|earlier|before|this (?:morning|afternoon|evening|week)|tonight|yet|since (?:this morning|i got here|lunch)|already))*"
OPENS = r"(?:(?:hey|wait|so|ok|okay|and|uh|um|shannon|hold on|sorry|huh|hmm|well|but|please|can you tell me|tell me|do you know|remind me)[\s,]+)*"
QUESTIONS = [(re.compile(f"{OPENS}(?:{said})", re.I), means) for said, means in (
    (rf"what(?:'d| did| have| are|'ve|'re) you (?:just |even )?(?:do|done|did|doing)(?: (?:to|with|on) (?:it|that|this|my (?:mac|computer|screen)))?{LATER}|what you (?:just )?did{LATER}|what did (?:that|it|this) (?:just )?do|"
     rf"what (?:just )?happened{LATER}|what was that (?:that )?you (?:just )?did", ("did", "")),
    (rf"(?:what(?:'d| did| do) you (?:just )?(?:hear|think i(?: just)? said|understand|make of that)(?: me)?(?: say)?(?: (?:from|out of) (?:that|me))?|what(?:'d| did) i (?:just )?say|what was it (?:that )?you heard|what (?:was it )?(?:that )?i (?:just )?said|"
     rf"did you (?:even )?hear (?:me|that|what i said)(?: (?:right|correctly|wrong|say (?:it|that)))?|do you remember what i (?:just )?said){LATER}", ("heard", "")),
    (rf"why(?:'d| did| would| are| were) you (?:just )?(?:do|doing|open|opening|close|closing|play|pull|go|search|searching|click|say|type|press|look|switch|start|stop|put|take|show|change|turn|scroll|send|ask|pick|choose)(?: (?:on|up|to|for|down|off|over|out|back|away|at|in))?"
     rf"(?: (?:that|it|this|those|them|me that|to claude|claude|(?:that|this|the) (?:page|tab|app|site|video|song|window|chart|one|thing)))?(?: (?:up|down|off|on|to|for|to claude|away|instead))*{LATER}|why did (?:that|it|this) (?:just )?(?:happen|open|close|pop up|come up)|"
     rf"what made you (?:do|open|think) (?:that|it|this)|how come you (?:just )?(?:did|opened|closed|played|searched for|went to) (?:that|it|this)", ("why", "")),
    (rf"did (?:that|it) (?:just |actually |really )?work{LATER}|(?:did you (?:actually |just )?(?:do|get|catch|finish|understand)(?: (?:it|that|all (?:of )?that|what i said))?|(?:are )?you (?:all )?(?:done|finished)(?: with (?:that|it))?(?: yet)?|have you (?:done|finished) (?:it|that)(?: yet)?){LATER}", ("worked", "")),
    (rf"(?:show me |list |tell me |what's |what is )?(?:what|everything|all the things|the things|all|anything) (?:all )?(?:(?:have|did|'ve|'d) )?(?:i(?:'ve| have)? (?:ask(?:ed)?|told|tell|said|say)(?: (?:you|to you))?|you(?:'ve| have)? (?:done|did|do))(?: (?:to do|for me|about))?{SO_FAR}|"
     rf"what (?:have|did|'ve) i (?:all )?(?:ask(?:ed)?|told|tell)(?: you)?(?: to do| for| about)?{SO_FAR}|what have you done(?: for me)?(?: (?:today|so far|lately|recently|this (?:morning|afternoon|evening|week)))+|"
     rf"(?:what (?:was|were|is|are)|show me|list|what's) (?:my|the|your) (?:(?:last|latest|recent|previous|past) )?(?:(?:few|couple(?: of)?|two|three|four|five|ten|\d+) )?(?:commands?|requests?|thing i asked you|things i asked you|thing i said to you|things i said to you)(?: to do)?{SO_FAR}", ("today", "")),
    (rf"how am i doing with you{SO_FAR}|how (?:accurate|good|reliable|right|well) (?:are|have|do|did|were) you(?: (?:been|do|doing))?(?: (?:at )?(?:hear|hearing|understand|understanding|get|getting)(?: (?:me|people|what i say|my voice))?(?: (?:right|out))?)?(?: with my voice)?{SO_FAR}|"
     rf"how (?:often|much of the time) (?:do|are|did|have) you (?:(?:get|got|gotten|hear|understand|understood|been) ?(?:it|me|things|that|everything)? ?)?(?:right|wrong|accurate|correct)?{SO_FAR}|what(?:'s| is) your (?:accuracy|success rate|hit rate|error rate|track record|score|batting average)|"
     rf"how (?:many|much)(?: (?:of (?:them|those|my (?:commands|requests))|times|things|commands|requests))? (?:have|did|do) you (?:(?:gotten|get|got) (?:right|wrong)|miss|missed|messed up|mess up){SO_FAR}", ("right", "")),
    (rf"(?:show me |list |tell me )?what(?: all)?(?: do| did| have|'ve| things do| things did)? you(?:'ve)? (?:always |keep |keep on |usually |still |just )?(?:(?:get|getting|got|gotten) wrong|miss|missed|missing|(?:mess|messing|messed) up(?: on)?|screwed up){SO_FAR}|"
     rf"(?:show me |list |what are |what were |read me )?(?:all )?your (?:mistakes|misses|errors|mess[- ]?ups)(?: (?:from|for))?{SO_FAR}|what (?:do|did) you (?:have|struggle|need)(?: (?:trouble|a hard time|problems|issues|help))? with|what don't you (?:get|understand)", ("wrong", "")),
    (r"what do you (?:know|remember|have saved|have written down|have|keep) (?:about|on) me|what have you (?:learned|picked up|saved|remembered|noticed|figured out) (?:about|on) me|"
     r"what do i (?:use|ask (?:you )?for|look at|open|pull up|look up|say|ask(?: you)?|do) (?:the )?most(?: (?:often|with you|for))?|who do you think i am", ("me", "")),
    (r"(?:which|what) (?:mic|microphone|input)(?: (?:are you|am i|is (?:it|this|that|shannon)))?(?: (?:using|on|listening (?:to|on|with|through)|picking up|talking into))?(?: (?:right )?now)?|is (?:my|the|your|this) (?:mic|microphone) (?:on|working|muted|picking me up|okay|ok|good|connected)|"
     r"are you (?:using|listening (?:through|with|on|to)|on|hearing me (?:through|on|with)) (?:my |the )?(?:air ?pods|headphones|headset|ear ?buds|(?:mac(?:book)?(?:'s)?|laptop(?:'s)?|computer(?:'s)?|built[- ]in|internal) mic(?:rophone)?)(?: mic(?:rophone)?)?", ("mic", "")),
    (rf"(?:what|which) (?:app|program|application|window)(?: (?:am i|are we|is|do i have)(?: (?:in|on|using|looking at|this|that|open|in front|up|front|it))*)?{LATER}|what am i in{LATER}", ("app", "")),
    (rf"(?:what|which)(?:'s)? (?:is )?(?:web ?page|page|site|website|web ?site|tab|article) (?:am i on|are we on|am i looking at|is (?:this|that|it|open|up)(?: open| up)?|do i have (?:open|up)){LATER}|what(?:'s| is) (?:the (?:name|title) of )?this (?:web ?page|page|site|website|tab|article)(?: called)?{LATER}", ("page", "")),
    (r"how long have you been (?:running|on|up|awake|going|open|listening)|when did you (?:start(?: up)?|wake up|turn on|come on|last (?:start|restart))", ("since", "")),
    (r"what (?:can't|cannot|can you not|won't|will you not|aren't|are) you (?:(?:not )?(?:allowed|able) to )?(?:do|touch)(?: for me)?|is there anything (?:that )?you (?:can't|cannot|won't)(?: do)?|what(?:'s| is) off[- ]limits(?: (?:for|to) you)?|what are your (?:limits|limitations|rules)|"
     r"do you (?:have|follow) (?:any )?(?:limits|limitations|rules)", ("cannot", "")),
    (r"are you (?:always |still |constantly |secretly )?(?:recording|listening to|watching|spying on|taping|tracking)(?: (?:me|us|everything|this|what i say|all the time|all day))*|are you (?:always|constantly) (?:listening|recording|on)|are you listening (?:all the time|24/7|all day|even when .+)|"
     r"do you (?:ever )?(?:record|save|store|keep|share|sell|upload|send)(?: (?:me|us|my voice|my recordings?|recordings?(?: of me)?|what i say|everything i say|my data|my (?:audio|words)|any of (?:this|it))(?: (?:anywhere|to anyone|somewhere))?)|"
     r"where does (?:my voice|my data|what i say|the (?:audio|recording)|my audio|it all) go|is (?:this|that|what i say|my voice|talking to you) (?:private|safe|secure|recorded|being recorded|saved)|who (?:can|else can) hear (?:me|this|what i say)|(?:can|does|do) (?:anyone|anybody|someone|people|apple|anthropic) (?:else )?hear (?:me|this|what i say)|"
     r"how private (?:is this|are you)|is my voice (?:being )?(?:recorded|saved|stored|sent anywhere)", ("private", "")),
    (r"what(?:'s| is) new (?:with you|in (?:this|the (?:new|latest|last)|your (?:new|latest|last)) (?:version|update|one)|about you|in shannon|with shannon)|what can you do now that you (?:couldn't|could not)(?: do)?(?: before)?|what new (?:things|stuff) can you do(?: now)?|"
     r"what did (?:the|your|this) (?:last|latest|new|newest) (?:update|version) (?:do|add|change|bring|fix)|what(?:'s| is| has)? ?(?:changed|different)(?: (?:about|with|in)) (?:you|shannon)|what (?:have|did) you (?:learned|learn|added|add) (?:lately|recently|in the last update)|show me what's new(?: with you)?", ("new", "")),
    (r"(?:is|are) (?:my |the )?(?:air ?pods?(?: (?:pro|max))?)(?: (?:pro|max))? (?:connected|on|paired|working|hooked up)(?: (?:to (?:my|this|the) (?:mac|computer|laptop)|right now))*", ("bluetooth", "airpods")),
    (r"is (?:my |the )?(?:mac's |computer's )?bluetooth (?:on|off|working|connected)(?: right now)?|what(?:'s| is| do i have) (?:connected|paired|hooked up)(?: (?:to|over|on|via|with|by) (?:my |this |the )?(?:bluetooth|mac|computer|laptop))?(?: (?:over|on|via|by) bluetooth)?|"
     r"(?:what|which) (?:bluetooth )?(?:devices?|things?) (?:is|are|do i have) (?:connected|paired|on)(?: (?:to|over|on|via|by) (?:my |this |the )?(?:bluetooth|mac|computer|laptop))?", ("bluetooth", "")),
    (r"(?:is|am i (?:in|on)|do i have|is it (?:in|on)) (?:my |the |on )?(?:do not disturb|dnd|focus(?: mode)?)(?: (?:on|off|mode|enabled|turned on|right now|still))*", ("focus", "")),
)]
ANSWERED = [(re.compile(f"{OPENS}(?:{said})", re.I), action) for said, action in (  # Shannon has these already, asked another way
    (r"(?:do i have|are there|is there|have i got|have i)(?: (?:any|a|got|set))* timers?(?: (?:on|running|going|set|left|up|right now|still))*|(?:what|which|how many) timers?(?: (?:do i have|are|have i(?: got| set)?|is))?(?: (?:on|running|going|set|there|left))*|(?:is|are) (?:my|the) timers? (?:still )?(?:on|running|going|set)", ("timers", "left")),
    (r"(?:what|which|how many) alarms?(?: (?:do i have|are|have i(?: got| set)?|did i set))?(?: (?:on|set|there|for (?:today|tomorrow|tonight)))*|(?:do i have|have i got|are there|is there|did i set)(?: (?:any|an|a))* alarms?(?: (?:on|set|for (?:today|tomorrow|tonight|the morning)))*|"
     r"(?:what time|when)(?:'s| is| does| will| did i set)? (?:my|the) alarm(?: (?:for|set for|set|go off|going off|supposed to go off|on))*|is (?:my|the) alarm (?:on|set)(?: for .+)?", ("list", ("read", "reminders", None))),
    (r"(?:what|which)(?: (?:text|words?|part))?(?: did i| do i have| have i| i|'s| is|'ve i)(?: just)? ?(?:highlighted|highlight|selected|select)(?: (?:here|right now|now|there))*", ("read", "selection")),
    (r"(?:what|which) (?:version|kind|type) of (?:my |the )?(?:mac ?os|mac o\.?s\.?(?: x)?|os|operating system|software|mac|computer|laptop)(?: (?:do i have|am i (?:on|using|running)|is this|is my (?:mac|computer)(?: (?:on|running))?|does (?:this|my) (?:mac|computer) have|have i got))?|"
     r"how much (?:memory|ram) (?:do i have|does (?:my|this) (?:mac|computer|laptop) have|is in (?:my|this) (?:mac|computer|laptop)|have i got)(?: on (?:my|this) (?:mac|computer|laptop))?|how old is my mac ?os", ("answer", ("about", ""))),
    (r"what(?:'s| is| apps? (?:is|are)|(?: app)? uses?) (?:using|eating|taking|hogging|up)(?: up)? (?:the most |all (?:of )?(?:my |the )?|so much (?:of my )?|most of my |my |the )?(?:memory|ram)(?: (?:right now|on my mac|up))*", ("answer", ("busy", "memory"))),
    (r"(?:why is|why's|what(?:'s| is) making|how come) (?:my|this|the) (?:mac|computer|laptop|macbook|fan)(?: is)? ?(?:so |getting |running |this |really |on |going |still )*(?:hot|warm|loud|noisy|overheating|burning up|on|going|spinning)?(?: (?:right now|today|lately))*", ("answer", ("busy", ""))),
    (rf"how (?:fast|quick|slow|responsive|speedy) (?:are|have|were) you(?: been)?{SO_FAR}|why are you (?:being |so |running |getting |this |taking )*(?:slow|slower|long|lagging|laggy){SO_FAR}|are you (?:getting |running |being )+(?:faster|slower|quicker|slow|laggy){SO_FAR}|"
     rf"how long (?:(?:do|did) you take|(?:does|did) it take you|do you need)(?: to (?:answer|respond|reply|hear me|do (?:something|things|stuff|it|that)|react))?{SO_FAR}|what(?:'s| is) taking you so long", ("speed", None)),
)]
IS_OPEN = re.compile(OPENS + r"(?:is (?!there\b)(?P<a>[\w' .+&-]{2,30}?)(?: (?:already|still|currently))? (?:open|running|up|launched)|(?:do i have|have i got|is there) (?:(?:any|a|an) )?(?:tabs? (?:of|for|on) )?(?P<b>[\w' .+&-]{2,30}?)(?: tabs?)?(?: (?:already|still))? (?:open|running|up))(?: (?:right now|now|already|still|on my (?:mac|computer|laptop)|in a tab|somewhere))*", re.I)


ROUNDABOUT = re.compile(rf"{OPENS}(?:(?:can|could|would) you )?(?:tell me|do you know|show me|let me know|i(?:'d like| want| need|'m trying) to (?:know|see|figure out)|i wanna know|i(?:'m| was| am)? wonder(?:ing)?|remind me)[\s,]+"
    r"(?:(?P<if>if|whether) (?P<n>.+?) (?P<be>is|are) (?P<how>.+)|(?P<w>(?:what|which|how|why|where|when)(?: [\w-]+){0,2}?) (?P<who>i|you|this|that|it|we)(?P<v>'m|'re|'s|'ve| am| are| is| have| did| do)(?: (?P<rest>.+))?)", re.I)
VERB = {"'m": "am", "'re": "are", "'s": "is", "'ve": "have"}


def straight(said):
    """"Do you know what site this is" -> "what site is this", and "can you tell me if Spotify is open" -> "is Spotify open"."""
    match = ROUNDABOUT.fullmatch(said)
    if not match:
        return ""
    if match["if"]:
        return f"{match['be']} {match['n']} {match['how']}"
    verb = match["v"].strip().lower()
    return " ".join(filter(None, (match["w"], VERB.get(verb, verb), match["who"], match["rest"])))


def something_new():
    """True the first time she starts with something new to tell you."""
    import scripts

    latest = re.sub(r"\W+", " ", NEW[0]).strip()[:60]
    if scripts.settings().get("told") == latest:
        return False
    scripts.remember(told=latest)
    return True


def asked(text, by_name=False):
    """("aware", ("did", "")) when it's a question about her or what's in front of you, and None otherwise."""
    if len(text.split()) > 16 or not by_name and (controls.SHOWING or not controls.FRONT["app"] or controls.CLAUDE_APP.search(controls.FRONT["app"])):
        return None  # it's Claude you're talking to, or Claude's answer you're talking about
    said = re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!")
    said = re.sub(r"[,.?!]+(?= )", ",", said)
    if by_name and re.fullmatch(r"what(?:'s| is) new", said, re.I):
        return "aware", ("new", "")
    for asks in filter(None, (said, straight(said))):
        for pattern, means in QUESTIONS:
            if pattern.fullmatch(asks):
                just_now = LATELY and time.time() - LATELY[-1]["when"] < 45
                return ("aware", means) if just_now or not re.search(r"\byou doing\b", asks, re.I) or by_name else None  # "what are you doing?" when nothing's happened is small talk
        for pattern, action in ANSWERED:
            if pattern.fullmatch(asks):
                return action
        there = IS_OPEN.fullmatch(asks)
        name = there and an_app_or_a_site(there["a"] or there["b"])
        if name:
            return "aware", ("open", name)
    return None


def an_app_or_a_site(name):
    """"Spotify", "youtube", or "" when it isn't one, or when it could be a store: "is Costco open?" is about its hours."""
    import commands
    import shopping

    app = commands.app_named(name)
    if app:
        return app
    site = commands.simple_name(name)
    return site if site in commands.SITES and shopping.squeeze(name) not in shopping.KNOWN and site not in ("google",) else ""


# ---------------------------------------------------------------- what she did, in words


def note(said, did=None, went="done"):
    """Keeps what you asked for and how it went, for as long as she's running. went: "done", "failed", "claude" or "asked"."""
    if did and did[0] in ("aware", "answer") and went == "done":
        return  # you were only asking
    LATELY.append({"when": time.time(), "said": said, "did": did, "went": went})


def by_claude(did):
    """Claude just did this with her hands, about the last thing you asked."""
    if LATELY and LATELY[-1]["went"] == "claude" and time.time() - LATELY[-1]["when"] < 900:
        LATELY[-1].setdefault("then", []).append(did)


LEANS_ON = re.compile(r"\b(?:it|that|this|those|these|them|they|their|he|she|him|her|his|there|one|ones|the same|another|more|instead|again|else|any|both|either|which)\b(?! (?:is|are) (?:a|an|the)\b)|^(?:and|or|but|also|then|why|how come|what about|how about|so)\b", re.I)
OPENED = {"url", "urls", "spotify", "app", "tab"}  # what you told her to write down stays between you and her


def just_before(text):
    """A line for Claude about the last thing she did, when what you're asking him leans on it: "which one of those is best?"."""
    last = LATELY[-1] if LATELY else None
    if not last or last["went"] != "done" or not last["did"] or time.time() - last["when"] > 120 or not LEANS_ON.search(text) or controls.CLAUDE_APP.search(controls.FRONT["app"]):
        return ""
    steps = last["did"][1] if last["did"][0] == "steps" else [last["did"]]
    did = in_words(last["did"])
    return f"(Just before this I told Shannon \u201c{last['said']}\u201d, and she {did}.)" if did and {kind for kind, _ in steps} <= OPENED else ""


GOOGLE = {"mail": "Gmail", "calendar": "Google Calendar", "drive": "Google Drive", "news": "Google News", "maps": "Google Maps", "translate": "Google Translate", "photos": "Google Photos", "keep": "Google Keep", "meet": "Google Meet", "scholar": "Google Scholar"}
TWO_OF_THEM = {"music.youtube": "YouTube Music", "tv.youtube": "YouTube TV", "music.apple": "Apple Music", "tv.apple": "Apple TV", "music.amazon": "Amazon Music", "studio.youtube": "YouTube Studio"}
WRITTEN = {"youtube": "YouTube", "cnbc": "CNBC", "tradingview": "TradingView", "linkedin": "LinkedIn", "github": "GitHub", "ebay": "eBay", "tiktok": "TikTok", "espn": "ESPN", "gmail": "Gmail", "bestbuy": "Best Buy", "homedepot": "Home Depot", "wsj": "the Wall Street Journal",
    "nytimes": "the New York Times", "marketwatch": "MarketWatch", "stockanalysis": "Stock Analysis", "openai": "OpenAI", "chatgpt": "ChatGPT", "imdb": "IMDb", "pgatour": "PGA Tour", "golfwrx": "GolfWRX", "finviz": "Finviz", "seekingalpha": "Seeking Alpha", "x": "X", "tdameritrade": "TD Ameritrade",
    "apnews": "AP News", "wikipedia": "Wikipedia", "barchart": "Barchart", "forexfactory": "Forex Factory", "samsclub": "Sam's Club", "traderjoes": "Trader Joe's", "lowes": "Lowe's", "macys": "Macy's", "kohls": "Kohl's", "dickssportinggoods": "Dick's Sporting Goods", "barnesandnoble": "Barnes & Noble"}


def known_site(page):
    """"YouTube" for https://www.youtube.com/watch?v=abc. "" for a site she doesn't know the name of."""
    return site_name(page, guess=False)


def site_name(page, guess=True):
    """"YouTube" for https://www.youtube.com/watch?v=abc. guess: a site she doesn't know is called by its address."""
    import names

    parts = urlparse(page)
    host = re.sub(r"^(?:www|m|smile|en|old|app)\.", "", parts.netloc.lower())
    pieces = host.split(".")
    if ".".join(pieces[:2]) in TWO_OF_THEM:
        return TWO_OF_THEM[".".join(pieces[:2])]
    if pieces[-2:-1] == ["google"]:
        docs = {"document": "Google Docs", "spreadsheets": "Google Sheets", "presentation": "Google Slides", "forms": "Google Forms"}
        return docs.get(parts.path.strip("/").split("/")[0], "Google Docs") if pieces[0] == "docs" else "Google Maps" if parts.path.startswith("/maps") else GOOGLE.get(pieces[0], "Google")
    base = pieces[-2] if len(pieces) > 1 else host
    base = pieces[-3] if base in ("co", "com", "org") and len(pieces) > 2 else base
    if not guess and base not in WRITTEN and base not in names.ready()["known"]:
        import commands

        guess = base in commands.SITES
    return WRITTEN.get(base) or names.ready()["known"].get(base) or ("" if not guess else base.upper() if len(base) <= 3 else base.capitalize())


THE_BEST = {"rated": "best rated", "reviewed": "most reviewed", "cheapest": "cheapest", "priciest": "most expensive", "open": "first open", "latest": "latest open"}


ASKS = ("search_query", "q", "k", "_nkw", "query", "keyword", "keywords", "searchTerm", "searchterm", "search_term", "search", "st", "s", "text", "term", "Ntt", "find_desc")
SPOTS = {"hours": "looked up the hours", "open": "checked if it's open", "closes": "looked up when it closes", "opens": "looked up when it opens", "number": "got the phone number", "address": "got the address", "stars": "looked at the reviews", "busy": "checked how busy it is", "price": "looked up what it costs", "kind": "looked up what sort of place it is", "website": "opened the website",
    "menu": "opened the menu", "reviews": "opened the reviews", "pictures": "opened the photos", "call": "got the call ready", "copy": "copied it", "best": "compared the places on the map", "ones open": "checked which ones are open", "names": "showed you the list", "how many": "counted what's on the list"}
ON_THE_MAC = {  # {the kind: what it did, or how to say it from the details}
    "fact": lambda what: "read you a step of the recipe" if what[0] == "step" else "looked that up on the page",
    "spot": lambda what: f"checked if they have {what[1]}" if what[0] == "has" else SPOTS.get(what[0], "looked that up"),
    "volume": lambda what: {"mute": "muted it" if what[1] else "turned the sound back on", "set": f"set the volume to {what[1]}"}.get(what[0], "turned it down" if isinstance(what[1], (int, float)) and what[1] < 0 else "turned it up"),
    "media": lambda what: {"pause": "paused it", "play": "started it", "next": "skipped to the next one", "previous": "went back to the one before"}.get(what),
    "scroll": lambda what: f"scrolled {'to the top' if what == ('up', 'end') else 'to the bottom' if what == ('down', 'end') else what[0]}",
    "browser": lambda what: {"new tab": "opened a new tab", "close others": "closed the other tabs", "reload": "refreshed the page", "zoom in": "zoomed in", "zoom out": "zoomed out", "duplicate": "opened a copy of this tab", "private window": "opened a private window", "history": "opened your history",
        "reopen": "brought back the tab you closed", "forward": "went forward", "new window": "opened a new window"}.get(what),
    "close": lambda what: "closed the tab" if not what[0] else f"closed {site_name('https://' + what[0]) if '.' in str(what[0]) else what[0]}",
    "close tabs": lambda what: "closed those tabs", "tab": lambda what: {"back": "went back to the tab before", "next": "went to the next tab", "previous": "went to the tab before", "list": "showed you your tabs", "count": "counted your tabs", "which": "asked which tab you meant", "where": "told you which tab it is", "what": "told you what that tab is", "which plays": "looked for the tab that's playing", "to sound": "went to the tab that's playing", "mute": "muted a tab", "unmute": "turned a tab's sound back on"}.get(what[0], f"went to {site_name(what[2])}" if what[-1] and str(what[-1]).startswith("http") else "switched tabs"),
    "say no": lambda what: "said no to what was being asked", "back to": lambda what: "went back to the list", "mine": lambda what: f"went to your {what[0]}", "press": lambda what: f"pressed \u201c{what[0]}\u201d", "click": lambda what: f"opened the first of the {what[0][7:]}" if what[0].startswith("itself ") else f"opened the {THE_BEST[what[0][5:]]} one" if what[0][:5] == "best " and what[0][5:] in THE_BEST else f"clicked \u201c{what[0]}\u201d" if what[0] else f"clicked {'the first' if what[1] == 1 else 'a'} {what[2] or 'link'}", "type": lambda what: "typed that",
    "key": lambda what: {"undo": "undid that", "redo": "redid that", "copy": "copied it", "paste": "pasted it", "cut": "cut it", "select all": "selected everything", "enter": "pressed Enter", "save": "saved it"}.get(what),
    "window": lambda what: {"minimize": "minimized it", "full screen": "put the window in full screen", "out of full screen": "took the window out of full screen"}.get(what[0], "moved the window"), "hide": lambda what: "hid it", "side by side": lambda what: f"put {what[0]} on the left and {what[1]} on the right", "screenshot": lambda what: "took a screenshot",
    "timer": lambda what: "started a timer", "timers": lambda what: "looked at your timers", "note": lambda what: f"made a note: \u201c{what}\u201d", "folder": lambda what: f"opened your {what} folder", "file": lambda what: "opened the file", "settings": lambda what: "opened that part of System Settings",
    "list": lambda what: f"added {' and '.join(what[2])} to your {what[1]} list" if what[0] == "add" and what[2] else "looked at your list", "text": lambda what: f"got a text to {what[0]} ready", "call": lambda what: f"got a call to {what[0]} ready", "event": lambda what: "filled in the event on Google Calendar",
    "find": lambda what: f"looked for \u201c{what}\u201d on the page", "later": lambda what: f"put it off until {clock(what[0])}", "every": lambda what: "made that a routine", "price watch": lambda what: "started keeping an eye on the price" if what and what[0] == "set" else "looked at your price alerts",
    "awake": lambda what: "kept your Mac awake" if what and what[0] == "on" else "let your Mac sleep again", "look": lambda what: "sent Claude a picture of your screen", "copy answer": lambda what: "copied Claude's answer", "map view": lambda what: {"satellite": "showed you the map from above", "street": "opened street view"}.get(what, "went back to the regular map"), "uncart": lambda what: f"took {'number ' + what if what.isdigit() else what or 'it'} out of your cart", "read": lambda what: "read it to you", "dictation": lambda what: "started dictation" if what else "stopped dictation",
    "claude": lambda what: "sent it to Claude", "this one": lambda what: "looked that up", "define": lambda what: f"looked up what \u201c{what}\u201d means", "say again": lambda what: "said it again", "desktop": lambda what: "showed your desktop", "numbers": lambda what: "put numbers on everything you can click",
    "reminder": lambda what: f"set a reminder: \u201c{what[0]}\u201d" + (f", {moment(what[1])}" if len(what) > 1 and isinstance(what[1], datetime) else ""), "video": lambda what: with_the_video(*what),
    "app": lambda what: f"opened {what}", "help": lambda what: "showed you what you can say", "mission control": lambda what: "showed you your windows", "system": lambda what: {"dark on": "turned on dark mode", "dark off": "turned off dark mode", "lock": "locked your Mac"}.get(what), "playing": lambda what: "told you what's playing",
}


def with_the_video(how, much):
    return {
        "skip": "skipped ahead" if isinstance(much, (int, float)) and much > 0 else "skipped back", "full screen": "made it full screen" if much else "left full screen", "speed": "changed the speed", "rate": "changed the speed", "restart": "started it over", "captions": "turned the captions off" if much is False else "turned on captions",
        "loop": "put it on repeat" if much else "took it off repeat", "quality": "changed how sharp the video is", "later": "saved it to Watch later" if much else "took it off Watch later", "autoplay": f"turned {'on' if much else 'off'} autoplay", "tv": "opened AirPlay, so you could pick your TV", "corner": "put the video in the corner",
        "end": "went to the end of it" if not much else "went to the last part of it", "middle": "went to the middle of it", "chapters": "showed you its chapters", "chapter": "told you which chapter it's on" if much == "now" else "went to another chapter", "part": f"went looking for the part about {much}" if much else "went looking for the next place it comes up",
        "transcript": "opened the transcript", "newest": f"opened the newest {much} video"}.get(how)


def clock(when):
    at = datetime.fromtimestamp(when) if isinstance(when, (int, float)) else when
    return f"{at.hour % 12 or 12}:{at:%M} {'AM' if at.hour < 12 else 'PM'}"


def moment(at):
    return f"{at:%A} at {clock(at)}"


def in_words(did):
    """What an action did, the way you'd tell somebody: "pulled up a chart of NVDA". "" when there's no good way to put it."""
    if not did:
        return ""
    kind, what = did
    try:
        if kind == "steps":
            return ", then ".join(filter(None, map(in_words, what)))
        if kind == "url":
            return a_page(what)
        if kind in ("urls", "two windows"):
            return f"opened {and_so_on(list(dict.fromkeys(map(site_name, what))))}"
        return ON_THE_MAC[kind](what) or "" if kind in ON_THE_MAC else ""
    except (TypeError, IndexError, KeyError, ValueError, AttributeError):  # it came with something she has no words for
        return ""


def a_page(page):
    if not page:
        return "opened your browser"
    parts, name = urlparse(page), site_name(page)
    asks = parse_qs(parts.query)
    if "tradingview." in parts.netloc and asks.get("symbol"):
        return f"pulled up a chart of {re.sub(r'(?<=[A-Z])1!$', '', asks['symbol'][0].split(':')[-1])}"
    if parts.path.startswith("/maps/dir"):
        return f"got directions to {asks['destination'][0]}" if asks.get("destination") else "opened directions"
    if parts.path.startswith("/maps") and asks.get("query"):
        return f"looked for {asks['query'][0]} on the map"
    words = next((asks[key][0] for key in ASKS if asks.get(key)), "") or (unquote_plus(parts.path.split("/search/")[1].split("/")[0]) if "/search/" in parts.path else "")
    return f"searched {name} for \u201c{words}\u201d" if words and not words.startswith("http") else f"opened {name}"


# ---------------------------------------------------------------- the answers


def reply(what, detail):
    """What she says to it."""
    return {"did": what_i_did, "heard": what_i_heard, "why": why, "worked": it_worked, "today": so_far, "right": how_often, "wrong": what_went_wrong, "me": about_you, "mic": the_mic, "app": the_app, "page": the_page, "open": lambda: is_open(detail), "since": how_long, "trip": the_trip, "others": the_others,
        "cannot": lambda: CANNOT, "private": lambda: PRIVATE, "new": lambda: "\n".join(["What's new:", *(f"\u2022 {one}" for one in NEW)]), "bluetooth": lambda: whats_connected(detail),
        "focus": lambda: "macOS keeps that to itself, so I can't check. If there's a little moon at the top right of your screen, it's on."}[what]()


NOTHING_YET = "You haven't asked me for anything yet."


def what_i_did():
    if not LATELY:
        return NOTHING_YET
    last = LATELY[-1]
    you_said = f"You said \u201c{last['said']}\u201d"
    if last["went"] == "claude":
        then = ", then ".join(dict.fromkeys(filter(None, map(in_words, last.get("then", [])[-4:]))))
        return f"{you_said}. I sent it to Claude{', and Claude ' + then if then else ''}."
    if last["went"] == "asked":
        return f"{you_said}. I wasn't sure what you meant, so I asked."
    did = in_words(last["did"])
    if last["went"] == "failed":
        return f"{you_said}, and that didn't work."
    return f"{you_said}, so I {did}." if did else f"{you_said}, so I did."


def what_i_heard():
    return f"I heard \u201c{LATELY[-1]['said']}\u201d." if LATELY else NOTHING_YET


def why():
    if not LATELY:
        return NOTHING_YET
    last = LATELY[-1]
    heard = f"I heard \u201c{last['said']}\u201d"
    if last["went"] == "claude":
        return f"{heard}. That isn't one I know how to do, so I sent it to Claude."
    did = in_words(last["did"]) if last["went"] == "done" else ""
    return (f"{heard}, so I {did}." if did else f"{heard}.") + " If that's not what you said, say \u201cno\u201d and I'll show you what else it could have been."


def it_worked():
    if not LATELY:
        return NOTHING_YET
    last = LATELY[-1]
    if last["went"] == "claude":
        return "It's with Claude. The answer shows up here when it's ready."
    if last["went"] == "asked":
        return "Not yet. I still need to know what you meant."
    did = in_words(last["did"])
    return "No, that one didn't work." if last["went"] == "failed" else f"Yes. I {did}." if did else "Yes, that's done."


HOW_IT_WENT = {"claude": "  (Claude)", "failed": "  (didn't work)", "asked": "  (I asked back)"}


def so_far():
    if not LATELY:
        return NOTHING_YET
    count = len(LATELY)
    title = f"{'The last ' if count == LATELY.maxlen else ''}{count} thing{'s' * (count != 1)} since I started{', the latest first' * (count > 1)}:"
    return "\n".join([title, *(f"{clock(one['when'])}  {one['said']}{HOW_IT_WENT.get(one['went'], '')}" for one in list(LATELY)[: -AT_ONCE - 1 : -1])])


def lines_of(path):
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []


NOT_HER = re.compile(r"^\S+ \S+  (?:Claude's answer|didn't work when its time)")


def how_often():
    said = [line[:16] for line in lines_of(TIMES) if re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d  ", line)][-60:]
    if not said:
        return "I haven't been used enough to know. Ask me again in a while."
    missed = [line for line in lines_of(MISSED) if line[:16] >= said[0] and not NOT_HER.match(line)]
    right = max(0, len(said) - len(missed))
    return f"I got {right} of your last {len(said)}, about {round(100 * right / len(said))}%. The rest went to Claude, or I had to ask, or it didn't work." + (" Say \u201cwhat did you get wrong?\u201d to see them." if missed else "")


def what_went_wrong():
    missed = [re.match(r"(\S+ \S+)  (.*?): (.*)", line) for line in lines_of(MISSED) if not NOT_HER.match(line)]
    missed = [one for one in missed if one and one[3].strip()][-AT_ONCE:][::-1]
    if not missed:
        return "Nothing lately."
    return "\n".join(["Lately:", *(f"\u201c{one[3].strip()}\u201d  ({one[2]})" for one in missed), "Say one again with \u201cI meant\u201d and what it should have been, and I'll know it."])


def about_you():
    import lessons
    import routines
    import shortcuts

    kept = lessons.saved()
    counted = sorted(((one[0], (one[2] if len(one) > 2 else "") or name) for name, one in kept["names"].items() if one[0] > 1), reverse=True)
    often = ", ".join(name for _, name in counted[:6])
    also = []
    for number, one, more in ((len(shortcuts.saved()), "shortcut", "shortcuts"), (len(routines.saved()), "routine", "routines"), (len(kept["phrases"]), "thing I learned from Claude", "things I learned from Claude"),
            (sum(bool(one.get("sure")) for one in kept["heard"].values()), "word I hear your way", "words I hear your way")):
        also += [f"{number} {one if number == 1 else more}"] * bool(number)
    if not often and not also:
        return "Nothing yet. As you use me I'll remember what you ask for the most, and it stays on this Mac."
    return (f"What you ask for the most: {often}. " if often else "") + (f"I also have {and_so_on(also)}. " if also else "") + "It all stays on this Mac."


def and_so_on(names):
    return f"{', '.join(names[:-1])} and {names[-1]}" if len(names) > 1 else names[0] if names else ""


def the_mic():
    import mic

    try:
        name, _ = mic.which()
    except Exception:  # nothing plugged in, or the sound part of the Mac is busy
        return "I can't tell which microphone it is right now."
    return f"I'm listening through the {name}, and it works, since I just heard you." if name else "I don't see a microphone."


def the_app():
    name, page = controls.FRONT.get("name") or "an app", controls.FRONT.get("page", "")
    return f"You're in {name}, on {site_name(page)}." if page.startswith("http") else f"You're in {name}."


def the_page():
    name, page, title = controls.FRONT.get("name") or "an app", controls.FRONT.get("page", ""), (controls.FRONT.get("title") or "").strip()
    called = f"\u201c{title}\u201d"
    if page.startswith("http"):
        return f"This is {called}, on {site_name(page)}." if title else f"You're on {site_name(page)}."
    return f"You're in {name}, with {called} open." if title else f"You're in {name}."


A_WAY = re.compile(  # what Google Maps calls each way there: "Driving 3 hr 4 min 147 miles via US-31 S Fastest route now due to traffic conditions"
    r"(?P<by>driving|transit|walking|cycling|motorcycle|two-wheeler)\s+(?P<t>(?:\d+ (?:days?|hr|h|hours?)\b ?)*(?:\d+ min\b)?)(?=\s)\s*(?P<far>[\d,.]+ (?:miles?|mi|km|ft|feet|m)\b)?(?:.*?\bvia (?P<via>.+?)(?=\s+(?:fastest|best|the (?:usual|only)|usual|your|typical|includes?|this route|mostly|some|lighter|heavier|\d+ min|due|now)\b|$))?", re.I)
IN_WORDS = {"driving": "driving", "transit": "transit", "walking": "walking", "bicycling": "cycling"}
HOW_FAR = re.compile(r"(?:how (?:far|long)|what(?:'s| is) the (?:drive|distance|travel|driving)|(?:the )?distance)\b", re.I)
NOW = {}  # {"said": what she's doing right now, in your words}


def the_way(names, page=""):
    """"About 3 hours 4 minutes, 147 miles, by US-31 S.", from what's on the buttons. "" when there's nothing like that."""
    by = IN_WORDS.get(parse_qs(urlparse(page).query).get("travelmode", ["driving"])[0], "driving")
    found = [match for match in map(A_WAY.match, names) if match and match["t"].strip() and (match["far"] or match["by"].lower() == "transit")]
    way = next((match for match in found if match["by"].lower() == by), found[0] if found else None)
    return the_drive(way["t"], way["far"], way["via"]) if way else ""


def the_drive(takes, far="", by=""):
    many = lambda name: lambda match: f"{match[1]} {name}{'s' * (match[1] != '1')}"
    spoken = re.sub(r"\b(\d+) min\b", many("minute"), re.sub(r"\b(\d+) (?:hr|h|hours?)\b", many("hour"), re.sub(r"\b(\d+) days?\b", many("day"), takes.strip())))
    far = re.sub(r"^1 miles$", "1 mile", re.sub(r" (?:mi|miles?)$", " miles", far or ""))
    return f"About {spoken}{', ' + far if far else ''}{', by ' + by.strip() if by else ''}."


def the_trip():
    """How long and how far, off the directions in front of you."""
    import buttons
    import mac
    import safari

    tab = safari.front_tab()
    if not tab or "/maps/dir" not in tab["address"]:
        return "It's on the map in front of you."
    place = mac.front()
    app = buttons.program(place["pid"], place["name"]) if place.get("pid") and buttons.allowed() else None
    said = the_way([thing.name for thing in buttons.things(app)], tab["address"]) if app else ""
    if said:
        return said
    words = safari.page_words(tab)
    takes = re.search(r"\b(\d+ (?:hr|h|hours?)(?: \d+ min)?|\d+ min)\b", words)
    far = re.search(r"\b([\d,.]+ (?:miles?|mi|km|ft))\b", words[takes.end() :] if takes else words)
    return the_drive(takes[1], far and far[1]) if takes else "It's on the map in front of you."


def the_others():
    import onward

    return onward.the_others()


def running():
    """The apps that are open, or None if the Mac won't say."""
    import mac

    said = mac.run('tell application "System Events" to get name of (every process whose background only is false)')[1]
    return [name.strip() for name in said.split(",") if name.strip()] or None


def tabs():
    """[(address, title)] for what's open in Safari."""
    import safari

    return [(tab["address"], tab["title"]) for tab in safari.read_tabs(quietly=True) or []]


def is_open(name):
    import commands

    if name in commands.SITES:
        home, called = without_www(commands.SITES[name]), site_name(commands.SITES[name])
        title = next((title or called for page, title in tabs() if without_www(page) == home), "")
        return f"Yes, {called} is open in a tab: \u201c{title}\u201d." if title else f"No, {called} isn't open. Say \u201copen {called}\u201d if you want it."
    apps = running()
    if apps is None:
        return "I can't tell which apps are open right now."
    return f"Yes, {name} is open." if name.lower() in {one.lower() for one in apps} else f"No, {name} isn't open. Say \u201copen {name}\u201d if you want it."


def without_www(page):
    return re.sub(r"^www\.", "", urlparse(page).netloc.lower())


def how_long():
    since = datetime.fromtimestamp(SINCE)
    return f"Since {clock(since)}{'' if since.date() == datetime.now().date() else f' on {since:%A}'}."


def devices():
    """{"on": True, "connected": ["AirPods Pro"]}, or None when the Mac won't say."""
    try:
        done = subprocess.run(["system_profiler", "SPBluetoothDataType", "-json"], capture_output=True, text=True, timeout=8)
        found = json.loads(done.stdout)["SPBluetoothDataType"][0]
        return {"on": "on" in str(found.get("controller_properties", {}).get("controller_state", "")).split("_"), "connected": [name for one in found.get("device_connected", []) for name in one]}
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError):
        return None


def whats_connected(which):
    found = devices()
    if found is None:
        return "I can't see your Bluetooth from here."
    if not found["on"]:
        return "Bluetooth is off. Say \u201copen Bluetooth settings\u201d to turn it on."
    if which:
        named = next((name for name in found["connected"] if re.search(r"air ?pods", name, re.I)), None)
        return f"Yes, {named} are connected." if named else "No, your AirPods aren't connected."
    names = found["connected"]
    return f"{and_so_on(names)} {'are' if len(names) > 1 or re.search(r'pods|s$', names[0], re.I) else 'is'} connected." if names else "Bluetooth is on, and nothing's connected."


def do(target):
    import hud
    import mac

    what, detail = target
    said = reply(what, detail)
    if "\n" in said:  # a list is for reading
        print(said)
        hud.SAID.append(said)
        hud.show(said, 6 + 1.6 * len(said.splitlines()), lines=True)
        return True
    return mac.speak(said)


DOES = {"aware": do}
