"""Finds the name you meant when the speech model heard something close: "Fred Mayer" -> Fred Meyer, "Launchamp" -> Longchamp.

Names are turned into a rough spelling of their sounds, then compared letter by letter. Swapping two
similar sounds (p and b, m and n, any two vowels) costs less than swapping two different ones.
"""

import re
import unicodedata
from functools import lru_cache

SPELLINGS = [(re.compile(old), new) for old, new in (
    ("zach", "zak"), ("tion", "Sin"), ("sch", "sk"), ("tch", "C"), ("dge", "J"), ("igh", "i"), ("ph", "f"), ("gh", "g"), ("kn", "n"), ("wr", "r"), ("ck", "k"), ("qu", "kw"), ("x", "ks"),
    ("ch", "C"), ("sh", "S"), ("th", "T"), ("wh", "w"), ("mb$", "m"), ("ps", "s"),
    (r"c(?=[eiy])", "s"), ("[cq]", "k"), ("z", "s"), ("v", "f"), ("d", "t"), ("b", "p"),
    (r"(?<=[^aeiou])e$", ""), (r"^y(?=[aeiou])", "Y"), (r"(?<!^)h", ""), (r"(?<!^)w(?![aeiou])", "u"),
)]
VOWELS = "aio"
SIMILAR = {frozenset(pair) for pair in "pf tT kg sS mn lr CS CJ gJ sT fT tk pk kh wo Yi tJ tC nl rw SJ sC".split()}


@lru_cache(maxsize=8192)
def sounds(text):
    """"Palantir" and "palanteer" both become "palantir"."""
    text = unicodedata.normalize("NFKD", text).lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9]", "", text)
    for old, new in SPELLINGS:
        text = old.sub(new, text)
    text = re.sub(r"[aeiouy]+", lambda m: "a" if m[0][0] == "a" else "i" if m[0][0] in "eiy" else "o", text)
    return re.sub(r"(.)\1+", r"\1", text)


def swap(a, b):
    if a == b:
        return 0
    if a in VOWELS or b in VOWELS:
        return 0.35 if a in VOWELS and b in VOWELS else 1.1
    return 0.5 if frozenset((a, b)) in SIMILAR else 1


SWAP = {(a, b): swap(a, b) for a in "aiopftTkgsSmnlrCJwYhj0123456789" for b in "aiopftTkgsSmnlrCJwYhj0123456789"}
DROP = {c: 0.55 if c in VOWELS else 0.9 for c in "aiopftTkgsSmnlrCJwYhj0123456789"}


def distance(a, b, limit):
    row = [0]
    for c in b:
        row.append(row[-1] + DROP.get(c, 0.9))
    for x in a:
        gone, new = DROP.get(x, 0.9), [row[0] + DROP.get(x, 0.9)]
        for j, y in enumerate(b):
            new.append(min(row[j] + SWAP.get((x, y), 1), row[j + 1] + gone, new[j] + DROP.get(y, 0.9)))
        row = new
        if min(row) > limit:
            return limit + 1
    return row[-1]


class Names:
    """A list of names to match by sound. names: {what you'd say: what it means}; famous meanings win close calls."""

    def __init__(self, names, famous=()):
        self.names, self.famous, self.ready = names, set(famous), None
        self.closest = lru_cache(maxsize=4096)(self._closest)

    def _closest(self, heard):
        """(meaning, how close from 0 to 1, lead over the next best)."""
        if self.ready is None:
            self.ready = [(sounds(name), meaning) for name, meaning in self.names.items() if len(name.replace(" ", "")) >= 3]
        said = sounds(heard)
        if len(said) < 3:
            return None, 0, 0
        best, second, choice = 0, 0, None
        for name, meaning in self.ready:
            longest = max(len(said), len(name))
            if abs(len(said) - len(name)) > max(2, longest * 0.4):
                continue
            away = distance(said, name, longest * 0.3)
            if away > longest * 0.3:
                continue
            score = 1 - away / longest + (0.03 if meaning in self.famous else 0)
            if meaning == choice:
                best = max(best, score)
            elif score > best:
                best, second, choice = score, best, meaning
            elif score > second:
                second = score
        return choice, best, best - second

    def match(self, heard, sure=0.82, unsure=0.9, gap=0.08):
        """The meaning, or None. Heard with a capital letter needs a score of `sure`, without one `unsure`."""
        choice, best, lead = self.closest(heard)
        return choice if best >= (sure if heard[:1].isupper() else unsure) and lead >= (gap if best < 0.97 else 0.02) else None
