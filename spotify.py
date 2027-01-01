"""Spotify's own app, for people who have it. You're signed in there already, so music plays there instead of on the website.

    "Play my liked songs", "play Drake on Spotify", "play my gym playlist on Spotify", "on Spotify, skip this song"
    "Shuffle my liked songs", "like this song", "put this on repeat", "search Spotify for country music"

It presses Spotify's own buttons, the way VoiceOver does, so you can stay in the app you're in.
parse(text) -> ("spotify", (what to do, the words, True to bring Spotify up)), or None. do(what) does it on the Mac.
"""
import itertools
import re
import threading
import time
from collections import namedtuple
from urllib.parse import quote, unquote, urlparse

import controls
import scripts

SITE = "https://open.spotify.com"
LIKED_PAGE = SITE + "/collection/tracks"
WEB = re.compile(r"\b(?:in|on|with|using|through) (?:the |my |a )?(?:safari|chrome|browser|web ?site|web ?player|new tab|tab|internet|web)\b", re.I)
SO = r"(?:(?:ok|okay|now|then|and|so|hey|yo|alright|all right|um+|uh+|(?:can|could|will|would) you|please|just|go ahead and|i (?:want|need) you to|i want to|let's)[\s,]+)*"
APP = r"(?:the |my )?spotify(?:'s)?(?: app)?"
FIRST = re.compile(rf"{SO}(?:(?:on|in|with|using|through|from|via|inside) {APP}|(?P<up>(?:open|go to|launch|start|use|pull up|bring up|switch to|get on|go on|hop on)(?: up)? {APP}))[\s,]+(?:(?:and|then|to|can you|please|i|just)[\s,]+)*(?P<x>\S.*)", re.I)
LAST = re.compile(rf"{SO}(?P<x>\S.*?)[\s,]+(?:on|in|using|through|from|via|with|off) {APP}(?P<r>(?:[\s,]+(?:on shuffle|shuffled|please|for me|real quick|right now|now))*)", re.I)
MINE = rf"{SO}(?:i )?"  # "I play my like to songs"
SONGS = r"(?:songs?|tracks?|music|playlists?|lists?|tunes?)"
LIKES = rf"(?:my |the |all (?:of )?my |some of my )?(?:spotify )?(?:(?:liked?|like to|like the|like two|light|likes|saved|hearted) (?:{SONGS}|sounds?|sons?|sung)|likes|(?:favou?rited?|favou?rites) (?:songs?|tracks?))"
MY_LIKES = re.compile(
    rf"{MINE}(?P<v>play(?:ing)?|put on|shuffle|open(?: up)?|start(?: playing)?|throw on|pull up|go to|turn on|listen to|queue up|show(?: me)?|see|blast|bump)(?: me)? {LIKES}(?P<r>[\s,]+(?:on shuffle|shuffled|in shuffle|on random))?", re.I)  # "liked songs" is often heard as "like to songs"
SONG = r"(?:songs?|tracks?|ones?|on|sung|sum|son|sound|tune|some|episode|thing)"  # "skip this song" is often heard as "skip this on"
NEXT = re.compile(rf"(?:skip|next)(?: (?:it|this|that|the|to the next|to|over|ahead|forward))*(?: {SONG})?(?:,? or .+)?|(?:go to |go |play |skip to )?(?:the )?next(?: {SONG})?|(?:change|switch) (?:the|this) (?:song|track|music)|(?:play )?(?:something|a) (?:else|different(?: song)?)", re.I)
BACK = re.compile(rf"(?:go |skip |play )?(?:back|the (?:last|previous)|previous|last)(?: (?:a|one|to the (?:last|previous|one before)))*(?: {SONG})?(?: again)?|rewind|(?:play|go to) (?:the )?(?:one|song) before(?: this| that)?", re.I)
OVER = re.compile(rf"(?:play|start|restart) (?:this|that|it|the)(?: {SONG})?(?: (?:again|over|from the (?:start|beginning|top)))+|restart(?: (?:this|that|it|the))?(?: {SONG})?", re.I)
A_FEW = re.compile(r"(?:(?P<v>skip|go forward|jump ahead|go ahead|next)|(?P<b>go back|back up|jump back))(?: (?:ahead|forward|over|up))? (?:the next )?(?P<n>a couple(?: of)?|a few|two|three|four|five|six|[2-9]|10) (?:more )?(?:songs?|tracks?)", re.I)
PAUSE = re.compile(r"(?:pause|stop|hold|shut off|turn off)(?: (?:it|this|that|playing|the|my))*(?: (?:music|song|track|podcast|playback))?", re.I)
RESUME = re.compile(r"(?:play|resume|unpause|continue|keep going|keep playing|start|press play|hit play)(?: (?:it|playing|again|the|my|some|a|any))*(?: (?:music|songs?|tunes?|something|anything|track|podcast|playback))?(?: again)?|(?:put|turn|throw) (?:on )?(?:some |the |my )?(?:music|tunes|something|songs)(?: on)?|(?:put|turn) (?:it|the music) (?:back )?on", re.I)
SHUFFLE = re.compile(r"(?:(?P<no>(?:turn|switch) off|stop|disable|un|no|don't|turn (?:the )?(?=shuffle off))|turn on|switch on|enable|start|put on|put (?:it|this) on)? ?(?:the )?shuffl(?:e|ing)(?: (?:mode|it|this|that|these|them|songs?|playlist|the songs|the music|everything|play))*(?: (?:on|(?P<off>off)))?", re.I)
ON_REPEAT = re.compile(rf"(?:play|put|keep|leave)(?: playing)? (?:this|that|it)(?: {SONG})? on (?:a )?(?:repeat|loop)|(?:play|keep playing) (?:this|that|it)(?: {SONG})? (?:over and over|on and on)(?: again)?", re.I)
WHOSE = re.compile(r"who(?:'s|s| is| sings?| sang| made| makes)(?: (?:this|that|it))(?: song)?(?: (?:by|from))?|who(?:'s|s| is) (?:singing|the (?:artist|singer))(?: (?:this|that|on this|of this))?(?: song)?", re.I)
THEIR_MIXES = r"(?:daylist|discover weekly|release radar|daily mix(?: \w+)?|on repeat|repeat rewind|top songs(?: (?:of )?\d{4})?|blend(?: with .+)?|dj)"  # what Spotify makes for you
REPEAT = re.compile(rf"(?:(?P<no>(?:turn|switch) off|stop|disable|no|don't)|turn on|enable|put(?: (?:this|it|that)(?: {SONG})?)? on)? ?(?:repeat|loop)(?:ing)?(?: (?:mode|it|this|that|the|one|same))*(?: {SONG})?(?: (?:on|(?P<off>off)))?", re.I)
LIKE_IT = re.compile(rf"(?:like|love|heart|save|favou?rite) (?:this|that|the|it)(?: {SONG})?(?: (?:to|in) (?:my )?(?:library|likes|liked songs|spotify))?|(?:add|save|put) (?:this|that|it|the)(?: {SONG})? (?:to|in|on|into) (?:my )?(?:likes?|liked?(?: to)? songs?|favou?rites|library|liked)", re.I)
THE_SITE = re.compile(rf"{SO}(?:go to|open(?: up)?|pull up|bring up|show me|take me to) (?:the )?spotify(?:'s)?(?: dot com|\.com)?(?: (?:web ?site|web ?player|web ?page|site|page))", re.I)
ITSELF = re.compile(rf"{SO}(?P<v>pause|stop|resume|reason|presume|unpause|play|shuffle|skip|continue|stop playing|start playing|keep playing) (?:the |my )?spotify(?: (?:app|music|song))?(?: (?:again|please|now))?", re.I)
YOUR_LISTS = re.compile(rf"{SO}(?:go to|open(?: up)?|pull up|bring up|show me|take me to|see) (?:all (?:of )?)?(?:my |the )?(?:spotify(?:'s)? (?:playlists?|library|home ?page)|(?:playlists?|library) (?:on|in) {APP})", re.I)
ANY_MUSIC = re.compile(r"(?:i (?:want|wanna|need)(?: to (?:hear|listen to|play))?|let's (?:hear|listen to|play)|let me hear|(?:play|put on|throw on|turn on|start|start playing|resume)(?: me)?) (?:some |my |the )?(?:music|tunes)(?: (?:on|please|for me|again))?|(?:put|turn) (?:some |my |the )?(?:music|tunes) (?:back )?on", re.I)
A_COMPANY = re.compile(r"\b(?:news|charts?|graphs?|earnings|options|stock|shares?|price|financials?|filings?|jobs?|careers?|reviews?|ticker|articles?|headlines?|market cap|revenue|analysts?|ceo)\b", re.I)  # "show me the news on Spotify"
NOT_A_NAME = re.compile(r"(?:it|this|that|these|those|them|him|her|along|around|with|dead|fair|safe|nice|dumb|catch|the (?:first|next|last|previous|second|third|other|same)|what|whatever|back)\b", re.I)  # "play it out loud", "play that one"
LISTEN = r"(?:play|put on|throw on|queue(?: up)?|listen to|start(?: playing)?|stream|blast|bump|hear|turn on|shuffle)(?: me)?"
PLAY = re.compile(rf"(?:i (?:want|wanna|need) (?:to )?(?:hear )?|let me hear |let's (?:hear|listen to|play) )?(?P<v>{LISTEN}) (?P<q>\S.*)", re.I)
LOOK = re.compile(r"(?:(?:can you |please )*(?:search(?: up)?(?: for)?|look(?: up| for)|find(?: me)?|show me|pull up|bring up|go to|open(?: up)?|type(?: in)?)) (?P<q>\S.*)", re.I)
THIS = re.compile(r"(?:it|this|that|these|those|them|him|her)(?: (?:song|track|one|artist|album|playlist|thing))?s?", re.I)
PLACES = {"first": 1, "top": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
A_PLACE = r"(?:first|top|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\d{1,2}(?:st|nd|rd|th))"
A_NUMBER = r"(?:\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)"
NTH = re.compile(rf"(?:the )?(?P<n>{A_PLACE})(?: (?:one|song|track|result|playlist|album))?(?: (?:on the list|there|down))?|(?:the )?(?:song |track )?number (?P<d>{A_NUMBER})|(?:song|track) (?P<d2>{A_NUMBER})", re.I)
THE_TOP = rf"(?:the )?(?:(?:very )?(?:top|start|beginning)|(?P<n>{A_PLACE}) (?:song|track|one)|(?:song|track)(?: number)? (?P<d>{A_NUMBER}))"
FROM_SONG = re.compile(rf"(?:start|play|begin|restart|go|go back|jump|take it|run it)(?: (?:it|over|again|playing|back|everything|the (?:songs|music)))*(?: (?:from|with|at|to))?(?: (?:back|over))? {THE_TOP}(?: (?:in|on|of|from|off) (?P<l>\S.*?))?(?: again)?", re.I)  # "start from the first song in my liked songs"
LIST_FROM = re.compile(rf"(?P<v>start|play|put on|begin|restart|run|shuffle)(?: (?:over|playing))? (?P<l>\S.*?)(?: (?P<o>over)(?: again)?)?(?: (?P<f>from|at|with) {THE_TOP})?(?: again)?", re.I)  # "start my gym playlist from the beginning"
THIS_LIST = re.compile(r"(?:it|(?:the|this|that|my)(?: (?:whole|entire))? (?:playlist|list|album|mix|queue|songs|music))", re.I)
KIND = r"(?P<k>songs?|tracks?|albums?|record|ep|playlists?|podcasts?|show|episodes?|artist|band|singer|rapper|audiobooks?)"
KINDS = {"song": "song", "track": "song", "album": "album", "record": "album", "ep": "album", "playlist": "playlist", "podcast": "podcast", "show": "podcast", "episode": "episode", "artist": "artist", "band": "artist", "singer": "artist", "rapper": "artist", "audiobook": "audiobook"}


MORE_LIKE_IT = re.compile(r"(?:(?:play|put on|give me|find(?: me)?|show me|i want|throw on|queue up)(?: me)? )?(?:(?:some(?:thing)?|stuff|songs?|music|more(?: songs| music| stuff)?|a song|other songs?|another (?:song|one))(?: (?:that's|that is|that sounds?|sounding))? )+(?:just |kind of |more )?(?:like|similar(?: to)?)(?: (?:this|that|it|this (?:song|one|artist)|that (?:song|one)))?|(?:start |play |go to )?(?:the |a )?(?:song|artist) radio|play (?:this|the) (?:song|artist)'s radio", re.I)
ITS_ALBUM = re.compile(r"(?:play|put on|start|listen to)(?: me)? (?:the rest of )?(?:this|the|that|its)(?: (?:whole|entire|full))? (?:album|record|ep)(?: (?:this|it|the song)(?: is|'s)? (?:on|from))?(?: from the (?:top|beginning|start))?", re.I)
THEIR_SONGS = re.compile(r"(?:play|put on|throw on|hear|give me|let me hear)(?: me)? (?:(?:their|his|her|this (?:guy|artist|band|singer)'s|this (?:guy|artist|band|singer)s) (?:(?:top|best|biggest|most popular|greatest|other|hit|famous) )*(?:songs?|hits|tracks|music|stuff)|(?:more|other|another|some more)(?: (?:songs?|music|stuff|tracks|one))?(?: (?:by|from|of))+ (?:them|him|her|this (?:guy|artist|band|singer)|the same (?:guy|artist|band|singer)))", re.I)
ITS_VERSION = re.compile(r"(?:play|put on|throw on|find|hear|switch to|is there)(?: me)? (?:the|an?) (?P<v>(?:acoustic|remix(?:ed)?|instrumental|karaoke|slowed(?: down)?|sped[- ]up)(?= |$)|(?:live|clean|explicit|extended|original|radio|studio|piano)(?= (?:version|one|edit|mix|recording|take|remix)))(?: (?:version|one|edit|mix|recording|take|remix))?(?: (?:of|to) (?:this|it|the song|this song))?", re.I)
ON_WHICH_ALBUM = re.compile(r"(?:what|which) (?:album|record|ep) (?:is|was|does) (?:this|that|it)(?: (?:song|track|one))?(?: (?:from|on|off|off of|come (?:from|off)))+", re.I)
ITS_PAGE = re.compile(r"(?:go to|open|show me|take me to|pull up|see|let me see|what's)(?: me)? (?:the|this|that|its|his|her|their) (?:(?:song|track)'s )?(?:album|record|ep|artist|singer|band|artist's (?:page|profile))(?: (?:it's on|this is on|page|for this|of this|this is from|it's from))*", re.I)


NOT_A_SONG = r"(?!(?:it|this|that|them|these|those|something|anything|some|any|a|an|the (?:next|first|second|third|last|other|previous)|my|number|one|next|more|up)\b)"
TO_THE_QUEUE = re.compile(
    rf"(?:queue(?: up)?|line up) {NOT_A_SONG}(?P<a>\S.*?)(?: (?:after|next|behind)(?: (?:that|this|it|this (?:one|song)|that (?:one|song)))?)?|(?:add|put|throw|stick|drop|toss) {NOT_A_SONG}(?P<b>\S.*?) (?:to|in|into|on|onto) (?:my |the )?(?:spotify )?queue"
    rf"|(?:play|put on|throw on) {NOT_A_SONG}(?P<c>\S.*?) (?:next|(?:after|when) this(?: (?:one|song|track))?(?: (?:ends|is over|is done|finishes))?)"
    rf"|(?:next up|(?:after|when) this(?: (?:one|song|track))?(?: (?:ends|is over|is done|finishes))?)[\s,]+(?:play|put on|throw on) {NOT_A_SONG}(?P<d>\S.*)", re.I)
NEXT_UP = re.compile(r"(?:what(?:'s| is)?|which|tell me what(?:'s| is)?|show me what(?:'s| is)?) (?:(?:the )?(?P<s>song|track|music) )?(?:is |comes |plays )?(?:(?P<p>playing|coming) )?(?:the )?(?:up )?next(?: (?P<s2>song|track))?(?: (?:in|on) (?:the|my) queue)?(?: on spotify)?", re.I)
WORDS_TO_IT = re.compile(r"(?:(?P<off>turn off|hide|close|get rid of|exit|no)|(?:(?:show|give|get)(?: me)?|see|pull up|bring up|open(?: up)?|turn on|put up|view|display|let me see))?(?:^| )?(?:the |its )?lyrics(?: (?:to|for|of) (?:this|the|that)(?: (?:song|track|one))?)?(?: (?:up|on))?", re.I)
ABOUT_IT = (
    ("long", r"how long is (?:this|the|that) (?:song|track|tune)|what(?:'s| is) the (?:length|runtime) of this (?:song|track)"), ("left", r"how (?:much|long)(?: (?:of|is) (?:this|the) (?:song|track))?(?: is| do we have)? left(?: (?:in|on|of) (?:this|the) (?:song|track))?|how much time(?: is|'s) left (?:in|on) (?:this|the) (?:song|track)"),
    ("came out", r"(?:when|what year|how long ago) (?:did|was|is) (?:this|the|that) (?:song|track|album)(?: (?:come out|released?|made|from|recorded|drop|put out))+|how old is (?:this|that) (?:song|track|album)"), ("wrote", r"who (?:wrote|writes|produced|made the beat for|made the beat on|is the writer of) (?:this|that) (?:song|track|beat|tune)|who (?:this|that) (?:song|track) (?:was|is) (?:written|produced) by"),
)


def have():
    """True when Spotify's app is on this Mac."""
    import commands

    return "spotify" in commands.installed_apps()


def in_front():
    return bool(re.search("spotify", controls.FRONT.get("app") or "", re.I))


def lately(minutes=10):
    """True when the last thing you asked for was music on Spotify, and you aren't in Claude or watching a video now."""
    import commands

    if controls.CLAUDE_APP.search(controls.FRONT.get("app") or "") or controls.VIDEO_PAGE.search(controls.FRONT.get("page") or ""):
        return False
    for when, (kind, value) in reversed(commands.DID):
        if time.time() - when > minutes * 60:
            return False
        if kind not in ("playing", "volume", "answer", "reminder", "timer", "timers", "note", "brightness", "brightness to", "list"):  # "turn it up" in between changes nothing
            return kind == "spotify" or kind == "url" and takes(value)
    return False


IN_A_MOOD = re.compile(
    r"something (?:(?:a (?:little|bit|little bit|lot)|way|much|even|really) )*(?:more )?(?P<m>chill|mellow|upbeat|relaxing|relaxed|energetic|hype|calm|calming|happy|sad|quiet|soft|slow|slower|acoustic|modern|old[- ]school|lively|soothing|peaceful|fun|country|rock|jazzy|classic|low[- ]key|laid[- ]back|romantic)"
    r"(?: (?:than (?:this|that)|please|instead|now))*", re.I)


def in_that_mood(words):
    """"Something a little more upbeat" is upbeat music."""
    mood = IN_A_MOOD.fullmatch(words)
    return words if not mood else {"sad": "sad songs", "slow": "slow songs", "slower": "slow songs", "jazzy": "jazz", "country": "country", "rock": "rock", "relaxed": "relaxing music"}.get(mood["m"].lower(), f"{mood['m'].lower()} music")


AND_THEN_BACK = re.compile(r"(?:,| and| then|, and|, then| and then)+ (?:(?:come|go|switch|jump|flip|get|bring me|take me) back (?:to|here)\b|(?:open|close|pull up|text|e-?mail|call|remind me|set a|show me|bring up) \S+|(?:turn|make|put|set) (?:it|the|my) \S+).*", re.I)


def parse(text):
    """What to do in Spotify for that, or None. A name with another thing to do in it isn't a name: "my liked songs, then come back to Safari"."""
    shuffled = re.fullmatch(r"(?:(?:can you|could you|please|now)[\s,]+)*(?:(?:play|put on|start|throw on|blast) (?P<x>(?!this\b|the (?:album|playlist)\b)\S.*?) (?:on shuffle|shuffled|in shuffle(?: mode)?)|shuffle (?:some )?(?P<y>my .+? playlist|(?!(?:my|this|it|the|these|them|mode|on|off|play)\b)\S.*))", text.strip(" ,.?!"), re.I)
    found = all_of(f"play {shuffled['x'] or shuffled['y']}") if shuffled else None
    if found and found[0] == "spotify" and found[1][0] in ("mine", "play"):  # "play my golf playlist on shuffle", "play Drake on shuffle"
        return "steps", [found, ("spotify", ("shuffle", "on", found[1][2]))]
    action = all_of(text)
    return None if action and action[0] == "spotify" and any(isinstance(part, str) and (AND_THEN_BACK.search(part) or re.search(r"\band then\b", part, re.I)) for part in action[1]) else action


def all_of(text):
    """What you want from Spotify. Without its app, only the ways of saying "liked songs" the rest of Shannon doesn't know."""
    said = re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!")
    if len(said.split()) > 24:
        return None
    if THE_SITE.fullmatch(said):
        return "url", SITE
    web = WEB.search(said)
    said = re.sub(r"\s+", " ", WEB.sub("", said)).strip(" ,") if web else said
    first, last = FIRST.fullmatch(said), LAST.fullmatch(said)
    itself = ITSELF.fullmatch(said)
    if itself and have() and not web:  # "pause Spotify"
        return "spotify", ("pause" if re.match("pause|stop", itself["v"], re.I) else "next" if re.match("skip", itself["v"], re.I) else "shuffle" if re.match("shuffle", itself["v"], re.I) else "resume", "on" if re.match("shuffle", itself["v"], re.I) else "", False)
    if have() and YOUR_LISTS.fullmatch(said):
        return "app", "Spotify"
    named = bool(first or last) and not web
    show = bool(first and first["up"])
    what = (first["x"] if first else last["x"] if last else re.sub(rf"^{SO}", "", said, flags=re.I)).strip(" ,.")
    if last and not first and re.search("shuffl", last["r"] or "", re.I):
        what += " on shuffle"
    if first and re.search(rf"[\s,]+(?:on|in) {APP}$", what, re.I):  # "on Spotify, play my likes on Spotify"
        what = re.sub(rf"[\s,]+(?:on|in) {APP}$", "", what, flags=re.I)
    top = not web and have() and not commands_too(what) and from_the_top(what, named or in_front() or lately(), show)
    if top:
        return top
    likes = MY_LIKES.fullmatch(what)
    if likes and not (web and not have()):
        look = re.match(r"open|go|pull|show|see", likes["v"], re.I) and not likes["r"]
        if look or web or not have():
            return "url", LIKED_PAGE + ("#web" if web else "")
        return "spotify", ("liked", "shuffle" if likes["r"] or likes["v"].lower() == "shuffle" else "", show)
    if web and (first or last):
        match = PLAY.fullmatch(what) or LOOK.fullmatch(what)
        return ("url", f"{SITE}/search/{quote(match['q'])}#web") if match else None
    if web or not have() or commands_too(what):
        return None
    if in_front() and not named and re.search(rf"\b(?:(?:on|in|from|search|to|open|up) (?:the )?(?:{commands_sites()})|charts?|graphs?|tradingview)\b", what, re.I):
        return None  # "play Drake on YouTube"
    here = named or in_front()
    near = not here and lately()
    after = what_else(what, show, here, near)
    if after:
        return after
    if (here or near) and MORE_LIKE_IT.fullmatch(what):
        return "spotify", ("similar", "", show)
    if (here or near) and ITS_ALBUM.fullmatch(what):
        return "spotify", ("its", "album from the top", show)
    if (here or near) and ON_WHICH_ALBUM.fullmatch(what):
        return "spotify", ("its", "album", True)
    if (here or near) and THEIR_SONGS.fullmatch(what):
        return "spotify", ("its", "top songs", show)
    version = (here or near) and ITS_VERSION.fullmatch(what)
    if version:
        return "spotify", ("its", f"version: {version['v'].lower()}", show)
    its_own = (here or near) and ITS_PAGE.fullmatch(what)
    if its_own:
        return "spotify", ("its", "album" if re.search(r"\b(?:album|record|ep)\b", what, re.I) else "artist", True)
    if here or near:
        found = simple(what, here)
        if found:
            return "spotify", (*found, show)
    own = re.fullmatch(rf"(?:play(?:ing)?|put on|shuffle|start(?: playing)?|throw on|turn on) (?:(?P<n>my (?:\S.*? (?:playlist|play list)|{THEIR_MIXES}))|(?:the |spotify's )?(?P<dj>dj))", what, re.I)
    if own and (here or "youtube" not in (controls.FRONT.get("page") or "")):  # "play my gym playlist", "play the DJ"
        return music(f"play {own['n'] or 'my DJ'}", show, True)
    only = re.fullmatch(r"(?:open(?: up)?|go to|show me|pull up|bring up|take me to|see) (?:my |the )(?P<n>\S.*?) (?:playlist|play list)", what, re.I)
    if only and (here or near or re.search(r"\bmy\b", what, re.I)) and "youtube" not in (controls.FRONT.get("page") or ""):  # only its page
        return "spotify", ("list", only["n"], True)
    lists = re.fullmatch(r"(?:(?:what|which) playlists (?:do i have|are there|have i got)(?: (?:on|in) (?:here|there))?|(?P<see>show|tell|list|read|see|open)(?: me)? (?:all (?:of )?)?my playlists)", what, re.I)
    if lists and "youtube" not in (controls.FRONT.get("page") or ""):  # they're down the left side of its window
        return ("app", "Spotify") if re.match("show|see|open", lists["see"] or "", re.I) else ("spotify", ("mine", "", False))
    if WHOSE.fullmatch(what) and (here or near and re.search(r"\b(?:sing\w*|sang|song|by|artist)\b", what, re.I)):  # "who is this?" can be about the page
        return "playing", None
    if ON_REPEAT.fullmatch(what) and "youtube" not in (controls.FRONT.get("page") or ""):
        return "spotify", ("repeat", "on", show)
    mixing = SHUFFLE.fullmatch(re.sub(r"\bmy (?=music|songs)", "the ", what, flags=re.I))
    again = REPEAT.fullmatch(what) if re.fullmatch(r"(?:turn|switch) (?:on|off) (?:repeat|loop)|(?:turn |switch |put )?repeat (?:on|off)|(?:repeat|loop) this (?:song|track)", what, re.I) else None
    if not here and (mixing or again) and "youtube" not in (controls.FRONT.get("page") or ""):  # nothing else on a Mac has those
        return "spotify", ("shuffle" if mixing else "repeat", "off" if (mixing or again)["no"] or (mixing or again)["off"] else "on", False)
    if not here and ANY_MUSIC.fullmatch(what) and "youtube" not in (controls.FRONT.get("page") or ""):  # you're signed in there, so it's your music
        return "spotify", ("resume", "", False)
    if not here and LIKE_IT.fullmatch(what) and re.search(r"song|track|like[ds]", what, re.I) and "youtube" not in (controls.FRONT.get("page") or ""):
        return "spotify", ("like", "", False)
    sure = "youtube" not in (controls.FRONT.get("page") or "") and known(what)
    if here or near or sure:
        return music(what, show, named or sure or in_front() and "in front")
    return None


def what_else(what, show, here, near):
    """What plays after this one, its lyrics, how long it is, and when it came out."""
    page, music_said = controls.FRONT.get("page") or "", re.search(r"\b(?:songs?|track|music|playing|queue)\b", what, re.I)
    if "youtube" in page or controls.VIDEO_PAGE.search(page):  # a video has a queue and a length of its own
        return None
    match = TO_THE_QUEUE.fullmatch(what)
    song = match and next(part for part in match.groups() if part)
    if song and (here or near or match["b"] or re.search(r" by \S", song) or known(f"play {song}")) and not re.search(r"\b(?:videos?|episodes? of|movies?|playlist|list|cart|calendar)\b|\b(?:by|the|an?|on|to|and|of)$|^(?:the )?(?:song|track|music)\b", song, re.I):
        return "spotify", ("queue", song, show)
    match = NEXT_UP.fullmatch(what)
    if match and (here or near or match["s"] or match["s2"] or match["p"]):
        return "spotify", ("next up", "", show)
    match = "lyrics" in what.lower() and WORDS_TO_IT.fullmatch(what)
    if match and (here or near or match["off"] or len(what.split()) > 1):
        return "spotify", ("lyrics", "off" if match["off"] else "on", show or not match["off"])
    about = next((which for which, said in ABOUT_IT if re.fullmatch(said, what, re.I)), "")
    return ("spotify", ("about", about, show)) if about and (here or near or music_said) else None


STYLES = (
    r"(?:(?:new|old|old school|classic|[5-9]0'?s|2000s|nineties|eighties|seventies|sixties|throwback|chill|slow|smooth|sad|happy|upbeat|relaxing|calm|soft|good|top|outlaw|southern|modern|red dirt|texas|bro|yacht|beach|christmas|study|studying|workout|gym|party|summer|driving|road trip|sleep|focus|dinner|background|instrumental|acoustic|piano|morning) )*"
    r"(?:country|jazz|rap|hip[ -]?hop|r ?(?:&|and|n) ?b|rock(?: (?:and|n|&) roll)?|pop|classical|blues|bluegrass|folk|indie|metal|punk|soul|funk|gospel|reggaeton|reggae|k-?pop|edm|house|techno|trap|drill|electronic|worship|lo-?fi|oldies|motown|disco|grunge|salsa|bachata|ambient|christmas|piano|workout|study)(?: (?:music|songs?|tunes|hits|beats|classics))?")
FEELING = r"(?:(?:chill|slow|smooth|sad|happy|upbeat|relaxing|calm|calming|soft|background|instrumental|acoustic|piano|study|studying|workout|gym|party|summer|driving|road trip|sleep|focus|dinner|morning|romantic|hype|pump up|pre ?game|beach|golf|quiet|mellow|feel good|old school|throwback) )+"
DOING_WHAT = r"(?:(?:my |the |a )?(?:study|studying|work|working|sleep|sleeping|relax|relaxing|chill|drive|driving|run|running|work out|working out|lift|lifting|cook|cooking|clean|cleaning|focus|focusing|read|reading|dinner|party|gym|golf|golfing|beach|wake up|waking up|homework|code|coding|trade|trading|road trip|shower|pregame|grill|grilling))"
TO_WATCH = re.compile(r"\b(?:videos?|clips?|interviews?|podcasts?|episodes?|highlights?|trailers?|movies?|shows?|game|concerts?|tutorials?|lessons?|cartoons?|official|youtube|stream|tv|documentary|radio station)\b", re.I)
SINGERS = set()


def known(what):
    """True for music you'd know by name: a singer, a song on her list, a kind of music, or something by one of them. The rest could be a show or a game, so it's looked up."""
    import known_names

    if not SINGERS:
        people = known_names.PEOPLE.replace("\n", "|").split("|")
        SINGERS.update(re.sub("^the ", "", name.lower()) for name in people[:people.index("Rory McIlroy")] + known_names.MUSIC.replace("\n", "|").split("|") if name)
    match = PLAY.fullmatch(what)
    if not match or TO_WATCH.search(match["q"]):
        return False
    said = re.sub(r"^(?:(?:me|some|a|an|a little|a little bit of|a bit of|any|more|a few|the|that|this|new|old(?! school)|latest|newest|best|greatest|top|good) )+(?=\S)", "", match["q"].strip(" ,.?!").lower())
    by = re.fullmatch(r"(?:.+ )?(?:by|from) (?:the )?(?P<n>.+)", said)
    if re.fullmatch(rf"{FEELING}(?:music|songs?|tunes|beats|playlist|mix|vibes)|{DOING_WHAT} (?:music|songs?|tunes|beats|playlist|mix)|(?:{FEELING})?(?:music|songs?|tunes|beats|playlist) (?:to|for) {DOING_WHAT}(?: (?:to|with|by|at|in))?", said, re.I):
        return True
    name = by["n"] if by else re.sub(r"(?:'s|(?<=s)')?(?: (?:new|newest|latest|best|greatest|top|biggest|old|old school|first|last|debut))*(?: (?:songs?|music|albums?|hits|stuff|tracks?|tunes|playlist|mix|ep|single|discography))+$", "", said)
    return name in SINGERS or bool(re.fullmatch(STYLES, said, re.I) or re.fullmatch(STYLES, name, re.I))


def place(match):
    """Which song: 1 for the top."""
    said = (match.groupdict().get("n") or match["d"] or "").lower()
    return PLACES.get(said) or int(re.sub(r"\D", "", said) or 1)


def which_list(said, here):
    """"liked", "" for the one that's playing, or its name. None when that isn't a playlist of yours."""
    if re.fullmatch(LIKES, said, re.I):
        return "liked"
    if not here:
        return None
    if THIS_LIST.fullmatch(said):
        return ""
    yours = re.fullmatch(r"my (?P<n>\S.*?)(?: (?:playlist|play list|list|mix|album|songs))?|(?:the|this) (?P<n2>\S.*?) (?:playlist|play list|mix|album)", said, re.I)
    return yours and (yours["n"] or yours["n2"])


def from_the_top(what, here, show):
    """"Start from the first song in my liked songs", "play my gym playlist from the beginning", "start the playlist over"."""
    match = FROM_SONG.fullmatch(what)
    if match and not match["l"] and re.fullmatch(r"play (?:the )?\S+(?: \S+){0,3}", what, re.I) and not re.search(r"\b(?:from|with|at|over|again|back|top|start|beginning)\b", what, re.I):
        return None  # "play the second one": of what's on the page
    if match and not match["l"] and not re.search(r"\b(?:song|track)\b", what, re.I):
        if re.match(r"go|jump|take|run", what, re.I):
            return None  # "go back to the top" is about the page
        if here and re.search(r"\bit\b", what, re.I):
            return "spotify", ("over", "", show)  # "play it from the top": the song
    if match and (match["l"] or here):
        which = which_list(match["l"], here) if match["l"] else ""
        return None if which is None else ("spotify", ("from", (place(match), which), show))
    match = LIST_FROM.fullmatch(what)
    if match and (match["f"] or match["o"] or match["v"].lower() == "restart"):
        which = which_list(match["l"], here)
        return None if which is None or not which and THIS.fullmatch(match["l"]) and not match["f"] else ("spotify", ("from", (place(match), which), show))
    return None


def commands_sites():
    import commands

    return f"google|web|internet|safari|{commands.SITE_NAMES}"


def commands_too(what):
    """True when there's a second thing in there: "play Drake and turn it up" is two steps."""
    import commands

    return bool(commands.A_SECOND_THING.search(what))


def simple(what, here):
    """The buttons along the bottom: skip, go back, pause, shuffle, repeat and the heart. Not named, and Spotify isn't in front? Then only the ones that are clearly about a song."""
    about_a_song = here or bool(re.search(r"\b(?:songs?|track|music|tune)\b", what, re.I))
    if OVER.fullmatch(what):
        return "over", ""
    few = A_FEW.fullmatch(what)
    if few:  # "skip two songs"
        said = few["n"].lower()
        return "next" if few["v"] else "previous", str(2 if "couple" in said else 3 if "few" in said else PLACES.get(said) or int(said))
    if (about_a_song or re.match("skip|play (?:something|a) ", what, re.I)) and NEXT.fullmatch(what):
        return "next", ""
    if about_a_song and BACK.fullmatch(what):
        return "previous", ""
    if (about_a_song or re.fullmatch("pause(?: it)?", what, re.I)) and PAUSE.fullmatch(what):
        return "pause", ""
    if (about_a_song or re.fullmatch("resume|unpause(?: it)?|play|keep playing", what, re.I)) and RESUME.fullmatch(what) and not (here and re.fullmatch("play it", what, re.I)):
        return "resume", ""
    if LIKE_IT.fullmatch(what):
        return "like", ""
    for kind, asks in (("shuffle", SHUFFLE), ("repeat", REPEAT)):
        match = asks.fullmatch(what)
        if match:
            return kind, "off" if match["no"] or match["off"] else "on"
    return None


def music(what, show, named):
    """Something by name: "play Drake", "play my gym playlist", "search for country music". named is True when you said Spotify, and "in front" when it's the app you're in."""
    match = PLAY.fullmatch(what)
    if match:
        words = re.sub(r"^((?:some |a little |a bit of )?)(?:just|jez|jizz|jas|jaz|chaz|jess)(?= music$|$)", r"\1jazz", match["q"].strip(" ,."), flags=re.I)  # what "jazz" gets heard as
        words = re.sub(r"^(?:(?:some|a little|a bit of|a few|any|something by|anything by|music by|songs? by|something from|stuff by) )+", lambda m: "artist " if re.search(r"\b(?:by|from) $", m.group(), re.I) else "", words, flags=re.I)
        words = re.sub(r",(?= by\b)", "", words, flags=re.I)  # "Sorry, by Justin Bieber"
        words = re.sub(r"^(?:that|this|the|a) (?:new |old |one )?songs? (?:by|from) (?=\S)", "artist ", words, flags=re.I)  # "that song by OneRepublic"
        words = re.sub(r"^an? (?=\S.* (?:playlist|mix)$)", "", words, flags=re.I)
        words = in_that_mood(words)
        words = re.sub(r",? but (?:not|keep it|turn it|make it|don't|low|quiet)\b.*$", "", words, flags=re.I) or words
        nth = NTH.fullmatch(words)
        if nth:
            said = (nth["n"] or nth["d"] or nth["d2"]).lower()
            return ("spotify", ("nth", str(PLACES.get(said) or int(re.sub(r"\D", "", said))), show)) if in_front() or lately() else None
        if not words or THIS.fullmatch(re.sub("^artist ", "", words)):
            return None
        if named is not True and (NOT_A_NAME.match(words) or re.search(r"\b(?:videos?|movie|trailer|game|tab|youtube|netflix|chart)\b", words, re.I) or re.match(r"turn on|start$|hear|bump|blast", match["v"], re.I)):
            return None  # "bump it up", "turn on dark mode"
        yours = re.fullmatch(r"(?:my |the )(?:playlist|list|mix)(?: (?:called|named|titled|that's called))? (?P<n>\S.*)|my (?P<n2>\S.*?)(?: (?:playlist|play list|list))?|(?P<n3>(?:playlist|mix))", words, re.I)
        if yours and not re.match("the ", words, re.I):
            name = yours["n"] or yours["n2"] or ""
            return "spotify", ("mine", "" if re.fullmatch(r"(?:play ?lists?|lists?|mix|mixes|music|songs?|library)", name, re.I) else name, show)
        return "spotify", ("play", words, show)
    company = re.fullmatch(rf"(?:show me|pull up|bring up|open|find(?: me)?|get(?: me)?|look up|give me|check|see|let me see) (?:the |some |any )?(?:latest |recent |new )?(?P<q>{A_COMPANY.pattern})", what, re.I) if named and named != "in front" else None
    if company:  # "show me the news on Spotify"
        import commands

        return commands.one(f"show me Spotify's {company['q']}")
    match = LOOK.fullmatch(what) if named and (named != "in front" or re.match(r"search\b", what, re.I) or re.search(rf"\b{KIND}\b", what, re.I)) else None
    if match and not THIS.fullmatch(match["q"]) and not A_COMPANY.search(match["q"]) and not re.fullmatch(r"(?:my )?(?:library|playlists?|home|search|the app|settings)", match["q"], re.I):
        return "url", f"{SITE}/search/{quote(re.sub('^(?:for|some|up) ', '', match['q'], flags=re.I))}"
    return None


def taken_back(action):
    """What puts it back, for "never mind"."""
    kind, words, _ = action[1]
    if kind == "stop after":
        return "timers", ("cancel", "<last>")
    if kind == "lyrics":
        return "spotify", ("lyrics", "off" if words == "on" else "on", False)
    if kind in ("queue", "next up", "about") or kind == "its" and words in ("album", "artist"):
        return None  # nothing started or stopped
    back = {"pause": ("resume", ""), "next": ("previous", ""), "previous": ("next", ""), "shuffle": ("shuffle", "off" if words == "on" else "on"), "repeat": ("repeat", "off" if words == "on" else "on")}.get(kind, ("pause", ""))
    return ("spotify", (*back, False)) if kind not in ("like", "list") else None


def what_kind(words):
    """("Views by Drake", "album") for "the Views album by Drake"."""
    words = words.strip(" ,.")
    ahead = re.match(rf"(?:the |a |an |that |some )?(?:new |latest |newest )?{KIND}(?: (?:called|named|titled))? (?P<q>(?!by\b|for\b|with\b)\S.*)", words, re.I)
    if ahead:
        return re.sub(r"^by ", "", ahead["q"]), KINDS[re.sub("s$", "", ahead["k"].lower())]
    after = re.fullmatch(rf"(?:the |a |an |that |some )?(?P<q>\S.*?)(?:'s)? {KIND}(?P<by> by .+)?", words, re.I)
    if after and not re.fullmatch(r"(?:good|best|top|new|popular|sad|happy|love|old)", after["q"], re.I):
        if after["k"].lower() in ("songs", "tracks") and not after["by"]:  # "Morgan Wallen songs"
            return after["q"], "artist"
        return after["q"] + (after["by"] or ""), KINDS[re.sub("s$", "", after["k"].lower())]
    return words, ""


# ---------------------------------------------------------------- what's in its window

Row = namedtuple("Row", "name kind by button on")  # something you could play: on is True while it's the one playing
ARTISTS = re.compile(r"(?:(?P<k>song|album|playlist|artist|single|ep|podcast|show|episode|audiobook|music video|compilation)\b)?\s*(?:\u2022.*)?", re.I)


def rows(found):
    """What you could play on this page, in order. Each has a button called "Play" with its name, or a link with its name and then a button that only says "Play"."""
    options, card, last = [], [], ""
    for thing in found:
        said = re.match(r"(play|pause)(?: (.+))?$", thing.name, re.I) if thing.role == "AXButton" else None
        if said and said[2]:
            name, _, by = said[2].rpartition(" by ")
            options.append(Row(name or by, "", [by] if name else [], thing, said[1].lower() == "pause"))
            card = []
        elif said and card and last.lower() != "previous":
            options.append(Row(card[0], next((word for word in card[1:] if word in KINDS or word in ("single", "music video", "compilation")), ""), [word for word in card[1:] if word not in KINDS], thing, said[1].lower() == "pause"))
            card = []
        elif said and not card and last.lower() != "previous":  # the song that's on, in a playlist: only "Pause", and its name comes next
            options.append(Row("", "", [], thing, said[1].lower() == "pause"))
        elif thing.role == "AXStaticText" and options and not options[-1].name:
            options[-1] = options[-1]._replace(name=re.sub(r" E$", "", thing.name))
        elif thing.role == "AXLink":
            if options and not card and options[-1].name.lower() == thing.name.lower():
                pass
            elif options and not card and options[-1].button.name.lower().endswith(f" {thing.name.lower()}") and " by " in thing.name.lower() and not options[-1].kind:
                options[-1] = options[-1]._replace(name=thing.name, by=[])  # "Stand by Me"
            elif options and not card and options[-1].kind and thing.name not in options[-1].by:  # "Song \u2022 Morgan Wallen"
                options[-1] = options[-1]._replace(by=[*options[-1].by, thing.name])
            else:
                card = [*card, thing.name][-6:]
        elif thing.role == "AXStaticText":
            kind = ARTISTS.fullmatch(re.sub(r"^E ", "", thing.name).strip())
            kind = kind and (kind["k"] or "").lower()
            if kind and card:
                card.append(kind)
            elif kind and options and not options[-1].kind:
                options[-1] = options[-1]._replace(kind=kind)
        else:
            card = []
            if options and not options[-1].kind and thing.role in ("AXPopUpButton", "AXMenuButton"):
                options[-1] = options[-1]._replace(kind="?")  # its line is over
        last = thing.name if thing.role != "AXStaticText" else last
    return options


SAME = {"single": "song", "music video": "song", "ep": "album", "compilation": "album", "show": "podcast"}


def pick(options, words):
    """(the row you mean, how sure that is from 0 to about 1.5)."""
    import links

    query, wanted = what_kind(words)
    title, _, by = query.rpartition(" by ")
    ways = [(query, "")] + ([(title, by)] if title else [])  # "Stand by Me" could be Stand, by Me
    best, top = None, 0.0

    def how_close(row, title, by):
        score = links.likeness(title, row.name)
        if not by and row.by and score < 0.9:  # "Last Night Morgan Wallen", with no "by"
            score = max(score, 0.95 * links.likeness(title, " ".join([row.name, *row.by])))
        if by:
            theirs = links.likeness(by, " ".join(row.by)) if row.by else 0.4
            score = 0.6 * score + 0.4 * theirs
        return score + (0.15 if links.tokens(row.name) == links.tokens(title) else 0)

    for place, row in enumerate(options):
        score = max(how_close(row, *way) for way in ways)
        score += 0.12 if place == 0 else 0
        kind = SAME.get(row.kind, row.kind)
        if wanted and kind in KINDS.values():
            score += 0.3 if kind == wanted else -0.45
        if score > top + 1e-9:
            best, top = row, score
    return best, top


def bar(found):
    """The buttons along the bottom, by name, and what's playing: {"previous": thing, "play": thing, "next": thing, "shuffle": ..., "repeat": ..., "like": ..., "song": "Last Night", "by": "Morgan Wallen", "on": True}."""
    at = next((i for i, thing in enumerate(found) if thing.name == "Previous" and i + 1 < len(found) and any(re.fullmatch("play|pause", near.name, re.I) for near in found[i + 1 : i + 3])), None)
    if at is None:
        return {}
    has = {"previous": found[at]}
    for thing in found[at + 1 : at + 7]:
        name = thing.name.lower()
        if name in ("play", "pause") and "play" not in has:
            has.update(play=thing, on=name == "pause")
        elif name == "next":
            has["next"] = thing
        elif "repeat" in name:
            has["repeat"] = thing
    names = []
    for thing in reversed(found[max(0, at - 14) : at]):
        if thing.role == "AXLink":
            names.insert(0, thing.name)
        elif "shuffle" in thing.name.lower():
            has.setdefault("shuffle", thing)
        elif re.match(r"add to |remove from |save to |saved", thing.name, re.I):
            has.setdefault("like", thing)
        elif thing.role not in ("AXStaticText", "AXCheckBox"):  # a radio has a "Hide in this playlist" to tick here
            break
    if names:
        has.update(song=names[0], by=", ".join(names[1:]), links=[thing for thing in found[max(0, at - 14) : at] if thing.role == "AXLink"])
    return has


# ---------------------------------------------------------------- doing it

MOST = 9000
NOTHING = namedtuple("Nothing", "name")("")
LOOKED = {}  # the last search, and when


def look(enough=None, seconds=3.0):
    """What's in Spotify's window, in reading order, whether or not it's the app you're in. enough(found) can stop it early."""
    import buttons
    import mac

    number = mac.number_of("Spotify")
    main = buttons.window(buttons.program(number, "Spotify"))[0] if number else None
    found = []
    for facts in buttons.walk(main, None, most=MOST, seconds=seconds) if main else ():
        if facts.role in buttons.PRESS | buttons.FIELDS:
            name = facts.name(3)
        elif facts.role == "AXStaticText":
            name = facts.name(0)
        else:
            continue
        if name:
            found.append(buttons.Thing(facts.role, name, facts.spot, facts.element))
            if enough and enough(found):
                break
    return found


def past_the_bar(found):
    return found[-1].name in ("Lyrics", "Queue", "Connect to a device", "Mute") and bool(bar(found))


def push(thing):
    """Presses one of Spotify's buttons through the Mac. Never by moving the mouse: it may be behind the app you're in."""
    from ApplicationServices import AXUIElementPerformAction

    return AXUIElementPerformAction(thing.element, "AXPress") == 0


def is_open(seconds=0):
    import mac

    until = time.time() + seconds
    while not mac.number_of("Spotify"):
        if time.time() > until:
            return False
        time.sleep(0.3)
    return True


def go(link, show=False):
    """Opens one of Spotify's own links in the app: spotify:collection:tracks, spotify:search:drake."""
    return scripts.command(["open", *([] if show else ["-g"]), link], capture_output=True).returncode == 0


def get_ready(show=False):
    """Opens Spotify if it isn't, and waits until its buttons are there."""
    import mac

    if show and is_open():
        mac.bring_up("Spotify")
        return True
    if is_open():
        return True
    scripts.command(["open", *([] if show else ["-g"]), "-a", "Spotify"], capture_output=True)
    until = time.time() + 25
    while time.time() < until:
        time.sleep(0.5)
        if bar(look(past_the_bar)):
            time.sleep(0.5)
            return True
    return is_open()


def say_what(before="", wait=3.0):
    """Says what's playing now. The same song as before counts too, once it has had a moment to change."""
    import hud

    start = time.time()
    while True:
        time.sleep(0.25)
        now, late = bar(look(past_the_bar)), time.time() - start
        if now.get("song") and (now.get("on") and (now["song"] != before or late > 0.8) or late > wait):
            hud.tell(f"Playing {now['song']}" + (f" by {now['by']}" if now.get("by") else "") if now.get("on") else f"{now['song']} is up, but it's paused.", 5)
            return now
        if late > wait:
            return now


def liked(shuffle, show):
    import hud

    if not playlist("Liked Songs", "spotify:collection:tracks", shuffle == "shuffle", show):
        go("spotify:collection:tracks", True)
        hud.tell("Your liked songs are up in Spotify. Press the green play button.", 6)
    return True


def from_song(number, which, show):
    """Starts a playlist at one of its songs. which: "liked", its name, or "" for the one that's playing."""
    import hud

    if not which:
        named = re.search(r"shuffle for (.+)$", bar(look(past_the_bar)).get("shuffle", NOTHING).name, re.I)  # the button says what it's for
        if not named:
            hud.tell("Which playlist? Say its name too, like \u201cstart my liked songs from the top\u201d.", 7)
            return True
        which = named[1]
    if which.lower() in ("liked", "liked songs"):
        return playlist("Liked Songs", "spotify:collection:tracks", False, show, number=number) or bool(hud.tell(f"I don't see song number {number} in your liked songs.", 5)) or True
    return mine(which, show, number)


def playlist(name, link, shuffle, show, seconds=6, number=0):
    """Opens a playlist's page and presses its play button, or the one next to song number so-and-so."""
    if link and not go(link, show):
        return False
    until, raised = time.time() + seconds, show
    its_own = lambda found: next((i for i, thing in enumerate(found) if thing.role == "AXButton" and re.fullmatch(rf"(?:play|pause) {re.escape(name)}", thing.name, re.I)), None)
    while time.time() < until:
        time.sleep(0.2)
        found = look(lambda found: found[-1].role == "AXButton" and (its_own(found[-4:-2]) == 0 if not number else its_own(found) is not None and len(listed(found)) > number))  # and the two after it: one of them is shuffle
        at = its_own(found)
        songs = listed(found) if at is not None and number else []
        if number and len(songs) >= number:
            row, before = songs[number - 1], bar(found)
            if not push(before["previous"] if row.on and before else row.button):  # already on that one? Then back to its start
                return False
            say_what("" if row.on else before.get("song", ""))
            return True
        if at is not None and not number:
            on = found[at].name.lower().startswith("pause")
            mixing = next((thing for thing in found[at + 1 : at + 4] if re.match(r"enable shuffle", thing.name, re.I)), None)
            if shuffle and mixing:
                push(mixing)
                time.sleep(0.3)
            before = bar(found).get("song", "")
            if not on and not push(found[at]):
                return False
            say_what("" if on else before)
            return True
        if not found and not raised and time.time() > until - seconds / 2:  # its window may be closed
            raised = get_ready(True)
    return False


def mine(words, show, number=0, only=False):
    """One of your own playlists, from the list on the left. Not there? Then the best match for it. only: its page, without playing it."""
    import hud
    import links

    found = look()
    yours = {}
    for thing in found:
        match = re.match(r"(?P<n>.+?)(?: Pinned)? (?:Playlist|Album|Artist|Podcast|Audiobook|Folder)(?: \u2022 .+)?$|(?P<n2>DJ) Click to start listening$", thing.name) if thing.role == "AXButton" else None
        if match:
            yours.setdefault((match["n"] or match["n2"]).strip(), thing)
    if not words:
        some = [name for name in yours if name != "Liked Songs" and re.search(r"\w", name)][:6]
        hud.tell("You have " + re.sub(", ([^,]*)$", " and \\1", ", ".join(some)) + f". Say \u201cplay my {some[0]} playlist\u201d for that one." if some else "Which playlist? Say its name.", 10)
        return True
    words = re.sub(r"(?<=mix )(\w+)$", lambda m: str(PLACES.get(m[1].lower(), m[1])), words, flags=re.I)  # "daily mix one"
    best = max(yours, key=lambda name: links.likeness(words, name), default=None)
    if only:
        hud.tell(f"{best} in Spotify" if best and links.likeness(words, best) >= 0.7 else f"I don't see a playlist called {words}, so here's a search for it.", 4)
        return push(yours[best]) if best and links.likeness(words, best) >= 0.7 else go("spotify:search:" + quote(words), True)
    if best and links.likeness(words, best) >= 0.7:
        return push(yours[best]) and playlist(best, "", False, show, number=number) or play(best, show)
    if number:  # an artist or someone else's playlist: its own play button starts it from the top
        return play(words, show)
    return play(words if re.search("playlist|mix|radar|weekly|repeat|daylist|dj", words, re.I) else f"{words} playlist", show)


def results(found):
    """What's under "All, Songs, Playlists, Artists" on a page of results. [] when it's some other page."""
    chips = [at for at, thing in enumerate(found) if thing.role == "AXCheckBox" and thing.name in ("Songs", "Artists", "Albums")]
    return found[chips[-1] + 1 :] if len(chips) >= 3 else []


def looked_for(found):
    """What the search box says."""
    import buttons

    box = next((thing for thing in found if thing.role in buttons.FIELDS), None)
    return str(buttons.ask(box.element, "AXValue")[0] or "").strip().lower() if box else ""


def play(words, show):
    """Searches for it in the app and presses play on the best match."""
    import hud

    query, kind = what_kind(words)
    repeated, LOOKED["asked"] = LOOKED.get("asked") == query.lower(), query.lower()
    if not go("spotify:search:" + quote(query), show):
        return False
    start, before, old, last, looks, raised = time.time(), "", None, None, 0, show
    sure = 0.0

    def enough(found):
        if found[-1].role != "AXButton" or not re.match(r"(?:play|pause)\b", found[-1].name, re.I):
            return False
        options = rows(results(found))
        return len(options) > 14 or bool(options) and pick(options, words)[1] >= 1.0

    while time.time() - start < 7:
        time.sleep(0.2)
        found, looks = look(enough), looks + 1
        before = before or bar(found).get("song", "")
        options = rows(results(found))
        choice, sure = pick(options, words)
        names = [row.name for row in options[:6]]
        old = names if old is None else old  # the last search's results stay up until the new ones are in
        there = looked_for(found) == query.lower()
        so_far = time.time() - start
        stuck = names == old and not repeated and sure < 0.45 and so_far < 5.5  # behind another app, the last search's results can stay up for seconds
        LOOKED.update(looks=looks, took=so_far, box=there, sure=sure)
        if choice and (there and sure >= 0.8 or names == last and (names != old or so_far > 3) and not stuck):
            choice = choice if sure >= 0.45 else options[0]  # Spotify's own best match
            if not choice.on and not push(choice.button):
                break
            now = say_what("" if choice.on else before)
            if not now.get("song"):
                hud.tell(f"Playing {choice.name}", 4)
            return True
        last = names
        if (not found or stuck) and not raised and so_far > 3:
            raised = get_ready(True)
    hud.tell(f"Here's {query} in Spotify. Press play on the one you want.", 6)
    go("spotify:search:" + quote(query), True)
    return True


def press_in_menu(name, seconds=3):
    """Something in the menu that just opened."""
    until = time.time() + seconds
    while time.time() < until:
        time.sleep(0.2)
        item = next((thing for thing in look(lambda found: found[-1].role == "AXMenuItem" and found[-1].name == name) if thing.role == "AXMenuItem" and thing.name == name), None)
        if item:
            return push(item)
    return False


def its_menu(found, row):
    """The "More options" button that goes with a row, or None for one that has none, like the card at the top."""
    at = next((n for n, thing in enumerate(found) if thing is row.button), len(found))
    after = itertools.takewhile(lambda thing: not re.match(r"(?:play|pause)\b", thing.name, re.I) or thing.role != "AXButton", found[at + 1 : at + 12])
    return next((thing for thing in after if thing.role == "AXPopUpButton" and thing.name.startswith("More options for")), None)


def queue(words, show):
    """Puts a song right after the one that's on, without stopping it. With nothing on, it plays."""
    import hud

    if not bar(look(past_the_bar)).get("on"):
        return play(words, show)
    query, _ = what_kind(words)
    if not go("spotify:search:" + quote(query), show):
        return False
    start, last = time.time(), None
    while time.time() - start < 7:
        time.sleep(0.25)
        found = look()
        options = [(row, its_menu(found, row)) for row in rows(results(found))]
        singer = next((row for row, _ in options if row.kind == "artist" and pick([row], words)[1] >= 0.9), None)  # "queue up Morgan Wallen": one of his songs
        songs = [row for row, menu in options if menu and row.kind != "artist" and (not singer or row.kind == "song")]
        choice, sure = pick(songs, f"{songs[0].name} by {singer.name}" if singer and songs else words)
        names = [row.name for row in songs[:6]]
        if choice and looked_for(found) == query.lower() and names == last and (sure >= 0.6 or time.time() - start > 3):
            by = f" by {choice.by[0]}" if choice.by else ""
            if push(next(menu for row, menu in options if row is choice)) and press_in_menu("Add to queue"):
                hud.tell(f"{choice.name}{by} is in the queue.", 5)
                return True
            hud.tell(f"I couldn't add {choice.name} to the queue. Right-click it in Spotify, then \u201cAdd to queue\u201d.", 7)
            return False
        last = names
    hud.tell(f"I didn't find {query} in Spotify.", 5)
    return False


def next_up():
    """The song after this one. It's beside the song that's playing, or else in the queue."""
    import hud

    def read(found, after):
        at = next((n for n, thing in enumerate(found) if re.match(after, thing.name, re.I)), None)
        return next((match for match in (re.fullmatch(r"play (?P<n>.+?)(?: by (?P<by>.+))?", thing.name, re.I) for thing in found[at + 1 :] if thing.role == "AXButton") if match), None) if at is not None else None

    found = look()
    song = read(found, r"next in queue|open queue")
    if not song:
        button = next((thing for thing in found if thing.role == "AXCheckBox" and thing.name == "Queue"), None)
        if not button or not push(button):
            hud.tell("I can't see what's playing. Play something first.", 5)
            return True
        until = time.time() + 3
        while not song and time.time() < until:
            time.sleep(0.3)
            song = read(look(), r"next (?:in queue|from|up)")
    hud.tell(f"Next is {song['n']}" + (f" by {song['by']}" if song["by"] else "") + "." if song else "Nothing's lined up after this one.", 6)
    return True


def lyrics(how):
    import buttons
    import hud
    import mac

    button = next((thing for thing in look(past_the_bar) if thing.role == "AXCheckBox" and thing.name == "Lyrics"), None) or next((thing for thing in look() if thing.role == "AXCheckBox" and thing.name == "Lyrics"), None)
    if not button:
        hud.tell("This one has no lyrics in Spotify, or nothing's playing.", 5)
        return True
    if how == "on":
        mac.bring_up("Spotify")
    up = buttons.ask(button.element, "AXValue")[0] in (1, True, "1")
    return push(button) if up != (how == "on") else True


def look_it_up(words):
    import safari

    return safari.open_page("https://www.google.com/search?q=" + quote(words).replace("%20", "+"))


def how_far_along(found, now):
    """[seconds played, seconds long] of the song that's on, off the bar along the bottom. Shorter when it doesn't say."""
    at = next((n for n, thing in enumerate(found) if thing is now.get("previous")), 0)
    times = [thing.name for thing in found[at : at + 14] if thing.role == "AXStaticText" and re.fullmatch(r"(?:\d+:)?\d?\d:\d\d", thing.name)]
    return [sum(int(part) * 60**n for n, part in enumerate(reversed(each.split(":")))) for each in times[:2]]


def stop_after():
    """The music stops when this song ends."""
    import hud
    import mac

    found = look()
    now = bar(found)
    seconds = how_far_along(found, now) if now.get("on") else []
    if len(seconds) < 2:
        hud.tell("Nothing's playing right now." if not now.get("on") else f"I can't see how long {now['song']} has left.", 5)
        return True
    left = max(1, seconds[1] - seconds[0])
    done = mac.DOES["later"]((time.time() + left, "pause the music"))
    hud.tell(f"I'll stop the music when {now['song']} ends.", 5)
    return done


def about(which):
    """How long the song that's on is, how much is left, when it came out and who wrote it."""
    import hud

    found = look()
    now = bar(found)
    if not now.get("song"):
        hud.tell("I can't see what's playing. Play something first.", 5)
        return True
    name = now["song"] + (f" by {now['by'].split(', ')[0]}" if now.get("by") else "")
    if which in ("came out", "wrote"):
        return look_it_up(f"when did the song {name} come out" if which == "came out" else f"who wrote the song {name}")
    seconds = how_far_along(found, now)
    if len(seconds) < 2:
        hud.tell(f"I can't see how long {now['song']} is.", 5)
        return True
    left = seconds[1] - seconds[0] if which == "left" else seconds[1]
    said = " and ".join(f"{number} {unit}{'' if number == 1 else 's'}" for number, unit in ((left // 60, "minute"), (left % 60, "second")) if number)
    hud.tell(f"There's {said} left of {now['song']}." if which == "left" else f"{now['song']} is {said} long.", 6)
    return True


def under(found):
    """What comes after a playlist's or an album's own shuffle button, or None when this isn't one's page. The bar along the bottom has a shuffle button too, right before Previous."""
    at = next((i for i in range(len(found) - 1) if "shuffle for" in found[i].name.lower() and found[i + 1].name != "Previous"), None)
    return found[at + 1 :] if at is not None else None


def whose(found):
    """Whose page that is: "One Thing At A Time"."""
    after = under(found)
    return re.sub(r"^.*?shuffle for ", "", found[len(found) - len(after) - 1].name, flags=re.I) if after is not None else ""


def listed(found):
    """The songs or results on the page, in order."""
    return rows(results(found) or under(found) or found)


def nth(number, show):
    """"Play the second one". Right after a search, once its results are there."""
    until, last = time.time() + 5, None
    while time.time() < until:
        found = look(lambda found: found[-1].role == "AXButton" and len(listed(found)) >= int(number) + 1)
        options = [row for row in listed(found) if row.button.spot]
        names = [row.name for row in options[: int(number)]]
        searched = time.time() - LOOKED.get("time", 0) < 8
        fresh = not searched or looked_for(found) == LOOKED["for"].lower() and names == last
        if not searched and not results(found) and under(found) is None and not in_front() and bar(found).get("shuffle"):
            return from_song(int(number), "", show)  # you can't see its page, so it's about the playlist that's on
        if fresh and len(options) >= int(number):
            row = options[int(number) - 1]
            return row.on or push(row.button) and bool(say_what()) or True
        last = names
        time.sleep(0.25)
    return False


def button(kind, words):
    """Skip, go back, pause, shuffle, repeat and the heart. Without its window, the play keys on your keyboard do some of them."""
    import hud
    import mac

    now = bar(look(past_the_bar))
    if not now:
        if kind in ("next", "previous", "over", "pause", "resume"):
            return mac.media_key({"next": "next", "previous": "previous", "over": "previous"}.get(kind, "play"))
        hud.tell("I can't see Spotify's buttons. Open its window and try again.", 6)
        return False
    song = now.get("song", "")
    if kind in ("pause", "resume"):
        if now.get("on") == (kind == "resume"):
            hud.tell("It's already paused." if kind == "pause" else f"{song or 'Spotify'} is already playing.", 4)
            return True
        hud.tell("Paused" if kind == "pause" else f"Playing {song}" if song else "Playing", 3)
        return push(now["play"])
    if kind in ("next", "previous", "over"):
        for _ in range(int(words or 1)):
            if not push(now["next" if kind == "next" else "previous"]):
                return False
            time.sleep(0.4)
        if kind == "previous" and bar(look(past_the_bar)).get("song") == song:  # the first press only starts the song over
            push(now["previous"])
        say_what("" if kind == "over" else song)
        return True
    if kind == "like":
        if not now.get("like") or not re.match("add to liked", now["like"].name, re.I):
            hud.tell(f"{song} is already in your liked songs." if song else "That's already in your liked songs.", 5)
            return True
        hud.tell(f"Added {song} to your liked songs." if song else "Added to your liked songs.", 5)
        return push(now["like"])
    for _ in range(3):  # each press moves on to the next setting
        name = now[kind].name.lower() if now.get(kind) else ""
        done = {("shuffle", "on"): not name.startswith("enable shuffle"), ("shuffle", "off"): name.startswith("enable shuffle"), ("repeat", "on"): name.startswith("disable"), ("repeat", "off"): name == "enable repeat"}[kind, words]
        if not name or done:
            break
        push(now[kind])
        time.sleep(0.35)
        now = bar(look(past_the_bar))
    hud.tell({("shuffle", "on"): "Shuffle's on.", ("shuffle", "off"): "Shuffle's off.", ("repeat", "on"): "This song will keep playing.", ("repeat", "off"): "Repeat's off."}[kind, words] if name else "I can't see that button in Spotify.", 4)
    return bool(name)


# ---------------------------------------------------------------- its web pages, and what's playing


def takes(address):
    """True for a page on open.spotify.com that the app can show instead."""
    where = urlparse(str(address or ""))
    return where.netloc == "open.spotify.com" and bool(where.path.strip("/")) and where.fragment != "web" and have()


def page(address):
    """A page on open.spotify.com, in the app instead."""
    import hud

    kind, _, rest = unquote(urlparse(address).path).strip("/").partition("/")
    LOOKED.update({"for": rest, "time": time.time()} if kind == "search" else {})
    hud.tell(f"{rest} in Spotify" if kind == "search" else "Opening Spotify", 3)
    link = f"spotify:{kind}:{quote(rest) if kind == 'search' else rest.replace('/', ':')}" if rest and rest != "playlists" else ""
    if not link:
        return get_ready(True)
    if is_open():
        return go(link, True)
    return on_its_own(lambda: get_ready(True) and go(link, True))


def on_its_own(job):
    """In the background, so you can keep talking while Spotify opens."""
    threading.Thread(target=job, daemon=True).start()
    return True


def playing():
    """(the song, who it's by, True if it's playing) or None, for "what song is this"."""
    now = bar(look(past_the_bar)) if is_open() else {}
    return (now["song"], now.get("by", ""), now.get("on", False)) if now.get("song") else None


def its(which):
    """The album or the artist of what's playing: its name along the bottom is a link to each. Or more by whoever it is, or another version of it."""
    import hud
    import mac

    now, from_the_top = bar(look(past_the_bar)), which == "album from the top"
    if which == "top songs" or which.startswith("version: "):
        who = (now.get("by") or "").split(", ")[0]
        if not who:
            hud.tell("I can't see what's playing. Play something first.", 5)
            return True
        name = re.sub(r" (?:- .*|\((?:feat|with|live|acoustic|remix).*)$", "", now["song"], flags=re.I)
        return play(f"artist {who}" if which == "top songs" else f"{name} {which[9:]} by {who}", False)
    which = which.split()[0]
    links = now.get("links") or []
    link = links[0] if which == "album" and links else next((link for link in links if now.get("by") and link.name == now["by"].split(", ")[0]), None)
    if not link:
        hud.tell("I can't see what's playing. Play something first.", 5)
        return True
    mac.bring_up("Spotify")
    hud.tell(f"{'Playing' if from_the_top else 'Opening'} the album {now['song']} is on." if which == "album" else f"Opening {link.name}.", 4)
    was = whose(look()) if from_the_top else ""
    if not push(link):
        return False
    start = time.time()
    while from_the_top and time.time() - start < 7:  # its page takes a moment, and the first song on it plays the rest after it
        time.sleep(0.25)
        found = look()
        songs, album = rows(under(found) or []), whose(found)
        if songs and (album != was or time.time() - start > 1.5):
            push(songs[0].button if not songs[0].on else bar(found).get("previous", songs[0].button))
            hud.tell(f"Playing {album} from the top.", 5)
            break
    return True


def similar(show):
    """More like what's playing: the radio Spotify makes for whoever it's by."""
    import hud

    now = bar(look(past_the_bar))
    who = (now.get("by") or "").split(", ")[0]
    if not who:
        hud.tell("I can't see what's playing. Play something first, then ask for more like it.", 6)
        return True
    hud.tell(f"More like {who}", 4)
    return play(f"{who} Radio playlist", show)


def carry_out(kind, words, show):
    if kind == "its":
        return its(words)
    if kind == "similar":
        return similar(show)
    if kind == "queue":
        return queue(words, show)
    if kind == "stop after":
        return stop_after()
    if kind in ("next up", "lyrics", "about"):
        return next_up() if kind == "next up" else lyrics(words) if kind == "lyrics" else about(words)
    if kind == "liked":
        return liked(words, show)
    if kind in ("mine", "list"):
        return mine(words, show, only=kind == "list")
    if kind == "play":
        return play(words, show)
    if kind == "nth":
        return nth(words, show)
    if kind == "from":
        return from_song(*words, show)
    return button(kind, words)


def do(what):
    import buttons
    import hud
    import mac

    kind, words, show = what
    if not buttons.allowed():
        go({"liked": "spotify:collection:tracks", "play": "spotify:search:" + quote(what_kind(words)[0])}.get(kind, "spotify:"), True)
        hud.tell(f"Here it is in Spotify. {buttons.how_to_allow('To let me press its buttons')}", 10)
        return True
    if not is_open():
        if kind in ("next", "previous", "over", "pause", "shuffle", "repeat", "like"):
            hud.tell("Spotify isn't open.", 4)
            return True
        hud.tell("Opening Spotify. " + ("Your liked songs start in a moment." if kind == "liked" else f"{words[:1].upper()}{words[1:]} starts in a moment." if words and isinstance(words, str) else "Music starts in a moment."), 6)
        return on_its_own(lambda: get_ready(show) and carry_out(kind, words, show))
    if show:
        mac.bring_up("Spotify")
    return carry_out(kind, words, show)


DOES = {"spotify": do}
