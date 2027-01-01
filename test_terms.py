"""Checks terms.py: money terms, shows, places and sites that get misheard, and all the sentences it has to leave alone. Run: python3 test_terms.py"""

import sys

import commands
import controls
import terms

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
controls.FRONT.update(app="com.apple.Safari", page="https://www.cnbc.com/", title="")
checked = wrong = 0


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


# what was heard, and what was said
for heard, said in {
    "Look up covered coals.": "Look up covered calls.", "Look up for Banachi retracement.": "Look up Fibonacci retracement.", "Look up the Bonacci retracement": "Look up the Fibonacci retracement", "Look up the sharp ratio.": "Look up the Sharpe ratio.", "What's the sharp ratio": "What's the Sharpe ratio",
    "Look up contangled.": "Look up contango.", "Look up back gradation.": "Look up backwardation.", "What's back gradation?": "What's backwardation?", "Look up dollar cost everything.": "Look up dollar cost averaging.", "Look up Roth array limits.": "Look up Roth IRA limits.",
    "Look up for judiciary duty.": "Look up fiduciary duty.", "Look up Tax Laws Harvesting.": "Look up tax loss harvesting.", "Look up the picol ratio.": "Look up the put call ratio.", "Look up black skulls.": "Look up Black-Scholes.", "Explain the black schools model": "Explain the Black-Scholes model",
    "Explain how gummy exposure works.": "Explain how gamma exposure works.", "What is implied volatility": "What is implied volatility", "Shannon, can you look up covered coals": "Shannon, can you look up covered calls", "Teach me about can tango": "Teach me about contango",
    "Play the latest Bob the sports video": "Play the latest Bob Does Sports video", "Play the latest EMGOL video": "Play the latest GM Golf video", "Search YouTube for do perfect.": "Search YouTube for Dude Perfect.", "Search YouTube for Marks Brownlee.": "Search YouTube for Marques Brownlee.",
    "Play Marks Brownlee's latest video": "Play Marques Brownlee's latest video", "Put on planet money.": "Put on Planet Money.", "Put on new heights.": "Put on New Heights.", "Put on squawk box.": "Put on Squawk Box.", "Put on the Sean Ryan Show.": "Put on the Shawn Ryan Show.", "Put on Theo Vaughn.": "Put on Theo Von.",
    "Go to YouTube and search for rick shields": "Go to YouTube and search for Rick Shiels", "Play the latest good good video": "Play the latest Good Good video", "Put on smart list": "Put on SmartLess",
    "How far is Piner's?": "How far is Pinehurst?", "How far is Betteach Black?": "How far is Bethpage Black?", "How far is Story Pines?": "How far is Torrey Pines?", "What's the weather in Hilton Hat?": "What's the weather in Hilton Head?",
    "Put on the Lex Fridman Piecast": "Put on the Lex Fridman podcast", "Put on the animal spirits pie cast.": "Put on the Animal Spirits podcast.", "but on planet money.": "Put on Planet Money.", "Photon Smartless": "Put on SmartLess", "Podon smart less.": "Put on SmartLess.", "For Don Smartless": "Put on SmartLess",
    "Hold on, Theo Vaughn.": "Put on Theo Von.", "Put in the Joe Rogan podcast": "Put on the Joe Rogan podcast", "Look up the WAP.": "Look up VWAP.", "Look up the whap.": "Look up VWAP.", "What is the V WAP": "What is VWAP", "Look at the Sharpe ratio.": "Look up the Sharpe ratio.", "Look at covered calls": "Look up covered calls",
    "Shannon, foot on the Pat McAfee show": "Shannon, Put on the Pat McAfee show",
    "Open chat, Jesus.": "Open ChatGPT.", "Open chat if you": "Open ChatGPT", "Go to Airbn.": "Go to Airbnb.", "Go to Erban": "Go to Airbnb", "pull up lows": "pull up Lowe's", "Pull up Duori.": "Pull up Vuori.", "Pull up the worry.": "Pull up Vuori.", "Pull up Hercel.": "Pull up Vercel.", "Open B, B, C.": "Open BBC.", "Open BB, C.": "Open BBC.", "Go to C N N": "Go to CNN",
    "Open bloomed.": "Open Bloomberg.", "Take me to see bow.": "Take me to CBOE.", "Take me to Trotivay.": "Take me to Tradovate.", "Open a cool weather.": "Open AccuWeather.", "Go to Vendango!": "Go to Fandango!", "Pull up in dB.": "Pull up IMDb.", "pull up nerd bullet": "pull up NerdWallet", "Open Eye Movie": "Open iMovie", "Open readalter.com": "Open Realtor.com", "Pull up your tour.": "Pull up PGA Tour.",
    "Open ASBN.": "Open ESPN.", "Open your reads.": "Open Uber Eats.", "Open fin this.": "Open Finviz.", "Open coffin.": "Open Koyfin.", "Open the PU tour website.": "Open the PGA Tour website.", "Open top step and log in": "Open Topstep and log in", "Open linked in messages": "Open LinkedIn messages",
}.items():
    check(heard, terms.put_right(heard, commands.already_a_name) == said, terms.put_right(heard, commands.already_a_name))
    check(f"{heard}  (the same thing gets done)", commands.parse(commands.fix_words(heard)) == commands.parse(said), (commands.fix_words(heard), commands.parse(commands.fix_words(heard))))
# everything else stays the way it was
for text in ("How do people rate it?", "What do people rate it?", "How does the market treat them?", "Tell me about the black schools in Virginia", "Look up black shoes", "Look up black holes", "Look up open houses near me", "Look up short interests in the market today", "What's the short answer", "What is the judiciary", "What does the judiciary do", "Look up golf tips", "What's the plan for today", "Look up the daily news",
             "Look up new hats", "Search for running shoes", "Show me my downloads", "Play the first video", "Put on my playlist", "Put on the news", "Watch the game", "Open the bar chart", "Go to the market", "Open Notes", "Open my downloads", "Go to the first tab", "How far is the moon", "How far is it", "How long is the walk",
             "What's the weather", "Take me to the top", "Go to the store", "Open the door", "What is a covered porch", "Look up tax laws in Texas", "What are the rules for the draft", "Explain the difference between these two", "I put on new heights yesterday", "We talked about planet money and the budget", "The sharp ratio of the knife", "Open settings", "Play something else",
             "Hold on a second", "Hold on, let me think", "But on the other hand it works", "Photon energy", "For Don it was fine", "Put in the work", "Put in a bid", "Look at the chart", "Look at the open interest on this chart", "Look up WAP", "OpenAI", "Hold on the line", "But on Friday I'm free", "He put in a good podcast episode",
             "Search for a pea coat", "Good threads", "Boot camp near me", "Voter registration", "Opened yesterday", "Opening day", "Open the chat", "Open chat", "Go to the best one", "Open the weather", "Go to see the doctor", "Pull up the lows", "Open A and B", "Open the movie", "Go to C", "Pull up BB and C", "Look up pine cost", "Search for pie cats", "Define ratio", "Look up trainers near me", "Show me the daily and the five minute", "Pull up the daily", "Search for the daily special", "Take me to Pinterest", "Open Pinterest", "Take me to Target", "Open Medium", "Open Google Maps", "Take me to Best Buy", "How far is Publix", "What is an order", "Find my notes", "Play the song", "Go to sleep", "Open a new tab", "Open the first one", "Show me the shorts", "Look up a recipe for iron rich food"):
    check(f"{text}  (left alone)", terms.put_right(text, commands.already_a_name) == text, terms.put_right(text, commands.already_a_name))
# one that's already right stays right, and the lists have no slips in them
for text in ("Play the Rick Shiels one", "Watch the Rick Shiels one", "Play the Good Good one", "Play the Rick Shiels ones", "Put on the Rick Shiels video"):  # one of the ones you can see
    check(f"{text}: it stays as it is", terms.put_right(text) == text, terms.put_right(text))
for listed, frame in ((terms.MONEY, "Look up {}"), (terms.SHOWS, "Put on {}"), (terms.PLACES, "How far is {}"), (terms.SITES, "Open {}")):
    names = [entry.partition(":")[0] for entry in terms.re.split(r"[|\n]", listed)]
    check(f"{frame}: no name twice", len(names) == len(set(map(terms.plain, names))), [name for name in names if sum(terms.plain(name) == terms.plain(other) for other in names) > 1])
    off = [f"{name} -> {terms.put_right(frame.format(name))}" for name in names if terms.put_right(frame.format(name)) != frame.format(name)]
    check(f"{frame}: every name is left the way it is", not off, off[:6])

# "play" and "put on" with a show's name is about watching it, wherever its own site is
for said, query in {
    "Put on Good Good": "Good+Good", "Play Good Good": "Good+Good", "Watch Good Good": "Good+Good", "Play Barstool Sports": "Barstool+Sports", "Play All-In": "All-In+podcast", "Play all in": "All-In+podcast", "Play the All-In podcast": "All-In+podcast", "Put on Diary of a CEO": "Diary+of+a+CEO",
    "Put on This American Life": "This+American+Life", "Listen to The Daily": "The+Daily+podcast", "Listen to the daily podcast": "The+Daily+podcast", "Listen to Acquired": "Acquired+podcast", "Watch Fireship": "Fireship", "Put on Khan Academy": "Khan+Academy", "Listen to planet money": "Planet+Money",
    "Shannon, put on SmartLess please": "SmartLess+podcast", "Can you play some Good Good": "Good+Good", "Put on odd lots": "Odd+Lots+podcast", "Throw on No Laying Up": "No+Laying+Up", "Put on the latest Bob Does Sports": "latest+Bob+Does+Sports",
}.items():
    got = commands.parse(commands.fix_words(said))
    check(f"{said}  (on YouTube)", got == ("url", f"https://www.youtube.com/results?search_query={query}"), got)
got = commands.parse(commands.fix_words("Play the new Good Good video"))
check("the new one from a channel", got == ("video", ("newest", "Good Good")), got)
for said, where in {"OpenASBN": "espn.com", "Opendell": "dell.com", "Boot after pay": "afterpay.com", "voter threads": "threads.", "Goed after pay.": "afterpay.com", "Goo to Reddit": "reddit.com", "Open NB, see news.": "nbcnews.com", "Take me to Superbase.": "supabase.com", "Go to Jiffy!": "giphy.com", "Go to TradeZa": "tradezella.com", "Take me to Am. See movies.": "amctheatres.com", "Open best by": "bestbuy.com", "Open Barstool Sports": "barstoolsports.com", "Go to Khan Academy": "khanacademy.org", "Open Klarna": "klarna.com", "Go to Progressive": "progressive.com", "Open the Progressive website": "progressive.com", "Pull up the Motley Fool website": "fool.com", "Put on ESPN": "espn.com"}.items():
    check(f"{said}  (its own site)", where in str(commands.parse(commands.fix_words(said))), commands.parse(commands.fix_words(said)))
for heard, said in {"Search YouTube before dude perfect": "Search YouTube for Dude Perfect", "Search you too for putting drills": "Search YouTube for putting drills", "Search Google four golf gloves": "Search Google for golf gloves", "Search YouTube for me Kevin": "Search YouTube for Meet Kevin", "Search YouTube for Fyship.": "Search YouTube for Fireship", "Play the latest DM golf video.": "Play the latest GM Golf video",
                    "Search Amazon fur golf shoes": "Search Amazon for golf shoes"}.items():
    check(f"{heard}  (the same as {said})", commands.parse(commands.fix_words(heard)) == commands.parse(said), commands.parse(commands.fix_words(heard)))
controls.FRONT.update(app="com.apple.Safari", page="https://www.tradingview.com/chart/?symbol=CME_MINI:MNQ1!", title="MNQ1! 22,000")
got = commands.parse(commands.fix_words("Put on the daily"))
check("Put on the daily, on a chart, is the daily chart", "youtube" not in str(got), got)

# a site that was misheard: which ones sound like it, for the recording to choose from
controls.FRONT.update(app="com.apple.Safari", page="https://www.cnbc.com/", title="")
for guesses, choice, name in ((["Open fossel", "Open vossil"], "Open fossel", "fossil"), (["Pull up nerd bullet", "Pull up nerd wallop"], "Pull up nerd wallop", "nerdwallet"), (["Take me to grammily"], "Take me to grammily", "grammarly"), (["Go to over leaf", "Go to overleave"], "Go to overleave", "overleaf"), (["Open pexel's", "Open pecks els"], "Open pecks els", "pexels")):
    near = commands.near_sites(guesses, choice)
    check(f"{guesses}: {name} is one of them", name in [terms.plain(phrase.split(" ", 1)[1].replace("me to ", "").replace("up ", "").replace("to ", "")) for _, phrase, _ in near], near[:5])
    check(f"{guesses}: said the way it was asked", all(phrase.split()[0] == choice.split()[0] for _, phrase, _ in near), near[:3])
for choice in ("Open YouTube", "Open my downloads", "Go to the first tab", "Scroll down", "Pull up a chart of Nvidia", "Open the first one", "What's the weather", "Open Safari", "Open CarMax.", "Open iMovie", "Go to Home Depot", "Open Klarna", "Pull up Dick's Sporting Goods"):
    check(f"{choice}: nothing to choose", commands.near_sites([choice], choice) == [], commands.near_sites([choice], choice)[:3])
controls.FRONT.update(app="com.anthropic.claudefordesktop", page="", title="")
check("not with Claude in front", commands.near_sites(["Open fossel"], "Open fossel") == [])
for margin, lead, away, wanted in ((-6.1, 5.3, 0.31, True), (-1.5, 6.3, 0.08, True), (-14, 5.9, 0.0, True), (-12.9, 3.8, 0.30, False), (2.5, 3.6, 0.32, False), (-0.5, 2.1, 0.09, False), (-21, 9, 0.0, False), (0, 20, 0.45, False)):
    check(f"fits a site: {margin}, {lead}, {away}", bool(commands.fits_a_site(margin, lead, away)) == wanted)

print(f"{checked} checks on terms and names, {wrong} wrong")
sys.exit(1 if wrong else 0)
