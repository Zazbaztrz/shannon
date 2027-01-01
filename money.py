"""Money math, worked out right away: "how much is 20 points on MNQ", "how many can I trade risking $200 with a 20 point stop", "10,000 at 7 percent for 30 years".

It's only arithmetic. It doesn't know your account, and nothing here places a trade.
"""

import math
import re

import controls

# ---------------------------------------------------------------- numbers

TIMES = {"k": 1e3, "thousand": 1e3, "grand": 1e3, "million": 1e6, "mil": 1e6, "mm": 1e6, "billion": 1e9, "bil": 1e9, "trillion": 1e12}
BIG = "|".join(sorted(TIMES, key=len, reverse=True))
N = rf"(?:\$ ?)?(?:(?:\d[\d,]*(?:\.\d+)?|\.\d+)(?: ?(?:{BIG})\b)?|(?:half|a quarter)(?: of)? an? (?:million|billion)|an? (?:thousand|million|billion|trillion)|{controls.NUMBER}(?: (?:{BIG}))?)(?: (?:dollars?|bucks))?"
P = rf"(?P<p>{N}|half a|a half|a quarter(?: of a)?|three quarters(?: of a)?) ?(?:percent|per cent|%)"


def amount(said):
    """"1.2 million", "$10,000" and "two and a half" as numbers, or None."""
    said = re.sub(r"\b(?:dollars?|bucks|usd)\b|\$", " ", (said or "").lower()).strip(" ,")
    said = re.sub(r"\s+", " ", said)
    known = {"half a": 0.5, "a half": 0.5, "half": 0.5, "a quarter": 0.25, "a quarter of a": 0.25, "three quarters": 0.75, "three quarters of a": 0.75}
    if said in known:
        return known[said]
    match = re.fullmatch(rf"(?P<n>\d[\d,]*(?:\.\d+)?|\.\d+) ?(?P<t>{BIG})?", said)
    if match:
        return float(match["n"].replace(",", "")) * TIMES.get(match["t"], 1)
    match = re.fullmatch(rf"(?P<n>half(?: of)? an?|a quarter(?: of)? an?|an?|.+?) (?P<t>{BIG})", said)
    if match:
        part = {"half a": 0.5, "half of a": 0.5, "a quarter of a": 0.25, "a quarter a": 0.25, "a": 1, "an": 1}.get(match["n"])
        part = controls.number(match["n"]) if part is None else part
        return None if part is None else part * TIMES[match["t"]]
    found = controls.number(said)
    return None if found is None else float(found)


def money(value):
    text = f"{abs(value):,.2f}"
    return ("-" if value < 0 else "") + "$" + (text[:-3] if text.endswith(".00") else text)


def tick_money(value):
    """A tick on the ten year is $15.625, and rounding that would add up."""
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return f"${text}" if len(text.partition(".")[2]) > 2 else money(value)


def plain(value, places=2):
    text = f"{value:,.{places}f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def percent(value):
    return f"{plain(value)}%"


# ---------------------------------------------------------------- futures

CONTRACTS = {  # what a full point is worth on one contract, and how big a tick is. From the CME's own contract pages
    "ES": (50, 0.25), "MES": (5, 0.25), "NQ": (20, 0.25), "MNQ": (2, 0.25), "RTY": (50, 0.1), "M2K": (5, 0.1), "YM": (5, 1), "MYM": (0.5, 1), "CL": (1000, 0.01), "MCL": (100, 0.01), "QM": (500, 0.025), "NG": (10_000, 0.001), "QG": (2500, 0.005),
    "MNG": (1000, 0.001), "GC": (100, 0.1), "MGC": (10, 0.1), "SI": (5000, 0.005), "SIL": (1000, 0.005), "HG": (25_000, 0.0005), "MHG": (2500, 0.0005), "PL": (50, 0.1), "ZB": (1000, 1 / 32), "ZN": (1000, 1 / 64), "ZF": (1000, 1 / 128), "ZT": (2000, 1 / 256),
    "6E": (125_000, 0.00005), "M6E": (12_500, 0.0001), "BTC": (5, 5), "MBT": (0.1, 5), "ETH": (50, 0.5), "MET": (0.1, 0.5), "ZC": (50, 0.25), "ZS": (50, 0.25), "ZW": (50, 0.25),
}
CALLED = {
    "e mini nasdaq": "NQ", "mini nasdaq": "NQ", "micro nasdaq": "MNQ", "nasdaq": "NQ", "e mini s and p": "ES", "e mini s&p": "ES", "micro s&p": "MES", "micro s and p": "MES", "s&p 500": "ES", "s&p": "ES", "s and p": "ES", "micro es": "MES", "micro nq": "MNQ", "micro dow": "MYM", "dow": "YM",
    "micro russell": "M2K", "russell": "RTY", "micro crude oil": "MCL", "micro crude": "MCL", "micro oil": "MCL", "crude oil": "CL", "crude": "CL", "oil": "CL", "micro gold": "MGC", "gold": "GC", "micro silver": "SIL", "silver": "SI", "micro copper": "MHG", "copper": "HG",
    "micro natural gas": "MNG", "micro nat gas": "MNG", "natural gas": "NG", "nat gas": "NG", "micro bitcoin": "MBT", "bitcoin": "BTC", "micro ether": "MET", "micro ethereum": "MET", "ether": "ETH", "ethereum": "ETH", "ten year notes": "ZN", "ten year note": "ZN", "10 year note": "ZN", "ten year": "ZN", "10 year": "ZN",
    "thirty year": "ZB", "30 year": "ZB", "bonds": "ZB", "five year": "ZF", "5 year": "ZF", "two year": "ZT", "2 year": "ZT", "micro euro": "M6E", "euro": "6E", "corn": "ZC", "soybeans": "ZS", "beans": "ZS", "wheat": "ZW", "platinum": "PL",
}
SPOKEN = {**CALLED, **{root.lower(): root for root in CONTRACTS}, "m and q": "MNQ", "mmq": "MNQ", "in q": "NQ", "enq": "NQ", "min q": "MNQ", "minq": "MNQ", "i'm in q": "MNQ", "im in q": "MNQ", "them in q": "MNQ", "em in q": "MNQ", "am in q": "MNQ"}
CONTRACT = re.compile(r"(?<![\w$.])(?:/)?(" + "|".join(re.escape(name).replace(r"\ ", r"[\s\-]") for name in sorted(SPOKEN, key=len, reverse=True)) + r")(?:'s|1!)?(?![\w.])", re.I)
MOVE = re.compile(rf"(?<![\w$.])(?P<n>{N}|an?|one|each|per)[\s\-]?(?P<u>points?|ticks?|handles?)\b", re.I)
MOVE_IN_MONEY = re.compile(rf"(?<![\w.])(?P<n>{N}|an?|one)[\s\-]?(?P<u>dollars?|cents?|pennies|penny)[\s\-](?:move|run|drop|rally|swing)\b", re.I)
FILLER = set("""how much what whats what's how's is are was s the a an worth on in of for if i im i'm am i'd long short have had got and it it's that that's thats moves move moved goes go went gone going up down drops dropped drop rises rise rose falls fall fell runs run ran would will do does did
make makes made lose loses lost be been being money dollar dollars per contract contracts lot lots car cars each with by my me against favor way risk risking stop loss profit p l pnl p&l to get gets stopped out at when price market total so then say let's lets let buy bought sell sold trade
trading holding equal equals value cost costs give gives gain gains win wins we're we you hey tell about take takes hit hits target futures only just like position size swing swings rally rallies win minis micros mini micro there's there""".split())


def contract_in(text):
    """(the contract, the text without it, how many of them), or (None, text, 1)."""
    found = [match for match in CONTRACT.finditer(text)]
    if not found or len({SPOKEN[re.sub(r"[\s\-]+", " ", match[1].lower())] for match in found}) > 1:
        return None, text, 1
    match, count = found[0], 1
    before, after = text[: match.start()], text[match.end():]
    many = re.search(rf"(?<![\w.])(?P<c>{N})(?: ?(?:contracts?|lots?|cars?))?(?: (?:of|on|in))?(?: the)? ?$", before, re.I) or None
    if many and amount(many["c"]) is not None and not re.search(r"\b(?:points?|ticks?|handles?)\W*$", before, re.I) and amount(many["c"]) == int(amount(many["c"])) and not re.search(r"\$|dollar|buck|\bat ", before[many.start() - 3 if many.start() > 3 else 0 :], re.I):
        count, before = int(amount(many["c"])), before[: many.start()]
    else:
        many = re.match(rf"^ ?(?P<c>{N}) (?:contracts?|lots?|cars?)\b", after, re.I) or re.search(rf"(?<![\w.])(?P<c>{N}) (?:contracts?|lots?|cars?)\b", before + after, re.I)
        if many and amount(many["c"]):
            count = int(amount(many["c"]))
            before, after = (before + after).replace(many.group(), " ", 1), ""
    return SPOKEN[re.sub(r"[\s\-]+", " ", match[1].lower())], CONTRACT.sub(" ", f"{before} {after}"), count


def only_filler(text):
    return all(word in FILLER for word in re.findall(r"[a-z&']+|\d[\d.,]*", text.lower()))


def in_points(match, root):
    """A move in points: ticks and cents count for less."""
    value = 1.0 if match["n"].lower() in ("a", "an", "one", "each", "per") else amount(match["n"])
    unit = match["u"].lower()
    return None if value is None else value * (CONTRACTS[root][1] if unit.startswith("tick") else 0.01 if unit.startswith(("cent", "penn")) else 1)


def futures(text, here=""):
    """here: the contract on the chart in front of you, for "how much is 20 points" with nothing named."""
    text = re.sub(r"[?!]", " ", text)
    if re.search(r"\b\d+[- ](?:point|tick|handle)s?\b.*\b(?:stop|target|risk)\b", text, re.I):  # where you got in changes nothing about the risk
        text = re.sub(r"\s(?:from|at|in at|filled at)\s\$?\d[\d,]*(?:\.\d+)?(?=[\s,]+(?:with|and|stop|my)\b|\s*,)", "", text, flags=re.I)
    text = re.sub(r"\bone (?=(?:point|tick|handle) (?:on|in|of|worth|for)\b)", "a ", text, flags=re.I)
    if not CONTRACT.search(text):
        if here not in CONTRACTS or not re.search(r"\b(?:points?|ticks?|handles?)\b", text, re.I) or re.search(r"\b(?:basis|percentage) points?\b|\$[A-Z]|\b(?:shares?|stock)\b", text, re.I):
            return None
        text = f"{text.strip(' .')} on {here}"  # you didn't say, so it's that one
    size = re.fullmatch(r"(?:hey |so )*(?:(?:what(?:'s|s| is| are)|how (?:much|big) is|tell me) )?(?:the |a |one |each |1 )?(?P<w>.*?)(?:\W*)", text.strip(), re.I)
    root, rest, count = contract_in(text)
    if not root:
        return None
    point, tick = CONTRACTS[root]
    worth = re.fullmatch(r"(?:hey |so )*(?:(?:what(?:'s|s| is| are)|how much is|how big is|tell me|what does|how much does) )?(?:the |a |one |each |1 |an? )*(?:dollar )?(?:(?P<a>tick|point|handle)s?(?: (?:value|size|worth|cost|multiplier|equal|make))*|multiplier|contract (?:size|value|multiplier)|value of an? (?P<b>tick|point)|contract size)(?: (?:worth|on|for|of|in|with|the|futures|contracts?|is|a))*", re.sub(r"\s+", " ", rest).strip(" ,.'"), re.I)
    if worth and size and not re.search(r"\bthe (?:whole )?(?:point|handle) (?:of|on|in|for|with)\b", text, re.I):  # "what's the point of gold?"
        if (worth["a"] or worth["b"] or "").lower() == "tick":
            return f"{tick_money(point * tick)} a tick on {root}. A tick is {plain(tick, 8)}, and a full point is {money(point)}."
        return f"{money(point)} a point on {root}. A tick is {plain(tick, 8)}, worth {tick_money(point * tick)}."
    asked_how_many = re.match(r"\W*(?:so |hey )*(?:how many|what size|how big of a position)\b", text, re.I)
    between = re.search(rf"\b(?:from|at|in at|entry(?: at| of)?) (?P<a>{N}),? (?:and |then )?(?:i )?(?:to|sell(?:ing)? (?:it |them )?at|sold (?:it |them )?at|(?:get |got |getting )?out at|exit(?:ed|ing)?(?: at)?|cover(?:ed|ing)?(?: it| them)? at|close[ds]?(?: it| them)? at|buy(?:ing)? (?:it |them )?back at|bought (?:it |them )?back at|take profit at|goes to|go to|went to|hits) (?P<b>{N})", rest, re.I)
    if between and not asked_how_many and None not in (amount(between["a"]), amount(between["b"])) and only_filler(rest.replace(between.group(), " ")):
        moved = amount(between["b"]) - amount(between["a"])
        moved = -moved if re.search(r"\bshort|\bsell(?:ing)? .*\bbuy|\bcover|back at", text, re.I) else moved
        total = moved * point * count
        return f"{'Up' if total >= 0 else 'Down'} {money(abs(total))}. That's {plain(abs(moved), 5)} point{'s' * (abs(moved) != 1)} on {count} {root}, at {money(point)} a point."
    move = MOVE.search(rest) or MOVE_IN_MONEY.search(rest)
    moved = in_points(move, root) if move else None
    if not moved:
        return None
    left = rest.replace(move.group(), " ", 1)
    said = f"{move['n']} {move['u'].rstrip('s')}" if move["n"].lower() not in ("a", "an", "one", "each", "per") else f"1 {move['u'].rstrip('s')}"
    if asked_how_many:
        risk = re.search(rf"(?:risk(?:ing)?(?: of| only| just| up to| about)?|with|for|and|on|have|got) (?P<d>{N})(?! ?(?:point|tick|handle|contract))|(?P<d2>\$ ?[\d,.]+|{N}(?= (?:of )?risk))", left, re.I)
        dollars = amount(risk["d"] or risk["d2"]) if risk else None
        each = moved * point
        if not dollars or not only_filler(re.sub(r"\b(?:many|can|could|should|be|use|hold|size|big|max|maximum|number)\b", " ", left.replace(risk.group(), " "), flags=re.I)):
            return None
        fits = int(dollars / each + 1e-9)
        if not fits:
            return f"None. One {root} with a {said} stop already risks {money(each)}."
        return f"{fits} {root}. A {said} stop risks {money(each)} each, so {money(fits * each)} in all."
    if not re.match(r"\W*(?:so |hey |and |then )*(?:how much|what|if|say|let's say|when|my risk|tell me|on|i'm|i am|long|short|\d|an? |one )", text, re.I) or not only_filler(left):
        return None
    total = moved * point * count
    return f"{money(total)}{f' on {count} contracts' if count > 1 else ' a contract'}. {root} is {money(point)} a point."


# ---------------------------------------------------------------- percents, growth, loans, yields

ASK = r"(?:(?:hey|so|and|okay|ok|can you|could you|tell me|calculate|figure out|work out|do you know)[\s,]+)*(?:what(?:'s|s| is| are| was| would be| will be| would)? |how much(?:'s| is| would be| would)? )?(?:the )?"
YEARS = r"(?P<y>[\w.\- ]{1,18}?)[\s\-](?P<unit>years?|yrs?|months?)"


def full(pattern, text):
    return re.fullmatch(pattern, text, re.I)


def years(match):
    value = amount(match["y"])
    return None if value is None else value / (12 if match["unit"].lower().startswith("month") else 1)


def number_of(match, *names):
    found = [amount(match[name]) for name in names]
    return found if None not in found else None


def percents(text):
    match = full(rf"{ASK}(?:percent(?:age)?|%) (?:change|difference|increase|decrease|gain|loss|drop|move|return|growth)(?: (?:from|between|going from|of going from))? (?P<a>{N}) (?:to|and) (?P<b>{N})", text) or full(
        rf"(?:{ASK}|how much (?:of a )?)(?:percent(?:age)? |%)?(?:change|difference|increase|decrease|gain|loss|drop|move|return|growth) (?:from|between) (?P<a>{N}) (?:to|and) (?P<b>{N})(?: (?:in|as a) percent(?:age)?)", text) or full(
        rf"(?:what|how much) percent(?:age)?(?: (?:up|down|change|gain|loss|increase|decrease|drop|move))?(?: is(?: it| that)?)?(?: (?:up|down|going))? (?:from )?(?P<a>{N}) (?:to|versus) (?P<b>{N})", text) or full(rf"(?P<a>{N}) to (?P<b>{N}) is (?:what|how much) (?:of a )?percent(?:age)?(?: (?:change|gain|loss|move|drop|increase|decrease))?", text)
    match = match or full(rf"{ASK}(?:my |the )?(?:(?:percent(?:age)?|%|total) )?(?:return|gain|loss|profit)(?: percentage)? (?:if|when) (?:i|you|we|it) (?:bought|buy|got in|went|goes|go|started|starts)(?: (?:it|in))?(?: at| from)? (?P<a>{N}) (?:and|then|to)(?: (?:i|it))?(?: ?(?:sold|sell|got out|get out|ended|ends|closed|closes|goes|went)(?: (?:it|up))?(?: at| to)?)? ?(?P<b>{N})", text) or full(rf"{ASK}(?:my |the )(?:percent(?:age)?|%)(?: (?:gain|loss|return|change|profit))? (?:from|on|between) (?P<a>{N}) (?:to|and) (?P<b>{N})", text) or full(rf"how (?:far|much|many percent) (?:up|down|off|above|below)(?: in percent)? is (?P<b>{N}) from (?:a high of |a low of )?(?P<a>{N})", text)
    both = match and number_of(match, "a", "b")
    if both and both[0]:
        change = (both[1] - both[0]) / both[0] * 100
        return f"{'Up' if change >= 0 else 'Down'} {percent(abs(change))}."
    match = full(rf"(?:what|how much) percent(?:age)? is (?P<a>{N}) (?:out )?of (?P<b>{N})", text) or full(rf"(?:what|how much) percent(?:age)? of (?P<b>{N}) is (?P<a>{N})", text) or full(rf"(?P<a>{N}) is what percent(?:age)? of (?P<b>{N})", text) or full(rf"{ASK}(?P<a>{N}) (?:out of|over|of) (?P<b>{N}) (?:as a|in) percent(?:age)?", text)
    both = match and number_of(match, "a", "b")
    if both and both[1]:
        return f"{percent(both[0] / both[1] * 100)}."
    match = full(rf"{ASK}(?P<a>{N}) (?P<how>plus|minus|up|down|with a|after a|less|and a|increased by|decreased by|grown by|marked up|marked down) {P}(?: (?P<way>gain|increase|loss|drop|decrease|discount|raise|markup|return|decline|correction|pullback))?", text) or full(rf"(?:add|tack on) {P} (?:to|onto) (?P<a>{N})(?P<how>)(?P<way>)", text) or full(rf"(?:take|knock|subtract) {P} (?:off|from|off of) (?P<a>{N})(?P<how>)(?P<way>loss)?", text)
    both = match and number_of(match, "a", "p")
    if both and (match["how"].lower() not in ("with a", "after a", "and a") or match["way"]):
        less = re.search(r"minus|down|less|decreas|loss|drop|discount|decline|correction|pullback", f"{match['how']} {match['way'] or ''}", re.I) or re.match(r"(?:take|knock|subtract)", text, re.I)
        value = both[0] * (1 + (-1 if less else 1) * both[1] / 100)
        return f"{money(value) if '$' in match['a'] or both[0] >= 1000 or re.search('dollar|buck', match['a'], re.I) else plain(value)}."
    match = full(rf"{ASK}(?:an? )?{P} of (?:an? )?(?P<a>{N})(?: (?:account|portfolio))?", text) or full(rf"{ASK}(?P<a>{N}) times {P}", text) or full(rf"{ASK}(?:an? )?{P} (?:fee |interest |commission |tax )?on (?:an? )?(?P<a>{N})(?: (?:account|portfolio))?", text)
    both = match and number_of(match, "a", "p")
    in_dollars = both and (both[0] >= 10_000 or bool(re.search(r"\$|\b(?:dollars?|bucks|account|portfolio|fee|commission|tax|interest|million|billion|grand|k)\b|\dk\b", text, re.I)))
    if both and (in_dollars or not controls.sums(text)):
        value = both[0] * both[1] / 100
        return f"{money(value) if in_dollars else plain(value)}."
    match = full(rf"{ASK}(?P<b>{N}) (?:basis points?|bps?|bips) (?:on|of) (?P<a>{N})", text)
    both = match and number_of(match, "a", "b")
    if both:
        return f"{money(both[0] * both[1] / 10_000)}."
    match = full(rf"{ASK}(?P<b>{N}) (?:basis points?|bps?|bips) (?:in|as a|to|is what) (?:a )?percent(?:age)?", text)
    if match and amount(match["b"]) is not None:
        return f"{percent(amount(match['b']) / 100)}."
    match = full(rf"(?:how many|what(?:'s| is) .{{0,12}}in) (?:basis points?|bps?|bips) (?:is|are|in|make up) {P}", text) or full(rf"{ASK}{P} (?:in|to|as) (?:basis points?|bps?|bips)", text)
    if match and amount(match["p"]) is not None:
        return f"{plain(amount(match['p']) * 100)} basis points."
    match = full(rf"(?:if|say|when|after) (?:i|it|we|my (?:account|portfolio)|you|the (?:market|stock)|something|a stock)(?: am| are| is|'m)? (?:lose|lost|loses|drop|drops|dropped|down|falls|fell|draws? down) (?:by )?{P},? (?:how much|what) (?:do|does|would|will) .{{0,40}}?(?:back|even|recover).*", text) or full(rf"(?:how much|what)(?: gain| percent| return)?(?: (?:do|would|does)) .{{0,40}}?(?:back to even|get back|recover|break ?even|make (?:it|that) back)(?: (?:from|after|on|if .{{0,20}}?))? (?:a |losing |i lose |i'm down |being down )?{P}(?: (?:loss|drop|drawdown|decline))?", text)
    lost = match and amount(match["p"])
    if lost and lost < 100:
        return f"{percent(lost / (100 - lost) * 100)}. A {percent(lost)} loss takes that much to get back to even."
    return None


def growth(text):
    text = re.sub(rf"^if i (?:put|invest|stick|throw) (?P<a>{N}) (?:in|into (?:it|the market|an index fund|the s&p))(?= (?:at|earning|with)\b)", r"if i invest \g<a>", text, flags=re.I)
    match = full(rf"(?:{ASK}|if i (?:invest|put|put in|put away|started with|start with|had|have|leave) )(?P<a>{N})(?: (?:invested|growing|compounding|compounded|earning|earns?|grows?|making|returning|in the market|be|become|turn into|be worth|grow to))*,? (?:at|earning|with|making|growing at|growing|returning) (?:a )?{P}(?: (?:return|growth|interest|rate|annual return|annually|a year|per year|yearly|compounded|compounding|every year))*,? (?P<m>(?:compounded )?(?:monthly|daily|quarterly) )?(?:for|over|after|in) {YEARS}(?: (?P<m2>compounded (?:monthly|daily|quarterly)))?(?:,? (?:how much|what) .{{0,50}})?", text) or full(
        rf"(?:what|how much) (?:will|would|does|is|'ll) (?P<a>{N}) (?:be(?: worth)?|grow(?:s)? to|become|turn into|worth) in {YEARS} (?:at|with|growing at|earning) (?:a )?{P}(?: (?:return|growth|interest|a year|per year|annually))*(?P<m>)(?P<m2>)", text)
    if match and number_of(match, "a", "p") and years(match):
        start, rate, long = amount(match["a"]), amount(match["p"]) / 100, years(match)
        often = {"m": 12, "d": 365, "q": 4}.get(re.sub(r"^compounded ", "", (match["m"] or match["m2"] or "").strip().lower())[:1], 1)
        end = start * (1 + rate / often) ** (often * long)
        return f"{money(round(end, 0 if end >= 10_000 else 2))}. That's {money(round(end - start, 0 if end >= 10_000 else 2))} of growth."
    match = full(rf"(?:{ASK}|if i |how much (?:will|would|do) i have (?:if i )?)(?:save|invest|put away|put in|put|contribute|contributing|saving|investing|putting(?: away)?) (?P<a>{N}) (?:a|per|every|each) (?P<per>month|week|year)(?: .{{0,20}}?)??,? (?:at|earning|with|making) (?:a )?{P}(?: (?:return|growth|interest|a year|per year|annually))*,? (?:for|over) {YEARS}(?:,? (?:how much|what) .{{0,50}})?", text) or full(
        rf"{ASK}(?P<a>{N}) (?:a|per|every|each) (?P<per>month|week|year) (?:at|earning|with) (?:a )?{P}(?: (?:return|growth|interest|a year|per year|annually))*,? (?:for|over) {YEARS}(?:,? (?:how much|what) .{{0,50}})?", text)
    if match and number_of(match, "a", "p") and years(match):
        each, often, long = amount(match["a"]), {"month": 12, "week": 52, "year": 1}[match["per"].lower()], years(match)
        rate, times = amount(match["p"]) / 100 / often, often * years(match)
        end = each * (((1 + rate) ** times - 1) / rate if rate else times)
        return f"{money(round(end))}. You'd have put in {money(round(each * times))} of that."
    match = full(rf"(?:what|how much) (?:does|will|would|is) (?P<a>{N}) (?:a|per|every|each) (?P<per>month|week|year) (?:turn into|become|grow to|get me|be(?: worth)?|come to|add up to) (?:at|earning|with) (?:a )?{P}(?: (?:return|growth|interest|a year|per year|annually))* (?:for|over|in|after) {YEARS}", text) if not match else match
    if match and match.groupdict().get("per") and number_of(match, "a", "p") and years(match):
        each, often = amount(match["a"]), {"month": 12, "week": 52, "year": 1}[match["per"].lower()]
        rate, times = amount(match["p"]) / 100 / often, often * years(match)
        end = each * (((1 + rate) ** times - 1) / rate if rate else times)
        return f"{money(round(end))}. You'd have put in {money(round(each * times))} of that."
    match = full(rf"(?:how long|how many years)(?: (?:does|will|would) it take| to| until| before| for)*(?: .{{0,24}}?)?? ?(?:doubles?|to double|doubling)(?: (?:my |your |the )?(?:money|account|investment|it))? (?:at|earning|with|growing at) (?:a )?{P}(?: .{{0,25}})?", text) or full(rf"{ASK}(?:rule of 72|doubling time) (?:at|for|on) {P}", text)
    rate = match and amount(match["p"])
    if rate and rate > 0:
        return f"About {plain(math.log(2) / math.log(1 + rate / 100), 1)} years."
    match = full(rf"{ASK}(?:c\.?a\.?g\.?r\.?|cager|kagr|annual(?:ized)? (?:return|growth|rate)|compound annual growth rate|yearly return|return per year)(?: (?:from|of|if .{{0,20}} goes? from|going from|on))? (?P<a>{N}) (?:to|into|growing to|turning into) (?P<b>{N}) (?:over|in|after|for|across) {YEARS}", text)
    if match and number_of(match, "a", "b") and years(match) and amount(match["a"]) > 0:
        return f"{percent(((amount(match['b']) / amount(match['a'])) ** (1 / years(match)) - 1) * 100)} a year."
    match = full(rf"{ASK}present value of (?P<a>{N}) (?:in|over|after) {YEARS} (?:at|with|discounted at) (?:a )?{P}(?: .{{0,20}})?", text) or full(rf"{ASK}(?P<a>{N}) in {YEARS} (?:worth today|worth now|discounted) (?:at|with) (?:a )?{P}(?: .{{0,20}})?", text)
    if match and number_of(match, "a", "p") and years(match):
        return f"{money(round(amount(match['a']) / (1 + amount(match['p']) / 100) ** years(match), 2))} today."
    return None


def loans(text):
    match = full(rf"{ASK}(?:monthly |car |mortgage |loan |house )*(?:payments?|note)(?: be)? (?:on|for|of) (?:a |an )?(?P<a>{N})(?: (?:home |car |auto |house |student |personal )?(?:loan|mortgage|house|car|note))? (?:at|with) (?:a )?{P}(?: (?:interest|rate|interest rate|apr))*,? (?:for|over|on a) (?:a )?{YEARS}(?: (?:loan|mortgage|term))?", text) or full(
        rf"{ASK}(?:monthly |car |mortgage |loan )*(?:payments?|note)(?: be)? (?:on|for|of) (?:a |an )?{YEARS} (?:loan|mortgage|note) (?:of|for) (?P<a>{N}) (?:at|with) (?:a )?{P}(?: .{{0,20}})?", text) or full(
        rf"(?:if i (?:borrow|finance|take out)|borrowing|financing) (?P<a>{N}) (?:at|with) (?:a )?{P}(?: (?:interest|apr))?,? (?:for|over) {YEARS}(?:,? (?:how much|what) .{{0,50}})?", text)
    if match and number_of(match, "a", "p") and years(match):
        borrowed, rate, times = amount(match["a"]), amount(match["p"]) / 1200, round(years(match) * 12)
        each = borrowed * rate / (1 - (1 + rate) ** -times) if rate else borrowed / times
        return f"{money(round(each, 2))} a month. {money(round(each * times - borrowed))} of interest over the whole loan."
    return None


def yields(text):
    match = full(rf"{ASK}tax(?:able)?[\s\-]equivalent yield (?:of|on|for) (?:a )?(?:muni(?:cipal bond)? (?:yielding|paying|at) )?{P}(?: (?:muni|bond|municipal bond|yield))? (?:at|in|for|with|if i'm in) (?:a |the |an )?(?P<t>{N}) ?(?:percent|%)(?: (?:tax|bracket|tax bracket|tax rate|rate))*", text)
    both = match and number_of(match, "p", "t")
    if both and both[1] < 100:
        return f"{percent(both[0] / (1 - both[1] / 100))}."
    match = full(rf"{ASK}current yield (?:of|on|for) (?:a |an )?{P}(?: (?:coupon|bond|coupon bond|note))* (?:at|trading at|priced at|selling for|that costs|with a price of|for) (?P<a>{N})", text)
    both = match and number_of(match, "p", "a")
    if both and both[1]:
        return f"{percent(both[0] * (10 if both[1] > 250 else 1) / both[1] * 100)}."
    match = full(rf"{ASK}(?:dividend )?yield (?:if|when|on|of|for|with)(?: (?:it|a stock|the stock|something))? ?(?:pays|paying|a|an|with a)? ?(?P<d>{N})(?: (?:a year|a share|per share|annually|dividend|annual dividend|in dividends))* (?:and|at|on|with)(?: (?:the|a))?(?: (?:price|stock|share|it|costs|trades|is|trading|of|at))* (?P<a>{N})(?: (?:stock|share|price))?", text)
    both = match and number_of(match, "d", "a")
    if both and both[1]:
        return f"{percent(both[0] / both[1] * 100)}."
    match = full(rf"{ASK}(?:p[\s./]{{0,2}}e|price to earnings|pe ratio|p e ratio)(?: ratio)? (?:if|when|with|of|on|for)(?: (?:the|a|it's))?(?: (?:price|stock|share|is|of|at|trades|trading|with))* (?P<a>{N})(?: (?:stock|share|price|a share))? (?:and|with|on)(?: (?:the|its|it))?(?: (?:earnings|eps|e\.?p\.?s\.?|earned|earns|made|makes|per share|are|is|of|a share))* (?P<e>{N})(?: .{{0,20}})?", text)
    both = match and number_of(match, "a", "e")
    if both and both[1]:
        return f"{plain(both[0] / both[1], 1)}."
    match = full(rf"{ASK}earnings yield (?:at|of|on|for|with) (?:a )?(?:p[\s./]{{0,2}}e (?:of )?)?(?P<e>{N})(?: p[\s./]{{0,2}}e)?", text)
    if match and amount(match["e"]):
        return f"{percent(100 / amount(match['e']))}."
    return None


def shares(text):
    """Shares and options: "if I buy 100 shares at 180 and sell at 195", "how many shares can I buy with 5,000 at 187", "3 calls at 2.50"."""
    match = full(rf"(?:.{{0,40}}? )?(?P<n>{N}) shares(?: of (?P<s>[\w .&'\-]{{1,30}}?))? (?:at|from|bought at|in at) (?P<a>{N}),? (?:and |then )?(?:i |it |they )?(?:to|sell(?:ing)? (?:it |them )?at|sold (?:it |them )?at|(?:goes|go|went|runs|gets) to|(?:get |got )?out at|hits|is now(?: at)?|now at|it's (?:now )?at) (?P<b>{N})(?:,? (?:how much|what) .{{0,50}})?", text)
    found = match and number_of(match, "n", "a", "b")
    if found and found[1]:
        gain = found[0] * (found[2] - found[1])
        gain = -gain if re.search(r"\bshort", text, re.I) else gain
        return f"{'Up' if gain >= 0 else 'Down'} {money(abs(gain))}. That's {percent(abs(found[2] - found[1]) / found[1] * 100)}."
    match = full(rf"(?:how many|what number of) shares(?: of (?P<s>[\w .&'\-]{{1,30}}?))? (?:can|could|would|do) i (?:buy|get|afford)(?: (?:with|for))? (?P<d>{N}) (?:at|if (?:it's|the price is|it is)(?: at)?|when it's(?: at)?) (?P<a>{N})(?: (?:a share|each|per share))?", text)
    found = match and number_of(match, "d", "a")
    if found and found[1]:
        whole = int(found[0] / found[1] + 1e-9)
        return f"{whole:,} shares, for {money(whole * found[1])}."
    match = full(rf"(?:how many|what number of) shares(?: of (?P<s>[\w .&'\-]{{1,30}}?))? (?:can|could|should) i (?:buy|trade|get|hold)(?: if i'm| if i)? risk(?:ing)? (?P<d>{N}) with (?:a )?(?:stop (?P<w>{N}) (?:away|below|under)|(?P<w2>{N})(?: dollar| point)? stop)", text)
    if match and amount(match["d"]) and amount(match["w"] or match["w2"]):
        return f"{int(amount(match['d']) / amount(match['w'] or match['w2']) + 1e-9):,} shares."
    match = full(rf"(?:{ASK}|how much (?:is|are|do|does|would) )(?P<n>{N}) (?:calls?|puts?|options?|option contracts?)(?: (?:on|of) (?P<s>[\w .&'\-]{{1,30}}?))? (?:at|for) (?P<a>{N})(?: (?:each|apiece|cost|worth|a contract|total))*", text)
    found = match and number_of(match, "n", "a")
    if found:
        return f"{money(found[0] * found[1] * 100)}. Each one covers 100 shares."
    return None


PER = r"(?:an?|per|each|every) (?:hour|day|week|month|year)|hourly|daily|weekly|monthly|yearly|annually|annual"
HOURS = {"hour": 1, "day": 8, "week": 40, "month": 2080 / 12, "year": 2080}  # 40 hours a week, 52 weeks


def period(words):
    words = (words or "").lower()
    return next((unit for unit, others in (("hour", "hour"), ("day", "day|daily"), ("week", "week"), ("month", "month"), ("year", "year|annual")) if re.search(others, words)), None)


def wages(text):
    """What pay comes to over another stretch of time: "if I make $22 an hour, how much is that a year"."""
    match = full(rf"(?:(?:so |ok |okay )?(?:if (?:i|you|he|she|they|someone|we) (?:make|makes|made|get|gets|got|earn|earns|earned|get paid|gets paid|pay|paid)|(?:how much|what)(?:'s| is|'d| would)?|{ASK}) )?(?P<d>{N}) (?P<a>{PER})[\s,]+(?:(?:how much|what|then)(?:'s| is| would| does)?(?: (?:that|it|i))?(?: (?:be|come to|come out to|work out to|make|equal))?[\s,]*)?(?:in |over |for )?(?P<b>{PER})(?: (?:salary|pay|wage|rate|before taxes?))*", text)
    if not match or not amount(match["d"]):
        return None
    have, want = period(match["a"]), period(match["b"])
    if not have or not want or have == want:
        return None
    paid = amount(match["d"]) / HOURS[have] * HOURS[want]
    return f"{money(paid)} {'an' if want == 'hour' else 'a'} {want}, at 40 hours a week."


HOW_MANY = r"(?:\d+|an?|one|two|three|four|five|six|seven|eight|nine|ten|another|some|more|half(?: of)?(?: (?:my|the|it))?|all(?: of)?(?: (?:my|the))?|a couple(?: of)?|me)"
A_TRADE = [re.compile(ask, re.I) for ask in (  # these are said to a broker, not to Shannon
    rf"(?:buy|sell|short|long|go (?:long|short)(?: on)?|get (?:long|short)(?: on)?|add|cover|grab|scale (?:in|out)(?: of| to)?|dump)(?: {HOW_MANY})*(?: (?:contracts?|shares?|lots?|micros?|minis?|(?:[\d.,]+ )?(?:calls?|puts?)))?(?: (?:of|on|in|for|more))* (?:the |my )?(?P<n>[\w&.' -]{{1,30}}?)(?: (?:stock|shares?|contracts?|futures|calls?|puts?))?(?: (?:at (?:the )?(?:market|open|close|limit|[\d,.]+)|now|here|right (?:now|here)|market|limit|if .+|when .+|with .+|for me))*",
    rf"(?P<sure>(?:buy|sell|short|grab|add|cover|trim|close|scale out of|scale into)(?: me)? {HOW_MANY}(?: more)? (?:shares?|contracts?|lots?|calls?|puts?|micros?|minis?)(?: (?:of|on) (?:it|this|that|this one))?(?: (?:now|here|right (?:now|here)|at (?:the )?(?:market|open|close|limit|[\d,.]+)|please))*)",
    r"(?P<sure>(?:flatten|liquidate)(?: (?:everything|me|it|out|now|all|this|my .+|the .+))*|(?:go|get|be|flip|stay) (?:long|short)(?: (?:here|now|right (?:here|now)|from here|at (?:the )?\w+))*|(?:get|take) me (?:out(?: of (?:this|it|the trade|my .+|everything))?|flat)(?: now)?|go flat|"
    r"(?:close|exit|cut|trim|reverse|cancel|kill|sell|dump|cover|get out of|get rid of)(?: (?:out|all|half))*(?: of)?(?: (?:my|the|this|that|all my|all the|these|those|every|any|all))* (?:open |working |pending )?(?:positions?|trades?|orders?|longs?|shorts?|contracts?|runners?)(?: (?:now|here|at (?:the )?(?:market|open|close)|on \w+))*|"
    r"(?:take|lock in|book)(?: (?:some|my|the|half|partial))* ?(?:profits?|gains?|partials?)(?: (?:here|now|at [\d,.]+|on (?:this|half)))*|(?:sell|dump|cover|short)(?: (?:it|this|everything|half|all of it|half of it|some|the rest|here|now|the (?:rip|top|open|close)))+|buy(?: (?:the dip|the open|the close|here|more|some more|the breakout|the pullback|at (?:the )?market))+(?: now| here)?|"
    r"(?:put|set|place|add|move|raise|lower|trail|tighten|widen|bring)(?: (?:in|a|an|my|the|up|me))*(?: (?:buy|sell|trailing|hard|protective|market|limit|bracket))* ?(?:stop(?: ?loss)?|limit(?: order)?|take ?profit|target|bracket(?: order)?|order|trade|oco)(?: (?:to|at|on|for|below|above|under|over|around|in|up|down)\b.*)|(?:move|set) (?:my |the )?stops? to (?:break ?even|entry)|"
    r"(?:place|put in|enter|submit|send)(?: (?:a|an|my|the|this))* (?:(?:buy|sell|market|limit|stop|bracket|long|short) )*(?:order|trade|bet)s?(?: .{1,40})?)",
)]


SAID_OUTRIGHT = re.compile(r"\b(?:flatten|liquidate|flat|positions?|stop ?loss|take ?profit|break ?even|longs?|shorts?|contracts?|(?:buy|sell|market|limit|stop|bracket) orders?|my (?:open |working )?(?:trades?|orders?)(?! (?:from|at|with|on)\b))\b", re.I)


CONDITION = re.compile(r"\s+(?:when|if|once|as soon as)\s+(?:it|the price|that|they|we|[\w&.']+)\s+(?:hits?|reach(?:es)?|gets? (?:back )?(?:to|above|below|under|over)|(?:drops?|falls?|dips?|pulls back|comes back|goes?|climbs?|rises?) (?:down |up )?(?:to|above|below|under|over)|is (?:at|above|below|under|over)|breaks?|touch(?:es)?|crosses)\b.*$", re.I)


def without_its_condition(text):
    """"Buy Nvidia when it hits 180" -> "Buy Nvidia"."""
    return CONDITION.sub("", text)


def a_trade(text, one_market, on_a_chart=False):
    """What to say when it sounds like an order for a broker, or None. Shannon never places, changes or closes a trade."""
    said = re.sub(r"^(?:(?:okay|ok|hey|please|now|and|then|so|yeah|let's|go ahead and|can you|could you|just|quick(?:ly)?)[\s,]+)+", "", text.strip(" ,.?!"), flags=re.I)
    if re.match(r"shorts? (?:for|of|on|to)\b", said, re.I):
        return None  # "short of Nvidia" is "chart of Nvidia", misheard
    order = without_its_condition(said)
    if order != said and a_trade(order, one_market, True):  # "buy Nvidia when it hits 180"
        return "Trades are yours to place. I can tell you when it gets there, though: say \u201clet me know when\u201d and the price."
    for ask in A_TRADE:
        match = ask.fullmatch(said)
        if not match:
            continue
        found = match.groupdict()
        name = found.get("n")
        if name and re.match(r"(?:add|cover|grab|dump|long|short)\b", said, re.I) and not re.search(r"\b(?:contracts?|shares?|lots?|calls?|puts?|micros?|minis?)\b", said, re.I) and not (re.match(r"(?:long|short)\b", said, re.I) and one_market(name)):
            continue  # "add VWAP" is an indicator
        symbol = name and one_market(name)
        if found.get("sure") and (on_a_chart or SAID_OUTRIGHT.search(said) and not re.match(r"add\b", said, re.I)) or symbol and (on_a_chart or "!" in symbol or name.isupper() or re.search(r"\b(?:contracts?|shares?|stock|futures|calls?|puts?|micros?|long|short)\b", said, re.I)):
            return "Trades are yours to place. I never touch your broker, so nothing was bought, sold or changed."
    return None


def dollars(amount):
    return f"${amount:,.2f}".removesuffix(".00")


A_TIP = re.compile(r"(?:(?:what(?:'s| is)|how much is|what would be|figure|calculate|give me|work out) )?(?:a |the )?(?P<p>\S+(?: \S+)?) ?(?:percent|%) tip (?:on|for|of) (?:a |an )?\$?(?P<n>[\d.]+|\w+(?: \w+)?)(?: (?:dollars?|bucks|bill|dollar bill|dollar tab))?", re.I)
A_SPLIT = re.compile(
    r"(?:(?:can you |let's |please )*(?:split|divide)|what(?:'s| is)) (?:a |an |the )?\$?(?P<n>[\d.]+|\w+(?: \w+)?)(?P<d> (?:dollars?|bucks)(?: (?:bill|check|tab))?| (?:dollar )?(?:bill|check|tab))? (?:split )?(?:(?P<w>\w+) ways|(?:by|between|among|for) (?P<w2>\w+)(?: (?:people|of us|friends|guys))?)"
    r"(?:,? (?:with|plus|and|including|after) (?:a |an )?(?P<p>\S+(?: \S+)?) ?(?:percent|%)(?: tip)?)?", re.I)


def the_bill(said):
    """"What's a 20 percent tip on 84 dollars", "split 84 dollars three ways with a 20% tip"."""
    import controls

    tip = A_TIP.fullmatch(said)
    if tip:
        rate, bill = controls.number(tip["p"]), controls.number(tip["n"])
        return f"{dollars(bill * rate / 100)}, so {dollars(bill * (100 + rate) / 100)} with the tip." if rate is not None and bill else None
    split = A_SPLIT.fullmatch(said)
    if not split or not (split["d"] or split["p"] or "$" in said):  # "split 90 three ways" is only a number
        return None
    bill, ways, rate = controls.number(split["n"]), controls.number(split["w"] or split["w2"]), controls.number(split["p"]) if split["p"] else 0
    if not bill or not ways or rate is None:
        return None
    whole = bill * (100 + rate) / 100
    return f"{dollars(round(whole / ways, 2))} each." + (f" That's {dollars(whole)} with the tip." if rate else "")


def answer(text, here=""):
    """What to say, or None when it isn't money math."""
    said = re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!")
    said = re.sub(r"(?<=\d),(?=\d{3}\b)", "", said)
    if not 2 <= len(said.split()) <= 40 or not re.search(r"\d|\b(?:a|an|one|two|three|four|five|six|seven|eight|nine|ten|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|tick|point|multiplier)\b", said, re.I):
        return None
    return the_bill(said) or futures(said, here) or shares(said) or wages(said) or percents(said) or growth(said) or loans(said) or yields(said)
