"""Checks how Shannon talks to apps, with a pretend AppleScript. Run: python3 test_scripts.py

The helper is the real one, running as its own program. Only the Mac parts behind it are pretend.
"""

import os
import sys
import tempfile
import textwrap
import time
from pathlib import Path

PRETEND = Path(tempfile.mkdtemp())
(PRETEND / "objc.py").write_text("import contextlib\nautorelease_pool = contextlib.nullcontext\n")
(PRETEND / "Foundation.py").write_text(textwrap.dedent('''
    """Just enough of the Mac's own AppleScript to answer the test's questions."""
    import os, time

    def four(letters):
        return int.from_bytes(letters.encode(), "big")

    class NSAppleEventDescriptor:
        def __init__(self, kind="null", value=None):
            self.kind, self.value, self.parts, self.given = kind, value, [], {}

        @classmethod
        def listDescriptor(cls):
            return cls("list")

        @classmethod
        def descriptorWithString_(cls, words):
            return cls("utxt", words)

        @classmethod
        def currentProcessDescriptor(cls):
            return cls("psn ")

        @classmethod
        def appleEventWithEventClass_eventID_targetDescriptor_returnID_transactionID_(cls, one, two, to, *_):
            assert (one, two, to.kind) == (four("ascr"), four("psbr"), "psn ")
            return cls("aevt")

        def insertDescriptor_atIndex_(self, part, number):
            assert number == len(self.parts) + 1, "lists start at 1"
            self.parts.append(part)

        def setParamDescriptor_forKeyword_(self, part, name):
            self.given[name] = part

        descriptorType = lambda self: four(self.kind)
        numberOfItems = lambda self: len(self.parts)
        descriptorAtIndex_ = lambda self, number: self.parts[number - 1]
        booleanValue = lambda self: bool(self.value)
        typeCodeValue = lambda self: four(self.value)
        stringValue = lambda self: None if self.value is None else str(self.value)

    D = NSAppleEventDescriptor
    ANSWERS = {"return 1": D("long", 1), "return 7": D("long", 7), "return true": D("true"), "is it on": D("bool", 0), "nothing": D(), "missing": D("type", "msng"), "a thing": D("obj ")}
    ANSWERS['return {1, "two"}'] = D("list")
    ANSWERS['return {1, "two"}'].parts = [D("long", 1), D("utxt", "two")]
    MADE = []

    class NSAppleScript:
        @classmethod
        def alloc(cls):
            return cls()

        def initWithSource_(self, code):
            self.code = code
            MADE.append(code)
            return self

        def executeAndReturnError_(self, _):
            if self.code == "die":
                os._exit(1)
            if self.code == "take forever":
                time.sleep(60)
            if self.code == "answers once":  # and then its app hangs
                before = os.path.join(os.path.dirname(__file__), "answered")
                if os.path.exists(before):
                    time.sleep(60)
                open(before, "w").close()
                return D("utxt", "yes"), None
            if self.code == "how many":
                return D("long", len(MADE)), None
            if self.code == "press enter":
                return None, {"NSAppleScriptErrorMessage": "Not authorized to send Apple events to System Events.", "NSAppleScriptErrorNumber": -1743}
            if self.code.startswith("error"):
                return None, {"NSAppleScriptErrorMessage": "No such thing.", "NSAppleScriptErrorNumber": -1728}
            return ANSWERS[self.code], None

        def executeAppleEvent_error_(self, event, _):
            assert self.code.startswith("on shannon(argv)") and self.code.endswith("end shannon") and "end run" not in self.code, self.code
            assert event.given[four("snam")].value == "shannon"
            (words,) = event.given[four("----")].parts
            words = [one.value for one in words.parts]
            return D("utxt", "|".join([*reversed(words), str(len(words))])), None
'''))
os.environ["PYTHONPATH"] = str(PRETEND)

import scripts  # noqa: E402

scripts.SETTINGS = PRETEND / "my_speed.json"
checked = wrong = 0


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


GREETING = "\non run argv\nreturn (item 2 of argv) & (item 1 of argv)\nend run\n"
for code, words, want in (
    ("return 7", (), (True, "7", "")), ("return true", (), (True, "true", "")), ("is it on", (), (True, "false", "")), ("nothing", (), (True, "", "")), ("missing", (), (True, "missing value", "")),
    ("a thing", (), (True, "", "")), ('return {1, "two"}', (), (True, "1, two", "")), ("error 5", (), (False, "", "No such thing. (-1728)")), (GREETING, ('a "b" \\ c', "caf\u00e9\nnext", 3), (True, '3|caf\u00e9\nnext|a "b" \\ c|3', "")),
):
    check(f"the helper answers {code.split()[0:2]}", scripts.quickly(code, *words) == want, scripts.quickly(code, *words))
first = scripts.HELPER
made = int(scripts.quickly("how many")[1])
scripts.quickly(GREETING, "x", "y")
check("it keeps what it has read, and stays open", int(scripts.quickly("how many")[1]) == made and scripts.HELPER is first, made)
check("something it can't do", scripts.quickly("gibberish")[0] is False, scripts.quickly("gibberish"))
check("and it carries on", scripts.quickly("return 7") == (True, "7", ""))
check("if it dies halfway, that's a failure, not a second try", scripts.quickly("die") == (False, "", "it stopped halfway"))
check("then a new one starts", scripts.quickly("return 7") == (True, "7", "") and scripts.HELPER is not first)
usual, scripts.LONGEST = scripts.LONGEST, 0.5
start = time.time()
check("an app that never answers", scripts.quickly("take forever")[0] is False and time.time() - start < 3, time.time() - start)
scripts.LONGEST = usual
soon, scripts.SOON = scripts.SOON, 0.5
check("something that has answered before", scripts.quickly("answers once") == (True, "yes", ""))
start = time.time()
check("isn't waited on for minutes when its app hangs", scripts.quickly("answers once")[0] is False and time.time() - start < 3, time.time() - start)
check("something new gets the long wait, for your Mac to ask you first", scripts.patience("never asked before") == scripts.LONGEST and scripts.patience("answers once") < 5, scripts.patience("answers once"))
scripts.TOOK["slow but fine"] = 3.0
check("and a slow one gets longer", scripts.patience("slow but fine") == 30, scripts.patience("slow but fine"))
scripts.SOON = soon

asked = []
ANSWERS = {"return 7": "7", "return true": "true", 'return {1, "two"}': "1, two"}


def slowly(code, *words):  # what osascript would say
    asked.append(code)
    time.sleep(0.02)
    if code.startswith("error"):
        return False, "", "0:5: execution error: No such thing. (-1728)"
    return True, "|".join([*reversed(words), str(len(words))]) if words else ANSWERS.get(code, "7"), ""


scripts.slowly = slowly
check("off until it has proved itself", scripts.run("return 7") == (True, "7", "") and asked == ["return 7"], asked)
check("it proves itself", scripts.prove([(GREETING, "a", "b")])[0] and scripts.ON and scripts.settings() == {"scripts": "direct"}, (scripts.prove([(GREETING, "a", "b")]), scripts.settings()))
asked.clear()
check("and then it's used", scripts.run("return 7") == (True, "7", "") and not asked, asked)
scripts.run('display notification "hi"')
check("except for notifications", len(asked) == 1, asked)
asked.clear()
with scripts.TURN:
    check("while it's busy, the usual way", scripts.run("return 7") == (True, "7", "") and asked == ["return 7"], asked)
asked.clear()
check("if only osascript is allowed to, it does it", scripts.run("press enter") == (True, "7", "") and asked == ["press enter"], asked)
scripts.run("error 5")
check("anything else that goes wrong isn't tried twice", asked == ["press enter"], asked)
scripts.remember(kind="int8", cores=4)
scripts.ON = False
check("remembered for next time, with everything else", scripts.begin() and scripts.ON and scripts.settings() == {"scripts": "direct", "kind": "int8", "cores": 4}, scripts.settings())
for one, other, want in ((("NVDA 187.54 \u25b2 +1.2% Unnamed", "https://www.tradingview.com"), ("NVDA 187.61 \u25bc \u22120.2% Unnamed", "https://www.tradingview.com"), True), (("NVDA 187.54 Unnamed",), ("TSLA 187.54 Unnamed",), False), (("7",), ("8",), False)):
    check(f"a price that moved, {one[0][:4]} and {other[0][:4]}", scripts.alike((True, "\t".join(one)), (True, "\t".join(other))) is want)
check("one that failed isn't alike", not scripts.alike((True, "NVDA 187.54 Unnamed"), (False, "NVDA 187.54 Unnamed")))
ANSWERS["return 7"] = "8"
passed, why = scripts.prove([])
check("a different answer and it's not used", not passed and not scripts.ON and "differently" in why, why)
ANSWERS["return 7"] = "7"
scripts.slowly = lambda code, *words: (False, "", "x") if code.startswith("error") else (True, "|".join([*reversed(words), str(len(words))]) if words else ANSWERS.get(code, "7"), "")
passed, why = scripts.prove([])
check("no quicker and it's not used", not passed and "isn't quicker" in why, why)
usual, sys.executable = sys.executable, "/bin/false"
scripts.HELPER.kill()
scripts.HELPER.wait()
check("no helper here", scripts.quickly("return 7") is None and scripts.HELPER is None)
scripts.ON = True
asked.clear()
scripts.slowly = slowly
check("so it's osascript", scripts.run("return 7") == (True, "7", "") and asked == ["return 7"], asked)
passed, why = scripts.prove([])
check("and it says so", not passed and "doesn't start" in why and not scripts.ON, why)
sys.executable = usual
scripts.SETTINGS.write_text("[oops")
check("a broken file is ignored", scripts.settings() == {} and scripts.begin() is False)
scripts.quickly("return 1")
scripts.HELPER.kill()
scripts.HELPER.wait()
check("killed from outside, and it starts again", scripts.quickly("return 7") == (True, "7", ""))
scripts.HELPER.kill()
# nothing on the Mac may hold her up for good
import re
import subprocess

import hud

start, really = time.time(), subprocess.run
slow = scripts.command([sys.executable, "-c", "import time; time.sleep(30)"], seconds=0.4, capture_output=True, text=True)
check("a command that never ends is let go", time.time() - start < 5 and slow.returncode == 124 and slow.stdout == "", (time.time() - start, slow))
quick = scripts.command([sys.executable, "-c", "print('hello')"], capture_output=True, text=True)
check("one that works is the same as ever", quick.returncode == 0 and quick.stdout.strip() == "hello", quick)
told = []
hud.tell, telling = lambda words, seconds=None: told.append(words), hud.tell


def stuck(command, timeout=None, **more):
    """A Mac that's waiting for you to answer something: it can't even be stopped."""
    time.sleep(3)
    return subprocess.CompletedProcess(command, 0, "", "")


subprocess.run, scripts.AT_ONCE, scripts.GRACE, start = stuck, 0.2, 0.2, time.time()
opened = scripts.command(["open", "/somewhere"], capture_output=True)
check("open has passed it on by then, and it says what may be going on", time.time() - start < 2 and opened.returncode == 0 and "asking" in " ".join(told), (time.time() - start, opened, told))
subprocess.run = lambda command, **more: (_ for _ in ()).throw(FileNotFoundError(command[0]))
try:
    scripts.command(["no such thing"])
    check("a command that isn't there says so", False)
except FileNotFoundError:
    check("a command that isn't there says so", True)
subprocess.run, hud.tell = really, telling
WHERE = Path(scripts.__file__).resolve().parent
for file in sorted(WHERE.glob("*.py")):
    if file.name.startswith(("test_", "gen_", "commands_old", "voice_old", "voice_v2", "shannon_update")) or file.name == "scripts.py":
        continue
    without = [line.strip()[:90] for line in file.read_text(encoding="utf-8").splitlines() if re.search(r"subprocess\.(?:run|call|check_output)\(", line) and "timeout=" not in line]
    check(f"{file.name} never waits without a limit", not without, without[:2])
for code in (scripts.TRICKY, "\non run argv\n    return 1\nend run\n"):
    made = scripts.as_function(code)
    check("a function that can be called again", made.startswith("on shannon(argv)") and made.endswith("end shannon") and " run" not in made, made)
print(f"{checked} checks of how it talks to apps, {wrong} wrong")
sys.exit(bool(wrong))
