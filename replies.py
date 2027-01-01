"""Brings Claude's answers to you. Ask from any app, and the short version shows up at the bottom of your screen when Claude's done.
"Read me Claude's answer" says one out loud, and "read your answers out loud" does it every time.

It reads the words in Claude's window through the Mac's accessibility features, the way VoiceOver does. Nothing leaves your computer.
"""

import re
import threading
import time

import buttons
import controls
import hud
import mac
from hud import tell

KEPT = globals()  # these survive when Shannon picks up new versions of its files
SENT = KEPT.get("SENT", "")  # the last thing Shannon sent
ALOUD = KEPT.get("ALOUD", False)  # True after "read your answers out loud"
SHOW = KEPT.get("SHOW", True)  # False after "stop showing me your answers"
TOLD = KEPT.get("TOLD", 0.0)  # when Claude last put a message on your screen itself (see hands.py)
REST = KEPT.get("REST", "")  # the part of the last answer that didn't fit on the screen
UP_UNTIL = KEPT.get("UP_UNTIL", 0.0)  # when the answer on the screen goes away
LAST_TIME = KEPT.get("LAST_TIME", "")  # how it went with the last answer, for the self-check. Never what it said
NOTE = KEPT.get("NOTE")  # voice.py puts its note_miss here
LONGEST = 5000  # letters, about five minutes of talking

NOT_THE_ANSWER = re.compile(  # the labels around it
    r"^(?:copy(?: (?:code|table|link))?|copied|retry|edit|share|report|good response|bad response|give (?:positive|negative) feedback|(?:claude|claude ai) (?:can|is|could) .{0,40}mistakes.*|(?:please )?double[- ]?check.*|reply\b.{0,30}|how can i help.*|write a message.*|scroll to (?:the )?bottom|"
    r"stop(?: response)?|show (?:more|less)|see (?:more|less)|expand|collapse|thinking.{0,3}|thought (?:for|process|about)\b.{0,40}|search(?:ed|ing) (?:the web|for)\b.{0,60}|sources?|\d+ (?:sources?|results?|steps?)|(?:claude )?(?:opus|sonnet|haiku|fable|mythos)\b.{0,12}|extended(?: thinking)?|research|"
    r"\d{1,2}:\d\d(?: ?[ap]m)?|today|yesterday|just now|done|[\W\d_]*)$", re.I)


def same(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def number():
    """The number your Mac gave Claude's app, or 0 if it isn't open."""
    found = mac.run('tell application "System Events" to if exists process "Claude" then return unix id of process "Claude"')[1].strip()
    return int(found) if found.isdigit() else 0


def running():
    """Claude's app, ready to be read, or None if it isn't open."""
    found = number()
    return buttons.program(found, "Claude") if found else None


def out_of_sight():
    """True if none of Claude's window shows from where you are now: covered up, or on another desktop. It stops drawing then, so an answer can't be read from there."""
    found = number()
    return bool(found) and not buttons.showing(found)


def message_box():
    """(the box you write to Claude in, True if the cursor is in it already). (None, False) if it can't be found."""
    app = running()
    if app is None:
        return None, False
    here, = buttons.ask(app, "AXFocusedUIElement")
    if here and buttons.Facts(here).role == "AXTextArea":
        return here, True
    main, _ = buttons.window(app)
    boxes = [facts.element for facts in buttons.walk(main, most=12_000, seconds=2) if facts.role == "AXTextArea" and facts.enabled] if main else []
    return (boxes[-1] if boxes else None), False


def ready():
    """True if the cursor is in Claude's message box already, so your words can go straight in."""
    try:
        app = running()
        here = app is not None and buttons.ask(app, "AXFocusedUIElement")[0]
        return bool(here) and buttons.Facts(here).role == "AXTextArea"
    except Exception:
        return False


def aim():
    """Puts the cursor in Claude's message box, in case it was somewhere else in the window, so your words can't land in the wrong place."""
    try:
        box, there = message_box()
        if box is not None and not there:
            from ApplicationServices import AXUIElementSetAttributeValue

            AXUIElementSetAttributeValue(box, "AXFocused", True)
            time.sleep(0.1)
        return box is not None
    except Exception:  # the cursor is nearly always there anyway
        return False


def still_there(text):
    """True if your words are still sitting in the box, so they haven't been sent."""
    try:
        box, _ = message_box()
        written = buttons.words(buttons.ask(box, "AXValue")[0]) if box is not None else ""
    except Exception:
        return False
    return bool(same(text)[:40]) and same(text)[-40:] in same(written)


def pieces(app, polite=False):
    """[(what it is, what it says)] from top to bottom. polite: stops as soon as you talk, because a long chat takes a while to read."""
    main, _ = buttons.window(app)
    found = []
    for facts in buttons.walk(main, most=12_000, seconds=5) if main else ():
        if polite and mac.your_turn():
            return []
        if facts.role in buttons.FIELDS:
            found.append(("box", ""))
        elif facts.role in ("AXStaticText", "AXHeading"):
            text = buttons.words(facts.value) or facts.name(0)
            if text:
                found.append((facts.role, text))
        elif facts.role == "AXButton" and re.match(r"stop\b", facts.title or facts.about, re.I):
            found.append(("writing", ""))
    return found


def answer_in(found, sent, sure=False):
    """The words between your last message and the box you type in. sure: only if your message is there, so it can't be another chat."""
    wanted = same(sent.strip().split("\n")[0])[:60]
    mine = [i for i, (kind, text) in enumerate(found) if wanted and kind != "box" and (same(text).startswith(wanted) or len(same(text)) >= 16 and wanted.startswith(same(text)))]
    if mine:
        rest = found[mine[-1] + 1 :]
        end = next((i for i, (kind, _) in enumerate(rest) if kind == "box"), len(rest))
        rest = rest[:end]
        while rest and same(rest[0][1]) and same(rest[0][1]) in same(sent):  # the rest of your own message
            rest = rest[1:]
    elif sure:
        return ""
    else:  # you typed it yourself: the last few paragraphs above the box
        end = max((i for i, (kind, _) in enumerate(found) if kind == "box"), default=len(found))
        rest = [piece for piece in found[:end] if len(piece[1].split()) >= 5][-10:]
    said = ""
    for kind, text in rest:
        if kind == "writing" or NOT_THE_ANSWER.match(text):
            continue
        said += ("\n" if not said or kind == "AXHeading" or said[-1] in ".!?:" else " ") + text
    return said.strip()


def latest(sure=False, polite=False):
    """(Claude's answer so far, True while it's still writing)."""
    app = running()
    if app is None:
        return None, False
    found = pieces(app, polite)
    for _ in range(4):  # the app only describes itself once it's been asked, and that takes a moment
        if len(found) > 3 or polite and mac.your_turn():
            break
        time.sleep(0.6)
        found = pieces(app, polite)
    return answer_in(found, SENT, sure), any(kind == "writing" for kind, _ in found)


def wait_for_it(asked=None, longest=600, writing_for=5400):
    """Claude's answer once it's finished, or "" if you've asked something else by then or it's taking forever.
    A big job can take an hour, so as long as Claude is writing it keeps looking, just less often."""
    before, still, seen_writing = None, 0, False
    started = sign_of_it = time.time()
    while asked in (None, SENT) and time.time() - sign_of_it < longest and time.time() - started < writing_for:
        if mac.your_turn():  # you're talking, and that comes first
            time.sleep(0.3)
            continue
        said, writing = latest(sure=asked is not None, polite=True)
        if mac.your_turn():  # you started talking while it was reading, so it may have missed some
            continue
        if said is None:
            return ""
        if said or writing:
            sign_of_it = time.time()
        seen_writing = seen_writing or writing
        still = still + 1 if said and said == before and not writing else 0
        if still >= (1 if seen_writing else 3):  # Claude can stop for a few seconds in the middle, to look something up
            return said
        before = said
        waited = time.time() - started
        time.sleep(1.5 if waited < 60 else 4 if waited < 180 else 10 if waited < 600 else 30)
    return ""


FILLER = re.compile(  # "Let me look that up."
    r"(?:(?:sure(?: thing)?|okay|ok|got it|on it|of course|absolutely|certainly|(?:great|good) question|no problem|happy to|(?:okay|ok|sure|alright),? (?:so )?|let me\b[^.!?]{0,90}|i(?:'|’)?ll\b[^.!?]{0,90}|i(?:'|’)?m going to\b[^.!?]{0,90}|(?:looking|checking|searching|pulling|one (?:moment|second|sec))\b[^.!?]{0,60})[\s,.!:…—-]*)+", re.I)


def part_of(said, most):
    """(the start of it, cut where a sentence ends, and the rest)."""
    said = said.strip()
    if len(said) <= most:
        return said, ""
    start = said[: most + 1]
    end = max([match.end() for match in re.finditer(r"[.!?][\"”’)]*(?=\s)|\n", start)] or [0])
    if end < most * 0.4:
        end = start.rfind(" ")
        return said[:end].rstrip(" ,;:") + "…", said[end:].strip()
    return said[:end].strip(), said[end:].strip()


def put_up(said, most=340, whose="Claude: "):
    """Shows as much of an answer as fits. "Show me the rest" goes on from there."""
    global REST, UP_UNTIL
    lines = said.strip().split("\n")
    while len(lines) > 1 and FILLER.fullmatch(lines[0].strip()):
        lines.pop(0)
    start, REST = part_of("\n".join(lines), most)
    seconds = min(30, 4 + len(start) / 16)
    UP_UNTIL = time.time() + seconds
    hud.show(whose + start + ("\nThere's more. Say \u201cshow me the rest.\u201d" if REST else ""), seconds)
    return True


def just_showed():
    """While an answer is on the screen, and for a moment after: "some" if part of it didn't fit, "all" if it did. Otherwise ""."""
    return ("some" if REST else "all") if time.time() < UP_UNTIL + 15 else ""


def read_out(said):
    while mac.HOLDING:  # you're talking
        time.sleep(0.2)
    return mac.speak(said[:LONGEST] + (" There's more in the chat." if len(said) > LONGEST else ""))


def read_it():
    if not buttons.allowed():
        tell(buttons.how_to_allow("To read Claude's answers"), 9)
        return False
    said, writing = latest()
    if writing:
        tell("Claude's still writing. I'll read it when it's done.")
        in_the_background(aloud=True)
        return True
    if not said:
        tell("Claude isn't open." if said is None else "I can't find Claude's answer. Open the chat and ask me again.")
        return False
    return read_out(said)


def copy_it(_=None):
    """"Copy your last answer". Claude's own Copy button has all of it, lists and bold included. Without one, the words on the screen do."""
    import pyperclip

    if not buttons.allowed():
        tell(buttons.how_to_allow("To copy Claude's answers"), 9)
        return False
    said, writing = latest()
    if writing:
        tell("Claude's still writing. Ask me again when it's done.")
        return False
    if not said:
        tell("Claude isn't open." if said is None else "I can't find Claude's answer. Open the chat and ask me again.")
        return False
    main, _ = buttons.window(running())
    copy, words_above = None, False
    for facts in buttons.walk(main, most=12_000, seconds=5) if main else ():
        if facts.role in buttons.FIELDS:
            break
        if facts.role == "AXButton" and re.fullmatch(r"copy(?: (?:message|response|to clipboard))?", facts.title or facts.about, re.I):
            copy, words_above = facts, False
        elif facts.role == "AXStaticText" and same(buttons.words(facts.value) or facts.name(0))[:20] in same(said) and len(same(buttons.words(facts.value) or "")) > 3:
            words_above = True  # there's more of the answer below that button, so it was for something before it
    before = pyperclip.paste()
    if copy and not words_above and buttons.press(copy):
        for _ in range(8):
            time.sleep(0.1)
            if pyperclip.paste() != before:
                break
    if pyperclip.paste() == before:
        pyperclip.copy(said)
    words = len(pyperclip.paste().split())
    tell(f"Copied Claude's answer, {words} word{'' if words == 1 else 's'}. Paste it wherever you like.")
    return True


def show_it(what=None):
    """"Show me Claude's answer", or "show me the rest" of the one you're looking at."""
    if what == "rest":
        return put_up(REST, 700, "") if REST else tell("That's all of it.") is None
    if what == "aloud":
        return read_out(REST) if REST else read_it()
    if not buttons.allowed():
        tell(buttons.how_to_allow("To see Claude's answers here"), 9)
        return False
    said, writing = latest()
    if writing:
        tell("Claude's still writing. I'll show you when it's done.")
        in_the_background(shown=True)
        return True
    if not said:
        tell("Claude isn't open." if said is None else "I can't find Claude's answer. Open the chat and ask me again.")
        return False
    return put_up(said, 700)


def went_wrong(asked):
    """Why there was no answer to bring you, without saying what was asked."""
    app = running()
    if app is None:
        return "Claude wasn't open"
    found = pieces(app)
    if any(kind == "writing" for kind, _ in found):
        return "it was still writing after an hour and a half"
    wanted = same(asked.strip().split("\n")[0])[:60]
    return "there was nothing under your question" if any(wanted and same(text).startswith(wanted) for _, text in found) else f"your question wasn't in the window, which had {len(found)} pieces of text"


def in_the_background(aloud=False, shown=False):
    """Waits for the answer, then brings it to you."""

    def later():
        global LAST_TIME
        try:
            asked, started = SENT, time.time()
            said = wait_for_it(asked)
            if asked != SENT:  # you've moved on to something else
                return
            if not said:
                LAST_TIME = f"the last one never showed up: {went_wrong(asked)}"
                if NOTE:
                    NOTE("", f"Claude's answer never showed up ({went_wrong(asked)})")
                return
            LAST_TIME = f"the last one took {time.time() - started:.0f} s"
            in_claude = controls.CLAUDE_APP.search(mac.front()["app"])
            if shown or SHOW and TOLD < started and not in_claude:  # in Claude you can see it already
                while mac.HOLDING:
                    time.sleep(0.2)
                put_up(said)
            if aloud or ALOUD:
                read_out(said)
        except Exception as error:
            print(f"I couldn't bring you Claude's answer: {error}")

    threading.Thread(target=later, daemon=True).start()


def sent(text):
    """voice.py calls this after sending something."""
    global SENT, REST
    SENT, REST = text, ""
    if ALOUD or SHOW:
        in_the_background()


def always(on):
    global ALOUD
    ALOUD = on
    tell("I'll read Claude's answers out loud. Tap the key to stop one." if on else "Okay, no more reading answers out loud.")
    return True


def keep_showing(on):
    global SHOW
    SHOW = on
    tell("When you ask Claude something from another app, I'll show you the answer." if on else "Okay, I'll leave Claude's answers in Claude.")
    return True


DOES = {"copy answer": copy_it, "read answers": always, "show answers": keep_showing, "show answer": show_it}
