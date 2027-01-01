"""Checks spots.py: "what time do they close?", "what's their number?", "which one has the best reviews?", with Google Maps up. Run: python3 test_spots.py"""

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
import spots

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Spotify", "Safari", "Notes", "Mail", "Messages", "Reminders", "Calendar", "Claude", "Weather")}
lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"
checked = wrong = 0
PLACE, LIST = "https://www.google.com/maps/place/Second+Cup/@39.8,-89.6,17z/data=!4m6!3m5!19sChIJ2abc", "https://www.google.com/maps/search/coffee+shops/@39.7,-89.6,12z"
WAY = "https://www.google.com/maps/dir/?api=1&destination=Second+Cup&destination_place_id=ChIJ2abc"
GOOGLE, CHART, STORE = "https://www.google.com/search?q=second+cup", "https://www.tradingview.com/chart/?symbol=NASDAQ%3ANVDA", "https://www.amazon.com/s?k=putters"


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


def ask(words, page, title="Second Cup - Google Maps", app="com.apple.Safari"):
    onward.ABOUT.clear(), picking.PICKED.clear(), spots.CHOSEN.clear(), spots.ASKED.clear(), onward.SEVERAL.clear()
    commands.DID.clear(), commands.OPENED.clear(), commands.LAST.clear(), following.forget()
    controls.FRONT.update(app=app, page=page, title=title)
    return commands.parse(commands.fix_words(words))


def about(what, detail="", which=0):
    return "spot", (what, detail, which)


# ---------------------------------------------------------------- a place is up

ONE_PLACE = {
    about("hours"): ["What are their hours?", "What are the hours?", "Show me their hours", "What's their schedule?", "What days are they open?", "Hours?", "What are its opening hours", "Tell me their hours", "What hours are they open?", "Pull up their hours"],
    about("closes"): ["What time do they close?", "What time does it close?", "When do they close?", "How late are they open?", "How late is it open?", "What time does this place close", "When does Second Cup close?", "What time do they close today?", "What time do they close tonight?", "How late do they stay open", "When are they closing?", "What's their closing time?", "Okay, and what time do they close?", "What time does the store close", "When is closing time?", "Till what time are they open?", "How long are they open for?", "How long are they open?"],
    about("opens"): ["What time do they open?", "When does it open?", "When do they open?", "How early do they open?", "What's their opening time", "What time does Second Cup open?", "When do they open up?", "When do they open again?", "When do they open next?"],
    about("open"): ["Are they open?", "Is it open?", "Are they open right now?", "Is it open now?", "Are they still open?", "Is Second Cup open?", "Is this place open?", "Are they closed?", "Is it closed?", "Are they open today?", "Is it still open right now?", "Are they currently open?", "Hey, are they open?", "Is the store open?", "Do you know if they're open?", "Can you tell me if they're open?"],
    about("hours", "saturday"): ["What time do they close on Saturday?", "Are they open Saturday?", "Are they open on Saturdays?", "What are their hours on Saturday?", "When do they open Saturday?", "What time do they open on Saturday morning?", "How late are they open on Saturday?"],
    about("hours", "tomorrow"): ["What time do they open tomorrow?", "Are they open tomorrow?", "What time do they close tomorrow?", "What are their hours tomorrow?", "When do they open tomorrow morning?"],
    about("hours", "weekend"): ["Are they open on the weekend?", "Are they open on weekends?", "What are their weekend hours?", "What time do they open on the weekend?"],
    about("hours", "new year's day"): ["Are they open on New Year's Day?", "What are their New Year's Day hours?", "What time do they close on New Year's Day?"],
    about("number"): ["What's their number?", "What's their phone number?", "What is the phone number?", "Give me their number", "Do they have a phone number?", "What number do I call?", "Can I get their number?", "Phone number?", "What's the number for this place?", "Get me their phone number", "How do I call them?", "What's the number?", "Show me the phone number", "How can I reach them?"],
    about("address"): ["What's the address?", "What's their address?", "Where is it?", "Where are they?", "Where's it at?", "Where are they located?", "What street is it on?", "Give me the address", "What is the exact address?", "Where exactly is it?", "Where is this place?", "Where is Second Cup?", "What's the address of this place?", "What street are they on"],
    about("stars"): ["How many stars does it have?", "What's their rating?", "What's the rating?", "How are the reviews?", "Is it any good?", "Is it good?", "How good is it?", "What are the reviews like?", "What do people think of it?", "What do people say about it?", "Are the reviews good?", "What are people saying about it?", "How many reviews does it have?", "Is this place any good?", "Is it well reviewed?", "Do people like it?", "How many stars do they have?", "How is it rated?", "Is Second Cup any good?", "What do the reviews say?", "Does it have good reviews?", "Do they have good reviews?", "Sum up the reviews"],
    about("busy"): ["Is it busy right now?", "How busy is it?", "Is it crowded?", "Are they busy?", "Is it packed right now?", "How busy are they right now?", "Is it usually busy?"],
    about("price"): ["How expensive is it?", "Is it expensive?", "Is it cheap?", "What's the price range?", "How pricey is it?", "How much does it cost to eat there?", "What are the prices like?", "Are they expensive?", "Is it pricey"],
    about("kind"): ["What kind of place is it?", "What kind of food do they have?", "What type of restaurant is it?", "What kind of food is it?", "What kind of food do they serve?", "What is this place?"],
    about("has", "drive-through"): ["Do they have a drive-through?", "Do they have a drive thru?", "Is there a drive through?", "Does it have a drive-thru?"],
    about("has", "outdoor seating"): ["Do they have outdoor seating?", "Can we sit outside?", "Is there outdoor seating?", "Do they have a patio?", "Does it have outside seating?", "Can I eat outside?", "Is there a patio?"],
    about("has", "wi-fi"): ["Do they have Wi-Fi?", "Do they have wifi?", "Is there free Wi-Fi?", "Does it have WiFi", "Do they have internet?"],
    about("has", "delivery"): ["Do they deliver?", "Do they do delivery?", "Do they offer delivery?", "Is there delivery?"],
    about("has", "takeout"): ["Do they do takeout?", "Do they have takeout?", "Can I get it to go?", "Do they do carry out?", "Do they do to-go orders?"],
    about("has", "reservations"): ["Do they take reservations?", "Do I need a reservation?", "Can I make a reservation there?", "Do they accept reservations?", "Do they do reservations?"],
    about("has", "parking"): ["Is there parking?", "Do they have parking?", "Does it have a parking lot?", "Is there free parking?", "Where do I park?", "How's the parking?", "Is there anywhere to park?"],
    about("has", "credit cards"): ["Do they take credit cards?", "Do they take cards?", "Can I pay with a card?", "Do they accept credit cards?"],
    about("has", "apple pay"): ["Do they take Apple Pay?", "Do they accept Apple Pay?", "Can I use Apple Pay there?"],
    about("has", "vegan"): ["Do they have vegan options?", "Is there anything vegan?", "Do they have vegan food?"],
    about("has", "vegetarian"): ["Do they have vegetarian options?", "Do they have anything vegetarian?"],
    about("has", "dogs"): ["Can I bring my dog?", "Do they allow dogs?", "Is it dog friendly?", "Are dogs allowed?", "Can I bring my dog there?"],
    about("has", "kids"): ["Is it good for kids?", "Is it kid friendly?", "Do they have a kids menu?", "Do they have high chairs?"],
    about("has", "wheelchair"): ["Is it wheelchair accessible?", "Do they have wheelchair access?"],
    about("has", "restroom"): ["Do they have a bathroom?", "Is there a restroom?", "Do they have restrooms?"],
    about("has", "live music"): ["Do they have live music?", "Is there live music?"],
    about("has", "breakfast"): ["Do they serve breakfast?", "Do they do breakfast?", "Do they have breakfast?"],
    about("has", "alcohol"): ["Do they serve alcohol?", "Do they have beer?", "Do they have a bar?", "Do they serve wine?", "Can I get a drink there?"],
    about("website"): ["Go to their website", "Open their website", "Do they have a website?", "Pull up their website", "Take me to their site", "Show me their website", "Open the website", "What's their website?", "Their website", "Can you open their web page?", "Go to the website"],
    about("menu"): ["Show me the menu", "Pull up their menu", "What's on the menu?", "Can I see the menu?", "Do they have a menu?", "Let me see the menu", "What do they serve?", "Open the menu", "Let's look at the menu", "Menu please"],
    about("reviews"): ["Show me the reviews", "Read me the reviews", "Pull up the reviews", "Let me see the reviews", "Open the reviews", "Let me see some reviews", "Go to the reviews", "Can I see the reviews?", "Read some reviews"],
    about("pictures"): ["Show me pictures", "Show me some pictures of it", "Let me see the photos", "Are there any pictures?", "Do they have pictures?", "Show me photos of the food", "Can I see some pictures?", "Pull up the photos", "Show me what it looks like", "What does it look like?", "Show me pictures of the inside"],
    about("call"): ["Call them", "Call it", "Give them a call", "Can you call them?", "Call this place", "Call the restaurant", "Call them for me", "Call the number", "Give them a ring", "Call them up", "Call the phone number", "Dial the number"],
    about("copy", "address"): ["Copy the address", "Copy their address"],
    about("copy", "phone number"): ["Copy the phone number", "Copy their number", "Copy their phone number"],
}
for wanted, phrases in ONE_PLACE.items():
    for said in phrases:
        did = ask(said, PLACE)
        check(f"a place is up > {said}", did == wanted, did)

# the same things put another way: no list of sentences could hold them all, so she goes by what every word in it is about
OTHER_WORDS = {
    "When do they shut?": about("closes"), "Are these guys open?": about("open"), "They open right now?": about("open"), "What are the Sunday hours?": about("hours", "sunday"), "What hours do they keep?": about("hours"), "How much longer are they open?": about("closes"), "Do they open early?": about("opens"), "Do they close early?": about("closes"), "Are they done for the day?": about("open"), "Did they close already?": about("open"),
    "What's a good number for them?": about("number"), "Can you get me their number?": about("number"), "How do I get in touch with them?": about("number"), "What's the best number to call?": about("number"), "Go ahead and call them": about("call"), "Let's call them": about("call"), "Place a call to them": about("call"), "Call and see if they're open": about("call"), "Whereabouts is it?": about("address"), "What area is it in?": about("address"),
    "Is this place legit?": about("stars"), "How do people like it?": about("stars"), "What's the word on this place?": about("stars"), "Any good?": about("stars"), "Would you recommend it?": about("stars"), "What's it rated?": about("stars"), "Give me a summary of the reviews": about("stars"), "Do people like this place?": about("stars"), "Is the food any good here?": about("stars"),
    "Is there usually a wait?": about("busy"), "Is there a line?": about("busy"), "How long is the wait?": about("busy"), "Is it a pricey place?": about("price"), "What's it cost to eat there?": about("price"), "Is it on the expensive side?": about("price"), "How much are we looking at per person?": about("price"),
    "Is delivery available?": about("has", "delivery"), "Can I pick it up?": about("has", "takeout"), "Do they have a drive up window?": about("has", "drive-through"), "Is there seating outside?": about("has", "outdoor seating"), "Do they have tables outside?": about("has", "outdoor seating"), "Do they have somewhere to sit outside?": about("has", "outdoor seating"), "Can I work there on my laptop?": about("has", "wi-fi"), "Is the WiFi free?": about("has", "wi-fi"),
    "Are they cash only?": about("has", "cash"), "Can my dog come?": about("has", "dogs"), "Do they show games?": about("has", "tvs"), "Can we watch the game there?": about("has", "tvs"), "Is parking free?": about("has", "parking"), "Do they have booze?": about("has", "alcohol"), "Do they have stuff for kids?": about("has", "kids"), "Is it handicap accessible?": about("has", "wheelchair"),
    "Ok, will do, when do they close?": about("closes"), "Are the games on there?": about("has", "tvs"),
    "Are they open for dinner on Sunday?": about("hours", "sunday"), "Is it open for lunch?": about("open"), "What are their hours of operation?": about("hours"), "What are their Sunday dinner hours?": about("hours", "sunday"), "What time do they open and close on Saturday?": about("hours", "saturday"), "Do you know when they're open for dinner on Sunday?": about("hours", "sunday"), "What are their dinner hours on Sundays?": about("hours", "sunday"),
    "Perfect. Do they have an outdoor patio?": about("has", "outdoor seating"), "Alright, does it also have a kids menu, by any chance?": about("has", "kids"), "Do they take reservations or no?": about("has", "reservations"), "Can you make sure they have outdoor seating?": about("has", "outdoor seating"), "Do they have organic items on the menu?": about("has", "organic"), "Do they have valet parking?": about("has", "parking"), "Are there any wheelchair accessible seats available?": about("has", "wheelchair"),
    "Do they have booths outside?": about("has", "outdoor seating"), "Is there parking available near that theater?": about("has", "parking"), "Is it located in the downtown area?": about("address"), "What is the address of the theater?": about("address"), "Can you send me the address for this place?": about("address"), "Would you mind giving me their address?": about("address"), "How many reviews do they have online?": about("stars"),
    "What is the average review rating for that restaurant?": about("stars"), "Are there any reviews for them?": about("stars"), "Great, and is it currently busy there?": about("busy"), "Can you tell me a little bit about their menu?": about("menu"), "What are their hours like on Monday?": about("hours", "monday"), "Could you find out if they deliver?": about("has", "delivery"), "Sounds good, what's their number?": about("number"),
    "Are they open during lunch time?": about("open"), "Are they open on Sundays for dinner?": about("hours", "sunday"), "When are they open on Sunday for dinner?": about("hours", "sunday"), "What time they close?": about("closes"), "What time it'll close?": about("closes"), "Can you tell me at what time they close?": about("closes"), "Are they open after 10?": about("closes"), "Is it open until 11 PM?": about("closes"), "Are they open past 9?": about("closes"),
    "Can you ask if they have outdoor seating?": about("has", "outdoor seating"), "How expensive are things there?": about("price"), "Do they have a bar or serve cocktails?": about("has", "alcohol"), "What times are they open on Sunday?": about("hours", "sunday"), "Are they open for dinner Sunday?": about("hours", "sunday"),
    "Do they require a reservation?": about("has", "reservations"), "Does it have outdoor sitting?": about("has", "outdoor seating"), "Is there outside sitting?": about("has", "outdoor seating"), "Did it get good reviews?": about("stars"), "What's their Yelp rating?": about("stars"), "Are there any vegetarian menu entrees?": about("has", "vegetarian"), "Is it inexpensive?": about("price"), "How expensive is their food?": about("price"), "Are they considered expensive?": about("price"),
    "Are they open right now for lunch?": about("open"), "Is there a takeout service?": about("has", "takeout"), "Is there a children's menu?": about("has", "kids"), "What's there address?": about("address"), "What's the parking situation there?": about("has", "parking"), "What kind of parking does it have?": about("has", "parking"), "Is it busy at night?": about("busy"), "Are they located downtown?": about("address"),
    "Do they have vegetarian options? My client doesn't eat meat.": about("has", "vegetarian"), "Will they be open on Sunday for dinner?": about("hours", "sunday"), "Will they still be open at 9?": about("closes"), "Do they stay open late?": about("closes"),
    "What is their address, and how late are they open?": about("several", (("address", ""), ("closes", ""))), "Do they have outdoor seating and is it kid friendly?": about("several", (("has", "outdoor seating"), ("has", "kids"))), "Are they open right now and what's their number?": about("several", (("open", ""), ("number", ""))), "What's the rating and do they take reservations?": about("several", (("stars", ""), ("has", "reservations"))),
    "Hit their website": about("website"), "Do they have a site?": about("website"), "What's good on the menu?": about("menu"), "What are they serving?": about("menu"), "Let me look at their menu": about("menu"), "Any photos?": about("pictures"), "What's it look like inside?": about("pictures"), "Let me read the reviews": about("reviews"), "What does the inside look like?": about("pictures"),
}
for said, wanted in OTHER_WORDS.items():
    did = ask(said, PLACE)
    check(f"another way to put it > {said}", did == wanted, did)

# the same when it's directions there that are up: the place's own page first
for said, wanted in {"What time do they close?": about("closes"), "What's their number?": about("number"), "Are they open?": about("open"), "Call them": about("call"), "Is it any good?": about("stars"), "Do they have parking?": about("has", "parking")}.items():
    did = ask(said, WAY, "Second Cup - Google Maps")
    check(f"directions are up > {said}", did and did[0] == "steps" and did[1][-1] == wanted and "query_place_id=ChIJ2abc" in did[1][0][1] and did[1][0][0] == "url", did)

# ---------------------------------------------------------------- a list is up

A_LIST = {
    about("best", "rated"): ["Which one has the best reviews?", "Which one's the best?", "What's the best one?", "Which one is the best?", "Which one is rated the highest?", "Which one has the highest rating?", "What's the highest rated one?", "Which has the best reviews?", "Which one has the most stars?", "Which place has the best reviews?", "Which one is the highest rated", "Which one would you go to?", "Which one should I go to?", "Which one do you recommend?", "Which of these is the best?", "What's the top rated one?", "Who has the best reviews?", "Which one's the best rated?", "Which one is better?"],
    about("best", "reviewed"): ["Which one has the most reviews?", "Which one's the most popular?", "What's the most popular one?", "Which one is the most popular?", "Which one has the most ratings"],
    about("best", "cheapest"): ["Which one is the cheapest?", "What's the cheapest one?", "Which one's cheapest?", "Which one has the lowest prices?", "Which is the least expensive?", "Which one is the most affordable?"],
    about("best", "priciest"): ["Which one is the most expensive?", "What's the fanciest one?", "Which one's the priciest?"],
    about("best", "latest"): ["Which one is open the latest?", "Which one stays open the latest?", "Which one closes the latest?", "Who's open the latest?", "Is anything open late?", "Which ones are open late?", "Are any of them open late?"],
    about("ones open"): ["Which ones are open?", "Are any of them open?", "Which ones are open right now?", "Are any of these open?", "Who's open right now?", "Which one is open?", "Which one's open right now?", "What's open right now?", "Are they open?", "Any of them open now?", "Which ones are still open?", "Are any open?"],
    about("names"): ["What are they?", "Read me the list", "What are my options?", "What did you find?", "Read them to me", "What are the options?", "List them", "Tell me what they are", "What are the choices?", "What's on the list?", "Read me the options", "Read me the names", "Give me the list"],
    about("how many"): ["How many are there?", "How many did you find?", "How many places are there?", "How many of them are there?"],
    about("open", "", 1): ["Is the first one open?", "Is the first one open right now?", "Is the first place still open?"],
    about("closes", "", 2): ["What time does the second one close?", "When does the second one close?", "How late is the second one open?", "When does number two close?"],
    about("stars", "", 2): ["How many stars does the second one have?", "Is the second one any good?", "How are the reviews for the second one?", "What's the rating on the second one?", "How good is the second one?"],
    about("address", "", 3): ["Where is the third one?", "What's the address of the third one?", "What street is the third one on?"],
    about("number", "", 1): ["What's the phone number for the first one?", "What's the first one's number?", "Give me the number for the first one"],
    about("call", "", 2): ["Call the second one", "Give the second one a call", "Call number two"],
    about("website", "", 1): ["Go to the first one's website", "Open the website for the first one", "Pull up the first one's website"],
    about("has", "drive-through", 1): ["Does the first one have a drive-through?", "Does the first one have a drive thru?"],
    about("menu", "", 2): ["Show me the menu for the second one", "Show me the second one's menu", "What's on the menu at the second one?"],
    about("price", "", 2): ["How expensive is the second one?", "Is the second one expensive?"],
    about("closes", "", "Starbucks"): ["What time does the Starbucks close?", "When does the Starbucks close?", "What time does Starbucks close?"],
    about("open", "", "Starbucks"): ["Is the Starbucks open?", "Is Starbucks open right now?"],
    ("click", ("best rated", 0, "")): ["Open the best one", "The highest rated one", "Go to the best rated one", "The one with the best reviews", "Click the one with the highest rating", "Let's go with the best one", "The best one", "Show me the best one", "I want the one with the best reviews", "Pull up the top rated one", "Pick the best one", "The one with the best rating", "Open the one with the most stars", "Click on the best reviewed one", "Take the highest rated one", "The top one by rating"],
    ("click", ("best reviewed", 0, "")): ["Open the most popular one", "The one with the most reviews", "Go to the most popular one", "Show me the one with the most reviews"],
    ("click", ("best cheapest", 0, "")): ["Open the cheapest one", "The cheapest one", "Show me the cheapest one", "Go with the cheapest one", "The least expensive one"],
    ("click", ("best rated", 0, "", 0, "directions")): ["Take me to the best one", "Directions to the best one", "Navigate to the highest rated one", "How far is the best one?", "How do I get to the best one?", "Take me to the one with the best reviews", "Directions to the top rated one"],
    ("click", ("best cheapest", 0, "", 0, "directions")): ["Take me to the cheapest one", "Directions to the cheapest one"],
    ("click", ("best open", 0, "")): ["Open one that's open", "Go to one that's open", "The one that's open", "Show me one that's open right now", "Pick one that's open"],
    ("click", ("best open", 0, "", 0, "directions")): ["Take me to one that's open", "Take me to the one that's open", "Directions to one that's open"],
}
for wanted, phrases in A_LIST.items():
    for said in phrases:
        did = ask(said, LIST, "coffee shops - Google Maps")
        check(f"a list is up > {said}", did == wanted, did)

for said, wanted in {
    "Which one has five stars?": about("best", "rated"), "Whichever one's best": ("click", ("best rated", 0, "")), "Pull up whichever has the best reviews": ("click", ("best rated", 0, "")), "Take me to whichever one is best": ("click", ("best rated", 0, "", 0, "directions")), "Which one's got the best rating?": about("best", "rated"), "Where should I go?": about("best", "rated"), "Which one do people like the best?": about("best", "rated"),
    "Which one do most people go to?": about("best", "reviewed"), "Which one is the most well known?": about("best", "reviewed"), "Which one won't break the bank?": about("best", "cheapest"), "Which one costs the least?": about("best", "cheapest"), "Which one is cheaper?": about("best", "cheapest"), "Is there one open late?": about("best", "latest"), "Which one can I still go to?": about("ones open"), "Anybody open right now?": about("ones open"),
    "Are all of them closed?": about("ones open"), "Is there one that's open?": about("ones open"), "Find me one that's still open": ("click", ("best open", 0, "")), "What all is there?": about("names"), "Go through the list": about("names"), "Can you read me the names?": about("names"), "What do we have here?": about("names"), "What are my choices here?": about("names"), "What came back?": about("names"), "How many options do I have?": about("how many"),
    "How about the second one, is it open?": about("open", "", 2), "What's the second one rated?": about("stars", "", 2), "What's the third one like?": about("stars", "", 3), "Is the last one open?": about("open", "", -1), "Is there parking at the first one?": about("has", "parking", 1), "Can I sit outside at the second one?": about("has", "outdoor seating", 2), "Let me see the reviews for the second one": about("reviews", "", 2), "Show me pictures of the first one": about("pictures", "", 1),
}.items():
    did = ask(said, LIST, "coffee shops - Google Maps")
    check(f"another way to put it, for a list > {said}", did == wanted, did)

# she's just told you which one's best, so "it" and "there" are that one
for said, wanted in {"Take me there": ("url", "ChIJ7best"), "Directions": ("url", "ChIJ7best"), "How far is it?": ("url", "ChIJ7best"), "Open it": ("url", "maps/place/Best+Cup"), "Show me": ("url", "maps/place/Best+Cup"), "Let's go there": ("url", "ChIJ7best"), "How do I get there": ("url", "ChIJ7best"),
        "What time do they close?": about("closes", "", "Best Cup"), "What's their number?": about("number", "", "Best Cup"), "Call them": about("call", "", "Best Cup"), "Is it open?": about("open", "", "Best Cup"), "Where is it?": about("address", "", "Best Cup"), "Go to their website": about("website", "", "Best Cup")}.items():
    ask("Which one has the best reviews?", LIST, "coffee shops - Google Maps")
    spots.CHOSEN.update(page=LIST, name="Best Cup", address="https://www.google.com/maps/place/Best+Cup/data=!19sChIJ7best?rclk=1", time=time.time())
    did = commands.parse(said)
    check(f"after \"which one's best?\" > {said}", did == wanted if wanted[0] == "spot" else did and did[0] == "url" and wanted[1] in did[1], did)

# ---------------------------------------------------------------- nothing's up: the map, and then the answer

for said, wanted in {"What time does Publix close?": about("closes", "", 1), "Is Costco open right now?": about("open", "", 1), "What's the phone number for Domino's?": about("number", "", 1), "What are Target's hours?": about("hours", "", 1), "How late is Walmart open?": about("closes", "", 1), "What time does Chick-fil-A close?": about("closes", "", 1),
        "Is Costco open on New Year's Day?": about("hours", "new year's day", 1), "When does Home Depot open?": about("opens", "", 1), "Is Target open tomorrow?": about("hours", "tomorrow", 1), "What time does Trader Joe's open on Sunday?": about("hours", "sunday", 1), "What's the address of the Apple Store?": about("address", "", 1), "Is Walmart still open?": about("open", "", 1)}.items():
    for page in (CHART, GOOGLE, ""):
        did = ask(said, page, "")
        check(f"nothing's up > {said}", did and did[0] == "steps" and len(did[1]) == 2 and "/maps/search" in did[1][0][1] and did[1][1] == wanted, did)

check("the first one isn't the cheapest", ask("Where's the cheapest gas near me?", CHART)[1][-1] == ("spot", ("best", "cheapest", 0)), ask("Where's the cheapest gas near me?", CHART))

# ---------------------------------------------------------------- not about the place

for page in (PLACE, LIST):
    for said in ("Is the market open?", "What time does the market close?", "Open my email", "What's my address?", "Is it raining?", "Is it going to rain?", "What time is it?", "How are you?", "What do you think?", "Call my mom", "Where are my keys?", "Close it", "Is it Tuesday?", "How much is Nvidia?", "What's the number for my mom?", "What are you?", "Do you have a minute?",
            "How many days until Friday?", "What's the weather?", "Is it working?", "Can you hear me?", "Show me my calendar", "Open Spotify", "What's the best stock to buy?", "Who are they?", "Do they own Instagram?", "What's their stock price?", "Are you open to it?", "Is it possible?", "What time do I have to leave?", "What's the best way to learn options?", "Copy that",
            "Which one of my reports is the best?", "What's the best one you've written?", "How old is it?", "Is it true?", "Do they have earnings this week?", "What time is my meeting?", "How many calories are in it?", "What do you think?", "What do you think about it?", "Is it good news?", "Do you like it?", "What do you like about it?", "Is that good?", "How long will it take you?", "Did you get it?", "Can you get in touch with my advisor?", "What's a good stock?", "Is it a good time to buy?",
            "How late is it?", "Is it late?", "How long is it?", "Close the tab", "Close this", "Open a new tab", "Open it in a new tab", "How do I look?", "What does it mean?", "What's your number one pick?", "How are we doing?", "Call Kyle and tell him I'm late", "What are the odds?", "Is it the weekend yet?", "Can you open the door?", "What's it worth?", "How much did it go up?", "Is it down today?", "How does it work?",
            "Is it a scam?", "What's the wait time on that order?", "Show me my photos", "Go to my website", "What's on my menu for dinner tonight?", "Read me my email", "Who owns it?", "When did it open?", "Do they have a stock?", "Are they hiring?", "How do I get in shape?", "Write a review for it", "Leave a review", "Give it five stars", "Let me know when it's done", "Is it done?", "Nice", "Good day", "Good food", "Find area", "Do coffee", "How is it outside?", "Can you tell me how much cash I have?", "Are you here to serve me?", "How should I address you?", "Do I need a visa to go there?", "Where are we located?", "Will you call and check on my reservation?", "Wait", "It's for the website", "Has it been a busy day?", "Hold on a second", "That's a good one", "The phone number is 555-0142", "Best number to reach me is 202-555-0199", "Are we still game?", "And the place that serves"):
        did = ask(said, page)
        check(f"not about the place > {said}", not did or "spot" not in str(did), did)
check("another place altogether", "'spot', ('open', '', 1)" in str(ask("Is Costco open?", PLACE)) and "costco+near+me" in str(ask("Is Costco open?", PLACE)), ask("Is Costco open?", PLACE))
check("where to go isn't about this place", not ask("Where should I go for dinner?", PLACE), ask("Where should I go for dinner?", PLACE))
check("something that isn't a place", not ask("Is Nvidia open?", PLACE), ask("Is Nvidia open?", PLACE))
for said in ("How is Starbucks doing this quarter?", "What's the price of Bitcoin?", "What's the price of Nvidia?", "Is the PS5 worth it?", "What's the latest?", "Best", "Suggest a strategy for the company's website", "How is Deep Learning different from Machine Learning?", "Evaluate a restaurant's website", "Is the Fed going to cut rates?", "How is Apple doing?", "Is Tesla a good buy?", "What's Amazon's number one product?", "Which ones are open on Sunday?", "Are they open tomorrow?"):
    did = ask(said, LIST, "coffee shops - Google Maps")
    check(f"not about the list > {said}", "spot" not in str(did) and "best" not in str(did and did[1:])[:14], did)
for said in ("How close is it?", "Is it close?", "How close are they?", "Is that close by?", "Is it close to me?"):
    did = ask(said, PLACE)
    check(f"how far, not when they close > {said}", "spot" not in str(did), did)
for said in ("Could you go to number one?", "About $50 per person", "$20 to $30 price range, please", "Do they have an opening tomorrow?", "Does it have an open bar?"):
    did = ask(said, PLACE)
    check(f"not that question > {said}", str(did)[:18] not in ("('spot', ('number'", "('spot', ('price',", "('spot', ('hours',", "('spot', ('open', "), did)
for before, said, page, wanted in (
    (about("closes"), "What about Saturday?", PLACE, about("hours", "saturday")), (about("open"), "And tomorrow?", PLACE, about("hours", "tomorrow")), (about("hours", "saturday"), "How about Sunday?", PLACE, about("hours", "sunday")), (about("open"), "And on the weekend?", PLACE, about("hours", "weekend")), (about("has", "wi-fi"), "What about outdoor seating?", PLACE, about("has", "outdoor seating")), (about("has", "wi-fi"), "And parking?", PLACE, about("has", "parking")),
    (about("open", "", 1), "What about the second one?", LIST, about("open", "", 2)), (about("stars", "", 1), "And the third one?", LIST, about("stars", "", 3)), (about("closes", "", 2), "How about the first one?", LIST, about("closes", "", 1)), (about("closes", "", 2), "What about Saturday?", LIST, about("hours", "saturday", 2)),
):
    ask("Hello", page)
    spots.ASKED.update(target=before[1], time=time.time())
    did = commands.parse(said)
    check(f"after {before[1][0]} > {said}", did == wanted, did)
    spots.ASKED.update(target=before[1], time=time.time() - 999)
    did = commands.parse(said)
    check(f"long after {before[1][0]} > {said}", did != wanted, did)
    spots.ASKED.clear()
for said in ("What time do they close?", "What's their number?", "Is it open?", "Which one has the best reviews?", "Is it any good?", "Call them", "What are they?", "Which one's the best?", "How many are there?", "Do they deliver?", "Show me the menu"):
    for page, app in ((CHART, "com.apple.Safari"), (STORE, "com.apple.Safari"), ("https://www.cnbc.com/", "com.apple.Safari"), ("", "com.anthropic.claudefordesktop"), ("", "com.apple.Notes")):
        did = ask(said, page, "", app)
        check(f"no place is up ({page[8:28] or app}) > {said}", not did or "spot" not in str(did), did)

# ---------------------------------------------------------------- reading a place's page

PAGE = ["Second Cup", "Search", "Close", "Photo of Second Cup", "See photos", "Second Cup", "4.4 stars", "556 reviews", "$30 to $80", "Fine dining restaurant", "Wheelchair accessible entrance", "Overview of Second Cup", "Menu", "Reviews for Second Cup", "About Second Cup", "Directions", "Save", "Nearby", "Send to phone", "Share", "Reserve a table",
    "Cozy corner spot. Serves dine-in Offers takeout Offers delivery", "Has drive-through", "Address: 12 Example St, Anytown, NY 10001", "Copy address", "Hours Closed \u00b7 Opens 5 PM Wed Show open hours for the week", "Price range, $30\u201380 per person, Reported by 28 people", "Website: secondcup.com", "Phone: (217) 555-0113", "Copy phone number",
    "5 stars, 373 reviews", "4 stars, 99 reviews", "4.4", "4.4 stars", "556 reviews", "People like this place's quick service, warm rolls, and window seats. Some reviews mention it can get loud.", "Summarized with Gemini", "Write a review", "5 stars", "a week ago", "Third Cup \u00b7 4.4 stars \u00b7 826 reviews \u00b7 American"]
WEEK = ["Hours Closed Show open hours for the week", "Tuesday", "5:30 AM to 10 PM", "Tuesday, 5:30 AM to 10 PM, Copy open hours", "Wednesday, 5:30 AM to 10 PM, Copy open hours", "Thursday (New Year's Eve), 5:30 AM to 10 PM, Hours might differ, Copy open hours", "Friday (New Year's Day), Closed, Hours might differ, Copy open hours", "Saturday, 11 AM to 2 PM, 5 to 11 PM, Copy open hours", "Sunday, Closed, Copy open hours", "Monday, Open 24 hours, Copy open hours"]
facts = spots.read(PAGE)
for name, value in {"stars": "4.4", "many": "556", "price": "$30 to $80", "kind": "Fine dining restaurant", "address": "12 Example St, Anytown, NY 10001", "hours": "Closed \u00b7 Opens 5 PM Wed", "phone": "(217) 555-0113", "site": "secondcup.com"}.items():
    check(f"reads the {name}", facts.get(name) == value, facts.get(name))
check("reads what people say", facts.get("says", "").startswith("People like this place's quick service"), facts.get("says"))
week = spots.read(WEEK)["week"]
check("reads the week", list(week) == ["Tuesday", "Wednesday", "Thursday (New Year's Eve)", "Friday (New Year's Day)", "Saturday", "Sunday", "Monday"] and week["Saturday"] == "11 AM to 2 PM, 5 to 11 PM" and week["Sunday"] == "Closed", week)
TUESDAY = time.mktime((2026, 12, 29, 21, 0, 0, 0, 0, -1))
for what, detail, wanted in (
    ("open", "", "Second Cup is closed right now. It opens at 5 PM on Wednesday."), ("closes", "", "Second Cup is closed right now. It opens at 5 PM on Wednesday."), ("opens", "", "Second Cup opens at 5 PM on Wednesday."), ("number", "", "Second Cup: (217) 555-0113."), ("address", "", "Second Cup is at 12 Example St, Anytown."),
    ("stars", "", "Second Cup has 4.4 stars from 556 reviews. People like this place's quick service, warm rolls, and window seats."), ("price", "", "Second Cup is $30 to $80 a person."), ("kind", "", "Second Cup is a fine dining restaurant."), ("busy", "", "Google doesn't say how busy Second Cup is right now."),
    ("has", "drive-through", "Yes: \u201cHas drive-through\u201d."), ("has", "delivery", "Yes: \u201cOffers delivery\u201d."), ("has", "takeout", "Yes: \u201cOffers takeout\u201d."), ("has", "reservations", "Yes: \u201cReserve a table\u201d."), ("has", "wheelchair", "Yes: \u201cWheelchair accessible entrance\u201d."), ("has", "live music", ""),
):
    said = spots.reply(what, detail, "Second Cup", spots.read(PAGE), PAGE, TUESDAY)
    check(f"says {what} {detail}", said == wanted, said)
said = spots.reply("several", (("address", ""), ("closes", ""), ("has", "live music")), "Second Cup", spots.read(PAGE), PAGE, TUESDAY)
check("two things at once", said == "Second Cup is at 12 Example St, Anytown. It's closed right now. It opens at 5 PM on Wednesday. Google's page doesn't mention live music.", said)
for hours, what, wanted in (
    ("Open \u00b7 Closes 10 PM", "open", "Second Cup is open. It closes at 10 PM."), ("Open \u00b7 Closes 12 AM", "closes", "Second Cup closes at midnight."), ("Open 24 hours", "closes", "Second Cup is open 24 hours."), ("Open 24 hours", "open", "Second Cup is open 24 hours."), ("Closes soon \u00b7 9 PM \u00b7 Opens 7 AM Wed", "closes", "Second Cup closes soon, at 9 PM."),
    ("Closed \u00b7 Opens 11 AM", "open", "Second Cup is closed right now. It opens at 11 AM."), ("Temporarily closed", "open", "Second Cup is temporarily closed."), ("Permanently closed", "closes", "Second Cup is permanently closed."), ("Opens soon \u00b7 7 AM", "open", "Second Cup opens soon, at 7 AM."), ("Open \u00b7 Closes 9:30 PM", "opens", "Second Cup is open now. It closes at 9:30 PM."), ("Closed \u00b7 Opens 12 PM Sat", "opens", "Second Cup opens at noon on Saturday."),
):
    said = spots.reply(what, "", "Second Cup", {"hours": hours}, [], TUESDAY)
    check(f"{hours} > {what}", said == wanted, said)
for day, wanted in {"saturday": "On Saturday, Second Cup is open 11 AM to 2 PM, 5 to 11 PM.", "tomorrow": "Tomorrow, Second Cup is open 5:30 AM to 10 PM.", "today": "Today, Second Cup is open 5:30 AM to 10 PM.", "sunday": "On Sunday, Second Cup is closed.", "monday": "On Monday, Second Cup is open 24 hours.", "new year's day": "On New Year's Day, Second Cup is closed. Google says its hours might differ.",
        "new year's eve": "On New Year's Eve, Second Cup is open 5:30 AM to 10 PM. Google says its hours might differ.", "weekend": "On Saturday, Second Cup is open 11 AM to 2 PM, 5 to 11 PM. On Sunday, it's closed.", "thanksgiving": "Google doesn't have Second Cup's hours for Thanksgiving yet."}.items():
    said = spots.reply("hours", day, "Second Cup", {"week": week}, [], TUESDAY)
    check(f"the hours for {day}", said == wanted, said)
said = spots.reply("hours", "", "Second Cup", {"week": week}, [], TUESDAY)
check("the whole week", said.splitlines()[0] == "Second Cup" and "Tuesday (today): 5:30 AM to 10 PM" in said and "Sunday: Closed" in said and len(said.splitlines()) == 8, said)
check("says it doesn't know", spots.reply("number", "", "Second Cup", {}, [], TUESDAY) == "Google doesn't have a phone number for Second Cup.", spots.reply("number", "", "Second Cup", {}, [], TUESDAY))
check("how busy", spots.reply("busy", "", "Second Cup", {}, ["Currently 45% busy, usually 60% busy."], TUESDAY) == "Second Cup is about 45% as busy as it gets, less than usual.", spots.reply("busy", "", "Second Cup", {}, ["Currently 45% busy, usually 60% busy."], TUESDAY))

# ---------------------------------------------------------------- reading a list

ROWS = [spots.a_row(title) for title in (
    "First Cup \u00b7 4.9 stars 214 Reviews \u00b7 Coffee shop \u00b7 2631 N Dirksen Pkwy \u00b7 Closed \u00b7 Opens 5:30 AM Wed \u00b7 \"Absolutely love how this place is open late.\"",
    "Second Cup \u00b7 4.8 stars 171 Reviews \u00b7 $10 to $20 \u00b7 Coffee shop \u00b7 40 Sample Ave \u00b7 Open \u00b7 Closes 9 PM \u00b7 \"I was pleasantly surprised.\"",
    "Open Door Caf\u00e9 \u00b7 4.7 stars 1,322 Reviews \u00b7 $1 to $10 \u00b7 Cafe \u00b7 Wheelchair accessible entrance \u00b7 Closed \u00b7 Opens 7 AM Wed",
    "Fourth Cup \u00b7 5.0 stars 2 Reviews \u00b7 $30 to $80 \u00b7 Coffee store \u00b7 1135 W Governor St \u00b7 Open \u00b7 Closes 12 AM",
    "Fifth Cup \u00b7 Sponsored \u00b7 3.6 stars 422 Reviews \u00b7 Coffee shop \u00b7 Open 24 hours")]
check("reads a row", ROWS[1] == {"name": "Second Cup", "stars": 4.8, "many": 171, "low": 10, "high": 20, "price": "$10 to $20", "status": "Open", "when": "Closes 9 PM", "address": "40 Sample Ave", "kind": "Coffee shop"}, ROWS[1])
check("a name that says open isn't open", ROWS[2]["status"] == "Closed" and ROWS[2]["name"] == "Open Door Caf\u00e9", ROWS[2])
for how, first in {"rated": "First Cup", "reviewed": "Open Door Caf\u00e9", "cheapest": "Open Door Caf\u00e9", "priciest": "Fourth Cup", "open": "Second Cup", "latest": "Fifth Cup"}.items():
    order = spots.in_order(ROWS, how)
    check(f"the {how} one", order and ROWS[order[0]]["name"] == first, [ROWS[at]["name"] for at in order])
for how, wanted in {"rated": "First Cup has the best reviews: 4.9 stars from 214. Second Cup is next, with 4.8 from 171.", "reviewed": "Open Door Caf\u00e9 has the most: 1,322 reviews, 4.7 stars.", "cheapest": "Open Door Caf\u00e9 is the cheapest, at $1 to $10.", "priciest": "Fourth Cup is the most expensive, at $30 to $80.", "latest": "Fifth Cup is open the latest: it's open 24 hours."}.items():
    said = spots.say_which(ROWS, how)
    check(f"says which is {how}", said == wanted, said)
check("which are open", spots.say_open(ROWS) == "3 of these 5 are open: Second Cup (closes at 9 PM), Fourth Cup (closes at midnight), and Fifth Cup (open 24 hours).", spots.say_open(ROWS))
check("none are open", spots.say_open([ROWS[0], ROWS[2]]) == "Neither of them is open. First Cup opens first, at 5:30 AM on Wednesday.", spots.say_open([ROWS[0], ROWS[2]]))
check("all are open", spots.say_open([ROWS[1], ROWS[3]]) == "They're both open: Second Cup (closes at 9 PM) and Fourth Cup (closes at midnight).", spots.say_open([ROWS[1], ROWS[3]]))
said = spots.say_names(ROWS)
check("the whole list", said.splitlines()[1] == "2. Second Cup, 4.8 stars, $10 to $20, open" and said.splitlines()[-1].startswith("Say \u201cthe second one\u201d"), said)
check("no stars to go by", spots.say_which([spots.a_row("Sixth Cup"), spots.a_row("Seventh Cup")], "rated") == "I can't see how these are rated.", spots.say_which([spots.a_row("Sixth Cup"), spots.a_row("Seventh Cup")], "rated"))

# what gas costs, however the page splits it up
PUMPS = [spots.a_row(title) for title in (
    "Sample Pumps \u00b7 3.9 stars 144 Reviews \u00b7 Gas station \u00b7 Wheelchair accessible entrance \u00b7 Closed \u00b7 Opens 6 AM Sat \u00b7 (217) 555-0101 \u00b7 $2.55/Regular *",
    "Corner Fuel \u00b7 3.8 stars 74 Reviews \u00b7 Gas station \u00b7 Open \u00b7 Closes 10 PM \u00b7 (217) 555-0102 \u00b7 $3.00 \u00b7 /Regular",
    "Hill Gas \u00b7 3.7 stars 87 Reviews \u00b7 Gas station \u00b7 5595 E Example Ave \u00b7 Open 24 hours \u00b7 $2.86 \u00b7 /Regular \u00b7 *",
    "Lake Fuel \u00b7 3.3 stars 190 Reviews \u00b7 Gas station \u00b7 Open \u00b7 Closes 11 PM")]
check("the phone number isn't part of the hours", spots.a_row("Sample Pumps \u00b7 Closed \u00b7 Opens 6 AM Sat (217) 555-0101")["when"] == "Opens 6 AM Sat" and spots.a_row("Sample Pumps \u00b7 Closed \u00b7 Opens 6 AM Sat +1 217-555-0101")["when"] == "Opens 6 AM Sat", spots.a_row("Sample Pumps \u00b7 Closed \u00b7 Opens 6 AM Sat (217) 555-0101"))
check("gas by the gallon", [row["price"] for row in PUMPS] == ["$2.55 a gallon", "$3.00 a gallon", "$2.86 a gallon", ""] and [row["low"] for row in PUMPS] == [2.55, 3.0, 2.86, 0], PUMPS)
check("the cheapest gas, and the cheapest that's open", spots.say_which(PUMPS, "cheapest") == "Sample Pumps is the cheapest, at $2.55 a gallon, but it's closed right now. Hill Gas is open, at $2.86.", spots.say_which(PUMPS, "cheapest"))
check("the cheapest gas when it's open", spots.say_which(PUMPS[1:], "cheapest") == "Hill Gas is the cheapest, at $2.86 a gallon.", spots.say_which(PUMPS[1:], "cheapest"))
check("the most expensive gas", spots.say_which(PUMPS, "priciest") == "Corner Fuel is the most expensive, at $3.00 a gallon.", spots.say_which(PUMPS, "priciest"))
check("what one of them charges", spots.from_the_row("price", "", "Hill Gas", PUMPS[2]) == "Hill Gas is $2.86 a gallon.", spots.from_the_row("price", "", "Hill Gas", PUMPS[2]))
check("gas on the whole list", "3. Hill Gas, 3.7 stars, $2.86 a gallon" in spots.say_names(PUMPS), spots.say_names(PUMPS))
check("the cheapest dinner doesn't change", spots.say_which(ROWS, "cheapest") == "Open Door Caf\u00e9 is the cheapest, at $1 to $10.", spots.say_which(ROWS, "cheapest"))
print(f"{checked} checks on places and lists of places, {wrong} wrong")
sys.exit(bool(wrong))
