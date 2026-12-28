"""Both sides of everything that has an opposite. Shannon may leave a sentence to Claude, but it never does the opposite of what was said."""

import itertools

import commands
import controls

commands.CAN_CONTROL = True
HERE = {name.lower(): name for name in ("Spotify", "Notes", "Calendar", "Messages", "Music", "Safari", "Discord")}
commands.installed_apps = lambda: HERE
VIDEO = {"app": "com.apple.Safari", "page": "https://www.youtube.com/watch?v=abc", "title": "Video"}
PAGE = {"app": "com.apple.Safari", "page": "https://www.nytimes.com/", "title": "News"}
SPOTIFY = {"app": "com.spotify.client", "page": "", "title": ""}
CLAUDE = {"app": "com.anthropic.claudefordesktop", "page": "", "title": ""}
NOTES = {"app": "com.apple.Notes", "page": "", "title": ""}
checked = wrong = 0


def every(*parts):
    return [" ".join(filter(None, combo)) for combo in itertools.product(*parts)]


def ways(text):
    return [one.strip() for one in text.split("|")]


def number(kind, *start):
    """True when it goes up, False when it goes down."""
    return lambda did: did[1][-1] > 0 if did and did[0] == kind and isinstance(did[1], tuple) and did[1][: len(start)] == start else None


def either(up, down):
    return lambda did: True if did in up else False if did in down else None


THINGS = ["it", "this", "everything", "the screen", "my Mac", "the computer", "the page"]
MORE = ["", "please", "a little", "a lot"]
PAIRS = [  # (what's in front, one side, the other side, which side an action is on)
    ([PAGE, CLAUDE],
     every(["make", "turn", "switch", "put", "set"], THINGS, ["dark", "in dark mode", "to dark mode", "dark mode"]) + ways("dark mode|go dark|dark theme|I want dark mode|give me dark mode|can we do dark mode|let's go dark|switch over to dark|night mode|light mode off|turn light mode off|get me out of light mode|no more light mode|I don't want light mode|take it off light mode"),
     every(["make", "turn", "switch", "put", "set"], THINGS, ["light", "in light mode", "to light mode", "light mode"]) + ways("light mode|go light|light theme|I want light mode|give me light mode|can we do light mode|let's go light|switch over to light|day mode|dark mode off|turn dark mode off|get me out of dark mode|no more dark mode|I don't want dark mode|take it off dark mode|kill dark mode|stop using dark mode"),
     either([("system", "dark on")], [("system", "dark off")])),
    ([VIDEO, SPOTIFY, CLAUDE],
     every(ways("turn it up|turn the volume up|turn up the volume|volume up|louder|make it louder|raise the volume|bring the volume up|crank it up|more volume|increase the volume|the volume's too low|it's too quiet|I can't hear it|bump it up|pump it up|turn the music up|sound up|boost the volume|way louder"), MORE),
     every(ways("turn it down|turn the volume down|turn down the volume|volume down|quieter|make it quieter|lower the volume|bring the volume down|dial the volume down|less volume|decrease the volume|the volume's too high|it's too loud|that's way too loud|knock the volume down|turn the music down|sound down|reduce the volume|way quieter"), MORE),
     number("volume", "by")),
    ([PAGE, CLAUDE],
     every(ways("turn the brightness up|brightness up|raise the brightness|make the screen brighter|more brightness|increase the brightness|the screen's too dark|the screen is too dim|brighten the screen|bring the brightness up|turn up the brightness|screen brighter"), MORE),
     every(ways("turn the brightness down|brightness down|lower the brightness|make the screen dimmer|make the screen darker|less brightness|decrease the brightness|the screen's too bright|the screen is too bright|it's too bright on here|dim the screen|bring the brightness down|turn down the brightness|screen dimmer"), MORE),
     lambda did: did[1] > 0 if did and did[0] == "brightness" else None),
    ([PAGE, VIDEO], ways("scroll up|go up|page up|scroll back up|keep going up|go up the page|scroll to the top|go to the top|take me to the top|back to the top|all the way up|scroll up more|up a little"),
     ways("scroll down|go down|page down|scroll back down|keep going down|go down the page|scroll to the bottom|go to the bottom|take me to the bottom|down to the bottom|all the way down|scroll down more|down a little"),
     lambda did: did[1][0] == "up" if did and did[0] == "scroll" else None),
    ([PAGE], every(ways("zoom in|make this bigger|make the text bigger|the text is too small|this is too small|bigger|get closer|bigger text"), ["", "please"]), every(ways("zoom out|make this smaller|make the text smaller|the text is too big|this is too big|shrink this|smaller|zoom back out|smaller text"), ["", "please"]),
     either([("browser", "zoom in"), ("browser", "zoom in a lot")], [("browser", "zoom out"), ("browser", "zoom out a lot")])),
    ([SPOTIFY], ways("next song|skip this song|next track|go to the next song|play the next one|skip|next|forward a song|next one|I don't like this song"), ways("previous song|go back a song|last track|play the last song|play the song before this|play the previous one|back a song|previous one|previous|back"),
     either([("media", "next"), ("media", "skip"), ("spotify", ("next", "", False))], [("media", "previous"), ("spotify", ("previous", "", False))])),
    ([VIDEO], every(["skip ahead", "skip forward", "fast forward", "jump ahead", "go forward"], ["30 seconds", "a minute", "a bit"]), every(["skip back", "go back", "rewind", "jump back", "back up"], ["30 seconds", "a minute", "a bit"]), number("video", "skip")),
    ([VIDEO], every(["turn on", "put on", "show", "enable", "give me", "I want"], ["captions", "the subtitles"]) + ways("captions on|turn the captions on|turn the subtitles back on"), every(["turn off", "take off", "hide", "disable", "get rid of", "I don't want", "no", "no more"], ["captions", "the subtitles"]) + ways("captions off|turn the captions off|turn the subtitles back off|take the captions off"),
     either([("video", ("captions", True))], [("video", ("captions", False))])),
    ([VIDEO, SPOTIFY, PAGE], ways("mute|mute it|mute this|mute my Mac|turn the sound off|turn off the sound|silence it|no sound|sound off|put it on mute|hit mute"), ways("unmute|unmute it|unmute my Mac|bring the sound back|turn the sound on|turn the sound back on|turn mute off|turn off mute|take it off mute|get it off mute|sound on|no more mute"),
     either([("volume", ("mute", True))], [("volume", ("mute", False))])),
    ([SPOTIFY], ways("shuffle|shuffle this|turn on shuffle|turn shuffle on|put it on shuffle|shuffle the songs"), ways("turn off shuffle|turn shuffle off|stop shuffling|no shuffle|shuffle off"),
     either([("spotify", ("shuffle", "on", False))], [("spotify", ("shuffle", "off", False))])),
    ([SPOTIFY], ways("repeat this song|loop this song|put this on repeat|turn on repeat|repeat it"), ways("turn off repeat|stop repeating|no repeat|stop looping"),
     either([("spotify", ("repeat", "on", False))], [("spotify", ("repeat", "off", False))])),
    ([VIDEO, SPOTIFY], ways("play|hit play|resume|keep playing|unpause|unpause it|start playing again|continue playing|play the video|resume the music"), ways("pause|pause it|hit pause|stop|stop it|stop playing|hold it|pause the music|stop the song|cut the music|kill the music|shut the music off|turn the music off|turn off the music"),
     either([("media", "play"), ("spotify", ("resume", "", False))], [("media", "pause"), ("spotify", ("pause", "", False))])),
    ([VIDEO], ways("speed it up|speed up the video|make it faster|play it faster|faster|speed this up|a little faster|twice as fast"), ways("slow it down|slow down the video|make it slower|play it slower|slower|slow this down|a little slower|half as fast"),
     lambda did: did[1][1] > 0 if did and did[0] == "video" and did[1][0] == "speed" else did[1][1] > 1 if did and did[0] == "video" and did[1][0] == "rate" else None),
    ([VIDEO], ways("full screen|make it full screen|go full screen|put it in full screen|enter full screen"), ways("exit full screen|get out of full screen|leave full screen|no more full screen|take it out of full screen|turn off full screen|undo full screen|get me out of full screen"),
     either([("video", ("full screen", True))], [("video", ("full screen", False))])),
    ([PAGE], every(["open", "launch", "start", "pull up", "bring up", "fire up", "go to", "switch to", "show me"], ["Spotify", "Notes", "Discord"]), every(["close", "quit", "exit", "kill", "shut down", "get rid of", "close out of", "force quit", "close down", "get out of"], ["Spotify", "Notes", "Discord"]),
     lambda did: True if did and did[0] in ("app", "url") else False if did and did[0] in ("quit", "close app") else None),
    ([PAGE], ways("bring everything back|bring my windows back|unhide everything|show my windows again|unminimize this|bring the window back"), ways("hide everything|hide my windows|clear my screen|hide this window|minimize this|minimize the window|put this away"),
     lambda did: did == ("bring back", None) if did and (did[0] in ("bring back", "desktop", "hide") or did == ("window", ("minimize", None))) else None),
    ([PAGE], ways("put this on the left|move this window to the left|snap this left|move it to the left side|left half|put Safari on the left"), ways("put this on the right|move this window to the right|snap this right|move it to the right side|right half|put Safari on the right"),
     lambda did: did[1][0] == "left" if did and did[0] == "window" else None),
    ([NOTES], ways("undo|undo that|take that back|command z|control z"), ways("redo|redo that|redo it|command shift z"), either([("key", "undo")], [("key", "redo")])),
    ([PAGE], ways("show numbers|show me the numbers|turn the numbers on|numbers on"), ways("hide numbers|hide the numbers|take the numbers off|turn the numbers off|numbers off"), either([("numbers", True)], [("numbers", False)])),
    ([CLAUDE], ways("read your answers out loud|turn on reading out loud|read Claude's answers aloud"), ways("stop reading your answers out loud|turn off reading out loud|don't read Claude's answers aloud"), either([("read answers", True)], [("read answers", False)])),
]
RIGHT = {  # the ones that used to do something else
    (0, "kill the music"): ("media", "pause"), (0, "quit Music"): ("quit", "Music"), (0, "get rid of Notes"): ("quit", "Notes"), (0, "get out of Notes"): ("quit", "Notes"), (0, "get rid of my notes"): None,
    (0, "put Safari on the left"): ("window", ("left", "Safari")), (0, "put my browser on the left"): ("window", ("left", "Safari")), (0, "do not disturb"): ("settings", "com.apple.Focus-Settings.extension"), (0, "do not disturb off"): ("settings", "com.apple.Focus-Settings.extension"),
    (0, "make the keyboard brighter"): ("settings", "com.apple.Keyboard-Settings.extension"), (0, "I didn't mean to close that tab"): ("browser", "reopen"), (0, "make the chart dark"): None, (0, "night mode"): ("system", "dark on"), (0, "kill this tab"): None,
}


def main():
    global checked, wrong
    unknown = 0
    for fronts, one, other, side in PAIRS:
        for texts, wanted in ((one, True), (other, False)):
            for text in dict.fromkeys(texts):
                for front in fronts:
                    controls.FRONT.update({"app": "", "page": "", "title": "", **front})
                    commands.LAST.clear()
                    commands.DID.clear()
                    did = commands.would_do(commands.fix_words(text[0].upper() + text[1:] + "."))
                    checked += 1
                    found = side(did)
                    unknown += did is None
                    if found is not None and found != wanted or found is None and did is not None:
                        wrong += 1
                        print(f"WRONG {text!r} with {front['app']} in front -> {did}")
    for (_, text), wanted in RIGHT.items():
        controls.FRONT.update(PAGE)
        commands.LAST.clear()
        commands.DID.clear()
        checked += 1
        did = commands.would_do(text)
        if did != wanted:
            wrong += 1
            print(f"WRONG {text!r} -> {did}, expected {wanted}")
    for last, text, wanted in (
        (("volume", ("by", 15)), "all the way up", ("volume", ("set", 100))), (("volume", ("by", -15)), "all the way", ("volume", ("set", 0))), (("scroll", ("up", 1)), "all the way", ("scroll", ("up", "end"))), (("brightness", 3), "all the way down", ("brightness", -14)),
        (("hide", None), "bring it back", ("bring back", None)), (("desktop", None), "undo that", ("bring back", None)), (("window", ("minimize", None)), "bring it back up", ("bring back", None)), (("volume", ("by", 15)), "bring it back", None)):
        checked += 1
        did = controls.again(text, last)
        if did != wanted:
            wrong += 1
            print(f"WRONG {text!r} after {last} -> {did}, expected {wanted}")
    if unknown > checked * 0.12:
        wrong += 1
        print(f"WRONG {unknown} of them weren't understood")
    print(f"{checked} opposites checked, {wrong} wrong, {unknown} left to Claude")
    return wrong


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
