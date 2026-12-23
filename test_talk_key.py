"""Checks that the talk key keeps working, whatever the Mac does to it. Run: python3 test_talk_key.py

It uses a pretend keyboard, so it needs no permission.
"""

import sys
import types

checked = wrong = 0


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


MAC = types.SimpleNamespace(allowed=True, down=False, listeners=[])


class Tap:
    on = True


class Listener:
    """What pynput's own listener does with a key."""

    def __init__(self, on_press, on_release):
        self.press, self.release, self.alive = on_press, on_release, False
        MAC.listeners.append(self)

    def start(self):
        self.tap_made = self._create_event_tap()
        self.alive = self.tap_made is not None

    def stop(self):
        self.alive = False

    def is_alive(self):
        return self.alive

    def _create_event_tap(self):
        return Tap() if MAC.allowed else None

    def _handler(self, proxy, kind, event, refcon):
        if event is None:
            self.alive = False
            raise ValueError("there's no key in that")
        (self.press if event[1] else self.release)(event[0])
        return None


pynput, keyboard, quartz = types.ModuleType("pynput"), types.ModuleType("pynput.keyboard"), types.ModuleType("Quartz")
keyboard.Listener, pynput.keyboard = Listener, keyboard
quartz.kCGEventSourceStateHIDSystemState = 1
quartz.CGEventSourceKeyState = lambda state, key: key == 61 and MAC.down
quartz.CGEventTapIsEnabled = lambda tap: tap.on
quartz.CGEventTapEnable = lambda tap, on: setattr(tap, "on", on)
sys.modules.update({"pynput": pynput, "pynput.keyboard": keyboard, "Quartz": quartz})

import talk_key  # noqa: E402

did, said = [], []


def new():
    did.clear(), said.clear(), MAC.listeners.clear()
    MAC.allowed, MAC.down = True, False
    key = talk_key.TalkKey({"right option", "alt gr"}, did.append, said.append)
    key.over.wait = lambda seconds=0: False  # no waiting around
    key.listen()
    return key


def event(name, down, kind=12):
    try:
        MAC.listeners[-1]._handler(None, kind, (name, down) if name else None, None)
    except ValueError:
        pass


key = new()
event("right option", True)
event("right option", True)
event("a", True)
check("down once, however long you hold it", did == [True], did)
event("a", False)
event("right option", False)
event("right option", False)
check("and up once", did == [True, False], did)
event("left option", True)
check("only that key", did == [True, False], did)

key.listener.tap.on = False
event(None, None, kind=0xFFFFFFFE)
check("the Mac says it stopped listening, so start again", key.listener.tap.on and key.listener.is_alive())
event(None, None, kind=-2)
check("the same message, written the other way", key.listener.is_alive())
key.listener.tap.on = False
key.look()
check("it stopped without saying so", key.listener.tap.on)

event("right option", True)
MAC.down = True
key.look()
MAC.down = False
key.look()
check("maybe you let go", did == [True, False, True], did)
key.look()
check("you did, and the Mac never said so", did == [True, False, True, False], did)
event("right option", False)
check("a late message changes nothing", did == [True, False, True, False], did)

key = new()
event("right option", True)
for _ in range(10):
    key.look()
check("a keyboard that can't be asked is never believed", did == [True], did)
event("right option", False)
check("then only the message counts", did == [True, False], did)

key = new()
event("right option", True)
MAC.down = True
for _ in range(10):
    key.look()
check("a long hold", did == [True], did)

key = new()
first = key.listener
event(None, None)
check("the listener broke", not first.is_alive())
key.look()
event("right option", True)
check("so there's a new one", key.listener is not first and key.listener.is_alive() and did == [True] and not said, (did, said))

MAC.allowed = False
key = new()
MAC.allowed = False
key.listen()
key.look()
key.look()
check("not allowed to hear the key: it says so once", len(said) == 1 and "Input Monitoring" in said[0], said)
MAC.allowed = True
key.look()
event("right option", True)
check("and it works as soon as it's allowed", did == [True], did)
key.stop()
check("stopped", not key.listener.is_alive() and key.over.is_set())
print(f"{checked} talk key checks, {wrong} wrong")
sys.exit(bool(wrong))
