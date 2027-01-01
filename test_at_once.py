"""Several things said in one breath, and each of them done. Run: python3 test_at_once.py"""

import re
import sys
from datetime import datetime, timedelta

import commands
import controls
import following
import onward
import picking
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


datetime_now = datetime.now()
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

# the twentieth list
IONQ_NEWS = "https://finance.yahoo.com/quote/IONQ/news/"
FIVES = ("two windows", [f"{CHART}CME_MINI%3ANQ1%21&interval=5", f"{CHART}CME_MINI%3AES1%21&interval=5"])
for place, asked in {
    "page": {
        "Look up flights from Denver to Dallas and then show me hotels near the airport there": ("urls", [f"{FLIGHTS}flights+from+Denver+to+Dallas", f"{HOTELS}hotels+in+Dallas"]),
        "Go to YouTube and put on a Scottie Scheffler interview and make it full screen": each(("url", f"{TUBE}a+Scottie+Scheffler+interview"), ("click", ("", 1, "")), ("video", ("full screen", True))), "Put on a Scottie Scheffler interview on YouTube": ("url", f"{TUBE}Scottie+Scheffler+interview"),
        "Find the closest Publix and tell me when it closes": each(("url", f"{AROUND}publix+near+me"), ("spot", ("closes", "", 1))), "What time does the closest Publix close?": each(("url", f"{AROUND}publix+near+me"), ("spot", ("closes", "", 1))),
        "Play my golf playlist on shuffle": each(("spotify", ("mine", "golf", False)), ("spotify", ("shuffle", "on", False))), "Shuffle my golf playlist": each(("spotify", ("mine", "golf", False)), ("spotify", ("shuffle", "on", False))), "Play my liked songs on shuffle": ("spotify", ("liked", "shuffle", False)),
    },
    "chart": {"Go to NQ and ES side by side on the 5": FIVES, "Pull up the options chain for this and the news": ("urls", ["https://finance.yahoo.com/quote/IONQ/options/", IONQ_NEWS]), "Pull up the earnings for this and then the news": each(("url", f"{GOOGLE}IONQ+earnings"), ("url", IONQ_NEWS))},
    "gmail": {"Find emails with attachments from last week": ("url", f"{MAIL}/mail/u/0/#search/has%3Aattachment+older_than%3A7d+newer_than%3A14d"), "Emails with attachments from today": ("url", f"{MAIL}/mail/u/0/#search/has%3Aattachment+newer_than%3A1d")},
    "spots": {"Which one's the highest rated and how do I get there": each(("spot", ("best", "rated", 0)), ("click", ("best rated", 0, "", 0, "directions"))), "Show me photos of the first one and the menu": None},
    "notes": {"Title it ideas and then start a list": None, "Title it ideas and then open Gmail": each(("type", "Ideas"), ("key", "enter"), ("url", MAIL)), "Type call mom and pick up milk": ("type", "call mom and pick up milk")},
    "document": {"Make the title bold and center it": None, "Make the title January Plan": ("fill", ("subject", "January Plan", True))},
    "video": {"Who made this and how many views does it have": each(("fact", ("who", 0, "Who made this")), ("fact", ("views", 0, "how many views does it have"))), "How long is this and who made it?": each(("fact", ("length", 0, "How long is this")), ("fact", ("who", 0, "who made it?")))},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)
at("page")
say("Search YouTube for Bryson")
check("YouTube's results are up: only show me long videos", say("Only show me long videos"), ("url", f"{TUBE}Bryson&sp=EgIYAg%253D%253D"))
at("page")
check("a search, and only the long ones", say("Search YouTube for Bryson and only show me long videos"), ("url", f"{TUBE}Bryson&sp=EgIYAg%253D%253D"))

# what you say about it after the store's name counts too
EBAY = "https://www.ebay.com/sch/i.html?_nkw="
for text, wanted in {
    "Find me a dress shirt on Amazon slim fit white under 40": f"{AMAZON}dress+shirt+slim+fit+white+under+40", "Find me a dress shirt on Amazon, slim fit, white, under 40": f"{AMAZON}dress+shirt+slim+fit+white+under+40", "Look for a putter on eBay left handed": f"{EBAY}putter+left+handed",
    "Search for golf shoes on Amazon size 11 wide": f"{AMAZON}golf+shoes+size+11+wide", "Find me golf gloves on Amazon please": f"{AMAZON}golf+gloves", "Find me golf gloves on Amazon for me": f"{AMAZON}golf+gloves", "Look for a tent on Amazon today": f"{AMAZON}tent",
    "Look up Clemson tickets for Saturday": f"{GOOGLE}Clemson+tickets+for+Saturday", "Find flights to Miami for spring break": f"{FLIGHTS}flights+to+Miami+spring+break",
}.items():
    at("page")
    check(f"every word of it: {text}", say(text), ("url", wanted))
for text, wanted in {
    "Anything from Pebble Beach today": "from%3A%28Pebble+Beach%29+newer_than%3A1d", "Did I get anything from Schwab this week": "from%3ASchwab+newer_than%3A7d", "Emails from Schwab this week": "from%3ASchwab+newer_than%3A7d", "Search my sent mail for Keith": "in%3Asent+Keith", "Go to my sent mail and search for Keith": "in%3Asent+Keith",
    "Anything from Schwab": "from%3ASchwab",
}.items():
    at("gmail")
    check(f"in Gmail: {text}", say(text), ("url", f"{MAIL}/mail/u/0/#search/{wanted}"))
for place, asked in {
    "page": {
        "Show me where IonQ is trading and the news behind it": each(("url", f"{CHART}IONQ"), ("url", IONQ_NEWS)), "Pull up the Wells Fargo Championship leaderboard": ("url", f"{GOOGLE}Wells+Fargo+Championship+leaderboard"), "Show me how to tie a tie": ("url", f"{TUBE}how+to+tie+a+tie"),
        "Show me how to use you": ("help", None), "Show me how to write a cover letter": None, "Make a checklist with eggs, milk, bread and chicken": ("list", ("make", "check", ["Eggs", "Milk", "Bread", "Chicken"])),
    },
    "chart": {"Pull up the analyst ratings and the short interest": ("urls", ["https://finance.yahoo.com/quote/IONQ/analysis/", "https://finance.yahoo.com/quote/IONQ/key-statistics/"]), "What's the news behind this": ("url", IONQ_NEWS)},
    "gmail": {"Open the newest one from LinkedIn and unsubscribe": None},
    "spots": {"Open the first one and show me the menu and the photos": each(("click", ("", 1, "")), ("spot", ("menu", "", 0)), ("spot", ("pictures", "", 0)))},
    "spotify": {"Play the top song by this artist and then the album it's from": None},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

# the twenty-first list
WEEKLIES = ("urls", [f"{CHART}{name}&interval=W" for name in ("NVDA", "AMD", "INTC")])
for place, asked in {
    "page": {
        "Text Casey happy new year and then text mom the same thing": None, "Text Casey happy new year and text mom the same thing": None, "Text Casey I'm going to the store and then I'll call you": ("text", ("Casey", "I'm going to the store and then I'll call you")),
        "Google how to calculate duration and open the Investopedia one": each(("url", f"{GOOGLE}how+to+calculate+duration"), ("click", ("Investopedia", 0, ""))), "Show me NVDA, AMD and INTC on the weekly": WEEKLIES, "Show me NVDA AMD and INTC on the weekly": WEEKLIES,
        "Show me Nvidia, AMD and Intel on the weekly": WEEKLIES, "Show me directions to the airport and how long it takes": ("url", "https://www.google.com/maps/dir/?api=1&destination=the+airport"),
        "Go to the PGA Tour site and find the schedule": each(("url", "https://www.pgatour.com"), ("part", "schedule")), "Go to the PGA Tour and find the schedule": each(("url", "https://www.pgatour.com"), ("part", "schedule")), "Move this window to the left and open Spotify on the right": ("side by side", ("Safari", "Spotify")),
        "Find the PDF I downloaded yesterday and open it": ("newest", "pdf"), "Check if the market's open Monday and when it opens": ("answer", ("say", commands.parse("is the market open Monday")[1][1])),
    },
    "chart": {"Go to MCL on the 30 second and back to this": None, "Go to MCL and back to this": each(("url", f"{CHART}NYMEX%3AMCL1%21"), ("back to", f"https://www.tradingview.com/chart/AbC/?symbol=NASDAQ%3AIONQ"))},
    "gmail": {"Forward this to Katie and say see below": None, "Forward this to Katie": each(("press", ("forward", "button")), ("type", "Katie"))},
    "google": {"Search for this again but on YouTube": ("url", f"{TUBE}golf+courses"), "Search for this again on YouTube": ("url", f"{TUBE}golf+courses"), "Open the Investopedia one": ("click", ("Investopedia", 0, ""))},
    "notes": {"Add a new line that says pay rent on the first": each(("key", "text end"), ("key", "enter"), ("type", "Pay rent on the first"))},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

# the twenty-second list
def on_shuffle(what):
    return each(("spotify", ("play", what, False)), ("spotify", ("shuffle", "on", False)))
TODAY = datetime.date.today()
BOTH_DAILY = ("two windows", ["https://www.tradingview.com/chart/?symbol=NASDAQ%3AIONQ&interval=D", f"{CHART}COINBASE%3ABTCUSD&interval=D"])
for place, asked in {
    "video": {
        "Turn the speed down": ("video", ("speed", -1)), "Turn the speed up": ("video", ("speed", 1)), "Turn down the speed": ("video", ("speed", -1)), "Turn the speed down and the volume up": each(("video", ("speed", -1)), ("volume", ("by", 15))), "Turn the volume down and the speed up": each(("volume", ("by", -15)), ("video", ("speed", 1))),
        "Find the part where he shows the drill and loop it": each(("video", ("part", "the drill")), ("video", ("loop", True))), "Put the transcript in my notes": None,
    },
    "page": {
        "Play The Weeknd on shuffle": on_shuffle("The Weeknd"), "Play Drake on shuffle": on_shuffle("Drake"), "Shuffle some Morgan Wallen": on_shuffle("Morgan Wallen"), "Play The Weeknd on shuffle but quietly": each(*on_shuffle("The Weeknd")[1], ("volume", ("by", -15))),
        "Find Grant Horvat's channel and play the newest video": ("video", ("newest", "Grant Horvat")), "Go to YouTube find Grant Horvat's channel and play the newest video": ("video", ("newest", "Grant Horvat")), "Pull up my last three screenshots": ("newest", "3 screenshots"), "Open my last two screenshots": ("newest", "2 screenshots"),
        "Google Colt Knost and open his Instagram": each(("url", f"{GOOGLE}Colt+Knost"), ("click", ("Instagram", 0, ""))), "Look up Pebble Beach and open their website": each(("url", f"{GOOGLE}Pebble+Beach"), ("click", ("", 1, "result"))),
    },
    "chart": {
        "Go through the 5, the 15, and the hourly": ("urls", [f"{CLOSE_UP}&interval={each_one}" for each_one in ("5", "15", "60")]), "The 5, the 15 and the hourly": ("urls", [f"{CLOSE_UP}&interval={each_one}" for each_one in ("5", "15", "60")]), "Pull this up next to bitcoin on the daily": BOTH_DAILY, "Put bitcoin next to this on the daily": BOTH_DAILY,
        "Pull this up next to bitcoin": ("two windows", ["https://www.tradingview.com/chart/?symbol=NASDAQ%3AIONQ", f"{CHART}COINBASE%3ABTCUSD"]), "Watch this for me and tell me if it breaks 35": ("price watch", ("set", "NASDAQ:IONQ", "IONQ", [("hits", "35")])),
    },
    "notes": {"Make a new note with today's date as the title": ("note", f"{TODAY:%B} {TODAY.day}, {TODAY.year}"), "New note with today's date": ("note", f"{TODAY:%B} {TODAY.day}, {TODAY.year}")},
    "google": {"Go down to the videos and play the first one": each(("url", f"{GOOGLE}golf+courses+near+me&udm=7"), ("click", ("", 1, "")))},
    "amazon": {"Filter for left handed and sort by best sellers": ("url", f"{AMAZON}golf+balls+left+handed&s=exact-aware-popularity-rank"), "Filter for left handed": ("url", f"{AMAZON}golf+balls+left+handed")},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

# the twenty-third list
for place, asked in {
    "page": {
        "Look for Titleist Pro V1s on Amazon, the yellow ones": ("url", f"{AMAZON}Titleist+Pro+V1s+yellow"), "Find a podcast about options trading and play the newest episode": each(("url", f"{TUBE}podcast+about+options+trading"), ("click", ("", 1, ""))), "Call Domino's and order a large pepperoni": ("call", ("Domino's", "phone")),
        "Open a Google doc and type meeting notes at the top": each(("url", "https://docs.new"), ("type", "meeting notes")), "Search my downloads for the lease": ("file", ("lease", "show")), "Look in my downloads for the lease": ("file", ("lease", "show")),
        "Find me a hotel in Hilton Head for two nights starting Friday": ("url", f"{HOTELS}hotels+in+Hilton+Head+Friday+for+two+nights"), "Hotels in Hilton Head Friday to Sunday": ("url", f"{HOTELS}hotels+in+Hilton+Head+Friday+to+Sunday"), "Find me a hotel in Hilton Head for two nights": ("url", f"{HOTELS}hotels+in+Hilton+Head+for+two+nights"),
    },
    "document": {"Type meeting notes at the top": each(("key", "text start"), ("type", "meeting notes")), "Type the end at the bottom": each(("key", "text end"), ("type", "the end")), "Type see you at the top": ("type", "see you at the top")},
    "google": {"Click the one from Golf Monthly and read it to me": each(("click", ("from Golf Monthly", 0, "")), ("read", "page"))},
    "gmail": {"Reply all and say sounds good to me": each(("press", ("reply all", "button")), ("type", "Sounds good to me"))},
    "chart": {"Switch to AMD, same time frame": ("url", f"{CHART}AMD"), "Go to AMD on the same time frame": ("url", f"{CHART}AMD")},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

at("page")
check("directions to the second one, with no list up", say("Get directions to the second one"), None)
at("page")
check("and the closest", say("Get me directions to the closest one and tell me how long it takes"), None)

# the way it's really said, with filler in the middle
MY_CHARTS = to("https://www.tradingview.com/chart/", "tradingview.com/chart")
for place, asked in {
    "page": {
        "Bro pull up Nvidia and like put it on the hourly": ("url", f"{CHART}NVDA&interval=60"), "Um go back to my charts and then uh make it MNQ": each(MY_CHARTS, ("url", f"{CHART}CME_MINI%3AMNQ1%21")), "Go back to my charts and make it MNQ": each(MY_CHARTS, ("url", f"{CHART}CME_MINI%3AMNQ1%21")),
        "Open up my charts": MY_CHARTS, "Open up my charts real quick": MY_CHARTS, "Bro open my charts real quick": MY_CHARTS, "Open my dashboard again please": ("mine", ("dashboard", "Open my dashboard")), "Let's pull up oil and gold and see how they're doing": ("urls", [f"{CHART}TVC%3AUSOIL", f"{CHART}TVC%3AGOLD"]),
        "So like pull up Gmail": ("url", MAIL), "Yo open up YouTube and uh look up bunker shots": ("url", f"{TUBE}bunker+shots"), "Pull up, um, the Nasdaq": ("url", f"{CHART}NASDAQ%3ANDX"), "Dude turn it down and like skip this song": each(("volume", ("by", -15)), ("media", "next")),
        "Play Like a Rolling Stone": ("url", f"{TUBE}Like+a+Rolling+Stone"),
    },
    "claude": {"Shannon open up my charts real quick": MY_CHARTS, "Shannon, yo, pull up Nvidia": ("url", f"{CHART}NVDA")},
    "google": {"Nah open the third one instead": ("click", ("", 3, "")), "Yeah open the second one": ("click", ("", 2, ""))},
    "amazon": {"Okay sort these by price and only show me Prime": ("url", f"{AMAZON}golf+balls+Prime&s=price-asc-rank"), "Yeah add the first one to my cart": each(("click", ("", 1, "")), ("press", ("add to cart", "button")))},
    "chart": {"Let's see gold now, same time frame": ("url", f"{CHART}TVC%3AGOLD"), "Bro just put it on the 5": ("url", f"{CLOSE_UP}&interval=5")},
    "gmail": {"Okay find me anything from Topstep from this week": ("url", f"{MAIL}/mail/u/0/#search/from%3ATopstep+newer_than%3A7d")},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

# what Claude gets asked goes whole
for text in ("Look at my screen and tell me what you see", "Look at my screen and tell me what this means", "Look at this and then tell me what you'd change"):
    at("page")
    got = say(text)
    check(f"with a picture of the screen: {text}", got and got[0], "look")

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
# back to the list, and another one from it
BACK, LISTS = ("tab", ("back", [], None)), {"youtube": (WEB, "https://www.youtube.com/results?search_query=bunker+shots", "bunker shots - YouTube")}
PLACES.update(LISTS)
PLACES["youtube home"] = (WEB, "https://www.youtube.com/", "YouTube")
for listed, opened, then in (("google", "page", "Open the second one"), ("amazon", "page", "Open the second one"), ("youtube", "video", "Play the second one")):
    there = PLACES[listed][1]
    for known in (True, False):
        for text, number in {"Go back and open the next one": 3, "Go back and play the next one": 3, "Go back and open the third one": 3, "Nah go back and open the first one instead": 1, "Go back and click on the last one": -1}.items():
            at(listed)
            picking.PICKED.clear()
            opens = say(then)
            if known:
                picking.picked(opens, there)
            app, page, title = PLACES[opened]
            controls.FRONT.update(page=page, title=title)
            got = say(text)
            if known:
                check(f"[{listed}] {then} > {text}", got, each(("back to", there), ("click", ("", number, ""))))
            elif "next" not in text:
                check(f"[{listed}] opened it himself > {text}", got, each(BACK, ("click", ("", number, ""))))
    at(listed)
    picking.PICKED.clear()
    picking.picked(say(then), there)
    say("Go back")
    opens = say("Open the next one")
    check(f"[{listed}] {then} > Go back > Open the next one", opens, ("click", ("", 3, "")))
    picking.picked(opens, there)
    check(f"[{listed}] ... > the next one", say("the next one"), ("click", ("", 4, "")))
    picking.PICKED.clear()
at("amazon")
picking.PICKED.clear()
opens = say("Open the cheapest one")
picking.picked(opens, PLACES["amazon"][1])
controls.FRONT.update(page="https://www.amazon.com/Gloves/dp/B0ABC", title="A glove")
check("[amazon] the cheapest one > the next of those, and not a rack for them", (say("Go back and open the next one") or ["", [None, None]])[1][-1], ("click", ("itself golf balls", 2, "")))
picking.PICKED.clear()
at("page")
check("no list to go by: the next tab", say("Open the next one"), ("tab", ("next", [], None)))

# only the name of it
for place, asked in {
    "page": {
        "golf videos": f"{TUBE}golf+videos", "funny dog videos": f"{TUBE}funny+dog+videos", "MrBeast videos": f"{TUBE}MrBeast+videos", "Masters highlights": f"{TUBE}Masters+highlights", "golf pictures": f"{GOOGLE}golf+pictures&udm=2",
        "golf news": f"{GOOGLE}news+about+golf&tbm=nws", "Show me golf news": f"{GOOGLE}news+about+golf&tbm=nws", "Find golf news": f"{GOOGLE}news+about+golf&tbm=nws", "Show me market news": f"{GOOGLE}news+about+the+market&tbm=nws", "IonQ news": "https://finance.yahoo.com/quote/IONQ/news/", "Show me IonQ news": "https://finance.yahoo.com/quote/IONQ/news/",
        "sports scores": f"{GOOGLE}sports+scores", "Show me sports scores": f"{GOOGLE}sports+scores", "Pull up the market": "https://finance.yahoo.com/markets/", "Man, pull up the market": "https://finance.yahoo.com/markets/", "Show me the market": "https://finance.yahoo.com/markets/", "Open the market": "https://finance.yahoo.com/markets/",
        "My videos": None, "These videos": None, "Too many videos": None, "Delete the videos": None, "I like golf videos": None, "Good news": None, "Bad news": None, "That's big news": None, "Great pictures": None, "No more videos": None, "Nice pictures": None,
    },
    "claude": {"golf videos": None, "golf news": None, "sports scores": None},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted and ("url", wanted))
for text, wanted in {"What I need is a timer for ten minutes": ("timer", (600, "")), "All I want is my charts": MY_CHARTS, "Alright so what I want is a five minute chart of crude": ("url", f"{CHART}TVC%3AUSOIL&interval=5"), "What I'm looking for is a video on bunker shots": ("url", f"{TUBE}bunker+shots")}.items():
    at("page")
    check(f"what I want is: {text}", say(text), wanted)

# a day of it: work, charts, errands
for place, asked in {
    "page": {
        "Alright let's get to work, open my email and my calendar": each(("url", MAIL), ("app", "Calendar")), "Let's get to work, open my email": ("url", MAIL), "Alright let's go to Gmail": ("url", MAIL), "Let's go, open Gmail": ("url", MAIL), "Go back to the last one": BACK, "Go back to the last one I was on": BACK, "Okay time to work, pull up my charts": MY_CHARTS,
        "I wanna see how SpaceX is doing": ("url", f"{CHART}SPCX"), "How's SpaceX doing": ("url", f"{CHART}SPCX"), "What's SpaceX at": ("url", f"{CHART}SPCX"),
        "Can you like find me a recipe for chicken parm": ("url", f"{GOOGLE}chicken+parm+recipe"), "Can you just like open Gmail": ("url", MAIL),
        "Open up a Google doc and title it website notes": ("url", "https://docs.google.com/document/create?title=Website+notes"), "Open a new Google doc and call it website notes": ("url", "https://docs.google.com/document/create?title=Website+notes"), "Make a Google sheet and name it March budget": ("url", "https://docs.google.com/spreadsheets/create?title=March+budget"),
        "Open a Google doc and call Katie": each(("url", "https://docs.new"), ("call", ("Katie", "phone"))),
        "Let me get a chart of SPY and throw VWAP on there": each(("url", f"{CHART}SPY"), ("answer", ("say", "On the chart, press / and type VWAP."))), "Pull up Nvidia on the daily and add the 50 day moving average": each(("url", f"{CHART}NVDA&interval=D"), ("answer", ("say", "On the chart, press / and type moving average. Then set its length to 50."))),
        "Take a picture of my screen and send it to you": ("look", "look at my screen"), "Screenshot this and send it to you": ("look", "look at my screen"),
    },
    "chart": {
        "Throw on the 200 day moving average": ("refuse", "I don't press anything on TradingView, so nothing gets traded by accident. On the chart, press / and type moving average. Then set its length to 200."), "Add a 20 EMA": ("refuse", "I don't press anything on TradingView, so nothing gets traded by accident. On the chart, press / and type EMA. Then set its length to 20."),
        "What's the RSI at": ("look", "What's the RSI at"), "What's the MACD doing": ("look", "What's the MACD doing"), "Is the RSI overbought": ("look", "Is the RSI overbought"), "Are we above VWAP": ("look", "Are we above VWAP"), "What is RSI": None,
        "Alright give me the 1, the 5 and the 15 all at once": ("urls", [f"{CLOSE_UP}&interval={n}" for n in (1, 5, 15)]), "Give me the 1, the 5 and the 15": ("urls", [f"{CLOSE_UP}&interval={n}" for n in (1, 5, 15)]), "The 5 and the 15 at the same time": ("urls", [f"{CLOSE_UP}&interval={n}" for n in (5, 15)]),
    },
    "amazon": {"Which one has the best reviews": ("url", f"{AMAZON}golf+balls&s=review-rank"), "Which one's the best": ("url", f"{AMAZON}golf+balls&s=review-rank"), "Which one is rated the highest": ("url", f"{AMAZON}golf+balls&s=review-rank")},
    "google": {"Nah search for something else, search for Titleist fittings near me": ("url", f"{AROUND}Titleist+fittings+near+me"), "Let's look up something else, putting drills": ("url", f"{GOOGLE}putting+drills"), "Search for something else": ("answer", ("say", "Say what to look for, like \u201csearch for putting drills\u201d."))},
}.items():
    for text, wanted in asked.items():
        at(place)
        got = say(text)
        check(f"[{place}] {text}", got, wanted)

# lists with a name, and mail with something attached
THINGS = ["Sunscreen", "Tees", "Charger"]
for text, wanted in {
    "Make a list of what I need for the trip: sunscreen, tees and a charger": ("make", "trip", THINGS), "Make a packing list: sunscreen, tees and a charger": ("make", "packing", THINGS), "Make a list for the trip: sunscreen, tees and a charger": ("make", "trip", THINGS),
    "Make me a packing list with sunscreen, tees and a charger": ("make", "packing", THINGS), "Make a list called trip with sunscreen, tees and a charger": ("make", "trip", THINGS), "Start a list for the beach with towels and sunscreen": ("make", "beach", ["Towels", "Sunscreen"]),
    "Make a list of groceries: milk, eggs and bread": ("make", "grocery", ["Milk", "Eggs", "Bread"]), "Make a list: sunscreen, tees and a charger": ("make", "to do", THINGS), "Make a list of things to do: call Keith, email Katie": ("make", "to do", ["Call Keith", "Email Katie"]),
    "Make a to do list: call Keith, email Katie and book a tee time": ("make", "to do", ["Call Keith", "Email Katie", "Book a tee time"]), "Make a to-do list, call Keith, email Katie, text Casey": ("make", "to do", ["Call Keith", "Email Katie", "Text Casey"]),
    "Add call Keith and email Katie to my to do list": ("add", "to do", ["Call Keith", "Email Katie"]), "Add call mom and dad to my to do list": ("add", "to do", ["Call mom and dad"]), "Make a to do list with pick up the cake and call mom and dad": ("make", "to do", ["Pick up the cake", "Call mom and dad"]),
}.items():
    at("page")
    check(text, say(text), ("list", wanted))
for text, wanted in {
    "Find emails from Topstep with attachments": "has%3Aattachment+from%3ATopstep", "Find emails with attachments from Topstep": "has%3Aattachment+from%3ATopstep", "Show me emails with attachments from Katie this week": "has%3Aattachment+from%3AKatie+newer_than%3A7d", "Find emails from Katie that have an attachment": "has%3Aattachment+from%3AKatie",
}.items():
    at("page")
    check(text, say(text), ("url", f"{MAIL}/mail/u/0/#search/{wanted}"))
for text in ("Find me anything from Topstep", "Find anything from Topstep", "Anything from Topstep"):
    at("gmail")
    check(f"[gmail] {text}", say(text), ("url", f"{MAIL}/mail/u/0/#search/from%3ATopstep"))
for text in ("Anything with an attachment from Topstep", "Emails with attachments from Topstep"):
    at("gmail")
    check(f"[gmail] {text}", say(text), ("url", f"{MAIL}/mail/u/0/#search/has%3Aattachment+from%3ATopstep"))

# a few more of a day
for text, wanted in {"Scroll down and play the fourth one": each(("scroll", ("down", 1)), ("click", ("", 4, ""))), "Play the second one and turn it up": each(("click", ("", 2, "")), ("volume", ("by", 15)))}.items():
    at("youtube home")
    check(f"[youtube home] {text}", say(text), wanted)
DRIVE, CHEAPEST = "https://drive.google.com/drive/search?q=", f"{AMAZON}golf+balls&s=price-asc-rank"
for place, asked in {
    "page": {
        "Open up Google Maps and get me directions to Virginia Beach": ("url", "https://www.google.com/maps/dir/?api=1&destination=Virginia+Beach"), "Go to maps and get directions to Virginia Beach": ("url", "https://www.google.com/maps/dir/?api=1&destination=Virginia+Beach"),
        "Go to my Google Drive and find my resume": ("url", f"{DRIVE}resume"), "Search my Google Drive for my resume": ("url", f"{DRIVE}resume"), "Find my resume in Google Drive": ("url", f"{DRIVE}resume"), "Open Google Drive and search for resume": ("url", f"{DRIVE}resume"), "Find my resume": ("file", ("resume", "open")),
        "Pull up my last screenshot and send it to Katie": each(("newest", "screenshot"), ("copy newest", "screenshot"), ("text", ("Katie", "<picture>"))), "Send my last screenshot to Katie": each(("copy newest", "screenshot"), ("text", ("Katie", "<picture>"))), "Text Katie my last screenshot": each(("copy newest", "screenshot"), ("text", ("Katie", "<picture>"))),
        "Open my last download and send it to Katie": None,
    },
    "youtube": {"Scroll down and play the fourth one": each(("scroll", ("down", 1)), ("click", ("", 4, ""))), "Scroll down a little and open the second one": each(("scroll", ("down", 0.4)), ("click", ("", 2, ""))), "Play the first one and turn it up": each(("click", ("", 1, "")), ("volume", ("by", 15)))},
    "amazon": {
        "Put these in order of price": ("url", CHEAPEST), "Put them in order from cheapest to most expensive": ("url", CHEAPEST), "Sort them from most expensive to cheapest": ("url", f"{AMAZON}golf+balls&s=price-desc-rank"), "Put these in order by rating": ("url", f"{AMAZON}golf+balls&s=review-rank"),
        "Show me ones with free shipping": ("url", f"{AMAZON}golf+balls+with+free+shipping"), "Show me the ones with free shipping": ("url", f"{AMAZON}golf+balls+with+free+shipping"), "Just ones under 30 with Prime": ("url", f"{AMAZON}golf+balls+under+30+with+Prime"),
    },
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

# and a few more
CREATOR, LIVE_NEWS = "https://www.linkedin.com/analytics/creator/content/", f"{TUBE}live+news"
for place, asked in {
    "page": {
        "Yo Shannon, pull up my charts and get rid of everything else": each(MY_CHARTS, ("browser", "close others")), "Get rid of everything else": ("browser", "close others"),
        "Find me a video explaining dealer hedging": ("url", f"{TUBE}dealer+hedging"), "Show me a good video that explains gamma exposure": ("url", f"{TUBE}gamma+exposure"), "Find a video showing how to hit a draw": ("url", f"{TUBE}how+to+hit+a+draw"),
        "How many views did my last post get": ("url", CREATOR), "How's my last post doing": ("url", CREATOR), "Pull up the CFA website": ("url", "https://www.cfainstitute.org"), "Pull up the CFA website and go to the curriculum": each(("url", "https://www.cfainstitute.org"), ("part", "curriculum")),
        "Show me Scottie Scheffler's swing in slow motion": ("url", f"{TUBE}Scottie+Scheffler%27s+swing+in+slow+motion"), "Show me Rory's swing": ("url", f"{TUBE}Rory%27s+swing"), "Put on the news": ("url", LIVE_NEWS), "Watch the news": ("url", LIVE_NEWS), "Open the News app": ("app", "News"),
    },
    "chart": {
        "Yo what's this thing at": ("answer", ("say", "IONQ is at 34.00 on your chart, up 6.08%.")), "Go to the daily and then look at Micron on the same one": ("url", f"{CHART}MU&interval=D"), "Look at Micron on the same one": ("url", f"{CHART}MU"),
        "Show me where it was a year ago": ("url", f"{CLOSE_UP}&interval=D"), "Where was this two years ago": ("url", f"{CLOSE_UP}&interval=W"),
    },
    "google": {"Open all of these in new tabs": ("click each", (6, "")), "Open all of these": ("click each", (6, "")), "Open all of them": ("click each", (6, ""))},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

# one thing after another
AT_FIVE = tomorrow.replace(hour=17, minute=0)
for first, then, wanted in (
    ("Play some Morgan Wallen", "Nah play Luke Combs instead", ("spotify", ("play", "Luke Combs", False))), ("Remind me to call Keith at 3", "And remind me to email Katie too", ("reminder", ("Email Katie", None))), ("Remind me to call Keith at 3", "Remind me to call mom tomorrow at 5 as well", ("reminder", ("Call mom", AT_FIVE))),
    ("Look up hotels in Savannah", "With a pool", ("url", "https://www.google.com/travel/search?q=hotels+in+Savannah+with+a+pool")), ("Look up hotels in Savannah", "Only ones with a pool", ("url", "https://www.google.com/travel/search?q=hotels+in+Savannah+with+a+pool")), ("Look up hotels in Savannah", "Show me ones with free breakfast", ("url", "https://www.google.com/travel/search?q=free+breakfast+hotels+in+Savannah")),
    ("Text mom that I got home", "Text Casey happy new year too", ("text", ("Casey", "Happy new year too"))),
):
    at("page")
    did = say(first)
    controls.FRONT.update(page=did[1] if did[0] == "url" else controls.FRONT["page"])
    check(f"{first} > {then}", say(then), wanted)
for then in ("Put them next to each other", "Put those side by side", "Side by side", "Put them side by side", "Show me both side by side"):
    at("page")
    for text in ("Pull up Nvidia", "Alright what about AMD"):
        did = say(text)
        commands.remember(did)
        controls.FRONT.update(page=did[1], title="A chart")
    check(f"Nvidia, then AMD > {then}", say(then), ("two windows", [f"{CHART}NVDA", f"{CHART}AMD"]))
at("page")
say("Text Casey that I'm running late")
controls.FRONT.update(app="com.apple.MobileSMS", page="", title="Messages", name="Messages")
check("a text > Add that I'll be there in ten", say("Add that I'll be there in ten"), ("type", ". I'll be there in ten"))
check("a text > Also say I'm sorry", say("Also say I'm sorry"), ("type", ". I'm sorry"))
at("page")
say("Open Notes and start a new note")
controls.FRONT.update(app="com.apple.Notes", page="", title="Notes", name="Notes")
check("a note > Title it golf ideas", say("Title it golf ideas"), each(("type", "Golf ideas"), ("key", "enter")))
check("a note > Add lag putting drill", say("Add lag putting drill"), each(("type", "Lag putting drill"), ("key", "enter")))
check("a note > And add bunker practice", say("And add bunker practice"), each(("type", "Bunker practice"), ("key", "enter")))
check("a note > Add milk to my grocery list", say("Add milk to my grocery list"), ("list", ("add", "grocery", ["Milk"])))
CAL = "https://calendar.google.com/calendar/render?action=TEMPLATE&text=Golf&dates="
saturday = tomorrow + timedelta(days=(5 - tomorrow.weekday()) % 7)
for first, then, wanted in (
    ("What's the market doing today", "How about gold", ("url", f"{CHART}TVC%3AGOLD")), ("How's the market doing", "And oil", ("url", f"{CHART}TVC%3AUSOIL")), ("How's the market doing", "What about Nvidia", ("url", f"{CHART}NVDA")),
    ("Make a note that says call Keith about the audit", "Remind me about it tomorrow at 9", ("reminder", ("Call Keith about the audit", tomorrow.replace(hour=9, minute=0)))), ("Make a note that says call Keith about the audit", "Set a reminder for that tomorrow at 9", ("reminder", ("Call Keith about the audit", tomorrow.replace(hour=9, minute=0)))),
    ("How do you spell fiduciary", "What does it mean", ("define", "fiduciary")), ("How do you spell fiduciary", "What's that mean", ("define", "fiduciary")),
    ("Take a screenshot", "Open it", ("newest", "screenshot")), ("Take a screenshot", "Show me", ("newest", "screenshot")), ("Take a screenshot", "Copy it", ("copy newest", "screenshot")), ("Take a screenshot", "Send it to Katie", each(("copy newest", "screenshot"), ("text", ("Katie", "<picture>")))), ("Take a screenshot", "Text it to Katie", each(("copy newest", "screenshot"), ("text", ("Katie", "<picture>")))),
    ("Put on some Drake", "I like this one", ("spotify", ("like", "", False))), ("Put on some Drake", "Save this one", ("spotify", ("like", "", False))),
):
    at("page")
    did = say(first)
    controls.FRONT.update(page=did[1] if did[0] == "url" else controls.FRONT["page"])
    check(f"{first} > {then}", say(then), wanted)
NUTS = ("list", ("make", "grocery", ["Chicken", "Rice", "Broccoli"]))
for first, then, wanted in (
    ("Pull up a daily of Apple, Microsoft and Google", "Close Google", ("close tabs", ("each", (("GOOGL", "symbol=GOOGL", "Google chart", "Google+chart"),)))), ("Pull up a daily of Apple, Microsoft and Google", "Close the Apple one", ("close tabs", ("each", (("AAPL", "symbol=AAPL", "Apple chart", "Apple+chart"),)))),
    ("Make a grocery list with chicken, rice and broccoli", "Add garlic", ("list", ("add", "grocery", ["Garlic"]))), ("Make a grocery list with chicken, rice and broccoli", "Put garlic and onions on there", ("list", ("add", "grocery", ["Garlic", "Onions"]))), ("Make a grocery list with chicken, rice and broccoli", "Take off the rice", ("list", ("done", "grocery", "rice"))),
    ("Make a grocery list with chicken, rice and broccoli", "Remove the rice", ("list", ("done", "grocery", "rice"))), ("Make a grocery list with chicken, rice and broccoli", "Read it back", ("list", ("read", "grocery", None))), ("Make a grocery list with chicken, rice and broccoli", "Read it back to me", ("list", ("read", "grocery", None))), ("Make a grocery list with chicken, rice and broccoli", "What's on it", ("list", ("read", "grocery", None))),
    ("Look up who won the Ryder Cup", "Show me the highlights", ("url", f"{TUBE}the+Ryder+Cup+highlights")), ("Look up the Masters", "Highlights", ("url", f"{TUBE}the+Masters+highlights")), ("Look up the score of the Panthers game", "Pull up the highlights", ("url", f"{TUBE}the+Panthers+game+highlights")),
    ("Search Zillow for two bedrooms in West Aurora", "With a washer and dryer", ("url", f"{GOOGLE}site%3Azillow.com+two+bedrooms+in+West+Aurora+with+a+washer+and+dryer")),
):
    at("page")
    did = say(first)
    controls.FRONT.update(page=did[1] if did[0] == "url" else did[1][-1] if did[0] == "urls" else controls.FRONT["page"], title="A page")
    check(f"{first} > {then}", say(then), wanted)
FLY, FROM = "https://www.google.com/travel/flights?q=flights+from+Denver+to+Denver+March+", f"{MAIL}/mail/u/0/#search/from%3A"
for first, then, wanted in (
    *(("Pull up a chart of bitcoin and a chart of gold", text, ("urls", [f"{CHART}COINBASE%3ABTCUSD&interval=D", f"{CHART}TVC%3AGOLD&interval=D"])) for text in ("Make them both the daily", "Make both the daily", "Put both on the daily", "Switch them to the daily", "Put them all on the daily")),
    *(("Find flights from Denver to Denver March 5th to March 9th", text, ("url", f"{FLY}6th+returning+March+9th")) for text in ("What about leaving on the 6th", "Leaving the 6th", "Leaving March 6th")),
    *(("Do I have any emails from Topstep", text, ("url", f"{FROM}Volland")) for text in ("Any from Volland", "What about from Volland", "And Volland", "How about Volland", "Anything from Volland")),
    ("Make a new folder called taxes", "Open it", ("found again", "open")), ("Hide everything except Safari", "Bring it all back", ("bring back", None)), ("Hide everything except Safari", "Bring them back", ("bring back", None)), ("Show me pictures of the Ocean Course", "Next one", None),
):
    at("page")
    did = say(first)
    page = (did[1] if did[0] == "url" else did[1][-1] if did[0] == "urls" else controls.FRONT["page"]).replace("mail.google.com/mail/u/0/#search", "mail.google.com/mail/u/0/#search")
    controls.FRONT.update(page=page, title="A page")
    check(f"{first} > {then}", say(then), wanted)
CUT = "I don't press anything on TradingView, so nothing gets traded by accident."
for place, asked in {
    "page": {
        "I need directions to the Apple store": ("url", "https://www.google.com/maps/dir/?api=1&destination=apple+store"), "Go to Chick-fil-A and get the menu": ("url", f"{GOOGLE}chick+fil+a+menu"), "Pull up the Chick-fil-A menu": ("url", f"{GOOGLE}chick+fil+a+menu"), "Open my notes from yesterday": ("app", "Notes"),
        "Type sounds good thanks": ("type", "sounds good thanks"), "Type see you then, thanks": ("type", "see you then, thanks"), "Pull up Gmail thanks": ("url", MAIL), "Open Notes please and thank you": ("app", "Notes"),
    },
    "chart": {
        "Nah go back to what I had before": ("tab", ("back", [], None)), "Go back to what I had": ("tab", ("back", [], None)), "How'd it do last week": ("look", "How'd it do last week"), "How did this do yesterday": ("look", "How did this do yesterday"),
        "Pull this up on the 1 2 and 5": ("urls", [f"{CLOSE_UP}&interval={n}" for n in (1, 2, 5)]), "Pull this up on the 1, 2 and 5": ("urls", [f"{CLOSE_UP}&interval={n}" for n in (1, 2, 5)]), "Go to the 15": ("url", f"{CLOSE_UP}&interval=15"),
    },
    "amazon": {"Nothing over 50": ("url", f"{AMAZON}golf+balls+under+50"), "No more than 50": ("url", f"{AMAZON}golf+balls+under+50"), "Nothing over 50 bucks": ("url", f"{AMAZON}golf+balls+under+%2450")},
    "gmail": {
        "Write back sounds good thanks": each(("press", ("reply", "button")), ("type", "Sounds good thanks")), "Reply and say sounds good thanks": each(("press", ("reply", "button")), ("type", "Sounds good thanks")), "Find the one with the PDF from Katie": ("url", f"{MAIL}/mail/u/0/#search/filename%3Apdf+from%3AKatie"),
        "Emails from Katie with a PDF": ("url", f"{MAIL}/mail/u/0/#search/filename%3Apdf+from%3AKatie"),
    },
    "google": {"Nah that's not it, search Blue Heron Advisors Denver": ("url", f"{GOOGLE}Blue+Heron+Advisors+Denver"), "Not that, look up Blue Heron Advisors": ("url", f"{GOOGLE}Blue+Heron+Advisors")},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)
for place, asked in {
    "page": {"Who won the Ryder Cup": ("url", f"{GOOGLE}Who+won+the+Ryder+Cup"), "When is the Ryder Cup": ("url", f"{GOOGLE}when+is+the+Ryder+Cup"), "Google Maps to Bethpage": ("url", "https://www.google.com/maps/dir/?api=1&destination=Bethpage"), "Maps to Bethpage": ("url", "https://www.google.com/maps/dir/?api=1&destination=Bethpage"), "Go to golf": ("part", "golf")},
    "youtube home": {"Look for Bob Does Sports": ("url", f"{TUBE}Bob+Does+Sports")},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)
HOTELS = "https://www.google.com/travel/search?q="
for first, then, wanted in (
    ("Find me a hotel in Nashville for next weekend", "Cheaper ones", ("url", f"{HOTELS}cheap+hotels+in+Nashville+next+weekend")), ("Find me a hotel in Nashville for next weekend", "Something cheaper", ("url", f"{HOTELS}cheap+hotels+in+Nashville+next+weekend")), ("Find me a hotel in Nashville for next weekend", "Show me nicer ones", ("url", f"{HOTELS}luxury+hotels+in+Nashville+next+weekend")),
    ("Find me a hotel in Nashville for next weekend", "Show me the map", ("url", f"{AROUND}hotels+in+Nashville")), ("Find me a hotel in Nashville for next weekend", "Show them on a map", ("url", f"{AROUND}hotels+in+Nashville")),
    ("Start a timer for ten minutes", "Cancel it", ("timers", ("cancel", "<last>"))), ("Start a timer for ten minutes", "Never mind, cancel that", ("timers", ("cancel", "<last>"))), ("Remind me to call the bank at noon", "Change it to one", ("reminder moved", ("Call the bank", noon.replace(day=datetime_now.day, month=datetime_now.month, year=datetime_now.year), "Call the bank", noon.replace(day=datetime_now.day, month=datetime_now.month, year=datetime_now.year, hour=13)))),
    ("Show me the Nasdaq futures on the 15", "Five", ("url", f"{CHART}CME_MINI%3ANQ1%21&interval=5")), ("Show me the Nasdaq futures on the 15", "One minute", ("url", f"{CHART}CME_MINI%3ANQ1%21&interval=1")), ("Show me the Nasdaq futures on the 15", "Thirty", ("url", f"{CHART}CME_MINI%3ANQ1%21&interval=30")),
):
    if "at noon" in first and datetime_now.hour >= 11:
        continue
    at("page")
    did = say(first)
    controls.FRONT.update(page=did[1] if did[0] == "url" else controls.FRONT["page"], title="NQ1! 21,000.00 \u25b2 +0.10% Unnamed" if did[0] == "url" and "tradingview" in did[1] else "A page")
    check(f"{first} > {then}", say(then), wanted)
at("page")
check("One minute, with no chart", say("One minute"), ("nothing yet", None))
for text in ("Put subject as weekly update", "Put the subject as weekly update", "Put the subject line as weekly update"):
    at("page")
    controls.FRONT.update(page="https://mail.google.com/mail/u/0/#inbox?compose=new", title="Inbox - Gmail")
    check(f"[an email] {text}", say(text), ("fill", ("subject", "Weekly update", True)))
for first, then, wanted in (("Pull up gold", "The news on it", ("url", f"{GOOGLE}gold+prices&tbm=nws")), ("Pull up silver", "Show me the news on it", ("url", f"{GOOGLE}silver+prices&tbm=nws")), ("Pull up Nvidia", "The news on it", ("url", "https://finance.yahoo.com/quote/NVDA/news/"))):
    at("page")
    did = say(first)
    onward.heard(first, did)
    controls.FRONT.update(page=did[1], title=f"{did[1].split('%3A')[-1].split('=')[-1]} 100.00 \u25b2 +1.00% Unnamed")
    check(f"{first} > {then}", say(then), wanted)
at("page")
did = say("Find me a coffee shop in Denver that's open right now")
check("open now, in a place he named", did, ("url", f"{AROUND}coffee+shop+in+Denver+open+now"))
onward.heard("Find me a coffee shop in Denver that's open right now", did)
controls.FRONT.update(page="https://www.google.com/maps/search/coffee+shop+in+Denver+open+now/@39.7,-104.9,13z", title="coffee shop in Denver open now - Google Maps")
for text, wanted in {"What time does it close": ("spot", ("closes", "", 1)), "How do I get there": ("click", ("", 1, "", 0, "directions"))}.items():
    check(f"a list of places in Denver > {text}: the one at the top, and not Denver", commands.parse(text), wanted)
at("page")
for text in ("Look up hotels in Nashville", "Pull up gold"):
    did = say(text)
    onward.heard(text, did)
    controls.FRONT.update(page=did[1], title="GOLD 4,300.00 \u25b2 +1.00% Unnamed" if "tradingview" in did[1] else "A page")
check("Nashville, then gold > the news on it", say("The news on it"), ("url", f"{GOOGLE}gold+prices&tbm=nws"))
at("page")
say("Take a screenshot"), say("Open it")
check("a screenshot > Open it > Send it to Katie", say("Send it to Katie"), each(("copy newest", "screenshot"), ("text", ("Katie", "<picture>"))))
for app, page in (("com.apple.iCal", ""), (WEB, "https://calendar.google.com/calendar/u/0/r/week")):
    at("page")
    controls.FRONT.update(app=app, page=page, title="Calendar", name="Calendar" if not page else "Safari")
    got = say("Add golf on Saturday at 9")
    check(f"[calendar {page[:12]}] Add golf on Saturday at 9", bool(got and got[0] == "event" and got[1][1].startswith(CAL + f"{saturday:%Y%m%d}T090000")) or got, True)
    for text in ("Go to next week", "Next week"):
        got = say(text)
        check(f"[calendar {page[:12]}] {text}", bool(got) and got[0], "in app")
for place, asked in {
    "page": {"Pull up Tesla and Apple": ("urls", [f"{CHART}TSLA", f"{CHART}AAPL"]), "Show me Apple and Microsoft": ("urls", [f"{CHART}AAPL", f"{CHART}MSFT"]), "Open Amazon and Walmart": each(("url", "https://www.amazon.com"), ("url", "https://www.walmart.com")), "Find me a coffee shop that's open right now": ("url", f"{AROUND}coffee+shop+near+me+open+now"), "Find me a coffee shop open right now": ("url", f"{AROUND}coffee+shop+near+me+open+now")},
    "chart": {"What's going on with this": ("look", "What's going on with this"), "Yo is this bullish": ("look", "is this bullish")},
    "amazon": {"How much is the first one": each(("click", ("", 1, "")), ("fact", ("price", 0, "How much is the first one"))), "Open the second one and tell me how much it is": each(("click", ("", 2, "")), ("fact", ("price", 0, "how much it is"))), "How much is the second one": each(("click", ("", 2, "")), ("fact", ("price", 0, "How much is the second one")))},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)
at("spots")
check("[spots] How far is the second one and when does it close: the second one's", say("How far is the second one and when does it close"), None)
at("chart")
check("[chart] Bro what's going on with this thing", (say("Bro what's going on with this thing") or [None])[0], "look")
for text, wanted in {"How do I get there": ("click", ("", 1, "", 0, "directions")), "Get me the number for it": ("spot", ("number", "", 1)), "What's the number": ("spot", ("number", "", 1)), "What time does it close": ("spot", ("closes", "", 1))}.items():
    at("spots")
    check(f"[spots] {text}", say(text), wanted)

# what you dictate stays the way you said it, to the last word
for text, wanted in {
    "Text Casey I'll let you know": ("text", ("Casey", "I'll let you know")), "Text mom let me know if you need anything, I'll let you know too": ("text", ("mom", "Let me know if you need anything, I'll let you know too")), "Type I'll let you know": ("type", "I'll let you know"), "Type thanks for the help, I'll open it tomorrow and let you know": ("type", "thanks for the help, I'll open it tomorrow and let you know"),
    "Type I need this right now": ("type", "I need this right now"), "Type I need this real quick": ("type", "I need this real quick"), "Text Casey can you get milk for me": ("text", ("Casey", "Can you get milk for me")), "Text mom call me please": ("text", ("mom", "Call me please")), "Text mom I'm on my way please": ("text", ("mom", "I'm on my way")), "Text Casey happy birthday for me": ("text", ("Casey", "Happy birthday")),
    "Type hey Keith, just wanted to follow up on the website, let me know if you have any questions": ("type", "hey Keith, just wanted to follow up on the website, let me know if you have any questions"), "Type hey Keith, just wanted to follow up on the website": ("type", "hey Keith, just wanted to follow up on the website"), "Type I'll see you at Starbucks": ("type", "I'll see you at Starbucks"), "Type let's meet at Target": ("type", "let's meet at Target"),
    "Text Casey hey are we still on for tonight question mark": ("text", ("Casey", "Hey are we still on for tonight?")), "Type are you coming question mark": ("type", "are you coming?"), "Type congrats exclamation point": ("type", "congrats!"), "Type thanks for the help comma see you soon": ("type", "thanks for the help, see you soon"), "Type the audit is done period": ("type", "the audit is done."), "Type it resets after the outcome period": ("type", "it resets after the outcome period"),
    "Text Casey the market is crazy today": ("text", ("Casey", "The market is crazy today")), "Text Casey Nvidia is up five percent": ("text", ("Casey", "Nvidia is up five percent")), "Text mom my flight is delayed": ("text", ("mom", "My flight is delayed")), "Text mom on my way": ("text", ("mom", "On my way")), "Text mom at the store": ("text", ("mom", "At the store")),
    "Text Casey when are you coming": ("text", ("Casey", "When are you coming")), "Text Casey if you want we can go to the beach": ("text", ("Casey", "If you want we can go to the beach")), "Text Casey Smith I'm here": ("text", ("Casey Smith", "I'm here")), "Text Casey about the party": None, "Text Casey the link to this and then close it": None, "Text Casey the door is open": ("text", ("Casey", "The door is open")), "Text Casey the memo": None,
    "Text Casey the chart looks good": ("text", ("Casey", "The chart looks good")), "Text Casey Tuesday works for me": ("text", ("Casey", "Tuesday works for me")), "Text Casey Happy new year": ("text", ("Casey", "Happy new year")), "Text Casey delete that picture please": ("text", ("Casey", "Delete that picture please")), "Type check your email": ("type", "check your email"), "Type the code is 4521": ("type", "the code is 4521"),
    "Text Casey Smith happy birthday": ("text", ("Casey Smith", "Happy birthday")), "Text Casey you know what I mean": ("text", ("Casey", "You know what I mean")), "Write down 3 things, eggs, milk and bread": ("note", "3 things, eggs, milk and bread"), "Write down eggs, milk and bread": ("note", "Eggs, milk and bread"), "Type candles into Chewy": None,
}.items():
    at("page")
    got = say(text)
    check(f"word for word: {text}", got if wanted else bool(got) and got[0] in ("type", "text"), wanted if wanted else False)
for place, text, wanted in (
    ("page", "Make a note, call the bank tomorrow", ("note", "Call the bank tomorrow")), ("page", "Make a note, call me when you can", ("note", "Call me when you can")), ("page", "New note, call it packing list", ("note", "Packing list")), ("gmail", "Write back wait for me", each(("press", ("reply", "button")), ("type", "Wait for me"))),
    ("an email", "In the message say I'll search for it when I get home", ("fill", ("message", "I'll search for it when I get home.", False))), ("an email", "In the message say open the door and play some music", ("fill", ("message", "Open the door and play some music.", False))),
):
    at("gmail" if place == "an email" else place)
    if place == "an email":
        controls.FRONT.update(page="https://mail.google.com/mail/u/0/#inbox?compose=new", title="Inbox - Gmail")
    check(f"word for word: [{place}] {text}", say(text), wanted)
at("gmail")
check("word for word: [gmail] reply saying I'll let you know", say("Reply saying I'll let you know"), each(("press", ("reply", "button")), ("type", "I'll let you know")))

# the last few
for text, wanted in {
    "What's moving today": ("url", "https://finance.yahoo.com/markets/stocks/gainers/"), "Any Fed speakers today": ("url", "https://www.forexfactory.com/calendar?day=today"), "Is there any Fed news today": ("url", "https://www.forexfactory.com/calendar?day=today"), "Look up the answer to this": None, "What's the answer to this": None,
    "Look up Taylor Swift tickets in Charlotte": ("url", f"{GOOGLE}Taylor+Swift+tickets+in+Charlotte"), "Look up Taylor Swift tickets": ("url", f"{GOOGLE}Taylor+Swift+tickets"), "How much is gas around here": each(("url", f"{AROUND}gas+prices+near+me"), ("spot", ("best", "cheapest", 0))), "How much is gas in Denver": each(("url", f"{AROUND}gas+prices+in+Denver"), ("spot", ("best", "cheapest", 0))), "How much does gas cost in Atlanta": each(("url", f"{AROUND}gas+prices+in+Atlanta"), ("spot", ("best", "cheapest", 0))), "How much is a gas grill": ("url", f"{GOOGLE}gas+grill&udm=28"), "Cheap gas": each(("url", f"{AROUND}cheap+gas+near+me"), ("spot", ("best", "cheapest", 0))), "Find me cheap gas": each(("url", f"{AROUND}cheap+gas+near+me"), ("spot", ("best", "cheapest", 0))), "Find the cheapest gas in Aurora": each(("url", f"{AROUND}cheap+gas+in+Aurora"), ("spot", ("best", "cheapest", 0))), "What are gas prices like in Denver": each(("url", f"{AROUND}gas+prices+in+Denver"), ("spot", ("best", "cheapest", 0))), "How are gas prices": each(("url", f"{AROUND}gas+prices+near+me"), ("spot", ("best", "cheapest", 0))), "Gas prices in Denver": each(("url", f"{AROUND}gas+prices+in+Denver"), ("spot", ("best", "cheapest", 0))), "I need gas": ("url", f"{AROUND}gas+stations+near+me"), "I need to get gas": ("url", f"{AROUND}gas+stations+near+me"), "What is gasoline": None, "Track my package": ("url", "https://www.amazon.com/gp/css/order-history"),
    "Never mind": ("answer", ("say", "Okay.")), "Never mind then": ("answer", ("say", "Okay.")), "Forget it": ("answer", ("say", "Okay.")), "Actually never mind, open Gmail instead": ("url", MAIL), "Never mind, pull up Nvidia": ("url", f"{CHART}NVDA"), "Hmm, actually forget it, pull up Nvidia": ("url", f"{CHART}NVDA"), "Forget that, go to Gmail": ("url", MAIL), "Show me my screen time": ("settings", "com.apple.Screen-Time-Settings.extension"),
    "What's 21950 minus 21900 times 2": ("answer", ("say", "100, in the order you said it. Multiplying first, it's -21,850.")), "What's 5 plus 3 times 2": ("answer", ("say", "11")),
}.items():
    at("page")
    check(text, say(text), wanted)

for text in ("Skip this song and like the next one",):
    at("page")
    got = say(text)
    check(f"but that's another thing to do: {text}", got is None or got[0] == "steps", True)

# "...and tell me which one's the best": a question about what the first part brings up
COFFEE, PIZZA = ("url", f"{AROUND}coffee+shops+near+me"), ("url", f"{AROUND}pizza+place+near+me")
for text, wanted in {
    "Find coffee shops near me and tell me which one has the best reviews": each(COFFEE, ("spot", ("best", "rated", 0))), "Find coffee shops near me and see which one has the best reviews": each(COFFEE, ("spot", ("best", "rated", 0))), "Find coffee shops near me and let me know which ones are open": each(COFFEE, ("spot", ("ones open", "", 0))),
    "Find coffee shops near me and tell me the best one": each(COFFEE, ("spot", ("best", "rated", 0))), "Find gas stations near me and tell me which one is the cheapest": each(("url", f"{AROUND}gas+stations+near+me"), ("spot", ("best", "cheapest", 0))),
    "Find a pizza place near me and tell me what time it closes": each(PIZZA, ("spot", ("closes", "", 1))), "Find a pizza place near me and see if it's open": each(PIZZA, ("spot", ("open", "", 1))), "Find a pizza place near me and tell me if they're open": each(PIZZA, ("spot", ("ones open", "", 0))), "Find a pizza place near me and give me the number": each(PIZZA, ("spot", ("number", "", 1))),
    "Yo find a pizza place near me and like tell me if it's any good": each(PIZZA, ("spot", ("stars", "", 1))),
    "Search Amazon for golf balls and tell me how much the first one is": each(("url", f"{AMAZON}golf+balls"), ("click", ("", 1, "")), ("fact", ("price", 0, "how much is the first one"))), "Search Amazon for putters and tell me which one has the best reviews": ("url", f"{AMAZON}putters&s=review-rank"), "Search Amazon for putters and tell me the cheapest one": ("url", f"{AMAZON}putters&s=price-asc-rank"),
    "Find a coffee shop near me, see if it's open, and get me directions": each(("url", f"{AROUND}coffee+shop+near+me"), ("spot", ("open", "", 1)), ("click", ("", 1, "", 0, "directions"))), "Find a golf course near me and tell me how far it is": each(("url", f"{AROUND}golf+course+near+me"), ("click", ("", 1, "", 0, "directions"))),
    "Find me a sushi place near me and tell me if they take reservations": each(("url", f"{AROUND}sushi+place+near+me"), ("spot", ("has", "reservations", 1))), "Find an urgent care near me and tell me if it's open and how far it is": each(("url", f"{AROUND}urgent+care+near+me"), ("spot", ("open", "", 1)), ("click", ("", 1, "", 0, "directions"))),
    "Find coffee shops near me and tell me their names": each(COFFEE, ("spot", ("names", "", 0))), "Find a car wash near me and check the reviews": each(("url", f"{AROUND}car+wash+near+me"), ("spot", ("stars", "", 1))), "What's the closest coffee shop and is it open": each(("url", f"{AROUND}coffee+shop+near+me"), ("spot", ("open", "", 1))),
    "Is there a Costco near me and is it open": each(("url", f"{AROUND}costco+near+me"), ("spot", ("open", "", 1))), "Where's the closest coffee shop and how do I get there": each(("url", f"{AROUND}coffee+shop+near+me"), ("click", ("", 1, "", 0, "directions"))), "Pull up Costco and tell me if it's open": each(("url", f"{AROUND}costco+near+me"), ("spot", ("open", "", 1))),
    "How much is gas right now and how do I get to the cheapest one": each(("url", f"{AROUND}gas+prices+near+me"), ("spot", ("best", "cheapest", 0)), ("click", ("best cheapest", 0, "", 0, "directions"))), "How much is gas at Costco": each(("url", f"{AROUND}Costco+gas+prices+near+me"), ("spot", ("best", "cheapest", 0))),
    "Look up the weather in Denver and tell me if it's going to rain": ("url", f"{GOOGLE}the+weather+in+Denver"),
    "Find coffee shops near me and tell me which one is the best and if it's open": each(COFFEE, ("spot", ("best", "rated", 0)), ("spot", ("open", "", "<that one>"))), "Find coffee shops near me, tell me which one has the best reviews and how do I get there": each(COFFEE, ("spot", ("best", "rated", 0)), ("click", ("best rated", 0, "", 0, "directions"))),
    "Open my notes, find the one about golf and read it to me": None,
    "Find coffee shops near me and tell me about their history": None, "Go to CNBC and tell me the top story": None, "Look up golf tips and tell me what you think": None, "Find a pizza place near me and tell me a joke": None,
    "How much is gas": each(("url", f"{AROUND}gas+prices+near+me"), ("spot", ("best", "cheapest", 0))), "Who has the cheapest gas": each(("url", f"{AROUND}cheap+gas+near+me"), ("spot", ("best", "cheapest", 0))), "Where's the cheapest gas around here": each(("url", f"{AROUND}cheap+gas+near+me"), ("spot", ("best", "cheapest", 0))),
}.items():
    at("page")
    check(text, say(text), wanted)
for text, wanted in {
    "Is it open": ("spot", ("open", "", 1)), "Is it open right now": ("spot", ("open", "", 1)), "Tell me what time it closes": ("spot", ("closes", "", 1)), "Is it any good": ("spot", ("stars", "", 1)), "Does it have outdoor seating": ("spot", ("has", "outdoor seating", 1)), "How expensive is it": ("spot", ("price", "", 1)), "What's the address": ("spot", ("address", "", 1)),
    "Call it": ("spot", ("call", "", 1)), "Call them": ("spot", ("call", "", 1)), "Show me the menu": ("spot", ("menu", "", 1)), "How far is it": ("click", ("", 1, "", 0, "directions")), "Are they open": ("spot", ("ones open", "", 0)), "Are they any good": ("spot", ("best", "rated", 0)), "Tell me the best one": ("spot", ("best", "rated", 0)), "Tell me the cheapest one": ("spot", ("best", "cheapest", 0)),
}.items():
    at("page")
    did = say("Find me a pizza place near me")
    onward.heard("Find me a pizza place near me", did)
    controls.FRONT.update(page=did[1], title="pizza place near me - Google Maps")
    check(f"a list of pizza places > {text}", say(text), wanted)

for text, wanted in {"Which one's the cheapest and is it open right now": each(("spot", ("best", "cheapest", 0)), ("spot", ("open", "", "<that one>"))), "Which one has the best reviews, and is it open right now": each(("spot", ("best", "rated", 0)), ("spot", ("open", "", "<that one>"))), "Which one has the best reviews and is the first one open": each(("spot", ("best", "rated", 0)), ("spot", ("open", "", 1)))}.items():
    at("spots")
    check(f"a list is up > {text}", say(text), wanted)

# one more list, the first time through
DENTIST = f"{CAL}20270112T140000"
for text, wanted in {
    "Remind me in like an hour to eat lunch": ("timer", (3600, "eat lunch")), "Remind me in about an hour to eat lunch": ("timer", (3600, "eat lunch")), "Remind me in like 20 minutes to check the oven": ("timer", (1200, "check the oven")), "Scroll down like two times": ("scroll", ("down", 2.0)),
    "Open my notes and search for newsletter": ("find note", "newsletter"), "Convert 90 kilometers an hour to miles an hour": ("answer", ("say", "55.92 miles an hour")), "Convert 60 miles per hour to kilometers per hour": ("answer", ("say", "96.56 kilometers an hour")), "How fast is 100 kilometers an hour in miles an hour": ("answer", ("say", "62.14 miles an hour")),
    "Pull up the scorecard for Harbour Town": ("url", f"{GOOGLE}the+scorecard+for+Harbour+Town"), "Show me the course map for Harbour Town": ("url", f"{GOOGLE}the+course+map+for+Harbour+Town"), "What's the forecast for Saturday morning": ("app", "Weather"), "How much storage do I got left": ("answer", ("storage", "")), "How much time do I got left on the timer": ("timers", "left"),
    "Show me the earnings calendar for next week": ("url", f"{GOOGLE}earnings+calendar+next+week"), "What earnings are coming up next week": ("url", f"{GOOGLE}earnings+calendar+next+week"), "Start a new chat with you and ask what's a good opening line for a cold email": ("new chat", "What's a good opening line for a cold email"),
    "Type this is a test period new line this is another line": ("type", "this is a test.\nthis is another line"), "Type buy milk new line call the bank": ("type", "buy milk\ncall the bank"), "Type this looks good to me": ("type", "this looks good to me"), "Type this in the box": each(("press", ("box", "field")), ("type", "this")),
    "Look up Topgolf and give me their number": each(("url", f"{AROUND}Topgolf+near+me"), ("spot", ("number", "", 1))), "Go to YouTube and put on something about Warren Buffett": ("url", f"{TUBE}Warren+Buffett"), "Put on something about golf": ("url", f"{TUBE}golf"),
}.items():
    at("page")
    check(text, say(text), wanted)
for text in ("Add a dentist appointment on January 12th at 2 in the afternoon", "Add a dentist appointment January 12th at 2"):
    at("page")
    got = say(text)
    check(text, bool(got and got[0] == "event" and got[1][0] == "Dentist appointment" and "0112T140000" in got[1][1]) or got, True)
at("notes")
got = say("Search for newsletter")
check("in Notes: Search for newsletter", got and (got[0], got[1][0], got[1][2][-1]), ("in app", "Notes", "newsletter"))

# sites and apps, and one thing after another
FOREX, DRIVE = "https://www.forexfactory.com/calendar?", "https://drive.google.com/drive/search?q="
monday = datetime_now + timedelta(days=(7 - datetime_now.weekday()) % 7)
wednesday = datetime_now + timedelta(days=(2 - datetime_now.weekday()) % 7)
its_day = lambda day: f"day={day:%b}{day.day}.{day.year}".lower()
for text, wanted in {
    "Find finance internships on LinkedIn in Boston": ("url", "https://www.linkedin.com/jobs/search/?keywords=finance+internship&location=Boston"), "Find finance internships in Boston on LinkedIn": ("url", "https://www.linkedin.com/jobs/search/?keywords=finance+internship&location=Boston"), "Open Canva and search for LinkedIn banners": ("url", "https://www.canva.com/templates/?query=LinkedIn+banners"),
    "Can you start automatically when I turn my Mac on": ("at login", True), "Scroll all the way down then back up": each(("scroll", ("down", "end")), ("scroll", ("up", "end"))), "Scroll to the bottom and then back up to the top": each(("scroll", ("down", "end")), ("scroll", ("up", "end"))),
    "What news is coming out Monday": ("url", FOREX + its_day(monday)), "Any red folder news on Wednesday": ("url", FOREX + its_day(wednesday)), "What's on the economic calendar Monday": ("url", FOREX + its_day(monday)), "Any red folder news tomorrow": ("url", FOREX + "day=tomorrow"),
    "Go to Forex Factory and show me only the red folder stuff": ("url", FOREX + "week=this"), "Pull up X and see what people are saying about Nvidia": ("url", "https://x.com/search?q=%24NVDA"), "See what people are saying about Nvidia on X": ("url", "https://x.com/search?q=%24NVDA"), "See what people are saying about the Fed on Reddit": ("url", "https://www.reddit.com/search/?q=the+Fed"),
    "Go to Yahoo Finance and pull up the chart for Apple": ("url", "https://finance.yahoo.com/quote/AAPL/"), "Check my spam folder": ("url", "https://mail.google.com/mail/u/0/#spam"), "Go to my spam": ("url", "https://mail.google.com/mail/u/0/#spam"), "Open my drafts": ("url", "https://mail.google.com/mail/u/0/#drafts"),
    "Start a new email to Keith with the subject website update": each(("email to", "Keith"), ("fill", ("subject", "Website update", True))), "Start a new email to Casey subject golf Saturday and say you in for 9": each(("email to", "Casey"), ("fill", ("subject", "Golf Saturday", True)), ("fill", ("message", "You in for 9.", False))), "Go to Yahoo Finance, look up SoFi and show me the chart": ("url", "https://finance.yahoo.com/chart/SOFI"), "Email Keith, subject website update": each(("email to", "Keith"), ("fill", ("subject", "Website update", True))),
    "Open Google Docs and pull up my cover letter": ("url", DRIVE + "cover+letter"), "Find my cover letter in Google Docs": ("url", DRIVE + "cover+letter"), "Find a good steakhouse in downtown Denver": ("url", f"{AROUND}steakhouse+in+downtown+Denver"),
    "Add eggs milk and chicken to my grocery list": ("list", ("add", "grocery", ["Eggs", "Milk", "Chicken"])), "Add peanut butter ice cream and eggs to my grocery list": ("list", ("add", "grocery", ["Peanut butter ice cream", "Eggs"])), "Add chocolate milk to my grocery list": ("list", ("add", "grocery", ["Chocolate milk"])), "Add bananas bread and milk to the grocery list": ("list", ("add", "grocery", ["Bananas", "Bread", "Milk"])),
    "What's my max loss if I'm long ES at 7000 with a stop at 6990": ("answer", ("say", "Down $500. That's 10 points on 1 ES, at $50 a point.")), "If I'm long ES at 7000 with a stop at 6990 how much am I risking": ("answer", ("say", "Down $500. That's 10 points on 1 ES, at $50 a point.")), "How much am I risking long 2 ES from 7000 with a stop at 6990": ("answer", ("say", "Down $1,000. That's 10 points on 2 ES, at $50 a point.")),
}.items():
    at("page")
    check(text, say(text), wanted)
for text in ("Click the reddit one", "Open the Reddit one", "Go to the reddit one"):
    at("google")
    got = say(text)
    check(f"[google] {text}", got and (got[0], got[1][0].lower()), ("click", "reddit"))
LINKEDIN = "https://www.linkedin.com/search/results/"
for first, then, wanted in (
    ("Go to my GitHub", "Open the shannon one", ("click", ("shannon", 0, ""))), ("Play the new Morgan Wallen album", "What's this one called", ("playing", None)), ("Play the new Morgan Wallen album", "Who is this", ("playing", None)), ("Search LinkedIn for financial advisors in Denver", "Only people", ("url", f"{LINKEDIN}people/?keywords=financial+advisors+in+Denver")),
    ("Search LinkedIn for financial advisors in Denver", "Just companies", ("url", f"{LINKEDIN}companies/?keywords=financial+advisors+in+Denver")), ("Search LinkedIn for buffer ETFs", "Show me posts", ("url", f"{LINKEDIN}content/?keywords=buffer+ETFs")),
    ("Find wealth management jobs in Charlotte", "Only remote", ("url", f"{GOOGLE}remote+wealth+management+jobs+in+Charlotte&udm=8")), ("Find wealth management jobs in Charlotte", "Remote ones", ("url", f"{GOOGLE}remote+wealth+management+jobs+in+Charlotte&udm=8")), ("Find wealth management jobs in Charlotte", "Posted this week", ("url", f"{GOOGLE}wealth+management+jobs+in+Charlotte+posted+this+week&udm=8")),
    *(("Go to LinkedIn and search for wealth management internships", then, ("url", f"https://www.linkedin.com/jobs/search/?keywords=wealth+management+internship&{more}")) for then, more in {"Only remote ones": "f_WT=2", "Just remote": "f_WT=2", "From the last 24 hours": "f_TPR=r86400", "Posted this week": "f_TPR=r604800", "Full time": "f_JT=F", "Only entry level": "f_E=2"}.items()),
    *(("Search Indeed for finance internships in Atlanta", then, ("url", f"https://www.indeed.com/jobs?{more}")) for then, more in {"Only remote": "q=remote+finance+internship&l=Atlanta", "Posted this week": "q=finance+internship&l=Atlanta&fromage=7", "From the last 24 hours": "q=finance+internship&l=Atlanta&fromage=1"}.items()),
    ("Look up how to get into wealth management", "What about YouTube", ("url", f"{TUBE}how+to+get+into+wealth+management")), ("Set a price alert for 22000 on NQ", "And one at 21500", ("price watch", ("set", "CME_MINI:NQ1!", "NQ", [("hits", "21500")]))), ("Set a price alert for 22000 on NQ", "And another one for 21500", ("price watch", ("set", "CME_MINI:NQ1!", "NQ", [("hits", "21500")]))),
):
    at("page")
    did = say(first)
    onward.heard(first, did)
    if did and did[0] == "url":
        controls.FRONT.update(page=did[1], title="A page")
    check(f"{first} > {then}", say(then), wanted)

# and another, all over the place
NQ = "CME_MINI%3ANQ1%21"
a_week_later = datetime_now + timedelta(days=(1 - datetime_now.weekday()) % 7 + 7)
for text, wanted in {
    "Show me the daily on IonQ and then the weekly": ("urls", [f"{CHART}IONQ&interval=D", f"{CHART}IONQ&interval=W"]), "Can you pull up my charts real quick I wanna see what NQ is doing": ("url", CHART + NQ), "Pull up my charts I want to see NQ": ("url", CHART + NQ), "Pull up my charts, I wanna see gold": ("url", CHART + "TVC%3AGOLD"),
    "Who's winning the Rose Bowl": ("url", f"{GOOGLE}Who%27s+winning+the+Rose+Bowl"), "Who won the Rose Bowl": ("url", f"{GOOGLE}Who+won+the+Rose+Bowl"), "Who won the Masters": ("url", f"{GOOGLE}Who+won+the+Masters"), "What's the closest Starbucks that's open": ("url", f"{AROUND}Starbucks+near+me+open+now"), "Coffee shops near me open now": ("url", f"{AROUND}Coffee+shops+near+me+open+now"),
    "Find me a pharmacy that's still open": ("url", f"{AROUND}pharmacy+near+me+open+now"), "If I make 15 percent a year on 10000 dollars for 10 years what do I have": ("answer", ("say", "$40,456. That's $30,456 of growth.")), "What's the date a week from Tuesday": ("answer", ("say", f"Tuesday, {a_week_later:%B} {a_week_later.day}")),
    "How much does a Scotty Cameron cost": ("url", f"{GOOGLE}how+much+is+a+Scotty+Cameron"), "Who won World War 2": None, "Who's winning the AI race": None,
}.items():
    at("page")
    check(text, say(text), wanted)
at("page")
did = say("Find somewhere to eat lunch")
onward.heard("Find somewhere to eat lunch", did)
controls.FRONT.update(page=did[1], title="restaurants near me - Google Maps")
check("somewhere to eat > How far", say("How far"), ("click", ("", 1, "", 0, "directions")))

# in Claude's chat, these are for Claude
for text in ("Never mind", "Forget it", "Don't worry about it", "What's moving today", "Where's my package", "How much is gas", "How much is gas around here", "How much is gas in Denver"):
    at("claude")
    check(f"in Claude's chat: {text}", say(text), None)

print(f"{checked} requests with several things in them checked, {wrong} wrong")
sys.exit(bool(wrong))
