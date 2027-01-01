"""Checks "let me know when MNQ hits 22,000": what counts as one, which price you meant, and when it goes off. Run: python3 test_price_watch.py"""

import subprocess
import re
import sys
import tempfile
import threading
import time
import types
from datetime import datetime
from pathlib import Path

import commands
import controls
import hud
import lessons
import mac
import price_watch
import right_now
import safari
import scripts

lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"  # yours is left alone
scripts.SETTINGS = Path(tempfile.mkdtemp()) / "my_speed.json"
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Calendar", "Reminders")}
CHART, CLAUDE, MNQ = "https://www.tradingview.com/chart/?symbol=", "com.anthropic.claudefordesktop", "CME_MINI:MNQ1!"
checked = wrong = 0
right_now.new_york = lambda: datetime(2026, 12, 28, 11, 0)  # a Monday morning with the market open, whenever this runs


def check(what, got, wanted=True):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def ask(text, where="notes"):
    page, title = {"chart": (CHART + "NVDA", "NVDA 187.54 \u25b2 +1.2%"), "news": ("https://www.cnbc.com/", "CNBC")}.get(where, ("", ""))
    controls.FRONT.update(app=CLAUDE if where == "claude" else "com.apple.Safari" if page else "com.apple.Notes", page=page, title=title)
    commands.DID.clear()
    commands.OPENED.clear()
    commands.LAST.clear()
    return commands.parse(commands.fix_words(text))


# what counts as asking for one
for text, symbol, marks in (
    ("Let me know when MNQ hits 22,000", MNQ, [("hits", "22,000")]), ("Alert me when MNQ hits 22000", MNQ, [("hits", "22000")]), ("Can you let me know if MNQ breaks 22,000", MNQ, [("hits", "22,000")]), ("Tell me when Nvidia hits 200", "NVDA", [("hits", "200")]),
    ("Notify me if Tesla drops below 300", "TSLA", [("below", "300")]), ("Alert me if Nvidia goes above 200", "NVDA", [("above", "200")]), ("Let me know once Apple gets over 300 dollars", "AAPL", [("above", "300 dollars")]), ("Give me a heads up when IonQ gets below 40", "IONQ", [("below", "40")]),
    ("Set a price alert on MNQ at 22,000", MNQ, [("hits", "22,000")]), ("Set an alert for Nvidia at 200", "NVDA", [("hits", "200")]), ("Set an alert at 200 on Nvidia", "NVDA", [("hits", "200")]), ("Watch for 22,000 on MNQ", MNQ, [("hits", "22,000")]),
    ("Let me know when MNQ hits 22,000 or 21,900", MNQ, [("hits", "22,000"), ("hits", "21,900")]), ("Let me know if Nvidia is up 5 percent", "NVDA", [("up percent", "5")]), ("Tell me when Tesla drops 3 percent", "TSLA", [("down percent", "3")]),
    ("Let me know when MNQ moves 50 points", MNQ, [("up points", "50"), ("down points", "50")]), ("Ping me when MNQ goes up 100 points", MNQ, [("up points", "100")]), ("Ping me when the S&P gets to 7000", "SP:SPX", [("hits", "7000")]), ("Let me know when Bitcoin hits a hundred thousand", "COINBASE:BTCUSD", [("hits", "a hundred thousand")]),
):
    for where in ("notes", "claude", "chart"):
        got = ask(text, where)
        check(f"{text}  (in {where})", got and got[0] == "price watch" and (got[1][0], got[1][1], got[1][3]), ("set", symbol, marks))
# two prices, two ways or two names in one sentence
ABOVE, BELOW, HITS = (lambda price: ("above", price)), (lambda price: ("below", price)), (lambda price: ("hits", price))
UP, DOWN = (lambda many, kind="points": (f"up {kind}", many)), (lambda many, kind="points": (f"down {kind}", many))
for text, symbol, marks in (
    ("Let me know when MNQ goes above 28,012 or below 28,002", MNQ, [ABOVE("28,012"), BELOW("28,002")]), ("Let me know when MNQ goes above 28,012, or below 28,002.", MNQ, [ABOVE("28,012"), BELOW("28,002")]),
    ("Alert me if Nvidia goes over 200 or under 180", "NVDA", [ABOVE("200"), BELOW("180")]), ("Tell me when MNQ breaks above 28,012 or below 28,002", MNQ, [ABOVE("28,012"), BELOW("28,002")]),
    ("Let me know if MNQ is above 28,012 or below 28,002", MNQ, [ABOVE("28,012"), BELOW("28,002")]), ("Let me know when MNQ goes below 28,002 or above 28,012", MNQ, [BELOW("28,002"), ABOVE("28,012")]),
    ("Let me know when MNQ hits 28,012 and when it hits 28,002", MNQ, [HITS("28,012"), HITS("28,002")]), ("Let me know when MNQ hits 28,012 and 28,002", MNQ, [HITS("28,012"), HITS("28,002")]),
    ("Let me know when MNQ hits either 28,012 or 28,002", MNQ, [HITS("28,012"), HITS("28,002")]), ("Let me know when MNQ goes above 28,012 and below 28,002", MNQ, [ABOVE("28,012"), BELOW("28,002")]),
    ("Set alerts on MNQ at 28,012 and 28,002", MNQ, [HITS("28,012"), HITS("28,002")]), ("Set an alert on MNQ at 28,012 and another at 28,002", MNQ, [HITS("28,012"), HITS("28,002")]),
    ("Set an alert on MNQ at 28,012 and one at 28,002", MNQ, [HITS("28,012"), HITS("28,002")]), ("Set two alerts on MNQ, 28,012 and 28,002", MNQ, [HITS("28,012"), HITS("28,002")]),
    ("Set an alert for MNQ above 28,012", MNQ, [ABOVE("28,012")]), ("Set an alert for MNQ below 28,002", MNQ, [BELOW("28,002")]), ("Set an alert on MNQ above 28,012 or below 28,002", MNQ, [ABOVE("28,012"), BELOW("28,002")]),
    ("Alert me on MNQ above 28,012 and below 28,002", MNQ, [ABOVE("28,012"), BELOW("28,002")]), ("Let me know when Nvidia hits 200, 210 or 220", "NVDA", [HITS("200"), HITS("210"), HITS("220")]),
    ("Let me know if MNQ goes up or down 50 points", MNQ, [UP("50"), DOWN("50")]), ("Let me know if MNQ goes 50 points up or down", MNQ, [UP("50"), DOWN("50")]), ("Let me know if MNQ moves 50 points either way", MNQ, [UP("50"), DOWN("50")]),
    ("Let me know if MNQ goes up 50 points or down 30 points", MNQ, [UP("50"), DOWN("30")]), ("Let me know if MNQ goes up 50 or down 30 points", MNQ, [UP("50"), DOWN("30")]),
    ("Let me know if Nvidia is up 5 percent or down 5 percent", "NVDA", [UP("5", "percent"), DOWN("5", "percent")]), ("Let me know if Nvidia is up or down 5 percent", "NVDA", [UP("5", "percent"), DOWN("5", "percent")]),
    ("Let me know if Nvidia moves 5 percent either way", "NVDA", [UP("5", "percent"), DOWN("5", "percent")]), ("Let me know if Nvidia moves 5 percent", "NVDA", [UP("5", "percent"), DOWN("5", "percent")]),
    ("Let me know if Nvidia drops 5 percent or gains 5 percent", "NVDA", [DOWN("5", "percent"), UP("5", "percent")]), ("Let me know if Nvidia moves more than 5% today", "NVDA", [UP("5", "percent"), DOWN("5", "percent")]),
    ("Let me know when MNQ crosses 28,000 in either direction", MNQ, [HITS("28,000")]), ("Let me know when MNQ reclaims 28,000", MNQ, [ABOVE("28,000")]),
    ("Let me know when MNQ breaks out of 28,000 to 28,100", MNQ, [ABOVE("28,100"), BELOW("28,000")]), ("Let me know when MNQ leaves the 28,000 to 28,100 range", MNQ, [ABOVE("28,100"), BELOW("28,000")]),
    ("Let me know if MNQ goes outside of 28,100 and 28,000", MNQ, [ABOVE("28,100"), BELOW("28,000")]), ("Let me know when gold goes above 4,000 or below 3,900", "TVC:GOLD", [ABOVE("4,000"), BELOW("3,900")]),
    ("Ping me when Bitcoin goes over 100k or under 90k", "COINBASE:BTCUSD", [ABOVE("100k"), BELOW("90k")]), ("Let me know when MNQ gets back above 28,000 or loses 27,900", MNQ, [ABOVE("28,000"), BELOW("27,900")]),
    ("Give me a heads up when MNQ is over twenty eight one hundred or under twenty eight thousand", MNQ, [ABOVE("twenty eight one hundred"), BELOW("twenty eight thousand")]),
):
    for where in ("notes", "claude", "chart"):
        got = ask(text, where)
        check(f"{text}  (in {where})", got and got[0] == "price watch" and (got[1][0], got[1][1], got[1][3]), ("set", symbol, marks))
for text, marks in (
    ("Alert me above 200 or below 180", [ABOVE("200"), BELOW("180")]), ("Alert me above 200", [ABOVE("200")]), ("Alert me below 180", [BELOW("180")]), ("Let me know if it goes over 200 or under 180", [ABOVE("200"), BELOW("180")]),
    ("Set an alert at 200 and 180", [HITS("200"), HITS("180")]), ("Alert me if it breaks 200 or 180", [HITS("200"), HITS("180")]), ("Let me know at 190.50", [HITS("190.50")]), ("Ping me at 190.50 and 185", [HITS("190.50"), HITS("185")]),
    ("Give me a heads up at 190.50 or 185.25", [HITS("190.50"), HITS("185.25")]),
):
    got = ask(text, "chart")
    check(f"{text}, on a chart", got and got[0] == "price watch" and (got[1][1], got[1][3]), ("NVDA", marks))
for text, each in (
    ("Let me know when MNQ hits 28,012 and when Nvidia hits 200", [(MNQ, [HITS("28,012")]), ("NVDA", [HITS("200")])]), ("Let me know when MNQ hits 28,012 and Nvidia hits 200", [(MNQ, [HITS("28,012")]), ("NVDA", [HITS("200")])]),
    ("Let me know when Nvidia hits 200 or Tesla drops below 380", [("NVDA", [HITS("200")]), ("TSLA", [BELOW("380")])]), ("Set alerts on MNQ at 28,012 and Nvidia at 200", [(MNQ, [HITS("28,012")]), ("NVDA", [HITS("200")])]),
    ("Let me know when MNQ goes above 28,012 or below 28,002, or Nvidia hits 200", [(MNQ, [ABOVE("28,012"), BELOW("28,002")]), ("NVDA", [HITS("200")])]),
):
    for where in ("notes", "claude", "chart"):
        got = ask(text, where)
        check(f"{text}  (in {where})", got and got[0] == "steps" and [(kind, one[1], one[3]) for kind, one in got[1]], [("price watch", symbol, marks) for symbol, marks in each])
for text, marks in (("Let me know when MNQ gets up to 28,100 or down to 27,900", [HITS("28,100"), HITS("27,900")]), ("Let me know if MNQ breaks 28,100 to the upside or 27,900 to the downside", [HITS("28,100"), HITS("27,900")]),
    ("Alert me on MNQ at 28,100 on the upside and 27,900 on the downside", [HITS("28,100"), HITS("27,900")]), ("Let me know when MNQ hits 28,100 then 28,200", [HITS("28,100"), HITS("28,200")]),
    ("Set an alarm when MNQ hits 28,100", [HITS("28,100")]), ("Set an alarm for MNQ at 28,100", [HITS("28,100")])):
    for where in ("notes", "claude", "chart"):
        got = ask(text, where)
        check(f"{text}  (in {where})", got and got[0] == "price watch" and (got[1][0], got[1][1], got[1][3]), ("set", MNQ, marks))
for text, wanted in (
    ("Move my MNQ alert to 28,200", ("change", MNQ, "28,200", "")), ("Change my alert to 28,200", ("change", "", "28,200", "")), ("Raise the alert on MNQ to 28,200", ("change", MNQ, "28,200", "")), ("Change the MNQ alert from 28,100 to 28,200", ("change", MNQ, "28,200", "28,100")),
    ("Move the 28,100 alert to 28,200", ("change", "", "28,200", "28,100")), ("Bump my alert up to 28,200", ("change", "", "28,200", "")),
    ("Cancel the alert at 28,100", ("stop", "", "28,100")), ("Cancel the 28,100 alert", ("stop", "", "28,100")), ("Take off the MNQ alert at 28,100", ("stop", MNQ, "28,100")), ("Cancel the alert on MNQ at 28,100", ("stop", MNQ, "28,100")),
    ("Cancel both alerts", ("stop", "")), ("Cancel both of my alerts", ("stop", "")), ("Never mind the alert", ("stop", "")), ("Never mind that MNQ alert", ("stop", MNQ)),
    ("How many alerts do I have?", ("list",)), ("What are my alerts?", ("list",)), ("Is my alert still on?", ("list",)), ("Is the MNQ alert still on?", ("list",)), ("Are my alerts on?", ("list",)), ("Are you still watching MNQ?", ("list",)),
):
    for where in ("notes", "claude", "chart"):
        check(f"{text}  (in {where})", ask(text, where), ("price watch", wanted))
for text in ("Are you still watching the kids?", "Is the alert banner still on?", "Change my alarm to 7", "Move my meeting to 3", "Set an alarm for 7", "Set an alarm for Target at 5", "Set an alarm for work at 7", "Cancel my 7 AM alarm", "Change the alert text to red", "How many alerts did the system send?", "Never mind the error"):
    for where in ("notes", "claude"):
        check(f"not a price alert: {text}  (in {where})", (ask(text, where) or [""])[0] != "price watch")
for text in (  # these are for Claude, or for something else
    "Let me know when MNQ is above 28,000 and below 28,100", "Tell me if MNQ is above 28,000 or below 27,900", "Let me know if revenue is above 100 or below 50", "Let me know when the function returns more than 5 or less than 2",
    "Let me know if my score is over 90 or under 70", "Alert me if the temperature goes above 100 or below 32", "Tell me if Nvidia is up or down", "Let me know if you want more or less than 5", "Let me know when you're done and 5 more things",
    "Let me know if x is greater than 5 or y is less than 3", "Let me know which stocks are up or down 5 percent", "Warn me if the user enters a number above 100 or below 0", "Let me know if it's over 9 or under 5",
):
    for where in ("notes", "claude"):
        got = ask(text, where)
        check(f"not a price alert: {text}  (in {where})", not (got and ("price watch" in (got[0], *(step[0] for step in got[1] if got[0] == "steps")))))
for text, marks in (("Let me know when it hits 200", [("hits", "200")]), ("Tell me when this gets above 190", [("above", "190")]), ("Set a price alert at 190", [("hits", "190")]), ("Alert me at 187.50", [("hits", "187.50")]), ("Set an alert at 200", [("hits", "200")]), ("Alert me at 200", [("hits", "200")])):
    got = ask(text, "chart")
    check(f"{text}, on a chart", got and got[0] == "price watch" and (got[1][1], got[1][3]), ("NVDA", marks))
    got = ask(text, "news")
    check(f"{text}, with no chart around", not got or got[0] != "price watch")
got = ask("Pull up MNQ and let me know when it hits 22,000", "chart")
check("one step of two, and \"it\" is the one you just named", got and got[0] == "steps" and got[1][1][1][:2], ("set", MNQ))
for text in ("Tell me when Nvidia hit 200", "Tell me if Nvidia is above 200", "Tell me if the S&P is above its 200 day moving average", "Let me know when you're done", "Let me know if that works", "Let me know when the page hits 100 percent",
             "Let me know what you think of Nvidia at 200", "Remind me at 5", "Remind me when I get home", "Let me know when it's done", "Alert me at 9", "Alert me at 930", "Set an alarm for 7", "Alert me in 10 minutes", "Buy Nvidia when it hits 180", "Let me know when we get to 10 users", "Look for 300 on Netflix", "Tell me when Zoom is at 5", "Let me know when Apple reports", "Set an alert for Nvidia earnings", "Let me know when Apple hits 3 trillion"):
    for where in ("notes", "chart", "claude"):
        got = ask(text, where)
        check(f"{text}  (in {where}): something else", not got or got[0] != "price watch")
for text, wanted in (("Cancel my price alerts", ("stop", "")), ("Turn off my alerts", ("stop", "")), ("Cancel the alert on Nvidia", ("stop", "NVDA")), ("Delete the MNQ alert", ("stop", MNQ)), ("What alerts do I have", ("list",)), ("Show me my price alerts", ("list",)), ("What are you watching", ("list",))):
    check(text, ask(text), ("price watch", wanted))
for where in ("notes", "chart"):
    got = ask("Buy Nvidia when it hits 180", where)
    check(f"an order with a condition is still an order  (in {where})", got and got[0] == "refuse" and "let me know when" in got[1])
check("and, said to Claude, it isn't shopping", ask("Buy Nvidia when it hits 180", "claude"), None)
for text in ("Set an alert for 5 PM", "Let me know when it's 5 o'clock", "Let me know when the market opens"):
    got = ask(text)
    check(f"{text}: a reminder", (got or ("",))[0], "reminder")

# what those sound like through a microphone
for text, symbol, marks in (("Alert me of Nvidia, it drops below 180.", "NVDA", [("below", "180")]), ("Tell me when Nvidia, a hit's 200.", "NVDA", [("hits", "200")]), ("Let me know when an NQ moves 50 points.", MNQ, [("up points", "50"), ("down points", "50")]),
                            ("Let me know if Tesla is a 5%.", "TSLA", [("up percent", "5")]), ("Set a price alert on the MNQ at $21,900.", MNQ, [("hits", "$21,900")]), ("Let me know when MNQ hits 9.50", MNQ, [("hits", "9.50")]), ("Let me know when MNQ hits 9:50", MNQ, [("hits", "9:50")])):
    got = ask(text)
    check(text, got and got[0] == "price watch" and (got[1][1], got[1][3]), (symbol, marks))
got = ask("Let me know when it hits to 100.", "chart")
check("two hundred, written down as to 100", got and got[1][3], [("hits", "200")])
check("cancel, misheard", ask("Hansel my price alerts."), ("price watch", ("stop", "")))

# and something to do when it gets there
for text, symbol, marks, does in (
    ("When MNQ hits 22,000, open my Topstep dashboard", MNQ, [("hits", "22,000")], "open my Topstep dashboard"), ("When MNQ hits 22,000 pull up the five minute chart of MNQ", MNQ, [("hits", "22,000")], "pull up the five minute chart of MNQ"),
    ("If Nvidia drops below 180 open CNBC", "NVDA", [("below", "180")], "open CNBC"), ("Open CNBC when Nvidia drops below 180", "NVDA", [("below", "180")], "Open CNBC"), ("Once Apple gets over 300, turn the volume up and open TradingView", "AAPL", [("above", "300")], "turn the volume up and open TradingView"),
    ("When MNQ hits 22,000 let me know and open my Topstep dashboard", MNQ, [("hits", "22,000")], "open my Topstep dashboard"), ("Let me know when MNQ hits 22,000 and open my Topstep dashboard", MNQ, [("hits", "22,000")], "open my Topstep dashboard"),
    ("As soon as Tesla is up 5 percent, open CNBC", "TSLA", [("up percent", "5")], "open CNBC"), ("When MNQ hits 22,000 or 21,900, open CNBC", MNQ, [("hits", "22,000"), ("hits", "21,900")], "open CNBC"), ("When MNQ hits 22,000, ask Claude what's moving the market", MNQ, [("hits", "22,000")], "ask Claude what's moving the market"),
    ("Shannon, when MNQ hits 22,000, then open CNBC", MNQ, [("hits", "22,000")], "open CNBC"),
):
    for where in ("notes", "claude", "news"):
        got = ask(text, where)
        check(f"{text}  (in {where})", got and got[0] == "price watch" and len(got[1]) == 5 and (got[1][1], got[1][3], got[1][4]), (symbol, marks, does))
for text in ("When MNQ hits 22,000 buy two contracts", "When MNQ hits 22,000, sell", "When MNQ hits 22,000 close my position", "If Nvidia drops below 180 open a short position", "When oil hits 80 open a long", "When MNQ hits 22,000 click buy", "When MNQ hits 22,000 press the buy button", "If Nvidia hits 200 sell half", "When MNQ hits 22,000 flatten everything",
             "When MNQ hits 22,000 scroll down", "When MNQ hits 22,000 what should I do", "When Nvidia hits 200 I'm selling", "When MNQ hits 22,000 let me know", "When MNQ hits 22,000 empty the trash", "When MNQ hits 22,000 shut down my Mac", "What do I do when MNQ hits 22,000", "Open the chart when you can", "When I hit 22,000 followers open Instagram"):
    for where in ("notes", "claude", "news"):
        got = ask(text, where)
        check(f"{text}  (nothing to do by itself, in {where})", bool(got) and got[0] == "price watch" and len(got[1]) > 4, False)

# which price you meant, going by where it is now
for said, now, way, at in (
    ("22,000", 21987.25, "hits", 22000), ("twenty two thousand", 21987.25, "hits", 22000), ("21.950", 21987.25, "hits", 21950), ("21 950", 21987.25, "hits", 21950), ("nine fifty", 21987.25, "hits", 21950), ("9.50", 21987.25, "hits", 21950), ("9:50", 21987.25, "hits", 21950), ("9.50", 9.12, "hits", 9.5), ("950", 21987.25, "hits", 21950), ("twenty one nine fifty", 21987.25, "hits", 21950),
    ("22", 21987.25, "hits", 22000), ("22k", 21987.25, "hits", 22000), ("22 5", 21987.25, "hits", 22500), ("22.5", 21987.25, "above", 22500), ("50", 6932.5, "hits", 6950), ("7000", 6932.5, "hits", 7000), ("69", 6932.5, "hits", 6900), ("sixty nine fifty", 6932.5, "hits", 6950), ("200", 187.54, "hits", 200),
    ("$180", 187.54, "below", 180), ("180 dollars", 187.54, "below", 180), ("187 50", 185.0, "hits", 187.5), ("one eighty seven fifty", 185.0, "hits", 187.5), ("40", 48.1, "below", 40), ("1.25", 1.18, "hits", 1.25), ("a hundred thousand", 87000, "hits", 100000), ("5", 187.54, "hits", None),
):
    check(f"{said}, with it at {now}", price_watch.meant(said, now, way), at)

# the price in a tab's name
tab = lambda title, page=CHART + "X": {"address": page, "title": title}
check("read off the tabs", price_watch.on_the_tabs([tab("MNQ1! 21,987.25 \u25b2 +0.46% Unnamed"), tab("NVDA 187.54 \u25bc \u22121.2% Unnamed"), tab("SPX 6,932.05"), tab("BTCUSD 87,123 \u25b2 +2.01% My layout"), tab("Live stock charts \u2014 TradingView"), tab("NVDA 1 thing to know", "https://www.cnbc.com/a")]),
      {"MNQ1!": (21987.25, 0.46), "NVDA": (187.54, -1.2), "SPX": (6932.05, None), "BTCUSD": (87123.0, 2.01)})
old, new = {**tab("NVDA 187.54"), "window": "3", "current": True}, {**tab("NVDA 188.10"), "window": "9", "current": True}
check("open twice: the one in front counts, because a covered one can be showing an old price", [price_watch.on_the_tabs(both) for both in ([new, old], [new, {**old, "current": False}], [{**old, "current": False}, new])], [{"NVDA": (188.1, None)}] * 3)
check("one month's contract is the same price", [price_watch.price_in({"MNQH2027": (22010.0, 0.5), "NVDA": (187.54, 1.0)}, symbol) for symbol in (MNQ, "CME_MINI:ES1!", "NVDA", "AMD")], [(22010.0, 0.5), None, (187.54, 1.0), None])
check("and shown the way prices are written", [price_watch.shown(p) for p in (22000.0, 21987.25, 187.5, 0.0512)], ["22,000", "21,987.25", "187.50", "0.0512"])

# setting one, on a pretend Mac
SAID, SPOKEN, OPENED, NOW = [], [], [], {}
price_watch.tell = hud.tell = lambda text, *_: SAID.append(text)
hud.show = lambda text, *_: SAID.append(text)
mac.speak = lambda text: SPOKEN.append(text) or True
mac.run = lambda *_: (True, "", "")
really_open, safari.open_page = safari.open_page, lambda page, new_tab=False: OPENED.append((page, new_tab)) or NOW.update({"NVDA": (187.54, 1.2)}) or True
price_watch.looked_at = lambda: dict(NOW)
begin, price_watch.begin, real_sleep = price_watch.begin, lambda: None, time.sleep
maybe_late, price_watch.maybe_late = price_watch.maybe_late, lambda *_: False  # as if you pay for live futures. The other way is further down


def wait_until(it_is):
    until = time.time() + 5
    while not it_is() and time.time() < until:
        real_sleep(0.01)


subprocess.run = lambda *_, **__: None
price_watch.time.sleep = lambda _: None


def fresh(**prices):
    price_watch.WATCHING.clear()
    for kept in (SAID, SPOKEN, OPENED, NOW):
        kept.clear()
    NOW.update({"MNQ1!" if name == "MNQ" else name: price for name, price in prices.items()})


fresh(MNQ=(21987.25, 0.46))
check("set", price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")])) and SAID, ["I'll tell you when MNQ hits 22,000. It's at 21,987.25 now. Keep its chart open, and I'll keep your screen on."])
check("nothing yet", price_watch.look({"MNQ1!": (21999.75, 0.5)}), [])
ready = price_watch.look({"MNQ1!": (22000.0, 0.51)})
check("there", [(watch["said"], price) for watch, price in ready], [("hit 22,000", 22000.0)])
price_watch.ring(*ready[0])
check("and it says so", (SPOKEN, "MNQ hit 22,000. It's at 22,000." in SAID), (["MNQ hit 22,000"], True))
check("only once", (price_watch.look({"MNQ1!": (22010.0, 0.52)}), price_watch.WATCHING), ([], []))
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000"), ("hits", "21,900")]))
check("either side", (len(price_watch.WATCHING), "hits 22,000 or 21,900" in SAID[-1]), (2, True))
check("the lower one", [watch["said"] for watch, _ in price_watch.look({"MNQ1!": (21899.0, 0.1)})], ["hit 21,900"])
check("the other one stays", [watch["said"] for watch in price_watch.WATCHING], ["hit 22,000"])
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("up points", "50"), ("down points", "50")]))
check("50 points either way", sorted(watch["at"] for watch in price_watch.WATCHING), [21937.25, 22037.25])
fresh(NVDA=(187.54, 1.2))
price_watch.do(("set", "NVDA", "NVIDIA", [("up percent", "5")]))
check("up 5 percent today", (SAID[-1], price_watch.look({"NVDA": (195.0, 4.9)}), len(price_watch.look({"NVDA": (195.8, 5.0)}))), ("I'll tell you when NVIDIA is up 5 percent. It's at 187.54 now. Keep its chart open, and I'll keep your screen on.", [], 1))
fresh(NVDA=(187.54, 1.2))
price_watch.do(("set", "NVDA", "NVIDIA", [("above", "180")]))
check("it's already there", (SAID, price_watch.WATCHING), (["NVIDIA is already above 180. It's at 187.54."], []))
price_watch.do(("set", "NVDA", "NVIDIA", [("hits", "5")]))
check("a price that can't be right", (SAID[-1], price_watch.WATCHING), ("NVIDIA is at 187.54 now. Which price should I watch for?", []))
fresh()
price_watch.do(("set", "NVDA", "NVIDIA", [("hits", "200")]))
check("its chart wasn't open", (OPENED, len(price_watch.WATCHING), "Opening NVIDIA's chart" in SAID[0]), ([(CHART + "NVDA", True)], 1, True))
price_watch.do(("set", "NVDA", "NVIDIA", [("hits", "200")]))
check("asking twice is one alert", len(price_watch.WATCHING), 1)

# doing something when it gets there
DUE = []
mac.due = lambda does, late=0: DUE.append(does)
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")], "open my Topstep dashboard"))
check("it says what it will do", SAID, ["I'll tell you when MNQ hits 22,000, then \u201copen my Topstep dashboard\u201d. It's at 21,987.25 now. Keep its chart open, and I'll keep your screen on."])
check("and that's written down with it", [watch.get("then") for watch in scripts.settings()["watching"]], ["open my Topstep dashboard"])
price_watch.do(("list",))
check("and it's in the list", SPOKEN[-1], "I'll tell you when MNQ hits 22,000, then \u201copen my Topstep dashboard\u201d.")
price_watch.do(("change", "", "22,100", ""))
check("moving the price keeps it", [(watch["at"], watch.get("then")) for watch in price_watch.WATCHING], [(22100.0, "open my Topstep dashboard")])
check("not before it's there", (price_watch.look({"MNQ1!": (22050.0, 0.5)}), DUE), ([], []))
price_watch.ring(*price_watch.look({"MNQ1!": (22100.0, 0.51)})[0])
check("then it does it, once, after telling you", (SPOKEN[-1], DUE), ("MNQ hit 22,100", ["open my Topstep dashboard"]))
fresh(MNQ=(21987.25, 0.46))
DUE.clear()
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000"), ("hits", "21,900")], "open CNBC"))
price_watch.ring(*price_watch.look({"MNQ1!": (21899.0, 0.1)})[0])
check("either price does it", DUE, ["open CNBC"])
price_watch.do(("instead", MNQ, "MNQ", [("hits", "22,100")], "open CNBC"))
check("make that 22,100", [(watch["at"], watch.get("then")) for watch in price_watch.WATCHING], [(22100.0, "open CNBC")])
fresh()
price_watch.do(("set", "NVDA", "NVIDIA", [("hits", "200")]))

# hearing about them, and taking them off
price_watch.do(("list",))
check("what alerts do I have?", SPOKEN[-1], "I'll tell you when NVIDIA hits 200.")
price_watch.do(("stop", MNQ))
check("one you don't have", (SPOKEN[-1], len(price_watch.WATCHING)), ("I wasn't watching that one.", 1))
price_watch.do(("stop", "NVDA"))
check("stop", (SPOKEN[-1], price_watch.WATCHING), ("Okay, I'm not watching NVIDIA anymore.", []))
price_watch.do(("stop", ""))
check("nothing to stop", SPOKEN[-1], "You don't have any price alerts.")

# a chart you closed, and one that has gone to sleep
def pass_time(prices, seconds, begin):
    """Looks every three seconds, the way it does on the Mac. Returns when it stopped."""
    for later in range(0, seconds + 1, 3):
        price_watch.look(prices, begin + later)
    return begin + seconds


ASLEEP = "MNQ's chart stopped updating, so I can't watch its price. Click on it, and reload the page if the price still doesn't move."
OWN = "MNQ's chart stopped updating. For a price you can't miss, use TradingView's own alert: click on the chart, then press the left Option key and A."
WAITING = "MNQ's chart stopped updating, so that alert is waiting. Click on the chart to wake it up."
SIGHT = {}  # which charts you can see
price_watch.in_view = lambda symbols: {symbol: SIGHT.get(symbol, False) for symbol in symbols}
market, futures, start = price_watch.trading, price_watch.futures_trade, time.time()


def hours(stocks=True, others=True):
    price_watch.trading, price_watch.futures_trade = lambda: stocks, lambda: others


hours()
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
now = pass_time({}, 60, start)
check("gone for a minute: nothing said", (len(SAID), SPOKEN), (1, []))
now = pass_time({}, 140, now)
check("gone for two: said once, out loud", SPOKEN, ["I can't see MNQ's price anymore. Open its chart, and I'll keep watching."])
check("back again, and past it", [watch["name"] for watch, _ in price_watch.look({"MNQ1!": (22005.0, 0.6)}, now + 3)], ["MNQ"])
hours(False, False)
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
pass_time({}, 200, start)
check("while it doesn't trade, only on the screen", (SPOKEN, SAID[-1]), ([], "I can't see MNQ's price anymore. Open its chart, and I'll keep watching."))

hours()
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000"), ("below", "21,500")]))
now = pass_time({"MNQ1!": (21987.25, 0.46)}, 57, start)
check("a minute without a change, with the market open: not yet", SPOKEN, [])
now = pass_time({"MNQ1!": (21987.25, 0.46)}, 300, now)
check("then it says so out loud, once, for both alerts on that chart", SPOKEN, [ASLEEP])
price_watch.do(("list",))
check("and when you ask what alerts you have", SPOKEN[-1], "I'll tell you when MNQ hits 22,000. I'll tell you when MNQ is below 21,500. I can't see MNQ's price right now, so click on its chart.")
SPOKEN.pop()
now = pass_time({"MNQ1!": (21990.0, 0.47)}, 3, now)
check("moving again", (SAID[-1], SPOKEN), ("MNQ is moving again, and I'm watching it.", [ASLEEP]))
now = pass_time({"MNQ1!": (21990.0, 0.47)}, 90, now)
check("the second time it tells you about the sure way", SPOKEN, [ASLEEP, OWN])
now = pass_time({"MNQ1!": (21991.0, 0.47)}, 90, now)
check("after that it's only on the screen", (SPOKEN, SAID[-1]), ([ASLEEP, OWN], WAITING))
check("past the price while it was asleep: it still tells you, when it can see again", [watch["name"] for watch, _ in price_watch.look({"MNQ1!": (22040.0, 0.7)}, now + 3)], ["MNQ"])
check("without also saying it's moving again", "moving again" in SAID[-1], False)
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
pass_time({"MNQ1!": (21987.25, 0.46)}, 90, start)
check("a new alert on another day starts over", SPOKEN, [ASLEEP])

# two charts at once
BOTH = {"MNQ1!": (21987.25, 0.46), "NVDA": (187.54, 1.2)}
fresh(MNQ=(21987.25, 0.46), NVDA=(187.54, 1.2))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")])), price_watch.do(("set", "NVDA", "NVIDIA", [("hits", "190")]))
check("a second one", SAID[-1], "I'll tell you when NVIDIA hits 190. It's at 187.54 now. Keep both charts open, and I'll keep your screen on.")
now = pass_time(BOTH, 3, start)
now = pass_time({**BOTH, "NVDA": (187.6, 1.2)}, 24, now)
now = pass_time({**BOTH, "NVDA": (187.6, 1.2)}, 60, now)
check("both stopped within half a minute: said together", SPOKEN, ["MNQ's and NVIDIA's charts stopped updating, so I can't watch their prices. Click on each one, and reload the page if the price still doesn't move."])
now = pass_time({"MNQ1!": (21988.0, 0.46), "NVDA": (187.7, 1.2)}, 0, now)
check("and moving together", SAID[-1], "MNQ and NVIDIA are moving again, and I'm watching them.")
fresh(MNQ=(21987.25, 0.46), NVDA=(187.54, 1.2))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")])), price_watch.do(("set", "NVDA", "NVIDIA", [("hits", "190")]))
now = pass_time(BOTH, 60, start)
ready = price_watch.look({**BOTH, "NVDA": (190.0, 2.5)}, now + 3)
check("a price that's there comes before a chart that's stopped", ([watch["name"] for watch, _ in ready], SPOKEN), (["NVIDIA"], []))
price_watch.look(BOTH, now + 6)
check("which is said right after", SPOKEN, [ASLEEP])

fresh(MNQ=(21987.25, 0.46), NVDA=(187.54, 1.2), TSLA=(400.0, 0.5))
for symbol, name, mark in ((MNQ, "MNQ", "22,000"), ("NVDA", "NVIDIA", "190"), ("TSLA", "Tesla", "410")):
    price_watch.do(("set", symbol, name, [("hits", mark)]))
check("three of them", SAID[-1], "I'll tell you when Tesla hits 410. It's at 400 now. Keep all the charts open, and I'll keep your screen on.")
pass_time({**BOTH, "TSLA": (400.0, 0.5)}, 66, start)
check("all three stopped", SPOKEN, ["MNQ's, NVIDIA's and Tesla's charts stopped updating, so I can't watch their prices. Click on each one, and reload the page if the price still doesn't move."])

# a quiet market isn't a stopped chart
fresh(ABCD=(14.2, 0.1))
price_watch.do(("set", "NASDAQ:ABCD", "Abcd", [("hits", "15")]))
now = pass_time({"ABCD": (14.2, 0.1)}, 200, start)
check("a stock that doesn't trade much gets longer", SPOKEN, [])
pass_time({"ABCD": (14.2, 0.1)}, 60, now)
check("but not forever", len(SPOKEN), 1)
SIGHT.update({"NASDAQ:ABCD": True, MNQ: True})
fresh(ABCD=(14.2, 0.1))
price_watch.do(("set", "NASDAQ:ABCD", "Abcd", [("hits", "15")]))
now = pass_time({"ABCD": (14.2, 0.1)}, 1100, start)
check("with its chart in plain sight, much longer", SPOKEN, [])
pass_time({"ABCD": (14.2, 0.1)}, 200, now)
check("and then it says what to do", SPOKEN, ["Abcd's price hasn't moved in 20 minutes, so its chart may be stuck. Reload the page to be sure."])
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
pass_time({"MNQ1!": (21987.25, 0.46)}, 90, start)
check("MNQ never sits still for a minute, so that's stuck", SPOKEN, ["MNQ's price hasn't moved in a minute, so its chart may be stuck. Reload the page to be sure."])
SIGHT.clear()

fresh(NVDA=(187.54, 1.2))
hours(False, False)
price_watch.do(("set", "NVDA", "NVIDIA", [("hits", "190")]))
now = pass_time({"NVDA": (187.54, 1.2)}, 3600, start)
check("before the open, a stock can sit still", SPOKEN, [])
hours()
now = pass_time({"NVDA": (187.54, 1.2)}, 45, now)
check("and it isn't blamed for that right at the open", SPOKEN, [])
price_watch.look({"NVDA": (187.54, 1.2)}, now + 7200)
check("nor right after your Mac was asleep for two hours", SPOKEN, [])
price_watch.look({}, now + 14400), price_watch.look({}, now + 14403)
check("nor is a chart lost while the Mac slept", SPOKEN, [])

for behind, better in ((0, "use TradingView's own alert: click on the chart, then press the left Option key and A"), (10, "set the alert on the platform you trade on")):
    fresh(MNQ=(21987.25, 0.46))
    price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
    price_watch.WATCHING[0]["behind"], price_watch.STATE["naps"] = behind, 1
    price_watch.stopped(["MNQ"], False, 70)
    check(f"the second time, what's better ({behind} minutes behind)", SPOKEN, [f"MNQ's chart stopped updating. For a price you can't miss, {better}."])

tabs_first, safari.read_tabs = safari.read_tabs, lambda quietly=False: [{"address": CHART + name, "title": name} for name in ("MNQ", "NVDA", "TSLA")]
for in_sight in (False, True):
    fresh(MNQ=(21987.25, 0.46))
    price_watch.STATE["naps"] = 0
    price_watch.stopped(["MNQ"], in_sight, 70)
    check(f"three charts open is one too many for the free plan (in sight: {in_sight})", SPOKEN, ["MNQ's chart stopped updating, so I can't watch its price. You have 3 charts open, and TradingView's free plan only keeps 2 going. Close one you don't need, then press Restore connection on MNQ's."])
safari.read_tabs = tabs_first

# closing the Mac: nothing can be watched then, so it says so once you're back
fresh(MNQ=(21987.25, 0.46), NVDA=(187.54, 1.2))
sys.modules.setdefault("checkup", __import__("checkup"))
lid = {"open": True}
awake_for_real, sys.modules["checkup"].awake = sys.modules["checkup"].awake, lambda: lid["open"]
price_watch.STATE.update(ticked=None, blind=None)
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
price_watch.WATCHING[0]["since"] = start
SAID.clear()
for later in (0, 3, 6, 200, 203):
    price_watch.after_sleep(start + later)
check("a short nap isn't worth a word", SAID, [])
lid["open"] = False
for later in (4000, 4003, 7300, 7303):  # a closed Mac wakes up for a few seconds now and then
    price_watch.after_sleep(start + later)
check("nothing while it's still closed", SAID, [])
lid["open"] = True
price_watch.after_sleep(start + 7403)
check("back again: what it missed", SAID, ["Your Mac was asleep for 2 hours, so I couldn't watch MNQ. I'm watching it again."])
price_watch.after_sleep(start + 7406)
check("only once", len(SAID), 1)
price_watch.do(("set", "NVDA", "Nvidia", [("hits", "200")]))
price_watch.WATCHING[1]["since"] = start + 7407
SAID.clear()
price_watch.after_sleep(start + 7409), price_watch.after_sleep(start + 7409 + 2700)
check("two of them", SAID, ["Your Mac was asleep for 45 minutes, so I couldn't watch MNQ and Nvidia. I'm watching them again."])
price_watch.WATCHING.clear()
SAID.clear()
price_watch.after_sleep(start + 20000)
check("nothing to watch, nothing to say", SAID, [])
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
price_watch.WATCHING[0]["since"] = start + 20001
SAID.clear()
price_watch.after_sleep(start + 20003)
check("one you set after the nap wasn't missed", SAID, [])
sys.modules["checkup"].awake = awake_for_real
price_watch.STATE.update(ticked=None, blind=None)
fresh(MNQ=(21987.25, 0.46))
hours(False, True)
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
now = pass_time({"MNQ1!": (21987.25, 0.46)}, 280, start)
check("futures overnight can be slow", SPOKEN, [])
pass_time({"MNQ1!": (21987.25, 0.46)}, 40, now)
check("but not that slow", SPOKEN, [ASLEEP])
for symbol, stocks, others, wanted in ((MNQ, True, True, 60), ("NVDA", True, True, 60), ("NASDAQ:ABCD", True, True, 240), ("SP:SPX", True, True, 60), ("COINBASE:BTCUSD", False, False, 120), (MNQ, False, True, 300), (MNQ, False, False, None), ("NVDA", False, True, None)):
    hours(stocks, others)
    check(f"how long {symbol} can sit still (market {'open' if stocks else 'closed'}, futures {'open' if others else 'closed'})", price_watch.quiet_for(symbol), wanted)

# when things trade, in New York
price_watch.trading, price_watch.futures_trade = market, futures
clock = right_now.new_york
for when, open_now, futures_now, nvda, mnq in (
    ((2026, 12, 28, 9, 52), True, True, True, True), ((2026, 12, 28, 9, 29), False, True, True, True), ((2026, 12, 28, 3, 0), False, True, False, True), ((2026, 12, 28, 16, 5), False, True, False, True), ((2026, 12, 28, 17, 30), False, False, False, False),
    ((2026, 12, 28, 18, 1), False, True, False, True), ((2026, 12, 27, 17, 0), False, False, False, False), ((2026, 12, 27, 18, 0), False, True, False, True), ((2027, 1, 1, 10, 0), False, False, False, False), ((2027, 1, 2, 12, 0), False, False, False, False), ((2026, 12, 24, 12, 0), True, True, True, True), ((2026, 12, 24, 13, 30), False, False, False, False), ((2026, 12, 24, 19, 0), False, False, False, False), ((2027, 1, 3, 18, 30), False, True, False, True), ((2027, 1, 1, 18, 30), False, False, False, False),
):
    right_now.new_york = lambda when=when: datetime(*when)
    check(f"{when}: the market, futures, and whether NVDA and MNQ can move", (price_watch.trading(), price_watch.futures_trade(), price_watch.can_move("NVDA"), price_watch.can_move(MNQ)), (open_now, futures_now, nvda, mnq))
    check(f"{when}: and Bitcoin always can", price_watch.can_move("COINBASE:BTCUSD"))
right_now.new_york = clock

# the screen stays on while there's something to see, and no longer
STARTED = []


class Awake:
    """A pretend caffeinate."""

    def __init__(self, command, **_):
        self.command, self.pid, self.over = command, 100 + len(STARTED), None
        STARTED.append(self)

    def poll(self):
        return self.over

    def terminate(self):
        self.over = -15

    def wait(self, *_):
        return self.over


real = subprocess.Popen
subprocess.Popen = Awake
hours()
fresh(MNQ=(21987.25, 0.46))
price_watch.stay_up()
check("nothing to watch: nothing started", STARTED, [])
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
price_watch.stay_up(), price_watch.stay_up()
check("the screen stays on, for up to eight hours", ([one.command for one in STARTED], STARTED[0].pid in mac.ALSO_AWAKE), ([["caffeinate", "-d", "-i", "-t", "28800"]], True))
STARTED[0].over = 0
price_watch.stay_up()
check("it's started again if it ended early", len(STARTED), 2)
hours(False, False)
price_watch.stay_up()
check("the market closed: your Mac can sleep", (STARTED[1].over, STARTED[1].pid in mac.ALSO_AWAKE, price_watch.STATE["awake"]), (-15, False, None))
price_watch.do(("set", MNQ, "MNQ", [("hits", "21,000")]))
check("so it doesn't say the screen stays on", SAID[-1], "I'll tell you when MNQ hits 21,000. It's at 21,987.25 now. Keep its chart open.")
hours()
for watch in price_watch.WATCHING:
    watch["since"] -= 9 * 3600
price_watch.stay_up()
check("nor for an alert from nine hours ago", len(STARTED), 2)
price_watch.WATCHING.clear()
subprocess.Popen = real

# whether you can see the chart: Safari stops the ones you can't
def a_window(number, x, y, wide, high, layer=0, alpha=1.0):
    return {"kCGWindowNumber": number, "kCGWindowLayer": layer, "kCGWindowAlpha": alpha, "kCGWindowBounds": {"X": x, "Y": y, "Width": wide, "Height": high}}


screen = types.ModuleType("Quartz")
sys.modules["Quartz"] = screen
tab = {"window": "7", "index": "2", "current": True, "address": CHART + "NVDA", "title": "NVDA 187.54"}
safari_window, everything, half = a_window(7, 0, 25, 1440, 800), a_window(9, 0, 25, 1440, 800), a_window(9, 0, 25, 720, 800)
for what, windows, tabs, wanted in (
    ("in front", [safari_window, everything], tab, True), ("behind half a window", [half, safari_window], tab, True), ("behind a whole window", [everything, safari_window], tab, False),
    ("behind two halves", [half, a_window(10, 720, 25, 720, 800), safari_window], tab, False), ("only the Dock and the menu bar are over it", [a_window(3, 0, 0, 1440, 900, layer=20), safari_window], tab, True),
    ("something see-through is over it", [a_window(4, 0, 0, 1440, 900, alpha=0.0), safari_window], tab, True), ("minimized, or on another desktop", [everything], tab, False), ("another tab is showing", [safari_window], {**tab, "current": False}, False),
):
    screen.CGWindowListCopyWindowInfo = lambda options, near, windows=windows: windows
    check(f"a chart {what}", safari.in_sight(tabs), wanted)
screen.CGWindowListCopyWindowInfo = lambda options, near: 1 / 0
check("a chart, when the Mac won't say", safari.in_sight(tab), None)

# a hidden chart can be showing an old price, so unless it's moving, it's brought up before anything is worked out from it
BROUGHT, tabs_before, go_before, sight_before = [], safari.read_tabs, safari.go_to, safari.in_sight
fresh(MNQ=(21987.25, 0.46))
hidden = {"window": "7", "index": "3", "current": False, "address": CHART + "CME_MINI%3AMNQ1%21", "title": "MNQ1! 21,987.25 \u25b2 +0.46% Unnamed"}
safari.read_tabs = lambda quietly=False: [dict(hidden)]
safari.go_to = lambda tab, address="": BROUGHT.append(tab["index"]) or NOW.update({"MNQ1!": (22050.0, 0.75)}) or True
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
check("the chart was hidden and still: it's brought up, and the new price counts", (BROUGHT, price_watch.WATCHING[0]["way"], SAID[0], SAID[-1].split(" Keep")[0]), (["3"], -1, "Bringing up MNQ's chart, to be sure its price is up to date.", "I'll tell you when MNQ hits 22,000. It's at 22,050 now."))
fresh(MNQ=(21987.25, 0.46))
BROUGHT.clear()
ticks = iter([(21987.25, 0.46), (21987.25, 0.46), (21988.5, 0.47)])
steady, price_watch.looked_at = price_watch.looked_at, lambda: {"MNQ1!": next(ticks, (21988.5, 0.47))}
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
check("hidden but still moving: it's left where it is", (BROUGHT, len(SAID), SAID[0].split(" Keep")[0]), ([], 1, "I'll tell you when MNQ hits 22,000. It's at 21,988.50 now."))
price_watch.looked_at = steady
fresh(MNQ=(21987.25, 0.46))
BROUGHT.clear()
safari.go_to = lambda tab, address="": BROUGHT.append(tab["index"]) or True
SLEPT, no_sleep = [], price_watch.time.sleep
price_watch.time.sleep = SLEPT.append
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
check("and when it doesn't move, the price it has will do", (BROUGHT, price_watch.WATCHING[0]["way"], sum(SLEPT)), (["3"], 1, 10))
fresh(MNQ=(21987.25, 0.46))
BROUGHT.clear(), SLEPT.clear()
hours(False, False)
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
check("with the market closed there's no waiting for it to move first", (BROUGHT, price_watch.WATCHING[0]["way"], sum(SLEPT)), (["3"], 1, 3))
hours()
price_watch.time.sleep = no_sleep
fresh(MNQ=(21987.25, 0.46))
BROUGHT.clear()
for sight in (True, None):
    safari.in_sight = lambda tab, sight=sight: sight
    price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
    check(f"left alone when you can see it ({sight})", BROUGHT, [])
safari.read_tabs, safari.go_to, safari.in_sight = tabs_before, go_before, sight_before

# the loop itself: it looks, rings and carries on
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
turns, naps = [(21990.0, 0.4), (22001.0, 0.5)], []


def nap(_):
    naps.append(1)
    if len(naps) == 5:
        raise SystemExit
    if turns:
        NOW["MNQ1!"] = turns.pop(0)


price_watch.time.sleep, mac.HOLDING, mac.LET_GO = nap, False, 0.0
resting, price_watch.rest = price_watch.rest, lambda: naps.append(0)
try:
    price_watch.keep_looking()
except SystemExit:
    pass
check("it looks until it's there, then rests", (SPOKEN, price_watch.WATCHING, 0 in naps), (["MNQ hit 22,000"], [], True))
price_watch.time.sleep, price_watch.rest = lambda _: None, resting
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))

# trying it out for the self-check, with the real loop
fresh(MNQ=(21987.25, 0.46))
hours()
price_watch.time.sleep, usual, price_watch.EVERY, real = real_sleep, price_watch.EVERY, 0.02, subprocess.Popen
price_watch.STATE.update(thread=None, awake=None)
price_watch.begin, subprocess.Popen = begin, Awake
STARTED.clear()
check("it looks, keeps the screen on, and stops", price_watch.try_out("MNQ1!", 21987.25), (True, "it looks every 0.02 seconds, keeps your screen on, and stops when there's nothing to watch"))
check("nothing's said, and nothing's left", (SAID, SPOKEN, price_watch.WATCHING, price_watch.STATE["awake"], [one.over for one in STARTED]), ([], [], [], None, [-15]))
hours(False, False)
check("with the market closed the screen's left alone", (price_watch.try_out("MNQ1!", 21987.25), len(STARTED)), ((True, "it looks every 0.02 seconds, lets your screen sleep while the market's closed, and stops when there's nothing to watch"), 1))
hours()
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
written = scripts.settings()["watching"]
check("with one of yours on, it doesn't try anything", (price_watch.try_out("NVDA", 187.54), len(price_watch.WATCHING), scripts.settings()["watching"]), ((True, "1 on"), 1, written))
price_watch.WATCHING.append({**price_watch.WATCHING[0], "pretend": True, "said": "hit 21,987,250"})
price_watch.write_down()
check("a pretend one is never written down", scripts.settings()["watching"], written)
price_watch.WATCHING.clear()
looked, price_watch.look = price_watch.look, lambda prices: 1 / 0
check("it says so when it can't look", price_watch.try_out("MNQ1!", 21987.25), (False, "it isn't looking"))
price_watch.look = looked
loops = [one for one in threading.enumerate() if one is not threading.main_thread()]
resting, price_watch.rest = price_watch.rest, lambda: sys.exit()  # that ends the loop
wait_until(lambda: not any(one.is_alive() for one in loops))
check("one loop was enough for all of that, and it's over", (len(loops), any(one.is_alive() for one in loops)), (1, False))
price_watch.begin = lambda: None
check("it says so when it never starts", price_watch.try_out("MNQ1!", 21987.25), (False, "it isn't looking"))
price_watch.rest, price_watch.begin, price_watch.EVERY, price_watch.time.sleep, subprocess.Popen = resting, lambda: None, usual, lambda _: None, real
price_watch.STATE.update(thread=None, awake=None)
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))

# setting two at once
fresh(MNQ=(28021.0, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "28,100"), ("hits", "27,900")]))
check("two prices, said once", SAID[-1].split(".")[0], "I'll tell you when MNQ hits 28,100 or 27,900")
fresh(MNQ=(28021.0, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("above", "28,012"), ("below", "28,002")]))
check("already past one of them: the other one's set, and it says so", (SAID[-1], [(watch["way"], watch["at"]) for watch in price_watch.WATCHING]), ("I'll tell you when MNQ is below 28,002. It's already above 28,012, at 28,021. Keep its chart open, and I'll keep your screen on.", [(-1, 28002.0)]))
fresh(MNQ=(28021.0, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("above", "28,012"), ("above", "28,015")]))
check("past both: nothing to set", (SAID, price_watch.WATCHING), (["MNQ is already above 28,012. It's at 28,021."], []))
fresh(MNQ=(28021.0, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("up points", "50"), ("down points", "50")]))
check("both ways", SAID[-1].split(". ")[0], "I'll tell you when MNQ hits 28,071 or 27,971")
SPOKEN.clear()
price_watch.do(("stop", ""))
check("both off", SPOKEN, ["Both price alerts are off."])
fresh(MNQ=(28021.0, 0.46), NVDA=(187.54, 1.2))
price_watch.do(("set", MNQ, "MNQ", [("hits", "28,100"), ("below", "27,900")]))
price_watch.do(("set", "NVDA", "Nvidia", [("hits", "200")]))
levels = lambda: sorted((watch["name"], watch["way"], watch["at"], watch["said"]) for watch in price_watch.WATCHING)
price_watch.do(("change", MNQ, "28,200", ""))
check("move it: the nearest one goes", levels(), [("MNQ", -1, 27900.0, "is below 27,900"), ("MNQ", 1, 28200.0, "hit 28,200"), ("Nvidia", 1, 200.0, "hit 200")])
price_watch.do(("change", "", "27,800", ""))
check("without a name, by the price", levels(), [("MNQ", -1, 27800.0, "is below 27,800"), ("MNQ", 1, 28200.0, "hit 28,200"), ("Nvidia", 1, 200.0, "hit 200")])
price_watch.do(("change", "", "210", ""))
check("which can be another chart's", levels(), [("MNQ", -1, 27800.0, "is below 27,800"), ("MNQ", 1, 28200.0, "hit 28,200"), ("Nvidia", 1, 210.0, "hit 210")])
price_watch.do(("change", MNQ, "28,300", "28,200"))
check("from one price to another", levels(), [("MNQ", -1, 27800.0, "is below 27,800"), ("MNQ", 1, 28300.0, "hit 28,300"), ("Nvidia", 1, 210.0, "hit 210")])
SAID.clear()
price_watch.do(("change", MNQ, "28,021", "28,300"))
check("to where it is already: the old one stays", (SAID, len(price_watch.WATCHING)), (["MNQ is at 28,021 right now."], 3))
SPOKEN.clear()
price_watch.do(("change", "TSLA", "300", ""))
check("one you don't have", (SPOKEN, len(price_watch.WATCHING)), (["You don't have a price alert on that."], 3))
price_watch.do(("stop", "", "27,800"))
check("off by its price", (SPOKEN[-1], levels()), ("Okay, I'm not watching for 27,800 on MNQ anymore.", [("MNQ", 1, 28300.0, "hit 28,300"), ("Nvidia", 1, 210.0, "hit 210")]))
price_watch.do(("stop", "", "99"))
check("none at that price", (SPOKEN[-1], len(price_watch.WATCHING)), ("You don't have an alert at 99.", 2))
fresh(NVDA=(140.5, -0.9))
price_watch.do(("set", "NVDA", "Nvidia", [("up percent", "5"), ("down percent", "5")]))
check("up or down in percent", SAID[-1].split(". ")[0], "I'll tell you when Nvidia is up 5 percent or down 5 percent")
fresh()

# what TradingView says on the chart itself: how far behind its price is, and that it has been cut off
LATE = "MNQ1!\n1m\n5m\n15m\nMicro E-mini Nasdaq-100 Index Futures \u00b7 5 \u00b7 CME\n10 min delayed\nGet real-time\nO28,022.25 H28,048.50 L28,015.75 C28,039.50 +17.25 (+0.06%)"
CUT = LATE + "\nWe've closed this connection\nWe had to turn off this connection to us because it looks like you've exceeded your plan's limits. Good news though, you can always upgrade.\nCurrent plan\nBasic\n2\nRecommended\nEssential\n10\nRestore connection\nGet more connections"
WORDS = {"1": LATE, "2": "NVIDIA Corporation \u00b7 1D \u00b7 NASDAQ\nCboe One\nO187.10 H188.00"}
page_words_for_real, read_before, sight_first, go_first = safari.page_words, safari.read_tabs, safari.in_sight, safari.go_to
a_tab = lambda title: {"address": CHART + "X", "title": title}
safari.page_words = lambda tab: WORDS.get(tab["index"], "")
safari.read_tabs = lambda quietly=False: [{**a_tab(title), "window": "7", "index": str(number), "current": number == 1} for number, title in enumerate(("MNQ1! 28,039.50 \u25b2 +0.46% Unnamed", "NVDA 187.54 +1.2%"), 1)]
WENT = []
safari.go_to = lambda tab, address="": WENT.append(tab["index"]) or True
safari.in_sight = lambda tab: True
check("read off the page", [price_watch.on_the_page(symbol) for symbol in (MNQ, "NVDA", "AMD")], [{"cut": False, "most": 0, "behind": 10, "live": False}, {"cut": False, "most": 0, "behind": 0, "live": True}, {"cut": False, "most": 0, "behind": 0, "live": False}])
for words, behind in (("Delayed by 15 min", 15), ("15-min delay", 15), ("20 minutes delayed", 20), ("Data is delayed", 0), ("5 minutes", 0), ("in 30 min. Delayed flights", 0)):
    WORDS["1"] = words
    check(f"how far behind: {words}", price_watch.on_the_page(MNQ)["behind"], behind)
WORDS["1"] = LATE
fresh(MNQ=(28039.5, 0.46), NVDA=(187.54, 1.2))
price_watch.do(("set", MNQ, "MNQ", [("hits", "28,100")]))
check("it says it'll be late", SAID, ["I'll tell you when MNQ hits 28,100, about 10 minutes late, because TradingView is that far behind on it. It was at 28,039.50 then. Keep its chart open, and I'll keep your screen on."])
check("and remembers it", (price_watch.WATCHING[0]["behind"], scripts.settings()["watching"][0]["behind"]), (10, 10))
SAID.clear()
price_watch.ring({**price_watch.WATCHING[0]}, 28100.25)
check("when it goes off", (SAID, SPOKEN), (["MNQ hit 28,100 about 10 minutes ago. TradingView is that far behind on it."], ["MNQ hit 28,100 about 10 minutes ago"]))
SAID.clear(), SPOKEN.clear()
price_watch.ring({**price_watch.WATCHING[0], "said": "is below 28,000"}, 27999.0)
check("a level it's past", SPOKEN, ["MNQ was below 28,000 about 10 minutes ago"])
nothing = {"cut": False, "most": 0, "behind": 0, "live": False}  # it couldn't read that much of the page
check("futures on a page that doesn't say", [maybe_late(symbol, nothing) for symbol in (MNQ, "CME:BTC1!", "NYMEX:CL1!", "COMEX:GC1!", "CBOT_MINI:MYM1!", "NVDA", "SP:SPX", "COINBASE:BTCUSD")], [True] * 5 + [False] * 3)
check("not when it does", (maybe_late(MNQ, {**nothing, "behind": 10}), maybe_late(MNQ, {**nothing, "live": True})), (False, False))
price_watch.maybe_late, WORDS["1"] = maybe_late, "Upgrade"
fresh(MNQ=(28039.5, 0.46), NVDA=(187.54, 1.2))
price_watch.do(("set", MNQ, "MNQ", [("hits", "28,100")]))
check("then it says they usually are", SAID, ["I'll tell you when MNQ hits 28,100. It's at 28,039.50 on your chart, which is 10 minutes behind unless you pay TradingView for live futures. Keep its chart open, and I'll keep your screen on."])
SAID.clear(), SPOKEN.clear()
price_watch.ring({**price_watch.WATCHING[0]}, 28100.25)
check("and when it goes off, that it's on your chart", (SAID, SPOKEN), (["MNQ hit 28,100 on your chart. That's 10 minutes behind unless you pay TradingView for live futures."], ["MNQ hit 28,100 on your chart"]))
price_watch.maybe_late, WORDS["1"] = (lambda *_: False), LATE
fresh(MNQ=(28039.5, 0.46), NVDA=(187.54, 1.2))
price_watch.do(("set", "NVDA", "Nvidia", [("hits", "200")]))
check("a live price says nothing about it", SAID, ["I'll tell you when Nvidia hits 200. It's at 187.54 now. Keep its chart open, and I'll keep your screen on."])
SAID.clear(), SPOKEN.clear()
price_watch.ring({**price_watch.WATCHING[0]}, 200.1)
check("nor when it goes off", (SAID, SPOKEN), (["Nvidia hit 200. It's at 200.10."], ["Nvidia hit 200"]))
WORDS["1"] = CUT
check("a chart that's been cut off", price_watch.on_the_page(MNQ), {"cut": True, "most": 2, "behind": 10, "live": False})
fresh(MNQ=(28021.0, -0.89))
WENT.clear()
price_watch.do(("set", MNQ, "MNQ", [("hits", "28,100")]))
check("nothing's set on an old price: it shows you the chart and says what to press", (WENT, price_watch.WATCHING, SAID), (["1"], [], ["TradingView has cut off MNQ's chart, because your plan keeps 2 going at once. Press Restore connection on it, then ask me again."]))
WORDS["1"] = LATE
fresh(MNQ=(28039.5, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "28,100")]))
SAID.clear()
WORDS["1"], began = CUT, price_watch.WATCHING[0]["moved"]
price_watch.notice_cut_off(began + 9)
check("one that's still for a few seconds isn't looked into", (SPOKEN, "asleep" in price_watch.WATCHING[0]), ([], False))
price_watch.notice_cut_off(began + 14)
check("one that TradingView cut off is noticed within seconds", SPOKEN, ["TradingView has cut off MNQ's chart, because your plan keeps 2 going at once, so I can't watch its price. Close a chart you don't need, then press Restore connection on MNQ's."])
price_watch.notice_cut_off(began + 30)
now = pass_time({"MNQ1!": (28039.5, 0.46)}, 200, began + 30)
check("once is enough", len(SPOKEN), 1)
SAID.clear()
price_watch.look({"MNQ1!": (28041.0, 0.46)}, now + 3)
check("and it says when it's back", SAID, ["MNQ is moving again, and I'm watching it."])
WORDS["1"] = LATE
SPOKEN.clear()
asked = []
safari.page_words = lambda tab: asked.append(tab["index"]) or LATE
for later in range(0, 60, 3):
    price_watch.notice_cut_off(now + 3 + later)
check("a quiet one is only looked at now and then", (SPOKEN, 2 <= len(asked) <= 5), ([], True))
hours(False, False)
asked.clear()
price_watch.notice_cut_off(now + 500)
check("and not at all while the market's closed", asked, [])
hours()
price_watch.WATCHING.clear()

# a chart that's being watched keeps its tab
charts = [{**a_tab("MNQ1! 28,039.50 +0.46%"), "address": "https://www.tradingview.com/chart/AbCd1234/?symbol=X", "window": "7", "index": "1", "current": True}, {**a_tab("NVDA 187.54 +1.2%"), "address": "https://www.tradingview.com/chart/AbCd1234/?symbol=NVDA", "window": "7", "index": "2", "current": False}]
taken = lambda page, tabs: (safari.tab_to_reuse(page, tabs) or [{"index": None}])[0]["index"]
check("nothing watched: the one in front changes", taken(CHART + "TSLA", charts), "1")
price_watch.WATCHING.append({"symbol": MNQ, "name": "MNQ", "way": 1, "at": 29000.0, "kind": "price", "said": "hit 29,000", "since": time.time()})
check("MNQ is watched: the other one changes", taken(CHART + "TSLA", charts), "2")
check("the only one is watched: a new tab", taken(CHART + "TSLA", charts[:1]), None)
check("the same stock on another timeframe is fine", taken(CHART + "CME_MINI%3AMNQ1%21&interval=60", charts), "1")
check("just the chart page is fine too", taken("https://www.tradingview.com/chart/", charts), "1")
price_watch.WATCHING.clear()
safari.page_words, safari.read_tabs, safari.in_sight, safari.go_to = page_words_for_real, read_before, sight_first, go_first
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))

# the self-check's line about it: how lively the prices are, in sight and hidden
import checkup

ticks = {"n": 0}
OPEN_NOW = [("MNQ1! {:,} +0.46%", 1, True), ("NVDA {:,} +1.2%", 3, False), ("KO {:,} +0.1%", 99, False), ("Gmail", 1, True)]


def their_tabs(quietly=False):
    ticks["n"] += 1
    return [{"address": "https://www.tradingview.com/chart/abc/?symbol=X" if "{" in name else "https://mail.google.com", "title": name.format(100 + ticks["n"] // slow), "sight": sight} for name, slow, sight in OPEN_NOW]


SAYS, READ = {"title": "", "words": ""}, []
patched = [(checkup.safari, "page_words", lambda tab: SAYS["words"] if SAYS["title"] in tab["title"] else "a page"), (checkup, "awake", lambda: True), (checkup.mac, "run", lambda *_: (True, "321", "")), (checkup.safari, "front_tab", lambda: None), (checkup.safari, "read_tabs", their_tabs), (checkup.safari, "in_sight", lambda tab: tab["sight"])]
usual_ones = [(where, what, getattr(where, what)) for where, what, _ in patched]
for where, what, instead in patched:
    setattr(where, what, instead)


def the_line():
    ticks["n"] = 0
    lines = dict(checkup.looks(None, "", 1))
    lines["The screen"]()
    fine, words = lines["Prices on your charts"]()
    READ[:] = [words.partition(" On the page: ")[2]]
    return fine, words.partition(" On the page: ")[0]


hours(False, False)
check("how often each one moved", the_line(), (True, "3 of 3 charts. In sight: 1, and 1 moved (12 times in 9 seconds). Hidden: 2, and 1 moved (4 times in 9 seconds)."))
hours()
check("while the market's open, one that doesn't move is named as a problem", the_line()[1].split(". ")[-1], "The market's open, so a chart that doesn't move has been stopped.")
SAYS.update(title="KO", words=CUT)
check("one that TradingView has cut off", the_line()[1].split("). ", 2)[-1], "Your plan keeps 2 charts going at once, so TradingView has cut off 1. 1 is 10 minutes behind.")
check("and how much of the page it could read", READ, [f"6 and 6 and {len(CUT)} letters, 1 with the timeframe."])
SAYS.update(title="MNQ1!", words=LATE)
check("one that's behind", the_line()[1].split("). ", 2)[-1], "The market's open, so a chart that doesn't move has been stopped. 1 is 10 minutes behind.")
SAYS.update(title="", words="")
OPEN_NOW[1:3] = []
check("nothing hidden", the_line(), (True, "1 of 1 charts. In sight: 1, and 1 moved (12 times in 9 seconds). Hidden: 0, and 0 moved."))
OPEN_NOW[:1] = []
check("no chart at all", the_line(), (None, "no chart open"))
for where, what, usual_one in usual_ones:
    setattr(where, what, usual_one)

# it survives a restart, for the day
check("written down", [watch["said"] for watch in scripts.settings()["watching"]], ["hit 22,000"])
price_watch.WATCHING.clear()
price_watch.pick_up()
check("picked up again", [(watch["name"], watch["at"]) for watch in price_watch.WATCHING], [("MNQ", 22000.0)])
kept = scripts.settings()["watching"]
kept[0]["since"] -= 2 * 86400
scripts.remember(watching=kept)
price_watch.WATCHING.clear()
price_watch.pick_up()
check("but not from another day", (price_watch.WATCHING, scripts.settings().get("watching")), ([], None))
# the price on the chart in front of you, read off its tab
commands.CAN_CONTROL = True
for title, answer in {"MNQ1! 22,014.25 \u25b2 +0.43% Unnamed": "MNQ is at 22,014.25 on your chart, up 0.43%.", "NVDA 187.54 \u25bc \u22121.2% Unnamed": "NVDA is at 187.54 on your chart, down 1.2%.", "SPX 6,932.05": "SPX is at 6,932.05 on your chart.", "SPY 690.10 \u25b2 0.00%": "SPY is at 690.10 on your chart, flat."}.items():
    controls.FRONT.update(app="com.apple.Safari", page=CHART + "NVDA", title=title)
    check(f"what's the price?  ({title})", commands.parse("What's the price?"), ("answer", ("say", answer)))
controls.FRONT.update(app="com.apple.Safari", page=CHART + "CME_MINI%3AMNQ1%21", title="MNQ1! 22,014.25 \u25b2 +0.43% Unnamed")
for said in ("what's the price", "What's it at?", "what's it at right now", "where's it at", "what is it trading at", "Shannon, what's the current price", "what's the price right now", "read me the price", "price check", "how's it doing", "How is it doing today?", "is it up or down", "is it up or down today?", "how much is it up today", "how much is it down",
             "what's the price on this", "what's this trading at", "tell me the price", "what percent is it up", "where is this trading", "what price is it at", "is it green or red", "is it green today?"):
    got = commands.parse(commands.fix_words(said))
    check(f"{said}  (off the chart)", got, ("answer", ("say", "MNQ is at 22,014.25 on your chart, up 0.43%.")))
for said in ("what's the price of Tesla", "what's the price target", "how's it going", "why is it down today", "what price should I buy at", "how much is it to subscribe", "is it up to me", "what's it called", "will it go up today", "how much is a point on this", "is this bullish?", "what's the price of gold"):
    got = commands.parse(commands.fix_words(said))
    check(f"{said}  (not that: {got})", "on your chart" in str(got), False)
for page, title in (("https://www.cnbc.com/", "CNBC"), (CHART + "NVDA", "Unnamed"), ("https://www.amazon.com/dp/B0", "Golf gloves")):
    controls.FRONT.update(app="com.apple.Safari", page=page, title=title)
    got = commands.parse("What's the price?")
    check(f"no chart with a price: {title}", bool(got) and got[0] == "answer", False)
for title in ("TradingView", "Live stock, index, futures, Forex and Bitcoin charts on TradingView"):  # its name has no price until it's loaded
    controls.FRONT.update(app="com.apple.Safari", page=CHART + "NVDA", title=title)
    for said in ("What's the price?", "How far are we from 200?"):
        check(f"{said}  (still loading: {title})", commands.parse(said), ("answer", ("on the chart", said)))
controls.FRONT.update(app="com.anthropic.claudefordesktop", page="", title="")
check("asked in Claude, it's for Claude", commands.parse("What's the price?"), None)

# "what's IonQ at?" with its chart open in some tab: she tells you, and doesn't open another
def a_page_of(title, words="live 1m 5m", current=False):
    return {"window": "7", "index": "3", "current": current, "address": CHART + title.split(" ")[0].replace("MNQ1!", "CME_MINI%3AMNQ1%21"), "title": title, "words": words}


told, opened = [], []
keep_these = safari.read_tabs, safari.page_words, safari.open_in_same_tab, mac.speak, safari.open_page
safari.open_page = really_open
safari.page_words = lambda tab: tab["words"]
safari.open_in_same_tab = lambda page: opened.append(page) or True
mac.speak = lambda words: told.append(words) or True
controls.FRONT.update(app="com.apple.Safari", page="https://www.cnbc.com/", title="CNBC")
for said, title, words, answer in (
    ("What's IonQ at?", "IONQ 32.05 \u25b2 +8.39% Unnamed", "live", "IONQ is at 32.05 on your chart, up 8.39%."), ("How's Nvidia doing today?", "NVDA 187.54 \u25bc \u22121.2% Unnamed", "live", "NVDA is at 187.54 on your chart, down 1.2%."),
    ("Where's MNQ at?", "MNQ1! 22,014.25 \u25b2 +0.43% Unnamed", "live", "MNQ is at 22,014.25 on your chart, up 0.43%."), ("Is Tesla up or down?", "TSLA 410 0.00% Unnamed", "live", "TSLA is at 410 on your chart, flat."),
):
    safari.read_tabs = lambda quietly=False, title=title, words=words: [a_page_of(title, words)]
    told.clear(), opened.clear()
    commands.LAST.clear(), commands.OPENED.clear()
    action = commands.parse(commands.fix_words(said))
    check(f"{said}: a chart, if it comes to that", action[0] == "url" and "tradingview" in action[1])
    check(f"{said}: read off the tab, with nothing opened", (safari.open_page(action[1]), told[-1:], opened), (True, [answer], []))
safari.read_tabs = lambda quietly=False: [a_page_of("SPY 690.10 +0.1%")]
told.clear()
action = commands.parse("What's IonQ at?")
safari.open_page(action[1])
check("its chart isn't open, so it opens", (told, opened), ([], [action[1]]))
opened.clear()
action = commands.parse("Pull up IonQ")
safari.read_tabs = lambda quietly=False: [a_page_of("IONQ 32.05 \u25b2 +8.39% Unnamed")]
safari.open_page(action[1])
check("asking for the chart is asking for the chart", (told, len(opened)), ([], 1))
opened.clear()
safari.read_tabs = lambda quietly=False: [a_page_of("IONQ 32.05 \u25b2 +8.39% Unnamed", "Your session has been disconnected. Connect")]
usual, price_watch.CUT_OFF = price_watch.CUT_OFF, re.compile("session has been disconnected", re.I)
action = commands.parse("What's IonQ at?")
safari.open_page(action[1])
check("TradingView cut that chart off, so its price is old: open it", (told, len(opened)), ([], 1))
price_watch.CUT_OFF = usual
safari.read_tabs, safari.page_words, safari.open_in_same_tab, mac.speak, safari.open_page = keep_these

print(f"{checked} price alerts checked, {wrong} wrong")
sys.exit(bool(wrong))
