"""Several things said in one breath, and each of them done. Run: python3 test_at_once.py"""

import re
import sys
from datetime import datetime, timedelta

import commands
import controls
import following
import onward
import tabs

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Spotify", "Safari", "Notes", "Mail", "Messages", "Reminders", "Calendar", "Finder", "Preview", "Photos", "Terminal", "Claude")}
WEB = "com.apple.Safari"
PLACES = {  # what's in front: (app, page, title)
    "chart": (WEB, "https://www.tradingview.com/chart/AbC/?symbol=NASDAQ%3AIONQ", "IONQ 34.00 \u25b2 +6.08% Unnamed"), "page": (WEB, "https://www.cnbc.com/2026/12/30/stocks.html", "Stocks rise"), "video": (WEB, "https://www.youtube.com/watch?v=abc", "How to Fix a Slice - YouTube"),
    "gmail": (WEB, "https://mail.google.com/mail/u/0/#inbox", "Inbox (3) - Gmail"), "google": (WEB, "https://www.google.com/search?q=golf+courses+near+me", "golf courses near me - Google Search"), "amazon": (WEB, "https://www.amazon.com/s?k=golf+balls", "Amazon.com : golf balls"),
    "spots": (WEB, "https://www.google.com/maps/search/pizza+places+near+me/@32.8090662,-79.988048,13z?entry=ttu", "pizza places near me - Google Maps"), "document": (WEB, "https://docs.google.com/document/d/abc/edit", "My plan - Google Docs"), "a profile": (WEB, "https://www.linkedin.com/in/someone/", "Someone | LinkedIn"),
    "spotify": ("com.spotify.client", "", "Spotify Premium"), "notes": ("com.apple.Notes", "", "Notes"), "claude": ("com.anthropic.claudefordesktop", "", "Claude"),
}
CHART, GOOGLE, AMAZON, TUBE = "https://www.tradingview.com/chart/?symbol=", "https://www.google.com/search?q=", "https://www.amazon.com/s?k=", "https://www.youtube.com/results?search_query="
AROUND, MAIL, CALENDAR = "https://www.google.com/maps/search/?api=1&query=", "https://mail.google.com", "https://calendar.google.com"
checked = wrong = 0


def check(name, saw, wanted):
    global checked, wrong
    checked += 1
    if saw != wanted:
        wrong += 1
        print(f"WRONG  {name}\n       {saw}\n       wanted {wanted}")


def at(place):
    app, page, title = PLACES[place]
    following.forget(), tabs.LISTED.clear(), onward.ABOUT.clear(), commands.DID.clear(), commands.LAST.clear(), commands.OPENED.clear()
    commands.LAST.update({"symbol": None, "site": None, "query": None})
    controls.FRONT.update(app=app, page=page, title=title, name="Spotify" if "spotify" in app else "Notes" if "Notes" in app else "Safari" if page else "Claude")


def say(text):
    heard = commands.fix_words(text)
    action = commands.parse(heard)
    if action:
        following.did(heard, action)
    return action


def each(*steps):
    return "steps", list(steps)


def to(page, *names):
    """Going back to a tab that's already open."""
    return "tab", ("find", list(names), page)


tomorrow = (datetime.now() + timedelta(days=1)).replace(second=0, microsecond=0)
noon, ten = tomorrow.replace(hour=12, minute=0), tomorrow.replace(hour=10, minute=0)
for place, asked in {
    "page": {
        # one after the other
        "Set a timer for 15 minutes and put on some focus music": each(("timer", (900, "")), ("spotify", ("play", "focus music", False))),
        "Turn on dark mode, dim the screen and play some jazz": each(("system", "dark on"), ("brightness", -3), ("spotify", ("play", "jazz", False))),
        "Quit Photos and Preview, and hide everything else": each(("quit", "Photos"), ("quit", "Preview"), ("key", "hide others")),
        "Lower the volume, lower the brightness": each(("volume", ("by", -15)), ("brightness", -3)),
        "Lower the volume, lower the brightness, and turn on night shift": each(("volume", ("by", -15)), ("brightness", -3), ("settings", "com.apple.Displays-Settings.extension")),
        "Turn up the volume, turn up the brightness": each(("volume", ("by", 15)), ("brightness", 3)),
        "Mute this, go to the next tab and refresh it": each(("volume", ("mute", True)), ("tab", ("next", [], None)), ("browser", "reload")),
        "What's the weather, and do I need a jacket": ("app", "Weather"),
        "Save this article, close the tab, and go back to my charts": each(("browser", "reading list"), ("close", ("", 1, "current")), ("tab", ("find", ["tradingview.com/chart"], "https://www.tradingview.com/chart/"))),
        "Copy this link and text it to my girlfriend": each(("browser", "copy link"), ("text", ("girlfriend", "<this page>"))),
        "Screenshot this and open it": each(("screenshot", "file"), ("newest", "screenshot")), "Screenshot this, then open it": each(("screenshot", "file"), ("newest", "screenshot")),
        # the next part is about what the one before it brought up
        "Search for Italian restaurants in Boulder, open the best one and get me directions": each(("url", f"{AROUND}italian+restaurants+in+Boulder"), ("click", ("best rated", 0, "", 0, "directions"))),
        "Search for Italian restaurants in Boulder and open the best one": each(("url", f"{AROUND}italian+restaurants+in+Boulder"), ("click", ("best rated", 0, ""))),
        "Show me golf shirts on Amazon, only Prime, under 40 bucks": ("url", f"{AMAZON}golf+shirts+Prime+under+%2440"), "Show me golf shirts on Amazon and sort them by price": ("url", f"{AMAZON}golf+shirts&s=price-asc-rank"),
        "Go to Amazon and find a laptop stand, then check Walmart for the same thing": each(("url", f"{AMAZON}laptop+stand"), ("url", "https://www.walmart.com/search?q=laptop+stand")),
        "Find me a video on the Stack and Tilt swing and make it full screen": each(("url", f"{TUBE}the+Stack+and+Tilt+swing"), ("click", ("", 1, "")), ("video", ("full screen", True))),
        "Google golf courses near Savannah, then open the first one": each(("url", f"{GOOGLE}golf+courses+near+Savannah"), ("click", ("", 1, ""))),
        "Put on Rick Shiels' newest video at one and a half speed": each(("video", ("newest", "Rick Shiels")), ("video", ("rate", 1.5))),
        # several pages, and back to one of them
        "Pull up Nvidia, AMD and Micron and then go to the first one": each(("urls", [f"{CHART}NVDA", f"{CHART}AMD", f"{CHART}MU"]), to(f"{CHART}NVDA", "NVDA", "symbol=NVDA")),
        "Bring up the economic calendar, then the fear and greed index, then go back to this": each(("url", "https://www.forexfactory.com/calendar"), ("url", "https://www.cnn.com/markets/fear-and-greed"), ("back to", "https://www.cnbc.com/2026/12/30/stocks.html")),
        "Pull up the S&P on the daily, the Nasdaq on the hourly, and the VIX": ("urls", [f"{CHART}SP%3ASPX&interval=D", f"{CHART}NASDAQ%3ANDX&interval=60", f"{CHART}TVC%3AVIX"]),
        "Open my email and my calendar side by side": ("two windows", [MAIL, CALENDAR]), "Put my email and my calendar side by side": ("two windows", [MAIL, CALENDAR]), "Open Gmail and my calendar side by side": ("two windows", [MAIL, CALENDAR]),
        "Show me Apple and Microsoft side by side": ("two windows", [f"{CHART}AAPL", f"{CHART}MSFT"]), "Hey could you go to YouTube and find Bryson DeChambeau's newest video and play it": ("video", ("newest", "Bryson DeChambeau")),
        "So what I want you to do is open CNBC and scroll down and read me the first story": each(("url", "https://www.cnbc.com"), ("scroll", ("down", 1)), ("click", ("", 1, "result")), ("read", "page")),
        "Find the closest gas station and the closest coffee shop": ("urls", [f"{AROUND}gas+station+near+me", f"{AROUND}coffee+shop+near+me"]), "Check the weather in Scottsdale and find me a hotel there": ("urls", [f"{GOOGLE}weather+in+Scottsdale", "https://www.google.com/travel/search?q=hotels+in+Scottsdale"]),
        "Open my downloads, sort them by date and open the newest PDF": each(("folder", "Downloads"), ("in app", ("Finder", "Sort them by date", [{"menu": "date modified", "in": "sort by"}])), ("newest", "pdf")),
        "I need you to open my notes and make a new one that says bring the wedges": each(("app", "Notes"), ("note", "Bring the wedges")), "Put on some music, something chill, and dim my screen": each(("spotify", ("play", "chill music", False)), ("brightness", -3)),
        # and with nothing between them
        "Turn down the volume turn on dark mode and play some jazz": each(("volume", ("by", -15)), ("system", "dark on"), ("spotify", ("play", "jazz", False))), "Close this tab open CNBC and mute it": each(("close", ("", 1, "current")), ("url", "https://www.cnbc.com"), ("volume", ("mute", True))),
        "Open Gmail pull up a chart of Nvidia": each(("url", MAIL), ("url", f"{CHART}NVDA")), "Pause the music set a timer for ten minutes": each(("media", "pause"), ("timer", (600, ""))),
        # where a note, a reminder or a text ends
        "Remind me to call the church at noon tomorrow and text Casey that I'm running late": each(("reminder", ("Call the church", noon)), ("text", ("Casey", "I'm running late"))),
        "Make a note that says call the title company and set a reminder for it tomorrow at 10": each(("note", "Call the title company"), ("reminder", ("Call the title company", ten))),
        "Text mom happy new year and dad too": None, "Text MOM HAPPY NEW YEAR and DAD 2": None, "Turn off the music, open my to do list and read it to me": each(("media", "pause"), ("list", ("read", "to do", None))),
        "Pull up gold oil, the dollar and bitcoin in separate tabs": ("urls", [f"{CHART}TVC%3AGOLD", f"{CHART}TVC%3AUSOIL", f"{CHART}TVC%3ADXY", f"{CHART}COINBASE%3ABTCUSD"]), "Remind me tomorrow at noon to call the church and get the forms": ("reminder", ("Call the church and get the forms", noon)),
        "Make a note to call the bank and set up the new account": ("note", "Call the bank and set up the new account"),
        "Open my to do list and read it to me": ("list", ("read", "to do", None)), "Open Spotify and play my liked songs on shuffle, then turn it down a little": each(("spotify", ("liked", "shuffle", True)), ("volume", ("by", -7))),
        "Open Safari, go to Gmail, and find the email from Schwab": ("url", "https://mail.google.com/mail/u/0/#search/from%3ASchwab"),
    },
    "chart": {
        "Put the news on the right and keep this on the left": ("two windows", [f"{CHART}NASDAQ%3AIONQ", "https://finance.yahoo.com/quote/IONQ/news/"]), "Show me the hourly and the five minute next to each other": ("two windows", [f"{CHART}NASDAQ%3AIONQ&interval=60", f"{CHART}NASDAQ%3AIONQ&interval=5"]),
        "Take it to the 15 minute and set an alert at 36": each(("url", f"{CHART}NASDAQ%3AIONQ&interval=15"), ("price watch", ("set", "NASDAQ:IONQ", "IONQ", [("hits", "36")]))),
        "Put this on the left and the news for it on the right": ("two windows", [f"{CHART}NASDAQ%3AIONQ", "https://finance.yahoo.com/quote/IONQ/news/"]),
        "Pull up the same chart for QBTS and RGTI": ("urls", [f"{CHART}QBTS", f"{CHART}RGTI"]),
    },
    "video": {
        "Skip ahead a minute and turn on captions": each(("video", ("skip", 60)), ("video", ("captions", True))), "Pause it, go back 10 seconds and play it at half speed": each(("media", "pause"), ("video", ("skip", -10)), ("video", ("rate", 0.5))),
        "Turn it up, full screen it and turn the brightness all the way up": each(("volume", ("by", 15)), ("video", ("full screen", True)), ("brightness to", 100)),
    },
    "amazon": {
        "Open the first one, add it to my cart and go back": each(("click", ("", 1, "")), ("press", ("add to cart", "button")), ("browser", "back")), "Open the first one and add it to my cart": each(("click", ("", 1, "")), ("press", ("add to cart", "button"))),
        "Sort by price and open the first one": each(("url", f"{AMAZON}golf+balls&s=price-asc-rank"), ("click", ("", 1, ""))),
    },
    "google": {
        "Open the first result and read it to me": each(("click", ("", 1, "result")), ("read", "page")), "Just the news, and only from today": ("url", f"{GOOGLE}golf+courses+near+me&tbm=nws&tbs=qdr%3Ad"),
        "Show me the map and then get me directions to the closest one": ("urls", [f"{AROUND}golf+courses+near+me", "https://www.google.com/maps/dir/?api=1&destination=golf+courses"]), "Get me directions to the closest one": ("url", "https://www.google.com/maps/dir/?api=1&destination=golf+courses"),
    },
    "gmail": {
        "Search for receipts from Amazon": ("url", "https://mail.google.com/mail/u/0/#search/receipts+from+Amazon"), "Archive this and open the next one": each(("press", ("archive", "button")), ("press", ("older", "button"))),
        "Mark this unread and go back to my inbox": each(("press", ("mark as unread", "button")), ("url", "https://mail.google.com/mail/u/0/#inbox")),
    },
    "spotify": {"Skip this and turn it up": each(("spotify", ("next", "", False)), ("volume", ("by", 15)))},
    "notes": {"Make a new note, title it Goals, and add pass the Series 65": ("note", "Goals\nPass the Series 65")},
    "document": {"Go to the end, hit enter twice and type Sincerely, Zach": each(("key", "text end"), ("key", ("enter", 2)), ("type", "Sincerely, Zach"))},
    "a profile": {"Go back to my feed and look for posts about buffer ETFs": ("url", "https://www.linkedin.com/search/results/all/?keywords=posts+about+buffer+ETFs")},
    "claude": {
        "Shannon, pause the music, set a timer for 10 minutes and go to YouTube": each(("media", "pause"), ("timer", (600, "")), ("url", "https://www.youtube.com")),
        "Pull up the chart we made and then compare it to the one from last week": None,
    },
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

# a part with an "and" of its own stays in one piece, and nobody searches the web for "it"
at("chart")
check("a chart, and then two windows", say("Pull up Tesla, then put this on the left and the news for it on the right"), each(("url", f"{CHART}TSLA"), ("two windows", [f"{CHART}TSLA", "https://finance.yahoo.com/quote/TSLA/news/"])))
at("page")
check("which chart isn't known yet: for Claude", say("Go back to my charts, then put this on the left and the news for it on the right"), None)
at("page")
check("two lists in one sentence", say("Close this tab, then open CNBC and ESPN"), each(("close", ("", 1, "current")), ("url", "https://www.cnbc.com"), ("url", "https://www.espn.com")))

# a first part that was misheard isn't dropped without a word: the whole thing goes to Claude
for text in ("Grain short this, open my notes and paste it in", "Open Jetmale, open my calendar and pull up a chart of Nvidia", "Fix this, open my notes"):
    at("page")
    check(f"misheard at the start: {text}", say(text), None)
at("page")
check("a stray word at the start is still let go", say("Q2, play the first video"), ("click", ("", 1, "video")))
at("page")
check("and with more after it", say("Time. On TradingView, pull up a chart of MCL."), ("url", f"{CHART}NYMEX%3AMCL1%21"))

# names in a row
at("page")
check("closing three by name", say("Close the Nvidia, AMD and Micron tabs"), ("close tabs", ("each", (("NVDA", "symbol=NVDA", "Nvidia"), ("AMD", "symbol=AMD"), ("MU", "symbol=MU", "Micron")))))
for text, wanted in {"Open CNBC and ESPN": ["https://www.cnbc.com", "https://www.espn.com"], "Pull up ESPN and CNN": ["https://www.espn.com", "https://www.cnn.com"]}.items():
    at("page")
    check(text, [page for step in say(text)[1] for page in ([step] if isinstance(step, str) else [step[1]])], wanted)
at("page")
check("two tickers are still charts", say("Pull up AMD and UPS"), ("urls", [f"{CHART}AMD", f"{CHART}UPS"]))

# the thirteenth list: what one part is taken for never swallows the next one
ORDERS = "https://www.amazon.com/gp/css/order-history"
for place, asked in {
    "page": {
        "Look up who won the Peach Bowl, and if Clemson played find me the highlights": None, "Go to LinkedIn, search for wealth management internships and filter by past week": ("url", "https://www.linkedin.com/jobs/search/?keywords=wealth+management+internship&f_TPR=r604800"), "Skip this song and like the next one": None,
        "Can you find me a coffee shop downtown that's open late and get me directions": each(("url", f"{AROUND}coffee+shop+downtown+that%27s+open+late"), ("click", ("", 1, "", 0, "directions"))),
        "Play Morgan Wallen, then queue up Zach Bryan after that": each(("spotify", ("play", "Morgan Wallen", False)), ("spotify", ("queue", "Zach Bryan", False))),
        "Close everything except my charts and turn off the music": each(("close tabs", ("but", ("tradingview.com/chart",))), ("media", "pause")),
        "Put my charts on one side and Gmail on the other": ("two windows", ["https://www.tradingview.com/chart/", MAIL]), "Open a new tab for ESPN and another one for Yahoo Finance": ("urls", ["https://www.espn.com", "https://finance.yahoo.com"]),
        "Add eggs and milk to my grocery list and read me the whole thing": each(("list", ("add", "grocery", ["Eggs", "Milk"])), ("list", ("read", "grocery", None))),
        "Look up how to fold and put away a golf cart cover": ("url", f"{GOOGLE}how+to+fold+and+put+away+a+golf+cart+cover"), "Search for a good place to sit and read": ("url", f"{GOOGLE}a+good+place+to+sit+and+read"),
    },
    "chart": {
        "Flip over to the 5 minute, then text Casey a screenshot of it": each(("url", f"{CHART}NASDAQ%3AIONQ&interval=5"), ("screenshot", "clipboard"), ("text", ("Casey", "<picture>"))),
        "Show me the news on this, then come back to the chart": each(("url", "https://finance.yahoo.com/quote/IONQ/news/"), ("back to", PLACES["chart"][1])),
    },
    "spotify": {"Play this album on shuffle and turn it up a little": each(("spotify", ("from", (1, ""), False)), ("spotify", ("shuffle", "on", False)), ("volume", ("by", 7)))},
    "document": {"Find where it says revenue and make it bold": None},
    "amazon": {"Under 30 dollars, Prime only, and sort by reviews": ("url", f"{AMAZON}golf+balls+under+%2430+Prime&s=review-rank")},
    "spots": {"Get me directions": ("click", ("", 1, "", 0, "directions")), "Show me the cheapest one and call them": None},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

# the fourteenth list: nothing swallowed, and nothing left out without a word
for place, asked in {
    "page": {
        "Get me a hotel in Hilton Head for Saturday and a tee time at Harbour Town": None, "Show me shoes at Nike, then the same ones at Dick's": None, "Google Scottie Scheffler's net worth and then his caddie": None, "Close this and the next two tabs": None,
        "Turn it down, it's way too loud": ("volume", ("by", -15)), "Turn it down please, thanks": ("volume", ("by", -15)), "Pull up a chart of Nvidia, the stock": ("url", f"{CHART}NVDA"), "Find me a hotel in Asheville, a cheap one": ("url", "https://www.google.com/travel/search?q=cheap+hotels+in+Asheville"),
    },
    "video": {"Go to the channel and play the most popular video": None},
    "google": {"Open the Wikipedia one and find where it says net income": each(("click", ("Wikipedia", 0, "")), ("find", "net income")), "Open the Reddit one and scroll down": each(("click", ("Reddit", 0, "")), ("scroll", ("down", 1)))},
    "gmail": {"Open the email from Schwab and download the attachment": None},
    "spotify": {"Play Luke Combs, but not too loud": each(("spotify", ("play", "Luke Combs", False)), ("volume", ("by", -15)))},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

# the fifteenth list
for place, asked in {
    "page": {
        "Pull up AMD, switch it to the weekly and screenshot it": each(("url", f"{CHART}AMD&interval=W"), ("screenshot", "file")), "Look for a dentist near me and see who's open tomorrow": None, "Open a blank doc and title it January Plan": None,
        "Take a note that says buy gloves and another one that says call dad": each(("note", "Buy gloves"), ("note", "Call dad")), "Start a new note and dictate": each(("note", ""), ("dictation", True)),
        "Open Spotify, search for Zach Bryan and play the top song": each(("app", "Spotify"), ("url", "https://open.spotify.com/search/Zach%20Bryan"), ("spotify", ("from", (1, ""), False))), "Open Spotify, turn it up and skip this song": each(("app", "Spotify"), ("volume", ("by", 15)), ("spotify", ("next", "", False))),
    },
    "video": {"Play it from the beginning at double speed": each(("video", ("restart", None)), ("video", ("rate", 2.0))), "Find me another one like this and play it": ("media", "next")},
    "google": {"Show me the news instead": ("url", f"{GOOGLE}golf+courses+near+me&tbm=nws"), "Show me the news instead, and open the top story": each(("url", f"{GOOGLE}golf+courses+near+me&tbm=nws"), ("click", ("", 1, "result")))},
    "gmail": {"Find the email from Katie and reply saying sounds good": None, "Search for flight confirmations and label them travel": None},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

# and when they're said one at a time, the next one still knows
at("page")
say("Pull up Nvidia, AMD and Micron")
check("several charts up: go to the first one", say("Go to the first one"), to(f"{CHART}NVDA", "NVDA", "symbol=NVDA"))
check("and back to the second one", say("Go back to the second one"), to(f"{CHART}AMD", "AMD", "symbol=AMD"))
check("and the last one", say("Show me the last one"), to(f"{CHART}MU", "MU", "symbol=MU"))

# and what was asked before this sentence has nothing to do with it
for before in ("Search Amazon for golf balls", "Open a new tab and search for Italian restaurants in Boulder, then open the best one", "Pull up Nvidia, AMD and Micron", "Search YouTube for putting drills"):
    for text, wanted in {
        "Show me golf shirts on Amazon, only Prime, under 40 bucks": ("url", f"{AMAZON}golf+shirts+Prime+under+%2440"), "Search for Italian restaurants in Boulder and open the best one": each(("url", f"{AROUND}italian+restaurants+in+Boulder"), ("click", ("best rated", 0, ""))),
        "Find me a video on the Stack and Tilt swing and make it full screen": each(("url", f"{TUBE}the+Stack+and+Tilt+swing"), ("click", ("", 1, "")), ("video", ("full screen", True))), "Open CNBC, ESPN and YouTube and go to the first one": each(("url", "https://www.cnbc.com"), ("url", "https://www.espn.com"), ("url", "https://www.youtube.com"), to("https://www.cnbc.com", "cnbc.com")),
    }.items():
        at("page")
        say(before)
        check(f"after “{before[:40]}”: {text}", say(text), wanted)

at("page")
say("Open CNBC and ESPN, then go to the first one")
check("two sites, back on the first one: go to the second one", say("Go to the second one"), to("https://www.espn.com", "espn.com"))
say("Scroll down")
check("and after scrolling, it's whatever the page has", say("Go to the second one") == to("https://www.espn.com", "espn.com"), False)

# what she can't do all of goes to Claude whole, and nothing is left out without a word
for place, text in (("page", "I like to open the windows play some music and clean"), ("page", "My plan is to pull up early set up the tent and go to bed"), ("page", "Did you play golf close to home"), ("page", "Look up the SBLOC rates at Schwab and then compare them to Fidelity"), ("page", "Read me the first paragraph and then summarize the rest"), ("page", "Search for golf trips and then make me a list of the best three"), ("page", "Find hotels in Asheville and then tell me which one is closest to downtown"),
                    ("chart", "Pull up their last earnings report and then explain the guidance"), ("page", "Open the first three stories and then write me a summary of each")):
    at(place)
    got = say(text)
    check(f"[{place}] {text}: for Claude, whole", got is None or got[0] == "steps" and got[1][-1][0] in ("claude", "ask about"), True)

# the sixteenth list
GOLD_AND_SILVER = ("two windows", [f"{CHART}TVC%3AGOLD&interval=60", f"{CHART}TVC%3ASILVER&interval=60"])
CHEAPEST, LATELY = ("url", f"{AMAZON}golf+balls&s=price-asc-rank"), "&sp=EgIIBA%253D%253D"
for place, asked in {
    "page": {
        "Mute this, open Notes and start a new one": each(("volume", ("mute", True)), ("note", "")), "Open Notes and make a new one": ("note", ""),
        "Show me the one hour on gold and the one hour on silver side by side": GOLD_AND_SILVER, "Show me gold and silver side by side on the one hour": GOLD_AND_SILVER, "Put gold and silver next to each other on the one hour": GOLD_AND_SILVER,
        "Check the weather for Saturday and find me a tee time for that morning": each(("app", "Weather"), ("url", f"{GOOGLE}tee+times+Saturday+morning+near+me")), "What's the weather tomorrow, and find me a tee time for that afternoon": each(("app", "Weather"), ("url", f"{GOOGLE}tee+times+tomorrow+afternoon+near+me")),
        "Go to YouTube, look up Scottie Scheffler's swing and play the newest one": each(("url", f"{TUBE}Scottie+Scheffler%27s+swing{LATELY}"), ("click", ("", 1, ""))), "Search YouTube for putting drills and watch the latest one": each(("url", f"{TUBE}putting+drills{LATELY}"), ("click", ("", 1, ""))),
        "Search Amazon for golf gloves and open the cheapest one": each(("url", f"{AMAZON}golf+gloves&s=price-asc-rank"), ("click", ("itself golf gloves", 1, ""))), "Open Gmail, find the last email from Pebble Beach and open it": None,
        "Make a new folder called taxes and open it": each(("new folder", ("taxes", "Desktop")), ("found again", "open")), "Make a new folder called taxes and go into it": each(("new folder", ("taxes", "Desktop")), ("found again", "open")), "Make a new folder called taxes and show it to me": ("new folder", ("taxes", "Desktop")),
    },
    "chart": {
        "Switch to the 15 minute, then go to oil and do the same": ("urls", [f"{CHART}NASDAQ%3AIONQ&interval=15", f"{CHART}TVC%3AUSOIL&interval=15"]), "Show me gold and silver side by side on the one hour": GOLD_AND_SILVER,
    },
    "gmail": {"Find the last email from Pebble Beach and open it": None},
    "google": {"Open the second one in a new tab and go to it": ("click", ("", 2, "", 0, "new tab")), "Open the first one in a new tab and switch to that tab": ("click", ("", 1, "", 0, "new tab"))},
    "amazon": {
        "Open the cheapest one": each(CHEAPEST, ("click", ("itself golf balls", 1, ""))), "Sort by price and open the cheapest one": each(CHEAPEST, ("click", ("itself golf balls", 1, ""))), "Sort by price, then open the cheapest one with four stars": each(CHEAPEST, ("click", ("4 Stars & Up", 0, "")), ("click", ("itself golf balls", 1, ""))),
        "Open the best rated one": each(("url", f"{AMAZON}golf+balls&s=review-rank"), ("click", ("itself golf balls", 1, ""))), "Sort by price high to low": ("url", f"{AMAZON}golf+balls&s=price-desc-rank"), "Price high to low": ("url", f"{AMAZON}golf+balls&s=price-desc-rank"),
        "Sort by price low to high": CHEAPEST, "Show me the cheapest one": CHEAPEST,
    },
    "spots": {
        "Get me directions to the first one and tell me how long it takes": each(("click", ("", 1, "", 0, "directions")), ("aware", ("trip", ""))), "Directions to the second one, and how long is that going to take?": each(("click", ("", 2, "", 0, "directions")), ("aware", ("trip", ""))),
    },
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)
at("page")
say("Search YouTube for putting drills")
check("YouTube's results are up: play the newest one", say("Play the newest one"), each(("url", f"{TUBE}putting+drills{LATELY}"), ("click", ("", 1, ""))))
at("page")
say("Search YouTube for putting drills")
check("YouTube's results are up: newest first", say("Newest first"), ("url", f"{TUBE}putting+drills{LATELY}"))

# the seventeenth list
import datetime
TOMORROW_AT_NINE = datetime.datetime.combine(datetime.date.today() + datetime.timedelta(days=1), datetime.time(9))
FLIGHTS, HOTELS = "https://www.google.com/travel/flights?q=", "https://www.google.com/travel/search?q="
CLOSE_UP = "https://www.tradingview.com/chart/?symbol=NASDAQ%3AIONQ"
for place, asked in {
    "page": {
        "Okay, go to Spotify and play my liked songs, then come back to Safari": each(("spotify", ("liked", "", True)), ("app", "Safari")), "Play my golf playlist on Spotify and then go back to my charts": each(("spotify", ("mine", "golf", False)), to("https://www.tradingview.com/chart/", "tradingview.com/chart")),
        "Show me the S&P, the Nasdaq and the Dow, all on the daily": ("urls", [f"{CHART}SP%3ASPX&interval=D", f"{CHART}NASDAQ%3ANDX&interval=D", f"{CHART}TVC%3ADJI&interval=D"]),
        "Google Pebble Beach green fees and open the official site": each(("url", f"{GOOGLE}Pebble+Beach+green+fees"), ("click", ("", 1, "result"))),
        "Find the cheapest flight to Denver in March and then look at hotels there": ("urls", [f"{FLIGHTS}cheapest+flights+to+Denver+in+March", f"{HOTELS}hotels+in+Denver"]), "Find flights to Scottsdale and find me a hotel there": ("urls", [f"{FLIGHTS}flights+to+Scottsdale", f"{HOTELS}hotels+in+Scottsdale"]),
        "Find flights to Scottsdale and check the weather there": ("urls", [f"{FLIGHTS}flights+to+Scottsdale", f"{GOOGLE}weather+in+Scottsdale"]), "Check the weather in Scottsdale and find me a hotel there": ("urls", [f"{GOOGLE}weather+in+Scottsdale", f"{HOTELS}hotels+in+Scottsdale"]),
        "New note, call it packing list, and add socks, shoes and a charger": ("note", "Packing list\nSocks, shoes and a charger"), "Make a new note, title it golf and write keep your head still": ("note", "Golf\nKeep your head still"), "New note, call it packing list": ("note", "Packing list"),
    },
    "chart": {
        "Pull this up on the daily, then the weekly, then the monthly": ("urls", [f"{CLOSE_UP}&interval={each_one}" for each_one in "DWM"]), "Show me this on the daily and then the weekly": ("urls", [f"{CLOSE_UP}&interval={each_one}" for each_one in "DW"]),
        "Save this chart as a picture and open it": each(("screenshot", "file"), ("newest", "screenshot")), "Take a picture of this chart and open it": each(("screenshot", "file"), ("newest", "screenshot")),
        "Is it up or down today and how much": ("answer", ("say", "IONQ is at 34.00 on your chart, up 6.08%.")), "Is it up today, and by how much?": ("answer", ("say", "IONQ is at 34.00 on your chart, up 6.08%.")),
    },
    "document": {"Go to the top, type January Plan and press enter twice": each(("key", "text start"), ("type", "January Plan"), ("key", ("enter", 2))), "Type January Plan and hit enter two times": each(("type", "January Plan"), ("key", ("enter", 2)))},
    "amazon": {"Filter by four stars, sort by price and open the first one": each(CHEAPEST, ("click", ("4 Stars & Up", 0, "")), ("click", ("", 1, ""))), "Four stars and up, sorted by price": each(CHEAPEST, ("click", ("4 Stars & Up", 0, "")))},
    "spots": {"Open the second one and see what time it closes": each(("click", ("", 2, "")), ("spot", ("closes", "", 0))), "Get the number for the first one and call it": ("spot", ("call", "", 1)), "Open the first one and check if it's open": each(("click", ("", 1, "")), ("spot", ("open", "", 0)))},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)
at("page")
say("Search YouTube for bunker shots")
controls.FRONT.update(page=f"{TUBE}bunker+shots", title="bunker shots - YouTube")
check("YouTube's results are up: filter by this week and play the first one", say("Filter by this week and play the first one"), each(("url", f"{TUBE}bunker+shots&sp=EgIIAw%253D%253D"), ("click", ("", 1, ""))))
at("page")
check("a search, a filter and the first one", say("Search YouTube for bunker shots, filter by this week and play the first one"), each(("url", f"{TUBE}bunker+shots&sp=EgIIAw%253D%253D"), ("click", ("", 1, ""))))
for before, text, wanted in (  # "there" is where you were just looking at
    ("Find flights to Denver", "Find me a hotel there", f"{HOTELS}hotels+in+Denver"), ("Find flights to Denver", "Show me hotels there", f"{HOTELS}hotels+in+Denver"), ("What's the weather in Scottsdale", "Find me a hotel there", f"{HOTELS}hotels+in+Scottsdale"),
    ("Find flights to Denver", "What's there to do there?", f"{GOOGLE}things+to+do+in+Denver"), ("Find flights to Denver", "Good places to eat there", f"{AROUND}restaurants+in+Denver"), ("Find flights to Denver", "Hotels there", f"{HOTELS}hotels+in+Denver"),
):
    at("page")
    say(before)
    check(f"after “{before}”: {text}", say(text), ("url", wanted))
at("page")
got = say("Remind me tomorrow at 9 to email Katie and put it on my calendar")
check("a reminder that goes on the calendar too", got and got[0] == "steps" and got[1][0] == ("reminder", ("Email Katie", TOMORROW_AT_NINE)) and got[1][1][0] == "event" and "text=Email+Katie&dates=" in got[1][1][1][1] and "T090000/" in got[1][1][1][1], True)

# the way the microphone writes them down: no commas, small letters, a stray "in" for "and"
for place, asked in {
    "amazon": {
        "Only show me prime then click the second one.": each(("url", f"{AMAZON}golf+balls+Prime"), ("click", ("", 2, ""))), "Only show me Prime, then click the second one": each(("url", f"{AMAZON}golf+balls+Prime"), ("click", ("", 2, ""))),
        "Under $30 prime only and sort by reviews": ("url", f"{AMAZON}golf+balls+under+%2430+Prime&s=review-rank"), "Under 30 dollars, Prime only, and sort by reviews": ("url", f"{AMAZON}golf+balls+under+%2430+Prime&s=review-rank"),
    },
    "gmail": {"Find the email from Katie in reply saying sounds good.": None},
    "page": {"Go to My Bank and check my balance.": None, "Go to my bank and check my balance": None, "Show me shoes of Nike and the same ones at Dicks.": None, "Show me shoes at Nike then the same ones at Dick's": None, "Open Safari. Go to Gmail. And find the email from Schwab.": ("url", "https://mail.google.com/mail/u/0/#search/from%3ASchwab"), "Close this in the next two tabs.": None, "Search YouTube for putting drills then play the first one": each(("url", f"{TUBE}putting+drills"), ("click", ("", 1, ""))),
             "Google Pebble Beach green fees then open the first one": each(("url", f"{GOOGLE}Pebble+Beach+green+fees"), ("click", ("", 1, "")))},
    "chart": {"Switch to gold, then silver, then back to gold": each(("urls", [f"{CHART}TVC%3AGOLD", f"{CHART}TVC%3ASILVER"]), to(f"{CHART}TVC%3AGOLD", "GOLD", "symbol=TVC%3AGOLD")), "Is it up to date and what's the volume?": None},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

# said in one breath, so the microphone writes no commas; or with a stop after each, so it writes periods. Both are the same as with commas
for place, asked in {
    "page": (
        "Pull up AMD, switch it to the weekly and screenshot it", "Mute this, open Notes and start a new one", "Turn the volume to 30, go full screen and hit play", "Bump the brightness up, kill the music and open my notes", "Turn on captions, go full screen and turn it up",
        "Search for SBLOC rates, open the first two in new tabs", "Open my downloads, sort them by date and open the newest PDF", "Search YouTube for bunker shots, filter by this week and play the first one", "Go to LinkedIn, search for wealth management internships and filter by past week",
        "Turn off the music, open my to do list, and read it to me", "Pull up the S&P on the daily, the Nasdaq on the hourly, and the VIX", "Put on some music, something chill, and dim my screen", "Pull up gold, oil, the dollar and bitcoin in separate tabs",
    ),
    "chart": ("Zoom in, move it over to the right and take a screenshot", "Pull this up on the daily, then the weekly, then the monthly"),
    "video": ("Go back 30 seconds, slow it down a bit and turn on captions", "Like this, subscribe and go to the next one", "Pause it, mute it and minimize this"),
    "document": ("Go to the top, type January Plan and press enter twice", "Select all, copy it and open Gmail", "Make this bold, center it and make it bigger", "Go to the end, hit enter twice and type Sincerely"),
    "notes": ("Type buy gloves, hit enter and type call Katie",), "spotify": ("Shuffle this, turn it up and go back to Safari",),
    "amazon": ("Go back, pick the second one and read me the reviews", "Filter by four stars, sort by price and open the first one"),
}.items():
    for text in asked:
        at(place)
        wanted = say(text)
        check(f"[{place}] {text}: she knows that one", bool(wanted), True)
        if "something chill" not in text and "then the weekly" not in text:
            at(place)
            check(f"[{place}] no commas: {text}", say(text.replace(",", "")), wanted)
        sentences = re.split(r", (?:(?:and|then) )?", text)
        at(place)
        check(f"[{place}] with periods: {text}", say(". ".join(part[:1].upper() + part[1:] for part in sentences) + "."), wanted)
for text in ("Pull up Nvidia, AMD and Micron and then go to the first one", "Show me Apple, Microsoft and Google", "Pull up gold, silver, crude and natural gas", "Show me the S&P, the Nasdaq and the Dow on the daily", "Open TradingView, Gmail and Notes", "Show me AAPL, MSFT and GOOGL side by side", "Screenshot this, open my notes and paste it in",
             "Turn it up, full screen it and turn the brightness all the way up", "Open Safari, go to Gmail, and find the email from Schwab"):
    at("page")
    wanted = say(text)
    at("page")
    check(f"no commas: {text}", bool(wanted) and say(text.replace(",", "")), wanted)
at("page")
check("one thing in two sentences", say("Hi, I'd like to go see a movie by myself in Flint, Michigan. After 8:00 p.m."), ("url", f"{GOOGLE}movies+playing+in+Flint%2C+Michigan"))
for place, text in (  # nothing new starts in the middle of these
    ("page", "Look up songs to play with my band"), ("page", "Search for hikes that open year round"), ("page", "Look up how to turn on dark mode on an iPad"), ("page", "Search for when to start my garden"), ("page", "Find a video on how to hit the ball farther"), ("page", "Look up Nvidia open interest"),
    ("page", "Play Turn the Page by Bob Seger"), ("page", "Play Don't Stop Believin'"), ("page", "Search for the show me state"), ("page", "Look up who wrote Put a Ring on It"), ("document", "Type I'll go to the store then open the door"), ("page", "Remind me to go to the bank and close my account"),
    ("page", "Look up the best way to sort them by size"), ("page", "Make a note that says turn off the oven and lock the door"), ("page", "Search for kids who read it to me books"),
):
    at(place)
    got = say(text)
    check(f"[{place}] {text}: one thing", bool(got) and got[0] != "steps", True)

import aware
check("what did you just do? the cheapest one", aware.in_words(("click", ("itself golf gloves", 1, ""))), "opened the first of the golf gloves")
check("what did you just do? the best one on a map", aware.in_words(("click", ("best rated", 0, ""))), "opened the best rated one")
check("what did you just do? the first one", aware.in_words(("click", ("", 1, ""))), "clicked the first link")

# the nineteenth list
MICRON, ITS_NEWS = f"{CHART}MU", "https://finance.yahoo.com/quote/MU/news/"
THIS_AND_SPX = ("two windows", ["https://www.tradingview.com/chart/?symbol=NASDAQ%3AIONQ&interval=5", f"{CHART}SP%3ASPX&interval=5"])
for place, asked in {
    "page": {
        "Go to Amazon look up rangefinders only Prime under 200 and sort by reviews": ("url", f"{AMAZON}rangefinders+Prime+under+200&s=review-rank"), "Search Amazon for rangefinders only Prime under 200": ("url", f"{AMAZON}rangefinders+Prime+under+200"),
        "Put the chart for Micron on the left and the news on the right": ("two windows", [MICRON, ITS_NEWS]), "Put the news for Micron on the left and the chart on the right": ("two windows", [ITS_NEWS, MICRON]), "Put Micron's chart on the left and the news for it on the right": ("two windows", [MICRON, ITS_NEWS]),
        "Go to my YouTube subscriptions and play the newest one": each(("url", "https://www.youtube.com/feed/subscriptions"), ("click", ("", 1, ""))), "Open the newest PDF and read it to me": None,
    },
    "chart": {"Put the S&P next to this and make both the 5 minute": THIS_AND_SPX, "Put the S&P next to this and make them both the 5 minute": THIS_AND_SPX, "Show me gold and silver side by side and make both of them the one hour": GOLD_AND_SILVER},
    "google": {"Click on the second one scroll down and read it to me": each(("click", ("", 2, "")), ("scroll", ("down", 1)), ("read", "page")), "Click on the second one, scroll down and read it to me": each(("click", ("", 2, "")), ("scroll", ("down", 1)), ("read", "page"))},
    "amazon": {"Show me black ones under 50 with good reviews and open the top one": each(("url", f"{AMAZON}golf+balls+black+under+50"), ("click", ("4 Stars & Up", 0, "")), ("click", ("", 1, ""))), "Black ones under 50 with good reviews": each(("url", f"{AMAZON}golf+balls+black+under+50"), ("click", ("4 Stars & Up", 0, "")))},
    "spots": {"Get directions to the closest": ("url", "https://www.google.com/maps/dir/?api=1&destination=pizza+places"), "Show me the ones that are open and get directions to the closest": ("urls", [f"{AROUND}pizza+places+near+me+open+now", "https://www.google.com/maps/dir/?api=1&destination=pizza+places"])},
    "spotify": {"What's this song and who sings it": ("playing", None)},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)
at("page")
controls.FRONT.update(page="https://www.youtube.com/", title="YouTube")
check("YouTube's front page has no newest one", say("Play the newest one"), None)
at("page")
controls.FRONT.update(page="https://www.youtube.com/feed/subscriptions", title="Subscriptions - YouTube")
check("your subscriptions have the newest on top", say("Play the newest one"), ("click", ("", 1, "")))
at("chart")
say("Put the S&P next to this")
check("two charts up: make both the 5 minute", say("Make both the 5 minute"), THIS_AND_SPX)

# a word of explanation on the end isn't another thing to do
for text, looked_for in {
    "I'm looking for American food, like a burger.": "American+food+near+me", "Okay. Are there any hotels nearby, like within walking distance?": "hotels+near+me", "Yeah, I was looking for a nice Japanese restaurant, sort of high-end formal.": "upscale+japanese+restaurants+near+me",
    "I'd like a big restaurant, fast service and a moderate price.": "moderately+priced+restaurants+near+me", "Find me a steakhouse, if it's not too much trouble": "steakhouse", "Hey, could you look into buying two movie tickets for me and a friend for Captain Marvel?": "movies",
    "Hi, I need to find a restaurant in Chico, California, open till 9 pm": "restaurants+in+Chico", "Find me a sushi place in San Francisco. Can you find me one, please?": "in+San+Francisco",
}.items():
    at("page")
    got = say(text)
    check(f"just an aside: {text}", bool(got and got[0] == "url" and looked_for.lower() in got[1].lower()), True)
for text in ("I'd like to make a reservation at Nawab for two, next Friday at 8pm.", "Book a table at Halls for four, next Saturday at 7", "Find flights to Denver, next Friday", "Find me a tee time at Pebble Beach, next weekend", "Find me a hotel in Savannah, next month",
             "Look up concerts in Charlotte, next week", "Show me the weather in Hilton Head, next Tuesday"):
    at("page")
    got = say(text)
    check(f"one thing, with a day on the end: {text}", bool(got and got[0] in ("url", "weather", "ask about")) or got, True)
for text, site in {"Go to Shake Shack and order fries": "shakeshack.com", "Go to Starbucks and order a latte": "starbucks.com", "Open TopGolf and book a bay": "topgolf.com", "Go to TopGolf and reserve a bay for Saturday": "topgolf.com", "Open Resy and book a table": "resy.com",
                   "Open Airbnb and book a place for the weekend": "airbnb.com", "Go to Delta and book a flight": "delta", "Open DoorDash and order a pizza": "doordash.com/search/store/pizza", "Go to Amazon and buy golf tees": "amazon.com/s?k=golf+tees"}.items():
    at("page")
    got = say(text)
    check(f"the page to do it on, and ordering is his: {text}", bool(got and got[0] == "url" and site in got[1].lower()) or got, True)
for text, wanted in {  # a search, and then only some of it
    "Look up internships and filter by past week": f"{GOOGLE}internships&tbs=qdr%3Aw", "Search Amazon for golf shoes, filter by size 11": f"{AMAZON}golf+shoes+size+11", "Look up internships in Denver and filter by past week": f"{GOOGLE}internships+in+Denver+posted+in+the+past+week&udm=8",
    "Look up internships in Denver": f"{GOOGLE}internships+in+Denver&udm=8", "Search LinkedIn for wealth management internships in Charlotte and filter by past week": "https://www.linkedin.com/jobs/search/?keywords=wealth+management+internship&location=Charlotte&f_TPR=r604800",
    "Find finance internships on LinkedIn posted in the last 24 hours": "https://www.linkedin.com/jobs/search/?keywords=finance+internship&f_TPR=r86400",
}.items():
    at("page")
    check(f"only some of it: {text}", say(text), ("url", wanted))
for text in ("Skip this song and like the next one",):
    at("page")
    got = say(text)
    check(f"but that's another thing to do: {text}", got is None or got[0] == "steps", True)

print(f"{checked} requests with several things in them checked, {wrong} wrong")
sys.exit(bool(wrong))
