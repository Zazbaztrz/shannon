"""Checks "let me know when MNQ hits 22,000": what counts as one, which price you meant, and when it goes off. Run: python3 test_price_watch.py"""

import subprocess
import sys
import tempfile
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
safari.open_page = lambda page, new_tab=False: OPENED.append((page, new_tab)) or NOW.update({"NVDA": (187.54, 1.2)}) or True
price_watch.looked_at = lambda: dict(NOW)
begin, price_watch.begin = price_watch.begin, lambda: None
subprocess.run = lambda *_, **__: None
price_watch.time.sleep = lambda _: None


def fresh(**prices):
    price_watch.WATCHING.clear()
    for kept in (SAID, SPOKEN, OPENED, NOW):
        kept.clear()
    NOW.update({"MNQ1!" if name == "MNQ" else name: price for name, price in prices.items()})


fresh(MNQ=(21987.25, 0.46))
check("set", price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")])) and SAID, ["I'll tell you when MNQ hits 22,000. It's at 21,987.25 now. Keep its chart in sight, because Safari stops updating the ones you can't see. I'll keep your screen on."])
check("nothing yet", price_watch.look({"MNQ1!": (21999.75, 0.5)}), [])
ready = price_watch.look({"MNQ1!": (22000.0, 0.51)})
check("there", [(watch["said"], price) for watch, price in ready], [("hit 22,000", 22000.0)])
price_watch.ring(*ready[0])
check("and it says so", (SPOKEN, "MNQ hit 22,000. It's at 22,000." in SAID), (["MNQ hit 22,000"], True))
check("only once", (price_watch.look({"MNQ1!": (22010.0, 0.52)}), price_watch.WATCHING), ([], []))
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000"), ("hits", "21,900")]))
check("either side", (len(price_watch.WATCHING), "hits 22,000 or hits 21,900" in SAID[-1]), (2, True))
check("the lower one", [watch["said"] for watch, _ in price_watch.look({"MNQ1!": (21899.0, 0.1)})], ["hit 21,900"])
check("the other one stays", [watch["said"] for watch in price_watch.WATCHING], ["hit 22,000"])
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("up points", "50"), ("down points", "50")]))
check("50 points either way", sorted(watch["at"] for watch in price_watch.WATCHING), [21937.25, 22037.25])
fresh(NVDA=(187.54, 1.2))
price_watch.do(("set", "NVDA", "NVIDIA", [("up percent", "5")]))
check("up 5 percent today", (SAID[-1], price_watch.look({"NVDA": (195.0, 4.9)}), len(price_watch.look({"NVDA": (195.8, 5.0)}))), ("I'll tell you when NVIDIA is up 5 percent. It's at 187.54 now. Keep its chart in sight, because Safari stops updating the ones you can't see. I'll keep your screen on.", [], 1))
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


ASLEEP = "MNQ's chart stopped updating, so I can't watch its price. Click on the chart to wake it up, and keep it in sight."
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

# two charts, which can't both show in one window
BOTH = {"MNQ1!": (21987.25, 0.46), "NVDA": (187.54, 1.2)}
fresh(MNQ=(21987.25, 0.46), NVDA=(187.54, 1.2))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")])), price_watch.do(("set", "NVDA", "NVIDIA", [("hits", "190")]))
check("a second one: it says how to keep both in sight", SAID[-1], "I'll tell you when NVIDIA hits 190. It's at 187.54 now. Keep both charts in sight, because Safari stops updating the ones you can't see: say \u201ccompare MNQ and NVIDIA\u201d to put them side by side. I'll keep your screen on.")
now = pass_time(BOTH, 3, start)
now = pass_time({**BOTH, "NVDA": (187.6, 1.2)}, 24, now)
now = pass_time({**BOTH, "NVDA": (187.6, 1.2)}, 60, now)
check("both stopped within half a minute: said together", SPOKEN, ["MNQ's and NVIDIA's charts stopped updating, so I can't watch their prices. Keep both in sight: say compare MNQ and NVIDIA to put them side by side."])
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
check("three of them", SAID[-1], "I'll tell you when Tesla hits 410. It's at 400 now. Keep all the charts in sight, in windows side by side, because Safari stops updating the ones you can't see. I'll keep your screen on.")
pass_time({**BOTH, "TSLA": (400.0, 0.5)}, 66, start)
check("all three stopped", SPOKEN, ["MNQ's, NVIDIA's and Tesla's charts stopped updating, so I can't watch their prices. Put them in windows side by side, because Safari stops updating the ones you can't see."])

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
check("so it doesn't say the screen stays on", SAID[-1], "I'll tell you when MNQ hits 21,000. It's at 21,987.25 now. Keep its chart in sight, because Safari stops updating the ones you can't see.")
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

# a hidden chart can be showing an old price, so it's brought up before anything is worked out from it
BROUGHT, tabs_before, go_before, sight_before = [], safari.read_tabs, safari.go_to, safari.in_sight
fresh(MNQ=(21987.25, 0.46))
hidden = {"window": "7", "index": "3", "current": False, "address": CHART + "CME_MINI%3AMNQ1%21", "title": "MNQ1! 21,987.25 \u25b2 +0.46% Unnamed"}
safari.read_tabs = lambda quietly=False: [dict(hidden)]
safari.go_to = lambda tab, address="": BROUGHT.append(tab["index"]) or NOW.update({"MNQ1!": (22050.0, 0.75)}) or True
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
check("the chart was hidden: it's brought up, and the new price counts", (BROUGHT, price_watch.WATCHING[0]["way"], SAID[0], SAID[-1].split(" Keep")[0]), (["3"], -1, "Bringing up MNQ's chart, because Safari stops updating the ones you can't see.", "I'll tell you when MNQ hits 22,000. It's at 22,050 now."))
fresh(MNQ=(21987.25, 0.46))
BROUGHT.clear()
safari.go_to = lambda tab, address="": BROUGHT.append(tab["index"]) or True
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
check("and when it doesn't move, the price it has will do", (BROUGHT, price_watch.WATCHING[0]["way"]), (["3"], 1))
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
print(f"{checked} price alerts checked, {wrong} wrong")
sys.exit(bool(wrong))
