"""Checks picking.py: "the second one", "go to the first one", "the one from Golf Digest", "the next one", with a page of results up. Run: python3 test_picking.py"""

import sys
import tempfile
import time
from pathlib import Path

import commands
import controls
import following
import lessons
import onward
import picking

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Spotify", "Safari", "Notes", "Mail", "Messages", "Reminders", "Calendar", "Claude", "Weather")}
lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"
checked = wrong = 0
GOOGLE, TUBE, SHOP = "https://www.google.com/search?q=best+putting+drills", "https://www.youtube.com/results?search_query=putting+drills", "https://www.amazon.com/s?k=putters"
MAP, STORY, VIDEO = "https://www.google.com/maps/search/coffee+shops/@39.7,-89.6,12z", "https://www.example.com/story/putting", "https://www.youtube.com/watch?v=abc123"
CHART, NEWS, MAIL = "https://www.tradingview.com/chart/?symbol=NASDAQ%3ANVDA", "https://www.cnbc.com/markets/", "https://mail.google.com/mail/u/0/#inbox"


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


def begin(page, app="com.apple.Safari", ago=0):
    onward.ABOUT.clear(), picking.PICKED.clear()
    commands.DID.clear(), commands.OPENED.clear(), commands.LAST.clear(), following.forget()
    controls.FRONT.update(app=app, page=page, title="")


def say(words):
    """Says it. A click takes you to a page of its own."""
    said = commands.fix_words(words)
    action, page = commands.parse(said), controls.FRONT["page"]
    if action:
        picking.picked(action, page)
        following.did(said, action)
        last = action[1][-1] if action[0] == "steps" else action
        if last[0] == "click":
            controls.FRONT["page"] = VIDEO if "youtube" in page else STORY
    return action


def nth(number, kind=""):
    return "click", ("", number, kind)


def back(page, step):
    return "steps", [("back to", page), step]


# with a page of results up, however it got there
for page in (GOOGLE, TUBE, SHOP, MAP, "https://www.youtube.com/", "https://www.youtube.com/@goodgood", "https://www.google.com/search?q=putters&udm=28", "https://news.google.com/search?q=fed", "https://www.ebay.com/sch/i.html?_nkw=putters", "https://www.reddit.com/search/?q=putters"):
    for said, number in {
        "The second one": 2, "Second one": 2, "Go to the second one": 2, "Show me the second one": 2, "Take me to the second one": 2, "Pull up the first one": 1, "Bring up the third one": 3, "Let me see the second one": 2, "Check out the second one": 2, "Look at the first one": 1, "I want the second one": 2,
        "Let's look at the third one": 3, "The first one": 1, "Get the first one": 1, "View the second one": 2, "See the last one": -1, "Go into the second one": 2, "Pick the third one": 3, "Try the second one": 2, "What about the third one": 3, "How about the fourth one": 4, "I'll take the second one": 2, "Okay, the second one": 2,
        "Shannon, the second one": 2, "Now the third one": 3, "Open up the second one": 2, "The third one down": 3, "Number two": 2, "The top one": 1, "Click the first one": 1, "Open the first one": 1, "Let me look at the second one please": 2, "Open the last one": -1, "Can you open the second one": 2, "The fifth one": 5,
    }.items():
        begin(page)
        did = say(said)
        check(f"{page[8:40]} > {said}", did and did[0] == "click" and did[1][:2] == ("", number) and did[1][2] in ("", "result", "video"), did)
for said, wanted in {"The third result": nth(3, "result"), "First result": nth(1, "result"), "Second link": nth(2, "link"), "Go to the top result": nth(1, "result"), "Show me the second article": nth(2, "result"), "Open the second one in a new tab": ("click", ("", 2, "", 0, "new tab")), "The second one in a new tab": ("click", ("", 2, "", 0, "new tab"))}.items():
    begin(GOOGLE)
    did = say(said)
    check(f"Google > {said}", did and did[0] == "click" and did[1][1] == wanted[1][1] and did[1][3:] == wanted[1][3:], did)
for said in ("The second video", "Show me the second video", "Watch the second one", "Let me watch the second one"):
    begin(TUBE)
    did = say(said)
    check(f"YouTube > {said}", did and did[0] == "click" and did[1][1] == 2, did)

# other ways people put it
for page, said, has in (
    (GOOGLE, "I'll go with the first one", "'', 1"), (GOOGLE, "Give me the second one", "'', 2"), (GOOGLE, "The second one down looks good", "'', 2"), (GOOGLE, "Uh the second one", "'', 2"), (GOOGLE, "Just the top one", "'', 1"), (GOOGLE, "Click into the first one", "'', 1"), (GOOGLE, "Pull that first one up", "'', 1"),
    (GOOGLE, "Open that second link up", "'', 2"), (GOOGLE, "Bring me to the third one", "'', 3"), (GOOGLE, "Whatever Golf Digest has", "from Golf Digest"), (GOOGLE, "Go ahead and open the second one", "'', 2"), (GOOGLE, "Let's try number two", "'', 2"), (GOOGLE, "Can you pull up that third one for me", "'', 3"),
    (TUBE, "Put the second one on", "'', 2"), (TUBE, "Throw on the second one", "'', 2"), (TUBE, "Play the longest one", "sp=EgIYAg"), (TUBE, "The shorter one", "sp=EgIYAQ"), (TUBE, "Play the newest one", "sp=EgIIBA"), (TUBE, "The one with the most views", "sp=CAM"), (TUBE, "Play the most popular one", "sp=CAM"),
    (SHOP, "Open the first one up", "'', 1"), (SHOP, "Hmm, the third one sounds good", "'', 3"), (SHOP, "I think the second one", "'', 2"),
    (MAP, "What's the drive to the third one", "'', 3, '', 0, 'directions'"), (MAP, "Show me the way to the second one", "'', 2, '', 0, 'directions'"), (MAP, "Which way to the first one", "'', 1, '', 0, 'directions'"), (MAP, "Directions to the closest one", "maps/dir/?api=1&destination=coffee+shops"), (MAP, "Take me to the nearest one", "maps/dir/?api=1&destination=coffee+shops"),
    (MAP, "How far is the closest one", "maps/dir/?api=1&destination=coffee+shops"),
):
    begin(page)
    did = say(said)
    check(f"{page[8:30]} > {said}", did and has in str(did), did)
# and a second round of those
for page, said, has in (
    (GOOGLE, "Go in the second one", "'', 2"), (GOOGLE, "Can we look at the first one", "'', 1"), (GOOGLE, "Load the second one", "'', 2"), (GOOGLE, "I'm gonna go with the third one", "'', 3"), (GOOGLE, "The one that talks about distance control", "'distance control'"), (GOOGLE, "The one that explains lag putting", "'lag putting'"),
    (GOOGLE, "Take the second", "'', 2"), (GOOGLE, "I wanna see the third one", "'', 3"), (GOOGLE, "Let's open up number five", "'', 5"), (GOOGLE, "Check the first link out", "'', 1"), (GOOGLE, "We should look at the second one", "'', 2"), (TUBE, "Click the second thumbnail", "'', 2"), (TUBE, "Play me the second one", "'', 2"),
    (SHOP, "Let me see the TaylorMade one", "'TaylorMade'"), (SHOP, "Open the Odyssey one", "'Odyssey'"), (SHOP, "Show me the most expensive one", "price-desc"),
    (MAP, "How far's the first one", "'', 1, '', 0, 'directions'"), (MAP, "I want to go to the second one", "'', 2"), (MAP, "Give me directions to number two", "'', 2, '', 0, 'directions'"), (MAP, "Directions to the Starbucks one", "'Starbucks', 0, '', 0, 'directions'"), (MAP, "How do I get to the one on Main Street", "'Main Street', 0, '', 0, 'directions'"),
    (MAP, "How many minutes to the second one", "'', 2, '', 0, 'directions'"), (MAP, "Can I walk to the second one", "'', 2, '', 0, 'directions walking'"), (MAP, "What's the closest one", "query=closest+coffee+shops"),
):
    begin(page)
    did = say(said)
    check(f"{page[8:30]} > {said}", did and has in str(did), did)
for said, mode in {"Take me": "", "Give me directions": "", "How long's the drive": "", "Drive there": "", "What's the distance": "", "Can I walk there": "walking", "How long would it take to bike there": "bicycling", "Get me there": "", "How far is that on foot": "walking", "Can I take the bus there": "transit", "How many miles is it": "", "Is that close?": "", "Is it far?": "", "Is it far from here": "", "Let's go": "", "Okay, let's go there": "", "How long will it take?": "", "How long is the drive": "", "How long would it take to get there from here": "", "What's the distance on that": "", "How close is it": ""}.items():
    begin("https://www.google.com/maps/place/Second+Cup/data=!19sChIJ2abc?rclk=1")
    did = say(said)
    check(f"a place > {said}", did and did[0] == "url" and "ChIJ2abc" in did[1] and (f"travelmode={mode}" in did[1] if mode else True), did)
for said in ("Ok, let's go with that", "Let's go with 8:30", "Let's go with 2%.", "No, we will just walk in.", "Walk in.", "Is it walk-in?", "How long is it open?", "Yes, let's go ahead and do that for now.", "Let's go for that.", "Nearby and.", "How do I get that?", "Let's go for the 6:00.", "Let's go 10.", "Looking for a place nearby.",
    "Yes, I'm close.", "Let's go with the 3:05, please", "How long will it take to show up?", "What's nearby", "Let's go with that one", "In how long?", "How long will it take for you to get here?", "I want to take that", "Should I take it", "Can you take that down", "How do I open it", "What is it like from there",
    "Call them", "What are their hours", "Read the reviews", "Go back", "Save it", "What time do they close", "Is it any good", "How long is the wait", "How long have they been open"):
    begin("https://www.google.com/maps/place/Second+Cup/data=!19sChIJ2abc?rclk=1")
    did = say(said)
    check(f"a place, not the way there > {said}", "maps/dir" not in str(did), did)
for said in ("What's the quickest way there", "How many minutes away is it", "Start directions", "Is it far", "Start navigation", "Get directions", "How many minutes is that", "Is that close"):
    begin("https://www.google.com/maps/place/Second+Cup/data=!19sChIJ2abc?rclk=1")
    did = say(said)
    check(f"a place > {said}", did and did[0] == "url" and "ChIJ2abc" in did[1], did)

# by what it is, instead of its number
for page, said, words in (
    (GOOGLE, "The one from Golf Digest", "from Golf Digest"), (GOOGLE, "Open the one from Golf Digest", "from Golf Digest"), (GOOGLE, "The Golf Digest one", "Golf Digest"), (GOOGLE, "Go to the Golf Digest one", "Golf Digest"), (GOOGLE, "Show me the one about lag putting", "lag putting"),
    (GOOGLE, "The one that says five easy drills", "five easy drills"), (GOOGLE, "The article from Golf Digest", "from Golf Digest"), (GOOGLE, "Let me read the one from Golf Digest", "from Golf Digest"), (GOOGLE, "What about the one from Golf Digest", "from Golf Digest"), (GOOGLE, "The Reddit one", "Reddit"),
    (TUBE, "The one by Rick Shiels", "by Rick Shiels"), (TUBE, "The Rick Shiels one", "by Rick Shiels"), (TUBE, "Play the Rick Shiels one", "by Rick Shiels"), (TUBE, "The one from Rick Shiels", "by Rick Shiels"), (TUBE, "Watch the one with Bryson", "Bryson"), (TUBE, "The Rick Shiels video", "by Rick Shiels"),
    (MAP, "Check the one on Cameron Street. They always have openings", "Cameron Street"), (MAP, "The one on Main Street", "Main Street"), (MAP, "The Starbucks one", "Starbucks"),
):
    begin(page)
    did = say(said)
    check(f"{page[8:30]} > {said}", did and did[0] == "click" and did[1][0].lower() == words.lower() and not did[1][1], did)

# after you've opened one of them: back to the list, and the next one
for page, front in ((GOOGLE, STORY), (TUBE, VIDEO)):
    begin(page)
    say("Click the second one")
    check("it opened", controls.FRONT["page"] == front)
    did = say("The third one")
    check(f"{page[8:30]} > the third one, from the second", did and did == back(page, nth(3)), did)
begin(GOOGLE)
say("Open the first one")
did = say("The next one")
check("the next one", did == back(GOOGLE, nth(2)), did)
did = say("Next one")
check("and the next", did == back(GOOGLE, nth(3)), did)
did = say("Try the next one")
check("and the one after that", did == back(GOOGLE, nth(4)), did)
did = say("The one before that")
check("the one before that", did == back(GOOGLE, nth(3)), did)
did = say("Go back to the first one")
check("back to the first one", did == back(GOOGLE, nth(1)), did)
did = say("What about the one from Golf Digest")
check("another one, by its name", did == back(GOOGLE, ("click", ("from Golf Digest", 0, ""))), did)
for said, number in {"Move on to the next one": 3, "Keep going, next one": 3, "Not that one, the next one": 3, "And the one after": 3, "Previous one": 1, "Okay next": 3, "Next": 3, "What's the next one": 3, "Go back and try the third one": 3, "Back to the results and open the fourth one": 4, "Next one please": 3, "No, the first one": 1, "Skip to the fourth one": 4}.items():
    begin(GOOGLE)
    say("Open the second one")
    did = say(said)
    check(f"from the second, {said}", did and did[0] == "steps" and did[1][-1][0] == "click" and did[1][-1][1][:2] == ("", number), did)
begin(TUBE)
say("Play the second one")
did = say("Next")
check("next, with a video on, is the next video", did == ("media", "next"), did)
begin(GOOGLE)
say("Open the first one")
controls.FRONT["page"] = GOOGLE  # you went back by yourself
did = say("The next one")
check("the next one, when you're back at the list", did == nth(2), did)
begin(TUBE)
say("Play the first one")
did = say("Next one")
check("with a video on, next is the next video", did == ("media", "next"), did)
begin(GOOGLE)
say("Open the first one")
controls.FRONT["page"] = VIDEO  # Google's first result was a video
did = say("The next one")
check("a video, but from Google: the next result", did == back(GOOGLE, nth(2)), did)
begin(GOOGLE)
say("Open the first one")
picking.PICKED["time"] -= 3600
did = say("The third one")
check("an hour later it could be anything", did is None or did[0] != "steps", did)
begin(GOOGLE)
say("Open the first one")
controls.FRONT["page"] = CHART
did = say("The third one")
check("on a chart since: something else", did is None or did[0] not in ("steps", "click"), did)

# with something picked a minute ago, the page's own words still mean the page
for said, kinds in {"Next page": ("url", "press any"), "Go to the next page": ("url", "press any"), "Previous page": ("url", "browser", "tab"), "Go to the second page": ("url", "click"), "Page two": ("browser", "url", "click"), "Next tab": ("tab",), "Next song": ("media", "spotify"), "Previous tab": ("tab",), "Next week": ("url", None), "The first page": ("url", "browser", "tab", None)}.items():
    for front in (GOOGLE, STORY):
        begin(GOOGLE)
        say("The second one")
        controls.FRONT["page"] = front
        did = say(said)
        check(f"after picking one, {front[8:22]} > {said}", (did[0] if did else None) in kinds, did)

# a front page isn't a list of results, but its stories are still in order
HOME, PIECE = "https://www.espn.com/", "https://www.espn.com/nba/story/_/id/1/trade"
begin(HOME)
check("the second story, on a front page", say("The second story") == nth(2, "result"))
begin(HOME)
check("the second one of what?", (say("The second one") or ("",))[0] not in ("click", "steps"))
begin(TUBE)
say("The first one")
controls.FRONT["page"] = HOME
picking.picked(nth(1), HOME, PIECE)  # "click the first story", there
controls.FRONT["page"] = PIECE
did = say("The next one")
check("the next one goes on from the last page you picked on", did == back(HOME, nth(2)), did)
controls.FRONT["page"] = HOME  # you went back
did = say("Open the third story")
check("back on it, the third story is right there", did and did[0] == "click" and did[1][1] == 3, did)
controls.FRONT["page"] = HOME
did = say("The next one")
check("and so is the next one", did and did[0] == "click" and did[1][1] == 4, did)

# a map of places: the way to one of them
for said, number in {"Directions to the second one": 2, "Take me to the first one": 1, "How do I get to the third one": 3, "How far is the second one": 2, "Navigate to the first one": 1, "Get me directions to the second one": 2, "How long does it take to get to the first one": 1, "Drive to the second one": 2}.items():
    begin(MAP)
    did = say(said)
    wanted = ("click", ("", number, "", 0, "directions"))
    check(f"places > {said}", did == wanted or said == "Take me to the first one" and did in (wanted, nth(1)), did)
begin(MAP)
say("Click the second one")
controls.FRONT["page"] = "https://www.google.com/maps/place/Second+Cup/data=!4m7!3m6!1s0x1:0x2!8m2!3d39.7!4d-89.6!16s!19sChIJ2abc?rclk=1"
for said in ("Directions", "Get me directions", "How far is it", "Take me there", "How do I get there", "How long does it take to get there"):
    did = commands.parse(said)
    check(f"a place > {said}", did and did[0] == "url" and "maps/dir" in did[1] and "Second+Cup" in did[1] and "ChIJ2abc" in did[1], did)

# not these
for page in (GOOGLE, TUBE, SHOP):
    for said in ("I'd like to see the movie Missing Link", "I want to see The Missing Link.", "I'd like one with booth seating", "Can I get one for 2:00 this afternoon?", "Okay, I'll take one for tomorrow.", "I'm looking for one in Austin, Texas", "I need one with a full bar", "I need one in Rochester, New York, that's cheap", "Skip the first option", "I think I can look into that one. I'll take that one.", "Yeah, give me one with decent reviews",
        "I'd like one for my wife", "Get me one by Friday", "Let me get one with fries", "Give me one from the fridge", "What do you think about the second one", "Do you like the first one", "Would you buy the second one", "Did you see the first one", "Can you explain the second one", "Tell me more about the first one", "Is it the second one", "Was it the first one", "Choose the option from the given choices that is most like the term", "Pick the one from the following list that means happy", "Play the video from the start", "Play the video from the beginning", "Play the video at 1.5 speed", "Play the video in full screen", "Show me the page in Spanish", "Read me the page in the other tab", "Open the page on my phone", "Watch the video from 2 minutes in", "What's the second one about", "Which one is the best", "Is the second one any good", "I like the second one better than the first one", "What's the difference between the first one and the second one", "The second one is wrong", "Tell me about the second one", "One second", "Give me a second", "Wait one second",
                 "The second time around", "First of all", "Why is the first one so expensive", "Compare the first one and the second one", "The first one was better", "No the first one was fine"):
        begin(page)
        did = say(said)
        check(f"not picking: {page[8:30]} > {said}", did is None or did[0] not in ("click", "steps") or did[0] == "steps" and "'click'" not in str(did), did)
for page in (CHART, MAIL, STORY, "https://www.tradingview.com/symbols/NASDAQ-NVDA/", "https://www.google.com/maps/dir/?api=1&destination=Savannah", "https://docs.google.com/document/d/1/edit", ""):
    for said in ("The second one", "The one from Golf Digest", "Number two", "The Rick Shiels one"):
        begin(page)
        did = say(said)
        check(f"not a list: {page[8:36]} > {said}", did is None or did[0] not in ("click", "steps"), did)
begin("", "com.anthropic.claudefordesktop")
for said in ("The second one", "Go with the first one", "The one from Golf Digest", "Number two", "Show me the second one"):
    did = say(said)
    check(f"in Claude's window it's for Claude: {said}", did is None, did)
begin(SHOP)
did = say("The cheapest one")
check("a store sorts by itself", did and did[0] == "url" and "price-asc" in did[1], did)
begin(SHOP)
did = say("The red ones")
check("and looks for red ones", did and did[0] == "url" and "red" in did[1].lower(), did)

# the ears know it's a command
begin(GOOGLE)
check("how sure", commands.how_sure("The second one.") == 2 and commands.how_sure("The one from Golf Digest.") == 2, (commands.how_sure("The second one."), commands.how_sure("The one from Golf Digest.")))

print(f"{checked} checks on picking one of the things on a page, {wrong} wrong")
sys.exit(1 if wrong else 0)
