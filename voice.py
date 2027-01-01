"""Hold a key, talk, let go: Shannon does it on your Mac, or sends it to Claude.

Speech is turned into text on your own computer, so this part costs nothing to run.

Install:  python3 -m pip install faster-whisper sounddevice numpy pynput pyperclip
Run:      python3 voice.py             do it here, or send it to Claude and go back to your app
          python3 voice.py --review    put the words in Claude, you press Enter
          python3 voice.py --here      type wherever the cursor is, not in Claude
          python3 voice.py --plain     no messages on the screen, just in Terminal

Changed your mind? End with "scratch that" and nothing is sent.
Some things happen right away, without going through Claude:
          "Pull up a five minute chart of Nvidia"    any chart opens in TradingView
          "Pull up pictures of dogs"                 "pull up" anything else searches in Safari
          "Go to Target and look for lamps"          stores, groceries, restaurants, prices, trips, movies
          "What about Costco?", "in black"           changes the search you just did
          "Go back to the YouTube tab", "next tab"   switches between Safari tabs
          "Click the first video", "click Save"      links on the page, and buttons in any app
          "Pause", "turn it down", "scroll down"     video, sound and pages
          "Put Safari on the left"                   apps, windows and files
          "Type ...", "start dictation"              types at the cursor
          "Remind me at 5 to call Katie"              reminders, timers, notes, quick answers
          "Look at my screen and tell me ..."        shows Claude what you're looking at
          "Read me Claude's answer"                  out loud
          "No, I meant Alex Warren"                  fixes the last thing it did
          "A chart of Nvidia, I mean Tesla"          changing your mind is fine
          "Search YouTube for golf tips and play the first one"    several steps at once
          "Shannon, when I say morning routine, open TradingView and Gmail"    your own shortcuts
WHAT_TO_SAY.md has more, or say "Shannon, help". Put things your own way: Shannon has learned about 44,000 ways of asking.
Questions, and anything about your own email, files or plans, go to Claude. Start with "Claude" to send something there no matter what.

Shannon never buys, books, sends, posts or submits anything, and it keeps its hands off trading and banking sites.
Add your own words in vocab.py, or in my_words.py to keep them private. Shannon picks up changes to its files by itself.

Hold-to-talk key: right Option on a Mac, right Ctrl on Windows. Ctrl+C quits, or say "stop listening".
"""

import argparse
import importlib
import json
import os
import platform
import queue
import re
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
from datetime import datetime
from pathlib import Path

import apps
import asking
import aware
import buttons
import checkup
import choices
import commands
import controls
import ears
import everyday
import facts
import filling
import flow
import following
import routines
import hands
import hud
import lessons
import mac
import mic
import on_device
import onward
import pages
import pointing
import price_watch
import quick
import quiz
import replies
import safari
import screen
import scripts
import shortcuts
import spots
import spotify
import inside
import videos
import vocab
import voice_test
from hud import tell

IS_MAC = platform.system() == "Darwin"
IS_WINDOWS = platform.system() == "Windows"
HERE = Path(__file__).resolve().parent
MODEL = None  # the speech model, once it's loaded
SEND = True  # False with --review, when you press Enter yourself


def fast_cores():
    """How many of the Mac's quick cores to use. The slow ones only hold the others up."""
    if not IS_MAC:
        return 0
    found = scripts.command(["sysctl", "-n", "hw.perflevel0.logicalcpu"], capture_output=True, text=True)
    return max(4, int(found.stdout)) if found.returncode == 0 and found.stdout.strip().isdigit() else 0


# ---------------------------------------------------------------- picking up changes to these files

FILES = ("vocab", "companies", "my_words", "sounds", "people", "shop_names", "terms", "known_names", "names", "outings", "econ", "right_now", "stocks", "shopping", "links", "questions", "controls", "wording", "map_view", "misheard", "apps", "tips", "aware", "money", "pages", "everyday", "moments", "routines", "meaning", "shortcuts", "lessons", "plainly", "pointing", "tabs", "price_watch", "filling", "spotify", "following", "onward", "picking", "spots", "facts", "videos", "inside", "tells", "commands", "choices", "asking", "chip", "quick", "ears", "flow", "mic", "hud", "scripts", "on_device", "buttons", "mac", "replies", "safari", "screen", "quiz", "voice_test", "checkup", "hands")  # each comes after the ones it needs
TALKING = threading.Event()  # set while you're holding the key, until Shannon has your words


def words_version():
    """Changes whenever one of Shannon's files is saved."""
    files = [HERE / f"{name}.py" for name in FILES]
    return [f.stat().st_mtime_ns if f.exists() else 0 for f in files]


def reload_words():
    """Use the latest files without a restart. Keeps the old ones if there's a typo."""
    try:
        importlib.invalidate_caches()
        for name in FILES:
            if name in sys.modules:
                importlib.reload(sys.modules[name])
        scripts.begin()
        quick.expect(commands.names_to_expect())
        print("Picked up your latest words and commands.")
    except Exception as error:
        print(f"There's a mistake in one of the files, so I'm still using the old one: {error}")


def up_to_date(version, now=False):
    """Reads in files that have changed, once they've settled and nobody's waiting. now: you've just said something, so whatever is there counts."""
    latest = words_version()
    if latest == version or not now and time.time() - max(latest) / 1e9 < 4:
        return version
    reload_words()
    return latest


ME = {"version": Path(__file__).stat().st_mtime_ns}


def newer_me():
    """True once voice.py itself has been updated, the files have settled, and the new one starts. A running timer comes first."""
    changed = (HERE / "voice.py").stat().st_mtime_ns
    latest = max([changed, *words_version()])
    if changed == ME["version"] or time.time() - latest / 1e9 < 4 or any(not alarm.does or when - time.time() < 20 for when, _, alarm in mac.TIMERS) or mac.DICTATING:
        return False
    ME["version"] = changed
    starts = scripts.command([sys.executable, "-c", "import voice"], cwd=HERE, seconds=60, capture_output=True, text=True)
    if starts.returncode:
        print(f"The new voice.py doesn't start, so I'm staying on this one: {(starts.stderr.strip().splitlines() or ['no reason given'])[-1]}")
    return not starts.returncode


def start_again():
    """Becomes a fresh copy of itself. Timers and "read your answers out loud" carry over."""
    os.environ["SHANNON_KEEP"] = json.dumps({"timers": [[when, label, alarm.interval, alarm.does] for when, label, alarm in mac.TIMERS], "aloud": replies.ALOUD, "shown": replies.SHOW})
    os.execv(sys.executable, [sys.executable, "-W", "ignore:resource_tracker", *sys.argv])  # it complains about being restarted


def pick_up():
    """What the last copy left behind."""
    before = os.environ.pop("SHANNON_KEEP", "")
    kept = json.loads(before or "{}")
    for when, label, length, *does in kept.get("timers", []):
        mac.start_timer(when - time.time(), label, length, *does)
    if IS_MAC and not before:
        mac.pick_up_plans()
    replies.ALOUD, replies.SHOW = bool(kept.get("aloud")), kept.get("shown", True) is not False
    if IS_MAC:
        price_watch.pick_up()
        mac.still_awake(scripts.settings().get("awake"))


# ---------------------------------------------------------------- doing it


def run_command(kind, target):
    """Does one thing on this computer. Returns False if it couldn't."""
    if kind == "steps":
        try:
            return run_steps(target)
        finally:
            if IS_MAC:
                mac.MORE_TO_DO = False
    if kind == "checkup":
        tell("Checking everything. This takes a few seconds.")
        return checkup.tell(lambda audio: ears.hear(MODEL, audio, commands.how_sure))
    if kind == "voice test":
        return voice_test.learn() if target == "all" else voice_test.begin()
    if kind == "faster":
        return faster()
    if kind == "set up":
        return finish_setup()
    if kind == "price watch":
        return IS_MAC and price_watch.do(target)
    if kind == "this one":  # "look this up": what you've highlighted, or the page you're on. Nothing to go by? Claude may know from the chat
        return IS_MAC and pointing.do(target) or deliver(target[-1], True, SEND, extra=screen.for_claude(target[-1]) if IS_MAC else "")
    if kind == "define":  # not in the Mac's dictionary? Then it's one for Claude
        return IS_MAC and mac.define(target) or deliver(f"What does \"{target}\" mean?", True, SEND)
    if kind == "fact":  # "how much is it?", "what's the next step?". The page doesn't say? Then Claude gets the question, and the page's words
        return IS_MAC and facts.do(target) or deliver(target[-1], True, SEND, extra=screen.page_for_claude(videos.about_it(target[-1])) if IS_MAC else "")
    if kind == "video" and target[0] == "part" and IS_MAC:  # "skip to the part about risk". Nobody says it in so many words? Then Claude gets all of it, to say where
        there = mac.video(target)
        if there == "ask":
            return mac.OUT_LOUD and deliver(f"Where in this video is the part about {target[1]}? Tell me the time it starts, in one short sentence.", True, SEND, extra=screen.page_for_claude(True))
        return bool(there)
    if kind == "mine" and IS_MAC:  # "go to my trips". No link says so? Then Claude gets it, and the page's words
        there = inside.go_to_yours(target)
        if there == "ask":
            return mac.OUT_LOUD and deliver(target[1], True, SEND, extra=screen.page_for_claude())
        return bool(there)
    if kind == "say no":  # "don't allow". Nothing asking? Then it was for Claude
        return IS_MAC and screen.say_no() or deliver(target, True, SEND)
    if kind == "nothing yet":  # "um, hold on"
        tell("Take your time.", 2)
        return True
    if kind == "leave it":  # "don't close that"
        tell("Okay, I won't.")
        return True
    if kind == "mute while talking":
        scripts.remember(mute=target)
        tell("I'll mute your Mac while you hold the key." if target else "I'll leave the sound alone while you talk. I may not hear you as well over it.", 6)
        return True
    if kind == "speed":
        tell(checkup.how_fast() or "I haven't timed anything yet. Ask me again once you've used me a little.", 7)
        return True
    if kind == "open mine":  # "...and open my practice test": the tab you have open, or else it's Claude's to find
        names = commands.maybe_open(target)
        return bool(names) and safari.open_if_there(names) or deliver(target, True, SEND)
    if kind == "claude":  # "...and ask Claude what's moving today"
        return deliver(target, True, SEND, extra=screen.for_claude(target) if IS_MAC else "")
    if kind == "ask about" and IS_MAC:  # "...and ask Claude if it looks bullish": with a picture of what was just opened
        page = mac.front()["page"]
        words = "" if "tradingview" in page or mac.VIDEO_SITES.search(page) else screen.page_for_claude()
        return deliver(target, True, SEND, extra=words, picture=not words)
    if kind == "new chat" and IS_MAC:
        came_from = front_app() if target and SEND else None
        if not screen.new_chat(target) or not focus_claude():
            tell("I couldn't start a new chat.")
            return False
        if target and SEND:
            time.sleep(1.5)  # the page has to load before it can take your question
            mac.press("enter")
            replies.sent(target)
            time.sleep(0.4)
            if came_from:
                scripts.command(["open", "-b", came_from])
        tell("Asked in a new chat." if target and SEND else "New chat.")
        return True
    if not IS_MAC:
        return all([webbrowser.open(page or "https://www.google.com") for page in ([target] if kind == "url" else target)])
    if controls.NUMBERS and kind not in ("numbers", "press number"):
        screen.numbers(False)  # they're about to be in the wrong place
    for part in (mac, screen, safari, shortcuts, lessons, everyday, pages, routines, quiz, replies, hands, spotify, filling, flow, apps, aware, spots):
        if kind in part.DOES:
            return bool(part.DOES[kind](target))
    tell(f"Opening {target}" if kind == "app" else f"Opening your {Path(target).name} folder")
    opened = mac.bring_up(target) if kind == "app" else None if scripts.command(["open", str(Path.home() / target)], capture_output=True).returncode else True
    if opened is None and kind == "app" and target in vocab.WEB_VERSIONS:
        tell(f"{target} isn't on this Mac, so here's the website.")
        return run_command("url", vocab.WEB_VERSIONS[target])
    if opened is None:
        tell(f"I couldn't find {target} on this Mac.")
    if opened is False:
        tell(f"{target} stayed behind what you're in. Click its picture in the Dock.", 7)
    return bool(opened)


def faster():
    """Moves the listening to your graphics chip, if it's quicker there."""
    if quick.EAR is None and IS_MAC:
        threading.Thread(target=get_quick, daemon=True).start()
        if not quick.here():
            return True
    if ears.ON == "the graphics chip":
        tell("I'm already on your graphics chip" + (", with the quick ear on. That's as fast as I go." if quick.EAR is not None else ". Trying the quick ear too."))
        return True
    if not IS_MAC or platform.machine() != "arm64":
        tell("That needs a Mac with an Apple chip.")
        return False
    tell("Trying your graphics chip. Give me half a minute.")
    threading.Thread(target=get_quicker, daemon=True).start()
    return True


def get_quicker():
    """What's already here first. Apple's free mlx library is another way to use the chip, and that's a download of about 50 MB."""
    try:
        ears.quickest(ears.ASKED[0], [*checkup.clips(), *checkup.clips(checkup.MORE)], ears.ASKED[1])
        if ears.setup(ears.ASKED[1])[0] == "mps":
            mac.restart(None)
            return
    except Exception as reason:
        note_miss(str(reason), "trying the graphics chip didn't work")
    tell("Getting Apple's mlx library, about 50 MB. I'll restart when it's in.")
    add_mlx()


def get_quick():
    """The quick ear: what it needs, one try-out on this Mac, and then it's in use."""
    try:
        if not quick.here():
            tell(f"Getting the quick ear, about {quick.SIZE} MB. I'll tell you when it's in.", 8)
            told = [0.0]

            def progress(share):
                if share - told[0] >= 0.25:
                    told[0] = share
                    hud.show(f"The quick ear: {share:.0%} of the way in", 4)

            quick.fetch(progress)
        trouble = quick.library()
        if trouble:
            raise ValueError(trouble)
        if not try_quick(again=True):
            tell("The quick ear is in, but it isn't quicker on this Mac, so I'll go on as I was.", 8)
    except Exception as reason:
        tell("The quick ear didn't go in, so I'm staying as I am.")
        note_miss(f"quick ear: {reason}", "faster didn't work")


def try_quick(again=False):
    """Starts using the quick ear if it's here and has shown it's quicker. again: have it show that now."""
    known = scripts.settings()
    if not quick.here() or known.get("quick") == "no" and not again or not quick.load(known.get("quick_cores") or fast_cores()):
        return False
    quick.expect(commands.names_to_expect())
    if again or known.get("quick") != "yes":
        spoken = [*checkup.clips(), *checkup.clips(checkup.MORE)]
        took = {}
        for cores in dict.fromkeys((2, fast_cores())):  # more cores aren't always quicker
            if quick.load(cores):
                took[cores] = sum(time_of(lambda sound=sound: quick.hear(sound)) for _, sound in spoken[:4])
        best = min(took, key=took.get) if took else fast_cores()
        if list(took)[-1:] != [best] and not quick.load(best):
            return False
        scripts.remember(quick_cores=best)
        ear, quick.EAR = quick.EAR, None  # the careful one on its own first
        try:
            careful = [time_of(lambda sound=sound: ears.hear(MODEL, sound, commands.how_sure)) for _, sound in spoken]
        finally:
            quick.EAR = ear
        good, mine, theirs, wrong = quick.compare(spoken, careful, ears.alike)
        scripts.remember(quick="yes" if good else "no", quick_took=round(mine, 3), careful_took=round(theirs, 3))
        if not good:
            quick.EAR = None
            note_miss(f"{mine:.2f} s instead of {theirs:.2f} s, {len(wrong)} of {len(spoken)} wrong", "the quick ear isn't better here")
            return False
        tell(f"I hear you quicker now: {mine:.1f} seconds instead of {theirs:.1f}.", 8)
    return True


def wake_quick(after=None):
    """When Shannon starts: the quick ear is loaded if it's in use. If it's here and hasn't shown what it can do yet, that comes after the self-check, so they don't slow each other down."""
    known = scripts.settings()
    if known.get("quick") == "yes":
        if not try_quick():
            note_miss("it was working before", "the quick ear didn't start")
    elif known.get("quick") != "no" and quick.here() and time.time() - known.get("quick_tried", 0) > 86400:
        if after:
            after.join(240)
        scripts.remember(quick_tried=int(time.time()))
        get_quick()


def time_of(job):
    start = time.time()
    job()
    return time.time() - start


def add_mlx():
    added = scripts.command([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--only-binary", ":all:", "mlx"], seconds=900, capture_output=True, text=True)
    works = not added.returncode and scripts.command([sys.executable, "-c", "import mlx.core as mx; assert mx.metal.is_available()"], seconds=60, capture_output=True).returncode == 0
    if works:
        mac.restart(None)
        return
    why = (added.stderr.strip().splitlines() or ["it's in, but this Mac can't use it"])[-1]
    tell("The speed-up didn't go in, so I'm staying as I am.")
    note_miss(f"mlx: {why}", "faster didn't work")


def finish_setup():
    """"Shannon, finish setting up": starts everything that's left. Two of them end with a button only you can press, so those go one at a time."""
    if not IS_MAC:
        tell("There's nothing left to set up.")
        return True
    quicker = ears.ON != "the graphics chip" and platform.machine() == "arm64"
    if quicker:
        threading.Thread(target=add_mlx, daemon=True).start()
    meanwhile = " Meanwhile I'm getting the speed-up, about 50 MB. I'll restart when it's in." if quicker else ""
    if not buttons.allowed():
        buttons.ask_for_it()
        tell(f"{buttons.how_to_allow('To let me type and press buttons')} Then say \u201cShannon, finish setting up\u201d again.{meanwhile}", 14)
        return True
    if quick.EAR is None and scripts.settings().get("quick") != "no":
        threading.Thread(target=get_quick, daemon=True).start()
        meanwhile += f" I'm getting the quick ear too, about {quick.SIZE} MB, so I hear you faster." if not quick.here() else ""
    if not hands.connected():
        worked = hands.connect()
        if worked:
            tell(f"Press Install in Claude's window, and again if it asks if you're sure.{meanwhile}", 14)
        return worked
    if not mac.can_see_screen(ask=False):
        mac.can_see_screen()
        tell(f"Last one: turn Terminal on in the window your Mac just opened, then start Shannon again. That lets me show Claude your screen.{meanwhile}", 14)
        return True
    tell(f"Almost there.{meanwhile}" if quicker else "Everything's set up.", 8)
    return True


def ask_for_hands():
    """Until the Mac lets Shannon type and press, nothing reaches Claude, so that comes first. The first time, it also gets the Mac to ask."""
    if buttons.allowed():
        return
    how = buttons.how_to_allow("To let me type and press buttons")
    print(how)
    hud.show(f"Shannon is ready. {how}", 20)
    if not scripts.settings().get("asked"):
        scripts.remember(asked=True)
        buttons.ask_for_it()


ON_THE_PAGE = {"in app", "click", "click each", "press", "press any", "part", "mine", "scroll", "reveal", "read", "video", "media", "find", "type", "key", "browser", "look", "numbers", "ask about", "fill", "fact"}


WORKING = threading.Event()  # set while something you said is being done
BEGINNING = threading.Lock()  # held while that's going on
EARLY = {}  # the step that was started while you were still talking, when, and what was in front of you before it


def begin_early(words, turn, place):
    """"Open Safari and go to CNBC and..." You're still talking, but the first part won't change any more, so it starts now. Only opening things, and never the last part so far. turn: when you pressed the key."""
    if WORKING.is_set() or not place or controls.CLAUDE_APP.search(place.get("app") or "") or re.search(r"\b(?:no|wait|actually|i mean|not)\b", words, re.I):  # the last thing you said is still happening, or this may be for Claude
        return
    with BEGINNING:
        if EARLY.get("turn") == turn or not TALKING.is_set():
            return
        controls.FRONT.update(place)
        action = commands.would_do(words)
        if not action or action[0] != "steps" or len(action[1]) < 2:
            return
        kind, target = action[1][0]
        if kind != "app" and not (kind == "url" and (target in commands.HOME_PAGES or target.startswith(commands.CHART_PAGE + "?symbol="))):
            return
        EARLY.update(turn=turn, step=(kind, target), when=time.time(), before=safari.looking_at() if kind == "url" else ("", ""))
        print(f"Starting on the first part: {kind}")
        run_command(kind, target)


def run_steps(actions):
    """Does each part in order, letting a page or app open before the next part uses it."""
    with BEGINNING:  # let go just as it was starting? Then this waits for that
        begun = dict(EARLY) if EARLY.get("step") == tuple(actions[0]) and time.time() - EARLY["when"] < 45 else {}
        EARLY.pop("step", None)
    for number, (kind, target) in enumerate(actions):
        waiting = kind in ("url", "urls", "click", "this one", "back to") and number + 1 < len(actions) and actions[number + 1][0] in ON_THE_PAGE and not (kind == "url" and spotify.takes(target))
        ahead = bool(begun) and not number  # this one is under way already
        if IS_MAC:
            mac.MORE_TO_DO = number + 1 < len(actions)
        before = begun["before"] if ahead else safari.looking_at() if waiting else ("", "")
        if not ahead and not run_command(kind, target):
            if number:
                tell(f"I did the first {'part' if number == 1 else f'{number} parts'}, then got stuck.")
            return False
        if waiting:
            page = target if kind in ("url", "back to") else target[-1] if kind == "urls" else safari.VISITED[-1] if safari.VISITED else ""
            safari.wait_for_page(page, before)
            if actions[number + 1][0] in ("video", "media", "ask about"):
                time.sleep(1.5 if actions[number + 1][0] != "ask about" else 3)  # players and charts take a moment longer than the page
        elif kind == "quit" and actions[number + 1 : number + 2] == [("app", target)]:  # "restart Spotify"
            mac.goes_away(target, 8)
        elif kind == "app" and number + 1 < len(actions):
            mac.comes_up(target, 20, False)  # the first time, an app can take a while
            mac.bring_up(target)
        else:
            time.sleep(0.25)
        controls.FRONT.update(mac.front())
    return True


def play(name, loud=1.0):
    """Play a short Mac system sound without waiting for it."""
    if IS_MAC:
        subprocess.Popen(["afplay", "-v", str(loud), f"/System/Library/Sounds/{name}.aiff"])


# ---------------------------------------------------------------- sending it to Claude


def front_app():
    """The app in use right now, so we can go back to it (Mac only)."""
    if not IS_MAC:
        return None
    return mac.run('tell application "System Events" to get bundle identifier of first process whose frontmost is true')[1].strip() or None


def focus_claude():
    """Bring Claude to the front. Returns False if it never gets there."""
    if IS_MAC:
        script = 'tell application "System Events" to get name of first process whose frontmost is true'
        for _ in range(2):  # a permission pop-up can steal the focus
            up = mac.bring_up("Claude", seen=False)
            if up is None:
                raise subprocess.CalledProcessError(1, ["open", "-a", "Claude"])
            worked, name, complaint = mac.run(script)
            if not worked:
                raise subprocess.CalledProcessError(1, "osascript", stderr=complaint)
            if up and name.strip() == "Claude":
                time.sleep(0.2)  # let the message box take the cursor
                replies.aim()
                return True
        return False
    if IS_WINDOWS:
        done = scripts.command(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(New-Object -ComObject WScript.Shell).AppActivate('Claude')",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        time.sleep(0.4)
        return "True" in done.stdout
    return True


def press_paste(send, wait=0.2):
    if IS_MAC:
        mac.wait_for_your_hand()
        lines = ['tell application "System Events"', 'keystroke "v" using command down']
        if send:
            lines += [f"delay {wait}", "key code 36"]
        lines.append("end tell")
        worked, _, complaint = mac.run("\n".join(lines))
        if not worked:
            raise subprocess.CalledProcessError(1, "osascript", stderr=complaint)
        return

    from pynput.keyboard import Controller, Key

    keys = Controller()
    with keys.pressed(Key.ctrl):
        keys.tap("v")
    if send:
        time.sleep(wait)
        keys.tap(Key.enter)


def deliver(text, to_claude, send, extra="", picture=False):
    """Pastes your words into Claude, with the page, the selection or a picture of your screen when you asked about it."""
    import pyperclip

    kept = mac.copied() if IS_MAC else pyperclip.paste()
    came_from = front_app() if to_claude and send else None
    stay = bool(IS_MAC and came_from) and replies.SHOW and not hands.connected() and not controls.CLAUDE_APP.search(came_from) and replies.out_of_sight()  # the answer couldn't come to you, so you come to the answer
    ME["stayed"], mac.CAME_FROM = stay, came_from if stay else ""
    hands.new_question()
    if picture and not screen.look(text):
        mac.put_back(kept)
        return False
    here_already = bool(IS_MAC and came_from and controls.CLAUDE_APP.search(came_from)) and not picture and replies.ready()
    if to_claude and not here_already and not focus_claude():
        # Never paste into the wrong app: that could run your words in Terminal.
        paste = "Cmd+V" if IS_MAC else "Ctrl+V"
        pyperclip.copy(text)
        tell(f"Claude didn't come to the front. Your words are copied: click in Claude and press {paste}.")
        return False
    if picture:
        press_paste(False)
        time.sleep(1.0)
    elif len(extra) > 1500:  # Claude turns a long paste into an attachment, so your question goes in by itself after it
        pyperclip.copy(extra + "\n\n")
        press_paste(False)
        time.sleep(0.8)
    elif extra:
        text = f"{text}\n\n{extra}"
    pyperclip.copy(text)
    press_paste(send, wait=2.5 if picture else 0.8 if len(extra) > 1500 else 0.2)  # a picture has to finish uploading first
    time.sleep(0.5)
    if IS_MAC and to_claude and send and replies.still_there(text):  # it wasn't ready for it, so once more
        time.sleep(0.7)
        if replies.still_there(text):
            mac.press("enter")
            time.sleep(0.6)
            if replies.still_there(text):
                note_miss("", "Return didn't send it in Claude")
                tell("Your words are in Claude's box. Press Return there to send them.", 8)
                mac.put_back(kept)
                return False
    if IS_MAC:
        mac.put_back(kept)
    else:
        pyperclip.copy(kept or "")
    if came_from and not stay and not here_already:
        scripts.command(["open", "-b", came_from])
    if to_claude and IS_MAC:
        replies.sent(text)
    return True


# ---------------------------------------------------------------- deciding

MISSED = HERE / "missed.txt"


def note_miss(text, why):
    """A short private list of what didn't work, so it can be fixed later. It stays in this folder."""
    try:
        lines = MISSED.read_text(encoding="utf-8").splitlines()[-400:] if MISSED.exists() else []
        MISSED.write_text("\n".join([*lines, f"{datetime.now():%Y-%m-%d %H:%M}  {why}: {text[:140]}"]) + "\n", encoding="utf-8")
    except OSError:
        pass


replies.NOTE = note_miss


def understand(text):
    """What to do on this computer, or None to send it to Claude."""
    if mac.DICTATING and not commands.BY_NAME.match(text):
        return controls.dictated(text)
    try:
        return commands.parse(text) or (lessons.action(text) if IS_MAC else None)
    except Exception as error:  # a phrase Shannon trips over still reaches Claude
        print(f"Shannon tripped on that one, so it's going to Claude. ({error})")
        note_miss(text, f"tripped ({error})")
        return None


def happened(text, did=None, went="done"):
    """For "what did you just do?", and so she knows who "he" is in what you say next. did: None when it went to Claude."""
    aware.note(text, did, went)
    if went in ("done", "claude"):
        onward.heard(commands.BY_NAME.sub("", text), did)


def ask_claude(text, send):
    """Sends it to Claude just as you said it."""
    worked = deliver(text, True, send)
    if worked:
        lessons.asked(text)
        happened(text, None, "claude")
    return worked


def take_it_back():
    """"No", right after Shannon did the wrong thing: puts it back the way it was, and keeps a note so it can be fixed."""
    _, said, action = ME.pop("action")
    note_miss(said, "you said that was wrong")
    put = ME.pop("last in other words", None)
    if put and time.time() - put[0] < 30:
        on_device.wrong(put[1])
    undo = commands.taken_back(action[1][-1] if action[0] == "steps" else action)
    mac.hush()
    undone = bool(undo) and run_command(*undo)
    following.forget()
    sorry = "Okay, I took that back." if undone else "Sorry about that."
    heard = ME.get("heard") or said
    ME["turned down"] = [*ME.get("turned down", []), choices.comes_to(action)]
    options = choices.others(heard, action, could_have_been(heard), without=ME["turned down"], fits=lambda phrases: ears.how_well(heard, phrases))
    if options:
        return ask_you(asking.which(options, heard, sorry))
    tell(f"{sorry} Say it another way, or start with \u201cClaude\u201d to send it there.", 5)
    return True


def notice_what_you_meant(text):
    """You just corrected a name, or said it again and it came out right this time. Next time it's right from the start."""
    when, before = ME.get("before") or (0, "")
    if time.time() - when > 60 or not before:
        return
    meant = commands.MEANT_IT[0] if commands.MEANT_IT else ""
    if meant and lessons.wrong_swap(meant):
        return
    heard = lessons.heard_as(before, meant) if meant else ""
    pair = (heard, meant) if heard else lessons.said_again(before, text)
    if pair and lessons.correct(*pair):
        tell(f"Got it. When I hear \u201c{pair[0]},\u201d I'll know you mean {pair[1]}.", 5)


def could_have_been(text):
    """Everything both ears made of it, and of the time before if you'd just said it already."""
    before = ears.the_time_before(text)
    return ears.what_else(text) + (ears.what_else(before) if before and choices.again(text, before) else [])


def ask_you(question):
    """Puts a question on the screen. The next thing you say is the answer."""
    ME["did"], ME["action"] = "asked", None
    if asking.NOW.get("about"):
        happened(asking.NOW["about"], None, "asked")
    print(question)
    hud.SAID.append(question)
    hud.show(question, asking.PATIENCE, lines="\n" in question)
    return True


ON_PURPOSE = re.compile(r"\b(?:again|more|once|twice|times|repeat)\b", re.I)  # "do that again" isn't you putting her right
CALLED_OFF = ("later", "timer", "every", "price watch", "reminder", "reminder moved", "list")  # "cancel that" right after one of these is about it


def respond(text, args, send):
    """Does what you said, or sends it to Claude. Returns True if it worked."""
    ME["did"] = ""
    if voice_test.going():  # you're reading out loud, so nothing opens
        ME["did"] = "voice test"
        return voice_test.hear(text)
    print(f"You said: {text}")
    hud.show(f"\u201c{text}\u201d", 2.5)
    if hands.told_to_stop(text):
        asking.NOW.clear()
        lessons.did(None)
        tell("Claude's hands are off your Mac until you ask for something new.")
        return True
    talking = not args.here and not mac.DICTATING
    was, reply = dict(asking.NOW), asking.answer(text) if talking else None  # a question's up, so this may be about that
    if reply:
        kind, words = reply
        if kind == "drop":
            ME["did"] = "answer"
            tell("Okay.", 2)
            return True
        if kind == "ask":
            return ask_you(words)
        if kind == "claude":
            ME["did"] = "claude"
            return ask_claude(words, send)
        text = words
        print(f"So: {text}")
        hud.show(f"\u201c{text}\u201d", 2.5)
        if was.get("offer") == text and IS_MAC:
            lessons.you_meant(was["about"], text)
        elif text in was.get("options", ()) and IS_MAC:  # "two", from the list of what it could have been
            choices.remember(was["about"], text)
    picked = choices.hinted(text) if talking and IS_MAC and not reply else None
    if picked:  # "one", after "Not it?"
        text, about = picked
        print(f"So: {text}")
        choices.HINT.clear()
        choices.remember(about, text)
        wrong = (ME.get("action") or (0, "", None))[2]
        undo = commands.taken_back(wrong[1][-1] if wrong[0] == "steps" else wrong) if wrong else None
        if undo:
            run_command(*undo)
        ME["turned down"] = [*ME.get("turned down", []), choices.comes_to(wrong)] if wrong else []
        hud.show(f"\u201c{text}\u201d", 2.5)
    if IS_MAC and not reply and not mac.DICTATING and lessons.just_used() and lessons.OBJECTS.match(text.strip()):
        meant = lessons.unlearn()
        ME["did"] = "claude"
        tell("Okay, I've forgotten that one. Asking Claude instead.")
        return ask_claude(meant, send)
    if IS_MAC and not mac.DICTATING and lessons.OBJECTS.match(text.strip()) and not lessons.ASKED and time.time() - (ME.get("action") or (0,))[0] < 30 and not controls.CLAUDE_APP.search(controls.FRONT["app"]):
        ME["did"] = "take back"
        return take_it_back()
    lessons.settle(text)
    if IS_MAC and not mac.DICTATING and replies.just_showed() and controls.DISMISS.fullmatch(text.strip()):
        hud.clear()  # "got it", about the answer you were just shown
        return True
    last = (ME.get("action") or (0, "", ("", None)))
    if IS_MAC and not mac.DICTATING and commands.only_cancelling(text) and time.time() - last[0] < 120:
        latest = last[2][1][-1] if last[2][0] == "steps" else last[2]
        meant = latest[0] in ("later", "timer", "every") or time.time() - last[0] < 20 or re.search(r"\b(?:cancel|scratch|undo|delete|remove|take)\b", text, re.I)  # "never mind" a minute later is about something else
        undo = commands.taken_back(latest) if latest[0] in CALLED_OFF and meant else None
        if undo:
            ME["action"], ME["did"] = None, "take back"
            following.forget()
            return run_command(*undo)
        if latest[0] == "note":
            tell("I don't delete notes, so that one's still in Notes.")
            return True
    if commands.cancelled(text) and not mac.DICTATING:
        if not (commands.only_cancelling(text) and IS_MAC and mac.scratch()):
            tell("Scratched. Nothing was sent.")
        return True
    question = asking.unfinished(text) if talking and not reply else ""
    if question:
        return ask_you(question)
    longer = None if args.here or mac.DICTATING else shortcuts.expand(text)
    if longer:
        print(f"That's your shortcut for: {longer}")
        text = longer
    action = None if args.here else understand(text)
    if talking and IS_MAC and action and not reply and not picked and not commands.MEANT_IT and not ON_PURPOSE.search(text) and choices.the_same_again(action, ME.get("action"), ears.TOOK.get("alone", False)):
        options = choices.others(text, action, could_have_been(text), fits=lambda phrases: ears.how_well(text, phrases))
        if options:  # it's already there, so that wasn't it
            return ask_you(asking.which(options, text, "That's what I just did."))
    if not picked and was.get("kind") != "which":
        ME["heard"], ME["turned down"] = text, []
    ME["did"] = action[0] if action else "claude"
    if action and action[0] != "look" and (IS_MAC or action[0] in ("url", "urls", "leave it")):
        learned = lessons.just_used() and lessons.USED["text"] == text and dict(lessons.USED)
        already_open = IS_MAC and commands.one_thing(text, action)
        if already_open and safari.open_if_there(already_open, elsewhere=True):  # "go to the MrBeast video"
            ME["did"], ME["before"], ME["action"] = "tab", (time.time(), text), (time.time(), text, ("tab", ("find", already_open, None)))
            happened(text, ME["action"][2])
            following.did(text, action)
            return True
        steps = action[1] if action[0] == "steps" else [action]
        opened = ME.pop("opened", None)
        if opened and time.time() - opened[0] < 4 and steps[0][0] in ON_THE_PAGE:  # the page you asked for a moment ago may still be on its way
            safari.wait_for_page(opened[1], ("", ""), 5, settle=0.1)
        aware.NOW["said"] = following.MADE.get(commands.BY_NAME.sub("", text)) or commands.own_words(text)  # "what about CPI?" stands for "when's CPI?"
        safari.INSTEAD.clear()
        worked = run_command(*action)
        aware.NOW.clear()
        action = safari.INSTEAD.pop("action", action)
        if worked and IS_MAC and steps[-1][0] == "url" and steps[-1][1] and not spotify.takes(steps[-1][1]):
            ME["opened"] = time.time(), steps[-1][1]
        if not worked:
            note_miss(text, f"{action[0]} didn't work")
            if learned:
                tell("What I learned didn't work this time, so I'm asking Claude.")
                return ask_claude(text, send)
            if action[0] == "answer" and action[1][0] == "on the chart":  # the chart never loaded, so there's no price to read off it
                return ask_claude(text, send)
            if action[0] == "file" and controls.CLAUDE_APP.search(controls.FRONT["app"]):
                tell("No file by that name on this Mac, so I'm asking Claude.")  # it may be something from this chat
                return ask_claude(text, send)
        elif learned and learned["new"]:
            tell(f"I learned that one from {'you' if learned.get('yours') else 'Claude'}. Say \u201cno\u201d if it's wrong.", 5)
        elif IS_MAC and not learned:
            notice_what_you_meant(text)
            lessons.count(action, text)
        ME["before"] = time.time(), text
        ME["action"] = (time.time(), text, action) if worked else None
        if not mac.DICTATING:
            happened(text, action, "done" if worked else "failed")
        following.did(text, action) if worked else following.forget()  # "what about London?" can come next
        if worked and IS_MAC and talking and ears.SHAKY and not commands.MEANT_IT and not reply and not picked and steps[-1][0] in choices.ONCE:  # it went ahead, and says what else it could have been
            short = choices.hint(text, choices.others(text, action, ears.what_else(text), fits=lambda phrases: ears.how_well(text, phrases), near=True))
            if short:
                hud.show(f"{hud.SAID[-1] if hud.SAID else ''}\n{short}", choices.SHOWN, lines=True)
        return worked
    following.forget()
    looking_for = None if action or args.here or not IS_MAC or mac.DICTATING else commands.maybe_open(text)
    if looking_for and safari.open_if_there(looking_for):  # "go back to my practice test"
        ME["did"], ME["before"], ME["action"] = "tab", (time.time(), text), (time.time(), text, ("tab", ("find", looking_for, None)))
        happened(text, ME["action"][2])
        return True
    closing = None if action or args.here or not IS_MAC or mac.DICTATING else commands.maybe_close(text)
    closed = safari.close_if_there(closing) if closing else None
    if closed is not None:  # "close my practice test"
        ME["did"], ME["before"], ME["action"] = "close", (time.time(), text), None
        happened(text, ("close", ("", 1, "")), "done" if closed else "failed")
        return closed
    if IS_MAC and not action and not args.here and 2 <= len(text.split()) <= 6 and not text.endswith("?") and screen.menu_named(text):
        happened(text, ("press", (text.strip(" ."), "")))
        return True  # "New Private Window": a command in the menus of the app you're in
    named = "Shannon, " if commands.BY_NAME.match(text) else ""
    hers = talking and IS_MAC and not action and not reply and not ME.get("in other words") and (named or not controls.CLAUDE_APP.search(controls.FRONT["app"]))
    plain = on_device.plainer(commands.own_words(text), lambda words: understand(named + words)) if hers else None
    if plain:  # no rule covers that, and the Mac's own model says it means this
        print(f"So: {plain}")
        hud.show(f"\u201c{plain}\u201d", 2.5)
        ME["in other words"] = commands.own_words(text)
        try:
            return respond(named + plain, args, send)
        finally:
            ME["last in other words"] = time.time(), ME.pop("in other words")
    question = asking.not_sure(text, ears.PLAIN) if talking and not action and not reply else ""
    if question:
        note_miss(text, "asked back")
        return ask_you(question)
    if not action and len(text.split()) <= 10 and commands.LIKE_A_COMMAND.match(text):
        note_miss(text, "went to Claude")
    picture = bool(action) and IS_MAC
    extra = screen.for_claude(text) if IS_MAC and not picture and not args.here else ""
    extra = extra or (aware.just_before(text) if IS_MAC and not picture and not args.here and not mac.DICTATING else "")
    done = deliver(text, to_claude=not args.here, send=send, extra=extra, picture=picture)
    ME["before"], ME["action"] = (time.time(), text), None
    if not mac.DICTATING:
        happened(text, None, "claude" if done else "failed")
    if done and not args.here and IS_MAC:
        lessons.asked(text, attached=bool(extra) or picture)
    if done and not args.here:
        with_it = " with a picture of your screen" if picture else " with what you have selected" if extra.startswith("What I have selected") else " with the page you're on" if extra and not extra.startswith("(Just before") else ""
        tell(f"Sent to Claude{with_it}." + (" Say \u201cgo back\u201d when you're done here." if ME.get("stayed") else "") if send else "In Claude. Press Enter to send.")
    return done


def respond_freely(text, held, args, send):
    """The same in free flow, where not everything that's said is for Shannon. held: you had the key down, so this was."""
    ME["did"] = ""
    what, words = flow.sentence(text, held)
    if what == "no":  # it's between you and whoever you're with, so it isn't written down either
        hud.show(words, 3) if words else hud.clear()
        return
    flow.useful()
    if what == "done":
        flow.ON.clear()
        tell("Okay, done listening.", 2)
    elif what == "wait":
        hud.show(f"\u201c{words}\u2026\u201d", 4)
    else:
        respond(words, args, send)
        if ME.get("action") and time.time() - ME["action"][0] < 5:
            flow.LATELY["did"] = time.time()
        if voice_test.going():
            flow.ON.clear()


class Due:
    """Something you asked for earlier, and now it's time: "at 9:25 pull up MNQ"."""

    def __init__(self, does, late=0):
        self.does, self.late = does, late


READY = {"words": time.time(), "look": 0.0}  # when it last worked out what you meant, and when to look again


def words_ready():
    """A sentence it hasn't had before goes all the way through, so everything that takes is at hand."""
    READY["words"] = time.time()
    commands.how_sure(f"Show me the thing we talked about at {READY['words']:.0f}")


def stay_ready(model):
    """Keeps the first phrase after a break as quick as the rest. While you're at your Mac that takes a bit of silence every few minutes, and one straight away when you come back. While you're gone, nothing."""
    now = time.time()
    if TALKING.is_set():
        if now - READY["words"] > ears.RESTED:
            words_ready()
        return
    if now - ears.USED[0] < 2 * ears.RESTED or now < READY["look"]:
        return
    READY["look"] = now + 2
    away = mac.idle_for()
    if away is not None and away < 30:
        ears.wake(model)
        words_ready()


def do_it_now(due, send):
    """Does what you asked for earlier, the way it would if you said it now."""
    plain = re.sub(r"^Shannon, ", "", due.does)
    said = plain[:1].lower() + plain[1:]
    if due.late > 180:  # the Mac was asleep
        tell(f"It's past the time you wanted me to {said}. Say it again if you still want it.", 8)
        return False
    print(f"It's time: {plain}")
    hud.show(f"It's time: {said}", 4)
    controls.FRONT.update(mac.front())
    controls.HUSHED, controls.SHOWING = False, ""
    commands.CLEARLY = True
    action = commands.parse(shortcuts.expand(plain) or due.does)
    worked = run_command(*action) if action else ask_claude(plain, send) if everyday.TO_CLAUDE.match(plain) else False
    if not worked:
        tell(f"I couldn't {said}.", 6)
        note_miss(plain, "didn't work when its time came")
    play("Pop" if worked else "Basso")
    return worked


def record(events, heard):
    """Records while you hold the key. It runs beside everything else, so you can say the next thing while the last one is still happening."""
    recorder, recording, hushed, place, looking, ahead = mic.Recorder(), False, False, {}, None, None
    flow.WISH[:] = [events]

    def look_around(place):  # which app you're in as you start to talk
        try:
            place.update(mac.front())
        except OSError:
            return
        threading.Thread(target=screen.notice, args=(dict(place),), daemon=True).start()

    while True:
        event = events.get()
        try:
            if event == "down" and not recording:  # held keys repeat "down"
                hushed = mac.hush()  # stop reading aloud when you start to talk
                if not (IS_MAC and scripts.settings().get("mute", True) and mic.quiet_please()):  # with something playing, the silence is the signal
                    play("Tink", 0.35)  # first, and softly, so the microphone misses most of it
                recorder.start()
                recording = True
                TALKING.set()
                place = {}

                def so_far(words, turn=time.time(), place=place):  # what you've said up to a pause
                    if recording and not voice_test.going():
                        hud.show(f"\u201c{words}\u201d", 0)
                        if IS_MAC and not mac.DICTATING and not asking.waiting():
                            threading.Thread(target=begin_early, args=(words, turn, place), daemon=True).start()

                ahead = ears.HeadStart(MODEL, recorder.so_far, so_far) if MODEL else None
                print("Listening...")
                hud.show(voice_test.reading() or asking.waiting() or "Listening\u2026", 0)
                if IS_MAC:
                    looking = threading.Thread(target=look_around, args=(place,), daemon=True)
                    looking.start()
            elif event == "flow" and not recording:
                if flow.go(recorder, events, heard, MODEL) == "stop":
                    return
            elif event in ("tap", "twice") and recording and IS_MAC and ears.quiet_for(recorder.so_far()) is None:  # a quick press with nothing said. Two mean you'd rather not hold it
                recording = False
                TALKING.clear()
                recorder.drop()
                mic.sound_back()
                if ahead:
                    ahead.over.set()
                if voice_test.going():
                    hud.show(voice_test.reading(), 0)
                elif event == "twice":
                    if flow.go(recorder, events, heard, MODEL) == "stop":
                        return
                elif hushed or asking.waiting():
                    hud.show(asking.waiting(), 0) if asking.waiting() else hud.clear()
                else:
                    hud.show("Hold the key while you talk, or tap it twice to talk freely.", 3)
            elif event in ("up", "tap", "twice") and recording:
                let_go, finished = time.time(), False
                try:
                    finished = (ears.quiet_for(recorder.so_far()) or 0) >= 0.25
                except Exception:  # another version of the speech library
                    pass
                if not finished:
                    time.sleep(0.12)  # people let go a little before they finish the last word
                recording = False
                audio = recorder.so_far()  # turning the microphone off takes a moment, so that comes after
                hud.show(voice_test.reading() or asking.waiting() or "\u2026", 0)
                if looking:
                    looking.join(1.5)
                heard.put((audio, place, hushed, ahead, {"mic": recorder.warm_up_time(), "own": recorder.own, "let go": let_go, "held": let_go - recorder.asked}))
                TALKING.clear()
                recorder.drop()
                mic.sound_back()
            elif event == "stop":
                recorder.drop()
                mic.sound_back()
                return
        except Exception as error:
            recording = False
            mic.sound_back()
            heard.put((error, {}, False))
            TALKING.clear()


def main():
    global MODEL, SEND
    parser = argparse.ArgumentParser(description="Hold a key and talk to your Mac, or to Claude.")
    parser.add_argument("--review", action="store_true", help="don't send; you press Enter yourself")
    parser.add_argument("--send", action="store_true", help=argparse.SUPPRESS)  # old flag, now the default
    parser.add_argument("--here", action="store_true", help="paste at the cursor instead of in Claude")
    parser.add_argument("--plain", action="store_true", help="no messages on the screen")
    parser.add_argument("--model", default="small.en", help="base.en and tiny.en are faster but less accurate")
    args = parser.parse_args()
    send = SEND = not args.review and not args.here

    from pynput import keyboard

    from talk_key import TalkKey

    commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = IS_MAC
    if IS_MAC:
        scripts.out_of_the_dock()
    print("Loading the speech model (the first run downloads it)...")
    model = MODEL = ears.load(args.model, fast_cores())
    ears.warm_up(model)
    commands.practice()
    if IS_MAC:
        scripts.begin()
        if not args.plain:
            hud.start()

    # On some keyboards right Option reports as AltGr, so accept that on a Mac too.
    talk_keys = {keyboard.Key.alt_r, keyboard.Key.alt_gr} if IS_MAC else {keyboard.Key.ctrl_r}
    talk_name = "right Option" if IS_MAC else "right Ctrl"
    events = queue.Queue()

    taps = flow.Key()

    def holding(down):  # only makes a note of it. The slow work happens elsewhere
        mac.HOLDING = down
        if not down:
            mac.LET_GO = time.time()
        events.put(taps.turned(down))

    key = TalkKey(talk_keys, holding, tell, IS_MAC)
    key.start()
    print(f"Ready. Hold {talk_name} and talk. Ctrl+C quits.")
    if IS_MAC and aware.something_new():
        hud.show("Shannon is ready, with something new. Hold right Option and say \u201cwhat's new with you?\u201d", 8)
    else:
        hud.show(f"Shannon is ready. Hold {talk_name} and talk.", 4)
    if IS_MAC:
        ask_for_hands()

    testing = None
    if IS_MAC and checkup.due():
        testing = threading.Thread(target=checkup.run, args=(lambda audio: ears.hear(model, audio, commands.how_sure), args.model, fast_cores()), daemon=True)
        testing.start()
    if IS_MAC:
        threading.Thread(target=wake_quick, args=(testing,), daemon=True).start()
    heard = queue.Queue()
    if IS_MAC:
        mac.SAID_NEXT[:] = [heard]
    threading.Thread(target=record, args=(events, heard), daemon=True).start()
    if IS_MAC:
        hands.open_door(heard)
        mac.WHEN_DUE = lambda does, late: heard.put((Due(does, late), {}, False))
        routines.watch(lambda does: heard.put((Due(does), {}, False)))
    version = words_version()
    pick_up()
    try:
        while not mac.QUITTING:
            WORKING.clear()
            try:
                audio, place, hushed, *more = heard.get(timeout=0.2)
            except queue.Empty:
                lessons.quiet()
                if IS_MAC and not TALKING.is_set() and not (testing and testing.is_alive()):
                    ears.get_names_ready(model)
                if IS_MAC and not (testing and testing.is_alive()):
                    stay_ready(model)
                if newer_me() and not flow.ON.is_set():
                    mac.restart(None)
                if not TALKING.is_set() and not flow.ON.is_set():
                    version = up_to_date(version)
                continue
            WORKING.set()
            if isinstance(audio, Due):
                if TALKING.is_set():  # you come first
                    heard.put((audio, place, hushed))
                    time.sleep(0.1)
                    continue
                try:
                    do_it_now(audio, send)
                except Exception as error:
                    note_miss(f"{audio.does} ({error})", "tripped when its time came")
                continue
            if hasattr(audio, "wants"):  # Claude is asking for something, and you come first
                if TALKING.is_set() and not audio.done.is_set():
                    heard.put((audio, place, hushed))
                    time.sleep(0.1)
                else:
                    print(f"Claude asked: {audio.wants} {json.dumps(audio.given)[:160]}")
                    hands.carry_out(audio, understand, run_command, MISSED)
                continue
            ahead, times = more or (None, {})
            try:
                if isinstance(audio, Exception):
                    raise audio
                version = up_to_date(version, now=True)
                if times.get("flow"):
                    place = mac.front()  # the last thing you asked for may have changed it
                controls.FRONT.update(voice_test.A_PAGE if voice_test.going() else place)
                controls.HUSHED, controls.TIMING, controls.AWAKE, controls.SHOWING = hushed, bool(mac.TIMERS or mac.PAUSED), mac.awake_now(), replies.just_showed()
                waited = time.time() - times.get("let go", time.time())
                text = ears.hear(model, audio, None if mac.DICTATING or args.here else commands.how_sure, ahead and ahead.finish(audio))
                commands.CLEARLY = ears.CLEARLY
                ready = time.time()
                if times.get("flow"):
                    respond_freely(text, times["flow"] == "held", args, send)
                    if ME["did"]:
                        checkup.note_times(0.0, times["held"], ready - times["let go"], bool(ears.TOOK.get("early")), time.time() - ready, ME["did"], {"free flow": 1.0, "quick": ears.TOOK.get("quick", 0), "alone": 1.0 if ears.TOOK.get("alone") else 0.0})
                    continue
                if not text and hushed:  # a quick tap to stop the reading
                    hud.clear()
                    continue
                if not text:
                    nothing = mic.heard_nothing(audio, times.get("own")) or "Didn't catch that."
                    voice_test.put_up(nothing) if voice_test.going() else tell(nothing)
                    play("Basso")
                    continue
                if voice_test.going():
                    voice_test.NOW["audio"] = audio
                play("Pop" if respond(text, args, send) else "Basso")
                READY["words"] = time.time()
                if times:
                    checkup.note_times(times["mic"], times["held"], ready - times["let go"], bool(ears.TOOK.get("early")), time.time() - ready, ME["did"], {"waited": waited, **{part: ears.TOOK.get(part, 0) for part in ("quick", "sure", "listening", "names", "checks")}, "alone": 1.0 if ears.TOOK.get("alone") else 0.0})
            except Exception as error:  # one bad phrase should never stop Shannon
                play("Basso")
                tell(f"That didn't work: {error}")
                where = traceback.extract_tb(error.__traceback__)[-1]
                note_miss(f"{error} ({Path(where.filename).name} line {where.lineno})", type(error).__name__)
                if IS_MAC and isinstance(error, subprocess.CalledProcessError):
                    print(f"{buttons.how_to_allow('If your Mac blocked it')} And look under Automation there.")
            finally:
                if mac.LET_GO <= times.get("let go", mac.LET_GO):  # unless you've said something else since
                    mac.LET_GO = 0.0
        print("Bye." if mac.QUITTING != "restart" else "Restarting...")
    except KeyboardInterrupt:
        print("\nBye.")
    finally:
        events.put("stop")
        key.stop()
        if IS_MAC and mac.QUITTING != "restart":
            mac.let_it_sleep()
    if mac.QUITTING == "restart":
        start_again()


if __name__ == "__main__":
    main()
