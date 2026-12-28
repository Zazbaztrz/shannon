"""Checks filling in an email or a post by voice: what you say, which box it goes in, and that it waits for the cursor. Run: python3 test_filling.py"""

import sys
import time
import types

import buttons
import commands
import controls
import filling
import hud
import mac
import screen

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Mail")}
WRITING, INBOX, NEWS = "https://mail.google.com/mail/u/0/#inbox?compose=new", "https://mail.google.com/mail/u/0/#inbox", "https://www.cnbc.com/"
checked = wrong = 0


def check(what, got, wanted=True):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def say(text, page=WRITING, app="com.apple.Safari"):
    commands.LAST.clear(), commands.OPENED.clear(), commands.DID.clear()
    controls.FRONT.update(app=app, page=page, title="")
    return commands.parse(commands.fix_words(text))


subject = lambda words, instead=True: ("fill", ("subject", words, instead))  # it's one line, so a new one takes its place
to = lambda words: ("fill", ("to", words, False))
message = lambda words, instead=False: ("fill", ("message", words, instead))
CLASS = "Let's plan for another class."

for wanted, ways in [
    (subject("Stocks"), "Type into subjects stocks|Type into the subject stocks|Type into subject: stocks|Type in the subject stocks|Type stocks into the subject|Type stocks in the subject line|Put stocks in the subject|The subject is stocks|The subject should be stocks|"
                        "Subject stocks|Subject line stocks|Subject: stocks|For the subject put stocks|In the subject type stocks|In the subject line put stocks|Okay, now put stocks in the subject|Fill in the subject with stocks|Shannon, put stocks in the subject line"),
    (subject("Urgent", False), "Add urgent to the subject|Add urgent to the subject line"),
    (subject("Stocks", True), "Make the subject stocks|Set the subject to stocks|Change the subject to stocks|Can you make the subject stocks|Update the subject line to stocks"),
    (to("Taylor Reed"), "I guess type into recipients Taylor Reed|Type into recipients Taylor Reed|Type Taylor Reed into recipients|Add Taylor Reed to the recipients|Put Taylor Reed in the to field|Address it to Taylor Reed|Send it to Taylor Reed|To Taylor Reed"),
    (message(CLASS), "In the message write let's plan for another class|In the message type let's plan for another class|In the paragraph write let's plan for another class|In the paragraph or from the message. Right, let's plan for another class|"
                     "In the body say let's plan for another class|For the message say let's plan for another class|Type into the message let's plan for another class|Type let's plan for another class in the message|In the message, let's plan for another class|"
                     "The message should say let's plan for another class"),
    (("steps", [to("Taylor.iv"), subject("Date", True), message("Let's plan for 5 o'clock.")]), "Type 2, Taylor.iv, make the subject, date, then let's say, let's plan for 5 o'clock for the paragraph"),
    (("steps", [to("Taylor Reed"), subject("Stocks"), message(CLASS)]), "To Taylor Reed, subject stocks, message let's plan for another class|Put Taylor Reed in the recipients, put stocks in the subject, and in the message say let's plan for another class"),
    (("steps", [subject("Stocks", True), message(CLASS)]), "Make the subject stocks and in the message write let's plan for another class|Make the subject stocks and the message let's plan for another class"),
    (subject("Lunch tomorrow"), "Pipe into the subject lunch tomorrow|Tape into the subject lunch tomorrow"),
    (to("Taylor"), "Type into recipients tailor|But tailor in the recipients|Put tailor in the recipients"),
    (to("taylor@example.com"), "To taylor@example.com|Put taylor@example.com in the recipients"),
]:
    for text in ways.split("|"):
        check(text, say(text), wanted)
check("the inbox, before you've started one", [say(text, INBOX) for text in ("Put stocks in the subject", "In the message write let's plan for another class")], [subject("Stocks"), message(CLASS)])
check("click compose first", say("Click compose and make the subject stocks", INBOX), ("steps", [("press", ("compose", "button")), subject("Stocks", True)]))
check("in the Mail app", say("Make the subject stocks", "", "com.apple.mail"), subject("Stocks", True))

# not about a box
for text, page in {
    "Change the subject of this sentence": WRITING, "Make the title bigger": WRITING, "Message Katie I'm running late": WRITING, "To be honest I'm not sure": WRITING, "Two tickets please": WRITING, "The message is loud and clear": WRITING, "Subject to change": NEWS, "To Taylor Reed": NEWS,
    "But I said that in the message": WRITING, "Subject stocks": NEWS, "The body of the email is too long": WRITING, "Change the subject": WRITING, "Make the subject catchier": WRITING,
}.items():
    got = say(text, page)
    check(text, bool(got) and "fill" in str(got), False)
for text in ("Make the subject stocks", "In the message write let's plan for another class", "To Taylor Reed, subject stocks", "Put stocks in the subject"):
    check(f"{text} (in Claude)", say(text, "", "com.anthropic.claudefordesktop") is None or "fill" not in str(say(text, "", "com.anthropic.claudefordesktop")))

# ---------------------------------------------------------------- the boxes, and the cursor

SAID, KEYS, BOXES = [], [], {}
hud.tell = lambda words, seconds=None: SAID.append(words) or None
CLOCK = [0.0]
clock = types.SimpleNamespace(time=lambda: CLOCK[0], sleep=lambda seconds: CLOCK.__setitem__(0, CLOCK[0] + seconds))
filling.time = buttons.time = clock


class Box:
    """A box on a page. slow: how long the page takes to move the cursor there. deaf: it doesn't take it when asked, only from a click."""

    def __init__(self, name, spot, words="", slow=0.0, deaf=False, role="AXTextField"):
        self.name, self.spot, self.words, self.slow, self.deaf, self.role = name, spot, words, slow, deaf, role


CURSOR = {"now": None, "next": None, "at": 0.0}


def cursor():
    if CURSOR["next"] and CLOCK[0] >= CURSOR["at"]:
        CURSOR.update(now=CURSOR["next"], next=None)
    return CURSOR["now"]


def ask(element, *names):
    if element == "the app":
        return [cursor() if name == "AXFocusedUIElement" else None for name in names]
    return [element.words if name == "AXValue" else None for name in names]


def press(thing):
    if thing.role in buttons.FIELDS and not thing.element.deaf:
        CURSOR.update(next=thing.element, at=CLOCK[0] + thing.element.slow)
    KEYS.append(("press", thing.name)) if thing.role not in buttons.FIELDS else None
    return True


def click_at(spot):
    CURSOR.update(next=next(box for box in BOXES["here"] if box.spot == spot), at=CLOCK[0])
    return True


class Facts:
    def __init__(self, element):
        self.element, self.role, self.spot, self.value = element, element.role, element.spot, element.words
        self.name = lambda deep=3: element.name


buttons.ask, buttons.press, buttons.click_at, buttons.Facts, buttons.window = ask, press, click_at, Facts, lambda app: ("a window", (0, 0, 1000, 800))
buttons.things = lambda app, everything=False: [buttons.Thing(box.role, box.name, box.spot, box) for box in BOXES["here"]]
screen.ready = lambda place: "the app"
mac.front = lambda: {"name": "Safari", "app": "com.apple.Safari", "page": BOXES.get("page", WRITING), "pid": "501", "title": ""}
mac.safe_to_type = lambda place, pressing_enter=False: BOXES.get("safe", True)
mac.wait_for_your_hand = lambda limit=20: None
mac.press = lambda key, *held, times=1: KEYS.append((key, *held)) or True
mac.email_for = lambda who: ("Sam Reed", "sam@example.com") if who == "Sam" else (None, None)


def paste(words):
    KEYS.append(("pasted", cursor().name if cursor() else "", words))
    return True


mac.paste = paste


def fill(what, *boxes, **more):
    SAID.clear(), KEYS.clear(), BOXES.clear()
    CURSOR.update(now=boxes[0] if boxes else None, next=None)
    BOXES.update(here=boxes, **more)
    return filling.do(what)


mail = lambda **slow: (Box("Subject", (10, 60, 400, 20), slow=slow.get("subject", 0.0)), Box("To recipients", (10, 20, 400, 20)), Box("Message Body", (10, 100, 400, 300), slow=slow.get("message", 0.0), deaf=slow.get("deaf", False), role="AXTextArea"))
check("the subject", (fill(("subject", "Stocks", False), *mail()), KEYS), (True, [("pasted", "Subject", "Stocks")]))
check("the message, on a page that takes a moment", (fill(("message", CLASS, False), *mail(message=0.4)), KEYS), (True, [("pasted", "Message Body", CLASS)]))
check("a box that only takes a click", (fill(("message", CLASS, False), *mail(deaf=True)), KEYS), (True, [("pasted", "Message Body", CLASS)]))
buttons.click_at = lambda spot: True
check("the cursor never gets there, so nothing is typed", (fill(("message", CLASS, False), *mail(deaf=True)), KEYS, "couldn't get the cursor" in SAID[-1]), (False, [], True))
buttons.click_at = click_at
check("someone in your contacts", (fill(("to", "Sam", False), *mail()), KEYS, SAID[-1]), (True, [("pasted", "To recipients", "sam@example.com")], "To Sam Reed, sam@example.com"))
check("someone who isn't", (fill(("to", "Taylor Reed", False), *mail()), KEYS, "pick the right one" in SAID[-1]), (True, [("pasted", "To recipients", "Taylor Reed")], True))
full = (Box("Subject", (10, 60, 400, 20), "Old"), Box("Message Body", (10, 100, 400, 300), "Hello", role="AXTextArea"))
check("make the subject something else", (fill(("subject", "Stocks", True), *full), KEYS), (True, [("a", "command"), ("pasted", "Subject", "Stocks")]))
check("adding to a message leaves what's there", (fill(("message", CLASS, False), *full), KEYS), (True, [("pasted", "Message Body", CLASS)]))
check("adding to a subject", (fill(("subject", "Urgent", False), *full), KEYS), (True, [("right", "command"), ("pasted", "Subject", " Urgent")]))
check("one sentence after another", (fill(("message", CLASS, False), *mail()), filling.do(("message", "See you there.", False)), KEYS), (True, True, [("pasted", "Message Body", CLASS), ("pasted", "Message Body", "See you there.")]))
BOXES["here"][2].words = CLASS
check("with a space between them", (filling.do(("message", "See you there.", False)), KEYS[-1]), (True, ("pasted", "Message Body", " See you there.")))
check("an empty box has nothing to replace", (fill(("subject", "Stocks", True), *mail()), KEYS), (True, [("pasted", "Subject", "Stocks")]))
check("new lines", (fill(("message", "Hi Sam new paragraph let's meet", False), *mail()), KEYS), (True, [("pasted", "Message Body", "Hi Sam\n\nlet's meet")]))
check("no email open", (fill(("subject", "Stocks", False), Box("Search mail", (0, 0, 9, 9)), page=INBOX), KEYS, SAID[-1]), (False, [], "I don't see a box for the subject here. Say \u201cclick compose\u201d first."))
check("a page where Shannon doesn't type", (fill(("subject", "Stocks", False), *mail(), safe=False), KEYS), (False, []))
folded = Box("Recipients", (10, 20, 400, 20), role="AXButton")
check("recipients folded into one line", (fill(("to", "Taylor Reed", False), Box("Subject", (10, 60, 400, 20)), folded), ("press", "Recipients") in KEYS, [key for key in KEYS if key[0] == "pasted"]), (False, True, []))
post = Box("Text editor for creating content", (10, 100, 400, 300), role="AXTextArea")
check("a post", (fill(("message", "Shannon is on GitHub.", False), post), KEYS), (True, [("pasted", "Text editor for creating content", "Shannon is on GitHub.")]))
check("nothing is ever sent", not any("enter" in str(key) or "Send" in str(key) for key in KEYS))

print(f"{checked - wrong} of {checked} right")
sys.exit(bool(wrong))
