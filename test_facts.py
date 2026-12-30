"""Checks facts.py: "how much is it?", "how long is this video?", "what are the ingredients?", answered from the page that's up. Run: python3 test_facts.py"""

import datetime
import json
import sys
import tempfile
import time
from pathlib import Path

import commands
import controls
import facts
import following
import lessons
import onward
import picking

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Spotify", "Safari", "Notes", "Mail", "Messages", "Reminders", "Calendar", "Claude", "Weather")}
lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"
checked = wrong = 0
VIDEO, ITEM = "https://www.youtube.com/watch?v=aB3dE5gH7jK", "https://www.amazon.com/Odyssey-Putter-Right-Inches/dp/B0DHSYMYKR/ref=sr_1_4"
RECIPE, STORY = "https://www.allrecipes.com/recipe/23600/worlds-best-lasagna/", "https://www.cnbc.com/2026/12/29/stock-market-today-live-updates.html"
CHART, GOOGLE, SHELF = "https://www.tradingview.com/chart/?symbol=NASDAQ%3ANVDA", "https://www.google.com/search?q=putters", "https://www.amazon.com/s?k=putters"


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


def ask(words, page, title="", app="com.apple.Safari"):
    onward.ABOUT.clear(), picking.PICKED.clear(), facts.STEP.clear()
    commands.DID.clear(), commands.OPENED.clear(), commands.LAST.clear(), following.forget()
    controls.FRONT.update(app=app, page=page, title=title)
    return commands.parse(commands.fix_words(words))


ASKING = {
    VIDEO: {
        "length": ["How long is this video?", "How long is it?", "How long is this?", "What's the length of this video?", "How many minutes is this?", "How long does this video run?", "How long is this thing?", "How long of a video is this?", "So how long is this video?"],
        "left": ["How much is left?", "How much time is left?", "How much longer is this?", "How much is left in this video?", "How far in am I?", "When does this end?", "How much longer does this go?", "How much of this is left?", "How much of the video is left?", "How many minutes are left?", "How far along am I?"],
        "who": ["Who made this?", "Who made this video?", "What channel is this?", "Who posted this?", "Whose video is this?", "Who is this?", "Whose channel is this?", "Who uploaded this video?", "What channel is this on?", "Who's the channel?", "What's the channel called?"],
        "views": ["How many views does it have?", "How many views does this have?", "How many people have watched this?", "How many views?", "How many times has this been watched?", "How many views is this at?"],
        "likes": ["How many likes does it have?", "How many likes?", "How many people liked this?"],
        "when": ["When was this posted?", "When was this uploaded?", "How old is this video?", "When did this come out?", "When was this video made?", "When was it published?", "How long ago was this posted?", "Is this video new?"],
        "subscribers": ["How many subscribers do they have?", "How many subscribers does this channel have?", "How big is this channel?", "How many followers does he have?"],
        "title": ["What's this video called?", "What's the name of this video?", "What video is this?", "What am I watching?", "What's the title of this video?", "What is this video?"],
    },
    ITEM: {
        "price": ["How much is it?", "How much does it cost?", "What's the price?", "How much is this?", "What does it cost?", "How much does this cost?", "How much are they?", "What does this run?", "How much would this be?", "Price?", "What's it cost?", "How much is that putter?", "How much money is it?", "What are they charging for it?"],
        "reviews": ["How are the reviews?", "How many stars does it have?", "What's it rated?", "Is it any good?", "What do people think of it?", "What do people say about it?", "Does it have good reviews?", "How many reviews does it have?", "What's the rating?", "Are the reviews good?", "Is it well reviewed?"],
        "stock": ["Is it in stock?", "Do they have it in stock?", "Is it available?", "Is this in stock?", "Is it sold out?", "Are they out of stock?", "How many are left?", "Do they have any left?", "Is it still available?", "Are there any left?"],
        "delivery": ["When would it get here?", "When will it get here?", "When can I get it?", "How long does shipping take?", "When would it arrive?", "How soon can I get it?", "When would it be delivered?", "Is shipping free?", "How much is shipping?", "What's the shipping?", "Does it come with free shipping?", "Can I get it by Friday?", "How fast can I get this?", "When does it ship?"],
        "brand": ["Who makes that putter?", "Who makes it?", "What brand is it?", "Who makes this?", "What brand is this?", "Who's it made by?", "What company makes this?"],
        "seller": ["Who sells it?", "Who's selling this?", "Who's the seller?", "Who is it sold by?", "Is it sold by Amazon?"],
        "returns": ["Can I return it?", "What's the return policy?", "Is it returnable?", "Can I send it back?", "Are returns free?", "How long do I have to return it?"],
        "prime": ["Is it on Prime?", "Is it Prime?", "Does it have Prime shipping?", "Is this Prime eligible?"],
        "sale": ["Is it on sale?", "Is this on sale?", "How much off is it?", "Is there a discount?", "What's the discount?", "Is it marked down?", "What was it originally?", "What's the regular price?"],
        "title": ["What is this?", "What's it called?", "What's this called?", "What am I looking at?"],
    },
    RECIPE: {
        "time": ["How long does it take?", "How long does this take to make?", "What's the cook time?", "How long does it take to cook?", "What's the total time?", "How long will this take?", "What's the prep time?", "How long is the prep?", "How long does this take?"],
        "ingredients": ["What are the ingredients?", "What do I need?", "Read me the ingredients", "What's in it?", "What do I need for this?", "What goes in it?", "Show me the ingredients", "What ingredients do I need?", "List the ingredients", "What's in this?"],
        "serves": ["How many does it serve?", "How many people does this feed?", "How many servings is this?", "How many servings?", "How much does it make?", "How many people does it serve?", "What's the yield?"],
        "calories": ["How many calories are in it?", "How many calories is this?", "How many calories per serving?", "What are the calories?"],
        "steps": ["Read me the steps", "Read me the instructions", "What are the steps?", "How do I make it?", "How do you make this?", "Read me the directions", "What are the directions?", "Show me the instructions", "Read me the recipe"],
        "step 1": ["What's the first step?", "What do I do first?", "Start with step one", "Read me the first step", "Read me step one", "Step one"],
        "step 3": ["What's step three?", "Read me step 3", "What's the third step?", "Go to step three"],
        "heat": ["What temperature?", "What temperature do I set the oven to?", "What do I set the oven to?", "How hot should the oven be?", "What temp?", "What should the oven be at?"],
        "reviews": ["How are the reviews?", "How many stars does it have?", "What's it rated?", "Is it any good?"],
        "title": ["What's this called?", "What recipe is this?", "What is this?"],
    },
    STORY: {
        "author": ["Who wrote this?", "Who wrote this article?", "Who's the author?", "Who is this by?", "Who wrote it?", "Who's this article by?"],
        "when": ["When was this written?", "When was this published?", "When was this article posted?", "How old is this article?", "What's the date on this article?", "When is this from?", "How recent is this article?"],
        "reading": ["How long is this article?", "How long would this take to read?", "How long of a read is this?", "How long is this story?", "How long will it take to read this?"],
        "title": ["What's this article called?", "What's the headline?", "What's the title of this article?"],
    },
}
for page, questions in ASKING.items():
    for what, phrases in questions.items():
        for said in phrases:
            did = ask(said, page)
            check(f"{page[12:24]} > {said}", did and did[0] == "fact" and did[1][0] == what.split()[0] and (what == what.split()[0] or did[1][1] == int(what.split()[1])) and did[1][-1], did)

# the same, put in ways no list of sentences would have. She goes by what every word in it is about
PUT_ANOTHER_WAY = {
    VIDEO: {"length": ["What's the runtime on this?", "Is this a long video?", "How long's this gonna be?", "Tell me how long this video is", "Is this video short?"], "left": ["How much have I got left?", "How much more of this is there?", "Is it almost over?", "How close to the end are we?", "Is this almost done?", "Are we almost done with this?"], "who": ["Who's behind this video?", "Who put this out?", "Which channel is this from?", "What's this guy's channel?", "Who's the guy in this video?"],
        "views": ["Has this got a lot of views?", "How popular is this video?", "What are the views at?", "Have a lot of people watched this?"], "likes": ["Do people like this video?", "Did people like this?"], "when": ["When'd this come out?", "Is this an old video?", "What year is this from?", "Is this recent?", "When was this put up?"], "subscribers": ["How many subs do they have?", "Does this channel have a lot of subscribers?"]},
    ITEM: {"price": ["What's that gonna cost me?", "What's the damage?", "How much are we talking?", "Give me the price", "Tell me how much it is", "Is it expensive?", "What's it going for?", "How much do they want for it?", "Is this cheap?"], "reviews": ["Are people happy with it?", "What's the star rating?", "Do people like it?", "Is it highly rated?", "What are the ratings like?"], "stock": ["Can I still get one?", "Do they have any?", "Is it back in stock yet?", "Are these available right now?", "Do they still have it?"],
        "delivery": ["Do they ship for free?", "How long until it's delivered?", "What's the delivery date?", "How soon would it be here?", "Would it get here by Saturday?", "Is it free shipping?", "Could it be here by Friday?"], "brand": ["Is this Titleist?", "Which company makes it?", "Who manufactures this?", "What company is this from?"], "seller": ["Is it from Amazon or a third party?", "Is this sold by a third party?"], "returns": ["What if I don't like it, can I return it?", "How long do I have to send it back?", "Can I get a refund on it?"],
        "sale": ["Was it more before?", "How much am I saving?", "Are there any deals on it?", "Is it cheaper than usual?", "Do I save anything?"]},
    RECIPE: {"time": ["How long's this gonna take me?", "How long to make it?", "How long does it bake?", "Is this a quick recipe?", "How long in the oven?", "How much time do I need for this?", "How long does it go in the oven?"], "ingredients": ["What's on the ingredient list?", "What do I have to buy?", "What am I going to need?", "Tell me the ingredients", "What all do I need?", "Do I need anything for this?"], "serves": ["Will this feed six people?", "How big is the recipe?", "How many does this make?", "Is this enough for six?", "Does this make a lot?"],
        "calories": ["What's the calorie count?", "How bad is it for me calorie wise?"], "heat": ["What's the oven supposed to be at?", "What do I preheat it to?", "Where do I set the oven?", "What degrees?"], "steps": ["Walk me through it", "What are the instructions?", "Walk me through the recipe", "Go through the steps with me"], "reviews": ["Do people like this recipe?", "Is this recipe any good?"]},
    STORY: {"author": ["What reporter wrote this?", "What's the author's name?", "Who's this written by?", "Who's the reporter?"], "when": ["Is this from today?", "What day was this published?", "Is this article old?", "Is this recent news?"], "reading": ["How long's this article?", "Is this a long read?", "How many minutes to read this?", "Is this a quick read?"], "title": ["What's the headline say?", "Read me the headline"]},
}
MORE_WAYS = {
    VIDEO: {"length": ["What's the total time on this video?", "How many minutes long is this?"], "left": ["Where am I at in this video?", "Are we near the end?", "How much of it have I watched?", "How much time do I have left on this?"], "who": ["Who does this channel belong to?", "What's the YouTuber's name?", "Who are these guys?"], "views": ["Has anybody watched this?", "How many hits does it have?", "Did this do well?", "Did this video blow up?"],
        "when": ["When did they post this?", "How long has this been up?", "What's the date on this video?", "How long has this been out?"], "subscribers": ["How many people follow them?", "How many people subscribe to this channel?"]},
    ITEM: {"price": ["What would I pay for this?", "What's the price tag?", "What's the total?", "What are they selling it for?"], "reviews": ["How do people rate it?", "Any complaints about it?", "What do the reviews say about it?"], "stock": ["Did they run out?", "Can I order one right now?", "Did it sell out?", "Can I still buy it?"], "delivery": ["If I order now when would it come?", "What does shipping run?", "How quick is the shipping?", "What's shipping cost?"], "brand": ["Whose brand is this?"],
        "seller": ["Is Amazon selling this?"], "returns": ["Can I bring it back if it doesn't fit?", "Do they give refunds?", "What if it doesn't work, can I return it?"], "sale": ["Is there a promo code?", "Any coupons for this?", "Any discounts?"]},
    RECIPE: {"time": ["How long am I looking at?", "How long until it's ready?", "What's the time on this?", "How long before it's done?"], "ingredients": ["What stuff do I need?", "What should I grab from the store?", "What's all in this?", "What do I need to get from the store?"], "serves": ["How many mouths does this feed?", "How many portions?"], "calories": ["Is this healthy?"], "protein": ["How much protein?", "How much protein is in it?", "How much protein does it have?"], "fat": ["How much fat is in this?"], "carbs": ["How many carbs?", "How many carbs are in it?"], "sugar": ["How much sugar is in this?"], "sodium": ["How much salt is in it?", "How much sodium does it have?"],
        "heat": ["Oven temperature?", "What's the oven temp on this?"], "steps": ["How's it made?", "Take me through the steps", "Talk me through it"], "step": ["What's the first thing I do?", "What do I do to start?"]},
    STORY: {"author": ["Who reported this?", "What's the byline?", "Whose byline is this?"], "when": ["When'd they write this?", "Is this up to date?", "When was the last update?", "When was this last updated?"]},
}
THE_WAY_PEOPLE_TALK = {
    VIDEO: {"length": ["Yo how long is this"], "left": ["How much longer do I have on this video", "How long until it's over", "What's left on this", "How much is left to watch", "How long till it ends"], "who": ["What channel am I watching", "Who is this dude", "Who's this lady"], "views": ["Does this have a million views"], "when": ["How long ago did they post it"], "title": ["What's this one called"]},
    ITEM: {"price": ["Yo how much is this", "What's it gonna run me", "How much is it on here", "How much is it here"], "reviews": ["Is it any good though", "Is it actually good"], "stock": ["They still got these?", "Is it unavailable", "They still have it?"], "delivery": ["How many days does shipping take", "How many days until it gets here"], "brand": ["Who's the brand"], "returns": ["Do they accept returns", "Do they take returns"]},
    RECIPE: {"ingredients": ["Read off the ingredients", "Run down the ingredients"], "steps": ["Read me the whole recipe", "Read the whole thing to me"], "reviews": ["Is it a good recipe"]}, STORY: {"title": ["What's the name of this article"]},
}
for page, questions in [*PUT_ANOTHER_WAY.items(), *MORE_WAYS.items(), *THE_WAY_PEOPLE_TALK.items()]:
    for what, phrases in questions.items():
        for said in phrases:
            did = ask(said, page)
            check(f"put another way, {page[12:24]} > {said}", did and did[0] == "fact" and did[1][0] == what, did)

# the same thing somewhere else
NAMED = "Amazon.com: Odyssey Golf DFX Putter (Right Hand (2025), 35 Inches, V Line Fang, Oversized Grip) : Sports & Outdoors"
for said, wanted in {"Same thing on Walmart": "walmart.com/search?q=Odyssey+Golf+DFX+Putter", "Is it cheaper at Walmart?": "walmart.com/search?q=Odyssey+Golf+DFX+Putter", "Does Walmart have it?": "walmart.com/search?q=Odyssey", "Compare it with Best Buy": "bestbuy.com/site/searchpage.jsp?st=Odyssey", "How much is it at Walmart?": "walmart.com/search?q=Odyssey", "What about Walmart?": "walmart.com/search?q=Odyssey", "Check Walmart": "walmart.com/search?q=Odyssey",
        "See if Target has it": "target.com/s?searchTerm=Odyssey", "Look for this on eBay": "ebay.com/sch/i.html?_nkw=Odyssey", "Find this on Walmart": "walmart.com/search?q=Odyssey", "Is this at Target?": "target.com/s?searchTerm=Odyssey", "Do they have it at Target?": "target.com/s?searchTerm=Odyssey", "Show me reviews of this on YouTube": "youtube.com/results?search_query=Odyssey+Golf+DFX+Putter+review", "Find me a video review of it": "youtube.com/results?search_query=Odyssey+Golf+DFX+Putter+review", "Are there any video reviews of this?": "youtube.com/results?search_query=Odyssey+Golf+DFX+Putter+review"}.items():
    did = ask(said, ITEM, NAMED)
    check(f"the same thing somewhere else > {said}", did and did[0] == "url" and wanted in did[1], did)
for title, name in {NAMED: "Odyssey Golf DFX Putter", "Titleist Pro V1 Golf Balls, White, 12 Pack - Walmart.com": "Titleist Pro V1 Golf Balls", "Ninja Air Fryer XL | Best Buy": "Ninja Air Fryer XL", "Amazon.com : Callaway Golf Men's Weather Spann Premium Golf Glove 2-Pack : Sports & Outdoors": "Callaway Golf Men's Weather Spann Premium Golf Glove", "Coastal Polo | Tidewater": "Coastal Polo"}.items():
    check(f"what it's called: {title[:30]}", facts.short_name(title) == name, facts.short_name(title))
check("not without its name", ask("What about Walmart?", ITEM, "")  in (None, ("url", "https://www.walmart.com")), ask("What about Walmart?", ITEM, ""))

# cooking along: the steps one at a time
for said, wanted in {"Next": 3, "Next step": 3, "What's next?": 3, "Then what?": 3, "Okay, what's next?": 3, "What do I do next?": 3, "Keep going": 3, "Done, what's next?": 3, "Say that again": 2, "Repeat that": 2, "What was that?": 2, "Read that again": 2, "Go back a step": 1, "Previous step": 1, "What was the last step?": 1, "What was the step before that?": 1, "And then?": 3, "Now what?": 3}.items():
    ask("Hello", RECIPE)
    facts.STEP.update(page=RECIPE, at=2, time=time.time())
    did = commands.parse(commands.fix_words(said))
    check(f"on step two > {said}", did and did[0] == "fact" and did[1][:2] == ("step", wanted), did)
    facts.STEP["time"] = time.time() - 7200
    did = commands.parse(commands.fix_words(said))
    check(f"two hours later > {said}", not did or did[0] != "fact", did)

# not about the page
for page in (VIDEO, ITEM, RECIPE, STORY):
    for said in ("How long is the flight to Denver?", "What's the price of gold?", "How much is Nvidia?", "Who is Scottie Scheffler?", "When is my meeting?", "How are you?", "What time is it?", "How much money do I have?", "Who won the game?", "When was Costco founded?", "How long until 5?", "What's the capital of France?", "How old is Tiger Woods?", "Who made the iPhone?",
            "What do you think of it?", "How much should I invest?", "How long have you been running?", "When does the market open?", "Who are you?", "What's my name?", "How many followers does Taylor Swift have?", "What's the price of Bitcoin?", "How many people live in Denver?", "Is it going to rain?", "Is it Friday?", "Who called me?", "How long is a football field?", "What's the best putter?",
            "Can you return my call?", "Buy it", "Send it to Katie", "How much is 20 percent of 80?", "What are the steps to open a Roth IRA?", "How do I make a chart in Excel?", "The one on Third, then", "The second one", "How much money do I have total?", "Make sure the oven is set to 350", "Does this song belong to the classics?", "If I order a new card how long would it take?", "What year is it?", "What temperature is it?", "What's the temperature?", "How long does it take to get to Dallas?", "What's new?", "What's the date?", "How long until we get there?", "How much time is left until we get there?", "What is left to do today?", "How many likes did I get today?", "What's the name of the day today?", "Let me know when it's been 5 minutes", "What's the best time to post?", "How long do I cook a steak for?", "What time does it end?", "Are we done?", "I'm almost done", "This is taking a long time",
            "Is it a good time to buy?", "Is this right?", "Do you have time?", "How much did I make today?", "What do I need to know?", "What do I need to do?", "Can you make this quick?", "How long have we been talking?", "Did it save?", "Save it", "Who's calling?", "Is it hot outside?", "Is it over?", "It's too expensive", "I like this", "Set the oven timer for 20 minutes", "What company does he work for?",
            "How much is the flight?", "How much is that house?", "Who makes the best irons?"):
        did = ask(said, page)
        check(f"not about {page[12:24]} > {said}", not did or did[0] != "fact", did)
for said in ("How much is it?", "How long is this video?", "Who made this?", "What are the ingredients?", "Is it in stock?", "Who wrote this?", "Read me the steps", "How many views does it have?", "When would it get here?"):
    for page, app in ((CHART, "com.apple.Safari"), (GOOGLE, "com.apple.Safari"), (SHELF, "com.apple.Safari"), ("https://www.schwab.com/client/accounts/summary-of-things", "com.apple.Safari"), ("https://mail.google.com/mail/u/0/#inbox/FMfcgzQ", "com.apple.Safari"), ("", "com.anthropic.claudefordesktop"), ("", "com.apple.Notes")):
        did = ask(said, page, "", app)
        check(f"nothing to answer it on {page[8:28] or app} > {said}", not did or did[0] != "fact", did)
for said in ("Show me the reviews", "Go to the reviews", "Read me the reviews", "Let me see the reviews", "Scroll down to the reviews"):
    did = ask(said, ITEM)
    check(f"to look at them, not hear about them > {said}", not did or did[0] != "fact", did)
check("a timer that's running comes first", (setattr(controls, "TIMING", True), ask("How much time is left?", VIDEO))[1] == ("timers", "left"), ask("How much time is left?", VIDEO))
controls.TIMING = False

# ---------------------------------------------------------------- a video

WATCHING = ["Guide", "YouTube Home", "Pause (k)", "Mute (m)", "4 Minutes 30 Seconds of 34 Minutes 12 Seconds", "Settings", "My Lesson With A Putting Coach", "Sunday Golf Club", "Sunday Golf Club", "Verified", "858K subscribers", "Subscribe to Sunday Golf Club.", "like this video along with 4,781 other people", "Dislike this video", "Share", "305K views", "1y ago", "#GolfCoach", "A huge thank you to the coach for his time.",
    "Can we beat them in a match? 50 minutes", "Two Putts", "610 thousand views 20 hours ago"]
seen = facts.a_video(WATCHING, "My Lesson With A Putting Coach - YouTube")
for name, value in {"length": 34 * 60 + 12, "at": 4 * 60 + 30, "who": "Sunday Golf Club", "subscribers": "858K", "views": "305K", "when": "1y ago", "likes": "4,781", "title": "My Lesson With A Putting Coach"}.items():
    check(f"a video's {name}", seen.get(name) == value, seen.get(name))
for what, says in {"length": "It's 34 minutes and 12 seconds long.", "left": "29 minutes and 42 seconds left.", "who": "It's by Sunday Golf Club, with 858K subscribers.", "views": "It has 305K views.", "likes": "4,781 people like it.", "when": "It was posted a year ago.", "subscribers": "Sunday Golf Club has 858K subscribers.", "title": "It's \u201cMy Lesson With A Putting Coach\u201d, by Sunday Golf Club."}.items():
    check(f"says a video's {what}", facts.say_video(what, seen) == says, facts.say_video(what, seen))
AN_AD = ["Sponsored", "My Ad Center", "1 of 2", "Pause (k)", "0 Minutes 1 Seconds of 0 Minutes 34 Seconds", "My Lesson With A Putting Coach", "Sunday Golf Club", "858K subscribers"]
check("an ad's length isn't the video's", facts.a_video(AN_AD, "My Lesson With A Putting Coach - YouTube").get("length") is None, facts.a_video(AN_AD, "My Lesson - YouTube"))
SOURCE = '<html><link rel="canonical" href="https://www.youtube.com/watch?v=aB3dE5gH7jK"><meta itemprop="duration" content="PT34M12S"><script>var x = {"videoDetails":{"videoId":"aB3dE5gH7jK","title":"My Lesson","lengthSeconds":"2052","author":"Sunday Golf Club","viewCount":"305123"}}</script></html>'
check("the page's own source has it, even during an ad", facts.from_youtube(SOURCE, VIDEO).get("length") == 2052, facts.from_youtube(SOURCE, VIDEO))
check("unless it's from the video before", facts.from_youtube(SOURCE, VIDEO.replace("aB3dE5gH7jK", "abcdefghijk")) == {}, facts.from_youtube(SOURCE, VIDEO.replace("aB3dE5gH7jK", "abcdefghijk")))
for seconds, words in {45: "45 seconds", 60: "1 minute", 61: "1 minute and 1 second", 3600: "1 hour", 5400: "1 hour and 30 minutes", 7325: "2 hours and 2 minutes", 120: "2 minutes"}.items():
    check(f"{seconds} seconds in words", facts.in_time(seconds) == words, facts.in_time(seconds))
for ago, words in {"1y ago": "a year ago", "2y ago": "2 years ago", "3 months ago": "3 months ago", "1mo ago": "a month ago", "5d ago": "5 days ago", "1 day ago": "a day ago", "20 hours ago": "20 hours ago", "2w ago": "2 weeks ago", "Dec 3, 2026": "on Dec 3, 2026", "Premiered Dec 3, 2026": "on Dec 3, 2026"}.items():
    check(f"{ago} in words", facts.in_ago(ago) == words, facts.in_ago(ago))

# ---------------------------------------------------------------- something in a store

AMAZON = ["Sponsored ad. Click to learn more information.", "$169.99", "Price history", "prime", "FREE delivery Sunday, January 3", "Deliver to Pat", "In Stock", "Quantity:", "Add to cart", "Buy Now", "Shipped and sold by Amazon.com", "FREE refund/replacement until Jan 31, 2027", "2-Year Protection Plan for $18.99", "Visit the Odyssey Store", "Odyssey Golf DFX Putter (Right Hand (2025), 35 Inches, V Line Fang, Oversized Grip)", "4.7 out of 5 stars", "74 Reviews", "Overall Pick", "200+ bought in past month", "$169.99", "Or $34.00 /mo (5 mo) at 0% APR.", "FREE Returns"]
item = facts.an_item(AMAZON, "Amazon.com: Odyssey Golf DFX Putter (Right Hand (2025), 35 Inches, V Line Fang, Oversized Grip) : Sports & Outdoors")
for name, value in {"price": 169.99, "stars": "4.7", "many": "74", "stock": "In Stock", "delivery": "FREE delivery Sunday, January 3", "brand": "Odyssey", "seller": "Amazon.com", "prime": True}.items():
    check(f"an item's {name}", item.get(name) == value, item.get(name))
for what, says in {"price": "It's $169.99.", "reviews": "It has 4.7 stars from 74 reviews.", "stock": "It's in stock.", "delivery": "Free delivery Sunday, January 3.", "brand": "It's made by Odyssey.", "seller": "It's sold by Amazon.com.", "returns": "Free refund or replacement until Jan 31, 2027.", "prime": "Yes, it's on Prime.", "sale": "It doesn't look like it. It's $169.99.", "title": "It's \u201cOdyssey Golf DFX Putter\u201d."}.items():
    check(f"says an item's {what}", facts.say_item(what, item) == says, facts.say_item(what, item))
ON_SALE = ["$84.99 with 15 percent savings", "List Price: $99.99", "Only 3 left in stock - order soon.", "FREE delivery Tomorrow", "Brand: Titleist", "4.8 out of 5 stars", "1,204 ratings"]
cheap = facts.an_item(ON_SALE, "Amazon.com: Titleist Pro V1 : Sports")
for what, says in {"price": "It's $84.99, down from $99.99.", "sale": "Yes. It's $84.99, down from $99.99. That's 15% off.", "stock": "Only 3 left in stock.", "brand": "It's made by Titleist.", "reviews": "It has 4.8 stars from 1,204 reviews."}.items():
    check(f"on sale: {what}", facts.say_item(what, cheap) == says, facts.say_item(what, cheap))
check("gone", facts.say_item("stock", facts.an_item(["Currently unavailable.", "We don't know when or if this item will be back in stock."], "")) == "It's unavailable right now.", facts.say_item("stock", facts.an_item(["Currently unavailable."], "")))
check("nothing to say when it isn't there", facts.say_item("price", facts.an_item(["Add to cart"], "")) == "" and facts.say_item("delivery", {}) == "", "")


def page(*things):
    return "<html><head>" + "".join(f'<script type="application/ld+json">{json.dumps(thing)}</script>' for thing in things) + "</head><body>hello</body></html>"


SHOP = page({"@context": "https://schema.org", "@type": "Product", "name": "Coastal Polo", "brand": {"@type": "Brand", "name": "Tidewater"}, "offers": {"@type": "Offer", "price": "68.00", "priceCurrency": "USD", "availability": "https://schema.org/InStock"}, "aggregateRating": {"ratingValue": 4.56, "reviewCount": 1289}})
told = facts.from_the_page(SHOP, "Product", "Coastal Polo | Tidewater")
check("a shop that says it itself", facts.say_item("price", told) == "It's $68." and facts.say_item("brand", told) == "It's made by Tidewater." and facts.say_item("stock", told) == "It's in stock." and facts.say_item("reviews", told) == "It has 4.6 stars from 1,289 reviews.", told)
GRAPH = page({"@graph": [{"@type": "WebSite", "name": "Shop"}, {"@type": ["Product", "Thing"], "name": "Coastal Polo", "offers": [{"price": 68, "availability": "OutOfStock"}, {"price": 72, "availability": "OutOfStock"}]}]})
told = facts.from_the_page(GRAPH, "Product", "Coastal Polo")
check("several prices", facts.say_item("price", told) == "It's $68 to $72." and facts.say_item("stock", told) == "It's out of stock.", (told, facts.say_item("price", told)))
check("a page that's changed since isn't believed", facts.from_the_page(SHOP, "Product", "Wool Socks | Tidewater") == {}, facts.from_the_page(SHOP, "Product", "Wool Socks | Tidewater"))
check("broken words are left alone", facts.from_the_page('<script type="application/ld+json">{oops</script>', "Product", "x") == {} and facts.from_the_page("", "Product", "x") == {}, "")

# ---------------------------------------------------------------- a recipe

COOK = page([{"@type": "Recipe", "name": "Weeknight Lasagna", "prepTime": "PT30M", "cookTime": "PT2H30M", "totalTime": "PT3H15M", "recipeYield": ["12", "12 servings"], "nutrition": {"calories": "448 kcal", "proteinContent": "30 g", "carbohydrateContent": "37 g", "fatContent": "21 g", "sodiumContent": "1400 mg"}, "aggregateRating": {"ratingValue": "4.8", "ratingCount": "20645"},
    "recipeIngredient": ["1 pound sweet sausage", "0.75 pound ground beef", "&frac12; cup minced onion"], "recipeInstructions": [{"@type": "HowToStep", "text": "Cook the sausage and beef until browned."}, {"@type": "HowToSection", "itemListElement": [{"@type": "HowToStep", "text": "Heat the oven to 375 degrees F (190 degrees C)."}, {"@type": "HowToStep", "text": "Bake for 25 minutes."}]}]}])
dish = facts.from_the_page(COOK, "Recipe", "World's Best Weeknight Lasagna Recipe")
for what, says in {"time": "3 hours and 15 minutes in all: 30 minutes to prepare and 2 hours and 30 minutes to cook.", "serves": "It makes 12 servings.", "calories": "448 calories a serving.", "protein": "30 grams of protein a serving.", "carbs": "37 grams of carbs a serving.", "sodium": "1400 milligrams of sodium a serving.", "sugar": "", "reviews": "It has 4.8 stars from 20,645 reviews.", "title": "It's \u201cWeeknight Lasagna\u201d.", "heat": "375 degrees."}.items():
    check(f"a recipe's {what}", facts.say_recipe(what, 0, dish) == says, facts.say_recipe(what, 0, dish))
said = facts.say_recipe("ingredients", 0, dish)
check("the ingredients are for reading", said.splitlines()[0] == "Weeknight Lasagna" and "1 pound sweet sausage" in said and "\u00bd cup minced onion" in said and len(said.splitlines()) == 4, said)
said = facts.say_recipe("steps", 0, dish)
check("all the steps", said.splitlines()[1] == "1. Cook the sausage and beef until browned." and said.splitlines()[3] == "3. Bake for 25 minutes.", said)
check("one step", facts.say_recipe("step", 2, dish) == "Step 2 of 3: Heat the oven to 375 degrees F.", facts.say_recipe("step", 2, dish))
check("the last step", facts.say_recipe("step", 3, dish) == "Step 3 of 3: Bake for 25 minutes. That's the last one.", facts.say_recipe("step", 3, dish))
check("past the last step", facts.say_recipe("step", 4, dish) == "That was the last step.", facts.say_recipe("step", 4, dish))
PLAIN = page({"@type": "Recipe", "name": "Toast", "recipeInstructions": "Slice the bread.\nToast it.\nButter it.", "recipeYield": 2, "totalTime": "PT5M"})
check("steps in one piece", facts.say_recipe("step", 2, facts.from_the_page(PLAIN, "Recipe", "Toast")) == "Step 2 of 3: Toast it." and facts.say_recipe("serves", 0, facts.from_the_page(PLAIN, "Recipe", "Toast")) == "It makes 2 servings." and facts.say_recipe("time", 0, facts.from_the_page(PLAIN, "Recipe", "Toast")) == "5 minutes in all.", facts.from_the_page(PLAIN, "Recipe", "Toast"))

# ---------------------------------------------------------------- an article

NEWS = page({"@type": "NewsArticle", "headline": "Stocks close higher", "author": [{"@type": "Person", "name": "Pat Rivers"}, {"@type": "Person", "name": "Sam Hill"}], "datePublished": datetime.datetime(2026, 12, 29, 21, 12).astimezone().isoformat(), "dateModified": "2026-12-30T01:00:00Z"})
story = facts.from_the_page(NEWS, "Article", "Stocks close higher - CNBC")
NOW = time.mktime((2026, 12, 30, 9, 0, 0, 0, 0, -1))
check("who wrote it", facts.say_story("author", story, 0, NOW) == "It's by Pat Rivers and Sam Hill.", facts.say_story("author", story, 0, NOW))
check("when", facts.say_story("when", story, 0, NOW).startswith("It was published yesterday"), facts.say_story("when", story, 0, NOW))
check("how long a read", facts.say_story("reading", story, 1150, NOW) == "About 5 minutes to read. It's 1,150 words.", facts.say_story("reading", story, 1150, NOW))
check("its headline", facts.say_story("title", story, 0, NOW) == "It's \u201cStocks close higher\u201d.", facts.say_story("title", story, 0, NOW))
check("nothing known, nothing said", facts.say_story("author", {}, 0, NOW) == "", "")
print(f"{checked} checks on what a page says about itself, {wrong} wrong")
sys.exit(bool(wrong))
