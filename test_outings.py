"""Checks trips, movies, homes, events and local help. Run: python3 test_outings.py"""

import time
from urllib.parse import unquote_plus

import commands
import outings

commands.CAN_CLOSE = commands.CAN_SWITCH = True

# what you might say -> words that have to be in the address that opens ("|" means and)
OPENS = {
    "Find me a flight from Denver to New York on Friday": "travel/flights|from Denver|to New York|Friday",
    "I need a one way flight to Denver": "travel/flights|one way|to Denver",
    "I was wondering if you could help me find a flight to Boston": "travel/flights|to Boston",
    "one way flight please": "travel/flights",
    "I want to fly from Denver to Miami": "travel/flights|from Denver|to Miami",
    "Find me a cheap Delta flight to Atlanta": "travel/flights|Delta|Atlanta",
    "I need a round trip ticket to London": "travel/flights|round trip|London",
    "How far is Atlanta from Denver": "maps/dir|destination=Atlanta|origin=Denver",
    "Nonstop flights to Chicago on January 15th": "travel/flights|nonstop|to Chicago|January 15th",
    "Business class flights to London in May": "travel/flights|business class|to London|May",
    "Flights from Atlanta to Vegas in March for two people": "travel/flights|from Atlanta|to Vegas|March|for 2 people",
    "Find me a flight to Denver on Friday for two adults": "travel/flights|to Denver|Friday|for 2 people",
    "I need three tickets to fly to Denver on Friday": "travel/flights|to Denver|Friday|for 3 people",
    "Flights to Denver for 4": "travel/flights|to Denver|for 4 people",
    "Flights to Denver for me and my girlfriend": "travel/flights|to Denver|for 2 people",
    "Flights to Denver for the two of us next weekend": "travel/flights|to Denver|next weekend|for 2 people",
    "Find a red eye to Los Angeles": "travel/flights|to Los Angeles",
    "Flights to Denver January 15 to January 18": "travel/flights|to Denver|January 15|returning January 18",
    "Find me a flight to Denver from the 15th to the 18th": "travel/flights|to Denver|the 15th|returning the 18th",
    "Flights to Denver January 15th through the 18th": "travel/flights|to Denver|January 15th|returning the 18th",
    "Find flights to Denver Friday through Monday": "travel/flights|to Denver|Friday|returning Monday",
    "Find me a flight to Denver on Friday under 300 dollars": "travel/flights|cheapest flights|to Denver|Friday",
    "Find round trip flights to Austin under 200": "travel/flights|cheapest|round trip|to Austin",
    "Flights to Miami for less than 150 bucks": "travel/flights|cheapest|to Miami",
    "I need to find a bus for three people going to Portland": "bus tickets|to Portland",
    "I need a bus leaving Vegas and heading to Anaheim, CA": "bus tickets|from Vegas|to Anaheim",
    "Can you find me a train? I need one seat on the 11th to Fresno": "train tickets|to Fresno|11th",
    "What trains go from Denver to Savannah": "train tickets|from Denver|to Savannah",
    "I'm looking for a rental car in San Diego": "rental car|San Diego",
    "Hey, I need to rent a car ASAP. A sedan would be great": "sedan rental car",
    "I need to rent a U-Haul on Saturday": "uhaul.com",
    "I'm in need of a cab": "uber.com",
    "Get me an Uber to the airport": "uber.com",
    "Can you call me a Lyft": "lyft.com",
    "I'm planning a trip, and need to find a hotel room": "travel/search|hotels",
    "I'll be travelling to Savannah and need to find a house to stay in": "vacation rentals|Savannah",
    "I want to stay in a four star hotel in Atlanta this weekend": "travel/search|four star|Atlanta|this weekend",
    "I'd like to make a hotel reservation": "travel/search|hotels",
    "Find a pet friendly hotel in Asheville": "travel/search|pet friendly|Asheville",
    "Find a one bedroom apartment in Boulder under $1,800": "one bedroom|apartments|Boulder|$1,800",
    "I just got a new job and I'm moving. Can you help me find a new place to live?": "homes",
    "Show me houses for sale on Capitol Hill": "homes for sale|Capitol Hill",
    "I'm on the hunt for a new apartment": "apartments for rent",
    "I want to schedule a visit to Civic Plaza Apartments": "Civic Plaza Apartments",
    "Find me a movie directed by Quentin Tarantino": "movies|directed by Quentin Tarantino",
    "Find movies with Denzel Washington": "movies|Denzel Washington",
    "I want to watch a scary movie": "scary movies",
    "Can you find me a comedy to watch? I like movies with James Corden": "movies|James Corden",
    "What movies are playing tonight": "movies playing",
    "Can you tell me what movies are playing at Century Cinemas": "movies playing|Century Cinemas",
    "What's playing at the Terrace this weekend": "movies playing",
    "What time can I watch Captain Marvel": "Captain Marvel showtimes",
    "I want to see Gloria Bell at New Parkway Theater": "Gloria Bell showtimes",
    "Find me some alternative country songs": "youtube.com|alternative country songs",
    "Can you find me some Shawn Mendes songs": "youtube.com|Shawn Mendes",
    "Find me some lo-fi music to study to": "youtube.com|lo-fi",
    "I'm bored. Find me something fun to do on Saturday": "things to do|Saturday",
    "Find something fun to do in Denver on New Year's Eve": "things to do|Denver|New Year's Eve",
    "Are there any concerts in Denver this weekend": "concerts|Denver",
    "What's going on in Denver this weekend": "in Denver this weekend",
    "I want tickets to the White Sox vs Twins game in Chicago": "White Sox vs Twins tickets",
    "I need dates for the Star City Music Festival": "Star City Music Festival dates",
    "Any live music tonight": "live music|tonight",
    "What can I do in Nashville": "things to do in Nashville",
    "Show me some attractions in London": "attractions|London",
    "Find a free child friendly attraction in Philadelphia": "attractions|Philadelphia|free",
    "Where should we eat tonight": "maps|restaurants",
    "I'm getting hungry but I don't want to cook. I need to find a place to eat": "maps|restaurants",
    "Find me somewhere with outdoor seating where we can eat in Oakland": "maps|Oakland|outdoor seating",
    "Is there anywhere to eat near the aquarium": "maps|restaurants near the aquarium",
    "I want to eat pasta in Walnut Creek": "maps|Walnut Creek",
    "Book me a table for four at Gibsons Steakhouse on Friday": "Gibsons Steakhouse|reservations|Friday",
    "Do you know if Bahama Breeze does reservations": "Bahama Breeze|reservations",
    "My hair is so long, find me a salon in San Jose": "maps|salon|San Jose",
    "Find me a barber near Pine Street": "maps|barber|Pine Street",
    "I need somebody to fix my AC, look for repair places": "maps|repair places",
    "Can you find me a therapist in San Rafael": "maps|therapist|San Rafael",
    "Find a dentist near me": "maps|dentist near me",
    "Which mechanic is closest": "maps|mechanic",
}
# one after another: the second line changes the search the first one opened
FOLLOW_UPS = [
    (["Find a flight from Denver to New York on Friday", "What about Boston", "On Saturday instead", "Now from Savannah"],
     ["from Denver to New York Friday", "from Denver to Boston Friday", "from Denver to Boston Saturday", "from Savannah to Boston Saturday"]),
    (["Find me a hotel in Atlanta this weekend", "How about Savannah", "Now next weekend"], ["hotels in Atlanta this weekend", "hotels in Savannah this weekend", "hotels in Savannah next weekend"]),
    (["Find me a good restaurant", "What about Thai", "In Boulder"], ["restaurants near me", "Thai restaurants near me", "Thai restaurants in Boulder"]),
    (["Find me a hotel in Atlanta", "What do you think"], ["hotels in Atlanta", None]),
    (["Find me a hotel in Atlanta", "What about the budget"], ["hotels in Atlanta", None]),
]
# a tab of its own
NEW_TAB = {
    "In a new tab, find me an apartment in Boulder": "apartments for rent in Boulder",
    "Open a new tab and go to Target": "target.com",
    "In a new tab find golf shoes under a hundred dollars": "golf shoes under $100",
    "Pull up a new tab with houses for sale in Aurora": "for sale in Aurora",
    "New tab, Walmart, paper towels": "walmart.com/search?q=paper towels",
    "Open up another tab and look for couches on Wayfair": "wayfair.com|couches",
    "Find towels at Target, new tab": "target.com|towels",
    "Open another tab with Gmail": "mail.google.com",
    "Find me a hotel in Atlanta in a new tab": "hotels in Atlanta",
}
# these belong to Claude
CLAUDE = """How do I open a link in a new tab
What events moved the market today
Explain how events affect option prices
What events do I have tomorrow
Put the concert on my calendar
How do I plan a trip to Italy on a budget
Plan a trip to Asheville for two
Help me plan a weekend in Savannah
Write an itinerary for three days in New York
What should I pack for the beach
Is it cheaper to fly or drive to Atlanta
What's the best way to get to the airport from downtown
My flight got cancelled, what are my rights
Write an email to the hotel asking for a late checkout
Draft a message to my landlord about the apartment
Should I rent or buy a house
How much apartment can I afford
Compare these two apartments for me
What should I ask on an apartment tour
Put the apartment numbers in a spreadsheet
My girlfriend and I are moving in together, help me make a budget
What credit score do I need to rent an apartment
Is now a good time to buy a house
Explain what's happening in the housing market
Update the housing tracker with the new numbers
How do house prices compare to 2008
What movie won best picture last year
Who directed Interstellar
Write a review of the movie I just watched
What's the movie where the guy forgets everything
Explain the ending of Inception
What song is this
Write a song about golf
Who sings that song about Tennessee
What are the chords to that song
Make a playlist name for a road trip
How long is the flight to London
What time zone is London in
I just got back from a trip to New York
I went to a concert last night
The restaurant was amazing
We had dinner at a great restaurant
I'm going to a wedding this weekend, what should I wear
What's a good gift for a wedding
How do I become a personal trainer
What does a therapist do
I need someone to talk to
I've been feeling really down lately
I need a therapist
My back hurts, should I see a doctor
What kind of doctor treats back pain
How much does a lawyer make
Write a contract for a photographer
How do I start a car wash business
Is a car wash a good business to buy
Come up with a name for a golf club
Design a flyer for the church event
What should we do for the church fundraiser event
Ideas for a fundraising event
Plan the menu for the event
Send an invite for the event
Write an event description for the golf tournament
How many people should we invite to the event
Give me ideas for things to do with my girlfriend
Help me think of a fun date idea
Suggest a fun activity for a team meeting
What's the difference between a hotel and a motel
Are hotel stocks a good buy
How is Marriott stock doing
Analyze airline stocks for me
What airlines are publicly traded
Explain train and test data
Train a model on this data
How do I train my dog
I want to train for a marathon
Write a script that checks flight prices
Build me an app that finds cheap flights
Make a dashboard for flight prices
Add a hotel search page to the site
The flight search on my app is broken
What's a good opening line for the show notes
Show me how the show button works
Show the events table in the dashboard
Show me the event handler code
Add an event listener to the button
The bus factor on this project is one
How does a school bus stop work
I missed the bus
My car is at the mechanic
The mechanic said I need new brakes, is that right
How much should an oil change cost
Is four hundred dollars a lot for a haircut
My barber messed up my hair
What should I tip my barber
How much do you tip a hairdresser
What did the dentist mean by a deep cleaning
Remind me to call the dentist
Schedule a meeting with the client at the restaurant
Email the caterer about the event
What's a good restaurant name
How do restaurants make money
Restaurant profit margins explained
What's the average rent in Denver
Why is rent so high
Explain renters insurance
Tell me about the history of Fort Knox
What happened at the event yesterday
What's going on with Nvidia
What's happening with interest rates
What's happening in the options market tonight
Is there a way to track flights in Python
I need a ride or die friend
That was a wild ride
How do I ride a bike in the city
How much do Uber drivers make
Is Uber stock a buy
What games can we play over text
Let's play a game
Play twenty questions with me
I want to make a game
Design a board game
Which team won the game
Who's going to win the game tonight
What were the results of the match
Do these two columns match
The numbers don't match
Give me something interesting to read about markets
Tell me something interesting
Teach me something new
I learned something new today
Something is wrong with my computer
I want to do something nice for my mom
What's something interesting about Benjamin Graham
Make the event page look better
How do I get tickets out of my support queue
Close the ticket
How do I write a good Jira ticket
What place did we finish in
Place an order for a hundred shares
Where does my girlfriend want to live
Is Boulder a nice place to live
What's it like to live in Charlotte
Find the event in my notes
Search my email for the flight confirmation
Find my hotel reservation
Look for the restaurant in my notes
Pull my flight details from Gmail
Check my calendar for the concert
What time is my flight
When is my dentist appointment
Cancel my reservation
Move my reservation to seven
Did they confirm the reservation
I'm not going to make a reservation
We decided not to get a hotel
I don't need a hotel
I don't want to see a movie
I can't find a good apartment
I couldn't get tickets to the game
I'd never live in New York
What music helps you focus
Why does music make people emotional
Is listening to music while studying bad
How do songs get on the radio
Music theory basics
What makes a song a hit
Summarize the album review
Translate this song
How do I book a DJ for less
What do personal trainers charge
Write a bio for a yoga teacher
What's a good salon software
How many museums are in Denver
Which museum has the Mona Lisa
Is the zoo open on Christmas
What's the best national park and why
Describe the best beach vacation you can imagine
Imagine we're on a train to Chicago
Pretend you're a hotel concierge
You're a travel agent, ask me questions
Act like a movie critic
I need a place in the code to put this
I need a home for these files
Find a place for this button
Where's a good place to put my emergency fund
What's a good place to start investing
Give me a good place to start with Python
Is there a better place to store the data
Find a better home for this function
The home page needs work
I want a flat tax explained
What is a flat yield curve
I need a unit test for this
Rent a server or buy one
Buy versus rent calculator
Make a rent versus buy calculator
What's a studio monitor
Is the property tax higher in Boulder
What property does this object have
Set the property to zero
Show me properties of logarithms
Find the derivative of this function
Find the average of these numbers
Find the bug
Find a pattern in this data
Find out why the build failed
Find something wrong with my argument
Look for errors
Look for something I missed
Search for anything unusual in this file
Get me up to speed on the event
Get me started with the project
Help me get a job at a hotel
Help me find my purpose
Help me find a topic for my paper
Help me find sources on housing
Help me find a job
Help me pick a movie for tonight
Recommend a movie like The Big Short
What's a good movie for date night
Can you recommend a book
Suggest a playlist name
Recommend some songs for a workout
What are some fun facts about Denver
Give me the pros and cons of living downtown
Where should I live after college
Where should we go for our anniversary
Should we go to Savannah or Asheville
What would you do in New York for a day
I need a therapist
I want to hurt myself, find me a hotel
I can't go on, order me a pizza
""".strip().split("\n")


def ask(text):
    action = commands.parse(commands.fix_words(text))
    return unquote_plus(str(action[1])) if action else None


def fresh():
    commands.LAST.clear()
    commands.OPENED.clear()


def main():
    checked = wrong = 0
    for text, wanted in OPENS.items():
        fresh()
        page = ask(text) or ""
        checked += 1
        if not all(word.lower() in page.lower() for word in wanted.split("|")):
            wrong += 1
            print(f"FAILED {text!r} -> {page!r}, expected {wanted!r}")
    for lines, pages in FOLLOW_UPS:
        fresh()
        for text, wanted in zip(lines, pages):
            page = ask(text)
            checked += 1
            if (page is None) != (wanted is None) or wanted and wanted.lower() not in page.lower():
                wrong += 1
                print(f"FAILED {text!r} -> {page!r}, expected {wanted!r}")
    for text, wanted in NEW_TAB.items():
        fresh()
        action = commands.parse(commands.fix_words(text))
        checked += 1
        if not action or action[0] != "urls" or not all(word.lower() in unquote_plus(action[1][0]).lower() for word in wanted.split("|")):
            wrong += 1
            print(f"FAILED {text!r} -> {action}, expected a new tab with {wanted!r}")
    for text in CLAUDE:
        fresh()
        page = ask(text)
        checked += 1
        if page:
            wrong += 1
            print(f"FAILED {text!r} should go to Claude, not {page!r}")
    # Google Flights shows an empty page if you ask it for "cheapest" or for a price, so its own Cheapest button is pressed instead
    flights = "https://www.google.com/travel/flights?q="
    for address, opened, button in (
        ("cheapest+flights+to+Denver+Friday", "flights+to+Denver+Friday", "Cheapest"), ("cheap+flights+to+Miami+next+weekend", "flights+to+Miami+next+weekend", "Cheapest"), ("flights+to+Denver+under+%24300", "flights+to+Denver", "Cheapest"),
        ("the+cheapest+nonstop+flights+to+Denver+for+less+than+300+dollars", "nonstop+flights+to+Denver", "Cheapest"), ("flights+to+Denver+Friday", "flights+to+Denver+Friday", ""), ("nonstop+Delta+flights+to+Boston+for+2+people", "nonstop+Delta+flights+to+Boston+for+2+people", ""),
        ("flights+to+Denver+the+15th+returning+the+18th", "flights+to+Denver+the+15th+returning+the+18th", "")):
        checked += 1
        if outings.fares(flights + address) != (flights + opened, button):
            wrong += 1
            print(f"FAILED {address!r} opened as {outings.fares(flights + address)}")
    for address in ("https://www.google.com/search?q=cheapest+flights+to+Denver", "https://www.google.com/travel/search?q=cheap+hotels+in+Savannah+under+%24200", "https://www.google.com/travel/flights", "", "https://www.amazon.com/s?k=cheap+golf+balls"):
        checked += 1
        if outings.fares(address) != (address, ""):
            wrong += 1
            print(f"FAILED {address!r} should open as it is, not {outings.fares(address)}")
    print(f"{checked} phrases checked, {wrong} wrong")
    return wrong


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
