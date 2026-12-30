"""Checks places and maps, what's playing, things by their name, music services and storms. Run: python3 test_places.py"""

import re
from urllib.parse import unquote_plus

import commands
import controls

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
commands.installed_apps = lambda: {"safari": "Safari", "notes": "Notes", "maps": "Maps", "music": "Music"}

# what you might say -> words that have to be in the address that opens ("|" means and). "Weather" is the app
OPENS = {
    # a place isn't a store that was heard wrong
    "Go to Pebble Beach": "google.com/search|Pebble Beach", "Go to Boise": "google.com/search|Boise", "Go to Cedar Rapids": "Cedar Rapids", "Go to Park City": "Park City", "Go to Jersey City": "Jersey City", "Pull up Mobile": "q=Mobile",
    "Go to Canc\u00fan": "Canc", "Go to Poland": "Poland", "Go to Party City": "partycity.com", "Go to Oshkosh": "carters.com", "Go to Keene": "keenfootwear.com", "Pull up Bose": "bose.com", "Go to Starbox": "starbucks.com",
    # the way there
    "Walking directions to the post office": "destination=the post office|travelmode=walking", "Bike directions to Virginia Beach": "destination=Virginia Beach|travelmode=bicycling", "Get me transit directions to Fenway Park": "destination=Fenway Park|travelmode=transit", "Driving directions to Hilton Head": "destination=Hilton Head|travelmode=driving",
    "How long does it take to walk to the post office": "destination=the post office|travelmode=walking", "How long is the walk to the library?": "destination=the library|travelmode=walking", "How long would it take to bike to Virginia Beach": "destination=Virginia Beach|travelmode=bicycling", "How long is the bike ride to Virginia Beach": "destination=Virginia Beach|travelmode=bicycling", "How long is the train ride to Boston": "destination=Boston|travelmode=transit", "How long will it take me to drive to Savannah": "maps/dir|Savannah",
    "How far is Cape May?": "maps/dir|Cape May", "How do I get to Cape May?": "maps/dir|Cape May", "How long is the drive to Savannah?": "maps/dir|Savannah", "How long does it take to get to Tysons Corner": "maps/dir|Tysons Corner",
    "How far am I from Savannah": "maps/dir|Savannah", "What's the fastest way to the airport": "maps/dir|airport", "How do I get to work": "maps/dir|work", "What's the drive time to Columbia": "maps/dir|city of Columbia", "Navigate to Pine Street": "maps/dir|Pine Street",
    "How far is Tokyo": "maps/dir|Tokyo", "Directions to Acadia National Park": "maps/dir|Acadia National Park", "Get me directions to the Hamptons": "maps/dir|the Hamptons", "How far is Arches": "maps/dir|Arches", "Directions home": "maps/dir|home",
    "Directions to a coffee shop": "maps/search|coffee shop near me", "Get directions from Denver to Savannah": "destination=Savannah|origin=Denver", "Directions from here to Savannah": "destination=Savannah", "Show me the way to Savannah": "maps/dir|Savannah",
    "Directions to Charlotte by train": "destination=Charlotte|travelmode=transit", "Get me directions to the park on foot": "destination=the park|travelmode=walking", "Directions to the train station": "maps/dir|the train station",
    "Directions to 123 Pine Street": "maps/dir|123 Pine Street", "Directions to the new taco place": "maps/dir|the new taco place", "How do I get to Costco from here": "maps/dir|costco",
    # the nearest one: the way there, not a list of them
    "Directions to the nearest Chick-fil-A": "maps/dir|chick|fil", "Take me to the closest Starbucks": "maps/dir|tarbucks", "Directions to the nearest gas station": "maps/dir|gas station", "Take me to the closest pharmacy": "maps/dir|pharmacy", "How far is the nearest hospital": "maps/dir|hospital",
    "How do I get to the closest Costco": "maps/dir|ostco", "Navigate to the nearest urgent care": "maps/dir|urgent care", "How far away is the closest Publix": "maps/dir|ublix", "Get me directions to the closest car wash": "maps/dir|car wash", "How long does it take to get to the nearest Target": "maps/dir|arget",
    "Walking directions to the nearest coffee shop": "maps/dir|coffee shop|travelmode=walking", "Drive me to the nearest hospital": "maps/dir|hospital", "Where's the nearest Publix": "maps/search|publix", "Find me the closest Walgreens": "maps/search|walgreens",
    # a city that's also a store: Google Maps offers the store unless you say it's a city
    "Directions to Columbia": "maps/dir|destination=city of Columbia", "How far is Columbia from here": "maps/dir|destination=city of Columbia", "How long does it take to get to Columbia": "maps/dir|destination=city of Columbia", "Drive to Columbia": "maps/dir|destination=city of Columbia",
    "Directions to Columbia, Montana": "maps/dir|destination=Columbia, Montana", "Directions from Columbia to Charlotte": "destination=Charlotte|origin=city of Columbia",
    # from one place to another
    "How do I get from Columbia to Greenville": "destination=Greenville|origin=city of Columbia", "How long does it take to drive from Atlanta to Nashville": "destination=Nashville|origin=Atlanta", "How far is it from Denver to Boulder": "destination=Boulder|origin=Denver", "How far is Denver from Boulder": "destination=Denver|origin=Boulder",
    "How long is the drive from Atlanta to Charlotte": "destination=Charlotte|origin=Atlanta", "What's the drive from Atlanta to Savannah like": "destination=Savannah|origin=Atlanta", "How far apart are Denver and Boulder": "destination=Boulder|origin=Denver", "Navigate from Atlanta to Charlotte": "destination=Charlotte|origin=Atlanta",
    "How do I get from the airport to downtown": "destination=downtown|origin=the airport", "How far is the airport from downtown Charlotte": "destination=the airport|origin=downtown Charlotte", "How far is Costco from Savannah": "destination=costco|origin=Savannah",
    "How long is the drive to the nearest beach": "maps/dir|destination=beach",
    # a map
    "Map of the world": "maps/search|world", "Show me a map of Montana": "maps/search|Montana", "Show me Virginia Beach on the map": "maps/search|Virginia Beach", "Where's Cape May": "maps/search|Cape May", "Where is Pine Street": "maps/search|Pine Street", "Where's Worcester, Massachusetts": "maps/search|Worcester, Massachusetts", "Where's Columbia, Montana": "maps/search|Columbia, Montana", "Where is Aiken, SC": "maps/search|Aiken, SC", "Where's Austin, Texas": "maps/search|Austin, Texas",
    "Show me the ten year Treasury yield": "US10Y", "Show me the 10-year Treasury yield": "US10Y", "Pull up the two year Treasury yield": "US02Y", "Pull up the 30-year Treasury bond yield": "US30Y", "Where's Cape May": "maps/search|Cape May", "Where's Cape Cod": "maps/search|Cape Cod", "Where's Capitol Hill": "maps/search|Capitol Hill", "Where's Fort Knox": "maps/search|Fort Knox", "Where's Mount Rainier": "maps/search|Mount Rainier", "How far is Lake Norman": "maps/dir|Lake Norman",
    "Open Maps and search for Cape May": "maps/search|Cape May", "Open maps and find the nearest gas station": "maps/search|gas station near me", "Show me a heat map of the S&P 500": "finviz.com/map", "Pull up a map of the market": "finviz.com/map",
    # what's playing
    "What are the movie times nearby": "movies playing near me", "What movies are playing": "movies", "Find the movie schedule in the area": "movies playing near me", "Give me tonight's movie times": "movies playing near me",
    "Movie times at Terrace Theater": "movies playing at Terrace Theater", "Show me the schedule at Regal Palmetto Grande": "movies playing at Regal Palmetto Grande", "Is Wicked playing near me": "Wicked showtimes", "Is Dune still playing in theaters": "Dune showtimes",
    "What time is The Odyssey playing": "The Odyssey showtimes", "When is The Odyssey playing at AMC": "The Odyssey showtimes AMC", "Which theater is showing Wicked": "Wicked showtimes", "What movies are playing at Regal Cinemas": "movies playing at Regal Cinemas", "Tell me the movie times": "movies playing near me",
    "What's the movie schedule like": "movies playing near me", "Where can I watch The Bear": "where to watch The Bear", "Is any theater playing The Goonies": "The Goonies showtimes", "When is Avatar playing at the nearest theater": "Avatar showtimes", "I want to see The Odyssey at the movies": "The Odyssey showtimes", "Movie times for animated movies": "animated|movies playing near me",
    # something by its name
    "Find me the book called Project Hail Mary": "Project Hail Mary book", "Can you find me the movie The Heartbreak Kid": "The Heartbreak Kid movie", "Look up the song Tennessee Whiskey": "youtube|Tennessee Whiskey song", "Get me the trailer for Top Gun": "youtube|Top Gun trailer",
    "I'm looking for a novel called Death March": "Death March novel", "Find me the TV show The Bear": "The Bear tv show", "Please find me the Rumours album": "youtube|Rumours album", "Looking for a game called Hollow Knight": "Hollow Knight game", "Find me the painting Starry Night": "udm=2|Starry Night",
    "Search for Looney Tunes": "Looney Tunes", "I want to watch the TV show Severance": "Severance tv show", "Find the show We Were the Lucky Ones": "We Were the Lucky Ones show", "Search for The Jungle Book": "The Jungle Book",
    # a table, with what it is and where
    "Book a reservation for two at a steakhouse in Savannah": "steakhouse reservations in Savannah", "Book a table for four at a rooftop bar in Nashville": "rooftop bar reservations in Nashville", "Get me a reservation at an Italian restaurant in Charlotte": "italian restaurant reservations in Charlotte",
    "Book a table at a place that serves ramen in Boston": "serving ramen in Boston", "I'd like to eat at a diner in Boston": "maps/search|diner in Boston", "Book a pub for six in Denver": "pub reservations in Denver", "Book a table for two at Grecian Coffee House": "Grecian Coffee House|reservations",
    "Book a spot for four at Cliff House": "Cliff House|reservations", "I want to book Tupelo Honey Cafe in Asheville for five people": "Tupelo Honey Cafe Asheville reservations",
    # music, where you asked for it
    "Play Drake on Apple Music": "music.apple.com|Drake", "Play Drake from Spotify": "open.spotify.com/search/Drake", "Use Spotify to play Drake": "open.spotify.com/search/Drake", "Open Apple Music and play some jazz": "music.apple.com|jazz", "Play Hotel California on YouTube Music": "music.youtube.com|Hotel California",
    "Play Drake on SoundCloud": "soundcloud.com/search|Drake", "Play Drake on Pandora": "pandora.com/search/Drake", "Play some music on iHeart": "iheart.com", "Play some Drake": "youtube|Drake",
    "Let me hear some Drake": "youtube|Drake", "I want to hear Dreams by Fleetwood Mac": "youtube|Dreams|Fleetwood Mac", "I'd like to hear Drake's greatest hits on Spotify": "open.spotify.com|greatest hits", "Listen to some jazz": "youtube|jazz", "Play One Way Ticket by LeAnn Rimes": "youtube|One Way Ticket",
    "Play Stranger Things on Netflix": "netflix.com/search?q=Stranger Things", "Play Drake on iTunes": "music.apple.com|Drake",
    # a show isn't a stock
    "Watch SpongeBob": "youtube|SpongeBob", "Watch Yellowstone": "youtube|Yellowstone", "Play Halo": "youtube|Halo", "Take a look at Sanofi": "symbol=SNY", "Show me SpaceX": "symbol=", "Pull up a chart of Yellowstone": "symbol=",
    # the weather
    "Tell me the weather forecast here": "Weather", "How's the weather here at 2 AM": "Weather", "What will the weather be here on December 7th": "Weather", "What kind of weather are we getting this weekend": "Weather", "How cold will it get tonight": "Weather", "Will there be a storm tomorrow": "Weather",
    "Is there a storm in Savannah right now": "weather in Savannah", "Will it be freezing in Denver tomorrow": "weather in Denver tomorrow", "What kind of weather is forecast in Denver": "weather in Denver", "Will there be snow in Asheville this weekend": "weather in Asheville this weekend",
    "Tell me if it will rain tomorrow": "Weather", "Let me know if it's going to snow tonight": "Weather", "Is it supposed to be hot this weekend": "Weather", "What's the weather at my current location": "Weather", "Is it going to freeze overnight": "Weather",
    "What's the Denver forecast": "weather in Denver", "How's Boston's weather": "weather in Boston", "How much snow are they getting in Denver": "weather in Denver", "I need the weather in Muncie": "weather in Muncie", "Is it overcast in Seattle": "weather in Seattle", "What will the weather be like on July 4th in Boston": "weather in Boston",
    "How much colder will it be in Boston": "weather in Boston", "Weather in two hours in Denver": "weather in Denver",
}
# the whole search, word for word
EXACTLY = {
    "What's the weather on Virginia Beach this weekend": "weather in Virginia Beach this weekend", "Is it raining on Nantucket": "weather in Nantucket", "What's the weather on Friday": "Weather", "What's the weather on Christmas": "Weather", "What's the weather on July 4th": "Weather",
    "Search Wikipedia for Claude Shannon": "Claude Shannon", "Search for Claude Shannon": "Claude Shannon", "Search YouTube for Claude Shannon": "Claude Shannon", "Search YouTube for Molly Shannon": "Molly Shannon", "Search YouTube for golf tips, Shannon": "golf tips", "Search YouTube for golf tips Shannon": "golf tips",
    "Tell me if there is wind in the forecast for Roaring River State Park": "weather in Roaring River State Park", "Is there rain in the forecast": "Weather", "Is there any snow in the forecast for Denver this weekend": "weather in Denver this weekend",
    "Is it forecast to be windy here in seven seconds?": "Weather", "Is it going to rain in 20 minutes": "Weather", "Is it going to rain in half an hour": "Weather", "Will it be cold in ten hours": "Weather", "Is it going to rain in two hours in Boston": "weather in Boston",
    "Is it forecast to be stormy close to Nimue National Park one hour from now?": "weather in Nimue National Park", "Will it rain in Denver an hour from now": "weather in Denver", "Will it be cold in Denver ten hours from now": "weather in Denver",
    "What is the forecast for warm weather in Carl?": "weather in Carl", "Is the forecast stormy this afternoon in Maryland?": "weather in Maryland this afternoon", "Is the forecast rainy for tomorrow": "Weather", "Is the forecast good for this weekend": "Weather", "Is the forecast calling for rain tomorrow": "Weather",
    "Tell me if it'll be humid at 18 o'clock in my current spot.": "Weather", "What's the weather at my spot": "Weather", "Is there a chance of hail in holiday hills?": "weather in holiday hills", "Is there a chance of rain in mercer island tomorrow": "weather in mercer island tomorrow",
    "Is there any chance of thunderstorms tonight": "Weather", "Is there a chance of rain at the tournament": "Weather", "Will it rain at the beach tomorrow": "Weather", "Is there a good chance of snow in Asheville": "weather in Asheville",
    "What times will the young swordsman be showing at a local cinema?": "the young swordsman showtimes", "What time is the young swordsman showing at the nearest theater": "the young swordsman showtimes", "Is one night's surprise at the cinema.": "one night's surprise showtimes",
    "Is The Odyssey in theaters": "The Odyssey showtimes", "Is the odyssey still in theaters": "the odyssey showtimes", "Is Wicked in theaters yet": "Wicked showtimes", "Is Wicked out in theaters": "Wicked showtimes", "Where is the closest cinema playing a drink in the passage?": "a drink in the passage showtimes",
    "Where's the nearest theater showing horror movies": "horror movies playing near me", "Which theaters near me are showing the odyssey": "the odyssey showtimes", "Find the schedule for nearby animated movies.": "animated movies playing near me", "Find nearby animated movies": "animated movies playing near me",
    "Book a table at the Irma Hotel in Mount Repose": "Irma Hotel Mount Repose reservations", "Get me a table for two at the Palmer Hotel": "Palmer Hotel reservations", "Book a room at the Irma Hotel in Cody": "Irma Hotel Cody", "Make a reservation for Hillary, Dina Chavez and Alexis.": "restaurant reservations near me",
    "Make a reservation for me and Katie at Husk": "Husk reservations", "Make a reservation for Husk": "Husk reservations", "I want to find parking next to a restaurant for 10.": "parking near me", "Find parking near the aquarium": "parking near the aquarium", "Find parking close to Pine Street": "parking near Pine Street",
    "Is there free parking near the Kennedy Center": "free parking near the Kennedy Center", "Where can I park near the aquarium": "parking near the aquarium", "Find me a parking garage downtown": "parking garage downtown", "Find parking": "parking near me", "Where's the closest parking garage": "parking garage near me",
    "I want to check out a pub that has internet in Homer City": "pub with internet in Homer City", "I want to check out a new restaurant tonight": "restaurants near me", "I'd like to go to an upscale Italian restaurant for dinner tonight": "upscale italian restaurants near me", "Let's try a sushi place in Boulder": "sushi restaurant in Boulder",
    "Find me the extreme Ghostbusters game.": "extreme Ghostbusters game", "Find me the Cut the Rope game": "Cut the Rope game", "Find me the Panthers game": "Panthers game", "Find the Clemson game": "Clemson game",
    "Play me the new King Curtis music on Google Music.": "King Curtis", "Play Drake on Google Play": "Drake",
    "Play me some jazz on Spotify": "jazz", "Play some Drake on Spotify": "Drake", "Play me something by Drake on Spotify": "Drake", "Play a song by Drake on Apple Music": "Drake", "Play some country music on Spotify": "country music", "Play me Drake on Apple Music": "Drake",
    "Play the new Drake album on Spotify": "new Drake album", "Play me Stranger Things on Netflix": "Stranger Things", "Search Spotify for the Beatles": "the Beatles", "Play Me and Bobby McGee on Spotify": "Me and Bobby McGee", "Play the best Eagles songs on Spotify": "Eagles",
}
# these are for Claude, or mean something else
NOT_THESE = """Where's Keith, my boss|Where's Jonah Hill|Where's port 8080|Where's Keith Keller|Where is my phone|Where is the bug|How far is the moon|How far is Mars|How far along is the project|How do I get to sleep|How do I get to the next level|How do I get to Settings|How do I get to Level 5|How do I get to a million dollars
How far is Nvidia from its high|What's the best way to learn options|What's the best way to get to a million|Directions for the assignment|Give me directions to fix this|Show me the way to fix this|I need directions for how to cook rice|Show me a map of the code|Make a map of the project
Directions to Keith's house|How do I get to Keith's house|How long does it take to get to know someone|How far back does this go|Is LeBron playing tonight|Is the schedule for the project done|What's the schedule for tomorrow|Find me the book I was reading|Find me a good name for the project
What's the movie where the guy forgets everything|I'm looking for a job called data engineer|Get me the show notes|What works better|Find the title of the document|Is there ice in the fridge|How cold is it in here|Is there a storm coming for bank stocks|What kind of weather hurts natural gas
I want to hear your thoughts|I'd like to hear what you think about Nvidia|Let me hear the pros and cons|Listen to me|I want to hear about Drake|What's the Nvidia forecast|What's the revenue forecast|Is the house on Pine Street a good buy|As a sports commentator, describe the winning play in the final seconds
Is anyone in the theater|Is my wife at the movies|Is he at the movies|Is it in theaters|Is Katie at the movies|Is there a chance of a recession in the us|What's the chance of getting a job|Is there a chance of rain on Mars|Is the forecast for sales good|Is the forecast wrong|When will the warm weather come back to Denver
Can I park the money in bonds|Where should I park my cash|Find me a game to play|Where can I find parking lot data|Play with the settings in Spotify|Use Spotify's API to play a song|How does Pandora make money""".replace("\n", "|").split("|")


def ask(text):
    commands.LAST.clear(), commands.OPENED.clear(), commands.DID.clear()
    controls.FRONT.update(app="com.apple.Safari", page="https://www.example.com/news", title="")
    action = commands.parse(commands.fix_words(text))
    return action[1][0] if action and action[0] == "steps" and action[1][-1][0] == "spot" else action  # the map, and then the answer read off it


wrong = 0
for text, wanted in OPENS.items():
    action = ask(text)
    page = unquote_plus(str(action[1])) if action and action[0] in ("url", "app") else ""
    if not all(word.lower() in page.lower() for word in wanted.split("|")):
        wrong += 1
        print(f"WRONG {text!r} -> {action}, expected {wanted!r}")
for text, wanted in EXACTLY.items():
    action = ask(text)
    page = str(action[1]) if action and action[0] in ("url", "app") else ""
    asked = (re.search(r"[?&](?:q|query|search_query|term|search)=([^&]*)", page) or [page, page.rsplit("/", 1)[-1]])[1]
    if unquote_plus(asked).lower() != wanted.lower():
        wrong += 1
        print(f"WRONG {text!r} -> {action}, expected exactly {wanted!r}")
for text in NOT_THESE:
    action = ask(text)
    if action and action[0] == "url" and any(part in str(action[1]) for part in ("/maps/", "showtimes", "playing", "weather", "youtube", "spotify", "book", "map.ashx")) or action == ("app", "Weather"):
        wrong += 1
        print(f"WRONG {text!r} -> {action}")
print(f"{len(OPENS) + len(EXACTLY) + len(NOT_THESE)} places and names checked, {wrong} wrong")
raise SystemExit(bool(wrong))
