"""Checks music in Spotify's app: what you say, what's on its pages, and which buttons get pressed. Run: python3 test_spotify.py"""

import sys
import time
import types

import buttons
import commands
import controls
import following
import hud
import mac
import spotify

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
APPS = {name.lower(): name for name in ("Safari", "Notes", "Claude", "Messages", "Music", "Spotify", "Calendar", "Mail")}
NEWS, VIDEO, CLAUDE, INSIDE = ("com.apple.Safari", "https://www.cnbc.com/"), ("com.apple.Safari", "https://www.youtube.com/watch?v=abc"), ("com.anthropic.claudefordesktop", ""), ("com.spotify.client", "")
SEARCH, LIKED = "https://open.spotify.com/search/", "https://open.spotify.com/collection/tracks"
checked = wrong = 0


def check(what, got, wanted=True):
    global checked, wrong
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {what}\n       {got}\n       wanted {wanted}")


def say(*lines, front=NEWS, apps=APPS):
    """What each one does, one after the other."""
    commands.installed_apps = lambda: dict(apps)
    for kept in (commands.DID, commands.OPENED, commands.LAST):
        kept.clear()
    following.forget()
    controls.FRONT.update(app=front[0], page=front[1], title="")
    found = []
    for text in lines:
        got = commands.parse(commands.fix_words(text))
        following.did(commands.fix_words(text), got) if got else following.forget()
        found.append(got)
    return found if len(lines) > 1 else found[0]


play = lambda words, show=False: ("spotify", ("play", words, show))
does = lambda kind, words="", show=False: ("spotify", (kind, words, show))

# what you say, from wherever you are
for text, wanted in {
    "Okay, now on Spotify, I play my like to songs": does("liked"), "Play my liked songs": does("liked"), "On Spotify play my liked songs": does("liked"), "Play my likes on Spotify": does("liked"), "Play my Spotify likes": does("liked"),
    "On Spotify, play my light sounds": does("liked"), "Playing my light songs": does("liked"), "Play some just on Spotify": play("jazz"), "Play some Jez on Spotify": play("jazz"), "Play Just Dance on Spotify": play("Just Dance"), "Reason Spotify": does("resume"), "Play my workout playlist": does("mine", "workout"),
    "Play my daylist": does("mine", "daylist"), "Play the DJ": does("mine", "DJ"), "Play my top songs 2023 playlist": does("mine", "top songs 2023"), "Open my gym playlist": does("list", "gym", True), "Go to my gym playlist on Spotify": does("list", "gym", True), "What playlists do I have?": does("mine"), "Show me my playlists": ("app", "Spotify"),
    "Play this song on repeat": does("repeat", "on"), "Can you please play my liked songs on Spotify?": does("liked"), "Play my light songs on Spotify": does("liked"), "Put on my liked songs": does("liked"), "Play all my liked songs": does("liked"), "Start playing my liked songs": does("liked"),
    "Shuffle my liked songs": does("liked", "shuffle"), "Play my liked songs on shuffle": does("liked", "shuffle"), "Open Spotify and play my liked songs": does("liked", "", True), "Go to Spotify and play my liked songs": does("liked", "", True),
    "Open my liked songs": ("url", LIKED), "Pull up my liked songs in Spotify": ("url", LIKED), "Show me my liked songs": ("url", LIKED),
    "Play Drake on Spotify": play("Drake"), "On Spotify, play Drake": play("Drake"), "Open Spotify and play Drake": play("Drake", True), "Can you play Drake through the Spotify app?": play("Drake"), "Use Spotify to play Drake": play("Drake", True),
    "Play some jazz on Spotify": play("jazz"), "Put on some Morgan Wallen on Spotify": play("Morgan Wallen"), "Play Last Night by Morgan Wallen on Spotify": play("Last Night by Morgan Wallen"), "Play the album Views on Spotify": play("the album Views"),
    "Play something by Drake on Spotify": play("artist Drake"), "Play some songs by Drake on Spotify": play("artist Drake"), "Play Discover Weekly on Spotify": play("Discover Weekly"), "I want to hear Drake on Spotify": play("Drake"),
    "Play my gym playlist on Spotify": does("mine", "gym"), "On Spotify play my playlist called Freeway": does("mine", "Freeway"), "Play my Discover Weekly on Spotify": does("mine", "Discover Weekly"), "Play my playlist on Spotify": does("mine"),
    "In Spotify skip this on or go back": does("next"), "In Spotify skip this song": does("next"), "On Spotify go to the next song": does("next"), "Skip this song on Spotify": does("next"), "Next song on Spotify": does("next"),
    "On Spotify go back": does("previous"), "On Spotify go back to the last song": does("previous"), "Previous song on Spotify": does("previous"), "On Spotify, restart this song": does("over"), "Play this song again on Spotify": does("over"),
    "On Spotify skip two songs": does("next", "2"), "Skip the next 3 songs on Spotify": does("next", "3"), "On Spotify go back a couple of songs": does("previous", "2"),
    "Pause Spotify": does("pause"), "Stop Spotify": does("pause"), "On Spotify pause": does("pause"), "Pause the music on Spotify": does("pause"), "Resume Spotify": does("resume"), "Play Spotify": does("resume"), "Play music on Spotify": does("resume"), "Play something on Spotify": does("resume"),
    "Turn on shuffle on Spotify": does("shuffle", "on"), "Turn off shuffle on Spotify": does("shuffle", "off"), "Shuffle Spotify": does("shuffle", "on"), "On Spotify, put this song on repeat": does("repeat", "on"), "Stop repeating on Spotify": does("repeat", "off"),
    "Like this song": does("like"), "Add this to my liked songs": does("like"), "Save this song to my liked songs": does("like"), "Heart this song on Spotify": does("like"),
    "Play some music": does("resume"), "Put on some music": does("resume"), "Play music": does("resume"),
    "Go to Spotify and search for Drake": ("url", SEARCH + "Drake"), "Search Spotify for country music": ("url", SEARCH + "country%20music"), "On Spotify, search for lo-fi beats": ("url", SEARCH + "lo-fi%20beats"),
    "Open Spotify": ("app", "Spotify"), "Go to my Spotify library": ("app", "Spotify"), "Open my Spotify playlists": ("app", "Spotify"), "Close Spotify": ("close app", "Spotify"), "Open Spotify but don't play anything": ("app", "Spotify"),
    "Open Spotify in Safari": ("url", "https://open.spotify.com"), "Go to the Spotify website": ("url", "https://open.spotify.com"), "Play Drake on Spotify in Safari": ("url", SEARCH + "Drake#web"),
    "Play Morgan Wallen on Spotify and turn it up": ("steps", [play("Morgan Wallen"), ("volume", ("by", 15))]), "Play my liked songs and turn the volume down": ("steps", [does("liked"), ("volume", ("by", -15))]),
    "Pause it and then play my liked songs on Spotify": ("steps", [("media", "pause"), does("liked")]), "Open Gmail and play my liked songs": ("steps", [("url", "https://mail.google.com"), does("liked")]),
    "Play some Morgan Wallen songs on Spotify": play("Morgan Wallen songs"), "Play Stand by Me on Spotify": play("Stand by Me"), "Play the podcast Huberman Lab on Spotify": play("the podcast Huberman Lab"),
    "Search Spotify for jazz and play the second one": ("steps", [("url", SEARCH + "jazz"), does("nth", "2")]),
    "Play it on Spotify": ("this one", ("search", "spotify", "Play it on Spotify")), "What's playing on Spotify?": ("playing", None), "Don't play my liked songs": ("leave it", None),
    "Play Drake": play("Drake"), "Play some Looney Tunes": ("url", "https://www.youtube.com/results?search_query=Looney+Tunes"), "Play Drake on YouTube": ("url", "https://www.youtube.com/results?search_query=Drake"), "Next song": ("media", "next"), "Pause": ("media", "pause"),
}.items():
    check(text, say(text), wanted)
for text in ("Show me the news on Spotify", "Pull up a chart of Spotify", "Show me the earnings on Spotify", "What's the stock price of Spotify", "Find me jobs at Spotify", "Music", "The music is too loud", "Is Spotify down", "Can you explain how Spotify makes money"):
    got = say(text)
    check(f"{text}: that isn't about playing anything", bool(got) and (got[0] == "spotify" or "open.spotify.com" in str(got)), False)
for text, wanted in {"Turn on shuffle": does("shuffle", "on"), "Shuffle": does("shuffle", "on"), "Shuffle my music": does("shuffle", "on"), "Turn off shuffle": does("shuffle", "off"), "Turn on repeat": does("repeat", "on"), "Turn off repeat": does("repeat", "off"), "Repeat this song": does("repeat", "on"), "Put it on shuffle": does("shuffle", "on")}.items():
    check(f"nothing else has that: {text}", say(text), wanted)
for text in ("Repeat that", "Repeat", "Shuffle the deck", "Repeat after me", "Can you repeat the question", "Loop in Keith"):
    got = say(text)
    check(f"that isn't about music: {text}", bool(got) and got[0] == "spotify", False)
check("without its app, it's no use", say("Turn on shuffle", apps={"safari": "Safari"}), None)
check("at 5", say("At 5 play my liked songs")[1][1], "play my liked songs")
check("every morning", say("Play my liked songs every morning at 8")[1][2], "Play my liked songs")

# one thing after another
check("after Drake", say("Play Drake on Spotify", "What about Morgan Wallen?", "Next song", "Go back a song", "Skip it", "Play Zach Bryan", "Turn on shuffle", "Repeat this song", "Pause", "Play", "Turn it up"),
      [play("Drake"), play("Morgan Wallen"), does("next"), does("previous"), does("next"), play("Zach Bryan"), does("shuffle", "on"), does("repeat", "on"), does("pause"), does("resume"), ("volume", ("by", 15))])
check("more after a song", say("Play my liked songs", "Play something else", "Who's this by?", "Play that song by OneRepublic", "Stop the music", "Keep playing", "Loop this")[1:], [does("next"), ("playing", None), play("artist OneRepublic"), does("pause"), does("resume"), does("repeat", "on")])
check("somebody on the page, not the singer", say("Who is this?", "Who makes this?"), [None, None])
check("with Spotify in front", say("Play Drake", "Search for country music", "Skip", "Play the second one", "Go back", "Pause", "Shuffle", "Play my gym playlist", "Next", "Play Drake on YouTube", "Search YouTube for golf tips", "Pull up a chart of Nvidia", front=INSIDE),
      [play("Drake"), ("url", SEARCH + "country%20music"), does("next"), does("nth", "2"), does("previous"), does("pause"), does("shuffle", "on"), does("mine", "gym"), does("next"), ("url", "https://www.youtube.com/results?search_query=Drake"),
       ("url", "https://www.youtube.com/results?search_query=golf+tips"), ("url", "https://www.tradingview.com/chart/?symbol=NVDA")])
LIKED_FROM = lambda number, which="liked", show=False: ("spotify", ("from", (number, which), show))
for text, wanted in {
    "Start from the first song in my liked playlists": LIKED_FROM(1), "Start from the first song in my liked songs": LIKED_FROM(1), "Start my liked songs from the beginning": LIKED_FROM(1), "Play my liked songs from the top": LIKED_FROM(1), "Restart my liked songs": LIKED_FROM(1),
    "Play the third song in my liked songs": LIKED_FROM(3), "Play the first song on my liked playlist": LIKED_FROM(1), "Start with the second song in my liked songs": LIKED_FROM(2), "Start my liked songs over": LIKED_FROM(1), "Open Spotify and start my liked songs from the top": LIKED_FROM(1, "liked", True),
    "Play my gym playlist from the beginning on Spotify": LIKED_FROM(1, "gym"), "On Spotify, play the fourth song in my gym playlist": LIKED_FROM(4, "gym"),
}.items():
    check(text, say(text), wanted)
for text, wanted in {
    "Start from the first song": LIKED_FROM(1, ""), "Start from the beginning": LIKED_FROM(1, ""), "Start the playlist over": LIKED_FROM(1, ""), "Go back to the first song": LIKED_FROM(1, ""), "Play from the top": LIKED_FROM(1, ""), "Start this playlist from the beginning": LIKED_FROM(1, ""), "Start my gym playlist from the first song": LIKED_FROM(1, "gym"),
    "Play number 3": does("nth", "3"), "Play song number five": does("nth", "5"), "Play the second song": does("nth", "2"), "Restart this song": does("over"), "Start this song over": does("over"), "Play it from the top": does("over"), "Start it over from the beginning": does("over"),
}.items():
    check(f"{text}, after some music", say("Play my liked songs", text)[1], wanted)
check("the page, not the playlist", [got and got[0] for got in (say("Play my liked songs", text)[1] for text in ("Go to the top", "Go back to the top", "Jump to the top", "Scroll to the top"))], ["scroll"] * 4)
check("not about music", ["spotify" in str(say(text)) for text in ("Start from the beginning", "Go back to the first one", "Start with the first question", "Play it from the top")], [False] * 4)
check("in Claude, only when it's clearly your songs", say("Start from the first song in my liked playlists", "Start from the beginning", "Start over", front=CLAUDE), [LIKED_FROM(1), None, None])
check("a while after Spotify, other things are still themselves", [str(got)[:24] for got in say("Play Drake on Spotify", "Pull up a chart of Nvidia")][1:] + [bool(got) and got[0] == "spotify" for got in say("Play Drake on Spotify", "Play that one out loud")][1:], ["('url', 'https://www.tra", False])
check("Claude's chat is left alone", say("Play my liked songs", "Play devil's advocate", "Continue", "Play it out for me", "Can you make a playlist of songs like this?", "Skip this", "Keep going", front=CLAUDE), [does("liked"), None, None, None, None, None, None])
check("a video comes first", say("Play Drake on Spotify", "Pause", "Next song", "Play some music", front=VIDEO), [play("Drake"), ("media", "pause"), ("media", "next"), ("url", "https://www.youtube.com/results?search_query=popular+music")])
check("never mind", [spotify.taken_back(each) for each in (play("Drake"), does("pause"), does("next"), does("shuffle", "on"), does("like"))], [does("pause"), does("resume"), does("previous"), does("shuffle", "off"), None])

# without the app it's the website, as before
WITHOUT = {name: app for name, app in APPS.items() if app != "Spotify"}
for text, wanted in {
    "Play Drake on Spotify": ("url", SEARCH + "Drake"), "Play my liked songs": ("url", LIKED), "Okay, now on Spotify, I play my like to songs": ("url", LIKED), "Open Spotify": ("url", "https://open.spotify.com"), "Search Spotify for jazz": ("url", SEARCH + "jazz"),
    "Play some music": ("url", "https://www.youtube.com/results?search_query=popular+music"), "Pause Spotify": ("media", "pause"),
}.items():
    check(f"{text} (no app)", say(text, apps=WITHOUT), wanted)

# what kind of thing it is
for words, wanted in {
    "the album Views": ("Views", "album"), "the Views album by Drake": ("Views by Drake", "album"), "the podcast Huberman Lab": ("Huberman Lab", "podcast"), "Joe Rogan's podcast": ("Joe Rogan", "podcast"), "a country playlist": ("country", "playlist"),
    "Morgan Wallen songs": ("Morgan Wallen", "artist"), "artist Drake": ("Drake", "artist"), "the song Last Night": ("Last Night", "song"), "Last Night by Morgan Wallen": ("Last Night by Morgan Wallen", ""), "jazz": ("jazz", ""), "Drake": ("Drake", ""),
}.items():
    check(words, spotify.what_kind(words), wanted)

# ---------------------------------------------------------------- its pages, as they look from outside

ROLES = {"link": "AXLink", "button": "AXButton", "menu": "AXPopUpButton", "box": "AXTextField", "check": "AXCheckBox", "text": "AXStaticText"}


def page(*lines):
    return [buttons.Thing(ROLES[line.partition(" ")[0]], line.partition(" ")[2], (0, 0, 10, 10), line.partition(" ")[2]) for line in lines]


TOP = ("link Skip to main content", "button Home", "button Search", "box What do you want to play?", "button Browse", "button What's New", "button Sam", "button Open Your Library", "button Create")
LIBRARY = ("button Sunrise Pinned Playlist \u2022 Sam", "text Playlist \u2022 Sam", "button Liked Songs Playlist \u2022 Sam", "text Playlist \u2022 Sam", "button DJ Click to start listening", "text Click to start listening", "button Gym Music Playlist \u2022 Sam", "text Playlist \u2022 Sam", "button Your Top Songs 2023 Playlist \u2022 Made for Sam", "text Resume main navigation")


def along_the_bottom(song="I Ain't Worried", by=("OneRepublic",), on=False, shuffle="Enable Shuffle for Liked Songs", like="Add to Liked Songs", repeat="Enable repeat"):
    return ("button Now playing view", f"link {song}", "text Music video \u2022", *(f"link {each}" for each in by), f"button {like}", f"button {shuffle}", "button Previous", "button Pause" if on else "button Play", "button Next", f"check {repeat}", "text 1:14", "check Lyrics", "check Queue", "button Mute")


CHIPS = ("check All", "check Songs", "check Playlists", "check Artists", "check Albums", "check Podcasts & Shows")
AN_ARTIST = (*TOP, *LIBRARY, *along_the_bottom(), *CHIPS, "link Morgan Wallen", "text Artist", "button Play", "button Just Good Music By Spotify", "button Play Just Good Music", "link Just Good Music", "text By Spotify",
             "button Play Last Thing You Need", "link Last Thing You Need", "text Song \u2022", "link Morgan Wallen", "menu More options for Last Thing You Need", "button Add to Liked Songs", "button Play Last Night", "link Last Night", "text E Song \u2022", "link Morgan Wallen",
             "menu More options for Last Night", "button Add to Liked Songs", "button Play Morgan Wallen Radio", "link Morgan Wallen Radio", "text Playlist \u2022", "link Spotify", "menu More options for Morgan Wallen Radio", "button Save to Your Library", "button Play I'm The Problem", "link I'm The Problem", "text Album \u2022", "link Morgan Wallen", "menu More options for I'm The Problem")
A_SONG = (*TOP, *along_the_bottom(), *CHIPS, "link Last Night", "text E Song \u2022", "link Morgan Wallen", "button Play", "button Play Last Night (Night Version)", "link Last Night (Night Version)", "text Song \u2022", "link Some Band", "menu More options")
LIKES = (*TOP, *LIBRARY, *along_the_bottom(), "text Playlist", "link Sam", "text \u2022 472 songs , 23 hr 47 min", "button Play Liked Songs", "button Enable Shuffle for Liked Songs", "button Download", "button Play 4 Raws by EsDeeKid", "link 4 Raws", "link EsDeeKid")
HOME = (*TOP, *LIBRARY, *along_the_bottom(), "check All", "check Music", "link Liked Songs", "button Play", "link 2016 Rap Hits", "button Play", "link One Direction", "button Pause", "button Discover Weekly Your shortcut to hidden gems", "button Play Discover Weekly", "link Discover Weekly")

names = lambda found: [row.name for row in spotify.rows(page(*found))]
BY = (*TOP, *along_the_bottom(), *CHIPS, "link Stand by Me", "text Song \u2022", "link Ben E. King", "button Play", "button Play Stand by Me", "link Stand by Me", "text Song \u2022", "link Ben E. King", "menu More options for Stand by Me", "button Play Lean On Me by Bill Withers", "link Lean On Me", "link Bill Withers")
check("names with a by in them", [(row.name, row.by) for row in spotify.rows(page(*BY))], [("Stand by Me", ["Ben E. King"]), ("Stand by Me", ["Ben E. King"]), ("Lean On Me", ["Bill Withers"])])
check("an artist's results", names(AN_ARTIST), ["Morgan Wallen", "Just Good Music", "Last Thing You Need", "Last Night", "Morgan Wallen Radio", "I'm The Problem"])
check("the home page", names(HOME), ["Liked Songs", "2016 Rap Hits", "One Direction", "Discover Weekly"])
check("the one that's playing", [row.name for row in spotify.rows(page(*HOME)) if row.on], ["One Direction"])
check("songs say who they're by", [(row.kind, row.by) for row in spotify.rows(page(*AN_ARTIST))][3:], [("song", ["Morgan Wallen"]), ("playlist", ["Spotify"]), ("album", ["Morgan Wallen"])])
chosen = lambda words, found: spotify.pick(spotify.rows(page(*found)), words)[0].name
for words, found, wanted in (
    ("Morgan Wallen", AN_ARTIST, "Morgan Wallen"), ("Last Night by Morgan Wallen", AN_ARTIST, "Last Night"), ("the album I'm The Problem", AN_ARTIST, "I'm The Problem"), ("Morgan Wallen radio", AN_ARTIST, "Morgan Wallen Radio"), ("artist Morgan Wallen", AN_ARTIST, "Morgan Wallen"),
    ("Stand by Me", BY, "Stand by Me"), ("Stand by Me by Ben E. King", BY, "Stand by Me"), ("Lean on Me by Bill Withers", BY, "Lean On Me"), ("Morgan Wallen songs", AN_ARTIST, "Morgan Wallen"),
    ("Last Night by Morgan Wallen", A_SONG, "Last Night"), ("Last Night Morgan Wallen", A_SONG, "Last Night"), ("4 Raws by EsDeeKid", LIKES, "4 Raws"), ("Morgan Wallin", AN_ARTIST, "Morgan Wallen"),
):
    check(f"the best match for {words}", chosen(words, found), wanted)
check("sure about a name", spotify.pick(spotify.rows(page(*AN_ARTIST)), "Morgan Wallen")[1] >= 0.8)
check("not sure about something else", spotify.pick(spotify.rows(page(*AN_ARTIST)), "Zach Bryan")[1] < 0.8)
now = spotify.bar(page(*AN_ARTIST))
check("what's playing", (now["song"], now["by"], now["on"]), ("I Ain't Worried", "OneRepublic", False))
now = spotify.bar(page(*TOP, *LIBRARY, *along_the_bottom("GASS (feat. Travis Scott)", ("Nemzzz", "Travis Scott"), on=True), *CHIPS))
check("two artists", (now["song"], now["by"], now["on"]), ("GASS (feat. Travis Scott)", "Nemzzz, Travis Scott", True))
check("no bar, no answer", spotify.bar(page(*TOP)), {})

# ---------------------------------------------------------------- pressing things

SAID, PRESSED, OPENED, SHOWN = [], [], [], {}
hud.tell = lambda text, seconds=4: SAID.append(text) or True
spotify.time = types.SimpleNamespace(time=time.time, sleep=lambda seconds: None)
buttons.ask = lambda element, *wanted: [SHOWN.get("typed", "")] * len(wanted)
CLOCK = [0.0]


def tick():
    CLOCK[0] += 0.05
    return CLOCK[0]


spotify.time.time = tick


def push(thing):
    PRESSED.append(thing.name)
    SHOWN["pressed on"] = SHOWN["page"]
    after = SHOWN.get("after", {}).get(thing.name)
    if after:
        SHOWN["page"] = after(SHOWN["page"]) if callable(after) else after
    return True


def go(link, show=False):
    OPENED.append((link, show))
    if link in SHOWN.get("links", {}):
        SHOWN["next" if SHOWN.get("slow") else "page"] = SHOWN["links"][link]
        SHOWN["typed"] = spotify.unquote(link.partition("search:")[2])
    return True


def look(enough=None, seconds=3.0):
    if SHOWN.get("next"):  # a page that takes a few looks to change
        SHOWN["slow"] -= 1
        if SHOWN["slow"] <= 0:
            SHOWN["page"] = SHOWN.pop("next")
    found = []
    for thing in page(*SHOWN.get("page", ())):
        found.append(thing)
        if enough and enough(found):
            break
    return found


buttons.allowed = lambda: SHOWN.get("allowed", True)
spotify.push, spotify.go, spotify.look, spotify.is_open, spotify.on_its_own = push, go, look, lambda seconds=0: SHOWN.get("open", True), lambda job: job() or True
spotify.get_ready = lambda show=False: SHOWN.update(open=True) or True
mac.bring_up = lambda name, seen=True: OPENED.append((name, True)) or True
KEYS = []
mac.media_key = lambda name: KEYS.append(name) or True


def carry_out(what, **shown):
    for kept in (SAID, PRESSED, OPENED, KEYS):
        kept.clear()
    SHOWN.clear()
    SHOWN.update(shown)
    return spotify.do(what)


started = (*TOP, *LIBRARY, *along_the_bottom("4 Raws", ("EsDeeKid",), on=True), *LIKES[len(TOP) + len(LIBRARY) + 14 :])
check("liked songs", (carry_out(("liked", "", False), page=HOME, links={"spotify:collection:tracks": LIKES}, after={"Play Liked Songs": started}), PRESSED[:], OPENED[:], SAID[-1:]), (True, ["Play Liked Songs"], [("spotify:collection:tracks", False)], ["Playing 4 Raws by EsDeeKid"]))
carry_out(("liked", "shuffle", False), page=HOME, links={"spotify:collection:tracks": LIKES}, after={"Play Liked Songs": started})
check("liked songs, shuffled", PRESSED, ["Enable Shuffle for Liked Songs", "Play Liked Songs"])
carry_out(("liked", "", False), page=HOME, links={"spotify:collection:tracks": tuple(line.replace("button Play Liked Songs", "button Pause Liked Songs").replace("button Play", "button Pause") if line == "button Play" or "Play Liked" in line else line for line in LIKES)})
check("already playing them", PRESSED, [])
GYM_PAGE = (*TOP, *LIBRARY, *along_the_bottom(), "text Playlist", "link Sam", "button Play Gym Music", "button Enable Shuffle for Gym Music", "button Play Some Song by Some Band")
playing = lambda song, by: (*TOP, *LIBRARY, *along_the_bottom(song, (by,), on=True), *AN_ARTIST[len(TOP) + len(LIBRARY) + 14 :])
found = {"spotify:search:Morgan%20Wallen": AN_ARTIST, "spotify:search:Last%20Night%20by%20Morgan%20Wallen": A_SONG, "spotify:search:Zxqv": AN_ARTIST}
check("an artist", (carry_out(("play", "Morgan Wallen", False), page=HOME, links=found, after={"Play": playing("Cover Me Up", "Morgan Wallen")}), PRESSED[:], SAID[-1:]), (True, ["Play"], ["Playing Cover Me Up by Morgan Wallen"]))
check("a song", (carry_out(("play", "Last Night by Morgan Wallen", True), page=HOME, links=found, after={"Play": playing("Last Night", "Morgan Wallen")}), PRESSED[:], OPENED[0], SAID[-1:]), (True, ["Play"], ("Spotify", True), ["Playing Last Night by Morgan Wallen"]))
carry_out(("play", "Last Night by Morgan Wallen", False), page=LIKES, slow=5, links=found)
check("the page you were on stays up while it searches: nothing is pressed there", (PRESSED[:1], SHOWN["pressed on"] == A_SONG), (["Play"], True))
carry_out(("play", "Zxqv", False), page=A_SONG, slow=5, links=found)
check("nor on the last search's results", (PRESSED[:1], SHOWN["pressed on"] == AN_ARTIST), (["Play"], True))
carry_out(("liked", "", False), page=GYM_PAGE, slow=4, links={"spotify:collection:tracks": LIKES})
check("nor on another playlist", (PRESSED[:1], SHOWN["pressed on"] == LIKES), (["Play Liked Songs"], True))
check("something it doesn't know takes Spotify's own best match", (carry_out(("play", "Zxqv", False), page=HOME, links=found, after={"Play": playing("Cover Me Up", "Morgan Wallen")}), PRESSED[:]), (True, ["Play"]))
check("nothing comes up", (carry_out(("play", "Drake", False), page=()), PRESSED[:], SAID[-1:]), (True, [], ["Here's Drake in Spotify. Press play on the one you want."]))
GYM = (*TOP, *LIBRARY, *along_the_bottom(), "text Playlist", "link Sam", "button Play Gym Music", "button Enable Shuffle for Gym Music", "button Play Some Song by Some Band")
check("your own playlist", (carry_out(("mine", "gym", False), page=HOME, after={"Gym Music Playlist \u2022 Sam": GYM, "Play Gym Music": playing("Some Song", "Some Band")}), PRESSED[:], OPENED[:], SAID[-1:]), (True, ["Gym Music Playlist \u2022 Sam", "Play Gym Music"], [], ["Playing Some Song by Some Band"]))
check("which playlist?", (carry_out(("mine", "", False), page=HOME), PRESSED[:], SAID[-1][:38]), (True, [], "You have Sunrise, DJ, Gym Music and Yo"))
carry_out(("mine", "road trip", False), page=HOME, links={"spotify:search:road%20trip": AN_ARTIST})
check("only its page", (carry_out(("list", "gym", True), page=HOME), PRESSED[:], SAID[-1]), (True, ["Gym Music Playlist \u2022 Sam"], "Gym Music in Spotify"))
carry_out(("mine", "road trip", False), page=HOME, links={"spotify:search:road%20trip": AN_ARTIST})
check("one you don't have is searched for", OPENED[0][0], "spotify:search:road%20trip")
NEXT_UP = (*TOP, *LIBRARY, *along_the_bottom("Next One", ("Somebody",), on=True))
for what, on, wanted, words in (
    (("next", "", False), True, ["Next"], "Playing Next One by Somebody"), (("previous", "", False), True, ["Previous"], "Playing Next One by Somebody"), (("over", "", False), True, ["Previous"], "Playing Next One by Somebody"),
    (("pause", "", False), True, ["Pause"], "Paused"), (("pause", "", False), False, [], "It's already paused."), (("resume", "", False), False, ["Play"], "Playing I Ain't Worried"), (("resume", "", False), True, [], "I Ain't Worried is already playing."),
    (("like", "", False), True, ["Add to Liked Songs"], "Added I Ain't Worried to your liked songs."),
):
    done = carry_out(what, page=(*TOP, *LIBRARY, *along_the_bottom(on=on)), after={"Next": NEXT_UP, "Previous": NEXT_UP})
    check(f"{what[0]}, {'playing' if on else 'paused'}", (done, PRESSED[:], SAID[-1:]), (True, wanted, [words]))
carry_out(("next", "3", False), page=(*TOP, *LIBRARY, *along_the_bottom(on=True)))
check("skip three songs", PRESSED, ["Next"] * 3)
same = (*TOP, *LIBRARY, *along_the_bottom(on=True))
carry_out(("previous", "", False), page=same)
check("the first press only starts the song over", PRESSED, ["Previous", "Previous"])
carry_out(("over", "", False), page=same)
check("starting over is one press", PRESSED, ["Previous"])
carry_out(("like", "", False), page=(*TOP, *along_the_bottom(like="Add to playlist")))
check("already liked", (PRESSED[:], SAID[-1]), ([], "I Ain't Worried is already in your liked songs."))
mixed = lambda name: (*TOP, *LIBRARY, *along_the_bottom(on=True, shuffle=name))
carry_out(("shuffle", "on", False), page=mixed("Enable Shuffle for Drake"), after={"Enable Shuffle for Drake": mixed("Enable Smart Shuffle for Drake")})
check("shuffle on", (PRESSED[:], SAID[-1]), (["Enable Shuffle for Drake"], "Shuffle's on."))
carry_out(("shuffle", "off", False), page=mixed("Enable Smart Shuffle for Drake"), after={"Enable Smart Shuffle for Drake": mixed("Disable Shuffle for Drake"), "Disable Shuffle for Drake": mixed("Enable Shuffle for Drake")})
check("shuffle off takes two presses", (PRESSED[:], SAID[-1]), (["Enable Smart Shuffle for Drake", "Disable Shuffle for Drake"], "Shuffle's off."))
again = lambda name: (*TOP, *LIBRARY, *along_the_bottom(on=True, repeat=name))
carry_out(("repeat", "on", False), page=again("Enable repeat"), after={"Enable repeat": again("Enable repeat one"), "Enable repeat one": again("Disable repeat")})
check("repeat this song", (PRESSED[:], SAID[-1]), (["Enable repeat", "Enable repeat one"], "This song will keep playing."))
carry_out(("nth", "2", False), page=AN_ARTIST)
check("play the second one", PRESSED, ["Play Just Good Music"])
# your liked songs with the first one on: its button only says "Pause", and its name comes after
SONGS = ("button Change visible columns", "text 1", "button Pause", "text Music All Over E", "link Finn Askew", "link Music All Over", "button Add to playlist", "text 2:33", "menu More options for Music All Over by Finn Askew",
         "text 2", "button Play 4 Raws by EsDeeKid", "text 4 Raws E", "link EsDeeKid", "link Rebel", "button Add to playlist", "text 2:27", "menu More options for 4 Raws by EsDeeKid", "text 3", "button Play GASS by Nemzzz, Travis Scott", "text GASS E", "link Nemzzz", "link Travis Scott", "menu More options for GASS")
THE_LIKES = (*TOP, *LIBRARY, *along_the_bottom("Music All Over", ("Finn Askew",), on=True), "text Playlist", "link Sam", "button Pause Liked Songs", "button Enable Shuffle for Liked Songs", "button Download", *SONGS)
check("a playlist's songs", [(row.name, row.on) for row in spotify.listed(page(*THE_LIKES))], [("Music All Over", True), ("4 Raws", False), ("GASS", False)])
there = {"spotify:collection:tracks": THE_LIKES}
check("from the first song, when it's on: back to its start", (carry_out(("from", (1, "liked"), False), page=HOME, links=there), PRESSED[:], OPENED[:]), (True, ["Previous"], [("spotify:collection:tracks", False)]))
check("from the third", (carry_out(("from", (3, "liked"), False), page=HOME, links=there), PRESSED[:]), (True, ["Play GASS by Nemzzz, Travis Scott"]))
check("one that isn't showing", (carry_out(("from", (40, "liked"), False), page=HOME, links=there), PRESSED[:], SAID[-1]), (True, [], "I don't see song number 40 in your liked songs."))
check("the one that's playing, from the top", (carry_out(("from", (2, ""), False), page=HOME, links=there), PRESSED[:], OPENED[:]), (True, ["Play 4 Raws by EsDeeKid"], [("spotify:collection:tracks", False)]))
IN_THE_GYM = (*TOP, *LIBRARY, *along_the_bottom(shuffle="Enable Shuffle for Gym Music"), "text Playlist", "link Sam", "button Play Gym Music", "button Enable Shuffle for Gym Music", "button Play Some Song by Some Band", "text Some Song", "link Some Band", "button Play Another by Someone", "link Someone")
check("your gym playlist, from its second song", (carry_out(("from", (2, "gym"), False), page=HOME, after={"Gym Music Playlist \u2022 Sam": IN_THE_GYM}), PRESSED[:]), (True, ["Gym Music Playlist \u2022 Sam", "Play Another by Someone"]))
check("play the second song, from the playlist that's on", (carry_out(("nth", "2", False), page=IN_THE_GYM), PRESSED[:]), (True, ["Play Another by Someone"]))
check("an artist is on: start over with them", (carry_out(("from", (1, ""), False), page=(*TOP, *LIBRARY, *along_the_bottom(shuffle="Enable Shuffle for Morgan Wallen")), links=found), OPENED[0], PRESSED[:]), (True, ("spotify:search:Morgan%20Wallen", False), ["Play"]))
check("nothing on yet", (carry_out(("from", (1, ""), False), page=(*TOP, *LIBRARY)), PRESSED[:], "Which playlist?" in SAID[-1]), (True, [], True))
spotify.page(SEARCH + "Morgan%20Wallen")
SHOWN.update(page=HOME, typed="something else"), PRESSED.clear()
check("right after a search, it waits for the results", (spotify.nth("2", False), PRESSED), (False, []))
SHOWN.update(page=AN_ARTIST, typed="Morgan Wallen")
check("and then plays the second one", (spotify.nth("2", False), PRESSED), (True, ["Play Just Good Music"]))
spotify.LOOKED.clear()
check("not allowed to press things yet", (carry_out(("liked", "", False), allowed=False, page=LIKES), PRESSED[:], OPENED[:], "turn Terminal on" in SAID[-1]), (True, [], [("spotify:collection:tracks", True)], True))
check("closed, and you want the next song", (carry_out(("next", "", False), open=False), PRESSED[:], SAID[-1:]), (True, [], ["Spotify isn't open."]))
check("closed, and you want music", (carry_out(("liked", "", False), open=False, page=HOME, links={"spotify:collection:tracks": LIKES}, after={"Play Liked Songs": started}), PRESSED[:], SAID[0]), (True, ["Play Liked Songs"], "Opening Spotify. Your liked songs start in a moment."))
check("no window: the keys on your keyboard", (carry_out(("next", "", False), page=()), KEYS[:]), (True, ["next"]))

# its web pages open in the app
commands.installed_apps = lambda: dict(APPS)
check("a page of theirs", [spotify.takes(address) for address in (LIKED, SEARCH + "Drake", SEARCH + "Drake#web", "https://open.spotify.com", "https://www.cnbc.com/", "")], [True, True, False, False, False, False])
for address, link in ((LIKED, "spotify:collection:tracks"), (SEARCH + "country%20music", "spotify:search:country%20music"), ("https://open.spotify.com/playlist/37i9dQZF1DX", "spotify:playlist:37i9dQZF1DX")):
    OPENED.clear(), SHOWN.clear()
    spotify.page(address)
    check(address, OPENED, [(link, True)])
commands.installed_apps = lambda: dict(WITHOUT)
check("no app, so the website", spotify.takes(LIKED), False)

print(f"{checked - wrong} of {checked} right")
sys.exit(bool(wrong))
