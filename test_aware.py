"""Checks aware.py: what she knows about herself and what's going on. "What did you just do?", "what page is this?", "is Spotify open?". Run: python3 test_aware.py"""

import sys
import tempfile
import time
from pathlib import Path

import aware
import commands
import controls
import lessons

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {name.lower(): name for name in ("Spotify", "Safari", "Notes", "Mail", "Messages", "Reminders", "Calendar", "Zoom", "Claude", "Microsoft Excel", "System Settings", "Weather")}
folder = Path(tempfile.mkdtemp())
lessons.FILE = folder / "my_lessons.json"
aware.TIMES, aware.MISSED = folder / "times.txt", folder / "missed.txt"
checked = wrong = 0
SAFARI, NEWS, CLAUDE = "com.apple.Safari", "https://www.cnbc.com/2026/12/29/markets.html", "com.anthropic.claudefordesktop"


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


def go_to(app, page="", title="", name=""):
    commands.DID.clear(), commands.OPENED.clear(), commands.LAST.clear()
    controls.FRONT.update(app=app, page=page, title=title, name=name)
    if page:
        commands.remember(("url", page))
        commands.DID.clear()


def understood(said):
    return commands.parse(commands.fix_words(said))


# ---------------------------------------------------------------- what you ask, and what it's about

ASKED = {
    ("did", ""): "What did you just do? | what did you do | what'd you just do | what did you do just now | tell me what you just did | what just happened | what happened | what did that do | what was that you just did | Shannon, what did you just do | "
        "what have you just done | wait what did you do | hold on, what happened | okay so what was that you did | tell me what happened | what'd you do that time",
    ("heard", ""): "What did you hear? | what did you hear me say | what did you think I said | what do you think I said | what did I just say | what did I say | what'd I just say | did you hear me | did you hear me right | did you hear what I said | "
        "what did you hear that time | what was it you heard | do you remember what I said",
    ("why", ""): "Why did you do that? | why'd you do that | why did you open that | why did you close that tab | why did you pull that up | why did that happen | what made you do that | how come you did that | why did you search for that | why would you do that | why did you play that",
    ("worked", ""): "Did that work? | did it work | did you do it | did you do that | did you get that | did you get it | did you catch that | are you done | are you done yet | did you finish",
    ("today", ""): "What have I asked you today? | what did I ask you | what have I asked you so far | show me what I've asked you | what have you done today | what have you done for me today | what have you done so far | show me everything you've done | "
        "what was the last thing I asked you | what was my last command | what were my last few commands | show me my last commands | what did I ask you to do earlier | list what I've asked you",
    ("right", ""): "How accurate are you? | tell me how accurate you are | I want to know how accurate you've been | how accurate have you been | how often do you get it right | how often do you get me right | how often are you right | how well do you hear me | how well do you understand me | how good are you at hearing me | "
        "what's your accuracy | what's your success rate | how many have you gotten right | how many have you got wrong | how am I doing with you | how well have you been hearing me lately",
    ("wrong", ""): "What do you keep getting wrong? | what did you get wrong | what have you gotten wrong lately | what have you missed | what did you miss | show me your mistakes | show me what you missed | show me what you got wrong today | what do you have trouble with | "
        "what have you messed up | what don't you get",
    ("me", ""): "What do you know about me? | what do you remember about me | what have you learned about me | what do I use the most | what do I ask you for the most | what do I look at most | what do you have on me",
    ("mic", ""): "Which mic are you using? | tell me which mic you're using | do you know what mic this is | what microphone are you using | what mic are you on | is my mic on | is my mic working | is your mic on | is the microphone working | are you using my AirPods | are you listening through my AirPods | which microphone is this | "
        "what mic are you listening on",
    ("app", ""): "What app am I in? | can you tell me what app I'm in | tell me what app this is | what app is this | which app is this | what program am I in | what am I in right now | what application is this | what app is open right now | which app am I using",
    ("page", ""): "What page is this? | what page am I on | what site is this | what site am I on | what website is this | what tab am I on | what tab is this | which tab am I on | what's this page | what's the name of this page | what's this page called | what article is this | hey what's this page called | do you know what site this is",
    ("open", "Spotify"): "Is Spotify open? | can you tell me if Spotify is open | do you know if Spotify is running | is Spotify running | is Spotify open right now | do I have Spotify open | is Spotify still open | is Spotify up",
    ("open", "Claude"): "Is Claude open? | do I have Claude open | is Claude running",
    ("open", "Microsoft Excel"): "Is Excel open? | do I have Excel running",
    ("open", "youtube"): "Is YouTube open? | do I have YouTube open | do I have YouTube up",
    ("open", "gmail"): "Is Gmail open? | do I have Gmail open",
    ("since", ""): "How long have you been running? | how long have you been on | when did you start | how long have you been awake | when did you wake up",
    ("cannot", ""): "What can't you do? | what won't you do | what are you not allowed to do | what are you not able to do | is there anything you can't do | what are your limits",
    ("private", ""): "Are you recording me? | are you always listening | are you listening all the time | do you record me | where does my voice go | do you save what I say | do you keep my recordings | is this private | are you spying on me | who can hear me | "
        "do you store my voice | does anyone else hear this",
    ("new", ""): "What's new with you? | Shannon, what's new | what can you do now that you couldn't before | what's new in this version | what did the last update do | what did your last update change | what's different about you",
    ("bluetooth", "airpods"): "Are my AirPods connected? | are my AirPods on | is my AirPods connected | are the AirPods connected",
    ("bluetooth", ""): "Is Bluetooth on? | is my Bluetooth on | what's connected to my Bluetooth | what Bluetooth devices are connected | what do I have connected",
    ("focus", ""): "Is do not disturb on? | am I on do not disturb | is my do not disturb on | is focus mode on | is Focus on",
}
OTHERS = {  # there's something for these already
    ("timers", "left"): "Do I have any timers running? | what timers do I have | is my timer still going | do I have a timer going | is there a timer running",
    ("list", ("read", "reminders", None)): "What alarms do I have? | do I have any alarms set | what time is my alarm set for | when does my alarm go off | is my alarm set",
    ("read", "selection"): "What did I highlight? | what's highlighted | what do I have highlighted | what have I selected | what's selected",
    ("answer", ("about", "")): "What version of macOS do I have? | what version of Mac OS is this | how much memory do I have | how much RAM does my Mac have | what version of Mac do I have",
    ("answer", ("busy", "memory")): "What's using the most memory? | what's using all my memory | what's eating my RAM",
    ("answer", ("busy", "")): "Why is my Mac hot? | why is my Mac so hot | why is my computer so loud | why is the fan on | what's making my Mac hot",
    ("speed", None): "How fast are you? | how fast have you been | how fast are you lately | how quick are you | why are you so slow | are you getting slower | how long do you take to answer",
}
for app, page in ((SAFARI, NEWS), ("com.apple.Notes", ""), (SAFARI, "https://www.tradingview.com/chart/?symbol=NVDA"), (SAFARI, "https://www.youtube.com/watch?v=abc")):
    for want, said in [*((("aware", want), said) for want, said in ASKED.items()), *OTHERS.items()]:
        for one in said.split(" | "):
            go_to(app, page)
            got = understood(one)
            check(f"{one}  [{page or app}]", got == want, got)

# said to Claude, it's for Claude, unless her name is on it
for one in ("What did you just do?", "Why did you do that?", "What did I just say?", "Did that work?", "What have you done today?", "How accurate are you?", "What do you know about me?", "What page is this?", "What did you get wrong?", "What can't you do?"):
    go_to(CLAUDE)
    check(f"for Claude: {one}", understood(one) is None, understood(one))
    go_to(CLAUDE)
    named = understood(f"Shannon, {one[:1].lower()}{one[1:]}")
    check(f"for her: Shannon, {one}", named and named[0] == "aware", named)
controls.SHOWING = "Claude's answer"
go_to(SAFARI, NEWS)
check("with Claude's answer on the screen, it's about that", understood("Why did you do that?") is None, understood("Why did you do that?"))
controls.SHOWING = ""

# not about her
for one in ("What happened to Nvidia today", "What did you do with the report", "What did I say about the budget in the email to Keith", "Why did you choose that color for the chart", "How accurate is this article", "What page is that quote on",
            "Is the market open", "Is Costco open", "Is it open", "Is the pool open", "What did the Fed do", "What happened in 2008", "Why did the market drop", "Did the Panthers win", "Are you done with the draft I asked for", "What have I spent today",
            "What do you know about options", "What do you know about Keith", "How long have you been a fan of golf", "Is the patent open to challenge", "What app is best for budgeting", "What site is best for flights", "Did it work out for them in the end",
            "What did I miss in the meeting", "Show me what you've got", "What have you got for me", "What did you get me for Christmas", "What do you get when you mix blue and yellow", "How many did you get", "What are you getting for lunch", "What's new on Netflix", "What's new", "What's different about a Roth IRA", "Is this private equity", "Which tab is the best one"):
    go_to(SAFARI, NEWS)
    got = understood(one)
    check(f"not about her: {one}", not got or got[0] != "aware", got)

# ---------------------------------------------------------------- what she did, in words

for did, words in (
    (("url", "https://www.tradingview.com/chart/?symbol=NVDA"), "pulled up a chart of NVDA"),
    (("url", "https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5"), "pulled up a chart of MNQ"),
    (("url", "https://www.youtube.com/results?search_query=golf+tips"), "searched YouTube for \u201cgolf tips\u201d"),
    (("url", "https://www.google.com/search?q=krebs+cycle"), "searched Google for \u201ckrebs cycle\u201d"),
    (("url", "https://www.google.com/search?tbm=isch&q=golden+retriever"), "searched Google for \u201cgolden retriever\u201d"),
    (("url", "https://www.amazon.com/s?k=golf+shoes"), "searched Amazon for \u201cgolf shoes\u201d"),
    (("url", "https://www.youtube.com"), "opened YouTube"),
    (("url", "https://mail.google.com/mail/u/0/"), "opened Gmail"),
    (("url", "https://www.cnbc.com/"), "opened CNBC"),
    (("url", "https://www.google.com/maps/dir/?api=1&destination=Savannah"), "got directions to Savannah"),
    (("app", "Notes"), "opened Notes"),
    (("urls", ["https://www.cnbc.com", "https://www.youtube.com"]), "opened CNBC and YouTube"),
    (("folder", "Downloads"), "opened your Downloads folder"),
    (("volume", ("by", -1)), "turned it down"),
    (("volume", ("by", 1)), "turned it up"),
    (("note", "bring the wedges"), "made a note: \u201cbring the wedges\u201d"),
    (("browser", "new tab"), "opened a new tab"),
    (("scroll", ("down", 1)), "scrolled down"),
    (("steps", [("app", "Notes"), ("url", "https://www.youtube.com")]), "opened Notes, then opened YouTube"),
    (("something nobody has heard of", None), ""),
    (("press", ("Compose", "")), "pressed \u201cCompose\u201d"),
):
    check(f"in words: {did}", aware.in_words(did) == words, aware.in_words(did))

# ---------------------------------------------------------------- what she says

aware.LATELY.clear()
for what in ("did", "heard", "why", "worked", "today"):
    said = aware.reply(what, "")
    check(f"nothing yet: {what}", "nothing yet" in said.lower() or "haven't" in said.lower(), said)
aware.note("Pull up Nvidia", ("url", "https://www.tradingview.com/chart/?symbol=NVDA"))
go_to(SAFARI, NEWS)
check("what are you doing, right after", understood("What are you doing") == ("aware", ("did", "")), understood("What are you doing"))
check("what she did", aware.reply("did", "") == "You said \u201cPull up Nvidia\u201d, so I pulled up a chart of NVDA.", aware.reply("did", ""))
check("what she heard", aware.reply("heard", "") == "I heard \u201cPull up Nvidia\u201d.", aware.reply("heard", ""))
check("why", aware.reply("why", "").startswith("I heard \u201cPull up Nvidia\u201d, so I pulled up a chart of NVDA.") and "\u201cno\u201d" in aware.reply("why", ""), aware.reply("why", ""))
check("it worked", aware.reply("worked", "") == "Yes. I pulled up a chart of NVDA.", aware.reply("worked", ""))
aware.note("What's gamma exposure", None, "claude")
check("it went to Claude", "sent it to Claude" in aware.reply("did", "") and "gamma" in aware.reply("did", ""), aware.reply("did", ""))
check("and that's why", "sent it to Claude" in aware.reply("why", ""), aware.reply("why", ""))
aware.by_claude(("url", "https://mail.google.com/mail/u/0/"))
aware.by_claude(("press", ("Compose", "")))
check("what Claude did with her hands since", aware.reply("did", "").endswith("I sent it to Claude, and Claude opened Gmail, then pressed \u201cCompose\u201d."), aware.reply("did", ""))
aware.note("Click compose", ("press", ("compose", "")), "failed")
check("it didn't work", "didn't work" in aware.reply("did", "") and aware.reply("worked", "").startswith("No"), (aware.reply("did", ""), aware.reply("worked", "")))
aware.note("Do the thing with the stuff", ("something nobody has heard of", None))
check("she can't put it in words", aware.reply("did", "") == "You said \u201cDo the thing with the stuff\u201d, so I did.", aware.reply("did", ""))
listed = aware.reply("today", "")
check("everything so far, newest first", listed.index("stuff") < listed.index("compose") < listed.index("gamma") < listed.index("Nvidia") and "(Claude)" in listed and "(didn't work)" in listed, listed)
for number in range(30):
    aware.note(f"Search for number {number}", ("url", f"https://www.google.com/search?q=number+{number}"))
listed = aware.reply("today", "")
check("only as many as fit", len(listed.splitlines()) <= 10 and "number 29" in listed and "34" in listed, listed)
check("asking about it isn't something she did", not any("what did you" in one["said"].lower() for one in aware.LATELY))

# what goes along to Claude, so he knows what "those" are
aware.LATELY.clear()
go_to(SAFARI, NEWS)
check("nothing before it", aware.just_before("Which one of those is best for fast greens?") == "", aware.just_before("Which one of those is best for fast greens?"))
aware.note("Look up the best putters", ("url", "https://www.google.com/search?q=the+best+putters"))
said = aware.just_before("Which one of those is best for fast greens?")
check("what those are", said == "(Just before this I told Shannon \u201cLook up the best putters\u201d, and she searched Google for \u201cthe best putters\u201d.)", said)
for one in ("Explain gamma exposure", "What's the capital of France", "Write me a cover letter", "How do options expire"):
    check(f"makes sense on its own: {one}", aware.just_before(one) == "", aware.just_before(one))
for one in ("Why is that", "Is it worth it", "What about the other one", "And which is cheaper", "Are they any good", "Give me another one", "Tell me more"):
    check(f"doesn't: {one}", "best putters" in aware.just_before(one), aware.just_before(one))
go_to(CLAUDE)
check("talking to Claude, it's about what Claude said", aware.just_before("Why is that") == "", aware.just_before("Why is that"))
go_to(SAFARI, NEWS)
aware.note("Make a note that says the gate code is 4417", ("note", "The gate code is 4417"))
check("notes and texts stay between you and her", aware.just_before("Why is that") == "", aware.just_before("Why is that"))
aware.LATELY[-1].update(did=("url", "https://www.google.com/search?q=x"), when=time.time() - 400)
check("not from a while ago", aware.just_before("Why is that") == "", aware.just_before("Why is that"))
aware.LATELY.clear()

# how often she's right
aware.TIMES.write_text("".join(f"2026-12-2{day} 10:{minute:02}  f9be7635  mic 0.32  held 3.41  heard 1.10  did 0.50  url  (waited 0.25)\n" for day in (7, 8) for minute in range(20)), encoding="utf-8")
aware.MISSED.write_text("2026-12-20 09:00  went to Claude: Something old\n2026-12-28 10:01  click didn't work: Click compose Gmail\n2026-12-28 10:02  went to Claude: Type into subjects stocks\n2026-12-28 10:03  asked back: Open the\n"
                        "2026-12-28 10:04  Claude's answer never showed up (your question wasn't in the window, which had 0 pieces of text): \n", encoding="utf-8")
said = aware.reply("right", "")
check("how often she's right", "37 of your last 40" in said and "92%" in said, said)
said = aware.reply("wrong", "")
check("what she got wrong lately", "Click compose Gmail" in said and "Type into subjects stocks" in said and "never showed up" not in said and said.index("Type into") < said.index("Click compose"), said)
aware.MISSED.unlink()
check("nothing wrong lately", "nothing" in aware.reply("wrong", "").lower(), aware.reply("wrong", ""))
aware.TIMES.unlink()
check("nobody has said anything yet", "haven't" in aware.reply("right", ""), aware.reply("right", ""))

# what's in front
go_to(SAFARI, NEWS, "Stock market news for Dec. 29", "Safari")
check("what page this is", aware.reply("page", "") == "This is \u201cStock market news for Dec. 29\u201d, on CNBC.", aware.reply("page", ""))
check("what app this is", aware.reply("app", "") == "You're in Safari, on CNBC.", aware.reply("app", ""))
go_to("com.apple.Notes", "", "Golf ideas", "Notes")
check("an app", aware.reply("app", "") == "You're in Notes.", aware.reply("app", ""))
check("not a page", "Notes" in aware.reply("page", "") and "Golf ideas" in aware.reply("page", ""), aware.reply("page", ""))
aware.running, aware.tabs = lambda: ["Safari", "Spotify", "Claude"], lambda: [("https://www.youtube.com/watch?v=abc", "Golf swing"), ("https://www.cnbc.com/", "CNBC")]
check("it's open", aware.reply("open", "Spotify") == "Yes, Spotify is open.", aware.reply("open", "Spotify"))
check("it isn't", aware.reply("open", "Zoom") == "No, Zoom isn't open. Say \u201copen Zoom\u201d if you want it.", aware.reply("open", "Zoom"))
check("a site, in one of the tabs", aware.reply("open", "youtube") == "Yes, YouTube is open in a tab: \u201cGolf swing\u201d.", aware.reply("open", "youtube"))
check("a site that isn't", aware.reply("open", "gmail").startswith("No, Gmail isn't open."), aware.reply("open", "gmail"))
aware.running = lambda: None
check("she can't tell", "can't tell" in aware.reply("open", "Zoom"), aware.reply("open", "Zoom"))

# what she knows about you, and what's private
said = aware.reply("me", "")
check("what she knows about you, at the start", "nothing" in said.lower() or "yet" in said, said)
lessons.count(("url", "https://www.tradingview.com/chart/?symbol=NVDA"), "Pull up Nvidia")
lessons.count(("url", "https://www.tradingview.com/chart/?symbol=NVDA"), "Pull up Nvidia")
said = aware.reply("me", "")
check("and once you've used her", "Nvidia" in said and "this Mac" in said, said)
check("what she won't do", all(word in aware.reply("cannot", "") for word in ("buy", "send", "password")), aware.reply("cannot", ""))
check("what's private", all(word in aware.reply("private", "") for word in ("on this Mac", "hold the key", "Claude")), aware.reply("private", ""))
check("what's new", len(aware.reply("new", "").splitlines()) >= 4, aware.reply("new", ""))
import scripts
kept = {}
scripts.settings, scripts.remember = lambda: kept, lambda **more: kept.update(more)
check("after an update she says there's something new, once", aware.something_new() and not aware.something_new(), kept)
for did, says in {("spot", ("hours", "", 0)): "looked up the hours", ("spot", ("call", "", 0)): "got the call ready", ("spot", ("best", "rated", 0)): "compared the places", ("spot", ("has", "wi-fi", 0)): "wi-fi", ("spot", ("several", (("address", ""), ("open", "")), 0)): "looked that up"}.items():
    check(f"in her own words: {did}", says in aware.in_words(did), aware.in_words(did))
usual_new, aware.NEW = aware.NEW, ["Something else \u201copen Notes\u201d", *aware.NEW]
check("and again after the next one", aware.something_new() and not aware.something_new(), kept)
aware.NEW = usual_new
import asking
import following
import onward
import picking
import tabs
import re
import shortcuts
import videos
for one in aware.NEW:  # every example she gives has to work, in the order she gives them
    following.forget()
    go_to(SAFARI, "https://www.tradingview.com/chart/?symbol=NVDA", "NVDA 187.54 \u25b2 +1.2%")
    picking.PICKED.clear()
    for example in re.findall("\u201c([^\u201d]+)\u201d", one):
        up = next((page for words, page in {"how long is this video?": "https://www.youtube.com/watch?v=abc", "skip to the part about putting": "https://www.youtube.com/watch?v=abc", "how much is it?": "https://www.amazon.com/Odyssey-Putter/dp/B0DHSYMYKR", "who wrote this?": NEWS, "what are the ingredients?": "https://www.allrecipes.com/recipe/23600/worlds-best-lasagna/"}.items() if words == example), "")
        if up:
            go_to(SAFARI, up)
        did = understood(example)
        if did == ("tab", ("list", [], None)):  # these are the ones she'd have listed
            tabs.LISTED["tabs"] = [{"window": "1", "index": str(at), "current": at == 1, "address": address, "title": title} for at, (address, title) in enumerate((("https://www.tradingview.com/chart/?symbol=NVDA", "NVDA 187.54"), ("https://www.linkedin.com/feed/", "Feed | LinkedIn"), (NEWS, "Stocks rise"), ("https://www.espn.com/", "ESPN"), ("https://www.youtube.com/", "YouTube")), 1)]
        if did:
            following.did(example, did)
            onward.heard(example, did)
            picking.picked(did, controls.FRONT["page"])
            if did[0] == "url" and "google.com" in did[1]:  # that's what is up for the next one
                go_to(SAFARI, did[1])
        check(f"what's new, tried: {example}", did or example in ("no", "two") or videos.about_it(example), example)  # those two answer something she asked, and Claude gets the last kind
following.forget()
onward.ABOUT.clear()

# what's connected
aware.devices = lambda: {"on": True, "connected": ["Zach's AirPods Pro", "MX Master 3"]}
check("AirPods are connected", aware.reply("bluetooth", "airpods") == "Yes, Zach's AirPods Pro are connected.", aware.reply("bluetooth", "airpods"))
check("everything that is", "Zach's AirPods Pro and MX Master 3" in aware.reply("bluetooth", ""), aware.reply("bluetooth", ""))
aware.devices = lambda: {"on": True, "connected": []}
check("AirPods aren't", aware.reply("bluetooth", "airpods").startswith("No"), aware.reply("bluetooth", "airpods"))
check("on, with nothing connected", aware.reply("bluetooth", "") == "Bluetooth is on, and nothing's connected.", aware.reply("bluetooth", ""))
aware.devices = lambda: {"on": False, "connected": []}
check("it's off", "off" in aware.reply("bluetooth", "airpods") and "off" in aware.reply("bluetooth", ""), aware.reply("bluetooth", ""))
aware.devices = lambda: None
check("she can't see it", "can't" in aware.reply("bluetooth", ""), aware.reply("bluetooth", ""))
check("do not disturb is something macOS keeps to itself", "moon" in aware.reply("focus", ""), aware.reply("focus", ""))

print(f"{checked} checks on what she knows about herself and what's going on, {wrong} wrong")
sys.exit(1 if wrong else 0)
