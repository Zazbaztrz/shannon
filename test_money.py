"""Checks the money math against numbers worked out separately. Run: python3 test_money.py"""

import sys

import commands
import controls
import money

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {"safari": "Safari", "notes": "Notes", "claude": "Claude"}
checked = wrong = 0


def check(what, got, wanted):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def ask(text, app="com.apple.Safari", page="https://www.nytimes.com/a"):
    controls.FRONT.update(app=app, page=page, title="")
    commands.LAST.clear(), commands.OPENED.clear(), commands.DID.clear()
    return commands.parse(commands.fix_words(text))


for text, wanted in {
    # numbers the way people say them
    "1.2 million": 1_200_000, "$10,000": 10_000, "ten thousand": 10_000, "10k": 10_000, "half a million": 500_000, "a million": 1_000_000, "two and a half million": 2_500_000, "a quarter": 0.25, "85": 85, "twenty five hundred": 2500, "200 dollars": 200, "fifty bucks": 50, "banana": None, "": None, ".85": 0.85,
}.items():
    check(text, money.amount(text), wanted)

for text, wanted in {  # the quick ear writes numbers the way you say them
    "three fifty": 350, "one fifty": 150, "two twenty five": 225, "nine fifteen": 915, "one ten": 110, "five eighty two": 582, "six seventy five": 675, "one oh five": 105, "nineteen ninety nine": 1999, "twenty twenty six": 2026, "twelve fifty": 1250,
    "twenty two five hundred": 22_500, "twenty one four fifty": 21_450, "twenty one four hundred": 21_400, "twenty one thousand five hundred": 21_500, "twenty two thousand": 22_000, "fifteen hundred": 1500, "three fifty thousand": 350_000,
    "seven": 7, "twenty one": 21, "fifty five": 55, "one hundred five": 105, "three hundred fifty": 350, "two hundred and fifty": 250, "a hundred and one": 101, "one thousand two hundred fifty": 1250, "two thousand twenty six": 2026, "one million two hundred thousand": 1_200_000, "five hundred thousand": 500_000,
    "three and a half": 3.5, "one point five": 1.5, "one point two five": 1.25, "one point twenty five": 1.25, "one twenty five point five": 125.5, "point zero five": 0.05, "350": 350, "1,200": 1200, "3 fifty": 350, "6 hundred": 600,
    "three five": None, "twenty one five": None, "fifty dogs": None, "": None,
}.items():
    check(f"a number: {text}", controls.number(text), wanted)
for text, wanted in {
    "What's twenty percent of three fifty": "70", "What's fifteen percent of two twenty five": "33.75", "One fifty times twelve": "1,800", "What's three fifty plus one twenty five": "475", "Twenty percent off three fifty": "280", "What's a hundred and one times three": "303", "What's two hundred fifty divided by eight": "31.25", "What's one oh five times two": "210",
}.items():
    check(text, ask(text), ("answer", ("say", wanted)))
MNQ, ES = "MNQ is $2 a point.", "ES is $50 a point."
FUTURES = {
    "How much is 20 points on MNQ": f"$40 a contract. {MNQ}", "How much is 20 points on MNQ worth?": f"$40 a contract. {MNQ}", "What's 20 points on MNQ": f"$40 a contract. {MNQ}", "What's 50 points on 2 MNQ": f"$200 on 2 contracts. {MNQ}", "How much is 50 points on two contracts of MNQ": f"$200 on 2 contracts. {MNQ}",
    "What's 30 ticks on MCL worth": "$30 a contract. MCL is $100 a point.", "How much is a 10 point move in ES": f"$500 a contract. {ES}", "If I'm long 2 MNQ and it moves 50 points how much is that": f"$200 on 2 contracts. {MNQ}", "How much do I make if I'm long 3 MES and it goes up 12 points": "$180 on 3 contracts. MES is $5 a point.",
    "How much would I lose on 4 MNQ with a 25 point stop": f"$200 on 4 contracts. {MNQ}", "What's my risk on 3 MNQ with a 15 point stop": f"$90 on 3 contracts. {MNQ}", "What's my risk with a 10 point stop on ES": f"$500 a contract. {ES}", "What's a 50 cent move in micro crude worth": "$50 a contract. MCL is $100 a point.",
    "What's a tick worth on ES": "$12.50 a tick on ES. A tick is 0.25, and a full point is $50.", "What's the tick value of crude": "$10 a tick on CL. A tick is 0.01, and a full point is $1,000.", "What's the tick value on MNQ": "$0.50 a tick on MNQ. A tick is 0.25, and a full point is $2.", "MNQ tick value": "$0.50 a tick on MNQ. A tick is 0.25, and a full point is $2.",
    "What's a point worth on NQ": "$20 a point on NQ. A tick is 0.25, worth $5.", "How much is a point on MNQ": "$2 a point on MNQ. A tick is 0.25, worth $0.50.", "What's the point value of micro gold": "$10 a point on MGC. A tick is 0.1, worth $1.", "What's the multiplier on MES": "$5 a point on MES. A tick is 0.25, worth $1.25.",
    "What's one tick on the ten year note": "$15.625 a tick on ZN. A tick is 0.015625, and a full point is $1,000.", "How much is a tick on gold": "$10 a tick on GC. A tick is 0.1, and a full point is $100.",
    "How many MNQ can I trade risking 200 dollars with a 20 point stop": "5 MNQ. A 20 point stop risks $40 each, so $200 in all.", "How many MNQ can I trade risking $250 with a 20 point stop": "6 MNQ. A 20 point stop risks $40 each, so $240 in all.", "How many contracts of MES can I trade with a 10 point stop risking 500 dollars": "10 MES. A 10 point stop risks $50 each, so $500 in all.",
    "How many ES can I trade risking 200 dollars with a 10 point stop": "None. One ES with a 10 point stop already risks $500.", "How many MCL can I trade if I risk 100 dollars with a 25 tick stop": "4 MCL. A 25 tick stop risks $25 each, so $100 in all.",
    "If I buy 2 MNQ at 21,500 and sell at 21,550": "Up $200. That's 50 points on 2 MNQ, at $2 a point.", "Long 3 MES from 6800 to 6812": "Up $180. That's 12 points on 3 MES, at $5 a point.", "What if I short 1 MNQ at 21500 and cover at 21450": "Up $100. That's 50 points on 1 MNQ, at $2 a point.", "If I buy MNQ at 21500 and get out at 21480": "Down $40. That's 20 points on 1 MNQ, at $2 a point.",
}
MATH = {
    "What's the percent change from 187 to 203": "Up 8.56%.", "Percent change from 203 to 187": "Down 7.88%.", "What percent is 12 of 80": "15%.", "What percent of 80 is 12": "15%.", "12 is what percent of 80": "15%.", "What's 203 minus 12 percent": "178.64.", "What's 187 plus 10 percent": "205.7.", "Add 10 percent to 250": "275.", "Take 15 percent off 80": "68.",
    "What's one percent of 2.5 million": "$25,000.", "What's 0.85 percent of 1.2 million": "$10,200.", "What's 1.2 million times 0.85 percent": "$10,200.", "What's a 1 percent fee on 500,000": "$5,000.", "How much is 85 basis points on 2 million": "$17,000.", "What's 25 basis points in percent": "0.25%.", "How many basis points is 1.5 percent": "150 basis points.",
    "If I lose 20 percent how much do I need to get back to even": "25%. A 20% loss takes that much to get back to even.", "How much do I need to make to recover from a 50 percent loss": "100%. A 50% loss takes that much to get back to even.", "How much do I need to break even after a 10 percent loss": "11.11%. A 10% loss takes that much to get back to even.",
    "What's 10,000 at 7 percent for 30 years": "$76,123. That's $66,123 of growth.", "What's 10,000 dollars growing at 7 percent for 30 years": "$76,123. That's $66,123 of growth.", "If I invest 5,000 at 8 percent for 10 years how much will I have": "$10,795. That's $5,795 of growth.", "What will 10,000 be worth in 20 years at 6 percent": "$32,071. That's $22,071 of growth.",
    "If I save 500 a month at 7 percent for 30 years": "$609,985. You'd have put in $180,000 of that.", "How long does it take to double at 8 percent": "About 9 years.", "How long to double my money at 7 percent": "About 10.2 years.", "What's the CAGR from 100 to 250 over 5 years": "20.11% a year.", "What's the annual return from 10,000 to 20,000 over 10 years": "7.18% a year.",
    "What's the present value of 100,000 in 10 years at 5 percent": "$61,391.33 today.", "What's the monthly payment on a 300,000 dollar loan at 6.5 percent for 30 years": "$1,896.20 a month. $382,633 of interest over the whole loan.", "What's the monthly payment on a 30,000 car loan at 7 percent for 60 months": "$594.04 a month. $5,642 of interest over the whole loan.",
    "What's the tax equivalent yield of 4 percent in the 24 percent bracket": "5.26%.", "What's the current yield on a 5 percent bond at 950": "5.26%.", "What's the current yield on a 5 percent bond trading at 95": "5.26%.", "What's the yield if it pays 2.40 a year and the price is 60": "4%.", "What's the P E if the price is 150 and earnings are 6": "25.", "What's the earnings yield at a P E of 25": "4%.",
}
for text, wanted in {**FUTURES, **MATH}.items():
    check(text, ask(text), ("answer", ("say", wanted)))
MNQ_CHART = "https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21"
for text, wanted in {  # with the chart in front of you, there's no need to say which
    "How much is 20 points": f"$40 a contract. {MNQ}", "What's my risk on 3 contracts with a 15 point stop": f"$90 on 3 contracts. {MNQ}", "How many can I trade risking 200 dollars with a 20 point stop": "5 MNQ. A 20 point stop risks $40 each, so $200 in all.", "What's a tick worth": "$0.50 a tick on MNQ. A tick is 0.25, and a full point is $2.",
    "How many contracts can I trade with a 25 point stop risking 500 dollars": "10 MNQ. A 25 point stop risks $50 each, so $500 in all.", "How much is 20 points on ES": f"$1,000 a contract. {ES}", "How much is 50 points on 2 contracts": f"$200 on 2 contracts. {MNQ}",
}.items():
    check(f"{text} (on the MNQ chart)", ask(text, page=MNQ_CHART), ("answer", ("say", wanted)))
    if "ES" not in text:
        check(f"{text} (nowhere near one)", (ask(text) or ("",))[0] == "answer", False)
        check(f"{text} (on a stock's chart)", (ask(text, page="https://www.tradingview.com/chart/?symbol=NVDA") or ("",))[0] == "answer", False)
for text, wanted in {
    "If I buy 100 shares at 180 and sell at 195": "Up $1,500. That's 8.33%.", "If I buy 50 shares of Nvidia at 180 and it goes to 171 how much do I lose": "Down $450. That's 5%.", "How many shares can I buy with 5,000 at 187": "26 shares, for $4,862.", "How many shares of Nvidia can I buy with 5000 dollars at 187 dollars": "26 shares, for $4,862.",
    "How much is 3 calls at 2.50": "$750. Each one covers 100 shares.", "How many shares can I buy risking 200 with a 5 dollar stop": "40 shares.",
}.items():
    check(text, ask(text), ("answer", ("say", wanted)))
for text in ("How much is 20 points on MNQ", "What's the percent change from 187 to 203", "How long does it take to double at 8 percent"):  # while a chart is up, too
    check(f"{text} (on a chart)", (ask(text, page="https://www.tradingview.com/chart/?symbol=NVDA") or ("",))[0], "answer")
for text in ("What's the point of gold", "What's the point of all this", "Buy 2 MNQ at 21500", "Sell one ES", "Short MNQ", "Go long 2 MNQ", "How is MNQ doing", "Pull up MNQ", "How many points did MNQ move today", "How much is MNQ up today", "What percent of people trade futures", "How much is a house in Denver", "Write a script that computes 20 points on MNQ",
             "Explain the tick value", "Give me two points about gold", "I made 20 points on MNQ yesterday and felt great about it", "How many points is a touchdown", "What's 5 percent", "Make three points about ES in the memo", "How long is the drive to Denver", "What will 2027 be like", "How much money do I have", "How much does Orion cost per month"):
    got = ask(text)
    check(f"{text} (not math)", bool(got) and got[0] == "answer", False)
print(f"{checked} sums checked, {wrong} wrong")
sys.exit(bool(wrong))
