"""What Shannon picks up as you use it.

From Claude: when you ask for something Shannon doesn't know and Claude does it with Shannon's hands, Shannon remembers what you said
and what worked. The next time you say it, or something like it with another name in it, Shannon does it alone, right away.
From you: when it mishears a name and you correct it, it remembers what you meant. It also keeps count of the charts, sites and apps
you use, and leans towards those when a name isn't clear.

It's all in my_lessons.json in this folder, in plain words, and nothing leaves your computer. "What have you learned?" tells you.
"No" right after it did something it learned makes it forget that one, and "forget everything you learned" starts over.
A lesson can only do what you could ask for out loud anyway, and Shannon's rules still hold.
"""

import json
import re
import time
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import links
import meaning
import sounds
import stocks
from hud import tell

FILE = Path(__file__).resolve().parent / "my_lessons.json"
KEPT = globals()  # these survive when Shannon picks up new versions of its files
ASKED = KEPT.get("ASKED", {})  # the last thing that went to Claude, and what Claude has done about it since
USED = KEPT.get("USED", {})  # the lesson Shannon just used, so "no" can undo it
LATEST = KEPT.get("LATEST", {})  # the last thing it learned
SWAPPED = KEPT.get("SWAPPED", [])  # names it just put right by itself: [(when, what it heard, what it took it for)]
CACHE = {"read": None, "what": None, "broken": False}
BUSY = []  # not empty while it's checking a lesson, so a lesson can't lead to another one

PROMPT = 90  # seconds. What Claude does later than that isn't about what you said
MOST_STEPS = 4
MOST_WORDS = 14
MANY = 400  # how many lessons to keep
NOT_LEARNED = {"type", "fill", "key", "refuse", "checkup", "voice test", "set up", "faster", "connect", "teach", "forget", "shortcuts", "lessons", "leave it", "ask about", "claude", "new chat", "look", "read", "shortcut"}


# ---------------------------------------------------------------- the notebook


def saved():
    """Everything it has learned, reading the file again if it changed."""
    try:
        changed = FILE.stat().st_mtime_ns
    except OSError:
        changed = 0
    if CACHE["what"] is None or changed != CACHE["read"]:
        CACHE.update(read=changed, broken=False)
        try:
            found = json.loads(FILE.read_text(encoding="utf-8")) if changed else {}
            found = found if isinstance(found, dict) else {}
        except (OSError, ValueError):
            print("I couldn't read my_lessons.json, so I'm going without it until it's fixed.")
            found, CACHE["broken"] = {}, True
        phrases = [one for one in found.get("phrases") or [] if isinstance(one, dict) and one.get("said") and one.get("does")]
        CACHE["what"] = {"phrases": phrases, "heard": dict(found.get("heard") or {}), "names": dict(found.get("names") or {}), "off": bool(found.get("off"))}
    return CACHE["what"]


def keep(what):
    try:
        fresh = FILE.with_suffix(".new")
        fresh.write_text(json.dumps(what, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        if CACHE["broken"]:  # maybe you can still fix it
            FILE.replace(FILE.with_name("my_lessons.broken.json"))
        fresh.replace(FILE)  # all of it or none of it, even if the Mac stops halfway
        CACHE.update(read=FILE.stat().st_mtime_ns, what=what, broken=False)
    except OSError:
        pass


# ---------------------------------------------------------------- the words that matter


@lru_cache(4000)
def apart(text):
    text = re.sub(r"\s+", " ", text.replace("’", "'").replace("‘", "'")).strip()
    for _ in range(2):
        shorter = meaning.TAIL.sub("", meaning.DROP.sub("", text + " ").strip(" .,!?")).strip(" .,!?")
        if not shorter or shorter == text:
            break
        text = shorter
    return tuple(word for word in (piece.strip(".,!?;:\"“”()") for piece in text.split()) if word)


def pieces(text):
    """The words you said, without "hey can you" and "for me please"."""
    return list(apart(text))


@lru_cache(4000)
def sound(text):
    return sounds.sounds(text)


def low(words):
    return [word.lower() for word in words]


NOT_IN_A_NAME = set("and then because so if when which but that before after until till while where i we they he she is are was were have has had will would should could gonna".split())
LITTLE_WORDS = set(
    "a an the my your our his her their this that these those it its me you i we us he she him them they to of for on in at with from by about into onto as and or but so if then than up down out off over back is are was were be been am do does did done have has had can could will "
    "would should may might please now just again some any all more most no not yes here there what which who when where why how one ones".split())
PLAIN_WORDS = LITTLE_WORDS | set(  # everyday words that are never the name in a sentence
    "new thing things stuff page pages tab tabs window windows app apps video videos song songs music track chart charts graph picture pictures photo photos screen site website link links button search find look show pull open close go goes play get put turn make set give take bring send text call tell ask "
    "note notes timer reminder reminders remind minute minutes hour hours second seconds first last next previous left right top bottom side big bigger small smaller loud louder quiet quieter volume sound file files folder start stop keep let want need like good bad real really".split())
FOR_CLAUDE = re.compile(  # what you'd want an answer to, a judgment, or something made. Doing a step or two on the Mac isn't the whole of it
    r"^(?:what|who|whose|whom|why|how|when|where|which|is|are|am|was|were|do|does|did|can i|could i|should|would|will|has|have|had|isn't|aren't|wasn't|explain|tell|describe|summari[sz]e|analy[sz]e|compare|write|draft|rewrite|translate|think|help|teach|read|figure|research|calculate|work|walk me|"
    r"keep|build|add|fix|make|create|change|update|improve|code|test|deploy|implement|design|finish|remove|rename|refactor|redo|rebuild|upgrade|push|commit|check|look|see|save|send|email|reply|schedule|book|buy|sell|order|pay|sign|post|publish|delete|clean|use|install|download|upload|attach|"
    r"let me know|claude|i (?:think|feel|wonder|was|just|had|have a question|don't|can't|like|love|hate)|thanks|thank you|hello|good (?:morning|night|afternoon|evening|job)|sure|nice|cool|great|perfect|awesome|you|he|she|they|we|it|it's|that's|there|there's|this|that|these|those|"
    r"go ahead|proceed|continue|again|once more|same|both|all|either|done|ready|start|begin|try|retry|first|second|third|last|next|left|right|option|number|whatever|your|surprise|sounds)\b"
    r"|\b(?:tell me|explain|let me know|find out|figure out|do you|did you|are you|you're|summari[sz]e|compare|cheapest|which|why|your (?:thoughts|opinion|take)|instead|if|unless|whenever|every ?time|each time|the (?:one|ones) (?:that|with|about|from)|"
    r"(?:summary|rundown|breakdown|overview|recap|opinion|explanation|idea|ideas|list) of|and (?:see|check|tell|ask|write|then)|it|that|this|them|those|these|there|here|he|she|him|her|they|(?:first|second|third|last|other|next|same) (?:one|thing))\b", re.I)
WRONG = re.compile(  # how you'd start the next sentence if that wasn't it
    r"^(?:(?:oh|uh|um|hey|wait|shannon|claude|but|well|okay|ok)[\s,.!]+)*(?:no\b(?! problem| worries)|nope|nah|wrong|not (?:that|this|the|what)|that's (?:not|wrong)|that isn't|i (?:said|meant?|didn't)|undo|go back|close (?:that|it|this)|stop|cancel|never ?mind|scratch|don't)\b", re.I)
OBJECTS = re.compile(  # "no", and nothing else
    r"^(?:(?:no|nope|nah|stop|wait|wrong|whoa|hey|shannon|claude|uh|um|oh|that's|that is|that was)[\s,.!]+)*(?:no|nope|nah|wrong(?: one)?|not (?:that|it|right|what i (?:meant|wanted|asked(?: for)?|said))(?: one)?|don't do that|forget (?:that|it)|bad|not even close|"
    r"that's (?:wrong|not (?:it|right|what i (?:meant|wanted|asked(?: for)?|said))))(?:[\s,.!]+(?:no|nope|shannon|please|at all|that's wrong|not that|bro|man|dude))*[\s.!]*$", re.I)


def an_order(text):
    """True when doing something is all you asked for, and it means the same thing every time: "throw on some jazz", not "what do you think of jazz?" or "open that one"."""
    words = pieces(text)
    return bool(words) and len(words) <= MOST_WORDS and not text.rstrip().endswith("?") and any(word not in PLAIN_WORDS and len(word) > 2 for word in low(words)) and not FOR_CLAUDE.search(" ".join(words))


# ---------------------------------------------------------------- from Claude


def asked(text, attached=False):
    """This just went to Claude."""
    settle()
    ASKED.clear()
    ASKED.update(said=text, when=time.time(), last=time.time(), did=[], other=attached, looked=False)


def did(what, kinds=()):
    """Claude just did this with Shannon's hands, and it worked. what: a sentence, {"go": address} or {"press": name}. None is something that can't be done again blindly."""
    if ASKED and time.time() - ASKED["last"] > PROMPT:  # that's about something else, like a message you typed
        settle()
        ASKED.clear()
    if not ASKED:
        return
    if what is None or set(kinds) & NOT_LEARNED:
        ASKED["other"] = True
    elif not ASKED["did"] or ASKED["did"][-1] != what:
        ASKED["did"].append(what)
    ASKED.update(last=time.time(), looked=False)


def looked():
    """Claude read the screen."""
    if ASKED:
        ASKED["looked"] = True


def answered():
    """Claude put something on your screen. After reading the page, that's an answer, so doing the steps again wouldn't be enough."""
    if ASKED and ASKED.get("looked"):
        ASKED["other"] = True


def ready():
    return bool(ASKED and ASKED["did"] and not ASKED["other"] and len(ASKED["did"]) <= MOST_STEPS)


def settle(next_said=""):
    """Learns from the last thing Claude did for you, unless you just said it was wrong. voice.py calls this when you say the next thing, or after a quiet minute."""
    if ready() and LEARN.fullmatch(re.sub(r"\s+", " ", next_said.replace("\u2019", "'")).strip(" ,.?!")):
        return None  # "remember that for next time" is about this one
    in_the_middle = next_said and ASKED and time.time() - ASKED["last"] < 5
    worth_it = ready() and not in_the_middle and an_order(ASKED["said"]) and not saved()["off"] and not WRONG.match(next_said.strip())
    one = learn(ASKED["said"], ASKED["did"]) if worth_it else None
    if next_said or one:
        ASKED.clear()
    return one


def quiet():
    """Nothing has happened for a while."""
    if ASKED and time.time() - ASKED["last"] > PROMPT:
        settle()
        ASKED.clear()


def learn(said, does):
    """Writes it down. What Claude did most recently is what counts."""
    import commands

    words = pieces(said)
    if not words or len(words) > MOST_WORDS or commands.would_do(" ".join(words)):
        return None  # Shannon knows it by now
    what = saved()
    same = next((one for one in what["phrases"] if low(pieces(one["said"])) == low(words)), None)
    does = [dict(step) if isinstance(step, dict) else step for step in does]
    if same:
        same.update(times=same.get("times", 1) + (same["does"] == does), does=does, kind=kind_of(does), day=time.strftime("%Y-%m-%d"))
    else:
        same = {"said": " ".join(words), "does": does, "kind": kind_of(does), "times": 1, "used": 0, "day": time.strftime("%Y-%m-%d")}
        what["phrases"] = [*what["phrases"], same][-MANY:]
    keep(what)
    LATEST.clear()
    LATEST.update(said=same["said"], when=time.time())
    return same


def you_meant(heard, meant):
    """You said yes to "Did you mean...?", so next time those words are enough. Only those: they were heard wrong, so nothing else follows from them."""
    if saved()["off"]:
        return
    one = learn(heard, [meant])
    if one:
        one.update(exact=True, yours=True)
        keep(saved())
    LATEST.clear()


def in_words(does):
    """What it does, so you can read it."""
    return ", then ".join(step if isinstance(step, str) else f"open {step['go']}" if "go" in step else f"press {step['press']}" for step in does)


# ---------------------------------------------------------------- doing it alone


def actions_for(does):
    """[what Shannon would do for each step], or None if it doesn't know one of them. Changes nothing."""
    import commands

    steps = []
    for step in does:
        if isinstance(step, dict):
            steps.append(("url", step["go"]) if "go" in step else ("press", (step["press"], "")))
            continue
        action = commands.would_do(step)
        if not action:
            return None
        steps += action[1] if action[0] == "steps" else [action]
    return steps


def kind_of(does):
    """What sort of thing it is, so "throw on some Zach Bryan" only counts as the same if it lands on the same site."""
    import commands

    kinds = []
    for kind, value in actions_for(does) or []:
        pages = [str(page) for page in ([value] if kind == "url" else value if kind == "urls" else [])]
        kinds += [f"{kind} {'chart' if page.startswith(commands.CHART_PAGE) else 'site' if page in commands.HOME_PAGES else urlparse(page).netloc}" for page in pages] or [kind]
    return ", ".join(kinds)


def shared(words, steps):
    """The names that are in both what you said and what was done: [(start, end)] in words. "Morgan Wallen" in "throw on some Morgan Wallen" and "play Morgan Wallen on Spotify"."""
    return spots_in(tuple(words), tuple(step for step in steps if isinstance(step, str)))


@lru_cache(2000)
def spots_in(words, steps):
    taken, spots = set(), []
    said = low(words)
    for step in steps:
        there = low(pieces_of_step(step))
        best = max(SequenceMatcher(None, said, there, autojunk=False).get_matching_blocks(), key=lambda block: sum(word not in PLAIN_WORDS for word in said[block.a : block.a + block.size]), default=None)
        if not best or not best.size:
            continue
        start, end = best.a, best.a + best.size
        while start < end and said[start] in LITTLE_WORDS:
            start += 1
        while end > start and said[end - 1] in LITTLE_WORDS:
            end -= 1
        if start < end and any(word not in PLAIN_WORDS for word in said[start:end]) and not taken & set(range(start, end)):
            taken |= set(range(start, end))
            spots.append((start, end))
    return sorted(set(spots))[:2]


def pieces_of_step(step):
    return [word.strip(".,!?;:\"“”()") for word in step.split()]


def fill(step, old, new):
    """"play Morgan Wallen on Spotify", with another name in it."""
    return re.sub(rf"(?<![\w]){re.escape(old)}(?![\w])", lambda _: new, step, flags=re.I)


def fits(one, words):
    """What to do for these words if they're this lesson with another name in it, or None."""
    lesson = pieces(one["said"])
    spots = shared(lesson, one["does"])
    if not spots or one.get("exact"):
        return None
    pattern, at = [], 0
    for start, end in spots:
        pattern += [re.escape(word) for word in low(lesson[at:start])]
        pattern.append(rf"(?P<x{len(pattern)}>\S+(?: \S+){{0,{max(3, end - start + 2) - 1}}}?)")
        at = end
    pattern += [re.escape(word) for word in low(lesson[at:])]
    if sum(not part.startswith("(?P") for part in pattern) == 0:
        return None
    match = re.fullmatch(" ".join(pattern), " ".join(low(words)))
    if not match:
        return None
    does = list(one["does"])
    for (start, end), name in zip(spots, sorted(match.groupdict(), key=lambda key: int(key[1:]))):
        first = len(" ".join(low(words))[: match.start(name)].split())
        new = words[first : first + len(match[name].split())]
        begins = low(lesson[start : start + 1])[0] in LITTLE_WORDS
        if low(new)[0] in LITTLE_WORDS and not begins or any(word in NOT_IN_A_NAME or re.search(r"\w'(?:re|m|ll|ve|d|t)$|^(?:it|that|there|he|she|what|who)'s$", word) for word in low(new)):
            return None
        does = [fill(step, " ".join(lesson[start:end]), " ".join(new)) if isinstance(step, str) else step for step in does]
    return does


def recall(text):
    """(the lesson, what to do) for something Claude has done for you before, or None. Changes nothing."""
    if BUSY or not saved()["phrases"] or saved()["off"]:
        return None
    BUSY.append(text)
    try:
        return look_back(text)
    finally:
        BUSY.clear()


def look_back(text):
    import commands

    what, words = saved(), pieces(text)
    if not words or len(words) > MOST_WORDS + 4:
        return None
    said = low(words)
    for one in reversed(what["phrases"]):
        if low(pieces(one["said"])) == said:
            return (one, one["does"]) if actions_for(one["does"]) else None
    if text.rstrip().endswith("?"):
        return None
    for one in reversed(what["phrases"]):
        does = fits(one, words)
        if does and kind_of(does) == one.get("kind") and all(isinstance(step, dict) or commands.how_sure(step) == 2 for step in does):
            return one, does
    heard = sound(" ".join(said))  # the same words, heard a little differently
    if len(heard) >= 6:
        for one in reversed(what["phrases"]):
            like = sound(" ".join(low(pieces(one["said"]))))
            if abs(len(like) - len(heard)) <= 2 and sounds.distance(heard, like, 0.12 * len(heard)) <= 0.12 * len(heard):
                return (one, one["does"]) if actions_for(one["does"]) else None
    return None


def action(text):
    """What to do about it alone, or None to ask Claude."""
    found = recall(text)
    if not found:
        return None
    import commands

    one, does = found
    steps = []
    for step in does:
        done = ("url", step["go"]) if isinstance(step, dict) and "go" in step else ("press", (step["press"], "")) if isinstance(step, dict) else commands.parse(step)
        if not done:
            return None
        steps += done[1] if done[0] == "steps" else [done]
    USED.clear()
    USED.update(said=one["said"], text=text, when=time.time(), same=does == one["does"], new=not one.get("used"), yours=bool(one.get("yours")))
    one["used"] = one.get("used", 0) + 1
    keep(saved())
    return steps[0] if len(steps) == 1 else ("steps", steps)


def just_used():
    return bool(USED) and time.time() - USED["when"] < 45


def unlearn():
    """"No", right after it did something it had learned. Returns what you'd said, so it can go to Claude instead."""
    what = saved()
    if USED["same"]:
        what["phrases"] = [one for one in what["phrases"] if one["said"] != USED["said"]]
    else:  # it was right about the first one, and wrong to use it for this
        for one in what["phrases"]:
            if one["said"] == USED["said"]:
                one["exact"] = True
    keep(what)
    text = USED["text"]
    USED.clear()
    return text


# ---------------------------------------------------------------- names you had to correct


def known(name):
    import commands

    plain = " ".join(low(pieces(name)))
    return plain in commands.SYMBOLS or name.upper() in commands.TICKERS or plain in commands.SITES or plain in commands.APPS or all(word in PLAIN_WORDS or word in meaning.learned()["known"] for word in plain.split())


def away(one, other):
    """How different two names sound, from 0 (the same) to 1."""
    a, b = sound(one.lower()), sound(other.lower())
    longest = max(len(a), len(b), 1)
    return min(1.0, sounds.distance(a, b, longest) / longest)


def heard_as(before, meant):
    """The part of the last sentence that sounds like what you meant: "NCL" in "pull up a chart of NCL", when you meant MCL. "" if nothing does."""
    words = [word.strip(".,!?;:\"“”()") for word in before.split()]
    spans = [" ".join(words[i:j]) for i in range(len(words)) for j in range(i + 1, min(len(words), i + 4) + 1)]
    ranked = sorted((away(span, meant), abs(len(span.split()) - len(meant.split())), span) for span in spans if any(word.lower() not in LITTLE_WORDS for word in span.split()))
    return ranked[0][2] if ranked and ranked[0][0] <= 0.34 and ranked[0][2].lower() != meant.lower() else ""


def said_again(before, now):
    """(what it heard, what you meant) when you repeat yourself right away with one name different: "pull up NCL", then "pull up MCL"."""
    a, b = ([word.strip(".,!?;:\"“”()") for word in text.split()] for text in (before, now))
    changes = [change for change in SequenceMatcher(None, low(a), low(b), autojunk=False).get_opcodes() if change[0] != "equal"]
    if len(changes) != 1 or changes[0][0] != "replace":
        return None
    _, i, j, k, m = changes[0]
    heard, meant = " ".join(a[i:j]), " ".join(b[k:m])
    return (heard, meant) if j - i <= 4 and m - k <= 4 and len(a) - (j - i) >= 1 and away(heard, meant) <= 0.34 else None


def correct(heard, meant):
    """Remembers a mishearing. Once is enough when what it heard isn't a name of its own, and twice when it is."""
    heard, meant = " ".join(pieces_of_step(heard)), " ".join(pieces_of_step(meant))
    what = saved()
    if not heard or not meant or what["off"] or heard.lower() == meant.lower() or len(meant) < 2 or not known(meant) and not re.search(r"[A-Z0-9]", meant):
        return False
    if all(word in PLAIN_WORDS for word in low(heard.split())) or len(heard.split()) == 1 and heard.lower() in meaning.learned()["known"]:
        return False  # "close" and "clothes": an everyday word has to stay what it is
    back = what["heard"].get(meant.lower())
    if back and back["meant"].lower() == heard.lower():  # it had learned this the wrong way around
        del what["heard"][meant.lower()]
        keep(what)
        return False
    one = what["heard"].get(heard.lower())
    times = one["times"] + 1 if one and one["meant"].lower() == meant.lower() else 1
    sure = times >= (2 if known(heard) else 1)
    what["heard"][heard.lower()] = {"meant": meant, "times": times, "sure": sure}
    keep(what)
    return sure


def how_you_say(heard, meant):
    """From the voice test, where it's certain what you meant. Only for charts, so "night" can be Nike there and stay night everywhere else."""
    heard, meant = " ".join(pieces_of_step(heard)), " ".join(pieces_of_step(meant))
    what = saved()
    if what["off"] or not heard or heard.lower() == meant.lower() or heard.lower() in what["heard"] and not what["heard"][heard.lower()].get("only"):
        return False
    what["heard"][heard.lower()] = {"meant": meant, "times": 1, "sure": True, "only": "charts"}
    keep(what)
    return True


def as_a_chart(heard):
    """Where a name counts as a chart's: "a chart of night", "the night chart", "night on TradingView"."""
    name = re.escape(heard)
    return rf"(?P<before>\b(?:charts?|graphs?) (?:of|for|on|from) (?:the |a )?){name}(?=[\s.,!?]*$|\s+on\s+trading ?view)|(?<![\w']){name}(?=(?:'s)? (?:charts?|graphs?)[\s.,!?]*$|\s+on\s+trading ?view)"


def put_right(text):
    """The same sentence, with the names it keeps mishearing as you meant them."""
    what = saved()
    if what["off"]:
        return text
    for heard, one in what["heard"].items():
        if one.get("sure"):
            where = as_a_chart(heard) if one.get("only") == "charts" else rf"(?<![\w'])(?:{re.escape(heard)})(?![\w])"
            better = re.sub(where, lambda match, meant=one["meant"]: (match.groupdict().get("before") or "") + meant, text, flags=re.I)
            if better != text:
                SWAPPED.append((time.time(), heard, one["meant"]))
                del SWAPPED[:-5]
                text = better
    return text


def wrong_swap(meant):
    """"No, I said NCL": it did mean what it sounded like, so stop changing it. True if there was such a thing."""
    for when, heard, took in reversed(SWAPPED):
        if time.time() - when < 90 and (heard.lower() == meant.lower() or away(heard, meant) < away(took, meant)):
            what = saved()
            what["heard"].pop(heard.lower(), None)
            keep(what)
            SWAPPED.clear()
            return True
    return False


# ---------------------------------------------------------------- what you use most


def names_in(done):
    """The charts, sites and apps in something Shannon did."""
    import commands

    names = []
    for kind, value in done[1] if done[0] == "steps" else [done]:
        for page in [value] if kind == "url" else value if kind == "urls" else []:
            page = str(page)
            if page.startswith(commands.CHART_PAGE):
                names += parse_qs(page.partition("?")[2]).get("symbol", [])
            elif stocks.FUND_ON.match(page):  # the page with its cap on it
                names.append(stocks.FUND_ON.match(page)[1].upper())
            elif not links.hands_off(page):
                names.append(urlparse(page).netloc.replace("www.", ""))
        if kind in ("app", "quit") and isinstance(value, str):
            names.append(value)
    return [name for name in names if name]


def count(done, text=""):
    """Keeps count of what you use, and what you call it."""
    what = saved()
    names = names_in(done)
    if not names or what["off"]:
        return
    for name in names:
        times, _, called = [*(what["names"].get(name) or [0, "", ""]), ""][:3]
        what["names"][name] = [min(times + 1, 9999), time.strftime("%Y-%m-%d"), what_you_call(name, text) or called]
    if len(what["names"]) > 300:
        what["names"] = dict(sorted(what["names"].items(), key=lambda one: (one[1][0] > 2, one[1][1]))[-250:])
    keep(what)


def what_you_call(symbol, text):
    """"Nvidia" for NVDA, when that's how you asked for it."""
    import commands

    words = [word.strip(".,!?;:\"“”()") for word in text.split()]
    for size in (4, 3, 2, 1):
        for i in range(len(words) - size + 1):
            name = " ".join(words[i : i + size])
            if name.upper() in commands.TICKERS and commands.TICKERS[name.upper()] == symbol and name.lower() not in commands.SYMBOLS:
                return name.upper()
            if commands.SYMBOLS.get(name.lower()) == symbol:
                return name.upper() if name.upper() in commands.TICKERS else name
    return ""


POPULAR = ("ES", "NQ", "MES", "MNQ", "SPY", "QQQ", "Nvidia", "Tesla", "Apple", "MCL", "MGC", "Palantir", "IonQ", "SPX")  # until it knows yours


def favorites(most=14, funds=6):
    """{the chart's symbol: what you call it} for the charts you use most, topped up with popular ones, and the buffer funds you use."""
    import commands

    used = sorted(((one[0], name, one[2] if len(one) > 2 else "") for name, one in saved()["names"].items() if one[0] > 1), reverse=True) if not saved()["off"] else []
    yours = [one for one in used if one[1] in commands.KNOWN_SYMBOLS]
    found = {name: called or next((ticker for ticker, symbol in commands.TICKERS.items() if symbol == name), name) for _, name, called in yours[:most]}
    for name in POPULAR:
        symbol = commands.SYMBOLS.get(name.lower()) or commands.TICKERS.get(name.upper())
        if symbol and len(found) < most:
            found.setdefault(symbol, name)
    for _, name, _ in [one for one in used if one[1] not in found and stocks.fund_name(one[1])][:funds]:
        found[name] = stocks.fund_name(name)  # "P-Jan"
    return found


def charts_often():
    """True once you've opened charts a handful of times: then a company's name alone means its chart."""
    import commands

    return not saved()["off"] and sum(one[0] for name, one in saved()["names"].items() if name in commands.KNOWN_SYMBOLS or name.isupper()) >= 5


def usual(done):
    """How many times you've used the chart, site or app in this before."""
    names = names_in(done) if done else []
    return max((saved()["names"].get(name, [0])[0] for name in names), default=0) if names and not saved()["off"] else 0


# ---------------------------------------------------------------- talking about it

LEARN = re.compile(
    r"(?:(?:ok|okay|yes|yeah|hey|good|great|perfect|nice|please|shannon|and|now|so|cool|thanks)[\s,.!]+)*(?:(?:can you |you should |please )?(?:learn|remember|save|memorize)(?: how to do)? (?:that|this|it)(?: one)?(?: (?:for|the) next time| from now on)?|remember (?:that|this|it)? ?(?:for|the) next time|(?:next time|from now on),? (?:just )?(?:do (?:that|it|this)|you do (?:that|it))(?: (?:yourself|by yourself|on your own|right away|alone|without claude))?|"
    r"(?:just )?do (?:that|it|this) (?:yourself|by yourself|on your own|alone|without claude)(?: next time)?|(?:you can )?do (?:that|it|this) (?:yourself )?next time)[\s.!]*", re.I)
ABOUT = [(re.compile(ask, re.I), what) for ask, what in (
    (r"(?:(?:so |tell me |show me )*(?:what|which|how (?:much|many))(?: all| else)?(?: (?:things|words|phrases|commands|names|stuff))?(?: new)? (?:have|did|has|do) (?:you|shannon) (?:learn(?:ed|t)?|pick(?:ed)? up|know now|remember)|(?:show|tell|read|give) me (?:what|everything|the things|all the things) (?:that )?you(?:'ve| have)?(?: \w+)? learned|(?:have|did) you learn(?:ed)? anything(?: new)?|(?:your|the) lessons)"
     r"(?: (?:so far|from me|from claude|about me|lately|today|recently|yet|by now|this week|since .*|anything))*", "list"),
    (r"(?:forget|unlearn|clear|delete|erase|wipe|reset|drop) (?:everything|all(?: of)?(?: (?:it|that|the (?:things|stuff|phrases|names)))?|all the (?:things|stuff|phrases|names)|whatever|what)(?: that)?(?: you(?:'ve| have)?(?: ever)? (?:learned|picked up|remembered))(?: (?:so far|from me|from claude|about me))*|(?:start|begin) learning (?:over|from scratch|again from scratch)|(?:clear|erase|reset|wipe) (?:all )?(?:your|the) lessons", "forget all"),
    (r"(?:forget|unlearn|drop|delete) (?:the last (?:thing|one|phrase)(?: you learned)?|what you (?:just )?(?:learned|picked up)(?: just now| last)?|that lesson)|unlearn (?:that|it|this)(?: one)?|don't (?:learn|remember) (?:that|this|it)(?: one)?", "forget last"),
    (r"(?:stop|quit) learning(?: (?:from (?:me|claude)|new (?:things|phrases)|things|anything|stuff|new stuff|phrases|now|please))*|(?:turn|switch) (?:off learning|learning off)|don't learn (?:anything|things|from (?:me|claude)|new things)(?: anymore| please)*", "off"),
    (r"(?:(?:start|keep|resume|continue|go back to) learning(?: (?:again|from (?:me|claude)|new (?:things|phrases)|things|stuff|please|now))*|(?:turn|switch) (?:on learning|learning (?:back )?on)|(?:you can |i want you to )(?:start |keep )?learn(?:ing)?(?: (?:again|from (?:me|claude)|new things|things))*)", "on"),
)]
FORGET = re.compile(r"(?:forget|unlearn|drop|delete)(?: (?:the (?:phrase|lesson)|what you learned))?(?: about)?[\s,]+[\"“]?(?P<x>.+?)[\"”]?(?: means .*)?", re.I)


def about(text, by_name=False):
    """("lessons", ...) when you're talking about what it learned, or None."""
    said = re.sub(r"\s+", " ", text.replace("’", "'")).strip(" ,.?!")
    for ask, what in ABOUT:
        if ask.fullmatch(said) and (by_name or what not in ("on", "forget last") or re.search(r"\b(?:unlearn|lesson|learned|from (?:me|claude)|learning (?:back )?on|on learning)\b", said, re.I)):
            return "lessons", what
    if LEARN.fullmatch(said) and (ready() or LATEST and time.time() - LATEST["when"] < 600):
        return "lessons", "learn"
    match = FORGET.fullmatch(said)
    if match:
        wanted = low(pieces(match["x"]))
        if any(low(pieces(one["said"])) == wanted for one in saved()["phrases"]) or " ".join(wanted) in saved()["heard"] or any(low(pieces(one["meant"])) == wanted for one in saved()["heard"].values()):
            return "lessons", ("forget", " ".join(wanted))
    return None


def learn_now():
    """"Learn that": what Claude just did for you, whatever sort of thing it was."""
    one = learn(ASKED["said"], ASKED["did"]) if ready() else None
    if one:
        ASKED.clear()
        tell(f"Got it. Next time you say \u201c{one['said']},\u201d I'll do it right away: {in_words(one['does'])}.", 8)
        return True
    if LATEST and time.time() - LATEST["when"] < 600:
        tell(f"I've got that one. Next time you say \u201c{LATEST['said']},\u201d I'll do it right away.", 6)
        return True
    tell("There's nothing I can learn from that one. It depended on what was on the screen.", 6)
    return False


def do(what):
    if what == "learn":
        return learn_now()
    if what == "list":
        return read_out()
    lessons = saved()
    if what in ("off", "on"):
        keep({**lessons, "off": what == "off"})
        tell("I'll stop learning new things, and I won't use what I learned. Say \u201cstart learning again\u201d to turn it back on." if what == "off" else "I'm learning as you use me. \u201cWhat have you learned?\u201d tells you what.", 6)
        return True
    if what == "forget all":
        keep({"phrases": [], "heard": {}, "names": {}, "off": lessons["off"]})
        for one in (ASKED, USED, LATEST):
            one.clear()
        tell("Forgotten. I'm starting over.")
        return True
    if what == "forget last":
        name = USED.get("said") or LATEST.get("said") or ""
        ASKED.clear()
        if not name:
            tell("Okay, I won't.")
            return True
    else:
        name = what[1]
    gone = " ".join(low(pieces(name)))
    keep({**lessons, "phrases": [one for one in lessons["phrases"] if " ".join(low(pieces(one["said"]))) != gone], "heard": {heard: one for heard, one in lessons["heard"].items() if heard != gone and one["meant"].lower() != gone}})
    LATEST.clear()
    USED.clear()
    tell(f"Forgotten: {name}")
    return True


def read_out():
    import mac

    what = saved()
    heard = [f"when I hear {heard}, you mean {one['meant']}" for heard, one in what["heard"].items() if one.get("sure")]
    if not what["phrases"] and not heard:
        return mac.speak("Nothing yet. When Claude does something for you that I didn't know, I'll remember how." + (" Learning is off right now." if what["off"] else ""))
    said = []
    if what["phrases"]:
        latest = what["phrases"][-6:][::-1]
        said.append(f"I've learned {len(what['phrases'])} thing{'' if len(what['phrases']) == 1 else 's'} from Claude. " + ("The latest: " if len(what["phrases"]) > 1 else "") + ". ".join(f"\u201c{one['said']}\u201d means {in_words(one['does'])}" for one in latest) + ".")
    if heard:
        said.append("And " + "; ".join(heard[-6:]) + ".")
    return mac.speak("\n".join(said))


DOES = {"lessons": do}
