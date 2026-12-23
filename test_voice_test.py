"""Checks the voice test you take yourself ("Shannon, test my voice"). Run: python3 test_voice_test.py"""

import random
import tempfile
from pathlib import Path

import commands
import controls
import hands
import hud
import lessons
import voice_test

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {"safari": "Safari", "notes": "Notes", "messages": "Messages", "calendar": "Calendar", "google chrome": "Google Chrome"}
folder = Path(tempfile.mkdtemp())
lessons.FILE = folder / "my_lessons.json"
voice_test.RESULTS = folder / "my_voice_test.txt"
SHOWN = []
hud.send = lambda **message: SHOWN.append(message) or True
wrong = done = 0


def check(name, fine, saw=""):
    global wrong, done
    done += 1
    if not fine:
        wrong += 1
        print(f"WRONG  {name}   saw: {saw}")


def in_front(app, page=""):
    controls.FRONT.update(app=app, page=page, title="")


def said():
    return SHOWN[-1].get("say", "") if SHOWN else ""


# asking for it
in_front("com.apple.Safari", "https://www.example.com/")
for text in ("Shannon, test my voice", "Test my voice", "Do a voice test", "Run a voice test", "Let's do a voice test", "Can you test my voice", "Start the voice test", "Another voice test", "Shannon, learn my voice", "Shannon, get to know my voice",
             "Shannon, test how well you hear me", "Voice test", "Shannon, let's practice my voice"):
    check(text, commands.parse(text) == ("voice test", None), commands.parse(text))
for text in ("What's a voice test", "Write a voice test for my app", "Test my code", "Test my strategy", "My voice is gone", "Find me voice lessons", "Search for voice training", "Play The Voice", "How do I train my voice"):
    check(text, (commands.parse(text) or ("",))[0] != "voice test", commands.parse(text))
in_front("com.anthropic.claudefordesktop")
check("in Claude, only with the name in front", commands.parse("Test my voice") is None and commands.parse("Shannon, test my voice") == ("voice test", None), (commands.parse("Test my voice"), commands.parse("Shannon, test my voice")))
check("Claude can't start it", "voice test" not in hands.MAY_DO)
check("and it isn't something to learn from Claude", "voice test" in lessons.NOT_LEARNED)

# what it asks you to read
in_front("com.apple.Safari", "https://www.example.com/")
check("plenty of names", len(set(voice_test.COMPANIES)) == len(voice_test.COMPANIES) > 300, len(voice_test.COMPANIES))
for name in voice_test.COMPANIES:
    for ask in voice_test.ASKS:
        action = voice_test.meaning_of(ask.format(name))
        check(ask.format(name), action and action[0] == "url" and "symbol=" in action[1], action)
charts = {}
for name in voice_test.COMPANIES:
    charts.setdefault(voice_test.meaning_of(f"Pull up a chart of {name}"), []).append(name)
check("no two of them are the same chart", all(len(names) == 1 for names in charts.values()), [names for names in charts.values() if len(names) > 1])
for phrase in voice_test.OTHERS:
    check(phrase, voice_test.meaning_of(phrase) not in (None, ()) and "tradingview.com/chart/?symbol=" not in str(voice_test.meaning_of(phrase)), voice_test.meaning_of(phrase))
check("each of the others is different", len({str(voice_test.meaning_of(phrase)) for phrase in voice_test.OTHERS}) == len(voice_test.OTHERS))
in_front("com.anthropic.claudefordesktop")
check("it doesn't matter what's in front of you", voice_test.meaning_of("Turn it down a little") and controls.FRONT["app"] == "com.anthropic.claudefordesktop")
in_front("com.apple.Safari", "https://www.example.com/")

# taking it
random.seed(4)
check("before it starts", not voice_test.going() and voice_test.reading() == "")
check("it starts", voice_test.begin() and voice_test.going() and len(voice_test.NOW["phrases"]) == 20 and voice_test.NOW["phrases"][0] in said() and "1 of 20" in said() and "Nothing opens" in said(), said())
check("half of them are companies", sum("symbol=" in str(voice_test.meaning_of(phrase)) for phrase in voice_test.NOW["phrases"]) == 10)
first, second = voice_test.NOW["phrases"][:2]
check("what's on the screen while you talk", first in voice_test.reading() and "1 of 20" in voice_test.reading())
before = list(commands.OPENED), dict(commands.LAST), list(commands.DID)
check("read right", voice_test.hear(first.lower() + ".") and voice_test.NOW["right"] == 1 and second in said() and "2 of 20" in said(), said())
check("nothing it heard counts as done", before == (list(commands.OPENED), dict(commands.LAST), list(commands.DID)))
check("read wrong", not voice_test.hear("Something about the weather in general") and len(voice_test.NOW["wrong"]) == 1 and "Something about the weather in general" in said() and "3 of 20" in said(), said())
check("missed altogether", voice_test.put_up("I didn't catch that.") and "3 of 20" in said() and "didn't catch" in said() and voice_test.NOW["at"] == 2, said())
third = voice_test.NOW["phrases"][2]
check("skip one", voice_test.hear("Skip this one") and third not in voice_test.NOW["phrases"] and "3 of 19" in said(), said())
for _ in range(17):
    voice_test.hear(voice_test.NOW["phrases"][voice_test.NOW["at"]])
check("the score at the end", not voice_test.going() and "18 of 19" in said() and (voice_test.the_name_in(second) or second) in said(), said())
kept = voice_test.RESULTS.read_text()
check("it's written down", "18 of 19 right" in kept and second in kept and "Something about the weather in general" in kept and first not in kept, kept)
check("how it went last time", voice_test.last_time().startswith("18 of 19 right"), voice_test.last_time())

# names it learns from you
voice_test.begin()
voice_test.NOW["phrases"][:5] = ["Pull up a chart of Teradyne", "Pull up a chart of Sysco", "Show me a chart of Ventas", "Pull up a chart of Nike", "Open the chart for Paychex"]


def now(text):
    in_front("com.apple.Safari", "https://www.example.com/")
    return str(commands.parse(commands.fix_words(text)))


check("a name heard as a word", not voice_test.hear("Pull up a chart of pteridine.") and lessons.saved()["heard"].get("pteridine", {}).get("only") == "charts", lessons.saved()["heard"])
check("next time it knows", now("Pull up a chart of pteridine").count("symbol=TER") == 1, now("Pull up a chart of pteridine"))
check("not a name with its own chart", not voice_test.hear("Pull up a chart of Cisco") and "cisco" not in lessons.saved()["heard"] and "CSCO" in now("Pull up a chart of Cisco"), lessons.saved()["heard"])
check("a place, when it's a chart", not voice_test.hear("Show me a chart of Ventura") and "VTR" in now("Show me a chart of Ventura") and "VTR" in now("Let me see the Ventura chart") and "VTR" in now("Pull up Ventura on TradingView"), now("Show me a chart of Ventura"))
check("and it's still a place", "Ventura" in now("What's the weather in Ventura") and "Ventura" in now("Directions to Ventura"), (now("What's the weather in Ventura"), now("Directions to Ventura")))
check("an everyday word", not voice_test.hear("Pull up a chart of night") and "NKE" in now("Pull up a chart of night"), now("Pull up a chart of night"))
check("which stays a word", commands.fix_words("Make a chart of night shifts by week") == "Make a chart of night shifts by week" and commands.fix_words("Good night") == "Good night" and commands.fix_words("What's on tonight") == "What's on tonight")
check("what you call it out loud", "Nike" in str(lessons.saved()["heard"]["night"]))
check("stop early", voice_test.hear("Stop") and not voice_test.going() and "0 of 4" in said() and "Teradyne" in said() and "remember how you say Teradyne, Ventas and Nike" in said(), said())
check("stop before you start", voice_test.begin() and voice_test.hear("never mind") and not voice_test.going() and voice_test.RESULTS.read_text().count("right") == 2, said())

# walking away
voice_test.begin()
voice_test.NOW["last"] -= voice_test.PATIENCE + 5
check("it ends by itself when you leave", not voice_test.going() and voice_test.reading() == "")
print(f"{done} voice test checks, {wrong} wrong")
raise SystemExit(bool(wrong))
