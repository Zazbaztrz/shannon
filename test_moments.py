"""Checks what Shannon does when something else happens: "whenever I open TradingView, turn on do not disturb". Run: python3 test_moments.py"""

import sys
import tempfile
from pathlib import Path

import commands
import controls
import lessons
import mac
import moments
import routines
import scripts

HOME = Path(tempfile.mkdtemp())
scripts.SETTINGS, lessons.FILE = HOME / "my_speed.json", HOME / "my_lessons.json"  # yours are left alone
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Zoom", "Spotify", "Slack", "Microsoft Excel", "Visual Studio Code", "Mail")}
SAID = []
routines.tell = lambda text, *_: SAID.append(text)
moments.out_loud = lambda text: SAID.append(text)
checked = wrong = 0


def check(what, got, wanted=True):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def ask(text, page="https://www.nytimes.com/a", app="com.apple.Safari"):
    controls.FRONT.update(app=app, page=page, title="", name="")
    commands.LAST.clear(), commands.OPENED.clear(), commands.DID.clear()
    return commands.parse(commands.fix_words(text))


# setting one up
OPEN = lambda name, **more: {"when": "open", "name": name, **more}
for text, at, does in (
    ("Whenever I open TradingView, turn on do not disturb", OPEN("TradingView", site="www.tradingview.com"), "turn on do not disturb"), ("When I open Zoom turn the volume up", OPEN("Zoom"), "turn the volume up"), ("Every time I open Excel, open my downloads", OPEN("Microsoft Excel"), "open my downloads"),
    ("Turn on do not disturb whenever I open Zoom", OPEN("Zoom"), "Turn on do not disturb"), ("Shannon, any time I go to YouTube, set the volume to 40", OPEN("YouTube", site="www.youtube.com"), "set the volume to 40"), ("As soon as I open Slack, open Gmail", OPEN("Slack"), "open Gmail"),
    ("When I close Zoom, play my liked songs", {"when": "close", "name": "Zoom"}, "play my liked songs"), ("Whenever I quit Zoom turn off do not disturb", {"when": "close", "name": "Zoom"}, "turn off do not disturb"),
    ("Every time I open my laptop, pull up my charts", {"when": "wake"}, "pull up my charts"), ("When I open my Mac in the morning, open Gmail and TradingView", {"when": "wake", "morning": True}, "open Gmail and TradingView"), ("Whenever I wake up my computer, pull up MNQ", {"when": "wake"}, "pull up MNQ"),
    ("Pull up my charts whenever I open my laptop in the morning", {"when": "wake", "morning": True}, "Pull up my charts"), ("The next time I open Slack, turn it down", OPEN("Slack", once=True), "turn it down"), ("Next time I open my Mac, open the New York Times", {"when": "wake", "once": True}, "open the New York Times"),
    ("When my battery gets to 20 percent, let me know", {"when": "battery", "at": 20}, "let me know"), ("If my battery gets low, tell me", {"when": "battery", "at": 20}, "tell me"), ("Whenever my battery drops below thirty percent, turn the brightness down", {"when": "battery", "at": 30}, "turn the brightness down"),
    ("When I plug in my Mac, turn the brightness up", {"when": "plugged in"}, "turn the brightness up"), ("Whenever I unplug my laptop, turn the brightness down", {"when": "unplugged"}, "turn the brightness down"),
    ("Remind me to check my stops when I open TradingView", OPEN("TradingView", site="www.tradingview.com"), "Remind me to check my stops"), ("When I open Gmail, remind me to email Katie", OPEN("Gmail", site="mail.google.com"), "remind me to email Katie"), ("Whenever I open TradingView, ask Claude what's moving in futures", OPEN("TradingView", site="www.tradingview.com"), "ask Claude what's moving in futures"),
):
    check(text, ask(text), ("every", ("moment", at, does)))
    check(f"{text}  (with Claude in front)", ask(text, "", "com.anthropic.claudefordesktop"), ("every", ("moment", at, does)))
for text in ("When I open Excel it crashes", "When I open the door the dog barks", "When I open Safari, why does it freeze?", "What should I do when I open TradingView", "When I open Zoom", "When I open a position, turn on do not disturb", "Whenever I open my mouth, close the window", "Whenever I open Zoom, buy two shares of Nvidia", "When I opened Zoom it was loud",
             "If I open YouTube, what should I watch", "When I close my eyes, turn it down", "When can I open Zoom", "Open Zoom", "Turn the volume up", "When my battery dies what happens", "I like it when I open Spotify and hear jazz"):
    got = ask(text)
    check(f"{text}  (not one of these: {got})", bool(got) and got[0] == "every", False)
got = ask("Whenever I open TradingView, click the first link")
check("what goes by the screen can't be put off", got and got[0], "refuse")
check("a time still works the way it did", ask("Every weekday at 9:15, pull up MNQ"), ("every", ([0, 1, 2, 3, 4], "9:15", "pull up MNQ")))
check("and so does the market opening", ask("Whenever the market opens, pull up MNQ"), ("every", ("trading", "open", "pull up MNQ")))

for text, steps in (("When I open my laptop in the morning, open Gmail and Google Calendar", 2), ("Whenever I open my Mac, open my charts and Gmail", 2), ("Every weekday at 9:15, open Gmail and Google Calendar", 2)):
    got = ask(text)
    check(f"{text}  (opening a calendar has no time of its own)", got and got[0], "every")
    check(f"{text}  (does both)", len(ask(got[1][2])[1]), steps)

# kept with the routines: listed, stopped and undone the same way
scripts.remember(every=None)
SAID.clear()
for text in ("Whenever I open TradingView, turn on do not disturb", "When I open my Mac in the morning, pull up my charts", "Every weekday at 9:15, pull up MNQ", "The next time I open Slack, turn it down"):
    check(f"set up: {text}", routines.every(ask(text)[1]))
check("it says what it'll do", "Whenever you open TradingView: turn on do not disturb" in SAID[0], True)
check("and that it's only once", "The next time you open Slack: turn it down" in SAID[3], True)
check("in the morning", "Whenever you open your Mac in the morning: pull up my charts" in SAID[1], True)
spoken = []
mac.speak = lambda words: spoken.append(words) or True
routines.routines("list")
check("the list has all of them", all(part in spoken[-1] for part in ("open TradingView", "open your Mac in the morning", "9:15", "open Slack")), True)
check("stopping one by what sets it off", ask("Stop doing that when I open Slack"), ("routines", ("stop", "Slack")))
routines.routines(("stop", "Slack"))
check("only that one is gone", [one["at"].get("name") if isinstance(one["at"], dict) else one["at"] for one in routines.saved()], ["TradingView", None, "9:15"])
check("don't, by what it does", ask("Don't turn on do not disturb when I open TradingView anymore"), ("routines", ("stop", "TradingView")))
routines.routines(("stop", "<last>"))
check("cancel that takes back the last one", len(routines.saved()), 2)
routines.routines(("stop", "<all>"))
check("all of them", routines.saved(), [])
check("nothing to stop, so it's not about this", (ask("Stop doing that when I open Slack") or ("",))[0] != "routines", True)

# when they go off
TV = {"name": "Safari", "app": "com.apple.Safari", "page": "https://www.tradingview.com/chart/?symbol=SPY"}
NEWS = {"name": "Safari", "app": "com.apple.Safari", "page": "https://www.cnbc.com/"}
ZOOM, NOTES, EXCEL, CODE = ({"name": name, "app": app, "page": ""} for name, app in (("zoom.us", "us.zoom.xos"), ("Notes", "com.apple.Notes"), ("Microsoft Excel", "com.microsoft.Excel"), ("Code", "com.microsoft.VSCode")))


def play(rules, looks, start=1_000_000.0):
    """What goes off, look by look. Each look is (seconds since the one before, what's in front, what's running, how long since you touched the Mac, (battery, plugged in))."""
    around, now, done = moments.Around(), start, []
    kept = [{"days": "moment", "at": at, "does": does, "done": 0} for at, does in rules]
    for wait, front, running, idle, power in looks:
        now += wait
        done.append([one["does"] for one in around.look(kept, now, front, running, idle, power)])
    return done


A = (80, True)
rule = [(OPEN("TradingView", site="www.tradingview.com"), "quiet")]
check("opening the site sets it off once", play(rule, [(3, NEWS, set(), 0, A), (3, TV, set(), 0, A), (3, TV, set(), 0, A), (3, NEWS, set(), 0, A), (3, TV, set(), 0, A)]), [[], ["quiet"], [], [], []])
check("it's already up when Shannon starts", play(rule, [(3, TV, set(), 0, A), (3, TV, set(), 0, A)]), [[], []])
check("again after ten minutes somewhere else", play(rule, [(3, NEWS, set(), 0, A), (3, TV, set(), 0, A)] + [(60, NEWS, set(), 0, A)] * 11 + [(3, TV, set(), 0, A)])[-1], ["quiet"])
check("another site with that name in its address isn't it", play(rule, [(3, NEWS, set(), 0, A), (3, {**NEWS, "page": "https://www.google.com/search?q=www.tradingview.com"}, set(), 0, A)]), [[], []])
rule = [(OPEN("Zoom"), "loud")]
check("an app that wasn't running", play(rule, [(3, NOTES, {"Notes"}, 0, A), (3, ZOOM, {"Notes", "zoom.us"}, 0, A), (3, NOTES, {"Notes", "zoom.us"}, 0, A), (3, ZOOM, {"Notes", "zoom.us"}, 0, A)]), [[], ["loud"], [], []])
check("closed and opened again right away", play(rule, [(3, NOTES, {"Notes"}, 0, A), (3, ZOOM, {"zoom.us"}, 0, A), (3, NOTES, {"Notes"}, 0, A), (3, ZOOM, {"zoom.us"}, 0, A)]), [[], ["loud"], [], ["loud"]])
check("Excel and VS Code by the names they run under", [play([(OPEN(name), "go")], [(3, NOTES, set(), 0, A), (3, front, {front["name"]}, 0, A)])[1] for name, front in (("Microsoft Excel", EXCEL), ("Visual Studio Code", CODE))], [["go"], ["go"]])
rule = [({"when": "close", "name": "Zoom"}, "music")]
check("closing an app", play(rule, [(3, ZOOM, {"zoom.us"}, 0, A), (3, NOTES, {"Notes", "zoom.us"}, 0, A), (3, NOTES, {"Notes"}, 0, A), (3, NOTES, {"Notes"}, 0, A)]), [[], [], ["music"], []])
rule = [({"when": "wake"}, "charts")]
check("opening the Mac: after a long gap, once you touch it", play(rule, [(3, NOTES, set(), 0, A), (3600, NOTES, set(), 3600, A), (3, NOTES, set(), 3603, A), (3, NOTES, set(), 1, A), (3, NOTES, set(), 0, A)]), [[], [], [], ["charts"], []])
check("a Mac that's only been left alone hasn't been opened", play(rule, [(3, NOTES, set(), 0, A)] + [(3, NOTES, set(), 900 + 3 * n, A) for n in range(4)] + [(3, NOTES, set(), 0, A)]), [[]] * 6)
import time as clock

morning = clock.mktime((2026, 12, 29, 7, 30, 0, 0, 0, -1))
rule = [({"when": "wake", "morning": True}, "charts")]
opened = [(3, NOTES, set(), 0, A), (7200, NOTES, set(), 0, A)]
check("in the morning", play(rule, opened, morning)[-1], ["charts"])
check("only the first time that morning", [day for day in play(rule, [*opened, (1800, NOTES, set(), 0, A)], morning)], [[], ["charts"], []])
check("not in the evening", play(rule, opened, morning + 12 * 3600)[-1], [])
rule = [({"when": "battery", "at": 20}, "let me know")]
check("a low battery, once", play(rule, [(3, NOTES, set(), 0, (22, False)), (60, NOTES, set(), 0, (20, False)), (60, NOTES, set(), 0, (19, False)), (60, NOTES, set(), 0, (30, True)), (60, NOTES, set(), 0, (20, False))]), [[], ["let me know"], [], [], ["let me know"]])
check("not while it's charging", play(rule, [(3, NOTES, set(), 0, (22, True)), (60, NOTES, set(), 0, (19, True))]), [[], []])
rule = [({"when": "plugged in"}, "bright"), ({"when": "unplugged"}, "dim")]
check("the charger in and out", play(rule, [(3, NOTES, set(), 0, (50, False)), (60, NOTES, set(), 0, (50, True)), (60, NOTES, set(), 0, (50, True)), (60, NOTES, set(), 0, (50, False))]), [[], ["bright"], [], ["dim"]])
check("a Mac without a battery", play(rule, [(3, NOTES, set(), 0, None), (60, NOTES, set(), 0, None)]), [[], []])

# doing it
SAID.clear()
did = []
scripts.remember(every=[{"days": "moment", "at": OPEN("Slack", once=True), "does": "turn it down", "done": 0}, {"days": "moment", "at": OPEN("Slack"), "does": "Remind me to message Katie", "done": 0}, {"days": "moment", "at": {"when": "battery", "at": 20}, "does": "let me know", "done": 0}])
kept = routines.saved()
moments.carry_out(kept[:1], did.append)
check("it's put in line like anything you say", did, ["turn it down"])
check("once means it's gone after", len(routines.saved()), 2)
moments.carry_out(kept[1:2], did.append)
check("a reminder is told, not made into another one", (did, "message Katie" in SAID[-1]), (["turn it down"], True))
moments.AROUND.power = (18, False)
moments.carry_out(kept[2:], did.append)
check("let me know says it", "18 percent" in SAID[-1])
check("reading the battery", [moments.battery_of(words) for words in ("Now drawing from 'Battery Power'\n -InternalBattery-0 (id=1)\t47%; discharging; 3:10 remaining present: true", "Now drawing from 'AC Power'\n -InternalBattery-0 (id=1)\t100%; charged; 0:00 remaining present: true", "Now drawing from 'AC Power'\n", "")], [(47, False), (100, True), None, None])
check("reading what's running", moments.names_of("/System/Library/CoreServices/Finder.app/Contents/MacOS/Finder\n/Applications/zoom.us.app/Contents/MacOS/zoom.us\n/Applications/zoom.us.app/Contents/Frameworks/CptHost.app/Contents/MacOS/CptHost\n/usr/sbin/cfprefsd\n"), {"Finder", "zoom.us"})
# the whole look around, with a pretend Mac
asked, IN_FRONT, RUNNING = [], [NOTES], ["/System/Applications/Notes.app/Contents/MacOS/Notes\n"]
mac.front = lambda: asked.append("front") or dict(IN_FRONT[0])
mac.idle_for = lambda: None  # some Macs won't say
moments.asked_of = lambda *command: asked.append(command[0]) or {"ps": RUNNING[0], "pmset": "Now drawing from 'Battery Power'\n -InternalBattery-0 (id=1)\t47%; discharging\n", "lsappinfo": f"ASN:0x0-{IN_FRONT[0]['name']}:"}[command[0]]
moments.AROUND.__init__()
did.clear()
check("nothing set up, so nothing gets looked at", (moments.look([], did.append), asked), (False, []))
scripts.remember(every=[{"days": "moment", "at": OPEN("Zoom"), "does": "turn the volume up", "done": 0}, {"days": [0], "at": "9:15", "does": "pull up MNQ", "done": 0}])
check("the first look only sees what's there", (moments.look(routines.saved(), did.append), did), (True, []))
IN_FRONT[0], RUNNING[0] = ZOOM, RUNNING[0] + "/Applications/zoom.us.app/Contents/MacOS/zoom.us\n"
moments.look(routines.saved(), did.append)
check("then Zoom opens", did, ["turn the volume up"])
moments.look(routines.saved(), did.append)
check("and it isn't done twice", did, ["turn the volume up"])
check("the battery is only read when it matters", "pmset" in asked, False)
asked.clear()
moments.look(routines.saved(), did.append)
check("the slow question is only asked when another app has come forward", "front" in asked, False)
scripts.remember(every=[{"days": "moment", "at": OPEN("TradingView", site="www.tradingview.com"), "does": "turn on do not disturb", "done": 0}])
for IN_FRONT[0] in (NOTES, NEWS, TV):  # the same app twice, with another page
    moments.look(routines.saved(), did.append)
check("or when it's a browser, where the page can change", did, ["turn the volume up", "turn on do not disturb"])
scripts.remember(every=[{"days": "moment", "at": OPEN("Zoom"), "does": "turn the volume up", "done": 5}, {"days": [0], "at": "9:15", "does": "pull up MNQ", "done": 0}])
check("it wrote down when", routines.saved()[0]["done"] > 0 and routines.saved()[1]["done"] == 0)

# the self-check says whether it can notice things on this Mac, and never which apps are open
import checkup

before, moments.asked_of = moments.asked_of, lambda *command: {"ps": "/System/Library/CoreServices/Finder.app/Contents/MacOS/Finder\n/System/Applications/Notes.app/Contents/MacOS/Notes\n", "pmset": "Now drawing from 'AC Power'\n -InternalBattery-0 (id=1)\t81%; charging\n", "lsappinfo": "ASN:0x0-0x5f05f:"}[command[0]]
check("everything can be noticed", checkup.noticing(), (True, "2 apps, the one in front, and a battery at 81% that's plugged in"))
moments.asked_of = lambda *command: ""
check("nothing can", checkup.noticing()[0], False)
moments.asked_of = before

import hands

check("Claude can't set one up", "every" in hands.MAY_DO, False)

# asking what's set up
for text in ("What have I set up?", "What rules do I have", "List my automations", "What happens when I open TradingView?", "What do you do when I open Zoom", "What do you do every day?", "Show me my rules", "What automations do I have"):
    check(text, ask(text), ("routines", "list"))
scripts.remember(every=[{"days": "moment", "at": OPEN("Slack"), "does": "turn it down", "done": 0}])
for text in ("Stop all my automations", "Delete all my rules", "Cancel all my routines"):
    check(text, ask(text), ("routines", ("stop", "<all>")))
scripts.remember(every=None)
for text in ("What are the rules of golf", "What happens when I open a Roth IRA", "What do you do for fun", "What automations could I build for work"):
    check(f"{text}  (not that)", (ask(text) or ("",))[0] != "routines", True)

print(f"{checked} checks of what happens when, {wrong} wrong")
sys.exit(bool(wrong))
