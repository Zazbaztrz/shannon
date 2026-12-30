"""Checks videos.py: loop it, how sharp it is, watch later, its parts, and what's said in it. Run: python3 test_videos.py"""

import sys
import tempfile
import time
from pathlib import Path

import commands
import controls
import facts
import lessons
import videos

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"
checked = wrong = 0
VIDEO, TITLE = "https://www.youtube.com/watch?v=aB3dE5gH7jK", "How Bonds Work - YouTube"
ARTICLE, CHART = "https://www.cnbc.com/2026/12/29/stock-market-today-live-updates.html", "https://www.tradingview.com/chart/AbCd1234/?symbol=NVDA"


def check(name, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print(f"WRONG  {name}   saw: {saw}")


def ask(said, page=VIDEO, title=TITLE, app="com.apple.Safari"):
    commands.LAST.clear()
    commands.LAST.update({key: None for key in ("symbol", "site", "query")})
    controls.FRONT.update(app=app, page=page, title=title)
    return commands.parse(said)


# ---------------------------------------------------------------- what to do with the video that's up

WANTED = {
    ("loop", True): ["Loop this video", "Loop this", "Loop it", "Put this on repeat", "Put this video on repeat", "Put it on loop", "Play this on repeat", "Play it on a loop", "Play this on loop", "Repeat this video", "Keep repeating this video", "Play this over and over", "Play this over and over again", "Keep playing this over and over", "Set it to loop", "Set this to repeat",
        "Turn on loop", "Turn on looping", "Turn on repeat", "Turn the loop on", "Let it loop", "Have it loop", "Make it loop", "Make this video loop", "I want this on repeat", "Can you loop this?", "Can you put this on repeat please?", "Leave this on repeat", "Just loop it", "Run it on a loop", "Loop this one for me", "Have this video play on repeat", "Get this looping", "Loop the video until I say stop"],
    ("loop", False): ["Stop looping it", "Stop looping", "Stop looping this video", "Turn off loop", "Turn off the loop", "Turn the loop off", "Turn off repeat", "Take it off repeat", "Take this off loop", "Don't loop it", "Don't loop this anymore", "No more looping", "Stop repeating this video", "Quit looping this", "Turn looping off"],
    ("quality", "1080"): ["Watch this in 1080p", "Play this in 1080p", "Put it in 1080p", "Change the quality to 1080p", "Set the quality to 1080", "Switch it to 1080p", "Make it 1080p", "Turn it up to 1080p", "I want this in 1080p", "Go to 1080p", "1080p please", "Set it to ten eighty", "Can we get this in 1080p?"],
    ("quality", "2160"): ["Make it 4K", "Play this in 4K", "Put it in 4K", "Switch to 4K", "Watch this in 4K", "Change it to 4k quality", "Can I watch this in 4K?"], ("quality", "720"): ["Put it in 720p", "Drop it to 720p", "Set the quality to 720", "Change the resolution to 720p"], ("quality", "1440"): ["Make it 1440p", "Put this in 2K"],
    ("quality", "480"): ["Lower the quality to 480p", "Put it down to 480"], ("quality", "hd"): ["Put it in HD", "Watch this in HD", "Turn on HD", "Play it in high definition", "Make it HD", "Can you put this in HD?", "Switch it to HD"],
    ("quality", "best"): ["Play this at the highest quality", "Put it on the highest quality", "Make it the best quality", "Give me the best quality", "Max out the quality", "Turn the quality all the way up", "Put it in the highest resolution", "Best quality please", "Play it in the best quality possible", "Highest quality available", "Turn up the quality", "Make it higher quality", "Raise the quality", "Better quality",
        "Make this look better", "This is blurry", "It's blurry", "Why is it so blurry?", "This looks pixelated", "The video's really grainy", "Can you make it clearer?", "Make it sharper", "Fix the quality", "The quality is bad", "This quality sucks", "Improve the quality"],
    ("quality", "worst"): ["Play it at the lowest quality", "Lowest quality", "Turn the quality all the way down", "Put it in the lowest resolution"], ("quality", "lower"): ["Lower the quality", "Turn down the quality", "Drop the quality", "Reduce the quality", "Make the quality lower"], ("quality", "auto"): ["Put the quality on auto", "Set the quality back to auto", "Auto quality", "Switch it to automatic quality"],
    ("later", True): ["Save this to watch later", "Save this video to watch later", "Add this to watch later", "Add this to my watch later", "Add it to my watch later list", "Put this in my watch later", "Put this on my watch later playlist", "Watch this later", "I'll watch this later", "I want to watch this later", "Save this for later", "Save it for later", "Save this video for later", "Save this video", 
        "Let me watch this later", "I'm going to watch this later", "Add this video to watch later"],
    ("later", False): ["Take this off my watch later", "Remove this from watch later", "Take it out of watch later", "Remove this from my watch later list", "Unsave this video", "Unsave this"],
    ("autoplay", True): ["Turn on autoplay", "Turn autoplay on", "Autoplay on", "Enable autoplay", "Play the next one automatically", "Let it autoplay", "Turn auto play back on"],
    ("autoplay", False): ["Turn off autoplay", "Turn autoplay off", "Autoplay off", "Disable autoplay", "Stop autoplay", "Don't autoplay the next one", "Don't play the next one", "Don't play the next video automatically", "Stop it from playing the next video", "Stop playing the next one automatically", "Don't let it go to the next video", "Turn off auto play", "Stop after this video", "Stop after this one", "Don't play anything after this"],
    ("tv", None): ["Play this on the TV", "Play this on my TV", "Put this on the TV", "Put it on the TV", "AirPlay this", "AirPlay this to the TV", "AirPlay it", "Cast this to the TV", "Cast this", "Send this to the TV", "Throw this on the TV", "Throw this up on the TV", "Stream this to my TV", "Watch this on the TV", "Play this on Apple TV", "Put this on the big screen", "I want to watch this on the TV", "Can you put this on my TV?", "Show this on the TV"],
    ("corner", None): ["Play this in the corner", "Put this in the corner", "Put it in the corner", "Mini player", "Turn on the mini player", "Open the miniplayer", "Make it a mini player", "Put it in the mini player", "Shrink the video", "Shrink this video down", "Minimize the video", "Picture in picture", "Put this in picture in picture", "Pop this video out", "Pop it out", "Turn on picture in picture", "Keep this playing in the corner", "Move the video to the corner"],
    ("end", 0): ["Skip to the end", "Skip to the end of the video", "Go to the end of the video", "Jump to the end of this video", "Take me to the end of the video", "Fast forward to the end", "Skip to the very end", "Go to the end of it", "Jump to the end of it", "Skip all the way to the end"],
    ("end", 60): ["Go to the last minute", "Skip to the last minute", "Play the last minute", "Show me the last minute of the video"], ("end", 300): ["Go to the last five minutes", "Skip to the last 5 minutes", "Watch the last five minutes"], ("end", 30): ["Skip to the last 30 seconds", "Jump to the last thirty seconds"],
    ("middle", None): ["Go to the middle", "Skip to the middle", "Jump to the middle of the video", "Go to the halfway point", "Skip halfway", "Skip to halfway", "Go halfway through", "Start it halfway through", "Go to the middle of it"],
    ("chapters", None): ["What are the chapters?", "Show me the chapters", "List the chapters", "What chapters are there?", "What parts does this have?", "What are the parts of this video?", "Does this video have chapters?", "Are there chapters?", "What sections are there?", "Break this video down by chapter", "Show me the different parts", "What are the sections?", "Give me the chapters", "Pull up the chapters"],
    ("chapter", 1): ["Next chapter", "Go to the next chapter", "Skip to the next chapter", "Skip this chapter", "Skip this part", "Skip this section", "Go to the next part", "Skip to the next part", "Next section", "Skip ahead to the next section", "Skip the intro", "Skip past the intro", "Skip the introduction", "Skip this bit", "Get past this part", "Move on to the next part", "Skip the beginning", "Skip his intro", "Skip the sponsor", "Skip past the ad read", "Skip the sponsored part", "I don't care about this part"],
    ("chapter", -1): ["Previous chapter", "Go back a chapter", "Go back to the last chapter", "Go back to the previous chapter", "Go back one chapter", "Go to the previous section", "Go back a section", "Back to the previous part"],
    ("chapter", "3"): ["Go to chapter 3", "Skip to chapter three", "Play chapter 3", "Chapter 3", "Jump to the third chapter", "Go to part 3", "Take me to the third section", "Third chapter", "Go to section 3"],
    ("chapter", "last"): ["Last chapter", "Go to the last chapter", "Skip to the final chapter"],
    ("chapter", "now"): ["What chapter is this?", "What part is this?", "What chapter am I on?", "Which chapter are we on?", "What section is this?", "What chapter are we in?"],
    ("transcript", None): ["Show me the transcript", "Open the transcript", "Pull up the transcript", "Transcript", "Show the transcript", "Can I see the transcript?", "Turn on the transcript", "Let me read the transcript"],
}
for (how, amount), phrases in WANTED.items():
    for said in phrases:
        did = ask(said)
        check(f"{said}", did == ("video", (how, amount)), did)

PARTS = {  # going to where something's said
    "equity": ["Skip to the part about equity", "Go to the part about equity", "Take me to the part about equity", "Go to the part where he talks about equity", "Skip to where he talks about equity", "Skip ahead to where they talk about equity", "Find the part about equity", "Find where he talks about equity", "Go back to the part about equity", "Go back to where he talked about equity", "Rewind to the part about equity", "Fast forward to the part about equity",
        "Jump to the section on equity", "Go to the chapter on equity", "Play the part about equity", "Show me the part about equity", "Show me where he talks about equity", "Take me to where she explains equity", "Where does he talk about equity?", "When does he talk about equity?", "When do they get to equity?", "Where in the video does he mention equity?", "At what point does he talk about equity?", "I want to see the part about equity",
        "Can you find the part where he mentions equity?", "Get to the part about equity", "Go to the bit about equity", "What part does he talk about equity?", "Skip to the equity part", "Go to the equity section", "Take me to the equity part", "Find the equity part", "Start from the part about equity", "Start it at the part about equity"],
    "interest rates": ["Skip to the part about interest rates", "Go to where he explains interest rates", "Where does she talk about interest rates?", "Go to the interest rates part", "Find the part of the video about interest rates", "Go to the part of the video where he talks about interest rates"],
    "how to hold the putter": ["Skip to the part about how to hold the putter", "Go to the part where he shows how to hold the putter", "Where does he explain how to hold the putter?", "Go to where he shows you how to hold the putter"],
    "he makes the putt": ["Go to the part where he makes the putt", "Skip to where he makes the putt", "Show me the part where he makes the putt"],
}
for about, phrases in PARTS.items():
    for said in phrases:
        did = ask(said)
        check(f"{said}", did == ("video", ("part", about)), did)

OTHERS = {  # things she could do already, or that are one of those said another way
    "Play the one after this": ("media", "next"), "Watch another one like this": ("media", "next"), "Play something like this": ("media", "next"), "Play something similar": ("media", "next"), "Play another one like this": ("media", "next"), "Watch the one after this": ("media", "next"), "Go to the next video": ("media", "next"), "Show me something like this": ("media", "next"),
    "Finish this video": ("media", "play"), "Watch the rest of this": ("media", "play"), "Let it play": ("media", "play"), "Keep watching": ("media", "play"), "Play the rest of it": ("media", "play"), "Finish watching this": ("media", "play"), "Let me finish this video": ("media", "play"),
    "Play this with subtitles": ("video", ("captions", True)), "Watch it with captions": ("video", ("captions", True)), "Play this with the captions on": ("video", ("captions", True)), "Watch this without subtitles": ("video", ("captions", False)), "Turn on captions": ("video", ("captions", True)), "Turn off the subtitles": ("video", ("captions", False)), "Put subtitles on this": ("video", ("captions", True)),
    "What else have they made?": ("click", ("", 1, "channel")), "Show me more from this guy": ("click", ("", 1, "channel")), "Go to this channel": ("click", ("", 1, "channel")), "What else has he done?": ("click", ("", 1, "channel")), "Show me their other videos": ("click", ("", 1, "channel")),
    "Pause": ("media", "pause"), "Play it again": ("video", ("restart", None)), "Start this over": ("video", ("restart", None)), "Skip ahead 30 seconds": ("video", ("skip", 30)), "Go back 10 seconds": ("video", ("skip", -10)), "Full screen": ("video", ("full screen", True)), "Repeat that": ("video", ("skip", -10)), "What did he just say?": ("video", ("skip", -10)),
    "Play it at 1.5 speed": ("video", ("rate", 1.5)), "Slow it down a little": ("video", ("speed", -1)), "Skip the ad": ("press", ("skip", "ad")), "Like this video": ("press", ("like this video", "button")), "Go to the bottom of the page": ("scroll", ("down", "end")), "Go to the end of the page": ("scroll", ("down", "end")),
    "Pause it and turn on captions": ("steps", [("media", "pause"), ("video", ("captions", True))]), "Loop this and turn it down": ("steps", [("video", ("loop", True)), ("volume", ("by", -15))]), "Put it in 1080p and full screen": ("steps", [("video", ("quality", "1080")), ("video", ("full screen", True))]),
}
for said, wanted in OTHERS.items():
    did = ask(said)
    check(f"{said}", did == wanted, did)

# ---------------------------------------------------------------- what isn't hers

for said in ("Is this any good?", "What's he talking about?", "Summarize this video", "What are the main points?", "Take notes on this video", "What does he say about equity?", "Explain what he just said", "Is he right about that?", "Quiz me on this video", "Send this to Sam", "What do you think of this video?", "Write me a script for a video like this",
        "Would you mind telling me a bit about the general plot of the story?", "What time is it getting to be?", "Turn on the TV", "Find me a place for dinner", "When do they open on Sunday?", "What do they have for dinner?",
        "How do I loop a video in iMovie?", "Why do bonds go down when rates go up?", "What part of my essay is weak?", "Which part of this should I study?", "What chapter are we on in class?", "Read chapter 3 of my textbook", "How do I improve the quality of my writing?", "Is 4K worth it?", "Should I buy a 4K TV?", "What's the end of the movie?", "I need to finish this by Friday"):
    did = ask(said)
    check(f"for Claude: {said}", not did or did[0] in ("claude", "text", "this page") or "video" not in str(did[0]), did)
for page, title, app in ((ARTICLE, "Stocks close higher - CNBC", "com.apple.Safari"), (CHART, "NVDA 180.20", "com.apple.Safari"), ("", "", "com.apple.finder"), ("", "", "com.anthropic.claudefordesktop")):
    for said in ("Loop this", "Put it in 1080p", "Skip to the part about equity", "Watch this later", "Play this in the corner", "What are the chapters?", "This is blurry", "Skip to the end", "Next chapter", "Save this video"):
        did = ask(said, page, title, app)
        check(f"no video is up ({page[8:28] or app}) > {said}", not did or did[0] != "video", did)

for said in ("Make the video big again", "Bring the video back", "Expand the video", "Get it out of the corner", "Make it big again", "Bring it back up"):
    did = ask(said, "https://www.youtube.com/", "YouTube")
    check(f"out of the corner: {said}", did == ("video", ("corner", False)), did)

# never a search for "this on repeat"
for page, title in ((VIDEO, TITLE), (ARTICLE, "Stocks close higher - CNBC"), (CHART, "NVDA 180.20"), ("https://www.youtube.com/", "YouTube")):
    for said in ("Play this on repeat", "Watch this in 1080p", "Play this on the TV", "Play this in the background", "Watch this later", "Play this at the highest quality", "Play this with subtitles", "Watch this with me", "Play it on my phone", "Watch it for me", "Play that on the speaker"):
        did = ask(said, page, title)
        check(f"not a search ({page[8:28]}) > {said}", not did or "search" not in str(did), did)
for said, words in {"Play This Is How We Do It": "this+is+how+we+do+it", "Play It Takes Two": "it+takes+two", "Watch This Old House": "this+old+house", "Play Something Just Like This": "something+just+like+this", "Play That's What I Like": "that", "Play This Must Be the Place": "this+must+be+the+place", "Play It Ain't Me": "it+ain", "Play These Boots Are Made for Walking": "these+boots"}.items():
    did = ask(said, "https://www.youtube.com/", "YouTube")
    check(f"a real title: {said}", did and words in str(did).lower(), did)

# ---------------------------------------------------------------- finding where something's said

LINES = [("chapter", 1, "Introduction to bonds"), (0, "Voiceover: In this video, I want to give you a general idea of what a bond is"), (7, "And at a very high level, a bond is a way to lend to a company"), (22, "let's imagine a company that has $10 million in assets"), (43, "is what is owned by the owners, or by the equity, so this is $10 million in equity."),
    ("chapter", 2, "Financing via equity"), (70, "It wants to increase its assets by $5 million so it can buy a factory"), (146, "What I just described is essentially issuing equity, or financing via equity."), ("chapter", 3, "Financing via debt"), (164, "I'll leave this up here just so we can compare the two."), (183, "instead of issuing stock, we're going to borrow the money"),
    (250, "They get paid interest on their money before these guys get any profits at all."), ("chapter", 4, "Issuing corporate bonds"), (295, "But let's say that no bank wants to take on that risk"), (420, "the coupon is what they pay every six months, and the coupon rate is the interest"), (430, "so the coupon here would be $30 twice a year")]
NAMES = ["Pause (k)", "1 Minutes 10 Seconds of 8 Minutes 41 Seconds", "Transcript", "Transcript settings", "Close", "Search transcript"]
in_words = lambda s: (f"{s // 60} minute{'' if s // 60 == 1 else 's'}, " if s >= 60 else "") + f"{s % 60} second{'' if s % 60 == 1 else 's'}"
for line in LINES:
    NAMES.append(f"Chapter {line[1]}: {line[2]}" if line[0] == "chapter" else f"{in_words(line[0])} {line[1]}")
NAMES += ["Donate", "All", "Another Video 12 minutes, 3 seconds"]
heard = videos.lines_of(NAMES)
check("reads the lines", [(at, words) for at, words in heard["lines"]] == [line for line in LINES if line[0] != "chapter"], heard["lines"][:4])
check("and the chapters, with where they start", heard["chapters"] == [(0, "Introduction to bonds"), (70, "Financing via equity"), (164, "Financing via debt"), (295, "Issuing corporate bonds")], heard["chapters"])
for about, at in {"debt": 164, "financing via equity": 70, "corporate bonds": 295, "the coupon": 420, "coupon rates": 420, "borrowing the money": 183, "getting paid interest": 250, "buying a factory": 70, "how coupons work": 420}.items():
    found = videos.where(about, heard)
    check(f"where: {about}", found and found[0] == at, found)
for about in ("quantum computers", "the Masters", "options trading", "his swing"):
    check(f"nowhere: {about}", videos.where(about, heard) is None, videos.where(about, heard))
check("no words, no place", videos.where("equity", {"lines": [], "chapters": []}) is None)

SOURCE = '{"videoDetails":{"videoId":"aB3dE5gH7jK","title":"How Bonds Work","lengthSeconds":"521"}},"macroMarkersListItemRenderer":{"title":{"simpleText":"Intro"},"timeDescription":{"simpleText":"0:00"},"x":1},"macroMarkersListItemRenderer":{"title":{"simpleText":"What a bond is \\u0026 isn\'t"},"timeDescription":{"simpleText":"1:10"}},"macroMarkersListItemRenderer":{"title":{"simpleText":"Yields"},"timeDescription":{"simpleText":"1:02:44"}},"macroMarkersListItemRenderer":{"title":{"simpleText":"Intro"},"timeDescription":{"simpleText":"0:00"}}'
check("chapters off the page's own source", videos.chapters_in(SOURCE, VIDEO) == [(0, "Intro"), (70, "What a bond is & isn't"), (3764, "Yields")], videos.chapters_in(SOURCE, VIDEO))
check("not another video's", videos.chapters_in(SOURCE, VIDEO.replace("aB3", "zZ9")) == [], videos.chapters_in(SOURCE, VIDEO.replace("aB3", "zZ9")))
OLDER = '{"videoDetails":{"videoId":"aB3dE5gH7jK","title":"x"}},"chapterRenderer":{"title":{"simpleText":"Intro"},"timeRangeStartMillis":0,"y":1},"chapterRenderer":{"title":{"simpleText":"Grip"},"timeRangeStartMillis":95000}'
check("the other way it writes them", videos.chapters_in(OLDER, VIDEO) == [(0, "Intro"), (95, "Grip")], videos.chapters_in(OLDER, VIDEO))
check("chapters in words", videos.say_chapters([(0, "Intro"), (70, "What a bond is"), (3764, "Yields")]) == "1. Intro, 0:00\n2. What a bond is, 1:10\n3. Yields, 1:02:44", videos.say_chapters([(0, "Intro"), (70, "What a bond is"), (3764, "Yields")]))
check("which chapter it's in", videos.chapter_at([(0, "Intro"), (70, "What a bond is"), (295, "Yields")], 120) == 1 and videos.chapter_at([(0, "Intro"), (70, "B")], 0) == 0 and videos.chapter_at([], 10) is None)

# ---------------------------------------------------------------- how sharp it is

MENU = ["2160p 4K", "1440p HD", "1080p HD", "720p", "480p", "360p", "240p", "144p", "Auto"]
for asked, wanted in {"1080": "1080p HD", "2160": "2160p 4K", "720": "720p", "best": "2160p 4K", "worst": "144p", "auto": "Auto", "hd": "1080p HD"}.items():
    check(f"quality: {asked}", videos.pick_quality(MENU, asked, "Auto (720p)") == wanted, videos.pick_quality(MENU, asked, "Auto (720p)"))
check("one lower than now", videos.pick_quality(MENU, "lower", "Auto (720p)") == "480p" and videos.pick_quality(MENU, "lower", "1080p HD") == "720p", videos.pick_quality(MENU, "lower", "Auto (720p)"))
SMALL = ["720p60", "480p", "360p", "Auto"]
check("the nearest there is", videos.pick_quality(SMALL, "2160", "Auto (480p)") == "720p60" and videos.pick_quality(SMALL, "hd", "Auto (480p)") == "720p60" and videos.pick_quality(SMALL, "144", "Auto") == "360p", videos.pick_quality(SMALL, "2160", ""))
check("the ones that need Premium are left alone", videos.pick_quality(["1080p Premium HD Enhanced bitrate", "1080p HD", "720p", "Auto"], "1080", "Auto") == "1080p HD" and videos.pick_quality(["1080p Premium HD Enhanced bitrate", "1080p HD", "720p", "Auto"], "best", "Auto") == "1080p HD")
check("nothing to pick from", videos.pick_quality([], "1080", "") is None)

# ---------------------------------------------------------------- what Claude gets

told = videos.for_claude(heard, 200)
check("Claude gets the words, with the times", "[0:07] And at a very high level" in told and "[7:10] so the coupon" in told and "## Financing via debt (2:44)" in told, told[:300])
check("and where you are in it", "I'm at 3:20" in told, told[:200])
long = {"lines": [(at * 5, f"line number {at} goes on for a while about nothing much at all") for at in range(3000)], "chapters": []}
check("a very long one is cut around where you are", len(videos.for_claude(long, 9000)) < videos.MOST + 600 and "line number 1800 " in videos.for_claude(long, 9000) and "line number 1801 " in videos.for_claude(long, 9000), len(videos.for_claude(long, 9000)))
for said in ("Summarize this video", "What are the main points?", "Take notes on this video", "What does he say about equity?", "Explain what he just said", "What did he just say?", "Is he right about that?", "Quiz me on this video", "What's he talking about?", "What did I miss?", "I don't get what he means", "What's this video about?", "Give me the key takeaways", "Is what he's saying true?", "Break this video down for me",
        "What was the answer to that question?", "Turn this video into flashcards", "What's the point of this video?", "TLDR this video", "What does he mean by coupon?", "How does he calculate that?", "Does he mention duration?", "What stocks did he mention?", "Is this video worth watching?", "What did she say about taxes?", "Can you explain that last part?", "Give me the cliff notes"):
    controls.FRONT.update(app="com.apple.Safari", page=VIDEO, title=TITLE)
    check(f"Claude needs its words: {said}", videos.about_it(said), said)
for said in ("What's the weather?", "Write an email to my professor", "What's my schedule today?", "How do bonds work?", "Help me with my resume", "What's IonQ at?", "Who won the game last night?", "Make me a study plan for the Series 65", "Draft a LinkedIn post", "What's 15 percent of 80?", "Tell me a joke"):
    controls.FRONT.update(app="com.apple.Safari", page=VIDEO, title=TITLE)
    check(f"it doesn't: {said}", not videos.about_it(said), said)
controls.FRONT.update(app="com.apple.Safari", page=ARTICLE, title="Stocks close higher")
check("not without a video up", not videos.about_it("What did he just say?") and not videos.about_it("Summarize this video"))

print(f"{checked} checks on the video that's up, {wrong} wrong")
sys.exit(bool(wrong))
