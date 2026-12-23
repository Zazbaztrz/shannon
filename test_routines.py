"""Checks what Shannon does over and over: "every weekday at 9:15, pull up MNQ". Run: python3 test_routines.py"""

import sys
import tempfile
import threading
import time
from datetime import date, datetime
from pathlib import Path

import commands
import controls
import everyday
import lessons
import right_now
import routines
import scripts
import shortcuts

HOME = Path(tempfile.mkdtemp())
scripts.SETTINGS, lessons.FILE = HOME / "my_speed.json", HOME / "my_lessons.json"  # yours are left alone
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Calendar", "Reminders", "thinkorswim")}
right_now.new_york = lambda: datetime.now().replace(microsecond=0)  # this Mac is on New York time
SAID = []
routines.tell = lambda text, *_: SAID.append(text)
checked = wrong = 0
WEEKDAYS, ALL, NONE = [0, 1, 2, 3, 4], [0, 1, 2, 3, 4, 5, 6], None


def check(what, got, wanted=True):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def ask(text, where="https://www.nytimes.com/a", app="com.apple.Safari"):
    controls.FRONT.update(app=app, page=where, title="")
    commands.LAST.clear(), commands.OPENED.clear(), commands.DID.clear()
    return commands.parse(commands.fix_words(text))


# ---------------------------------------------------------------- setting one up
for text, wanted in {
    "Every weekday at 9:15, pull up MNQ": (WEEKDAYS, "9:15", "pull up MNQ"), "Every weekday at 9:15 pull up a chart of MNQ": (WEEKDAYS, "9:15", "pull up a chart of MNQ"), "Pull up MNQ every weekday at 9:15": (WEEKDAYS, "9:15", "Pull up MNQ"),
    "At 9:15 every weekday, pull up MNQ": (WEEKDAYS, "9:15", "pull up MNQ"), "Pull up MNQ at 9:15 every weekday": (WEEKDAYS, "9:15", "Pull up MNQ"), "Every morning at 9 open TradingView": (ALL, "9:00", "open TradingView"), "Open TradingView every morning at 9": (ALL, "9:00", "Open TradingView"),
    "Every day at 9 AM open TradingView": (ALL, "9:00", "open TradingView"), "Every day at 5 open Notes": (ALL, "17:00", "open Notes"), "Every night at 11 lock my computer": (ALL, "23:00", "lock my computer"), "Every night at 12 turn off my screen": (ALL, "0:00", "turn off my screen"),
    "Every Monday at 10 open my calendar": ([0], "10:00", "open my calendar"), "On Mondays at 10 open my calendar": ([0], "10:00", "open my calendar"), "Every Tuesday and Thursday at 2 pull up my calendar": ([1, 3], "14:00", "pull up my calendar"), "On weekdays at 9:25, pull up a chart of NQ": (WEEKDAYS, "9:25", "pull up a chart of NQ"),
    "Monday through Friday at 9:20 pull up MNQ on the one minute": (WEEKDAYS, "9:20", "pull up MNQ on the one minute"), "Every trading day at 9:20 pull up MNQ": ("trading", "9:20", "pull up MNQ"), "On weekends at 10 open YouTube": ([5, 6], "10:00", "open YouTube"),
    "Every day when the market opens, pull up MNQ": (ALL, "open", "pull up MNQ"), "Whenever the market opens pull up MNQ": ("trading", "open", "pull up MNQ"), "Every time the market closes, pull up my charts": ("trading", "close", "pull up my charts"), "Pull up MNQ whenever the market opens": ("trading", "open", "Pull up MNQ"),
    "Every weekday at the open pull up a chart of ES": (WEEKDAYS, "open", "pull up a chart of ES"), "Every weekday at noon pause the music": (WEEKDAYS, "12:00", "pause the music"), "Every weekday at 8:30 AM ask Claude what's moving in futures": (WEEKDAYS, "8:30", "ask Claude what's moving in futures"),
    "Every morning at 8 open TradingView and Gmail": (ALL, "8:00", "open TradingView and Gmail"), "Can you pull up MNQ every weekday at 9:15 please": (WEEKDAYS, "9:15", "pull up MNQ"), "From now on, every weekday at 9:15 pull up MNQ": (WEEKDAYS, "9:15", "pull up MNQ"), "Every weekday at 9.15, pull up MNQ": (WEEKDAYS, "9:15", "pull up MNQ"),
    "I want MNQ pulled up every weekday at 9:15": (WEEKDAYS, "9:15", "open MNQ"), "Make it so TradingView opens every morning at 9": (ALL, "9:00", "open TradingView"), "Set it up so that every weekday at 9:15 you pull up MNQ": (WEEKDAYS, "9:15", "pull up MNQ"), "Every morning when the market opens show me MNQ": (ALL, "open", "show me MNQ"),
    "Every weekday at half past nine pull up MNQ": (WEEKDAYS, "9:30", "pull up MNQ"), "Every weekday at a quarter to four pull up SPY": (WEEKDAYS, "15:45", "pull up SPY"),
    "Shannon, every morning at 9 open TradingView": (ALL, "9:00", "open TradingView"), "Each weekday at 4 PM pull up the heat map": (WEEKDAYS, "16:00", "pull up the heat map"), "Every Friday at 3:45 pull up SPY": ([4], "15:45", "pull up SPY"), "Every day at 9 30 pull up SPY": (ALL, "9:30", "pull up SPY"),
}.items():
    check(text, ask(text), ("every", wanted))
    check(f"{text} (in Claude)", ask(text, "", "com.anthropic.claudefordesktop"), ("every", wanted))
shortcuts_were = shortcuts.expand
shortcuts.expand = lambda text: "open TradingView and Gmail" if "morning routine" in text.lower() else None
check("your own shortcut, every day", ask("Every weekday at 9 do my morning routine"), ("every", (WEEKDAYS, "9:00", "do my morning routine")))
shortcuts.expand = shortcuts_were
for text in ("Every morning I open TradingView", "Every day is a new day", "Remind me every day at 9 to take my vitamins", "Every weekday at 9 remind me to check the VIX", "What should I do every morning at 9", "Every stock I pick goes down", "I go to the gym every day at 5", "Write a script that runs every weekday at 9:15",
             "Every 5 minutes pull up MNQ", "Pull up every chart", "Every hour open TradingView", "Send Katie a text every morning at 8", "Click the first link every day at 9", "Every weekday at 9:15 buy one MNQ", "Schedule a meeting every Monday at 10", "Daily chart of Nvidia", "Pull up the daily", "Every other day at 9 open TradingView",
             "The market opens every weekday at 9:30", "Make a plan for every day at work", "Email my professor every Friday at 3"):
    got = ask(text)
    check(f"{text} (not one)", bool(got) and got[0] in ("every", "routines"), False)
check("nothing that goes by what's on the screen", (ask("Every weekday at 9:15 scroll down") or ("",))[0] in ("refuse", ""), True)

# ---------------------------------------------------------------- when it's next
one = {"days": WEEKDAYS, "at": "9:15", "does": "pull up MNQ"}
for now, wanted in {(2026, 12, 23, 8, 0): (2026, 12, 23, 9, 15), (2026, 12, 23, 9, 15): (2026, 12, 24, 9, 15), (2026, 12, 25, 12, 0): (2026, 12, 28, 9, 15), (2026, 12, 26, 3, 0): (2026, 12, 28, 9, 15)}.items():
    check(f"weekdays after {now}", routines.next_time(one, datetime(*now)), datetime(*wanted))
for at, now, wanted in (("open", (2026, 12, 24, 16, 0), (2026, 12, 28, 9, 30)), ("close", (2026, 12, 24, 9, 0), (2026, 12, 24, 13, 0)), ("close", (2026, 12, 23, 9, 0), (2026, 12, 23, 16, 0)), ("9:20", (2026, 12, 24, 12, 0), (2026, 12, 28, 9, 20))):
    check(f"trading days at {at} after {now}", routines.next_time({"days": "trading", "at": at, "does": "x"}, datetime(*now)), datetime(*wanted))  # Christmas is closed, and Christmas Eve closes early
check("a weekday that's a holiday still counts as a weekday", routines.on_that_day(one, date(2026, 12, 25)), datetime(2026, 12, 25, 9, 15))
check("the market's bell doesn't ring on a holiday", routines.on_that_day({"days": ALL, "at": "open", "does": "x"}, date(2026, 12, 25)), None)

# ---------------------------------------------------------------- doing them once, on time or a little late
kept = [{"days": WEEKDAYS, "at": "9:15", "does": "pull up MNQ", "done": 0}, {"days": WEEKDAYS, "at": "9:00", "does": "open Notes", "done": 0}, {"days": [5], "at": "9:00", "does": "open YouTube", "done": 0}]
check("before it's time", routines.due_now(kept, datetime(2026, 12, 23, 8, 59, 50)), [])
check("one of them", routines.due_now(kept, datetime(2026, 12, 23, 9, 0, 3)), ["open Notes"])
check("only once", routines.due_now(kept, datetime(2026, 12, 23, 9, 0, 8)), [])
check("the other, when the Mac woke up late", routines.due_now(kept, datetime(2026, 12, 23, 10, 40)), ["pull up MNQ"])
check("the next day, much too late", routines.due_now(kept, datetime(2026, 12, 24, 14, 0)), [])
check("and it doesn't come back that day", routines.due_now(kept, datetime(2026, 12, 24, 14, 1)), [])
check("the Saturday one", routines.due_now(kept, datetime(2026, 12, 26, 9, 0, 1)), ["open YouTube"])

# ---------------------------------------------------------------- keeping them, hearing them, stopping them
check("nothing yet", ask("What do you do every day"), ("routines", "list"))
check("stopping nothing isn't a command", ask("Stop doing that every morning"), None)
routines.every((WEEKDAYS, "9:15", "pull up MNQ"))
check("it says what it will do", "Every weekday at 9:15 AM: pull up MNQ" in SAID[-1])
check("it's kept", [one["does"] for one in routines.saved()], ["pull up MNQ"])
check("setting it up after its time doesn't set it off", routines.due_now(routines.saved(), datetime.now()), [])
routines.every((WEEKDAYS, "9:15", "Pull up MNQ"))
check("the same one twice is one", len(routines.saved()), 1)
routines.every(("trading", "close", "pull up my charts"))
routines.every((ALL, "9:00", "open TradingView and Gmail"))
for text in ("What are you doing for me every day", "What do you do every day", "What are my routines", "List my routines", "What do you do every morning", "What routines do I have", "Do I have any routines"):
    check(text, ask(text), ("routines", "list"))
for text, wanted in {"Stop opening TradingView every morning": "opening TradingView", "Don't pull up MNQ every day anymore": "pull up MNQ", "Stop pulling up MNQ every weekday": "pulling up MNQ", "Stop doing that every day": "<last>", "Don't do that every morning": "<last>", "Cancel my routines": "<all>", "Cancel all my routines": "<all>",
                     "Cancel my morning routine": "morning", "Delete the MNQ routine": "MNQ", "Cancel the 9:15 routine": "9:15", "Turn off the daily MNQ thing": "MNQ", "Stop doing the 9:15 thing": "9:15", "You don't have to open TradingView every day anymore": "open TradingView"}.items():
    check(text, ask(text), ("routines", ("stop", wanted)))
for text in ("Stop the music", "Cancel that", "Stop", "Don't open that every single tab", "Delete the file", "Stop talking every time I say something"):
    got = ask(text)
    check(f"{text} (something else)", bool(got) and got[0] == "routines", False)
check("stop one by what it does", routines.routines(("stop", "opening TradingView")) and [one["does"] for one in routines.saved()], ["Pull up MNQ", "pull up my charts"])
check("stop one by its time", routines.routines(("stop", "9:15")) and [one["does"] for one in routines.saved()], ["pull up my charts"])
check("one it doesn't have", routines.routines(("stop", "playing jazz at 7")) if len(routines.saved()) > 1 else False, False)
check("stop the last", routines.routines(("stop", "<last>")) and routines.saved(), [])
check("taking it back", commands.taken_back(("every", (ALL, "9:00", "open Notes"))), ("routines", ("stop", "<last>")))

# ---------------------------------------------------------------- the one that watches the clock
did, enough = [], threading.Event()
now = datetime.now()
routines.save([{"days": ALL, "at": f"{now.hour}:{now.minute:02}", "does": "open Notes", "done": 0}, {"days": ALL, "at": f"{now.hour}:{now.minute:02}", "does": "pull up MNQ", "done": time.time()}])
routines.watch(did.append, 0.05, enough)
time.sleep(0.6)
enough.set()
check("it does what's due, once, and not what's done", did, ["open Notes"])
check("and remembers that it did", all(one["done"] > time.time() - 60 for one in routines.saved()))
scripts.SETTINGS.write_text('{"every": [{"oops": 1}, 5, {"days": [1], "at": "9:00", "does": "open Notes"}], "cores": 4}')
check("a broken one is left out", [one["does"] for one in routines.saved()], ["open Notes"])
together = [threading.Thread(target=scripts.remember, kwargs={f"k{n}": n}) for n in range(20)]
[thread.start() for thread in together], [thread.join() for thread in together]
check("saving from several places loses nothing", all(scripts.settings().get(f"k{n}") == n for n in range(20)) and scripts.settings()["cores"] == 4)

print(f"{checked} checks of what repeats, {wrong} wrong")
sys.exit(bool(wrong))
