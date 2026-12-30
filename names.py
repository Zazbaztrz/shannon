"""Finds the name you meant by how it sounds: "look up Howard Mars memos" could be Howard Marks, and "play Zack Bryant" Zach Bryan.

These are only suggestions. ears.py asks the recording which one fits, and goes with it only when it fits well enough. The names themselves are in known_names.py.
"""

import re
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache

import known_names
import people
import shop_names
import sounds
import terms

MOST = 12  # how many are worth asking the recording about
FAR, NEAR, SAME = 0.36, 0.12, 0.06  # how different it can sound, from 0 to 1; when what was heard is all everyday words; and when it's just the same name spelled another way
LONGEST = 6  # words in a name
LETTER = 0.02  # how much each sound that was matched counts for
UNSURE = -0.25  # under this the speech model wasn't sure of what it heard
SOUND = 20  # how much to go by how it sounds on paper, next to how well the recording fits it
SITES = r"(?:youtube|google|spotify|amazon|ebay|etsy|walmart|target|costco|best buy|home depot|lowe'?s|nordstrom|nike|dick'?s|linkedin|reddit|twitter|instagram|tik ?tok|facebook|zillow|yelp|netflix|hulu|wikipedia|the web|the internet|online|[A-Z][\w.']+)"
ASKING = re.compile(  # the sentences a name goes in
    rf"^{terms.SO}(?:(?:look(?:ing)?|search(?:ing)?) (?:up|for|at)|lookup|search(?: {SITES})?(?: for| and find)?|(?:look|check)(?: on)? {SITES} for|google|find(?: me| out)?|show me|pull up|bring up|get me|play(?: me)?|put on|throw on|queue(?: up)?|listen to|watch|hear|shuffle|"
    r"who(?:'s|s| is| was| are| were| won| plays?| owns?| wrote| sings| made)|what(?:'s|s| is| are| was| were| does| do| did| time (?:is|are|do|does))|where(?:'s|s| is| was| are| can i (?:find|get|buy))|when(?:'s|s| is| was| are| do| does| did)|why (?:is|was|are|do|does|did)|"
    r"how (?:old|tall|rich|much|far(?: away)?|long|big|high|deep|good|fast|hot|cold|many \w+)? ?(?:is|are|was|were|do|does|did|to|can|would|away)|tell me|teach me|explain|define|read|learn|(?:get |give |show )?(?:me )?(?:the )?directions to|navigate to|take me to|drive to|(?:book|buy|order|shop for|price|compare)|"
    r"(?:the )?(?:weather|forecast|flights?|hotels?|pictures?|photos?|videos?|news|songs?|highlights|recipes?|tickets?|reviews?)(?= ))[\s,]+", re.I)
GARBLED = [(re.compile(heard + r"\b[\s,]*", re.I), meant) for heard, meant in (  # what the start of one gets heard as: "they killed Tony" was "play Kill Tony"
    (r"^(?:look ?outs?|look ?at(?: the)?|look ?ups?(?: (?:for|and|a|of))?|look of|look a|looka|luka|luke up|lock up|hook up|cook up|look(?= \w+ \w+\W*$))", "Look up "),
    (r"^(?:they|please|clay|playing|plate|place|blame|lay|pray|plea|late|lake|way|plays?|hey|fly|pay)", "Play "),
    (r"^(?:finally|find (?:meat|mi|my|the|them|mere|knee|me(?: at| as| a| it| on| in)?)|fine me|findme|fight me|find)", "Find me "),
    (r"^(?:who'?s|whose|who was|hoo is|huge)", "Who is "),
    (r"^(?:(?:search(?:ing)?|sarch|serch|church|surge|such|starch|touch)(?: (?:a|you|the|for|your))?[\s,]*(?:youtube|you tube|tube|itube|i tube|u tube|utube)|\w+itube)(?: for| four)?", "Search YouTube for "),
    (r"^(?:search(?:ing)?|sarch|serch|church|surge|such|starch|touch)[\s,]+(?:amazon|a mason|am a son|hamazon|a missing|emma's on)(?: for| four)?", "Search Amazon for "),
)]
STARTS = re.compile(r"\b(?:of|for|in|to|at|by|from|near|about|on|with|called|named|like|versus|vs\.?|and|or|is|are|was|were|does|did|do|make|cook|around|between|the|a|an|some|any|new|latest|my|you|i|podcast|song|album|movie|film|show|series|book|game|video|episode|band|singer|golfer|actor)\s+", re.I)
SKIP = re.compile(  # a name doesn't start or end with one of these
    r"^(?:the|a|an|of|for|in|to|at|by|from|near|about|on|with|and|or|is|are|was|were|does|do|did|me|my|you|i|it|this|that|some|any|how|what|who|where|when|why|pictures?|photos?|images?|videos?|clips?|songs?|music|news|weather|forecast|flights?|hotels?|restaurants?|recipes?|"
    r"tickets?|directions|maps?|trailers?|reviews?|podcasts?|episodes?|albums?|movies?|highlights|scores?|schedules?|prices?|wineries|packages|near|best|good|cheap|today|tonight|tomorrow|yesterday|please)$", re.I)
LITTLE = people.LITTLE | set("""to do does did be been being am as at so too also than then them there here just only very much many more most less few lot every each both all none no yes not now again still ever never always up down out off over under into onto through
    between around before after during while because since until about against without within along across behind beside i'm i'll it's that's what's who's don't doesn't can't won't isn't one two three four five six seven eight nine ten first second third last next other another same different old big small
    long short high low right left good bad great best better worst nice easy hard fast slow cheap free full empty open closed way thing things something anything nothing everything someone anyone everyone day days week weeks month months year years time times today tonight tomorrow yesterday
    dosage merch wiki bio stats lyrics internship internships speech speeches quarterback coach roster tryouts swing vs versus instagram twitter tiktok linkedin youtube spotify amazon tracklist soundtrack remix acoustic instrumental karaoke cast sequel prequel season seasons finale""".split())
KINDS = ("PEOPLE", "MUSIC", "WATCH", "PLACES", "TEAMS", "FOOD", "MEDICINE", "THINGS", "GAMES", "EVENTS", "ANIMALS", "TOPICS", "LATELY")
WANTS = [(re.compile(sentence, re.I), kinds) for sentence, kinds in (  # what kind of name each kind of sentence is after
    (r"\b(?:dosage|dose|side effects|milligrams|mg|prescription)\b", {"MEDICINE"}),
    (r"\b(?:recipes?|how (?:do (?:you|i)|to) (?:make|cook|bake))\b", {"FOOD"}),
    (r"\b(?:scores?|standings|roster|schedule|line ?up|injury report|depth chart)\b|^(?:when|who|what time|what channel|did|are|is)\b.*\b(?:plays?|playing|win|won|lose|lost|game)\b", {"TEAMS", "EVENTS"}),
    (r"\b(?:directions|how far|weather|forecast|hotels?|flights?|maps? of|airbnbs?|restaurants? in|things to do in|beaches in|drive to|navigate to)\b", {"PLACES"}),
    (r"^(?:who(?:'s|s| is| was)|how (?:old|tall|rich) (?:is|was))\b", {"PEOPLE", "MUSIC"}),
    (rf"\bsearch (?:amazon|ebay|etsy|walmart|target|costco|best buy|home depot|lowe'?s|nordstrom|nike|dick'?s)\b|\b(?:buy|order|shop for|how much (?:is|are|does)|price of)\b", {"THINGS", "MEDICINE", "FOOD", "GAMES"}),
    (r"^(?:play|put on|listen to|queue|shuffle|throw on)\b", {"MUSIC", "WATCH", "PEOPLE"}),
    (r"^watch\b|\b(?:trailer|cast of|season \w+|episode)\b", {"WATCH", "TEAMS", "PEOPLE"}),
    (r"\byoutube\b", {"PEOPLE", "WATCH", "MUSIC", "GAMES", "TEAMS", "TOPICS", "EVENTS"}),
)]
LEAN, LEFT_OVER = 3, 2  # how much to lean towards the kind of name that goes with the sentence, and away from one that leaves words over
ALPHABET = "aiopftTkgsSmnlrCJwYhj0123456789"
CODE = {letter: place for place, letter in enumerate(ALPHABET, 1)}
READY = {}  # the names, ready to be compared all at once


SAID = {  # said differently from how they're written
    "Albuquerque": "albukerky", "Worcestershire sauce": "wooster shire sauce", "Des Moines": "de moyn", "Boise": "boysee", "Tucson": "toosahn", "Spokane": "spo can", "La Jolla": "la hoya", "Louisville": "looavil", "Illinois": "ilinoy", "Arkansas": "arkensaw", "Yosemite": "yo semitee",
    "Coeur d'Alene": "corda lane", "Mackinac Island": "mackinaw island", "Versailles": "ver sigh", "Marseille": "marsay", "Reykjavik": "rake a vik", "Edinburgh": "edinburo", "Cinque Terre": "chinkwa terra|sink tear|sink terra|sync tear", "St. Barts": "saint barts|saint parts|sane parts|and parts|absent parts", "St. Lucia": "saint lucia|saint loosha", "Aswath Damodaran": "a swath damo daran|a swat then a tehran|a sweat dammit aaron", "Zendaya": "zen day a|sendia|sandhya", "Oaxaca": "wahaka", "Jalapeno": "hala peno", "Schitt's Creek": "shits creek",
    "Hermes": "air mez", "Hermes Birkin": "air mez berkin", "Givenchy": "jivonshee", "Louis Vuitton": "looey vitton", "Yves Saint Laurent": "eve san loron", "Loewe": "lo ev ay", "Porsche": "porsha", "Porsche Cayenne": "porsha kai enn", "Porsche Macan": "porsha ma con", "Porsche Taycan": "porsha tie con",
    "Hyundai Ioniq 5": "hun day ionic five", "Koenigsegg": "ko nig zeg", "Lucchese": "lu kay zee", "Arc'teryx": "arc terrix", "Wusthof": "vust hoff", "Miele": "meela", "Breitling": "bright ling", "Audemars Piguet": "odemar pigay", "Patek Philippe": "patek fileep", "Loro Piana": "loro peeana",
    "gnocchi": "nyokee", "bruschetta": "broo sketta", "charcuterie board": "shar kootery board", "pho": "fuh", "gyro": "yee ro", "acai bowl": "ah sigh ee bowl", "acai bowls": "ah sigh ee bowls", "quinoa": "keen wa", "coq au vin": "coke oh van", "beef bourguignon": "beef boor geen yon",
    "ratatouille": "rata too ee", "tzatziki": "tsa zeekee", "Lagavulin": "laga voolin", "Laphroaig": "la froyg", "Glenfiddich": "glen fiddick", "Michelob Ultra": "mickelob ultra", "Moet": "mo ett", "La Roche-Posay": "la rosh pozay", "CeraVe": "sara vay", "Xarelto": "za relto", "Zyrtec": "zer tek",
    "Wegovy": "we go vee", "Mounjaro": "mun jaro", "semaglutide": "semma glu tide", "tirzepatide": "ter zepa tide", "acetaminophen": "a seeta minifen", "Schrodinger's cat": "shrodingers cat", "Nietzsche": "neecha", "zucchini bread": "zoo keeny bread", "Friedrich Nietzsche": "freedrick neecha", "Goethe": "gurta", "Socrates": "sockra tees",
    "Epictetus": "epic tee tus", "Dvorak": "de vor jock", "Pyotr Tchaikovsky": "chai koff skee", "Frederic Chopin": "show pan", "Johann Sebastian Bach": "bock", "Claude Debussy": "de byoo see", "Sade": "shah day", "Hozier": "ho zee er", "Tiesto": "tee esto", "Rufus Du Sol": "rufus do soul",
    "Saoirse Ronan": "sersha ronan", "Lupita Nyong'o": "lupita nee yongo", "Barry Keoghan": "barry kyo gun", "Denis Villeneuve": "denny vil nuv", "Hayao Miyazaki": "hi yow miya zaki", "Shia LaBeouf": "shy a la buff", "Domantas Sabonis": "do mantis sa bonis", "Nikola Vucevic": "nicola voo cha vich",
    "Kristaps Porzingis": "kristaps por zin gis", "Alperen Sengun": "al per en shen goon", "Shohei Ohtani": "show hey oh tawny", "Yoshinobu Yamamoto": "yoshi nobu yama moto", "Iga Swiatek": "ega sh vee on tek", "Tadej Pogacar": "ta day po gotch ar", "Jurgen Klopp": "yer gen klop",
    "Joaquin Phoenix": "wa keen phoenix", "Matthieu Pavon": "matt yoo pa von", "Christiaan Bezuidenhout": "christian buh zay den hote", "Louis Oosthuizen": "louie oost hazen", "Thorbjornsen": "thor byorn sen", "Nicolai Hojgaard": "nicolai hoy gard", "Rasmus Hojgaard": "rasmus hoy gard", "Celine Boutier": "celine boo tee ay",
    "Ito's lemma": "ee toes lemma", "Bayes' theorem": "bays theorem", "Laplace transform": "la ploss transform", "Le Chatelier's principle": "la shot lee ays principle", "Euler": "oiler", "Huawei": "wah way", "Nguyen": "win", "Volkswagen Tiguan": "volkswagen teeg wan", "Kiawah Island": "key a wah island",
}


def plain(words):
    """"Howard Marks's" -> "howard marks"."""
    words = unicodedata.normalize("NFKD", words).encode("ascii", "ignore").decode().lower().replace("&", " and ")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", re.sub(r"['\u2019]s\b", "", words))).strip()


def squeezed(words):
    return re.sub(r"^the ", "", plain(words)).replace(" ", "")


def ready():
    """The names as numbers: how each sounds, letter by letter."""
    if READY:
        return READY
    import numpy as np

    ways, kind_of = {}, {}  # {how it sounds: what it's called}
    for kind in KINDS:
        for name in getattr(known_names, kind, "").replace("\n", "|").split("|"):
            kind_of.setdefault(name, kind)
    kind_of.pop("", None)
    listed = list(kind_of)
    for name in listed:
        for way in (name, *filter(None, people.SAID.get(name, "").split("|"))):
            ways.setdefault(sounds.sounds(re.sub(r"^the ", "", way, flags=re.I)), name)
    for name, others in SAID.items():
        for way in others.split("|"):
            ways.setdefault(sounds.sounds(way), name)
    for entries in (terms.SHOWS, terms.MONEY, terms.PLACES):
        for sound, _, name in terms.read(entries):
            ways.setdefault(sound, name)
    ways = {sound: name for sound, name in ways.items() if 4 <= len(sound) <= 30}
    letters = np.zeros((len(ways), 30), dtype=np.uint8)
    for row, sound in enumerate(ways):
        letters[row, : len(sound)] = [CODE.get(letter, 0) for letter in sound]
    sizes = np.array([len(sound) for sound in ways], dtype=np.int32)
    swaps, drops = np.ones((len(CODE) + 1, len(CODE) + 1), dtype=np.float32), np.zeros(len(CODE) + 1, dtype=np.float32)
    for a, one in CODE.items():
        drops[one] = sounds.DROP.get(a, 0.9)
        for b, other in CODE.items():
            swaps[one, other] = sounds.SWAP.get((a, b), 1)
    has = np.zeros((len(ways), len(CODE) + 1), dtype=np.int8)
    np.add.at(has, (np.repeat(np.arange(len(ways)), 30), letters.ravel()), 1)
    has[:, 0] = 0
    READY.update(kind_of=kind_of, names=list(ways.values()), letters=letters, sizes=sizes, swaps=swaps, drops=drops, before=np.cumsum(drops[letters], axis=1), has=has,
        known={squeezed(name): name for name in listed}, hard=np.array([letter not in sounds.VOWELS for letter in " " + ALPHABET]))
    return READY


@lru_cache(maxsize=1024)
def alike(sound, far):
    """[(how far off, the name)] for everything that sounds like this."""
    import numpy as np

    it, said = ready(), [CODE[letter] for letter in sound if letter in CODE]
    longest = np.maximum(it["sizes"], len(said))
    counts = np.bincount(said, minlength=len(CODE) + 1).astype(np.int8)
    apart = np.abs(it["has"] - counts)[:, it["hard"]].sum(axis=1)  # consonants one has and the other doesn't: each costs something
    rows = np.flatnonzero((np.abs(it["sizes"] - len(said)) <= np.maximum(2, 0.4 * longest)) & (0.25 * apart <= far * longest))
    if not len(rows):
        return []
    letters, before = it["letters"][rows], it["before"][rows]
    row = np.concatenate([np.zeros((len(rows), 1), dtype=np.float32), before], axis=1)
    for one in said:
        gone = it["drops"][one]
        best = np.minimum(row[:, :-1] + it["swaps"][one][letters], row[:, 1:] + gone)
        first = row[:, :1] + gone
        row = np.concatenate([first, np.minimum(np.minimum.accumulate(np.concatenate([first, best - before], axis=1), axis=1)[:, 1:], best - before) + before], axis=1)
    away = row[np.arange(len(rows)), it["sizes"][rows]] / longest[rows]
    return sorted((round(float(off), 4), it["names"][place]) for off, place in zip(away, rows) if off <= far)


def spans(text):
    """[(where it starts, where it ends)] for every part of this that could be a name."""
    asked = ASKING.match(text)
    if not asked:
        return []
    words = [(word.start(), word.end()) for word in re.finditer(r"[\w'\u2019&./-]*\w", text) if word.start() >= asked.end()]
    begins = {asked.end(), *(match.end() for match in STARTS.finditer(text, asked.end()))}
    found = []
    for first, (start, _) in enumerate(words):
        if start not in begins or SKIP.match(text[start : words[first][1]]) or first and part_of_a_name(text[slice(*words[first - 1])], text[words[first - 1][1] : start]):
            continue
        for last in range(first, min(first + LONGEST, len(words))):
            end = words[last][1]
            whole = last + 1 == len(words) or not part_of_a_name(text[slice(*words[last + 1])], text[end : words[last + 1][0]])
            if whole and not SKIP.match(text[words[last][0] : end]):
                found.append((start, end))
    return found


def part_of_a_name(word, between):
    """True when this word, next to a name, belongs to it: the Quinn in "Colleen Quinn", and the withalts in "patty withalts", which nobody knows."""
    return (word[:1].isupper() or len(word) >= 5) and not between.strip() and not re.search(r"['\u2019]s$", word) and not everyday(word)


def everyday(words):
    """True when it's all ordinary words. "Clark" with a capital isn't one."""
    return all(word in LITTLE or bool(SKIP.match(word)) or not shop_names.EVERYDAY.isdisjoint({word, word.rstrip("s"), re.sub(r"(?:es|ed|ing|er|ly)$", "", word), re.sub(r"(?:es|ed|ing)$", "e", word), re.sub(r"ies$", "y", word)}) and not (written[:1].isupper() and word in people.ORDINARY) for written, word in ((each, plain(each)) for each in words.split()))


def knows(text):
    """The name in this, when it's one she knows, written just like that, and nothing next to it looks like the rest of another name. "" when it isn't."""
    asked = ASKING.match(text)
    if not asked:
        return ""
    words = [(word.start(), word.end()) for word in re.finditer(r"[\w'\u2019&./-]*\w", text) if word.start() >= asked.end()]
    for first, (start, _) in enumerate(words):
        if first and part_of_a_name(text[slice(*words[first - 1])], text[words[first - 1][1] : start]):
            continue
        for last in range(first, min(first + LONGEST + 1, len(words))):
            name = text[start : words[last][1]]
            whole = last + 1 == len(words) or not part_of_a_name(text[slice(*words[last + 1])], text[words[last][1] : words[last + 1][0]])
            is_it = one_or_more(squeezed(name)) if whole else ""
            if is_it and not (everyday(name) and " " not in re.sub(r"^(?:the|a|an) ", "", plain(name))):
                return is_it
    return ""


def one_or_more(name):
    """The name she knows that this is, or "". "charcuterieboards" is charcuterie board, and "acaibowl" acai bowls. Somebody called Mahome isn't Mahomes."""
    it = ready()
    more, one = it["known"].get(name + "s", ""), it["known"].get(name[:-1], "") if name.endswith("s") else ""
    return it["known"].get(name) or (one or more * (it["kind_of"].get(more) in {"FOOD", "THINGS", "ANIMALS", "MEDICINE"}) if len(name) > 5 else "")


def fits(margin, lead, away, sure, heard=False):
    """Whether to go with that name over what the speech model heard. margin: how much better the recording fits it, with common phrases discounted. lead: how far ahead of the next name.
    sure: how sure the speech model was, 0 at best. heard: one of its other guesses has that name letter for letter. Measured on 205 recordings where another name came close: it puts 66 of
    the 76 it could right, and spoils 1 of the 48 it could."""
    if heard and margin >= -14 and lead >= 2 and (sure <= UNSURE or margin >= -3):
        return True
    if lead < 6:
        return False
    if away <= 0.08:
        return margin >= (-20 if lead >= 10 else -16)
    if away <= 0.12 and lead >= 10 and margin >= -14:
        return True
    return away <= 0.25 and (margin >= -5 or sure <= UNSURE and margin >= -16)


BONES = [(re.compile(said), as_one) for said, as_one in ((r"ph", "f"), (r"sch", "sk"), (r"tch|ch(?=[eiy])", "j"), (r"sh|ti(?=on)|ci(?=a)", "z"), (r"ck|cc|qu?|c(?![eiyz])|ch", "k"), (r"c|z", "s"), (r"x", "ks"), (r"dg|g(?=[eiy])", "j"), (r"gh", ""), (r"[aeiouhwy ]", ""), (r"(.)\1+", r"\1"))]


def bones(words):
    """Only the consonants, the way they're said: "Grille" and "Grill" have the same ones. "Diablo" and "Diplo" don't."""
    words = plain(words)
    for said, as_one in BONES:
        words = said.sub(as_one, words)
    return words


def built_alike(heard, name):
    one, other = bones(heard), bones(name)
    return one == other or len(heard.split()) > 1 and SequenceMatcher(None, one, other, autojunk=False).ratio() >= 0.85


def put_right(text, known=lambda name: False):
    """The sentence with a name in it spelled the way it is, when what was heard sounds exactly like one: "Capital Grill" -> "Capital Grille". known(name) is True for a company, a site or an app."""
    if not ASKING.match(text) or len(text.split()) > 16 or people.MARKETS.search(text) or knows(text):
        return text
    for start, end in sorted(spans(text), key=lambda span: span[0] - span[1]):
        heard = re.sub(r"['\u2019]s$", "", text[start:end])
        sound = sounds.sounds(heard)
        if len(sound) < 5 or known(heard) or everyday(heard) and (len(heard.split()) < 2 or len(sound) < 8) or all(word in people.ORDINARY for word in plain(heard).split()):  # "Carrie Washington" could be anyone
            continue
        name = next((name for _, name in alike(sound, 0 if len(sound) < 8 or everyday(heard) else SAME) if len(plain(name).split()) == len(plain(heard).split()) and built_alike(heard, name)), "")
        if name:
            named = name[4:] if name.startswith("The ") and re.search(r"\bthe $", text[:start], re.I) else name
            return text[:start] + named + text[start + len(heard) :]
    return text


def leaning(sentence, name, left):
    """How much likelier or less likely this name is in this sentence, before listening. left: how many words next to it aren't part of it."""
    kind, wanted = ready()["kind_of"].get(name, "LATELY"), next((kinds for says, kinds in WANTS if says.search(sentence)), None)
    return (LEAN if wanted and kind in wanted else -LEAN if wanted and kind != "LATELY" else 0) - LEFT_OVER * min(left, 3)


def readings(text):
    """[(the sentence, whether that's how it was heard)]: as it is, and what it would be if its start got garbled."""
    text = re.sub(r"^lookup\b", "Look up", text, flags=re.I)
    others = ((heard.match(text), meant) for heard, meant in GARBLED)
    return [(text, True)] * bool(ASKING.match(text)) + [(meant + text[match.end() :], False) for match, meant in others if match and text[match.end() :].strip(" .?!,") and meant + text[match.end() :] != text]


def near(guesses, choice, unsure=False):
    """[(how far off it sounds, the whole sentence with that name in it, the name, how much to lean towards it)], likeliest first. guesses: what it could have been, likeliest first. choice: the one she'd go with.
    unsure: she could hardly make it out, so everyday words can be a name too. [] when there's no name in it, or it's one she knows."""
    if len(choice.split()) > 16 or people.MARKETS.search(choice) or not readings(choice) or knows(choice):  # charts have their own way of finding the name
        return []
    found, chosen = {}, squeezed(choice)
    for place, text in enumerate(dict.fromkeys([choice, *guesses])):
        if place and squeezed(text) != chosen and knows(text):  # another guess has a name just right
            found.setdefault((knows(text), place), (-1 + 0.01 * place, 0.0, text.rstrip(" .?!,"), leaning(text, knows(text), 0)))
        for sentence, as_heard in readings(text):
            begins = ASKING.match(sentence).end()
            for start, end in spans(sentence) + ([(begins, len(sentence.rstrip(" .?!,")))] if unsure else []) if as_heard else [(begins, match.end()) for match in re.finditer(r"(?<=[\w'])(?=\W|$)", sentence) if match.end() > begins]:
                heard = re.sub(r"['\u2019]s$", "", sentence[start:end])
                sound, plainly = sounds.sounds(heard), everyday(heard)
                if not 4 <= len(sound) <= 30 or plainly and len(heard.split()) < 2 and (as_heard or squeezed(heard) not in ready()["known"]) or len(sound) < 6 and not as_heard:
                    continue
                far = (0.25 if unsure else NEAR) if plainly else 0.25 if len(sound) < 6 or not as_heard else FAR
                for away, name in alike(sound, far):
                    worth = away + 0.01 * place + 0.03 * (not as_heard) - LETTER * min(len(sound), len(sounds.sounds(name)))  # the more of it that matches, the less it's a coincidence
                    before = re.sub(r"^(look ?up) for $", r"\1 ", re.sub(r",\s*$", " ", sentence[:start]), flags=re.I)
                    if worth < found.get((name, as_heard), (9,))[0] and not (name.startswith("The ") and re.search(r"\b(?:a|an|my|some|any) $", before, re.I)):
                        named = name[4:] if name.startswith("The ") and re.search(r"\bthe $", before, re.I) else name
                        rest = sentence[start + len(heard) :].rstrip(" .?!,")
                        phrase = before + named + (re.sub(r"^['\u2019]s\b", "", rest) if named.endswith("s") else rest)  # "Fleet Fox's news" is Fleet Foxes
                        if squeezed(phrase) != chosen:
                            left = re.match(r"(?:\s+[\w'\u2019&-]+)*?(?=\s+(?:of|for|in|to|at|by|from|near|about|on|with|and|or|is|are|was)\b|[\s.?!,]*$)", rest)
                            found[name, as_heard] = worth, away, phrase, leaning(sentence, name, len(left.group().split()) if left else 0)
    ranked, seen = [], set()
    for (name, _), (_, away, phrase, lean) in sorted(found.items(), key=lambda one: one[1][0]):
        if squeezed(phrase) not in seen:
            seen.add(squeezed(phrase))
            ranked.append((away, phrase, name, lean))
    return ranked[:MOST]


def doubt(text):
    """True when the name in this isn't one she knows, and sounds almost like one that is: "Cheddar Island" for Shutter Island. Then it's worth a second listen."""
    return bool(ASKING.match(text)) and any(0 < away <= NEAR + 0.01 * lean for away, _, _, lean in near([text], text))
