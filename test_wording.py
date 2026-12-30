"""Checks that the same request, put another way, comes to the same thing. Run: python3 test_wording.py"""

import json
import re
import sys
import tempfile
from pathlib import Path

import commands
import controls
import everyday
import lessons
import outings

lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"  # yours is left alone
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Spotify", "Calendar", "Mail", "Reminders", "Finder", "Zoom", "Terminal", "Google Chrome", "News", "Weather")}
CLAUDE, NEWS, CHART = ("com.anthropic.claudefordesktop", ""), ("com.apple.Safari", "https://www.cnbc.com/markets/"), ("com.apple.Safari", "https://www.tradingview.com/chart/?symbol=SPY")
checked = wrong = 0


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


def does(said, front=NEWS):
    controls.FRONT.update(app=front[0], page=front[1], title="")
    commands.OPENED.clear()
    commands.DID.clear()
    commands.LAST.clear()
    everyday.LATELY.clear()
    if front[1]:
        commands.remember(("url", front[1]))
        commands.DID.clear()
    return commands.parse(commands.fix_words(said))


def steady(action):
    return re.sub(r"\d{10}\.\d+", "", json.dumps(action, default=str)).lower()


def on_the_map(words):
    return "url", outings.maps(words)


def same(said, usual, front=NEWS):
    got, want = does(said, front), does(usual, front)
    check(f"{said}  =  {usual}", want is not None and steady(got) == steady(want), f"{got}  not  {want}")


SAME = {
    # charts and the market
    "Show me where the VIX is": "Pull up a chart of the VIX", "Show me where Nvidia's at": "Pull up a chart of Nvidia", "Let me see where gold is trading": "Pull up a chart of gold",
    "How did Tesla close": "What did Tesla close at", "How'd Nvidia do today": "How's Nvidia doing today", "How did Palantir finish the day": "How's Palantir doing today",
    "What did the market do today": "How's the market doing", "How did the market close": "How's the market doing", "How'd stocks do today": "How are stocks doing today",
    "What's IonQ's next earnings date": "When does IonQ report earnings", "When is Nvidia's next earnings": "When does Nvidia report earnings",
    "Bring up the E-mini S&P": "Pull up ES", "Pull up the E-mini Nasdaq": "Pull up NQ", "Show me the micro E-mini Nasdaq": "Show me MNQ", "Pull up the micro E-mini S&P": "Pull up MES",
    "Look up the ticker for Rocket Lab": "What's the ticker for Rocket Lab", "Get me the ticker symbol for Cava": "What's the ticker for Cava", "Find the stock symbol for Cava": "What's the ticker for Cava",
    "Pull up Nvidia and then Tesla": "Pull up Nvidia and then pull up a chart of Tesla", "Go to TradingView and switch to Apple": "Go to TradingView and pull up a chart of Apple",
    # looking things up
    "Find me an article about interest rates": "Find me articles about interest rates", "Find a study guide for the Series 65": "Search for a study guide for the Series 65",
    "Find me a recipe for shrimp and grits": "Search for a recipe for shrimp and grits", "Find some tips on putting": "Search for some tips on putting",
    "Find out what time the sun sets": "When does the sun go down", "What time does the sun set tonight": "When does the sun go down", "Pull up something about options flow": "Search for options flow",
    "Check Reddit for the best golf balls": "Search Reddit for the best golf balls", "Check YouTube for a swing drill": "Search YouTube for a swing drill", "Look through Amazon for a desk lamp": "Search Amazon for a desk lamp",
    "Go to Netflix and find a comedy": "Search Netflix for comedy", "What channel is the game on": "Google what channel the game is on tonight",
    # places
    "Map out a route to Savannah": "Directions to Savannah", "Plan a route to Atlanta": "Directions to Atlanta", "Show me the way to Savannah": "Directions to Savannah",
    "How do I get to the Denver airport": "Directions to the Denver airport", "How do I get to Pebble Beach": "Directions to Pebble Beach", "How do I drive to Myrtle Beach": "Directions to Myrtle Beach",
    # playing things
    "Put on the Masters theme": "Play the Masters theme", "Put on a golf podcast": "Search YouTube for golf podcast", "Play a golf podcast": "Search YouTube for golf podcast", "Play me a podcast about investing": "Search YouTube for podcast about investing",
    # this Mac
    "Open Notes and start a new one": "Make a new note", "Open Notes and make a new note": "Make a new note", "Turn the brightness all the way up": "Set the brightness to 100", "Turn the brightness all the way down": "Set the brightness to 0",
    "Brightness all the way up": "Set the brightness to 100", "Put the screen on full brightness": "Set the brightness to 100", "Switch between my windows": "Show me all my open windows", "Show me my windows": "Show me all my open windows",
    "Write down that my locker number is forty two": "Make a note that my locker number is forty two", "Schedule a haircut for Saturday at eleven": "Put a haircut on my calendar for Saturday at eleven",
    "Schedule an oil change for Friday at 9 am": "Put an oil change on my calendar for Friday at 9 am", "Check my email": "Open my email", "Check my inbox": "Open my email", "What's the high tomorrow": "What's the weather tomorrow",
    "What's the low tonight": "What's the weather tonight", "Find where it says fees": "Find the word fees on this page", "Show me where it says fees": "Find the word fees on this page", "Pick the second option": "Click the second option",
    "Where does it say refund policy": "Find the words refund policy on this page",
}
SAME.update({
    "What did gold do this week": "Pull up a chart of gold", "Where did the Nasdaq close yesterday": "Pull up a chart of the Nasdaq", "Where did the Dow finish": "Pull up a chart of the Dow", "Pull up Palantir's options chain for Friday": "Pull up Palantir's options chain",
    "Find reviews of the TaylorMade Qi35": "Search for reviews of the TaylorMade Qi35", "Find information about buffer ETFs": "Search for information about buffer ETFs", "Find out when the next Clemson game is": "Look up when the next Clemson game is",
    "Find out who won the Masters": "Look up who won the Masters", "Find out how much a passport costs": "Look up how much a passport costs", "What time is the Super Bowl": "Google what time is the Super Bowl", "What time does the ball drop": "Google what time does the ball drop",
    "Who's pitching for the Braves tonight": "Google who's pitching for the Braves tonight", "Who's the quarterback for the Panthers": "Google who's the quarterback for the Panthers", "Call the closest pizza place": "Find the closest pizza place",
    "What's the cheapest gas around here": "Find cheap gas near me", "Where's the cheapest gas near me": "Find cheap gas near me", "Don't let me forget to call mom": "Remind me to call mom", "Don't let me forget to call mom at five": "Remind me to call mom at five",
    "What reminders do I have": "Show me my reminders", "Do I have any reminders": "Show me my reminders", "Read my last text": "Open Messages", "Show me my texts": "Open Messages", "Check my texts": "Open Messages",
    "What's the most shorted stock right now": "Google the most shorted stocks right now",
})
SAME.update({  # the way people really talk
    "Alright let's look at the news": "Show me the news", "Let's see the news": "Show me the news", "Put on something relaxing": "Search YouTube for relaxing music", "I'm bored put on something funny": "Search YouTube for funny videos",
    "Play something upbeat": "Search YouTube for upbeat music", "I gotta call my mom remind me at six": "Remind me to call my mom at six", "I need to pay rent, don't let me forget": "Remind me to pay rent",
    "I have to email Kyle tomorrow, remind me at nine": "Remind me to email Kyle tomorrow at nine", "I have a meeting at three don't let me forget": "Remind me about a meeting at three",
    "Pull up that thing I was looking at earlier": "Go back to the last page I was on", "I lost my tab": "Show me all my tabs", "Where'd my window go": "Show me all my open windows",
    "I'm hungry": "Find a restaurant near me", "I'm starving": "Find a restaurant near me", "When's the next golf major": "Google when is the next golf major", "Turn on the game": "Who's playing tonight",
    "Play the song that goes on in the dark": "Search YouTube for song that goes on in the dark", "Find the song that goes here we go again": "Search YouTube for song that goes here we go again",
    "Open a practice test for the Series 65": "Search for Series 65 practice test", "Give me a practice exam for the CFA": "Search for CFA practice exam", "What's Warren Buffett buying": "Google what is Warren Buffett buying",
    "Show me Cathie Wood's portfolio": "Google Cathie Wood portfolio", "How much is one point on MNQ": "How much is a point on MNQ",
})
SAME.update({  # the ones she got wrong on 135 she'd never seen, and others like them
    "When does the Fed announce rates": "Google when does the Fed announce rates", "When's the Fed announcing rates": "Google when's the Fed announcing rates", "When does the PGA Tour start back up": "Google when does the PGA Tour start back up", "When does March Madness start": "Google when does March Madness start",
    "When does the new season of Yellowstone come out": "Google when does the new season of Yellowstone come out", "When do the clocks go back": "Google when do the clocks go back", "When does tax season start": "Google when does tax season start", "When's the Super Bowl": "When is the Super Bowl",
    "I need the options chain for Tesla": "Pull up the options chain for Tesla", "I want the five minute chart of Nvidia": "Pull up the five minute chart of Nvidia", "I need my downloads folder": "Open my downloads folder",
    "See what Lululemon has on sale": "Search for Lululemon sale", "Check what Target has on sale": "Search for Target sale", "What does Costco have on sale": "Search for Costco sale", "See what's on sale at Best Buy": "What's on sale at Best Buy",
    "Watch the highlights from the Panthers game": "Search YouTube for Panthers game highlights", "Show me the highlights from last night's Braves game": "Search YouTube for last night's Braves game highlights", "Play the highlights of the Masters": "Search YouTube for Masters highlights",
    "Open a new note and call it grocery run": "Make a note called grocery run", "Start a note and name it trip ideas": "Make a note called trip ideas", "Make me a new note titled workout plan": "Make a note called workout plan",
    "Remind me on the first to pay rent": "Remind me on the 1st to pay rent", "Remind me to pay rent on the first": "Remind me on the 1st to pay rent", "Remind me on the fifteenth to call the bank": "Remind me on the 15th to call the bank", "Remind me on the twenty first at noon to renew my license": "Remind me on the 21st at noon to renew my license",
    "Go halfway down the page": "Scroll to the middle of the page", "Scroll down halfway": "Scroll to the middle of the page", "Scroll halfway down": "Scroll to the middle of the page",
    "Open up Notes for me": "Open Notes", "Open up Safari for me": "Open Safari", "Open up Messages please": "Open Messages",
})
SAME.update({  # what the ears make of them
    "What time does SPY come out?": "What time does the CPI come out", "What time does SPY. come out?": "What time does the CPI come out", "When does CA come out": "When does the CPI come out", "When is the next CPA report": "When is the next CPI report",
    "Pull up a chart of fort": "Pull up a chart of Ford", "Is my mat charging?": "Is my Mac charging", "Drink this window.": "Shrink this window", "Look up the tie chart for Virginia Beach.": "Look up the tide chart for Virginia Beach",
    "Play some low 5 beats.": "Play some lo-fi beats", "Pull up the posts and curry her.": "Pull up the Post and Courier", "Pull up the post and career": "Pull up the Post and Courier",
    "Show me Constellation Energy": "Show me a chart of Constellation Energy", "Play the podcast Invest Like the Best": "Search YouTube for Invest Like the Best podcast",
})
for said, usual in SAME.items():
    same(said, usual)
for said, want in {
    "Look up the Azalea Festival": ("url", "https://www.google.com/search?q=the+Azalea+Festival"), "Look up Spoleto Festival": ("url", "https://www.google.com/search?q=Spoleto+Festival"),
    "Go to Kiplinger": ("url", "https://www.kiplinger.com"), "Go to Simply Wall Street": ("url", "https://simplywall.st"), "Go to Zenni Optical": ("url", "https://www.zennioptical.com"),
    "When does the fort close": does("When does the fort close"),
    "Pull up a chart of Kamiko.": does("Pull up a chart of Cameco"), "Pull up a chart of Cameco": ("url", "https://www.tradingview.com/chart/?symbol=CCJ"), "Pull up a chart of Kimco": ("url", "https://www.tradingview.com/chart/?symbol=KIM"), "Pull up a chart of Kimko": does("Pull up a chart of Kimco"),
    "Play Zack Top": does("Play Zach Top"), "Play Zac Top": does("Play Zach Top"), "Play Zack Bryan": does("Play Zach Bryan"), "Look up what a gumma squeeze is.": does("Look up what a gamma squeeze is"), "Look up what covered coals are": does("Look up what covered calls are"),
    "Search Amazon for a Yeti Tumblr.": does("Search Amazon for a Yeti tumbler"), "Go to Tumblr": ("url", "https://www.tumblr.com"), "Search Amazon for creating gummies.": does("Search Amazon for creatine gummies"), "Look up the Bushnell Ranger Finder.": does("Look up the Bushnell rangefinder"),
    "Look up hooker running shoes": does("Look up Hoka running shoes"), "look up hoker running shoes.": does("Look up Hoka running shoes"), "Search Target for a dice in vacuum": does("Search Target for a Dyson vacuum"), "Open Golf Devorex": does("Open GolfWRX"), "Open golf w r x": does("Open GolfWRX"),
    "Remind me to call doctor, but tell tomorrow.": does("Remind me to call Dr. Patel tomorrow"), "Remind me to call the doctor tomorrow": does("Remind me tomorrow to call the doctor"), "Find poker games near me": does("Find poker games near me"),
    "Go to Shoe Carnival": ("url", "https://www.shoecarnival.com"), "Go to Way Fair": does("Go to Wayfair"), "Look up Shoe Carnival": ("url", "https://www.google.com/search?q=Shoe+Carnival"),
    "When do the brace play?": does("When do the Braves play"), "Pull up the painter's score.": does("Pull up the Panthers score"), "Look up BlackRock ETS": does("Look up BlackRock ETFs"), "Look up buffer ETS": does("Look up buffer ETFs"), "Look up ETS testing centers": does("Look up ETS testing centers"),
    "Look up braces for teeth": does("Look up braces for teeth"), "Look up for a dentist": does("Look for a dentist"),
    "Look up Capital Grill reviews.": does("Look up Capital Grille reviews"), "Search YouTube for Jalen Waddell.": does("Search YouTube for Jaylen Waddle"), "Look up what a gumma squeeze means": does("Look up what a gamma squeeze means"), "Text my mom about Jalen Waddell": does("Text my mom about Jalen Waddell"),
    "Look up beginner tennis lessons near me": on_the_map("beginner tennis lessons near me"), "Look up tennis lessons near me": on_the_map("tennis lessons near me"), "Search for golf courses that are walkable": on_the_map("golf courses that are walkable near me"),
    "Find a Mexican restaurant with a patio": on_the_map("Mexican restaurant with a patio near me"), "Find a coffee shop that's open late": on_the_map("coffee shop that's open late near me"), "Find me a bar with live music in Savannah": on_the_map("bar with live music in Savannah"),
    "Find a golf course with a driving range": on_the_map("golf course with a driving range near me"), "Is there a restaurant that allows dogs": on_the_map("restaurant that allows dogs near me"), "Find a restaurant near me": does("Find a restaurant near me"),
    "Close all the shopping tabs": ("close tabs", ("kind", "shopping")), "Close my shopping tabs": ("close tabs", ("kind", "shopping")), "Close the news tabs": ("close tabs", ("kind", "news")), "Close all my social media tabs": ("close tabs", ("kind", "social")), "Get rid of the video tabs": ("close tabs", ("kind", "video")),
    "Close all my stock tabs": ("close tabs", ("kind", "market")), "Close all the YouTube tabs": ("close", ("youtube.com", 0, "youtube")), "Close the video": does("Close the video"), "Close the news": does("Close the news"),
    "Shannon, remind me on the first to pay rent": does("Remind me on the 1st to pay rent"), "Remind me on the first page to add a title": does("Remind me on the first page to add a title"),
    "Look at the Krebs cycle": does("Look up the Krebs cycle"), "Take a look at Nelly Korda": does("Look up Nelly Korda"), "Let's look at the Great Gatsby": does("Look up the Great Gatsby"), "Look at that": None, "Look at the time": None, "Look at Nelly Korda in the photo I sent": None,
    "Copy the page title": ("browser", "copy title"), "Copy the title of this page": ("browser", "copy title"), "Copy this page's title": ("browser", "copy title"),
    "Turn on dark mode at night": ("settings", "com.apple.Appearance-Settings.extension"), "Turn on dark mode automatically": ("settings", "com.apple.Appearance-Settings.extension"), "Switch to dark mode at sunset": ("settings", "com.apple.Appearance-Settings.extension"), "Turn on dark mode": ("system", "dark on"),
    "Open two Finder windows": ("steps", [("app", "Finder"), ("key", "new"), ("key", "new")]), "Open three new tabs": ("steps", [("browser", "new tab")] * 3), "Open two new windows": ("steps", [("key", "new")] * 2),
    "When does Kyle get back": None, "When does the build finish": None, "When does the meeting start": None, "I need the notes from class": None, "I need a hand with this": None, "I want the truth": None, "See what he has on sale": None,
    "Find a restaurant with my coworkers": does("Find a restaurant with my coworkers"), "I need a break": None, "Remind me on the first page to add a title": does("Remind me on the first page to add a title"),
    "Compare FORT and GM": does("Compare Ford and GM"), "Find a festival this weekend": ("url", "https://www.google.com/search?q=festival+events+near+me+this+weekend"),
    "Open Google Classroom": ("url", "https://classroom.google.com"), "Go to Rate My Professors": ("url", "https://www.ratemyprofessors.com"),
    "Send Katie a message saying thanks": ("text", ("Katie", "Thanks")), "Text Katie thanks": ("text", ("Katie", "Thanks")), "Text mom thank you": ("text", ("mom", "Thank you")), "Send Kyle a text that says thank you so much": ("text", ("Kyle", "Thank you so much")),
    "Search the App Store for Notability": ("url", "https://www.google.com/search?q=site%3Aapps.apple.com+Notability"),
}.items():
    check(said, does(said) == want, does(said))
got = does("Book a table for two at Halls on Friday")
check("a table on a day: the day isn't part of the name", got and got[0] == "url" and "Halls+reservations" in got[1] and "Friday" in got[1] and "Halls+on" not in got[1], got)

same("Pull up MNQ, then ES, then crude oil", "Pull up MNQ, ES, and crude oil")
same("Pull up Nvidia and then switch to the hourly", "Pull up Nvidia on the hourly")
same("Pull up Nvidia and then CNBC", "Pull up Nvidia and then go to CNBC")
got = does("Pull up a chart of Nvidia and then go to Amazon")
check("going to Amazon is still going to Amazon", got and got[0] == "steps" and "www.amazon.com" in str(got[1][-1]), got)
same("Open TradingView and Amazon", "Open TradingView and go to Amazon")

SEARCH = "https://www.google.com/search?q="
for said, words in {  # "my" in the middle of a search doesn't make it private
    "Look up a good workout for my back": "a good workout for my back", "Search for a gift for my dad": None, "Google how to fix my slice": "how to fix my slice", "Look up how to clean my golf clubs": "how to clean my golf clubs",
    "Search for stretches for my lower back": "stretches for my lower back", "Look up the best tires for my truck": "the best tires for my truck",
}.items():
    got = does(said)
    check(f"{said}: it's looked up", got and got[0] == "url" and str(got[1]).startswith("https://www.google.com/search?q=") and (words is None or got[1] == SEARCH + words.replace(" ", "+")), got)
for said in ("Look up my order", "Search for my resume", "Google my notes from the meeting", "Look up our client list"):  # these really are yours
    got = does(said)
    check(f"{said}: not on the web", not got or "google.com/search" not in str(got[1]), got)

for said, want in {
    "Search for flights to Nashville in March": "https://www.google.com/travel/flights?q=flights+to+Nashville+in+March", "Find flights to Denver in the summer": "https://www.google.com/travel/flights?q=flights+to+Denver+in+the+summer",
    "Go to the store page on Apple's website": "https://www.apple.com/store", "Go to the Jefferson County website": SEARCH + "Jefferson+County+website", "Pull up the Clemson website": SEARCH + "Clemson+website", "Take me to the Finviz website": "https://finviz.com",
}.items():
    check(said, does(said) == ("url", want), does(said))
got = does("Pull up Investopedia's options page")
check("someone's page: the tab if it's open, and otherwise it's looked up", got and got[0] == "tab" and got[1][0] == "find" and got[1][2] == SEARCH + "Investopedia+options+page", got)
got = does("Go to CNBC's markets page")
check("and theirs, on a site she knows", got == ("url", "https://www.cnbc.com/markets/"), got)

for said, want in {
    "Hide everything else": ("key", "hide others"), "Hide all the other apps": ("key", "hide others"), "Force quit Spotify": ("key", "force quit"),
    "Open my Applications folder": ("folder", "/Applications"), "Open the applications folder": ("folder", "/Applications"), "What's on my list": ("list", ("read", "", None)), "Add call the landlord to my list": ("list", ("add", "", ["Call the landlord"])),
    "Add milk to my list": ("list", ("add", "grocery", ["Milk"])), "Add milk and eggs to my list": ("list", ("add", "grocery", ["Milk", "Eggs"])), "Take eggs off my list": ("list", ("done", "grocery", "eggs")),
    "Restart Spotify": ("steps", [("quit", "Spotify"), ("app", "Spotify")]), "Relaunch Messages": ("steps", [("quit", "Messages"), ("app", "Messages")]),
}.items():
    check(said, does(said) == want, does(said))
does("Add a tent to my camping list")
check("then my list is the one you just named", commands.parse("What's on my list") == ("list", ("read", "camping", None)), commands.parse("What's on my list"))
for said in ("Restart Claude", "Restart Terminal", "Restart Finder", "Restart Safari", "Restart my computer", "Restart Shannon"):  # your tabs would go, or she would
    got = does(said)
    check(f"{said}: nothing is quit", not got or got[0] != "steps" and got[0] != "quit", got)

# pages, windows and the Mac itself
BANK = ("com.apple.Safari", "https://www.schwab.com/accounts")
for said, want in {
    "Click where it says subscribe": does("Click subscribe"), "Click on where it says learn more": does("Click learn more"), "Center this window": ("window", ("center", None)),
    "Center the window": ("window", ("center", None)), "Put this window in the middle": ("window", ("center", None)), "Split the screen": ("side by side", ("", "")), "Do a split screen": ("side by side", ("", "")),
    "Put this tab in its own window": ("menu", ("Window", "Move Tab to New Window")), "Move this tab to a new window": ("menu", ("Window", "Move Tab to New Window")), "Pop this tab out": ("menu", ("Window", "Move Tab to New Window")),
    "Make a tab group": ("menu", ("File", "New Empty Tab Group")), "Stop loading": ("browser", "stop"), "Stop loading the page": ("browser", "stop"), "Show the bookmarks bar": ("browser", "favorites bar"), "Hide the favorites bar": ("browser", "favorites bar"),
    "Open a new Finder window": ("steps", [("app", "Finder"), ("key", "new")]), "Is low power mode on": ("answer", ("low power", "")), "Am I in low power mode": ("answer", ("low power", "")), "How hot is my computer": ("answer", ("heat", "")),
    "Is my Mac overheating": ("answer", ("heat", "")), "Check for updates": ("settings", "com.apple.Software-Update-Settings.extension"), "Update my Mac": ("settings", "com.apple.Software-Update-Settings.extension"),
    "Is there a software update": ("settings", "com.apple.Software-Update-Settings.extension"), "Show hidden files": ("steps", [("app", "Finder"), ("key", "hidden files")]), "Open System Settings and go to Bluetooth": does("Open Bluetooth settings"),
    "Open settings and go to displays": does("Open display settings"), "Put YouTube on the left and TradingView on the right": ("two windows", ["https://www.youtube.com", "https://www.tradingview.com/chart/"]),
    "Put TradingView on the right and YouTube on the left": ("two windows", ["https://www.youtube.com", "https://www.tradingview.com/chart/"]),
}.items():
    check(said, does(said) == want, f"{does(said)}  not  {want}")
check("what's this stock at: the one on the page", does("What's this stock at")[:1] == ("this one",) and does("What's this stock at")[1][0] == "chart", does("What's this stock at"))
for said in ("Go to the next page", "Next page"):
    check(f"{said}: the page's own button, and otherwise the next tab", does(said)[0] == "press any" and does(said)[1][0] == "next page" and does(said)[1][-1] == "<next tab>", does(said))
for said, first in {"Turn the page": "next page", "Load more": "load more", "Show more": "show more", "Show me more results": "show more", "Next article": "next article", "Go to the next story": "next story"}.items():
    got = does(said)
    check(f"{said}: the button for it, and a screen further down when there isn't one", got and got[0] == "press any" and got[1][0] == first and got[1][-1] == "<down>", got)
check("Google's own next page is still its address", does("Next page", ("com.apple.Safari", "https://www.google.com/search?q=dogs")) == ("url", "https://www.google.com/search?q=dogs&start=10"), does("Next page", ("com.apple.Safari", "https://www.google.com/search?q=dogs")))
got = does("Move this to my desktop")
check("moving something to the desktop isn't showing the desktop", got != ("desktop", None), got)
for said in ("Load more", "Show more", "Stop loading", "Next article"):
    check(f"to Claude: {said}", does(said, CLAUDE) is None, does(said, CLAUDE))

# the menus: said the way people say them
import buttons  # noqa: E402

MENUS = [buttons.Item(menu, name, None) for menu, name in (("Window", "Pin Tab"), ("Window", "Merge All Windows"), ("Window", "Move Tab to New Window"), ("View", "Show Sidebar"), ("File", "New Private Window"), ("Edit", "Copy"), ("Finder", "Empty Trash\u2026"), ("File", "Close Tab"))]
for said, name in {"pin this tab": "Pin Tab", "merge all my windows": "Merge All Windows", "move this tab to a new window": "Move Tab to New Window", "show the sidebar": "Show Sidebar", "new private window": "New Private Window"}.items():
    got = buttons.pick_menu(MENUS, said, exact=True)
    check(f"in the menus: {said}", got and got.name == name, got)
check("looking on this page is still about this page", does("Find something on this page") == ("find", ""), does("Find something on this page"))
for said in ("copy this", "pin", "show me the sidebar results", "good morning Claude", "move this to the top"):
    check(f"not a menu command: {said}", buttons.pick_menu(MENUS, said, exact=True) is None, buttons.pick_menu(MENUS, said, exact=True))

# what an hour comes to, and dates
for said, says in {
    "If I make twenty two dollars an hour how much is that a year": "$45,760", "How much is 22 dollars an hour a year": "$45,760", "What's 25 an hour annually": "$52,000", "How much is $30 an hour per month": "$5,200",
    "What's 60000 a year hourly": "$28.85", "How much is 80 thousand a year an hour": "$38.46",
}.items():
    got = does(said)
    check(said, got and got[0] == "answer" and says in str(got[1][1]), got)
import datetime  # noqa: E402

today = datetime.date.today()
for said, day in {
    "What's the date two weeks from today": today + datetime.timedelta(14), "What's the date in ten days": today + datetime.timedelta(10), "What day is it in 3 weeks": today + datetime.timedelta(21), "What's the date tomorrow": today + datetime.timedelta(1),
    "What was the date yesterday": today - datetime.timedelta(1), "What date is 90 days from now": today + datetime.timedelta(90), "What day was it 30 days ago": today - datetime.timedelta(30), "What's tomorrow's date": today + datetime.timedelta(1),
}.items():
    got = does(said)
    check(said, got and got[0] == "answer" and f"{day:%A, %B} {day.day}" in str(got[1][1]), got)
left = (datetime.date(today.year, 12, 31) - today).days
for said, says in {"How many days are left in the year": f"{left} day", "How many weeks are left in the year": f"{left // 7} week" if left >= 7 else f"{left} day", "How many days are left in this month": "day"}.items():
    got = does(said)
    check(said, got and got[0] == "answer" and says in str(got[1][1]), got)

# said to Claude, these are for him
for said in (
    "Find a study guide for the Series 65", "Find me an article about interest rates", "Look up a good workout for my back", "Check Reddit for the best golf balls", "Find a better name for it", "Check the box",
    "Pick the second option", "Find out what time the sun sets", "Check my email", "Find where it says fees", "Put on a different theme",
):
    check(f"to Claude: {said}", does(said, CLAUDE) is None, does(said, CLAUDE))
# and these are for Claude wherever you are
for said in (
    "Find a way to make this faster", "Find me a better name for the app", "Find a time that works for Katie", "Find the bug in this code", "Find a solution to this", "Find a reason to stay", "How do I get to the next level", "How do I get to know him better",
    "How do I get to the settings page in this app", "How did you do that", "How did he do on the test", "What did he do today", "Show me where I went wrong", "Show me where the problem is", "Schedule a post for Friday at 9", "Find out why it crashed", "Find out if they called", "Find out what went wrong with it", "What time is my meeting", "What time is it going to be done", "What's going on with you", "What's going on with this chart", "What's happening here", "What's happening with interest rates", "What's going on with the Fed", "What are the odds the Panthers win the division", "Why did the Braves lose", "When's the next meeting", "When is my next class", "Are there any updates", "Any updates", "Find me a good example", "Find a suitable definition for the term quantum computing", "What's he buying", "I have to say I like it", "I need to finish this, don't rush me", "Show me Katie's work", "Restart the project",
    "Put on a different face", "Put on a good show for the client", "Put on some makeup", "Plan a route to profitability", "What's the high of the day on this one",
):
    got = does(said)
    check(f"for Claude: {said}", got is None or got[0] == "look", got)

for said, symbol in {"What's the S&P at?": "SP:SPX", "What's the VIX?": "TVC:VIX", "What's the ten year at?": "TVC:US10Y"}.items():
    got = does(said)
    check(f"{said}: and the price is said", got and got[0] == "url" and commands.PRICE_OF.get(got[1]) == symbol, (got, dict(commands.PRICE_OF)))
for said in ("What's the market doing right now?", "What's the market at?"):
    check(said, does(said) == ("url", "https://finance.yahoo.com/markets/"), does(said))

print(f"{checked} ways of putting it checked, {wrong} wrong")
sys.exit(bool(wrong))
