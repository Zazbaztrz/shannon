"""Checks the quick ear: getting it safely, how sure it says it was, and that it's only used once it has shown it's quicker and right. Run: python3 test_quick.py

It uses a pretend ear and a pretend download, so it needs neither.
"""

import hashlib
import io
import re
import sys
import tarfile
import tempfile
import types
from pathlib import Path

import numpy as np

import quick

checked = wrong = 0


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


told = []  # which names it was given, for each recording


class Stream:
    def accept_waveform(self, rate, audio):
        self.rate, self.size = rate, len(audio)


class Ear:
    says = ("Next tab.", [-0.1, -0.4, -3.0], [" Next", " tab", "."])
    how = None

    @classmethod
    def from_transducer(cls, **how):
        cls.how = how
        return cls()

    def create_stream(self, hotwords=None):
        told.append(hotwords)
        return Stream()

    def decode_stream(self, stream):
        if self.says is None:
            raise RuntimeError("out of memory")
        text, sure, pieces = self.says
        stream.result = types.SimpleNamespace(text=text, ys_log_probs=sure, tokens=pieces)


sys.modules["sherpa_onnx"] = types.SimpleNamespace(OfflineRecognizer=Ear)
sound = np.zeros(16_000, "float32")

# listening
quick.EAR = None
check("nothing without it", quick.hear(sound) is None)
quick.EAR = Ear()
check("the words, and how sure it was of the shakiest one", quick.hear(sound) == ("Next tab.", -0.4), quick.hear(sound))
Ear.says = ("", [], [])
check("silence", quick.hear(sound) == ("", 0.0), quick.hear(sound))
check("no sound at all", quick.hear(sound[:0]) is None)
Ear.says = None
check("if it trips, the careful one does it alone", quick.hear(sound) is None)
Ear.says = ("Next tab.", [-0.1, -0.4, -3.0], [" Next", " tab", "."])

# the names to expect
quick.expect(["MNQ", "Katie", "MNQ", "S&P 500", "Chick-fil-A", "A", "caf\u00e9", "Pebble  Beach", "x" * 50])
check("the ones it can spell, once each", quick.NAMES[0] == "MNQ/Katie/Chick-fil-A/Pebble Beach", quick.NAMES[0])
told.clear()
quick.hear(sound), quick.hear(sound, expecting=True)
check("only told about them when asked", told == [None, "MNQ/Katie/Chick-fil-A/Pebble Beach"], told)

# getting it
usual = quick.FOLDER, quick.PARTS, quick.PRINT, quick.urllib.request.urlopen


def a_download(files):
    packed = io.BytesIO()
    with tarfile.open(fileobj=packed, mode="w:bz2") as all_of_it:
        for name, inside in files.items():
            one = tarfile.TarInfo(name)
            one.size = len(inside)
            all_of_it.addfile(one, io.BytesIO(inside))
    return packed.getvalue()


class Page(io.BytesIO):
    headers = {}


with tempfile.TemporaryDirectory() as folder:
    quick.FOLDER = Path(folder) / "my_ears"
    quick.PARTS = {"encoder.int8.onnx": 5, "tokens.txt": 3}
    real = a_download({"model/encoder.int8.onnx": b"12345", "model/tokens.txt": b"abc", "model/run_me.sh": b"echo hi", "../../outside.txt": b"no"})
    quick.PRINT = hashlib.sha256(real).hexdigest()
    quick.urllib.request.urlopen = lambda address, timeout=0: Page(real)
    check("it isn't there yet", not quick.here() and not quick.load())
    shares = []
    quick.fetch(shares.append)
    check("then it is", quick.here(), [file.name for file in quick.FOLDER.iterdir()])
    check("only what it needs was unpacked, and nowhere else", sorted(file.name for file in Path(folder).rglob("*") if file.is_file()) == ["encoder.int8.onnx", "tokens.txt"], [str(file) for file in Path(folder).rglob("*")])
    check("it says how far along it is", shares and shares[-1] <= 1, shares[-3:])
    check("and it loads", quick.load(8) and Ear.how["num_threads"] == 4 and Ear.how["decoding_method"] == "modified_beam_search", Ear.how)
    (quick.FOLDER / "tokens.txt").write_bytes(b"ab")
    check("half a file isn't enough", not quick.here())
    for file in quick.FOLDER.iterdir():
        file.unlink()
    quick.urllib.request.urlopen = lambda address, timeout=0: Page(a_download({"model/encoder.int8.onnx": b"99999", "model/tokens.txt": b"abc"}))
    try:
        quick.fetch()
        trouble = ""
    except ValueError as reason:
        trouble = str(reason)
    check("anything else that comes down is thrown away", "isn't the file" in trouble and not list(quick.FOLDER.iterdir()), (trouble, list(quick.FOLDER.iterdir())))
quick.FOLDER, quick.PARTS, quick.PRINT, quick.urllib.request.urlopen = usual

# is it worth using here?
quick.EAR = Ear()
spoken = [("Next tab", sound)] * 8


def alike(a, b):
    return a.lower().strip(" .") == b.lower().strip(" .")


check("quicker and right", quick.compare(spoken, [1.0] * 8, alike)[0])
check("not when the careful one is as quick", not quick.compare(spoken, [0.0] * 8, alike)[0])
check("not when it gets them wrong", not quick.compare([("Previous tab", sound)] * 8, [1.0] * 8, alike)[0])
check("not without trying", not quick.compare([], [], alike)[0])

import checkup  # noqa: E402
import scripts  # noqa: E402
import voice  # noqa: E402

kept = {}
quick.here, quick.load, voice.tell, voice.note_miss = lambda: True, lambda cores: setattr(quick, "EAR", Ear()) or True, lambda *words: None, lambda *words: None
scripts.settings, scripts.remember = lambda: dict(kept), lambda **new: kept.update(new)
checkup.clips = lambda *which: spoken[:4]
took = {"careful": 0.05}
voice.ears.hear = lambda model, audio, how_sure: voice.time.sleep(took["careful"]) or "Next tab."
check("it shows what it can do first", voice.try_quick() and kept["quick"] == "yes" and quick.EAR is not None and kept["quick_took"] < kept["careful_took"], kept)
check("after that it's just used", voice.try_quick() and quick.EAR is not None)
kept.clear()
Ear.says = ("Something else.", [-0.1], [" Something"])
check("wrong, so it isn't used", not voice.try_quick() and kept["quick"] == "no" and quick.EAR is None, kept)
check("and it isn't tried every time", not voice.try_quick() and quick.EAR is None)
Ear.says = ("Next tab.", [-0.1, -0.4], [" Next", " tab"])
check("unless you ask", voice.try_quick(again=True) and kept["quick"] == "yes", kept)

# what the self-check says about it
checkup.TIMES = Path(tempfile.mkdtemp()) / "times.txt"
checkup.TIMES.write_text("\n".join(f"2026-12-29 11:0{i}  {checkup.THIS}  mic 0.10  held 1.50  heard 0.30 early  did 0.10  tab  (waited 0.02, quick 0.24, alone {'1.00' if i % 3 else '0.00'})" for i in range(6)), encoding="utf-8")
fine, words = checkup.quick_ear([("Next tab", sound), ("Previous tab", sound)])
check("how quick, how many right, and how often it's enough", fine is False and "1 of 2 right" in words and "4 of the last 6" in words, (fine, words))
fine, words = checkup.quick_ear([("Next tab", sound)] * 4)
check("all right", fine is True and "4 of 4 right" in words, (fine, words))
at_once, usual, slowed = [], (voice.ears.Begun, voice.ears.on_the_chip, list(voice.ears.IN_USE), quick.hear), [0.0]


class Together:
    """The careful one, at the same time. It slows the quick one down by as much as slowed says."""

    def __init__(self, model, sound, later):
        self.listened = types.SimpleNamespace(wait=lambda seconds: True)
        at_once.append(model)

    def at_the_same_time(self):
        slowed[0] = slowed[1]

    def drop(self):
        slowed[0] = 0.0


quick.hear = lambda sound, expecting=False: voice.time.sleep(0.02 + slowed[0]) or usual[3](sound)
voice.ears.Begun, voice.ears.on_the_chip, voice.ears.IN_USE[:] = Together, lambda model: True, ["the careful one"]
for much, good in ((0.0, True), (0.04, False)):
    slowed[:] = [0.0, much]
    at_once.clear()
    fine, words = checkup.quick_ear([("Next tab", sound)] * 4)
    check(f"how quick it is again, and with the careful one at work too: {much} slower", fine is True and at_once == ["the careful one"] * 4 and re.search(r"0\.0\d s a phrase, 0\.0\d s right after, 0\.0\d s with the careful one at work too, 4 of 4 right", words), (words, at_once))
    check("and from then on they start together, or not", kept.get("quick_together") is good, kept)
quick.hear = usual[3]
woken, wake = [], voice.ears.wake
voice.ears.wake = lambda model: woken.append(model)
fine, words = checkup.speech(lambda sound: "Pull up a five minute chart of Nvidia", [(checkup.SAMPLES[0], sound)] * 3)
check("both are woken up before it's timed, the way pressing the key does", woken == ["the careful one"] and "woke up in 0." in words, (woken, words))
voice.ears.wake = wake
voice.ears.Begun, voice.ears.on_the_chip, voice.ears.IN_USE[:] = usual[:3]
quick.EAR = None
check("not in use here", checkup.quick_ear(spoken)[0] is None and "isn't quicker" in (kept.update(quick="no") or checkup.quick_ear(spoken)[1]), checkup.quick_ear(spoken))
quick.here = lambda: False
check("not on this computer", "get faster" in checkup.quick_ear(spoken)[1], checkup.quick_ear(spoken))

# how many of the Mac's cores it does best on
kept.clear()
quick.here, loaded = lambda: True, []
speeds = {4: 0.03, 2: 0.005}
quick.load = lambda cores: loaded.append(cores) or setattr(quick, "EAR", Ear()) or True
usual_hear, quick.hear = quick.hear, lambda audio, expecting=False: voice.time.sleep(speeds[loaded[-1]]) or quick.Heard("Next tab.", -0.1)
voice.fast_cores = lambda: 4
check("it tries a few ways and keeps the quickest", voice.try_quick(again=True) and kept["quick_cores"] == 2 and loaded[-1] == 2, (kept, loaded))
loaded.clear()
check("and starts that way from then on", voice.try_quick() and loaded == [2], loaded)
quick.hear = usual_hear

# Low Power Mode slows everything down
usual_run = checkup.subprocess.run
for shown, wanted in ((" SleepOnPowerButton 1\n lowpowermode         1\n standby 1", None), (" lowpowermode         0\n standby 1", True), ("", True)):
    checkup.subprocess.run = lambda command, **_: types.SimpleNamespace(stdout=shown if command == ["pmset", "-g"] else "", returncode=0)
    fine, words = checkup.low_power()
    check(f"Low Power Mode, {shown.split()[-3:]}", fine is wanted and ("Only on Battery" in words) == (wanted is None), (fine, words))
checkup.subprocess.run = usual_run

print(f"{checked} checks on the quick ear, {wrong} wrong")
sys.exit(1 if wrong else 0)
