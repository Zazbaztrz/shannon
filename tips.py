""""What can I say here?" Shows examples that work in the app or site in front of you, and different ones when you ask again.

test_tips.py tries every example in the place it's shown for, so nothing on these lists is a promise Shannon can't keep.
"""

import re
import time

import apps
import controls
import facts

SO = r"(?:(?:ok|okay|so|hey|yo|now|and|alright|please|shannon|well|wait|um+|uh+)[\s,]+)*"
SHOW_ME = r"(?:show|tell|give|list)(?: me)?(?: (?:some of|all))?"
THINGS = r"(?:things?|ideas?|examples?|commands?|stuff|options?|tricks?)"
SAY = r"(?:say|do|ask(?: you)?(?: for)?|tell you|use you for|have you do)"
THIS_PLACE = r"(?:here|(?:in|on|with|for) (?:this|the|my|that) (?:page|site|web ?site|app|application|program|window|screen|tab|one)|right here|in here|on here)"
ASKED = re.compile(
    rf"^{SO}(?:what (?:all |else |other things )?(?:can|could|do|should) (?:you|i|we) {SAY}|what (?:(?:other|kind of|sorts? of) )?(?:{THINGS})(?: (?:can|could|do) (?:you|i) {SAY}| work| are there)|what works|what are (?:some |the |all the |my )?{THINGS}(?: (?:that )?(?:i|you) can {SAY})?"
    rf"|{SHOW_ME} (?:some |the |a few |more )?(?:{THINGS}|what (?:i|you) can {SAY}|what works)(?: (?:that )?(?:i|you) can {SAY})?|(?:any|got any) (?:{THINGS})) (?:(?P<here>{THIS_PLACE})|(?:in|on|with|for|inside|at) (?:the |my |a )?(?P<x>[\w.' ]{{2,24}}?)(?: (?:app|site|web ?site|page|chart))?)(?: (?:please|again|right now|today))?[\s.!?]*$", re.I)

WHAT_ELSE = re.compile(rf"^{SO}(?:what else(?: (?:can|could|do) (?:i|you) {SAY})?|anything else|(?:(?:show|give|tell) me )?(?:some |a few |any )?more(?: (?:ideas|examples|things|of (?:those|them)))?|(?:any|got any) (?:more|other) (?:ideas|examples))[\s.!?]*$", re.I)

EXAMPLES = {
    "a YouTube video": ["skip to the part about putting", "what are the chapters?", "how much is left?", "skip the intro", "loop this", "put it in 1080p", "watch this later", "summarize this video", "play it at 1.5 speed", "skip ahead 30 seconds", "play this on the TV", "who made this?", "skip the ad", "full screen", "turn on captions", "next video", "like this video", "read the comments", "play something like this", "stop after this one", "show me the transcript", "go to the last five minutes", "copy the link", "go back 10 seconds"],
    "YouTube": ["click the first video", "the second one", "the one from Golf Digest", "search for Rick Shiels", "go to Shorts", "go to my subscriptions", "go to watch later", "scroll down", "only the short ones", "newest first", "go back"],
    "TradingView": ["make it the 5 minute", "now Nvidia", "what's the price?", "let me know when it hits 22,000", "compare it with SPY", "show me the news on it", "any red folder news today?", "what did CPI come in at?", "go back to the last chart", "switch to the daily", "what about gold?", "zoom in", "is this bullish?", "how's it doing?"],
    "Gmail": ["show me my unread emails", "search my email for Fidelity", "compose", "make the subject lunch tomorrow", "reply", "archive this", "next email", "go to my drafts", "back to my inbox", "go to my sent mail", "forward this", "mark this as unread"],
    "Spotify": ["play Last Night by Morgan Wallen", "play my liked songs", "skip this", "what song is this?", "turn on shuffle", "go to my library", "show me my queue", "like this song", "set the volume to 40", "search for Drake", "repeat this song", "start from the first song", "play some jazz", "turn it down"],
    "Google Maps": ["directions to the nearest gas station", "avoid tolls", "from Atlanta instead", "make it walking", "what about Pinehurst?", "how far is it to Hilton Head?", "what's the weather there?", "find coffee near there", "by train", "directions home", "zoom in"],
    "a place on the map": ["what time do they close?", "what's their number?", "call them", "how are the reviews?", "how far is it?", "do they have outdoor seating?", "show me the menu", "are they open on Sunday?", "go to their website", "how expensive is it?", "take me there", "show me pictures", "is it busy right now?", "do they take reservations?", "copy the address"],
    "a list of places": ["which one has the best reviews?", "which ones are open?", "take me to the best one", "the second one", "what are my options?", "is the first one open?", "which one is the cheapest?", "directions to the second one", "only the ones open now", "the most popular one", "which one's open the latest?", "something closer"],
    "a store": ["search for golf shoes", "sort by price", "under 50 dollars", "the first one", "read the reviews", "what about Walmart?", "next page", "open the first three", "go to my orders", "now headcovers", "go to my cart", "compare it with Best Buy", "go back"],
    "something in a store": ["how much is it?", "how are the reviews?", "when would it get here?", "is it in stock?", "is it on sale?", "read the reviews", "is it cheaper at Walmart?", "who makes it?", "show me video reviews of it", "can I return it?", "add it to my cart", "go back"],
    "a recipe": ["what are the ingredients?", "how long does it take?", "read me the first step", "what do I set the oven to?", "how many does it serve?", "read me the steps", "how many calories are in it?", "set a timer for 25 minutes", "how are the reviews?", "scroll down"],
    "Google": ["the first one", "the one from ESPN", "open the first three", "images", "just the news", "only from this week", "what about Pebble Beach?", "next page", "show it on the map", "search that on YouTube", "scroll down", "make the text bigger", "go back"],
    "a video": ["pause", "go back 10 seconds", "skip the intro", "next episode", "full screen", "turn on captions", "skip ahead a minute", "start it over", "turn it up"],
    "a page": ["who wrote this?", "how long would this take to read?", "read this to me", "find revenue on this page", "click the first link", "scroll down", "summarize this page", "reader mode", "press Subscribe", "show me numbers", "make the text bigger", "what tabs do I have open?", "which tab is playing?", "reopen the tab I just closed", "bookmark this", "copy the link", "close the other tabs", "go back"],
    "LinkedIn": ["check my notifications", "who viewed my profile?", "how's my post doing?", "start a post that says Shannon is live on GitHub", "go to my profile", "find finance internships in Boston", "check my messages", "show me my saved posts", "see who sent me requests", "scroll down", "go to my posts", "search for wealth management"],
    "GitHub": ["go to the issues", "did the tests pass?", "how many people have looked at it?", "who starred it?", "show me the commits", "go to my repos", "what's trending?", "go to the readme", "check my notifications", "make a new repo", "search for speech recognition"],
    "Forex Factory": ["what's coming out today?", "any red folder news tomorrow?", "when's CPI?", "what did jobless claims come in at?", "go to tomorrow", "show me next week", "go to the news", "go back to this week", "read the page to me", "scroll down", "make the text bigger"],
    "Yahoo Finance": ["go to my portfolio", "show me the top gainers", "biggest losers", "what's most active?", "what's trending?", "go to the earnings calendar", "show me the news", "scroll down"],
    "Reddit": ["click the first post", "go to popular", "show me my saved posts", "go to my profile", "make a post", "check my notifications", "search for putting drills", "scroll down", "go back"],
    "Google Docs": ["add a comment", "word count", "make this a heading", "page break", "find revenue", "suggesting mode", "download it as a PDF", "make it bold", "add a footnote", "back to editing mode", "clear the formatting", "undo that", "start dictation"],
    "Google Sheets": ["insert a row", "go to cell B12", "make these dollars", "next sheet", "select this column", "find revenue", "fill down", "add a column to the right", "new sheet", "hide this column", "make it a percent", "undo that", "download it as a PDF"],
    "Google Slides": ["start the slideshow", "next slide", "new slide", "duplicate this slide", "show my speaker notes", "present from the beginning", "end the slideshow", "previous slide", "find revenue", "undo that"],
    "Google Calendar": ["week view", "next month", "go to today", "add dinner with Sam Friday at 7", "new event", "month view"],
    "Google Meet": ["mute me", "unmute me", "turn off my camera", "share my screen", "raise my hand", "leave the meeting"],
    "Keynote": ["start the slideshow", "next slide", "new slide", "previous slide", "end the slideshow", "undo that"],
    "PowerPoint": ["start the slideshow", "next slide", "new slide", "previous slide", "end the slideshow", "undo that"],
    "Excel": ["next sheet", "insert a row", "sum this column", "go to cell B12", "make these dollars", "freeze the top row", "add a filter", "insert a column", "make it bold", "save this", "undo that"],
    "Numbers": ["next sheet", "add a row", "make it bold", "undo that", "save this", "print this"],
    "Word": ["add a comment", "word count", "page break", "make it bold", "find revenue", "save this", "undo that"],
    "Pages": ["add a comment", "page break", "word count", "make it bold", "save this", "undo that"],
    "Finder": ["list view", "sort by date", "new folder", "go up a folder", "show hidden files", "quick look", "compress this", "rename this", "open my downloads", "find my resume", "get info"],
    "Calendar": ["week view", "next month", "go to today", "month view", "add dinner with Sam Friday at 7", "day view"],
    "Photos": ["next photo", "favorite this", "rotate it", "previous photo", "zoom in"],
    "Preview": ["next page", "go to page 12", "highlight this", "find revenue", "rotate this", "zoom in", "print this"],
    "Notes": ["find golf", "pin this note", "check that off", "make a checklist", "make it bold", "make a note that says call the dentist", "undo that"],
    "Mail": ["reply", "reply all", "forward this", "archive this", "next email", "mark this as unread"],
    "VS Code": ["open the terminal", "go to line 40", "comment this out", "search everywhere for parse", "save all", "format this", "undo that"],
    "Zoom": ["mute me", "unmute me", "turn off my camera", "share my screen", "raise my hand", "leave the meeting"],
    "Messages": ["text my mom I'm on my way", "next conversation", "new message", "show me my unread messages", "search my messages for golf", "type sounds good", "scroll up"],
    "Reminders": ["remind me to call the dentist at 3", "what are my reminders?", "check off milk", "undo that", "remind me about the call in an hour"],
    "Claude": ["pull up MNQ", "open my downloads folder", "set a timer for 10 minutes", "look at my screen", "read that out loud", "new chat", "take a screenshot", "next song"],
    "an app": ["put it on the left half", "take a screenshot", "undo that", "save this", "minimize this", "switch to Safari", "close this window", "zoom in", "go back to the last app"],
}
FOR_CLAUDE = {"summarize this page", "summarize this video"}  # these go to Claude, with the page
FOR_CLAUDE_TOO = ("leave it", "for Claude")  # "What can you do in Excel?" typed to Claude is for Claude
ALSO = {"a chart": "TradingView", "chart": "TradingView", "charts": "TradingView", "trading view": "TradingView", "youtube": "YouTube", "email": "Gmail", "g mail": "Gmail", "amazon": "a store", "walmart": "a store", "target": "a store", "best buy": "a store", "ebay": "a store", "maps": "Google Maps", "google": "Google",
        "vscode": "VS Code", "vs code": "VS Code", "visual studio code": "VS Code", "cursor": "VS Code", "docs": "Google Docs", "sheets": "Google Sheets", "slides": "Google Slides", "power point": "PowerPoint", "netflix": "a video", "hulu": "a video", "a web page": "a page", "a website": "a page", "safari": "a page", "chrome": "a page", "imessage": "Messages",
        "google meet": "Google Meet", "meet": "Google Meet", "linked in": "LinkedIn", "git hub": "GitHub", "forexfactory": "Forex Factory", "yahoo": "Yahoo Finance", "claude": "Claude"}
WHERE = [(re.compile(where, re.I), name) for where, name in (
    (r"tradingview\.com/(?:chart|symbols)", "TradingView"), (r"mail\.google\.com", "Gmail"), (r"youtube\.com/(?:watch|live/)", "a YouTube video"), (r"youtube\.com|youtu\.be", "YouTube"), (r"com\.spotify\.client|open\.spotify\.com", "Spotify"), (r"google\.com/maps/place/", "a place on the map"), (r"google\.com/maps/search", "a list of places"), (r"google\.com/maps|maps\.google|com\.apple\.Maps", "Google Maps"),
    (r"(?:www|smile)\.amazon\.|walmart\.com|target\.com|bestbuy\.com|ebay\.com|homedepot\.com|lowes\.com|costco\.com|etsy\.com|wayfair\.com|nike\.com|dickssportinggoods\.com|golfgalaxy\.com|pgatoursuperstore\.com", "a store"),
    (r"netflix\.com/watch|hulu\.com/watch|disneyplus\.com/(?:play|video)|(?:play\.|www\.)?(?:hbo)?max\.com/(?:video|play)|primevideo\.com|peacocktv\.com/watch|vimeo\.com/\d|twitch\.tv/\w|com\.apple\.(?:TV|QuickTimePlayerX)|org\.videolan\.vlc", "a video"),
    (r"linkedin\.com", "LinkedIn"), (r"//github\.com", "GitHub"), (r"forexfactory\.com", "Forex Factory"), (r"finance\.yahoo\.com", "Yahoo Finance"), (r"reddit\.com", "Reddit"),
    (r"google\.com/search", "Google"), (r"com\.apple\.MobileSMS", "Messages"), (r"com\.apple\.reminders", "Reminders"), (r"anthropic\.claude|claude\.ai", "Claude"))]
KEPT = globals()  # this survives when Shannon picks up new versions of its files
SHOWN = KEPT.get("SHOWN", {})  # {a place: (when you last asked there, how many of its examples you've seen)}
AT_ONCE = 7
NOT_ONE_TO_SUGGEST = re.compile(r"\b(?:delete|remove|erase|clear|trash|quit|log ?out|sign ?out|hide others|show all|hide \w+$|close all|revert|reset|share|send|buy|purchase|services|about|check for updates|empty|subscribe|dictation|emoji|speech|revoke|uninstall|discard|bring all|enter full|minimi[sz]e|zoom|undo|redo|cut|copy|paste|select all|tile|move to)\b", re.I)


def place(app, page):
    """What the lists call the place you're in: "YouTube", "Excel", "a page", "an app"."""
    where, up = f"{app} {page}", facts.kind_of(page)
    if up in ("item", "recipe"):
        return "something in a store" if up == "item" else "a recipe"
    for pattern, name in WHERE:
        if pattern.search(where):
            return name
    for name, (pattern, _) in apps.READY.items():
        if name in EXAMPLES and (pattern.search(app) or page and pattern.search(page)):
            return name
    return "a page" if page or re.search(r"safari|chrome|firefox|edgemac|thebrowser|brave", app, re.I) else "an app"


def named(words):
    """The place you mean by "Excel" or "the chart", or None."""
    said = words.lower().strip()
    return ALSO.get(said) or next((name for name in EXAMPLES if name.lower() == said), None)


def asked(text, by_name=False):
    """("help", "here") or ("help", "Excel") when that's the question, and None otherwise. Said to Claude, it's for Claude, unless Shannon's name is in it."""
    text = text.replace("\u2019", "'")
    if SHOWN and WHAT_ELSE.match(text):
        last = max(SHOWN, key=lambda name: SHOWN[name][0])
        return ("help", last if last in EXAMPLES else "here") if time.time() - SHOWN[last][0] < 60 else None
    match = ASKED.match(text)
    there = match and ("here" if match["here"] else named(match["x"]))
    if not there:
        return None
    return ("help", there) if by_name or not controls.CLAUDE_APP.search(controls.FRONT["app"]) else FOR_CLAUDE_TOO


def title(name):
    if name in ("a place on the map", "a list of places"):
        return f"With {name.replace(' on the map', '')} up, you can say"
    if name in ("something in a store", "a recipe", "a YouTube video"):
        return f"With {name.replace(' in a store', ' to buy').replace('YouTube ', '')} up, you can say"
    if name in ("a page", "a video", "a store"):
        return f"On {name if name != 'a page' else 'this page' if place(controls.FRONT['app'], controls.FRONT['page']) == name else name}, you can say"
    if name == "an app":
        return f"In {controls.FRONT.get('name') or 'this app'}, you can say"
    if name == "Claude":
        return "With Claude in front, you can say"
    return f"{'On' if name in ('YouTube', 'TradingView', 'Google', 'Google Maps') else 'In'} {name}, you can say"


def message(what, menus=()):
    """What to put on the screen: where you are, and seven examples. menus: what's in the app's own menus, for one Shannon has no list for."""
    name = place(controls.FRONT["app"], controls.FRONT["page"]) if what == "here" else what
    examples = list(EXAMPLES[name])
    if name == "an app":
        own = [item.rstrip("\u2026. ") for item in menus if 1 <= len(item.split()) <= 4 and len(item) <= 28 and not NOT_ONE_TO_SUGGEST.search(item)]
        own = [" ".join(word if word[1:] != word[1:].lower() else word.lower() for word in item.split()) for item in dict.fromkeys(own)][:3]  # "export to PDF"
        examples = own + examples
    key = name if name != "an app" else controls.FRONT.get("name") or name
    when, seen = SHOWN.get(key, (0, 0))
    start = seen if time.time() - when < 15 * 60 and seen < len(examples) else 0
    now = examples[start : start + AT_ONCE]
    SHOWN[key] = time.time(), start + len(now)
    more = "Ask again for more." if start + len(now) < len(examples) else ""
    return "\n".join([title(name) + ":", *(f"\u201c{one}\u201d" for one in now), *([more] if more else [])])
