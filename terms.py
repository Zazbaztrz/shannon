"""Words that speech models don't know well, put right by how they sound: "covered coals" is covered calls, "back gradation" is backwardation, "Marks Brownlee" is Marques Brownlee.

Each list only counts in the kind of sentence it belongs in. Money terms go with "look up" and "what is", shows with "play" and "put on",
places with "how far is", and sites with "open". Whatever you named has to match as a whole, so a word in the middle of a sentence is left alone.
"""

import re
from functools import lru_cache

import shop_names
import sounds

SO = r"(?:(?:(?:hey|ok|okay|so|now|and|then|yo|alright|please|shannon|just|can you|could you|would you|will you|i want to|i wanna|let's|lets|go ahead and|go to youtube and|open youtube and)[\s,]+)*)"

# what it's called, then how it also gets written down
MONEY = """gamma exposure:gummy exposure,gum exposure|theta decay:they to decay|implied volatility:implied fertility|historical volatility|realized volatility|buffer ETF:buffer eat f|buffer ETFs|covered call|covered calls:covered coals,cover calls|protective put|protective puts|cash secured put|cash secured puts
iron condor|iron condors|iron butterfly|butterfly spread|calendar spread|vertical spread|credit spread|debit spread|bull call spread|bear put spread|straddle|strangle|open interest|order flow|VWAP:v wap,vee wap,view app,b wap,v-wap
Fibonacci retracement:the bonacci retracement,for banachi retracement,fibonacci retracements|Bollinger Bands:ballenger bands,bowling her bands,bollinger band|relative strength index|MACD:mac d,mack d,mac dee,mag d|stochastic oscillator|support and resistance|Sharpe ratio:sharp ratio,shark ratio|Sortino ratio:sore tino ratio|Treynor ratio:trainer ratio,trainor ratio|information ratio
yield curve:the yell curve,yield curb|inverted yield curve|yield to maturity|yield to call|contango:contangled,contingle,can tango,con tango,contain go|backwardation:back gradation,backgradation,back radiation,backward ation,backward nation,back rotation|dollar cost averaging:dollar cost everything,dollar cost average ing,dollar cause averaging
Roth IRA:roth array,wroth ira,ross ira,roth eye ra,rothira,roth area,raw thira|traditional IRA|Roth conversion:ross conversion,wroth conversion|SEP IRA|simple IRA|backdoor Roth:backdoor ross|fiduciary duty:for juicery duty,for judiciary duty,fiduciary duties|fiduciary:for juicery,feduciary
tax loss harvesting:tax laws harvesting,tax law harvesting,tax lost harvesting|wash sale rule:wash sail rule,watch sale rule|wash sale|required minimum distribution|required minimum distributions|municipal bond|municipal bonds:municipal bones|treasury bill|treasury bills|treasury bond|treasury bonds|treasury note|treasury notes|corporate bonds|zero coupon bond|zero coupon bonds|callable bond|convertible bond|convertible bonds
put call ratio:picol ratio,pickle ratio,pakal ratio,put coal ratio,put cole ratio,puck all ratio|put call parity:put call parody,pickle parity|dark pool|dark pools|short interest|short squeeze|gamma squeeze|margin call|Black-Scholes:black skulls,black shoals,black skoals,black scholes|Black-Scholes model:black schools model,black shows model,black souls model,black holes model|Black-Scholes formula:black schools formula,black shows formula,black souls formula,black holes formula|Monte Carlo simulation:money carlo simulation|value at risk|standard deviation|tracking error|expense ratio
basis points|capital gains tax|cost basis|step up in basis|estate tax|gift tax|irrevocable trust|revocable trust|living trust|whole life insurance|term life insurance|variable annuity|fixed indexed annuity|SBLOC:s block,es block,s bloc,espy lock,sb lock|modern portfolio theory|efficient frontier|capital asset pricing model|CAPM:cap m,cap em|arbitrage pricing theory|efficient market hypothesis
discounted cash flow|free cash flow|enterprise value|EBITDA:ebit da,a bit da,e bit da,ebida,a bitta|price to earnings ratio|PEG ratio|price to book ratio|dividend yield|dividend aristocrats|sector rotation|factor investing|risk parity|quantitative easing|quantitative tightening|fed funds rate|consumer price index|producer price index|nonfarm payrolls:non farm pay roles|stagflation
delta hedging|delta neutral|zero DTE:zero d t e,zero dt e|assignment risk|dealer positioning|bid ask spread|slippage|Form ADV:form a d v|Howey test:howie test,howy test,how he test|Uniform Securities Act|Investment Advisers Act|soft dollars|front running|insider trading"""

SHOWS = """Bob Does Sports:bob the sports,bob desports,bob does sport|Rick Shiels:rick shields,rick shells,rick shiels golf|Bryan Bros:brian bros,brian brothers,brine bros,bryan brothers|Grant Horvat:grant hor vat,grant horvath,grant horror bat|Peter Finch|Micah Morris:mica morris,mike a morris|Fat Perez:fat paris,fat press|GM Golf:emgol,dm golf,tm golf,jm golf,ym golf,g m golf,gem golf,jim golf|No Laying Up:no lying up,no layin up,no lane up|Fore Play:foreplay|Good Good:good good
Barstool Sports:bar stool sports|Dude Perfect:do perfect,due perfect,dud perfect|MrBeast:mister beast,mr beast|Pat McAfee:pat mcafe,bat mcafee,pat mac afee,pat mc a fee|Theo Von:theo vaughn,theo von,the o von,leo von,theo vaughan|Joe Rogan:joe rogen,jo rogan|Shawn Ryan:sean ryan,shaun ryan|Lex Fridman:lex friedman,lex freedman,lexi freeman|Huberman Lab:human lab,hooberman lab,huberman labs,huber man lab|Acquired|All-In:all in
Odd Lots:odd lots,odd lot,add lots|Animal Spirits:animal spirit|Chat With Traders:chat with traitors|Motley Fool:the motley fool,mostly fool,motley full|Planet Money|SmartLess:smart less,smart list,smart lists|New Heights:new height,new hights|Mad Money|Squawk Box:squawk parks,squad box,squat box,squawk bach|Fast Money|Closing Bell|Halftime Report|Call Her Daddy|Crime Junkie|The Daily
Graham Stephan:graham stefan,graham steven,gram stephan,graham stephen|Andrei Jikh:andre jick,andre jik,andrei jick,andre geek|Meet Kevin:meat kevin,me kevin|Patrick Boyle:patrick boil|The Plain Bagel:the plane bagel,plain bagel,plane bagel|Ben Felix:ben phoenix|Coffeezilla:coffee zilla,coffee zella|Veritasium:very tasium,vera tasium,verities ium,verit asium|Mark Rober:mark robber,mark roeber,mark rover|Marques Brownlee:marks brownlee,marx brownlee,marcus brownlee,marquez brownlee,mark is brownlee
Linus Tech Tips:line is tech tips,linus tech tip,linas tech tips|Fireship:fire ship,fyship,phyship,fire chip,fire sheep|Khan Academy:con academy,kahn academy,can academy|Bill Simmons:bill simmonds|Dave Ramsey:dave ramsay|Kill Tony:kill tony|Diary of a CEO:diary of a c e o|Modern Wisdom|Stuff You Should Know|This American Life|Radiolab:radio lab|Freakonomics:freak anomics,freak a nomics|Hidden Brain|TED Talks:ted talk"""

PLACES = """Hilton Head:hilton hat,hilltop head|Pebble Beach:pebbles beach|Pinehurst:piner's,py nurse,pine hurst,pine nurse,pine hers|Bandon Dunes:band in dunes,abandon dunes,bandon dudes|TPC Sawgrass:tbc sawgrass,tpc saw grass,t p c sawgrass|Augusta National|Bethpage Black:beth page black,betteach black,bethe black,best page black,beth paige black|Whistling Straits:whistling streets,wrestling straits,whistling straights
Torrey Pines:story pines,tory pines,tori pines,torry pines|Harbour Town:harbor town|Myrtle Beach:mirtle beach,turtle beach|Asheville:ash ville,nashville north carolina|Shinnecock Hills:chinook hills,shinny cock hills|Oakmont|Winged Foot|Sea Island:see island|Erin Hills:aaron hills|Chambers Bay|Streamsong:stream song
St Andrews:saint andrews|Carnoustie:car new sty,carnoosty|Quail Hollow:quell hollow|East Lake|Bay Hill|Riviera Country Club|TPC Scottsdale:tbc scottsdale|Valhalla|Southern Hills|Kapalua:cop a lua|Savannah:savanna|Charlotte|Raleigh:rally,rawly|Greenville|Outer Banks|Amelia Island:a million island"""

SITES = """ESPN:asbn,as bian,aspn,es bn,yes pn,espy n|Finviz:fin this,fan this,fin vis,fin whiz,thin viz,finn viz,fin wiz|Koyfin:quiffin,coffin,coy fin,koi fin,coy thin,coifin|PGA Tour:pu tour,peytour,your tour,ye tour,ye tore,p g a tour,pg tour,pj tour,pge tour|Uber Eats:your reads,uber reads,over eats,hoover eats|TradingView:trading you,training view,trade in view,trading few
thinkorswim:thinker swim,think or swam,thing or swim,think your swim|Tradovate:trade a vate,trado bait,tray devate,trade of eight,tradovade,trotivay,tritovay,trade ovate|NinjaTrader:ninja traitor,ninja trade her,ninja trade or|Stocktwits:stock tweets,stock twitch,stock twits|Webull:we bull,wee bull,weibull,weeble|Robinhood:robin hood,robbing hood|Investopedia:investa pedia,invest a pedia
MarketWatch:market watch|Morningstar:morning star|Seeking Alpha:seeking alfa,seek an alpha,sea king alpha|Unusual Whales:unusual wales,usual whales|SpotGamma:spot gamma,spot gama,spot camera|Topstep:top step,tip step,tub stip,tubstip,top stop|DoorDash:door dash,door ash|Instacart:insta cart,instant cart|Midjourney:mid journey|LinkedIn:linked in,link din,link den,length in
GitHub:get hub,git hub,kit hub,git up|Vercel:versel,verse l,for cell,hercel,ver sell,vercell|Netlify:net lify,net liffy,netla fy|Figma:fig ma,big ma|Quizlet:quiz let,quiz lit,quizlit|Grammarly:grammar lee,grammar ly|Perplexity|GolfNow:golf now,golf know|Yahoo Finance:yahoo finances,yahoo fine ants|ChatGPT:chat gpt,chad gpt,chat g p t,chat jesus,chat ticket,chat if you,chat gbt,chad gbt,chat you pt,chachi pt,chat gee pee tee
Airbnb:airbn,erban,air bnb,air b and b,air bean bee,erbnb,airbnbs|Vrbo:verbo,vervo,v r b o,virbo,the darbido|Best Buy:best by,best bye,bess buy|Lowe's:lows|Vuori:duori,viori,the worry,vory,vuory|BBC:b b c|CNN:c n n,see in in|Bloomberg:bloomed,bloom berg,blumberg,bloomerg,blue mode|CBOE:see bow,see bo,c b o e,cebo,sibo,see boy
CFA Institute:c f a institute,cf a institute,see f a institute,cfa in stitute|AccuWeather:a cool weather,a coup weather,a q weather,acu weather,accu weather,a queue weather|Fandango:fendango,vandango,vendango,sandango,fan dango,van dango|IMDb:in db,in dd,im db,i m d b,i am db,n d v|NerdWallet:nerd bullet,nerd wallet,nerd with it,nerd wallets
NBC News:nb see news,n b c news,n b see news,nd c news|Supabase:superbase,super base,super bass|Giphy:jiffy,giffy,jiffies|TradeZella:tradeza,trade zaw,trade zella,trade sella,trades ella|AMC Movies:am see movies,amm see movies,a m c movies
iMovie:eye movie,i movie,i'm movie|Realtor.com:readalter.com,realtor dot com,re alter.com,readeltor.com,real tour.com|CBS Sports:cbs sport,see bs sports|Zillow:zello w,zilo,zillo,the low|Redfin:red fin,redfern,red finn|Etsy:etsey,etzy,at sea|Resy:rezzy,resey,rasai,rezi|Polymarket:polly market,poly market|GolfWRX:golf w r x,golf devorex,golf wr ex,golf w.r.x,golf wrecks,golf wrx,golf wr at|Kalshi:kal she,cal she,kelshi,call she"""


def plain(words):  # "Lowe's" -> "lowes"
    return re.sub(r"[^a-z0-9]", "", words.lower())


SITES_NAMED = {plain(entry.partition(":")[0]) for entry in re.split(r"[|\n]", SITES)}


def read(listed):
    """[(how it sounds, the way it was written, what it's called)], with the ways it gets misheard counted as the thing itself."""
    ready = []
    for entry in filter(None, re.split(r"[|\n]", listed)):
        name, _, also = entry.partition(":")
        for way in dict.fromkeys([name, *filter(None, also.split(","))]):
            ready.append((sounds.sounds(way), plain(way), name))
    return ready


def ordinary(words):
    """True when it's made of everyday words, like "short interests". Those only count when they're in the list."""
    return all(word in shop_names.EVERYDAY or word.rstrip("s") in shop_names.EVERYDAY for word in re.sub(r"[^a-z ]", "", words.lower()).split())


OF_MONEY = r"(?:formulas?|models?|pricing|equations?|limits?|rules?|strateg\w+|examples?|calculators?|charts?|definitions?|meaning|explained|works?|means?|is|are|on|for|in|vs\.?|versus|and|with|when|levels?|risk|today|this)"
OF_A_SHOW = r"(?:podcasts?|videos?|episodes?|show|channel|on|live|clips?|vlogs?|interviews?|stream|golf|with|latest|about|from|and)"
OF_A_SITE = r"(?:websites?|sites?|app|page|dashboard|login|messages?|messaging|notifications?|profile|feed|account|charts?|scores?|and|in|on|for|homepage|home|again|please)"
OF_A_PLACE = r"(?:from|by|in|this|today|tomorrow|on|right|for|golf|if|and|with)"
KINDS = [  # (the sentences they go in, the names, what may come after the name)
    (re.compile(rf"^{SO}(?:play|put on|watch|listen to|throw on|find|(?:search|look on|check|go to|open) (?:youtube|spotify)(?: for| and (?:search for|look up|find|play))?|look up|search(?: for)?|pull up|show me)(?: me)?(?: (?:the|some|a|that))?(?: (?:latest|newest|last|new|most recent|next))?(?: (?:episode|video) (?:of|from|by))? (?P<x>.+)$", re.I), read(SHOWS), re.compile(OF_A_SHOW, re.I)),
    (re.compile(rf"^{SO}(?:(?:look(?:ing)? (?:up|at)|search(?: up)?(?: for)?|google)(?: (?:what|how)(?= (?:a |an |the )?\S.* (?:is|are|means?|works?)\b))?|what(?:'s|s| is| are| does| do)|define|explain(?: to me)?(?: (?:what|how))?|tell me (?:about|what|how)|teach me(?: about)?|how (?:does|do|is|are)|pull up|show me|remind me what)(?: (?:the|a|an))? (?P<x>.+)$", re.I), read(MONEY), re.compile(OF_MONEY, re.I)),
    (re.compile(rf"^{SO}(?:how far(?: away)?(?: is| am i from| are we from)|how long (?:is the (?:drive|walk|ride) to|(?:does|will|would) it take(?: me| us)? to (?:get|drive|walk|bike|go) to|to(?: get to)?)|(?:walking |driving |bike )?directions to|(?:get|give|show) me (?:the )?directions to|how (?:do|can|would) (?:i|we) get to|where(?:'s| is)|(?:(?:what's|what is|how's|how is|check|show me|pull up) )?(?:the )?(?:weather|forecast)(?: like)? (?:in|at|for|on)|(?:(?:find|get|book|look for|look up|show me)(?: me)? )?(?:tee times|hotels|restaurants|golf courses|flights) (?:at|near|in|to|around|on)|take me to|navigate to|(?:show me |pull up )?a map of) (?P<x>.+)$", re.I), read(PLACES), re.compile(OF_A_PLACE, re.I)),
    (re.compile(rf"^{SO}(?:open(?: up)?|go(?: back)? to|pull up|launch|bring up|take me to|get (?:on|me to)|head to|switch to|log in ?to|sign in ?to|load(?: up)?)(?: (?:the|my))? (?P<x>.+)$", re.I), read(SITES), re.compile(OF_A_SITE, re.I)),
]


@lru_cache(maxsize=2048)
def nearest(words, kind):
    """(the right name, how many of the words it replaces, whether it was written just like one on the list) for the start of what you named, or None."""
    said, best = words.split(), None
    _, names, after = KINDS[kind]
    for size in range(1, min(5, len(said)) + 1):
        if size < len(said) and not after.fullmatch(said[size].strip(" ,.?!")):
            continue
        heard = " ".join(said[:size])
        for start in (heard, heard if kind == 3 else re.sub(r"^(?:for|the|a|an) ", "", heard, flags=re.I)):
            sound, everyday = sounds.sounds(start), ordinary(start)
            for other, way, name in names:
                if plain(start) == way and (best is None or best[0][0] > 0 or size > best[2]):
                    best = (0, -size), name, size
                    continue
                longest = max(len(sound), len(other))
                if everyday or len(sound) < 4 or abs(len(sound) - len(other)) > 2 or kind == 1 and re.search(r"\b(?:it|them|this|that|me|you|him|her|us)[.?!]*$", start, re.I):  # "the black schools in Virginia", "how do people rate it"
                    continue
                away = sounds.distance(sound, other, 0.2 * longest)
                if away <= (0.17 if longest >= 9 else 0.11 if longest >= 7 else 0.02) * longest and (best is None or (away / longest, -size) < best[0]):
                    best = (away / longest, -size), name, size
    return best and (*best[1:], best[0][0] == 0)


A_PODCAST = {"All-In", "The Daily", "Acquired", "New Heights", "SmartLess", "Odd Lots", "Animal Spirits", "Hidden Brain"}  # everyday words, so the search says what they are
WATCH = re.compile(rf"^{SO}(?:play|put on|watch|listen to|throw on)(?: me)? (?P<x>\S.*?)(?: (?:for me|please|on youtube))*[\s.!?]*$", re.I)
WHICH_ONE = re.compile(r"^(?:the |some |a |an |that |me )*(?P<new>(?:(?:latest|newest|last|new|most recent) )?)(?:(?P<one>episode|video|one|podcast|interview) (?:of|from|by|with) )?(?:the )?(?P<x>\S.*?)(?P<kind>(?: (?:podcasts?|show|videos?|episodes?|channel|stream|clips?))?)$", re.I)


def a_show(text):
    """What to look for on YouTube when you want to watch or hear a show: "listen to The Daily" -> "The Daily podcast"."""
    asked = WATCH.match(text)
    wanted = asked and WHICH_ONE.match(asked["x"])
    if not wanted:
        return None
    named = plain(wanted["x"])
    name = next((name for _, way, name in KINDS[0][1] if way in (named, "the" + named) and plain(name) == way), None)
    if not name:
        return None
    kind = f" {wanted['one'].lower()}" if wanted["one"] and wanted["one"].lower() != "one" else wanted["kind"]  # "the Pat McAfee Show"
    kind = kind if kind.strip().lower() != "channel" else ""
    return wanted["new"].lower() + name + (kind or (" podcast" if name in A_PODCAST else ""))


SOUNDS_LIKE_PUT_ON = re.compile(rf"^(?P<so>{SO})(?:(?:but|putt?|pud|foot|pot|pod|hold|could|for|good|book) (?:on|in|an|and|don)|photon|podon|pudden|put'n|futon|footon|button)[\s,]+(?P<x>(?:the )?\S.*)$", re.I)  # "but on planet money"
A_CAST = re.compile(r"(?<=\S )(?:(?:pie|pike|pod|pot|pad|pine) ?casts?|pod ?(?:cats?|cost))\b(?=[\s.?!]*$)", re.I)


def put_right(text, known=lambda words: False):
    """The sentence with the thing you named spelled the way it should be. Unchanged when it isn't close to anything here.

    known: says whether something is a site, a shop, a company or an app already, so "take me to Pinterest" doesn't become Pinehurst."""
    if re.match(rf"{SO}(?:play|put on|listen to|watch|find|look up|search)\b", text, re.I):
        text = A_CAST.sub("podcast", text)
    text = re.sub(r"\b(?:the )?(?:v|vee|b|d|the)[- ]?(?:wh?ap|w\.?a\.?p\.?)(?!\w)", "VWAP", text, flags=re.I)
    start = SOUNDS_LIKE_PUT_ON.match(text)
    if start and not re.match(r"put on\b", text[start.end("so"):], re.I):
        heard = f"{start['so']}Put on {start['x']}"
        if a_show(better_named(heard, known)):
            text = heard
    looked = re.match(rf"^(?P<so>{SO})look(?:ing)? at (?P<x>.+)$", text, re.I)
    if looked and plain(looked["x"]) in {way if article == "" else article + way for _, way, _ in KINDS[1][1] for article in ("", "the")}:
        text = f"{looked['so']}{'Look' if not looked['so'] else 'look'} up {looked['x']}"  # "look at the Sharpe ratio"
    return better_named(text, known)


def better_named(text, known):
    """put_right without the repairs to the words around the name."""
    for kind, (sentence, _, _) in enumerate(KINDS):
        match = sentence.match(text)
        if not match or len(match["x"].split()) > 9:
            continue
        already = known(match["x"].strip(" ,.?!"))
        starts = [match.start("x")]
        before = re.search(r"\b(?:the|a|new|last|some|that|me) $", text[: match.start("x")], re.I)
        if before:
            starts.append(before.start())  # "put on new heights"
        for start in starts:
            words = text[start:].split()
            found = nearest(text[start:].rstrip(" .?!"), kind)
            if not found or already and not found[2]:
                continue
            name, size, _ = found
            if size > 1 and re.fullmatch(r"(?:ones?|videos?)\W*", words[size - 1], re.I) and not re.search(r"\b(?:ones?|videos?)$", name, re.I):
                size -= 1  # "play the Rick Shiels one"
            if name == "The Daily" and not WATCH.match(text) or kind == 3 and re.search(r"\bthe $", text[:start], re.I) and ordinary(" ".join(words[:size])) and plain(name) != plain(" ".join(words[:size])):
                continue  # "show me the daily" is a chart, and "pull up the lows" isn't a store
            ends = re.search(r"(?P<s>'s)?(?P<end>[.,?!]*)$", words[size - 1])
            theirs = "'s" if ends["s"] and size < len(words) else ""  # "Marks Brownlee's latest video"
            ahead = text[:start].rstrip()
            if name.startswith("The "):
                ahead = re.sub(r"(?i) the$", "", ahead)  # "put on the plain bagel"
            return " ".join(filter(None, [ahead, name + theirs + ends["end"], *words[size:]]))
    return text
