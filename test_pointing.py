"""Checks what "this" and "that" point at: highlighted words, the page you're on, the last search. Run: python3 test_pointing.py"""

import sys
import tempfile
import time
from pathlib import Path

import commands
import controls
import hud
import lessons
import mac
import pointing
import safari

lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"  # yours is left alone
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Calendar", "Google Chrome", "Spotify")}
GOOGLE, YT, AMAZON, CHART = "https://www.google.com/search?q=", "https://www.youtube.com/results?search_query=", "https://www.amazon.com/s?k=", "https://www.tradingview.com/chart/?symbol="
CLAUDE = "com.anthropic.claudefordesktop"
checked = wrong = 0


def check(what, got, wanted=True):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def ask(text, app="com.apple.Notes", page="", title=""):
    controls.FRONT.update(app=app, page=page, title=title)
    commands.DID.clear()
    commands.OPENED.clear()
    commands.LAST.clear()
    return commands.parse(commands.fix_words(text))


# what counts as pointing at something
for text in ("Look this up", "Look that up", "Look it up", "Google this", "Google that", "Google it", "Search this", "Search that", "Search this up", "Search for this word", "Look up this word", "Google this company",
             "Look up what I highlighted", "Google the highlighted text", "Google what I selected", "Search for the selected text", "Search it on Google", "Look this up online", "Look up this guy"):
    got = ask(text)
    check(f"{text}: looks it up", got and got[0] == "this one" and got[1][:2] == ("search", ""))
for text, site in (("Look this up on YouTube", "youtube"), ("Find this on Amazon", "amazon"), ("Buy this on Amazon", "amazon"), ("Play this on Spotify", "spotify"), ("Pull that up on Spotify", "spotify"), ("Watch this on Netflix", "netflix"),
                   ("Look it up on Wikipedia", "wikipedia"), ("Search for it on eBay", "ebay"), ("Check this on Reddit", "reddit"), ("Look up this company on LinkedIn", "linkedin"), ("Look up this song on Spotify", "spotify"), ("Pull this up on YouTube", "youtube")):
    for app in ("com.apple.Notes", CLAUDE):
        got = ask(text, app)
        check(f"{text}: on {site}", got and got[0] == "this one" and got[1][:2] == ("search", site))
for text in ("Pull up a chart of this", "Chart this", "Pull up the chart for this company", "Pull up this company's chart", "Show me the chart for that", "Look up this stock"):
    got = ask(text, "com.apple.Safari", "https://www.cnbc.com/a/story.html")
    check(f"{text}: its chart", got and got[0] == "this one" and got[1][0] == "chart")
for text in ("Define this", "What does this word mean", "Look this up in the dictionary", "What's the definition of this"):
    got = ask(text)
    check(f"{text}: what it means", got and got[0] == "this one" and got[1][0] == "define")
    check(f"{text}, said to Claude", ask(text, CLAUDE), None)
for text in ("Look that up", "Look it up", "Can you look this up", "Search for this word", "Search this up", "Look up this guy"):
    check(f"{text}, said to Claude", ask(text, CLAUDE), None)
for text in ("Find this", "Open this", "Get that", "Pull that up", "Look into this", "Look this over", "Research this", "Look at that", "Find that email", "Explain this", "Fix this", "Send this to Claude"):
    got = ask(text)
    check(f"{text}: something else", not got or got[0] != "this one")
check("what you said goes along, for Claude", ask("Look this up on YouTube")[1][2], "Look this up on YouTube")
got = ask("Look this up and click the first result")
check("as one of two steps", got and got[0] == "steps" and [kind for kind, _ in got[1]], ["this one", "click"])

for text, wanted in (("Look this up on Finviz", ("url", "https://finviz.com/quote.ashx?t=NVDA")), ("Pull this up on StockTwits", ("url", "https://stocktwits.com/symbol/NVDA"))):
    check(f"{text}, with a chart in front of you", ask(text, "com.apple.Safari", CHART + "NVDA", "NVDA 181.2"), wanted)

# what a page is about, without the site's name
for title, about in (("Nvidia shares rise as AI demand grows - CNBC", "Nvidia shares rise as AI demand grows"), ("(3) How to Hit a Draw - YouTube", "How to Hit a Draw"), ("Amazon.com: Titleist Pro V1 Golf Balls : Sports & Outdoors", "Titleist Pro V1 Golf Balls"),
                     ("Standard deviation - Wikipedia", "Standard deviation"), ("Husk | Denver, SC", "Husk"), ("The Great Gatsby", "The Great Gatsby")):
    check(f"called: {title}", pointing.called(title), about)
check("a shop's long description is cut short", len(pointing.called("Callaway Golf Men's Edge 10-Piece Golf Club Set, Right Handed, Steel Shafts, Regular Flex, With Stand Bag And Headcovers For Beginners And Up")) <= 90)

# the company in a headline
for words, symbol in (("Nvidia", "NVDA"), ("Nvidia shares rise as AI demand grows", "NVDA"), ("NVIDIA Corporation (NVDA) Stock Price", "NVDA"), ("Why Palantir's stock fell on Tuesday", "PLTR"), ("AAPL", "AAPL"), ("How to fix a slice", None), ("The best tacos in Denver", None)):
    got = pointing.company_in(words)
    check(f"the company in: {words}", got and got.split(":")[-1], symbol)

# doing it, on a pretend Mac
SAID, OPENED = [], []
hud.tell = pointing.tell = lambda text, *_: SAID.append(text)
safari.open_page = lambda page, new_tab=False: OPENED.append((page, new_tab)) or True
MAC = {"front": {}, "picked": "", "defined": []}
mac.front = lambda: dict(MAC["front"])
mac.selection = lambda: MAC["picked"]
mac.define = lambda word: MAC["defined"].append(word) or word != "zorbulate"


def at(name="Notes", app="com.apple.Notes", page="", title="", picked="", before=""):
    MAC.update(front={"name": name, "app": app, "page": page, "title": title, "pid": "1"}, picked=picked, defined=[])
    commands.OPENED.clear()
    commands.LAST.clear()
    if before:
        commands.OPENED.append((time.time() - 60, before))
    SAID.clear()
    OPENED.clear()


NEWS = {"name": "Safari", "app": "com.apple.Safari", "page": "https://www.cnbc.com/2026/12/23/nvidia.html", "title": "Nvidia shares rise as AI demand grows - CNBC"}
at(**NEWS, picked="contango")
check("the highlighted word", (pointing.do(("search", "", "Look this up")), OPENED), (True, [(GOOGLE + "contango", True)]))
check("the next thing you say can follow it", commands.OPENED[-1][1], GOOGLE + "contango")
at(**NEWS, picked="iron swing drills")
check("the highlighted words, on YouTube", (pointing.do(("search", "youtube", "Look this up on YouTube")), OPENED), (True, [(YT + "iron+swing+drills", True)]))
at(**NEWS)
check("nothing highlighted: what the page is called", (pointing.do(("search", "", "Google this")), OPENED), (True, [(GOOGLE + "Nvidia+shares+rise+as+AI+demand+grows", True)]))
check("but not when you said highlighted", pointing.do(("search", "", "Google what I highlighted")), False)
at("Safari", "com.apple.Safari", GOOGLE + "putters", "putters - Google Search")
check("a search you're looking at, on another site", (pointing.do(("search", "amazon", "Look that up on Amazon")), OPENED), (True, [(AMAZON + "putters", True)]))
at(before=GOOGLE + "putters")
check("the last search, from another app", (pointing.do(("search", "amazon", "Look that up on Amazon")), OPENED), (True, [(AMAZON + "putters", False)]))
at(before=GOOGLE + "putters")
check("\"this\" isn't the last search", pointing.do(("search", "", "Look this up")), False)
at()
commands.OPENED.append((time.time() - 3000, GOOGLE + "putters"))
check("nor is one from an hour ago", pointing.do(("search", "", "Look that up")), False)
at()
check("nothing to go by", (pointing.do(("search", "", "Look this up")), OPENED), (False, []))
at(**NEWS, picked="word " * 60)
check("a whole paragraph is for Claude", (pointing.do(("search", "", "Look this up")), OPENED), (False, []))
at("Claude", CLAUDE, before=GOOGLE + "putters")
check("in Claude, only what's highlighted", (pointing.do(("search", "", "Google that")), OPENED), (False, []))
at("Claude", CLAUDE, picked="Sharpe ratio")
check("in Claude, highlighted", (pointing.do(("search", "", "Google that")), OPENED), (True, [(GOOGLE + "Sharpe+ratio", True)]))
at("Safari", "com.apple.Safari", "https://client.schwab.com/app/accounts/summary", "Account 1234 | Charles Schwab", picked="1234-5678")
check("never from a brokerage page", (pointing.do(("search", "", "Google this")), OPENED), (False, []))
at("Safari", "com.apple.Safari", "https://www.espn.com/", "ESPN - Serving Sports Fans. Anytime. Anywhere.")
check("a site's front page isn't about anything", pointing.do(("search", "", "Look this up")), False)

at(**NEWS, picked="Palantir")
check("a chart of the company you highlighted", (pointing.do(("chart", "", "Pull up a chart of this")), OPENED), (True, [(CHART + "PLTR", False)]))
at(**NEWS)
check("a chart of the one the story is about", (pointing.do(("chart", "", "Pull up a chart of this")), OPENED), (True, [(CHART + "NVDA", False)]))
at("Safari", "com.apple.Safari", "https://finance.yahoo.com/quote/AAPL/", "Apple Inc. (AAPL) Stock Price - Yahoo Finance")
check("a chart from its Yahoo page", (pointing.do(("chart", "", "Chart this")), OPENED), (True, [(CHART + "AAPL", False)]))
at("Safari", "com.apple.Safari", CHART + "NVDA", "NVDA 181.2 \u25b2 +1.2%")
check("already on it", (pointing.do(("chart", "", "Pull up a chart of this")), OPENED, SAID), (True, [], ["That's the one you're on: NVDA."]))
at("Safari", "com.apple.Safari", CHART + "NVDA", "NVDA 181.2 \u25b2 +1.2%")
check("on YouTube, from a chart", (pointing.do(("search", "youtube", "Look this up on YouTube")), OPENED), (True, [(YT + "NVIDIA+stock", True)]))
import spotify

PLAYED = []
spotify.do = lambda what: PLAYED.append(what) or True
at("Safari", "com.apple.Safari", "https://www.youtube.com/watch?v=abc", "Alex Warren - Ordinary (Official Video) - YouTube")
check("play this on Spotify", (pointing.do(("search", "spotify", "Play this on Spotify")), len(PLAYED), PLAYED and PLAYED[0][0], "Ordinary" in str(PLAYED), OPENED), (True, 1, "play", True, []))
check("the song, not only who it's by", PLAYED[0][1], "Alex Warren - Ordinary")
at("Safari", "com.apple.Safari", "https://www.youtube.com/watch?v=abc", "Alex Warren - Ordinary (Official Video) - YouTube")
check("only looking it up there", (pointing.do(("search", "spotify", "Look up this song on Spotify")), len(PLAYED), "open.spotify.com/search/" in str(OPENED)), (True, 1, True))
at("Safari", "com.apple.Safari", "https://www.golfdigest.com/story/fix-a-slice", "How to Fix a Slice - Golf Digest")
check("no company there", (pointing.do(("chart", "", "Chart this")), OPENED), (False, []))

at(**NEWS, picked="contango.")
check("what a word means", (pointing.do(("define", "", "Define this")), MAC["defined"]), (True, ["contango"]))
at(**NEWS, picked="zorbulate")
check("not in the dictionary, so Claude gets it", pointing.do(("define", "", "Define this")), False)
at(**NEWS)
check("nothing highlighted to define", (pointing.do(("define", "", "What does this word mean")), MAC["defined"]), (False, []))
at(**NEWS, picked="cmegroup.com/markets")
check("a highlighted address", (pointing.do(("open", "", "Open that link")), OPENED), (True, [("https://cmegroup.com/markets", True)]))
at(**NEWS, picked="the full report")
check("words that aren't an address", (pointing.do(("open", "", "Open that link")), OPENED), (False, []))

# nothing to go by: what you said, and what you highlighted, go to Claude
for text in ("Look this up", "Look that up", "Google this", "Research this", "Look into this", "Chart this"):
    check(f"{text}: takes along what's highlighted", controls.about_this(text) or "that" in text)
print(f"{checked} things pointed at, {wrong} wrong")
sys.exit(bool(wrong))
