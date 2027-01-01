"""Works out what you meant from how you put it, for the thousand ways no rule covers: "crank this up a hair", "I need it muted".

meanings.json holds what it learned from about 44,000 ways of asking and 98,000 messages that weren't asking for anything here.
Each command it knows is named by a plain phrase ("turn it up") that the rules already understand.
"""

import json
import math
import re
from pathlib import Path

SHORT = {
    "gimme": "give me", "lemme": "let me", "wanna": "want to", "gonna": "going to", "gotta": "got to", "kinda": "kind of", "sorta": "sort of", "dunno": "don't know", "whats": "what's", "hows": "how's", "wheres": "where's", "thats": "that's", "its": "it's",
    "im": "i'm", "cant": "can't", "dont": "don't", "didnt": "didn't", "isnt": "isn't", "lets": "let's", "fullscreen": "full screen", "screenshots": "screenshot", "unmuted": "unmute", "ya": "you", "u": "you", "em": "them", "'em": "them", "outta": "out of", "lil": "little", "til": "until",
}
DROP = re.compile(
    r"^(?:(?:please|hey|hi|yo|ok|okay|aight|alright|all right|so|um|uh|well|yeah|yes|yep|nah|no|oh|ah|now|just|like|bro|dude|man|bruh|listen|shannon|can you please|can you|could you please|could you|would you|will you|would you mind|do you mind|do me a favor and|go ahead and|"
    r"i want you to|i need you to|i'd like you to|i would like you to|i'm going to need you to|you can|you should|let's|let us|maybe|go and|try to|for me|real quick|quickly|quick|actually|also|and|then|next|help me|i'm trying to|i want to|i'd like to|i need to|let me|we can|we should|if you can|if you could|"
    r"hurry up and|somebody|someone|would)[\s,]+)+", re.I)
TAIL = re.compile(
    r"(?:[\s,]+(?:please|for me|real quick|right quick|quickly|right now|right away|thanks|thank you|if you can|if you could|if you don't mind|okay|ok|a second|for a second|for a sec|for a minute|for a moment|for a bit|for now|now|man|bro|dude|bruh|shannon|will you|would you|can you|could you|my guy|you know|though|"
    r"then|already|real fast))+$", re.I)
WHOLE = re.compile(r"^(?:next|like|back|now)\b.{0,14}$|^(?:let me|help me)\b", re.I)  # "next song": "next" isn't filler there
COUNTS = re.compile(r"\b\d+(?:[.,:]\d+)*\b|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|ninety)(?:[ -](?:one|two|three|four|five|six|seven|eight|nine))?\b(?= (?:second|sec|minute|min|hour|percent|more|point))")


def words(text):
    """The words that carry the meaning, without "hey can you" and "for me please". Numbers become #."""
    text = re.sub(r"[^\w\s'%$.]", " ", text.lower().replace("’", "'").replace("‘", "'"))
    text = " ".join(SHORT.get(word, word) for word in re.sub(r"\s+", " ", text).strip(" .").split())
    for _ in range(2):
        shorter = text if WHOLE.match(text) else DROP.sub("", text + " ").strip()
        shorter = TAIL.sub("", shorter) or text
        if shorter == text:
            break
        text = shorter
    text = re.sub(r"(?<=[a-z])\.(?=[a-z])", "", COUNTS.sub("#", text))
    return re.sub(r"[.$%]", " ", text).split()


def features(said, known):
    """Single words, pairs and threes, how many words were unfamiliar, and how long it was."""
    kept = [word if word in known else "?" for word in said[:18]]
    unfamiliar = kept.count("?")
    ends = ["^"] + kept + ["$"]
    found = set(kept) - {"?"}
    found |= {f"{a} {b}" for a, b in zip(ends, ends[1:]) if "?" not in (a, b)}
    found |= {f"{a} {b} {c}" for a, b, c in zip(ends, ends[1:], ends[2:]) if "?" not in (a, b, c)}
    if unfamiliar:
        found.add(f"oov{min(unfamiliar, 4)}")
    found.add(f"len{min(len(kept), 17)}")
    return found


LEARNED = {}


def learned():
    """Reads meanings.json the first time it's needed. Without the file, Shannon just goes by the rules."""
    if not LEARNED:
        try:
            LEARNED.update(json.loads(Path(__file__).with_name("meanings.json").read_text(encoding="utf-8")))
            LEARNED["known"] = set(LEARNED["words"].split())
        except (OSError, ValueError, KeyError):
            LEARNED.update(phrases=[], known=set())
    return LEARNED


def closest(text):
    """The command this sounds most like, how likely that is (0 to 1), and how many words it had never seen."""
    what = learned()
    if not what["phrases"]:
        return None, 0.0, 0
    said = words(text)
    scores = list(what["start"])
    for feature in features(said, what["known"]):
        for piece in what["weights"].get(feature, "").split():
            index, _, weight = piece.partition(":")
            scores[int(index)] += float(weight)
    top = max(scores)
    shares = [math.exp(score - top) for score in scores]
    order = sorted((share, phrase) for share, phrase in zip(shares, what["phrases"]) if phrase != "none")
    return order[-1][1], order[-1][0] / sum(shares), sum(word not in what["known"] and word != "#" for word in said)


# ---------------------------------------------------------------- deciding whether to act on it

PLAYING = {"pause", "play", "next song", "previous song", "skip ahead 10 seconds", "go back 10 seconds", "restart the video", "full screen", "exit full screen", "turn on captions", "speed up the video", "slow down the video", "skip the ad", "like this video", "skip the intro"}
ASKING = {"what time is it", "what's today's date", "how's my battery", "how much time is left on the timer"}
ON_A_PAGE = {"go back", "go forward a page", "refresh the page", "read this page to me", "read me the headlines", "zoom in", "zoom out", "normal zoom", "copy the link", "bookmark this page", "like this video", "open a private window", "skip the intro", "skip the ad"}
EDITING = {"undo", "redo", "copy that", "paste it here", "select all", "press enter", "save it"}
FORGIVING = {"turn it up", "turn it down", "mute", "unmute", "next song", "brightness up", "brightness down", "scroll down", "scroll up", "take a screenshot", "quit appname", "open appname"}  # worth doing even with one odd word in it
ABOUT_MEDIA = re.compile(r"\b(?:videos?|songs?|music|tracks?|tunes?|movies?|films?|shows?|episodes?|podcasts?|playlist|album|youtube|spotify|netflix|ads?|commercials?|captions?|subtitles?|full ?screen|intro|playing|beat|jam|stream|clip|sound|audio)\b", re.I)
WATCHING = re.compile(r"youtube\.com|youtu\.be|netflix\.com|hulu\.com|disneyplus|vimeo\.com|twitch\.tv|\bmax\.com|primevideo|/video/|peacocktv|paramountplus|crunchyroll|tubitv|pluto\.tv|open\.spotify|music\.apple|soundcloud|pandora|dailymotion|plex\.tv|tv\.apple", re.I)
PLAYERS = re.compile(r"spotify|music|podcast|quicktime|\bvlc\b|\biina\b|netflix|plex|apple ?tv|^tv$|\.tv$|deezer|tidal|pandora", re.I)
ABOUT_HOW = re.compile(r"(?:how (?:do|can|could|would|should|to|did|does|come)|why|should|is there (?:a|any) way|what (?:if|happens|would)|when(?:ever)?|if|once|after|before|unless|until|while)\b", re.I)
NOT_YET = re.compile(r"\w[\s,]+(?:when(?:ever)?|once|if|until|till|unless|after|before|as soon as|every time|the next time|while) (?:i(?:'m|'ve|'ll)?|it(?:'s)?|the|my|he(?:'s)?|she(?:'s)?|they(?:'re)?|this|that|we(?:'re)?|you(?:'re)?|there(?:'s)?|someone|somebody|anyone)\b", re.I)
TAKES_AWAY = {"close this tab", "quit appname", "hide appname", "lock my screen", "stop listening"}
YES_OR_NO = re.compile(  # "did you close that tab?" asks about it. It isn't another way to say it
    r"(?:did|does|do|is|are|was|were|has|have|had|should|am|isn't|aren't|didn't|doesn't|don't|wasn't|haven't|hasn't|won't|will) (?:you|i|it|that|this|the|my|your|we|he|she|they|shannon|claude|there|these|those|anyone|anybody)\b|can i\b|who\b|where\b|which\b|why\b|how come\b|"
    r"i(?:'m| am| was| will|'ll|'ve| have|'d| had)? (?:just |already |almost |never |also )?(?:going to|about to|trying to|gonna|closed|opened|locked|muted|quit|stopped|paused|clicked|hit|pressed|told|asked|said|did|thought|meant|tried|turned|had|went)\b", re.I)
TELLING = re.compile(r"(?:it's|it is|its|that's|this is|they're|they are|he's|she's|there's|there are|you(?! can\b| may\b| should\b)|he|she|they|we|the \w+ (?:is|are|was|were))\b", re.I)
TOLD = {"turn it up", "turn it down", "mute", "unmute", "brightness up", "brightness down", "zoom in", "zoom out", "speed up the video", "slow down the video", "refresh the page", "light mode", "dark mode", "next song", "go back", "what time is it", "what's today's date"}  # "it's too quiet" does ask for something
MUST_SAY = {  # a word that has to be in there somewhere, so "what is it?" is never about the date
    "close this tab": r"clos|shut|kill|exit|\brid\b|\bx\b|done|los[et]|ditch|drop|dump|trash|toss|nix|remov|leav|out of|need|bye|gone|away|finish|enough|bounce|over|\bend\b|kick|scrap|axe|clear",
    "stop listening": r"stop|quit|enough|done|off|away|shut|leave|bye|end|no more",
    "turn it down": r"down|quiet|low|soft|less|loud|hurt|reduc|decreas|deaf|blast|chill|tone|dial|knock|drop|eas(?:e|y)|\bcut\b|headache|sleep|hush|too much|volume|sound|noise|audio|bleed|ringing|kill|pound|bother|annoy|calm|bab(?:y|ies)|neighbo|wak|music|half|notch|scream|yell|shout|boom|racket|settle|mellow|minus|percent|\d",
    "turn it up": r"up|loud|hear|high|more|boost|crank|increas|rais|max|blast|volume|sound|audio|quiet|low|faint|soft|pump|jack|\bear|music|notch|full|deaf|whisper|power|juice|bump|amp|plus|percent|\d",
    "next song": r"next|skip|another|different|forward|chang|pass|after|other|\bnew\b|following|hate|don't like|do not like|tired|sick|boring|bored|over (?:it|this)|move on|advance|something else|not this|no more|enough|done with|switch|play",
    "previous song": r"previous|last|before|back|again|prior|earlier|replay|just (?:played|heard)|rewind|other",
    "what time is it": r"time|clock|late|hour", "what's today's date": r"\bdate\b|\b(?:what|which) (?:\w+ )?(?:day|month|year)\b|\bday (?:is it|it is|today|of the)\b|\bmonth\b|\byear\b|today's|what's today", "how's my battery": r"batter|charg|percent|power|plug|juice|dying|dead|\bdie", "how much time is left on the timer": r"timer|time|left|long|alarm|countdown",
    "set a timer for 10 minutes": r"timer|time me|\btime\b|clock|count|let me know|remind|alarm|tell me|buzz|ping|beep|wake|notify|alert", "cancel the timer": r"timer|alarm|count", "dark mode": r"dark|night|black", "light mode": r"light|dark|day|white|bright|normal",
    "take a screenshot": r"screen|shot|snap|snip|pic|photo|captur|grab", "start dictation": r"dictat|typ|writ|\bsay|transcrib|talk|voice", "stop dictation": r"dictat|typ|writ|transcrib", "copy the link": r"link|url|address", "show numbers": r"number|label|tag", "hide numbers": r"number|label|tag",
    "turn on captions": r"caption|subtitle|\bcc\b", "skip the ad": r"\bads?\b|commercial|advert|sponsor", "skip the intro": r"intro", "bookmark this page": r"bookmark|favou?rite|save|keep", "open a new tab": r"tab|page", "read me the headlines": r"headline|result|title|list|link|option|choice|stor|video|article|came up|find|item|name|page|here",
    "open my last screenshot": r"screen ?shot|picture|screen", "open my last download": r"download", "lock my screen": r"lock|secure", "show my desktop": r"desktop|window|screen|everything|\bapps?\b|stuff|all (?:my|the|of (?:my|the|them|these|those))\b", "look at my screen": r"screen|chart|graph|candle|setup|looking|seeing|see|have|got",
}
CHOOSING = re.compile(r"\b(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\d+(?:st|nd|rd|th)|about|called|named|titled)\b(?! (?:how|what) time)", re.I)
SOME_OTHER_TIME = re.compile(r"\b(?:does|did|will|start\w*|opens?|close[sd]?|playing|movie|show|game|flight|meeting|class|exam|appointment|market|(?:mon|tues|wednes|thurs|fri|satur|sun)day|tomorrow|yesterday|in|at|for|zone|until|till|since|sunset|sunrise|next|last|be|when)\b", re.I)
TRADES = re.compile(r"\b(?:trades?|trading|positions?|orders?|shares?|contracts?|calls?|puts?|stocks?|futures|long|short|buy|sell|account|subscription|membership|plan|file|slides?|deck|spreadsheet)\b", re.I)


OFF = r"(?:off(?: of)?|out of|no more|kill|quit|exit|leave|disable|stop|end|undo|rid of|without|hate|(?:don't|do not) (?:want|like|need)|enough(?: of| with)?)"
EITHER = [(one, other, re.compile(rf"\b(?:{says_one})\b", re.I), re.compile(rf"\b(?:{says_other})\b", re.I), off and re.compile(rf"\b{OFF}\b.{{0,24}}\b(?:{off})\b|\b(?:{off})\b(?: mode| theme)?.{{0,6}}\b(?:off|away|gone)\b", re.I)) for one, other, says_one, says_other, off in (
    # two meanings that are each other's opposite, and the words that settle which one it is: "give me dark mode" is never light mode
    ("dark mode", "light mode", "dark(?:er)?|night|black", "light(?:er)?|day|white|bright(?:er)?", "dark(?:er)?|night|black|light(?:er)?|day|white|bright(?:er)?"),
    ("mute", "unmute", "(?<!un )(?<!un-)mute|silence", "un[ -]?mute", "(?<!un )(?<!un-)mute"),
    ("turn it up", "turn it down", "up|louder|raise|increase|higher|boost|more (?:volume|sound|audio)", "down|quieter|softer|lower|decrease|reduce|less", ""),
    ("brightness up", "brightness down", "up|brighter|brighten|raise|increase|higher|boost|more (?:brightness|light)", "down|dim|dimmer|darker|lower|decrease|reduce|less", ""),
    ("scroll up", "scroll down", "up|upwards?|higher", "down|downwards?|lower", ""),
    ("scroll to the top", "scroll to the bottom", "top|beginning|start|up", "bottom|end|down", ""),
    ("zoom in", "zoom out", "in|bigger|larger|closer|enlarge", "out|smaller|tinier|shrink", ""),
    ("next song", "previous song", "next|skip|forward|after", "previous|last|before|back", ""),
    ("skip ahead 10 seconds", "go back 10 seconds", "ahead|forward|skip", "back|backwards?|rewind", ""),
    ("go forward a page", "go back", "forward|next", "back|backwards?|previous", ""),
    ("go to the next tab", "go to the previous tab", "next|right|forward", "previous|left|back|before", ""),
    ("show numbers", "hide numbers", "show|on|put|give", "hide|off|away|remove|gone|rid|clear|lose", ""),
    ("speed up the video", "slow down the video", "fast(?:er)?|quick(?:er)?|speed", "slow(?:er)?", ""),
    ("put it on the left", "put it on the right", "left", "right", ""),
    ("put appname on the left", "put appname on the right", "left", "right", ""),
    ("start dictation", "stop dictation", "start|begin|on", "stop|end|off|quit|done", ""),
    ("undo", "redo", "undo", "redo", ""),
)]


def the_right_way(text, phrase):
    """The opposite of that meaning, when the words say so plainly."""
    if re.search(r"\b(?:too|so|can't|cannot|barely|not) \w+", text, re.I):
        return phrase  # "it's too dim" asks for more light
    for one, other, says_one, says_other, off in EITHER:
        if phrase in (one, other):
            this, that = bool(says_one.search(text)), bool(says_other.search(text))
            if this == that:
                return phrase  # it says both, or neither
            wanted, instead = (one, other) if this else (other, one)
            return instead if off and off.search(text) else wanted
    return phrase


def meant(text, front, by_name=False, least=None, timing=False):
    """The plain phrase for what you most likely meant and how likely that is, or None if it isn't clear enough to act on."""
    if not 1 <= len(text.split()) <= 16:
        return None
    phrase, sure, unfamiliar = closest(text)
    phrase = the_right_way(text, phrase)
    if re.search(r"\bbrightness\b", text, re.I) and phrase not in ("brightness up", "brightness down") or re.search(r"\bvolume\b", text, re.I) and phrase not in ("turn it up", "turn it down", "mute", "unmute"):
        return None
    if re.match(r"(?:please |can you |could you |just )*(?:close|shut|kill|get rid of|x out|exit|quit)\b", text, re.I) and re.match(r"go |open |reopen|show |play$|next|previous|scroll|zoom|bookmark|copy|save|put |maximize|center|like |turn it up|look at", phrase):
        return None  # closing something is never the same as opening or going to it
    if phrase in ("scroll up", "scroll down") and re.search(r"\b(?:what|which|who|how)(?:'s| is| are| did| has)? (?:(?!further|farther|lower|higher|more)\w+ ){0,3}(?:up|down)\b(?! (?:there|below|here|further|farther|the page|on (?:this|the) page))", text, re.I):
        return None  # "show me what's down today" is about prices
    if phrase in ("open my last screenshot", "open my last download") and re.match(r"(?:please |can you )*(?:copy|move|delete|rename|send|email|text|share|print|edit|crop)\b", text, re.I):
        return None
    if phrase in ("dark mode", "light mode") and re.search(r"\b(?:charts?|graphs?|candles?)\b", text, re.I):
        return None  # TradingView's colors, or a chart you're building
    if not phrase or NOT_YET.search(text) or phrase in TAKES_AWAY and sure < 0.6:
        return None  # "lock it when I leave" isn't now, and closing or quitting something takes more than a hunch
    talking = bool(re.search(r"claude", front["app"], re.I))  # Claude's chat is in front, so it's probably a message
    if sure < (least or (0.4 if by_name else 0.9 if talking else 0.5)):
        return None
    if ABOUT_HOW.match(text) and phrase not in ASKING and phrase != "Shannon help" or phrase == "set a timer for 10 minutes" and re.match(r"(?:how|what|convert|is|are|does|did|there)\b", text, re.I):
        return None  # "how do I open a link in a new tab" is a question
    if YES_OR_NO.match(text) and phrase not in ASKING and not re.match(r"(?:is|are) there (?:a|any) way|do you mind", text, re.I):
        return None
    if TELLING.match(text) and phrase not in TOLD:
        return None  # "you pulled up the wrong chart" and "it's on my desktop" are for Claude
    if phrase in ("dark mode", "light mode") and re.search(r"\b(?:theme|version|colou?rs?|css|palette)\b", text, re.I) and not re.search(r"\b(?:turn|switch|flip|go|use|mac|computer|laptop|screen)\b", text, re.I):
        return None  # "change the light theme" is about something you're building
    if phrase in MUST_SAY and not re.search(MUST_SAY[phrase], text, re.I):
        return None
    if re.search(r"^(?:add|build|create|design|make|put|remove|change|fix|move|include|use)\b.*\b(?:an?|the|another|this|that) (?:[\w\-]+ ){0,3}(?:button|icon|feature|slider|section|component|toggle|function|key ?bind\w*|shortcut)s?\b", text, re.I) and phrase not in ("show numbers", "hide numbers"):
        return None  # "add a pause button to the player" is something to build
    if phrase == "reopen the last tab" and (re.match(r"(?:the|that|my) (?:tab|page|one)\b", text, re.I) or not re.search(r"\b(?:open|reopen|bring|get|restore|recover|undo|put|back|retrieve|didn't|accident|mistake|oops|whoops|wrong)\b", text, re.I)):
        return None
    if phrase in ("speed up the video", "slow down the video") and re.search(r"\b(?:yourself|shannon|claude|web ?site|site|app|computer|mac|laptop|code|script|program|dashboard|internet|wi-?fi|pages?|load(?:ing)?|swing|repl(?:y|ies)|answers?|typing)\b", text, re.I):
        return None  # "make the website faster" isn't about the video
    if phrase in PLAYING and CHOOSING.search(text):
        return None  # "play the first video" is a click, and commands.py knows how
    if unfamiliar and (unfamiliar > 1 or sure < 0.9 or phrase not in FORGIVING):
        return None
    watching = WATCHING.search(front["page"]) or PLAYERS.search(front["app"])
    if phrase in PLAYING and not watching and not ABOUT_MEDIA.search(text):
        return None  # "keep going" and "skip that one" are about a video only when there's a video
    if phrase in ON_A_PAGE and not front["page"].startswith("http") or re.search(r"\btabs\b", text, re.I) and "tab" not in phrase:
        return None
    if phrase in ON_A_PAGE | EDITING and talking or phrase in EDITING and not front["app"]:
        return None
    if "appname" in phrase and TRADES.search(text):
        return None
    if phrase == "stop listening" and not by_name and not re.search(r"\b(?:listening|shannon)\b", text, re.I) or phrase == "stop reading" and not re.search(r"\b(?:reading|talking|speaking|read|talk)\b", text, re.I):
        return None  # "that's enough" and "I'm done for today" are part of the conversation
    if re.search(r"\b(?:following|attached|pasted|you (?:wrote|sent|said|made|gave)|i (?:sent|pasted|attached|wrote))\b", text, re.I):
        return None
    if phrase in ("what time is it", "what's today's date") and SOME_OTHER_TIME.search(text):
        return None  # "what time is it playing Saturday"
    if phrase == "read this page to me" and not re.search(r"\b(?:page|article|story|post|hear|listen|aloud|out loud|to me|for me)\b", text, re.I) or phrase == "read me the headlines" and not front["page"].startswith("http"):
        return None
    if phrase == "look at my screen" and not re.search(r"\b(?:screen|charts?|graph|candles?|setup|looking at|seeing|i see|(?:got|have) (?:up|open|pulled up)|pulled up|in front of me)\b", text, re.I):
        return None
    if phrase == "how much time is left on the timer" and not timing and not re.search(r"\b(?:timer|alarm|countdown|clock)\b", text, re.I):
        return None
    if phrase == "lock my screen" and re.search(r"\b(?:in|down|rate|price|gains?|profit|date|spot)\b", text, re.I):
        return None
    if phrase in ("copy that", "press enter", "undo", "redo") and re.search(r"\b(?:everything|all|sentences?|words?|lines?|paragraphs?|twice|\w+ times|last \w+ \w+s)\b", text, re.I):
        return None  # it says how much, and the plain key doesn't
    if phrase == "turn on captions" and re.search(r"\b(?:off|hide|disable|remove|rid|no|lose|kill|stop|without|away|(?:don't|do not) (?:want|need|like))\b", text, re.I):
        phrase = "turn off captions"
    return phrase, sure
