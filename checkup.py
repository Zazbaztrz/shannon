"""Checks what Shannon can do on this Mac and writes it down in checkup.txt.

It runs by itself the first time you start a new version, or when you say "Shannon, run a checkup".
It only looks: nothing is opened, pressed or changed, and it doesn't write down what's on your screen.
"""

import hashlib
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import wave
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import median

import buttons
import commands
import ears
import facts
import hud
import lessons
import links
import mac
import meaning
import mic
import moments
import on_device
import price_watch
import quick
import replies
import safari
import scripts
import spotify
import voice_test

HERE = Path(__file__).resolve().parent
REPORT = HERE / "checkup.txt"
TIMES = HERE / "times.txt"
SAMPLES = ("Pull up a five minute chart of Nvidia.", "Search YouTube for golf tips and play the first one.", "Turn it down a little.")
MORE = (  # for comparing the graphics chip with the processor, once
    "Go to Target and look for lamps.", "Close this tab.", "Scroll down.", "Next tab.", "Set a timer for ten minutes.", "Remind me at five to call my mom.", "Click the second video.", "Now make it the daily.",
    "What do you think is the best way to explain buffer ETFs to someone who has never bought one before?", "I want to redo the first page so it's shorter, and move the numbers into a table at the end.")


def version():
    """Changes whenever any of Shannon's files does."""
    return hashlib.sha256(b"".join(path.read_bytes() for path in sorted([*HERE.glob("*.py"), HERE / "meanings.json"]) if path.exists() and not path.name.startswith(("my_words", "test_", "shannon_update")))).hexdigest()[:8]


THIS = version()  # the one that's running


def due():
    """True for a new version, or once the speech model has moved to the graphics chip or back."""
    report = REPORT.read_text(encoding="utf-8") if REPORT.exists() else ""
    return version() not in report or f"on {ears.ON}" not in report


def note_times(mic_took, held, heard, early, did, kind, parts=None):
    """How long each part of the last thing took. Only numbers and what kind of thing it was, never your words. It stays in this folder."""
    try:
        lines = TIMES.read_text(encoding="utf-8").splitlines()[-300:] if TIMES.exists() else []
        TIMES.write_text("\n".join([*lines, f"{datetime.now():%Y-%m-%d %H:%M}  {THIS}  mic {mic_took:.2f}  held {held:.2f}  heard {heard:.2f}{' early' if early else ''}  did {did:.2f}  {kind or 'nothing'}" + (f"  ({', '.join(f'{part} {took:.2f}' for part, took in parts.items())})" if parts else "")]) + "\n", encoding="utf-8")
    except OSError:
        pass


def times(most=60):
    """The latest of those: [(mic, held, heard, early, did, kind), ...], from this version if there are enough of them."""
    found = re.findall(r"^\S+ \S+  (\w+)  mic ([\d.]+)  held ([\d.]+)  heard ([\d.]+)( early)?  did ([\d.]+)  ([^(\n]+?)(?:  \(.*\))?$", TIMES.read_text(encoding="utf-8") if TIMES.exists() else "", re.M)
    new = [one for one in found if one[0] == THIS]
    return [(float(m), float(h), float(w), bool(e), float(d), k) for _, m, h, w, e, d, k in (new if len(new) >= 8 else found)[-most:]]


def how_fast():
    """"Shannon, how fast are you?" in one sentence, or "" if there's nothing to go by."""
    recent = times()
    if not recent:
        return ""
    heard, here = median(one[2] for one in recent), [one[4] for one in recent if one[5] not in ("claude", "nothing", "look")]
    counted = "the last thing you said" if len(recent) == 1 else f"your last {len(recent)}"
    then = "" if not here else ", and then it's done right away" if median(here) < 0.1 else f", and it's done {median(here):.1f} seconds after that"
    return f"I have your words {heard:.1f} seconds after you let go{then}. That's {'the middle of ' if len(recent) > 1 else ''}{counted}."


def ask(*command):
    done = scripts.command(command, capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def clips(phrases=SAMPLES):
    """The Mac's own voice reading a few commands."""
    import numpy as np

    with tempfile.TemporaryDirectory() as folder:
        for number, words in enumerate(phrases):
            spoken, sound = f"{folder}/{number}.aiff", f"{folder}/{number}.wav"
            scripts.command(["say", "-o", spoken, words], seconds=60, check=True, capture_output=True)
            scripts.command(["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", spoken, sound], seconds=60, check=True, capture_output=True)
            with wave.open(sound) as file:
                yield words, np.frombuffer(file.readframes(file.getnframes()), dtype="<i2").astype("float32") / 32768


def wake_them():
    """Pressing the key wakes the speech models up, and they're awake by the time you've said something. Returns how long that took."""
    import numpy as np

    start = time.time()
    if ears.IN_USE:
        ears.wake(ears.IN_USE[0])
    if quick.EAR is not None:
        quick.hear(np.random.default_rng(1).normal(0, 0.001, 16000).astype("float32"))
    return time.time() - start


def speech(hear, spoken):
    """What Shannon makes of them, and how long it takes: the sound first, then the words."""
    woke, right, took, heard = wake_them(), 0, [], []
    for words, audio in spoken:
        start = time.time()
        text = hear(audio)
        parts = ("quick", "sure") if ears.TOOK.get("alone") else ("quick", "sure", "listening", "deciding") if quick.EAR else ("listening", "deciding")
        took.append(f"{time.time() - start:.2f} s ({' + '.join(f'{ears.TOOK.get(part, 0):.2f}' for part in parts)})")
        right += commands.would_do(text) == commands.would_do(words)
        heard.append(text)
    return right == len(SAMPLES), f"{right} of {len(SAMPLES)} understood, {', '.join(took)} ({' | '.join(heard)}). They woke up in {woke:.2f} s"


def kinds_of_things(app):
    """What a window is made of, without what it says: "3 windows, 120 AXGroup, 80 AXStaticText"."""
    focused, everything = buttons.ask(app, "AXFocusedWindow", "AXWindows")
    main, _ = buttons.window(app)
    count = Counter(facts.role or "?" for facts in buttons.walk(main, most=12_000, seconds=4)) if main else Counter()
    return f"{len(everything or [])} windows, the main one is {buttons.Facts(focused).role if focused else 'missing'}, " + ", ".join(f"{number} {role}" for role, number in count.most_common(8))


def awake():
    """True when the screen is on and unlocked. Nobody can read a window otherwise, not even Shannon."""
    try:
        from Quartz import CGDisplayIsAsleep, CGMainDisplayID, CGSessionCopyCurrentDictionary
    except ImportError:
        return True
    return not (CGSessionCopyCurrentDictionary() or {}).get("CGSSessionScreenIsLocked") and not CGDisplayIsAsleep(CGMainDisplayID())


def low_power():
    """Low Power Mode makes everything on a Mac slower, and hearing you is no exception."""
    if re.search(r"lowpowermode\s+1", scripts.command(["pmset", "-g"], capture_output=True, text=True).stdout or ""):
        return None, "it's on, so your Mac takes longer to hear you. To have it only when you need it: System Settings > Battery > Low Power Mode > Only on Battery"
    return True, "off"


def noticing():
    """Whether it can tell when an app opens or closes, and how the battery is, for "whenever I open Zoom...". It never says which apps."""
    apps, which, power = moments.names_of(moments.asked_of("ps", "-axww", "-o", "comm=")), moments.asked_of("lsappinfo", "front").strip(), moments.battery_of(moments.asked_of("pmset", "-g", "batt"))
    seen = [f"{len(apps)} apps" if apps else "", "the one in front" if which else "", f"a battery at {power[0]}% that's {'plugged in' if power[1] else 'not plugged in'}" if power else "no battery"]
    return bool(apps and which), ", ".join(filter(None, seen[:-1])) + (", and " if any(seen[:-1]) else "") + seen[-1]


def quick_ear(spoken):
    """How quick the quick ear is here, and how often its words were enough on their own."""
    if not quick.here():
        return None, "not on this Mac yet. \u201cShannon, get faster\u201d brings it in"
    if quick.EAR is None:
        return None, "it isn't quicker on this Mac, so it's not in use" if scripts.settings().get("quick") == "no" else "it's here, and it still has to show what it can do"
    took, right = [], 0
    for words, sound in spoken:
        start = time.time()
        heard = quick.hear(sound)
        took.append(time.time() - start)
        right += bool(heard and ears.alike(words, heard.text))
    more = ""
    if spoken and ears.IN_USE and ears.on_the_chip(ears.IN_USE[0]):  # do they slow each other down? That's different on every Mac
        by_itself, at_once = [], []
        for _, sound in spoken:
            start = time.time()
            quick.hear(sound)
            by_itself.append(time.time() - start)
        for _, sound in spoken:
            start, careful = time.time(), ears.Begun(ears.IN_USE[0], sound, later=True)
            careful.at_the_same_time()
            quick.hear(sound)
            at_once.append(time.time() - start)
            careful.drop()
            careful.listened.wait(3)
        again, together = sum(by_itself) / len(spoken), sum(at_once) / len(spoken)
        scripts.remember(quick_together=together < 1.3 * again)
        more = f", {again:.2f} s right after, {together:.2f} s with the careful one at work too"
    alone = re.findall(r"alone ([\d.]+)", TIMES.read_text(encoding="utf-8"))[-60:] if TIMES.exists() else []
    enough = f", and its words were enough for {sum(float(one) > 0 for one in alone)} of the last {len(alone)} things you said" if alone else ""
    return right >= 0.75 * len(spoken), f"{sum(took) / max(1, len(took)):.2f} s a phrase{more}, {right} of {len(spoken)} right{enough}"


def looks(hear, name, cores):
    """Every check: (what it's for, what to run). Each returns (is it fine, details). The ones after "The screen" need it on and unlocked."""
    pid, tab = "", None

    def screen_on():
        nonlocal pid, tab
        waited = time.time()
        while not awake():
            time.sleep(5)
        time.sleep(2 if time.time() - waited > 4 else 0)
        pid = mac.run('tell application "System Events" to if exists process "Safari" then return unix id of process "Safari"')[1].strip()
        tab = safari.front_tab() if pid else None
        return True, "on" if time.time() - waited < 8 else "was off or locked, so the rest waited for you"

    def direct():
        """Whether asking apps directly gives the same answers as osascript. It's only used if it does."""
        questions = [(mac.FRONT,), (mac.WINDOW_SPOT,), ("output volume of (get volume settings)",), ('application "Safari" is running',)]
        if tab:
            questions += [(safari.LIST_TABS,), (safari.PAGE_SOURCE, tab["window"], tab["index"])]
        return scripts.prove(questions)

    def tabs_at_once():
        if not tab:
            return None, "Safari isn't open"
        one_by_one, together = mac.run(safari.LIST_TABS), mac.run(safari.ALL_AT_ONCE)
        steady = lambda said: [line.split("\t")[:4] + [bool(line.split("\t")[4:])] for line in said.splitlines()]  # a live chart's name changes with every tick
        same = one_by_one[0] and together[0] and bool(together[1]) and steady(one_by_one[1]) == steady(together[1])
        scripts.remember(tabs="all at once" if same else "one by one")
        return same, "" if same else f"{len(together[1].splitlines())} tabs instead of {len(one_by_one[1].splitlines())} ({together[2][:80]})"

    def tabs():
        found = safari.read_tabs() if pid else None
        return (found is not None, f"{len(found)} open") if pid else (None, "Safari isn't open")

    def page():
        source = safari.page_source(tab) if tab else ""
        return (bool(source), f"{len(source) // 1000}k read, {len(links.on_page(tab['address'], source))} links") if tab else (None, "no page open")

    def may_press():
        from Quartz import CGPreflightPostEventAccess

        return buttons.allowed(), f"{buttons.its_page()}, and typing is {'on' if CGPreflightPostEventAccess() else 'off'}" if buttons.allowed() else buttons.how_to_allow("to switch it on")

    def pressable():
        return (bool(buttons.things(buttons.program(pid, "Safari"))), f"{len(buttons.things(buttons.program(pid, 'Safari')))} things in Safari's window") if pid else (None, "Safari isn't open")

    def on_the_screen():
        if not tab or not links.on_page(tab["address"], safari.page_source(tab)):
            return None, "no links on this page to try"
        app = buttons.program(pid, "Safari")
        found = buttons.links_in_view(app)
        main, room = buttons.window(app)
        if not found and main and room and not any(one.role == "AXLink" and one.spot and buttons.touches(one.spot, room) for one in buttons.walk(main, most=12_000, seconds=4)):
            return None, "this page has some, but you've scrolled past them"
        return bool(found), f"{len(found)} you can see" + ("" if found else f" ({kinds_of_things(app)})")

    def about_the_page():
        kind, known = facts.can_tell(tab) if tab else ("", 0)
        return (known > 2, f"{kind}: {known} things") if kind else (None, "no video, place, recipe, article or store item is up")

    def spotifys_buttons():
        if not spotify.have() or not spotify.is_open():
            return None, "it isn't open" if spotify.have() else "you don't have its app"
        found = spotify.look(spotify.past_the_bar)
        has = spotify.bar(found)
        missing = [name for name in ("previous", "play", "next", "shuffle", "repeat", "like", "song") if name not in has]
        return bool(has) or (None if not found else False), f"{len(found)} things read, " + ("play, skip, shuffle and the rest are there" if not missing else f"no {', '.join(missing)}") + (f". The last search took {spotify.LOOKED['took']:.1f} s, {spotify.LOOKED['looks']} looks, {'the box said so' if spotify.LOOKED['box'] else 'the box said something else'}, {spotify.LOOKED['sure']:.2f} sure" if "took" in spotify.LOOKED else "")

    def claudes_window():
        app = replies.running()
        if not app:
            return None, "Claude isn't open"
        found, seen = [], buttons.showing(replies.number())
        where = "not on this desktop" if seen is None else "covered up" if not seen else f"{seen:.0%} in view"
        for _ in range(6):  # it takes the app a moment to describe itself
            found = replies.pieces(app)
            if len(found) > 5:
                break
            time.sleep(0.7)
        fine = len(found) > 5 and ("box", "") in found
        return fine or (None if not seen else False), f"{where}, {len(found)} pieces of text, {'a' if ('box', '') in found else 'no'} box to type in, {'still writing' if ('writing', '') in found else 'not writing anything'} ({kinds_of_things(app)})"

    def messages():
        if not hud.working():
            return False, ""
        size = hud.measure("This is a long message that has to wrap onto a few lines. " * 5) or {"problem": "no answer from the message window"}
        return size.get("wraps", False), size.get("problem") or f"a long one is {size['wide']} by {size['tall']}"

    def speeds():
        if not spoken:
            return None, f"no sound to try on {ears.ON}"
        if not ears.ON.startswith("the processor"):
            return True, "on " + ears.ON
        if "device" in ears.kept():
            return True, f"on {ears.ON}, {' '.join(map(str, ears.setup(cores)))}"
        found = ears.quickest(name, [*spoken, *clips(MORE)], cores)
        return min(took for took in found.values() if isinstance(took, float)) < 1.2, f"on {ears.ON}, " + ", ".join(f"{what}: {took if isinstance(took, str) else f'{took:.2f} s'}" for what, took in found.items())

    def staying_ready():
        if not ears.IN_USE:
            return None, "no speech model yet"
        start = time.time()
        ears.wake(ears.IN_USE[0])
        took, away = time.time() - start, mac.idle_for()
        return took < 0.6 and away is not None, f"{took:.2f} s to wake up" + (f", and you last touched the Mac {away:.0f} seconds ago" if away is not None else ", but the Mac won't say if you're there")

    def commands_in_menus():
        found = buttons.menus(buttons.program(pid, "Safari")) if pid else []
        return (len(found) > 20, f"{len(found)} commands") if pid else (None, "Safari isn't open")

    def pictures():
        from Quartz import CGPreflightScreenCaptureAccess

        return bool(CGPreflightScreenCaptureAccess()), "" if CGPreflightScreenCaptureAccess() else 'say "look at my screen" once and the Mac will ask'

    def pointer():
        from pynput.mouse import Controller

        return len(Controller().position) == 2, ""

    def dictionary():
        found = [len(mac.dictionary(word)) for word in ("apple", "contango")]
        return all(found) or None, f"{found[0]} and {found[1]} letters" + (f" ({mac.DICTIONARY['problem']})" if not all(found) else "")

    def claudes_hands():
        import hands  # it needs this file first

        with socket.socket(socket.AF_UNIX) as knock:
            knock.settimeout(3)
            knock.connect(str(hands.DOOR))
        if not hands.connected():
            waiting = hands.install_showing()
            return None, "Claude is waiting for you to press Install" if waiting else 'ready, but the extension isn\'t in Claude yet. Say "Shannon, finish setting up"' + (" (no Install button in Claude's windows)" if waiting is False else " (I can't read all of Claude's windows)")
        return True, "Claude is connected, " + (f"and last used them at {time.strftime('%H:%M', time.localtime(hands.USED))}" if hands.USED else "and hasn't used them since Shannon started")

    def learned():
        what = lessons.saved()
        heard = sum(bool(one.get("sure")) for one in what["heard"].values())
        return None if what["off"] else True, ("learning is off. " if what["off"] else "") + f"{len(what['phrases'])} things from Claude, {heard} names you corrected, {len(what['names'])} charts, sites and apps you use"

    def own_voice():
        score = voice_test.last_time()
        return (True, score) if score else (None, "say \u201cShannon, test my voice\u201d to see how well it hears you")

    def staying_awake():
        return bool(shutil.which("caffeinate")), f"your Mac stays awake {mac.until_when(mac.AWAKE['until'])}" if mac.awake_now() else "ready, and off right now"

    def microphone():
        name, how = mic.which()
        return bool(name), f"{name} ({how or 'unknown'})" if name else "I can't find one"

    def talk_key():
        key = (getattr(sys.modules.get("talk_key"), "NOW", None) or [None])[0]
        return (key.working(), "") if key else (None, "not started")

    def everyday():
        recent = times()
        if not recent:
            return None, "nothing timed yet"
        started, ahead = median(one[0] for one in recent), sum(one[3] for one in recent)
        slow = Counter()
        for one in recent:
            slow[one[5]] = max(slow[one[5]], one[4])
        return True, f"{how_fast()} The microphone starts in {started:.2f} s, and {ahead} of {len(recent)} got a head start. Slowest: " + ", ".join(f"{kind} {seconds:.1f} s" for kind, seconds in slow.most_common(5))

    def knows_its_playing():
        """Whether the Mac says when something's making sound, so "stop" never starts the music. It plays a sound with the volume at nothing."""
        heard = False
        for _ in range(3):  # a speaker that's been quiet takes a moment to start
            noise = subprocess.Popen(["afplay", "-v", "0", "/System/Library/Sounds/Submarine.aiff"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            while not heard and noise.poll() is None:
                time.sleep(0.2)
                heard = mac.making_sound()
            noise.wait(timeout=5)
            if heard:
                break
        return heard, "" if heard else "it doesn't say, so \u201cstop\u201d won't pause anything outside a video page"

    def prices():
        """Whether a price can be read off a chart's tab, for "let me know when MNQ hits 22,000", and whether it keeps moving when you can't see the chart. Only how many: not which charts, and not the prices."""
        charts = [one for one in safari.read_tabs(quietly=True) or [] if "tradingview.com/chart" in one["address"]] if pid else []
        if not charts:
            return None, "no chart open"
        before = price_watch.on_the_tabs(charts)
        if not before:
            return False, "there's no price in the tab's name"
        showing, last, moved = {name for one in charts if safari.in_sight(one) for name in price_watch.on_the_tabs([one])}, dict(before), Counter()
        for _ in range(12):
            time.sleep(0.75)
            now = price_watch.on_the_tabs(safari.read_tabs(quietly=True))
            moved.update(name for name, price in now.items() if name in last and price != last[name])
            last.update(now)

        def lively(names):
            """"2, and 1 moved (11 times in 9 seconds)"."""
            times = [moved[name] for name in names if moved[name]]
            return f"{len(names)}, and {len(times)} moved" + (f" ({'up to ' if len(times) > 1 else ''}{max(times)} time{'' if max(times) == 1 else 's'} in 9 seconds)" if times else "" if not names else " in 9 seconds")

        pages = [price_watch.on_the_page(name) for name in list(before)[:6]]
        words = [safari.page_words(tab) for tab in charts[:6]]
        cut, behind = [page["most"] for page in pages if page["cut"]], [page["behind"] for page in pages if page["behind"]]
        still = f" Your plan keeps {cut[0] or 'only so many'} charts going at once, so TradingView has cut off {len(cut)}." if cut else " The market's open, so a chart that doesn't move has been stopped." if price_watch.trading() and len(moved) < len(before) else ""
        still += f" {len(behind)} {'is' if len(behind) == 1 else 'are'} {behind[0]} minutes behind." if behind else ""
        still += f" On the page: {' and '.join(str(len(one)) for one in words)} letters, {sum(bool(safari.FRAME.search(one)) for one in words)} with the timeframe."
        return True, f"{len(before)} of {len(charts)} charts. In sight: {lively(showing)}. Hidden: {lively(set(before) - showing)}.{still}"

    def alerts():
        """Whether "let me know when MNQ hits 22,000" runs here, tried on the chart that's open for a price it can't reach."""
        charts = price_watch.on_the_tabs(safari.read_tabs(quietly=True)) if pid else {}
        return price_watch.try_out(*[(symbol, price) for symbol, (price, _) in charts.items()][0]) if charts else (None, "no chart open")

    def comes_forward():
        """How it went the last time opening an app left it behind something else."""
        story = scripts.settings().get("came_up") or {}
        return True, " ".join(f"{name}: {words}" for name, words in story.items())

    def apples_model():
        """The model that comes with macOS 27, for wordings no rule covers: whether it's there, and how many of its practice sentences it gets right."""
        if not on_device.look():
            return None, {"license": "it's on this Mac, and it helps once you've agreed to Apple's terms: type sudo fm license in Terminal", "off": "Apple Intelligence is off in System Settings", "missing": "it comes with macOS 27"}.get(on_device.STATE["why"], "the Mac is still getting it ready")
        kept, these = scripts.settings().get("on_device") or {}, hashlib.md5(repr((on_device.GRADED, on_device.ASKS, on_device.EXAMPLES, on_device.ANYWHERE)).encode()).hexdigest()
        if kept.get("these") != these:
            right, left, missed, each, done = on_device.grade()
            kept = {"these": these, "said": f"{right} of {done} practice sentences right, {left} left to Claude, {each:.1f} seconds each" + (f". Not right: {'; '.join(missed)}" if missed else "")}
            scripts.remember(on_device=kept)
        return True, kept["said"]

    def finds_files():
        """Whether Spotlight can find a file by the words in its name. It looks for one that has to be here: its own."""
        return bool(mac.look_for("voice test")) or None, "" if mac.look_for("voice test") else "Spotlight found nothing"

    def scripts_read_well():
        """Whether the Mac can make sense of everything Shannon might ask an app. They're only read, not run."""
        import everyday
        import screen

        here, read, wrong = {"System Events", "Safari", "Finder", *commands.installed_apps().values()}, 0, []
        with tempfile.TemporaryDirectory() as room:
            for part in (mac, safari, everyday, screen):
                for name, code in vars(part).items():
                    if not (name.isupper() and isinstance(code, str) and re.search(r"^\s*(?:on run|tell application|set [\w ]+ to\b)", code)):
                        continue
                    code = code.replace("%s", "Music")
                    if set(re.findall(r'application "([^"]+)"', code)) <= here:
                        done = subprocess.run(["osacompile", "-o", f"{room}/one.scpt", "-e", code], capture_output=True, text=True, timeout=20)
                        read += 1
                        if done.returncode:
                            wrong.append(f"{part.__name__}.{name}: {done.stderr.strip()[-120:]}")
        return not wrong, f"{read} of them" + (", but not " + "; ".join(wrong) if wrong else "")

    volume = mac.run("output volume of (get volume settings)")[1]
    known = len(meaning.learned()["phrases"])
    try:
        spoken = list(clips())
    except (OSError, subprocess.CalledProcessError, wave.Error):
        spoken = []
    return [
        ("Understanding you", lambda: (known > 50, f"{known} kinds of command")), ("The talk key", talk_key), ("Microphone", microphone), ("Muting while you talk", lambda: (mic.can_mute() or None, "" if mic.can_mute() else "this speaker can't be muted, so what's playing stays on")), ("Hearing you", lambda: speech(hear, spoken)), ("Speed", speeds), ("Low Power Mode", low_power), ("Speed when you use it", everyday), ("Staying ready", staying_ready), ("The screen", screen_on), ("Messages on the screen", messages), ("Which app you're in", lambda: (bool(mac.front()["pid"]), "")), ("Pressing keys and buttons", may_press),
        ("Asking apps directly", direct), ("Scripts your Mac understands", scripts_read_well), ("Bringing an app forward", comes_forward), ("Finding a file by name", finds_files), ("Knowing when something's playing", knows_its_playing), ("Prices on your charts", prices), ("Price alerts", alerts), ("All the tabs at once", tabs_at_once), ("Safari's tabs", tabs), ("Links on a page", page), ("Links on the screen", on_the_screen), ("Questions about a page", about_the_page), ("Buttons in a window", pressable), ("Reading Claude's window", claudes_window), ("Spotify's buttons", spotifys_buttons), ("Menus", commands_in_menus), ("Volume", lambda: (volume.isdigit(), f"{volume}%")), ("Pictures of the screen", pictures),
        ("Your clipboard comes back", lambda: (isinstance(mac.copied(), list), "")), ("Scrolling", pointer), ("The dictionary", dictionary), ("What it has learned", learned), ("Apple's model on this Mac", apples_model), ("The quick ear", lambda: quick_ear(spoken)), ("Your own voice", own_voice), ("Noticing when something happens", noticing), ("Keeping your Mac awake", staying_awake), ("Claude's hands", claudes_hands), ("Claude's answers", lambda: (None if not replies.LAST_TIME else "never" not in replies.LAST_TIME, replies.LAST_TIME or "you haven't asked anything since Shannon started")),
    ]


def run(hear, name="small.en", cores=4):
    """Runs every check and writes checkup.txt. Returns (how many are fine, how many need a look)."""
    lines, fine, broken = [], 0, []
    about = f"{datetime.now():%Y-%m-%d %H:%M}  Shannon {version()}, macOS {ask('sw_vers', '-productVersion')}, {ask('sysctl', '-n', 'machdep.cpu.brand_string')}, Python {platform.python_version()}, {len(commands.installed_apps())} apps"
    for name, look in looks(hear, name, cores):
        start = time.time()
        try:
            worked, details = look()
        except Exception as error:
            worked, details = False, f"{type(error).__name__}: {error}"
        took = time.time() - start
        fine += worked is True
        if worked is False:
            broken.append(name)
        lines.append(f"{'ok  ' if worked else 'skip' if worked is None else 'NO  '}  {name}{': ' + details if details else ''}  [{took:.2f} s]")
        REPORT.write_text("\n".join(["still checking", "", *lines, ""]), encoding="utf-8")
    REPORT.write_text("\n".join([about, "", *lines, ""]), encoding="utf-8")
    if ears.setup(cores)[0] == "mps" and ears.ON.startswith("the processor"):  # quicker, so change over
        mac.restart(None)
    return fine, broken


def tell(hear):
    """Runs the checks and says how it went."""
    fine, broken = run(hear)
    if broken:
        names = re.sub(", ([^,]*)$", " and \\1", ", ".join(broken).lower())
        hud.tell(f"Checkup: {fine} things work, and these need a look: {names}. The details are in checkup.txt.", 8)
    else:
        hud.tell(f"Checkup: all {fine} things work.", 8)
    return not broken
