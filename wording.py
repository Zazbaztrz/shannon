"""The same request, put another way. "Show me where the VIX is" is a chart of the VIX, and "map out a route to Savannah" is directions.

first(text) is for sentences that would be taken for something else, so it goes ahead of the rest. instead(text) is for the ones nothing
else knows what to do with. Both give back a plainer sentence that Shannon knows already (or what to do), and all her usual rules apply to it.
To teach her another way of saying something, add a line to FIRST or INSTEAD.
"""

import re

import controls

THIS = r"(?:it|this|that|these|those|them|one|something|everything|anything|him|her|he|she|they|we|you|i)"  # nothing to go by
PLACES = (  # what you'd want directions to, rather than an answer
    r"airport|beach|mall|hospital|stadium|arena|station|terminal|ferry|harbor|marina|pier|port|bridge|park|zoo|aquarium|museum|library|church|school|college|university|campus|gym|bank|hotel|courthouse|dmv|post office|police station|"
    r"fire station|golf course|country club|driving range|coliseum|theater|theatre|cinema|downtown|plantation|lighthouse|fort|island|lake|trail|town|city|county|market|store|grocery store|gas station|pharmacy|office|dentist|barber|vet|restaurant|bar")
FOR_CLAUDE = re.compile(  # finding one of these takes thinking, or it's about what you're working on
    r"\b(?:way|bug|error|typo|pattern|reason|problem|mistake|difference|better|solution|fix|name|title|word|words|phrase|time|slot|day|date|balance|place in|out|cause|root|issue|gap|flaw|hole|loophole|edge|idea|angle|middle ground|compromise|examples?|definition|synonyms?|rhymes?|metaphor|analogy|quote|"
    r"my|our|this|that|these|those|it|its|them|their)\b", re.I)
PRIVATE = re.compile(  # "look up my order" is yours, and "look up a workout for my back" isn't
    r"^(?:for |up )?(?:my|our|mine)\b|\b(?:will|can|could|would) you\b|\b(?:in|on|from|through) (?:my|our)\b|\b(?:we|you|he|she|they) (?:made|built|sent|wrote|did|gave|said|had|have|talked|asked)\b|\bi (?:made|built|sent|wrote|gave|said|asked)\b|"
    r"\bmy (?:inbox|e-?mails?|files?|notes?|drafts?|messages?|texts?|resume|order|orders|account|calendar|schedule|client|clients|portfolio|positions?|code|project|repo|readme|memo|homework|class|professor|boss)\b", re.I)
THEN_MORE = re.compile(r"\b(?:and|then) (?:tell|explain|summari[sz]e|compare|write|send|give|let me know|add|save|put|email|text|make|create)\b", re.I)
MARKET = r"(?:the )?(?:whole |overall |stock )?(?:market|markets|stocks|stock market|indexes|indices)"
WHEN = r"(?: (?:today|yesterday|this (?:morning|week|afternoon)|last week|on the day|the day|the week|so far|after hours|overnight|at the close|right now))*"
CLOCK = r"(?:\d{1,2}(?::\d\d)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|noon|midnight)"
DAY = r"(?:today|tonight|tomorrow|(?:this |next )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|the \d{1,2}(?:st|nd|rd|th)|(?:january|february|march|april|may|june|july|august|september|october|november|december) \d{1,2}(?:st|nd|rd|th)?)"
KEEPS_YOUR_TABS = {"Safari", "Google Chrome", "Firefox", "Arc", "Microsoft Edge", "Brave Browser", "Opera", "Vivaldi"}


def trades(name):
    """What to call it on a chart, when it's something that trades for certain: "the VIX"."""
    import commands

    plain = commands.norm(name)
    return name if plain in commands.SYMBOLS or re.sub(r"^the ", "", plain) in commands.SYMBOLS else None


def a_chart(match):
    return trades(match["n"]) and f"pull up a chart of {match['n']}"


def a_company(name):
    """"Show me Constellation Energy": the full name of one that trades."""
    import commands
    import companies

    known = companies.look_up(commands.norm(name))
    return known and known.symbol and f"pull up a chart of {name}"


def its_day(match):
    return trades(match["n"]) and f"how's {match['n']} doing"


def its_earnings(match):
    return trades(match["n"]) and f"when does {match['n']} report earnings"


def its_ticker(match):
    return f"what's the ticker for {match['n']}"


def look_it_up(match):
    words = match["q"]
    return None if FOR_CLAUDE.search(words) or THEN_MORE.search(words) or len(words.split()) < 2 else f"search for {words}"


def on_that_site(match):
    import commands

    return commands.simple_name(match["s"]) in commands.SITE_SEARCH and f"search {match['s']} for {match['q']}"


def costs(match):
    words = re.sub(r"^(?:a|an|the|some) ", "", match["n"], flags=re.I)
    return None if re.fullmatch(THIS, match["n"], re.I) or FOR_CLAUDE.search(words) or len(words.split()) > 7 else f"how much is {match['n']}" if knows(f"how much is {match['n']}") else f"search for {words} price"


ABOUT_YOU = re.compile(r"\b(?:my|our|your|this|that|these|those|it|its|he|she|they|them|we|us|you|i|i'm|me|him|her|his|their|here)\b", re.I)
YOURS_TO_KNOW = re.compile(r"\b(?:meeting|class|appointment|practice|interview|party|dinner|lunch|breakfast|brunch|call|shift|lesson|exam|test|quiz|due|deadline|reservation|flight|train|bus|ride|pickup|delivery|package|wedding|service|mass|rehearsal)\b", re.I)


def find_out(match):
    return None if re.search(r"\bthe sun (?:sets?|rises?|goes|comes|going|coming)\b", match["q"], re.I) or ABOUT_YOU.search(match["q"]) or THEN_MORE.search(match["q"]) else f"look up {match['q']}"


def what_time(match):
    return None if ABOUT_YOU.search(match["q"]) or YOURS_TO_KNOW.search(match["q"]) else f"google what time {match['q']}"


def about_a_team(match):
    import right_now

    said = match.string
    team = re.search(rf"\b{right_now.TEAM}\b", said, re.I)
    named = team and re.sub(r"^the ", "", team.group(), flags=re.I)[:1].isupper()  # "50 bucks" isn't the Bucks
    return named and not ABOUT_YOU.search(said) and not re.search(r"\b(?:odds|spread|favou?red|bet|betting|line|money ?line|over ?under|why|think|should|will|would|could)\b", said, re.I) and f"google {said}"


MOODS = {
    "relaxing": "relaxing music", "chill": "chill music", "calm": "calm music", "calming": "calming music", "peaceful": "peaceful music", "soothing": "soothing music", "upbeat": "upbeat music", "happy": "happy music", "sad": "sad songs",
    "romantic": "romantic music", "energetic": "energetic music", "funny": "funny videos", "hilarious": "funny videos", "interesting": "interesting documentary", "educational": "educational videos", "motivational": "motivational video",
    "inspiring": "motivational video", "scary": "scary stories"}


def in_the_mood(match):
    return f"search YouTube for {MOODS[match['m'].lower()]}"


def why_then_remind(match):
    """"I gotta call my mom, remind me at six": what, and then when."""
    when = (match["w"] or "").strip()
    return f"remind me to {match['q']}{' ' + when if when else ''}"


def a_big_name(match):
    """"What's Warren Buffett buying": someone with a first and a last name, or one everybody knows by a single name."""
    import vocab

    name = match["n"]
    if not re.fullmatch(r"(?-i:[A-Z][\w.'\-]+(?: [A-Z][\w.'\-]+){1,3})", name) or ABOUT_YOU.search(name):
        return None
    return f"google {name} {match['w']}" if name.split()[0].lower() in vocab.FIRST_NAMES or len(name.split()) > 1 else None


def the_next_one(match):
    return None if ABOUT_YOU.search(match["q"]) or YOURS_TO_KNOW.search(match["q"]) or re.search(r"\b(?:step|one|time|update|version|release|message|call|payment|bill|shift|day off)\b", match["q"], re.I) else f"google when is the next {match['q']}"


def knows(words):
    import commands

    return commands.one(words)


def directions(match):
    """"How do I get to Pebble Beach", and not "how do I get to the next level"."""
    import commands
    import outings
    import shopping

    there = re.sub(r"^(?:the|my) ", "", match["p"].strip(" ,"), flags=re.I)
    named = re.search(rf"\b(?:{PLACES})$", there, re.I) and not re.search(r"\b(?:page|app|site|menu|screen|tab|settings?)\b", there, re.I)
    known = shopping.a_real_place(there) or re.fullmatch(outings.CITIES, there, re.I) or commands.kinds_of_name(there) & {"place", "shop"} and re.match(r"[A-Z]", there)
    return (named or known) and not re.match(rf"{THIS}\b", there, re.I) and f"directions to {match['p']}"


def a_route(match):
    return None if not re.match(r"(?:the |my )?[A-Z]", match["p"]) and not re.search(rf"\b(?:{PLACES}|home|work)$", match["p"], re.I) else f"directions to {match['p']}"


def play_it(match):
    """"Put on the Masters theme". Only for what you'd play, because people put on shoes and good shows for clients too."""
    words = f"play {match['q']}"
    found = knows(words)
    return words if found and found[0] in ("url", "spotify") else None


def a_podcast(match):
    words = re.sub(r"^(?:a|an|some|the|me|any) ", "", match["q"], flags=re.I)
    return f"search YouTube for {words}"


def on_the_calendar(match):
    """"Schedule a haircut for Saturday at eleven". Without a time, it's still a haircut to find."""
    if re.search(r"\b(?:post|tweet|e-?mail|message|text|send|upload|task|job|run|backup|update|restart|shut ?down)\b", match["x"], re.I) or THEN_MORE.search(match["x"]):
        return None
    return f"put {match['x']} on my calendar {match['w']}"


def the_website(match):
    """"Go to the Jefferson County website": one she doesn't know, so it's looked up. Never a link on the page you're on."""
    import commands

    name = re.sub(r"^(?:the|a) ", "", match["n"], flags=re.I)
    if re.match(rf"(?:my|our|his|her|their|this|that|{THIS})\b", name, re.I) or re.search(r"\b(?:on|in|at|for|page|from)\b", name, re.I) or len(name.split()) > 6 or commands.simple_name(name) in commands.SITES or commands.site_by_sound(match.string) or not re.search(r"[A-Z]", name):
        return None
    return "do", ("url", commands.google(f"{name} website"))


def someones_page(match):
    """"Pull up Investopedia's options page": the tab, if you have it open, and otherwise a search for it."""
    import commands

    done = knows(match.string)
    if done and done[0] == "tab" and done[1][0] == "find" and not done[1][2]:
        return "do", ("tab", ("find", done[1][1], commands.google(f"{match['n']} {match['q']} page")))
    return None


def start_over(match):
    """"Restart Spotify". A browser would lose your tabs, so that's left to you."""
    import commands

    name = commands.app_named(match["a"])
    if not name or name in ("Claude", "Terminal", "iTerm", "Finder", "Shannon"):
        return None
    if name in KEEPS_YOUR_TABS:
        return "do", ("refuse", f"Restarting {name} could lose what's open in it, so I'll leave that to you.")
    return "do", ("steps", [("quit", name), ("app", name)])


def do(*what):
    return lambda match: ("do", what)


VERBS = r"(?:(?:show|give|get|find|tell|play)(?: me)?|let me see|see|i (?:want|need) to see|pull up|bring up|look up|check|google|search for|search)"
FIRST = [(re.compile(said, re.I), means) for said, means in (
    (rf"{VERBS}(?: for)? (?:the |a )?(?:stock )?(?:ticker|symbol|stock symbol|ticker symbol)(?: symbol)? (?:for|of) (?P<n>.+)", its_ticker),
    (r"(?P<v>pull up|bring up|show me|find(?: me)?|get me|look up|search for|google) (?:something|some stuff|stuff|anything) (?:about|on|for) (?P<q>(?!(?:this|the|that|my) (?:page|site|screen|tab|article|list|desktop|computer|mac)\b|(?:it|this|that|me|us|him|her|them)$).+)", lambda match: f"search for {match['q']}"),
    (r"find out (?P<q>(?:who|what (?:time|day|year)|when|where|how (?:much|many|long|far|old|tall|big|late|early)) .+)", find_out),
    (r"(?P<v>click|press|tap|hit|select)(?: on)? where (?:it|the page|this) says (?P<q>.+)", lambda match: f"click {match['q']}"),
    (r"(?:what(?:'s| is)|how(?:'s| is)) (?P<w>this|that|the) (?P<k>stock|company|ticker|chart) (?:at|trading(?: at)?|doing)(?: (?:right now|now|today))?", lambda match: f"pull up {match['w'] if match['w'].lower() != 'the' else 'this'} stock"),
    (r"(?:pull up|bring back|bring up|open|go back to|go to|show me|get back to|take me back to)(?: again)? (?:that|the) (?:thing|stuff) (?:that |which )?(?:i|we)(?: was| were|'d been| had been)? (?:just )?(?:looking at|on|reading|browsing|viewing|at)(?: (?:earlier|before|just now|a (?:minute|second) ago|again))*", lambda match: "go back to the last page I was on"),
    (r"(?:play|find|put on|search for|look up|pull up|what's|what is)(?: me)? (?:the|that|a) (?P<q>song (?:that goes|that says|with the (?:lyrics|words)|that's like) .+)", lambda match: ("do", ("url", youtube(match["q"])))),
    (rf"(?:i'm (?:bored|sad|tired|stressed)[\s,]+)?(?:(?:can you |please )?(?:put on|play|show me|find me|find|watch|let's watch|i (?:want|need) to (?:hear|watch|see)))(?: me)? something (?P<m>{'|'.join(MOODS)})", in_the_mood),
    (r"(?:open|pull up|get|start|take|give me|find|find me|show me|i (?:want|need)(?: to take)?|let me take) (?:a|an|another|some|the) (?:free )?practice (?P<k>tests?|exams?|quiz|quizzes|questions?|problems?) (?:for|on|about) (?:the |my )?(?P<q>.+)", lambda match: f"search for {match['q']} practice {match['k']}"),
    (r"(?:look up|look for|search for|search|find(?: me)?|google|show me|tell me about) (?P<q>(?:the )?(?!shoe carnival|way ?fair)(?-i:[A-Z])[\w'&]+(?: (?-i:[A-Z])[\w'&]+){0,3} (?:festival|fest|fair|parade|marathon|carnival|rodeo)\b.*)", lambda match: ("do", ("url", google(match["q"])))),
    (r"(?:play|put on|listen to|throw on)(?: me)? (?:the )?podcast (?:called |named )?(?P<q>.+)", lambda match: ("do", ("url", youtube(f"{match['q']} podcast")))),
    (rf"schedule (?P<x>(?!a (?:meeting|call)\b)\S.{{2,50}}?) (?P<w>(?:for|on) {DAY}(?: (?:morning|afternoon|evening|night))? at {CLOCK}(?: ?(?:a\.?m\.?|p\.?m\.?|o'clock|thirty|fifteen|forty five))*|{DAY} at {CLOCK}(?: ?(?:a\.?m\.?|p\.?m\.?|o'clock|thirty|fifteen|forty five))*)", on_the_calendar),
    (r"(?:go to|open|open up|pull up|take me to|bring up|show me|get me to|visit|check out|get on|go on) (?P<n>.+?)(?:'s)? (?:web ?site|home ?page)", the_website),
    (r"(?:go to|open|open up|pull up|take me to|bring up|show me|get me to|visit|check out) (?P<n>[\w&. ]+?)'s (?P<q>[\w& ]{3,30}?) page", someones_page),
    (r"(?:restart|relaunch|reopen|reboot) (?:the )?(?P<a>.+?)(?: app)?|(?:quit|close) (?:the )?(?P<b>.+?)(?: app)? and (?:reopen|re-?open|restart|relaunch|open) it(?: (?:back up|again|up))*", lambda match: start_over(match) if match["a"] else None),
    (rf"(?:where|what)(?: did|'d) (?:the )?(?P<n>nasdaq(?: 100)?|dow(?: jones)?|s ?(?:&|and) ?p(?: 500)?|russell(?: 2000)?|vix) (?:close|finish|end|open|settle|land)(?: up)?(?: at)?{WHEN}", lambda match: f"pull up a chart of the {match['n']}"),
    (r"(?:open|go to|pull up|bring up|launch)(?: up)? (?:my |the )?(?:system |mac )?(?:settings|preferences)(?: app)?,? (?:and|then|and then) (?:go to|open|click(?: on)?|pull up|show me|find|select)(?: the| my)? (?P<q>[\w \-]{3,30}?)(?: settings)?", lambda match: f"open {match['q']} settings"),
    (r"hide (?:everything|all (?:of )?(?:the |my )?(?:apps|windows)|every other (?:app|window)) (?:else|but this|except (?:this|for this)(?: one)?)|hide (?:all (?:of )?)?(?:the |my )?other(?:s| apps| windows)", do("key", "hide others")),
    (r"(?:switch|go|flip|jump|cycle) (?:between|through) (?:all )?(?:of )?(?:my |the )?(?:open )?windows|(?:show|let me see)(?: me)? (?:my|the) (?:open )?windows", do("mission control", None)),
    (r"(?:(?:turn|set|put|crank|bring|make) )?(?:the |my )?(?:screen |display )?brightness (?:(?:all the way|way) (?P<u>up|down)|to (?:the )?(?P<m>max(?:imum)?|full|min(?:imum)?|lowest|highest))|(?:turn|crank|bring) (?P<v>up|down) (?:the |my )?(?:screen |display )?brightness all the way|"
     r"(?:put|set|turn|make) (?:the |my )?(?:screen|display|brightness) (?:on |at |to )?(?P<f>full|max(?:imum)?|the (?:brightest|dimmest))(?: brightness)?",
     lambda match: f"set the brightness to {0 if re.search(r'down|min|lowest|dimmest', ' '.join(filter(None, match.groups()))) else 100}"),
    (r"(?P<a>open (?:up )?(?:my |the )?notes(?: app)?),? (?:and|then|and then) (?:start|make|create|open|write|begin|take)(?: up)?(?: me)? (?:a |another )?(?:new |blank )?(?:one|note)", lambda match: "make a new note"),
    (r"(?P<a>(?:go to|open(?: up)?|get on|pull up) \S.{1,20}?,? (?:and|then|and then) (?:find|look for|search for|get|watch)) (?:me )?(?:a|an|some) (?P<q>\w+)", lambda match: f"{match['a']} {match['q']}" if re.search("netflix|hulu|youtube|spotify|disney|max", match["a"], re.I) else None),
)]
INSTEAD = [(re.compile(said, re.I), means) for said, means in (
    (r"(?:show me|let me see|see|tell me) where (?P<n>.+?)(?:'s at|'s trading| is(?: (?:at|trading|sitting))?|'s)(?: (?:at|right now|now|today|trading at))*", a_chart),
    (rf"(?:what|how)(?: did|'d) {MARKET} (?:do|close|finish|end|look|perform){WHEN}", lambda match: "how's the market doing"),
    (rf"(?:how|what|where)(?: did|'d) (?P<n>.+?) (?:do|close|finish|end|open|perform|trade)(?: up)?(?: at)?{WHEN}", its_day),
    (r"what(?:'s| is| are) the most (?P<a>shorted|volatile|expensive|popular|traded|valuable|held|undervalued|overvalued|hated) (?:stocks?|compan(?:y|ies)|etfs?)(?: (?:right now|today|this week|on the market|in the (?:market|s ?(?:&|and) ?p)))*", lambda match: f"google the most {match['a']} stocks"),
    (r"(?:what(?:'s| is| are)|when(?:'s| is| are)) (?P<n>.+?)(?:'s|') (?:next |upcoming |latest )?earnings(?: (?:date|call|report|release|announcement))?(?: (?:coming up|next|again))*", its_earnings),
    (r"(?:find|get|show|give)(?: me)? (?:an?|some|a good|a recent) (?:news )?articles? (?:about|on) (?P<q>.+)", lambda match: f"find me articles about {match['q']}"),
    (r"(?:find out |tell me |show me |look up |what'?s )?(?:when|what time)(?: does)? the sun (?:sets?|goes? down)(?: (?:today|tonight))?", lambda match: "when does the sun go down"),
    (r"(?:find out |tell me |show me |look up |what'?s )?(?:when|what time)(?: does)? the sun (?:rises?|comes? up)(?: (?:today|tomorrow))?", lambda match: "when does the sun come up"),
    (rf"(?:check|look (?:on|through|around on|at)|browse|try|go through|dig through) (?P<s>[\w.& ]{{3,20}}?) (?:for|to find) (?P<q>.+)", on_that_site),
    (r"how much (?:does|do|would|will|did) (?P<n>.+?) (?:cost|run|go for|sell for|retail for|set me back)(?: (?:now|these days|today|right now|new|used))?", costs),
    (r"(?:map(?: out)?|plan(?: out)?|chart|plot|find(?: me)?|get me|give me|show me) (?:a|the|the best|the fastest|the quickest) (?:route|course|way|drive) to (?P<p>.+)|(?:navigate|route) (?:me |us )?to (?P<p2>.+)", lambda match: match["p"] and a_route(match) or None),
    (r"(?:show me |tell me )?how (?:do|can|would|should) (?:i|we|you) (?:get|drive|walk|go) (?:over |up |down |out |back )?to (?P<p>.+)|how to get to (?P<p2>.+)", lambda match: match["p"] and directions(match) or None),
    (r"(?:play|put on|listen to|throw on|find|watch)(?: me)? (?P<q>(?:a|an|some|any) (?:\S+ ){0,3}podcasts?(?: (?:about|on|for|with) .+)?)", a_podcast),
    (r"(?:put|throw) on (?P<q>(?:the|a|an|some) .*\b(?:theme(?: song| music)?|soundtrack|music|songs?|album|playlist|video|clip|trailer|episode|highlights|replay|radio|mix|beats|remix|concert|interview|documentary|lecture))", play_it),
    (r"(?:check|look at|read|go through|see) (?:my |the )?(?:e-?mails?|inbox|gmail)", lambda match: "open my email"),
    (r"(?:what(?:'s| is)|show me|tell me) (?:the |today's |tomorrow's |tonight's )?(?:high|low)(?: temp(?:erature)?)?(?P<w>(?: (?:for|today|tonight|tomorrow|this weekend|outside|on \w+day))+)|what(?:'s| is) (?:today's|tomorrow's|tonight's) (?:high|low)", lambda match: "what's the weather" + (match["w"] or "").replace(" for", "")),
    (r"(?:find|show me|go to|scroll to|see|check) where (?:it|this|the page|the article|this page) (?:says?|talks? about|mentions?) (?P<q>.+)|where (?:does|did) (?:it|this|the page|the article|this page) (?:say|talk about|mention) (?P<q2>.+)",
     lambda match: f"find the word{'s' * (len((match['q'] or match['q2']).split()) > 1)} {match['q'] or match['q2']} on this page"),
    (r"(?:pick|choose|check|select|go with|tick) (?:the )?(?P<n>first|second|third|fourth|fifth|last|1st|2nd|3rd|4th) (?P<w>option|answer|choice|box|one|button|circle)", lambda match: f"click the {match['n']} {match['w']}"),
    (r"what channel(?:'s| is) (?P<n>the .+?|.+? game) on(?: (?:tonight|today|right now|now))*", lambda match: f"google what channel {match['n']} is on tonight"),
    (r"(?:let's |let me |can we |we should )?(?:look at|see|check|check out|go over) the (?:news|headlines)", lambda match: "show me the news"),
    (r"(?:i(?:'ve)? (?:have|got|have got) )?(?P<q>(?:a|an|my|the) [^,]{3,60}?)[\s,.;]+(?:so |and |please |can you |could you )*(?:remind me|don't let me forget|do not let me forget)(?: about (?:it|that))?", lambda match: f"remind me about {match['q']}"),
    (r"(?:i(?:'ve)? (?:gotta|got to|have to|need to|must|should|want to|'d better) )?(?P<q>(?!(?:don't|do|can|could|will|would|please|and|just|what|when|how|why|i|to)\b)[^,]{4,60}?)[\s,.;]+(?:so |and |please |can you |could you )*(?:remind me|don't let me forget|do not let me forget)(?: about (?:it|that)| to(?: do (?:it|that))?)?(?P<w> (?:at|on|in|tomorrow|tonight|this|next|later|by|before|around)\b.{0,30})?", why_then_remind),
    (r"(?:i (?:lost|can't find) my tabs?|where(?: did|'d) (?:my|the|that) tabs? go|where(?:'s| is| are) my tabs?)", lambda match: "show me all my tabs"),
    (r"(?:i (?:lost|can't find) my windows?|where(?: did|'d) (?:my|the|that) (?:windows?|apps?) go|where(?:'s| is| are) my windows?)", lambda match: "show me all my open windows"),
    (r"i(?:'m| am) (?:so |really |super )?(?:hungry|starving|famished)", lambda match: "find a restaurant near me"),
    (r"(?:turn|put|throw) on the (?:ball ?)?game", lambda match: "who's playing tonight"),
    (r"when(?:'s| is| are) the next (?P<q>.+)", the_next_one),
    (r"(?:what(?:'s| is|'re| are)) (?P<n>.+?) (?P<w>buying|selling|investing in|worth)(?: (?:right now|lately|these days|this (?:month|quarter)))?", lambda match: a_big_name(match) and f"google what is {match['n']} {match['w']}"),
    (r"(?:show me|pull up|look up|see|let me see|find|check) (?P<n>.+?)'s? (?P<w>portfolio|holdings|(?:latest |recent )?trades|net worth|(?:latest |recent )?(?:interview|speech|tweets?))", a_big_name),
    (r"(?:show me|let me see|pull up|bring up|check(?: on)?|open) (?P<n>(?-i:[A-Z])[\w&'.]+(?: (?-i:[A-Z])[\w&'.]+){1,3})(?: (?:real quick|please|for me))*", lambda match: a_company(match["n"])),
    (r"find(?: me)? (?P<q>(?:a|an|some|the best|a good|the cheapest|the closest|good) .+)", look_it_up),
    (r"find(?: me)? (?P<q>(?:(?:more|some|the best|any|good|recent|all the) )?(?:reviews?|information|info|details|facts|statistics|stats|tips|examples|tutorials|instructions|recipes|coupons|deals|tickets|jobs|internships|classes|courses|events|concerts|pictures|photos|videos|books|podcasts|tee times|directions) "
     r"(?:of|about|on|for|in|near|from|to|at|with|by) .+)", look_it_up),
    (r"find out (?P<q>(?:when|where|who|what (?:time|day|year)|how (?:much|many|long|far|old|tall|big|late|early)|which|what) .+)", find_out),
    (r"what time (?P<q>(?:is|does|do|are|did|will|was) .+)", what_time),
    (r"(?:who|what|when|where|which|how)(?:'s|'re| is| are| was| were| did| do| does| has| have| will| many| much| old| long)? .+", about_a_team),
    (r"(?:call|phone) (?:the |a )?(?P<q>(?:closest|nearest) .+)", lambda match: f"find the {match['q']}"),
    (r"(?:what(?:'s| is)|where(?:'s| is)|find|show me)(?: me)? (?:the )?cheap(?:est)? gas(?: prices?)?(?: (?:around|near|in|close to) (?:here|me|town|by))?", lambda match: "find cheap gas near me"),
    (r"(?:don't|do not) let me forget (?P<q>(?:to|about|that) .+)|(?:make sure|help me) (?:i |to )?(?:don't forget|remember) (?P<q2>(?:to|about|that) .+)", lambda match: f"remind me {match['q'] or match['q2']}"),
    (r"(?:what|which|do i have any|are there any|have i got any|any)(?: upcoming| other)? reminders(?: (?:do i have|have i got|are there|are left|set|today|for today|coming up))*", lambda match: "show me my reminders"),
    (r"(?:read|show|check|open|see|pull up)(?: me)? (?:my |the )?(?:last |latest |new |recent |unread )*(?:texts?|text messages?|imessages?)|(?:do i have |have i got |are there )?any (?:new |unread )*(?:texts?|text messages?|imessages?)", lambda match: "open Messages"),
    (r"(?P<v>look up|search for|search up|search|google|look for|search the web for|search online for) (?P<q>.*\b(?:my|our)\b.*)",
     lambda match: None if PRIVATE.search(match["q"]) or THEN_MORE.search(match["q"]) else ("do", ("url", google(match["q"])))),
)]


def youtube(words):
    import commands

    return commands.search_site("youtube", words)


def google(words):
    import commands

    return commands.google(words)


def look(rules, text, anywhere=True):
    import commands

    if not text or len(text.split()) > 24:
        return None
    by_name = bool(commands.BY_NAME.match(text))
    if (not anywhere and not controls.FRONT["app"] or controls.CLAUDE_APP.search(controls.FRONT["app"])) and not by_name:
        return None  # said to Claude, it's his
    said = re.sub(r"^(?:(?:ok|okay|now|then|and|so|also|alright|please|hey)[\s,]+)+", "", commands.own_words(text), flags=re.I)
    for pattern, means in rules:
        match = pattern.fullmatch(said)
        better = match and means(match)
        if better and isinstance(better, str) and commands.norm(better) != commands.norm(said):
            return f"Shannon, {better}" if by_name else better
        if better and isinstance(better, tuple):
            return better
    return None


def first(text):
    """A plainer sentence for what would be taken for something else, ("do", what to do), or None."""
    return look(FIRST, text)


def instead(text):
    """The same for a sentence that nothing else knows what to do with."""
    return look(INSTEAD, text, anywhere=False)
