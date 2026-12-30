"""Checks tells.py: you ask something that opens a page, and Shannon says what the page says. The pages here are made up, in the shape of the real ones. Run: python3 test_tells.py"""

import sys
from datetime import datetime

import tells

checked = wrong = 0


def check(name, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print(f"WRONG  {name}   saw: {saw}")


def says(page, lines, asked, now=datetime(2027, 3, 9, 9, 45), source=""):
    return tells.read(page, lines, asked, now, source)


def news(heading, rows, loaded=True):
    """Forex Factory's calendar, the way it reads. rows: (day, time, money, name)."""
    lines = ['[7] link "Brokers"', "# Navigation", '[53] link "Tomorrow"', '[54] link "Next Week"', '[63] link "Permalink"', '[64] link "Mar 8"', f"# {heading}", '[65] link "Mar 11"', '[66] link "Up Next"', '[67] link "Search Events"', "Date", '[68] link "9:45am"']
    before, was = "Currency Impact Alerts Detail Actual Forecast Previous Graph ", (None, None)
    for day, time, money, name in rows:
        lines += [f"{before}{day + ' ' if day != was[0] else ''}{time + ' ' if (day, time) != was else ''}{money} {name}", f'[69] link "Subscribe to US {name}"', '[70] link "Open Detail"', '[71] link "Open Graph"']
        before, was = "", (day, time)
    again = [f'[80] link "Subscribe to US {name}"' for _, _, _, name in rows]
    return lines + ["Date Tue Mar 9", "Currency " + " ".join(row[2] for row in rows), *again, '[83] link "More"', '[84] link "Top of Page"', '[85] link "Default Page"'] if loaded else lines[:6]


FF = "https://www.forexfactory.com/calendar?"
CPI = news("Tomorrow: Mar 10", [("Wed Mar 10", "8:30am", "USD", "Core CPI m/m"), ("Wed Mar 10", "8:30am", "USD", "CPI y/y"), ("Wed Mar 10", "10:30am", "USD", "Crude Oil Inventories")])
said = says(FF + "day=tomorrow", CPI, "What's coming out tomorrow?")
check("tomorrow's news", said == "Tomorrow: Core CPI and CPI at 8:30 AM, and Crude Oil Inventories at 10:30 AM.", said)
said = says(FF + "day=tomorrow", news("Tomorrow: Mar 10", []), "Any news tomorrow?")
check("a quiet day", said == "Nothing's on the calendar tomorrow.", said)
check("still loading: nothing yet", not says(FF + "day=tomorrow", news("Tomorrow: Mar 10", [], loaded=False), "Any news tomorrow?"))
check("still showing the day before: nothing yet", not says(FF + "day=tomorrow", news("Today: Mar 9", [("Tue Mar 9", "10:00am", "USD", "JOLTS Job Openings")]), "Any news tomorrow?"))
today = news("Today: Mar 9", [("Tue Mar 9", "6:00am", "USD", "NFIB Small Business Index"), ("Tue Mar 9", "10:00am", "USD", "JOLTS Job Openings"), ("Tue Mar 9", "1:01pm", "USD", "10-y Bond Auction")])
said = says(FF + "day=today", today, "What's left today?")
check("what's left today", said == "Still to come today: JOLTS Job Openings at 10 AM, and 10-y Bond Auction at 1:01 PM.", said)
said = says(FF + "day=today", today, "What came out today?", datetime(2027, 3, 9, 15, 0))
check("and once it's all out", said == "It's all out for today: NFIB Small Business Index at 6 AM, JOLTS Job Openings at 10 AM, and 10-y Bond Auction at 1:01 PM.", said)
week = news("Next Week: Mar 14 - Mar 20", [("Mon Mar 15", "8:30am", "USD", "Empire State Manufacturing Index"), ("Tue Mar 16", "8:30am", "USD", "Core Retail Sales m/m"), ("Tue Mar 16", "8:30am", "USD", "Retail Sales m/m"), ("Tue Mar 16", "9:15am", "USD", "Industrial Production m/m"), ("Tue Mar 16", "10:00am", "USD", "Business Inventories m/m"),
                                           ("Wed Mar 17", "8:30am", "USD", "Building Permits"), ("Wed Mar 17", "2:00pm", "USD", "Federal Funds Rate"), ("Wed Mar 17", "2:30pm", "USD", "FOMC Press Conference"), ("Thu Mar 18", "8:30am", "USD", "Unemployment Claims"), ("Thu Mar 18", "10:30am", "USD", "Natural Gas Storage"), ("Fri Mar 19", "Tentative", "USD", "Treasury Currency Report")])
said = says(FF + "week=next", week, "What's coming out next week?")
check("a whole week: the big ones", said == "The big ones next week: Core Retail Sales and Retail Sales Tuesday at 8:30 AM, Federal Funds Rate Wednesday at 2 PM, FOMC Press Conference Wednesday at 2:30 PM, and Unemployment Claims Thursday at 8:30 AM.", said)
jobs = news("Next Week: Mar 14 - Mar 20", [("Mon Mar 15", "9:45am", "USD", "Final Manufacturing PMI"), ("Mon Mar 15", "10:00am", "USD", "Construction Spending m/m"), ("Tue Mar 16", "10:00am", "USD", "ISM Manufacturing PMI"), ("Tue Mar 16", "10:00am", "USD", "JOLTS Job Openings"), ("Wed Mar 17", "8:15am", "USD", "ADP Non-Farm Employment Change"), ("Wed Mar 17", "10:30am", "USD", "Crude Oil Inventories"),
                                           ("Thu Mar 18", "8:30am", "USD", "Unemployment Claims"), ("Thu Mar 18", "10:00am", "USD", "ISM Services PMI"), ("Fri Mar 19", "8:30am", "USD", "Average Hourly Earnings m/m"), ("Fri Mar 19", "8:30am", "USD", "Non-Farm Employment Change"), ("Fri Mar 19", "8:30am", "USD", "Unemployment Rate"), ("Fri Mar 19", "10:00am", "USD", "Prelim UoM Consumer Sentiment"), ("Fri Mar 19", "Tentative", "USD", "Fed Monetary Policy Report"), ("Fri Mar 19", "3:00pm", "USD", "Consumer Credit m/m")])
said = says(FF + "week=next", jobs, "What's coming out next week?")
check("a jobs week: the six biggest, in order", said == "The big ones next week: ISM Manufacturing PMI and JOLTS Job Openings Tuesday at 10 AM, ADP Non-Farm Employment Change Wednesday at 8:15 AM, Unemployment Claims Thursday at 8:30 AM, ISM Services PMI Thursday at 10 AM, Average Hourly Earnings, Non-Farm Employment Change and Unemployment Rate Friday at 8:30 AM, and Prelim UoM Consumer Sentiment Friday at 10 AM.", said)
month = news("This Month: Mar 1 - Mar 31", [(f"{day} Mar {number}", "8:30am", "USD", name) for day, number, name in (("Tue", 2, "ISM Manufacturing PMI"), ("Fri", 5, "Non-Farm Employment Change"), ("Wed", 10, "CPI y/y"), ("Thu", 11, "PPI m/m"), ("Tue", 16, "Retail Sales m/m"), ("Wed", 17, "Federal Funds Rate"), ("Thu", 25, "Final GDP q/q"), ("Fri", 26, "Core PCE Price Index m/m"), ("Wed", 31, "ADP Non-Farm Employment Change"))])
said = says(FF + "month=this", month, "What's coming out this month?")
check("a month: the six biggest, with their dates", said == "The big ones this month: ISM Manufacturing PMI March 2 at 8:30 AM, Non-Farm Employment Change March 5 at 8:30 AM, CPI March 10 at 8:30 AM, PPI March 11 at 8:30 AM, Federal Funds Rate March 17 at 8:30 AM, and Core PCE Price Index March 26 at 8:30 AM.", said)
many = news("Tomorrow: Mar 10", [("Wed Mar 10", f"{hour}:00am", money, name) for hour, money, name in ((1, "JPY", "Prelim GDP q/q"), (2, "GBP", "GDP m/m"), (3, "EUR", "Italian Industrial Production m/m"), (4, "EUR", "Sentix Investor Confidence"), (8, "USD", "Core PPI m/m"), (9, "CAD", "Building Permits m/m"), (10, "USD", "Wholesale Inventories m/m"))])
said = says(FF + "day=tomorrow", many, "What's on the calendar tomorrow?")
check("a busy day with everybody's news: the big ones, and whose they are", said == "The big ones tomorrow: Prelim GDP for Japan at 1 AM, GDP for the UK at 2 AM, and Core PPI at 8 AM.", said)

# the page's own data has more in it than what shows: which are red folder, and what the number was
import json  # noqa: E402

in_it = lambda *rows: "calendarComponentStates[1] = { days: " + json.dumps([{"date": "x", "events": [{"name": name, "currency": "USD", "impactName": impact, "dateline": int(when.timestamp()), "timeLabel": when.strftime("%I:%M%p").lstrip("0").lower(), "actual": actual, "forecast": "0.2%", "previous": "0.3%"} for name, impact, when, actual in rows]}]) + " }"
said = says(FF + "day=tomorrow", CPI, "Any red folder news tomorrow?", source=in_it(("Core CPI m/m", "high", datetime(2027, 3, 10, 8, 30), ""), ("Crude Oil Inventories", "low", datetime(2027, 3, 10, 10, 30), "")))
check("red folder", said == "Red folder tomorrow: Core CPI at 8:30 AM.", said)
said = says(FF + "week=this", [], "What did CPI come in at?", source=in_it(("CPI m/m", "high", datetime(2027, 3, 9, 8, 30), "0.4%")))
check("the number", said == "CPI came in at 0.4%. They expected 0.2%, and last time it was 0.3%.", said)

RUNS = ["# Workflow runs", "# 26 workflow runs", "# Make it quicker", "completed successfully: tests #22: Commit", '[40] link "6849b01"', "pushed by", '[41] link "octocat"', '[42] link "main"', "Today at 9:51 AM 14m 44s", '[43] menu "More actions for workflow run 22"', "# Older", "failed: tests #21: Commit"]
WORKS = "https://github.com/octocat/hello-world/actions"
said = says(WORKS, RUNS, "Did the tests pass?")
check("they passed", said == "Yes. The last run passed, today at 9:51 AM.", said)
said = says(WORKS, [line.replace("completed successfully: tests #22", "failed: tests #22") for line in RUNS], "Did the tests pass?")
check("they didn't", said == "No. The last run failed, today at 9:51 AM.", said)
said = says(WORKS, [line.replace("completed successfully: tests #22", "failed: tests #22") for line in RUNS], "Did it fail?")
check("asked the other way round", said == "Yes. The last run failed, today at 9:51 AM.", said)
said = says(WORKS, [line.replace("completed successfully: tests #22", "currently running: tests #22").replace("Today at 9:51 AM 14m 44s", "In progress") for line in RUNS], "Did the tests pass?")
check("still going", said == "It's still running. The one before it failed.", said)
said = says(WORKS, RUNS, "Go to the actions")
check("just going there", said == "The last run passed, today at 9:51 AM.", said)
check("no runs on the page yet", not says(WORKS, ["# Workflow runs"], "Did the tests pass?"))

said = says("https://github.com/octocat/hello-world/graphs/traffic", ["# Traffic", "241 Clones", "88 Unique cloners", "# Visitors", "# Total views in last 14 days", "1,204 Views", "# Unique visitors in last 14 days", "35 Unique visitors"], "How many people have looked at it?")
check("a repo's visitors", said == "35 people, 1,204 times in the last 14 days.", said)
said = says("https://github.com/octocat/hello-world/graphs/traffic", ["1 Views", "1 Unique visitors"], "Is it getting any traffic?")
check("only one", said == "One person, once in the last 14 days.", said)
said = says("https://github.com/octocat/hello-world/stargazers", ['[24] link "All 0"', "# Be the first to star this repository"], "Who starred it?")
check("no stars", said == "Nobody yet.", said)
said = says("https://github.com/octocat/hello-world/stargazers", ['[24] link "All 1,312"', '[25] link "You know 2"'], "How many stars do I have?")
check("a lot of stars", said == "It has 1,312 stars.", said)
said = says("https://github.com/octocat/hello-world/stargazers", ['[24] link "All 1"', '[25] link "You know 0"'], "How many stars do I have?")
check("one star", said == "It has one star.", said)
said = says("https://github.com/octocat/hello-world/issues", ['[36] link "Open (4)"', '[38] link "Closed (12)"'], "Are there any issues?")
check("open issues", said == "4 open issues.", said)
said = says("https://github.com/octocat/hello-world/issues", ['[36] link "Open (0)"', '[38] link "Closed (0)"'], "Are there any issues?")
check("no issues", said == "No open issues.", said)
said = says("https://github.com/octocat/hello-world/pulls", ['[36] link "1 Open"', '[38] link "7 Closed"'], "Any pull requests?")
check("one pull request, the older way it's written", said == "One open pull request.", said)

L = "https://www.linkedin.com"
said = says(L + "/analytics/creator/content/", ["# Content analytics", '[26] button "7 days"', '[29] button "Impressions"', "3,204 Impressions 85% vs. prior 7 days"], "How's my post doing?")
check("how a post is doing", said == "3,204 impressions in the last 7 days.", said)
said = says(L + "/analytics/profile-views/", ["# Who's viewed your profile", '[17] link "Past 90 days. Unlock details with premium"', "61 Profile viewers in the past 90 days"], "Who viewed my profile?")
check("who's looked at your profile", said == "61 people in the past 90 days.", said)
said = says(L + "/mynetwork/invitation-manager/", ['[20] button "Focused 3"', '[23] button "Ignore an invitation to connect from Pat Doe"', '[24] button "Accept Pat Doe\u2019s invitation"', '[26] button "Accept Sam Roe\u2019s invitation"', '[28] button "Accept Kim Poe\u2019s invitation"', "# Suggestions for you"], "See who sent me requests")
check("who wants to connect", said == "3 people: Pat Doe, Sam Roe and Kim Poe.", said)
said = says(L + "/mynetwork/invitation-manager/", ["Manage invitations", '[18] link "Received"', "No new invitations", "# Suggestions for you"], "Any new connection requests?")
check("nobody", said == "Nobody's waiting.", said)
check("still loading: nothing yet", not says(L + "/mynetwork/invitation-manager/", ["# 0 notifications"], "Any new connection requests?"))

MOVES = ["# Top Stock Gainers Today", '[50] link "AvePoint, Inc."', "AvePoint, Inc.", '[51] link "Advanced Chart"', "21.82 +2.40 +12.33% 2.482M 2.873M 4.583B 55.90 +39.81%", '[52] link "Acme Holdings, Inc."', "Acme Holdings, Inc.", '[53] link "Advanced Chart"', "40.92 +4.34 +11.86% 15.305M",
         '[54] link "BlackBerry Limited"', "BlackBerry Limited", '[55] link "Advanced Chart"', "14.39 +1.44 +11.08% 25.505M 14.666M", '[56] link "Rubrik, Inc."', "Rubrik, Inc.", '[57] link "Advanced Chart"', "165.15 +15.73 +10.53% 4.113M"]
said = says("https://finance.yahoo.com/markets/stocks/gainers/", MOVES, "What's up the most today?")
check("the biggest gainers", said == "AvePoint's up 12.3%, Acme 11.9% and BlackBerry 11.1%.", said)
said = says("https://finance.yahoo.com/markets/stocks/losers/", [line.replace("+", "-") for line in MOVES], "What's down the most today?")
check("the biggest losers", said == "AvePoint's down 12.3%, Acme 11.9% and BlackBerry 11.1%.", said)
said = says("https://finance.yahoo.com/markets/stocks/most-active/", MOVES, "What's most active?")
check("the most active", said == "AvePoint, up 12.3%, Acme, up 11.9%, and BlackBerry, up 11.1%.", said)

MARKET = ['[8] button "U.S. markets close in 3h 51m"', '[10] link "S&P 500"', "7,345.84 -47.56 -0.64%", '[11] link "Dow 30"', "50,098.60 -357.34 -0.71%", '[12] link "Nasdaq"', "24,753.80 +182.53 +0.73%", '[13] link "Russell 2000"', "2,648.21 0.00 0.00%", '[18] link "VIX"', "16.28 +0.73 +4.69%"]
Y = "https://finance.yahoo.com/markets/"
said = says(Y, MARKET, "How's the market doing?")
check("the market", said == "The S&P 500's down 0.64%, the Dow's down 0.71%, and the Nasdaq's up 0.73%.", said)
said = says(Y, MARKET, "Is the market up?")
check("is it up", said == "It's mixed. The S&P 500's down 0.64%, the Dow's down 0.71%, and the Nasdaq's up 0.73%.", said)
said = says(Y, [line.replace("-", "+") for line in MARKET], "Is the market up today?")
check("yes", said == "Yes. The S&P 500's up 0.64%, the Dow's up 0.71%, and the Nasdaq's up 0.73%.", said)
said = says(Y, MARKET, "What did the Nasdaq do today?")
check("only one of them", said == "The Nasdaq's up 0.73%, at 24,753.80.", said)
said = says(Y, ['[8] button "U.S. markets closed"', *MARKET[1:]], "What did the Dow do today?")
check("after the close", said == "The Dow closed down 0.71%, at 50,098.60.", said)
EARLY = "https://www.cnbc.com/markets/pre-markets/"
one = lambda name, change: [f"# {name}", "# Chart", f"Combination chart with 2 data series. End of interactive chart. FUTURES IND CLOSE FUTURE CHANGE 7,418.97 7,404.5 {change} IND CLOSE", f"7,418.97 FUTURE 7,404.5 CHANGE {change} IND CLOSE FUTURE CHANGE FAIR VALUE FUTURES (14.97) FV CLOSE FUTURE IMPL OPEN Last updated: Tue Mar 9 2027 | 9:31 AM EST"]
FUTURES = ["# PRE-MARKET DATA", *one("Dow (mini)", "-377"), *one("S&P 500 (Mini)", "-50.5"), *one("NASDAQ (Mini)", "+150"), *one("Russell (Mini)", "-40.7"), "# Asia-Pacific"]
said = says(EARLY, FUTURES, "How are futures looking?")
check("futures, in points, and how old the numbers are", said == "At 9:31 AM, S&P futures were down 50.5 points, the Nasdaq's were up 150, and the Dow's were down 377.", said)
check("futures, still loading", not says(EARLY, FUTURES[:6], "How are futures looking?"))
said = says(EARLY, [line.replace("CHANGE -50.5", "CHANGE UNCH") for line in FUTURES], "Are futures up?")
check("one of them hasn't moved", said == "At 9:31 AM, S&P futures were flat, the Nasdaq's were up 150 points, and the Dow's were down 377.", said)
for asked, wanted in {"Is the Dow up?": "No. The Dow's down 0.71%, at 50,098.60.", "Is the Nasdaq up today?": "Yes. The Nasdaq's up 0.73%, at 24,753.80.", "Is the Dow red?": "Yes. The Dow's down 0.71%, at 50,098.60.", "Is the Dow up or down?": "The Dow's down 0.71%, at 50,098.60."}.items():
    said = says(Y, MARKET, asked)
    check(asked, said == wanted, said)
check("still loading: nothing yet", not says(Y, ['[10] link "S&P 500"'], "How's the market doing?"))

check("nothing to say about other pages", not says("https://www.nytimes.com/", MARKET, "How's the market doing?") and not tells.knows("https://www.nytimes.com/"))
check("asking, so out loud", all(map(tells.asking, ("What's coming out tomorrow?", "Did the tests pass?", "How's my post doing?", "Hey Shannon, any news today?", "Who viewed my profile?", "Is the market up?", "Shannon, what's coming out next week?"))))
check("going there, so only on the screen", not any(map(tells.asking, ("Go to tomorrow", "Show me next week", "Open my notifications", "Go to the issues"))))

# on the Mac: it waits for the page, says it once, and gets out of the way
import types  # noqa: E402

import aware  # noqa: E402

for there, now, wanted in ((True, "https://www.linkedin.com/mynetwork/invitation-manager/received/", L + "/mynetwork/invitation-manager/"), (True, FF + "day=tomorrow", FF + "day=tomorrow"), (False, "https://www.forexfactory.com/calendar", FF + "day=tomorrow"), (False, FF + "day=today", FF + "day=tomorrow"), (False, "https://www.nytimes.com/", Y), (True, "https://finance.yahoo.com/markets", Y)):
    check(f"the page that's up is the one asked for: {now}", tells.there(now, wanted) is there)


def on_the_mac(page, seen, said, holding=lambda number: False, more=False, sources=None, called=None):
    """Runs it against a pretend Mac. seen: what's up each time it looks, as (address, lines). sources: {address: the page's source}."""
    spoken, looks = [], []

    def front():
        looks.append(1)
        address, _ = seen[min(len(looks), len(seen)) - 1]
        pretend.HOLDING = holding(len(looks))
        return {"page": address, "pid": 1, "name": "Safari", "app": "com.apple.Safari"}

    pretend = types.SimpleNamespace(HOLDING=False, MORE_TO_DO=more, called_away=called or (lambda: pretend.HOLDING), front=front, speak=lambda words: spoken.append(("out loud", words)) or True, tell=lambda words, seconds=4: spoken.append(("on the screen", words)))
    hands = types.SimpleNamespace(allowed=lambda: True, program=lambda pid, name: "app", outline=lambda app, **more: (seen[min(len(looks), len(seen)) - 1][1], [], False))
    went = lambda tab, address: seen.append((address, [])) or True
    browser = types.SimpleNamespace(front_tab=lambda: {"address": seen[min(len(looks), len(seen)) - 1][0]}, page_source=lambda tab: (sources or {}).get(tab["address"], ""), go_to=went)
    was = {name: sys.modules.get(name) for name in ("mac", "buttons", "safari")}
    sys.modules.update(mac=pretend, buttons=hands, safari=browser)
    sleep, tells.time.sleep = tells.time.sleep, lambda seconds: None
    aware.NOW["said"] = said
    try:
        done = tells.then(page, 0.5)
    finally:
        tells.time.sleep = sleep
        aware.NOW.clear()
        for name, module in was.items():
            sys.modules.pop(name) if module is None else sys.modules.update({name: module})
    return done, spoken


PAGE = FF + "day=tomorrow"
done, spoken = on_the_mac(PAGE, [("https://www.nytimes.com/", []), (PAGE, CPI[:6]), (PAGE, CPI)], "What's coming out tomorrow?")
check("asked: waits for it, and says it out loud", done and spoken == [("out loud", "Tomorrow: Core CPI and CPI at 8:30 AM, and Crude Oil Inventories at 10:30 AM.")], spoken)
done, spoken = on_the_mac(PAGE, [(PAGE, CPI)], "Show me tomorrow")
check("only going there: on the screen", done and [how for how, _ in spoken] == ["on the screen"], spoken)
done, spoken = on_the_mac(PAGE, [(PAGE, CPI[:6]), (PAGE, CPI)], "What's coming out tomorrow?", holding=lambda number: True)
check("you're talking again: it stops", not done and not spoken, spoken)
done, spoken = on_the_mac(PAGE, [(PAGE, CPI[:6]), (PAGE, CPI)], "What's coming out tomorrow?", called=lambda looks=[]: looks.append(1) or len(looks) > 1)
check("in free flow you've asked for something else: it stops", not done and not spoken, spoken)
done, spoken = on_the_mac(PAGE, [(PAGE, CPI[:6]), ("https://www.nytimes.com/", CPI), (PAGE, CPI)], "What's coming out tomorrow?")
check("you've gone somewhere else: it stops", not done and not spoken, spoken)
done, spoken = on_the_mac(PAGE, [(PAGE, CPI)], "Go to tomorrow and then play some music", more=True)
check("more to do: it doesn't hold that up", not done and not spoken, spoken)
later = datetime.now().replace(hour=8, minute=30, second=0, microsecond=0) + __import__("datetime").timedelta(days=40)
done, spoken = on_the_mac(FF + "month=this", [(FF + "month=this", [])], "When's CPI?", sources={FF + "month=this": in_it(("PPI m/m", "high", datetime(2020, 1, 1, 8, 30), "0.1%")), FF + "month=next": in_it(("CPI m/m", "high", later, ""))})
check("not this month: it looks at the next one by itself", done and spoken == [("out loud", f"CPI is {later:%A}, {later:%B} {later.day} at 8:30 AM.")], spoken)
done, spoken = on_the_mac("https://www.nytimes.com/", [("https://www.nytimes.com/", CPI)], "What's new?")
check("nothing to say about other pages", not done and not spoken, spoken)

# opening a page is what sets it off
import commands  # noqa: E402
import price_watch  # noqa: E402
import safari  # noqa: E402

told, prices = [], iter(["", "", "IonQ is at 34.06, up 6.3%."])
kept = safari.open_in_same_tab, safari.tell, safari.subprocess.run, tells.then, price_watch.off_a_tab, safari.mac.speak, tells.time.sleep
safari.open_in_same_tab, safari.tell, tells.then, tells.time.sleep = lambda page: True, lambda *words, **more: None, lambda page, seconds=9: told.append(("then", page)), lambda seconds: None
safari.subprocess = types.SimpleNamespace(run=lambda *what, **more: types.SimpleNamespace(returncode=0))
safari.mac.speak = lambda words: told.append(("out loud", words)) or True
try:
    safari.open_page(PAGE)
    check("a page you asked for: she reads it", told == [("then", PAGE)], told)
    told.clear()
    safari.open_page(PAGE, new_tab=True)
    check("one of several at once: she doesn't", not told, told)
    chart = commands.CHART_PAGE + "?symbol=IONQ"
    commands.PRICE_OF[chart] = "IONQ"
    price_watch.off_a_tab = lambda symbol: next(prices)
    safari.open_page(chart)
    check("the chart wasn't open: she opens it, and says the price once it's there", told == [("out loud", "IonQ is at 34.06, up 6.3%.")], told)
    told.clear()
    commands.PRICE_OF[chart] = "IONQ"
    price_watch.off_a_tab = lambda symbol: "IonQ is at 34.10, up 6.4%."
    safari.open_page(chart)
    check("it's open: she says it and leaves the tabs alone", told == [("out loud", "IonQ is at 34.10, up 6.4%.")], told)
finally:
    import subprocess  # noqa: E402

    safari.subprocess = subprocess
    safari.open_in_same_tab, safari.tell, _, tells.then, price_watch.off_a_tab, safari.mac.speak, tells.time.sleep = kept

print(f"{checked} checks on saying what a page says, {wrong} wrong")
sys.exit(bool(wrong))
