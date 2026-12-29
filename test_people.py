"""Checks that well-known names come out right when they were heard a little wrong, and that nobody else's are touched. Run: python3 test_people.py"""

import sys
import time

import commands
import people
import sounds
import vocab

checked = wrong = 0
KNOWN_ALREADY = {people.plain(name) for name in people.KNOWN}


def check(what, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print("WRONG ", what, "  saw:", saw)


for heard, meant in {
    "Play Last Night by Morgan Wolin on Spotify": "Play Last Night by Morgan Wallen on Spotify",
    "Play Mordenwallen on Spotify.": "Play Morgan Wallen on Spotify.",
    "Play Morton Wallen on Spotify.": "Play Morgan Wallen on Spotify.",
    "Play Morgan Walling": "Play Morgan Wallen",
    "Search YouTube for Roy McIlroy.": "Search YouTube for Rory McIlroy.",
    "Search YouTube for Rory McElroy.": "Search YouTube for Rory McIlroy.",
    "Play Zac Bryan.": "Play Zach Bryan.",
    "Play Zack Brian": "Play Zach Bryan",
    "Put on Chris Stapelton": "Put on Chris Stapleton",
    "Pull up pictures of Scotty Sheffler": "Pull up pictures of Scottie Scheffler",
    "Who is Jerome Powel?": "Who is Jerome Powell?",
    "Search for Warren Buffet's letters": "Search for Warren Buffett's letters",
    "Play Tyler Childress": "Play Tyler Childers",
    "Play some Shaboozy": "Play some Shaboozey",
    "Search YouTube for Bryson Dechambeau": "Search YouTube for Bryson DeChambeau",
    "Play Laney Wilson on Spotify": "Play Lainey Wilson on Spotify",
    "News about Cathy Wood": "News about Cathie Wood",
    "Play Post Malone and Luke Comes": "Play Post Malone and Luke Combs",
    "Look up Jensen Wong": "Look up Jensen Huang",
    # right after "play", what's left is a name, so it doesn't have to be spelled like one
    "Put on some loop combs.": "Put on some Luke Combs.", "Put on some blue combs.": "Put on some Luke Combs.", "put on some lukombs.": "put on some Luke Combs.", "Play luke holmes on Spotify": "Play Luke Combs on Spotify", "Play zack ryan": "Play Zach Bryan", "Play Something in the Orange by zack ryan": "Play Something in the Orange by Zach Bryan",
    "Play morgan while in on Spotify.": "Play Morgan Wallen on Spotify.", "Play some post alone": "Play some Post Malone", "Listen to travis cot": "Listen to Travis Scott", "Play cold play": "Play Coldplay", "Play the weekend": "Play The Weeknd",
}.items():
    got = people.put_right(heard)
    check(heard, got == meant, got)
for some in ("smooth jazz", "country music", "nineties country", "workout music", "focus music", "lo-fi beats", "classic rock", "Christmas music", "piano music", "hip hop", "old school rap", "beach music", "some blues", "worship music", "my gym playlist", "something chill", "rock and roll", "the news", "that again", "the first one", "white noise", "rain sounds", "sleep sounds",
             "video games", "party music", "sad songs", "happy birthday", "the national anthem", "eighties hits", "the next one", "a podcast", "brown noise", "folk music", "house music", "acoustic covers", "summer hits", "Taylor's version", "bluegrass", "the last song", "a different song", "golf swing music", "Clemson fight song"):
    for start in ("Play", "Put on some", "Play some"):
        got = people.put_right(f"{start} {some}")
        check(f"not a name: {start} {some}", got == f"{start} {some}", got)

for said in (
    "Play Last Night by Morgan Wallen on Spotify", "Play Last Night", "Play my liked songs", "Play Zac Brown Band", "Play Zac Brown", "Play Luke Bryan", "Play Luke Combs", "Play some jazz", "Play the news", "Play the next video", "Open Notes", "Search YouTube for golf swing", "Look up mortgage rates",
    "Pull up a chart of Palantir", "Search for Jordan shoes", "Search Amazon for a desk lamp", "Find a pharmacy near Hilton Head", "Show me hotels in Savannah", "Search for apartments in Boulder", "Go to CNBC", "Pull up MNQ", "Search YouTube for buffer ETFs", "Look up the Sharpe ratio",
    "Text Jordan David I'm on my way", "Email Sam Byrnes about Friday", "Call Tyler Chandler", "Remind me to call Chris Staples", "Type Morgan Wolin", "Send a message to Zach Brian", "Text Zac Bryan", "Put Mike Johnston in the subject",
    "Go to Reddit and find out what people think of this", "What does Reddit say about this?", "When is The Odyssey playing at AMC", "Play Morgan Evans", "Search for Tim Cooke Plumbing", "Search YouTube for how to tie a tie", "What's the weather in Denver", "Pull up a chair", "Show me some red shoes", "Play a song", "Look up the capital of France",
):
    got = people.put_right(said)
    check(f"left alone: {said}", got == said, got)
for said in ("Pull up a chart of Halliburton", "Show me a chart of Hims and Hers", "Pull up Halliburton", "Search for Hims and Hers", "Show me the stock price of Dolly Partin", "Go to Harry's", "Pull up Tom's Guide", "Open Dave", "Go to Billy Reid", "Search for Johnny Was", "Go to Jack Henry"):
    got = commands.fix_words(said)
    check(f"companies and shops keep their names: {said}", got == said, got)
changed = []
for name in [*commands.SYMBOLS, *commands.SITES]:
    said = f"Go to {name.title()}"
    if " " in name and commands.people.put_right(said, commands.already_a_name) != said and name not in people.SPELLED:
        changed.append((said, people.put_right(said, commands.already_a_name)))
check("none of the companies and sites she knows turns into a person", not changed, changed[:8])
check("it's part of putting words right", commands.fix_words("Play Morgan Wolin on Spotify.") == "Play Morgan Wallen on Spotify.", commands.fix_words("Play Morgan Wolin on Spotify."))
start = time.time()
for i in range(50):
    people.put_right(f"Search YouTube for the best way to hit a driver number {i}")
check("it takes no time", (time.time() - start) / 50 < 0.006, (time.time() - start) / 50)
check("no name twice", len(set(name.lower() for name in people.KNOWN)) == len(people.KNOWN), [name for name in people.KNOWN if people.KNOWN.count(name) > 1][:9])

# people you know, in the questions you'd ask about them. Names that only sound a bit like someone famous stay as they are
for text in ("Did Katie text me back", "Did Cody call", "Did Lucy text me back", "Did Tracy and I finish that", "Did Martin call", "Did Gary and I finish that", "Did Sam and I finish that", "Did Patrick and I finish that", "Is Odessa coming tonight", "Look up Odessa's birthday", "Does Lisa know",
             "Look up Carrie Brown", "Who is Dana Brown", "Is Bryan Brown coming", "Search for Casey Brown's website", "Play Carrie Brown", "Is Gene Wilson home", "Who is Jake Johnson", "Look up Stephen Smith", "Search for Taylor Smith", "Look up Megan Allen", "Is Kelly Green there", "Who is Chris Brown", "Look up Brad Pitts"):
    check(f"{text}  (someone else)", people.put_right(text) in (text, text.replace("Pitts", "Pitt")), people.put_right(text))
names = vocab.FIRST_NAMES
for frame in ("Did {} text me back", "Is {} coming tonight", "When does {} land", "Did {} and I finish that", "What did {} send me", "Look up {}'s birthday", "Is {} Brown coming", "Look up {} Smith", "Who is {} Johnson", "Search for {} Davis", "Is {} Miller there", "Google {} Harris", "Who is {} Green"):
    changed = [f"{text} -> {people.put_right(text)}" for text in (frame.format(name.capitalize()) for name in sorted(names)) if people.put_right(text) != text and people.plain(people.put_right(text)) not in KNOWN_ALREADY]
    check(f"{frame}, with {len(names)} first names", len(changed) <= 6 and all(sounds.sounds(one.split(" -> ")[0]) == sounds.sounds(one.split(" -> ")[1]) for one in changed), changed[:8])

print(f"{checked} name checks, {wrong} wrong")
sys.exit(1 if wrong else 0)
