"""Checks names.py: the names people look up, found by how they sound."""

import time

import commands
import names

WRONG, DONE = [], 0


def check(what, right, saw=""):
    global DONE
    DONE += 1
    if not right:
        WRONG.append(what)
        print("WRONG ", what, "  saw:", saw)


def finds(heard, meant, first=False):
    """What she heard, and what you said has to be among the ones it could be."""
    found = [phrase for _, phrase, *_ in names.near([heard], heard)]
    check(f"{heard}  ->  {meant}", meant in (found[:1] if first else found), found[:6])


def leaves(heard):
    found = names.near([heard], heard)
    check(f"{heard}: nothing to look for", not found, found[:4])


# one for each way of asking
finds("Look up Howard Mars memos", "Look up Howard Marks memos", True)
finds("Look up Derek Clark.", "Look up Garrett Clark")
finds("Play Zack Bryant", "Play Zach Bryan", True)
finds("Play some Tyler Chillers", "Play some Tyler Childers", True)
finds("Search YouTube for Ray Daligo", "Search YouTube for Ray Dalio", True)
finds("Search Amazon for a Scotty Cannon putter", "Search Amazon for a Scotty Cameron putter")
finds("Who is Steven Schwartzmen", "Who is Stephen Schwarzman", True)
finds("Find hotels in Dattlenburg.", "Find hotels in Gatlinburg")
finds("Directions to Chatta Nuga", "Directions to Chattanooga", True)
finds("Look up flights to Rake Javik", "Look up flights to Reykjavik", True)
finds("Show me pictures of the Amofi Coast", "Show me pictures of the Amalfi Coast", True)
finds("Find a recipe for jumble aya", "Find a recipe for jambalaya", True)
finds("Look up ibu profane dosage", "Look up ibuprofen dosage")
finds("What's the weather in Albukerky", "What's the weather in Albuquerque", True)
finds("Look up Albukerky", "Look up Albuquerque", True)
finds("Look up the Lousy Anna purchase", "Look up the Louisiana Purchase", True)
finds("Search YouTube for the open hymer trailer", "Search YouTube for the Oppenheimer trailer", True)
finds("Play Tennessee whisky", "Play Tennessee Whiskey", True)
finds("When do the Gamecox play", "When do the Gamecocks play", True)
finds("Play Lynard Skinnard", "Play Lynyrd Skynyrd", True)
finds("Look up Sean O'Hayotani", "Look up Shohei Ohtani")
finds("Tell me about Stanley Drunken Miller", "Tell me about Stanley Druckenmiller", True)

# the start of it got garbled too
finds("Look out party rock anthem.", "Look up Party Rock Anthem", True)
finds("Lookup Fleet Fox's News.", "Look up Fleet Foxes News")
finds("Look up for Debussy.", "Look up Claude Debussy")
finds("Look up, Casey must race.", "Look up Kacey Musgraves")
finds("They killed Tony.", "Play Kill Tony", True)
finds("Find meat in the chino.", "Find me Indochino")
finds("Search a tube for Ray Daligo", "Search YouTube for Ray Dalio")
finds("Sarchitube for Ray Daligo", "Search YouTube for Ray Dalio", True)
finds("Lake Hill, Tony", "Play Kill Tony")
finds("Please sublime.", "Play Sublime", True)
finds("Look at sink tear.", "Look up Cinque Terre")
finds("Look absent parts", "Look up St. Barts")
finds("Look up Saint Parts", "Look up St. Barts")
leaves("Please stop")
leaves("They went to the store")
leaves("Lay it on me")
leaves("Look at this")
leaves("Look at the last one")
leaves("Find the bug in this")
leaves("Who's there")

# a word nobody knows, next to it, is the rest of the name
found = [phrase for _, phrase, *_ in names.near(["Look up Patty Withalts.", "Look up patty withalts."], "Look up Patty Withalts.", unsure=True)]
check("not half of it, even without a capital", not any("withalts" in phrase.lower() for phrase in found) and "Look up Barry Ritholtz" in found, found[:5])
finds("Look up ibu profane dosage", "Look up ibuprofen dosage")
finds("Search YouTube for Nick Saben speeches", "Search YouTube for Nick Saban speeches", True)
finds("Look up Patrick Mahome merch", "Look up Patrick Mahomes merch", True)
found = [phrase for _, phrase, *_ in names.near(["Find me, I keep a kinks"], "Find me, I keep a kinks", unsure=True)]
check("nothing like \"a The Kinks\"", not any(" a The " in phrase or " my The " in phrase for phrase in found), found[:6])
found = [phrase for _, phrase, *_ in names.near(["Watch my karna."], "Watch my karna.", unsure=True)]
check("the little word was the start of the name", "Watch Macarena" in found, found[:6])
finds("What is skinny bread?", "What is zucchini bread", True)

# one of her other guesses has it just right
found = names.near(["Search Amazon for Treadnoyne.", "Search Amazon for Tretinoin."], "Search Amazon for Treadnoyne.")
check("it's in the second guess, letter for letter", (found[0][0], found[0][1].lower(), found[0][2]) == (0.0, "search amazon for tretinoin", "tretinoin"), found[:3])
found = names.near(["Who is Jokel Willink?", "Who's Jocko Willink?"], "Who is Jokel Willink?")
check("the same name both ways", [one[2] for one in found[:2]] == ["Jocko Willink"] * 2, found[:3])
found = names.near(["Play My Hero Academia"], "Play My Hero Academia")
check("a name that starts with a little word", not found and names.knows("Play My Hero Academia"), found[:3])
for more in ("Look up charcuterie boards", "Look up axolotls", "Show me pictures of golden retrievers", "Look up acai bowl"):
    check(f"one or more of them, it's a name she knows: {more}", names.knows(more) and not names.near([more], more) and names.put_right(more) == more, (names.knows(more), names.near([more], more)[:3], names.put_right(more)))
check("that doesn't make every name with an s one she knows", not names.knows("Look up Raising Kings") and not names.knows("Look up Howard Mars"))
for said, right in (("Book a table at diablo", "Book a table at diablo"), ("Pull up the grint", "Pull up the grint"), ("Look up dollar cost everything", "Look up dollar cost averaging"), ("Who is Steven Schwarzman", "Who is Stephen Schwarzman"), ("Look up Capital Grill", "Look up Capital Grille")):
    check(f"spelled the way it is only when it sounds just like it: {said}", names.put_right(said) == right, names.put_right(said))
check("one everyday word is what it is", not names.near(["Look up direction"], "Look up direction"), names.near(["Look up direction"], "Look up direction"))
found = [phrase for _, phrase, *_ in names.near(["Play the big shore"], "Play the big shore", unsure=True)]
check("everyday words too, when she wasn't sure of them", "Play the Big Short" in found, found[:6])
found = [phrase for _, phrase, *_ in names.near(["Play the big shore"], "Play the big shore")]
check("and not when she was", "Play the Big Short" not in found, found[:6])

# worth asking the careful ear about
for heard, doubt in {"Look up Cheddar Island": True, "Look up Shutter Island": False, "Look up Kevin Jonas": False, "Open Gmail": False, "Search YouTube for Farrell Williams": False, "Search YouTube for Nate Bargetti": True, "Search YouTube for Nick Cannon": False, "Play Zack Bryant": True, "Next tab": False, "Look up the weather": False}.items():
    check(f"{heard}: {'worth a second listen' if doubt else 'fine as it is'}", names.doubt(heard) == doubt, (names.doubt(heard), names.near([heard], heard)[:3]))

# the kind of name that goes with the sentence
for heard, likelier, than in (("Pull up the painter's score", "Panthers", "Pantera"), ("Look up by bupropian dosage", "bupropion", "Joe Biden"), ("Directions to Savanah", "Savannah", "Hannah Green"), ("Who is Jordan Speeth", "Jordan Spieth", "Air Jordan")):
    check(f"{heard}: {likelier} rather than {than}", names.leaning(heard, likelier, 0) > names.leaning(heard, than, 0), (names.leaning(heard, likelier, 0), names.leaning(heard, than, 0)))
check("words left over count against it", names.leaning("Look up Tumi flea wood", "Tumi", 2) < names.leaning("Look up Tommy Fleetwood", "Tommy Fleetwood", 0))
found = {one[2]: one[3] for one in names.near(["look up tummy fleawood"], "look up tummy fleawood", True)}
check("and that's how it comes out of the search", found["Tommy Fleetwood"] > found.get("Tumi", -9), found)

# when to go with it. These are what the recordings said
for what, numbers, go in (("Adidas, heard as Odd Eye Disk", (-14.0, 8.4, 0.23, -0.74), True), ("Jaguars, heard as dagwars", (-10.1, 6.8, 0.17, -0.45), True), ("Nikon, heard as MyCon", (-5.9, 6.7, 0.1, -0.56), True), ("Lake Mead, heard as like mead", (-14.8, 17.0, 0.05, -0.14), True),
                          ("hummus, heard as Hammus", (-4.9, 8.6, 0.07, -0.18), True), ("AeroPress, heard as Narrow Press", (-12.7, 12.6, 0.11, -0.23), True), ("zucchini bread, heard as skinny bread", (-18.2, 99, 0.06, -0.15), True), ("Trader Joe's isn't Twitter's", (-9.0, 0.6, 0.29, -0.22), False), ("plantar isn't Blender", (-6.2, 5.7, 0.1, -0.01), False), ("Panthers, heard as painter's", (-8.0, 6.9, 0.07, -0.26), True), ("Salman Khan isn't Aslam Khan", (-10.6, 9.7, 0.28, -0.07), False), ("Arnold Sommerfeld isn't Andrew Garfield", (-12.8, 99, 0.34, -0.16), False), ("cancedas isn't Cannes", (4.6, 1.5, 0.29, -0.39), False),
                          ("David Bohm isn't David Bale", (-8.1, 3.0, 0.12, -0.13), False), ("Jack Daniel's isn't Jayden Daniels", (-13.1, 3.2, 0.18, -0.29), False), ("Mike Fisher isn't Mike Farrell", (-15.8, 3.2, 0.21, -0.26), False), ("Samantha Ronson isn't Samantha Morton", (-15.6, 6.6, 0.23, -0.09), False)):
    check(what, names.fits(*numbers) == go, numbers)
for what, numbers, go in (("Vlad Tenev, her second guess", (-11.6, 3.6, 0.0, -0.68), True), ("Gozney, her second guess", (-0.7, 9.0, 0.0, -0.47), True), ("Oak Lawn isn't Oakland", (-6.2, 1.8, 0.15, -0.42), False), ("not when something else fits better", (-6.4, -2.0, 0.0, -0.64), False), ("and not when she was sure of the first", (-11.0, 0.5, 0.0, -0.1), False)):
    check(what, names.fits(*numbers, heard=True) == go, numbers)

# the best guess decides what the sentence is, and the other guesses can have the name
found = [phrase for _, phrase, *_ in names.near(["Look up Gary Clark", "Look up Garrett Clerk"], "Look up Gary Clark")]
check("a name out of the second guess", "Look up Garrett Clark" in found, found[:5])
check("whole sentences, each only once", len(found) == len(set(found)) <= names.MOST, found)
check("each with how far off it sounds", all(0 <= away <= names.FAR + 0.05 for away, *_ in names.near(["Look up Derek Clark"], "Look up Derek Clark")))
half = [name for heard in ("Look up Kevin Jonas", "Search YouTube for Harry Bosch", "Watch Tough Crowd with Colleen Quinn", "Look up Howard Stern News") for _, phrase, name, _ in names.near([heard], heard) if any(word in phrase and word not in f" {name}" for word in (" Jonas", " Bosch", " Quinn", " Stern"))]
check("never half of somebody's name", not half, half)

# sounds just the same: only the spelling
for heard, meant in {"Look up Capital Grill reviews.": "Look up Capital Grille reviews.", "Search YouTube for Jalen Waddell.": "Search YouTube for Jaylen Waddle.", "Look up Schwesser": "Look up Schweser", "Play Lynard Skinnard": "Play Lynyrd Skynyrd", "Look up Nelly Korda": "Look up Nelly Korda",
                     "Look up Cary Bosch": "Look up Cary Bosch", "Text Jalen Waddell": "Text Jalen Waddell", "Look up a grill": "Look up a grill", "Look up Ryan Dunn": "Look up Ryan Dunn"}.items():
    check(f"{heard}  spelled  {meant}", names.put_right(heard) == meant, names.put_right(heard))
check("not when it's a site or an app of yours", names.put_right("Look up Schwesser", lambda name: name == "Schwesser") == "Look up Schwesser")

# nothing to do when it's a name she knows, or no name at all
for right in ("Look up Howard Marks memos", "Play Zach Bryan", "Play some Tyler Childers", "Search YouTube for Ray Dalio", "Directions to Chattanooga", "Look up ibuprofen dosage", "Look up photosynthesis", "Look up golden doodle puppies", "How do you make Worcester shire sauce", "Who is Stephen Schwarzman", "Search Amazon for a Garmin watch"):
    leaves(right)
for other in ("Close this tab", "Scroll down", "Set a timer for ten minutes", "Text Katie I'm running late", "Remind me to call Dan at five", "What do you think of this", "Next song", "Turn it up", "Open Gmail", "Pull up a chart of Nvidia", "Make it the daily", "Take a note", ""):
    leaves(other)
leaves("Look up how to get rid of ants in the kitchen")  # all of it is everyday words
leaves("Search for something to do this weekend")
leaves("Play something else")
leaves("Tell me about my day")

# a name keeps what's around it
finds("Look up Neli Corda's swing", "Look up Nelly Korda's swing", True)
finds("Look up Howard Mars.", "Look up Howard Marks", True)
finds("Play the podcast Invest Like the Beast", "Play the podcast Invest Like the Best", True)
check("no the twice", not any("the the" in phrase.lower() for _, phrase, *_ in names.near(["Look up the lousy Anna purchase"], "Look up the lousy Anna purchase")))

# names of your own come first
check("quick enough to do while you wait", names.near(["Look up Derek Clark"], "Look up Derek Clark") is not None)
start = time.time()
for heard in ("Look up Terrence Clerk", "Play Bradley Coop", "Directions to Saint Augustin", "Search Amazon for a Yedi cooler"):
    names.near([heard, heard + "s", heard.replace("e", "a")], heard)
check("a quarter of a second at most for each", (time.time() - start) / 4 < 0.25, (time.time() - start) / 4)

print(f"{DONE} checks on names by ear, {len(WRONG)} wrong")
