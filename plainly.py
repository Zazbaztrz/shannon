"""plainly.py: takes off what people put around a request, so "hold on, do me a favor and pull up MNQ real quick, thanks man" is "pull up MNQ".

without_end(text) drops endings that never mean anything: "if you can", "or something", "thanks bro".
without_start(text) drops a run-up that can't be anything else: "one sec, ...", "do me a favor, ...".
ways(text, in_claude) gives plainer ways to read the rest. commands.py tries those when the words as they are don't work out,
so "hold on to that thought" and "let me think about it" stay what they are.
"""
import re

import vocab

# ---------------------------------------------------------------- the end of a sentence

A_SEC = r"(?:sec(?:ond)?|minute|min|moment|chance)"
FRIEND = r"(?:bro|dude|homie|bruh|my guy|my man|my dude|my friend|shannon)"
THANKS = rf"(?:(?:please and )?thank you(?: so much| very much| kindly)?|(?:many )?thanks(?: so much| a lot| a ton| a bunch| again)?|(?:i )?(?:really )?appreciate (?:it|you|that)|much appreciated)(?:[\s,]+(?:man|buddy|{FRIEND}))?"
SAFE_END = re.compile(  # never part of what you're asking for
    rf"(?:[\s,.!?;]+)(?:{THANKS}|please|pretty please|for me|{FRIEND}|(?:real|really|right|super) (?:quick|fast)|quickly|"
    rf"if (?:you (?:can|could|would|want(?: to)?|don't mind|get a {A_SEC}|have a {A_SEC})|possible|at all possible|that's (?:okay|ok|cool|alright|all right|possible|not too much(?: trouble)?)|it's not too much(?: trouble)?)|"
    rf"when(?:ever)? (?:you (?:can|get (?:a|the) {A_SEC}|have (?:a|the) {A_SEC}|are ready)|you're ready|possible)|as soon as (?:you can|possible)|asap|"
    r"or (?:something|anything|whatever)(?: like that| it is| it's called| you call it| that is)?|and (?:stuff|whatnot|all that)(?: like that)?|"
    r"(?<!who )(?<!what )(?<!how )(?<!where )(?<!when )(?<!why )(?:will|would|can|could) (?:you|ya)(?: please)?|i guess|if that makes sense|right (?:now|away)|though|actually|also)\W*$", re.I)
KEEPS_ITS_END = re.compile(  # everything after these is yours, word for word
    r"^\W*(?:(?:hey|ok|okay|and|now|then|please|can you|could you|shannon|so|just)[\s,]+)*(?:type|text|note|message|tell|ask|say|write|dictate|send|claude|(?:make|take|leave|add|jot(?: down)?) (?:me )?(?:a|another|this) ?(?:new |quick )?note|note to self|reply|respond|email|comment|post|tweet|call it|name it|rename|"
    r"how (?:do|would) (?:you|i) (?:say|spell|write)|spell|translate|learn|remember|when i say|if i say|whenever i say)\b", re.I)
ABOUT_ITSELF = re.compile(r"\b(?:quit|close|exit|stop|start|open|launch|run|restart|reload|refresh|update|upgrade|kill|shut|up|off|down|on|out|night|morning|bye|hello|hi|hey|use|using|teach|is|are|was|about|with|for|from|what's|who's|how's|called|named|love|like|hate|test|check|fix|building|build|using)$", re.I)  # "quit Shannon", "speed up Shannon"
A_LIST = re.compile(r"^\W*(?:(?:hey|ok|okay|and|now|then|please|can you|could you|shannon|so|just)[\s,]+)*(?:remind|add|put)\b", re.I)  # "remind me to send her a thank you"
JOINED = re.compile(r"\b(?:a|an|the|say|saying|says|said|her|his|my|your|our|their|big|no|to|of|with|called|do|did|if|as|or|and|is|are|was|for|from|by|about|like|than|into|not|but|be|been|being)$", re.I)  # "...to say thank you": it's part of the sentence


def without_end(text):
    """"Go to YouTube if you can, thanks bro" -> "Go to YouTube"."""
    if KEEPS_ITS_END.match(text):
        return text
    kept = text
    while_ = A_WHILE.search(kept)
    if while_ and while_.start() > 4 and (not TAKES_TIME.search(kept) or re.search(rf"\b(?:chart|back|pull|show)\b", kept, re.I) and not re.search(r"\b(?:timer|alarm|awake|mute|skip|rewind|ahead|forward|go back|last|past|record)\b", kept, re.I) or re.search(r"\b(?:timer|awake|remind|skip|back) .*\b(?:\d+|\w+ty|two|three|five|ten|fifteen) \w+", kept[: while_.start()], re.I)):
        kept = kept[: while_.start()]
    for _ in range(4):
        match = SAFE_END.search(kept)
        if not match or match.start() < 2 or JOINED.search(kept[: match.start()].rstrip(" ,.!?;")):
            break
        if re.search(r"shannon\W*$", match.group(), re.I) and ABOUT_ITSELF.search(kept[: match.start()]) and (not re.match(r"\s*[,.!?;]", match.group()) or re.search(r"\b(?:night|morning|bye|hello|hi|hey|off|quit|down)$", kept[: match.start()], re.I)):
            break
        first = re.search(r"([A-Za-z]+)$", kept[: match.start()])
        if first and re.fullmatch(r"\s+shannon\W*", match.group(), re.I) and (first[1].lower() == "claude" or first[1][0].isupper() and first[1].lower() in vocab.FIRST_NAMES):
            break  # "search for Claude Shannon"
        if A_LIST.match(text) and not re.match(r"\s*[,.!?;]|\s+(?:please|for me|(?:real|really) quick)\b", match.group(), re.I):
            break
        shorter = kept[: match.start()].rstrip(" ,;")
        if not shorter or len(shorter.split()) == 1 and not VERB_ALONE.fullmatch(shorter.strip(" .!?")):
            break
        kept = shorter
    return kept


A_WHILE = re.compile(rf"[\s,.]+for (?:just )?(?:a|one) (?:(?:quick|little|hot|short) )?(?:{A_SEC}|bit|while)\W*$", re.I)  # "pull up Nvidia for a minute" isn't about the one minute chart
TAKES_TIME = re.compile(r"\b(?:timer|alarm|awake|snooze|(?:un)?mute|wait|remind|pause|quiet|silence|disturb|sleep|last|past|skip|back|rewind|ahead|forward|chart|every|record|focus|breathe|meditate)\b", re.I)
VERB_ALONE = re.compile(r"(?:pause|stop|play|mute|unmute|refresh|reload|undo|redo|louder|quieter|next|previous|skip|back|save|copy|paste|scroll|minimi[sz]e|maximi[sz]e|rewind|resume|continue|screenshot|enter|return|escape|fullscreen|[A-Z][A-Z0-9]{1,4}|[a-z]{2,}(?:tube|flix|mail))", re.I)
MAYBE_END = re.compile(  # could be part of a name or a search ("Apocalypse Now", "Spider-Man"), so these only come off when that makes sense of the rest
    rf"(?:[\s,.!?;]+)(?P<e>now|again|today|tonight|too|then|instead|okay|ok|alright|all right|yeah|yep|yes|man|buddy|boss|chief|first|next|already|finally|quick|anyways?|one more time|once more|another time|this time|you know(?: what i mean| what i'm saying)?|for (?:a|one) (?:quick |little |hot )?(?:sec(?:ond)?|minute|min|moment|bit|while)|a (?:sec(?:ond)?|minute|bit)|"
    r"(?:on|for) (?:the|my) (?:screen|computer|mac|laptop)|to look at|so i can (?:see|look|check)(?: (?:it|that|this))?|i (?:wanna|want to|need to|gotta) (?:see|look at|check)(?: (?:it|that|this|something))?)\W*$", re.I)
NOT_AN_END = re.compile(r"\b(?:apocalypse|not|right|it's|i'm|you're|we're|they're|is|are|am|be|me|every|until|until|by|up to|even|here|there|just|back|once|never|ever|this|that|what|who|how|a|an|the|and|or|of|for|spider|iron|bat|super|ant|burning|rocket|old|big|best|young|rain|yes|no|one|two|mega|pac|cat|wolf|house|dead|la la)$", re.I)

# ---------------------------------------------------------------- the start of a sentence

VERB = (r"(?:pull|bring|throw|put|pop|get|go|head|hop|jump|take|open|launch|start|load|fire|close|exit|quit|shut|hide|minimi[sz]e|maximi[sz]e|make|move|switch|change|flip|swap|set|turn|crank|bump|raise|lower|mute|unmute|pause|stop|play|"
        r"resume|skip|rewind|fast|replay|repeat|restart|scroll|zoom|click|press|hit|tap|select|search|google|look|find|check|show|give|read|type|text|call|facetime|remind|cancel|refresh|reload|undo|redo|copy|paste|screenshot|record|lock|dim|"
        r"brighten|keep|translate|define|calculate|convert|compare|watch|listen|let|drop|add|full|next|previous|back|louder|quieter|run|do|tell|now|quit|email|message|note|snooze|continue|slide|navigate|visit|view|see|grab|name|schedule|split|tile|same|any|archive|accept|reject|share|spell|mark|clear|print|export|save|bookmark)")
QUESTION = r"(?:what|what's|whats|how|how's|hows|how'd|where|where's|wheres|when|when's|who|who's|which|is|are|does|did|has|will|can|could|would|why|why's)"
STARTS = re.compile(rf"(?:{VERB}|{QUESTION})\b", re.I)
ASKING = re.compile(r"(?:" + "|".join((  # "do me a favor and", "what I need you to do is"
    r"(?:(?:can|could|would|will) you )?(?:please )?do me a (?:(?:quick|big|huge|solid|small|little|real) )*(?:favor|favour|solid)(?: real quick| please)?(?:[\s,]+and)?",
    r"(?:what|all|(?:the|one|another) (?:(?:first|next|only|other|last) )?thing)(?: that)? (?:i|we)(?:'d| would)?(?: really| just)? (?:need|want|like)(?: for)?(?: you)?(?: to)?(?: do)?(?: for me)?(?: (?:right )?now| next| first| here| today)*(?: is|'s)(?: (?:for you to|that you|you to|you|to|go ahead and|just))*",
    r"(?:is there|there's|do you have) (?:any|a|some) (?:way|chance|possibility)(?: that)? (?:you|we|i)(?: can| could| might)(?: be able to)?",
    r"(?:any|a) (?:way|chance)(?: that)? (?:you|we|i) (?:can|could)", r"(?:(?:do|don't) )?(?:you )?think (?:you|we) (?:can|could)", r"(?:(?:would|will|are) you|you) (?:be )?able to",
    r"(?:(?:would|do) you )?mind if (?:you|we|i)(?: could| can)?", r"(?:can|could) i (?:get|ask|have) you to", r"i(?:'m| am) (?:just )?(?:gonna|going to) (?:need|want|ask)(?: for)? you to", r"i (?:need|want) for you to",
    r"i(?:'d| would) (?:love|appreciate|love it|appreciate it)(?: for| if) you(?: to| could| can| would)?", r"(?:it(?:'d| would) be|that would be|be) (?:great|nice|cool|awesome|amazing|helpful|sweet) if (?:you|we) (?:can|could|would)",
    r"(?:go on|go ahead)(?: and)?(?: just)?", r"(?:be sure|make sure)(?: you| to)?", r"see if you (?:can|could)", r"i was (?:gonna|going to|about to) (?:ask|say|tell you|see)(?: you)?(?: to| if you (?:can|could)| can you| could you)?",
)) + r")(?=[\s,.:;\-]+\S)", re.I)
STALLING = re.compile(r"(?:" + "|".join((  # "hold on", "you know what", "okay cool"
    rf"(?:hold|hang) (?:on|up)(?: (?:a|one) {A_SEC})?", rf"wait(?: (?:a|one) {A_SEC})?", rf"(?:just )?(?:one|a|give me (?:one|a)) (?:quick )?{A_SEC}(?: please)?", r"you know what(?: i (?:want|need|think))?", r"know what", r"let me think", r"let's see(?: here)?", r"what was it",
    r"my bad", r"oops|whoops", r"excuse me", r"(?:real |really |super )?quick(?: question| one| thing| favor)?", r"right", r"bet", r"say less", r"(?:that's |that is |it's |this is |all |looks |sounds |pretty |very |so )?(?:cool|nice|great|perfect|sweet|awesome|good|excellent|amazing|wonderful|fantastic|beautiful|lovely|dope|sick|fire|fine|better|it|right|the one|interesting|crazy|wild|insane)",
    r"thanks(?: man| bro| dude| a lot| so much| shannon)?", r"thank you(?: so much| very much| shannon)?", r"appreciate it", r"(?:oh )?(?:yeah|yes|yep|yup|yea|ya)(?: please| sir| man| bro| okay)?", r"sure(?: thing)?|uh huh|mm ?hmm|mhm|of course|definitely|for sure|absolutely|no (?:problem|worries)", r"no|nope|nah",
    r"oh(?: my god| man| snap| shoot| no| boy)?|ooh|ah|hmm+|huh|well|so|and|but|or|okay|ok|k|alright|all right|now|then|next|also|plus|um+|uh+|er+|like um|the uh", r"first(?: off| of all| thing(?:s first)?)?|for (?:now|starters)|to start(?: off)?|anyways?|at this point|before (?:i|we) forget|speaking of(?: which)?|by the way|oh and",
    r"while (?:i|we|you)(?:'m|'re| am| are) (?:at it|here|thinking about it|on (?:it|that|the subject))", r"like|maybe|perhaps|actually|basically|honestly|literally|seriously|obviously|i think|i guess|i mean|kind of|kinda|sort of|just|please|pretty please|listen|look|check it(?: out)?|check this out|say|yo|hey(?: there)?|hi(?: there)?|hello|dude|bro|bruh|man|buddy|homie|sir|shannon|janin|friend",
    rf"if (?:you (?:can|could|don't mind|want(?: to)?|get a {A_SEC}|have a {A_SEC})|possible|that's (?:ok|okay|cool|possible|alright))", rf"when(?:ever)? you (?:can|get a {A_SEC}|have a {A_SEC}|are ready|'re ready)", r"got it|love it|there (?:we|you) go|there it is|that works|makes sense|good (?:job|stuff|work|one|morning|afternoon|evening|night)|nice (?:job|work|one|try)|never ?mind(?: that)?|forget (?:it|that)|my turn|here we go|let's go(?= (?:pull|open|search|go)\b)",
)) + r")(?=[\s,.:;!?\-]+\S)", re.I)
REPLY = re.compile(r"^\W*(?:(?:okay|ok|oh|well|so)[\s,]+)*(?:yeah|yes|yep|yup|yea|ya|sure|no|nope|nah|right|of course|definitely|absolutely|correct|exactly|uh huh|mhm)\b", re.I)
MYSELF = re.compile(  # "let me just pull up MNQ", "we should probably close this": only for things nobody says about anything else
    r"(?:let me(?: just| go ahead and| quickly| real quick)*|(?:we|i)(?: really| just| probably)? (?:need to|should|gotta|have to|had better|better|got to|might as well|wanna|want to|could|can)(?: just| go ahead and| probably)*|(?:i'd|i would|we'd) (?:like|love) to|"
    r"(?:i'm|i am|we're) (?:just )?(?:gonna|going to|trying to|about to|looking to|ready to)(?: just)?|(?:i was|i've been) (?:just )?trying to|(?:trying|ready|time|need|want) to|it's time to|help me(?: to)?|(?:how about|what if) (?:we|you|i)(?: just)?|why don't (?:we|you)(?: just| go ahead and)?|"
    r"(?:you|we) (?:can|should|could|need to|have to|gotta)(?: just| go ahead and| probably)*|do you wanna|do you want to|wanna|gotta)(?=[\s,]+\S)", re.I)
MY_OWN = re.compile(  # what can follow those
    r"(?:pull (?:me )?up|open(?: up)?|bring up|go (?:to|back|on|over)|get (?:to|on|back to|over to)|switch|flip|jump|hop|close|scroll|zoom|search|look up|google|click|mute|unmute|pause|play|skip|rewind|turn (?:it|this|that|the|down|up|off|on)|refresh|reload|minimi[sz]e|"
    r"take a (?:look|screenshot|picture)|look at|see|check|find|how much|what time|change (?:it|this|the)|set (?:a|an|my)|start (?:a|the)|watch|listen|read (?:me|it to me|this to me)|full screen|make (?:it|this|that) (?:bigger|smaller|louder|quieter|full)|head|move (?:it|this)|put (?:it|this|on)|show)\b", re.I)

# ---------------------------------------------------------------- the middle

PUTS_RIGHT = re.compile(r"^(?:oh |ok(?:ay)? )?(?:no|nope|nah|wait|actually|sorry|oops|whoops|i mean|never ?mind|not|forget it|my bad)\b(?! a )", re.I)  # "no, the second one": those say the last thing was wrong
NOT_A_NUMBER = re.compile(rf"(?:(?:wait|hold on|hang on|hold up|just|okay|ok|oh)[\s,]+)*(?:(?:a|one|1) (?:quick )?{A_SEC}(?: please)?|hold up|hang on|hold on)$", re.I)  # "one sec, skip ahead thirty seconds"


def without_start(text):
    """"One sec, do me a favor, search for golf tips" -> "search for golf tips". Only where there's a pause after it, and a request after that."""
    rest = text.strip()
    if re.match(r"(?:hey|hi|hello|ok|okay|yo)[\s,]+(?:google|siri|alexa|claude)\b", rest, re.I):
        return text
    for _ in range(5):
        lead = None if PUTS_RIGHT.match(rest) else ASKING.match(rest) or STALLING.match(rest)
        if not lead:
            break
        after = rest[lead.end():]
        paused = re.match(r"\s*[,.!?:;]", after)
        after = after.lstrip(" ,.!?;:-")
        if not STARTS.match(after) and not STALLING.match(after) and not ASKING.match(after) or not paused and not NOT_A_NUMBER.fullmatch(lead.group()) or re.match(r"next\b", lead.group(), re.I) and re.match(r"next\b", after, re.I):
            break
        rest = after
    return rest if rest != text.strip() and STARTS.match(rest) else text


LIKE = re.compile(r"(?P<b>(?:^|\b(?:up|to|of|for|on|at|in|me|open|play|find|it|with|and|you|search|watch|just|maybe|a|the|some|uh|um|now|please|back|go)))[\s,]+like[\s,]+(?=(?:a|an|the|some|my|that|this|to|on|for|go|pull|open|like|\d|(?-i:[A-Z])))", re.I)
FILLER = re.compile(r"[\s,]+(?:for me|real quick|really quick|please|just|quickly|maybe|kind of|kinda|sort of|you know|i guess|i think|if you can|basically|literally|whatever|what's it called|what is it called|what do you call it|what's-it-called)(?=[\s,]+\S)[\s,]*", re.I)


CHECKS_MY = re.compile(r"(?:check|look at|see|get (?:to|on)|go (?:to|through|check)|read)(?: on| out)? my (?P<w>e-?mails?|mail|inbox|gmail|calendar|messages|texts|(?:\w+ ){1,2}?(?=(?:account|page|profile|portal|dashboard)$))(?: ?(?:account|page|profile|portal|dashboard|real quick))?", re.I)


def without_filler(text):
    """"Pull up like a chart of like Tesla" -> "Pull up a chart of Tesla"."""
    before = None
    while before != text:
        before, text = text, LIKE.sub(lambda m: m["b"] + " ", text)
    return re.sub(r"\s+", " ", FILLER.sub(" ", text)).strip(" ,")


LEAD_IN = r"^(?:(?:and|so|ok|okay|hey|now|then|well|alright)[\s,]+)*"
ASKS = r"(?:who|what|when|where|which|how (?:much|many|long|far|old|tall|big|hot|cold|late|close|is|are|do|does|did))\b"
OTHER_WORDS = [(re.compile(said, re.I), plain) for said, plain in (  # the same thing in the words the rules know. Each one keeps the meaning, so they can pile up
    (r"\b(go|try|get|use|have|suppose|need|like|love|hate|start|try)?\s?gonna\b", r"\1 going to"), (r"\bwanna\b", "want to"), (r"\b(?:gotta|got to)\b", "have to"), (r"\blemme\b", "let me"), (r"\bgimme\b", "give me"), (r"\boutta\b", "out of"), (r"\b(?:kinda|sorta) ", ""),
    (rf"{LEAD_IN}(?:do you (?:happen to )?know|(?:do you have |got )?any (?:idea|clue)|you know|i(?:'m| was|'m just)? (?:just )?wonder(?:ing)?|(?:can|could|will|would) you (?:please )?(?:find out|figure out|check|see|look up|tell me|tell)|(?:go )?(?:find out|figure out)|(?:tell me|let me know)(?! when\b)) (?={ASKS})", ""),  # "let me know when it hits 200" is an alert
    (rf"{LEAD_IN}(?:(?:do you (?:happen to )?know|i wonder|i'm wondering|(?:can|could) you (?:check|see|tell me|find out)|(?:go )?(?:check|see|find out|look)|tell me|let me know) )(?:if|whether) (?P<s>it|this|that|he|she|they|we|(?:the|my) \w+(?: \w+)?|(?-i:[A-Z])[\w']+(?: (?-i:[A-Z])[\w']+)?)(?:'s| (?P<v>is|was|are|were|has|will|can|does|did|should|have))\b", lambda match: f"{match['v'] or 'is'} {match['s']}"),
    (r"\b(this|that) (?:thing|bad boy|sucker|puppy|guy here|one right here|one here|one)\b(?! (?:with|about|from|on|in|by|at|that|who|where)\b)", r"\1"), (r"\b(?:these|those) (?:things|guys|bad boys|suckers)\b", "these"),
    (r"\bgive (?:me|us) a (?:heads[ -]?up|shout|holler|buzz|nudge)\b", "let me know"), (r"\b(?:shoot|drop|send|give) me a (?:text|message|ping|note|alert|notification|heads[ -]?up) (?=(?:when|if|at|once|as soon as|before)\b)", "let me know "),
    (rf"{LEAD_IN}(?:lose|ditch|axe|nuke|scrap|trash|toss|yank|strip(?: off)?|wipe(?: out)?|knock off|clear off|do away with) (?=(?:the|that|this|those|these|my)\b)", "remove "),
    (rf"{LEAD_IN}(?:flip|hop|jump|slide|swing|bounce|head|scoot|roll|cruise|pop|run|shoot|zip|skip|move)(?: (?:me|us|it|this))?(?: back)?(?: on)? over (?=to\b)", "go "), (rf"{LEAD_IN}(?:flip|hop|jump|swing|bounce|head|scoot|cruise|pop|run|shoot|zip|bring|get) (?:me|us|it) (?:back )?(?=to\b)", "go "),
    (rf"{LEAD_IN}(?:crank|jack|bump|boost|pump|kick|juice|ramp|nudge|push|bring|notch|jolt) (?P<n>it|this|that|the [\w ]+?|my [\w ]+?) up\b", r"turn \g<n> up"), (rf"{LEAD_IN}(?:crank|jack|bump|boost|pump|kick|juice|ramp|nudge|notch) up\b", "turn up"),
    (rf"{LEAD_IN}(?:knock|dial|drop|take|bring|ease|tone|nudge|bump|notch|crank|pull) (?P<n>it|this|that|the [\w ]+?|my [\w ]+?) (?:back )?down\b", r"turn \g<n> down"), (rf"{LEAD_IN}(?:knock|dial|drop|ease|tone|nudge|notch) down\b", "turn down"),
    (rf"{LEAD_IN}(?P<v>pull|bring|put|throw|open|look|turn|switch|pop|call|yank|slap|stick) (?!(?:up|on|off|down|me|it|this|that|us|in|out|over|back|together|away)\b)(?P<n>\S(?:.{{0,38}}?\S)?) (?P<p>up|on|off|down)(?=$| (?:on|for|about|in|from|of|with|please|now|again|today)\b)", r"\g<v> \g<p> \g<n>"),
    (rf"{LEAD_IN}(?:yank|pop|drag|whip|fish|dig|slap|throw|haul|conjure|summon|load|boot|fire|spin|bust|break|crack) (?:me )?(?:up|out|open)\b", "pull up"), (rf"{LEAD_IN}(?:yank|grab|fetch|hand|toss|throw|shoot|score|snag|hook me up with|hit me with|hit me up with|treat me to) me\b", "show me"), (rf"{LEAD_IN}(?:hook me up with|hit me (?:up )?with)\b", "show me"),
    (rf"{LEAD_IN}(?:i(?:'d| would)? (?:want|need|like|love)(?: you)? to (?:see|look at|check out|check|go over|have a look at)|i(?:'m| am) (?:trying|looking|hoping) to (?:see|find|look at|get to|pull up)|let(?:'s| us| me) (?:see|look at|check out|have a look at|take a look at|peek at))\b", "show me"),
    (rf"{LEAD_IN}(?:take|have|get|grab) (?:me )?a (?:quick |good |closer )?(?:look|peek|gander|glance) at\b", "show me"), (rf"{LEAD_IN}(?:peep|eyeball|scope out|peek at|glance at)\b", "show me"),
    (r"\b(?:a (?:wee|tiny|tad|smidge|hair|touch|notch|skosh|smidgen|tick|teeny)(?: bit)?|slightly|a couple notches)$", "a little"), (r"\bway (up|down)\b", r"\1 a lot"),
)]


AFTER_A_REMARK = re.compile(  # "my eyes hurt, turn on night shift", "it's dark in here, turn the brightness up"
    r"(?:(?:man|ugh|wow|oh|okay|ok|well)[\s,]+)?(?:my|i'm|i am|i can't|i can barely|i can hardly|it's|it is|this is|that's|that is)\b[^,.;!?]{2,45}[,.;!]\s*(?:so |and )?(?:(?:can|could) you |please |just |let's )*"
    r"(?P<c>(?:turn|switch|play|pause|stop|mute|unmute|dim|brighten|scroll|skip|zoom|hide|minimize|put on|show me|what(?:'s| is) the (?:weather|temperature|time|score|forecast))\b.{2,50})", re.I)


def after_a_remark(text):
    """The request at the end of a remark, or ""."""
    match = AFTER_A_REMARK.fullmatch(re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!"))
    return match["c"] if match and len(match["c"].split()) <= 8 else ""


def other_ways(text):
    """The sentence in the words the rules know: "pull the news up on this one" -> "pull up the news on this". Closest first."""
    found, now = [], re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!")
    first = now.lower()
    for said, plain in OTHER_WORDS:
        better = re.sub(r"\s+", " ", said.sub(plain, now, count=1)).strip(" ,.?!")
        if better != now and better:
            now = better
            if now.lower() not in (first, *(words.lower() for words in found)):
                found.append(now)
    return found[::-1]  # with everything changed, before with only some of it


def ways(text, in_claude=False):
    """Plainer versions of what you said, the closest first: (words, how), where how says what has to come out of it.

    "any": whatever Shannon would do with those words is right. "search": it's fine that it's still a search, just without the extra word.
    "sure": only something Shannon knows for certain, not a web search."""
    if KEEPS_ITS_END.match(text) and not re.match(r"^\W*(?:tell|ask|say)\b", text, re.I) or len(text.split()) > 28:
        return []  # that long, it's something you're telling Claude
    found, seen = [], {text.strip(" ,.?!").lower()}

    def add(words, how):
        words = words.strip(" ,.?!;:-")
        if words and words.lower() not in seen:
            seen.add(words.lower())
            found.append((words, how))

    def ends(words, how):
        """The same without its last word or two, when those might not belong."""
        add(words, how)
        shorter = words
        for _ in range(2):
            match = MAYBE_END.search(shorter)
            left = shorter[: match.start()].rstrip(" ,.!?;") if match else ""
            if not left or KEEPS_ITS_END.match(text):
                break
            spare = len(left.split()) >= 4 and not NOT_AN_END.search(left) and not re.match(r"(?:man|today|tonight|first|next|quick|boss|chief|buddy)$", match["e"], re.I)
            shorter = left
            add(shorter, "sure" if not spare or how == "sure" else "search")
        plain = without_filler(shorter)
        if plain != shorter:
            add(plain, "sure")

    if KEEPS_ITS_END.match(text):
        ends_of = add
    else:
        ends_of = ends
        ends_of(text, "any")
    rest, how = text.strip(), "any"
    replied = bool(REPLY.match(rest))
    for _ in range(6):
        asking, stalling = ASKING.match(rest), STALLING.match(rest)
        myself = None if asking else MYSELF.match(rest)
        if asking:
            rest = rest[asking.end():].lstrip(" ,.!?;:-")
        elif myself and not in_claude and MY_OWN.match(rest[myself.end():].lstrip(" ,")):
            rest, how = rest[myself.end():].lstrip(" ,"), "sure"
            own = CHECKS_MY.fullmatch(rest.strip(" .!?"))
            if own:  # "check my email" is for Claude, who can read it. "I need to check my email" is you, about to look
                add(f"open my {own['w']}", how)
        elif stalling:
            rest = rest[stalling.end():].lstrip(" ,.!?;:-")
            if in_claude:
                how = "chart"  # "wait, pull up MNQ" is unmistakable. "Wait, open the second one" is for Claude
        else:
            break
        if not rest:
            break
        if re.match(r"(?:google|siri|alexa|claude)\b", rest, re.I) and re.search(r"\b(?:hey|hi|hello|ok|okay|yo)[\s,.!]*$", text[: len(text) - len(rest)], re.I):
            break  # "hi Google, please send..." is a name, not a search
        if STARTS.match(rest) and not (in_claude and replied):
            ends_of(rest, how)
    return found[: 9 if len(text.split()) <= 14 else 4]
