"""Reading out loud to Shannon. Say "Shannon, test my voice", and it puts 20 things on the screen for you to read and keeps score.
Say "Shannon, learn my voice", and you go through the hardest things to say (hard_list.txt), as many as you feel like at a time.

Nothing opens while it's going on. When it gets a name wrong, it remembers how you say it. Everything stays on your computer: the scores are in
my_voice_test.txt, and while it's learning your voice, what you read is recorded in the my_voice folder. Your own lines go in my_voice_list.txt.
"""

import json
import random
import re
import time
import wave
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

import commands
import controls
import hud
import lessons

KEPT = globals()  # these survive when Shannon picks up new versions of its files
NOW = KEPT.get("NOW", {})  # what you're reading, or nothing
HERE = Path(__file__).resolve().parent
RESULTS = HERE / "my_voice_test.txt"
LINES, YOUR_LINES = HERE / "hard_list.txt", HERE / "my_voice_list.txt"
VOICE = HERE / "my_voice"  # recordings of what you read, only after "learn my voice"
HOW_MANY = 20
PATIENCE = 240  # seconds without a word before it's over
A_PAGE = {"app": "com.apple.Safari", "page": "https://www.example.com/", "title": ""}  # it judges what you read as if you were on an ordinary page

STOP = re.compile(r"(?:(?:ok|okay|shannon|please)[\s,]+)*(?:stop|cancel|quit|exit|end|finish)(?: (?:it|this|that|the|my))?(?: (?:voice )?test)?|(?:i'm|i am|we're|all) (?:done|finished)|never ?mind|that's (?:enough|it|all)|enough|done", re.I)
AGAIN = re.compile(  # you stumbled over it
    r"(?:(?:no|wait|oops|sorry|ok|okay|hold on|shannon|please)[\s,]+)*(?:(?:let me|can i|i'll|i want to|i need to) )?(?:(?:do|read|say|try|redo|repeat) (?:that|it|this|the last|that last)(?: one)?(?: (?:again|over|once more))?|again|redo|repeat|go back(?: one)?|back|one more time|try again|previous(?: one)?|the last one)(?: (?:please|again))*", re.I)
SKIP = re.compile(r"(?:skip|pass|next)(?: (?:it|this|that|one|this one|that one|please|phrase))*", re.I)

ASKS = ("Pull up a chart of {}", "Show me a chart of {}", "Open the chart for {}", "Let me see a chart of {}")
COMPANIES = """3M|Abbott Laboratories|AbbVie|Accenture|Adobe|Advanced Micro Devices|Aflac|Agilent Technologies|Air Products|Airbnb|Akamai Technologies|Albemarle|Align Technology|Allegion|Alliant Energy|Allstate|Alphabet
Altria|Amazon|Amcor|Ameren|American Electric Power|American Express|American International Group|American Tower|American Water Works|Ameriprise Financial|Ametek|Amgen|Amphenol|Analog Devices|Aon|APA
Apollo Global Management|Apple|Applied Materials|AppLovin|Aptiv|Arch Capital Group|Archer Daniels Midland|Ares Management|Arista Networks|Assurant|AT&T|Atmos Energy|Autodesk|Automatic Data Processing|AutoZone
Avery Dennison|Axon Enterprise|Baker Hughes|Ball|Bank of America|Baxter International|Becton Dickinson|Berkshire Hathaway|Best Buy|Biogen|BlackRock|Blackstone|Block|Bloom Energy|BNY Mellon|Boeing
Booking Holdings|Boston Scientific|Bristol Myers Squibb|Broadcom|Broadridge Financial Solutions|Bunge Global|BXP|Cadence Design Systems|Camden Property Trust|Capital One|Cardinal Health|Carnival|Carrier Global
Carvana|Caterpillar|Cboe Global Markets|CBRE Group|CDW|Cencora|Centene|CenterPoint Energy|CF Industries|Charles River Laboratories|Charles Schwab|Charter Communications|Chevron|Chipotle Mexican Grill|Chubb
Ciena|Cigna|Cincinnati Financial|Cintas|Cisco|Citigroup|Citizens Financial Group|Clorox|CME Group|CMS Energy|Coca-Cola|Cognizant|Coherent|Coinbase|Colgate-Palmolive|Comcast|Comfort Systems USA|ConocoPhillips
Consolidated Edison|Constellation Brands|Constellation Energy|Cooper|Copart|Corning|Corpay|CoStar Group|Costco|CRH|CrowdStrike|Crown Castle|CSX|Cummins|CVS Health|Danaher|Darden Restaurants|Datadog|DaVita
Deckers Brands|Dell Technologies|Delta Air Lines|Devon Energy|Dexcom|Diamondback Energy|Digital Realty|Dollar General|Dollar Tree|Dominion Energy|DoorDash|Dover|DTE Energy|Duke Energy|DuPont|Eaton|eBay|EchoStar
Ecolab|Edison International|Edwards Lifesciences|Elevance Health|Emcor|Emerson Electric|Entergy|EOG Resources|EQT|Equifax|Equinix|Erie Indemnity|Essex Property Trust|Estée Lauder|Everest Group|Evergy|Everpure
Eversource Energy|Exelon|Expand Energy|Expedia Group|Expeditors International|Extra Space Storage|ExxonMobil|F5|FactSet|Fair Isaac|Fastenal|FedEx|FedEx Freight|Ferguson Enterprises|Fifth Third Bancorp
First Solar|FirstEnergy|Fiserv|Flex|Ford Motor|Fortinet|Fortive|Fox|Franklin Resources|Freeport-McMoRan|Garmin|Gartner|GE Aerospace|GE HealthCare|GE Vernova|Gen Digital|Generac|General Dynamics|General Mills
General Motors|Genuine Parts|Gilead Sciences|Global Payments|Globe Life|GoDaddy|Goldman Sachs|Halliburton|Hartford|Hasbro|HCA Healthcare|Healthpeak Properties|Henry Schein|Hershey|Hewlett Packard Enterprise
Hilton Worldwide|Home Depot|Honeywell Aerospace|Honeywell Technologies|Hormel Foods|Howmet Aerospace|HP|Hubbell|Humana|Huntington Bancshares|Huntington Ingalls Industries|IBM|IDEX|Idexx Laboratories
Illinois Tool Works|Illumina|Incyte|Ingersoll Rand|Insulet|Intel|Interactive Brokers|Intercontinental Exchange|International Paper|Intuit|Intuitive Surgical|Invesco|Invitation Homes|IQVIA|Iron Mountain|Jabil
Jacobs Solutions|Johnson Controls|JPMorgan Chase|Keurig Dr Pepper|KeyCorp|Keysight Technologies|Kimberly-Clark|Kimco Realty|Kinder Morgan|KKR|KLA|Kraft Heinz|Kroger|L3Harris|Labcorp|Lam Research|Las Vegas Sands
Leidos|Lennar|Lennox International|Lilly (Eli)|Linde|Live Nation Entertainment|Lockheed Martin|Loews|Lululemon Athletica|Lumentum|LyondellBasell|Marathon Petroleum|Marriott International|Marsh McLennan
Martin Marietta Materials|Marvell Technology|Masco|Mastercard|McKesson|Medtronic|Merck|Meta Platforms|MetLife|Mettler Toledo|MGM Resorts|Microchip Technology|Micron Technology|Microsoft
Mid-America Apartment Communities|Moderna|Mondelez International|Monolithic Power Systems|Monster Beverage|Morgan Stanley|Mosaic|Motorola Solutions|MSCI|NetApp|Netflix|Newmont|NextEra Energy|Nike|NiSource
Nordson|Norfolk Southern|Northern Trust|Northrop Grumman|NRG Energy|Nucor|Nvidia|NVR|NXP Semiconductors|Occidental Petroleum|Okta|Old Dominion|Omnicom Group|ON Semiconductor|Oneok|Oracle|Otis Worldwide|Paccar
Palantir Technologies|Palo Alto Networks|Parker Hannifin|Paychex|PayPal|Pentair|PepsiCo|Pfizer|Philip Morris International|Phillips 66|Pinnacle West Capital|PNC Financial Services|PPG Industries|PPL
Principal Financial Group|Progressive|Prologis|Prudential Financial|PTC|Public Storage|PulteGroup|Qnity Electronics|Qualcomm|Quanta Services|Quest Diagnostics|Ralph Lauren|Raymond James Financial|Reddit
Realty Income|Regency Centers|Regeneron Pharmaceuticals|Regions Financial|Republic Services|ResMed|Revvity|Robinhood Markets|Rocket|Rockwell Automation|Rollins|Roper Technologies|Ross Stores
Royal Caribbean Group|RTX|Salesforce|Sandisk|SBA Communications|Schlumberger|Seagate Technology|Sempra|ServiceNow|SharkNinja|Sherwin-Williams|Simon Property Group|Skydance|Skyworks Solutions|Smurfit Westrock
Snap-on|Solventum|Southern|Southwest Airlines|Starbucks|State Street|Steel Dynamics|Steris|Stryker|Supermicro|Synchrony Financial|Synopsys|Sysco|T-Mobile US|Take-Two Interactive|Tapestry|Targa Resources|Target
TE Connectivity|Teledyne Technologies|Teradyne|Tesla|Texas Instruments|Texas Pacific Land|Textron|Thermo Fisher Scientific|TJX|TKO Group Holdings|Tractor Supply|Trane Technologies|TransDigm Group|Travelers
Trimble|Truist Financial|Twilio|Tyler Technologies|Tyson Foods|Uber|UDR|Ulta Beauty|Union Pacific|United Airlines Holdings|United Parcel Service|United Rentals|UnitedHealth Group|Universal Health Services
Valero Energy|Veeva Systems|Ventas|Veralto|Verisign|Verisk Analytics|Verizon|Vertex Pharmaceuticals|Vertiv|Viatris|Vici Properties|Visa|Vistra|Vivmark Residential|Vulcan Materials|Vylor|Wabtec|Walmart
Walt Disney|Waste Management|Waters|WEC Energy Group|Wells Fargo|Welltower|West Pharmaceutical Services|Western Digital|Weyerhaeuser|Williams-Sonoma|Williams|Willis Towers Watson|Workday|Wynn Resorts
Xcel Energy|Xylem|Yum! Brands|Zebra Technologies|Zimmer Biomet|Zoetis""".replace("\n", "|").split("|")
OTHERS = """Search YouTube for golf tips|Go to Amazon and look for headphones|What's the weather in Denver|Set a timer for ten minutes|Turn it down a little|Pull up pictures of golden retrievers|Open a new tab|Go to the New York Times
How far is it to Chicago|Find parking near the airport|Play some jazz on Spotify|What's fifteen percent of eighty|Show me pictures of the Grand Canyon|Go back to the first tab|Scroll down|Open my downloads|What time does the market close
Put Safari on the left and Notes on the right|Take a screenshot|Make the text bigger|Close this tab|I'm hungry for pizza|Go to Target and look for lamps|How's the traffic|Pull up the heat map|Mute it|Skip ahead thirty seconds
Search for flights to Denver on Friday|Open my email|Start dictation|Go to Wikipedia and search for Alan Turing|Show me the news about the Fed|Set an alarm for seven in the morning|What movies are playing near me|Directions to Yellowstone
Turn up the brightness|Find me a barber shop nearby|Open my calendar|Look up the book Project Hail Mary|Refresh the page""".replace("\n", "|").split("|")


def meaning_of(text):
    """What Shannon would do with this on an ordinary page. Changes nothing."""
    front = dict(controls.FRONT)
    controls.FRONT.update(A_PAGE)
    try:
        return commands.would_do(commands.fix_words(text))
    finally:
        controls.FRONT.clear()
        controls.FRONT.update(front)


def alike(one, other):
    """The same action, give or take capitals, punctuation and a few seconds on the clock."""
    a, b = (re.split(r"(\d+(?:\.\d+)?)", str(action).lower()) for action in (one, other))
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        number = x[:1].isdigit() and y[:1].isdigit()
        if number and abs(float(x) - float(y)) > (5 if float(x) >= 1000 else 0) or not number and re.sub(r"[.,!?'\"\u2018-\u201d]", "", x) != re.sub(r"[.,!?'\"\u2018-\u201d]", "", y):
            return False
    return True


def understood(phrase, text):
    """True if what it heard comes to the same thing. For a question that goes to Claude, the words themselves have to be right."""
    meant, got = meaning_of(phrase), meaning_of(text)
    if meant is None:
        read, heard = (commands.norm(commands.fix_words(words)).split() for words in (phrase, text))
        return got is None and SequenceMatcher(None, read, heard, autojunk=False).ratio() >= 0.9
    return got is not None and alike(meant, got)


def going():
    """True while you're reading. It ends by itself if you walk away."""
    if NOW and time.time() - NOW["last"] > PATIENCE:
        NOW.clear()
    return bool(NOW)


def reading():
    """What to read, for the screen, or "" when there's nothing going on."""
    return f"{NOW['before'] + NOW['at'] + 1} of {NOW['before'] + len(NOW['phrases'])}:  \u201c{NOW['phrases'][NOW['at']]}\u201d" if going() else ""


def put_up(first=""):
    """The next thing to read, under how the last one went. It stays until you've read it."""
    return hud.show(f"{first}\n{reading()}" if first else reading(), PATIENCE, lines=True)


def start(phrases, before=0, keep=False):
    NOW.clear()
    NOW.update(phrases=phrases, at=0, before=before, keep=keep, right=0, wrong=[], learned=[], last=time.time())


def begin(how_many=HOW_MANY):
    """"Shannon, test my voice"."""
    names = random.sample(COMPANIES, how_many // 2)
    phrases = [random.choice(ASKS).format(name) for name in names] + random.sample(OTHERS, how_many - len(names))
    random.shuffle(phrases)
    start(phrases)
    print(f"Voice test: {how_many} things to read out loud.")
    put_up("Voice test. Hold the key and read this out loud. Nothing opens, and \u201cstop\u201d ends it.")
    return True


def lines():
    """Yours first, then the hard list."""
    found = []
    for file in (YOUR_LINES, LINES):
        try:
            found += [line.strip() for line in file.read_text(encoding="utf-8").splitlines() if line.strip() and not line.lstrip().startswith("#")]
        except OSError:
            pass
    return list(dict.fromkeys(found))


def so_far():
    """What you've read, in order: [{"read": ..., "heard": ..., "right": ..., "file": ..., "when": ...}]."""
    try:
        return json.loads((VOICE / "what_you_read.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def learn():
    """"Shannon, learn my voice": the hard list from where you left off. Once you've read it all, the ones it got wrong."""
    everything, read = lines(), {one["read"]: one["right"] for one in so_far()}
    left = [line for line in everything if line not in read]
    again = [line for line in everything if not read.get(line)] or everything
    if not everything:
        hud.tell("I can't find hard_list.txt in Shannon's folder.")
        return False
    VOICE.mkdir(exist_ok=True)
    start(left or again, before=len(everything) - len(left) if left else 0, keep=True)
    print(f"Learning your voice: {len(NOW['phrases'])} lines to read.")
    put_up(("Picking up where you left off. " if read and left else "Now the ones I got wrong. " if read else "") + "Hold the key and read each one out loud. Nothing opens. \u201cAgain\u201d redoes one, and \u201cstop\u201d takes a break."
           " I keep recordings of these on your Mac, in the my_voice folder.")
    return True


def keep(phrase, heard, right):
    """Saves what you just read, as a recording and in the list."""
    import numpy

    read = so_far()
    name = f"{len(read) + 1:03} {re.sub(r'[^A-Za-z0-9 ]+', '', phrase)[:60].strip()}.wav"
    audio = NOW.pop("audio", None)
    try:
        if audio is not None:
            with wave.open(str(VOICE / name), "wb") as file:
                file.setnchannels(1), file.setsampwidth(2), file.setframerate(16_000)
                file.writeframes((numpy.clip(numpy.asarray(audio, dtype="float32").reshape(-1), -1, 1) * 32767).astype("<i2").tobytes())
        read.append({"read": phrase, "heard": heard, "right": right, "file": name if audio is not None else "", "when": f"{datetime.now():%Y-%m-%d %H:%M}"})
        (VOICE / "what_you_read.json").write_text(json.dumps(read, indent=1, ensure_ascii=False), encoding="utf-8")
    except OSError as error:
        print(f"I couldn't save that one: {error}")


def take_back():
    """Goes back one, as if you hadn't read it."""
    if not NOW["at"]:
        return False
    NOW["at"] -= 1
    phrase = NOW["phrases"][NOW["at"]]
    if NOW["wrong"] and NOW["wrong"][-1][0] == phrase:
        NOW["wrong"].pop()
    else:
        NOW["right"] -= 1
    read = so_far() if NOW["keep"] else []
    if read and read[-1]["read"] == phrase:
        last = read.pop()
        try:
            if last["file"]:
                (VOICE / last["file"]).unlink(missing_ok=True)
            (VOICE / "what_you_read.json").write_text(json.dumps(read, indent=1, ensure_ascii=False), encoding="utf-8")
        except OSError as error:
            print(f"I couldn't take that one back: {error}")
    return True


def the_name_in(phrase):
    """Sysco, from "Pull up a chart of Sysco"."""
    for ask in ASKS:
        before, after = ask.split("{}")
        if phrase.startswith(before) and phrase.endswith(after) and "symbol=" in str(meaning_of(phrase)):
            return phrase[len(before) :]
    return ""


def taken(name):
    """True if what it heard has a chart of its own, like Cisco for Sysco, so it has to keep meaning that."""
    asked = f"Pull up a chart of {name}"
    return "symbol=" in str(meaning_of(asked)) and commands.how_sure(asked) == 2


def hear(text):
    """Marks what you just read, and puts up the next one. True if it understood you."""
    NOW["last"] = time.time()
    said = text.strip().strip(".,!?")
    phrase = NOW["phrases"][NOW["at"]]
    if STOP.fullmatch(said):
        return finish()
    if AGAIN.fullmatch(said):
        return put_up("Go ahead." if take_back() else "That's the first one.")
    if SKIP.fullmatch(said):
        NOW["phrases"].pop(NOW["at"])
        return finish() if NOW["at"] >= len(NOW["phrases"]) else put_up("Skipped.")
    right = understood(phrase, text)
    if NOW["keep"]:
        keep(phrase, said, right)
    print(f"{'Right' if right else 'Wrong'}: {phrase}" + ("" if right else f"  ->  {said}"))
    if right:
        NOW["right"] += 1
    else:
        NOW["wrong"].append((phrase, said))
        name = the_name_in(phrase)
        heard = lessons.heard_as(said, name) if name else ""
        if heard and not taken(heard) and lessons.how_you_say(heard, name):
            NOW["learned"].append(name)
    NOW["at"] += 1
    if NOW["at"] >= len(NOW["phrases"]):
        finish()
    else:
        put_up("Got it." if right else f"I heard \u201c{said[:90]}\u201d")
    return right


def in_a_row(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def finish():
    """The score, and what it missed."""
    right, wrong, learned, learning = NOW["right"], NOW["wrong"], NOW["learned"], NOW["keep"]
    NOW.clear()
    if not right + len(wrong):
        hud.tell("Okay, another time." if learning else "Okay, no voice test.")
        return True
    if learning:
        read = {one["read"]: one["right"] for one in so_far()}
        left = sum(line not in read for line in lines())
        hud.tell(f"{right} of {right + len(wrong)} right." + (f" {left} to go. Say \u201cShannon, learn my voice\u201d to carry on." if left else
                 f" That's everything, with {sum(read.values())} of {len(read)} right." + (" Say \u201cShannon, learn my voice\u201d again for the ones I got wrong." if not all(read.values()) else "")), 20)
        return True
    score = f"{right} of {right + len(wrong)} right"
    missed = [the_name_in(phrase) or f"\u201c{phrase}\u201d" for phrase, _ in wrong]
    hud.tell(" ".join(filter(None, [
        f"Voice test: {score}.", f"Missed {in_a_row(missed[:6])}{' and more' if len(missed) > 6 else ''}." if missed else "", f"I'll remember how you say {in_a_row(learned)}." if learned else ""])), 20)
    try:
        with RESULTS.open("a", encoding="utf-8") as file:
            file.write(f"{datetime.now():%Y-%m-%d %H:%M}  {score}\n" + "".join(f"    read: {phrase}  |  heard: {said}\n" for phrase, said in wrong))
    except OSError:
        pass
    return True


def last_time():
    """"18 of 20 right on 2026-12-23", or "" if you haven't taken it. And how far you are in the hard list."""
    read = {one["read"]: one["right"] for one in so_far()}
    learned = f"{len(read)} of {len(lines())} hard lines read, {sum(read.values())} right" if read else ""
    try:
        scores = re.findall(r"^(\d{4}-\d\d-\d\d) \d\d:\d\d  (\d+ of \d+ right)", RESULTS.read_text(encoding="utf-8"), re.M)
    except OSError:
        scores = []
    return "; ".join(filter(None, [f"{scores[-1][1]} on {scores[-1][0]}" if scores else "", learned]))
