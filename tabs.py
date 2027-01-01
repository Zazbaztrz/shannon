"""Your open tabs, by name and by number.

    "What tabs do I have open?"     She reads their names the way you'd say them, and shows them as a numbered list
    "Open up my tabs"               Only the list
    "How many tabs do I have open?"

Then "four", "the LinkedIn one", "close 3 and 5" or "close all but the last one" is about that list. The numbers stay the ones you saw, whatever
you close. A bank's tab is only ever called by the bank's name, and an email's by what it's about, never by your address.

    "Which tab is that sound coming from?"   Safari puts a little speaker on it, and that's where she looks
    "Mute that tab"                          Only that one. "Mute" on its own is still the whole Mac

called(address, title) -> what to call one. after(said, ...) -> what you want from the list. asked(text) -> which one has sound. safari.py does the switching and the closing.
"""

import re
import time
from urllib.parse import parse_qs, urlparse

import companies
import links
import stocks

KEPT = globals()  # this survives when Shannon picks up new versions of its files
LISTED = KEPT.get("LISTED", {})  # the tabs on the last list she showed you, in that order: {"tabs": [...]}
FITS = 790  # letters that fit in one message on the screen
ALOUD = 10  # how many names she reads out

# ---------------------------------------------------------------- what to call one

COUNTER = re.compile(r"^\s*(?:[(\[]\d[\d,]*\+?[)\]]|[\u2022\u25cf*])\s*")  # "(6) Feed"
APART = re.compile(r"\s+[|\u00b7\u2022\u2013\u2014-]\s+|\s+/\s+(?=X$)")
PLAIN = re.compile(r"(?:home(?: ?page)?|feed|inbox|dashboard|calendar|index|welcome(?: back)?|main(?: page)?|my drive|overview|start(?: page)?|untitled|for you|google search|week of .+|(?:january|february|march|april|may|june|july|august|september|october|november|december)\b.*)", re.I)
MAILBOX = re.compile(r"(?:inbox|sent(?: mail)?|drafts?|starred|snoozed|important|all mail|spam|trash|bin|promotions|social|updates|search results|scheduled|compose mail)(?: \(\d[\d,]*\))?", re.I)
SMALL = {"a", "an", "the", "of", "and", "&", "or", "to", "in", "on", "at", "for", "with", "by", "from", "as", "is", "are", "your", "my", "our", "it's", "its", "that", "this", "how", "what", "why", "vs", "vs.", "-", "+"}
A_REPO = re.compile(r"^/(?!(?:settings|notifications|search|marketplace|explore|topics|trending|orgs|login|signup|pulls|issues|codespaces|sponsors|features|pricing|new|stars|watching|about|collections|enterprise|dashboard)(?:/|$))([\w.-]+)(?:/([\w.-]+))?(?:/|$)")


def the_site(address):
    """"LinkedIn", when it's a site with a name. "" for one she'd only be guessing at."""
    import aware

    return aware.known_site(address)


def cut(words, most):
    """The first part of a long name, ending on a word that can end it."""
    if len(words) > most:
        words = words[: most + 1].rpartition(" ")[0] or words[:most]
        while " " in words and words.split()[-1].lower().strip(",;:") in SMALL:
            words = words.rpartition(" ")[0]
        if words.count("(") > words.count(")") and len(words.rpartition("(")[0].split()) > 1:
            words = words.rpartition("(")[0]
    return words.strip(" ,;:-")


def in_brief(words):
    """How she says a long name: what comes before the colon or the bracket, or the first few words."""
    before = re.match(r"(\S+(?: \S+)+?)(?=:|\s*\(|\s*\[)", words)
    words = before[1] if before else words
    if len(words.split()) <= 8:
        return words.strip(" ,;:-")
    before = re.match(r"((?:\S+ ){1,7}\S+?)(?=[,?!;])", words)
    if before:
        return before[1]
    short = words.split()[:5]
    while len(short) > 1 and short[-1].lower().strip(",;:") in SMALL:
        short.pop()
    return " ".join(short).strip(" ,;:-")


def a_chart(title, address=""):
    """("IonQ", "up 6.08%") off the name of a TradingView tab, or None."""
    shown = stocks.ON_THE_TAB.match(title)
    if not shown:
        return None
    asked = parse_qs(urlparse(address).query).get("symbol", [""])[0]
    metal = ":" in asked and asked.split(":")[-1] == shown[1] and not stocks.shares(asked)  # TVC:GOLD is gold, and not Gold.com
    name = (companies.name_of(asked) or (shown[1].capitalize() if shown[1].isalpha() and companies.name_of(shown[1]) else "")) if metal else companies.name_of(shown[1])
    moved = re.search(r"([+\u2212-])([\d.,]+)%", title)
    way = "" if not moved or not float(moved[2].replace(",", "")) else f"{'up' if moved[1] == '+' else 'down'} {moved[2]}%"
    return name if 0 < len(name) < 18 else re.sub(r"\d?!$", "", shown[1]), way


def called(address, title):
    """How it's written on the list, and how she says it: ("How to Fix a Slice: 3 Drills (YouTube)", "How to Fix a Slice on YouTube")."""
    title = re.sub(r"\s+", " ", COUNTER.sub("", title or "")).strip()
    if re.match(r"(?:favorites|topsites|bookmarks|history):", address or "") or title in ("Start Page", "New Tab", "Favorites"):
        return ("an empty tab",) * 2
    if not re.match(r"[a-z]+:/*\w", address or "", re.I):
        return (title[:58], title[:58]) if title else ("an empty tab",) * 2
    site, parts, path = the_site(address), urlparse(address), urlparse(address).path
    host = links.host(address)
    named = site[:4].replace("the ", "The ") + site[4:]
    if address.startswith(stocks.CHARTS):
        chart = a_chart(title, address)
        return (f"{chart[0]} chart{', ' + chart[1] if chart[1] else ''}", f"your {chart[0]} chart") if chart else (named, site)
    if links.hands_off(address):  # a bank's tab can have a balance in its name
        return named or host, site or host
    if host == "mail.google.com":
        about = re.sub(r" - \S+@\S+(?: - .*)?$", "", title)
        return (named, site) if "@" in about or MAILBOX.fullmatch(about) or about == title and "gmail" in title.lower() else (f"{cut(about, 46)} ({named})", site)
    repo = A_REPO.match(path) if host == "github.com" else None
    if repo and not repo[2]:
        return f"{repo[1]} ({named})", f"{repo[1]} on {site}"
    if repo:
        part = title.partition(" \u00b7 ")[0] if " \u00b7 " in title and "/" not in title.partition(" \u00b7 ")[0] else ""
        return f"{cut(part, 30) + ', ' if part else ''}{repo[1]}/{repo[2]} ({named})", f"{repo[2]} on {site}"
    if host == "reddit.com" and re.fullmatch(r"/r/(\w+)/?", path):
        return f"{path.strip('/')} ({named})", f"{path.strip('/')[2:]} on {site}"
    if not title:
        return (host,) * 2
    if site and path in ("", "/"):
        return named, site
    return by_title(title, site, named)


def by_title(title, site, named):
    """The same, for a page that only has its title to go by."""
    own = re.sub(r"^the ", "", site.lower())
    its_own = lambda part: bool(own) and re.sub(r"^the |\.com$|\W+$|(?:, |: ).*$", "", part.lower()) in (own, own.replace(" ", ""))  # "Wikipedia, the free encyclopedia" too
    if own in ("amazon", "ebay", "walmart", "target", "etsy", "reddit"):
        title = re.sub(r" : [A-Z][\w &,'-]+$", "", re.sub(rf"^{own}(?:\.com)?\s*:\s*", "", title, flags=re.I))
    parts = [part.strip() for part in APART.split(title) if part and part.strip()]
    if site and (its_own(parts[0]) and len(parts) > 1 and own.startswith("google")):  # "Google Calendar - Week of December 28"
        return named, site
    rest = [part for part in parts if not its_own(part) and not PLAIN.fullmatch(part)]
    if not rest:
        return (named, site) if site else (parts[-1],) * 2
    if site:
        aloud = site if own == "google maps" else f"{in_brief(rest[0])} {'in' if re.match(r'google (?:docs|sheets|slides|forms)|notion', own) else 'on'} {site}"
        return f"{cut(rest[0], 46)} ({named})", aloud
    main = f"{rest[0]}, {rest[1]}" if len(rest[0].split()) <= 2 and len(rest) > 1 else rest[0]
    return cut(main, 58), in_brief(main)


# ---------------------------------------------------------------- the list


def in_a_row(names):
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def counted(names, here=""):
    """["2 more Gmail tabs", "LinkedIn"]: each name once. here: the one you're on."""
    said = []
    for name in dict.fromkeys(names):
        many, more = names.count(name), "more " if name == here else ""
        if many == 1 and not more:
            said.append(name)
        elif re.match(r"your .+ chart$|an? \w+ tab$", name):
            plain = re.sub(r"^(?:your|an?) ", "", name)
            said.append(f"{'another' if many == 1 else f'{many} {more}'.strip()} {plain}{'' if many == 1 else 's'}")
        else:
            said.append(f"{'another' if many == 1 else f'{many} {more}'.strip()} {name} tab{'' if many == 1 else 's'}")
    return said


def mine(tabs):
    """The same tabs, with only the one you're on marked. Safari marks one in every window."""
    front = next((tab["window"] for tab in tabs), None)  # the window in front comes first
    return [{**tab, "current": tab["current"] and tab["window"] == front} for tab in tabs]


def windows(tabs):
    """The tabs in each window, the one in front first."""
    order = list(dict.fromkeys(tab["window"] for tab in tabs))
    front = next((tab["window"] for tab in tabs if tab["current"]), order[0] if order else None)
    return [[tab for tab in tabs if tab["window"] == window] for window in sorted(order, key=lambda window: window != front)]


def in_safari():
    """Whether that's the app you're in. The tab that's up is only where you are when it is."""
    import controls

    return not controls.FRONT.get("app") or "safari" in controls.FRONT["app"].lower()


def written(rows, numbers=None):
    """The numbered list. numbers: only these ones."""
    every = [tab for row in rows for tab in row]
    names = [called(tab["address"], tab["title"])[0] for tab in every]
    for most in (99, 44, 32, 24, 18):
        lines, at = [], 0
        for place, row in enumerate(rows):
            if place and not numbers:
                lines.append("In your other window:" if len(rows) == 2 else "In another window:")
            for tab in row:
                at += 1
                if not numbers or at in numbers:
                    lines.append(f"{at}. {cut(names[at - 1], most)}{('' if not tab['current'] else ' (you' + chr(39) + 're here)' if in_safari() else ' (this one' + chr(39) + 's up)')}")
        if len("\n".join(lines)) <= FITS - 60:
            break
    return lines


def listed(tabs):
    """(what to show, what to say)."""
    rows = windows(tabs)
    lines, many = written(rows), len(tabs)
    if many > 1:
        lines.append("Say \u201cgo to 4\u201d, or \u201cclose 3 and 5\u201d." if many > 4 else "Say \u201cgo to 2\u201d.")
    front = [(called(tab["address"], tab["title"])[1], tab["current"]) for tab in rows[0]]
    here = next((name for name, current in front if current), "")
    others = [name for name, current in front if not current]
    if many == 1:
        return "\n".join(lines), f"Just the one: {front[0][0]}."
    said = f"{many} tabs."
    names = counted(others, here)
    left = sum(others.count(name) for name in list(dict.fromkeys(others))[ALOUD:])
    if here:
        said += f" You're on {here}" if in_safari() else f" The one that's up is {here}"
        said += "." if not names else f", and the other one's {names[0]}." if len(others) == 1 else f", and the others are {in_a_row(names[:ALOUD] + ([f'{left} more'] if left else []))}."
    elif names:
        said += f" {in_a_row(names[:ALOUD])}."
    for row in rows[1:]:
        theirs = counted([called(tab["address"], tab["title"])[1] for tab in row])
        said += f" {'Your other window' if len(rows) == 2 else 'Another window'} has {in_a_row(theirs[:5] + ([f'{len(theirs) - 5} more'] if len(theirs) > 5 else []))}."
    return "\n".join(lines), said


def how_many(tabs):
    several = len({tab["window"] for tab in tabs})
    return "Just the one." if len(tabs) == 1 else f"{len(tabs)} tabs{f', in {several} windows' if several > 1 else ''}."


def out_loud(asked):
    """"What tabs do I have open?" is a question, and "show me my tabs" isn't."""
    return re.search(r"^(?:(?:hey|hi|ok|okay|so|and|now|well|um|uh|please|shannon|can you|could you)[\s,]+)*(?:what|which|do|tell|read|say|list|run|go through)\b|\bout loud\b", asked or "", re.I)


# ---------------------------------------------------------------- the next thing you say

ORDER = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth".split()
UNITS = "one two three four five six seven eight nine".split()
TEENS = "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
WORTH = {**{word: at for at, word in enumerate(UNITS + TEENS, 1)}, "twenty": 20, "thirty": 30, **{f"twenty{gap}{word}": 20 + at for gap in " -" for at, word in enumerate(UNITS, 1)}, **{word: at for at, word in enumerate(ORDER, 1)},
    **{f"{at}{'th' if 10 < at < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(at % 10, 'th')}": at for at in range(1, 41)}}
SOUNDS_LIKE = {"won": 1, "to": 2, "too": 2, "tree": 3, "free": 3, "for": 4, "fore": 4, "ate": 8}  # when it's all you say
A_NUMBER = r"(?:twenty[ -](?:" + "|".join(UNITS) + r")|\d{1,2}(?:st|nd|rd|th)?|" + "|".join(sorted((word for word in WORTH if word[:1].isalpha() and " " not in word and "-" not in word), key=len, reverse=True)) + ")"
ONE_OF = rf"(?:(?:the |tabs? |numbers? |#)*{A_NUMBER}(?: (?:one|tab|page))?)"
OPENING = r"(?:(?:ok|okay|so|and|now|then|well|um|uh|yeah|yes|please|alright|actually|let's|can you|could you|i want|i'd like|just|go ahead and)[\s,]+)*"
GO = r"(?:(?:go|switch|flip|jump|hop|head|move|take me|bring me|get me)(?: back)?(?: over)? to|(?:open|pull|bring)(?: up)?|show(?: me)?|(?:back )?to|let me (?:see|have|get)|give me|see|do|pick|hit|choose|select|(?:click|tap|press)(?: on)?|i(?:'ll take| want| need| meant| mean))"
AFTER = r"(?:[\s,]+(?:please|now|then|instead|thanks|for me|real quick))*"
SHUT = r"(?:(?:go ahead and )?(?:close|shut|kill|exit|ditch|lose|x)(?: (?:out(?: of)?|down|up|off))?|get rid of)"
AN_END = r"(?:(?:the )?(?:very )?(?:last|bottom|top|first) (?:one|tab)|the one (?:at|on) the (?:very )?(?:top|bottom|end)(?: of (?:it|the list))?)"
GO_TO_IT = re.compile(rf"{OPENING}(?:{GO} )?(?P<n>{ONE_OF}|{AN_END}){AFTER}", re.I)
NTH_NAMED = re.compile(rf"(?:the )?(?P<n>first|second|third|fourth|last|other|1st|2nd|3rd|4th) (?P<x>\S.*?)(?: (?:one|tab|page))?", re.I)
BY_NAME = re.compile(rf"{OPENING}(?P<go>{GO} )?(?:(?:the|my|that) (?P<y>\S.*?) one (?:(?:that's|that is) )?(?:about|on|from|with|for|in|called|named) (?:the )?(?P<y2>\S.*?)|(?:the|my|that) (?P<x>\S.*?) (?:one|tab|page)|(?:the|that) one (?:(?:that's|that is) )?(?:about|on|from|with|for|in|that says|called|named|where) (?:the |my )?(?P<x2>\S.*?)|(?P<x3>\S.*?)){AFTER}", re.I)
CLOSING = re.compile(rf"{OPENING}{SHUT} (?P<w>\S.*?){AFTER}", re.I)
MANY = re.compile(rf"(?:the |tabs? |numbers? )*(?P<some>{ONE_OF}(?:(?:\s*,\s*(?:and |& )?|\s+(?:and|&)\s+|\s+){ONE_OF})*)(?: ones| tabs)?", re.I)
THROUGH = re.compile(rf"(?:the |tabs? |numbers? )*(?P<a>{A_NUMBER})(?: one)? ?(?:through|thru|to|-|\u2013|until) ?(?:the |number )?(?P<b>{A_NUMBER})(?: one)?", re.I)
KEEP = re.compile(rf"{OPENING}(?:just |only )?keep (?:just |only )?(?P<keep>\S.*?)(?: open)?(?:,? (?:and|but|then|and then))? (?:go ahead and )?{SHUT} (?:the rest|the others?|the other (?:ones|tabs)|everything else|all the others?|all the rest)(?: of (?:them|those|the tabs))?{AFTER}|{OPENING}(?:(?<=just )|only |just )keep (?:just |only )?(?P<keep2>\S.*?)(?: open)?{AFTER}", re.I)
PAST = re.compile(rf"(?:every ?thing|all(?: of)?(?: (?:them|those|the ones|the tabs|my tabs))?|the (?:ones|tabs)|the rest) (?:that (?:come|are) )?(?P<w>after|past|below|before|above) (?P<n>{ONE_OF})", re.I)
WHICH_IS = re.compile(rf"{OPENING}(?:(?:which|what)(?: one| ones| number| tab)?(?:'s| is| are| was)|where(?:'s| is| are)) (?:the |my )?(?P<x>\S.*?)(?: (?:one|tab|ones|tabs))?{AFTER}", re.I)
WHAT_IS = re.compile(rf"{OPENING}(?:(?:what|which)(?:'s| is| was)|read(?: me)?|tell me(?: about)?|say) (?P<n>{ONE_OF}|{AN_END})(?: again| on (?:there|the list|it))*{AFTER}", re.I)
THE_ENDS = re.compile(r"(?:the )?(?P<end>first|last|top|bottom) (?P<n>two|three|four|five|six|[2-9]|couple|few)(?: (?:ones|tabs|of (?:them|those)))?", re.I)
ALL_BUT = re.compile(r"(?:every ?thing|all(?: of)?(?: (?:them|those|these|it|my tabs|the tabs))?|(?:all|every one) of (?:them|those|these)|every (?:one|tab)|the rest)(?: of (?:them|those))?,? (?:except|but|besides|apart from|other than|excluding)(?: for)? (?P<keep>\S.*)", re.I)
AGAIN = re.compile(rf"{OPENING}(?:(?:read|say|list|tell|give)(?: me)? (?:them|those|it|all of them|that|the list|the names)(?: (?:to me|out|out loud|again|off|back))*|what are (?:they|those|the names)|which (?:ones|tabs)(?: are (?:they|those|open))?|what(?:'s| is) on (?:it|the list|there)|show (?:me )?(?:them|which(?: ones)?|the list|those)(?: again)?|what(?:'s| is) (?:the list|that) again){AFTER}", re.I)
HERE = re.compile(r"(?:this|that)(?: (?:one|tab|page))?|the (?:one|tab|page) (?:i'm|i am) (?:on|in|at|looking at)|(?:the )?current(?: (?:one|tab))?|mine", re.I)
NOT_A_NAME = re.compile(r"(?:up|down|off|out|in|on|now|it|that|this|them|those|these|there|here|back|home|next|previous|other|new|same|wrong|right|all|everything|one|safari|sleep|work|bed|class|school)", re.I)


def worth(word):
    """4 for "the fourth one", "number four" or "4". 0 when it isn't a number."""
    if re.search(r"\b(?:last|bottom|end)\b", word, re.I):
        return len(LISTED.get("tabs", ()))
    if re.search(r"\btop\b", word, re.I):
        return 1
    word = re.sub(r"^(?:the |tabs? |numbers? |#)+| (?:one|tab|page)$", "", word.strip().lower())
    return WORTH.get(word) or (int(word) if word.isdigit() else 0)


def rows_named(name, strict=False):
    """The numbers of the tabs that go by that name. strict: it has to be the name itself, and not a word out of it."""
    import commands
    import safari
    import vocab

    name = re.sub(r"^(?:the|my) ", "", name.strip(), flags=re.I)
    if not name or NOT_A_NAME.fullmatch(name):
        return []
    tabs = LISTED["tabs"]
    plain = commands.norm(name)
    names = [[commands.norm(re.sub(r", (?:up|down) [\d.,]+%$", "", each)) for each in called(tab["address"], tab["title"])] for tab in tabs]
    exact = [at for at, each in enumerate(names, 1) if plain in each or plain in [re.sub(r"^your | chart$", "", one) for one in each]]
    if exact:
        return exact
    found = commands.switch_tab(f"go to the {name} tab")
    looks = found[1][1] if found and found[1][0] == "find" else []
    a_site = [look for look in looks if re.search(r"\w\.\w", look)] or [links.host(vocab.MY_EMAIL)] * bool(re.fullmatch(r"e-?mails?|mail|inbox", plain))
    a_market = [look for look in looks if look.startswith("symbol=")]
    if a_site or a_market:
        these = [at for at, tab in enumerate(tabs, 1) if (safari.shows(tab, a_site) if a_site else tab["address"].startswith(stocks.CHARTS) and safari.shows(tab, looks))]
        if these:
            return these
    if strict:
        return []
    looks = [] if a_market else looks
    words = [word for word in plain.split() if word not in SMALL]
    alike = lambda word, title: any(word == one or len(word) > 3 and (one.startswith(word.rstrip("s")) or word.startswith(one) and len(one) > 3) for one in title)
    return [at for at, (tab, each) in enumerate(zip(tabs, names), 1) if words and all(alike(word, f"{each[0]} {commands.norm(tab['title'])}".split()) for word in words)] or [at for at, tab in enumerate(tabs, 1) if looks and safari.shows(tab, looks)]


def nth_named(words):
    """The number of "the second YouTube one"."""
    match = NTH_NAMED.fullmatch(words)
    these = rows_named(match["x"]) if match and not re.fullmatch(r"ones?|tabs?|pages?|" + A_NUMBER, match["x"], re.I) else []
    which = match and ({"last": len(these), "other": 0}.get(match["n"].lower()) or worth(match["n"]))
    return these[which - 1] if these and 0 < which <= len(these) else 0


def the_ones(words):
    """The numbers "3 and 4", "the last two" or "the LinkedIn and Gmail ones" stand for. (numbers, True when she has to ask which)."""
    many = len(LISTED["tabs"])
    past = PAST.fullmatch(words.strip(" ,.?!"))
    if past:
        return [at for at in range(1, many + 1) if (at > worth(past["n"]) if past["w"].lower() in ("after", "past", "below") else at < worth(past["n"]))], False
    words = re.sub(r"^(?:just|only|all (?:of )?|both(?: of)?(?: the)? )\s*", lambda first: "every " if re.match(r"all|both", first[0], re.I) else "", words.strip(" ,.?!"), flags=re.I)
    every, words = words.startswith("every "), re.sub(r"^every ", "", words)
    if HERE.fullmatch(words):
        return [at for at, tab in enumerate(LISTED["tabs"], 1) if tab["current"]], False
    if re.fullmatch(AN_END, words, re.I):
        return [worth(words)], False
    ends = THE_ENDS.fullmatch(words)
    if ends:
        number = {"couple": 2, "few": 3}.get(ends["n"].lower()) or worth(ends["n"])
        return (list(range(1, number + 1)) if ends["end"].lower() in ("first", "top") else list(range(many - number + 1, many + 1))) if number <= many else [many + 1], False
    span = THROUGH.fullmatch(words)
    if span and worth(span["a"]) < worth(span["b"]):
        return list(range(worth(span["a"]), worth(span["b"]) + 1)), False
    if MANY.fullmatch(words):
        return list(dict.fromkeys(filter(None, (worth(each) for each in re.findall(ONE_OF, words, re.I))))), False
    words = re.sub(r"^(?:the |any )?(?:ones|tabs) (?:(?:that are|that're) )?(?:on|from|about|with|for|in) (?:the )?(.+)$", r"\1 ones", words, flags=re.I)
    words = re.sub(r"^(?:the |that )one (?:(?:that's|that is) )?(?:on|from|about|with|for|in) (?:the )?(.+)$", r"\1 one", words, flags=re.I)
    one = nth_named(words)
    if one:
        return [one], False
    found, unsure, plural = [], False, bool(re.search(r" (?:ones|tabs)$", words, re.I))
    for each in re.split(r"\s*,\s*(?:and\s+)?|\s+(?:and|&)\s+", re.sub(r" (?:ones?|tabs?|pages?)$", "", words, flags=re.I)):
        if MANY.fullmatch(each):
            found += [worth(one) for one in re.findall(ONE_OF, each, re.I)]
            continue
        these = rows_named(re.sub(r" (?:ones?|tabs?|pages?)$", "", each, flags=re.I))
        if not these:
            return [], False
        unsure = unsure or len(these) > 1 and not (every or plural)
        found += these
    return list(dict.fromkeys(found)), unsure


def after(said, old, before):
    """What you want from the list she's just shown you: (what to do, the words it stands for), or None when it's about something else."""
    if old and old[0] == "tab" and old[1][0] in ("which plays", "to sound", "mute", "unmute"):
        found = about_the_sound(said, old)
        if found:
            return found
    if not old or not LISTED.get("tabs") or not (old[0] == "tab" and old[1][0] in ("list", "count", "listed", "which", "where", "what") or old[0] == "close tabs" and old[1][0] == "listed"):
        return None
    if AGAIN.fullmatch(said):
        return ("tab", ("list", [], None)), "show me my tabs" if re.search(r"\bshow\b", said, re.I) else "what tabs do I have open"
    if old[1][0] == "count":
        return None
    alone = SOUNDS_LIKE.get(re.sub(r"[\s,]+please$", "", said, flags=re.I).lower())
    pick = GO_TO_IT.fullmatch(said)
    if alone or pick:
        number = alone or worth(pick["n"])
        if number > len(LISTED["tabs"]) and not re.search(rf"\b\d+$|\b(?:{'|'.join(TEENS)})$", said, re.I) or re.search(r"\bpick one$", said, re.I):
            return None  # "the 25th" is a day
        return (("tab", ("listed", [number], None)), f"go to tab {number}") if number else None
    keep, shut = KEEP.fullmatch(said), CLOSING.fullmatch(said)
    if shut and HERE.fullmatch(shut["w"]):
        return None  # "close this one" needs no list
    if shut or keep:
        but = keep or ALL_BUT.fullmatch(shut["w"])
        numbers, unsure = the_ones((keep["keep"] or keep["keep2"]) if keep else but["keep"] if but else shut["w"])
        if not numbers or unsure:
            return (("tab", ("which", numbers, None)), before) if numbers else None
        if but:
            numbers = [at for at in range(1, len(LISTED["tabs"]) + 1) if at not in numbers]
        return (("close tabs", ("listed", tuple(numbers))), f"close tabs {in_a_row([str(number) for number in numbers])}") if numbers else None
    asks = WHAT_IS.fullmatch(said)
    if asks and worth(asks["n"]):
        return ("tab", ("what", [worth(asks["n"])], None)), before
    asks = WHICH_IS.fullmatch(said)
    where = rows_named(asks["x"], strict=not re.match(r"(?:.*\b)?(?:which|number)\b", said, re.I)) if asks else []
    if where:
        return ("tab", ("where", where, None)), before
    name = BY_NAME.fullmatch(said)
    if not name:
        return None
    one = nth_named(re.sub(rf"^{OPENING}(?:{GO} )?|{AFTER}$", "", said, flags=re.I))
    if one:
        return ("tab", ("listed", [one], None)), f"go to tab {one}"
    these = rows_named(f"{name['y']} {name['y2']}") if name["y"] else rows_named(name["x"] or name["x2"] or name["x3"], strict=not (name["x"] or name["x2"]) or bool(name["x"]) and not re.search(r"\bone\b", said, re.I))
    if not these or name["x3"] and re.match(r"(?:open|pull|bring|show|see|do|pick)", name["go"] or "", re.I) and len(these) > 1:
        return None
    return (("tab", ("listed", these, None)), f"go to tab {these[0]}") if len(these) == 1 else (("tab", ("which", these, None)), before)


# ---------------------------------------------------------------- which one has sound

NOISE = r"(?:sounds?|noises?|music|audio|song|video|racket|talking|voices?|ads?|commercials?|something)"
ALL_THAT = r"(?:(?:all )?(?:the|that|this|some|any|a|those|of my|of that) )?"
A_TAB = r"(?:safari )?(?:tab|page)"
IS_PLAYING = rf"(?:(?:that's|that is|that has|that are|is|'s|has|it is) )?(?:(?:still |now )?(?:playing|making|blasting|blaring)(?: {ALL_THAT}{NOISE})?|(?:with |got |having )?{ALL_THAT}(?:(?:sounds?|noises?|music|audio)(?: (?:on|playing|going|in it))?|{NOISE} (?:playing|going)))(?: (?:right now|now|in the background|out loud|on))*"
FROM = rf"(?:is|are|'s) {ALL_THAT}{NOISE}(?: (?:is )?(?:coming|playing))? (?:from|out of|in|on)"
ASK_TO = r"(?:(?:hey|hi|ok|okay|so|and|now|wait|um|uh|please|shannon|just|can you|could you|would you|will you|go ahead and|tell me|do you know|can you tell(?: me)?|show me|find out)[\s,]+)*"
NO_TAB = rf"(?:(?:there's|there is) {ALL_THAT}{NOISE} playing(?: (?:somewhere|in the background|in one of my tabs))?[\s,.]+(?:find|show me|where is) (?:it|which tab|the tab)|(?:find|see|show me)(?: out)? where {ALL_THAT}{NOISE}(?:'s| is) (?:coming|playing)(?: from)?|(?:which|what) one(?: of (?:my|the|these|those|them))?(?: is|'s) (?:playing|making) {ALL_THAT}(?:sound|noise|music|audio)|what(?:'s| is) (?:that|this|the|all that) {NOISE} coming from)"
I_HEAR = rf"(?:something(?:'s| is) (?:playing|making (?:a |some )?(?:noise|sound))|i(?: can)? hear {ALL_THAT}{NOISE}(?: playing)?|(?:there's|there is) {ALL_THAT}{NOISE}(?: playing)?)(?: (?:in|from|on) (?:one of )?(?:my|the|a|some) (?:other )?{A_TAB}s?)?[\s,.]+(?:which|what) (?:one|{A_TAB}|of them)(?: (?:is it|is that|is it coming from|is that coming from|it is))?"
WHICH_PLAYS = re.compile(rf"{ASK_TO}(?:{NO_TAB}|{I_HEAR}|(?:which|what)(?: one)?(?: of (?:my|the|these|those))? {A_TAB}s?(?:'s)? (?:{IS_PLAYING}|{FROM})|where(?:'s| is| are) (?:all )?(?:that|this|the|those) {NOISE} (?:coming|playing) from|what(?:'s| is) (?:making|causing|playing) (?:all )?(?:that|this|the) (?:sounds?|noises?|racket|music)|where(?:'s| is) (?:that|this|the) (?:sound|noise|music|audio) playing|who(?:'s| is) playing (?:that |the |this )?(?:music|audio)|why (?:is there|do i hear|am i hearing|can i hear) {ALL_THAT}(?:sound|noise|music|audio)(?: playing)?){AFTER}", re.I)
THE_ONE = rf"(?:the (?:{A_TAB}|one)|(?:whatever|whichever)(?: {A_TAB}| one)?(?:'s| is)?|what's)"
TO_THE_SOUND = re.compile(rf"{ASK_TO}(?:(?:go|switch|flip|jump|hop|head|move|take me|bring me|get me)(?: back)?(?: over)? to|open(?: up)?|pull up|bring up|show me|find(?: me)?) (?:the {A_TAB} {IS_PLAYING}|{THE_ONE} (?:that's |that is |is )?(?:playing|making {ALL_THAT}(?:noise|sound|music))(?: (?:music|sound|audio|something))?){AFTER}", re.I)
SHUT_THE_SOUND = re.compile(rf"{ASK_TO}{SHUT} (?:(?:all )?(?:of )?the {A_TAB}s? {IS_PLAYING}|{THE_ONE} (?:that's |that is |is )?(?:playing|making {ALL_THAT}(?:noise|sound|music|racket))(?: (?:music|sound|audio|something))?){AFTER}", re.I)
THE_SOUND = r"(?:the )?(?:sound|audio|volume|noise)"
QUIET = re.compile(rf"{ASK_TO}(?:(?P<un>un-?)?(?:mute|silence|quiet|hush) (?P<w>\S.*?)|(?:turn|shut|switch|cut|kill) (?:off )?{THE_SOUND}(?: off)? (?:on|in|for|from|of) (?P<w2>\S.*?)|shut (?P<w3>\S.*? {A_TAB}) up|take {THE_SOUND} off(?: of)? (?P<w7>\S.*?)|(?P<back>give) (?P<w8>\S.*? {A_TAB}) (?:its|the|some) sound back|(?:turn|shut|switch|cut) (?:off )?(?P<w6>\S.*? {A_TAB})'s (?:sound|audio|volume|noise)(?: off)?|make (?P<w4>\S.*? {A_TAB}) (?:be )?(?:quiet|silent|shut up|stop talking|stop)|(?P<on>turn|put|bring) {THE_SOUND} back on(?: again)?(?: (?:on|in|for|from|of))? (?P<w5>\S.*?)){AFTER}", re.I)
OTHERS = re.compile(rf"(?:(?:all|every)(?: of)? )?(?:the |my )?(?:other|rest of the|rest of my) {A_TAB}s?|every ?thing (?:but|except(?: for)?) (?:this|the current) (?:{A_TAB}|one)|the rest of (?:the|my) {A_TAB}s|(?:all|every one)(?: of)?(?: (?:them|those|these|my tabs|the tabs))? (?:but|except(?: for)?) this(?: {A_TAB}| one)?", re.I)
EVERY_TAB = re.compile(rf"(?:all(?: of)? |every (?:single )?)?(?:the |my |these |those )?{A_TAB}s|every (?:single )?{A_TAB}|all of (?:them|safari)", re.I)


def asked(text):
    """What to do about a tab with sound: ("tab", ("which plays", [], None)), ("tab", ("mute", ["youtube.com"], "named")), or None when it isn't about that."""
    import commands

    said = re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!")
    if LIST.fullmatch(said) and not re.search(r"\b(?:the|show|see|list) tab$", said, re.I) or COUNT.fullmatch(said):
        return "tab", ("count" if COUNT.fullmatch(said) else "list", [], None)
    words = set(re.findall(r"[\w']+", re.sub(rf"^{ASK_TO}", "", said, flags=re.I).lower()))
    if words & {"tabs"} or re.search(r"\bevery (?:single )?tab\b", said, re.I) or re.search(r"\btab list\b|\beverything\b.*\bopen in safari\b", said, re.I):
        if words <= SEEING and A_LOOK.search(said) and words & {"my", "open", "up", "have", "got", "safari", "list", "these"}:
            return "tab", ("list", [], None)
        if ({"how", "many"} <= words or {"number", "of"} <= words) and words <= COUNTING:
            return "tab", ("count", [], None)
    if not re.search(r"\b(?:play\w*|sounds?|nois\w+|music|audio|volume|un-?mute|mute|silence|quiet|hush|video|racket|blasting|blaring|shut)\b", said, re.I):
        return None
    if re.fullmatch(rf"{ASK_TO}(?:mute|silence) (?:whatever|what)(?:'s| is|ever's|ever is)? (?:playing|making {ALL_THAT}{NOISE}){AFTER}", said, re.I):
        return "volume", ("mute", True)  # it could be any app
    both = FIND_IT.fullmatch(said)
    if both:
        return ("tab", ("mute", [], "playing")) if re.match(r"mute|sil", both["v"], re.I) else ("close tabs", ("playing", 0)) if re.match(r"close|shut|kill", both["v"], re.I) else ("tab", ("to sound", [], None))
    if WHICH_PLAYS.fullmatch(said) or words & {"tab", "tabs"} and words <= HEARING and words & {"noise", "noises", "sound", "sounds", "music", "video", "audio", "racket", "playing"} and re.search(r"\b(?:what|what's|which|where|where's|who's)\b", said, re.I) and not re.search(r"\bopen\b", said, re.I):
        return "tab", ("which plays", [], None)
    if TO_THE_SOUND.fullmatch(said) and not re.search(r"\b(?:show me|open|open up|pull up|bring up|find|find me) what's\b", said, re.I):  # that could be a movie
        return "tab", ("to sound", [], None)
    if SHUT_THE_SOUND.fullmatch(said):
        return "close tabs", ("playing", 9 if re.search(r"\btabs\b", said, re.I) else 0)
    match = QUIET.fullmatch(said)
    which = match and next(filter(None, (match[part] for part in ("w", "w2", "w3", "w4", "w5", "w6", "w7", "w8"))), "")
    if which and OTHERS.fullmatch(which):
        return "tab", ("unmute" if match["un"] else "mute", [], "others")
    if which and re.fullmatch(r"the \S.* one", which, re.I) and commands.simple_name(which[4:-4]) in commands.SITES:
        which = which[:-3] + "tab"
    if not which or not re.search(r"\b(?:tabs?|pages?)\b", which, re.I):
        return None
    which = re.sub(r"^(?:just|only) ", "", which, flags=re.I)
    how = "unmute" if match["un"] or match["on"] or match["back"] else "mute"
    if OTHERS.fullmatch(which):
        return "tab", (how, [], "others")
    if EVERY_TAB.fullmatch(which):
        return "tab", (how, [], "all")
    number = GO_TO_IT.fullmatch(which) and re.search(rf"\b{A_TAB}\b", which, re.I) and worth(which)
    if number:
        return "tab", (how, [number], "number")
    if re.fullmatch(rf"(?:this|(?:the )?current)(?: one)?(?: {A_TAB})?|the {A_TAB} (?:i'm|i am) (?:on|in|at|looking at)", which, re.I):
        return "tab", (how, [], "this")
    if re.fullmatch(rf"(?:that|the|my) {A_TAB}", which, re.I):
        return "tab", (how, [], "that")
    if re.fullmatch(rf"the {A_TAB}s? {IS_PLAYING}|{THE_ONE} {IS_PLAYING}", which, re.I):
        return "tab", (how, [], "playing")
    named = re.fullmatch(rf"(?:the |my |that )?(?P<x>\S.*?) {A_TAB}s?", which, re.I)
    found = named and commands.switch_tab(f"go to the {named['x']} tab")
    return ("tab", (how, list(found[1][1]), "named")) if found and found[1][0] == "find" else None


def about_the_sound(said, old):
    """"Mute it", after "which tab is playing?". "Unmute it", after muting one."""
    how = old[1][0]
    if how in ("which plays", "to sound"):
        if how == "which plays" and re.fullmatch(rf"{OPENING}(?:(?:go|switch|jump|hop|head|take me|bring me|get me)(?: over)? (?:to (?:it|that|that one|that tab)|there)|(?:open|pull|bring)(?: up)? (?:it|that|that one|that tab)(?: up)?|show me(?: it| that| that one)?){AFTER}", said, re.I):
            return ("tab", ("to sound", [], None)), "go to the tab that's playing"
        if re.fullmatch(rf"{OPENING}(?:mute|silence|quiet) (?:it|that|that one){AFTER}", said, re.I):
            return ("tab", ("mute", [], "playing")), "mute the tab that's playing"
        if how == "which plays" and re.fullmatch(rf"{OPENING}{SHUT} (?:it|that|that one|that tab){AFTER}", said, re.I):
            return ("close tabs", ("playing", 0)), "close the tab that's playing"
    if how in ("mute", "unmute"):
        back = re.fullmatch(rf"{OPENING}(?:un-?mute(?: (?:it|that|that one|them))?|turn (?:it|that|them|the sound|the sound on it) back on)(?: again)?{AFTER}", said, re.I)
        again = re.fullmatch(rf"{OPENING}mute (?:it|that|that one|them)(?: again)?{AFTER}", said, re.I)
        if back and how == "mute" or again and how == "unmute":
            return ("tab", ("unmute" if back else "mute", *old[1][1:])), "unmute that tab" if back else "mute that tab"
    return None


SEEING = set("show me see view look at let can could i i'd like my the all of open opened up what what's which are is do have got in safari right now tell read off out loud name names list every single please pull bring give them browser currently these those a quick over again on everything page pages tab tabs website websites just here and one by would want wanna to i've remind leave left going running".split())
A_LOOK = re.compile(r"\b(?:show|see|view|look|read|tell|name|names|list|give|pull|bring|what|what's|which)\b", re.I)
COUNTING = SEEING | set("how many that total altogether count number total so far exactly there we".split())
HEARING = SEEING | set("where where's coming from making playing plays noise noises sound sounds music video audio hear hearing something racket it who who's why there someone song loud that this so keeps still background find out it's something's awful annoying horrible weird terrible loud stupid damn dang".split())
LIST = re.compile(rf"{ASK_TO}(?:(?:run|go) (?:me )?through (?:all )?(?:of )?(?:my|the) (?:open )?{A_TAB}s|what(?:'s| is)(?: all)? (?:open|up) (?:in|on) (?:my|the|this) browser|(?:what|which) (?:web ?)?sites (?:do i have|have i got|are)(?: all)? (?:open|up)(?: (?:right now|now|in safari))*|(?:show|see|list)(?: me)? (?:(?:all|every|the|my|of|open) )*tabs?|(?:my |all my |all |open |my open )tabs|(?:my |the )?tabs? list|list (?:of )?(?:my |all |the |open )*tabs){AFTER}", re.I)
COUNT = re.compile(rf"{ASK_TO}count (?:up )?(?:all )?(?:of )?(?:my|the) (?:open )?{A_TAB}s(?: for me)?{AFTER}", re.I)
FIND_IT = re.compile(rf"{ASK_TO}(?:find|see|figure out|look for|check) (?:the {A_TAB} {IS_PLAYING}|(?:which|what) {A_TAB}(?:'s)? {IS_PLAYING})(?:,? and(?: then)?) (?P<v>mute|silence|close|shut|kill|go to|open|switch to) (?:it|that|that one)(?: down| off)?{AFTER}", re.I)
A_SPEAKER = re.compile(r"\b(?P<un>un-?)?mute\b.*\btab\b", re.I)  # what Safari calls the little speaker on a tab
SAFARIS_NUMBER = 'tell application "System Events" to if exists process "Safari" then return unix id of process "Safari"'


def speakers(app):
    """The tabs Safari has put a little speaker on: [{"name": the page's title, "row": which window, "at": its place in the row, "muted": False}]."""
    import buttons

    focused, all_of_them = buttons.ask(app, "AXFocusedWindow", "AXWindows")
    found, looked = [], []
    for window in [focused, *(all_of_them or [])]:
        if not window or window in looked:
            continue
        looked.append(window)
        at, here, front = 0, [], None
        for one in buttons.walk(window, most=1200, seconds=1.5):
            if one.role == "AXWebArea":  # the page has buttons of its own called "mute"
                one.inside = []
            elif one.role in ("AXRadioButton", "AXTab"):
                at += 1
                for part in map(buttons.Facts, one.inside):
                    speaker = part.role == "AXButton" and A_SPEAKER.search(part.name(0))
                    if speaker:
                        here.append({"name": one.title or one.name(), "row": len(looked) - 1, "at": at, "muted": bool(speaker["un"])})
                one.inside = []
            elif one.role == "AXButton" and A_SPEAKER.search(one.name(0)):
                front = {"name": "", "row": len(looked) - 1, "at": 0, "muted": bool(A_SPEAKER.search(one.name(0))["un"])}  # the one by the address, for the tab in front
        found += here or [front] * bool(front)
    return found


def its_program():
    """Safari, wherever you are. None when she can't look."""
    import buttons
    import mac

    place = mac.front()
    number = str(place["pid"] if place["name"] == "Safari" else mac.run(SAFARIS_NUMBER)[1]).strip()
    return buttons.program(number, "Safari") if number.isdigit() and buttons.allowed() else None


def with_sound(tabs):
    """The same, each with its tab out of Safari's own list: [(tab, muted)]. None when she can't look."""
    app, found = its_program(), []
    if app is None:
        return None
    for one in speakers(app):
        left = [tab for tab in tabs if tab not in [each[0] for each in found]]
        same = [tab for tab in left if (tab["title"] == one["name"] if one["name"] else tab["current"])]
        if not same:  # the next video came on, and its name is a moment behind
            rows = windows(tabs)
            same = [tab for tab in (rows[one["row"]] if one["row"] < len(rows) else []) if int(tab["index"]) == one["at"] and tab in left]
        if same:
            found.append((min(same, key=lambda tab: abs(int(tab["index"]) - one["at"])), one["muted"]))
    return found


def flip(how, seconds=1.5):
    """Mutes or unmutes the tab in front, from Safari's Window menu. Pressing the little speaker itself leaves Safari waiting, frozen, until you press a key."""
    import buttons

    app, start = its_program(), time.time()
    while app is not None and time.time() - start < seconds:
        item = next((item for item in buttons.menus(app, only="Window") if re.fullmatch(rf"{how}(?: this)? tab", item.name, re.I)), None)
        if item:
            return buttons.choose(item)
        time.sleep(0.1)  # it takes a moment after changing tabs
    return False


def name_of(tab):
    return called(tab["address"], tab["title"])[1]


def capital(words):
    return words[:1].upper() + words[1:]


def meant(found, which, looks, muted):
    """The ones you mean, out of the tabs with sound. muted: the ones to look for are muted already."""
    import safari

    these = [one for one in found if one[1] == muted]
    here = [one for one in these if one[0]["current"]]
    if which == "others":
        return [one for one in these if not one[0]["current"]]
    if which == "named":
        return [one for one in these if safari.shows(one[0], looks)]
    if which == "number":
        return [one for one in these if one[0]["window"] == windows(LISTED["tabs"])[0][0]["window"] and int(one[0]["index"]) == looks[0]]
    if which == "this" and here or which == "that" and here and len(these) > 1:
        return here
    return these if which in ("all", "playing") or len(these) == 1 else []


def sound(how, looks, which, tabs):
    """"Which tab is playing?", "go to it", "mute it", "unmute it"."""
    import mac
    import safari

    tabs = mine(tabs)
    found = with_sound(tabs)
    if found is None:
        mac.tell("I can't see Safari's row of tabs.")
        return False
    playing = [one[0] for one in found if not one[1]]
    if how == "which plays":
        if not playing:
            quiet = f"{capital(name_of(found[0][0]))} is playing, but it's muted." if found else ""
            return mac.speak(quiet or ("It's not one of your Safari tabs, so it's probably another app." if mac.making_sound() else "Nothing's making a sound right now."))
        if len(playing) == 1:
            one = playing[0]
            LISTED["tabs"] = [tab for row in windows(tabs) for tab in row]
            return mac.speak(f"This one: {name_of(one)}." if one["current"] and in_safari() else f"{capital(name_of(one))}, tab {LISTED['tabs'].index(one) + 1}.")
        return mac.speak(f"{len(playing)} of them: {in_a_row([name_of(one) for one in playing])}.")
    if how == "to sound":
        there = next((one for one in playing if not one["current"] or not in_safari()), None)
        if not there or not safari.go_to(there):
            mac.tell("You're on it already." if playing else "None of your tabs is making a sound.")
            return bool(playing)
        safari.VISITED.append(there["address"])
        mac.tell(f"Switched to {called(there['address'], there['title'])[0]}")
        return True
    LISTED["tabs"] = [tab for row in windows(tabs) for tab in row]
    these = meant(found, which, looks, how == "unmute")
    if not these:
        already = meant(found, which, looks, how != "unmute")
        mac.tell(f"{capital(name_of(already[0][0]))} is {'muted already' if how == 'mute' else 'not muted'}." if already else "2 of them have sound. Say which, like \u201cmute the YouTube tab\u201d." if len(playing) > 1 and which == "that" else f"{'This tab' if which == 'this' else 'That tab'} isn't making a sound." if which in ("this", "that", "named", "number") else "None of your tabs is making a sound.")
        return bool(already)
    here, place, done, away = next((tab for tab in tabs if tab["current"]), None), mac.front(), [], False
    for one in these:
        if away or not one[0]["current"]:  # the menu is only about the tab in front, so she goes there and back
            if not safari.go_to(one[0]):
                continue
            away = True
        if flip(how):
            done.append(one)
    if away and here:
        safari.go_to(here)
    if away and place["name"] != "Safari":
        mac.bring_up(place["name"], seen=False)
    if not done:
        mac.tell("Safari wouldn't let me.")
        return False
    names = in_a_row([name_of(one[0]) for one in done]) if len(done) < 4 else f"{len(done)} tabs"
    mac.tell(f"Muted {names}." if how == "mute" else f"{capital(names)} {'has' if len(done) == 1 else 'have'} sound again.")
    return True


# ---------------------------------------------------------------- showing it


def still_there(numbers, tabs):
    """The tabs behind those numbers, as they are now: [tab or None]."""
    found = []
    for number in numbers:
        one = LISTED["tabs"][number - 1]
        same = [tab for tab in tabs if tab["window"] == one["window"] and tab["address"] == one["address"] and tab not in found]
        same = same or [tab for tab in tabs if tab["window"] == one["window"] and tab["title"] == one["title"] and one["title"] and tab not in found]
        found.append(min(same, key=lambda tab: abs(int(tab["index"]) - int(one["index"])), default=None))
    return found


def put_up(lines):
    """A list stays up long enough to read."""
    import hud

    words = "\n".join(lines) if isinstance(lines, list) else lines
    print(words)
    hud.SAID.append(words)
    return hud.show(words, 6 + 1.2 * len(words.splitlines()), lines=True) or True


def show(how, tabs, numbers=()):
    """"list", "count", or "which" with the numbers it could be."""
    import aware
    import mac

    if how == "which":
        import safari

        there = [number for number, tab in zip(numbers, still_there(numbers, tabs)) if tab]  # some can be closed since
        if not there:
            mac.tell("Those are closed now.")
            return False
        if len(there) == 1:
            return safari.switch_tab("listed", there, None)
        numbers = there
        put_up(["Which one?", *written(windows(LISTED["tabs"]), numbers), "Say the number."])
        return True
    if how == "where":
        return mac.speak(f"{capital(name_of(LISTED['tabs'][numbers[0] - 1]))} is number {numbers[0]}." if len(numbers) == 1 else f"Numbers {in_a_row([str(number) for number in numbers])}.")
    if how == "what":
        if numbers[0] > len(LISTED["tabs"]):
            return mac.speak(f"There are only {len(LISTED['tabs'])} on the list.")
        tab = LISTED["tabs"][numbers[0] - 1]
        name = re.sub(r" \(([^()]+)\)$", lambda site: f", {'in' if re.match('Google (?:Docs|Sheets|Slides)', site[1]) else 'on'} {site[1]}", called(tab["address"], tab["title"])[0])
        return mac.speak(f"Number {numbers[0]} is {name}.")
    tabs = mine(tabs)
    LISTED["tabs"] = [tab for row in windows(tabs) for tab in row]
    if how == "count":
        return mac.speak(how_many(tabs))
    shown, said = listed(tabs)
    return mac.speak(said, shown) if out_loud(aware.NOW.get("said", "")) else put_up(shown)
