"""The microphone. It records while you hold the key.

AirPods make a slow one: they take a second or more to switch over, and until they switch back your music sounds like a phone call.
So Shannon listens through the Mac's own microphone when you're wearing them. It also follows along when you plug something in or
take it out, which the sound library doesn't do by itself.

The Mac's own speakers sit right next to its microphone, so a video would talk over you. Shannon mutes it while you hold the key.
"""

import ctypes
import re
import time

KEPT = globals()  # this survives when Shannon picks up new versions of its files
SAMPLE_RATE = 16_000
SEEN = KEPT.get("SEEN", {"device": None, "deaf": False})  # the Mac's microphone when we last looked, and whether its own one has gone quiet (the lid is closed)
SLOW = ("blue", "blea", "ccwd", "ccwl", "airp")  # Bluetooth, an iPhone, AirPlay
OWN = re.compile(r"macbook|built-?in|imac|studio display", re.I)


class Address(ctypes.Structure):
    _fields_ = [("what", ctypes.c_uint32), ("scope", ctypes.c_uint32), ("part", ctypes.c_uint32)]


def address(what, where):
    return ctypes.byref(Address(int.from_bytes(what.encode(), "big"), int.from_bytes(where.encode(), "big"), 0))


def core_audio():
    """The part of the Mac that looks after sound, or None when this isn't one."""
    try:
        return ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
    except OSError:
        return None


def ask_the_mac(device, what, where="glob"):
    """One number the Mac keeps about a sound device, or None. "dIn " is which microphone it's set to, "tran" is how that one is connected."""
    sound, answer, size = core_audio(), ctypes.c_uint32(), ctypes.c_uint32(4)
    if not sound or sound.AudioObjectGetPropertyData(ctypes.c_uint32(device), address(what, where), ctypes.c_uint32(0), None, ctypes.byref(size), ctypes.byref(answer)):
        return None
    return answer.value


def tell_the_mac(device, what, number, where="glob"):
    """Changes one of them. True if it did."""
    sound, number = core_audio(), ctypes.c_uint32(number)
    return bool(sound) and sound.AudioObjectSetPropertyData(ctypes.c_uint32(device), address(what, where), ctypes.c_uint32(0), None, ctypes.c_uint32(4), ctypes.byref(number)) == 0


def quiet_please():
    """Mutes your Mac if something is playing on it. True if it did, and then sound_back() undoes it."""
    listening, speaker = ask_the_mac(1, "dIn "), ask_the_mac(1, "dOut")
    if not speaker or not ask_the_mac(speaker, "gone") or ask_the_mac(speaker, "mute", "outp") != 0:  # nothing playing, muted already, or a speaker without a mute
        return False
    if listening and ask_the_mac(listening, "gone"):  # something else is using the microphone, so you're probably on a call
        return False
    SEEN["muted"] = speaker if tell_the_mac(speaker, "mute", 1, "outp") else None
    return bool(SEEN["muted"])


def can_mute():
    """True if the speaker you're using now can be muted."""
    speaker = ask_the_mac(1, "dOut")
    return bool(speaker) and ask_the_mac(speaker, "mute", "outp") is not None


def sound_back():
    speaker, SEEN["muted"] = SEEN.get("muted"), None
    if speaker:
        tell_the_mac(speaker, "mute", 0, "outp")


def connected_by(device):
    """"bltn" for the Mac's own, "blue" for Bluetooth, "usb " and so on."""
    kind = ask_the_mac(device, "tran") if device else None
    return kind.to_bytes(4, "big").decode("latin-1") if kind else ""


def refresh(sd):
    """The sound library only looks for microphones when it starts, so start it again."""
    sd._terminate()
    sd._initialize()


def pick(sd):
    """The number of the microphone to use, or None for the one your Mac is set to."""
    device = ask_the_mac(1, "dIn ")
    if device != SEEN["device"]:
        if SEEN["device"] is not None:
            refresh(sd)
        SEEN.update(device=device, deaf=False)
    if SEEN["deaf"] or connected_by(device) not in SLOW:
        return None
    return next((number for number, one in enumerate(sd.query_devices()) if one["max_input_channels"] and OWN.search(one["name"])), None)


def which():
    """(its name, how it's connected) for the microphone Shannon would use now. It only asks; nothing is recorded."""
    import sounddevice as sd

    device, devices = ask_the_mac(1, "dIn "), sd.query_devices()
    if not SEEN["deaf"] and connected_by(device) in SLOW:
        own = next((one["name"] for one in devices if one["max_input_channels"] and OWN.search(one["name"])), None)
        if own:
            return own, "bltn"
    usual = sd.default.device[0]
    return (devices[usual]["name"] if 0 <= usual < len(devices) else ""), connected_by(device)


class Recorder:
    """Collects sound between start() and stop()."""

    def __init__(self):
        self.chunks, self.stream, self.own, self.asked, self.first = [], None, False, 0.0, None
        self.turn = 0  # goes up each time take() starts a new recording

    def start(self):
        import sounddevice as sd

        self.asked = time.time()
        which = pick(sd)
        self.own = which is not None
        try:
            self.open(sd, which)
        except Exception:  # it was just unplugged, or the Mac has been asleep
            self.drop()
            refresh(sd)
            self.own = False
            self.open(sd, None)

    def open(self, sd, which):
        self.chunks, self.first = [], None
        chunks = self.chunks

        def more(data, *_):
            if not chunks:
                self.first = time.time()
            chunks.append(data.copy())

        self.stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", device=which, callback=more)
        self.stream.start()

    def so_far(self):
        import numpy as np

        chunks = self.chunks[:]
        return np.concatenate(chunks)[:, 0] if chunks else np.zeros(0, dtype="float32")

    def take(self, keep=0.0):
        """The recording so far, and starts a new one without turning the microphone off. keep: how many seconds of the end go into the new one too."""
        import numpy as np

        taken, kept = len(self.chunks), 0
        chunks = self.chunks[:taken]
        while keep > 0 and taken and kept < keep * SAMPLE_RATE:
            taken -= 1
            kept += len(chunks[taken])
        del self.chunks[:taken]
        self.turn += 1
        return np.concatenate(chunks)[:, 0] if chunks else np.zeros(0, dtype="float32")

    def drop(self):
        """Turns the microphone off."""
        stream, self.stream = self.stream, None
        for step in ("stop", "close") if stream is not None else ():
            try:
                getattr(stream, step)()
            except Exception:  # it's already gone
                pass

    def stop(self):
        self.drop()
        return self.so_far()

    def warm_up_time(self):
        """How long the microphone took to start, in seconds."""
        return self.first - self.asked if self.first else 0.0


def heard_nothing(audio, own=False):
    """What to say when there's no sound at all, not even a quiet room. "" when the microphone is fine."""
    if not len(audio) or abs(audio).max() > 1e-5:
        return ""
    if own:
        SEEN["deaf"] = True
        return "Your Mac's own microphone isn't picking anything up. If the lid is closed, try again and I'll use your other one."
    return "Your microphone isn't picking anything up. Check that Terminal is on in System Settings > Privacy & Security > Microphone."
