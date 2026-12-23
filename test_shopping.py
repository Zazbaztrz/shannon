"""Checks Shannon's shopping, food, map and travel rules. Run: python3 test_shopping.py

Every line in the lists below is one way people ask. {q} is something to buy, {s} a store, {f} a restaurant,
{d} an order, {c} a kind of food, {p} a kind of place and {y} a city. To teach Shannon a new way of asking,
add it to a list, run this, and fix shopping.py until it passes.
"""

import random
import re
from urllib.parse import unquote_plus

import commands
import shopping

commands.CAN_CLOSE = commands.CAN_SWITCH = True

AT_A_STORE = """
find {q} at {s}|find me {q} at {s}|find me some {q} at {s}|search {s} for {q}|search for {q} on {s}|search up {q} on {s}|look up {q} on {s}|look for {q} at {s}
look on {s} for {q}|look at {q} on {s}|go to {s} and search for {q}|go to {s} and look up {q}|go on {s} and find {q}|go on {s} and look for {q}|go to {s} and get me {q}
go to {s} and see if they have {q}|get on {s} and search {q}|hop on {s} and find me {q}|jump on {s} and look for {q}|pull up {s} and search for {q}
open {s} and search {q}|open up {s} and type in {q}|pull up {q} on {s}|pull up {q} at {s}|bring up {q} on {s}|show me {q} on {s}|show me {q} at {s}
show me some {q} from {s}|show me what {q} {s} has|show me what {s} has for {q}|what {q} does {s} have|what kind of {q} does {s} have|what kinds of {q} does {s} sell
what type of {q} do they have at {s}|what does {s} have for {q}|does {s} have {q}|does {s} have any {q}|does {s} sell {q}|does {s} carry {q}|do they have {q} at {s}
do they sell {q} at {s}|do you know if {s} has {q}|do you think {s} has {q}|can you see if {s} has {q}|can you check if {s} has {q}|can you check {s} for {q}
check {s} for {q}|check if {s} has {q} in stock|check and see if {s} has any {q}|see if {s} has {q}|see if they have {q} at {s}|see if you can find {q} at {s}
is there {q} at {s}|are there any {q} at {s}|are {q} on sale at {s}|is {q} in stock at {s}|how much are {q} at {s}|how much is {q} at {s}
how much does {s} charge for {q}|how much does {s} sell {q} for|what's the price of {q} at {s}|what are {q} going for at {s}|price of {q} at {s}|price check {q} at {s}
check the price of {q} at {s}|check prices on {q} at {s}|what do {q} cost at {s}|how expensive are {q} at {s}|cheapest {q} at {s}|best {q} at {s}|I need {q} from {s}
I need some {q} from {s}|I need to get {q} from {s}|I need to buy {q} at {s}|I need to find {q} at {s}|I want {q} from {s}|I want to buy {q} from {s}
I want to get some {q} at {s}|I want to look at {q} on {s}|I want to see {q} at {s}|I wanna buy {q} at {s}|I'd like to buy {q} from {s}|I'd like some {q} from {s}
I'd like to order {q} from {s}|I'm looking for {q} at {s}|I'm looking for some {q} on {s}|I'm trying to find {q} at {s}|I'm trying to buy {q} on {s}
I'm shopping for {q} at {s}|I'm gonna need {q} from {s}|I gotta get {q} from {s}|I gotta grab some {q} from {s}|I have to get {q} at {s}|I could use some {q} from {s}
I was wondering if {s} has {q}|I wonder if {s} has any {q}|I was looking for {q} at {s}|buy {q} at {s}|buy {q} from {s}|buy some {q} on {s}|order {q} from {s}
order some {q} on {s}|order me {q} from {s}|get {q} from {s}|get me some {q} from {s}|grab {q} from {s}|grab me some {q} at {s}|pick up {q} from {s}
pick me up some {q} at {s}|shop for {q} at {s}|shop {s} for {q}|shopping for {q} at {s}|browse {q} at {s}|browse {s} for {q}|let's look for {q} at {s}
let's find {q} on {s}|let's see if {s} has {q}|let's go to {s} and look at {q}|let me see {q} at {s}|let me look at {q} on {s}|let me get some {q} from {s}
lemme see {q} at {s}|gimme {q} from {s}|on {s} find {q}|on {s} search for {q}|on {s} look up {q}|at {s} look for {q}|in {s} search {q}|{s} search {q}|{q} at {s}
{q} on {s}|{q} from {s}|{s} search for {q}|{s} find me {q}|{s} show me {q}|{s} website search for {q}|go to the {s} website and search for {q}
go to {s} dot com and search for {q}|go on the {s} app and find {q}|use {s} to find {q}|using {s} find {q}|try {s} for {q}|try looking for {q} at {s}
look through {s} for {q}|see what {q} {s} has|see what {s} has for {q}|find out if {s} has {q}|add {q} to my {s} cart|put {q} in my {s} cart
throw some {q} in the {s} cart|add some {q} to my cart at {s}|any {q} at {s}|any deals on {q} at {s}|are there any deals on {q} at {s}|find deals on {q} at {s}
find me the cheapest {q} at {s}|find the best price on {q} at {s}|what's the best {q} at {s}|run a search for {q} on {s}|do a search for {q} at {s}
do a quick search on {s} for {q}|type {q} into {s}|type in {q} on {s}|put {q} in the search bar on {s}|hit up {s} for some {q}|head to {s} and look for {q}
head over to {s} and find {q}|swing by {s} and get {q}|run to {s} for {q}|run to {s} and grab some {q}|stop by {s} for {q}|take me to {s} and search {q}
take me to {q} at {s}|go find {q} at {s}|go look for {q} on {s}|go get {q} from {s}|go check {s} for {q}|go see if {s} has {q}|go shopping for {q} at {s}
you think {s} has {q}|reckon {s} has any {q}|fixin to get {q} from {s}|finna buy {q} from {s}|tryna find {q} at {s}|tryna cop {q} from {s}|cop {q} from {s}
snag some {q} from {s}|hook me up with some {q} from {s}|got any {q} at {s}|they got {q} at {s}|does {s} got {q}|{s} got any {q}|{s} have {q}|{s} sell {q}
my mom needs {q} from {s}|my wife wants {q} from {s}|we need {q} from {s}|we need to get {q} at {s}|help me find {q} at {s}|help me shop for {q} on {s}
can you help me find {q} at {s}|could you look up {q} at {s} for me|would you mind finding {q} on {s}|please find {q} at {s}|please search {s} for {q}
where is the {q} at {s}|where can I find {q} at {s}|which {q} does {s} carry|compare prices on {q} at {s}|show me {q} under fifty dollars at {s}
find {q} at {s} under a hundred dollars|find {q} at {s} for under thirty bucks|find black {q} at {s}|find {q} at {s} in black|find {q} at the {s} near me
find {q} at my local {s}|find {q} at {s} for my dad|look up {q} at {s} real quick|hey can you find {q} at {s} please|okay now find {q} at {s}|um find uh {q} at {s}
find find {q} at {s}|can we look at {q} at {s}|can I see {q} at {s}|can I get {q} at {s}|could I get some {q} from {s}|may I see the {q} at {s}
I'm interested in {q} from {s}|I'm in the market for {q} at {s}|been looking for {q} at {s}|I'd love some {q} from {s}|what about {q} at {s}|how about {q} from {s}
look into {q} at {s}|check out {q} at {s}|check out the {q} at {s}|check out {s} for {q}|scan {s} for {q}|scroll through {q} on {s}|window shop for {q} at {s}
restock {q} from {s}|re-order {q} from {s}|reorder my {q} from {s}|have {s} deliver {q}|get {q} delivered from {s}|order {q} for pickup at {s}|do a {s} search for {q}
do a {s} run for {q}|{s} run for {q}|search {s} {q}|hey um can you like go to {s} and find me some {q}|yo pull up {s} real quick and search {q}
alright so go to {s} and I want you to look up {q}|I think I want to look at {q} at {s}|maybe look at {q} on {s}|actually let's check {s} for {q}
so I'm trying to see if {s} has {q}|you know what look up {q} at {s}|when you get a chance look up {q} on {s}|if you can find {q} at {s}|I need you to find {q} at {s}
I want you to go to {s} and find {q}|would you be able to find {q} at {s}|is it possible to find {q} at {s}|do me a favor and look up {q} at {s}
quick question does {s} have {q}|let's go shopping for {q} at {s}|I'm thinking about getting {q} from {s}|we should get {q} from {s}|I might get {q} at {s}
thinking about buying {q} from {s}|I'm about to order {q} from {s}|looking to buy {q} at {s}|looking to get {q} from {s}|need {q} from {s}|want {q} from {s}
wanna see {q} at {s}|need to grab {q} from {s}|gotta get {q} at {s}|trying to find {q} at {s}|looking for {q} at {s}|looking at {q} on {s}
"""
ANYWHERE = """
buy {q}|buy me {q}|I want to buy {q}|I wanna buy {q}|I need to buy {q}|I'd like to buy {q}|I'm trying to buy {q}|I'm looking to buy {q}|order {q}|order me {q}
I need to order {q}|I want to order {q}|I need {q}|I really need {q}|I need to get {q}|I need to find {q}|I need to pick up {q}|we need {q}|we're out of {q}
I'm out of {q}|we ran out of {q}|running low on {q}|I'm looking for {q}|looking for {q}|I'm shopping for {q}|shop for {q}|shopping for {q}|go shopping for {q}
let's shop for {q}|find me {q}|find me {q} please|can you find me {q}|could you find me {q} please|help me find {q}|please help me find {q}|get me {q}|I want {q}
I want to get {q}|I'd like {q}|I could use {q}|I'm in the market for {q}|in the market for {q}|where can I buy {q}|where can I find {q}|where can I get {q}
where do I buy {q}|where do they sell {q}|who sells {q}|who has the best price on {q}|what stores sell {q}|which stores have {q}|how much is {q}|how much are {q}
how much for {q}|how much does {q} cost|how much would {q} cost|what's the price of {q}|what does {q} cost|price of {q}|price check on {q}|check prices on {q}
compare prices on {q}|compare prices for {q}|deals on {q}|any deals on {q}|find deals on {q}|find me a deal on {q}|best deals on {q}|best price on {q}
find the best price on {q}|find me the cheapest {q}|cheapest {q}|cheap {q}|show me {q} for sale|cop {q}|I gotta cop {q}|snag {q}|snag me {q}|gimme {q}|lemme get {q}
let me get {q}|grab me {q}|I gotta get {q}|gotta get {q}|I'm gonna need {q}|I was looking for {q}|I've been looking for {q}|been looking for {q}
I was wondering where I can buy {q}|I'm thinking about buying {q}|I'm interested in buying {q}|hey I need {q}|okay so I need {q}|um I need uh {q}
hi can you help me find {q}|I need {q} for my mom|I need {q} under fifty dollars|find me {q} under a hundred bucks|find me {q} for under $40|I need {q} for Christmas
I need {q} delivered|I want to look at {q}|by {q}|stock up on {q}|restock {q}|I need more {q}|re-up on {q}|treat myself to {q}|my mom needs {q}|my girlfriend wants {q}
find {q} online|buy {q} online|shop {q}|shop {q} online|I need a good deal on {q}|do you know where I can get {q}|do you know who sells {q}|tryna find {q}|tryna buy {q}
fixin' to buy {q}|need {q}|want {q}|need to buy {q}|want to buy {q}|put {q} in my cart|add {q} to my cart|toss {q} in the buggy|throw {q} in the basket
"""
RESTAURANT = """
order {d} from {f}|order me {d} from {f}|get me {d} from {f}|get {d} from {f}|I want {d} from {f}|I'd like {d} from {f}|I'd like to order {d} from {f}
I want to order {d} from {f}|can I get {d} from {f}|can you get me {d} from {f}|could I get {d} from {f}|can you order me {d} from {f}|let me get {d} from {f}
lemme get {d} from {f}|I'll have {d} from {f}|let's get {d} from {f}|let's order {d} from {f}|I need {d} from {f}|I'm craving {d} from {f}
I'm in the mood for {d} from {f}|go to {f} and order {d}|go on {f} and get me {d}|open {f} and order {d}|pick up {d} from {f}|grab {d} from {f}|{d} from {f}|I want {f}
I want some {f}|I'm craving {f}|I'm craving some {f}|let's get {f}|let's do {f}|let's order {f}|order {f}|order from {f}|order some {f}|get me {f}|get me some {f}
get {f}|gimme some {f}|I could go for some {f}|I feel like {f}|I want {f} for dinner|I want {f} for lunch|let's do {f} for dinner|can we get {f}|I need some {f}
let's eat {f}|let's go to {f}|place an order at {f}|place an order from {f}|I'd like to place an order from {f}|start an order at {f}|order {f} for pickup
order {f} delivery|open {f}|go to {f}|pull up {f}|pull up the {f} menu|show me the {f} menu|{f} menu|what's on the menu at {f}|does {f} have {d}|does {f} sell {d}
how much is {d} at {f}|how much are {d} at {f}|{f} near me|nearest {f}|closest {f}|find a {f}|find the nearest {f}|is there a {f} near me|where's the closest {f}
is {f} open|is {f} still open|what time does {f} close|what time does {f} open|when does {f} close|how late is {f} open|{f} hours|directions to {f}|how do I get to {f}
take me to {f}|find a {f} near me|{f} deals|{f} coupons|any {f} coupons
"""
FOOD = """
order {c}|order me some {c}|order some {c}|I want {c}|I want some {c}|I'm craving {c}|I'm craving some {c}|get me some {c}|let's get {c}|let's order {c}
let's order some {c}|I'm in the mood for {c}|I'm hungry for {c}|I could go for some {c}|I feel like {c}|I feel like having {c}|I'd like some {c}|I'd like to order {c}
hi I'd like to order some {c}|can you order me some {c}|can I get some {c}|I need some {c}|where can I get {c}|where can I get good {c}|find me some {c}
find {c} near me|{c} near me|best {c} near me|find good {c} near me|{c} delivery|get {c} delivered|order {c} for delivery|I wanna eat {c}|we want {c}
we want {c} for dinner|let's do {c} tonight|who has the best {c}|who has the best {c} in Denver|where's the best {c} in Denver|where's the best {c} around here
"""
PLACES = """
nearest {p}|closest {p}|find the nearest {p}|find me the nearest {p}|find the closest {p}|where's the nearest {p}|where is the closest {p}|find a {p}|find me a {p}
find a {p} near me|find me a good {p}|find a good {p} near me|find a {p} nearby|is there a {p} near me|is there a {p} nearby|is there a {p} around here
show me the closest {p}|{p} near me|a {p} near me|I need a {p}|I'm looking for a {p}|I need to find a {p}|take me to the nearest {p}|directions to the nearest {p}
find a {p} in {y}|find me a {p} in {y}|best {p} in {y}|I'm looking for a {p} in {y}|is there a {p} in {y}|where's a good {p}|where's a good {p} in {y}
do you know a good {p}|do you know of a good {p} near here|recommend a {p} near me|what's the closest {p}|find a {p} that's open|find a {p} open now|find a 24 hour {p}
"""
ABOUT_A_STORE = """
is {s} open|is {s} open right now|is {s} still open|is {s} open today|is {s} open on Christmas|what time does {s} close|what time does {s} open
what time does {s} close tonight|when does {s} close|when does {s} open|how late is {s} open|{s} hours|what are {s}'s hours|{s} near me|nearest {s}|closest {s}
find a {s}|find the closest {s}|find a {s} near me|where's the nearest {s}|where is {s}|is there a {s} near me|is there a {s} in {y}|directions to {s}
how do I get to {s}|how far is {s}|how far away is {s}|take me to {s}|open {s}|go to {s}|go to the {s} website|pull up {s}|pull up the {s} website|open the {s} website
show me {s}|{s} deals|{s} coupons|any deals at {s}|any sales at {s}|what's on sale at {s}|coupons for {s}|{s} weekly ad|pull up the {s} weekly ad
show me the weekly ad for {s}|{s} return policy|what's {s}'s return policy|{s} customer service|{s} phone number|{s} gift card|{s} store locator|{s} Black Friday deals
open my {s} cart|go to my {s} cart|show me my {s} cart|{s} locations
"""
TRAVEL = """
flights to {y}|find flights to {y}|find me a flight to {y}|book a flight to {y}|I need a flight to {y}|cheap flights to {y}|find cheap flights to {y}
look up flights to {y}|show me flights to {y}|I want to fly to {y}|how much is a flight to {y}|how much are flights to {y}|plane tickets to {y}
find plane tickets to {y}|hotels in {y}|find a hotel in {y}|find me a hotel in {y}|book a hotel in {y}|I need a hotel in {y}|find a cheap hotel in {y}
find me a place to stay in {y}|find an Airbnb in {y}|find me a rental car in {y}|rent a car in {y}|tickets to the Falcons game|find tickets to the Falcons game
buy tickets to the Falcons game|get me two tickets to the Panthers game|find concert tickets|I want to buy concert tickets|movie tickets|buy movie tickets
I want to buy movie tickets for tonight|what movies are playing|what movies are playing near me|movie times|find movie times|show me movie times|find me a used truck
find used cars for sale|used cars for sale near me|I'm looking for a used Honda Accord|find me a used Toyota Tacoma|houses for sale in {y}|find houses for sale in {y}
show me houses for sale in {y}|apartments for rent in {y}|find me an apartment in {y}|I'm looking for an apartment in {y}|find me a two bedroom apartment in {y}
homes for sale in {y}|book a table at Gibsons Steakhouse|make a reservation at Husk|get me a reservation at FIG for Saturday|reserve a table for four at Husk
I need a reservation for two tonight|call me an Uber|get me an Uber|order an Uber|I need an Uber|I need a ride|get me a Lyft|book me an Uber to the airport
"""
# What you say after a search, in order, and what has to be in the address.
CONVERSATIONS = [
    [("Find paper towels at Walmart", ["walmart.com/search", "paper towels"]), ("What about Target?", ["target.com", "paper towels"]), ("Try Costco", ["costco.com", "paper towels"]), ("Same thing at Publix", ["publix.com", "paper towels"]), ("now check Harris Teeter", ["harristeeter.com", "paper towels"]), ("How much is it at Aldi", ["aldi", "paper towels"]), ("Does Sam's Club have it", ["samsclub", "paper towels"]), ("And Amazon?", ["amazon", "paper towels"])],
    [("Search Amazon for running shoes", ["amazon", "running shoes"]), ("in black", ["amazon", "black", "shoes"]), ("size ten", ["amazon", "10", "shoes"]), ("under a hundred dollars", ["amazon", "under $100", "shoes"]), ("cheaper", ["amazon", "cheap"]), ("sort by price", ["amazon", "price-asc"]), ("best rated", ["amazon", "review-rank"]), ("Now show me the red ones", ["amazon", "red"])],
    [("Find me a winter coat", ["udm=28", "winter coat"]), ("in a large", ["udm=28", "large"]), ("for women", ["udm=28", "women"]), ("What about at Old Navy", ["oldnavy", "coat"]), ("make it navy blue", ["oldnavy", "navy"]), ("something cheaper", ["oldnavy", "cheap"])],
    [("Go to Best Buy and search for TVs", ["bestbuy", "tvs"]), ("do they have headphones", ["bestbuy", "headphones"]), ("what about soundbars", ["bestbuy", "soundbars"]), ("also HDMI cables", ["bestbuy", "hdmi"]), ("compare that to Costco", ["costco", "hdmi"])],
    [("Search Walmart for milk", ["walmart", "milk"]), ("now eggs", ["walmart", "eggs"]), ("and bread", ["walmart", "bread"]), ("Also peanut butter", ["walmart", "peanut butter"]), ("next, bananas", ["walmart", "banana"]), ("the organic ones", ["walmart", "organic"]), ("open my cart", ["walmart.com/cart"])],
    [("Find golf balls at PGA Tour Superstore", ["pgatoursuperstore", "golf balls"]), ("how about Dick's", ["dickssportinggoods", "golf balls"]), ("check Golf Galaxy", ["golfgalaxy", "golf balls"]), ("Is it cheaper at Amazon", ["amazon", "golf balls"]), ("newest first", ["amazon", "date-desc"])],
    [("Pull up couches on Wayfair", ["wayfair", "couches"]), ("leather", ["wayfair", "leather"]), ("under five hundred dollars", ["wayfair", "under $500"]), ("Try IKEA instead", ["ikea", "couches"]), ("in gray", ["ikea", "gray"])],
    [("Show me dresses at Nordstrom", ["nordstrom", "dresses"]), ("What does Macy's have", ["macys"]), ("how about on Zara", ["zara", "dresses"]), ("only the black ones", ["zara", "black"])],
    [("Search eBay for a PlayStation 5", ["ebay", "playstation 5"]), ("used", ["ebay", "used"]), ("lowest price first", ["ebay", "_sop=15"]), ("look on Facebook Marketplace", ["marketplace", "playstation"])],
    [("Buy an air fryer", ["udm=28", "air fryer"]), ("what about Walmart", ["walmart", "air fryer"]), ("a bigger one", ["walmart", "large"]), ("best sellers", ["walmart", "best_seller"])],
]
# Meant for Claude, even though they mention stores, food or things to buy.
FOR_CLAUDE = """
I went to Walmart yesterday and it was packed|What should I buy at Costco for a party of twenty|Make a grocery list for Publix this week
Is Target's stock a buy right now|Why is Costco so cheap|What do you think about Amazon's earnings|Compare Walmart and Target as investments
Write an email to Home Depot about my late order|How do I return something to Amazon|My Amazon order is late, draft a complaint|Remind me to go to Publix tomorrow
What's the best way to save money at the grocery store|How does Costco make money|Who founded Walmart|When did Target start|Tell me about the history of IKEA
Is it worth getting a Costco membership|Should I get a Costco or Sam's Club membership|Add Walmart to the store list in the app
Change the Publix prices in the meal planner|The Harris Teeter prices are wrong in the recipe app|Put the Walmart total at the bottom
Give me five dinner ideas using chicken from Costco|What can I cook with ground beef and rice|Plan meals for a family of six under two hundred dollars
How many calories are in a Big Mac|Is Chick-fil-A healthy|What's in the Chick-fil-A sauce|Write a review for that restaurant|Which is a better buy, Costco or Walmart
Explain why Nike's margins are shrinking|Summarize Nike's last quarter|What is Nike's revenue|How is Starbucks doing this quarter
Pull the numbers from the Target 10-K and explain them|Analyze Home Depot's balance sheet|Did Lowe's beat earnings|What would happen if Amazon bought Target
Build me a tracker for my grocery spending|Make a spreadsheet of what I spent at Publix|I spent forty dollars at Target
I got a new driver from PGA Superstore and I love it|I just ordered pizza|I already bought the shoes|I returned the jacket|I'm at Walmart right now
I'm going to Costco later|We're eating at Olive Garden tonight|My girlfriend works at Target|My mom loves Trader Joe's|I used to work at Best Buy
I need help with my homework|I need you to fix this|I need a summary|I need more time|I need a better title|I need an example|I need the formula for this
I need to study for the Series 65|I need a plan|I want to learn options|I want a cleaner layout|I want the button to be blue|I want it to look better
I want to change the color|I want to sleep|I need some advice|I need some motivation|I need a break|I need a new strategy|I need a second opinion|I need three examples
I need the code|I need the table to be wider|I need a table with three columns|I need two more slides|I need a chart in the report|I want more detail
I want a shorter version|Give me more options|Give me an example|Give me the answer|Give me a hint|Give me a breakdown|Give me a list of stocks
Give me the pros and cons|Get rid of the second paragraph|Get me up to speed|Get to the point|Get started on the next part|Get it done|Find a better way to say that
Find the bug|Find the error in this code|Find out why it broke|Find me a good example|Find a word that rhymes with orange|Find the average of these numbers
Find the derivative|Find the mistake|Show me an example|Show me how|Show me the code|Show me the math|Show me what you mean|Show me the difference|Show me the changes
Show me the steps|Show me the results|Show me what you've got|Look at this|Look over my essay|Look at the last message|Look at the picture I sent|Check my work
Check the math|Check for typos|Check if this is right|Check that again|See if that works|See what you can do|Pick one|Pick the best one|Pick up where we left off
Let's keep going|Let's start over|Let's do it|Let's do the second one|Let's go with blue|Let me think|Let me see|Let me know when it's done|Where did we leave off
Where is the bug|Where does this go|Where should I put this|Where are the files|Who won the game last night|Who is the CEO of Target|Who has won the most Oscars
Who has the best record in the NFL|How much is two plus two|How much is a million divided by seven|How much does it cost to go to college|How much money should I save
How much protein should I eat|How much time do I have|How much is my portfolio worth|What's the price of Bitcoin|What's the price of Nvidia|What's the price of gold
What does this cost|What does that mean|What do I need to make pot roast|What do you need from me|What are the best stocks to buy|What's the best stock to buy right now
What's the best way to learn Python|What stores should be in the list|Which one is better|Which stock has the highest dividend|Are there any errors
Are there any updates|Is there a better way|Is there anything else|Is this right|Is it done|Do you have any questions|Do you have enough information
Do they have a good balance sheet|Got it|Got any ideas|Got any questions for me|Order these by date|Order the list by price
Put the following events in chronological order|Put these in order|Put it in the doc|Put that in the chat|Put a button at the top|Add a dark mode|Add a column for price
Add it to my calendar|Add milk to my shopping list|Add this to the list|Add a cart to the website|Add a shopping cart page|Buy 100 shares of Nvidia
Buy two contracts of MES|Buy the dip|Buy one MNQ at market|Buy it at the open|Sell my shares of Apple|Short Tesla|Go long gold|Place a buy order for MCL
Should I buy Apple|Is now a good time to buy a house|Buy low sell high|When should I sell|Stop out of the trade|Close my position|What's my P and L
How did my trades do today|The website needs a store locator|Design a logo for a coffee shop|Come up with a name for my golf brand
Write a product description for a golf hat|Write an ad for a pizza place|Come up with ten slogans for a car wash|Create a menu for a Mexican restaurant
Write a story about a dog at a grocery store|Make a flyer for a yard sale|How do I start a clothing brand|How do I price my products|What should I sell on Etsy
How do people make money on Amazon|How do I sell on eBay|Can you explain dropshipping|What is a good profit margin for a restaurant|How do restaurants make money
How do I open a coffee shop|Do you think Shein is ethical|Is Temu legit|What happened to Joann|Why did Party City close|What is the biggest retailer in the world
How many Walmarts are there|Yes|No|Yes please|No thanks|Okay|Sure|Sounds good|That's perfect|That looks great|Thanks|Thank you so much|Never mind|Stop|Wait|Hold on
Keep going|Continue|Go ahead|Do it|Try again|Again|More|Nice|Cool|Good job|I like it|I love it|I hate it|That's not right|That's wrong|Not that one|The other one
The first one|The blue one|Both|All of them|None of those|Maybe later|I don't know|I'm not sure|It depends|Because I said so|Exactly|Right|Correct
What gift should I get my mom|What should I wear to a wedding|What should I wear today|Does this shirt go with khakis|How do I clean white shoes|How do I tie a tie
How do I wash a down jacket|How long do batteries last|How long do eggs last in the fridge|Can dogs eat strawberries|Is oat milk bad for you|How do I make cold brew
Why are eggs so expensive|Are Jordans a good investment|What size golf club do I need|How do I pick a putter|What's the difference between a hybrid and a fairway wood
How do I fix a slice|What ball should I play|Is the new TaylorMade driver worth it|What laptop should I get for school|What phone is better, iPhone or Pixel
Is the PS5 worth it|How do I set up my new TV|My printer isn't working|My AirPods won't connect|My laptop is slow|The dishwasher is broken|How do I change a tire
How often should I change my oil|Turn this into a table|Make the table wider|Move the table up|Delete the table|The table looks off|Add a row to the table
Switch the order of the sections|Change the light theme|The case where x is zero|Handle the edge case|That's a good case|In case I forget|Filter the list
Tie the two together|Ring the bell|Watch this|Watch out for that|Match the color|Book it|Book a meeting with Kyle|Book a call for Thursday|Plant the idea
Drive traffic to the site|Drive the point home|Bat ideas around|Board meeting is at three|The board said no|Screen the stocks for value|Tablet view is broken
The mobile version is off|Mouse over the button|Key takeaways please|Cover the basics|Box it in|Cut the fat|Clip the video|Print the result|Print it out
Tape the interview|Light mode please|Shoot me a summary|Spoon feed it to me|Home page looks good|The home button is broken|At home I use a Mac|I'm at home
Let's work on it at home|I found it on Google|I saw it on Reddit|I read it on Yahoo|He posted it on TikTok|She sent it on Instagram|It's on my desktop
It's in my downloads|It's on the list|It's from my professor|It's for Blue Heron|It's for the website|Send it to Kyle|Send that to Katie
Email Brian about the fee schedule|Text my girlfriend that I'm on the way|Call my mom|Set a timer for ten minutes|Set an alarm for six|What's on my calendar
What time is my meeting|When is my exam|When does the market open|When does the market close|What time does the market close|Is the market open today
Is the stock market open on Christmas Eve|How late is the market open
"""
# Right after a shopping search, these are still for Claude.
STILL_FOR_CLAUDE = """
That one looks good|What do you think|Which one should I get|Is that a good price|Thanks|Tell me which one is better|Summarize the reviews|I like the first one
How do I return it|Add it to my list|Write that down|Can you compare these for me|Why is it so expensive|That's too expensive|Never mind|Stop
Okay now let's work on the dashboard|What was the first store|How much money do I have|Remind me to buy it tomorrow|Is Target's stock up today|What about the earnings
What about my budget|How about we fix the app|And then explain the code|Also add a chart|Now fix the bug|Now make the button black|in the second paragraph
The new version is better|Let's go with that|Do they ship to Canada|What's their return policy|Yes|No|Perfect|And why|Large language models are cool|For me it's fine
Under no circumstances|Long story short it works|Not that one
"""

ITEMS = "paper towels|milk|eggs|a TV|running shoes|golf balls|jeans|a winter coat|dog food|a lamp|laundry detergent|AirPods|an air fryer|light bulbs|a drill|batteries|a phone charger|candles|a suitcase|a yoga mat|sandals|khakis|a grill|a fishing rod|a rain jacket|a Stanley cup|contact solution|kumquats".split("|")
STORES = "Walmart|Amazon|Costco|Best Buy|Home Depot|Lowe's|Publix|Harris Teeter|Trader Joe's|Whole Foods|IKEA|Wayfair|Kohl's|Nordstrom|Etsy|eBay|Sam's Club|Dick's Sporting Goods|Golf Galaxy|PGA Tour Superstore|Sephora|CVS|PetSmart|Chewy|Barnes & Noble|Old Navy|TJ Maxx|H&M|Bed Bath & Beyond|Bass Pro|B&H|Uniqlo|Vineyard Vines".split("|")
EATERIES = "McDonald's|Chick-fil-A|Wendy's|Taco Bell|Chipotle|Domino's|Starbucks|Dunkin'|Bojangles|Zaxby's|Popeyes|Panera|Olive Garden|Waffle House|Wingstop|Five Guys|Raising Cane's|Shake Shack".split("|")
ORDERS = "a pizza|wings|tacos|a burrito|a chicken sandwich|a coffee|an iced latte|fries|a milkshake|breakfast|dinner|donuts|a smoothie".split("|")
KINDS = "Chinese food|Mexican food|Thai food|sushi|pizza|wings|barbecue|takeout|tacos|ramen|burgers|breakfast".split("|")
SPOTS = "gas station|coffee shop|grocery store|pharmacy|car wash|gym|barber shop|ATM|golf course|driving range|brewery|bakery|pizza place|steakhouse|hardware store|movie theater|dog park|Mexican restaurant|farmers market|tire shop|dentist".split("|")
CITIES = "Denver|Boulder|Savannah|Aurora|Atlanta".split("|")

failed, checked, rng = [], 0, random.Random(7)


def listed(text):
    return [line for row in text.strip().splitlines() for line in row.split("|") if line]


def ask(text, fresh=True):
    global checked
    checked += 1
    if fresh:
        commands.LAST.clear()
        commands.OPENED.clear()
    action = commands.parse(commands.fix_words(text))
    pages = [] if not action else list(action[1]) if isinstance(action[1], (list, tuple)) else [str(action[1])]
    return action, " ".join(unquote_plus(str(page)) for page in pages).lower()


def fill(way):
    item = rng.choice(ITEMS)
    if re.match(r"an? ", item) and re.search(r"\b(?:some|any|the|my|more|black|cheap|cheapest|best|good|what|which|(?:kinds?|type) of) \{q\}", way):
        item = item.split(" ", 1)[1]  # "some lamp", not "some a lamp"
    said = {"q": item, "s": rng.choice(STORES), "f": rng.choice(EATERIES), "d": rng.choice(ORDERS), "c": rng.choice(KINDS), "p": rng.choice(SPOTS), "y": rng.choice(CITIES)}
    for key, value in said.items():
        way = way.replace("{" + key + "}", value)
    return way[0].upper() + way[1:], said


def last_word(item):
    return re.sub(r"[^a-z0-9 ]", "", item.lower()).split()[-1].rstrip("s")


for way in listed(AT_A_STORE) * 4:
    text, said = fill(way)
    action, page = ask(text)
    if unquote_plus(shopping.base_for(shopping.name_of(said["s"]))).lower() not in page or last_word(said["q"]) not in page:
        failed.append((text, action))
for way in listed(ANYWHERE) * 4:
    text, said = fill(way)
    action, page = ask(text)
    if "google.com/search" not in page or last_word(said["q"]) not in page:
        failed.append((text, action))
for ways, needed in ((RESTAURANT, "."), (FOOD, "google.com"), (PLACES, "google.com"), (ABOUT_A_STORE, "."), (TRAVEL, ".")):
    for way in listed(ways) * 4:
        text, _ = fill(way)
        action, page = ask(text)
        if needed not in page or "tradingview" in page:
            failed.append((text, action))
for conversation in CONVERSATIONS:
    for number, (text, words) in enumerate(conversation):
        action, page = ask(text, fresh=not number)
        if not all(word in page for word in words):
            failed.append((text, action))
for text in listed(FOR_CLAUDE):
    if ask(text)[0]:
        failed.append((text, ask(text)[0]))
for text in listed(STILL_FOR_CLAUDE):
    ask("Search Walmart for paper towels")
    if ask(text, fresh=False)[0]:
        failed.append((text, "opened something"))
for text, got in failed:
    print("FAILED", repr(text), "->", got)
print(f"{checked} phrases checked, {len(failed)} wrong")
raise SystemExit(bool(failed))
