"""The YouTube video that's up, beyond play and pause.

    "Loop this"  "Put it in 1080p"  "This is blurry"  "Watch this later"  "Play this on the TV"  "Play it in the corner"
    "What are the chapters?"  "Skip the intro"  "Go to the last five minutes"
    "Skip to the part about interest rates"          she reads what's said in it, and goes there
    "What does he say about bonds?"                  Claude gets what's said in it, with the times

She works the page's own buttons and menus, the way you would, and puts away what she opened.
"""

import html
import json
import re
import time
from urllib.parse import parse_qs, urlparse

import controls
from onward import plain
from spots import straight

KEPT = globals()  # this survives when Shannon picks up new versions of its files
HEARD = KEPT.get("HEARD", {})  # what's said in the last video she read: {"page", "lines": [(seconds, words)], "chapters": [(seconds, title)]}
SILENT = KEPT.get("SILENT", {})  # the last one that had no transcript: {"page", "time"}
LOOKED = KEPT.get("LOOKED", {})  # where she took you last, for "the next time he says it": {"page", "about", "at"}
MOST = 42_000  # letters of a video's words for Claude

A_VIDEO = re.compile(r"youtube\.com/(?:watch|live/)", re.I)
FIRST = r"(?:(?:and|now|then|so|man|dude|bro|yo|ugh|wow|jeez|hmm|ok|okay|also|but|well|no(?! (?:more|longer))|wait|actually|please|maybe|oh|cool|great|alright|hey|just|go ahead and|can (?:you|we|i)|could (?:you|we|i)|would you|will you|let us|let me|i want (?:you )?to|i want|i wanna|i would like(?: (?:you )?to)?|i need (?:you )?to|try to|you can|help me|do not make me)[\s,]+)*"
LAST = r"(?:[\s,]+(?:please|now|then|instead|too|as well|also|for me|real quick|quickly|right now|if you can|thanks|thank you|okay|on youtube|for now|already|for a bit|anyway|though|right here))*"
SMALL = set("this it that the a an my his her their video videos clip clips lesson lecture episode podcast tutorial whole entire one thing youtube please can you we i want to and of on in at for with me make set put play playing have let get turn switch change go give keep leave run be is are up just so now back over here there do does".split())
NUMBER = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10", "first": "1", "second": "2", "third": "3", "fourth": "4", "fifth": "5", "sixth": "6", "seventh": "7", "eighth": "8", "ninth": "9", "tenth": "10", "eleven": "11", "twelve": "12"}
IT = r"(?:it|this|that|(?:this|that|the|my) (?:whole )?(?:video|clip|one|thing|episode|lesson|lecture|podcast))"


def tokens(said):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", said.lower())


def only(said, more):
    """True when every word belongs: the small ones, and these."""
    return all(word in SMALL or word in more for word in tokens(said))


# ---------------------------------------------------------------- what you asked for

OFF = re.compile(r"\b(?:stop|off|out of|don't|dont|do not|no|quit|end|cancel|disable|un ?loop|kill)\b", re.I)


def to_loop(said):
    if re.fullmatch(rf"(?:have |make |let )?{IT} (?:to )?(?:start|play) (?:over|again)(?: again)? (?:every|each) time(?: {IT} (?:ends|finishes|is over|is done))?|(?:start|play) {IT} (?:over|again) (?:every|each) time(?: {IT} (?:ends|finishes))?|keep (?:running|playing) {IT} back|keep (?:restarting|replaying) {IT}", said, re.I):
        return "loop", True
    said = re.sub(r"\buntil i (?:say|tell you)(?: to)?(?: stop)?\b.*$|\bforever\b", "", said, flags=re.I).strip()
    if not re.search(r"\b(?:un ?)?loop(?:ed|ing|s)?\b|\brepeat(?:ed|ing|s)?\b|\bover and over\b|\bagain and again\b|\bnon-?stop\b", said, re.I):
        return None
    if re.search(r"\brepeat", said, re.I) and not re.search(rf"\b(?:on|off|to|keep|stop|quit|start|not|just|turn|loop|mode|play|have|make|let|set) (?:{IT} )?(?:the |a )?(?:from )?repeat|\brepeat (?:this|the|that|my) (?:whole )?(?:video|clip|one|thing|lesson|episode)\b|\brepeat mode\b|\brepeating\b|\bover and over\b", said, re.I):
        return None  # "repeat that" is saying it again
    if not only(said, set("take out loop looped looping loops unloop un repeat repeated repeating repeats again nonstop non stop off don't dont not no more quit end cancel disable kill anymore continuously mode".split())):
        return None
    return "loop", not OFF.search(said)


SIZES = {
    "2160": r"4 ?k|four k|2160 ?p?|(?:ultra|u) ?hd", "1440": r"1440 ?p?|2 ?k|two k|fourteen forty(?: ?p)?", "1080": r"1080 ?p?|10 ?80 ?p?|ten ?eighty(?: ?p)?|full hd", "720": r"720 ?p?|7 ?20 ?p|seven ?twenty(?: ?p)?", "480": r"480 ?p?|four ?eighty(?: ?p)?",
    "360": r"360 ?p|three ?sixty p", "240": r"240 ?p|two ?forty p", "144": r"144 ?p",
}
SHARP = set("quality resolution res definition high highest higher best better max maximum maxed top out possible available worst lowest lower low minimum down reduce raise increase drop auto automatic automatically mode hd all way into from level setting settings its more as use need fine good works ok okay bring run clearer sharper".split())


def to_quality(said):
    size = next((name for name, form in SIZES.items() if re.search(rf"\b(?:{form})\b", said, re.I)), "")
    rest = re.sub(rf"\b(?:{'|'.join(SIZES.values())})\b", "", said, flags=re.I)
    if size and only(rest, SHARP | set("watch watching see streaming stream go going down up".split())) and (re.search(r"\b(?:k|p|hd)\b|\d ?[kp]\b|\bquality\b|\bresolution\b", said, re.I) or re.search(r"\b(?:set|put|turn|switch|change|make|drop|bump|run|play|watch)\b", said, re.I)):
        return "quality", size
    if size:
        return None
    if re.fullmatch(rf"(?:why is )?(?:{IT}|the (?:picture|quality|image)|{IT} quality|the quality (?:of|on) {IT}|the video)(?: is| looks| seems| got| has)?(?: so| really| very| too| kind of| a little| pretty| all| super)*(?: looking)? (?:blurry|pixelated|grainy|fuzzy|bad|terrible|awful|horrible|trash|sucks|garbage|low quality|low res)(?: (?:quality|now|again))?", said, re.I) and (re.search(r"blurry|pixel|grain|fuzz|low", said, re.I) or re.search(r"quality|picture|image", said, re.I)):
        return "quality", "best"
    if re.fullmatch(rf"(?:why is )?{IT} so (?:blurry|pixelated|grainy|fuzzy)|is {IT} (?:blurry|low quality)|why (?:does|is) {IT} look(?:ing)? (?:so |this |like )*(?:bad|terrible|awful|blurry|grainy|pixelated|fuzzy|garbage|trash|crap)", said, re.I):
        return "quality", "best"
    if re.fullmatch(rf"(?:make|get) (?:{IT}|the picture)(?: look)? (?:a (?:little|lot|bit) )?(?:clearer|sharper|crisper|better|less blurry|clear|crisp|higher quality|better quality|look better)|bring the (?:quality|resolution) up|(?:fix|improve|increase|raise|up|boost|bump up|bring up|turn up|max out|crank up) the (?:quality|resolution|picture)(?: (?:of|on) {IT})?|clear {IT} up|sharpen {IT}(?: up)?", said, re.I):
        return "quality", "best"
    if not re.search(r"\b(?:quality|resolution|hd|high def(?:inition)?|definition)\b", said, re.I) or not only(re.sub(r"\bhigh def(?:inition)?\b", "hd", said, flags=re.I), SHARP | {"watch", "turned", "way"}):
        return None
    if re.search(r"\bauto(?:matic(?:ally)?)?\b", said, re.I):
        return "quality", "auto"
    if re.search(r"\b(?:worst|lowest|minimum)\b|\ball the way down\b", said, re.I):
        return "quality", "worst"
    if re.search(r"\b(?:lower|reduce|drop|down|low)\b", said, re.I):
        return "quality", "lower"
    if re.search(r"\b(?:highest|higher|best|better|max(?:imum|ed)?|top|raise|increase|up|high)\b", re.sub(r"\bhigh def(?:inition)?\b", "", said, flags=re.I), re.I):
        return "quality", "best"
    return ("quality", "hd") if re.search(r"\bhd\b|\bhigh def", said, re.I) else None


def to_later(said):
    said = re.sub(r"^i (?:will|am going to|am gonna|might|should|gotta|have to) ", "", said, flags=re.I)
    mine = r"(?:my |the )?(?:youtube )?watch(?:ing)? ?-?later(?: (?:list|playlist|queue|videos))?"
    if re.fullmatch(rf"(?:take|remove|delete|get|drop|pull) (?:{IT} )?(?:off|out|from|off of|out of|from)*(?: of)? ?{mine}|(?:remove|delete|take) {IT} (?:from|off|out of) {mine}|un ?save {IT}", said, re.I):
        return "later", False
    if re.fullmatch(rf"(?:save|add|put|keep|throw|toss|stick|move|send|bookmark) {IT} (?:to|on|in|into|onto|for) (?:{mine}|later)|(?:save|bookmark) {IT}|(?:put|set) {IT} (?:away|aside)(?: for (?:later|now))?|(?:watch|save|finish|come back to|get back to) {IT} (?:for )?(?:later|another time|some other time|when i get home|tonight|tomorrow|this weekend|after work|after class)|(?:add|save) {IT} to {mine}", said, re.I):
        return "later", True
    return None


def to_autoplay(said):
    if re.search(r"\bauto ?-?play(?:ing|s)?\b", said, re.I) and only(re.sub(r"\bauto ?-?play(?:ing|s)?\b", "", said, flags=re.I), set("off next no don't dont not stop disable enable quit kill cancel videos feature".split())):
        return "autoplay", not OFF.search(said)
    after = r"(?:the |another |any )?(?:next|other|another|more|one after(?: this)?)? ?(?:video|videos|one|ones|anything|thing)?"
    if re.fullmatch(rf"i do not want (?:another|the next|any more|any other|more) (?:one|video|videos)(?: to)? (?:start|starting|play|playing|come on|coming on)(?: up)?(?: (?:after this|automatically|by itself|on its own|next))*|stop(?: {IT})? when {IT} (?:ends|is over|is done|finishes)", said, re.I):
        return "autoplay", False
    if re.fullmatch(rf"(?:do not|don't|dont) (?:let {IT} )?(?:play|start|go to|move on to|go on to|skip to) (?:the next (?:one|video)|another (?:one|video)|any more|anything (?:else|after this)|more videos)(?: (?:automatically|after this|by itself|on its own|(?:when|once|after) (?:this|it)(?: one)? (?:ends|is over|is done|finishes)))*|stop (?:{IT} )?(?:from )?(?:playing|starting|going to) {after}(?: (?:automatically|after this|by itself|on its own))+|stop {IT} from (?:playing|starting|going to|moving on to) {after}(?: (?:automatically|after this))*|stop (?:after|when|once) (?:this|this one|this video|{IT})(?: is (?:over|done|finished)| ends| finishes)?|(?:make {IT} )?stop when (?:{IT}) (?:ends|is over|is done|finishes)|i do not want {IT} (?:going|to go|moving on|to move on|jumping|to jump) to {after}|(?:only|just) (?:play )?(?:this|this one|this video)|(?:just |only )?(?:play|watch) {IT} and (?:then )?(?:stop|that is it|quit|nothing else)", said, re.I):
        return "autoplay", False
    by_itself = r"(?:right )?(?:automatically|by itself|on its own|after this|when (?:this|it)(?: one)? (?:ends|is over|is done|finishes))"
    if re.fullmatch(rf"(?:let {IT} )?(?:play|start|go to|keep playing) (?:the next (?:one|video)|videos) {by_itself}|let the next (?:one|video) (?:play|start|come on)(?: {by_itself})?", said, re.I) and not re.fullmatch(r"play the next (?:one|video) after this", said, re.I):
        return "autoplay", True
    return None


ON_THE_TV = re.compile(rf"\b(?:play|put|watch|show|send|throw|toss|stream|mirror|beam|get|move|see|connect)\b.*\b(?:{IT}|video)\b|\b(?:air ?play|cast)\b", re.I)  # "turn on the TV" isn't about the video


def to_tv(said):
    if re.search(r"\b(?:tv|t\.v|television|apple tv|big screen|air ?play|cast|chromecast|roku)\b", said, re.I) and ON_THE_TV.search(said) and only(said, set("tv television apple big screen airplay air cast casting chromecast roku send throw toss stream streaming watch show see living room bedroom den mirror beam connect other".split())) and not re.fullmatch(r"(?:the |my |apple |go to )*(?:tv|television|apple tv|big screen)", said, re.I):
        return "tv", None
    return None


def to_corner(said):
    if re.search(r"\b(?:corner|(?:mini|small|little|tiny) ?-?(?:player|window)|picture[ -]in[ -]picture|pop|shrink|minimi[sz]e|float)\b", said, re.I) and re.fullmatch(rf"(?:(?:play|put|keep|move|make|show|get|watch|have|turn|open|switch|go)(?: {IT})?(?: playing)?(?: (?:down|up|on|off|to|in|into|as|a|the|my))* )?(?:the |a )?(?:corner|mini ?-?player|picture[ -]in[ -]picture)(?: (?:of (?:the|my) screen|mode|on|video|player|while i .+))*|pop {IT} out(?: (?:of|into|in|to|as) .+)?|pop out {IT}|(?:shrink|minimi[sz]e|float|tuck|move) (?:{IT}|the player)(?: (?:down|small))?(?: (?:in|into|to) (?:the|a) (?:bottom |top )?(?:right |left )?corner)?|(?:make|turn) {IT} (?:(?:in)?to )?a (?:(?:small|tiny|little|mini) ?-?(?:player|window|video)|floating (?:window|video|player))", said, re.I):
        return "corner", None
    return None


GO = r"(?:(?:go|skip|jump|fast ?-?forward|rewind|move|take me|bring me|get me|get|scrub|cut|start|play me|play|watch|show me|find me|find|pull up|see|hear|back up|head|give me|run it back|run back|scroll)(?: (?:it|this|the video|this video|back|ahead|forward|over|down|up|right|straight|all the way|again|up|on))*)"
LONG = r"(?P<t>(?:an? )?(?:minute|hour) and a half|(?:an? |half an? |(?:a )?couple(?: of)? |(?:a )?few )?(?:\d+|[a-z]+)?(?:[ -](?:five|one|two))? ?(?:hours?|minutes?|mins?|seconds?|secs?))"


def to_a_spot(said):
    if re.search(r"\bpage\b", said, re.I):
        return None
    if re.fullmatch(rf"{GO} (?:past |to )?(?:the )?(?:very )?end(?:ing)?(?: of {IT})?|(?:show me|let me see|i want to see|see|skip to) how {IT} ends", said, re.I):
        return "end", 0
    last = re.fullmatch(rf"{GO}(?: to| from| at)? the (?:last|final) {LONG}(?: of {IT})?", said, re.I)
    if last:
        long = re.sub(r"^(?=couple|few|minute and a half|hour and a half)", "a ", last["t"], flags=re.I)
        many = controls.seconds(long if re.match(r"\d|an? |half|[a-z]+ (?:hours|minutes|mins|seconds|secs)", long, re.I) else "1 " + long)
        return ("end", int(many)) if many else None
    if re.fullmatch(rf"{GO}(?: to| from| at)? (?:about )?(?:the )?(?:middle|half ?-?way|mid ?-?way|mid ?-?point)(?: (?:point|mark|part))?(?: (?:of|through|into) {IT}| through)?", said, re.I):
        return "middle", None
    return None


SPLIT = r"(?:chapter|section|segment|part|topic)"
AN_OPENING = r"(?:(?:whole |entire |long |boring |stupid )?(?:intro|introduction|beginning|opening|preamble|sponsor(?:ship|ed part|ed segment|ed section|s)?|ad read|ad (?:he|she|they) (?:is|are) (?:reading|doing)|promo|promotion|small talk|commercial))"


def to_chapters(said):
    if re.fullmatch(r"(?:see|read|show me|watch)(?: along(?: with)?)? what (?:he|she|they|it) (?:is|are) saying|(?:read|follow) along", said, re.I):
        return "transcript", None
    if re.fullmatch(rf"(?:show (?:me )?|pull up |open |turn on |read me |read |see |get |give me |display )?(?:the |a |its )?(?:full |whole )?transcript(?: (?:of|for) {IT}| on)?", said, re.I):
        return "transcript", None
    if re.fullmatch(rf"(?:what|which) {SPLIT} (?:is (?:this|it|playing)|am i (?:on|in|at)|are we (?:on|in|at)|is (?:it|he|she) (?:on|in|at))(?: (?:on|in|at))?", said, re.I):
        return "chapter", "now"
    if re.search(rf"\b{SPLIT}s\b", said, re.I) and only(said, set("what which show list chapters sections segments parts read tell many how break different all any split into by has main names out pull does".split())):
        return "chapters", None
    if re.fullmatch(rf"break {IT} down (?:by|into) (?:chapter|section|part)s?|(?:is|are) {IT} (?:broken|split|divided)(?: up| down)? (?:by|into) (?:chapter|section|part)s?|(?:show me |give me |what are |are there |does {IT} have |see |list )?(?:the |any |all the |all of the )?time ?-?(?:stamps|codes)(?: (?:for|in|on) {IT})?|what (?:all |topics |subjects |things )?(?:does|do) {IT} (?:cover|go over|talk about|go through)|what (?:all )?(?:does|do|did) (?:he|she|they) (?:cover|go over|go through) in {IT}|how is {IT} (?:broken up|broken down|split up|divided(?: up)?|organized|laid out)|what(?: all)? is (?:in|covered in) (?:this|the|that) (?:video|one|clip|lesson)|tell me what is in (?:this|the|that) (?:video|one|clip|lesson)|(?:show me |give me )?(?:the |an? )?(?:outline|table of contents)(?: (?:of|for) {IT})?", said, re.I):
        return "chapters", None
    number = re.search(rf"\b{SPLIT} (?:number )?(?P<n>\d{{1,2}}|{'|'.join(NUMBER)})\b|\b(?P<o>{'|'.join(name for name in NUMBER if name[-1] in 'dht' and name != 'eight')}) {SPLIT}\b", said, re.I)
    if number and re.fullmatch(rf"(?:{GO}(?: to| at| from| with| on)? )?(?:the )?(?:{re.escape(number[0])})(?: of {IT})?", said, re.I):
        return "chapter", NUMBER.get((number["n"] or number["o"]).lower(), (number["n"] or number["o"]).lower())
    if re.fullmatch(rf"(?:{GO}(?: to| from)? )?(?:the )?(?:start|beginning|top) of (?:this|the) {SPLIT}|(?:start|restart|replay|redo) (?:this|the) {SPLIT}(?: over)?(?: again)?", said, re.I):
        return "chapter", 0
    if re.fullmatch(rf"(?:{GO}(?: to| a| one)* )?(?:the )?(?:previous|earlier|prior) {SPLIT}|{GO} (?:to )?the {SPLIT} before(?: (?:this|that|it))?(?: one)?|(?:go |skip |jump |move )?back (?:a|one|to the (?:last|previous)) {SPLIT}|back to the (?:previous|last) {SPLIT}", said, re.I):
        return "chapter", -1
    if re.fullmatch(rf"(?:{GO}(?: to)? )?(?:the )?(?:last|final) {SPLIT}(?: of {IT})?", said, re.I) and SPLIT and not re.search(r"\bpart\b", said, re.I):
        return "chapter", "last"
    if re.fullmatch(rf"i (?:already |do not |have already |have )*(?:know|get|understand|need|care about|watched|saw|seen|heard) (?:this|that|all this|all of this) (?:{SPLIT}|bit|stuff),? ?(?:so )?(?:skip|skip it|skip ahead|skip this|next|move on|go on)|(?:skip|go|jump|move)(?: ahead| forward)? (?:a|one) {SPLIT}(?: ahead| forward)?|(?:enough|done|tired) (?:of|with) (?:the|this|his|her|that) (?:{SPLIT}|{AN_OPENING})", said, re.I):
        return "chapter", 1
    if re.fullmatch(rf"(?:{GO}(?: to| on to)* |on to )?(?:the )?next {SPLIT}(?: of {IT})?|(?:skip|get past|move past|go past|pass|get through)(?: (?:past|over|through|ahead of))? (?:this|the|that|his|her|their|all the|all this|the whole|this whole)? ?(?:{SPLIT}|bit|{AN_OPENING})(?: (?:stuff|part|section|segment|bit|thing))?|i do not (?:care about|need|want|want to (?:see|hear|watch)) (?:this|the|that) (?:{SPLIT}|bit|{AN_OPENING})|this (?:{SPLIT}|bit) is boring", said, re.I):
        return "chapter", 1
    return None


WHO = r"(?:he|she|they|it|we|the (?:guy|girl|man|woman|lady|host|teacher|video|instructor|coach|professor|speaker)|this (?:guy|video|girl|lady|man|woman))"
TALKS = r"(?:(?:is |are |was |were |starts? |started |begins? |actually |finally |first |really |gets? to |got to )*(?:talk(?:s|ed|ing)?(?: about| on| through)|explain(?:s|ed|ing)?|mention(?:s|ed|ing)?|discuss(?:es|ed|ing)?|cover(?:s|ed|ing)?|sa(?:y|ys|id|ying) something about|get(?:s|ting)? (?:to|into)|got (?:to|into)|go(?:es|ing)? (?:over|into|through)|went (?:over|into|through)|show(?:s|ed|ing)?(?: (?:you|us|me))?|bring(?:s)? up|brought up|start(?:s)? on|describ(?:e|es|ed|ing)|teach(?:es|ing)?|demonstrat(?:e|es|ed|ing)|touch(?:es)? on|defin(?:e|es|ed|ing)|say(?:s|ing)?|said))"
A_PART = r"(?:part|bit|section|chapter|segment|point|place|spot|moment|scene|portion|time|clip)"
PIECE = r"(?:part|bit|section|chapter|segment|scene|portion|clip)"
SPEAKS = r"(?:(?:ever |actually |really |first |finally |start |started )*(?:talk(?:s|ed|ing)?(?: about| on| through)|explain(?:s|ed|ing)?|mention(?:s|ed|ing)?|discuss(?:es|ed|ing)?|cover(?:s|ed|ing)?|get(?:s|ting)? (?:to|into)|go(?:es)? (?:over|into|through)|bring(?:s)? up|describ(?:e|es|ed)|teach(?:es)?|demonstrat(?:e|es|ed)|touch(?:es)? on|defin(?:e|es|ed)|show(?:s|ed)?(?: (?:you|us|me))?))"
INSIDE = r"(?: (?:of|in) (?:the|this|it|that)(?: (?:video|clip|lesson|episode|lecture))?)?"
TO = r"(?: to| at| from| on| for)?"
TO_A_PART = [re.compile(form, re.I) for form in (
    rf"{GO}{TO} (?:the |that |a )?{A_PART}{INSIDE} (?:where |when |that |in which |with |of )?{WHO} {TALKS} (?P<x>.+)",
    rf"{GO}{TO} (?:where|when) {WHO} {TALKS} (?P<x>.+)",
    rf"(?:where|when|at what (?:point|time|minute)|(?:what|which) (?:part|point|time|minute|chapter|section))(?: in (?:the|this) (?:video|clip))? (?:does|do|did|is|are|will|has|have) {WHO} {SPEAKS} (?P<x>.+)",
    rf"(?:is there )?(?:anywhere|somewhere|a (?:part|place|spot|time|point))(?: (?:where|when|that))? {WHO} {SPEAKS} (?P<x>.+)",
    rf"(?:where|when|(?:what|which) part) (?:does|did) (?:he|she) (?P<x>(?:make|hit|sink|drop|win|miss|pour|cut|build|test) (?!you\b).+)",
    rf"(?:{GO}{TO}|is there|are there|where is|where are|does {IT} have|which one is)(?: just)? (?:the |that |a |any )?{PIECE}s?{INSIDE} (?:about|on|covering|for|with|called|named|titled|regarding|explaining|that (?:covers|explains|is about|talks about)) (?P<x>.+)",
    rf"{GO}{TO} (?:the |that )?{A_PART}{INSIDE} about (?P<x>.+)",
    rf"the {PIECE}{INSIDE} (?:about|on|covering|where (?:he|she|they) {SPEAKS}) (?P<x>.+)",
    rf"(?:what|which) {PIECE} (?:talks about|covers|explains|is about|is on|goes over|mentions|shows) (?P<x>.+)",
    rf"(?:go|skip|jump|take me|get me|get|find|play|show me)(?: back| ahead| forward| over)?{TO} the (?:question|problem|example|drill|exercise|story|tip|lesson|discussion|demo) (?:about|on|with|where) (?P<x>.+)",
    rf"{GO}{TO} the (?P<x>(?!.*\b(?:of|the|for|in)\b)[\w'-]+(?: [\w'-]+){{0,3}}?) (?:part|section|bit|chapter|segment|portion)(?: of {IT})?",
    rf"{GO}{TO} (?:the |that )?(?:{A_PART}{INSIDE} )?(?:where|when) (?P<x>(?:he|she|they) .+)",
)]
NOT_A_TOPIC = re.compile(r"(?:it|this|that|these|those|them|me|you|us|something|anything|everything|what|next|previous|last|first|second|third|other|same|good|best|worst|good (?:stuff|part|parts|bit)|action|main|important|interesting|funny|boring|cool|fun|whole|rest of the|new|old|current|right|wrong|hard|easy|juicy|" + AN_OPENING + r")", re.I)


def to_a_part(said):
    if re.search(r"\ba (?:little )?bit about\b|^what time is it\b", said, re.I):
        return None
    for form in TO_A_PART:
        match = form.fullmatch(said)
        if match and re.search(r"\b(?:open|close|dinner|lunch|breakfast|reservations?|showing|tickets?|restaurants?)\b", said, re.I):
            return None  # "is there a place with ice cream?"
        about = match and re.sub(rf"(?: again| in (?:the|this) (?:video|clip)| for the first time|{LAST})$", "", match["x"].strip(" ,.?!"), flags=re.I)
        if about and not NOT_A_TOPIC.fullmatch(about):
            return "part", about
    if re.fullmatch(rf"(?:{GO}{TO} |what about )?(?:the )?next (?:time|place|spot|mention)(?: (?:{WHO}) .+)?|(?:where|when) else(?: (?:does|do|did) {WHO} .+)?|not that (?:part|one),? (?:the|a) (?:next|different|other) (?:part|one)", said, re.I) and LOOKED.get("page") == controls.FRONT.get("page"):
        return "part", ""
    return None


LIKE_IT = re.compile(rf"(?:play|watch|put on|show me|give me|find me|find) (?:a|another) similar (?:one|video)|(?:play|watch|see|find|show me|give me|put on) something else like {IT}|put another (?:one|video) like {IT} on|(?:play|watch|see|find|show me) something else like {IT}|(?:is there |are there |do you have |have you got |got |any |anything )*(?:anything|something|others?|videos|ones) (?:else )?(?:like|similar to) (?:this|that|it)|(?:play|watch|show me|put on|give me|find me|find|see|go to|look for)(?: me)? (?:the (?:one|video) (?:after|following) (?:this|that)(?: one)?|(?:something|another(?: one| video)?|one|a video|one more|more|some more|others?|videos|more videos)(?: that (?:is|are))? (?:(?:just )?like|similar(?: to)?|along the lines of)(?: (?:this|that|it|these))?(?: (?:one|video))?)", re.I)
THE_REST = re.compile(rf"(?:(?:watch|play|let) {IT}(?: play| run| go)? (?:all the way |straight )?(?:to|until|till|through to) the end|(?:finish|keep|continue|resume|go on) (?:watching|playing) {IT}|finish {IT}|(?:watch|play|see|let me see|finish) the (?:rest|remainder)(?: of {IT})?|let {IT} (?:play|finish|run|keep going)|keep watching|keep it (?:going|playing|rolling))", re.I)
WITH_WORDS = re.compile(rf"(?:play|watch|put|show|have|get|turn|see)(?: me)? {IT} (?P<w>with|without|with no)(?: the| any| some)? (?:closed )?(?:captions?|captioning|subtitles?|cc)(?: on| off)?|(?:put|add|get|throw|turn)(?: some| the| on)* (?:closed )?(?:captions?|subtitles?)(?: on)? {IT}|(?:put|add|get|throw)(?: some| the)? (?:closed )?(?:captions?|subtitles?) on(?: {IT})?|(?:i )?(?:need|want|give me|get me) (?:the |some )?(?:closed )?(?:captions|subtitles)|(?:turn|put) (?:the |on the )?words(?: on)?(?: the screen)?", re.I)
BY_THEM = re.compile(r"(?:see |show me |check |look at )?what else (?:he|she|they)(?:'s|'ve| is| has| have)? (?:posted|made|done|put out|got|uploaded)|what other (?:videos|stuff|content) (?:do|does|has|have) (?:they|he|she|this (?:guy|channel|person|girl|lady)|the channel) (?:have|made|make|done|got|posted|put out)|what else (?:have|has|did|do|does) (?:they|he|she|this (?:guy|channel|person|girl|lady)|the channel) (?:made|make|done|do|posted|post|put out|got|have|uploaded)|(?:show me |give me |find me |play |see |watch )?(?:some )?more of (?:his|her|their) (?:videos|stuff|content)|(?:show me |give me |find me |play |see |watch )?(?:some )?(?:more|other)(?: (?:videos|stuff|content))? (?:from|by|of) (?:him|her|them|(?:this|that|the|these) (?:guy|channel|person|girl|lady|man|woman|creator|guys|people))|(?:show me |see |what are )?(?:his|her|their) (?:other|latest|newest|recent) (?:videos|stuff|uploads)", re.I)


def plainly_said(text, by_name=False):
    """What was said, without the manners. "" when no video is up, or it's typed to Claude."""
    front = controls.FRONT
    if not A_VIDEO.search(front.get("page") or "") or controls.CLAUDE_APP.search(front.get("app") or "") and not by_name:
        return ""
    said = re.sub(r"\b(video|picture|quality|that|it|this|one)'s\b", r"\1 is", re.sub(r"\bi'm\b", "i am", straight(plain(text)), flags=re.I), flags=re.I)
    said = re.sub(rf"^{FIRST}|{LAST}$", "", re.sub(r"\b(i)'ll\b", r"\1 will", re.sub(r"\b(don|doesn|isn|won|can)'?t\b", lambda m: {"don": "do not", "doesn": "does not", "isn": "is not", "won": "will not", "can": "can not"}[m[1].lower()], said, flags=re.I), flags=re.I), flags=re.I).strip(" ,.?!")
    said = re.sub(r"(?<=\w)[\s,]+(?:to|so it can|so it) (?:save|uses?) (?:less |some |my )?data$", "", said, flags=re.I)
    said = re.sub(r"(?<=\w)[\s,]+(?:while|so(?: that)?|because|since|cause|until|till) (?:i|we)\b.*$", "", said, flags=re.I) if not re.match(r"(?:where|when|what|why|how|who)\b", said, re.I) else said
    return said if len(said.split()) <= 18 else ""


OUT_OF_THE_CORNER = re.compile(rf"(?:make|get|bring) (?:{IT}|the player) (?:big|bigger|large|full size|back|back up|up)(?: again)?|(?:expand|enlarge|restore) (?:{IT}|the player)|(?:get|take|bring|move|pull) (?:{IT}|the player) (?:back )?out of the corner|(?:close|exit|leave|turn off|get out of) (?:the )?mini ?-?player", re.I)


def on(text, by_name=False):
    """What to do for "loop this" or "skip to the part about rates", or None when it's about something else."""
    page = controls.FRONT.get("page") or ""
    if re.match(r"https?://(?:www\.)?youtube\.com/", page) and not A_VIDEO.search(page) and OUT_OF_THE_CORNER.fullmatch(re.sub(rf"^{FIRST}|{LAST}$", "", plain(text), flags=re.I)):
        return "video", ("corner", False)
    said = plainly_said(text, by_name)
    found = understood(said) if said else None
    if not found and re.search(r"\b(?:newest|latest|recent|last|new)\b", text, re.I):
        import wording

        found = wording.the_newest("Shannon, " + text if by_name else text)
    return found


def understood(said):
    if LIKE_IT.fullmatch(said):
        return "media", "next"
    if THE_REST.fullmatch(said):
        return "media", "play"
    if BY_THEM.fullmatch(said):
        return "click", ("", 1, "channel")
    words = WITH_WORDS.fullmatch(said)
    if words:
        return "video", ("captions", (words["w"] or "with").lower() == "with")
    for find in (to_loop, to_quality, to_later, to_autoplay, to_tv, to_corner, to_a_spot, to_chapters):
        found = find(said)
        if found:
            return "video", found
    found = to_a_part(said)
    return ("video", found) if found else None


# No list of sentences has every way to say it. When nothing else knows what it is, every word is weighed, and all of them have to belong to the same thing
ALONG = SMALL | set("one ones him he she they them you us our some any all of whole too much very pretty kind little bit like would could should will please okay ok thanks if as well right left while still time really actually already gonna going got getting im i'm i'd id i'll ill it's its that's thats".split())
UP, DOWN = "highest higher high best better max maximum maxed crank cranked bump kick raise raised improve increase fix boost up sharper clearer sharp clear crisp blurry grainy pixelated fuzzy bad terrible awful garbage trash crap ugly notch possible sharpen", "lower low lowest knock down reduce decrease drop dial worse less data notch"
HEARS = (  # (what it is, words that say so, words that can come with them)
    ("loop", "loop looping looped loops", "repeat again over keep keeps nonstop constantly forever stop off no don't dont done anymore finish finished until"),
    ("quality", "quality resolution 2160p 1440p 1080p 1080 720p 720 480p 480 360p 240p 144p 4k hd blurry grainy pixelated fuzzy", UP + " " + DOWN + " looks look looking see picture version goes go watch watching so why cant can't auto automatic settings setting"),
    ("later", "later tonight tomorrow weekend", "save saved watch watching add bookmark finish list playlist this weekend after work class home"),
    ("autoplay", "autoplay autoplaying", "off stop don't dont no next disable videos automatically feature"),
    ("tv", "tv television airplay cast chromecast", "mirror send throw beam up living room bedroom big screen watch watching stream see show other apple play connect"),
    ("corner", "corner miniplayer", "tuck stick throw bottom top small little tiny mini player keep playing video window shrink screen move down drag"),
    ("chapters", "chapters timestamps topics sections outline", "cover covers covered broken divided split into list table contents different what which how many go goes over through talk about see show"),
    ("chapter", "intro introduction sponsor sponsorship preamble", "skip past over next move long boring whole his her their enough tired ahead get through jump"),
)


def by_words(said):
    heard = tokens(said)
    for how, keys, more in HEARS:
        keys = set(keys.split())
        if not keys & set(heard) or not all(word in ALONG or word in keys or word in more.split() for word in heard) or re.match(r"(?:is|are|does|do|did|has|what is|who|when|how do|how does|how to|should)\b", said, re.I) and how != "chapters":
            continue
        off = bool(OFF.search(re.sub(r"\buntil .*$|\bdon'?t stop\b", "", said, flags=re.I)))
        if how == "quality":
            size = next((name for name, form in SIZES.items() if re.search(rf"\b(?:{form})\b", said, re.I)), "")
            words = set(heard)
            best = size or ("auto" if words & {"auto", "automatic"} else "worst" if "lowest" in words else "lower" if words & set(DOWN.split()) - {"notch"} and not words & {"blurry", "grainy", "pixelated", "fuzzy"} else "hd" if "hd" in words else "best" if words & set(UP.split()) else "")
            return (how, best) if best else None
        if how == "later" and not set(heard) & {"save", "watch", "add", "bookmark", "finish"} or how == "tv" and not ON_THE_TV.search(said):
            continue
        if how == "chapter" and not set(heard) & {"skip", "past", "over", "next", "enough", "tired", "through", "jump"}:
            continue
        return how, {"loop": not off, "later": True, "autoplay": not off, "chapter": 1}.get(how)
    return None


STRAIGHT_TO = re.compile(rf"(?:skip|jump|fast ?-?forward|cut|go straight|go right|take me straight|take me right|scrub|move ahead|get straight|get right)(?: (?:it|this|the video|ahead|forward|back|over|straight|right|on))* to (?:the |his |her |their |when |where |some )?(?P<x>[a-z].+)", re.I)
A_THING = re.compile(rf"(?:go|take me|get me|bring me|get|skip|jump)(?: back| ahead| forward| right| straight)? to (?:the |his |her |their )?(?P<x>(?:(?:first|second|third|fourth|fifth|sixth|seventh|last|final|main|[a-z]+) )?(?:drill|tip|step|example|question|problem|exercise|scene|demo|answer|conclusion|summary|result|rule|reason|mistake|method|strategy|trick|secret|test|definition|formula|explanation)s?(?: (?:number )?(?:\d+|{'|'.join(NUMBER)}))?)", re.I)
A_PLACE = re.compile(r"\b(?:tab|page|site|website|window|app|channel|comments?|description|video|videos|shorts|song|track|episode|top|bottom|screen|chart|email|inbox|google|youtube|amazon|claude|safari)\b|podcast|^(?:next|previous|other|same)\b|^\d|^(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty)\b|\b(?:minutes?|seconds?|hours?)\b|\bmark\b", re.I)


def after_all(text, by_name=False):
    """A second look, for when nothing else knows what it is: "skip to the drills", "this looks like garbage, fix the quality"."""
    said = plainly_said(text, by_name)
    if not said:
        return None
    straight_to = STRAIGHT_TO.fullmatch(said)
    if straight_to and not A_PLACE.search(straight_to["x"]) and not NOT_A_TOPIC.fullmatch(straight_to["x"]) and len(straight_to["x"].split()) <= 7:
        return "video", ("part", straight_to["x"])
    a_thing = A_THING.fullmatch(said)
    if a_thing:
        return "video", ("part", a_thing["x"])
    found = by_words(said)
    if found:
        return "video", found
    parts = [part.strip() for part in re.split(r"[,.;?!]+\s+(?:so |and |then |just |please )*", said) if part.strip()]
    if len(parts) != 2:
        return None
    talk = lambda part: bool(re.match(r"(?:i|my|it|this|that|he|she|the|because|since|we)\b", part, re.I)) and len(part.split()) <= 8
    known = [understood(part) or (lambda one: one and ("video", one))(by_words(part)) for part in parts]
    one = known[0] or known[1]
    if one and (known[0] == known[1] or not all(known) and (talk(parts[known.index(None)]) or all(word in ALONG or word in ("save", "fix", "good", "great", "cool", "nice") for word in tokens(parts[known.index(None)])))):
        return one
    return None


ONLY_POINTING = re.compile(r".*\b(?:from|in|of|about|on|for) (?:this|that) (?:video|lecture|lesson|clip|tutorial|page|article|chart|product|item|recipe|channel)|(?:him|her|them|he|she|they) \w.*|(?:this|that|it|these|those|them)(?: (?:video|one|song|clip|episode|page))? (?:on|in|at|with|without|from|to|for|while|until|till|later|louder|quieter|faster|slower|again|tonight|tomorrow|now|next|instead|full ?screen|back)\b.*", re.I)
LIKE_THAT = re.compile(r"(?:(?:a|an|another|some|more|the|one|any|good)\b.*\b(?:of|like|about|after|before|on|for|similar to) (?:this|that|it|these|those)|the rest of (?:this|that|it))", re.I)
ASKED_IN = ("search_query", "q", "k", "query", "searchTerm", "searchterm", "keyword", "term", "text")


def newest_in_the_mail(action):
    """True for "the newest one from LinkedIn" with your mail up: that's an email, and not a video."""
    return bool(action) and action[0] == "video" and action[1][0] == "newest" and "mail.google.com" in (controls.FRONT.get("page") or "")


def not_a_search(action):
    """True for a search that's really about what's up: nobody wants a video called "this on the TV"."""
    if not action or action[0] != "url" or not isinstance(action[1], str) or "?" not in action[1]:
        return False
    asked = parse_qs(urlparse(action[1]).query)
    words = next((asked[name][0] for name in ASKED_IN if asked.get(name)), "")
    return bool(ONLY_POINTING.fullmatch(words) or LIKE_THAT.fullmatch(words) or re.fullmatch(r"the (?:newest|latest|most recent|next|last|first|second|third|top|best|other) (?:one|video|upload|episode)", words, re.I))


# ---------------------------------------------------------------- what's said in it, off the page's transcript

A_LINE = re.compile(r"(?:(?P<h>\d+) hours?, )?(?:(?P<m>\d+) minutes?, )?(?:(?P<s>\d+) seconds?|(?P<e>\d+) (?:minutes?|hours?)) (?P<w>\S.*)", re.S)
A_CHAPTER = re.compile(r"Chapter (\d+): (.+)", re.S)
NOTHING = set("a an the is are was were be been being do does did to of for on in at with about from and or if so just really very it its this that these those they them their he him his she her we us our you your i me my what which who when where how why can could will would should may might have has had get gets got go goes going thing things stuff there here then than as by up out not no yes all any some one more most much many like know mean means say says said talk talks talking tell use using used make makes made way work works part video".split())


def lines_of(names):
    """{"lines": [(seconds, words)], "chapters": [(seconds, title)]} from what's on the page once the transcript is open."""
    lines, chapters, waiting, started = [], [], None, False
    for name in names:
        if name.strip().lower() in ("transcript", "search transcript"):
            started = True
        chapter, line = A_CHAPTER.fullmatch(name), A_LINE.fullmatch(name) if started else None
        if chapter:
            started, waiting = True, chapter[2].strip()
        elif line and (not lines or lines[-1][0] <= clock(line)):
            lines.append((clock(line), re.sub(r"\s+", " ", line["w"]).strip()))
            if waiting:
                chapters.append((lines[-1][0], waiting))
                waiting = None
    if chapters and lines and chapters[0][0] > 0 and lines[0][0] == chapters[0][0]:
        chapters[0] = (0, chapters[0][1])
    return {"lines": lines, "chapters": chapters}


def clock(line):
    whole = int(line["e"] or 0) * (3600 if re.search(r"\d+ hours? \S", line[0]) and not line["m"] else 60)
    return int(line["h"] or 0) * 3600 + int(line["m"] or 0) * 60 + int(line["s"] or 0) + whole


def stem(word):
    """"borrowing", "borrowed" and "borrows" are one word here."""
    word = re.sub(r"'s$|'$", "", word.lower())
    if len(word) > 4:
        word = re.sub(r"(?:ies)$", "y", word)
        word = re.sub(r"(?:(?<=[sxz])es|(?<=[cs]h)es|(?<!s)s)$", "", word)
    for end in ("ing", "ed"):
        if word.endswith(end) and len(word) - len(end) > 2 and re.search(r"[aeiouy]", word[: -len(end)]):
            word = word[: -len(end)]
            word = re.sub(r"([bdgmnprt])\1$", r"\1", word)
            break
    return word.rstrip("e") if len(word) > 3 else word


def content(said):
    return [stem(word) for word in re.findall(r"[a-z0-9$%]+(?:'[a-z]+)?", said.lower()) if word not in NOTHING]


def where(about, heard, after=-1):
    """(seconds, the words there) for the part about that, or None. A chapter named for it comes first, then the place that has the most of it."""
    wanted = list(dict.fromkeys(content(about)))
    lines, chapters = heard["lines"], heard["chapters"]
    if not wanted or not lines and not chapters:
        return None
    if after < 0:
        named = [(len(set(wanted) & set(content(title))) / max(len(set(wanted) | set(content(title))), 1), -at, title) for at, title in chapters if set(wanted) <= set(content(title))]
        if named:
            _, at, title = max(named)
            return -at, title
    said = [content(words) for _, words in lines]
    common = {word: sum(word in line for line in said) for word in wanted}
    if not any(common.values()) or sum(1 for word in wanted if common[word]) < len(wanted) * 0.6:
        return None
    worth = {word: 1 / (1 + common[word] / 4) for word in wanted if common[word]}
    best = (0.0, 0, 0)
    for first in range(len(lines)):
        if lines[first][0] <= after or not set(said[first]) & set(worth):
            continue
        near = [at for at in range(first, min(first + 8, len(lines))) if lines[at][0] - lines[first][0] <= 40]
        here = {word for at in near for word in said[at] if word in worth}
        close = {word for at in near[:2] for word in said[at] if word in worth}
        times = sum(1 for at in near for word in set(said[at]) if word in worth)
        score = 3 * sum(worth[word] for word in here) + 1.5 * sum(worth[word] for word in close) + 0.25 * min(times, 6) * max(worth.values())
        if after >= 0 and score > 0 and len(here) == len(worth):
            return lines[first]
        if score > best[0] + 0.35:
            best = (score, -first, first)
    if after >= 0:
        return None
    _, _, first = best
    near = {word for at in range(first, min(first + 8, len(lines))) for word in said[at] if word in worth}
    return lines[first] if best[0] and len(near) >= len(wanted) * 0.6 else None


def chapters_in(source, page):
    """[(seconds, title)] off the page's own source, if it's this video's."""
    asked = parse_qs(urlparse(page).query).get("v", [page.rstrip("/").split("/")[-1]])[0]
    if not asked or f'"videoDetails":{{"videoId":"{asked}"' not in source:
        return []
    said = lambda words: html.unescape(json.loads(f'"{words}"')).strip()
    found = [(sum(int(part) * 60 ** place for place, part in enumerate(reversed(when.split(":")))), said(title)) for title, when in re.findall(r'"macroMarkersListItemRenderer":\{"title":\{"simpleText":"((?:[^"\\]|\\.)*)"\},"timeDescription":\{"simpleText":"([\d:]+)"', source)]
    found = found or [(int(when) // 1000, said(title)) for title, when in re.findall(r'"chapterRenderer":\{"title":\{"simpleText":"((?:[^"\\]|\\.)*)"\},"timeRangeStartMillis":(\d+)', source)]
    return sorted(dict.fromkeys(found))


def on_the_clock(seconds):
    """164 -> "2:44"."""
    hours, minutes, left = seconds // 3600, seconds % 3600 // 60, seconds % 60
    return f"{hours}:{minutes:02}:{left:02}" if hours else f"{minutes}:{left:02}"


def say_chapters(chapters):
    return "\n".join(f"{at}. {title}, {on_the_clock(start)}" for at, (start, title) in enumerate(chapters, 1))


def chapter_at(chapters, now):
    """Which chapter that's in, counting from 0. None when there are none."""
    return max((at for at, (start, _) in enumerate(chapters) if start <= now), default=0) if chapters else None


def pick_quality(menu, asked, now=""):
    """The line of the Quality menu that's wanted, or the nearest there is. Premium's own are left alone."""
    sizes = {int(match[1]): name for name in menu for match in [re.match(r"(\d{3,4})p", name)] if match and "premium" not in name.lower()}
    if asked == "auto":
        return next((name for name in menu if name.lower().startswith("auto")), None)
    if not sizes:
        return None
    if asked in ("best", "worst"):
        return sizes[max(sizes) if asked == "best" else min(sizes)]
    if asked == "lower":
        on_now = re.search(r"(\d{3,4})p", now)
        return sizes[max((size for size in sizes if size < int(on_now[1])), default=min(sizes))] if on_now else sizes[sorted(sizes)[len(sizes) // 2]]
    wanted = 1080 if asked == "hd" else int(asked)
    return sizes[max((size for size in sizes if size <= wanted), default=min(sizes))]


# ---------------------------------------------------------------- questions that need its words

SAYING = r"(?:say(?:s|ing)?|said|mean(?:s|t)?|talk(?:s|ing|ed)?|explain(?:s|ed|ing)?|mention(?:s|ed|ing)?|calculat\w+|recommend\w*|suggest\w*|us(?:e|es|ed|ing)|show(?:s|ed|ing)?|describ\w+|call(?:s|ed)?|right|wrong|correct|doing|did|do|does|getting|gets?|think(?:s)?|argu\w+|claim\w*|teach\w*|cover\w*|lying|serious|kidding|point)"
ABOUT_IT = re.compile(
    r"^(?:what|which|who|how|list|write|give|name|tell|pull|make|turn|pick)\b.*\b(?:in|from|out of) (?:this|that|it|here|this one)\b(?! (?:country|world|case|way|state|city|economy|market|year|week|month|app|chat|email|text|message|file|doc|document|sheet)\b)|\bsum (?:this|that|it) up\b|\b(?:he|she|he's|she's|his|he'd|she'd)\b|\b(?:this|the|that) (?:video|clip|lesson|lecture|episode|podcast|tutorial|interview|speech|guy|lady|woman|man|girl|speaker|teacher|instructor|coach|professor|host)\b"
    rf"|\b(?:he|she|they|he's|she's|they're|he'd|she'd)\b.*\b{SAYING}\b|\b{SAYING} (?:he|she|they)\b"
    r"|\b(?:turn|make) (?:this|that|it) into\b|\b(?:about|explain|summari[sz]e|recap) the (?:part|bit|section|chapter)\b|\bthe (?:part|bit|section|chapter) (?:about|on|where)\b|\b(?:did|do|have) i (?:just )?miss(?:ed)?\b|\b(?:main|key|big(?:gest)?|important) (?:points?|take ?-?aways?|ideas?|lessons?|things?)\b|\btake ?-?aways\b|\bcliff'?s? ?notes\b|\btl;? ?dr\b|\bthe gist\b|\bthat (?:last|part|bit|question|word|term)\b"
    r"|\b(?:summari[sz]e|recap|quiz me|test me|explain|break down|simplify|flash ?cards|take notes|notes)\b(?: \w+){0,4} (?:this|that|it)\b|\bbreak (?:this|that|it) down\b", re.I)


def about_it(text):
    """True when that's a question about what's said in the video that's up."""
    front = controls.FRONT
    return bool(A_VIDEO.search(front.get("page") or "") and not controls.CLAUDE_APP.search(front.get("app") or "") and ABOUT_IT.search(text.replace("\u2019", "'")))


def for_claude(heard, now=None):
    """What's said in it, with the times and the chapters, and where you are in it. A very long one is cut around that."""
    lines, starts = heard["lines"], dict(heard["chapters"])
    size = lambda line: len(line[1]) + len(on_the_clock(line[0])) + 4
    whole = sum(map(size, lines))
    first, last = 0, len(lines)
    if whole > MOST and lines:
        here = max((at for at, (start, _) in enumerate(lines) if start <= (now or 0)), default=0)
        first = last = here
        room = MOST
        while room > 0 and (first > 0 or last < len(lines)):
            if last < len(lines) and (last - here <= (here - first) / 2 or first == 0):
                room -= size(lines[last])
                last += 1
            else:
                first -= 1
                room -= size(lines[first])
    told, shown = [], set()
    for start, words in lines[first:last]:
        for at, title in starts.items():
            if at <= start and at not in shown:
                shown.add(at)
                told.append(f"\n## {title} ({on_the_clock(at)})")
        told.append(f"[{on_the_clock(start)}] {words}")
    about = f"I'm at {on_the_clock(int(now))} in it.\n" if now else ""
    cut = f"(It's a long one, so this is only {on_the_clock(lines[first][0])} to {on_the_clock(lines[last - 1][0])}.)\n" if lines and (first or last < len(lines)) else ""
    return f"{about}What's said in it, with the times:\n{cut}" + "\n".join(told).strip() if told else about.strip()


# ---------------------------------------------------------------- on the Mac


def the_app():
    import buttons
    import mac

    place = mac.front()
    return buttons.program(place["pid"], place["name"]) if place["name"] == "Safari" and place["pid"] and buttons.allowed() else None


def look(enough=lambda thing: False, seconds=2.5, most=6000, backwards=False):
    """What's on the page, in order: [Thing]. enough(thing) ends it early."""
    import buttons

    app = the_app()
    top = app and buttons.web_page(app)
    found = []
    for facts in buttons.walk(top, most=most, seconds=seconds, backwards=backwards) if top else ():
        name = facts.name(3 if facts.role in buttons.PRESS else 0) if facts.role in buttons.PRESS | buttons.OTHER | {"AXSlider"} else ""
        if name:
            found.append(buttons.Thing(facts.role, name, facts.spot, facts.element))
            if enough(found[-1]):
                break
    return found


BUTTONS = {"AXButton", "AXPopUpButton", "AXMenuButton", "AXMenuItem", "AXCheckBox", "AXRadioButton", "AXTab", "AXLink"}


def wait_for(called, seconds=3.0, after=None, roles=BUTTONS, popped_up=False):
    """The first thing called that, once it's there. after: only past one called this. popped_up: it's on a menu, and pages put those at their very end."""
    import mac

    stop, form, past = time.time() + seconds, re.compile(called, re.I | re.S), after and re.compile(after, re.I)
    while True:
        found = []

        def enough(thing):
            if past and not found:
                if past.fullmatch(thing.name):
                    found.append(None)
            elif thing.role in roles and form.fullmatch(thing.name):
                found.append(thing)
            return bool(found) and found[-1] is not None

        look(enough, backwards=popped_up)
        if found and found[-1]:
            return found[-1]
        if time.time() > stop or mac.HOLDING:
            return None
        time.sleep(0.2)


def press(called, seconds=3.0, after=None, roles=BUTTONS, popped_up=False):
    import buttons

    thing = wait_for(called, seconds, after, roles, popped_up)
    return thing if thing and buttons.press(thing) else None


PLAYS = r"(?:Play|Pause|Replay)(?: keyboard shortcut k| \(k\))?"
ITS_CLOCK = r"(?:\d+ \w+ ?)+ of (?:\d+ \w+ ?)+"
FULL = r"(?:exit )?full ?screen(?: keyboard shortcut f| \(f\))?"


def the_picture(go_to_it=True):
    """Where the picture is on the screen, going by the first and last buttons under it: (left, top, width, height). It scrolls back up to it when you've gone past. None when it isn't there."""
    import buttons

    for again in (False, True):
        app = the_app()
        room = app and buttons.page_area(app)
        first = last = None
        for thing in look(lambda thing: re.fullmatch(FULL, thing.name, re.I)):
            first = first or (thing if re.fullmatch(PLAYS, thing.name) else None)
            last = thing if re.fullmatch(FULL, thing.name, re.I) else None
        if not room or not first or not last or not first.spot or not last.spot:
            return None
        left, bottom, wide = first.spot[0], min(first.spot[1], last.spot[1]), last.spot[0] + last.spot[2] - first.spot[0]
        tall = wide * 9 / 16
        if wide >= 200 and room[1] < bottom - tall / 2 < room[1] + room[3]:
            return left, bottom - tall, wide, tall
        if again or not go_to_it:
            break
        import mac

        if not buttons.to_the_top(app):  # you've scrolled down past it
            mac.scroll(("up", "end"))
        time.sleep(0.6)
    return None


def where_it_is():
    """(seconds in, seconds long), or (None, None). YouTube only keeps its clock right while its controls show, and they show when the pointer passes over."""
    import buttons
    import facts

    picture = the_picture()
    if picture:
        buttons.pass_over(picture)
    clock_ = next((thing for thing in look(lambda thing: re.fullmatch(ITS_CLOCK, thing.name)) if re.fullmatch(ITS_CLOCK, thing.name)), None)
    if not clock_:
        return None, None
    now, _, whole = clock_.name.partition(" of ")
    return facts.clock(now), facts.clock(whole)


def past_the_ad(limit=30):
    """Waits for an ad to be over, and skips it as soon as YouTube lets you. Nothing in the video itself can be reached until then. False if it's still going."""
    import buttons
    import mac
    from hud import tell

    stop, told = time.time() + limit, False
    while time.time() < stop and not mac.HOLDING:
        ad = skip = None
        for thing in look(lambda thing: re.fullmatch(PLAYS, thing.name)):
            if re.fullmatch(r"my ad center|visit advertiser.*|sponsored\b.*", thing.name, re.I):
                ad = thing
            elif thing.role in BUTTONS and re.fullmatch(r"skip(?: ads?)?", thing.name, re.I):
                skip = thing
        if not ad and not skip:
            return True
        if skip:
            buttons.press(skip)
        elif not told:
            tell("There's an ad on. I'll do it as soon as that's over.")
            told = True
        time.sleep(0.6)
    if not mac.HOLDING:
        tell("The ad's still going. Ask me again when it's over.")
    return False


def go_to(at, whole):
    """Goes to a moment with YouTube's own keys, so nothing has to load again: a number for the tenth it's in, then ten and five seconds at a time. It lands up to five seconds early."""
    import mac

    at = max(0, min(at, whole))
    tenth = min(9, int(10 * at / whole)) if whole else 0
    left = at - tenth * whole / 10
    done = mac.press(str(tenth))
    if done and left >= 10:
        done = mac.press("l", times=int(left // 10))
    return done and (mac.press("right") if left % 10 >= 5 else True)


def all_read():
    """Tells look() when it's past the end of the transcript, so it doesn't go on through the comments."""
    seen = {"lines": 0, "since": 0}

    def past_it(thing):
        if A_LINE.fullmatch(thing.name) or A_CHAPTER.fullmatch(thing.name):
            seen.update(lines=seen["lines"] + 1, since=0)
        elif thing.role in BUTTONS:
            seen["since"] += 1
        return seen["lines"] > 5 and seen["since"] > 6

    return past_it


def read_it(tab, seconds=9.0):
    """What's said in the video that's up: lines and chapters. It opens the transcript, and puts it away again unless it was open."""
    import buttons
    import mac

    page = tab["address"].split("&")[0]
    if HEARD.get("page") == page and HEARD.get("lines"):
        return HEARD
    if SILENT.get("page") == page and time.time() - SILENT["time"] < 900:
        return {"lines": [], "chapters": []}
    open_already = wait_for(r"Search transcript|Transcript settings", 0.1, roles=BUTTONS | {"AXTextField", "AXSearchField"})
    if not open_already:
        there = wait_for(r"Show transcript", 0.1)
        if not there and press(r"\W*more", 2.5, after=PLAYS):
            there = wait_for(r"Show transcript", 2.5)
        if not there or not buttons.press(there):
            SILENT.update(page=page, time=time.time())
            return {"lines": [], "chapters": []}
    stop, heard, before = time.time() + seconds, {"lines": [], "chapters": []}, -1
    while time.time() < stop and not mac.HOLDING:
        heard = lines_of([thing.name for thing in look(all_read(), seconds=6, most=40_000)])
        if heard["lines"] and len(heard["lines"]) == before:
            break
        before = len(heard["lines"])
        time.sleep(0.35)
    if heard["lines"]:
        HEARD.clear()
        HEARD.update(page=page, **heard)
    return heard


def as_it_is():
    """What to put back afterwards: (is the transcript open, does the picture show)."""
    return bool(wait_for(r"Transcript settings", 0.1)), bool(the_picture(False))


def put_back(was_open, showed):
    """Closes the transcript if she opened it, and goes back up to the picture. In a small window, YouTube scrolls down to the transcript."""
    if not was_open and wait_for(r"Transcript settings", 0.1):
        press(r"Close", 0.6, after=r"Transcript")
        time.sleep(0.2)
    if showed:
        the_picture()


def its_words(tab):
    """What Claude gets for a question about the video: what's said in it, and where you are. "" when it has no transcript."""
    from hud import tell

    if HEARD.get("page") != tab["address"].split("&")[0]:
        tell("Reading what's said in the video\u2026")
    before = as_it_is()
    heard = read_it(tab)
    put_back(*before)
    now, _ = where_it_is()
    return for_claude(heard, now) if heard["lines"] else ""


def do_loop(on_):
    """Loop is on the menu you get by right-clicking the picture itself."""
    import buttons
    import mac
    from hud import tell

    picture = past_the_ad() and the_picture()
    if picture is False:
        return False
    if not picture:
        tell("I can't see the picture, so I can't get to its menu.")
        return False
    item = None
    for _ in range(2):  # with its menu up already, the first one brings up Safari's own instead
        buttons.click_at(picture, right=True)
        item = wait_for(r"Loop", 1.2, popped_up=True)
        if item:
            break
        mac.press("escape")
        time.sleep(0.3)
    if not item:
        tell("I don't see Loop in this video's menu.")
        return False
    looping = buttons.is_on(item)
    if looping is on_ and looping is not None:
        mac.press("escape")
        tell("It's already on repeat." if on_ else "It isn't on repeat.")
        return True
    done = buttons.press(item)
    tell("It'll play over and over. Say \u201cstop looping\u201d when you've had enough." if on_ else "Okay, no more repeating.")
    return done


def do_quality(asked):
    import buttons
    from hud import tell

    if not past_the_ad():
        return False
    row = wait_for(r"Quality\b.*", 0.1)
    if not row:
        if not press(r"Settings", 1.5, after=PLAYS, roles={"AXPopUpButton", "AXMenuButton", "AXButton"}):
            tell("I can't get to this video's settings.")
            return False
        row = wait_for(r"Quality\b.*", 1.5)
    now = row.name.partition(" ")[2] if row else ""
    if not row or not buttons.press(row):
        tell("I don't see how to change the quality of this one.")
        return False
    first = wait_for(r"\d{3,4}p.*|Auto", 1.5)
    menu = [thing for thing in look() if thing.role == "AXMenuItem" and re.match(r"\d{3,4}p|Auto", thing.name)] if first else []
    name = pick_quality([thing.name for thing in menu], asked, now)
    if not name:
        tell("I don't see any other quality for this one.")
        return False
    done = buttons.press(next(thing for thing in menu if thing.name == name))
    size = re.match(r"\d+p", name)
    short = size[0] if size else "Auto"
    most = asked.isdigit() and size and int(size[0][:-1]) < int(asked)
    tell(f"{short} is the best this one has." if most else f"{short}. It can take a few seconds to sharpen up." if asked not in ("auto", "lower", "worst") else short)
    return done


def do_later(on_):
    import buttons
    import mac
    from hud import tell

    if not press(r"Save to playlist|Save", 1.0, after=PLAYS) and not (press(r"More actions", 1.0, after=PLAYS) and press(r"Save(?: to playlist)?", 1.5, popped_up=True)):
        tell("I don't see the Save button.")
        return False
    row = wait_for(r"Watch later\b.*", 2.5, popped_up=True)
    if not row:
        tell("YouTube didn't show your lists. You might need to sign in.")
        return False
    saved = not re.search(r"not selected", row.name, re.I) and bool(re.search(r"selected", row.name, re.I))
    done = saved == on_ or buttons.press(row)
    time.sleep(0.4)
    mac.press("escape")
    tell(("It's already in Watch later." if saved else "Saved to Watch later. Say \u201copen my watch later\u201d to see the list.") if on_ else "Took it off Watch later." if saved else "It isn't in Watch later.")
    return bool(done)


def do_autoplay(on_):
    import buttons
    from hud import tell

    switch = wait_for(r"Autoplay is (?:on|off)", 1.5)
    if not switch:
        tell("I don't see the autoplay switch on this one.")
        return False
    done = switch.name.lower().endswith("on") == on_ or buttons.press(switch)
    tell("The next one plays by itself." if on_ else "It'll stop when this one ends.")
    return bool(done)


def do_tv(_):
    from hud import tell

    if not press(r"AirPlay", 1.5, after=PLAYS):
        tell("I don't see AirPlay on this one. The other way: Control Center, then Screen Mirroring.")
        return False
    tell("Pick your TV.")
    return True


def do_corner(small):
    import mac
    from hud import tell

    done = mac.press("i")
    if small is not False:
        tell("It's in the corner. Say \u201cmake it big again\u201d to bring it back.")
    return done


def do_end(before):
    """The end of it, or its last few minutes."""
    from hud import tell

    if not past_the_ad():
        return False
    _, whole = where_it_is()
    if not whole:
        tell("I can't tell how long this one is.")
        return False
    return go_to(max(0, whole - (before or 5)), whole)


def do_middle(_):
    import mac

    return past_the_ad() and mac.press("5")


def its_chapters(tab):
    import safari

    return chapters_in(safari.page_source(tab), tab["address"]) or (HEARD.get("chapters") if HEARD.get("page") == tab["address"].split("&")[0] else None) or read_it(tab)["chapters"]


def do_chapters(_):
    import safari
    import spots
    from hud import tell

    chapters = its_chapters(safari.front_tab())
    if not chapters:
        tell("This one isn't divided into chapters.")
        return False
    return spots.tell_you(say_chapters(chapters) + "\nSay \u201cgo to chapter 2\u201d, or \u201cskip to the part about\u201d something.")


def go_there(at):
    """Goes to a moment in the video. With the transcript open, by the line itself."""
    import buttons

    there = None
    for thing in look(all_read(), seconds=6, most=40_000) if wait_for(r"Transcript settings", 0.1) else ():
        line = A_LINE.fullmatch(thing.name) if thing.role in BUTTONS else None
        if line and clock(line) <= at:
            there = thing
        elif line and there:
            break
    if there:
        return buttons.press(there)
    _, whole = where_it_is()
    return bool(whole) and go_to(at, whole)


def do_part(about):
    """"Skip to the part about rates." No words: the next place that comes up."""
    import safari
    import spots
    from hud import tell

    tab = safari.front_tab()
    page = tab["address"].split("&")[0]
    again = not about
    if again and LOOKED.get("page") != tab["address"] and LOOKED.get("page", "").split("&")[0] != page:
        return False
    about = about or LOOKED["about"]
    if not past_the_ad():
        return False
    before = as_it_is()
    chapters = [] if again else chapters_in(safari.page_source(tab), tab["address"])
    found = where(about, {"lines": [], "chapters": chapters})  # one that's named for it is quicker than reading the whole thing
    if not found:
        if HEARD.get("page") != page:
            tell(f"Looking for {about}\u2026")
        heard = read_it(tab)
        if not heard["lines"]:
            tell("This one doesn't come with a transcript, so I can't tell where things are said.")
            return True
        found = where(about, heard, LOOKED["at"] + 20 if again else -1)
    if not found:
        put_back(*before)
        tell(f"That's the only place I found about {about}." if again else f"I don't see anything about {about} in what's said, in so many words.")
        return True if again else "ask"  # Claude may see what's meant
    at, words = found
    gone = go_there(at)
    put_back(*before)
    LOOKED.clear()
    LOOKED.update(page=tab["address"], about=about, at=at)
    short = words if len(words) < 111 else words[:110].rstrip() + "\u2026"
    tell(f"{on_the_clock(at)}: \u201c{short}\u201d")
    return gone


def do_chapter(which):
    import safari
    from hud import tell

    tab = safari.front_tab()
    chapters = its_chapters(tab)
    if not chapters:
        if which == 1:  # "skip the intro", with nothing to say where it ends
            import mac

            tell("This one has no chapters, so I skipped 30 seconds.")
            return mac.press("l", times=3)
        tell("This one isn't divided into chapters.")
        return False
    now, _ = where_it_is()
    here = chapter_at(chapters, now or 0)
    if which == "now":
        import mac

        return mac.speak(f"{chapters[here][1]}. That's number {here + 1} of {len(chapters)}.")
    to = here + which if isinstance(which, int) else len(chapters) - 1 if which == "last" else int(which) - 1
    if not 0 <= to < len(chapters):
        tell(f"There are only {len(chapters)}." if to >= len(chapters) and not isinstance(which, int) else "That was the last one." if to >= len(chapters) else "This is the first one.")
        return False
    start, title = chapters[to]
    if not past_the_ad():
        return False
    done = go_there(start)
    if not done:
        page = re.sub(r"&t=\d+s?", "", tab["address"])
        done = safari.go_to(tab, f"{page}&t={start}s")
    tell(f"{title}, {on_the_clock(start)}")
    return bool(done)


def do_transcript(_):
    from hud import tell

    if wait_for(r"Transcript settings", 0.1) or press(r"Show transcript", 0.2) or press(r"\W*more", 2.0, after=PLAYS) and press(r"Show transcript", 2.5):
        tell("The transcript")
        return True
    tell("This one doesn't come with a transcript.")
    return False


def do_newest(name):
    """"Play the newest Rick Shiels video". YouTube puts "Latest from ..." right under the channel you searched for. Not there? Then it's the first one on the channel's own page."""
    import buttons
    import commands
    import links
    import mac
    import safari
    from hud import tell

    page, before = commands.search_site("youtube", name), safari.looking_at()
    if not safari.open_page(page):
        return False
    newest, tab, stop, quiet = None, None, time.time() + 9, 0
    while not newest and quiet < 3 and time.time() < stop and not mac.HOLDING:
        tab = safari.front_tab()
        if tab and "/results" in tab["address"]:
            source = safari.page_source(tab)
            fresh = source != before[1] and links.up_to_date(tab["address"], source)
            newest, app = fresh and links.newest(source) or None, the_app()
            under = None if newest or not app else buttons.after_heading(app, r"latest from ", "/watch?v=")
            newest = links.Link("video", under[0], under[1]) if under else newest
            quiet += bool(fresh and links.youtube(source) or app and len(buttons.links_in_view(app)) > 12)  # the page is all there, and that part isn't on it
        if not newest:
            time.sleep(0.4)
    channel = None if newest or not tab else next((link for link in safari.read_page(tab) if link.kind == "channel"), None)
    if channel:
        there, before = channel.address.split("?")[0].rstrip("/") + "/videos", safari.looking_at()
        if safari.go_to(tab, there):
            safari.wait_for_page(there, before, 6, lambda: bool(mac.HOLDING))
            tab = safari.front_tab()
            newest = tab and next((link for link in safari.read_page(tab) if link.kind == "video"), None)
    if not newest or not safari.go_to(safari.front_tab(), newest.address):
        tell(f"I don't see a channel called {name}, so here's what YouTube found.")
        return False
    tell(f"Opening the newest one: {newest.title[:80]}")
    return True


DOES = {"newest": do_newest, "loop": do_loop, "quality": do_quality, "later": do_later, "autoplay": do_autoplay, "tv": do_tv, "corner": do_corner, "end": do_end, "middle": do_middle, "chapters": do_chapters, "chapter": do_chapter, "part": do_part, "transcript": do_transcript}
