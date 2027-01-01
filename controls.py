"""Running the Mac by voice: volume, videos, scrolling, buttons, windows, typing, timers, reminders and quick answers.

control() only works out what you meant and returns something like ("volume", ("by", 12)). mac.py and screen.py do it.
Anything it isn't sure about comes back as None, so it goes on to the rest of Shannon and then to Claude.
"""

import ast
import math
import operator
import random
import re
import time
from datetime import datetime, timedelta

import questions

if hasattr(re, "_MAXCACHE"):  # Python keeps 512 patterns ready, and Shannon has a lot more than that. Working them out again for every phrase takes 50 times as long
    re._MAXCACHE = max(re._MAXCACHE, 20_000)

# voice.py fills these in when you press the key, so "copy that" in a document isn't "copy that" to Claude.
FRONT = globals().get("FRONT", {"app": "", "page": "", "title": ""})
NUMBERS = globals().get("NUMBERS", 0)  # when Shannon last put numbers on the screen
TIMING = False  # True while a timer is running, so "how long do I have?" is about that
AWAKE = False  # True while Shannon is keeping the Mac awake, so "let it sleep" is about that
FOUND = globals().get("FOUND", {"path": "", "when": 0.0})  # the file you were last shown, so "open it" is about that
HUSHED = False  # True when Shannon was reading aloud as you pressed the key, so "that's enough" is about that

CLAUDE_APP = re.compile(r"claude", re.I)
NO_TYPING = re.compile(  # typing here could run a command, place an order or land in a password box
    r"terminal|iterm|warp|kitty|alacritty|ghostty|hyper|thinkorswim|thinkdesktop|tradingview|topstep|ninjatrader|tradovate|robinhood|schwab|coinbase|1password|passwords|keychain|lastpass|bitwarden|dashlane|loginwindow", re.I)

# ---------------------------------------------------------------- numbers and lengths of time

SMALL_NUMBERS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
WORD_NUMBER = rf"(?:(?:{'|'.join(SMALL_NUMBERS)}|hundred|thousand|million|billion|point|and a half|a half|half|a|an|and)(?:[\s\-]+|(?=\b)))+"
NUMBER = rf"(?:\d[\d,]*(?:\.\d+)?|(?:(?:{'|'.join(SMALL_NUMBERS)}|a hundred|a thousand|a million)(?:[\s\-]+(?:{'|'.join(SMALL_NUMBERS)}|hundred|thousand|million|billion|and(?= (?:{'|'.join(SMALL_NUMBERS)}|a half)\b)|oh(?= (?:one|two|three|four|five|six|seven|eight|nine)\b)|point|a half))*))"


def run_together(said):
    """Numbers said in a row: "three fifty" is 350, "nineteen ninety nine" is 1999 and "twenty one four fifty" is 21450. None when it could be anything, like "three five"."""
    whole = [one for one in said if one != "oh"]
    if len(whole) < 2:
        return whole[0] if whole and len(said) == 1 else None if said else 0
    small = said[-2] == "oh" and whole[-1] < 10  # "one oh five"
    if len(said) - len(whole) > 1 or "oh" in said and not small or not (small or 10 <= whole[-1] < 100) or whole[0] != int(whole[0]):
        return None
    if len(whole) == 2 and 1 <= whole[0] < 100:
        return whole[0] * 100 + whole[1]
    return whole[0] * 1000 + whole[1] * 100 + whole[2] if len(whole) == 3 and 10 <= whole[0] < 100 and 1 <= whole[1] < 10 else None


def number(text):
    """"fifty five" -> 55, "two and a half" -> 2.5, "three fifty" -> 350, "1,200" -> 1200. None if it isn't one."""
    text = text.lower().replace(",", "").replace("-", " ").strip()
    if re.fullmatch(r"\d+(?:\.\d+)?", text):
        return float(text) if "." in text else int(text)
    total, hundreds, said, after, half = 0, 0, [], None, 0  # after: what comes after "point"
    words = re.sub(r"\band a half\b", "halfmore", re.sub(r"^(?:a|an) (?=hundred|thousand|million|billion)", "one ", text)).split()
    for at, word in enumerate(words):
        if word in SMALL_NUMBERS or re.fullmatch(r"\d+(?:\.\d+)?", word):
            value = SMALL_NUMBERS.get(word)
            value = value if value is not None else float(word) if "." in word else int(word)
            row = said if after is None else after
            if row and row[-1] in (20, 30, 40, 50, 60, 70, 80, 90) and 0 < value < 10 and words[at - 1] in SMALL_NUMBERS:
                row[-1] += value
            else:
                row.append(value)
        elif word in ("oh", "o") and said and after is None:
            said.append("oh")
        elif word == "hundred" and after is None:
            many = said[0] * 1000 + said[1] * 100 if len(said) == 2 and "oh" not in said and 10 <= said[0] < 100 and 1 <= said[1] < 10 else (run_together(said) or 1) * 100 if len(said) < 2 else None  # "twenty two five hundred"
            if many is None:
                return None
            hundreds, said = hundreds + many, []
        elif word in ("thousand", "million", "billion") and after is None:
            many = run_together(said)
            if many is None:
                return None
            total, hundreds, said = total + max(hundreds + many, 1) * {"thousand": 1_000, "million": 1_000_000, "billion": 1_000_000_000}[word], 0, []
        elif word == "point" and after is None:
            after = []
        elif word == "halfmore":
            half = 0.5
        elif word != "and":
            return None
    rest = run_together(said)
    if rest is None or not (words and (said or after or hundreds or total)) or hundreds and rest >= 100:
        return None
    value = total + hundreds + rest + half + (float("0." + "".join(str(one) for one in after)) if after else 0)
    return int(value) if value == int(value) else value


UNIT = r"(?:seconds?|secs?|minutes?|mins?|hours?|hrs?)"
LENGTH = rf"(?:half an hour|(?:a|{NUMBER}) minutes? (?:and )?(?:fifteen|thirty|forty[ -]five|ten|twenty|15|30|45|10|20)(?!\s*(?:{UNIT}))\b|(?:a )?half[\s\-]hour|half a minute|(?:an|one) hour and a half|a minute and a half|a couple(?: of)? {UNIT}|a few {UNIT}|(?:a|an|{NUMBER})(?: and a half)?[\s\-]*{UNIT}(?:(?:,| and)?\s+{NUMBER}\s*{UNIT})*(?: and a half)?)"


def seconds(text):
    """"an hour and a half" -> 5400, "2 minutes 30 seconds" -> 150."""
    text = re.sub(r"\bmore ", "", text.lower().strip())
    fixed = {"half an hour": 1800, "half hour": 1800, "a half hour": 1800, "half-hour": 1800, "a half-hour": 1800, "half a minute": 30, "an hour and a half": 5400, "one hour and a half": 5400, "a minute and a half": 90}
    if text in fixed:
        return fixed[text]
    total = 0
    extra = re.fullmatch(rf"(.+? minutes?) (?:and )?(fifteen|thirty|forty[ -]five|ten|twenty|15|30|45|10|20)", text)
    if extra:  # "a minute thirty"
        return (seconds(extra[1]) or 0) + int(number(extra[2].replace("-", " ")) or 0) or None
    for amount, half, unit in re.findall(rf"(a couple(?: of)?|a few|an?|{NUMBER})( and a half)?[\s\-]*({UNIT})", text):
        size = 2 if amount.startswith("a couple") else 10 if amount == "a few" and unit.startswith("s") else 3 if amount == "a few" else 1 if amount in ("a", "an") else number(amount) or 0
        total += (size + (0.5 if half else 0)) * (3600 if unit.startswith("h") else 60 if unit.startswith("m") else 1)
    return int(total) or None


# ---------------------------------------------------------------- pieces people repeat

LITTLE = r"(?:(?:just |only )?(?:a )?(?:tiny |little |wee )?(?:bit|little|tad|touch|smidge|notch|hair)(?: bit)?(?: more)?|slightly|some|somewhat)"
LOTS = r"(?:a (?:whole )?(?:lot|ton|bunch)(?: more)?|way|much|really|a great deal)"
IT = r"(?:it|that|this|this thing|everything)"
SOUND = r"(?:volume|sound|audio|music|song|video|speakers?|tv|youtube|spotify|computer|mac|laptop)"
PLAYING = r"(?:video|music|song|track|movie|show|episode|podcast|audio|playback|clip|youtube|spotify|tab)"
THE = r"(?:the |my |this |that )?"
WINDOW = r"(?:window|app|application|program)"
PAGE = r"(?:page|article|site|website|web ?page|post|story|thread|document|doc|tab|list|screen|chart)"


def size_of(text):
    return "lot" if re.search(LOTS, text, re.I) else "little" if re.search(LITTLE, text, re.I) else ""


def full(pattern, text):
    return re.fullmatch(pattern, text, re.I)


# ---------------------------------------------------------------- each kind of control


def sound(text):
    if full(rf"(?:hit|press|tap) (?:the )?mute(?: (?:button|key))?|(?:mute|silence)(?: (?:{IT}|{THE}{SOUND}))?|(?:turn|shut|switch|cut) (?:off {THE}(?:sound|volume|audio)|{THE}(?:sound|volume|audio) (?:all the way )?off)|(?:no|no more|kill the|cut the) (?:sound|audio|noise|volume)", text):
        return "volume", ("mute", True)
    if full(rf"(?:un[\s\-]?mute)(?: (?:{IT}|{THE}{SOUND}))?|turn (?:the )?mute off|turn off (?:the )?mute|mute off|no more mute|stop muting(?: (?:{IT}|{THE}{SOUND}))?|(?:take|get|bring) (?:{IT}|{THE}(?:{SOUND}|video|mac|computer|laptop)) off (?:of )?mute|(?:bring|get|give me) (?:back )?{THE}(?:sound|volume|audio)(?: back)?(?: on)?|(?:turn|switch|put) (?:(?:back )?on {THE}(?:sound|volume|audio)|{THE}(?:sound|volume|audio) (?:back )?on)", text):
        return "volume", ("mute", False)
    if full(rf"(?:(?:turn|crank|put|bring|make|set) )?(?:{IT}|{THE}{SOUND})?\s*(?:all the way up|(?:up )?to (?:the )?(?:max(?:imum)?|full)(?: volume)?|as loud as (?:it goes|possible))|(?:max(?:imum)?|full) volume", text) and not full(r"all the way up", text):
        return "volume", ("set", 100)
    if full(rf"(?:(?:turn|crank|put|bring|make|set|take|get) )?(?:{IT}|{THE}{SOUND})?\s*(?:(?:all the way|completely|totally) (?:down|off|quiet)|down (?:all the way|completely|to (?:nothing|zero|the bottom))|(?:down )?to (?:nothing|zero|the lowest)|as (?:low|quiet) as (?:it goes|possible|it can go))(?: please)?", text) and not re.match(r"(?:all the way|completely|down|to|make)\b", text, re.I) and not full(rf"(?:turn|crank|put|bring|make|set|take|get)? ?{THE}(?:computer|mac|laptop|tv) .*off", text):
        return "volume", ("set", 0)
    if full(rf"(?:turn |bring |put )?(?:{IT}|{THE}{SOUND}) (?:up |down )?(?:to |at )?half(?: ?way)?(?: volume)?|half volume", text):
        return "volume", ("set", 50)
    by = full(rf"(?:(?:turn|crank|bring|put|bump|move|nudge|tick) )?(?:{IT}|{THE}{SOUND})?\s*(?P<d>up|down)(?: {THE}{SOUND})? by (?P<n>{NUMBER}) ?(?:percent|%|points?|notches)?", text) or full(
        rf"(?P<d>raise|increase|boost|lower|decrease|reduce|drop|louder|quieter)(?: (?:{IT}|{THE}{SOUND}|{THE}volume level))? by (?P<n>{NUMBER}) ?(?:percent|%|points?)?", text) or full(rf"(?:{THE})?(?:volume|sound) (?P<d>up|down) (?P<n>{NUMBER}) ?(?:percent|%|points?)", text) or full(rf"(?:turn |crank |bump )?(?P<d>up|down|raise|increase|boost|lower|decrease|reduce) {THE}(?:volume|sound|audio) (?P<n>{NUMBER}) ?(?:percent|%|points?)", text)
    if by and number(by["n"]) and not re.search(r"brightness|second|minute", text, re.I):
        return "volume", ("by", min(100, round(number(by["n"]))) * (1 if by["d"].lower() in ("up", "raise", "increase", "boost", "louder") else -1))
    named = full(rf"(?:(?:set|turn|put|make|change|bring|take|go|i want|i'd like|i need|give me|use)(?: (?:it|{THE}(?:volume|sound|audio))?(?: level)?)?(?: (?:up|down))? ?(?:to|at|on)? ?(?:the )?)?(?P<w>max(?:imum)?|full|full blast|highest|loudest|high|medium|middle|half|normal|default|standard|regular|low|lowest|minimum|quietest)(?: (?:possible|setting|level))?(?: (?:volume|sound|audio)(?: level)?)?", text)
    if named and re.search(r"\b(?:volume|sound|audio)\b", text, re.I):
        word = named["w"].lower()
        return "volume", ("set", 100 if re.match(r"max|full|highest|loudest", word) else 80 if word == "high" else 20 if word == "low" else 10 if word in ("lowest", "minimum", "quietest") else 50)
    match = full(rf"(?:turn|crank|bump|bring) (?:up|down) {THE}(?P<v>volume|sound|audio) (?:to|at) (?P<n>{NUMBER}) ?(?P<p>percent|%)?", text) or full(rf"(?:(?:set|turn|put|make|change|bring|adjust|get|take|keep|leave|have|move|bump|drop|raise|lower|crank|i want|i need|give me) )?(?:{IT}|{THE}{SOUND})?\s*(?P<v>volume|sound)?(?: level)?\s*(?:up|down|back)?\s*(?:to|at|on)?\s*(?:like |about |around )?(?P<n>{NUMBER})\s*(?P<p>percent|%)?(?: volume)?", text)
    if match and re.search(r"\b(?:volume|sound|audio|percent)\b|%|^turn (?:it|that|this) (?:up|down) to\b", text, re.I) and not re.search(r"\bbrightness\b", text, re.I) and (re.search(r"\b(?:volume|sound|audio|music)\b", text, re.I) or re.match(r"turn (?:it|that|this) (?:up|down) to\b", text, re.I)):
        level = number(match["n"])
        if level is not None and 0 <= level <= 100:
            return "volume", ("set", int(level * 10 if level <= 10 and level == int(level) and not match["p"] and re.search(r"\bout of ten\b", text) else level))
    up_down = (
        full(rf"(?:(?:turn|crank|pump|bump|nudge) (?:{IT}|{THE}{SOUND})|(?:bring|put|take|tick) {THE}(?:volume|sound|audio|music|speakers?)) (?:(?:way|back|right) )?(?P<d>up|down)(?: (?:{LITTLE}|{LOTS}|more|louder|please|(?:real |really |way |nice and )?low))*", text)
        or full(rf"(?:turn|crank|pump|bump) (?P<d>up|down) {THE}{SOUND}(?: (?:{LITTLE}|{LOTS}|more|for me))*", text)
        or full(rf"(?:bring|put|take|get|push|pull) (?P<d>up|down) {THE}(?:volume|sound|audio|music|speakers?)(?: (?:{LITTLE}|{LOTS}|more|for me))*", text)
        or full(rf"(?:{THE})?(?:volume|sound|audio|music|speakers?) (?P<d>up|down)(?: (?:{LITTLE}|{LOTS}|more))*", text)
        or full(rf"(?:(?:make|get|turn) (?:{IT}|{THE}{SOUND}) )?(?:(?:{LITTLE}|{LOTS}) )?(?P<d>louder|quieter|softer|lower|quiet down)(?: (?:{LITTLE}|{LOTS}))?", text)
        or full(rf"(?P<d>raise|increase|boost|lower|decrease|reduce|drop) (?:{THE}(?:volume|sound|audio|music)|{THE}volume level)(?: (?:{LITTLE}|{LOTS}|more))*", text)
        or full(rf"(?:it's|that's|this is|it is|that is|{THE}{SOUND}(?:'s| is)) (?:(?:way|a (?:little|bit)|much|really|so|super|very|pretty|kind of|kinda|just|still) )*(?:too |so )?(?P<d>loud|quiet|low|soft)(?: (?:for me|in here|right now|now))*", text)
        or full(rf"{THE}(?:volume|sound|audio)(?:'s| is) (?:(?:way|a (?:little|bit)|much|really|still|just) )*(?:too |up too |up so )(?P<d>high|much)(?: (?:for me|in here|right now|now))*", text)
        or full(rf"(?:i can(?:'t|not) hear (?:{IT}|{THE}{SOUND}|anything|a thing)(?: (?:very )?well)?)(?P<d>)", text)
    )
    if up_down and not full(r"(?:make it )?(?:lower|softer)", text):
        up = up_down["d"].lower() in ("up", "louder", "raise", "increase", "boost", "quiet", "low", "soft", "")
        step = 30 if re.search(r"\bdown \w* ?\w* ?low\b", text, re.I) else {"lot": 30, "little": 7}.get(size_of(text), 15)
        return "volume", ("by", step if up else -step)
    return None


SHORTS = re.compile(r"youtube\.com/shorts|tiktok\.com|(?:instagram|facebook)\.com/reels?")  # one short video after another
VIDEO_PAGE = re.compile(r"(?:youtube|netflix|hulu|disneyplus|vimeo|twitch|max|primevideo|peacocktv|paramountplus|tiktok)\.(?:com|tv)|(?:instagram|facebook)\.com/reel")


PLAYER = re.compile(r"spotify|com\.apple\.(?:music|podcasts|tv)\b|^(?:music|podcasts|tv)$|\bvlc\b|\biina\b|pandora|tidal|deezer", re.I)  # apps that play things


FREE_FLOW = re.compile(
    r"(?:(?:ok|okay|hey|shannon|please|can you|let's|go into|go|start|turn on|begin|switch to|use)[\s,]+)*(?:the )?(?:free[\s-]?flow(?: mode)?|hands[\s-]?free(?: mode)?|(?:keep|stay|start) listening(?: (?:to me|for a (?:bit|while|minute)|until i say (?:stop|so)))?"
    r"|(?:listen|stay on) (?:to me )?until i (?:say stop|tell you to stop|say so|tap (?:it|the key)))(?: (?:mode|on|please))*", re.I)  # talking without holding the key: flow.py


def about_music():
    """True when "who is this?" can be about a song: one's in front of you, or it's the last thing you asked for."""
    import spotify  # it needs this file too

    return bool(VIDEO_PAGE.search(FRONT["page"]) or PLAYER.search(FRONT["app"])) or spotify.lately()


def playing(text):
    watching = "youtube.com" in FRONT["page"]
    if PLAYER.search(FRONT["app"]) and full(r"stop|next|skip|previous|back|go back", text):
        return "media", {"stop": "pause", "next": "next", "skip": "next"}.get(text.lower(), "previous")
    tune = r"(?:(?:music|songs?|tracks?|tunes?|podcasts?|audio ?book|videos?|movie|clip|playlist|album|beat|jams?)(?: (?:playing|that's (?:playing|on)))?)"
    if full(rf"(?:kill|cut|end|shut off|turn off|shut down|cut off|silence) (?:the|this|that|my) {tune}|(?:shut|turn|cut) (?:the|this|that|my) {tune} off|shut (?:it|that|this|him|her|them) up", text):
        return "media", "pause"
    if watching and full(r"(?:(?:play|make|run)(?: (?:it|this|that|the video))? )?(?:(?:twice|two times|2 times|2x) as fast|double time|(?P<h>half as fast|half time))", text):
        return "video", ("rate", 0.5 if re.search(r"\bhalf\b", text, re.I) else 2)
    if full(r"play (?:it|that|this|that one|this one) (?:again|back|one more time|once more|over again)(?: from the (?:top|start|beginning))?|run it back(?: again)?", text) and FRONT["app"] and not CLAUDE_APP.search(FRONT["app"]):
        return "video", ("restart", None)
    if FRONT["app"] and not CLAUDE_APP.search(FRONT["app"]) and not HUSHED and full(r"(?:please |okay |ok |hey |just |now )*(?:stop(?: (?:it|that|this|the noise|the sound))?|(?:shut|turn|cut) (?:it|that|this|that noise|that thing) off|make it stop|enough|that's enough|kill the sound)(?: (?:now|please|already))*", text):
        return ("media", "pause") if VIDEO_PAGE.search(FRONT["page"]) or PLAYER.search(FRONT["app"]) else ("quiet", None)
    if VIDEO_PAGE.search(FRONT["page"]):
        if full(r"stop", text):
            return "media", "pause"
        if full(rf"(?:hit |press |click )?skip(?: {IT}| this one)?", text):
            return "media", "skip"
        if full(r"(?:(?:go|skip|move|jump|switch|on)(?: on| ahead| over)? to |show me |give me |swipe (?:up )?to )?(?:the )?next (?:video|short|clip|reel|tik ?tok|one)|next|swipe(?: up)?", text):
            return "media", "next"
        if full(r"(?:(?:go|skip|jump|switch|take me)(?: back)? to |show me |play )?(?:the )?(?:previous|last|other|earlier) (?:video|short|clip|reel|tik ?tok|one)(?: again)?|(?:go |swipe )?back (?:a|one|to the last|to the previous) (?:video|short|clip|reel|one)|the (?:video|one) before|swipe down", text):
            return ("media", "previous") if SHORTS.search(FRONT["page"]) else ("browser", "back")
        if full(r"(?:play |go to |start |skip to |watch )?(?:the )?next episode", text):
            return "press", ("next episode", "button")
    if full(rf"(?:hit |press |click )?pause(?: (?:{IT}|{THE}{PLAYING}))?(?: for (?:a )?(?:second|sec|minute|moment|now|bit))?|pause (?:whatever|what)(?:'s| is)(?: this)?(?: playing| on)?|(?:stop|halt|hold) {THE}{PLAYING}(?: for (?:a )?(?:second|sec|minute|moment|now|bit))?|stop (?:playing|{IT} (?:from )?playing)|stop playing {THE}?{PLAYING}", text):
        return "media", "pause"
    if full(rf"(?:hit |press |click )?(?:play|resume|un[\s\-]?pause)|(?:resume|un[\s\-]?pause|continue|keep) (?:playing|{IT}|{THE}{PLAYING}|watching)|play (?:it|that|this|the (?:video|music|song|movie|podcast|clip))(?: again)?|(?:start|get) (?:{IT}|{THE}{PLAYING}) (?:back up|going again|playing(?: again)?|again)", text):
        return "media", "play"
    if full(r"(?:play|put on|go to|skip to) (?:the )?next(?: one)?|(?:(?:play |go to |skip to )?(?:the )?next (?:song|track)|skip (?:{0}|(?:this|that|the) (?:song|track|one)|song|track|to the next (?:song|track|one))|skip|change (?:the|this) (?:song|track)|next song|(?:play|give|put on)(?: me)? (?:something (?:else|different|new)|(?:another|a different|a new) (?:one|song|track)))".format(IT), text):
        return "media", "next"
    if full(r"(?:(?:play |go (?:back )?to )?(?:the )?(?:previous|last) (?:song|track)(?: again)?|go back (?:a|one) (?:song|track)|(?:put|play|throw|run|bring) (?:the |that )?(?:last|previous) (?:song|track)(?: (?:back|on|back on|again))+|play that (?:song|track)(?: again)?|replay (?:that|this|the) (?:song|track)|(?:play |go (?:back )?to |put on )?(?:the )?(?:song|track|one) (?:right )?before (?:this|that)(?: (?:one|song|track))?)", text):
        return "media", "previous"
    # moving around inside a video
    if watching and full(r"(?:start(?:ed)?|stop|stopped|play|run|take)(?: it| this| the video)?(?: all)? over(?: again)?|(?:start|play)(?: it| this| the video)? from the (?:start|top|beginning)|(?:take (?:it|this) )?from the (?:top|beginning|start)|(?:back )?to the (?:beginning|start)", text):
        return "video", ("restart", None)
    if watching and full(rf"(?:blow {IT} up|blow up {IT}|make {IT} (?:huge|giant|fill the screen|take up the (?:whole |entire )?screen))", text):
        return "video", ("full screen", True)
    if full(r"(?:(?:go|skip|jump|run (?:it|that|this)) back|back up|rewind)(?: a (?:little|bit|little bit|second|sec|couple(?: of)? seconds?))?|(?:replay|repeat|rewind|run back|play back) (?:it|that|this|(?:that|the last) (?:part|bit|second|moment|play))(?: (?:again|one more time|real quick))?|(?:show|play|let me see|let me hear) (?:me )?that (?:part )?(?:again|one more time)|one more time", text) and watching and not full(r"go back", text):
        return "video", ("skip", -10)
    if full(r"back up a (?:second|sec|minute|moment)", text):
        return None
    ahead = full(rf"(?:skip|fast[\s\-]?forward|jump|go|move|scrub|forward)(?: (?:it|{THE}video))?(?: (?P<w>ahead|forward|up))?(?: by)?(?: (?:about|like|maybe))?(?: (?P<t>{LENGTH}|{LITTLE}|{LOTS}))?(?: (?P<w2>ahead|forward|into (?:it|the video)))?", text)
    if ahead and "up" in ((ahead["w"] or "").lower(), (ahead["w2"] or "").lower()) and not re.search(UNIT, text, re.I):
        ahead = None  # "move it up" isn't about time
    if ahead and (re.match(r"(?:skip|fast|forward)", text, re.I) or ahead["w"] or ahead["w2"]) and (ahead["t"] or ahead["w"] or re.match(r"fast", text, re.I)) and not full(rf"(?:go|move|jump) (?:ahead|forward|up)|forward|skip up|(?:go|move|jump) up {LITTLE}", text):
        return "video", ("skip", seconds(ahead["t"] or "") or (60 if size_of(text) == "lot" else 10))
    back = full(rf"(?:rewind|(?:go|skip|jump|move|scrub|run) back|back up|back)(?: (?:it|{THE}video))?(?: by)?(?: (?:about|like|maybe))?(?: (?P<t>{LENGTH}|{LITTLE}|{LOTS}))?", text)
    if back and (back["t"] or re.match(r"(?:rewind|skip back)", text, re.I)):
        return "video", ("skip", -(seconds(back["t"] or "") or (60 if size_of(text) == "lot" else 10)))
    if full(rf"(?:(?:re)?start|play) (?:{IT}|{THE}{PLAYING}) (?:over(?: again)?|from the (?:beginning|start|top))|restart {THE}{PLAYING}|(?:go|jump|skip|take (?:it|me)) (?:back )?to the (?:beginning|start) of {THE}{PLAYING}|start over" if watching else
            rf"(?:(?:re)?start|play) (?:{IT}|{THE}{PLAYING}) (?:over(?: again)?|from the (?:beginning|start|top))|restart {THE}{PLAYING}|(?:go|jump|skip|take (?:it|me)) (?:back )?to the (?:beginning|start) of {THE}{PLAYING}", text):
        return "video", ("restart", None)
    if full(rf"(?:(?:make|put|play|open|watch|get|go|turn|enter|switch)(?: (?:{IT}|{THE}(?:video|player|youtube|movie)))?(?: (?:in|into|to|on))? )?full[\s\-]?screen(?: (?:{IT}|mode|{THE}(?:video|player|movie)))?", text):
        return "video", ("full screen", True)
    if full(rf"(?:make|get|put) (?:it|this|the video) (?:not|un)[\s\-]?full[\s\-]?screen|(?:no|not) full[\s\-]?screen(?: anymore)?", text):
        return "video", ("full screen", False)
    if full(rf"(?:exit|leave|get out of|get (?:it|me) out of|close|turn off|undo|stop|end|come out of)(?: the)? full[\s\-]?screen(?: mode)?|(?:make|get) (?:it|the video) (?:small|smaller|normal|regular)(?: again)?" if watching else r"(?:exit|leave|get out of|get (?:it|me) out of|close|turn off|undo|stop|end|come out of)(?: the)? full[\s\-]?screen(?: mode)?", text):
        return "video", ("full screen", False)
    captions = r"(?:closed )?(?:captions?|captioning|subtitles?|cc)"
    if full(rf"(?:turn|switch) (?:on|off) {THE}{captions}|(?:turn|switch) {THE}{captions} (?:on|off)|(?:show|hide|enable|disable|add|remove|put on|give me|get rid of)(?: me)? {THE}{captions}|{captions}(?: (?:on|off))?", text):
        return "video", ("captions", None if full(captions, text) else not re.search(r"\b(?:off|hide|disable|remove|rid)\b", text, re.I))
    if full(rf"(?:turn on |go (?:in)?to |switch to |use )?(?:theater|theatre|cinema) mode|(?:exit|leave|turn off) (?:theater|theatre|cinema) mode", text):
        return "video", ("theater", None)
    faster = full(rf"(?:speed (?:{IT}|{THE}{PLAYING}) up|speed up {THE}{PLAYING}|play (?:it|this|{THE}{PLAYING}) (?:(?:{LITTLE}|{LOTS}) )?faster)(?: (?:{LITTLE}|{LOTS}))?", text)
    slower = full(rf"(?:slow (?:{IT}|{THE}{PLAYING}) down|slow down {THE}{PLAYING}|play (?:it|this|{THE}{PLAYING}) (?:(?:{LITTLE}|{LOTS}) )?slower|(?:play (?:it|this) )?in slow motion)(?: (?:{LITTLE}|{LOTS}))?", text)
    if watching and not (faster or slower):
        faster, slower = full(rf"(?:go |make it (?:go )?)?(?:(?:{LITTLE}|{LOTS}) )?faster|speed up", text), full(rf"(?:go |make it (?:go )?)?(?:(?:{LITTLE}|{LOTS}) )?slower|slow down", text)
    if watching and not (faster or slower):  # "turn the speed down"
        the_speed = r"(?:the |its |his |her |that )?(?:playback |video )?speed"
        size = rf"(?: (?:{LITTLE}|{LOTS}))?"
        faster = full(rf"(?:turn|bring|take|crank|bump|put|push) {the_speed} up{size}|(?:turn|bring|crank|bump) up {the_speed}{size}|(?:increase|raise|up) {the_speed}{size}", text)
        slower = full(rf"(?:turn|bring|take|drop|put|knock) {the_speed} down{size}|(?:turn|bring|take|knock) down {the_speed}{size}|(?:decrease|lower|reduce|drop) {the_speed}{size}", text)
    if (faster or slower) and (watching or re.search(rf"\b(?:play|{PLAYING})\b", text, re.I)):
        return "video", ("speed", (1 if faster else -1) * (3 if size_of(text) == "lot" else 1))
    rate = full(rf"(?:(?:play|put|run|watch|set|make|have|get|change|switch|go|speed|slow|crank|bump|kick|jack|turn|push|take|drop|bring|ramp)(?: (?:{IT}|{THE}{PLAYING}))?(?: (?:up|down|back))?(?: (?:at|in|on|to))? )?(?:a )?(?P<r>three quarters?|a quarter|one and (?:a|one) quarter|one and three quarters|double|twice|two times|two|2|triple|half|normal|regular|one and a half|one point (?:two five|five|seven five|two|seven)|zero point five|point five|\d?\.\d+|1)(?: ?x| times)?(?: the)?(?: (?:the )?(?:playback )?speed| the normal speed)", text) or full(
        r"(?:play (?:it|this|the video) (?:at|on) )(?P<r>\d(?:\.\d+)?) ?x", text)
    if rate:
        said = rate["r"].lower()
        speed = {"three quarter": 0.75, "three quarters": 0.75, "a quarter": 0.25, "one and a quarter": 1.25, "one and one quarter": 1.25, "one and three quarters": 1.75, "double": 2, "twice": 2, "two times": 2, "triple": 2, "half": 0.5, "normal": 1, "regular": 1, "point five": 0.5, "one point two five": 1.25, "one point seven five": 1.75}.get(said) or number(said) or 1
        return "video", ("rate", max(0.25, min(2, round(speed * 4) / 4)))
    return None


SCROLL_WORD = r"(?:scroll(?:ing|ed)?|scrole|roll|scrawl|stroll|school|scoll|crawl|squirrel)"
MANY = r"(?P<n>\d|two|three|four|five|six) (?:pages?|times|screens?)"


def scrolling(text):
    if FRONT["app"] and not re.search(r"safari|chrome|firefox|edge|arc|brave|claude|preview", FRONT["app"], re.I):  # in something you write in, the cursor goes too
        match = full(r"(?:go|jump|move|get|take me|put the cursor)(?: (?:back|the cursor|me))*(?: (?:to|at))? (?:the )?(?P<w>end|start|beginning|top|bottom) of (?:the |this |my )?(?:document|doc|note|file|text|email|message)", text)
        if match:
            return "key", "text end" if match["w"].lower() in ("end", "bottom") else "text start"
    text = re.sub(r"\btwice\b", "two times", re.sub(r"\ba (?:couple(?: of)?|few) (?=pages|times|screens)", lambda m: "two " if "couple" in m[0].lower() else "three ", text, flags=re.I), flags=re.I)
    match = full(rf"(?:keep |continue |start |just )?{SCROLL_WORD}(?: (?:{IT}|{THE}{PAGE}))?(?: (?:back|on))?(?P<rest>(?: (?:down|up|{LITTLE}|{LOTS}|more|further|farther|again|faster|slowly|a (?:page|screen)|half (?:a )?(?:page|screen)|one page|{MANY}|all the way(?: back)?|(?:the|this|that) {PAGE}|please|to the (?:very )?(?:top|bottom|end|beginning|start)(?: of (?:the|this|that) {PAGE})?|(?:down|up) to the (?:top|bottom)|on (?:this|the|that) {PAGE}|for me))*)", text)
    if match and (match["rest"].strip() or re.match(r"(?:keep |continue |start |just )?scroll", text, re.I)):
        rest = match["rest"].lower()
        way = "up" if re.search(r"\b(?:up|top|beginning|start)\b", rest) or re.search(rf"\b{SCROLL_WORD} back\b", text, re.I) and "down" not in rest and "bottom" not in rest else "down"
        if re.search(r"\b(?:top|bottom|end|beginning|start|all the way)\b", rest):
            return "scroll", (way, "end")
        many = number(match["n"]) if match["n"] else None
        rest = re.sub(r"\b(?:some )?more\b", "", rest) if not re.search(r"\b(?:little|bit|tad)\b", rest) else rest
        return "scroll", (way, many or {"lot": 3, "little": 0.4}.get(size_of(rest), 0.5 if "half" in rest else 1))
    match = full(rf"(?:(?:go|jump|get|head|take me|bring me|move)(?: (?:all the way|right|straight))?(?: back)?(?: (?:up|down))? to|back(?: up)? to) (?:the )?(?:very )?(?P<e>top|bottom|end)(?: of (?:the|this|that) {PAGE})?", text)
    if match:
        return "scroll", ("up" if match["e"].lower() == "top" else "down", "end")
    match = full(rf"(?:bring|move|take|pull|slide|roll) (?:the|this|that) {PAGE}(?: back)? (?P<d>down|up)(?: (?:{LITTLE}|{LOTS}|more))?", text)
    if match and not re.search(r"\b(?:chart|video)s? back up", text, re.I):
        return "scroll", (match["d"].lower(), {"lot": 3, "little": 0.4}.get(size_of(text), 1))
    match = full(rf"(?:go|move|slide)(?: (?:back|on))? (?P<d>down|up)(?: (?:{LITTLE}|{LOTS}|more|further|farther))?|show me more of (?:the|this) {PAGE}", text)
    if match:
        return "scroll", ((match["d"] or "down").lower(), {"lot": 3, "little": 0.4}.get(size_of(re.sub(r"some more|more", "", text)), 1))
    if full(r"(?:(?:take me|go|get me|bring me|jump|get) )?(?:all the way )?(?:back )?(?:up top|up to the top|to the top)(?: again| please)?|back up top", text):
        return "scroll", ("up", "end")
    match = full(r"(?:back )?all the way (?:back )?(?P<d>up|down)", text)
    if match and FRONT["page"].startswith("http"):
        return "scroll", (match["d"].lower(), "end")
    match = full(r"page (?P<d>down|up)(?: (?P<n>\d|two|three|four|five) times)?", text)
    if match:
        return "scroll", (match["d"].lower(), number(match["n"]) if match["n"] else 1)
    return None


def browser(text):
    if full(r"(?:(?:oops|whoops|wait|no|shoot|crap|damn)[\s,]+)*(?:i )?(?:didn't mean to close (?:that|this|it)(?: (?:tab|page|one))?|(?:accidentally )?closed (?:that|it|the wrong (?:tab|one|page))(?: tab| page)?(?: (?:by (?:accident|mistake)|on accident|accidentally)))", text) or full(r"(?:(?:oops|whoops|wait|no|shoot|crap|damn)[\s,]+)*(?:i )?(?:accidentally )?closed the wrong (?:tab|page)", text):
        return "browser", "reopen"
    if full(rf"(?:hit |do a |give (?:it|the page) a )?(?:refresh|reload)(?: (?:{IT}|{THE}{PAGE}|{THE}(?:browser|safari)|tradingview|youtube))?(?: (?:again|for me))?", text):
        return "browser", "reload"
    if full(r"(?:(?:go|take me|get|bring me|send me) )?back(?: up)? (?:a|one) page|go back (?:to|on) (?:the )?(?:last|previous) page|(?:the )?previous page|back up|(?:hit|press|click)(?: on)? (?:the )?back(?: button| arrow)?|use the back button|back button", text):
        return "browser", "back"
    pages_back = full(rf"(?:(?:go|take me|get|bring me|send me|jump) )?back (?P<n>{NUMBER}|a couple(?: of)?|a few) pages?", text)
    if pages_back:
        many = {"a couple": 2, "a couple of": 2, "a few": 3}.get(pages_back["n"].lower()) or number(pages_back["n"]) or 1
        return ("steps", [("browser", "back")] * int(many)) if 1 < many <= 8 else ("browser", "back")
    if full(r"go forward(?: (?:a|one) page)?|(?:hit|press|click)(?: on)? (?:the )?forward(?: button| arrow)?|forward (?:a|one) page|forward button", text):
        return "browser", "forward"
    if full(rf"(?:re-?open|we (?:re-?)?open(?:ed)?|bring back|get back|un-?close|undo closing|open back up)(?: (?:that|the|my|this))?(?: last| closed| old| previous)*(?: (?:tab|window|page))(?: (?:that )?(?:i|you|we) (?:just |accidentally )*(?:closed|had open))?|undo (?:that |the )?clos(?:e|ing)(?: tab)?|(?:oops|whoops)[\s,]+(?:bring|open) (?:that|it) back(?: up)?", text):
        return "browser", "reopen"
    match = full(rf"zoom(?: (?:{THE}{PAGE}|{IT}))? (?P<z>in|out)(?: (?:a bit|a little|more))?{TIMES}", text)
    if match and 1 < how_many(match) <= 8:
        return "steps", [("browser", f"zoom {match['z'].lower()}")] * how_many(match)
    match = full(rf"zoom(?: (?:{THE}{PAGE}|{IT}))? (?P<z>in|out)(?: (?:{LITTLE}|{LOTS}|more|again|on (?:this|the|that)(?: {PAGE})?))*|make (?:the |this )?(?:text|words|font|page|website|site)(?: (?:on (?:the|this) page))? (?:{LITTLE} |{LOTS} )?(?P<b>bigger|larger|smaller)", text)
    if match:
        inward = (match["z"] or "").lower() == "in" or (match["b"] or "").lower() in ("bigger", "larger")
        return "browser", ("zoom in" if inward else "zoom out") + (" a lot" if size_of(text) == "lot" else "")
    match = full(rf"(?:(?P<up>bump|crank|blow|turn|size|scale|jack|bring|kick|boost)(?: up)? (?:the |this )?(?:text|words|font|print|letters|writing)(?: size)?(?: up)?|(?P<down>shrink|(?:bump|turn|bring|take|knock|scale|size)(?: down)?) (?:the |this )?(?:text|words|font|print|letters|writing)(?: size)?(?: down)?)(?: (?:{LITTLE}|{LOTS}))*", text)
    if match and re.search(r"\b(?:up|down)\b|^shrink", text, re.I):
        return "browser", ("zoom out" if re.search(r"\bdown\b|^shrink", text, re.I) else "zoom in") + (" a lot" if size_of(text) == "lot" else "")
    if re.search(r"youtube\.com/watch", FRONT["page"]) and full(r"make (?:it|this|that) (?:bigger|larger)", text):
        return "video", ("full screen", True)
    match = full(rf"make (?:it|this|that|everything)(?: (?:{LITTLE}|{LOTS}))? (?P<b>bigger|larger|smaller)", text)
    if match and re.search(r"safari|chrome|firefox|edge|arc", FRONT["app"], re.I) and not re.search(r"youtube\.com/watch", FRONT["page"]):
        return "browser", ("zoom out" if match["b"].lower() == "smaller" else "zoom in") + (" a lot" if size_of(text) == "lot" else "")
    if full(r"(?:(?:open|make|start|give me|get me|create|pull up)(?: up)? )?(?:(?:a|an|another|one more|me a) )?(?:(?:new|blank|empty|fresh) )+(?P<w>tab)(?: (?:in|on) safari)?(?: (?:for me|please))?", text):
        return "browser", "new tab"
    if full(r"(?:(?:open|make|start|give me|get me|create|pull up)(?: up)? )?(?:(?:a|an|another) )?(?:(?:new|blank|empty|fresh) )+(?:safari |browser )?window(?: (?:in|on) safari)?", text):
        return "browser", "new window"
    if full(r"(?:(?:open|make|start|give me|go)(?: up)? )?(?:(?:a|an|another|into) )?(?:new )?(?:private|incognito)(?: (?:browsing|safari|browser))? (?:window|tab|mode)|(?:open|start) private browsing", text):
        return "browser", "private window"
    if full(rf"bookmark (?:{IT}|{THE}{PAGE})|(?:add|save) (?:{IT}|{THE}{PAGE}) (?:to|in) (?:my |the )?bookmarks|(?:add|make) (?:a )?bookmark", text):
        return "browser", "bookmark"
    browsing = re.search(r"safari|chrome|firefox|edgemac|thebrowser|brave", FRONT["app"], re.I)
    if (browsing or re.search(r"safari|brows", text, re.I)) and "youtube.com" not in FRONT["page"]:
        match = full(r"(?:open|show|pull up|bring up|go to|see|let me see|check|where(?:'s| is| are))(?: me)?(?: up)? (?:all )?(?:my |the )?(?:(?:browsing|safari(?:'s)?|browser|web) )?(?P<w>history|bookmarks?|reading list)(?: (?:in|on) safari)?", text)
        if match:
            return "browser", {"h": "history", "b": "bookmarks", "r": "show reading list"}[match["w"][0].lower()]
    if full(rf"(?:add|save|put) (?:{IT}|{THE}{PAGE}) (?:to|in|on) (?:my |the )?reading list", text):
        return "browser", "reading list"
    if full(r"(?:(?:click|tap|go|jump|get)(?: (?:on|in|to|up to|into))?|select|open|put (?:the|my) cursor in) (?:the )?(?:address|url|website) (?:bar|box|field)|(?:address|url) bar", text):
        return "browser", "address bar"
    if full(r"(?:reset|undo) (?:the )?zoom(?:ing)?|zoom (?:back )?to (?:1,? )?(?:normal|a hundred|100|one hundred)(?: ?(?:percent|%))?|(?:normal|regular|actual) (?:zoom|size)|make (?:the )?(?:text|page) normal(?: size)?(?: again)?", text):
        return "browser", "zoom reset"
    if full(rf"(?:copy|grab|get)(?: me)? (?:the |this )?(?:link|url|address|web address)(?: (?:to|of|for|from) (?:{IT}|(?:this|the|that) (?:{PAGE}|video)))?|copy (?:this|the) (?:page|video|site|website)(?:'s)? (?:link|url|address)", text):
        return "browser", "copy link"
    if full(rf"(?:copy|grab|get)(?: me)? (?:(?:the |this )?(?:{PAGE}|site|article|video)(?:'s)? (?:title|name|headline)|the (?:title|name|headline) of (?:this|the)(?: {PAGE}| site| article| video)?)", text):
        return "browser", "copy title"
    if full(rf"(?:find|search|look)(?: (?:for )?something)? (?:on|in|through) (?:(?:the|this|that) )?{PAGE}|search (?:the|this) {PAGE}|(?:open|show|bring up)(?: the)? find(?: bar| box)?|(?:command|control|press command) f", text) and FRONT["app"] and not CLAUDE_APP.search(FRONT["app"]):
        return "find", ""
    match = full(rf"(?:find|highlight|locate|look for|where does it (?:say|mention|talk about)|does (?:it|this page) (?:say|mention)|command f|control f) (?:the words? |the phrase |where it (?:says|mentions) )?(?P<q>.+?)(?: (?:on|in) (?:this|the|that) (?:page|article|post|web ?page|website|site))", text)
    match = match or full(r"search (?:this|the) (?:page|article|web ?page|post|story|thread|document|doc|list) for (?P<q>.+)", text) or full(r"(?:find|highlight|look for|locate) (?:the |every )?(?:word|phrase|text) (?!(?:in|for|that|which|with|whose|to|from|of|and|or|is|on|you|i|he|she|they|we)\b)(?P<q>.+?)(?: (?:on|in) (?:here|this|the) .*)?", text) or FRONT["page"] and full(
        rf"where does (?:it|this(?: {PAGE})?|the {PAGE}) (?:say|mention|talk about) (?P<q>(?:[\w'&.%$\-]+ ?){{1,3}})|does (?:it|this(?: {PAGE})?|the {PAGE}) (?:say|mention) (?:anything about )?(?P<q2>[\w'&.%$\-]+(?: [\w'&.%$\-]+)?)(?: anywhere)?", text)
    if match and "q2" in match.groupdict() and match["q2"]:
        return "find", match["q2"]
    if match and len(match["q"].split()) <= 7 and not re.search(r"\band (?:then )?(?:make|bold|highlight|delete|remove|replace|change|copy|read|go|tell|click|fix|underline)\b", match["q"], re.I) and not re.search(r"\b(?:first|second|third|link|video|error|bug|typo|way|button)\b|^the (?:\w+est|most|least|last|number|main|best|total|average)\b", match["q"], re.I):
        return "find", match["q"]
    return None


def keys(text):
    """Copy, paste and friends. Only when you're in an app where that makes sense, never aimed at Claude's chat."""
    if not FRONT["app"] or CLAUDE_APP.search(FRONT["app"]):
        return None
    if "google.com/maps" in FRONT["page"] and full(rf"save(?: (?:{IT}|{THE}(?:place|spot|location|one|restaurant|address|page)))?(?: (?:for later|to my (?:list|places|saved places|favorites)))?", text):
        return "press", ("save", "button")  # your places on the map, and not the web page
    simple = {
        "copy": rf"copy(?: (?:{IT}|{THE}(?:text|selection)|all of (?:it|this|that)))?", "cut": rf"cut(?: (?:{IT}|{THE}(?:text|selection)))?", "paste": rf"paste(?: (?:{IT}|here|{IT} (?:here|in|there)|{THE}text))?",
        "undo": rf"undo(?: (?:{IT}|the last (?:thing|one|change|step)))?|take (?:that|it) back|(?:(?:press|hit|do(?: a)?) )?(?:command|cmd|control|ctrl)[ \-]?z", "redo": rf"redo(?: (?:{IT}|the last (?:thing|one)))?|undo the undo|(?:(?:press|hit|do(?: a)?) )?(?:(?:command|cmd|control|ctrl) shift|shift (?:command|cmd|control|ctrl)) z", "select all": rf"(?:select|highlight) (?:all|everything|all of (?:it|this)|{THE}(?:whole|entire) (?:thing|page)|all (?:the |of the )?text)",
        "save": rf"save(?: (?:{IT}|{THE}(?:file|document|doc|page)))?|(?:hit|press) save", "enter": r"(?:press|hit|push|tap|click)(?: on)? (?:the )?(?:enter|return)(?: (?:key|button))?|enter key", "escape": r"(?:press|hit|push|tap) (?:the )?(?:escape|esc)(?: key)?|escape key|escape",
        "tab": r"(?:press|hit|push|tap) (?:the )?tab(?: key)?|tab key", "space": r"(?:press|hit|push|tap) (?:the )?space(?: ?bar)?", "new line": r"new line|next line|(?:press|hit|add|start) (?:a )?(?:new|next) line", "new paragraph": r"new paragraph|next paragraph",
        "print": rf"print(?: (?:{IT}|{THE}{PAGE}|{THE}(?:file|email)))?(?: out)?",
        "down": r"(?:press|hit|arrow) down(?: arrow)?|down arrow", "up": r"(?:press|hit|arrow) up(?: arrow)?|up arrow", "bold": rf"(?:make (?:{IT}|{THE}(?:text|selection)) )?bold(?: (?:{IT}|{THE}(?:text|selection)))?", "delete word": r"(?:delete|erase|backspace) (?:the |that )?(?:last )?word",
    }
    for name, pattern in simple.items():
        if full(pattern, text) and not (name == "bold" and re.search(r"safari|chrome", FRONT["app"], re.I) and "docs.google" not in FRONT["page"]):
            return "key", name
    return None


STOP_TYPING = r"(?:(?:stop|stopped|end|and|in|top|turn off|exit|quit|leave|disable|finish|done)[\s\-]*(?:the )?|in|top)(?:dictation|dictating|typing|taking dictation|with dictation)(?: mode)?|dictation(?: mode)? off"  # "end dictation" often comes out as "and dictation"


def typing(text):
    if full(STOP_TYPING, text):
        return "dictation", False
    if full(r"(?:start|begin|turn on|enable|switch to|go (?:in)?to|enter|use) (?:dictation|dictating|typing)(?: mode)?|dictation(?: mode)?(?: on)?|(?:type|write)(?: out| down)? (?:everything|whatever|what) i(?:'m| am)? say(?:ing)?|take dictation", text):
        return "dictation", True
    match = re.match(r"^type(?: (?:in|out|down))?(?: (?:the words?|this(?! (?:is|was|isn't|wasn't|looks?|sounds?|feels|seems|works|will|would|could|should|might|may|can|can't|won't|has|had|does|doesn't|did|didn't|means|needs|one|week|weekend|month|year|morning|afternoon|evening|time|happens?|happened|goes|went|makes|made|says|said|helps)\b)))?[\s:,]+(?P<t>\S.*)$|^(?:write|put|insert|enter)[\s:,]+(?P<h>\S.*?)[\s,]+(?:here|right here|at the cursor|in (?:this|the) (?:box|field|text box))[.!?]?$", text, re.I)
    if not match:
        return None
    words = match["t"] or match["h"]
    mine = full(r"my (?:(?P<email>e-?mail(?: address)?)|(?P<phone>(?:phone|cell|cell ?phone|mobile)?(?: ?number)?(?<!my ))|(?P<address>(?:home |mailing |street )?address)|(?P<name>(?:full )?name))(?: (?:here|in|please|for me))*", words)
    if mine:
        return "type mine", next(name for name, found in mine.groupdict().items() if found)
    if re.match(r"what (?:i|we|you)\b", words, re.I) and match["h"]:  # "put what I copied here" is a paste
        return None
    if re.match(r"(?:(?:the|my|your|our|his|her) [\w' ]{1,24}? (?:is|are|was|were|isn't|works|has|will)\b|check (?:your|my|the)\b)", words, re.I) and match["t"]:
        return "type", words  # "type the code is 4521": it says something, so it isn't a code for Claude to write
    if re.match(r"(?:in|into|to|on|onto|at|code|something|anything)\b", words, re.I) or re.search(r"\b(?:claude|the chat|chat ?box|search (?:bar|box|field)|address bar|url bar)\b", words, re.I) or re.match(r"(?:me |up )?(?:an?|the|some) (?:[\w'\-]+ ){0,3}(?:e-?mails?|letters?|lists?|essays?|reports?|summar(?:y|ies)|paragraphs?|sentences?|messages?|stor(?:y|ies)|poems?|tables?|code|scripts?|responses?|repl(?:y|ies)|words?|phrases?|notes?|documents?|memo)\b", words, re.I) or re.fullmatch(r"(?:it|that|this|them|these|those|up)(?: (?:all|up|out|in|down|again|here|there|for me|over|neatly|properly))*", words, re.I) or re.match(r"(?:of|the following|[a-d]|one|two|1|2|error|safe|safety|hints?|annotations?|system|check\w*)\b", words, re.I):
        return None
    return "type", words


def windows(text, apps):
    """apps(name) turns "chrome" into "Google Chrome", or None if you don't have it."""
    known = apps

    def apps(name):
        return "Safari" if full(r"(?:the |my )?(?:web |internet )?browser", name) else known(name)

    if full(r"(?:quit|exit|close|close out(?: of)?|get out of|leave|shut) (?:this|the|that) (?:app|application|program)(?: down)?", text) and FRONT["app"] and not CLAUDE_APP.search(FRONT["app"]):
        return "quit", ""
    if full(r"force[- ]?(?:quit|close)(?: (?:it|this|that|[\w .&'\-]{2,30}?))?|(?:open|show me|bring up|pull up) (?:the )?force[- ]?quit(?: (?:menu|window|applications?|box))*", text) and " and " not in text.lower():
        return "key", "force quit"  # the Mac's own list of apps, because one that's frozen won't quit when it's asked nicely
    each = full(rf"(?P<v>quit|exit|force quit|close out(?: of)?|shut down|close down|close|hide|minimi[sz]e) (?P<a>[\w .&',\-]+? and [\w .&'\-]+?)(?: apps)?", text)
    names = [apps(re.sub(rf"^{THE}", "", name.strip(), flags=re.I)) for name in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", each["a"], flags=re.I)] if each else []
    if len(names) > 1 and all(names) and len(set(names)) == len(names):  # "quit Spotify and Notes"
        how = each["v"].lower()
        return "steps", [("hide", name) if how == "hide" else ("window", ("minimize", name)) if how.startswith("mini") else ("close app" if how == "close" else "quit", name) for name in names]
    if each and re.match(r"(?:quit|exit|force|shut)", text, re.I):
        return None  # never just one of the two
    match = full(rf"(?:quit|quick|exit|(?:force|for|or|four|forced?) quit|kill|close out(?: of)?|get out of|get rid of|shut down|close down|turn off|shut off|end|stop running|close)(?: out of)? {THE}(?P<a>[\w .&'\-]+?)(?: {WINDOW})?", text)
    if match and not re.search(r"\b(?:tabs?|windows?|pages?|computer|mac|laptop|chart|popup|pop up|timer)\b", match["a"], re.I) and (re.match(r"(?:quit|quick|exit|close)\b(?! (?:out|down))", text, re.I) or not re.search(r"\b(?:the|my|this|that|these|those|all|old|some) (?:music|podcasts?|tv|phone|home|news|clock|weather|books?|photos?|messages?|calendar|notes?|reminders?|contacts?|maps?|numbers?|pages?|passwords?|stocks?|shortcuts?|preview|tips?)$", text, re.I)):
        name = apps(match["a"])
        if name and not re.match(r"close\b(?! out)", text, re.I):
            return "quit", name
        if name and re.match(r"close\b", text, re.I):
            return "close app", name
    if full(r"(?:hide|minimi[sz]e|clear|close) (?:everything|all (?:of )?(?:the |my )?(?:open )?windows|all my apps)|(?:show|go to|take me to|let me see|see|get to)(?: me)? (?:the |my )?desktop|clear (?:the|my) screen", text):
        return "desktop", None
    if full(r"(?:bring|put|get) (?:everything|all of (?:it|them)|(?:all )?(?:my|the) (?:windows|apps|stuff))(?: (?:right )?back)(?: up)?|(?:bring|put) back (?:everything|(?:all )?(?:my|the) (?:windows|apps|stuff))|(?:unhide|un-hide|show) (?:everything|all of (?:it|them)|(?:all )?(?:my|the) (?:windows|apps))(?: again)|(?:unhide|un-hide) (?:everything|all of (?:it|them)|(?:all )?(?:my|the) (?:windows|apps)|it|that|this)|show me (?:my|the) (?:windows|apps) again|(?:un-?minimi[sz]e|un minimi[sz]e)(?: (?:it|that|this|(?:the|that|this|my) window))?|(?:bring|get|put) (?:the|that|my) window back(?: up)?|bring back (?:the|that) window", text):
        return "bring back", None
    if full(r"(?:put|move|set|get) (?:this|the|my|that) windows? back(?: to)? (?:where|how|the way) (?:it|they) (?:was|were)(?: before)?|put (?:this|the|my|that) window back (?:to|in) (?:its|the) (?:old|original|normal|last) (?:size|place|spot|position)", text):
        return "window", ("back", None)
    match = full(rf"(?:hide|minimi[sz]e|clear|put away) (?:every ?thing|every (?:app|window)|all(?: of)?(?: (?:the|my))?(?: other)? (?:windows|apps)|all the others?)(?: else)?,? (?:except|but|besides|other than|apart from)(?: for)? {THE}(?P<a>[\w .&'\-]+?)(?: {WINDOW})?", text)
    if match and (match["a"].lower() in ("this", "this one", "window", "app", "it") or apps(match["a"])):
        only = apps(match["a"]) if match["a"].lower() not in ("this", "this one", "window", "app", "it") else None
        return ("steps", [("app", only), ("key", "hide others")]) if only else ("key", "hide others")
    match = full(rf"hide {THE}(?P<a>[\w .&'\-]+?)(?: {WINDOW})?", text)
    if match and (match["a"].lower() in ("it", "this", "that", "window", "app") or apps(match["a"])):
        return "hide", apps(match["a"]) if match["a"].lower() not in ("it", "this", "that", "window", "app") else None
    match = full(rf"(?:minimi[sz]e)(?: (?:{IT}|{THE}(?P<a>[\w .&'\-]+?)))?(?: {WINDOW})?", text)
    if match and (not match["a"] or match["a"].lower() in ("window", "app", "it") or apps(match["a"])):
        return "window", ("minimize", apps(match["a"]) if match["a"] and match["a"].lower() not in ("window", "app", "it") else None)
    if full(r"(?:stop|cancel|quit) (?:the )?loading(?: (?:this|the|that))?(?: (?:page|site|website|tab))?|stop (?:the|this) (?:page|site|website) (?:from )?loading", text):
        return "browser", "stop"
    if full(r"(?:show|hide|open|close|toggle|turn on|turn off|bring back|get rid of|let me see)(?: me)? (?:the |my )?(?:bookmarks?|favou?rites?) (?:bar|toolbar)", text):
        return "browser", "favorites bar"
    if full(r"(?:center|centre) (?:this|the|my|it)(?: window| app)?|(?:put|move) (?:this|the|my) (?:window|app) (?:in|to) the (?:middle|center|centre)(?: of (?:the|my) screen)?", text):
        return "window", ("center", None)
    if full(r"(?:(?:do|make|give me|start|set up|go to|go into) (?:a )?|(?:put (?:it|this|these|them) in )?)?split[- ]?screen(?: mode| view)?|split (?:the|my) screen(?: in (?:half|two))?|(?:put (?:them|these|those|my (?:last )?two windows) )side by side", text):
        return "side by side", ("", "")
    if full(r"(?:move|put|pull|pop|open|break|drag|take|tear) (?:this|the|my|that) (?:tab|page) (?:out )?(?:in|into|to|out into|out to) (?:its own|a new|a separate|another|its own separate|a different) window|(?:pop|break|pull|tear) (?:this|the|that) (?:tab|page) out(?: of (?:the|this) window)?", text):
        return "menu", ("Window", "Move Tab to New Window")
    if full(r"(?:make|create|start|add|open)(?: me)? (?:a |another )?(?:new )?(?:empty )?tab group", text):
        return "menu", ("File", "New Empty Tab Group")
    if full(r"(?:show|open|let me see|see)(?: me)? (?:all (?:of )?(?:the |my )?(?:open )?(?:windows|apps)|mission control|everything (?:that's |i have )?open)|mission control", text):
        return "mission control", None
    half = r"(?:half|side|hand side|part)?(?: of (?:the|my) screen)?"
    both = full(
        rf"split (?:the |my )?screen (?:with |between |for )?{THE}(?P<a>[\w .&'\-]+?) (?:and|with) {THE}(?P<b>[\w .&'\-]+?)|(?:put|open|show|get|have|set)(?: me)? {THE}(?P<e>[\w .&'\-]+?) and {THE}(?P<f>[\w .&'\-]+?) (?:next to each other|in split screen|split screen)|(?:tile|split) {THE}(?P<g>[\w .&'\-]+?) and {THE}(?P<h>[\w .&'\-]+?)", text) or full(rf"(?:(?:put|show|open|have|set up|place|get)(?: me)? )?{THE}(?P<a>[\w .&'\-]+?) (?:on the left(?: {half})?,? (?:and|with) {THE}(?P<b>[\w .&'\-]+?) on the right(?: {half})?|(?:and|next to|beside|with|alongside) {THE}(?P<c>[\w .&'\-]+?) side by side|next to {THE}(?P<d>[\w .&'\-]+?))", text)  # the words "next to each other" come before "next to Notes"
    beside = full(rf"(?:put|show|have|get|set|place|move)(?: (?:this|it))?(?: window)? (?:side by side|next to|beside|alongside|split screen)(?: (?:with|to|of))? {THE}(?P<a>[\w .&'\-]+?)", text)
    if not beside:  # "split the screen with Notes", "put Notes next to this"
        beside = full(rf"(?:do (?:a )?)?split (?:the |my )?screen (?:this )?(?:with|and) {THE}(?P<a>(?:(?! and | with )[\w .&'\-])+?)", text) or full(rf"(?:put|show|have|get|open|pull up|set)(?: me)? {THE}(?P<a>[\w .&'\-]+?)(?: up)? (?:next to|beside|alongside) (?:this|it|that|this window|what i'm (?:on|looking at|doing|working on)|my (?:window|browser))", text)
    if beside and apps(beside["a"]) and not re.search(r"\b(?:put|move) (?:next to|beside)", text, re.I):
        return "side by side", ("", apps(beside["a"]))  # "put this side by side with Notes"
    if both:
        names = [apps(n) for n in (both["a"] if "a" in both.groupdict() and both["a"] else both.groupdict().get("e") or both.groupdict().get("g"), next((both.groupdict().get(k) for k in "bcdfh" if both.groupdict().get(k)), None)) if n]
        if len(names) == 2 and all(names) and names[0] != names[1]:
            return "side by side", tuple(names)
    match = full(rf"(?:put|move|snap|place|send|throw|slide|push|stick|get|make)(?: (?:{IT}|{THE}(?P<a>[\w .&'\-]+?)))?(?: {WINDOW})?(?: over)?(?: (?:on|to|onto|in|into|take up|fill))?(?: the)? (?P<w>left|right|top|bottom|center|middle)(?: {half})?", text)
    if match and (match["a"] or re.search(r"\b(?:window|it|this|that|half|side|screen|app)\b", text, re.I)) and (not match["a"] or match["a"].lower() == "window" or apps(match["a"])):
        return "window", ({"middle": "center"}.get(match["w"].lower(), match["w"].lower()), apps(match["a"]) if match["a"] and match["a"].lower() != "window" else None)
    match = full(rf"(?:put|move|snap|place|send|throw|slide|push|stick|get|make|tuck)(?: (?:{IT}|{THE}(?P<a>[\w .&'\-]+?)))?(?: {WINDOW})?(?: (?:over|up|down|back))?(?: (?:on|to|onto|in|into))?(?: the)? (?P<v>top|upper|bottom|lower)[\s\-]*(?P<w>left|right)(?: (?:corner|quarter|side))?(?: of (?:the|my) screen)?", text)
    if match and (not match["a"] or match["a"].lower() == "window" or apps(match["a"])):
        return "window", (("top" if match["v"].lower() in ("top", "upper") else "bottom") + " " + match["w"].lower(), apps(match["a"]) if match["a"] and match["a"].lower() != "window" else None)
    if full(rf"(?:put|move|snap|stick|tuck|throw|send|slide)(?: (?:{IT}|{THE}window))(?: (?:over|down|up))? (?:in|into|to|on) (?:the|a) corner(?: of (?:the|my) screen)?", text):
        return "window", ("bottom right", None)
    match = full(rf"(?:make|put|get|turn|open|pull up) {THE}(?P<a>[\w .&'\-]+?)(?: {WINDOW})?(?: (?:go|to be|be))?(?: (?:in|into|to|on|as))? full[\s\-]?screen(?: mode)?|full[\s\-]?screen {THE}(?P<b>[\w .&'\-]+?)(?: {WINDOW})?|make {THE}(?P<c>[\w .&'\-]+?)(?: {WINDOW})? (?:(?:{LITTLE}|{LOTS}) )?(?P<how>bigger|larger|smaller)", text)
    name = match and (match["a"] or match["b"] or match["c"])
    if name and name.lower() not in ("window", "it", "this", "that", "video", "player", "text", "font", "chart") and apps(name):  # "make Safari full screen"
        return "window", ("smaller" if (match["how"] or "").lower() == "smaller" else "maximize", apps(name))
    match = full(rf"make (?:this|the|my) {WINDOW} (?:(?:{LITTLE}|{LOTS}) )?(?P<b>smaller|narrower|shorter)|(?:shrink|resize) (?:this|the|my) {WINDOW}(?: down)?(?: (?:{LITTLE}|{LOTS}))?", text)
    if match:
        return "window", ("smaller", None)
    match = full(rf"(?:maximi[sz]e|enlarge)(?: (?:{IT}|{THE}(?P<a>[\w .&'\-]+?)))?(?: {WINDOW})?|make (?:{THE}(?P<b>[\w .&'\-]+?)|{IT})(?: {WINDOW})? (?:fill|take up|cover) (?:the|my) (?:whole |entire )?screen|make (?:this|the) window (?:bigger|full ?size|as big as possible)", text)
    if match:
        name = match["a"] or match["b"]
        if re.search(r"youtube\.com/(?:watch|live)|netflix\.com/watch|vimeo|twitch", FRONT["page"]) and (not name or name.lower() in ("it", "this", "that", "video")) and re.match(r"make\b.*\bscreen", text, re.I):
            return "video", ("full screen", True)
        if not name or name.lower() in ("window", "it", "this", "that") or apps(name):
            return "window", ("maximize", apps(name) if name and name.lower() not in ("window", "it", "this", "that") else None)
    match = full(rf"(?:paste|put|drop) {IT}? ?(?:in|into|to|onto|over to)(?: a new note in)? {THE}(?P<a>[\w .&'\-]+?)(?: {WINDOW})?", text)
    if match and re.match(r"paste", text, re.I) and apps(match["a"]):
        return "paste into", apps(match["a"])
    if full(r"(?:switch|change|flip|swap|toggle)(?: between)?(?: the| my)? (?:apps?|applications?|programs?)|(?:go |switch |flip )?(?:back )?to (?:the |my )?(?:last|previous|other) (?:app|program|application)|(?:last|previous) app", text):
        return "last app", None
    return None


def system(text):
    if full(r"lock (?:the |my |this )?(?:screen|computer|mac|laptop|macbook|it)|lock (?:it )?up", text):
        return "system", "lock"
    if full(r"(?:put|send) (?:the |my |this )?(?:computer|mac|laptop|macbook) to sleep|(?:sleep|hibernate) (?:the |my |this )?(?:computer|mac|laptop|macbook)|(?:make|let) (?:the |my |this )?(?:computer|mac|laptop|macbook) (?:go to )?sleep", text) or full(r"(?:go (?:in)?to )?sleep mode|put it to sleep", text) and not CLAUDE_APP.search(FRONT["app"]):
        return "system", "sleep"
    if full(r"(?:turn off|sleep|put to sleep|shut off|black out) (?:the |my )?(?:screen|display|monitor)|(?:put|turn) (?:the |my )?(?:screen|display|monitor) (?:to sleep|off)", text):
        return "system", "screen off"
    if full(r"(?:(?:turn on|switch to|go (?:in)?to|enable|use|put on|activate|make it) )?(?:dark|night) mode(?: on)?|turn (?:the )?dark mode on|make (?:everything|it|the screen|my mac) dark", text):
        return "system", "dark on"
    if full(r"(?:turn off|switch off|disable|exit|leave|get out of) (?:the )?(?:dark|night) mode|(?:turn |switch )?(?:the )?(?:dark|night) mode off|(?:(?:turn on|switch (?:back )?to|go (?:back )?to|enable|use) )?(?:light|day) mode(?: on)?|make (?:everything|it|the screen|my mac) light", text):
        return "system", "dark off"
    looks = full(r"(?:make|turn|switch|put|set|change|flip|get|throw|bring)(?: (?:back|over))? (?:it|this|that|everything|(?:the |my |this )?(?:whole )?(?:screen|display|mac|macbook|computer|laptop|system|page|background|site|website|browser|safari))(?: (?:back|over))?(?: (?:to|in|into|on))?(?: the)? (?P<w>dark|night|black|light|day|white|bright)(?P<m> mode| theme| colou?rs)?(?: (?:on|again|please|now|for me))*", text) or full(r"(?:give me|i want|i'd like|i need|can (?:i|we) (?:get|have|do|use)|let's (?:go|do|use|try)|go(?: (?:in|back))?(?: to)?|try|do|use|switch (?:over |back )?to|back to|show me|put on|turn on)(?: (?:the|a|some))? (?P<w>dark|night|light|day)(?P<m> mode| theme)?(?: (?:on|again|please|now|for me|back))*", text)
    if looks and (looks["m"] or looks["w"].lower() in ("dark", "light") and not re.match(r"(?:give|i |show|use|do|try|can)", text, re.I)):
        return "system", "dark on" if looks["w"].lower() in ("dark", "night", "black") else "dark off"
    gone = full(r"(?:(?:please |just )*(?:turn|switch|shut) off|disable|exit|leave|kill|quit|stop(?: using)?|end|undo|lose|get (?:me |it |this |my mac |everything )?(?:out|rid) of|take (?:me |it |this |my mac |everything )?(?:out of|off(?: of)?)|no more|enough (?:of |with )?|i (?:don't|do not) (?:want|like|need)|i hate)(?: (?:the|this|that))? (?P<w>dark|night|light|day) (?:mode|theme)(?: (?:anymore|please|now|on|for me))*|(?:turn |switch |shut )?(?:the )?(?P<w2>dark|night|light|day) (?:mode|theme) (?:off|away)(?: (?:please|now|for me))*", text)
    if gone:
        return "system", "dark off" if (gone["w"] or gone["w2"]).lower() in ("dark", "night") else "dark on"
    move, glow = "(?:set|turn|put|change|bring|get|make|crank|lower|raise|drop|increase|decrease|reduce|dim|take|move)", r"(?:the |my |this )?(?:(?:screen|display|monitor)(?:'s)? )?brightness"
    level = full(rf"(?:{move} )?{glow}(?:(?: back)?(?: (?:up|down))? (?:to|at)(?: about| around)?)? (?P<n>{NUMBER})(?: ?(?:percent|%))?|{move} (?:the |my |this )?(?:screen|display|monitor)(?: (?:up|down))? (?:to|at) (?P<n2>{NUMBER}) ?(?:percent|%)(?: brightness)?|(?:{move} )?{glow}(?: (?:up|down))? (?:to|at)(?: the)? (?P<w>half|full|max(?:imum)?|highest|lowest|min(?:imum)?)|(?:{move} it (?:to|at) |go )?(?P<w2>half|full|max(?:imum)?|min(?:imum)?) brightness", text)
    if level:
        word = (level["w"] or level["w2"] or "").lower()
        percent = number(level["n"] or level["n2"]) if not word else 50 if word == "half" else 100 if word in ("full", "max", "maximum", "highest") else 6
        if percent is not None and percent <= 100:
            return "brightness to", int(percent)
    glare = full(r"(?:(?:the |my |this )?(?:screen|display|monitor)(?:'s| is|s)?|(?:it|this|that)(?:'s| is)) (?:(?:way|a (?:little|bit)|much|really|so|super|very|pretty|kind of|kinda|just|still) )*(?:too |so |hurting my eyes it's so )?(?P<d>bright|dark|dim)(?P<h> on (?:here|this (?:screen|thing|computer|laptop))| in here| for me| (?:right )?now| tonight)*", text)
    if glare and (re.search(r"\b(?:screen|display|monitor)", text, re.I) or glare["h"] and " on " in glare["h"] + " "):
        return "brightness", -3 if glare["d"].lower() == "bright" else 3
    match = full(rf"(?:turn|bring|crank|put) (?:{THE}(?:brightness|screen|display) (?P<a>up|down)|(?P<b>up|down) {THE}(?:brightness|screen|display))(?: (?:{LITTLE}|{LOTS}|more|brightness))*|(?:{THE})?brightness (?P<c>up|down)(?: (?:{LITTLE}|{LOTS}|more))*|(?:make|get) {THE}(?:screen|display) (?:(?:{LITTLE}|{LOTS}) )?(?P<d>brighter|dimmer|darker)|(?P<e>raise|increase|lower|decrease|reduce|dim) {THE}(?:brightness|screen|display)(?: down)?(?: (?:{LITTLE}|{LOTS}|more|some))*|(?P<g>dim) (?:{IT}|{THE}(?:screen|display|lights?)) down(?: (?:{LITTLE}|{LOTS}|more|some))*|(?:(?:{LITTLE}|{LOTS}) )?(?P<f>brighter|dimmer)", text)
    if match:
        up = next(v.lower() for v in match.groupdict().values() if v) in ("up", "brighter", "raise", "increase")
        return "brightness", (6 if size_of(text) == "lot" else 1 if size_of(text) == "little" else 3) * (1 if up else -1)
    if full(r"(?:shut|power|turn) (?:down|off) (?:the |my |this )?(?:computer|mac|laptop|macbook)|(?:shut|power|turn) (?:the |my |this )?(?:computer|mac|laptop|macbook) (?:down|off)|(?:restart|reboot) (?:the |my |this )?(?:computer|mac|laptop|macbook)|log (?:me )?out(?: of (?:my|the) (?:computer|mac))?|empty (?:the |my )?trash(?: can)?|(?:delete|erase|wipe) (?:all|everything|all (?:of )?my (?:files|photos|documents|emails))(?: (?:on|from|in) (?:my|the) (?:desktop|computer|mac|laptop|downloads?|documents?|files?|folder))?", text):
        return "refuse", "That one can lose work or files, so it's yours to do by hand."
    return None


# ---------------------------------------------------------------- staying awake

A_MAC = r"(?:(?:the |my |this )?(?:mac(?:book)?(?: air| pro)?|computer|laptop|machine|screen|display|monitor))"
DOZES = r"(?:(?:go(?:es|ing)? (?:back )?to |fall(?:s|ing)? a?|go(?:es|ing)? in(?:to|) )?sleep(?:s|ing)?(?: mode)?|asleep|doz(?:e|es|ing)(?: off)?|nod(?:s|ding)? off|tim(?:e|es|ing) out|turn(?:s|ing)? (?:itself )?off|shut(?:s|ting)? (?:itself )?(?:off|down)|power(?:s|ing)? (?:itself )?(?:off|down)|go(?:es|ing)? (?:dark|black|off|idle)|dim(?:s|ming)?|lock(?:s|ing)?(?: itself)?)"
THIS_THING = r"(?:it|this|this thing|everything)"  # "keep it on" could be about anything, but "keep it awake" can't
STAYS = r"(?:up and running|awake|on|up|running)"
PLEASE = r"(?:(?:can|could|will|would) (?:you )?(?:please )?|please |just |go ahead and |i need you to |i want you to |now )*"
STAY_AWAKE = [re.compile(ask, re.I) for ask in (
    rf"{PLEASE}(?:keep|leave) (?:{A_MAC} (?:{STAYS}|from (?:ever )?{DOZES})|{THIS_THING} (?:awake|from (?:ever )?{DOZES}))",
    rf"{PLEASE}(?:don't|do not|never)(?: ever)? (?:let|allow) (?:{A_MAC}|{THIS_THING}) (?:to )?(?:ever )?{DOZES}",
    rf"{PLEASE}(?:don't|do not|never|stop|quit)(?: ever)? (?:dim|lock|turn(?:ing)? off|dimming|locking|sleeping) {A_MAC}",
    rf"{A_MAC} (?:(?:always |just )?keeps (?:on )?|won't stop |is always |will not stop ){DOZES}(?:[\s,.]+(?:on me|and |can you |please |just |make it stop|it's annoying|(?:and )?(?:it's|i'm) .{{2,40}}|fix (?:it|that)|stop (?:it|that)|i (?:don't|do not) (?:want|like) (?:it|that).*|how annoying))*",
    rf"{PLEASE}(?:make it so|set it up so|set it so|fix it so)(?: that)? {A_MAC} (?:never|doesn't|does not|won't)(?: ever)? {DOZES}|{PLEASE}let {A_MAC} (?:run|keep running|keep going)",
    rf"{PLEASE}(?:stop|prevent|keep) (?:{A_MAC}|it) from (?:ever )?{DOZES}",
    rf"{PLEASE}(?:make sure|be sure|see to it|ensure)(?: that)? (?:(?:{A_MAC}|{THIS_THING}) (?:doesn't|does not|won't|will not|never|can't)(?: ever)? {DOZES}|{A_MAC} (?:stays?|remains?|keeps?) {STAYS}|{THIS_THING} (?:stays?|remains?|keeps?) awake)",
    rf"{PLEASE}(?:have|let|make) (?:{A_MAC} (?:stay|remain) {STAYS}|{THIS_THING} (?:stay|remain) awake)",
    r"(?:stay|remain|keep yourself) awake|(?:don't|do not|never) (?:go to sleep|fall asleep|sleep|doze off|nod off)(?: on me)?",
    rf"{PLEASE}(?:(?:start|turn on|run|use|do|launch|activate|enable|give me) )?(?:the )?(?:caffein(?:ate|ated|ating|e mode)(?: (?:command|mode))?(?: (?:{A_MAC}|{THIS_THING}|on))?|caffeine (?:{A_MAC}|{THIS_THING}))",
    rf"i (?:don't|do not) (?:want|need) (?:{A_MAC}|{THIS_THING}) (?:to )?(?:be )?{DOZES}",
    rf"i (?:want|need|would like)(?: you to (?:keep|leave))? (?:(?:{A_MAC}|this thing) (?:to (?:stay|remain|keep|be) )?{STAYS}|{THIS_THING} (?:to (?:stay|remain) )?awake)",
    rf"{A_MAC} (?:needs|has|ought) to (?:stay|remain) {STAYS}|{A_MAC} (?:can't|cannot|shouldn't|must not|better not) {DOZES}",
    rf"{PLEASE}(?:disable|turn off|switch off|shut off) (?:(?:the )?(?:auto|automatic)[\s\-]?)?(?:sleep(?:ing)?(?: mode)?|{A_MAC}(?:'s)? sleep(?:ing)?(?: mode)?)|no sleep(?:ing)?(?: mode)?",
)]
LET_SLEEP = [re.compile(ask, re.I) for ask in (  # always about ending it
    rf"{PLEASE}(?:(?:you|{A_MAC}|it) can |it's (?:ok|okay|fine) (?:to |if )?)?(?:now )?(?:let|allow) (?:{A_MAC}|it) (?:to )?{DOZES}(?: (?:again|now|normally|like normal|like it used to|like usual|as usual|like it normally does|whenever it wants(?: to)?|on its own|anymore))+",
    rf"{PLEASE}(?:you can )?(?:stop|quit|end|cancel) (?:keeping (?:{A_MAC}|it) (?:{STAYS}|from {DOZES})|caffeinat\w+|staying awake|(?:the )?(?:keep|stay)(?:ing)? awake)(?: now| anymore| please)?",
    rf"{PLEASE}(?:turn off|switch off|kill|disable|deactivate|undo|get rid of|end) (?:the )?(?:caffein\w+(?: mode)?|(?:keep|stay)(?:ing)? awake)|decaf(?:feinate)?",
    rf"(?:{A_MAC}|it) (?:can|may|is allowed to) (?:now )?{DOZES}(?: (?:now|again|if it wants(?: to)?|normally))+|(?:{A_MAC}|it) can {DOZES}",
    rf"(?:{A_MAC}|it) (?:doesn't|does not) (?:need|have) to (?:stay|be|remain) {STAYS}(?: anymore| any more| any longer| now)?",
    rf"{PLEASE}(?:don't|do not|you don't (?:need|have) to|no need to) keep (?:{A_MAC}|it) (?:{STAYS})(?: anymore| any more| any longer| now)?",
    rf"{PLEASE}(?:turn|switch) (?:the )?(?:auto(?:matic)? ?)?sleep(?: mode)? back on|{PLEASE}(?:go|switch|change|set it) back to (?:normal|regular|the usual|sleeping)(?: sleep(?:ing)?)?(?: (?:mode|settings?|normally|like normal))?|(?:re-?)?enable sleep(?: mode)?",
)]
STILL_AWAKE = [re.compile(ask, re.I) for ask in (
    rf"(?:is|are) (?:you )?(?:(?:{A_MAC}|it) )?(?:still )?(?:staying|being kept|keeping|kept) (?:(?:{A_MAC}|it) )?(?:{STAYS})(?: right now| still)?",
    rf"(?:will|is|does) (?:{A_MAC}|it) (?:still )?(?:going to |gonna |about to |set to )?(?:(?:ever )?{DOZES}|stay(?:ing)? {STAYS})(?: right now| soon| tonight| on its own| by itself)?",
    rf"how (?:long|much longer) (?:will|is|are you) (?:(?:{A_MAC}|it) )?(?:going to |gonna )?(?:stay(?:ing)?|be(?:ing)?|kept|keeping|be kept)(?: (?:{A_MAC}|it))? {STAYS}(?: for)?",
    r"is caffein\w+(?: mode)? (?:on|running|active|working|still (?:on|running))(?: right now)?",
)]
ABOUT = r"(?:(?:about|around|like|at least|maybe|roughly|the next|another|the|at) )*"
FOR_SO_LONG = rf"(?:for {ABOUT}(?P<t>{LENGTH})|(?:until|till|til|up to|through) {ABOUT}(?P<u>\S.{{0,40}}?))"
AT_THE_END = re.compile(rf"^(?P<rest>.+?)[\s,]+{FOR_SO_LONG}$", re.I)  # "keep my Mac awake for two hours"
AT_THE_FRONT = re.compile(rf"^{FOR_SO_LONG}[\s,]+(?P<rest>(?:please |can you |just )*(?:keep|leave|don't|do not|never|stop|prevent|make|stay|caffein|i|let|my)\b.*)$", re.I)
NO_END = re.compile(  # "overnight", "while this downloads": until you say so
    r"[\s,]+(?:(?:for|through|during|over) )?(?:overnight|all (?:night|day|morning|afternoon|evening|week|weekend)(?: long)?|tonight|today|the (?:(?:whole|entire|rest of the) )?(?:night|day|time|weekend|week)|now|a (?:little )?(?:while|bit|long time)|good|me|forever|indefinitely|always|at all times|please|okay|right now|no matter what|anymore"
    r"|(?:while|when(?:ever)?|as long as|so(?: that)?|because|cause|since|if|even (?:if|when|while)) \S.{1,80})$", re.I)


WHY = r"(?:because |cause |cuz |since |as |so |and )?(?:i'm|i am|i've|i have|i got|i gotta|i need|i'll|i want|it's|it has|there's|there is|we're|something's|something is|otherwise|going|heading|leaving|my \w+|the \w+|this)\b"
AND_WHY = [re.compile(rf"^(?P<c>(?:keep|leave|don't|do not|make sure|stop|never|caffein\w+)\b.+?)[\s,.]+{WHY}.{{2,80}}$", re.I), re.compile(rf"^{WHY}.{{2,80}}?[\s,.]+(?:so |and |just |but |please )*(?P<c>(?:keep|leave|don't|do not|make sure|stop|never|caffein\w+)\b.+)$", re.I)]


def staying_awake(text, whole_thing=True):
    """"Don't let my Mac go to sleep for two hours." -> ("awake", ("on", 7200)). None instead of a number means until you say so."""
    text = re.sub(r"^(?:decaffeinate|decaffeinated?|de caffeinate)\b", "decaffeinate", text.replace("’", "'"), flags=re.I)
    if any(ask.fullmatch(text) for ask in STILL_AWAKE):
        return "awake", "how long"
    if any(ask.fullmatch(text) for ask in LET_SLEEP) or AWAKE and full(rf"{PLEASE}(?:you can )?(?:let|allow) (?:{A_MAC}|it) (?:to )?{DOZES}|(?:you can |ok(?:ay)? )?(?:go to sleep|sleep)(?: now)?", text):
        return "awake", "off"
    whole = re.sub(rf"\b({NUMBER}|a couple|a few) more (?={UNIT})", r"\1 ", text, flags=re.I)
    whole = re.sub(r"\bthe (?:next|following|coming) (?=(?:half )?(?:hour|minute)\b)", "a ", whole, flags=re.I)
    if any(ask.fullmatch(whole) for ask in STAY_AWAKE):
        return "awake", ("on", None)
    for match in filter(None, (AT_THE_END.match(whole), AT_THE_FRONT.match(whole))):
        if any(ask.fullmatch(match["rest"]) for ask in STAY_AWAKE):
            length = seconds(match["t"]) if match["t"] else seconds_until(match["u"], datetime.now())
            return "awake", ("on", min(length, 7 * 24 * 3600) if length else None)  # "until I get back" has no end
    shorter = NO_END.sub("", whole)
    if shorter != whole and any(ask.fullmatch(shorter) for ask in STAY_AWAKE):
        return "awake", ("on", None)
    apart = whole_thing and len(whole.split()) <= 30 and next(filter(None, (split.match(whole) for split in AND_WHY)), None)  # "I'm going to work, keep my computer awake"
    found = staying_awake(apart["c"], False) if apart else None
    return found if found and found[1] != "how long" else None


def seconds_until(said, now):
    """"6 AM", "nine tomorrow morning", "midnight" -> how many seconds from now. None when it isn't a time."""
    found, rest = when_and_what(said)
    if not {"h", "named", "len"} & set(found):
        found, rest = when_and_what(f"at {said}")
    if rest or not {"h", "named", "len"} & set(found):
        return None
    if found.get("h") and not found.get("ap") and not {"day", "tom", "nw", "mon", "dt", "nd", "today"} & set(found):  # "until 2": the next 2 o'clock, day or night
        hour = HOURS.get(found["h"].lower()) or int(found["h"])
        minute = int(found.get("m") or 0) or {"fifteen": 15, "thirty": 30, "oh": 5}.get((found.get("w") or "").split(" ")[0].lower(), 45 if found.get("w") else 0)
        if hour > 23:
            return None
        coming = [now.replace(hour=h % 24, minute=minute, second=0, microsecond=0) + timedelta(days=day) for h in ({hour} if hour > 12 else {hour % 12, hour % 12 + 12}) for day in (0, 1)]
        when = min(one for one in coming if one > now)
    else:
        when = moment(found, now)
    return round((when - now).total_seconds()) if when and when > now else None


# ---------------------------------------------------------------- practice tests

QUIZ_PAGE = re.compile(r"quiz|practice|[/\-_.](?:tests?|exams?|questions?|assessments?|problems?)\b|test[\-_]?prep|exam[\-_]?prep|khanacademy|examfx|kaplan|achievable|freefellow|wayground|kahoot|blooket|studystack|varsitytutors", re.I)
LETTER = r"(?:(?:the )?(?:option|letter|answer|choice) )?(?P<l>[a-h]|ay|eh|bee|be|see|sea|dee|he|ee|ef|eff|gee|aitch)(?: as in \w+)?"
HEARD_LETTER = {"ay": "A", "eh": "A", "bee": "B", "be": "B", "see": "C", "sea": "C", "dee": "D", "he": "E", "ee": "E", "ef": "F", "eff": "F", "gee": "G", "aitch": "H"}
THE_QUESTION = rf"(?:question|number|problem)(?: number)? (?P<n>\d{{1,3}}|{'|'.join(word for word in SMALL_NUMBERS if word != 'zero')}(?:[\s\-](?:one|two|three|four|five|six|seven|eight|nine))?)"
UNSURE = r"(?:(?:um|uh|hmm|okay|ok|alright|so|well|oh|i think|i'm (?:gonna|going to) (?:say|go with|guess|pick)|i'll (?:say|go with|pick|take|guess|try)|let's (?:say|go with|try|do)|i (?:guess|say|pick|choose|believe|want)|it's gotta be|it has to be|it's probably|(?:probably|definitely|maybe|gotta be|must be|has to be)|the (?:right |correct |best )?answer(?: is|'s| has to be| must be| should be| would be)?|my (?:final )?answer(?: is|'s)?|it's|it is|that's|that would be|that'd be|it would be|it'd be|it should be|give me|final answer)[\s,.:]+)*"
PICK = r"(?:(?:pick|choose|select|mark|click(?: on)?|press|hit|tap|answer|go with|check|try|lock in|put(?: down)?|say|take)\s+)?"
SURE = r"(?:[\s,.]+(?:final answer|please|i think|i guess|i'm (?:pretty )?sure|maybe|probably|for (?:this|that) (?:one|question)|on (?:this|that) (?:one|question)))*"


def practice(text):
    """"I think it's B", "question 13, C", "next question", on a page with a practice test. -> ("quiz", ("choose", "B", None, False))"""
    if not QUIZ_PAGE.search(FRONT["page"]) or CLAUDE_APP.search(FRONT["app"]) or len(text.split()) > 16:
        return None
    text = re.sub(r"[.,]+(?=\s)", ",", text)

    def picked(match, again=False):
        said = match["l"].lower()
        return "quiz", ("choose", HEARD_LETTER.get(said, said.upper()), int(number(match["n"])) if "n" in match.groupdict() and match["n"] else None, again)

    match = full(rf"(?:(?:no|wait|oh|actually|sorry)[\s,]+)*(?:(?:change|switch|make) (?:it|that|my answer|the answer)(?: to)?|i (?:meant?|said)|(?:no|actually|wait)[\s,]+(?:it's )?)\s*{LETTER}{SURE}", text)
    if match:
        return picked(match, again=True)
    match = full(rf"{UNSURE}(?:for |on )?{THE_QUESTION}[\s,:]+(?:(?:is|and|the answer is|it's|gets|to|as|should be|would be)\s+)?{UNSURE}{PICK}{LETTER}{SURE}", text) or full(rf"{UNSURE}{PICK}{LETTER}(?:[\s,]+)(?:for|on) {THE_QUESTION}{SURE}", text)
    if match:
        return picked(match)
    match = full(rf"{UNSURE}{PICK}{LETTER}{SURE}", text)
    if match and (len(text.split()) == 1 or match["l"].lower() not in ("a", "he", "eh", "be", "see") or not full(r"(?:it's|that's|it is) (?:a|he)", text)):
        return picked(match)
    if full(r"(?:(?:go to|take me to|show me|scroll to|on to|move (?:on )?to|skip to|let's (?:do|see)|do) )?(?:the )?next (?:question|one|problem)(?: please)?|skip (?:it|this|that|this one|this question|that one)|(?:i )?(?:don't know|have no idea|no idea|pass)(?:[\s,]+(?:skip(?: it)?|next(?: question| one)?))|move on|keep it moving", text):
        return "quiz", ("go", "next")
    if full(r"(?:(?:go(?: back)? to|take me(?: back)? to|show me|scroll(?: back)? to|back to) )?(?:the )?(?:previous|last|prior) (?:question|one|problem)|go back a question|back a question", text):
        return "quiz", ("go", "previous")
    match = full(rf"(?:(?:go(?: back)? to|take me(?: back)? to|show me|scroll(?: back)? to|jump to|skip to|back to|find) )?{THE_QUESTION}", text)
    if match and not full(r"number \S+", text):
        return "quiz", ("go", int(number(match["n"])))
    match = full(rf"(?:can you |could you )?read(?: me)?(?: out)? {THE_QUESTION}(?: (?:out loud|aloud|to me|please))*", text)
    if match:
        return "quiz", ("read", int(number(match["n"])))
    match = full(r"(?:can you |could you )?(?:read|repeat|say)(?: me)?(?: out)? (?:(?:the |this |that )?(?P<w>next )?(?:question|one|problem)|(?:the |its )?(?:answers|choices|options)|it)(?: again| (?:out loud|aloud|to me|please))*|what(?:'s| is| are| was) (?:the (?P<w2>next )?question|the (?:choices|options|answers))(?: again)?", text)
    if match:
        return "quiz", ("read", "next") if match["w"] or match["w2"] else ("read",)
    return None


def screenshots(text):
    if full(r"(?:(?:take|grab|get|capture|snap|save|do|make)(?: me)?(?: a)? )?(?:screen ?shot|screen ?grab|picture|shot|snapshot|capture) (?:of )?(?:just |only )?(?:this|the|my|that) (?:window|app)(?: only| here)?(?:,? (?:and )?(?:save|put|drop)(?: it)? (?:to|on|onto|in) (?:my |the )?desktop| (?:to|on|onto) (?:my |the )?desktop| please| for me)*|(?:take|grab|get)(?: me)? a window (?:screen ?shot|screen ?grab|capture)(?: please)?", text):
        return "screenshot", "window"
    opened = full(r"(?P<a>(?:(?:can|could) you |please )*(?:(?:take|grab|get|snap)(?: me)?(?: a)? )?(?:screen ?shot|screen ?grab|picture of (?:my|the|this) screen).{0,30}?),? (?:and|then|and then) (?:then )?(?:open|show me|show|pull up|let me see|bring up)(?: up)? (?:it|that)(?: up)?(?: (?:for me|please))*", text)
    taken = opened and screenshots(opened["a"])
    if taken == ("screenshot", "file"):
        return "steps", [taken, ("newest", "screenshot")]
    if full(r"(?:(?:take|grab|get)(?: me)?(?: a)? )?screen ?shot(?: (?:this|that|it|of (?:this|that|it|my screen)))? and copy(?: (?:it|that|this))?(?: (?:to (?:the|my) clipboard|for me))?", text):
        return "screenshot", "clipboard"
    if full(r"(?:(?:take|grab|get|capture|snap|save|do|make)(?: me)?(?: a| another)? )?(?:screen ?shot|screen ?grab|screen capture|picture of (?:my|the|this) screen|snapshot of (?:my|the|this) screen)(?: (?:of|this|that|it|my|the|screen|page|everything|for me|please|and|save|put|drop|leave|to|on|onto|desktop|a))*", text) and not re.search(r"\b(?:send|claude|tell|explain|what)\b", text, re.I):
        return "screenshot", "clipboard" if re.search(r"\b(?:clipboard|copy)\b", text, re.I) else "file"
    if full(r"(?:take|grab|get)(?: me)?(?: a)? screen ?shot(?: of .{1,20})? (?:and copy it|to (?:the|my) clipboard)|copy (?:my|the|this) screen|copy a (?:new )?screen ?shot(?: of (?:this|my screen|the screen))?(?: to (?:the|my) clipboard)?", text):
        return "screenshot", "clipboard"
    return None


FILE = r"(?:file|document|doc|pdf|folder|spreadsheet|presentation|powerpoint|word doc|excel file|photo|picture|image|screenshot|video(?! ?games?\b))"


PLAIN_FOLDER = r"(?:open|show|go to|pull up|take me to|bring up|get to|find)(?: me)?(?: up)? (?:my |the )?(?:downloads?|documents?|desktop|pictures|photos|movies|music|applications|apps|home) folder"


def files(text):
    if FOUND["path"] and time.time() - FOUND["when"] < 90 and not FRONT["page"] and not CLAUDE_APP.search(FRONT["app"]):
        match = full(r"(?:please |now |ok(?:ay)? |and )*(?:(?P<o>open|pull|launch|bring)|(?P<s>show|reveal|find)(?: me)?)(?: up)? (?:it|that|this|that one|the file|that file)(?: (?:up|for me|please|now|in finder|again))*", text)
        if match:
            return "found again", "open" if match["o"] and not re.search(r"in finder", text, re.I) else "show"
    if full(r"copy (?:my |the |that )?(?:last|latest|newest|most recent) screen ?shot(?: (?:to (?:the|my) clipboard|for me|please|again))*", text):
        return "copy newest", "screenshot"
    if full(r"(?:make|create|start|add)(?: me)? (?:a |another )?(?:new )?folder(?: (?:here|in here|for me|please))*", text) and re.search(r"com\.apple\.(?:finder|notes)$|^(?:Finder|Notes)$", FRONT["app"], re.I):
        return "key", "new folder"
    match = full(r"(?:search|look (?:on|in|through|around)|check|go through) (?:my |the )?(?:mac|computer|laptop|files|documents|hard drive) for (?:a |an |the |my )?(?P<q>(?!(?:updates?|viruses|malware|errors?|space|storage)\b)\S.{1,50}?)(?: (?:for me|please))*", text)
    if match:
        return "file", (match["q"], "show")
    match = full(r"(?:open|pull up|bring up|get|find)(?: me)?(?: up)? (?:the |that )(?P<q>(?!(?:first|second|third|fourth|fifth|last|next|previous|other|same|top|bottom|whole|entire|final|original|latest|newest|recent|most recent)\b)(?:(?!(?:google|new|blank|empty|a|my|in|on|for)\b)[\w&'.\-]+ ){1,4}(?:spreadsheet|pdf|word doc(?:ument)?|excel(?: file| sheet)?|power ?point|slide deck|deck|slides|memo))(?: (?:for me|please|again|back up|up))*", text)
    if match:
        return "file", (match["q"], "open")
    if full(PLAIN_FOLDER, text):
        return None  # commands.py opens these by name
    there = full(rf"(?P<v>open|pull up|bring up|find|locate|show|get|where(?:'s| is))(?: me)?(?: up)? (?:the|that|my|a) {FILE} (?:(?:that's|that is) )?(?:on|in) (?:my |the )?(?:desktop|documents|downloads|computer|mac)(?: folder)? (?:called|named|titled) (?P<q>\S.{{0,60}}?)(?: (?:please|for me))*", text)
    if there:
        return "file", (there["q"], "open" if re.match(r"(?:open|pull|bring)", there["v"], re.I) else "show")
    match = full(r"where did i (?:save|saved|store|download) (?:my |the |that |those |it as )?(?P<q>(?!it\b|them\b|this\b).+?)(?: (?:file|document|doc))?", text)
    if match and len(match["q"].split()) <= 5:
        return "file", (match["q"], "show")
    if full(r"(?:open|show|pull up|find|get|bring up|see|let me see|where(?:'s| is))(?: me)?(?: up)? (?:the |that |my )?screen ?shot (?:from |i took )?(?:today|earlier|just now|a (?:minute|second) ago|from (?:today|earlier))", text):
        return "newest", "screenshot"
    just = r"(?: (?:that )?(?:(?:i|we) (?:just )?(?:took|downloaded|saved|made|grabbed|got)|you (?:just )?(?:took|grabbed))(?: (?:yesterday|today|earlier(?: today)?|last night|this (?:morning|afternoon|evening)|just now|a (?:minute|second|while|few minutes) ago))?)"
    few = full(rf"(?:open|show|pull up|find|get|bring up|see|let me see)(?: me)?(?: up)? {THE}(?:latest|last|most recent|newest) (?P<n>two|three|four|five|couple(?: of)?|few|[2-5]) (?P<k>screen ?shots|downloads|pdfs|pictures|photos){just}?", text)
    if few:  # "pull up my last three screenshots"
        many = {"couple": 2, "couple of": 2, "few": 3}.get(few["n"].lower()) or int(number(few["n"]) if not few["n"].isdigit() else few["n"])
        return "newest", f"{many} {re.sub(r' ', '', few['k'].lower())}"
    match = full(rf"(?:open|show|pull up|find|get|bring up|see|let me see|where(?:'s| is))(?: me)?(?: up)? {THE}(?:latest|last|most recent|newest) (?P<k>screen ?shot|download|{FILE}){just}?", text) or full(
        rf"(?:open|show|pull up|find|get|bring up|see|let me see|where(?:'s| is))(?: me)?(?: up)? (?:the |that |my )?(?P<k>screen ?shot|download|{FILE}){just}", text)
    if match:
        return "newest", re.sub(r"\s", "", match["k"].lower())
    match = full(rf"(?P<v>find|locate|where(?:'s| is| are| did i (?:put|save))|search (?:my (?:computer|mac|files|laptop) )?for|look for|show|open|pull up|get)(?: me)? {THE}(?:a )?{FILE}s? (?:called? |named? |titled? |that says |about |for |with )?(?P<q>.+?)(?: (?:on|in) my (?:computer|mac|laptop|files|documents|downloads|desktop))?", text)
    if not match:
        match = full(rf"(?P<v>find|locate|where(?:'s| is| are| did i (?:put|save))|search for|look for|open|pull up)(?: me)? {THE}(?P<q>.+?)(?: {FILE})? (?:on|in) my (?:computer|mac|laptop|files|documents|downloads|desktop)(?: folder)?", text)
    if not match:
        match = full(r"(?P<v>find|locate|where(?:'s| is| are| did i (?:put|save))|show me|open|pull up|get|bring up)(?: me)? my (?P<q>.+?) (?:files?|documents?|docs?|pdf|folder|spreadsheet|presentation|powerpoint|word doc|excel file)", text)
    if match and re.search(r"\b(?:photo|picture|image|video)s?\b", text[: match.start("q")], re.I) and not re.search(r"\b(?:called|named|titled)\b|\bon my (?:computer|mac|laptop)\b|\bin my\b", text, re.I):
        return None  # "find me a video about buffer ETFs" is a search
    if match and len(match["q"].split()) <= 8 and not re.search(r"\b(?:attached|you (?:made|sent|wrote|gave)|we (?:made|wrote)|and (?:tell|summarize|explain|send|email)|in the (?:repo|project|code)|of (?:a|the|my) (?:cat|dog))\b", match["q"], re.I) and not re.match(r"(?:of|from|to|in|on|and|or|that|which)\b", match["q"], re.I):
        return "file", (match["q"], "open" if re.match(r"(?:open|pull)", match["v"], re.I) else "show")
    return None


def spelled_right(words):
    """"By golf balls" -> "Buy golf balls", "the audit is too Friday" -> "due Friday": words that sound the same, in notes and reminders."""
    words = re.sub(r"^(by|bye) (?!(?:\d|noon|midnight|then|now|the (?:end|time|way|pool|door|river|beach)|tomorrow|tonight|(?:mon|tues|wednes|thurs|fri|satur|sun)day|next|this|end|myself|himself|herself|hand|law|car|bus|train|plane|my (?:side|desk|bed))\b)", "buy ", words, flags=re.I)
    return re.sub(rf"\b(is|are|was|be|'s) (?:too|to|do|dew|doo) (?=(?:on |by |at |in )?(?:{'|'.join(WEEKDAYS)}|tomorrow|tonight|today|next (?:week|month)|this (?:week|month))\b)", r"\1 due ", words, flags=re.I)


A_THEN = re.compile(r"\b(?:and|then) (?:then |also )?(?:write|put|say|add|type|jot|open|tell|send|text|e-?mail|set|remind|read|go|pull|show|start|save|share)\b", re.I)
A_CHAT = re.compile(r"mobilesms|messages|whatsapp|slack|discord|telegram|signal|teams|messenger|com\.apple\.mail|outlook|spark|superhuman", re.I)
THIS_ONE = r"(?:this|that|it|what i(?:'ve| have)? (?:selected|highlighted|picked)|(?:this|the|that|my) (?:page|article|link|text|paragraph|sentence|quote|passage|section|selection|highlight(?:ed text|s)?|selected text|post|recipe|website|site|part|bit|story|listing))"


def notes(text):
    if not CLAUDE_APP.search(FRONT["app"]):
        if full(r"(?:write|jot|take|note) (?:this|something|a few things|it) down|note to (?:self|myself)|(?:i (?:want|need) to |let me )(?:write|jot|note) (?:this|something) down", text):
            return "note", ""
        if full(rf"(?:(?:can|could) you |please |and )*(?:(?:save|add|put|copy|clip|send|stick|throw|drop|keep|store) {THIS_ONE}(?: down)? (?:in|into|to|on|onto) (?:(?:my|the|apple|a|a new|another) )?notes?(?: app)?|(?:make|take|create) (?:a |me a )?(?:new )?note (?:of|from|with|out of) (?!(?:that|it)\b){THIS_ONE}|(?:clip|note) (?:this|that)(?: (?:page|article|paragraph|part|down))?)(?: (?:for (?:me|later)|please|real quick))*", text):
            return "note", "<this>"
    if full(r"(?:(?:open|start|make|create|give me|take|add|begin|write)(?: me| up)? )?(?:a |an )?(?:new|blank|empty|fresh) (?:blank )?note(?: in (?:my )?notes| please)?|(?:take|make|start|jot(?: down)?|write(?: down)?|leave|i (?:want|need) to (?:take|make|write)|let me (?:take|make|write))(?: me)? (?:a|some|another) (?:quick )?notes?(?:[\s,]+(?:for me|please|real (?:quick|fast)|in notes|in my notes|now|right now|man|bro|dude|thanks?(?: you)?(?: man| bro| so much)?|if you can|when you (?:get|have) a (?:chance|sec|second|minute)))*", text):
        return "note", ""
    titled = re.fullmatch(r"(?:(?:can you|could you|please) )*(?:make|create|start|open|take|add)(?: me)?(?: a| another)?(?: new| quick)* note (?:called|named|titled) (?P<n>\S.{0,60}?)(?:,? (?:and then|and|then) (?:write(?: down)?|put|say|add|type|jot(?: down)?|note)(?: (?:in it|in there|inside|that says|that|down))?:? (?P<b>\S.*))?", text.strip(" .?!"), re.I)
    if titled and (titled["b"] or len(titled["n"].split()) <= 6 and not A_THEN.search(titled["n"])):  # "make a new note called golf and write down keep your head still"
        parts = [spelled_right(part) for part in (titled["n"], titled["b"]) if part]
        return "note", "\n".join(part[0].upper() + part[1:] for part in parts)
    match = re.match(
        r"^(?:(?:take|make|add|jot(?: down)?|start|create|leave)(?: me| myself)?(?: a| another)?(?: quick| new)? note(?: to (?:self|myself)| in (?:my )?notes| in the notes app)?(?:,? (?:that says|saying|that|about|to|called|titled|named|labeled))?|note to self|jot (?:this |that )?down|(?:write|take) (?:this |that )down(?: in (?:my )?notes)?|(?:add|put|write|save) (?:this |that )?(?:to|in|into|down in) my notes|write down(?=:| (?:that|to|buy|call|get|pick up|email|text|pay|send|return|book|schedule|ask|check|finish|submit|bring|meet|remember)\b)|write (?:me |down |myself )?a (?:quick )?note(?: (?:that says|saying|that))?(?! (?:of|for|about|from|to (?!buy|call|get|pick|email|text|pay|send|return|book|ask|check|finish|submit|bring|meet|remember)|on|in|explaining|thanking|as|with|and)\b)|new note)[\s:,\-]+(?P<t>\S.*)$", text, re.I)
    if re.search(r"\bnotes? (?:to|in|on|at|for|under|next to|beside) (?:the|this|that|our|his|her|their|my (?!self\b|notes\b))", text, re.I):
        return None  # "add a note to the client email" is about the email
    if match and re.match(r"of (?:that|this|it|these|those|them|what|how|everything|all)\b", match["t"], re.I):
        return None  # "take a note of that" is for Claude, who knows what "that" is
    if match and len(match["t"].split()) >= 2 and not re.search(r"\b(?:on (?:the|this) (?:doc|page|slide|issue|pr|ticket)|to the (?:client|team|memo|email)|in the (?:code|readme|doc))\b", match["t"], re.I):
        words = re.sub(r"^(?:of|called|named|titled|that(?= (?:my|the|our|i|we|he|she|they|it|there|\w+(?:'s| is| are| was| has| owes?| wants?| needs?))\b)) (?=\w)", "", spelled_right(match["t"]), flags=re.I)
        return "note", words[0].upper() + words[1:]
    match = full(r"(?:add|put|write|jot|save)(?: down)? (?P<t>(?!(?:this|that|it|these|those|a|an|another|what|everything|the (?:transcript|whole|entire|video|article|page|link|chart|picture|screenshot|answer|summary))\b).+?) (?:to|in|into|on|down in) (?:my |the )notes(?: app)?", text)
    if match and len(match["t"].split()) <= 25:
        words = spelled_right(match["t"])
        return "note", words[0].upper() + words[1:]
    return None


TIMER = r"(?:timers?|alarms?|countdowns?)"
WHICH = rf"(?: (?:the|my|that|this|all|all my|all the|all of my|all of the|every))?(?: (?P<w>(?!(?:and|the|my|of|how|is|on|a|an)\b)[\w']+(?: (?!(?:on|the|is)\b)[\w']+){{0,2}}?))? {TIMER}(?: (?:named|called|labeled|for) (?P<n>.+?))?(?: (?:please|now))?"


def timers(text):
    text = re.sub(rf"^.{{3,60}}?[,.;]\s+(?=(?:(?:set|start) (?:me )?an? )?timer for {LENGTH}$)", "", text, flags=re.I)  # "I'm boiling an egg, timer for 6 minutes"

    def one_of(match, how, *more):
        if how == "cancel" and re.search(r"\b(?:that|this|last|latest|newest)\b", match.group(), re.I) and not match["n"] and re.fullmatch(r"(?:last|latest|newest|new)?", match["w"] or "", re.I):
            return "timers", ("cancel", "<last>")  # the one you just set, not all of them
        name = re.sub(r"^(?:other|current|running|last|old|whole|entire|goddamn|damn)$", "", (match["w"] or match["n"] or "").strip(), flags=re.I)
        return "timers", (how, name, *more) if name or more else how

    match = full(rf"(?:cancel|stop|clear|end|kill|turn off|delete|shut off|dismiss|get rid of|forget|remove|never mind){WHICH}", text)
    if match:
        return one_of(match, "cancel")
    match = full(rf"(?:how (?:much (?:time|longer)|long|many (?:minutes|seconds))(?: is| are| do i have| have i got)?(?: left| remaining| to go)?|(?:what's |what is )?(?:the )?(?:status|time left|time remaining|left)|check(?: on)?|how's|how is|what's left|what's|what is)(?: (?:on|of|for|in|until))?{WHICH}(?: (?:doing|going|at|looking|like|left|coming along))*", text) or full(
        rf"(?:the |my )?(?:(?P<w>[\w' ]+?) )?{TIMER} (?:status|update|left|check)(?P<n>)", text)
    if match and not re.search(r"\b(?:best|good|app|kitchen|difference|work|set|make|build)\b", text, re.I):
        return one_of(match, "left")
    if full(r"(?:how (?:much time|long)(?: is| do i have)? (?:left|is left|remaining)(?: left)?(?: (?:on|for) (?:that|it|this|that one))?|time left)", text):
        return "timers", "left"
    several = re.fullmatch(rf"(?:please |can you |could you )*(?:set|start|give me|make|run|i need)(?: me)?(?: up)? (?:(?:two|three|four|2|3|4|some) )?(?:(?:a |one )?timers?,? (?:(?:one )?(?:for|of) )?(?P<a>(?:{LENGTH}|{NUMBER})(?:(?:,| and|, and) (?:(?:another|also|one|a timer)(?: (?:one|timer))? )?(?:(?:for|of) )?(?:{LENGTH}|{NUMBER}))+)|(?P<b>(?:an? )?{LENGTH}(?:(?:,| and|, and) (?:(?:an?|another) )?{LENGTH})+) timers?)", text.strip(" ,.?!"), re.I)
    said = several and (several["a"] or several["b"])
    if said and re.search(UNIT, said, re.I) and not full(LENGTH, said):  # "set a timer for 5 minutes and another for 10"
        last, lengths, before = re.findall(UNIT, said, re.I)[-1], [], 0
        for i, part in enumerate(re.split(r"\s*(?:, and|,| and)\s+", said)):
            another = re.match(r"(?:another|also|one|a timer|an?)(?: (?:one|timer))?\b(?! hour and)", part, re.I)
            length = seconds(re.sub(r"^(?:(?:another|also|one(?= (?:for|of|timer))|a timer|an?(?= \d))(?: (?:one|timer))?\b ?)?(?:(?:for|of) )?", "", part, flags=re.I) + ("" if re.search(rf"\b{UNIT}\b|half", part, re.I) else f" {last}"))
            if not length:
                lengths = []
                break
            unit = 1 if re.search(r"sec", part, re.I) else 60 if re.search(r"min", part, re.I) or not re.search(UNIT, part, re.I) and re.match(r"min", last, re.I) else 3600
            if i and not another and unit < before:  # "5 minutes and 30 seconds" is one timer
                lengths[-1] += length
            else:
                lengths.append(length)
            before = unit
        if 2 <= len(lengths) <= 5:
            return "steps", [("timer", (length, "")) for length in lengths]
    match = full(rf"snooze(?: (?:it|that|this|(?:the|my) alarm|alarm))?(?: (?:for )?(?:another )?(?P<n>{NUMBER})(?: more)? minutes?)?(?: please)?", text)
    if match and "mail.google" not in FRONT["page"]:
        return "timer", (int(number(match["n"]) or 9) * 60 if match["n"] else 540, "Snooze is over")
    if full(r"(?:(?:start|set|begin|run|do|give me|let's (?:do|start)|time)(?: me)?(?: up)? )?(?:a |another |the |my )?pomodoro(?: (?:timer|session|sprint|block))?(?: please)?", text):
        return "timer", (1500, "Pomodoro")
    match = full(rf"(?P<h>pause|hold|freeze|resume|unpause|un pause|continue|restart|reset|start over){WHICH}", text)
    if match:
        return one_of(match, "pause" if re.match(r"(?:pause|hold|freeze)", text, re.I) else "restart" if re.match(r"restart|reset|start over", text, re.I) else "resume")
    more = full(rf"(?:add|put|tack on|give me|give it) (?P<t>{LENGTH}|{NUMBER} more {UNIT})(?: more)? (?:to|on|onto|in|for){WHICH}", text) or full(rf"(?:extend|increase|lengthen|raise|bump){WHICH.replace('(?: (?:please|now))?', '')} (?:by|another) (?P<t>{LENGTH})", text)
    less = full(rf"(?:take|cut|knock|shave|remove|subtract) (?P<t>{LENGTH}) (?:off|from|out of)(?: of)?{WHICH}", text) or full(rf"(?:shorten|decrease|reduce|cut|lower){WHICH.replace('(?: (?:please|now))?', '')} by (?P<t>{LENGTH})", text)
    if more and not TIMING and re.match(r"(?:put|give me|give it)\b", text, re.I) and not re.search(r"\bmore\b", text, re.I):
        return "timer", (seconds(more["t"]), "")  # "put 10 minutes on the timer" starts one
    if more or less:
        return one_of(more or less, "add", seconds((more or less)["t"]) * (1 if more else -1))
    label = r"(?: (?:for|called|named|labeled|to|so i can) (?P<l>.+?))?"
    match = full(rf"(?:(?:set(?: up)?|start(?: up)?|give me|put on|make|create|run|do)(?: me)?(?: a| an| another)? )?(?:(?:timer|alarm|countdown|clock) (?:for|to go off in|of|to) (?P<a>{LENGTH})|(?P<b>{LENGTH}) (?:timer|countdown|alarm)){label}", text) or full(rf"remind me in (?P<a>{LENGTH})(?: (?:to|about|that) (?P<l>.+))?", text) or full(
        rf"(?:wake me up|let me know|tell me|alert me|ping me|beep(?: me)?) (?:in|after) (?P<a>{LENGTH})(?P<l>)", text) or full(
        rf"(?:set(?: up)?|start(?: up)?|give me|make|create|run|do)(?: me)?(?: a| an| another)?(?: new)? (?:(?:timer|countdown) (?:named|called|labeled|for) (?P<l>[\w' ]+?)|(?P<l2>[\w']+(?: [\w']+)?) (?:timer|countdown))(?:,? for|,(?: (?:say|like|about))?| (?:at|to)) (?P<a>{LENGTH})", text)
    if match:
        said = match.groupdict()
        length = seconds(match["a"] or said.get("b") or "")
        if length and length <= 24 * 3600:
            name = (said.get("l") or said.get("l2") or "").strip()
            return "timer", (length, "" if full(r"(?:quick|new|short|long|little|second|third|another|simple|basic)", name) else name)
    return None


# ---------------------------------------------------------------- reminders

MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
HOURS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
PART = r"(?:in the (?:morning|afternoon|evening)|at night|tonight)"
ONES, TEENS, TENS = "one two three four five six seven eight nine".split(), "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50}
MINUTES = (  # "nine twenty five", "four oh five". Not "at nine, ten minutes of stretching"
    rf"(?:(?:{'|'.join(TENS)})(?:[\s-](?:{'|'.join(ONES)}))?|{'|'.join(TEENS)}|oh?[\s-](?:{'|'.join(ONES)}))(?![\s-]*(?:minutes?|mins?|seconds?|secs?|hours?|days?|percent|dollars?|bucks|times|points?|ticks?|{'|'.join(ONES)})\b)")


def minutes_in(words):
    """"twenty five" -> 25, "oh five" -> 5."""
    words = re.split(r"[\s-]+", (words or "").lower())
    return sum(TENS.get(word) or (TEENS.index(word) + 10 if word in TEENS else ONES.index(word) + 1 if word in ONES else 0) for word in words)


CLOCK = rf"(?:(?:at|by|around|for)\s+)?(?:(?P<h>\d{{1,2}}|{'|'.join(HOURS)})(?:[:.](?P<m>[0-5]\d)|\s(?P<w>{MINUTES}))?\s*(?P<ap>a\.?\s?m\b\.?|p\.?\s?m\b\.?|o'?\s?clock(?:\s{PART})?|{PART})?|(?P<named>noon|midnight|lunch(?: ?time)?))"
DATE = (
    rf"(?:(?:on|for|this|next|by|this coming)\s+)*(?P<day>{'|'.join(WEEKDAYS)})(?:\s(?P<p1>morning|afternoon|evening|night))?|(?:for\s+)?(?P<today>today|tonight|this (?:morning|afternoon|evening))|(?:for\s+)?(?P<tom>tomorrow)(?:\s(?P<p2>morning|afternoon|evening|night))?|(?:for\s+)?(?P<nw>next week)|"
    rf"(?:(?:on|for)\s+)?(?P<mon>{'|'.join(MONTHS)})\s(?:the\s)?(?P<dn>\d{{1,2}})(?:st|nd|rd|th)?|(?:(?:on|for)\s+)?the\s(?P<dt>\d{{1,2}})(?:st|nd|rd|th)|in\s(?P<nd>{NUMBER}|a|a couple(?: of)?|a few)\s(?P<du>days?|weeks?)")
PIECES = {"len": rf"in (?P<len>{LENGTH})(?: from now)?", "date": DATE, "clock": CLOCK}


NOT_CLOCK = r"(?! ?(?:%|percent|dollars?|bucks|cents|minutes?|mins?|hours?|hrs?|seconds?|secs?|days?|weeks?|months?|years?|shares?|contracts?|points?|ticks?|people|guests|packs?|miles?|times|pounds?|degrees|calories|reps|feet|of\b|to \d|st\b|nd\b|rd\b|th\b|[\d:]|\.\d))"


DIGIT = r"(?:one|two|three|four|five|six|seven|eight|nine)"
MINUTE_WORDS = rf"(?:oh?[ -]{DIGIT}|(?:twenty|thirty|forty|fifty)(?:[ -]{DIGIT})?|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen)"


def clock_right(text):
    """"At 9.25", "at 9, 30", "at 9 30", "at 930" and "for 6 30 am" are all ways a time gets written down. "Ten to nine" is 8:50."""
    def past(t):
        hour = HOURS.get((t["h"] or "").lower()) or int(t["h"]) if t["h"].isdigit() or t["h"].lower() in HOURS else 0
        minutes = {"quarter": 15, "half": 30}.get(re.sub(r"^a ", "", t["m"].lower())) or number(t["m"])
        if not hour or not minutes or minutes >= 60:
            return t.group()
        before = re.match(r"to|till?|before|of", t["w"], re.I)
        hour, minutes = (hour - 2) % 12 + 1 if before else hour, 60 - minutes if before else minutes
        return f"{t['a']} {hour}:{int(minutes):02}"

    text = re.sub(rf"\b(?P<a>at|by|around|for|and|until|till) (?P<h>{'|'.join(HOURS)})[ -](?P<m>{MINUTE_WORDS})\b{NOT_CLOCK}(?! (?:{UNIT}|and a half|percent|dollars?|points?|shares?|contracts?|people|times|of)\b)", lambda t: f"{t['a']} {HOURS[t['h'].lower()]}:{int(number(re.sub(r'^oh?[ -]', '', t['m'].lower()).replace('-', ' '))):02}", text, flags=re.I)  # "at six fifteen"
    text = re.sub(rf"\b(?P<a>at|by|around|about|for) (?P<m>(?:a )?quarter|half|{NUMBER})(?: minutes?)? (?P<w>past|after|to|till|til|before|of) (?P<h>\d{{1,2}}|{'|'.join(HOURS)})\b(?! ?(?:minutes?|hours?|seconds?|days?|people|dollars|percent|times|weeks?|months?|years?|:))", past, text, flags=re.I)  # "at a quarter past nine"
    text = re.sub(rf"\b(?P<a>at|by|around) (?P<h>1[0-2]|\d)(?:[.,:] ?| )?(?P<m>[0-5]\d)\b{NOT_CLOCK}", lambda t: f"{t['a']} {t['h']}:{t['m']}", text, flags=re.I)
    text = re.sub(rf"\b(?P<a>for|until|till|about) (?P<h>1[0-2]|[1-9])[ .](?P<m>[0-5]\d)\b{NOT_CLOCK}", lambda t: f"{t['a']} {t['h']}:{t['m']}", text, flags=re.I)
    return re.sub(r"(?<![\d:.,$])\b(1[0-2]|[1-9])(?:[ .,]| ?: ?)?([0-5]\d) ?(?=(?:a\.? ?m|p\.? ?m)\b)", r"\1:\2 ", text, flags=re.I)  # "630 am"


def when_and_what(rest):
    """Takes the times off the front and the back: "tomorrow at 5 to call Katie" -> ({"tom": "tomorrow", "h": "5"}, "to call Katie")."""
    found = {}
    for _ in range(3):
        for name, pattern in PIECES.items():
            if name in found or "len" in found:
                continue
            first = re.match(rf"^(?:{pattern})(?=$|[\s,])[\s,]*(?P<rest>.*)$", rest, re.I)
            if first and first["rest"] and not re.match(r"(?:to|about|that|for|saying|called|so i can|at|by|around|on|in|this|next|tomorrow|today|tonight|noon|midnight|\d|" + "|".join(WEEKDAYS) + r")\b", first["rest"], re.I):
                first = None
            match = first or re.match(rf"^(?P<rest>(?:\S.*?)?)(?:^|[\s,]+)(?:{pattern})$", rest, re.I)
            if not match:
                continue
            said = match.group()[: len(match.group()) - len(match["rest"])] if first else match.group()[len(match["rest"]):]
            if name == "clock" and not (match["ap"] or match["m"] or match["w"] or match["named"] or re.match(r"[\s,]*(?:at|by|around|for)\b", said, re.I)):
                continue  # "read chapter 5" isn't five o'clock
            found[name] = {key: value for key, value in match.groupdict().items() if value and key != "rest"}
            rest = match["rest"].strip(" ,")
            rest = rest if first else re.sub(r"\s+(?:for|on|at|by|in|this|the|of|to)$", "", rest, flags=re.I)
    inside = "date" not in found and "clock" in found and re.search(rf"\b(?:(?P<day>{'|'.join(WEEKDAYS)})(?:'s)?(?: (?P<p1>morning|afternoon|evening|night))?|(?P<tom>tomorrow)(?:'s)?)\b", rest, re.I)
    if inside:  # "tomorrow's meeting at ten"
        found["date"] = {key: value for key, value in inside.groupdict().items() if value}
    return {key: value for piece in found.values() for key, value in piece.items()}, rest


def moment(found, now):
    """The date and time in what you said: "tomorrow at 5", "Friday morning", "in 20 minutes"."""
    get = found.get
    if get("len"):
        length = seconds(get("len"))
        return now + timedelta(seconds=length) if length else None
    day, part = now.date(), (get("p1") or get("p2") or "").lower()
    named_day = True
    if get("day"):
        ahead = (WEEKDAYS.index(get("day").lower()) - now.weekday()) % 7 or 7
        day += timedelta(days=ahead)
    elif get("tom"):
        day += timedelta(days=1)
    elif get("nw"):
        day += timedelta(days=7 - now.weekday())
    elif get("nd"):
        size = {"a": 1}.get(get("nd").lower(), 2 if "couple" in get("nd").lower() else 3 if "few" in get("nd").lower() else number(get("nd")))
        if not size or size > 400:
            return None
        day += timedelta(days=int(size) * (7 if get("du").lower().startswith("week") else 1))
    elif get("mon") or get("dt"):
        month, date = (MONTHS.index(get("mon").lower()) + 1, int(get("dn"))) if get("mon") else (now.month, int(get("dt")))
        try:
            day = day.replace(month=month, day=date)
            if day < now.date():
                day = day.replace(year=day.year + 1) if get("mon") else day.replace(month=now.month % 12 + 1, year=now.year + now.month // 12)
        except ValueError:
            return None
    else:
        named_day = bool(get("today"))
        part = part or re.sub(r"today|this ", "", (get("today") or "").lower()).replace("tonight", "night")
    if get("named"):
        hour, minute = {"n": 12, "m": 0, "l": 12}[get("named")[0].lower()], 0
        if hour == 0:
            day += timedelta(days=1)
    elif get("h"):
        hour = HOURS.get(get("h").lower()) or int(get("h"))
        minute = int(get("m") or 0) or minutes_in(get("w"))
        if hour > 23:
            return None
        said = (get("ap") or "").lower() + " " + part
        if re.search(r"p\.?\s?m|afternoon|evening|night", said) and hour < 12:
            hour += 12
        elif re.search(r"a\.?\s?m|morning", said):
            hour %= 12
        elif hour <= 12 and named_day and not get("today"):
            hour = hour + 12 if hour < 7 else hour
        elif hour <= 12:  # "at 5": the next one that isn't in the middle of the night
            options = [now.replace(hour=h % 24, minute=minute, second=0, microsecond=0) for h in (hour % 12, hour % 12 + 12)]
            early = 4 if get("up") else 6  # an alarm for 5:45, set in the evening, is for getting up
            coming = [o for o in options if o > now and o.hour >= early]
            if coming:
                return coming[0]
            day, hour = day + timedelta(days=1), hour if hour >= (4 if get("up") else 7) else hour + 12 if hour < 12 else 12
    elif part or named_day:
        hour, minute = {"morning": 9, "afternoon": 14, "evening": 18, "night": 20}.get(part, 9), 0
        if get("today") and not part:
            return now + timedelta(hours=1)
    else:
        return None
    when = datetime(day.year, day.month, day.day, hour, minute)
    if when <= now:  # "this morning at 9", said at noon
        when = now + timedelta(hours=1) if get("today") and not get("h") else when + timedelta(days=7 if get("day") else 1)
    return when


AN_HOUR = rf"(?:(?:at |for |by )?(?:(?:{'|'.join(HOURS)})[ -](?:(?:oh|o) (?:five)|five|ten|fifteen|twenty(?:[ -]five)?|thirty(?:[ -]five)?|forty(?:[ -]five)?|fifty(?:[ -]five)?)|(?:1[0-2]|[1-9])[0-5]\d)(?: ?[ap]\.? ?m\.?)?(?: in the (?:morning|afternoon|evening))?|(?:at |for |by )?(?:(?:a )?(?:quarter|half|ten|five|twenty) (?:past|after|to|till|til) )?(?:\d{{1,2}}|{'|'.join(HOURS)})(?:[:. ][0-5]\d)?(?: ?o'?clock)?(?: ?[ap]\.? ?m\.?)?(?: in the (?:morning|afternoon|evening)| at night)?|noon|midnight)"
A_DAY = rf"(?:(?:on |this |next |for )?(?:tomorrow|tonight|today|{'|'.join(WEEKDAYS)})(?: (?:morning|afternoon|evening|night))?)"


def several_alarms(text, now):
    """"Set an alarm for 6 and another for 6:30", "wake me up at 6, 6:15 and 6:30 tomorrow"."""
    match = re.fullmatch(r"(?P<v>(?:(?:would|can|could|will) you |please )*(?:(?:set|create|make|add|give me|schedule|i need|get me|put in)(?: me| up)?(?: an?| my| the| two| three| four| some| a couple(?: of)?)? alarms?|wake me(?: up)?))[\s,:]+(?P<t>.+?)(?: please)?", text.strip(" ,.?!"), re.I)
    if not match or not re.search(r"\band\b|,", match["t"], re.I):
        return None
    days = re.findall(rf"\b{A_DAY}\b", match["t"], re.I)
    times = re.sub(rf"\s*\b{A_DAY}\b\s*", " ", match["t"], flags=re.I) if len(days) == 1 else match["t"]
    times = re.sub(r"^\W*one (?=(?:for|at) )", "", times, flags=re.I)
    parts = [re.sub(r"^(?:for|at|by) ", "", part.strip(), flags=re.I) for part in re.split(r"\s*(?:,\s*(?:and\s+)?|\b(?:and then|and|then|plus)\b)\s*(?:(?:another(?: one| alarm)?|again|also|one(?: more)?(?= (?:at|for))|an alarm|a second(?: one| alarm)?|one last(?: one| alarm)?)\s*)*", times) if part.strip()]
    if not 2 <= len(parts) <= 5 or not all(re.fullmatch(rf"{AN_HOUR}(?: {A_DAY})?", part, re.I) for part in parts):
        return None
    half = re.search(r"[ap]\.? ?m\b|in the (?:morning|afternoon|evening)", parts[-1], re.I)
    waking = match["v"] if re.search(r"wake", match["v"], re.I) else "set an alarm"
    says_which = [bool(re.search(r"[ap]\.? ?m\b|in the|noon|midnight", part, re.I)) for part in parts]
    found = [reminders(f"{waking} for {part}{'' if not half or said else ' ' + half[0]}{' ' + days[0] if len(days) == 1 else ''}", now) for part, said in zip(parts, says_which)]
    return ("steps", found) if all(one and one[0] == "reminder" for one in found) else None


WHAT_FOR = "What should I remind you about, and when? For example: \u201cto call mom at 5\u201d."


def reminders(text, now=None):
    now = now or datetime.now().replace(microsecond=0)
    several = several_alarms(text, now)
    if several:
        return several
    two = re.fullmatch(rf"(?:please |can you |could you )*remind me (?:to )?(?P<a>\S.*? (?:at|by|around) {AN_HOUR}(?: {A_DAY})?),? and (?:then )?(?:(?:also )?remind me )?(?:to )?(?P<b>[a-z]\S* .*?(?:at|by|around) {AN_HOUR}(?: {A_DAY})?)", text.strip(" ,.?!"), re.I)
    two = two or re.fullmatch(rf"(?:please |can you |could you )*remind me (?P<t>(?:{A_DAY} )?(?:at|by|around) {AN_HOUR}(?: {A_DAY})?) (?P<a>to \S.+?),? and (?:then )?(?P<t2>(?:{A_DAY} )?(?:at|by|around) {AN_HOUR}(?: {A_DAY})?) (?P<b>to \S.+)", text.strip(" ,.?!"), re.I)
    if two and "t" in two.groupdict():  # "remind me at 5 to call mom and at 6 to email Keith"
        same_day = re.search(A_DAY, two["t"], re.I) if not re.search(A_DAY, two["t2"], re.I) else None  # "...tomorrow at 9 ... and at noon"
        found = [reminders(f"remind me {two[when]}{' ' + same_day[0] if same_day and when == 't2' else ''} {two[side]}", now) for when, side in (("t", "a"), ("t2", "b"))]
        if all(one and one[0] == "reminder" and one[1][1] for one in found):
            return "steps", found
    elif two and not re.search(r"\b(?:at|by|around) \d.*\b(?:at|by|around) \d", two["b"], re.I):  # "remind me to call mom at 5 and email Keith at 6"
        found = [reminders(f"remind me to {two[side]}", now) for side in "ab"]
        if all(one and one[0] == "reminder" and one[1][1] for one in found):
            return "steps", found
    if full(r"(?:(?:can|could|will) you |please )*(?:(?:set|add|create|make|i need|i want|give me)(?: me)? (?:a|an|another|a new) reminder|remind me(?: (?:about|of) something| later)?)(?: (?:please|for me))*", text) and not CLAUDE_APP.search(FRONT["app"]):
        return "answer", ("say", WHAT_FOR)
    text = re.sub(r"^((?:please |can you |could you )*(?:set|start|put|make|give me|get me)(?: me)?(?: up)?) (?:a |an |the )?timer (?:for|at|until|till|to) (?=(?:\d{1,2}(?:[:. ]?[0-5]\d)? ?(?:[ap]\.? ?m\b|o'?clock)|\d{1,2}:[0-5]\d(?! ?(?:minutes?|hours?))|noon\b|midnight\b))", r"\1 an alarm for ", text, flags=re.I)  # that's an alarm
    text = re.sub(r"^((?:please |can you |could you )*(?:set|start|put|make|give me|get me)(?: me)?(?: up)?) (?:a |an |the )?timer (?:until|till) (?=\d{1,2}(?::[0-5]\d)?$)", r"\1 an alarm for ", text.strip(" ,.?!"), flags=re.I)
    leading = re.match(r"^(?P<w>(?:at|on|in|by|around|tomorrow|tonight|today|this|next|later)\b.{1,40}?),? (?P<r>remind me\b.+)$", text, re.I)
    if leading:  # "at 5 remind me to call Katie"
        text = f"{leading['r']} {leading['w']}"
    text = clock_right(re.sub(r"^(alarm (?:for|at) )", r"set an \1", text, flags=re.I))
    text = re.sub(r"^remind me (?:when|once|after|before|as soon as) .{3,40}? ((?:at|around|by) \d[\w:. ]{0,10}?),? to (.+)$", r"remind me \1 to \2", text, flags=re.I)  # "when I get off work at 5"
    text = re.sub(r"\b((?:at|for|by) (?:1[0-2]|[1-9]))[ .]([0-5]\d)\b(?! ?(?:%|percent|dollars?|minutes?|hours?|days?|shares?|people|of|to))", r"\1:\2", text, flags=re.I)  # "at 6 30"
    match = re.match(r"^(?:(?:set|add|create|make|put|schedule|give me|leave|i need|i want|i'll need|gimme|get me)(?: me| up| in)?(?: a| an| another| my| the)?(?: new| quick)? (?P<k>reminder|alarm)(?: clock| notification)?|(?P<r>remind me)|(?P<w>wake (?:me|us|everyone|everybody|the kids)(?: up)?)|(?P<n>(?:don't|do not) (?:let me )?forget|make sure (?:that )?i(?: don't forget)?|help me remember|i (?:need|have|can't forget|don't want to forget) to remember))\b[\s,:]*(?P<t>.*)$", text, re.I) or re.match(r"^(?P<k>reminder)(?P<r>)(?P<w>)(?P<n>)[\s,:]+(?P<t>(?:to|about)\b.*)$", text, re.I)
    if not match or not match["t"] and not match["k"]:
        return None
    rest = match["t"].strip(" ,.")
    saturday = f"{'today' if now.weekday() > 4 else 'on Saturday'}"
    rest = re.sub(r"\b(?:this|over the|on the) weekend\b", saturday, rest, flags=re.I)
    its_own = re.search(rf"[\s,]+(?:about|for) (?:this |next )?{A_DAY}$", rest, re.I) if match["r"] and not re.match(r"(?:about|for)\b", rest, re.I) else None
    if its_own and its_own.start() > 3:  # "remind me to book a tee time for Saturday": Saturday is when he plays, and too late to remind him
        first = reminders(f"remind me {rest[: its_own.start()]}", now)
        if first and first[0] == "reminder":
            return "reminder", (first[1][0] + rest[its_own.start() :].rstrip(" ."), first[1][1])
    hour = rf"(?P<h>\d{{1,2}}|{'|'.join(HOURS)})"
    rest = re.sub(r"^(?:of|a|it|that|if|had|add|ad)\s+(?=(?:\d{1,2}(?::\d\d)?|noon|midnight)\b)", "at ", rest, flags=re.I)  # "at 5", misheard
    rest = re.sub(rf"\bhalf past {hour}\b", lambda m: f"{HOURS.get(m['h'].lower()) or m['h']}:30", rest, flags=re.I)
    rest = re.sub(rf"\b(?:a )?quarter (?:past|after) {hour}\b", lambda m: f"{HOURS.get(m['h'].lower()) or m['h']}:15", rest, flags=re.I)
    rest = re.sub(rf"\b(?:a )?quarter (?:to|till|til|of) {hour}\b", lambda m: f"{(int(HOURS.get(m['h'].lower()) or m['h']) - 2) % 12 + 1}:45", rest, flags=re.I)
    waking = match["w"] or (match["k"] or "").lower() == "alarm"
    if waking:
        rest = clock_right(re.sub(r"^(?:for|at|by|around)?\s*(?=(?:a )?(?:\d|quarter\b|half\b|five\b|ten\b|twenty\b))", "at ", rest, flags=re.I))  # "an alarm for 630"
    if match["w"] and re.fullmatch(rf"(?:at |by )?{hour}(?:[:.]\d\d)?", rest, re.I):
        rest += " in the morning"
    if waking and not re.search(r"\b(?:[ap]\.? ?m|morning|afternoon|evening|night|tonight|today|noon|midnight)\b", rest, re.I) and (match["w"] or re.search(rf"\b(?:tomorrow|{'|'.join(WEEKDAYS)})\b", rest, re.I)):
        rest = re.sub(rf"\b((?:at |by )?(?:[4-9]|1[01]|four|five|six|seven|eight|nine|ten|eleven)(?::[0-5]\d)?)\b(?=$| (?:tomorrow|on|{'|'.join(WEEKDAYS)}))", r"\1 in the morning", rest, count=1, flags=re.I)  # an alarm for tomorrow at 6:30 is for getting up
    if match["r"] and re.match(r"(?:of|what|how|who|why|when|where|which|again|once|if)\b", rest, re.I) or re.search(r"\b(?:every|daily|weekly|weekdays|when i|once i|if )\b", rest, re.I):
        return None  # "remind me what we decided" is a question, and repeating ones are Claude's to set up
    rest = re.sub(r"^for me\b[\s,]*", "", rest, flags=re.I)
    rest = re.sub(r"\blater (?=today|tonight|this )", "", rest, flags=re.I)
    meal = re.fullmatch(r"(?:for |about )?(?P<w>(?:my |the )?(?:lunch|dinner|breakfast|brunch|supper)(?: (?:with|break|meeting|date|reservation|plans)\b.{0,30}?)?) (?P<t>(?:at|around|by|tomorrow|today|tonight|on)\b.+)", rest, re.I)
    if meal:  # "a reminder for lunch at noon": lunch is what it's about, and noon is when
        at = re.sub(r"(\b(?:at|around|by) (?:[1-9]|1[01])(?::[0-5]\d)?)(?! ?(?:a\.?m|p\.?m|o'?clock [ap]|in the|\d|:))\b", rf"\1 {'am' if re.search('breakfast|brunch', meal['w'], re.I) or re.search('lunch', meal['w'], re.I) and re.search(r' 11', meal['t']) else 'pm'}", meal["t"], flags=re.I)
        rest = f"{at} about {meal['w']}"
    if match["n"] and not re.match(r"(?:to|about)\b", rest, re.I):  # "make sure I call Katie at 5"
        rest = "to " + rest
    found, words = when_and_what(rest)
    when = moment({**found, "up": waking}, now) if found else None
    if match["n"] and not when:  # "make sure I understand gamma" isn't a reminder
        return None
    if match["n"] and re.match(r"(?:don't|do not) forget", match["n"], re.I) and (not {"h", "named", "len"} & found.keys() or CLAUDE_APP.search(FRONT["app"])):
        return None  # "don't forget to mention Friday" is about something you're writing
    if found and not when:
        return None
    words = re.sub(r"^[\s,]*(?:to|about|that|for|on|saying|called|so i can)\s+", "", words, flags=re.I).strip(" ,.")
    if match["w"] or match["k"] and match["k"].lower() == "alarm":
        return ("reminder", (words[:1].upper() + words[1:] if words and not match["w"] else "Wake up" if match["w"] else "Alarm", when)) if when else None
    if when and not words and (match["k"] or match["r"]) and {"h", "named", "len"} & found.keys():  # "set a reminder for 12:25": it can get its name next
        return "reminder", ("Reminder", when)
    if not words or not when and not re.match(r"(?:to|that)\b", rest, re.I):
        return None
    if when and when.hour < 12 and re.search(r"\b(?:at|by|around) (?:[4-9]|1[01])\b(?![:\d]* ?(?:a\.?m|in the morning))", rest + " " + text, re.I) and not re.search(r"\ba\.?m\b|morning", text, re.I) and re.search(r"\b(?:dinner|supper|(?:go(?:ing)? to|get (?:to|in|ready for)) (?:bed|sleep))\b", words, re.I):
        when += timedelta(hours=12)  # nobody makes dinner at 6 in the morning
    if len(words.split()) > 25 or re.search(r"\b(?:the|our|this|that|your) (?:chat|conversation|thread)\b|\byou (?:said|wrote|made|told)\b", words, re.I):
        return None
    words = spelled_right(words)
    return "reminder", (words[0].upper() + words[1:], when)


# ---------------------------------------------------------------- buttons, boxes, menus and numbers on the screen

MENUS = r"(?:file|edit|view|history|bookmarks?|develop|window|help|format|insert|tools?|go|message|mailbox|image|playback|controls?|song|store|arrange|table|data|review|chat|conversation|account|action|tab|share)"
THING = r"(?P<h>button|icon|check ?box|box|switch|toggle|option|field|drop ?down|menu)"
BUTTONS = (  # one-word buttons people say on their own
    r"save|next|done|cancel|close|okay|ok|skip|previous|go|edit|share|like|dislike|reply|settings|search|more|show more|see more|view more|read more|load more|show less|show all|see all|view all|expand|collapse|download|upload|export|import|new|"
    r"create|add|compose|profile|account|notifications|library|explore|sign in|log in|login|continue|accept all|reject all|decline|got it|no thanks|not now|maybe later|dismiss|play all|shuffle|subscribe|subscribed|follow|save to playlist|watch later|add to cart|"
    r"add to bag|add to playlist|add to queue|open|start|join|apply|filters?|sort|details|options|menu|help|back to top|copy|copy link|print|yes|no|submit|send|post|delete|remove|buy|buy now|checkout|check out|place order|confirm|accept|agree|allow|sign out|log out")
PRESSING = r"(?:click|press|hit|tap|push|smash)(?:ing)?(?: down)?(?: on)?"
NOT_BUTTONS = re.compile(r"^(?:enter|return|escape|esc|tab|space(?: ?bar)?|delete key|backspace|play|pause|back|forward|refresh|reload|it|that|this|here|there|the)$|\b(?:in|on|for) (?:the|my|our|your) (?:app|code|component|site|website|form|modal|design)\b|\b(?:should|doesn't|don't|won't|isn't|didn't)\b|\band (?:tell|send|explain|see|then|fill|write)\b", re.I)


def pressing(text):
    if NUMBERS and time.time() - NUMBERS < 120:
        match = full(rf"(?:(?:{PRESSING}|open|choose|pick|select|go to|do) )?(?:the )?(?:number |button |box |link )*(?P<n>{NUMBER})(?: please)?", text)
        chosen = number(match["n"]) if match else None
        if chosen and chosen == int(chosen):
            return "press number", int(chosen)
        if full(r"(?:never ?mind|cancel|done|go away|clear|hide(?: them| those| it)?|close)", text):
            return "numbers", False
    if "docs.google" not in FRONT["page"] and full(r"(?:show|give|put|turn on|add|draw|bring (?:up|out)(?= the)|pull up(?= the)|throw|slap)(?: me)?(?: up)?(?: the| some)? (?:numbers|labels|hints)(?: on (?:everything|(?:the|my|this) (?:screen|page|buttons)))?|number (?:everything|the (?:buttons|screen|page)|this page|all the buttons)|label everything|what can i press(?: here)?|numbers(?: on)?", text):
        return "numbers", True
    if full(r"(?:hide|remove|clear|turn off|get rid of|take away|close)(?: the| those)? (?:numbers|labels|hints)(?: .{0,20})?|numbers off", text):
        return "numbers", False
    match = full(rf"(?:(?:go to|open|in|from|under|click|use|hit)(?: on| up)? )?(?:the )?(?P<m>{MENUS}) menu[\s,.:;>]*(?:(?:and then|and|then)\s+)?(?:(?:click|choose|select|pick|hit|press|open|go to|do)(?: on)? )?(?:the )?(?P<i>\S.*)", text) or full(
        rf"(?:click|choose|select|pick|hit|press|open|use)(?: on)? (?:the )?(?P<i>.+?) (?:from|in|under|on) (?:the )?(?P<m>{MENUS}) menu", text) or full(
        rf"(?:(?:{PRESSING}|open|go to) )?(?:the )?(?P<m>file|edit|view|history|bookmarks|window|format|insert|tools)\s*(?:,|and then|then|and)\s*(?:(?:click|choose|select|pick|hit|press|do)(?: on)? )?(?P<i>(?:export|save|print|new|open|duplicate|rename|page setup)\b.*)", text) or full(
        r"(?P<m>file)\s+(?P<i>export as pdf|new window|new private window|save as|page setup)", text) or full(
        r"(?P<m>file|edit|view|history|bookmarks|window|format|insert|tools)(?:\s*[,>]\s*|\s+then\s+)(?:then )?(?P<i>(?:new|open|save|export|print|duplicate|rename|close|show|hide|enter|exit|zoom|undo|redo|find|copy|paste|select|spelling|share|import|page|make|use|start|customi[sz]e)\b.*)", text)
    if match and len(match["i"].split()) <= 7 and not re.match(r"(?:at|for|of|from|in|on|near|to|with|is|has|was|that|and|or|items?|options?|prices?|bar|design|component)\b", match["i"], re.I):
        return "menu", (match["m"].lower(), match["i"])
    if full(rf"(?:export|save|download|turn|make)(?: (?:{IT}|{THE}{PAGE}|{THE}file))? (?:as|to|into) (?:a )?pdf(?: file)?", text) and FRONT["app"] and not CLAUDE_APP.search(FRONT["app"]):
        return "menu", ("file", "export as pdf")
    match = full(rf"(?:open|show|pull up|bring up|{PRESSING})(?: me)? (?:the |my )?(?P<t>settings|options|profile|account|hamburger|main|side|share|sharing|more|filters?|sort|user|nav(?:igation)?|drop ?down|context|actions?|language|region|download|notifications?|three dots?|gear|kebab|overflow|apps?|extensions?) menu(?: (?:on|for) (?:this|the) (?:page|site|website|app))?", text)
    if match:
        return "press", (match["t"], "menu")
    watching = "youtube.com" in FRONT["page"]
    if full(r"skip (?:the |this |that |these |those )?(?:ads?|advert(?:isement)?s?|commercials?)|(?:get rid of|close) (?:the|this) ads?", text):
        return "press", ("skip", "ad")
    match = full(r"skip (?:the |this )?(?P<t>intro(?:duction)?|recap|credits)", text)
    if match:
        return "press", (f"skip {match['t']}", "button")
    if watching and full(rf"(?:like|thumbs up|give (?:{IT}|{THE}video) a (?:like|thumbs up))(?: (?:{IT}|{THE}(?:video|song|one)))?|{PRESSING} (?:the )?like(?: button)?", text):
        return "press", ("like this video", "button")
    if watching and full(rf"(?:{PRESSING} (?:the )?)?subscribe(?: button)?(?: to (?:{IT}|(?:this|the|his|her|their) channel|him|her|them))?", text):
        return "press", ("subscribe", "button")
    match = full(r"(?:(?:click|tap|press|go|jump|type)(?: (?:on|in|to|into|inside))?|select|put (?:the|my) cursor in) (?:the |that |this |my )?(?P<t>search|text|message|comment|input|email|name|password)? ?(?:bar|box|field)", text)
    if match and "claude" not in FRONT["app"].lower():
        return "press", (match["t"] or "", "field")
    match = full(rf"(?:un)?(?:check|tick)(?: off)? (?:the )?(?P<t>.+?) (?P<h>check ?box|box)", text) or full(rf"(?:turn (?:on|off)|flip|toggle) (?:the )?(?P<t>.+?) (?P<h>switch|toggle|check ?box)", text) or full(
        rf"(?:{PRESSING}|select|choose|pick) (?:the |that |this )?(?P<t>.+?) {THING}(?: (?:for me|please|here|there))?", text)
    if match and len(match["t"].split()) <= 6 and not NOT_BUTTONS.search(match["t"]) and not re.match(r"(?:first|second|third|fourth|fifth|last|next|top|\d+(?:st|nd|rd|th)|a|an|one|any|every|each|some|all|best|correct|right|wrong|same|other|following|appropriate|blue|red|green|big)\b", match["t"], re.I):
        kind = re.sub(r"\s", "", match["h"].lower())
        return "press", (match["t"], {"checkbox": "box", "toggle": "switch", "option": "button", "dropdown": "menu"}.get(kind, kind))
    match = full(rf"(?:{PRESSING}|select|choose|pick) (?:the )?(?P<t>{BUTTONS})(?: button)?(?: (?:for me|please|now))?", text)
    if match:
        return "press", (match["t"], "button")
    match = full(rf"(?:keep )?{SCROLL_WORD}(?: (?:back )?(?:down|up))?(?: to| until (?:you|i|we) (?:see|get to|find|reach|hit)) (?:the |where it says )?(?P<q>.+?)(?: (?:section|part|heading|area))?(?: (?:on|of) (?:this|the) page)?", text)
    if match and len(match["q"].split()) <= 6 and not re.match(r"(?:very )?(?:top|bottom|end|beginning|start|next|it|that|this|here|there|you|me)\b", match["q"], re.I):
        return "reveal", match["q"]
    return None


PANES = {
    "sound|audio|volume": "com.apple.Sound-Settings.extension", "displays?|screen|monitor": "com.apple.Displays-Settings.extension", "wi-?fi|wireless|internet": "com.apple.wifi-settings-extension", "network": "com.apple.Network-Settings.extension", "bluetooth": "com.apple.BluetoothSettings",
    "battery|power": "com.apple.Battery-Settings.extension", "notifications?": "com.apple.Notifications-Settings.extension", "keyboard": "com.apple.Keyboard-Settings.extension", "track ?pad": "com.apple.Trackpad-Settings.extension", "mouse": "com.apple.Mouse-Settings.extension",
    "privacy|security|privacy and security|permissions?": "com.apple.settings.PrivacySecurity.extension", "accessibility": "com.apple.Accessibility-Settings.extension", "software updates?|update": "com.apple.Software-Update-Settings.extension", "wallpaper|background": "com.apple.Wallpaper-Settings.extension",
    "dock|desktop and dock|desktop": "com.apple.Desktop-Settings.extension", "focus|do not disturb": "com.apple.Focus-Settings.extension", "screen ?time": "com.apple.Screen-Time-Settings.extension", "appearance|theme": "com.apple.Appearance-Settings.extension", "general|mac|computer": "", "printers?|printer and scanner": "com.apple.Print-Scan-Settings.extension",
    "storage": "com.apple.settings.Storage", "lock ?screen": "com.apple.Lock-Screen-Settings.extension", "date and time|date|clock": "com.apple.Date-Time-Settings.extension", "microphone": "com.apple.settings.PrivacySecurity.extension?Privacy_Microphone",
}


def settings_page(text):
    match = full(rf"(?:open|show|go to|pull up|take me to|bring up|get to|check)(?: me)?(?: up)? (?:the |my )?(?P<p>{'|'.join(PANES)}) (?:settings?|preferences?|prefs)(?: (?:on|for) (?:my |this |the )?(?:mac|computer|laptop))?", text)
    if full(r"(?:(?:turn|switch|shut|bring|make|light|get|raise|lower|dim|brighten|increase|decrease)(?: (?:on|off|up|down))? )?(?:the |my )?(?:keyboard|keys)(?:'s)? ?(?:back ?light(?:s|ing)?|lights?|lighting|brightness|glow)(?: (?:on|off|up|down|brighter|dimmer|back on))*|(?:light|brighten|dim) (?:up )?(?:the |my )?(?:keyboard|keys)(?: (?:up|down))?|make (?:the |my )?(?:keyboard|keys) (?:light up|glow|brighter|dimmer|darker)", text):
        return "settings", "com.apple.Keyboard-Settings.extension"
    if full(r"(?:(?:turn|put|switch|go|get|take|set)(?: (?:me|my (?:mac|computer|laptop)|it))?(?: (?:on|off|in|into|to|on to|off of|out of))? |enable |disable |activate |deactivate |start |stop |leave |exit |end )?(?:the |my )?(?:do not disturb|d ?n ?d|focus mode)(?: mode)?(?: (?:on|off|back on|back off))?(?: (?:please|now|for .{2,20}|until .{2,20}))*|(?:turn|switch|put|go|take|get)(?: (?:on|off|in))+ (?:my |the )?focus(?: (?:please|now))*|(?:no|block|pause|silence|mute|stop|hide|kill)(?: all)?(?: (?:my|the|these|those|any|more))* notifications?(?: (?:please|now|for .{2,20}|until .{2,20}))*|(?:turn|switch|shut) off(?: all)? (?:my |the )?notifications?|(?:turn|switch|shut)(?: all)? (?:my |the )?notifications? off", text):
        return "settings", "com.apple.Focus-Settings.extension"
    if full(r"(?:unmute|show|allow|let|turn (?:back )?on|get|bring back)(?: me)?(?: all)?(?: (?:my|the|these|those))* notifications?(?: (?:through|again|back|back on|on|please|now))*", text):
        return "settings", "com.apple.Notifications-Settings.extension"
    if full(r"(?:change|set|pick|switch|update)(?: up)? (?:my |the )?(?:(?:desktop|mac|computer) )?(?:wall ?paper|background)(?: (?:picture|image|photo))?(?: on my (?:mac|computer|laptop))?", text) and not CLAUDE_APP.search(FRONT["app"]):
        return "settings", "com.apple.Wallpaper-Settings.extension"
    if full(r"(?:switch|change|connect|move|hook(?: me)? up|pair)(?: (?:over|back|it|this|the sound|the audio))*(?: to)? (?:my |the )?(?:air ?pods?(?: pro| max)?|ear ?buds|head ?phones|bluetooth speaker|bose speaker)|(?:switch|change|connect|go|move)(?: (?:over|back|it|this|the sound|the audio))*(?: to)? my (?:air ?pods?(?: pro| max)?|ear ?buds|head ?phones|beats|bose)|(?:play|put|send|output)(?: (?:it|this|that|the sound|the audio|the music))? (?:on|through|to|out of) (?:my |the )?(?:air ?pods?(?: pro| max)?|ear ?buds|head ?phones|beats|bluetooth speaker|bose|bose speaker)", text):
        return "settings", "com.apple.Sound-Settings.extension"
    match = match or full(r"(?:(?:turn|switch|shut|put|kill|enable|disable|activate|deactivate|toggle|reset|restart)(?: (?:on|off|back on|back off))? (?:my |the )?(?P<p>wi-?fi|bluetooth|do not disturb|focus|notifications?)(?: mode)?|(?:turn|switch) (?:my |the )?(?P<p2>wi-?fi|bluetooth|do not disturb|focus|notifications?)(?: mode)? (?:back )?(?:on|off)|(?:connect|disconnect)(?: me)?(?: to| from)? (?:the |my )?(?P<p3>wi-?fi|bluetooth)|(?:go on |enable |disable )?(?P<p4>do not disturb)(?: mode)?(?: on| off)?)", text)
    if not match:
        return None
    pane = next(name for name in match.groupdict().values() if name)
    return "settings", next(where for names, where in PANES.items() if full(names, pane))  # there's no way to flip these switches from here, so it opens the page with the switch


def new_folder(text):
    go_in = re.search(r",? (?:and|then|and then) (?:then )?(?:open|go (?:in)?to|take me (?:in)?to) (?:it|that|the folder)(?: up)?(?: for me| please)*$", text, re.I)
    if go_in:
        made = new_folder(text[:go_in.start()])
        return made and ("steps", [made, ("found again", "open")])
    text = re.sub(r",? (?:and|then|and then) (?:then )?(?:show me|pull up|show) (?:it|that|the folder)(?: up| to me)?(?: for me| please)*$", "", text, flags=re.I)  # it's shown to you once it's made
    apart = full(r"(?P<a>(?:make|create|add|start)(?: me)?(?: a)?(?: new)? folder(?: (?:on|in) (?:my |the )?(?:desktop|documents|downloads)(?: folder)?)?),? (?:and|then|and then)?,? ?(?:call|name|title) it (?P<n>.+)", text)
    if apart:  # "make a new folder on my desktop and call it school"
        text = f"{apart['a']} called {apart['n']}"
    here = FRONT["title"].lower() if "finder" in FRONT["app"] and FRONT["title"] in ("Desktop", "Documents", "Downloads") else "desktop"
    text = re.sub(r" (?:right |over )?(?:in )?here\b(?= (?:called|named|titled)\b|$)|(?<=folder) in this (?:folder|one|window)\b", "", text, flags=re.I)
    match = full(r"(?:make|create|add|start)(?: me)?(?: a)?(?: new)? folder (?:(?:on|in) (?:my |the )?(?P<a>desktop|documents|downloads)(?: folder)? )?(?:called|named|titled) (?P<n>.+?)(?: (?:on|in) (?:my |the )?(?P<b>desktop|documents|downloads)(?: folder)?)?", text)
    if match and len(match["n"].split()) <= 8 and not re.search(r"\band (?:move|put|add|then|sort|organi[sz]e)\b", match["n"], re.I):
        return "new folder", (match["n"], (match["a"] or match["b"] or here).capitalize())
    return None


# ---------------------------------------------------------------- quick answers

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod, ast.USub: operator.neg, ast.UAdd: operator.pos}


def arithmetic(expression):
    """Works out "15 / 100 * 80" and nothing cleverer than that."""
    def value(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            left, right = value(node.left), value(node.right)
            if isinstance(node.op, ast.Pow) and (abs(right) > 12 or abs(left) > 1e6):
                raise ValueError("too big")
            return OPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
            return OPS[type(node.op)](value(node.operand))
        raise ValueError("not arithmetic")

    return value(ast.parse(expression, mode="eval").body)


def sums(text):
    if re.fullmatch(r"[\d\s().+\-]{7,}", text) and "+" not in text or re.search(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", text) and not re.match(r"(?:what|how much|calculate|compute)", text, re.I):
        return None  # a phone number, not subtraction
    match = full(r"(?:what(?:'s| is| are)|how much is|calculate|compute|figure out|work out|whats)?\s*(?P<e>.+?)(?: equal(?:s)?(?: to)?)?", text)
    said = match["e"].lower() if match else ""
    if not re.search(r"\d|" + "|".join(rf"\b{w}\b" for w in SMALL_NUMBERS), said):
        return None
    root = full(rf"(?:the )?square root of (?P<n>{NUMBER})", said)
    if root and number(root["n"]) is not None:
        return math.sqrt(number(root["n"]))
    part = full(rf"(?:a )?(?P<p>{NUMBER}) ?(?:percent|%)(?: tip)? (?:of|on) \$?(?P<n>{NUMBER})(?: ?%| percent| dollars| bucks)?", said)
    if part and None not in (number(part["p"]), number(part["n"])):
        return number(part["p"]) * number(part["n"]) / 100
    off = full(rf"\$?(?P<p>{NUMBER}) ?(?:percent|%) off(?: of)? (?:a )?\$?(?P<n>{NUMBER})(?: dollars| bucks)?", said)
    if off and None not in (number(off["p"]), number(off["n"])):
        return number(off["n"]) * (100 - number(off["p"])) / 100
    split = full(rf"(?:split|divide) (?:a )?\$?(?P<n>{NUMBER})(?: dollars| bucks)? (?:(?P<w>{NUMBER}) ways|(?:by|between|among|into) (?P<w2>{NUMBER})(?: (?:people|of us|ways|friends|guys|parts))?)|\$?(?P<n3>{NUMBER}) split (?P<w3>{NUMBER}) ways", said)
    if split:
        total, ways = number(split["n"] or split["n3"]), number(split["w"] or split["w2"] or split["w3"])
        return total / ways if total is not None and ways else None
    said = re.sub(r"\bto the (?P<n>\d+|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|twentieth)(?:st|nd|rd|th)?(?: power)?\b", lambda m: f" ^ {({'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5, 'sixth': 6, 'seventh': 7, 'eighth': 8, 'ninth': 9, 'tenth': 10, 'twentieth': 20}).get(m['n'], m['n'])} ", said)
    said = re.sub(r"\bto the power of\b|\braised to(?: the)?\b", " ^ ", re.sub(r"\bsquared\b", " ^ 2 ", re.sub(r"\bcubed\b", " ^ 3 ", said)))
    said = re.sub(r"\bdivided by\b|\bover\b|÷", " / ", re.sub(r"\btimes\b|\bmultiplied by\b|(?<=\d)\s*x\s*(?=\d)|×", " * ", re.sub(r"\bplus\b", " + ", re.sub(r"\bminus\b|–", " - ", said))))
    pieces = [p.strip() for p in re.split(r"([+*/^()]|(?<=\s)-(?=\s)|(?<=\d)-(?=\d))", said) if p and p.strip()]
    if len(pieces) < 3:
        return None
    made = []
    for piece in pieces:
        if piece in "+-*/^()":
            made.append("**" if piece == "^" else piece)
        else:
            value = number(re.sub(r"^\$|\s*(?:dollars|bucks)$", "", piece))
            if value is None:
                return None
            made.append(str(value))
    try:
        return arithmetic(" ".join(made))
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
        return None


LENGTHS = {"inch": 0.0254, "foot": 0.3048, "yard": 0.9144, "mile": 1609.344, "millimeter": 0.001, "centimeter": 0.01, "meter": 1, "kilometer": 1000}
WEIGHTS = {"ounce": 28.349523125, "pound": 453.59237, "gram": 1, "kilogram": 1000, "ton": 907184.74, "stone": 6350.29318}
VOLUMES = {"teaspoon": 4.92892159375, "tablespoon": 14.78676478125, "cup": 236.5882365, "pint": 473.176473, "quart": 946.352946, "gallon": 3785.411784, "milliliter": 1, "liter": 1000, "fluid ounce": 29.5735295625}
UNITS = {
    "in": "inch", "inches": "inch", "feet": "foot", "ft": "foot", "yards": "yard", "yds": "yard", "miles": "mile", "mm": "millimeter", "cm": "centimeter", "centimetre": "centimeter", "metre": "meter", "km": "kilometer", "kilometre": "kilometer", "k": "kilometer", "oz": "ounce",
    "lb": "pound", "lbs": "pound", "g": "gram", "kg": "kilogram", "kilo": "kilogram", "tsp": "teaspoon", "tbsp": "tablespoon", "ml": "milliliter", "litre": "liter",
}


def unit(name):
    name = name.lower().strip()
    return UNITS.get(name) or UNITS.get(name.rstrip("s")) or (name if any(name in table for table in (LENGTHS, WEIGHTS, VOLUMES)) else name.rstrip("s"))


def tall(text):
    """"What's 5 feet 11 in centimeters?"."""
    match = full(rf"(?:what(?:'s| is)|convert|how (?:much|tall) is)?\s*(?P<f>{NUMBER}) ?(?:feet|foot|ft|') ?(?:and )?(?P<i>{NUMBER})(?: ?(?:inches|inch|in|\"))? (?:in|to|into) (?P<u>centimeters?|centimetres?|cm|meters?|metres?|inches)", text)
    if not match or None in (number(match["f"]), number(match["i"])):
        return None
    inches, unit_said = number(match["f"]) * 12 + number(match["i"]), match["u"].lower()
    return (inches, "inches") if unit_said == "inches" else (inches * 0.0254, "meters") if unit_said.startswith("m") else (inches * 2.54, "centimeters")


SPEEDS = {"mile": 0.44704, "kilometer": 1000 / 3600, "knot": 1852 / 3600, "foot": 0.3048, "meter": 1}
A_SPEED = r"(?:(?:miles?|kilomet(?:er|re)s?|km|k) (?:per|an?) hour|mph|km ?/? ?h|kph|knots?|(?:feet|foot|ft|met(?:er|re)s?) (?:per|a) second)"


def speed(text):
    """"What's 100 kilometers an hour in miles an hour?"."""
    match = full(rf"(?:what(?:'s| is)|convert|how (?:fast|much) is|change|turn)?\s*(?P<n>{NUMBER}) ?(?P<a>{A_SPEED}) (?:in|to|into|as|is how many|is how fast in) (?P<b>{A_SPEED})", text)
    if not match or number(match["n"]) is None:
        return None
    a, b = (next(name for name, form in (("mile", r"mile|mph"), ("knot", r"knot"), ("foot", r"f"), ("meter", r"met"), ("kilometer", r"k")) if re.match(form, match[each], re.I)) for each in "ab")
    return None if a == b else (number(match["n"]) * SPEEDS[a] / SPEEDS[b], {"mile": "miles an hour", "kilometer": "kilometers an hour", "knot": "knots", "foot": "feet a second", "meter": "meters a second"}[b])


def convert(text):
    if tall(text) or speed(text):
        return tall(text) or speed(text)
    names = r"(?:fluid ounces?|[a-z]+)"
    match = full(rf"(?:what(?:'s| is)|convert|how much is|change|turn)?\s*(?P<n>{NUMBER}|an?) ?(?:degrees )?(?P<a>{names}) (?:in|to|into|as|is how many) (?:degrees )?(?P<b>{names})", text) or full(rf"how many (?P<b>{names}) (?:is|are|are in|is in|are there in|is there in|in|make|make up) (?P<n>{NUMBER}|an?|one) (?P<a>{names})", text)
    bare = full(rf"(?:what(?:'s| is)|convert)?\s*(?P<n>{NUMBER}) degrees (?:in|to|into) (?P<b>celsius|centigrade|fahrenheit)", text)
    if bare and number(bare["n"]) is not None:
        cold = bare["b"].lower() != "fahrenheit"
        return (number(bare["n"]) - 32) * 5 / 9 if cold else number(bare["n"]) * 9 / 5 + 32, "degrees " + ("Celsius" if cold else "Fahrenheit")
    if not match:
        return None
    amount, a, b = 1 if match["n"].lower() in ("a", "an") else number(match["n"]), unit(match["a"]), unit(match["b"])
    if amount is None:
        return None
    if "ounce" in (a, b) and (a in VOLUMES or b in VOLUMES):  # "how many ounces in a gallon"
        a, b = "fluid ounce" if a == "ounce" else a, "fluid ounce" if b == "ounce" else b
    hot = {"fahrenheit": "f", "f": "f", "celsius": "c", "celciu": "c", "celsiu": "c", "centigrade": "c", "c": "c"}
    if a in hot and b in hot and hot[a] != hot[b]:
        return (amount - 32) * 5 / 9 if hot[a] == "f" else amount * 9 / 5 + 32, "degrees " + ("Celsius" if hot[b] == "c" else "Fahrenheit")
    for table in (LENGTHS, WEIGHTS, VOLUMES):
        if a in table and b in table and a != b:
            value = amount * table[a] / table[b]
            return value, b if value == 1 else {"foot": "feet", "inch": "inches"}.get(b, b + "s")
    return None


def neat(value):
    return f"{value:,.0f}" if abs(value - round(value)) < 1e-9 else f"{value:,.2f}".rstrip("0").rstrip(".")


PLACES = {  # when the clock there isn't listed under its own name
    "nyc": "America/New_York", "new york city": "America/New_York", "boston": "America/New_York", "atlanta": "America/New_York", "miami": "America/New_York", "charleston": "America/New_York", "florida": "America/New_York", "georgia": "America/New_York", "washington": "America/New_York",
    "dc": "America/New_York", "washington dc": "America/New_York", "philadelphia": "America/New_York", "eastern": "America/New_York", "eastern time": "America/New_York", "dallas": "America/Chicago", "houston": "America/Chicago", "austin": "America/Chicago", "texas": "America/Chicago", "nashville": "America/Chicago",
    "new orleans": "America/Chicago", "central": "America/Chicago", "central time": "America/Chicago", "salt lake city": "America/Denver", "colorado": "America/Denver", "mountain": "America/Denver", "mountain time": "America/Denver", "arizona": "America/Phoenix", "las vegas": "America/Los_Angeles",
    "vegas": "America/Los_Angeles", "la": "America/Los_Angeles", "san francisco": "America/Los_Angeles", "san diego": "America/Los_Angeles", "seattle": "America/Los_Angeles", "portland": "America/Los_Angeles", "california": "America/Los_Angeles", "pacific": "America/Los_Angeles", "pacific time": "America/Los_Angeles",
    "hawaii": "Pacific/Honolulu", "alaska": "America/Anchorage", "england": "Europe/London", "the uk": "Europe/London", "uk": "Europe/London", "scotland": "Europe/London", "ireland": "Europe/Dublin", "france": "Europe/Paris", "germany": "Europe/Berlin", "spain": "Europe/Madrid", "italy": "Europe/Rome",
    "switzerland": "Europe/Zurich", "geneva": "Europe/Zurich", "greece": "Europe/Athens", "portugal": "Europe/Lisbon", "the netherlands": "Europe/Amsterdam", "sweden": "Europe/Stockholm", "norway": "Europe/Oslo", "japan": "Asia/Tokyo", "china": "Asia/Shanghai", "beijing": "Asia/Shanghai", "south korea": "Asia/Seoul",
    "korea": "Asia/Seoul", "india": "Asia/Kolkata", "mumbai": "Asia/Kolkata", "delhi": "Asia/Kolkata", "new delhi": "Asia/Kolkata", "israel": "Asia/Jerusalem", "abu dhabi": "Asia/Dubai", "uae": "Asia/Dubai", "montreal": "America/Toronto", "utc": "UTC", "gmt": "UTC", "greenwich": "UTC", "zulu": "UTC", "egypt": "Africa/Cairo",
}


def clock_for(place):
    """"tokyo" -> "Asia/Tokyo". None if we don't know it, so Claude can answer instead."""
    from zoneinfo import available_timezones

    place = re.sub(r",? (?:right now|now)$", "", place.lower().strip(" .?"))
    if place in PLACES:
        return PLACES[place]
    for zone in sorted(available_timezones()):
        if "/" in zone and not zone.startswith(("Etc/", "US/", "SystemV/", "posix", "right")) and zone.split("/")[-1].replace("_", " ").lower() == place:
            return zone
    return clock_for(place.split(",")[0]) if "," in place else None


HOLIDAYS = {  # (month, day), or (month, which one, weekday) where -1 is the last one and Monday is 0, or (0, days from Easter)
    "christmas(?: day)?|xmas": (12, 25), "christmas eve": (12, 24), "new year'?s eve": (12, 31), "new year'?s?(?: day)?|the new year": (1, 1), "valentine'?s(?: day)?": (2, 14), "(?:st|saint)\\.? patrick'?s(?: day)?": (3, 17), "cinco de mayo": (5, 5), "juneteenth": (6, 19),
    "(?:the )?(?:4th|fourth) of july|july 4th|independence day": (7, 4), "halloween": (10, 31), "veterans day": (11, 11), "tax day": (4, 15), "thanksgiving(?: day)?": (11, 4, 3), "black friday": (11, 4, 4), "(?:mlk|martin luther king(?: jr\\.?)?) day": (1, 3, 0), "president'?s'? day": (2, 3, 0),
    "(?:the )?super ?bowl(?: sunday)?": (2, 2, 6), "(?:the )?kentucky derby": (5, 1, 5), "easter(?: sunday)?": (0, 0), "good friday": (0, -2), "palm sunday": (0, -7), "ash wednesday|(?:the (?:start|beginning|first day) of )?lent": (0, -46),
    "(?:fat|shrove) tuesday|mardi gras": (0, -47), "easter monday": (0, 1), "(?:the )?masters": (4, 1, 6), "daylight savings?(?: time)?": (3, 2, 6), "groundhog day": (2, 2), "earth day": (4, 22), "indigenous peoples?'? day|columbus day": (10, 2, 0),
    "mother'?s day": (5, 2, 6), "father'?s day": (6, 3, 6), "memorial day": (5, -1, 0), "labor day": (9, 1, 0), "(?:the )?(?:first day of |start of )?summer": (6, 21), "(?:the )?(?:first day of |start of )?spring": (3, 20), "(?:the )?(?:first day of |start of )?(?:fall|autumn)": (9, 22), "(?:the )?(?:first day of |start of )?winter": (12, 21),
}


def easter(year):
    """The Sunday it falls on, by the usual rule for the Western churches."""
    golden, century, rest = year % 19, year // 100, year % 100
    moon = (19 * golden + century - century // 4 - (century - (century + 8) // 25 + 1) // 3 + 15) % 30
    ahead = (32 + 2 * (century % 4) + 2 * (rest // 4) - moon - rest % 4) % 7
    late = (golden + 11 * moon + 22 * ahead) // 451
    return datetime(year, (moon + ahead - 7 * late + 114) // 31, (moon + ahead - 7 * late + 114) % 31 + 1)


def on_the_calendar(year, month, which, weekday=None):
    if month == 0:
        return easter(year) + timedelta(days=which)
    if weekday is None:
        return datetime(year, month, which)
    if which < 0:
        last = datetime(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)
        return last - timedelta(days=(last.weekday() - weekday) % 7)
    first = datetime(year, month, 1)
    day = first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (which - 1))
    if (month, which, weekday) == (4, 1, 6):  # the Masters: the Thursday of April's first full week
        return day + timedelta(days=4)
    return on_the_calendar(year, 11, 4, 3) + timedelta(days=1) if (month, which, weekday) == (11, 4, 4) else day


def day_named(words, today, said=""):
    """The next Christmas, January 5th or Friday. None if it isn't a day Shannon knows."""
    words = words.strip(" ,.?!").lower()
    year = re.search(r"\b(this|next) year\b", said, re.I)
    for names, when in HOLIDAYS.items():
        if re.fullmatch(names, words):
            if year:
                return on_the_calendar(today.year + (year[1].lower() == "next"), *when)
            this = on_the_calendar(today.year, *when)
            return this if this >= today else on_the_calendar(today.year + 1, *when)
    match = re.fullmatch(rf"(?P<m>{'|'.join(MONTHS)}|{'|'.join(m[:3] for m in MONTHS)})\.? (?:the )?(?P<d>\d{{1,2}})(?:st|nd|rd|th)?(?:,? (?P<y>20\d\d))?|(?:the )?(?P<d2>\d{{1,2}})(?:st|nd|rd|th)? of (?P<m2>{'|'.join(MONTHS)})(?:,? (?P<y2>20\d\d))?", words)
    if match:
        month, day, year = next(i for i, m in enumerate(MONTHS, 1) if m.startswith((match["m"] or match["m2"])[:3])), int(match["d"] or match["d2"]), match["y"] or match["y2"]
        try:
            when = datetime(int(year or today.year), month, day)
            return when if year or when >= today else datetime(today.year + 1, month, day)
        except ValueError:
            return None
    if words in WEEKDAYS:
        return today + timedelta(days=(WEEKDAYS.index(words) - today.weekday() - 1) % 7 + 1)
    return None


SPAN = rf"(?P<n>{NUMBER}|an?|a couple(?: of)?|a few) (?P<u>days?|weeks?|months?|years?|business days?|weekdays?)"
THE_DATE = r"(?:what(?:'s| is|'ll| will| was)?|which|tell me|give me)(?: the)?(?: day| date)?(?: of the week)?(?: is| was| will| it| it's| be| the date| the day)*"


def counted_from(today, many, unit, back=False):
    """The day that many days, weeks, months or years from today."""
    many, way = int({"a": 1, "an": 1, "a couple": 2, "a couple of": 2, "a few": 3}.get(many.lower(), number(many) or 0)), -1 if back else 1
    if re.match(r"business|weekday", unit, re.I):
        day = today
        while many:
            day += timedelta(days=way)
            many -= day.weekday() < 5
        return day
    if unit.lower().startswith(("month", "year")):
        month = today.month - 1 + way * many * (12 if unit.lower().startswith("year") else 1)
        year, month = today.year + month // 12, month % 12 + 1
        last = ((datetime(year + month // 12, month % 12 + 1, 1)) - timedelta(days=1)).day
        return today.replace(year=year, month=month, day=min(today.day, last))
    return today + timedelta(days=way * many * (7 if unit.lower().startswith("week") else 1))


def a_day(when, today):
    return f"{when:%A}, {when:%B} {when.day}" + (f", {when.year}" if when.year != today.year else "")


def from_today(text, today):
    """"What's the date two weeks from today", "what day was it 30 days ago", "how many weeks are left in the year"."""
    match = full(rf"{THE_DATE} (?:in )?{SPAN}(?P<w> from (?:now|today)| away| ago| before today| back| earlier)?", text) if re.search(r"\b(?:date|day)\b", text, re.I) else None
    if match and (match["w"] or re.search(rf"\bin {re.escape(match['n'])}\b", text, re.I)):
        return a_day(counted_from(today, match["n"], match["u"], bool(re.search(r"ago|before|back|earlier", match["w"] or "", re.I))), today)
    later = full(rf"{THE_DATE} (?P<n>a|one|two|three|\d) weeks? from (?:this |next )?(?P<d>(?:mon|tues|wednes|thurs|fri|satur|sun)day)|when(?:'s| is) (?P<n2>a|one|two|three|\d) weeks? from (?:this |next )?(?P<d2>(?:mon|tues|wednes|thurs|fri|satur|sun)day)", text)
    if later:  # "what's the date a week from Tuesday?"
        first = (["mon", "tues", "wednes", "thurs", "fri", "satur", "sun"].index((later["d"] or later["d2"]).lower()[:-3]) - today.weekday()) % 7 or 7
        many = (later["n"] or later["n2"]).lower()
        return a_day(today + timedelta(days=first + 7 * ({"a": 1, "one": 1, "two": 2, "three": 3}.get(many) or int(many))), today)
    match = full(rf"{THE_DATE} (?P<w>tomorrow|yesterday|the day after tomorrow|the day before yesterday)|(?:what(?:'s| is| was)|tell me) (?P<w2>tomorrow|yesterday)'s (?:date|day)", text) if re.search(r"\b(?:date|day)\b", text, re.I) else None
    if match:
        return a_day(today + timedelta(days={"tomorrow": 1, "yesterday": -1, "the day after tomorrow": 2, "the day before yesterday": -2}[(match["w"] or match["w2"]).lower()]), today)
    match = full(r"how many (?:more )?(?P<u>days|weeks|months|weekdays|business days|trading days)(?: (?:are|do we have|is))?(?: there)?(?: (?:left|remaining|to go))? (?:in|of|until the end of|till the end of|before the end of) (?:the|this) (?P<w>year|month|week|quarter)(?: (?:left|remaining|now|do we have left))*", text)
    if match:
        unit, whole = match["u"].lower(), match["w"].lower()
        month = {"year": 12, "month": today.month, "quarter": (today.month - 1) // 3 * 3 + 3}.get(whole)
        last = today + timedelta(days=6 - (today.weekday() + 1) % 7) if whole == "week" else datetime(today.year + month // 12, month % 12 + 1, 1) - timedelta(days=1)
        left = (last - today).days
        if unit == "trading days":
            return None  # the market's own calendar knows about its holidays
        if not left and unit in ("days", "weeks"):
            return f"0 days. Today's the last day of the {whole}."
        if left < 7 and unit == "weeks":
            unit = "days"
        many = left if unit == "days" else left // 7 if unit == "weeks" else (last.month - today.month) if unit == "months" else sum((today + timedelta(days=n)).weekday() < 5 for n in range(1, left + 1))
        extra = left % 7 if unit == "weeks" else 0
        word = unit if many != 1 else unit[:-1]
        rest = f"{extra} day{'s' * (extra != 1)}"
        return (rest if not many and extra else f"{many} {word}" + (f" and {rest}" if extra else "")) + "."
    return None


def days(text, now=None):
    """"How many days until Christmas", "what day is January 5th", "when is Thanksgiving"."""
    today = (now or datetime.now()).replace(hour=0, minute=0, second=0, microsecond=0)
    counted = from_today(text, today)
    if counted:
        return counted
    weeks = full(r"how many (?:more )?weeks(?: (?:is it|are there|do (?:we|i) have|is there))?(?: left)? (?:until|till|til|'til|to|before) (?P<w>.+?)(?: (?:this|next) year)?", text)
    if weeks:  # "how many weeks till summer?"
        when = day_named(weeks["w"], today, text)
        away = (when - today).days if when and when > today else 0
        if not away:
            return None
        whole, over = divmod(away, 7)
        return f"{whole} week{'' if whole == 1 else 's'}" + (f" and {over} day{'' if over == 1 else 's'}" if over and whole else "") if whole else f"{away} day{'' if away == 1 else 's'}"
    match = full(r"(?:(?:how many (?:more )?days|how long)(?: (?:is it|are there|do (?:we|i) have|is there))?(?: left)?|days|countdown) (?:until|till|til|'til|to|before) (?P<w>.+?)(?: (?:this|next) year)?|how (?:far(?: away)?|close|soon) is (?P<w2>.+?)(?: away)?", text)
    if match:
        when = day_named(match["w"] or match["w2"], today, text)
        if when is None or when < today:
            return None
        left = (when - today).days
        return "Today" if not left else "Tomorrow" if left == 1 else f"{left} days"
    match = full(rf"what(?:'s| is|s) the date (?:on |of )?(?P<n>next|this|on)? ?(?P<w>{'|'.join(WEEKDAYS)})|(?:what|which) date is (?P<n2>next|this)? ?(?P<w2>{'|'.join(WEEKDAYS)})", text)
    if match:
        when = day_named(match["w"] or match["w2"], today)
        if (match["n"] or match["n2"] or "").lower() == "next" and (when - today).days < 7 - today.weekday():  # still this week, and "next" is the one after
            when += timedelta(days=7)
        return f"{when:%A}, {when:%B} {when.day}"
    match = full(r"(?:what|which) day(?: of the week)? (?:is|does|will) (?:the )?(?P<d>\d{1,2})(?:st|nd|rd|th)(?: (?:be|on|fall(?: on)?|land(?: on)?|this month|of this month))*", text)
    if match and 1 <= int(match["d"]) <= 31:  # "what day is the 20th?": the next one
        day = next((day for day in (today + timedelta(days=ahead) for ahead in range(62)) if day.day == int(match["d"])), None)
        return f"{day:%A, %B} {day.day}, {day.year}" if day else None
    match = full(r"what day(?: of the week)? was (?P<w>.+?) (?:last year|in (?P<y>(?:19|20)\d\d))", text)
    if match:
        for names, when in HOLIDAYS.items():
            if re.fullmatch(names, match["w"].lower()):
                then = on_the_calendar(int(match["y"] or today.year - 1), *when)
                return f"{then:%A}, {then:%B} {then.day}, {then.year}"
    match = full(r"(?:what|which) day(?: of the week)? (?:is|does|will|was) (?P<w>.+?)(?: (?:fall|land|be))?(?: on)?(?: (?:this|next) year)?|when(?:'s| is| does) (?P<w2>.+?)(?: (?:fall|start))?(?: (?:this|next) year)?", text)
    if match:
        when = day_named(match["w"] or match["w2"], today, text)
        return f"{when:%A}, {when:%B} {when.day}" + (f", {when.year}" if when.year != today.year else "") if when else None
    return None


CHANCE = (  # quick ones that need no thought
    (r"(?:(?:can you |please )*(?:flip|toss)(?: me)?(?: up)? a coin|heads or tails|coin (?:flip|toss))(?: (?:for me|please|real quick))*", lambda match: random.choice(("Heads.", "Tails."))),
    (r"(?:(?:can you |please )*(?:roll|throw)(?: me)?(?: (?:a|one|the))? (?:dice|die|six[ -]sided die)|dice roll)(?: (?:for me|please))*", lambda match: f"{random.randint(1, 6)}."),
    (r"(?:(?:can you |please )*(?:roll|throw)(?: me)?(?: a (?:couple|pair) of| (?:the )?(?:two|2)) (?:dice|die))(?: (?:for me|please))*", lambda match: "{} and {}.".format(random.randint(1, 6), random.randint(1, 6))),
    (rf"(?:(?:can you |please )*(?:pick|choose|give me|think of|say)(?: me)?(?: a| any)?(?: random)? number|random number)(?: (?:between|from) (?P<a>{NUMBER}) (?:and|to|through) (?P<b>{NUMBER}))?(?: (?:for me|please))*", lambda match: f"{random.randint(*sorted((int(number(match['a']) or 1), int(number(match['b']) or 10))))}." if match["a"] else f"{random.randint(1, 10)}."),
)


def answers(text):
    if not CLAUDE_APP.search(FRONT["app"]) and full(r"(?:wait |sorry |huh |what )*(?:(?:can you |could you )?(?:say|repeat) (?:that|it)(?: (?:again|one more time|please))*|what did (?:you|shannon|it) (?:just )?say|what was that|come again|one more time)(?: (?:shannon|please))?", text) and re.search(r"say|repeat|was that|come again", text, re.I):
        return "say again", None
    for ask, said in CHANCE:
        match = full(ask, text)
        if match:
            return "answer", ("say", said(match))
    if full(r"(?:what(?:'s| is) (?:the )?(?:current )?time|what time (?:is it|do you have)|(?:tell|give) me the time|do you (?:have|know) the time|time check|current time)(?: (?:now|right now|here|currently))?", text):
        return "answer", ("time", "")
    match = full(r"(?:what(?:'s| is)? (?:the )?time(?: is it)?|what time is it)(?: (?:now|right now))? in (?P<p>[a-z ,.']+?)(?: (?:right )?now)?", text)
    if match:
        return ("answer", ("time", match["p"])) if clock_for(match["p"]) or all(clock_for(place) for place in re.split(r",? and (?:in )?|, (?:in )?", match["p"], flags=re.I)) else None
    counted = from_today(text, datetime.now().replace(hour=0, minute=0, second=0, microsecond=0))
    if counted:
        return "answer", ("say", counted)
    if full(r"(?:what(?:'s| is)? (?:the |today's )?(?:date|day)(?: is it| today| is today)*|what day (?:of the week )?is (?:it|today)(?: today)?|what(?:'s| is) today(?:'s date)?|today's date|(?:tell|give) me the date)", text):
        return "answer", ("date", "")
    if full(r"(?:how(?:'s| is) (?:my |the )?battery(?: (?:doing|looking|life))?|what(?:'s| is) (?:my |the )?battery(?: (?:at|level|percentage|life|percent|status))*|(?:check )?(?:my |the )?battery(?: (?:level|percentage|life|percent|status|check))?|how much (?:battery|charge|power) (?:do i have|have i got|is)(?: left)?|how (?:long|much longer) (?:until|till|before) (?:my |the )?(?:battery|mac|laptop|computer) (?:dies|is dead|runs out|gives out|is empty|needs (?:a charge|charging|to (?:be )?charged?))|how long (?:until|till|before) (?:it's|it is|my \w+(?:'s| is)|the battery(?:'s| is)) (?:fully |all |done )?(?:charged|charging|full)|when will (?:it|my \w+|the battery) be (?:fully |all |done )?(?:charged|charging|full)|am i (?:charging|plugged in)|do i need (?:to (?:charge|plug in|plug this in|charge (?:up|this|it|my \w+))|my charger|a charge)|is (?:my|the) (?:computer|mac|laptop) (?:charging|plugged in))", text):
        return "answer", ("battery", "")
    when = days(text)
    if when:
        return "answer", ("say", when)
    turned = convert(text)
    if turned:
        return "answer", ("say", f"{neat(turned[0])} {turned[1]}")
    import money  # it needs this file too
    import stocks

    worked_out = money.answer(text, re.sub(r"\d?!$", "", stocks.in_front(FRONT).split(":")[-1]))
    if worked_out:
        return "answer", ("say", worked_out)
    result = sums(text)
    points = full(rf"(?:what(?:'s| is)|how much is|calculate|compute)?\s*\$?(?P<a>{NUMBER}) minus \$?(?P<b>{NUMBER}) (?P<o>times|multiplied by|x|divided by|over) \$?(?P<c>{NUMBER})", text) if result is not None and result < 0 else None
    a, b, c = [number(points[name]) for name in "abc"] if points else (None, None, None)
    if None not in (a, b, c) and a >= b and c:  # "21950 minus 21900 times 2": the points, and then what they're worth
        times = points["o"].lower() in ("times", "multiplied by", "x")
        return "answer", ("say", f"{neat((a - b) * c if times else (a - b) / c)}, in the order you said it. {'Multiplying' if times else 'Dividing'} first, it's {neat(result)}.")
    if result is not None:
        return "answer", ("say", neat(result))
    return None


# ---------------------------------------------------------------- reading aloud, and showing things to Claude


CLAUDES = r"(?:claude'?s|your|the|that|his|its|claude)"
ANSWER = r"(?:last |latest |whole |full )?(?:answers?|responses?|repl(?:y|ies)|messages?)"


SHOWING = ""  # while one of Claude's answers is on your screen, or was a moment ago: "all" of it, or "some"
DISMISS = re.compile(r"(?:(?:ok|okay|alright|cool|nice|great|perfect|got it|thanks|thank you|good|awesome|makes sense|never ?mind|shannon|claude|(?:you can )?(?:hide|dismiss|clear|get rid of) (?:it|that|this))[\s,.!]*)+", re.I)


def answers_shown(text):
    """Claude's answers on your screen: "show me Claude's answer", "show me the rest", "stop showing me your answers"."""
    if full(r"(?:stop|quit|don't|do not|no more) (?:showing|show|popping|pop|putting|put|displaying|display)(?: me)?(?: up)? (?:claude's|your|any(?: of (?:claude's|your))?) (?:answers|responses|replies)(?: .{0,30})?", text):
        return "show answers", False
    if full(r"(?:(?:always|keep|start|please) )*(?:show(?:ing)?|pop(?:ping)?(?: up)?|put(?:ting)?|display(?:ing)?)(?: me)? (?:claude's|your) (?:answers|responses|replies)(?: (?:on (?:the|my) screen|from now on|again|every time|automatically|up|when (?:it's|he's|you're|they're) (?:done|ready)))*", text):
        return "show answers", True
    if full(r"(?:show|give|put|display|bring|pull|throw)(?: me)?(?: up)? (?:claude's|your|the|that) (?:last |latest |whole |full )?(?:answer|response|reply)(?: (?:from claude|claude gave(?: me)?|you gave(?: me)?|on (?:the|my) screen|here|again|back|up|please|now|one more time))*|show(?: me)? (?:again )?what (?:claude|you) (?:just )?(?:said|says|wrote|answered)(?: again)?", text) and (SHOWING or re.search(r"\b(?:claude|your|you)\b", text, re.I)):
        return "show answer", None
    if SHOWING and full(r"(?:(?:ok|okay|and|can you|please) )*(?:read|say)(?: me)? (?:the rest(?: of (?:it|that|the answer))?|more|it|that)(?: (?:to me|out loud|aloud|please))*", text):
        return "show answer", "aloud"
    if SHOWING and full(r"(?:(?:ok|okay|and|can you|please) )*(?:show|give|tell)(?: me)? the rest(?: of (?:it|that|the answer))?(?: please)?", text) or SHOWING == "some" and full(r"(?:(?:ok|okay|and|can you|please) )*(?:(?:show|give|tell)(?: me)? )?(?:the rest(?: of (?:it|that|the answer))?|more(?: of (?:it|that))?|(?:the )?next (?:part|bit))(?: please)?|(?:keep|go) (?:going|on)|what else(?: (?:does|did) (?:it|he|claude) say)?|continue", text):
        return "show answer", "rest"
    if full(r"(?:take me|go|jump|switch) to (?:claude's|the) (?:answer|response|reply)(?: (?:in|from) claude)?|open (?:claude's|that|the) (?:answer|response|reply)(?: in claude)?", text) and (SHOWING or re.search(r"claude", text, re.I)):
        return "app", "Claude"
    return None


WHILE_TALKING = r"(?:when|while|whenever|every time|each time|as|if) (?:i(?:'m| am)?|i'm)(?: just)? (?:talk(?:ing)?|speak(?:ing)?|say(?:ing)? (?:something|things|stuff)|hold(?:ing)? (?:down )?the key|us(?:e|ing) you|ask(?:ing)? you)(?: .{0,24})?"
WHATS_ON = r"(?:(?:my|the|any|all(?: (?:of )?the)?) )?(?:music|sounds?|audio|volume|videos?|mac|computer|songs?|everything|it|speakers?|youtube|spotify|tv|show|podcast)"


def while_talking(text):
    """Shannon mutes your Mac while you hold the key. "Don't mute my music when I talk", and "mute it when I talk" to have it back."""
    if full(rf"(?:please |can you |could you )*(?:(?:stop|quit|don't|do not|never|no more) (?:mut(?:e|ing)|(?:turn|cut|shut|quiet)(?:t?ing)?(?: (?:down|off|out))?|paus(?:e|ing)|silenc(?:e|ing)) {WHATS_ON}(?: (?:down|off|out))?|(?:leave|keep) {WHATS_ON} (?:on|playing|going|alone|up)) {WHILE_TALKING}", text):
        return "mute while talking", False
    if full(rf"(?:please |can you |could you |always |start )*(?:mut(?:e|ing)|(?:turn|cut|shut|quiet)(?:t?ing)?(?: (?:down|off|out))?|paus(?:e|ing)|silenc(?:e|ing)) {WHATS_ON}(?: (?:down|off|out))? {WHILE_TALKING}", text):
        return "mute while talking", True
    return None


def aloud(text):
    if (CLAUDE_APP.search(FRONT["app"]) or re.search(r"\b(?:claude|your)\b", text, re.I)) and full(
            rf"(?:copy|grab)(?: me)?(?: (?:all|the whole thing|everything)(?: of)?)? (?:{CLAUDES} {ANSWER}|what(?:ever)? (?:you|claude)(?:'ve| have)? (?:just )?(?:said|wrote|written|answered|gave me|came up with))(?: (?:to (?:the|my) clipboard|for me|again|real quick))*", text):
        return "copy answer", None
    if full(rf"(?:(?:always|start|keep|please) )*(?:read(?:ing)?|speak(?:ing)?|say(?:ing)?)(?: me| out)? (?:me )?(?:all (?:of )?)?(?:claude's|your|the) (?:answers|responses|replies|messages)(?: (?:to me|out loud|aloud|out|from now on|automatically|every time))*|(?:talk|speak|answer) (?:back )?(?:to me )?out loud|talk back(?: to me)?|(?:turn|switch) on (?:the )?(?:read(?:ing)?|speak(?:ing)?|talk(?:ing)?) (?:answers )?(?:out loud|aloud|back)|(?:start )?reading (?:answers|replies) (?:out loud|aloud|to me)|read everything (?:claude|you) says?(?: out loud| to me)*", text) and not full(r"read (?:me )?the (?:messages|replies|answers|responses)", text):
        return "read answers", True
    if full(r"(?:stop|quit|don't|do not|no more) (?:reading|read|speaking|speak|saying) (?:me )?(?:claude's |your |the |any |all (?:of )?(?:the |your )?)?(?:answers|responses|replies|messages)(?: .{0,20})?|(?:stop talking|don't talk|quit talking) back(?: to me)?|(?:turn|switch) off (?:the )?(?:read(?:ing)?|speak(?:ing)?|talk(?:ing)?) (?:answers )?(?:out loud|aloud|back)", text):
        return "read answers", False
    if full(rf"(?:read|say|speak)(?: me)?(?: out loud| out| back)? (?!(?:the|that|his|its) (?:messages?|replies)\b){CLAUDES} {ANSWER}(?: (?:to me|out loud|aloud|for me|back|back to me|out))*|(?:read|tell)(?: me)? what (?:claude|you) (?:just )?(?:said|says|wrote|answered)(?: (?:to me|out loud|aloud|for me))*|what(?:'d| did|'s| does| is)? claude (?:just )?(?:say|said|saying|answer|write|think)(?: back)?|what was (?:claude's|the) (?:answer|response|reply)|(?:did|has) claude (?:answer(?:ed)?|respond(?:ed)?|reply|replied|finish(?:ed)?)(?: yet)?|is claude (?:done|finished)(?: yet)?", text):
        return "read", "claude"
    if CLAUDE_APP.search(FRONT["app"]) and full(r"(?:read|say|speak)(?: me)?(?: out loud| aloud| out)? (?:it|this|that)(?: (?:to me|out loud|aloud|for me|back|back to me|out|again))+|read (?:it|that|this)|(?:say|read) (?:it|that) again", text):
        return "read", "claude"
    if full(rf"(?:read|speak|say)(?: me)?(?: out loud| aloud| out)? (?:this|the|that) {PAGE}(?: (?:to me|out loud|aloud|for me|out))*|read (?:me )?(?:this|the) (?:article|page|post|story)", text):
        return "read", "page"
    if full(r"(?:read|speak)(?: me)?(?: out loud| aloud)? (?:it|this|that|what i (?:have )?(?:selected|highlighted)|the (?:selection|selected text|highlighted (?:text|part)))(?: (?:to me|out loud|aloud|for me|back(?: to me)?))+|read (?:the )?(?:selection|highlighted (?:text|part))|read what i (?:selected|highlighted)", text):
        return "read", "selection"
    if full(rf"(?:read(?: me)?(?: out)?|list|tell me|what are|give me|say)(?: out)? (?:the )?(?:(?:top|first|main) )?(?:(?:two|three|four|five|six|ten|\d+) )?(?:results|search results|headlines|videos|titles|choices)(?: (?:on|from) (?:this|the) {PAGE}| to me| out loud| here| there)*|what(?:'s| is) on (?:this|the) page|what can i click(?: on)?(?: here)?|what are my (?:options|choices) here", text):
        return "read", "results"
    if full(r"(?:stop|quit) (?:reading|talking|speaking)(?: (?:to me|it|that|out loud))?|shut up|be quiet|(?:ok(?:ay)? )?(?:that's )?enough reading|hush", text) or HUSHED and full(
            r"(?:(?:ok(?:ay)?|alright|all right)[\s,]*)*(?:stop(?: it| that| there)?|(?:that's |that is )?(?:enough|plenty|good|fine|it|all)|quiet|sh+|got it|i got it|never ?mind|thanks|thank you|cancel|pause|skip(?: it)?|enough of that)?", text):
        return "read", "stop"
    return None


LOOK = re.compile(
    r"^(?:(?:look at|take a look at|check(?: out)?|see|analy[sz]e|explain|read|describe|help me with)(?: what's on| what is on| what i have on)? (?:my|the|this) screen\b(?P<a>.*)|"
    r"(?:what(?:'s| is)|what am i (?:looking at|seeing)|tell me what's|tell me what is) (?:on |this on )?(?:my|the|this) screen\b(?P<b>.*)|"
    r"(?:look at|take a look at|analy[sz]e|explain|what do you (?:think of|see (?:in|on)|make of)|read) (?:this|the|my) chart\b(?P<c>.*)|"
    r"(?:look at|take a look at|see) this(?: right here)?(?: and\b(?P<d>.*))?|what am i looking at(?P<e>.*)|(?:take|grab|send)(?: a| you a| claude a)? screen ?shot(?: of (?:this|that|it|my screen|the screen|(?:this|the|my) (?:chart|page|window)))? (?:and (?:(?:send|show|give) (?:it )?to (?:claude|you)|tell me|explain|ask)|to (?:claude|you))\b(?P<f>.*))$", re.I)
ABOUT_PAGE = re.compile(r"\bthis (?:page|article|website|web ?page|site|post|thread|listing|recipe|story|video|tab|blog|link)\b|\bthe (?:page|article|website|video|tab) (?:i'm|i am|that i'm|that's|that is) (?:on|open|reading|watching|looking at|up)\b", re.I)


def showing(text):
    """"Look at my screen and tell me..." goes to Claude with a picture."""
    if full(r"(?:show|send|give) (?:claude|you) (?:my|the|this|what's on my|a (?:picture|screen ?shot|photo|shot) of (?:my|the|this))? ?(?:screen|screen ?shot|what i'm (?:looking at|seeing|doing))|(?:show|send) (?:my|the|this) screen to (?:claude|you)|(?:show|send|give) (?:claude|you) a screen ?shot|show (?:this|that|it) to claude|(?:show|send) claude (?:this|that)|(?:screen ?shot (?:this|that|it|my screen)?|(?:take|grab|get|snap) (?:a |an )?(?:picture|photo|pic|shot) of (?:my|the|this) ?(?:screen|page|chart|window)?),? ?and (?:send|show|give) (?:it|that|this) to (?:claude|you)|screen ?shot (?:this|that|it|my screen)?,? ?and (?:send|show|give) (?:claude|you) (?:it|that|this)", text):
        return "look", "look at my screen"
    if LOOK.match(text) and len(text.split()) <= 60 and not re.search(r"\b(?:i|we|you)(?:'ve| have| just)? (?:sent|shared|gave|made|attached|uploaded|pasted|wrote|built|posted)\b|\battached\b", text, re.I):
        return "look", text
    return None


ABOUT_THIS = re.compile(
    r"^(?:(?:can|could|would|will) you |please |hey |ok(?:ay)? |claude,? )*(?:look(?: up| into)?|search(?: up)?(?: for)?|google|research|find|chart|pull up|show me|explain|summari[sz]e|translate|rewrite|reword|rephrase|paraphrase|fix|correct|proofread|edit|shorten|simplify|expand|improve|define|fact[- ]?check|check|clean up|make|turn|reply to|respond to|answer|solve|"
    r"tell me (?:about|what|if|whether|why|how)|what(?:'s| is| does| do| are)|who(?:'s| is)|how (?:do|does|would|should)|why|is|are|does|help me (?:with|understand|write|reply to|answer|solve)|look at|read|give me|write)\b"
    r".*?\b(?:this(?! (?:week|month|year|morning|afternoon|evening|time|summer|winter|fall|spring|weekend|semester|quarter|chat|conversation|app|project)\b)|these|the selection|(?:the )?(?:selected|highlighted) \w+|what i(?:'ve| have)? (?:selected|highlighted))\b", re.I)
ABOUT_DOCUMENT = re.compile(r"\bthis (?:document|doc|file|pdf|e-?mail|note|letter|paper|essay|spreadsheet|sheet|slide|deck|presentation|message|contract|resume|résumé|assignment|worksheet|problem|question|memo|draft|report)\b|\bthe (?:document|doc|file|pdf|e-?mail|note|paper|essay|spreadsheet|deck|presentation|memo|report) (?:i'm|i am|i have|that i have|that's|that is) (?:on|open|reading|looking at|working on|up)\b", re.I)


def about_this(text):
    """True when "this" could be the words you have highlighted: "explain this", "fix the grammar in this"."""
    return bool(ABOUT_THIS.match(text.replace("’", "'"))) and len(text.split()) <= 40


def about_document(text):
    return bool(ABOUT_DOCUMENT.search(text.replace("’", "'")))


def dictated(text):
    """While dictation is on, everything you say is typed except these."""
    plain = text.replace("’", "'").strip(" ,.?!")
    if full(rf"{STOP_TYPING}|(?:i'm |i am )?(?:done|finished) (?:dictating|typing|with dictation)|stop listening", plain):
        return "dictation", False
    if full(r"(?:scratch|delete|undo|erase|take back|remove) (?:that|it)|(?:no )?never ?mind(?: that)?", plain):
        return "scratch", None
    if full(r"(?:next|new) line", plain):
        return "key", "new line"
    if full(r"(?:next|new) paragraph", plain):
        return "key", "new paragraph"
    match = full(r"(?:press|hit) (?:the )?(?P<k>enter|return|tab|escape|space(?: ?bar)?)(?: key)?", plain)
    if match:
        return "key", {"return": "enter", "space bar": "space", "spacebar": "space"}.get(match["k"].lower(), match["k"].lower())
    if full(r"delete (?:the |that )?(?:last )?word", plain):
        return "key", "delete word"
    return "type", text.strip() + " "


def about_page(text):
    """True when the message for Claude is about the page in front of you: "summarize this article"."""
    return bool(ABOUT_PAGE.search(text)) and not re.search(r"\bthis (?:page|site|website) (?:should|needs to|must)\b|\b(?:add|put|build|create|design|change|remove|fix)\b.*\bthis (?:page|site|website|tab)\b", text, re.I)


# ---------------------------------------------------------------- more of your Mac

SCREENS = r"(?:screen|monitor|display)"
SLIDES = re.compile(r"keynote|powerpoint|preview|acrobat|books|docs\.google\.com/presentation|canva\.com|\.pdf(?:$|[?#])", re.I)
COUNT = rf"(?P<n>{NUMBER}|couple(?: of)?|few)"
A_WHOLE_MESSAGE = re.compile(  # it starts like something to send, "the memo", but it says something: "the market is crazy today"
    r"(?:the|my|our|his|her) (?!(?:link|url|page|site|article|story|video|recipe|screenshot|picture|photo|address|file|memo|chart|location|number|song|playlist|email|note)\b(?! (?:is|was|isn't|wasn't|works|worked|looks|looked|has|will|won't|just|got|came|went|goes|says|said|needs|didn't|doesn't)\b))[\w' ]{2,40}?(?:'s|\b(?:is|are|was|were|isn't|aren't|wasn't|has|have|hasn't|will|won't|looks?|got|just|starts|started|opens|opened|closes|closed|said|says|can|can't|needs?|broke|died|goes|came|comes|did|does|didn't|doesn't|went|feels?|hurts?|sucks?|crashed))\b.*\w|"
    r"when (?:are|is|do|does|did|will|can|should|was|were) .*\w|(?:if|when) (?:you|we|i|they|he|she)\b.{12,}|"
    r"on (?:my|the|our) way\b.*|in (?:a |the |my )?(?:meeting|class|car|traffic|bed|line|office|gym|shower|middle)\b.*|at (?:work|home|school|lunch|dinner|practice|the (?:store|gym|office|airport|house|beach|course|range|bank|doctor)|my (?:desk|parents'?|mom's|dad's|house|place))\b.*|for real\b.*", re.I)
PEOPLE = r"(?:(?i:mom|mama|mommy|dad|daddy|grandma|grandpa)|(?i:my) (?:mom|dad|brother|sister|girlfriend|boyfriend|wife|husband|roommate|boss)|[A-Z][\w'\-]+(?: (?!I\b|I'|That|Saying|About|The|It|On|At|To|And|Please|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Tomorrow|Today|Tonight|Happy|Good|Merry|Can\b|Are|Do\b|Did|What|When|Where|Why|How|Let|Don|Just|Yes|Yeah|No\b|Ok|Hey|Hi\b|Hello|Sorry|Thank|Call\b|Bring|We\b|He\b|She\b|They|My\b|Your|If\b|Is\b|Was\b|Will you|Would|Could|Should|Congrat|Love\b|Miss\b|Ask\b|Tell\b|Back\b|Running|Almost|Still|Never|Maybe|This|There|Here)[A-Z][\w'\-]+)?)"


def more_of_your_mac(text):
    # desktops, screens and slides
    match = full(r"(?:(?:go|move|switch|swipe|slide|jump|flip|take me)(?: me)?(?: (?:over|to|one|a))* )?(?:the |my )?(?P<w>next|previous|last|other)(?: full screen)? (?:desktop|space|workspace)|(?:go|move|switch|slide|jump)(?: (?:over|to|one|a|the))* (?:desktop|space|workspace)(?: (?:to the )?(?P<d>left|right|over))|swipe (?P<s>left|right)", text)
    if match:
        back = (match["w"] or "").lower() in ("previous", "last") or (match["d"] or "").lower() == "left" or (match["s"] or "").lower() == "right"
        return "space", -1 if back else 1
    if full(rf"(?:put|move|throw|send|slide|drag|push|take|get|bring|swap)(?: (?:{IT}|{THE}window))?(?: {WINDOW})?(?: (?:over|back))?(?: (?:on|to|onto|over to))? (?:my |the )?(?:other|second|next|external|big|bigger|main|laptop) {SCREENS}|(?:switch|swap) {SCREENS}s", text):
        return "window", ("other screen", None)
    if full(rf"(?:put|move|snap|throw|stick|send|drag|slide)(?: (?:{IT}|{THE}window))?(?: over)? (?:on|to|onto|in) (?:the )?(?:other|opposite) (?:half|side)(?: of (?:the|my) (?:screen|monitor|display|desktop))?", text):
        return "window", ("other side", None)
    if full(r"(?:swap|switch|flip|trade)(?: around)? (?:these|those|the|my|both)(?: two)?(?: windows| sides| places)?(?: windows)?(?: around)?|(?:swap|switch|trade) (?:sides|places|windows)(?: with each other)?", text) and re.search(r"window|sides|places", text, re.I):
        return "window", ("swap", None)
    match = full(r"(?:(?:go|skip|move|jump)(?: (?:to|back))* )?(?:the )?(?P<w>next|previous|last) (?:slide|page)|(?:go )?back (?:a|one) (?:slide|page)", text)
    if match and SLIDES.search(FRONT["app"] + " " + FRONT["page"]):
        return "key", "right" if (match["w"] or "").lower() == "next" else "left"
    # reading along without touching anything
    match = full(rf"(?:just )?(?:slowly|gently) {SCROLL_WORD}(?: (?P<w>down|up))?(?P<w2>)", text) or full(rf"(?:please |start |keep |just |can you )*(?:auto[\s\-]?)?{SCROLL_WORD}(?:ing)?(?: (?:the|this|that) {PAGE})?(?: (?P<w>down|up))?(?: (?:slowly|slow|gently|nice and slow|by itself|on its own|automatically|continuously|for me while i read|while i read|really slow|very slowly|super slow))+(?: (?P<w2>down|up))?", text) or full(rf"(?:start |turn on |do )?(?:an? )?auto[\s\-]?{SCROLL_WORD}(?: (?P<w>down|up))?(?P<w2>)", text) or full(rf"{SCROLL_WORD}(?: (?P<w>down|up))?(?P<w2>) (?:until|till) i (?:say|tell you to) stop", text)
    if match:
        return "scroll", ("up" if "up" in ((match["w"] or "").lower(), (match["w2"] or "").lower()) else "down", "slowly")
    if full(rf"(?:stop|quit|end|pause) (?:the )?(?:auto[\s\-]?)?{SCROLL_WORD}(?:ing)?", text):
        return "scroll", ("down", "stop")
    # tabs
    if full(r"(?:close|shut|get rid of|kill|lose|clear)(?: out)? (?:(?:all|every one)(?: of)? )?(?:the |my |these |those )?other tabs?(?: (?:but|except|besides|other than)(?: for)? (?:this|the one i'm on|the current)(?: (?:one|tab|page))?)?|(?:close|shut|kill|get rid of)(?: out)? every other tab|close(?: out)?(?: of)? everything else|close(?: out)?(?: of)? (?:every(?:thing| ?(?:one|tab|other tab))?|all(?: (?:of )?(?:the |my )?(?:other )?tabs)?)(?: else)?(?: (?:but|except|besides|other than)(?: for)? (?:this|the one i'm on|the current)(?: (?:one|tab|page))?)", text):
        return "browser", "close others"
    if full(rf"(?:duplicate|clone) (?:{IT}|{THE}(?:tab|page))(?: in (?:a|another) (?:new )?tab)?|copy (?:this|the) tab|open (?:{IT}|{THE}(?:page|site|same (?:page|tab)))(?: again)? in (?:a|another) (?:new |separate |different )?tab|another tab (?:of|with|for) (?:this|the same (?:page|thing))", text):
        return "browser", "duplicate"
    if full(r"close (?:out )?(?:all|every one|both|the whole lot)(?: (?:of )?(?:the |my |these |those |our )?(?:open |safari )?tabs)|close every (?:single )?tab", text):
        return "refuse", "That would close everything. Say \"close the other tabs\" to keep just this one."
    # the clipboard
    if full(r"(?:what(?:'s| is| did i)|read(?: me)?|show(?: me)?|tell me what's|say)(?: (?:just )?(?:on|in|copy|copied))?(?: (?:my|the))? ?(?:clip ?board)?(?: (?:to me|out loud))?", text) and re.search(r"clip ?board|did i (?:just )?cop", text, re.I) or full(r"what did i (?:just )?copy|read (?:me )?what i (?:just )?copied", text):
        return "read", "clipboard"
    if full(r"(?:clear|empty|wipe|erase) (?:my |the )?clip ?board", text):
        return "clipboard", "clear"
    # what's playing
    if full(r"who(?:'s| is) (?:this|that)(?: right now)?", text) and not about_music():
        return None  # somebody on the page, or in the chat
    if full(r"what(?:'s| is) (?:playing|this song|that song|the name of (?:this|that) (?:song|track)|on right now)(?: (?:right now|now|on spotify|called))?|(?:what|which) (?:song|track|music|video) (?:is (?:this|that|it|playing|on)|am i (?:listening to|watching))(?: (?:right now|now|called))?|(?:tell me )?what (?:song|track) (?:this|that|it) is|(?:who (?:sings|is singing|made) (?:this|that)(?: song| track)?|who(?:'s| is) (?:this|that|singing)(?: (?:singing|this|that|song))*|name (?:this|that) (?:song|tune)|what am i (?:listening to|watching))(?: right now)?", text):
        return "playing", None
    if full(r"(?:how much|what's my|check(?: my)?|what is my) (?:free |disk |hard drive )?(?:storage|space|disk space|room)(?: (?:do i have|is|have i got))?(?: (?:left|free|available))?(?: on (?:my|this|the) (?:mac|computer|laptop|drive|hard drive))?", text) and re.search(r"storage|disk|drive|mac|computer|laptop|(?:space|room) (?:do i have |is |have i got )?(?:left|free|available)", text, re.I):
        return "answer", ("storage", "")
    if full(r"(?:what|which) (?:apps?|programs?|applications?) (?:are|do i have) (?:open|running)(?: right now)?|(?:list|show|tell me)(?: me)? (?:all )?(?:my |the )?(?:open|running) (?:apps|programs)|what do i have (?:open|running)", text):
        return "answer", ("apps", "")
    # Claude's chats
    match = full(r"(?:(?:start|open|make|create|begin|give me|get me|go to|pull up|i need|i want|switch to)(?: up)? )?(?:a |an )?(?:brand )?(?:new|fresh|blank|another) (?:claude )?(?:chat|conversation)(?: (?:in|with|on) claude)?(?: window)?(?:[\s,:]+(?:and then|and|then)?\s*(?P<q>(?:ask|tell|say|send|type|have)\b.+))?", text) or full(
        r"(?:in|on|with|using) (?:a |an )?(?:brand )?(?:new|fresh|another|separate) (?:claude )?(?:chat|conversation)(?: (?:in|with|on) claude)?[\s,:]+(?P<q>.+)", text) or full(r"ask claude (?:in|on) (?:a |an )?(?:new|fresh|separate|another) (?:chat|conversation)[\s,:]+(?P<q>.+)", text)
    if match:
        question = re.sub(r"^(?:(?:ask|tell|have)(?: claude)?(?: (?:to|that))?|say|send|type)\b[\s,:]*", "", match["q"] or "", flags=re.I)
        return "new chat", question[:1].upper() + question[1:]
    # texts, ready for you to send
    match = re.match(
        rf"^(?i:send (?:a |an )?(?:text|message|imessage)(?: message)? to|send|text|imessage|message|shoot(?: a text to)?)\s+(?P<w>{PEOPLE})(?P<t> (?i:a|an) (?i:text|message|imessage))?"
        r"(?:[\s,:]+(?i:(?:and )?(?:saying|say|that says|tell(?:ing)? (?:her|him|them)|let (?:her|him|them) know)(?: that)?|that))?[\s,:]+(?P<m>\S.*)$", text)
    if match and re.match(r"(?:and|&) (?:my |the )?[A-Za-z][\w']+ (?:that|saying|to say|know)\b|(?:and|&) (?:my (?:mom|dad|girlfriend|boyfriend|wife|husband|brother|sister|friend)|mom|dad|(?-i:[A-Z][a-z]+))\b", match["m"], re.I) and not re.match(r"and (?:I|let)\b", match["m"]):
        return None  # "text Kyle and Katie": one text can only be got ready for one person, so Claude helps with that
    if match and re.match(r"(?:send|shoot)\s+(?!a\b|an\b)", text, re.I) and not match["t"]:
        match = None  # "send Kyle the memo" is for Claude
    a_ticker = match and re.fullmatch(r"(?P<a>\S+) (?P<b>\S+)", match["w"])
    if a_ticker and re.match(r"(?:is|are|was|looks?|just|went|hit|dropped|ripped|closed|opened|ran|got|has|did|broke)\b", match["m"], re.I) and a_ticker["a"].lower() != "my" and __import__("commands").one_market(a_ticker["b"]):  # "text Sam Nvidia is up five percent"
        match = {"w": a_ticker["a"], "m": f"{a_ticker['b']} {match['m']}", "t": match["t"]}
    if match and A_WHOLE_MESSAGE.match(match["m"]) and len(match["m"].split()) <= 60:
        said = match["m"].strip()
        return "text", (re.sub(r"^my ", "", match["w"]), said[0].upper() + said[1:])
    if match and not re.match(r"(?:about|back|when|if|the|my|for|with|on|in|at|analysis|processing|size|box|field|color|message|thread)\b", match["m"], re.I) and len(match["m"].split()) <= 60:
        said = match["m"].strip()
        if FRONT["page"].startswith("http") and full(r"(?:this|the|that) (?:link|page|article|video|site|website|recipe|chart|url|post|story|clip|song|listing)", said):
            said = "<this page>"
        asks = re.match(r"(?:(?:and|then|to)[\s,]+)*ask(?:ing)?\b[\s,]*(?P<q>.+)", said, re.I)
        if asks:  # "text Casey and ask if he's coming"
            said = questions.to_them(asks["q"])
        else:
            said = questions.and_then(said)
        if not said or re.search(r"\band (?:to )?(?:my )?(?:mom|dad|brother|sister|girlfriend|boyfriend|wife|husband|(?-i:[A-Z][a-z]+)) (?:too|2|as well|the same(?: thing)?)[.!]*$", said, re.I):
            return None  # Claude can write that one, or there are two people to text
        return "text", (re.sub(r"^my ", "", match["w"]), said[0].upper() + said[1:])
    match = not CLAUDE_APP.search(FRONT["app"]) and re.match(rf"^(?i:(?:(?:can|could) you |please |go )*ask)\s+(?P<w>{PEOPLE})(?i:[\s,]+(?P<q>(?:if|whether|to|what|when|where|who|why|how|which)\b.+))$", text)
    if match and not re.match(r"(?:claude|shannon|siri|google|chat ?gpt|alexa|gemini|copilot|grok|reddit|youtube)\b", match["w"], re.I):
        said = questions.to_them(match["q"])
        if said:
            return "text", (re.sub(r"^my ", "", match["w"]), said)
    match = re.fullmatch(rf"(?i:(?:(?:can|could) you |please |i (?:need|want) to )*)(?:(?i:(?:send|shoot|write|start|open|compose|drop) (?:a |an |another |the )?(?:new )?(?:text|message|imessage)(?: message)?(?: conversation| thread)? (?:to|with|for))\s+(?P<w>{PEOPLE})|(?i:send|shoot|write|drop)\s+(?P<w2>{PEOPLE})\s+(?i:(?:a |an |another )?(?:quick )?(?:text|message|imessage)(?: message)?))(?i: (?:please|now|real quick|for me))*", text)
    who = match and (match["w"] or match["w2"])
    if who and not re.match(r"(?:it|this|that|them|him|her|me|you|us|everyone|everybody|someone|somebody|claude|the|my (?!mom|dad|girl|boy|wife|husband|brother|sister|friend|boss|advisor|manager|roommate|uncle|aunt|grand|cousin|son|daughter))\b", who, re.I) and not CLAUDE_APP.search(FRONT["app"]):
        return "text", (re.sub(r"^my ", "", who), "")
    if A_CHAT.search(FRONT["app"]) and full(r"(?:(?:ok(?:ay)?|yes|yeah|yep|yup|sure|now|go ahead(?: and)?|please|alright|all right|perfect|good|great|looks good|and|you can|just) ?)*(?:send|fire|shoot)(?: (?:it|this|that|(?:the|that|my|this) (?:text|message|imessage|e-?mail|reply|one)))?(?: (?:off|now|please|for me|to (?:her|him|them)))*", text):
        return "refuse", "Sending is yours to do. The send button is at the top." if re.search(r"mail|outlook", FRONT["app"], re.I) else "Sending is yours to do. Press Return and it goes."
    open_texts = re.fullmatch(rf"(?i:(?:(?:can|could) you |please )*(?:text|message|imessage|reply to|respond to|answer|text back))\s+(?P<w>{PEOPLE})(?i:(?:'s)? (?:back|text|message|texts|messages))?(?i: (?:please|now|real quick))*", text)
    if open_texts and not re.match(r"(?:it|this|that|them|him|her|me|you|us|everyone|everybody|someone|back|messages?|support|the|my (?!mom|dad|girl|boy|wife|husband|brother|sister|friend|boss|advisor|manager|roommate|uncle|aunt|grand|cousin|son|daughter))\b", open_texts["w"], re.I) and (not re.match(r"answer|reply|respond", text, re.I) or not FRONT["page"].startswith("http") and not CLAUDE_APP.search(FRONT["app"])):
        return "text", (re.sub(r"^my ", "", open_texts["w"]), "")
    match = re.match(rf"^(?i:text|send|message)\s+(?i:it|this|that|(?:this|the|that)\s+(?:link|page|article|video|site|recipe|chart|url))\s+(?i:to|over to)\s+(?P<w>{PEOPLE})(?i:\s+in (?:a text|messages))?$", text)
    match = match or re.match(rf"^(?i:text|message|send)\s+(?P<w>{PEOPLE})\s+(?i:(?:the |a )?(?:link|url|address)(?: (?:to|for|of) (?:this|the)(?: (?:page|article|video|site|recipe|chart))?)?|this (?:link|page|article|video|site|recipe|chart|url))$", text)
    if match and (re.match(r"text|message", text, re.I) or re.search(r"\b(?:link|url)\b|in (?:a text|messages)$", text, re.I)):
        return "text", (re.sub(r"^my ", "", match["w"]), "<this page>")
    # Shannon itself
    if full(r"(?:restart|reboot|reload|relaunch)(?: yourself)?(?: shannon| yourself)|(?:shannon )?(?:restart|reload) yourself", text):
        return "restart", None
    # the Mac's own Shortcuts
    match = full(r"(?:run|start|do|use|trigger|play)(?: (?:my|the|a))? (?P<n>[\w' ]{2,40}?) (?:apple |siri |mac )?shortcut|(?:run|start|use|trigger) (?:the |my )?(?:apple |siri |mac )?shortcut (?:called |named )?(?P<n2>.+)", text)
    if match:
        return "apple shortcut", (match["n"] or match["n2"]).strip()
    return None


WRITES = re.compile(r"\bnotes\b|textedit|pages|\bword\b|obsidian|\bmail\b|outlook|mobilesms|messages|stickies|reminders|keynote|numbers|excel|powerpoint|discord|slack|notion|\bbear\b|craft|ulysses|scrivener|drafts", re.I)  # apps you write in
WRITES_ONLINE = re.compile(r"^https?://(?:docs\.google\.com/(?:document|presentation|spreadsheets)|(?:www\.)?notion\.so|[\w.-]*(?:office|sharepoint|live)\.com/.*(?:doc|word|edit)|mail\.google\.com/.*compose)", re.I)
TIMES = rf"(?: (?P<n>{NUMBER}|a couple(?: of)?|a few|couple|few) (?:more )?times| (?P<twice>once|twice|thrice))"
MARKS = {"period": ".", "full stop": ".", "dot": ".", "comma": ",", "question mark": "?", "exclamation point": "!", "exclamation mark": "!", "colon": ":", "semicolon": ";", "semi colon": ";", "dash": " - ", "hyphen": "-", "space": " ", "apostrophe": "'", "quote": '"', "quotation mark": '"', "slash": "/", "percent sign": "%", "dollar sign": "$", "ampersand": "&", "asterisk": "*", "hashtag": "#", "at sign": "@", "open parenthesis": "(", "close parenthesis": ")", "bullet": "\u2022 "}
LAYOUTS = (  # how it looks: (what you'd call it, the command in Notes' and Pages' menus, the key in Google Docs)
    (r"(?:a )?(?:bullet(?:ed)?|bullet[ -]?point(?:ed)?)(?: list)?|bullets|bullet points|(?:a )?list of bullets", "bulleted list", "docs bullets"), (r"(?:a )?number(?:ed)? list|numbers|numbered", "numbered list", "docs numbers"), (r"(?:a )?check ?list|checkboxes|check boxes|(?:a )?to-?do list", "checklist", "docs checklist"),
    (r"(?:a |the )?title", "title", ""), (r"(?:a )?(?:head(?:ing|er|line)|section title)", "heading", "docs heading"), (r"(?:a )?(?:sub ?head(?:ing|er)|sub ?title)", "subheading", "docs subheading"), (r"(?:normal|regular|body|plain)(?: text)?", "body", "docs normal"),
    (r"all caps|(?:all )?(?:upper ?case|capitals|capital letters|caps)", "make upper case", ""), (r"(?:all )?(?:lower ?case|small letters)", "make lower case", ""), (r"title case|capitalized", "capitalize", ""), (r"centered|in the (?:center|middle)", "center", "docs center"),
)


def how_many(match):
    said = (match["n"] or match["twice"] or "one").lower()
    return {"once": 1, "twice": 2, "thrice": 3, "a couple": 2, "a couple of": 2, "couple": 2, "a few": 3, "few": 3}.get(said) or int(number(said) or 1)


def writing(text):
    """Editing where you write: keys pressed more than once, moving line by line, copying part of it, marks, dates and how it looks."""
    if not FRONT["app"] or CLAUDE_APP.search(FRONT["app"]):
        return None
    online = bool(WRITES_ONLINE.search(FRONT["page"]))
    here = online or not FRONT["page"].startswith("http") and bool(WRITES.search(FRONT["app"]))
    match = full(rf"(?:press|hit|push|tap|do) (?:the )?(?P<k>enter|return|tab|space ?bar|space|escape|esc|(?:down|up|left|right)(?: arrow)?|backspace|delete)(?: (?:key|button))?{TIMES}", text) or here and full(rf"(?P<k>backspace|undo|redo)(?: (?:it|that))?{TIMES}", text) or here and full(rf"(?:press |hit |push |tap )?(?:the )?(?P<k>backspace|delete)(?: (?:key|button))?(?P<n>)(?P<twice>)", text)
    if match and 1 <= how_many(match) <= 40:
        key = match["k"].lower().split()[0]
        key = {"return": "enter", "spacebar": "space", "esc": "escape", "backspace": "delete letter", "delete": "delete letter"}.get(key, key)
        if key != "delete letter" or here:
            return "key", (key, how_many(match)) if how_many(match) > 1 or key == "delete letter" else key
    match = full(rf"(?P<k>undo|redo) (?:the |my )?last (?:{COUNT} )?(?:things?|changes?|steps?|edits?|ones?)(?: i did)?", text)
    if match:
        many = {"couple": 2, "couple of": 2, "few": 3}.get((match["n"] or "").lower()) or int(number(match["n"] or "one") or 1)
        return "key", (match["k"].lower(), min(many, 40)) if many > 1 else match["k"].lower()
    if not here:
        return ("steps", [("key", "select all"), ("key", "copy")]) if full(r"copy (?:everything|all of (?:it|this)|the whole (?:page|thing|article)|all the text)(?: on (?:this|the) page)?", text) else None
    match = full(rf"(?:go|move|jump|get|take me)(?: (?:back|the cursor|me))* (?P<w>up|down|left|right)(?: (?:{COUNT}|a|one) (?P<t>lines?|rows?|spaces?|characters?|letters?))", text) or full(rf"(?:go|move|jump) (?:to the )?(?P<w>next|previous) (?P<t>line)(?P<n>)", text)
    if match:
        many = {"couple": 2, "couple of": 2, "few": 3}.get((match["n"] or "").lower()) or int(number(match["n"] or "one") or 1)
        way = {"next": "down", "previous": "up"}.get(match["w"].lower(), match["w"].lower())
        if (way in ("up", "down")) == match["t"].lower().startswith(("line", "row")):
            return "key", (way, min(many, 60)) if many > 1 else way
    match = full(r"(?:go|jump|move|get|take me|put the cursor|move the cursor)(?: (?:all the way|back|me|right))*(?: (?:to|at))? (?:the )?(?:very )?(?P<w>end|start|beginning|top|bottom)", text)
    if match:
        return "key", "text end" if match["w"].lower() in ("end", "bottom") else "text start"
    if full(r"(?:delete|erase|remove|get rid of|take out) (?:the |that |my )?last line", text):
        return "key", "delete line"
    if full(r"(?:take out|get rid of|lose|drop|remove) (?:the |that |my )?last word", text):
        return "key", "delete word"
    match = full(r"(?P<v>copy|cut) (?:(?P<all>everything|all of (?:it|this|that)|the whole thing|it all|all the text|the whole (?:note|page|document|doc|thing))|(?:the |this |that |my )?(?:whole |entire |current |last )?(?P<t>line|paragraph|word))", text)
    if match:
        part = ("key", "select all") if match["all"] else ("key", ("select word", 1)) if match["t"].lower() == "word" else ("key", f"select {match['t'].lower()}")
        return "steps", [part, ("key", match["v"].lower())]
    if full(r"(?:clear|delete|erase|wipe|remove)(?: out)? (?:it all|all of (?:it|this)|everything|the whole (?:thing|note|document|doc|page)|all the text)", text):
        return "refuse", "That's everything you've written here, so it's yours to do: say \u201cselect all\u201d, then press Delete."
    match = full(rf"(?:add|put|type|insert)(?: in)? (?:an? |another |the )?(?P<m>{'|'.join(MARKS)})(?: (?:here|there|at the end|in there|after that|after it))?", text)
    if match:
        return "type", MARKS[match["m"].lower()]
    match = full(rf"(?:make|turn|format|change|set|start|add|insert|create|put|use)(?: (?:{IT}|{THE}(?:text|selection|line|paragraph|list)|all of (?:it|this)))?(?: (?:a|an|in|into|to|as|with))*(?: new)? ?(?P<l>{'|'.join(ask for ask, _, _ in LAYOUTS)})(?: (?:please|here|for me|with (?:it|this|that)))*", text) or full(rf"(?P<c>capitali[sz]e|cent(?:er|re)|uppercase|lowercase) (?:{IT}|{THE}(?:text|selection|line|title|word)|all of (?:it|this))(?P<l>)", text)
    if match:
        said = {"cap": "capitalized", "cen": "centered", "upp": "uppercase", "low": "lowercase"}[match["c"].lower()[:3]] if match.groupdict().get("c") else match["l"]
        _, name, key = next(one for one in LAYOUTS if full(one[0], said))
        if online and "docs.google.com/document" in FRONT["page"]:
            return ("key", key) if key else None
        return ("menu", ("", name)) if not online else None
    return None


NOW = re.compile(r"(?:type|insert|put|write|enter|add)(?: in| down)? (?:the |today's |current |in the |in today's )*(?P<w>date|time)(?: and (?:the )?(?P<w2>date|time))?(?: (?:here|there|right here|in here|in there|for me|now|at the (?:top|end)))*", re.I)


def the_date(text):
    """"Type today's date" types it out, wherever the cursor is."""
    match = NOW.fullmatch(text) if FRONT["app"] else None
    if not match:
        return None
    now = datetime.now()
    each = {"date": f"{now:%B} {now.day}, {now.year}", "time": f"{now.hour % 12 or 12}:{now:%M} {'AM' if now.hour < 12 else 'PM'}"}
    words = "type", " ".join(each[part.lower()] for part in (match["w"], match["w2"]) if part)
    place = re.search(r"at the (top|end)\b", text, re.I)
    return ("steps", [("key", "text start" if place[1].lower() == "top" else "text end"), words]) if place and not CLAUDE_APP.search(FRONT["app"]) else words


def moving_the_cursor(text):
    """"Go to the end of the line", "delete the last three words". Only where you can type."""
    if not FRONT["app"] or CLAUDE_APP.search(FRONT["app"]):
        return None
    match = full(r"(?:go|jump|move|get|put the cursor)(?: (?:back|the cursor|me))*(?: (?:to|at))? (?:the )?(?P<w>end|start|beginning|top|bottom) of (?:the |this |my )?(?P<t>line|sentence|paragraph|document|doc|note|file|text|email|message)", text)
    if match:
        last = match["w"].lower() in ("end", "bottom")
        small = match["t"].lower() in ("line", "sentence", "paragraph")
        return "key", (("line end" if last else "line start") if small else ("text end" if last else "text start"))
    match = full(rf"(?P<v>select|highlight|delete|erase|remove|backspace)(?: (?:the|that|my))?(?: (?:last|previous))?(?: {COUNT})? (?P<t>words?|characters?|letters?)", text)
    if match and (match["n"] or re.search(r"\b(?:last|previous|that)\b", text, re.I)):
        many = {"couple": 2, "couple of": 2, "few": 3}.get((match["n"] or "").lower()) or number(match["n"] or "one") or 1
        kind = "word" if match["t"].lower().startswith("w") else "letter"
        if 1 <= many <= 60:
            return "key", (("select " if re.match(r"select|highlight", text, re.I) else "delete ") + kind, int(many)) if many > 1 or kind == "letter" or re.match(r"select|highlight", text, re.I) else "delete word"
    match = full(r"(?P<v>select|highlight|delete|erase|remove|clear) (?:the |this |that |my )?(?:whole |entire |current )?(?P<t>line|paragraph)(?: i'm on)?", text)
    if match:
        return "key", ("select " if re.match(r"select|highlight", text, re.I) else "delete ") + match["t"].lower()
    match = full(rf"(?:make (?:{IT}|{THE}(?:text|selection|word)) )?(?P<k>italics?|italici[sz]ed?|underlined?)(?: (?:{IT}|{THE}(?:text|selection|word)))?", text)
    if match:
        return "key", "italic" if match["k"].lower().startswith("ital") else "underline"
    return None


# ---------------------------------------------------------------- filling in the details

def with_details(phrase, text):
    """Puts the amount you said into a plain phrase: "skip ahead 10 seconds" with "bump it forward half a minute" -> "skip ahead half a minute"."""
    size = {"lot": " a lot", "little": " a little"}.get(size_of(text), "")
    length = re.search(LENGTH, text, re.I)
    if phrase in ("skip ahead 10 seconds", "go back 10 seconds", "set a timer for 10 minutes"):
        way = phrase.rsplit(" ", 2)[0]
        return f"{way} {length.group()}" if length else phrase if phrase[:3] != "set" else ""
    if phrase in ("turn it up", "turn it down"):
        level = re.search(rf"(?P<by>\bby )?\b(?P<n>{NUMBER})\s*(?P<p>percent|%)?", text, re.I)
        if level and (level["by"] or level["p"] or re.search(r"\b(?:to|at)\b", text, re.I)) and (number(level["n"]) or 0) > 1:
            return f"volume {phrase.split()[-1]} by {level['n']} percent" if level["by"] else f"set the volume to {level['n']} percent"
        return phrase + size
    if phrase in ("scroll down", "scroll up"):
        many = re.search(MANY, text, re.I)
        return f"{phrase} {many.group()}" if many else f"{phrase} half a page" if re.search(r"\bhalf\b", text, re.I) else phrase + size
    if phrase in ("zoom in", "zoom out"):
        return phrase + (size if size == " a lot" else "")
    if phrase in ("brightness up", "brightness down"):
        return phrase + size
    if phrase in ("speed up the video", "slow down the video"):
        rate = re.search(r"\b(?P<n>\d(?:\.\d+)?|one and a half|one point five|double|twice|normal|regular|half)\b(?= ?(?:x|times|the|speed|$))", text, re.I)
        return f"play it at {rate['n']} speed" if rate else phrase + size
    return phrase


# ---------------------------------------------------------------- all together


LET_US = r"(?:(?:can|could|will) (?:you|we) |let's |please |i (?:want|need) to |i'd like to )*"
VOICE_TEST = (  # "test my voice", "do a voice test". "How do I train my voice?" is a question for Claude
    rf"{LET_US}(?:(?:test|check|try out) my voice|test how well you (?:hear|understand|know) me|(?:(?:do|run|start|take|give me|try|begin|repeat|redo) )?(?:a |the |another |my )?voice test)(?: (?:again|now|please))*")
LEARN_VOICE = (  # the long one: "learn my voice", "do my voice training"
    rf"{LET_US}(?:(?:(?:keep|start|continue|go on) )?(?:learn(?:ing)?|get(?:ting)? to know|get(?:ting)? used to|study(?:ing)?|train(?:ing)?(?: on)?|practi[cs](?:e|ing)(?: with)?|calibrat(?:e|ing)(?: to)?) my voice|learn (?:how i (?:talk|speak|sound)|to understand me)"
    r"|(?:(?:do|run|start|give me|try|begin|continue|resume|keep going with|go on with|finish) )?(?:the |my |another |some )?voice (?:training|practice))(?: (?:again|now|please))*")
HARD_ONES = rf"{LET_US}(?:(?:do|start|give me|try|continue|resume|keep going with|go on with|finish|read|go through|show me) )?(?:the |my |some |more )?(?:hard|difficult|complicated|tricky) (?:ones|list|words|names|lines|stuff|things)(?: (?:again|now|please))*"


def control(text, apps=lambda name: None, by_name=False):
    text = re.sub(r"\s+", " ", text.replace("’", "'")).strip(" ,.?!")
    text = re.sub(rf"^((?:{SCROLL_WORD}|go|jump|get|take me|all the way)\b.{{0,20}}\bto the (?:very )?)(?:button|bottoms|bottle|baton)$", r"\1bottom", text, flags=re.I)  # nobody scrolls to "the button"
    if not text or len(text.split()) > 60:
        return None
    if FREE_FLOW.fullmatch(text.strip(" ,.!?")):
        return "flow", True
    if full(r"(?:quit|exit|stop|close|turn off|shut down)(?: listening)? shannon|(?:turn|shut) yourself (?:off|down)|stop listening(?: shannon)?|(?:goodbye|bye|bye bye)[\s,]+shannon", text) or by_name and full(r"(?:quit|exit|stop listening|turn (?:yourself )?off|go to sleep|goodbye|that(?:'s|'ll be| will be) (?:all|it)(?: for (?:now|today|tonight))?|(?:you're|you are|i'm|i am) (?:all )?done(?: for (?:now|today|tonight|the (?:day|night)))?|take a break|shut (?:yourself )?(?:down|off)|(?:you can |go ahead and )?(?:stop|rest|go|sleep|go to sleep|turn off|shut down)(?: now| for (?:now|today|tonight|the night))?)", text) and not full(r"(?:go|stop)", text) or full(
            r"(?:(?:ok(?:ay)?|alright|all right|well|so)[\s,]+)*shannon[\s,]+(?:goodbye|bye|that's all|you can stop now)", text):
        return "quit shannon", None
    if FRONT["app"] and not CLAUDE_APP.search(FRONT["app"]) and full(r"(?:shannon )?help|what (?:can|do) you do|what (?:all |else )?can i (?:say|ask(?: you)?|do with (?:you|this|shannon))|(?:show|list|tell me)(?: me)?(?: all)? (?:the|your|shannon's) commands|what are (?:the|your|shannon's) commands|how do i use (?:you|this|shannon)", text):
        return "help", None
    if by_name and full(r"(?:i need |can you )?help(?: me(?: out)?)?|i'm (?:stuck|lost|confused)|(?:show|tell) me (?:what|everything|all the things|the things|how to use)(?: all)? ?(?:you|i)?(?: can| could)?(?: (?:do|say|ask))?(?: you)?|what (?:all |else )?(?:can|do) (?:you|i) (?:do|say)|(?:show|list|tell me)(?: me)?(?: all)?(?: the| your)? commands|what are (?:the|your) commands", text) or full(r"what can shannon do|(?:show|list)(?: me)? (?:the )?shannon commands|shannon help", text):
        return "help", None
    if full(r"(?:run|do|start|give yourself) (?:a |another )?(?:shannon )?(?:check ?up|self[\s-]?test|system check)", text) or by_name and full(r"(?:test|check) (?:yourself|everything)", text):
        return "checkup", None
    if full(VOICE_TEST, text) and (by_name or not CLAUDE_APP.search(FRONT["app"])):
        return "voice test", None
    if full(LEARN_VOICE, text) and (by_name or not CLAUDE_APP.search(FRONT["app"])) or by_name and full(HARD_ONES, text):
        return "voice test", "all"
    if full(r"(?:can you |could you |please )*(?:(?:make|get|speed) shannon(?: up| run| go| listen| work)?(?: (?:a lot|much|even|way))?(?: (?:faster|quicker))?|speed up shannon)(?: please)?", text) and re.search(r"faster|quicker|speed", text, re.I) or \
            by_name and full(r"(?:can you |could you |please )*(?:(?:make yourself|get|go|be|run|listen|work)(?: (?:a lot|much|even|way|a little|a bit))? (?:faster|quicker)|speed (?:yourself up|up yourself)|(?:use|run on|switch to|turn on) (?:the |my )?(?:graphics (?:chip|card)|gpu|m ?1(?: chip)?|apple chip))(?: please)?", text):
        return "faster", None
    if full(r"(?:can you |could you |please )*(?:(?:connect|hook|link)(?: (?:yourself|shannon))?(?: up)? (?:to|with) claude(?:'s app| app)?|(?:let|help) claude (?:use|control|run|drive) (?:my (?:mac|computer|laptop|screen)|shannon|you|your hands)|give claude (?:your hands|hands|control)|(?:install|open|set up|add) (?:the |your )?(?:(?:claude|shannon) )?extension(?: (?:in|for|to) claude)?)(?: please)?", text) and (by_name or re.search(r"claude|shannon", text, re.I)):
        return "connect", None
    if by_name and full(r"(?:(?:can|could|will) you |please |let's |go ahead and |now )*(?:(?:finish|complete|continue|keep|start|do|finalize|wrap)(?: up)? (?:(?:the )?rest of )?(?:setting (?:(?:up )?(?:yourself|everything|it|shannon)(?: up)?|up)|(?:the |your |my )?(?:setup|set up|installation|install|installing(?: everything)?))|(?:set|get) (?:(?:yourself|everything|it all|the rest|shannon) )(?:all )?(?:set )?up|set up (?:yourself|everything|the rest|shannon)|install (?:everything|the rest|yourself))(?: (?:please|now|for me|on my (?:mac|computer)|with claude|completely|all the way))*|(?:what(?:'s| is| else is| do i have)|is (?:there )?(?:anything|something)(?: else)?|(?:do|did) (?:i|we|you) (?:still )?(?:have|need)(?: anything| something)?) (?:left|remaining|still|else|missing|to)\b.{0,24}\b(?:set ?up|install|setup)(?: (?:for you|still|yet))*|are (?:you|we) (?:all |fully |completely |done |finished )?(?:set ?up|setting up)(?: (?:yet|now|all the way))?", text):
        return "set up", None
    begin = full(r"(?:(?:can|could|will) you |please |always |automatically )*(?P<no>(?:don't|do not|stop|never|quit) )?(?:start(?:ing)?|open(?:ing)?|launch(?:ing)?|run(?:ning)?|turn(?:ing)? on|be on|come(?:ing)? on|load(?:ing)?)(?: (?:yourself|up|automatically|by yourself|shannon|on))* (?:(?:when|whenever|every time|each time|as soon as) (?:i |my (?:mac|computer|laptop) |the (?:mac|computer) )(?:log(?:s)? ?(?:in|on)|sign in|start(?:s)?(?: up)?|turn(?:s)?(?: on)?(?: my (?:mac|computer|laptop))?|boot(?:s)?(?: up)?|restart(?:s)?|open(?:s)? my (?:mac|computer|laptop))|(?:at|on) (?:login|log in|startup|start up|boot))(?: (?:please|automatically|from now on))*", text)
    if begin and (by_name or re.search(r"\b(?:shannon|yourself)\b", text, re.I)):
        return "at login", not begin["no"]
    if by_name and full(r"how (?:fast|quick|slow)(?:ly)? (?:are|were|have) you(?: (?:been|now|today|lately|right now|these days|getting|going|working|running))*|how long (?:do|does|did|are) (?:you|it|things) tak(?:e|ing)(?: you)?(?: (?:to (?:answer|respond|hear me|do (?:things|stuff|it))|lately|now|today))*|(?:what's|what is|show me|tell me) (?:your )?(?:speed|speeds|times|timing|timings)|(?:are|have) you (?:getting|gotten|got|been) (?:any )?(?:faster|quicker|slower)(?: (?:now|lately|today))?", text) or full(r"how (?:fast|quick) is shannon(?: (?:now|today|lately))?", text):
        return "speed", None
    if by_name and full(r"(?:stop|enough|that's enough|quiet|hush|shush|shut up|be quiet|zip it|stop (?:it|that|talking))(?: (?:please|now))?", text) and not VIDEO_PAGE.search(FRONT["page"]):
        return "read", "stop"
    look = showing(text)
    if look:
        return look
    import everyday  # it needs this file too

    for part in (practice, staying_awake, while_talking, answers_shown, more_of_your_mac, the_date, writing, sound, playing, scrolling, browser, aloud, screenshots, timers, reminders, lambda text: everyday.wants(text, apps), system, settings_page, notes, new_folder, files, answers, typing, moving_the_cursor, keys, pressing):
        found = part(text)
        if found:
            return found
    return windows(text, apps)


AGAIN = re.compile(r"^(?:(?:ok|okay|yeah|yes|and|now)[\s,]+)*(?:again|one more(?: time)?|do (?:that|it) again|same again|once more|more|(?:a )?(?:little|bit)(?: bit)? more|(?:some )?more|keep (?:going|scrolling)|continue|further|another|not enough|more than that|(?:a )?little further)$", re.I)
OTHER_WAY = re.compile(r"^(?:(?:ok|okay|no|whoa|oops)[\s,]+)*(?:too much|too far|(?:a )?(?:little|bit)(?: bit)? less|less|(?:the )?other way|back (?:up )?a (?:little|bit)|go back a (?:little|bit)|not that much|undo that)$", re.I)
# With Claude's chat in front, "make it bigger" and "put it on the left" are about what the two of you are working on, unless you name something on your Mac.
ON_YOUR_MAC = re.compile(
    r"\b(?:volume|sound|audio|music|songs?|tracks?|videos?|movie|show|podcast|playlist|windows?|(?<!full )screen|display|desktop|brightness|mac|macbook|computer|laptop|tabs?|page|website|safari|browser|youtube|spotify|netflix|apps?|captions|subtitles|speed|mode on|turn on|switch to|seconds?|minutes?|scroll|"
    r"(?:bright|dark|dim) on (?:here|this)|disturb|notifications?|focus mode|numbers|screenshot|battery|timer|alarm|link|url|louder|quieter|reading|reload|refresh the|bookmark|caffein\w+)\b", re.I)


def about_the_chat(text, found):
    """True when it's more likely meant for Claude than for your Mac."""
    if not CLAUDE_APP.search(FRONT["app"]) or ON_YOUR_MAC.search(text) or re.match(r"(?:play|put on) (?:something|a|another) (?:else|different|new|one)\b", text, re.I):
        return False
    return found[0] in ("window", "hide", "video", "browser", "brightness", "brightness to", "system", "find", "press", "close app", "awake") or found in (("read", "results"), ("read", "page")) and not re.search(r"\b(?:out loud|aloud)\b", text, re.I) or found[0] in ("media", "close", "scroll") and bool(re.search(r"\b(?:it|that|this|one|something|another|different)\b", text, re.I))


REPEATS = {"scroll", "volume", "video", "brightness", "browser", "media", "spotify"}


def again(text, last):
    """"More", "again", "too far": the last thing you did, once more or a bit the other way."""
    text = text.strip(" ,.?!")
    if last and opposite(last) == ("bring back", None) and full(r"(?:(?:no|wait|ok|okay|actually|now|oops)[\s,]+)*(?:(?:bring|put|get) (?:it|that|them|everything)(?: right)? back(?: up)?|(?:bring|put) (?:it|that|them) up again|(?:show|open) (?:me )?(?:it|that|them) again|undo(?: (?:it|that))?|come back|i (?:need|want) (?:it|that|them) back)", text):
        return "bring back", None
    if last and last[0] == "tab" and last[1][0] in ("next", "previous") and full(r"(?:(?:ok|okay|and|now)[\s,]+)*(?:(?:the )?next one|(?:one|another) (?:more|one)|again|keep going|one more)(?: (?:time|over|please))*", text):
        return last
    if not last or last[0] not in REPEATS:
        return None
    kind, value = last
    if kind == "scroll" and value[1] in ("slowly", "faster", "slower"):
        pace = full(r"(?:(?:go|scroll|make it|a (?:little|bit)|a little bit|even|way|that's too|too|much) )*(?P<p>faster|slower|slow|fast)(?: please)?|(?:speed|slow) (?:it )?(?:up|down)", text)
        if pace:
            quicker = re.search(r"\bfaster\b|\btoo slow\b|speed", text, re.I)
            return "scroll", (value[0], "faster" if quicker else "slower")
    far = full(r"(?:(?:no|ok|okay|and|now|keep going)[\s,]+)*(?:all the way|as (?:far|high|low|loud|quiet) as it goes)(?: (?P<w>up|down))?", text)
    if far and kind in ("volume", "scroll", "brightness"):
        up = (far["w"] or "").lower() == "up" if far["w"] else value[0] == "up" if kind == "scroll" else (value if kind == "brightness" else value[1]) > 0
        return kind, ("up" if up else "down", "end") if kind == "scroll" else (16 if up else -14) if kind == "brightness" else ("set", 100 if up else 0)
    if kind == "volume" and value[0] == "set" and 0 < value[1] < 100 and full(r"(?:(?:ok|okay|and|now|just|maybe)[\s,]+)*(?:(?:a )?(?:little|bit|little bit|tad|touch|hair) (?:more|louder|higher|up|less|quieter|lower|down)|(?:more|louder|higher|less|quieter|lower))", text):
        return "volume", ("by", (7 if re.search(r"little|bit|tad|touch|hair", text, re.I) else 15) * (-1 if re.search(r"less|quieter|lower|down", text, re.I) else 1))  # "a bit more", after "volume 50"
    if AGAIN.match(text):
        if kind == "browser" and not str(value).startswith("zoom") or kind == "volume" and value[0] != "by" or kind == "video" and value[0] not in ("skip", "speed") or kind == "media" and value not in ("next", "previous") or kind == "spotify" and value[0] not in ("next", "previous"):
            return None
        if re.search(r"\b(?:little|bit)\b", text, re.I):
            return gentler(last)
        return last
    if OTHER_WAY.match(text) and kind != "spotify":
        turned = opposite(last)
        return gentler(turned) if turned and not re.search(r"other way|undo", text, re.I) else turned
    return None


def opposite(action):
    kind, value = action
    if kind in ("hide", "desktop") or kind == "window" and value[0] == "minimize":
        return "bring back", None
    if kind == "quiet":
        return "media", "play"
    if kind == "scroll":
        return kind, ("up" if value[0] == "down" else "down", value[1])
    if kind == "volume" and value[0] == "by" or kind == "video" and value[0] in ("skip", "speed"):
        return kind, (value[0], -value[1])
    if kind == "brightness":
        return kind, -value
    if kind == "browser" and str(value).startswith("zoom "):
        return kind, value.replace("zoom in", "zoom OUT").replace("zoom out", "zoom in").replace("zoom OUT", "zoom out")
    return None


def gentler(action):
    kind, value = action
    if kind == "scroll":
        return kind, (value[0], 0.4)
    if kind == "volume" and value[0] == "by":
        return kind, ("by", 7 if value[1] > 0 else -7)
    if kind == "video" and value[0] == "skip":
        return kind, ("skip", 5 if value[1] > 0 else -5)
    if kind == "brightness":
        return kind, 1 if value > 0 else -1
    return action
