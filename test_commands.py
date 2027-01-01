"""Run with: python3 test_commands.py"""

import commands

commands.CAN_CLOSE = commands.CAN_SWITCH = True
CHART = "https://www.tradingview.com/chart/"
OPENS = {
    "Q2, pull up a dashboard of the S&P 500, or a chart of the S&P 500.": CHART + "?symbol=SP%3ASPX",
    "Now make the chart on TradingView MCL": CHART + "?symbol=NYMEX%3AMCL1%21",
    "Time. On TradingView, pull up a chart of MCL.": CHART + "?symbol=NYMEX%3AMCL1%21",
    "On TradingView, change the chart to MCL": CHART + "?symbol=NYMEX%3AMCL1%21",
    "On TradingView show me the hourly on M-C-L": CHART + "?symbol=NYMEX%3AMCL1%21&interval=60",
    "On YouTube, search for golf swing tips": "https://www.youtube.com/results?search_query=golf+swing+tips",
    "Pull up a chart of Ion in Q": CHART + "?symbol=IONQ",
    "Pull up a chart of iron queue": CHART + "?symbol=IONQ",
    "Now switch the stock to Nvidia.": CHART + "?symbol=NVDA",
    "Change the ticker to MCL": CHART + "?symbol=NYMEX%3AMCL1%21",
    "Switch the stock on TradingView to Nvidia": CHART + "?symbol=NVDA",
    "Swap out the stock for Tesla": CHART + "?symbol=TSLA",
    "Switch from MCL to Nvidia": CHART + "?symbol=NVDA",
    "Change Apple to Nvidia": CHART + "?symbol=NVDA",
    "Now make the charts MCL": CHART + "?symbol=NYMEX%3AMCL1%21",
    "Change the chart to a five minute chart of micro gold futures": CHART + "?symbol=COMEX_MINI%3AMGC1%21&interval=5",
    "Pull up micro crude oil futures chart": CHART + "?symbol=NYMEX%3AMCL1%21",
    "Pull up a chart of CL": CHART + "?symbol=NYMEX%3ACL1%21",
    "Pull-up TradingView of the S&P 500": CHART + "?symbol=SP%3ASPX",
    "Pull up a chart of the S&P500": CHART + "?symbol=SP%3ASPX",
    "Pull up a chart of the Russell2000": CHART + "?symbol=TVC%3ARUT",
    "Pullup a chart of Apple": CHART + "?symbol=AAPL",
    "Pulled up a chart of Apple.": CHART + "?symbol=AAPL",
    "Pull up. TradingView. S&P 500.": CHART + "?symbol=SP%3ASPX",
    "Pull up a chart of Apple, I mean Apple futures": CHART + "?symbol=AAPL",
    "Pull up a five minute chart of Nvidia": CHART + "?symbol=NVDA&interval=5",
    "Show me the 15-minute chart on S&P futures.": CHART + "?symbol=CME_MINI%3AES1%21&interval=15",
    "Can you pull up the four hour gold futures chart please?": CHART + "?symbol=COMEX%3AGC1%21&interval=240",
    "Open TradingView and go to micro Nasdaq": CHART + "?symbol=CME_MINI%3AMNQ1%21",
    "Pull up a graph of Tesla": CHART + "?symbol=TSLA",
    "Safari, trading view N-V-D-A": CHART + "?symbol=NVDA",
    "Now on Safari go on to training view and look at a chart of the S&P 500": CHART + "?symbol=SP%3ASPX",
    "Shannon, pull up pictures of dogs.": "https://www.google.com/search?q=pictures+of+dogs&udm=2",
    "Show me some pictures of dogs": "https://www.google.com/search?q=pictures+of+dogs&udm=2",
    "Pull up videos of golf swings": "https://www.youtube.com/results?search_query=golf+swings",
    "Pull up news about the Fed": "https://www.google.com/search?q=news+about+the+Fed&tbm=nws",
    "Hey Shannon, search the web for buffer ETFs": "https://www.google.com/search?q=buffer+ETFs",
    "Shannon, look up the Masters leaderboard": "https://www.google.com/search?q=the+Masters+leaderboard",
    "Shannon, pull up the Masters leaderboard": "https://www.google.com/search?q=the+Masters+leaderboard",
    "Shannon, open Notes": "Notes",
    "Shannon, pull up a five minute chart of Nvidia": CHART + "?symbol=NVDA&interval=5",
    "Safari, pictures of cats.": "https://www.google.com/search?q=pictures+of+cats&udm=2",
    "Uh, two. Open Yahoo Finance": "https://finance.yahoo.com",
    "Search YouTube for golf swing tips.": "https://www.youtube.com/results?search_query=golf+swing+tips",
    "Safari, Amazon stock price": "https://www.google.com/search?q=Amazon+stock+price",
    "Pull up directions to Pebble Beach": "https://www.google.com/maps/dir/?api=1&destination=Pebble+Beach",
    "Google how to fix a slice": "https://www.google.com/search?q=how+to+fix+a+slice",
    "Search the web for cats": "https://www.google.com/search?q=cats",
    "Pull up charts of Apple and Nvidia": [CHART + "?symbol=AAPL", CHART + "?symbol=NVDA"],
    **{said: [CHART + "?symbol=" + symbol for symbol in symbols.split()] for said, symbols in {  # every one of them is a chart, not the second one's website
        "Pull up a chart of Nvidia and Tesla.": "NVDA TSLA", "Pull up a chart of Walmart and Costco.": "WMT COST", "Pull up a chart of Nike and Adidas.": "NKE ADDYY", "Show me a chart of Apple, Amazon and Netflix.": "AAPL AMZN NFLX", "Pull up the chart for Nvidia and Google.": "NVDA GOOGL",
        "Pull up a chart of Nvidia and Microsoft.": "NVDA MSFT", "Pull up a chart of Nvidia and Bath and Body Works.": "NVDA BBWI", "Open a chart of Home Depot and Lowe's.": "HD LOW", "Pull up a chart of Coinbase and Robinhood.": "COIN HOOD", "Pull up a chart of Taco Bell and the maker of the iPhone.": "YUM AAPL",
        "Pull up a chart of Taco Bell, Chipotle, and the company that makes Ozempic.": "YUM CMG NVO", "Pull up a chart of the company that makes Jeeps and the company that owns Marlboro.": "STLA MO", "Pull up Nike and Adidas stock.": "NKE ADDYY", "Pull up the Nvidia and Tesla charts.": "NVDA TSLA",
    }.items()},
    # Real mishearings from speech tests
    "Fill up a chart of the Vayix.": CHART + "?symbol=TVC%3AVIX",
    "Pull up a chart of M D.": CHART + "?symbol=AMD",
    "Yo pull up a 5 minute chart of em yes": CHART + "?symbol=CME_MINI%3AMES1%21&interval=5",
    "Bullup trading view for crude oil.": CHART + "?symbol=TVC%3AUSOIL",
    "Hit me, a chart of Goldman Sachs.": CHART + "?symbol=GS",
    "Pull up a charter so far.": CHART + "?symbol=SOFI",
    "Pull up a chart of VAS and P500.": CHART + "?symbol=SP%3ASPX",
    "and you pull up a picture of a Ferrari.": "https://www.google.com/search?q=picture+of+a+Ferrari&udm=2",
    "On Trading View pull up Spotify": CHART + "?symbol=SPOT",
    "Pull up a chart.": CHART,
    "Open Safari and go to YouTube and search for MrBeast": "https://www.youtube.com/results?search_query=MrBeast",
    "On Safari, go to YouTube, then MrBeast": "https://www.youtube.com/results?search_query=MrBeast",
    "Close the two YouTube tabs": ("youtube.com", 2, "youtube"),
    "Shannon, close both of the YouTube tabs please.": ("youtube.com", 2, "youtube"),
    "Close all my TradingView tabs": ("tradingview.com", 0, "tradingview"),
    "Close the YouTube tab": ("youtube.com", 1, "youtube"),
    "Shannon, close the tab in Safari on Mr. Bee's profile picture.": ("MrBeast", 1, "MrBeast"),
    "Close the tab with MrBeast": ("MrBeast", 1, "MrBeast"),
    "Close the MrBeast tab": ("MrBeast", 1, "MrBeast"),
    "Close both tabs about golf": ("golf", 2, "golf"),
    "Close the tab with YouTube on it": ("youtube.com", 1, "youtube"),
    "Close this tab": ("", 1, "current"),
    "Close the YouTube tabs": ("youtube.com", 0, "youtube"),
    "Close the YouTube tab we had open": ("youtube.com", 1, "youtube"),
    "In the TradingView tab, search for Nvidia": CHART + "?symbol=NVDA",
    "Pull up a chart of Apple in a new tab": [CHART + "?symbol=AAPL"],
    "In that tab search for golf balls": "https://www.google.com/search?q=golf+balls",
    "Pull up pictures of dogs in the same tab": "https://www.google.com/search?q=pictures+of+dogs&udm=2",
    "Close the Nvidia tab": ("Nvidia", 1, "Nvidia"),
    "Now Shannon, close that tab you just opened.": ("", 1, "current"),
    "Close the tab that you just pulled up": ("", 1, "current"),
    "Close out of that tab": ("", 1, "current"),
    "Can you close the last tab you opened please": ("", 1, "current"),
    "Close the one you just opened": ("", 1, "current"),
    "Close the tab I'm on": ("", 1, "current"),
    "Close the YouTube tab you just opened": ("youtube.com", 1, "youtube"),
    "YouTube, search for learning tunes, cartoons, the tab that we had open": "https://www.youtube.com/results?search_query=Looney+Tunes+cartoons",
    "Search YouTube for Looney Tunes in the tab we had open": "https://www.youtube.com/results?search_query=Looney+Tunes",
    "In the tab that we already have open, search YouTube for golf": "https://www.youtube.com/results?search_query=golf",
    "In the YouTube tab in Safari, search for Looney Tunes cartoons.": "https://www.youtube.com/results?search_query=Looney+Tunes+cartoons",
    "On the YouTube tab that we have open, look up Looney Toons": "https://www.youtube.com/results?search_query=Looney+Tunes",
    "In the TradingView tab in Safari, search for Nvidia": CHART + "?symbol=NVDA",
    "Go back to the YouTube tab": ("find", ["youtube.com"], "https://www.youtube.com"),
    "Shannon, switch back to YouTube.": ("find", ["youtube.com"], "https://www.youtube.com"),
    "Switch to the TradingView tab": ("find", ["tradingview.com/chart"], CHART),
    "Now go back to the first tab of IonQ": ("find:1", ["IONQ", "symbol=IONQ", "IonQ"], CHART + "?symbol=IONQ"),
    "Go back to the first Ion in Q tab": ("find:1", ["IONQ", "symbol=IONQ", "IonQ"], CHART + "?symbol=IONQ"),
    "Go back to the IonQ chart": ("find", ["IONQ", "symbol=IONQ", "IonQ"], CHART + "?symbol=IONQ"),
    "Go to the second YouTube tab": ("find:2", ["youtube.com"], "https://www.youtube.com"),
    "Go to the other YouTube tab": ("find", ["youtube.com"], "https://www.youtube.com"),
    "Go to the first tab in Safari": ("1", [], None),
    "It should be the free NASA Series 65 Practice Test, 50 Questions tab next to the IonQ... tab?": (
        "find", ["free NASA Series 65 Practice Test, 50 Questions", "free+NASA+Series+65+Practice+Test%2C+50+Questions"], None),
    "No, the YouTube tab": ("find", ["youtube.com"], "https://www.youtube.com"),
    "I meant the TradingView tab": ("find", ["tradingview.com/chart"], CHART),
    "Go to the tab next to the IonQ tab": ("beside:right", ["IONQ", "symbol=IONQ", "IonQ"], None),
    "Switch to the tab to the left of YouTube": ("beside:left", ["youtube.com"], None),
    "The YouTube tab": ("find", ["youtube.com"], "https://www.youtube.com"),
    "Go back to the chart": ("find", ["tradingview.com/chart"], CHART),
    "Go to the MrBeast tab": ("find", ["MrBeast"], None),
    "Now go to the next tab": ("next", [], None), "Previous tab": ("previous", [], None), "Next tab.": ("next", [], None), "Okay, next tab please": ("next", [], None), "Go back": ("back", [], None),
    "Switch back to the other tab": ("back", [], None), "Go to the third tab": ("3", [], None), "Go to tab two": ("2", [], None),
    "What tabs do I have open?": ("list", [], None),
    "What tabs do I have open in Safari?": ("list", [], None),
    "Switch back to Nvidia tab": ("find", ["NVDA", "symbol=NVDA", "Nvidia"], CHART + "?symbol=NVDA"),
    "Open a new tab": "",
    "In the YouTube tab, search for MrBeast.": "https://www.youtube.com/results?search_query=MrBeast",
    "Go to the YouTube tab and search MrBeast": "https://www.youtube.com/results?search_query=MrBeast",
    "On YouTube look up MrBeast": "https://www.youtube.com/results?search_query=MrBeast",
    "Go to YouTube. Go to MrBeast.": "https://www.youtube.com/results?search_query=MrBeast",
    "Go to the Apple Store and search for MacBooks": "https://www.apple.com/us/search/MacBooks",
    "Go to Apple's website and look up AirPods": "https://www.apple.com/us/search/AirPods",
    "Search the Apple Store for MacBooks": "https://www.apple.com/us/search/MacBooks",
    "Wall and Amazon search for TVs": "https://www.amazon.com/s?k=TVs",
    "While on Amazon, search for TVs": "https://www.amazon.com/s?k=TVs",
    "While we're on Amazon look up TVs": "https://www.amazon.com/s?k=TVs",
    "Wool on Amazon search for TVs": "https://www.amazon.com/s?k=TVs",
    # Shopping
    "Go to Amazon and order more golf balls": "https://www.amazon.com/s?k=golf+balls",
    "Go to Reverb and search for guitars": "https://reverb.com/marketplace?query=guitars",
    "Buy paper towels": "https://www.google.com/search?q=paper+towels&udm=28",
    "Does Publix have chicken wings?": "https://www.google.com/search?q=site%3Apublix.com+chicken+wings",
    "Toss some eggs in my buggy": "https://www.google.com/search?q=eggs&udm=28",
    "Look for bread at Aldi": "https://www.google.com/search?q=site%3Aaldi.us+bread",
    "Order a pizza from Domino's": "https://www.dominos.com",
    "Search O'Reilly's for motor oil": "https://www.oreillyauto.com/search?q=motor+oil",
    "Order from Panda Express": "https://www.pandaexpress.com",
    "Search Walbrines for cold medicine": "https://www.walgreens.com/search/results.jsp?Ntt=cold+medicine",
    "By paper towels": "https://www.google.com/search?q=paper+towels&udm=28",
    "I'm in the mood for Thai food": "https://www.google.com/maps/search/?api=1&query=Thai+food+near+me",
    "What time does Costco close?": "https://www.google.com/maps/search/?api=1&query=costco+near+me",
    "Go into store on apple.com": "https://www.apple.com/store",
    "Go to the store page on Apple's website": "https://www.apple.com/store",
    "Go to MacBooks on apple.com": "https://www.apple.com/us/search/MacBooks",
    "Go to apple.com and search for MacBooks": "https://www.apple.com/us/search/MacBooks",
    "Go to careers on delta.com": "https://www.google.com/search?q=delta+careers",
    "Go to the Apple Store": "https://www.apple.com/store",
    "Go to Sweetwater and search for guitars": "https://www.sweetwater.com/store/search.php?s=guitars",
    "Go to Golf Galaxy and find putters": "https://www.google.com/search?q=site%3Agolfgalaxy.com+putters",
    "Pull up a chart of Apple in TradingView": CHART + "?symbol=AAPL",
    "Go to YouTube and go to MrBeast": "https://www.youtube.com/results?search_query=MrBeast",
    "Go to YouTube and check out Mr. Beast's channel": "https://www.youtube.com/results?search_query=MrBeast",
    "Open YouTube, then play lofi music": "https://www.youtube.com/results?search_query=lofi+music",
    "Go to MrBeast on YouTube": "https://www.youtube.com/results?search_query=MrBeast",
    "Pull up MrBeast's YouTube channel": "https://www.youtube.com/results?search_query=MrBeast",
    "Watch MrBeast": "https://www.youtube.com/results?search_query=MrBeast",
    "Go on Amazon and find me golf balls": "https://www.amazon.com/s?k=golf+balls",
    "Go to ESPN and pull up the Falcons schedule": "https://www.google.com/search?q=espn+the+Falcons+schedule",
    "Go to Safari, go to YouTube, and go to MrBeast": "https://www.youtube.com/results?search_query=MrBeast",
    "Go to TradingView and pull up MCL": CHART + "?symbol=NYMEX%3AMCL1%21",
    "Go to TradingView and go to Nvidia": CHART + "?symbol=NVDA",
    "Go to Google and look up buffer ETFs": "https://www.google.com/search?q=buffer+ETFs",
    "Pull up US Open tee times": "https://www.google.com/search?q=US+Open+tee+times",
    "Pull up for me a video of golf swings": "https://www.youtube.com/results?search_query=golf+swings",
    "Pull up golf courses in Denver": "https://www.google.com/search?q=golf+courses+in+Denver",
    "Pull up a video of Tiger Woods": "https://www.youtube.com/results?search_query=Tiger+Woods",
    "Pull up how to make sourdough": "https://www.google.com/search?q=how+to+make+sourdough",
    "Launch thinker swim": "thinkorswim",
    "Open Notes": "Notes",
    "Open up my downloads folder.": "Downloads",
    "Open Safari.": "",
}
FOR_CLAUDE = [
    "What's on my calendar tomorrow?", "Open Notes and start a trade journal entry for today.", "Show me my calendar",
    "Pull up a chart of Nvidia and tell me what you think", "Google is up today, why?", "Claude, open YouTube",
    "Reorganize my desktop.", "Safari's search is broken", 
    "Open positions are down today", "Look at my trading dashboard",
    "Pull up my sales dashboard", "Show me a chart of my P&L", "Show me a chart of Apple revenue by year",
    "Look at the chart I sent you", "Open interest on ES looks high",
    "Build a dashboard of the S&P 500", "Log 20 pull-ups for today", "Put out a post about Shannon",
    "Call up Keith tomorrow", "Pull up my last email from Keith", "Follow-up with Kyle about the launch", "Yes, open Notes",
    # Never trades, and never mistaken for shopping
    "Buy 100 shares of Nvidia", "Buy Nvidia", "Sell my Apple shares", "Buy one contract of MES", "Buy the dip", "Buy calls on Tesla", "Short the S&P", "Go long gold", "Place a buy order for MCL",
    "Buy two micros", "Shop talk aside, what do you think", "Get rid of the bag", "Order the list by price", "I want the table to be wider", "I need you to change the button", "I bought it at Walmart yesterday", "I want a new table", "Pick up where we left off",
    "Find a better way to say that", "I need a grocery list for the week",
    "Fix the Amazon search for me", "Why did the Amazon search open twice?", "Does YouTube search work now?", "While you're at it, look for typos",
    "When I'm on Amazon, Shannon should search there",
    "Open the README and look for typos", "Go to the memo and search for the fee section", "Go to my downloads and look for the statement",
    "It should be faster", "I want the tabs to be blue", "It should be in one tab, not two", "The tab closed by itself", "The wrong tab", "That's not the right tab", "The tab next to it keeps reloading", "The chart next to the table is wrong",
    "Go back to what we were talking about", "Go back and fix the README", "Back to the memo", "Switch back to the old version",
    "Go back to the first idea", "What's in the next section?", "Take me back to my notes",
    "What's in the tab that we had open?", "Use the one you pulled up to write the summary",
    "Shannon, in-claud chat type that we need to also have the variability of text speech", "In the cloud chat, look up what we said",
   
    "In Claude's chat, open a discussion about tabs", "In the Claude chat, search for what we said about tabs",
   
    "Switch the meeting to Tuesday", "Change the stock photo to a golf course", "Change the font from Arial to Georgia",
    "Move the call from Tuesday to Friday", "Switch my position from Apple to Nvidia", "Put the stock table in the memo",
   
    "Close all my tabs", "Close all tabs", "Close that position", "Close the gap you just mentioned", "Close out the memo you just wrote", "Close the deal with Kyle", "Close my position in Nvidia", "Close the two trades", "Click on this profile picture",
   
    "Go to YouTube and find a golf video and summarize it", "Go to Reddit and find out what people think of Shannon",
    "Go to LinkedIn and write a post about the housing market", "Yes, go to YouTube and find MrBeast and tell me his newest video",
    "Claude, go to YouTube and search for MrBeast", "In the Reddit post, find the part about fees", "Go to GitHub and create a new repo for the options dashboard",
    "Open Gmail and find my email from Keith", "Watch out for the Fed today", "Play devil's advocate on this trade",
   
    "I want you to think about how people pull up a chart", "When you pull up a chart, make it bigger",
    "Pull up the client list", "Pull up my email from Keith", "Pull up the memo you wrote", "You pulled up the wrong chart",
    "Why did you pull up Safari?", "Stop pulling up charts", "The chart of Nvidia looks wrong", "Email Keith the chart of Nvidia",
    "Can you add a chart of Nvidia to the newsletter?", "Make a chart of Nvidia for the memo",
   
    "Make it gold", "On TradingView, how do I add an indicator to MCL?", "On Tuesday, open Notes for me later",
    "Make the chart bigger", "Make a chart of Blue Heron revenue", "Switch to the daily", "Do it",
    "Change the charts in the memo to blue", "Do that for me", "Make the charts in the app load faster",
    "Shannon, what's on my calendar tomorrow?", "Shannon, pull up my last email from Keith",
    "Shannon, look up buffer ETFs and compare them", "Show me photos from my trip", "Pull up the client list",
    "Shannon is working well", "Shannon, open the README and tell me what's outdated", "Show me how to hedge this",
    "Summarize the news about the Fed", "Write articles about gamma", "Look for a way to fix it", "Look for bugs in the code", "Search is broken on the site", "Click through rate is low", "Add a pause button to the video player", "How did Tesla do today", "I like the hourly better for entries",
    "One minute please", "Remind me how gamma works", "The daily grind", "Apple's five year plan", "What's the difference between daily and weekly options", "How do I get to the next level", "How far is the moon", "Shannon, I want to add a new feature", "Shannon, quiz me on the Series 65",
    "In Q2, revenue was up. Show me why",
]


def answer(text):
    commands.LAST.clear()
    commands.OPENED.clear()
    return commands.parse(commands.fix_words(text))


failed = [(t, answer(t)) for t, want in OPENS.items() if (answer(t) or ("", None))[1] != want]
failed += [(t, answer(t)) for t in FOR_CLAUDE if answer(t) is not None]
commands.OPENED.clear()
for text, want in [
    ("Pull up a chart of Apple", "url"), ("In that tab, search for Nvidia", ("url", CHART + "?symbol=NVDA")),
    ("Now Ion in Q", ("url", CHART + "?symbol=IONQ")), ("Now, Rigetty.", ("url", CHART + "?symbol=RGTI")),
    ("Palantir", ("url", CHART + "?symbol=PLTR")), ("Now what do you think?", None), ("Thanks", None), ("Now save it", None), ("Now right", None), ("Now zoom", None), ("Now yes", None),
    ("Now search for Tesla", ("url", CHART + "?symbol=TSLA")), ("Pull up MCL in the same tab", ("url", CHART + "?symbol=NYMEX%3AMCL1%21")),
    ("Type in Netflix", ("url", CHART + "?symbol=NFLX")), ("Pull up Amazon", ("url", CHART + "?symbol=AMZN")),
    ("Pull up golf courses", ("url", "https://www.google.com/search?q=golf+courses")),
    ("Search for Nvidia", ("url", "https://www.google.com/search?q=Nvidia")), ("Close this tab", "close"),
    ("Go to YouTube and go to MrBeast", "url"), ("Now Tiger Woods", ("url", "https://www.youtube.com/results?search_query=Tiger+Woods")),
    ("Now search for Rory McIlroy", ("url", "https://www.youtube.com/results?search_query=Rory+McIlroy")),
    ("Now go to Mark Rober", ("url", "https://www.youtube.com/results?search_query=Mark+Rober")),
    ("In that tab, look up golf tips", ("url", "https://www.youtube.com/results?search_query=golf+tips")),
    ("Now fix the bug", None), ("Now open the first one", None), ("Now what's on my calendar?", None),
    ("Now pull up a chart of Apple", ("url", CHART + "?symbol=AAPL")), ("Now the weekly", ("url", CHART + "?symbol=AAPL&interval=W")),
    ("Pull up pictures of cats", "url"), ("Now golden retrievers", ("url", "https://www.google.com/search?q=golden+retrievers&udm=2")),
    ("Go on Amazon and find me golf balls", "url"), ("Now putters", ("url", "https://www.amazon.com/s?k=putters")),
    ("Now go to Reddit", ("url", "https://www.reddit.com")), ("Now search buffer ETFs", ("url", "https://www.reddit.com/search/?q=buffer+ETFs")),
    ("Go to YouTube and go to MrBeast", "url"), ("Close it", "close"), ("Close that", "close"),
    ("Pull up pictures of dogs", "url"), ("Open Yahoo Finance", "url"), ("Close the dogs tab", ("close", ("pictures+of+dogs", 1, "dogs"))),
    ("Close the Nvidia tab", "close"),
]:
    got = commands.parse(commands.fix_words(text))
    if got != want and (got or [None])[0] != want:
        failed.append((text, got))
commands.LAST.clear()
for text, want in [("Go to the Apple Store and search for MacBooks", "MacBooks"), ("Now search for AirPods", "AirPods"), ("Now iPhones", "iPhones")]:
    got = commands.parse(commands.fix_words(text))
    if got != ("url", "https://www.apple.com/us/search/" + want):
        failed.append((text, got))
commands.LAST.clear()
for text, want in [  # a conversation: each one builds on the last
    ("Pull up a five minute chart of ES", "CME_MINI%3AES1%21&interval=5"), ("Now make the charts MCL", "NYMEX%3AMCL1%21&interval=5"),
    ("Switch it to the hourly", "NYMEX%3AMCL1%21&interval=60"), ("Now do Nvidia", "NVDA&interval=60"),
    ("Make it the daily", "NVDA&interval=D"), ("Same thing but for Apple", "AAPL&interval=D"), ("Switch to 15 minutes", "AAPL&interval=15"),
    ("Switch the stock to Nvidia instead", "NVDA&interval=15"), ("Change the time frame to five minutes", "NVDA&interval=5"),
    ("Switch from Nvidia to Apple", "AAPL&interval=5"), ("Switch to 15 minutes", "AAPL&interval=15"),
    ("Open Notes", None), ("Now switch it to gold.", "TVC%3AGOLD&interval=15"),
]:
    got = commands.parse(commands.fix_words(text))
    if want and got != ("url", f"{CHART}?symbol={want}"):
        failed.append((text, got))
for name, symbol in commands.SYMBOLS.items():
    want = commands.urlencode({"symbol": symbol, **({"interval": "D"} if symbol.startswith(("FRED:", "ECONOMICS:")) else {})})
    got = answer(f"pull up a chart of {name}")
    if not got or not got[1].endswith("?" + want):
        failed.append((name, got))
for text in ("the S&P 500", "What do you think about the S&P 500?", "AT&T earnings"):  # fixing words twice changes nothing
    if commands.fix_words(text) != text:
        failed.append((text, commands.fix_words(text)))

# Several steps in one sentence, with the Mac controls on.
YT, FIRST = "https://www.youtube.com/results?search_query=", ("click", ("", 1, ""))
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Spotify", "Safari", "Notes", "Claude", "Messages")}
STEPS = {
    "Go to YouTube and search for MrBeast and play the first video": [("url", YT + "MrBeast"), ("click", ("", 1, "video"))],
    "Go to YouTube then search for golf tips then play the first one": [("url", YT + "golf+tips"), FIRST],
    "Search YouTube for piano music, play the first one, and turn it down": [("url", YT + "piano+music"), FIRST, ("volume", ("by", -15))],
    "Search YouTube for MrBeast and play it": [("url", YT + "MrBeast"), FIRST],
    "Search YouTube for Alex Warren Ordinary and play it full screen": [("url", YT + "Alex+Warren+Ordinary"), FIRST, ("video", ("full screen", True))],
    "Go to Amazon, search for golf balls, and click the second one": [("url", "https://www.amazon.com/s?k=golf+balls"), ("click", ("", 2, ""))],
    "Turn it up and play the next song": [("volume", ("by", 15)), ("media", "next")],
    "Mute it, scroll down, and click the second article": [("volume", ("mute", True)), ("scroll", ("down", 1)), ("click", ("", 2, "result"))],
    "Close this tab and open Notes": [("close", ("", 1, "current")), ("app", "Notes")],
    "Open Spotify and Notes": [("app", "Spotify"), ("app", "Notes")],
    "Go to YouTube and go to Amazon": [("url", "https://www.youtube.com"), ("url", "https://www.amazon.com")],
    "Open TradingView, Gmail and Notes": [("url", CHART), ("url", "https://mail.google.com"), ("app", "Notes")],
    "Search Amazon for TVs and search Target for TVs": [("url", "https://www.amazon.com/s?k=TVs"), ("url", "https://www.target.com/s?searchTerm=TVs")],
    "Pull up pictures of dogs and pictures of cats": ("urls", ["https://www.google.com/search?q=pictures+of+dogs&udm=2", "https://www.google.com/search?q=pictures+of+cats&udm=2"]),
    "Find golf videos on YouTube and golf shoes on Amazon": [("url", YT + "golf+videos"), ("url", "https://www.amazon.com/s?k=golf+shoes")],
    "Find a hat and gloves at Target": ("url", "https://www.target.com/s?searchTerm=hat+and+gloves"),
    "Go to Barnes and Noble": ("url", "https://www.barnesandnoble.com"),
    "Open TradingView and ask Claude what's moving in tech and energy": [("url", CHART), ("claude", "What's moving in tech and energy")],
    "Pull up a chart of Nvidia and ask Claude if it looks bullish": [("url", CHART + "?symbol=NVDA"), ("ask about", "Tell me if it looks bullish")],
    "Pull up the 5 minute MNQ chart and tell me if you see a double top": [("url", CHART + "?symbol=CME_MINI%3AMNQ1%21&interval=5"), ("ask about", "Tell me if you see a double top")],
    "Click the first article and ask Claude to summarize it": [("click", ("", 1, "result")), ("ask about", "Summarize it")],
    "Open the first link in a new tab": ("click", ("", 1, "link", 0, "new tab")),
    "I'm in the mood for pizza. How about pizza?": None,
    "Zoom out and give me the big picture": None,
    "Pull up a chart of Nvidia then go to YouTube": [("url", CHART + "?symbol=NVDA"), ("url", "https://www.youtube.com")],
    "Scroll down and read me the headlines": [("scroll", ("down", 1)), ("read", "results")],
    "Type hello and press enter": [("type", "hello"), ("key", "enter")],
    "Set a timer for 5 minutes and play some jazz on YouTube": [("timer", (300, "")), ("url", YT + "some+jazz")],
    "In a new tab, search YouTube for golf and play the first one": [("urls", [YT + "golf"]), FIRST],
    "Turn it down and skip the ad": [("volume", ("by", -15)), ("press", ("skip", "ad"))],
    # one thing, however it's joined up
    "Go to Target and look for lamps": ("url", "https://www.target.com/s?searchTerm=lamps"),
    "Go to YouTube, then go to MrBeast": ("url", YT + "MrBeast"),
    "Go to YouTube and click on MrBeast": ("url", YT + "MrBeast"),
    "Go to YouTube and type in MrBeast": ("url", YT + "MrBeast"),
    "Open Safari and go to YouTube": ("url", "https://www.youtube.com"),
    "Find salt and pepper shakers at Target": ("url", "https://www.target.com/s?searchTerm=salt+and+pepper+shakers"),
    "Pull up Nvidia and make it the hourly": ("url", CHART + "?symbol=NVDA&interval=60"),
    "Go to Walmart and add milk and eggs to my cart": ("url", "https://www.walmart.com/search?q=milk+and+eggs"),
    "Pull up charts of Apple and Tesla": ("urls", [CHART + "?symbol=AAPL", CHART + "?symbol=TSLA"]),
    "Open Notes and type buy milk and eggs": ("note", "buy milk and eggs"),
    "Take a note that I need eggs and milk": ("note", "I need eggs and milk"),
    "Click on the first video and play it": ("click", ("", 1, "video")),
    "Open a new tab and go to ESPN": ("urls", ["https://www.espn.com"]),
    "Find towels at Target, new tab": ("urls", ["https://www.target.com/s?searchTerm=towels"]),
    # Claude has to do part of it, so Claude gets all of it
    "Pull up Nvidia and tell me what you think": ("steps", [("url", CHART + "?symbol=NVDA"), ("ask about", "Tell me what you think")]),
    "Pull up the memo and summarize it": None,
    "Search the web for Fed minutes and tell me what changed": None,
    "Compare Apple and Nvidia": None,
    "Explain gamma and then vega": None,
    "Lock my screen and turn off the lights": None,
}
for text, want in STEPS.items():
    commands.DID.clear()
    got = answer(text)
    if got != (("steps", want) if isinstance(want, list) else want):
        failed.append((text, got))
for talk in (  # what you say next depends on what just happened
    (("Search YouTube for MrBeast", "url"), ("Click the first video", ("click", ("", 1, "video"))), ("No, the second one", ("steps", [("tab", ("back", [], None)), ("click", ("", 2, "video"))])), ("Not that one", ("steps", [("tab", ("back", [], None)), ("click", ("", 3, "video"))]))),
    (("Search YouTube for Alex Warren", "url"), ("Click on Ordinary", ("click", ("Ordinary", 0, ""))), ("Wrong one", ("steps", [("tab", ("back", [], None)), ("click", ("Ordinary", 0, "", 1))]))),
    (("Scroll down", ("scroll", ("down", 1))), ("More", ("scroll", ("down", 1))), ("Too far", ("scroll", ("up", 0.4)))),
    (("Turn it up", ("volume", ("by", 15))), ("Again", ("volume", ("by", 15))), ("Too much", ("volume", ("by", -7)))),
    (("Click on the first video", "click"), ("No thanks", None)), (("Go to YouTube", "url"), ("No, the second one", None)),
    (("Search YouTube for Alex Warden", "url"), ("No, I meant Alex Warren", ("url", YT + "Alex+Warren")), ("Not that, Ed Sheeran", ("url", YT + "Ed+Sheeran")), ("No thanks", None), ("No, that's fine", None)),
    (("Pull up a chart of Apple", "url"), ("No, I meant Tesla", ("url", CHART + "?symbol=TSLA")), ("I said the hourly", ("url", CHART + "?symbol=TSLA&interval=60")), ("No, Nvidia", ("url", CHART + "?symbol=NVDA&interval=60"))),
    (("Go to Target and look for lamps", "url"), ("I meant Walmart", ("url", "https://www.walmart.com/search?q=lamps")), ("No, desk lamps", ("url", "https://www.walmart.com/search?q=desk+lamps")), ("I said go to Amazon", ("url", "https://www.amazon.com")), ("I meant what I said", None)),
    (("Open Notes", "app"), ("No, I meant Calendar", ("app", "Calendar"))),
    (("Pull up a chart of Apple", "url"), ("Now type in Nvidia", ("url", CHART + "?symbol=NVDA"))), (("Go to YouTube", "url"), ("Now type in Tiger Woods", ("url", YT + "Tiger+Woods"))),
):
    commands.LAST.clear()
    commands.OPENED.clear()
    commands.DID.clear()
    for text, want in talk:
        got = commands.parse(commands.fix_words(text))
        if got != want and (got or [None])[0] != want:
            failed.append((text, got))
LAYOUT = "https://www.tradingview.com/chart/AbCd1234/"
LOOKING_AT = {  # pages you got to by yourself: what you say there and what it does
    LAYOUT + "?symbol=NASDAQ%3ANVDA&interval=60": {
        "Switch to the daily": ("url", CHART + "?symbol=NASDAQ%3ANVDA&interval=D"), "Now Tesla": ("url", CHART + "?symbol=TSLA&interval=60"), "Pull up Apple": ("url", CHART + "?symbol=AAPL&interval=60"), "15 minute": ("url", CHART + "?symbol=NASDAQ%3ANVDA&interval=15"),
        "Switch over to the daily and zoom out": ("steps", [("url", CHART + "?symbol=NASDAQ%3ANVDA&interval=D"), ("browser", "zoom out")]), "Pull up pictures of dogs": ("url", "https://www.google.com/search?q=pictures+of+dogs&udm=2"), "What do you think?": ("look", "What do you think"),
    },
    LAYOUT: {"Switch to the daily": ("url", CHART + "?interval=D"), "Nvidia": ("url", CHART + "?symbol=NVDA")},
    YT + "mrbeast": {"Search for golf tips": ("url", YT + "golf+tips"), "Now Tiger Woods": ("url", YT + "Tiger+Woods"), "Search the web for golf tips": ("url", "https://www.google.com/search?q=golf+tips"), "Go to Amazon": ("url", "https://www.amazon.com")},
    "https://www.youtube.com/watch?v=abc": {"Search for Tiger Woods": ("url", YT + "Tiger+Woods"), "Close YouTube": ("close", ("", 1, "current"))},
    "https://www.amazon.com/s?k=golf+gloves": {"In black": ("url", "https://www.amazon.com/s?k=black+golf+gloves"), "What about Walmart?": ("url", "https://www.walmart.com/search?q=golf+gloves"), "Search for golf balls": ("url", "https://www.amazon.com/s?k=golf+balls")},
    "https://www.example.com/news": {
        "Close YouTube": ("close", ("youtube.com", 1, "youtube")), "Get out of ESPN": ("close", ("espn.com", 1, "espn")), "Go to my charts": ("tab", ("find", ["tradingview.com/chart"], CHART)), "Put on ESPN": ("url", "https://www.espn.com/watch/"), "Put on some lofi": ("spotify", ("play", "lofi", False)), "Put on some lofi music on YouTube": ("url", YT + "lofi+music"),
        "Can you put on some lofi music on YouTube and turn it down low": ("steps", [("url", YT + "lofi+music"), ("volume", ("by", -30))]), "Put on a jacket": None, "Put it on the list": None, "Options chain for Nvidia": ("url", "https://finance.yahoo.com/quote/NVDA/options/"), "Pull up the SPY options chain": ("url", "https://finance.yahoo.com/quote/SPY/options/"),
        "Go to Google Docs and start a new document": ("url", "https://docs.new"), "Open a new Google sheet": ("url", "https://sheets.new"), "Yo pull up the MNQ chart and switch it to the 5 minute": ("url", CHART + "?symbol=CME_MINI%3AMNQ1%21&interval=5"),
        "Close out of YouTube and go back to my chart": ("steps", [("close", ("youtube.com", 1, "youtube")), ("tab", ("find", ["tradingview.com/chart"], CHART))]), "Read me this article and then close it": ("steps", [("read", "page"), ("close", ("", 1, "current"))]),
        "Copy this link and text it to Katie": ("steps", [("browser", "copy link"), ("text", ("Katie", "<this page>"))]), "Take a screenshot of this and send it to Claude": ("look", "Take a screenshot of this and send it to Claude"), "Claude, pull up a chart and turn it down": None, "How do I open a link in a new tab?": None,
    },
}
for page, said in LOOKING_AT.items():
    for text, want in said.items():
        commands.LAST.clear()
        commands.OPENED.clear()
        commands.DID.clear()
        commands.controls.FRONT.update(app="com.apple.Safari", page=page)
        got = commands.parse(commands.fix_words(text))
        if got != want:
            failed.append((f"{text} (at {page[:40]})", got))
ASKED = {  # charts, sites and searches, put the way people put them
    "Pull up a five minute on Nvidia": CHART + "?symbol=NVDA&interval=5", "Let me see the daily on Apple": CHART + "?symbol=AAPL&interval=D", "Show me what SPY looks like": CHART + "?symbol=SPY", "How's the Nasdaq chart looking, pull it up": CHART + "?symbol=NASDAQ%3ANDX", "Get me the hourly on Tesla": CHART + "?symbol=TSLA&interval=60",
    "Let's look at crude oil on the 15 minute": CHART + "?symbol=TVC%3AUSOIL&interval=15", "I want to see MNQ on the one minute": CHART + "?symbol=CME_MINI%3AMNQ1%21&interval=1", "Put the VIX up on the screen": CHART + "?symbol=TVC%3AVIX", "Gimme the daily for SPY": CHART + "?symbol=SPY&interval=D", "SPY on the 15": CHART + "?symbol=SPY&interval=15",
    "Throw the QQQ chart up": CHART + "?symbol=QQQ", "What's the chart on Palantir look like": CHART + "?symbol=PLTR", "I want to look at the chart for AMD": CHART + "?symbol=AMD", "Type MCL into TradingView": CHART + "?symbol=NYMEX%3AMCL1%21",
    "YouTube how to tie a tie": YT + "how+to+tie+a+tie", "Go to Reddit wallstreetbets": "https://www.reddit.com/search/?q=wallstreetbets", "Go to MrBeast's channel": YT + "MrBeast", "Go to Ohio State's website": "https://www.osu.edu", "Go to Pebble Beach's website": "https://www.google.com/search?q=Pebble+Beach+website", "Open the New York Times": "https://www.nytimes.com", "Go to CNN": "https://www.cnn.com", "Open Fox News": "https://www.foxnews.com", "How do I get to Ohio State from here": "https://www.google.com/maps/dir/?api=1&destination=Ohio+State",
    "Directions to the airport": "https://www.google.com/maps/dir/?api=1&destination=the+airport", "Who's Oliver Quinn look him up": "https://www.google.com/search?q=Oliver+Quinn", "Show me the news about the Fed": "https://www.google.com/search?q=news+about+the+Fed&tbm=nws", "Look for black dress shoes": "https://www.google.com/search?q=black+dress+shoes&udm=28",
    "Book me a tee time at Pebble Beach": "https://www.google.com/search?q=Pebble+Beach+tee+times", "Open my email": "https://mail.google.com",
    # tickers that are words, or that weren't written in capitals
    "Pull up a chart of hood": CHART + "?symbol=HOOD", "Pull up a chart of shop.": CHART + "?symbol=SHOP", "Show me the daily chart of Plug": CHART + "?symbol=PLUG&interval=D", "Pull up a chart of aapl": CHART + "?symbol=AAPL", "Pull up a 5 minute chart of smci": CHART + "?symbol=SMCI&interval=5", "Chart of coin": CHART + "?symbol=COIN",
    "Switch it to coin": None, "Show me the hood": None, "Now cat": None, "Show me plug": None,
}
OPEN_NOW = "https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=1"
ON_A_CHART = {  # while you're looking at MNQ on the one minute
    "What about Apple": "?symbol=AAPL&interval=1", "The five": "?symbol=CME_MINI%3AMNQ1%21&interval=5", "The 15 please": "?symbol=CME_MINI%3AMNQ1%21&interval=15", "The second one": None, "The two of us": None, "The one": None, "Now the five": "?symbol=CME_MINI%3AMNQ1%21&interval=5", "Bump it to the fifteen": "?symbol=CME_MINI%3AMNQ1%21&interval=15", "Back to the five minute": "?symbol=CME_MINI%3AMNQ1%21&interval=5", "How about silver": "?symbol=TVC%3ASILVER&interval=1",
    "Give me the hourly": "?symbol=CME_MINI%3AMNQ1%21&interval=60", "Actually make it Google": "?symbol=GOOGL&interval=1", "Let me see Palantir now": "?symbol=PLTR&interval=1", "Same thing for Netflix": "?symbol=NFLX&interval=1", "Take it to the daily": "?symbol=CME_MINI%3AMNQ1%21&interval=D",
    "Switch it to coin": "?symbol=COIN&interval=1", "Switch it to Plug.": "?symbol=PLUG&interval=1", "Now hood": "?symbol=HOOD&interval=1", "What about snap?": "?symbol=SNAP&interval=1", "Show me Plug.": "?symbol=PLUG&interval=1", "Make it nvda": "?symbol=NVDA&interval=1", "Now tsla": "?symbol=TSLA&interval=1", "Change it to shop": "?symbol=SHOP&interval=1",
    "Show me the plug": None, "Show me the hood": None, "Make it snappy": None, "Make it pop": None, "Switch it to all": None, "Now add": None, "Now move": None, "Make it fast": None, "Now fix it": None, "Switch it to low": None, "What about the cat": None, "Now it has to": None,
    "In 15 minutes": None, "What about tomorrow": None, "How about that": None, "What about the memo": None, "Make it better": None, "Try again": None, "Go to Amazon": "https://www.amazon.com",
}
for text, want in {**ASKED, **ON_A_CHART}.items():
    commands.LAST.clear()
    commands.OPENED.clear()
    commands.DID.clear()
    commands.controls.FRONT.update(app="com.apple.Safari", page=OPEN_NOW if text in ON_A_CHART else "https://www.example.com/news")
    got = commands.parse(commands.fix_words(text))
    if got != (want and ("url", want if want.startswith("http") else CHART + want)):
        failed.append((text, got))
KNOWS = {  # who makes what, who runs what, funds, ratios and economic data, from anywhere
    "Pull up a chart of the company that makes Ozempic": "?symbol=NVO", "Pull up a chart of whoever makes the iPhone": "?symbol=AAPL", "Chart of the maker of Botox": "?symbol=ABBV", "Pull up a chart of Taco Bell": "?symbol=YUM", "Show me the Hoka stock chart": "?symbol=DECK",
    "Pull up a chart of Elon's rocket company": "?symbol=SPCX", "Chart of Jensen Huang's company": "?symbol=NVDA", "A five minute chart of Dutch Bros": "?symbol=BROS&interval=5", "Pull up a chart of the January power buffer": "?symbol=PJAN", "Chart of the Vanguard total stock market ETF": "?symbol=VTI",
    "Show me Nvidia stock": "?symbol=NVDA", "Let me see Taco Bell stock": "?symbol=YUM", "What does Dutch Bros look like on the daily": "?symbol=BROS&interval=D", "Show me what Crocs looks like on the hourly": "?symbol=CROX&interval=60",
    "Pull up a chart of Southern Copper": "?symbol=SCCO", "Pull up a chart of Southern": "?symbol=SO", "Pull up a chart of On Running": "?symbol=ONON", "Pull up a chart of Live Ventures": "?symbol=LIVE", "Pull up a chart of S&T Bank": "?symbol=STBA", "Pull up a chart of Bath and Body Works": "?symbol=BBWI",
    "Pull up a chart of micro gold": "?symbol=COMEX_MINI%3AMGC1%21", "Pull up a chart of micro silver futures": "?symbol=COMEX_MINI%3ASIL1%21", "Chart of the yield curve": "?symbol=FRED%3AT10Y2Y&interval=D", "A 5 minute chart of VIX futures": "?symbol=CBOE%3AVX1%21&interval=5", "Chart of the 20 year": "?symbol=TVC%3AUS20Y", "Weekly chart of the 3 month yield": "?symbol=TVC%3AUS03MY&interval=W",
    "Chart of months supply of houses": "?symbol=FRED%3AMSACSR&interval=D", "5 minute chart of CPI": "?symbol=ECONOMICS%3AUSCPI&interval=D", "Chart of house prices": "?symbol=FRED%3ACSUSHPINSA&interval=D",
    "Pull up a chart of the gold to silver ratio": "?symbol=TVC%3AGOLD%2FTVC%3ASILVER", "Chart of Nvidia over AMD": "?symbol=NVDA%2FAMD", "Pull up a chart of the spread between the 2 year and the 10 year": "?symbol=TVC%3AUS10Y-TVC%3AUS02Y", "Weekly chart of the copper to gold ratio": "?symbol=COMEX%3AHG1%21%2FTVC%3AGOLD&interval=W",
    "Pull up gas prices": "https://www.google.com/search?q=gas+prices", "Pull up the housing market": "https://www.google.com/search?q=the+housing+market", "Show me the stock market": "https://finance.yahoo.com/markets/", "Give me five shares": None, "How is she doing on the daily": None,
}
WHAT_ABOUT = {  # the same, while you're looking at MNQ on the one minute
    "What about Taco Bell": "?symbol=YUM&interval=1", "Now Ozempic": "?symbol=NVO&interval=1", "Switch it to the company that makes Botox": "?symbol=ABBV&interval=1", "Switch from MNQ to Hoka": "?symbol=DECK&interval=1", "Now switch the stock to Celsius": "?symbol=CELH&interval=1", "What about heating oil": "?symbol=NYMEX%3AHO1%21&interval=1",
    "What about the gold silver ratio": "?symbol=TVC%3AGOLD%2FTVC%3ASILVER&interval=1", "Now unemployment": "?symbol=ECONOMICS%3AUSUR&interval=D", "Check Gmail": "https://mail.google.com", "Switch on the Roomba": "https://www.irobot.com",
    "Open my iTunes": None, "Please make it noodles": None, "On Crawford.": None, "What about dinner?": None, "Back to the top": "SCROLL", "Now fix it": None, "Start over": None,
}
for text, want in {**KNOWS, **WHAT_ABOUT}.items():
    commands.LAST.clear()
    commands.OPENED.clear()
    commands.DID.clear()
    commands.controls.FRONT.update(app="com.apple.Safari", page=OPEN_NOW if text in WHAT_ABOUT else "https://www.example.com/news")
    got = commands.parse(commands.fix_words(text))
    if want == "SCROLL" and got and got[0] == "scroll":
        continue
    if got != (want and ("url", want if want.startswith("http") else CHART + want)):
        failed.append((f"{text} (knows)", got))
MISNAMED = {  # what the speech model wrote for a company, and the chart that was meant
    "Pull up a chart of Calloway.": "?symbol=CALY", "Pull up a chart of unrunning.": "?symbol=ONON", "Pull up a chart of astrolabs.": "?symbol=ALAB", "Pull up a chart of the exporting goods.": "?symbol=DKS", "Pull up a chart of Elan's rocket company.": "?symbol=SPCX", "Pull up a chart of a firm.": "?symbol=AFRM",
    "Pull up a chart of ShakeShack": "?symbol=SHAK", "Pull up a chart of Duchess Bros": "?symbol=BROS", "Pull up a five minute chart of Lou Lou lemon": "?symbol=LULU&interval=5", "Pull up a chart of Celeste Ica": "?symbol=CLS", "Pull up a chart of Nvidia over MD": "?symbol=NVDA%2FAMD",
    # not a company, however close it sounds
    "Pull up a chart of colors": "", "Pull up a chart of model": "", "Pull up a chart": "", "Pull up the chart please": "", "Pull up a chart of my progress": None, "Make me a chart of population growth": None,
}
for text, want in MISNAMED.items():
    commands.LAST.clear()
    commands.OPENED.clear()
    commands.DID.clear()
    commands.controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/news")
    got = commands.parse(commands.fix_words(text))
    if got != (None if want is None else ("url", CHART + want)):
        failed.append((f"{text} (by sound)", got))
if [commands.how_sure(text) for text in ("Pull up a chart of Dutch Bros", "Pull up a chart of Duchess Bros", "Pull up a chart of Nvidia", "What do you think about it")] != [2, 1, 2, 0]:
    failed.append(("how sure", [commands.how_sure(text) for text in ("Pull up a chart of Dutch Bros", "Pull up a chart of Duchess Bros", "Pull up a chart of Nvidia", "What do you think about it")]))
for text, want in {"Pull up a chart of Rolex": "There's no stock for Rolex. The company is private.", "Chart of Chick-fil-A": "There's no stock for Chick-fil-A. The company is private.", "Pull up a chart of Snickers": "There's no stock for Snickers. Mars is private.", "Chart of chick, filet": "There's no stock for Chick-fil-A. The company is private."}.items():
    commands.controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/news")
    got = commands.parse(commands.fix_words(text))
    if got != ("refuse", want):
        failed.append((text, got))
FACTS = {  # quick answers about companies and tickers
    "What's the ticker for Taco Bell?": "YUM. That's Yum! Brands.", "What's Nvidia's ticker?": "NVDA.", "What does Hoka trade under?": "DECK. That's Deckers Outdoor.", "What's the ticker for the January power buffer?": "PJAN. That's Innovator US Equity Power Buffer January.",
    "What's the ticker for Rolex?": "Rolex is private, so it doesn't have one.", "What's the ticker for the S&P 500?": "SPX. The futures are ES.", "What's the symbol for micro crude?": "MCL.", "What's the symbol for the micro Nasdaq?": "MNQ.",
    "Who makes Ozempic?": "Novo Nordisk. The ticker is NVO.", "Who makes Snickers?": "Mars. It's private, so there's no ticker.", "Who owns Instagram?": "Meta. The ticker is META.", "Which company owns the North Face?": "VF Corp. The ticker is VFC.", "Who's the parent company of Taco Bell?": "Yum! Brands. The ticker is YUM.",
    "What company is CALY?": "CALY is Callaway Golf.", "What ETF is SCHD?": "SCHD is Schwab US Dividend Equity.", "What does the ticker SPCX stand for?": "SPCX is SpaceX.",
    "Is Chick-fil-A publicly traded?": "No, Chick-fil-A is private.", "Can I buy Rolex stock?": "No, Rolex is private.", "Is Taco Bell a public company?": "Only as part of Yum! Brands. The ticker is YUM.", "Is SpaceX public yet?": "Yes. The ticker is SPCX.",
    # for Claude
    "Who owns Nike?": None, "Who owns the building?": None, "Who makes these?": None, "What company is this?": None, "What stock is up today?": None, "What's the symbol for pi?": None, "What's the ticker?": None, "Is it public?": None, "Is the pool public?": None, "Is my profile public?": None,
    "Can I buy gold stock?": None, "Does it have a stock?": None, "What is GDP?": None, "What does CFA stand for?": None, "What's the ticker for unemployment?": None,
}
for text, want in FACTS.items():
    commands.controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/news")
    got = commands.parse(commands.fix_words(text))
    if got != (want and ("answer", ("say", want))):
        failed.append((f"{text} (fact)", got))
    commands.controls.FRONT.update(app="com.anthropic.claudefordesktop", page="")
    got = want and commands.parse(commands.fix_words(text))
    if got:  # in Claude's own window, it's a question for Claude
        failed.append((f"{text} (fact, in Claude)", got))
commands.controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/news")
for name, page in commands.SITES.items():  # a name Shannon knows opens that page, whatever else the words could mean
    if name.endswith("dot com") or name in ("discord", "new calendar event"):  # the address you said, an app, and a form of its own
        continue
    commands.LAST.clear(), commands.OPENED.clear()
    got = commands.parse(f"Go to {name.title() if len(name) > 3 else name.upper()}")
    reached = got and (got[1] if got[0] == "url" else got[1][2] if got[0] == "tab" else got)
    if str(reached).rstrip("/") != page.rstrip("/") and not (got and got[0] == "app"):  # the app, if you have it
        failed.append((f"Go to {name} (a site)", got))
for text, want in {  # a name with nothing around it
    "YouTube": ("url", "https://www.youtube.com"), "Gmail.": ("url", "https://mail.google.com"), "Fear and greed index": ("url", "https://www.cnn.com/markets/fear-and-greed"), "The fear and greed index": ("url", "https://www.cnn.com/markets/fear-and-greed"), "MNQ": ("url", CHART + "?symbol=CME_MINI%3AMNQ1%21"),
    "Nvidia": ("url", CHART + "?symbol=NVDA"), "Heat map": ("url", "https://finviz.com/map.ashx"), "My charts": ("tab", ("find", ["tradingview.com/chart"], CHART)), "Notes": ("app", "Notes"), "Yahoo Finance": ("url", "https://finance.yahoo.com"), "Economic calendar": ("url", "https://www.forexfactory.com/calendar"),
    "Perfect": None, "Target": None, "Indeed": None, "Yes": None, "Tomorrow": None, "Keith Keller": None, "Denver": None, "Nvidia?": None, "Option A": None, "Medium": None, "One sec": ("nothing yet", None), "One minute please": ("nothing yet", None), "The Fed": None, "Really": None, "Chase": None, "Pizza": None, "Series 65": None,
}.items():
    commands.controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/news")
    commands.LAST.clear(), commands.OPENED.clear()
    got = commands.parse(commands.fix_words(text))
    if got != want:
        failed.append((f"{text} (just a name)", got))
    commands.controls.FRONT.update(app="com.anthropic.claudefordesktop", page="")
    commands.LAST.clear(), commands.OPENED.clear()
    if commands.parse(text):  # in Claude's window it's your answer to something
        failed.append((f"{text} (just a name, in Claude)", commands.parse(text)))
    commands.controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/news")
    commands.controls.SHOWING = "all"
    commands.LAST.clear(), commands.OPENED.clear()
    if commands.parse(text):  # and with Claude's answer on the screen, it's your reply
        failed.append((f"{text} (just a name, answering Claude)", commands.parse(text)))
    commands.controls.SHOWING = ""
if [commands.how_sure(text) for text in ("YouTube", "Threads")] != [0, 0]:  # it never sways which guess the ears pick
    failed.append(("a name isn't surer than what you said", None))
HEARD = {  # what the speech model made of a short command: what you said
    "previous tap": ("tab", ("previous", [], None)), "Mix tab": ("tab", ("next", [], None)), "plus the other tabs": ("browser", "close others"), "Clothes this tab.": ("close", ("", 1, "current")), "in the screen.": ("brightness", -3),
    "and you skip the ad": ("press", ("skip", "ad")), "but my computer on mute.": ("volume", ("mute", True)), "hat numbers": ("numbers", False), "Stroll down.": ("scroll", ("down", 1)), "Pull back 10 seconds": ("video", ("skip", -10)),
    "and dictation.": ("dictation", False), "Pull up your mail.": ("url", "https://mail.google.com"), "Pull up my email": ("url", "https://mail.google.com"), "Pull up a chart of SB. Why?": ("url", CHART + "?symbol=SPY"), "Full screen": ("video", ("full screen", True)),
    # Shannon's own name
    "Shannon, connect to Claude.": ("connect", None), "Connect Shannon to Claude": ("connect", None), "Let Claude use my computer.": ("connect", None), "Shannon, install the extension": ("connect", None), "Give Claude your hands": ("connect", None),
    "Shannon, finish setting up.": ("set up", None), "Shannon, finish setting yourself up": ("set up", None), "Shannon, can you finish setting everything up?": ("set up", None), "Shannon, set yourself up": ("set up", None), "Shannon, what's left to set up?": ("set up", None), "Shannon, are you all set up?": ("set up", None), "Shannon, install the rest": ("set up", None),
    "Shannon, start when I log in.": ("at login", True), "Shannon, open yourself when my computer starts": ("at login", True), "Start Shannon when I log in": ("at login", True), "Shannon, start up when I turn on my Mac": ("at login", True), "Shannon, run at startup": ("at login", True), "Shannon, don't start when I log in": ("at login", False), "Shannon, stop opening at login": ("at login", False), "Open Spotify when I log in": None,
    "finish setting up the spreadsheet": None, "Claude, finish setting up": None, "Shannon, set up a timer for five minutes": ("timer", (300, "")), "Shannon, how fast are you?": ("speed", None), "Shannon, how fast have you been lately?": ("speed", None), "How fast is the M1?": None,
    "Shannon, get faster.": ("faster", None), "Shannon, make yourself faster": ("faster", None), "Shannon, can you make yourself a lot quicker?": ("faster", None), "Shannon, use my graphics chip.": ("faster", None),
    "John and pause.": ("media", "pause"), "Jan and help.": ("help", None), "Channel and close this tab": ("close", ("", 1, "current")), "Hey Sean, open Spotify": ("app", "Spotify"), "Janin, next tab": ("tab", ("next", [], None)), "Occasion and Mute": ("volume", ("mute", True)),
    "Shannon opened Spotify.": ("app", "Spotify"), "Shannon helped.": ("help", None), "Shannon closes tab": ("close", ("", 1, "current")), "Shannon, Pollock, Gmail": ("url", "https://mail.google.com"), "Shannon, stop": ("read", "stop"),
    "John and I are going to dinner": None, "Sean and what he said": None, "Shannon opened the wrong page": None, "Shannon closed the wrong tab": None, "Shannon closed my tabs": None, "Shannon didn't open it": None, "Shannon keeps opening new tabs": None, "Shannon pulled up the wrong chart": None,
    "Spotify, please.": ("app", "Spotify"), "The first one please": None, "Uber please": None,
    # names of markets and sites
    "I want to look at the chart for MD": ("url", CHART + "?symbol=AMD"), "Can I see an viddie is chart?": ("url", CHART + "?symbol=NVDA"), "I wanna see the $ index chart.": ("url", CHART + "?symbol=TVC%3ADXY"), "NAS 5 minute, please.": ("url", CHART + "?symbol=NASDAQ%3ANDX&interval=5"),
    "Bring me the AS chart on the 5 minute.": ("url", CHART + "?symbol=CME_MINI%3AES1%21&interval=5"), "and video on TradingView": ("url", CHART + "?symbol=NVDA"), "Show me what a SPY. Why looks like?": ("url", CHART + "?symbol=SPY"), "Start of J. Morgan.": ("url", CHART + "?symbol=JPM"),
    "Pull up Carfan on the hourly.": ("url", CHART + "?symbol=CVNA&interval=60"), "Go to investapedia's website.": ("url", "https://www.investopedia.com"), "Open Bluemberg": ("url", "https://www.bloomberg.com"), "Go to Barstow Sports": ("url", "https://www.barstoolsports.com"), "was 250 divided by 8.": ("answer", ("say", "31.25")),
    "Buy news about the Fed.": ("url", "https://www.google.com/search?q=news+about+the+Fed&tbm=nws"), "Look up Torrey Pines tea times.": ("url", "https://www.google.com/search?q=Torrey+Pines+tee+times"), "Open the space settings": ("settings", "com.apple.Displays-Settings.extension"), "Let me see the chart.": ("tab", ("find", ["tradingview.com/chart"], CHART)),
    "Start of the meeting": None, "Go to Seattle": ("url", "https://www.google.com/search?q=Seattle"), "Pull up a video of dogs": ("url", YT + "dogs"), "Short for Nvidia": None,
    # fillers in front, or the reason tacked on
    "Okay cool now go back": ("tab", ("back", [], None)), "So basically I need you to pull up a chart of the S&P 500": ("url", CHART + "?symbol=SP%3ASPX"), "Thanks, close this tab": ("close", ("", 1, "current")), "That's loud as hell turn it down": ("volume", ("by", -15)), "Turn this down I'm on the phone": ("volume", ("by", -15)),
    "On YouTube can you search for how to hit a draw": ("url", YT + "how+to+hit+a+draw"), "I want sushi tonight find me a place": ("url", "https://www.google.com/maps/search/?api=1&query=sushi+place+near+me"), "Take me to the last tab I was on": ("tab", ("back", [], None)), "Play my liked songs on Spotify": ("spotify", ("liked", "", False)),
    "Can you open it through the Spotify app or only on Safari?": None, "Can you play it in the app or just on the website?": None, "Make it so I can say play music": None, "Let's make it so I can play music on Spotify": None, "Can we make it so it opens my charts every day": None,
    "Open up my tabs": ("tab", ("list", [], None)), "Open up my tags": ("tab", ("list", [], None)), "Pull up my tabs": ("tab", ("list", [], None)), "Show all my tabs": ("tab", ("list", [], None)), "Let me see my tabs": ("tab", ("list", [], None)),
    "Click Compose into Mail": ("steps", [("url", "https://mail.google.com"), ("press", ("Compose", "button"))]), "Think, compose in Gmail": ("steps", [("url", "https://mail.google.com"), ("press", ("compose", "button"))]), "Compose in Gmail": ("steps", [("url", "https://mail.google.com"), ("press", ("compose", "button"))]),
    "Click compose in Gmail": ("steps", [("url", "https://mail.google.com"), ("press", ("compose", "button"))]), "Press compose on my Gmail tab": ("steps", [("url", "https://mail.google.com"), ("press", ("compose", "button"))]), "Click start a post on LinkedIn": ("steps", [("url", "https://www.linkedin.com"), ("click", ("start a post", 0, ""))]),
    "Go to GitHub and click issues": ("url", "https://github.com/issues"), "Go to GitHub and create a new repo": ("url", "https://github.com/new"), "Go to LinkedIn and write a post": ("url", "https://www.linkedin.com/feed/?shareActive=true"), "Click the first video on YouTube": ("click", ("", 1, "video")),
    "Introduce yourself": ("answer", ("say", commands.WHO)), "Who are you": ("answer", ("say", commands.WHO)), "Say hi to everyone": ("answer", ("say", commands.WHO)), "Hey Shannon": ("answer", ("say", "Hi. What do you need?")), "Who made you": ("answer", ("say", commands.MAKER)), "Tell me a joke": None, "Who made the iPhone": None, "What's happening": None, "What's new": None, "What's happening with Nvidia": ("url", "https://www.google.com/search?q=news+about+Nvidia&tbm=nws"),
    "Good luck with that": None, "Nice work closing that": None, "Zoom out and look at the big picture": None,
    # said another way
    "Write an email to Keith": ("email to", "Keith"), "Send an email to Keith": ("email to", "Keith"), "Compose an email to Keith": ("email to", "Keith"), "Send Keith an email": ("email to", "Keith"), "Write an email to Keith about the audit": None, "Write an email to my professor asking for an extension": None,
    "Open the news about the Fed": ("url", "https://www.google.com/search?q=the+news+about+the+Fed&tbm=nws"), "Open the news": commands.parse("Pull up the news"),
    "Who won the Masters last year": ("url", "https://www.google.com/search?q=Who+won+the+Masters+last+year"), "Who won the US Open": ("url", "https://www.google.com/search?q=Who+won+the+US+Open"), "Who won the argument": None, "Who won the game last night": None,
    # what the quick ear makes of them
    "Wind 15 seconds.": ("video", ("skip", -15)), "Whined back fifteen seconds.": ("video", ("skip", -15)), "Go to Findy's.": ("url", "https://finviz.com"), "Go to Fin Vis": ("url", "https://finviz.com"), "Search Trading View for Rajdi.": ("url", CHART + "?symbol=RGTI"),
    "At it full screen.": ("video", ("full screen", False)), "Add it full screen": ("video", ("full screen", False)), "Close up all these Amazon tabs.": ("close", ("amazon.com", 0, "amazon")), "Show me to all my tabs.": ("tab", ("list", [], None)), "Bind, a pharmacy near Hilton Head.": commands.parse("Find a pharmacy near Hilton Head"),
    "Click Compose in Jamail.": ("steps", [("url", "https://mail.google.com"), ("press", ("Compose", "button"))]), "Click Compose and Gmail.": ("steps", [("url", "https://mail.google.com"), ("press", ("Compose", "button"))]), "Thick compose and gemail.": ("steps", [("url", "https://mail.google.com"), ("press", ("compose", "button"))]),
    "was two hundred fifty divided by eight.": ("answer", ("say", "31.25")), "What's two hundred fifty divided by eight": ("answer", ("say", "31.25")), "Boys.": ("media", "pause"), "Paws": ("media", "pause"), "The boys are back in town": None,
    "How many days until March fifteenth": commands.parse("How many days until March 15th"), "What day is January twenty second": commands.parse("What day is January 22nd"), "How many days until the first of May": commands.parse("How many days until May 1st"), "Remind me on March third to call the bank": commands.parse("Remind me on March 3rd to call the bank"),
    "Pull up IMD and show me the options chain.": commands.parse("Pull up AMD and show me the options chain"), "Pull up IMD": commands.parse("Pull up AMD"), "Play the latest good good video.": commands.parse("Play the latest Good Good video"), "Search YouTube for good, good golf": commands.parse("Search YouTube for Good Good golf"), "To me, VIX": commands.parse("Show me the VIX"), "Told me the VAX!": commands.parse("Show me the VIX"), "Tell me the VX.": commands.parse("Show me the VIX"), "Told me the chart of Nvidia": commands.parse("Show me the chart of Nvidia"), "Open YouTube and look up Livja's music.": commands.parse("Open YouTube and look up live jazz music"), "Get meaty times near Denver for Saturday.": commands.parse("Get me tee times near Denver for Saturday"), "Give me T-tons near Denver for Saturday.": commands.parse("Give me tee times near Denver for Saturday"), "Get me tea times near Denver for Saturday": commands.parse("Get me tee times near Denver for Saturday"), "Look up the box scar from last night's Panthers game.": commands.parse("Look up the box score from last night's Panthers game"), "Bookbend chat GPT": commands.parse("Open ChatGPT"), "Open chat GP": commands.parse("Open ChatGPT"), "Open chat duty.": commands.parse("Open ChatGPT"), "BOPINCHAT GPT": commands.parse("Open ChatGPT"), "We've opened the tab I just closed.": commands.parse("Reopen the tab I just closed"), "Turn and do not disturb for an hour.": commands.parse("Turn on do not disturb for an hour"), "Making no cult trade ideas.": commands.parse("Make a note called trade ideas"), "Making no-call trade ideas.": commands.parse("Make a note called trade ideas"), "Call dead.": commands.parse("Call dad"), "Hall dead.": commands.parse("Call dad"), "Go back to pages.": commands.parse("Go back two pages"), "But on the Joe Rogan podcast.": commands.parse("Put on the Joe Rogan podcast"), "Pull up C and B, C and then a chart of the S&P.": commands.parse("Pull up CNBC and then a chart of the S&P"), "Pull up scene B, C and then a chart of the S&P.": commands.parse("Pull up CNBC and then a chart of the S&P"),
    # and what isn't one of those
    "What's a box car": commands.parse("What's a box car"), "But on the other hand it's expensive": commands.parse("But on the other hand it's expensive"), "Told me the truth": commands.parse("Told me the truth"), "Tell me the plan": commands.parse("Tell me the plan"), "The phone line went dead": commands.parse("The phone line went dead"), "I want a chart of the band": commands.parse("I want a chart of the band"), "Play Dead or Alive": commands.parse("Play Dead or Alive"),
    "Put on the Pat McAfee show": commands.parse("Search YouTube for Pat McAfee show"), "Throw on the Bill Simmons live stream": commands.parse("Search YouTube for Bill Simmons live stream"), "Put on a good show for the client": None, "Open Blackboard": ("url", "https://www.blackboard.com"),
    "closest town.": ("close", ("", 1, "current")), "Refresh the stage.": ("browser", "reload"), "Look up what a buffer 18 left is.": commands.parse("Look up what a buffer ETF is"), "Let me know when a MinkU hits 22,000.": commands.parse("Let me know when MNQ hits 22,000."), "Tell me when Minky gets to 22,000.": commands.parse("Tell me when MNQ gets to 22,000."), "Look up a minky blanket": commands.parse("Look up a minky blanket"), "Look up gummy exposure on Nvidia": commands.parse("Look up gamma exposure on Nvidia"),
    # words that only look like it
    "What's the closest town to the lake": commands.parse("What's the closest town to the lake"), "It was two hundred fifty dollars": None, "Close up shop": None, "Next time.": None, "Those are great": None, "Plus the second one": None, "Quick question": None, "Which one is better": None, "So what do you think": None, "Roll the idea around": None, "Hi there": None, "Check my email": ("url", "https://mail.google.com"), "And you know what": None,
    "You remind me of my dad": None, "But the second one is better": None, "Like the first one": None, "Clothes for a wedding": None, "On the screen": None,
}
for text in ("Hey Shannon, how are you doing?", "How are you", "How's it going", "What's up Shannon"):
    commands.controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/news")
    got = commands.parse(commands.fix_words(text))
    if not got or got[0] != "answer" or "." not in got[1][1]:
        failed.append((text, got))
    commands.controls.FRONT.update(app="com.anthropic.claudefordesktop", page="")
    if bool(commands.parse(commands.fix_words(text))) != ("shannon" in text.lower()):  # with Claude in front, only by name
        failed.append((f"{text} (in Claude)", commands.parse(commands.fix_words(text))))
for text, want in HEARD.items():
    commands.LAST.clear()
    commands.OPENED.clear()
    commands.DID.clear()
    commands.controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/news")
    got = commands.parse(commands.fix_words(text))
    if got != want:
        failed.append((f"{text} (misheard)", got))
    commands.controls.FRONT.update(app="com.anthropic.claudefordesktop", page="")
    if commands.mended(text):
        failed.append((f"{text} (in Claude)", commands.mended(text)))
commands.controls.FRONT.update(app="", page="")
for text, got in failed:
    print("FAILED", repr(text), "->", got)
print(f"{sum(map(len, LOOKING_AT.values())) + len(OPENS) + len(FOR_CLAUDE) + len(commands.SYMBOLS) + len(STEPS) + len(HEARD) + len(ASKED) + len(ON_A_CHART) + len(KNOWS) + len(WHAT_ABOUT) + len(MISNAMED) + 5 + len(FACTS) - len(failed)} passed, {len(failed)} failed")
raise SystemExit(bool(failed))
