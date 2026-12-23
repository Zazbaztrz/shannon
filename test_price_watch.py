"""Checks "let me know when MNQ hits 22,000": what counts as one, which price you meant, and when it goes off. Run: python3 test_price_watch.py"""

import subprocess
import sys
import tempfile
import time
from pathlib import Path

import commands
import controls
import hud
import lessons
import mac
import price_watch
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
check("set", price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")])) and SAID, ["I'll tell you when MNQ hits 22,000. It's at 21,987.25 now. Keep its chart open."])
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
check("up 5 percent today", (SAID[-1], price_watch.look({"NVDA": (195.0, 4.9)}), len(price_watch.look({"NVDA": (195.8, 5.0)}))), ("I'll tell you when NVIDIA is up 5 percent. It's at 187.54 now. Keep its chart open.", [], 1))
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
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
start = time.time()
price_watch.look({}, start), price_watch.look({}, start + 60)
check("gone for a minute: nothing said", len(SAID), 1)
price_watch.look({}, start + 130), price_watch.look({}, start + 200)
check("gone for two: said once", [text for text in SAID[1:]], ["I can't see MNQ's price anymore. Open its chart and I'll keep watching."])
check("back again, and past it", [watch["name"] for watch, _ in price_watch.look({"MNQ1!": (22005.0, 0.6)}, start + 300)], ["MNQ"])
fresh(MNQ=(21987.25, 0.46))
price_watch.do(("set", MNQ, "MNQ", [("hits", "22,000")]))
price_watch.trading = lambda: True
for later in (0, 300, 700, 900):
    price_watch.look({"MNQ1!": (21987.25, 0.46)}, start + 100 + later)
check("a price that doesn't move while the market's open", sum("hasn't changed in 10 minutes" in text for text in SAID), 1)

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
