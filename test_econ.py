"""Checks econ.py: what comes out when, which ones are red folder, and what the number was, off Forex Factory's calendar. The numbers here are made up. Run: python3 test_econ.py"""

import json
import sys
from datetime import datetime

import commands
import controls
import econ
import right_now

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
checked = wrong = 0
NOW = datetime(2027, 1, 6, 9, 45)  # a Wednesday
CAL = "https://www.forexfactory.com/calendar?"


def check(name, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print(f"WRONG  {name}   saw: {saw}")


def page(*rows):
    """The part of Forex Factory's page that has the news in it. rows: (day of January, "8:30am", impact, name, actual, forecast, previous, currency)."""
    days = {}
    for day, label, impact, name, actual, forecast, previous, *money in rows:
        clock = datetime.strptime(label, "%I:%M%p") if ":" in label else datetime(1900, 1, 1)
        when = datetime(2027, 1, 1, clock.hour, clock.minute).replace(month=1 + (day - 1) // 31, day=(day - 1) % 31 + 1)
        days.setdefault(day, []).append({"id": 1, "ebaseId": 2, "name": name, "prefixedName": f"US {name}", "dateline": int(when.timestamp()), "country": "US", "currency": money[0] if money else "USD", "impactName": impact, "timeLabel": label, "timeMasked": ":" not in label, "actual": actual, "previous": previous, "revision": "", "forecast": forecast})
    listed = [{"date": f"<span>Jan {day}<\\/span>", "dateline": 0, "add": "", "events": events} for day, events in days.items()]
    return "<script>if (typeof window.calendarComponentStates === 'undefined') { window.calendarComponentStates = {} }\nwindow.calendarComponentStates[1] = {\n days: " + json.dumps(listed).replace("/", "\\/") + ",\n time: 1};</script><p>days: [not this]</p>"


WEEK = page((4, "10:00am", "medium", "Construction Spending m/m", "0.4%", "0.3%", "1.7%"), (5, "10:00am", "high", "ISM Manufacturing PMI", "54.1", "55.0", "55.4"), (5, "10:00am", "high", "JOLTS Job Openings", "7.61M", "7.70M", "7.74M"), (6, "8:15am", "high", "ADP Non-Farm Employment Change", "91K", "80K", "76K"), (6, "10:30am", "low", "Crude Oil Inventories", "", "-1.2M", "5.0M"),
            (7, "8:30am", "high", "Unemployment Claims", "", "190K", "188K"), (7, "10:30am", "low", "Natural Gas Storage", "", "", "-92B"), (8, "8:30am", "high", "Average Hourly Earnings m/m", "", "0.3%", "0.2%"), (8, "8:30am", "high", "Non-Farm Employment Change", "", "60K", "-6K"), (8, "8:30am", "high", "Unemployment Rate", "", "4.0%", "4.0%"), (8, "Tentative", "low", "Treasury Currency Report", "", "", ""))
MONTH = page((5, "10:00am", "high", "ISM Manufacturing PMI", "54.1", "55.0", "55.4"), (13, "8:30am", "high", "Core CPI m/m", "", "0.2%", "0.3%"), (13, "8:30am", "high", "CPI m/m", "", "0.3%", "0.1%"), (13, "8:30am", "high", "CPI y/y", "", "2.9%", "3.0%"), (27, "2:00pm", "high", "Federal Funds Rate", "", "4.25%", "4.25%"), (27, "2:30pm", "high", "FOMC Press Conference", "", "", ""))
TODAY = page((6, "8:15am", "high", "ADP Non-Farm Employment Change", "91K", "80K", "76K"), (6, "10:30am", "low", "Crude Oil Inventories", "", "-1.2M", "5.0M"))


def says(which, source, asked, now=NOW):
    return econ.read(CAL + which, source, asked, now)


events = econ.events(WEEK)
check("reads them all", len(events) == 11, len(events))
check("and what's in one", events[1].name == "ISM Manufacturing PMI" and events[1].impact == 3 and events[1].actual == "54.1" and events[1].forecast == "55.0" and events[1].previous == "55.4" and events[1].when == datetime(2027, 1, 5, 10, 0), events[1])
FRIDAY = page((8, "8:30am", "high", "Average Hourly Earnings m/m", "", "0.3%", "0.4%"), (8, "10:00am", "medium", "Prelim UoM Consumer Sentiment", "", "54.0", "52.9"))
check("a day by its date", says("day=jan8.2027", FRIDAY, "What news is coming out Friday") == "Friday: Average Hourly Earnings at 8:30 AM, and Prelim UoM Consumer Sentiment at 10 AM.", says("day=jan8.2027", FRIDAY, "What news is coming out Friday"))
check("today by its date", says("day=jan6.2027", TODAY, "What news is coming out Wednesday").startswith("Still to come today: Crude Oil Inventories"), says("day=jan6.2027", TODAY, "What news is coming out Wednesday"))
check("a day further off", says("day=jan8.2027", FRIDAY, "What news is coming out on the 8th", datetime(2026, 12, 30, 9, 0)).startswith("Friday, January 8: "), says("day=jan8.2027", FRIDAY, "What news is coming out on the 8th", datetime(2026, 12, 30, 9, 0)))
check("another day's page is still up", says("day=jan8.2027", TODAY, "What news is coming out Friday") == "" and says("day=tomorrow", TODAY, "Any red folder news tomorrow") == "", (says("day=jan8.2027", TODAY, "What news is coming out Friday"), says("day=tomorrow", TODAY, "Any red folder news tomorrow")))
check("red folder on a day", says("day=jan8.2027", FRIDAY, "Any red folder news on Friday") == "Red folder Friday: Average Hourly Earnings at 8:30 AM.", says("day=jan8.2027", FRIDAY, "Any red folder news on Friday"))
check("a page that isn't there yet", econ.events("<html>") == [] and says("day=today", "<html>", "What's coming out today?") == "")
check("the page has some of them twice: once each", len(econ.events(TODAY + TODAY)) == 2, len(econ.events(TODAY + TODAY)))
said = says("week=next", page((15, "8:30am", "high", "CPI m/m", "", "", ""), (15, "Tentative", "medium", "Treasury Currency Report", "", "", ""), (16, "All Day", "medium", "OPEC Meetings", "", "", "")), "What's coming out next week?")
check("no set time, and all day", said == "Next week: CPI Friday at 8:30 AM, Treasury Currency Report sometime Friday, and OPEC Meetings all day Saturday.", said)
JOBS = [(8, "8:30am", "high", "Average Hourly Earnings m/m", "0.3%", "0.3%", "0.2%"), (8, "8:30am", "high", "Non-Farm Employment Change", "76K", "60K", "-6K"), (8, "8:30am", "high", "Unemployment Rate", "4.0%", "4.0%", "4.0%")]
said = says("month=this", page(*[(*row[:4], "", "", row[6]) for row in JOBS]), "What are they expecting for the jobs report?")
check("no forecast yet, and payrolls are the ones that count", said == "The jobs report is Friday at 8:30 AM. There's no forecast up yet. Last time it was -6K.", said)
said = says("month=this", page(*[(*row[:4], "", *row[5:]) for row in JOBS]), "What are they expecting for the jobs report?")
check("with a forecast", said == "The jobs report is Friday at 8:30 AM. They expect 60K, and last time it was -6K.", said)
said = says("week=this", page(*JOBS), "How was the jobs report?", datetime(2027, 1, 8, 9, 0))
check("payrolls go first", said == "Non-Farm Employment Change came in at 76K. They expected 60K, and last time it was -6K. Average Hourly Earnings for the month came in at 0.3%, right where they expected. Last time it was 0.2%. Unemployment Rate came in at 4.0%, right where they expected. Last time it was 4.0%.", said)
check("a quiet day", says("day=tomorrow", page(), "What's coming out tomorrow?") == "Nothing's on the calendar tomorrow.", says("day=tomorrow", page(), "What's coming out tomorrow?"))

for which, source, asked, wanted in (
    ("day=today", TODAY, "What's left today?", "Still to come today: Crude Oil Inventories at 10:30 AM."),
    ("day=today", TODAY, "What came out today?", "ADP Non-Farm Employment Change came in at 91K. They expected 80K."),
    ("day=tomorrow", page((7, "8:30am", "high", "Unemployment Claims", "", "190K", "188K"), (7, "10:30am", "low", "Natural Gas Storage", "", "", "-92B")), "What's coming out tomorrow?", "Tomorrow: Unemployment Claims at 8:30 AM, and Natural Gas Storage at 10:30 AM."),
    ("day=tomorrow", page((7, "8:30am", "high", "Unemployment Claims", "", "190K", "188K"), (7, "10:30am", "low", "Natural Gas Storage", "", "", "-92B")), "Any red folder news tomorrow?", "Red folder tomorrow: Unemployment Claims at 8:30 AM."),
    ("day=tomorrow", page((7, "10:30am", "low", "Natural Gas Storage", "", "", "-92B")), "Any red folder news tomorrow?", "No red folder news tomorrow. Only Natural Gas Storage at 10:30 AM."),
    ("day=tomorrow", page(), "Any red folder news tomorrow?", "No red folder news tomorrow."),
    ("day=yesterday", page((5, "10:00am", "high", "ISM Manufacturing PMI", "54.1", "55.0", "55.4"), (5, "10:00am", "high", "JOLTS Job Openings", "7.61M", "7.70M", "7.74M")), "What came out yesterday?", "ISM Manufacturing PMI came in at 54.1. They expected 55.0. JOLTS Job Openings came in at 7.61M. They expected 7.70M."),
    ("week=this", WEEK, "What red folder news is left this week?", "Red folder left this week: Unemployment Claims Thursday at 8:30 AM, and Average Hourly Earnings, Non-Farm Employment Change and Unemployment Rate Friday at 8:30 AM."),
    ("week=this", WEEK, "What's coming out this week?", "The big ones left this week: Unemployment Claims Thursday at 8:30 AM, and Average Hourly Earnings, Non-Farm Employment Change and Unemployment Rate Friday at 8:30 AM."),
    # one of them, by name
    ("week=this", WEEK, "What did ADP come in at?", "ADP came in at 91K. They expected 80K, and last time it was 76K."),
    ("week=this", WEEK, "How was JOLTS?", "JOLTS came in at 7.61M yesterday. They expected 7.70M, and last time it was 7.74M."),
    ("week=this", WEEK, "What did jobless claims come in at?", "It isn't out yet. It comes out tomorrow at 8:30 AM. They expect 190K, and last time it was 188K."),
    ("week=this", WEEK, "What did crude inventories come in at?", "It isn't out yet. It comes out today at 10:30 AM, in 45 minutes. They expect -1.2M, and last time it was 5.0M."),
    ("week=this", WEEK, "What did CPI come in at?", ("go", CAL + "month=this")),
    ("month=this", MONTH, "What did CPI come in at?", "It isn't out yet. It comes out Wednesday, January 13 at 8:30 AM. For the month they expect 0.3%, and last time it was 0.1%."),
    ("month=this", MONTH, "When's CPI?", "CPI is Wednesday, January 13 at 8:30 AM."),
    ("month=this", MONTH, "When's the next Fed meeting?", "The Fed decision is Wednesday, January 27 at 2 PM."),
    ("month=this", MONTH, "When's the jobs report?", ("go", CAL + "month=next")),
    ("month=next", page((31 + 5, "8:30am", "high", "Non-Farm Employment Change", "", "", "60K")), "When's the jobs report?", "The jobs report is Friday, February 5 at 8:30 AM."),
    ("month=next", page((31 + 5, "8:30am", "high", "Unemployment Claims", "", "", "60K")), "When's the jobs report?", "I don't see the jobs report on the calendar this month or next."),
    ("month=this", MONTH, "When's ISM?", ("go", CAL + "month=next")),
    ("week=this", WEEK, "Is there CPI this week?", "No CPI this week."), ("week=this", WEEK, "Is the jobs report this week?", "Yes. The jobs report is Friday at 8:30 AM."), ("day=today", TODAY, "Is there CPI today?", "No CPI today."),
    ("month=this", MONTH, "What are they expecting for CPI?", "CPI is Wednesday, January 13 at 8:30 AM. For the month they expect 0.3%, and last time it was 0.1%."),
):
    said = says(which, source, asked)
    check(f"{asked}  ({which})", said == wanted, said)
said = says("day=today", TODAY, "What's coming out today?", datetime(2027, 1, 6, 15, 0))
check("late in the day", said == "It's all out for today. ADP Non-Farm Employment Change came in at 91K. They expected 80K.", said)
said = says("week=this", page((6, "8:30am", "high", "Core CPI m/m", "0.3%", "0.2%", "0.3%"), (6, "8:30am", "high", "CPI m/m", "0.3%", "0.3%", "0.1%"), (6, "8:30am", "high", "CPI y/y", "3.1%", "2.9%", "3.0%")), "What did CPI come in at?")
check("several numbers at once", said == "Core CPI for the month came in at 0.3%. They expected 0.2%, and last time it was 0.3%. CPI for the month came in at 0.3%, right where they expected. Last time it was 0.1%. CPI for the year came in at 3.1%. They expected 2.9%, and last time it was 3.0%.", said)
said = says("week=this", page((6, "8:30am", "high", "CPI m/m", "", "0.3%", "0.1%")), "What did CPI come in at?")
check("out, but the number isn't up", said == "It came out today at 8:30 AM, and the number isn't on the calendar yet.", said)
said = says("day=tomorrow", page((7, "2:00am", "high", "GDP m/m", "", "", "", "GBP"), (7, "8:30am", "high", "Core PPI m/m", "", "", "")), "What's coming out tomorrow?")
check("other places say whose it is", said == "Tomorrow: GDP for the UK at 2 AM, and Core PPI at 8:30 AM.", said)

# asking
controls.FRONT.update(app="com.apple.Safari", page="https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21", title="")
for said, where in {"When's CPI?": "month=this", "When is the next CPI report?": "month=this", "When does CPI come out?": "month=this", "What time is CPI tomorrow?": "day=tomorrow", "When's the next Fed meeting?": "month=this", "When does the Fed meet?": "month=this", "When's NFP?": "month=this", "When is the jobs report?": "month=this", "What day is PPI?": "month=this", "Is there CPI this week?": "week=this", "Is CPI tomorrow?": "day=tomorrow", "Do we have claims tomorrow?": "day=tomorrow",
                   "What did CPI come in at?": "week=this", "How did CPI come in?": "week=this", "How was the jobs report?": "week=this", "What was the CPI number?": "week=this", "What did jobless claims come in at this morning?": "week=this", "Was CPI hot?": "week=this", "Did CPI beat?": "week=this", "What was PPI today?": "week=this", "How'd the jobs report look?": "week=this", "What were crude inventories?": "week=this", "What did the Fed do?": "week=this",
                   "What are they expecting for CPI?": "month=this", "What's the forecast for NFP?": "month=this", "What's expected for jobless claims?": "month=this", "What came out today?": "day=today", "What came out this morning?": "day=today", "What news came out today?": "day=today", "When's Powell speaking?": "month=this", "When do we get CPI?": "month=this", "How long until CPI?": "month=this", "When do they announce rates?": "month=this", "Tell me what CPI was": "week=this", "What's CPI expected to be?": "month=this", "What are we looking for on CPI?": "month=this", "What's the CPI forecast?": "month=this", "What do they expect for the jobs report?": "month=this", "What's the consensus on PPI?": "month=this", "When are the Fed minutes?": "month=this"}.items():
    did = right_now.look_up(said)
    check(f"{said}", did == ("url", CAL + where), did)
for said in ("When's triple witching?", "What is CPI?", "Explain CPI", "What does CPI stand for?", "What did CPI do in 2022?", "How does CPI affect the market?", "Why was CPI so hot?", "What happened to inflation in 2008?", "When's my dentist appointment?", "When does class start?", "How was your day?", "How was the meeting?", "What did he say?", "What should I do about CPI?", "Will CPI move the market?", "What was the score?", "When do they play?", "Did we beat Clemson?", "What came out in 1994?", "How was the movie?", "How long until lunch?", "When do we get there?", "What's the forecast for tomorrow?", "What do they expect from me?", "What's Nvidia expected to do?"):
    did = right_now.look_up(said)
    check(f"not the calendar: {said}", not did or "forexfactory" not in str(did[1]), did)
controls.FRONT.update(app="com.anthropic.claudefordesktop", page="", title="")
check("typed to Claude, it's for Claude", not commands.parse("How was the jobs report?"), commands.parse("How was the jobs report?"))
controls.FRONT.update(app="com.apple.Safari", page="https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21", title="")
check("on a chart", commands.parse("What did CPI come in at?") == ("url", CAL + "week=this"), commands.parse("What did CPI come in at?"))

print(f"{checked} checks on the economic calendar, {wrong} wrong")
sys.exit(bool(wrong))
