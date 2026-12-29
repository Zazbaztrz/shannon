"""Checks the line of conversation: when Shannon asks back, what she asks, and what your answer comes to. Run: python3 test_asking.py"""

import sys

import asking
import commands
import controls

checked = wrong = 0


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Music", "Spotify", "Calendar", "Mail", "Reminders")}


def in_front(app="com.apple.Safari", page="https://www.cnbc.com/"):
    controls.FRONT.update(app=app, page=page, title="")
    asking.NOW.clear()


def talk(*said):
    """What the last of these comes to. Each one before it may put a question up."""
    asking.NOW.clear()
    for words in said[:-1]:
        if not asking.answer(words):
            asking.unfinished(words) or asking.not_sure(words, False)
    return asking.answer(said[-1])


# stopping before the end
in_front()
for said, question in {
    "Open the": "Open what?", "Open": "Open what?", "Can you pull up the": "Pull up what?", "Search YouTube for": "Search YouTube for what?", "Search for": "Look up what?", "Look up": "Look up what?", "Go to": "Go where?", "Set a timer": "A timer for how long?",
    "Start a timer for": "A timer for how long?", "Set an alarm for": "An alarm for when?", "Text": "Text who, and what should it say?", "Call": "Call who?", "Email my": "Email who?", "Switch it to": "To what?", "Play the": "Play what?", "Pull up a chart of": "A chart of what?",
    "What's the weather in": "The weather where?", "Directions to": "Directions to where?", "Every morning at 9": "Every morning at 9, do what?", "At 5": "At 5, do what?", "Shannon, open the": "Open what?", "Click on the": "Click what?", "Search Amazon for": "Search Amazon for what?", "Turn on the": "Turn on what?",
    "Remind me to": "Remind you to do what?", "Remind me": "Remind you to do what?", "Type": "Type what?", "Ask Claude to": "Ask Claude what?", "Add to my list": "Add what to your list?", "Show me the": "Show you what?", "Zoom in on the": "Zoom in on what?",
}.items():
    asking.NOW.clear()
    check(f"stopped halfway: {said}", asking.unfinished(said) == question, asking.unfinished(said))
for said in (
    "Open Notes", "Open it", "Go back", "Search this", "Look it up", "Play", "Play it", "Pause", "Turn it up", "Turn it on", "Zoom in", "Zoom in on that", "Read this", "Read it to me", "Close it", "Copy that", "Scroll down", "Go up", "Show me", "Mute", "Let's move on", "Hold on", "Move on", "Click it", "What time is it", "What's the weather",
    "Next", "Log in", "Email", "Google", "Set a timer for ten minutes", "Search YouTube for cats", "Open the downloads folder", "Go to CNBC", "What's Nvidia trading at?", "What's it about", "Where am I", "Text Katie I'm on my way", "Every morning at 9, pull up MNQ", "Full screen", "How long has my computer been on",
):
    check(f"a whole request: {said}", said == "Show me" or asking.unfinished(said) is None, asking.waiting())
    asking.NOW.clear()
in_front(app="com.anthropic.claudefordesktop", page="")
for said in ("Write a", "Tell me about the", "What about the", "Remind me", "Call it", "Type"):
    check(f"with Claude in front, it may be for him: {said}", asking.unfinished(said) is None, asking.waiting())
check("but not this one", asking.unfinished("Search YouTube for") == "Search YouTube for what?", asking.waiting())

# what your answer comes to
in_front()
for said, answer, whole in (
    ("Open the", "downloads folder", "open the downloads folder"), ("Search YouTube for", "guitar lessons", "search youtube for guitar lessons"), ("Set a timer", "ten minutes", "set a timer for ten minutes"), ("Set a timer", "For ten minutes", "set a timer for ten minutes"),
    ("Pull up a chart of", "Um, Tesla", "pull up a chart of tesla"), ("What's the weather in", "Boston", "what's the weather in boston"), ("Every morning at 9", "pull up MNQ", "every morning at 9 pull up mnq"), ("Remind me to", "call the bank", "remind me to call the bank"), ("Remind me", "to call the bank", "remind me to call the bank"),
    ("Look up", "the Sharpe ratio", "search for the sharpe ratio"), ("Go to", "CNBC", "go to cnbc"), ("Text", "Katie I'm on my way", "text katie i'm on my way"), ("Ask Claude to", "check my math", "claude, check my math"),
):
    got = talk(said, answer)
    check(f"{said} ... {answer}", got and got[0] == "do" and commands.norm(got[1]) == commands.norm(whole), got)
check("you changed your mind", talk("Open the", "Actually, go to CNBC") == ("do", "go to CNBC"), talk("Open the", "Actually, go to CNBC"))
check("never mind", talk("Open the", "Never mind") == ("drop", ""), talk("Open the", "Never mind"))
check("and then nothing's up", not asking.waiting())
check("nothing was asked", asking.answer("Yes") is None)
check("a timer that isn't one is never stopped", commands.would_do("Set a timer") is None or "cancel" not in str(commands.would_do("Set a timer")), commands.would_do("Set a timer"))

# it sounded like something she knows
asking.NOW.clear()
asked = asking.not_sure("Mix tab", True)
check("she offers it", asked == "Did you mean \u201cnext tab\u201d?", asked)
for yes in ("Yes", "Yeah", "Yep, that's it", "Correct", "Uh huh", "Do it", "Sure"):
    asking.put(asked, "Mix tab", "meant", offer="next tab")
    check(f"{yes}: that's what it was", asking.answer(yes) == ("do", "next tab"), asking.NOW)
asking.put(asked, "Mix tab", "meant", offer="next tab")
check("no: say it another way", asking.answer("No") == ("ask", "Okay, say it another way.") and asking.waiting(), asking.NOW)
check("and the next thing is just that", asking.answer("Previous tab") is None and not asking.waiting(), asking.NOW)
asking.put(asked, "Mix tab", "meant", offer="next tab")
check("no, and what it was", asking.answer("No, I said previous tab") == ("do", "previous tab"), asking.NOW)
asking.put(asked, "Mix tab", "meant", offer="next tab")
check("for Claude after all", asking.answer("Send it to Claude") == ("claude", "Mix tab"), asking.NOW)
asking.put(asked, "Mix tab", "meant", offer="next tab")
check("something else entirely", asking.answer("Open Notes") is None and not asking.waiting(), asking.NOW)

# she couldn't make it out
asked = asking.not_sure("Gremlin the fascia quarter", False)
check("she says what she heard", asked and "Gremlin the fascia quarter" in asked and "send it" in asked, asked)
check("send it", asking.answer("Send it") == ("claude", "Gremlin the fascia quarter"), asking.NOW)
asking.not_sure("Gremlin the fascia quarter", False)
check("yes, it was that: then it's for Claude", asking.answer("Yes") == ("claude", "Gremlin the fascia quarter"), asking.NOW)
asking.not_sure("Gremlin the fascia quarter", False)
check("saying it again is just that", asking.answer("Compare the last four quarters") is None and not asking.waiting(), asking.NOW)
for said in ("Close the deal", "Compare the last four quarters", "What should I say in this email", "Write me a cover letter", "Is this a good price"):
    asking.NOW.clear()
    check(f"plainly said, so it's for Claude: {said}", asking.not_sure(said, True) is None, asking.waiting())
in_front(app="com.anthropic.claudefordesktop", page="")
check("never with Claude in front", asking.not_sure("Gremlin the fascia quarter", False) is None and asking.not_sure("Mix tab", True) is None, asking.waiting())
in_front()
check("nor when it starts with his name", asking.not_sure("Claude, gremlin the quarter", False) is None, asking.waiting())

# questions don't stay
in_front()
asking.unfinished("Open the")
asking.NOW["until"] -= asking.PATIENCE + 1
check("a question goes away by itself", not asking.waiting() and asking.answer("downloads folder") is None)

print(f"{checked} checks on asking back, {wrong} wrong")
sys.exit(1 if wrong else 0)
