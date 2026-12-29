"""Checks which microphone Shannon uses and what it does when one goes away. Run: python3 test_mic.py

It uses a pretend sound library, so it needs no microphone.
"""

import queue
import sys
import tempfile
import threading
import types
from pathlib import Path

import numpy as np

import mic

checked = wrong = 0


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


did, opened, broken = [], [], []
DEVICES = [{"name": "AirPods Pro", "max_input_channels": 1}, {"name": "MacBook Air Speakers", "max_input_channels": 0}, {"name": "MacBook Air Microphone", "max_input_channels": 1}]


class InputStream:
    def __init__(self, device, callback, **how):
        did.append(("open", device))
        if device in broken:
            raise RuntimeError("Invalid device")
        self.callback, self.how = callback, how
        opened.append(self)

    def start(self):
        did.append("start")

    def stop(self):
        did.append("stop")
        if "stuck" in broken:
            raise RuntimeError("the device went away")

    def close(self):
        did.append("close")


sound = types.ModuleType("sounddevice")
sound.InputStream, sound.query_devices = InputStream, lambda: DEVICES
sound._terminate, sound._initialize = lambda: did.append("end"), lambda: did.append("begin")
sys.modules["sounddevice"] = sound
MAC = {"dIn ": 87, "tran": "bltn", "dOut": 80}
SPEAKER = {"gone": 0, "mute": 0}  # nothing playing, and not muted
on_a_call = [0]


def ask_the_mac(device, what, where="glob"):
    if what in SPEAKER and device == MAC["dOut"]:
        assert (what == "mute") == (where == "outp"), "the mute is on the speaker's side"
        return SPEAKER[what]
    if what == "gone":
        return on_a_call[0]
    return int.from_bytes(MAC[what].encode(), "big") if what == "tran" else MAC[what]


def tell_the_mac(device, what, number, where="glob"):
    assert (device, what, where) == (80, "mute", "outp"), (device, what, where)
    SPEAKER["mute"] = number
    return True


mic.ask_the_mac, mic.tell_the_mac = ask_the_mac, tell_the_mac


def record(*parts):
    did.clear()
    recorder = mic.Recorder()
    recorder.start()
    for part in parts:
        opened[-1].callback(np.full((640, 1), part, "float32"), 640, None, None)
    return recorder


recorder = record(0.1, 0.2)
check("the Mac's own microphone", did == [("open", None), "start"] and not recorder.own and opened[-1].how == {"samplerate": 16_000, "channels": 1, "dtype": "float32"}, did)
check("what it has so far", recorder.so_far().shape == (1280,) and recorder.so_far()[-1] == np.float32(0.2) and "stop" not in did, did)
opened[-1].callback(np.full((640, 1), 0.3, "float32"), 640, None, None)
check("all of it", recorder.stop().shape == (1920,) and did[-2:] == ["stop", "close"] and recorder.stream is None, did)
check("how long it took to start", 0 <= recorder.warm_up_time() < 1, recorder.warm_up_time())
recorder.drop()
check("turning it off twice is fine", did.count("close") == 1, did)
check("nothing recorded", record().stop().shape == (0,))
MAC.update({"dIn ": 91, "tran": "blue"})
recorder = record(0.1)
check("AirPods went in, so look again and use the Mac's own", did == ["end", "begin", ("open", 2), "start"] and recorder.own, did)
recorder = record(0.1)
check("no need to look again", did == [("open", 2), "start"], did)
broken[:] = [2]
recorder = record(0.1)
check("that one won't open, so use the one the Mac is set to", did == [("open", 2), "end", "begin", ("open", None), "start"] and not recorder.own, did)
broken[:] = ["stuck"]
check("it went away while recording", recorder.stop().shape == (640,) and "close" in did, did)
broken[:] = []
MAC.update({"dIn ": 95, "tran": "usb "})
recorder = record(0.1)
check("a USB microphone is as good as any", did == ["end", "begin", ("open", None), "start"] and not recorder.own, did)
MAC.update({"dIn ": 91, "tran": "blue"})
recorder = record(0.0, 0.0)
quiet = recorder.stop()
check("a quiet room isn't silence", mic.heard_nothing(np.full(1000, 0.0004, "float32"), True) == "" and mic.heard_nothing(quiet[:0], True) == "" and not mic.SEEN["deaf"])
check("the lid is closed", "lid is closed" in mic.heard_nothing(quiet, recorder.own) and mic.SEEN["deaf"])
recorder = record(0.1)
check("so use the other one", did == [("open", None), "start"] and not recorder.own, did)
MAC["dIn "] = 92
record(0.1)
check("until something changes", ("open", 2) in did, did)
check("not allowed to listen", "Privacy & Security > Microphone" in mic.heard_nothing(quiet))
# a video is playing
check("nothing playing, so nothing to mute", not mic.quiet_please() and SPEAKER["mute"] == 0)
SPEAKER["gone"] = 1
check("a video is playing, so mute it", mic.quiet_please() and SPEAKER["mute"] == 1)
mic.sound_back()
check("and it comes back", SPEAKER["mute"] == 0)
SPEAKER["mute"] = 1
check("you had it muted", not mic.quiet_please() and SPEAKER["mute"] == 1)
mic.sound_back()
check("so it stays muted", SPEAKER["mute"] == 1)
SPEAKER.update(mute=0)
on_a_call[0] = 1
check("not in the middle of a call", not mic.quiet_please() and SPEAKER["mute"] == 0)
on_a_call[0] = 0
SPEAKER["mute"] = None
check("a speaker without a mute", not mic.quiet_please())
SPEAKER["mute"] = 0
MAC["dOut"] = 0
check("no speaker", not mic.quiet_please())
MAC["dOut"] = 80

did.clear()
sound.default = types.SimpleNamespace(device=(2, 1))
MAC.update({"dIn ": 91, "tran": "blue"})
mic.SEEN["deaf"] = False
check("which one it would use, without touching anything", mic.which() == ("MacBook Air Microphone", "bltn") and not did, (mic.which(), did))
MAC["tran"] = "usb "
sound.default.device = (0, 1)
check("the one your Mac is set to", mic.which() == ("AirPods Pro", "usb "), mic.which())
sound.default.device = (-1, -1)
check("none at all", mic.which() == ("", "usb "), mic.which())
DEVICES.pop()
check("a Mac with no microphone of its own", mic.pick(sound) is None)
MAC["dIn "] = 0
check("no microphone at all", mic.connected_by(0) == "" and mic.pick(sound) is None)
# holding the key, from the press to the words
import scripts  # noqa: E402
import voice  # noqa: E402

DEVICES.append({"name": "MacBook Air Microphone", "max_input_channels": 1})
MAC.update({"dIn ": 87, "tran": "bltn"})
SPEAKER.update(gone=1, mute=0)
heard_it, shown, played = [], [], []
scripts.SETTINGS = Path(tempfile.mkdtemp()) / "my_speed.json"
voice.IS_MAC, voice.play, voice.print = True, lambda name, loud=1.0: played.append((name, loud)), lambda *_: None
voice.mac = types.SimpleNamespace(hush=lambda: False, front=lambda: {"name": "Safari", "app": "com.apple.Safari", "page": "", "pid": "5"})
voice.screen, voice.hud = types.SimpleNamespace(notice=lambda place: None), types.SimpleNamespace(show=lambda words, seconds=0: shown.append(words), clear=lambda: shown.append(""))
freely, TALKED = [], {"for": 0.0, "then": ""}  # how often free flow was started, and how long since the last word in a recording
voice.flow = types.SimpleNamespace(WISH=[], go=lambda recorder, events, heard, model: freely.append((recorder, model)) or TALKED["then"])
voice.mac.DICTATING = False
voice.ears = types.SimpleNamespace(quiet_for=lambda audio: TALKED["for"], HeadStart=lambda model, so_far, show: types.SimpleNamespace(so_far=so_far, show=show, over=threading.Event()))
events, heard = queue.Queue(), queue.Queue()
voice.MODEL = "the model"
threading.Thread(target=voice.record, args=(events, heard), daemon=True).start()


def hold(*parts):
    """Presses the key, says each part, lets go. Returns what comes out, and whether the Mac was muted in between."""
    shown.clear(), played.clear(), did.clear()
    before = len(opened)
    events.put("down")
    while len(opened) == before:
        pass
    while not opened[-1].how or "start" not in did:
        pass
    muted = SPEAKER["mute"]
    for part in parts:
        opened[-1].callback(np.full((640, 1), part, "float32"), 640, None, None)
    while "Listening\u2026" not in shown:
        pass
    events.put("up")
    return heard.get(timeout=5), muted


(audio, place, hushed, ahead, times), muted = hold(0.1, 0.2)
check("a video is playing: muted while you talk, then back on", muted == 1 and SPEAKER["mute"] == 0 and not played, (muted, SPEAKER, played))
check("your words, and where you were", audio.shape == (1280,) and place["app"] == "com.apple.Safari" and not hushed and shown == ["Listening\u2026", "\u2026"], (audio.shape, place, shown))
check("the head start sees the recording", ahead.so_far().shape == (1280,), ahead.so_far().shape)
check("how long each part took", 0 <= times["mic"] < 1 and 0 <= times["held"] < 5 and not times["own"], times)
SPEAKER["gone"] = 0
_, muted = hold(0.1)
check("nothing playing: the start sound, softly", muted == 0 and played == [("Tink", 0.35)], (muted, played))
SPEAKER["gone"] = 1
scripts.remember(mute=False)
_, muted = hold(0.1)
check("you asked for the music to stay on", muted == 0 and played == [("Tink", 0.35)] and SPEAKER["mute"] == 0, (muted, played))
scripts.remember(mute=True)
usual, mic.Recorder.start = mic.Recorder.start, lambda self: 1 / 0
events.put("down")
(problem, *_) = heard.get(timeout=5)
check("the microphone won't start: say so, and unmute", isinstance(problem, ZeroDivisionError) and SPEAKER["mute"] == 0, (problem, SPEAKER))
mic.Recorder.start = usual
_, muted = hold(0.1)
check("and the next one works", muted == 1 and SPEAKER["mute"] == 0)


# a tap, two taps, or asking for free flow
def tap(how="tap", said=False):
    """A quick press. Returns (what came out, what's on the screen)."""
    shown.clear(), did.clear()
    TALKED["for"] = 0.0 if said else None
    before = len(opened)
    events.put("down")
    while len(opened) == before or "start" not in did:
        pass
    opened[-1].callback(np.full((640, 1), 0.1, "float32"), 640, None, None)
    events.put(how)
    try:
        out = heard.get(timeout=5 if said else 0.6)
    except queue.Empty:
        out = None
    TALKED["for"] = 0.0
    return out, list(shown)


out, seen = tap()
check("a tap isn't something you said", out is None and SPEAKER["mute"] == 0 and did[-1] == "close" and not freely, (out, did[-1:]))
check("it says how it works", "Hold the key" in seen[-1] and "twice" in seen[-1], seen)
voice.mac.hush = lambda: True
out, seen = tap()
check("a tap to stop her reading is only that", out is None and "twice" not in seen[-1], seen)
voice.mac.hush = lambda: False
out, seen = tap(said=True)
check("quick, but you said something", out is not None and out[0].shape == (640,), out)
out, seen = tap("twice")
check("two taps start free flow", out is None and len(freely) == 1 and freely[0][1] == "the model" and SPEAKER["mute"] == 0, (out, freely))
_, muted = hold(0.1)
check("and holding the key works again after it", muted == 1 and SPEAKER["mute"] == 0)
events.put("flow")
for _ in range(500):
    if len(freely) == 2:
        break
    threading.Event().wait(0.01)
check("asking for it starts it too", len(freely) == 2, len(freely))
voice.mac.DICTATING = True
out, seen = tap("twice")
check("two taps work while you're dictating", len(freely) == 3, len(freely))
voice.mac.DICTATING = False
usual, voice.voice_test = voice.voice_test, types.SimpleNamespace(going=lambda: True, reading=lambda: "Read this")
out, seen = tap("twice")
check("not while you're reading lines out loud", len(freely) == 3 and seen[-1] == "Read this", (len(freely), seen))
voice.voice_test = usual
before = len(opened)
events.put("down")
while len(opened) == before or SPEAKER["mute"] == 0:
    pass
events.put("stop")
for _ in range(500):
    if SPEAKER["mute"] == 0 and "close" in did:
        break
    threading.Event().wait(0.01)
check("Shannon stops while you're holding it: everything off, sound back on", SPEAKER["mute"] == 0 and did[-1] == "close", (SPEAKER, did[-3:]))
print(f"{checked} microphone checks, {wrong} wrong")
sys.exit(bool(wrong))
