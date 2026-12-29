"""Names lots of people say: artists, golfers, players, YouTubers, investors, shows. When one was heard a little wrong, this puts it right.

"Play Morgan Wolin" -> "Play Morgan Wallen". Only where you'd look something up or play it. In a text or an email, a name that's close to a famous one is
probably just a friend's.
"""

import re
import unicodedata
from functools import lru_cache

import sounds
import vocab

KNOWN = [name.strip() for name in """
Morgan Wallen, Zach Bryan, Luke Combs, Chris Stapleton, Tyler Childers, Cody Johnson, Riley Green, Jelly Roll, Bailey Zimmerman, Ella Langley, Megan Moroney, Lainey Wilson, Kacey Musgraves, Eric Church, Luke Bryan, Jason Aldean, Thomas Rhett, Kane Brown,
Dierks Bentley, Blake Shelton, Kenny Chesney, Tim McGraw, Garth Brooks, George Strait, Alan Jackson, Brooks and Dunn, Toby Keith, Johnny Cash, Willie Nelson, Waylon Jennings, Merle Haggard, Hank Williams, Dolly Parton, Reba McEntire, Shania Twain,
Carrie Underwood, Miranda Lambert, Turnpike Troubadours, Whiskey Myers, Flatland Cavalry, Parker McCollum, Koe Wetzel, Treaty Oak Revival, Charles Wesley Godwin, Colter Wall, Sturgill Simpson, Jason Isbell, Darius Rucker, Hootie and the Blowfish,
Zac Brown Band, Zac Brown, Old Dominion, Florida Georgia Line, Sam Hunt, Dan and Shay, Shaboozey, Post Malone, Warren Zeiders, Gavin Adcock, Tucker Wetmore, Nate Smith, Jordan Davis, Cole Swindell, Chase Rice, Brantley Gilbert, Travis Tritt, Randy Travis,
Zach Top, Wyatt Flores, Sam Barber, Dylan Gossett, Charley Crockett, The Red Clay Strays, Cody Jinks, Jamey Johnson, Brad Paisley, Josh Turner, Trace Adkins, Joe Diffie, Clint Black, Gary Allan, Conway Twitty, George Jones, Kid Cudi, Childish Gambino, Neil Diamond,
Vince Gill, Keith Urban, Rascal Flatts, Little Big Town, Lynyrd Skynyrd, The Allman Brothers, Billy Strings, Kendrick Lamar, Travis Scott, Metro Boomin, Lil Baby, Lil Wayne, Lil Uzi Vert, Lil Durk, Lil Yachty, Playboi Carti, Young Thug, 21 Savage, J. Cole,
Kanye West, Jay-Z, Eminem, 50 Cent, Snoop Dogg, Dr. Dre, Tupac Shakur, The Notorious B.I.G., ASAP Rocky, Tyler the Creator, Mac Miller, Juice WRLD, XXXTentacion, NBA YoungBoy, Rod Wave, DaBaby, Cardi B, Nicki Minaj, Megan Thee Stallion, Doja Cat,
The Weeknd, Frank Ocean, Bryson Tiller, Brent Faiyaz, Chris Brown, Rihanna, Beyoncé, Bruno Mars, Justin Bieber, Taylor Swift, Sabrina Carpenter, Olivia Rodrigo, Billie Eilish, Ariana Grande, Dua Lipa, Lady Gaga, Katy Perry, Ed Sheeran, Harry Styles,
Sam Smith, Shawn Mendes, Charlie Puth, Selena Gomez, Miley Cyrus, Noah Kahan, Teddy Swims, Benson Boone, Chappell Roan, Charli XCX, Tate McRae, Gracie Abrams, Lana Del Rey, Phoebe Bridgers, Steve Lacy, Daniel Caesar, Bad Bunny, Peso Pluma, J Balvin,
Karol G, Shakira, The Beatles, The Rolling Stones, Led Zeppelin, Pink Floyd, Guns N' Roses, Metallica, Nirvana, Pearl Jam, Red Hot Chili Peppers, Foo Fighters, Green Day, Blink-182, Fleetwood Mac, Tom Petty, Bruce Springsteen, Billy Joel, Elton John,
David Bowie, Michael Jackson, Stevie Wonder, Marvin Gaye, Frank Sinatra, Dean Martin, Elvis Presley, Bob Dylan, Bob Marley, Jimi Hendrix, Creedence Clearwater Revival, Grateful Dead, Dave Matthews Band, Widespread Panic, Jimmy Buffett, Jack Johnson, Jake Johnson,
John Mayer, John Denver, Simon and Garfunkel, James Taylor, Van Morrison, Eric Clapton, Def Leppard, Bon Jovi, Van Halen, Aerosmith, ZZ Top, Coldplay, Radiohead, The Killers, Arctic Monkeys, Cage the Elephant, The Black Keys, Kings of Leon,
Mumford and Sons, The Lumineers, Imagine Dragons, OneRepublic, Maroon 5, Linkin Park, Nickelback, 3 Doors Down, Shinedown, Breaking Benjamin, Papa Roach, Sleep Token, Tame Impala, Glass Animals, Gorillaz, Daft Punk, Avicii, Calvin Harris, John Summit,
Dom Dolla, Skrillex, David Guetta, Marshmello, The Chainsmokers, Odesza, Illenium, Hans Zimmer, Ludwig van Beethoven, Miles Davis, John Coltrane, Louis Armstrong, Ella Fitzgerald, Nat King Cole, Norah Jones,
Rory McIlroy, Scottie Scheffler, Tiger Woods, Phil Mickelson, Jordan Spieth, Justin Thomas, Rickie Fowler, Bryson DeChambeau, Brooks Koepka, Dustin Johnson, Jon Rahm, Xander Schauffele, Collin Morikawa, Viktor Hovland, Ludvig Aberg, Tommy Fleetwood,
Shane Lowry, Justin Rose, Hideki Matsuyama, Max Homa, Tony Finau, Patrick Cantlay, Sam Burns, Cameron Young, Cameron Smith, Wyndham Clark, Sahith Theegala, Tom Kim, Min Woo Lee, Adam Scott, Jason Day, Keegan Bradley, Russell Henley, J.J. Spaun,
Ben Griffin, Akshay Bhatia, Robert MacIntyre, Sepp Straka, Matt Fitzpatrick, Nelly Korda, Lydia Ko, Jack Nicklaus, Arnold Palmer, Gary Player, Ben Hogan, Bobby Jones, Fred Couples, John Daly, Bubba Watson, Sergio Garcia, Lexi Thompson, Patrick Reed,
Joaquin Niemann, Tyrrell Hatton, Good Good Golf, Rick Shiels, Grant Horvat, Bob Does Sports, Garrett Clark, Micah Morris, Bryan Bros, Peter Finch, Danny Maude, Paige Spiranac,
Mark Rober, Marques Brownlee, Linus Tech Tips, PewDiePie, Dude Perfect, Logan Paul, Jake Paul, IShowSpeed, Kai Cenat, Ryan Trahan, Casey Neistat, Nelk Boys, Johnny Harris, Veritasium, Kurzgesagt, SmarterEveryDay, Tom Scott, Wendover Productions,
Donut Media, Doug DeMuro, WhistlinDiesel, Binging with Babish, Gordon Ramsay, Joshua Weissman, Nick DiGiovanni, Joe Rogan, Lex Fridman, Andrew Huberman, Theo Von, Shane Gillis, Tucker Carlson, Ben Shapiro, Jordan Peterson, Chris Williamson, Shawn Ryan,
Andrew Schulz, Bill Burr, Dave Chappelle, Kevin Hart, John Mulaney, Nate Bargatze, Matt Rife, Bert Kreischer, Tom Segura, Call Her Daddy, Pat McAfee, Stephen A. Smith, Bill Simmons, Dave Portnoy,
Warren Buffett, Charlie Munger, Ray Dalio, Ken Griffin, Steve Cohen, Bill Ackman, Michael Burry, Cathie Wood, Jim Cramer, Jim Simons, Stanley Druckenmiller, George Soros, Paul Tudor Jones, Peter Lynch, Benjamin Graham, Howard Marks, Jamie Dimon,
Larry Fink, David Solomon, Jerome Powell, Kevin Warsh, Kevin Hassett, Scott Bessent, Janet Yellen, Ben Bernanke, Alan Greenspan, Christine Lagarde, Tom Lee, Dan Ives, Ed Yardeni, Jeremy Siegel, Nassim Taleb, Graham Stephan, Andrei Jikh, Patrick Boyle,
Ben Felix, Humphrey Yang, Dave Ramsey, Ramit Sethi, Robert Kiyosaki, Chamath Palihapitiya, Jason Calacanis, David Sacks, Elon Musk, Jeff Bezos, Mark Zuckerberg, Bill Gates, Tim Cook, Satya Nadella, Sundar Pichai, Jensen Huang, Lisa Su, Sam Altman,
Dario Amodei, Andy Jassy, Alex Karp, Peter Thiel, Palmer Luckey, Vlad Tenev, Michael Saylor, Brian Armstrong, Steve Eisman, Andrew Ross Sorkin, Becky Quick, Joe Kernen, Scott Wapner, Josh Brown, Dan Nathan, Guy Adami, Rick Santelli,
Steve Liesman, David Faber, Carl Quintanilla, Tom Sosnoff, Rayner Teo, Mohamed El-Erian,
Donald Trump, JD Vance, Joe Biden, Kamala Harris, Barack Obama, George Bush, Bill Clinton, Hillary Clinton, Bernie Sanders, Elizabeth Warren, Ron DeSantis, Gavin Newsom, Marco Rubio, Pete Buttigieg, Nancy Pelosi, Chuck Schumer, Mitch McConnell,
Mike Johnson, Lindsey Graham, Tim Scott, Nikki Haley, Nancy Mace, Henry McMaster, Zohran Mamdani, Alexandria Ocasio-Cortez, Pete Hegseth, Vladimir Putin, Volodymyr Zelenskyy, Xi Jinping, Benjamin Netanyahu, Emmanuel Macron, Keir Starmer,
Justin Trudeau, Mark Carney, Pope Francis, Pope Leo, King Charles,
LeBron James, Stephen Curry, Kevin Durant, Giannis Antetokounmpo, Luka Doncic, Nikola Jokic, Jayson Tatum, Anthony Edwards, Ja Morant, LaMelo Ball, Victor Wembanyama, Shai Gilgeous-Alexander, Cooper Flagg, Michael Jordan, Kobe Bryant,
Shaquille O'Neal, Magic Johnson, Larry Bird, Patrick Mahomes, Travis Kelce, Josh Allen, Joe Burrow, Lamar Jackson, Jalen Hurts, Justin Jefferson, Ja'Marr Chase, Christian McCaffrey, Saquon Barkley, Tom Brady, Peyton Manning, Eli Manning,
Aaron Rodgers, Bryce Young, Tetairoa McMillan, Cam Newton, Luke Kuechly, Trevor Lawrence, Deshaun Watson, Dabo Swinney, Shane Beamer, LaNorris Sellers, Cade Klubnik, Arch Manning, Nick Saban, Kirby Smart, Deion Sanders, Travis Hunter,
Shohei Ohtani, Aaron Judge, Mike Trout, Ronald Acuna, Bryce Harper, Derek Jeter, Babe Ruth, Juan Soto, Paul Skenes, Lionel Messi, Cristiano Ronaldo, Kylian Mbappe, Erling Haaland, Jude Bellingham, Lamine Yamal, Christian Pulisic,
Novak Djokovic, Carlos Alcaraz, Jannik Sinner, Coco Gauff, Serena Williams, Roger Federer, Rafael Nadal, Max Verstappen, Lewis Hamilton, Charles Leclerc, Lando Norris, Dale Earnhardt, Kyle Larson, Chase Elliott, Conor McGregor, Jon Jones,
Khabib Nurmagomedov, Alex Pereira, Mike Tyson, Floyd Mayweather, Muhammad Ali, Usain Bolt, Simone Biles, Michael Phelps, Caitlin Clark, Angel Reese,
Tom Cruise, Brad Pitt, Leonardo DiCaprio, Ryan Reynolds, Ryan Gosling, Margot Robbie, Timothee Chalamet, Zendaya, Sydney Sweeney, Glen Powell, Pedro Pascal, Cillian Murphy, Matthew McConaughey, Denzel Washington, Adam Sandler, Will Ferrell,
Dwayne Johnson, Kevin Costner, Harrison Ford, Morgan Freeman, Samuel L. Jackson, Robert De Niro, Al Pacino, Christopher Nolan, Quentin Tarantino, Martin Scorsese, Steven Spielberg,
Breaking Bad, Better Call Saul, The Sopranos, Stranger Things, Game of Thrones, House of the Dragon, The White Lotus, Parks and Recreation, Seinfeld, South Park, Family Guy, The Simpsons, Rick and Morty, Peaky Blinders, Shark Tank, Love Island,
Outer Banks, Bridgerton, Squid Game, Tulsa King, The Last of Us, Ted Lasso, Happy Gilmore, The Big Short, The Wolf of Wall Street, Margin Call, Moneyball, Interstellar, Oppenheimer, Top Gun Maverick, Caddyshack, Good Will Hunting, The Dark Knight,
Goodfellas, The Godfather, Forrest Gump
""".replace("\n", " ").split(",") if name.strip()]
BEFORE = r"^\W*(?:(?:hey|ok|okay|now|and|then|so|shannon|please|can you|could you|go ahead and|i want to|i wanna|let's|let me)[\s,]+)*"
LOOKING_UP = re.compile(  # where a famous name belongs. "Go to Tom's Guide" is a site, and "pull up a video of Tom Scott" isn't
    BEFORE + r"(?:(?:play|put on|throw on|queue(?: up)?|listen to|hear|bump|search|look up|google|watch|who(?:'s| is| was| are)|how (?:old|tall|rich|much is)|when (?:is|was|does|did)|where (?:is|was)|what(?:'s| is| did| does| has| was| are)|did|is|on (?:spotify|youtube|google|safari))\b"
    r"|(?:(?:find|show me|pull up|bring up|open|go to|get me)\b.*)?\b(?:pictures?|photos?|videos?|clips?|songs?|albums?|music|playlists?|news|interviews?|highlights|swings?|channel|podcast|shows?|movies?|concerts?|tour|tickets|net worth|wikipedia)\b)", re.I)
LITTLE = set("""the a an of on in for by and to at with from about some my me up is play search find show pull open look who what when youtube spotify google news pictures videos songs music
    did does do was are were has have had can could would should how why where which whose that this these those tell put get give go let make watch hear listen text email message remind send if or but i he she they we you it his her their our your new any not yes okay hey shannon claude""".split())
SURNAMES = set("""adams aguilar alexander allen alvarez anderson andrews armstrong arnold austin bailey baker banks barnes bell bennett berry bishop black boyd bradley brooks brown bryant burke burns butler campbell carlson carpenter carr carroll carter castillo castro chapman
    chavez chen clark cole coleman collins cook cooper cox crawford cruz cunningham daniels davis day dean diaz dixon duncan dunn edwards elliott ellis evans ferguson fernandez fields fisher flores ford foster fowler fox franklin freeman fuller garcia gardner garrett garza
    gibson gilbert gomez gonzalez gordon graham grant gray green greene griffin gutierrez guzman hall hamilton hansen hanson harper harris harrison hart harvey hawkins hayes henderson henry hernandez herrera hicks hill hoffman holmes howard howell hudson hughes hunt hunter
    jackson jacobs james jenkins jensen jimenez johnson johnston jones jordan kelley kelly kennedy kim king knight lane larson lawrence lawson lee lewis little long lopez lucas lynch marshall martin martinez mason matthews mccoy mcdonald medina mendez mendoza meyer miller mills
    mitchell montgomery moore morales moreno morgan morris morrison murphy murray myers nelson newman nguyen nichols oliver olson ortega ortiz owens palmer park parker patel patterson payne perez perkins perry peters peterson phillips pierce porter powell price ramirez ramos ray
    reed reid reyes reynolds rice richards richardson riley rivera roberts robertson robinson rodriguez rogers romero rose ross ruiz russell ryan sanchez sanders santiago schmidt schultz scott shaw silva simmons simpson sims smith snyder soto spencer stephens stevens stewart stone
    sullivan taylor thomas thompson torres tran tucker turner vargas vasquez vega wagner walker wallace ward warren washington watkins watson weaver webb weber welch wells west wheeler white williams williamson willis wilson wong wood woods wright young""".split())
ORDINARY = vocab.FIRST_NAMES | SURNAMES  # names people you know have
FAR = 0.13  # how different it can sound, from 0 to 1
MARKETS = re.compile(r"\b(?:charts?|graphs?|stocks?|shares|tickers?|options|earnings|calls|puts|futures|etfs?)\b", re.I)  # those are about companies


SAID = {  # said differently from how they're written
    "Zach Bryan": "Zack Brian|Zack Ryan", "Rory McIlroy": "Roy McIlroy", "Jensen Huang": "Jensen Wong", "Luke Combs": "Luke Coomes|Loop Combs|Luke Holmes|Blue Combs", "Morgan Wallen": "Morgan Allen|Morgan Wallin", "Chappell Roan": "Chapel Rone", "Hideki Matsuyama": "Hidecky Matsuyama", "Sahith Theegala": "Sahit Tigala", "Xander Schauffele": "Zander Shoffley",
    "Viktor Hovland": "Victor Hoveland", "Ludvig Aberg": "Ludwig Oberg", "Joaquin Niemann": "Wakeen Neeman", "Timothee Chalamet": "Timothy Shallamay", "Cillian Murphy": "Killian Murphy", "Giannis Antetokounmpo": "Yannis Adetokumbo", "Nikola Jokic": "Nicola Yokitch",
    "Luka Doncic": "Luca Donchitch", "Luke Kuechly": "Luke Keekly", "Kylian Mbappe": "Killian Mbappay", "Sundar Pichai": "Sunder Pitch Eye", "Satya Nadella": "Sacha Nadella", "Xi Jinping": "She Jin Ping", "Kai Cenat": "Kai Sinat", "Avicii": "Avichi", "Beyonc\u00e9": "Beyonsay",
    "Pete Buttigieg": "Pete Boot a Judge", "Stephen Curry": "Steph Curry", "Saquon Barkley": "Say Kwon Barkley", "Chamath Palihapitiya": "Shamath Polyhapatia", "Andrei Jikh": "Andre Jick", "Reba McEntire": "Reba McIntire", "Koe Wetzel": "Co Wetzel", "J. Cole": "Jay Cole", "The Weeknd": "The Weekend",
}
PLAYED = re.compile(  # what's left after "play", or after "by", is a name, however it was written down
    BEFORE + r"(?:play|put on|throw on|queue(?: up)?|listen to|hear|bump)(?: me)?(?: (?:some|a little|a bit of|something by|anything by|songs? by|music by|\S.* by(?= )))*\s+(?P<x>\S.*?)(?=[\s,.!?]*$|[\s,]+(?:on|in|through|from) (?:the )?(?:spotify|youtube|apple music|pandora|safari)\b)", re.I)
NOT_A_NAME = re.compile(r"\b(?:music|songs?|sounds?|jazz|rock|country|rap|blues|beats|radio|play ?lists?|albums?|piano|guitar|classical|mix|hits|covers?|news|podcasts?|noise|videos?|game|games|my|next|last|first|second|third|one|again|something|anything|version|anthem|birthday)\b", re.I)


def plain(name):
    return re.sub(r"[^a-z0-9 ]", "", unicodedata.normalize("NFKD", name).lower())


SPELLED = {plain(name): name for name in KNOWN}
BY_LENGTH = {}  # names by how long they sound, so only a few have to be compared
for name in KNOWN:
    for way in dict.fromkeys((name, *SAID.get(name, name).split("|"))):
        BY_LENGTH.setdefault(len(sounds.sounds(way)), []).append((sounds.sounds(way), set(sounds.sounds(way)), name, way))


def somebody(name):
    """True for someone famous, by their whole name or the part people go by ("Shaq", "LeBron"), and for a first and last name."""
    said = name.lower().replace("\u2019", "'").split()
    return plain(name) in SPELLED or len(said) == 1 and (said[0] in GOES_BY or len(said[0]) >= 5 and said[0] not in ORDINARY and said[0] in {part for one in KNOWN for part in one.lower().split()}) or len(said) == 2 and said[0] in vocab.FIRST_NAMES and said[1] in SURNAMES


GOES_BY = {"shaq", "kobe", "steph", "messi", "tiger", "rory", "giannis", "luka", "drake", "kanye", "rihanna", "adele", "eminem", "jordan", "brady", "mahomes", "gronk", "neymar", "mbappe", "serena", "federer", "nadal", "djokovic", "beyonce", "zendaya", "oprah", "ronaldo", "bryson", "scottie", "phil", "kd", "cr7"}


def someone_else(heard, way):
    """True when it has an ordinary name in it that the famous one doesn't: "Carrie Brown" isn't Kane Brown."""
    mine, theirs = heard.split(), way.split()
    return any(plain(a) in ORDINARY and sounds.sounds(a) != sounds.sounds(b) for a, b in ((mine[0], theirs[0]), (mine[-1], theirs[-1]))) or len(mine) != len(theirs) and all(plain(a) in ORDINARY for a in mine)


@lru_cache(maxsize=2048)
def nearest(heard, far=FAR):
    """The name this sounds like, or None when none is near enough or two are."""
    said = sounds.sounds(heard)
    size, letters = len(said), set(said)
    if size < 5:
        return None
    limit, found = far * size if size >= 7 else 0.4, {}
    for length in range(size - 2, size + 3):
        for sound, its, name, way in BY_LENGTH.get(length, ()):
            if len(its - letters) <= 2 and len(letters - its) <= 2:
                if said[0] != sound[0] and frozenset((said[0], sound[0])) not in sounds.SIMILAR:
                    continue
                away = sounds.distance(said, sound, limit)
                if away <= (limit if " " in name else 0) and not someone_else(heard, way):  # "Reddit" isn't Radiohead
                    found[name] = min(away, found.get(name, 99))
    ranked = sorted((away, name) for name, away in found.items())
    if not ranked or len(ranked) > 1 and ranked[1][0] - ranked[0][0] < 0.3:
        return None
    return ranked[0][1]


def put_right(text, known=lambda name: False):
    """The sentence with the famous names in it spelled the way they are. known(name) is True for a company, a site or an app, and those stay as they are."""
    if not LOOKING_UP.match(text) or MARKETS.search(text):
        return text
    played = PLAYED.match(text)
    if played and plain(played["x"]) not in SPELLED and not NOT_A_NAME.search(played["x"]) and len(played["x"].split()) <= 4 and not known(played["x"]):
        name = nearest(played["x"], 0.21)
        if name:
            return text[: played.start("x")] + name + text[played.end("x") :]
    words, taken, changes = list(re.finditer(r"[\w.&'\u2019-]*\w", text)), set(), []
    for size in (4, 3, 2, 1):
        for i in range(len(words) - size + 1):
            some = words[i : i + size]
            first, last = some[0][0], some[-1][0]
            if taken & set(range(i, i + size)) or not first[:1].isupper() or not last[:1].isupper() or first.lower() in LITTLE - {"the"} or last.lower() in LITTLE:
                continue
            start, end = some[0].start(), some[-1].end()
            if re.search(r"['\u2019]s$", text[start:end]):
                end -= 2
            heard = text[start:end]
            name = SPELLED.get(plain(heard))
            if not name and known(heard):
                taken |= set(range(i, i + size))
            elif not name and not re.match(r" [A-Z][a-z]", text[end:]) and not (size == 1 and plain(heard) in ORDINARY):  # "Tim Cooke Plumbing" isn't Tim Cook
                name = nearest(heard)
            if name and (size > 1 or " " not in name or len(heard) >= 9):
                taken |= set(range(i, i + size))
                changes.append((start, end, name))
    for start, end, name in sorted(changes, reverse=True):
        text = text[:start] + name + text[end:]
    return text
