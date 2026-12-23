"""Your own phrases: "When I say morning routine, open TradingView and Gmail."

They're kept in my_shortcuts.json in this folder, in plain words, so you can read them or change them there.
Saying the phrase is the same as saying what it stands for, so a shortcut can only do what you could ask for anyway.
"""

import json
import re
import time
from pathlib import Path

import sounds
from hud import tell

FILE = Path(__file__).resolve().parent / "my_shortcuts.json"
KEPT = {"read": -1.0, "phrases": {}}

VERB = (
    r"(?:open|pull|bring|go|head|take|show|play|pause|stop|start|turn|set|type|write|search|look|find|get|close|quit|hide|mute|unmute|scroll|click|press|put|move|read|remind|launch|check|ask|tell|send|make|switch|skip|lock|copy|paste|save|add|note|give|"
    r"summarize|explain|find out|figure out|draft|compare|analyze|refresh|zoom|full screen|dim|brighten)"
)
SPLIT = re.compile(rf"^(?:(?:opens|pulls|brings|goes|takes|shows|plays|turns|sets|types|searches|looks|finds|gets|closes|puts|asks|tells|starts|reads|mutes|quits|hides)\b|{VERB}\b)", re.I)
TEACH = re.compile(r"^(?:when(?:ever)?|if|any ?time|every ?time|each time|from now on,? when) i (?:just |ever )?say[\s,:]+(?P<rest>\S.*)$", re.I)
MAKE = re.compile(r"^(?:make|create|add|set up|save|teach yourself)(?: me)?(?: a)?(?: new)? (?:voice )?(?:shortcut|short cut|command|macro|routine)(?: (?:called|named|for))?[\s,:]+(?P<n>.+?)(?:[\s,]+(?:that|to|which|and have it|and it should|so (?:that )?it)\s+|\s*[:,]\s*)(?P<c>\S.*)$", re.I)
MEANS = re.compile(r"^(?P<n>.{2,40}?)[\s,]+(?:should mean|now means|means|is short for)[\s,:]+(?P<c>\S.*)$", re.I)
FORGET = re.compile(r"^(?:forget|delete|remove|get rid of|erase|drop)(?: about)? (?:the |my )?(?:(?:shortcut|short cut|command|routine|phrase)(?: (?:called|named|for))? )?(?P<n>.+?)(?: (?:shortcut|short cut|command|phrase))?$", re.I)
LIST = re.compile(r"^(?:(?:what|which)(?: are)?(?: all)? (?:my |the )?(?:shortcuts|short cuts)(?: (?:do i have|have i (?:made|set up)|are there))?|(?:list|show|read|tell)(?: me)? (?:all )?(?:of )?(?:my |the )?(?:shortcuts|short cuts)|my shortcuts)$", re.I)
START = re.compile(r"^(?:(?:please|ok|okay|alright|hey|shannon|let's|can you|could you|do|run|start|begin|launch|time for|it's time for|go ahead and|kick off|the|my)[\s,]+)+", re.I)
NOT_ALLOWED = {"scratch that", "never mind", "nevermind", "stop listening", "cancel", "cancel that", "stop", "claude", "shannon", "it", "that", "this", "yes", "no"}


def plain(name):
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s']", " ", name.lower().replace("’", "'"))).strip()


def saved():
    """Everything you've taught it, reading the file again if it changed."""
    try:
        changed = FILE.stat().st_mtime
    except OSError:
        changed = 0.0
    if changed != KEPT["read"]:
        KEPT.update(read=changed, broken=False)
        try:
            found = json.loads(FILE.read_text(encoding="utf-8")) if changed else {}
            KEPT["phrases"] = {plain(name): str(meaning) for name, meaning in found.items() if plain(name)}
        except (OSError, ValueError, AttributeError):
            print("I couldn't read my_shortcuts.json, so your shortcuts are off until it's fixed.")
            KEPT["phrases"], KEPT["broken"] = {}, True
    return KEPT["phrases"]


def keep(phrases):
    fresh = FILE.with_suffix(".new")
    fresh.write_text(json.dumps(phrases, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if KEPT.get("broken"):  # maybe you can still fix it
        FILE.replace(FILE.with_name("my_shortcuts.broken.json"))
    fresh.replace(FILE)  # all of it or none of it, even if the Mac stops halfway
    KEPT["read"] = -1.0


def hints():
    """Your phrases, for the speech model to listen for."""
    return "".join(f", {name}" for name in list(saved())[-20:])


def expand(text):
    """What a phrase of yours stands for, or None. A phrase that only sounds the same counts too."""
    phrases = saved()
    said = plain(text)
    if not phrases or not said or len(said.split()) > 9:
        return None
    for name in (said, plain(START.sub("", said)), plain(re.sub(r" (?:please|now|for me)$", "", START.sub("", said)))):
        if name in phrases:
            return phrases[name]
    heard = sounds.sounds(START.sub("", said))
    if len(heard) < 5:
        return None
    ranked = sorted((sounds.distance(heard, sounds.sounds(name), 0.2 * len(heard)) / len(heard), name) for name in phrases if abs(len(name) - len(START.sub("", said))) <= 4)
    return phrases[ranked[0][1]] if ranked and ranked[0][0] <= 0.12 else None


def clean(command):
    """"then you should open Gmail" -> "open Gmail"."""
    command = re.sub(r"^(?:(?:then|that|it|you|i|please|just|also|and|should|want|means?|to|do this|do|have|can|could|would|will|go ahead and|the following)\b[\s,:]*)+(?=\w)", "", command.strip(" ,.:"), flags=re.I)
    command = re.sub(r"(^|\b(?:and|then|also),? |, )(open|pull|bring|show|play|turn|set|type|look|find|get|close|put|ask|tell|start|read|mute|quit|take|hide|pause|lock|click|scroll|make)s\b", r"\1\2", command, flags=re.I)
    return re.sub(r"(^|\b(?:and|then|also),? |, )(go|search)es\b", r"\1\2", command, flags=re.I)


def lesson(text, by_name, does):
    """("teach", (phrase, what it means)), ("forget", phrase), ("shortcuts", None), or None if you weren't talking about shortcuts.

    does(text) is True when Shannon can do that by itself. Without "Shannon" in front, "when I say..." has to be clearly a lesson,
    because it could also be something you're telling Claude.
    """
    text = re.sub(r"\s+", " ", text.replace("’", "'")).strip(" ,.?!")
    if LIST.match(text):
        return "shortcuts", None
    forgetting = FORGET.match(text)
    if forgetting and (plain(forgetting["n"]) in saved() or plain(re.sub(r" routine$", "", forgetting["n"])) in saved()):
        return "forget", plain(forgetting["n"]) if plain(forgetting["n"]) in saved() else plain(re.sub(r" routine$", "", forgetting["n"]))
    match = TEACH.match(text)
    name = command = ""
    if match:
        rest = match["rest"]
        apart = re.match(r"^[\"“'](?P<n>[^\"”]{1,60}?)[,.]?[\"”']\s*[,:]?\s*(?P<c>\S.*)$|^(?P<n2>[^,:]{1,60}?)\s*[,:]\s*(?P<c2>\S.*)$", rest)
        words = rest.split()
        at = next((i for i in range(1, min(6, len(words) - 1)) if SPLIT.match(" ".join(words[i:]))), None)
        ways = [(apart["n"] or apart["n2"], apart["c"] or apart["c2"])] if apart else []
        ways += [(" ".join(words[:at]), " ".join(words[at:]))] if at else []
        if ways:  # "morning routine open TradingView, Gmail and Notes": the comma isn't always where the phrase ends
            name, command = next((way for way in ways if does(clean(way[1]))), ways[0])
    else:
        match = MAKE.match(text) or by_name and MEANS.match(text)
        if match and not re.match(r"(?:in|on|for|to|that|which|with|of|from|using|and)\b", match["n"], re.I) and (by_name or re.search(r"\bshort ?cut\b", text[: match.start("c")], re.I)):
            name, command = match["n"], match["c"]
    name, command = plain(re.sub(r"^(?:the words? |the phrase )", "", name, flags=re.I)), clean(command)
    if not name or not command or len(name.split()) > 6 or len(command.split()) > 45 or name in NOT_ALLOWED:
        return None
    if not by_name and not MAKE.match(text) and (name not in saved() and does(name) or not does(command)):
        return None  # "if I say now, that means the same tab" is something for Claude to build
    return "teach", (name, command)


def teach(what):
    name, command = what
    import commands

    keep({**saved(), name: command})
    commands.HINTS += f", {name}"
    tell(f"Got it. \"{name.capitalize()}\" means: {command}")
    return True


def forget(name):
    keep({n: c for n, c in saved().items() if n != name})
    tell(f"Forgotten: {name}")
    return True


def read_out(_):
    import mac

    phrases = saved()
    if not phrases:
        return mac.speak("You don't have any shortcuts yet. Say: Shannon, when I say morning routine, open TradingView and Gmail.")
    return mac.speak(f"You have {len(phrases)}. " + ". ".join(f"{name.capitalize()}: {command}" for name, command in list(phrases.items())[:12]) + ".")


DOES = {"teach": teach, "forget": forget, "shortcuts": read_out}
