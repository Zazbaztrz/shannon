"""Checks questions with a live answer: the weather, scores, prices, when the market closes. Run: python3 test_right_now.py"""

import sys
from datetime import datetime

import commands
import controls
import right_now
import test_controls as sample

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: dict(sample.APPS)
checked = wrong = 0
CHART, GOOGLE = "https://www.tradingview.com/chart/?symbol=", "https://www.google.com/search?q="


def check(what, got, wanted):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def ask(text, claude=False):
    controls.FRONT.update(app="com.anthropic.claudefordesktop" if claude else "com.apple.Safari", page="" if claude else "https://www.nytimes.com/a")
    commands.LAST.clear(), commands.OPENED.clear(), commands.DID.clear()
    return commands.parse(text)


for wanted, questions in {
    ("app", "Weather"): "What's the weather|What's the weather like today|How's the weather looking tomorrow|Is it going to rain today|Will it rain tomorrow|Do I need an umbrella|Do I need a jacket tonight|How hot is it outside|What's the temperature outside|What's the weather this weekend|Is it raining|When will it stop raining|Show me the radar|How windy is it today|Is it nice out|Shannon, what's the weather",
    ("url", GOOGLE + "weather+in+Denver"): "What's the forecast for Denver|What's the weather in Denver|Weather in Denver|How's the weather in Denver",
    ("url", GOOGLE + "weather+in+New+York+tomorrow"): "What's the weather in New York tomorrow",
    ("url", GOOGLE + "sunset+time+today"): "What time is sunset|When's sunset tonight|When does the sun go down|When does it get dark",
    ("url", GOOGLE + "high+tide+times+near+me"): "When's high tide|What time is high tide",
    ("url", GOOGLE + "Who+won+the+Panthers+game"): "Who won the Panthers game",
    ("url", GOOGLE + "NFL+games+tonight"): "What NFL games are on tonight|NFL games tonight|Who's playing in the NFL tonight|Are there any NFL games tonight",
    ("url", GOOGLE + "NFL+games+Christmas"): "What NFL games are on Christmas|NFL games on Christmas",
    ("url", GOOGLE + "college+football+games+Saturday"): "What college football games are on Saturday|College football games Saturday",
    ("url", GOOGLE + "Thursday+night+football+game"): "Who's playing Thursday night football|What time is Thursday night football|What channel is Thursday night football on",
    ("url", GOOGLE + "Masters+tee+times+and+tv+schedule"): "What time does the Masters start",
    ("url", GOOGLE + "games+on+tv+tonight"): "What games are on tonight|Is there a game on tonight|Is there a game tonight|Any games on tonight|Who's playing tonight|What's the game tonight|What sports are on tonight",
    ("url", GOOGLE + "games+on+tv+today"): "What games are on|What games are on TV|What game is on right now",
    ("url", GOOGLE + "PGA+Tour+leaderboard"): "What's the leaderboard|Show me the PGA leaderboard",
    ("url", GOOGLE + "Masters+leaderboard"): "Who's winning the Masters|What's the Masters leaderboard",
    ("url", CHART + "NVDA"): "What's Nvidia trading at|What's Nvidia at right now|What's the price of Nvidia|Nvidia stock price|How much is Nvidia stock|Is Nvidia up today|What did Nvidia close at|How's Nvidia doing",
    ("url", CHART + "SP%3ASPX"): "What's the S&P at|What's the S&P doing|How's the S&P doing today|Where did the S&P close",
    ("url", CHART + "TVC%3AGOLD"): "What's gold at|Where's gold at|How's gold doing",
    ("url", CHART + "CME_MINI%3AMNQ1%21"): "What's MNQ at|How's MNQ doing",
    ("url", GOOGLE + "Nvidia+next+earnings+date"): "When does Nvidia report earnings|When does Nvidia report|Is Nvidia reporting this week|Nvidia earnings date",
    ("url", "https://www.forexfactory.com/calendar?month=this"): "When is CPI|When's the next CPI report|When is the next Fed meeting|When does the Fed meet", ("url", "https://www.forexfactory.com/calendar?week=this"): "Is there CPI this week",
    ("url", GOOGLE + "earnings+calendar+this+week"): "Who's reporting this week|What earnings are coming out this week|Show me the earnings calendar",
    ("url", "https://translate.google.com/?sl=auto&tl=es&text=thank+you&op=translate"): "How do you say thank you in Spanish|What's thank you in Spanish|Translate thank you to Spanish",
    ("define", "contango"): "Define contango|What's the definition of contango",
    ("answer", ("say", "entrepreneur: E, N, T, R, E, P, R, E, N, E, U, R.")): "How do you spell entrepreneur|Spell entrepreneur",
    None: """What games are on sale|Are there any games you'd recommend|What game should I play tonight|What games are there|Show me games|What are some games to play tonight|What's the score|The heat is on|Who won the election|What's the forecast for revenue next year|What's the temperature in the oven|When does Katie report|When does class start|What time is dinner|What time is the meeting|How's Katie doing|How's Kyle doing
What's Apple doing about AI|What are you doing|How much is Netflix|How much is a Tesla|Is my order up|What does contango mean|What's the difference in Spanish|Spell check this|What do you think of Nvidia|Why is Nvidia down today|Is Nvidia a good buy
How does the weather affect natural gas|Write a poem about rain|What are the odds the Panthers win the division|Who should I start in fantasy this week|Explain what a high tide means|How do I say this nicely|What would the price of the ETF be at the end of the outcome period""".replace("\n", "|"),
}.items():
    for question in questions.split("|"):
        check(question, ask(question), wanted)
for question in ("What's Nvidia trading at", "What's the weather", "When does the market close", "Who won the Panthers game"):
    check(f"{question}  [talking to Claude]", ask(question, claude=True), None)
check("by name, even there", ask("Shannon, what's the weather", claude=True), ("app", "Weather"))
check("sure enough not to second-guess it", commands.how_sure("Who won the Panthers game"), 0 if controls.CLAUDE_APP.search(controls.FRONT["app"]) else 2)
ask("Open Notes")
check("sure enough not to second-guess it", commands.how_sure("Who won the Panthers game"), 2)


def market(now, **answers):
    right_now.new_york = datetime.now  # as if you're in New York
    for question, wanted in answers.items():
        text = question.replace("_", " ")
        found = right_now.look_up(text, now=now)
        check(f"{text}  [{now:%a %b %d, %I:%M %p}]", found[1][1] if found and found[0] == "answer" else found, wanted)


market(datetime(2026, 12, 22, 19, 45), **{
    "Is the market open": "No, it closed today at 4 PM. It opens tomorrow at 9:30 AM.", "How long until the market opens": "13 hours and 45 minutes. It opens tomorrow at 9:30 AM.", "When does the market close on Thursday": "Thursday at 1 PM. It closes early for Christmas Eve.",
    "Is the market open on Friday": "No, it's closed Friday for Christmas. It opens Monday at 9:30 AM.", "Is the market open on Christmas Eve": "Yes. It's open Thursday from 9:30 AM to 1 PM. It closes early for Christmas Eve.", "Is Thursday a half day": "Yes. It closes at 1 PM Thursday, for Christmas Eve.",
    "When's the next market holiday": "Friday. It's closed for Christmas.", "Is the market open tomorrow": "Yes. It's open tomorrow from 9:30 AM to 4 PM.", "Is the market open on New Year's Day": "No, it's closed Friday, January 1 for New Year's Day. It opens Monday, January 4 at 9:30 AM.",
    "Are futures open": "Futures are open. They stop at 5 PM tomorrow, for an hour.", "Are futures open on Christmas": ("url", right_now.CME_HOURS), "When do futures open on Sunday": "On Sunday futures open at 6 PM.",
})
market(datetime(2026, 12, 23, 8, 0), **{"Is the market open": "Not yet. It opens today at 9:30 AM. That's in 1 hour and 30 minutes.", "What time does the market open": "It opens today at 9:30 AM. That's in 1 hour and 30 minutes.", "How long until the market closes": "8 hours. It closes at 4 PM.", "What time does the market close": "Today at 4 PM.", "Are futures open": ("url", right_now.CME_HOURS)})
market(datetime(2026, 12, 24, 11, 0), **{"Is the market open": "Yes, it's open until 1 PM, for another 2 hours. It closes early for Christmas Eve.", "What time does the market close": "1 PM, in 2 hours. It closes early for Christmas Eve.", "Is the market open tomorrow": "No, it's closed tomorrow for Christmas. It opens Monday at 9:30 AM."})
market(datetime(2026, 12, 24, 14, 0), **{"Is the market open": "No, it closed today at 1 PM. It opens Monday at 9:30 AM.", "How long until the market opens": "3 days and 20 hours. It opens Monday at 9:30 AM."})
market(datetime(2027, 1, 9, 12, 0), **{"Is the market open": "No, it's closed today because it's the weekend. It opens Monday at 9:30 AM.", "Are futures open": "Futures are closed. They open on Sunday at 6 PM.", "How long until the market opens": "1 day and 22 hours. It opens Monday at 9:30 AM."})
market(datetime(2027, 1, 13, 17, 30), **{"Are futures open": "Futures are closed. They open today at 6 PM.", "When do futures open": "Futures are closed. They open today at 6 PM."})
market(datetime(2027, 1, 14, 20, 0), **{"Are futures open": "Futures are open. They stop at 5 PM tomorrow for the weekend.", "Is the market open on Monday": "No, it's closed Monday for Martin Luther King Jr. Day. It opens Tuesday at 9:30 AM."})
market(datetime(2028, 12, 1, 12, 0), **{"Is the market open": None})  # past the end of the list, so it's Claude's
MOVERS, CALENDAR, MARKETS = "https://finance.yahoo.com/markets/stocks/", "https://www.forexfactory.com/calendar?", "https://finance.yahoo.com/markets/"
for text, when in {"Pull up the economic calendar for this week": "week=this", "Show me the economic calendar for tomorrow": "day=tomorrow", "Check the econ calendar for next week": "week=next"}.items():
    check(text, ask(text), ("url", CALENDAR + when))
for text in ("Any big movers", "What stocks are moving today", "Any movers this morning", "What names are in play", "Anything moving in the market", "Are any stocks ripping today"):
    check(text, "market-movers" in str(right_now.in_the_news(text)) or "stocks/gainers" in str(right_now.in_the_news(text)), True)
for text, want in {"How's the traffic": "https://www.google.com/maps/@?api=1&map_action=map&layer=traffic", "What's traffic like on the Golden Gate Bridge": "https://www.google.com/search?q=Golden+Gate+Bridge+traffic", "How's traffic on 405": "https://www.google.com/search?q=I-405+traffic", "Is there traffic on 17 right now": "https://www.google.com/search?q=Highway+17+traffic",
                   "How's the traffic to work": "https://www.google.com/maps/dir/?api=1&destination=work&travelmode=driving"}.items():
    check(text, ask(text), ("url", want))
for text in ("How's traffic on our website", "Drive traffic to the site", "How are the roads", "What's the traffic to our site"):
    check(f"{text} (not the road)", ask(text), None)
for text in ("What's moving today", "What's popping", "What's popping tonight", "What's running", "Find me movers near Denver", "I need movers for Saturday", "What's moving to the right", "What's hot right now"):
    check(f"{text} (not stocks)", right_now.in_the_news(text), None)
for text, wanted in {
    "What are the biggest movers": MOVERS + "gainers/", "Show me the top gainers today": MOVERS + "gainers/", "What are the biggest losers today": MOVERS + "losers/", "Who are the top gainers": MOVERS + "gainers/", "Worst performers today": MOVERS + "losers/", "What are the best performing stocks today": MOVERS + "gainers/",
    "How did the market close": MARKETS, "How did stocks do today": MARKETS, "How did the market do today": MARKETS, "How's the market doing": MARKETS, "What's the market look like": MARKETS, "How are the indexes doing": MARKETS, "Is the market down a lot": MARKETS, "Is the market up much today": MARKETS, "What's the most active stock": MOVERS + "most-active/", "What are the most active stocks today": MOVERS + "most-active/", "What do futures look like": "https://www.cnbc.com/markets/pre-markets/", "How much is the Dow down": MARKETS, "How much is the market down today": MARKETS, "Who's up the most today": MOVERS + "gainers/", "Which stock dropped the most today": MOVERS + "losers/", "What stock is up the most": MOVERS + "gainers/", "What are futures doing": "https://www.cnbc.com/markets/pre-markets/", "How are futures looking": "https://www.cnbc.com/markets/pre-markets/", "Are futures up": "https://www.cnbc.com/markets/pre-markets/", "Where are futures at": "https://www.cnbc.com/markets/pre-markets/",
    "How bad is the market today": MARKETS, "Did the market close green": MARKETS, "Did stocks close up today": MARKETS, "What stocks are down the most": MARKETS + "stocks/losers/", "Which stocks are up the most today": MARKETS + "stocks/gainers/", "How's the market": MARKETS, "How are the markets today": MARKETS, "Is the market up": MARKETS, "Is the market up or down today": MARKETS, "Are stocks down": MARKETS, "Is the Nasdaq red today": MARKETS, "What did the Nasdaq do today": MARKETS, "Are we green today": MARKETS,
    "What news is coming out today": CALENDAR + "day=today", "Any economic data today": CALENDAR + "day=today", "What reports are coming out this week": CALENDAR + "week=this", "Any red folder news today": CALENDAR + "day=today", "What data comes out tomorrow": CALENDAR + "day=tomorrow", "Is there any news at 10": CALENDAR + "day=today",
    "Any big news before the open": CALENDAR + "day=today", "What's on the economic calendar this week": CALENDAR + "week=this", "Are there any high impact news events tomorrow": CALENDAR + "day=tomorrow", "What economic events are there next week": CALENDAR + "week=next",
    "Watch CNBC": "https://www.cnbc.com/live-tv/", "Turn on CNBC": "https://www.cnbc.com/live-tv/", "Put CNBC on": "https://www.cnbc.com/live-tv/", "Put on Bloomberg TV": "https://www.bloomberg.com/live/us", "Turn on ESPN": "https://www.espn.com/watch/", "Watch Fox Business": "https://www.youtube.com/results?search_query=fox+business+live",
    "Turn on the news": "https://www.youtube.com/results?search_query=live+news", "Watch the golf channel": "https://www.youtube.com/results?search_query=golf+channel+live",
}.items():
    check(text, ask(text), ("url", wanted))
for text in ("What are the best stocks to buy", "Any news today", "Any news", "What events are there this weekend", "What's the news today", "What numbers do you need", "Is there any data in this file", "What reports do you want", "Watch out for the dog", "Turn on the light", "Who are the top losers in history"):
    check(f"{text} (none of those)", (ask(text) or ("", ""))[1] in (MOVERS + "gainers/", MOVERS + "losers/") or "forexfactory" in str(ask(text)), False)
for text, wanted in {"Find movers near me": "https://www.google.com/maps/search/?api=1&query=movers+near+me", "Find me some movers in Denver": "https://www.google.com/maps/search/?api=1&query=movers+in+Denver"}.items():
    check(text, ask(text), ("url", wanted))
for text in ("What news is coming out today", "How did the market close"):  # in Claude's window it's for Claude
    check(f"{text} (in Claude)", ask(text, claude=True), None)
for text, wanted in {"Convert fifty dollars to euros": "50+dollars+to+euros", "How much is twenty five hundred pesos in dollars": "2500+pesos+to+dollars", "What's a hundred dollars in yen": "a+hundred+dollars+to+yen", "What's the exchange rate for the euro": "1+euro+to+dollars", "What's the exchange rate on the peso right now": "1+peso+to+dollars", "What's the exchange rate for the dollar": None, "Convert 100 euros to dollars": "100+euros+to+dollars", "How much is 100 pounds in dollars": "100+pounds+to+dollars", "What's 50 bucks in euros": None, "What's the exchange rate from dollars to yen": "1+dollars+to+yen", "What's 5,000 pesos in dollars": "5%2C000+pesos+to+dollars"}.items():
    check(text, ask(text), wanted and ("url", GOOGLE + wanted))
for text, today, wanted in (("How many trading days are left this year", (2026, 12, 23), "6 trading days left this year. Today is one of them."), ("How many trading days until January 15th", (2026, 12, 23), "15 trading days before Friday, January 15. Today is one of them."), ("How many trading days are left this month", (2026, 11, 25), "3 trading days left this month. Today is one of them."),
                            ("How many market days are left this week", (2026, 12, 25), "0 trading days left this week."), ("How many trading days are there until Christmas", (2026, 12, 21), "4 trading days before Friday. Today is one of them.")):
    got = right_now.trading_days(text, datetime(*today).date())
    check(f"{text} on {today}", got and got[1][1], wanted)
check("How many days do I trade", ask("How many days do I trade a week"), None)
for day in (*right_now.CLOSED, *right_now.EARLY):
    check(f"{day} is a weekday", datetime.fromisoformat(day).weekday() < 5, True)
# contracts, rolls and options days. CME's roll date is the Monday before the third Friday
from datetime import date

for today, text, said in (
    (date(2026, 12, 23), "When does MNQ expire", "The March contract expires Friday, March 19. The roll to June is Monday, March 15."), (date(2026, 12, 23), "When's the next rollover", "Monday, March 15, from March to June. March expires that Friday."), (date(2026, 12, 23), "When do I need to roll", "Monday, March 15, from March to June. March expires that Friday."),
    (date(2026, 12, 23), "What's the front month contract", "March 2027, the H7 contract. It rolls to June Monday, March 15."), (date(2026, 12, 23), "When is opex", "Friday, January 15."), (date(2026, 12, 23), "Is today opex", "No. Friday, January 15."), (date(2026, 12, 23), "When's triple witching", "Friday, March 19."),
    (date(2026, 12, 14), "When's the next rollover", "Today, from December to March. December expires that Friday."), (date(2026, 12, 14), "What contract should I be trading", "March 2027, the H7 contract. It rolls to June Monday, March 15."), (date(2026, 12, 18), "Is today opex", "Yes, today. It's a triple witching."),
    (date(2027, 3, 16), "When does NQ expire", "The March contract expires Friday, March 19. The roll to June was Monday."), (date(2027, 6, 14), "When does ES expire", "The June contract expires Thursday, June 17. The roll to September is today."),  # Juneteenth is that Friday
    (date(2026, 12, 23), "When does my lease expire", None), (date(2026, 12, 23), "When does the milk expire", None), (date(2026, 12, 23), "What month is it", None), (date(2026, 12, 23), "Roll over", None), (date(2026, 12, 23), "When does the free trial end", None),
):
    check(f"{text} ({today})", right_now.expirations(text, today), said)
for text, said in (
    ("How long till the close", "5 hours. It closes at 4 PM."), ("How much time until the closing bell", "5 hours. It closes at 4 PM."), ("How long until the open", "It's open now, until 4 PM."), ("Is today a holiday", "No, the market's open today, 9:30 to 4 PM."),
    ("Is the market closing early on Christmas Eve", "Yes. It closes at 1 PM tomorrow, for Christmas Eve."), ("Is tomorrow a half day", "Yes. It closes at 1 PM tomorrow, for Christmas Eve."),
):
    got = right_now.market(text, datetime(2026, 12, 23, 11, 0))
    check(f"{text} (11 AM on December 23)", got and got.replace(" Eastern", ""), said)
print(f"{checked} live questions checked, {wrong} wrong")
sys.exit(bool(wrong))
