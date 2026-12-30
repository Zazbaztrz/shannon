"""Turns your speech into text, and picks the guess that makes sense.

Whisper listens to 30 seconds at a time, even when you've said three words. Short phrases get a 15 second window instead: the
same words in about half the time. It also keeps its five best guesses, so when the first one isn't something Shannon knows and
a close second is, Shannon takes the second. "Hide the sap" becomes "Hide this app".

And when none of the guesses is something Shannon knows, it asks the question the other way around: of the short commands that sound
like the guess, does one fit the recording about as well as the guess does? "Mix tab" becomes "next tab". Real messages for Claude
don't fit any command that well, so they're left as they are.

It doesn't wait for you to let go of the key, either. Each time you pause, it starts on what you've said so far. If that turns out to
be all of it, most of the work is already done.

With the quick ear (quick.py) there are two of them listening. When the quick one is sure, its words are used right away. When it isn't,
they join Whisper's guesses, and the one that fits the recording best wins.
"""

import json
import logging
import os
import re
import threading
import time
from collections import deque
from difflib import SequenceMatcher
from pathlib import Path

import commands
import names
import quick
import scripts

KEPT = globals()  # these survive when Shannon picks up new versions of its files
HERE = Path(__file__).resolve().parent
SAMPLE_RATE = 16_000
MIN_SECONDS = 0.3  # ignore accidental taps
FRAMES = 100  # how many slices Whisper cuts a second into
GUESSES = 5
CLOSE = 0.5  # how much less likely a guess can be and still win by making sense
CLEAR = -0.35  # a score below this means the model wasn't sure what it heard
LEAST = -20.7  # as unlikely as a word can get
SITE_SOUND = 20  # how much to go by how a site's name sounds, next to how well the recording fits it
COMMON, SOUND, YOURS = 0.7, 60, 6  # telling charts apart: how much to discount a common phrase, how much to go by how it sounds, and how much to lean towards the ones you use. Measured on 540 recordings
QUIET = 0.16  # a pause this long, in seconds, is worth starting on
CLEARLY = True  # whether the last phrase was heard clearly
SHAKY = False  # True when the two ears heard different words and neither was sure: 4 in 10 of those are wrong
PLAIN = True  # the same, for deciding whether to ask you again: False when neither ear could make it out
TOOK = {}  # how long each part took last time, for the checkup
ON = KEPT.get("ON", "the processor")  # what the speech model runs on
SPARE = KEPT.get("SPARE", [])  # the processor's copy of it, if the graphics chip ever lets us down
CAREFULLY = threading.Lock()  # Whisper does one thing at a time
SURE = {"set": -0.7, "chart": -0.7, "words": -0.2, "claude": -0.25}  # how sure the quick ear has to be of its least sure word to be believed alone, by what you asked for
FAIRLY = -1.2  # sure enough to be taken over Whisper when its words mean something to Shannon and Whisper's don't
HARDLY = -0.4  # under this it could hardly make out what you said, so everyday words can be a name too
UNSURE = -0.3  # Whisper's score for what it heard, and under this it's worth saying what else it could have been
LEAN = 0.12  # the quick ear is right more often, so its words get a head start over Whisper's own
ASKED = ["small.en", 4]
HEARD = KEPT.get("HEARD") or deque(maxlen=4)  # the last few phrases: their sound, and everything they could have been. Only in memory, and only until you've said a few more


def load(name, cores):
    """The speech model, on the graphics chip if the self-check found that quicker here or Apple's mlx library is installed, and otherwise on the processor."""
    global ON
    ASKED[:] = [name, cores]
    SPARE.clear()
    try:
        import chip

        model = chip.load(name)
        ON = "the graphics chip"
        return model
    except Exception:  # no mlx, or not this kind of Mac
        ON = "the processor"
    device, kind, count = setup(cores)
    if device == "mps":
        try:
            model = made(name, device, kind, count)
            ON = "the graphics chip"
            return model
        except Exception as reason:
            ON = f"the processor (the graphics chip didn't start: {reason})"
            keep(device="cpu", kind="int8", cores=cores)
    return on_the_processor(name, cores)


def made(name, device, kind, cores):
    from faster_whisper import WhisperModel

    try:
        import ctranslate2

        ctranslate2.set_log_level(logging.ERROR)  # no tips, please
    except (ImportError, AttributeError):
        pass
    return WhisperModel(name, device=device, compute_type=kind, cpu_threads=cores)


def on_the_processor(name, cores):
    device, kind, count = setup(cores)
    return made(name, "cpu", *((kind, count) if device == "cpu" else ("int8", cores)))


def on_the_chip(model):
    return hasattr(model, "fit") or getattr(getattr(model, "model", None), "device", "cpu") == "mps"


def quiet_for(audio):
    """How many seconds it's been since you last said something, or None if you haven't said anything yet."""
    import numpy as np
    from faster_whisper.vad import get_vad_model

    recent = audio[-int(1.6 * SAMPLE_RATE) :]
    if not len(recent):
        return None
    chances = np.asarray(get_vad_model()(np.pad(recent, (-len(recent) % 512, 0)))).reshape(-1)  # one for every 32 milliseconds
    talking = np.flatnonzero(chances >= 0.35)
    if len(talking):
        return (len(chances) - 1 - talking[-1]) * 512 / SAMPLE_RATE
    return len(recent) / SAMPLE_RATE if len(audio) > len(recent) else None


class Begun:
    """What's been worked out from a recording so far: the sound the way the model sees it, and the model's first guesses."""

    def __init__(self, model, audio, first=None, later=False):
        self.model, self.audio, self.length, self.guesses, self.named, self.lock = model, audio, len(audio), [], None, threading.Lock()
        self.first, self.second = first, None  # what the quick ear made of it: on its own, and told which names to expect
        self.listened, self.over, self.listening, self.trouble = threading.Event(), False, 0.0, None
        self.ahead = False  # True when this was started while you were still holding the key
        if not later:
            self.listen()

    def listen(self):
        """Whisper's part. Only once, however many ask for it."""
        with CAREFULLY:
            if not self.listened.is_set() and not self.over:
                self.work()
                self.listened.set()

    def at_the_same_time(self):
        """Whisper's part, while the quick ear is still working on its own."""
        def go():
            try:
                self.listen()
            except Exception as reason:
                self.trouble = reason

        threading.Thread(target=go, daemon=True).start()

    def drop(self):
        """The quick ear was enough, so Whisper can stop before the slow part."""
        self.over = True

    def work(self):
        import numpy as np
        from faster_whisper.tokenizer import Tokenizer
        from faster_whisper.vad import VadOptions, collect_chunks, get_speech_timestamps

        start, model, audio = time.time(), self.model, self.audio
        chunks, _ = collect_chunks(audio, get_speech_timestamps(audio, VadOptions()))
        self.voice = np.concatenate(chunks) if chunks else audio[:0]
        if len(self.voice):
            sound = model.feature_extractor(self.voice)
            window = 15 * FRAMES if sound.shape[1] <= 14 * FRAMES else 30 * FRAMES
            self.encoded = model.encode(np.pad(sound[:, :window], ((0, 0), (0, max(0, window - sound.shape[1])))))
            self.words = Tokenizer(model.hf_tokenizer, model.model.is_multilingual, task="transcribe", language="en")
        self.listening = time.time() - start
        if len(self.voice) and not self.over:
            self.guesses = self.guess(None)
        USED[0] = time.time()

    def guess(self, hints):
        prompt = self.model.get_prompt(self.words, [], without_timestamps=True, prefix=None, hotwords=hints)
        found = self.model.model.generate(
            self.encoded, [prompt], beam_size=GUESSES, num_hypotheses=GUESSES, max_length=min(self.model.max_length, len(prompt) + 220), return_scores=True, return_no_speech_prob=True, suppress_blank=True, suppress_tokens=[-1])[0]
        if found.no_speech_prob > 0.6 and found.scores[0] < -1:
            return []
        return [(score, commands.fix_words(self.words.decode(ids).strip())) for ids, score in zip(found.sequences_ids, found.scores)]

    def expecting(self):
        """The quick ear again, told which names to expect. It leans towards them, so this is only ever one more guess."""
        if self.first is not None and self.second is None:
            self.second = quick.hear(self.audio, True) or quick.Heard("", 0.0)

    def with_names(self):
        """More guesses. Names like IonQ and thinkorswim are easier to hear when you know to expect them."""
        with self.lock:
            if self.named is None:
                self.named = self.guess(commands.HINTS) if len(self.voice) else []
        return self.named


USED, IN_USE = KEPT.get("USED", [0.0]), KEPT.get("IN_USE", [])  # when the speech model last had something to do, and the model itself
RESTED = 60


def wake(model, needed=lambda: True):
    """A Mac puts memory away when it hasn't been needed for a while, and getting a speech model back takes a second or two. Asking for all of it, with a bit of silence, gets that over with before it matters.
    The quick one goes first, because it answers first and the two slow each other down. needed() says whether there's still time for the other."""
    import numpy as np

    USED[0] = time.time()
    if quick.EAR is not None:
        quick.hear(np.random.default_rng(1).normal(0, 0.001, SAMPLE_RATE).astype("float32"))
    if not needed():
        return
    try:
        model = SPARE[0] if SPARE else model
        model.model.generate(model.encode(np.zeros((80, FRAMES), "float32")), [[50257, 50362]], beam_size=1, num_hypotheses=1, max_length=4)
    except Exception:  # it'll be slow once, that's all
        pass


class HeadStart:
    """Gets to work while you're still holding the key. so_far() gives the recording up to now, and show() gets the words as they come in."""

    def __init__(self, model, so_far, show=None):
        self.model, self.so_far, self.show, self.begun, self.quiet = model, so_far, show, None, None
        self.heard = None, ""  # the last recording it has the words of, and the words
        self.over, self.lock = threading.Event(), threading.Lock()
        threading.Thread(target=self.watch, daemon=True).start()

    def watch(self):
        try:
            if time.time() - USED[0] > RESTED:  # it's been a while, and you've only just started talking
                wake(self.model, lambda: not self.over.is_set())
            while not self.over.wait(0.05):
                audio = self.so_far()
                if SAMPLE_RATE * MIN_SECONDS < len(audio) < 28 * SAMPLE_RATE:
                    self.quiet = quiet_for(audio)
                    if self.quiet is not None and self.quiet >= QUIET:
                        self.start_on(audio, len(audio) - self.quiet * SAMPLE_RATE)
        except Exception:  # it's only a shortcut. The long way still works
            pass

    def start_on(self, audio, last_word):
        with self.lock:
            if self.over.is_set() or self.begun and last_word <= self.begun.length:
                return
            begun = self.begun = started(SPARE[0] if SPARE else self.model, audio)
            begun.ahead = True
        if self.over.is_set():
            return
        words = commands.fix_words(begun.first.text) if begun.first else begun.guesses[0][1] if begun.guesses else ""
        self.heard = begun, words
        if self.show and words and not stuck(words):
            self.show(words)
        if begun.first and believed(begun.first, words, commands.how_sure):
            begun.drop()
        else:  # still holding, so do the next part too
            begun.listen()
            begun.expecting()
            begun.with_names()

    def knows(self, said):
        """The words so far, or "" while they don't cover all of it yet. said: where the last word ends, in samples."""
        begun, words = self.heard
        return words if begun and said <= begun.length + 0.03 * SAMPLE_RATE else ""

    def finish(self, audio):
        """What's done, if it covers everything you said. None means starting from the beginning."""
        self.over.set()
        with self.lock:  # halfway through? Waiting for it is quicker than starting over
            begun = self.begun
        try:
            quiet = quiet_for(audio) if begun else None
        except Exception:
            return None
        return begun if quiet is not None and len(audio) - quiet * SAMPLE_RATE <= begun.length + 0.03 * SAMPLE_RATE else None


def patience(audio):
    """How many seconds the quick ear gets to itself, on a Mac where the two slow each other down. That's about twice what it needs, and the self-check finds out which kind of Mac this is."""
    return 0.3 + 0.15 * len(audio) / SAMPLE_RATE


def started(model, audio):
    """What the quick ear makes of a recording. Whisper starts at the same time where that's free, and otherwise only if it's taking long. Without the quick one, it's all Whisper."""
    if quick.EAR is None:
        return Begun(model, audio)
    begun = Begun(model, audio, later=True)
    late = threading.Timer(patience(audio), begun.at_the_same_time)
    late.daemon = True
    if on_the_chip(model):
        begun.at_the_same_time() if scripts.settings().get("quick_together") else late.start()
    try:
        begun.first = quick.hear(audio) or quick.Heard("", 0.0)
    finally:
        late.cancel()
    return begun


def makes_sense(text, how_sure):
    """True when Shannon knows just what to do with it."""
    return how_sure(text, True) == 2 and not commands.nameless_chart(text)


def believed(first, text, how_sure):
    """True when the quick ear needs no second opinion: it was sure of every word, and it's something that isn't easily something else."""
    if not text or stuck(text) or re.search(r"\d, ?\d", text):  # "2, 134 times 18"
        return False
    kind = commands.sort_of(text) if how_sure else "words"  # taking dictation, every word counts
    if kind is None or first.least < (max(SURE[kind], -0.45) if len(text.split()) == 1 else SURE[kind]):  # "Play" and "Wait" are all there is to go by
        return False
    return not how_sure or not names.doubt(text)  # "Cheddar Island" is worth a second listen


def hear(model, audio, how_sure=None, begun=None):
    """What you said. how_sure(text, clearly) is 2 when Shannon knows what to do with it, 1 when it's a guess, and 0 when it's for Claude."""
    HEARD.append({"model": model, "audio": audio, "how_sure": how_sure, "said": "", "first": None, "guesses": [], "whole": True, "when": time.time()})
    text = HEARD[-1]["said"] = listen_to(model, audio, how_sure, begun)
    return text


def the_time_before(said):
    """What she heard right before this, when that was a moment ago. "" otherwise."""
    place = next((place for place in range(len(HEARD) - 1, 0, -1) if HEARD[place]["said"] == said), 0)
    return HEARD[place - 1]["said"] if place and HEARD[place].get("when", 0) - HEARD[place - 1].get("when", -99) <= 25 else ""


def what_else(said):
    """Everything a phrase from just now could have been, likeliest first: [(score, words)]. When the quick ear answered alone, the careful one has a listen now. [] for something she didn't hear lately."""
    one = next((each for each in reversed(HEARD) if each["said"] == said), None)
    if not one:
        return []
    if not one["whole"]:
        now = CLEARLY, PLAIN, dict(TOOK)
        try:
            model = SPARE[0] if SPARE else one["model"]
            hear_short(model, one["audio"], one["how_sure"], Begun(model, one["audio"], first=one["first"], later=True), one)
        except (ImportError, AttributeError, RuntimeError, TypeError, ValueError):  # another version of the speech library
            pass
        one["whole"] = True
        put_back(*now)
    return list(one["guesses"])


def how_well(said, phrases):
    """How well each of these fits the recording of something you said just now, with common phrases discounted. [] when the recording is gone."""
    one = next((each for each in reversed(HEARD) if each["said"] == said), None)
    if not one or not phrases:
        return []
    if not one.get("sound"):
        what_else(said)
    try:
        model, encoded, length, words = one["sound"]
        return [score - COMMON * usual for score, usual in zip(fit(model, encoded, length, words, phrases), by_itself(model, words, phrases))]
    except (ImportError, AttributeError, KeyError, RuntimeError, TypeError, ValueError):  # another version of the speech library
        return []


def put_back(clearly, plain, took):
    global CLEARLY, PLAIN
    CLEARLY, PLAIN = clearly, plain
    TOOK.clear()
    TOOK.update(took)


def listen_to(model, audio, how_sure, begun):
    global CLEARLY, ON, PLAIN, SHAKY
    SHAKY = False
    CLEARLY = PLAIN = True
    if len(audio) < SAMPLE_RATE * MIN_SECONDS:
        return ""
    if quick.EAR is not None and len(audio) < 29 * SAMPLE_RATE:
        start = time.time()
        begun = begun or started(SPARE[0] if SPARE else model, audio)
        asked = time.time()
        TOOK.update(quick=asked - start, early=begun.ahead)
        text = commands.fix_words(begun.first.text) if begun.first else ""
        enough = begun.first and believed(begun.first, text, how_sure)
        TOOK["sure"] = time.time() - asked
        if enough:
            begun.drop()
            TOOK.update(listening=0.0, names=0.0, checks=0.0, deciding=0.0, alone=True)
            HEARD[-1].update(first=begun.first, guesses=[(0.0, re.sub(r"^[.\s]+", "", text))], whole=False)
            return re.sub(r"^[.\s]+", "", text)
        TOOK.update(alone=False)
        if begun.over:  # it looked good enough a moment ago, and it isn't
            begun, ahead = Begun(begun.model, begun.audio, first=begun.first, later=True), begun.ahead
            begun.ahead = ahead
    if on_the_chip(model):
        if not SPARE:
            try:
                return hear_short(model, audio, how_sure, begun) if len(audio) < 29 * SAMPLE_RATE else hear_long(model, audio)
            except Exception as reason:
                ON = f"the processor (the graphics chip stopped working: {reason})"
                SPARE.append(on_the_processor(*ASKED))
        model, begun = SPARE[0], begun if begun and begun.model is SPARE[0] else None
    if len(audio) < 29 * SAMPLE_RATE:
        try:
            return hear_short(model, audio, how_sure, begun)
        except (ImportError, AttributeError, TypeError, ValueError):  # another version of the speech library
            pass
    return hear_long(model, audio)


def hear_long(model, audio):
    if not hasattr(model, "transcribe"):  # on the graphics chip: one stretch at a time, cut where you paused
        from faster_whisper.vad import VadOptions, collect_chunks, get_speech_timestamps

        stretches, _ = collect_chunks(audio, get_speech_timestamps(audio, VadOptions(max_speech_duration_s=25)), max_duration=28)
        return " ".join(text for text in (hear_short(model, stretch, None) for stretch in stretches if len(stretch)) if text)
    segments, _ = model.transcribe(audio, beam_size=1, vad_filter=True, hotwords=commands.HINTS, temperature=[0.0, 0.4])
    return commands.fix_words(" ".join(part.text.strip() for part in segments).strip())


def heard_plainly(guesses, first):
    """False when it was hard to make out: Whisper wasn't sure, and the quick ear wasn't either or heard something else."""
    if guesses and guesses[0][0] >= CLEAR:
        return True
    if not first or not first.text:
        return False
    same = SequenceMatcher(None, commands.norm(first.text), commands.norm(guesses[0][1])).ratio() if guesses else 0
    return first.least >= -0.8 or same >= 0.9


def stuck(text):
    """Speech models sometimes say the same thing over and over."""
    return len(text) > 60 and len(set(text.lower().split())) < len(text.split()) / 4


NOTHING = {}  # {the model: what it hears in a quiet room}
ALONE = {}  # {a sentence: how likely it is without any sound}
NAMES_READY = None  # the charts that's been worked out for


def fit(model, encoded, length, words, texts):
    """How well each of these fits a recording: the log of its probability, word by word. length is how many samples of it are speech."""
    import numpy as np

    kept = min(encoded.shape[1], max(100, length // 320 + 50))  # the rest is silence
    ids = [words.encode(" " + text[:1].upper() + text[1:].rstrip(" .?!,") + ".") for text in texts]
    if hasattr(model, "fit"):  # on the graphics chip
        return [sum(max(one, LEAST) for one in fits) for fits in model.fit(encoded, [*words.sot_sequence, words.no_timestamps], ids, kept)]
    import ctranslate2

    sound = encoded.to_device(ctranslate2.Device.cpu).to(ctranslate2.DataType.float32) if getattr(encoded, "device", "cpu") != "cpu" else encoded
    stacked = ctranslate2.StorageView.from_array(np.ascontiguousarray(np.repeat(np.array(sound)[:, :kept], len(ids), axis=0)))
    scored = model.model.align(stacked, words.sot_sequence, ids, [min(kept, length // 320)] * len(ids))
    return [sum(max(float(np.log(chance)) if chance > 0 else LEAST, LEAST) for chance in one.text_token_probs) for one in scored]


def by_itself(model, words, texts):
    """How likely each of these is in a quiet room. "Go to Tesla" is a common thing to say, so it needs less sound to look right than "go to MGC" does."""
    import numpy as np

    if id(model) not in NOTHING:
        NOTHING.clear()
        ALONE.clear()
        hush = np.random.default_rng(1).normal(0, 0.001, 3 * SAMPLE_RATE).astype("float32")
        sound = model.feature_extractor(hush)[:, : 15 * FRAMES]
        NOTHING[id(model)] = model.encode(np.pad(sound, ((0, 0), (0, 15 * FRAMES - sound.shape[1]))))
    new = [text for text in dict.fromkeys(texts) if text not in ALONE]
    for i in range(0, len(new), 40):
        ALONE.update(zip(new[i : i + 40], fit(model, NOTHING[id(model)], 3 * SAMPLE_RATE, words, new[i : i + 40])))
    found = [ALONE[text] for text in texts]
    if len(ALONE) > 6000:
        ALONE.clear()
    return found


def get_names_ready(model, most=8):
    """Does a little of the slow part of telling your usual charts apart, so it's done before you need it. False once there's nothing left to do."""
    global NAMES_READY
    phrases = commands.chart_phrases()
    these = id(model), *commands.CHART_PHRASES
    if NAMES_READY == these:
        return False
    waiting = [phrase for phrase in [phrase for phrase, _ in phrases] + [way.format(name) for way in commands.TO_A_CHART for name in commands.SPELLED] if phrase not in ALONE]
    try:
        from faster_whisper.tokenizer import Tokenizer

        if waiting:
            by_itself(model, Tokenizer(model.hf_tokenizer, model.model.is_multilingual, task="transcribe", language="en"), waiting[:most])
    except Exception:  # another version of the speech library: it'll do without
        waiting = []
    if len(waiting) <= most:
        NAMES_READY = these
    return True


def hear_short(model, audio, how_sure, begun=None, kept=None):
    """kept: what's known about this phrase so far, when it's one from before."""
    global CLEARLY, PLAIN, SHAKY
    start = time.time()
    early, begun = bool(begun) and (begun.ahead or begun.first is None), begun or Begun(model, audio)
    begun.listen()
    if not begun.listened.is_set():
        raise begun.trouble or ValueError("the speech model stopped halfway")
    TOOK.update(listening=0.0 if early else begun.listening, early=early, names=0.0, checks=0.0)
    if not len(begun.voice):
        return ""
    voice, encoded, words = begun.voice, begun.encoded, begun.words

    def choose(guesses):
        """(how sure Shannon is, the guess, was it clear). The likeliest one it can act on wins, unless that's a long shot."""
        guesses = sorted(guesses, key=lambda g: g[0], reverse=True)
        if not guesses or not how_sure:
            return 0, guesses[0][1] if guesses else "", True
        clearly = guesses[0][0] >= CLEAR
        graded, seen = [], set()
        for score, text in guesses:
            if score < guesses[0][0] - CLOSE:
                break
            if text not in seen:
                seen.add(text)
                graded.append((how_sure(text, clearly), text, clearly))
                if graded[-1][0] == 2 or not graded[-1][0] and len(text.split()) > 20:  # that long, and it's something you're telling Claude
                    break
        return max(graded, key=lambda g: g[0])

    def likely(texts):
        return fit(model, encoded, len(voice), words, texts)

    def listen_again(guesses):
        """None of the guesses is a command, so ask the other way around: which short command does the recording fit best? None if it doesn't fit any."""
        texts = list(dict.fromkeys(text for _, text in guesses if text.strip(" .?!,")))[:GUESSES]
        close = {phrase: away for away, phrase in reversed(commands.near_commands(texts))} if len(voice) < 4 * SAMPLE_RATE else {}
        if not close:
            return None
        scores = likely([*close, *texts])
        own = max(scores[len(close):])
        ranked = sorted(zip(scores, close), reverse=True)
        best, phrase = ranked[0]
        action = commands.would_do(phrase)
        rival = next((score for score, other in ranked[1:] if commands.would_do(other) != action), best - 99)
        return phrase if action and commands.fits_the_sound(phrase, close[phrase], best - own, best - rival, own / (len(texts[0].split()) + 1)) else None

    def one_you_use(guesses, choice):
        """The chart you probably meant, going by the ones you use: "Make it in Q" -> "Make it NQ". None when the recording doesn't fit one of them well enough."""
        texts = list(dict.fromkeys(text for _, text in guesses if text.strip(" .?!,")))
        made_of, near = commands.near_charts(texts, choice) if len(voice) < 5 * SAMPLE_RATE else ("", [])
        if not near:
            return None
        phrases, own = [phrase for _, phrase, _, _ in near], texts[: GUESSES + 1]
        scores = [score - COMMON * usual for score, usual in zip(likely([*phrases, *own]), by_itself(model, words, [*phrases, *own]))]
        best = {}  # the best way of saying it, for each chart
        for score, (away, phrase, symbol, yours) in zip(scores, near):
            score += YOURS * yours - SOUND * away
            if symbol not in best or score > best[symbol][0]:
                best[symbol] = (score, phrase, away, yours)
        ranked = sorted(best.values(), reverse=True)
        score, phrase, away, yours = ranked[0]
        lead = score - ranked[1][0] if len(ranked) > 1 else 99
        if not commands.fits_a_chart(made_of, score - YOURS * yours - max(scores[len(phrases) :]), lead, away, phrase):
            return None
        return phrase if commands.opens_a_chart(commands.would_do(phrase)) else None

    def a_site(guesses, choice, chart, plainly=False):
        """The site you probably meant: "Open nerd bullet" -> "Open nerdwallet". chart: one of your charts, when it could be that too. plainly: both ears heard the same words, so it has to
        sound almost the same: "Superbase" is Supabase. None when the recording doesn't fit a site well enough."""
        texts = list(dict.fromkeys(text for _, text in guesses if text.strip(" .?!,")))[: GUESSES + 1]
        near = commands.near_sites(texts, choice) if len(voice) < 4 * SAMPLE_RATE else []
        if not near:
            return None
        phrases, own = [phrase for _, phrase, _ in near], texts + [chart] * bool(chart)
        scores = [score - COMMON * usual for score, usual in zip(likely([*phrases, *own]), by_itself(model, words, [*phrases, *own]))]
        best = {}  # the best way of saying it, for each site
        for score, (away, phrase, address) in zip(scores, near):
            best[address] = max(best.get(address, (-999,)), (score - SITE_SOUND * away, phrase, away, score))
        ranked = sorted(best.values(), reverse=True)
        total, phrase, away, score = ranked[0]
        lead = total - ranked[1][0] if len(ranked) > 1 else 99
        return phrase if commands.fits_a_site(score - max(scores[len(phrases) :]), lead, away) and (away <= 0.13 or not plainly) else None

    def a_name(guesses, choice):
        """The same for a name: "Look up Howard Mars memos" -> "Look up Howard Marks memos". None when it's a name she knows, or the recording doesn't fit another one well enough."""
        texts = list(dict.fromkeys(text for _, text in guesses if text.strip(" .?!,")))[: GUESSES + 1]
        quicker = commands.fix_words(begun.first.text) if begun.first and begun.first.text and begun.first.least >= FAIRLY else choice
        near = names.near(texts, choice, guesses[0][0] < HARDLY) if len(voice) < 8 * SAMPLE_RATE and commands.names_something(choice) and commands.names_something(quicker) else []
        if not near:
            return None
        phrases = [phrase for _, phrase, *_ in near]
        guessed = {names.squeezed(text) for text in texts}
        texts = [text for text in texts if names.squeezed(text) not in {names.squeezed(phrase) for phrase in phrases}] or [choice]
        scores = [score - COMMON * usual for score, usual in zip(likely([*phrases, *texts]), by_itself(model, words, [*phrases, *texts]))]
        ranked = sorted(((score - names.SOUND * away + lean, score, away, phrase, name) for score, (away, phrase, name, lean) in zip(scores, near)), reverse=True)
        total, score, away, phrase, name = ranked[0]
        lead = total - next((other[0] for other in ranked[1:] if other[4] != name), total - 99)
        return phrase if names.fits(score - max(scores[len(phrases) :]), lead, away, guesses[0][0], names.squeezed(phrase) in guessed) else None

    def about_one_you_use(guesses, choice):
        """The same for a question about one of your charts: "How's Amias doing?" -> "How's MES doing?"."""
        texts = list(dict.fromkeys(text for _, text in guesses if text.strip(" .?!,")))
        near = commands.near_questions(texts, choice) if len(voice) < 7 * SAMPLE_RATE else []
        if not near:
            return None
        phrases, own = [phrase for _, phrase, _ in near], texts[:3]
        scores = [score - COMMON * usual for score, usual in zip(likely([*phrases, *own]), by_itself(model, words, [*phrases, *own]))]
        ranked = sorted(((score - SOUND * away, phrase, away, symbol) for score, (away, phrase, symbol) in zip(scores, near)), reverse=True)
        score, phrase, away, symbol = ranked[0]
        lead = score - next((other for other, _, _, another in ranked[1:] if another != symbol), score - 99)
        return phrase if commands.fits_a_question(score - max(scores[len(phrases) :]), lead, away) else None

    def from_the_quick_one(guesses):
        """What the quick ear made of it, scored by Whisper like one of its own guesses."""
        said = [commands.fix_words(one.text) for one in (begun.first, begun.second) if one and one.text]
        texts = [text for text in dict.fromkeys(said) if not stuck(text)]
        try:
            return [(score / (len(words.encode(" " + text)) + 2) + (LEAN if text == said[0] else 0), text) for text, score in zip(texts, likely(texts))] if texts else []
        except (ImportError, AttributeError, RuntimeError, TypeError, ValueError):  # another version of the speech library: go by the best of Whisper's
            return [(guesses[0][0] if guesses else -0.3, texts[0])]

    guesses = list(begun.guesses)
    PLAIN = heard_plainly(guesses, begun.first)
    SHAKY = bool(begun.first and guesses) and guesses[0][0] < UNSURE and commands.norm(begun.first.text) != commands.norm(guesses[0][1])
    guesses += from_the_quick_one(guesses)
    sure, choice, CLEARLY = choose(guesses)
    asked = time.time()
    if sure < 2:
        if begun.first and begun.second is None:  # it listens again, for the names it knows
            begun.expecting()
            guesses += [guess for guess in from_the_quick_one(guesses) if guess not in guesses]
        guesses += begun.with_names()
        TOOK["names"] = time.time() - asked
        sure, choice, CLEARLY = choose(guesses)
    asked, name = time.time(), None
    if how_sure and guesses:
        try:
            agreed = begun.first and begun.guesses and commands.norm(begun.first.text) == commands.norm(begun.guesses[0][1]) and begun.first.least >= -0.6 and begun.guesses[0][0] >= -0.4
            plainly = agreed and not commands.nameless_chart(choice)  # both ears heard the same words, so they aren't one of your charts in disguise
            chart = None if plainly else one_you_use(sorted(guesses, key=lambda g: g[0], reverse=True), choice)
            settled = plainly and (commands.everyday_place(choice) or commands.opens_a_chart(commands.would_do(choice)))
            site = None if settled else a_site(sorted(guesses, key=lambda g: g[0], reverse=True), choice, chart, plainly)
            name = None if site or chart else a_name(sorted(guesses, key=lambda g: g[0], reverse=True), choice)
            if site or chart or name:
                sure, choice, CLEARLY = 2, site or chart or name, True
            elif sure < 2:
                ranked = sorted(guesses, key=lambda g: g[0], reverse=True)
                choice = not plainly and about_one_you_use(ranked, choice) or listen_again(ranked) or choice
                CLEARLY = True  # that was a better check than comparing spellings, so commands.py doesn't have to
        except (ImportError, AttributeError, RuntimeError, TypeError, ValueError):  # another version of the speech library
            pass
    if how_sure and not name and begun.first and begun.first.text and begun.first.least >= FAIRLY:
        own = commands.fix_words(begun.first.text)
        if not makes_sense(choice, how_sure) and makes_sense(own, how_sure):  # "Play Zach Bryan", and Whisper made it "Please act praying"
            choice, CLEARLY, PLAIN = own, True, True
        elif begun.first.least >= -0.5 and not how_sure(choice, True) and not how_sure(own, True) and not stuck(own):  # words for Claude, and the quick one spells those better
            choice = own
    TOOK.update(deciding=time.time() - start - TOOK["listening"], checks=time.time() - asked)
    if HEARD:
        best = {}
        for score, words_ in [*(kept["guesses"] if kept else []), *guesses]:
            best[words_] = max(score, best.get(words_, -99.0))
        (kept or HEARD[-1]).update(sound=(model, encoded, len(voice), words), guesses=sorted(((score, words_) for words_, score in best.items() if words_.strip(" .?!,") and not stuck(words_)), key=lambda guess: -guess[0]))
    if stuck(choice):
        if hasattr(model, "transcribe"):
            return hear_long(model, audio)
        choice = next((text for _, text in sorted(guesses, key=lambda g: g[0], reverse=True) if not stuck(text)), re.sub(r"\b(.{2,60}?)(?:[\s,.]+\1\b)+", r"\1", choice))
    return re.sub(r"^[.\s]+", "", choice)


SETUP = HERE / "my_speed.json"  # the quickest way to run the speech model on this Mac, found by the checkup


def kept():
    try:
        found = json.loads(SETUP.read_text(encoding="utf-8"))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def keep(**what):
    with scripts.KEEPING:  # other parts of Shannon write to it too
        aside = SETUP.with_suffix(".new")
        aside.write_text(json.dumps({**kept(), **what}), encoding="utf-8")
        os.replace(aside, SETUP)


def setup(cores):
    """(what the model runs on, how it keeps its numbers, how many cores to use)."""
    known = kept()
    try:
        return known.get("device", "cpu"), str(known["kind"]), int(known["cores"])
    except (KeyError, TypeError, ValueError):
        return "cpu", "int8", cores


def alike(one, other):
    """True if both mean the same thing to Shannon, or are nearly the same words when they're for Claude."""
    does, words = commands.would_do(one), [re.sub(r"[^a-z0-9 ]", "", text.lower()) for text in (one, other)]
    return does == commands.would_do(other) and (does is not None or SequenceMatcher(None, *words).ratio() > 0.9)


def quickest(name, spoken, cores):
    """Times each way of running the model on a few clips, and keeps the best one that hears them right for next time. spoken: [(the words, the sound), ...]. Returns {what it is: seconds}."""
    times, known, heard = {}, kept(), []
    usual = ("cpu", "int8", cores)
    if "kind" in known and known.get("device", "cpu") == "cpu":  # the ways of using the processor have been compared already
        usual = setup(cores)
        ways = [usual]
    else:
        ways = [usual, ("cpu", "float32", cores), ("cpu", "float32", max(1, cores // 2)), ("cpu", "int8", cores * 2)]
    for way in dict.fromkeys([*ways, ("mps", "float16", cores)]):
        try:
            model = made(name, *way)
            warm_up(model)
            took = []
            for number, (words, clip) in enumerate(spoken * 2):
                start = time.time()
                text = (hear_short if on_the_chip(model) else hear)(model, clip, commands.how_sure)
                took.append(time.time() - start)
                if way == usual:
                    heard.append(text)
                elif not any(alike(text, other) for other in (words, heard[number])):
                    raise ValueError(f"it heard \"{text}\"")
            times[way] = min(sum(took[: len(spoken)]), sum(took[len(spoken) :])) / len(spoken)
            del model
        except Exception as reason:  # this kind of Mac or this version of the library can't do it
            if way == usual:
                raise
            times[way] = f"no, {reason}"
    best = min((way for way in times if isinstance(times[way], float)), key=times.get)
    if times[best] > 0.85 * times[usual]:  # not worth changing
        best = usual
    keep(device=best[0], kind=best[1], cores=best[2])
    return {("the graphics chip" if device == "mps" else f"{kind} on {count} cores"): took for (device, kind, count), took in times.items()}


def warm_up(model):
    """The first phrase is always the slowest, so let it be a silent one."""
    import numpy as np

    IN_USE[:], USED[0] = [model], time.time()

    try:
        hum = np.random.default_rng(1).normal(0, 0.05, SAMPLE_RATE * 2).astype("float32")
        if hasattr(model, "transcribe"):
            list(model.transcribe(hum, beam_size=1, vad_filter=False, without_timestamps=True, temperature=[0.0], max_new_tokens=4)[0])
        else:
            sound = np.pad(model.feature_extractor(hum), ((0, 0), (0, 15 * FRAMES - 2 * FRAMES - 1)))
            model.generate(model.encode(sound), [[50257, 50362]], beam_size=GUESSES, num_hypotheses=GUESSES, max_length=8)
        names.ready()
        hear(model, hum)
        if on_the_chip(model) and hasattr(model, "transcribe"):  # the part that compares short commands has its own first time
            encoded = model.encode(np.pad(model.feature_extractor(hum)[:, : 2 * FRAMES], ((0, 0), (0, 13 * FRAMES))))
            model.model.align(encoded, [50257], [[3041, 13]], [100])
    except Exception:  # not worth stopping for
        pass
