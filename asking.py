"""A line of conversation, for when Shannon isn't sure. She says what she's missing or what she heard, and the next thing you say is the answer.

    You: "Open the"                 Open what?                                          You: "downloads folder"
    You: "Mix tab"                  Did you mean "next tab"?                            You: "Yes"
    You: something she can't make out    I heard "...", and I'm not sure that's right.  You: say it again, or "send it" for Claude

A question goes away by itself after a while, when you say never mind, or when you ask for something else. After a "yes", she knows it next time.
"""

import re
import time
from pathlib import Path

import choices
import commands
import controls
import following
import sounds

KEPT = globals()  # these survive when Shannon picks up new versions of its files
NOW = KEPT.get("NOW", {})  # the question that's up: its words, what it was about, and how to finish it
PATIENCE = 25  # seconds a question waits for its answer
SO = r"(?:(?:ok|okay|now|then|and|so|hey|yo|alright|all right|um+|uh+|shannon|(?:can|could|will|would) you|please|just|go ahead and|i (?:want|need) (?:you )?to|i'd like to|let's|let me)[\s,]+)*"
LITTLE = r"(?:(?: (?:the|a|an|my|some|this|that|me|up|for|on|to|at|of|in|and|his|her|their|our))*(?: (?:the|a|an|my|some|me|for|on|to|at|of|in|and|his|her|their|our)))?"  # what a sentence that stops too soon ends on
ONLINE = r"youtube|google|amazon|spotify|safari|the web|the internet|online|reddit|ebay|walmart|target|best buy|netflix|the app store|etsy|zillow|yelp|github|wikipedia|google maps|maps"
AT_A_TIME = r"at (?:\d{1,2}(?::\d\d| \d\d)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|noon|midnight)(?: (?:o'clock|thirty|fifteen|forty-?five|am|pm|a\.?m\.?|p\.?m\.?|in the (?:morning|afternoon|evening)|tonight|tomorrow))*"
HALVES = [(re.compile(rf"{SO}{words}", re.I), ask, finish) for words, ask, finish in (  # what was said so far, what to ask, how the answer completes it
    (rf"(?P<v>open(?: up)?|launch|pull up|bring up|start up|play|watch|close|quit|minimize|maximize|hide|unmute|read|translate|define|copy|move|find|click|press|tap|type|write|select|highlight|delete|turn on|turn off|switch on|switch off|zoom in on|look at){LITTLE}", "{v} what?", "{v} {it}"),
    (rf"(?:search(?: up)?|look up|google){LITTLE}", "Look up what?", "search for {it}"),
    (rf"(?:search|look|check)(?: (?:on|in|through))? (?P<w>{ONLINE})(?: for)?{LITTLE}", "Search {w} for what?", "search {w} for {it}"),
    (rf"(?:go(?: back| over)?|take me|get me|bring me|head|switch(?: over)?|jump) to{LITTLE}", "Go where?", "go to {it}"),
    (rf"(?:show me|let me see|get me|find me|give me){LITTLE}", "Show you what?", "show me {it}"),
    (r"(?:(?P<n>set|start|make|create|give me|put on) )(?:a |another |the )?(?:timer|countdown)(?: for)?", "A timer for how long?", "set a timer for {it}"),
    (r"(?:(?P<n>set|make|create|give me|put on) )(?:an |another |the |my )?alarm(?: (?:for|at))?", "An alarm for when?", "set an alarm for {it}"),
    (r"(?:text|message|send a (?:text|message)(?: to)?|send (?:a|my))", "Text who, and what should it say?", "text {it}"),
    (r"(?:call|phone|ring|facetime|give a call to)(?: my)?", "Call who?", "call {it}"),
    (r"(?:e-?mail|send an e-?mail to|write an e-?mail to)(?: my)?", "Email who?", "email {it}"),
    (r"(?P<v>switch|change|set) (?:it|this|that|the chart) to(?: the| a)?", "To what?", "{v} it to {it}"),
    (r"make (?:it|this|that)(?: the| a)?", "Make it what?", "make it {it}"),
    (r"scroll to(?: the)?", "Scroll to what?", "scroll to {it}"),
    (r"(?:what's|what is|how's|how is) the weather(?: like)? (?:in|for|on|at)(?: the)?", "The weather where?", "what's the weather in {it}"),
    (r"how far is it to(?: the)?|how far(?: away)? is(?: the)?", "How far to where?", "how far is it to {it}"),
    (r"(?:get |give me |show me )?directions(?: to(?: the)?)?|navigate(?: to)?|how do i get to(?: the)?", "Directions to where?", "directions to {it}"),
    (r"remind me(?: to)?", "Remind you to do what?", "remind me to {it}"),
    (r"remind me about(?: the| my)?", "Remind you about what?", "remind me about {it}"),
    (r"add(?: something)?(?: to (?:my |the )?(?:to-?do |shopping |grocery )?list)?", "Add what to your list?", "add {it} to my list"),
    (r"(?:take|make|write|jot down) a note (?:that|saying|to)|note that", "What should the note say?", "make a note that says {it}"),
    (r"(?:ask|tell) claude(?: (?:to|about|if|what|how|why))?", "Ask Claude what?", "Claude, {it}"),
    (r"(?:pull up|show me|open|bring up|let me see|go to) (?:a |the )?(?:chart|graph) (?:of|for)(?: the)?", "A chart of what?", "pull up a chart of {it}"),
    (r"(?:buy|order|shop for|get me)(?: (?:some|a|an))?", "Look for what?", "shop for {it}"),
    (r"(?:put|place|snap) (?P<w>[\w ]{2,20}?) (?:next to|beside)(?: the| my)?", "Next to what?", "put {w} next to {it}"),
    (r"(?P<w>(?:every|each) (?:day|weekday|morning|afternoon|evening|night|week|hour|monday|tuesday|wednesday|thursday|friday|saturday|sunday)(?: AT_A_TIME)?|AT_A_TIME|in (?:an?|half an|\w+) (?:minutes?|hours?|seconds?))".replace("AT_A_TIME", AT_A_TIME), "{w}, do what?", "{w} {it}"),
    (r"(?P<w>(?:when(?:ever)?|if) i say)", "When you say what?", "when I say {it}"),
)]
WITH_CLAUDE = re.compile(rf"{SO}(?:open(?: up)?|pull up|launch|go to|show me|take me to|search(?: up)?|search for|look up|click(?: on)?|set (?:a timer|an alarm)|start a timer|turn (?:on|off)|scroll to|switch to|(?:search|look|check)(?: (?:on|in|through))? (?:{ONLINE})(?: for)?){LITTLE}", re.I)  # with Claude in front, these can't be a message for it
YES = re.compile(r"(?:(?:yes|yeah|yep|yup|ya|yea|uh huh|mm-?hmm|correct|right|exactly|sure|ok|okay|perfect|please|do it|go ahead|go for it|that's (?:it|right|the one|what i (?:said|meant))|that one|you got it|i did|i do|it is|sounds good|do that)[\s,.!]*)+", re.I)
NO = re.compile(r"(?:no|nope|nah|not (?:that|really|quite|it)|wrong|that's (?:not (?:it|right|what i (?:said|meant))|wrong)|i didn't say that)(?:[\s,.!]+(?:no|nope|nah|not that|that's not it|that's wrong|it isn't))*", re.I)
NO_BUT = re.compile(r"(?:(?:no|nope|nah|wrong|not that)[\s,.!]+)(?:(?:i (?:said|meant|want(?:ed)?)|it's|make it|say|try|the word is|just)[\s,]+)?(?P<x>\S.*)", re.I)
I_SAID = re.compile(r"(?:i (?:said|meant)|what i (?:said|meant) (?:is|was))[\s,:]+(?P<x>\S.*)", re.I)
SEND_IT = re.compile(r"(?:(?:yes|yeah|ok|okay|no|just)[\s,]+)*(?:send (?:it|that)(?: (?:to claude|over|anyway|as is))?|ask claude|(?:give|send|tell) (?:it|that)? ?(?:to )?claude|let claude (?:do|have|figure out|handle) (?:it|that)|claude(?: (?:will|can) know)?)", re.I)
DROP = re.compile(r"(?:(?:no|oh|ok|okay|actually|just)[\s,]+)*(?:never ?mind|nevermind|forget (?:it|that|about it)|cancel(?: (?:it|that))?|nothing|skip it|leave it|drop it|doesn't matter|don't worry about it|stop)", re.I)
FILLER = re.compile(r"^(?:(?:um+|uh+|like|maybe|the one (?:for|called)|it's|its|it is|for|to|how about|let's (?:say|do|go with)|i think|probably|just|say)[\s,]+)+", re.I)
CLOSE_ENOUGH = 0.24  # how different two sentences can sound, from 0 to 1, and still be worth asking about
ALMOST = 0.12  # the same, when it was easy to hear
EXAMPLES = []  # [(how it sounds, the sentence)], from WHAT_TO_SAY.md


def waiting():
    """The question that's up, or "" when there isn't one."""
    if NOW and time.time() > NOW["until"]:
        NOW.clear()
    return NOW.get("ask", "")


def put(ask, about, kind, finish="", offer=""):
    NOW.clear()
    NOW.update(ask=ask, about=about, kind=kind, finish=finish, offer=offer, until=time.time() + PATIENCE)
    return ask


def which(options, about, first=""):
    """Asks which of these it was, with a number in front of each."""
    question = put(choices.question(options, first), about, "which")
    NOW["options"] = options
    return question


def said_plainly(text):
    return re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!\u2026-")


def half(text):
    """What to ask when you stopped before the end: "Search YouTube for" -> "Search YouTube for what?". None when the sentence is whole."""
    said = said_plainly(text)
    if not said or len(said.split()) > 9:
        return None
    in_claude = controls.CLAUDE_APP.search(controls.FRONT.get("app") or "")
    if in_claude and not WITH_CLAUDE.fullmatch(said):
        return None
    for words, ask, finish in HALVES:
        match = words.fullmatch(said)
        if match:
            has = {name: value or "" for name, value in match.groupdict().items()}
            if has.get("w", "").lower() in ("youtube", "google", "amazon", "spotify", "safari", "reddit", "walmart", "target", "netflix", "etsy", "zillow", "yelp", "wikipedia"):
                has["w"] = {"youtube": "YouTube"}.get(has["w"].lower(), has["w"].capitalize())
            ask, finish = (words.replace("{it}", "\0").format(**has).replace("\0", "{it}") for words in (ask, finish))
            return ask[:1].upper() + ask[1:], finish
    return None


# these are whole requests as they are
ALONE_IS_FINE = re.compile(rf"{SO}(?:(?:search|google|look up|check)(?: (?:on|for|up))? (?:it|this|that|these|those)(?: up)?|(?:let me|let's) (?:see|look|check)|play(?: (?:it|this|that|the (?:song|music|video)))?|copy(?: (?:it|this|that))?|read(?: (?:it|this|that))?|minimize(?: (?:it|this|that))?|maximize(?: (?:it|this|that))?|close (?:it|this|that)|hide (?:it|this|that)|quit (?:it|this|that)|delete (?:it|this|that)|click (?:it|this|that)|press (?:it|this|that)|(?:e-?mail|google)|open (?:it|this|that)|watch (?:it|this|that)|move (?:it|this|that|on|over|along|up|down|in)|(?:keep|carry|hold|hang|come|go) on|translate (?:it|this|that)|select (?:it|this|that)|highlight (?:it|this|that)|turn (?:it|this|that) (?:on|off|up|down)|find (?:it|this|that)|look (?:at )?(?:it|this|that)(?: up)?|show me (?:it|this|that)|define (?:it|this|that)|type (?:it|this|that)|unmute(?: (?:it|this|that|me))?|go (?:up|on|in)|make (?:it|this|that)|(?:look|check) (?:this|that|it) (?:up|out)|hide|quit)", re.I)


def stops_halfway(text):
    """(what to ask, how the answer completes it) when there's a part missing, or None."""
    if ALONE_IS_FINE.fullmatch(said_plainly(text)) or following.on(commands.BY_NAME.sub("", text)):  # "at 5", right after a reminder
        return None
    return half(text)


def unfinished(text):
    """Asks for the missing part, when there is one. Comes before anything else, because "Search YouTube for" shouldn't look up "for"."""
    found = stops_halfway(text)
    return put(found[0], said_plainly(text), "half", finish=found[1]) if found else None


def examples():
    """The things she knows, one way of saying each, from the list of what you can say."""
    if not EXAMPLES:
        try:
            lines = Path(__file__).with_name("WHAT_TO_SAY.md").read_text(encoding="utf-8").splitlines()
        except OSError:
            lines = []
        sentences = [one for line in lines if line.startswith("- ") for one in re.findall(r"\"([^\"]{4,60})\"", line)]
        EXAMPLES.extend((sounds.sounds(one), one) for one in dict.fromkeys(sentences) if 2 <= len(one.split()) <= 9 and not re.search(r"\d|\.\.\.", one))
        EXAMPLES.append(("", ""))
    return EXAMPLES


def closest(text):
    """(how different it sounds from 0 to 1, the sentence) for the request that sounds most like this, or None."""
    said = said_plainly(text)
    if not 1 < len(said.split()) <= 9:
        return None
    heard, best = sounds.sounds(said), (1.0, "")
    for sound, phrase in examples():
        longest = max(len(heard), len(sound), 1)
        if phrase and abs(len(heard) - len(sound)) <= 0.3 * longest:
            away = sounds.distance(heard, sound, CLOSE_ENOUGH * longest + 1) / longest
            if away < best[0]:
                best = away, phrase
    near = commands.near_commands([said])[:1]
    best = min([best, *near])
    return best if best[1] and best[0] <= CLOSE_ENOUGH else None


def not_sure(text, clearly):
    """What to ask about something she doesn't know, when it was probably misheard. None when it's plain enough, and then it's for Claude."""
    said = said_plainly(text)
    if not said or controls.CLAUDE_APP.search(controls.FRONT.get("app") or "") or re.match(r"(?:hey |ok |okay )?(?:claude|cloud)\b", said, re.I):
        return None
    near = closest(said)
    if near and commands.norm(near[1]) != commands.norm(said) and commands.how_sure(near[1]) == 2 and (not clearly or near[0] <= ALMOST):  # "close the deal", said plainly, isn't "close the tab"
        return put(f"Did you mean \u201c{near[1]}\u201d?", said, "meant", offer=near[1])
    if not clearly and len(said.split()) <= 12:
        return put(f"I heard \u201c{said}\u201d, and I'm not sure that's right. Say it again, or \u201csend it\u201d for Claude.", said, "again")
    return None


def answer(text):
    """What your answer comes to: ("do", the whole request), ("claude", words for Claude), ("drop", ""), ("ask", another question), or None when it isn't an answer."""
    if not waiting():
        return None
    was, said = dict(NOW), said_plainly(text)
    kind = was["kind"]
    if DROP.fullmatch(said):
        NOW.clear()
        return "drop", ""
    if SEND_IT.fullmatch(said):
        NOW.clear()
        return "claude", was["about"]
    if kind == "which":
        picked = choices.pick(said, was["options"])
        NOW.clear()
        if picked:
            return "do", picked
        return ("ask", put("Okay, say it another way.", was["about"], "again")) if choices.NONE.fullmatch(said) or NO.fullmatch(said) else None
    fixed = I_SAID.fullmatch(said) or NO_BUT.fullmatch(said)
    if kind == "meant" and YES.fullmatch(said):
        NOW.clear()
        return "do", was["offer"]
    if kind == "again" and YES.fullmatch(said):  # it was right, and it isn't something she knows
        NOW.clear()
        return "claude", was["about"]
    if NO.fullmatch(said) or kind == "half" and YES.fullmatch(said):
        return "ask", put("Okay, say it another way." if kind != "half" else was["ask"], was["about"], kind if kind == "half" else "again", was["finish"])
    if fixed:
        NOW.clear()
        return "do", fixed["x"]
    if kind != "half":  # you said it again
        NOW.clear()
        return None
    NOW.clear()
    said = re.sub(r"^(?:(?:actually|no|nope|wait|oh|well|i mean|hold on|instead|you know what)[\s,]+)+", "", said, flags=re.I)
    asked_for_all = was["ask"].endswith("do what?") and "remind" not in was["finish"] or was["finish"].startswith("Claude")  # "At 5, do what?" is answered with a whole request
    if not asked_for_all and commands.how_sure(said) == 2 and re.match(rf"{SO}(?:open|pull up|bring up|go to|play|pause|search|show me|close|set|remind|text|call|email|turn|scroll|switch|click|start|stop|mute|take|make|what|how|when|who|where|skip|next)\b", said, re.I) and len(said.split()) > 1:
        return "do", said  # you changed your mind, and this is a whole request
    piece = FILLER.sub("", said)
    ends = re.search(r"\b(?:the|my|a|an|some)$", was["about"], re.I)
    if ends and not re.match(r"(?:the|my|a|an|some|this|that)\b", piece, re.I) and "claude" not in was["finish"].lower():
        piece = f"{ends[0].lower()} {piece}"
    return "do", was["finish"].replace("{it}", piece)
