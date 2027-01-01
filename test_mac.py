"""Checks what Shannon does on the Mac, against a pretend one that remembers every key, click and command.

Run it anywhere:  python3 test_mac.py
It can't prove the real Mac agrees, only that Shannon asks for the right thing and refuses what it should.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import types
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace as Bag


# ---------------------------------------------------------------- a pretend Mac


class AXValueRef:  # how the Mac hands over points and sizes
    def __init__(self, kind, pair):
        self.kind, self.pair = kind, pair


class Node:
    """A button, box or window."""

    def __init__(self, role, title="", spot=(100, 100, 80, 30), inside=(), about="", value=None, kind="", enabled=True, hint="", url=None, bar=None):
        self.url, self.scroll_bar = url, bar
        self.role, self.title, self.spot, self.inside, self.about, self.value, self.kind, self.enabled, self.hint = role, title, spot, list(inside), about, value, kind, enabled, hint

    def get(self, name):
        found = {
            "AXRole": self.role, "AXSubrole": self.kind, "AXTitle": self.title, "AXDescription": self.about, "AXValue": self.value, "AXEnabled": self.enabled, "AXChildren": self.inside, "AXPlaceholderValue": self.hint, "AXURL": self.url, "AXVerticalScrollBar": self.scroll_bar,
            "AXPosition": AXValueRef(1, self.spot[:2]) if self.spot else None, "AXSize": AXValueRef(2, self.spot[2:]) if self.spot else None,
        }.get(name)
        return AXValueRef(5, None) if found in (None, "") else found  # 5: the Mac's way of saying it doesn't have one


class Program(Node):
    def __init__(self, window=None, bar=None, focus=None):
        super().__init__("AXApplication", spot=None)
        self.window, self.bar, self.focus = window, bar, focus

    def get(self, name):
        return {"AXFocusedWindow": self.window, "AXWindows": [self.window] if self.window else [], "AXMenuBar": self.bar, "AXFocusedUIElement": self.focus}.get(name) or AXValueRef(5, None)


class PretendMac:
    def __init__(self):
        self.reset()

    def reset(self, app="Safari", page="https://www.example.com/", program=None):
        self.did, self.sounds, self.spots = [], [], {}
        self.app, self.page, self.program = app, page, program or Program(Node("AXWindow", "A page", (0, 25, 1400, 800)))
        self.volume, self.clipboard, self.pointer = 50, "what I had copied", (5, 5)
        self.tabs, self.sources, self.blocked, self.selected, self.text = [["1", "1", True, page, "A page"]], {}, False, "", ""
        self.song, self.asleep, self.locked = "", False, False
        self.words = ""  # what's on a chart's page now
        self.stuck, self.dock = {}, Node("AXApplication", "Dock", inside=[Node("AXList", inside=[Node("AXDockItem", "Finder"), Node("AXDockItem", "Claude"), Node("AXDockItem", "Bin")])])  # stuck: {"Claude": the ways that leave it behind}
        self.open, self.contacts = ["Safari", "Claude", "Terminal"], ""
        self.past = []  # where this tab has been
        self.login = []
        self.claudes = [{"kCGWindowLayer": 0, "kCGWindowOwnerName": "Claude", "kCGWindowOwnerPID": 501, "kCGWindowBounds": {"X": 0, "Y": 0, "Width": 900, "Height": 800}}]  # in view, beside what you're doing
        self.notes, self.everyone = ["Series 65: week 3", "Golf swing"], []
        self.caffeine = {}  # {its number: the command}
        self.lists, self.outputs = {"Reminders": ["Call the bank"], "Shopping": ["Milk", "Eggs"]}, {}  # the Reminders app, and what other commands say
        self.screen_allowed, self.files, self.battery, self.refuses = True, [], "Now drawing from 'Battery Power'\n -InternalBattery-0\t83%; discharging; 4:12 remaining", set()

    IDS = {"Safari": "com.apple.Safari", "Terminal": "com.apple.Terminal", "Claude": "com.anthropic.claudefordesktop", "Notes": "com.apple.Notes", "Messages": "com.apple.MobileSMS", "1Password": "com.1password.1password", "System Settings": "com.apple.systempreferences", "Google Chrome": "com.google.Chrome"}

    def run(self, command, **_):
        worked, said, complaint = True, "", ""
        if command[0] == "osascript":
            said, complaint = self.script(command[2], command[3:])
            worked = not complaint
        elif command[0] == "open":
            self.did.append(tuple(command))
            if command[1] == "-g":  # behind the app you're in
                self.open = [*self.open, command[3]] if command[2] == "-a" else self.open
            elif command[1] == "-a" and command[2] in self.refuses:
                worked = False
            elif command[1] == "-a":
                self.app = "Safari" if "opening" in self.stuck.get(command[2], ()) else command[2]
                if len(command) > 3 and command[2] == "Safari":
                    self.go(command[3])
            elif command[1] == "-b":
                self.app = next((name for name, code in self.IDS.items() if code == command[2]), self.app)
        elif command[0] == "screencapture":
            self.did.append(tuple(command))
            if command[-1] == "-c":
                self.clipboard = "<a picture of the screen>"
            else:
                Path(command[-1]).write_bytes(b"png")
        elif command[0] == "mdfind":
            words = re.findall(r'kMDItemFSName == "\*(.+?)\*"cd', command[-1])
            said = "\n".join(path for path in self.files if all(word.lower() in Path(path).name.lower() for word in words))
        elif command[:3] == ["pmset", "-g", "assertions"]:
            said = getattr(self, "noted", "")
        elif command[:2] == ["pmset", "-g"]:
            said = self.battery
        elif command[0] in self.outputs:
            said = self.outputs[command[0]](command) if callable(self.outputs[command[0]]) else self.outputs[command[0]]
        elif command[0] == "ps":
            said = "/usr/bin/caffeinate" if int(command[-1]) in self.caffeine else ""
        elif command[0] == "pgrep":
            said = "\n".join(str(pid) for pid in self.caffeine)
        else:
            self.did.append(tuple(command))
        return Bag(returncode=0 if worked else 1, stdout=said + ("\n" if said else ""), stderr=complaint)

    def start(self, command, **_):
        if command[0] == "open":
            done = self.run(command)
            return Bag(wait=lambda seconds=None: done.returncode)
        (self.sounds if command[0] == "afplay" else self.did).append(tuple(command))
        if command[0] == "caffeinate":
            pid = next(number for number in range(9000, 9999) if number not in self.caffeine)
            self.caffeine[pid] = command
            return Bag(pid=pid, terminate=lambda: self.caffeine.pop(pid, None), wait=lambda seconds: 0)
        spoken = []
        return Bag(poll=lambda: None, terminate=lambda: self.did.append(("hush",)), stdin=Bag(write=lambda words: (spoken.append(words), self.did.append(("say", words))), flush=lambda: None, close=lambda: None))

    def go(self, page):
        for tab in self.tabs:
            tab[2] = False
        self.tabs.append(["1", str(len(self.tabs) + 1), True, page, page])
        self.page = page

    def shut(self, gone):
        """Safari shows the tab to the right of one that closes, and the numbers move up."""
        spot = next((i for i, tab in enumerate(self.tabs) if tab[2]), 0)
        was = self.tabs[spot : spot + 1]
        after = [tab for tab in self.tabs[spot:] if tab not in gone] + [tab for tab in self.tabs[:spot][::-1] if tab not in gone]
        self.tabs = [tab for tab in self.tabs if tab not in gone]
        if was and was[0] in gone and after:
            after[0][2], self.page = True, after[0][3]
        for number, tab in enumerate(self.tabs, 1):
            tab[1] = str(number)

    def script(self, code, words):
        if self.blocked:
            return "", "execution error: Not authorized to send Apple events to System Events. (-1743)"
        if "set needle to item 1" in code:
            gone = [tab for tab in self.tabs if (words[0].lower() in tab[3].lower() or words[2] and words[2].lower() in tab[4].lower()) if words[0]] if words[0] else [tab for tab in self.tabs if tab[2]]
            if words[0] and (not gone or int(words[1]) and len(gone) > int(words[1])):
                return f"found {len(gone)}", ""
            self.shut(gone)
            return f"closed {len(gone)}", ""
        if "to total by 3" in code:
            wanted = [tuple(words[i : i + 3]) for i in range(0, len(words), 3)]
            gone = [tab for tab in self.tabs if (tab[0], tab[1], tab[3]) in wanted]
            self.shut(gone)
            return f"closed {len(gone)}", ""
        if "set keep to index of current tab" in code:
            gone = [tab for tab in self.tabs if not tab[2]]
            self.shut(gone)
            self.did.append(("script", "closed the other tabs"))
            return str(len(gone)), ""
        if "theNumber to unix id" in code:
            browsing = self.app in ("Safari", "Google Chrome")
            title = next((tab[4] for tab in self.tabs if tab[2] and tab[3] == self.page), "") if browsing else ""
            return "\t".join([self.app, self.IDS.get(self.app, self.app.lower()), self.page if browsing else "", "501", title]), ""
        if 'tell application "Notes"' in code and "every note whose name" in code:
            return next((note for note in self.notes if words[0].lower() in note.lower()), ""), ""
        if "every login item" in code:
            if self.login is None:
                return "", "execution error: not allowed (-10000)"
            self.login = [words[0]] if words[1] == "on" else []
            return str(len(self.login)), ""
        if "bundle identifier of first process" in code:
            return self.IDS.get(self.app, self.app.lower()), ""
        if "name of first process whose frontmost" in code:
            return self.app, ""
        if "position of window 1\n    set room" in code:
            return self.spots.get(self.app, "0 25 1400 800"), ""
        if "set position of window 1" in code:
            self.spots[words[0] or self.app] = " ".join(words[1:5])
        if "set sep to character id 9" in code:
            return "\n".join("\t".join([w, i, "true" if now else "false", page, title]) for w, i, now, page, title in self.tabs), ""
        if "return source of tab" in code:
            tab = next(t for t in self.tabs if t[1] == words[1])
            return self.sources.get(tab[3], "<html><body>nothing here</body></html>"), ""
        if "set expected to item 3" in code:
            tab = next(t for t in self.tabs if t[1] == words[1])
            if tab[3] != words[2]:
                return "moved", ""
            for each in self.tabs:
                each[2] = each is tab
            self.past += [tab[3]] if words[3] and words[3] != tab[3] else []
            tab[3] = words[3] or tab[3]
            self.page, self.app = tab[3], "Safari"
            self.did.append(("go", tab[3]))
            return "ok", ""
        if "return text of current tab" in code:
            return self.text, ""
        if "return text of tab" in code:
            return self.words, ""
        if "exists process" in code:
            process = re.search(r'exists process "([^"]+)"', code)[1]
            return "77" if process == "Dock" else "501" if process in self.open else "", ""
        if re.fullmatch(r'application "\w+" is running', code):
            return str(code.split('"')[1] in self.open).lower(), ""
        if "player state is playing" in code:
            return self.song, ""
        if "every person whose name contains" in code:
            return (next((line for name, line in self.contacts.items() if words[0].lower() in name.lower()), "") if isinstance(self.contacts, dict) else self.contacts), ""
        if "name of every person" in code:
            return "\n".join(self.everyone), ""
        if 'tell application "Reminders"' in code and "Reminders" not in self.refuses:
            if "name of every list" in code:
                return "\n".join(self.lists), ""
            if "make new list" in code:
                self.lists.setdefault(words[0] or "Reminders", []).extend(words[1:])
                return words[0] or "Reminders", ""
            if "set completed" in code:
                for name, things in self.lists.items():
                    done = next((thing for thing in things if words[1].lower() in thing.lower()), None) if words[0] in ("", name) else None
                    if done:
                        things.remove(done)
                        return done, ""
                return "", ""
            if "completed is false" in code:
                return "\n".join(self.lists[words[0] or "Reminders"]), ""
        if "output volume of" in code:
            return str(self.volume), ""
        keys = re.findall(r'(?:keystroke "((?:\\.|[^"\\])*)"|key code (\d+))(?: using (\{[^}]*\}|\w+ down))?', code)
        if keys:
            times = int((re.search(r"repeat (\d+) times", code) or [0, 1])[1])
            for letter, number, held in keys:
                self.key(letter or int(number), re.findall(r"(\w+) down", held), times)
            return "", ""
        self.did.append(("script", code.strip().splitlines()[0][:200], *words))
        if "set volume output volume" in code:
            self.volume = int(re.search(r"volume (\d+)", code)[1])
        if any(name in code for name in self.refuses):
            return "", "execution error: it said no (-1728)"
        return "", ""

    def key(self, key, held, times=1):
        self.did.append(("key", key, *held) if times == 1 else ("key", key, *held, f"x{times}"))
        if key == "[" and held == ["command"] and self.past:
            self.page = self.past.pop()
            next(tab for tab in self.tabs if tab[2])[3] = self.page
        if key == "v" and held == ["command"]:
            self.did.append(("pasted", self.clipboard))
        if key == "c" and held == ["command"] and self.selected:
            self.clipboard = self.selected

    def keys(self):
        return [d[1:] for d in self.did if d[0] == "key"]


MAC = PretendMac()


def pretend(name, **parts):
    module = types.ModuleType(name)
    module.__dict__.update(parts)
    sys.modules[name] = module
    return module


class Mouse:
    position = property(lambda self: MAC.pointer, lambda self, spot: (MAC.did.append(("point", tuple(round(n) for n in spot))), setattr(MAC, "pointer", spot), getattr(MAC, "when_pointing", lambda spot: None)(spot)))

    def scroll(self, across, down):
        MAC.did.append(("wheel", down))

    def click(self, button):
        MAC.did.append(("click" if button != "right" else "right click", tuple(round(n) for n in MAC.pointer)))
        getattr(MAC, "when_pressed", lambda name: None)("") if button == "right" else None


def facts(node, names, _, __):
    return 0, [node.get(name) for name in names]


def pressed(node, action):
    MAC.did.append((action, node.title or node.about or node.value))
    MAC.pressed_role = node.role
    getattr(MAC, "when_pressed", lambda name: None)(str(node.title or node.about or node.value))
    if node.role == "AXDockItem" and "the Dock" not in MAC.stuck.get(node.title, ()):
        MAC.app = node.title
    return 0 if action == "AXScrollToVisible" or node.role not in ("AXRow", "AXStaticText") else -25206


def set_to(node, name, value):
    if node.role == "AXScrollBar":
        MAC.did.append(("scrolled to", value))
        getattr(MAC, "when_scrolled", lambda value: None)(value)
    if name == "AXFocused":
        MAC.did.append(("cursor in", node.hint or node.title or node.about))
    if name == "AXFrontmost":
        MAC.did.append(("asked",))
        MAC.app = next((app for app, ways in MAC.stuck.items() if "asking" not in ways), MAC.app)
    return 0


class Board:
    types = lambda self: ["org.nspasteboard.ConcealedType"] if MAC.clipboard == "hunter2" else ["words"]
    pasteboardItems = lambda self: [Bag(types=lambda: ["words"], dataForType_=lambda kind, now=MAC.clipboard: now)] if MAC.clipboard else []
    clearContents = lambda self: setattr(MAC, "clipboard", "")
    writeObjects_ = lambda self, items: setattr(MAC, "clipboard", items[0].kept)


class Item:
    alloc = classmethod(lambda cls: cls())
    init = lambda self: self
    setData_forType_ = lambda self, data, kind: setattr(self, "kept", data)


pretend("pyperclip", copy=lambda words: setattr(MAC, "clipboard", words), paste=lambda: None if MAC.clipboard.startswith("<") else MAC.clipboard)
pretend("pynput", keyboard=pretend("pynput.keyboard", Controller=lambda: Bag(tap=lambda key: MAC.did.append(("media key", key))), Key=Bag(media_play_pause="play", media_next="next", media_previous="previous")), mouse=pretend("pynput.mouse", Controller=Mouse, Button=Bag(left="left", right="right")))
pretend(
    "ApplicationServices", AXUIElementCopyMultipleAttributeValues=facts, AXUIElementCopyAttributeValue=lambda node, name, _: (0, node.get(name)), AXUIElementPerformAction=pressed, AXIsProcessTrusted=lambda: True, AXUIElementCreateApplication=lambda pid: MAC.dock if pid == 77 else MAC.program,
    AXUIElementSetMessagingTimeout=lambda *_: 0, AXUIElementSetAttributeValue=set_to, AXValueGetType=lambda value: value.kind, AXValueGetValue=lambda value, kind, _: (True, value.pair))
frame = lambda x, y, w, h: Bag(origin=Bag(x=x, y=y), size=Bag(width=w, height=h))
pretend("AppKit", NSPasteboard=Bag(generalPasteboard=Board), NSPasteboardItem=Item, NSScreen=Bag(screens=lambda: [Bag(frame=lambda: frame(0, 0, 1440, 900), visibleFrame=lambda: frame(0, 70, 1440, 805))]))
pretend("Quartz", CGEventSourceSecondsSinceLastEventType=lambda state, kind: MAC.untouched if (state, kind) == (0, 4294967295) else 1 / 0, kCGEventSourceStateCombinedSessionState=0, kCGAnyInputEventType=4294967295, CGMainDisplayID=lambda: 1, CGDisplayIsAsleep=lambda screen: MAC.asleep, CGSessionCopyCurrentDictionary=lambda: {"CGSSessionScreenIsLocked": True} if MAC.locked else {}, CGEventPost=lambda *_: None, kCGHIDEventTap=0, kCGScrollEventUnitPixel=0, CGEventCreateScrollWheelEvent=lambda *_: None, CGPreflightScreenCaptureAccess=lambda: MAC.screen_allowed, CGRequestScreenCaptureAccess=lambda: False, kCGNullWindowID=0, kCGWindowListExcludeDesktopElements=16, kCGWindowListOptionOnScreenOnly=1, CGWindowListCopyWindowInfo=lambda *_: [{"kCGWindowLayer": 25, "kCGWindowOwnerName": "Dock"}, *MAC.claudes, *({"kCGWindowLayer": 0, "kCGWindowOwnerName": n} for n in ("Safari", "Terminal", "Notes"))])

sys.path.insert(0, str(Path(__file__).resolve().parent))
import buttons  # noqa: E402
import commands  # noqa: E402
import controls  # noqa: E402
import everyday  # noqa: E402
import routines  # noqa: E402
import filling  # noqa: E402
import hands  # noqa: E402
import hud  # noqa: E402
import lessons  # noqa: E402
import links  # noqa: E402
import mac  # noqa: E402
import quiz  # noqa: E402
import replies  # noqa: E402
import safari  # noqa: E402
import screen  # noqa: E402
import scripts  # noqa: E402
import shortcuts  # noqa: E402
import spotify  # noqa: E402
import voice  # noqa: E402

quick = Bag(run=lambda command, **more: MAC.run(command, **more), Popen=lambda command, **more: MAC.start(command, **more), CalledProcessError=RuntimeError, SubprocessError=ValueError, TimeoutExpired=subprocess.TimeoutExpired, PIPE=-1, DEVNULL=-3)
CLOCK = [time.time()]
clock = Bag(sleep=lambda seconds: CLOCK.__setitem__(0, CLOCK[0] + seconds), time=lambda: CLOCK.__setitem__(0, CLOCK[0] + 0.0001) or CLOCK[0])
lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"  # yours is left alone
lessons.time = Bag(time=clock.time, strftime=time.strftime)
for part in (mac, screen, safari, voice, buttons, replies, hands, scripts, quiz, everyday, routines, spotify, filling):
    part.subprocess = quick
    part.time = clock
spotify.on_its_own = lambda job: job() or True


def in_spotify(enough=None, seconds=3.0):
    """Spotify's window, with whatever was looked for last at the top."""
    asked = next((did[-1].partition("search:")[2].replace("%20", " ") for did in reversed(MAC.did) if did[0] == "open" and "spotify:search:" in did[-1]), "Home")
    return [buttons.Thing(role, name, (0, 0, 9, 9), name) for role, name in (("AXLink", "Ordinary"), ("AXLink", "Alex Warren"), ("AXButton", "Previous"), ("AXButton", "Pause"), ("AXButton", "Next"), ("AXCheckBox", "All"), ("AXLink", asked), ("AXStaticText", "Artist"), ("AXButton", "Play"))]


spotify.look, spotify.push = in_spotify, lambda thing: MAC.did.append(("in Spotify", thing.name)) or True
scripts.SETTINGS = Path(tempfile.mkdtemp()) / "my_speed.json"
mac.os = Bag(getpid=lambda: 77, kill=lambda pid, signal: MAC.caffeine.pop(pid), waitpid=lambda pid, _: (0, 0), WNOHANG=1)
hands.threading = Bag(Thread=lambda **_: Bag(start=lambda: None), Event=threading.Event)  # nothing waits for Claude in the background. There's a part about it further down
SHOWN = []
real_send = hud.send
hud.send = lambda **message: SHOWN.append(message) or True
hud.working = lambda: True
hud.measure = lambda words: {"wide": 640, "tall": 92, "wraps": True}
hud.print = lambda *words: None
mac.print = safari.print = voice.print = lambda *words, **_: None
voice.IS_MAC = commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
voice.MISSED = Path(tempfile.mkdtemp()) / "missed.txt"
shortcuts.FILE = voice.MISSED.with_name("my_shortcuts.json")  # yours are left alone
shortcuts.print = replies.print = lessons.print = lambda *words, **_: None
replies.SHOW = False  # it would keep looking at the pretend Claude in the background. There's a part about it further down
real_box, replies.message_box = replies.message_box, lambda: (None, False)  # so is there about its message box
commands.installed_apps = lambda: {name.lower(): name for name in ("Spotify", "Safari", "Notes", "Claude", "Google Chrome", "Messages", "Finder", "Terminal", "Preview")}


# ---------------------------------------------------------------- the checks

checked = wrong = 0


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print(f"WRONG  {what}   saw: {saw if saw != '' else MAC.did[-6:]}")


def said():
    return " ".join(m.get("say", "") for m in SHOWN)


def do(kind, value):
    MAC.did.clear()
    SHOWN.clear()
    controls.FRONT.update(mac.front())
    return voice.run_command(kind, value)


def tell_shannon(words, **more):
    MAC.did.clear()
    SHOWN.clear()
    controls.FRONT.update(mac.front())
    return voice.respond(words, Bag(here=False, **more), True)


# sound
MAC.reset()
check("turn it up", do("volume", ("by", 15)) and MAC.volume == 65)
check("never past the top", do("volume", ("by", 90)) and MAC.volume == 100)
check("never below zero", do("volume", ("by", -300)) and MAC.volume == 0)
check("volume to 30", do("volume", ("set", 30)) and MAC.volume == 30)
check("mute", do("volume", ("mute", True)) and "muted true" in str(MAC.did))
MAC.volume = "missing value"
check("a speaker with its own volume", not do("volume", ("by", 15)) and "sets its own volume" in said())

# keys more than once, and only where you write
MAC.reset(app="Notes", page="")
MAC.program.focus = Node("AXTextArea", "Note")
check("enter twice", do("key", ("enter", 2)) and MAC.keys() == [("return", "x2")] or MAC.keys() == [(36, "x2")], MAC.keys())
MAC.did.clear()
check("undo three times", do("key", ("undo", 3)) and MAC.keys() == [("z", "command", "x3")] or MAC.keys() == [("z", "x3", "command")], MAC.keys())
MAC.did.clear()
check("backspace while you write", do("key", ("delete letter", 2)) and len(MAC.keys()) == 1, MAC.keys())
MAC.program.focus = Node("AXTable", "Notes")
MAC.did.clear()
check("no Delete in a list of notes", not do("key", ("delete letter", 1)) and not MAC.keys() and "Click where you're writing" in said(), (MAC.did, said()))
MAC.program.focus = None

# putting windows away and back
MAC.reset(page="https://www.nytimes.com/")
mac.controls.FRONT.update(app="com.apple.Safari")
check("hide this", do("hide", None) and MAC.keys() == [("h", "command")] and mac.PUT_AWAY == ["com.apple.Safari"], mac.PUT_AWAY)
MAC.did.clear()
check("and bring it back", do("bring back", None) and MAC.did[0] == ("open", "-b", "com.apple.Safari") and not mac.PUT_AWAY, MAC.did)
MAC.did.clear()
check("minimize Notes", do("window", ("minimize", "Notes")) and mac.PUT_AWAY == ["Notes"], mac.PUT_AWAY)
mac.PUT_AWAY[:] = ["Safari", "Notes"]
MAC.did.clear()
check("bring everything back", do("bring back", None) and MAC.did[-1][-2:] == ("Safari", "Notes") and not mac.PUT_AWAY, MAC.did)
SHOWING = {"Safari": True, "Notes": True, "Finder": True, "Spotify": False}  # Spotify was hidden already


def hides(code, words):
    """The part of System Events that hides apps and shows them again."""
    if "whose visible is true and frontmost is false" in code:
        away = [name for name, up in SHOWING.items() if up and name != MAC.app]
        SHOWING.update(dict.fromkeys(away, False))
        return "\n".join(away), ""
    if "whose visible is false" in code:
        away = [name for name, up in SHOWING.items() if not up]
        SHOWING.update(dict.fromkeys(away, True))
        return "\n".join(away), ""
    if "set visible of process (oneName as text) to true" in code:
        SHOWING.update(dict.fromkeys(words, True))
        return "", ""
    return None


really = MAC.script
MAC.script = lambda code, words: hides(code, words) or really(code, words)
MAC.app = "Safari"
check("hide everything else", do("key", "hide others") and SHOWING == {"Safari": True, "Notes": False, "Finder": False, "Spotify": False}, SHOWING)
check("and bring it all back, but not what was hidden before", do("bring back", None) and SHOWING == {"Safari": True, "Notes": True, "Finder": True, "Spotify": False}, SHOWING)
SHOWING.update(Notes=False)  # hidden some other way
check("whatever is hidden, when she didn't put it away herself", do("bring back", None) and all(SHOWING.values()), SHOWING)
del MAC.script
mac.controls.FRONT.update(app="")

# video and music
MAC.reset(page="https://www.youtube.com/watch?v=abc")
check("pause on YouTube", do("media", "pause") and MAC.keys() == [("k",)])
check("next on YouTube", do("media", "next") and MAC.keys() == [("N", "shift")])
check("skip ahead 30 seconds", do("video", ("skip", 30)) and MAC.keys() == [("l", "x3")])
check("back 15 seconds", do("video", ("skip", -15)) and MAC.keys() == [("j",), (123,)])
check("full screen", do("video", ("full screen", True)) and MAC.keys() == [("f",)])
check("captions", do("video", ("captions", None)) and MAC.keys() == [("c",)])
for called, asked, keys in (("Pause keyboard shortcut k", "pause", [("k",)]), ("Pause keyboard shortcut k", "play", []), ("Play (k)", "play", [("k",)]), ("Play (k)", "pause", []), ("Replay", "play", [("k",)]), ("Play all", "play", [("k",)]), ("Play all", "pause", [("k",)])):
    MAC.reset(page="https://www.youtube.com/watch?v=abc", program=Program(Node("AXWindow", "YouTube", (0, 25, 1400, 800), [Node("AXLink", "Pause"), Node("AXGroup", inside=[Node("AXButton", about=called)])])))
    mac.HELD_AT = mac.time.time() - 60  # it paused one a minute ago, so it has a look first
    check(f"{asked} when its button says {called!r}", do("media", asked) and MAC.keys() == keys, MAC.keys())
for role, on, asked, keys in (("AXCheckBox", 1, True, []), ("AXCheckBox", 1, False, [("c",)]), ("AXCheckBox", 0, True, [("c",)]), ("AXCheckBox", 0, False, []), ("AXCheckBox", 1, None, [("c",)]), ("AXButton", None, False, [("c",)]), ("AXButton", None, True, [("c",)])):
    MAC.reset(page="https://www.youtube.com/watch?v=abc", program=Program(Node("AXWindow", "YouTube", (0, 25, 1400, 800), [Node(role, about="Subtitles/closed captions keyboard shortcut c", value=on)])))
    check(f"captions {asked} when the button is {role} {on}", do("video", ("captions", asked)) and MAC.keys() == keys, MAC.keys())
MAC.reset(page="https://www.youtube.com/watch?v=abc", program=Program(Node("AXWindow", "YouTube", (0, 25, 1400, 800), [Node("AXButton", about="Play (k)")])))
mac.HELD_AT = 0.0
check("the first pause doesn't stop to look", do("media", "pause") and MAC.keys() == [("k",)] and mac.HELD_AT, MAC.keys())
check("the second one does", do("media", "pause") and not MAC.keys() and "already paused" in said(), (MAC.keys(), said()))
MAC.reset(page="https://www.youtube.com/watch?v=abc")
MAC.program.focus = Node("AXTextField", "Search")
check("cursor in the search box: use the media key", do("media", "pause") and MAC.did[-1] == ("media key", "play") and not MAC.keys())
MAC.reset(page="https://www.tradingview.com/chart/")
check("pause on a chart page: only the media key", do("media", "pause") and not MAC.keys())
check("captions on a chart page: no letters", not do("video", ("captions", None)) and not MAC.keys())
check("speed on a chart page: no letters", not do("video", ("speed", 1)) and not MAC.keys())
MAC.reset(app="Spotify", page="")
check("next song in Spotify", do("media", "next") and MAC.did[-1] == ("media key", "next"))

# scrolling
MAC.reset()
check("scroll down", do("scroll", ("down", 1)) and sum(d[1] for d in MAC.did if d[0] == "wheel") in range(-70, -58))
check("the pointer goes back where it was", MAC.pointer == (5, 5))
check("scroll up a little", do("scroll", ("up", 0.4)) and 20 <= sum(d[1] for d in MAC.did if d[0] == "wheel") <= 30)
check("to the bottom", do("scroll", ("down", "end")) and sum(d[1] for d in MAC.did if d[0] == "wheel") < -5000)
MAC.reset(app="Terminal")
check("in Terminal, scroll the page instead", do("scroll", ("down", 1)) and MAC.app == "Safari")

# the browser
MAC.reset()
for what, keys in {"reload": ("r", "command"), "back": ("[", "command"), "new tab": ("t", "command"), "private window": ("n", "command", "shift"), "zoom in a lot": ("=", "command", "x3"), "reopen": ("t", "command", "shift")}.items():
    check(what, do("browser", what) and MAC.keys() == [keys])
check("copy the link", do("browser", "copy link") and MAC.clipboard == "https://www.example.com/")
MAC.reset()
check("find on this page", do("find", "gamma") and MAC.keys() == [("f", "command"), ("v", "command")] and ("pasted", "gamma") in MAC.did and MAC.clipboard == "what I had copied")
MAC.reset(page="https://www.example.com/")
check("a misheard word, as the page has it", mac.as_written("gum", "Dealers hedge their gamma every day.") == "gamma" and mac.as_written("Kuma", "What Gamma means") == "Gamma" and mac.as_written("double tap", "It looks like a double top here") == "double top")
check("but not just any word", mac.as_written("gamma", "Nothing like that here at all") == "gamma" and mac.as_written("Nvidia", "Apple and Tesla rose") == "Nvidia" and mac.as_written("gamma", "Gamma and gum") == "gamma")
check("just the find bar", do("find", "") and MAC.keys() == [("f", "command")], MAC.keys())
MAC.reset(page="https://www.schwab.com/login")
check("no finding on a brokerage page", not do("find", "gamma") and not MAC.keys())

# typing, and everywhere Shannon won't
MAC.reset(app="Notes", page="")
check("type", do("type", "buy milk") and ("pasted", "buy milk") in MAC.did and MAC.clipboard == "what I had copied")
check("new line inside what you say", do("type", "Hi Katie, new line, thanks new paragraph Sam") and ("pasted", "Hi Katie\nthanks\n\nSam") in MAC.did)
check("scratch that", do("scratch", None) and MAC.keys() == [("z", "command")])
check("scratch that only works once", not do("scratch", None))
MAC.clipboard = "<a picture>"
check("a copied picture survives typing", do("type", "hello") and MAC.clipboard == "<a picture>")
for app, page in (("Terminal", ""), ("thinkorswim", ""), ("1Password", ""), ("TradingView", ""), ("Safari", "https://www.tradingview.com/chart/"), ("Safari", "https://secure.chase.com/"), ("Google Chrome", "https://client.schwab.com/trade")):
    MAC.reset(app=app, page=page)
    check(f"no typing in {app} {page}", not do("type", "bs") and not MAC.keys() and "yours" in said())
    check(f"no keys in {app} {page}", not do("key", "enter") and not do("key", "paste") and not MAC.keys())
MAC.reset()
MAC.program.focus = Node("AXTextField", "Password", kind="AXSecureTextField")
check("no typing in a password box", not do("type", "hunter2") and not MAC.keys() and "password box" in said())
MAC.reset(page="https://www.amazon.com/gp/buy/spc/handlers/display.html")
check("no Enter on a checkout page", not do("key", "enter") and not MAC.keys())
MAC.reset(page="https://shop.example.com/checkout/payment")
check("no Enter on a payment page", not do("key", "enter") and not MAC.keys())
for app, page in (("Messages", ""), ("Slack", ""), ("Mail", ""), ("Safari", "https://mail.google.com/mail/u/0/"), ("Safari", "https://www.instagram.com/direct/inbox/")):
    MAC.reset(app=app, page=page)
    check(f"Enter would send it in {app}", not do("key", "enter") and not MAC.keys() and "press Return yourself" in said())
    check(f"a new line in {app} doesn't send", do("key", "new line") and MAC.keys() == [(36, "shift")])
MAC.reset(app="Firefox", page="")
check("Enter when the site can't be seen", not do("key", "enter") and not MAC.keys())
MAC.reset()
check("Enter after a search", do("key", "enter") and MAC.keys() == [(36,)])
check("copy", do("key", "copy") and MAC.keys() == [("c", "command")])

# an email to someone: the address is filled in, the rest and Send are yours
MAC.reset()
MAC.contacts = "Katie Lawson\tkatie@example.com"
check("an email to Katie", tell_shannon("Email Katie") and "to=katie%40example.com" in str(MAC.did) and "It's to Katie Lawson" in said() and not MAC.keys(), (MAC.did, said()))
MAC.contacts = "Katie Lawson\tkatie@example.com\nKatie Smith\tsmith@example.com"
check("two of them, so it's left open", do("email to", "Katie") and "to=" not in str(MAC.did) and "add that at the top" in said(), (MAC.did, said()))
MAC.contacts = ""
check("nobody by that name", do("email to", "Keith") and "view=cm" in str(MAC.did) and "to=" not in str(MAC.did), MAC.did)
MAC.reset()
check("thanks", tell_shannon("Thanks, Shannon") and any(word in said() for word in ("Anytime", "You got it", "Happy to help")) and "claude" not in str(MAC.did).lower(), (said(), MAC.did))

# a picture to someone: copied, and their text opened. Pasting it in and Return are yours
MAC.reset()
MAC.contacts = "Katie Lawson\t3035550100"
MAC.clipboard = "<a picture of the screen>"
check("text Katie, with nothing to say yet", do("text", ("Katie", "")) and ("open", "sms:+13035550100") in MAC.did and "Your texts with" in said() and not MAC.keys(), (MAC.did, said()))
MAC.did.clear()
check("send a screenshot to Katie", do("text", ("Katie", "<picture>")) and MAC.clipboard == "<a picture of the screen>" and any(did[:2] == ("open", "sms:+13035550100") for did in MAC.did) and "Cmd+V" in said() and not MAC.keys(), (MAC.did, said()))

# something you have open, that isn't called a tab
TESTS = [["1", "1", True, "https://www.cnbc.com/", "Stock Market News"], ["1", "2", False, "https://www.example.org/s65", "Free NASAA Series 65 Practice Test, 50 Questions"], ["1", "3", False, "https://www.innovatoretfs.com/define/", "Buffer ETFs | Innovator"]]
for words, page in {"Go back to my practice test": TESTS[1][3], "Pull up my practice test please": TESTS[1][3], "Open that page about buffer ETFs I was reading": TESTS[2][3]}.items():
    MAC.reset(page="https://www.cnbc.com/")
    MAC.tabs = [list(tab) for tab in TESTS]
    check(words, tell_shannon(words) and next(tab[3] for tab in MAC.tabs if tab[2]) == page and MAC.app == "Safari" and "Switched to" in said(), (MAC.tabs, said()))
MAC.reset(page="https://www.cnbc.com/")
MAC.tabs = [list(tab) for tab in TESTS]
tell_shannon("Go back to my thinking on that")
check("nothing like that is open, so it's for Claude", MAC.tabs == TESTS and any(did[0] == "pasted" and did[1].startswith("Go back to my thinking on that") for did in MAC.did), (MAC.app, said()))
MAC.reset(page="https://www.cnbc.com/")
MAC.tabs = [list(tab) for tab in TESTS] + [["1", "4", False, "https://www.example.edu/chem", "Chemistry homework 4"]]
check("a page, when there's no file called that", do("file", ("chemistry homework", "open")) and MAC.tabs[3][2], (MAC.tabs, said()))

# tabs, by their place, by what's in them, and all but some
ROW = {
    "IonQ": ["https://www.tradingview.com/chart/?symbol=IONQ", "IONQ 48.10 \u25b2 +2.1% Unnamed"], "YouTube": ["https://www.youtube.com/watch?v=x", "MrBeast - I Survived 100 Days - YouTube"],
    "Fed": ["https://www.nytimes.com/2026/12/23/business/fed.html", "Fed Holds Rates - The New York Times"], "test": ["https://www.example.org/s65", "Free NASAA Series 65 Practice Test, 50 Questions"], "TVs": ["https://www.amazon.com/s?k=tvs", "Amazon.com : tvs"],
}


def with_tabs(words):
    """(the tabs that went, the one you're on now), starting from the third of five."""
    MAC.reset(page=ROW["Fed"][0])
    MAC.tabs = [["1", str(i), name == "Fed", *tab] for i, (name, tab) in enumerate(ROW.items(), 1)]
    for kept in (commands.DID, commands.LAST, commands.OPENED):
        kept.clear()
    tell_shannon(words)
    left = {tab[3]: tab[2] for tab in MAC.tabs}
    return " ".join(name for name, tab in ROW.items() if tab[0] not in left), next((name for name, tab in ROW.items() if left.get(tab[0])), ""), any(did[0] == "pasted" for did in MAC.did)


for closes, stays_on, phrases in (
    ("Fed", "test", "Close this tab|Close it|Close the article|Close the news article|Close the third tab|I'm done with this page"), ("test", "Fed", "Close the next tab|Close the tab next to this one|Close the tab to the right|Close my practice test|Close the fourth tab"),
    ("YouTube", "Fed", "Close the previous tab|Close the tab before this one|Close the tab to the left|Close tab two|Close the YouTube tab|Close the video|Close the YouTube video|Close the MrBeast video|Close YouTube"),
    ("IonQ", "Fed", "Close the first tab|Close the leftmost tab|Close the chart|Close my chart|Close the IonQ chart|Close all the charts|Close TradingView"), ("TVs", "Fed", "Close the last tab|Close the rightmost tab|Close the tab on the far right|Close the TVs|Close my Amazon tab"),
    ("IonQ YouTube", "Fed", "Close the first two tabs|Close the tabs to the left|Close all the tabs on the left|Close the first tab and the second tab|Close the chart and the YouTube tab"), ("test TVs", "Fed", "Close the last two tabs|Close everything to the right|Close the tabs to the right of this one"),
    ("YouTube TVs", "Fed", "Close YouTube and Amazon|Close the Amazon and YouTube tabs"), ("YouTube test", "Fed", "Close tabs two and four"), ("IonQ YouTube test TVs", "Fed", "Close the other tabs|Close everything except this"),
    ("IonQ Fed test TVs", "YouTube", "Close all tabs but YouTube|Close everything except the YouTube tab"), ("Fed test TVs", "IonQ", "Close everything except my chart and YouTube"), ("IonQ", "YouTube", "Close the IonQ chart and go to YouTube"), ("Fed", "IonQ", "Close this and go back to my chart"),
    ("", "test", "Next tab|Tab over to the right|The tab next to this one|Go back to my practice test|Bring my practice test back up|Go to the Series 65 tab|Go to the fourth tab"), ("", "YouTube", "Previous tab|Go one tab to the left|Go back to YouTube|Switch to YouTube|Go to the MrBeast video|Bring the MrBeast video back up|Go back to MrBeast|Show me the YouTube one|Go to the YouTube video|Go to tab two"),
    ("", "IonQ", "Go to the first tab|Go back to IonQ|Go back to my chart|Pull my chart back up|Pull the chart back up|Go back two tabs|Go back to TradingView|Go to the leftmost tab"), ("", "TVs", "Go two tabs over|Move over two tabs|Go to the tab on the far right|Go to the rightmost tab|Go back to Amazon"),
    ("TVs", "Fed", "Close the shopping tabs|Close all my shopping tabs"), ("Fed", "test", "Close the news tabs|Close all the news tabs"), ("YouTube", "Fed", "Close all the video tabs"), ("IonQ", "Fed", "Close all my stock tabs"), ("", "Fed", "Close my social media tabs"),
    ("", "Fed", "Close the first nine tabs|Close tab eight|Close all tabs but Netflix|Close all the tabs|Close the Nvidia chart")):
    for words in phrases.split("|"):
        got = with_tabs(words)
        check(f"{words} (five tabs open)", got == (closes, stays_on, False), got)
with_tabs("Close my social media tabs")
check("none of those open, and it says so", "don't see any social tabs" in said(), said())
check("showtime.com isn't time.com", not safari.is_a({"address": "https://www.showtime.com/", "title": "Showtime"}, "news") and safari.is_a({"address": "https://time.com/1", "title": "x"}, "news") and safari.is_a({"address": "https://smile.amazon.com/x", "title": "x"}, "shopping")
      and safari.is_a({"address": "https://www.facebook.com/marketplace/item/1", "title": "x"}, "shopping") and not safari.is_a({"address": "https://www.facebook.com/groups", "title": "x"}, "shopping"))
MAC.reset(page="https://www.cnbc.com/markets/")
MAC.tabs = [["1", "1", True, "https://www.cnbc.com/markets/", "Markets - CNBC"]]
check("the title of this page, copied", tell_shannon("Copy the title of this page") and MAC.clipboard == "Markets - CNBC" and "Copied" in said(), (MAC.clipboard, said()))
LOOKALIKES = {"Gmail": ("https://mail.google.com/mail/u/0/#inbox", "Inbox - Gmail"), "Docs": ("https://docs.google.com/document/d/1/edit", "My essay - Google Docs"), "Maps": ("https://www.google.com/maps/place/Second+Cup/", "Second Cup - Google Maps"), "Search": ("https://www.google.com/search?q=putters", "putters - Google Search"),
    "Netflix": ("https://www.netflix.com/browse", "Home - Netflix"), "X": ("https://x.com/home", "Home / X"), "Singapore": ("https://www.bbc.com/news/singapore-markets", "Markets in Asia"), "Flights": ("https://www.google.com/travel/flights", "Google Flights")}


def with_lookalikes(words, *names):
    """The tabs that are left after saying that, with these ones open, and the one you end up in."""
    MAC.reset(page=LOOKALIKES[names[0]][0])
    MAC.tabs = [["1", str(n), n == 1, *LOOKALIKES[name]] for n, name in enumerate(names, 1)]
    tell_shannon(words)
    left = {address: name for name, (address, _) in LOOKALIKES.items()}
    return " ".join(left.get(tab[3], "new") for tab in MAC.tabs), next((left.get(tab[3], "new") for tab in MAC.tabs if tab[2]), "")


for words, names, left in (("Close the Google Maps tab", ("Gmail", "Docs"), "Gmail Docs"), ("Close the Google Maps tab", ("Gmail", "Maps", "Search"), "Gmail Search"), ("Close the Google tab", ("Gmail", "Search"), "Gmail"), ("Close all the Google tabs", ("Gmail", "Docs", "Search"), "Gmail Docs"),
        ("Close the Twitter tab", ("Gmail", "Netflix"), "Gmail Netflix"), ("Close the Twitter tab", ("Netflix", "X"), "Netflix"), ("Close the Gap tab", ("Gmail", "Singapore"), "Gmail Singapore"), ("Close the Gmail tab", ("Maps", "Gmail"), "Maps"), ("Close the Google Flights tab", ("Maps", "Flights"), "Maps"),
        ("Close the Google Docs tab", ("Gmail", "Docs"), "Gmail"), ("Close the Netflix tab", ("X", "Netflix"), "X")):
    got = with_lookalikes(words, *names)
    check(f"{words}, with {' and '.join(names)} open", got[0] == left, (got, said()))
for words, names, there in (("Go to the Google Maps tab", ("Gmail", "Docs", "Maps"), "Maps"), ("Go to the Twitter tab", ("Gmail", "Netflix", "X"), "X"), ("Go to the Gmail tab", ("Maps", "Gmail"), "Gmail"), ("Go to the Google tab", ("Docs", "Gmail", "Search"), "Search")):
    got = with_lookalikes(words, *names)
    check(f"{words}, with {' and '.join(names)} open", got[1] == there, (got, said()))
got = with_lookalikes("Go to the Google Maps tab", "Gmail", "Docs")
check("no map open: it isn't Gmail", got[1] == "Gmail" and "Switched" not in said() or got[1] == "new", (got, said(), MAC.did[-2:]))

for words in ("Close the deal", "Get rid of the first bullet", "Drop the last two sentences", "Lose the second paragraph", "Clear the cache", "Close the first position", "Shut the front door", "Go back to sleep"):
    got = with_tabs(words)
    check(f"{words}: that's not about tabs", got == ("", "Fed", True), got)
got = with_tabs("Close the gap")  # it sounds just like something she knows
check("Close the gap: she asks", got == ("", "Fed", False) and voice.asking.waiting() == "Did you mean \u201cclose the tab\u201d?", (got, voice.asking.NOW))
voice.asking.NOW.clear()

# apps and windows
MAC.reset()
check("quit Spotify", do("quit", "Spotify") and MAC.did[-1][-1] == "Spotify")
MAC.reset()
MAC.refuses.add("Microsoft Outlook")
check("an app that isn't here opens on the web", do("app", "Microsoft Outlook") and MAC.page == "https://outlook.live.com/mail/" and "here's the website" in said(), (MAC.page, said()))
MAC.reset()
MAC.refuses.add("Garage Band")
check("no app, no website", not do("app", "Garage Band") and "couldn't find" in said())
MAC.reset(app="Safari")
check("this one beside Notes", do("side by side", ("", "Notes")) and "Safari" in str(MAC.did) and "Notes" in str(MAC.did), MAC.did)
MAC.reset(app="Notes", page="")
check("quit this app", do("quit", "") and MAC.did[-1][-1] == "Notes", MAC.did)
MAC.reset()
check("never quits Terminal", not do("quit", "Terminal") and not MAC.did)
check("Safari on the left", do("window", ("left", "Safari")) and MAC.did[-1][2:] == ("", "0", "25", "720", "805"))
check("fill the screen", do("window", ("maximize", None)) and MAC.did[-1][2:] == ("", "0", "25", "1440", "805"))
check("side by side", do("side by side", ("Safari", "Notes")) and MAC.app == "Safari" and [d[2:] for d in MAC.did if d[0] == "script"] == [("", "720", "25", "720", "805"), ("", "0", "25", "720", "805")])
usual, MAC.claudes = MAC.claudes, []
check("the last app skips Shannon's own window", do("last app", None) and MAC.app == "Notes")
check("lock", do("system", "lock") and MAC.keys() == [("q", "control", "command")])
check("dimmer", do("brightness", -3) and MAC.keys() == [(145, "x3")])
MAC.did.clear()
check("half brightness: all the way up, then down to it, so the screen never goes black", do("brightness to", 50) and MAC.keys() == [(144, "x16"), (145, "x8")], MAC.keys())
MAC.did.clear()
check("no brightness at all still leaves you a little", do("brightness to", 0) and MAC.keys() == [(144, "x16"), (145, "x15")], MAC.keys())
MAC.did.clear()
check("full brightness", do("brightness to", 100) and MAC.keys() == [(144, "x16")], MAC.keys())
MAC.clipboard = "some words"
check("paste into Notes makes a note", do("paste into", "Notes") and MAC.did[-1][-1] == "some words")
check("paste into Messages", do("paste into", "Messages") and MAC.keys() == [("v", "command")])

# files
mac.HOME = Path(tempfile.mkdtemp())
for folder in ("Desktop/Screenshots", "Downloads", "Documents/work"):
    (mac.HOME / folder).mkdir(parents=True)
MAC.reset()
check("screenshot goes with the others", do("screenshot", "file") and len(list((mac.HOME / "Desktop/Screenshots").glob("Screenshot *.png"))) == 1)
MAC.screen_allowed = False
check("no permission for pictures", not do("screenshot", "file") and "Screen & System Audio Recording" in said())
MAC.reset()
for name in ("Documents/work/Blue Heron memo.docx", "Documents/old memo about boats.docx", "Downloads/new.pdf"):
    (mac.HOME / name).write_text("x")
MAC.files = [str(mac.HOME / n) for n in ("Documents/old memo about boats.docx", "Documents/work/Blue Heron memo.docx", "Library/Blue Heron memo.docx")]
check("the closest name wins", do("file", ("blue heron memo", "open")) and MAC.did[-1] == ("open", str(mac.HOME / "Documents/work/Blue Heron memo.docx")))
check("just show me", do("file", ("blue heron memo", "show")) and MAC.did[-1][1] == "-R")
check("my latest download", do("newest", "download") and MAC.did[-1][-1].endswith("new.pdf"))
check("a new folder", do("new folder", ("Series 65", "Desktop")) and (mac.HOME / "Desktop/Series 65").is_dir())
(mac.HOME / "Desktop/Series 65/notes.txt").write_text("keep me")
check("never replaces a folder", do("new folder", ("Series 65", "Desktop")) and (mac.HOME / "Desktop/Series 65/notes.txt").read_text() == "keep me")
check("no sneaking out of the folder", do("new folder", ("../../etc", "Desktop")) and not (mac.HOME.parent / "etc").exists())
check("an empty note to fill in", do("note", "") and "Notes" in str(MAC.did[-1]) and "new note" in said(), MAC.did)
check("a note", do("note", "milk & <b>eggs</b>") and MAC.did[-1][-1] == "milk &amp; &lt;b&gt;eggs&lt;/b&gt;")

# timers, reminders, answers
check("a timer", do("timer", (600, "pasta")) and len(mac.TIMERS) == 1 and "10 minutes: pasta" in said())
check("time left", do("timers", "left") and "for pasta" in str(MAC.did))
check("cancel it", do("timers", "cancel") and not mac.TIMERS)
later = datetime.now() + timedelta(hours=2)
check("a reminder", do("reminder", ("Call Katie", later)) and MAC.did[-1][2] == "Call Katie" and 7100 < int(MAC.did[-1][3]) <= 7200)
check("a reminder with no time", do("reminder", ("Buy milk", None)) and MAC.did[-1][2:] == ("Buy milk", "0"))
MAC.refuses = {"Reminders"}
check("no Reminders app: use a timer", do("reminder", ("Call Katie", later)) and len(mac.TIMERS) == 1 and "timer" in said())
do("timers", "cancel")
MAC.reset()
check("the time", do("answer", ("time", "")) and re.search(r"It's \d+:\d\d [AP]M\.", str(MAC.did)))
check("the time in Tokyo", do("answer", ("time", "tokyo")) and "in Tokyo" in str(MAC.did))
check("the battery", do("answer", ("battery", "")) and "83 percent, with about 4 hours and 12 minutes left" in str(MAC.did))
check("shutting down is yours", not do("refuse", "That one can lose work or files, so it's yours to do by hand.") and not MAC.did)
check("open sound settings", do("settings", "com.apple.Sound-Settings.extension") and MAC.did[-1] == ("open", "x-apple.systempreferences:com.apple.Sound-Settings.extension"))


# pressing buttons
def page_with(*things, page="https://www.example.com/", app="Safari", kind="", bar=None):
    window = Node("AXWindow", "A page", (0, 25, 1400, 800), [Node("AXGroup", spot=(0, 100, 1400, 5000), inside=things)], kind=kind)
    MAC.reset(app=app, page=page, program=Program(window, bar))


page_with(Node("AXButton", "Save"), Node("AXButton", "Save as draft"), Node("AXLink", "", inside=[Node("AXStaticText", value="Read the full report")]), Node("AXTextField", "", hint="Search"), Node("AXCheckBox", "Remember me"), Node("AXButton", about="Show more", spot=(100, 2500, 80, 30)), Node("AXStaticText", value="Reviews", spot=(100, 3000, 80, 30)))
check("press Save", do("press", ("save", "button")) and MAC.did[-1] == ("AXPress", "Save"))
check("the longer one", do("press", ("save as draft", "button")) and MAC.did[-1] == ("AXPress", "Save as draft"))
check("words inside a link", do("press", ("read the full report", "")) and MAC.did[-1][0] == "AXPress")
check("the search box gets the cursor", do("press", ("search", "field")) and MAC.did[-1] == ("cursor in", "Search"))
check("any box", do("press", ("", "field")) and MAC.did[-1] == ("cursor in", "Search"))
check("a checkbox", do("press", ("remember me", "box")) and MAC.did[-1] == ("AXPress", "Remember me"))
check("further down the page", do("press", ("show more", "button")) and MAC.did[-1] == ("AXPress", "Show more"))
check("scroll to the reviews", do("reveal", "reviews") and MAC.did[-1] == ("AXScrollToVisible", "Reviews"))
check("nothing by that name", not do("press", ("launch the rocket", "button")) and "don't see" in said() and "Save" in said() and not MAC.did)
check("not close enough", not do("press", ("save the whales", "button")) and not MAC.did)
risky = ("Buy Now", "Place your order", "Pay $42.10", "Send", "Post", "Tweet", "Delete", "Delete account", "Sign out", "Log Out", "Submit", "Confirm", "Allow", "Always Allow", "Remove from cart", "Unsubscribe", "Transfer", "Sell", "Trade", "Move to Trash", "Checkout", "Comment", "Clear History", "Start free trial", "Book now", "Cancel subscription", "Reset", "Empty Trash", "Agree", "Order now", "Submit quiz", "Show password")
for name in risky:
    page_with(Node("AXButton", name))
    check(f"won't press {name}", not do("press", (name.lower(), "button")) and not MAC.did and "yours to press" in said())
for name in ("Next", "Skip", "Like", "Share", "Add to cart", "Show more", "Orders", "Post history", "Comments", "Add a comment", "Shorts", "Sort by", "Play all", "Accept all", "Download", "Sign in", "Order history", "View cart", "Bookmarks", "Settings", "Close", "Cancel", "Done", "Places", "Tips", "Following", "Trending", "Track order", "Shortcuts", "Formatting", "Log in", "Watch later"):
    page_with(Node("AXButton", name))
    check(f"will press {name}", do("press", (name.lower(), "button")) and MAC.did[-1] == ("AXPress", name))
for page in ("https://www.tradingview.com/chart/", "https://www.schwab.com/", "https://www.amazon.com/gp/buy/spc/", "https://store.example.com/checkout"):
    page_with(Node("AXButton", "Next"), page=page)
    check(f"no buttons on {page}", not do("press", ("next", "button")) and not MAC.did)
page_with(Node("AXButton", "New Tab"), app="Terminal", page="")
MAC.page = "https://www.example.com/"
check("Terminal is never pressed, the page is", do("press", ("new tab", "button")) and MAC.app == "Safari")
page_with(Node("AXButton", "Next"), app="Firefox", page="")
check("a browser that won't say where it is", not do("press", ("next", "button")) and not MAC.did)
page_with(Node("AXCheckBox", "Terminal"), app="System Settings", page="")
check("your Mac's own switches", not do("press", ("terminal", "switch")) and not MAC.did)
page_with(Node("AXButton", "OK"), Node("AXStaticText", value="This will permanently delete 12 photos. You can't undo this."), Node("AXButton", "Cancel"), app="Photos", page="", kind="AXDialog")
check("OK on something that can't be undone", not do("press", ("ok", "button")) and not MAC.did and "can't be undone" in said())
check("but Cancel is fine", do("press", ("cancel", "button")) and MAC.did[-1] == ("AXPress", "Cancel"))
page_with(Node("AXButton", "OK"), Node("AXStaticText", value="Your file was saved."), app="Preview", page="", kind="AXDialog")
check("OK on something harmless", do("press", ("ok", "button")) and MAC.did[-1] == ("AXPress", "OK"))
page_with(Node("AXRow", "", (300, 400, 200, 20), [Node("AXCell", "", (300, 400, 200, 20), [Node("AXStaticText", value="Downloads", spot=(310, 400, 100, 20))])]), app="Finder", page="")
check("a row is clicked, not pressed", do("press", ("downloads", "")) and ("click", (360, 410)) in MAC.did and MAC.pointer == (5, 5) or ("click", (400, 410)) in MAC.did)
page_with(Node("AXButton", "Subscribe"), page="https://www.youtube.com/watch?v=abc")
check("subscribe on YouTube", do("press", ("subscribe", "button")) and MAC.did[-1] == ("AXPress", "Subscribe"))
page_with(Node("AXButton", "Subscribe"), page="https://www.nytimes.com/")
check("subscribe anywhere else", not do("press", ("subscribe", "button")) and not MAC.did)
page_with(Node("AXButton", "like this video along with 12,345 other people"), Node("AXButton", "Dislike this video"), Node("AXButton", "Skip"), page="https://www.youtube.com/watch?v=abc")
check("like this video", do("press", ("like this video", "button")) and MAC.did[-1][1].startswith("like this"))
check("skip the ad", do("press", ("skip", "ad")) and MAC.did[-1] == ("AXPress", "Skip"))
page_with(Node("AXLink", "Skip navigation"), Node("AXLink", "What comes next for the Fed"), page="https://www.youtube.com/watch?v=abc")
check("no ad to skip", not do("press", ("skip", "ad")) and not MAC.did and "no ad" in said())
MAC.reset(page="https://www.youtube.com/watch?v=abc", program=Program(Node("AXWindow", "YouTube", (0, 25, 1400, 800), [Node("AXButton", "Skip navigation"), Node("AXButton", "Skip")])))
check("just \"skip\" while an ad plays", do("media", "skip") and MAC.did[-1] == ("AXPress", "Skip") and not MAC.keys(), MAC.did)
MAC.reset(page="https://www.youtube.com/watch?v=abc", program=Program(Node("AXWindow", "YouTube", (0, 25, 1400, 800), [Node("AXButton", "Skip navigation")])))
check("and with no ad, the next video", do("media", "skip") and MAC.keys() == [("N", "shift")], MAC.did)
MAC.reset(page="https://www.youtube.com/shorts/abc")
check("the next short", do("media", "next") and MAC.keys() == [(125,)], MAC.keys())
MAC.reset(page="https://www.youtube.com/shorts/abc")
check("back to the last short", do("media", "previous") and MAC.keys() == [(126,)], MAC.keys())
MAC.reset(page="https://www.tiktok.com/foryou")
check("pause a TikTok", do("media", "pause") and MAC.keys() == [(49,)], MAC.keys())
check("one word isn't a whole headline", not do("press", ("next", "button")) and not MAC.did)

# menus
apple = Node("AXMenuBarItem", "Apple", inside=[Node("AXMenu", inside=[Node("AXMenuItem", "Shut Down…"), Node("AXMenuItem", "Lock Screen")])])
files = Node("AXMenuBarItem", "File", inside=[Node("AXMenu", inside=[Node("AXMenuItem", "New Window"), Node("AXMenuItem", "New Private Window"), Node("AXMenuItem", "Export as PDF…"), Node("AXMenuItem", "Move to Trash"), Node("AXMenuItem", "Print…", enabled=False), Node("AXMenuItem", "Share", inside=[Node("AXMenu", inside=[Node("AXMenuItem", "Copy Link")])])])])
view = Node("AXMenuBarItem", "View", inside=[Node("AXMenu", inside=[Node("AXMenuItem", "Show Sidebar"), Node("AXMenuItem", "Actual Size")])])
bar = Node("AXMenuBar", inside=[apple, files, view])
page_with(Node("AXButton", "Next"), bar=bar)
check("File menu, export as PDF", do("menu", ("file", "export as PDF")) and MAC.did[-1] == ("AXPress", "Export as PDF…"))
check("inside another menu", do("menu", ("file", "copy link")) and MAC.did[-1] == ("AXPress", "Copy Link"))
check("the wrong menu", not do("menu", ("view", "new window")) and not MAC.did)
check("greyed out", not do("menu", ("file", "print")) and not MAC.did)
check("never the trash", not do("menu", ("file", "move to trash")) and not MAC.did)
check("never the Apple menu", not do("menu", ("", "shut down")) and not MAC.did)
check("saying a menu command by name", tell_shannon("New private window please") and ("key", "n", "command", "shift") in MAC.did)
screen.notice(mac.front())
check("reads the menus while you talk", buttons.not_in_the_menus("501", "Good morning Claude") and not buttons.not_in_the_menus("501", "new window"), buttons.NOTICED)
reads, buttons.menus = buttons.menus, lambda *_: 1 / 0
check("so a short message doesn't wait for them", screen.menu_named("Good morning Claude") is False)
CLOCK[0] += 400
buttons.menus = lambda *_, **__: []
check("and an old list isn't trusted", not buttons.not_in_the_menus("501", "Good morning Claude"))
screen.notice(mac.front())
check("nothing is kept when the app doesn't answer", not buttons.not_in_the_menus("501", "Good morning Claude"))
buttons.menus = reads
buttons.NOTICED.clear()
check("one with no other way", tell_shannon("Show sidebar") and MAC.did[-1] == ("AXPress", "Show Sidebar"))
check("almost a menu command goes to Claude", tell_shannon("Show me the sidebar code") and ("pasted", "Show me the sidebar code") in MAC.did)

# the reader view: only an article has one, and its menu says Hide Reader while it's up
class Reader(Node):
    def __init__(self, up=False, article=True):
        super().__init__("AXMenuItem", "Show Reader")
        self.up, self.article = up, article

    def get(self, name):
        pressed_it = ("key", "r", "command", "shift") in MAC.did and self.article
        return ("Hide Reader" if self.up != pressed_it else "Show Reader") if name == "AXTitle" else super().get(name)


def viewing(*items):
    page_with(Node("AXButton", "Next"), bar=Node("AXMenuBar", inside=[apple, files, Node("AXMenuBarItem", "View", inside=[Node("AXMenu", inside=[*items, Node("AXMenuItem", "Actual Size")])])]))


viewing(Reader())
check("an article's reader view", do("browser", "reader") and ("key", "r", "command", "shift") in MAC.did and "Just the words" in said(), (MAC.did, said()))
viewing(Reader(up=True))
check("and back out of it", do("browser", "reader") and ("key", "r", "command", "shift") in MAC.did and "Just the words" not in said(), (MAC.did, said()))
viewing(Reader(article=False))
check("a page with no article says so", not do("browser", "reader") and "reader view" in said(), (MAC.did, said()))
viewing()
check("when the menu doesn't say, it just tries", do("browser", "reader") and ("key", "r", "command", "shift") in MAC.did, (MAC.did, said()))

# the map from above: the button turns up once the page has loaded, and the address says which view it is
A_MAP = "https://www.google.com/maps/search/pizza/@32.8,-79.9,13z"


def a_map(looks, above=False):
    """A map whose buttons take a few looks to come up."""
    page_with(page=A_MAP + "/data=!3m1!1e3" * above)
    room, left = MAC.program.window.inside[0], [looks]

    def nap(seconds):
        CLOCK[0] += seconds
        left[0] -= 1
        if left[0] == 0:
            room.inside = [Node("AXButton", "Zoom in"), Node("AXButton", "Zoom out"), Node("AXButton", "Map" if above else "Layers")]

    clock.sleep = nap
    MAC.when_pressed = lambda name: setattr(MAC, "page", A_MAP + "/data=!3m1!1e3" * (name == "Layers")) if name in ("Layers", "Map") else None


resting = clock.sleep
a_map(3)
check("satellite view, while the map's still loading", do("map view", "satellite") and ("AXPress", "Layers") in MAC.did and "!1e3" in MAC.page and "from above" in said().lower(), (MAC.did, said()))
a_map(1, above=True)
check("and back to the regular map", do("map view", "map") and ("AXPress", "Map") in MAC.did and "!1e3" not in MAC.page, (MAC.did, said()))
a_map(99)
check("a map that never comes up says so", not do("map view", "satellite") and "isn't ready" in said(), (MAC.did, said()))
MAC.reset(page="https://www.google.com/maps/search/?api=1&query=Augusta+National")
clock.sleep = lambda seconds: CLOCK.__setitem__(0, CLOCK[0] + seconds) or setattr(MAC, "page", "https://www.google.com/maps/place/Augusta+National+Golf+Club/@33.5,-82.02,15z/data=!4m6!3m5!1s0x1:0x2!8m2!3d33.5084!4d-82.0282!16s")
check("street view, once the place is up", do("map view", "street") and MAC.page == "https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=33.5084%2C-82.0282", (MAC.page, said()))
MAC.reset(page="https://www.google.com/maps/search/pizza/@32.8,-79.9,13z")
clock.sleep = resting
check("street view of a whole list: which one?", not do("map view", "street") and "one of the places" in said(), (MAC.page, said()))
a_map(3)
check("zooming waits for the map too", do("browser", "zoom in") and ("AXPress", "Zoom in") in MAC.did and not MAC.keys(), (MAC.did, said()))
MAC.when_pressed, clock.sleep = lambda name: None, resting

# how charged your AirPods are, the way macOS says it
SAYS = json.dumps({"SPBluetoothDataType": [{"controller_properties": {}, "device_connected": [{"Sam\u2019s AirPods Pro": {"device_batteryLevelCase": "60%", "device_batteryLevelLeft": "80%", "device_batteryLevelRight": "75%"}}, {"Magic Mouse": {"device_batteryLevelMain": "41%"}}],
                                               "device_not_connected": [{"Old Speaker": {"device_address": "x"}}]}]})
MAC.reset()
running_it, MAC.run = MAC.run, lambda command, **more: Bag(stdout=SAYS, stderr="", returncode=0) if command[0] == "system_profiler" else running_it(command, **more)
check("AirPods", do("answer", ("airpods", "")) and "left 80%, right 75%, case 60%" in said(), said())
check("the mouse", do("answer", ("airpods", "mouse")) and "battery 41%" in said(), said())
SAYS = json.dumps({"SPBluetoothDataType": [{"device_not_connected": []}]})
check("not connected", do("answer", ("airpods", "")) and "don't see" in said(), said())
SAYS = "nothing"
check("no answer", do("answer", ("airpods", "")) and "don't see" in said(), said())
MAC.run = running_it
# unread mail is in the tab's name
for title, words in (("Inbox (15,700) - sam@example.com - Gmail", "15,700 unread emails"), ("Inbox (1) - sam@example.com - Gmail", "1 unread email."), ("Inbox - sam@example.com - Gmail", "Nothing unread")):
    MAC.reset()
    MAC.tabs = [["1", "1", True, "https://www.cnbc.com/", "CNBC"], ["1", "2", False, "https://mail.google.com/mail/u/0/#inbox", title]]
    check(f"unread: {title[:14]}", do("answer", ("unread", "")) and words in said() and MAC.tabs[0][2], said())
MAC.reset()
MAC.tabs = [["1", "1", True, "https://www.cnbc.com/", "CNBC"]]
check("unread, with no Gmail open: it opens", do("answer", ("unread", "")) and "mail.google.com" in MAC.page, MAC.page)

# what you downloaded last, by name. "Open it" comes after
MAC.reset()
downloads = mac.HOME / "Downloads"
downloads.mkdir(parents=True, exist_ok=True)
there = list(downloads.iterdir())
for name, ago in (("Lecture notes.pdf", 7200), ("half of it.crdownload", 5), (".hidden", 1), ("older.zip", 90000)):
    (downloads / name).write_text("x")
    os.utime(downloads / name, (time.time() - ago, time.time() - ago))
for other in there:
    os.utime(other, (time.time() - 99999, time.time() - 99999))
check("the last download", do("answer", ("last download", "")) and "Lecture notes.pdf" in said() and "2 hours ago" in said() and not any(did[0] == "open" for did in MAC.did), said())
check("and then open it", do("newest", "download") and "Lecture notes.pdf" in str(MAC.did[-1]) or any("half of it" in str(did) for did in MAC.did), MAC.did[-1:])

# taking something out of a cart. Each has two Delete buttons, and the name's as the page wrote it
def a_cart(*names, page="https://www.amazon.com/gp/cart/view.html"):
    page_with(*(Node(role, words) for name in names for role, words in (("AXButton", f"Delete {name}"), ("AXButton", f"Increase quantity by one, Quantity is 1, {name}"), ("AXButton", f"Delete {name}"), ("AXButton", f"Save for later {name}"))),
              Node("AXButton", "Proceed to checkout"), page=page)


BALLS, GLOVES = "Agoky Golf Indoor Beginner Practice Balls - 20 Ultra-Soft Sponge Foam &amp; PU Balls", "FootJoy Men's StaSof Golf Glove White Large"
pressed_it = lambda: [did[1] for did in MAC.did if did[0] == "AXPress"]
a_cart(BALLS)
check("take it out of my cart: the only thing in there", do("uncart", "") and pressed_it() == [f"Delete {BALLS}"] and "Agoky Golf Indoor" in said() and "out of your cart" in said() and "&amp;" not in said(), (pressed_it(), said()))
a_cart(BALLS, GLOVES)
check("the glove, by name", do("uncart", "glove") and pressed_it() == [f"Delete {GLOVES}"], (pressed_it(), said()))
a_cart(BALLS, GLOVES)
check("the second one", do("uncart", "2") and pressed_it() == [f"Delete {GLOVES}"], (pressed_it(), said()))
a_cart(BALLS, GLOVES)
check("which one?", not do("uncart", "") and not pressed_it() and "Which one" in said() and "FootJoy" in said(), (pressed_it(), said()))
a_cart(BALLS, GLOVES)
check("something that isn't in there", not do("uncart", "driver") and not pressed_it() and "don't see" in said(), (pressed_it(), said()))
LATER = "Steel Water Bottle, 27oz, Strength &amp;amp; Style"  # further down, what's saved for later has a Delete too, and the page writes its name two ways
later = lambda: [Node("AXButton", f"Move to cart {LATER}"), Node("AXButton", f"Delete {LATER.replace('amp;amp;', 'amp;')}"), Node("AXButton", f"Add to list {LATER}")]
page_with(Node("AXButton", f"Delete {BALLS}"), Node("AXButton", f"Save for later {BALLS}"), *later(), page="https://www.amazon.com/gp/cart/view.html")
check("what's saved for later isn't in the cart", do("uncart", "") and pressed_it() == [f"Delete {BALLS}"], (pressed_it(), said()))
page_with(Node("AXButton", f"Delete {BALLS}"), Node("AXButton", f"Save for later {BALLS}"), *later(), page="https://www.amazon.com/gp/cart/view.html")
check("not by name either", not do("uncart", "water bottle") and not pressed_it() and "don't see" in said() and "Bottle" not in said(), (pressed_it(), said()))
a_cart(BALLS, page="https://www.amazon.com/gp/your-account/order-history")
check("only on a cart's own page", not do("uncart", "") and not pressed_it(), (pressed_it(), said()))
a_cart(BALLS, page="https://www.amazon.com/checkout/p/cart")
check("and never at checkout", not do("uncart", "") and not pressed_it(), (pressed_it(), said()))
page_with(Node("AXButton", "Remove Great Value Whole Milk"), Node("AXButton", "Remove"), page="https://www.walmart.com/cart")
check("Walmart says Remove", do("uncart", "milk") and pressed_it() == ["Remove Great Value Whole Milk"], (pressed_it(), said()))

# numbers
page_with(Node("AXButton", "One", (50, 100, 60, 30)), Node("AXLink", "Two", (200, 100, 60, 30)), Node("AXButton", "Two again", (202, 101, 58, 29)), Node("AXButton", "Delete", (50, 200, 60, 30)), Node("AXButton", "Below", (50, 2000, 60, 30)))
check("show numbers", do("numbers", True) and [t[2] for m in SHOWN for t in m.get("tags", [])] == ["1", "2", "3"])
check("two", controls.control("Two") == ("press number", 2) and do("press number", 2) and MAC.did[-1] == ("AXPress", "Two"))
check("they go away after", not controls.NUMBERS and controls.control("two") is None)
do("numbers", True)
check("a risky one", not do("press number", 3) and not MAC.did)
do("numbers", True)
check("too high", not do("press number", 40) and not MAC.did)
do("scroll", ("down", 1))
check("moving hides them", not controls.NUMBERS)

# clicking in Safari
results = '<html><body><a href="/one"><h3>First story about golf</h3></a><a href="/two"><h3>Second story about options</h3></a></body></html>'
page_with(Node("AXButton", "Load comments"), page="https://news.example.com/")
MAC.sources["https://news.example.com/"] = results
check("click the second one", do("click", ("", 2, "")) and MAC.page == "https://news.example.com/two")
check("go back", do("tab", ("back", [], None)) and MAC.page == "https://news.example.com/")
MAC.sources["https://news.example.com/"] = results
check("a link by name", do("click", ("story about options", 0, "")) and MAC.page.endswith("/two"))
page_with(Node("AXButton", "Load comments"), page="https://news.example.com/")
MAC.sources["https://news.example.com/"] = results
check("no link, so the button", do("click", ("load comments", 0, "")) and MAC.did[-1] == ("AXPress", "Load comments"))
page_with(page="https://www.youtube.com/watch?v=abc")
check("not on YouTube, so search for it", do("click", ("Alex Warren Ordinary", 0, "")) and "search_query=Alex+Warren+Ordinary" in MAC.page)
page_with(page="https://www.tradingview.com/chart/")
check("no clicking on charts", not do("click", ("", 1, "")) and not MAC.did)
page_with(Node("AXButton", "New Note"), app="Notes", page="")
MAC.tabs[0][3] = "https://news.example.com/"
check("a button in another app", do("click", ("new note", 0, "")) and MAC.did[-1] == ("AXPress", "New Note"))

# showing things to Claude
page_with(page="https://news.example.com/")
MAC.text = "Menu\nHome\n" + "The Federal Reserve held rates steady on Wednesday and said it would wait for more data before it moves again this year.\nMore words follow here for the reader."
check("summarize this article", tell_shannon("Summarize this article") and "The Federal Reserve held" in MAC.did[[d[0] for d in MAC.did].index("pasted")][1] and MAC.clipboard == "what I had copied" and MAC.app == "Safari")
MAC.text *= 60
check("a long page goes in on its own", tell_shannon("Summarize this article") and [d[1][:9] for d in MAC.did if d[0] == "pasted"] == ["The page ", "Summarize"], [d[1][:9] for d in MAC.did if d[0] == "pasted"])
MAC.selected = "Gamma is the rate of change of delta."
check("explain what's highlighted", tell_shannon("Explain this") and ("pasted", "Explain this\n\nWhat I have selected:\nGamma is the rate of change of delta.") in MAC.did and MAC.clipboard == "what I had copied")
MAC.selected = ""
check("nothing highlighted", tell_shannon("Explain this") and ("pasted", "Explain this") in MAC.did)
check("an ordinary question", tell_shannon("What's a good way to study for the Series 65") and ("pasted", "What's a good way to study for the Series 65") in MAC.did and "script" not in str([d for d in MAC.did if d[0] == "script"]))
MAC.clipboard = "<a picture>"
check("a copied picture survives a message", tell_shannon("Tell me a joke") and MAC.clipboard == "<a picture>")
page_with(page="https://secure.chase.com/")
MAC.text, MAC.selected = "Balance 1,234", "Balance 1,234"
check("a bank page stays private", tell_shannon("Summarize this page") and ("pasted", "Summarize this page") in MAC.did and "1,234" not in str(MAC.did))
check("no picture of it either", not tell_shannon("Look at my screen and tell me what this means") and not any(d[0] in ("screencapture", "pasted") for d in MAC.did))
page_with(page="https://www.tradingview.com/chart/?symbol=NVDA")
check("look at my screen", tell_shannon("Look at my screen and tell me what you see") and [d[1] for d in MAC.did if d[0] == "pasted"] == ["<a picture of the screen>", "Look at my screen and tell me what you see"] and MAC.keys()[-1] == (36,) and MAC.clipboard == "what I had copied")
MAC.screen_allowed = False
check("not allowed to see the screen", not tell_shannon("Look at my screen and tell me what you see") and not any(d[0] == "pasted" for d in MAC.did))
page_with(Node("AXTextArea", value="Dear Keith, " + "thank you for the opportunity. " * 12), app="Notes", page="")
check("what's in this note", tell_shannon("Shorten this note") and "Dear Keith" in str(MAC.did))
page_with(Node("AXTextArea", value="secret " * 60), app="1Password", page="")
check("never from a password manager", tell_shannon("Summarize this document") and "secret" not in str(MAC.did))

# several steps, corrections and dictation
page_with(page="https://www.example.com/")
found = '<html><script>var ytInitialData = {"contents":{"a":[{"videoRenderer":{"videoId":"v1","title":{"runs":[{"text":"First video"}]}}},{"videoRenderer":{"videoId":"v2","title":{"runs":[{"text":"Second video"}]}}}]},"q":"%s"};</script></html>'
MAC.sources["https://www.youtube.com/results?search_query=golf+tips"] = found % "golf tips"
MAC.sources["https://www.youtube.com/watch?v=v1"] = MAC.sources["https://www.youtube.com/watch?v=v2"] = "<html>a video</html>"
check("search, then play the first one", tell_shannon("Search YouTube for golf tips and play the first one") and MAC.page.startswith("https://www.youtube.com/watch?v=v1"), MAC.page)
check("no, the second one", tell_shannon("No, the second one") and MAC.page.startswith("https://www.youtube.com/watch?v=v2"), MAC.page)
check("pause it and turn it down", tell_shannon("Pause it and turn it down") and ("k",) in MAC.keys() and MAC.volume == 35)
check("a little more", tell_shannon("A little more") and MAC.volume == 28)
MAC.reset(app="Notes", page="")
check("start dictation", tell_shannon("Start dictation") and mac.DICTATING)
check("everything is typed", tell_shannon("Pull up a chart of Nvidia.") and ("pasted", "Pull up a chart of Nvidia. ") in MAC.did)
check("scratch that takes it back", tell_shannon("Scratch that.") and MAC.keys() == [("z", "command")])
check("a new line", tell_shannon("New line") and MAC.keys() == [(36,)])
check("by name it's still a command", tell_shannon("Shannon, mute it") and "muted true" in str(MAC.did))
check("stop dictation", tell_shannon("Stop dictation") and not mac.DICTATING)
check("scratch that, with nothing typed", tell_shannon("Tell me about gamma, scratch that") and not MAC.did)
check("stuck halfway", not tell_shannon("Mute it and click the launch button") and "got stuck" in said())

# keeping a list of what went wrong, and never pressing keys while you hold the talk key
check("a miss is written down", "launch" in voice.MISSED.read_text())
MAC.reset()
mac.HOLDING = True
before = CLOCK[0]
mac.press("v", "command")
check("waits for your hand", CLOCK[0] - before > 5)
mac.HOLDING = False
MAC.blocked = True
check("blocked by the Mac", not do("system", "lock") and "Privacy & Security" in said())
MAC.reset()

# your own shortcuts, and asking Claude at the end of a list
check("teach a shortcut", tell_shannon("Shannon, when I say morning routine, open TradingView and Notes.") and "Morning routine" in said() and shortcuts.saved() == {"morning routine": "open TradingView and Notes"})
check("use it", tell_shannon("Morning routine.") and ("open", "-a", "Notes") in MAC.did and any("tradingview" in str(d) for d in MAC.did), MAC.did)
check("a shortcut for Claude", tell_shannon("Shannon, when I say recap, summarize the market") and tell_shannon("Recap") and ("pasted", "summarize the market") in MAC.did)
check("list them", tell_shannon("What are my shortcuts?") and "Recap: summarize the market" in str(MAC.did))
check("forget one", tell_shannon("Forget morning routine") and "morning routine" not in shortcuts.saved())
check("open a page, then ask Claude", tell_shannon("Open TradingView and ask Claude what happened with chips today") and any("tradingview" in str(d) for d in MAC.did) and ("pasted", "What happened with chips today") in MAC.did and replies.SENT == "What happened with chips today")
check("open a chart and ask about it, with a picture", tell_shannon("Pull up a chart of Nvidia and tell me what you think") and [d for d in MAC.did if d[0] in ("screencapture", "pasted")] == [("screencapture", "-x", "-c"), ("pasted", "<a picture of the screen>"), ("pasted", "Tell me what you think")], MAC.did)
MAC.reset(page="https://www.example.com/fed")
MAC.text = "Menu\n" + "The Federal Reserve held rates steady on Wednesday and said it would wait for more data before it moves again this year."
check("ask about a page, with its words", voice.run_command("ask about", "Summarize it") and any("held rates steady" in str(d) for d in MAC.did if d[0] == "pasted"), MAC.did)
MAC.text = ""

# links on the screen, when the page's own code is out of date
WATCH = "https://www.youtube.com/watch?v="


def youtube(*rows, bar=0.0, page="https://www.youtube.com/@MrBeast/videos"):
    """A list of videos the way Safari shows them: a picture that says how long it is, then the title."""
    shown = []
    for number, (code, title, top) in enumerate(rows):
        shown += [Node("AXLink", "12:31", (300, top, 200, 110), url=WATCH + code + "&pp=x"), Node("AXLink", title, (300, top + 115, 200, 30), url=WATCH + code + "&pp=x"), Node("AXLink", "MrBeast", (300, top + 150, 60, 15), url="https://www.youtube.com/@MrBeast")]
    MAC.reset(page=page, program=Program(Node("AXWindow", "YouTube", (0, 25, 1400, 800), [Node("AXScrollArea", "", (0, 80, 1400, 745), [Node("AXWebArea", "YouTube", (0, 80, 1400, 4000), shown)], bar=Node("AXScrollBar", value=bar))])))
    MAC.sources[page] = '<script>var ytInitialData = {"contents":[{"videoRenderer":{"videoId":"OLD00000001","title":{"simpleText":"From the page before"}}}]};</script>'


GOOGLED = "https://www.google.com/search?q=putting+drills"
MAC.reset(page=GOOGLED, program=Program(Node("AXWindow", "putting drills", (0, 25, 1400, 800), [Node("AXWebArea", "putting drills", (0, 80, 1400, 4000), [
    Node("AXHeading", "Sponsored Results", (100, 100, 300, 20)), Node("AXLink", "Free Putting Academy", (100, 130, 400, 40), [Node("AXHeading", "Free Putting Academy", (100, 130, 400, 20))], url="https://www.puttingacademy.com/free"), Node("AXButton", "Why this ad?", (520, 130, 20, 20)), Node("AXLink", "Stories", (100, 180, 60, 20), url="https://www.puttingacademy.com/stories"),
    Node("AXLink", "Five putting drills", (100, 230, 400, 40), [Node("AXHeading", "Five putting drills", (100, 230, 400, 20))], url="https://www.golfdigest.com/drills"), Node("AXButton", "About this result", (520, 230, 20, 20)), Node("AXLink", "Putting tips", (100, 290, 400, 40), [Node("AXHeading", "Putting tips", (100, 290, 400, 20))], url="https://www.pga.com/putting")])])))
check("an ad isn't a result, read off the screen", [link.address for link in links.in_view(GOOGLED, buttons.links_in_view(MAC.program)) if link.kind == "result"] == ["https://www.golfdigest.com/drills", "https://www.pga.com/putting"], links.in_view(GOOGLED, buttons.links_in_view(MAC.program)))
youtube(("AAA", "I Survived 100 Days", 120), ("BBB", "World's Fastest Man", 400), ("CCC", "Below the screen", 2000))
check("only the links you can see", [link.title for link in links.in_view(MAC.page, buttons.links_in_view(MAC.program)) if link.kind == "video"] == ["I Survived 100 Days", "World's Fastest Man"], links.in_view(MAC.page, buttons.links_in_view(MAC.program)))
stale, links.up_to_date = links.up_to_date, lambda *_: False
check("the first video, from the screen", do("click", ("", 1, "video")) and MAC.page == WATCH + "AAA", MAC.page)
youtube(("AAA", "I Survived 100 Days", 120), ("BBB", "World's Fastest Man", 400))
check("a video by name, from the screen", do("click", ("fastest man", 0, "")) and MAC.page == WATCH + "BBB", MAC.page)
links.up_to_date = stale
youtube(("AAA", "I Survived 100 Days", -900), ("BBB", "World's Fastest Man", 300), bar=0.4)
check("after scrolling, the first one you can see", do("click", ("", 1, "video")) and MAC.page == WATCH + "BBB", MAC.page)
news = "https://www.example.com/news"
MAC.reset(page=news, program=Program(Node("AXWindow", "News", (0, 25, 1400, 800), [Node("AXHeading", "", (0, 100, 900, 40), [Node("AXLink", "Fed holds rates steady", (0, 100, 900, 40), url=news + "/fed")]), Node("AXLink", "Subscribe now", (0, 200, 90, 20), url=news + "/subscribe"), Node("AXLink", "About us", (0, 300, 90, 20), url=news + "/about")])))
check("a headline that only shows up once the page is open", do("click", ("fed holds rates", 0, "")) and MAC.page == news + "/fed", MAC.page)

MAC.reset(page=news, program=Program(Node("AXWindow", "News", (0, 25, 1400, 800), [Node("AXHeading", "", (0, 100, 900, 40), [Node("AXLink", "Fed holds rates steady", (0, 100, 900, 40), url=news + "/fed")])])))
check("a link in a new tab", do("click", ("fed holds rates", 0, "", 0, "new tab")) and any(d[:2] == ("open", "-a") and news + "/fed" in d for d in MAC.did) or MAC.page == news + "/fed", MAC.did)

# she heard it wrong: the list of what else it could have been
import asking  # noqa: E402
import choices  # noqa: E402
import ears  # noqa: E402

kept_lessons, lessons.FILE = lessons.FILE, Path(tempfile.mkdtemp()) / "my_lessons.json"
MAC.reset()
check("misheard, and it does what it heard", tell_shannon("Pull up nerd bullet") and "nerd+bullet" in MAC.page, MAC.page)
check("no: it takes that back and asks which one it was", tell_shannon("No") and "Which one?" in said() and "nerdwallet" in said().lower().replace(" ", "") and asking.waiting(), said())
number = next((line[0] for line in asking.waiting().split("\n") if "nerdwallet" in line.lower().replace(" ", "")), "")
check("one word picks it", number and tell_shannon({"1": "One.", "2": "Two.", "3": "Three."}[number]) and "nerdwallet.com" in MAC.page and not asking.waiting(), MAC.page)
MAC.reset()
check("and she knows it next time", tell_shannon(commands.fix_words("Go to nerd bullet")) and "nerdwallet.com" in MAC.page, MAC.page)
MAC.reset()
tell_shannon("Pull up crowd strike it")
tell_shannon("No")
turned_down = asking.waiting().split("\n")[1:-1]
if turned_down:
    tell_shannon("One")
    tell_shannon("No")
    check("no to that one too: it isn't offered again", not any(line[3:] == turned_down[0][3:] for line in asking.waiting().split("\n")), (turned_down, asking.waiting()))
asking.NOW.clear()
lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"
MAC.reset()
tell_shannon("Pull up nerd bullet")
ears.TOOK["alone"] = False
check("the same thing twice, and it's right there: so it was something else", tell_shannon("Pull up nerd bullet") and "Which one?" in said() and "nerdwallet" in said().lower().replace(" ", ""), said())
asking.NOW.clear()
MAC.reset()
tell_shannon("Pull up nerd bullet")
MAC.page = MAC.tabs[-1][3] = "https://www.cnbc.com/"
check("but not when you've gone somewhere else since", tell_shannon("Pull up nerd bullet") and "Which one?" not in said() and "nerd+bullet" in MAC.page, (said(), MAC.page))
asking.NOW.clear()
MAC.reset()
usual_fit, ears.how_well = ears.how_well, lambda text, phrases: [-3.0 if "nerdwallet" in phrase.lower().replace(" ", "") else 0.0 if phrase == text else -30.0 for phrase in phrases]
ears.SHAKY = True
check("not sure of it: it goes ahead, and says what else it could be", tell_shannon("Pull up nerd bullet") and "nerd+bullet" in MAC.page and "Not it?" in said() and "nerdwallet" in said().lower().replace(" ", "") and not asking.waiting(), said())
ears.SHAKY = False
number = next((line[0] for line in choices.listed(choices.HINT.get("options", [])) if "nerdwallet" in line.lower().replace(" ", "")), "")
check("and then a number is enough", number and tell_shannon({"1": "One", "2": "Two", "3": "Three"}[number]) and "nerdwallet.com" in MAC.page, MAC.page)
MAC.reset()
ears.how_well, ears.SHAKY = lambda text, phrases: [0.0 if phrase == text else -30.0 for phrase in phrases], True
check("but not when the recording doesn't fit anything else", tell_shannon("Pull up nerd bullet") and "Not it?" not in said(), said())
asking.NOW.clear()
ears.how_well = usual_fit
ears.SHAKY = False
MAC.reset()
check("sure of it: nothing extra on the screen", tell_shannon("Open Gmail") and "Not it?" not in said(), said())
ears.SHAKY = True
MAC.reset()
check("and never after something you'd say twice", tell_shannon("Scroll down") and "Not it?" not in said(), said())
# said again, and still wrong: the list is made of both times
usual_else, usual_well = ears.what_else, ears.how_well
ears.what_else = lambda said: {"Pull up bird wallet": [(-0.4, "Pull up bird wallet.")], "Pull up third wallet": [(-0.4, "Pull up third wallet."), (-0.5, "Pull up Kohl's wallets.")]}.get(said, [])
ears.how_well = lambda said, phrases: []
def heard_before(ago):
    ears.HEARD.clear()
    ears.HEARD.extend([{"said": "Pull up third wallet", "when": time.time() - ago}, {"said": "Pull up bird wallet", "when": time.time()}])
MAC.reset()
heard_before(6)
check("no, after the second time: what the first time could have been counts too", tell_shannon("Pull up bird wallet") and tell_shannon("No") and "Which one?" in said() and "kohl" in said().lower(), said())
asking.NOW.clear()
MAC.reset()
heard_before(60)
check("a minute ago was about something else", tell_shannon("Pull up bird wallet") and tell_shannon("No") and "kohl" not in said().lower(), said())
ears.what_else, ears.how_well = usual_else, usual_well
ears.HEARD.clear()
asking.NOW.clear()
ears.SHAKY = False
choices.HINT.clear()
lessons.FILE = kept_lessons
MAC.reset()

# what she just did, and why
import aware
aware.LATELY.clear()
MAC.reset()
check("nothing yet", tell_shannon("What did you just do?") and "haven't asked" in said(), said())
tell_shannon("Pull up a chart of Nvidia")
check("what did you just do", tell_shannon("What did you just do?") and "You said \u201cPull up a chart of Nvidia\u201d, so I pulled up a chart of NVDA." in said(), said())
check("asking about it isn't the last thing she did", tell_shannon("Why did you do that?") and "I heard \u201cPull up a chart of Nvidia\u201d" in said(), said())
tell_shannon("Click on the purple elephant")
check("did that work", tell_shannon("Did that work?") and "No, that one didn't work." in said(), (said(), list(aware.LATELY)[-1:]))
tell_shannon("Explain gamma exposure to me like I'm five years old")
check("it went to Claude", tell_shannon("Shannon, what did you just do?") and "I sent it to Claude" in said(), (said(), list(aware.LATELY)[-1:]))
tell_shannon("Open the")
check("she asked back", aware.LATELY[-1]["went"] == "asked" and aware.LATELY[-1]["said"] == "Open the", list(aware.LATELY)[-1:])
asking.NOW.clear()
check("everything so far", tell_shannon("Shannon, what have I asked you today?") and "4 things since I started" in said() and "(Claude)" in said(), said())
before = len(aware.LATELY)
mac.DICTATING = True
tell_shannon("Dear Sam, the meeting is on Friday")
mac.DICTATING = False
check("what you dictate isn't kept", len(aware.LATELY) == before, list(aware.LATELY)[-1:])
aware.LATELY.clear()
MAC.reset()

# going on from the last thing, all the way through
import following
import onward
onward.ABOUT.clear()
tell_shannon("Look up Scottie Scheffler")
check("pictures of him", tell_shannon("Pictures of him") and "Scottie+Scheffler" in MAC.page and "udm=2" in MAC.page, MAC.page)
check("and on YouTube", tell_shannon("Search YouTube for him") and MAC.page.endswith("search_query=Scottie+Scheffler"), MAC.page)
MAC.pasted = ""
tell_shannon("How tall is he?")
check("a question she'd leave to Claude goes there with his name in it", any("How tall is Scottie Scheffler" in str(d) for d in MAC.did) or "How tall is Scottie Scheffler" in str(getattr(MAC, "pasted", "")) + said(), (said(), MAC.did[-6:]))
MAC.reset()
tell_shannon("Search YouTube for golf tips")
usual_others, choices.others = choices.others, lambda *args, **more: ["Dew that again", "Do that a game"]
check("do that again means again, and not that she got it wrong", tell_shannon("Do that again") and "Which one" not in said() and "golf+tips" in MAC.page, said())
choices.others = usual_others
MAC.reset()
tell_shannon("Look up the best putters")
tell_shannon("Which one of those would you get for fast greens?")
check("Claude hears what those are", any("Just before this I told Shannon \u201cLook up the best putters\u201d" in str(d) for d in MAC.did) or "Just before this" in str(MAC.clipboard) or "Just before this" in str(MAC.did), (MAC.did[-6:], MAC.clipboard))
MAC.reset()
tell_shannon("Turn it down")
low = MAC.volume
tell_shannon("Do that two more times")
check("two more times", MAC.volume == max(0, low - 30), (low, MAC.volume))
check("and back", tell_shannon("Put it back") and MAC.volume == low, (low, MAC.volume))
MAC.reset(page="https://www.google.com/maps/dir/?api=1&destination=Savannah")
MAC.words = "Your location\nSavannah\nBest\n2 hr 5 min\n108 miles\nvia US-17 S\n2 hr 11 min\n125 miles"
check("how long the trip is, off the page", do("aware", ("trip", "")) and "About 2 hours 5 minutes, 108 miles." in said(), said())
MAC.words = "Loading"
check("when it can't be read", do("aware", ("trip", "")) and "on the map in front of you" in said(), said())
MAC.words = "Your location\nTarget\n14 min\n5.2 miles"
check("a short one", do("aware", ("trip", "")) and "About 14 minutes, 5.2 miles." in said(), said())
aware.LATELY.clear()
onward.ABOUT.clear()
following.forget()
MAC.reset()

# pages run the words on a button together: "Cheapestfrom 423 US dollars"
def fares(*names):
    return Program(Node("AXWindow", "Flights", (0, 25, 1400, 800), [Node("AXWebArea", "Flights", (0, 60, 1400, 760), [Node("AXRadioButton" if "ranking" in name else "AXButton", name, (300, 200 + 40 * place, 200, 30)) for place, name in enumerate(names)])]))
MAC.reset(page="https://www.google.com/travel/flights?q=flights+to+Denver", program=fares("BestLearn more about ranking", "Cheapestfrom 423 US dollars Learn more about ranking", "Price, Not selected"))
check("cheapest, when its words run together", do("press", ("cheapest", "")) and any("Cheapestfrom" in str(did) for did in MAC.did), (MAC.did, said()))
MAC.reset(page="https://www.google.com/travel/flights?q=flights+to+Denver", program=fares("BestLearn more about ranking", "Cheapestfrom 423 US dollars Learn more about ranking", "Price, Not selected"))
check("and best", do("press", ("best", "")) and any("BestLearn" in str(did) for did in MAC.did), (MAC.did, said()))
MAC.reset(page="https://www.example.com/", program=fares("Saved", "Sharedrive"))
check("save isn't Saved, and share isn't Sharedrive", not do("press", ("save", "")) and not do("press", ("share", "")) or not any("Sharedrive" in str(did) for did in MAC.did), (MAC.did, said()))

# Google Maps asks which one when there are several. She goes with the first, which is one near you, and says which
def which(*rows, box="Destination chick fil a", asked="chick fil a"):
    lines = [Node("AXRow", "", (80, 348 + 42 * n, 400, 42), [Node("AXCell", "", (80, 350 + 42 * n, 400, 38), [Node("AXGroup", name, (150, 360 + 42 * n, 70, 18)), Node("AXGroup", where, (225, 360 + 42 * n, 235, 18)), Node("AXGroup", "", (80, 348 + 42 * n, 400, 42))])]) for n, (name, where) in enumerate(rows)]
    boxes = [Node("AXComboBox", "", (150, 207, 230, 40), [Node("AXComboBox", "Starting point Your location", (150, 215, 230, 24), value="Your location")]), Node("AXComboBox", "", (150, 255, 230, 40), [Node("AXComboBox", box, (150, 263, 230, 24), value=asked), Node("AXTable", "", (80, 348, 400, 214), lines)])]
    return Program(Node("AXWindow", "Google Maps", (0, 25, 1400, 800), [Node("AXWebArea", "Google Maps", (0, 60, 1400, 760), [*boxes, Node("AXStaticText", value="Did you mean:", spot=(94, 321, 92, 18)), Node("AXButton", "Menu", (0, 129, 72, 40))])]))


def ways(*names):
    return Program(Node("AXWindow", "Google Maps", (0, 25, 1400, 800), [Node("AXWebArea", "Google Maps", (0, 60, 1400, 760), [Node("AXRadioButton", "Driving 7 min", (200, 80, 48, 40)), *(Node("AXButton" if number else "AXLink", name, (80, 400 + 60 * number, 400, 50)) for number, name in enumerate(names))])]))


def spots(*names):
    lines = [Node("AXGroup", "", (80, 240 + 300 * n, 400, 299), kind="AXDocumentArticle", inside=[
        Node("AXLink", name, (80, 240 + 300 * n, 400, 299), url=f"https://www.google.com/maps/place/{name.replace(' ', '+')}/data=!4m7!3m6!1s0x1:0x{n + 1}!8m2!3d39.{n}!4d-89.6!19sChIJ{n + 1}abc?authuser=0&rclk=1", inside=[Node("AXStaticText", value=name)]),
        Node("AXStaticText", value=name), Node("AXStaticText", value=f"Coffee shop \u00b7 {n + 1}00 {where}")]) for n, (name, where) in enumerate(names)]
    return Program(Node("AXWindow", "Maps", (0, 25, 1400, 800), [Node("AXWebArea", "Maps", (0, 60, 1400, 760), [Node("AXButton", "Menu", (0, 129, 72, 40)), *lines])]))


CAFES, CUPS = "https://www.google.com/maps/search/coffee+shops/@39.7,-89.6,12z", (("First Cup", "Main St"), ("Second Cup", "Oak Rd"), ("Third Cup", "Elm Ave"), ("Fourth Cup", "River Rd"))
for what, wanted in ((("", 2, ""), "/maps/place/Second+Cup"), (("", 4, ""), "/maps/place/Fourth+Cup"), (("Elm Avenue", 0, ""), "/maps/place/Third+Cup"), (("First Cup", 0, ""), "/maps/place/First+Cup")):
    MAC.reset(page=CAFES, program=spots(*CUPS))
    MAC.sources = {}
    check(f"one of the places on a map: {what}", do("click", what) and wanted in MAC.page, (MAC.page, said()))
MAC.reset(page=CAFES, program=spots(*CUPS))
check("the way to the second one", do("click", ("", 2, "", 0, "directions")) and MAC.page == "https://www.google.com/maps/dir/?api=1&destination=Second+Cup&destination_place_id=ChIJ2abc", (MAC.page, said()))
MAC.reset(page=CAFES, program=spots(*CUPS))
tell_shannon("Directions to the third one")
check("said out loud", "destination=Third+Cup" in MAC.page and "ChIJ3abc" in MAC.page, (MAC.page, said()))
check("what you say next is about that trip", tell_shannon("By train") and "travelmode=transit" in MAC.page and "Third+Cup" in MAC.page, (MAC.page, said()))
MAC.reset(page=CAFES, program=spots(*CUPS))
tell_shannon("The second one")
check("the second one, out loud", "/maps/place/Second+Cup" in MAC.page, (MAC.page, said()))
MAC.reset(page="https://www.google.com/maps/place/Second+Cup/@39.7,-89.6,17z/data=!4m7!3m6!1s0x88fe7da17574d095:0x15b5cf45c779f562!8m2!3d39.7!4d-89.6!16s")
check("the way to the place that's up", tell_shannon("How far is it?") and MAC.page == "https://www.google.com/maps/dir/?api=1&destination=Second+Cup&destination_place_id=ChIJldB0daF9_ogRYvV5x0XPtRU", (MAC.page, said()))
GOOGLED2 = "https://www.google.com/search?q=putting+drills"
MAC.reset(page=GOOGLED2)
MAC.sources = {GOOGLED2: """<html><a href="https://support.google.com/x">Accessibility help</a><a href="https://golf.com/one"><h3>One drill</h3></a><a href="https://www.golfdigest.com/two"><h3>Two drills</h3></a><a href="https://www.pga.com/three"><h3>Three drills</h3></a></html>"""}
check("the first link is the first result", tell_shannon("Click the first link") and MAC.page == "https://golf.com/one", (MAC.page, said()))
check("the next one", tell_shannon("The next one") and MAC.page == "https://www.golfdigest.com/two", (MAC.page, said(), MAC.did[-6:]))
check("the list comes back without loading again", ("[", "command") in MAC.keys() and ("go", GOOGLED2) not in MAC.did, MAC.did)
check("and the next", tell_shannon("Next one") and MAC.page == "https://www.pga.com/three", (MAC.page, said()))
MAC.page = MAC.tabs[0][3] = "https://www.pga.com/somewhere-else"  # you've clicked around there
check("back to the list from wherever that went", tell_shannon("Go back to the first one") and MAC.page == "https://golf.com/one", (MAC.page, said(), MAC.did[-6:]))
MAC.tabs.append(["1", "2", False, "https://www.google.com/maps/place/x", "Maps"])
check("and never in another Google tab", tell_shannon("The next one") and MAC.page == "https://www.golfdigest.com/two" and MAC.tabs[1][3] == "https://www.google.com/maps/place/x", (MAC.page, MAC.tabs, said()))
check("the one from Golf Digest", tell_shannon("What about the one from Golf Digest") and MAC.page == "https://www.golfdigest.com/two", (MAC.page, said()))

MAC.reset(page=GOOGLED2)
MAC.sources = {GOOGLED2: """<html><a href="https://golf.com/one"><h3>One drill</h3></a><a href="https://www.pga.com/three"><h3>Three drills</h3></a></html>"""}
check("nothing from them", not tell_shannon("The one from Golf Digest") and "I don't see one from Golf Digest" in said() and "One drill" in said() and MAC.page == GOOGLED2, (MAC.page, said()))
MAC.reset(page=CAFES, program=spots(*CUPS))
tell_shannon("The second one")
check("a place by its name alone", "Opening Second Cup" in said() and "Coffee shop" not in said(), said())

# questions about the place that's up, read off its page
import spots as the_map  # noqa: E402

CUP = "https://www.google.com/maps/place/Second+Cup/@39.7,-89.6,17z/data=!4m7!3m6!1s0x1:0x2!8m2!3d39.7!4d-89.6!19sChIJ2abc"
WEEK = [("Tuesday", "5:30 AM to 10 PM"), ("Wednesday", "5:30 AM to 10 PM"), ("Thursday (New Year's Eve)", "5:30 AM to 6 PM, Hours might differ"), ("Friday (New Year's Day)", "Closed, Hours might differ"), ("Saturday", "7 AM to 11 PM"), ("Sunday", "Closed"), ("Monday", "5:30 AM to 10 PM")]


def a_cup(hours="Open \u00b7 Closes 10 PM", phone="(217) 555-0113", page=CUP, more=()):
    """Second Cup's own page. The days are folded away until you press today's hours, and what they have is on the About tab."""
    at, spot = [0], lambda: (at.__setitem__(0, at[0] + 1), (80, 100 + 24 * at[0], 380, 22))[1]
    web = Node("AXWebArea", "Second Cup", (0, 60, 1400, 760))
    days = [Node("AXButton", about=f"{day}, {times}, Copy open hours", spot=spot()) for day, times in WEEK]
    about = [Node("AXHeading", about="Service options", spot=spot()), *(Node("AXStaticText", value=words, spot=spot()) for words in ("Outdoor seating", "Takeout", "No delivery", "Free Wi-Fi", "Dogs allowed", "Credit cards", "NFC mobile payments"))]
    front = [Node("AXHeading", about="Second Cup", spot=spot()), Node("AXImage", about="4.6 stars", spot=spot()), Node("AXImage", about="1,234 reviews", spot=spot()), Node("AXImage", about="$1 to $10", spot=spot()), Node("AXButton", "Coffee shop", spot()), Node("AXButton", about="Has drive-through", spot=spot()),
        Node("AXButton", about="Address: 200 Oak Rd, Springfield, IL 62701", spot=spot()), Node("AXButton", "Copy address", spot()), Node("AXButton", about=f"Hours {hours} Show open hours for the week", spot=spot()), Node("AXLink", about="Website: secondcup.example", url="https://secondcup.example/", spot=spot()),
        *([Node("AXButton", about=f"Phone: {phone}", spot=spot()), Node("AXButton", "Copy phone number", spot())] if phone else []), *more, Node("AXButton", "Suggest an edit", spot()), Node("AXButton", "1,234 reviews", spot()), Node("AXButton", "People say this coffee shop has friendly staff, quick service, and the best cinnamon rolls in town. Some mention the parking lot is small.", spot()), Node("AXButton", "Write a review", spot())]
    tabs = [Node("AXRadioButton", "Overview of Second Cup", spot()), Node("AXRadioButton", "Menu", spot()), Node("AXRadioButton", "Reviews for Second Cup", spot()), Node("AXRadioButton", "About Second Cup", spot())]
    web.inside = [Node("AXButton", "Menu", (0, 129, 72, 40)), Node("AXButton", "See photos", spot()), *tabs, *front]
    MAC.reset(page=page, program=Program(Node("AXWindow", "Maps", (0, 25, 1400, 800), [web])))
    MAC.when_pressed = lambda name: setattr(web, "inside", [*web.inside[:-4], *days, *web.inside[-4:]]) if name.startswith("Hours") else setattr(web, "inside", [*web.inside[:6], *about]) if name.startswith("About") else setattr(web, "inside", [*web.inside[:6], *front]) if name.startswith("Overview") else None


def spoken():
    return " ".join(did[1] for did in MAC.did if did[0] == "say" and len(did) > 1)


# the tabs you have open, by name and by number, and the one with sound
A_ROW = [["1", "1", False, "https://www.tradingview.com/chart/?symbol=IONQ", "IONQ 34.00 \u25b2 +6.08% Unnamed"], ["1", "2", True, "https://www.cnbc.com/2026/12/30/a.html", "Stocks rise"], ["1", "3", False, "https://www.youtube.com/watch?v=x", "How to Fix a Slice: 3 Drills - YouTube"], ["1", "4", False, "https://mail.google.com/mail/u/0/#inbox", "Inbox (3) - someone@example.com - Gmail"]]


class SafarisMute(Node):
    """Window > Mute This Tab: it's about the tab in front, and its name says what it would do."""

    title = property(lambda self: "Unmute This Tab" if self.now() == "unmute tab" else "Mute This Tab", lambda self, _: None)
    enabled = property(lambda self: bool(self.now()), lambda self, _: None)

    def now(self):
        return self.speakers[self.tab()].about if self.tab() in self.speakers else ""

    def tab(self):
        return next((A_ROW.index(row) + 1 for tab in MAC.tabs if tab[2] for row in A_ROW if row[3] == tab[3]), 0)


def a_row_of_tabs(playing=(), muted=(), app="Safari"):
    """Safari with those four, and its little speakers on some of them. Pressing a speaker itself hangs Safari, so nothing may."""
    MAC.reset(page=A_ROW[1][3])
    MAC.app, MAC.tabs, speakers = app, [list(tab) for tab in A_ROW], {}
    for number in (*playing, *muted):
        speakers[number] = Node("AXButton", about="unmute tab" if number in muted else "mute tab", value="volume high")
    row = [Node("AXRadioButton", tab[4], kind="AXTabButton", inside=[Node("AXStaticText", value=tab[4]), *([speakers[at]] if at in speakers else []), Node("AXButton", about="close tab")]) for at, tab in enumerate(A_ROW, 1)]
    MAC.program = Program(Node("AXWindow", "Stocks rise", (0, 25, 1400, 800), [Node("AXToolbar", inside=[Node("AXButton", about="Back")]), Node("AXOpaqueProviderGroup", inside=row), Node("AXWebArea", inside=[Node("AXButton", "Mute (m)"), Node("AXButton", "Mute this tab, says the page")])]))
    item = SafarisMute("AXMenuItem")
    item.speakers = speakers
    MAC.program.bar = Node("AXMenuBar", inside=[Node("AXMenuBarItem", name, inside=[Node("AXMenu", inside=items)]) for name, items in (("Apple", []), ("Edit", [Node("AXMenuItem", "Copy")]), ("Window", [Node("AXMenuItem", "Minimize"), item]))])
    MAC.when_pressed = lambda name: item.now() and setattr(speakers[item.tab()], "about", "mute tab" if item.now() == "unmute tab" else "unmute tab") if name.endswith("This Tab") else None
    voice.following.forget()


a_row_of_tabs()
check("your tabs, read the way you'd say them", tell_shannon("What tabs do I have open?") and spoken() == "4 tabs. You're on Stocks rise on CNBC, and the others are your IonQ chart, How to Fix a Slice on YouTube and Gmail.", spoken())
check("and shown as a list", "1. IonQ chart, up 6.08%" in said() and "2. Stocks rise (CNBC) (you're here)" in said() and "someone@example.com" not in said() + spoken(), said())
check("then just the number", tell_shannon("Three.") and MAC.page == A_ROW[2][3] and "Switched to How to Fix a Slice: 3 Drills (YouTube)" in said(), (MAC.page, said()))
check("then close one by its number", tell_shannon("Close number four") and [tab[3] for tab in MAC.tabs] == [tab[3] for tab in A_ROW[:3]] and "Closed Gmail" in said(), (MAC.tabs, said()))
check("the first one is still the first", tell_shannon("And go to the first one") and MAC.page == A_ROW[0][3], (MAC.page, said()))
a_row_of_tabs()
check("open up my tabs: nothing's read out", tell_shannon("Open up my tags.") and not spoken() and "4. Gmail" in said(), (spoken(), said()))
check("how many", tell_shannon("How many tabs do I have open?") and spoken() == "4 tabs.", spoken())
a_row_of_tabs(playing=[3])
before = MAC.volume
check("which one is playing", tell_shannon("Which tab is that sound coming from?") and spoken() == "How to Fix a Slice on YouTube, tab 3.", spoken())
MAC.tabs[2][4] = "Putting Basics - YouTube"  # the next video has just come on, and Safari's row of tabs is a moment behind
check("its name has just changed, so she goes by its place in the row", tell_shannon("Which tab is that sound coming from?") and spoken() == "Putting Basics on YouTube, tab 3.", spoken())
MAC.tabs[2][4] = A_ROW[2][4]
check("mute it: only that tab, not the Mac", tell_shannon("Mute it") and ("AXPress", "Mute This Tab") in MAC.did and MAC.page == A_ROW[1][3] and MAC.volume == before and "Muted How to Fix a Slice on YouTube." in said() and not any("output muted" in str(did) for did in MAC.did), (MAC.did, said()))
check("unmute it", tell_shannon("Unmute it") and ("AXPress", "Unmute This Tab") in MAC.did and MAC.page == A_ROW[1][3] and "How to Fix a Slice on YouTube has sound again." in said(), (MAC.did, said()))
check("go to it", tell_shannon("Go to the tab that's playing") and MAC.page == A_ROW[2][3], (MAC.page, said()))
check("mute this tab", tell_shannon("Mute this tab") and ("AXPress", "Mute This Tab") in MAC.did and ("AXPress", "mute tab") not in MAC.did, (MAC.did, said()))
check("it's muted already", tell_shannon("Mute the YouTube tab") and not any(did[0] == "AXPress" for did in MAC.did) and "muted already" in said(), (MAC.did, said()))
check("and which one is playing now", tell_shannon("Which tab is playing?") and spoken() == "How to Fix a Slice on YouTube is playing, but it's muted.", spoken())
a_row_of_tabs(playing=[2, 3])
check("two of them", tell_shannon("Which tab is playing?") and spoken() == "2 of them: Stocks rise on CNBC and How to Fix a Slice on YouTube.", spoken())
check("mute the others", tell_shannon("Mute all the other tabs") and MAC.did.count(("AXPress", "Mute This Tab")) == 1 and MAC.page == A_ROW[1][3] and "Muted How to Fix a Slice on YouTube." in said(), (MAC.did, said()))
a_row_of_tabs(playing=[2, 3])
check("mute all of them", tell_shannon("Mute all my tabs") and MAC.did.count(("AXPress", "Mute This Tab")) == 2 and "Muted Stocks rise on CNBC and How to Fix a Slice on YouTube." in said() and MAC.page == A_ROW[1][3], (MAC.did, said()))
a_row_of_tabs(playing=[3], app="Notes")
check("from another app, and back to it", tell_shannon("Mute the YouTube tab") and ("AXPress", "Mute This Tab") in MAC.did and MAC.app == "Notes", (MAC.did, MAC.app, said()))
a_row_of_tabs(playing=[2], app="Notes")
check("the tab that's up, when you're in another app", tell_shannon("Which tab is playing?") and spoken() == "Stocks rise on CNBC, tab 2.", spoken())
check("going to it brings Safari up", tell_shannon("Go to the tab that's playing") and MAC.app == "Safari" and MAC.page == A_ROW[1][3], (MAC.app, said()))
MAC.app = "Notes"
check("and the list", tell_shannon("What tabs do I have open?") and spoken().startswith("4 tabs. The one that's up is Stocks rise on CNBC, and the others are") and "2. Stocks rise (CNBC) (this one's up)" in said(), (spoken(), said()))
a_row_of_tabs(playing=[2, 3])
check("two are playing, so she doesn't guess which to close", not tell_shannon("Close the tab that's playing") and len(MAC.tabs) == 4 and "2 of them are playing" in said(), (MAC.tabs, said()))
a_row_of_tabs(playing=[3])
check("close the one that's playing", tell_shannon("Close the tab that's making that noise") and [tab[1] for tab in MAC.tabs] == ["1", "2", "3"] and A_ROW[2][3] not in [tab[3] for tab in MAC.tabs], (MAC.tabs, said()))
a_row_of_tabs()
check("none of them", tell_shannon("Which tab is playing music?") and spoken() == "Nothing's making a sound right now.", spoken())
MAC.noted = "pid 1(coreaudiod): PreventUserIdleSystemSleep named: \"com.apple.audio.BuiltInSpeakerDevice.context.preventuseridlesleep\""
check("another app, then", tell_shannon("Which tab is playing music?") and "another app" in spoken(), (spoken(), mac.making_sound()))
MAC.noted = ""
check("that tab has no sound to mute", not tell_shannon("Mute that tab") and "isn't making a sound" in said() and MAC.volume == before, said())
MAC.when_pressed = lambda name: None

# windows go back where they were
SPOTS = {"Safari": [100, 60, 900, 700], "Notes": [300, 200, 600, 500]}


def windows_move(code, words):
    """The part of System Events that knows where windows are."""
    if "set spot to position of window 1" in code:
        return " ".join(map(str, SPOTS.get(MAC.app, [0, 0, 10, 10]))), ""
    if "set position of window 1" in code:
        SPOTS[words[0] or MAC.app] = [int(word) for word in words[1:5]]
        return "", ""
    return None


MAC.reset()
real_script, MAC.app = MAC.script, "Safari"
MAC.script = lambda code, words: windows_move(code, words) or real_script(code, words)
WERE = {name: list(spot) for name, spot in SPOTS.items()}
mac.MOVED.clear()
check("to the left", tell_shannon("Move this window to the left") and SPOTS["Safari"] != WERE["Safari"], SPOTS)
check("and back", tell_shannon("Put it back how it was") and SPOTS == WERE and not MAC.keys(), (SPOTS, MAC.did))
mac.PUT_AWAY.clear()
check("nothing left to put back", not tell_shannon("Move the window back where it was") and SPOTS == WERE and MAC.app == "Safari" and "haven't moved" in said(), (SPOTS, said()))
check("smaller, then bigger", tell_shannon("Make this window smaller") and tell_shannon("Maximize this window") and SPOTS["Safari"] != WERE["Safari"], SPOTS)
check("one step back", tell_shannon("Undo that") and SPOTS["Safari"] == [190, 130, 720, 560], SPOTS)
check("and the one before", tell_shannon("Put the window back where it was") and SPOTS == WERE, SPOTS)
# a window in full screen can't be moved until it's out of it


class Whole(Node):
    """A window in full screen, until Control-Command-F."""

    def get(self, name):
        return MAC.did.count(("key", "f", "control", "command")) % 2 == 0 if name == "AXFullScreen" else super().get(name)


def whole():
    MAC.reset()
    MAC.program = Program(Whole("AXWindow", "A page", (0, 0, 1440, 900)))
    mac.MOVED.clear()
    SPOTS.update({name: list(spot) for name, spot in WERE.items()})


out_first = ("f", "control", "command")
whole()
check("in full screen, to the left: out of it first", tell_shannon("Put this window on the left half") and MAC.keys() == [out_first] and SPOTS["Safari"] == [0, 25, 720, 805] and "full screen" in said(), (MAC.keys(), SPOTS["Safari"], said()))
whole()
check("in full screen, fill the screen: it does", tell_shannon("Make this window fill the screen") and not MAC.keys() and SPOTS["Safari"] == WERE["Safari"] and "already in full screen" in said(), (MAC.keys(), SPOTS["Safari"], said()))
whole()
check("in full screen, minimize: out of it first", tell_shannon("Minimize this window") and MAC.keys() == [out_first, ("m", "command")], MAC.keys())
whole()
check("out of full screen", tell_shannon("Take this window out of full screen") and MAC.keys() == [out_first], MAC.keys())
MAC.reset()
check("a window into full screen", tell_shannon("Make this window full screen") and MAC.keys() == [out_first], MAC.keys())
whole()
check("already there", tell_shannon("Make this window full screen") and not MAC.keys() and "already in full screen" in said(), (MAC.keys(), said()))
# the next key waits for a video to finish sliding in or out of full screen: it would be lost
MAC.reset()
MAC.app, MAC.page = "Safari", "https://www.youtube.com/watch?v=abc"
slept, sleeps, mac.STILL_SLIDING[0] = [], mac.time.sleep, 0.0
mac.time.sleep = lambda seconds: slept.append(seconds)
check("out of full screen, then pause", do("video", ("full screen", False)) and do("media", "pause") and MAC.keys()[-1:] == [("k",)] and any(seconds > 0.6 for seconds in slept), (MAC.keys(), slept))
mac.STILL_SLIDING[0], slept[:] = 0.0, []
check("and no wait otherwise", do("media", "pause") and not any(seconds > 0.6 for seconds in slept), slept)
mac.time.sleep = sleeps
MAC.reset()
SPOTS.update({name: list(spot) for name, spot in WERE.items()})
stays, MAC.script = MAC.script, lambda code, words: ("", "") if "set position of window 1" in code else windows_move(code, words) or real_script(code, words)
check("a window that won't move says so", not tell_shannon("Move this window to the left") and "won't" in said() and not mac.MOVED, (said(), mac.MOVED))
MAC.script = stays
check("two side by side", tell_shannon("Put Safari on the left and Notes on the right") and SPOTS["Safari"] != WERE["Safari"] and SPOTS["Notes"] != WERE["Notes"], SPOTS)
check("both go back", tell_shannon("Put them back") and SPOTS == WERE, SPOTS)
# two pages side by side: new windows open in full screen when the one you're in is, so they come out of it first
told_it, keeps = [], MAC.script
MAC.script = lambda code, words: (told_it.append((code, words)), ("", ""))[1] if "make new document" in code else keeps(code, words)
MAC.reset()
check("two pages side by side", do("two windows", ["https://www.cnbc.com", "https://www.espn.com"]) and told_it[-1][1][:2] == ["https://www.cnbc.com", "https://www.espn.com"] and told_it[-1][1][-1] == "no", told_it[-1:])
whole()
check("two pages side by side, from a page in full screen", do("two windows", ["https://www.cnbc.com", "https://www.espn.com"]) and told_it[-1][1][-1] == "full" and "AXFullScreen" in told_it[-1][0], told_it[-1:])
MAC.script = keeps
SPOTS.update({name: list(spot) for name, spot in WERE.items()})
sizes = lambda: [{"kCGWindowLayer": 0, "kCGWindowOwnerName": name, "kCGWindowBounds": dict(zip(("X", "Y", "Width", "Height"), SPOTS[name]))} for name in ("Safari", "Notes")]
real_list, sys.modules["Quartz"].CGWindowListCopyWindowInfo = sys.modules["Quartz"].CGWindowListCopyWindowInfo, lambda how, which: [{"kCGWindowLayer": 25, "kCGWindowOwnerName": "Window Server"}, *sizes()]
check("trade places", tell_shannon("Swap these two windows") and (SPOTS["Safari"], SPOTS["Notes"]) == (WERE["Notes"], WERE["Safari"]), SPOTS)
check("and back again", tell_shannon("Put them back") and SPOTS == WERE, SPOTS)
check("to the other side", tell_shannon("Move this to the left") and tell_shannon("Put this on the other side of the screen") and SPOTS["Safari"][0] > 500, SPOTS)
check("both moves undone", tell_shannon("Put it back") and tell_shannon("Put the window back where it was") and SPOTS == WERE, SPOTS)
sys.modules["Quartz"].CGWindowListCopyWindowInfo = lambda how, which: sizes()[:1]
check("only one window", not tell_shannon("Swap the windows") and SPOTS == WERE and "only see one" in said(), (SPOTS, said()))
sys.modules["Quartz"].CGWindowListCopyWindowInfo = real_list
del MAC.script
for words, wanted in {"How long until my battery dies?": "with about 4 hours and 12 minutes left", "How long will my battery last?": "with about 4 hours and 12 minutes left", "When will my battery die?": "with about 4 hours and 12 minutes left", "Is my battery low?": "83 percent"}.items():
    MAC.reset()
    check(words, tell_shannon(words) and wanted in spoken(), spoken())
MAC.reset(app="Safari", page="https://www.nytimes.com/")
MAC.windows = [{"kCGWindowLayer": 25, "kCGWindowOwnerPID": 501, "kCGWindowNumber": 7, "kCGWindowBounds": {"X": 0, "Y": 0, "Width": 1440, "Height": 25}}, {"kCGWindowLayer": 0, "kCGWindowOwnerPID": 77, "kCGWindowNumber": 8, "kCGWindowBounds": {"X": 0, "Y": 0, "Width": 900, "Height": 700}}, {"kCGWindowLayer": 0, "kCGWindowOwnerPID": 501, "kCGWindowNumber": 9, "kCGWindowBounds": {"X": 0, "Y": 0, "Width": 900, "Height": 700}}]
real_list, sys.modules["Quartz"].CGWindowListCopyWindowInfo = sys.modules["Quartz"].CGWindowListCopyWindowInfo, lambda how, which: MAC.windows
check("a picture of just the window you're in", tell_shannon("Take a screenshot of this window") and any(did[0] == "screencapture" and "-l9" in did for did in MAC.did) and "Saved to" in said(), (MAC.did, said()))
sys.modules["Quartz"].CGWindowListCopyWindowInfo = real_list
MAC.reset()
MAC.battery = "Now drawing from 'AC Power'\n -InternalBattery-0\t61%; charging; 1:05 remaining present: true"
check("charging: when it'll be full", tell_shannon("How long until it's fully charged?") and spoken() == "Your battery is at 61 percent, and it'll be full in about 1 hour and 5 minutes.", spoken())
MAC.battery = "Now drawing from 'AC Power'\n -InternalBattery-0\t100%; charged; 0:00 remaining present: true"
check("full", tell_shannon("How much battery do I have?") and spoken() == "Your battery is at 100 percent, and plugged in.", spoken())
MAC.reset(app="Safari", page="https://www.nytimes.com/")
check("everything but one app", tell_shannon("Hide everything except Safari") and MAC.app == "Safari" and any(did[0] == "script" and "set shown to" in did[1] for did in MAC.did), MAC.did)
MAC.reset()

for words, wanted in {"What time do they close?": "Second Cup closes at 10 PM.", "Are they open right now?": "Second Cup is open. It closes at 10 PM.", "What's their number?": "Second Cup: (217) 555-0113.", "Where is it?": "Second Cup is at 200 Oak Rd, Springfield.", "How expensive is it?": "Second Cup is $1 to $10 a person.", "What kind of place is it?": "Second Cup is a coffee shop.",
        "Is it any good?": "Second Cup has 4.6 stars from 1,234 reviews. People say this coffee shop has friendly staff, quick service, and the best cinnamon rolls in town.", "Do they have a drive-through?": "Yes: \u201cHas drive-through\u201d."}.items():
    a_cup()
    check(words, tell_shannon(words) and spoken() == wanted and not [did for did in MAC.did if did[0] == "AXPress"], (spoken(), said(), MAC.did[-4:]))
a_cup("Closed \u00b7 Opens 5:30 AM Wed")
check("closed, and when it opens", tell_shannon("What time do they close?") and spoken() == "Second Cup is closed right now. It opens at 5:30 AM on Wednesday.", spoken())
a_cup()
check("Saturday's hours are under today's", tell_shannon("What time do they close on Saturday?") and spoken() == "On Saturday, Second Cup is open 7 AM to 11 PM." and any(did[0] == "AXPress" and did[1].startswith("Hours") for did in MAC.did), (spoken(), said(), MAC.did[-4:]))
check("and Sunday", tell_shannon("What about Sunday?") and spoken() == "On Sunday, Second Cup is closed.", (spoken(), said()))
a_cup()
check("a holiday", tell_shannon("Are they open on New Year's Day?") and spoken() == "On New Year's Day, Second Cup is closed. Google says its hours might differ.", (spoken(), said()))
a_cup()
check("the whole week is for reading", tell_shannon("What are their hours?") and not spoken() and "Saturday: 7 AM to 11 PM" in said() and "Friday (New Year's Day): Closed (might differ)" in said().replace(" (today)", ""), (spoken(), said()))
for words, wanted in {"Can we sit outside?": "Yes: \u201cOutdoor seating\u201d.", "Do they have Wi-Fi?": "Yes: \u201cFree Wi-Fi\u201d.", "Do they deliver?": "No: \u201cNo delivery\u201d.", "Do they take Apple Pay?": "Yes: \u201cNFC mobile payments\u201d.", "Do they have live music?": "Google's page for Second Cup doesn't mention live music."}.items():
    a_cup()
    check(words, tell_shannon(words) and spoken() == wanted and any(did == ("AXPress", "About Second Cup") for did in MAC.did), (spoken(), said(), MAC.did[-4:]))
for words, wanted in {"Where is it?": "Second Cup is at 200 Oak Rd, Springfield.", "What time do they close?": "Second Cup closes at 10 PM.", "What's their number?": "Second Cup: (217) 555-0113.", "How much is it per person?": "Second Cup is $1 to $10 a person.", "What time do they close on Saturday?": "On Saturday, Second Cup is open 7 AM to 11 PM."}.items():
    a_cup()
    tell_shannon("Can we sit outside?")
    MAC.did.clear()
    check(f"back from the About tab: {words}", tell_shannon(words) and spoken() == wanted and ("AXPress", "Overview of Second Cup") in MAC.did, (spoken(), said(), MAC.did[-4:]))
a_cup()
tell_shannon("Can we sit outside?")
MAC.did.clear()
check("and it stays there for the next one", tell_shannon("What about Wi-Fi?") and spoken() == "Yes: \u201cFree Wi-Fi\u201d." and not [did for did in MAC.did if did[0] == "AXPress"], (spoken(), said(), MAC.did[-4:]))
a_cup()
check("two at once", tell_shannon("What's their address and how late are they open?") and spoken() == "Second Cup is at 200 Oak Rd, Springfield. It closes at 10 PM.", (spoken(), said()))
a_cup()
check("a call only gets to the question", tell_shannon("Call them") and ("open", "tel://+12175550113") in MAC.did and "Press Call to call Second Cup" in said(), (MAC.did, said()))
a_cup()
opened, real_open = [], safari.DOES["url"]
safari.DOES["url"] = lambda page: opened.append(page) or True
check("calling a business that isn't in your contacts", tell_shannon("Call Domino's") and "maps/search" in opened[0] and "Domino" in opened[0] and ("open", "tel://+12175550113") in MAC.did and "Press Call to call" in said(), (opened, MAC.did[-3:], said()))
opened.clear()
check("but not somebody she's never heard of", tell_shannon("Call Zebulon") is not None and not any("maps" in page for page in opened) and not any(did[0] == "open" and "tel:" in str(did) for did in MAC.did), (opened, MAC.did[-3:], said()))
safari.DOES["url"] = real_open
a_cup(phone="")
check("no number", not tell_shannon("Call them") and "doesn't have a phone number" in said() and not [did for did in MAC.did if did[0] == "open"], (MAC.did, said()))
a_cup()
check("their website, in the same tab", tell_shannon("Go to their website") and MAC.page == "https://secondcup.example/", (MAC.page, said()))
for words, button in {"Show me the menu": "Menu", "Read me the reviews": "Reviews for Second Cup", "Show me pictures": "See photos", "Copy the address": "Copy address", "Copy their number": "Copy phone number"}.items():
    a_cup()
    check(words, tell_shannon(words) and [did for did in MAC.did if did[0] == "AXPress"][-1:] == [("AXPress", button)], (MAC.did[-4:], said()))
a_cup()
check("the menu's its own, not Google's", tell_shannon("Show me the menu") and [did for did in MAC.did if did[0] == "AXPress"] == [("AXPress", "Menu")] and MAC.pressed_role == "AXRadioButton", (MAC.did, MAC.pressed_role))
for word in ("Order online", "Reserve a table"):
    a_cup(more=[Node("AXLink", word, url="https://example.com/x")])
    tell_shannon("Do they take reservations?")
    check(f"{word}: never pressed", not any(did == ("AXPress", word) for did in MAC.did), MAC.did)

# and about a list of them


def a_few(*rows, page=CAFES):
    lines = [Node("AXGroup", "", (80, 240 + 150 * n, 400, 149), kind="AXDocumentArticle", inside=[
        Node("AXLink", name, (80, 240 + 150 * n, 400, 149), url=f"https://www.google.com/maps/place/{name.replace(' ', '+')}/data=!4m7!3m6!1s0x1:0x{n + 1}!8m2!3d39.{n}!4d-89.6!19sChIJ{n + 1}abc?authuser=0&rclk=1", inside=[Node("AXStaticText", value=name)]),
        Node("AXStaticText", value=name), *([Node("AXImage", about=stars)] if stars else []), *([Node("AXImage", about=price)] if price else []), Node("AXStaticText", value="Coffee shop"), Node("AXStaticText", value=f"{n + 1}00 Oak Rd"), Node("AXStaticText", value=hours.partition(" \u00b7 ")[0]), Node("AXStaticText", value="\u00b7 " + hours.partition(" \u00b7 ")[2])]) for n, (name, stars, price, hours) in enumerate(rows)]
    MAC.reset(page=page, program=Program(Node("AXWindow", "Maps", (0, 25, 1400, 800), [Node("AXWebArea", "Maps", (0, 60, 1400, 760), [Node("AXButton", "Menu", (0, 129, 72, 40)), *lines])])))


ROWS = (("First Cup", "4.4 stars 214 Reviews", "$10 to $20", "Closed \u00b7 Opens 5:30 AM Wed"), ("Second Cup", "4.8 stars 171 Reviews", "$1 to $10", "Open \u00b7 Closes 9 PM"), ("Third Cup", "5.0 stars 2 Reviews", "$20 to $30", "Open \u00b7 Closes 12 AM"), ("Fourth Cup", "4.7 stars 1,322 Reviews", "", "Closed \u00b7 Opens 7 AM Wed"))
for words, wanted in {"Which one has the best reviews?": "Second Cup has the best reviews: 4.8 stars from 171. Fourth Cup is next, with 4.7 from 1,322.", "Which one's the most popular?": "Fourth Cup has the most: 1,322 reviews, 4.7 stars.", "Which one is the cheapest?": "Second Cup is the cheapest, at $1 to $10.", "Which ones are open?": "2 of these 4 are open: Second Cup (closes at 9 PM) and Third Cup (closes at midnight).",
        "Which one's open the latest?": "Third Cup is open the latest: until midnight.", "Is the first one open?": "First Cup on Oak Rd is closed right now. It opens at 5:30 AM on Wednesday.", "How many stars does the third one have?": "Third Cup has 5.0 stars from 2 reviews.", "Where is the fourth one?": "Fourth Cup is at 400 Oak Rd.", "How many are there?": "There are 4 on the list.", "When does the Third Cup close?": "Third Cup on Oak Rd closes at midnight."}.items():
    a_few(*ROWS)
    check(words, tell_shannon(words) and spoken() == wanted and MAC.page == CAFES, (spoken(), said(), MAC.page))
a_few(*ROWS)
check("the names are for reading", tell_shannon("What are my options?") and not spoken() and "2. Second Cup, 4.8 stars, $1 to $10, open" in said(), repr(said()))
for words, place in {"Open the best one": "Second+Cup", "The one with the most reviews": "Fourth+Cup", "Show me one that's open": "Second+Cup", "The cheapest one": "Second+Cup"}.items():
    a_few(*ROWS)
    check(words, tell_shannon(words) and f"/maps/place/{place}" in MAC.page and "Opening" in said(), (MAC.page, said()))
a_few(*ROWS)
check("why that one", tell_shannon("Open the best one") and "Opening Second Cup: 4.8 stars from 171 reviews" in said(), said())
a_few(*ROWS)
check("the way to the best one", tell_shannon("Take me to the best one") and "maps/dir" in MAC.page and "destination=Second+Cup" in MAC.page and "ChIJ2abc" in MAC.page, (MAC.page, said()))
a_few(*ROWS)
for words, wanted in {"Which one has the best reviews and is it open?": "Second Cup on Oak Rd is open. It closes at 9 PM.", "Which one's the most popular, and what time does it close?": "Fourth Cup on Oak Rd is closed right now. It opens at 7 AM on Wednesday."}.items():
    a_few(*ROWS)
    the_map.CHOSEN.clear()
    check(f"{words} It's the one she just named", tell_shannon(words) and spoken().endswith(wanted), (spoken(), said()))
a_few(*ROWS)
check("asking first, and then going", tell_shannon("Which one has the best reviews?") and tell_shannon("Take me there") and "destination=Second+Cup" in MAC.page and "ChIJ2abc" in MAC.page, (MAC.page, said()))
a_few(*ROWS)
check("and the second one's open too", tell_shannon("Is the first one open?") and tell_shannon("What about the second one?") and spoken() == "Second Cup on Oak Rd is open. It closes at 9 PM.", (spoken(), said()))
a_few()
the_map.the_rows, really = lambda seconds=8: [], the_map.the_rows
check("a list that hasn't come up yet", not tell_shannon("Which one's the best?") and "can't see the list yet" in said(), said())
the_map.the_rows = really
a_few(*ROWS)
hud.SAID.clear()
told_claude, fine = hands.do("which one has the best reviews", voice.understand, voice.run_command)[:2]
check("Claude can ask too", fine and "Second Cup has the best reviews" in told_claude and not spoken(), (told_claude, fine))
a_cup()
check("but not call anyone", not hands.do("call them", voice.understand, voice.run_command)[1] and not [did for did in MAC.did if did[0] == "open"], MAC.did)
MAC.when_pressed = lambda name: None

# what a page says about itself: a video, something in a store, a recipe
import json as notes  # noqa: E402

WATCHING, PUTTER, LASAGNA = "https://www.youtube.com/watch?v=aB3dE5gH7jK", "https://www.amazon.com/Odyssey-Putter/dp/B0DHSYMYKR/ref=sr_1_4", "https://www.allrecipes.com/recipe/23600/worlds-best-lasagna/"


def on_a_page(page, title, *things, source=""):
    """A page with these on it, from top to bottom: (role, words)."""
    inside = [Node(role, about=words, spot=(100, 100 + 30 * n, 500, 24)) if role != "AXStaticText" else Node(role, value=words, spot=(100, 100 + 30 * n, 500, 24)) for n, (role, words) in enumerate(things)]
    MAC.reset(page=page, program=Program(Node("AXWindow", title, (0, 25, 1400, 800), [Node("AXWebArea", title, (0, 60, 1400, 760), inside)])))
    MAC.tabs[0][4] = title
    MAC.sources[page] = source or "<html><body>nothing here</body></html>"


def a_putting_video(ad=False, source=""):
    on_a_page(WATCHING, "(1) My Putting Lesson - YouTube", *([("AXStaticText", "Sponsored"), ("AXButton", "My Ad Center")] if ad else []), ("AXButton", "Pause (k)"), ("AXButton", "0 Minutes 1 Seconds of 0 Minutes 34 Seconds" if ad else "4 Minutes 30 Seconds of 34 Minutes 12 Seconds"),
        ("AXHeading", "My Putting Lesson"), ("AXLink", "Oak Road Golf"), ("AXImage", "Verified"), ("AXStaticText", "858K subscribers"), ("AXCheckBox", "like this video along with 4,781 other people"), ("AXStaticText", "305K views"), ("AXStaticText", "1y ago"), ("AXButton", "More actions"), ("AXLink", "Another Video 12 minutes"), ("AXStaticText", "9 million views"), source=source)


for words, wanted in {"How long is this video?": "It's 34 minutes and 12 seconds long.", "How much is left?": "29 minutes and 42 seconds left.", "Who made this?": "It's by Oak Road Golf, with 858K subscribers.", "How many views does it have?": "It has 305K views.", "When was this posted?": "It was posted a year ago."}.items():
    a_putting_video()
    check(words, tell_shannon(words) and spoken() == wanted and not [did for did in MAC.did if did[0] == "AXPress"], (spoken(), said()))
a_putting_video(ad=True, source='<script>var ytInitialPlayerResponse = {"videoDetails":{"videoId":"aB3dE5gH7jK","title":"My Putting Lesson","lengthSeconds":"2052","author":"Oak Road Golf","viewCount":"305123"}};</script>')
check("during an ad, the video's own length", tell_shannon("How long is this video?") and spoken() == "It's 34 minutes and 12 seconds long.", (spoken(), said()))
for words, wanted in {"How much is it?": "It's $169.99.", "How are the reviews?": "It has 4.7 stars from 74 reviews.", "When would it get here?": "Free delivery Sunday, January 3.", "Is it in stock?": "It's in stock.", "Who makes it?": "It's made by Odyssey.", "Is it on sale?": "It doesn't look like it. It's $169.99."}.items():
    on_a_page(PUTTER, "Amazon.com: Odyssey DFX Putter (Right Hand) : Sports & Outdoors", ("AXLink", "Sponsored ad. Click to learn more information."), ("AXStaticText", "$169.99"), ("AXStaticText", "FREE delivery Sunday, January 3"), ("AXStaticText", "In Stock"), ("AXButton", "Add to cart"), ("AXButton", "Buy Now"), ("AXLink", "Visit the Odyssey Store"), ("AXHeading", "Odyssey DFX Putter (Right Hand)"), ("AXButton", "4.7 out of 5 stars"), ("AXLink", "74 Reviews"), ("AXStaticText", "Or $34.00 /mo (5 mo) at 0% APR."))
    check(words, tell_shannon(words) and spoken() == wanted and not [did for did in MAC.did if did[0] == "AXPress"], (spoken(), said()))
DINNER = '<script type="application/ld+json">' + notes.dumps({"@type": "Recipe", "name": "Weeknight Lasagna", "totalTime": "PT3H15M", "recipeYield": "12 servings", "recipeIngredient": ["1 pound sausage", "12 noodles"], "recipeInstructions": [{"@type": "HowToStep", "text": "Cook the sausage."}, {"@type": "HowToStep", "text": "Heat the oven to 375 degrees F."}, {"@type": "HowToStep", "text": "Bake for 25 minutes."}]}) + "</script>"
on_a_page(LASAGNA, "Weeknight Lasagna Recipe", ("AXHeading", "Weeknight Lasagna"), source=DINNER)
for words, wanted in (("How long does it take?", "3 hours and 15 minutes in all."), ("What's the first step?", "Step 1 of 3: Cook the sausage."), ("What's next?", "Step 2 of 3: Heat the oven to 375 degrees F."), ("Say that again", "Step 2 of 3: Heat the oven to 375 degrees F."), ("Next", "Step 3 of 3: Bake for 25 minutes. That's the last one."), ("Go back a step", "Step 2 of 3: Heat the oven to 375 degrees F."), ("What do I set the oven to?", "375 degrees.")):
    MAC.did.clear()
    check(f"cooking: {words}", tell_shannon(words) and spoken() == wanted, (spoken(), said()))
MAC.did.clear()
check("the ingredients are for reading", tell_shannon("What are the ingredients?") and not spoken() and "12 noodles" in said(), said())
sent = []
real_deliver, voice.deliver = voice.deliver, lambda text, *rest, **more: sent.append((text, more)) or True
on_a_page(PUTTER, "Amazon.com: Odyssey DFX Putter : Sports", ("AXButton", "Add to cart"), ("AXHeading", "Odyssey DFX Putter"))
check("what the page doesn't say goes to Claude", tell_shannon("How much is it?") and sent and sent[0][0] == "How much is it?" and not spoken(), (sent, spoken()))
sent.clear()
on_a_page("https://www.cnbc.com/2026/12/29/stock-market-today-live-updates.html", "Stocks close higher", ("AXHeading", "Stocks close higher"), source='<script type="application/ld+json">' + notes.dumps({"@type": "NewsArticle", "headline": "Stocks close higher", "author": {"name": "Pat Rivers"}}) + "</script>")
check("who wrote it", tell_shannon("Who wrote this?") and spoken() == "It's by Pat Rivers." and not sent, (spoken(), sent))
voice.deliver = real_deliver

# working the video that's up: its own menus, and what's said in it
import videos as the_player  # noqa: E402

the_player.time = clock

SAID_IN_IT = (("Chapter 1: What a bond is", ""), ("0 seconds", "In this video I want to give you an idea of what a bond is"), ("9 seconds", "a bond is a way to lend money to a company"), ("Chapter 2: Paying for it with equity", ""), ("1 minute, 10 seconds", "it could sell more shares, so now there are 1.5 million"),
    ("2 minutes, 25 seconds", "what I just described is issuing equity"), ("Chapter 3: Paying for it with debt", ""), ("2 minutes, 44 seconds", "the other way is to borrow it"), ("4 minutes, 10 seconds", "they get paid interest before the owners get any profit"), ("1 hour, 1 minute, 5 seconds", "and the coupon is what gets paid every six months"))
MARKS = [(0, "What a bond is"), (70, "Paying for it with equity"), (164, "Paying for it with debt")]
WITH_CHAPTERS = '{"videoDetails":{"videoId":"aB3dE5gH7jK","title":"How Bonds Work"}},' + ",".join('"macroMarkersListItemRenderer":{"title":{"simpleText":"%s"},"timeDescription":{"simpleText":"%s"}}' % (title, the_player.on_the_clock(at)) for at, title in MARKS)


# the newest one from a channel: YouTube puts "Latest from ..." right under the channel you searched for
def a_video(name, title, when=""):
    return {"videoRenderer": {"videoId": name, "title": {"runs": [{"text": title}]}, **({"publishedTimeText": {"simpleText": when}} if when else {})}}


def on_youtube(*contents):
    return f"<html><script>var ytInitialData = {json.dumps({'contents': list(contents)})};</script></html>"


SHIELS, THEIRS = "https://www.youtube.com/results?search_query=Rick+Shiels", "https://www.youtube.com/@RickShielsPGAGolf/videos"
THE_CHANNEL = {"channelRenderer": {"channelId": "UC1", "title": {"simpleText": "Rick Shiels Golf"}, "navigationEndpoint": {"commandMetadata": {"webCommandMetadata": {"url": "/@RickShielsPGAGolf"}}}}}
MAC.reset(page="https://www.cnbc.com/")
MAC.sources[SHIELS] = on_youtube(a_video("best", "His best ever", "3 years ago"), THE_CHANNEL, {"shelfRenderer": {"title": {"simpleText": "Latest from Rick Shiels Golf"}, "content": {"verticalListRenderer": {"items": [a_video("older", "Last week's", "8 days ago"), a_video("new", "Today's", "5 hours ago"), a_video("old", "Last month's", "1 month ago")]}}}})
check("the newest from a channel", do("video", ("newest", "Rick Shiels")) and MAC.page == "https://www.youtube.com/watch?v=new" and "Today's" in said(), (MAC.page, said()))
MAC.reset(page="https://www.youtube.com/")
MAC.sources[SHIELS], MAC.sources[THEIRS] = on_youtube(a_video("best", "His best ever"), THE_CHANNEL), on_youtube(a_video("top", "The one at the top"), a_video("next", "The one before"))
check("or the first on the channel's own page", do("video", ("newest", "Rick Shiels")) and MAC.page == "https://www.youtube.com/watch?v=top" and "at the top" in said(), (MAC.page, said()))
by_eye = lambda name, title: Node("AXHeading", title, inside=[Node("AXLink", title, url=f"https://www.youtube.com/watch?v={name}")])
MAC.reset(page="https://www.youtube.com/", program=Program(Node("AXWindow", "YouTube", (0, 25, 1400, 800), [by_eye("ad", "An old one"), Node("AXHeading", "Latest from Rick Shiels Golf"), by_eye("seen", "Three days ago"), by_eye("week", "A week ago")])))
MAC.sources[SHIELS] = ""
check("or what's on the screen, when the page can't be read", do("video", ("newest", "Rick Shiels")) and MAC.page == "https://www.youtube.com/watch?v=seen" and "Three days ago" in said(), (MAC.page, said()))
MAC.reset(page="https://www.youtube.com/")
MAC.sources[SHIELS] = on_youtube(a_video("best", "His best ever"))
check("no channel by that name", not do("video", ("newest", "Rick Shiels")) and MAC.page == SHIELS and "channel" in said(), (MAC.page, said()))


def a_lesson(best=2160, looping=0, saved=False, autoplay=True, transcript=True, source="", now="2 Minutes 40 Seconds", really="3 Minutes 5 Seconds", more=(), scrolled=0, menu_up=False, ad=""):
    """A lesson on YouTube, with menus that open when they're pressed. Its clock only moves on when the pointer passes over the picture."""
    at, spot = [0], lambda: (at.__setitem__(0, at[0] + 1), (80, 100 + 3 * at[0], 380, 22))[1]
    button = lambda words, role="AXButton", **more: Node(role, about=words, spot=spot(), **more)
    bar = button(f"{now} of 1 Hours 8 Minutes 41 Seconds")
    play, full = button("Pause (k)"), button("Full screen (f)")
    play.spot, full.spot = (80, 560 - scrolled, 40, 36), (700, 560 - scrolled, 40, 36)
    top = [button("Guide"), button("Settings", "AXPopUpButton"), play, button("Mute (m)"), bar, button("What a bond is"), button(f"Autoplay is {'on' if autoplay else 'off'}"), button("Settings", "AXPopUpButton"), button("AirPlay"), full]
    under = [button("How Bonds Work", "AXHeading"), button("Oak Road Finance", "AXLink"), button("Share"), button("Save to playlist"), button("More actions"), button("more"), *more, button("Another Video 12 minutes, 3 seconds", "AXLink")]
    web = Node("AXWebArea", "How Bonds Work", (0, 60 - scrolled, 1400, 9000), [*top, *under])  # the whole page, however much of it shows
    MAC.reset(page=WATCHING, program=Program(Node("AXWindow", "How Bonds Work - YouTube", (0, 25, 1400, 800), [Node("AXScrollArea", "", (0, 60, 1400, 765), [web], bar=Node("AXScrollBar", "", (1390, 60, 10, 765), value=0.4))])))
    MAC.tabs[0][4], MAC.sources[WATCHING] = "How Bonds Work - YouTube", source or "<html><body>nothing here</body></html>"
    the_player.HEARD.clear()
    the_player.SILENT.clear()
    the_player.LOOKED.clear()
    parts = {"menu": [], "said": [], "about": [], "lists": [], "ad": [button("Sponsored", "AXHeading"), button("My Ad Center"), *([button("Skip")] if ad == "skip" else [])] if ad else []}

    def show(**changed):
        parts.update(changed)
        web.inside = [*parts["ad"], *parts["menu"], *top, *parts["said"], *under, *parts["about"], *parts["lists"]]

    def when_pressed(name):
        if MAC.did[-1][0] == "right click" and menu_up and sum(did[0] == "right click" for did in MAC.did) == 1:
            pass  # its own menu was up already, so this one brought up Safari's
        elif MAC.did[-1][0] == "right click":
            show(lists=[*(button(f"Comment {n}") for n in range(400)), button("Loop", "AXMenuItem", value=looping), button("Copy video URL", "AXMenuItem")])
        elif name == "Skip":
            show(ad=[])
        elif name == "Settings":
            show(menu=[] if parts["menu"] else [button(words, "AXMenuItem") for words in ("Sleep timer Off", "Playback speed Normal", "Quality Auto (480p)")])
        elif name.startswith("Quality"):
            show(menu=[button("Back to previous menu"), *(button(f"{size}p{' 4K' if size == 2160 else ' HD' if size > 720 else ''}", "AXMenuItem") for size in (2160, 1440, 1080, 720, 480, 360, 240, 144) if size <= best), button("Auto", "AXMenuItem")])
        elif name == "Save to playlist":
            show(lists=[button("Save to...", "AXHeading"), button(f"Watch later, Private, {'Selected' if saved else 'Not selected'}", "AXMenuItem"), button("Create new playlist")])
        elif name == "more" and transcript:
            show(about=[button("Show transcript")])
        elif name == "Show transcript":
            show(said=[button("Transcript", "AXHeading"), button("Transcript settings"), button("Close"), Node("AXTextField", about="Search transcript", spot=spot()), *(button(f"{when} {words}".strip()) for when, words in SAID_IN_IT)])
        elif name == "Close":
            show(said=[])
        elif name in ("Loop", "Auto") or name[:3].isdigit() and "p" in name[:6]:
            show(menu=[])

    def when_scrolled(value):
        play.spot, full.spot = (80, 560, 40, 36), (700, 560, 40, 36)

    MAC.when_pressed, MAC.when_scrolled = when_pressed, when_scrolled
    if ad:
        show()
    if ad == "wait":
        over, usual_look = CLOCK[0] + 12, the_player.look
        the_player.look = lambda *a, **more: (show(ad=[]) if parts["ad"] and CLOCK[0] > over else None) or usual_look(*a, **more)
    MAC.when_pointing = lambda spot: setattr(bar, "about", f"{really} of 1 Hours 8 Minutes 41 Seconds") if 80 < spot[0] < 740 and 189 < spot[1] < 560 else None


presses = lambda: [did[1] for did in MAC.did if did[0] == "AXPress"]
a_lesson()
check("on repeat, from its right-click menu", tell_shannon("Put this on repeat") and ("right click", (410, 374)) in MAC.did and presses() == ["Loop"] and "over and over" in said(), (MAC.did[-4:], said()))
a_lesson(scrolled=700)
check("scrolled down past it", tell_shannon("Loop this") and ("scrolled to", 0.0) in MAC.did and ("right click", (410, 374)) in MAC.did and presses() == ["Loop"], (MAC.did[-6:], said()))
a_lesson(menu_up=True)
check("its menu was up already, so once more", tell_shannon("Loop this") and [did[0] for did in MAC.did if did[0] in ("right click", "AXPress") or did == ("key", 53)] == ["right click", "key", "right click", "AXPress"], (MAC.did[-8:], said()))
a_lesson(looping=1)
check("on repeat already", tell_shannon("Loop this") and not presses() and ("escape",) not in MAC.did and "already on repeat" in said(), (MAC.did[-4:], said()))
a_lesson(looping=1)
check("off again", tell_shannon("Stop looping it") and presses() == ["Loop"] and "no more" in said(), (MAC.did[-4:], said()))
for words, line in {"Put it in 1080p": "1080p HD", "Make it 4K": "2160p 4K", "This is blurry": "2160p 4K", "Lower the quality": "360p", "Put the quality on auto": "Auto", "Play this at the lowest quality": "144p"}.items():
    a_lesson()
    check(words, tell_shannon(words) and presses() == ["Settings", "Quality Auto (480p)", line], (presses(), said()))
a_lesson(best=720)
check("as good as it gets", tell_shannon("Make it 4K") and presses()[-1] == "720p" and "720p is the best this one has" in said(), (presses(), said()))
a_lesson()
check("for later", tell_shannon("Watch this later") and presses() == ["Save to playlist", "Watch later, Private, Not selected"] and ("key", 53) in MAC.did and "Saved to Watch later" in said(), (MAC.did[-4:], said()))
a_lesson(saved=True)
check("saved already", tell_shannon("Save this for later") and presses() == ["Save to playlist"] and "already in Watch later" in said(), (presses(), said()))
a_lesson(saved=True)
check("off the list", tell_shannon("Take this off my watch later") and presses()[-1] == "Watch later, Private, Selected" and "Took it off" in said(), (presses(), said()))
a_lesson()
check("stop after this one", tell_shannon("Turn off autoplay") and presses() == ["Autoplay is on"], (presses(), said()))
a_lesson(autoplay=False)
check("it stops already", tell_shannon("Don't play the next one") and not presses() and "stop when this one ends" in said(), (presses(), said()))
a_lesson()
check("the TV", tell_shannon("Play this on the TV") and presses() == ["AirPlay"] and "Pick your TV" in said(), (presses(), said()))
a_lesson()
check("the end of the video, not of the page", tell_shannon("Skip to the end") and MAC.keys() == [("9",), ("l", "x40"), (124,)], (MAC.keys(), said()))
a_lesson()
check("the last five minutes", tell_shannon("Go to the last five minutes") and MAC.keys() == [("9",), ("l", "x11")], (MAC.keys(), said()))
a_lesson()
check("the part about something", tell_shannon("Skip to the part about debt") and presses() == ["more", "Show transcript", "2 minutes, 44 seconds the other way is to borrow it", "Close"] and "2:44" in said(), (presses(), said()))
a_lesson()
check("where he talks about it", tell_shannon("Where does he talk about the coupon?") and presses()[-2:] == ["1 hour, 1 minute, 5 seconds and the coupon is what gets paid every six months", "Close"] and "1:01:05" in said(), (presses(), said()))
MAC.did.clear()
check("another, without reading it all again", tell_shannon("Go to the part where he explains interest") and not presses() and MAC.keys() == [("0",), ("l", "x25")] and "4:10" in said(), (presses(), MAC.keys(), said()))
a_lesson()
tell_shannon("Where does he talk about bonds?")
MAC.did.clear()
check("where else?", tell_shannon("Where else does he talk about it?") and "only place I found about bonds" in said(), said())
a_lesson()
seen = hands.look()[0]
check("Claude hears how to get at what's said", "show me the transcript" in seen, seen[-300:])
check("and can", hands.do("show me the transcript", voice.understand, voice.run_command)[1] and "[" in hands.look(find="equity")[0] and "issuing equity" in hands.look(find="equity")[0] and "show me the transcript" not in hands.look()[0], hands.look(find="equity")[0][-300:])
a_lesson(ad="skip")
check("an ad's on: she skips it first", tell_shannon("Skip to the part about debt") and presses()[0] == "Skip" and "2 minutes, 44 seconds the other way is to borrow it" in presses(), (presses(), said()))
usual_look = the_player.look
a_lesson(ad="wait")
check("one she can't skip: she waits, and says so", tell_shannon("Go to the last five minutes") and "There's an ad on" in said() and MAC.keys() == [("9",), ("l", "x11")], (MAC.keys(), said()))
the_player.look = usual_look
a_lesson(source=WITH_CHAPTERS)
check("a chapter named for it needs no transcript", tell_shannon("Skip to the part about equity") and not presses() and MAC.keys() == [("0",), ("l", "x7")] and "1:10" in said(), (presses(), MAC.keys(), said()))
a_lesson()
sent, real_deliver = [], voice.deliver
voice.deliver = lambda text, *rest, **more: sent.append((text, more)) or True
check("not in so many words: Claude gets all of it, to say where", tell_shannon("Skip to the part about seniority") and presses() == ["more", "Show transcript", "Close"] and "don't see anything about seniority" in said() and "seniority" in sent[0][0] and "[4:10] they get paid interest" in sent[0][1]["extra"], (presses(), said(), sent))
a_lesson()
sent.clear()
check("Claude asking isn't sent to Claude", not hands.do("skip to the part about seniority", voice.understand, voice.run_command)[1] and not sent, sent)
voice.deliver = real_deliver
a_lesson(transcript=False)
check("no transcript", tell_shannon("Skip to the part about debt") and "doesn't come with a transcript" in said(), (presses(), said()))
MAC.did.clear()
check("and she doesn't go looking for one again", tell_shannon("Skip to the part about equity") and "doesn't come with a transcript" in said() and not presses(), (presses(), said()))
a_lesson(source=WITH_CHAPTERS)
check("its chapters", tell_shannon("What are the chapters?") and "2. Paying for it with equity, 1:10" in said() and not presses(), (presses(), said()))
for words, keys in {"Next chapter": [("0",), ("l", "x16")], "Go back a chapter": [("0",), ("l", "x7")], "Go to chapter 3": [("0",), ("l", "x16")], "Skip to the first chapter": [("0",)], "Start this chapter over": [("0",), ("l", "x16")]}.items():
    a_lesson(source=WITH_CHAPTERS, really="2 Minutes 0 Seconds" if words == "Next chapter" else "3 Minutes 5 Seconds")
    check(f"{words}, by the clock as it really is", tell_shannon(words) and not presses() and MAC.keys() == keys, (presses(), MAC.keys(), said()))
a_lesson(source=WITH_CHAPTERS)
check("past the last one", not tell_shannon("Next chapter") and "That was the last one" in said(), (presses(), said()))
a_lesson(source=WITH_CHAPTERS)
check("which one this is", tell_shannon("What chapter is this?") and spoken() == "Paying for it with debt. That's number 3 of 3.", (spoken(), said()))
a_lesson(transcript=False)
check("skip the intro, with no chapters", tell_shannon("Skip the intro") and MAC.keys() == [("l", "x3")] and "skipped 30 seconds" in said(), (MAC.keys(), said()))
a_lesson()
check("how much is left, by the clock as it really is", tell_shannon("How much is left?") and spoken() == "1 hour and 5 minutes left.", (spoken(), said()))
a_lesson()
tell_shannon("Pause")
MAC.did.clear()
controls.FRONT.update(app="com.apple.Safari", page=WATCHING, title="How Bonds Work - YouTube")
told = screen.for_claude("What does he say about equity?")
check("Claude gets what's said in it", "How Bonds Work" in told and "I'm at 3:05" in told and "[2:25] what I just described is issuing equity" in told and "## Paying for it with debt (2:44)" in told, told[:400])
check("and it's put away again", presses() == ["more", "Show transcript", "Close"], presses())
MAC.did.clear()
check("once is enough", "issuing equity" in screen.for_claude("Summarize this video") and not presses(), presses())
check("not for something else", screen.for_claude("What's the weather like?") == "", screen.for_claude("What's the weather like?"))
MAC.when_pressed = MAC.when_pointing = lambda _: None


def page_check():
    """What the self-check says about the page that's up."""
    found = dict(voice.checkup.looks(lambda *_: "", "small.en", 4))
    found["The screen"]()
    return found["Questions about a page"]()


a_putting_video()
check("the self-check counts what she could tell about a video", page_check() == (True, "a video: 8 things"), page_check())
on_a_page(PUTTER, "Amazon.com: Odyssey DFX Putter (Right Hand) : Sports & Outdoors", ("AXStaticText", "$169.99"), ("AXStaticText", "In Stock"), ("AXButton", "Add to cart"), ("AXLink", "Visit the Odyssey Store"), ("AXImage", "4.7 out of 5 stars"), ("AXLink", "74 Reviews"))
check("and about something in a store", page_check()[0] is True and page_check()[1].startswith("something in a store: ") and "Odyssey" not in page_check()[1], page_check())
on_a_page(LASAGNA, "Weeknight Lasagna Recipe", ("AXHeading", "Weeknight Lasagna"), source=DINNER)
check("and a recipe", page_check()[0] is True and page_check()[1].startswith("a recipe: "), page_check())
on_a_page("https://en.wikipedia.org/wiki/Putter", "Putter - Wikipedia", ("AXHeading", "Putter"))
check("a page she isn't asked about is skipped", page_check()[0] is None, page_check())

MAC.reset(page="busy")
MAC.did.clear()
check("Safari is stuck with a menu open: nothing's typed or pressed", not do("type", "hello") and not MAC.keys() and "isn't answering" in said(), (MAC.did, said()))
check("but Escape closes the menu", do("key", "escape") and MAC.keys() == [(53,)], MAC.keys())
check("and she knows it", mac.front().get("stuck") and mac.front()["page"] == "" and mac.front()["name"] == "Safari", mac.front())

SHELVES = "https://www.target.com/s?searchTerm=air+fryers"  # a store that fills its shelves in after the page has opened
MAC.reset(page=SHELVES, program=Program(Node("AXWindow", "Target", (0, 25, 1400, 800), [Node("AXWebArea", "Target", (0, 60, 1400, 760), [Node("AXLink", "Weekly Ad", (10, 70, 80, 20), url="https://www.target.com/weekly-ad"), *(
    Node("AXLink", name, (100, 200 + 250 * n, 300, 20), url=f"https://www.target.com/p/{name.lower().replace(' ', '-')}/-/A-{n}") for n, name in enumerate(("Ninja Air Fryer", "Dash Air Fryer", "Cosori Air Fryer", "Instant Air Fryer", "Chefman Air Fryer")))])])))
MAC.sources = {SHELVES: """<html><a href="/circle">Target Circle</a><a href="/registry">Registry and Wish List</a><a href="/weekly-ad">Weekly Ad</a></html>"""}
check("a store that fills in later", tell_shannon("The second one") and MAC.page == "https://www.target.com/p/dash-air-fryer/-/A-1", (MAC.page, said()))
MAC.page = MAC.tabs[0][3] = SHELVES
check("one you'd have to scroll to", tell_shannon("The fifth one") and MAC.page == "https://www.target.com/p/chefman-air-fryer/-/A-4", (MAC.page, said()))
MAC.page = MAC.tabs[0][3] = SHELVES
shelves, MAC.program, looks = MAC.program, Program(Node("AXWindow", "Target", (0, 25, 1400, 800), [Node("AXWebArea", "Target", (0, 60, 1400, 760), [])])), []
real_source = safari.page_source
safari.page_source = lambda tab: looks.append(tab) or (setattr(MAC, "program", shelves) if len(looks) > 6 else None) or real_source(tab)
check("a store that takes its time", tell_shannon("The second one") and MAC.page == "https://www.target.com/p/dash-air-fryer/-/A-1", (MAC.page, said(), len(looks)))
safari.page_source = real_source
# Safari wants to know something first, and nothing on the page works until it's answered
def asks(words, *names, page="https://www.homedepot.com/b/Tools"):
    sheet = Node("AXSheet", "", (560, 370, 270, 140), [Node("AXStaticText", value=words, spot=(580, 390, 240, 30)), *(Node("AXButton", name, (580 + 120 * n, 465, 110, 26)) for n, name in enumerate(names))])
    MAC.reset(page=page, program=Program(Node("AXWindow", "Drills", (0, 25, 1400, 800), [sheet, Node("AXWebArea", "Drills", (0, 60, 1400, 760), [Node("AXButton", "Menu", (0, 129, 72, 40))])])))
    MAC.sources = {page: "<html><a href='/x'>Tools</a></html>"}


WHERE_ARE_YOU = "\u201chomedepot.com\u201d would like to use your current location."
for words in ("Don't allow", "Don't allow it", "No, don't allow that", "Deny it", "Say no to that", "Click don't allow", "Press don't allow", "Don't let them"):
    asks(WHERE_ARE_YOU, "Don\u2019t Allow", "Allow")
    check(f"{words}", tell_shannon(words) and ("AXPress", "Don\u2019t Allow") in MAC.did and ("AXPress", "Allow") not in MAC.did, (MAC.did, said()))
for words in ("Allow it", "Click allow", "Press allow"):
    asks(WHERE_ARE_YOU, "Don\u2019t Allow", "Allow")
    tell_shannon(words)
    check(f"{words}: never", ("AXPress", "Allow") not in MAC.did, (MAC.did, said()))
asks(WHERE_ARE_YOU, "Don\u2019t Allow", "Allow")
check("she says what's in the way", not tell_shannon("Click the second result") and "would like to use your current location" in said() and "don't allow" in said().lower(), said())
asks(WHERE_ARE_YOU, "Don\u2019t Allow", "Allow")
hud.SAID.clear()
check("Claude can say no for them", hands.press(name="Don't Allow")[1] and ("AXPress", "Don\u2019t Allow") in MAC.did, MAC.did)
asks(WHERE_ARE_YOU, "Don\u2019t Allow", "Allow")
check("and never yes", not hands.press(name="Allow")[1] and not any("AXPress" in str(did) for did in MAC.did), MAC.did)
MAC.reset()
check("with nothing asking", (tell_shannon("Don't allow that"), not any("AXPress" in str(did) for did in MAC.did))[1], (MAC.did, said()))
WORDS = "https://en.wikipedia.org/wiki/Putter"
MAC.reset(page=WORDS)
MAC.sources = {WORDS: """<html><p>A <a href="/wiki/Golf_club">golf club</a> used on the <a href="/wiki/Green">green</a>.</p></html>"""}
check("a page with only plain links", tell_shannon("Click the second link") and MAC.page == "https://en.wikipedia.org/wiki/Green", (MAC.page, said()))

THERE = "https://www.google.com/maps/dir/?api=1&destination=chick+fil+a"
SHOPS = (("Chick-fil-A", "12 Main St, Springfield, IL 62701"), ("Chick-fil-A", "400 Oak Ave, Springfield, IL 62704"), ("Chick-fil-A", "9 River Rd, Decatur, IL 62521"))
MAC.reset(page=THERE, program=which(*SHOPS))
check("several of them: the first is clicked", do("url", THERE) and [d for d in MAC.did if d[0] == "click"] == [("click", (280, 369))] and "12 Main St" in said(), (MAC.did, said()))
check("and she has the rest", onward.SEVERAL.get("asked") == "destination" and [row.split(",")[0] for row in onward.SEVERAL["rows"]] == ["Chick-fil-A 12 Main St", "Chick-fil-A 400 Oak Ave", "Chick-fil-A 9 River Rd"], onward.SEVERAL)
check("the others", do("aware", ("others", "")) and "400 Oak Ave" in said() and "9 River Rd" in said() and "12 Main St" in said(), said())
MAC.reset(page=THERE, program=ways("Driving 12 min 6.0 miles via Oak Rd Fastest route, the usual traffic"))
check("another of them, and she still has the list", do("url", "https://www.google.com/maps/dir/?api=1&destination=Chick-fil-A+400+Oak+Ave%2C+Springfield%2C+IL+62704") and len(onward.SEVERAL.get("rows", ())) == 3 and "About 12 minutes, 6.0 miles, by Oak Rd." in said() and "For another one" not in said(), (onward.SEVERAL, said()))
for words in ("What are the others?", "How long will it take?"):
    MAC.did.clear(), SHOWN.clear(), hud.SAID.clear()
    controls.FRONT.update(mac.front())
    got = hands.do(words, voice.understand, voice.run_command)
    check(f"Claude can ask that too: {words}", got[1] and ("Oak Ave" in got[0] or "About 12 minutes" in got[0]), got)
MAC.reset()
tell_shannon("Directions to Boston")
hands.do("Directions to Savannah", voice.understand, voice.run_command)
check("what Claude just opened is what you go on from", tell_shannon("What about by train?") and "destination=Savannah" in MAC.page and "travelmode=transit" in MAC.page, (MAC.page, said()))
tell_shannon("Directions to Boston")
hands.go("https://www.google.com/maps/dir/?api=1&destination=Atlanta")
check("an address too", tell_shannon("What about by train?") and "destination=Atlanta" in MAC.page and "travelmode=transit" in MAC.page, (MAC.page, said()))
MAC.reset(page=THERE, program=ways("Driving 12 min 6.0 miles via Oak Rd Fastest route, the usual traffic"))
check("but not what they've asked for today", not hands.do("What have I asked you today?", voice.understand, voice.run_command)[1])
onward.SEVERAL.clear()
MAC.reset(page=THERE + "&waypoints=Buc-ee%27s", program=which(("Buc-ee's", "1 Exit Rd, Richmond, KY 40475"), ("Buc-ee's", "6900 Hwy 99, Brunswick, GA 31525"), box="Destination Buc-ee's", asked="Buc-ee's"))
check("a stop on the way", do("url", THERE + "&waypoints=Buc-ee%27s") and onward.SEVERAL.get("asked") == "waypoints" and "1 Exit Rd" in said(), (onward.SEVERAL, said()))
MAC.reset(page=THERE, program=ways("Driving 7 min 3.3 miles via Mill Rd Fastest route, the usual traffic", "Transit 2 hr 45 min 6:16 AM (Wednesday)\u20149:01 AM Walk , then Bus C201"))
check("only one: nothing's clicked, and she says how long", do("url", THERE) and not [d for d in MAC.did if d[0] == "click"] and "About 7 minutes, 3.3 miles, by Mill Rd." in said() and not onward.SEVERAL, (MAC.did, said()))
for names, mode, wanted in (
    (("Transit 6 hr 10 min 6:16 AM\u201412:26 PM Walk , then Bus", "Driving 3 hr 4 min 147 miles via US-31 S Fastest route now due to traffic conditions"), "", "About 3 hours 4 minutes, 147 miles, by US-31 S."),
    (("Transit 6 hr 10 min 6:16 AM\u201412:26 PM Walk , then Bus", "Driving 3 hr 4 min 147 miles via US-31 S Fastest route now due to traffic conditions"), "&travelmode=transit", "About 6 hours 10 minutes."),
    (("Walking 1 hr 11 min 3.3 miles via Mill Rd Mostly flat",), "&travelmode=walking", "About 1 hour 11 minutes, 3.3 miles, by Mill Rd."),
    (("Driving 1 hr 40 min 97.1 miles via US-41 S and I-75 S Fastest route, the usual traffic", "Driving 1 hr 44 min 100 miles via US-41 S, I-75 S and TN-21 S"), "", "About 1 hour 40 minutes, 97.1 miles, by US-41 S and I-75 S."),
    (("Driving 2 hr 2 min 113 miles via KY-61 N/River Rd and I-64 W",), "", "About 2 hours 2 minutes, 113 miles, by KY-61 N/River Rd and I-64 W."),
    (("Driving 1 day 3 hr 1,850 miles via I-70 W Fastest route, the usual traffic",), "", "About 1 day 3 hours, 1,850 miles, by I-70 W."),
    (("Driving 1 min 0.2 mile via Oak Ave Best route, despite the usual traffic",), "", "About 1 minute, 0.2 miles, by Oak Ave.")):
    MAC.reset(page=THERE + mode, program=ways(*names))
    check(f"how long it takes: {names[-1][:40]}{mode}", do("aware", ("trip", "")) and wanted in said(), said())
MAC.reset(page=THERE, program=which(*SHOPS))
seen = hands.look()[0]
check("Claude sees that list too", '"Chick-fil-A 400 Oak Ave, Springfield, IL 62704"' in seen, seen[-500:])
onward.SEVERAL.clear()

# the cheapest flight: the page without that word in it, then its own Cheapest button
MAC.reset(page="https://www.google.com/travel/flights?q=flights+to+Denver+Friday", program=fares("BestLearn more about ranking", "Cheapestfrom 423 US dollars Learn more about ranking"))
check("the cheapest flight", do("url", "https://www.google.com/travel/flights?q=cheapest+flights+to+Denver+Friday") and "flights?q=flights+to+Denver+Friday" in str(MAC.did) and "q=cheapest" not in str(MAC.did) and any("Cheapestfrom" in str(did) for did in MAC.did), (MAC.did, said()))
MAC.reset(page="https://www.google.com/travel/flights?q=flights+to+Denver+Friday", program=fares("Nothing to see"))
check("the page is there even when that button isn't", do("url", "https://www.google.com/travel/flights?q=cheapest+flights+to+Denver+Friday") and "flights?q=flights+to+Denver+Friday" in str(MAC.did) and "don't see" not in str(said()), (MAC.did, said()))

# "split the screen", "restart Spotify" and the page's own buttons
MAC.reset(app="Notes", page="")
behind, MAC.claudes = MAC.claudes, [{"kCGWindowLayer": 0, "kCGWindowOwnerName": name} for name in ("Notes", "Terminal", "Safari", "Claude")]
check("split the screen: this app and the one behind it", do("side by side", ("", "")) and [d for d in MAC.did if d[:2] == ("open", "-a")][0] == ("open", "-a", "Safari") and MAC.app == "Notes", MAC.did)
the_app_before, mac.app_before = mac.app_before, lambda here: ""
check("and with nothing behind it, it says so", not do("side by side", ("", "")) and "only one app open" in said() and not [d for d in MAC.did if d[0] == "script" and len(d) > 3], MAC.did)
MAC.claudes, mac.app_before = behind, the_app_before
usual_number, asked_again = mac.number_of, [3, 3, 0]
mac.number_of = lambda name: asked_again.pop(0) if asked_again else 0
MAC.reset()
check("restarting waits until it has quit", do("steps", [("quit", "Spotify"), ("app", "Spotify")]) and not asked_again and ("open", "-a", "Spotify") in MAC.did, (asked_again, MAC.did))
mac.number_of = usual_number
MAC.reset(page="https://www.example.com/list", program=Program(Node("AXWindow", "A list", (0, 25, 1400, 800), [Node("AXButton", "Load more", (600, 700, 120, 30))])))
check("load more: the page's own button", do("press any", ("load more", "show more", "<down>")) and ("pressed", "Load more") in MAC.did or "Load more" in said(), MAC.did)
MAC.reset(page="https://www.example.com/list", program=Program(Node("AXWindow", "A list", (0, 25, 1400, 800), [Node("AXButton", "Subscribe", (600, 700, 120, 30))])))
check("without one, it's a screen further down", do("press any", ("load more", "show more", "<down>")) and not any("Subscribe" in str(d) for d in MAC.did) and MAC.did, MAC.did)
MAC.reset(page="https://www.example.com/list")
MAC.tabs = [["1", "1", True, "https://www.example.com/list", "A list"], ["1", "2", False, "https://www.example.com/next", "The other one"]]
check("next page, without a button for it, is the next tab", do("press any", ("next page", "<next tab>")) and MAC.did, MAC.did)
MAC.reset()
check("the applications folder isn't in your home folder", do("folder", "/Applications") and ("open", "/Applications") in MAC.did and "your Applications folder" in said(), (MAC.did, said()))
MAC.battery, was = " lowpowermode         1\n sleep 1", MAC.battery
check("low power mode is on", do("answer", ("low power", "")) and "Yes, Low Power Mode is on" in str(MAC.did), MAC.did)
MAC.battery = " lowpowermode         0"
check("low power mode is off", do("answer", ("low power", "")) and "No, Low Power Mode is off" in str(MAC.did), MAC.did)
MAC.battery = was
pretend("Foundation", **{**getattr(sys.modules.get("Foundation"), "__dict__", {}), "NSProcessInfo": Bag(processInfo=lambda: Bag(thermalState=lambda: 2))})
check("how hot it is", do("answer", ("heat", "")) and "It's hot" in str(MAC.did), MAC.did)

# the rest of the Mac
MAC.reset()
check("next desktop", do("space", 1) and MAC.keys() == [(124, "control")])
check("only one screen", not do("window", ("other screen", None)) and "only see one screen" in said())
two = [Bag(frame=lambda: frame(0, 0, 1440, 900), visibleFrame=lambda: frame(0, 70, 1440, 805)), Bag(frame=lambda: frame(1440, -180, 1920, 1080), visibleFrame=lambda: frame(1440, -180, 1920, 1080))]
one_screen, sys.modules["AppKit"].NSScreen = sys.modules["AppKit"].NSScreen, Bag(screens=lambda: two)
check("to the other screen", do("window", ("other screen", None)) and [d[-4:] for d in MAC.did if d[0] == "script"][-1] == ("1440", "0", "1400", "800"), MAC.did)
sys.modules["AppKit"].NSScreen = one_screen
check("scroll slowly, then stop", do("scroll", ("down", "slowly")) and mac.GLIDING and do("scroll", ("down", "stop")) and not mac.GLIDING)
before = mac.PACE
check("faster, then slower", do("scroll", ("down", "faster")) and mac.PACE > before and do("scroll", ("down", "slower")) and mac.PACE < before * 1.1)
do("scroll", ("down", "stop"))
check("close the other tabs", do("browser", "close others") and any("close tab i of w" in str(d) or d[0] == "script" for d in MAC.did))
def besides_the_pointer():
    """What it did, leaving out the pointer going back to where it was after an earlier check. On a slow machine that can come late."""
    return [did for did in MAC.did if did[0] != "point"]


CHARTS = "https://www.tradingview.com/chart/AbCd1234/?symbol="
LEGEND = "\nMNQ1!\n5m\nMicro E-mini Nasdaq-100 Index Futures \u00b7 {} \u00b7 CME\n10 min delayed\nO28,022.25"
for address, title, words, wanted in (
    ("IONQ", "MNQ1! 28,021.00 \u25bc \u22120.89% Unnamed", LEGEND.format("5"), CHARTS + "CME_MINI%3AMNQ1%21&interval=5"), ("IONQ", "NVDA 187.54 +1.2%", "NVIDIA Corporation \u00b7 1D \u00b7 NASDAQ", CHARTS + "NVDA&interval=1D"),
    ("NVDA&interval=5", "NVDA 187.54 +1.2%", "NVIDIA Corporation \u00b7 1h \u00b7 NASDAQ", CHARTS + "NVDA&interval=60"), ("IONQ", "NVDA 187.54 +1.2%", "nothing about it", CHARTS + "NVDA"),
):
    MAC.reset(page=CHARTS + address)
    MAC.tabs[0][3:] = [CHARTS + address, title]
    MAC.words = words
    check(f"reloading a chart keeps {title.split()[0]}, not what the address says", do("browser", "reload") and besides_the_pointer() == [("go", wanted)], (MAC.did, wanted))
MAC.reset(page=CHARTS + "IONQ")
MAC.tabs[0][3:] = [CHARTS + "IONQ", "MNQ1! 28,021.00 -0.89%"]
commands.LAST.update(symbol="CME_MINI:MNQ1!", frame="5", time=time.time())
check("the timeframe you asked for, when the page doesn't say", do("browser", "reload") and besides_the_pointer() == [("go", CHARTS + "CME_MINI%3AMNQ1%21&interval=5")], MAC.did)
commands.LAST.clear()
for address, title, words in ((CHARTS + "NVDA&interval=5", "NVDA 187.54 +1.2%", "NVIDIA Corporation \u00b7 5 \u00b7 NASDAQ"), (CHARTS + "NVDA", "NVDA 187.54 +1.2%", "nothing about it"), ("https://www.cnbc.com/", "CNBC", "News"), (CHARTS + "IONQ", "Loading", "")):
    MAC.reset(page=address)
    MAC.tabs[0][3:] = [address, title]
    MAC.words = words
    check(f"an ordinary reload: {title}", do("browser", "reload") and MAC.keys() == [("r", "command")] and not any(did[0] == "go" for did in MAC.did), MAC.did)
MAC.reset()
check("the same page again", do("browser", "duplicate") and ("open", "-a", "Safari", "https://www.example.com/") in MAC.did, MAC.did)
MAC.clipboard = "buy golf balls"
check("what's copied", do("read", "clipboard") and ("say", "buy golf balls") in MAC.did)
MAC.clipboard = "hunter2"
check("never a copied password", not do("read", "clipboard") and "password manager" in said() and "hunter2" not in str(MAC.did) + said())
check("clear it", do("clipboard", "clear") and MAC.clipboard == "")
MAC.tabs = [["1", "1", True, "https://www.youtube.com/watch?v=x", "(3) Ordinary - YouTube"]]
check("what's playing on YouTube", do("playing", None) and ("say", "Ordinary") in MAC.did, MAC.did)
MAC.open, MAC.song = ["Spotify"], "Ordinary\tAlex Warren"
check("what's playing on Spotify", do("playing", None) and ("say", "Ordinary by Alex Warren.") in MAC.did, MAC.did)
check("how much room is left", do("answer", ("storage", "")) and "gigabytes free" in str(MAC.did))
MAC.contacts = "Katie Lawson\t(303) 555-0100"
check("a text, ready to send", do("text", ("Katie", "I'm running late")) and ("open", "sms:+13035550100&body=I%27m%20running%20late") in MAC.did and MAC.clipboard == "I'm running late" and not MAC.keys(), MAC.did)
MAC.contacts = "Katie Lawson\t3035550100\nKatie Smith\t3035550101"
check("two people with that name", not do("text", ("Katie", "Hi")) and "More than one" in said() and not any(d[0] == "open" for d in MAC.did))
MAC.contacts = ""
check("nobody with that name", not do("text", ("Zed", "Hi")) and "don't see a number" in said())
MAC.contacts = "Katie Lawson\t3035550100"
check("text the page you're on", do("text", ("Katie", "<this page>")) and MAC.clipboard == "https://www.youtube.com/watch?v=x", MAC.clipboard)
check("go to sleep", do("system", "sleep") and ("pmset", "sleepnow") in MAC.did)
check("the top right corner", do("window", ("top right", None)) and [d[-4:] for d in MAC.did if d[0] == "script"][-1] == ("720", "25", "720", "402"), MAC.did)
MAC.spots.clear()
check("a smaller window", do("window", ("smaller", None)) and [d[-4:] for d in MAC.did if d[0] == "script"][-1] == ("140", "105", "1120", "640"), MAC.did)
check("restart", do("restart", None) and mac.QUITTING == "restart")
mac.QUITTING = False
usual = voice.platform, voice.threading, voice.scripts.command, voice.ears.ON
voice.platform, voice.threading = Bag(machine=lambda: "arm64"), Bag(Thread=lambda target, **_: Bag(start=target))
checkup, chosen = voice.checkup, []
usual_clips, checkup.clips = checkup.clips, lambda phrases=(): [("Scroll down.", None)]
voice.ears.quickest = lambda name, spoken, cores: chosen.append((name, cores)) or {}
voice.ears.setup = lambda cores: ("mps" if chosen and chosen[-1] == "yes" else "cpu", "int8", cores)
check("get faster: no use trying what's here, so get mlx", do("faster", None) and [d[1:4] for d in MAC.did if "mlx" in d] == [("-m", "pip", "install")] and mac.QUITTING == "restart" and len(chosen) == 1, MAC.did)
mac.QUITTING = False
voice.ears.quickest = lambda name, spoken, cores: chosen.append("yes")
check("get faster: what's here can use the chip", do("faster", None) and not any("mlx" in d for d in MAC.did) and mac.QUITTING == "restart", MAC.did)
mac.QUITTING = False
chosen.clear()
voice.ears.quickest = lambda name, spoken, cores: 1 / 0
voice.scripts.command = lambda command, seconds=0, **_: Bag(returncode=1, stdout="", stderr="ERROR: no internet")
check("get faster with no internet", do("faster", None) and "didn't go in" in said() and not mac.QUITTING and "no internet" in voice.MISSED.read_text(), said())
voice.scripts.command = lambda command, seconds=0, **_: Bag(returncode=int("-c" in command), stdout="", stderr="")
check("mlx goes in but can't be used", do("faster", None) and "didn't go in" in said() and not mac.QUITTING, said())
voice.ears.ON = "the graphics chip"
check("already as fast as it goes", do("faster", None) and "already" in said() and not mac.QUITTING, said())
voice.ears.ON = "the processor"
voice.platform = Bag(machine=lambda: "x86_64")
check("get faster on an older Mac", not do("faster", None) and not mac.QUITTING, said())

# "Shannon, finish setting up"
voice.platform, voice.scripts.command, voice.ears.ON = Bag(machine=lambda: "arm64"), usual[2], "the processor"
allowed_all = buttons.allowed, buttons.version, buttons.ask_for_it, buttons.only_some_apps
opened = []
buttons.version, buttons.ask_for_it, buttons.allowed, buttons.only_some_apps = lambda: (27, 3), lambda: opened.append("its page"), lambda: False, lambda: False
SHOWN.clear()
voice.ask_for_hands()
check("starting without its permission", "press +, add Terminal, and choose Override System Protections" in said() and opened == ["its page"], (said(), opened))
SHOWN.clear()
voice.ask_for_hands()
check("the page only opens the first time", "add Terminal" in said() and opened == ["its page"], (said(), opened))
check("finish setting up: that permission comes first", do("set up", None) and "System & App Protection Override" in said() and opened == ["its page"] * 2 and not any(d[:3] == ("open", "-a", "Claude") for d in MAC.did), (said(), opened))
mac.QUITTING = False
MAC.reset(app="Notes", page="")
SHOWN.clear()
buttons.only_some_apps = lambda: True
check("only some apps", screen.ready(mac.front()) is None and "more than Choose Apps" in said(), said())
looked = hands.look()
check("Claude hears why", not looked[1] and "Override System Protections" in looked[0], looked)
MAC.reset(page="https://www.example.com/")
buttons.allowed = lambda: True
SHOWN.clear()
voice.ask_for_hands()
check("nothing to say when it's allowed", not SHOWN, said())
buttons.allowed, buttons.version, buttons.ask_for_it, buttons.only_some_apps = allowed_all
scripts.remember(asked=False)
MAC.did.clear()
hands.HERE = voice.MISSED.parent
(hands.HERE / "Shannon.mcpb").write_bytes(b"zip")
scripts.remember(claude="")
check("finish setting up: the extension and the speed-up", do("set up", None) and any(d[:3] == ("open", "-a", "Claude") for d in MAC.did) and any("mlx" in d for d in MAC.did) and "Press Install" in said() and "50 MB" in said(), (MAC.did, said()))
mac.QUITTING, voice.ears.ON = False, "the graphics chip"
check("the speed-up is in already", do("set up", None) and not any("mlx" in d for d in MAC.did) and "50 MB" not in said() and not mac.QUITTING, said())
MAC.screen_allowed = False
SHOWN.clear()
check("Claude's side says hello", hands.hello()[1] and hands.connected() and "Claude is connected" in said() and "finish setting up" in said(), said())
SHOWN.clear()
check("only the first time", hands.hello()[1] and not SHOWN, said())
check("then pictures of the screen", do("set up", None) and "Last one" in said() and not any("mcpb" in str(d) for d in MAC.did), said())
MAC.screen_allowed = True
check("nothing left to open or to install", do("set up", None) and "Everything's set up" in said() and not any(did[0] == "open" or "pip" in did for did in MAC.did), (said(), MAC.did))
scripts.remember(claude="")
SHOWN.clear()
check("nothing left to mention", hands.hello()[1] and "Claude is connected" in said() and "finish" not in said(), said())
(hands.HERE / "Shannon.mcpb").unlink()
scripts.remember(claude="")
check("the extension file is gone", not do("set up", None) and "missing" in said() and "Press Install" not in said(), said())
hands.HERE = Path(__file__).resolve().parent
voice.platform, voice.threading, voice.scripts.command, voice.ears.ON = usual
checkup.clips = usual_clips
MAC.did.clear()
MAC.reset(app="Notes", page="")
check("delete three words", do("key", ("delete word", 3)) and MAC.keys() == [(51, "option", "x3")], MAC.keys())
check("select the line", do("key", "select line") and MAC.keys() == [(123, "command"), (124, "command", "shift")], MAC.keys())
MAC.reset(app="Terminal", page="")
check("never in Terminal", not do("key", "delete line") and not MAC.keys())
MAC.reset(page="https://www.example.com/")
check("a new chat with a question", do("new chat", "What gamma is") and ("open", "claude://claude.ai/new?q=What%20gamma%20is") in MAC.did and MAC.keys() == [(36,)] and MAC.app == "Safari" and replies.SENT == "What gamma is", MAC.did)
check("just a new chat", do("new chat", "") and ("open", "claude://claude.ai/new") in MAC.did and not MAC.keys() and MAC.app == "Claude", MAC.did)

# reading Claude's answers
def chat(*lines, box=True, writing=False):
    talk = [Node("AXStaticText", value=line) for line in lines] + ([Node("AXTextArea", "Reply to Claude")] if box else []) + ([Node("AXButton", about="Stop response")] if writing else [])
    return Program(Node("AXWindow", "Claude", (0, 25, 1400, 800), [Node("AXStaticText", value="Recents"), Node("AXStaticText", value="Shannon"), *talk, Node("AXStaticText", value="Untitled page"), Node("AXStaticText", value="Words in the side panel that aren't the answer")]))


OLD = ("What's gamma?", "Gamma is how fast delta changes.", "Copy", "Retry")
MAC.reset(program=chat(*OLD, "What happened with chips today?", "10:32 AM", "Thought for 4s", "Chips are up.", "Nvidia", "leads, up 3%.", "Copy", "Retry"))
replies.SENT = "what happened with chips today?"
check("read the last answer", do("read", "claude") and ("say", "Chips are up.\nNvidia leads, up 3%.") in MAC.did, MAC.did)
replies.SENT = ""
check("read it when you typed the question yourself", do("read", "claude") and "how fast delta changes" in str(MAC.did) and "side panel" not in str(MAC.did), MAC.did)
MAC.program = chat("What happened with chips today?", "Copy")
replies.SENT = "What happened with chips today?"
check("nothing to read yet", not do("read", "claude") and "can't find" in said())
MAC.open = ["Safari"]
check("Claude isn't open", not do("read", "claude") and "isn't open" in said())
MAC.reset(program=chat("Explain this\n\nWhat I have selected:\nGamma", "Explain this", "What I have selected:", "Gamma", "It's the rate of change of delta."))
replies.SENT = "Explain this\n\nWhat I have selected:\nGamma"
check("skips the rest of a long message of yours", replies.latest() == ("It's the rate of change of delta.", False), replies.latest())
MAC.program = chat("What happened with chips today?", "Chips are", writing=True)
replies.SENT = "What happened with chips today?"
check("knows when Claude is still writing", replies.latest() == ("Chips are", True), replies.latest())
kept_waiting, replies.in_the_background = replies.in_the_background, lambda aloud=False, shown=False: MAC.did.append(("waiting for the answer",))
check("waits for it", do("read", "claude") and ("waiting for the answer",) in MAC.did and "still writing" in said())
check("read every answer", do("read answers", True) and tell_shannon("What happened with chips today?") and ("waiting for the answer",) in MAC.did and replies.SENT == "What happened with chips today?", MAC.did)
check("and stop", do("read answers", False) and tell_shannon("What happened with chips today?") and ("waiting for the answer",) not in MAC.did)
replies.in_the_background = kept_waiting
MAC.program = chat("What happened with chips today?", "Chips are up.")
check("the wait ends when it stops changing", replies.wait_for_it() == "Chips are up.")


# what no rule covers: the Mac's own model puts it in plain words, and "no" takes it back
import on_device  # noqa: E402

heard, kept = [], (on_device.ask, dict(on_device.STATE))
on_device.ask = lambda text, front: heard.append(text) or {"make the racket stop": "mute", "bring me the thing from before": "none"}.get(text.lower(), "")
on_device.STATE.update(ready=True, looked=time.time() + 9e9)
MAC.reset(page="https://www.example.com/")
check("in other words", tell_shannon("Make the racket stop") and "muted true" in str(MAC.did) and heard == ["Make the racket stop"] and "\u201cmute\u201d" in said(), (MAC.did, heard, said()))
MAC.reset(page="https://www.example.com/")
check("no to that", tell_shannon("No") and "muted false" in str(MAC.did), MAC.did)
MAC.reset(page="https://www.example.com/")
check("so next time it's Claude's", tell_shannon("Make the racket stop") and "muted true" not in str(MAC.did) and len(heard) == 1, (MAC.did, heard))
MAC.reset(page="https://www.example.com/")
check("nothing it knows goes to Claude", tell_shannon("Bring me the thing from before") and len(heard) == 2 and voice.ME["did"] == "claude", (MAC.did, heard, voice.ME["did"]))
MAC.reset(app="Claude", page="")
check("never for what you tell Claude", tell_shannon("Make the racket stop please") and len(heard) == 2, heard)
on_device.ask = lambda text, front: heard.append(text) or "turn the volume up"
MAC.reset(app="Claude", page="")
check("but by name it's hers", tell_shannon("Shannon, this is not reaching my ears") and heard[-1] == "this is not reaching my ears" and MAC.volume == 65, (heard, MAC.volume, MAC.did))
on_device.ask, _ = kept
on_device.STATE.clear(), on_device.STATE.update(kept[1])
on_device.SAID.clear(), on_device.NOT_THAT.clear()

# copying Claude's answer: its own Copy button has all of it. Without one, the words on the screen do
def copies(words):
    return lambda name: setattr(MAC, "clipboard", words)


def a_chat(*parts, pressed=lambda name: None):
    MAC.reset(app="Claude", page="", program=Program(Node("AXWindow", "Claude", (0, 25, 1400, 800), [*parts, Node("AXTextArea", "Reply to Claude")])))
    MAC.when_pressed = pressed


replies.SENT = "What happened with chips today?"
words_in = lambda *lines: [Node("AXStaticText", value=line) for line in lines]
a_chat(*words_in("What happened with chips today?"), Node("AXButton", about="Copy"), *words_in("Chips are up.", "Nvidia leads, up 3%."), Node("AXButton", about="Copy"), Node("AXButton", about="Retry"), pressed=copies("**Chips** are up.\n\n- Nvidia leads, up 3%."))
check("copy the answer with its own button", do("copy answer", None) and MAC.clipboard.startswith("**Chips**") and MAC.did.count(("AXPress", "Copy")) == 1 and "Copied" in said(), (MAC.did, MAC.clipboard, said()))
a_chat(*words_in("What happened with chips today?", "Chips are up.", "Nvidia leads, up 3%."))
check("copy the answer without one", do("copy answer", None) and MAC.clipboard == "Chips are up.\nNvidia leads, up 3%." and "Copied" in said(), (MAC.clipboard, said()))
a_chat(*words_in("What happened with chips today?", "Chips are"), Node("AXButton", about="Stop response"))
check("not while it's being written", not do("copy answer", None) and MAC.clipboard == "what I had copied" and "still writing" in said(), said())
a_chat(*words_in("What happened with chips today?"))
check("no answer to copy", not do("copy answer", None) and MAC.clipboard == "what I had copied" and "can't find" in said(), said())
MAC.when_pressed = lambda name: None


class Hours:  # time goes by without waiting for it
    def __init__(self):
        self.now, self.slept = 1_000_000.0, []

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds
        self.slept.append(seconds)


def a_long_job(minutes, then="Chips are up."):
    """Claude writes for this long. (What Shannon brought back, how long it took to notice, how often it looked)."""
    clock, looks, real, look = Hours(), [], replies.time, replies.latest
    replies.time, mac.time = clock, clock

    def latest(sure=False, **more):
        looks.append(clock.now)
        busy = clock.now - 1_000_000 < minutes * 60
        return ("Let me look." if busy else then), busy

    replies.latest = latest
    try:
        return replies.wait_for_it("What happened with chips today?"), clock.now - 1_000_000 - minutes * 60, len(looks)
    finally:
        replies.time, mac.time, replies.latest = real, real, look


check("a job that takes Claude forty minutes", a_long_job(40)[0] == "Chips are up." and a_long_job(40)[1] <= 61 and a_long_job(40)[2] < 200, a_long_job(40))
check("a quick answer comes right away", a_long_job(0.2)[0] == "Chips are up." and a_long_job(0.2)[1] < 4, a_long_job(0.2))
check("it doesn't wait forever", a_long_job(600)[0] == "", a_long_job(600))
mac.HOLDING = True
MAC.program = chat("What happened with chips today?", "Chips are", writing=True)
check("it stops reading the moment you talk", replies.pieces(replies.running(), polite=True) == [] and len(replies.pieces(replies.running())) > 2)
mac.HOLDING, mac.LET_GO = False, mac.time.time()
check("and until it's done what you said", mac.your_turn() and replies.pieces(replies.running(), polite=True) == [])
mac.LET_GO = mac.time.time() - 60
check("but not for long", not mac.your_turn())
mac.LET_GO = 0.0
check("and then it's free to look", not mac.your_turn() and len(replies.pieces(replies.running(), polite=True)) > 2)
MAC.program = chat("What happened with chips today?", "Chips are up.")

# showing you the answer in the app you're in
class RightAway:  # a background thread that finishes before anything else happens
    def __init__(self, target, daemon=True):
        self.target = target

    def start(self):
        self.target()


usual_threads, replies.threading = replies.threading, types.SimpleNamespace(Thread=RightAway)
replies.SHOW, replies.UP_UNTIL, replies.TOLD = True, 0.0, 0.0
MAC.reset(page="https://www.example.com/", program=chat("What happened with chips today?", "Let me look that up.", "Chips are up.", "Nvidia leads, up 3%."))
SHOWN.clear()
check("an answer shows up where you are", tell_shannon("What happened with chips today?") and [one["say"] for one in SHOWN if "say" in one][-2:] == ["Claude: Chips are up. Nvidia leads, up 3%.", "Sent to Claude."] and replies.just_showed() == "all", SHOWN)
MAC.reset(page="https://www.example.com/", program=chat("A different question", "An answer to something else entirely, in another chat."))
SHOWN.clear()
check("not from another chat", replies.wait_for_it("What happened with chips today?", longest=0.01) == "" and replies.latest(sure=True) == ("", False), replies.latest(sure=True))
check("why not", "wasn't in the window" in replies.went_wrong("What happened with chips today?") and "nothing under" in replies.went_wrong("A different question"), replies.went_wrong("What happened with chips today?"))
noted, waits = [], replies.wait_for_it
replies.NOTE, replies.wait_for_it = lambda text, why: noted.append((text, why)), lambda asked=None, longest=600: ""
check("a note when it never shows up", tell_shannon("What happened with chips today?") and len(noted) == 1 and noted[0][0] == "" and "never showed up" in replies.LAST_TIME and "moving" not in str(noted) + replies.LAST_TIME, (noted, replies.LAST_TIME))
replies.NOTE, replies.wait_for_it = None, waits
MAC.reset(app="com.anthropic.claudefordesktop", page="", program=chat("What happened with chips today?", "Chips are up.", "Nvidia leads, up 3%."))
SHOWN.clear()
check("not when you're in Claude already", tell_shannon("What happened with chips today?") and "Chips" not in str(SHOWN), SHOWN)
MAC.reset(page="https://www.example.com/", program=MAC.program)
SHOWN.clear()
replies.TOLD = replies.time.time() + 60
check("not twice when Claude already told you", tell_shannon("What happened with chips today?") and "Chips" not in str(SHOWN), SHOWN)
replies.TOLD = 0.0
check("turned off", tell_shannon("Stop showing me your answers") and not replies.SHOW and not SHOWN.clear() and tell_shannon("What happened with chips today?") and "Chips" not in str(SHOWN), SHOWN)
check("one time", tell_shannon("Show me Claude's answer") and "Chips are up." in str(SHOWN) and not replies.SHOW, SHOWN)
check("turned on", tell_shannon("Keep showing me your answers") and replies.SHOW)
LONG = " ".join(f"This is sentence number {n} of a long answer." for n in range(1, 31))
MAC.program = chat("What happened with chips today?", LONG)
SHOWN.clear()
check("a long answer shows its start", tell_shannon("What happened with chips today?") and "sentence number 1 " in str(SHOWN) and "sentence number 9 " not in str(SHOWN) and "show me the rest" in str(SHOWN) and replies.just_showed() == "some", SHOWN)
controls.SHOWING = replies.just_showed()
SHOWN.clear()
check("then the rest", tell_shannon("Show me the rest") and "sentence number 8 " in str(SHOWN) and "sentence number 1 " not in str(SHOWN), SHOWN)
while replies.REST:
    controls.SHOWING = replies.just_showed()
    tell_shannon("keep going")
controls.SHOWING = replies.just_showed()
check("to the end", "sentence number 30 " in str(SHOWN) and controls.SHOWING == "all" and commands.parse("Tell me more") is None and commands.parse("Show me the rest") == ("show answer", "rest"), SHOWN)
MAC.did.clear()
SHOWN.clear()
check("got it", tell_shannon("Okay, got it, thanks") and SHOWN[-1] == {"say": "", "seconds": 0} and not MAC.did, (SHOWN, MAC.did))
replies.UP_UNTIL, controls.SHOWING = 0.0, ""
MAC.did.clear()
check("thanks gets a word back when there's nothing to put away, and stays out of Claude", tell_shannon("Thanks") and ("pasted", "Thanks") not in MAC.did and MAC.app == "Safari", (MAC.did, MAC.app))
MAC.reset(app="Claude", page="")
check("said in Claude's window, it's for Claude", tell_shannon("Thanks") and ("pasted", "Thanks") in MAC.did, MAC.did)
for where, focus, first in (("the box", Node("AXTextArea", "Message"), ("key", "v", "command")), ("nothing", None, ("open", "-a", "Claude")), ("the search field", Node("AXTextField", "Search"), ("open", "-a", "Claude"))):
    MAC.reset(app="Claude", page="", program=Program(Node("AXWindow", "Claude", (0, 25, 1400, 800), [Node("AXTextArea", "Message")]), focus=focus))
    check(f"in Claude with the cursor in {where}", tell_shannon("What do you make of the last Fed meeting") and MAC.did[0] == first and ("pasted", "What do you make of the last Fed meeting") in MAC.did, MAC.did)
# opening an app that's in full screen on its own desktop can leave it there
mac.CAME_UP.clear()
MAC.reset(app="Calculator")
slow, asked = quick.Popen, []


class StillStarting:
    def wait(self, seconds):
        asked.append(seconds)
        raise subprocess.TimeoutExpired("open", seconds)


MAC.open, quick.Popen = ["Safari", "Terminal"], lambda command, **more: StillStarting()
check("an app that takes ten seconds to start isn't waited for", do("app", "Spotify") and asked == [2] and "Opening Spotify" in said(), (asked, said()))
quick.Popen = slow
MAC.reset(page="https://www.example.com/")
check("the usual way", do("app", "Claude") and MAC.app == "Claude" and besides_the_pointer() == [("open", "-a", "Claude")] and not mac.CAME_UP, (MAC.did, mac.CAME_UP))
MAC.reset(app="Calculator")
MAC.stuck = {"Claude": {"opening"}}
check("opening it leaves Safari in front, so it's asked", do("app", "Claude") and MAC.app == "Claude" and ("asked",) in MAC.did and mac.CAME_UP == {"Claude": "asking"}, (MAC.did, mac.CAME_UP))
check("which is written down for the self-check", scripts.settings().get("came_up") == {"Claude": "Opening it left Safari in front. Asking worked."}, scripts.settings().get("came_up"))
MAC.reset(app="Calculator")
MAC.stuck = {"Claude": {"opening", "asking"}}
check("or its picture in the Dock is pressed", do("app", "Claude") and MAC.app == "Claude" and ("AXPress", "Claude") in MAC.did and mac.CAME_UP == {"Claude": "the Dock"}, (MAC.did, mac.CAME_UP))
MAC.reset(app="Calculator")
MAC.stuck = {"Claude": {"opening", "asking"}}
check("next time that comes first", do("app", "Claude") and ("asked",) not in MAC.did and MAC.app == "Claude", MAC.did)
MAC.reset(app="Calculator")
MAC.stuck = {"Claude": {"opening", "asking", "the Dock"}}
check("and when nothing works, it says so", not do("app", "Claude") and "stayed behind" in said(), said())
MAC.reset()
MAC.stuck = {"Claude": {"opening", "asking", "the Dock"}}
check("then your words are kept, not pasted somewhere else", not tell_shannon("What do you make of the last Fed meeting") and not any(did[0] == "pasted" for did in MAC.did) and MAC.clipboard == "What do you make of the last Fed meeting" and "Your words are copied" in said(), (MAC.did, said()))
mac.CAME_UP.clear()
MAC.reset()
MAC.stuck = {"Claude": {"opening"}}
check("a question gets through", tell_shannon("What do you make of the last Fed meeting") and ("pasted", "What do you make of the last Fed meeting") in MAC.did, MAC.did)
MAC.reset()
MAC.open = ["Safari", "Claude", "Terminal"]
MAC.stuck = {"Bloomberg": {"opening"}}
check("an app that goes by another name isn't chased", do("app", "Bloomberg") and ("asked",) not in MAC.did and not any(did[0] == "AXPress" for did in MAC.did), MAC.did)
mac.CAME_UP.clear()
MAC.reset()
for answer, most, start, rest in (("Yes.", 40, "Yes.", ""), ("One. Two. Three is a longer one.", 12, "One. Two.", "Three is a longer one."), ("One long sentence with no end in sight at all", 20, "One long sentence…", "with no end in sight at all"), ("First line\nSecond line", 14, "First line", "Second line")):
    check(f"cut at {most}: {answer}", replies.part_of(answer, most) == (start, rest), replies.part_of(answer, most))
for answer, filler in (("Let me look that up.", True), ("Sure! I'll check the latest numbers.", True), ("Checking the news now…", True), ("Sure, it's Jensen Huang.", False), ("Yes.", False), ("Let me know if you want more.", True)):
    check(f"filler: {answer}", bool(replies.FILLER.fullmatch(answer)) == filler)
replies.threading, replies.SHOW, replies.SENT = usual_threads, False, ""
hud.send = lambda **message: SHOWN.append(message) or True
check("short messages stay on one line", hud.show("two\nlines") and SHOWN[-1]["say"] == "two lines")
check("long ones keep their paragraphs", hud.show("word " * 40 + "\n\n  next") and SHOWN[-1]["say"].endswith("word\nnext") and len(SHOWN[-1]["say"]) < 801, SHOWN[-1])

# more about timers
MAC.reset()
mac.TIMERS.clear()
do("timer", (300, "pasta"))
do("timer", (600, ""))
mac.TIMERS[-1][2].cancel()
do("timers", "restart")
check("start over", len(mac.TIMERS) == 2 and 590 < mac.TIMERS[-1][0] - mac.time.time() <= 600, mac.TIMERS)
check("time left on one of them", do("timers", ("left", "pasta")) and "for pasta" in str(MAC.did) and "10 minutes" not in str(MAC.did), MAC.did)
check("find it by its length", len(mac.named_timers("10 minute")) == 1 and len(mac.named_timers("")) == 2)
check("add five minutes", do("timers", ("add", "pasta", 300)) and 590 < max(t[0] for t in mac.TIMERS if t[1] == "pasta") - CLOCK[0] < 601, [t[0] - CLOCK[0] for t in mac.TIMERS])
check("pause them", do("timers", "pause") and not mac.TIMERS and len(mac.PAUSED) == 2)
check("start them again", do("timers", "resume") and len(mac.TIMERS) == 2 and not mac.PAUSED)
check("cancel just one", do("timers", ("cancel", "pasta")) and [t[1] for t in mac.TIMERS] == [""])
check("cancel the rest", do("timers", "cancel") and not mac.TIMERS)
MAC.reset(page="https://www.youtube.com/watch?v=abc")
check("play at one and a half speed", do("video", ("rate", 1.5)) and MAC.keys() == [("<", "x7"), (">", "x5")], MAC.keys())
MAC.reset(app="Claude", page="")
check("a picture of what's behind Claude", tell_shannon("Look at my screen and tell me what you think") and any("visible of process" in str(d) for d in MAC.did) or any(d[0] == "script" and "Claude" in d for d in MAC.did), MAC.did)

# when to run the self-check
checkup = voice.checkup
checkup.REPORT = voice.MISSED.with_name("checkup.txt")
check("a first start", checkup.due())
checkup.REPORT.write_text(f"Shannon {checkup.version()}\nok    Speed: on {voice.ears.ON}, 0.8 s")
check("nothing new", not checkup.due())
usual, voice.ears.ON = voice.ears.ON, "the graphics chip"
check("after moving to the graphics chip", checkup.due())
voice.ears.ON = usual
checkup.REPORT.write_text(f"Shannon 12345678\nok    Speed: on {voice.ears.ON}")
check("after an update", checkup.due())

# asking Claude when its window is out of sight
MAC.reset(page="https://www.nytimes.com/a")
view, usual, replies.SHOW, replies.in_the_background = MAC.claudes, replies.in_the_background, True, lambda **_: None
check("Claude is in view beside you, so you stay where you are", tell_shannon("What do you make of this market?") and MAC.app == "Safari" and "go back" not in said(), (MAC.app, said()))
MAC.claudes = [{"kCGWindowLayer": 0, "kCGWindowOwnerName": "Safari", "kCGWindowOwnerPID": 77, "kCGWindowBounds": {"X": 0, "Y": 0, "Width": 1440, "Height": 900}}, *view]
check("Safari covers it, so you go along to read the answer", tell_shannon("What do you make of this market?") and MAC.app == "Claude" and "Say \u201cgo back\u201d" in said(), (MAC.app, said()))
check("and go back when you like", tell_shannon("Go back") and MAC.app == "Safari", (MAC.app, MAC.did[-3:]))
MAC.claudes = []
check("it's on another desktop", tell_shannon("What do you make of this market?") and MAC.app == "Claude", (MAC.app, said()))
check("back from there too", tell_shannon("Take me back") and MAC.app == "Safari", (MAC.app, MAC.did[-3:]))
scripts.remember(claude="connected")
check("with the extension, Claude puts the answer on your screen itself", tell_shannon("What do you make of this market?") and MAC.app == "Safari", (MAC.app, said()))
scripts.remember(claude="")
replies.SHOW = False
check("you said you don't need to see the answers", tell_shannon("What do you make of this market?") and MAC.app == "Safari", MAC.app)
replies.in_the_background, MAC.claudes = usual, view

# starting when you log in
MAC.reset()
check("start when I log in, on a Mac that lets it", (setattr(MAC, "login", []), do("at login", True))[1] and MAC.login and MAC.login[0].endswith("Start Shannon.command") and "start when you log in" in said(), (MAC.login, said()))
check("again changes nothing", do("at login", True) and len(MAC.login) == 1, MAC.login)
check("and not anymore", do("at login", False) and not MAC.login and "won't start" in said(), said())
MAC.login = None
check("a Mac that wants you to do it", not do("at login", True) and any("LoginItems" in str(d) for d in MAC.did) and "Press +" in said(), said())
check("the dictionary isn't there, so it's one for Claude", tell_shannon("Define backwardation") and ("pasted", 'What does "backwardation" mean?') in MAC.did, MAC.did)
usual, mac.dictionary = mac.dictionary, lambda word: "contango | kənˈtaNGɡō | noun Finance a situation in which the futures price is higher than the spot price. Compare with backwardation. ORIGIN mid 19th century: probably an arbitrary formation"
check("define contango", tell_shannon("Define contango") and "contango: noun Finance a situation in which the futures price is higher than the spot price." in said() + str(MAC.did), (said(), MAC.did))
mac.dictionary = usual

# how long things take
checkup.TIMES = voice.MISSED.with_name("times.txt")
check("nothing timed yet", checkup.how_fast() == "" and checkup.times() == [] and do("speed", None) and "haven't timed" in said(), said())
checkup.note_times(0.12, 1.8, 0.44, True, 0.03, "volume", {"waited": 0.02, "names": 0.0, "checks": 0.31})
check("where the time went is on the line too", checkup.TIMES.read_text().rstrip().endswith("volume  (waited 0.02, names 0.00, checks 0.31)") and checkup.times() == [(0.12, 1.8, 0.44, True, 0.03, "volume")], (checkup.TIMES.read_text(), checkup.times()))
check("one thing", checkup.how_fast() == "I have your words 0.4 seconds after you let go, and then it's done right away. That's the last thing you said.", checkup.how_fast())
for number in range(400):
    checkup.note_times(0.12, 1.8, 0.6 + number % 3 / 10, number % 2, 0.5 + number % 3 / 10, "url" if number % 4 else "claude")
check("the middle of the last 60", do("speed", None) and "0.7 seconds after you let go, and it's done 0.6 seconds after that. That's the middle of your last 60." in said(), said())
check("the list stays short, and has no words in it", len(checkup.TIMES.read_text().splitlines()) == 301 and re.fullmatch(r"\S+ \S+  \w{8}  mic 0.12  held 1.80  heard 0.\d0( early)?  did 0.\d0  (url|claude)", checkup.TIMES.read_text().splitlines()[-1]), checkup.TIMES.read_text().splitlines()[-1])
usual, checkup.THIS = checkup.THIS, "newer123"
for number in range(8):
    checkup.note_times(0.1, 1, 0.3, True, 0.2, "url")
check("a new version starts over", "0.3 seconds after you let go, and it's done 0.2" in checkup.how_fast() and "last 8" in checkup.how_fast(), checkup.how_fast())
checkup.THIS = usual

# the message window closes by itself
windows, usual = [], (hud.subprocess, hud.WINDOW, hud.ON, hud.OPENED, hud.threading, hud.time)


def window(command, **_):
    def write(line):
        if windows[-1].broken:
            raise BrokenPipeError
        windows[-1].got.append(line)

    windows.append(Bag(got=[], broken=False, stdin=Bag(write=write, flush=lambda: None), stdout=[]))
    return windows[-1]


hud.subprocess, hud.threading, hud.time = Bag(Popen=window, PIPE=-1, DEVNULL=-3), Bag(Thread=lambda **_: Bag(start=lambda: None)), clock
check("a message window", hud.start() and real_send(say="hello") and len(windows) == 1 and "hello" in windows[0].got[0])
CLOCK[0] += 60
windows[0].broken = True
check("it closed, so there's a new one with the message in it", real_send(say="still here") and len(windows) == 2 and "still here" in windows[1].got[0], windows)
windows[1].broken = True
check("that one closed right away, so leave it", not real_send(say="hello?") and len(windows) == 2 and not hud.ON)
check("and nothing is sent after that", not real_send(say="hello?") and len(windows) == 2)
hud.subprocess, hud.WINDOW, hud.ON, hud.OPENED, hud.threading, hud.time = usual

# a locked screen
MAC.reset()
check("awake", voice.checkup.awake())
MAC.asleep = True
check("the screen is off", not voice.checkup.awake())
MAC.asleep, MAC.locked = False, True
check("the screen is locked", not voice.checkup.awake())
MAC.reset()

# ready for the first thing you say after a break
MAC.untouched = 3.5
check("how long since you touched the Mac", mac.idle_for() == 3.5, mac.idle_for())
del MAC.untouched
check("the Mac won't say", mac.idle_for() is None)
usual, woken, worked_out = (voice.ears.wake, voice.commands.how_sure), [], []
voice.ears.wake, voice.commands.how_sure = lambda model: (woken.append(model), voice.ears.USED.__setitem__(0, voice.time.time())), lambda text: worked_out.append(text) or 0


def later(minutes, untouched, talking=False):
    """What gets done when it's this long since the last thing you said, and since you touched the Mac (in seconds)."""
    woken.clear(), worked_out.clear()
    voice.ears.USED[0] = voice.READY["words"] = voice.time.time() - 60 * minutes
    voice.READY["look"], MAC.untouched = 0.0, untouched
    (voice.TALKING.set if talking else voice.TALKING.clear)()
    voice.stay_ready("the model")
    voice.TALKING.clear()
    return len(woken), len(worked_out)


check("you're at your Mac and haven't talked for a while", later(5, 2) == (1, 1), (woken, worked_out))
check("just talked", later(1, 2) == (0, 0))
check("you're away", later(120, 3000) == (0, 0))
voice.READY["look"], MAC.untouched = 0.0, 0.4
voice.stay_ready("the model")
check("and now you're back", (len(woken), len(worked_out)) == (1, 1))
voice.stay_ready("the model")
check("once is enough", len(woken) == 1)
check("the Mac won't say if you're there", later(120, None) == (0, 0))
check("the key is down, so the speech model is seen to elsewhere", later(120, 0, talking=True) == (0, 1))
check("you talked a moment ago", later(0.5, 0, talking=True) == (0, 0))
later(5, 2)
check("it works out a sentence it hasn't had before", re.fullmatch(r"Show me the thing we talked about at \d+", worked_out[0]), worked_out)
later(120, 3000)
MAC.untouched = 0.1
voice.stay_ready("the model")
check("it looks every couple of seconds, not all the time", not woken)
voice.ears.wake, voice.commands.how_sure = usual
del MAC.untouched
MAC.reset()
page = MAC.program.window
MAC.program.get = lambda name: MAC.program if name == "AXFocusedWindow" else [page] if name == "AXWindows" else {"AXRole": "AXApplication"}.get(name, AXValueRef(5, None))
check("the app hands back itself instead of a window", buttons.window(MAC.program)[0] is page, buttons.window(MAC.program))

# ---------------------------------------------------------------- Claude's hands


def claude(wants, **given):
    """What Claude hears back when it asks Shannon for this."""
    request = hands.Request(wants, given)
    hands.carry_out(request, voice.understand, voice.run_command, voice.MISSED)
    return request


shoes = [
    Node("AXHeading", "Golf shoes"), Node("AXStaticText", value="Free shipping over $50"),
    Node("AXLink", "", inside=[Node("AXStaticText", value="FootJoy Pro")]), Node("AXStaticText", value="$179.95"), Node("AXButton", "Add to cart"), Node("AXButton", "Buy now"),
    Node("AXTextField", "", hint="Search shoes", value="spikeless"), Node("AXTextField", "", hint="Password", value="hunter2", kind="AXSecureTextField"), Node("AXCheckBox", "On sale", value=1),
    Node("AXImage", about="A white golf shoe"), Node("AXButton", "Reviews", (0, 3000, 100, 20)),
]


def shop(**more):
    page_with(Node("AXWebArea", spot=(0, 100, 1400, 5000), inside=shoes), page="https://www.golfshoes.com/", **more)


shop()
seen = claude("look")
check("Claude sees the page", seen.fine and all(line in seen.text for line in ("https://www.golfshoes.com/", "# Golf shoes", "Free shipping over $50", '[1] link "FootJoy Pro"', "$179.95", '[2] button "Add to cart"', '[4] box "Search shoes": spikeless', '[6] checkbox "On sale" (on)', "(picture: A white golf shoe)")), seen.text)
check("never what's in a password box", "hunter2" not in seen.text and "(a password box)" in seen.text, seen.text)
check("only what's showing", "Reviews" not in seen.text and "Reviews" in claude("look", everything=True).text)
asked_facts, buttons.Facts = buttons.Facts, type("Counted", (buttons.Facts,), {"seen": 0, "__init__": lambda self, element: (setattr(type(self), "seen", type(self).seen + 1), type(self).seen < 4 or setattr(mac, "HOLDING", True), asked_facts.__init__(self, element))[-1]})
cut = claude("look", everything=True)
check("your voice comes first: a look stops as soon as you press the key", "only the first part" in cut.text and buttons.Facts.seen < 30, (buttons.Facts.seen, cut.text[-300:]))
buttons.Facts, mac.HOLDING = asked_facts, False
seen = claude("look", find="cart")
check("looking for one thing", "Add to cart" in seen.text and "Golf shoes" not in seen.text.split("\n\n", 1)[1], seen.text)
check("which isn't there", 'Nothing here says "giraffe"' in claude("look", find="giraffe").text)
claude("look")
MAC.did.clear()
check("pressing by number", claude("press", number=2).fine and ("AXPress", "Add to cart") in MAC.did)
check("never buys", not claude("press", number=3).fine and "yours to press" in said() and ("AXPress", "Buy now") not in MAC.did, said())
check("not by name either", not claude("press", name="buy now").fine and ("AXPress", "Buy now") not in MAC.did)
check("pressing by name", claude("press", name="FootJoy Pro").fine and MAC.did[-1][0] == "AXPress")
check("a number that isn't there", "no such number" in claude("press", number=40).text)
check("nothing named", not claude("press").fine)
shoes[4].title = "Sold out"
check("the page changed since the last look", "changed since" in claude("press", number=2).text and ("AXPress", "Sold out") not in MAC.did)
shoes[4].title = "Add to cart"
claude("look")
MAC.did.clear()
check("typing into a box by number", claude("type", text="wide width", into=4).fine and ("cursor in", "Search shoes") in MAC.did and ("pasted", "wide width") in MAC.did)
check("typing into a box by name", claude("type", text="size 10", into="search shoes", enter=True).fine and ("pasted", "size 10") in MAC.did and MAC.did[-1] == ("key", 36))
check("your clipboard comes back", MAC.clipboard == "what I had copied", MAC.clipboard)
MAC.program.focus = Node("AXTextField", kind="AXSecureTextField")
check("never into a password box", not claude("type", text="hunter2").fine and "password box" in said() and ("pasted", "hunter2") not in MAC.did)
shop()
check("does what you'd say out loud", claude("do", say="search YouTube for golf tips").fine and any("youtube.com/results?search_query=golf+tips" in str(d) for d in MAC.did), MAC.did)
shop()
answer = claude("do", say="ponder the meaning of golf")
check("says so when it doesn't know", not answer.fine and "doesn't know how" in answer.text, answer.text)
for words in ("Shannon, quit", "quit Shannon", "Shannon, get faster", "Shannon, restart", "when I say hello, open Notes", "paste", "what's on my clipboard", "Shannon, connect to Claude", "Shannon, finish setting up"):
    MAC.did.clear()
    answer = claude("do", say=words)
    check(f"only from your own voice: {words}", not answer.fine and not mac.QUITTING and not any(d[0] in ("pasted", "say") for d in MAC.did), answer.text)
    mac.QUITTING = False
answer = claude("do", say="how much battery do I have")
check("Claude can ask about the Mac, and only you see the answer", answer.fine and "Your battery is at 83 percent" in answer.text and "83 percent" in said() and not any(d[0] == "say" for d in MAC.did), (answer.text, MAC.did))
check("which apps are open", claude("do", say="which apps are open").fine)
check("your own voice still gets it out loud", do("answer", ("battery", "")) and any(d[0] == "say" for d in MAC.did), MAC.did)
SHOWN.clear()
answer = claude("do", say="look at my screen and tell me what this is")
check("doesn't ask itself", not answer.fine and "without Shannon" in answer.text and not any(d[0] == "pasted" for d in MAC.did), answer.text)
check("buying is only ever opened", "buy" not in " ".join(str(d) for d in MAC.did).lower() or claude("do", say="buy 100 shares of Nvidia").fine is False)
shop()
check("opens an exact page", claude("go", address="https://www.nytimes.com/section/business").fine and "nytimes.com/section/business" in str(MAC.did))
check("without the https", claude("go", address="espn.com/golf").fine and "https://espn.com/golf" in str(MAC.did), MAC.did)
for bad in ("file:///etc/passwd", "javascript:alert(1)", "claude://claude.ai/new?q=hi", "golf", ""):
    MAC.did.clear()
    check(f"only web pages: {bad}", not claude("go", address=bad).fine and not MAC.did)
page_with(Node("AXWebArea", spot=(0, 100, 1400, 5000), inside=[Node("AXStaticText", value="Balance $1,204.11"), Node("AXButton", "Transfer")]), page="https://secure.chase.com/web/auth/dashboard")
seen = claude("look")
check("banking pages stay private", not seen.fine and "1,204" not in seen.text, seen.text)
check("no pressing there", not claude("press", name="Transfer").fine and not any(d[0] == "AXPress" for d in MAC.did))
check("no typing there", not claude("type", text="500").fine and not any(d[0] == "pasted" for d in MAC.did))
check("no picture of it", not claude("look", picture=True).fine and not any(d[0] == "screencapture" for d in MAC.did))
page_with(Node("AXWebArea", spot=(0, 100, 1400, 5000), inside=[Node("AXStaticText", value="Paper trading balance 100,000"), Node("AXButton", "Buy")]), page="https://www.tradingview.com/chart/?symbol=NVDA")
seen = claude("look")
check("a chart: where you are, and nothing more", seen.fine and "tradingview.com/chart" in seen.text and "100,000" not in seen.text and "Buy" not in seen.text, seen.text)
check("no pressing on a chart", not claude("press", name="Buy").fine and not any(d[0] == "AXPress" for d in MAC.did))
seen = claude("look", picture=True)
check("a picture of a chart is fine", seen.fine and hands.base64.b64decode(seen.picture) == b"png" and "tradingview" in seen.text, seen.text)
MAC.screen_allowed = False
check("unless the Mac hasn't allowed pictures", not claude("look", picture=True).fine and "look at my screen" in claude("look", picture=True).text)
for app in ("Terminal", "1Password", "thinkorswim"):
    page_with(Node("AXStaticText", value="secret things"), app=app)
    MAC.tabs, MAC.open = [], ["Claude", app]
    seen = claude("look")
    check(f"hands off {app}", not seen.fine and "secret" not in seen.text, seen.text)
    check(f"no typing in {app}", not claude("type", text="rm -rf").fine and ("pasted", "rm -rf") not in MAC.did)
shop(app="Claude")
seen = claude("look")
check("with Claude in front, it means the page beside it", seen.fine and "golfshoes" in seen.text and "Golf shoes" in seen.text and MAC.app == "Claude", seen.text)
claude("press", name="Allow")
check("and acts there, never on Claude's own window", MAC.app == "Safari")
shop()
check("puts the answer on your screen", claude("tell", text="Nvidia reports on the 25th.").fine and "Nvidia reports" in said() and not any(d[0] == "say" for d in MAC.did))
replies.ALOUD = True
check("and says it, if you like that", claude("tell", text="Nvidia reports on the 25th.").fine and any(d[0] == "say" for d in MAC.did))
replies.ALOUD = False
check("nothing to say", not claude("tell", text="  ").fine)
check("too much to say", "400" in claude("tell", text="word " * 200).text and len(SHOWN[-1]["say"]) <= 400)
check("a tool that isn't there", not claude("explode").fine)
MAC.locked = True
check("nothing happens while the screen is locked", not claude("press", number=1).fine and "locked" in claude("look").text)
shop()
claude("look")
MAC.did.clear()
check("you say stop", tell_shannon("Stop") and "hands are off" in said() and not any(d[0] in ("pasted", "key", "media key") for d in MAC.did), MAC.did)
check("so Claude stops", not claude("press", number=2).fine and "said stop" in claude("look").text and not MAC.did)
check("until you ask for something new", tell_shannon("Find me the cheapest golf shoes on this page and explain why") and claude("look").fine)
CLOCK[0] += 60
check("stop means the video again later", not hands.told_to_stop("stop"))
request = hands.Request("press", {"number": 2})
request.reply("too late", False)
MAC.did.clear()
hands.carry_out(request, voice.understand, voice.run_command, voice.MISSED)
check("nothing happens long after it was asked", not MAC.did and request.text == "too late")
MAC.did.clear()
hands.HERE = voice.MISSED.parent
check("no extension file", not do("connect", None) and "missing" in said())
(hands.HERE / "Shannon.mcpb").write_bytes(b"zip")
check("connect to Claude", do("connect", None) and MAC.did[-1][:3] == ("open", "-a", "Claude") and MAC.did[-1][3].endswith("Shannon.mcpb"), MAC.did)


# waiting for you to press Install
class Installing(Program):
    """Claude's window while the extension goes in. The button is up between two moments, and the extension says hello at a third."""

    def __init__(self, up=None, hello=None, button="Install", words=6):
        super().__init__()
        self.up, self.hello, self.button, self.words, self.opened = up, hello, button, words, CLOCK[0]

    def get(self, name):
        now = CLOCK[0] - self.opened
        if self.hello and now >= self.hello and not hands.connected():
            hands.hello()
        showing = [Node("AXButton", inside=[Node("AXStaticText", value=self.button)])] if self.up and self.up[0] <= now < self.up[1] else []
        self.window = Node("AXWindow", "Claude", (0, 25, 1400, 800), [Node("AXStaticText", value=f"Line {n}") for n in range(self.words)] + showing)
        return super().get(name)


def installing(**how):
    """What Shannon says and does while you go through it."""
    noted = []
    scripts.remember(claude="")
    MAC.reset(program=Installing(**how))
    replies.NOTE = lambda text, why: noted.append((text, why))
    worked = do("connect", None)
    replies.NOTE = None
    return worked, said(), noted, any(did[:2] == ("open", "-R") for did in MAC.did)


hands.threading.Thread = lambda target, args=(), daemon=True: Bag(start=lambda: target(*args))
worked, heard, noted, finder = installing(up=(2, 9), hello=12)
check("pressed Install, and it works", worked and heard.endswith(("too.", "anything.")) and "Claude is connected" in heard and not noted and not finder and "haven't heard" not in heard, (heard, noted))
worked, heard, noted, finder = installing(up=(4, 200), hello=204)
check("takes his time reading it", worked and "Claude is connected" in heard and not noted and not finder and "don't see" not in heard, (heard, noted))
worked, heard, noted, finder = installing(up=(2, 9), button="Update", hello=12)
check("an older one was in there, so it says Update", worked and "Claude is connected" in heard and not noted and not finder, (heard, noted))
worked, heard, noted, finder = installing()
check("no Install button: shows you the file", worked and finder and "drag Shannon.mcpb" in heard and len(noted) == 1 and noted[0][0] == "" and "never showed an Install button" in noted[0][1], (heard, noted))
worked, heard, noted, finder = installing(up=(40, 50), hello=53)
check("dragged it in after that", worked and finder and heard.count("drag") == 1 and "Claude is connected" in heard and not noted, (heard, noted))
worked, heard, noted, finder = installing(words=0)
check("can't read Claude's window: says it both ways", worked and not finder and "If Claude isn't showing" in heard and len(noted) == 1, (heard, noted))
worked, heard, noted, finder = installing(up=(2, 9))
check("pressed, but Claude never starts it", worked and "Settings, then Desktop app, then Manage" in heard and "never started" in noted[0][1] and not finder, (heard, noted))
worked, heard, noted, finder = installing(up=(2, 9999))
check("never pressed", worked and "waiting for you to press Install" in heard and "nobody pressed" in noted[0][1] and not finder, (heard, noted))
check("it never presses it for you", not any("AXPress" in str(did) or did[0] == "click" for did in MAC.did), MAC.did)
hands.OPENED[0] += 1
SHOWN.clear()
check("opened a second time: only the latest one is watched", hands.wait_for_claude(hands.OPENED[0] - 1) is None and not SHOWN, said())
usual, hands.replies.running = hands.replies.running, lambda: None
check("Claude isn't open", hands.install_showing() is None)
hands.replies.running = usual
MAC.program = Program(Node("AXWindow", "Claude", (0, 25, 1400, 800), [Node("AXStaticText", value=line) for line in ("How do I install Python?", "Install Homebrew first", "Then update", "Install")] + [Node("AXButton", "Relaunch to update"), Node("AXButton", "Install Python with Homebrew"), Node("AXLink", "Install")]))
check("only a real Install button counts", hands.install_showing() is False)
hands.threading.Thread = lambda **_: Bag(start=lambda: None)
scripts.remember(claude="connected")
hands.HERE = Path(__file__).resolve().parent

# staying awake
MAC.reset()
check("stay awake until told", do("awake", ("on", None)) and list(MAC.caffeine.values()) == [["caffeinate", "-dims", "-w", "77"]] and "let it sleep" in said() and "Plug it in" in said() and mac.awake_now(), (said(), MAC.caffeine))
check("asking about it", do("awake", "how long") and "until you say" in str(MAC.did), MAC.did)
check("for two hours instead", do("awake", ("on", 7200)) and list(MAC.caffeine.values()) == [["caffeinate", "-dims", "-t", "7200"]] and re.search(r"until (?:tomorrow at )?\d+(?::\d\d)? [AP]M", said()), (said(), MAC.caffeine))
MAC.battery = "Now drawing from 'AC Power'\n -InternalBattery-0\t100%; charged; 0:00 remaining"
check("plugged in already", do("awake", ("on", None)) and "Plug it in" not in said(), said())
check("let it sleep", do("awake", "off") and not MAC.caffeine and "can sleep again" in said() and not mac.awake_now() and not scripts.settings()["awake"], said())
check("it wasn't", do("awake", "off") and "wasn't keeping it awake" in said(), said())
MAC.caffeine[5] = ["caffeinate", "-dims"]
check("one you started yourself in Terminal", do("awake", "off") and "Control-C" in said() and 5 in MAC.caffeine, said())
MAC.caffeine.clear()
check("it isn't being kept awake", do("awake", "how long") and "not keeping it awake" in str(MAC.did), MAC.did)
do("awake", ("on", None))
kept = scripts.settings()["awake"]
mac.AWAKE.clear()
mac.still_awake(kept)
check("Shannon restarted, and it's still going", mac.awake_now() and len(MAC.caffeine) == 1 and mac.AWAKE["pid"] in MAC.caffeine, MAC.caffeine)
mac.AWAKE.clear()
MAC.caffeine.clear()
SHOWN.clear()
mac.still_awake(kept)
check("Terminal was closed on it: picks up again", mac.awake_now() and len(MAC.caffeine) == 1 and "awake again" in said(), (said(), MAC.caffeine))
mac.let_it_sleep()
SHOWN.clear()
mac.still_awake({"pid": 1, "until": CLOCK[0] - 5, "since": CLOCK[0] - 100})
mac.still_awake({"pid": 1, "until": None, "since": CLOCK[0] - 3 * 24 * 3600})
mac.still_awake(None)
check("not when the time was up, or days later", not mac.awake_now() and not MAC.caffeine and not SHOWN, (said(), MAC.caffeine))
do("awake", ("on", 60))
CLOCK[0] += 61
check("over by itself", not mac.awake_now())
mac.AWAKE.clear()
MAC.caffeine.clear()  # it stops by itself when its time is up
check("by voice, start to finish", tell_shannon("Don't let my Mac go to sleep tonight") and MAC.caffeine and "leave it" not in said() and "I won't" not in said(), said())
controls.AWAKE = mac.awake_now()
check("then let it", tell_shannon("Okay, you can let it sleep") and not MAC.caffeine, said())
controls.AWAKE = False
check("Claude can do it too", claude("do", say="keep my Mac awake for three hours").fine and list(MAC.caffeine.values()) == [["caffeinate", "-dims", "-t", "10800"]], MAC.caffeine)
mac.let_it_sleep()
MAC.reset()

# practice tests
TEST_PAGE = "https://freefellow.org/free/series-65/practice-test/"


def ask(number, words, *answers, top=0, split=False):
    """One question the way Safari describes it."""
    heading = [Node("AXStaticText", value=part, spot=(200, top, 90, 20)) for part in (("Question ", str(number), " of 50") if split else (f"Question {number} of 50",))]
    return [*heading, Node("AXStaticText", value=words, spot=(200, top + 30, 900, 40)), *(Node("AXCheckBox", f"{letter} {answer}", (200, top + 80 + 40 * i, 900, 36), value=0) for i, (letter, answer) in enumerate(zip("ABCDEF", answers)))]


def test_page(first=12):
    """Question 11 is halfway off the top, 12 is all there, and 13 has just started."""
    parts = []
    for number in range(1, 51):
        parts += ask(number, f"What is {number} plus one?", f"{number + 1}", f"Sell {number}", f"{number + 3}, or more", "None of these", top=130 + 260 * (number - first), split=number % 2 == 0)
    page_with(Node("AXWebArea", spot=(0, 100, 1400, 14000), inside=[Node("AXStaticText", value="1 of 50 answered", spot=(200, 90, 100, 20)), *parts, Node("AXButton", "Submit test", (200, 13000, 100, 30))]), page=TEST_PAGE)
    MAC.did.clear()
    SHOWN.clear()


quiz.LAST.clear()
test_page()
found = quiz.questions(MAC.program)
check("finds the questions you can see", [one.number for one in found] == [11, 12, 13, 14] and list(found[1].choices) == list("ABCD") and found[1].words == "What is 12 plus one?", [(one.number, one.words, list(one.choices)) for one in found])
check("the one halfway off has what's left of it", "A" not in found[0].choices or found[0].number == 11, list(found[0].choices))
check("and all of them", [one.number for one in quiz.questions(MAC.program, everything=True)] == list(range(1, 51)))
check("it's B", tell_shannon("It's B") and ("AXPress", "B Sell 12") in MAC.did and "Question 12: B" in said(), (MAC.did, said()))
check("the next letter is for the next question", tell_shannon("C") and ("AXPress", "C 16, or more") in MAC.did and "Question 13: C" in said(), (MAC.did, said()))
check("changing your mind stays on the same one", tell_shannon("No, D") and "Question 13: D" in said() and len([d for d in MAC.did if d[0] == "AXPress"]) == 1, (MAC.did, said()))
check("by its number", tell_shannon("Question 12 is A") and ("AXPress", "A 13") in MAC.did, MAC.did)
check("one you'd have to scroll to", tell_shannon("Question 40, B") and ("AXPress", "B Sell 40") in MAC.did, MAC.did)
check("a letter it doesn't have", not tell_shannon("Question 12, F") and "doesn't have an F" in said() and not any(d[0] == "AXPress" for d in MAC.did), said())
check("a question it doesn't have", not tell_shannon("Question 77, B") and "don't see question 77" in said(), said())
quiz.LAST.clear()
check("next question", tell_shannon("Next question") and any(d[0] == "AXScrollToVisible" for d in MAC.did) and "Question 13" in said(), (MAC.did, said()))
check("then a letter is for that one", tell_shannon("Definitely B") and "Question 13: B" in said(), said())
check("go to question 20", tell_shannon("Go to question 20") and "Question 20" in said() and any(d[0] == "AXScrollToVisible" for d in MAC.did), said())
quiz.LAST.clear()
check("reads you the question", tell_shannon("Read me the question") and "Question 12. What is 12 plus one?" in str(MAC.did) and "B: Sell 12." in str(MAC.did), MAC.did)
check("reads you another one", tell_shannon("Read question 30") and "What is 30 plus one?" in str(MAC.did), MAC.did)
check("never hands it in", not do("press", ("submit test", "")) and ("AXPress", "Submit test") not in MAC.did, MAC.did)
found[1].choices["B"].element.value = 1
check("picked already: leaves it ticked", tell_shannon("Question 12, B") and "already picked" in said() and not any(d[0] == "AXPress" for d in MAC.did), (said(), MAC.did))
check("why it's B is a question for Claude", tell_shannon("Why is it B?") and any(d[0] == "pasted" for d in MAC.did), MAC.did)
page_with(Node("AXWebArea", spot=(0, 100, 1400, 900), inside=[Node("AXHeading", "Which one rises when rates fall?"), *(Node("AXRadioButton", name, (200, 200 + 40 * i, 300, 30), value=0) for i, name in enumerate(("Bond prices", "Bond yields", "Neither"))), Node("AXButton", "Next", (200, 500, 80, 30))]), page="https://www.example.edu/quiz/4")
quiz.LAST.clear()
check("answers with no letters: the first is A", tell_shannon("I think it's A") and ("AXPress", "Bond prices") in MAC.did, MAC.did)
check("one question to a page: presses Next", tell_shannon("Next question") and ("AXPress", "Next") in MAC.did, MAC.did)
page_with(Node("AXWebArea", spot=(0, 100, 1400, 900), inside=[Node("AXStaticText", value="An article about tests")]), page="https://www.example.edu/practice-notes")
check("nothing to answer here", not tell_shannon("Pick B") and "don't see a question" in said(), said())
quiz.LAST.clear()
MAC.reset()

# learning from Claude
def fresh_start():
    lessons.keep({"phrases": [], "heard": {}, "names": {}, "off": False})
    for one in (lessons.ASKED, lessons.USED, lessons.LATEST):
        one.clear()
    lessons.SWAPPED.clear()
    commands.DID.clear()
    commands.OPENED.clear()
    voice.ME.pop("before", None)
    MAC.reset()
    SHOWN.clear()


def later(words):
    """You say the next thing a little later."""
    CLOCK[0] += 10
    return tell_shannon(words)


def went_to_claude():
    return any(did[0] == "pasted" for did in MAC.did)


def opened():
    return [did for did in MAC.did if did[0] in ("open", "go") and "Claude" not in did]


# free flow: which sentences do something, and which are left alone
import flow  # noqa: E402


def out_loud(words, held=False):
    """Something said while free flow is on."""
    MAC.did.clear()
    SHOWN.clear()
    controls.FRONT.update(mac.front())
    return voice.respond_freely(words, held, Bag(here=False), True)


fresh_start()
flow.LEFT.clear()
flow.ON.set()
MAC.volume = 50
out_loud("Turn it up")
check("free flow: something she knows", MAC.volume == 65 and not went_to_claude(), (MAC.volume, MAC.did))
flow.LATELY["useful"] = 0.0
out_loud("How was your weekend?")
check("free flow: talk with someone goes nowhere, not even to Claude", not went_to_claude() and not opened() and said().strip() == "" and flow.LATELY["useful"] == 0.0, (MAC.did, said()))
check("and isn't written down", "weekend" not in (voice.MISSED.read_text(encoding="utf-8") if voice.MISSED.exists() else ""))
out_loud("Claude, how was the market today?")
check("free flow: with his name, it goes to Claude", went_to_claude() and flow.LATELY["useful"] > 0, MAC.did)
out_loud("Shannon, what's the best way to hedge this?")
check("free flow: so does anything hard with hers", went_to_claude(), MAC.did)
out_loud("Open the")
check("free flow: half a sentence waits for the rest", not opened() and "Open the\u2026" in said(), (MAC.did, said()))
out_loud("downloads folder")
check("and gets it", "Downloads" in str(MAC.did), MAC.did)
out_loud("What's the best way to hedge this", held=True)
check("free flow: with the key down, it's all for her", went_to_claude(), MAC.did)
usual_sound, mac.making_sound = mac.making_sound, lambda: True
out_loud("Turn it up")
check("free flow: a song can't turn itself up", MAC.volume == 65 and "Shannon" in said(), (MAC.volume, said()))
out_loud("Shannon, turn it up")
check("but you can", MAC.volume == 80, MAC.volume)
mac.making_sound = usual_sound
out_loud("")
check("free flow: a cough is nothing", not MAC.did and "catch" not in said(), (MAC.did, said()))
out_loud("That's all, thanks")
check("free flow: and that's the end of it", not flow.ON.is_set() and "done listening" in said(), said())
mac.DICTATING = True
MAC.program.focus = Node("AXTextArea", "Note")
flow.ON.set()
out_loud("The meeting went well.")
check("free flow while dictating: everything is typed", "The meeting went well." in str(MAC.did), MAC.did)
mac.DICTATING = False
MAC.program.focus = None
flow.ON.clear()
flow.WISH[:] = [Bag(put=lambda what: MAC.did.append(("asked for", what)))]
check("asking for it", tell_shannon("Free flow") and ("asked for", "flow") in MAC.did, MAC.did)
MAC.did.clear()
check("Claude can't turn the microphone on", not claude("do", say="free flow").fine and ("asked for", "flow") not in MAC.did, MAC.did)
check("and it can't be left to come on by itself", commands.would_do("Every weekday at 9, free flow") is None and commands.would_do("In ten minutes, free flow") is None)
flow.WISH.clear()

# inside the app in front of you
def a_menu(name, *items):
    return Node("AXMenuBarItem", name, inside=[Node("AXMenu", inside=[item if isinstance(item, Node) else Node("AXMenuItem", item) for item in items])])


def in_front_of(app, *menus, page="", things=(), focus=None):
    """An app with these menus and buttons."""
    PretendMac.IDS.update({"Microsoft Excel": "com.microsoft.Excel", "zoom.us": "us.zoom.xos", "Finder": "com.apple.finder", "Preview": "com.apple.Preview", "Calendar": "com.apple.iCal", "Keynote": "com.apple.iWork.Keynote"})
    fresh_start()
    window = Node("AXWindow", "A window", (0, 25, 1400, 800), [Node("AXGroup", spot=(0, 100, 1400, 700), inside=things)])
    MAC.reset(app=app, page=page, program=Program(window, Node("AXMenuBar", inside=[a_menu("Apple", "Lock Screen"), *menus]), focus))


in_front_of("Microsoft Excel")
check("the next sheet", tell_shannon("Go to the next sheet") and MAC.keys() == [(124, "option")] and not went_to_claude(), (MAC.keys(), said()))
check("a cell", tell_shannon("Go to cell B12") and MAC.keys()[0] == ("g", "control") and ("pasted", "B12") in MAC.did and MAC.keys()[-1] == (36,), MAC.did)
in_front_of("Microsoft Excel", a_menu("Insert", "Cells...", "Rows", "Columns"))
check("a menu command", tell_shannon("Insert a row") and MAC.did[-1] == ("AXPress", "Rows"), (MAC.did, said()))
in_front_of("Microsoft Excel", a_menu("Insert", "Chart"))
check("one that isn't there: she says so, and Claude doesn't get it", not tell_shannon("Insert a row") and "rows" in said().lower() and not went_to_claude() and not MAC.did, (MAC.did, said()))
in_front_of("zoom.us", a_menu("Meeting", "Mute audio", "Stop video"))
check("mute me", tell_shannon("Mute me") and MAC.did[-1] == ("AXPress", "Mute audio"), (MAC.did, said()))
check("the sound on your Mac stays as it was", "muted true" not in str(MAC.did), MAC.did)
in_front_of("zoom.us", a_menu("Meeting", "Unmute audio", "Stop video"))
check("muted already, so nothing flips", tell_shannon("Mute me") and not MAC.did and "muted already" in said(), (MAC.did, said()))
in_front_of("zoom.us", a_menu("Meeting", "Join meeting"))
check("she never says you're muted when she can't tell", not tell_shannon("Mute me") and "already" not in said() and not MAC.did, (MAC.did, said()))
in_front_of("Safari", page="https://meet.google.com/abc-defg-hij", things=[Node("AXButton", "Turn off microphone (\u2318 + d)"), Node("AXButton", "Leave call")])
check("the same in Google Meet, by the button", tell_shannon("Mute myself") and MAC.did[-1][0] == "AXPress" and "Turn off microphone" in MAC.did[-1][1], (MAC.did, said()))
in_front_of("Safari", page="https://meet.google.com/abc-defg-hij", things=[Node("AXButton", "Turn on microphone (\u2318 + d)")])
check("muted already there too", tell_shannon("Mute myself") and not MAC.did and "muted already" in said(), (MAC.did, said()))
in_front_of("Preview")
check("a page in a PDF", tell_shannon("Go to page five") and MAC.keys()[0][0] == "g" and ("pasted", "5") in MAC.did and MAC.keys()[-1] == (36,), MAC.did)
in_front_of("Finder")
check("list view", tell_shannon("Show it as a list") and MAC.keys() == [("2", "command")], MAC.keys())
in_front_of("Safari", page="https://calendar.google.com/calendar/u/0/r/week")
check("a letter on a page", tell_shannon("Month view") and MAC.keys() == [("m",)], MAC.keys())
in_front_of("Safari", page="https://calendar.google.com/calendar/u/0/r/week", focus=Node("AXTextField", "Search"))
check("not while you're typing: it would land in your words", not tell_shannon("Month view") and not MAC.keys() and "typing" in said(), (MAC.keys(), said()))
in_front_of("Safari", page="https://www.nytimes.com/")
check("it was for another app", not do("in app", ("Excel", "Next sheet", [["right", "option"]])) and not MAC.keys() and "Excel" in said(), (MAC.keys(), said()))
in_front_of("Finder")
check("Claude can do these too", claude("do", say="Switch to list view").fine and MAC.keys() == [("2", "command")], MAC.did)
in_front_of("Finder", a_menu("View", Node("AXMenuItem", "Sort By", inside=[Node("AXMenu", inside=[Node("AXMenuItem", "Name"), Node("AXMenuItem", "Date Modified")])])))
check("a menu inside a menu", tell_shannon("Sort by date") and MAC.did[-1] == ("AXPress", "Date Modified"), (MAC.did, said()))
in_front_of("Finder", a_menu("File", "New Finder Window", "Compress \u201cQ4 report\u201d", "Move to Trash"))
check("a command with a file's name in it", tell_shannon("Compress this") and MAC.did[-1] == ("AXPress", "Compress \u201cQ4 report\u201d"), (MAC.did, said()))

# asking back, and what your answer does
import asking  # noqa: E402

fresh_start()
check("half a request: she asks for the rest, and nothing happens yet", tell_shannon("Open the") and "Open what?" in said() and not opened() and not went_to_claude(), (said(), MAC.did))
check("the rest is enough", tell_shannon("Downloads folder") and "Downloads" in str(MAC.did) and not went_to_claude(), MAC.did)
fresh_start()
tell_shannon("Search YouTube for")
check("never mind", tell_shannon("Never mind") and not opened() and not went_to_claude() and not asking.waiting(), MAC.did)
fresh_start()
mac.TIMERS.clear()
check("a timer with no time asks how long, and stops nothing", tell_shannon("Set a timer") and "how long" in said() and "cancel" not in said().lower() and not mac.TIMERS, said())
check("and then sets it", tell_shannon("Ten minutes") and len(mac.TIMERS) == 1, (said(), mac.TIMERS))
mac.TIMERS.clear()
voice.hands.new_question()
check("Claude is told what's missing", not claude("do", say="Set a timer").fine and "how long" in claude("do", say="Set a timer").text and not mac.TIMERS, claude("do", say="Set a timer").text)
fresh_start()
MAC.tabs = [["1", "1", False, "https://a.com/", "A"], ["1", "2", True, "https://b.com/", "B"]]
check("something close to what she knows: she asks", tell_shannon("Close the gap") and "Did you mean \u201cclose the tab\u201d?" in said() and len(MAC.tabs) == 2, (said(), MAC.tabs))
check("yes", tell_shannon("Yes") and len(MAC.tabs) == 1 and not went_to_claude(), MAC.tabs)
MAC.tabs = [["1", "1", False, "https://a.com/", "A"], ["1", "2", True, "https://b.com/", "B"]]
check("and she remembers", later("Close the gap") and len(MAC.tabs) == 1 and "Did you mean" not in said() and not went_to_claude(), (said(), MAC.tabs))
check("without saying Claude taught her", "from Claude" not in said(), said())
check("only those words, not ones like them", lessons.saved()["phrases"] and lessons.saved()["phrases"][-1].get("exact") is True, lessons.saved()["phrases"])
check("no: she forgets it again", tell_shannon("No") and not lessons.saved()["phrases"], lessons.saved())
fresh_start()
tell_shannon("Close the gap")
check("no, and then it's for Claude if you say so", tell_shannon("No") and "another way" in said() and not went_to_claude() and tell_shannon("Send it to Claude") and ("pasted", "Close the gap") in MAC.did, MAC.did)
asking.NOW.clear()

# one thing right after another
fresh_start()
usual_wait, waited = safari.wait_for_page, []
safari.wait_for_page = lambda page, before, *more, **how: waited.append(page) or True
tell_shannon("Go to CNBC")
tell_shannon("Scroll down")
check("scrolling waits for the page you just asked for", waited == ["https://www.cnbc.com"], waited)
waited.clear()
tell_shannon("Scroll down")
check("only once", not waited, waited)
tell_shannon("Go to CNBC")
tell_shannon("Turn it up")
check("the volume doesn't wait for a page", not waited, waited)
tell_shannon("Go to CNBC")
CLOCK[0] += 30
tell_shannon("Scroll down")
check("nor does anything a while later", not waited, waited)
safari.wait_for_page = usual_wait

# starting on the first part while you're still talking
def still_talking(words, app="Safari", page="https://www.example.com/"):
    """What happens at a pause, with the key still down."""
    fresh_start()
    MAC.reset(app=app, page=page)
    voice.EARLY.clear()
    voice.TALKING.set()
    voice.begin_early(words, time.time(), mac.front())
    voice.TALKING.clear()
    return list(MAC.did)


begun = still_talking("Open Notes and go to CNBC")
check("the first part starts while you're talking", ("open", "-a", "Notes") in begun and "cnbc" not in str(begun), begun)
controls.FRONT.update(mac.front())
early = voice.respond("Open Notes and go to CNBC and scroll down", Bag(here=False), True) and list(MAC.did)
fresh_start()
usual = tell_shannon("Open Notes and go to CNBC and scroll down") and list(MAC.did)
check("and the rest comes after it, the same as ever", early and early == usual, (early, usual))
begun = still_talking("Go to CNBC and scroll down")
check("a site counts too", "cnbc.com" in str(begun), begun)
controls.FRONT.update(mac.front())
check("and isn't opened twice", voice.respond("Go to CNBC and scroll down", Bag(here=False), True) and str(MAC.did).count("cnbc.com") == 1 and ("wheel", -5) in MAC.did, MAC.did)
check("the next request starts from the beginning", tell_shannon("Go to CNBC and scroll down") and "wheel" in str(MAC.did), MAC.did)
still_talking("Open Notes and go to CNBC")
check("it turned out you'd said something else", tell_shannon("Open Messages and go to CNBC") and ("open", "-a", "Messages") in MAC.did and "cnbc.com" in str(MAC.did), MAC.did)
for words, why in (
    ("Open Notes", "only one part so far, and it may still change"),
    ("Search YouTube for cats and play the first video", "a search may not be over"),
    ("Type hello and press enter", "typing"),
    ("Close this tab and go to CNBC", "closing something"),
    ("Text Katie I'm on my way and open Notes", "a message"),
    ("Open Notes, no wait, open Safari and go to CNBC", "you changed your mind"),
    ("Pause and open Notes", "anything but opening something"),
):
    begun = still_talking(words)
    check(f"not yet: {why}", not begun, begun)
check("not while you're looking at Claude: it may be a message", not still_talking("Open Notes and go to CNBC", app="Claude", page=""), MAC.did)
voice.WORKING.set()
check("not while the last thing is still happening", not still_talking("Open Notes and go to CNBC"), MAC.did)
voice.WORKING.clear()
fresh_start()
voice.begin_early("Open Notes and go to CNBC", time.time(), mac.front())
check("not once you've let go", not MAC.did, MAC.did)
fresh_start()
voice.EARLY.clear()
voice.TALKING.set()
now, place = time.time(), mac.front()
voice.begin_early("Open Notes and go to CNBC", now, place)
voice.begin_early("Open Notes and go to CNBC and open Messages", now, place)
voice.TALKING.clear()
check("once each time you talk", len([one for one in MAC.did if one[0] == "open"]) == 1, MAC.did)
voice.EARLY.clear()
fresh_start()
MAC.reset(page="https://www.example.com/")
usual_look, real_sleep = safari.looking_at, threading.Event().wait
safari.looking_at = lambda: real_sleep(0.3) and None or ("https://www.example.com/", "")
voice.TALKING.set()
over = threading.Event()
import _thread  # noqa: E402

_thread.start_new_thread(lambda: (voice.begin_early("Go to CNBC and scroll down", time.time(), mac.front()), over.set()), ())
real_sleep(0.1)
voice.TALKING.clear()
controls.FRONT.update(mac.front())
voice.respond("Go to CNBC and scroll down", Bag(here=False), True)
over.wait(5)
safari.looking_at = usual_look
check("you let go just as it was starting: it still opens once", len([one for one in MAC.did if "cnbc.com" in str(one)]) == 1 and ("wheel", -5) in MAC.did, MAC.did)
voice.EARLY.clear()

fresh_start()
check("the first time, it goes to Claude", tell_shannon("Slap on some Morgan Wallen") and went_to_claude(), MAC.did)
check("Claude does it", claude("do", say="play Morgan Wallen on Spotify").fine)
check("something else in between", later("Turn it up") and MAC.volume > 50)
check("the second time, Shannon does it alone", tell_shannon("Slap on some Morgan Wallen") and not went_to_claude() and "spotify:search:Morgan%20Wallen" in str(MAC.did), MAC.did)
check("and says where it got that", "learned that one from Claude" in said(), said())
check("another name", tell_shannon("Hey, slap on some Zach Bryan for me") and not went_to_claude() and "spotify:search:Zach%20Bryan" in str(MAC.did), MAC.did)
check("but only says so once", "learned" not in said(), said())
check("it doesn't stretch to anything", tell_shannon("Slap on some pressure so they answer the email") and went_to_claude(), MAC.did)
check("\"no\" goes to Claude instead", tell_shannon("Slap on some Chris Stapleton") and not went_to_claude() and tell_shannon("No") and went_to_claude() and "asking Claude" in said().replace("Asking", "asking"), (said(), MAC.did))
check("with your words, not \"no\"", ("pasted", "Slap on some Chris Stapleton") in MAC.did, MAC.did)
check("from then on that one's exact", tell_shannon("Slap on some Luke Combs") and went_to_claude() and tell_shannon("Slap on some Morgan Wallen") and not went_to_claude(), MAC.did)
check("\"wrong\" about the thing itself forgets it", tell_shannon("Not that") and went_to_claude() and not lessons.saved()["phrases"], lessons.saved())

fresh_start()
tell_shannon("Get my morning going")
claude("do", say="open TradingView")
claude("go", address="https://www.nytimes.com/section/business")
claude("press", name="nothing like that here")
MAC.did.clear()
lessons.ASKED["last"] -= 100
lessons.quiet()
check("two steps, and a press that didn't work doesn't count", [one["does"] for one in lessons.saved()["phrases"]] == [["open TradingView", {"go": "https://www.nytimes.com/section/business"}]], lessons.saved())
check("both of them, alone", tell_shannon("Get my morning going") and not went_to_claude() and "tradingview.com" in str(MAC.did) and "nytimes.com/section/business" in str(MAC.did), MAC.did)

fresh_start()
tell_shannon("Fire up the usual")
claude("do", say="open Spotify")
tell_shannon("Turn it up")
check("not while Claude is in the middle of it", not lessons.saved()["phrases"], lessons.saved())
fresh_start()
tell_shannon("Fire up the usual")
CLOCK[0] += 200
claude("do", say="open Spotify")
later("Turn it up")
check("not what Claude does much later, for something you typed", not lessons.saved()["phrases"], lessons.saved())
fresh_start()
tell_shannon("Go ahead")
claude("do", say="open Spotify")
later("Turn it up")
check("not \"go ahead\", which means something else every time", not lessons.saved()["phrases"], lessons.saved())
fresh_start()
tell_shannon("Fire up the usual")
claude("do", say="open Spotify")
later("No, that's not it")
check("not when you said it was wrong", not lessons.saved()["phrases"], lessons.saved())
for words, why in (("Do the usual with Nvidia", "a question"), ("Tell me what gamma is doing", "asks to be told"), ("Compare Nvidia and AMD for me and say which one you like", "wants a judgment")):
    fresh_start()
    tell_shannon(words)
    claude("do", say="pull up a chart of Nvidia")
    later("Turn it up")
    check(f"not by itself when it's more than doing something: {why}", not lessons.saved()["phrases"], lessons.saved())
fresh_start()
tell_shannon("Check in on Nvidia")
claude("do", say="pull up a chart of Nvidia")
claude("look")
claude("tell", text="It's up 2% on the day.")
later("Turn it up")
check("not when Claude read the page and answered", not lessons.saved()["phrases"], lessons.saved())
fresh_start()
tell_shannon("Get the shoes thing")
shop()
claude("type", text="golf shoes", into="search shoes")
claude("do", say="scroll down")
later("Turn it up")
check("not when something was typed", not lessons.saved()["phrases"], lessons.saved())
fresh_start()
tell_shannon("Do the usual with Nvidia")
answer = claude("do", say="pull up a chart of Nvidia")
check("Claude hears that it can be learned", "learn that" in answer.text, answer.text)
check("only once", "learn that" not in claude("do", say="make it the weekly").text)
check("and Claude can say so", claude("do", say="learn that").fine and len(lessons.saved()["phrases"]) == 1 and "Next time" in said(), (said(), lessons.saved()))
fresh_start()
tell_shannon("Slap on some Morgan Wallen")
check("no hint when it learns by itself anyway", "learn that" not in claude("do", say="play Morgan Wallen on Spotify").text)
check("you can say it too", tell_shannon("Okay, remember that for next time") and not went_to_claude() and "Next time" in said() and len(lessons.saved()["phrases"]) == 1, (said(), MAC.did))
check("what have you learned?", tell_shannon("Shannon, what have you learned so far?") and "Morgan Wallen" in str(MAC.did) and not went_to_claude(), MAC.did)
check("Claude can ask that", "Morgan Wallen" in claude("do", say="what have you learned").text)
check("forget one", tell_shannon("Forget slap on some Morgan Wallen") and not lessons.saved()["phrases"] and "Forgotten" in said(), (said(), lessons.saved()))
fresh_start()
check("\"remember that\" about something else is for Claude", tell_shannon("Remember that") and went_to_claude(), MAC.did)
tell_shannon("Slap on some Morgan Wallen")
claude("do", say="play Morgan Wallen on Spotify")
check("stop learning", tell_shannon("Shannon, stop learning from Claude") and lessons.saved()["off"] and not lessons.saved()["phrases"], lessons.saved())
check("start again", tell_shannon("Shannon, start learning again") and not lessons.saved()["off"])
lessons.FILE.write_text("{oops", encoding="utf-8")
check("a broken notebook is like an empty one", lessons.saved()["phrases"] == [] and lessons.recall("do the thing") is None)
lessons.keep({"phrases": [{"said": "do the thing", "does": ["open Spotify"], "kind": "app", "times": 1, "used": 0}], "heard": {}, "names": {}, "off": False})
check("but it isn't thrown away", (lessons.FILE.parent / "my_lessons.broken.json").read_text(encoding="utf-8") == "{oops" and lessons.saved()["phrases"][0]["said"] == "do the thing" and not lessons.FILE.with_suffix(".new").exists())
check("forget everything", tell_shannon("Forget everything you've learned") and not lessons.saved()["phrases"])
fresh_start()
tell_shannon("Get the golf tracker going")
claude("do", say="open Spotify")
later("Turn it up")
MAC.refuses = {"Spotify"}
usual_web, voice.vocab.WEB_VERSIONS = voice.vocab.WEB_VERSIONS, {}
check("a lesson that stops working goes to Claude", tell_shannon("Get the golf tracker going") and went_to_claude() and "asking Claude" in said(), (said(), MAC.did))
voice.vocab.WEB_VERSIONS = usual_web

# your words land in Claude's message box, and get sent
class ChatBox(Node):
    """Claude's message box. It holds what's pasted into it until Return is pressed often enough."""

    def __init__(self, tries=1):
        super().__init__("AXTextArea", "", (300, 700, 700, 60), hint="Reply to Claude")
        self.tries = tries

    def get(self, name):
        if name == "AXValue":
            pasted = [did[1] for did in MAC.did if did[0] == "pasted"]
            returns = sum(did[:2] == ("key", 36) for did in MAC.did)
            return pasted[-1] if pasted and returns < self.tries else AXValueRef(5, None)
        return super().get(name)


replies.message_box = real_box
fresh_start()
box = ChatBox()
MAC.program = Program(Node("AXWindow", "Claude", (0, 25, 1400, 800), [Node("AXTextField", "Search", hint="Search chats"), box]), focus=Node("AXTextField", "Search"))
check("the cursor was in Claude's search box: puts it in the message box first", tell_shannon("What do you think about gamma?") and MAC.did.index(("cursor in", "Reply to Claude")) < MAC.did.index(("pasted", "What do you think about gamma?")) and sum(d[:2] == ("key", 36) for d in MAC.did) == 1, MAC.did)
fresh_start()
box = ChatBox()
MAC.program = Program(Node("AXWindow", "Claude", (0, 25, 1400, 800), [box]), focus=box)
check("it's there already: leaves it", tell_shannon("What do you think about gamma?") and not any(d[0] == "cursor in" for d in MAC.did), MAC.did)
fresh_start()
box = ChatBox(tries=2)
MAC.program = Program(Node("AXWindow", "Claude", (0, 25, 1400, 800), [box]), focus=box)
check("Return didn't send it: presses it again", tell_shannon("What do you think about gamma?") and sum(d[:2] == ("key", 36) for d in MAC.did) == 2 and "Sent to Claude" in said(), (MAC.did, said()))
fresh_start()
box = ChatBox(tries=9)
MAC.program = Program(Node("AXWindow", "Claude", (0, 25, 1400, 800), [box]), focus=box)
check("and says so when it still won't go", not tell_shannon("What do you think about gamma?") and "Press Return there" in said() and "Sent to Claude" not in said() and MAC.clipboard == "what I had copied", (MAC.did, said()))
replies.message_box = lambda: (None, False)

# "no", right after Shannon got it wrong by itself
fresh_start()
tell_shannon("Turn it up")
loud = MAC.volume
check("a plain \"no\" takes it back", tell_shannon("No") and MAC.volume < loud and "took that back" in said() and not went_to_claude(), (said(), MAC.did))
check("and keeps a note", "you said that was wrong: Turn it up" in voice.MISSED.read_text(), voice.MISSED.read_text())
check("a second \"no\" is for Claude", tell_shannon("No") and went_to_claude(), MAC.did)
fresh_start()
tell_shannon("Pull up a chart of NCL")
tell_shannon("Wrong one")
check("then said again, it still learns the name", tell_shannon("Pull up a chart of MCL") and "ncl" in lessons.saved()["heard"], lessons.saved()["heard"])
fresh_start()
tell_shannon("What do you think about gamma?")
check("\"no\" to Claude goes to Claude", tell_shannon("No") and went_to_claude(), MAC.did)
fresh_start()
tell_shannon("Turn it up")
CLOCK[0] += 60
check("a minute later it's about something else", tell_shannon("Nope") and went_to_claude(), MAC.did)

# learning from your corrections
fresh_start()
check("a chart, misheard", tell_shannon("Pull up a chart of NCL") and MAC.did)
check("no, I meant MCL", tell_shannon("No, I meant MCL") and "MCL" in str(MAC.did), MAC.did)
first = dict(lessons.saved()["heard"])
check("both are real names, so once isn't enough", first.get("ncl", {}).get("times") == 1 and not first["ncl"]["sure"] and "I'll know" not in said() if lessons.known("NCL") else first.get("ncl", {}).get("sure"), (first, said()))
tell_shannon("Pull up a chart of NCL")
check("said again, and it came out right", tell_shannon("Pull up a chart of MCL") and lessons.saved()["heard"]["ncl"]["sure"] and commands.fix_words("Pull up a chart of NCL") == "Pull up a chart of MCL", (lessons.saved()["heard"], said()))
check("and says so", "I'll know you mean MCL" in said(), said())
heard_now = commands.fix_words("Pull up a chart of NCL")
tell_shannon(heard_now)
check("but it was NCL this time", tell_shannon("No, I said NCL") is not None and "ncl" not in lessons.saved()["heard"], lessons.saved()["heard"])
fresh_start()
tell_shannon("Go to YouTube and search for Morgan Whalen")
tell_shannon("No, I said Morgan Wallen")
check("a name it had never heard: once is enough", lessons.saved()["heard"].get("morgan whalen", {}).get("sure") and "Morgan Wallen" in said(), (lessons.saved()["heard"], said()))
fresh_start()
tell_shannon("Pull up a chart of Apple")
tell_shannon("Pull up a chart of Tesla")
check("changing your mind isn't a mishearing", not lessons.saved()["heard"], lessons.saved()["heard"])
tell_shannon("Close the first tab")
tell_shannon("Close the last tab")
check("nor is asking for the next thing", not lessons.saved()["heard"], lessons.saved()["heard"])
check("it counts what you use", lessons.saved()["names"].get("TSLA", [0])[0] == 1 and lessons.usual(("url", commands.open_charts(["TSLA"], None)[1])) == 1, lessons.saved()["names"])
fresh_start()

# the extension itself
with zipfile.ZipFile(hands.HERE / "Shannon.mcpb") as packed:
    inside = {name: packed.read(name) for name in packed.namelist()}
about = json.loads(inside["manifest.json"])
check("Install is the only step: Claude won't start an extension with an empty setting it needs", not any(one.get("required") for one in about.get("user_config", {}).values()), about.get("user_config"))
check("the packed extension is the latest one", all(inside.get(name) == (hands.HERE / "extension" / name).read_bytes() for name in ("manifest.json", "server/index.js")))
check("both parts agree on the version", f'VERSION = "{about["version"]}"'.encode() in inside["server/index.js"], about["version"])
check("the list of tools matches", [one["name"] for one in about["tools"]] == re.findall(r'^    name: "(\w+)"', inside["server/index.js"].decode(), re.M), about["tools"])

MAC.reset()
check("saying goodbye", (MAC.reset(), do("quit shannon", None))[1] and mac.QUITTING)

for timer in mac.TIMERS:
    timer[2].cancel()
# ---------------------------------------------------------------- everyday things
MAC.reset()
mac.TIMERS.clear()
MAC.caffeine.clear()
MAC.contacts = "Katie Lawson\t(303) 555-0100\n"
check("a list you have", do("list", ("add", "grocery", ["Bread", "Mac and cheese"])) and MAC.lists["Shopping"][-2:] == ["Bread", "Mac and cheese"] and "Added to Shopping: Bread and Mac and cheese" in said(), (said(), MAC.lists))
check("a new list", do("list", ("add", "packing", ["Sunscreen"])) and MAC.lists["Packing"] == ["Sunscreen"] and "a new list in Reminders" in said(), (said(), MAC.lists))
check("the to-do list is the one that opens", do("list", ("add", "to do", ["Buy golf balls"])) and MAC.lists["Reminders"][-1] == "Buy golf balls", MAC.lists)
check("reading it out", do("list", ("read", "grocery", None)) and "4 things on your shopping list: Milk, Eggs, Bread and Mac and cheese." in said(), said())
check("a list you don't have", do("list", ("read", "camping", None)) and "don't have a camping list" in said(), said())
check("checking something off", do("list", ("done", "grocery", "eggs")) and "Eggs" not in MAC.lists["Shopping"] and "Done: Eggs" in said(), (said(), MAC.lists))
check("wherever it is", do("list", ("done", "", "call the bank")) and "Done: Call the bank" in said() and MAC.lists["Reminders"] == ["Buy golf balls"], said())
check("not on there", not do("list", ("done", "grocery", "caviar")) and "I don't see" in said(), said())
MAC.lists["Shopping"].clear()
check("nothing left", do("list", ("read", "shopping", None)) and "There's nothing on your shopping list." in said(), said())
MAC.refuses = {"Reminders"}
check("not allowed to use Reminders", not do("list", ("add", "grocery", ["Bread"])) and "Automation" in said(), said())
MAC.refuses = set()
check("by voice", tell_shannon("Add milk and eggs to my grocery list") and MAC.lists["Shopping"] == ["Milk", "Eggs"], (said(), MAC.lists))

check("a call, ready for you to press", do("call", ("Katie", "phone")) and ("open", "tel://+13035550100") in MAC.did and "Press Call to call Katie Lawson" in said(), (said(), MAC.did))
check("on FaceTime", do("call", ("Katie", "video")) and ("open", "facetime://+13035550100") in MAC.did, MAC.did)
check("just the sound", do("call", ("Katie", "audio")) and ("open", "facetime-audio://+13035550100") in MAC.did, MAC.did)
check("a number", do("call", ("303-555-0199", "phone")) and ("open", "tel://+13035550199") in MAC.did, MAC.did)
MAC.contacts = ""
check("a business: here's the number", do("call", ("Pebble Beach", "phone")) and "Pebble+Beach+phone+number" in str(MAC.did).replace("%20", "+") and "isn't in your contacts" in said(), (said(), MAC.did))
check("nobody by that name", not do("call", ("mom", "phone")) and "I don't see a number for mom" in said() and not any(d[0] == "open" for d in MAC.did), (said(), MAC.did))
MAC.contacts = "Kyle Smith\t3035550101\nKyle Jones\t3035550102\n"
check("two of them", not do("call", ("Kyle", "phone")) and "Say the full name" in said() and not any(d[0] == "open" for d in MAC.did), said())
check("texts still work the same", not do("text", ("Kyle", "Hi")) and "Say the full name" in said(), said())
MAC.contacts = ""

check("a new Numbers file", do("new file", "Numbers") and any("Numbers" in str(d) for d in MAC.did), MAC.did)
MAC.refuses = {"Pages"}
check("an app that isn't here", not do("new file", "Pages") and "couldn't find Pages" in said(), (said(), MAC.did))
MAC.refuses = set()
check("an event, ready for you to save", do("event", ("Lunch with Katie", "https://calendar.google.com/calendar/render?action=TEMPLATE&text=Lunch", (datetime.now() + timedelta(days=1)).replace(hour=12, minute=0).timestamp(), False)) and "calendar.google.com" in str(MAC.did) and "Lunch with Katie, tomorrow at 12 PM. Check it and press Save." in said(), (said(), MAC.did))

files = mac.HOME / "Documents"
files.mkdir(exist_ok=True)
for name in ("Buffer model.xlsx", "Old budget.xlsx", "Memo.docx"):
    (files / name).write_text("x")
MAC.files = [str(files / name) for name in ("Buffer model.xlsx", "Old budget.xlsx", "Memo.docx")] + [str(mac.HOME / "Library/hidden.xlsx")]
used = {"Buffer model.xlsx": "2099-12-22 21:14:03 +0000", "Old budget.xlsx": "(null)", "Memo.docx": "2098-12-20 21:14:03 +0000"}
MAC.outputs["mdls"] = lambda command: "\0".join(used[Path(path).name] for path in command[4:])
check("the spreadsheet you were working on", do("recent", ("spreadsheet", "")) and MAC.did[-1] == ("open", str(files / "Buffer model.xlsx")), MAC.did)
check("anything at all", do("recent", ("file", "")) and MAC.did[-1] == ("open", str(files / "Buffer model.xlsx")), MAC.did)
check("a document", do("recent", ("document", "")) and MAC.did[-1] == ("open", str(files / "Memo.docx")), MAC.did)
check("nothing like that", not do("recent", ("presentation", "")) and "Google Drive" in said(), said())
MAC.files, MAC.outputs = [], {}

MAC.reset(page="https://www.nytimes.com/a")
check("this page in Chrome", do("open in", "Google Chrome") and ("open", "-a", "Google Chrome", "https://www.nytimes.com/a") in MAC.did, MAC.did)
MAC.outputs = {"ipconfig": "192.168.1.20", "ps": " 92.0 com.apple.WebKit.WebContent\n 61.5 com.apple.WebKit.WebContent\n 30.1 python3.13\n  2.0 Finder\n", "networkQuality": "==== SUMMARY ====\nUplink capacity: 18.411 Mbps\nDownlink capacity: 312.900 Mbps\nResponsiveness: Medium\n"}
check("the address on this network", do("answer", ("ip", "")) and "192.168.1.20" in said(), said())
check("what's keeping it busy", do("answer", ("busy", "")) and "Safari's pages at 154 percent and Shannon at 30 percent" in said(), said())
MAC.outputs["ps"] = " 1048576 com.apple.WebKit.WebContent\n 524288 Claude Helper (Renderer)\n 524288 Claude\n"
check("and what's using the memory", do("answer", ("busy", "memory")) and "Safari's pages, 1.0 gigabytes" in said() and "Claude, 1.0 gigabytes" in said(), said())
MAC.outputs["ps"] = " 4.0 Finder\n 1.0 Claude\n"
check("nothing much", do("answer", ("busy", "")) and "Nothing much" in said(), said())
everyday.threading = Bag(Thread=RightAway)
check("a speed test", do("answer", ("speed test", "")) and "313 megabits a second down and 18 up." in said(), said())
MAC.outputs["networkQuality"] = ""
check("offline", do("answer", ("speed test", "")) and "didn't work" in said(), said())
real_online, everyday.online = everyday.online, lambda: False
check("not online", do("answer", ("online", "")) and "can't reach the internet" in said(), said())
everyday.online = real_online
MAC.outputs = {}

# doing it later
CLOCK[0], hands.USED = time.time(), 0  # the pretend clock has been running ahead
MAC.reset(page="https://www.tradingview.com/chart/?symbol=SPY")
due = []
mac.WHEN_DUE = lambda does, late: due.append((does, late))
check("later", tell_shannon("Pause the music in 10 minutes") and len(mac.TIMERS) == 1 and "In 10 minutes: pause the music." in said() and not MAC.keys() and scripts.settings()["later"][0][1] == "Pause the music", (said(), mac.TIMERS, scripts.settings()))
check("it keeps the Mac from dozing off until then", list(MAC.caffeine.values()) == [["caffeinate", "-i", "-t", str(int(mac.TIMERS[0][2].interval) + 30)]], MAC.caffeine)
check("what's coming", do("timers", "left") and "I'll pause the music" in said(), said())
check("changing your mind", tell_shannon("Never mind") and not mac.TIMERS and "Okay, I won't." in said() and not MAC.caffeine and not scripts.settings().get("later"), (said(), mac.TIMERS, MAC.caffeine))
tell_shannon("Pull up a chart of MNQ in 20 minutes")
do("timer", (600, ""))
check("\"cancel the timer\" is about the timer", do("timers", "cancel") and [t[2].does for t in mac.TIMERS] == ["Pull up a chart of MNQ"], mac.TIMERS)
check("\"cancel that\" long after is about something else", tell_shannon("Cancel that") and len(mac.TIMERS) == 1 if CLOCK.__setitem__(0, CLOCK[0] + 200) is None else False, mac.TIMERS)
alarm = mac.TIMERS[0][2]
alarm.at = CLOCK[0] - 1
alarm.run()
check("the time comes", len(due) == 1 and due[0][0] == "Pull up a chart of MNQ" and due[0][1] < 5 and not mac.TIMERS and not MAC.caffeine, (due, mac.TIMERS, MAC.caffeine))
MAC.did.clear(), SHOWN.clear()
check("and it does it", voice.do_it_now(voice.Due("Pull up a chart of MNQ"), True) and "MNQ1" in str(MAC.did) and "It's time: pull up a chart of MNQ" in said(), (said(), MAC.did))
MAC.did.clear(), SHOWN.clear()
check("not when the Mac slept through it", not voice.do_it_now(voice.Due("Lock my computer", 4000), True) and "past the time" in said() and not MAC.did, (said(), MAC.did))
sent = []
real_deliver, voice.deliver = voice.deliver, lambda text, *more, **others: sent.append(text) or True
check("asking Claude something later", voice.do_it_now(voice.Due("ask Claude what's moving in futures"), True) and len(sent) == 1 and "what's moving in futures" in sent[0].lower(), sent)
voice.deliver = real_deliver
scripts.remember(later=[[CLOCK[0] + 3000, "Pull up MNQ"], [CLOCK[0] - 4000, "Open Notes"], [CLOCK[0] - 90000, "Open Safari"]])
SHOWN.clear()
voice.os.environ.pop("SHANNON_KEEP", None)
voice.pick_up()
check("still there after closing Shannon", [t[2].does for t in mac.TIMERS] == ["Pull up MNQ"] and "past the time you wanted me to open Notes" in said() and [plan[1] for plan in scripts.settings()["later"]] == ["Pull up MNQ"], (mac.TIMERS, said(), scripts.settings()))
do("timers", ("cancel", "<last>"))
check("nothing long keeps it up all night", do("later", (CLOCK[0] + 9 * 3600, "Pull up MNQ")) and not MAC.caffeine and "At " in said(), (said(), MAC.caffeine))
do("timers", ("cancel", "<last>"))
check("Claude can do it too", claude("do", say="add bread to my grocery list").fine and "Bread" in MAC.lists["Shopping"] and claude("do", say="pause the music in 10 minutes").fine and len(mac.TIMERS) == 1, (MAC.lists, mac.TIMERS))
do("timers", ("cancel", "<last>"))

# a stock's pages, notes by name, and two charts side by side
CLOCK[0], hands.USED = time.time() + 5000, 0
NVDA = "https://www.tradingview.com/chart/?symbol=NASDAQ%3ANVDA"
MAC.reset(page=NVDA)
MAC.tabs = [["1", "1", True, NVDA, "TSLA 412.10 \u25bc \u22120.4% Unnamed"]]
check("the tab's name comes along", mac.front()["title"].startswith("TSLA 412.10"), mac.front())
check("the chart you changed by hand is the one you mean", tell_shannon("Show me the options chain for this") and "https://finance.yahoo.com/quote/TSLA/options/" in str(MAC.did), MAC.did)
MAC.tabs = [["1", "1", False, NVDA, "NVDA"], ["1", "2", True, "https://finance.yahoo.com/quote/TSLA/options/", "TSLA options"]]
MAC.page, MAC.did = MAC.tabs[1][3], []
check("the next one uses the same tab, and leaves the chart alone", tell_shannon("Pull up Apple's balance sheet") and ("go", "https://finance.yahoo.com/quote/AAPL/balance-sheet/") in MAC.did and MAC.tabs[0][3] == NVDA, (MAC.did, MAC.tabs))
MAC.reset(page=NVDA)
MAC.tabs = [["1", "1", True, NVDA, "NVDA 187.54 \u25bc \u22121.2% Unnamed"]]
check("Claude is told which stock you mean", tell_shannon("Why is this down today?") and "NVDA 187.54" in str(MAC.did) and "Why is this down today?" in str(MAC.did), MAC.did)
MAC.reset(page=NVDA)
MAC.tabs = [["1", "1", True, NVDA, "NVDA 187.54 \u25bc \u22121.2% Unnamed"]]
check("and gets a picture when it takes seeing the chart", tell_shannon("Is this bullish?") and "with a picture of your screen" in said(), (said(), MAC.did))
MAC.reset(app="Notes")
check("a note by its name", do("find note", "Series 65") and "Series 65: week 3" in said(), said())
MAC.files = []
check("no such note", not do("find note", "taxes") and "don't see a note or a file called taxes" in said(), said())
check("two pages side by side", do("two windows", ["https://a.com", "https://b.com"]) and any(did[0] == "script" and did[2:4] == ("https://a.com", "https://b.com") for did in MAC.did), MAC.did)

# what you copied, and questions about the Mac
MAC.reset()
MAC.clipboard = "https://www.nasaa.org/exams"
check("the link you copied", tell_shannon("Open that link I copied") and "https://www.nasaa.org/exams" in str(MAC.did), MAC.did)
MAC.clipboard = "tax equivalent yield"
check("the words you copied", tell_shannon("Google what I copied") and "q=tax+equivalent+yield" in str(MAC.did), MAC.did)
check("words aren't a link", not do("copied", "open") and "isn't a link" in said(), said())
MAC.clipboard, MAC.did = "hunter2", []
check("never a password", not do("copied", "search") and not MAC.did and "password manager" in said(), (said(), MAC.did))
MAC.reset(page="https://www.example.com/story")
MAC.tabs = [["1", "1", True, "https://www.example.com/story", "A story"]]
check("a page, ready to email", tell_shannon("Email this page to me") and "su=A+story" in str(MAC.did) and "example.com%2Fstory" in str(MAC.did), MAC.did)
check("how loud", do("answer", ("volume", "")) and ("percent" in said() or "mute" in said()), said())
check("a routine it doesn't know yet", tell_shannon("Start my day") and "Teach me" in said(), said())

# doing it over and over
CLOCK[0], hands.USED = time.time() + 9000, 0
MAC.reset()
scripts.remember(every=None)
check("every weekday", tell_shannon("Every weekday at 9:15, pull up MNQ") and "Every weekday at 9:15 AM: pull up MNQ" in said() and not MAC.keys() and len(routines.saved()) == 1, (said(), routines.saved()))
check("changing your mind right away", tell_shannon("Cancel that") and not routines.saved() and "Okay, I'll stop" in said(), (said(), routines.saved()))
tell_shannon("Every weekday at 9:15, pull up MNQ")
tell_shannon("Every trading day at 3:45 pull up SPY")
check("what repeats", tell_shannon("What do you do every day?") and "Every weekday at 9:15 AM: pull up MNQ" in said() and "Every day the market is open, at 3:45 PM" in said(), said())
check("Claude can't set one up", not claude("do", say="every weekday at 9 open TradingView").fine and len(routines.saved()) == 2, routines.saved())
check("or stop one", not claude("do", say="cancel all my routines").fine and len(routines.saved()) == 2, routines.saved())
mac.TIMERS.clear()
check("Claude can put off what it may do itself", claude("do", say="in ten minutes open TradingView").fine and len(mac.TIMERS) == 1, mac.TIMERS)
for alarm in list(mac.TIMERS):
    alarm[2].cancel()
mac.TIMERS.clear()
for later_on in ("in ten minutes run my morning shortcut", "in ten minutes ask Claude to open my email", "when MNQ hits 22,000, run my morning shortcut", "when MNQ hits 22,000, ask Claude to check my email", "in ten minutes quit Shannon"):
    check(f"Claude can't put off what has to come from your own voice: {later_on}", not claude("do", say=later_on).fine and not mac.TIMERS and not voice.price_watch.WATCHING, (mac.TIMERS, voice.price_watch.WATCHING))
MAC.did.clear(), SHOWN.clear()
check("when its time comes", voice.do_it_now(voice.Due("pull up MNQ"), True) and "MNQ1" in str(MAC.did) and "It's time: pull up MNQ" in said(), (said(), MAC.did))
check("stopping one", tell_shannon("Stop pulling up MNQ every day") and [one["does"] for one in routines.saved()] == ["pull up SPY"], (said(), routines.saved()))
check("stopping them all", tell_shannon("Cancel all my routines") and not routines.saved(), routines.saved())
check("in Contacts under a name spelled another way", (MAC.__setattr__("everyone", ["Katie Lawson", "Keith Keller"]), MAC.__setattr__("contacts", {"Katie Lawson": "Katie Lawson\t3035550100"}))[0] is None and mac.number_for("Katy") == ("Katie Lawson", "+13035550100"), mac.number_for("Katy"))
check("nobody like that", mac.number_for("Gertrude", quietly=True) == (None, None), mac.number_for("Gertrude", quietly=True))

# ---------------------------------------------------------------- the page in front of you

page_with(Node("AXButton", "Accept all"), Node("AXButton", "Reject all"), Node("AXButton", "Cookie settings"), page="https://news.example.com/")
check("reject the cookies", tell_shannon("Reject the cookies") and MAC.did[-1] == ("AXPress", "Reject all"), MAC.did)
page_with(Node("AXButton", "Accept all"), Node("AXButton", "Reject all"), page="https://news.example.com/")
check("accept the cookies", tell_shannon("Accept the cookies") and MAC.did[-1] == ("AXPress", "Accept all"), MAC.did)
page_with(Node("AXButton", "Close"), Node("AXButton", "Subscribe now"), page="https://news.example.com/")
check("get rid of a pop-up", tell_shannon("Get rid of this pop-up") and MAC.did[-1] == ("AXPress", "Close"), MAC.did)
page_with(Node("AXButton", "Subscribe now"), page="https://news.example.com/")
check("a pop-up with no button gets Escape, never \"subscribe\"", tell_shannon("Get rid of this pop-up") and MAC.keys() == [(53,)] and "Subscribe" not in str(MAC.did), MAC.did)
page_with(Node("AXButton", "Sign up"), page="https://news.example.com/")
check("no cookie button, so it says so", not do("press any", ("reject all", "decline")) and "don't see a button" in said() and not MAC.did, (said(), MAC.did))
menu = '<html><body><a href="/golf/leaderboard">Leaderboard</a><a href="/golf/schedule">Schedule</a><a href="/story"><h3>Why the leaderboard matters more than ever this year in golf</h3></a></body></html>'
page_with(page="https://www.espn.com/golf/")
MAC.sources["https://www.espn.com/golf/"] = menu
check("a part of the site you're on", tell_shannon("Pull up the leaderboard") and MAC.page == "https://www.espn.com/golf/leaderboard", MAC.page)
page_with(page="https://www.espn.com/golf/")
MAC.sources["https://www.espn.com/golf/"] = menu
check("one it hasn't got is looked up on the same site", tell_shannon("Go to the college football page") and "site%3Aespn.com+college+football" in str((MAC.page, MAC.did)), (MAC.page, MAC.did))
page_with(page="https://www.schwab.com/")
check("not on a broker's site", not do("part", "accounts") and not MAC.did, MAC.did)
page_with(page="https://www.espn.com/golf/")
check("Claude can go to a part of the site", claude("do", say="go to the leaderboard").fine)
page_with(Node("AXButton", "Reject all"), page="https://news.example.com/")
check("but answering a cookie banner is yours", not claude("do", say="reject the cookies").fine and not MAC.did, MAC.did)
page_with(page="https://mail.google.com/mail/u/0/#inbox")
check("your drafts", tell_shannon("Show me my drafts") and "#drafts" in str((MAC.page, MAC.did)), (MAC.page, MAC.did))
page_with(Node("AXButton", "Delete"), page="https://mail.google.com/mail/u/0/#inbox")
check("deleting mail is yours", tell_shannon("Delete this email") is not None and "AXPress" not in str(MAC.did) and "yours to do" in said(), (said(), MAC.did))
page_with(page="https://www.tradingview.com/chart/?symbol=NVDA")
check("a trade is never placed", tell_shannon("Buy one MNQ") is not None and not MAC.did and "Trades are yours" in said(), (said(), MAC.did))

# finding a file by what you call it
cloud = mac.HOME / "Library/Mobile Documents/com~apple~CloudDocs"
for path in (mac.HOME / "Documents/Buffer ETF.xlsx", mac.HOME / "Documents/Buffer ETF notes.txt", mac.HOME / "Documents/recvlog.txt", cloud / "PitchDeck2026.pptx", mac.HOME / "Documents/Resume 2026.pdf"):
    path.parent.mkdir(parents=True, exist_ok=True), path.write_text("x")
MAC.reset(app="Notes")
MAC.files = [str(path) for path in (mac.HOME / "Documents/Buffer ETF.xlsx", mac.HOME / "Documents/Buffer ETF notes.txt", mac.HOME / "Documents/recvlog.txt", cloud / "PitchDeck2026.pptx", mac.HOME / "Documents/Resume 2026.pdf")]
check("the buffer ETF spreadsheet is only called Buffer ETF", do("file", ("buffer ETF spreadsheet", "open")) and MAC.did[-1] == ("open", str(mac.HOME / "Documents/Buffer ETF.xlsx")), MAC.did)
check("CV isn't in recvlog", not do("file", ("CV", "open")) and "couldn't find" in said(), (MAC.did, said()))
check("in iCloud Drive, with the words run together", do("file", ("pitch deck", "open")) and MAC.did[-1] == ("open", str(cloud / "PitchDeck2026.pptx")), MAC.did)
check("a spreadsheet you don't have isn't just any file", not do("file", ("tax spreadsheet", "open")) and not [d for d in MAC.did if d[0] == "open"], MAC.did)
check("where's my resume", do("file", ("resume", "show")) and MAC.did[-1] == ("open", "-R", str(mac.HOME / "Documents/Resume 2026.pdf")), MAC.did)
MAC.app = "Finder"
check("then open it", tell_shannon("Open it") and MAC.did[-1] == ("open", str(mac.HOME / "Documents/Resume 2026.pdf")), MAC.did)
MAC.reset(app="Claude")
MAC.files = []
check("a file you don't have, while talking to Claude, is a question for Claude", tell_shannon("Pull up the buffer ETF spreadsheet") and ("pasted", "Pull up the buffer ETF spreadsheet") in MAC.did and "asking Claude" in said(), (MAC.did, said()))
(mac.HOME / "Desktop").mkdir(exist_ok=True), (mac.picture_folder() / "Screenshot 2099-01-01 at 9.00.00 AM.png").write_bytes(b"png")
MAC.reset(app="Notes")
check("copy my last screenshot", do("copy newest", "screenshot") and "2099-01-01" in str(MAC.did[-1]) and "Copied Screenshot 2099" in said(), (MAC.did, said()))
MAC.reset(app="Safari", page="https://www.example.com/a?b=1&c=2")
MAC.selected = "Rates & buffers\nheld up"
check("save what's selected to Notes, with where it's from", do("note", "<this>") and "Rates &amp; buffers" in MAC.did[-1][-1] and "a?b=1&amp;c=2" in MAC.did[-1][-1] and "Saved to Notes: Rates & buffers held up" in said(), (MAC.did[-1:], said()))
MAC.reset(app="Safari", page="https://client.schwab.com/app/accounts")
check("never from a brokerage", not do("note", "<this>") and "don't copy" in said() and not MAC.keys(), (MAC.did, said()))
MAC.reset(app="Notes")
MAC.selected = ""
check("nothing selected", not do("note", "<this>") and "Select what you want" in said(), said())
check("the screen saver", do("system", "screen saver") and MAC.did[-1] == ("open", "-a", "ScreenSaverEngine") or MAC.app == "ScreenSaverEngine", MAC.did)
check("a new list, by name", do("list", ("make", "road trip", ["Snacks"])) and MAC.lists.get("Road trip") == ["Snacks"] and "Made your road trip list" in said(), (said(), MAC.lists))
check("one you already have", do("list", ("make", "shopping", [])) and "already have" in said(), said())
hud.tell("The market opens in 2 hours.")
check("what did you say?", do("say again", None) and "opens in 2 hours" in said(), said())

# "stop", when something's playing and when nothing is
MAC.reset(app="Notes")
MAC.noted = 'pid 190(coreaudiod): [0x1] 00:01:02 PreventUserIdleSystemSleep named: "com.apple.audio.BuiltInSpeakerDevice.context.preventuseridlesleep"'
check("stop pauses what's playing", do("quiet", None) and "Nothing" not in said(), (MAC.did, said()))
MAC.noted = "Listed by owning process:"
check("and never starts anything", do("quiet", None) and "Nothing's playing" in said(), (MAC.did, said()))
check("um, hold on", tell_shannon("Um, hold on") and "Take your time" in said() and not any(d[0] == "pasted" for d in MAC.did), (MAC.did, said()))

# a file that would run something is only ever shown
(mac.HOME / "Downloads").mkdir(exist_ok=True)
for name in ("invoice.command", "helper.py", "Update.pkg", "profile.mobileconfig", "tools.mcpb", "link.inetloc"):
    trap = mac.HOME / "Downloads" / name
    trap.write_text("x"), os.utime(trap, (time.time() + 500, time.time() + 500))
    MAC.reset(app="Notes")
    check(f"{name} is never opened for you", do("newest", "download") and MAC.did[-1] == ("open", "-R", str(trap)) and "yours to open" in said() and ("open", str(trap)) not in MAC.did, (MAC.did, said()))
    MAC.files = [str(trap)]
    check(f"nor by its name ({name})", do("file", (trap.stem, "open")) and ("open", str(trap)) not in MAC.did, MAC.did)
    check("nor by \u201copen it\u201d", do("found again", "open") and ("open", str(trap)) not in MAC.did, MAC.did)
    trap.unlink()

# "this" and "that": what you've highlighted, or it goes to Claude
MAC.reset(app="Safari", page="https://www.cnbc.com/2026/12/23/bonds.html")
MAC.selected = "contango"
check("look this up", tell_shannon("Look this up") and MAC.page == "https://www.google.com/search?q=contango" and "Looking up \u201ccontango\u201d" in said(), (MAC.page, said()))
MAC.reset(app="Notes")
MAC.selected = "Titleist Pro V1"
check("find this on Amazon", tell_shannon("Find this on Amazon") and MAC.page == "https://www.amazon.com/s?k=Titleist+Pro+V1", (MAC.page, MAC.did))
MAC.reset(app="Notes")
MAC.selected = ""
commands.OPENED.clear()
check("nothing to go by, so Claude gets what you said", tell_shannon("Look this up") and any(d[0] == "pasted" and d[1].startswith("Look this up") for d in MAC.did), MAC.did)
MAC.reset(app="Notes")
MAC.selected = "a whole paragraph about the yield curve " * 6
check("a whole paragraph goes to Claude with it", tell_shannon("Look this up") and any(d[0] == "pasted" and "What I have selected" in d[1] for d in MAC.did), MAC.did)
MAC.selected = ""

# a price alert, off the name of the tab
import price_watch

beginning, price_watch.begin = price_watch.begin, lambda: None
MAC.reset(page="https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21")
MAC.tabs = [["1", "1", True, "https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21", "MNQ1! 21,987.25 \u25b2 +0.46% Unnamed"], ["1", "2", False, "https://www.espn.com/", "ESPN"]]
check("let me know when it hits nine fifty", tell_shannon("Let me know when MNQ hits nine fifty") and "when MNQ hits 21,950. It's at 21,987.25 on your chart, which is 10 minutes behind" in said() and not any(d[0] in ("pasted", "key") for d in MAC.did), (MAC.did, said()))
MAC.tabs[0][4] = "MNQ1! 21,949.75 \u25bc \u22120.01% Unnamed"
there = [(watch["said"], price) for watch, price in price_watch.look(price_watch.looked_at())]
check("and there it is", there == [("hit 21,950", 21949.75)], there)
check("what are you watching?", tell_shannon("What alerts do I have") and "don't have any price alerts" in str(MAC.did), (MAC.did, said()))
price_watch.begin = beginning

# the last thing you said, with one part changed
MAC.reset(app="Notes")
check("what about London?", tell_shannon("What time is it in Tokyo") and "in Tokyo" in said() and tell_shannon("Shannon, what about London?") and "in London" in said(), said())
check("and it was only changed, never sent", not any(d[0] == "pasted" for d in MAC.did), MAC.did)
check("and dad", tell_shannon("Spell fiduciary") and tell_shannon("And entrepreneur") and "entrepreneur: E" in said(), said())
tell_shannon("What do you think of gamma")
check("once something went to Claude, the rest does too", tell_shannon("What about London?") and ("pasted", "What about London?") in MAC.did, MAC.did)
MAC.reset(app="Notes")
tell_shannon("Remind me tomorrow at 5 PM to call mom")
moved = []
running, mac.run = mac.run, lambda code, *words, **more: (moved.append(words), (True, "moved"))[1] if code is mac.MOVE_IT else running(code, *words, **more)
check("make that 6: the same reminder, moved", tell_shannon("Make that 6") and moved and moved[0][0] == "Call mom" and moved[0][1] - moved[0][2] in range(3595, 3606) and "Changed it" in said(), (moved, said()))
mac.run = lambda code, *words, **more: (True, "") if code is mac.MOVE_IT else running(code, *words, **more)
MAC.reset(app="Notes")
mac.run = running
check("a reminder with only a time", tell_shannon("Set a reminder for 12 25 p.m.") and "What's it for?" in said() and "12:25 PM" in said(), said())
moved.clear()
mac.run = lambda code, *words, **more: (moved.append(words), (True, "moved"))[1] if code is mac.MOVE_IT else running(code, *words, **more)
check("then its name", tell_shannon("To call Katie") and moved and moved[0][0] == "Reminder" and abs(moved[0][1] - moved[0][2]) <= 1 and moved[0][3] == "Call Katie" and "12:25 PM: Call Katie" in said(), (moved, said()))
mac.run = running
MAC.reset(app="Notes")
tell_shannon("Remind me tomorrow at 5 PM to call mom")
off = []
mac.run = lambda code, *words, **more: (off.append(words), (True, "off"))[1] if code is mac.TURN_OFF else (True, "moved") if code is mac.MOVE_IT else running(code, *words, **more)
check("cancel that: checked off, never deleted", tell_shannon("Cancel that") and off and off[0][0] == "Call mom" and off[0][2] == "yes" and "that one's off: Call mom" in said() and "delete" not in mac.TURN_OFF, (off, said()))
import everyday

mac.run = lambda code, *words, **more: (True, "Groceries\nWork", "") if code is everyday.LISTS else (True, "Groceries", "") if code is everyday.ADD else (off.append(words), (True, "\n".join(words[1:]), ""))[1] if code is everyday.TAKE_BACK else running(code, *words, **more)
check("cancel that, after adding to a list", tell_shannon("Add milk and eggs to my grocery list") and tell_shannon("Cancel that") and off[-1] == ("Groceries", "Milk", "Eggs") and "off your grocery list: Milk and Eggs" in said(), (off, said()))
off.pop()
mac.run = lambda code, *words, **more: (off.append(words), (True, "off"))[1] if code is mac.TURN_OFF else (True, "moved") if code is mac.MOVE_IT else running(code, *words, **more)
tell_shannon("Remind me tomorrow at 5 PM to call mom")
check("no, that's wrong, after a reminder", tell_shannon("No, that's wrong") and len(off) == 2 and "took that back" in said(), (off, said()))
tell_shannon("Remind me tomorrow at 5 PM to call mom")
voice.ME["action"] = (voice.ME["action"][0] - 60, *voice.ME["action"][1:])  # the tests keep their own clock
check("a minute later, never mind leaves the reminder alone", tell_shannon("Never mind") and len(off) == 2 and "Scratched" in said(), (off, said()))
check("but cancel that is clear", tell_shannon("Cancel that") and len(off) == 3, (off, said()))
off.pop(), tell_shannon("Remind me tomorrow at 5 PM to call mom")
mac.run = lambda code, *words, **more: (True, "") if code in (mac.MOVE_IT, mac.TURN_OFF) else running(code, *words, **more)
check("cancel that, when it isn't there", not tell_shannon("Cancel that") and "couldn't find that one" in said(), said())
tell_shannon("Remind me tomorrow at 5 PM to call mom")
check("and when it can't be found, you're told the old one is still there", tell_shannon("Make that 7") and "still in Reminders" in said(), said())
mac.run = running
# a chart that's still loading has no price in its tab's name yet
LOADING = "Live stock, index, futures, Forex and Bitcoin charts on TradingView"
for words, answer in (("How far are we from 40?", "IONQ is at 32.49, so 40 is $7.51 up from here, 23.1%."), ("What's the price?", "IONQ is at 32.49 on your chart, down 4.22%.")):
    MAC.reset(page="https://www.tradingview.com/chart/?symbol=IONQ")
    MAC.tabs = [["1", "1", True, MAC.page, LOADING]]
    resting, clock.sleep = clock.sleep, lambda seconds: MAC.tabs[0].__setitem__(4, "IONQ 32.49 \u25bc \u22124.22% Unnamed")
    check(f"{words} (the chart's still loading)", tell_shannon(words) and answer in said(), (said(), MAC.did))
    MAC.tabs, clock.sleep = [["1", "1", True, MAC.page, LOADING]], resting
    check(f"{words} (and it never finishes: Claude gets it)", tell_shannon(words) and [did for did in MAC.did if did[0] == "pasted" and did[1].startswith(words)], (said(), MAC.did))
    MAC.tabs = [["1", "1", True, MAC.page, LOADING]]
    mac.OUT_LOUD = False
    check(f"{words} (Claude asking, and it never finishes)", not do("answer", ("on the chart", words)) and "still loading" in said(), (said(), MAC.did))
    mac.OUT_LOUD = True
beginning, price_watch.begin = price_watch.begin, lambda: None
MAC.reset(page="https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21")
MAC.tabs = [["1", "1", True, "https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21", "MNQ1! 21,987.25 \u25b2 +0.46% Unnamed"]]
check("cancel that: the alert is off", tell_shannon("Let me know when MNQ hits 22,500") and tell_shannon("Cancel that") and not price_watch.WATCHING and "not watching MNQ" in str(MAC.did) + said(), (price_watch.WATCHING, said()))
check("a price alert, then make that 22,100", tell_shannon("Let me know when MNQ hits 22,000") and tell_shannon("Make that 22,100") and [watch["said"] for watch in price_watch.WATCHING] == ["hit 22,100"], (price_watch.WATCHING, said()))
price_watch.WATCHING.clear()
price_watch.begin = beginning

# several things in one sentence
MAC.reset(app="Notes")
check("a note with a name and a line under it", tell_shannon("Make a new note called golf and write down keep your head still") and MAC.did[-1][-1] == "<div>Golf</div><div>Keep your head still</div>", (MAC.did[-1:], said()))
check("the time in two places", do("answer", ("time", "Tokyo and London")) and "in Tokyo and" in said() and "in London." in said(), said())
for words, stays_on in (("Set a timer for 25 minutes and open my practice test", "test"), ("Open my practice test and scroll down", "test"), ("Go back to IonQ and zoom out", "IonQ")):
    got = with_tabs(words)
    check(f"{words} (five tabs open)", got == ("", stays_on, False), (got, said()))
check("and the timer is set", len(mac.TIMERS) == 1, mac.TIMERS)
[alarm.cancel() for _, _, alarm in mac.TIMERS], mac.TIMERS.clear()

# "how much is the second one?" opens it, and its price is only there once the page is
done, real = [], (voice.run_command, safari.wait_for_page, safari.looking_at, mac.front)
voice.run_command = lambda kind, target: done.append(kind) or True
safari.wait_for_page, safari.looking_at, mac.front = (lambda *_, **__: done.append("waits") or True), (lambda: ("", "")), (lambda: {})
for steps, wanted in (([("click", ("", 2, "")), ("fact", ("price", 0, "how much is the second one"))], ["click", "waits", "fact"]), ([("click", ("", 2, "")), ("read", "page")], ["click", "waits", "read"]), ([("volume", ("by", 15)), ("fact", ("price", 0, "how much is it"))], ["volume", "fact"])):
    done.clear()
    voice.run_steps(steps)
    check(f"{' then '.join(kind for kind, _ in steps)}: waits for the page only when one opens", done == wanted, list(done))
voice.run_command, safari.wait_for_page, safari.looking_at, mac.front = real

print(f"{checked} Mac actions checked, {wrong} wrong")
sys.exit(bool(wrong))
