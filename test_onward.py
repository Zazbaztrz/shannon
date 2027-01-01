"""Checks onward.py: the next thing you say, going on from the last one. "Same thing on Amazon", "three more times", "put it back", "how tall is he?". Run: python3 test_onward.py"""

import sys
import tempfile
import time
from pathlib import Path

import commands
import controls
import following
import lessons
import onward

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Spotify", "Safari", "Notes", "Mail", "Messages", "Reminders", "Calendar", "Zoom", "Claude", "Weather")}
lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"
checked = wrong = 0
NEWS, CLAUDE = ("com.apple.Safari", "https://www.cnbc.com/markets/"), ("com.anthropic.claudefordesktop", "")


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


def begin(place=NEWS):
    onward.ABOUT.clear()
    commands.DID.clear(), commands.OPENED.clear(), commands.LAST.clear(), following.forget()
    controls.FRONT.update(app=place[0], page=place[1], title="")
    if place[1]:
        commands.remember(("url", place[1]))
        commands.DID.clear()


def say(words, moves=True):
    """Says it, and if it works, the page or app it opens is what's in front for the next one."""
    said = commands.fix_words(words)
    action = commands.parse(said)
    if not action:
        following.forget()
        onward.heard(said, None)
        return None
    onward.heard(said, action)
    following.did(said, action)
    last = action[1][-1] if action[0] == "steps" else action
    if moves and last[0] == "url" and last[1]:
        controls.FRONT.update(app="com.apple.Safari", page=last[1], title="")
    elif moves and last[0] == "app":
        controls.FRONT.update(app=last[1], page="", title="")
    return action


def after(*said):
    begin()
    return [say(one) for one in said][-1]


# "what came first": {"what came next": what has to be in what she does}
GOES_ON = {
    "Search YouTube for golf tips": {"Do that again": "search_query=golf+tips", "Now do the same on Google": "google.com/search?q=golf+tips", "Same thing on Amazon": "amazon.com/s?k=golf+tips", "Try Google": "google.com/search?q=golf+tips", "On Amazon": "amazon.com/s?k=golf+tips",
        "Look that up on Google": "google.com/search?q=golf+tips", "And on Reddit": "reddit", "What about chipping": "search_query=chipping", "Do the same search on eBay": "_nkw=golf+tips", "Now on Amazon instead": "amazon.com/s?k=golf+tips", "Can you try that on Google": "google.com/search?q=golf+tips"},
    "Look up the best putters": {"Now on YouTube": "youtube.com/results?search_query=the+best+putters", "On YouTube": "search_query=the+best+putters", "Try eBay": "_nkw=the+best+putters", "Check Amazon": "amazon.com/s?k=the+best+putters", "Do the same on Amazon": "amazon.com/s?k=the+best+putters",
        "What about Best Buy": "bestbuy.com", "Search that on YouTube": "search_query=the+best+putters", "Any videos": "the+best+putters", "Are there any videos of it": "the+best+putters", "Look on Reddit": "reddit", "How about on Walmart": "walmart.com", "Pull it up on Amazon": "amazon.com/s?k=the+best+putters"},
    "Search Amazon for running shoes": {"Only the Nikes": "running+shoes+Nike", "Just Nike": "running+shoes+Nike", "Try eBay": "_nkw=running+shoes", "What about Target": "target.com", "In size 11": "size+11"},
    "Turn it down": {"Do that three more times": "3", "Three more times": "3", "Twice more": "2", "Do it two more times": "2", "Put it back": "('by', 15)", "Put it back how it was": "('by', 15)", "Back up": "('by', 15)", "Go back to how it was": "('by', 15)"},
    **{first: {then: "('window', ('back', None))" for then in ("Put it back", "Put it back how it was", "Undo that", "Never mind, put it back the way it was", "Go back to how it was", "Move it back", "Put it back where it was")} for first in ("Move this window to the left", "Make this window smaller", "Put Safari on the left and Notes on the right", "Maximize this window")},
    "Minimize this window": {"Put it back": "bring back", "Undo that": "bring back"},
    "Next tab": {"Do it five more times": "5", "Twice more": "2", "Two more": "2", "Again": "'next'"},
    "Scroll down": {"Back up": "('up'", "Back up a little": "('up', 0.4)", "Go back up": "('up'", "Do it three more times": "3", "Twice more": "2"},
    "Skip this song": {"Two more": "2", "Go back": "previous", "Go back one": "previous", "The last one": "previous"},
    "Undo that": {"Three more times": "3", "Again": "undo"},
    "Pull up Nvidia": {"Show me the options": "NVDA/options", "Pull up the news on it": "NVDA", "Who's the CEO": "CEO of Nvidia", "What about Apple": "AAPL", "Who runs it": "('claude', 'Who runs Nvidia')", "When did they go public": "NVIDIA+go+public", "Who founded it": "Nvidia"},
    "Directions to Savannah": {"From Columbia instead": "origin=city+of+Columbia", "From Columbia": "origin=city+of+Columbia", "Start from Columbia": "origin=city+of+Columbia", "What if I leave from Columbia": "origin=city+of+Columbia", "Avoid tolls": "avoid=tolls", "Without tolls": "avoid=tolls", "Can you avoid highways": "avoid=highways",
        "What about without tolls": "avoid=tolls", "Any good restaurants there": "Savannah", "Find a hotel there": "Savannah", "What's there to do there": "Savannah", "What's the weather there": "Savannah", "How far is that": "('aware', ('trip'", "How long will it take": "('aware', ('trip'", "How long does it take": "('aware', ('trip'",
        "By train": "travelmode=transit"},
    "What's the weather in Denver": {"This weekend": "Denver+this+weekend", "On Friday": "Denver+on+Friday", "Tomorrow": "Denver+tomorrow", "Tonight": "Denver+tonight", "Next week": "Denver+next+week", "What about Austin": "Austin"},
    "Remind me at 5 to call Katie": {"Actually tomorrow": "reminder moved", "Tomorrow instead": "reminder moved", "Make it Friday": "reminder moved", "Make it 6": "reminder moved", "No, on Friday": "reminder moved"},
    "Add milk to my grocery list": {"What's on it": "('read', 'grocery'", "What do I have so far": "('read', 'grocery'", "Show me the list": "('read', 'grocery'", "Read it back": "('read', 'grocery'", "What's on there now": "('read', 'grocery'", "And eggs": "Eggs"},
    "Find me a flight to Denver on Friday": {"Make it two people": "2+people", "For two people": "2+people", "Nonstop only": "nonstop", "One way": "one+way", "In the morning": "('press', ('Times'", "Under 300 dollars": "('press', ('Price'", "The cheapest": "('press', ('Cheapest'", "What's the cheapest one": "('press', ('Cheapest'", "Red eye": "('press', ('Times'", "With a bag": "('press', ('Bags'", "No layovers": "nonstop", "Direct": "nonstop", "On Delta": "Delta", "First class": "first+class", "Coming back Monday": "Monday",
        "What about Saturday": "Saturday"},
    "Pull up pictures of golden retrievers": {"On YouTube": "search_query=golden+retrievers", "Videos instead": "golden+retrievers", "What about huskies": "huskies"},
    "Who won the Panthers game": {"What about the Hornets": "Hornets+game", "When do they play next": "Panthers", "Where are they in the standings": "Panthers", "What was the score": "score", "Who do they play next": "Panthers", "How many games have they won": "Panthers"},
    "Look up Scottie Scheffler": {"How tall is he": "('claude', 'How tall is Scottie Scheffler')", "Where is he from": "('claude', 'Where is Scottie Scheffler from')", "Who is his wife": "('claude', \"Who is Scottie Scheffler's wife\")", "Is he married": "('claude', 'Is Scottie Scheffler married')",
        "How much has he won": "('claude', 'How much has Scottie Scheffler won')", "What's his net worth": "Scottie Scheffler's net worth", "Pictures of him": "Scottie+Scheffler", "Show me his swing": "Scottie+Scheffler", "Does he have kids": "('claude', 'Does Scottie Scheffler have kids')",
        "When is he playing next": "Scottie+Scheffler", "Search YouTube for him": "search_query=Scottie+Scheffler", "What about Rory McIlroy": "Rory+McIlroy", "Any news about him": "Scottie+Scheffler", "Tell me more about him": "('claude', 'Tell me more about Scottie Scheffler')"},
    "Look up Taylor Swift": {"How old is she": "('claude', 'How old is Taylor Swift')", "Play her newest song": "Taylor Swift's newest song", "When is she touring": "Taylor+Swift", "Her new album": "Taylor+Swift", "Play something by her": "artist Taylor Swift", "Who's she dating": "('claude', \"Who's Taylor Swift dating\")",
        "Is she on tour": "Taylor Swift", "What's her real name": "Taylor Swift"},
    "Play Morgan Wallen on Spotify": {"Loop it": "('repeat'", "Put it on repeat": "('repeat'", "How old is he": "('claude', 'How old is Morgan Wallen')", "On YouTube": "search_query=Morgan+Wallen", "What about Zach Bryan": "Zach", "Play something else by him": "next", "Shuffle it": "('shuffle'", "Shuffle": "('shuffle'", "Skip it": "next", "Next one": "next"},
    "Open Gmail": {"Write a new one": "view=cm", "Start a new one": "view=cm"},
    "Find a Mexican restaurant near me": {"What about Italian": "Italian", "Something cheaper": "cheap+mexican+restaurants+near+me", "Which ones are open now": "'ones open'", "Only the ones open now": "mexican+restaurants+near+me+open+now", "Just the ones that are open": "mexican+restaurants+near+me+open+now", "With outdoor seating": "outdoor+seating", "Is anything open late": "'latest'", "Something closer": "closest+mexican+restaurants",
        "Something nicer": "nice+mexican+restaurants"},
    "How far is Savannah": {"How do I get there": "Savannah", "What's there to do there": "Savannah", "How long would it take by train": "travelmode=transit", "How long if I walk": "travelmode=walking", "How long is it on a bike": "travelmode=bicycling", "What about Charlotte": "Charlotte"},
    "What's 15 percent of 86": {"Of 100": "'15'", "And 20 percent": "17.2", "Plus 5": "17.9"},
    "Define contango": {"What about backwardation": "backwardation", "Use it in a sentence": "('claude', 'Use contango in a sentence')", "Spell it": "'answer'"},
    "Look up the Biltmore Estate": {"How big is it": "('claude', 'How big is the Biltmore Estate')", "Where is it": "the Biltmore Estate", "Who owns it": "('claude', 'Who owns the Biltmore Estate')", "How do I get there": "Biltmore", "When does it open": "Biltmore", "How old is it": "('claude', 'How old is the Biltmore Estate')",
        "Pictures of it": "the+Biltmore+Estate", "Is it open today": "google.com/search?q=is+the+Biltmore+Estate+open+today", "What time does it close": "Biltmore+Estate", "What's it known for": "Biltmore", "How much does it cost": "Biltmore", "Who built it": "Biltmore", "Tell me more about it": "Biltmore", "Show me it on the map": "Biltmore"},
    "Look up golden retrievers": {"How long do they live": "('claude', 'How long do golden retrievers live')", "How big do they get": "('claude', 'How big do golden retrievers get')", "Do they shed": "('claude', 'Do golden retrievers shed')"},
    # what she missed out of 93 she'd never been tried on
    "Search YouTube for short game drills": {"Find me something longer": "search_query=short+game+drills&sp=EgIYAg", "Something shorter": "sp=EgIYAQ", "Sort by newest": "sp=EgIIBA", "Newest first": "sp=EgIIBA", "The latest ones": "sp=EgIIBA", "The most popular ones": "sp=CAM", "Only from this week": "sp=EgIIAw", "Now look for that on Google": "google.com/search?q=short+game+drills"},
    "Look up the Durham Bulls": {"How do I get tickets": "Durham+Bulls+tickets", "The schedule": "Durham+Bulls+schedule", "What about tickets": "Durham+Bulls+tickets", "Phone number": "Durham+Bulls+phone+number", "When's their next game": "Bulls"},
    "Find a coffee shop near me": {"Which one's closest": "closest", "Which one is the closest": "closest", "Get me directions to the first one": "('', 1, '', 0, 'directions')", "Take me to the second one": "('', 2, '', 0, 'directions')"},
    "How far is Myrtle Beach": {"How long does it take without traffic": "('aware', ('trip'", "How long will it take right now": "('aware', ('trip'"},
    "Set a timer for 20 minutes": {"Add another 5": "('add', '', 300)", "Add 5 more": "('add', '', 300)", "How much is left": "'left'", "How much longer": "'left'", "Give me ten more": "('add', '', 600)"},
    "Remind me tomorrow at 9 to email Keith": {"And one at noon to call Katie": "Call Katie", "Another one at 3 to stretch": "Stretch"},
    "Add eggs to my shopping list": {"Bread too": "Bread", "Milk as well": "Milk", "Also some paper towels": "aper towels"},
    "Look up Tesla": {"Pull up the chart": "symbol=TSLA", "Show me its chart": "symbol=TSLA", "Now the chart": "symbol=TSLA"},
    "Search eBay for a Scotty Cameron putter": {"Left handed": "Scotty+Cameron+putter+left+handed", "Used ones": "used+Scotty+Cameron+putter", "How about Google": "google.com/search?q=Scotty+Cameron+putter", "Right handed ones": "right+handed"},
    "Scroll down slowly": {"A lot more": "('down', 3)", "Way more": "('down', 3)", "Keep going": "'down'"},
    "Next song": {"Go back two": "2", "Back three": "3"},
    "Look up Series 65 practice questions": {"Any free ones": "free+Series+65+practice+questions", "Free ones": "free+Series+65+practice+questions"},
    "What's 20 points on MNQ": {"On ES": "$1,000", "With 3 contracts": "$120", "For 3 contracts": "$120", "And 35": "$70"},
    # and out of 78 more
    "Look up the Masters": {"Who won it last year": "Who+won+the+Masters+last+year", "When does it start": "April", "Where is it": "the Masters"},
    "Find a pizza place near me": {"Better ones": "best+pizza+place", "Cheaper places": "cheap+pizza+place", "Open late": "open+late", "Any with parking": "parking"},
    "Remind me at 3 to stretch": {"Every day": "('claude', 'Remind me at 3 to stretch, every day')", "And at 5 to call Mom": "Call Mom", "Also at noon to eat": "Eat", "Make it every weekday": "every weekday"},
    "Add chicken to my grocery list": {"What do we have": "('read', 'grocery'", "What do we need": "('read', 'grocery'", "Rice as well": "Rice"},
    "Play Tennessee Whiskey": {"The Chris Stapleton version": "Tennessee Whiskey by Chris Stapleton", "The George Jones version": "Tennessee Whiskey by George Jones"},
    "Show me pictures of Lake Como": {"Any videos": "Lake+Como", "Show me videos of it": "Lake+Como", "Flights there": "flights+to+Lake+Como"},
    "Go to Gmail": {"Write a new one to Keith": "Keith", "New one": "view=cm"},
    "Previous tab": {"Other way": "'next'", "Wrong way": "'next'", "The other direction": "'next'"},
    "Directions to Charlotte": {"Stop at Buc-ee's on the way": "waypoints=Buc-ee%27s", "Add a stop in Columbia": "waypoints=city+of+Columbia", "With a stop at a gas station": "waypoints=gas+station", "Go through Greenville": "waypoints=Greenville"},
}
for first, thens in GOES_ON.items():
    for then, has in thens.items():
        did = after(first, then)
        if has is None:
            right = not did
        elif has.isdigit():  # that many of the same
            right = did and did[0] == "steps" and len(did[1]) == int(has) and len({str(step) for step in did[1]}) == 1
        else:
            right = did and has.lower() in str(did).lower()
        check(f"{first} > {then}", right, did)

# you asked Claude about somebody, and now it's something for her
for said, has in ((("How old is Scottie Scheffler", "Show me pictures of him"), "Scottie+Scheffler"), (("How old is Taylor Swift", "Play her newest song"), "Taylor Swift's newest song"), (("Who owns the Biltmore Estate", "Get me directions there"), "Biltmore"), (("Tell me about Scottie Scheffler", "Search YouTube for him"), "search_query=Scottie+Scheffler")):
    did = after(*said)
    check(" > ".join(said), did and has in str(did), did)
check("Claude knows who he is, so the next question is for Claude", after("How old is Scottie Scheffler", "How tall is he") is None, after("How old is Scottie Scheffler", "How tall is he"))

# three and four in a row
for said, has in (
    (("Look up Scottie Scheffler", "Pictures of him", "Search YouTube for him"), "search_query=Scottie+Scheffler"),
    (("Look up Scottie Scheffler", "How tall is he", "Show me his swing"), "Scottie+Scheffler"),
    (("Look up Scottie Scheffler", "What about Rory McIlroy", "How tall is he"), "How tall is Rory McIlroy"),
    (("Who won the Panthers game", "What about the Hornets", "When do they play next"), "Hornets"),
    (("Look up the best putters", "Try eBay", "Now on Amazon", "What about on YouTube"), "search_query=the+best+putters"),
    (("Next tab", "Twice more", "Again"), "'next'"),
    (("Turn it down", "Three more times", "Put it back"), "45"),
    (("What's the weather in Denver", "What about Austin", "This weekend"), "Austin+this+weekend"),
    (("Directions to Savannah", "From Columbia", "Avoid tolls"), "avoid=tolls"),
    (("Directions to Savannah", "Avoid tolls", "From Columbia"), "origin=city+of+Columbia"),
):
    did = after(*said)
    check(" > ".join(said), did and has in str(did), did)
did = after("Directions to Savannah", "From Columbia", "Avoid tolls")
check("what was changed before stays", did and "origin=city+of+Columbia" in did[1] and "destination=Savannah" in did[1], did)

did = after("Pull up Nvidia", "How's it doing?")
check("how's it doing, about a chart she can't read the price of: not small talk", not did or did[0] != "answer" or did[1][0] == "on the chart", did)

# nothing before it, too long ago, or about something else
for alone in ("Three more times", "Put it back", "On Amazon", "How tall is he", "This weekend", "From Columbia", "Avoid tolls", "What's on it", "Make it two people", "Two more", "Try Google", "Something cheaper", "Use it in a sentence", "Is he married", "Nonstop only"):
    begin()
    did = say(alone)
    check(f"on its own: {alone}", not did or "url" == did[0] and "google" in str(did) and "None" not in str(did) and alone in ("On Amazon", "Try Google", "Something cheaper"), did)
begin()
say("Look up Scottie Scheffler")
following.BEFORE["time"] -= 600
onward.ABOUT["time"] -= 600
controls.FRONT.update(page="https://www.cnbc.com/markets/")
check("ten minutes later, who's he?", say("How tall is he") is None)
for first, then in (("Turn it down", "Close it"), ("Look up the best putters", "Print it"), ("Look up Taylor Swift", "Text her I'm on my way"), ("Look up the best putters", "Open Amazon"), ("Look up Scottie Scheffler", "Send it to him"), ("Look up golden retrievers", "Make it bigger"), ("Look up Taylor Swift", "Tell her I said hi"),
        ("Look up the Biltmore Estate", "What time is it in Tokyo"), ("Look up the Biltmore Estate", "Is it going to rain tomorrow"), ("Pull up Nvidia", "What time is it"), ("Look up golden retrievers", "Is it cold out"), ("Look up the Biltmore Estate", "How's it going"), ("Look up Taylor Swift", "What day is it"),
        ("Turn it down", "Five minute"), ("Search YouTube for golf tips", "Go to Google"), ("Directions to Savannah", "From the top"), ("Look up the Biltmore Estate", "Turn it up"), ("Look up the Biltmore Estate", "Close it")):
    did = after(first, then)
    check(f"not a follow-up: {first} > {then}", not did or not any(part in str(did) for part in ("golden+retrievers", "putters", "Taylor+Swift", "Scheffler", "golf+tips", "origin=", "Biltmore")) and did[0] != "steps", did)

# Google Maps found several, and she went with the first. "The second one" is still there for the asking
FOUND = ["Chick-fil-A 12 Main St, Springfield, IL 62701", "Chick-fil-A 400 Oak Ave, Springfield, IL 62704", "Chick-fil-A 9 River Rd, Decatur, IL 62521"]


def several(first="Directions to Chick-fil-A", asked="destination", rows=FOUND, ago=0):
    begin()
    say(first)
    onward.SEVERAL.clear()
    onward.SEVERAL.update(time=time.time() - ago, asked=asked, rows=list(rows), taken=0)


for then, has in {
    "The second one": "400+Oak+Ave", "No, the second one": "400+Oak+Ave", "Not that one, the second one": "400+Oak+Ave", "Directions to the third one": "9+River+Rd", "Take me to the third one": "9+River+Rd", "The last one": "9+River+Rd", "The next one": "400+Oak+Ave", "Go to the second one instead": "400+Oak+Ave",
    "The one on Oak Avenue": "400+Oak+Ave", "I meant the one in Decatur": "9+River+Rd", "The one on River Road": "9+River+Rd", "What about the one in Decatur": "9+River+Rd", "Not that one": "400+Oak+Ave", "A different one": "400+Oak+Ave", "Try another one": "400+Oak+Ave", "Click the second one": "400+Oak+Ave",
    "What are the others": "('aware', ('others'", "Show me the others": "('aware', ('others'", "Are there any others": "('aware', ('others'", "What are my options": "('aware', ('others'", "What else is there": "('aware', ('others'", "Which one is it": "('aware', ('others'",
}.items():
    several()
    did = say(then)
    check(f"several > {then}", did and has in str(did) and ("maps/dir" in str(did) or did[0] == "aware"), did)
several("Directions to Charlotte")
onward.SEVERAL.update(asked="waypoints", rows=["Buc-ee's 1 Exit Rd, Richmond, KY 40475", "Buc-ee's 6900 Hwy 99, Brunswick, GA 31525"])
following.BEFORE["action"] = ("url", "https://www.google.com/maps/dir/?api=1&destination=Charlotte&waypoints=Buc-ee%27s")
did = say("The one in Brunswick")
check("a stop on the way is swapped, not where you're going", did and "destination=Charlotte" in did[1] and "waypoints=Buc-ee%27s+6900+Hwy+99" in did[1], did)
several()
say("The second one")
onward.SEVERAL["taken"] = 1
did = say("The next one")
check("and the next one after that", did and "9+River+Rd" in str(did), did)
for ago, page, what in ((3000, None, "an hour later"), (0, "https://www.cnbc.com/markets/", "on another page")):
    several(ago=ago)
    if page:
        controls.FRONT.update(page=page)
    did = say("The second one")
    check(f"the second one, {what}: something else", not did or "Oak" not in str(did), did)
begin(("com.apple.Safari", "https://www.google.com/maps/dir/39.7817213,-89.6501481/Chick-fil-A,+12+Main+St,+Springfield,+IL+62701/@39.78,-89.65,13z/data=!4m9"))
onward.SEVERAL.clear()
onward.SEVERAL.update(time=time.time(), asked="destination", rows=list(FOUND), taken=0)
did = say("The second one")
check("from where you are, not from that spot's address", did and "400+Oak+Ave" in did[1] and "origin" not in did[1], did)
did = say("What about by train")
check("and it stays that way", did and "origin" not in did[1] and "travelmode=transit" in did[1], did)
for page, then, has in (  # a search you made yourself, by hand
    ("https://www.youtube.com/results?search_query=putting+drills", "Something longer", "sp=EgIYAg"), ("https://www.youtube.com/results?search_query=putting+drills", "Newest first", "sp=EgIIBA"), ("https://www.amazon.com/s?k=running+shoes&crid=1XYZ", "Only the Nikes", "nike"), ("https://www.amazon.com/s?k=running+shoes&crid=1XYZ", "Used ones", "used"),
    ("https://www.youtube.com/results?search_query=putting+drills", "Try Google", "google.com/search?q=putting+drills"), ("https://www.amazon.com/s?k=running+shoes", "What about on eBay", "ebay"),
):
    begin(("com.apple.Safari", page))
    following.forget(), commands.DID.clear(), commands.OPENED.clear(), commands.LAST.clear()
    did = say(then)
    check(f"typed by hand: {page[12:40]} > {then}", did and "crid" not in str(did) and has in str(did).lower().replace("egiyag", "EgIYAg").replace("egiiba", "EgIIBA"), did)
for between in ("Turn it down", "Pause", "Scroll down"):  # something small in between, with the map still there
    begin()
    say("Directions to Savannah")
    say(between)
    controls.FRONT["page"] = "https://www.google.com/maps/dir/39.7817213,-89.6501481/Savannah,+Georgia/@32.4,-81.3,9z/data=!3m1"
    for then, has in (("Avoid tolls", "avoid=tolls"), ("From Atlanta instead", "origin=Atlanta"), ("What about by train", "travelmode=transit"), ("How long will it take", "('aware', ('trip'")):
        kept = dict(following.BEFORE)
        did = say(then)
        check(f"{between}, then {then}", did and has in str(did) and (did[0] == "aware" or "destination=Savannah" in did[1]), did)
        following.BEFORE.clear(), following.BEFORE.update(kept)
        controls.FRONT["page"] = "https://www.google.com/maps/dir/39.7817213,-89.6501481/Savannah,+Georgia/@32.4,-81.3,9z/data=!3m1"
begin()
say("Directions to Savannah")
say("Turn it down")
did = say("Three more times")
check("and that small thing can still go on", did and "volume" in str(did) and "maps" not in str(did), did)
check("still one of the same ones", onward.still_these("https://www.google.com/maps/dir/?api=1&destination=Chick-fil-A+400+Oak+Ave%2C+Springfield%2C+IL+62704") and not onward.still_these("https://www.google.com/maps/dir/?api=1&destination=Savannah"))
several()
check("the ears know it's one of those", commands.how_sure("The second one.") == 2 and commands.how_sure("The one on Oak Avenue.") == 2)
several()
did = say("Avoid tolls")
check("the rest still works with a list there", did and "avoid=tolls" in str(did), did)
several("Directions to Columbia")
check("the place itself, not how Google likes it", onward.ABOUT.get("name") == "Columbia", onward.ABOUT)

# in front of Claude, they're for Claude, except when it's about something she just did there
begin(CLAUDE)
say("Look up the best putters", moves=False)
check("said to Claude: how tall is he", say("How tall is he") is None)
begin(CLAUDE)
say("Remind me at 5 to call Katie", moves=False)
did = say("Actually tomorrow", moves=False)
check("said to Claude, about the reminder she just made", did and did[0] == "reminder moved", did)

# how sure she is of them, for the ears
begin()
say("Look up Scottie Scheffler")
check("the ears know it's one", commands.how_sure("How tall is he?") == 2, commands.how_sure("How tall is he?"))
begin()
say("Next tab")
check("and this one", commands.how_sure("Three more times.") == 2, commands.how_sure("Three more times."))

print(f"{checked} checks on going on from the last thing, {wrong} wrong")
sys.exit(1 if wrong else 0)
