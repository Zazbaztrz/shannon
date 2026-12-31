"""Checks follow-ups: "what about London?", "and Friday?", "make that 6", "get me directions there". Run: python3 test_following.py"""

import re
import sys
import tempfile
import time
from pathlib import Path

import commands
import controls
import following
import lessons
import scripts

lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"  # yours is left alone
scripts.SETTINGS = Path(tempfile.mkdtemp()) / "my_speed.json"
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Calendar", "Reminders", "Weather")}
CHART, GOOGLE, MAPS, FLIGHTS = "https://www.tradingview.com/chart/?symbol=", "https://www.google.com/search?q=", "https://www.google.com/maps/dir/?api=1&destination=", "https://www.google.com/travel/flights?q=flights+to+Denver"
CLAUDE = "com.anthropic.claudefordesktop"
checked = wrong = 0


def check(what, got, wanted=True):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def start(app="com.apple.Notes"):
    for kept in (commands.DID, commands.OPENED, commands.LAST):
        kept.clear()
    following.forget()
    controls.FRONT.update(app=app, page="", title="")


def say(text):
    """What it does, the way voice.py goes about it."""
    got = commands.parse(commands.fix_words(text))
    if got:
        following.did(commands.fix_words(text), got)
        if got[0] == "url" and controls.FRONT["app"] != CLAUDE:
            controls.FRONT.update(app="com.apple.Safari", page=got[1], title="")
    else:
        following.forget()
    return got


def later(seconds):
    """That much time goes by."""
    if following.BEFORE:
        following.BEFORE["time"] -= seconds
    commands.OPENED[:] = [(when - seconds, page) for when, page in commands.OPENED]
    commands.DID[:] = [(when - seconds, did) for when, did in commands.DID]


def talk(*lines, app="com.apple.Notes"):
    """(what you say, what it should do) one after the other. Text on its own only sets the scene."""
    start(app)
    for line in lines:
        text, wanted = line if isinstance(line, tuple) else (line, ...)
        got = say(text)
        if wanted is ...:
            check(f"{text}: something to build on", bool(got))
        elif callable(wanted):
            check(f"{text}  (after {lines[0] if isinstance(lines[0], str) else lines[0][0]})", bool(got) and wanted(got), True)
        else:
            check(f"{text}  (after {lines[0] if isinstance(lines[0], str) else lines[0][0]})", got, wanted)


time_in = lambda place: ("answer", ("time", place))
talk("What time is it in Tokyo", ("What about London?", time_in("London")), ("And New York", time_in("New York")), ("How about in Paris", time_in("Paris")))
talk("What time is it in Tokyo", ("What about London?", time_in("London")), app=CLAUDE)
talk("What's 15 percent of 80", ("What about 20 percent", ("answer", ("say", "16"))), ("And of 90", ("answer", ("say", "18"))))
talk("Is the market open tomorrow", ("What about Friday?", lambda got: bool(re.search(r"Friday|tomorrow|today", got[1][1]))), ("And Monday?", lambda got: bool(re.search(r"Monday|tomorrow|today", got[1][1]))))  # the day before, Friday is "tomorrow"
talk("What's the weather", ("What about tomorrow", ("app", "Weather")), ("And in Denver", ("url", GOOGLE + "weather+in+Denver+tomorrow")), ("What about this weekend", ("url", GOOGLE + "weather+in+Denver+this+weekend")), ("And Savannah", ("url", GOOGLE + "weather+in+Savannah+this+weekend")))
talk("How far is Savannah", ("What about Charlotte", ("url", MAPS + "Charlotte")), ("And walking?", ("url", MAPS + "Charlotte&travelmode=walking")), ("What if I'm driving", ("url", MAPS + "Charlotte&travelmode=driving")))
talk("Pull up the news on Nvidia", ("What about AMD", ("url", "https://finance.yahoo.com/quote/AMD/news/")), ("And the chart", ("url", CHART + "AMD")))
talk("Find me a flight to Denver on Friday", ("Coming back Monday", ("url", FLIGHTS + "+Friday+returning+Monday")), ("Nonstop", lambda got: "nonstop" in got[1] and "returning+Monday" in got[1]))
talk("Who won the Panthers game", ("When do they play next", ("url", GOOGLE + "When+do+the+Panthers+play+next")))
talk("How far is Virginia Beach", ("Get me directions there", ("url", MAPS + "Virginia+Beach")), ("What's the weather there", ("url", GOOGLE + "weather+in+Virginia+Beach")))
talk("Let me know when MNQ hits 22,000", ("And 21,900", ("price watch", ("set", "CME_MINI:MNQ1!", "MNQ", [("hits", "21,900")]))), ("Make that 22,100", ("price watch", ("instead", "CME_MINI:MNQ1!", "MNQ", [("hits", "22,100")]))))
talk("Set a timer for 5 minutes", ("Make it 10", ("steps", [("timers", ("cancel", "<last>")), ("timer", (600, ""))])), ("Actually 15", ("steps", [("timers", ("cancel", "<last>")), ("timer", (900, ""))])), ("And 20 minutes", ("timer", (1200, ""))))
hour = lambda got: (got[0], got[1][0], got[1][1].hour, got[1][2], got[1][3].hour)
talk("Remind me tomorrow at 5 PM to call mom", ("Make that 6 PM", lambda got: hour(got) == ("reminder moved", "Call mom", 17, "Call mom", 18)), ("Actually 7 PM", lambda got: hour(got) == ("reminder moved", "Call mom", 18, "Call mom", 19)), ("Make it Friday", lambda got: got[0] == "reminder moved" and got[1][3].weekday() == 4 and got[1][3].hour == 19))
talk("Set an alarm for 7 AM", ("And 7:30 AM", lambda got: got[0] == "reminder" and (got[1][1].hour, got[1][1].minute) == (7, 30)))
talk("Pull up Nvidia", ("And AMD", ("url", CHART + "AMD")), ("What about Tesla", ("url", CHART + "TSLA")))  # charts have their own way

talk("How do you spell fiduciary", ("And entrepreneur", lambda got: got[1][1].startswith("entrepreneur: E")))
talk("Define contango", ("What about backwardation", ("define", "backwardation")))
talk("Add milk to my grocery list", ("And eggs", ("list", ("add", "grocery", ["Eggs"]))), ("Also bread and butter", ("list", ("add", "grocery", ["Bread", "Butter"]))))
talk("Open Messages", ("And Notes", ("app", "Notes")), ("And my calendar", ("app", "Calendar")))
talk("Search YouTube for golf tips", ("What about putting", ("url", "https://www.youtube.com/results?search_query=putting")), ("And chipping", ("url", "https://www.youtube.com/results?search_query=chipping")))
talk("Pull up pictures of dogs", ("And cats", ("url", GOOGLE + "pictures+of+cats&udm=2")))
talk("Play Ordinary by Alex Warren", ("What about Carry You Home", ("url", "https://www.youtube.com/results?search_query=Carry+You+Home+by+Alex+Warren")))
talk("How do you say thank you in Spanish", ("What about French", lambda got: "tl=fr" in got[1] and "thank+you" in got[1]), ("And good night", lambda got: "tl=fr" in got[1] and "good+night" in got[1]))
talk("Convert 100 dollars to euros", ("What about pounds", ("url", GOOGLE + "100+dollars+to+pounds")), ("And 200 dollars", ("url", GOOGLE + "200+dollars+to+pounds")))
talk("What's 20 points on MNQ", ("And 50 points", lambda got: got[1][1].startswith("$100")), ("What about on ES", lambda got: got[1][1].startswith("$2,500")))
talk("What time does Harris Teeter close", ("What about Publix", ("url", "https://www.google.com/maps/search/?api=1&query=Publix+near+me")))
talk("What's the score of the Panthers game", ("And the Hornets", ("url", GOOGLE + "What%27s+the+score+of+the+Hornets+game")))
talk("Set the volume to 50", ("A bit more", ("volume", ("by", 7))))
talk("Text mom I'm on my way", ("And dad", ("text", ("dad", "I'm on my way"))))
talk("Pull up the options chain for SPY", ("What about QQQ", ("url", "https://finance.yahoo.com/quote/QQQ/options/")))
talk("Find me a hotel in Savannah for Friday", ("What about Charlotte", lambda got: "hotels+in+Charlotte+Friday" in got[1]))

talk("Who makes Ozempic", ("What about Wegovy", lambda got: got[1][1].startswith("Novo Nordisk")), ("And Mounjaro", lambda got: got[1][1].startswith("Eli Lilly")))
talk("What's 50 points on ES", ("And 3 contracts", lambda got: got[1][1].startswith("$7,500")), ("What about 20 points", lambda got: got[1][1].startswith("$3,000")))
talk("Percent change from 187 to 203", ("What about 150 to 203", lambda got: got[1][1].startswith("Up 35")), ("And from 150 to 140", lambda got: got[1][1].startswith("Down 6")))
talk("Remind me to call mom at 5", ("And dad at 6", lambda got: got[0] == "reminder" and got[1][0] == "Call dad" and got[1][1].hour == 18))
talk("What's the weather in Denver tomorrow", ("What about Chicago on Friday", lambda got: "Chicago" in got[1] and "Friday" in got[1] and "Denver" not in got[1] and "tomorrow" not in got[1]))
talk("Shannon, what time is it in Tokyo", ("Shannon, what about London", lambda got: "London" in got[1][1]), ("Hey Shannon, and Paris", lambda got: "Paris" in got[1][1]))

talk("Set an alarm for 7 AM", ("Make it 7:30", lambda got: got[0] == "reminder moved" and (got[1][3].hour, got[1][3].minute) == (7, 30)), ("Actually 8", lambda got: got[0] == "reminder moved" and got[1][3].hour == 8))
talk("Set an alarm for 11 AM", ("Make it 1", lambda got: got[0] == "reminder moved" and got[1][3].hour == 13))
talk("Set a timer for 10 minutes", ("And another one for 5 minutes", ("timer", (300, ""))), ("Another one for 20 minutes", ("timer", (1200, ""))))
talk("Find me a hotel in Savannah", ("What about Charlotte", lambda got: "hotels+in+Charlotte" in got[1]), ("Two nights", lambda got: "Charlotte" in got[1] and got[1].endswith("Two+nights")), ("Under 200 dollars", lambda got: got[1].lower().endswith("two+nights+under+200+dollars")))
talk("Tee times in Denver for Saturday", ("What about Sunday", ("url", GOOGLE + "Denver+tee+times+Sunday")), ("And Torrey Pines", ("url", GOOGLE + "Torrey+Pines+tee+times+Sunday")))
talk("Pull up Fidelity's website", ("And their LinkedIn", ("url", GOOGLE + "Fidelity%27s+LinkedIn")))
talk("Text Katie I'm running late", ("And mom too", lambda got: got[0] == "text" and got[1][0] == "mom"), ("And tell dad", lambda got: got[0] == "text" and got[1][0] == "dad"))
talk("Directions to Charlotte", ("What about by train", ("url", MAPS + "Charlotte&travelmode=transit")), ("And by car", ("url", MAPS + "Charlotte&travelmode=driving")))
talk("What's a tick worth on ES", ("And crude", lambda got: "$10 a tick on CL" in got[1][1]), ("What about gold", lambda got: " on GC" in got[1][1]))
talk("What NFL games are on tonight", ("What about Sunday", ("url", GOOGLE + "NFL+games+Sunday")), ("And college football", ("url", GOOGLE + "college+football+games+Sunday")))
talk("Pull up pictures of Catalina Island", ("And Angel's Island", ("url", GOOGLE + "pictures+of+Angel%27s+Island&udm=2")), ("What about videos", ("url", "https://www.youtube.com/results?search_query=Angel%27s+Island")))
talk("Add eggs to my shopping list", ("And bacon", ("list", ("add", "shopping", ["Bacon"]))), ("And take off the bacon", ("list", ("done", "shopping", "bacon"))))
talk("Let me know when Nvidia hits 190", ("And AMD at 220", ("price watch", ("set", "AMD", "AMD", [("hits", "220")]))), ("And if it drops below 180", ("price watch", ("set", "AMD", "AMD", [("below", "180")]))))
talk("Who won the Clemson game", ("When do they play next", ("url", GOOGLE + "When+does+Clemson+play+next")))
talk("When does Micron report", ("And the news on it", ("url", "https://finance.yahoo.com/quote/MU/news/")))
talk("When does Micron report", ("Pull up their website", lambda got: "icron" in got[1]))
talk("Pull up a chart of Nvidia", ("And the news on it", ("url", "https://finance.yahoo.com/quote/NVDA/news/")), ("What about earnings", ("url", GOOGLE + "NVDA+next+earnings+date")))
talk("Pull up a chart of Nvidia", ("And the options", ("url", "https://finance.yahoo.com/quote/NVDA/options/")))

talk("Look up two bedroom apartments in Denver", ("What about one bedroom", ("url", GOOGLE + "one+bedroom+apartments+for+rent+in+Denver")), ("Under 1800", ("url", GOOGLE + "one+bedroom+apartments+for+rent+in+Denver+under+%241800")), ("And Capitol Hill", ("url", GOOGLE + "one+bedroom+apartments+for+rent+in+Capitol+Hill+under+%241800")),
     ("Pet friendly", lambda got: got[1].endswith("Capitol+Hill+with+pets+allowed+under+%241800")), ("What about two bedrooms in Cherry Creek under 2000", lambda got: "two+bedroom+apartments+for+rent+in+Cherry+Creek+with+pets+allowed+under+%242000" in got[1]))
talk("Find me an apartment in Boulder", ("What about downtown", ("url", GOOGLE + "apartments+for+rent+in+downtown+Boulder")), ("A studio", lambda got: "studio+apartments" in got[1]))
talk("Set a reminder for tomorrow at noon to call the front office", ("And another one at 3 to email Katie", lambda got: got[0] == "reminder" and got[1][0] == "Email Katie" and got[1][1].hour == 15), ("Make that 4", lambda got: got[0] == "reminder moved" and got[1][3].hour == 16), ("Cancel that reminder", lambda got: got[0] == "reminder off" and got[1][0] == "Email Katie" and got[1][1].hour == 16))
talk("Set a timer for 5 minutes", ("Cancel that timer", ("timers", ("cancel", "<last>"))))
talk("Go to Barstool Sports", ("And ESPN", ("url", "https://www.espn.com")))
talk("Order a pizza from Domino's", ("What about Papa John's", ("url", "https://www.papajohns.com")))
talk("When is the next Fed meeting", ("What about CPI", ("url", "https://www.forexfactory.com/calendar?month=this")), ("And the jobs report", ("url", "https://www.forexfactory.com/calendar?month=this")))
talk("What did CPI come in at", ("What about jobless claims", ("url", "https://www.forexfactory.com/calendar?week=this")))
talk("How many ounces in a gallon", ("What about a liter", lambda got: got[1][1].startswith("33.8")), ("And a cup", lambda got: got[1][1].startswith("8 ")))
talk("Find me golf shoes on Amazon", ("What about on Dick's", ("url", GOOGLE + "site%3Adickssportinggoods.com+golf+shoes")), ("And FootJoy ones", ("url", GOOGLE + "site%3Adickssportinggoods.com+FootJoy+golf+shoes")), ("What about Nike ones", ("url", GOOGLE + "site%3Adickssportinggoods.com+Nike+golf+shoes")))
talk("What time does the sun set", ("What about tomorrow", ("url", GOOGLE + "sunset+time+tomorrow")), ("And Saturday", ("url", GOOGLE + "sunset+time+Saturday")))
talk("Where's my resume", ("And my cover letter", ("file", ("cover letter", "show"))))
talk("Text Mom I love you", ("And Dad", ("text", ("Dad", "I love you"))))
talk("How do I get to Bethpage Black", ("Any tee times there Saturday", lambda got: got[1].startswith(GOOGLE + "Bethpage+Black+tee+times")))
talk("Email Katie", ("Call her", lambda got: got[0] == "call" and got[1][0] == "Katie"))

talk("Look up things to do in Savannah", ("What about restaurants", ("url", "https://www.google.com/maps/search/?api=1&query=restaurants+in+Savannah")), ("And hotels", ("url", "https://www.google.com/travel/search?q=hotels+in+Savannah")))
talk("Pull up a chart of MNQ", ("And the news on it", ("url", GOOGLE + "Nasdaq+futures&tbm=nws")), ("What about ES", ("url", GOOGLE + "S%26P+500+futures&tbm=nws")))
talk("Pull up a chart of Nvidia", ("And the options", ("url", "https://finance.yahoo.com/quote/NVDA/options/")), ("What about AMD", ("url", "https://finance.yahoo.com/quote/AMD/options/")))
talk("Go to YouTube and search for golf swing drills", ("What about short game drills", ("url", "https://www.youtube.com/results?search_query=short+game+drills")))
talk("Find coffee near me", ("What about donuts", ("url", "https://www.google.com/maps/search/?api=1&query=donuts+near+me")), ("And breakfast", ("url", "https://www.google.com/maps/search/?api=1&query=breakfast+near+me")))
talk("What's the weather this weekend", ("What about next weekend", ("app", "Weather")), ("And at Virginia Beach", ("url", GOOGLE + "weather+in+Virginia+Beach+next+weekend")))
talk("Set a timer for 20 minutes", ("How much time is left", ("timers", "left")), ("Add five minutes", ("timers", ("add", "", 300))))
talk("What's 7 times 8", ("What about 7 times 9", ("answer", ("say", "63"))), ("And divided by 3", ("answer", ("say", "21"))), ("Plus 4", ("answer", ("say", "25"))))
talk("Search for Titleist wedges", ("What about Callaway", ("url", GOOGLE + "site%3Acallawaygolf.com+wedges")), ("On Amazon", ("url", "https://www.amazon.com/s?k=wedges")))
talk("Open Reminders", ("And Notes and Messages", ("steps", [("app", "Notes"), ("app", "Messages")])))
talk("Who's playing Thursday night football", ("What about Sunday night football", ("url", GOOGLE + "Sunday+night+football+game")))
talk("Pull up my email", ("Find the one from Fidelity", lambda got: got[1].endswith("#search/from%3AFidelity")), ("And the one from the front office", lambda got: got[1].endswith("#search/from%3A%28front+office%29")))
talk("Next tab", ("And the next one", ("tab", ("next", [], None))))
talk("Flip a coin", ("Again", lambda got: got[1][1] in ("Heads.", "Tails.")), ("One more time", lambda got: got[1][1] in ("Heads.", "Tails.")))

talk("Search YouTube for golf tips", ("What about pudding?", ("url", "https://www.youtube.com/results?search_query=putting")))
talk("Look up how to make vanilla sauce", ("What about pudding", lambda got: "pudding" in got[1]))
talk("Set a timer for 5 minutes", ("At 2 minutes.", ("timers", ("add", "", 120))))
talk("Find me an apartment in Denver", ("Het Friendly", lambda got: "pets+allowed" in got[1]))
for heard in ("and Footjoy Ones.", "And FootJoy Once.", "and Foot Joy 1s."):
    talk("Find me golf shoes on Amazon", (heard, lambda got: got[1].startswith("https://www.amazon.com/s?k=Foot") and "golf+shoes" in got[1] and "site" not in got[1]))

# what isn't one: he's talking about something else
for first in ("What time is it in Tokyo", "How far is Savannah", "What's the weather in Denver", "Remind me at 5 to call mom", "Text mom I'm on my way"):
    for text in ("Set an alarm at ten and label it as meeting", "Give the cat her medicine", "Can you find out if they have maple donuts", "I'd like it to be a place that serves good burgers", "I need to get there sooner", "Just tell them the number is on the door", "Yeah, that will be okay. I'm close to it",
                 "Translate the sentence she sold sea shells into Spanish", "Is there a better way", "There has to be a reason", "Well, are there any", "They said it's fine", "It needs a header", "What does it mean when they say that"):
        start()
        say(first)
        got = following.on(text)
        check(f"{text}  (after {first})", got, None)
start()
say("Remind me at 6 to call mom")
check("Turn off the alarm  (a reminder isn't one)", following.on("Turn off the alarm"), None)
start()
say("Set an alarm for 7 AM")
check("Turn off that alarm", (following.on("Turn off that alarm") or ("",))[0], "reminder off")
for text in ("What about London", "And in Denver", "And at the office"):
    start()
    say("Remind me at 6 to call mom")
    check(f"{text}  (a place isn't part of a reminder)", following.on(text), None)

# what isn't one
for first in ("Search YouTube for golf tips", "Open Notes", "Pull up pictures of dogs", "Add milk to my grocery list", "Play Ordinary by Alex Warren", "Define contango"):
    for text in ("And thanks", "And then we can talk", "And the header is broken", "And fix the header", "Also the logo needs work", "And what do you think", "Also I need a new chart color", "Or maybe not", "And that's it", "And it works"):
        start()
        say(first)
        got = commands.parse(commands.fix_words(text))
        check(f"{text}  (after {first})", not got or got[0] == "answer", True)
for first in ("Pull up Nvidia", "What time is it in Tokyo", "Remind me at 5 to call mom", "How far is Savannah", "Set a timer for 5 minutes", "Is the market open tomorrow"):
    for text in ("Thanks", "Okay cool", "And what do you think about it", "Now fix the header", "Also, add a button", "What about the design", "No, that's fine", "Make it blue", "Make it shorter", "Make it a PDF", "And then we can ship it", "What about you", "And you",
                 "What about it", "Actually, I like it", "Now what", "And why", "Or not", "Make it make sense", "And the other thing", "What about the memo", "They look great", "Send it there", "So there", "Is it done"):
        start()
        say(first)
        got = commands.parse(commands.fix_words(text))
        check(f"{text}  (after {first})", not got or got[0] not in ("answer", "reminder", "reminder moved", "timer", "steps", "url") or got[0] == "answer" and got[1][1] in ("Anytime.", "You got it.", "Happy to help.", "No problem.", "Any time.", "Sure thing."), True)
start()
say("What time is it in Tokyo")
following.BEFORE["time"] -= 200
check("too long ago", commands.parse("What about London?"), None)
start()
say("What time is it in Tokyo")
following.forget()
check("something went to Claude in between", commands.parse("What about London?"), None)
start(CLAUDE)
say("What time is it in Tokyo")
following.BEFORE["time"] -= 60
check("a while later, in Claude", commands.parse("What about London?"), None)
start()
say("What time is it in Tokyo")
check("sure of it, so no second guess at what it heard", commands.how_sure("What about London?"), 2)
check("and nothing changed by asking", following.BEFORE["text"], "What time is it in Tokyo")

# a reminder that only had a time gets its name next
when = lambda got: (got[0], got[1][2], (got[1][1].hour, got[1][1].minute), got[1][1] == got[1][3])
for ask, name, wanted in (("Set a reminder for 12 25 p.m.", "To call Katie", "Call Katie"), ("Set a reminder for 12:25 PM", "It's for lunch with mom", "Lunch with mom"), ("Remind me at 12:25 PM", "Call it gym", "Gym"), ("Set a reminder for 12:25 PM", "About the dentist", "The dentist")):
    talk((ask, lambda got: got[0] == "reminder" and got[1][0] == "Reminder"), (name, lambda got: when(got) == ("reminder moved", wanted, (12, 25), True)))
talk("Set a reminder for 12:25 PM", ("To call Katie", lambda got: got[1][2] == "Call Katie"), ("Make that 1 PM", lambda got: got[0] == "reminder moved" and got[1][0] == "Call Katie" and got[1][3].hour == 13))
talk("Remind me at 6 PM", ("Make it 7", lambda got: got[0] == "reminder moved" and got[1][3].hour == 19))
talk("Set a reminder for 12:25 PM", ("To eat lunch", lambda got: got[1][2] == "Eat lunch"), app=CLAUDE)
talk(("Set a reminder", ("answer", ("say", controls.WHAT_FOR))), ("To call Katie at 5 PM", lambda got: got[0] == "reminder" and got[1][0] == "Call Katie" and got[1][1].hour == 17))
start()
say("Remind me at 6 PM to call mom")
check("one that has a name keeps it", say("It's for lunch"), None)
start()
say("Set a reminder for 12:25 PM")
following.BEFORE["time"] -= 60
check("a minute later it's about something else", say("It's for lunch"), None)

# a map with directions that's still up, long after you asked
LIVE = "https://www.google.com/maps/dir//Hilton+Head+Island,+SC/@32.18,-80.75,12z/data=!4m8!4m7!1m0!1m5!1m1"
FROM = "https://www.google.com/maps/dir/Savannah,+GA/Hilton+Head+Island,+SC/@32.18,-80.75,12z/data=!4m8"
for page, words, wanted in ((LIVE, "Make it walking", "Hilton+Head+Island%2C+SC&travelmode=walking"), (LIVE, "What about by bike?", "Hilton+Head+Island%2C+SC&travelmode=bicycling"), (LIVE, "What about Pinehurst?", "Pinehurst"), (LIVE, "Make it Savannah instead", "Savannah"),
                            (FROM, "How long if I take the train", "Hilton+Head+Island%2C+SC&origin=Savannah%2C+GA&travelmode=transit"), ("https://www.google.com/maps/dir/?api=1&destination=Virginia+Beach", "What about walking?", "Virginia+Beach&travelmode=walking")):
    start("com.apple.Safari")
    controls.FRONT.update(page=page)
    check(f"{words}  (the map's been up a while)", commands.parse(words), ("url", MAPS + wanted))
for page in ("https://www.google.com/maps/@32.18,-80.75,12z", "https://www.cnbc.com/", ""):
    start("com.apple.Safari")
    controls.FRONT.update(page=page)
    check(f"Make it walking  (nothing to change on {page or 'no page'})", commands.parse("Make it walking"), None)

# you asked for one map, and then clicked your way to another
start("com.apple.Safari")
say("Directions to Savannah")
later(5)
controls.FRONT.update(page="https://www.google.com/maps/search/coffee+shops/@39.7,-89.6,12z")
check("only the ones open now  (a list is up now, not the way to Savannah)", commands.parse("Only the ones open now"), ("url", "https://www.google.com/maps/search/?api=1&query=coffee+shops+open+now"))
start("com.apple.Safari")
say("Find coffee near me")
later(5)
controls.FRONT.update(page="https://www.google.com/maps/dir/?api=1&destination=Virginia+Beach")
check("make it walking  (the way to the beach is up now, not coffee)", commands.parse("Make it walking"), ("url", MAPS + "Virginia+Beach&travelmode=walking"))

# the page in front of you wins over what you did a minute ago somewhere else
YT, AMAZON, CHART_UP = "https://www.youtube.com/results?search_query=", "https://www.amazon.com/s?k=", "https://www.tradingview.com/chart/?symbol=NVDA"
WALMART = "https://www.walmart.com/search?q="
for first, then_page, words, wanted in (
    (None, AMAZON + "golf+gloves", "What about Walmart?", ("url", WALMART + "golf+gloves")), ("Search YouTube for golf tips", AMAZON + "putters", "What about Walmart?", ("url", WALMART + "putters")), ("Pull up a chart of Nvidia", AMAZON + "putters", "What about Walmart?", ("url", WALMART + "putters")),
    ("Search YouTube for golf tips", None, "What about Walmart?", ("url", WALMART + "golf+tips")), ("Search Amazon for putters", None, "What about Walmart?", ("url", WALMART + "putters")), ("Search Amazon for putters", AMAZON + "putters&rh=n%3A1&ref=nb", "What about Walmart?", ("url", WALMART + "putters")),
    ("Search YouTube for golf tips", CHART_UP, "What about the cat?", None),
):
    start("com.apple.Safari")
    if first:
        say(first)
    else:  # a search you typed yourself, and then another tab
        controls.FRONT.update(page=YT + "mrbeast")
        commands.parse("Now Tiger Woods")
    if then_page:
        controls.FRONT.update(page=then_page)
    later(5)
    commands.LAST.clear()
    check(f"{words}  (after {first or 'a search you typed'}, with {(then_page or 'the same page')[8:40]} up)", commands.parse(words), wanted)
start("com.apple.Safari")
controls.FRONT.update(page=YT + "mrbeast")
commands.parse("Now Tiger Woods")
controls.FRONT.update(page=CHART_UP)
commands.LAST.clear()
check("a search you typed isn't what a chart is about", commands.parse("What about the cat?"), None)

# what sort of thing a few words are
for words, sort in (("20 percent", "percent"), ("$50", "money"), ("10 minutes", "length"), ("half an hour", "length"), ("6:30", "clock"), ("6 PM", "clock"), ("noon", "clock"), ("Friday", "day"), ("this weekend", "day"), ("tomorrow morning", "day"), ("22,000", "number"), ("fifteen", "number"), ("Virginia Beach", "name"), ("my girlfriend", "person"), ("the chart", "thing")):
    check(f"sort of: {words}", following.sort_of(words), sort)
print(f"{checked} follow-ups checked, {wrong} wrong")
sys.exit(bool(wrong))
