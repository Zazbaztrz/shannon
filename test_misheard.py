"""Checks words the microphone gets wrong in one particular app: "make that bowl" in a document is "make that bold".

Run it anywhere:  python3 test_misheard.py
"""

import sys

import commands
import controls
import following
import misheard

commands.CAN_CONTROL = commands.CAN_CLICK = commands.CAN_SWITCH = commands.CAN_CLOSE = True
commands.installed_apps = lambda: {"safari": "Safari", "spotify": "Spotify", "notes": "Notes", "claude": "Claude"}
SAFARI = "com.apple.Safari"
PLACES = {  # what's in front: (app, page, title)
    "a chart": (SAFARI, "https://www.tradingview.com/chart/AbC/?symbol=NASDAQ%3AIONQ", "IONQ 34.00 \u25b2 +6.08% Unnamed"), "a document": (SAFARI, "https://docs.google.com/document/d/abc/edit", "My plan - Google Docs"),
    "a video": (SAFARI, "https://www.youtube.com/watch?v=abc", "How to hit a draw - YouTube"), "a store": (SAFARI, "https://www.amazon.com/s?k=golf+balls", "Amazon.com : golf balls"), "a search": (SAFARI, "https://www.google.com/search?q=golf+shoes", "golf shoes - Google Search"),
    "LinkedIn": (SAFARI, "https://www.linkedin.com/in/someone/", "Someone | LinkedIn"), "the news": (SAFARI, "https://www.cnbc.com/2026/12/30/stocks.html", "Stocks rise"), "notes": ("com.apple.Notes", "", "Notes"),
    "Spotify": ("com.spotify.client", "", "Spotify Premium"), "Claude": ("com.anthropic.claudefordesktop", "", "Claude"), "a map": (SAFARI, "https://www.google.com/maps/search/pizza/@32.8,-79.9,13z", "pizza - Google Maps"),
}
checked = wrong = 0


def check(name, saw, wanted):
    global checked, wrong
    checked += 1
    if saw != wanted:
        wrong += 1
        print(f"WRONG  {name}\n       {saw}\n       wanted {wanted}")


def at(place):
    app, page, title = PLACES[place]
    following.forget(), commands.DID.clear(), commands.LAST.clear(), commands.OPENED.clear()
    commands.LAST.update({"symbol": None, "site": None, "query": None})
    controls.FRONT.update(app=app, page=page, title=title, name="Safari" if page else {"com.apple.Notes": "Notes", "com.spotify.client": "Spotify"}.get(app, "Claude"))


def say(place, text):
    at(place)
    return commands.parse(commands.fix_words(text))


for place, lines in {  # what it heard: what you said
    "a document": {"Hold this and underline it.": "Bold this and underline it", "Make this bolt center it and make it bigger.": "Make this bold, center it and make it bigger", "at a page break.": "Add a page break", "Make that bowl": "Make that bold", "Fold that.": "Bold that", "Make it bolt": "Make it bold", "At a comment": "Add a comment"},
    "notes": {"Fold that.": "Bold that", "Right by new wedges": "Write buy new wedges"},
    "a store": {"Only show me tight list.": "Only show me Titleist", "Hold my card.": "Go to my cart", "Go to my card": "Go to my cart", "Show me my car": "Show me my cart"},
    "Spotify": {"Hue Up Last Night by Morten Wallen": "Queue up Last Night by Morgan Wallen", "but on some country.": "Put on some country", "They'll play this one again.": "Don't play this one again", "Cue up some jazz": "Queue up some jazz"},
    "the news": {
        "Green shot this, open my notes and paste it in.": "Screenshot this, open my notes and paste it in", "Need this, go to the next tab and refresh it.": "Mute this, go to the next tab and refresh it", "Open Jetmail, open my calendar and pull up a chart of Nvidia.": "Open Gmail, open my calendar and pull up a chart of Nvidia",
        "Google the score of the Peach Bowl and then open ASBN.": "Google the score of the Peach Bowl and then open ESPN", "Look up the t-times at Bethpage": "Look up the tee times at Bethpage", "Show me, Apple and Nvidia": "Show me Apple and Nvidia", "Find the closest gas station in the closest coffee shop.": "Find the closest gas station and the closest coffee shop",
        "Read me my to-do list": "Read me my to do list", "Put on Rickshield's newest video at 1.5 speed.": "Put on Rick Shiels' newest video at 1.5 speed", "Show me golf shirts on Amazon only prime under 40 bucks.": "Show me golf shirts on Amazon, only prime, under 40 bucks", "Turn off the music, open my to-do list and read it to me.": "Turn off the music, open my to do list and read it to me",
        "Any good soo, she spots near me": "Any good sushi spots near me", "Frink this window.": "Shrink this window", "Play some Old School hop": "Play some old school hip hop", "Close the south": "Close this out", "is my wife, IonQ.": "Is my wifi on",
        "who's Palantir the Braves tonight?": "Who's pitching for the Braves tonight", "but on some country.": "Put on some country", "Write this down, T time is at 840.": "Write this down, tee time is at 840", "Is my wife high on?": "Is my wifi on",
        "Book a tea time": "Book a tee time", "Show me unready nails from this week": "Show me unread emails from this week", "Go to Nvidia mail and look for the Schwab statement.": "Go to my Gmail and look for the Schwab statement", "Shannon, hope in my downloads and sort by date": "Shannon, open my downloads and sort by date",
        "Look up clums and tickets for Saturday": "Look up Clemson tickets for Saturday", "Pull up Cusco and search for golf balls": "Pull up Costco and search for golf balls", "But my Macon do not disturb and set a timer for 45 minutes.": "Put my Mac on do not disturb and set a timer for 45 minutes",
        "Look up Scotty Sheffa's swing on YouTube": "Look up Scottie Scheffler's swing on YouTube",
    },
    "a video": {"Eat it up and skip ahead a couple minutes.": "Speed it up and skip ahead a couple minutes", "Hit the sad": "Skip this ad", "Low this up.": "Blow this up", "Tempt to where he talks about the takeaway.": "Jump to where he talks about the takeaway", "before 30 seconds.": "Go forward 30 seconds", "at speed.": "Half speed", "Skip the sad": "Skip this ad"},
    "a chart": {
        "Go back to my Heather chart.": "Go back to my other chart", "Compare this with a BM.": "Compare this with IBM", "How's the various looking?": "How's the VIX looking", "How's the Vicks looking?": "How's the VIX looking",
        "Show me the one hour on a BenQ": "Show me the one hour on MNQ", "who sell this company.": "Who's the CEO of this company", "Alright now do me yes.": "Alright now do MES", "He knew when this breaks 40.": "Ping me when this breaks 40",
        "Pull up the Hey Dude": "Pull up the heat map", "Pin me when this hits 40": "Ping me when this hits 40",
    },
    "LinkedIn": {"Go back to the fed": "Go back to the feed", "Take me to my fed": "Take me to my feed"},
    "a search": {"Chopping": "Shopping", "Open the 7 one in a new tab": "Open the second one in a new tab"},
    "Claude": {"John and be quiet.": "Shannon, be quiet", "Shannon Paws": "Shannon, pause"},
}.items():
    for heard, meant in lines.items():
        wanted, got = say(place, meant), say(place, heard)
        check(f"[{place}] {heard}", got, wanted)
        check(f"[{place}] {meant}: she knows that one", bool(wanted), True)
for place, text in (  # the same words where they mean what they say
    ("the news", "Fold that"), ("the news", "Make that bowl"), ("a document", "Make that bowl of soup"), ("the news", "How's the fix looking"), ("the news", "Hey Dude shoes"), ("a chart", "What did the Fed say"), ("the news", "Go back to the Fed"), ("the news", "Chopping"),
    ("the news", "Show me my car"), ("a store", "Show me my card number"), ("a store", "Car mats"), ("the news", "He knew when this happened"), ("a video", "Hit the saddle"), ("the news", "They'll play this one again"), ("Claude", "John and Mary went home"), ("Claude", "Cat paws"),
    ("the news", "Flights to Cusco"), ("the news", "How's the weather in Cusco"), ("the news", "Eat it up"), ("a video", "I want to eat it up"), ("the news", "Look up Nvidia mail fraud"), ("the news", "Macon do not disturb"), ("the news", "Clums of grass"), ("the news", "The 7 ones I like"),
    ("the news", "Look for cat paws"), ("the news", "Tea time in London"), ("the news", "Is my wife home"), ("the news", "Right by the store"), ("a chart", "Ben's queue"), ("a document", "At a meeting today we talked"), ("a store", "BenQ monitors"), ("the news", "Show me BenQ monitors"),
    ("Claude", "Make that bold"), ("the news", "But on some days it rains"), ("Spotify", "Play Fold That by someone"), ("a video", "Before 30 seconds he says it"), ("the news", "Low this week"), ("the news", "I like tea time"), ("the news", "Can you send a memo to my wife so she knows"),
):
    at(place)
    check(f"[{place}] {text}: left as it is", misheard.put_right(text), text)

print(f"{checked} misheard words checked, {wrong} wrong")
sys.exit(bool(wrong))
