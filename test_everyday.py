"""Checks the everyday things: later, lists, calls, new documents, events and what you were working on. Run: python3 test_everyday.py"""

import os
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import commands
import controls
import everyday
import lessons
import right_now

lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"  # yours is left alone
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
APPS = ("Spotify", "Safari", "Notes", "Claude", "Google Chrome", "Messages", "Calendar", "Reminders", "Numbers", "Pages", "Keynote", "TextEdit", "Freeform", "Stickies", "Discord", "Weather", "Phone")
REAL_APPS = commands.installed_apps
commands.installed_apps = lambda: {name.lower(): name for name in APPS}
PAGES = {"news": ("com.apple.Safari", "https://www.nytimes.com/a"), "chart": ("com.apple.Safari", "https://www.tradingview.com/chart/?symbol=NVDA"), "claude": ("com.anthropic.claudefordesktop", ""), "notes": ("com.apple.Notes", "")}
NOW = datetime(2026, 12, 22, 14, 30)  # a Tuesday afternoon
right_now.new_york = lambda: datetime.now().replace(microsecond=0)  # this Mac is on New York time
checked = wrong = 0


def fresh(where="news"):
    controls.FRONT.update(app=PAGES[where][0], page=PAGES[where][1])
    commands.LAST.clear(), commands.OPENED.clear(), commands.DID.clear()


def check(what, got, wanted):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def does(text, wanted, where="news"):
    fresh(where)
    check(f"{text}  (in {where})", commands.parse(commands.fix_words(text)), wanted)


# ---------------------------------------------------------------- later

for text, wanted in {
    "Pause the music in 10 minutes": ("14:40", "Pause the music"), "In 10 minutes pause the music": ("14:40", "pause the music"), "in ten minutes, pause the music": ("14:40", "pause the music"), "Turn off the music in half an hour": ("15:00", "Turn off the music"), "Shannon, turn off my screen in an hour": ("15:30", "Shannon, turn off my screen"),
    "At 3:55 pull up a chart of MNQ": ("15:55", "pull up a chart of MNQ"), "Pull up MNQ at 3:55": ("15:55", "Pull up MNQ"), "At 4 o'clock pull up SPY": ("16:00", "pull up SPY"), "Pull up a chart of Nvidia at 3:30": ("15:30", "Pull up a chart of Nvidia"), "at 5 PM open Notes": ("17:00", "open Notes"), "Open TradingView at 5": ("17:00", "Open TradingView"),
    "When the market closes pull up my charts": ("16:00", "pull up my charts"), "At the close, pull up a chart of SPY": ("16:00", "pull up a chart of SPY"), "Pull up a chart of MNQ when the market opens": ("23 09:30", "Pull up a chart of MNQ"), "At the open pull up a chart of MNQ on the one minute": ("23 09:30", "pull up a chart of MNQ on the one minute"),
    "At the opening bell go to TradingView": ("23 09:30", "go to TradingView"), "Tomorrow at 8 open Notes": ("23 08:00", "open Notes"), "Tonight at 9 lock my computer": ("21:00", "lock my computer"), "Put my computer to sleep at 11": ("23:00", "Put my computer to sleep"), "Lock the screen at midnight": ("23 00:00", "Lock the screen"),
    "Ask Claude what's moving at 3:45": ("15:45", "Ask Claude what's moving"), "At 3:45 ask Claude what's moving in futures": ("15:45", "ask Claude what's moving in futures"), "Play some jazz at 7 PM": ("19:00", "Play some jazz"), "Set the volume to 20 in an hour": ("15:30", "Set the volume to 20"), "In 2 hours let my Mac sleep again": ("16:30", "let my Mac sleep again"),
    "Close Notes in 20 minutes": ("14:50", "Close Notes"), "Around 4 pull up the VIX": ("16:00", "pull up the VIX"), "In an hour and a half, go to ESPN": ("16:00", "go to ESPN"), "Can you pause the music in 15 minutes please": ("14:45", "Can you pause the music"),
}.items():
    fresh("chart")
    got = everyday.later(text, NOW)
    when = got and got[0] == "later" and datetime.fromtimestamp(got[1][0])
    check(text, got and (got[0], f"{when:%d %H:%M}" if when and " " in wanted[0] else when and f"{when:%H:%M}", got[1][1]), ("later", *wanted))
for text, wanted in {"At a quarter past nine pull up MNQ": "23 09:15", "At half past nine pull up MNQ": "23 09:30", "At 9:25 pull up MNQ": "23 09:25", "At nine twenty five pull up MNQ": "23 09:25", "At nine twenty-five, pull up MNQ": "23 09:25", "At 9:25 tonight pull up MNQ": "22 21:25", "At 9:25 PM pull up MNQ": "22 21:25", "At nine twenty five open Notes": "22 21:25",
                     "At four oh five pause the music": "22 16:05", "At three fifty eight pull up SPY": "22 15:58", "At eleven ten open Notes": "22 23:10", "At nine twenty pull up MNQ and tell me what you think": "23 09:20", "At a quarter to four pull up SPY": "22 15:45", "At ten to four pull up SPY": "22 15:50", "Five minutes before the market opens pull up MNQ": "23 09:25", "Ten minutes before the close pull up my charts": "22 15:50", "Pull up MNQ five minutes before the open": "23 09:25",
                     "When the market opens tomorrow pull up MNQ": "23 09:30", "An hour after the market opens pull up the heat map": "23 10:30"}.items():
    fresh()
    got = everyday.later(text, NOW)
    check(text, got and got[0] == "later" and f"{datetime.fromtimestamp(got[1][0]):%d %H:%M}", wanted)
for said, wanted in {"At 9.25, pull up MNQ": "At 9:25, pull up MNQ", "at 9, 30, pull up": "at 9:30, pull up", "at 9 30 pull up": "at 9:30 pull up", "at 930 pull up": "at 9:30 pull up", "at 1015": "at 10:15", "at 9 pull up": "at 9 pull up", "at 25 percent": "at 25 percent", "look at 20 minutes": "look at 20 minutes", "at 2 15 minute charts": "at 2 15 minute charts", "at 250": "at 2:50", "at 9:25": "at 9:25"}.items():
    check(said, everyday.clock_right(said), wanted)
for text in """Pull up a chart of Nvidia
Remind me in 10 minutes to call Katie
Set a timer for 10 minutes
Wake me up at 7
Every morning at 9 open TradingView
Open TradingView every day at 9
Search for restaurants open at 9
Find a movie at 7
Look up flights at 6
Go to the gym at 5
What's the weather at 5
Show me the weather at 5
Text mom at 5 that I'm coming
Send Katie an email at 5
Set the volume at 10
Turn the volume to 10
Turn it up at 5
Skip ahead 10 minutes
Go back 10 minutes
Pull up SPY on the 5
Pull up the 15 minute
What will futures do in an hour
How long until 5
I have a meeting at 5
I'll be home in 10 minutes
The market opens in 10 minutes
Pull up what happened at 9:30
In 10 minutes
At 5
Tell me what happens at the open
What happens at the close
Summarize this in 10 words
Explain gamma in 5 minutes
Write a note at 5
Schedule a call at 5
Put lunch on my calendar at noon
Take a note at the meeting at 5
Next Friday at 9 open TradingView
Pull up the news in 10 years""".split("\n"):
    fresh("chart")
    check(f"not later: {text}", everyday.later(text, NOW), None)
for text, wanted in {"Call mom at 5": ("Call mom", 17), "Call Katie tomorrow at 10": ("Call Katie", 10), "FaceTime mom in an hour": ("FaceTime mom", 15), "At 6 call dad": ("Call dad", 18)}.items():  # those need you there
    fresh()
    got = everyday.later(text, NOW)
    check(text, got and (got[0], got[1][0], got[1][1].hour), ("reminder", *wanted))
for text in ("Close this tab in 5 minutes", "Scroll down in 10 minutes", "In 5 minutes click the first link", "Press enter in 10 minutes"):
    fresh()
    check(text, (everyday.later(text, NOW) or ("",))[0], "refuse")
for text, first, then, minutes in (("Pause the video for 10 minutes", ("media", "pause"), "play", 10), ("Pause it for half an hour", ("media", "pause"), "play", 30), ("Mute for 5 minutes", ("volume", ("mute", True)), "unmute", 5), ("Mute my computer for an hour", ("volume", ("mute", True)), "unmute", 60)):
    fresh()
    got = everyday.later(text, NOW)
    check(text, got and (got[0], got[1][0], got[1][1][0], got[1][1][1][1], round((got[1][1][1][0] - NOW.timestamp()) / 60)), ("steps", first, "later", then, minutes))
for text, first, then, at in (("Mute it until 5", ("volume", ("mute", True)), "unmute", "17:00"), ("Mute until five PM", ("volume", ("mute", True)), "unmute", "17:00"), ("Mute my Mac until 7:30", ("volume", ("mute", True)), "unmute", "19:30"), ("Pause the music until 6", ("media", "pause"), "play", "18:00"), ("Keep it muted until 7", ("volume", ("mute", True)), "unmute", "19:00"),
                              ("Mute everything until the market closes", ("volume", ("mute", True)), "unmute", "16:00")):
    fresh()
    got = everyday.later(text, NOW)
    check(text, got and (got[0], got[1][0], got[1][1][0], got[1][1][1][1], f"{datetime.fromtimestamp(got[1][1][1][0]):%H:%M}"), ("steps", first, "later", then, at))
for text, wanted in {"Mute it until I say so": ("volume", ("mute", True)), "Pause it until I'm back": ("media", "pause"), "Mute it until the song is over": None}.items():
    fresh()
    check(text, everyday.later(text, NOW), wanted)
for text in ("Pause for a second", "Pause it for a minute", "Mute for a sec"):
    fresh()
    check(text, everyday.later(text, NOW), None)
fresh()
kind, (when, words) = commands.parse("Pause the music in 10 minutes")
check("the whole way through", (kind, 590 < when - datetime.now().timestamp() < 610, words), ("later", True, "Pause the music"))
for text, wanted in {"Remind me at 9:25 to check MNQ": "23 09:25", "Remind me at nine twenty five to look at the futures": "23 09:25", "Remind me at 9:25 tonight to check MNQ": "22 21:25", "Remind me at 9:25 to take the trash out": "22 21:25", "Remind me tomorrow at 9:25 to check MNQ": "23 09:25"}.items():
    got = everyday.reminder_for_the_open(controls.reminders(text, NOW), text, NOW)
    check(text, got and f"{got[1][1]:%d %H:%M}", wanted)
check("closed for Christmas and then the weekend", everyday.bell(False, datetime(2026, 12, 24, 14, 0)), datetime(2026, 12, 28, 9, 30))
check("closes early on Christmas Eve", everyday.bell(True, datetime(2026, 12, 24, 9, 0)), datetime(2026, 12, 24, 13, 0))
right_now.new_york = lambda: datetime.now().replace(microsecond=0) + timedelta(hours=3)
check("on California time", everyday.bell(False, datetime(2026, 12, 22, 5, 0)), datetime(2026, 12, 22, 6, 30))
right_now.new_york = lambda: datetime.now().replace(microsecond=0)

# ---------------------------------------------------------------- lists

for text, wanted in {
    "Add milk to my grocery list": ("add", "grocery", ["Milk"]), "Add eggs and bacon to the shopping list": ("add", "shopping", ["Eggs", "Bacon"]), "Add bread, milk, and mac and cheese to the grocery list": ("add", "grocery", ["Bread", "Milk", "Mac and cheese"]), "Put paper towels on the Costco list": ("add", "costco", ["Paper towels"]),
    "Can you add some chicken to my grocery list please": ("add", "grocery", ["Chicken"]), "Add buy golf balls to my to do list": ("add", "to do", ["Buy golf balls"]), "Add by golf balls to my to-do list": ("add", "to do", ["Buy golf balls"]), "Put call mom and dad on my to do list": ("add", "to do", ["Call mom and dad"]), "Add call the bank to my reminders": ("add", "reminders", ["Call the bank"]),
    "Add a putter to my Christmas list": ("add", "christmas", ["A putter"]), "Add sunscreen and a hat to my packing list": ("add", "packing", ["Sunscreen", "Hat"]), "Throw peanut butter and jelly on the grocery list": ("add", "grocery", ["Peanut butter and jelly"]), "Add Atomic Habits to my reading list": ("add", "reading", ["Atomic Habits"]), "Also add salsa to the grocery list": ("add", "grocery", ["Salsa"]),
    "What's on my to do list": ("read", "to do", None), "What's on my grocery list?": ("read", "grocery", None), "Read me my grocery list": ("read", "grocery", None), "Show me my reminders": ("read", "reminders", None), "What are my reminders for today": ("read", "reminders", None), "What do I need from the store": ("read", "grocery", None), "What's left on my packing list": ("read", "packing", None),
    "Cross milk off my grocery list": ("done", "grocery", "milk"), "Take the eggs off the shopping list": ("done", "shopping", "eggs"), "Mark call the bank as done": ("done", "", "call the bank"), "Check off call the bank": ("done", "", "call the bank"), "Remove bacon from my grocery list": ("done", "grocery", "bacon"),
}.items():
    does(text, ("list", wanted))
for text in ("Add this to my reading list", "Save this to my reading list", "Add this song to my playlist", "Add MNQ to my watchlist", "Add a bullet to the list", "Add that to the list", "Add a section to the page", "Check off the first box", "Check the box", "Add Nvidia to the chart", "What's on the list", "Read the list", "Show me a list of stocks", "Make a list of golf courses", "Take me to the store", "Remove the background", "Mark this as read", "Cross reference these"):
    fresh()
    check(f"not a list of yours: {text}", (commands.parse(text) or ("",))[0] == "list", False)
does("Add milk to my grocery list", ("list", ("add", "grocery", ["Milk"])), "claude")
for text in ("Add a test to the checklist", "Put that on my to-do list", "Take the second one off the list", "Check off step two", "Add a summary to the reading list"):
    fresh("claude")
    check(f"for Claude: {text}", (commands.parse(text) or ("",))[0] == "list", False)
check("which list", [everyday.which_list(said, ["Reminders", "Shopping", "School"]) for said in ("grocery", "to do", "reminders", "packing", "school", "christmas")], [("Shopping", False), ("Reminders", False), ("Reminders", False), ("Packing", True), ("School", False), ("Christmas", True)])
check("no list of yours fits", [everyday.which_list(said, ["Family"]) for said in ("grocery", "to do", "costco")], [("Groceries", True), ("", False), ("Costco", True)])
check("saying them all", [everyday.and_all(["a"]), everyday.and_all(["a", "b"]), everyday.and_all(["a", "b", "c"])], ["a", "a and b", "a, b and c"])

# ---------------------------------------------------------------- calls

for text, wanted in {
    "Call mom": ("mom", "phone"), "Call my mom": ("mom", "phone"), "Call Katie": ("Katie", "phone"), "Call Katie back": ("Katie", "phone"), "Can you call Kyle for me": ("Kyle", "phone"), "Give Katie a call": ("Katie", "phone"), "Give mom a ring": ("mom", "phone"), "Call dad on speaker": ("dad", "phone"), "Call Oliver Quinn": ("Oliver Quinn", "phone"),
    "FaceTime Katie": ("Katie", "video"), "Facetime mom": ("mom", "video"), "Face time my girlfriend": ("girlfriend", "video"), "Video call Kyle": ("Kyle", "video"), "Start a FaceTime with Kyle": ("Kyle", "video"), "Call mom on FaceTime": ("mom", "video"), "FaceTime audio mom": None, "FaceTime mom audio": ("mom", "audio"), "Call 303 555 0100": ("303 555 0100", "phone"), "Call 303-555-0100": ("303-555-0100", "phone"),
    "Call me later": None, "Call it a day": None, "Call the function again": None, "Call it something else": None, "Give me a call": None, "Call Claude": ("app", "Claude"), "Call this one done": None, "Call an Uber": ("url", "https://m.uber.com"), "What do you call this": None, "Call off the meeting": None, "Call volume on SPY": None,
}.items():
    does(text, wanted if wanted is None or wanted[0] in ("app", "url") else ("call", wanted))
for text in ("Call 911", "Call 9 1 1", "Call 988"):
    fresh()
    check(f"never a search or a prompt: {text}", (commands.parse(text) or ("",))[0] in ("call", "url"), False)

for text, wanted in {
    "Tell Katie I'm on my way": ("Katie", "I'm on my way"), "Let Katie know I'll be late": ("Katie", "I'll be late"), "Tell mom happy birthday": ("mom", "Happy birthday"), "Tell my girlfriend that dinner is ready": ("girlfriend", "Dinner is ready"), "Tell mom to call me": ("mom", "Call me"), "Can you let Kyle know I'm running behind": ("Kyle", "I'm running behind"), "Tell Keith the audit is finished": ("Keith", "The audit is finished"),
}.items():
    does(text, ("text", wanted))
for text in ("Tell me about Katie", "Tell Claude I'm done", "Tell me I'm wrong", "Let me know when it's done", "Let Claude know I'm back", "Tell everyone the plan", "Let it go", "Tell it to stop"):
    fresh()
    check(f"not a text: {text}", (commands.parse(text) or ("",))[0] == "text", False)
does("Tell Katie I'm excited about the role", None, "claude")

# ---------------------------------------------------------------- new documents, emails and events

for text, wanted in {
    "Open a new Google Doc": ("url", "https://docs.new"), "New Google Sheet": ("url", "https://sheets.new"), "Make me a new Google slide deck": ("url", "https://slides.new"), "Create a new spreadsheet": ("url", "https://sheets.new"), "Start a new document": ("url", "https://docs.new"), "Open a blank doc": ("url", "https://docs.new"), "Make a new spreadsheet in Numbers": ("new file", "Numbers"),
    "Make a new Numbers spreadsheet": ("new file", "Numbers"), "Start a new Keynote": ("new file", "Keynote"), "New Pages document": ("new file", "Pages"), "Start a new presentation in Keynote": ("new file", "Keynote"), "Make a new word document": ("url", "https://word.new"), "Create a new text file": ("new file", "TextEdit"), "Create a new spreadsheet in Google Sheets": ("url", "https://sheets.new"),
    "Compose an email": ("url", everyday.EMAIL), "Start a new email": ("url", everyday.EMAIL), "Write a new email": ("url", everyday.EMAIL), "New email": ("url", everyday.EMAIL), "Open a new email": ("url", everyday.EMAIL), "Create a new event": ("url", everyday.EVENT), "New calendar event": ("url", everyday.EVENT),
    "Create a new spreadsheet with my budget in it": None, "Write an email to Kyle about the dashboard": None, "Make a document about golf": None, "Create a new design": None, "Make a new version": None, "Email my professor": None,
}.items():
    does(text, wanted)
for text in ("Make a new document", "Create a new spreadsheet", "Write a new email", "Start a new presentation", "Make a new form"):
    does(text, None, "claude")
does("Open a new Google Doc", ("url", "https://docs.new"), "claude")
APPS += ("Microsoft Word", "Microsoft Excel")
does("Make a new document", ("new file", "Microsoft Word"))
does("Create a new spreadsheet", ("new file", "Microsoft Excel"))
does("Open a new Google Sheet", ("url", "https://sheets.new"))
APPS = APPS[:-2]
for text, wanted in {  # (what, when, until, all day)
    "Put lunch with Katie on my calendar tomorrow at noon": ("Lunch with Katie", "20261223T120000/20261223T130000", False), "Add a dentist appointment to my calendar for Friday at 3": ("Dentist appointment", "20261225T150000/20261225T160000", False), "Schedule a call with Kyle on my calendar Monday at 10": ("Call with Kyle", "20261228T100000/20261228T110000", False),
    "Add golf at Pebble Beach to my calendar on Saturday from 9 to 1": ("Golf at Pebble Beach", "20261226T090000/20261226T130000", False), "Put Keith's meeting on my calendar for January 5th at 2 PM for 30 minutes": ("Keith's meeting", "20270105T140000/20270105T143000", False), "Create an event called Christmas dinner on December 25th at 5": ("Christmas dinner", "20261225T170000/20261225T180000", False),
    "Add my final exam to my calendar on May 3rd": ("Final exam", "20270503/20270504", True), "Put the gym on my calendar tomorrow morning": ("Gym", "20261223T090000/20261223T100000", False), "Add a meeting with Keith to my calendar tomorrow from 2 to 3:30": ("Meeting with Keith", "20261223T140000/20261223T153000", False),
}.items():
    fresh()
    got = everyday.events(text, NOW)
    check(text, got and (got[0], got[1][0], got[1][1].partition("dates=")[2], got[1][3]), ("event", *wanted))
for text in ("Add this to my calendar", "What's on my calendar tomorrow", "Put it on my calendar", "Schedule a meeting every Monday at 10 on my calendar", "Create an event loop", "Add an event listener to the button", "Find a time on my calendar for lunch"):
    fresh()
    check(f"not an event it can fill in: {text}", (everyday.events(text, NOW) or ("",))[0], "")

# ---------------------------------------------------------------- what you were working on, and pages you were on

for text, wanted in {
    "Open the spreadsheet I was working on": ("spreadsheet", ""), "Open that spreadsheet I was working on yesterday": ("spreadsheet", "yesterday"), "Open the PDF I had open this morning": ("pdf", "this morning"), "Open the doc I was editing": ("doc", ""), "Open the last document I worked on": ("document", ""), "Open what I was working on last night": ("file", "last night"),
    "Pull up the presentation from yesterday": ("presentation", "yesterday"), "Open my last project": ("project", ""), "Take me back to what I was working on": ("file", ""), "Can you open the file I was just working on again": ("file", ""),
}.items():
    does(text, ("recent", wanted))
CHARTS = ("tab", ("find", ["tradingview.com/chart"], "https://www.tradingview.com/chart/"))
for text, wanted in {
    "Go back to the chart I was looking at": CHARTS, "Open the chart I was looking at": CHARTS, "Go back to the video I was watching": ("tab", ("find", ["youtube.com/watch"], "https://www.youtube.com")), "Pull up the article I was reading": ("tab", ("previous", [], None)), "Open the last thing I downloaded": ("newest", "download"), "Open the most recent PDF": ("newest", "pdf"),
    "Pull up the news from yesterday": ("url", "https://www.google.com/search?q=the+news+from+yesterday"), "Go back to what I was doing": ("last app", None), "What was I working on": None,
}.items():
    does(text, wanted)
now = datetime(2026, 12, 23, 9, 0)
at = lambda *when: datetime(*when).timestamp()
check("yesterday", [everyday.on_that_day(when, "yesterday", now) for when in (at(2026, 12, 22, 13, 0), at(2026, 12, 23, 8, 0), at(2026, 12, 21, 23, 0))], [True, False, False])
check("last night runs past midnight", [everyday.on_that_day(when, "last night", now) for when in (at(2026, 12, 22, 23, 0), at(2026, 12, 23, 1, 0), at(2026, 12, 23, 8, 0))], [True, True, False])
check("on Friday", [everyday.on_that_day(when, "on friday", now) for when in (at(2026, 12, 18, 13, 0), at(2026, 12, 22, 13, 0))], [True, False])

# ---------------------------------------------------------------- the rest

TRADINGVIEW = ("url", "https://www.tradingview.com/chart/")
for text, wanted in {
    "Put Claude on the right and TradingView on the left": ("steps", [TRADINGVIEW, ("side by side", ("Safari", "Claude"))]), "Put TradingView on the left and Claude on the right": ("steps", [TRADINGVIEW, ("side by side", ("Safari", "Claude"))]), "Put Notes on the right and Safari on the left": ("side by side", ("Safari", "Notes")), "Put Safari on the left and Notes on the right": ("side by side", ("Safari", "Notes")),
    "Put the logo on the left and the menu on the right": None, "Put it on the right": ("window", ("right", None)),
}.items():
    does(text, wanted)
controls.TIMING = True
for text in ("What's coming up?", "What did I ask you to do later", "What's scheduled", "What do you have planned for later"):
    does(text, ("timers", "left"))
controls.TIMING = False
does("What's coming up?", None)
for text, wanted in {
    "Open this in Chrome": ("open in", "Google Chrome"), "Open this link in Chrome": ("open in", "Google Chrome"), "Move this tab to Chrome": ("open in", "Google Chrome"), "Open this page in Safari instead": ("open in", "Safari"), "Open it in Firefox": None,
    "Open up my calendar for this week": ("app", "Calendar"), "Show me my schedule for tomorrow": ("app", "Calendar"), "Find my downloads from yesterday": ("folder", "Downloads"), "Show me my downloads": ("folder", "Downloads"),
    "Turn on low power mode": ("settings", "com.apple.Battery-Settings.extension"), "Turn on night shift": ("settings", "com.apple.Displays-Settings.extension"), "Turn on do not disturb for an hour": ("settings", "com.apple.Focus-Settings.extension"), "Silence my notifications": ("settings", "com.apple.Focus-Settings.extension"), "Connect my AirPods": ("settings", "com.apple.BluetoothSettings"), "Connect to the office Wi-Fi": ("settings", "com.apple.wifi-settings-extension"),
    "What's my IP address": ("answer", ("ip", "")), "Why is my Mac so slow": ("answer", ("busy", "")), "What's slowing down my computer": ("answer", ("busy", "")), "What's using all my memory": ("answer", ("busy", "memory")), "Am I online": ("answer", ("online", "")), "Is the internet down": ("answer", ("online", "")), "Is my Wi-Fi working": ("answer", ("online", "")),
    "Run a speed test": ("answer", ("speed test", "")), "How fast is my internet": ("answer", ("speed test", "")), "Test my internet speed": ("answer", ("speed test", "")), "How fast is this car": None, "Why is it so expensive": None,
    "Turn my volume all the way down": ("volume", ("set", 0)), "Volume all the way down": ("volume", ("set", 0)), "Turn it all the way down": ("volume", ("set", 0)), "Turn the volume down all the way": ("volume", ("set", 0)), "Scroll all the way down": ("scroll", ("down", "end")), "Go all the way down": ("scroll", ("down", "end")), "Go back two pages": ("steps", [("browser", "back")] * 2),
    "Make a new note called golf swing": ("note", "Golf swing"), "Clean up my desktop": None, "Organize my desktop": None,
}.items():
    does(text, wanted)
for text, wanted in {"How many minutes until 3 o'clock": "30 minutes.", "How long until 5": "2 hours and 30 minutes.", "How many hours until midnight": "9 hours and 30 minutes.", "How long till noon": "21 hours and 30 minutes.", "What time will it be in 45 minutes": "3:15 PM.", "What time was it 3 hours ago": "11:30 AM."}.items():
    check(text, everyday.how_long(text, NOW), ("answer", ("say", wanted)))
for text in ("How long until it's done", "How long is the movie", "How long until the game", "What time is it", "How long do eggs last"):
    check(f"not about the clock: {text}", everyday.how_long(text, NOW), None)

# ---------------------------------------------------------------- your own files, notes, pictures and messages, by what you'd call them
for text, wanted in {
    "Open my resume": ("file", ("resume", "open")), "Pull up my cover letter": ("file", ("cover letter", "open")), "Open my Series 65 study guide": ("file", ("Series 65 study guide", "open")), "Can you find my transcript for me": ("file", ("transcript", "open")), "Where's my lease": ("file", ("lease", "show")),
    "Pull up my Series 65 notes": ("find note", "Series 65"), "Open my notes on gamma exposure": ("find note", "gamma exposure"), "Find my note about the golf swing": ("find note", "golf swing"), "Open the audit notes": ("find note", "audit"), "Pull up my class notes": ("find note", "class"), "Open my last note": ("find note", ""),
    "Find the grocery list in my notes": ("find note", "grocery list"), "Look for Katie's address in my notes": ("find note", "Katie's address"), "Open my notes": ("app", "Notes"),
    "Open my recent files": ("steps", [("app", "Finder"), ("menu", ("go", "recents"))]), "Show me my recents": ("steps", [("app", "Finder"), ("menu", ("go", "recents"))]), "Open my latest document": ("recent", ("document", "")), "Pull up the video from yesterday": ("recent", ("video", "yesterday")),
    "Pull up the recording from this morning": ("recent", ("recording", "this morning")), "Show me the pictures from last night": ("app", "Photos"), "Show me my photos from yesterday": ("app", "Photos"), "Show me the pictures I took yesterday": ("app", "Photos"),
    "Do I have any texts": ("app", "Messages"), "Any new messages": ("app", "Messages"), "Any texts from Katie": ("app", "Messages"), "Did Katie text me back": ("app", "Messages"), "Check my texts": ("app", "Messages"),
    "What Wi-Fi am I on": ("settings", "com.apple.wifi-settings-extension"), "What network am I connected to": ("settings", "com.apple.wifi-settings-extension"),
    "Log into Schwab": ("url", "https://www.schwab.com"), "Sign in to Topstep": ("url", "https://www.topstep.com"), "Log me into my Gmail account": ("url", "https://mail.google.com"), "Sign into LinkedIn": ("url", "https://www.linkedin.com"),
}.items():
    does(text, wanted)
for text in ("Take a note", "Show me the release notes", "Open sticky notes", "Write my resume", "Fix my resume", "Show me pictures of dogs from the 90s", "Sign in is broken", "Log in to the thing you built", "Did the message go through", "Find my phone notes from the doctor's"):
    fresh()
    got = commands.parse(text)
    check(f"{text}  (not one of those)", bool(got) and got[0] in ("find note", "file", "recent") or got in (("app", "Photos"), ("app", "Messages")), False)
for text in ("Pull up my Series 65 notes", "Find the budget in my notes"):  # in Claude, it could be something you wrote there
    fresh("claude")
    check(f"{text}  (in Claude)", (commands.parse(text) or ("",))[0] == "find note", False)

# ---------------------------------------------------------------- mail, recording, plain pasting, two sites side by side
GMAIL = "https://mail.google.com/mail/u/0/#search/"
for text, wanted in {
    "Search my email for the audit": ("url", GMAIL + "audit"), "Look through my inbox for the Orion invoice": ("url", GMAIL + "Orion+invoice"), "Find the email from Keith about the buffer ETFs": ("url", GMAIL + "from%3AKeith+buffer+ETFs"), "Look for the email from Katie": ("url", GMAIL + "from%3AKatie"),
    "Find Keith's last email": ("url", GMAIL + "from%3AKeith"), "Pull up the email about the audit": ("url", GMAIL + "audit"), "Find emails from Kyle Smith about lunch": ("url", GMAIL + "from%3A%28Kyle+Smith%29+lunch"), "Find the receipt in my email": ("url", GMAIL + "receipt"),
    "Record my screen": ("key", "record screen"), "Start a screen recording": ("key", "record screen"), "Can you record the screen": ("key", "record screen"), "Stop recording": ("key", "stop recording"), "Stop the screen recording": ("key", "stop recording"),
    "Paste without formatting": ("key", "paste plain"), "Paste it as plain text": ("key", "paste plain"), "Paste that and match the style": ("key", "paste plain"),
    "Open Orion and eMoney side by side": ("two windows", ["https://login.orionadvisor.com", "https://emoneyadvisor.com"]), "Put Gmail and Google Calendar side by side": ("two windows", ["https://mail.google.com", "https://calendar.google.com"]),
    "Open a new Google Doc called meeting notes": ("url", "https://docs.google.com/document/create?title=Meeting+notes"), "Make a Google Sheet called budget": ("url", "https://docs.google.com/spreadsheets/create?title=Budget"), "Create a presentation called buffer ETFs": ("url", "https://docs.google.com/presentation/create?title=Buffer+ETFs"),
}.items():
    does(text, wanted)
for text in ("Email Keith about the audit", "Reply to the email from Katie", "Write an email about the audit", "Summarize the email from Keith", "Record a voice memo", "What did Keith email me about", "Search for email marketing tips"):
    fresh()
    got = commands.parse(text)
    check(f"{text}  (not a search in Gmail)", "mail.google.com/mail/u/0/#search" in str(got) or got == ("key", "record screen"), False)
for text in ("Search my email for the audit", "Find the email from Keith about the buffer ETFs"):  # Claude can read them
    does(text, None, "claude")

# ---------------------------------------------------------------- questions about it aren't orders to do it
HERE = ("answer", ("say", "I'm here. Hold right Option and tell me what you need."))
for text, wanted in {
    "Are you listening": HERE, "Are you still there": HERE, "Can you hear me": HERE, "Is Shannon running": HERE, "Is my sound on": ("answer", ("volume", "")), "Is it muted": ("answer", ("volume", "")), "What's my volume": ("answer", ("volume", "")), "Is dark mode on": ("answer", ("dark", "")),
    "How long has my computer been on": ("answer", ("uptime", "")), "What version of macOS am I on": ("answer", ("about", "")), "Are there any updates for my Mac": ("settings", "com.apple.Software-Update-Settings.extension"),
    "Open that link I copied": ("copied", "open"), "Go to the link I copied": ("copied", "open"), "Search for what I copied": ("copied", "search"), "Email this page to me": ("email page", None), "Reader mode": ("browser", "reader"), "Text mom the link to this page": ("text", ("mom", "<this page>")),
    "Type buffer ETFs in the search bar": ("steps", [("press", ("search", "field")), ("type", "buffer ETFs")]), "Start my day": ("teach me", "start my day"), "Get me ready for the open": ("teach me", "get me ready for the open"),
}.items():
    does(text, wanted)
for text in ("Did you stop listening", "Did you lock my screen", "Did you close that tab", "Why did you close that tab", "Should I close this tab", "Can I close this", "Is the tab closed", "Did you quit Notes", "Is Safari closed", "Is my screen locked", "Is this full screen", "Did you send the text", "Did you delete it", "Is the video paused", "Did it copy", "Did you turn it down",
             "I was going to close this tab", "I closed the tab", "I'm about to lock my screen", "Who closed my tabs", "Are you going to mute it", "Has it stopped", "Was it muted", "Did you skip the ad", "Is the brightness down", "Did you refresh the page", "Have you opened a new tab"):
    fresh()
    got = commands.parse(text)
    check(f"{text}  (only asking)", bool(got) and got[0] not in ("answer", "timers", "help", "aware"), False)
for text in ("Are you there", "Start my day", "Get me ready for the open"):  # said in Claude's window, it's for Claude
    does(text, None, "claude")

# ---------------------------------------------------------------- meetings in plain words, emails, and good manners
for text, wanted in {"Schedule a call with Keith at 3 tomorrow": ("Call with Keith", "20261223T150000/20261223T160000"), "Schedule lunch with Jake on Friday at noon": ("Lunch with Jake", "20261225T120000/20261225T130000"), "Set up a meeting with Brian Monday at 11": ("Meeting with Brian", "20261228T110000/20261228T120000"),
                     "Schedule a 30 minute check in with Katie Thursday at 2": ("Check in with Katie", "20261224T140000/20261224T143000"), "Schedule an hour long call with Keith tomorrow at 9": ("Call with Keith", "20261223T090000/20261223T100000"), "Book lunch with Jake Friday at noon": ("Lunch with Jake", "20261225T120000/20261225T130000")}.items():
    fresh()
    got = everyday.events(text, NOW)
    check(text, got and got[0] == "event" and (got[1][0], got[1][1].partition("dates=")[2]), wanted)
    does(text, None, "claude")
does("Schedule a meeting with Keith", ("url", everyday.EVENT + "&text=Meeting+with+Keith"))
for text in ("Set up a meeting", "Set up a call center", "Set up the coffee machine", "Create a review of this article", "Add a review with five stars", "Schedule a post for tomorrow at 9", "Book a call for Thursday", "Plan dinner for Friday"):
    does(text, None)
does("Book dinner for two at Husk", ("url", "https://www.google.com/search?q=Husk+reservations"))
for text, who in {"Email Katie": "Katie", "New email to Keith": "Keith", "Start an email to my mom": "my mom", "Write an email to Katie": "Katie", "Send Keith an email": "Keith", "Compose an email to Jake Smith": "Jake Smith"}.items():
    does(text, ("email to", who))
for text in ("Email Katie about the report", "Write an email to Katie about the report", "Draft an email to Keith about Friday", "Write a nice email to Katie", "Write an email to Katie thanking her for lunch"):  # those take writing
    does(text, None)
does("Email Katie", None, "claude")
for text in ("Make a note", "Take a note for me", "Take some notes"):
    does(text, ("note", ""))
does("Take notes on this video", None)
for where in ("news", "claude"):
    does("Take a note of that", None, where)
    does("Take a note of the strike prices", ("note", "The strike prices"), where)
does("Pull up what we were working on", ("recent", ("file", "")))
for text in ("Thanks", "Thank you so much", "Okay thanks", "Good job", "Thanks Shannon", "Nice work, Shannon"):
    fresh()
    check(text, (commands.parse(text) or ("",))[0], "answer")
for text in ("Thanks", "Good job", "Good morning"):
    does(text, None, "claude")
controls.SHOWING = "all"
does("Thanks", None)  # that's for Claude, whose answer you're reading
controls.SHOWING = ""
fresh()
check("Good morning", commands.parse("Good morning")[1][1].startswith("Good morning."), True)
does("Good night", ("answer", ("say", "Good night.")))
CHARTS = "https://www.tradingview.com/chart/?symbol="
for text, wanted in {"Pull up Apple and Nvidia": ("urls", [CHARTS + "AAPL", CHARTS + "NVDA"]), "Compare BJAN and SPY": ("two windows", [CHARTS + "BJAN", CHARTS + "SPY"]), "Open Gmail and Nvidia": ("steps", [("url", "https://mail.google.com"), ("url", CHARTS + "NVDA")]),
                     "Pull up the January power buffer": ("url", CHARTS + "PJAN"), "Show me the October ultra buffer": ("url", CHARTS + "UOCT"), "Pull up First Trust's January fund": ("url", CHARTS + "FJAN"), "Split the screen with Notes": ("side by side", ("", "Notes")), "Put Notes next to this": ("side by side", ("", "Notes"))}.items():
    does(text, wanted)
STORES = {"Tesla": "https://www.tesla.com", "Adidas": "https://www.adidas.com", "YouTube": "https://www.youtube.com", "Gmail": "https://mail.google.com", "Target": "https://www.target.com"}
for text, wanted in {  # which names in a list are charts, and which are pages
    "Pull up a chart of Nvidia and Tesla": [CHARTS + "NVDA", CHARTS + "TSLA"], "Pull up a chart of Nvidia, Tesla and Costco": [CHARTS + "NVDA", CHARTS + "TSLA", CHARTS + "COST"], "Pull up a chart of Nvidia and then Tesla": [CHARTS + "NVDA", CHARTS + "TSLA"], "Pull up a chart of nvidia and walmart": [CHARTS + "NVDA", CHARTS + "WMT"],
    "Pull up a chart of Nvidia and YouTube": [CHARTS + "NVDA", STORES["YouTube"]], "Pull up a chart of SoFi and Citi": [CHARTS + "SOFI", CHARTS + "C"], "Pull up a chart of DraftKings and FanDuel": [CHARTS + "DKNG", CHARTS + "FLUT"], "Pull up a chart of Nvidia and my email": [CHARTS + "NVDA", STORES["Gmail"]], "Pull up a chart of Nvidia and Notes": [CHARTS + "NVDA", "Notes"], "Pull up a chart of Nike and go to Adidas": [CHARTS + "NKE", STORES["Adidas"]], "Pull up a chart of Nike and open Adidas": [CHARTS + "NKE", STORES["Adidas"]],
    "Pull up a chart of Nvidia, Tesla and YouTube": [[CHARTS + "NVDA", CHARTS + "TSLA"], STORES["YouTube"]], "Pull up YouTube and a chart of Nvidia and Tesla": [STORES["YouTube"], [CHARTS + "NVDA", CHARTS + "TSLA"]], "Open Target and Tesla": [STORES["Target"], STORES["Tesla"]], "Pull up YouTube and Nvidia stock": [STORES["YouTube"], CHARTS + "NVDA"],
    "Pull up the Target chart and Walmart": [CHARTS + "TGT", CHARTS + "WMT"], "Pull up the Nvidia chart and YouTube": [CHARTS + "NVDA", STORES["YouTube"]], "Open TradingView and Tesla": CHARTS + "TSLA", "Open TradingView and Nvidia": CHARTS + "NVDA", "Open TradingView and pull up Nvidia": CHARTS + "NVDA",
    "Open TradingView and go to Tesla": CHARTS + "TSLA", "Open TradingView, Nvidia and Tesla": [CHARTS + "NVDA", CHARTS + "TSLA"], "Open TradingView and Gmail": ["https://www.tradingview.com/chart/", STORES["Gmail"]], "Open TradingView, Target and Gmail": ["https://www.tradingview.com/chart/", STORES["Target"], STORES["Gmail"]],
    "Pull up a chart of Costco and BJ's": [CHARTS + "COST", CHARTS + "BJ"], "Pull up a daily chart of Nvidia and a five minute chart of Tesla": [CHARTS + "NVDA&interval=D", CHARTS + "TSLA&interval=5"], "Pull up a five minute of Nvidia and a daily of Tesla": [CHARTS + "NVDA&interval=5", CHARTS + "TSLA&interval=D"],
    "Pull up Nvidia on the daily and Tesla on the five minute": [CHARTS + "NVDA&interval=D", CHARTS + "TSLA&interval=5"], "Show me an hourly chart of Apple, a daily chart of Nvidia, and a five minute of SPY": [CHARTS + "AAPL&interval=60", CHARTS + "NVDA&interval=D", CHARTS + "SPY&interval=5"],
    "Pull up a daily chart of Nvidia and Tesla": [CHARTS + "NVDA&interval=D", CHARTS + "TSLA&interval=D"], "Pull up a chart of Tesla and play some jazz": [CHARTS + "TSLA", ("play", "jazz", False)],
    **{f"Pull up a chart of Tesla{more}": [CHARTS + "TSLA", f"https://finance.yahoo.com/quote/TSLA/{page}/"] for more, page in {" and the news on it": "news", " and its news": "news", " and the news": "news", " and show me the news on it": "news", " and look up the latest news on it": "news", ", and the option chain": "options", " and pull up its options": "options"}.items()},
    "Pull up Nvidia and the news on it": [CHARTS + "NVDA", "https://finance.yahoo.com/quote/NVDA/news/"], "Pull up a daily and a five minute chart of MNQ": [CHARTS + "CME_MINI%3AMNQ1%21&interval=D", CHARTS + "CME_MINI%3AMNQ1%21&interval=5"],
    "Pull up the daily and the hourly on Tesla": [CHARTS + "TSLA&interval=D", CHARTS + "TSLA&interval=60"], "Show me MNQ on the one minute and the five minute": [CHARTS + "CME_MINI%3AMNQ1%21&interval=1", CHARTS + "CME_MINI%3AMNQ1%21&interval=5"], "Pull up the one and five minute on Nvidia": [CHARTS + "NVDA&interval=1", CHARTS + "NVDA&interval=5"],
    "Pull up Tesla on the 5, the 15 and the hourly": [CHARTS + "TSLA&interval=5", CHARTS + "TSLA&interval=15", CHARTS + "TSLA&interval=60"], "Pull up the weekly, daily and hourly charts of Apple": [CHARTS + "AAPL&interval=W", CHARTS + "AAPL&interval=D", CHARTS + "AAPL&interval=60"],
    "Pull up Tesla's chart and its earnings": [CHARTS + "TSLA", "https://www.google.com/search?q=TSLA+next+earnings+date"], "Show me a chart of Nvidia and tell me what you think": [CHARTS + "NVDA", "Tell me what you think"],
}.items():
    fresh()
    got = commands.parse(commands.fix_words(text))
    check(text, got and ([page for _, page in got[1]] if got[0] == "steps" else got[1]), wanted)
fresh()
for text, symbol in {"Pull up a chart of ET": "ET", "Pull up a chart of AI": "AI", "Pull up a chart of ON": "ON", "Pull up a chart of Credo": "CRDO", "Pull up a chart of Teva": "TEVA", "Pull up a chart of United": "UAL", "Pull up a chart of NuScale": "SMR", "Pull up a chart of Energy Transfer": "ET", "Pull up a chart of Virgin Galactic": "SPCE",
                     "Put Nvidia on the one minute": "NVDA&interval=1", "Put Nvidia on a five minute": "NVDA&interval=5", "Throw Tesla on the daily": "TSLA&interval=D", "Put MNQ on the 15 minute chart": "CME_MINI%3AMNQ1%21&interval=15", "Pull up the quantum stocks": "QTUM", "Show me the chip stocks": "SMH", "Show me oil stocks": "XLE", "Pull up some defense names": "ITA",
                     "Pull up ten year yields": "TVC%3AUS10Y", "Pull up two year yields": "TVC%3AUS02Y", "Pull up a chart of the 20 year Treasury ETF": "TLT", "Pull up a chart of Planet": "PL", "Pull up a chart of Archer": "ACHR", "Pull up a chart of US Bank": "USB", "Pull up a chart of Qorvo": "SWKS", "Pull up a chart of Cullen Frost": "CFR"}.items():
    does(text, ("url", CHARTS + symbol))
does("Pull up US Bank", ("url", "https://www.usbank.com"))
for name, page in {"Goodreads": "https://www.goodreads.com", "Kick": "https://kick.com", "CapCut": "https://www.capcut.com", "Breeze": "https://www.flybreeze.com", "Poki": "https://poki.com", "Polymarket": "https://polymarket.com", "the New York Post": "https://nypost.com", "Forbes": "https://www.forbes.com", "SoFi": "https://www.sofi.com",
                   "Trello": "https://trello.com", "American Express": "https://www.americanexpress.com", "United": "https://www.united.com", "Wordle": "https://www.nytimes.com/games/wordle/index.html", "OptionStrat": "https://optionstrat.com", "YouTube TV": "https://tv.youtube.com", "H&R Block": "https://www.hrblock.com"}.items():
    does(f"Go to {name}", ("url", page))
does("Pull up SoFi", ("url", CHARTS + "SOFI"))
for text, symbol in {"What about Citi?": "C", "What about United?": "UAL", "What about Ally?": "ALLY", "Now DocuSign.": "DOCU", "Pull up Asana": "ASAN", "Take a look at HubSpot": "HUBS", "Show me Shutterstock": "SSTK", "Now Netflix": "NFLX"}.items():
    does(text, ("url", CHARTS + symbol), "chart")
does("What about Stripe?", ("refuse", "There's no stock for Stripe. The company is private."), "chart")
does("Take a look at DocuSign", ("url", CHARTS + "DOCU"))
does("Pull up a chart of Zorbax", ("url", commands.CHART_PAGE))
check("a name it doesn't know: it says which", commands.NOTES.get(commands.CHART_PAGE), "I don't know a stock called Zorbax. Say the name again, or its ticker.")
does("Pull up a chart", ("url", commands.CHART_PAGE))
check("and not the next time you just want TradingView", commands.NOTES.get(commands.CHART_PAGE), None)
does("Pull up Goodreads", ("url", "https://www.goodreads.com"), "chart")
does("Go to United", ("url", "https://www.united.com"), "chart")
for text in ("Discover", "Fortune", "Connections", "Kindle", "Medicare"):
    does(text, None, "claude")
does("Pull up FedWatch", ("url", "https://www.cmegroup.com/markets/interest-rates/cme-fedwatch-tool.html"))
does("Show me oil stocks", None, "claude")
does("Put Nvidia and Tesla on the five minute", ("urls", [CHARTS + "NVDA&interval=5", CHARTS + "TSLA&interval=5"]))
for text in ("Put milk on the list", "Put it on the calendar", "Put the kettle on", "Put a five minute timer on", "Put me on the daily email", "Put this on the weekly agenda", "Put lunch on the weekly plan", "Put Marcy on the weekly", "Put the dog on the daily"):
    fresh()
    check(f"not a chart: {text}", "tradingview" in str(commands.parse(text)), False)
does("Pull up the daily and the five minute", ("urls", [CHARTS + "NVDA&interval=D", CHARTS + "NVDA&interval=5"]), "chart")
does("Pull up the daily and the five minute", ("url", "https://www.google.com/search?q=the+daily+and+the+five+minute"))  # of what?
fresh()
check("an indicator isn't a ticker", "symbol=RSI" in str(commands.parse("Pull up a chart of the RSI")), False)
check("and ET is a time zone", "symbol=ET" in str(commands.parse("Set an alarm for 6 PM ET")), False)
fresh()
does("Screenshot this and send it to Katie", ("steps", [("screenshot", "clipboard"), ("text", ("Katie", "<picture>"))]))
does("Take a screenshot and text it to Katie", ("steps", [("screenshot", "clipboard"), ("text", ("Katie", "<picture>"))]))
does("Search my notes for gamma", ("find note", "gamma"))
does("Look in my notes for the grocery list", ("find note", "grocery list"))
does("Find that clip from CNBC about options", ("url", "https://www.youtube.com/results?search_query=CNBC+options"))
does("Check my LinkedIn messages", ("url", "https://www.linkedin.com/messaging/"))
does("Go to Koyfin's dashboard", ("url", "https://www.koyfin.com"))
for text, wanted in {"Remind me 5 minutes before the close to check my position": ("Check my position", "22 15:55"), "Remind me at the close to journal": ("Journal", "22 16:00"), "Remind me when the market opens to check MNQ": ("Check MNQ", "23 09:30"), "Remind me ten minutes before the open": ("The market opens in ten minutes", "23 09:20"),
                     "Remind me to journal at the close": ("Journal", "22 16:00"), "Set an alarm for the open tomorrow": ("The market opens", "23 09:30"), "Set a reminder for 10 minutes before the bell": ("The market closes in 10 minutes", "22 15:50")}.items():
    fresh()
    got = everyday.round_the_bell(text, NOW)
    check(text, got and (got[0], got[1][0], f"{got[1][1]:%d %H:%M}"), ("reminder", *wanted))
check("Set a timer for the close", everyday.round_the_bell("Set a timer for the close", NOW), ("timer", (90 * 60, "")))
for text in ("Remind me to close my position", "Remind me at 5 to open the garage", "Remind me when the store opens", "Remind me on opening day to wear red", "Remind me at the close of business to email Keith", "Set a timer for 10 minutes"):
    check(f"{text} (not the bell)", everyday.round_the_bell(text, NOW), None)
for text in ("Compare Apple and Samsung", "Compare IRA and HSA", "Split the check with Jake"):
    does(text, None)
for text, words in {"Go back to my practice test": ["practice", "test"], "Pull up my sales dashboard": ["sales", "dashboard"], "Open that article about Nvidia I was reading": ["nvidia"], "Go to the practice test": None, "Find my phone": None, "Go back to sleep": None, "Go back to the part about gamma": None, "Go back to my essay and fix the intro": None, "Go back to the beginning": None, "Show me the math": None}.items():
    fresh()
    check(f"{text} (a tab you have open?)", commands.maybe_open(text), words)

PAGES.setdefault("notes", ("com.apple.Notes", "")), PAGES.setdefault("texts", ("com.apple.MobileSMS", "")), PAGES.setdefault("finder", ("com.apple.finder", "")), PAGES.setdefault("inbox", ("com.apple.Safari", "https://mail.google.com/mail/u/0/#inbox"))
for text, wanted in {
        "Show me my downloads folder": ("folder", "Downloads"), "Copy my last screenshot": ("copy newest", "screenshot"), "Screenshot and copy it": ("screenshot", "clipboard"), "Search my Mac for memo": ("file", ("memo", "show")), "Search my computer for viruses": None,
        "Pull up the buffer ETF spreadsheet": ("file", ("buffer ETF spreadsheet", "open")), "Open the Q3 earnings PDF": ("file", ("Q3 earnings PDF", "open")), "Open the first PDF": None, "Open the memo": None,
        "Send Claude a screenshot": ("look", "look at my screen"), "Show Claude my screen": ("look", "look at my screen"), "Switch to my AirPods": ("settings", "com.apple.Sound-Settings.extension"), "Change my wallpaper": ("settings", "com.apple.Wallpaper-Settings.extension"), "Change the background to blue": None,
        "Start the screen saver": ("system", "screen saver"), "Put it to sleep": ("system", "sleep"), "I want to go to sleep": None, "Which version of macOS is this": ("answer", ("about", "")), "Say that again": ("say again", None), "What did you say?": ("say again", None), "Help": ("help", None), "What can you do?": ("help", None),
        "Make a new folder": ("key", "new folder"), "Write this down": ("note", ""), "Note to self": ("note", ""), "Save this to my notes": ("note", "<this>"), "Put this article in my notes": ("note", "<this>"), "Make a note of this": ("note", "<this>"), "Take a note of what they said": None,
        "Send a text to mom": ("text", ("mom", "")), "Send Katie a message": ("text", ("Katie", "")), "Send her a text": None, "Send Kyle the memo": None, "Send it": None,
        "Snooze": ("timer", (540, "Snooze is over")), "Snooze for five minutes": ("timer", (300, "Snooze is over")), "Start a pomodoro": ("timer", (1500, "Pomodoro")), "How do I get home?": ("url", "https://www.google.com/maps/dir/?api=1&destination=home"), "How long to get home?": ("url", "https://www.google.com/maps/dir/?api=1&destination=home"),
        "What's the surf like?": ("url", "https://www.google.com/search?q=surf+report+near+me"), "Surf report for Virginia Beach": ("url", "https://www.google.com/search?q=surf+report+in+Virginia+Beach"), "What are waves": None,
        "Make a list called packing": ("list", ("make", "packing", [])), "Create a grocery list": ("list", ("make", "grocery", [])), "Start a shopping list with milk and eggs": ("list", ("make", "shopping", ["Milk", "Eggs"])), "Make a list of the best ETFs": None}.items():
    does(text, wanted, "notes")
for text, wanted in {"Go to reddit.com slash r slash golf": "https://reddit.com/r/golf", "Go to r slash golf": "https://reddit.com/r/golf", "Pull up the golf subreddit": "https://reddit.com/r/golf", "Go to the wall street bets subreddit on Reddit": "https://reddit.com/r/wallstreetbets", "Open github.com slash anthropics": "https://github.com/anthropics",
                     "Go to localhost colon 3000": "http://localhost:3000", "Open local host 8,080 slash admin": "http://localhost:8080/admin", "Go to example dot org slash about": "https://example.org/about", "Open watch later": "https://www.youtube.com/playlist?list=WL", "Go to Bose": "https://www.bose.com"}.items():
    does(text, ("url", wanted), "news"), does(text, ("url", wanted), "claude")
for text, wanted in {"Open my history": ("browser", "history"), "Show my bookmarks": ("browser", "bookmarks"), "Open my reading list": ("browser", "show reading list"), "What is a slash command": None, "Type reddit.com slash r slash golf": ("type", "reddit.com/r/golf")}.items():
    does(text, wanted, "news")
for text, wanted in {"Send it": "Return", "Okay, go ahead and send it": "Return", "Send": "Return"}.items():
    fresh("texts")
    got = commands.parse(text)
    check(f"{text}  (a text is ready)", bool(got) and got[0] == "refuse" and wanted in got[1], True)
does("Don't send it", ("leave it", None), "texts"), does("Make a new folder", None, "news")
does("Make a new folder", ("in app", ("Finder", "Make a new folder", [["n", "command", "shift"]])), "finder"), does("Snooze", ("press", ("snooze", "button")), "inbox"), does("Take me home", ("url", "https://www.google.com/maps/dir/?api=1&destination=home"), "notes"), does("Take me home", None, "news")
for text in ("Write this down", "Save this to my notes", "Send a text to mom", "Create a grocery list", "Make a list called packing", "Say that again please", "What can you do?", "Help", "Put it to sleep", "Change my wallpaper", "Send it", "Take me home", "What's the surf like?"):
    fresh("claude")
    got = commands.parse(text)
    check(f"{text}  (talking to Claude)", got if got and got[0] != "read" else None, None)
does("Pull up the buffer ETF spreadsheet", ("file", ("buffer ETF spreadsheet", "open")), "claude")  # voice.py asks Claude when there's no such file
for text, answers in {"Flip a coin": {"Heads.", "Tails."}, "Heads or tails": {"Heads.", "Tails."}, "Roll a die": {f"{n}." for n in range(1, 7)}, "Pick a number between three and five": {"3.", "4.", "5."}, "Give me a random number": {f"{n}." for n in range(1, 11)}, "Roll two dice": {f"{a} and {b}." for a in range(1, 7) for b in range(1, 7)}}.items():
    fresh("notes")
    got = commands.parse(text)
    check(f"{text}  (by chance)", bool(got) and got[0] == "answer" and got[1][0] == "say" and got[1][1] in answers, True)
fresh("notes")
controls.FOUND.update(path="/Users/you/Documents/Resume.pdf", when=everyday.controls.time.time())
for text, wanted in {"Open it": ("found again", "open"), "Pull it up": ("found again", "open"), "Show me it in Finder": ("found again", "show"), "Open that file": ("found again", "open")}.items():
    does(text, wanted, "finder")
controls.FOUND.update(path="", when=0.0)
does("Open it", None, "finder")

# how far back you want to see, on a chart of Nvidia and from anywhere else
commands.LAST.clear()
CHART = "https://www.tradingview.com/chart/?symbol="


def on_a_chart(text, wanted, where="chart"):
    fresh(where)
    if where == "chart":
        commands.remember(("url", PAGES["chart"][1]))
    got = commands.parse(commands.fix_words(text))
    check(f"{text}  (in {where})", got and (got[0], got[1] if isinstance(got[1], list) else got[1].replace(CHART, "") if got[0] == "url" else got[1][:14]), wanted)


for text, wanted in {
        "Show me the last five years": "NVDA&interval=W", "Show me the past year": "NVDA&interval=D", "Show me year to date": "NVDA&interval=D", "Show me the last month": "NVDA&interval=60", "Show me this week": "NVDA&interval=30", "Show me just today": "NVDA&interval=5", "Zoom out to five years": "NVDA&interval=W",
        "Go back to 2008": "NVDA&interval=M", "Show me the whole history": "NVDA&interval=M", "Show me the one year chart": "NVDA&interval=D", "Make it a five year": "NVDA&interval=W", "How has Nvidia done this year?": "NVDA&interval=D", "Show me Apple over the last ten years": "AAPL&interval=M", "Show me the ten year chart": "TVC%3AUS10Y",
        "Pull up the 5 year": "TVC%3AUS05Y", "What's the yield on the 10 year?": "TVC%3AUS10Y"}.items():
    on_a_chart(text, ("url", wanted))
for where in ("news", "claude"):
    for text, wanted in {"Show me a five year chart of Nvidia": "NVDA&interval=W", "Pull up Tesla for the past month": "TSLA&interval=60", "Show me gold since 2008": "TVC%3AGOLD&interval=M", "Pull up a chart of the ten year": "TVC%3AUS10Y", "Pull up the 5 year": "TVC%3AUS05Y"}.items():
        on_a_chart(text, ("url", wanted), where)
    for text in ("Show me our revenue over the last year", "Show me the last five years of returns", "Show me what we did today", "Show me the last five years", "Show me my spending this month"):
        on_a_chart(text, None, where)
for text in ("Compare it to the S&P", "Put the S&P next to it", "Compare this with the S&P"):
    on_a_chart(text, ("two windows", [CHART + "NVDA", CHART + "SP%3ASPX"]))
for text in ("Log scale", "Turn on extended hours", "Add this to my watchlist", "Next ticker", "Show me it in percent change"):
    fresh("chart"), commands.remember(("url", PAGES["chart"][1]))
    got = commands.parse(text)
    check(f"{text}  (yours to press)", bool(got) and got[0] == "refuse" and "TradingView" in got[1], True)
for text in ("Buy 10 shares", "Buy a call", "Sell two contracts", "Add two contracts", "Grab me 100 more shares at the market"):
    fresh("chart"), commands.remember(("url", PAGES["chart"][1]))
    got = commands.parse(text)
    check(f"{text}  (never)", bool(got) and got[0] == "refuse" and "Trades are yours" in got[1], True)
for text, wanted in {"Show me the movers": "stocks/gainers", "Show me today's losers": "stocks/losers", "Find movers near me": "maps/search", "Show me Berkshire's holdings": "13F", "Show me Apple's latest earnings": "Apple+latest+earnings"}.items():
    fresh("news")
    got = commands.parse(text)
    check(f"{text}  (a page for it)", bool(got) and got[0] == "url" and wanted in got[1], True)
fresh("chart"), commands.remember(("url", PAGES["chart"][1]))
check("What are the greeks?", commands.parse("What are the greeks?"), ("url", "https://www.barchart.com/stocks/quotes/NVDA/volatility-greeks"))
does("Show me today's news", ("app", "News")), does("Go to TJ Maxx", ("url", "https://tjmaxx.tjx.com"))

# several at once
def at_once(text, wanted):
    fresh("notes")
    got = commands.parse(commands.fix_words(text))
    short = [(one[1][0], f"{one[1][1]:%H:%M}") if one[0] == "reminder" and one[1][1] else (one[0], one[1][0]) if one[0] in ("timer", "reminder", "text") else one for one in (got[1] if got and got[0] == "steps" else [got] if got else [])]
    check(text, short, wanted)


for text, wanted in {
        "Set an alarm for 6 and another for 6:30 tomorrow": [("Alarm", "06:00"), ("Alarm", "06:30")], "Wake me up at 6, 6:15 and 6:30": [("Wake up", "06:00"), ("Wake up", "06:15"), ("Wake up", "06:30")], "Set alarms for 6 and 6:30 AM": [("Alarm", "06:00"), ("Alarm", "06:30")],
        "Please create an alarm for 5:45 am and an alarm for 6:15 am": [("Alarm", "05:45"), ("Alarm", "06:15")], "Set an alarm for noon and midnight": [("Alarm", "12:00"), ("Alarm", "00:00")],
        "Set an alarm for 6:30 AM and text Katie good night": [("Alarm", "06:30"), ("text", "Katie")], "Set an alarm for 6:30 AM and open my notes": [("Alarm", "06:30"), ("app", "Notes")],
        "Remind me to call mom at 5 PM and email Keith at 6 PM": [("Call mom", "17:00"), ("Email Keith", "18:00")], "Remind me at 5 PM to call mom and at 6 PM to email Keith": [("Call mom", "17:00"), ("Email Keith", "18:00")],
        "Remind me to call mom and email Keith at 6 PM": [("Call mom and email Keith", "18:00")], "Remind me to buy milk and play golf at 5 PM": [("Buy milk and play golf", "17:00")], "Remind me to stretch at 3 PM and set a timer for 20 minutes": [("Stretch", "15:00"), ("timer", 1200)],
        "Set a timer for 5 minutes and another for 10": [("timer", 300), ("timer", 600)], "Set a 5 minute and a 10 minute timer": [("timer", 300), ("timer", 600)], "Set timers for 5, 10 and 15 minutes": [("timer", 300), ("timer", 600), ("timer", 900)],
        "Set a timer for 5 minutes and 30 seconds": [("timer", 330)], "Set a timer for an hour and 10 minutes": [("timer", 4200)], "Set a timer for an hour and a half": [("timer", 5400)], "Set a timer for 2 minutes and 5 seconds and another for 10 minutes": [("timer", 125), ("timer", 600)]}.items():
    at_once(text, wanted)

for where in ("news", "claude"):
    for text, wanted in {"Pull up Nvidia": "NVDA", "Pull up Micron": "MU", "Bring up Palantir": "PLTR", "Pull up D-Wave": "QBTS", "Pull up Intel": "INTC"}.items():
        on_a_chart(text, ("url", wanted), where)
    for text, wanted in {"Pull up Starbucks": "https://www.starbucks.com", "Pull up Home Depot": "https://www.homedepot.com", "Pull up Bank of America": "https://www.bankofamerica.com", "Go to Nvidia": "https://www.google.com/search?q=Nvidia", "Pull up Disney": "https://www.google.com/search?q=Disney"}.items():
        does(text, ("url", wanted), where)

# newer Macs keep Safari somewhere else, and it's still an app
somewhere, home = Path(tempfile.mkdtemp()), os.environ.get("HOME", "")
(somewhere / "Applications" / "Chess.app").mkdir(parents=True)
os.environ["HOME"] = str(somewhere)
REAL_APPS.cache_clear()
check("Safari is always there", {REAL_APPS().get("chess"), REAL_APPS().get("safari")}, {"Chess", "Safari"})
os.environ["HOME"] = home
REAL_APPS.cache_clear()

# said to nobody in particular, or under your breath
for text, wanted in {"Wait": ("nothing yet", None), "Hold on a second": ("nothing yet", None), "Um, let me think": ("nothing yet", None), "Just a minute": ("nothing yet", None), "My bad": ("answer", ("say", "No problem.")), "Yes": None, "No": None, "Okay": None, "Hold on to that thought": None,
                     "Stop": ("quiet", None), "Shut that off": ("quiet", None), "That's enough": ("quiet", None), "Play it again": ("video", ("restart", None)), "Run it back": ("video", ("restart", None)), "Go back to the last thing": ("tab", ("back", [], None)), "Go back to the last thing I was working on": ("recent", ("thing", "")),
                     "Turn this shit up": ("volume", ("by", 15)), "Turn the fucking volume down": ("volume", ("by", -15)), "Lock my shit": ("system", "lock"), "Text Kyle that it was fucking awesome": ("text", ("Kyle", "It was fucking awesome")), "Hold on, pull up the VIX": ("url", CHART + "TVC%3AVIX")}.items():
    does(text, wanted, "notes")
for text in ("Wait", "Hold on a second", "My bad", "Stop", "That's enough", "Play it again"):
    does(text, None, "claude")
    controls.SHOWING = "all"  # Claude just asked you something
    does(text, ("quiet", None) if text in ("Stop", "That's enough") else ("video", ("restart", None)) if text == "Play it again" else None, "notes")
    controls.SHOWING = ""

# what those sound like through a microphone
for text, wanted in {"Cool up the golf subreddit": ("url", "https://reddit.com/r/golf"), "Full up MNQ": ("url", CHART + "CME_MINI%3AMNQ1%21"), "Hold up MNQ": ("url", CHART + "CME_MINI%3AMNQ1%21"), "Pullup Broadcom": ("url", CHART + "AVGO"), "Pull up micron": ("url", CHART + "MU"), "Pull up deep wave": ("url", CHART + "QBTS"),
                     "Hold up the sign": None, "Pull up recipes": ("url", "https://www.google.com/search?q=recipes"), "Make a list, call Road Trip.": ("list", ("make", "road trip", [])), "then a text to mom.": ("text", ("mom", "")), "Joe Claude, my screen": ("look", "look at my screen")}.items():
    does(text, wanted, "notes")
for text, wanted in {"Show me your to date": "NVDA&interval=D"}.items():
    on_a_chart(text, ("url", wanted))
on_a_chart("compared to the S&P", ("two windows", [CHART + "NVDA", CHART + "SP%3ASPX"]))
at_once("Wake me up at six fifteen", [("Wake up", "06:15")]), at_once("Set an alarm for seven oh five PM", [("Alarm", "19:05")])
fresh("notes")
check("Roll to dice", (commands.parse(commands.fix_words("Roll to dice.")) or ("",))[0], "answer")

for where in ("news", "claude"):
    for text, wanted in {"Pull up Lowe's": "https://www.lowes.com", "Pull up Domino's for me": "https://www.dominos.com"}.items():
        does(text, ("url", wanted), where)
    for text, wanted in {"Pull up a chart of the Russell2000": "TVC%3ARUT", "Pull up the Russell 2000": "TVC%3ARUT", "Show me the Russell 2000 over the last five years": "TVC%3ARUT&interval=W", "Show me Apple since 2008": "AAPL&interval=M", "Pull up a chart of Booking Holdings": "BKNG"}.items():
        on_a_chart(text, ("url", wanted), where)

# two or three things in one sentence, and never just half of one
GOOGLE, MAPS, GMAIL = "https://www.google.com/search?q=", "https://www.google.com/maps/dir/?api=1&destination=", "https://mail.google.com/mail/u/0/#search/"
SITE, MINE = {"tv": "https://www.tradingview.com/chart/", "yt": "https://www.youtube.com", "volland": "https://www.vol.land", "mail": "https://mail.google.com", "espn": "https://www.espn.com"}, "open mine"
for text, wanted in {
    "Mute it and minimize this": [("volume", ("mute", True)), ("window", ("minimize", None))], "Set a timer for 25 minutes and open my practice test": [("timer", (1500, "")), (MINE, "open my practice test")],
    "Open my practice test and set a timer for 25 minutes": [(MINE, "Open my practice test"), ("timer", (1500, ""))], "Open TradingView and my practice test": [("url", SITE["tv"]), (MINE, "open my practice test")],
    "Open TradingView, then Volland, then my sales dashboard": [("url", SITE["tv"]), ("url", SITE["volland"]), (MINE, "open my sales dashboard")], "Open TradingView, Volland and my sales dashboard": [("url", SITE["tv"]), ("url", SITE["volland"]), (MINE, "open my sales dashboard")],
    "Open YouTube and Gmail and then set a timer for 5 minutes": [("url", SITE["yt"]), ("url", SITE["mail"]), ("timer", (300, ""))], "Open my calendar and my email": [("app", "Calendar"), ("url", SITE["mail"])],
    "Open my resume and my cover letter": [("file", ("resume", "open")), ("file", ("cover letter", "open"))], "Close this and open a new tab": [("close", ("", 1, "current")), ("browser", "new tab")], "Close this tab and open a new one": [("close", ("", 1, "current")), ("browser", "new tab")],
    "Quit Spotify and Notes": [("quit", "Spotify"), ("quit", "Notes")], "Hide Safari and Notes": [("hide", "Safari"), ("hide", "Notes")], "Hide Safari and open Notes": [("hide", "Safari"), ("app", "Notes")], "Zoom in twice": [("browser", "zoom in")] * 2,
    "Zoom in twice and scroll down": [("browser", "zoom in"), ("browser", "zoom in"), ("scroll", ("down", 1))], "Scroll down and zoom out twice": [("scroll", ("down", 1)), ("browser", "zoom out"), ("browser", "zoom out")], "Make Safari full screen and zoom in": [("window", ("maximize", "Safari")), ("browser", "zoom in")],
    "Copy that and search for it": [("key", "copy"), ("copied", "search")], "Copy this and Google it": [("key", "copy"), ("copied", "search")], "Take a screenshot and open it": [("screenshot", "file"), ("newest", "screenshot")],
    "Go to YouTube and play the first video": [("url", SITE["yt"]), ("click", ("", 1, "video"))], "Go to YouTube and play the first one": [("url", SITE["yt"]), ("click", ("", 1, ""))],
}.items():
    does(text, ("steps", wanted), "notes")
for text, wanted in {
    "Open YouTube in a new tab and search for iron swing drills": ("urls", ["https://www.youtube.com/results?search_query=iron+swing+drills"]), "Open two tabs, one for ESPN and one for YouTube": ("urls", [SITE["espn"], SITE["yt"]]),
    "Make a new note called golf and write down keep your head still": ("note", "Golf\nKeep your head still"), "Make a new note called golf": ("note", "Golf"), "Make a folder called receipts and open it": ("steps", [("new folder", ("receipts", "Desktop")), ("found again", "open")]),
    "Make a new folder on my desktop and call it school": ("new folder", ("school", "Desktop")), "Make a new folder called Smith and Sons": ("new folder", ("Smith and Sons", "Desktop")), "Take a screenshot and put it on my desktop": ("screenshot", "file"),
    "Scroll down twice": ("scroll", ("down", 2)), "Scroll up a couple of times": ("scroll", ("up", 2)), "What time is it in Tokyo and London": ("answer", ("time", "Tokyo and London")), "Make Safari full screen": ("window", ("maximize", "Safari")),
    "Put the chart on the left and my notes on the right": ("side by side", ("Safari", "Notes")), "Put this on the left and Safari on the right": ("side by side", ("Notes", "Safari")), "Quit Spotify and Photoshop": None,
    "Get me directions to the airport and tell me how long it takes": ("url", MAPS + "the+airport"), "Go to Gmail and search for invoices from Amazon": ("url", GMAIL + "invoices+from+Amazon"), "Open Gmail and look for the Fidelity statement": ("url", GMAIL + "Fidelity+statement"),
    "Open my email and find the one from Fidelity": ("url", GMAIL + "from%3AFidelity"), "Go to Gmail and compose an email": ("url", "https://mail.google.com/mail/?view=cm&fs=1&tf=1"), "Screenshot that and send it to Claude": ("look", "look at my screen"),
    "Click submit and tell me if I got it right": None, "Click save and close": ("click", ("save and close", 0, "")), "What tab was I just on": ("tab", ("back", [], None)),
    # sites that are also words, and what you're going there for
    "Go to Match.com": ("url", "https://match.com"), "Pull up Movies.com": ("url", "https://movies.com"), "Pull up Volland for SPX": ("url", SITE["volland"]), "Go to YouTube for golf tips": ("url", "https://www.youtube.com/results?search_query=golf+tips"),
    "Pull up ESPN for the Clemson score": ("url", GOOGLE + "Clemson+score+ESPN"), "Go to YouTube for a second": ("url", SITE["yt"]), "Look up the Series 65 pass rate": ("url", GOOGLE + "the+Series+65+pass+rate"), "Look up game 7": ("url", GOOGLE + "game+7"),
    "Look up the movie 300": ("url", GOOGLE + "300+movie"), "Pull up my LinkedIn post": ("url", "https://www.linkedin.com/in/me/"), "Open TradingView, Volland": ("steps", [("url", SITE["tv"]), ("url", SITE["volland"])]),
    # music by who it's by, and tee times by where
    "Put on some Morgan Wallen": ("spotify", ("play", "Morgan Wallen", False)), "Put on Morgan Wallen": ("spotify", ("play", "Morgan Wallen", False)), "Bump some Drake": ("spotify", ("play", "Drake", False)),
    "Put on some AC/DC": ("spotify", ("play", "AC/DC", False)), "Put on some makeup": None, "Turn on some lights": None, "Run some Python": None, "Put on Spotify": ("app", "Spotify"),
    "Find me a tee time at Bethpage": ("url", GOOGLE + "Bethpage+tee+times"), "Tee times near me": ("url", GOOGLE + "tee+times+near+me"), "Tee times Sunday": ("url", GOOGLE + "tee+times+Sunday+near+me"),
    "Play Hotel California": ("spotify", ("play", "Hotel California", False)), "Play Carry You Home by Alex Warren": ("spotify", ("play", "Carry You Home by Alex Warren", False)), "Play some live music near me": ("url", GOOGLE + "live+music+near+me"), "Pull up US Open tee times": ("url", GOOGLE + "US+Open+tee+times"),
}.items():
    does(text, wanted, "notes")
for text in ("Pull up my sales dashboard and fix the header", "Open my essay and make it shorter", "Pull up my notes and tell me what's missing", "Mute it and fix the bug"):
    does(text, None, "claude")
for text, wanted in {"Pull that up on the weekly": "NVDA&interval=W", "Pull it up on the 15 minute": "NVDA&interval=15"}.items():
    on_a_chart(text, ("url", wanted))
on_a_chart("Put on some AC/DC", ("spotify", ("play", "AC/DC", False))), on_a_chart("Put on Spotify", ("app", "Spotify")), on_a_chart("Switch to Spotify", ("app", "Spotify"))
fresh("notes")
got = commands.parse("Remind me tomorrow at 9 to email Kyle and at noon to grab lunch")
check("two reminders for tomorrow", got and got[0] == "steps" and [(what, f"{when:%H:%M}", (when.date() - datetime.now().date()).days) for _, (what, when) in got[1]], [("Email Kyle", "09:00", 1), ("Grab lunch", "12:00", 1)])
fresh("news")
check("the same app on both sides", (commands.parse("Put Safari on the left and this on the right") or ("",))[0], "refuse")

# a picture of one window, and a file by where it is and what it's called
for text, wanted in {"Take a screenshot of this window": ("screenshot", "window"), "Screenshot this window": ("screenshot", "window"), "Take a screenshot of just this window": ("screenshot", "window"), "Take a picture of this window": ("screenshot", "window"), "Grab a window screenshot": ("screenshot", "window"), "Take a screenshot of the window and put it on my desktop": ("screenshot", "window"), "Take a screenshot": ("screenshot", "file"), "Take a screenshot of my screen": ("screenshot", "file"), "Copy a screenshot to the clipboard": ("screenshot", "clipboard"),
        "Open the folder on my desktop called trading": ("file", ("trading", "open")), "Open the folder on my desktop named trading": ("file", ("trading", "open")), "Open the file on my desktop called budget": ("file", ("budget", "open")), "Find the folder in my documents called taxes": ("file", ("taxes", "show")), "Open the PDF in my downloads called syllabus": ("file", ("syllabus", "open")), "Pull up the spreadsheet on my desktop called budget": ("file", ("budget", "open")),
        "Hide everything except Safari": ("steps", [("app", "Safari"), ("key", "hide others")]), "Minimize everything but Notes": ("steps", [("app", "Notes"), ("key", "hide others")]), "Hide everything except this": ("key", "hide others"), "Hide everything": ("desktop", None), "Put the window back where it was": ("window", ("back", None)), "How long until my battery dies?": ("answer", ("battery", "")), "When will my laptop be charged?": ("answer", ("battery", ""))}.items():
    does(text, wanted)
# the day can be what it's about, and not when to remind you
for text, what, when in (
    ("Remind me to let Sam know about Saturday", "Let Sam know about Saturday", None), ("Remind me to book a tee time for Saturday", "Book a tee time for Saturday", None), ("Remind me tonight to book a tee time for Saturday", "Book a tee time for Saturday", "20:00"), ("Remind me to call mom on Saturday", "Call mom", "Saturday 09:00"),
    ("Remind me at 9:25 to get ready for the open", "Get ready for the open", "09:25"), ("Remind me at 3 to check my stops before the close", "Check my stops before the close", "15:00"), ("Remind me before the open to check futures", "Check futures", "09:15"), ("Remind me to check IonQ earnings after the close", "Check IonQ earnings", "16:05"),
    ("Remind me this weekend to clean my clubs", "Clean my clubs", "Saturday 09:00"), ("Remind me to clean my clubs this weekend", "Clean my clubs", "Saturday 09:00"),
):
    got = commands.parse(text)
    at = got and got[0] == "reminder" and got[1][1]
    check(text, (got and got[0] == "reminder" and got[1][0], at.strftime("%A %H:%M" if when and " " in when else "%H:%M") if at else None), (what, when))

print(f"{checked} everyday things checked, {wrong} wrong")
sys.exit(bool(wrong))
