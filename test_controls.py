"""Checks volume, videos, scrolling, buttons, windows, typing, timers, reminders and quick answers. Run: python3 test_controls.py"""

import re
import time
from datetime import datetime

import controls

APPS = {"notes": "Notes", "spotify": "Spotify", "safari": "Safari", "claude": "Claude", "chrome": "Google Chrome", "google chrome": "Google Chrome", "messages": "Messages", "mail": "Mail", "terminal": "Terminal", "music": "Music", "calculator": "Calculator", "excel": "Microsoft Excel", "finder": "Finder", "zoom": "zoom.us"}


def apps(name):
    return APPS.get(name.lower().strip())


SAYS = {
    ("volume", ("mute", True)): "mute|Mute it|mute the video|turn off the sound|turn the sound off|silence|mute my mac|Mute that",
    ("volume", ("mute", False)): "unmute|un-mute it|turn the sound back on|unmute the video|turn on the sound",
    ("volume", ("set", 100)): "max volume|full volume|turn it all the way up|turn the volume all the way up|volume to max|turn it up to full",
    ("volume", ("set", 50)): "set the volume to 50|volume 50|set volume to fifty percent|turn it down to 50|turn the volume to 50 percent|half volume|put the volume at half|volume at fifty|make the volume 50%",
    ("volume", ("set", 20)): "turn it down to 20 percent|volume to twenty|turn the volume down to 20",
    ("volume", ("by", 15)): "turn it up|turn up the volume|volume up|louder|turn that up|make it louder|raise the volume|crank it up|it's too quiet|turn up the music|increase the volume|I can't hear it|bump it up",
    ("volume", ("by", -15)): "turn it down|turn down the volume|volume down|quieter|lower the volume|it's too loud|turn the music down|decrease the volume|make it quieter|that's too loud",
    ("volume", ("by", 7)): "turn it up a little|turn the volume up a little bit|a little louder|turn it up a bit|turn it up a tad|make it a little louder",
    ("volume", ("by", -7)): "turn it down a little|a little quieter|turn the volume down a bit|turn it down just a little bit|turn it down a notch",
    ("volume", ("by", 30)): "turn it up a lot|turn it way up|much louder|make it a lot louder",
    ("media", "pause"): "pause|pause it|pause the video|pause the music|stop the music|stop the video|hit pause|press pause|pause that|stop playing|pause YouTube|pause for a second",
    ("media", "play"): "play|resume|unpause|play it|keep playing|resume the video|press play|play the video|continue playing|start it back up|unpause it|continue the video|keep watching",
    ("media", "next"): "next song|skip this song|skip|play the next song|next track|skip it|change the song|skip to the next song",
    ("media", "previous"): "previous song|last song|go back a song|play the last song|play that song again|play the previous track",
    ("video", ("skip", 10)): "skip ahead|fast forward|skip ahead a little|fast forward a bit|go forward 10 seconds|skip ten seconds|jump ahead ten seconds|skip forward 10 seconds",
    ("video", ("skip", 30)): "skip 30 seconds|skip ahead thirty seconds|fast forward 30 seconds|jump forward 30 seconds|fast forward half a minute",
    ("video", ("skip", 60)): "skip a minute|skip ahead a minute|fast forward one minute|skip ahead a lot",
    ("video", ("skip", 150)): "skip ahead two and a half minutes|fast forward 2 minutes 30 seconds",
    ("video", ("skip", -10)): "rewind|rewind a little|go back 10 seconds|skip back ten seconds|rewind ten seconds|go back a few seconds|back up ten seconds|go back a little bit",
    ("video", ("skip", -30)): "rewind 30 seconds|go back thirty seconds|jump back 30 seconds",
    ("video", ("restart", None)): "restart the video|start the video over|play it from the beginning|start this over|start it from the beginning|play the video from the start|go back to the beginning of the video",
    ("video", ("full screen", True)): "full screen|fullscreen|make it full screen|full-screen the video|go full screen|put it in full screen|make the video full screen|full screen mode",
    ("video", ("full screen", False)): "exit full screen|get out of full screen|leave fullscreen|close full screen|exit full screen mode",
    ("video", ("captions", True)): "turn on captions|turn on the subtitles|captions on|show subtitles|give me captions|enable captions",
    ("video", ("captions", False)): "turn the captions off|turn off closed captions|captions off|hide the subtitles|get rid of the captions|switch off subtitles",
    ("video", ("captions", None)): "captions|subtitles",
    ("video", ("speed", 1)): "speed up the video|play it faster|play the video faster|speed the video up",
    ("video", ("speed", -1)): "slow down the video|play it slower|play it in slow motion|slow the video down",
    ("video", ("rate", 2)): "double speed|play it at double speed|play it at 2x speed",
    ("scroll", ("down", 1)): "scroll down|scroll|scroll the page|scroll down the page|page down|keep scrolling|scroll down please|stroll down|scrawl down|scroll down some more|scroll down again",
    ("scroll", ("up", 1)): "scroll up|scroll back up|page up|scroll the page up",
    ("scroll", ("down", 0.4)): "scroll down a little|scroll down a bit|scroll a little|scroll down a little bit|scroll down just a little",
    ("scroll", ("down", 3)): "scroll down a lot|scroll way down|scroll down three pages|scroll down 3 times",
    ("scroll", ("down", "end")): "scroll to the bottom|go to the bottom|scroll all the way down|go to the bottom of the page|take me to the bottom|scroll down to the bottom|scroll to the very bottom",
    ("scroll", ("up", "end")): "scroll to the top|go back to the top|back to the top|scroll all the way up|go to the top of the page|jump to the top|scroll all the way back up",
    ("browser", "reload"): "refresh|refresh the page|reload|reload the page|refresh this|reload the tab|refresh it|refresh the chart|refresh the browser",
    ("browser", "back"): "go back a page|go back one page|go back to the last page|hit the back button|click back|press the back button|back a page|go back to the previous page",
    ("browser", "forward"): "go forward|go forward a page|hit the forward button|forward one page",
    ("browser", "reopen"): "reopen that tab|reopen the last tab|bring back that tab|reopen the tab I just closed|undo close tab|reopen closed tab|bring back the last tab I closed",
    ("browser", "zoom in"): "zoom in|zoom in on this|make the text bigger|zoom in a little|make the page bigger|make the text larger",
    ("browser", "zoom out"): "zoom out|zoom out a bit|make the text smaller",
    ("browser", "zoom reset"): "reset the zoom|zoom back to normal|zoom to 100 percent",
    ("browser", "copy link"): "copy the link|copy this link|copy the URL|copy the link to this page|grab the link|copy the address|copy the link to this video",
    ("find", "delta"): "find delta on this page|where does it say delta on this page|look for the word delta on this page|find delta in this article",
    ("awake", ("on", None)): "keep my Mac awake|keep my computer awake|keep the computer on|keep the screen on|keep my laptop running|keep my Mac from going to sleep|keep the computer from sleeping|don't let my Mac go to sleep|don't let my computer go to sleep|don't let the screen turn off|don't let my Mac fall asleep|"
        "don't let it go to sleep|never let my Mac sleep|stop my Mac from sleeping|stop the screen from turning off|stop my computer from going to sleep|make sure my computer doesn't turn off|make sure my Mac stays awake|make sure the screen stays on|stay awake|don't go to sleep|don't fall asleep|don't sleep|"
        "keep it awake|caffeinate|caffeinate my Mac|turn on caffeinate|run caffeinate|start caffeinate|I don't want my computer to go to sleep|I need my Mac to stay awake|I want my computer to stay on|my Mac needs to stay awake|keep the display on|prevent my Mac from sleeping|disable sleep|turn off sleep mode|"
        "keep my Mac awake overnight|keep my computer on all night|don't let my Mac go to sleep tonight|keep my Mac awake while this downloads|keep my computer awake while I'm at work|keep my Mac awake while I sleep|keep the computer awake until I get back|leave my computer on|leave the screen on|"
        "keep my MacBook awake for now|can you keep my Mac awake|please keep my computer from falling asleep|keep my Mac awake until I say so|keep my computer up and running",
    ("awake", ("on", 7200)): "keep my Mac awake for 2 hours|don't let my computer go to sleep for two hours|keep the screen on for the next 2 hours|for the next two hours keep my Mac awake|caffeinate for 2 hours|keep my computer awake for a couple hours|keep it awake for 2 more hours|stay awake for two hours",
    ("awake", ("on", 1800)): "keep my Mac awake for 30 minutes|keep the screen on for half an hour|don't let my Mac sleep for the next half hour|keep my computer on for thirty minutes",
    ("dictation", True): "start dictation|dictation mode|turn on dictation|start dictating|type everything I say|dictation on|go into dictation mode",
    ("dictation", False): "stop dictation|turn off dictation|stop dictating|dictation off|end dictation|exit dictation mode",
    ("type", "Hello there"): "Type Hello there|type: Hello there|Type in Hello there|type out Hello there|Write Hello there here",
    ("quit", "Spotify"): "quit Spotify|exit Spotify|quit out of Spotify|quit the Spotify app|close out of Spotify", ("key", "force quit"): "force quit Spotify|force quit|open the force quit menu",
    ("close app", "Notes"): "close Notes|close the Notes app|close my Notes",
    ("quit", "zoom.us"): "quit Zoom",
    ("hide", "Spotify"): "hide Spotify|hide the Spotify window",
    ("hide", None): "hide this|hide this window|hide this app",
    ("window", ("minimize", None)): "minimize|minimize this|minimize the window|minimize this window|minimize it",
    ("window", ("minimize", "Safari")): "minimize Safari|minimize the Safari window",
    ("window", ("left", "Safari")): "put Safari on the left|move Safari to the left|put Safari on the left side|snap Safari to the left|move Safari to the left half of the screen",
    ("window", ("right", None)): "move this window to the right|put this on the right|move this to the right side|put it on the right half|snap this to the right",
    ("window", ("maximize", None)): "maximize|maximize this window|maximize the window|make this window bigger|make it fill the screen",
    ("window", ("center", None)): "center this window" if False else "put this window in the middle|move this window to the center",
    ("side by side", ("Safari", "Claude")): "put Safari and Claude side by side|put Safari on the left and Claude on the right|split the screen with Safari and Claude|split screen Safari and Claude|open Safari and Claude side by side|put Safari next to Claude",
    ("desktop", None): "show my desktop|show the desktop|show me my desktop|hide everything|minimize everything|clear my screen|hide all windows",
    ("mission control", None): "show me all my windows|mission control|show all windows",
    ("last app", None): "switch apps|go back to the last app|switch to the other app|flip apps",
    ("system", "lock"): "lock my screen|lock the computer|lock my mac|lock it",
    ("system", "screen off"): "turn off the screen|turn off my display|put the screen to sleep",
    ("system", "dark on"): "dark mode|turn on dark mode|switch to dark mode|turn dark mode on",
    ("system", "dark off"): "turn off dark mode|light mode|switch to light mode|turn dark mode off",
    ("brightness", 3): "brightness up|turn up the brightness|make the screen brighter|brighter|turn the brightness up|increase the brightness",
    ("brightness", -3): "brightness down|turn down the brightness|make the screen dimmer|dim the screen|lower the brightness|turn the brightness down",
    ("brightness", -1): "turn the brightness down a little|make the screen a little darker",
    ("brightness to", 50): "set the brightness to 50 percent|set the brightness to fifty percent|turn the brightness down to 50%|brightness to 50|half brightness|put the screen at 50 percent brightness|set my brightness to half|change the screen brightness to 50 percent|turn the screen down to 50 percent",
    ("brightness to", 100): "full brightness|set the brightness to full|max brightness|put the brightness at 100 percent|brightness to the max",
    ("screenshot", "file"): "take a screenshot|screenshot|screenshot this|take a screenshot of this|grab a screenshot|take a picture of my screen|take a screenshot of the page",
    ("screenshot", "clipboard"): "take a screenshot and copy it|take a screenshot to my clipboard|copy my screen",
    ("file", ("resume", "show")): "find the file called resume|find my file named resume|where is the file called resume|find resume on my computer|where's my resume on my mac|locate resume in my files",
    ("file", ("resume", "open")): "open the file called resume|open the document named resume|open resume on my computer",
    ("newest", "screenshot"): "open my latest screenshot|show me my last screenshot|open the most recent screenshot|pull up my last screenshot",
    ("newest", "download"): "open my latest download|open the last download",
    ("note", "Buy golf balls"): "take a note buy golf balls|note to self, buy golf balls|make a note to buy golf balls|jot down buy golf balls|add a note buy golf balls|take a note that says buy golf balls|write this down: buy golf balls",
    ("timer", (600, "")): "set a timer for 10 minutes|set a ten minute timer|ten minute timer|start a timer for ten minutes|timer for 10 minutes|give me a 10 minute timer|set an alarm for 10 minutes",
    ("timer", (5400, "")): "set a timer for an hour and a half|set a timer for one and a half hours|timer for 90 minutes",
    ("timer", (1200, "check the oven")): "remind me in 20 minutes to check the oven|remind me in twenty minutes to check the oven",
    ("timer", (720, "the pizza")): "set a 12 minute timer for the pizza|set a timer for 12 minutes for the pizza",
    ("timers", "cancel"): "cancel the timer|stop the timer|cancel my timers|turn off the alarm|clear all timers",
    ("timers", "left"): "how much time is left on the timer|how much time is left|check the timer|how long is left on my timer",
    ("answer", ("time", "")): "what time is it|what's the time|tell me the time|what time is it right now|do you have the time",
    ("answer", ("time", "tokyo")): "what time is it in tokyo|what's the time in tokyo right now",
    ("answer", ("date", "")): "what's the date|what day is it|what's today's date|what day is today|what is the date today",
    ("answer", ("battery", "")): "how's my battery|what's my battery at|battery|how much battery do I have left|check my battery|battery percentage|is my mac charging",
    ("answer", ("say", "12")): "what's 15 percent of 80|what is 3 times 4|what's 144 divided by 12|calculate 7 plus 5|square root of 144|what's fifteen percent of eighty|what is 20 minus 8",
    ("answer", ("say", "4,212")): "what's 234 times 18|what is two hundred thirty four times eighteen",
    ("answer", ("say", "137.16 meters")): "how many meters is 150 yards|convert 150 yards to meters|what is 150 yards in meters",
    ("answer", ("say", "25 degrees Celsius")): "what's 77 fahrenheit in celsius|convert 77 degrees fahrenheit to celsius",
    ("read", "page"): "read this page to me|read this article|read me this article|read this article out loud|read the page aloud|read me the story",
    ("read", "selection"): "read this to me|read what I highlighted|read the selection|read that out loud|read it to me",
    ("read", "results"): "read me the results|read the headlines|what can I click on|what's on this page|list the videos|read me the first five results|what are the results",
    ("read", "stop"): "stop reading|shut up|stop talking|be quiet",
    ("quit shannon", None): "quit Shannon|stop listening|goodbye Shannon|turn off Shannon|good night, Shannon",
    ("faster", None): "make Shannon faster|speed up Shannon|speed Shannon up|make Shannon run faster|make Shannon a lot quicker please",
}
LOOKS = "look at my screen|look at my screen and tell me what's wrong|what's on my screen|look at this chart|what do you think of this chart|what am I looking at|take a screenshot and send it to Claude|look at this|explain this chart|look at my screen and help me with this problem|analyze this chart and tell me the trend".split("|")
REFUSED = "shut down my computer|restart my mac|empty the trash|log me out|turn off my computer|delete everything".split("|")
# with a document in front of you
KEYS = {"copy": "copy|copy that|copy this", "paste": "paste|paste it|paste it here|paste that", "undo": "undo|undo that|take that back", "redo": "redo|redo that", "select all": "select all|select everything|highlight everything", "save": "save|save it|save this|save the file",
        "enter": "press enter|hit enter|press return|hit the enter key", "escape": "press escape|hit escape", "new line": "new line|next line", "new paragraph": "new paragraph", "cut": "cut|cut that"}
# none of these are for the Mac
NOT_CONTROLS = """turn it down politely
How do I turn up the volume on a Bluetooth speaker
Explain volume in trading
What does volume mean on this chart
The volume on NVDA was huge today
Is the volume low because of the holiday
play Ordinary by Alex Warren
play the first video
play the next video
click on the first video
Play some jazz
go back to the YouTube tab
go back
next tab
close the YouTube tab
close this tab
close that
keep going
continue
again
more
make it faster
make it louder in the mix
make it shorter
speed up the code
slow down and explain that again
skip the intro and get to the point
skip the preamble
go back to the part about gamma
go back to what you said about rent
start over
restart
start the essay over
copy the style of this email
save this for later
save the deck as a PDF
undo the last change you made
type of options strategy for a flat market
type A or type B
write a note to my landlord
make a note in the memo that rates went up
add a note to the client email
set a timer in Python for ten minutes
write a timer app
What time does the market open
what time is my meeting
what day is the exam
what is the date of the fed meeting
how long until the market opens
what's 401k matching
what is 3 to 1 leverage
what are the 7 deadly sins
what is a 10 K
what's the S and P 500 at
what is beta times the market premium
how many shares can I buy with 500 dollars
find the bug in this code
find the average of these numbers
find a flight to Denver
find me a video about buffer ETFs
where is the document you made
open the attached file and summarize it
find the error in this file
read this and tell me what you think
read the memo I attached
what's on my calendar
what's on the agenda
look at this email I got and tell me what to say
look at the numbers again
look at Nvidia's earnings
check this out
what do you think
quit my job
how do I quit smoking
should I exit the trade
exit the position
close the position
close the deal
hide the third column
put the chart on the left side of the slide
move the title to the top
put the summary at the bottom
center the title
switch the stock to Nvidia
dark mode for the website
add dark mode to my app
make the header darker
turn off notifications in the code
how do I lock a cell in Excel
delete the last paragraph
delete everything after the second paragraph
stop the analysis there
pause on that idea for now
mute the colors in the design
volume 2 of the report
full screen the dashboard mockup in the design
next steps
next
yes
no
thank you
good night
goodbye
help me study
take the derivative of x squared
write down the equation for call price
scroll through my emails and find the one from Keith
a lot more detail please
less wordy
too long
too much detail""".split("\n")
AGAIN = [
    (("scroll", ("down", 1)), "more", ("scroll", ("down", 1))), (("scroll", ("down", 1)), "a little more", ("scroll", ("down", 0.4))), (("scroll", ("down", 1)), "too far", ("scroll", ("up", 0.4))), (("volume", ("by", 15)), "again", ("volume", ("by", 15))),
    (("volume", ("by", 15)), "too much", ("volume", ("by", -7))), (("video", ("skip", 30)), "one more time", ("video", ("skip", 30))), (("scroll", ("down", 1)), "keep going", ("scroll", ("down", 1))), (("media", "next"), "again", ("media", "next")), (None, "keep going", None), (("url", "x"), "more", None),
    (("scroll", ("down", "slowly")), "a little faster", ("scroll", ("down", "faster"))), (("scroll", ("down", "faster")), "slower", ("scroll", ("down", "slower"))), (("scroll", ("down", "slowly")), "too fast", ("scroll", ("down", "slower"))), (("scroll", ("down", "slowly")), "that's too slow", ("scroll", ("down", "faster"))),
    (("media", "pause"), "again", None), (("scroll", ("down", 1)), "tell me more", None),
]


MORE = {  # said while looking at an ordinary page in Safari
    ("browser", "new tab"): "open a new tab|new tab|give me a new tab|open another blank tab|open up a new tab in Safari",
    ("browser", "new window"): "new window|open a new window",
    ("browser", "private window"): "open a private window|new private window|open an incognito window|private browsing window",
    ("browser", "bookmark"): "bookmark this page|bookmark this|add this page to my bookmarks",
    ("browser", "reading list"): "add this to my reading list|save this article to my reading list",
    ("browser", "address bar"): "click the address bar|go to the address bar|click on the URL bar",
    ("press", ("settings", "button")): "click the settings button|press the settings button|hit the settings button|click on settings|tap the settings button",
    ("press", ("save", "button")): "click save|click on save|hit the save button|press the save button",
    ("press", ("next", "button")): "click next|press next|hit next|tap next|click the next button",
    ("press", ("skip", "ad")): "skip the ad|skip ad|skip this ad|skip the ads|skip this commercial",
    ("press", ("search", "field")): "click the search box|click in the search bar|click on the search field|tap the search box|go to the search bar",
    ("press", ("monthly", "button")): "select the monthly option|choose the monthly option|click the monthly button",
    ("press", ("newsletter", "box")): "uncheck the newsletter box|check the newsletter checkbox|untick the newsletter box",
    ("press", ("autoplay", "switch")): "turn off the autoplay switch|flip the autoplay toggle|turn on the autoplay toggle",
    ("menu", ("file", "export as pdf")): "file menu export as pdf|in the file menu, click export as pdf|choose export as pdf from the file menu|go to the file menu and click export as pdf|file, export as pdf",
    ("menu", ("view", "show sidebar")): "view menu, show sidebar|click show sidebar in the view menu|under the view menu, choose show sidebar",
    ("numbers", True): "show numbers|show me the numbers|number everything|label everything|numbers|what can I press here",
    ("numbers", False): "hide numbers|hide the numbers|numbers off|get rid of the numbers",
    ("reveal", "reviews"): "scroll to the reviews|scroll down to the reviews|scroll down until you see the reviews|scroll to the reviews section",
    ("settings", "com.apple.Sound-Settings.extension"): "open sound settings|open my sound settings|go to sound settings|open the sound preferences",
    ("settings", "com.apple.settings.PrivacySecurity.extension"): "open privacy settings|open the privacy and security settings|go to security settings",
    ("new folder", ("series 65", "Desktop")): "make a folder called series 65|make a new folder on my desktop called series 65|create a folder named series 65 on my desktop",
    ("new folder", ("blue heron", "Documents")): "create a folder called blue heron in my documents|make a new folder in documents called blue heron",
    ("browser", "zoom in"): "make it bigger|make this bigger|make it a little bigger",
    ("browser", "zoom out"): "make it smaller|make this smaller",
    ("paste into", "Notes"): "paste it into Notes|paste that in Notes|paste this into my Notes app",
    ("key", "print"): "print this|print this page|print it",
    ("space", 1): "next desktop|go to the next desktop|switch to the next space|swipe left|move one desktop over",
    ("space", -1): "previous desktop|go to the last desktop|go one desktop left|swipe right",
    ("window", ("other screen", None)): "move this to my other screen|move this window to the other monitor|put it on the big screen|send this to the second display",
    ("window", ("top right", None)): "put this in the top right corner|move it to the upper right|snap this window to the top right quarter",
    ("window", ("bottom right", None)): "put it in the corner|put this window in the bottom right",
    ("window", ("smaller", None)): "make this window smaller|make the window a little smaller|shrink this window",
    ("system", "sleep"): "put my computer to sleep|put my mac to sleep|send the laptop to sleep",
    ("restart", None): "restart Shannon|restart yourself|reload Shannon",
    ("text", ("Katie", "<this page>")): "text this link to Katie|text this to Katie|send this page to Katie in a text|send this link to Katie",
    ("scroll", ("down", "slowly")): "scroll slowly|scroll down slowly|keep scrolling slowly|auto scroll|start auto scrolling|scroll until I say stop|scroll by itself",
    ("scroll", ("down", "stop")): "stop scrolling|stop auto scroll",
    ("browser", "close others"): "close all the other tabs|close the other tabs|close every tab except this one|close everything but this tab|close all tabs except this one",
    ("browser", "duplicate"): "duplicate this tab|duplicate this|open this page in another tab|open this again in a new tab",
    ("read", "clipboard"): "what's on my clipboard|read my clipboard|what did I just copy|read what I copied",
    ("clipboard", "clear"): "clear my clipboard|empty the clipboard",
    ("playing", None): "what's playing|what song is this|what's playing right now|what's this song called|who sings this|what am I listening to",
    ("answer", ("storage", "")): "how much storage do I have left|how much space is left on my mac|check my storage",
    ("answer", ("apps", "")): "what apps are open|what apps do I have running|list my open apps",
    ("new chat", ""): "new chat|start a new chat|open a new chat in Claude|start a new conversation",
    ("new chat", "What gamma is"): "in a new chat, ask Claude what gamma is|start a new chat and ask what gamma is",
    ("text", ("Katie", "I'm running late")): "text Katie I'm running late|text Katie that I'm running late|send a text to Katie saying I'm running late|send Katie a text that I'm running late|message Katie I'm running late",
    ("text", ("mom", "I'll be home at 6")): "text mom I'll be home at 6|text my mom that I'll be home at 6",
    ("apple shortcut", "movie mode"): "run my movie mode shortcut|run the shortcut movie mode|start the movie mode shortcut",
    ("timers", ("cancel", "pasta")): "cancel the pasta timer|stop my pasta timer|get rid of the pasta timer",
    ("timers", ("left", "pasta")): "how long is left on the pasta timer|how's my pasta timer doing|check the pasta timer",
    ("timers", ("add", "", 300)): "add 5 minutes to the timer|put 5 more minutes on the timer|extend the timer by 5 minutes",
    ("timers", ("add", "", -60)): "take a minute off the timer",
    ("timers", "pause"): "pause the timer|pause my timer",
    ("timers", "resume"): "resume the timer|unpause my timer",
    ("timer", (540, "pasta")): "set a pasta timer for 9 minutes|set a timer called pasta for 9 minutes",
    ("volume", ("by", 20)): "turn it up by 20 percent|volume up 20 percent|raise the volume by 20 percent|increase volume 20 percent",
    ("volume", ("set", 90)): "turn up the volume to 90|take the volume to 90 percent|I want the volume at 90",
    ("volume", ("set", 80)): "put the volume on high|high volume|set the volume to high",
    ("video", ("rate", 1.5)): "play it at 1.5 speed|play this at one and a half speed|set the video to 1.5 speed",
    ("video", ("rate", 1)): "play it at normal speed|normal speed",
    ("read", "claude"): "read me Claude's answer|what did Claude say|read the answer|is Claude done yet|read me what Claude said",
    ("read answers", True): "read your answers out loud|read Claude's answers out loud from now on|talk back to me",
    ("read answers", False): "stop reading your answers|don't read the answers out loud|stop talking back",
    ("show answer", None): "show me Claude's answer|show me your answer|show me what Claude said|put Claude's answer on the screen|bring up Claude's last answer|show me the answer from Claude",
    ("show answers", True): "show Claude's answers on the screen|keep showing me your answers|always show me your answers|start showing me Claude's answers",
    ("show answers", False): "stop showing me your answers|don't show me Claude's answers|stop putting your answers on my screen|no more showing me your answers",
}
SAYS[("scroll", ("up", 0.4))] = SAYS.get(("scroll", ("up", 0.4)), "scroll up a little") + "|scroll back a little|scroll back a bit"
MORE.update({
    ("quit", ""): "quit this app|close this app|exit this app|close the app|close out of this app",
    ("find", ""): "find on this page|search this page|open the find bar|find something on this page",
    ("note", ""): "new note|start a new note|open a blank note|make a new note",
    ("numbers", True): "bring out the numbers|bring up the numbers",
    ("dictation", False): "end dictation|top dictation|indictation|stopped dictation",
})
VIDEO_PAGES = {  # (the page, what's said): what it means there
    ("youtube.com/watch?v=x", "next|next video|next one|skip to the next video|go to the next video"): ("media", "next"), ("youtube.com/watch?v=x", "skip|skip it|skip this|skip that|skip this one"): ("media", "skip"),
    ("youtube.com/watch?v=x", "previous video|last video|go back to the last video|go back to the previous video|the video before"): ("browser", "back"), ("youtube.com/watch?v=x", "stop"): ("media", "pause"),
    ("youtube.com/watch?v=x", "start over|start it over|started over|stop it over|play it from the beginning|from the top|start this over again"): ("video", ("restart", None)),
    ("youtube.com/shorts/x", "next|next short|next one|next video|swipe up|swipe|go to the next one"): ("media", "next"), ("youtube.com/shorts/x", "previous short|go back to the last one|last one|swipe down|previous video"): ("media", "previous"),
    ("tiktok.com/foryou", "next video|swipe|next one"): ("media", "next"), ("instagram.com/reels/x", "next reel|next one"): ("media", "next"), ("instagram.com/reels/x", "previous reel|last one"): ("media", "previous"),
    ("netflix.com/watch/1", "next episode|play the next episode|go to the next episode"): ("press", ("next episode", "button")),
    ("nytimes.com/a", "next video|swipe up|start over|next episode"): None,
}
NOT_MORE = """what's on the list
show me the answer
give me the answer to number five
show me your answer to that question
show me the replies
what's your answer
tell me more
the rest of it
quit
quit it
bring out the best in people
find something
what am I doing wrong
who made the iPhone
what is this
text size
message for the client
send Kyle the memo
message Kyle about the dashboard
send a message to the team about the outage
read the messages
what does Claude think about gold
tell me the answer
a new conversation starter
the other tab should have charts
close out the year
next space launch
how much space should I leave between paragraphs
what is an alarm
make sure I understand gamma
write a note of appreciation for my professor
find the word that best fits in the blank
click the first video
click the second link
click the correct option
select the best answer
hit the gym
press release for the merger
check the oven
check the box scores
view menu at Olive Garden
open the menu for Taco Bell
what's on the menu at Husk
make a folder and move the screenshots into it
show me the numbers for Q3
tap water safety in Denver
click the button in my app and tell me what breaks
open a new account
scroll to it
number of shares outstanding
label this chart
print money
bookmark ideas for Christmas
remind me what we decided
remind me how gamma works
remind me every Monday to submit my hours
remind me when I get home to walk the dog
remind me of the main points
remind me about our conversation on hedging""".split("\n")
NOW = datetime(2026, 12, 22, 14, 30)  # a Tuesday afternoon
REMINDERS = {
    "to call Katie at 5": ("Call Katie", "22 17:00"), "at 5 to call Katie": ("Call Katie", "22 17:00"), "tomorrow at 9 a.m. to send the memo": ("Send the memo", "23 09:00"), "tomorrow morning to take out the trash": ("Take out the trash", "23 09:00"),
    "in 20 minutes to check the oven": ("Check the oven", "22 14:50"), "to check the oven in 20 minutes": ("Check the oven", "22 14:50"), "on Friday to pay rent": ("Pay rent", "25 09:00"), "Friday at 3:30 PM to pick up my check": ("Pick up my check", "25 15:30"),
    "tonight to charge my laptop": ("Charge my laptop", "22 20:00"), "at noon to eat lunch": ("Eat lunch", "23 12:00"), "to register for classes on January 5th": ("Register for classes", "05 09:00"), "on the 15th to pay my card": ("Pay my card", "15 09:00"),
    "next week to follow up with Kyle": ("Follow up with Kyle", "28 09:00"), "in three days to call the dentist": ("Call the dentist", "25 09:00"), "to buy milk": ("Buy milk", None), "to read chapter 5": ("Read chapter 5", None), "to read chapter 5 at 7": ("Read chapter 5", "22 19:00"),
    "to buy 2 tickets": ("Buy 2 tickets", None), "about the meeting at 3": ("The meeting", "22 15:00"), "at 8 tomorrow to go to the gym": ("Go to the gym", "23 08:00"), "tomorrow to call Katie at 5": ("Call Katie", "23 17:00"), "at half past five to leave": ("Leave", "22 17:30"),
    "at quarter to six to leave": ("Leave", "22 17:45"), "in an hour that the oven is on": ("The oven is on", "22 15:30"), "at 2 to stretch": ("Stretch", "23 14:00"), "at midnight to go to bed": ("Go to bed", "23 00:00"), "about my lunch date for Monday": ("My lunch date", "28 09:00"),
    "today at 4 to check MNQ": ("Check MNQ", "22 16:00"), "on December 24th at 1 PM that the market closes early": ("The market closes early", "24 13:00"),
}
ABOUT = {  # said about something on the screen: (what's highlighted, this page, this document)
    "Explain this": (1, 0, 0), "What does this mean?": (1, 0, 0), "Fix the grammar in this": (1, 0, 0), "Summarize this article": (1, 1, 0), "Shorten this email": (1, 0, 1), "What should I do this weekend?": (0, 0, 0), "Summarize this week in the markets": (0, 0, 0),
    "This is great": (0, 0, 0), "Let's build this app": (0, 0, 0), "Rewrite what I highlighted": (1, 0, 0), "What's gamma": (0, 0, 0),
}
DICTATED = {
    "Hello Katie, thanks for your help.": ("type", "Hello Katie, thanks for your help. "), "New line": ("key", "new line"), "Stop dictation.": ("dictation", False), "Scratch that.": ("scratch", None), "Press enter": ("key", "enter"), "I'm done typing": ("dictation", False),
    "Go to YouTube": ("type", "Go to YouTube "), "Delete that word": ("key", "delete word"),
}


def main():
    checked = wrong = 0

    def check(text, got, wanted):
        nonlocal checked, wrong
        checked += 1
        if got != wanted:
            wrong += 1
            print(f"FAILED {text!r} -> {got}, expected {wanted}")

    controls.FRONT.update(app="com.apple.Safari", page="https://www.nytimes.com/a")
    for wanted, phrases in SAYS.items():
        for text in phrases.split("|"):
            for said in (text, text[0].upper() + text[1:] + "."):
                got = controls.control(said, apps)
                if got and got[0] == "note":
                    got = (got[0], got[1].lower().capitalize())
                if got and got[0] == "file":
                    got = (got[0], (got[1][0].lower(), got[1][1]))
                if got and got[0] in ("answer", "timer") and isinstance(got[1], tuple):
                    got = (got[0], tuple(v.lower() if isinstance(v, str) and "degrees" not in v else v for v in got[1]))
                check(said, got, wanted)
    for text in LOOKS:
        check(text, (controls.control(text, apps) or [None])[0], "look")
    for text in REFUSED:
        check(text, (controls.control(text, apps) or [None])[0], "refuse")
    for text in NOT_CONTROLS:
        check(text, controls.control(text, apps), None)
    for wanted, phrases in MORE.items():
        for text in phrases.split("|"):
            for said in (text, text[0].upper() + text[1:] + "."):
                got = controls.control(said, apps)
                if got and got[0] in ("menu", "press", "reveal", "new folder") and got[1]:
                    got = (got[0], got[1].lower() if isinstance(got[1], str) else (got[1][0].lower(), got[1][1].lower() if got[0] == "menu" else got[1][1]))
                check(said, got, wanted)
    for text in NOT_MORE:
        check(text, controls.control(text, apps), None)
    for (page, phrases), wanted in VIDEO_PAGES.items():
        controls.FRONT.update(page="https://www." + page)
        for text in phrases.split("|"):
            check(f"on {page}: {text}", controls.control(text, apps), wanted)
    controls.FRONT.update(page="https://www.nytimes.com/a")
    for heard, wanted in {"take a note that says by golf balls": "Buy golf balls", "take a note that the audit is too Friday": "The audit is due Friday", "take a note that I drove by the house": "I drove by the house", "take a note that by Friday we need the memo": "By Friday we need the memo", "take a note that it's too much": "It's too much"}.items():
        check(heard, controls.control(heard, apps), ("note", wanted))
    for text, (words, when) in REMINDERS.items():
        got = controls.reminders("remind me " + text, NOW)
        check("remind me " + text, got and (got[1][0], got[1][1] and f"{got[1][1]:%d %H:%M}"), (words, when))
    for text, wanted in {
        "how many days until Christmas": "3 days", "how long until New Year's": "10 days", "how many days until March 15th": "83 days", "how many days till March 15": "83 days", "how far away is Christmas Eve": "2 days", "days until tomorrow": None, "how many days until the test": None, "what day is Christmas": "Friday, December 25",
        "when is Thanksgiving": "Thursday, November 25, 2027", "what day is Halloween this year": "Saturday, October 31", "when is Labor Day": "Monday, September 6, 2027", "when is Memorial Day": "Monday, May 31, 2027", "what day of the week is January 5th": "Tuesday, January 5, 2027", "when is the meeting": None, "when is Friday": "Friday, December 25",
        "when is Mother's Day": "Sunday, May 9, 2027", "when is Black Friday": "Friday, November 26, 2027", "what day is the 4th of July next year": "Sunday, July 4, 2027", "what day is it": None,
        "how many days until Easter": "96 days", "when is Easter": "Sunday, March 28, 2027", "when is Easter this year": "Sunday, April 5", "what day is Good Friday": "Friday, March 26, 2027", "when does Lent start": "Wednesday, February 10, 2027", "when is Mardi Gras": "Tuesday, February 9, 2027",
        "when is the Masters": "Thursday, April 8, 2027", "how long until the Super Bowl": "54 days", "when is the Super Bowl": "Sunday, February 14, 2027", "when is the Kentucky Derby": "Saturday, May 1, 2027",
    }.items():
        check(text, controls.days(text, NOW), wanted)
    for year, wanted in {2024: "03-31", 2025: "04-20", 2026: "04-05", 2028: "04-16", 2029: "04-01", 2030: "04-21", 2038: "04-25"}.items():
        check(f"Easter {year}", f"{controls.easter(year):%m-%d}", wanted)
    for year, wanted in {2022: "04-07", 2023: "04-06", 2024: "04-11", 2025: "04-10", 2026: "04-09", 2028: "04-06", 2029: "04-05", 2030: "04-11"}.items():
        check(f"the Masters {year}", f"{controls.on_the_calendar(year, 4, 1, 6):%m-%d}", wanted)
    for text, wanted in {"what's 20 percent off of 85": "68", "15% off 60": "51", "split 120 three ways": "40", "split 87.50 between 4 people": "21.88", "what's 72 degrees in celsius": "22.22 degrees Celsius", "100 degrees in fahrenheit": "212 degrees Fahrenheit", "how many ounces are in a gallon": "128 fluid ounces"}.items():
        check(text, controls.control(text, apps), ("answer", ("say", wanted)))
    check("remind me when I get off work at 5 to call my mom", controls.reminders("remind me when I get off work at 5 to call my mom", NOW), ("reminder", ("Call my mom", datetime(2026, 12, 22, 17, 0))))
    check("put this side by side with Notes", controls.control("put this side by side with Notes", apps), ("side by side", ("", "Notes")))
    check("where did I save my resume", controls.control("where did I save my resume", apps), ("file", ("resume", "show")))
    # NOW is a Tuesday afternoon. A time without a colon, and alarms for getting up
    for text, name, when in (
        ("set an alarm for 630 tomorrow morning", "Alarm", (23, 6, 30)), ("set an alarm for 6 30 am", "Alarm", (23, 6, 30)), ("set an alarm for 630 am", "Alarm", (23, 6, 30)), ("set an alarm for tomorrow at 6:30", "Alarm", (23, 6, 30)), ("set an alarm for tomorrow at 6 30", "Alarm", (23, 6, 30)), ("set my alarm for tomorrow at 7", "Alarm", (23, 7, 0)),
        ("wake me up tomorrow at 6 15", "Wake up", (23, 6, 15)), ("wake me up at 630", "Wake up", (23, 6, 30)), ("set an alarm for Friday at 5 30", "Alarm", (25, 5, 30)), ("set an alarm for tomorrow at 7 pm", "Alarm", (23, 19, 0)), ("set an alarm for ten to nine", "Alarm", (22, 20, 50)), ("set an alarm for quarter to eight", "Alarm", (22, 19, 45)),
        ("remind me tomorrow at 9 15 to check MNQ", "Check MNQ", (23, 9, 15)), ("remind me at 9 25 to check MNQ", "Check MNQ", (22, 21, 25)), ("remind me to call mom at 1130 tomorrow", "Call mom", (23, 11, 30)), ("remind me at 630 to eat", "Eat", (22, 18, 30)), ("remind me at ten past four to stretch", "Stretch", (22, 16, 10)), ("remind me at five to six to leave", "Leave", (22, 17, 55)),
        ("set a reminder for 4 15 to check the oven", "Check the oven", (22, 16, 15))):
        check(text, controls.reminders(text, NOW), ("reminder", (name, datetime(2026, 12, *when))))
    for text in ("remind me to pay 630 dollars", "remind me to order 12 30 packs", "remind me to run 5 30 minute miles"):
        check(text, controls.reminders(text, NOW)[1][1], None)
    for text, wanted in {"at 5 10 minutes later": "at 5 10 minutes later", "at 930": "at 9:30", "at 9.25 pull up MNQ": "at 9:25 pull up MNQ", "for 4 15 dollars": "for 4 15 dollars", "for 20 to 9 people": "for 20 to 9 people", "at 1230": "at 12:30", "at 12 people": "at 12 people", "$6 30 am": "$6 30 am"}.items():
        check(text, controls.clock_right(text), wanted)
    for text, wanted in {"Text mom": ("mom", ""), "Text Kyle back": ("Kyle", ""), "Text my girlfriend": ("girlfriend", ""), "Text Kyle that Katie and I are late": ("Kyle", "Katie and I are late")}.items():
        check(text, controls.control(text, lambda name: None), ("text", wanted))
    for text in ("Text Kyle and Katie that lunch is at noon", "Text mom and dad that I landed", "Text me", "Text it"):
        check(text, controls.control(text, lambda name: None), None)
    for text, wanted in {"Set a timer for a minute thirty": ("timer", (90, "")), "Set a timer for two minutes thirty": ("timer", (150, "")), "Restart the timer": ("timers", "restart"), "Resume the timer": ("timers", "resume"), "New note called golf swing": ("note", "Golf swing")}.items():
        check(text, controls.control(text, lambda name: None), wanted)
    evening = datetime(2026, 12, 22, 19, 56)
    for text, when in (("set an alarm for 5 45", (23, 5, 45)), ("set an alarm for 6", (23, 6)), ("set an alarm for 4 30", (23, 4, 30)), ("set an alarm for 9", (22, 21)), ("set an alarm for 2", (23, 14))):  # the next time it's that late, unless that's the middle of the night
        check(f"{text}, in the evening", controls.reminders(text, evening), ("reminder", ("Alarm", datetime(2026, 12, *when))))
    check("set an alarm for 5 45, in the afternoon", controls.reminders("set an alarm for 5 45", NOW), ("reminder", ("Alarm", datetime(2026, 12, 22, 17, 45))))
    check("remind me at 5 45 to take out the trash, in the evening", controls.reminders("remind me at 5 45 to take out the trash", evening), ("reminder", ("Take out the trash", datetime(2026, 12, 23, 17, 45))))
    check("set an alarm for 7 a.m.", controls.reminders("set an alarm for 7 a.m.", NOW), ("reminder", ("Alarm", datetime(2026, 12, 23, 7))))
    check("wake me up at 6:30", controls.reminders("wake me up at 6:30", NOW), ("reminder", ("Wake up", datetime(2026, 12, 23, 6, 30))))
    for text, wanted in ABOUT.items():
        check(text, (int(controls.about_this(text)), int(controls.about_page(text)), int(controls.about_document(text))), wanted)
    for text, wanted in DICTATED.items():
        check("dictating: " + text, controls.dictated(text), wanted)
    controls.NUMBERS = time.time()
    for text, wanted in {"7": 7, "Seven.": 7, "Click twelve": 12, "Number 23.": 23, "one hundred and four": 104}.items():
        check("numbers up: " + text, controls.control(text, apps), ("press number", wanted))
    controls.NUMBERS = 0
    check("numbers down: 7", controls.control("7", apps), None)
    controls.FRONT.update(app="com.apple.TextEdit", page="")
    for wanted, phrases in {"line end": "go to the end of the line|jump to the end of this line", "line start": "go to the beginning of the line", "text end": "go to the end of the document|go to the end of my note", ("delete word", 3): "delete the last three words|erase the last 3 words", ("select word", 1): "select the last word", ("select word", 5): "highlight the last five words",
                            "select line": "select this line", "delete line": "delete this line", "select paragraph": "select this paragraph", "italic": "make it italic|italicize that", "underline": "underline this"}.items():
        for text in phrases.split("|"):
            check(text, controls.control(text, apps), ("key", wanted))
    for wanted, phrases in KEYS.items():
        for text in phrases.split("|"):
            check(text, controls.control(text, apps), ("key", wanted))
    both = {  # in Notes and in a Google Doc
        "Hit enter twice": ("key", ("enter", 2)), "Press tab three times": ("key", ("tab", 3)), "Hit tab": ("key", "tab"), "Press down five times": ("key", ("down", 5)), "Backspace": ("key", ("delete letter", 1)), "Backspace five times": ("key", ("delete letter", 5)), "Hit delete": ("key", ("delete letter", 1)),
        "Undo the last three things": ("key", ("undo", 3)), "Undo that twice": ("key", ("undo", 2)), "Undo the last change": ("key", "undo"), "Redo that": ("key", "redo"), "Go up a line": ("key", "up"), "Go down two lines": ("key", ("down", 2)), "Go to the next line": ("key", "down"), "Go to the end": ("key", "text end"), "Go back to the beginning": ("key", "text start"), "Move the cursor to the end": ("key", "text end"),
        "Delete the last line": ("key", "delete line"), "Take out the last word": ("key", "delete word"), "Copy everything": ("steps", [("key", "select all"), ("key", "copy")]), "Copy this paragraph": ("steps", [("key", "select paragraph"), ("key", "copy")]), "Copy the last word": ("steps", [("key", ("select word", 1)), ("key", "copy")]), "Cut this line": ("steps", [("key", "select line"), ("key", "cut")]),
        "Put a period at the end": ("type", "."), "Add a comma": ("type", ","), "Type a question mark": ("type", "?"), "Type my email address": ("type mine", "email"), "Type my phone number": ("type mine", "phone"), "Type my thoughts on the Fed": ("type", "my thoughts on the Fed"),
    }
    for front in ({"app": "com.apple.Notes", "page": ""}, {"app": "com.apple.Safari", "page": "https://docs.google.com/document/d/abc/edit"}):
        controls.FRONT.update(front)
        for text, wanted in both.items():
            check(f"{text} (in {front['app']})", controls.control(text, lambda name: None), wanted)
        for text in ("Clear it all", "Delete everything", "Delete all of it"):
            check(f"{text} (in {front['app']})", (controls.control(text, lambda name: None) or [None])[0], "refuse")
        check("the date", bool(re.fullmatch(r"[A-Z][a-z]+ \d{1,2}, 20\d\d", controls.control("Type today's date", lambda name: None)[1])), True)
        check("the date, at the top", controls.control("Put today's date at the top", lambda name: None)[1][0], ("key", "text start"))
    for text, wanted in {"Make a bulleted list": "docs bullets", "Make this a heading": "docs heading", "Center this": "docs center", "Turn this into a checklist": "docs checklist"}.items():
        check(f"{text} in a Google Doc", controls.control(text, lambda name: None), ("key", wanted))
    controls.FRONT.update(app="com.apple.Notes", page="")
    for text, wanted in {"Make a bulleted list": "bulleted list", "Make this a heading": "heading", "Capitalize that": "capitalize", "Make it all caps": "make upper case", "Start a numbered list": "numbered list"}.items():
        check(f"{text} in Notes", controls.control(text, lambda name: None), ("menu", ("", wanted)))
    controls.FRONT.update(app="com.apple.Safari", page="https://www.nytimes.com/a")
    for text in ("Backspace", "Hit delete", "Go up a line", "Add a comma", "Make a checklist"):
        check(f"{text}, on a page you only read", (controls.control(text, lambda name: None) or [None, None])[0] in (None, "press"), True)
    controls.FRONT.update(app="com.anthropic.claudefordesktop", page="")
    for text in ("Hit enter twice", "Backspace five times", "Make a bulleted list", "Delete the last line", "Copy everything", "Add a comma"):
        check(f"{text}, to Claude", controls.control(text, lambda name: None), None)
    for text in ("copy that", "undo that", "save this", "press enter", "undo", "save it", "make it bigger", "make this smaller"):
        check(text + " (in Claude)", controls.control(text, apps), None)
    for text, wanted in {"read that back": ("read", "claude"), "read it to me": ("read", "claude"), "say that again": ("read", "claude")}.items():
        check(text + " (in Claude)", controls.control(text, apps), wanted)
    controls.FRONT.update(app="com.apple.iWork.Keynote", page="")
    for text, wanted in {"next slide": ("key", "right"), "go to the previous slide": ("key", "left"), "back a slide": ("key", "left")}.items():
        check(text + " (in Keynote)", controls.control(text, apps), wanted)
    controls.SHOWING = "some"  # one of Claude's answers is on the screen, and part of it didn't fit
    for wanted, phrases in {("show answer", "rest"): "show me the rest|tell me more|more|keep going|go on|continue|what else does it say|the next part", ("show answer", "aloud"): "read me the rest|read it to me|read that out loud", ("show answer", None): "show me the answer again|put that answer back up"}.items():
        for text in phrases.split("|"):
            check(text + " (with an answer showing)", controls.control(text, apps), wanted)
    controls.SHOWING = "all"
    for text, wanted in {"show me the rest": ("show answer", "rest"), "tell me more": None, "continue": None, "keep going": None, "read it to me": ("show answer", "aloud")}.items():
        check(text + " (with all of it showing)", controls.control(text, apps), wanted)
    controls.SHOWING = ""
    controls.HUSHED = True
    for text in ("that's enough", "okay stop", "got it", "thanks", "quiet"):
        check(text + " (while it was reading)", controls.control(text, apps), ("read", "stop"))
    controls.HUSHED = False
    controls.FRONT.update(app="com.apple.Safari", page="https://www.youtube.com/watch?v=x")
    for text, wanted in {"make it faster": ("video", ("speed", 1)), "speed it up": ("video", ("speed", 1)), "speed this up": ("video", ("speed", 1)), "slow it down": ("video", ("speed", -1)), "slow down": ("video", ("speed", -1)), "start over": ("video", ("restart", None)), "like this video": ("press", ("like this video", "button")), "subscribe": ("press", ("subscribe", "button")), "hit the like button": ("press", ("like this video", "button"))}.items():
        check(text + " (on YouTube)", controls.control(text, apps), wanted)
    controls.FRONT.update(app="", page="")
    for last, text, wanted in AGAIN:
        check(f"{text} after {last}", controls.again(text, last), wanted)
    for text, wanted in {"summarize this article": True, "what does this page say about rates": True, "is this website legit": True, "this page needs a footer": True, "add a footer to this page": False, "what is gamma": False}.items():
        check(text, controls.about_page(text), wanted)
    # The same phrases through the whole of Shannon, whatever you were just looking at.
    import commands

    def low(value):
        return value.lower() if isinstance(value, str) else tuple(map(low, value)) if isinstance(value, (tuple, list)) else value

    commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
    commands.installed_apps = lambda: dict(APPS)
    controls.FRONT.update(app="com.apple.Safari", page="https://www.nytimes.com/a")
    for page in (None, "https://www.youtube.com/results?search_query=x", commands.CHART_PAGE + "?symbol=NVDA", "https://www.google.com/search?q=dogs&udm=2", "https://www.target.com/s?searchTerm=lamps", "https://www.google.com/maps/search/?api=1&query=pizza+near+me"):
        for table in (SAYS, MORE):
            for wanted, phrases in table.items():
                for text in phrases.split("|"):
                    commands.LAST.clear()
                    commands.OPENED.clear()
                    if page:
                        commands.remember(("url", page))
                    commands.DID.clear()
                    check(f"{text} (after {page})", low(commands.parse(commands.fix_words(text[0].upper() + text[1:] + "."))), low(wanted))
    for text, today, wanted in (("What's the date next Friday", (2026, 12, 23), "Friday, January 1"), ("What date is Friday", (2026, 12, 23), "Friday, December 25"), ("What's the date next Monday", (2026, 12, 23), "Monday, December 28"), ("What day was Christmas last year", (2026, 12, 23), "Thursday, December 25, 2025"), ("What day was Thanksgiving in 2024", (2026, 12, 23), "Thursday, November 28, 2024")):
        check(text, controls.days(text, controls.datetime(*today)), wanted)
    for text, front, wanted in (("Set a reminder", "com.apple.Safari", ("answer", ("say", controls.WHAT_FOR))), ("Create a reminder", "com.apple.Notes", ("answer", ("say", controls.WHAT_FOR))), ("Set a reminder", "com.anthropic.claudefordesktop", None)):
        controls.FRONT.update(app=front, page="")
        check(f"{text} ({front})", controls.control(text, lambda name: None), wanted)
    controls.FRONT.update(app="", page="")
    for text, wanted, at in (("Set a reminder for 12 25 p.m.", "Reminder", (12, 25)), ("Remind me at 3:15 PM", "Reminder", (15, 15)), ("Set a timer for 12 25 p.m.", "Alarm", (12, 25)), ("Set a timer for noon", "Alarm", (12, 0)), ("Set a timer until 5", "Alarm", (17, 0)), ("Set a reminder for 12:25 PM to eat lunch", "Eat lunch", (12, 25))):
        got = controls.reminders(text, datetime(2026, 12, 22, 9, 0))
        check(text, (got[0], got[1][0], (got[1][1].hour, got[1][1].minute)) if got else None, ("reminder", wanted, at))
    for text, wanted in (("Set a timer for 5 minutes", ("timer", (300, ""))), ("Set a timer for 5", None), ("Remind me tomorrow", None)):
        check(text, controls.control(text, lambda name: None), wanted)
    for text, wanted in {"What's 5 feet 11 in centimeters": "180.34 centimeters", "What's 6 foot 2 in centimeters": "187.96 centimeters", "What's 3 to the 5th": "243", "What's 2 to the 10th power": "1,024", "What's 2 to the power of 8": "256", "What's 5 squared": "25"}.items():
        check(text, controls.control(text, lambda name: None), ("answer", ("say", wanted)))
    print(f"{checked} controls checked, {wrong} wrong")
    return wrong


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
