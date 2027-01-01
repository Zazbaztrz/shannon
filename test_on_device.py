"""Checks what's let through from Apple's on-device model. The model itself is a stand-in here. Run: python3 test_on_device.py"""

import sys
from types import SimpleNamespace

import controls
import on_device

checked = wrong = 0
PAGE, CHART, CLAUDE = on_device.FRONTS["page"], on_device.FRONTS["chart"], {"app": "com.anthropic.claudefordesktop", "page": "", "title": ""}


def check(name, saw, wanted=True):
    global checked, wrong
    checked += 1
    if saw != wanted:
        wrong += 1
        print(f"WRONG  {name}\n       {saw}\n       wanted {wanted}")


# is it there, and has he said yes to its terms?
there = {"out": "System model available", "error": "", "code": 0}
asked = []


def command(parts, seconds=0, **more):
    asked.append((parts[1:2], seconds, more.get("input")))
    if parts[1] == "respond":
        return SimpleNamespace(returncode=there["code"], stdout=there.get("says", ""), stderr=there["error"])
    return SimpleNamespace(returncode=there["code"], stdout=there["out"], stderr=there["error"])


on_device.scripts.command = command
on_device.os.path.exists = lambda path: there.get("tool", True)
on_device.threading.Thread = lambda target, daemon=True: SimpleNamespace(start=target)
for name, changed, wanted in (("ready", {}, (True, "")), ("no license yet", {"out": "", "error": "You haven't agreed to the Foundation Models CLI terms. Run 'sudo fm license'", "code": 69}, (False, "license")), ("still downloading", {"out": "System model unavailable: modelNotReady", "code": 1}, (False, "getting ready")),
                              ("switched off", {"out": "System model unavailable: appleIntelligenceNotEnabled", "code": 1}, (False, "off")), ("an older macOS", {"tool": False}, (False, "missing")), ("stuck", {"out": "", "code": 124}, (False, "getting ready"))):
    there.update({"out": "System model available", "error": "", "code": 0, "tool": True, **changed})
    on_device.look()
    check(name, (on_device.STATE["ready"], on_device.STATE["why"]), wanted)
there.update(out="System model available", error="", code=0, tool=True)
on_device.STATE.update(ready=False, looked=0.0)
check("looks by itself the first time", on_device.ready())

# what comes back
for said, wanted in {"Close the other tabs.\n": "Close the other tabs", '"turn the volume up"': "turn the volume up", "I can barely hear = turn the volume up": "turn the volume up", "none": "", "None.": "", "": "", "play NAME on Spotify": "", "\n\n  mute  \nbecause it's loud": "mute", "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen": ""}.items():
    check(f"tidy {said!r}", on_device.tidy(said), wanted)

# what's let through: (what he said, what it says, is that all his)
for said, plain, wanted in (
    ("I can barely hear this", "turn the volume up", True), ("get all this junk out of my way", "close the other tabs", True), ("I'm sick of this one", "next song", True), ("put on that Zach Bryan guy", "play Zach Bryan on Spotify", True), ("throw some Drake on", "play Drake on Spotify", True), ("show me Nvidia", "pull up a chart of Nvidia", True),
    ("put something on", "play Drake on Spotify", False), ("show me my stock", "pull up a chart of Tesla", False), ("I like this page", "close this tab", False), ("that's nice", "quit Safari", False), ("what a day", "lock my screen", False), ("I'm stepping away for a bit", "lock my screen", True), ("I'm done with this", "close this tab", True),
    ("ping me in 15", "set a timer for 15 minutes", True), ("ping me in 15", "set a timer for 20 minutes", False), ("ping me in a bit", "set a timer for 10 minutes", False), ("let me know when it's 9:30", "set a timer for 30 minutes", False), ("find me Rick Shiels putting tips", "search YouTube for putting tips", False), ("find me Rick Shiels putting tips", "search YouTube for Rick Shiels putting tips", True),
    ("is it cold out", "what's the weather", True), ("what's up with this", "what's the weather", False), ("how's it going", "how's my battery", True), ("keep this", "turn the brightness down", False),
):
    check(f"{said} = {plain}", on_device.is_yours(said, plain, PAGE), wanted)

# what's never asked
for said, wanted in {"text Katie I'm late": False, "buy 2 MNQ": False, "why is it down": False, "explain this to me": False, "delete this file": False, "order me a pizza": False, "what do you think of that": False, "get rid of this junk": True, "louder": False, "I can barely hear this": True, "type my password": False, " ".join(["word"] * 15): False}.items():
    check(f"worth asking: {said[:40]}", on_device.worth_asking(said), wanted)

# all of it together
controls.FRONT.update(PAGE)
parse = lambda words: ("browser", "close others") if "other tabs" in words else None
on_device.STATE.update(ready=True, looked=on_device.time.time())
there["says"] = "close the other tabs"
asked.clear()
check("the whole way", on_device.plainer("Get all this junk out of my way", parse), "close the other tabs")
check("it gets his words, and not for long", [(one[1], one[2]) for one in asked], [(on_device.LONGEST, "Get all this junk out of my way =")])
check("the same again is right away", (on_device.plainer("get all this junk out of my way!", parse), len(asked)), ("close the other tabs", 1))
on_device.wrong("Get all this junk out of my way")
check("no means no", on_device.plainer("Get all this junk out of my way", parse), None)
check("nothing she knows", on_device.plainer("Get all that junk away", lambda words: None), None)
there["says"] = "none"
check("nothing fits", on_device.plainer("get me the thing with the stuff", parse), None)
there.update(says="", code=124)
check("too slow", on_device.plainer("get me the other thing with the stuff", parse), None)
there.update(code=69)
check("the terms changed", (on_device.plainer("get me one more thing with the stuff", parse), on_device.STATE["ready"], on_device.STATE["why"]), (None, False, "license"))
asked.clear()
check("not ready, so it isn't asked", (on_device.plainer("get these things out of my way", parse), asked), (None, []))

# it only chooses from things she can do
import commands  # noqa: E402

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Spotify", "Safari", "Notes", "Mail", "Messages", "Reminders", "Calendar", "Finder", "Claude")}
FILLED = {"NAME": "Nvidia", "WORDS": "golf tips", "NUMBER": "20"}
for front in (*on_device.FRONTS.values(), {"app": "com.apple.finder", "page": "", "title": "Downloads"}, {"app": "com.apple.Notes", "page": "", "title": ""}, {"app": "com.apple.Safari", "page": "https://mail.google.com/mail/u/0/#inbox", "title": "Inbox"}, {"app": "com.apple.Safari", "page": "https://www.google.com/search?q=golf+shoes", "title": "golf shoes"}):
    controls.FRONT.update(front)
    commands.LAST.update({"symbol": None, "site": None, "query": None})
    for phrase in on_device.choices(front).replace("\n", ";").split(";"):
        phrase = phrase.strip()
        whole = phrase
        for slot, word in FILLED.items():
            whole = whole.replace(slot, "Spotify" if re_app(phrase) else word) if (re_app := lambda p: p.startswith(("open NAME", "quit", "hide NAME"))) else whole
        check(f"she knows \u201c{whole}\u201d in {front['page'][:36] or front['app']}", bool(commands.parse(whole)))
print(f"{checked} checks on the on-device model, {wrong} wrong")
sys.exit(bool(wrong))
