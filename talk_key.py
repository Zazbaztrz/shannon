"""The key you hold to talk.

A Mac stops telling a program about keys when it was too busy to answer in time, and it never starts again by itself. For something
that runs all day, that's a key that quietly stops working. So this keeps an eye on it: it switches the listening back on, and if
you let go while it was off, it notices that too.
"""

import threading

from pynput import keyboard

NOW = []  # the one that's listening, for the self-check
SWITCHED_OFF = (0xFFFFFFFE, 0xFFFFFFFF)  # the Mac's own messages that it has stopped passing keys on
RIGHT_OPTION = 61  # the key's number on a Mac


def really_down():
    """True if right Option is down right now, going by the keyboard itself."""
    import Quartz

    return bool(Quartz.CGEventSourceKeyState(Quartz.kCGEventSourceStateHIDSystemState, RIGHT_OPTION))


class Listener(keyboard.Listener):
    """pynput's listener, except that it comes back after the Mac switches it off."""

    tap = None

    def _create_event_tap(self):
        self.tap = super()._create_event_tap()
        return self.tap

    def _handler(self, proxy, kind, event, refcon):
        if kind & 0xFFFFFFFF in SWITCHED_OFF:
            self.switch_on()
            return event
        return super()._handler(proxy, kind, event, refcon)

    def switch_on(self):
        import Quartz

        Quartz.CGEventTapEnable(self.tap, True)

    def switched_off(self):
        import Quartz

        return self.tap is not None and not Quartz.CGEventTapIsEnabled(self.tap)


class TalkKey:
    """Calls changed(True) when you press the key and changed(False) when you let go. trouble(what) hears about it when that can't work."""

    def __init__(self, keys, changed, trouble=print, mac=True):
        self.keys, self.changed, self.trouble, self.mac = keys, changed, trouble, mac
        self.down, self.sure, self.let_go, self.over, self.listener, self.complained = False, False, 0, threading.Event(), None, False

    def start(self):
        NOW[:] = [self]
        self.listen()
        threading.Thread(target=self.watch, daemon=True).start()

    def listen(self):
        self.listener = Listener(on_press=lambda key: self.turned(key, True), on_release=lambda key: self.turned(key, False))
        self.listener.start()

    def turned(self, key, down):
        if key in self.keys and down != self.down:  # a held key says so again and again
            self.down, self.sure, self.let_go = down, False, 0
            self.changed(down)

    def working(self):
        return self.listener.is_alive() and self.listener.tap is not None and not self.listener.switched_off()

    def stop(self):
        self.over.set()
        self.listener.stop()

    def watch(self):
        while not self.over.wait(0.25):
            try:
                self.look()
            except Exception:  # whatever it is, the key itself matters more
                pass

    def look(self):
        """One look at whether everything still works."""
        if not self.listener.is_alive():
            if self.mac and self.listener.tap is None and not self.complained:
                self.complained = True
                self.trouble("I can't hear the talk key. Turn Terminal on in System Settings > Privacy & Security > Input Monitoring, then start me again.")
            if self.over.wait(10 if self.mac and self.listener.tap is None else 0):
                return
            self.listen()
            return
        if not self.mac:
            return
        if self.listener.switched_off():
            self.listener.switch_on()
        if not self.down:
            return
        if really_down():
            self.sure, self.let_go = True, 0  # so what the keyboard says can be trusted
        elif self.sure:
            self.let_go += 1
            if self.let_go >= 2:  # you let go, and the Mac didn't say so
                self.turned(next(iter(self.keys)), False)
