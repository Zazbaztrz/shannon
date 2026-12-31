"""Talks to your apps without starting a program each time.

Apps on a Mac take orders in AppleScript. Apple's own way to run one is osascript, which starts up, does one thing and quits, and
most of the wait is the starting up. So Shannon keeps one small helper open that runs them right away.

It has to earn it first: the self-check asks this Mac the same questions both ways, and the helper is only used once every answer
matches. If it ever stops, Shannon goes back to osascript.
"""

import json
import os
import re
import subprocess
import sys
import threading
import time
from collections import OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEPT = globals()  # these survive when Shannon picks up new versions of its files
ON = KEPT.get("ON", False)  # True once the helper has proved itself on this Mac
HELPER = None  # a new version of this file starts a new one
TURN = KEPT.get("TURN") or threading.Lock()  # one at a time
LONGEST = 110  # seconds to wait for an app that doesn't answer. The first time, your Mac may be asking you whether it's allowed
SOON = 6  # and for something that has answered before
TOOK = KEPT.get("TOOK", {})  # {a script: the longest it has taken to answer}
AT_ONCE = 8  # seconds for "open", which only has to pass it on
GRACE = 1  # and a little longer for it to let go
SETTINGS = HERE / "my_speed.json"
NOT_ALLOWED = re.compile(r"\(-(?:1743|25211|1719|10004)\)|not allowed|not authori[sz]ed")  # nothing happened, so it can be asked again. osascript may still be allowed


def patience(code):
    """How long to wait for that one, in seconds. An app that's stuck, with a menu open or a page that hangs, would hold Shannon up for minutes."""
    return min(LONGEST, max(SOON, 10 * TOOK[code])) if code in TOOK else LONGEST


def answered(code, start):
    if len(TOOK) > 300:
        TOOK.clear()
    TOOK[code] = max(TOOK.get(code, 0), time.time() - start)


def command(parts, seconds=0, **more):
    """A Mac command, with a limit on how long it can hold Shannon up. Too long counts as not working, except for "open": your Mac has the request by then, and may be asking you for permission first."""
    opens, given = parts[0] == "open", []
    limit = seconds or (AT_ONCE if opens else 20)

    def ask():
        try:
            given.append(subprocess.run(parts, timeout=limit, **more))
        except Exception as reason:
            given.append(reason)

    asking = threading.Thread(target=ask, daemon=True)
    asking.start()
    asking.join(limit + GRACE)  # one that's waiting for your answer can't always be stopped, so she goes on without it
    if given and not isinstance(given[0], Exception):
        return given[0]
    if given and not isinstance(given[0], subprocess.TimeoutExpired):
        raise given[0]
    if opens:
        import hud

        hud.tell("Your Mac is taking its time opening that. If it's asking you for permission, that answer is yours.", 8)
    nothing = "" if more.get("text") else b""
    return subprocess.CompletedProcess(parts, 0 if opens else 124, nothing, nothing)


def slowly(code, *words):
    """Through osascript. Returns (worked, what it said, what went wrong)."""
    start = time.time()
    try:
        done = subprocess.run(["osascript", "-e", code, *map(str, words)], capture_output=True, text=True, timeout=patience(code))
    except subprocess.TimeoutExpired:
        return False, "", "it didn't answer"
    if done.returncode == 0:
        answered(code, start)
    return done.returncode == 0, done.stdout.strip("\n"), done.stderr.strip()


def start():
    global HELPER
    HELPER = subprocess.Popen([sys.executable, __file__, "--helper"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", start_new_session=True)


def quickly(code, *words, longest=None):
    """Through the helper. None if it never got the message, so it's safe to ask again another way."""
    global HELPER
    new, asked = HELPER is None or HELPER.poll() is not None, False
    if new:
        start()
    too_long = threading.Timer(longest or patience(code), HELPER.kill)
    too_long.daemon = True
    too_long.start()
    start_time = time.time()
    try:
        if new and HELPER.stdout.readline() != "ready\n":
            raise OSError("it didn't start")
        HELPER.stdin.write(json.dumps({"code": code, "words": [str(word) for word in words]}) + "\n")
        HELPER.stdin.flush()
        asked = True
        said = tuple(json.loads(HELPER.stdout.readline()))
        if said[0]:
            answered(code, start_time)
        return said
    except (OSError, ValueError):  # it's gone, and if it had the message there's no telling how far it got
        HELPER = None
        return (False, "", "it stopped halfway") if asked else None
    finally:
        too_long.cancel()


def run(code, *words):
    """Runs AppleScript the quickest way that works here. Returns (worked, what it said, what went wrong)."""
    if ON and "display notification" not in code and TURN.acquire(timeout=0.05):  # a notification from the helper wouldn't show up
        try:
            said = quickly(code, *words)
        finally:
            TURN.release()
        if said is not None and (said[0] or not NOT_ALLOWED.search(said[2])):
            return said
    return slowly(code, *words)


def settings():
    try:
        kept = json.loads(SETTINGS.read_text(encoding="utf-8"))
        return kept if isinstance(kept, dict) else {}
    except (OSError, ValueError):
        return {}


KEEPING = threading.Lock()


def remember(**what):
    """Adds to my_speed.json without losing what's there. Written to the side and then swapped in, so it's never half a file."""
    with KEEPING:
        aside = SETTINGS.with_suffix(".new")
        aside.write_text(json.dumps({**settings(), **what}), encoding="utf-8")
        os.replace(aside, SETTINGS)


def begin():
    """Opens the helper when Shannon starts, if it has worked here before."""
    global ON
    ON = settings().get("scripts") == "direct"
    if ON:
        threading.Thread(target=lambda: run("return 1"), daemon=True).start()
    return ON


TRICKY = 'on run argv\nreturn (item 2 of argv) & "|" & (item 1 of argv) & "|" & (count of argv)\nend run'


def alike(one, other):
    """The same answer, even if a live price moved in between: a chart's tab is named "NVDA 187.54", and that changes many times a second."""
    if one == other:
        return True
    words = [re.sub(r"[\d.,+\-\u2212\u25b2\u25bc%\s]+", "", said) for said in (one[1], other[1])]
    return one[0] == other[0] and words[0] == words[1] and len(words[0]) >= 10


def prove(questions):
    """Asks each question both ways. Returns (does it pass, what happened). questions: (code, *words), and none of them may change anything."""
    global ON
    ON, slow, quick = False, 0.0, 0.0
    asked = [("return 7",), *questions, (TRICKY, 'a "quoted" \\ word', "caf\u00e9 \u2713\nsecond line"), ("return true",), ("return {1, \"two\"}",), ('error "no such thing" number -1728',)]
    with TURN:
        if quickly("return 1", longest=20) is None:  # the first one has to start everything up
            return False, "the helper doesn't start here"
        for code, *words in asked:
            for attempt in range(3):  # something can change on the screen in between
                before = time.time()
                usual = slowly(code, *words)
                middle = time.time()
                direct = quickly(code, *words, longest=20)
                after = time.time()
                if direct and alike(direct[:2], usual[:2]):
                    break
            else:
                return False, f"it answered differently: {'worked' if direct and direct[0] else 'failed'} instead of {'worked' if usual[0] else 'failed'}, {len(direct[1]) if direct else 0} letters instead of {len(usual[1])}, on {' '.join(code.split())[:60]}" + (f" ({direct[2][:80]})" if direct and direct[2] else "")
            slow, quick = slow + middle - before, quick + after - middle
    slow, quick = slow / len(asked), quick / len(asked)
    if quick > slow * 0.7:
        return False, f"it isn't quicker here: {quick:.3f} s instead of {slow:.3f} s"
    remember(scripts="direct")
    ON = True
    return True, f"{quick:.3f} s each instead of {slow:.3f} s"


# ---------------------------------------------------------------- the helper itself


def as_function(code):
    """"on run argv" as a function that can be called again and again with different words."""
    return re.sub(r"\bend run\s*$", "end shannon", re.sub(r"^\s*on run argv\b", "on shannon(argv)", code, count=1).rstrip())


def out_of_the_dock():
    """Shannon works behind the scenes, so its parts don't need a picture in the Dock."""
    try:
        from AppKit import NSApplication

        NSApplication.sharedApplication().setActivationPolicy_(1)
    except Exception:  # it only looks tidier
        pass


def helper():
    """Reads one request a line and answers one a line."""
    import objc
    from Foundation import NSAppleEventDescriptor, NSAppleScript

    def four(letters):
        return int.from_bytes(letters.encode(), "big")

    def plain(found):
        """The answer the way osascript would print it."""
        kind = found.descriptorType().to_bytes(4, "big").decode("latin-1") if found is not None else "null"
        if kind == "null":
            return ""
        if kind in ("true", "fals", "bool"):
            return "true" if kind == "true" or kind == "bool" and found.booleanValue() else "false"
        if kind == "list":
            return ", ".join(plain(found.descriptorAtIndex_(number)) for number in range(1, found.numberOfItems() + 1))
        if kind == "type" and found.typeCodeValue() == four("msng"):
            return "missing value"
        return found.stringValue() or ""

    out_of_the_dock()
    ready = OrderedDict()
    print("ready", flush=True)
    for line in sys.stdin:
        with objc.autorelease_pool():
            try:
                asked = json.loads(line)
                code, words = asked["code"], asked["words"]
                function = re.match(r"\s*on run argv\b", code)
                if code not in ready:
                    ready[code] = NSAppleScript.alloc().initWithSource_(as_function(code) if function else code)
                    while len(ready) > 150:
                        ready.popitem(last=False)
                ready.move_to_end(code)
                if function:
                    given, all_of_it = NSAppleEventDescriptor.listDescriptor(), NSAppleEventDescriptor.listDescriptor()
                    for number, word in enumerate(words, 1):
                        given.insertDescriptor_atIndex_(NSAppleEventDescriptor.descriptorWithString_(word), number)
                    all_of_it.insertDescriptor_atIndex_(given, 1)
                    event = NSAppleEventDescriptor.appleEventWithEventClass_eventID_targetDescriptor_returnID_transactionID_(four("ascr"), four("psbr"), NSAppleEventDescriptor.currentProcessDescriptor(), -1, 0)
                    event.setParamDescriptor_forKeyword_(NSAppleEventDescriptor.descriptorWithString_("shannon"), four("snam"))
                    event.setParamDescriptor_forKeyword_(all_of_it, four("----"))
                    found, problem = ready[code].executeAppleEvent_error_(event, None)
                else:
                    found, problem = ready[code].executeAndReturnError_(None)
                if problem:
                    said = [False, "", f"{problem.get('NSAppleScriptErrorMessage') or 'execution error'} ({problem.get('NSAppleScriptErrorNumber')})"]
                else:
                    said = [True, plain(found).strip("\n"), ""]
            except Exception as error:
                said = [False, "", f"{type(error).__name__}: {error}"]
            print(json.dumps(said), flush=True)


if __name__ == "__main__" and "--helper" in sys.argv:
    helper()
