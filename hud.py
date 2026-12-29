"""The little message near the bottom of your screen, so you can see what Shannon heard without looking at Terminal.

The message window is a program of its own (python hud.py --window). It only shows what Shannon sends it and never takes
clicks or typing away from the app you're in. If it can't start, everything still prints in Terminal.
"""

import json
import queue
import subprocess
import sys
import threading
import time
from collections import deque

KEPT = globals()  # these survive when Shannon picks up new versions of its files
ONE_AT_A_TIME = threading.Lock()
WINDOW = KEPT.get("WINDOW")
ON = KEPT.get("ON", False)
OPENED = KEPT.get("OPENED", 0.0)  # when the window was last opened
SAID = KEPT.get("SAID", deque(maxlen=12))  # the last few messages, so Claude can be told what happened
BACK = KEPT.get("BACK") or queue.Queue()  # what the window answers when it's asked to measure something
ROW = 640  # how wide a message gets before it wraps


def start():
    """Opens the message window (Mac only)."""
    global WINDOW, ON, OPENED
    OPENED = time.time()
    try:
        WINDOW = subprocess.Popen(
            [sys.executable, __file__, "--window"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True)
        threading.Thread(target=lambda lines: [BACK.put(line) for line in lines], args=(WINDOW.stdout,), daemon=True).start()
        ON = True
    except OSError:
        ON = False
    return ON


def send(**message):
    global ON
    with ONE_AT_A_TIME:
        while ON and WINDOW is not None:
            try:
                WINDOW.stdin.write(json.dumps(message) + "\n")
                WINDOW.stdin.flush()
                return True
            except (OSError, ValueError):  # the window has closed, so open another. If that one closes right away too, leave it
                ON = time.time() - OPENED > 20 and start()
    return False


def working():
    return bool(ON and WINDOW is not None and WINDOW.poll() is None)


def show(words, seconds=3.0, lines=False):
    """Shows a message without printing it. 0 seconds leaves it up until the next one. A long one wraps, and keeps its paragraphs. So does a short one with lines."""
    short = " ".join(str(words).split())
    long = "\n".join(" ".join(line.split()) for line in str(words).split("\n") if line.strip())
    return send(say=short if len(short) <= 120 and not lines else long[:800], seconds=seconds)


def measure(words):
    """How big the window would make this message, without showing it: {"wide": 640, "tall": 92}. For the self-check."""
    while not BACK.empty():
        BACK.get_nowait()
    try:
        return json.loads(BACK.get(timeout=4)) if send(measure=str(words)) else None
    except (queue.Empty, ValueError):
        return None


def clear():
    return send(say="", seconds=0)


def rest(words):
    """What to show whenever there's nothing else to show, like "I'm listening". Nothing takes it away again."""
    return send(rest=str(words))


def number(tags):
    """Puts numbers on the screen: [(x, y, "1"), ...], measured from the top left corner. An empty list takes them away."""
    return send(tags=[[round(x), round(y), str(name)] for x, y, name in tags])


def tell(words, seconds=None):
    """Prints it, and shows it on the screen too."""
    SAID.append(str(words))
    print(words)
    show(words, seconds or min(7.0, 2.2 + len(str(words)) / 35))


# ---------------------------------------------------------------- the window itself

EVERYWHERE = 1 | 16 | 256  # on every desktop, staying put, and over full-screen apps


def run_window():
    from AppKit import NSAppearance, NSApplication, NSBackingStoreBuffered, NSColor, NSFont, NSMakeRect, NSPanel, NSScreen, NSTextField, NSVisualEffectView
    from PyObjCTools import AppHelper

    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(1)  # no Dock icon, and it never comes to the front

    def glass(rect, level):
        panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(rect, 128, NSBackingStoreBuffered, False)  # 128: never becomes the active window
        panel.setLevel_(level)
        panel.setOpaque_(False)
        panel.setBackgroundColor_(NSColor.clearColor())
        panel.setIgnoresMouseEvents_(True)
        panel.setHidesOnDeactivate_(False)
        panel.setReleasedWhenClosed_(False)
        panel.setCollectionBehavior_(EVERYWHERE)
        panel.setSharingType_(0)  # stays out of screenshots
        return panel

    def words_in(box, size, bold=False):
        label = NSTextField.labelWithString_("")
        label.setFont_(NSFont.boldSystemFontOfSize_(size) if bold else NSFont.systemFontOfSize_(size))
        box.addSubview_(label)
        return label

    message = glass(NSMakeRect(0, 0, 300, 44), 25)
    message.setHasShadow_(True)
    message.setAppearance_(NSAppearance.appearanceNamed_("NSAppearanceNameVibrantDark"))  # white words on dark glass, day or night
    back = NSVisualEffectView.alloc().initWithFrame_(NSMakeRect(0, 0, 300, 44))
    back.setMaterial_(13)  # the dark see-through look of the Mac's own messages
    back.setBlendingMode_(0)
    back.setState_(1)
    back.setWantsLayer_(True)
    back.layer().setCornerRadius_(14)
    back.layer().setMasksToBounds_(True)
    message.setContentView_(back)
    label = words_in(back, 15)
    label.setTextColor_(NSColor.whiteColor())
    label.setLineBreakMode_(4)
    page = NSTextField.wrappingLabelWithString_("")  # for anything too long for one line
    page.setFont_(NSFont.systemFontOfSize_(15))
    page.setTextColor_(NSColor.whiteColor())
    page.setSelectable_(False)
    page.setHidden_(True)
    back.addSubview_(page)
    showing = {"turn": 0, "tags": None, "rest": "", "resting": False}

    def hide(turn):
        if turn == showing["turn"]:
            put_down()

    def put_down():
        if showing["rest"]:
            say(showing["rest"], 0)
            showing["resting"] = True
        else:
            message.orderOut_(None)
            showing["resting"] = False

    def rest(words):
        idle = showing["resting"] or not message.isVisible()
        showing["rest"] = words
        if idle:
            put_down()

    def fit(words, room):
        """(what to write it on, how wide, how tall)."""
        label.setStringValue_(words)
        size = label.cell().cellSize()
        most = room.size.width - 120
        if "\n" not in words and size.width + 4 <= min(ROW, most):
            return label, size.width + 4, size.height
        try:
            page.setStringValue_(words)
            wrapped = page.cell().cellSizeForBounds_(NSMakeRect(0, 0, min(ROW, most), 10_000))
            if wrapped.height >= size.height:
                return page, min(ROW, most), wrapped.height
        except Exception:  # one long line is better than nothing
            pass
        return label, min(size.width + 4, most), size.height

    def say(words, seconds):
        showing["turn"] += 1
        showing["resting"] = False
        if not words:
            put_down()
            return
        room = NSScreen.mainScreen().visibleFrame()
        paper, wide, tall = fit(words, room)
        label.setHidden_(paper is not label)
        page.setHidden_(paper is not page)
        box = NSMakeRect(room.origin.x + (room.size.width - wide - 36) / 2, room.origin.y + 48, wide + 36, tall + 22)
        message.setFrame_display_(box, True)
        back.setFrame_(NSMakeRect(0, 0, wide + 36, tall + 22))
        paper.setFrame_(NSMakeRect(18, 11, wide, tall))
        message.orderFrontRegardless()
        if seconds:
            AppHelper.callLater(seconds, hide, showing["turn"])

    def tags(places):
        if showing["tags"] is not None:
            showing["tags"].orderOut_(None)
            showing["tags"] = None
        if not places:
            return
        whole = NSScreen.screens()[0].frame()  # places are measured down from the top of the main screen
        cover = glass(whole, 1000)
        for x, y, name in places:
            tag = words_in(cover.contentView(), 11, bold=True)
            tag.setStringValue_(f" {name} ")
            tag.setTextColor_(NSColor.blackColor())
            tag.setDrawsBackground_(True)
            tag.setBackgroundColor_(NSColor.systemYellowColor())
            size = tag.cell().cellSize()
            tag.setFrame_(NSMakeRect(max(0, x), whole.size.height - y - size.height, size.width, size.height))
        cover.orderFrontRegardless()
        showing["tags"] = cover

    def act(line):
        try:
            message = json.loads(line)
            if "tags" in message:
                tags(message["tags"])
            if "say" in message:
                say(message["say"], message.get("seconds", 3))
            if "rest" in message:
                rest(message["rest"])
            if "measure" in message:
                paper, wide, tall = fit(message["measure"], NSScreen.mainScreen().visibleFrame())
                print(json.dumps({"wide": round(wide), "tall": round(tall), "wraps": paper is page}), flush=True)
        except Exception as problem:  # a bad message is skipped, never fatal
            print(json.dumps({"problem": f"{type(problem).__name__}: {problem}"}), flush=True)

    def listen():
        for line in sys.stdin:
            AppHelper.callAfter(act, line)
        AppHelper.callAfter(app.terminate_, None)  # Shannon has quit

    threading.Thread(target=listen, daemon=True).start()
    app.run()


if __name__ == "__main__" and "--window" in sys.argv:
    run_window()
