"""What you can ask of the app in front of you: "next sheet" in Excel, "mute me" in Zoom, "list view" in Finder, "go to line 40" in VS Code.

Each line below is what you'd say and what it presses. Where a shortcut would only flip something, like your microphone, it goes by the name
in the app's menus or on its button instead, because that says which way it is now. Nothing in here sends, deletes or buys anything.
"""

import re
import time

import controls

THE = r"(?:(?:the|my|this|that|these|those|your|a|an) )?"
IT = r"(?:it|this|that|these|those|them)"
ADD = r"(?:add|insert|create|make|give me|put in|new)(?: me)?(?: a| an| another| one more)?(?: new)?"
SHOW = r"(?:show(?: me)?|switch(?: me)?(?: back)? to|change to|go to|give me|open|use|put it (?:in|on)|view (?:it )?(?:as|in|by)|make it)"
NEXT, BACK = r"(?:(?:go (?:to )?(?:the )?|show me the |the )?next|(?:go )?forward (?:a|one))", r"(?!(?:.* )?last one$)(?:(?:go (?:back )?(?:to )?(?:the )?|show me the |the )?(?:previous|last)|(?:go )?back (?:a|one))"  # "the last one" may be the one at the end
START_SHOW = rf"(?:start|begin|play|run|launch)(?: {THE.strip()})?(?:presentation|slide ?show|slides|presenting|deck|show)|(?:start|begin|play|run|launch) {THE}(?:presentation|slide ?show|slides|presenting|deck|show)|present(?: (?:{IT}|the (?:slides|deck)|my (?:slides|deck)|now))?|presentation mode"
END_SHOW = rf"(?:end|stop|exit|quit|close|leave|get out of) {THE}(?:presentation|slide ?show|presenting|show|presentation mode)"
ME = r"(?:me|myself|my (?:mic|microphone|audio|sound|line))"
MUTE, UNMUTE = rf"(?:mute|put) {ME}(?: on mute)?|go on mute|(?:turn|switch|shut) off my (?:mic|microphone)|turn my (?:mic|microphone) off|mute", rf"unmute(?: {ME})?|take me off mute|(?:turn|switch) on my (?:mic|microphone)|turn my (?:mic|microphone) (?:back )?on"
NO_CAMERA, CAMERA = r"(?:turn|switch|shut) off my (?:camera|video)|(?:stop|hide|kill) my (?:camera|video)|turn my (?:camera|video) off|(?:camera|video) off", r"(?:turn|switch) (?:back )?on my (?:camera|video)|(?:start|show) my (?:camera|video)|turn my (?:camera|video) (?:back )?on|(?:camera|video) on"
SHARE, NO_SHARE = r"share (?:my|the|this) screen|start (?:screen )?sharing(?: my screen)?|present my screen", r"stop (?:screen )?sharing(?: my screen)?|unshare my screen|end (?:the )?screen share"
HAND, NO_HAND = r"(?:raise|put up) my hand|raise hand|put my hand up", r"(?:lower|put down) my hand|lower hand|put my hand down"
LEAVE = r"(?:leave|end|hang up|get (?:me )?out of|exit) (?:the |this |my )?(?:meeting|call)|hang up"
HERE = r"(?:this|here|(?:this|the|my) (?:document|doc|page|file|pdf|sheet|spreadsheet|note|notes|deck|book|paper|code))"
ELSEWHERE = r"(?!(?:me|out|my|some|a|an|google|youtube|amazon|online|on|if|when|where|who|how|what)\b)(?!.*\b(?:near|nearest|closest|best|cheap|cheapest|flights?|hotels?|restaurants?|places?|directions|tickets|recipes?|videos?|pictures?|photos?|songs?|news|weather|online|on (?:amazon|youtube|google|ebay|spotify|reddit|the web|the internet|safari)|at (?:walmart|target|costco|best buy))\b)"
WORDS = r"(?!(?:the|all|every|each|any|out|and|or|that|which|for|in|of|similar\w*|differences?|instructions?|examples?|ways|errors?|bugs?|mistakes?|typos?|problems?|issues?|jokes?)\b)(?!.*\b(?:and|or)\b)\S+(?: \S+){0,2}"  # a word or three. More than that is a question
FIND = rf"(?:(?:find|search for|look for) (?P<x>{ELSEWHERE}{WORDS}) in {HERE}|search (?:in )?{HERE} for (?P<y>.+)|find the (?:word|phrase|words) (?P<z>{WORDS})|find (?P<z2>{ELSEWHERE}{WORDS}))"


FROM_THE_TOP = r"(?:start|play|present|begin|show)(?: \w+){0,3} from the (?:beginning|start|top|first slide)"
FROM_HERE = r"(?:start|play|present|begin|show)(?: \w+){0,3} from (?:here|this (?:slide|one)|the current slide)"
MONEY, PERCENT = rf"(?:make|format|turn|show) {IT} (?:as |in |into )?(?:a |an )?(?:dollars?|currency|money)", rf"(?:make|format|turn|show) {IT} (?:as |in |into )?(?:a |an )?(?:percent(?:age)?s?)"
A_CELL = r"(?:go|jump|take me|get me) to (?:cell )?(?P<x>[a-z]{1,3} ?(?:\d+|NUMBER))"
PICK = r"(?:select|highlight|grab|pick)"
PLAIN = rf"(?:clear|remove|get rid of|strip) (?:all )?(?:the )?formatting(?: (?:from|on) {IT})?"
ON_TO = r"(?:(?:switch|change|go|get|put it)(?: back)? (?:to|into|in)|back to|turn on|use|enter|open)"
SEE = r"(?:(?:go|take me|get me|switch|jump)(?: back)? to|show(?: me)?|open(?: up)?|pull up|bring up|see|let me see|what's in|what is in)"


def day_week_month(day, week, month, today, on, back):
    """The same for every calendar: what shows a day, a week, a month and today, and what goes on and back."""
    way = rf"(?:(?:{SHOW}|see|pull up|give me|(?:change|switch|set|make) (?:it|this)(?: back)?(?: to)?|zoom out to|just show me) )?(?:the |my |this |one |a )?(?:(?:whole|full|entire) )?"
    return [
        (rf"{way}(?:day(?: view)?|daily view)|show me (?:just )?(?:the|one) day", day), (rf"{way}(?:week(?: view)?|weekly view)", week), (rf"{way}(?:month(?: view)?|monthly view)", month),
        (r"(?:go (?:back )?to |jump to |show me |back to )?today", today),
        (rf"{NEXT} week", f"{week} {on}"), (rf"{BACK} week", f"{week} {back}"), (rf"{NEXT} month", f"{month} {on}"), (rf"{BACK} month", f"{month} {back}"), (rf"{NEXT} day|(?:go to )?tomorrow", f"{day} {on}"), (rf"{BACK} day|(?:go to )?yesterday", f"{day} {back}"),
    ]


def turn(on, off, already):
    """A menu command or button that's only there when it isn't that way yet. off is what it says once it is."""
    return {"menu": on, "otherwise": off, "already": already}


APPS = {  # the app: (its code or its page, [(what you'd say, what to press)])
    "Keynote": (r"com\.apple\.iWork\.Keynote", [
        (START_SHOW, "command+option+p"), (END_SHOW, "escape"), (rf"{ADD} slide", "command+shift+n"), (rf"duplicate {THE}slide", "command+d"), (rf"(?:rehearse|practice)(?: {THE}(?:slideshow|presentation|deck|slides))?", {"menu": "rehearse slideshow"}),
    ]),
    "PowerPoint": (r"com\.microsoft\.Powerpoint", [
        (FROM_HERE, "command+enter"), (FROM_THE_TOP, "command+shift+enter"), (START_SHOW, "command+shift+enter"), (END_SHOW, "escape"), (rf"{ADD} slide", "command+shift+n"), (rf"duplicate {THE}slide", "command+shift+d"),
    ]),
    "Google Slides": (r"docs\.google\.com/presentation", [
        (FROM_HERE, "command+enter"), (FROM_THE_TOP, "command+shift+enter"), (START_SHOW, {"button": "start slideshow|slideshow|present"}), (END_SHOW, "escape"), (rf"{ADD} slide", "control+m"), (rf"duplicate {THE}slide", "command+d"), (rf"{ADD} comment", "command+option+m"), (rf"{ADD} link|link {IT}", "command+k"),
        (rf"(?:{SEE} |close |hide )?{THE}speaker notes", "command+option+shift+s"), (PLAIN, "command+\\"), (FIND, "command+f {x}"),
    ]),
    "Excel": (r"com\.microsoft\.Excel", [
        (rf"{NEXT} (?:sheet|worksheet)", "option+right"), (rf"{BACK} (?:sheet|worksheet)", "option+left"), (rf"{ADD} row", {"menu": "rows", "in": "insert"}), (rf"{ADD} column", {"menu": "columns", "in": "insert"}),
        (rf"auto ?sum(?: {IT})?|(?:sum|add up|total)(?: up)? (?:{IT}|{THE}(?:column|row|numbers|cells))", "command+shift+t"), (A_CELL, "control+g {cell} enter"),
        (rf"(?:{ADD}|turn on|put on) filters?|filter {IT}", "command+shift+f"), (rf"freeze {THE}(?:top|first) row", {"menu": "freeze top row"}), (rf"freeze {THE}first column", {"menu": "freeze first column"}), (r"unfreeze (?:it|the (?:panes|rows?|columns?))", {"menu": "unfreeze panes"}),
        (MONEY, "control+shift+4"), (PERCENT, "control+shift+5"), (rf"{PICK} {THE}(?:whole |entire )?column", "control+space"), (rf"{PICK} {THE}(?:whole |entire )?row", "shift+space"), (r"(?:fill|copy (?:it|this|that)) down", "control+d"), (r"(?:fill|copy (?:it|this|that)) (?:right|across)", "control+r"),
        (rf"(?:make|create|insert) (?:a |me a )?chart(?: (?:of|from|out of) {IT})?", {"menu": "recommended charts"}), (rf"wrap {THE}text", {"button": "wrap text"}), (FIND, "command+f {x}"),
    ]),
    "Numbers": (r"com\.apple\.iWork\.Numbers", [
        (rf"{NEXT} sheet", "command+shift+]"), (rf"{BACK} sheet", "command+shift+["), (rf"{ADD} row", {"menu": "add row below"}), (rf"{ADD} column", {"menu": "add column after"}), (rf"{ADD} comment", "command+shift+k"), (FIND, "command+f {x}"),
    ]),
    "Google Sheets": (r"docs\.google\.com/spreadsheets", [
        (rf"{NEXT} (?:sheet|worksheet)", "option+down"), (rf"{BACK} (?:sheet|worksheet)", "option+up"), (rf"{ADD} (?:sheet|worksheet)", {"button": "add sheet"}), (rf"{ADD} comment", "command+option+m"),
        (rf"(?:insert|put in)(?: a| an| another| one more)?(?: new)? row|{ADD} row (?:above|before|over|on top)(?: (?:of )?{IT})?", "control+option+i r r"), (rf"{ADD} row(?: (?:below|under|underneath|after|beneath)(?: {IT})?)?", "control+option+i r b"),
        (rf"{ADD} column (?:to the right|on the right|right|after)(?: (?:of )?{IT})?", "control+option+i c o"), (rf"{ADD} column(?: (?:to the left|on the left|left|before)(?: (?:of )?{IT})?)?", "control+option+i c c"),
        (A_CELL, "control+g {cell} enter"), (MONEY, "control+shift+4"), (PERCENT, "control+shift+5"), (rf"(?:make|format|turn|show) {IT} (?:as |in |into )?(?:a |an )?dates?", "control+shift+3"),
        (rf"{PICK} {THE}(?:whole |entire )?column", "control+space"), (rf"{PICK} {THE}(?:whole |entire )?row", "shift+space"), (rf"hide {THE}row", "command+option+9"), (rf"hide {THE}column", "command+option+0"), (rf"unhide {THE}rows?", "command+shift+9"), (rf"unhide {THE}columns?", "command+shift+0"),
        (r"(?:fill|copy (?:it|this|that)) down", "command+d"), (r"(?:fill|copy (?:it|this|that)) (?:right|across)", "command+r"), (PLAIN, "command+\\"), (r"(?:open )?find and replace", "command+shift+h"), (FIND, "command+f {x}"),
    ]),
    "Google Docs": (r"docs\.google\.com/document", [
        (rf"{ADD} comment|comment on {IT}", "command+option+m"), (r"(?:show me )?(?:the )?word count|how many words(?: is this| are there| is it)?", "command+shift+c"), (rf"{ADD} link|link {IT}", "command+k"), (r"(?:open )?find and replace", "command+shift+h"),
        (rf"(?:{ADD} )?page break", "command+enter"), (rf"{ADD} foot ?note", "command+option+f"), (rf"(?:{ON_TO} )?(?:the )?suggest(?:ing|ions?)(?: mode)?", "command+option+shift+x"), (rf"(?:{ON_TO} )?(?:the )?edit(?:ing)? mode|(?:turn off|stop) (?:the )?suggest(?:ing|ions)(?: mode)?", "command+option+shift+z"),
        (rf"(?:{ON_TO} )?(?:the )?view(?:ing)? mode", "command+option+shift+c"), (PLAIN, "command+\\"), (FIND, "command+f {x}"),
    ]),
    "Word": (r"com\.microsoft\.Word", [
        (rf"{ADD} comment|comment on {IT}", "command+option+a"), (rf"double space(?: {IT}| the (?:page|paragraph|document))?", "command+2"), (rf"single space(?: {IT}| the (?:page|paragraph|document))?", "command+1"), (rf"(?:{ADD} )?page break", "command+enter"),
        (r"(?:show me )?(?:the )?word count|how many words(?: is this| are there| is it)?", {"menu": "word count"}), (rf"{ADD} link|link {IT}", "command+k"), (FIND, "command+f {x}"),
    ]),
    "Pages": (r"com\.apple\.iWork\.Pages", [
        (rf"{ADD} comment|comment on {IT}", "command+shift+k"), (r"(?:show me )?(?:the )?word count|how many words(?: is this| are there| is it)?", {"menu": "show word count"}), (rf"(?:{ADD} )?page break", {"menu": "page break"}), (FIND, "command+f {x}"),
    ]),
    "Finder": (r"com\.apple\.finder", [
        *[(rf"(?:{SHOW} )?(?:{IT} )?(?:(?:the |in )?{shape} ?view|(?:as|in) (?:an? )?{shape})", way) for shape, way in (("(?:icons?|grid)", "command+1"), ("list", "command+2"), ("columns?", "command+3"), ("gallery", "command+4"))],
        (r"(?:go |take me |get me |jump )?back(?: (?:a|one) (?:folder|level))?|(?:the )?previous folder", "command+["), (r"(?:go |take me )?forward(?: (?:a|one) (?:folder|level))?", "command+]"),
        (rf"{ADD} folder(?: here)?", "command+shift+n"), (r"go up(?: (?:a|one) (?:folder|level))?|up (?:a|one) (?:folder|level)|(?:the )?(?:parent|enclosing) folder", "command+up"), (rf"{SHOW} (?:the )?hidden files|hide (?:the )?hidden files", "command+shift+."),
        (rf"(?:get|show(?: me)?)(?: {THE.strip()})? ?info(?: (?:on|for|about) {IT})?|how big is {IT}", "command+i"), (rf"quick ?look(?: at {IT})?|preview {IT}", "space"), (rf"duplicate(?: {IT}| the (?:file|folder))?", "command+d"), (rf"rename(?: {IT}| the (?:file|folder))?", "enter"), (rf"(?:compress|zip)(?: up)? (?:{IT}|the (?:file|folder)s?)", {"menu": "compress", "starts": True}),
        *[(rf"(?:sort|arrange|order|organize)(?: {IT}| the files| everything)? by (?:the )?{said}", {"menu": menu, "in": "sort by"}) for said, menu in (("name", "name"), ("(?:kind|type)", "kind"), ("(?:date|date modified|newest|latest|last modified)", "date modified"), ("(?:date created|when (?:it was|they were) (?:made|created))", "date created"), ("size", "size"))],
        (rf"(?:open|{SHOW}|go to) {THE}applications(?: folder)?", "command+shift+a"), (rf"(?:open|{SHOW}|go to) {THE}utilities(?: folder)?", "command+shift+u"), (rf"(?:open|{SHOW}|go to) {THE}home folder", "command+shift+h"), (rf"(?:open|{SHOW}|go to) (?:{THE}recents|recent files)", "command+shift+f"), (rf"(?:open|{SHOW}|go to) airdrop", "command+shift+r"),
        (rf"(?:open |{ADD} )(?:finder )?window|new (?:finder )?window", "command+n"), (rf"{SHOW} (?:the )?preview(?: pane)?", "command+shift+p"), (rf"{SHOW} (?:the )?path(?: bar)?", {"menu": "show path bar"}),
    ]),
    "Calendar": (r"com\.apple\.iCal", [*day_week_month("command+1", "command+2", "command+3", "command+t", "command+right", "command+left"), (rf"(?:{SHOW} )?(?:the |my )?year(?: view)?", "command+4")]),
    "Google Calendar": (r"calendar\.google\.com", [*day_week_month("d", "w", "m", "t", "n", "p"), (rf"(?:(?:{SHOW}|give me|(?:change|switch|set|make) (?:it|this)(?: to)?|zoom out to) )?(?:the |my |this )?(?:(?:whole|full|entire) )?year(?: view)?", "y"), (rf"(?:{SHOW} )?(?:the |my |a )?(?:schedule|agenda|list)(?: view)?", "a")]),
    "Photos": (r"com\.apple\.Photos", [
        (rf"{NEXT} (?:photo|picture|pic|one|image)|next", "right"), (rf"{BACK} (?:photo|picture|pic|one|image)|previous", "left"), (rf"(?:favorite|like|heart) (?:{IT}|{THE}(?:photo|picture|one))", "."), (rf"rotate (?:{IT}|{THE}(?:photo|picture))", "command+r"),
    ]),
    "Preview": (r"com\.apple\.Preview", [
        (rf"{NEXT} page", "page_down"), (rf"{BACK} page", "page_up"), (r"(?:(?:go|jump|skip|take me) to )?page (?:number )?(?P<x>\d+|NUMBER)", "command+option+g {number} enter"), (rf"rotate (?:{IT}|{THE}page)(?: right)?", "command+r"), (rf"rotate (?:{IT}|{THE}page) left", "command+l"),
        (rf"highlight (?:{IT}|{THE}(?:text|selection|part|line|sentence))", "control+command+h"), (rf"underline (?:{IT}|{THE}(?:text|selection|part|line|sentence))", "control+command+u"),
        (rf"{SHOW} (?:the )?thumbnails", "command+option+2"), (r"(?:hide|close) (?:the )?(?:thumbnails|sidebar)", "command+option+1"), (r"(?:make it )?(?:fit|zoom to fit)(?: (?:the|to the|my) (?:screen|window))?", "command+9"), (rf"(?:mark (?:{IT}|{THE}page) up|markup|show (?:the )?markup(?: tools)?)", "command+shift+a"), (FIND, "command+f {x}"),
    ]),
    "Notes": (r"com\.apple\.Notes", [
        (rf"(?:find|search) (?:in )?my notes for (?P<w>.+)|(?:find|open|pull up) (?:the|my) notes? (?:about|on|called) (?P<v>.+)|{FIND}", "command+option+f {x}"), (rf"pin {THE}note", turn("pin note", "unpin note", "That one's pinned already.")), (rf"unpin {THE}note", turn("unpin note", "pin note", "It isn't pinned.")),
        (rf"(?:check|tick|cross|mark) {IT} off|check off {IT}|mark {IT} (?:as )?done", "command+shift+u"),
    ]),
    "Mail": (r"com\.apple\.mail$", [
        (rf"reply(?: to {IT}| to (?:him|her|them|the (?:email|message)))?", "command+r"), (r"reply(?: to)? (?:all|everyone|everybody)", "command+shift+r"), (rf"forward(?: {IT}| the (?:email|message))?", "command+shift+f"), (rf"archive(?: {IT}| the (?:email|message))?", "control+command+a"),
        (rf"{NEXT} (?:e-?mail|message|one)", "down"), (rf"{BACK} (?:e-?mail|message|one)", "up"), (rf"flag(?: {IT}| the (?:email|message))?", "command+shift+l"), (rf"(?:{ADD}|write|start|compose)(?: a| an)?(?: new)? ?(?:e-?mail|message)|compose", "command+n"),
        (r"(?:check|get)(?: for)?(?: my)?(?: new)? (?:e-?mail|mail|messages)|any new (?:e-?mail|mail)", "command+shift+n"),
        (rf"mark {THE}(?:(?:it|this|that|one|email|message) )?(?:as )?unread", turn("as unread", "as read", "It's marked unread already.")), (rf"mark {THE}(?:(?:it|this|that|one|email|message) )?(?:as )?read", turn("as read", "as unread", "It's marked read already.")),
    ]),
    "Messages": (r"com\.apple\.MobileSMS", [
        (rf"{NEXT} (?:conversation|chat|thread|person|one)", "control+tab"), (rf"{BACK} (?:conversation|chat|thread|person|one)", "control+shift+tab"), (rf"(?:{ADD}|write|start|compose|send)(?: a| an)?(?: new)? ?(?:message|text|conversation|chat)|compose", "command+n"),
        (rf"(?:{SEE} )?{THE}unread (?:messages|texts|ones|conversations|chats)", "control+command+4"), (rf"{SEE} (?:all )?{THE}(?:messages|texts|conversations|chats)", "control+command+1"), (r"reply(?: to (?:it|this|that|them|him|her|the last (?:one|text|message)))?", "command+r"),
        (rf"(?:find|search for|look for) (?P<x>{ELSEWHERE}{WORDS}) in {THE}(?:messages|texts)|search {THE}(?:messages|texts) for (?P<y>.+)", "command+f {x}"),
    ]),
    "Spotify": (r"com\.spotify\.client", [
        (rf"(?:{SEE} )?{THE}{page}", keys) for page, keys in ((r"(?:whole )?(?:library|collection)", "option+shift+0"), (r"play ?lists", "option+shift+1"), (r"podcasts", "option+shift+2"), (r"artists", "option+shift+3"), (r"albums", "option+shift+4"), (r"audio ?books", "option+shift+5"), (r"(?:queue|up next)", "option+shift+q"),
                                                              (r"liked songs(?: play ?list| page)?", "option+shift+s"), (r"(?:made for (?:you|me)|daily mix(?:es)?|mixes)(?: page)?", "option+shift+m"), (r"new (?:releases|music|albums)(?: page)?", "option+shift+n"), (r"(?:top|music|song|spotify) charts(?: page)?", "option+shift+c"), (r"(?:home|home ?page|front page)", "option+shift+h"))
    ] + [(r"go home", "option+shift+h")]),
    "VS Code": (r"com\.microsoft\.VSCode|com\.todesktop\.\w+|com\.vscodium", [
        (rf"(?:open|show|hide|close|toggle)(?: me)? {THE}terminal", "control+`"), (r"save (?:all|everything|all (?:of )?(?:them|(?:the|my) files))", "command+option+s"), (r"(?:go|jump|take me) to line (?:number )?(?P<x>\d+|NUMBER)|line (?P<y>\d+|NUMBER)", "control+g {number} enter"),
        (r"(?:find|search)(?: for)? (?P<x>.+?) (?:everywhere|in (?:all )?(?:the |my )?files|in the (?:project|whole project|folder))|search everywhere for (?P<y>.+)", "command+shift+f {x}"), (r"(?:find|search)(?: in)?(?: all)?(?: my| the)? (?:files|everywhere)", "command+shift+f"),
        (rf"(?:un)?comment(?: {IT})?(?: out)?(?: (?:line|block))?", "command+/"), (rf"(?:open|show|hide|close|toggle)(?: me)? {THE}side ?bar", "command+b"), (rf"close (?:{IT}|{THE}(?:file|tab|editor))", "command+w"), (rf"{NEXT} (?:file|editor)", "control+tab"), (rf"{BACK} (?:file|editor)", "control+shift+tab"),
        (rf"format (?:{IT}|{THE}(?:file|document|code))", "option+shift+f"), (rf"(?:open |show (?:me )?)?{THE}command palette", "command+shift+p"), (r"(?:open|go to) a file|quick open", "command+p"), (rf"split (?:{IT}|{THE}(?:editor|screen|view))", "command+\\"), (rf"{ADD} file", "command+n"), (FIND, "command+f {x}"),
    ]),
    "Zoom": (r"us\.zoom\.xos", [
        (UNMUTE, turn("unmute audio", "mute audio", "Your microphone's on already.")), (MUTE, turn("mute audio", "unmute audio", "You're muted already.")), (NO_CAMERA, turn("stop video", "start video", "Your camera's off already.")), (CAMERA, turn("start video", "stop video", "Your camera's on already.")),
        (NO_SHARE, turn("stop share", "start share", "You aren't sharing.")), (SHARE, turn("start share", "stop share", "You're sharing already.")), (HAND, turn("raise hand", "lower hand", "Your hand's up already.")), (NO_HAND, turn("lower hand", "raise hand", "Your hand's down already.")),
        (r"(?:open|show)(?: me)? (?:the )?chat", "command+shift+h"), (r"(?:show (?:me )?)?(?:the )?participants|who(?:'s| is) (?:here|on|in (?:the|this) (?:meeting|call))", "command+u"), (LEAVE, "command+w"),
    ]),
    "Google Meet": (r"meet\.google\.com/\w", [
        (UNMUTE, {"button": "turn on microphone", "otherwise": "turn off microphone", "already": "Your microphone's on already."}), (MUTE, {"button": "turn off microphone", "otherwise": "turn on microphone", "already": "You're muted already."}),
        (NO_CAMERA, {"button": "turn off camera", "otherwise": "turn on camera", "already": "Your camera's off already."}), (CAMERA, {"button": "turn on camera", "otherwise": "turn off camera", "already": "Your camera's on already."}),
        (NO_SHARE, {"button": "stop presenting|stop sharing"}), (SHARE, {"button": "present now|share screen"}), (HAND, {"button": "raise hand", "otherwise": "lower hand", "already": "Your hand's up already."}), (NO_HAND, {"button": "lower hand", "otherwise": "raise hand", "already": "Your hand's down already."}),
        (r"(?:open|show)(?: me)? (?:the )?chat", {"button": "chat with everyone"}), (r"(?:show (?:me )?)?(?:the )?(?:participants|people)|who(?:'s| is) (?:here|on|in (?:the|this) (?:meeting|call))", {"button": "people|show everyone"}), (LEAVE, {"button": "leave call"}),
    ]),
}
READY = {name: (re.compile(where, re.I), [(re.compile(said.replace("NUMBER", controls.NUMBER), re.I), steps) for said, steps in does]) for name, (where, does) in APPS.items()}
AROUND = re.compile(r"^(?:(?:ok|okay|now|then|and|please|can you|could you|just|go ahead and|let's|alright|so|hey)[\s,]+)+|[\s,]+(?:please|for me|real quick|now|thanks|thank you)$", re.I)


def here(place):
    """The app or site in front of you, if it's one of these."""
    app, page = place.get("app") or "", place.get("page") or ""
    if controls.NO_TYPING.search(app):
        return ""
    return next((name for name, (where, _) in READY.items() if where.search(page if "/" in APPS[name][0] or "google" in APPS[name][0] else app)), "")


def in_steps(way, x=""):
    """"command+option+g {number} enter" -> [["g", "command", "option"], "5", ["enter"]]."""
    if isinstance(way, dict):
        return [dict(way)]
    steps = []
    for part in way.split(" "):
        if part in ("{x}", "{number}", "{cell}"):
            found = controls.number(x) if part == "{number}" and not x.isdigit() else None
            if part == "{cell}":
                letters, digits = re.match(r"([a-z]{1,3}) ?(.+)", x, re.I).groups()
                x = letters.upper() + (digits if digits.isdigit() else f"{controls.number(digits):.0f}")
            steps.append(f"{found:.0f}" if found else x)
        else:
            *held, key = part.split("+")
            steps.append([key.replace("_", " "), *held])
    return steps


ALSO_CALLED = {"Microsoft Excel": "Excel", "Microsoft Word": "Word", "Microsoft PowerPoint": "PowerPoint", "Visual Studio Code": "VS Code", "Cursor": "VS Code", "zoom.us": "Zoom"}


def after(step):
    """The app or site that will be in front of you once this is done: ("app", "Microsoft Excel") -> "Excel"."""
    kind, value = step
    if kind == "app":
        name = ALSO_CALLED.get(value, value)
        return name if name in READY and "google" not in APPS[name][0] else ""
    if kind == "folder":
        return "Finder"
    return here({"app": "com.apple.Safari", "page": f"{value}/"}) if kind == "url" else ""


def parse(text, place, name=""):
    """("in app", (the app, what you asked for, what to press)), or None when that app has nothing by that name. name: the app, when it isn't in front yet."""
    name = name or here(place)
    if not name:
        return None
    said, before = re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!"), None
    while before != said:
        before, said = said, AROUND.sub("", said).strip(" ,.?!")
    for way, steps in READY[name][1]:
        match = way.fullmatch(said)
        if match:
            has = match.groupdict()
            return "in app", (name, said[:1].upper() + said[1:], in_steps(steps, next((words for words in has.values() if words), "")))
    return None


def menu_command(found, names, step):
    """The first menu command that's really there under one of these names."""
    import buttons

    where = buttons.tidy(step.get("in", ""))
    for name in map(buttons.tidy, names):
        for item in found:
            is_it = buttons.tidy(item.name)
            if (is_it == name or step.get("starts") and is_it.startswith(f"{name} ")) and where in buttons.tidy(item.menu):
                return item
    return None


def button(found, names):
    """The same for a button. Every word has to be there: "Turn on microphone" isn't "turn off microphone"."""
    import buttons

    for name in map(buttons.tidy, names):
        for thing in found:
            if thing.role in buttons.PRESS and f"{buttons.tidy(thing.name)} ".startswith(f"{name} "):
                return thing
    return None


def by_name(name, step, place):
    """Chooses a menu command or presses a button. When it isn't there because it's that way already, it says so and leaves it."""
    import buttons
    import mac
    import screen

    app = screen.ready(place)
    if app is None:
        return False
    names, other = (step.get("menu") or step["button"]).split("|"), [step["otherwise"]] if step.get("otherwise") else []
    if "menu" in step:
        found = buttons.menus(app, deep=True)
        item = menu_command(found, names, step)
        if item:
            return screen.use_menu(item, place)
        already = other and menu_command(found, other, {})
    else:
        found = buttons.things(app)
        thing = button(found, names)
        if thing:
            return screen.fine_to_press(app, thing, place) and buttons.press(thing)
        already = other and button(found, other)
    if already:
        mac.tell(step["already"])
        return True
    mac.tell(f"I don't see \u201c{names[0]}\u201d {'in ' + name + chr(8217) + 's menus' if 'menu' in step else 'on this page'} right now.")
    return False


def do(what):
    """Presses it, once it's sure that app is still the one in front of you."""
    import buttons
    import mac

    name, _, steps = what
    place = mac.front()
    if here(place) != name:
        mac.tell(f"That one's for {name}, and it isn't in front of you.")
        return False
    if mac.private(place):
        mac.tell(mac.private(place))
        return False
    for number, step in enumerate(steps):
        if isinstance(step, dict):
            if not by_name(name, step, place):
                return False
        elif isinstance(step, str):
            time.sleep(0.25)  # the box it goes in has to open first
            mac.paste(step)
        else:
            key, *held = step
            if not number and not held and key != "escape" and mac.typing_in(place)[0] in buttons.FIELDS:
                mac.tell("You're typing somewhere, so that would land in your words. Click outside the box and say it again.")
                return False
            if not mac.press(key, *held):
                return False
            time.sleep(0.05 if len(steps) == 1 else 0.15)
    return True


DOES = {"in app": do}
