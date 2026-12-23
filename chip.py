"""Runs the speech model on your Mac's graphics chip, which is several times quicker than the processor.

It's the same model with the same numbers, so it hears the same words. It needs one free library from Apple, called mlx. Without
it, Shannon uses the processor like before.
"""

import json
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace as Bag

import numpy as np



def read(path):
    """The numbers in a CTranslate2 model file: {name: array}."""
    data = memoryview(Path(path).read_bytes())
    at = 0

    def number(kind):
        nonlocal at
        value = struct.unpack_from("<" + kind, data, at)[0]
        at += struct.calcsize(kind)
        return value

    def text():
        nonlocal at
        size = number("H")
        at += size
        return bytes(data[at - size : at - 1]).decode()

    version, spec = number("I"), text()
    if version != 6 or spec != "WhisperSpec":
        raise ValueError(f"a {spec} file, version {version}")
    number("I")
    kinds = {0: np.float32, 1: np.int8, 2: np.int16, 3: np.int32, 4: np.float16}
    found = {}
    for _ in range(number("I")):
        name, shape = text(), [number("I") for _ in range(number("B"))]
        kind, size = kinds[number("B")], number("I")
        found[name] = np.frombuffer(data[at : at + size], kind).reshape(shape)
        at += size
    return found


class Chip:
    """The model itself."""

    def __init__(self, folder, precise=False):
        import mlx.core as mx

        self.mx = mx
        mx.set_cache_limit(256 << 20)  # leave the rest of the Mac's memory alone
        self.kind = mx.float32 if precise else mx.float16
        folder = Path(folder)
        numbers, settings = read(folder / "model.bin"), json.loads((folder / "config.json").read_text(encoding="utf-8"))
        self.heads = int(numbers["encoder/num_heads"])
        self.size = numbers["decoder/embeddings/weight"].shape[1]
        self.layers = {part: sum(name.startswith(part) and name.endswith("/ffn/linear_0/bias") for name in numbers) for part in ("encoder", "decoder")}
        self.n = {}
        for name, value in numbers.items():
            if value.ndim and not name.endswith("_scale"):
                scale = numbers.get(name + "_scale")
                value = value.astype(np.float32) if scale is None else value.astype(np.float32) / scale.reshape(-1, *[1] * (value.ndim - 1))
                if "/conv" in name and value.ndim == 3:
                    value = value.transpose(0, 2, 1)
                self.n[name] = mx.array(value).astype(self.kind)
        mx.eval(self.n)
        tokens = json.loads((folder / "tokenizer.json").read_text(encoding="utf-8"))
        named = {one["content"]: one["id"] for one in tokens["added_tokens"]}
        self.end, self.start = named["<|endoftext|>"], named["<|startoftranscript|>"]
        self.nothing = named.get("<|nospeech|>", named.get("<|nocaptions|>"))
        never = np.zeros(numbers["decoder/embeddings/weight"].shape[0], "float32")
        never[[*settings["suppress_ids"], *range(self.end + 1, len(never))]] = -np.inf
        never_first = never.copy()
        never_first[settings["suppress_ids_begin"]] = -np.inf
        self.never, self.never_first = mx.array(never), mx.array(never_first)

    # ---- the layers

    def norm(self, x, name):
        return self.mx.fast.layer_norm(x, self.n[name + "/gamma"], self.n[name + "/beta"], 1e-5)

    def linear(self, x, name):
        return self.mx.addmm(self.n[name + "/bias"], x, self.n[name + "/weight"].T)

    def split(self, x):
        return x.reshape(*x.shape[:2], self.heads, -1).transpose(0, 2, 1, 3)

    def attend(self, q, k, v, name, mask=None):
        x = self.mx.fast.scaled_dot_product_attention(self.split(q), k, v, scale=(self.size // self.heads) ** -0.5, mask=mask)
        return self.linear(x.transpose(0, 2, 1, 3).reshape(*q.shape), name)

    def think(self, x, name):
        import mlx.nn as nn

        return x + self.linear(nn.gelu(self.linear(self.norm(x, name + "/layer_norm"), name + "/linear_0")), name + "/linear_1")

    def encode(self, sound):
        """The sound, as the model's own notes on it: one for every 20 milliseconds."""
        import mlx.nn as nn

        mx, n = self.mx, self.n
        x = mx.array(np.asarray(sound, "float32").T[None]).astype(self.kind)
        for name, step in (("encoder/conv1", 1), ("encoder/conv2", 2)):
            x = nn.gelu(mx.conv1d(x, n[name + "/weight"], stride=step, padding=1) + n[name + "/bias"])
        x = x + n["encoder/position_encodings/encodings"][: x.shape[1]]
        for layer in range(self.layers["encoder"]):
            name = f"encoder/layer_{layer}/self_attention"
            q, k, v = mx.split(self.linear(self.norm(x, name + "/layer_norm"), name + "/linear_0"), 3, axis=-1)
            x = x + self.attend(q, self.split(k), self.split(v), name + "/linear_1")
            x = self.think(x, f"encoder/layer_{layer}/ffn")
        x = self.norm(x, "encoder/layer_norm")
        mx.eval(x)
        return x

    def glance(self, encoded):
        """What every decoder layer looks up in the sound, worked out once."""
        both = [self.mx.split(self.linear(encoded, f"decoder/layer_{layer}/attention/linear_1"), 2, axis=-1) for layer in range(self.layers["decoder"])]
        return [(self.split(k), self.split(v)) for k, v in both]

    def decode(self, tokens, heard, before=None):
        """(what could come after each token, everything needed to go on from here)."""
        mx, n = self.mx, self.n
        tokens = mx.array(tokens)
        past = before[0][0].shape[2] if before else 0
        many, long = tokens.shape
        x = n["decoder/embeddings/weight"][tokens] + n["decoder/position_encodings/encodings"][past : past + long]
        mask = mx.triu(mx.full((long, long), -mx.inf), 1).astype(self.kind) if long > 1 else None
        after = []
        for layer in range(self.layers["decoder"]):
            name = f"decoder/layer_{layer}/self_attention"
            q, k, v = mx.split(self.linear(self.norm(x, name + "/layer_norm"), name + "/linear_0"), 3, axis=-1)
            k, v = self.split(k), self.split(v)
            if before:
                k, v = (mx.concatenate([old, new], axis=2) for old, new in zip(before[layer], (k, v)))
            after.append((k, v))
            x = x + self.attend(q, k, v, name + "/linear_1", mask)
            name = f"decoder/layer_{layer}/attention"
            k, v = heard[layer]
            if k.shape[0] != many:
                k, v = (mx.broadcast_to(one, (many, *one.shape[1:])) for one in (k, v))
            x = x + self.attend(self.linear(self.norm(x, name + "/layer_norm"), name + "/linear_0"), k, v, name + "/linear_2")
            x = self.think(x, f"decoder/layer_{layer}/ffn")
        return self.norm(x, "decoder/layer_norm"), after

    def chances(self, x, never=None):
        """How likely each word is to come next: the log of its probability."""
        scores = (x @ self.n["decoder/embeddings/weight"].T).astype(self.mx.float32)
        if never is not None:
            scores = scores + never
        return scores - self.mx.logsumexp(scores, axis=-1, keepdims=True)

    # ---- what ears.py asks for

    def generate(self, encoded, prompts, beam_size=5, num_hypotheses=1, max_length=448, **_):
        """The likeliest things you said, best first, the same way CTranslate2 looks for them."""
        mx = self.mx
        prompt, heard = list(prompts[0]), self.glance(encoded)
        x, before = self.decode([prompt], heard)
        quiet = mx.exp(self.chances(x[0, prompt.index(self.start)])[self.nothing])
        out = self.chances(x[:, -1], self.never_first)
        mx.eval(out, quiet, before)
        so_far, totals, done = [[]], np.zeros(1, "float32"), []
        many = 2 * beam_size
        for step in range(max_length - len(prompt)):
            scores = np.array(out) + totals[:, None]
            flat = scores.ravel()
            best = np.argpartition(flat, -many)[-many:]
            best = best[np.argsort(-flat[best], kind="stable")]
            if not np.isfinite(flat[best[0]]):
                raise ArithmeticError("the numbers came out wrong")
            options = [(float(flat[one]), int(one // scores.shape[1]), int(one % scores.shape[1])) for one in best]
            last, kept, spare = step + 1 == max_length - len(prompt), [], options[beam_size:]
            for total, source, token in options[:beam_size]:
                if token == self.end or last:
                    words = so_far[source] + ([] if token == self.end else [token])
                    done.append((total / max(1, len(words)), words))
                    after = next((one for one in spare if one[2] != self.end), None)
                    if after:
                        spare = spare[spare.index(after) + 1 :]
                        kept.append(after)
                else:
                    kept.append((total, source, token))
            if len(done) >= beam_size or last or not kept:
                break
            so_far = [so_far[source] + [token] for _, source, token in kept]
            totals = np.array([total for total, _, _ in kept], "float32")
            order = mx.array([source for _, source, _ in kept])
            before = [(k[order], v[order]) for k, v in before]
            x, before = self.decode([[token] for _, _, token in kept], heard, before)
            out = self.chances(x[:, -1], self.never)
            mx.eval(out, before)
        done = sorted(done, key=lambda one: -one[0])[:num_hypotheses]
        return [Bag(sequences_ids=[words for _, words in done], scores=[score for score, _ in done], no_speech_prob=float(quiet))]

    def fit(self, encoded, start, texts, kept):
        """How likely each word of each text is, given the first part of the sound."""
        mx = self.mx
        encoded = encoded[:, :kept]
        long = max(map(len, texts))
        rows = [[*start, *text, *[self.end] * (long - len(text))] for text in texts]
        x, _ = self.decode(rows, self.glance(encoded))
        only_words = mx.array(np.where(np.arange(self.n["decoder/embeddings/weight"].shape[0]) < self.end, 0, -np.inf).astype("float32"))
        scores = self.chances(x[:, len(start) - 1 : -1], only_words)
        wanted = mx.array([[*text, *[0] * (long - len(text))] for text in texts])
        scores = np.array(mx.take_along_axis(scores, wanted[:, :, None], axis=2)[:, :, 0])
        return [[float(one) for one in row[: len(text)]] for row, text in zip(scores, texts)]


class Model:
    """Stands in for faster_whisper's WhisperModel: the parts of it that ears.py uses."""

    is_multilingual = False
    max_length = 448

    def __init__(self, folder, precise=False):
        from faster_whisper import WhisperModel
        from faster_whisper.feature_extractor import FeatureExtractor
        from tokenizers import Tokenizer

        self.model = self
        self.one_at_a_time = ThreadPoolExecutor(1)  # the chip takes its orders from a single thread
        self.chip = self.ask(Chip, folder, precise)
        self.feature_extractor = FeatureExtractor()
        self.hf_tokenizer = Tokenizer.from_file(str(Path(folder) / "tokenizer.json"))
        self.get_prompt = lambda *args, **more: WhisperModel.get_prompt(self, *args, **more)

    def ask(self, what, *args, **more):
        return self.one_at_a_time.submit(what, *args, **more).result()

    def encode(self, sound):
        return self.ask(self.chip.encode, sound)

    def generate(self, *args, **more):
        return self.ask(self.chip.generate, *args, **more)

    def fit(self, *args):
        return self.ask(self.chip.fit, *args)


def load(name):
    """The model called this, ready to use on the graphics chip. Fails if this computer can't do that."""
    import mlx.core as mx
    from faster_whisper.utils import download_model

    if not mx.metal.is_available():
        raise RuntimeError("this computer has no graphics chip that mlx can use")
    folder = name
    if not Path(name).is_dir():
        try:
            folder = download_model(name, local_files_only=True)  # no need to ask the internet every time
        except Exception:
            folder = download_model(name)
    model = Model(folder)
    model.generate(model.encode(np.zeros((80, 1500), "float32")), [[model.chip.start]], beam_size=5, max_length=6)  # fails here if it's going to
    return model
