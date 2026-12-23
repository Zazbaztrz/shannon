"""Tells you when a price gets there: "let me know when MNQ hits 22,000", "alert me if Nvidia drops below 180".

It goes by the price in the name of that chart's tab in Safari, like "NVDA 187.54 +1.2%", and looks every few seconds. So the chart has to stay
open, the price is only as fresh as TradingView's is for you, and it's a tap on the shoulder, never a stop. Nothing on the page is pressed.

parse(text) -> ("price watch", ("set", ticker, its name, [(which way, the price as you said it), ...]))
               ("price watch", ("stop", ticker or "")) or ("price watch", ("list",)), or None. do(what) does it on the Mac.
"""

import re
import subprocess
import threading
import time

import controls
import scripts
from hud import tell

KEPT = globals()  # these survive when Shannon picks up new versions of its files
WATCHING = KEPT.get("WATCHING", [])  # [{"symbol", "name", "way": 1 up or -1 down, "at": 22000.0, "kind": "price" or "percent", "said": "hits 22,000"}]
STATE = KEPT.get("STATE", {"thread": None, "awake": None})
EVERY = 3  # seconds between looks
IN_THE_NAME = re.compile(r"^\W*(?P<s>[A-Z0-9][A-Z0-9.!/&_\-]{0,24}) (?P<p>[\u2212-]?[\d,]+(?:\.\d+)?)(?:\s+\S?\s*(?P<c>[+\u2212-]?[\d.]+)\s?%)?(?:\s|$)")

FIRST = r"(?:(?:(?:can|could|would|will) you|please|hey|just|ok|okay|yo|and|then|i (?:want|need) you to|go ahead and)[\s,]+)*"
TELL = (r"(?:let me know|give me (?:a (?:heads[- ]?up|shout|ping|holler|buzz|warning)|an alert)|(?:price )?alert(?: me)?|notify me|warn me|ping me|buzz me|holler(?: at me)?|(?P<t>tell me)|remind me|say something|wake me up"
        r"|(?:set|make|create|add|put)(?: me)?(?: up)? (?:(?:an?|the|another|my) )?(?:new )?(?:price )?alerts?(?: for me)?|watch(?: out)? for|look out for|keep an eye out for)")
WHEN = r"(?:for )?(?:when(?:ever)?|if|once|as soon as|the (?:second|minute|moment)(?: that)?|in case)"
PRICE = r"\$?(?:\d{1,3}:\d\d|\d[\d,]*(?:\.\d+)?(?: ?k\b| \d[\d.]*)?|(?!(?:a|an)\b(?! (?:hundred|thousand|million)))" + controls.NUMBER + r")(?: (?:dollars?|bucks|a share|even|flat|points?))*"
GOES = r"(?:goes?|gets?|is|trades?|moves?|comes?|pushes|closes?|crosses|pops?|breaks?)"
ABOVE = rf"(?:(?:{GOES}|climbs|rises|rallies|runs)(?: back)?(?: up)? (?:above|over|past|higher than|more than)|tops|clears|takes out)"
BELOW = rf"(?:(?:{GOES}|falls|drops|dips|slips|sinks)(?: back)?(?: down)? (?:below|under|beneath|lower than|less than)|loses)"
HITS = r"(?:(?P<past>hit)|hits|reach(?:es)?|touch(?:es)?|tags?|crosses|breaks(?: through)?|(?:gets?|goes|comes|climbs|rises|rallies|runs|falls|drops|dips|pulls)(?: back)?(?: up| down)? to|(?:is|gets|trades)(?: back)? at|prints)"
MOVE = rf"(?:(?P<up>{ABOVE})|(?P<down>{BELOW})|(?P<hits>{HITS}))"
AFTER = r"(?:[\s,]+(?:again|today|tonight|please|for me|right away|on the chart|on trading ?view|this (?:morning|afternoon|week)|tomorrow|thanks|thank you|bro|man))*"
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
STOP = re.compile(
    rf"{FIRST}(?:(?:stop|cancel|delete|remove|clear|turn off|forget|get rid of|end|drop|kill)(?: all(?: of)?)?(?: (?:my|the|that|those|these|your))?(?: (?P<n>[\w&.' \-]{{1,30}}?))? (?:price )?alerts?(?: (?:on|for|at) (?P<n2>[\w&.', \-]{{1,30}}?))?|(?:stop|quit) (?:watching|looking out for|keeping an eye (?:out for|on)) (?P<n3>[\w&.' \-]{{1,30}}?)){AFTER}", re.I)
LIST = re.compile(
    rf"{FIRST}(?:(?:what|which)(?: price)? alerts? (?:do i have|are (?:set|on|there|running)|did i set)(?: (?:set|on|up|right now))*|(?:show|tell|read|give)(?: me)? (?:all )?(?:of )?my (?:price )?alerts|list (?:all )?(?:of )?my (?:price )?alerts|do i have any (?:price )?alerts(?: (?:set|on))?|what (?:are you|prices are you) watching(?: for)?(?: me)?)(?: right now)?", re.I)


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
    if not re.search(r"\balert|watch|look", asked, re.I):
        return False
    if not a_clock(said) or re.search(r"\bprice\b|\$|\d,\d{3}|\.\d|dollars|bucks", asked, re.I):
        return True
    shown_now, value = IN_THE_NAME.match(controls.FRONT.get("title") or ""), controls.number(said) or 0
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


def parse(text):
    text = heard_right(re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip(" ,.?!"))
    if len(text.split()) > 26:
        return None
    if LIST.fullmatch(text):
        return "price watch", ("list",)
    ends = STOP.fullmatch(text)
    if ends:
        name = ends["n"] or ends["n2"] or ends["n3"] or ""
        if re.fullmatch(r"(?:price|all|every|these|those|(?:my|the) (?:other|last))?", name, re.I):
            return "price watch", ("stop", "")
        symbol = ticker_of(name)[0]
        return ("price watch", ("stop", symbol)) if symbol and (WATCHING or ends["n3"] is None) else None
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
            return None  # "tell me when Nvidia hit 200" and "tell me if it's above 200" are questions
        if not match["n"] and not a_price(match[0], match["p"]):
            return None  # "remind me at 5", "alert me at 930"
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


# ---------------------------------------------------------------- reading it off the tabs


def on_the_tabs(tabs):
    """{"MNQ1!": (21987.25, 0.46)} for every chart that's open: the price, and how far it is up or down today, in percent."""
    found = {}
    for tab in tabs or []:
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


def there_yet(watch, price, percent):
    value = percent if watch["kind"] == "percent" else price
    return value is not None and (value >= watch["at"] if watch["way"] > 0 else value <= watch["at"])


def look(prices, now=None):
    """Goes over what's being watched. Returns [(the ones that got there, the price)] and takes them off the list."""
    now, ready = now or time.time(), []
    for watch in list(WATCHING):
        price, percent = price_in(prices, watch["symbol"]) or (None, None)
        if price is None:
            watch.setdefault("gone", now)
            if now - watch["gone"] > 120 and not watch.get("told"):
                watch["told"] = True
                tell(f"I can't see {watch['name']}'s price anymore. Open its chart and I'll keep watching.", 9)
            continue
        watch.pop("gone", None), watch.pop("told", None)
        if price != watch.get("last"):
            watch.update(last=price, moved=now)
        elif now - watch.get("moved", now) > 600 and not watch.get("asleep") and trading():
            watch["asleep"] = True
            tell(f"{watch['name']}'s price hasn't changed in 10 minutes. Click on its tab, in case it's asleep.", 9)
        if there_yet(watch, price, percent):
            WATCHING.remove(watch)
            ready.append((watch, price))
    return ready


def trading():
    """True while the stock market is open."""
    import right_now

    there = right_now.new_york()
    return bool(there and right_now.open_day(there.date()) and (9, 30) <= (there.hour, there.minute) < (right_now.closing(there.date()), 0))


def ring(watch, price):
    """On the screen, with a sound, and out loud, like a timer."""
    import hud
    import mac

    mac.wait_for_your_hand()
    said = f"{watch['name']} {watch['said']}"
    hud.show(f"{said}. It's at {shown(price)}.", 25)
    for _ in range(2):
        subprocess.run(["afplay", "/System/Library/Sounds/Glass.aiff"], capture_output=True)
    mac.run('on run argv\ndisplay notification (item 1 of argv) with title "Shannon"\nend run', f"{said}. It's at {shown(price)}.")
    mac.speak(said)


def keep_looking():
    while True:
        time.sleep(EVERY)
        if not WATCHING:
            rest()
            continue
        try:
            import mac

            if mac.your_turn():  # what you're saying comes first
                continue
            for watch, price in look(looked_at()):
                write_down()
                ring(watch, price)
        except Exception as error:  # Safari was busy, or closed. It looks again in a moment
            print(f"I couldn't check the prices: {error}")


def begin():
    """Starts looking, and asks the Mac not to doze off by itself meanwhile, for up to eight hours."""
    import mac

    if not STATE["thread"] or not STATE["thread"].is_alive():
        STATE["thread"] = threading.Thread(target=keep_looking, daemon=True)
        STATE["thread"].start()
    if not STATE["awake"]:
        try:
            STATE["awake"] = subprocess.Popen(["caffeinate", "-i", "-t", "28800"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            mac.MINE.add(STATE["awake"].pid)
        except OSError:
            pass


def rest():
    import mac

    awake, STATE["awake"] = STATE["awake"], None
    if awake:
        mac.MINE.discard(awake.pid)
        try:
            awake.terminate()
            awake.wait(1)
        except (OSError, subprocess.SubprocessError):
            pass


def write_down():
    """Keeps the list in my_speed.json, so it's still there if Shannon starts over."""
    if WATCHING or scripts.settings().get("watching"):
        scripts.remember(watching=[{key: watch[key] for key in ("symbol", "name", "way", "at", "kind", "said", "since")} for watch in WATCHING] or None)


def pick_up():
    """After a fresh start: what was being watched, unless it's from another day."""
    kept = [watch for watch in scripts.settings().get("watching") or [] if time.time() - watch.get("since", 0) < 20 * 3600]
    if kept and not WATCHING:
        WATCHING.extend(kept)
        begin()
    write_down()


# ---------------------------------------------------------------- setting one, and taking it off


def price_now(symbol, name):
    """(price, percent today) from its tab. Opens the chart if it isn't open."""
    import commands
    import safari

    found = price_in(looked_at(), symbol)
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


def set_up(symbol, name, marks):
    now = price_now(symbol, name)
    if not now:
        tell(f"I can't see a price for {name} yet. Say that again once its chart has loaded.", 8)
        return True
    price, percent = now
    added = []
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
        if way in ("above", "below", "up percent", "down percent") and (value >= at if up else value <= at):
            tell(f"{name} {words.replace('is ', 'is already ', 1)}. It's at {shown(price)}.", 8)
            return True
        if way == "hits" and at == price:
            tell(f"{name} is at {shown(price)} right now.", 8)
            return True
        added.append({"symbol": symbol, "name": name, "way": 1 if up else -1, "at": at, "kind": kind, "said": words, "since": time.time(), "last": price, "moved": time.time()})
    for one in added:
        WATCHING[:] = [watch for watch in WATCHING if (watch["symbol"], watch["way"], watch["at"], watch["kind"]) != (one["symbol"], one["way"], one["at"], one["kind"])] + [one]
    write_down()
    begin()
    when = " or ".join(re.sub(r"^hit ", "hits ", one["said"]) for one in added)
    tell(f"I'll tell you when {name} {when}. It's at {shown(price)} now. Keep its chart open.", 9)
    return True


def do(what):
    import mac

    if what[0] == "instead":  # "make that 22,100"
        WATCHING[:] = [watch for watch in WATCHING if watch["symbol"] != what[1] or time.time() - watch["since"] > 180]
    if what[0] in ("set", "instead"):
        return set_up(*what[1:])
    if what[0] == "stop":
        gone = [watch for watch in WATCHING if not what[1] or watch["symbol"].split(":")[-1] == what[1].split(":")[-1]]
        WATCHING[:] = [watch for watch in WATCHING if watch not in gone]
        write_down()
        if not WATCHING:
            rest()
        return mac.speak((f"Okay, I'm not watching {gone[0]['name']} anymore." if len(gone) == 1 else f"All {len(gone)} price alerts are off.") if gone else "You don't have any price alerts." if not WATCHING else "I wasn't watching that one.")
    return mac.speak(". ".join(f"I'll tell you when {watch['name']} {re.sub(r'^hit ', 'hits ', watch['said'])}" for watch in WATCHING) + "." if WATCHING else "You don't have any price alerts.")
