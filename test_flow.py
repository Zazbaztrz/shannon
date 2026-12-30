"""Checks free flow: talking without holding the key. Run: python3 test_flow.py

It uses a pretend room with a clock that only moves while Shannon waits, so a minute of talking takes a moment, and it needs no microphone.
"""

import queue
import re
import sys
import time

import numpy as np

import asking
from pathlib import Path

import commands
import controls
import ears
import flow
import hud
import mac

checked = wrong = 0
SR = flow.SR


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
SCREEN = []  # what's been put on the screen: ("rest", words), ("show", words), ("tell", words) or ("clear",)
hud.rest = lambda words: SCREEN.append(("rest", words))
hud.show = lambda words, seconds=3.0, lines=False: SCREEN.append(("show", words))
hud.tell = lambda words, seconds=None: SCREEN.append(("tell", words))
hud.clear = lambda: SCREEN.append(("clear",))
mac.making_sound = lambda: ROOM["music"]
ROOM = {"music": False}


# ---------------------------------------------------------------- a tap, two taps, or holding it


def key(*moves):
    """What the key's movements come to. moves: (when, True for down)."""
    one = flow.Key()
    return [one.turned(down, when) for when, down in moves]


check("holding it", key((1, True), (3, False)) == ["down", "up"], key((1, True), (3, False)))
check("a tap", key((1, True), (1.1, False)) == ["down", "tap"], key((1, True), (1.1, False)))
check("two taps", key((1, True), (1.1, False), (1.3, True), (1.4, False)) == ["down", "tap", "down", "twice"])
check("two taps, a while apart", key((1, True), (1.1, False), (3, True), (3.1, False)) == ["down", "tap", "down", "tap"])
check("a tap, and then holding it", key((1, True), (1.1, False), (1.3, True), (2.5, False)) == ["down", "tap", "down", "up"])
check("the third tap is a new one", key((1, True), (1.1, False), (1.3, True), (1.4, False), (1.6, True), (1.7, False))[-1] == "tap")
check("holding it, and then a tap", key((1, True), (2.5, False), (2.7, True), (2.8, False))[-1] == "tap")


# ---------------------------------------------------------------- asking for it


def in_front(app="com.apple.Safari", page="https://www.cnbc.com/"):
    controls.FRONT.update(app=app, page=page, title="")


in_front()
for said in ("Free flow.", "Shannon, free flow", "Start free flow", "Go into free flow mode", "Hands free", "Keep listening", "Keep listening to me", "Listen until I say stop", "Let's go free flow", "Turn on free flow please"):
    check(f"asks for it: {said}", commands.parse(said) == ("flow", True), commands.parse(said))
for said in ("Stop listening", "Free throw", "Listen to me", "Is free flow better than holding the key?", "Search for free flow yoga", "How does free flow work", "Play Free Flow by Morgan Wallen"):
    check(f"doesn't ask for it: {said}", commands.parse(said) != ("flow", True), commands.parse(said))


# ---------------------------------------------------------------- who each sentence is for


def hears(*sentences, music=False):
    """What becomes of the last of these, one after another."""
    ROOM["music"], found = music, None
    flow.LEFT.clear()
    asking.NOW.clear()
    for one in sentences:
        found = flow.sentence(one)
    return found


for said in ("Next tab", "Open Notes", "Pull up a chart of Tesla", "Search YouTube for cats", "Pause", "Scroll down", "Shannon, next tab", "What time is it?", "Set a timer for ten minutes", "Go to CNBC and then scroll down", "And then go back"):
    check(f"does: {said}", hears(said)[0] == "do", hears(said))
for said in ("How was your weekend?", "Yeah, I told him that already", "Let me grab my coffee", "He said the meeting's at four", "I don't know, maybe Friday", "That's what she told me", "So anyway, the client called back", "Mm-hmm", "Okay", "Thank you", "Did you see the game last night?", "We should get lunch"):
    check(f"leaves alone: {said}", hears(said)[0] == "no", hears(said))
for said in ("Claude, what's a put spread?", "Hey Claude, summarize this page", "Okay Claude, next tab", "Claude, can you check this?"):
    check(f"for Claude: {said}", hears(said)[0] == "claude", hears(said))
check("your name for her counts for anything", hears("Shannon, what's the best way to hedge this?")[0] == "do", hears("Shannon, what's the best way to hedge this?"))
for said in ("Stop listening", "That's all", "That's all, thanks", "Okay, that's it", "I'm done", "Thanks Shannon", "Stop free flow", "Shannon, stop listening"):
    check(f"ends it: {said}", hears(said)[0] == "done", hears(said))
check("a sentence with a pause in it", hears("Open Safari and", "go to CNBC") == ("do", "Open Safari and go to CNBC"), hears("Open Safari and", "go to CNBC"))
check("the first half waits", hears("Search YouTube for") == ("wait", "Search YouTube for"), hears("Search YouTube for"))
check("and gets its other half", hears("Search YouTube for", "guitar lessons") == ("do", "Search YouTube for guitar lessons"), hears("Search YouTube for", "guitar lessons"))
check("a pause twice", hears("Open Safari and", "go to CNBC and", "scroll down")[0] == "do", hears("Open Safari and", "go to CNBC and", "scroll down"))
check("something else instead", hears("Search YouTube for", "Next tab")[0] == "do" and hears("Search YouTube for", "Actually, next tab")[0] == "do", hears("Search YouTube for", "Next tab"))
check("talking to someone in between", hears("Open Safari and", "How was your weekend?")[0] == "no", hears("Open Safari and", "How was your weekend?"))
check("with music on, she needs her name", hears("Next tab", music=True)[0] == "no" and hears("Shannon, next tab", music=True)[0] == "do", hears("Next tab", music=True))
check("and says so", "Shannon" in hears("Next tab", music=True)[1], hears("Next tab", music=True))
check("a song's words get no answer", hears("Baby I was born to run", music=True) == ("no", ""), hears("Baby I was born to run", music=True))
check("nothing about small talk", hears("How was your weekend?") == ("no", ""), hears("How was your weekend?"))
check("something she can't do is worth a word", "Claude" in hears("Open the pod bay doors for my brother and his friends")[1] or hears("Open the pod bay doors for my brother and his friends")[0] == "do", hears("Open the pod bay doors for my brother and his friends"))
asking.put("Open what?", "Open the", "half", finish="Open {it}")
check("an answer to her question", flow.sentence("the downloads folder")[0] == "do")
asking.NOW.clear()
# "no" and "two", right after she did something
import choices  # noqa: E402

flow.LATELY.update(did=time.time() - 4)
check("no, right after she did something: that's for her", flow.sentence("No") == ("do", "No") and flow.sentence("No, that's wrong")[0] == "do", flow.sentence("No"))
flow.LATELY.update(did=time.time() - 60)
check("no, a minute later: that's for whoever you're with", flow.sentence("No")[0] == "no", flow.sentence("No"))
check("and a number on its own isn't for her", flow.sentence("Two")[0] == "no", flow.sentence("Two"))
asking.which(["Open NerdWallet", "Go to CarMax"], "Open nerd bullet")
check("unless she's just asked which one", flow.sentence("Two") == ("do", "Two"), flow.sentence("Two"))
asking.NOW.clear()
choices.hint("Open nerd bullet", ["Open NerdWallet", "Go to CarMax"])
check("or said what else it could have been", flow.sentence("Two") == ("do", "Two"), flow.sentence("Two"))
choices.HINT.clear()
# "how old is she?" could be about anyone, and "what did you do?" for whoever you're with
import following
import onward
controls.FRONT.update(app="com.apple.Safari", page="https://www.cnbc.com/", title="")
before = ("url", "https://www.google.com/search?q=Taylor+Swift")
following.did("Look up Taylor Swift", before)
onward.heard("Look up Taylor Swift", before)
check("something she'd only pass on to Claude stays with you", flow.sentence("How old is she?")[0] == "no", flow.sentence("How old is she?"))
check("something she can do herself is for her", flow.sentence("Pictures of her") == ("do", "Pictures of her"), flow.sentence("Pictures of her"))
check("three more times, after next tab", (following.did("Next tab", ("tab", ("next", [], None))), flow.sentence("Three more times"))[1] == ("do", "Three more times"), flow.sentence("Three more times"))
following.forget()
onward.ABOUT.clear()
flow.LATELY["did"] = 0
for one in ("What did you do today?", "What happened?", "Did that work?", "What did I just say?", "Why did you do that?", "What do you know about me?"):
    check(f"for whoever you're with: {one}", flow.sentence(one)[0] == "no", flow.sentence(one))
flow.LATELY["did"] = time.time() - 3
for one in ("What did you just do?", "Did that work?", "Why did you do that?", "What did you hear?"):
    check(f"right after she did something: {one}", flow.sentence(one)[0] == "do", flow.sentence(one))
flow.LATELY["did"] = 0
for one in ("What app am I in?", "Is Spotify open?", "Shannon, what did you do today?", "Which mic are you using?"):
    check(f"plainly for her: {one}", flow.sentence(one)[0] == "do", flow.sentence(one))

in_front(page="https://www.youtube.com/results?search_query=putting+drills")
for ago, said, wanted in ((5, "The second one", "do"), (5, "The Rick Shiels one", "do"), (600, "The second one", "no"), (600, "The one from last night", "no"), (600, "Open the second one", "do"), (600, "Play the Rick Shiels one", "do")):
    flow.LATELY["did"] = time.time() - ago
    check(f"with a list up, {ago} seconds after she did something: {said}", flow.sentence(said)[0] == wanted, flow.sentence(said))
flow.LATELY["did"] = 0
in_front()
check("with the key down, everything is for her", flow.sentence("How was your weekend?", held=True) == ("do", "How was your weekend?"), flow.sentence("How was your weekend?", held=True))
check("and music doesn't matter", hears(music=True) is None and flow.sentence("Next tab", held=True)[0] == "do")
ROOM["music"] = False


# ---------------------------------------------------------------- how long a pause she waits out

quick, usual, slow = flow.patience("Next tab"), flow.patience(""), flow.patience("Open Safari and")
check("a whole request doesn't wait", quick <= 0.35, quick)
check("open-ended ones get longer", 0.6 <= flow.patience("Search YouTube for cats") <= 1.0, flow.patience("Search YouTube for cats"))
check("so does what she doesn't know yet", 0.6 <= usual <= 1.0, usual)
check("half a sentence gets the longest", slow >= 1.2, slow)
for said in ("Scroll down", "Pause", "Open Notes", "Go back", "Close this tab", "Mute", "Full screen", "Pull up a chart of Tesla"):
    check(f"right away: {said}", flow.patience(said) <= 0.5, flow.patience(said))
for said in ("Remind me to call the bank", "Type I'll be there at five", "Text Katie I'm on my way", "Play Last Night"):
    check(f"in case there's more: {said}", flow.patience(said) >= 0.6, flow.patience(said))


# ---------------------------------------------------------------- the whole thing, in a pretend room


class Clock:
    now = 1000.0

    @classmethod
    def time(cls):
        return cls.now

    @classmethod
    def sleep(cls, seconds):
        cls.now += seconds


class Events:
    """The key, and when it moves. Waiting for it is what makes time pass."""

    def __init__(self, *moves):
        self.coming = sorted((Clock.now + when, what) for when, what in moves)

    def get(self, timeout=None):
        until = Clock.now + (timeout if timeout is not None else 600)
        if self.coming and self.coming[0][0] <= until:
            when, what = self.coming.pop(0)
            Clock.now = max(Clock.now, when)
            return what
        Clock.now = until
        raise queue.Empty

    def put(self, what):
        self.coming.insert(0, (Clock.now, what))


class Room:
    """A microphone in a room where these things are said: (from, to, words)."""

    own = False

    def __init__(self, *said):
        self.said, self.open, self.turn, self.longest = [(Clock.now + a, Clock.now + b, words) for a, b, words in said], False, 0, 0

    def start(self):
        self.since, self.open, self.asked = Clock.now, True, Clock.now

    def so_far(self):
        size = int((Clock.now - self.since) * SR)
        sound = np.zeros(max(size, 0), dtype="float32")
        for a, b, _ in self.said:
            sound[max(0, int((a - self.since) * SR)) : max(0, int((b - self.since) * SR))] = 1.0
        self.longest = max(self.longest, len(sound))
        return sound

    def take(self, keep=0.0):
        taken = self.so_far()
        self.since, self.turn = Clock.now - min(keep, len(taken) / SR), self.turn + 1
        return taken

    def drop(self):
        self.open = False

    def words(self, start, end):
        return " ".join(words for a, b, words in self.said if a < end and b > start)


def quiet_for(audio):
    recent = audio[-int(1.6 * SR) :]
    talking = np.flatnonzero(recent > 0.5)
    if len(talking):
        return (len(recent) - 1 - talking[-1]) / SR
    return len(recent) / SR if len(audio) > len(recent) else None


class HeadStart:
    """Has the words a quarter of a second after a pause starts, like the quick ear."""

    def __init__(self, model, so_far, show=None):
        self.so_far, self.show, self.since, self.shown = so_far, show, ROOM["room"].since, ""

    def knows(self, said):
        """The words, when they cover everything that's been said."""
        now = quiet_for(self.so_far())
        words = ROOM["room"].words(self.since, Clock.now) if now is not None and now >= 0.16 + 0.25 else ""
        if words and words != self.shown:
            self.shown = words
            self.show(words)
        return words


class Speaking:
    """Reading something out loud, from one moment to another."""

    def __init__(self, start, end):
        self.start, self.end = Clock.now + start, Clock.now + end

    def poll(self):
        return None if self.start <= Clock.now < self.end else 0

    def terminate(self):
        self.end = Clock.now


flow.time, ears.quiet_for, ears.HeadStart = Clock, quiet_for, HeadStart


def listen(said, *moves, music=False, reading=None):
    """[(words, how long after the last of them it was handed over, how the key was)], and the room."""
    SCREEN.clear(), flow.LEFT.clear(), asking.NOW.clear()
    ROOM["music"], room, heard = music, Room(*said), queue.Queue()
    ROOM["room"], began = room, Clock.now
    mac.SPEAKING = Speaking(*reading) if reading else None
    handed = []

    def put(what):
        audio, place, hushed, ahead, times = what
        spoken = [(a, b, words) for a, b, words in room.said if a < Clock.now and b > Clock.now - len(audio) / SR]
        handed.append((" ".join(words for _, _, words in spoken), round(Clock.now - max([b for _, b, _ in spoken] or [0]), 2), times["flow"], round(len(audio) / SR, 2)))
        if spoken:
            flow.useful(handed[-1][0])  # what voice.py says about the ones that were for her

    heard.put = put
    ROOM["ended"] = flow.go(room, Events(*moves), heard, "model")
    ROOM["lasted"] = Clock.now - began
    return handed, room


handed, room = listen([(1, 2, "Next tab")], (6, "down"), (6.1, "tap"))
check("one request", [one[0] for one in handed] == ["Next tab"], handed)
check("handed over as soon as it's plain", handed and handed[0][1] <= 0.55, handed)
check("a tap ends it", ROOM["lasted"] < 6.4 and not flow.ON.is_set() and not room.open, ROOM["lasted"])
check("it says it's listening, the whole time", SCREEN and SCREEN[0] == ("rest", flow.TOLD) and [one for one in SCREEN if one[0] == "rest"][-1] == ("rest", ""), SCREEN)
check("the words are on the screen as you say them", any(one[0] == "show" and "Next tab" in one[1] for one in SCREEN), SCREEN)
check("the whole recording is there, from before the first word", handed and handed[0][3] >= 1.2, handed)

handed, room = listen([(1, 2, "Next tab"), (3.2, 4.2, "Scroll down"), (5.4, 6.4, "Pause")], (9, "down"), (9.1, "tap"))
check("three, one after another", [one[0] for one in handed] == ["Next tab", "Scroll down", "Pause"] and all(one[1] <= 0.55 for one in handed), handed)

handed, room = listen([(1, 2, "Search YouTube for cats"), (2.55, 3.4, "playing the piano")], (9, "down"), (9.1, "tap"))
check("a breath in the middle of a search", [one[0] for one in handed] == ["Search YouTube for cats playing the piano"], handed)

handed, room = listen([(1, 2, "Open Safari and"), (3.1, 4, "go to CNBC")], (9, "down"), (9.1, "tap"))
check("a longer one after \"and\"", [one[0] for one in handed] == ["Open Safari and go to CNBC"], handed)

handed, room = listen([(1, 2, "Next tab")], (4, "down"), (5.5, "up"), (9, "down"), (9.1, "tap"))
check("holding the key with nothing said is nothing", [one[0] for one in handed] == ["Next tab"] and ROOM["lasted"] > 9, (handed, ROOM["lasted"]))

handed, room = listen([(4.3, 5, "What's the best way"), (6.5, 7.4, "to hedge this")], (4, "down"), (7.5, "up"), (12, "down"), (12.1, "tap"))
check("holding the key while it's on: all of it, however long the pauses", [(one[0], one[2]) for one in handed] == [("What's the best way to hedge this", "held")], handed)
check("and it's handed over when you let go", handed and handed[0][1] <= 0.3, handed)

handed, room = listen([(1, 2, "Next tab")])
check("it stops by itself when there's nothing for her", flow.BORED <= ROOM["lasted"] <= flow.BORED + 6 and not room.open, ROOM["lasted"])
check("and says why", any(one[0] == "tell" and "stopped listening" in one[1] for one in SCREEN), SCREEN)
check("an hour of quiet doesn't pile up", room.longest <= 6 * SR, room.longest / SR)

every = [(i * 30 + 1, i * 30 + 2, "Next tab") for i in range(6)]
handed, room = listen(every, (170, "down"), (170.1, "tap"))
check("it goes on for as long as you use it", len(handed) == 6 and ROOM["lasted"] >= 170, (len(handed), ROOM["lasted"]))

handed, room = listen([(1, 60, "a very long story that never stops")], (62, "down"), (62.1, "tap"))
check("talking without a break comes in pieces the ears can take", handed and all(one[3] <= 28 for one in handed), handed)

handed, room = listen([(3, 6, "her own voice"), (8, 9, "Next tab")], (13, "down"), (13.1, "tap"), reading=(2.9, 6.2))
check("she doesn't listen to herself", [one[0] for one in handed] == ["Next tab"], handed)

handed, room = listen([(3, 4, "her own voice"), (6, 7, "Next tab")], (4, "down"), (4.1, "tap"), (13, "down"), (13.1, "tap"), reading=(2.9, 30))
check("a tap while she's reading only stops the reading", [one[0] for one in handed] == ["Next tab"] and ROOM["lasted"] >= 13, (handed, ROOM["lasted"]))

handed, room = listen([(1, 2, "Next tab")], (1.5, "stop"))
check("when Shannon closes, so does this", ROOM["ended"] == "stop" and not room.open and not handed, (ROOM["ended"], handed))

handed, room = listen([(1, 2, "Next tab")], (2.1, "down"), (2.2, "tap"))
check("a tap right after the last word doesn't lose it", [one[0] for one in handed] == ["Next tab"], handed)



# files that changed are read in while nobody's waiting
import voice  # noqa: E402

READ, FILES = [], [[time.time_ns() - 10 ** 10] * 3]
usual_ones = voice.words_version, voice.reload_words
voice.words_version, voice.reload_words = lambda: list(FILES[0]), lambda: READ.append(1)
start = voice.words_version()
check("nothing changed", voice.up_to_date(start) == start and not READ, READ)
FILES[0] = [*start[:2], time.time_ns()]
check("one was saved this second, so there may be more coming", voice.up_to_date(start) == start and not READ, READ)
check("unless you've just said something", voice.up_to_date(start, now=True) == FILES[0] and len(READ) == 1, READ)
FILES[0] = [*start[:2], time.time_ns() - 5 * 10 ** 9]
check("they've settled, so they're read in", voice.up_to_date(start) == FILES[0] and len(READ) == 2, READ)
voice.words_version, voice.reload_words = usual_ones


class NoMicrophone(Room):
    def start(self):
        raise RuntimeError("no microphone")


SCREEN.clear()
try:
    flow.go(NoMicrophone(), Events(), queue.Queue(), "model")
    check("a microphone that won't start is said out loud", False)
except RuntimeError:
    check("a microphone that won't start: it's off, and nothing stays on the screen", not flow.ON.is_set() and [one for one in SCREEN if one[0] == "rest"][-1] == ("rest", ""), (flow.ON.is_set(), SCREEN))

# a new file has to be on the list, or a change to it wouldn't be picked up
HERE = Path(voice.__file__).resolve().parent
LOCAL = {path.stem for path in HERE.glob("*.py")}
needed = {name for file in (*voice.FILES, "voice") if (HERE / f"{file}.py").exists() for name in re.findall(r"^\s*(?:import|from) (\w+)", (HERE / f"{file}.py").read_text(encoding="utf-8"), re.M)} & LOCAL
check("every file it uses is watched for changes", needed - set(voice.FILES) - {"voice", "talk_key"} == set(), needed - set(voice.FILES))

print(f"{checked} free flow checks, {wrong} wrong")
sys.exit(1 if wrong else 0)
