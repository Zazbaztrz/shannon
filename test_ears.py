"""Checks how Shannon chooses between the speech model's guesses. Run: python3 test_ears.py

It uses a pretend speech model, so it needs no microphone and downloads nothing.
"""

import re
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path
from types import SimpleNamespace as Bag

import numpy as np

for name, parts in {
    "faster_whisper": {"WhisperModel": lambda name, **how: ("on the processor", name, how)},
    "faster_whisper.tokenizer": {"Tokenizer": lambda *_, **__: Bag(decode=lambda words: words, encode=lambda text: text, sot_sequence=[0], no_timestamps=1)},
    "faster_whisper.vad": {"VadOptions": lambda **_: None, "get_speech_timestamps": lambda audio, _: [audio] if np.abs(audio).max() > 0.01 else [], "collect_chunks": lambda audio, found, **_: (found, None), "get_vad_model": lambda: lambda sound: np.abs(sound.reshape(-1, 512)).max(axis=1) > 0.01},
    "ctranslate2": {"StorageView": Bag(from_array=lambda array: array)},
}.items():
    sys.modules[name] = types.ModuleType(name)
    sys.modules[name].__dict__.update(parts)

import commands  # noqa: E402
import controls  # noqa: E402
import ears  # noqa: E402
import lessons  # noqa: E402

lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"  # yours is left alone


MISSING = [-20.0]  # how badly everything else fits


class Model:
    """Guesses what it's told to: plain when it has no hints, hinted when it does."""

    hf_tokenizer, max_length = None, 448

    def __init__(self, plain, hinted=(), fits=None):
        self.plain, self.hinted, self.passes, self.windows, self.fits = plain, hinted or plain, [], [], fits
        self.model = Bag(is_multilingual=False, generate=self.generate, **({"align": self.align} if fits is not None else {}))

    def feature_extractor(self, audio):
        return np.zeros((80, len(audio) // 160 + 1), "float32")

    def encode(self, sound):
        self.windows.append(sound.shape[1])
        return np.zeros((1, sound.shape[1] // 2, 8), "float32")

    def align(self, sound, _, texts, __):
        """How well each text fits the recording. Anything that isn't in the list fits badly."""
        assert sound.shape[0] == len(texts) and sound.shape[1] <= 250, sound.shape
        self.passes.append("fit")
        return [Bag(text_token_probs=[np.exp(self.fits.get(text.strip(" ."), MISSING[0]) / 4)] * 4) for text in texts]

    def get_prompt(self, _, __, hotwords=None, **___):
        return ["hinted"] if hotwords else ["plain"]

    def generate(self, _, prompts, **__):
        self.passes.append(prompts[0][0])
        guesses = self.plain if prompts[0][0] == "plain" else self.hinted
        return [Bag(sequences_ids=[text for _, text in guesses], scores=[score for score, _ in guesses], no_speech_prob=0.01)]

    def transcribe(self, audio, **_):
        self.passes.append("long")
        return [Bag(text="the long way round")], None


class OnTheChip:
    """The same thing the way chip.py does it: fit instead of align, and nothing for long recordings."""

    hf_tokenizer, max_length, is_multilingual = None, 448, False
    feature_extractor, encode, get_prompt, generate = Model.feature_extractor, Model.encode, Model.get_prompt, Model.generate

    def __init__(self, plain, hinted=(), fits=None):
        self.plain, self.hinted, self.passes, self.windows, self.fits, self.model = plain, hinted or plain, [], [], fits or {}, self

    def fit(self, sound, start, texts, kept):
        assert start == [0, 1] and kept <= 250, (start, kept)
        self.passes.append("fit")
        return [[self.fits.get(text.strip(" ."), -20.0)] for text in texts]


commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {"spotify": "Spotify", "safari": "Safari", "notes": "Notes"}
controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/")
speech = np.sin(np.arange(3 * 16_000) / 20).astype("float32")
checked = wrong = 0


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


def hears(plain, hinted=(), audio=speech, sure=commands.how_sure, fits=None, on=Model):
    model = on(plain, hinted, fits)
    commands.OPENED.clear()
    commands.DID.clear()
    return ears.hear(model, audio, sure), model


text, model = hears([(-0.1, "Scroll down."), (-0.4, "Scroll town.")])
check("a clear command", text == "Scroll down." and model.passes == ["plain"], (text, model.passes))
check("a short phrase gets the short window", model.windows == [1500], model.windows)
text, _ = hears([(-0.3, "Hide the sap."), (-0.5, "Hide this app.")])
check("the second guess makes sense and the first doesn't", text == "Hide this app.", text)
text, _ = hears([(-0.1, "How do I hide this?"), (-1.9, "Hide this app.")])
check("a long shot never wins", text == "How do I hide this?", text)
text, model = hears([(-0.2, "Pull up A on cute.")], [(-0.4, "Pull up IonQ.")])
check("names are listened for a second time", text == "Pull up IonQ." and model.passes == ["plain", "hinted"], text)
text, model = hears([(-0.2, "What do you think of the memo?")])
check("messages for Claude come through as they are", text == "What do you think of the memo?", text)
text, _ = hears([(-0.9, "Hide the sap.")])
check("misheard, so go by the sound", text == "Hide the sap." and not ears.CLEARLY, (text, ears.CLEARLY))
commands.CLEARLY = ears.CLEARLY
check("and it means hide this app", commands.parse(text) == ("hide", None), commands.parse(text))
commands.CLEARLY = True
check("heard clearly, they're just words", commands.parse("Hide the sap.") is None)
text, model = hears([(-0.9, "Skatepad.")], fits={"Skatepad": -3.0, "Skip ad": -2.0})
check("the recording fits a command better than the guess", text == "skip ad" and model.passes == ["plain", "hinted", "fit"], (text, model.passes))
text, _ = hears([(-0.9, "Skatepad.")], fits={"Skatepad": -1.0, "Skip ad": -19.0})
check("the recording doesn't fit the command", text == "Skatepad." and ears.CLEARLY, (text, ears.CLEARLY))
text, _ = hears([(-0.4, "Mix tab.")], fits={"Mix tab": -4.0, "Next tab": -6.0, "Last tab": -6.5})
check("two commands fit about as well, so neither", text == "Mix tab.", text)
text, _ = hears([(-0.4, "Now hourly.")], fits={"Now hourly": -4.0, "Now make it the hourly": -1.0, "Make it the hourly": -3.0})
check("never one that does nothing on this page", text == "Now hourly.", text)
text, model = hears([(-0.1, "Next tab.")], fits={})
check("no second check for a clear command", model.passes == ["plain"], model.passes)
text, model = hears([(-0.4, "Close Spotify and all that then tell me about gamma exposure.")], fits={})
check("no second check for a long one", "fit" not in model.passes, model.passes)

# telling charts apart, going by the ones you use
ON_CHARTS = "https://www.tradingview.com/chart/?symbol=SPY"
controls.FRONT.update(page=ON_CHARTS)
MISSING[0] = -80.0
text, model = hears([(-0.4, "Make it in Q.")], fits={"Make it in Q": -8.0, "Make it NQ": -6.0})
check("the chart you probably meant", text == "Make it NQ" and commands.parse(text)[1].endswith("NQ1%21"), (text, model.passes))
text, _ = hears([(-0.4, "Now himself.")], fits={"Now himself": -8.0, "Now MCL": -9.0})
check("letters that sound like a word", text == "Now MCL", text)
text, _ = hears([(-0.4, "Switch it to IMC.")], fits={"Switch it to IMC": -8.0, "Switch it to AMC": -6.0})
check("one you've never used, spelled out", text == "Switch it to AMC", text)
text, _ = hears([(-0.4, "Let me see the end video.")], fits={"Let me see the end video": -9.0, "Let me see Nvidia": -8.0})
check("not a search for a video", text == "Let me see Nvidia", text)
text, _ = hears([(-0.4, "Show me the menu.")], fits={"Show me the menu": -3.0, "Show me Tesla": -30.0})
check("an ordinary sentence stays the way it is", text == "Show me the menu.", text)
# big companies that sound like something else: the recording has the last word
for front in ({"app": "com.apple.Safari", "page": "https://www.example.com/"}, {"app": "com.anthropic.claudefordesktop", "page": ""}):
    controls.FRONT.update(front)
    where = front["app"].split(".")[1]
    for heard, name, near, far in (("Pull up a chart of comments", "Cummins", -12.0, -70.0), ("Show me a chart of insulip", "Insulet", -14.0, -90.0), ("Pull up a chart of them and teabank", "M&T Bank", -18.0, -120.0)):
        better = heard.replace(heard.split(" of ")[1], name)
        text, _ = hears([(-0.4, heard + ".")], fits={heard: -8.0, better: near})
        check(f"{name}, heard as {heard!r} (in {where})", text.rstrip(".") == better, text)
        text, _ = hears([(-0.4, heard + ".")], fits={heard: -8.0, better: far})
        check(f"{heard!r} when the recording says so (in {where})", text == heard + ".", text)
    text, _ = hears([(-0.4, "Show me a chart of copper.")], fits={"Show me a chart of copper": -8.0, "Show me a chart of Cooper": -36.0})
    check(f"copper stays copper (in {where})", text == "Show me a chart of copper.", text)
    text, _ = hears([(-0.4, "Show me a chart of the data.")], fits={"Show me a chart of the data": -8.0, "Show me a chart of the Toyota": -9.0, "Show me a chart of Toyota": -9.0})
    check(f"the data isn't Toyota (in {where})", text == "Show me a chart of the data.", text)
text, _ = hears([(-0.4, "Every weekday at 9.15, pull up them in queue.")], fits={"Every weekday at 9:15, pull up them in queue": -9.0, "Every weekday at 9.15, pull up them in queue": -9.0, "Every weekday at 9:15, pull up MNQ": -8.0})
check("something for every day", (commands.parse(text) or ("",))[0] == "every" and commands.parse(text)[1][2].endswith("MNQ"), text)
text, _ = hears([(-0.4, "Pull up a 15-minute chart of them in queue.")], fits={"Pull up a 15-minute chart of them in queue": -9.0, "Pull up a 15-minute chart of MNQ": -8.0})
check("a time frame in the middle", text.rstrip(".") == "Pull up a 15-minute chart of MNQ", text)
controls.FRONT.update(app="com.apple.Safari", page=ON_CHARTS)
for heard, meant in {
    "Line parking near the arena.": "Find parking near the arena.", "You know Kyle about the website.": "Email Kyle about the website.", "You know Kyle is great": "You know Kyle is great", "Look for Tetons at the club": "Look for tee times at the club", "Hotels near the Tetons": "Hotels near the Tetons",
    "Which black school's assumptions break": "Which Black-Scholes assumptions break", "Pictures of black holes": "Pictures of black holes", "How do buffery hairs use options": "How do buffer ETFs use options", "What does the Howie test decide?": "What does the Howey test decide?", "Go to Wiki, PDF, and search for Shannon": "Go to Wikipedia, and search for Shannon",
    "Pull up four charts, E-ZnQ, crude and gold": "Pull up four charts, ES, NQ, crude and gold", "Pull up a 15-minute chart of a min queue": "Pull up a 15-minute chart of MNQ", "Look at table for four at a steakhouse": "Book a table for four at a steakhouse", "Look at the table for me": "Look at the table for me", "Was Nvidia worth it?": "Was Nvidia worth it?",
}.items():
    check(f"{heard} (put right)", commands.fix_words(heard) == meant, commands.fix_words(heard))
check("two it could be, so neither", not commands.fits_a_chart("nothing", -5, 0.4, 0.05) and commands.fits_a_chart("nothing", -5, 1.4, 0.05))
check("another chart it knows needs a lot more", not commands.fits_a_chart("another", -14, 9, 0.05) and commands.fits_a_chart("another", -4, 9, 0.05))
text, model = hears([(-0.1, "Now Nvidia.")], fits={})
check("one it's sure of needs no second look", text == "Now Nvidia." and "fit" not in model.passes, (text, model.passes))
text, model = hears([(-0.1, "Close this tab.")], fits={})
check("and neither does anything else it knows", text == "Close this tab." and "fit" not in model.passes, (text, model.passes))
controls.FRONT.update(page="https://www.example.com/")
text, model = hears([(-0.4, "Make it in Q.")], fits={"Make it in Q": -8.0, "Make it NQ": -6.0})
check("only with a chart in front", text == "Make it in Q.", text)
text, _ = hears([(-0.4, "Pull up a chart of himself.")], fits={"Pull up a chart of himself": -8.0, "Pull up a chart of MCL": -9.0})
check("or when you say chart", text == "Pull up a chart of MCL", text)
lessons.keep({"phrases": [], "heard": {}, "names": {"RGTI": [9, "2026-12-22", "Rigetti"], "NVDA": [1, "2026-12-22", "Nvidia"]}, "off": False})
check("the ones you use come first", list(lessons.favorites().items())[0] == ("RGTI", "Rigetti") and len(lessons.favorites()) == 14, lessons.favorites())
controls.FRONT.update(app="com.apple.Safari", page="https://www.cnbc.com/")
for heard, meant in {"How's Rogetty doing?": "How's Rigetti doing?", "What's the market cap of Ragetti?": "What's the market cap of Rigetti?", "When does Rugetty report?": "When does Rigetti report?"}.items():
    text, _ = hears([(-0.4, heard)], fits={heard.strip("?"): -8.0, meant.strip("?"): -9.0, meant: -9.0, heard: -8.0})
    check(f"a question about a chart you use: {heard}", text == meant, text)
text, _ = hears([(-0.4, "How's Rakishy doing?")], fits={"How's Rakishy doing": -1.0, "How's Rakishy doing?": -1.0, "How's Rigetti doing?": -90.0})
check("not when the recording doesn't fit it", text == "How's Rakishy doing?", text)
for heard in ("How's Amy doing?", "How's my mom doing?", "Where's my cat?", "How is Texas doing?", "How are my emails looking?", "What's the plan tonight?"):
    text, _ = hears([(-0.4, heard)], fits={heard: -8.0, "How's MES doing?": -8.0, "Where's MGC at?": -8.0, "How is Tesla doing?": -8.0, "how are MES looking?": -8.0})
    check(f"those are words, so they're what you said: {heard}", text == heard, text)
controls.FRONT.update(app="com.anthropic.claudefordesktop", page="")
text, _ = hears([(-0.4, "How's Rogetty doing?")], fits={"How's Rogetty doing?": -8.0, "How's Rigetti doing?": -8.0})
check("in Claude, a question is for Claude", text == "How's Rogetty doing?", text)
controls.FRONT.update(app="com.apple.Safari", page=ON_CHARTS)
lessons.keep({"phrases": [], "heard": {}, "names": {"RGTI": [9, "2026-12-22", "Rigetti"], "PJAN": [3, "2026-12-22", ""], "FMAR": [1, "2026-12-22", ""]}, "off": False})
check("a buffer fund you use counts too", lessons.favorites().get("PJAN") == "P-Jan" and "FMAR" not in lessons.favorites() and len(lessons.favorites()) == 15, lessons.favorites())
check("and so does looking up its cap", lessons.names_in(("url", "https://www.innovatoretfs.com/etf/?ticker=pjan")) == ["PJAN"] and lessons.names_in(("url", "https://www.ftportfolios.com/Retail/Etf/EtfSummary.aspx?Ticker=FJAN")) == ["FJAN"])
lessons.keep({"phrases": [], "heard": {}, "names": {"RGTI": [9, "2026-12-22", "Rigetti"], "NVDA": [1, "2026-12-22", "Nvidia"]}, "off": False})
controls.FRONT.update(page=ON_CHARTS)
model, goes = Model([(-0.1, "x")], fits={}), 0
while ears.get_names_ready(model, 100):
    goes += 1
check("getting ready, a bit at a time", goes == (len(set(phrase for phrase, _ in commands.chart_phrases()) | {way.format(name) for way in commands.TO_A_CHART for name in commands.SPELLED}) + 99) // 100 and not ears.get_names_ready(model), goes)
lessons.keep({"phrases": [], "heard": {}, "names": {"HOOD": [9, "2026-12-22", "Robinhood"]}, "off": False})
check("a new one you use gets ready too", ears.get_names_ready(model) and ears.get_names_ready(model) and not ears.get_names_ready(model))
lessons.keep({"phrases": [], "heard": {}, "names": {}, "off": False})
MISSING[0] = -20.0
commands.LAST.clear()
controls.FRONT.update(app="com.anthropic.claudefordesktop", page="")
text, model = hears([(-0.9, "Skatepad.")], fits={"Skatepad": -3.0, "Skip ad": -2.0})
check("and never while you're in Claude", text == "Skatepad." and "fit" not in model.passes, (text, model.passes))
controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/")
check("checking leaves nothing behind", not commands.OPENED and not commands.DID and not commands.LAST)
text, _ = hears([(-0.1, "Got it.")])
check("replies stay replies", text == "Got it." and commands.parse(text) is None)
hears([(-0.1, "Pull up a chart of Nvidia."), (-0.2, "Turn it up.")])
check("deciding changes nothing", not commands.OPENED and not commands.DID and not commands.LAST, (commands.OPENED, commands.DID, commands.LAST))
check("silence", hears([(-0.1, "Thank you.")], audio=np.zeros(32_000, "float32"))[0] == "")
check("a tap", hears([(-0.1, "Thank you.")], audio=speech[:1600])[0] == "")
text, model = hears([(-0.1, "x")], audio=np.tile(speech, 8))
check("up to half a minute", model.windows == [3000], model.windows)
text, model = hears([(-0.1, "x")], audio=np.tile(speech, 12))
check("longer than that", model.passes == ["long"] and text == "the long way round", model.passes)
text, model = hears([(-0.1, "over and " * 12)])
check("stuck repeating itself", text == "the long way round", text)

# both ears together: the quick one answers when it's sure, and otherwise they work it out
import quick  # noqa: E402

controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/")
ears.SPARE.clear()
SAYS = {"plain": quick.Heard("", 0.0), "names": None}


def both(first, least, whisper, second=None, hinted=(), fits=None, sure=commands.how_sure, on=Model):
    """The quick ear makes it `first`, and was `least` sure of the shakiest word. Whisper has its own guesses."""
    SAYS.update(plain=quick.Heard(first, least), names=second and quick.Heard(second, -0.3))
    quick.EAR = "here"
    MISSING[0] = -80.0
    text, model = hears(whisper, hinted, fits=fits if fits is not None else {}, sure=sure, on=on)
    quick.EAR = None
    return text, model


quick.hear = lambda audio, expecting=False: SAYS["names"] if expecting else SAYS["plain"]
text, model = both("Next tab.", -0.1, [(-0.1, "Next cab.")])
check("sure of a command: that's it, and Whisper isn't asked", text == "Next tab." and not model.passes and ears.TOOK["alone"], (text, model.passes))
text, model = both("Next tab.", -1.0, [(-0.1, "Next tab.")])
check("not sure, so both listen", text == "Next tab." and "plain" in model.passes and not ears.TOOK["alone"], (text, model.passes))
text, model = both("Search YouTube for golf gloves.", -0.1, [(-0.1, "x")])
check("very sure of every word in a search", text == "Search YouTube for golf gloves." and not model.passes, (text, model.passes))
text, model = both("Search YouTube for golf clubs.", -0.35, [(-0.1, "Search YouTube for golf gloves.")])
check("a word it isn't quite sure of, in a search", text == "Search YouTube for golf gloves.", (text, model.passes))
text, model = both("Play.", -0.6, [(-0.1, "Wait.")])
check("one word is all there is to go by, so it has to be surer", "plain" in model.passes, model.passes)
text, model = both("What's 2, 134 times 18?", -0.01, [(-0.1, "What's 234 times 18?")])
check("numbers that came out odd get a second listen", text == "What's 234 times 18?", text)
for first, least, theirs, why in (
    ("Play Zac Bryan.", -0.54, "Please act praying.", "Play Zach Bryan."), ("New note.", -0.62, "You know...", "New note."), ("What time is it?", -0.91, "With aim is it.", "What time is it?"), ("Play my like songs.", -0.78, "They might like songs.", "Play my liked songs."),
):
    text, _ = both(first, least, [(-0.28, theirs)])
    check(f"the quick one made sense of it and Whisper didn't: {first}", text.rstrip(".") == why.rstrip("."), text)
text, _ = both("Skip that at.", -0.9, [(-0.4, "Skip ad.")])
check("and the other way around", text == "Skip ad.", text)
text, _ = both("Hide this app.", -1.6, [(-0.2, "How did he snap?")])
check("not when it was mostly guessing", text == "How did he snap?", text)
text, _ = both("Pull up a chart of Cummins.", -0.75, [(-0.16, "Pull up a chart of comments.")])
check("a chart of something beats a chart of nothing she knows", text == "Pull up a chart of Cummins.", text)
text, _ = both("Put the following events in chronological order.", -0.16, [(-0.06, "for the following events in chronological order.")])
check("a message for Claude, heard two ways: the quick one when it's fairly sure", text == "Put the following events in chronological order.", text)
text, _ = both("What is my dentist appointment?", -0.57, [(-0.11, "When is my dentist appointment?")])
check("and Whisper when it isn't", text == "When is my dentist appointment?", text)
controls.FRONT.update(page=ON_CHARTS)
for symbol in ("CME_MINI:MNQ1!", "CME_MINI:MES1!", "NVDA"):
    for _ in range(9):
        lessons.count(("url", commands.chart_url(symbol, None)), f"pull up {symbol}") if hasattr(commands, "chart_url") else None
near, commands.near_charts = commands.near_charts, lambda texts, choice: ("nothing", [(0.1, "Look for tee times at wild MES", "CME_MINI:MES1!", 1.0)])
text, _ = both("Look for tee times at Wild Dunes.", -0.35, [(-0.21, "Look for tee times at Wild Dunes.")], fits={"Look for tee times at wild MES": -0.1, "Look for tee times at Wild Dunes": -2.0})
check("they agree on what you said, so it isn't turned into one of your charts", text == "Look for tee times at Wild Dunes.", text)
commands.near_charts = near
controls.FRONT.update(page="https://www.example.com/")
near, commands.near_sites = commands.near_sites, lambda texts, choice: [(0.15, "Open overleaf", "https://www.overleaf.com"), (0.15, "Open over leaf", "https://www.overleaf.com"), (0.3, "Open old navy", "https://oldnavy.gap.com")] if "eave" in choice.lower() else []
text, _ = both("Open overt leave.", -0.9, [(-0.5, "Open oval leave.")], fits={"Open overleaf": -0.1, "Open over leaf": -0.2, "Open old navy": -20.0})
check("a site it misheard: the one the recording fits", text == "Open overleaf", text)
text, _ = both("Open overt leave.", -0.9, [(-0.5, "Open oval leave.")], fits={"Open overleaf": -60.0, "Open over leaf": -60.0, "Open old navy": -80.0, "Open overt leave": -0.5, "Open oval leave": -0.5})
check("and not when none of them fits", text not in ("Open overleaf", "Open over leaf", "Open old navy"), text)
text, _ = both("Open overt leave.", -0.4, [(-0.2, "Open overt leave.")], fits={"Open overleaf": -0.1, "Open overt leave": -0.3})
check("or when both ears heard the same words", text == "Open overt leave.", text)
commands.near_sites = lambda texts, choice: [(0.0, "Pull up sofi", "https://www.sofi.com")]
text, _ = both("Pull up Sophie.", -0.4, [(-0.2, "Pull up Sophie.")], fits={"Pull up sofi": -0.1, "Pull up Sophie": -0.3})
check("both heard a chart she knows by that sound, so it stays a chart", commands.opens_a_chart(commands.would_do(text)), text)
commands.near_sites = near
# a name it misheard: "look up Garrit Kworks memos"
import names

near, names.near = names.near, lambda texts, choice, unsure=False: [(0.1, "Look up Garrett Clark memos", "Garrett Clark", 0), (0.25, "Look up Barrett Park memos", "Barrett Park", 0)] if "garrit kwork" in choice.lower() else []
usual_alone, ears.by_itself = ears.by_itself, lambda model, words, texts: [0.0] * len(texts)
fits = {"Look up Garrit Kworks memos": -10.0, "Look up Garrit Kwork's memos": -11.0, "Look up Garrett Clark memos": -9.0, "Look up Barrett Park memos": -30.0}
text, _ = both("Look up Garrit Kwork's memos.", -0.9, [(-0.5, "Look up Garrit Kworks memos.")], fits=fits)
check("a name it misheard: the one the recording fits", text == "Look up Garrett Clark memos", text)
text, _ = both("Look up Garrit Kwork's memos.", -0.9, [(-0.5, "Look up Garrit Kworks memos.")], fits={**fits, "Look up Garrett Clark memos": -40.0})
check("not when the recording doesn't fit it", "Kwork" in text, text)
text, _ = both("Look up Garrit Kwork's memos.", -0.9, [(-0.5, "Look up Garrit Kworks memos.")], fits={**fits, "Look up Barrett Park memos": -9.5})
check("nor when two fit about as well", "Kwork" in text, text)
names.near = lambda texts, choice, unsure=False: [(0.0, "Look up Garrett Clark memos", "Garrett Clark", 0)] if "garrit kwork" in choice.lower() else []
text, _ = both("Look up Garrett Clark memos.", -0.9, [(-0.5, "Look up Garrit Kworks memos.")], fits={"Look up Garrit Kworks memos": -9.0, "Look up Garrett Clark memos": -10.0})
check("the other ear had it just right", text.strip(".") == "Look up Garrett Clark memos", text)
names.near = lambda texts, choice, unsure=False: [(0.07, "Tell me about hummus", "hummus", 0)] if "mas" in choice.lower() or "mus" in choice.lower() else []
text, _ = both("Tell me about Hammus.", -0.3, [(-0.18, "Tell me about Hamas.")], fits={"Tell me about Hamas": -9.0, "Tell me about Hammus": -8.0, "Tell me about hummus": -10.0})
check("the name stays, and the quick ear's spelling doesn't take it back", text == "Tell me about hummus", text)
names.near = lambda texts, choice, unsure=False: 1 / 0
check("a command isn't somebody's name", not commands.names_something("Play my liked songs") and not commands.names_something("Turn it up") and commands.names_something("Look up Garrit Kworks memos") and commands.names_something("They killed Tony"))
controls.FRONT.update(app="com.anthropic.claudefordesktop", page="")
check("and what you tell Claude isn't either", not commands.names_something("They killed Tony") and commands.names_something("Search YouTube for Ray Daligo"))
controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/")
text, _ = both("Scroll down.", -0.1, [(-0.1, "Scroll down.")])
check("nothing to look for when it's plain what you want", text == "Scroll down.", text)
names.near, ears.by_itself = near, usual_alone
SAYS.update(plain=quick.Heard("", 0.0), names=None)
quick.EAR = "here"
text, model = hears([(-0.1, "Scroll down.")])
check("the quick one heard nothing, so Whisper does it alone", text == "Scroll down.", text)
quick.EAR = None

# on the graphics chip, the quick one goes first by itself: at the same time, they slow each other down
class Chip(Model):
    """Notes when it was asked, like the one on the graphics chip."""

    def __init__(self, *guesses):
        super().__init__(*guesses)
        self.asked = []

    def encode(self, sound):
        self.asked.append(time.time() - BEGAN[0])
        return super().encode(sound)


BEGAN, HINTED, TAKES = [0.0], [], [0.05]
usual_chip, ears.on_the_chip = ears.on_the_chip, lambda model: isinstance(model, Chip)
quick.hear = lambda audio, expecting=False: (HINTED.append(1), SAYS["names"])[1] if expecting else (time.sleep(TAKES[0]), SAYS["plain"])[1]


def on_chip(first, least, whisper, takes, second=None, fits=None):
    SAYS.update(plain=quick.Heard(first, least), names=second and quick.Heard(second, -0.3))
    TAKES[0], quick.EAR, model = takes, "here", Chip(whisper, whisper, fits)
    HINTED.clear()
    BEGAN[0] = time.time()
    text = ears.hear(model, speech, commands.how_sure)
    quick.EAR = None
    return text, model


check("something longer gets longer", 0.4 < ears.patience(speech[:16_000]) < 0.5 and 0.95 < ears.patience(np.zeros(5 * 16_000)) < 1.15, ears.patience(speech))
text, model = on_chip("Next tab.", -0.1, [(-0.1, "Next cab.")], 0.05)
time.sleep(ears.patience(speech) + 0.1)
check("it's done and it's sure, so the careful one never starts", text == "Next tab." and not model.asked and not HINTED, (text, model.asked))
text, model = on_chip("Next tab.", -1.2, [(-0.1, "Next tab.")], 0.05)
check("it's done and it isn't sure, so the careful one starts right then", text == "Next tab." and len(model.asked) == 1 and 0.04 < model.asked[0] < 0.3, (text, model.asked))
check("that settled it, so nobody listens for names", not HINTED and model.passes == ["plain"], (HINTED, model.passes))
text, model = on_chip("Next tab.", -0.1, [(-0.1, "Next cab.")], ears.patience(speech) + 0.4)
check("it's taking long, so the careful one starts in the meantime", text == "Next tab." and len(model.asked) == 1 and ears.patience(speech) - 0.02 < model.asked[0] < ears.patience(speech) + 0.3, (text, model.asked))
with_scripts = ears.scripts.settings
ears.scripts.settings = lambda: {"quick_together": True}
text, model = on_chip("Next tab.", -0.1, [(-0.1, "Next cab.")], 0.2)
check("on a Mac where they don't slow each other down, they start together", text == "Next tab." and len(model.asked) == 1 and model.asked[0] < 0.15, (text, model.asked))
ears.scripts.settings = with_scripts
text, model = on_chip("Oh pen goats.", -1.4, [(-0.4, "Hope in boats.")], 0.05, second="Open Notes.", fits={"Open Notes": -0.2, "Hope in boats": -1.0, "Oh pen goats": -1.5})
check("neither made sense of it, so the quick one listens again for names", text == "Open Notes." and len(HINTED) == 1 and "hinted" in model.passes, (text, HINTED, model.passes))
ears.on_the_chip = usual_chip
quick.hear = lambda audio, expecting=False: SAYS["names"] if expecting else SAYS["plain"]

# getting to work while you're still holding the key
second, hush = speech[:16_000], np.zeros(16_000, "float32")
check("how long it's been quiet", 0.45 < ears.quiet_for(np.concatenate([second, hush[:8000]])) < 0.55 and ears.quiet_for(second) < 0.05, ears.quiet_for(np.concatenate([second, hush[:8000]])))
check("nothing said yet", ears.quiet_for(hush) is None and ears.quiet_for(hush[:0]) is None and ears.quiet_for(np.concatenate([second, hush, hush, hush])) == 1.6)


def holding(model, *parts, shown=None, finish_early=False):
    """Holds the key while the recording grows, one part at a time. Returns what the head start was worth at the end."""
    recording = [np.zeros(0, "float32")]
    ahead = ears.HeadStart(model, lambda: recording[0], None if shown is None else shown.append)
    for part in parts:
        recording[0] = np.concatenate([recording[0], part])
        time.sleep(0.02 if finish_early else 0.2)
    return ahead.finish(recording[0]), recording[0], ahead


model, shown = Model([(-0.1, "Scroll down."), (-0.4, "Scroll town.")]), []
begun, audio, _ = holding(model, second, hush[:3200], shown=shown)
check("a pause is enough to start on it", begun is not None and model.passes == ["plain", "hinted"] and shown == ["Scroll down."], (begun, model.passes, shown))
check("and then it only has to choose", ears.hear(model, audio, commands.how_sure, begun) == "Scroll down." and model.passes == ["plain", "hinted"] and ears.TOOK["early"], (model.passes, ears.TOOK))
_, audio, ahead = holding(Model([(-0.1, "Scroll down.")]), second, hush[:3200])
check("it can say what it has so far", ahead.knows(16_000) == "Scroll down.", ahead.knows(16_000))
check("and not when you've gone on since", ahead.knows(30_000) == "", ahead.knows(30_000))
_, audio, ahead = holding(Model([(-0.1, "Scroll down.")]), second)
check("or haven't paused yet", ahead.knows(16_000) == "", ahead.knows(16_000))
model = Model([(-0.2, "Pull up A on cute.")], [(-0.4, "Pull up IonQ.")])
begun, audio, _ = holding(model, second, hush[:3200])
check("the names are ready too", ears.hear(model, audio, commands.how_sure, begun) == "Pull up IonQ." and model.passes == ["plain", "hinted"], model.passes)
model = Model([(-0.1, "Scroll down.")])
begun, audio, _ = holding(model, second)
check("still talking, so nothing to start on", begun is None and not model.passes, model.passes)
check("and it's heard the usual way", ears.hear(model, audio, commands.how_sure, begun) == "Scroll down." and model.passes == ["plain"] and not ears.TOOK["early"], model.passes)
model = Model([(-0.1, "Scroll down.")])
begun, audio, _ = holding(model, second, hush[:3200], second)
check("you went on talking, so it starts over", begun is None and model.passes == ["plain", "hinted"] and ears.hear(model, audio, commands.how_sure, begun) == "Scroll down.", model.passes)
model = Model([(-0.1, "Scroll down.")])
begun, audio, _ = holding(model, second, hush[:3200], second, hush[:3200])
check("then paused again, so it has all of it", begun is not None and begun.length == 38_400 and model.passes == ["plain", "hinted"] * 2, (begun and begun.length, model.passes))
slow = Model([(-0.1, "Scroll down.")])
slow.encode = lambda sound: time.sleep(0.3) or Model.encode(slow, sound)
recording = np.concatenate([second, hush[:3200]])
ahead = ears.HeadStart(slow, lambda: recording)
time.sleep(0.15)
begun = ahead.finish(recording)
check("let go halfway through, so it waits for that", begun is not None and slow.windows == [1500], slow.windows)
check("a pause with the key still down isn't the end", ears.HeadStart(Model([(-0.1, "x")]), lambda: hush[:1000]).finish(hush[:1000]) is None)
broken = Model([(-0.1, "Scroll down.")])
broken.encode = lambda sound: 1 / 0
begun, audio, _ = holding(broken, second, hush[:3200])
check("a head start that goes wrong is forgotten", begun is None)
broken.encode = lambda sound: Model.encode(broken, sound)
check("and the usual way still works", ears.hear(broken, audio, commands.how_sure, begun) == "Scroll down.")

# the first phrase after a break
model, WAKING = Model([(-0.1, "Scroll down.")]), 50257
ears.USED[0] = time.time() - 3600
begun, audio, _ = holding(model, second, hush[:3200])
check("the model is woken up as soon as the key goes down", model.passes == [WAKING, "plain", "hinted"] and model.windows == [100, 1500], (model.passes, model.windows))
check("and what you said is heard the same", ears.hear(model, audio, commands.how_sure, begun) == "Scroll down." and ears.TOOK["early"])
model.passes.clear()
holding(model, second, hush[:3200])
check("the next one finds it awake", model.passes == ["plain", "hinted"], model.passes)
model.passes.clear()
ears.USED[0] = time.time() - 3600
begun, audio, _ = holding(model, second)
check("woken even when you never pause", model.passes == [WAKING] and begun is None and ears.hear(model, audio, commands.how_sure, begun) == "Scroll down.", model.passes)
tired = Model([(-0.1, "Scroll down.")])
tired.encode = lambda sound: 1 / 0 if sound.shape[1] == 100 else Model.encode(tired, sound)
ears.USED[0] = time.time() - 3600
begun, audio, _ = holding(tired, second, hush[:3200])
check("if it can't be woken, it's only slow once", begun is not None and tired.passes == ["plain", "hinted"], tired.passes)
other = Model([(-0.1, "Scroll down.")])
ears.SPARE.append(other)
model.passes.clear()
ears.wake(model)
check("the one that's in use is the one to wake", other.passes == [WAKING] and not model.passes, (other.passes, model.passes))
ears.SPARE.clear()
ORDER, usual_quick = [], quick.hear
quick.EAR, quick.hear = "here", lambda audio, expecting=False: (ORDER.append("quick starts"), time.sleep(0.05), ORDER.append("quick is done"))[2]
model = Model([(-0.1, "Scroll down.")])
model.encode = lambda sound: ORDER.append("careful") or Model.encode(model, sound)
ears.wake(model)
check("the quick one is woken first, and then the careful one, because at once they slow each other down", ORDER == ["quick starts", "quick is done", "careful"], ORDER)
ORDER.clear()
ears.wake(model, needed=lambda: False)
check("you've let go already, so the careful one stays asleep and out of the way", ORDER == ["quick starts", "quick is done"], ORDER)
quick.EAR, quick.hear = None, usual_quick
ears.SPARE.clear()

# on the graphics chip
text, model = hears([(-0.1, "Scroll down.")], on=OnTheChip)
check("a clear command on the chip", text == "Scroll down." and model.passes == ["plain"], (text, model.passes))
text, model = hears([(-0.9, "Skatepad.")], fits={"Skatepad": -3.0, "Skip ad": -2.0}, on=OnTheChip)
check("the recording fits a command better, on the chip", text == "skip ad" and model.passes == ["plain", "hinted", "fit"], (text, model.passes))
text, model = hears([(-0.1, "A long story.")], audio=np.tile(speech, 12), on=OnTheChip)
check("a long recording on the chip", text == "A long story." and model.windows == [3000], (text, model.windows))
text, model = hears([(-0.1, "over and " * 12), (-0.4, "It's over and done.")], on=OnTheChip)
check("stuck, so take the next guess", text == "It's over and done.", text)
text, model = hears([(-0.1, "over and " * 12)], on=OnTheChip)
check("stuck, so say it once", text.strip() == "over and", text)
sys.modules["chip"] = types.ModuleType("chip")
sys.modules["chip"].load = lambda name: ("on the chip", name)
check("the chip comes first", ears.load("small.en", 4) == ("on the chip", "small.en") and ears.ON == "the graphics chip", ears.ON)
sys.modules["chip"].load = lambda name: 1 / 0
ears.SETUP = Path(tempfile.mkdtemp()) / "my_speed.json"
check("otherwise the processor", ears.load("small.en", 4) == ("on the processor", "small.en", {"device": "cpu", "compute_type": "int8", "cpu_threads": 4}) and ears.ON == "the processor", ears.ON)
ears.SETUP.write_text('{"kind": "float32", "cores": 2}')
check("the way that was quickest here", ears.load("small.en", 4)[2]["compute_type"] == "float32" and ears.setup(4) == ("cpu", "float32", 2), ears.setup(4))
ears.SETUP.write_text("[oops")
check("a broken file is ignored", ears.setup(4) == ("cpu", "int8", 4), ears.setup(4))

# the graphics chip, through the speech library itself
ears.SETUP.write_text('{"device": "mps", "kind": "float16", "cores": 4, "scripts": "direct"}')
check("it was quicker here, so start there", ears.load("small.en", 4)[2] == {"device": "mps", "compute_type": "float16", "cpu_threads": 4} and ears.ON == "the graphics chip", ears.ON)


def library(speeds, says="", broken=()):
    """A speech library where each way of running the model takes so many seconds. says: what the graphics chip hears instead."""
    class Whisper(Model):
        def __init__(self, name, device, compute_type, cpu_threads):
            if device in broken:
                raise ValueError(f"unsupported device {device}")
            super().__init__([(-0.1, "")])
            self.model.device, self.took = device, speeds.get((device, compute_type, cpu_threads), 0.3)
            TRIED.append((device, compute_type, cpu_threads))

        def encode(self, sound):
            time.sleep(self.took)
            self.plain = self.hinted = [(-0.1, says if says and self.model.device == "mps" else NOW[0])]
            return super().encode(sound)

    TRIED.clear()
    sys.modules["faster_whisper"].WhisperModel = Whisper


TRIED, NOW = [], ["Scroll down."]
spoken = [("Scroll down.", speech), ("Scroll down.", speech)]
ears.SETUP.write_text('{"kind": "int8", "cores": 4, "scripts": "direct"}')
library({("mps", "float16", 4): 0.02, ("cpu", "int8", 4): 0.06})
found = ears.quickest("small.en", spoken, 4)
check("the chip is quicker, so use it next time", ears.kept() == {"device": "mps", "kind": "float16", "cores": 4, "scripts": "direct"} and 0.01 < found["the graphics chip"] < found["int8 on 4 cores"] and TRIED == [("cpu", "int8", 4), ("mps", "float16", 4)], (found, ears.kept(), TRIED))
ears.SETUP.write_text('{"kind": "int8", "cores": 4}')
library({("mps", "float16", 4): 0.02, ("cpu", "int8", 4): 0.06}, says="Pull up a chart of Nvidia.")
found = ears.quickest("small.en", spoken, 4)
check("it's quicker but hears the wrong thing", ears.setup(4) == ("cpu", "int8", 4) and "it heard" in found["the graphics chip"], found)
library({("mps", "float16", 4): 0.29, ("cpu", "int8", 4): 0.3})  # long enough that a busy computer doesn't change who wins
ears.quickest("small.en", spoken, 4)
check("hardly quicker, so stay", ears.setup(4) == ("cpu", "int8", 4), ears.kept())
library({("cpu", "int8", 4): 0.02}, broken=("mps",))
found = ears.quickest("small.en", spoken, 4)
check("this Mac can't do it", ears.setup(4) == ("cpu", "int8", 4) and found["the graphics chip"].startswith("no, unsupported"), found)
ears.SETUP.unlink()
library({("cpu", "int8", 4): 0.06, ("cpu", "float32", 4): 0.02, ("cpu", "float32", 2): 0.05, ("cpu", "int8", 8): 0.05, ("mps", "float16", 4): 0.05})
ears.quickest("small.en", spoken, 4)
check("the first time, every way is tried", ears.setup(4) == ("cpu", "float32", 4) and len(TRIED) == 5, (ears.kept(), TRIED))
NOW[0] = "I want to redo the first page so it's shorter."
library({("mps", "float16", 4): 0.05, ("cpu", "float32", 4): 0.4}, says="I want to redo the first page, so it's shorter")
timed = ears.quickest("small.en", [("I want to redo the first page so it's shorter.", speech)], 4)
check("a comma doesn't matter in something for Claude", ears.setup(4) == ("mps", "float16", 4), (ears.kept(), timed))
library({}, broken=("mps",))
model = ears.load("small.en", 4)
check("it won't start anymore, so it's the processor from now on", model.model.device == "cpu" and ears.ON.startswith("the processor (the graphics chip didn't start") and ears.setup(4) == ("cpu", "int8", 4), (ears.ON, ears.kept()))
library({("mps", "float16", 4): 0.0})
NOW[0] = "Next tab."
ears.keep(device="mps", kind="float16")
model = ears.load("small.en", 4)
check("listening on the chip", ears.hear(model, speech, commands.how_sure) == "Next tab." and ears.on_the_chip(model) and not ears.SPARE)
model.encode = lambda sound: 1 / 0
check("the chip gives up halfway, so the processor takes over", ears.hear(model, speech, commands.how_sure) == "Next tab." and ears.ON.startswith("the processor (the graphics chip stopped") and ears.SPARE[0].model.device == "cpu", ears.ON)
ears.SPARE.clear()
ears.warm_up(ears.load("small.en", 4))
ears.SETUP.unlink()
broken = OnTheChip([(-0.1, "x")])
broken.encode = lambda sound: 1 / 0
usual, ears.on_the_processor = ears.on_the_processor, lambda *_: Model([(-0.1, "Next tab.")])
sys.modules["chip"].load = lambda name: broken
check("the chip stops working, so the processor takes over", ears.hear(ears.load("small.en", 4), speech, commands.how_sure) == "Next tab." and ears.ON.startswith("the processor (the graphics chip stopped"), ears.ON)
ears.on_the_processor = lambda *_: 1 / 0
check("and stays in charge", ears.hear(broken, speech, commands.how_sure) == "Next tab." and len(ears.SPARE) == 1)
model = OnTheChip([(-0.1, "Skip ad.")])
check("a head start made on the chip isn't used on the processor", ears.hear(model, speech, commands.how_sure, ears.Begun(model, speech)) == "Next tab.")
ears.on_the_processor = usual
ears.SPARE.clear()
# everything the last phrase could have been, for when she got it wrong
ears.HEARD.clear()
text, _ = hears([(-0.3, "Hide the sap."), (-0.5, "Hide this app."), (-0.9, "Hide the sack.")])
others = [words for _, words in ears.what_else(text)]
check("the other guesses are kept, likeliest first", others[0] == "Hide the sap." and "Hide this app." in others and "Hide the sack." in others, others)
hears([(-0.1, "No.")])
check("and they're still there after you say no", [words for _, words in ears.what_else(text)] == others, ears.what_else(text))
check("nothing for something she never heard", ears.what_else("Open the pod bay doors") == [], ears.what_else("Open the pod bay doors"))
for number in range(6):
    hears([(-0.1, f"Scroll down {number}.")])
check("and only the last few are kept", len(ears.HEARD) <= 4 and ears.what_else(text) == [], len(ears.HEARD))
quick.EAR, usual_hear = "here", quick.hear
quick.hear = lambda audio, expecting=False: quick.Heard("Next tab.", -0.01)
text, model = hears([(-0.2, "Next tab."), (-0.6, "Mix tab.")])
check("the quick ear alone", text == "Next tab." and not model.passes, (text, model.passes))
others = [words for _, words in ears.what_else(text)]
check("asked what else it could have been, the careful one has a listen too", "plain" in model.passes and "Mix tab." in others and others[0] == "Next tab.", (others, model.passes))
passes = len(model.passes)
model.fits.update({"Next tab": -3.0, "Next cab": -9.0, "New tab": -5.0}) if model.fits is not None else None
check("but only once", ears.what_else(text) and len(model.passes) == passes, model.passes)
quick.EAR, quick.hear = None, usual_hear
text, model = hears([(-0.3, "Open nerd bullet.")], fits={"Open nerd bullet": -4.0, "Open nerdwallet": -5.0, "Open netflix": -15.0})
usual_alone, ears.by_itself = ears.by_itself, lambda model, words, texts: [0.0] * len(texts)
got = ears.how_well(text, ["Open nerdwallet", "Open netflix", "Open nerd bullet"])
check("how well other names fit what you said", len(got) == 3 and got[2] > got[0] > got[1], got)
check("nothing to go by for something she never heard", ears.how_well("Open the pod bay doors", ["Open nerdwallet"]) == [], ears.how_well("Open the pod bay doors", ["Open nerdwallet"]))
ears.by_itself = usual_alone
ears.HEARD.clear()

model = Model([(-0.1, "x")])
del Model.get_prompt
check("another version of the speech library", ears.hear(model, speech, commands.how_sure) == "the long way round", model.passes)
# reading in a new version of the file while it's running
import importlib  # noqa: E402

ears.IN_USE[:], ears.SPARE[:], ears.ON = ["the model"], ["the spare"], "the graphics chip"
importlib.reload(ears)
check("a new version of the file still knows which model is running, and on what", (ears.IN_USE, ears.SPARE, ears.ON) == (["the model"], ["the spare"], "the graphics chip"), (ears.IN_USE, ears.SPARE, ears.ON))
ears.IN_USE.clear(), ears.SPARE.clear()
ears.ON = "the processor"

# the rules are worked out before you say anything, so the first thing you say isn't the slow one
CODE = """import re, commands, controls
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
controls.FRONT.update(app="com.apple.Safari", page="https://www.cnbc.com/")
commands.practice(); before = len(re._cache)
did = [len(kept) for kept in (commands.DID, commands.OPENED, commands.LAST)]
for text in ("Pull up a five minute chart of Nvidia", "Search YouTube for golf tips and play the first one", "Turn it down a little", "Next tab", "Remind me at 5 to call Sam", "Open Notes"):
    commands.sort_of(commands.fix_words(text))
print(before, len(re._cache), did)"""
done = subprocess.run([sys.executable, "-c", CODE], capture_output=True, text=True, cwd=Path(__file__).resolve().parent)
before, after = [int(number) for number in re.findall(r"\d+", done.stdout)[:2]] or [0, 1]
check("the rules are ready before the first thing you say", before > 1500 and after - before < before * 0.12, (done.stdout, done.stderr[-300:]))
check("getting them ready does nothing", "[0, 0, 0]" in done.stdout, done.stdout)

print(f"{checked} listening checks, {wrong} wrong")
sys.exit(bool(wrong))
