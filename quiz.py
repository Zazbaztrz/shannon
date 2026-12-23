"""Practice tests by voice: "it's B", "question 13, C", "next question", "read me the question".

It finds the questions and their answers on the page in front of you, the way VoiceOver does, and ticks the one you name.
It never hands a test in: "submit" is yours to press.
"""

import re
import time

import buttons
import controls
import mac
import safari
import screen
from hud import tell

KEPT = globals()  # these survive when Shannon picks up new versions of its files
LAST = KEPT.get("LAST", {})  # the question you answered last: {"page": ..., "number": ..., "when": ...}

LETTERS = "ABCDEFGH"
LETTERED = re.compile(r"^\(?(?P<l>[A-Ha-h])(?:[.):]\s*|\s*[\-\u2013\u2014]\s+|\s+)(?P<x>\S.*)$")  # "B $40,000 only", "b) True"
NUMBERED = re.compile(r"\b(?:question|problem|q)\s*#?\s*(?P<n>\d{1,3})\b(?:\s*(?:of|/)\s*\d+)?", re.I)
CHOICES = {"AXCheckBox", "AXRadioButton", "AXButton"}


class Question:
    def __init__(self, number, words):
        self.number, self.words, self.choices, self.heading = number, words, {}, None


def questions(app, everything=False):
    """Every question you can see, in order, with its answers: {"A": the thing to press, ...}. everything includes what you'd have to scroll to."""
    main, room = buttons.window(app)
    top = buttons.web_page(app) or main
    if not top:
        return []
    found, words, heading, loose = [], [], None, []
    for facts in buttons.walk(top, None if everything else room, most=16_000, seconds=6):
        if facts.role in ("AXStaticText", "AXHeading"):
            text = buttons.words(facts.value) or facts.name(0)
            if not text:
                continue
            words.append((text, facts))
            if NUMBERED.search(" ".join(word for word, _ in words[-6:])) and not (heading and NUMBERED.search(" ".join(word for word, _ in words[-7:-1]))):
                heading = facts
            continue
        if facts.role not in CHOICES or not facts.enabled:
            continue
        name = facts.name(3)
        match = LETTERED.match(name)
        thing = buttons.Thing(facts.role, name, facts.spot, facts.element)
        if not match:
            if facts.role == "AXRadioButton" and name:
                loose.append((thing, " ".join(word for word, _ in words), heading))
                words, heading = [], None
            continue
        letter = match["l"].upper()
        if not found or letter in found[-1].choices or letter == "A" or words and NUMBERED.search(" ".join(word for word, _ in words)):
            found.append(begin(words, heading, found))
        found[-1].choices[letter] = thing
        words, heading = [], None
    return found or without_letters(loose)


def begin(words, heading, before):
    """A new question, from the words since the last answer."""
    said = " ".join(word for word, _ in words)
    last = list(NUMBERED.finditer(said))
    number = int(last[-1]["n"]) if last else None
    one = Question(number, said[last[-1].end() :].strip(" :.") if last else " ".join(word for word, _ in words[-3:]))
    one.heading = heading
    if number and before and before[-1].number is None:  # the one that's scrolled halfway off
        before[-1].number = number - 1
    return one


def without_letters(loose):
    """Round buttons with no letters on them: the first is A."""
    found = []
    for thing, words, heading in loose:
        own = words.replace(thing.name, "").strip()
        if not found or len(own) > 12 or len(found[-1].choices) >= len(LETTERS):
            found.append(begin([(own, None)], heading, found))
        found[-1].choices[LETTERS[len(found[-1].choices)]] = thing
    return [one for one in found if len(one.choices) > 1]


def which(found, number=None, letter="", again=False):
    """The question you mean: the one you named, the next one after your last answer, or the first one you can see all of."""
    if number:
        return next((one for one in found if one.number == number), None)
    fits = [one for one in found if not letter or letter in one.choices]
    page = controls.FRONT["page"]
    if LAST.get("page") == page and time.time() - LAST["when"] < 1800 and LAST.get("number"):
        wanted = LAST["number"] + (0 if again else 1)
        exact = next((one for one in fits if one.number == wanted), None)
        if exact:
            return exact
    whole = [one for one in fits if one.heading or "A" in one.choices]
    return (whole or fits or [None])[0]


def here():
    """(the app, the place) if it's somewhere Shannon may press things."""
    place = mac.front()
    if controls.CLAUDE_APP.search(place["app"]) or place["name"] == "Terminal":
        place = mac.to_browser()
    return screen.ready(place), place


def name_of(one):
    return f"Question {one.number}" if one.number else "That question"


def choose(letter, number=None, again=False):
    app, place = here()
    if app is None:
        return False
    found = questions(app)
    one = which(found, number, letter, again)
    if one is None or letter not in one.choices:
        found = questions(app, everything=True)  # it might need scrolling to
        one = which(found, number, letter, again) if number or not one else one
    if one is None:
        tell(f"I don't see question {number} here." if number else "I don't see a question with answers to pick here.")
        return False
    if letter not in one.choices:
        tell(f"{name_of(one)} doesn't have {'an' if letter in 'AEFH' else 'a'} {letter}. It has {', '.join(one.choices)}.")
        return False
    thing = one.choices[letter]
    if not screen.fine_to_press(app, thing._replace(name=f"answer {letter}"), place):
        return False
    LAST.clear()
    LAST.update(page=controls.FRONT["page"], number=one.number, when=time.time())
    now = buttons.Facts(thing.element)
    if now.value in (1, True, "1"):
        tell(f"{name_of(one)}: {letter} is already picked.")
        return True
    answer = LETTERED.match(thing.name)
    tell(f"{name_of(one)}: {letter}, {(answer['x'] if answer else thing.name)[:70]}", 4)
    if place["page"]:
        safari.PRESSED.append((time.time(), place["page"]))
    mac.wait_for_your_hand()
    return buttons.press(thing._replace(spot=now.spot))


def go(where):
    """"Next question", "go to question 20"."""
    app, _ = here()
    if app is None:
        return False
    visible = questions(app)
    current = which(visible, again=True)
    if isinstance(where, int):
        wanted = where
    elif current and current.number:
        wanted = current.number + (1 if where == "next" else -1)
    else:
        wanted = None
    found = questions(app, everything=True)
    one = next((one for one in found if wanted and one.number == wanted), None)
    if one:
        shown = one.heading or next(iter(one.choices.values()))
        worked = buttons.show(shown)
        LAST.clear()
        LAST.update(page=controls.FRONT["page"], number=one.number - 1, when=time.time())  # so "B" is about this one
        tell(f"Question {one.number}", 2)
        return worked
    if not isinstance(where, int) and len(found) <= 1:  # one question to a page
        button = buttons.best(buttons.things(app), "next question" if where == "next" else "previous question") or buttons.best(buttons.things(app), where if where == "next" else "previous")
        if button and screen.fine_to_press(app, button, mac.front()):
            mac.wait_for_your_hand()
            return buttons.press(button)
    tell(f"I don't see question {wanted} here." if wanted else "I don't see any questions here.")
    return False


def read(where=None):
    """Reads you a question and its answers."""
    if where in ("next", "previous") and not go(where):
        return False
    app, _ = here()
    if app is None:
        return False
    number = where if isinstance(where, int) else LAST["number"] + 1 if where in ("next", "previous") and LAST.get("number") is not None else None
    found = questions(app, everything=bool(number))
    one = which(found, number)
    if one is None:
        tell("I don't see a question here.")
        return False
    said = [f"{name_of(one)}. {one.words}" if one.number else one.words]
    for letter, thing in one.choices.items():
        answer = LETTERED.match(thing.name)
        said.append(f"{letter}: {answer['x'] if answer else thing.name}.")
    return mac.speak("\n".join(said)[:3000])


def quiz(what):
    kind, *rest = what
    return choose(*rest) if kind == "choose" else go(*rest) if kind == "go" else read(*rest)


DOES = {"quiz": quiz}
