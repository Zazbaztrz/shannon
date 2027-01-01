"""Tells you when a price gets there: "let me know when MNQ hits 22,000", "alert me if Nvidia drops below 180".

It goes by the price in the name of that chart's tab in Safari, like "NVDA 187.54 +1.2%", and looks every few seconds. So the chart has to stay
open, the price is only as fresh as TradingView's is for you, and it's a tap on the shoulder, never a stop. Nothing on the page is pressed. A page
you haven't looked at for a while can stop updating, so when a price stands still for too long, it says so.

parse(text) -> ("price watch", ("set", ticker, its name, [(which way, the price as you said it), ...]))
               ("price watch", ("stop", ticker or "")) or ("price watch", ("list",)), or None. do(what) does it on the Mac.
"""

import re
import subprocess
import threading
import time
from datetime import timedelta

import controls
import scripts
from hud import tell

KEPT = globals()  # these survive when Shannon picks up new versions of its files
WATCHING = KEPT.get("WATCHING", [])  # [{"symbol", "name", "way": 1 up or -1 down, "at": 22000.0, "kind": "price" or "percent", "said": "hits 22,000"}]
STATE = KEPT.get("STATE", {"thread": None, "awake": None})
STATE.setdefault("naps", 0)  # how often it's had to say that a chart stopped
EVERY = 3  # seconds between looks
CUT_OFF = re.compile(r"closed this connection|exceeded your plan|\brestore connection\b|session (?:was |has been )?disconnected", re.I)  # TradingView, when more charts are open than your plan allows
BEHIND = re.compile(r"\b(\d{1,3})[- ]min(?:ute)?s? delay(?:ed)?\b|\bdelayed (?:by )?(\d{1,3}) ?min", re.I)
IN_THE_NAME = re.compile(r"^\W*(?P<s>[A-Z0-9][A-Z0-9.!/&_\-]{0,24}) (?P<p>[\u2212-]?[\d,]+(?:\.\d+)?)(?:\s+\S?\s*(?P<c>[+\u2212-]?[\d.]+)\s?%)?(?:\s|$)")

FIRST = r"(?:(?:(?:can|could|would|will) you|please|hey|just|ok|okay|yo|and|then|i (?:want|need) you to|go ahead and)[\s,]+)*"
TELL = (r"(?:let me know|give me (?:a (?:heads[- ]?up|shout|ping|holler|buzz|warning)|an alert)|(?:price )?alert(?: me)?|notify me|warn me|ping me|buzz me|holler(?: at me)?|(?P<t>tell me)|remind me|say something|wake me up"
        r"|(?:set|make|create|add|put)(?: me)?(?: up)? (?:(?:an?|the|another|my) )?(?:new )?(?:price )?(?:alerts?|(?P<alarm>alarm))(?: for me)?|watch(?: out)? for|look out for|keep an eye out for)")
WHEN = r"(?:for )?(?:when(?:ever)?|if|once|as soon as|the (?:second|minute|moment)(?: that)?|in case)"
PRICE = r"\$?(?:\d{1,3}:\d\d|\d(?:[\d,]*\d)?(?:\.\d+)?(?: ?k\b| \d[\d.]*)?|(?!(?:a|an)\b(?! (?:hundred|thousand|million)))" + controls.NUMBER + r")(?: (?:dollars?|bucks|a share|even|flat|points?))*"
GOES = r"(?:goes?|gets?|is|trades?|moves?|comes?|pushes|closes?|crosses|pops?|breaks?)"
ABOVE = rf"(?:(?:{GOES}|climbs?|rises?|rall(?:ies|y)|runs?)(?: back)?(?: up)? (?:above|over|past|higher than|more than)|tops?|clears?|takes? out|reclaims?|retakes?)"
BELOW = rf"(?:(?:{GOES}|falls?|drops?|dips?|slips?|sinks?)(?: back)?(?: down)? (?:below|under|beneath|lower than|less than)|loses?|lost)"
HITS = r"(?:(?P<past>hit)|hits|reach(?:es)?|touch(?:es)?|tags?|crosses|breaks(?: through)?|(?:gets?|goes|comes|climbs|rises|rallies|runs|falls|drops|dips|pulls)(?: back)?(?: up| down)? to|(?:is|gets|trades)(?: back)? at|prints)"
MOVE = rf"(?:(?P<up>{ABOVE})|(?P<down>{BELOW})|(?P<hits>{HITS}))"
AFTER = r"(?:[\s,]+(?:either way|in either direction|again|today|tonight|please|for me|right away|on the chart|on trading ?view|this (?:morning|afternoon|week)|tomorrow|thanks|thank you|bro|man))*"
THE_ONE_UP = r"(?:it|this|that|we|they|price|the price|the chart|this chart|this one|that one|the stock|this stock|the contract)"
NAME = r"(?P<n>(?:(?:the )?price (?:of|on|for) )?[\w&.' \-]{1,34}?)"
SET = (
    re.compile(rf"{FIRST}{TELL} {WHEN} {NAME} {MOVE} (?P<p>{PRICE})(?:,? or (?:(?:if |when )?(?:it )?(?:(?P<up2>{ABOVE})|(?P<down2>{BELOW})|(?:hits|reaches|(?:gets|falls|drops|goes) (?:back )?(?:down |up )?to)) )?(?P<p2>{PRICE}))?{AFTER}", re.I),
    re.compile(rf"{FIRST}{TELL}(?: (?:on|for) {NAME})? (?:at|for|to go off at) (?P<p>{PRICE})(?P<up>)(?P<down>)(?P<hits>)(?P<past>)(?P<up2>)(?P<down2>)(?P<p2>){AFTER}", re.I),
    re.compile(rf"{FIRST}{TELL} (?:at |for )?(?P<p>{PRICE}) (?:on|for) {NAME}(?P<up>)(?P<down>)(?P<hits>)(?P<past>)(?P<up2>)(?P<down2>)(?P<p2>){AFTER}", re.I),
)
PERCENT = re.compile(
    rf"{FIRST}{TELL} {WHEN} {NAME} (?:(?:is|goes|gets|moves|trades)(?: back)? (?P<d>up|down)|(?P<u2>rises|climbs|gains|rallies|jumps|pops)|(?P<d2>falls|drops|loses|dips|sinks|slides|tanks)) (?:by |more than |over |at least )?(?P<p>{controls.NUMBER}) ?(?:%|percent)(?: (?:on the day|or more))?{AFTER}", re.I)
POINTS = re.compile(
    rf"{FIRST}{TELL} {WHEN} {NAME} (?:(?:is|goes|gets|moves|runs|comes) (?P<d>up|down)|(?P<u2>rises|climbs|gains|rallies|jumps|pops)|(?P<d2>falls|drops|loses|dips|sinks|slides|tanks)|(?P<e>moves|runs)) (?:by |another |more than |at least )?(?P<p>{controls.NUMBER}) (?:more )?(?:points?|dollars|bucks|handles)(?: (?:from here|either way|in either direction|or more|lower|higher))*{AFTER}", re.I)
# more than one price, way or name in a sentence
UP, DOWN = r"(?:above|over|past|higher than|more than)", r"(?:below|under|beneath|lower than|less than)"
OPENING = re.compile(rf"{FIRST}(?:{TELL}|(?P<some>(?:set|make|create|add|put)(?: me)?(?: up)? (?:(?:two|three|a couple(?: of)?|some|a few|both|my) )?(?:new )?(?:price )?alerts))(?=[\s,:])[\s,:]*", re.I)
CLAUSE = re.compile(
    rf"(?:{WHEN} )?(?:either )?(?:(?:(?P<on>on|for) )?(?P<n>(?!(?:{WHEN}|another|one|a|an|either|at|to)\b)[\w&.' \-]{{1,34}}?)[,:]? )??(?:either )?(?:(?:another|one|a second)(?: one| alert)? )?"
    rf"(?:(?P<up>{ABOVE}|{UP})|(?P<down>{BELOW}|{DOWN})|(?P<hits>{HITS.replace('(?P<past>hit)|', '')}|at|to go off at|(?:back )?(?:up|down) to)|(?P<bare>)) ?(?:either )?(?P<p>{PRICE})(?: (?:to|on) the (?:up|down|high|low) ?side)?(?={AFTER}[.!]?$|,? (?:or|and|then)\b|, )", re.I)
AND_THEN = re.compile(r",? (?:or|and|then)(?: also| then)? |, ", re.I)
OUT_OF = re.compile(
    rf"{FIRST}{TELL} {WHEN} {NAME} (?:(?:breaks?|gets?|goes?|comes?|moves?|runs?|trades?|is)(?: back)? (?:out(?:side)?(?: of)?)|leaves?|exits?) (?:the |its |a |this )?(?:range )?(?:of |from |between )?(?P<p>{PRICE})(?: ?[-\u2013] ?| (?:to|and|through|or) )(?P<p2>{PRICE})(?: (?:range|zone|area|box))?{AFTER}", re.I)
EITHER = r"(?:up (?:or|and) down|down (?:or|and) up|either way|in either direction|one way or the other|both ways|in any direction)"
ABOUT = r"(?:by )?(?:another |more than |over |at least |about )?"
UNIT = r"(?:%|percent|(?:more )?(?:points?|dollars|bucks|handles))"
ON_THE_DAY = r"(?: (?:on the day|or more|from here))*"
SWING = re.compile(
    rf"{FIRST}{TELL} {WHEN} {NAME} (?:(?:is|goes|gets|moves|trades|swings|runs|changes)(?: back)? {EITHER} {ABOUT}(?P<p>{controls.NUMBER}) ?(?P<u>{UNIT})|(?:(?:moves|swings|changes)|(?P<e>goes|gets|runs|is)) {ABOUT}(?P<p2>{controls.NUMBER}) ?(?P<u2>{UNIT})(?P<w>,? {EITHER})?){ON_THE_DAY}{AFTER}", re.I)
A_MOVE = r"(?:(?:(?:is|goes|gets|moves|trades)(?: back)? )?(?:(?P<up{0}>up)|down)|(?P<rises{0}>rises|climbs|gains|rallies|jumps|pops|adds)|falls|drops|loses|dips|sinks|slides|tanks|sheds)"
TWO_MOVES = re.compile(
    rf"{FIRST}{TELL} {WHEN} {NAME} {A_MOVE.replace('{0}', '')} {ABOUT}(?P<p>{controls.NUMBER})(?: ?(?P<u>{UNIT}))? or (?:(?:if |when )?it )?{A_MOVE.replace('{0}', '2')} {ABOUT}(?P<p2>{controls.NUMBER}) ?(?P<u2>{UNIT}){ON_THE_DAY}{AFTER}", re.I)
OFF = r"(?:stop|cancel|delete|remove|clear|turn off|shut off|take off|forget|get rid of|end|drop|kill|never ?mind)"
STOP_ONE = re.compile(
    rf"{FIRST}{OFF}(?: (?:my|the|that|this))?(?: (?P<n>(?!\d)[\w&.' \-]{{1,30}}?))? (?:(?P<p>{PRICE}) (?:price )?alert|(?:price )?alert(?: (?:on|for) (?P<n2>[\w&.' \-]{{1,30}}?))? (?:at|for) (?P<p2>{PRICE})){AFTER}", re.I)
CHANGE = re.compile(
    rf"{FIRST}(?:move|change|switch|update|raise|lower|bump|push|set|slide)(?: (?:my|the|that|this))?(?: (?P<n>(?!\d)[\w&.' \-]{{1,30}}?))?(?: (?P<old>{PRICE}))? (?:price )?alert(?: (?:on|for) (?P<n2>[\w&.' \-]{{1,30}}?))?(?: (?:from|at) (?P<old2>{PRICE}))?(?: up| down| over)? to (?P<p>{PRICE}){AFTER}", re.I)
STOP = re.compile(
    rf"{FIRST}(?:{OFF}(?: (?:all|both|any)(?: of)?)?(?: (?:my|the|that|those|these|your))?(?: (?P<n>[\w&.' \-]{{1,30}}?))? (?:price )?alerts?(?: (?:on|for|at) (?P<n2>[\w&.', \-]{{1,30}}?))?|(?:stop|quit) (?:watching|looking out for|keeping an eye (?:out for|on)) (?P<n3>[\w&.' \-]{{1,30}}?)){AFTER}", re.I)
LIST = re.compile(
    rf"{FIRST}(?:(?:what|which)(?: price)? alerts? (?:do i have|are (?:set|on|there|running)|did i set)(?: (?:set|on|up|right now))*|(?:show|tell|read|give)(?: me)? (?:all )?(?:of )?my (?:price )?alerts|list (?:all )?(?:of )?my (?:price )?alerts|do i have any (?:price )?alerts(?: (?:set|on))?|what (?:are you|prices are you) watching(?: for)?(?: me)?|how many (?:price )?alerts (?:do i have|are (?:on|set))(?: (?:on|set|up))?|what are my (?:price )?alerts"
    r"|(?:is|are) (?:my|the|that|those|all my) (?:(?P<n>[\w&.' \-]{1,30}?) )?(?:price )?alerts? (?:still )?(?:on|set|active|running|there|going|up)|are you (?:still )?watching (?P<w>[\w&.' \-]{1,30}?)(?: for me)?)(?: right now)?", re.I)


def ticker_of(name):
    """(ticker, what to call it) for "MNQ", "the price of Nvidia", or "it", which is the chart you're on."""
    import commands
    import companies
    import stocks

    name = re.sub(r"^(?:the )?price (?:of|on|for) (?:the )?|^(?:the|my|an?) (?=\w)", "", (name or "it").strip(), flags=re.I)
    if re.fullmatch(THE_ONE_UP, (name or "it").strip(), re.I):
        just_now = time.time() - commands.LAST.get("time", 0)
        symbol = commands.LAST.get("symbol") if just_now < 5 else None
        symbol = symbol or stocks.in_front(controls.FRONT) or (commands.LAST.get("symbol") if just_now < 15 * 60 else None)
    else:
        symbol = commands.one_market(re.sub(r"(?:'s)?(?: (?:stock|shares|futures|price))?$", "", name, flags=re.I)) or commands.one_market(name)
    if not symbol:
        return None, ""
    short = symbol.split(":")[-1]
    ticker = re.sub(r"\d?!$", "", short)
    if re.fullmatch(THE_ONE_UP, name, re.I) or commands.norm(name) == commands.norm(ticker):
        return symbol, companies.name_of(short) if ":" not in symbol and 0 < len(companies.name_of(short)) < 18 else name.capitalize() if name.islower() and len(name) > 3 and not re.fullmatch(THE_ONE_UP, name, re.I) else ticker
    known = companies.name_of(short) if ":" not in symbol else ""
    return symbol, known if 0 < len(known) < 18 else name[:1].upper() + name[1:]  # "gold" and "the S&P", as you said it


def a_clock(said):
    """True when that could be a time of day: "5", "930"."""
    if ":" in said:
        return True
    value = controls.number(said) if not run_together(said) else float(run_together(said))
    return value is not None and value == int(value) and (value <= 12 or 100 <= value <= 1259 and value % 100 < 60)


def a_price(asked, said):
    """True when "alert me at 200" is about a price, with a chart in front of you, and not about the time."""
    shown_now, value = IN_THE_NAME.match(controls.FRONT.get("title") or ""), controls.number(said) or 0
    if not re.search(r"\balert|watch|look", asked, re.I):  # "let me know at 28,100", with its chart up
        return bool(shown_now) and not a_clock(said) and 0.5 <= value / (float(shown_now["p"].replace(",", "").replace("\u2212", "-")) or 1) <= 2
    if not a_clock(said) or re.search(r"\bprice\b|\$|\d,\d{3}|\.\d|dollars|bucks", asked, re.I):
        return True
    if shown_now:
        now = float(shown_now["p"].replace(",", "").replace("\u2212", "-"))
        return 0.5 * now <= value <= 2 * now
    return value >= 100 and bool(re.search(r"\b(?:set|make|create|add|put)\b.*\balert", asked, re.I))


def heard_right(text):
    """What these sound like through a microphone: "when Nvidia, a hit's 200", "when it hits to 100", "alert me of Nvidia, it drops below 180"."""
    if not re.match(rf"{FIRST}{TELL}\b", text, re.I):
        return text
    text = re.sub(r"^(.*?\b(?:alert me|let me know|notify me|tell me|ping me|warn me)) of (?=\S)", r"\1 if ", text, count=1, flags=re.I)
    text = re.sub(r"(?:, (?:a |it |and |has )?| a )hit'?s\b|(?<= )hit's\b", lambda m: "hits" if m[0].lower() == "hit's" else " hits", text, flags=re.I)
    text = re.sub(r"(?<=\w), (?:it |he |she )?(?=(?:drops|falls|goes|gets|breaks|reaches|crosses|is|dips|rises|climbs|touches|moves)\b)", " ", text, flags=re.I)
    text = re.sub(r"\b(hits|at|above|below|over|under|touches|reaches|to) (?:to|too|2,?) 100\b", r"\1 200", text, flags=re.I)
    text = re.sub(r"\b(hits|at|above|below|over|under|touches|reaches|to) (?:for|4,?) 100\b", r"\1 400", text, flags=re.I)
    text = re.sub(r"\bis (?:a|at|of) (?=\d+(?:\.\d+)? ?(?:%|percent))", "is up ", text, flags=re.I)
    return re.sub(r"\ban (NQ|ES)\b", r"M\1", text)  # "when MNQ" and "when an NQ" sound the same


def as_number(said):
    return float(run_together(said)) if run_together(said) else controls.number(re.sub(r"(?<=\d) ?k$", "000", said.replace("$", ""), flags=re.I))


def moves(text):
    """"Up or down 50 points", "up 5 percent or down 3", "out of 28,000 to 28,100": (the name, the marks), or None."""
    match = SWING.fullmatch(text)
    if match and not (match["e"] and not match["w"]):
        kind = "percent" if re.match(r"%|percent", match["u"] or match["u2"], re.I) else "points"
        return match["n"], [(f"up {kind}", match["p"] or match["p2"]), (f"down {kind}", match["p"] or match["p2"])]
    match = TWO_MOVES.fullmatch(text)
    if match:
        kind = "percent" if re.match(r"%|percent", match["u2"], re.I) else "points"
        return match["n"], [(f"{'up' if match['up'] or match['rises'] else 'down'} {kind}", match["p"]), (f"{'up' if match['up2'] or match['rises2'] else 'down'} {kind}", match["p2"])]
    match = OUT_OF.fullmatch(text)
    if match and as_number(match["p"]) and as_number(match["p2"]):
        low, high = sorted((match["p"], match["p2"]), key=as_number)
        return match["n"], [("above", high), ("below", low)]
    return None


def clauses(text):
    """[(name, way, price), ...] for "when MNQ goes above 28,012 or below 28,002" and "when MNQ hits 28,012 and Nvidia hits 200". None when there's anything else in it."""
    start = OPENING.match(text)
    if not start:
        return None
    found, spot = [], start.end()
    while len(found) < 4:
        match = CLAUSE.match(text, spot)
        if not match or not found and not match["n"] and match["hits"] and match["hits"].lower() not in ("at", "to go off at") and not re.match(WHEN, text[spot:], re.I):
            return None
        if found and match["n"] and not (match["up"] or match["down"] or match["hits"]):  # "and Nvidia 200"
            return None
        way = "above" if match["up"] else "below" if match["down"] else "hits"
        found.append((match["n"] or "", way, match["p"], bool(match["bare"] is not None and not match["n"])))
        spot = match.end()
        if re.fullmatch(rf"{AFTER}[.!]?", text[spot:], re.I):
            break
        joined = AND_THEN.match(text, spot)
        if not joined:
            return None
        spot = joined.end()
    else:
        return None
    question = re.search(r"\btell me\b", start[0], re.I) and re.search(r"\btell me if\b.* (?:is|trades|gets) (?:back )?(?:at|above|over|below|under)\b", text, re.I)
    return None if question or not start["some"] and len(found) == 1 and found[0][3] else [one[:3] for one in found]


def several(text):
    """The alerts in a sentence with more than one price, way or name in it: [(ticker, its name, marks), ...], or None."""
    moved = moves(text)
    if moved:
        symbol, name = ticker_of(moved[0])
        return [(symbol, name, moved[1])] if symbol else None
    found = clauses(text)
    if not found:
        return None
    alerts = []
    for number, (called, way, price) in enumerate(found):
        if number and (not called or re.fullmatch(THE_ONE_UP, called, re.I)):
            alerts[-1][2].append((way, price))
            continue
        if not called and not a_price(text, price):
            return None  # "remind me at 5 and 6"
        symbol, name = ticker_of(called or None)
        if not symbol:
            return None
        alerts.append((symbol, name, [(way, price)]))
    for _, _, marks in alerts:
        above, below = ([as_number(price) for way, price in marks if way == which] for which in ("above", "below"))
        if re.search(r" and ", text) and above and below and None not in (*above, *below) and max(above) < min(below):
            return None  # "above 28,000 and below 28,100" is a place to be, not two alerts
    return alerts


def just_set():
    """True when an alert is the last thing you asked for."""
    import following

    last = following.BEFORE.get("action")
    return bool(last) and last[0] == "price watch" and last[1][0] in ("set", "change")


def parse(text):
    text = heard_right(re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!"))
    if len(text.split()) > 26:
        return None
    asked = LIST.fullmatch(text)
    if asked and all(ticker_of(name)[0] for name in (asked["n"], asked["w"]) if name):
        return "price watch", ("list",)
    one = STOP_ONE.fullmatch(text) or CHANGE.fullmatch(text)
    if one:
        name = one["n"] or one["n2"] or ""
        symbol = ticker_of(name)[0] if name and not re.fullmatch(r"(?:price|last|other|first)", name, re.I) else ""
        if symbol is None:
            return None
        if one.re is CHANGE:
            return "price watch", ("change", symbol, one["p"], one["old"] or one["old2"] or "")
        return "price watch", ("stop", symbol, one["p"] or one["p2"])
    ends = STOP.fullmatch(text)
    if ends:
        name = ends["n"] or ends["n2"] or ends["n3"] or ""
        if re.fullmatch(r"(?:price|all|every|these|those|(?:my|the) (?:other|last))?", name, re.I):
            return "price watch", ("stop", "")
        if ends["n3"] and re.fullmatch(r"(?:it|this|that|them|these|those|everything|(?:the|that|this|my) (?:price|chart|stocks?|market|one|alerts?))(?: now| for me)*", name, re.I):
            return ("price watch", ("stop", "")) if WATCHING or just_set() else None  # "stop watching this" can be about a video
        symbol = ticker_of(name)[0]
        return ("price watch", ("stop", symbol)) if symbol and (WATCHING or ends["n3"] is None) else None
    if re.fullmatch(rf"{FIRST}(?:stop|quit) watching{AFTER}", text, re.I) and (WATCHING or just_set()):
        return "price watch", ("stop", "")
    one = single(text)
    if one is not None:
        return one or None
    acts = and_do(text)
    if acts:
        return acts
    alerts = [("price watch", ("set", *alert)) for alert in several(text) or []]
    return ("steps", alerts) if len(alerts) > 1 else alerts[0] if alerts else None


A_TRADE = re.compile(r"\b(?:buy|sell|shorts?|longs?|positions?|orders?|contracts?|shares|flatten|trades?|stop[ -]?loss|hedge|half|cover)\b", re.I)  # she never touches those, now or later


def and_do(text):
    """"When MNQ hits 22,000, open my Topstep dashboard": an alert, and what to do when it gets there. Only what she can do without you looking. None when it isn't that."""
    import everyday

    if not re.search(rf"\b{WHEN}\b", text, re.I) or not re.search(r"\d|\b(?:hundred|thousand|percent)\b", text) and not re.search(controls.NUMBER, text, re.I):
        return None
    text = re.sub(rf"^{FIRST}(?:shannon[\s,]+)?(?={WHEN}\b)", "", text, flags=re.I)
    halves = []
    for gap in re.finditer(r"[\s,]+", text):
        before, after = text[: gap.start()], text[gap.end():]
        if re.match(rf"{WHEN}\b", after, re.I):  # "open CNBC when Nvidia drops below 180"
            halves.append((after, before))
        elif re.search(rf"\b{WHEN}\b", before, re.I):
            halves.append((re.sub(rf"(?:[\s,]+(?:and|then|also|{TELL.replace('?P<t>', '?:')}))+$", "", before, flags=re.I), after))
    for when, does in halves:
        if not (everyday.DOING.match(does) or everyday.TO_CLAUDE.match(does)) or re.match(r"(?:and|then|also)\b", does, re.I):
            continue
        alert = single(when if re.match(rf"{FIRST}{TELL}", when, re.I) else f"let me know {when}")
        if not alert:
            continue
        if A_TRADE.search(does):
            return None
        waits, said, _ = everyday.can_wait(does) or (None, None, None)
        if waits:
            return ("price watch", (*alert[1], said)) if waits == "do" else (waits, said)
    return None


def single(text):
    """An alert for one thing: a price, or one of two, or a move one way. None when it isn't that, and False when it's a question for Claude."""
    for how, asks in (("percent", PERCENT), ("points", POINTS)):
        match = asks.fullmatch(text)
        if match:
            symbol, name = ticker_of(match["n"])
            many = controls.number(match["p"])
            if not symbol or not many:
                return None
            either = how == "points" and match["e"]
            up = (match["d"] or "").lower() == "up" or bool(match["u2"])
            marks = [("up " + how, match["p"]), ("down " + how, match["p"])] if either else [(("up " if up else "down ") + how, match["p"])]
            return "price watch", ("set", symbol, name, marks)
    for asks in SET:
        match = asks.fullmatch(text)
        if not match:
            continue
        if match["t"] and (match["past"] or a_clock(match["p"]) and re.search(r"\b(?:is|gets) (?:back )?at\b", text, re.I) or re.search(r"\btell me if\b.* (?:is|trades|gets) (?:back )?(?:at|above|over|below|under)\b", text, re.I)):
            return False  # "tell me when Nvidia hit 200" and "tell me if it's above 200" are questions
        if not match["n"] and not a_price(match[0], match["p"]):
            return False  # "remind me at 5", "alert me at 930"
        if match["alarm"] and a_clock(match["p"]):
            return False  # "set an alarm for work at 7"
        symbol, name = ticker_of(match["n"])
        if not symbol:
            return None
        marks = [("above" if match["up"] else "below" if match["down"] else "hits", match["p"])]
        if match["p2"]:
            marks.append(("above" if match["up2"] else "below" if match["down2"] else "hits", match["p2"]))
        return "price watch", ("set", symbol, name, marks)
    return None


# ---------------------------------------------------------------- which price you meant


SMALL = {word: value for word, value in controls.SMALL_NUMBERS.items() if value < 100}


def run_together(words):
    """"twenty one nine fifty" -> "21950", the way prices are said. "" when it isn't said like that."""
    said, digits = words.lower().replace("-", " ").split(), []
    if len(said) < 2 or any(word not in SMALL for word in said):
        return ""
    for word in said:
        value = SMALL[word]
        if digits and digits[-1] >= 20 and digits[-1] % 10 == 0 and 0 < value < 10:  # "twenty one"
            digits[-1] += value
        else:
            digits.append(value)
    return "".join([str(digits[0]), *(str(value) for value in digits[1:])]) if len(digits) > 1 else ""


def meant(said, now, way="hits"):
    """The price, going by where it is now: "22,000", "21.950" and "nine fifty" with MNQ at 21,987 are 22000, 21950 and 21950. None when it can't be right."""
    plain = re.sub(r"[$]|(?: (?:dollars?|bucks|a share|even|flat|points?))+$", "", said.strip(), flags=re.I)
    pair = re.fullmatch(r"(\d{1,3}) (\d{1,3})", plain)  # "21 950", or "187 50"
    spoken = run_together(plain)
    thousands = re.fullmatch(r"(\d{1,3}(?:\.\d+)?) ?k", plain, re.I)
    if thousands:
        tries = [float(thousands[1]) * 1000]
    elif pair:
        tries = [float(pair[1]) * 1000 + float(pair[2]) * 100, float(f"{pair[1]}.{pair[2]}")] if len(pair[2]) == 1 else [float(pair[1] + pair[2]), float(pair[1] + pair[2].zfill(3)), float(f"{pair[1]}.{pair[2]}")]
    else:
        tries = [float(spoken), float(spoken) / 100] if spoken else [controls.number(plain)]
    if re.fullmatch(r"\d{1,3}\.\d{3}", plain) or re.fullmatch(r"\d{1,2}[.:]\d\d", plain) and now >= 1000:  # 21,950 and "nine fifty", written down as 21.950 and 9.50
        tries = [*tries, float(re.sub(r"[.:]", "", plain))] if "." in plain and len(plain.split(".")[1]) == 3 else [float(re.sub(r"[.:]", "", plain))]
    tries = [float(one) for one in tries if one is not None]
    close = [one for one in tries if 0.5 * now <= one <= 2 * now]
    if close:
        return min(close, key=lambda one: abs(one - now))
    for one in tries:
        for size in (1000, 100):  # "hits 22", "at 69"
            if one < 1000 and 0.85 * now <= one * size <= 1.18 * now:
                return one * size
        if one == int(one) and 10 <= one < now * 0.4:  # the last few digits: "nine fifty"
            size = 10 ** len(str(int(one)))
            ends = [base * size + one for base in range(max(0, int(now // size) - 1), int(now // size) + 2)]
            ends = [end for end in ends if way == "hits" or (end > now) == (way == "above")] or ends
            return min(ends, key=lambda end: abs(end - now))
    return next((one for one in tries if 0.2 * now <= one <= 5 * now), None)


def shown(price):
    """22000.0 -> "22,000", 187.5 -> "187.50"."""
    return f"{price:,.0f}" if price == int(price) else f"{price:,.2f}" if abs(price) >= 1 else f"{price:.4f}".rstrip("0")


HOW_NOW = r"(?: (?:right now|now|at the moment|currently|today|so far|on (?:this|the day|the chart|here)|of (?:this|it)))*"
STILL_LOADING = re.compile(r"(?:Live stock, .*|TradingView|Untitled|Loading\b.*|https?://.*)$", re.I)  # a chart's tab before its price is in the name
WHATS_THE_PRICE = re.compile(
    rf"^{FIRST}(?:shannon[\s,]+)?(?:(?:so |and )?(?:what(?:'s| is| was)?|tell me|read me|give me|check|show me|say)(?: me)? (?:the|its) (?:current |live |latest |last )?(?:price|quote)|(?:the )?(?:price|quote)(?: check)?|what (?:price|level) (?:is|are) (?:it|this|we)(?: at| trading at)?"
    rf"|(?:what|where)(?:'s| is|'re| are) (?:it|this|we|price|that)(?: (?:at|trading(?: at)?|sitting(?: at)?|going for))|how much is (?:it|this)(?: (?:at|trading (?:at|for)|going for))|where(?:'s| is) (?:it|this) trading|how(?:'s| is) (?:it|this|that|the stock) (?:doing|trading|moving)"
    rf"|(?:is|are) (?:it|this|we) (?:(?:up|down|green|red)(?: or (?:up|down|green|red|not))?)|how (?:much|far) (?:is|are) (?:it|this|we) (?:up|down)|(?:what|how many) percent(?:age)? (?:is|are) (?:it|this|we) (?:up|down)|what(?:'s| is) (?:it|this) (?:up|down)(?: (?:on the day|by))?){HOW_NOW}[\s.?!]*$", re.I)


HOW_FAR_IS = re.compile(r"^(?:shannon[\s,]+)?how (?:far|many points|many dollars|much)(?: (?:away|off|up|down))? is (?:it (?:from|to) )?(?P<n>[$\d][\d.,]*)(?: (?:from here|from now|away|off))?[\s.?!]*$", re.I)
HOW_FAR = re.compile(rf"^{FIRST}(?:shannon[\s,]+)?how (?:far|close|near|much|many)(?: (?:more|further|farther|higher|lower|away|off|points|dollars|bucks|percent))*(?: (?:is|are|am|does|'s) (?:we|it|this|that|i|the price|price))?(?: (?:away|off|have|has|need))?(?: (?:from|to|till|until|of|before))+ (?:(?:go|get|hit|reach|break|hitting|reaching|getting|breaking|we hit|it hits) (?:to |back to )?)?(?P<n>[$\w][\w$.,' -]*?)(?: (?:from here|now|right now|away|again))*[\s.?!]*$", re.I)


def how_far(text):
    """"How far are we from 28,000?", with its chart up: how many points or dollars, and the percent."""
    chart, asked = "tradingview.com/chart" in controls.FRONT["page"] and IN_THE_NAME.match(controls.FRONT.get("title") or ""), HOW_FAR.match(text.replace("\u2019", "'").strip()) or HOW_FAR_IS.match(text.replace("\u2019", "'").strip())
    if not chart or not asked:
        return None
    now = float(chart["p"].replace(",", "").replace("\u2212", "-"))
    there = meant(asked["n"], now) if now > 0 and re.search(r"\d", asked["n"]) or now > 0 and controls.number(asked["n"]) is not None else None
    if not there:
        return None
    away, name = abs(there - now), re.sub(r"(?<=[A-Z])[1-9]!$", "", chart["s"])
    much = f"{shown(away)} point{'' if away == 1 else 's'}" if now >= 1000 or re.search(r"\d!$", chart["s"]) else f"${away:,.2f}".removesuffix(".00")
    if not away:
        return "answer", ("say", f"{name} is right there, at {chart['p']}.")
    return "answer", ("say", f"{name} is at {chart['p']}, so {shown(there)} is {much} {'up' if there > now else 'down'} from here, {away / now * 100:.1f}%.")


def price_here(text):
    """"What's the price?" with a chart in front of you: ("answer", ("say", ...)), read off the tab. None when that isn't what you asked, or there's no price there."""
    title, asked = controls.FRONT.get("title") or "", text.replace("\u2019", "'").strip()
    here = "tradingview.com/chart" in controls.FRONT["page"]
    chart = here and IN_THE_NAME.match(title)
    far = HOW_FAR.match(asked) or HOW_FAR_IS.match(asked)
    if here and STILL_LOADING.match(title) and (WHATS_THE_PRICE.match(asked) or far and controls.number(far["n"]) is not None):
        return "answer", ("on the chart", text)
    if not chart or not WHATS_THE_PRICE.match(asked):
        return how_far(text)
    return "answer", ("say", in_words(chart, controls.FRONT["title"]))


def in_words(chart, title):
    """"MNQ is at 22,014.25 on your chart, up 0.43%." chart: what's in the tab's name."""
    moved = (chart["c"] or "").replace("\u2212", "-")
    which = "down" if moved.startswith("-") or "\u25bc" in title else "up"
    way = "" if not moved else ", flat" if not float(moved.strip("+-") or 0) else f", {which} {moved.strip('+-')}%"
    return f"{re.sub(r'(?<=[A-Z])[1-9]!$', '', chart['s'])} is at {chart['p']} on your chart{way}."


def off_a_tab(symbol):
    """The same for a chart that's open in some other tab: "what's IonQ at?". "" when it isn't open, or when TradingView has cut it off and the price is old."""
    import safari

    for tab in safari.read_tabs(quietly=True) or []:
        if price_in(on_the_tabs([tab]), symbol):
            said = safari.page_words(tab) or ""
            behind = BEHIND.search(said)
            return "" if CUT_OFF.search(said) else in_words(IN_THE_NAME.match(tab["title"]), tab["title"]) + (f" That's {behind[1] or behind[2]} minutes behind." if behind else "")
    return ""


# ---------------------------------------------------------------- reading it off the tabs


def on_the_tabs(tabs):
    """{"MNQ1!": (21987.25, 0.46)} for every chart that's open: the price, and how far it is up or down today, in percent."""
    found = {}
    for tab in sorted(reversed(tabs or []), key=lambda tab: bool(tab.get("current"))):  # open twice: the last one here wins, and that's the one in front
        named = IN_THE_NAME.match(tab.get("title") or "") if "tradingview.com/chart" in (tab.get("address") or "") else None
        if named:
            number = lambda text: float(text.replace(",", "").replace("\u2212", "-"))
            found[named["s"]] = number(named["p"]), number(named["c"]) if named["c"] else None
    return found


def price_in(prices, symbol):
    """(price, percent) for a ticker. "MNQ1!" is also there when the chart is one month's contract: "MNQH2027"."""
    short = symbol.split(":")[-1]
    root = re.fullmatch(r"([A-Z0-9]+?)\d!", short)
    return prices.get(short) or next((price for name, price in prices.items() if root and re.fullmatch(rf"{root[1]}[FGHJKMNQUVXZ]\d{{1,4}}", name)), None)


def looked_at():
    import safari

    return on_the_tabs(safari.read_tabs(quietly=True))


def on_the_page(symbol):
    """What TradingView says on that chart: whether it has cut it off, how many charts your plan allows, and how many minutes behind its price is."""
    import safari

    said = [safari.page_words(tab) for tab in safari.read_tabs(quietly=True) or [] if price_in(on_the_tabs([tab]), symbol)]
    limit = next((found for found in (re.search(r"current plan\s+[\w ]+?\s+(\d+)\b", words, re.I) for words in said) if found), None)
    behind = next((found for found in map(BEHIND.search, said) if found), None)
    return {
        "cut": bool(said) and all(CUT_OFF.search(words) for words in said), "most": int(limit[1]) if limit else 0, "behind": int(behind[1] or behind[2]) if behind else 0,
        "live": not behind and any(safari.FRAME.search(words) for words in said),  # its name and timeframe are there to read, and nothing about a delay
    }


def maybe_late(symbol, page):
    """True for futures when the page doesn't say: TradingView's are 10 minutes behind unless you pay for live ones."""
    return bool(re.match(r"(?:CME|CBOT|NYMEX|COMEX)(?:_MINI)?:", symbol)) and not page["behind"] and not page["live"]


def your_plan(page):
    return f"because your plan keeps {page['most']} going at once" if page["most"] else "because it only keeps so many going at once"


def needs(tab, page=""):
    """True when that tab's price is being watched, so another chart shouldn't take its place. Another timeframe of the same one can."""
    from urllib.parse import parse_qs

    wanted = parse_qs(page.partition("?")[2]).get("symbol", [""])[0]
    prices = on_the_tabs([tab])
    return bool(wanted) and any(price_in(prices, watch["symbol"]) for watch in WATCHING if watch["symbol"].split(":")[-1] != wanted.split(":")[-1])


BUSY = set("SPY QQQ IWM DIA TQQQ SQQQ SOXL SPX NDX IXIC DJI RUT NVDA TSLA AAPL AMD MSFT AMZN META GOOGL GOOG PLTR AVGO MU NFLX INTC SMCI COIN MSTR IONQ HOOD".split())


def is_crypto(symbol):
    return bool(re.search(r"^(?:COINBASE|BINANCE|BITSTAMP|KRAKEN|CRYPTO):|USDT$|^(?:BTC|ETH|SOL)USD$", symbol.upper()))


def is_future(symbol):
    return bool(re.search(r"\d!$", symbol))


def can_move(symbol):
    """Whether its price can change around now. For stocks that's from the early hours to the close."""
    import right_now

    there = right_now.new_york()
    if is_crypto(symbol) or is_future(symbol):
        return is_crypto(symbol) or futures_trade()
    return bool(there and right_now.open_day(there.date()) and 4 <= there.hour < right_now.closing(there.date()))


def quiet_for(symbol):
    """How many seconds without a new price mean Safari has stopped the chart. None when the market may really be that quiet."""
    if trading():
        return 60 if is_future(symbol) or is_crypto(symbol) or symbol.split(":")[-1].upper() in BUSY else 240
    return 120 if is_crypto(symbol) else 300 if is_future(symbol) and futures_trade() else None


def in_view(symbols):
    """For each: True when you can see its chart, False when it's covered or in another tab, None when the Mac won't say."""
    import safari

    tabs, seen = safari.read_tabs(quietly=True) or [], {}
    for symbol in symbols:
        sights = [safari.in_sight(tab) for tab in tabs if price_in(on_the_tabs([tab]), symbol)]
        seen[symbol] = True if True in sights else False if sights and None not in sights else None
    return seen


def together(names):
    return re.sub(r", ([^,]*)$", r" and \1", ", ".join(names))


def names_of(watches):
    return list(dict.fromkeys(watch["name"] for watch in watches))


def there_yet(watch, price, percent):
    value = percent if watch["kind"] == "percent" else price
    return value is not None and (value >= watch["at"] if watch["way"] > 0 else value <= watch["at"])


def look(prices, now=None):
    """Goes over what's being watched. Returns [(the ones that got there, the price)] and takes them off the list."""
    now, ready, lost, late, back = now or time.time(), [], [], [], []
    skipped = now - STATE.get("looked", now) > 60  # the Mac was asleep, so nothing is late yet
    STATE["looked"] = now
    for watch in list(WATCHING):
        price, percent = price_in(prices, watch["symbol"]) or (None, None)
        if price is None:
            watch["gone"] = now if skipped else watch.get("gone", now)
            if now - watch["gone"] > 120 and not watch.get("told"):
                lost.append(watch)
            continue
        watch.pop("gone", None), watch.pop("told", None)
        limit = quiet_for(watch["symbol"])
        if price != watch.get("last"):
            if watch.pop("asleep", None) and not there_yet(watch, price, percent):
                back.append(watch)
            watch.update(last=price, moved=now)
        elif skipped or not limit:
            watch["moved"] = now
        elif now - watch.get("moved", now) > limit / 2 and not watch.get("asleep"):
            late.append(watch)
        if there_yet(watch, price, percent):
            WATCHING.remove(watch)
            ready.append((watch, price))
    if not ready:  # a price that got there comes first, and this is said a moment later
        if lost:
            cant_find(lost)
        if back:
            names = names_of(back)
            tell(f"{together(names)} {'are' if len(names) > 1 else 'is'} moving again, and I'm watching {'them' if len(names) > 1 else 'it'}.", 5)
        if any(now - watch["moved"] > quiet_for(watch["symbol"]) for watch in late):
            standing_still(late, now)
    return ready


def cant_find(watches):
    """Their charts aren't open anymore. Out loud while they trade, because you may be counting on it."""
    import mac

    names = names_of(watches)
    whose, many = together([f"{name}'s" for name in names]), len(names) > 1
    for watch in watches:
        watch["told"] = True
    words = f"I can't see {whose} price{'s' if many else ''} anymore. Open {'their charts' if many else 'its chart'}, and I'll keep watching."
    if any(quiet_for(watch["symbol"]) for watch in watches):
        mac.speak(words)
    else:
        tell(words, 9)


def standing_still(watches, now):
    """Their prices haven't changed in a while. Works out which charts Safari has stopped, and says so once."""
    sight = in_view({watch["symbol"] for watch in watches})

    def stuck(watch):  # a quiet stock gets five times as long while you can see its chart
        limit = quiet_for(watch["symbol"])
        return now - watch["moved"] > limit * (5 if sight[watch["symbol"]] and limit > 60 else 1)

    if any(stuck(watch) for watch in watches):
        asleep = [watch for watch in watches if stuck(watch) or sight[watch["symbol"]] is False]  # hidden ones stop together, a little apart
        for watch in asleep:
            watch["asleep"] = True
        stopped(names_of(asleep), all(sight[watch["symbol"]] for watch in asleep), max(now - watch["moved"] for watch in asleep))


def notice_cut_off(now=None):
    """A chart TradingView has cut off says so on its page, so there's no need to wait and see whether its price is only quiet."""
    import mac

    now = now or time.time()
    still = [watch for watch in WATCHING if not (watch.get("asleep") or watch.get("gone") or watch.get("pretend")) and now - max(watch.get("moved", now), watch.get("asked", 0)) > 12 and can_move(watch["symbol"])]
    cut = []
    for watch in still:
        watch["asked"] = now
        page = on_the_page(watch["symbol"])
        if page["cut"]:
            watch["asleep"] = True
            cut.append((watch["name"], page))
    if cut:
        names = list(dict.fromkeys(name for name, _ in cut))
        whose, many = together([f"{name}'s" for name in names]), len(names) > 1
        mac.wait_for_your_hand()
        mac.speak(f"TradingView has cut off {whose} chart{'s' if many else ''}, {your_plan(cut[0][1])}, so I can't watch {'their prices' if many else 'its price'}. Close a chart you don't need, then press Restore connection on {whose}.")


def stopped(names, in_sight, still):
    """These charts aren't updating, so their alerts can't be trusted. Out loud the first two times, and on the screen after that."""
    import mac
    import safari

    open_now = sum("tradingview.com/chart" in tab["address"] for tab in safari.read_tabs(quietly=True) or [])

    STATE["naps"] += 1
    many, whose = len(names) > 1, together([f"{name}'s" for name in names])
    charts = f"{whose} chart{'s' if many else ''} stopped updating"
    if STATE["naps"] > 2:
        tell(f"{charts}, so {'those alerts are' if many else 'that alert is'} waiting. Click on {'each' if many else 'the'} chart to wake it up.", 12)
        return
    minutes = "a minute" if still < 90 else f"{round(still / 60)} minutes"
    late = any(watch.get("behind") for watch in WATCHING if watch["name"] in names)  # then TradingView's own alert would be late too
    better = "set the alert on the platform you trade on" if late else "use TradingView's own alert: click on the chart, then press the left Option key and A"
    mac.wait_for_your_hand()
    mac.speak(
        f"{charts}. For a price you can't miss, {better}." if STATE["naps"] == 2 else
        f"{charts}, so I can't watch {'their prices' if many else 'its price'}. You have {open_now} charts open, and TradingView's free plan only keeps 2 going. Close one you don't need, then press Restore connection on {whose}." if open_now > 2 else
        f"{whose} price{'s haven' if many else ' hasn'}'t moved in {minutes}, so {'their charts' if many else 'its chart'} may be stuck. Reload the page{'s' if many else ''} to be sure." if in_sight else
        f"{charts}, so I can't watch {'their prices' if many else 'its price'}. Click on {'each one' if many else 'it'}, and reload the page if the price still doesn't move.")


def trading():
    """True while the stock market is open."""
    import right_now

    there = right_now.new_york()
    return bool(there and right_now.open_day(there.date()) and (9, 30) <= (there.hour, there.minute) < (right_now.closing(there.date()), 0))


def futures_trade():
    """True while futures trade: from 6 PM the evening before to 5 PM, New York time, for every day the stock market opens. When it closes early, so do they."""
    import right_now

    there = right_now.new_york()
    if not there:
        return False
    if there.hour >= 18:
        return right_now.open_day(there.date() + timedelta(days=1))
    return right_now.open_day(there.date()) and there.hour < (17 if right_now.closing(there.date()) == 16 else 13)


def ring(watch, price):
    """On the screen, with a sound, and out loud, like a timer."""
    import hud
    import mac

    mac.wait_for_your_hand()
    said, late = f"{watch['name']} {watch['said']}", watch.get("behind")
    if late == "maybe":
        said, whole = f"{said} on your chart", f"{said} on your chart. That's 10 minutes behind unless you pay TradingView for live futures."
    elif late:
        said = f"{said.replace(' is ', ' was ', 1)} about {late} minutes ago"
        whole = f"{said}. TradingView is that far behind on it."
    else:
        whole = f"{said}. It's at {shown(price)}."
    hud.show(whole, 25)
    for _ in range(2):
        scripts.command(["afplay", "/System/Library/Sounds/Glass.aiff"], capture_output=True)
    mac.run('on run argv\ndisplay notification (item 1 of argv) with title "Shannon"\nend run', whole)
    mac.speak(said)
    if watch.get("then"):
        mac.due(watch["then"])


def keep_looking():
    while True:
        time.sleep(EVERY)
        try:
            import mac

            after_sleep()
            if not WATCHING:
                rest()
                continue
            stay_up()
            if mac.your_turn():  # what you're saying comes first
                continue
            for watch, price in look(looked_at()):
                write_down()
                ring(watch, price)
            notice_cut_off()
        except Exception as error:  # Safari was busy, or closed. It looks again in a moment
            print(f"I couldn't check the prices: {error}")


def after_sleep(now=None):
    """Nothing can be watched while your Mac's closed or asleep, so it says so once you're back."""
    import checkup
    import mac

    now = now or time.time()
    before, STATE["ticked"] = STATE.get("ticked") or now, now
    if now - before > 300 and WATCHING and not STATE.get("blind"):  # it comes by every few seconds, so your Mac stood still
        STATE["blind"] = before
    if not STATE.get("blind") or not checkup.awake():  # a closed Mac wakes up for a moment now and then, with nobody there
        return
    since, STATE["blind"] = STATE["blind"], None
    names = names_of([watch for watch in WATCHING if watch.get("since", 0) <= since])
    if names:
        length = now - since
        length = mac.spoken_length(round(length / 60) * 60 if length < 3 * 3600 else round(length / 3600) * 3600)
        tell(f"Your Mac was asleep for {length}, so I couldn't watch {together(names)}. I'm watching {'them' if len(names) > 1 else 'it'} again.", 12)


def begin():
    if not STATE["thread"] or not STATE["thread"].is_alive():
        STATE.update(ticked=None, blind=None)
        STATE["thread"] = threading.Thread(target=keep_looking, daemon=True)
        STATE["thread"].start()


def stay_up():
    """Keeps the screen on while a price it's watching can move, for up to eight hours. With the screen off, Safari stops updating."""
    import mac

    if not any(can_move(watch["symbol"]) and time.time() - watch.get("since", 0) < 8 * 3600 for watch in WATCHING):
        rest()
    elif not STATE["awake"] or STATE["awake"].poll() is not None:
        rest()
        try:
            STATE["awake"] = subprocess.Popen(["caffeinate", "-d", "-i", "-t", "28800"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            mac.ALSO_AWAKE.add(STATE["awake"].pid)
        except OSError:
            pass


def rest():
    import mac

    awake, STATE["awake"] = STATE["awake"], None
    if awake:
        mac.ALSO_AWAKE.discard(awake.pid)
        try:
            awake.terminate()
            awake.wait(1)
        except (OSError, subprocess.SubprocessError):
            pass


def write_down():
    """Keeps the list in my_speed.json, so it's still there if Shannon starts over."""
    if WATCHING or scripts.settings().get("watching"):
        scripts.remember(watching=[{key: watch[key] for key in ("symbol", "name", "way", "at", "kind", "said", "since", "behind", "then") if key in watch} for watch in WATCHING if not watch.get("pretend")] or None)


def try_out(symbol, price):
    """For the self-check: watches an open chart for a price it can't reach, for a few seconds. Nothing is opened or said. Returns (whether it all worked, what it did)."""
    if WATCHING:  # yours are left alone
        return True, f"{len(WATCHING)} on"
    start = time.time()

    def soon(it_is):
        until = time.time() + EVERY * 2 + 4  # it doesn't look while you're talking
        while not it_is() and time.time() < until:
            time.sleep(EVERY / 10)
        return it_is()

    pretend = {"symbol": symbol, "name": symbol, "way": 1, "at": price * 1000, "kind": "price", "said": "", "since": start, "last": price, "moved": start, "pretend": True}
    WATCHING.append(pretend)
    try:
        begin()
        looks, lit = soon(lambda: STATE.get("looked", 0) > start), bool(STATE["awake"] and STATE["awake"].poll() is None)
    finally:
        WATCHING[:] = [watch for watch in WATCHING if watch is not pretend]
    if not looks:
        return False, "it isn't looking"
    if lit != can_move(symbol):
        return False, "it left your screen on for nothing" if lit else "it couldn't keep your screen on"
    if not soon(lambda: WATCHING or not STATE["awake"]):
        return False, "it didn't let go of your screen afterwards"
    screen = "keeps your screen on" if lit else "lets your screen sleep while the market's closed"
    return True, f"it looks every {EVERY} seconds, {screen}, and stops when there's nothing to watch"


def pick_up():
    """After a fresh start: what was being watched, unless it's from another day."""
    kept = [watch for watch in scripts.settings().get("watching") or [] if time.time() - watch.get("since", 0) < 20 * 3600]
    if kept and not WATCHING:
        WATCHING.extend(kept)
        begin()
    write_down()


# ---------------------------------------------------------------- setting one, and taking it off


def price_now(symbol, name):
    """(price, percent today) from its tab. Opens the chart if it isn't open. A hidden one that isn't moving is brought up, because that can be an old price."""
    import commands
    import safari

    found = price_in(looked_at(), symbol)

    def next_one(seconds):
        """The new price, as soon as it changes."""
        for _ in range(int(seconds * 2)):
            time.sleep(0.5)
            fresh = price_in(looked_at(), symbol)
            if fresh and fresh != found:
                return fresh
        return None

    mine = [tab for tab in safari.read_tabs(quietly=True) or [] if price_in(on_the_tabs([tab]), symbol)]
    if found and mine and all(safari.in_sight(tab) is False for tab in mine):
        trades = can_move(symbol)
        moving = next_one(4) if trades else None
        if moving:
            return moving
        tell(f"Bringing up {name}'s chart, to be sure its price is up to date.")
        safari.go_to(mine[0])
        return next_one(6 if trades else 3) or found
    if found:
        return found
    tell(f"Opening {name}'s chart. That's where I read the price.")
    safari.open_page(commands.chart_url(symbol, None), new_tab=True)
    for _ in range(24):
        time.sleep(0.5)
        found = price_in(looked_at(), symbol)
        if found:
            return found
    return None


def in_a_row(parts):
    """["hits 28,100", "hits 27,900"] -> "hits 28,100 or 27,900"."""
    first = parts[0].split()[0]
    return " or ".join([parts[0], *(part[len(first) + 1:] if part.startswith(first + " ") else part for part in parts[1:])])


def set_up(symbol, name, marks, then=""):
    page = on_the_page(symbol)
    if page["cut"]:  # the price on it is an old one
        import safari

        safari.go_to(next(tab for tab in safari.read_tabs(quietly=True) if price_in(on_the_tabs([tab]), symbol)))
        tell(f"TradingView has cut off {name}'s chart, {your_plan(page)}. Press Restore connection on it, then ask me again.", 12)
        return True
    now = price_now(symbol, name)
    if not now:
        tell(f"I can't see a price for {name} yet. Say that again once its chart has loaded.", 8)
        return True
    price, percent = now
    added, there = [], []
    for way, said in marks:
        kind = "price"
        if way.endswith("percent"):
            at, kind = float(controls.number(said)) * (1 if way.startswith("up") else -1), "percent"
            words, up = f"is {'up' if at > 0 else 'down'} {abs(at):g} percent", at > 0
            if percent is None:
                tell(f"I can't see how much {name} has moved today. Give me a price instead.", 8)
                return True
            value = percent
        elif way.endswith("points"):
            up = way.startswith("up")
            at = price + float(controls.number(said)) * (1 if up else -1)
            words, value = f"hit {shown(at)}", price
        else:
            at = meant(said, price, way)
            if at is None:
                tell(f"{name} is at {shown(price)} now. Which price should I watch for?", 9)
                return True
            up = way == "above" or way == "hits" and at > price
            words, value = f"{'is above' if way == 'above' else 'is below' if way == 'below' else 'hit'} {shown(at)}", price
        if way in ("above", "below", "up percent", "down percent") and (value >= at if up else value <= at) or way == "hits" and at == price:
            there.append(f"at {shown(price)} right now" if way == "hits" else words.replace("is ", "already ", 1))
            continue
        added.append({"symbol": symbol, "name": name, "way": 1 if up else -1, "at": at, "kind": kind, "said": words, "since": time.time(), "last": price, "moved": time.time(), **({"then": then} if then else {})})
    if not added:
        tell(f"{name} is {there[0]}." + ("" if there[0].endswith("right now") else f" It's at {shown(price)}."), 8)
        return True
    if not WATCHING:
        STATE["naps"] = 0
    for one in added:
        WATCHING[:] = [watch for watch in WATCHING if (watch["symbol"], watch["way"], watch["at"], watch["kind"]) != (one["symbol"], one["way"], one["at"], one["kind"])] + [one]
    write_down()
    begin()
    when = in_a_row([re.sub(r"^hit ", "hits ", one["said"]) for one in added])
    page = page if page["behind"] or page["live"] else on_the_page(symbol)  # it may only just have opened
    behind, maybe = page["behind"], maybe_late(symbol, page)
    charts = len(names_of(WATCHING))
    keep = "its chart" if charts == 1 else "both charts" if charts == 2 else "all the charts"
    and_lit = ", and I'll keep your screen on" if can_move(symbol) else ""
    late = f", about {behind} minutes late, because TradingView is that far behind on it. It was at {shown(price)} then." if behind else f". It's {there[0]}, at {shown(price)}." if there and "right now" not in there[0] else f". It's at {shown(price)} on your chart, which is 10 minutes behind unless you pay TradingView for live futures." if maybe else f". It's at {shown(price)} now."
    if behind or maybe:
        for one in added:
            one["behind"] = behind or "maybe"
        write_down()
    tell(f"I'll tell you when {name} {when}{and_then(added[0])}{late} Keep {keep} open{and_lit}.", 14 if behind or maybe else 10)
    return True


def and_then(watch):
    return f", then \u201c{watch['then']}\u201d" if watch.get("then") else ""


def same_one(watch, symbol):
    return watch["symbol"].split(":")[-1] == symbol.split(":")[-1]


def do(what):
    import mac

    if what[0] == "instead":  # "make that 22,100"
        WATCHING[:] = [watch for watch in WATCHING if watch["symbol"] != what[1] or time.time() - watch["since"] > 180]
    if what[0] in ("set", "instead"):
        return set_up(*what[1:])
    if what[0] == "change":  # "move my alert to 28,200": of two, the nearest one
        mine = [watch for watch in WATCHING if watch["kind"] == "price" and (not what[1] or same_one(watch, what[1]))]
        new = [meant(what[2], watch["last"]) for watch in mine]
        near = [(price != as_number(what[2]), abs(price - watch["at"]) / watch["at"], place) for place, (watch, price) in enumerate(zip(mine, new)) if price is not None and (not what[3] or meant(what[3], watch["at"]) == watch["at"])]
        if not near:
            return mac.speak("You don't have any price alerts." if not WATCHING else "You don't have a price alert on that." if what[1] and not mine else "I couldn't tell which alert you meant.")
        old = mine[min(near)[2]]
        before = [watch for watch in WATCHING if watch is not old]
        WATCHING[:] = before
        done = set_up(old["symbol"], old["name"], [("above" if old["said"].startswith("is above") else "below" if old["said"].startswith("is below") else "hits", what[2])], old.get("then", ""))
        if len(WATCHING) == len(before):  # that one couldn't be set, so the old one stays
            WATCHING.append(old)
            write_down()
        return done
    if what[0] == "stop" and len(what) > 2:  # "cancel the 28,100 alert"
        gone = [watch for watch in WATCHING if watch["kind"] == "price" and (not what[1] or same_one(watch, what[1])) and meant(what[2], watch["at"]) == watch["at"]]
        if not gone:
            return mac.speak(f"You don't have an alert at {what[2]}.")
        WATCHING[:] = [watch for watch in WATCHING if watch not in gone]
        write_down()
        if not WATCHING:
            rest()
        return mac.speak(f"Okay, I'm not watching for {shown(gone[0]['at'])} on {gone[0]['name']} anymore.")
    if what[0] == "stop":
        gone = [watch for watch in WATCHING if not what[1] or watch["symbol"].split(":")[-1] == what[1].split(":")[-1]]
        WATCHING[:] = [watch for watch in WATCHING if watch not in gone]
        write_down()
        if not WATCHING:
            rest()
        return mac.speak((f"Okay, I'm not watching {gone[0]['name']} anymore." if len(gone) == 1 else f"{'Both' if len(gone) == 2 else f'All {len(gone)}'} price alerts are off.") if gone else "You don't have any price alerts." if not WATCHING else "I wasn't watching that one.")
    dark = list(dict.fromkeys(watch["name"] for watch in WATCHING if watch.get("asleep") or watch.get("gone")))
    blind = f" I can't see {' or '.join(dark)}'s price right now, so click on {'its chart' if len(dark) == 1 else 'their charts'}." if dark else ""
    return mac.speak(". ".join(f"I'll tell you when {watch['name']} {re.sub(r'^hit ', 'hits ', watch['said'])}{and_then(watch)}" for watch in WATCHING) + "." + blind if WATCHING else "You don't have any price alerts.")
