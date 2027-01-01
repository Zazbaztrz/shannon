"""Turns "ask him if he's coming tonight" into what you'd send him: "Are you coming tonight?"

to_them("if he's coming tonight") -> "Are you coming tonight?", "what time class is" -> "What time is class?", "to call me" -> "Can you call me?".
None when it isn't plain how to ask it, and then it's Claude's to write.
"""

import re

THEM = r"(?:he|she|they)"
BE = {"is": "Are", "are": "Are", "was": "Were", "were": "Were", "'s": "Are", "'re": "Are"}
WILL = {"'ll": "Will", "'d": "Would", "will": "Will", "would": "Would", "can": "Can", "could": "Could", "should": "Should", "might": "Might"}
NOW_FROM_THEN = {  # "got" -> "did you get"
    "got": "get", "saw": "see", "went": "go", "did": "do", "had": "have", "ate": "eat", "sent": "send", "heard": "hear", "read": "read", "made": "make", "left": "leave", "took": "take", "found": "find", "bought": "buy", "paid": "pay", "came": "come", "gave": "give", "told": "tell", "thought": "think",
    "slept": "sleep", "won": "win", "lost": "lose", "met": "meet", "said": "say", "knew": "know", "forgot": "forget", "wrote": "write", "drove": "drive", "began": "begin", "brought": "bring", "felt": "feel", "kept": "keep", "put": "put", "ran": "run", "spoke": "speak", "woke": "wake", "broke": "break", "chose": "choose", "picked": "pick", "liked": "like", "tried": "try",
}
HAS = {"has": "have", "does": "do", "goes": "go", "is": "be"}
NOT_A_VERB = re.compile(r"(?:this|class|his|bus|boss|pass|grass|glass|business|success|news|always|sometimes|perhaps|besides|upstairs|downstairs|james|chris|charles|texas|dallas|plus|yes|us|as|its)$", re.I)
SMALL = re.compile(r"(?:the|my|our|your|his|her|their|this|that|these|those|a|an|some|any|tonight|tomorrow|today|now|still|already|just|really|also)$", re.I)


def plain_verb(word):
    """("want", "Do") for "wants", ("get", "Did") for "got", or None when it isn't a verb that changes."""
    low = word.lower()
    if low in HAS and low != "is":
        return HAS[low], "Do"
    if low in NOW_FROM_THEN:
        return NOW_FROM_THEN[low], "Did"
    if NOT_A_VERB.match(low) or SMALL.match(low):
        return None
    if re.fullmatch(r"[a-z]{3,}ied", low):
        return low[:-3] + "y", "Did"
    if re.fullmatch(r"[a-z]{2,}ed", low):
        stem = low[:-2]
        if len(stem) > 2 and stem[-1] == stem[-2] and stem[-1] not in "ls":  # "stopped", and not "called"
            return stem[:-1], "Did"
        return (stem + "e" if re.search(r"(?:[aeiou][^aeiouwxy]|[sz]|[cgv])$", stem) and not re.search(r"(?:ee|oo|ou|ea|ai|oi)[^aeiou]$|(?:er|en|on|it|or|ow|al|il|et)$", stem) else stem), "Did"
    if re.fullmatch(r"[a-z]{2,}ies", low):
        return low[:-3] + "y", "Do"
    if re.fullmatch(r"[a-z]+(?:ch|sh|ss|x|zz|o)es", low):
        return low[:-2], "Do"
    if re.fullmatch(r"[a-z]{2,}[^su]s", low):
        return low[:-1], "Do"
    return None


FAMILIES = {"he": ("he", "him", "his", "his", "himself"), "she": ("she", "her", "her", "hers", "herself"), "they": ("they", "them", "their", "theirs", "themselves")}
WHO = ["he"]  # which of those is the person you're asking: in "ask him if he texted her", her is somebody else


def yours(words):
    """"his mom and him" said to him is "your mom and you"."""
    he, him, his, theirs, himself = FAMILIES[WHO[0]]
    words = re.sub(rf"\b{he}'s\b", "you're", words, flags=re.I)
    words = re.sub(rf"\b{himself}\b", "yourself", words, flags=re.I)
    words = re.sub(rf"\b{his}(?= [a-z])(?! (?:to|at|in|on|for|and|or|when|if|about|tonight|tomorrow|today|now|later|too)\b)", "your", words, flags=re.I)
    words = re.sub(rf"\b{theirs}\b", "yours", words, flags=re.I) if theirs != his else words
    words = re.sub(rf"\b{him}\b", "you", words, flags=re.I)
    for third, second in (("is", "are"), ("was", "were"), ("has", "have"), ("does", "do"), ("doesn't", "don't"), ("isn't", "aren't")):
        words = re.sub(rf"\b{he} {third}\b", f"you {second}", words, flags=re.I)

    def verb(match):
        plain = plain_verb(match[1])
        return f"you {plain[0] if plain and plain[1] == 'Do' else match[1]}"

    return re.sub(rf"\b{he}\b", "you", re.sub(rf"\b{he} (\w+)\b", verb, words, flags=re.I), flags=re.I)


def asked(clause, first=""):
    """The clause turned around: ("he's coming tonight") -> "are you coming tonight", ("class is") -> "is class". first: what comes before it, like "what time"."""
    clause = clause.strip()
    match = re.fullmatch(rf"{THEM}(?P<v>'s|'re| is| are| was| were)(?P<n> not|n't)?(?P<r> .*)?", clause, re.I)
    if match:
        rest = match["r"] or ""
        if match["v"] == "'s" and re.match(r" (?:been|got|done|seen|had|finished|heard|eaten|left|gone|already)\b", rest, re.I):  # "if he's seen it"
            return f"have you{yours(rest)}"
        return f"{BE[match['v'].strip().lower()].lower()} you{match['n'] or ''}{yours(rest)}"
    match = re.fullmatch(rf"{THEM}(?P<v>'ll|'d| (?:will|would|can|could|should|might))(?P<n> not)?(?P<r> .*)?", clause, re.I)
    if match:
        return f"{WILL[match['v'].strip().lower()].lower()} you{match['n'] or ''}{yours(match['r'] or '')}"
    match = re.fullmatch(rf"{THEM} (?:has|have|'s) (?P<r>(?:ever |already |even )?(?:been|got|gotten|done|seen|had|finished|heard|eaten|gone|made|taken|tried|talked|started|figured|decided|\w+ed)\b.*)", clause, re.I)
    if match:
        return f"have you {yours(match['r'])}"
    match = re.fullmatch(rf"{THEM} (?P<a>still |already |ever |even |also |really |just )?(?P<v>\w+)(?P<r> .*)?", clause, re.I)
    if match:
        verb = plain_verb(match["v"])
        if not verb and (not re.match("they ", clause, re.I) or SMALL.match(match["v"])) and match["v"].lower() not in ("want", "need", "have", "know", "like", "think", "get", "go", "feel", "see", "remember", "mind"):
            return None
        plain, helper = verb or (match["v"].lower(), "Do")
        return f"{helper.lower()} you {match['a'] or ''}{plain}{yours(match['r'] or '')}"
    match = re.fullmatch(r"(?P<s>we|i|you)(?P<v>'re|'m|'ll| are| am| is| can| could| should| will| would| need| have| want)(?P<r> .*)?", clause, re.I)
    if match:
        who = "I" if match["s"].lower() == "i" else match["s"].lower()
        verb = {"'re": "are", "'m": "am", "'ll": "will"}.get(match["v"].lower(), match["v"].strip().lower())
        return f"do {who} {verb}{yours(match['r'] or '')}" if verb in ("need", "have", "want") else f"{verb} {who}{yours(match['r'] or '')}"
    match = re.fullmatch(r"(?P<s>(?:(?:the|my|our|your|his|her|their|this|that|these|those|a|an) )?[\w']+(?: [\w'&]+){0,4}?) (?P<v>is|are|was|were|will|can|could|would|should|has)(?P<r> .*)?", clause, re.I)
    if match and not re.match(r"(?:if|to|and|or|for|about|how|what|when|where|who|why)\b", match["s"], re.I):
        return f"{match['v'].lower()} {yours(match['s'])}{yours(match['r'] or '')}"
    match = re.fullmatch(r"(?P<s>(?:(?:the|my|our|your|his|her|their|this|that|these|those|a|an) )?[\w']+(?: [\w'&]+){0,3}?) (?P<v>\w+)(?P<r>(?: .*)?)", clause, re.I)
    verb = match and not re.match(r"(?:if|to|and|or|for|about|how|what|when|where|who|why)\b", match["s"], re.I) and plain_verb(match["v"])
    if verb and (first or re.match(r"(?:the|my|our|your|his|her|their|this|that|it|everything|everyone|anyone|class|practice|school|work|dinner)\b", match["s"], re.I)):
        return f"{'did' if verb[1] == 'Did' else 'does'} {yours(match['s'])} {verb[0]}{yours(match['r'])}"
    return None


WH = re.compile(r"(?P<w>(?:at |for |on )?(?:what time|what kind of \w+|what day|what size|what color|how (?:much|many|long|far|old|late|early|big|bad|often|soon)(?: \w+(?= (?:he|she|they|we|i|the|it)\b))?|which \w+|whose \w+|what|when|where|who|why|how|which))(?P<r>\b.*)", re.I)


def said_to_them(said):
    """What to send for "tell her I love her": "I love you"."""
    said = re.sub(r"\s+", " ", said.replace("\u2019", "'")).strip(" ,.?!")
    to_do = re.fullmatch(r"to (?P<v>(?!(?:the|a|an|my|his|her|their)\b)[a-z].*)", said, re.I)
    if to_do:  # "tell him to save me a seat"
        return f"Can you {re.sub(r'^(?:please )', '', yours(to_do['v']), flags=re.I)}?"
    said = re.sub(r"^(?:that )?(?:(?:he|she|they)(?:'s| is|'re| are)) ", "you're ", re.sub(r"^that (?=\S)", "", said, flags=re.I), flags=re.I)
    for theirs, yours_now in ((r"(?:his|her|their)(?= \w)", "your"), (r"(?:him|her|them)", "you"), (r"(?:he|she|they)(?:'s| is|'re| are)", "you're"), (r"(?:he|she|they)", "you")):
        said = re.sub(rf"\b{theirs}\b", yours_now, said, flags=re.I)
    return said[:1].upper() + said[1:]


SHE, HE = r"(?:mom|mommy|mother|momma|sister|sis|grandma|nana|aunt|auntie|wife|girlfriend|niece|daughter)", r"(?:dad|daddy|father|pops|brother|bro|grandpa|papa|uncle|husband|boyfriend|nephew|son)"
ABOUT_THEM = re.compile(
    r"\bi(?:'m|'ll|'ve| am| will| have| can't| cannot| could| really| just| still| do| always| gotta| need to| want to| have to| wanna)*(?: (?:going to|gonna|so|very|about to))* (?:love|miss|appreciate|adore|owe|forgive|see|call|text|meet|pick|get|got|need|help|believe in|believed in|proud of|thinking (?:of|about)|thankful for|waiting (?:on|for)|praying for|there for)\b"
    r"(?: (?:up|from|back|with|to|a|the|this|that|your))* (?P<o>him|her)\b", re.I)
NICE_THINGS = re.compile(r"^(?:that )?(?P<s>he|she|they)(?:'s|'re| is| are) (?P<r>(?:the (?:man|best|goat|greatest)|awesome|amazing|beautiful|a (?:legend|genius|lifesaver)|my (?:favorite|hero|best friend)|(?:always |more than )?welcome)\b.*)", re.I)


def told_to(who, said):
    """What to text for "tell Taylor I love her": "I love you". Left as it is when her could be somebody else."""
    nice = NICE_THINGS.match(said)
    if nice and not re.fullmatch(SHE if nice["s"].lower() == "he" else HE if nice["s"].lower() == "she" else "", re.sub(r"^my ", "", who.strip(), flags=re.I), re.I):
        return f"You're {nice['r']}"
    match = ABOUT_THEM.search(said)
    if not match or re.search(r"(?<![.!?] )(?<!^)\b(?!I\b|I')[A-Z][a-z]+", said):  # "tell Taylor Ana got her email"
        return said
    whose, them = re.sub(r"^my ", "", who.strip(), flags=re.I), match["o"].lower()
    if re.fullmatch(SHE, whose, re.I) and them == "him" or re.fullmatch(HE, whose, re.I) and them == "her" or re.search(r"\b(?:saw|met|talked to|yesterday|last night)\b", said, re.I):
        return said
    rest = said[match.end('o'):]
    belongs = them == "her" and re.match(r" (?!(?:and|so|but|too|very|a|more|tonight|tomorrow|later|soon|at|in|on|for|from|to|with|when|if|this|that|up|back|there|here|now|today|right|again|as|because|since|until|till|before|after|all|both|like|first|anyway|then|always|forever|over|out|off|about|even|every|next|once|no|yes|please|ok|okay)\b)[a-z]", rest, re.I)  # "I got her email"
    return said[:match.start('o')] + ("your" if belongs else "you") + rest


def and_then(said):
    """"Happy new year and ask if she's still up" -> "Happy new year. Are you still up?". None when the second part is one for Claude to write, and the same words when there isn't one."""
    more = re.search(r"(?:,? and|,)(?: also| then)? (?P<how>ask|tell|let)(?: (?:him|her|them))?(?P<k> know)?(?: that)? (?P<q>(?:if|whether|what|when|where|who|why|how|which|i|i'm|i'll|i've|we|we're|he|she|they|to|the|my|it's)\b.+)$", said, re.I)
    if not more or not more.start() or more["how"].lower() == "let" and not more["k"]:
        return said
    second = to_them(more["q"]) if more["how"].lower() == "ask" else said_to_them(more["q"])
    first = said[:more.start()].strip(" ,")
    return f"{first}{'' if first[-1:] in '.!?' else '.'} {second}" if second else None


def to_them(said):
    """What to send. said is everything after "ask": "him if he's coming", "what time class is", "to call me"."""
    said = re.sub(r"\s+", " ", said.replace("\u2019", "'")).strip(" ,.?!")
    them = re.search(r"\b(he|him|his|himself|she|her|hers|herself|they|them|their|theirs|themselves)\b", said, re.I)
    WHO[0] = next(name for name, family in FAMILIES.items() if them[1].lower() in family) if them else "he"
    said = re.sub(r"^(?:him|her|them)\b[\s,]*(?=\S)", "", said, flags=re.I)
    if re.match(r"(?:to|for him to|if (?:he|she|they)(?:'d| would) (?:mind|be able to)) (?=\S)", said, re.I) and re.match(r"to [a-z]", said, re.I):
        return f"Can you {yours(said[3:])}?"
    match = re.match(r"(?:if|whether)(?: or not)? (?P<r>.+?)(?: or not)?$", said, re.I)
    if match:
        there = re.fullmatch(r"there(?:'s| (?P<v>is|are|was|were))(?P<r> .+)", match["r"], re.I)
        turned = f"{there['v'] or 'is'} there{there['r']}" if there else None
        it = re.fullmatch(r"(?P<s>it|that|this)(?:'s| (?P<v>is|was))(?P<r> .+)", match["r"], re.I)
        turned = turned or (f"{it['v'] or 'is'} {it['s']}{yours(it['r'])}" if it else asked(match["r"]))
        return turned and f"{turned[0].upper()}{turned[1:]}?"
    match = WH.fullmatch(said)
    if match:
        first, rest = match["w"], match["r"].strip()
        if not rest:
            return None
        if re.match(r"(?:'s|'re|is|are|was|were|do|does|did|will|can|could|would|should|has|have)\b", match["r"].strip() if not match["r"].startswith("'") else match["r"], re.I):  # it's a question already
            whole = f"{first}{match['r']}"
            return f"{whole[0].upper()}{yours(whole[1:])}?"
        it = re.fullmatch(r"(?P<s>it|that|this)(?:'s| (?P<v>is|was|went|goes|looks))(?P<r>(?: .+)?)", rest, re.I)
        if it:
            turned = {"went": f"did {it['s']} go", "goes": f"does {it['s']} go", "looks": f"does {it['s']} look"}.get((it["v"] or "").lower(), f"{it['v'] or 'is'} {it['s']}") + it["r"]
        else:
            turned = asked(rest, first)
        if not turned and re.match(r"(?:who|what)$", first, re.I) and re.match(r"[\w']+", rest):  # "who won", "what happened"
            return f"{first[0].upper()}{first[1:]} {yours(rest)}?"
        return turned and f"{first[0].upper()}{first[1:]} {turned}?"
    return None


