"""Checks tabs.py: what your open tabs are called, how they're listed, and what "four" or "the LinkedIn one" means right after. Run: python3 test_tabs.py"""

import re
import sys
import time

import aware
import commands
import controls
import following
import hud
import mac
import onward
import safari
import tabs

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Spotify", "Safari", "Notes", "Mail", "Messages", "Reminders", "Calendar", "Tips")}
SAFARI, CLAUDE = "com.apple.Safari", "com.anthropic.claudefordesktop"
CHART = "https://www.tradingview.com/chart/AbCdEf12/"
checked = wrong = 0


def check(name, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print(f"WRONG  {name}   saw: {saw}")


def which_way(said):
    """"list", "listed" and so on, when that's about your tabs."""
    action = commands.parse(said)
    return action[1][0] if action and action[0] in ("tab", "close tabs") else ""


# ---------------------------------------------------------------- what each one is called: on the screen, and out loud

for address, title, shown, aloud in (
    (CHART + "?symbol=IONQ", "IONQ 34.00 \u25b2 +6.08% Unnamed", "IonQ chart, up 6.08%", "your IonQ chart"),
    (CHART, "MCL1! 57.21 \u25bc \u22120.41% My layout", "MCL chart, down 0.41%", "your MCL chart"),
    (CHART + "?symbol=NVDA", "NVDA 187.54 0.00% Unnamed", "NVIDIA chart", "your NVIDIA chart"),
    (CHART, "Live stock, index, futures, Forex and Bitcoin charts on TradingView", "TradingView", "TradingView"),
    ("https://mail.google.com/mail/u/0/#inbox", "Inbox (15,689) - someone@example.com - Gmail", "Gmail", "Gmail"),
    ("https://mail.google.com/mail/u/0/#inbox", "Inbox - someone@example.com - Gmail", "Gmail", "Gmail"),
    ("https://mail.google.com/mail/u/0/#inbox/FMfcgz", "Lunch on Friday? - someone@example.com - Gmail", "Lunch on Friday? (Gmail)", "Gmail"),
    ("https://www.linkedin.com/feed/", "(6) Feed | LinkedIn", "LinkedIn", "LinkedIn"),
    ("https://www.linkedin.com/in/casey-example/", "(3) Casey Example | LinkedIn", "Casey Example (LinkedIn)", "Casey Example on LinkedIn"),
    ("https://www.linkedin.com/mynetwork/", "(3) My Network | LinkedIn", "My Network (LinkedIn)", "My Network on LinkedIn"),
    ("https://github.com/someone", "someone (Some One) \u00b7 GitHub", "someone (GitHub)", "someone on GitHub"),
    ("https://github.com/someone", "someone", "someone (GitHub)", "someone on GitHub"),
    ("https://github.com/someone/project", "GitHub - someone/project: Talk to your Mac", "someone/project (GitHub)", "project on GitHub"),
    ("https://github.com/someone/project/actions", "Actions \u00b7 someone/project", "Actions, someone/project (GitHub)", "project on GitHub"),
    ("https://github.com/", "GitHub", "GitHub", "GitHub"),
    ("https://www.forexfactory.com/calendar", "Calendar | Forex Factory", "Forex Factory", "Forex Factory"),
    ("https://www.youtube.com/watch?v=x", "(3) How to Fix a Slice: 3 Drills - YouTube", "How to Fix a Slice: 3 Drills (YouTube)", "How to Fix a Slice on YouTube"),
    ("https://www.youtube.com/watch?v=x", "Growing tomatoes (seeds, soil, sunlight, watering and pruning) basics for beginners - YouTube", "Growing tomatoes (YouTube)", "Growing tomatoes on YouTube"),
    ("https://www.youtube.com/", "(3) YouTube", "YouTube", "YouTube"),
    ("https://www.youtube.com/@RickShiels/videos", "Rick Shiels Golf - YouTube", "Rick Shiels Golf (YouTube)", "Rick Shiels Golf on YouTube"),
    ("https://www.google.com/search?q=golf+courses+near+me", "golf courses near me - Google Search", "golf courses near me (Google)", "golf courses near me on Google"),
    ("https://docs.google.com/document/d/1/edit", "Research paper - Google Docs", "Research paper (Google Docs)", "Research paper in Google Docs"),
    ("https://docs.google.com/spreadsheets/d/1/edit", "Budget 2027 - Google Sheets", "Budget 2027 (Google Sheets)", "Budget 2027 in Google Sheets"),
    ("https://drive.google.com/drive/my-drive", "My Drive - Google Drive", "Google Drive", "Google Drive"),
    ("https://calendar.google.com/calendar/u/0/r", "Google Calendar - Week of December 28, 2026", "Google Calendar", "Google Calendar"),
    ("https://www.google.com/maps/place/Somewhere", "12 Main St, Springfield - Google Maps", "12 Main St, Springfield (Google Maps)", "Google Maps"),
    ("https://www.amazon.com/dp/B0", "Amazon.com: Callaway Golf Supersoft Golf Balls : Sports & Outdoors", "Callaway Golf Supersoft Golf Balls (Amazon)", "Callaway Golf Supersoft Golf Balls on Amazon"),
    ("https://www.amazon.com/", "Amazon.com. Spend less. Smile more.", "Amazon", "Amazon"),
    ("https://www.example-office.com/", "The Example People | Workplace Solutions | 5546 Main Avenue, North Springfield, IL, USA", "The Example People", "The Example People"),
    ("https://www.example-office.com/about", "About Us | The Example People", "About Us, The Example People", "About Us, The Example People"),
    ("https://www.example-office.com/", "Home | The Example People", "The Example People", "The Example People"),
    ("https://www.cnbc.com/2026/12/30/nvidia-shares.html", "Nvidia shares rise as AI demand grows", "Nvidia shares rise as AI demand grows (CNBC)", "Nvidia shares rise as AI demand grows on CNBC"),
    ("https://www.netflix.com/browse", "Home - Netflix", "Netflix", "Netflix"),
    ("https://x.com/home", "(2) Home / X", "X", "X"),
    ("https://www.reddit.com/r/golf/", "r/golf", "r/golf (Reddit)", "golf on Reddit"),
    ("https://claude.ai/chat/1", "Building a voice tool - Claude", "Building a voice tool (Claude)", "Building a voice tool on Claude"),
    ("https://www.nytimes.com/", "The New York Times - Breaking News, US News, World News and Videos", "The New York Times", "the New York Times"),
    ("", "", "an empty tab", "an empty tab"),
    ("favorites://", "Start Page", "an empty tab", "an empty tab"),
    ("https://www.example.com/report.pdf", "", "example.com", "example.com"),
    ("https://some.example.com/orbit", "ORBIT", "ORBIT", "ORBIT"),
    ("https://apply.example.com/f/1", "Example Ventures & Garden Fund Application", "Example Ventures & Garden Fund Application", "Example Ventures & Garden Fund Application"),
    ("https://en.wikipedia.org/wiki/Claude_Shannon", "Claude Shannon - Wikipedia", "Claude Shannon (Wikipedia)", "Claude Shannon on Wikipedia"),
    ("https://news.example.com/a", "City council votes to approve the new bridge after months of debate over what it will cost - Example News", "City council votes to approve the new bridge after months", "City council votes to approve"),
):
    got = tabs.called(address, title)
    check(f"on the screen: {title[:50] or address or 'nothing'}", got[0] == shown, got[0])
    check(f"out loud: {title[:50] or address or 'nothing'}", got[1] == aloud, got[1])
for address, title in (("https://secure.chase.com/web/auth/dashboard", "Checking ...4417 $2,310.22 - Chase"), ("https://client.schwab.com/app/accounts/summary", "Account Summary $12,400.10 | Charles Schwab"), ("https://digital.fidelity.com/ftgw/digital/portfolio/summary", "Portfolio Summary Z12345678")):
    got = tabs.called(address, title)
    check(f"a bank's tab is only ever the bank's name: {address}", not re.search(r"\d", " ".join(got)) and got[0], got)

# ---------------------------------------------------------------- the list

ROW = [(CHART + "?symbol=IONQ", "IONQ 34.00 \u25b2 +6.08% Unnamed"), ("https://some.example.com/orbit", "ORBIT"), ("https://www.youtube.com/watch?v=x", "How to Fix a Slice: 3 Drills - YouTube"), ("https://www.linkedin.com/feed/", "(6) Feed | LinkedIn"),
    ("https://mail.google.com/mail/u/0/#inbox", "Inbox (15,689) - someone@example.com - Gmail"), ("https://github.com/someone/project", "someone/project: Talk to your Mac"), ("https://www.youtube.com/watch?v=y", "Putting Basics - YouTube"), ("https://www.example-office.com/", "The Example People | Workplace Solutions")]


def some(row=ROW, current=8, window="11", more=()):
    """Safari's tabs, the way safari.read_tabs gives them. more: the ones in another window."""
    return [{"window": window, "index": str(n), "current": n == current, "address": address, "title": title} for n, (address, title) in enumerate(row, 1)] + [{"window": "22", "index": str(n), "current": False, "address": address, "title": title} for n, (address, title) in enumerate(more, 1)]


shown, aloud = tabs.listed(some())
check("numbered, with where you are", shown.splitlines()[:8] == ["1. IonQ chart, up 6.08%", "2. ORBIT", "3. How to Fix a Slice: 3 Drills (YouTube)", "4. LinkedIn", "5. Gmail", "6. someone/project (GitHub)", "7. Putting Basics (YouTube)", "8. The Example People (you're here)"], shown)
check("and what to say next", "\u201cgo to 4\u201d" in shown.splitlines()[-1] and "\u201cclose 3 and 5\u201d" in shown.splitlines()[-1], shown.splitlines()[-1])
check("read out the way you'd say it", aloud == "8 tabs. You're on The Example People, and the others are your IonQ chart, ORBIT, How to Fix a Slice on YouTube, LinkedIn, Gmail, project on GitHub and Putting Basics on YouTube.", aloud)
check("no address, no email", "@" not in shown + aloud and "http" not in shown + aloud, shown)
shown, aloud = tabs.listed(some(ROW[:1], 1))
check("just the one", aloud == "Just the one: your IonQ chart." and shown.splitlines()[0] == "1. IonQ chart, up 6.08% (you're here)", (shown, aloud))
shown, aloud = tabs.listed(some(ROW[3:5], 1))
check("two", aloud == "2 tabs. You're on LinkedIn, and the other one's Gmail.", aloud)
shown, aloud = tabs.listed(some([ROW[4], ROW[4], ROW[4], ROW[3]], 4))
check("three of the same", aloud == "4 tabs. You're on LinkedIn, and the others are 3 Gmail tabs.", aloud)
shown, aloud = tabs.listed(some([ROW[4], ROW[4], ROW[4], ROW[3]], 1))
check("on one of the three", aloud == "4 tabs. You're on Gmail, and the others are 2 more Gmail tabs and LinkedIn.", aloud)
shown, aloud = tabs.listed(some([ROW[0], ROW[0], ("", ""), ("", ""), ROW[3]], 5))
check("two charts and two blank ones", aloud == "5 tabs. You're on LinkedIn, and the others are 2 IonQ charts and 2 empty tabs.", aloud)
shown, aloud = tabs.listed(some(ROW[:3], 2, more=(ROW[4], ROW[3])))
check("another window", shown.splitlines()[:6] == ["1. IonQ chart, up 6.08%", "2. ORBIT (you're here)", "3. How to Fix a Slice: 3 Drills (YouTube)", "In your other window:", "4. Gmail", "5. LinkedIn"], shown)
check("another window, out loud", aloud == "5 tabs. You're on ORBIT, and the others are your IonQ chart and How to Fix a Slice on YouTube. Your other window has Gmail and LinkedIn.", aloud)
two = some(ROW[:3], 2, more=(ROW[4], ROW[3]))
two[4]["current"] = True  # every window has one in front, and only one window is yours right now
shown, aloud = tabs.listed(tabs.mine(two))
check("you're only in one window", shown.count("(you're here)") == 1 and "2. ORBIT (you're here)" in shown and "Your other window has Gmail and LinkedIn." in aloud, shown)
many = [("https://site%d.example.com/a" % n, f"Page number {n} of a long list of pages") for n in range(1, 31)]
shown, aloud = tabs.listed(some(many, 25))
check("thirty of them still fit", len(shown) <= 800 and "25. " in shown and "(you're here)" in shown, (len(shown), shown[-200:]))
check("and she doesn't read them all", len(aloud.split()) < 90 and aloud.startswith("30 tabs") and "more" in aloud, aloud)
check("how many", [tabs.how_many(some()), tabs.how_many(some(ROW[:1], 1)), tabs.how_many(some(ROW[:3], 2, more=ROW[3:5]))] == ["8 tabs.", "Just the one.", "5 tabs, in 2 windows."], [tabs.how_many(some()), tabs.how_many(some(ROW[:1], 1)), tabs.how_many(some(ROW[:3], 2, more=ROW[3:5]))])

# ---------------------------------------------------------------- asking for it, and whether she reads it out

for said, how in {"What tabs do I have open?": "list", "Open up my tabs": "list", "Open up my tags.": "list", "Show me my tabs": "list", "Read me my tabs": "list", "List my tabs": "list", "What's open in Safari?": "list", "What do I have open in Safari?": "list", "Show me what's open in Safari": "list", "What are my tabs?": "list", "What all tabs do I have open?": "list", "Which pages are open?": "list", "Pull up my list of tabs": "list", "Show me a list of my tabs": "list", "Run through my tabs": "list", "Go through my open tabs": "list", "What's open in my browser?": "list", "Which websites do I have open?": "list", "What sites do I have open?": "list", "What websites are open right now?": "list", "Show every tab": "list", "Show all tabs": "list", "Tab list": "list", "List tabs": "list", "My tabs": "list", "Show tabs": "list",
        "Tell me every tab I've got open": "list", "Could you list out my tabs?": "list", "Remind me what tabs I have open": "list", "How many browser tabs do I have going?": "count", "How many tabs do I have running?": "count", "Total number of tabs": "count", "What's in my tabs?": "list", "Read off my tabs": "list", "Name my tabs": "list", "Show me what tabs are open": "list", "Can I see my tabs?": "list", "View my tabs": "list", "Show the tab list": "list", "Bring up the tab list": "list", "Show me everything I have open in Safari": "list",
        "Count my tabs": "count", "How many tabs is that?": "count",
        "How many tabs do I have open?": "count", "How many tabs are open?": "count", "How many tabs do I have?": "count", "How many tabs have I got open right now?": "count"}.items():
    controls.FRONT.update(app=SAFARI, page="https://www.example-office.com/", title="")
    check(f"{said}", commands.parse(said) == ("tab", (how, [], None)), commands.parse(said))
for said in ("What do I have open?", "How many tabs should I keep open?", "What are tabs?", "How do I open a tab?", "List the tabs in this spreadsheet", "What's open on Sunday?", "How many tabs of Advil can I take?", "Open a new tab", "Close all my tabs", "Why are my tabs so slow?", "Do my tabs use a lot of memory?", "Pin my tabs", "Save my tabs", "How do I see my tabs on my phone?", "What tabs should I close?"):
    check(f"not a list of tabs: {said}", which_way(said) not in ("list", "count"), commands.parse(said))
for said, wanted in {"What tabs do I have open?": True, "Which tabs are open": True, "Read me my tabs": True, "Tell me what tabs I have open": True, "Run through my tabs": True, "Go through my open tabs": True, "Which websites do I have open?": True, "Show tabs": False, "Hey, what tabs do I have open": True, "Open up my tabs": False, "Show me my tabs": False, "Pull up my tabs": False, "Let me see my tabs": False}.items():
    check(f"{'read out' if wanted else 'only shown'}: {said}", bool(tabs.out_loud(said)) == wanted)


class Mac:
    """What the Mac would show and say."""

    shown, said = [], []


tabs.print = lambda *words: None  # the list goes to the screen, and here that's only in the way
hud.show = lambda words, seconds=3.0, lines=False: Mac.shown.append(words) or True
hud.tell = lambda words, seconds=None: Mac.shown.append(words) or True
mac.speak = lambda words, shown="": Mac.said.append(words) or Mac.shown.append(shown or words) or True
NOW = {"tabs": some(), "went": [], "closed": []}
safari.read_tabs = lambda quietly=False: NOW["tabs"]
safari.go_to = lambda tab, address="": NOW["went"].append(tab["address"]) or True
safari.close_these = lambda gone, quiet=False: NOW["closed"].append([tab["address"] for tab in gone]) or NOW.update(tabs=[tab for tab in NOW["tabs"] if tab not in gone]) or True
safari.tell = lambda words, seconds=None: Mac.shown.append(words)


def start(app=SAFARI, row=None):
    NOW.update(tabs=row or some(), went=[], closed=[])
    Mac.shown.clear(), Mac.said.clear(), hud.SAID.clear(), following.forget(), onward.ABOUT.clear(), tabs.LISTED.clear(), aware.NOW.clear()
    commands.LAST.update({"symbol": None, "site": None, "query": None})
    controls.FRONT.update(app=app, page="https://www.example-office.com/" if app == SAFARI else "", title="", name="")


def say(text):
    """Says it, and does it, the way voice.py would."""
    action = commands.parse(text)
    if action and action[0] in ("tab", "close tabs"):
        aware.NOW["said"] = following.MADE.get(text) or text
        worked = safari.DOES[action[0]](action[1])
        if worked:
            following.did(text, action)
    return action


start()
say("What tabs do I have open?")
check("she reads it out and shows the list", len(Mac.said) == 1 and Mac.said[0].startswith("8 tabs. You're on The Example People") and Mac.shown[-1].startswith("1. IonQ chart"), (Mac.said, Mac.shown))
start()
say("Open up my tabs")
check("asked to see them, she only shows them", not Mac.said and Mac.shown[-1].startswith("1. IonQ chart") and list(hud.SAID)[-1:] == Mac.shown[-1:], (Mac.said, Mac.shown))
say("Read them to me")
check("then read out", len(Mac.said) == 1 and Mac.said[0].startswith("8 tabs. You're on The Example People"), Mac.said)
start()
say("How many tabs do I have open?")
check("how many is one number", Mac.said == ["8 tabs."], Mac.said)
say("What are they?")
check("and then which", len(Mac.said) == 2 and Mac.said[1].startswith("8 tabs. You're on The Example People"), Mac.said)

# ---------------------------------------------------------------- the next thing you say

ADDRESS = [address for address, _ in ROW]
for said, number in {"four": 4, "Four.": 4, "4": 4, "number four": 4, "Number 4": 4, "the fourth one": 4, "The fourth": 4, "go to the fourth one": 4, "Go to number 4": 4, "Go to 4": 4, "Go to four": 4, "open number 4": 4, "open the fourth one": 4, "switch to 4": 4, "take me to number four": 4, "tab 4": 4, "Go to tab four": 4, "let's go to four": 4, "Okay, four": 4, "for": 4, "to": 2, "Two": 2, "the second one": 2, "the first one": 1, "one": 1, "pull up the first one": 1, "show me number 3": 3, "Go to the last one": 8, "the last one": 8, "seven": 7, "number seven please": 7,
        "the LinkedIn one": 4, "LinkedIn": 4, "Go to LinkedIn": 4, "go to the LinkedIn one": 4, "open the Gmail one": 5, "Take me to the GitHub one": 6, "the chart": 1, "the IonQ one": 1, "Go to the IonQ chart": 1, "go to my chart": 1, "Orbit": 2, "the orbit one": 2, "switch to ORBIT": 2, "the one about putting": 7, "the putting one": 7, "the slice one": 3, "the one on GitHub": 6, "Go to my email": 5, "Let me see number six": 6, "hit number 5": 5, "go ahead and open 6": 6, "click on the third one": 3, "choose number 2": 2, "I want the fourth one": 4, "give me number 5": 5, "the YouTube one about putting": 7, "the first YouTube one": 3, "the second YouTube one": 7, "go to the last YouTube one": 7, "the bottom one": 8, "the top one": 1, "the one at the top": 1, "go to the bottom one": 8, "the one at the bottom": 8, "sixth": 6}.items():
    start()
    say("What tabs do I have open?")
    say(said)
    check(f"after the list: {said}", NOW["went"][-1:] == [ADDRESS[number - 1]] and not NOW["closed"], NOW["went"])
for said, numbers in {"close the third one": (3,), "Close number 3": (3,), "close three": (3,), "close 3": (3,), "close 3 and 4": (3, 4), "Close three and four": (3, 4), "close numbers 3 and 4": (3, 4), "Close tabs 3 and 4": (3, 4), "close 3, 4 and 5": (3, 4, 5), "close 1, 3, and 7": (1, 3, 7), "close 3 through 5": (3, 4, 5), "close three to five": (3, 4, 5), "close the last two": (7, 8), "close the first two": (1, 2), "close the first one": (1,), "get rid of number 3": (3,), "close the third and the fourth": (3, 4), "close the LinkedIn one": (4,), "close LinkedIn and Gmail": (4, 5), "close the LinkedIn and Gmail ones": (4, 5), "Close both YouTube ones": (3, 7), "close the YouTube ones": (3, 7), "Close all the YouTube ones": (3, 7), "close the slice one": (3,), "Close everything except 4 and 8": (1, 2, 3, 5, 6, 7), "close all of them except this one": (1, 2, 3, 4, 5, 6, 7), "close all but the last one": (1, 2, 3, 4, 5, 6, 7), "close the ones on YouTube": (3, 7), "close everything after 5": (6, 7, 8), "close all of them before 3": (1, 2), "only keep Gmail": (1, 2, 3, 4, 6, 7, 8), "just keep 1, 4 and 5": (2, 3, 6, 7, 8), "close the one about putting": (7,), "keep 1 and 2 and close the rest": (3, 4, 5, 6, 7, 8), "Keep LinkedIn, close everything else": (1, 2, 3, 5, 6, 7, 8), "just keep the first one and close the others": (2, 3, 4, 5, 6, 7, 8), "close the second YouTube one": (7,), "close the bottom two": (7, 8), "close the top one": (1,)}.items():
    start()
    say("What tabs do I have open?")
    say(said)
    check(f"closing after the list: {said}", [sorted(ADDRESS.index(address) + 1 for address in gone) for gone in NOW["closed"]] == [list(numbers)], [[ADDRESS.index(address) + 1 for address in gone] for gone in NOW["closed"]])
for said, wanted in {"which one is LinkedIn?": "LinkedIn is number 4.", "Which one's Gmail?": "Gmail is number 5.", "what number is GitHub": "Project on GitHub is number 6.", "where's Gmail?": "Gmail is number 5.", "Which ones are YouTube?": "Numbers 3 and 7.", "what's number 3?": "Number 3 is How to Fix a Slice: 3 Drills, on YouTube.", "what was the fifth one?": "Number 5 is Gmail.", "read number 7": "Number 7 is Putting Basics, on YouTube.", "What's the last one": "Number 8 is The Example People."}.items():
    start()
    say("What tabs do I have open?")
    say(said)
    check(f"asking about the list: {said}", Mac.said[-1] == wanted and not NOW["went"] and not NOW["closed"], Mac.said[-1])
start()
say("What tabs do I have open?"), say("close 3"), say("close 4 and 7")
check("the numbers stay the ones on the list", NOW["closed"] == [[ADDRESS[2]], [ADDRESS[3], ADDRESS[6]]], NOW["closed"])
say("go to 5")
check("and go on counting", NOW["went"][-1:] == [ADDRESS[4]], NOW["went"])
say("go to 3")
check("one that's closed is gone", NOW["went"][-1:] == [ADDRESS[4]] and "closed" in Mac.shown[-1], Mac.shown[-1])
start()
say("What tabs do I have open?"), say("12")
check("there's no twelfth", not NOW["went"] and "8" in Mac.shown[-1], Mac.shown[-1])
start()
say("What tabs do I have open?"), say("the YouTube one")
check("two of those: which?", not NOW["went"] and "3. How to Fix a Slice" in Mac.shown[-1] and "7. Putting Basics" in Mac.shown[-1] and "LinkedIn" not in Mac.shown[-1], Mac.shown[-1])
say("seven")
check("and then the number", NOW["went"] == [ADDRESS[6]], NOW["went"])
start()
say("What tabs do I have open?"), say("close the YouTube one")
check("two of those, so she doesn't guess which to close", not NOW["closed"] and "3. How to Fix a Slice" in Mac.shown[-1], (NOW["closed"], Mac.shown[-1]))
start(row=some(ROW[:3], 2, more=(ROW[4], ROW[3])))
say("What tabs do I have open?"), say("five")
check("one in the other window", NOW["went"] == [ROW[3][0]], NOW["went"])
two = some(ROW[:3], 2, more=(ROW[4], ROW[3]))
two[4]["current"] = True
start(row=two)
say("What tabs do I have open?"), say("close all of them except this one")
check("all but the one you're on, with two windows", [sorted(address for address in gone) for gone in NOW["closed"]] == [sorted(address for address, _ in (ROW[0], ROW[2], ROW[3], ROW[4]))], NOW["closed"])
start()
say("What tabs do I have open?"), say("go to 4"), say("now the second one")
check("one after the other", NOW["went"] == [ADDRESS[3], ADDRESS[1]], NOW["went"])

# it's only about the list right after the list, and only when it's plainly about it
for said in ("four", "number four", "the LinkedIn one", "close 3 and 4", "the chart", "close the last two"):
    start()
    check(f"with no list up: {said}", which_way(said) != "listed", commands.parse(said))
    start()
    say("What tabs do I have open?")
    following.did("Open Spotify", ("app", "Spotify"))
    check(f"after something else: {said}", which_way(said) != "listed", commands.parse(said))
for said in ("Pull up Nvidia", "Pull up a chart of Tesla", "Open Spotify", "Search YouTube for golf tips", "What's the weather?", "Go to Amazon", "Turn it down", "Set a timer for four minutes", "Four times five", "What's 4 plus 4?", "Two eggs", "Go to sleep", "Close Safari", "Close the window", "Next tab", "Close this tab", "Go back", "Remind me at four to call mom", "Play the first video", "Go to YouTube and play the first one", "Thanks", "Never mind", "I have four of them", "The first thing I need is a plan", "Go to LinkedIn and search for analysts", "Text mom", "Go for it", "To be honest I don't know", "Shut up", "For now", "Yes, for now", "HOW LONG WILL IT TAKE?", "Visa", "Pick one", "The 25th", "Close up", "Close it out", "Slow down", "What's up?"):
    start()
    alone = commands.parse(said)
    say("What tabs do I have open?")
    check(f"not about the list: {said}", commands.parse(said) == alone or said in ("Next tab", "Go back"), (commands.parse(said), alone))
start(CLAUDE)
say("What tabs do I have open?")
check("with Claude in front, the number right after is still about the list", commands.parse("four") == ("tab", ("listed", [4], None)), commands.parse("four"))
check("but not a sentence for Claude", not commands.parse("Four of these are wrong, can you fix them?"), commands.parse("Four of these are wrong, can you fix them?"))

# ---------------------------------------------------------------- what she says when she switches, and what she calls a page that says its own name

start()
say("What tabs do I have open?"), say("four")
check("she says its short name", Mac.shown[-1] == "Switched to LinkedIn", Mac.shown[-1])
start()
say("Go to the GitHub tab")
check("without a list too", Mac.shown[-1] == "Switched to someone/project (GitHub)", Mac.shown[-1])
for address, title, shown in (("https://en.wikipedia.org/wiki/Main_Page", "Wikipedia, the free encyclopedia", "Wikipedia"), ("https://www.instagram.com/", "Instagram", "Instagram"), ("https://www.cnbc.com/world/", "CNBC: Stock Markets, Business News, Financials, Earnings", "CNBC"), ("https://music.youtube.com/", "YouTube Music", "YouTube Music")):
    check(f"a front page is only its name: {title}", tabs.called(address, title)[0] == shown, tabs.called(address, title))

# ---------------------------------------------------------------- which one has sound

TUBE = 3
for said, wanted in {**dict.fromkeys(("Which tab is playing music?", "Which tab is playing?", "What tab is that sound coming from?", "Which tab is that music coming from?", "Where's that sound coming from?", "Where is that music coming from?", "What's making that noise?", "What's making all that noise?", "What's playing that music?", "Which tab is making noise?", "Which one of my tabs is playing audio?", "What tab has sound?",
        "Which of these tabs is making that racket?", "Something's playing in one of my tabs, which one is it?", "I hear something playing, what tab is it?", "I hear music, which tab is it?", "Which tab has the video playing?", "Which tab is making that sound?", "Which tab's playing?", "What page is that noise coming from?", "What tab is making that awful noise?", "There's a video playing somewhere, find it", "Find where that music is coming from", "Which one of these is playing sound?", "What's that music coming from?", "Which tab is the video in?", "Where's the music playing?", "Why is there music playing?", "Who's playing music?", "Why do I hear music?", "Which of my tabs is making noise?", "Can you tell which tab is playing?"), ("tab", ("which plays", [], None))),
        **dict.fromkeys(("Go to the tab that's playing", "Go to the tab that's playing music", "Take me to the tab making noise", "Switch to the one that's playing", "Take me to whatever's playing", "Go to the tab with the sound", "Switch to the tab that's making noise", "Show me the tab that's playing", "Find the tab that's playing music", "Bring up the tab with the music", "Go to the tab with the video playing"), ("tab", ("to sound", [], None))),
        "Can you mute this one tab?": ("tab", ("mute", [], "this")), "Mute just this tab": ("tab", ("mute", [], "this")), "Mute only this tab": ("tab", ("mute", [], "this")), "Turn the volume off on this tab": ("tab", ("mute", [], "this")), "Mute tab 3": ("tab", ("mute", [3], "number")), "Mute the third tab": ("tab", ("mute", [3], "number")), "Mute the first tab": ("tab", ("mute", [1], "number")), "Unmute tab number two": ("tab", ("unmute", [2], "number")),
        "Find the tab that's making noise and mute it": ("tab", ("mute", [], "playing")), "Find the tab that's playing and close it": ("close tabs", ("playing", 0)), "Mute whatever's playing": ("volume", ("mute", True)), "Mute whatever is making that noise": ("volume", ("mute", True)), "Close all the tabs that are playing": ("close tabs", ("playing", 9)),
        "Mute this tab": ("tab", ("mute", [], "this")), "Mute that tab": ("tab", ("mute", [], "that")), "Mute the tab": ("tab", ("mute", [], "that")), "Silence that tab": ("tab", ("mute", [], "that")), "Make the YouTube tab be quiet": ("tab", ("mute", ["youtube.com"], "named")), "Take the sound off this tab": ("tab", ("mute", [], "this")), "Give that tab its sound back": ("tab", ("unmute", [], "that")), "Unmute the YouTube one": ("tab", ("unmute", ["youtube.com"], "named")), "Mute all of them except this one": ("tab", ("mute", [], "others")), "Hush that tab": ("tab", ("mute", [], "that")), "Turn off that tab's sound": ("tab", ("mute", [], "that")), "Turn that tab's sound off": ("tab", ("mute", [], "that")), "Turn off the YouTube tab's sound": ("tab", ("mute", ["youtube.com"], "named")), "Shut that tab up": ("tab", ("mute", [], "that")), "Make that tab quiet": ("tab", ("mute", [], "that")), "Turn off the sound on that tab": ("tab", ("mute", [], "that")), "Turn the sound off on this tab": ("tab", ("mute", [], "this")), "Kill the sound on that tab": ("tab", ("mute", [], "that")),
        "Mute the tab that's playing": ("tab", ("mute", [], "playing")), "Mute the tab that's making noise": ("tab", ("mute", [], "playing")), "Mute whatever tab is playing": ("tab", ("mute", [], "playing")), "Mute the tab with the music": ("tab", ("mute", [], "playing")), "Mute the YouTube tab": ("tab", ("mute", ["youtube.com"], "named")), "Turn the sound off on the YouTube tab": ("tab", ("mute", ["youtube.com"], "named")), "Can you mute the YouTube tab please": ("tab", ("mute", ["youtube.com"], "named")),
        **dict.fromkeys(("Mute all the other tabs", "Mute the other tabs", "Mute every other tab", "Mute everything but this tab", "Mute the rest of my tabs"), ("tab", ("mute", [], "others"))), **dict.fromkeys(("Mute all my tabs", "Mute all the tabs", "Mute every tab", "Mute my tabs"), ("tab", ("mute", [], "all"))),
        "Unmute that tab": ("tab", ("unmute", [], "that")), "Unmute this tab": ("tab", ("unmute", [], "this")), "Unmute the tab": ("tab", ("unmute", [], "that")), "Unmute the YouTube tab": ("tab", ("unmute", ["youtube.com"], "named")), "Turn the sound back on on that tab": ("tab", ("unmute", [], "that")), "Turn the sound back on for the YouTube tab": ("tab", ("unmute", ["youtube.com"], "named")), "Unmute all my tabs": ("tab", ("unmute", [], "all")),
        **dict.fromkeys(("Close the tab that's playing", "Close the tab that's making noise", "Close whatever's making that noise", "Close whichever tab is playing music", "Close the tab with the music", "Kill the tab that's playing"), ("close tabs", ("playing", 0)))}.items():
    start()
    check(f"{said}", commands.parse(said) == wanted, commands.parse(said))
for said, wanted in {"Mute": ("volume", ("mute", True)), "Unmute": ("volume", ("mute", False)), "Mute it": ("volume", ("mute", True)), "Mute my Mac": ("volume", ("mute", True)), "What's playing?": ("playing", None), "What song is this?": ("playing", None), "Pause whatever's playing": ("media", "pause"), "Close this tab": ("close", ("", 1, "current"))}.items():
    start()
    check(f"still the same: {said}", commands.parse(said) == wanted, commands.parse(said))
for said in ("Which team is playing tonight?", "Which movie is playing?", "Where's the music festival?", "What's making the market drop?", "Which station is playing Christmas music?", "Go to the one with the best reviews", "Close the deal", "What's making everyone sell?", "Where is that sound from in the movie Jaws?", "Mute the group chat", "Which stock is making noise today?", "Show me what's playing", "Find what's playing near me"):
    start()
    check(f"not about a tab's sound: {said}", which_way(said) not in ("which plays", "to sound", "mute", "unmute", "playing"), commands.parse(said))
start(CLAUDE)
check("with Claude in front too", commands.parse("Which tab is playing?") == ("tab", ("which plays", [], None)) and commands.parse("Mute that tab") == ("tab", ("mute", [], "that")), commands.parse("Mute that tab"))
for first, then, wanted in (("Which tab is playing?", "Go to it", ("tab", ("to sound", [], None))), ("Which tab is playing?", "Take me there", ("tab", ("to sound", [], None))), ("Which tab is playing?", "Mute it", ("tab", ("mute", [], "playing"))), ("Which tab is playing?", "Mute that", ("tab", ("mute", [], "playing"))), ("Which tab is playing?", "Close it", ("close tabs", ("playing", 0))), ("Which tab is playing?", "Okay, close that one", ("close tabs", ("playing", 0))),
        ("Mute that tab", "Unmute it", ("tab", ("unmute", [], "that"))), ("Mute the YouTube tab", "Unmute", ("tab", ("unmute", ["youtube.com"], "named"))), ("Mute that tab", "Turn it back on", ("tab", ("unmute", [], "that"))), ("Unmute that tab", "Mute it again", ("tab", ("mute", [], "that")))):
    start()
    following.did(first, commands.parse(first))
    check(f"{first} ... {then}", commands.parse(then) == wanted, commands.parse(then))

for said in ("Do it", "Let's do it", "I'll take it", "I want that one", "Thanks", "Give me that recipe"):
    start()
    following.did("Which tab is playing?", ("tab", ("which plays", [], None)))
    check(f"after which tab is playing, not going there: {said}", which_way(said) != "to sound", commands.parse(said))

# "tabs" comes out as "tags" or "taps"
for heard, meant in {"What tags do I have open?": "What tabs do I have open?", "What taps do I have open?": "What tabs do I have open?", "How many tags do I have open?": "How many tabs do I have open?", "Show me my tags": "Show me my tabs", "Open up my taps.": "Open up my tabs.", "Close all my tags": "Close all my tabs", "Close this tag": "Close this tab", "Close the tag.": "Close this tab.", "Close the YouTube tag": "Close the YouTube tab", "Go to the next tag": "Go to the next tab", "Next tag": "Next tab", "Hey Shannon, next tag please": "Hey Shannon, next tab please", "Which tag is playing?": "Which tab is playing?", "Mute that tag": "Mute that tab", "Mute the tap": "Mute the tab", "Open a new tag": "Open a new tab", "Reopen that tag": "Reopen that tab", "Go back to the Gmail tag": "Go back to the Gmail tab", "Switch to the third tap": "Switch to the third tab", "What tag is that sound coming from?": "What tab is that sound coming from?"}.items():
    start()
    check(f"misheard: {heard}", commands.fix_words(heard) == meant, commands.fix_words(heard))
for said in ("What's the price tag on that?", "Search for name tags", "Close the div tag", "Add a tag to this", "Show me the dog tag", "How do I close a body tag?", "Turn off the tap", "Tap to pay", "What tags should I use on Instagram?", "Look up luggage tags", "Play tag", "Put a sale tag on it", "Open the price tag", "What's on tap?"):
    start()
    check(f"those are tags: {said}", commands.fix_words(said) == said, commands.fix_words(said))
start(CLAUDE)
check("said to Claude, it's left alone", commands.fix_words("Close the header tag") == "Close the header tag" and commands.fix_words("Mute that tag") == "Mute that tag", commands.fix_words("Close the header tag"))
start()
controls.FRONT.update(page="https://github.com/someone/project")
check("GitHub has tags of its own", commands.fix_words("Go to the latest tag") == "Go to the latest tag", commands.fix_words("Go to the latest tag"))

# ---------------------------------------------------------------- is one of those open?

for said in ("Do I have any YouTube tabs open?", "Do I have a YouTube tab open?", "Is there a YouTube tab open?", "Do I have any tabs of YouTube open?", "Is YouTube open in a tab?", "Have I got YouTube open?"):
    start()
    check(f"{said}", (commands.parse(said) or ("",))[0] == "aware" and commands.parse(said)[1][0] == "open", commands.parse(said))

# a list she showed you, and some of those are closed since
CHARTS = [{"window": "1", "index": str(n), "current": n == 1, "address": f"https://www.tradingview.com/chart/?symbol={symbol}", "title": title} for n, (symbol, title) in enumerate((("TVC%3AGOLD", "GOLD 3,576.480 \u25b2 +1.46% Unnamed"), ("AAPL", "AAPL 250.00 \u25bc \u22120.78% Unnamed"), ("MSFT", "MSFT 457.31 \u25bc \u22121.05% Unnamed")), 1)]
start(row=[dict(tab) for tab in CHARTS])
say("What tabs do I have open")
check("gold is the metal, and not a company called Gold.com", "1. Gold chart, up 1.46%" in Mac.shown[-1] if isinstance(Mac.shown[-1], str) else "Gold chart, up 1.46%" in str(Mac.shown[-1]), Mac.shown[-1])
NOW["tabs"] = NOW["tabs"][:1]  # you closed the other two
say("Go to my TradingView tab")
check("closed since: there's only one it could be", NOW["went"] == [CHARTS[0]["address"]] and "Which one?" not in str(Mac.shown[-1]), (NOW["went"], Mac.shown[-1:]))
start(row=[dict(tab) for tab in CHARTS])
say("What tabs do I have open")
NOW["tabs"] = NOW["tabs"][:2]
say("Go to my TradingView tab")
check("closed since: and it isn't offered", "Which one?" in str(Mac.shown[-1]) and "Microsoft" not in str(Mac.shown[-1]), Mac.shown[-1:])
for text, wanted in {"Go to 9": ("tab", ("number", 9)), "Switch to 3": ("tab", ("number", 3))}.items():
    start()
    got = commands.parse(text)
    check(f"{text}: the tab with that number", got == commands.parse(re.sub("to ", "to tab ", text)) and got and got[0] == "tab", got)
controls.FRONT.update(page="https://www.tradingview.com/chart/?symbol=NASDAQ%3AIONQ", title="IONQ 34.00 \u25b2 +6.08% Unnamed")
got = commands.parse("Go to 5")
check("but on a chart, it's the five minute", bool(got and got[0] == "url" and "interval=5" in got[1]), got)

# "make them both the hourly": the two charts that are up, and not two more tabs
chart = lambda symbol, frame="": f"https://www.tradingview.com/chart/?symbol={symbol}" + (f"&interval={frame}" if frame else "")
up = [{"window": "1", "index": str(n), "current": n == 3, "address": address, "title": "A tab"} for n, address in enumerate(("https://mail.google.com/", "https://www.tradingview.com/chart/AbC/?symbol=TSLA", "https://www.tradingview.com/chart/AbC/?symbol=AAPL"), 1)]
went, opened, real = [], [], (safari.go_to, safari.open_page)
safari.go_to, safari.open_page = (lambda tab, address="": went.append((tab["index"], address)) or True), (lambda page, new_tab=False: opened.append(page) or True)
for before, pages, in_place, name in (
    ([chart("TSLA"), chart("AAPL")], [chart("TSLA", 60), chart("AAPL", 60)], True, "the same two on another time frame"), ([], [chart("TSLA", 60), chart("AAPL", 60)], False, "but not when she hasn't just pulled them up"),
    ([chart("TSLA"), chart("AAPL")], [chart("TSLA", 60), chart("MSFT", 60)], False, "one of them is new"), ([chart("TSLA")], [chart("TSLA", 1), chart("TSLA", 5)], False, "one stock on two time frames"), ([chart("TSLA"), chart("AAPL")], ["https://www.cnn.com", "https://www.espn.com"], False, "other pages"),
):
    start(row=[dict(tab) for tab in up])
    went.clear(), opened.clear()
    commands.OPENED[:] = [(time.time() - 60, page) for page in before] + [(time.time(), page) for page in pages]
    safari.open_pages(pages)
    check(f"both of them: {name}", went == ([("2", pages[0]), ("3", pages[1])] if in_place else []) and opened == ([] if in_place else pages), (went, opened))
safari.go_to, safari.open_page = real
commands.OPENED.clear()

print(f"{checked} checks on your tabs, {wrong} wrong")
sys.exit(bool(wrong))
