"""Words the microphone gets wrong, put right by what's in front of you: "make that bowl" in a document is "make that bold".

What it hears wrong everywhere is in vocab.py, and names are in names.py. Each of these needs the whole sentence or the words around it to fit.
"""

import re

import controls

WRITING = r"docs\.google|slides\.google|notion\.|overleaf|officeapps|mail\.google|//keep\.google"
IN_FRONT = {  # where each kind of mistake is put right: the page, or the app
    "a chart": r"tradingview\.com|finviz\.com", "writing": rf"{WRITING}|com\.apple\.(?:Notes|TextEdit|iWork\.Pages)|com\.microsoft\.(?:Word|Outlook)", "a video": r"youtube\.com/(?:watch|shorts)|netflix|hulu|disneyplus|primevideo|vimeo|twitch",
    "a store": r"//(?:[\w-]+\.)*(?:amazon|walmart|target|ebay|etsy|bestbuy|costco|homedepot|lowes|nike|dickssportinggoods|pgatoursuperstore|golfgalaxy|titleist|publix|harristeeter|apple)\.com", "music": r"spotify|music\.apple|com\.apple\.Music",
    "a feed": r"linkedin\.com|//(?:www\.)?(?:x|twitter|facebook|instagram|reddit|threads)\.(?:com|net)", "a search": r"google\.com/search",
}
START = r"^((?:(?:okay|ok|now|and|alright|all right|so|please|shannon|hey|can you)[\s,]+)*)"
ENDS = r"(?=[\s.!]*$|,? (?:and|then|center|underline|italicize|highlight)\b)"
RULES = [(where, re.compile(heard, re.I), meant) for where, heard, meant in (
    # anywhere
    ("away from Claude", r"^(?:i'll|i will|you'll|you) (?=(?:go back to (?!bed\b|sleep\b|work\b|school\b|it\b)|go to the (?:next|last|first|previous)|pull up|turn (?:on|off|up|down)|put on|switch (?:it|to|this)|close (?:this|that|it)|scroll|skip (?:this|ahead|back|to)|search)\b(?!.*\b(?:later|tomorrow|tonight|soon|when|after|if|once|next week)\b))(\w)", lambda match: match[1].upper()),
    ("away from Claude", r"(?<=\w)((?:,? and)? then|,? and) i'll (?=(?:make|go|pull|open|put|turn|switch|play|close|scroll|set|click)\b)", " and "), ("a chart", r"\bmake it an? (?=(?-i:[A-Z]{2,4})\b)", "make it "), ("away from Claude", r"\bmake it an? (?=(?:MNQ|MES|MCL|MGC|NQ|ES|CL|GC|SPY|QQQ)\b)", "make it "),
    ("", r"^i'll right,? (?=(?:switch|go|pull|open|let's|now|make|put|turn|so|play|next|close|show)\b)", "Alright "), ("", r"^(?:row|ro|roe|brow|brah|bra|grow|rowe)[\s,]+(?=(?:what|who|when|where|how|why|is|pull up|open|go to|put on|play|turn|show me|switch|make|close|skip|search|look|find|let's|can you|just)\b)(\w)", lambda match: match[1].upper()), ("", r"^(?:romate|ro mate|rome ate|room ate|roommate),? (?=(?:this|it|that)\b)", "Make "),
    ("", r"\b(?:seether|see there|see their) doing\b", "see how they're doing"), ("", r"^i'm (?=go back\b)(\w)", lambda match: match[1].upper()), ("", r"^(?:roaches|roach|rogers|roger|brochures?)[\s,]+(?=(?:put|pull|go|open|make|play|turn|skip|switch|show|close)\b)(\w)", lambda match: match[1].upper()),
    ("", r"(?<=\w)(?:,? and)? then i make (?:an? |it )?(?=(?:MNQ|MES|MCL|MGC|NQ|ES|CL|GC|SPY|QQQ)\b)", " and make it "), ("", r"\b(he|she|they) toss(?:es)? about\b", r"\1 talks about"), ("", r"\b(of|at|hits?|reach(?:es)?|above|below|past|under|over) ([1-9]), 1(\d\d)\b(?!,)", r"\1 \2\3"),
    ("", r"\b(panther|falcon|cowboy|raven|steeler|packer|laker|celtic|gamecock|hornet|hurricane|yankee|dodger|bronco|bengal|buccaneer|texan|jaguar|seahawk|cardinal|viking|dolphin|patriot) (?=(?:score|schedule|roster|highlights|record|stats|standings)\b)", lambda match: f"{match[1].capitalize()}s "), ("", r"\b(chart|minute|daily|hourly|weekly|minutes?) (of|on|for) the S(?=[\s.,?!]|$)(?!,? ?(?:&|and|n) ?P\b)", r"\1 \2 ES"),
    ("", r"\b(panther|falcon|cowboy|eagle|giant|raven|steeler|packer|saint|brave|warrior|laker|celtic|tiger|gamecock|bulldog|hornet|hurricane|yankee|dodger|bronco|bengal|brown|lion|bear|viking|buccaneer|commander|patriot|dolphin|bill|jet|colt|texan|jaguar|titan|charger|raider|chief|ram|seahawk|cardinal)'s (?=(?:score|game|schedule|roster|highlights|record|stats|standings)\b)", lambda match: f"{match[1].capitalize()}s "),
    ("", r"^(?:hit|hid|yet|kit|bet) me (?=(?:the|a|an|some|my) (?:phone|number|directions|chart|weather|news|price|address)\b)", "Get me "), ("", r"\b([1-9]), ?100 (?=(?:day|period|week|ema|sma)\b)", r"\g<1>00 "), ("", r"\btight(?:er)? list\b|\btidal list\b", "Titleist"), ("", r"\bQQQQ+\b", "QQQ"),
    ("", r"^(?:fill|chill|sho|shew|shown|feel|shall) me (?=(?:(?:the|some|only|just) )?(?:ones?|more|pictures|videos|how|what|my)\b)", "Show me "), ("", r"^was the next (?=(?:fed|fomc|cpi|jobs|earnings|meeting|game|flight|tournament)\b)", "When's the next "), ("", START + r"but on (?=(?:the|a) (?:news|music|game|radio|tv|song|movie|podcast|playlist)\b)", r"\1Put on "),
    ("a chart", r"\b(switch|change|flip|go|move)( it)?( over)? to tess?a\b", r"\1\2\3 to Tesla"), ("a chart", r"^we're (?=(?:support|resistance)\b)", "Where's "),
    ("", START + r"(?:but|putt|pud) on (?=(?:some|my) (?!(?:days?|nights?|mornings?|occasions?|levels?|weekends?|other|own|part|way|mind|side|phone|computer)\b)\w+(?: [\w']+){0,2}[\s.!]*$)", r"\1Put on "),
    ("", r"\b(?:soo|sue),? she\b|\bsoo,? shi\b|\bso,? she(?= (?:spots?|places?|bars?|restaurants?|near|rolls?|joints?)\b)", "sushi"),
    ("", START + r"(?:frink|shriek|fringe|rink|drink|brink) (?=(?:this|that|the|my) (?:window|browser|safari)\b)", r"\1Shrink "),
    ("", r"\bold[- ]school hop\b", "old school hip hop"),
    ("", START + r"(?:green|cream|scream|screaming|street|spring|scheme|screened) ?-?(?:shot|shut|shots|chat) (?=(?:this|that|it|my screen)\b)", r"\1Screenshot "),
    ("", START + r"(?:need|meet|newt|mew|moot|meat|neat) (?=(?:this|it|that)(?:,| and | then ))", r"\1Mute "),
    ("", r"\b(?:jet ?mail|jee ?mail|gee ?mail|jemail|gmale)\b", "Gmail"), ("", r"\b(?:asbn|esbn|espm|esbm|aspn|e\.s\.p\.n)\b", "ESPN"), ("", r"\bt-times\b", "tee times"), ("", r"\bto-dos?\b(?= list)", "to do"),
    ("", START + r"(show me|pull up|bring up|open|give me|get me|find me), (?=(?-i:[A-Z]))", r"\1\2 "),
    ("", r"\b(closest|nearest) ([\w']+(?: [\w']+){0,3}?) in the (?=(?:closest|nearest)\b)", r"\1 \2 and the "),
    ("", r"(?<=\d) (?=prime only\b)", ", "), ("", r"(?<= on amazon) (?=(?:only|just|under|over|with|that) )|(?<=\bonly prime) (?=(?:under|over|with)\b)", ", "),
    ("", START + r"close the (?:south|sout)(?=[\s.!]*$)", r"\1Close this out"),
    ("", START + r"is my wife,? (?:ionq|i ?on|eye on|high on|on|ion|fi on)(?=[\s.!?]*$)", r"\1Is my wifi on"),
    ("", r"\bwho's palantir(?: for)? (?=the [A-Z])", "Who's pitching for "),
    ("", r"(?-i:\bT)[- ]times?\b|(?<=\bmy )tea time\b|(?<=\bour )tea time\b|(?<=\bbook a )tea time\b|(?<=\bnext )tea time\b|(?<=\bget a )tea time\b|\btea time(?= (?:is )?(?:at|for) \d)", "tee time"),
    ("", START + r"(?:hue|cue|q|hugh|cute) up (?=\w)", r"\1Queue up "),
    ("", r"^(?:john and|jan and|shan and|shawn and|sean and|shane and|shannen|channon|shanin)[\s,]+(?=(?:be quiet|stop(?: talking| reading)?|pause|wait|hold on|hush|quiet|mute|unmute)[\s.!]*$)", "Shannon, "),
    ("", r"^(shannon)[\s,]+(?:paws|pause)(?=[\s.!]*$)", r"\1, pause"),
    ("", r"\bun ?ready nails?\b|\bunread e-? ?nails?\b", "unread emails"), ("", r"(?<=\bgo to )nvidia mail\b|(?<=\bopen )nvidia mail\b|(?<=\bcheck )nvidia mail\b", "my Gmail"),
    ("", START + r"(?:hope in|hoping|hope an|oh pin) my (?=\w)", r"\1Open my "), ("", r"\bclums? and (?=(?:tickets?|football|games?|tigers?|basketball|baseball|stadium|university|schedule|scores?)\b)", "Clemson "),
    ("", r"\bcusco(?=,? and (?:search|look|find|get)\b)|(?<=\bopen )cusco\b|(?<=\bon )cusco\b(?=[\s.!]*$)", "Costco"), ("", START + r"but my mac ?on (?=do not disturb\b)", r"\1Put my Mac on "),
    ("", r"\bscott(?:y|ie) she(?:ff|ph|f)(?:a|er|la|ler|ller|fler)?('s)?(?![\w'])", r"Scottie Scheffler\1"), ("", r"\bthe 7 one\b", "the second one"), ("", r"\bin reply (?=(?:saying|that says|and say|with)\b)", "and reply "),
    ("a video", START + r"(?:eat|feed|beat|seed|heat|each) it up\b(?=,? (?:and|then)\b|[\s.!]*$)", r"\1Speed it up"),
    # with a chart up
    ("a chart", START + r"(is it|is this|are we|is the market) up to date\b", r"\1\2 up today"),
    ("a chart", r"\bmy (?:heather|hether|udder|mother) (?=(?:chart|tab|one|screen|window)s?\b)", "my other "),
    ("a chart", r"(?<=\bwith )(?:a|eye|i|hi) ?b\.?m\b\.?|(?<=\bup )(?:a|eye|i|hi) ?b\.?m\b\.?|(?<=\bof )(?:a|eye|i|hi) ?b\.?m\b\.?|(?<=\bto )(?:a|eye|i|hi) ?b\.?m\b\.?", "IBM"),
    ("a chart", START + r"(how's|how is|where's|what's|check|pull up|show me) the (?:various|vicks|vics|vic's|(?<!what's the )fix|vex|(?<!what's the )mix|bix|wicks)(?=(?: (?:looking|doing|at|today|now|trading|right now))*[\s.!?]*$)", r"\1\2 the VIX"),
    ("a chart", r"\b(?:a |the )?(?:ben ?q|min ?q|em and q|m and q|mn queue|mnqueue)\b", "MNQ"),
    ("a chart", r"^who(?:'s| is)?(?: the)? (?:sell|seal|cell|c\.? ?e\.? ?o\.?)(?: of)? this (?:company|stock)", "Who's the CEO of this company"),
    ("a chart", r"(?<=\bdo )(?:me yes|em yes|m yes|emmy s)(?=\W*$)|(?<=\bto )(?:me yes|em yes|m yes|emmy s)(?=\W*$)|(?<=\bup )(?:me yes|em yes|m yes|emmy s)(?=\W*$)", "MES"),
    ("a chart", START + r"(?:he knew|pin me|paying me|bing me|thing me|being me|hang me) when (?=(?:this|it|that|(?-i:[A-Z]{2,5}))\b.*\d)", r"\1Ping me when "),
    ("a chart", r"\bthe (?:hey dude|heap map|heat mat|hit map|heed map|eat map|he map)(?=\W*$)", "the heat map"),
    # from two more lists, read out loud
    ("", r"^((?:shannon,? )?remind me) like (?=(?:an?|half an?|\d+|two|three|five|ten|twenty|thirty) (?:hours?|minutes?)\b)", r"\1 in "), ("", r"\b(play some|put on some|throw on some) (?:offi|off eye|low fi|loaf eye|lo-?fie)\b", r"\1 lofi"), ("", r"^and you (?=(?:look up|pull up|open|search|find|play|show me|go to|remind me|check|close|turn|set)\b)", "Can you "),
    ("", r"^(?:ticks|tex|texts|tax|techs) (?=(?:my \w+|mom|dad|(?-i:[A-Z])\w+) (?:i'm|i'll|i am|that|saying|hey|we're|we'll|are|can|do|on my way|happy|good)\b)", "Text "),
    ("", r"^but (?=\S.{1,24}? on (?:the (?:left|right)|one side)\b)", "Put "), ("", r"^but on (?=(?:the (?:master|new|latest|highlights)|some (?:music|jazz|lo-?fi|songs|tunes|country|rap|hip ?hop|beats|rock|golf|highlights)|my (?:playlist|liked|music|workout)|a (?:movie|podcast|song|playlist))\b)", "Put on "), ("", r"\b(the) master's (?=(?:highlights|leaderboard|tournament|final|final round|coverage|live|scores?)\b)", r"\1 Masters "),
    ("", r"\b(and|except|but|open|to|or|close|my) (?:jamiel|jamil|jimail|jameel|jamal(?= tab))\b", r"\1 Gmail"), ("", r"^at (?=an? (?:\w+ ){0,2}(?:appointment|meeting|event|reminder|call|interview) (?:on|at|for|to) (?:\S+ )*?(?:at|to my calendar)\b(?!.*\b(?:he|she|they|we|i)\b))", "Add "),
    ("", r"^(search|look on|check|go to|open) in ?-?d(?:eed)?(?= (?:for|and)\b)", r"\1 Indeed"), ("", r"\b(?:kaka|kacky|cacky|kakki|cocky) (?=(?:golf |dress |cargo )?(?:pants|shorts|chinos|joggers|hat)\b)", "khaki "), ("", r"^(?:thame|they|pay|plain|clay|lay|played|place|blame|flame|slay|player|plate|spray) (?:my|i) liked? songs(?= and (?:shuffle|play|turn)|[\s.!]*$)", "Play my liked songs"), ("", r"^(play|shuffle|start|put on|queue)((?: up)?) (?:my|i) like songs\b", r"\1\2 my liked songs"),
    ("", r"\bin ?q ?as\b(?=,? (?:and|or)\b)", "NQ, ES"), ("", r"\b(?:forks|forrest|four x|forest|ferrex|fork's) factory\b", "Forex Factory"), ("", r"\b(long|short) (?:AS|yes|is)(?= (?:at|from) \d)", r"\1 ES"),
    # where you're writing
    ("writing", START + r"at (?=(?:a|an|the) (?:page break|comment|table|link|picture|image|header|footer|footnote|row|column|bullet|checklist|line break|divider|heading)s?[\s.!]*$)", r"\1Add "),
    ("writing", START + r"(?:make|made|makes) (that|this|it|these|them|those) (?:bowl|bolt|bull|ball|bowled|boat|bald|bol)(?=[\s.!]*$|,? and\b)", r"\1Make \2 bold"),
    ("writing", START + r"(?:make|made|makes) (that|this|it|these|them|those) (?:bowl|bolt|bull|ball|bowled|boat|bald|bol) (?=(?:center|underline|italicize|highlight)\b)", r"\1Make \2 bold, "),
    ("writing", START + r"(?:fold|bowl|bolt|bald|hold|gold|boulder) (that|this|it)" + ENDS, r"\1Bold \2"),
    ("writing", r"^(?:right|rite|wright) (?:by|buy|bye) (?!(?:the|my|his|her|their|our|a|an|it|me|him|them|you)\b)(?=\w)", "Write buy "),
    # with a video up
    ("a video", START + r"(?:hit|skip|keep|kick|skit|skipped|get) (?:the|this|that|these) (?:sad|said|add|adds|sat|fad|bad)(?=[\s.!]*$)", r"\1Skip this ad"),
    ("a video", START + r"(?:low|glow|blew|flow|plow) (this|that|it) up(?=[\s.!]*$)", r"\1Blow \2 up"),
    ("a video", START + r"(?:tempt|jumped|chump|dumped|junk|jumps|pump|gym) (?:to|too|two) (?=(?:where|when|the (?:part|end|bit|section|start|beginning)|\d)\b)", r"\1Jump to "),
    ("a video", START + r"(?:before|forth|four|for|go four|go for|go before) (?=\d+ (?:seconds?|minutes?)[\s.!]*$)", r"\1Go forward "),
    ("a video", START + r"(?:at|hat|have|hath|halves|laugh) speed(?=[\s.!]*$)", r"\1Half speed"),
    # on a store's page
    ("a store", r"\b(?:tight ?list|title ?list|tidal ?list|tite list)\b", "Titleist"),
    ("a store", START + r"(?:hold|go to|open|show me|goat|pull up|check) (?:my|the) (?:card|car|kart|court)(?=[\s.!]*$)", r"\1Go to my cart"),
    # music, feeds and searches
    ("music", START + r"(?:they'll|they will|dope|doe|don) play (this|that)(?: (?:one|song|track))? (?:again|anymore)(?=[\s.!]*$)", r"\1Don't play \2 one again"),
    ("a feed", r"\b(to (?:the|my)) fed(?=[\s.!]*$)", r"\1 feed"),
    ("a search", r"^chopping(?=[\s.!]*$)", "Shopping"),
)]


def put_right(text):
    """What you said, with what it heard wrong put right for the app or page in front of you."""
    here, straight = f"{controls.FRONT.get('page') or ''} {controls.FRONT.get('app') or ''}", text.replace("\u2019", "'")
    fits = {"", *(() if controls.CLAUDE_APP.search(controls.FRONT.get("app") or "") else ("away from Claude",)), *(where for where, which in IN_FRONT.items() if re.search(which, here, re.I))}
    for where, heard, meant in RULES:
        if where in fits:
            straight = heard.sub(meant, straight)
    return straight if straight != text.replace("\u2019", "'") else text
