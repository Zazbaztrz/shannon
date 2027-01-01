"""Everything Shannon knows by name. Add your own lines anywhere, then restart Shannon.

Write names in lower case without punctuation, and "&" as "and": "s and p", "mcdonalds".
"""

# Speech hints: words the speech model should expect to hear.
HINTS = (
    "Shannon, Claude, Safari, TradingView, thinkorswim, Topstep, S&P 500, Nasdaq, Dow, VIX, "
    "E-mini, ES, NQ, MES, MNQ, MCL, MGC, SPY, QQQ, Nvidia, Palantir, IonQ, Schwab, ETF, YouTube, Gmail, GitHub"
)

# Mishearings: "what it hears" (a regular expression) -> "what you mean".
FIXES = {
    r"\bthe brace (?=(?:play|plays|playing|game|games|score|win|won|lose|lost|schedule|roster|highlights)\b)": "the Braves ", r"\b(?:the )?(?:painters?'?s?|pan theirs|pantera'?s?|panter'?s?) (?=(?:score|game|schedule|roster|highlights)\b)": "the Panthers ",
    r"(?<=blackrock )(?:ETS|ETA|EFTs?|ETFS)\b|(?<=vanguard )(?:ETS|ETA|EFTs?|ETFS)\b|(?<=ishares )(?:ETS|ETA|EFTs?|ETFS)\b|(?<=schwab )(?:ETS|ETA|EFTs?|ETFS)\b|(?<=buffer )(?:ETS|ETA|EFTs?|ETFS)\b|(?<=dividend )(?:ETS|ETA|EFTs?|ETFS)\b|(?<=leveraged )(?:ETS|ETA|EFTs?|ETFS)\b|(?<=sector )(?:ETS|ETA|EFTs?|ETFS)\b": "ETFs",
    r"^(look) up (?=for (?:a|an|the|some|somewhere)\b)": r"\1 ", r"^(look up) for (?=(?-i:[A-Z]))(?!Ban|Bon)": r"\1 ",
    r"(?<=yeti )tumblr\b|(?<=stanley )tumblr\b|(?<=insulated )tumblr\b|(?<=steel )tumblr\b|(?<=ounce )tumblr\b|(?<=coffee )tumblr\b": "tumbler", r"\bcreating (?=(?:gummies|powder|monohydrate|supplements?|capsules?|pills)\b)": "creatine ",
    r"\brang(?:er?|ing) (?:finders?|definers?|binders?)\b": "rangefinder", r"\b(?:hooker|hoker|poker|polka|hocus|oka|hoke a) (?=(?:running |walking |hiking )?(?:shoes?|sneakers?|cliftons?|bondis?|boots?)\b)": "Hoka ",
    r"\b(?:dice (?:and|in|on)|dicing|dye son|die son) (?:a )?(?=(?:cordless )?(?:vacuums?|vacuum cleaner|fans?|airwrap|air wrap|hair ?dryers?|purifier|v ?\d+)\b)": "Dyson ", r"\b(?:doctor|dr\.?),? but (?:till|tell|tail|tall)\b": "Dr. Patel",
    r"((?:when|what (?:time|day))(?:'s| is| does| do| did| are)?(?: the)?(?: next)?) (?:SPY|S\.?P\.?Y\.?|CA|C\.A\.|C-A|CPA|CPR|CBI|C\.?P\.?A\.?|C P I|see pee eye|sea pie)[.,]? (?=(?:come out|comes out|coming out|released?|drops?|report|print|number|data|reading)\b)": r"\1 CPI ",
    r"((?:is|are|how's|how is|check) my) (?:mat|mack|max|map) (?=(?:charging|charged|plugged in|hot|overheating|slow|updated|up to date|battery)\b)": r"\1 Mac ", r"(?:drink|shrunk|shrinks?|string) (?=(?:this|the|my) window\b)": "shrink ",
    r"(?:tie|tied|tight|tile|title) charts?(?= (?:for|at|in|near)\b)": "tide chart", r"low (?:5|five|fi|phi|fye|fight|fly) (?=(?:beats?|music|hip|mix|radio|songs?|playlist)\b)": "lo-fi ",
    r"(?:the )?posts? (?:and|in|&) (?:curry(?: her)?|courier|currier|korea|career|carrier)\b": "the Post and Courier", r"(?<=compare )fort(?= (?:and|to|with|versus|vs)\b)": "Ford", r"(?<=chart of )fort\b": "Ford", r"(?<=chart for )fort\b": "Ford",
    r"to morrow": "tomorrow", r"(?<!day )to[ -]night": "tonight", r"(?<!day )(?<!from day )to day(?! to)": "today",
    r"(?<=skip )(\w+) sounds?(?=\W*$)": r"\1 songs", r"(?<=search )you ?(?:too|two|2|to|tubes?)(?= (?:for|before|four|and|to) )": "YouTube", r"(search (?:you ?tube|google|amazon|spotify|safari|reddit|netflix|ebay|walmart|target)) (?:before|four|fore|fur|fer|fore)(?= [a-z])": r"\1 for",
    r"some jizz\b": "some jazz", r"li[vtd]\w{0,3}j\w{0,3}'?s music": "live jazz music", r"box scar(?:ed|e|f)?": "box score", r"good,? good(?= (?:golf|videos?|channel|episodes?|vlogs?|boys|guys|merch)\b)": "Good Good",  # the golf channel
    r"get meaty (?:times?|tons?)": "get me tee times", r"(?<=me )(?:t-? ?tons?|tee-?tons?|titans|t-? ?times|teat times)(?= (?:near|at|for|in|around|on)\b)": "tee times",
    r"chat ?(?:gp|g p|gbt|gpd|gtp|cpt|jpt|duty|g p t|gee pee tee)(?: ?(?:t|tea|tee))?": "ChatGPT", r"(?:c ?(?:&|and|n|in|an)|scene|seen|sien) ?b[.,]? ?(?:c|see|sea)(?=\W|$)": "CNBC",
    r"(?:we|he|she|i|they|you)(?:'ve|'d|'re|'s)? opened (?=(?:the|that) (?:last )?tab (?:i|we|you) (?:just )?closed)": "Reopen ", r"turn (?:and|in|an|the|your) (?=do not disturb\b)": "turn on ", r"go back to pages(?=\W*$)": "go back 2 pages",
    r"mak(?:e|ing) (?:a |an )?no(?:te)?[\s,-]+(?:cold|cult|call(?! (?:the|my|a|an|me|him|her|them|us|mom|dad|back|about)\b|\w+ (?:at|about|back|tomorrow|today|tonight|on|before|after|when)\b)|called|colt|culled) ?(?=\w)": "Make a note called ",
    r"(?<=pull up a )(?:chaff|chard|shark|charge|sharp|chalk) (?=(?:of|for) )": "chart ", r"(?<=pull up the )(?:chaff|chard|shark|charge|sharp|chalk) (?=(?:of|for) )": "chart ",
    r"^to tailor(?=,? subject\b)": "To Taylor", r"^(?:put |the |but |let )tailor (?:in|and|on|into) the (?=recipients?\b)": "Put Taylor in the ",
    r"^open (?:up )?(?=(?:the |some |any )?news (?:about|for|from)\b)": "Pull up ",
    r"^clos(?:est|e is|es|e the|e his) (?:town|tab|tap|tan|ten|tad)(?=\W*$)": "Close this tab", r"(?<=refresh )(?:the|this) (?:stage|sage|beige|cage|pays)(?=\W*$)": "this page",
    r"(?:gummy|gum|gumma|gamba|gama|gammy|comma|gemma) (?=exposure\b)": "gamma ", r"buffer (?:eighty|18|80|eighteen|eat|a t|eight?y?) ?(?:left|elf|f|of)\b": "buffer ETF",
    r"per cent": "percent", r"p\.? ?s\.? (?:five|5)": "PS5", r"out door(s?)": r"outdoor\1", r"(?<=\d,) (?=\d{3}\b)": "",
    r"(?:jamail|gemail|g-mail|jee mail|gmale)": "Gmail",
    r"(?:findy'?s|fin ?vi[sz]|fin vis+|finvids?|fin whiz|fen viz)": "finviz",
    r"^(?:we)?(?:wind|whined|wined|wine)(?: it)?(?: back)? (?=(?:a )?(?:\d+|five|ten|fifteen|twenty|thirty|forty-?five|sixty|few|couple|one|two|three) ?(?:of )?(?:seconds?|secs?|minutes?)\b)": "Rewind ",
    r"^(?:at|add|exit|hit|eggs) it,? (?=(?:the )?full ?screen\b)": "Exit ",
    r"close up (?=(?:all|both|every|the other|the rest)\b.*\btabs?\b)": "close out ",
    r"show me to (?=(?:all )?(?:of )?my\b)": "show me ",
    r"^bind,? (?=(?:a|an|the|me|some)\b)": "Find ",
    r"(?:thick|quick|clique|kick|clip) compose\b": "click compose",
    r"(?<=click compose )(?:and|an|on|at) (?=gmail\b)": "in ",
    r"^was (?=(?:\$?\d|(?:a|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety) (?:hundred|thousand|million|percent)\b|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\b)[\w\s.,$%-]*\b(?:divided by|times|multiplied by|plus|minus|percent of)\b)": "What's ",
    r"^(?:boys|paws|pauz|pahs|pos|pows)(?=\W*$)": "Pause",
    r"^(?:joe|shoe|so|sho|chaud),? claude,? (?=my screen\b)": "Show Claude ",
    r"\b(?:deep|dee|de)[ -]wave\b(?! (?:radio|therapy|heat))": "D-Wave",
    r"((?:make|create|start|add)(?: me)? (?:a |another )(?:new )?(?:list|folder|note|doc|document|playlist)),? call (?!(?:the|my|a|an|me|him|her|them|us|mom|dad|back|about)\b|\w+ (?:at|about|back|tomorrow|today|tonight|on|before|after|when)\b)(?=\w)": r"\1 called ",
    r"^(?:then|sent|sand|sin|spend|set) a (?=(?:text|message|imessage) to\b)": "Send a ",
    r"^(?:roll(?:ed)?|role) (?:to|too|2) (?:dice|die)\b": "Roll two dice",
    r"\b(?:your|yer|ear|you're|years?) to[ -]date\b": "year to date",
    r"(?<=chart of the )(?:arrow|yuro|eurow?|year ?o)\b": "euro",
    r"(?:an? )?min[ -]?(?:queue|cue|kew|q)": "MNQ",
    r"(?:E-?Z ?n ?Q|E-S-N-Q|ES ?NQ|easy ?NQ|E-?Z,? ?NQ)": "ES, NQ",
    r"(?<=pull up )for (?=charts\b)": "four ",
    r"black[ -]?(?:school|skull|shoal|shole|scholl|soul|sholl|jewel|shoulder|hole|shul|shawl)(?:'?e?s|s')?'? (?=(?:assumptions?|model|formula|equation|pricing|price|math|framework|world|options?|delta|gamma|greeks?|implied|vol)\b)": "Black-Scholes ",
    r"buff(?:er|ery|rey|ry|a|e)[ -]?(?:hairs|hands|heads|ears|eats|ets|e\.? ?t\.? ?f\.? ?s|he tee effs|etiefs|e-?tfs)": "buffer ETFs",
    r"(?:howie|howy|howee|howe|how ie|how e) test": "Howey test",
    r"wiki[, ]+p\.? ?d\.? ?f\b\.?,?|wicked ?pedia|wiki pedia|wiki ?pdia|wick a pedia": "Wikipedia",
    r"(?<=play )((?:some |the |a |that )?)(?:jack|zack|zac|sack|zach) (?:brian|bryan|bryant|brine)": r"\1Zach Bryan",
    r"^(?:look at|look|hook|cook|took|brook|booked) (?:a )?table for(?= (?:\d|two|three|four|five|six|seven|eight|nine|ten)\b)": "Book a table for",
    r"((?:look(?:ing)? for|find(?: me)?|book|get(?: me)?|check(?: for)?|search for|are there|show me|any)(?: the| some| a| any)?) (?:tetons|teetimes|tee-times|tea times|tea-times|teatimes|t times|t-times|tee tines|tetanus)(?= (?:at|for|in|near|on|this|tomorrow|today|under)\b)": r"\1 tee times",
    r"(?:trad(?:e|es|er|ing)|training|treading) ?-?(?:in )?views?": "TradingView",
    r"(?:think|thinker|thinkers) ?-?(?:or)? ?-?swim": "thinkorswim",
    r"(?<!the )tops? ?-?steps?": "Topstep",
    r"S and P": "S&P",
    r"S ?& ?P ?-?(?:500|(?:5|five) hundred)": "S&P 500",
    r"(?<!&)(?<!& )(?:\w+ (?:and|&) )?P ?-?500": "S&P 500",
    r"Nasdaq-?100": "Nasdaq 100",
    r"Russell?-?2000": "Russell 2000",
    r"(?:S\.? ?P\.?|S&B|S and B|SMP|SNP) ?(?:500|five hundred)": "S&P 500",
    r"nas ?da[qck]s?|nazdaq": "Nasdaq",
    r"(?:in ?vidia|en ?vidia|nvidea|n-?vidia)": "Nvidia",
    r"pal[ae]nt[ie]er|palantier|pallantir": "Palantir",
    r"(?:ion|iron|ian|eon|aeon|eye ?-?on|i ?-?on|a ?-?on|ayan|ionic)[\s,\-]*(?:in|and|on|an|n|the)?[\s,\-]*(?:q|cue|queue|kew|hue|cube)(?![&'\w])": "IonQ",
    r"(?:and|an|in|n\.?|en|a) ?-?vid(?:eo|ia|dia|i|ie|dy|die)(?: is)?(?=(?: the(?:ir)?|'s)? (?:earnings|stock|shares|chart|price)\b)": "Nvidia",
    r"Mr\.? ?Bee?(?:a?st|s|f|ts)?": "MrBeast",
    r"(?:loon(?:e?y|ie)|lune?y|looming|lunar) ?-?(?:tunes?|toons?)|(?:learning|leaning|lonely) (?:tunes?|toons?)(?=\W+cartoons?)": "Looney Tunes",
    r"\s+dot\s+com": ".com",
    r"\s+dot\s+org": ".org",
    r"\s+dot\s+gov": ".gov",
    r"\s+dot\s+edu": ".edu",
    r"you tube": "YouTube",
    r"series-?(\d{1,2})": r"Series \1",
    r"M ?(?:&|and|N\.?) ?Q": "MNQ",
    r"(?<=now )(?:un|em|m|um|and) ?seal|(?<=chart of )(?:un|em|m|um|and) ?seal": "MCL",
    r"as (?:a )?(?:ddf|bdf|pds|tdf|pdff|ptf)": "as PDF",
    r"turn-?off(?= (?:the|my|it|that|dark|light|captions|subtitles|sound|volume)\b)": "turn off",
    r"turn-?on(?= (?:the|my|it|that|dark|light|captions|subtitles|sound|volume)\b)": "turn on",
    r"back-?up(?= (?:\d+|a few|a couple|ten|five|fifteen|twenty|thirty)\b)": "back up",
    r"git ?hub": "GitHub",
    r"g ?-?mail": "Gmail",
    r"linked ?in": "LinkedIn",
    r"tick ?tock": "TikTok",
    r"SPY[.,]?\s(?:why|y)|S\.?\s?[BP]\.?,?\s?(?:why|y)": "SPY",
    r"(?:and|in|en|an) ?(?:video|vidia|viddie|vidya)(?= (?:on|in) tradingview)": "Nvidia",
    r"(?<=pull up )(?:and|in|en|an) ?(?:video|vidia|viddie|vidya)(?! (?:of|about|on (?!the\b|a\b|tradingview)|for|with|from))": "Nvidia",
    r"(?<=pull up )(?:and|in|en|an) ?(?:video|vidia|viddie|vidya)(?='s)": "Nvidia",
    r"tea[ \-]?times": "tee times",
    r"\b(a|the|me|some|at) tea[ \-]?time(?= (?:at|for|on|in)\b)": r"\1 tee time",
    r"^((?:find|book|get) me) (?:at|the|to) (?=tee time)": r"\1 a ",
    r"^(?:nude|nute|newt|moot|mewed) (?=(?:it|this|that) (?:and|then)\b)": "Mute ",
    r"^(?:word|what|world|were) ?time is (?=in [A-Z])": "What time is it ",
    r"^buy (?=news\b)": "find ",
    r"^house (?=(?:the )?(?:traffic|weather|market)\b)": "how's ",
    r"(?:the space|this space|this play|the splay|displays) settings": "display settings",
    r"N\.?A\.?S\.? ?100": "Nasdaq 100",
}

# What short commands turn into when their first word is cut off or misheard: "plus the other tabs", "mix tab", "in the screen".
# Only tried when nothing else fits, and never while you're in Claude. The words that go to Claude aren't changed.
MENDS = {
    r"^(?:let'?s|what'?s|was|whiz|wiz|since|sins?)(?: and| in| an)? ?(?:conceal|unseal|exhale|ceal|seal) ?(?:it|at|late|ate|eight)?(?P<t> right now| now| today)?$": r"What's MCL at\g<t>",  # "what's em see ell at"
    r"^(?:let|what'?s|was)(?: a| the)? ?(?:them in|men and|mink|min|em and|m and) ?(?:cuet|cute|kuit|q it|q at|cue it|queue it|you at|you it|you)(?P<t> right now| now| today)?$": r"What's MNQ at\g<t>",
    r"\b(?:an? |the )?(?:mink ?[uq]|mink(?:ie|y|ey)|min ?q|mincue|main ?q)(?= (?:hits?|gets? to|goes|reaches|drops|falls|breaks|crosses|touches|is at|trades)\b.*\d)": "MNQ",
    r"^(?:and|then|but) you (?=\w)": "can you ",
    r"^but (?=(?:my|the|it|this|that)\b)": "put ",
    r"^but on (?=.{2,40}\b(?:podcast|songs?|music|show|video|playlist|album|radio|channel|game)$)": "put on ",
    r"^(?:to|told|tell|so|shell|shown|shoal|shove|sure) me,? (?:the )?(?:vix|vax|vex|vx|v x|v i x|vics|vicks|fix|x)$": "Show me the VIX",
    r"^(?:to|told|shell|shown|shoal|shove) me,? (?=(?:the|a|my|some) (?:(?:\w+ ){0,3}(?:charts?|graphs?|weather|news|price|options)\b|nasdaq|dow|s ?&|s and p))": "show me ",
    r"^(?:\w+ )?chat ?gpt$|^b?o(?:pe|p)i?n ?chat ?gpt$": "Open ChatGPT",
    r"^(?:call|hall|coal|cole|paul|car) (?:dead|ded|dab|did)$": "Call dad",
    r"^you (?=remind me\b)": "",
    r"\b(next|previous|last|new|close|the|this|that|other|first|second|third|youtube|open) (?:tap|tad|tub|tablet)(s?)\b": r"\1 tab\2",
    r"^(?:mix|necks|nex|text|nick's|neck's|nest) (?=(?:tab|tap|video|song|page|one)$)": "next ",
    r"^(?:in|and|then|did|them|dem|dip) the (?=(?:screen|brightness|display)$)": "dim the ",
    r"^(?:writer|raider|righter|rider|bride her|bright her|biter)$": "brighter",
    r"^(?:nude|newt|moot|mewt|meute|mood|moved|new)$": "mute",
    r"^(?:on|and|an|in|um|un|i'm|on the) ?-?(?:mute|mewt|newt|moot)$": "unmute",
    r"^(?:wind|re-?wined|read wine|we wind|the wind|rewrite|rewind it back)$": "rewind",
    r"^(?:paws|pose|pas|boss|pass|cause|pores|pours|pulse|clause|pods|haus|pause it|pawns)$": "pause",
    r"^(?:clothes|claus|klaus|cloze|clothe|blows|glows|cloths|closed|crows|chose) (?=\w)": "close ",
    r"^(?:plus|those) (?=(?:the|this|that|all|my)\b.*\btabs?$)": "close ",
    r"^(?:stroll|roll|school|scrolled|squirrel|scrawl|crawl|skull|scrub|scroll,|script) (?=(?:up|down|to|all|back|a|slowly|on)\b)": "scroll ",
    r"^(?:quick|lick|clip|flick|cook|clicked|clique|kick|cliff) (?=(?:on )?(?:the )?(?:first|second|third|fourth|fifth|last|next|top)\b)": "click ",
    r"^(?:hi|height|hyde|high|heidi|hired|had|hat|hid|hey) (?=(?:this|the|that|numbers|everything)\b)": "hide ",
    r"^(?:which|swish|twitch|witch) (?=(?:tabs?|apps?|windows?|to|back)\b)": "switch ",
    r"^(?:scoop|skipped|ship|skit|skips|kip|script|sip) (?=(?:the|this|that|ad|it|ahead|\d+|to)\b)": "skip ",
    r"^(?:soon|zoomed|doom|room|zone|assume|june|zo) (?=(?:in|out)$)": "zoom ",
    r"^(?:pull|fool|false|foul|for|phone) (?:screen|green|scream)$": "full screen",
    r"^(?:hansel|cancer|council|counsel|handsel|cancels) (?=(?:my|the|that|all|this|those)\b)": "Cancel ",
    r"^(?:re|the|free|be|we|reef|read) ?-?(?:fresh|flash)$": "refresh",
    r"^(?:and|on|an|undue|undo it) ?-?(?:do|due|dew|do it)$": "undo",
    r"^(?:term|burn|torn|churn|tern|turned) (?=(?:it|the|up|down|on|off|that|this|my)\b)": "turn ",
    r"^(?:pull|go|roll) back (?=\d)": "go back ",
    r"^(?:was|once|watch|what|wants) (?=\d)": "what's ",
}

# Short commands to check against the sound of what you said, when the speech model comes up with something else: "skatepad" for "skip ad". 0 stands for any number.
HEARD_LIKE = """pause|pause it|pause the video|pause the music|stop playing|stop the music|stop the video|keep playing|play music|play the next song|go back a song|sound on|sound off|volume at 0|volume at 0 percent|page down|page up|new window|scroll the page|unpause|unpause it|play|play it|play the video|resume|mute|mute it|unmute|unmute it|turn it up|turn it down|turn it up a little|turn it down a little|volume up|volume down|
louder|quieter|a little louder|a little quieter|next song|previous song|skip|skip it|skip this song|skip the ad|skip ad|skip this ad|skip 0 seconds|skip ahead 0 seconds|go back 0 seconds|rewind 0 seconds|rewind|fast forward|fast forward 0 seconds|
next video|previous video|start over|start it over|start the video over|full screen|make it full screen|exit full screen|turn on captions|turn off captions|captions on|captions off|speed it up|slow it down|normal speed|play some music|
scroll down|scroll up|scroll down a little|scroll up a little|scroll down a lot|scroll to the top|scroll to the bottom|go to the top|go to the bottom|keep scrolling|stop scrolling|scroll slowly|
go back|go forward|go back a page|refresh|refresh the page|reload|reload the page|zoom in|zoom out|find on this page|bookmark this|bookmark this page|copy the link|print this|save this page|
next tab|previous tab|last tab|first tab|new tab|open a new tab|close this tab|close the tab|close that tab|close the other tabs|close all my tabs|reopen the last tab|reopen that tab|reopen the tab i just closed|go to the first tab|go to the second tab|go to the last tab|go back to the last tab|
click the first one|click the second one|click the third one|click the last one|click the first link|click the first video|click the second video|click the first result|play the first one|play the second one|play the third one|play the first video|play the second video|open the first one|open the second one|
click subscribe|click settings|click the search bar|click play|click next|click sign in|click search|click save|show numbers|hide numbers|
brighter|dimmer|dim the screen|make the screen brighter|dark mode|light mode|turn off dark mode|turn on dark mode|take a screenshot|lock my screen|show my desktop|
hide this|hide this app|hide everything|minimize this|minimize this window|maximize this|maximize this window|close this window|put it on the left|put it on the right|move it to the left|move it to the right|make it bigger|make it smaller|switch apps|quit this app|close this app|
select all|copy that|copy this|paste|paste it here|paste that|undo|undo that|redo|new line|new paragraph|press enter|press tab|press escape|press space|delete that|start dictation|stop dictation|end dictation|new note|paste it into notes|paste that in notes|
read this page to me|read this to me|read it to me|read that out loud|read me the headlines|read me the results|read me claude's answer|stop reading|like this video|volume 0|set the volume to 0|turn it down to 0|turn it up to 0|
set a timer for 0 minutes|set a timer for 0 seconds|cancel the timer|pause the timer|how much time is left|what time is it|what's the date|what day is it|what song is this|what's playing|hows my battery|battery|
open my downloads|open the latest screenshot|open settings|make it the daily|make it the hourly|make it the weekly|make it a 0 minute chart|now make it the hourly|now make it the daily|run a checkup|stop listening"""

MY_EMAIL = "https://mail.google.com"  # what "pull up my email" opens

# Markets: name -> TradingView symbol.
MARKETS = {
    # Indexes
    "s and p 500": "SP:SPX", "s and p": "SP:SPX", "spx": "SP:SPX", "standard and poors": "SP:SPX",
    "the market": "SP:SPX", "stock market": "SP:SPX",
    "nasdaq": "NASDAQ:NDX", "nas": "NASDAQ:NDX", "nas 100": "NASDAQ:NDX", "nas100": "NASDAQ:NDX", "us 30": "TVC:DJI", "us30": "TVC:DJI", "spx 500": "SP:SPX", "nasdaq 100": "NASDAQ:NDX", "ndx": "NASDAQ:NDX", "nasdaq composite": "NASDAQ:IXIC",
    "dow": "TVC:DJI", "dow jones": "TVC:DJI", "dow 30": "TVC:DJI", "dow industrials": "TVC:DJI",
    "russell": "TVC:RUT", "russell 2000": "TVC:RUT", "small caps": "TVC:RUT",
    "vix": "TVC:VIX", "vicks": "TVC:VIX", "volatility index": "TVC:VIX", "fear index": "TVC:VIX",
    "nikkei": "TVC:NI225", "ftse": "TVC:UKX", "footsie": "TVC:UKX", "dax": "XETR:DAX", "hang seng": "HSI:HSI",
    # Futures
    "es": "CME_MINI:ES1!", "e mini": "CME_MINI:ES1!", "emini": "CME_MINI:ES1!", "mes": "CME_MINI:MES1!",
    **{f"{micro}{mini}{name}": f"{'CBOT' if name.startswith('dow') else 'CME'}_MINI:{ticker}1!" for mini in ("e mini ", "emini ", "mini ") for micro, one in (("", 0), ("micro ", 1)) for name, ticker in (
        (name, pair[one]) for names, pair in ((("s and p", "s and p 500"), ("ES", "MES")), (("nasdaq", "nasdaq 100"), ("NQ", "MNQ")), (("dow", "dow jones"), ("YM", "MYM")), (("russell", "russell 2000"), ("RTY", "M2K"))) for name in names)},
    "micro s and p": "CME_MINI:MES1!", "micro s and p 500": "CME_MINI:MES1!", "micro nasdaq": "CME_MINI:MNQ1!", "micro dow": "CBOT_MINI:MYM1!", "micro russell": "CME_MINI:M2K1!", "e minis": "CME_MINI:ES1!", "emini s": "CME_MINI:ES1!",
    "nq": "CME_MINI:NQ1!", "mnq": "CME_MINI:MNQ1!", "ym": "CBOT_MINI:YM1!", "mym": "CBOT_MINI:MYM1!",
    "rty": "CME_MINI:RTY1!", "m2k": "CME_MINI:M2K1!",
    "cl": "NYMEX:CL1!", "mcl": "NYMEX:MCL1!", "micro crude": "NYMEX:MCL1!", "micro crude oil": "NYMEX:MCL1!",
    "micro oil": "NYMEX:MCL1!", "gc": "COMEX:GC1!", "mgc": "COMEX_MINI:MGC1!",
    "si": "COMEX:SI1!", "sil": "COMEX_MINI:SIL1!", "ng": "NYMEX:NG1!", "hg": "COMEX:HG1!", "zn": "CBOT:ZN1!",
    "zb": "CBOT:ZB1!", "zf": "CBOT:ZF1!", "zt": "CBOT:ZT1!", "zc": "CBOT:ZC1!", "zw": "CBOT:ZW1!", "zs": "CBOT:ZS1!",
    "6e": "CME:6E1!", "6j": "CME:6J1!", "6b": "CME:6B1!", "mbt": "CME:MBT1!",
    "corn": "CBOT:ZC1!", "wheat": "CBOT:ZW1!", "soybeans": "CBOT:ZS1!", "live cattle": "CME:LE1!",
    "lumber": "CME:LBR1!", "coffee": "ICEUS:KC1!", "cocoa": "ICEUS:CC1!", "sugar": "ICEUS:SB1!",
    "natural gas": "NYMEX:NG1!", "nat gas": "NYMEX:NG1!", "copper": "COMEX:HG1!", "platinum": "NYMEX:PL1!",
    # Commodities, dollar and rates
    "gold": "TVC:GOLD", "silver": "TVC:SILVER", "oil": "TVC:USOIL", "crude": "TVC:USOIL", "crude oil": "TVC:USOIL",
    "wti": "TVC:USOIL", "brent": "TVC:UKOIL",
    "dollar": "TVC:DXY", "dollar index": "TVC:DXY", "dxy": "TVC:DXY",
    "10 year": "TVC:US10Y", "ten year": "TVC:US10Y", "10 year treasury": "TVC:US10Y", "10 year yield": "TVC:US10Y",
    "2 year": "TVC:US02Y", "two year": "TVC:US02Y", "5 year": "TVC:US05Y", "five year": "TVC:US05Y",
    "30 year": "TVC:US30Y", "thirty year": "TVC:US30Y",
    # Crypto
    "bitcoin": "COINBASE:BTCUSD", "btc": "COINBASE:BTCUSD", "ethereum": "COINBASE:ETHUSD", "ether": "COINBASE:ETHUSD",
    "eth": "COINBASE:ETHUSD", "solana": "COINBASE:SOLUSD", "xrp": "COINBASE:XRPUSD", "ripple": "COINBASE:XRPUSD",
    "dogecoin": "COINBASE:DOGEUSD", "doge": "COINBASE:DOGEUSD", "cardano": "COINBASE:ADAUSD",
    "litecoin": "COINBASE:LTCUSD", "chainlink": "COINBASE:LINKUSD", "avalanche": "COINBASE:AVAXUSD",
    # Currencies
    "euro": "FX:EURUSD", "euro dollar": "FX:EURUSD", "pound": "FX:GBPUSD", "british pound": "FX:GBPUSD",
    "yen": "FX:USDJPY", "dollar yen": "FX:USDJPY", "canadian dollar": "FX:USDCAD", "aussie dollar": "FX:AUDUSD",
    "swiss franc": "FX:USDCHF",
    # Funds
    "spy": "SPY", "spyder": "SPY", "spider": "SPY", "spdr": "SPY", "qqq": "QQQ", "triple q": "QQQ", "triple qs": "QQQ",
    "the qs": "QQQ", "the cues": "QQQ", "iwm": "IWM", "voo": "VOO", "vti": "VTI", "dia": "DIA",
    "tqqq": "TQQQ", "sqqq": "SQQQ", "arkk": "ARKK", "ark": "ARKK", "schd": "SCHD", "jepi": "JEPI",
    "semiconductors": "SMH", "semis": "SMH", "soxl": "SOXL", "soxs": "SOXS", "bonds": "TLT", "tlt": "TLT",
    "junk bonds": "HYG", "tech sector": "XLK", "financials": "XLF", "energy sector": "XLE", "utilities": "XLU",
    "homebuilders": "XHB", "regional banks": "KRE", "gold miners": "GDX", "bitcoin etf": "IBIT",
}

# Economic data
MARKETS.update({
    "inflation": "ECONOMICS:USIRYY", "inflation rate": "ECONOMICS:USIRYY", "cpi": "ECONOMICS:USCPI",
    "unemployment": "ECONOMICS:USUR", "unemployment rate": "ECONOMICS:USUR", "gdp": "ECONOMICS:USGDP",
    "interest rates": "ECONOMICS:USINTR", "fed funds rate": "ECONOMICS:USINTR", "mortgage rates": "FRED:MORTGAGE30US",
})

# Market names that mean something else as well, so they need "a chart of", or a chart in front of you.
OTHER_THINGS_TOO = set("""1 ounce gold|1 oz gold|one ounce gold|aluminium|aluminum|ark|avalanche|bean oil|beans|bonk|cattle|class 3 milk|class iii milk|cocoa|coffee|corn|cosmos|cosmos atom|cotton|ether|financials|footsie|frozen orange juice|gasoline|heating oil|hogs|
homebuilders|internet computer|iron ore|lean hogs|live cattle|feeder cattle|loonie|lumber|lumens|near protocol|oats|orange juice|pepe|polygon|pork|ripple|rough rice|shekel|skew|soy beans|soybeans|soybean oil|soy oil|soy meal|soybean meal|spider|spyder|stellar|sugar|
sui|the ten|transports|tron|unleaded|unleaded gas|utilities|vicks|wheat|milk futures|render token|the market|stock market|the housing market|housing market|es|si|cl|gc|hg|ng|nas|dia|beans|uniswap""".replace("\n", "").split("|"))
WITH_THE = set("""1 year|2 year|3 year|5 year|7 year|10 year|20 year|30 year|one year|two year|three year|five year|seven year|ten year|twenty year|thirty year|aussie|dollar|euro|kiwi|lira|move index|peso|pound|ruble|rupee|yen|yuan|the franc|dow|tick index""".replace("\n", "").split("|"))  # "the dollar" is a market, "a dollar" isn't
NOT_TO_OWN = set("gold silver copper platinum palladium bitcoin ethereum dogecoin doge crude oil bonds".split()) | {"crude oil", "natural gas", "nat gas", "one ounce gold"}  # "I want gold" isn't asking for a chart

# Everything else a trader asks for, one market a line: TradingView symbol, then its names.
MORE_MARKETS = """
NYMEX:HO1!|heating oil
NYMEX:RB1!|gasoline,rbob,gasoline futures,unleaded gas,unleaded
NYMEX:PA1!|palladium
NYMEX:MNG1!|micro natural gas,micro nat gas,mng,micro henry hub
QM1!|mini crude,mini crude oil,mini oil,qm
QG1!|mini natural gas,mini nat gas,qg
COMEX_MINI:MHG1!|micro copper,mhg
COMEX:ALI1!|aluminum,aluminium
1OZ1!|one ounce gold,1 ounce gold,1 oz gold
SGX:FEF1!|iron ore
CME:HE1!|lean hogs,hogs,pork
CME:GF1!|feeder cattle
CME:LE1!|cattle
CME:DC1!|milk futures,class 3 milk,class iii milk
CBOT:ZL1!|soybean oil,soy oil,bean oil
CBOT:ZM1!|soybean meal,soy meal
CBOT:ZS1!|beans,soy beans
CBOT:ZO1!|oats
CBOT:ZR1!|rough rice,rice futures
CBOT:KE1!|kansas wheat,kc wheat,hard red wheat
MZC1!|micro corn
MZW1!|micro wheat
MZS1!|micro soybeans
ICEUS:CT1!|cotton
ICEUS:OJ1!|orange juice,oj futures,frozen orange juice
CBOT:TN1!|ultra 10 year,ultra ten year,ultra 10
CBOT:UB1!|ultra bond,ultra bonds,ultra bond futures
CBOT:ZQ1!|fed funds futures,fed fund futures
CME:SR31!|sofr futures,3 month sofr
CBOT_MINI:10Y1!|micro 10 year,micro ten year,micro 10 year yield
CME:6A1!|6a
CME:6C1!|6c
CME:6S1!|6s
CME:6N1!|6n
CME:6M1!|6m
CME:M6E1!|micro euro,m6e
CME:M6B1!|micro pound,m6b
CME:M6A1!|micro aussie,m6a
CME:MET1!|micro ether,micro ethereum
CME:MSL1!|micro solana
CME:MXP1!|micro xrp
CME:NKD1!|nikkei futures,nkd
CBOE:VX1!|vix futures,vx futures,vx1
CBOE:VVIX|vvix,vix of vix,volatility of volatility
CBOE:VIX9D|9 day vix,nine day vix,vix9d
CBOE:VIX3M|3 month vix,three month vix,vix3m
CBOE:VXN|vxn,nasdaq vix,nasdaq volatility
CBOE:OVX|ovx,oil vix,oil volatility
CBOE:GVZ|gvz,gold vix,gold volatility
CBOE:SKEW|skew,skew index
TVC:MOVE|move index,bond volatility,bond vix,treasury volatility
USI:PCC|put call ratio,put to call ratio,put call,puts to calls
USI:PCCE|equity put call ratio,stock put call ratio
USI:ADD|advance decline,advance decline line,advancers and decliners,ad line,market breadth
USI:TICK|nyse tick,the tick,tick index
USI:TRIN|trin,arms index
USI:VOLD|vold,up down volume,up volume down volume
TVC:US01MY|1 month treasury,one month treasury,1 month yield,1 month t bill,one month t bill,1 month treasury yield,1 month treasury note,1 month treasury bond,1 month treasury bond yield,1 month treasury note yield,one month treasury yield,one month treasury note,one month treasury bond,one month treasury bond yield,one month treasury note yield
TVC:US03MY|3 month treasury,three month treasury,3 month yield,three month yield,3 month t bill,three month t bill,3 month bill,t bills,treasury bills,3 month treasury yield,3 month treasury note,3 month treasury bond,3 month treasury bond yield,3 month treasury note yield,three month treasury yield,three month treasury note,three month treasury bond,three month treasury bond yield,three month treasury note yield
TVC:US06MY|6 month treasury,six month treasury,6 month yield,six month yield,6 month t bill,six month t bill,6 month treasury yield,6 month treasury note,6 month treasury bond,6 month treasury bond yield,6 month treasury note yield,six month treasury yield,six month treasury note,six month treasury bond,six month treasury bond yield,six month treasury note yield
TVC:US01Y|1 year,one year,1 year treasury,1 year yield,one year yield,one year treasury,1 year treasury yield,1 year treasury note,1 year treasury bond,1 year treasury bond yield,1 year treasury note yield,one year treasury yield,one year treasury note,one year treasury bond,one year treasury bond yield,one year treasury note yield
TVC:US02Y|2 year treasury,2 year yield,2 year note,two year yield,two year treasury,two year note,2 year treasury yield,2 year treasury note,2 year treasury bond,2 year treasury bond yield,2 year treasury note yield,two year treasury yield,two year treasury note,two year treasury bond,two year treasury bond yield,two year treasury note yield
TVC:US03Y|3 year,three year,3 year treasury,3 year yield,three year yield,three year treasury,3 year treasury yield,3 year treasury note,3 year treasury bond,3 year treasury bond yield,3 year treasury note yield,three year treasury yield,three year treasury note,three year treasury bond,three year treasury bond yield,three year treasury note yield
TVC:US05Y|5 year treasury,5 year yield,5 year note,five year yield,five year treasury,five year note,5 year treasury yield,5 year treasury note,5 year treasury bond,5 year treasury bond yield,5 year treasury note yield,five year treasury yield,five year treasury note,five year treasury bond,five year treasury bond yield,five year treasury note yield
TVC:US07Y|7 year,seven year,7 year treasury,7 year yield,seven year yield,seven year treasury,7 year treasury yield,7 year treasury note,7 year treasury bond,7 year treasury bond yield,7 year treasury note yield,seven year treasury yield,seven year treasury note,seven year treasury bond,seven year treasury bond yield,seven year treasury note yield
TVC:US10Y|10 year note,ten year note,ten year yield,ten year treasury,treasury yields,bond yields,the ten,treasuries,ten year treasury yield,ten year treasury note,ten year treasury bond,ten year treasury bond yield,ten year treasury note yield,10 year treasury yield,10 year treasury note,10 year treasury bond,10 year treasury bond yield,10 year bond yield,ten year bond yield
TVC:US20Y|20 year,twenty year,20 year treasury,20 year yield,20 year bond,twenty year yield,twenty year treasury,20 year treasury yield,20 year treasury note,20 year treasury bond,20 year treasury bond yield,20 year treasury note yield,twenty year treasury yield,twenty year treasury note,twenty year treasury bond,twenty year treasury bond yield,twenty year treasury note yield
TVC:US30Y|30 year treasury,30 year yield,30 year bond,long bond,thirty year yield,thirty year treasury,thirty year bond,30 year treasury yield,30 year treasury note,30 year treasury bond,30 year treasury bond yield,30 year treasury note yield,thirty year treasury yield,thirty year treasury note,thirty year treasury bond,thirty year treasury bond yield,thirty year treasury note yield
TVC:JP10Y|japanese 10 year,japan 10 year,japanese government bonds,jgbs
TVC:DE10Y|german 10 year,bunds,german bunds,the bund
TVC:GB10Y|uk 10 year,gilts,british 10 year
FRED:T10Y2Y|yield curve,twos tens,2s 10s,2s10s,twos and tens,ten two spread,10 2 spread,10 year 2 year spread
FRED:T10Y3M|3 month 10 year spread,10 year 3 month spread,3m10y
FRED:T10YIE|breakevens,10 year breakeven,ten year breakeven,inflation expectations,breakeven inflation
FRED:DFII10|real yields,real rates,10 year tips,ten year tips,10 year real yield
FRED:BAMLH0A0HYM2|credit spreads,high yield spreads,junk bond spreads,credit spread
FRED:NFCI|financial conditions
FRED:SOFR|sofr
FRED:RRPONTSYD|reverse repo,rrp,overnight reverse repo
FRED:WALCL|fed balance sheet,feds balance sheet,the feds balance sheet,federal reserve balance sheet
FRED:M2SL|m2,money supply,m2 money supply
FRED:M2V|velocity of money,money velocity
ECONOMICS:USNFP|payrolls,nonfarm payrolls,non farm payrolls,nfp,jobs report,jobs numbers
FRED:ICSA|jobless claims,initial claims,initial jobless claims,unemployment claims
FRED:CCSA|continuing claims,continuing jobless claims
FRED:JTSJOL|job openings,jolts
FRED:CIVPART|labor force participation,participation rate
FRED:CES0500000003|average hourly earnings,wages,wage growth
ECONOMICS:USCIR|core inflation,core inflation rate
FRED:CPILFESL|core cpi
FRED:PCEPI|pce,pce inflation,pce price index
FRED:PCEPILFE|core pce,core pce inflation
FRED:PPIACO|ppi,producer prices,producer price index
FRED:A191RL1Q225SBEA|gdp growth,real gdp growth,economic growth
FRED:RSAFS|retail sales
FRED:INDPRO|industrial production
FRED:TCU|capacity utilization
FRED:UMCSENT|consumer sentiment,consumer confidence,michigan sentiment
FRED:PSAVERT|savings rate,personal savings rate,personal savings
FRED:SAHMREALTIME|sahm rule,sahm rule indicator
FRED:USREC|recessions
FRED:GFDEBTN|national debt,us debt,government debt,federal debt
FRED:GFDEGDQ188S|debt to gdp,debt to gdp ratio
FRED:FYFSD|budget deficit,federal deficit
FRED:GASREGW|gas prices,gasoline prices,price of gas
FRED:APU0000708111|egg prices,price of eggs
FRED:MORTGAGE30US|30 year mortgage,thirty year mortgage,30 year mortgage rate,30 year mortgage rates,mortgage rate,30 year fixed
FRED:MORTGAGE15US|15 year mortgage,fifteen year mortgage,15 year mortgage rate,15 year mortgage rates
FRED:CSUSHPINSA|case shiller,house prices,home prices,home price index,housing prices,the housing market,housing market
FRED:MSPUS|median home price,median house price
FRED:HOUST|housing starts
FRED:PERMIT|building permits,housing permits
FRED:EXHOSLUSM495S|existing home sales
FRED:HSN1F|new home sales,home sales
FRED:MSACSR|months supply of houses,months supply,housing supply,housing inventory
FRED:RHORUSQ156N|homeownership rate,home ownership rate
FRED:DRSFRMACBS|mortgage delinquencies,mortgage delinquency rate,mortgage defaults
FRED:DRCCLACBS|credit card delinquencies,credit card delinquency rate
FRED:CCLACBW027SBOG|credit card debt
FRED:SLOAS|student loans,student debt,student loan debt
FRED:MVLOAS|auto loans,car loans,auto loan debt
COINBASE:SHIBUSD|shiba,shiba inu,shib
COINBASE:PEPEUSD|pepe,pepe coin
COINBASE:BONKUSD|bonk
COINBASE:WIFUSD|dog wif hat,dogwifhat
COINBASE:TRUMPUSD|trump coin,trump meme coin
COINBASE:BCHUSD|bitcoin cash
COINBASE:ETCUSD|ethereum classic
COINBASE:DOTUSD|polkadot
COINBASE:SUIUSD|sui
COINBASE:HBARUSD|hedera,hbar
COINBASE:XLMUSD|stellar lumens,stellar,lumens
COINBASE:UNIUSD|uniswap
COINBASE:AAVEUSD|aave
COINBASE:NEARUSD|near protocol
COINBASE:ATOMUSD|cosmos,cosmos atom
COINBASE:ALGOUSD|algorand
COINBASE:ICPUSD|internet computer
COINBASE:FILUSD|filecoin
COINBASE:APTUSD|aptos
COINBASE:ARBUSD|arbitrum
COINBASE:POLUSD|polygon,polygon matic,matic
COINBASE:ONDOUSD|ondo,ondo finance
COINBASE:RENDERUSD|render token
COINBASE:ZECUSD|zcash
KRAKEN:XMRUSD|monero
BINANCE:BNBUSDT|bnb,binance coin
BINANCE:TRXUSDT|tron
BINANCE:TONUSDT|toncoin
HYPEUSD|hyperliquid
COINBASE:ETHBTC|eth btc,ether to bitcoin,ethereum to bitcoin,ethereum bitcoin ratio
CRYPTOCAP:BTC.D|bitcoin dominance,btc dominance
CRYPTOCAP:ETH.D|ethereum dominance,eth dominance
CRYPTOCAP:USDT.D|tether dominance
CRYPTOCAP:TOTAL|total crypto market cap,crypto market cap,total crypto,the crypto market,crypto market
CRYPTOCAP:TOTAL3|altcoins,alt coins,altcoin market cap,the altcoin market
FX:USDCAD|dollar cad,usd cad,loonie,dollar canadian
FX:AUDUSD|aussie,australian dollar,aud usd
FX:NZDUSD|kiwi,new zealand dollar
FX:USDCHF|dollar swiss,the franc
FX:EURJPY|euro yen
FX:GBPJPY|pound yen
FX:EURGBP|euro pound
FX:AUDJPY|aussie yen
FX_IDC:USDMXN|peso,mexican peso,dollar peso
FX_IDC:USDCNY|yuan,chinese yuan,renminbi
FX:USDCNH|offshore yuan
FX_IDC:USDINR|rupee,indian rupee
FX_IDC:USDKRW|korean won
FX_IDC:USDBRL|brazilian real
FX_IDC:USDTRY|turkish lira,lira
FX_IDC:USDRUB|ruble,russian ruble
FX_IDC:USDZAR|south african rand
FX_IDC:USDSEK|swedish krona
FX_IDC:USDNOK|norwegian krone
FX_IDC:USDSGD|singapore dollar
FX_IDC:USDHKD|hong kong dollar
FX_IDC:USDTWD|taiwan dollar
FX_IDC:USDILS|israeli shekel,shekel
TVC:RUI|russell 1000,russell one thousand
TVC:RUA|russell 3000,russell three thousand
NASDAQ:SOX|sox,semiconductor index,philadelphia semiconductor index,chip index
TVC:NYA|nyse composite,new york composite
DJ:DJT|dow transports,transports,dow jones transports
DJ:DJU|dow utilities,dow jones utilities
OEX|s and p 100,oex
RSP|s and p equal weight,equal weight s and p,equal weight,equal weighted s and p,s and p 500 equal weight
MDY|mid caps,midcaps,s and p 400
IWC|micro caps,microcaps
TVC:SX5E|euro stoxx,euro stoxx 50,stoxx 50,european stocks
TVC:CAC40|cac,cac 40,french stocks
TVC:IBEX35|ibex,ibex 35
NSE:NIFTY|nifty,nifty 50
BSE:SENSEX|sensex
SSE:000001|shanghai,shanghai composite
SSE:000300|csi 300
ASX:XJO|asx,asx 200,australian stocks
TSX:TSX|tsx,toronto stock exchange,canadian stocks
KOSPI|kospi,korean stocks
TSE:TOPIX|topix
BMFBOVESPA:IBOV|bovespa,ibovespa
"""
for _line in MORE_MARKETS.strip().splitlines():
    _symbol, _names = _line.split("|")
    for _name in _names.split(","):
        MARKETS.setdefault(_name, _symbol)
        if _name.endswith(" yield"):  # "ten year yields"
            MARKETS.setdefault(_name + "s", _symbol)

# People's first names, so "how's Amy doing?" is about Amy and not about MES.
FIRST_NAMES = set("""
    aaron abby abigail adam addison adrian adriana aiden alan alana albert alejandro alex alexa alexander alexandra alexandria alexis alice alicia allie allison alyssa amanda amber amelia amir amy andre andrea
    andres andrew andy angela angelina angelo angie aniyah ann anna annabelle anne annie anthony antonio ariana ariel arlo arnold arthur asher ashley ashton aubrey audrey austin autumn ava avery barbara barry beau becca
    becky bella ben benjamin bennett bernard bernice beth bethany betty bianca billy blair blake bobby bonnie brad braden bradley brady brandi brandon brayden breanna brenda brendan brennan brett brian brianna bridget
    brittany brock brody brooke bruce bryan bryce caitlin caleb calvin camden cameron camila camille cara carl carla carly carmen carol caroline carolyn carrie casey cassandra cassidy cassie catherine cathy cecilia chad
    charles chase chelsea chloe christian christina christine ciara cindy claire clara clayton cody colby cole colton connor cooper cora corey courtney craig crystal cynthia daisy dakota dale dallas dalton damian damon dan
    dana daniel danielle danny daphne darius darrell darren dave david dawson deandre debbie deborah debra delilah demetrius dennis derek desmond destiny devin dexter diana diane diego dominic dominique donald donna dora
    doris dorothy doug douglas drew dustin dwayne dwight dylan ed eddie edgar edith edward edwin eileen elaine eleanor elena eli eliana eliza elizabeth ellen ellie elliott emerson emery emilia emily emma enrique eric erika
    erin ernest esmeralda esteban esther ethan eva evan evelyn everett fabian faith felicia fernando finley fiona francis francisco frank frankie freddie gabby gabriel gabriella gage gail garrett gary gavin gene genesis
    genevieve george gerald gianna gilbert gina giovanni glenn gloria gordon grace graham grant grayson greg gregory greta griffin guadalupe gwen hailey haley hank hannah harold harper harry harvey hayden hazel heath heather
    hector heidi helen henry herbert holden howard hugo hunter ian imani ingrid irene iris isaac isabel isabella isabelle isaiah ivan ivy izzy jack jackie jaclyn jacob jada jade jaden jaime jake jamal james jameson jamie
    jana janelle janet janice jared jasmine jason jasper javier jaxon jayden jean jeanette jeanne jeff jeffrey jen jennifer jenny jeremy jerome jerry jess jesse jessica jesus jill jo joanna joanne jocelyn joe joel joey
    johanna john johnathan jolene jon jonah jonas jonathan jordan jordyn jorge jose josefina joseph josephine josh joshua josie joyce juan judith judy julia julian juliana julianna julie juliet julio justice justin kaden
    kaitlin kaitlyn kaleb kamala kameron kara karen karina karl kasey kate katelyn katherine kathleen kathryn katie kayden kayla kaylee keaton keegan keisha keith kelley kelly kelsey ken kendra kenji kenneth kenny kent kerri
    kevin kiara kiera kim kimberly kira kirk kirsten knox kris krista kristen kristi kristin kristina kristy kurt kyla kyle kylie kyra lacey lamar lana lance landon laney lara larry latoya laura lauren laurie lawrence lawson
    layla leah lee leila lena leo leon leonard leroy leslie levi lewis lexi lia liam lila lilian liliana lillian lilly lily lincoln linda lindsay lindsey lionel lisa livia liz lloyd logan lola lonnie lori lorraine louis luca
    lucas lucia luciana lucille lucy luis luke lydia lynette mackenzie maddie maddox madison maeve maia makayla malachi malcolm malia malik mallory mandy manny manuel marcel marcella marcia marcus marcy margaret margie
    margot maria mariah mariana maribel mario marisol marissa marjorie mark marlene marlon marquis marsha marshall martha martin marty mary mason matilda matt matteo matthew maude maurice maverick max maya mckenna mckenzie
    megan mei melanie melinda melissa melody melvin mercedes mia micah michael michelle mickey miguel mila miles milo milton mindy miranda miriam misty mitch mitchell mohammed moises molly mona monique morgan muhammad mya
    myles myra myrtle nadia nancy naomi nash natalia natalie natasha nate nathan nathaniel neal neil nellie nelson nevaeh nia nicholas nick nico nicolas nicole nikki nina noah noelle nora norah norma nova odessa olive oliver
    olivia omar orlando oscar otis owen pablo paige paisley pam pamela parker pat patricia patrick patti paul paula paulina pearl pedro penelope percy perry pete peter peyton phil phoebe phyllis piper porter preston
    priscilla priya quentin quincy quinn rachel rafael ralph ramon ramona randy raul raven ray raymond reagan reba rebecca reese regan reggie regina reid remy rena renee rex rhonda ricardo richard rick ricky riley rita rob
    robert roberta roberto rochelle rocky rodney roger roland roman romeo ron ronald ronnie rosa rosalie roscoe rose rosemary rosie ross roxanne roy ruben rudy rufus russ ruth ryan ryder ryker sabrina sadie sally salvador
    sam samantha samara samir samson samuel sandra sandy santiago santino sara sarah sasha saul savannah sawyer scott sean sebastian selena sergio seth shane shania shannon shari sharon shawn sheila shelby sheldon shelly
    sherri sherry shirley sierra silas simon simone skylar sofia sonia sonya sophia sophie spencer stacey stan stella steph stephen steve steven stewart stuart sue susan sylvia tabitha talia tamara tammy tanya tara tasha
    tatiana tatum taylor teagan ted teresa terrance terrell terry tessa thelma theo theodore theresa thomas tia tiana tiffany tim timmy timothy tina tobias toby todd tom tomas tommy tony tonya tracy travis trevor trey trina
    trinity trisha tristan troy trudy tucker tyler tyrone tyson uma valentina valerie vanessa vera vernon veronica vicki vicky victor victoria vince vincent viola virginia vivian wade walter wanda warren wayne wendell wendy
    wesley weston whitney wilbur wiley willa william willie willow wilma winston wren wyatt xander xavier ximena yasmin yolanda yvette yvonne zach zachary zack zane zara zeke zoe zoey
""".split())

# What the speech model writes for some names. Only used after "a chart of ...", where nothing else makes sense.
MISHEARD = {
    **dict.fromkeys(("sophie", "sofie", "so fi", "so fee", "so fie", "sofi"), "SOFI"), **dict.fromkeys(("hymns", "hims", "him's", "hymn's"), "HIMS"),
    **dict.fromkeys(("three images", "three ems", "three m's", "three m s", "3 m", "three am"), "MMM"), **dict.fromkeys(("kylie", "kayla", "k l a", "kay la"), "KLAC"),
    **dict.fromkeys(("raichi", "rajdhi", "rajdi", "raiji", "raji", "reisti", "reichty", "rijdhi", "regetti", "regetty", "righetti", "rigeti", "rigetty", "ricketti", "rigotti", "ri getty", "re getty", "ride jetty", "ryde she", "rijetti"), "RGTI"),
    "sails first": "CRM", "sales first": "CRM", "sales force": "CRM", "them in q": "CME_MINI:MNQ1!", "em in q": "CME_MINI:MNQ1!",
    "md": "AMD", "a m d": "AMD", "and d": "AMD", "imd": "AMD", "i m d": "AMD", "am d": "AMD", "aimed": "AMD", "four": "F", "4": "F", "yes": "CME_MINI:ES1!",
    "j morgan": "JPM", "jay morgan": "JPM", "jp more again": "JPM", "as": "CME_MINI:ES1!", "the as": "CME_MINI:ES1!", "an es": "CME_MINI:ES1!", "mess": "CME_MINI:MES1!", "mez": "CME_MINI:MES1!", "me yes": "CME_MINI:MES1!", "m yes": "CME_MINI:MES1!", "my yes": "CME_MINI:MES1!", "ngc": "COMEX_MINI:MGC1!", "mgz": "COMEX_MINI:MGC1!", "ncl": "NYMEX:MCL1!", "mco": "NYMEX:MCL1!",
    "event queue": "CME_MINI:NQ1!", "n queue": "CME_MINI:NQ1!", "and queue": "CME_MINI:NQ1!", "in queue": "CME_MINI:NQ1!",
    "enqueue": "CME_MINI:NQ1!", "and cue": "CME_MINI:NQ1!", "in cue": "CME_MINI:NQ1!", "and q": "CME_MINI:NQ1!",
    "and video": "NVDA", "in video": "NVDA", "a video": "NVDA", "video": "NVDA", "and vidia": "NVDA", "n video": "NVDA",
    "and viddie": "NVDA", "envy dia": "NVDA", "i on q": "IONQ", "i on hue": "IONQ", "i own q": "IONQ", "eye on hue": "IONQ",
    "i on cue": "IONQ", "ion cue": "IONQ", "so far": "SOFI", "sofa": "SOFI", "so fi": "SOFI", "so fly": "SOFI",
    "swab": "SCHW", "this py": "SPY", "s py": "SPY", "his py": "SPY", "spice": "SPY", "test the": "TSLA", "test a": "TSLA",
    "testa": "TSLA", "tesler": "TSLA", "gold men sacks": "GS", "goldman sacks": "GS", "golden sacks": "GS", "golden sachs": "GS", "meta verse": "META",
    "knew core": "NUE", "co star": "CSGP", "cat a pillar": "CAT", "you ber": "UBER", "in tell": "INTC",
    "a t and t": "T", "at and t": "T", "visor": "PFE", "fizer": "PFE", "dell to": "DAL",
    "nikey": "NKE", "a firm": "AFRM", "the firm": "AFRM", "firm": "AFRM", "my crown": "MU", "micro on": "MU", "broad com": "AVGO",
    "fix": "TVC:VIX", "the fix": "TVC:VIX", "vics": "TVC:VIX", "bit coin": "COINBASE:BTCUSD",
    "a theorem": "COINBASE:ETHUSD", "a theory um": "COINBASE:ETHUSD", "goal": "TVC:GOLD", "goals": "TVC:GOLD",
    "the queues": "QQQ", "triple queue": "QQQ", "triple cue": "QQQ", "triple cues": "QQQ", "doubt": "TVC:DJI", "the doubt": "TVC:DJI",
}

# Used when you also say "futures" ("gold futures") or "micro" ("micro nasdaq").
FUTURES = {
    "SP:SPX": "CME_MINI:ES1!", "NASDAQ:NDX": "CME_MINI:NQ1!", "TVC:DJI": "CBOT_MINI:YM1!", "TVC:RUT": "CME_MINI:RTY1!",
    "TVC:GOLD": "COMEX:GC1!", "TVC:SILVER": "COMEX:SI1!", "TVC:USOIL": "NYMEX:CL1!", "COINBASE:BTCUSD": "CME:BTC1!",
    "COINBASE:ETHUSD": "CME:ETH1!", "FX:EURUSD": "CME:6E1!", "FX:USDJPY": "CME:6J1!", "FX:GBPUSD": "CME:6B1!",
    "TVC:US10Y": "CBOT:ZN1!", "TVC:US30Y": "CBOT:ZB1!", "TVC:US05Y": "CBOT:ZF1!", "TVC:US02Y": "CBOT:ZT1!",
    "TVC:DXY": "ICEUS:DX1!", "TVC:VIX": "CBOE:VX1!", "TVC:UKOIL": "ICEEUR:BRN1!", "TVC:NI225": "CME:NKD1!", "FRED:SOFR": "CME:SR31!",
    "FX:AUDUSD": "CME:6A1!", "FX:USDCAD": "CME:6C1!", "FX:USDCHF": "CME:6S1!", "FX:NZDUSD": "CME:6N1!", "FX_IDC:USDMXN": "CME:6M1!",
    "COINBASE:SOLUSD": "CME:SOL1!", "COINBASE:XRPUSD": "CME:XRP1!", "FRED:GASREGW": "NYMEX:RB1!",
}
MICROS = {
    "CME_MINI:ES1!": "CME_MINI:MES1!", "CME_MINI:NQ1!": "CME_MINI:MNQ1!", "CBOT_MINI:YM1!": "CBOT_MINI:MYM1!",
    "CME_MINI:RTY1!": "CME_MINI:M2K1!", "NYMEX:CL1!": "NYMEX:MCL1!", "COMEX:GC1!": "COMEX_MINI:MGC1!",
    "COMEX:SI1!": "COMEX_MINI:SIL1!", "CME:BTC1!": "CME:MBT1!", "CME:ETH1!": "CME:MET1!",
    "COMEX:HG1!": "COMEX_MINI:MHG1!", "NYMEX:NG1!": "NYMEX:MNG1!", "CBOT:ZC1!": "MZC1!", "CBOT:ZW1!": "MZW1!", "CBOT:ZS1!": "MZS1!",
    "CME:6E1!": "CME:M6E1!", "CME:6B1!": "CME:M6B1!", "CME:6A1!": "CME:M6A1!", "CME:SOL1!": "CME:MSL1!", "CME:XRP1!": "CME:MXP1!",
}

# Nicknames, and companies outside the S&P 500 list below.
MORE_COMPANIES = {
    "google": "GOOGL", "facebook": "META", "instagram": "META", "amd": "AMD", "chase": "JPM", "jp morgan": "JPM",
    "ge": "GE", "gm": "GM", "exxon": "XOM", "exxon mobil": "XOM", "coke": "KO", "coca cola": "KO", "pepsi": "PEP",
    "disney": "DIS", "berkshire": "BRK.B", "lilly": "LLY", "j and j": "JNJ", "p and g": "PG", "procter": "PG",
    "bofa": "BAC", "citi": "C", "citibank": "C", "goldman": "GS", "schwab": "SCHW", "ups": "UPS", "amex": "AXP",
    "united healthcare": "UNH", "caterpillar": "CAT", "john deere": "DE", "home depot": "HD", "dr pepper": "KDP",
    "square": "XYZ", "block inc": "XYZ", "ti": "TXN", "nasdaq inc": "NDAQ", "dow inc": "DOW", "robinhood": "HOOD",
    "ionq": "IONQ", "rigetti": "RGTI", "d wave": "QBTS", "quantum computing inc": "QUBT",
    "gamestop": "GME", "amc": "AMC", "sofi": "SOFI", "rivian": "RIVN", "lucid": "LCID", "nio": "NIO",
    "tsmc": "TSM", "taiwan semi": "TSM", "taiwan semiconductor": "TSM", "asml": "ASML", "arm": "ARM",
    "alibaba": "BABA", "toyota": "TM", "ferrari": "RACE", "shopify": "SHOP", "snowflake": "SNOW", "snapchat": "SNAP",
    "pinterest": "PINS", "roku": "FOXA", "zoom": "ZM", "microstrategy": "MSTR", "marathon digital": "MARA",
    "riot": "RIOT", "novo nordisk": "NVO", "spotify": "SPOT", "roblox": "RBLX", "chewy": "CHWY", "peloton": "PTON",
    "draftkings": "DKNG", "affirm": "AFRM", "upstart": "UPST", "hims": "HIMS", "coreweave": "CRWV", "nebius": "NBIS",
    "oklo": "OKLO", "spacex": "SPCX", "space x": "SPCX", "circle": "CRCL", "figma": "FIG", "rocket lab": "RKLB", "archer aviation": "ACHR", "joby": "JOBY",
    "ast spacemobile": "ASTS", "acushnet": "GOLF", "titleist": "GOLF", "cloudflare": "NET", "mongodb": "MDB",
    "unity": "U", "plug power": "PLUG", "sony": "SONY", "nintendo": "NTDOY", "lpl": "LPLA", "lpl financial": "LPLA",
    "raymond james": "RJF", "fedex": "FDX", "fed ex": "FDX", "honeywell": "HON", "alphabet": "GOOGL", "fox": "FOXA",
}

# Websites: name -> address.
SITES = {
    "google": "https://www.google.com", "youtube": "https://www.youtube.com", "gmail": "https://mail.google.com",
    "google calendar": "https://calendar.google.com", "google drive": "https://drive.google.com", "google classroom": "https://classroom.google.com", "kiplinger": "https://www.kiplinger.com", "simply wall street": "https://simplywall.st", "simply wall st": "https://simplywall.st", "zenni optical": "https://www.zennioptical.com", "classroom": "https://classroom.google.com",
    "google docs": "https://docs.google.com/document", "google sheets": "https://docs.google.com/spreadsheets",
    "new google doc": "https://docs.new", "new google docs": "https://docs.new", "new google document": "https://docs.new", "new google sheet": "https://sheets.new", "new google sheets": "https://sheets.new", "new google spreadsheet": "https://sheets.new",
    "new google slides": "https://slides.new", "new google slide deck": "https://slides.new", "new google presentation": "https://slides.new", "new google form": "https://forms.new", "new calendar event": "https://cal.new", "new google calendar event": "https://calendar.google.com/calendar/render?action=TEMPLATE", "new google meet": "https://meet.new",
    "google slides": "https://docs.google.com/presentation", "google maps": "https://www.google.com/maps",
    "google photos": "https://photos.google.com", "google news": "https://news.google.com",
    "google finance": "https://www.google.com/finance", "google scholar": "https://scholar.google.com",
    "google translate": "https://translate.google.com", "google flights": "https://www.google.com/travel/flights",
    "linkedin": "https://www.linkedin.com", "github": "https://github.com", "reddit": "https://www.reddit.com",
    "wall street bets": "https://www.reddit.com/r/wallstreetbets", "x": "https://x.com", "twitter": "https://x.com",
    "instagram": "https://www.instagram.com", "tiktok": "https://www.tiktok.com", "facebook": "https://www.facebook.com",
    "pinterest": "https://www.pinterest.com", "discord": "https://discord.com/app", "substack": "https://substack.com",
    "whatsapp": "https://web.whatsapp.com", "twitch": "https://www.twitch.tv",
    "amazon": "https://www.amazon.com", "ebay": "https://www.ebay.com", "walmart": "https://www.walmart.com",
    "target": "https://www.target.com", "costco": "https://www.costco.com", "best buy": "https://www.bestbuy.com",
    "publix": "https://www.publix.com", "harris teeter": "https://www.harristeeter.com",
    "instacart": "https://www.instacart.com", "doordash": "https://www.doordash.com",
    "ubereats": "https://www.ubereats.com", "uber eats": "https://www.ubereats.com",
    "zillow": "https://www.zillow.com", "apartments": "https://www.apartments.com", "airbnb": "https://www.airbnb.com",
    "netflix": "https://www.netflix.com", "hulu": "https://www.hulu.com", "spotify": "https://open.spotify.com",
    "espn": "https://www.espn.com", "spn": "https://www.espn.com", "pga tour": "https://www.pgatour.com", "golf digest": "https://www.golfdigest.com",
    "chatgpt": "https://chatgpt.com", "canva": "https://www.canva.com", "canvas": "https://canvas.instructure.com", "blackboard": "https://www.blackboard.com", "figma": "https://www.figma.com",
    "notion": "https://www.notion.so", "wikipedia": "https://en.wikipedia.org", "quizlet": "https://quizlet.com",
    "khan academy": "https://www.khanacademy.org", "indeed": "https://www.indeed.com",
    "apple": "https://www.apple.com", "apple store": "https://www.apple.com/store", "apple com": "https://www.apple.com",
    "home depot": "https://www.homedepot.com", "lowes": "https://www.lowes.com", "ikea": "https://www.ikea.com",
    "nike": "https://www.nike.com", "adidas": "https://www.adidas.com", "etsy": "https://www.etsy.com",
    "golf galaxy": "https://www.golfgalaxy.com", "pga tour superstore": "https://www.pgatoursuperstore.com",
    "dicks sporting goods": "https://www.dickssportinggoods.com", "dicks": "https://www.dickssportinggoods.com",
    "callaway": "https://www.callawaygolf.com", "taylormade": "https://www.taylormadegolf.com", "titleist": "https://www.titleist.com",
    "2nd swing": "https://www.2ndswing.com", "second swing": "https://www.2ndswing.com", "golfnow": "https://www.golfnow.com",
    "golf now": "https://www.golfnow.com", "microsoft": "https://www.microsoft.com", "dell": "https://www.dell.com",
    "expedia": "https://www.expedia.com", "kayak": "https://www.kayak.com", "booking": "https://www.booking.com",
    "tripadvisor": "https://www.tripadvisor.com", "opentable": "https://www.opentable.com", "yelp": "https://www.yelp.com",
    "delta": "https://www.delta.com", "american airlines": "https://www.aa.com", "southwest airlines": "https://www.southwest.com",
    "ticketmaster": "https://www.ticketmaster.com", "stubhub": "https://www.stubhub.com", "imdb": "https://www.imdb.com",
    "carvana": "https://www.carvana.com", "autotrader": "https://www.autotrader.com", "craigslist": "https://www.craigslist.org",
    "facebook marketplace": "https://www.facebook.com/marketplace", "weather channel": "https://weather.com",
    # Money
    "tradingview": "https://www.tradingview.com/chart/", "yahoo finance": "https://finance.yahoo.com",
    "cnbc": "https://www.cnbc.com", "bloomberg": "https://www.bloomberg.com", "marketwatch": "https://www.marketwatch.com",
    "wall street journal": "https://www.wsj.com", "wsj": "https://www.wsj.com", "barrons": "https://www.barrons.com",
    "financial times": "https://www.ft.com", "reuters": "https://www.reuters.com",
    "seeking alpha": "https://seekingalpha.com", "investopedia": "https://www.investopedia.com",
    "futures": "https://finviz.com/futures.ashx", "futures markets": "https://finviz.com/futures.ashx", "futures market": "https://finviz.com/futures.ashx",
    **dict.fromkeys(("fedwatch", "fed watch", "fedwatch tool", "fed watch tool", "cme fedwatch", "cme fed watch", "cme fedwatch tool", "fed funds probabilities", "rate cut odds", "rate cut probabilities"), "https://www.cmegroup.com/markets/interest-rates/cme-fedwatch-tool.html"),
    "finviz": "https://finviz.com", "fin viz": "https://finviz.com", "heat map": "https://finviz.com/map.ashx",
    "heatmap": "https://finviz.com/map.ashx", "barchart": "https://www.barchart.com",
    "sector heat map": "https://finviz.com/map.ashx", "market heat map": "https://finviz.com/map.ashx", "stock market heat map": "https://finviz.com/map.ashx", "stock heat map": "https://finviz.com/map.ashx",
    "top gainers": "https://finance.yahoo.com/markets/stocks/gainers/", "biggest gainers": "https://finance.yahoo.com/markets/stocks/gainers/", "top movers": "https://finance.yahoo.com/markets/stocks/gainers/", "biggest movers": "https://finance.yahoo.com/markets/stocks/gainers/", "market movers": "https://finance.yahoo.com/markets/stocks/gainers/",
    "the movers": "https://finance.yahoo.com/markets/stocks/gainers/", "today's movers": "https://finance.yahoo.com/markets/stocks/gainers/", "the big movers": "https://finance.yahoo.com/markets/stocks/gainers/", "the gainers": "https://finance.yahoo.com/markets/stocks/gainers/", "today's gainers": "https://finance.yahoo.com/markets/stocks/gainers/", "the top gainers": "https://finance.yahoo.com/markets/stocks/gainers/", "the biggest gainers": "https://finance.yahoo.com/markets/stocks/gainers/", "the losers": "https://finance.yahoo.com/markets/stocks/losers/", "today's losers": "https://finance.yahoo.com/markets/stocks/losers/",
    "top losers": "https://finance.yahoo.com/markets/stocks/losers/", "biggest losers": "https://finance.yahoo.com/markets/stocks/losers/", "most active stocks": "https://finance.yahoo.com/markets/stocks/most-active/", "unusual volume": "https://finviz.com/screener.ashx?v=110&s=ta_unusualvolume",
    "fear and greed index": "https://www.cnn.com/markets/fear-and-greed", "fear and greed": "https://www.cnn.com/markets/fear-and-greed", "volland": "https://www.vol.land", "vol land": "https://www.vol.land", "finvys": "https://finviz.com", "finvies": "https://finviz.com", "finvise": "https://finviz.com", "finbeas": "https://finviz.com", "findys": "https://finviz.com", "findies": "https://finviz.com", "fin vis": "https://finviz.com",
    "spot como": "https://spotgamma.com", "spot coma": "https://spotgamma.com", "spot comma": "https://spotgamma.com", "spot gama": "https://spotgamma.com", "spotgama": "https://spotgamma.com", "spotgamma": "https://spotgamma.com", "spot gamma": "https://spotgamma.com", "unusual whales": "https://unusualwhales.com",
    "topstep x": "https://topstepx.com/trade", "topstepx": "https://topstepx.com/trade", "topstep dashboard": "https://www.topstep.com/dashboard-login", "topstep account": "https://www.topstep.com/dashboard-login", "watchlist": "https://www.tradingview.com/watchlists/", "watchlists": "https://www.tradingview.com/watchlists/", "tradingview watchlist": "https://www.tradingview.com/watchlists/",
    "unusual options activity": "https://www.barchart.com/options/unusual-activity/stocks", "unusual options": "https://www.barchart.com/options/unusual-activity/stocks", "unusual option activity": "https://www.barchart.com/options/unusual-activity/stocks",
    "most active options": "https://www.barchart.com/options/most-active/stocks", "cnbc live": "https://www.cnbc.com/live-tv/", "cnbc tv": "https://www.cnbc.com/live-tv/", "bloomberg tv": "https://www.bloomberg.com/live/us", "bloomberg live": "https://www.bloomberg.com/live/us", "bloomberg television": "https://www.bloomberg.com/live/us",
    # what advisory firms use
    "iapd": "https://adviserinfo.sec.gov", "adviser info": "https://adviserinfo.sec.gov", "advisor info": "https://adviserinfo.sec.gov", "finra brokercheck": "https://brokercheck.finra.org", "finra broker check": "https://brokercheck.finra.org",
    "orion": "https://login.orionadvisor.com", "orion advisor": "https://login.orionadvisor.com", "emoney": "https://emoneyadvisor.com", "e money": "https://emoneyadvisor.com", "nitrogen": "https://nitrogenwealth.com", "riskalyze": "https://nitrogenwealth.com", "redtail": "https://redtailtechnology.com", "wealthbox": "https://www.wealthbox.com",
    "altruist": "https://altruist.com", "ycharts": "https://ycharts.com", "y charts": "https://ycharts.com", "rightcapital": "https://www.rightcapital.com", "right capital": "https://www.rightcapital.com", "holistiplan": "https://www.holistiplan.com", "money guide pro": "https://www.moneyguidepro.com", "moneyguidepro": "https://www.moneyguidepro.com",
    "schwab advisor center": "https://www.schwabadvisorcenter.com", "innovator etfs": "https://www.innovatoretfs.com", "innovator": "https://www.innovatoretfs.com", "first trust": "https://www.ftportfolios.com",
    "linkedin profile": "https://www.linkedin.com/in/me/", "linkedin post": "https://www.linkedin.com/in/me/", "linkedin posts": "https://www.linkedin.com/in/me/recent-activity/all/", "posts on linkedin": "https://www.linkedin.com/in/me/recent-activity/all/", "post on linkedin": "https://www.linkedin.com/in/me/", "last linkedin post": "https://www.linkedin.com/in/me/", "latest linkedin post": "https://www.linkedin.com/in/me/", "linkedin inbox": "https://www.linkedin.com/messaging/", "linkedin dms": "https://www.linkedin.com/messaging/", "linkedin feed": "https://www.linkedin.com/feed/", 
    "stocktwits": "https://stocktwits.com", "morningstar": "https://www.morningstar.com",
    "schwab": "https://www.schwab.com", "charles schwab": "https://www.schwab.com",
    "fidelity": "https://www.fidelity.com", "vanguard": "https://www.vanguard.com", "robinhood": "https://robinhood.com",
    "topstep": "https://www.topstep.com", "coinbase": "https://www.coinbase.com", "coinmarketcap": "https://coinmarketcap.com",
    "cme": "https://www.cmegroup.com", "cme group": "https://www.cmegroup.com", "cboe": "https://www.cboe.com",
    "sec": "https://www.sec.gov", "edgar": "https://www.sec.gov/edgar/search/", "fred": "https://fred.stlouisfed.org",
    "the fed": "https://www.federalreserve.gov", "federal reserve": "https://www.federalreserve.gov",
    "treasury direct": "https://www.treasurydirect.gov", "finra": "https://www.finra.org",
    "broker check": "https://brokercheck.finra.org", "brokercheck": "https://brokercheck.finra.org",
    "cfa": "https://www.cfainstitute.org", "cfa website": "https://www.cfainstitute.org", "cfa institute": "https://www.cfainstitute.org", "nasaa": "https://www.nasaa.org",
    "forex factory": "https://www.forexfactory.com", "economic calendar": "https://www.forexfactory.com/calendar",
}

MORE_SITES = """
247sports.com|247 sports,247sports
9to5mac.com|9to5mac,nine to five mac
achievable.me|achievable
airtable.com|airtable,air table
aistudio.google.com|google ai studio,ai studio
apextraderfunding.com|apex trader funding,apex trader,apex funding
app.asana.com|asana
arstechnica.com|ars technica
aws.amazon.com|aws,amazon web services
azure.microsoft.com|azure
bandcamp.com|bandcamp,band camp
bolt.new|bolt new
brilliant.org|brilliant org
calendly.com|calendly
camelcamelcamel.com|camelcamelcamel,camel camel camel
character.ai|character ai
clickup.com|clickup,click up
colab.research.google.com|colab,google colab
connect.garmin.com|garmin connect
console.cloud.google.com|google cloud,google cloud console
cooking.nytimes.com|nyt cooking,new york times cooking
copilot.microsoft.com|microsoft copilot
cursor.com|cursor ai,cursor com
downdetector.com|down detector,downdetector
dribbble.com|dribbble,dribble com
earth.google.com/web|google earth
elevenlabs.io|elevenlabs,eleven labs
evernote.com|evernote
firebase.google.com|firebase
flightaware.com|flightaware,flight aware
football.fantasysports.yahoo.com|yahoo fantasy,yahoo fantasy football
forms.google.com|google forms
fortune.com|fortune,fortune magazine
gamefaqs.gamespot.com|gamefaqs,game faqs
giphy.com|giphy
gizmodo.com|gizmodo
hub.docker.com|docker hub
imgur.com|imgur
kalshi.com|kalshi
keep.google.com|google keep
kick.com|kick,kick com
kotaku.com|kotaku
leetcode.com|leetcode,leet code
lichess.org|lichess
lovable.dev|lovable,lovable dev
mailchimp.com|mailchimp,mail chimp
marketchameleon.com|market chameleon,marketchameleon
miro.com|miro
monday.com|monday com
my.clevelandclinic.org|cleveland clinic
mygolfspy.com|mygolfspy,golf spy
nexusmods.com|nexus mods
notebooklm.google.com|notebooklm,notebook lm,notebook l m
nypost.com|new york post,ny post
optionstrat.com|optionstrat,option strat,options strat
owl.purdue.edu|purdue owl
pluto.tv|pluto,pluto tv
poki.com|poki
polymarket.com|polymarket,poly market
pypi.org|pypi
read.amazon.com|kindle,kindle cloud reader,kindle library
sleeper.com|sleeper,sleeper fantasy
slickdeals.net|slick deals
stockanalysis.com|stockanalysis,stock analysis com
stockcharts.com|stockcharts,stockcharts com
stripe.com|stripe
studentaid.gov/h/apply-for-aid/fafsa|fafsa
studentaid.gov|student aid,federal student aid
suno.com|suno,suno ai
supabase.com|supabase
tastytrade.com|tastytrade,tasty trade
time.com|time magazine
todoist.com|todoist
travel.state.gov|passport,state department travel
trello.com|trello
tv.youtube.com|youtube tv
underdogfantasy.com|underdog,underdog fantasy
us.etrade.com|e trade,etrade
whalewisdom.com|whale wisdom,whalewisdom
18birdies.com|18 birdies,eighteen birdies
www.acorns.com|acorns com
www.adobe.com/express|adobe express
www.adp.com|adp
www.alaskaair.com|alaska airlines
www.aljazeera.com|al jazeera
www.allegiantair.com|allegiant,allegiant air
www.allrecipes.com|allrecipes,all recipes
www.ally.com|ally,ally bank
www.amctheatres.com|amc theatres,amc theaters,amc theater,amc movies
www.americanexpress.com|american express,amex
www.annualcreditreport.com|annual credit report
www.avis.com|avis
www.babypips.com|babypips,baby pips
www.bankrate.com|bankrate,bank rate
www.baseball-reference.com|baseball reference
www.basketball-reference.com|basketball reference
www.bea.gov|bea,bureau of economic analysis
www.behance.net|behance
www.binance.com|binance
www.blackboard.com|blackboard learn
www.blizzard.com|blizzard entertainment,battle net
www.bls.gov|bls,bureau of labor statistics
www.bonappetit.com|bon appetit
www.breitbart.com|breitbart
www.budget.com|budget rental car,budget car rental
www.businessinsider.com|business insider
www.buzzfeed.com|buzzfeed
www.capcut.com|capcut,cap cut
www.carnival.com|carnival cruise,carnival cruises,carnival cruise line
www.cbssports.com|cbs sports
www.cdc.gov|cdc
www.cheddarflow.com|cheddar flow,cheddarflow
www.choicehotels.com|choice hotels
www.cinemark.com|cinemark
www.citationmachine.net|citation machine
www.citi.com|citi
www.cnet.com|cnet,c net
www.codecademy.com|codecademy,code academy
www.coingecko.com|coingecko,coin gecko
www.collegeboard.org|college board,collegeboard
www.commonapp.org|common
www.consumerreports.org|consumer reports
www.coolmathgames.com|cool math games,coolmath games,cool math,coolmathgames
www.coursehero.com|course hero
www.dailymail.co.uk|daily mail
www.dailywire.com|daily wire
www.dataroma.com|dataroma
www.deepl.com/translator|deepl
www.delish.com|delish
www.deviantart.com|deviantart,deviant art
www.dictionary.com|dictionary com
www.discover.com|discover,discover card
www.docusign.com|docusign
www.ea.com|ea sports
www.earningswhispers.com|earnings whispers,earningswhispers
www.easybib.com|easybib,easy bib
www.economist.com|economist
www.edx.org|edx
www.engadget.com|engadget
www.epicurious.com|epicurious
www.equifax.com|equifax
www.espn.com/fantasy|espn fantasy,espn fantasy football
www.experian.com|experian
www.fangraphs.com|fangraphs,fan graphs
www.fda.gov|fda
www.flickr.com|flickr
www.flightradar24.com|flightradar,flight radar,flightradar24,flight radar 24
www.flowalgo.com|flowalgo,flow algo
www.flybreeze.com|breeze airways,breeze
www.flyfrontier.com|frontier airlines
www.foodnetwork.com|food network
www.fool.com|motley fool
www.forbes.com|forbes
www.formula1.com|formula one,formula 1,f1
www.foxsports.com|fox sports
www.ftmo.com|ftmo
www.fubo.tv|fubo,fubo tv,fubotv
www.gamespot.com|gamespot,game spot
www.geeksforgeeks.org|geeksforgeeks,geeks for geeks
www.geico.com|geico
www.gemini.com|gemini exchange
www.gettyimages.com|getty images
www.ghin.com|ghin
www.golfchannel.com|golf channel
www.golfwrx.com|golfwrx,golf w r x
www.goodreads.com|goodreads,good reads
www.goodrx.com|good rx
www.klarna.com|klarna
www.progressive.com|progressive,progressive insurance
www.afterpay.com|afterpay,after pay
www.libertymutual.com|liberty mutual
www.greyhound.com|greyhound bus,greyhound
www.gusto.com|gusto
www.hackerrank.com|hackerrank,hacker rank
www.healthline.com|healthline
www.hilton.com|hilton,hilton hotels
www.hopper.com|hopper com
www.hotels.com|hotels com
www.hrblock.com|h and r block,hr block,h r block
www.hubspot.com|hubspot,hub spot
www.huffpost.com|huffpost,huffington post
www.ign.com|ign
www.ihg.com|ihg,holiday inn
www.ishares.com|ishares,i shares
www.istockphoto.com|istock,i stock
www.kaggle.com|kaggle
www.kaplan.com|kaplan
www.kitco.com|kitco
www.kraken.com|kraken
www.loom.com|loom com
www.lucidchart.com|lucidchart
www.macrotrends.net|macrotrends,macro trends
www.macrumors.com|macrumors,mac rumors
www.masterclass.com|masterclass
www.medicare.gov|medicare
www.merriam-webster.com|merriam webster
www.midjourney.com|midjourney,mid journey
www.minecraft.net|minecraft net
www.mlssoccer.com|mls soccer
www.ms.now|msnbc,ms now
www.myfitnesspal.com|myfitnesspal,fitness pal
www.myfxbook.com|myfxbook,fx book
www.namecheap.com|name cheap
www.nascar.com|nascar
www.nationalgeographic.com|national geographic,nat geo
www.nationalreview.com|national review
www.nbcsports.com|nbc sports
www.nerdwallet.com|nerdwallet,nerd wallet
www.newsweek.com|newsweek
www.newyorker.com|new yorker
www.nih.gov|nih
www.npmjs.com|npm
www.nps.gov|national park service,nps
www.nyse.com|nyse,new york stock exchange
www.nytimes.com/crosswords/game/mini|nyt mini,mini crossword,nyt mini crossword
www.nytimes.com/crosswords|nyt games,new york times games,nyt crossword,new york times crossword
www.nytimes.com/games/connections|nyt connections,connections game,connections
www.nytimes.com/games/strands|nyt strands
www.nytimes.com/games/wordle/index.html|wordle
www.nytimes.com/puzzles/spelling-bee|nyt spelling bee
www.nytimes.com/wirecutter|wirecutter,wire cutter
www.oanda.com|oanda
www.on3.com|on3,on three
www.pcmag.com|pcmag,pc mag
www.pexels.com|pexels
www.photopea.com|photopea
www.polygon.com|polygon com
www.premierleague.com|premier league
www.priceline.com|priceline
www.pro-football-reference.com|pro football reference
www.progressive.com|progressive insurance
www.quantconnect.com|quantconnect,quant connect
www.quiverquant.com|quiver quant,quiver quantitative
www.quora.com|quora
www.ratemyprofessors.com|rate my professor,rate my professors,ratemyprofessor,ratemyprofessors
www.recreation.gov|recreation gov
www.regmovies.com|regal,regal cinemas,regal theaters,regal movies
www.riotgames.com|riot games
www.rivals.com|rivals
www.roblox.com|roblox
www.rocketmortgage.com|rocket mortgage
www.rockstargames.com|rockstar games
www.royalcaribbean.com|royal caribbean
www.rtings.com|rtings,r tings
www.salesforce.com|salesforce
www.schweser.com|schweser,kaplan schweser
www.scientificamerican.com|scientific american
www.seriouseats.com|serious eats
www.shutterstock.com|shutterstock,shutter stock
www.si.com|sports illustrated
www.skillshare.com|skillshare,skill share
www.skyscanner.com|skyscanner,sky scanner
www.sling.com|sling,sling tv
www.smithsonianmag.com|smithsonian magazine
www.snopes.com|snopes
www.sofi.com|sofi
www.sparknotes.com|sparknotes,spark notes
www.speedrun.com|speedrun com
www.spirit.com|spirit airlines
www.sports-reference.com|sports reference
www.spotrac.com|spotrac
www.ssa.gov|social security,ssa
www.statefarm.com|state farm
www.surveymonkey.com|surveymonkey,survey monkey
www.symbolab.com|symbolab
www.thegrint.com|grint
www.theringer.com|ringer
www.thesaurus.com|thesaurus,thesaurus com
www.tipranks.com|tipranks,tip ranks
www.tomshardware.com|toms hardware
www.tradezella.com|tradezella,trade zella
www.transunion.com|transunion,trans union
www.tsa.gov|tsa
ttp.cbp.dhs.gov|global entry
www.turnitin.com|turnitin,turn it in
www.typeform.com|typeform
www.ufc.com|ufc
www.united.com|united
www.urbandictionary.com|urban dictionary
www.usa.gov|usa gov
www.va.gov|va gov
www.varsitytutors.com|varsity tutors
www.vice.com|vice com
www.vox.com|vox
www.w3schools.com|w3schools,w3 schools
www.whitepages.com|whitepages
www.whoop.com|whoop
www.wikihow.com|wikihow,wiki how
www.workday.com|workday
www.wunderground.com|weather underground,wunderground
www.wwe.com|wwe
www.wyndhamhotels.com|wyndham
www.ynab.com|ynab,you need a budget
www.zelle.com|zelle
www.zocdoc.com|zocdoc,zoc doc
www.zotero.org|zotero
zapier.com|zapier
"""  # by hand
for _line in MORE_SITES.strip().splitlines():
    _page, _names = _line.split("|")
    for _name in _names.split(","):
        SITES.setdefault(_name, f"https://{_page}")


# Sites Shannon can search: "Safari, search YouTube for golf swing tips".
# Parts of a site that have their own address: "go to the Shorts tab on YouTube".
SECTIONS = {
    "youtube": {
        "shorts": "https://www.youtube.com/shorts", "subscriptions": "https://www.youtube.com/feed/subscriptions", "history": "https://www.youtube.com/feed/history",
        "playlists": "https://www.youtube.com/feed/playlists", "watch later": "https://www.youtube.com/playlist?list=WL", "liked videos": "https://www.youtube.com/playlist?list=LL",
        "you": "https://www.youtube.com/feed/you", "library": "https://www.youtube.com/feed/you", "home": "https://www.youtube.com", "home page": "https://www.youtube.com",
    },
    "instagram": {"reels": "https://www.instagram.com/reels/", "explore": "https://www.instagram.com/explore/", "messages": "https://www.instagram.com/direct/inbox/", "home": "https://www.instagram.com"},
    "spotify": {"liked songs": "https://open.spotify.com/collection/tracks", "library": "https://open.spotify.com/collection/playlists"},
    "reddit": {"popular": "https://www.reddit.com/r/popular/", "home": "https://www.reddit.com"},
    "linkedin": {"jobs": "https://www.linkedin.com/jobs/", "messages": "https://www.linkedin.com/messaging/", "messaging": "https://www.linkedin.com/messaging/", "my network": "https://www.linkedin.com/mynetwork/", "notifications": "https://www.linkedin.com/notifications/", "home": "https://www.linkedin.com/feed/"},
    "facebook": {"marketplace": "https://www.facebook.com/marketplace/", "groups": "https://www.facebook.com/groups/feed/", "events": "https://www.facebook.com/events/", "home": "https://www.facebook.com"},
}

# More places people open by name
SITES.update({
    # News
    "cnn": "https://www.cnn.com", "fox news": "https://www.foxnews.com", "fox business": "https://www.foxbusiness.com", "new york times": "https://www.nytimes.com", "ny times": "https://www.nytimes.com", "nytimes": "https://www.nytimes.com",
    "washington post": "https://www.washingtonpost.com", "usa today": "https://www.usatoday.com", "bbc": "https://www.bbc.com/news", "bbc news": "https://www.bbc.com/news", "ap news": "https://apnews.com", "associated press": "https://apnews.com",
    "politico": "https://www.politico.com", "guardian": "https://www.theguardian.com", "npr": "https://www.npr.org", "la times": "https://www.latimes.com", "los angeles times": "https://www.latimes.com", "post and courier": "https://www.postandcourier.com",
    "abc news": "https://abcnews.go.com", "nbc news": "https://www.nbcnews.com", "cbs news": "https://www.cbsnews.com", "axios": "https://www.axios.com", "atlantic": "https://www.theatlantic.com", "wired": "https://www.wired.com", "verge": "https://www.theverge.com",
    "techcrunch": "https://techcrunch.com", "tech crunch": "https://techcrunch.com", "hacker news": "https://news.ycombinator.com", "product hunt": "https://www.producthunt.com", "drudge report": "https://www.drudgereport.com",
    # Markets and money
    "benzinga": "https://www.benzinga.com", "zacks": "https://www.zacks.com", "unusual whales": "https://unusualwhales.com", "tradovate": "https://www.tradovate.com", "topstepx": "https://topstepx.com", "topstep x": "https://topstepx.com", "webull": "https://www.webull.com",
    "interactive brokers": "https://www.interactivebrokers.com", "ibkr": "https://www.interactivebrokers.com", "ninja trader": "https://ninjatrader.com", "ninjatrader": "https://ninjatrader.com", "koyfin": "https://www.koyfin.com", "forex factory": "https://www.forexfactory.com",
    "trading economics": "https://tradingeconomics.com", "options profit calculator": "https://www.optionsprofitcalculator.com", "irs": "https://www.irs.gov", "venmo": "https://venmo.com", "paypal": "https://www.paypal.com", "cash app": "https://cash.app",
    "credit karma": "https://www.creditkarma.com", "turbotax": "https://turbotax.intuit.com", "turbo tax": "https://turbotax.intuit.com",
    # School and work
    "quickbooks": "https://quickbooks.intuit.com", "quickbooks online": "https://quickbooks.intuit.com", "quick books": "https://quickbooks.intuit.com", "black diamond": "https://blackdiamond.advent.com", "apartments.com": "https://www.apartments.com", "apartmentscom": "https://www.apartments.com", "apartments com": "https://www.apartments.com",
    "shannon repo": "https://github.com/Zazbaztrz/shannon", "shannon github": "https://github.com/Zazbaztrz/shannon", "shannon github page": "https://github.com/Zazbaztrz/shannon", "shannon's github": "https://github.com/Zazbaztrz/shannon", "shannon on github": "https://github.com/Zazbaztrz/shannon", "shannons repo": "https://github.com/Zazbaztrz/shannon", "shannons github repo": "https://github.com/Zazbaztrz/shannon", "shannons github": "https://github.com/Zazbaztrz/shannon", "shannon github repo": "https://github.com/Zazbaztrz/shannon", "github repos": "https://github.com/repos", "github repositories": "https://github.com/repos", "github repo": "https://github.com/settings/repositories",
    "ohio state": "https://www.osu.edu", "ohio state university": "https://www.osu.edu", "penn state": "https://www.psu.edu", "coursera": "https://www.coursera.org", "udemy": "https://www.udemy.com", "kaplan financial": "https://www.kaplanfinancial.com",
    "jstor": "https://www.jstor.org", "grammarly": "https://www.grammarly.com", "overleaf": "https://www.overleaf.com", "desmos": "https://www.desmos.com/calculator", "wolfram alpha": "https://www.wolframalpha.com", "duolingo": "https://www.duolingo.com",
    "dropbox": "https://www.dropbox.com", "icloud": "https://www.icloud.com", "onedrive": "https://onedrive.live.com", "one drive": "https://onedrive.live.com", "google meet": "https://meet.google.com", "microsoft teams": "https://teams.microsoft.com", "microsoft 365": "https://www.office.com", "office 365": "https://www.office.com",
    "perplexity": "https://www.perplexity.ai", "gemini": "https://gemini.google.com", "copilot": "https://copilot.microsoft.com", "openai": "https://openai.com", "open ai": "https://openai.com", "anthropic": "https://www.anthropic.com", "hugging face": "https://huggingface.co", "grok": "https://grok.com",
    "stack overflow": "https://stackoverflow.com", "gitlab": "https://gitlab.com", "replit": "https://replit.com", "vercel": "https://vercel.com", "netlify": "https://www.netlify.com", "cloudflare": "https://www.cloudflare.com", "namecheap": "https://www.namecheap.com",
    "godaddy": "https://www.godaddy.com", "go daddy": "https://www.godaddy.com", "squarespace": "https://www.squarespace.com", "wix": "https://www.wix.com", "wordpress": "https://wordpress.com", "medium": "https://medium.com", "beehiiv": "https://www.beehiiv.com",
    "patreon": "https://www.patreon.com", "fiverr": "https://www.fiverr.com", "upwork": "https://www.upwork.com", "handshake": "https://joinhandshake.com", "glassdoor": "https://www.glassdoor.com", "ziprecruiter": "https://www.ziprecruiter.com", "zip recruiter": "https://www.ziprecruiter.com",
    "linkedin jobs": "https://www.linkedin.com/jobs/", "unsplash": "https://unsplash.com", "speed test": "https://www.speedtest.net", "internet archive": "https://archive.org",
    # Watching, listening and sports
    "disney plus": "https://www.disneyplus.com", "hbo max": "https://www.hbomax.com", "hbo": "https://www.hbomax.com", "paramount plus": "https://www.paramountplus.com", "peacock": "https://www.peacocktv.com", "prime video": "https://www.amazon.com/gp/video/storefront",
    "amazon prime video": "https://www.amazon.com/gp/video/storefront", "crunchyroll": "https://www.crunchyroll.com", "tubi": "https://tubitv.com", "soundcloud": "https://soundcloud.com", "deezer": "https://www.deezer.com", "tidal": "https://listen.tidal.com", "amazon music": "https://music.amazon.com", "youtube music": "https://music.youtube.com", "last fm": "https://www.last.fm", "iheart": "https://www.iheart.com", "iheartradio": "https://www.iheart.com", "iheart radio": "https://www.iheart.com", "sound cloud": "https://soundcloud.com", "pandora": "https://www.pandora.com", "genius": "https://genius.com",
    "rotten tomatoes": "https://www.rottentomatoes.com", "letterboxd": "https://letterboxd.com", "yahoo sports": "https://sports.yahoo.com", "bleacher report": "https://bleacherreport.com", "athletic": "https://www.nytimes.com/athletic/", "barstool": "https://www.barstoolsports.com",
    "barstool sports": "https://www.barstoolsports.com", "masters": "https://www.masters.com", "nfl": "https://www.nfl.com", "nba": "https://www.nba.com", "mlb": "https://www.mlb.com", "nhl": "https://www.nhl.com", "liv golf": "https://www.livgolf.com", "usga": "https://www.usga.org",
    "draftkings": "https://www.draftkings.com", "draft kings": "https://www.draftkings.com", "fanduel": "https://www.fanduel.com", "fan duel": "https://www.fanduel.com", "prizepicks": "https://www.prizepicks.com", "prize picks": "https://www.prizepicks.com",
    # People and everything else
    "snapchat": "https://www.snapchat.com", "tumblr": "https://www.tumblr.com", "threads": "https://www.threads.com", "bluesky": "https://bsky.app", "blue sky": "https://bsky.app", "telegram": "https://web.telegram.org", "truth social": "https://truthsocial.com", "meetup": "https://www.meetup.com",
    "realtor": "https://www.realtor.com", "realtor com": "https://www.realtor.com", "united airlines": "https://www.united.com", "jetblue": "https://www.jetblue.com", "jet blue": "https://www.jetblue.com", "waze": "https://www.waze.com/live-map", "accuweather": "https://www.accuweather.com",
    "national weather service": "https://www.weather.gov", "webmd": "https://www.webmd.com", "web md": "https://www.webmd.com", "mayo clinic": "https://www.mayoclinic.org", "usps": "https://www.usps.com", "ups": "https://www.ups.com", "scdmv": "https://www.scdmvonline.com",
    "verizon": "https://www.verizon.com", "gofundme": "https://www.gofundme.com", "go fund me": "https://www.gofundme.com", "kickstarter": "https://www.kickstarter.com", "strava": "https://www.strava.com",
})


SITE_SEARCH = {
    **dict.fromkeys(("app store", "the app store", "mac app store", "the mac app store", "apple app store"), "https://www.google.com/search?q=site%3Aapps.apple.com+"),
    "gmail": "https://mail.google.com/mail/u/0/#search/", "my gmail": "https://mail.google.com/mail/u/0/#search/",
    **dict.fromkeys(("google drive", "my google drive", "my drive"), "https://drive.google.com/drive/search?q="),
    "youtube": "https://www.youtube.com/results?search_query=", "amazon": "https://www.amazon.com/s?k=",
    "bing": "https://www.bing.com/search?q=", "duckduckgo": "https://duckduckgo.com/?q=", "duck duck go": "https://duckduckgo.com/?q=",
    "reddit": "https://www.reddit.com/search/?q=", "wikipedia": "https://en.wikipedia.org/w/index.php?search=",
    "google maps": "https://www.google.com/maps/search/?api=1&query=", "maps": "https://www.google.com/maps/search/?api=1&query=",
    "google news": "https://news.google.com/search?q=", "google scholar": "https://scholar.google.com/scholar?q=",
    "google images": "https://www.google.com/search?udm=2&q=", "google": "https://www.google.com/search?q=",
    "github": "https://github.com/search?q=", "linkedin": "https://www.linkedin.com/search/results/all/?keywords=",
    "ebay": "https://www.ebay.com/sch/i.html?_nkw=", "x": "https://x.com/search?q=", "twitter": "https://x.com/search?q=",
    "walmart": "https://www.walmart.com/search?q=", "target": "https://www.target.com/s?searchTerm=",
    "best buy": "https://www.bestbuy.com/site/searchpage.jsp?st=", "tiktok": "https://www.tiktok.com/search?q=",
    "pinterest": "https://www.pinterest.com/search/pins/?q=", "spotify": "https://open.spotify.com/search/",
    "apple": "https://www.apple.com/us/search/", "apple store": "https://www.apple.com/us/search/",
    "home depot": "https://www.homedepot.com/s/", "lowes": "https://www.lowes.com/search?searchTerm=",
    "nike": "https://www.nike.com/w?q=", "etsy": "https://www.etsy.com/search?q=", "yelp": "https://www.yelp.com/search?find_desc=",
    "imdb": "https://www.imdb.com/find/?q=", "ikea": "https://www.ikea.com/us/en/search/?q=",
    "investopedia": "https://www.investopedia.com/search?q=", "yahoo finance": "https://finance.yahoo.com/lookup?s=",
    "edgar": "https://www.sec.gov/edgar/search/#/q=",
    # music
    "apple music": "https://music.apple.com/us/search?term=", "soundcloud": "https://soundcloud.com/search?q=", "pandora": "https://www.pandora.com/search/", "deezer": "https://www.deezer.com/search/",
    "itunes": "https://music.apple.com/us/search?term=", "vimeo": "https://vimeo.com/search?q=", "netflix": "https://www.netflix.com/search?q=", "hulu": "https://www.hulu.com/search?q=", "prime video": "https://www.amazon.com/s?i=instant-video&k=",
    "tidal": "https://listen.tidal.com/search?q=", "amazon music": "https://music.amazon.com/search/", "youtube music": "https://music.youtube.com/search?q=", "last fm": "https://www.last.fm/search?q=", "last.fm": "https://www.last.fm/search?q=",
    "iheart": "https://www.google.com/search?q=site%3Aiheart.com+", "iheartradio": "https://www.google.com/search?q=site%3Aiheart.com+", "iheart radio": "https://www.google.com/search?q=site%3Aiheart.com+",
}

# Where an app lives on the web, for when it isn't on this Mac.
WEB_VERSIONS = {
    "Weather": "https://www.google.com/search?q=weather",
    "Spotify": "https://open.spotify.com", "Microsoft Outlook": "https://outlook.live.com/mail/", "Microsoft Teams": "https://teams.microsoft.com", "Microsoft Excel": "https://www.office.com/launch/excel", "Microsoft Word": "https://www.office.com/launch/word",
    "Microsoft PowerPoint": "https://www.office.com/launch/powerpoint", "Slack": "https://app.slack.com/client", "Discord": "https://discord.com/app", "Notion": "https://www.notion.so", "WhatsApp": "https://web.whatsapp.com", "Telegram": "https://web.telegram.org",
    "Figma": "https://www.figma.com", "ChatGPT": "https://chatgpt.com", "zoom.us": "https://zoom.us", "Zoom": "https://zoom.us", "Netflix": "https://www.netflix.com", "thinkorswim": "https://trade.thinkorswim.com",
}

# Mac apps and folders, opened with "open notes" or "pull up downloads".
APPS = {
    "notes": "Notes", "calendar": "Calendar", "mail": "Mail", "messages": "Messages", "imessage": "Messages",
    "texts": "Messages", "reminders": "Reminders", "finder": "Finder", "calculator": "Calculator", "music": "Music",
    "apple music": "Music", "photos": "Photos", "maps": "Maps", "apple maps": "Maps", "weather": "Weather",
    "stocks": "Stocks", "clock": "Clock", "facetime": "FaceTime", "podcasts": "Podcasts", "books": "Books",
    "news": "News", "apple news": "News", "home": "Home", "voice memos": "Voice Memos", "find my": "Find My",
    "freeform": "Freeform", "preview": "Preview", "text edit": "TextEdit", "textedit": "TextEdit",
    "keynote": "Keynote", "numbers": "Numbers", "pages": "Pages", "app store": "App Store", "shortcuts": "Shortcuts",
    "settings": "System Settings", "system settings": "System Settings", "terminal": "Terminal",
    "activity monitor": "Activity Monitor", "quicktime": "QuickTime Player", "photo booth": "Photo Booth",
    "tv": "TV", "apple tv": "TV", "claude": "Claude", "thinkorswim": "thinkorswim", "tos": "thinkorswim",
    "chrome": "Google Chrome", "google chrome": "Google Chrome", "excel": "Microsoft Excel", "word": "Microsoft Word",
    "powerpoint": "Microsoft PowerPoint", "outlook": "Microsoft Outlook", "teams": "Microsoft Teams", "microsoft word": "Microsoft Word", "microsoft excel": "Microsoft Excel", "microsoft powerpoint": "Microsoft PowerPoint", "microsoft outlook": "Microsoft Outlook",
    "slack": "Slack", "zoom": "zoom.us", "vs code": "Visual Studio Code", "visual studio code": "Visual Studio Code",
}
FOLDERS = {
    "desktop": "Desktop", "downloads": "Downloads", "documents": "Documents", "pictures": "Pictures",
    "screenshots": "Desktop/Screenshots", "applications": "/Applications", "apps": "/Applications", "trash": ".Trash", "trash can": ".Trash",
}

# S&P 500 companies, from https://github.com/datasets/s-and-p-500-companies
COMPANIES = {
    "3m": "MMM", "a o smith": "AOS", "abbott": "ABT", "abbott laboratories": "ABT", "abbvie": "ABBV",
    "accenture": "ACN", "adobe": "ADBE", "advanced micro devices": "AMD", "aflac": "AFL", "agilent": "A",
    "agilent technologies": "A", "air products": "APD", "airbnb": "ABNB", "akamai": "AKAM",
    "akamai technologies": "AKAM", "albemarle": "ALB", "alexandria real estate equities": "ARE",
    "align technology": "ALGN", "allegion": "ALLE", "alliant": "LNT", "alliant energy": "LNT",
    "allstate": "ALL", "alphabet": "GOOGL", "altria": "MO", "amazon": "AMZN", "amcor": "AMCR",
    "ameren": "AEE", "american electric power": "AEP", "american express": "AXP",
    "american international": "AIG", "american tower": "AMT", "american water works": "AWK",
    "ameriprise": "AMP", "ameriprise financial": "AMP", "ametek": "AME", "amgen": "AMGN",
    "amphenol": "APH", "analog devices": "ADI", "aon": "AON", "apa": "APA", "apollo": "APO",
    "apollo global": "APO", "apollo global management": "APO", "apple": "AAPL",
    "applied materials": "AMAT", "applovin": "APP", "aptiv": "APTV", "arch capital": "ACGL",
    "archer daniels midland": "ADM", "ares": "ARES", "ares management": "ARES", "arista": "ANET",
    "arista networks": "ANET", "arthur j gallagher": "AJG", "assurant": "AIZ", "at and t": "T",
    "atmos": "ATO", "atmos energy": "ATO", "autodesk": "ADSK", "automatic data processing": "ADP",
    "autozone": "AZO", "avery dennison": "AVY", "axon": "AXON", "axon enterprise": "AXON",
    "baker hughes": "BKR", "ball": "BALL", "bank of america": "BAC", "baxter": "BAX",
    "baxter international": "BAX", "becton dickinson": "BDX", "berkshire hathaway": "BRK.B",
    "best buy": "BBY", "biogen": "BIIB", "blackrock": "BLK", "blackstone": "BX", "bloom": "BE",
    "news corp": "NWSA", "news corporation": "NWSA", "newscorp": "NWSA", "pg and e corporation": "PCG", "royal caribbean group": "RCL", "mccormick and company": "MKC", "bloom energy": "BE", "bny mellon": "BNY", "boeing": "BA", "booking": "BKNG",
    "boston scientific": "BSX", "bristol myers squibb": "BMY", "broadcom": "AVGO", "broadridge": "BR",
    "broadridge financial": "BR", "broadridge financial solutions": "BR", "brown and brown": "BRO",
    "brown forman": "BF.B", "bunge": "BG", "bunge global": "BG", "bxp": "BXP", "cadence": "CDNS",
    "cadence design": "CDNS", "cadence design systems": "CDNS", "camden property trust": "CPT",
    "capital one": "COF", "cardinal health": "CAH", "carnival": "CCL", "carrier global": "CARR",
    "carvana": "CVNA", "caseys": "CASY", "caterpillar": "CAT", "cboe": "CBOE", "cboe global": "CBOE",
    "cboe global markets": "CBOE", "cbre": "CBRE", "cdw": "CDW", "cencora": "COR", "centene": "CNC",
    "centerpoint": "CNP", "centerpoint energy": "CNP", "cf industries": "CF", "ch robinson": "CHRW",
    "charles river": "CRL", "charles river laboratories": "CRL", "charles schwab": "SCHW",
    "charter communications": "CHTR", "chevron": "CVX", "chipotle": "CMG", "chipotle mexican": "CMG",
    "chipotle mexican grill": "CMG", "chubb": "CB", "church and dwight": "CHD", "ciena": "CIEN",
    "cigna": "CI", "cincinnati financial": "CINF", "cintas": "CTAS", "cisco": "CSCO", "citigroup": "C",
    "citizens financial": "CFG", "clorox": "CLX", "cme": "CME", "cms energy": "CMS", "coca cola": "KO",
    "cognizant": "CTSH", "coherent": "COHR", "coinbase": "COIN", "colgate palmolive": "CL",
    "comcast": "CMCSA", "comfort systems": "FIX", "comfort systems usa": "FIX", "conocophillips": "COP",
    "consolidated edison": "ED", "constellation brands": "STZ", "constellation energy": "CEG",
    "cooper": "COO", "copart": "CPRT", "corning": "GLW", "corpay": "CPAY", "costar": "CSGP",
    "costco": "COST", "crh": "CRH", "crowdstrike": "CRWD", "crown castle": "CCI", "csx": "CSX",
    "cummins": "CMI", "cvs health": "CVS", "d r horton": "DHI", "danaher": "DHR", "darden": "DRI",
    "darden restaurants": "DRI", "datadog": "DDOG", "davita": "DVA", "deckers": "DECK",
    "deckers brands": "DECK", "deere": "DE", "dell": "DELL", "dell technologies": "DELL", "delta": "DAL",
    "delta air": "DAL", "delta air lines": "DAL", "devon": "DVN", "devon energy": "DVN", "dexcom": "DXCM",
    "diamondback": "FANG", "diamondback energy": "FANG", "digital realty": "DLR", "dollar general": "DG",
    "dollar tree": "DLTR", "dominion": "D", "dominion energy": "D", "dominos": "DPZ", "doordash": "DASH",
    "dover": "DOV", "dte energy": "DTE", "duke energy": "DUK", "dupont": "DD", "eaton": "ETN",
    "ebay": "EBAY", "echostar": "ECHO", "ecolab": "ECL", "edison international": "EIX",
    "edwards lifesciences": "EW", "elevance": "ELV", "elevance health": "ELV", "eli lilly": "LLY",
    "emcor": "EME", "emerson": "EMR", "emerson electric": "EMR", "entergy": "ETR", "eog resources": "EOG",
    "eqt": "EQT", "equifax": "EFX", "equinix": "EQIX", "erie indemnity": "ERIE",
    "essex property trust": "ESS", "estee lauder": "EL", "everest": "EG", "evergy": "EVRG",
    "everpure": "P", "eversource": "ES", "eversource energy": "ES", "exelon": "EXC",
    "expand energy": "EXE", "expedia": "EXPE", "expeditors": "EXPD", "expeditors international": "EXPD",
    "extra space storage": "EXR", "exxonmobil": "XOM", "f5": "FFIV", "factset": "FDS",
    "fair isaac": "FICO", "fastenal": "FAST", "federal realty investment trust": "FRT",
    "fedex freight": "FDXF", "ferguson": "FERG", "ferguson enterprises": "FERG",
    "fidelity national information": "FIS", "fidelity national information services": "FIS",
    "fifth third bancorp": "FITB", "first solar": "FSLR", "firstenergy": "FE", "fiserv": "FISV",
    "flex": "FLEX", "ford": "F", "ford motor": "F", "fortinet": "FTNT", "fortive": "FTV", "fox": "FOXA",
    "franklin": "BEN", "franklin resources": "BEN", "freeport mcmoran": "FCX", "garmin": "GRMN",
    "gartner": "IT", "ge aerospace": "GE", "ge healthcare": "GEHC", "ge vernova": "GEV",
    "gen digital": "GEN", "generac": "GNRC", "general dynamics": "GD", "general mills": "GIS",
    "general motors": "GM", "genuine parts": "GPC", "gilead": "GILD", "gilead sciences": "GILD",
    "global payments": "GPN", "globe life": "GL", "godaddy": "GDDY", "goldman sachs": "GS",
    "halliburton": "HAL", "hartford": "HIG", "hasbro": "HAS", "hca healthcare": "HCA",
    "healthpeak properties": "DOC", "henry schein": "HSIC", "hershey": "HSY",
    "hewlett packard enterprise": "HPE", "hilton": "HLT", "hilton worldwide": "HLT", "home depot": "HD",
    "honeywell aerospace": "HONA", "honeywell technologies": "HON", "hormel": "HRL", "hormel foods": "HRL",
    "host hotels": "HST", "host hotels and": "HST", "host hotels and resorts": "HST", "howmet": "HWM",
    "howmet aerospace": "HWM", "hp": "HPQ", "hubbell": "HUBB", "humana": "HUM",
    "huntington bancshares": "HBAN", "huntington ingalls": "HII", "huntington ingalls industries": "HII",
    "ibm": "IBM", "idex": "IEX", "idexx": "IDXX", "idexx laboratories": "IDXX",
    "illinois tool works": "ITW", "illumina": "ILMN", "incyte": "INCY", "ingersoll rand": "IR",
    "insulet": "PODD", "intel": "INTC", "interactive brokers": "IBKR", "intercontinental exchange": "ICE",
    "international flavors and fragrances": "IFF", "international paper": "IP", "intuit": "INTU",
    "intuitive surgical": "ISRG", "invesco": "IVZ", "invitation homes": "INVH", "iqvia": "IQV",
    "iron mountain": "IRM", "jabil": "JBL", "jack henry and associates": "JKHY", "jacobs": "J",
    "jacobs solutions": "J", "jb hunt": "JBHT", "jm smucker": "SJM", "johnson and johnson": "JNJ",
    "johnson controls": "JCI", "jpmorgan": "JPM", "jpmorgan chase": "JPM", "keurig dr pepper": "KDP",
    "keycorp": "KEY", "keysight": "KEYS", "keysight technologies": "KEYS", "kimberly clark": "KMB",
    "kimco": "KIM", "kimco realty": "KIM", "kinder morgan": "KMI", "kkr": "KKR", "kla": "KLAC",
    "kraft heinz": "KHC", "kroger": "KR", "l3harris": "LHX", "labcorp": "LH", "lam research": "LRCX",
    "las vegas sands": "LVS", "leidos": "LDOS", "lennar": "LEN", "lennox": "LII",
    "lennox international": "LII", "linde": "LIN", "live nation": "LYV",
    "live nation entertainment": "LYV", "lockheed martin": "LMT", "loews": "L", "lowes": "LOW",
    "lululemon": "LULU", "lululemon athletica": "LULU", "lumentum": "LITE", "lyondellbasell": "LYB",
    "m and t bank": "MTB", "marathon": "MPC", "marathon petroleum": "MPC", "marriott": "MAR",
    "marriott international": "MAR", "marsh mclennan": "MRSH", "martin marietta": "MLM",
    "martin marietta materials": "MLM", "marvell": "MRVL", "marvell technology": "MRVL", "masco": "MAS",
    "mastercard": "MA", "mccormick": "MKC", "mcdonalds": "MCD", "mckesson": "MCK", "medtronic": "MDT",
    "merck": "MRK", "meta": "META", "meta platforms": "META", "metlife": "MET", "mettler toledo": "MTD",
    "mgm resorts": "MGM", "microchip": "MCHP", "microchip technology": "MCHP", "micron": "MU",
    "micron technology": "MU", "microsoft": "MSFT", "mid america apartment communities": "MAA",
    "moderna": "MRNA", "mondelez": "MDLZ", "mondelez international": "MDLZ", "monolithic power": "MPWR",
    "monolithic power systems": "MPWR", "monster beverage": "MNST", "moodys": "MCO",
    "morgan stanley": "MS", "mosaic": "MOS", "motorola": "MSI", "motorola solutions": "MSI",
    "msci": "MSCI", "netapp": "NTAP", "netflix": "NFLX", "newmont": "NEM", "nextera": "NEE",
    "nextera energy": "NEE", "nike": "NKE", "nisource": "NI", "nordson": "NDSN", "norfolk southern": "NSC",
    "northern trust": "NTRS", "northrop grumman": "NOC", "norwegian cruise": "NCLH",
    "norwegian cruise line": "NCLH", "nrg energy": "NRG", "nucor": "NUE", "nvidia": "NVDA", "nvr": "NVR",
    "nxp semiconductors": "NXPI", "occidental": "OXY", "occidental petroleum": "OXY", "okta": "OKTA",
    "old dominion": "ODFL", "omnicom": "OMC", "on semiconductor": "ON", "oneok": "OKE", "oracle": "ORCL",
    "oreilly": "ORLY", "oreilly automotive": "ORLY", "otis": "OTIS", "otis worldwide": "OTIS",
    "paccar": "PCAR", "packaging corporation of america": "PKG", "palantir": "PLTR",
    "palantir technologies": "PLTR", "palo alto": "PANW", "palo alto networks": "PANW",
    "parker hannifin": "PH", "paychex": "PAYX", "paypal": "PYPL", "pentair": "PNR", "pepsico": "PEP",
    "pfizer": "PFE", "pg and e": "PCG", "philip morris": "PM", "philip morris international": "PM",
    "phillips 66": "PSX", "pinnacle west capital": "PNW", "pnc financial": "PNC",
    "pnc financial services": "PNC", "ppg industries": "PPG", "ppl": "PPL", "principal financial": "PFG",
    "procter and gamble": "PG", "progressive": "PGR", "prologis": "PLD", "prudential": "PRU",
    "prudential financial": "PRU", "ptc": "PTC", "public service": "PEG",
    "public service enterprise": "PEG", "public storage": "PSA", "pultegroup": "PHM", "qnity": "Q",
    "qnity electronics": "Q", "qualcomm": "QCOM", "quanta": "PWR", "quanta services": "PWR",
    "quest diagnostics": "DGX", "ralph lauren": "RL", "raymond james": "RJF",
    "raymond james financial": "RJF", "realty income": "O", "reddit": "RDDT", "regency centers": "REG",
    "regeneron": "REGN", "regeneron pharmaceuticals": "REGN", "regions": "RF", "regions financial": "RF",
    "republic services": "RSG", "resmed": "RMD", "revvity": "RVTY", "robinhood": "HOOD",
    "robinhood markets": "HOOD", "rocket": "RKT", "rockwell": "ROK", "rockwell automation": "ROK",
    "rollins": "ROL", "roper technologies": "ROP", "ross": "ROST", "ross stores": "ROST",
    "royal caribbean": "RCL", "rtx": "RTX", "s and p": "SPGI", "s and p global": "SPGI",
    "salesforce": "CRM", "sandisk": "SNDK", "sba communications": "SBAC", "schlumberger": "SLB",
    "seagate": "STX", "seagate technology": "STX", "sempra": "SRE", "servicenow": "NOW",
    "sharkninja": "SN", "sherwin williams": "SHW", "simon property": "SPG", "skydance": "SKYD",
    "skyworks": "SWKS", "skyworks solutions": "SWKS", "smurfit westrock": "SW", "snap on": "SNA",
    "solventum": "SOLV", "southern": "SO", "southwest airlines": "LUV", "stanley black and decker": "SWK",
    "starbucks": "SBUX", "state street": "STT", "steel dynamics": "STLD", "steris": "STE",
    "stryker": "SYK", "supermicro": "SMCI", "synchrony": "SYF", "synchrony financial": "SYF",
    "synopsys": "SNPS", "sysco": "SYY", "t mobile": "TMUS", "t mobile us": "TMUS", "t rowe price": "TROW",
    "take two interactive": "TTWO", "tapestry": "TPR", "targa": "TRGP", "targa resources": "TRGP",
    "target": "TGT", "te connectivity": "TEL", "teledyne": "TDY", "teledyne technologies": "TDY",
    "teradyne": "TER", "tesla": "TSLA", "texas instruments": "TXN", "texas pacific land": "TPL",
    "textron": "TXT", "thermo fisher": "TMO", "thermo fisher scientific": "TMO", "tjx": "TJX",
    "tko": "TKO", "tractor supply": "TSCO", "trane": "TT", "trane technologies": "TT", "transdigm": "TDG",
    "travelers": "TRV", "trimble": "TRMB", "truist": "TFC", "truist financial": "TFC", "twilio": "TWLO",
    "tyler": "TYL", "tyler technologies": "TYL", "tyson": "TSN", "tyson foods": "TSN", "uber": "UBER",
    "udr": "UDR", "ulta": "ULTA", "ulta beauty": "ULTA", "union pacific": "UNP", "united airlines": "UAL",
    "united parcel service": "UPS", "united rentals": "URI", "unitedhealth": "UNH",
    "universal health": "UHS", "universal health services": "UHS", "us bancorp": "USB", "valero": "VLO",
    "valero energy": "VLO", "veeva": "VEEV", "veeva systems": "VEEV", "ventas": "VTR", "veralto": "VLTO",
    "verisign": "VRSN", "verisk analytics": "VRSK", "verizon": "VZ", "vertex": "VRTX",
    "vertex pharmaceuticals": "VRTX", "vertiv": "VRT", "viatris": "VTRS", "vici properties": "VICI",
    "visa": "V", "vistra": "VST", "vivmark residential": "VMRK", "vulcan": "VMC",
    "vulcan materials": "VMC", "vylor": "VYLR", "w r berkley": "WRB", "w w grainger": "GWW",
    "wabtec": "WAB", "walmart": "WMT", "walt disney": "DIS", "waste": "WM", "waste management": "WM",
    "waters": "WAT", "wec energy": "WEC", "wells fargo": "WFC", "welltower": "WELL",
    "west pharmaceutical": "WST", "west pharmaceutical services": "WST", "western digital": "WDC",
    "weyerhaeuser": "WY", "williams": "WMB", "williams sonoma": "WSM", "willis towers watson": "WTW",
    "workday": "WDAY", "wynn": "WYNN", "wynn resorts": "WYNN", "xcel": "XEL", "xcel energy": "XEL",
    "xylem": "XYL", "yum brands": "YUM", "zebra": "ZBRA", "zebra technologies": "ZBRA",
    "zimmer biomet": "ZBH", "zoetis": "ZTS",}
