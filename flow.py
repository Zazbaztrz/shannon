"""Free flow: talk without holding the key. Tap right Option twice, or say "free flow", and Shannon keeps listening until you tap it again.

Each time you pause, she does what you've said so far, and you can go on talking while she's at it. Stop in the middle of a sentence and she
waits for the rest. Out loud like this, anything could be said near your Mac, so only things she knows get done. Start with "Claude" to
ask Claude. While something's playing, start with "Shannon", so a song can't boss her around. You can still hold the key, and then it's all for her.
"""

import queue
import re
import threading
import time

import asking
import choices
import commands
import ears
import hud
import lessons
import mac
import picking

KEPT = globals()  # these survive when Shannon picks up new versions of its files
ON = KEPT.get("ON") or threading.Event()  # set while it's going on
LEFT = KEPT.get("LEFT", {})  # the start of a sentence you paused in
LATELY = KEPT.get("LATELY", {"useful": 0.0})  # when something was last meant for her, and when she last did something
WISH = KEPT.get("WISH", [])  # where the recorder looks for what to do next
KNOWN = {}  # how long to wait after the words on the screen
SR = 16_000
TAP = 0.28  # seconds. Shorter than this isn't holding
TWICE = 0.45  # how close together two taps have to be
WHOLE, WAIT, HALFWAY = 0.3, 0.8, 1.6  # seconds of quiet after a whole request, after anything else, and in the middle of a sentence
BORED = 90  # seconds with nothing for her before it stops by itself
TOLD = "I'm listening. For Claude, start with \u201cClaude\u201d. Tap right Option when you're done."
NAMED = r"(?:(?:hey|ok|okay|and|now|so|yo|alright)[\s,]+)*"
DONE = re.compile(
    r"(?:(?:ok|okay|alright|all right|shannon|thanks|thank you|and)[\s,.]+)*(?:stop listening|that's (?:all|it|everything)(?: for now)?|(?:i'm|we're|i am) (?:done|finished)(?: (?:talking|now))?|(?:stop|end|exit|quit|turn off|leave) (?:the )?(?:free ?flow|listening|hands[\s-]?free)"
    r"|(?:thanks|thank you|bye|goodbye),? shannon)(?:[\s,.]+(?:shannon|thanks|thank you|for now))*", re.I)
MORE_COMING = re.compile(r"(?:\b(?:and|then|but|or|to|for|the|a|an|my|of|in|on|with|at|from|about|next|also|plus|because|called|named|saying|says)|,)$", re.I)
JOINED = re.compile(r"(?:\b(?:and|then|also|plus)|,)$", re.I)
STATEMENT = re.compile(r"(?:(?:ok|okay|so|and|well|yeah|yep|no|but|then|oh|man|dude)[\s,]+)*(?:i|we|he|she|they|you|it|that|there|my|his|her|our|their)(?:'\w+)?\b", re.I)
WANTS = re.compile(r"(?:(?:ok|okay|so|and|well|yeah|then|now)[\s,]+)*i(?:'d like| (?:want|need|would like))(?: you)? to (?:see|open|go|look|search|watch|find|pull|check|play|hear|listen)\b", re.I)
QUESTION = re.compile(r"(?:(?:ok|okay|so|and|well|hey|now)[\s,]+)*(?:what|where|who|whose|when|why|how|which|is|are|was|were|do|does|did|can|could|will|would|should|has|have)(?:'\w+)?\b", re.I)
CHANGED = re.compile(r"^(?:(?:actually|no|nope|wait|never ?mind|scratch that|instead|i mean)[\s,.]+)+", re.I)


class Key:
    """Tells a tap from holding the key, and two taps from one."""

    def __init__(self):
        self.pressed = self.tapped = 0.0
        self.again = False

    def turned(self, down, when=None):
        """What that was: "down", then "up" after holding it, "tap" after a quick one, or "twice" after the second quick one."""
        when = time.time() if when is None else when
        if down:
            self.pressed, self.again = when, when - self.tapped < TWICE
            return "down"
        quick = when - self.pressed < TAP
        self.tapped = when if quick and not self.again else 0.0
        return ("twice" if self.again else "tap") if quick else "up"


def useful(_=None):
    """Something just now was meant for her, so she goes on listening."""
    LATELY["useful"] = time.time()


def talking_itself():
    return bool(mac.SPEAKING and mac.SPEAKING.poll() is None)


def so_far(said):
    """The sentence with the part before the pause in front of it."""
    start = LEFT.get("text", "") if time.time() - LEFT.get("when", 0) < 8 else ""
    return f"{start} {said}" if start else said


ABOUT_ANYONE = ("did", "heard", "why", "worked", "today", "right", "wrong", "me", "since", "cannot", "private", "new")


DOES_IT = re.compile(r"(?:(?:and|now|then|so|ok|okay|can you|please)[\s,]+)*(?:open|click|tap|press|play|watch|pull|bring|show|go|take|read|start|put)\b", re.I)


def for_her(said):
    """True when it's something she knows, said the way you'd ask for it. "We should get lunch" could find places nearby, but it's probably for whoever you're with."""
    if commands.how_sure(said) != 2 or commands.good_manners(said):
        return False
    kind, target = commands.would_do(said) or ("", None)
    if kind == "answer" and "I'm here." in str(target):  # "can you hear me?"
        return False
    if kind == "claude" or kind == "aware" and target[0] in ABOUT_ANYONE and time.time() - LATELY.get("did", 0) > 20:
        return False  # "how old is she?", or "what did you do?" when she hasn't done anything
    if (kind == "spot" or kind in ("click", "steps") and picking.on(said) and not DOES_IT.match(said)) and time.time() - LATELY.get("did", 0) > 90:
        return False  # "the second one", when nothing's been picked or searched for a while: that's a conversation
    return not (kind in ("url", "urls") and STATEMENT.match(said) and not WANTS.match(said))


def halfway(said):
    """True for "Open Safari and" and "Search YouTube for", and not for "so I was talking to"."""
    if asking.stops_halfway(said):
        return True
    if JOINED.search(said):
        return for_her(JOINED.sub("", said).strip(" ,"))
    if not MORE_COMING.search(said) or not commands.LIKE_A_COMMAND.match(said) or QUESTION.match(said):
        return False
    return commands.sort_of(said) not in ("set", "chart")  # "turn it on" is all there


def patience(words):
    """How long a pause has to be before she gets on with it, in seconds. "Next tab" is plainly whole, and "Search YouTube for" plainly isn't."""
    said = asking.said_plainly(words)
    if not said:
        return WAIT
    whole = so_far(said)
    if whole not in KNOWN:
        KNOWN.clear()
        KNOWN[whole] = HALFWAY if halfway(whole) else WHOLE if commands.how_sure(whole) == 2 and commands.sort_of(whole) in ("set", "chart") else WAIT
    return KNOWN[whole]


def go(recorder, events, heard, model):
    """Listens until you tap the key, and hands on each sentence. It runs in the recorder's own loop. Returns "stop" when Shannon is closing."""
    ON.set()
    LEFT.clear()
    useful()
    hud.rest(TOLD)
    hud.clear()
    spoke, ahead, holding, hushed, itself, ending = False, None, False, False, 0.0, ""

    def hand_over(how=True, keep=0.0):
        nonlocal spoke, ahead
        audio = recorder.take(keep)
        heard.put((audio, {}, False, ahead, {"mic": 0.0, "own": recorder.own, "let go": time.time(), "held": len(audio) / SR, "flow": how}))
        spoke, ahead = False, None

    def from_now_on(turn):
        return lambda: recorder.so_far() if recorder.turn == turn else recorder.so_far()[:0]

    try:
        recorder.start()
        while ON.is_set():
            try:
                event = events.get(timeout=0.05)
            except queue.Empty:
                event = ""
            if event == "stop":
                ending = event
                break
            if event == "down":
                holding, hushed = True, talking_itself() and mac.hush()
            elif event in ("tap", "twice"):
                holding = False
                if not hushed:
                    ending = "tap"
                    break
            elif event == "up" and holding:  # you held it, so it was all for her, and it's over
                holding = False
                time.sleep(0.12)  # people let go a little before they finish the last word
                if ears.quiet_for(recorder.so_far()) is not None and spoke:
                    hand_over("held")
            if talking_itself():  # reading something out loud, and she'd only hear herself
                recorder.take()
                spoke, ahead, itself = False, None, time.time()
                continue
            if time.time() - itself < 0.3:  # the end of it is still in the air
                recorder.take()
                continue
            audio = recorder.so_far()
            quiet = ears.quiet_for(audio) if len(audio) > 0.3 * SR else None
            if quiet is not None and quiet < 0.2 and not spoke:
                spoke = True
                if model:
                    ahead = ears.HeadStart(model, from_now_on(recorder.turn), lambda words: hud.show(f"\u201c{words}\u201d", 0) if ON.is_set() else None)
            if spoke and not holding:
                words = ahead.knows(len(audio) - (quiet or 0) * SR) if ahead and quiet else ""
                if quiet is None or quiet >= patience(words) or len(audio) > 27 * SR:
                    hand_over(keep=0.2)
            elif not spoke:
                if len(audio) > 3 * SR:  # only quiet so far. The end of it stays, because a word may be starting there
                    recorder.take(keep=0.6)
                if not holding and time.time() - LATELY["useful"] > BORED:
                    hud.tell("I've stopped listening, because there was nothing for me in a while. Tap right Option twice to go on.", 6)
                    break
            elif len(audio) > 27 * SR:
                hand_over("held", keep=0.2)
    finally:
        ON.clear()
        if spoke and ending != "stop":  # you were still saying something
            hand_over()
        hud.rest("")
        if ending == "tap":
            hud.show("Okay, done listening.", 1.5)
        recorder.drop()
    return ending if ending == "stop" else ""


def sentence(text, held=False):
    """What to do with what was just heard: ("do", the whole sentence), ("claude", it), ("wait", the first half), ("done", ""), or ("no", why not)."""
    said = asking.said_plainly(text)
    start = LEFT.get("text", "") if time.time() - LEFT.get("when", 0) < 8 else ""
    LEFT.clear()
    if not said:
        return "no", ""
    if DONE.fullmatch(said):
        return "done", ""
    if held or mac.DICTATING:
        return "do", text
    if re.match(rf"{NAMED}claude\b", said, re.I):
        return "claude", text
    if re.match(rf"{NAMED}shannon\b", said, re.I):
        return "do", text
    if choices.hinted(said) or lessons.OBJECTS.match(said) and time.time() - LATELY.get("did", 0) < 12:
        return "do", said  # "two", after "Not it?", and "no", right after she did something
    ways, changed = [said], CHANGED.sub("", said)
    if start:
        alone = changed != said or not JOINED.search(start) and commands.how_sure(said) == 2 and commands.sort_of(said) == "set"
        ways = [changed] if alone else [f"{start} {said}", said]
    for whole in ways:
        if halfway(whole):
            LEFT.update(text=whole, when=time.time())
            return "wait", whole
        if for_her(whole) and (whole == said or whole == changed or for_her(said) or not JOINED.search(start)) or asking.waiting():
            if mac.making_sound():
                return "no", "Something's playing, so start with \u201cShannon\u201d."
            return "do", whole
    whole = said if JOINED.search(start) else ways[0]
    request, guess = commands.LIKE_A_COMMAND.match(whole), commands.how_sure(whole) == 1
    if not (request or guess and QUESTION.match(whole)) or mac.making_sound():
        return "no", ""
    return ("do", whole) if guess else ("no", f"\u201c{whole[:60]}\u201d isn't something I know. Start with \u201cClaude\u201d to ask Claude.")


def do(_):
    """"Free flow", said while holding the key. It starts once this is done."""
    if WISH and not ON.is_set():
        WISH[0].put("flow")
    return bool(WISH)


DOES = {"flow": do}
