"""Checks teaching Shannon your own phrases. python3 test_shortcuts.py"""

import tempfile
from pathlib import Path

import commands
import controls
import shortcuts

FILE = shortcuts.FILE  # your own shortcuts are left alone
LESSONS = {  # what you say: (your phrase, what it means), or None when it isn't a lesson
    "Shannon, when I say morning routine, open TradingView and Gmail.": ("morning routine", "open TradingView and Gmail"),
    "When I say morning routine open TradingView, Gmail and Notes": ("morning routine", "open TradingView, Gmail and Notes"),
    "When I say market open, pull up a chart of MNQ and ask Claude what's moving today.": ("market open", "pull up a chart of MNQ and ask Claude what's moving today"),
    "Shannon, study time means open Notes and set a timer for 25 minutes": ("study time", "open Notes and set a timer for 25 minutes"),
    "Make a shortcut called focus mode that opens Notes and mutes the sound": ("focus mode", "open Notes and mute the sound"),
    "Whenever I say good night, you should pause the music and lock my screen": ("good night", "pause the music and lock my screen"),
    "From now on when I say the desk, open TradingView and Notes": ("the desk", "open TradingView and Notes"),
    "Shannon, when I say recap, summarize the market": ("recap", "summarize the market"),
    "If I say now that also needs to be meaning inside of that same dashboard": None,
    "If I just say pull up pictures, that means go to Safari and search on Safari": None,
    "Whenever I say the word, I mean gamma": None,
    "When I say hello, you should say hi back": None,
    "Tell me when I say um too much": None,
    "Shannon, when I say scratch that, open Gmail": None,
}
SAYS = {  # after teaching those: what you say and what it stands for
    "Morning routine.": "open TradingView, Gmail and Notes", "Start my morning routine": "open TradingView, Gmail and Notes", "Shannon, morning routine please": "open TradingView, Gmail and Notes", "Mourning routine": "open TradingView, Gmail and Notes",
    "Good night.": "pause the music and lock my screen", "Study time!": "open Notes and set a timer for 25 minutes", "Recap": "summarize the market", "what's the morning routine of a trader": None, "The market opens at 9:30": None, "good": None,
}


def main():
    commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
    commands.installed_apps = lambda: {"spotify": "Spotify", "notes": "Notes"}
    controls.FRONT.update(app="com.apple.Safari", page="https://www.nytimes.com/a")
    checked = wrong = 0

    def check(what, got, wanted):
        nonlocal checked, wrong
        checked += 1
        if got != wanted:
            wrong += 1
            print(f"FAILED {what!r} -> {got}, expected {wanted}")

    with tempfile.TemporaryDirectory() as folder:
        shortcuts.FILE = Path(folder) / "my_shortcuts.json"
        check("nothing taught yet", shortcuts.expand("morning routine"), None)
        for text, wanted in LESSONS.items():
            got = commands.parse(commands.fix_words(text))
            check(text, got and got[0] == "teach" and got[1] or None, wanted)
            if wanted and got:
                shortcuts.teach(got[1])
        for text, wanted in SAYS.items():
            check(text, shortcuts.expand(text), wanted)
        check("a shortcut is something it knows", commands.how_sure("Morning routine"), 2)
        check("what it opens", [kind for kind, _ in commands.parse(shortcuts.expand("morning routine"))[1]], ["url", "url", "app"])
        check("asks Claude at the end", commands.parse(shortcuts.expand("market open"))[1][-1], ("claude", "What's moving today"))
        check("the list", commands.parse("What are my shortcuts?"), ("shortcuts", None))
        check("forgetting one", commands.parse("Forget my morning routine"), ("forget", "morning routine"))
        shortcuts.forget("morning routine")
        check("it's gone", shortcuts.expand("morning routine"), None)
        check("forgetting something else is for Claude", commands.parse("Forget the last part"), None)
        check("the others are still there", len(shortcuts.saved()), 6)
        shortcuts.FILE.write_text("not json", encoding="utf-8")
        check("a broken file turns them off", shortcuts.expand("good night"), None)
        shortcuts.teach(("recap", "summarize the market"))
        check("a new one starts a new file, and the broken one is kept", (shortcuts.expand("recap"), (Path(folder) / "my_shortcuts.broken.json").read_text(encoding="utf-8")), ("summarize the market", "not json"))
        shortcuts.teach(("wrap up", "close my tabs"))
        check("nothing else is left lying around", sorted(file.name for file in Path(folder).iterdir()), ["my_shortcuts.broken.json", "my_shortcuts.json"])
    shortcuts.FILE = FILE
    print(f"{checked} shortcut checks, {wrong} wrong")
    return wrong


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
