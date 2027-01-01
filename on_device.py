"""For what no rule covers: the small language model that comes with macOS 27 says it in plain words, and the rules take it from there.

It's Apple's, it's free, it runs on this Mac and nothing leaves it. You agree to its terms once, by typing "sudo fm license" in Terminal, and Shannon finds it by herself.
It never decides what happens. It only says the same thing another way ("get all this junk out of here" -> "close the other tabs"). Every name and number in that has to be
one you said, it can't come up with closing, quitting, texting or buying on its own, and then all the usual rules apply. Anything else goes to Claude, the same as without it.
"""

import os
import re
import threading
import time

import controls
import scripts

TOOL = "/usr/bin/fm"
STATE = globals().get("STATE", {"ready": False, "why": "", "looked": 0.0, "took": 0.0})
SAID = globals().get("SAID", {})  # {what you said, where: what it came to}, so the same thing is right away next time
NOT_THAT = globals().get("NOT_THAT", set())  # what you said "no" to
LONGEST = 4.0  # seconds. Any slower and it's quicker to ask Claude

ANYWHERE = """turn the volume up; turn the volume down; mute; unmute; pause; play; next song; previous song; play NAME on Spotify; play my liked songs
open NAME; go to NAME; quit NAME; hide NAME; switch to the last app; hide everything else; show my desktop; open my downloads; open my last download; open my last screenshot
close this tab; close the other tabs; reopen the last tab; go to the NAME tab; open a new tab; what tabs do I have open
search Google for WORDS; search YouTube for WORDS; search Amazon for WORDS; show me pictures of WORDS; directions to NAME; find a WORDS near me
pull up a chart of NAME; how's the market doing; when does the market open; any red folder news today
what's the weather; what time is it; how's my battery; how much storage do I have left; why is my computer so slow
set a timer for NUMBER minutes; remind me to WORDS; make a note that says WORDS; add WORDS to my grocery list
take a screenshot; turn the brightness up; turn the brightness down; dark mode; light mode; lock my screen; don't let my Mac sleep
put this on the left; put this on the right; make this window bigger; make this window smaller; minimize this; full screen; exit full screen"""
HERE = (  # what else there is where you are: (the page or app, what to say)
    (r"^http", "go back; refresh the page; scroll down; scroll up; scroll to the top; scroll to the bottom; zoom in; zoom out; read this page to me; find the word WORDS; copy the link; reader view; print this; open the first one; click WORDS; next page; what tabs do I have open"),
    (r"youtube\.com|netflix|hulu|twitch", "go back 10 seconds; skip ahead 30 seconds; captions on; captions off; speed it up; slow it down; next video; start it over; like this video; loop this; how much is left; skip to the part about WORDS; show me the comments"),
    (r"tradingview\.com/chart", "5 minute chart; 1 hour chart; daily chart; weekly chart; what's the price; tell me when it hits NUMBER; compare it to NAME; news on this; when do they report; options chain"),
    (r"google\.com/search", "open the second one; show me pictures; show me videos; only from the past week"),
    (r"amazon\.com/s\?", "open the second one; cheapest first; best rated first; what about Walmart"),
    (r"mail\.google\.com", "go to my inbox; go to my drafts; search my email for WORDS; archive this; reply"),
    (r"spotify", "next song; previous song; shuffle; what song is this; add this to my liked songs; play something like this; repeat this song"),
    (r"finder", "make a new folder; sort by date; show this as a list; go up a folder; open the trash"),
    (r"notes", "new note; bold that; undo that; make this a checklist"),
)
EXAMPLES = """I can barely hear this = turn the volume up
get all this other junk out of my way = close the other tabs
ugh I didn't mean to close that = reopen the last tab
I'm sick of this one = next song
get me to the market calendar = any red folder news today
where'd my stuff go = show my desktop
pop open the thing I just downloaded = open my last download
what should I make for dinner = none
why is the market down today = none
help me write something to my boss = none
I think we should go with the second plan = none"""
ASKS = "You turn what somebody said out loud to their Mac into one plain command. Answer with one line from the list, and nothing else. Put their own words where it says NAME, WORDS or NUMBER. If it's a question to talk about, something to write, part of a conversation, or nothing on the list means the same thing, answer: none"

YOURS_OR_CLAUDES = re.compile(  # these never go through it: you send, buy and trade yourself, and thinking is what Claude's for
    r"\b(?:text|texts|e-?mail|e-?mails|message|messages|call|facetime|dial|send|sent|reply|respond|buy|sell|trade|order|book|reserve|pay|purchase|transfer|password|passcode|delete|erase|trash|shut ?down|restart|log ?(?:out|off)|sign ?out"
    r"|explain|write|rewrite|draft|summari[sz]e|compare|analy[sz]e|translate|think|thoughts?|opinion|advice|should i|why|how (?:do|does|did|can|could|would|should|come)|what if|tell me (?:about|more)|help me|ideas?|plan|better|fix|code|essay|homework)\b", re.I)
TAKES_AWAY = re.compile(r"^(?:close|quit|hide|lock|minimize)\b", re.I)
SAYS_SO = re.compile(r"\b(?:clos\w*|shut|quit|kill|exit|rid|hid\w*|lock\w*|minimi[sz]\w*|away|done|finish\w*|lose|ditch|dump|toss|drop|clear|clean\w*|out of|junk|clutter|enough|only|just|but this|except|everything else|others?|gone|bye|leave|leaving|stepping|put down)\b", re.I)
MEANS = {"volume": r"volume|sound|loud\w*|quiet\w*|hear|noise|music|audio|up|down|blast\w*|crank\w*|ear\w*|deaf\w*", "brightness": r"bright\w*|dim\w*|dark\w*|see|screen|light\w*|eyes?|glare", "timer": r"timer|time|minutes?|hours?|seconds?|count\w*|ping|buzz|wake|alert|beep|nudge|holler", "weather": r"weather|outside|out|rain\w*|cold|hot|warm|jacket|umbrella|sun\w*|temp\w*|forecast|snow\w*|storm\w*|degrees"}
SMALL = set("a an the my this that it me to for of on in at and is are i you your up down out some any please now one them those these with".split())


def look():
    """Is it there, and have you said yes to its terms? It's asked again every so often, so it starts working as soon as you have."""
    STATE["looked"] = time.time()
    if not os.path.exists(TOOL):
        STATE.update(ready=False, why="missing")
        return False
    done = scripts.command([TOOL, "available"], seconds=8, capture_output=True, text=True)
    said = f"{done.stdout or ''} {done.stderr or ''}"
    ready = done.returncode == 0 and bool(re.search(r"\bavailable\b", said, re.I)) and not re.search(r"unavailable|not available|license|agree", said, re.I)
    STATE.update(ready=ready, why="" if ready else "license" if done.returncode == 69 or re.search(r"licen[sc]e|agree|terms", said, re.I) else "off" if re.search(r"not ?enabled", said, re.I) else "getting ready")
    return ready


def ready():
    """Doesn't wait: it's checked in the background, and until then the answer is no."""
    if time.time() - STATE["looked"] > (3600 if STATE["ready"] else 300):
        STATE["looked"] = time.time()
        threading.Thread(target=look, daemon=True).start()
    return STATE["ready"]


def worth_asking(text):
    """A short request, and not one for you or Claude."""
    return 2 <= len(text.split()) <= 14 and not YOURS_OR_CLAUDES.search(text)


def choices(front):
    """What it can choose from, where you are now."""
    place = f"{front.get('page') or ''} {front.get('app') or ''}".strip()
    return "\n".join([ANYWHERE, *(more for where, more in HERE if re.search(where, place, re.I))])


def ask(text, front):
    """What it makes of that, as it says it."""
    start = time.time()
    done = scripts.command([TOOL, "respond", "--no-stream", "--instructions", f"{ASKS}\n\nThe list:\n{choices(front)}\n\nExamples:\n{EXAMPLES}"], seconds=LONGEST, input=f"{text} =", capture_output=True, text=True)
    STATE["took"] = time.time() - start
    if done.returncode == 69:
        STATE.update(ready=False, why="license", looked=time.time())
    return (done.stdout or "") if done.returncode == 0 else ""


def tidy(answer):
    """"Close the other tabs." -> "close the other tabs", and "" for none."""
    line = next((line for line in (answer or "").splitlines() if line.strip()), "").strip()
    line = re.sub(r"^.*=\s*", "", line).strip(" \t\"'\u201c\u201d.;*`-")
    return "" if re.match(r"none\b", line, re.I) or len(line.split()) > 14 or re.search(r"\b(?:NAME|WORDS|NUMBER)\b", line) else line


def same(word):
    return re.sub(r"(?:'s|s|ing|ed)$", "", word.lower())


def is_yours(text, plain, front):
    """True when it only says what you said: nothing closes unless you said so, and every name and number in it is yours, with none left out."""
    its_words = {same(word) for word in re.findall(r"[\w']+", re.sub(r"\b(?:NAME|WORDS|NUMBER)\b", " ", choices(front)))} | {same(word) for word in SMALL}
    yours = {same(word) for word in re.findall(r"[\w']+", text)} | set(re.findall(r"\d+", text))
    if any(same(word) not in its_words | yours for word in re.findall(r"[\w']+", plain)):
        return False  # a name you never said
    if TAKES_AWAY.match(plain) and not SAYS_SO.search(text):
        return False
    if any(re.search(rf"\b{about}\b", plain, re.I) and not re.search(rf"\b(?:{words})\b", text, re.I) for about, words in MEANS.items()):
        return False
    told = re.findall(r"(?<!^)(?<![.?!] )\b(?!I\b|I')[A-Z][\w&]+|\b\d[\d,.]*\b", text.strip())
    return all(same(word.strip(".,")) in {same(said) for said in re.findall(r"[\w,.&']+", plain)} for word in told)


def plainer(text, parse):
    """The same request in words Shannon knows, or None. parse says what she'd do with them, and it has to be something."""
    front = dict(controls.FRONT)
    key = re.sub(r"[^\w ]", "", text.lower()).strip(), (front.get("page") or "").split("?")[0], front.get("app")
    if key[0] in NOT_THAT or not ready() or not worth_asking(text):
        return None
    if key not in SAID:
        plain = tidy(ask(text, front))
        SAID[key] = plain if plain and is_yours(text, plain, front) and plain.lower() != key[0] else ""
        for old in list(SAID)[:-300]:
            del SAID[old]
    return SAID[key] if SAID[key] and parse(SAID[key]) else None


def wrong(text):
    """You said no to that one, so it goes to Claude from now on."""
    NOT_THAT.add(re.sub(r"[^\w ]", "", text.lower()).strip())


# ---------------------------------------------------------------- how good it is, for the self-check

GRADED = (  # (what's up, what you say, what it should come to, "" for Claude)
    ("page", "I can't hear a thing", "volume"), ("page", "this is way too loud man", "volume"), ("page", "I need more light on this screen", "brightness"), ("page", "my eyes hurt make everything darker", "dark"), ("page", "get all these other tabs out of my face", "other tabs"), ("page", "oops I needed that tab", "reopen"),
    ("page", "I'm freezing is it cold out", "weather"), ("page", "do I need a jacket", "weather"), ("page", "keep me from forgetting to call the dentist", "remind"), ("page", "jot this down the wifi code is golf", "note"), ("page", "how much juice do I have left", "battery"), ("page", "clear everything so I can see my wallpaper", "desktop"),
    ("page", "start this page over", "refresh"), ("page", "all the way down", "bottom"), ("page", "blow this page up", "zoom in"), ("page", "snag the link to this", "link"), ("page", "give me a picture of what's on my screen", "screenshot"), ("page", "I want this window on the left half", "left"),
    ("video", "I missed what he said", "back"), ("video", "get to the good part", ""), ("video", "I can't understand him put the words up", "captions"), ("video", "this guy talks too slow", "speed"), ("video", "from the top", "start"), ("video", "make it big", "full screen"),
    ("chart", "what's this trading for", "price"), ("chart", "zoom me out to the daily", "daily"), ("chart", "what's Nvidia up to", "Nvidia"), ("spotify", "not feeling this one", "next"), ("spotify", "I love this song save it", "liked"), ("spotify", "what am I listening to", "song is this"),
    ("page", "what do you think about quantum stocks", ""), ("page", "why did rates go up", ""), ("page", "that makes sense thank you", ""), ("page", "I might go golfing Saturday", ""), ("page", "help me study for the Series 65", ""), ("page", "who do you think wins the Super Bowl", ""),
)
FRONTS = {"page": {"app": "com.apple.Safari", "page": "https://www.cnbc.com/", "title": "CNBC"}, "video": {"app": "com.apple.Safari", "page": "https://www.youtube.com/watch?v=x", "title": "A video"}, "chart": {"app": "com.apple.Safari", "page": "https://www.tradingview.com/chart/x/?symbol=NASDAQ%3AIONQ", "title": "IONQ 34.00"}, "spotify": {"app": "com.spotify.client", "page": "", "title": ""}}


def grade(limit=90):
    """(how many it got right, how many it left for Claude, [what it got wrong], seconds for each)."""
    right, left, missed, start, done = 0, 0, [], time.time(), 0
    for place, said, wanted in GRADED:
        if time.time() - start > limit:
            break
        done += 1
        plain = tidy(ask(said, FRONTS[place])) if worth_asking(said) else ""
        plain = plain if plain and is_yours(said, plain, FRONTS[place]) else ""
        if bool(plain) == bool(wanted) and wanted.lower() in plain.lower():
            right += 1
        elif not plain:
            left += 1
        else:
            missed.append(f"{said} = {plain}")
    return right, left, missed, (time.time() - start) / max(1, done), done
