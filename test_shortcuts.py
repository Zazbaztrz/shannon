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
WITH_A_BLANK = {  # a phrase with a part that changes every time
    "Shannon, when I say quick look something, search CNBC for it.": ("quick look *", "search CNBC for *"),
    "When I say price check something, search Amazon for it and Walmart for it": ("price check *", "search Amazon for * and Walmart for *"),
    "Whenever I say quote blank pull up a chart of blank": ("quote *", "pull up a chart of *"),
    "Shannon, when I say deep dive X, pull up a chart of X and search CNBC for X": ("deep dive *", "pull up a chart of * and search CNBC for *"),
    "When I say tee time at someplace, search Google for tee times at that place": ("tee time at *", "search Google for tee times at *"),
    "Shannon, when I say what's the word on a company, search Google for news about the company": ("what's the word on *", "search Google for news about *"),
    "Shannon, when I say jam out to a song, play it on Spotify": ("jam out to *", "play * on Spotify"),
    "Shannon, when I say read up on something, search Google for it and read it to me": ("read up on *", "search Google for * and read it to me"),
    "Shannon, when I say on my way to somebody, text them I'm on my way": ("on my way to *", "text * I'm on my way"),
    "Shannon, when I say do something, open TradingView": ("do something", "open TradingView"),  # nothing in it changes
    "Shannon, when I say something, open TradingView": None,  # that would be everything
    "When I say something you should look it up": None,
}
FILLED_IN = {  # what you say once those are taught, and what it stands for
    "Quick look Nvidia.": "search CNBC for Nvidia", "Shannon, quick look the Fed meeting please": "search CNBC for the Fed meeting", "Price check AirPods Pro": "search Amazon for AirPods Pro and Walmart for AirPods Pro", "Quote MNQ": "pull up a chart of MNQ",
    "Deep dive Micron": "pull up a chart of Micron and search CNBC for Micron", "Tee time at Pebble Beach": "search Google for tee times at Pebble Beach", "Hey, what's the word on Palantir?": "search Google for news about Palantir", "Jam out to Last Night by Morgan Wallen": "play Last Night by Morgan Wallen on Spotify",
    "Read up on gamma": "search Google for gamma and read it to me", "Quick look": None, "Take a quick look at Nvidia": None, "I need a price check on that": None, "Can you quote me a price": None, "Do something": "open TradingView",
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
        for text, wanted in WITH_A_BLANK.items():
            got = commands.parse(commands.fix_words(text))
            check(text, got and got[0] == "teach" and got[1] or None, wanted)
            if wanted and got:
                shortcuts.teach(got[1])
        for text, wanted in FILLED_IN.items():
            check(text, shortcuts.expand(text), wanted)
        check("one with a blank is something it knows", commands.how_sure("Quick look Nvidia"), 2)
        shortcuts.teach(("check *", "pull up a chart of *"))
        check("yours", shortcuts.expand("Check Tesla"), "pull up a chart of Tesla")
        check("set words stay what they are", (shortcuts.expand("Check my battery"), commands.how_sure("Check my battery")), (None, 2))
        check("the longer one wins", shortcuts.teach(("check out *", "search Google for *")) and shortcuts.expand("Check out Boone Hall"), "search Google for Boone Hall")
        check("forgetting one with a blank", commands.parse("Forget quick look something"), ("forget", "quick look *"))
        shortcuts.forget("quick look *")
        check("and it's gone", shortcuts.expand("Quick look Nvidia"), None)
        check("the speech model hears about the words, not the blank", "*" not in shortcuts.hints() and "price check" in shortcuts.hints(), True)
        for name in [name for name in shortcuts.saved() if "*" in name or name == "do something"]:
            shortcuts.forget(name)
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
