"""Checks the list of what else it could have been: what's on it, and how you pick from it. Run: python3 test_choices.py"""

import sys
import tempfile
import time
from pathlib import Path

import asking
import choices
import commands
import controls
import lessons

lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"  # yours is left alone
commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Music", "Spotify", "Calendar", "Mail", "Reminders", "Zoom")}
checked = wrong = 0


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


def in_front(app="com.apple.Safari", page="https://www.cnbc.com/"):
    controls.FRONT.update(app=app, page=page, title="")
    controls.NUMBERS = 0
    asking.NOW.clear()
    choices.HINT.clear()


# what goes on the list
in_front()
for heard, meant, guesses in (
    ("Open nerd bullet", "Open nerdwallet", [(-0.4, "Open nerd bullet."), (-0.7, "Open nerd ballet.")]),  # a site that sounds like it
    ("Open nerd bullet", "Open nerdwallet", []),  # with nothing else to go by
    ("Pull up a chart of MGC", "Pull up a chart of MCL", [(-0.3, "Pull up a chart of MGC.")]),  # one of the usual charts
    ("Go to Carfax", "Go to CarMax", [(-0.2, "Go to Carfax."), (-0.6, "Go to CarMax.")]),  # both are real
    ("Make a note that says by tease and a glove", "Make a note that says buy tees and a glove", [(-0.4, "Make a note that says by tease and a glove."), (-0.5, "Make a note that says buy tees and a glove.")]),
    ("Look up tee times near Kyle", "Look up tee times near Torrey Pines", [(-0.5, "Look up tee times near Kyle."), (-0.8, "Look up tee times near Torrey Pines.")]),  # only the ears can know
    ("Scroll town", "scroll down", [(-0.4, "Scroll town.")]) if commands.would_do("Scroll town") != commands.would_do("Scroll down") else ("Close the app", "Close the tab", [(-0.4, "Close the app."), (-0.6, "Close the tab.")]),  # a command
):
    done = commands.would_do(heard)
    got = choices.others(heard, done, guesses)
    want = choices.comes_to(commands.would_do(meant))
    check(f"{heard}: {meant} is on the list", any(choices.comes_to(commands.would_do(one)) == want for one in got), got)
    check(f"{heard}: at most three, all different, and not what was done", len(got) <= 3 and len({choices.comes_to(commands.would_do(one)) for one in got} | {choices.comes_to(done)}) == len(got) + 1, got)
got = choices.others("Open nerd bullet", commands.would_do("Open nerd bullet"), [(-0.4, "Open nerd bullet.")])
again = choices.others("Open nerd bullet", commands.would_do("Open nerd bullet"), [(-0.4, "Open nerd bullet.")], without=[choices.comes_to(commands.would_do(got[0]))])
check("what you turned down doesn't come back", got[0] not in again, (got, again))
check("nothing sounds like it: no list", choices.others("Set a timer for ten minutes", commands.would_do("Set a timer for ten minutes"), [(-0.1, "Set a timer for ten minutes.")]) == [], choices.others("Set a timer for ten minutes", commands.would_do("Set a timer for ten minutes"), [(-0.1, "Set a timer for ten minutes.")]))
check("a question for Claude never goes on it", "What do you think of it" not in choices.others("Open nerd bullet", None, [(-0.4, "Open nerd bullet."), (-0.5, "What do you think of it?")]))

# how it looks
shown = choices.question(["Open NerdWallet", "Open Nerd Ballet"], "Okay, I took that back.")
check("each on its own line, with its number", shown.split("\n") == ["Okay, I took that back. Which one?", "1  Open NerdWallet", "2  Open Nerd Ballet", "Say the number, or say it again another way."], shown)
check("only one: is it this?", choices.question(["Open NerdWallet"]).startswith("Did you mean this?\n1  Open NerdWallet"), choices.question(["Open NerdWallet"]))

# picking one
THREE = ["Open NerdWallet", "Go to CarMax", "Pull up a chart of MCL"]
for said, number in {
    "One": 1, "1": 1, "Won.": 1, "Number one": 1, "The first one": 1, "Two": 2, "To.": 2, "Too": 2, "Number two, please": 2, "Option 2": 2, "The second one": 2, "I meant two": 2, "It's two": 2, "Three": 3, "Tree": 3, "Free.": 3, "The third": 3, "The last one": 3,
    "NerdWallet": 1, "The CarMax one": 2, "MCL": 3, "I said CarMax": 2, "Go to CarMax": 2,
}.items():
    check(f"picks {number}: {said}", choices.pick(said, THREE) == THREE[number - 1], choices.pick(said, THREE))
for said in ("Four", "Open two tabs", "One more time", "First tab", "Go to the second tab", "Remind me at two", "Open", "Tell me more", "No", "Two days from now", "Pull up Nvidia"):
    check(f"not a pick: {said}", choices.pick(said, THREE) == "", choices.pick(said, THREE))
check("with one on the list, yes is enough", choices.pick("Yes", THREE[:1]) == THREE[0] and choices.pick("Yeah, that's it", THREE[:1]) == THREE[0] and choices.pick("Yes", THREE) == "")

# as a question on the screen
in_front()
asking.which(THREE, "Open nerd bullet", "Okay, I took that back.")
check("the question's up", "2  Go to CarMax" in asking.waiting(), asking.waiting())
check("the number does it", asking.answer("Two") == ("do", "Go to CarMax") and not asking.waiting())
asking.which(THREE, "Open nerd bullet")
check("none of them: say it another way", asking.answer("None of those") == ("ask", "Okay, say it another way."), asking.waiting())
asking.which(THREE, "Open nerd bullet")
check("and so does no", asking.answer("No") == ("ask", "Okay, say it another way."), asking.waiting())
asking.which(THREE, "Open nerd bullet")
check("never mind drops it", asking.answer("Never mind") == ("drop", ""))
asking.which(THREE, "Open nerd bullet")
check("send it is for Claude", asking.answer("Send it") == ("claude", "Open nerd bullet"))
asking.which(THREE, "Open nerd bullet")
check("anything else is a new request", asking.answer("Pull up Nvidia") is None and not asking.waiting(), asking.waiting())

# the recording has a say in the order, and in what's worth a hint
in_front()
guesses = [(-0.4, "Open nerd bullet."), (-0.5, "Open nerd ballet."), (-0.6, "Open the nerd bill it.")]
done = commands.would_do("Open nerd bullet")
likes = {"open nerdwallet": 12.0, "open vineyard vines": 9.0, "open nerd bullet": 14.0}
fits = lambda phrases: [likes.get(phrase.lower(), -20.0) for phrase in phrases]
got = choices.others("Open nerd bullet", done, guesses, fits=fits)
check("the one the recording fits best is first", got[:2] == ["Open NerdWallet", "Open vineyard vines"], got)
check("the other way around when it says so", choices.others("Open nerd bullet", done, guesses, fits=lambda phrases: [40.0 if phrase == "Open vineyard vines" else 0.0 for phrase in phrases])[0] == "Open vineyard vines")
check("no recording: how it sounds on paper", len(choices.others("Open nerd bullet", done, guesses, fits=lambda phrases: [])) == 3)
got = choices.others("Open nerd bullet", done, guesses, fits=fits, near=True)
check("a hint only says what it could really have been", got == ["Open NerdWallet"], got)
check("so often there's none", choices.others("Open nerd bullet", done, guesses, fits=lambda phrases: [14.0 if phrase == "Open nerd bullet" else 0.0 for phrase in phrases], near=True) == [])
check("and none without the recording", choices.others("Open nerd bullet", done, guesses, near=True) == [])
got = choices.others("Look up the Azalea Festival", commands.would_do("Look up the Azalea Festival"), [(-0.4, "Look up the Azalea Festival."), (-0.5, "Look up that Azalea festival.")])
check("the same thing with another little word isn't another thing", not [words for words in got if "azalea" in words.lower()], got)

# a hint, after something she wasn't sure of
in_front()
check("what it says", choices.hint("Open nerd bullet", THREE[:2]).split("\n") == ["Not it?", "1  Open NerdWallet", "2  Go to CarMax"], choices.hint("Open nerd bullet", THREE[:2]))
check("a bare number picks", choices.hinted("Two") == ("Go to CarMax", "Open nerd bullet"), choices.hinted("Two"))
check("the second one could be a search result", choices.hinted("The second one") is None and choices.HINT)
check("so could anything else", choices.hinted("Open Gmail") is None)
controls.NUMBERS = 5
check("with numbers on the screen, a number is for those", choices.hinted("Two") is None)
in_front()
choices.hint("Open nerd bullet", THREE[:2])
controls.FRONT.update(app="com.anthropic.claudefordesktop", page="")
check("in Claude, two may be your answer to him", choices.hinted("Two") is None)
in_front()
choices.hint("Open nerd bullet", THREE[:2])
choices.HINT["until"] = time.time() - 1
check("it doesn't count forever", choices.hinted("Two") is None and not choices.HINT)
check("nothing to say without anything else it could be", choices.hint("Open Gmail", []) == "" and not choices.HINT)

# names are on the list too
in_front()
got = [words for _, words in choices.could_be("Look up Derek Clark", commands.would_do("Look up Derek Clark"), [(-0.4, "Look up Derek Clark.")])]
check("somebody whose name sounds like it", "Look up Garrett Clark" in got, got)

# said again, and it came out different
in_front()
check("the same thing again", choices.again("Open nerd ballet", "Open nerd bullet") and choices.again("Look up Garret Clerk", "Look up Derek Clark"))
check("something else", not choices.again("Scroll down", "Open nerd bullet") and not choices.again("Open nerd bullet", "Open nerd bullet") and not choices.again("Pull up Nvidia", "Pull up Tesla"))
# saying the same thing twice
in_front(page="https://www.google.com/search?q=nerd+bullet")
search = ("url", "https://www.google.com/search?q=nerd+bullet")
check("the same again, with it right there", choices.the_same_again(search, (time.time() - 5, "Open nerd bullet", search), False))
check("not when it was plain both times", not choices.the_same_again(search, (time.time() - 5, "Open nerd bullet", search), True))
check("not a while later", not choices.the_same_again(search, (time.time() - 300, "Open nerd bullet", search), False))
in_front(page="https://www.cnbc.com/")
check("not when you've gone somewhere else since", not choices.the_same_again(search, (time.time() - 5, "Open nerd bullet", search), False))
for again in (("scroll", ("down", 1)), ("tab", ("next", [], None)), ("volume", ("by", 15)), ("browser", "back"), ("media", "next"), ("video", ("skip", 10))):
    check(f"some things you do say twice: {again[0]}", not choices.the_same_again(again, (time.time() - 3, "", again), False))

# and she knows it next time
in_front()
check("only the part that was different", choices.the_difference("Open nerd bullet", "Open NerdWallet") == ("nerd bullet", "NerdWallet") and choices.the_difference("Go to Carfax please", "Go to CarMax please") == ("Carfax", "CarMax"), choices.the_difference("Open nerd bullet", "Open NerdWallet"))
check("nothing in common, nothing to learn from it", choices.the_difference("Mix tab", "Previous window") is None)
choices.remember("Open nerd bullet", "Open NerdWallet")
check("once is enough for a name that isn't one", commands.fix_words("Go to nerd bullet") == "Go to NerdWallet", commands.fix_words("Go to nerd bullet"))
choices.remember("Go to Carfax", "Go to CarMax")
check("and twice when it's a real one", commands.fix_words("Go to Carfax") == "Go to Carfax", commands.fix_words("Go to Carfax"))
choices.remember("Go to Carfax", "Go to CarMax")
check("then it's changed", commands.fix_words("Go to Carfax") == "Go to CarMax", commands.fix_words("Go to Carfax"))
choices.remember("Mix tab", "Next tab")
check("a phrase she couldn't do", lessons.action("Mix tab") == ("tab", ("next", [], None)) or commands.parse("Mix tab") == ("tab", ("next", [], None)), lessons.action("Mix tab"))

print(f"{checked} checks on what else it could have been, {wrong} wrong")
sys.exit(bool(wrong))
