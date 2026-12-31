"""The quick ear. It has your words in about a third of a second, while the careful one (Whisper, in ears.py) is still listening.

It's NVIDIA's Parakeet, run on your Mac's processor by a free library called sherpa-onnx, so both can work at the same time. When it's sure
of every word and Shannon knows what they mean, that's that. Otherwise its words go in with Whisper's guesses, and the best one wins.
"""

import hashlib
import json
import sys
import tarfile
import threading
import time
import urllib.request
from collections import namedtuple
from pathlib import Path

import scripts

KEPT = globals()  # these survive when Shannon picks up new versions of its files
HERE = Path(__file__).resolve().parent
FOLDER = HERE / "my_ears"
WHERE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8.tar.bz2"
PRINT = "32138e576b4f074155bb3c51f3a7c242c741948b5fce2c6e670cfbf43ccd4775"  # the download's fingerprint, so nothing else gets in
PARTS = {"encoder.int8.onnx": 42502569, "encoder.int8.weights": 609820416, "decoder.int8.onnx": 7257753, "joiner.int8.onnx": 1739080, "tokens.txt": 9384, "bpe.vocab": 12441}
SIZE = 480  # megabytes to download
EAR = KEPT.get("EAR")  # the model, once it's loaded
ONE_AT_A_TIME = KEPT.get("ONE_AT_A_TIME") or threading.Lock()
NAMES = KEPT.get("NAMES", [""])  # what it's told to expect
PUSH = 2.0  # how much it leans towards those names
Heard = namedtuple("Heard", "text least")  # least: how sure it was of the word it was least sure of, 0 for certain and lower for less


def here():
    """True once all of it is in the my_ears folder."""
    return all((FOLDER / name).is_file() and (FOLDER / name).stat().st_size == size for name, size in PARTS.items())


def load(cores=4):
    """Gets it ready. False when it isn't on this computer."""
    global EAR
    if not here():
        return False
    try:
        import sherpa_onnx

        EAR = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=str(FOLDER / "encoder.int8.onnx"), decoder=str(FOLDER / "decoder.int8.onnx"), joiner=str(FOLDER / "joiner.int8.onnx"), tokens=str(FOLDER / "tokens.txt"),
            num_threads=max(1, min(cores or 2, 4)), model_type="nemo_transducer", decoding_method="modified_beam_search", max_active_paths=4, hotwords_score=PUSH, modeling_unit="bpe", bpe_vocab=str(FOLDER / "bpe.vocab"))
        import numpy as np

        for _ in range(2):  # the first time is always the slowest
            hear(np.random.default_rng(1).normal(0, 0.01, 32000).astype("float32"))
        return True
    except Exception as reason:
        EAR = None
        print(f"The quick ear didn't start: {reason}")
        return False


def expect(names):
    """Names it should be ready for: yours, the apps you have, the charts you use. It can only be told about ones it can spell."""
    good = [name for name in dict.fromkeys(" ".join(str(name).split()) for name in names) if 1 < len(name) <= 40 and all(letter.isascii() and (letter.isalnum() or letter in " '.-") for letter in name)]
    NAMES[0] = "/".join(good[:900])


def hear(audio, expecting=False):
    """Heard(your words, how sure it was of the least sure one), or None. expecting: lean towards the names it knows."""
    if EAR is None or not len(audio):
        return None
    try:
        with ONE_AT_A_TIME:
            stream = EAR.create_stream(hotwords=NAMES[0]) if expecting and NAMES[0] else EAR.create_stream()
            stream.accept_waveform(16000, audio)
            EAR.decode_stream(stream)
            found = stream.result
        text = found.text.strip()
        sure = [float(chance) for chance, piece in zip(found.ys_log_probs, found.tokens) if any(letter.isalnum() for letter in piece)]
        return Heard(text, min(sure)) if text and sure else Heard("", 0.0)
    except Exception as reason:
        print(f"The quick ear tripped: {reason}")
        return None


# ---------------------------------------------------------------- getting it


def fetch(progress=lambda share: None):
    """Downloads it into my_ears, checks it's the real thing, and unpacks it. Raises when something's off."""
    FOLDER.mkdir(exist_ok=True)
    packed, seen, done = FOLDER / "download.part", hashlib.sha256(), 0
    with urllib.request.urlopen(WHERE, timeout=60) as page, open(packed, "wb") as file:
        whole = int(page.headers.get("Content-Length") or SIZE * 1_000_000)
        while True:
            piece = page.read(1 << 20)
            if not piece:
                break
            file.write(piece)
            seen.update(piece)
            done += len(piece)
            progress(done / whole)
    try:
        if seen.hexdigest() != PRINT:
            raise ValueError("what came down isn't the file it should be, so I threw it away")
        with tarfile.open(packed, "r:bz2") as inside:
            for one in inside:
                name = one.name.rsplit("/", 1)[-1]
                if one.isfile() and name in PARTS:  # only these, and only into this folder
                    with inside.extractfile(one) as part, open(FOLDER / name, "wb") as file:
                        for piece in iter(lambda: part.read(1 << 20), b""):
                            file.write(piece)
    finally:
        packed.unlink()
    if not here():
        raise ValueError("part of it is missing")


def library():
    """True when sherpa-onnx is installed here, adding it if it isn't (about 20 MB)."""
    def works():
        return scripts.command([sys.executable, "-c", "import sherpa_onnx"], seconds=60, capture_output=True).returncode == 0

    if works():
        return ""
    added = scripts.command([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--only-binary", ":all:", "sherpa-onnx"], seconds=900, capture_output=True, text=True)
    return "" if works() else (added.stderr.strip().splitlines() or ["it's in, but it doesn't run here"])[-1]


def compare(spoken, usual, alike):
    """Has it hear a few clips, to see if it's worth using here. spoken: [(the words, the sound)]. usual: how long the careful one took for each. Returns (is it, how long it took, how long the careful one took, what it got wrong)."""
    took, wrong = [], []
    for words, sound in spoken:
        start = time.time()
        heard = hear(sound)
        took.append(time.time() - start)
        if not heard or not alike(words, heard.text):
            wrong.append(f"{words} -> {heard.text if heard else 'nothing'}")
    mine, theirs = sum(took) / max(1, len(took)), sum(usual) / max(1, len(usual))
    return bool(spoken) and len(wrong) <= len(spoken) // 4 and mine < 0.8 * theirs, mine, theirs, wrong


def settings():
    try:
        return json.loads((HERE / "my_speed.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
