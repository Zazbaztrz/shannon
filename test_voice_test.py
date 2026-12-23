"""Checks the voice test you take yourself ("Shannon, test my voice"). Run: python3 test_voice_test.py"""

import json
import random
import tempfile
import wave
from pathlib import Path

import numpy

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
voice_test.VOICE, voice_test.YOUR_LINES = folder / "my_voice", folder / "my_voice_list.txt"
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
for text in ("Shannon, test my voice", "Test my voice", "Do a voice test", "Run a voice test", "Let's do a voice test", "Can you test my voice", "Start the voice test", "Another voice test", "Shannon, test how well you hear me", "Voice test", "Shannon, check my voice again"):
    check(text, commands.parse(text) == ("voice test", None), commands.parse(text))
for text in ("Shannon, learn my voice", "Learn my voice", "Shannon, get to know my voice", "Shannon, let's practice my voice", "Do my voice training", "Continue my voice training", "Shannon, keep learning my voice", "Shannon, train on my voice", "Shannon, learn how I talk",
             "Shannon, give me the hard ones", "Shannon, let's do the hard list", "Shannon, continue the hard ones", "Shannon, go through the complicated words"):
    check(text, commands.parse(text) == ("voice test", "all"), commands.parse(text))
for text in ("What's a voice test", "Write a voice test for my app", "Test my code", "Test my strategy", "My voice is gone", "Find me voice lessons", "Search for voice training", "Play The Voice", "How do I train my voice", "Give me the hard ones", "Learn my schedule", "What are the hard words in this"):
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
check("nothing to go back to at the start", (lambda now: (voice_test.start(["Scroll down", "Mute it"]), voice_test.hear("go back"), "first one" in said(), voice_test.NOW.clear(), voice_test.NOW.update(now))[2])(dict(voice_test.NOW)), said())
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

# learning your voice: the hard list
everything = voice_test.lines()
check("a long list", len(everything) == len(set(everything)) > 100, len(everything))
for line in everything:
    check(f"{line} (as itself)", voice_test.understood(line, line) and voice_test.understood(line, line + "."), voice_test.meaning_of(line))
check("a question for Claude needs its words", not voice_test.understood("What does the Howey test decide", "What does the how we test the side") and voice_test.understood("What does the Howey test decide", "What does the Howey Test decide?"))
check("the right chart, but not the right time", not voice_test.understood("Pull up a fifteen minute chart of MNQ", "Pull up a fifty minute chart of MNQ") and voice_test.understood("Pull up a fifteen minute chart of MNQ", "Pull up a 15-minute chart of MNQ."))
for read, heard in {"Text Katie that I'm running ten minutes late": "Text Katie that I'm running 10 minutes late", "Email Kyle about the dashboard": "E-mail Kyle about the dashboard.", "How far is it to Savannah": "How far is it to Savanah?", "Where's Tysons Corner": "Where's Tyson's Corner", "At nine twenty five pull up MNQ": "At 9:25, pull up MNQ."}.items():
    check(f"{heard} (close enough)", voice_test.understood(read, heard), (voice_test.meaning_of(read), voice_test.meaning_of(heard)))
for read, heard in {"Text Katie that I'm on my way": "Text Katie that I'm on the highway", "Pull up a chart of Sysco": "Pull up a chart of Cisco", "Directions to Marblehead Neck": "Directions to marble and neck", "Set a timer for ten minutes": "Set a timer for 2 minutes"}.items():
    check(f"{heard} (not close enough)", not voice_test.understood(read, heard), (voice_test.meaning_of(read), voice_test.meaning_of(heard)))
check("a few seconds later is still the same", voice_test.alike(("later", (1798122300.0, "pull up MNQ")), ("later", (1798122302.0, "Pull up MNQ."))) and not voice_test.alike(("timer", (600, "")), ("timer", (660, ""))) and not voice_test.alike(("timer", (15, "")), ("timer", (16, ""))))
voice_test.YOUR_LINES.write_text("# mine\nDirections to the marina\n\nPull up MNQ\n")
check("yours come first, and nothing twice", voice_test.lines()[:2] == ["Directions to the marina", "Pull up MNQ"] and len(voice_test.lines()) == len(everything) + 1)
total = len(voice_test.lines())
commands.YOUR_LINES = voice_test.YOUR_LINES
voice_test.YOUR_LINES.write_text("# mine\nDirections to Marblehead Neck\nFind parking near the Kauffman Center\nWhere's Tysons Corner\nGibsons Steakhouse\nPull up the January numbers\nAsk about Quantinuum\n")
check("the names in your lines", [name for name, _ in commands.names_of_yours(1)] == ["Marblehead Neck", "Kauffman Center", "Tysons Corner", "Gibsons Steakhouse", "Quantinuum"], [name for name, _ in commands.names_of_yours(1)])
for heard, meant in {"Directions to marble had neck": "Directions to Marblehead Neck", "Find parking near the Coffman Center.": "Find parking near the Kauffman Center.", "Book a table at Gibson's stake house": "Book a table at Gibsons Steakhouse", "Where's Tyson's Corner?": "Where's Tysons Corner?", "What's quantinium worth": "What's Quantinuum worth",
                     "Write a story about a marble and a neck": "Write a story about a marble and a neck", "Go to Rockefeller Center": "Go to Rockefeller Center", "I'm at the ferry": "I'm at the ferry"}.items():
    check(f"{heard} (your way)", commands.fix_words(heard) == meant, commands.fix_words(heard))
voice_test.YOUR_LINES.write_text("# mine\nDirections to the marina\n\nPull up MNQ\n")
for heard in ("Chandler in my voice", "Shannon learned my voice.", "Shannon learn my voice", "Channel in my voice", "Hey Shannon, turn my voice"):
    in_front("com.anthropic.claudefordesktop")
    check(f"{heard} (in Claude)", commands.parse(commands.fix_words(heard)) == ("voice test", "all"), commands.fix_words(heard))
for heard in ("Write it in my voice", "Rewrite this in my voice", "I lost my voice", "Shannon, type hello in my voice", "Describe my voice"):
    check(f"{heard} (not that)", "learn" not in commands.fix_words(heard), commands.fix_words(heard))
in_front("com.apple.Safari", "https://www.example.com/")
check("it starts", voice_test.learn() and f"1 of {total}:" in said() and "Directions to the marina" in said() and "recordings" in said() and "my_voice folder" in said(), said())


def read_out(text):
    voice_test.NOW["audio"] = numpy.sin(numpy.arange(16_000) / 20).astype("float32") * 0.3
    return voice_test.hear(text)


check("right, and recorded", read_out("Directions to the marina.") and f"2 of {total}:" in said() and (voice_test.VOICE / "001 Directions to the marina.wav").exists(), said())
with wave.open(str(voice_test.VOICE / "001 Directions to the marina.wav")) as file:
    check("a recording you can play", (file.getframerate(), file.getnchannels(), file.getnframes()) == (16_000, 1, 16_000))
check("wrong, and recorded", not read_out("Pull up the thing in queue") and [(one["read"], one["right"], one["file"]) for one in voice_test.so_far()][-1] == ("Pull up MNQ", False, "002 Pull up MNQ.wav"), voice_test.so_far())
third = voice_test.NOW["phrases"][2]
check("say it again after a stumble", read_out(third + " uh no wait") in (True, False) and len(voice_test.so_far()) == 3 and voice_test.hear("Wait, let me do that again") and third in said() and f"3 of {total}:" in said() and len(voice_test.so_far()) == 2 and voice_test.NOW["right"] == 1 and len(voice_test.NOW["wrong"]) == 1 and len(list(voice_test.VOICE.glob("*.wav"))) == 2, said())
check("a break", voice_test.hear("Stop") and not voice_test.going() and "1 of 2 right" in said() and f"{total - 2} to go" in said() and len(voice_test.so_far()) == 2, said())
check("the word stop isn't recorded", len(list(voice_test.VOICE.glob("*.wav"))) == 2)
check("where you left off", voice_test.learn() and voice_test.NOW["phrases"][0] == third and f"3 of {total}:" in said() and "Picking up" in said(), said())
while voice_test.going():
    read_out(voice_test.NOW["phrases"][voice_test.NOW["at"]])
check("the end of the list", "That's everything" in said() and f"{total - 1} of {total} right" in said() and "again for the ones I got wrong" in said(), said())
check("then the ones it missed", voice_test.learn() and voice_test.NOW["phrases"] == ["Pull up MNQ"] and "the ones I got wrong" in said(), (voice_test.NOW, said()))
check("which it gets this time", read_out("Pull up MNQ") and not voice_test.going() and f"{total} of {total} right" in said() and "again" not in said(), said())
check("how far you are", f"{total} of {total} hard lines read" in voice_test.last_time(), voice_test.last_time())
check("a test keeps no recordings", voice_test.begin() and (read_out(voice_test.NOW["phrases"][0]) or True) and len(voice_test.so_far()) == total + 1 and voice_test.hear("stop"))
check("the file is plain to read", json.loads((voice_test.VOICE / "what_you_read.json").read_text())[0]["read"] == "Directions to the marina")

# walking away
voice_test.begin()
voice_test.NOW["last"] -= voice_test.PATIENCE + 5
check("it ends by itself when you leave", not voice_test.going() and voice_test.reading() == "")
print(f"{done} voice test checks, {wrong} wrong")
raise SystemExit(bool(wrong))
