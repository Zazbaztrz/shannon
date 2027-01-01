"""Requests she had never seen, tried once to get an honest number, and kept here so the ones she missed stay fixed. Run: python3 test_fresh.py"""

import sys
import time
from datetime import date, timedelta

import commands
import controls
import following
import onward
import spotify
import tabs

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Spotify", "Safari", "Notes", "Mail", "Messages", "Reminders", "Calendar", "Finder", "Preview", "Photos", "Terminal", "Claude")}
WEB = "com.apple.Safari"
PLACES = {  # what's in front: (app, page, title)
    "chart": (WEB, "https://www.tradingview.com/chart/AbC/?symbol=NASDAQ%3AIONQ", "IONQ 34.00 \u25b2 +6.08% Unnamed"), "page": (WEB, "https://www.cnbc.com/2026/12/30/stocks.html", "Stocks rise"), "video": (WEB, "https://www.youtube.com/watch?v=abc", "How to Fix a Slice - YouTube"),
    "youtube": (WEB, "https://www.youtube.com/", "YouTube"), "gmail": (WEB, "https://mail.google.com/mail/u/0/#inbox", "Inbox (3) - Gmail"), "google": (WEB, "https://www.google.com/search?q=golf+courses+near+me", "golf courses near me - Google Search"), "amazon": (WEB, "https://www.amazon.com/s?k=golf+balls", "Amazon.com : golf balls"),
    "spotify": ("com.spotify.client", "", "Spotify Premium"), "maps": (WEB, "https://www.google.com/maps/dir/?api=1&destination=Savannah", "Savannah - Google Maps"), "notes": ("com.apple.Notes", "", "Notes"), "compose": (WEB, "https://mail.google.com/mail/u/0/#inbox?compose=new", "Inbox - Gmail"), "claude": ("com.anthropic.claudefordesktop", "", "Claude"), "downloads": ("com.apple.finder", "", "Downloads"), "desktop": ("com.apple.finder", "", "Desktop"),
    "my cart": (WEB, "https://www.amazon.com/gp/cart/view.html", "Amazon.com Shopping Cart"), "the good ones": (WEB, "https://www.amazon.com/s?k=golf+balls&rh=p_72%3A1248957011&dc&qid=17987&rnid=1248955011&ref=sr_nr_p_72_1", "Amazon.com : golf balls"),
}
CHART, MAIL, FOUND = "https://www.tradingview.com/chart/?symbol=", "https://mail.google.com/mail/u/0/#search/", "https://www.youtube.com/results?search_query="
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
    controls.FRONT.update(app=app, page=page, title=title, name="Finder" if "finder" in app else "Spotify" if "spotify" in app else "Notes" if "Notes" in app else "Safari" if page else "Claude")


def say(text):
    heard = commands.fix_words(text)
    action = commands.parse(heard)
    if action:
        following.did(heard, action)
    return action


def the_20th():
    today = date.today()
    day = today.replace(day=20)
    return day if day >= today else (today.replace(day=28) + timedelta(days=8)).replace(day=20)


def newest(name):
    return "video", ("newest", name)


for place, asked in {
    "chart": {
        "Run me over to the daily": ("url", f"{CHART}NASDAQ%3AIONQ&interval=D"), "Take it over to the weekly": ("url", f"{CHART}NASDAQ%3AIONQ&interval=W"), "Pull Tesla up next to it": ("two windows", [f"{CHART}NASDAQ%3AIONQ", f"{CHART}TSLA"]), "Put AMD beside this": ("two windows", [f"{CHART}NASDAQ%3AIONQ", f"{CHART}AMD"]),
    },
    "page": {
        "What's the fear and greed index at": ("url", "https://www.cnn.com/markets/fear-and-greed"), "How's fear and greed looking": ("url", "https://www.cnn.com/markets/fear-and-greed"), "Is there anything big coming out tomorrow": ("url", "https://www.forexfactory.com/calendar?day=tomorrow"), "Any big numbers coming out today?": ("url", "https://www.forexfactory.com/calendar?day=today"),
        "Get rid of the clutter on this page": ("browser", "reader"), "Clean up this article": ("browser", "reader"), "Hide the ads": ("browser", "reader"),
        "Share this on LinkedIn": ("url", "https://www.linkedin.com/sharing/share-offsite/?url=https%3A%2F%2Fwww.cnbc.com%2F2026%2F12%2F30%2Fstocks.html"), "Post this article on X": ("url", "https://twitter.com/intent/tweet?url=https%3A%2F%2Fwww.cnbc.com%2F2026%2F12%2F30%2Fstocks.html"), "Share it to Reddit": ("url", "https://www.reddit.com/submit?url=https%3A%2F%2Fwww.cnbc.com%2F2026%2F12%2F30%2Fstocks.html"),
        "Set a timer for the pizza, twelve minutes": ("timer", (720, "the pizza")), "How much time's left on that": ("timers", "left"), "What day's the 20th": ("answer", ("say", f"{the_20th():%A, %B} 20, {the_20th().year}")), "What's 15 percent of 2400": ("answer", ("say", "360")), "What's 7 percent of $250,000": ("answer", ("say", "$17,500.")),
        "Put on some Morgan Wallen": ("spotify", ("play", "Morgan Wallen", False)), "Play some country": ("spotify", ("play", "country", False)), "Throw on some jazz": ("spotify", ("play", "jazz", False)), "Play Last Night by Morgan Wallen": ("spotify", ("play", "Last Night by Morgan Wallen", False)), "Play some Drake": ("spotify", ("play", "Drake", False)),
        "Play the latest Good Good video": newest("Good Good"), "Play a video on how to hit a draw": ("url", f"{FOUND}how+to+hit+a+draw"),
    },
    "youtube": {"Play the newest Rick Shiels video": newest("Rick Shiels"), "Go to Rick Shiels' channel": ("url", f"{FOUND}Rick+Shiels"), "Put on some lofi beats": ("url", f"{FOUND}lofi+beats"), "Play some Morgan Wallen": ("url", f"{FOUND}Morgan+Wallen")},
    "gmail": {"Check if Casey emailed me": ("url", f"{MAIL}from%3ACasey"), "See if Kyle wrote back": ("url", f"{MAIL}from%3AKyle"), "Anything from the school?": ("url", f"{MAIL}from%3Aschool"), "Anything new from Indeed": ("url", f"{MAIL}from%3AIndeed"), "Check my mail for new email": ("url", "https://mail.google.com/mail/u/0/#inbox"), "Check my email for something from Fidelity": ("url", f"{MAIL}from%3AFidelity")},
    "google": {"Show me the map": ("url", "https://www.google.com/maps/search/?api=1&query=golf+courses+near+me"), "Just the ones open now": ("url", "https://www.google.com/search?q=golf+courses+near+me+open+now"), "Which ones are open right now?": ("url", "https://www.google.com/search?q=golf+courses+near+me+open+now")},
    "amazon": {"Sort these by price": ("url", "https://www.amazon.com/s?k=golf+balls&s=price-asc-rank"), "Cheapest first": ("url", "https://www.amazon.com/s?k=golf+balls&s=price-asc-rank"), "Sort by rating": ("url", "https://www.amazon.com/s?k=golf+balls&s=review-rank"), "Add the first one to my cart": ("steps", [("click", ("", 1, "")), ("press", ("add to cart", "button"))]), "Put the second one in my cart": ("steps", [("click", ("", 2, "")), ("press", ("add to cart", "button"))])},
    "claude": {"Shannon, put on some Morgan Wallen": ("spotify", ("play", "Morgan Wallen", False)), "Copy your last answer": ("copy answer", None), "Copy what you just said": ("copy answer", None), "Copy that answer": ("copy answer", None), "Hey can you rewrite that second paragraph so it sounds less stiff": None, "What do you think about that idea": None, "Put the answer in a table": None},
    "downloads": {"Open the newest one": ("newest", "download"), "Open the last one I downloaded": ("newest", "download")},
    "desktop": {"Open the newest one": None},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)

# the second list
ANY = object()


def sort_of(text, kind, has=""):
    got = say(text)
    check(f"[{place}] {text}", (bool(got) and got[0] == kind and has in str(got)) or got, True)


for place, asked in {
    "chart": {
        "Lose the RSI": ("refuse", "Remove"), "Switch it to candles": ("refuse", "chart types"), "Give me a heads up at 36.50": ("price watch", "[('hits', '36.50')]"), "Is this thing up or down today": ("answer", "up 6.08%"), "Pull the news up on this one": ("url", "finance.yahoo.com/quote/IONQ/news"), "Any idea when they report": ("url", "earnings"),
        "How far are we from thirty six": ("answer", "36 is $2 up from here, 5.9%"), "How close is it to 40": ("answer", "40 is $6 up"), "How much further to 34.50": ("answer", "$0.50 up from here"), "Hop over to Nvidia": ("url", "NVDA"), "Flip me over to the weekly": ("url", "interval=W"),
    },
    "page": {
        "Bump the text up a little": ("browser", "zoom in"), "Make the words bigger": ("browser", "zoom in"), "Shrink the font a bit": ("browser", "zoom out"), "Can you find out who wrote this": ("fact", "author"), "Do you know who wrote this": ("fact", "author"), "What's trending today": ("url", "trends.google.com/trending"),
        "What's it gonna be like out tomorrow morning": ("app", "Weather"), "How cold is it getting tonight": ("app", "Weather"), "How's it looking outside": ("app", "Weather"), "Close out of everything but this": ("browser", "close others"), "Close everything except this tab": ("browser", "close others"),
        "Crank the volume up": ("volume", "('by', "), "Knock the brightness down a notch": ("brightness", "-"), "Yank up my downloads": ("folder", "Downloads"), "Lemme see my reminders": ("app", "Reminders"), "Throw the lights on": None, "Pull Amazon up": ("url", "amazon.com"), "Go ahead and pull a chart of Nvidia up": ("url", "NVDA"),
    },
    "video": {"Crank it up to one and a half speed": ("video", "1.5"), "Bump it to double speed": ("video", "2"), "Slow it down to three quarter speed": ("video", "0.75")},
    "youtube": {"Click the one with the red thumbnail": ("look", "red thumbnail"), "Open the one with the guy in the blue hat": ("look", "blue hat")},
    "gmail": {"Write back sounds good see you then": ("steps", "('type', 'Sounds good see you then')"), "Reply saying I'll be there": ("steps", "('type', \"I'll be there\")"), "Reply to this and say thanks": ("steps", "('type', 'Thanks')"), "Reply to Kyle": None},
    "google": {"Try that again but for Savannah": ("url", "golf+courses+in+Savannah"), "What about Savannah": ("url", "golf+courses+in+Savannah"), "Same thing but in Hilton Head": ("url", "golf+courses+in+Hilton+Head")},
    "amazon": {"Only the ones with four stars and up": ("click", "4 Stars & Up"), "Is this on Walmart": ("url", "walmart.com/search?q=golf+balls"), "What about Target": ("url", "target.com"), "Under thirty bucks": ("url", "golf+balls+under+%2430"), "Just the white ones": ("url", "white")},
    "spotify": {"Play something like this": ("spotify", "similar"), "More like this": ("spotify", "similar"), "Go to the album": ("spotify", "('its', 'album'"), "Take me to the artist's page": ("spotify", "('its', 'artist'")},
    "maps": {"Zoom out a bit": ("browser", "zoom out"), "Zoom in on that": ("browser", "zoom in")},
}.items():
    for text, wanted in asked.items():
        at(place)
        if wanted:
            sort_of(text, *wanted)
        else:
            check(f"[{place}] {text}", say(text), None)

# the third list
for place, asked in {
    "page": {
        "Text Casey and ask what time class is": ("text", ("Casey", "What time is class?")), "Text Casey and ask if he's coming tonight": ("text", ("Casey", "Are you coming tonight?")), "Text my girlfriend and ask if she wants pizza": ("text", ("girlfriend", "Do you want pizza?")), "Text Casey asking when he gets home": ("text", ("Casey", "When do you get home?")),
        "Text Dad and ask where he is": ("text", ("Dad", "Where are you?")), "Text Casey and ask him to call me": ("text", ("Casey", "Can you call me?")), "Text Casey and ask how the interview went": ("text", ("Casey", "How did the interview go?")), "Ask Casey if he got my email": ("text", ("Casey", "Did you get my email?")), "Ask Casey what he wants for dinner": ("text", ("Casey", "What do you want for dinner?")),
        "Text Casey and ask him about the audit": None, "Text Casey what time is class": ("text", ("Casey", "What time is class")), "Text Casey and tell him I'm running late": ("text", ("Casey", "I'm running late")),
        "Copy this whole page": ("steps", [("key", "select all"), ("key", "copy")]), "Turn on some background music": ("spotify", ("play", "background music", False)), "Put on some music to study to": ("spotify", ("play", "music to study to", False)), "Find the PDF I downloaded yesterday": ("newest", "pdf"), "Put Spotify away": ("hide", "Spotify"), "Ring my phone": ("app", "FindMy"), "Where's my phone": ("app", "FindMy"),
        "Translate this to Spanish": None, "What's the spread on the Clemson game": ("url", "https://www.google.com/search?q=Clemson+game+spread"), "What are the odds on the Panthers game": ("url", "https://www.google.com/search?q=Panthers+game+odds"), "Open the trash": ("folder", ".Trash"),
        "What's the latest on the Fed": ("url", "https://www.google.com/search?q=Fed&tbm=nws"), "What did the Fed say today": ("url", "https://www.google.com/search?q=Fed&tbm=nws"),
    },
    "chart": {"Go to the yearly": ("url", f"{CHART}NASDAQ%3AIONQ&interval=12M"), "Stretch this out to the yearly": ("url", f"{CHART}NASDAQ%3AIONQ&interval=12M"), "Who's the CEO of this company": ("url", "https://www.google.com/search?q=IONQ+stock+CEO"), "Where'd we open today": ("look", "Where'd we open today"), "Put this on the other half of the screen": ("window", ("other side", None))},
    "gmail": {"Search for the receipt from Apple": ("url", f"{MAIL}receipt+from+Apple"), "Search for receipts": ("url", f"{MAIL}receipts"), "Look up flight confirmation": ("url", f"{MAIL}flight+confirmation"), "Google flight prices": ("url", "https://www.google.com/search?q=flight+prices"), "Attach a file": ("press", ("attach files", "button"))},
    "google": {"Show me videos instead": ("url", "https://www.google.com/search?q=golf+courses+near+me&udm=7"), "Something more recent": ("url", "https://www.google.com/search?q=golf+courses+near+me&tbs=qdr%3Am"), "Just the recent ones": ("url", "https://www.google.com/search?q=golf+courses+near+me&tbs=qdr%3Am")},
    "amazon": {"Sort it cheapest to most expensive": ("url", "https://www.amazon.com/s?k=golf+balls&s=price-asc-rank"), "Most expensive to cheapest": ("url", "https://www.amazon.com/s?k=golf+balls&s=price-desc-rank"), "Is there one that's blue": ("url", "https://www.amazon.com/s?k=blue+golf+balls"), "Do they have any in yellow": ("url", "https://www.amazon.com/s?k=yellow+golf+balls")},
    "maps": {"Save this place": ("press", ("save", "button"))},
    "youtube": {"What's new from Good Good": newest("Good Good"), "Anything new from Rick Shiels?": newest("Rick Shiels")},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)
# the fourth list
for place, asked in {
    "page": {
        "Get directions to my house": ("url", "https://www.google.com/maps/dir/?api=1&destination=home"), "Directions to my place": ("url", "https://www.google.com/maps/dir/?api=1&destination=home"), "Who's this song by": ("playing", None), "Play some old school hip hop": ("spotify", ("play", "old school hip hop", False)), "Play some old country": ("spotify", ("play", "old country", False)),
        "Scroll to where it talks about inflation": ("reveal", "inflation"), "Take me to the part about interest rates": ("reveal", "interest rates"), "Go down to where he mentions the Fed": ("reveal", "Fed"), "Add this to my favorites": ("browser", "bookmark"), "Where did that screenshot go": ("newest", "screenshot"), "Where'd my download go": ("newest", "download"),
        "Show me what's in downloads": ("folder", "Downloads"), "What's in my documents folder": ("folder", "Documents"), "Make a folder for school": ("new folder", ("school", "Desktop")), "Actually search for running shoes instead": ("url", "https://www.google.com/search?q=running+shoes"),
    },
    "gmail": {"Do I have anything new": ("url", f"{MAIL}is%3Aunread"), "Show me what Indeed sent me": ("url", f"{MAIL}from%3AIndeed"), "Start writing an email": ("url", "https://mail.google.com/mail/?view=cm&fs=1&tf=1")},
    "compose": {"Say are we still on for Thursday": ("fill", ("message", "Are we still on for Thursday", False)), "Write I'll bring the clubs": ("fill", ("message", "I'll bring the clubs", False))},
    "spotify": {"Play this whole album": ("spotify", ("its", "album from the top", False)), "Play the album this is on": ("spotify", ("its", "album from the top", False))},
    "notes": {"Write buy new wedges": ("type", "buy new wedges"), "Write a poem about golf": None, "Put a checkbox here": ("menu", ("", "checklist"))},
    "maps": {"Find parking near there": ("url", "https://www.google.com/maps/search/?api=1&query=parking+near+Savannah"), "Hotels around there": ("url", "https://www.google.com/maps/search/?api=1&query=hotels+near+Savannah")},
    "chart": {"Zoom out so I can see the whole year": ("url", f"{CHART}NASDAQ%3AIONQ&interval=D"), "Show me the last year": ("url", f"{CHART}NASDAQ%3AIONQ&interval=D")},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)
at("page")
check("seasons", [(say(text) or ("", ("", "")))[1][1] != "" and (say(text) or ("",))[0] for text in ("How many weeks till summer", "How many days until spring", "How long until winter")], ["answer"] * 3)
at("page")
controls.FRONT.update(page="https://www.linkedin.com/feed/", title="Feed | LinkedIn")
check("[linkedin] See what people are saying on my post", say("See what people are saying on my post"), ("url", "https://www.linkedin.com/in/me/recent-activity/all/"))
# the fifth list
for place, asked in {
    "chart": {"Find out when earnings are": ("url", "https://www.google.com/search?q=IONQ+next+earnings+date"), "What's coming out tomorrow morning": ("url", "https://www.forexfactory.com/calendar?day=tomorrow")},
    "page": {"Swap these two windows": ("window", ("swap", None)), "I need a recipe for chicken parm": ("url", "https://www.google.com/search?q=chicken+parm+recipe"), "This song sucks": ("media", "next"), "Shh": ("read", "stop"), "Find the notes I took yesterday": ("app", "Notes"), "Go back to where I was": ("tab", ("back", [], None)), "Jump back to where we were": ("tab", ("back", [], None)), "Watch something about the stock market": ("url", f"{FOUND}the+stock+market")},
    "gmail": {"Show me emails from this week": ("url", f"{MAIL}newer_than%3A7d"), "Any emails from yesterday": ("url", f"{MAIL}older_than%3A1d+newer_than%3A2d"), "Who emailed me today": ("url", f"{MAIL}newer_than%3A1d")},
    "youtube": {"Find the one about chipping": ("click", ("chipping", 0, ""))},
    "claude": {"Shannon, copy that": ("copy answer", None), "Copy that": None},
    "maps": {"Show me the fastest way": ("url", "https://www.google.com/maps/dir/?api=1&destination=Savannah")},
    "downloads": {"Go back": ("in app", ("Finder", "Go back", [["[", "command"]])), "Show me the biggest files": ("in app", ("Finder", "Sort by size", [{"menu": "size", "in": "sort by"}]))},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)
at("chart")
check("days till expiration", "Friday" in str(say("How many days till expiration")), True)
at("page")
controls.FRONT.update(page="https://www.linkedin.com/feed/", title="Feed | LinkedIn")
check("[linkedin] Who's hiring for finance interns", say("Who's hiring for finance interns"), ("url", "https://www.linkedin.com/jobs/search/?keywords=finance+internship"))
# what ordinary sentences turned up
for place, asked in {
    "page": {"Find out what this song is": ("playing", None), "Do you know what this song is": ("playing", None), "Please go to the song after this one": ("media", "next"), "What's the latest from CNN": ("url", "https://www.cnn.com"), "I hate this song": ("media", "next"), "Play the song before this one": ("media", "previous")},
    "gmail": {"Find the capital of Spain": None, "Find the invoice from Dell": ("url", f"{MAIL}invoice+from+Dell"), "Search for Fidelity": ("url", f"{MAIL}Fidelity")},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)
inside_linkedin = "https://www.linkedin.com/feed/"
at("page")
controls.FRONT.update(page=inside_linkedin, title="Feed | LinkedIn")
check("[linkedin] Go to my page", say("Go to my page"), ("url", "https://www.linkedin.com/in/me/"))
at("page")
controls.FRONT.update(page=inside_linkedin, title="Feed | LinkedIn")
check("[linkedin] Open Keith's profile", say("Open Keith's profile"), ("url", "https://www.linkedin.com/search/results/people/?keywords=Keith"))
at("page")
check("Open Keith's LinkedIn", say("Open Keith's LinkedIn"), ("url", "https://www.linkedin.com/search/results/people/?keywords=Keith"))

at("chart")
say("Tell me if it breaks 36")
check("stop watching it", (say("Stop watching it") or ("",))[0], "price watch")
at("page")
check("contractions", [commands.fix_words(text) for text in ("What's he say about the grip", "What day's the 20th", "How much time's left", "What's he mean by that", "What's she doing", "What's it say", "What's it close to", "What's it close at", "How long's it take to get there", "How long's it been", "How long's the trip")],
      ["What does he say about the grip", "What day is the 20th", "How much time is left", "What does he mean by that", "What's she doing", "What does it say", "What's it close to", "What does it close at", "How long does it take to get there", "How long has it been", "How long is the trip"])
# none of these are about that
for place, text in (("page", "Is there anything big coming out of this meeting"), ("page", "Hide the body"), ("page", "Play the latest episode of The Office"), ("page", "Any big plans tomorrow"), ("page", "Play some highlights from the Panthers game"), ("page", "Play the trailer for Dune"), ("claude", "Put on a suit"), ("claude", "Copy the style of that answer"), ("claude", "Share this with the team"), ("gmail", "Anything from this meeting I should know")):
    at(place)
    got = say(text)
    check(f"[{place}] not one of those: {text}", bool(got) and (got[0] in ("spotify", "copy answer") or got == ("browser", "reader") or "forexfactory" in str(got) or "sharing" in str(got) or "from%3Athis" in str(got)), False)
# ---------------------------------------------------------------- live on the real Mac, December 31

A_CART = "https://www.amazon.com/gp/cart/view.html"
out = lambda what, first=A_CART: ("steps", [("url", first), ("uncart", what)]) if first else ("uncart", what)
for place, asked in {
    "the good ones": {"Cheapest to most expensive": ("url", "https://www.amazon.com/s?k=golf+balls&rh=p_72%3A1248957011&s=price-asc-rank"), "Sort by price": ("url", "https://www.amazon.com/s?k=golf+balls&rh=p_72%3A1248957011&s=price-asc-rank")},
    "amazon": {
        "Take that out of my cart": out(""), "Remove it from my cart": out(""), "Take the golf balls out of my cart": out("golf balls"), "Remove the second one from my cart": out("2"), "Delete the gloves from my cart": out("gloves"),
        "Get rid of the golf balls in my cart": out("golf balls"), "Cheapest to most expensive": ("url", "https://www.amazon.com/s?k=golf+balls&s=price-asc-rank"),
    },
    "my cart": {
        "Take that out": out("", ""), "Take it out of my cart": out("", ""), "Remove the golf balls": out("golf balls", ""), "Get rid of the first one": out("1", ""), "Delete this": out("", ""), "Take the headcover out of there": out("headcover", ""),
        "Remove this from my cart": out("", ""), "I don't want the gloves anymore": out("gloves", ""), "Remove item two": out("2", ""), "Get rid of number 3": out("3", ""),
    },
    "page": {"Take the golf balls out of my Amazon cart": out("golf balls"), "Remove the milk from my Walmart cart": out("milk", "https://www.walmart.com/cart")},
}.items():
    for text, wanted in asked.items():
        at(place)
        check(f"[{place}] {text}", say(text), wanted)
for place, text in (("page", "Take that out of my cart"), ("page", "Remove this"), ("amazon", "Take that out"), ("page", "Take the cart path on hole four"), ("gmail", "Delete this"), ("chart", "Remove the volume"), ("my cart", "Take me out of here"), ("my cart", "Empty my cart"), ("my cart", "Delete my account"), ("my cart", "Remove the last two words of the given sentence"), ("my cart", "Take the following sentence and make it past tense"), ("my cart", "Cut this sentence in half for a tweet"), ("my cart", "Take a break"),
                    ("my cart", "Remove the passive voice in the sentence"), ("my cart", "Take a picture of this"), ("my cart", "Drop a pin"), ("my cart", "Pull up my orders"), ("my cart", "Delete my grocery list"), ("my cart", "Remove the appointment on Friday")):
    at(place)
    check(f"[{place}] {text}: nothing's taken out of a cart", "uncart" in str(say(text)), False)

# ---------------------------------------------------------------- the sixth list, New Year's Eve

GOOGLE, AROUND, WATCH = "https://www.google.com/search?q=", "https://www.google.com/maps/search/?api=1&query=", "https://www.youtube.com/results?search_query="
music = lambda words: ("spotify", ("play", words, False))
say_it = lambda words: ("answer", ("say", words))
for place, asked in {
    "page": {
        "What's the weather gonna be like for golf on Saturday": "same as: what's the weather on Saturday", "What's the weather for the beach tomorrow": "same as: what's the weather tomorrow", "How's the weather look for my round on Sunday": "same as: what's the weather on Sunday",
        "Will it rain during my round on Saturday": "same as: will it rain on Saturday",
        "What's open on New Year's Day": ("url", f"{GOOGLE}what%27s+open+on+New+Year%27s+Day"), "Split 84 dollars three ways with a 20% tip": say_it("$33.60 each. That's $100.80 with the tip."), "What's a 20 percent tip on 84 dollars": say_it("$16.80, so $100.80 with the tip."), "Split 90 dollars 3 ways": say_it("$30 each."),
        "Give me the highlights from the Panthers game": ("url", f"{WATCH}Panthers+game+highlights"), "What's a good place for brunch tomorrow": ("url", f"{AROUND}brunch+near+me"), "Any good spots for a date night": ("url", f"{AROUND}date+night+restaurants+near+me"), "What's good around here": ("url", f"{AROUND}restaurants+near+me"),
        "My eyes hurt, turn on night shift": "same as: turn on night shift", "I'm freezing, what's the temperature outside": "same as: what's the temperature outside", "Find the part about interest rates": ("find", "interest rates"), "Find where it talks about inflation": ("find", "inflation"),
        "Happy New Year": say_it("Happy New Year!"), "Happy new year Shannon": say_it("Happy New Year!"), "Merry Christmas": say_it("Merry Christmas!"), "How much space do I have left": ("answer", ("storage", "")), "How much room do I have left": ("answer", ("storage", "")),
        "Play a workout playlist": music("workout playlist"), "Put on a chill playlist": music("chill playlist"), "Start a party playlist": music("party playlist"), "How many unread emails do I have": ("answer", ("unread", "")), "How many emails do I have": ("answer", ("unread", "")),
    },
    "desktop": {"How much space do I have left": ("answer", ("storage", ""))},
    "gmail": {"How many unread do I have": ("answer", ("unread", "")), "How many unread emails are there": ("answer", ("unread", ""))},
    "chart": {
        "How many points to 40": say_it("IONQ is at 34.00, so 40 is $6 up from here, 17.6%."), "How many points till 40": say_it("IONQ is at 34.00, so 40 is $6 up from here, 17.6%."), "How many points away is 40": say_it("IONQ is at 34.00, so 40 is $6 up from here, 17.6%."),
    },
    "spotify": {
        "Play their top songs": ("spotify", ("its", "top songs", False)), "Play more from them": ("spotify", ("its", "top songs", False)), "Play more songs by this guy": ("spotify", ("its", "top songs", False)), "Play the acoustic version": ("spotify", ("its", "version: acoustic", False)),
        "Play the live version": ("spotify", ("its", "version: live", False)), "Play the remix": ("spotify", ("its", "version: remix", False)), "What album is this from": ("spotify", ("its", "album", True)), "What album is this on": ("spotify", ("its", "album", True)), "Start a party playlist": music("party playlist"),
    },
    "notes": {"Title it golf goals": ("steps", [("type", "Golf goals"), ("key", "enter")]), "Call it groceries": ("steps", [("type", "Groceries"), ("key", "enter")])},
}.items():
    for text, wanted in asked.items():
        at(place)
        got = say(text)
        if isinstance(wanted, str) and wanted.startswith("same as: "):
            at(place)
            wanted = say(wanted[9:])
        check(f"[{place}] {text}", got, wanted)
for place, text in (("chart", "Go back to where we were last week"), ("page", "Happy new year to you and your family, tell me a story about it"), ("page", "My code is broken, turn on the debugger"), ("page", "What's a good place to start learning Python")):
    at(place)
    check(f"[{place}] {text}: that's for Claude", say(text), None)
at("spotify")
later = say("Sleep timer for 30 minutes")
check("a sleep timer stops the music", bool(later) and later[0] == "later" and later[1][1] == "pause the music" and 1790 < later[1][0] - time.time() < 1810, True)
for place, text in (("chart", "Add the 9 and 21 EMA"), ("chart", "Hide the volume"), ("chart", "Take the volume off")):
    at(place)
    got = say(text)
    check(f"[{place}] {text}: yours to do, and how", bool(got) and got[0] == "refuse" and "TradingView" in got[1], True)
at("page")
check("a tab can't be moved", (say("Move this tab to the end") or ("",))[0], "refuse")
at("page")
midnight = say("Set a countdown to midnight")
check("a countdown to midnight", bool(midnight) and midnight[0] in ("timer", "reminder"), True)
PLACES["a good video"] = (WEB, "https://www.youtube.com/watch?v=abc", "How to hit a draw - YouTube")
for text in ("Turn off the volume", "Turn the volume off"):
    at("chart")
    check(f"[chart] {text}: that's the Mac's", say(text), ("volume", ("mute", True)))
at("a good video")
check("make it bigger, with a video up", say("Make it bigger"), ("video", ("full screen", True)))

# ---------------------------------------------------------------- the seventh list

PLACES["a document"] = (WEB, "https://docs.google.com/document/d/abc123/edit?tab=t.0", "My plan - Google Docs")
PLACES["a sheet"] = (WEB, "https://docs.google.com/spreadsheets/d/xyz789/edit#gid=0", "Budget - Google Sheets")
texting = lambda who, words: ("text", (who, words))
for place, asked in {
    "page": {
        "Text Casey happy new year babe and ask if she's still up": texting("Casey", "Happy new year babe. Are you still up?"), "Text Katie I finished the deck and ask when she wants to meet": texting("Katie", "I finished the deck. When do you want to meet?"),
        "Text mom happy new year and ask her what time dinner is": texting("mom", "Happy new year. What time is dinner?"), "Text Casey goodnight and tell her I love her": texting("Casey", "Goodnight. I love you"), "How much battery do my AirPods have": ("answer", ("airpods", "")),
        "What's the battery on my AirPods": ("answer", ("airpods", "")), "How charged are my AirPods": ("answer", ("airpods", "")), "Are my AirPods charged": ("answer", ("airpods", "")), "Hotels in Nashville under 200": ("url", "https://www.google.com/travel/search?q=hotels+in+Nashville+under+%24200"),
        "How old is someone born in 1998": say_it(f"{date.today().year - 1998}, or {date.today().year - 1999} if their birthday's still to come this year."), "How old am I if I was born in 2005": say_it(f"{date.today().year - 2005}, or {date.today().year - 2006} if your birthday's still to come this year."),
        "What's on Netflix": ("url", "https://www.netflix.com"), "What's on Hulu": ("url", "https://www.hulu.com"), "Is there anything good on TV": ("url", f"{GOOGLE}what%27s+on+TV+tonight"), "What's on TV tonight": ("url", f"{GOOGLE}what%27s+on+TV+tonight"), "What's the UV today": "same as: what's the UV index today",
        "What's the next red folder news": "same as: any red folder news this week", "When's the next red folder event": "same as: any red folder news this week",
    },
    "chart": {
        "How's the market doing": "same as: how's the market", "Back to one chart": ("window", ("maximize", None)), "Just one chart": ("window", ("maximize", None)), "Split it with MES": "same as: show me MES next to it", "Split the screen with MES": "same as: show me MES next to it",
        "If I'm long 2 MNQ from 21,900 with a 30 point stop what's my risk": say_it("$120 on 2 contracts. MNQ is $2 a point."), "What's the next red folder news": "same as: any red folder news this week",
    },
    "amazon": {
        "Only ones with free returns": ("url", "https://www.amazon.com/s?k=golf+balls+with+free+returns"), "Just the ones with free shipping": ("url", "https://www.amazon.com/s?k=golf+balls+with+free+shipping"), "Return something I bought": ("url", "https://www.amazon.com/gp/css/order-history"),
        "Any coupons": ("url", "https://www.amazon.com/coupons"),
    },
    "google": {"Try Bing": ("url", "https://www.bing.com/search?q=golf+courses+near+me"), "Try it on Bing": ("url", "https://www.bing.com/search?q=golf+courses+near+me"), "What about DuckDuckGo": ("url", "https://duckduckgo.com/?q=golf+courses+near+me"), "Search Bing instead": ("url", "https://www.bing.com/search?q=golf+courses+near+me")},
    "a document": {
        "Share this with Katie": ("press", ("share", "button")), "Download it as a PDF": ("url", "https://docs.google.com/document/d/abc123/export?format=pdf"), "Save this as a PDF": ("url", "https://docs.google.com/document/d/abc123/export?format=pdf"),
        "Export this as a Word doc": ("url", "https://docs.google.com/document/d/abc123/export?format=docx"), "Go to the next page": ("scroll", ("down", 1)), "Next page": ("scroll", ("down", 1)), "Previous page": ("scroll", ("up", 1)),
    },
    "a sheet": {"Download this as an Excel file": ("url", "https://docs.google.com/spreadsheets/d/xyz789/export?format=xlsx"), "Save it as a PDF": ("url", "https://docs.google.com/spreadsheets/d/xyz789/export?format=pdf")},
}.items():
    for text, wanted in asked.items():
        at(place)
        got = say(text)
        if isinstance(wanted, str) and wanted.startswith("same as: "):
            at(place)
            wanted = say(wanted[9:])
            check(f"[{place}] {text}: that's something she knows", bool(wanted), True)
        check(f"[{place}] {text}", got, wanted)
for place, text in (("page", "How long has it been"), ("page", "Search for the same thing on YouTube"), ("page", "Look up the same thing on Amazon"), ("a document", "Add page numbers")):
    at(place)
    check(f"[{place}] {text}: that's for Claude", say(text), None)
for place, text in (("amazon", "Check out"), ("amazon", "Checkout")):
    at(place)
    check(f"[{place}] {text}: that's yours to do", (say(text) or ("",))[0], "refuse")
at("page")
check("airplane mode: a Mac has none", "Wi-Fi" in str(say("Airplane mode")), True)

# ---------------------------------------------------------------- the eighth list, in looser talk

def same(other):
    return "same as: " + other


for place, asked in {
    "page": {
        "Let me see what's going on with Tesla": same("news on Tesla"), "What's happening with Nvidia": same("news on Nvidia"), "Give me a quick rundown of the market": same("how's the market doing"), "Give me the market rundown": same("how's the market doing"), "Market recap": same("how's the market doing"),
        "Let me hear something relaxing": same("play something relaxing"), "I want to hear something chill": same("play something chill"), "Pop this out into a new window": same("put this tab in its own window"), "Make this tab its own window": same("put this tab in its own window"),
        "Back to normal size": ("browser", "zoom reset"), "Turn yourself off": ("quit shannon", None), "Good night Shannon": say_it("Good night."), "Good night": say_it("Good night."), "Goodbye Shannon": ("quit shannon", None), "You're doing great": same("thank you"), "You're doing a great job": same("thank you"),
        "What was that note I just made": same("open my last note"), "Show me the note I just made": same("open my last note"),
    },
    "chart": {
        "Set an alert if we lose 30": ("price watch", ("set", "NASDAQ:IONQ", "IONQ", [("below", "30")])), "Let me know if we lose 30": ("price watch", ("set", "NASDAQ:IONQ", "IONQ", [("below", "30")])), "Tell me if it reclaims 40": ("price watch", ("set", "NASDAQ:IONQ", "IONQ", [("above", "40")])),
        "How far off the highs are we": ("look", "How far off the highs are we"), "Is volume picking up": ("look", "Is volume picking up"),
    },
    "a good video": {"What was that": ("video", ("skip", -10)), "I missed that": ("video", ("skip", -10)), "How long is left": ("fact", ("left", 0, "How long is left")), "Subscribe to this guy": ("press", ("subscribe", "button"))},
    "amazon": {
        "Cheaper than that": same("cheaper ones"), "Open the one with the best reviews": ("steps", [("url", "https://www.amazon.com/s?k=golf+balls&s=review-rank"), ("click", ("", 1, "result"))]), "Any on sale": ("url", "https://www.amazon.com/s?k=golf+balls+on+sale"), "Anything on sale": ("url", "https://www.amazon.com/s?k=golf+balls+on+sale"),
    },
    "google": {"Only PDFs": ("url", f"{GOOGLE}golf+courses+filetype%3Apdf"), "Just PDFs": ("url", f"{GOOGLE}golf+courses+filetype%3Apdf"), "Scroll past the ads": ("scroll", ("down", 1))},
    "gmail": {"Forward this to Keith": ("steps", [("press", ("forward", "button")), ("type", "Keith")]), "Forward it to Katie": ("steps", [("press", ("forward", "button")), ("type", "Katie")]), "Snooze this until tomorrow": ("press", ("snooze", "button"))},
    "a profile": {
        "Scroll to his experience": ("reveal", "Experience"), "Go to his education": ("reveal", "Education"), "Show me her experience": ("reveal", "Experience"), "Any jobs at Schwab": ("url", "https://www.linkedin.com/jobs/search/?keywords=Schwab"), "Is Schwab hiring": ("url", "https://www.linkedin.com/jobs/search/?keywords=Schwab"),
    },
    "spotify": {"Stop after this song": ("spotify", ("stop after", "", False)), "Pause after this one": ("spotify", ("stop after", "", False)), "Stop the music when this song ends": ("spotify", ("stop after", "", False))},
    "notes": {"Make this a list": ("menu", ("", "bulleted list")), "Bullet points": ("menu", ("", "bulleted list")), "Make it a numbered list": ("menu", ("", "numbered list")), "Pin it": same("pin this note")},
}.items():
    PLACES["a profile"] = (WEB, "https://www.linkedin.com/in/someone/", "Someone | LinkedIn")
    for text, wanted in asked.items():
        at(place)
        got = say(text)
        if isinstance(wanted, str) and wanted.startswith("same as: "):
            at(place)
            wanted = say(wanted[9:])
            check(f"[{place}] {text}: that's something she knows", bool(wanted), True)
        check(f"[{place}] {text}", got, wanted)
for text in ("List", "Title a blog post about golf", "Delete that", "Title of song"):
    at("notes")
    got = say(text)
    check(f"[notes] {text}: not about the note itself", bool(got) and (got[0] in ("menu", "refuse") or "enter" in str(got)), False)
at("notes")
check("deleting a note is yours", (say("Delete this note") or ("",))[0], "refuse")
at("page")
check("how do I turn you off: she says how", "quit Shannon" in str(say("How do I turn you off")), True)
for place, text in (("page", "What's going on with this"), ("page", "What's going on with my code"), ("page", "What was that"), ("chart", "Is volume a good indicator of price"), ("page", "Make this a list"), ("page", "Forward this to Keith"), ("gmail", "Is Schwab hiring")):
    at(place)
    got = say(text)
    check(f"[{place}] {text}: not one of those", bool(got) and (got[0] in ("menu", "look") or got == ("video", ("skip", -10)) or "forward" in str(got) or "linkedin.com/jobs" in str(got) or "news" in str(got)), False)

# ---------------------------------------------------------------- the ninth list

MY_MAIL = "https://mail.google.com/mail/u/0/#search/"
for place, asked in {
    "page": {
        "Tell Katie to call me and ask if she's free Friday": texting("Katie", "Call me. Are you free Friday?"), "Tell mom thanks and ask her what time dinner is": texting("mom", "Thanks. What time is dinner?"), "Tell Katie I'll be there at 5 and bring the dog": texting("Katie", "I'll be there at 5 and bring the dog"), "Tell Casey I love her": texting("Casey", "I love you"), "Tell mom I miss her": texting("mom", "I miss you"), "Tell Katie I got her email": texting("Katie", "I got your email"), "Tell Keith that he's the man": texting("Keith", "You're the man"), "Tell Keith I finished the website": texting("Keith", "I finished the website"),
        "Tell mom he's sick": texting("mom", "He's sick"), "Tell Keith I saw her yesterday": texting("Keith", "I saw her yesterday"),
        "Pull up my Allbirds order": ("url", f"{MY_MAIL}Allbirds+order"), "Can you check if the Allbirds order shipped": ("url", f"{MY_MAIL}Allbirds+order"), "Where's my Nike order": ("url", f"{MY_MAIL}Nike+order"), "Where's my Amazon order": ("url", "https://www.amazon.com/gp/css/order-history"),
        "How has SPY done this year": same("show me SPY for the last year"), "How's Nvidia done this month": same("show me Nvidia for the last month"), "How's my IonQ doing": same("how's IonQ doing"), "Reviews for the Titleist GT3": ("url", f"{GOOGLE}Titleist+GT3+reviews"), "Titleist GT3 reviews": ("url", f"{GOOGLE}Titleist+GT3+reviews"),
        "Reserve a spot at Topgolf": ("url", f"{GOOGLE}Topgolf+reservations"), "Topgolf reservations": ("url", f"{GOOGLE}Topgolf+reservations"), "How's the drive home looking": same("directions home"), "How's traffic home": same("directions home"), "Give me a recipe for black eyed peas": ("url", f"{GOOGLE}black+eyed+peas+recipe"),
        "Black eyed peas recipe": ("url", f"{GOOGLE}black+eyed+peas+recipe"), "What else do I need from the store": ("list", ("read", "grocery", None)), "What do I need at the store": ("list", ("read", "grocery", None)), "Is my internet slow": ("answer", ("speed test", "")), "Is my wifi slow": ("answer", ("speed test", "")),
        "Spell Auld Lang Syne": say_it("Auld Lang Syne: A, U, L, D. L, A, N, G. S, Y, N, E."), "How do you spell Auld Lang Syne": say_it("Auld Lang Syne: A, U, L, D. L, A, N, G. S, Y, N, E."),
        "What's the number for Pebble Beach": ("steps", [("url", f"{AROUND}Pebble+Beach"), ("spot", ("number", "", 1))]), "Pebble Beach phone number": ("steps", [("url", f"{AROUND}Pebble+Beach"), ("spot", ("number", "", 1))]),
        "Ding me at the open": same("remind me at the open"), "Buzz me at the close": same("remind me at the close"),
    },
    "chart": {
        "Put MES on the other half": same("show me MES next to it"), "Throw MES on the other side": same("show me MES next to it"), "How's volume compared to average": ("look", "How's volume compared to average"), "What was the high of the year": ("url", "https://finance.yahoo.com/quote/IONQ/key-statistics/"),
    },
    "a profile": {
        "Go to Anthropic's page": ("url", "https://www.linkedin.com/search/results/companies/?keywords=Anthropic"), "Search for people at Titleist": ("url", "https://www.linkedin.com/search/results/people/?keywords=Titleist"), "Find people at Schwab": ("url", "https://www.linkedin.com/search/results/people/?keywords=Schwab"),
    },
    "amazon": {
        "Anything from Callaway": same("Callaway ones"), "Under 50 with good reviews": ("url", "https://www.amazon.com/s?k=golf+balls+under+50&s=review-rank"), "With good reviews": ("click", ("4 Stars & Up", 0, "")), "Ones with good reviews": ("click", ("4 Stars & Up", 0, "")),
    },
}.items():
    for text, wanted in asked.items():
        at(place)
        got = say(text)
        if isinstance(wanted, str) and wanted.startswith("same as: "):
            at(place)
            wanted = say(wanted[9:])
            check(f"[{place}] {text}: that's something she knows", bool(wanted), True)
        check(f"[{place}] {text}", got, wanted)
for place, text in (("a profile", "What's the top post"), ("page", "What's the number of people in the room"), ("page", "In order to win"), ("page", "My last order of business"), ("page", "Spell it out for me"), ("page", "Reviews are due tomorrow"), ("page", "What do I need to know about options")):
    at(place)
    got = say(text)
    check(f"[{place}] {text}: that's for Claude", got, None)

# ---------------------------------------------------------------- the tenth list
AMAZON = "https://www.amazon.com/s?k="
if "downloads" not in PLACES:
    PLACES["downloads"] = ("com.apple.finder", "", "Downloads")
if "desktop" not in PLACES:
    PLACES["desktop"] = ("com.apple.finder", "", "Desktop")
for place, asked in {
    "page": {
        "Pull up the Q's": same("pull up QQQ"), "How are the Q's doing": same("how's QQQ doing"), "Take me to the top of this": ("scroll", ("up", "end")), "Copy the headline": ("browser", "copy title"), "Copy the title": ("browser", "copy title"),
        "Open this in a new window": same("put this tab in its own window"), "Open this page in a new window": same("put this tab in its own window"), "Open a new window with this page": same("put this tab in its own window"),
        "Open Notes and start a new one called January goals": ("steps", [("app", "Notes"), ("note", "January goals")]), "Open three tabs, CNBC, Bloomberg and the Journal": ("urls", ["https://www.cnbc.com", "https://www.bloomberg.com", "https://www.wsj.com"]),
        "Open Bloomberg and the Journal": same("open Bloomberg and the Wall Street Journal"), "Search Amazon for golf gloves and sort by price": ("url", f"{AMAZON}golf+gloves&s=price-asc-rank"),
        "Search Amazon for golf gloves, sort by price, and open the first one": ("steps", [("url", f"{AMAZON}golf+gloves&s=price-asc-rank"), ("click", ("", 1, ""))]),
        "Search Amazon for golf gloves, sort them by price low to high and open the first one": ("steps", [("url", f"{AMAZON}golf+gloves&s=price-asc-rank"), ("click", ("", 1, ""))]),
        "Go to my charts and switch it to Nvidia": same("go to my charts and switch to Nvidia"), "Go to my charts, switch it to Nvidia and give me the hourly": same("go to my charts, switch to Nvidia and go to the hourly"),
        "What's the weather looking like for an 8 o'clock tee time tomorrow": ("app", "Weather"), "Is it good golf weather tomorrow": ("app", "Weather"), "What's the hourly weather": ("app", "Weather"),
        "Pull up flights to Phoenix for the first week of February": ("url", "https://www.google.com/travel/flights?q=flights+to+Phoenix+February+1+returning+February+7"), "What was the last thing I downloaded": ("answer", ("last download", "")),
        "What did I just download": ("answer", ("last download", "")), "What's the newest thing in my downloads": ("answer", ("last download", "")), "Open the last thing I downloaded": ("newest", "download"),
    },
    "chart": {
        "Show me this next to the Q's": same("show me this next to QQQ"), "Show me just the last hour": ("url", f"{CHART}NASDAQ%3AIONQ&interval=1"), "Zoom out a bit": ("browser", "zoom out"),
    },
    "google": {"Any with a driving range": ("url", f"{AROUND}golf+courses+near+me+with+a+driving+range"), "Ones with a driving range": ("url", f"{AROUND}golf+courses+near+me+with+a+driving+range")},
    "amazon": {
        "How about Callaway": ("url", f"{AMAZON}Callaway+golf+balls"), "What about Titleist": ("url", f"{AMAZON}Titleist+golf+balls"), "How about Walmart": ("url", "https://www.walmart.com/search?q=golf+balls"), "Look for gloves instead": ("url", f"{AMAZON}gloves"),
    },
    "downloads": {"Make a folder called taxes": ("new folder", ("taxes", "Downloads")), "Make a new folder in here called taxes": ("new folder", ("taxes", "Downloads")), "Make a folder on my desktop called taxes": ("new folder", ("taxes", "Desktop"))},
    "desktop": {"Make a folder called taxes": ("new folder", ("taxes", "Desktop"))},
    "gmail": {"Show me the ones with attachments": ("url", f"{MY_MAIL}has%3Aattachment"), "Only the ones with attachments": ("url", f"{MY_MAIL}has%3Aattachment"), "Just the ones with attachments": ("url", f"{MY_MAIL}has%3Aattachment")},
    "spotify": {"Something more chill": same("play something chill"), "Play something a little more upbeat": same("play something upbeat")},
    "a profile": {"See his posts": ("url", "https://www.linkedin.com/in/someone/recent-activity/all/"), "Show me his posts": ("url", "https://www.linkedin.com/in/someone/recent-activity/all/")},
}.items():
    for text, wanted in asked.items():
        at(place)
        got = say(text)
        if isinstance(wanted, str) and wanted.startswith("same as: "):
            at(place)
            wanted = say(wanted[9:])
            check(f"[{place}] {text}: that's something she knows", bool(wanted), True)
        check(f"[{place}] {text}", got, wanted)
at("page")
check("open it, with nothing asked", say("Open it") == ("newest", "download"), False)
say("What was the last thing I downloaded")
check("the last download, and then open it", say("Open it"), ("newest", "download"))
for place, text in (("page", "The Q's in the survey were hard"), ("page", "Any with a good idea should speak up"), ("amazon", "How about we stop there"), ("gmail", "The ones with attachments are mine"), ("spotify", "Something more interesting happened")):
    at(place)
    check(f"[{place}] {text}: that's for Claude", say(text), None)

print(f"{checked} fresh requests checked, {wrong} wrong")
sys.exit(bool(wrong))
