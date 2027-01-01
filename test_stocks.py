"""Checks what you can ask about a stock, and that Shannon knows which one is in front of you."""

import re
import sys
import tempfile
from pathlib import Path

import commands
import controls
import lessons
import stocks

lessons.FILE = Path(tempfile.mkdtemp()) / "learned.json"
for name in ("CAN_CLOSE", "CAN_SWITCH", "CAN_CLICK", "CAN_CONTROL"):
    setattr(commands, name, True)
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Messages", "Photos", "News", "Stocks", "Notes", "Claude", "Finder")}
SAFARI, CLAUDE = "com.apple.Safari", "com.anthropic.claudefordesktop"
CHART = "https://www.tradingview.com/chart/"
YAHOO = "https://finance.yahoo.com/quote/"
wrong, checked = [], 0


def check(said, got, want):
    global checked
    checked += 1
    if got != want:
        wrong.append(f"{said!r}: got {got!r}, not {want!r}")


def ask(text, page=CHART + "?symbol=NASDAQ%3ANVDA", title="NVDA 187.54 \u25bc \u22121.23% Unnamed", app=SAFARI, opened=()):
    controls.FRONT.update(app=app, page=page, title=title)
    commands.DID.clear(), commands.OPENED.clear(), commands.LAST.clear()
    for before in opened:
        commands.remember(("url", before))
    return commands.parse(commands.fix_words(text))


# ---------------------------------------------------------------- which one is in front of you
for page, title, want in [
    (CHART + "?symbol=NASDAQ%3ANVDA", "NVDA 187.54 \u25b2 +1.2% Unnamed", "NASDAQ:NVDA"), (CHART + "?symbol=NASDAQ%3ANVDA", "TSLA 412.10 \u25bc \u22120.4% Unnamed", "TSLA"), (CHART + "?symbol=CME_MINI%3AMNQ1%21", "MNQ1! 21,512.25 \u25b2 +0.5% Unnamed", "CME_MINI:MNQ1!"),
    (CHART + "AbCd1234/", "GC1! 4,410.2 \u25b2 +0.1% Gold", "GC1!"), (CHART + "?symbol=SPY", "Live stock, index, futures, Forex and Bitcoin charts on TradingView", "SPY"), (CHART, "", ""), (CHART + "?symbol=SPY", "", "SPY"), (CHART + "?symbol=NYSE%3ABRK.B", "BRK.B 501.2 \u25b2 +0.1% x", "NYSE:BRK.B"),
    (YAHOO + "AAPL/key-statistics/", "", "AAPL"), (YAHOO + "%5ESPX/options/", "", "^SPX"), ("https://finviz.com/quote.ashx?t=AMD&p=d", "", "AMD"), ("https://www.barchart.com/stocks/quotes/PLTR/overview", "", "PLTR"), ("https://stockanalysis.com/stocks/hood/", "", "HOOD"),
    ("https://www.tradingview.com/symbols/NASDAQ-IONQ/", "", "IONQ"), ("https://www.google.com/finance/quote/NVDA:NASDAQ", "", "NVDA"), ("https://www.cnbc.com/quotes/KO", "", "KO"), ("https://www.marketwatch.com/investing/stock/nvda?mod=x", "", "NVDA"), ("https://seekingalpha.com/symbol/SOFI", "", "SOFI"),
    ("https://www.youtube.com/watch?v=NVDA", "NVDA 100 reasons", ""), ("https://finance.yahoo.com/news/some-story-1.html", "", ""), ("", "", ""),
]:
    check((page, title), stocks.in_front({"page": page, "title": title}), want)

# ---------------------------------------------------------------- what Yahoo calls it, and what has a balance sheet
for symbol, want, share in [
    ("NASDAQ:NVDA", "NVDA", True), ("BRK.B", "BRK-B", True), ("CME_MINI:MNQ1!", "MNQ=F", False), ("CME_MINI:ES1!", "ES=F", False), ("COMEX:GC1!", "GC=F", False), ("CME_MINI:M2K1!", "M2K=F", False), ("CME:6E1!", "6E=F", False), ("SP:SPX", "^SPX", False), ("NASDAQ:NDX", "^NDX", False),
    ("TVC:VIX", "^VIX", False), ("TVC:US10Y", "^TNX", False), ("TVC:GOLD", "GC=F", False), ("COINBASE:BTCUSD", "BTC-USD", False), ("CRYPTO:SOLUSD", "SOL-USD", False), ("SPY", "SPY", True), ("NASDAQ:QQQ", "QQQ", True), ("NVDA/AMD", "NVDA/AMD", False), ("GC1!", "GC=F", False), ("^SPX", "^SPX", False), ("MNQ=F", "MNQ=F", False),
]:
    check(symbol, (stocks.on_yahoo(symbol), stocks.shares(symbol)), (want, share))

# ---------------------------------------------------------------- asking about the one in front of you, by whatever you call it
FILINGS = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=NVDA&type={}&dateb=&owner=include&count=40"
for page, asks in {
    YAHOO + "NVDA/options/": ["Show me the options chain for this", "Pull up the option chain", "Options chain for this", "Show me calls and puts on this", "Can you pull up the options chain", "Show me the options for this stock", "Pull up its options chain", "Now show me the options chain", "Pull up options on Nvidia", "NVDA options chain"],
    YAHOO + "NVDA/key-statistics/": ["What's the market cap", "What's its market cap", "What's the P/E on this", "What's the PE ratio", "What's the P.E. ratio on this", "What is the P E ratio for Nvidia", "Show me the fundamentals", "Pull up the key stats", "What's the short interest", "What's the short interest on this", "What's the float", "Does this pay a dividend",
                                    "What's the dividend yield", "How much is this company worth", "How big is this company", "Is this heavily shorted", "What's the beta on this", "What's the 52-week high", "What's Nvidia's market cap", "Nvidia's P/E ratio", "What's the PEG ratio", "What are the profit margins"],
    YAHOO + "NVDA/financials/": ["Pull up the financials for this", "Show me the income statement", "What's the revenue", "What's their revenue", "How much money does this company make", "Is this company profitable", "Pull up Nvidia's financials", "What's the EPS on this", "Show me its earnings per share"],
    YAHOO + "NVDA/balance-sheet/": ["Pull up the balance sheet", "Show me Nvidia's balance sheet", "How much debt do they have", "How much cash does Nvidia have", "Nvidia balance sheet"],
    YAHOO + "NVDA/cash-flow/": ["Show me the cash flow statement", "What's the free cash flow on this", "Pull up Nvidia's cash flow"],
    YAHOO + "NVDA/holders/": ["Who are the top holders", "Who owns the most of this", "Show me the biggest shareholders of Nvidia", "What's the institutional ownership"],
    YAHOO + "NVDA/insider-transactions/": ["Are insiders selling", "Show me the insider trading on this", "Pull up insider transactions", "Are insiders buying Nvidia"],
    YAHOO + "NVDA/analysis/": ["What's the price target", "What are analysts saying about this", "What do analysts think of this", "Show me the analyst ratings", "What's the price target on Nvidia", "Is this a buy according to analysts", "Pull up the analyst estimates"],
    YAHOO + "NVDA/news/": ["What's the news on this", "Any news on this", "Pull up the news on this stock", "Show me the latest news on Nvidia", "Nvidia news"][:4],
    YAHOO + "NVDA/profile/": ["What does this company do", "What do they do", "What does Nvidia do", "What is this company", "What kind of company is this", "What does this company make"],
    YAHOO + "NVDA/history/": ["Show me the price history", "Pull up the historical prices"],
    FILINGS.format("10-K"): ["Pull up the 10-K", "Pull up the 10K for this", "Show me the latest 10-K", "Open Nvidia's 10-K", "Find the annual report", "Pull up the ten K for this"],
    FILINGS.format("10-Q"): ["Pull up the 10-Q", "Show me the last quarterly report", "Pull up the 10Q for this"],
    FILINGS.format("8-K"): ["Show me the 8-K", "Pull up the latest 8K"],
    FILINGS.format(""): ["Pull up the filings", "Show me the SEC filings for this", "Pull up Nvidia's SEC filings"],
    "https://www.google.com/search?q=NVDA+next+earnings+date": ["When does this report", "When does it report earnings", "When are earnings", "When's their next earnings call", "When are earnings for this", "When do they report"],
    "https://finviz.com/quote.ashx?t=NVDA": ["Pull this up on Finviz", "Look this up on Finviz", "Show me this on Finviz", "Nvidia on Finviz", "Open this stock on Finviz", "Pull up Nvidia on Finviz"],
    YAHOO + "NVDA/": ["Look this up on Yahoo Finance", "Pull this up on Yahoo", "Pull up Nvidia on Yahoo Finance", "Open this in Yahoo Finance"],
    "https://stocktwits.com/symbol/NVDA": ["What does StockTwits say about this", "Pull this up on StockTwits"],
    "https://www.reddit.com/search/?q=NVDA+stock": ["What does Reddit say about this", "What are people on Reddit saying about this"],
    "https://x.com/search?q=%24NVDA": ["What are people on Twitter saying about this", "Search for this on Twitter"],
}.items():
    for text in asks:
        check(text, ask(text), ("url", page))
for text, page in {  # another one, by name, wherever you are
    "Pull up Apple's balance sheet": YAHOO + "AAPL/balance-sheet/", "What's Tesla's market cap": YAHOO + "TSLA/key-statistics/", "Show me the options chain for Tesla": YAHOO + "TSLA/options/", "What's the dividend on Coke": YAHOO + "KO/key-statistics/", "What does Palantir do": YAHOO + "PLTR/profile/",
    "What are the top holdings of QQQ": YAHOO + "QQQ/holdings/", "What's in SCHD": YAHOO + "SCHD/holdings/", "What does PJAN hold": YAHOO + "PJAN/holdings/", "What's the expense ratio on QQQ": YAHOO + "QQQ/", "What's the dividend yield on SCHD": YAHOO + "SCHD/", "Who are the biggest holders of Apple": YAHOO + "AAPL/holders/",
}.items():
    check(text, ask(text), ("url", page))
    check(f"{text} (on a news page)", ask(text, "https://www.cnbc.com/markets/", "CNBC"), ("url", page))
for text, page in {  # with only a word like "and" to go by
    "And the options": YAHOO + "NVDA/options/", "What about the options chain": YAHOO + "NVDA/options/", "And options on it": YAHOO + "NVDA/options/", "And the news on it": YAHOO + "NVDA/news/", "The news on it": YAHOO + "NVDA/news/", "And news": YAHOO + "NVDA/news/",
    "What about earnings": "https://www.google.com/search?q=NVDA+next+earnings+date", "And its last earnings": "https://www.google.com/search?q=NVIDIA+latest+earnings+results", "And the financials": YAHOO + "NVDA/financials/", "How about insiders": YAHOO + "NVDA/insider-transactions/",
}.items():
    check(text, ask(text), ("url", page))
    check(f"{text} (in Claude)", ask(text, "", "", CLAUDE), None)
for text, page in {"Pull up the news on it": "Nasdaq+futures&tbm=nws", "And the news": "Nasdaq+futures&tbm=nws"}.items():
    check(f"{text} (a future)", ask(text, CHART + "?symbol=CME_MINI%3AMNQ1%21", "MNQ1! 21,500 \u25b2 +0.1% x"), ("url", "https://www.google.com/search?q=" + page))
for text, page in {"Show me the options chain": YAHOO + "%5ESPX/options/", "Pull this up on Yahoo Finance": YAHOO + "%5ESPX/"}.items():
    check(f"{text} (S&P 500)", ask(text, CHART + "?symbol=SP%3ASPX", "SPX 6,870.2 \u25b2 +0.1% x"), ("url", page))
for text in ("Show me the options chain", "Pull up the balance sheet", "What's the P/E on this", "Who are the top holders", "Pull this up on Finviz"):  # a future has none of these
    check(f"{text} (a future)", "MNQ" in str(ask(text, CHART + "?symbol=CME_MINI%3AMNQ1%21", "MNQ1! 21,500 \u25b2 +0.1% x")), False)

# ---------------------------------------------------------------- how it looks takes a picture
for text in ("Is this bullish", "Is this bullish?", "Does this look bullish to you", "Where's support", "Where's the support on this", "Where is resistance", "What's the trend on this", "What pattern is this", "Is that a bull flag", "Is this a double top", "Is it breaking out", "Is it oversold", "What do you think of this", "What do you think about this chart",
             "What do you think", "Thoughts on this", "Any thoughts", "What's your take on this", "How does this look", "Should I be worried about this", "Where are the key levels", "What does Claude think of this", "Is this a head and shoulders", "So is this bearish", "Where would you put the invalidation", "What's the bias", "Does this chart look weak"):
    check(text, (ask(text) or ("",))[0], "look")
    if "this chart" not in text:  # that one is Shannon's anywhere
        check(f"{text} (in Claude)", (ask(text, "", "", CLAUDE) or ("",))[0], "")
for text in ("Is this right", "What do you think about the plan for tomorrow and the email to Keith", "Where's my phone", "What's the weather", "Is it raining", "How does this work", "What does this mean"):
    check(f"{text} (not a picture)", (ask(text) or ("",))[0] == "look", False)

# ---------------------------------------------------------------- what still goes to Claude, or stays what it was
for text in ("Why is this down today", "What is short interest", "What's a P/E ratio", "What's a balance sheet", "Should I buy this", "What are the ratings", "What's in my cart", "What does the Fed do", "Who's the CEO of Nvidia", "What does this mean", "Explain the options chain", "How do I read a balance sheet", "Write a balance sheet for my project",
             "What are the ratings for this movie", "Show me our numbers", "Is the market expensive right now compared to history", "What are my options"):
    check(text, ask(text), None)
for text in ("What's Nvidia's market cap", "What does this company do", "What's the P/E on this", "Does Apple pay a dividend", "When does this report"):
    check(f"{text} (in Claude)", ask(text, "", "", CLAUDE), None)
for text, page in {"Pull up Nvidia's balance sheet": YAHOO + "NVDA/balance-sheet/", "Show me the options chain for Nvidia": YAHOO + "NVDA/options/"}.items():
    check(f"{text} (in Claude)", ask(text, "", "", CLAUDE), ("url", page))
for text, want in {"Pull up the news": ("app", "News"), "Go to Yahoo Finance": ("url", "https://finance.yahoo.com"), "Open Finviz": ("url", "https://finviz.com"), "Pull up a chart of Apple": ("url", CHART + "?symbol=AAPL"), "Look up buffer ETFs on Morningstar": ("url", "https://www.google.com/search?q=Morningstar+buffer+ETFs")}.items():
    check(text, ask(text), want)

# ---------------------------------------------------------------- the chart in front of you is the one you mean, even if you changed it by hand
MOVED = {"page": CHART + "?symbol=NASDAQ%3ANVDA", "title": "TSLA 412.10 \u25bc \u22120.4% Unnamed", "opened": [CHART + "?symbol=NASDAQ%3ANVDA&interval=5"]}
for text, want in {"Go to the daily": CHART + "?symbol=TSLA&interval=D", "Now the weekly": CHART + "?symbol=TSLA&interval=W", "Show me the options chain": YAHOO + "TSLA/options/", "What about Apple": CHART + "?symbol=AAPL&interval=5"}.items():
    check(f"{text} (moved by hand)", ask(text, **MOVED), ("url", want))
check("Go to the five minute (opened by hand)", ask("Go to the five minute", CHART + "xYz12345/", "PLTR 191.2 \u25b2 +2% Unnamed"), ("url", CHART + "?symbol=PLTR&interval=5"))
check("What about Apple (opened by hand)", ask("What about Apple", CHART + "xYz12345/", "PLTR 191.2 \u25b2 +2% Unnamed"), ("url", CHART + "?symbol=AAPL"))

# ---------------------------------------------------------------- side by side, next, and off
NVDA, AMD = CHART + "?symbol=NVDA", CHART + "?symbol=AMD"
for text in ("Compare Nvidia and AMD", "Compare Nvidia to AMD", "Compare Nvidia with AMD", "Put Nvidia and AMD side by side", "Show me Nvidia next to AMD", "Nvidia versus AMD side by side"):
    got = ask(text)
    check(text, got, ("two windows", [NVDA, AMD]))
check("Compare Nvidia and AMD (no chart up)", ask("Compare Nvidia and AMD", "https://www.cnbc.com/", ""), None)
check("Compare it with QQQ", (ask("Compare it with QQQ") or ("",))[0], "two windows")
for text in ("Next chart", "Go to the next chart"):
    check(text, ask(text), ("tab", ("next", [], None)))
for text in ("Take the indicators off", "Take off the indicators", "Turn off the indicators", "Remove the indicators"):
    check(text, (ask(text) or ("",))[0], "refuse")

# ---------------------------------------------------------------- several charts, the one before, and seconds
ES, NQ, CL, GOLD = (CHART + "?symbol=" + symbol for symbol in ("CME_MINI%3AES1%21", "CME_MINI%3ANQ1%21", "NYMEX%3ACL1%21", "TVC%3AGOLD"))
MNQ = CHART + "?symbol=CME_MINI%3AMNQ1%21"
for text, want in {
    "Put MNQ and ES side by side": ("two windows", [MNQ, ES]), "Open MNQ and NQ in two tabs": ("urls", [MNQ, NQ]), "Pull up four charts, ES, NQ, CL and gold": ("urls", [ES, NQ, CL, GOLD]), "Go to the 30 second": ("url", CHART + "?symbol=NASDAQ%3ANVDA&interval=30S"),
    "Put it on the ten second": ("url", CHART + "?symbol=NASDAQ%3ANVDA&interval=10S"), "Full screen the chart": ("video", ("full screen", True)), "Now do the same for Apple": ("url", CHART + "?symbol=AAPL"), "Pull up PJAN": ("url", CHART + "?symbol=PJAN"), "Pull up BUFR": ("url", CHART + "?symbol=BUFR"),
}.items():
    check(text, ask(text), want)
for text, want in {"Show me MNQ": MNQ, "Let me see NQ": NQ, "Show me the VIX": CHART + "?symbol=TVC%3AVIX", "Go to ES": ES, "Give me SPY": CHART + "?symbol=SPY", "I want to see MNQ": MNQ, "Check QQQ": CHART + "?symbol=QQQ", "Take me to MNQ": MNQ, "Show me GOOGL": CHART + "?symbol=GOOGL", "Look at NQ again": NQ, "Open MNQ": MNQ}.items():
    for app, page in ((SAFARI, "https://www.cnbc.com/"), (CLAUDE, ""), ("com.apple.Notes", "")):  # from anywhere
        check(f"{text} (from {app})", ask(text, page, "", app), ("url", want))
for text in ("Show me the API", "Show me the CSV", "Show me HTML", "Open it", "Show me the FAQ", "Check my ID", "Show me AI", "Open SQL", "Go to HBO", "Open the IRS", "Go to UPS", "Show me the USA"):
    check(f"{text} (not a ticker)", "tradingview" in str(ask(text, "https://www.cnbc.com/", "")), False)
check("Show me CPI (the number, not the fund)", "ECONOMICS" in str(ask("Show me CPI", "https://www.cnbc.com/", "")), True)
# ---------------------------------------------------------------- where it is, spreads, and saving the chart
for text in ("Did you see the game", "Do you see that email", "Is that a good idea"):
    check(f"{text} (not about the chart)", (ask(text) or ("",))[0] == "look", False)
for text in ("Is this a good entry", "Do you see a double top", "Do you see that wick", "Compare this to last week", "Is this a good place to buy", "Is it above the 200 day", "Is this holding the 50 day moving average", "Did it touch VWAP", "Is it at the previous day's high", "Is price under the 9 EMA"):
    check(text, (ask(text) or ("",))[0], "look")
for text in ("What's the spread between NQ and ES", "Pull up the spread between NQ and ES"):
    check(text, ask(text), ("url", CHART + "?symbol=CME_MINI%3ANQ1%21-CME_MINI%3AES1%21"))
check("What's the gold to silver ratio", ask("What's the gold to silver ratio", "https://www.cnbc.com/", ""), ("url", CHART + "?symbol=TVC%3AGOLD%2FTVC%3ASILVER"))
check("What's the spread on the game tonight", ask("What's the spread on the game tonight", "https://www.cnbc.com/", ""), None)  # which game?
check("What's the point spread on the Panthers game", ask("What's the point spread on the Panthers game", "https://www.cnbc.com/", ""), ("url", "https://www.google.com/search?q=Panthers+game+point+spread"))
for text in ("Save this chart", "Save my layout"):
    check(text, (ask(text) or ("",))[0], "refuse")
    check(f"{text} (somewhere else)", (ask(text, "https://www.cnbc.com/", "") or ("",))[0] == "refuse", False)

# ---------------------------------------------------------------- tickers that came out as words
for text, want in {"When does it make you expire?": "When does MNQ expire?", "How much is 20 points on them in Q?": "How much is 20 points on MNQ?", "What's a 30 tick stop on himself?": "What's a 30 tick stop on MCL?", "How much does it take on MCL?": "How much is a tick on MCL?", "How's Amias doing?": "How's MES doing?", "What did NCL open at?": "What did MCL open at?", "How much is 25 points I'm in Q?": "How much is 25 points on MNQ?", "Let's conceal it right now!": "What's MCL at right now?", "Let them in cuet.": "What's MNQ at?", "Any news on him sale?": "Any news on MCL?", "How's Raichi doing?": "How's Rigetti doing?", "When does Raji report?": "When does Rigetti report?", "Any news on Rajdhi?": "Any news on Rigetti?", "Pull up Regetti": "Pull up a chart of Rigetti",
                   "Any news on eye on cue?": "Any news on IonQ?", "What's the VAX at?": "What's the VIX at?", "Take a look at I'm on cue": "Take a look at IonQ", "What's five contracts of a mink you worth a point?": "What's five contracts of MNQ worth a point?"}.items():
    check(f"{text} (misheard)", ask(text) and ask(text), ask(want) or "something")
    if not re.search("news|points|^Pull up", text):  # those work from anywhere
        check(f"{text} (misheard, in Claude)", ask(text, "", "", CLAUDE), None)
for text in ("How does it make you feel?", "What's the point of all this?", "How's he doing?", "How much does it take on average?", "What's the fix?", "Any news on the merger?", "How's himself doing?"):
    check(f"{text} (just words)", "MNQ" in str(ask(text)) or "MCL" in str(ask(text)) or "VIX" in str(ask(text)), False)

# ---------------------------------------------------------------- buffer funds, the way they're heard
for said, want in {"P Jan": "PJAN", "P. Jan": "PJAN", "P-Jan": "PJAN", "P. John": "PJAN", "you, Jan": "UJAN", "B July": "BJUL", "FJAN": "FJAN", "F. March": "FMAR", "K June": "KJUN", "you may": None, "I may": None, "be march": None, "John": None, "April": None, "gold": None, "a fog": None}.items():
    check(f"{said} (a fund)", stocks.fund_by_ear(said), want)
for said, want in {"a fog": "FAUG", "Pinoff": "PNOV", "you may": "UMAY", "Uber": "BUFR", "Buff R": "BUFR", "bolt": "BALT", "PJN": "PJAN", "debt": None, "the salt deduction": None, "April": None, "my 401k": None, "rent": None}.items():
    check(f"the cap on {said}", stocks.fund_by_ear(said, for_sure=True), want)
for text, name in {"Pull up P Jan": "PJAN", "Show me B July": "BJUL", "Pull up P. John": "PJAN", "Pull up a chart of you, Jan": "UJAN", "Pull up B, nov": "BNOV"}.items():
    for app, page in ((SAFARI, "https://www.cnbc.com/"), (SAFARI, CHART + "?symbol=SPY"), (CLAUDE, "")):
        check(f"{text} (from {page or 'Claude'})", ask(text, page, "", app), ("url", CHART + "?symbol=" + name))
for text, want in {"What about you, John?": "UJAN", "Now F Feb": "FFEB", "Switch it to B Oct": "BOCT"}.items():
    check(text, ask(text), ("url", CHART + "?symbol=" + want))
    check(f"{text} (on the news)", "tradingview" in str(ask(text, "https://www.cnbc.com/", "")), False)
    check(f"{text} (in Claude)", ask(text, "", "", CLAUDE), None)
for text, page in {"What's the cap on P. John?": "https://www.innovatoretfs.com/etf/?ticker=pjan", "How much buffer is left on a fog?": "https://www.ftportfolios.com/Retail/Etf/EtfSummary.aspx?Ticker=FAUG"}.items():
    check(text, ask(text, "https://www.cnbc.com/", ""), ("url", page))
for name, said in {"PJAN": "P-Jan", "FSEP": "F-Sept", "BUFR": "BUFR", "NVDA": None, "NYMEX:MCL1!": None, "MNQ": None}.items():
    check(f"{name}, said out loud", stocks.fund_name(name), said)
check("Go back to the last chart", ask("Go back to the last chart", opened=[CHART + "?symbol=TSLA", CHART + "?symbol=NASDAQ%3ANVDA"]), ("url", CHART + "?symbol=TSLA"))
for text in ("Add a moving average", "Add RSI", "Draw a trend line", "Switch to a line chart", "Make the candles green and red", "Set the chart to dark mode", "Reset the chart", "Overlay SPY"):  # nothing gets pressed there
    check(text, (ask(text) or ("",))[0], "refuse")
for text in ("Buy one MNQ", "Sell my position", "Go long here", "Cancel my order", "Close my position", "Buy 10 shares of Nvidia", "Short it here", "Flatten everything", "Take profit", "Put a stop at 21,480", "Move my stop to break even", "Sell half", "Get me flat", "Buy some calls on Nvidia"):  # and a trade is never Shannon's
    check(text, ask(text), ("refuse", "Trades are yours to place. I never touch your broker, so nothing was bought, sold or changed."))
    check(f"{text} (in Claude)", ask(text, "", "", "com.anthropic.claudefordesktop"), None)
for text in ("Sell half", "Put a stop to this", "Take me out", "Cancel the order", "Cancel my order from Amazon", "Add two contracts", "Short answer please", "Sell my car", "Long story short"):  # away from a chart, those could be anything
    check(f"{text} (on the news)", ask(text, "https://www.cnbc.com/", ""), None)
check("Pull up FAFSA", ask("Pull up FAFSA", "https://www.cnbc.com/", ""), ("url", "https://studentaid.gov/h/apply-for-aid/fafsa"))

# ---------------------------------------------------------------- what goes along to Claude
FRONT = {"page": CHART + "?symbol=NVDA", "title": "NVDA 187.5 \u25b2 +1% x"}
for text in ("Why is this down today", "What sector is this in", "Why is it moving", "What's going on with this stock", "Should I buy this", "Is this a good long term hold", "Who are their competitors"):
    check(f"{text} (goes with it)", stocks.about_it(text, FRONT), True)
for text in ("Write an email to Keith about Friday", "What's the capital of France", "Fix the bug in the login page"):
    check(f"{text} (nothing goes with it)", stocks.about_it(text, FRONT), False)
check("no stock in front", stocks.about_it("Why is this down today", {"page": "https://www.youtube.com/", "title": ""}), False)

for line in wrong:
    print("WRONG", line)
print(f"{checked} questions about stocks checked, {len(wrong)} wrong")
sys.exit(bool(wrong))
