"""Checks that what people say around a request doesn't change it: "hold on, do me a favor and pull up MNQ real quick, thanks man". Run: python3 test_plainly.py"""

import re
import sys
import tempfile
from pathlib import Path

import commands
import controls
import lessons
import plainly

lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"  # yours is left alone
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Calendar", "Reminders", "News", "Clock")}
PAGES = {"news": ("com.apple.Safari", "https://www.nytimes.com/a"), "chart": ("com.apple.Safari", "https://www.tradingview.com/chart/?symbol=SPY"), "video": ("com.apple.Safari", "https://www.youtube.com/watch?v=abc"), "claude": ("com.anthropic.claudefordesktop", "")}
CHART = "https://www.tradingview.com/chart/?symbol="
checked = wrong = 0


def ask(text, where="news", showing=""):
    controls.FRONT.update(app=PAGES[where][0], page=PAGES[where][1], title="")
    controls.SHOWING = showing
    commands.DID.clear()
    commands.OPENED.clear()
    commands.LAST.clear()
    if PAGES[where][1]:
        commands.remember(("url", PAGES[where][1]))
        commands.DID.clear()
    return commands.parse(commands.fix_words(text))


def check(what, got, wanted=True):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def same(one, other):
    """The same thing to do. When you ask for a picture to go to Claude, the words around it may stay."""
    timeless = lambda action: re.sub(r"\d{10}(?:\.\d+)?", "", str(action))
    return bool(one) and bool(other) and (one[0] == other[0] == "look" or timeless(one) == timeless(other))


COMMANDS = {
    "news": ["Schedule a call with Keith tomorrow at 3", "Compare SPY and QQQ", "Split the screen with Notes", "What stocks are moving today", "How's the traffic", "Email Katie", "Pull up the Clemson score", "Pull up a chart of Nvidia", "Pull up MNQ", "Go to YouTube", "Search YouTube for golf tips", "Close this tab", "Go back", "Scroll down", "Turn it up", "Pause it", "Open Notes", "Open my email", "Go to Amazon and search for TVs", "Zoom in", "Close all the other tabs", "What time is it", "Set a timer for ten minutes"],
    "chart": ["Switch it to MCL", "Go to the five minute", "Show me the daily", "What about gold", "Is this bullish", "Zoom in"],
    "video": ["Play the first video", "Skip ahead thirty seconds", "Full screen", "Click on the second one", "Go back ten seconds", "Search for Looney Tunes"],
}
BEFORE = """okay so|alright so|um|hey can you|yo|yeah can you|okay cool|alright bet|hold on|hold up|wait|wait a second|one sec|actually|oh yeah|and then|can you please|go ahead and|i need you to|you know what|you know what let's|real quick|if you can|when you get a chance|do me a favor and|do me a favor|
hey shannon|dude|like|basically|what i want is for you to|what i need you to do is|i'm gonna need you to|i was wondering if you could|is there any way you can|any chance you could|think you could|mind if you|go on and|maybe|okay now what i want you to do is|try to|first|for now|now i want you to|so yeah|right|right so""".replace("\n", "").split("|")
AFTER = """please|for me|for me please|real quick|right now|thanks|thank you|thanks man|bro|dude|will you|would you|can you|if you can|if possible|okay|or something|or whatever|and stuff|for a second|when you get a chance|if you don't mind|my guy|homie|please shannon|quickly|asap|then|also|instead|though|actually|i guess|thank you so much|please and thank you""".replace("\n", "").split("|")
for where, lines in COMMANDS.items():
    for line in lines:
        usual, low = ask(line, where), line if line.split()[0].isupper() else line[0].lower() + line[1:]
        check(f"{line} on its own  ({where})", bool(usual))
        for lead in BEFORE:
            for joint in (" ", ", "):
                said = lead[0].upper() + lead[1:] + joint + low
                got = ask(said, where)
                check(f"{said}  ({where})", got if not same(got, usual) else True)
        for tail in AFTER:
            for joint in (" ", ", "):
                got = ask(line + joint + tail, where)
                check(f"{line}{joint}{tail}  ({where})", got if not same(got, usual) else True)

for text, wanted, *where in (
    ("Could you like pull up like a chart of like Tesla", ("url", CHART + "TSLA")), ("Hold on, do me a favor and pull up MNQ real quick, thanks man", ("url", CHART + "CME_MINI%3AMNQ1%21")), ("Pull up for me a chart of Nvidia", ("url", CHART + "NVDA")),
    ("Wait, pause", ("media", "pause")), ("Hold on pause it", ("media", "pause")), ("Let me just search YouTube for golf tips", ("url", "https://www.youtube.com/results?search_query=golf+tips")), ("We should probably close this tab", ("close", ("", 1, "current"))),
    ("I need to check my email", ("url", "https://mail.google.com")), ("Let me check my email", ("url", "https://mail.google.com")), ("Check my email", ("url", "https://mail.google.com")), ("I need to check my Schwab account", ("url", "https://www.schwab.com")),
    ("Pull up a chart of Nvidia for a minute", ("url", CHART + "NVDA")), ("Open a new tab for a sec", ("browser", "new tab")), ("One sec, skip ahead thirty seconds", ("video", ("skip", 30))), ("Wait a second, set a timer for ten minutes", ("timer", (600, ""))), ("Hold up, set a timer for ten minutes", ("timer", (600, ""))),
    ("Next, play the first video", ("click", ("", 1, "video")), "video"), ("Now zoom in", ("browser", "zoom in"), "chart"), ("Search for Looney Tunes", ("url", "https://www.google.com/search?q=Looney+Tunes")), ("Q2, open my email", ("url", "https://mail.google.com")), ("Play next", ("media", "next")),
    # endings and starts that belong to what you're asking for
    ("Search for Spider Man", ("url", "https://www.google.com/search?q=Spider+Man")), ("Search for Apocalypse Now", ("url", "https://www.google.com/search?q=Apocalypse+Now")), ("Play Rocket Man", ("url", "https://www.youtube.com/results?search_query=Rocket+Man")), ("Set a timer for a minute", ("timer", (60, ""))),
    ("Text Katie thank you so much", ("text", ("Katie", "Thank you so much"))), ("Remind me to send her a thank you", ("reminder", ("Send her a thank you", None))), ("Remind me to call mom, thanks", ("reminder", ("Call mom", None))), ("Type I'll be there in a second", ("type", "I'll be there in a second")),
    ("Quit Shannon", ("quit shannon", None)), ("Good night, Shannon", ("answer", ("say", "Good night."))), ("Reload Shannon", ("restart", None)), ("I need two tickets. One for me, one for my friend", ("url", "https://www.google.com/search?q=two+tickets+One+for+me+one+for+friend")),
    # and these aren't requests for Shannon at all
    ("Let me know when it's done", None), ("Let me think about it", ("nothing yet", None)), ("Hold on to that thought", None), ("Wait for it to load", None), ("Let me get back to you", None), ("I want to go to sleep", None), ("We should go over the plan tomorrow", None), ("Can I close this", None), ("First let me explain what happened", None),
    ("Lock the computer when I leave", None), ("Pause it when the ad comes on", None), ("Close this when it's done", None), ("What would you do", None), ("Who can you ask", None), ("Hi Google please send mail to mom", None), ("Ok Google I need a meeting with the CFO on Thursday", None), ("Which tab is making noise", ("tab", ("which plays", [], None))),
    ("Wait, go back to the first design", None, "claude"), ("Yeah, open the second one", None, "claude"), ("What I need you to do is make the text bigger", None, "claude"), ("Actually, zoom in on the third point", None, "claude"), ("Hold on, pull up MNQ", ("url", CHART + "CME_MINI%3AMNQ1%21"), "claude"),
):
    check(f"{text}  ({(where or ['news'])[0]})", ask(text, *where), wanted)
check("Yes, close it, while Claude's answer is up", ask("Yes, close it", showing="all"), None)
check("Yes, close it, when it isn't", ask("Yes, close it"), ("close", ("", 1, "current")))
check("an ending comes off", plainly.without_end("Go to YouTube if you can, thanks bro"), "Go to YouTube")
check("a start comes off", plainly.without_start("One sec, do me a favor, search for golf tips"), "search for golf tips")
check("\"no\" stays for putting things right", plainly.without_start("No, the second one"), "No, the second one")
check("nothing changes in what you dictate", plainly.without_end("Type see you soon, thanks"), "Type see you soon, thanks")
print(f"{checked} run-ups and endings checked, {wrong} wrong")
sys.exit(bool(wrong))
