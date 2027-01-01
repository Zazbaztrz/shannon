"""Checks "don't", "no wait", "I mean" and "not that one". Run: python3 test_changes.py"""

import sys
import time
from datetime import datetime

import commands
import controls
import test_controls as sample

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: dict(sample.APPS)
PAGES = {"news": "https://www.nytimes.com/a", "video": "https://www.youtube.com/watch?v=abc", "chart": "https://www.tradingview.com/chart/?symbol=NVDA", "claude": ""}
CHART, GOOGLE = "https://www.tradingview.com/chart/?symbol=", "https://www.google.com/search?q="
checked = wrong = 0


def fresh(where="news"):
    controls.FRONT.update(app="com.anthropic.claudefordesktop" if where == "claude" else "com.apple.Safari", page=PAGES[where])
    commands.LAST.clear(), commands.OPENED.clear(), commands.DID.clear()


def check(what, got, wanted):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def does(text, wanted, where="news"):
    fresh(where)
    check(f"{text}  [{where}]", commands.parse(text), wanted)


def url(page):
    return "url", page


# "don't" never does it, however you put it and wherever you are
COMMANDS = """mute it|turn it down|turn it up|pause the video|stop the video|close this tab|close Safari|quit Spotify|scroll down|scroll up|open Spotify|open Notes|go to YouTube|go to Amazon|pull up a chart of Nvidia|pull up pictures of dogs|click the first video|click Save|press enter|take a screenshot
set a timer for five minutes|cancel the timer|remind me to call Katie at 5|hide this app|minimize the window|put Safari on the left|go back|refresh the page|zoom in|next tab|skip the ad|search for golf clubs|look at my screen|turn on dark mode|lock my screen|text Katie hello|open my downloads
show numbers|start dictation|shut down my Mac|stop listening|bookmark this|type hello|select all|paste it|delete that|go to sleep""".replace("\n", "|").split("|")
for command in COMMANDS:
    for way in ("Don't {}", "Do not {}.", "No, don't {}!", "Please don't {}", "Shannon, don't {}", "I don't want you to {}", "I didn't say {}", "You don't need to {}", "Never {}"):
        for where in ("news", "video", "chart"):
            fresh(where)
            text = way.format(command)
            action = commands.parse(text)
            check(f"{text}  [{where}]", action if action not in (None, ("leave it", None), ("awake", ("on", None))) else None, None)  # "don't lock my screen": it stays on
            if action is None and command in ("mute it", "close this tab", "press enter", "quit Spotify", "lock my screen", "stop listening"):
                check(f"{text}  [{where}]  is understood", action, ("leave it", None))
fresh()
check("sure enough not to second-guess it", commands.how_sure("Don't close this tab"), 2)

# right after it happened, it's taken back
for first, then, wanted in (
    ("Close this tab", "Don't close it", ("browser", "reopen")), ("Close this tab", "No, don't close that!", ("browser", "reopen")), ("Close this tab", "I didn't mean that", ("browser", "reopen")), ("Close this tab", "Don't!", ("browser", "reopen")),
    ("Pause the video", "Don't pause it", ("media", "play")), ("Mute it", "I didn't say mute it", ("volume", ("mute", False))), ("Turn it down", "Don't turn it down", ("volume", ("by", 15))), ("Scroll down", "Don't scroll down", ("scroll", ("up", 1))),
    ("Go to Amazon", "I didn't say Amazon", ("tab", ("back", [], None))), ("Go to Amazon", "Don't do that", ("tab", ("back", [], None))), ("Open Spotify", "Don't open Spotify", ("last app", None)), ("Set a timer for five minutes", "I didn't ask for a timer", ("timers", ("cancel", "<last>"))),
    ("Take a screenshot", "I didn't ask you to take a screenshot", ("leave it", None)), ("Scroll down", "I didn't say go to Amazon", ("leave it", None)), ("Pull up a chart of Nvidia", "I didn't say Nvidia, I said Tesla", url(CHART + "TSLA")),
):
    fresh("video")
    commands.parse(first)
    check(f"{first} ... {then}", commands.parse(then), wanted)
fresh("video")
commands.parse("Close this tab")
commands.DID[-1] = (time.time() - 90, commands.DID[-1][1])
check("a minute and a half later it's not about that anymore", commands.parse("Don't close it"), ("leave it", None))

# "don't" that means something else
for text, wanted in {
    "Don't show me Claude's answers": ("show answers", False), "Don't read your answers out loud": ("read answers", False), "Don't mute my music when I talk": ("mute while talking", False), "Leave the music on while I talk": ("mute while talking", False),
    "Mute the video when I'm talking": ("mute while talking", True), "Never mind, go to Amazon": url("https://www.amazon.com"), "I don't know, open Spotify": ("app", "Spotify"), "Why don't you open Spotify?": ("app", "Spotify"), "Why don't we search YouTube for golf tips": url("https://www.youtube.com/results?search_query=golf+tips"),
    "Play don't stop believing": url("https://www.youtube.com/results?search_query=don%27t+stop+believing"), "Search for never gonna give you up": url(GOOGLE + "never+gonna+give+you+up"), "No, don't. Go to Amazon": url("https://www.amazon.com"),
    "Don't use em dashes in my essay": None, "Don't make the email too long": None, "I didn't mean to hurt her feelings, how do I apologize?": None, "I don't want to live anymore": None, "Don't worry about it": ("answer", ("say", "Okay.")), "Don't you think Nvidia is expensive?": None, "Don't include the disclosures in the slide": None,
    "Don't open a new tab for this, just tell me": None, "You don't have to answer right away": None, "Don't forget to include the table": None, "Don't forget to mention the meeting on Friday": None, "Why don't birds get electrocuted?": None, "Why don't you like my essay?": None,
}.items():
    does(text, wanted)
for text in ("Don't close it", "Don't do that", "Don't pull up a chart of Nvidia"):
    does(text, None, "claude")  # you're talking to Claude
does("Shannon, don't close it", ("leave it", None), "claude")
fresh()
reminder = commands.parse("Don't forget to call Katie at 5")
check("don't forget, with a time", (reminder or ("",))[0] == "reminder" and reminder[1][0] == "Call Katie" and reminder[1][1].hour == 17, True)

# second thoughts, one thing instead of another
for text, wanted in {
    "Don't close it, minimize it": ("window", ("minimize", None)), "Don't open Safari, open Notes": ("app", "Notes"), "Don't pause it, just turn it down": ("volume", ("by", -15)), "No, don't go to Amazon, go to Target": url("https://www.target.com"), "Don't go to Amazon. Go to Walmart instead": url("https://www.walmart.com"),
    "Don't search Google, search YouTube for golf tips": url("https://www.youtube.com/results?search_query=golf+tips"), "Don't click that, click the second one": ("click", ("", 2, "")), "Open Spotify but don't play anything": ("app", "Spotify"), "Go to YouTube without playing anything": url("https://www.youtube.com"),
    "Pull up a chart of Nvidia, I mean Tesla": url(CHART + "TSLA"), "Pull up a chart of Nvidia, no wait, Tesla": url(CHART + "TSLA"), "Pull up a chart of Nvidia. No wait, Tesla.": url(CHART + "TSLA"), "Pull up a chart of Nvidia, sorry, Tesla": url(CHART + "TSLA"), "Pull up a chart of Nvidia, actually make that Tesla": url(CHART + "TSLA"),
    "Pull up a chart of MNQ wait no MES": url(CHART + "CME_MINI%3AMES1%21"), "Chart of the S&P, I mean the Nasdaq": url(CHART + "NASDAQ%3ANDX"), "Pull up the five minute, no wait, the hourly chart of Nvidia": url(CHART + "NVDA&interval=60"), "Pull up a chart of Nvidia. Actually, make it the hourly.": url(CHART + "NVDA&interval=60"),
    "Show me Nvidia, sorry, AMD on TradingView": url(CHART + "AMD"), "Go to Amazon, I mean Target": url("https://www.target.com"), "Go to Amazon, no wait, go to Target": url("https://www.target.com"), "Go to Target, no wait, Walmart, and search for lamps": url("https://www.walmart.com/search?q=lamps"),
    "Search Amazon for TVs, I mean laptops": url("https://www.amazon.com/s?k=laptops"), "Go to Amazon and search for TVs, I mean laptops": url("https://www.amazon.com/s?k=laptops"), "Search YouTube for golf tips, I mean putting tips": url("https://www.youtube.com/results?search_query=putting+tips"), "Pull up pictures of dogs, I mean cats": url(GOOGLE + "pictures+of+cats&udm=2"),
    "Open Spotify, no wait, Notes": ("app", "Notes"), "Shannon, open Spotify, I mean Notes": ("app", "Notes"), "Close Safari, no, Notes": ("close app", "Notes"), "Turn it down, no, up": ("volume", ("by", 15)), "Volume to 50, no, 40": ("volume", ("set", 40)), "Pause, no, play": ("media", "play"),
    "Scroll down, I mean up": ("scroll", ("up", 1)), "Skip ahead 10 seconds, no, 30": ("video", ("skip", 30)), "Put Safari on the left, I mean the right": ("window", ("right", "Safari")), "Go to the first tab, no, the second tab": ("tab", ("2", [], None)), "Open the second link, no the third": ("click", ("", 3, "link")),
    "Set a timer for five minutes, no, ten minutes": ("timer", (600, "")), "Set a timer for five, I mean ten minutes": ("timer", (600, "")), "Set a five minute timer, no, ten": ("timer", (600, "")), "Open my downloads, I mean documents": ("folder", "Documents"),
    "Pull up a, pull up a chart of Nvidia": url(CHART + "NVDA"), "Can you pull up, can you pull up a chart of Nvidia": url(CHART + "NVDA"), "Go to the, go to the second tab": ("tab", ("2", [], None)), "Pull up, I mean, a chart of Nvidia": url(CHART + "NVDA"),
    "Go to the second tab, not the first": ("tab", ("2", [], None)), "Go to Target instead of Amazon": url("https://www.target.com"), "Click the second link, not the first one": ("click", ("", 2, "link")), "Pull up the daily chart of Nvidia, not the weekly": url(CHART + "NVDA&interval=D"), "Search for shoes not made in China": url(GOOGLE + "shoes+not+made+in+China"),
    "Play Sorry by Justin Bieber": ("spotify", ("play", "Sorry by Justin Bieber", False)), "Play Sorry, by Justin Bieber": ("spotify", ("play", "Sorry by Justin Bieber", False)), "Search for no country for old men": url(GOOGLE + "no+country+for+old+men"),
    "Type I'm late, sorry": ("type", "I'm late, sorry"), "Text Katie I'm at the store, no wait, the gym": ("text", ("Katie", "I'm at the store, no wait, the gym")), "I think the answer is B, no wait, C": None, "What do you think about Nvidia, actually Tesla?": None, "Tell me why, not how": None,
    "Pull up a chart of Apple and actually compare it with Microsoft": ("steps", [url(CHART + "AAPL"), ("two windows", [CHART + "AAPL", CHART + "MSFT"])]),
}.items():
    does(text, wanted)
does("Make it the five minute, no the fifteen", url(CHART + "NVDA&interval=15"), "chart")
does("Now Tesla, I mean AMD", url(CHART + "AMD"), "chart")
fresh()
kind, (what, when) = commands.parse("Remind me tomorrow at 9, actually 10, to email Kyle")
check("a reminder with a change of time", (kind, what, when.hour, when.date() > datetime.now().date()), ("reminder", "Email Kyle", 10, True))
fresh()
class Afternoon(datetime):
    now = classmethod(lambda cls, tz=None: datetime(2026, 12, 22, 14, 30))
real, controls.datetime = controls.datetime, Afternoon  # "at 6" is this evening in the afternoon, and this morning in the middle of the night
kind, (what, when) = commands.parse("Remind me at 5, no, 6 to call Katie")
controls.datetime = real
check("and another", (kind, what, when.hour), ("reminder", "Call Katie", 18))

# taking it all back at the end
for text, wanted in {
    "Quit Spotify. No, wait. Don't.": True, "Close the tab. Actually, don't.": True, "Go to Amazon, actually no": True, "Go to Amazon, no wait": True, "Open Spotify, no no no": True, "Go to YouTube, actually never mind": True, "Close it, don't do it": True,
    "Is it a yes or a no?": False, "They won't and I don't": False, "Go to Amazon no wait go to Target": False, "I like it. Don't you?": False, "Yes and no": False, "Open the door": False,
}.items():
    check(f"taken back: {text}", commands.cancelled(text), wanted)

# and it's quick, even for a long message that's full of second thoughts
fresh()
start = time.time()
for text in ("I was thinking about the presentation, actually, no wait, the spreadsheet for Blue Heron, I mean the buffer ETF one, and whether we should, sorry, whether I should add the outcome period, no, the cap, to the first table" , "Pull up the thing, no wait, the other thing, I mean the one with the, sorry, the blue one with the big, no, small letters on it"):
    commands.parse(text)
check("quick", time.time() - start < 1.5, True)
print(f"{checked} changes of mind checked, {wrong} wrong")
sys.exit(bool(wrong))
