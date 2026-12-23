"""A voice test you take yourself. Say "Shannon, test my voice", and it puts things on the screen for you to read out loud and keeps score.

Nothing opens while it's going on. When it gets a company's name wrong, it remembers how you say it. The results stay on your computer,
in my_voice_test.txt.
"""

import random
import re
import time
from datetime import datetime
from pathlib import Path

import commands
import controls
import hud
import lessons

KEPT = globals()  # these survive when Shannon picks up new versions of its files
NOW = KEPT.get("NOW", {})  # the test you're taking, or nothing
RESULTS = Path(__file__).resolve().parent / "my_voice_test.txt"
HOW_MANY = 20
PATIENCE = 240  # seconds without a word before it's over
A_PAGE = {"app": "com.apple.Safari", "page": "https://www.example.com/", "title": ""}  # it judges what you read as if you were on an ordinary page

STOP = re.compile(r"(?:(?:ok|okay|shannon|please)[\s,]+)*(?:stop|cancel|quit|exit|end|finish)(?: (?:it|this|that|the|my))?(?: (?:voice )?test)?|(?:i'm|i am|we're|all) (?:done|finished)|never ?mind|that's (?:enough|it|all)|enough|done", re.I)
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


def going():
    """True while you're taking it. It ends by itself if you walk away."""
    if NOW and time.time() - NOW["last"] > PATIENCE:
        NOW.clear()
    return bool(NOW)


def reading():
    """What to read, for the screen, or "" when there's no test going on."""
    return f"{NOW['at'] + 1} of {len(NOW['phrases'])}:  \u201c{NOW['phrases'][NOW['at']]}\u201d" if going() else ""


def put_up(first=""):
    """The next thing to read, under how the last one went. It stays until you've read it."""
    return hud.show(f"{first}\n{reading()}" if first else reading(), PATIENCE, lines=True)


def begin(how_many=HOW_MANY):
    names = random.sample(COMPANIES, how_many // 2)
    phrases = [random.choice(ASKS).format(name) for name in names] + random.sample(OTHERS, how_many - len(names))
    random.shuffle(phrases)
    NOW.clear()
    NOW.update(phrases=phrases, at=0, right=0, wrong=[], learned=[], last=time.time())
    print(f"Voice test: {how_many} things to read out loud.")
    put_up("Voice test. Hold the key and read this out loud. Nothing opens, and \u201cstop\u201d ends it.")
    return True


def the_name_in(phrase):
    for ask in ASKS:
        before, after = ask.split("{}")
        if phrase.startswith(before) and phrase.endswith(after) and phrase[len(before) :] in COMPANIES:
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
    if SKIP.fullmatch(said):
        NOW["phrases"].pop(NOW["at"])
        return finish() if NOW["at"] >= len(NOW["phrases"]) else put_up("Skipped.")
    right = str(meaning_of(text)) == str(meaning_of(phrase))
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
    right, wrong, learned = NOW["right"], NOW["wrong"], NOW["learned"]
    NOW.clear()
    if not right + len(wrong):
        hud.tell("Okay, no voice test.")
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
    """"18 of 20 right on 2026-12-23", or "" if you haven't taken it."""
    try:
        scores = re.findall(r"^(\d{4}-\d\d-\d\d) \d\d:\d\d  (\d+ of \d+ right)", RESULTS.read_text(encoding="utf-8"), re.M)
    except OSError:
        return ""
    return f"{scores[-1][1]} on {scores[-1][0]}" if scores else ""
