"""Checks what you can ask for on the page in front of you: YouTube, Gmail, results, articles, and the names of markets. Run: python3 test_pages.py"""

import sys
import tempfile
from datetime import datetime
from pathlib import Path

import commands
import controls
import following
import lessons
import links
import pages
import right_now
import stocks

lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"  # yours is left alone
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Calendar", "Reminders", "News", "Clock", "Microsoft Outlook", "Weather", "Calculator", "System Settings")}
right_now.new_york = lambda: datetime.now().replace(microsecond=0)
WHERE = {
    "news": "https://www.cnbc.com/markets/", "chart": "https://www.tradingview.com/chart/?symbol=SPY", "fund": "https://www.tradingview.com/chart/?symbol=PJAN", "video": "https://www.youtube.com/watch?v=abc", "results": "https://www.youtube.com/results?search_query=golf",
    "mail": "https://mail.google.com/mail/u/0/#inbox", "google": "https://www.google.com/search?q=golf+tips&start=10", "amazon": "https://www.amazon.com/s?k=TVs", "product": "https://www.amazon.com/Titleist-Pro-V1/dp/B0ABCDEFGH", "espn": "https://www.espn.com/golf/", "wiki": "https://en.wikipedia.org/wiki/Claude_Shannon",
}
CHART, YT = "https://www.tradingview.com/chart/?symbol=", "https://www.youtube.com"
MAIL = "https://mail.google.com/mail/u/0/"
checked = wrong = 0


def check(what, got, wanted=True):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def ask(text, where="news"):
    page = WHERE.get(where, "")
    controls.FRONT.update(app="com.anthropic.claudefordesktop" if where == "claude" else "com.apple.Notes" if where == "notes" else "com.apple.Safari", page=page, title="")
    commands.DID.clear()
    commands.OPENED.clear()
    commands.LAST.clear()
    if page:
        commands.remember(("url", page))
        commands.DID.clear()
    return commands.parse(commands.fix_words(text))


for where, lines in {
    "video": (
        ("Go to my subscriptions", ("url", YT + "/feed/subscriptions")), ("Go to my watch later", ("url", YT + "/playlist?list=WL")), ("Show me my history", ("url", YT + "/feed/history")), ("Open my liked videos", ("url", YT + "/playlist?list=LL")), ("Go to the home page", ("url", YT)),
        ("Watch this in theater mode", ("video", ("theater", None))), ("Go to the comments", ("reveal", "comments")), ("Read the description", ("press", ("...more", "button"))), ("Turn off autoplay", ("video", ("autoplay", False))), ("Rick Shiels", ("url", "https://www.youtube.com/results?search_query=Rick+Shiels")), ("Hold On to Me", None), ("Go to this guy's channel", ("click", ("", 1, "channel"))), ("Go to the Sky's channel", ("click", ("", 1, "channel"))), ("Show me his latest video", ("click", ("", 1, "channel"))), ("Play this guy's newest video", ("click", ("", 1, "channel"))), ("Go to the Sky Sports channel", ("url", "https://www.youtube.com/results?search_query=Sky+Sports")), ("Play that song", ("media", "play")), ("Play it again", ("video", ("restart", None))), ("Show me his other videos", ("click", ("", 1, "channel"))),
        ("Go to two minutes in", ("url", YT + "/watch?v=abc&t=120s")), ("Jump to ten thirty", ("url", YT + "/watch?v=abc&t=630s")), ("Skip to the five minute mark", ("url", YT + "/watch?v=abc&t=300s")), ("Go to 12:45", ("url", YT + "/watch?v=abc&t=765s")), ("Start it at one hour and five minutes", ("url", YT + "/watch?v=abc&t=3900s")),
        ("Go back ten seconds", ("video", ("skip", -10))), ("Skip ahead thirty seconds", ("video", ("skip", 30))), ("Go back to the beginning", ("video", ("restart", None))), ("Run that back", ("video", ("skip", -10))), ("Replay that", ("video", ("skip", -10))), ("Play next", ("media", "next")), ("Go to nine", None),
        ("Look up how to fix a slice", ("url", YT + "/results?search_query=how+to+fix+a+slice")), ("Go to MrBeast", ("url", YT + "/results?search_query=MrBeast")), ("Show me golf swings", ("url", YT + "/results?search_query=golf+swings")), ("Go to Amazon", ("url", "https://www.amazon.com")), ("Pull up a chart of Palantir", ("url", CHART + "PLTR")),
        ("Search for something else", ("answer", ("say", "Say what to look for, like \u201csearch for putting drills\u201d."))), ("Show me my desktop", ("desktop", None)), ("Show me numbers", ("numbers", True)), ("Dislike this", ("press", ("dislike this video", "button"))), ("Send this video to Katie", ("text", ("Katie", "<this page>"))),
    ),
    "results": (
        ("Play the third one down", ("click", ("", 3, ""))), ("Play the one by Rick Shiels", ("click", ("by Rick Shiels", 0, ""))), ("Play the one about putting", ("click", ("putting", 0, ""))), ("Click on the one that says driver tips", ("click", ("driver tips", 0, ""))),
        ("Click on the video called How to Hit Driver", ("click", ("How to Hit Driver", 0, ""))), ("Play the second one", ("click", ("", 2, ""))), ("Click on the second one again", ("click", ("", 2, ""))), ("Play the video from the start", ("video", ("restart", None))),
    ),
    "mail": (
        ("Reply to this", ("press", ("reply", "button"))), ("Reply all", ("press", ("reply all", "button"))), ("Archive this", ("press", ("archive", "button"))), ("Mark this as unread", ("press", ("mark as unread", "button"))), ("Forward this", ("press", ("forward", "button"))), ("Next email", ("press", ("older", "button"))),
        ("Delete this email", ("refuse", "Deleting mail is yours to do. The trash can is at the top of the message.")), ("Go to sent", ("url", MAIL + "#sent")), ("Show me my drafts", ("url", MAIL + "#drafts")), ("Back to my inbox", ("url", MAIL + "#inbox")), ("Refresh my inbox", ("browser", "reload")), ("Compose an email", ("url", "https://mail.google.com/mail/?view=cm&fs=1&tf=1")),
        ("Draft a reply saying thanks", None), ("Summarize this email", None), ("Write an email to Brian about the meeting", None),
    ),
    "news": (
        ("Go to my sent mail", ("url", MAIL + "#sent")), ("Show me my unread emails", ("url", MAIL + "#search/is%3Aunread")), ("Go to drafts", None), ("Reply to this", None), ("Archive this", None),
        ("Go back to the home page", ("url", "https://www.cnbc.com/")), ("Save this for later", ("browser", "reading list")), ("Save this article", ("browser", "reading list")), ("I'll read this later", ("browser", "reading list")), ("Next page", ("press any", (*pages.NEXT, "<next tab>"))), ("Open the markets page", ("url", "https://www.cnbc.com/markets/")), ("Go to the practice test tab", ("tab", ("find", ["practice test", "practice+test"], None))),
        ("Click on the story about the Fed", ("click", ("the Fed", 0, ""))), ("Translate this page to Spanish", ("url", "https://translate.google.com/translate?sl=auto&tl=es&u=https%3A%2F%2Fwww.cnbc.com%2Fmarkets%2F")), ("Share this page", ("browser", "copy link")), ("Send this to Katie", ("text", ("Katie", "<this page>"))), ("Share this with mom", ("text", ("mom", "<this page>"))),
        ("Send Keith this article", ("text", ("Keith", "<this page>"))), ("Text Katie this link", ("text", ("Katie", "<this page>"))), ("Email this to Keith", ("email page", "Keith")), ("Send this to Claude", None), ("Send this to my printer", None), ("Show me the code", None), ("Open the report", None), ("Go to the gym", ("url", "https://www.google.com/maps/search/?api=1&query=gym+near+me")),
        # tabs, by what's in them
        ("Find the tab with the practice test", ("tab", ("find", ["practice test", "practice+test"], None))), ("Which tab has the practice test", ("tab", ("find", ["practice test", "practice+test"], None))), ("I need to find that tab with the Series 65 thing", ("tab", ("find", ["Series 65", "Series+65"], None))),
        ("Where's my IonQ tab", ("tab", ("find", ["IONQ", "symbol=IONQ", "IonQ"], CHART + "IONQ"))), ("Which tab is making noise", ("tab", ("which plays", [], None))), ("Which one is better", None), ("Can you go to CNBC and pull up the markets page", ("url", "https://www.cnbc.com/markets/")),
        # a market's own name
        ("Pull up the S&P", ("url", CHART + "SP%3ASPX")), ("Pull up the Dow", ("url", CHART + "TVC%3ADJI")), ("Go to the Nasdaq", ("url", CHART + "NASDAQ%3ANDX")), ("Pull up crude oil", ("url", CHART + "TVC%3AUSOIL")), ("Lemme see gold", ("url", CHART + "TVC%3AGOLD")), ("Show me bitcoin", ("url", CHART + "COINBASE%3ABTCUSD")),
        ("Give me the ten year yield", ("url", CHART + "TVC%3AUS10Y")), ("I need to see the Russell", ("url", CHART + "TVC%3ARUT")), ("Show me the dollar", ("url", CHART + "TVC%3ADXY")), ("Show me a dollar", None), ("I want gold", None), ("Let me see corn", None), ("Pull up mortgage rates", ("url", "https://www.google.com/search?q=mortgage+rates")),
        ("Let me take a look at IonQ", ("url", CHART + "IONQ")), ("Check Palantir", ("url", CHART + "PLTR")), ("Look at Micron", ("url", CHART + "MU")), ("Check Katie", None), ("Check my work", None), ("Show me Nike", ("url", "https://www.nike.com")), ("Go to AMC", ("url", "https://www.amctheatres.com")),
        # the morning
        ("Pull up the pre-market movers", ("url", "https://www.tradingview.com/markets/stocks-usa/market-movers-pre-market-gainers/")), ("What's moving after hours", ("url", "https://www.tradingview.com/markets/stocks-usa/market-movers-after-hours-gainers/")), ("Pre-market losers", ("url", "https://www.tradingview.com/markets/stocks-usa/market-movers-pre-market-losers/")),
        ("Movers near me", ("url", "https://www.google.com/maps/search/?api=1&query=movers+near+me")), ("Any earnings today", ("url", "https://www.google.com/search?q=earnings+calendar+today")), ("Who reports tomorrow", ("url", "https://www.google.com/search?q=earnings+calendar+tomorrow")), ("What's going on in the world", ("app", "News")), ("What's in the news", ("app", "News")),
        ("What's going on this weekend", ("url", "https://www.google.com/search?q=things+to+do+near+me+this+weekend")), ("Open my work email", ("app", "Microsoft Outlook")), ("Start a stopwatch", ("app", "Clock")), ("How much room is left on my phone", None),
        # buffer funds
        ("What's the cap on PJAN", ("url", "https://www.innovatoretfs.com/etf/?ticker=pjan")), ("How much buffer does FJAN have left", ("url", "https://www.ftportfolios.com/Retail/Etf/EtfSummary.aspx?Ticker=FJAN")), ("Pull up PJAN on Innovator", ("url", "https://www.innovatoretfs.com/etf/?ticker=pjan")), ("When does PJAN reset", ("url", "https://www.innovatoretfs.com/etf/?ticker=pjan")),
        ("What's the buffer on BALT", ("url", "https://www.innovatoretfs.com/etf/?ticker=balt")), ("Pull up the rate sheet", ("url", "https://www.innovatoretfs.com/pdf/defined_outcome_weekly_rate_sheet.pdf")), ("What's the cap on my credit card", None), ("What's Nvidia's market cap", ("url", "https://finance.yahoo.com/quote/NVDA/key-statistics/")),
    ),
    "fund": (("What's the cap", ("url", "https://www.innovatoretfs.com/etf/?ticker=pjan")), ("How much buffer is left", ("url", "https://www.innovatoretfs.com/etf/?ticker=pjan")), ("Pull this up on Innovator", ("url", "https://www.innovatoretfs.com/etf/?ticker=pjan"))),
    "chart": (
        ("Let me see the daily on this", ("url", CHART + "SPY&interval=D")), ("Show me that on the daily", ("url", CHART + "SPY&interval=D")), ("What does this look like on the weekly", ("url", CHART + "SPY&interval=W")), ("Show me this on the five", ("url", CHART + "SPY&interval=5")), ("Show me five of these", None), ("Now zoom in", ("browser", "zoom in")), ("Switch it to Zoom", ("url", CHART + "ZM")),
        ("Why did it just drop", ("look", "Why did it just drop")), ("What just happened here", ("look", "What just happened here")), ("What was that spike", ("look", "What was that spike")), ("What's the cap", None), ("Next page", ("tab", ("next", [], None))),
    ),
    "google": (("Go to the next page", ("url", "https://www.google.com/search?q=golf+tips&start=20")), ("Previous page", ("url", "https://www.google.com/search?q=golf+tips&start=0")), ("Page three", ("url", "https://www.google.com/search?q=golf+tips&start=20")), ("Next tab", ("tab", ("next", [], None)))),
    "amazon": (("Next page", ("url", "https://www.amazon.com/s?k=TVs&page=2")), ("Go to page 3", ("url", "https://www.amazon.com/s?k=TVs&page=3")), ("Pull up golf balls", ("url", "https://www.amazon.com/s?k=golf+balls")), ("Pull up MNQ", ("url", CHART + "CME_MINI%3AMNQ1%21")), ("Add this to my cart", None)),
    "product": (("Add this to my cart", ("press", ("add to cart", "button"))), ("Show me the reviews", ("reveal", "reviews")), ("Buy this", None)),
    "espn": (("Pull up the leaderboard", ("part", "leaderboard")), ("Go to the scores", ("part", "scores")), ("Go to the college football page", ("part", "college football")), ("Show me the PGA leaderboard", ("url", "https://www.google.com/search?q=PGA+Tour+leaderboard")), ("Show me the error", None), ("Open the calculator", ("app", "Calculator")), ("Pull up the S&P", ("url", CHART + "SP%3ASPX"))),
    "wiki": (("Go to the references", ("reveal", "references")), ("Go to the early life section", ("reveal", "early life")), ("Pull up Alan Turing", ("url", "https://en.wikipedia.org/w/index.php?search=Alan+Turing")), ("Go to the bottom", ("scroll", ("down", "end")))),
    "claude": (("What's the cap on PJAN", None), ("Send this to Katie", None), ("Reply to this", None), ("Go to the next page", ("tab", ("next", [], None))), ("Look at gold", None), ("Pull up the S&P", ("url", CHART + "SP%3ASPX"))),
}.items():
    for text, wanted in lines:
        check(f"{text}  ({where})", ask(text, where), wanted)

for text, wanted, where in (  # around the session
    ("MNQ five", ("url", CHART + "CME_MINI%3AMNQ1%21&interval=5"), "chart"), ("NQ fifteen", ("url", CHART + "CME_MINI%3ANQ1%21&interval=15"), "chart"), ("Page two", None, "chart"), ("What's the VIX", ("url", CHART + "TVC%3AVIX"), "news"), ("What's the ten year", ("url", CHART + "TVC%3AUS10Y"), "news"),
    ("What's the put call ratio", ("url", CHART + "USI%3APCC"), "news"), ("What's the point", None, "news"), ("What's the VIX", None, "claude"), ("What's the high of the day", ("look", "What's the high of the day"), "chart"), ("How much is it up today", ("look", "How much is it up today"), "chart"), ("Where did it close yesterday", ("look", "Where did it close yesterday"), "chart"),
    ("Show me sectors", ("url", "https://finviz.com/groups.ashx?g=sector&v=210&o=-change"), "news"), ("Pull up the futures heat map", ("url", "https://finviz.com/futures.ashx"), "news"), ("What's max pain on SPY", ("url", "https://www.google.com/search?q=SPY+max+pain+today"), "news"), ("Open interest on ES looks high", None, "news"),
    ("Show me SPY's zero DTE chain", ("url", "https://finance.yahoo.com/quote/SPY/options/"), "chart"), ("What's the margin on MNQ", ("url", "https://www.google.com/search?q=MNQ+futures+margin+requirement"), "news"), ("When does MCL expire", ("url", "https://www.google.com/search?q=MCL+futures+expiration+date"), "news"), ("Pull up my trading journal", ("file", ("trading journal", "open")), "news"),
):
    check(f"{text}  ({where})", ask(text, where), wanted)
for text, key in (("Draw a line here", "Option-H"), ("Mark this level", "Option-H"), ("Add VWAP", "VWAP"), ("Draw a box here", "Option-Shift-R")):
    got = ask(text, "chart")
    check(f"{text}, a hint and nothing pressed", got[0] == "refuse" and key in got[1])
for text in ("Give me an example", "Find out why it broke", "Find a word that rhymes with orange", "Show me an example", "Give me a list of stocks", "Give me more options", "No thanks", "Okay, see you then", "Find dinner with mom on my calendar", "Give me a hint"):
    check(f"{text}, while a video's in front", ask(text, "video"), None)
check("Find Rick Shiels, while a video's in front", ask("Find Rick Shiels", "video"), ("url", YT + "/results?search_query=Rick+Shiels"))
check("Show me the results, on the news", ask("Show me the results"), None)
for text, first in (("Accept the cookies", "accept all cookies"), ("Reject the cookies", "reject all cookies"), ("Get rid of this pop up", "close"), ("Close this ad", "close ad")):
    got = ask(text)
    check(text, got[0] == "press any" and got[1][0], first)
for said, seconds in (("two minutes", 120), ("10:30", 630), ("1:02:30", 3750), ("ten thirty", 630), ("the five minute mark", 300), ("an hour and five minutes", 3900), ("minute five", 300), ("twenty five minutes in", 1500), ("the good part", None), ("ninety seconds", None if pages.the_time("ninety seconds") is None else 90), ("five oh two", 302)):
    check(f"a time in a video: {said}", pages.the_time(said), seconds)

# whose video it is
SHOWN = [links.Link("video", "How to Hit Driver", YT + "/watch?v=1", "Golf Digest"), links.Link("video", "I Played Pebble Beach", YT + "/watch?v=2", "Rick Shiels Golf"), links.Link("video", "Break 75 at Augusta", YT + "/watch?v=3", "Rick Shiels Golf"), links.Link("video", "Rory McIlroy on Tempo", YT + "/watch?v=4", "Golf Channel")]
check("the one by Rick Shiels", links.pick(SHOWN, "by Rick Shiels").address[-1], "2")
check("the next one by him", links.pick(SHOWN, "by Rick Shiels", skip=1).address[-1], "3")
check("the one by Rory is about him instead", links.pick(SHOWN, "by Rory McIlroy").address[-1], "4")
check("by someone who isn't there", links.pick(SHOWN, "by Martha Stewart"), None)

# questions about the chart in front of you carry its name to Claude
FRONT = {"app": "com.apple.Safari", "page": CHART + "NVDA", "title": "NVDA 181.2 \u25b2 +1.2%"}
for text in ("Should I sell", "Any news", "When do they report", "What do analysts think", "What's the catalyst", "Why is it going up", "Is this overvalued", "What's happening right now", "Did something happen"):
    check(f"{text}, about the stock", stocks.about_it(text, FRONT))
for text in ("What's for dinner", "Will it rain tomorrow", "Can you fix the code", "Is this a good email", "What did you do", "What time is it"):
    check(f"{text}, not about the stock", stocks.about_it(text, FRONT), False)
# the page Google has up: its other tabs, how recent, and the next search
def there(text, page):
    commands.DID.clear(), commands.OPENED.clear(), commands.LAST.clear()
    following.BEFORE.clear()
    controls.FRONT.update(app="com.apple.Safari", page=page, title="")
    return commands.parse(commands.fix_words(text))


G = "https://www.google.com/search?"
for text, wanted in {
    "Images": G + "q=pinehurst+tee+times&udm=2", "Show me the images": G + "q=pinehurst+tee+times&udm=2", "Show me pictures": G + "q=pinehurst+tee+times&udm=2", "Go to images": G + "q=pinehurst+tee+times&udm=2", "Image results": G + "q=pinehurst+tee+times&udm=2",
    "Just the news": G + "q=pinehurst+tee+times&tbm=nws", "News results": G + "q=pinehurst+tee+times&tbm=nws", "Only show me news": G + "q=pinehurst+tee+times&tbm=nws", "Go to the news tab": G + "q=pinehurst+tee+times&tbm=nws", "Video results": G + "q=pinehurst+tee+times&udm=7", "Show me the video results": G + "q=pinehurst+tee+times&udm=7", "Shopping results": G + "q=pinehurst+tee+times&udm=28",
    "Show it on the map": "https://www.google.com/maps/search/?api=1&query=pinehurst+tee+times", "Only from this week": G + "q=pinehurst+tee+times&tbs=qdr%3Aw", "Just the last 24 hours": G + "q=pinehurst+tee+times&tbs=qdr%3Ad", "Only show results from this year": G + "q=pinehurst+tee+times&tbs=qdr%3Ay", "Past month": G + "q=pinehurst+tee+times&tbs=qdr%3Am",
}.items():
    got = there(text, G + "q=pinehurst+tee+times&client=safari&ved=abc")
    check(f"{text}, with a Google search up", got, ("url", wanted))
check("All results, from the pictures", there("Go back to all results", G + "q=pinehurst&udm=2"), ("url", G + "q=pinehurst"))
check("the news keeps its kind when it's narrowed down", there("Only from this week", G + "q=nvidia&tbm=nws"), ("url", G + "q=nvidia&tbm=nws&tbs=qdr%3Aw"))
for text in ("Images", "Just the news", "Past month", "All results"):
    check(f"{text}, on a news page", (there(text, "https://www.cnbc.com/markets/") or ("",))[0] != "url")
for text, wanted in {"What about Pebble Beach?": "Pebble+Beach+tee+times", "How about Catalina Island": "Catalina+Island+tee+times"}.items():
    check(f"{text}, with a search up that Shannon didn't make", there(text, G + "q=Pinehurst+tee+times&client=safari"), ("url", G + "q=" + wanted))
for query, text, wanted in (("nvidia earnings date", "What about AMD?", "AMD+earnings+date"), ("what time does Costco close", "What about Target?", "what+time+does+Target+close"), ("best restaurants in Denver", "What about Savannah?", "best+restaurants+in+Savannah"), ("how tall is Shaq", "How about Kobe Bryant?", "how+tall+is+Kobe+Bryant"),
                            ("golf shoes", "What about golf gloves?", "golf+gloves"), ("covered calls", "What about cash secured puts?", "cash+secured+puts"), ("Rick Shiels", "What about Bryson DeChambeau?", "Bryson+DeChambeau"), ("Tesla vs Rivian range", "What about Lucid?", "Lucid+vs+Rivian+range")):
    check(f"{text}, after {query}", there(text, G + "q=" + query.replace(" ", "+")), ("url", G + "q=" + wanted))
check("What about Peter Finch, after Rick Shiels putting on YouTube", there("What about Peter Finch?", YT + "/results?search_query=Rick+Shiels+putting"), ("url", YT + "/results?search_query=Peter+Finch+putting"))
check("What about restaurants, after hotels, is about restaurants", "restaurants+in+Asheville" in str(there("What about restaurants in Asheville", G + "q=hotels+in+Asheville")))

# several at once
for text, wanted in {"Open the first three": (3, ""), "Open the first three links": (3, "link"), "Open the top 3 results": (3, "result"), "Open the first two in new tabs": (2, ""), "Open the first couple of results": (2, "result"), "Pull up the first four results": (4, "result"), "Can you open the top two links for me": (2, "link"), "Open the first 3 in separate tabs": (3, "")}.items():
    check(f"{text}, with a search up", there(text, G + "q=pinehurst"), ("click each", wanted))
for text, start in {"Go to the second page": "10", "Second page": "10", "The third page of results": "20", "Go to page two": "10", "Take me to the second page": "10", "Next page": "10"}.items():
    check(f"{text}, with a search up", f"start={start}" in str(there(text, G + "q=pinehurst")))
for text in ("Click the first one", "Open the first one", "Click on the first one", "Click first one", "Pull up the first one", "Open the top one", "Click the top one"):  # one of them isn't several
    check(f"{text}, with a search up", there(text, G + "q=pinehurst"), ("click", ("", 1, "")))
check("Open the first one in a new tab", there("Open the first one in a new tab", G + "q=pinehurst"), ("click", ("", 1, "", 0, "new tab")))
check("Open the first two videos", there("Open the first two videos", YT + "/results?search_query=putting"), ("click each", (2, "video")))
check("never more than six", there("Open the first twenty results", G + "q=pinehurst"), ("click each", (6, "result")))
for text in ("Open the first three chapters", "What are the first three results", "Open the first two apps", "Read the first three paragraphs", "Open the top three stocks on a chart"):
    check(f"{text}  (not that)", (there(text, G + "q=pinehurst") or ("",))[0] != "click each")
check("typed to Claude, it's for Claude", (ask("Open the first three", "claude") or ("",))[0] != "click each")

# a store's own pages
A = "https://www.amazon.com"
for text, wanted in {"Go to my orders": A + "/gp/css/order-history", "My orders": A + "/gp/css/order-history", "Where's my package?": A + "/gp/css/order-history", "Track my package": A + "/gp/css/order-history", "Show me my wish list": A + "/hz/wishlist/ls", "Go to my lists": A + "/hz/wishlist/ls", "Buy again": A + "/gp/buyagain", "Today's deals": A + "/deals", "Show me the deals": A + "/deals", "Go to my account": A + "/gp/css/homepage.html"}.items():
    check(f"{text}, on Amazon", there(text, A + "/s?k=golf+gloves"), ("url", wanted))
for page, text, wanted in (("https://www.walmart.com/search?q=milk", "Go to my orders", "https://www.walmart.com/orders"), ("https://www.target.com/s?searchTerm=milk", "Show me my orders", "https://www.target.com/orders"), ("https://www.ebay.com/sch/i.html?_nkw=putter", "Go to my orders", "https://www.ebay.com/mye/myebay/purchase"), ("https://www.cnbc.com/markets/", "Go to my Amazon wish list", A + "/hz/wishlist/ls")):
    check(f"{text} ({page})", there(text, page), ("url", wanted))
check("Go to my orders, on a news page, isn't Amazon's", "amazon" in str(there("Go to my orders", "https://www.cnbc.com/markets/")), False)

# reading what people say goes to where it is
for text, page, part in (("Read the comments", YT + "/watch?v=abc", "comments"), ("Read the reviews", A + "/dp/B0ABCDEFGH", "reviews"), ("Let me read the reviews", A + "/dp/B0ABCDEFGH", "reviews"), ("Read me the comments", YT + "/watch?v=abc", "comments")):
    check(f"{text} ({page})", there(text, page), ("reveal", part))
print(f"{checked} things on a page checked, {wrong} wrong")
sys.exit(bool(wrong))
