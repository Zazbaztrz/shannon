"""Checks what Shannon does in the app in front of you: the next sheet in Excel, your microphone in Zoom, list view in Finder. Run: python3 test_apps.py"""

import sys

import apps
import commands
import controls

checked = wrong = 0


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Music", "Spotify", "Calendar", "Mail", "Reminders", "Keynote", "Pages", "Numbers", "Photos", "Preview", "Zoom", "Finder", "Terminal", "Microsoft Excel", "Microsoft Word", "Microsoft PowerPoint", "Visual Studio Code")}
KEYNOTE, POWERPOINT, EXCEL, NUMBERS, WORD = "com.apple.iWork.Keynote", "com.microsoft.Powerpoint", "com.microsoft.Excel", "com.apple.iWork.Numbers", "com.microsoft.Word"
FINDER, CALENDAR, PHOTOS, PREVIEW, NOTES, MAIL, CODE, ZOOM = "com.apple.finder", "com.apple.iCal", "com.apple.Photos", "com.apple.Preview", "com.apple.Notes", "com.apple.mail", "com.microsoft.VSCode", "us.zoom.xos"
SAFARI, CHROME = "com.apple.Safari", "com.google.Chrome"
SLIDES, SHEETS, DOCS, MEET, GCAL = "https://docs.google.com/presentation/d/a/edit", "https://docs.google.com/spreadsheets/d/a/edit", "https://docs.google.com/document/d/a/edit", "https://meet.google.com/abc-defg-hij", "https://calendar.google.com/calendar/u/0/r/week"


def does(text, app, page=""):
    """What it presses: ["command shift n"], or the menu command or button it looks for."""
    controls.FRONT.update(app=app, page=page, title="", name="")
    commands.DID.clear(), commands.OPENED.clear()
    action = commands.would_do(text)
    if not action or action[0] != "in app":
        return action
    return [" ".join([*step[1:], step[0]]) if isinstance(step, list) else step if isinstance(step, str) else step.get("menu") or step.get("button") for step in action[1][2]]


for app, page, asked in (
    (KEYNOTE, "", {"Start the slideshow": ["command option p"], "Present this": ["command option p"], "Play the presentation": ["command option p"], "End the slideshow": ["escape"], "Stop presenting": ["escape"], "New slide": ["command shift n"], "Add another slide": ["command shift n"], "Next slide": ("key", "right")}),
    (POWERPOINT, "", {"Start the slideshow": ["command shift enter"], "Present from here": ["command enter"], "End the show": ["escape"], "Give me a new slide": ["command shift n"], "Previous slide": ("key", "left")}),
    (SAFARI, SLIDES, {"Start presenting": ["start slideshow|slideshow|present"], "Add a slide": ["new slide"]}),
    (EXCEL, "", {"Next sheet": ["option right"], "Previous sheet": ["option left"], "Go back a sheet": ["option left"], "Insert a row": ["rows"], "Add a column": ["columns"], "Sum this column": ["command shift t"], "Autosum": ["command shift t"], "Go to cell B5": ["control g", "B5", "enter"], "Go to b 12": ["control g", "B12", "enter"], "Add a filter": ["command shift f"], "Freeze the top row": ["freeze top row"], "Make these dollars": ["control shift 4"], "Format this as a percent": ["control shift 5"], "Fill down": ["control d"], "Find revenue": ["command f", "revenue"]}),
    (NUMBERS, "", {"Next sheet": ["command shift ]"], "Previous sheet": ["command shift ["], "Add a row": ["add row below"], "Add a column": ["add column after"]}),
    (SAFARI, SHEETS, {"Next sheet": ["option down"], "Previous tab": None, "Previous sheet": ["option up"]}),
    (SAFARI, DOCS, {"Add a comment": ["command option m"], "Word count": ["command shift c"], "Add a link": ["command k"]}),
    (WORD, "", {"Add a comment": ["command option a"], "Find revenue": ["command f", "revenue"], "Double space this": ["command 2"], "Page break": ["command enter"]}),
    (FINDER, "", {"List view": ["command 2"], "Show it as icons": ["command 1"], "Switch to column view": ["command 3"], "New folder": ["command shift n"], "Make a new folder": ["command shift n"], "Go up a folder": ["command up"], "Show hidden files": ["command shift ."], "Get info": ["command i"], "Quick look": ["space"], "Duplicate this": ["command d"], "Rename this": ["enter"], "Sort by date": ["date modified"], "Sort these by size": ["size"], "Open the applications folder": ["command shift a"], "Compress this": ["compress"], "New window": ["command n"]}),
    (CALENDAR, "", {"Week view": ["command 2"], "Show me the month": ["command 3"], "Month view": ["command 3"], "Go to today": ["command t"], "Next week": ["command 2", "command right"], "Next month": ["command 3", "command right"], "Last month": ["command 3", "command left"], "Day view": ["command 1"]}),
    (SAFARI, GCAL, {"Week view": ["w"], "Month view": ["m"], "Go to today": ["t"], "Next week": ["w", "n"], "Previous month": ["m", "p"]}),
    (PHOTOS, "", {"Next photo": ["right"], "Previous picture": ["left"], "Favorite this": ["."], "Rotate it": ["command r"]}),
    (PREVIEW, "", {"Next page": ["page down"], "Previous page": ["page up"], "Go to page 5": ["command option g", "5", "enter"], "Page twelve": ["command option g", "12", "enter"], "Rotate this": ["command r"], "Find revenue": ["command f", "revenue"], "Search for revenue in this": ["command f", "revenue"], "Show the thumbnails": ["command option 2"]}),
    (NOTES, "", {"Find golf": ["command option f", "golf"], "Search my notes for golf": ["command option f", "golf"], "Pin this note": ["pin note"], "Check that off": ["command shift u"]}),
    (MAIL, "", {"Reply": ["command r"], "Reply to this": ["command r"], "Reply all": ["command shift r"], "Forward this": ["command shift f"], "Archive this": ["control command a"], "Next email": ["down"], "Previous message": ["up"], "Flag this": ["command shift l"], "New email": ["command n"], "Check for new mail": ["command shift n"]}),
    (CODE, "", {"Open the terminal": ["control `"], "Save all": ["command option s"], "Go to line 40": ["control g", "40", "enter"], "Find in files": ["command shift f"], "Comment this out": ["command /"], "Toggle the sidebar": ["command b"], "Close the file": ["command w"], "Next file": ["control tab"], "Format this": ["option shift f"], "Command palette": ["command shift p"], "Search everywhere for parse": ["command shift f", "parse"], "Find parse": ["command f", "parse"]}),
    (ZOOM, "", {"Mute me": ["mute audio"], "Mute my mic": ["mute audio"], "Unmute me": ["unmute audio"], "Unmute": ["unmute audio"], "Turn off my camera": ["stop video"], "Stop my video": ["stop video"], "Turn my camera on": ["start video"], "Share my screen": ["start share"], "Stop sharing": ["stop share"], "Leave the meeting": ["command w"]}),
    (SAFARI, MEET, {"Mute me": ["turn off microphone"], "Unmute myself": ["turn on microphone"], "Turn off my camera": ["turn off camera"], "Raise my hand": ["raise hand"], "Share my screen": ["present now|share screen"]}),
):
    for text, wanted in asked.items():
        got = does(text, app, page)
        check(f"{text} ({app} {page})", got == wanted if wanted is not None else not isinstance(got, list), got)
        if isinstance(wanted, list):
            check(f"set words: {text}", commands.how_sure(text) == 2 and commands.sort_of(text) == "set" or "find" in text.lower() or "search" in text.lower(), commands.sort_of(text))

# the same words somewhere else mean what they always did
for text in ("Next sheet", "Mute me", "List view", "Reply all", "Week view", "Go to line 40", "Save all", "Start the slideshow"):
    got = does(text, SAFARI, "https://www.nytimes.com/x")
    check(f"nothing for it on a news page: {text}", not isinstance(got, list), got)
check("the news page's next page is the news page's", does("Next page", SAFARI, "https://www.nytimes.com/x") == ("tab", ("next", [], None)), does("Next page", SAFARI, "https://www.nytimes.com/x"))
check("new folder with a name still works", does("Make a new folder called receipts", FINDER)[0] == "new folder", does("Make a new folder called receipts", FINDER))
for text in ("Find a flight to Denver on Friday", "Find me a tee time", "Look for desk lamps on Amazon", "Search for golf gloves", "Find the nearest gas station", "Find restaurants in Savannah", "Find videos of dogs", "Search YouTube for cats", "Search Google for revenue"):
    got = does(text, EXCEL)
    check(f"that's for the web, even from Excel: {text}", got and got[0] in ("url", "urls"), got)
for text in ("Find the derivative", "Find the error in each of these sentences and correct them", "Find the average score for math and science", "Find the longest rivers in India", "Find two effects of using plastic straws", "Find the sum of the following two fractions", "Find similarities between the two", "Find the error in this code", "Find typos in this document", "Find the word that doesn't belong", "Find food and order"):
    for app in (EXCEL, WORD, NOTES, CODE, PREVIEW):
        check(f"that's for Claude, not a word to find: {text}", not isinstance(does(text, app), list), does(text, app))
for text, app in (("The last one", PHOTOS), ("The last one", MAIL), ("List", FINDER), ("Open the list", FINDER), ("Show the list", FINDER)):
    check(f"too little to go on: {text}", not isinstance(does(text, app), list), does(text, app))
check("a few words in what's open", does("Find golf swing in my notes", NOTES) == ["command option f", "golf swing"] and does("Find the word revenue", WORD) == ["command f", "revenue"] and does("Find net income in this document", WORD) == ["command f", "net income"], does("Find golf swing in my notes", NOTES))
check("a chart is a chart, even from Excel", does("Pull up a chart of MNQ", EXCEL)[0] == "url")
check("next tab in Safari with a spreadsheet", does("Next tab", SAFARI, SHEETS) == ("tab", ("next", [], None)), does("Next tab", SAFARI, SHEETS))
controls.FRONT.update(app=SAFARI, page="https://www.nytimes.com/x")
for text, first, name, asked in (("Open Excel and add a row", ("app", "Microsoft Excel"), "Excel", "Add a row"), ("Open Finder and show it as a list", ("app", "Finder"), "Finder", "Show it as a list"), ("Go to Google Calendar and show me the month", ("url", "https://calendar.google.com"), "Google Calendar", "Show me the month"), ("Open Keynote and start the slideshow", ("app", "Keynote"), "Keynote", "Start the slideshow")):
    commands.DID.clear(), commands.OPENED.clear()
    got = commands.would_do(text)
    check(f"in the app it just opened: {text}", got and got[0] == "steps" and got[1][0] == first and got[1][1][0] == "in app" and got[1][1][1][0] == name, got)
controls.FRONT.update(app=EXCEL, page="")
got = commands.would_do("Go to the next sheet and sum this column")
check("two in one go", got and got[0] == "steps" and [kind for kind, _ in got[1]] == ["in app", "in app"], got)

# never where a stray key could cost something
for app in ("com.apple.Terminal", "com.tdameritrade.thinkorswim", "com.1password.1password"):
    for text in ("Next sheet", "Reply", "New folder", "Mute me"):
        got = does(text, app)
        check(f"no keys in {app}: {text}", not isinstance(got, list), got)
for name, (where, does_what) in apps.APPS.items():
    for pattern, steps in does_what:
        check(f"{name}: every step can be pressed ({pattern[:40]})", bool(apps.in_steps(steps, "B5" if "{cell}" in str(steps) else "5")), steps)
check("nothing here sends, deletes or buys", not [steps for _, does_what in apps.APPS.values() for _, steps in does_what if any(word in str(steps).lower() for word in ("send", "delete", "trash", "buy", "submit", "erase"))])

print(f"{checked} checks inside apps, {wrong} wrong")
sys.exit(1 if wrong else 0)
