"""Checks how Shannon chooses between the speech model's guesses. Run: python3 test_ears.py

It uses a pretend speech model, so it needs no microphone and downloads nothing.
"""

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
check("the chip is quicker, so use it next time", ears.kept() == {"device": "mps", "kind": "float16", "cores": 4, "scripts": "direct"} and 0.01 < found["the graphics chip"] < 0.05 and TRIED == [("cpu", "int8", 4), ("mps", "float16", 4)], (found, ears.kept(), TRIED))
ears.SETUP.write_text('{"kind": "int8", "cores": 4}')
library({("mps", "float16", 4): 0.02, ("cpu", "int8", 4): 0.06}, says="Pull up a chart of Nvidia.")
found = ears.quickest("small.en", spoken, 4)
check("it's quicker but hears the wrong thing", ears.setup(4) == ("cpu", "int8", 4) and "it heard" in found["the graphics chip"], found)
library({("mps", "float16", 4): 0.058, ("cpu", "int8", 4): 0.06})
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
ears.quickest("small.en", [("I want to redo the first page so it's shorter.", speech)], 4)
check("a comma doesn't matter in something for Claude", ears.setup(4) == ("mps", "float16", 4), ears.kept())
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
model = Model([(-0.1, "x")])
del Model.get_prompt
check("another version of the speech library", ears.hear(model, speech, commands.how_sure) == "the long way round", model.passes)
print(f"{checked} listening checks, {wrong} wrong")
sys.exit(bool(wrong))
