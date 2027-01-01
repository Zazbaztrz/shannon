"""A stock's other pages, and which stock is in front of you: "show me the options chain for this", "what's Nvidia's market cap", "pull this up on Finviz".

It only opens pages. Nothing here buys or sells.
"""

import re
from urllib.parse import parse_qs, quote, unquote, urlencode

import companies
import sounds

CHARTS = "https://www.tradingview.com/chart"
IN_THE_ADDRESS = re.compile(  # sites whose address says which one you're on
    r"finance\.yahoo\.com/quote/([^/?#]+)|finviz\.com/(?:quote|stock)(?:\.ashx)?\?(?:[^#]*&)?t=([\w.\-]+)|barchart\.com/(?:stocks|etfs-funds|futures)/quotes/([^/?#|]+)|stockanalysis\.com/(?:stocks|etf)/([\w.\-]+)|"
    r"tradingview\.com/symbols/(?:[A-Z_]+-)?([\w.!]+)|google\.com/finance/(?:beta/)?quote/([\w.\-]+)|cnbc\.com/quotes/([\w.\-]+)|marketwatch\.com/investing/(?:stock|fund)/([\w.\-]+)|seekingalpha\.com/symbol/([\w.\-]+)|"
    r"nasdaq\.com/market-activity/(?:stocks|etf)/([\w.\-]+)|stocktwits\.com/symbol/([\w.\-]+)|morningstar\.com/(?:stocks|etfs)/\w+/([\w.\-]+)|bloomberg\.com/quote/([\w.\-]+)|tipranks\.com/(?:stocks|etf)/([\w.\-]+)|"
    r"etfdb\.com/etf/([A-Za-z]+)|innovatoretfs\.com/etf/?\?ticker=([A-Za-z]+)", re.I)
ON_THE_TAB = re.compile(r"^\W*([A-Z0-9][A-Z0-9.!/&_\-]{0,24}) \u2212?-?[\d,]+(?:\.\d+)?(?:\s|$)")  # TradingView names the tab "NVDA 187.54 ▲ +1.2%"


def in_front(front):
    """The ticker you're looking at, "" if there isn't one. On TradingView the tab's name is right even after you change the chart yourself."""
    page = front.get("page") or ""
    if page.startswith(CHARTS):
        asked = parse_qs(page.partition("?")[2]).get("symbol", [""])[0]
        shown = ON_THE_TAB.match(front.get("title") or "")
        return asked if not shown or asked.split(":")[-1] == shown[1] else shown[1]
    match = IN_THE_ADDRESS.search(page)
    return unquote(next(found for found in match.groups() if found)).upper() if match else ""


YAHOO = {
    "SPX": "^SPX", "US500": "^SPX", "NDX": "^NDX", "US100": "^NDX", "VIX": "^VIX", "DJI": "^DJI", "US30": "^DJI", "RUT": "^RUT", "IXIC": "^IXIC", "US10Y": "^TNX", "US30Y": "^TYX", "US05Y": "^FVX", "DXY": "DX-Y.NYB", "USOIL": "CL=F", "UKOIL": "BZ=F",
}
NOT_SHARES = re.compile(r"!|/|^(?:FX|FX_IDC|OANDA|TVC|SP|DJ|CBOE|CRYPTO|CRYPTOCAP|COINBASE|BINANCE|BITSTAMP|KRAKEN|USI|FRED|ECONOMICS|CAPITALCOM|INDEX|CME|CME_MINI|COMEX|NYMEX|CBOT|CBOT_MINI|COMEX_MINI|NYMEX_MINI|CBOT_MICRO):|^(?:NASDAQ:(?:NDX|IXIC|SOX)|\^.*|.*=[FX]|(?:BTC|ETH|SOL|XRP|DOGE|ADA|LTC|BNB)-?USDT?|" + "|".join(YAHOO) + r")$")


def shares(symbol):
    """True for a company or a fund. An index, a future or a coin has no balance sheet."""
    return bool(symbol) and not NOT_SHARES.search(symbol.upper())


def on_yahoo(symbol):
    """What Yahoo Finance calls it: "CME_MINI:MNQ1!" is "MNQ=F" there, and "BRK.B" is "BRK-B"."""
    name = symbol.upper().split(":")[-1]
    coin = re.fullmatch(r"(BTC|ETH|SOL|XRP|DOGE|ADA|LTC|BNB)-?USDT?", name)
    future = re.fullmatch(r"([A-Z]{1,4}?|M2K|6[A-Z]|[A-Z]\d?[A-Z])\d!", name)
    if symbol.upper() in ("TVC:GOLD", "TVC:SILVER"):
        return {"GOLD": "GC=F", "SILVER": "SI=F"}[name]
    return YAHOO.get(name) or (f"{coin[1]}-USD" if coin else f"{future[1]}=F" if future else name.replace(".", "-"))


MARKETS = {  # what the news calls what a chart without a company behind it shows
    "MNQ NQ": "Nasdaq futures", "MES ES": "S&P 500 futures", "M2K RTY": "Russell 2000 futures", "MYM YM": "Dow futures", "MCL CL USOIL": "oil prices", "BZ UKOIL": "Brent crude", "MGC GC GOLD XAUUSD": "gold prices", "SIL SI SILVER XAGUSD": "silver prices",
    "HG MHG COPPER": "copper prices", "NG MNG NATURALGAS": "natural gas prices", "ZB ZN ZF ZT UB US10Y US30Y US05Y US02Y": "Treasury yields", "SPX US500": "S&P 500", "NDX US100": "Nasdaq 100", "IXIC": "Nasdaq", "DJI US30": "Dow Jones", "RUT US2000": "Russell 2000", "VIX": "VIX",
    "DXY DX": "US dollar", "ZC": "corn prices", "ZW": "wheat prices", "ZS": "soybean prices", "6E EURUSD": "euro dollar", "6J USDJPY": "Japanese yen", "6B GBPUSD": "British pound", "BTCUSD BTCUSDT BTC MBT": "bitcoin", "ETHUSD ETHUSDT ETH MET": "ethereum", "SOLUSD SOLUSDT": "solana",
}


def market_name(symbol):
    name = re.sub(r"\d!$", "", symbol.upper().split(":")[-1])
    return next((called for names, called in MARKETS.items() if name in names.split()), "")


# ---------------------------------------------------------------- what you can ask for

PE = r"(?:forward |trailing )?p(?:[\s./\-]{0,2}| ?slash ?)e\.?(?: ratios?| multiples?)?"
K = r"[\s\-]?"
PAGES = [  # what you'd call it, the page it's on, and True if the words alone are enough while you're looking at a stock
    (rf"options? chains?|(?:the )?chain|calls and puts|puts and calls|option(?:s)? prices", "options", True),
    (r"options|calls|puts", "options", False),
    (r"(?:the )?(?:options? )?(?:greeks|greets|creeks)|(?:option(?:s)? )?(?:implied vol(?:atility)?|i\.?v\.?)(?: (?:rank|percentile))?", "greeks", True),
    (rf"(?:(?:latest|last|most recent|newest|recent|sec) )*(?:sec )?(?P<form>(?:10|ten){K}k|(?:10|ten){K}q|(?:8|eight){K}k|(?:def )?(?:14|fourteen){K}a|s{K}(?:1|one)|13{K}[fdg]|annual reports?|quarterly reports?|proxy(?: statements?)?|prospectus|sec filings?|filings?)s?", "filings", True),
    (r"balance sheets?|(?:total |net )?(?:debt|assets|liabilities)|cash on hand|cash position|debt load", "balance-sheet", True),
    (r"(?:free |operating )?cash ?flows?(?: statements?)?", "cash-flow", True),
    (r"(?:company )?financials(?: statements?)?|financial statements?|income statements?|(?:(?:annual|quarterly|total|last quarter's|this quarter's) )?(?:revenues?|net income|earnings per share|e\.?p\.?s\.?|ebitda|gross profits?|operating income)|profit and loss|p ?(?:&|and) ?l statement", "financials", True),
    (r"sales|profits?", "financials", False),
    (r"(?:(?:biggest|largest|top|major|main) )*holdings", "holdings", True),
    (r"expense ratios?|(?:fund )?fees?", "summary", True),
    (r"insider (?:trades|trading|transactions|buying|selling|buys|sells|activity|sales|purchases)|insiders", "insider-transactions", True),
    (r"(?:(?:biggest|largest|top|major|institutional|main) )*(?:share ?holders|holders|owners)|institutional (?:ownership|investors|holdings)|(?:(?:biggest|largest|top|major|main) )+investors|ownership", "holders", True),
    (r"(?:analysts?'?s? |wall street )?(?:price targets?|estimates|recommendations?|consensus|upgrades(?: and downgrades)?|downgrades)|analysts?'?s? (?:ratings?|opinions?|coverage|forecasts?)|analysts|(?:buy|stock) ratings?", "analysis", True),
    (r"ratings?|targets?|forecasts?", "analysis", False),
    (r"(?:company|business) (?:profile|overview|description|summary)", "profile", False),
    (r"(?:historical|past|old) (?:prices?|data)|price history", "history", True),
    (rf"(?:key |main |basic )?(?:fundamentals?|statistics|stats|valuations?)|key (?:numbers|metrics|ratios)|market ?cap(?:itali[sz]ation)?s?|{PE}|p\.?e\.?g\.?(?: ratio)?|price to (?:earnings|sales|book|cash flow)(?: ratio)?|beta|(?:public )?float|short (?:interest|float|ratio|percentage|squeeze data)|"
     r"shares (?:outstanding|short|shorted)|(?:dividends?|dividend yield)(?: history)?|payout ratio|(?:52|fifty[\s-]two)[\s-]week (?:highs?|lows?|range)|book value|enterprise value|e\.?v\.? to ebitda|(?:profit|gross|operating) margins?|return on equity|r\.?o\.?[ea]\.?|debt to equity(?: ratio)?|average volume", "key-statistics", True),
    (r"stock news|company news|(?:latest|recent|breaking) news|news|headlines", "news", False),
]
FORMS = {"10k": "10-K", "tenk": "10-K", "annualreport": "10-K", "annualreports": "10-K", "10q": "10-Q", "tenq": "10-Q", "quarterlyreport": "10-Q", "quarterlyreports": "10-Q", "8k": "8-K", "eightk": "8-K", "s1": "S-1", "sone": "S-1", "13f": "13F-HR", "13d": "SC 13D", "13g": "SC 13G", "prospectus": "424B"}
SITES = {
    r"yahoo(?: finance)?": "https://finance.yahoo.com/quote/{yahoo}/", r"(?:f|th)[ie]n ?[vbdf]r?[ieay]+(?:z|s|se|ze|'s|zz|sh)": "https://finviz.com/quote.ashx?t={name}", r"bar ?chart(?:\.com)?": "https://www.barchart.com/stocks/quotes/{name}/overview", r"stock ?analysis(?:\.com)?": "https://stockanalysis.com/{kind}/{low}/",
    r"stock ?twits": "https://stocktwits.com/symbol/{name}", r"seeking alpha": "https://seekingalpha.com/symbol/{name}", r"google finance": "https://www.google.com/finance?q={name}", r"market ?watch": "https://www.marketwatch.com/investing/stock/{low}", r"cnbc": "https://www.cnbc.com/quotes/{name}",
    r"(?:the )?nasdaq(?:'s)?(?:\.com| website| site)": "https://www.nasdaq.com/market-activity/stocks/{low}", r"tip ?ranks": "https://www.tipranks.com/stocks/{low}/forecast", r"morning ?star": "https://www.morningstar.com/search?query={name}", r"twitter|x": "https://x.com/search?q=%24{name}", r"reddit": "https://www.reddit.com/search/?q={name}+stock",
    r"(?:the )?(?:sec|s\.e\.c\.)(?:'s)?(?: website| site)?|edgar": "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={name}&type=&dateb=&owner=include&count=40",
}
ONE = r"(?:stock|ticker|company|one|name|etf|e\.t\.f\.?|fund|symbol|chart|business|position|share|shares)"
THIS = rf"(?:(?:this|that|the) {ONE}|this|that|it|them|they|these guys|this thing)"
OWN = rf"(?:its|their|it's|(?:this|that|the) (?:{ONE}|thing)(?:'s|s'))"
SHOW = r"(?:(?:can|could|would|will) you |please |hey |i (?:want|need) to |let me |let's |go ahead and |just |now )*(?:pull (?:me )?up|bring (?:me )?up|show me|open(?: up)?|go (?:over )?to|take me to|see|view|find(?: me)?|give me|get me|get|check(?: out)?|look (?:up|at)|load|put up)"
WHATS = r"(?:(?:hey |so |and |can you |could you |please |tell me |do you know )*(?:what(?:'s|s| is| are| was|'re)|who(?:'s| is| are|'re)|how(?:'s| is| are| high is| low is| big is| much is| good is)|tell me|check|look up|any|is there any|are there any|do you see any))"
AFTER = r"(?: (?:page|pages|section|tab|info|information|data|table|right now|now|today|at|looking like|look like|these days|currently|please|for me|real quick|like))*"
QUESTION = re.compile(r"^(?:so |and |hey |well |ok(?:ay)? )*(?:what|who|how|when|where|why|is|are|does|do|did|has|have|any|tell me)\b", re.I)


AND_ITS = re.compile(  # there has to be a word like "and" or "it", or "news" and "options" could be anything
    rf"(?=.*\b(?:and|now|also|then|what about|how about|on|its|their)\b)(?:(?:and|now|also|ok|okay|so|then)[\s,]+)*(?:(?:what|how) about )?(?:(?:the|any|{OWN}) )?(?P<x>\S.*?)(?: (?:on|for|about|of|behind) (?:{THIS}))?{AFTER}", re.I)


def full(pattern, text):
    return re.fullmatch(pattern, text, re.I)


def page_of(symbol, page, form=None):
    """The address of one of a stock's pages, or None if it doesn't have one."""
    name = symbol.upper().split(":")[-1]
    if page == "news" and not shares(symbol):
        return "https://www.google.com/search?" + urlencode({"q": market_name(symbol), "tbm": "nws"}) if market_name(symbol) else None
    if page == "options":
        return f"https://finance.yahoo.com/quote/{quote(on_yahoo(symbol))}/options/" if shares(symbol) or on_yahoo(symbol) in ("^SPX", "^NDX", "^VIX", "^RUT") else None
    if not shares(symbol):
        return None
    if page == "greeks":
        return f"https://www.barchart.com/stocks/quotes/{quote(name)}/volatility-greeks"
    fund = name in companies.funds()
    if page == "holdings" and not fund:  # what a company owns, from what it files each quarter
        return "https://www.google.com/search?" + urlencode({"q": f"{companies.name_of(symbol) or name} 13F stock holdings"})
    if fund and page in ("key-statistics", "summary"):  # a fund's numbers are on its first page
        return f"https://finance.yahoo.com/quote/{quote(on_yahoo(symbol))}/"
    if (page in ("holdings", "summary")) != fund and page in ("holdings", "summary", "financials", "balance-sheet", "cash-flow", "analysis", "insider-transactions"):
        return None
    if page == "filings":
        kind = FORMS.get(re.sub(r"[\s\-]|s$", "", (form or "").lower()), "")
        return "https://www.sec.gov/cgi-bin/browse-edgar?" + urlencode({"action": "getcompany", "CIK": name, "type": kind, "dateb": "", "owner": "include", "count": 40})
    return f"https://finance.yahoo.com/quote/{quote(on_yahoo(symbol))}/{page}/"


A_MONTH = r"(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)"
RUNS_IT = [  # buffer funds are named for the month they start over: PJAN is Innovator's, FJAN is First Trust's
    (re.compile(rf"(?:[BPUNKEITZ]{A_MONTH}|BALT|BUFF|BUFB|BSTP|PSTP)"), "https://www.innovatoretfs.com/etf/?ticker={low}"),
    (re.compile(rf"(?:[FDGXQ]{A_MONTH}|BUFR|BUFD|BUFQ|BUFZ)"), "https://www.ftportfolios.com/Retail/Etf/EtfSummary.aspx?Ticker={name}"),
]
FUND_ON = re.compile(r"https://(?:www\.)?(?:innovatoretfs\.com/etf|ftportfolios\.com/retail/etf/etfsummary\.aspx)/?\?ticker=([a-z]{3,5})\b", re.I)  # one fund's own page
A_CAP = r"(?:(?:remaining|current|starting|upside|fund|net|gross|new|latest|today's) )*(?:caps?|buffers?|downside(?: before(?: the)? buffer)?|outcome period|reset(?: date)?|rebalance(?: date)?|room to run)(?: (?:remaining|left|and buffer|and cap|and the buffer|or buffer))*"
HAS_LEFT = r"(?: (?:is |are )?(?:left|remaining|there|available)| does (?:it|this) have(?: left)?| (?:do|does|is) (?:we|i) (?:have|got)(?: left)?)*"


LETTERS = {"B": "bee", "P": "pee", "U": "you", "F": "eff", "D": "dee", "G": "gee", "K": "kay", "N": "en", "I": "eye", "E": "ee", "T": "tee", "X": "ex", "Z": "zee", "Q": "cue"}  # how the first letter of a buffer fund sounds
FIRST = {"B": "b|be|bee", "P": "p|pee|pea", "U": "u|you", "F": "f|eff|ef", "D": "d|dee", "G": "g|gee|ge", "K": "k|kay", "N": "n|en", "I": "i|eye", "E": "e|ee", "T": "t|tee|tea", "X": "x|ex", "Z": "z|zee", "Q": "q|cue|queue"}
MONTHS = {"JAN": "jan|january|john|jon|jen|gen|jann?e?", "FEB": "feb|february", "MAR": "mar|march", "APR": "apr|april", "MAY": "may", "JUN": "jun|june", "JUL": "jul|july", "AUG": "aug|august", "SEP": "sep|sept|september", "OCT": "oct|october", "NOV": "nov|november", "DEC": "dec|december|deck"}
OTHER_FUNDS = {"BUFR": r"b\W?u\W?f\W?r|buffer|buffers|uber|buffalo|puffer|buff ?r|buff are", "BUFD": r"b\W?u\W?f\W?d|buffed|buff ?(?:d|dee)|buff the", "BUFQ": r"b\W?u\W?f\W?q|buff ?(?:q|cue|queue)", "BUFF": r"b\W?u\W?f\W?f|buff", "BALT": r"b\W?a\W?l\W?t|bolts?|both|balls?|bald|bald ?t|bought|vault|baltic"}
CAPPED = re.compile(r"\b(?:debt|rents?|pay|tax\w*|salt|loans?|gains?|loss\w*|income|fees?|spending|deduct\w*|benefits?|contribut\w*|withdraw\w*|match\w*|bonus|salar\w*|wages?|carbon|emissions?|rates?|interest|growth|prices?|premiums?|medicare|insurance|damages|liability|ira|401|card|mortgage|bottle|hat|pen)\b")  # other things with a cap on them
SPOKEN = {}  # how each month-named fund sounds, worked out the first time it's needed


def fund_by_ear(said, for_sure=False):
    """"P. Jan", "you, John", "a fog" and "Pinoff" are PJAN, UJAN, FAUG and PNOV. for_sure is when only a buffer fund makes sense there, like after "the cap on"."""
    plain = re.sub(r"[^a-z ]", " ", said.lower())
    plain = re.sub(r"^(?:the|a chart of|my) (?=\w+ \w)", "", re.sub(r"\s+", " ", plain).strip())
    known = lambda name: name if companies.is_ticker(name) or name in companies.funds() else None
    if re.fullmatch(rf"(?:the )?(?:{'|'.join(MONTHS.values())})", plain):
        return None  # "the cap on April" could be any of them
    for letter, ways in FIRST.items():
        for month, names in MONTHS.items():
            if re.fullmatch(rf"(?:{ways}) ?(?:{names})", plain) or re.fullmatch(rf"{letter}{month}", plain.replace(" ", ""), re.I):
                return known(letter + month) if for_sure or not re.match(r"(?:you|be|i|ge|if) ?(?:may|march|dec|gen|jen)\b", plain) else None  # "you may"
    if not for_sure or not plain:
        return None
    other = next((name for name, ways in OTHER_FUNDS.items() if re.fullmatch(ways, plain)), None)
    if other:
        return other
    vowel_gone = re.fullmatch(r"([bpufdgkneitxzq]) ?j ?n", plain)  # "P J A N" spelled out comes back as "PJN"
    if vowel_gone:
        return known(vowel_gone[1].upper() + "JAN")
    if not SPOKEN:
        for letter, name in LETTERS.items():
            for month, names in MONTHS.items():
                if known(letter + month):
                    SPOKEN[letter + month] = {sounds.sounds(f"{name} {way}") for way in names.split("|") if way not in ("apr", "mar", "jun", "jul")}
    heard, ranked = sounds.sounds(plain), []
    if len(heard) < 3 or CAPPED.search(plain):
        return None  # "the cap on the debt" is none of them
    for name, ways in SPOKEN.items():
        away = min(sounds.distance(heard, way, 99) / max(len(heard), len(way)) for way in ways)
        same_letter = plain[0].upper() == name[0] or name[0] == "F" and re.match(r"(?:a|e|i) ?f", plain) or name[0] == "U" and plain.startswith(("y", "eu"))
        ranked.append((away - (0.06 if same_letter else 0) - (0.03 if name[0] in "BPUFDG" else 0), name))
    ranked.sort()
    return ranked[0][1] if ranked[0][0] <= 0.22 and ranked[1][0] - ranked[0][0] >= 0.03 else None


def fund_name(symbol):
    """How you'd say a buffer fund's ticker: "P-Jan" for PJAN, "BUFR" for BUFR. None for anything else."""
    name = (symbol or "").upper().split(":")[-1]
    if name in OTHER_FUNDS:
        return name
    return f"{name[0]}-{'Sept' if name[1:] == 'SEP' else name[1:].capitalize()}" if len(name) == 4 and name[0] in LETTERS and name[1:] in MONTHS and fund_page(name) else None


def fund_page(symbol):
    """The page with a buffer fund's cap and buffer on it, or None if it isn't one."""
    name = (symbol or "").upper().split(":")[-1]
    return next((page.format(name=name, low=name.lower()) for names, page in RUNS_IT if names.fullmatch(name)), None) if companies.is_ticker(name) or name in companies.funds() else None


def buffer_funds(text, which):
    """"What's the cap on PJAN?", "how much buffer does FJAN have left", "pull up the Innovator page for this"."""
    if full(rf"(?:{SHOW}|{WHATS}) (?:the |this week's |innovator's |innovator )*(?:defined outcome )?(?:weekly )?rate sheets?{AFTER}", text):
        return "url", "https://www.innovatoretfs.com/pdf/defined_outcome_weekly_rate_sheet.pdf"
    if full(rf"(?:{SHOW}|use) (?:the |innovator's |innovator )*(?:defined outcome |outcome |buffer )?timing tool{AFTER}", text):
        return "url", "https://innovatoretfs.com/define/timingtool"
    for match in (
        full(rf"(?:(?:{WHATS}|{SHOW}) )?(?:the )?{A_CAP} (?:on|for|of|in|with) (?P<w>\S.{{0,30}}?){AFTER}", text),
        full(rf"(?:(?:{WHATS}|{SHOW}) )?(?P<w>\S.{{0,30}}?)(?:'s|s')? {A_CAP}(?: (?:at|now|right now|today))*", text),
        full(rf"how much (?:more )?(?:cap|buffer|upside|downside|room)(?: (?:is|does|do|can|has|have))?(?: (?:left|remaining))?(?: (?:on|in|for|with))? (?P<w>\S.{{0,30}}?)(?: (?:have|has|got|get|run))?(?: (?:left|remaining|to run|to go))?{AFTER}", text),
        full(rf"when(?:'s| is| does| do| will) (?P<w>\S.{{0,30}}?)(?:'s)? (?:reset|rebalance|roll(?: over)?|start over|end its outcome period|outcome period (?:end|over|up|reset))(?: (?:next|again))?", text),
        full(rf"{SHOW} (?:the )?(?:(?:innovator|first trust|fund|issuer|etf|product)(?:'s)?(?: etfs?)? )+(?:web ?page|page|site|website|fact ?sheet) (?:for|on|of) (?P<w>\S.{{0,30}}?){AFTER}", text),
        full(rf"(?:pull|bring|put|look|open) (?P<w>\S.{{0,30}}?) up (?:on|at) (?:the )?(?:innovator|first trust)(?:'s)?(?: etfs?)?(?: (?:web ?site|site|page))?{AFTER}", text),
        full(rf"{SHOW} (?P<w>\S.{{0,30}}?)(?:'s)? (?:(?:innovator|first trust|fund|issuer|product) (?:web ?page|page|site|fact ?sheet)|(?:on|at) (?:innovator|first trust)(?:'s)?(?: etfs?)?(?: (?:web ?site|site|page))?){AFTER}", text)
    ):
        page = match and (fund_page(which(match["w"])) or not which(match["w"]) and fund_page(fund_by_ear(match["w"], for_sure=True)))
        if page:
            return "url", page
    alone = full(rf"(?:(?:{WHATS}|{SHOW}) )?(?:the |its |my )?{A_CAP}(?: (?:at|now|right now|today|on here|here))*|how much (?:more )?(?:cap|buffer|upside|downside|room)(?: (?:is|are))?(?: there)?(?: (?:left|remaining))(?: (?:here|now|on here))?", text)
    page = alone and fund_page(which("this"))  # "what's the cap?" while you're looking at one
    return ("url", page) if page else None


def on_site(symbol, site):
    """A stock's page on a site you name: "pull this up on Finviz"."""
    if not shares(symbol) and not re.search(r"yahoo", site, re.I):
        return None
    where = next(address for name, address in SITES.items() if full(name, site))
    name = symbol.upper().split(":")[-1]
    return where.format(name=quote(name), low=quote(name.lower()), yahoo=quote(on_yahoo(symbol)), kind="stocks")


def and_its(text, front):
    """"What about earnings?", "and the news on it", "and the options", with a chart in front of you."""
    here, more = in_front(front), AND_ITS.fullmatch(text.replace("\u2019", "'").strip(" ,.?!"))
    if not here or not more:
        return None
    if shares(here) and full(r"(?:latest |last |recent |next )?earnings(?: dates?| reports?| results?| calls?)?", more["x"]):
        latest = re.search(r"latest|last|recent|results", more["x"], re.I)
        ticker = here.split(":")[-1]
        return "url", "https://www.google.com/search?" + urlencode({"q": f"{companies.name_of(here) or companies.name_of(ticker) or ticker} latest earnings results" if latest else f"{ticker} next earnings date"})
    for words, page, _ in PAGES:
        thing = full(rf"(?P<t>{words})", more["x"])
        address = thing and page_of(here, page, thing.groupdict().get("form"))
        if address:
            return "url", address
    return None


def about(text, front, market, in_claude=False):
    """("url", page) when you ask for something about a stock. market(name) is the ticker something is the name of, or None."""
    text = re.sub(r"\b(this|that|it) upon\b", r"\1 up on", text.replace("\u2019", "'").strip(" ,.?!"), flags=re.I)
    if len(text.split()) > 16:
        return None
    here = in_front(front)

    def which(said):
        said = re.sub(r"^(?:for|on|of|about|in|at|with) ", "", (said or "").strip(), flags=re.I)
        if not said or full(rf"{THIS}|{OWN}", said):
            return here
        if re.search(r"\b(?:etfs|funds|stocks|companies|names|tickers|bonds|options)$", said, re.I):
            return None  # "buffer ETFs" are a kind, not one
        return market(re.sub(rf"(?:'s|s')$| (?:stock|shares|the stock|the company)$", "", re.sub(r"^the ", "", said, flags=re.I), flags=re.I))

    asking = bool(QUESTION.match(text))
    if asking and in_claude:
        return None  # in Claude's window a question is for Claude
    fund = buffer_funds(text, which)
    if fund:
        return fund
    sites = "|".join(SITES)
    match = full(rf"(?:{SHOW}|(?:(?:can|could|would) you |please |hey |just |now )*(?:look|lift|pull|bring|search|put|get|throw)) (?P<w>{THIS}|\S.{{0,40}}?)(?: up)? (?:on|in|at|using|with|over on|to) (?P<s>{sites})(?: (?:for me|please|now|real quick))*", text) or full(rf"(?P<w>{THIS}|\S.{{0,40}}?) on (?P<s>{sites})", text) or full(
        rf"(?:what does|what do|what are|what's|show me what|see what) (?P<s>{sites}|people on (?:twitter|x|reddit|stock ?twits)) (?:have to say|say|says|saying|got|have|show)(?: (?:about|on|for) (?P<w>.+))?", text)
    match = match or full(rf"(?:{SHOW}|search|look on|look through) (?P<s>{sites}) for (?P<w>{THIS}|\S.{{0,30}}?)(?: (?:for me|please|now|real quick))*", text)
    if match and len(match["w"] or "") < 42:
        symbol = which(match["w"])
        page = symbol and on_site(symbol, re.sub(r"^people on ", "", match["s"], flags=re.I))
        if page:
            return "url", page
    match = None if in_claude else full(rf"{SHOW} (?P<w>\S.{{0,40}}?)(?:'s|s') (?:(?:latest|last|recent|most recent|quarterly|new|this|quarter's) )*(?:earnings(?: (?:report|results|release|numbers|call))?|results|quarter){AFTER}", text)
    symbol = match and (here if full(OWN, match["w"] + "'s") else which(match["w"]))
    if symbol and shares(symbol):  # "show me Apple's earnings"
        return "url", "https://www.google.com/search?" + urlencode({"q": f"{companies.name_of(symbol) or symbol.split(':')[-1]} latest earnings results"})
    more = not in_claude and and_its(text, front)
    if more:
        return more
    for words, page, enough in PAGES:
        thing = rf"(?P<t>{words})"
        by_name = (
            full(rf"(?:{SHOW}|{WHATS})(?: me)? (?:(?:the|any|some|all the|{OWN}) )?{thing}{AFTER} (?P<w>(?:for|on|of|about|in|at|with) .{{2,40}}?){AFTER}", text)
            or enough and full(rf"(?:the )?{thing} (?P<w>(?:for|on|of) .{{2,40}}?){AFTER}", text)
            or full(rf"(?:{SHOW}|{WHATS})(?: me)? (?:the )?(?P<w>\S.{{0,40}}?(?:'s|s')?)(?: his| is)? {thing}{AFTER}", text)
            or page != "news" and full(rf"(?:the )?(?P<w>\S.{{0,30}}?(?:'s|s')?) {thing}{AFTER}", text)
        )
        if by_name and page == "holdings" and (re.search(r"\b(?:charts?|graphs?|stock)\b", text, re.I) or not re.search(r"(?:'s|s')$|^(?:for|on|of|about|in) ", by_name["w"], re.I) and which(f"{by_name['w']} {by_name['t']}")):
            by_name = None  # "Booking Holdings" is the company
        if by_name and page == "news" and not re.search(r"(?:'s|s')$|^(?:for|on|of|about) ", by_name["w"], re.I):
            by_name = None  # "Fox News" and "Yahoo News" are places of their own
        if by_name:
            whose = by_name["w"].strip()
            symbol = here if full(OWN, whose) else which(whose)
            address = symbol and not (full(r"(?:the|my|your|some|any|more|his|her|our|a|an|new|other|different)", whose)) and page_of(symbol, page, by_name.groupdict().get("form"))
            if address:
                return "url", address
        if here and (enough or full(rf"(?:{SHOW}|{WHATS})(?: me)? {OWN} {words}{AFTER}", text)):
            alone = full(rf"{SHOW}(?: me)? (?:(?:the|any|{OWN}) )?{thing}{AFTER}", text) or full(rf"{WHATS}(?: me)? (?:the|any|{OWN}) {thing}{AFTER}", text)  # "what is short interest" wants it explained
            alone = alone or enough and full(rf"(?:(?:or|are|and|the|its|their) )*{thing}", text)  # "options chain", and "or the top holders" for "who're the top holders"
            address = alone and page_of(here, page, alone.groupdict().get("form"))
            if address:
                return "url", address
    return in_other_words(text, here, which)


SAID = [  # things people ask without naming the page
    (r"what(?:'s| is) (?:the )?(?:latest|newest|new)(?: news)?(?: (?:on|with|about|for))? (?P<w>.{1,40}?)", "news"),
    (rf"(?:so |and )*what (?:does|do|is|are) (?P<w>{THIS}|\S.{{0,40}}?)(?: (?:actually|even|really|company))* (?:do|does|make|sell|even)|(?:so |and )*what (?:kind|type|sort) of (?:company|business|stock) is (?P<w2>.+?)|what(?:'s| is) this (?:company|stock|ticker)", "profile"),
    (r"(?:does|do) (?P<w>.{1,40}?) (?:pay|have|give|offer)(?: (?:out|you))?(?: (?:a|any))? (?:dividends?|yield)|how much (?:does|do) (?P<w2>.{1,40}?) pay(?: out)?(?: in dividends)?|what (?:does|do) (?P<w3>.{1,40}?) yield", "key-statistics"),
    (r"(?:how big|how large|how much|what) is (?P<w>.{1,40}?)(?: company)? worth|how big (?:of a company )?is (?P<w2>.{1,40}?)|is (?P<w3>.{1,40}?) (?:heavily |really |highly )?(?:shorted|overvalued|undervalued|expensive|cheap)(?: right now)?|how (?:much of|shorted|heavily shorted)(?: is)? (?P<w4>.{1,40}?)(?: is)?(?: (?:shorted|short))?", "key-statistics"),
    (r"(?:what (?:do|are|did)|how do) (?:the )?analysts? (?:thinking|think|saying|say|feeling|feel|expecting|expect|rating|rate)(?: (?:about|on|of|from|for))? (?P<w>.{1,40}?)|(?:is|are) (?P<w2>.{1,40}?) (?:a |rated a? ?)(?:strong )?(?:buy|sell|hold)(?: according to analysts| by analysts)", "analysis"),
    (r"what(?:'s| is| are| stocks are)? (?:all )?(?:in|inside|inside of) (?P<w>.{1,40}?)|what (?:stocks |companies )?(?:does|do) (?P<w2>.{1,40}?) (?:hold|own|invest in|track|have in it)", "holdings"),
    (r"who (?:owns|holds|has) (?:the )?most (?:of )?(?P<w>.{1,40}?)|who(?:'s| is| are) (?:the )?(?:biggest|largest|top) (?:owners?|holders?|shareholders?)(?: (?:of|in) (?P<w2>.{1,40}?))?", "holders"),
    (r"(?:are|is|have|has) (?:any )?insiders? (?:been )?(?:buying|selling|buy|sell)(?: ?(?P<w>.{1,40}?))?|who(?:'s| is) been (?:buying|selling) (?P<w2>.{1,40}?)", "insider-transactions"),
    (r"how much (?:debt|cash) (?:does|do) (?P<w>.{1,40}?) have|(?:does|do) (?P<w2>.{1,40}?) have (?:a lot of|much|any) debt", "balance-sheet"),
    (r"how much (?:money|revenue|profit)? ?(?:does|do|did) (?P<w>.{1,40}?) (?:make|bring in|earn)(?: (?:a year|last year|this year|last quarter|a quarter))?|(?:is|are) (?P<w2>.{1,40}?) profitable", "financials"),
]


def in_other_words(text, here, which):
    for words, page in SAID:
        match = full(rf"(?:{words}){AFTER}", text)
        if match:
            whose = next((found for found in match.groups() if found), "")
            symbol = which(whose)
            address = symbol and page_of(symbol, page)
            if address:
                return "url", address
    match = full(rf"(?:so |and )*(?:when|what (?:day|time|date))(?:'s|s| is| are| does| do| did| will)?(?: the)?(?: next)? ?(?P<w>{THIS}|{OWN})? ?(?:next |upcoming )?(?:earnings(?: (?:call|report|date|release|day))?|report(?:ing)?(?: (?:earnings|again|next|their earnings))?|announce(?: earnings)?)(?: (?:for|on|of) (?P<w2>{THIS}))?(?: (?:come out|coming out|out|again|next|due|coming up))*{AFTER}", text)
    if match and here and shares(here):
        return "url", "https://www.google.com/search?" + urlencode({"q": f"{here.split(':')[-1]} next earnings date"})
    match = full(rf"(?:so |and )*(?:has|have|did) (?P<w>{THIS}|\S.{{0,30}}?) (?:report(?:ed)?|beat|miss(?:ed)?)(?: (?:earnings|on earnings|their earnings|yet|already|today|this week|last night|estimates|expectations))*|(?:so |and )*how(?:'d| did| were| was| are|'re)? (?P<w2>{OWN}|\S.{{0,30}}?(?:'s|s')) (?:earnings|quarter|report|results)(?: (?:go|look|do|turn out|come out|come in|last quarter|this quarter|yesterday|last night|today))*|(?:so |and )*how did (?P<w3>{THIS}|\S.{{0,30}}?) do (?:on|with|for|in) (?:earnings|the quarter|its earnings|their earnings)(?: .{{0,20}})?", text)
    whose = match and next((found for found in match.groups() if found), "")
    symbol = whose and (here if full(OWN, whose) else which(whose))
    if symbol and shares(symbol):
        return "url", "https://www.google.com/search?" + urlencode({"q": f"{symbol.split(':')[-1]} earnings results"})
    match = full(rf"(?:{SHOW}) (?:(?:the|{OWN}) )?(?:next )?earnings(?: (?:date|call|report|results|numbers))?(?: (?:for|on|of) {THIS}){{0,1}}{AFTER}", text)
    if match and here and shares(here) and re.search(rf"\b(?:for|on|of) {THIS}|\b{OWN}\b|earnings (?:date|call|report|results|numbers)", text, re.I):
        return "url", "https://www.google.com/search?" + urlencode({"q": f"{here.split(':')[-1]} earnings"})
    return None


# ---------------------------------------------------------------- questions for Claude about what you're looking at

LOOKS_LIKE = re.compile(  # it takes seeing the chart: a picture goes along
    r"^(?:(?:so|and|hey|ok(?:ay)?|well|claude|now)[\s,]+)*(?:(?:do you think|don't you think|would you say|tell me if|can you tell(?: me)? if|you think) )?(?:"
    r"what(?:'s|s| is) (?:it|this|price|the price) (?:doing|at|trading at)(?: (?:right )?now| today)?|"
    r"(?:is|was|would|does) (?:this|that|it|here|now|right here)(?: (?:be|look like))? (?:a |an |the )?(?:(?:good|bad|decent|solid|right|clean|nice|valid|safe|great|terrible|better) )?(?:entry|exit|spot|setup|place to (?:buy|sell|get|enter|add|exit|take).*|time to (?:buy|sell|get in|get out|enter|exit|add|take).*|dip|pullback|fake ?out|trap)\b.*|"
    r"(?:do|did|can) you (?:see|notice|spot) (?:a|an|any|anything)\b(?!.*\b(?:e-?mails?|messages?|texts?|files?|errors?|typos?|mistakes?|words?)\b).*|(?:do|did|can) you (?:see|notice|spot) (?:the|that|this) .{0,24}\b(?:gap|volume|candles?|levels?|lines?|wick|divergence|trend|support|resistance|set ?up|pattern|flag|wedge|top|bottom|move|spike|drop|breakout)\b.*|compare (?:this|it|today) (?:to|with|against) (?:yesterday|last (?:week|month|night|friday)|earlier|this morning|the (?:last|previous|prior) .*)|"
    r"(?:is|are|did|does|has|will) (?:it|this|that|price|the price|we|they)\b.{0,16}?\b(?:above|below|over|under|near|at|hold(?:ing)?|reclaim(?:ed|ing)?|los(?:e|ing|t)|test(?:ing|ed)?|touch(?:ing|ed)?|hit(?:ting)?|reject(?:ing|ed)?|bounc(?:e|ing|ed))\b.{0,16}?\b(?:vwap|emas?|smas?|moving averages?|(?:200|100|50|21|20|10|9|8|(?:two |one |a )?hundred|fifty|twenty(?:[\s-]one)?|ten|nine|eight)[\s-]?(?:day|week|period|ema|sma|dma)|(?:yesterday's|last week's|the overnight|the pre-?market|the previous|the prior|the day's|today's)(?: day'?s?)? (?:high|low|close|open)s?)\b.*|"
    r"(?:is|does|do|are|isn't|doesn't|will|has|did) (?:this|it|that|we|the (?:chart|setup|trend|price|market|stock)|price|there)\b.*\b(?:bullish|bearish|bull|bear|flag|pennant|wedge|triangle|head and shoulders|double (?:top|bottom)|cup and handle|breaking (?:out|down)|break ?(?:out|down)|broke(?:n)? (?:out|down)|oversold|overbought|consolidat\w+|revers\w+|trend\w*|support|resistance|divergence|"
    r"look(?:s|ing)? (?:good|bad|weak|strong|like|okay|ok|healthy|toppy|extended|heavy|ugly|clean|messy)|bottom(?:ed|ing)?|topp(?:ed|ing)|pattern|overextended|stretched|chop\w*|rang\w+|gap|squeeze)\b.*|"
    r"where(?:'s|s| is| are|'re| would| do| does| might| should)?\b.*\b(?:support|resistance|supply|demand|key levels?|levels?|trend ?lines?|value area|poc|point of control|order blocks?|liquidity|stops?|gap|breakout|entry|invalidation)\b.*|"
    r"(?:this|that|it)(?:'s| is| looks like| could be| might be) (?:a |an |the )?(?:\w+ )?(?:bottom|top|breakout|breakdown|reversal|bull|bear|flag|trap|pullback|double (?:top|bottom)|head and shoulders)(?: \w+)?|what(?:'s| is) the (?:play|move|trade|call) here|"
    r"(?:(?:what|where|how)(?:'s|s| is| are|'re) (?:the|our)|(?:is|are|did|does|has|have) (?:the|we|it|this|price))\b.{0,20}\b(?:rsi|macd|vwap|stochastics?|emas?|smas?|moving averages?|bollinger bands?|bands|adx|atr|obv|volume profile|histogram|signal line|(?:200|100|50|21|20|10|9|8)[\s-]?(?:day|ema|sma))\b.*|"
    r"how(?:'d| did) (?:it|this|that|we|the (?:stock|market|chart)|price) (?:do|close|finish|trade|perform|hold up|end)\b.{0,40}|"
    r"what(?:'s|s| is| are|'re)?\b.*\b(?:trend|pattern|setup|formation|key levels?|support|resistance|levels|price action|candles?|structure|bias)\b.*|what (?:kind|type|sort) of (?:pattern|candle|setup|formation|flag|day) .*|"
    r"what (?:do you|does claude|would you|would claude) (?:think|see|make)(?: (?:of|about|on|in|here))?(?: (?:this|it|that|the chart|here))?(?: (?:chart|setup|stock|move|one|right now))*|(?:any )?thoughts(?: (?:on|about) (?:this|it|the chart)(?: (?:chart|setup|move|one))?)?|what(?:'s| is) your (?:take|read|opinion|view)(?: (?:on|of) (?:this|it|the chart)(?: (?:chart|setup|one))?)?|"
    r"what(?:'s| is| was| just| the hell| the heck| in the world)* (?:happen(?:ed|ing)|going on)(?: just now| just)?(?: (?:here|there|at \S+(?: \S+)?|with (?:this|that|it)(?: (?:candle|move|spike|drop|wick|thing|one|stock|chart))?|on (?:this|the) chart))+|what (?:was|is|caused|made|triggered|started) (?:that|this|the)(?: (?:big|huge|giant|sudden|last|little|green|red|crazy|massive))* (?:spike|drop|dump|pump|move|candle|wick|pop|dip|crash|jump|bounce|rejection|gap|sell ?off|rally|line|level|box|zone|pullback|squeeze)(?: (?:about|for|from|there|here|down|up))*|"
    r"(?:explain|describe) (?:this|that|the)(?: (?:big|huge|last|sudden|green|red))* (?:move|spike|drop|candle|wick|gap|bounce|rejection|sell ?off|rally|chart|pattern|setup)(?: (?:to me|for me))?|(?:why|how come) (?:did|does|is|has|was) (?:it|this|that|price|the chart) (?:just |suddenly |all of a sudden )?(?:drop|dump|spike|pop|jump|tank|crash|rip|move|gap|bounce|reject|sell off|rall\w+|fall|dropp\w+|dump\w+|spik\w+|pop\w+|ripp\w+|tank\w+|mov\w+|bounc\w+|reject\w+)(?: (?:like that|so (?:much|hard|fast)|just now|there|here|up|down|all of a sudden))*|"
    r"(?:what(?:'s|s| is| was)|where(?:'s| is| was)|give me|tell me) (?:the |today's |yesterday's |this week's |last week's |the overnight |the pre-?market |the previous day's |the prior day's |the session )*(?:high|low|open|close|range|settlement|settle|opening range|midpoint|volume|atr|vwap)s?(?: (?:and|or) (?:the )?(?:high|low|open|close))?(?: (?:of (?:the )?(?:day|week|month|session|this)|of day|today|yesterday|so far|like|at|here|on (?:this|the day|it)|overnight|pre-?market|look(?:ing)? like|doing))*|"
    r"(?:what|where) did (?:it|this|we|price) (?:open|close|top|bottom|start|end)(?: out)?(?: (?:at|today|yesterday|last night|on \w+day|the day))*|how (?:much|far) (?:is|are|has|have) (?:it|this|we)(?: (?:up|down|moved|from the (?:high|low|open)|off (?:the|its) (?:high|low)s?))+(?: (?:today|so far|on the day|this week))*|how(?:'s| is) the volume(?: (?:today|looking|here))*|"
    r"how(?:'s|s| is| does| do)? (?:this|it|that|the (?:chart|setup))(?: (?:chart|setup|one))? (?:look(?:ing)?|doing)(?: (?:to you|like|here|right now|technically))*|should i be (?:worried|concerned)(?: (?:about|here).*)?|read (?:this|the) chart(?: for me)?|walk me through (?:this|the) (?:chart|setup)|analy[sz]e (?:this|it|the chart)|break (?:this|it|the chart) down(?: for me)?"
    r")\W*$", re.I)
ABOUT_IT = re.compile(rf"\b(?:{THIS}|{OWN}|the (?:chart|stock|company|ticker|price|setup|move)|here)\b", re.I)


def looks_like(text, front):
    """True for "is this bullish?" and "where's support?" while a chart is in front of you."""
    return bool((front.get("page") or "").startswith(CHARTS) and len(text.split()) <= 18 and LOOKS_LIKE.match(text.strip()))


ON_ITS_OWN = re.compile(  # with a stock in front of you, these can't be about anything else
    r"^(?:(?:so|and|hey|ok(?:ay)?|well|claude|now|wait|yo)[\s,]+)*(?:(?:do you think|you think|tell me|find out|see|look up)(?: if)? )?(?:should i(?: just)? (?:sell|buy|hold|get (?:out|in)|exit|enter|take (?:profits?|it off)|add|trim|short|wait|close|stay in|cut)\b.{0,40}|(?:is|are) (?:this|it|they|that)? ?(?:\w+ )?(?:over|under)(?:valued|priced|bought|sold)\b.{0,20}|"
    r"what(?:'s| is| are| was| were) (?:the |their |its )?(?:next |latest |main |biggest |average )?(?:catalysts?|bull(?:ish)? case|bear(?:ish)? case|volume|price target|target|analysts?|upside|downside|risks?|float|short interest|beta|story|deal|news|reason|thesis|moat|guidance|outlook)\b.{0,30}|any (?:news|catalysts?|updates?|upgrades?|downgrades?|insider \w+)\b.{0,30}|"
    r"(?:when|what time) (?:do|does|did|are|is) (?:they|it|this) (?:report\w*|announc\w*|split\w*|pay\w*)\b.{0,20}|(?:who|what) (?:owns|runs|started|founded|makes) (?:this|it|them)\b.{0,20}|who(?:'s| is| are) (?:the ceo|their \w+|its \w+|buying|selling)\b.{0,20}|what do (?:they|analysts|people|you) (?:do|make|sell|think)\b.{0,20}|(?:did|has) (?:something|anything) happen(?:ed)?\b.{0,20}|"
    r"(?:what|why)(?:'s| is| just)? (?:happen(?:ed|ing)|going on)(?: (?:today|right now|now|just now|this morning))*|what (?:caused|happened to|drove|moved) (?:that|this|it)\b.{0,20}|(?:why|how come) (?:is|did|was|does|has) (?:it|this|that|price)\b.{0,40}|(?:how|what) (?:did|do|does|is) (?:it|they|this)\b.{0,30}|(?:can|could) (?:it|this) (?:go|get|hit|reach|break|hold)\b.{0,40}|"
    r"(?:how (?:high|low|far) (?:can|could|will) (?:it|this) go)\b.{0,20}|(?:will|would) (?:it|this)\b.{0,40}|is (?:it|this) (?:a|too|still|gonna|going|worth|safe|risky|done|over|time|good|bad)\b.{0,40})\W*$", re.I)


def about_it(text, front):
    """True when a question for Claude is about the stock you're looking at: "why is this down today?"."""
    if in_front(front) and len(text.split()) <= 12 and ON_ITS_OWN.match(text.strip()) and not re.search(r"\b(?:rain\w*|snow\w*|storm\w*|cold|hot|warm|sunny|weather|email|code|file|essay|message|text|homework|answer|question)\b", text, re.I):
        return True
    return bool(in_front(front) and len(text.split()) <= 40 and ABOUT_IT.search(text) and re.search(
        r"\b(?:up|down|stock|ticker|company|earnings|moving|dropp\w+|rall\w+|sell(?:ing)? ?off|gap\w*|spik\w+|tank\w*|fall\w*|ris\w+|chart|price|news|market|trad\w+|buy\w*|sell\w*|short\w*|long|hold|calls?|puts?|options?|volatil\w+|gamma|strike|bullish|bearish|support|resistance|trend\w*|today|this week|p/?e|valu\w+|dividend|sector|competitors?|happen\w*|going on|worth|invest\w*|risk\w*|etf|fund|buffer)\b", text, re.I))
