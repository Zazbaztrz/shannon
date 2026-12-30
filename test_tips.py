"""Checks tips.py: "What can I say here?" for the app or site in front. Every example has to work in the place it's shown for. Run: python3 test_tips.py"""

import re
import sys

import commands
import controls
import tips

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Spotify", "Safari", "Notes", "Mail", "Messages", "Reminders", "Calendar", "Photos", "Preview", "iMovie", "Zoom")}
checked = wrong = 0
SAFARI, NEWS = "com.apple.Safari", "https://www.cnbc.com/2026/12/29/markets.html"


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


def go_to(app, page="", title="", name=""):
    commands.DID.clear(), commands.OPENED.clear(), commands.LAST.clear()
    controls.FRONT.update(app=app, page=page, title=title, name=name)
    if page:
        commands.remember(("url", page))
        commands.DID.clear()


def understood(said):
    return commands.parse(commands.fix_words(said))


# asking for it
go_to(SAFARI, NEWS)
for said in ("What can I say here?", "what can I do here", "Shannon, what can I say here", "what can you do here", "what else can I say here?", "What can I say on this page?", "what can I do on this site", "what can I say in this app", "what works here", "what do I say here", "give me some ideas for this app", "what are some things I can say here", "what commands work here",
             "What can you do on this website?", "So what can I say here", "Hey Shannon what can you do in this app"):
    check(said, understood(said) == ("help", "here"), understood(said))
for said, place in {"What can I say in Excel?": "Excel", "what can I do on YouTube": "YouTube", "What can you do in Gmail?": "Gmail", "what can I say on TradingView": "TradingView", "Shannon, what can you do in Zoom": "Zoom", "what can I say in the Finder": "Finder", "What can I say on Amazon": "a store", "what can you do with Spotify": "Spotify",
                    "what can I say in VS Code": "VS Code", "What else can I do in Google Docs?": "Google Docs", "what can I say on a chart": "TradingView", "What can I do in Google Maps": "Google Maps", "What can I say on LinkedIn?": "LinkedIn", "what can you do on GitHub": "GitHub", "What can I say on Forex Factory?": "Forex Factory"}.items():
    check(said, understood(said) == ("help", place), understood(said))
for said in ("What can I do in Denver this weekend?", "What can you do about the noise?", "What can I say to my boss?", "what can I do in Savannah", "What can I say in my speech", "what can I do with leftover rice", "what can I make with chicken", "What can I do on a rainy day?"):
    got = understood(said)
    check(f"{said}  (not about Shannon)", not got or got[0] != "help", got)
check("what can you do", understood("what can you do") == ("help", None), understood("what can you do"))
go_to("com.anthropic.claudefordesktop")
check("What can I say here?, typed to Claude, is for Claude", understood("What can I say here?") is None, understood("What can I say here?"))
check("What can you do in Excel?, said to Claude, is for Claude", understood("What can you do in Excel?") is None, understood("What can you do in Excel?"))
check("with her name, it's for her", understood("Shannon, what can I say here?") == ("help", "here"), understood("Shannon, what can I say here?"))

# where you are
for (app, page), name in {
    (SAFARI, "https://www.youtube.com/watch?v=abc"): "a YouTube video", (SAFARI, "https://www.youtube.com/results?search_query=golf"): "YouTube", (SAFARI, "https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21"): "TradingView", (SAFARI, "https://mail.google.com/mail/u/0/#inbox"): "Gmail", ("com.spotify.client", ""): "Spotify", (SAFARI, "https://open.spotify.com/collection/tracks"): "Spotify",
    ("com.microsoft.Excel", ""): "Excel", (SAFARI, "https://docs.google.com/spreadsheets/d/1/edit"): "Google Sheets", (SAFARI, "https://docs.google.com/document/d/1/edit"): "Google Docs", ("com.apple.finder", ""): "Finder", ("us.zoom.xos", ""): "Zoom", (SAFARI, "https://www.google.com/maps/dir/?api=1&destination=Torrey Pines"): "Google Maps",
    (SAFARI, "https://www.amazon.com/s?k=golf+gloves"): "a store", (SAFARI, "https://www.walmart.com/search?q=milk"): "a store", (SAFARI, "https://www.google.com/search?q=pinehurst"): "Google", (SAFARI, NEWS): "a page", ("com.google.Chrome", "https://www.reddit.com/r/golf"): "Reddit", ("com.google.Chrome", "https://www.golfwrx.com/"): "a page", (SAFARI, ""): "a page", ("com.apple.Notes", ""): "Notes",
    ("com.anthropic.claudefordesktop", ""): "Claude", ("com.apple.iMovie", ""): "an app", ("", ""): "an app", (SAFARI, "https://www.netflix.com/watch/81"): "a video", (SAFARI, "https://www.linkedin.com/feed/"): "LinkedIn", (SAFARI, "https://github.com/octocat/hello-world"): "GitHub", (SAFARI, "https://www.forexfactory.com/calendar?day=today"): "Forex Factory", (SAFARI, "https://finance.yahoo.com/quote/NVDA/"): "Yahoo Finance", (SAFARI, "https://www.reddit.com/r/golf/"): "Reddit", (SAFARI, "https://www.quizlet.com/practice"): "a page", ("com.apple.MobileSMS", ""): "Messages",
}.items():
    check(f"{app} {page}", tips.place(app, page) == name, tips.place(app, page))

# every example works where it's shown, and does something there rather than just searching for the words
IN = {"a YouTube video": (SAFARI, "https://www.youtube.com/watch?v=abc"), "YouTube": (SAFARI, "https://www.youtube.com/results?search_query=putting+tips"), "TradingView": (SAFARI, "https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21"), "Gmail": (SAFARI, "https://mail.google.com/mail/u/0/#inbox"), "Spotify": ("com.spotify.client", ""), "Google Maps": (SAFARI, "https://www.google.com/maps/dir/?api=1&destination=Catalina+Island"),
      "a place on the map": (SAFARI, "https://www.google.com/maps/place/Second+Cup/@39.7,-89.6,17z/data=!19sChIJ2abc"), "a list of places": (SAFARI, "https://www.google.com/maps/search/coffee+shops/@39.7,-89.6,12z"),
      "something in a store": (SAFARI, "https://www.amazon.com/Odyssey-Putter/dp/B0DHSYMYKR/ref=sr_1_4"), "a recipe": (SAFARI, "https://www.allrecipes.com/recipe/23600/worlds-best-lasagna/"),
      "a store": (SAFARI, "https://www.amazon.com/s?k=golf+gloves"), "Google": (SAFARI, "https://www.google.com/search?q=pinehurst"), "a page": (SAFARI, NEWS), "a video": (SAFARI, "https://www.netflix.com/watch/81"), "Google Slides": (SAFARI, "https://docs.google.com/presentation/d/1/edit"), "Google Sheets": (SAFARI, "https://docs.google.com/spreadsheets/d/1/edit"),
      "LinkedIn": (SAFARI, "https://www.linkedin.com/feed/"), "GitHub": (SAFARI, "https://github.com/octocat/hello-world"), "Forex Factory": (SAFARI, "https://www.forexfactory.com/calendar"), "Yahoo Finance": (SAFARI, "https://finance.yahoo.com/quote/NVDA/"), "Reddit": (SAFARI, "https://www.reddit.com/r/golf/"),
      "Google Docs": (SAFARI, "https://docs.google.com/document/d/1/edit"), "Google Calendar": (SAFARI, "https://calendar.google.com/calendar/u/0/r/week"), "Google Meet": (SAFARI, "https://meet.google.com/abc-defg-hij"), "Keynote": ("com.apple.iWork.Keynote", ""), "PowerPoint": ("com.microsoft.Powerpoint", ""), "Excel": ("com.microsoft.Excel", ""), "Numbers": ("com.apple.iWork.Numbers", ""),
      "Word": ("com.microsoft.Word", ""), "Pages": ("com.apple.iWork.Pages", ""), "Finder": ("com.apple.finder", ""), "Calendar": ("com.apple.iCal", ""), "Photos": ("com.apple.Photos", ""), "Preview": ("com.apple.Preview", ""), "Notes": ("com.apple.Notes", ""), "Mail": ("com.apple.mail", ""), "VS Code": ("com.microsoft.VSCode", ""), "Zoom": ("us.zoom.xos", ""),
      "Messages": ("com.apple.MobileSMS", ""), "Reminders": ("com.apple.reminders", ""), "Claude": ("com.anthropic.claudefordesktop", ""), "an app": ("com.apple.iMovie", "")}
check("there's a list for every place, and a place for every list", set(IN) == set(tips.EXAMPLES), set(IN) ^ set(tips.EXAMPLES))
for name, examples in tips.EXAMPLES.items():
    app, page = IN[name]
    check(f"{name}: the place is known", tips.place(app, page) == name, tips.place(app, page))
    check(f"{name}: between 5 and 24 examples, none of them twice", 5 <= len(examples) <= 24 and len(set(examples)) == len(examples), len(examples))
    for said in examples:
        go_to(app, page, "MNQ1! 22,014.25 \u25b2 +0.4%" if name == "TradingView" else "Amazon.com: Odyssey DFX Putter : Sports" if name == "something in a store" else "")
        got = understood(said)
        if said in tips.FOR_CLAUDE:
            check(f"{name}: {said}  (goes to Claude)", got is None, got)
            continue
        only_words = got and got[0] == "url" and str(got[1]) == "https://www.google.com/search?q=" + re.sub(r"\W+", "+", said.strip(" ?"))
        check(f"{name}: {said}", bool(got) and got[0] not in ("refuse", "leave it") and not only_words, got)

# what's shown: short enough to read at a glance, and more of it when you ask again
go_to(SAFARI, "https://www.youtube.com/watch?v=abc")
tips.SHOWN.clear()
first = tips.message("here")
lines = first.split("\n")
check("it says where you are", lines[0] == "With a video up, you can say:", lines[0])
go_to(SAFARI, "https://www.youtube.com/results?search_query=putting")
check("and on the rest of YouTube", tips.message("here").startswith("On YouTube, you can say"), tips.message("here")[:60])
go_to(SAFARI, "https://www.youtube.com/watch?v=abc")
check("a title and at most 8 lines, short enough for the message window", 6 <= len(lines) <= 9 and len(first) <= 780 and all(len(line) <= 70 for line in lines[1:]), first)
second = tips.message("here")
check("asked again, it shows the others", second != first and second.split("\n")[1] not in lines, second)
for _ in range(6):
    tips.message("here")
check("and it starts over after the last one", len({tips.message("here") for _ in range(8)}) <= 4, "")
check("asked about another app, it says that one", tips.message("Excel").startswith("In Excel, you can say"), tips.message("Excel")[:80])
go_to("com.apple.iMovie", name="iMovie")
tips.SHOWN.clear()
own = tips.message("here", ["New Movie", "Share", "Select All", "Enter Full Screen", "Quit iMovie", "Delete Event", "Hide Others", "Sign Out"])
check("in an app without a list, it names the app and some of its own menu commands", own.startswith("In iMovie, you can say") and "\u201cnew movie\u201d" in own.lower(), own)
check("and never one that deletes, quits or signs out", not re.search(r"delete|quit|sign out|hide others", own, re.I), own)
check("its menus can be empty", tips.message("here", []).startswith("In iMovie, you can say"), tips.message("here", []))
go_to("", "")
check("it works when it can't tell where you are", "you can say" in tips.message("here"), tips.message("here"))

# "what else?" right after goes on with the list
tips.SHOWN.clear()
go_to(SAFARI, NEWS)
check("what else, with nothing shown, isn't this", (understood("What else?") or ("",))[0] != "help", understood("What else?"))
tips.message("Excel")
for said in ("What else?", "More", "Show me more", "And what else can I say?", "Any more ideas?", "Give me a few more"):
    check(f"{said}  (right after)", understood(said) == ("help", "Excel"), understood(said))
tips.SHOWN["Excel"] = (tips.SHOWN["Excel"][0] - 200, 7)
check("what else, a few minutes later, isn't this", (understood("What else?") or ("",))[0] != "help", understood("What else?"))

# and it really gets shown
import buttons  # noqa: E402
import hud  # noqa: E402
import mac  # noqa: E402

shown = []
hud.show = lambda words, seconds=3.0, lines=False: shown.append((words, seconds, lines)) or True
check("showing a list", mac.show_help("Excel") and shown[-1][0].startswith("In Excel, you can say") and shown[-1][1] >= 15 and shown[-1][2], shown[-1:])
buttons.program, buttons.menus = lambda pid, name="": pid, lambda app, deep=False: [buttons.Item("File", "New Movie", None), buttons.Item("File", "Delete Movie", None)]
go_to("com.apple.iMovie", name="iMovie")
controls.FRONT["pid"] = "501"
tips.SHOWN.clear()
check("with the app's own menus", mac.show_help("here") and "\u201cnew movie\u201d" in shown[-1][0] and "elete" not in shown[-1][0], shown[-1:])
buttons.menus = lambda app, deep=False: 1 / 0
check("or without, when they can't be read", mac.show_help("here") and shown[-1][0].startswith("In iMovie"), shown[-1:])

print(f"{checked} checks on what you can say here, {wrong} wrong")
sys.exit(1 if wrong else 0)
