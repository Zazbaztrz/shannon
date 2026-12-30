"""What else it could have been. When she gets one wrong, one word puts it right.

    You: "Open NerdWallet"    She heard "Open nerd bullet", and looked that up.
    You: "No"                 Which one?  1  Open NerdWallet    2  Open Nerd Ballet    Say the number, or say it again.
    You: "One"                She opens it, and knows it next time.

The same list comes up when you say the same thing twice and it comes out the same. And when she went ahead without being sure, a short
version of it shows for a few seconds: "Not it? 1  Open NerdWallet". The list is made of what both ears thought they heard, and of the names
she knows that sound like it. It's only ever a list: nothing on it happens until you pick it.
"""

import json
import re
import time

import commands
import controls
import lessons
import names
import sounds

KEPT = globals()  # these survive when Shannon picks up new versions of its files
HINT = KEPT.get("HINT", {})  # the short list that's up after something she wasn't sure of: its options, what they're about, and until when
MOST = 3
SOUND = 60  # how much to go by how it sounds on paper, next to how well the recording fits it
ALIKE, WORSE = 0.36, 8  # what a hint may say: how different it can sound on paper, and how much worse the recording can fit it than what she heard
ONCE = {"url", "urls", "app", "folder", "file", "note", "call", "text", "event", "part", "press", "click"}  # doing one of these twice in a row makes no sense, so saying it twice means it wasn't right
TWICE = 0.4  # how different it can sound and still be the same thing said again
SHOWN = 9  # seconds a hint stays up
COUNTS = 20  # seconds a hint's numbers go on counting
ONE = {"one": 1, "won": 1, "wan": 1, "1": 1, "first": 1, "1st": 1, "two": 2, "to": 2, "too": 2, "tu": 2, "2": 2, "second": 2, "2nd": 2, "three": 3, "tree": 3, "free": 3, "3": 3, "third": 3, "3rd": 3, "four": 4, "for": 4, "4": 4, "fourth": 4, "last": -1}
BARE = re.compile(r"(?:(?:it's|its|i (?:meant|want|said)|go with|the answer is|open|do|yeah|yes|ok|okay)[\s,]+)*(?:number |option |choice |#)?(?P<n>one|won|wan|1|two|to|too|tu|2|three|tree|free|3|four|4)(?:[\s,]+(?:please|shannon|thanks))*", re.I)
NTH = re.compile(r"(?:(?:it's|its|i (?:meant|want|said)|go with|yeah|yes|no|ok|okay)[\s,]+)*the (?P<n>first|second|third|fourth|last|1st|2nd|3rd|4th)(?: (?:one|option|choice))?(?:[\s,]+(?:please|shannon|thanks))*", re.I)
NONE = re.compile(r"(?:(?:no|nope|nah)[\s,]+)*(?:none(?: of (?:those|them|these|the above))?|neither(?: (?:one|of (?:those|them|these)))?|not (?:any|one) of (?:those|them|these)|something else|no)(?:[\s,.]+(?:shannon|sorry|please))*", re.I)


PLAIN = set("open go to pull up show me a an the of for on in chart charts graph site page app one it that this look search find play".split())  # these are in all of them


def comes_to(action):
    """What it does, as words that can be compared. Two ways of saying the same thing come to the same."""
    return re.sub(r"\d{10}\.\d+", "", json.dumps(action, default=str)).lower()


def written(words):
    """How it looks on the list: "Open NerdWallet"."""
    words = re.sub(r"\s+", " ", words).strip(" .?!,")
    return words[:1].upper() + words[1:]


def letters(words):
    """What's left without spaces, dots, capitals and little words: "Trend Tech" and "TrendTech" are the same thing written twice."""
    import voice_test

    words = re.sub(r"\b(?:the|a|an|that|this|some|please)\b", "", voice_test.in_digits(words.lower()).replace("%", " percent"))
    return re.sub(r"[^a-z0-9]", "", words)


def could_be(said, done, guesses=(), without=()):
    """Everything else it could have been: [(how far off it sounds, the words)]. Whole requests that would do something else than what was done, each only once."""
    heard = list(dict.fromkeys([commands.fix_words(words) for _, words in guesses] or [said]))[:8]
    best = max((score for score, _ in guesses), default=0.0)
    not_these, written_before, found = {comes_to(done), *without}, {letters(said)}, {}

    def add(away, words):
        plain = letters(words)
        if plain in written_before and plain not in {letters(one) for _, one in found.values()}:
            return
        action = commands.would_do(words)
        what = comes_to(action)
        if action and action[0] not in ("refuse", "leave it", "nothing yet") and what not in not_these and away < found.get(what, (99,))[0]:
            written_before.add(plain)
            found[what] = away, written(words)

    for place, words in enumerate(heard):
        score = next((score for score, guess in guesses if commands.fix_words(guess) == words), best)
        add(min(0.35, 0.25 * (best - score)) + 0.01 * place, words)
    texts = heard[:5]
    for away, phrase, _ in commands.near_sites(texts, said, known=True):
        add(0.06 + away, phrase)
    for away, phrase, _, yours in commands.near_charts(texts, said)[1]:
        add(0.06 + away - 0.03 * bool(yours), phrase)
    for away, phrase in commands.charts_like(said):
        add(0.06 + away, phrase)
    if commands.names_something(said):
        for away, phrase, _, lean in names.near(texts, said, unsure=bool(guesses))[:8]:
            add(0.06 + away - 0.01 * lean, phrase)
    if guesses and len(said.split()) <= 4:
        for away, phrase in commands.near_commands(texts):
            add(0.08 + away, phrase)
    return sorted(found.values())


def others(said, done, guesses=(), most=MOST, without=(), fits=None, near=False):
    """Up to three other things it could have been, likeliest first.

    guesses: [(score, words)], likeliest first, from ears.what_else. without: what was turned down already. fits(phrases): how well each fits the recording, from ears.how_well.
    near: only the ones it could really have been, for a hint you didn't ask for."""
    found = could_be(said, done, guesses, without)
    scores = fits([said, *(words for _, words in found)]) if fits and found else []
    if len(scores) != len(found) + 1:
        return [] if near else [words for _, words in found[:most]]
    ranked = sorted(zip(scores[1:], found), key=lambda each: each[1][0] * SOUND - each[0])
    return [words for score, (away, words) in ranked if not near or away <= ALIKE and score >= scores[0] - WORSE][:most]


def listed(options):
    return [f"{number}  {words}" for number, words in enumerate(options, 1)]


def question(options, first=""):
    """The list, the way it's shown."""
    return "\n".join([(first + " " if first else "") + ("Did you mean this?" if len(options) == 1 else "Which one?"), *listed(options), "Say the number, or say it again another way."])


def pick(said, options, asked=True):
    """The option you picked, or "". asked=False is after a hint, and then only a bare number counts: "the second one" could be a search result."""
    words = re.sub(r"\s+", " ", said.replace("\u2019", "'")).strip(" ,.?!")
    match = BARE.fullmatch(words) or asked and NTH.fullmatch(words)
    if match:
        number = ONE[match["n"].lower()]
        return options[-1] if number == -1 else options[number - 1] if number <= len(options) else ""
    if not asked:
        return ""
    if len(options) == 1 and re.fullmatch(r"(?:(?:yes|yeah|yep|yup|correct|right|exactly|sure|that's (?:it|right|the one)|that one)[\s,.!]*)+", words, re.I):
        return options[0]
    plain = commands.norm(re.sub(r"^(?:the |i (?:said|meant) )|(?: one)$", "", words, flags=re.I))
    named = [] if set(plain.split()) <= PLAIN else [option for option in options if plain and (plain == commands.norm(option) or len(plain) > 2 and re.search(rf"(?<!\w){re.escape(plain)}(?!\w)", commands.norm(option)))]
    return named[0] if len(named) == 1 else ""


def the_same_again(action, last, sure):
    """True when you've just said the same thing again, it's already done and still in front of you. Then it probably wasn't what you said.

    last: (when, what you said, what was done). sure: both times it was plain what you said, so you do want it again."""
    if not last or sure or time.time() - last[0] > 45 or action[0] not in ONCE or comes_to(action) != comes_to(last[2]):
        return False
    page = action[1] if action[0] == "url" else action[1][-1] if action[0] == "urls" else ""
    return not page or commands.links_host(str(page)) == commands.links_host(controls.FRONT.get("page") or "")


def again(said, before):
    """True when this sounds like the last thing you said, and it came out different: "Open nerd ballet" after "Open nerd bullet"."""
    one, other = sounds.sounds(said), sounds.sounds(before)
    return letters(said) != letters(before) and sounds.distance(one, other, 99) <= TWICE * max(len(one), len(other), 1)


def hint(about, options):
    """Puts the short list up, after something she did without being sure. What it says, or ""."""
    HINT.clear()
    if not options:
        return ""
    HINT.update(options=options, about=about, until=time.time() + COUNTS)
    return "\n".join(["Not it?", *listed(options)])


def hinted(said):
    """(the option you picked, what it was about) when that's what you just did, or None."""
    if not HINT or time.time() > HINT["until"] or controls.NUMBERS or controls.CLAUDE_APP.search(controls.FRONT.get("app") or ""):
        HINT.clear()
        return None
    option = pick(said, HINT["options"], asked=False)
    return (option, HINT["about"]) if option else None


def the_difference(heard, meant):
    """("nerd bullet", "NerdWallet") for "Open nerd bullet" and "Open NerdWallet", or None when they have nothing around it in common."""
    a, b = ([word.strip(".,!?;:\"\u201c\u201d()") for word in words.split()] for words in (heard, meant))
    start = 0
    while start < min(len(a), len(b)) and a[start].lower() == b[start].lower():
        start += 1
    end = 0
    while end < min(len(a), len(b)) - start and a[-1 - end].lower() == b[-1 - end].lower():
        end += 1
    one, other = " ".join(a[start : len(a) - end]), " ".join(b[start : len(b) - end])
    return (one, other) if one and other and (start or end) and len(one.split()) <= 4 and len(other.split()) <= 4 else None


def remember(heard, meant):
    """You picked it, so next time it's right from the start."""
    lessons.you_meant(heard, meant)
    pair = the_difference(heard, meant)
    if pair and lessons.away(*pair) <= 0.5:
        lessons.correct(*pair)
