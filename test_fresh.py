"""Requests she had never seen, tried once to get an honest number, and kept here so the ones she missed stay fixed. Run: python3 test_fresh.py"""

import sys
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
    "spotify": ("com.spotify.client", "", "Spotify Premium"), "maps": (WEB, "https://www.google.com/maps/dir/?api=1&destination=Savannah", "Savannah - Google Maps"), "claude": ("com.anthropic.claudefordesktop", "", "Claude"), "downloads": ("com.apple.finder", "", "Downloads"), "desktop": ("com.apple.finder", "", "Desktop"),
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
    controls.FRONT.update(app=app, page=page, title=title, name="Finder" if "finder" in app else "Spotify" if "spotify" in app else "Safari" if page else "Claude")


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
    "gmail": {"Check if Taylor emailed me": ("url", f"{MAIL}from%3ATaylor"), "See if Kyle wrote back": ("url", f"{MAIL}from%3AKyle"), "Anything from the school?": ("url", f"{MAIL}from%3Aschool"), "Anything new from Indeed": ("url", f"{MAIL}from%3AIndeed"), "Check my mail for new email": ("url", "https://mail.google.com/mail/u/0/#inbox"), "Check my email for something from Fidelity": ("url", f"{MAIL}from%3AFidelity")},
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
inside_linkedin = "https://www.linkedin.com/feed/"
at("page")
controls.FRONT.update(page=inside_linkedin, title="Feed | LinkedIn")
check("[linkedin] Go to my page", say("Go to my page"), ("url", "https://www.linkedin.com/in/me/"))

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
print(f"{checked} fresh requests checked, {wrong} wrong")
sys.exit(bool(wrong))
