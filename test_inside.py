"""Checks inside.py: "go to my profile", "start a post that says...", "show me next week", on the sites that have them. Run: python3 test_inside.py"""

import sys
import tempfile
from pathlib import Path

import commands
import controls
import lessons
import inside
import safari

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = commands.CAN_CONTROL = True
lessons.FILE = Path(tempfile.mkdtemp()) / "my_lessons.json"
checked = wrong = 0
LINKEDIN, GITHUB, REPO, MAIL, NEWS = "https://www.linkedin.com/feed/", "https://github.com/", "https://github.com/octocat/hello-world", "https://mail.google.com/mail/u/0/#inbox", "https://www.cnbc.com/2026/12/29/stock-market-today-live-updates.html"
FOREX, GCAL, YAHOO, REDDIT, FACEBOOK, NETFLIX = "https://www.forexfactory.com/calendar", "https://calendar.google.com/calendar/u/0/r/week", "https://finance.yahoo.com/", "https://www.reddit.com/", "https://www.facebook.com/", "https://www.netflix.com/browse"

SHOP, STAY, SCHOOL = "https://www.golfgalaxy.com/", "https://www.airbnb.com/", "https://www.coursera.org/"


def check(name, passed, saw=""):
    global checked, wrong
    checked += 1
    if not passed:
        wrong += 1
        print(f"WRONG  {name}   saw: {saw}")


def ask(said, page="", app="com.apple.Safari"):
    commands.LAST.clear()
    commands.LAST.update({key: None for key in ("symbol", "site", "query")})
    controls.FRONT.update(app=app, page=page, title="")
    return commands.parse(said)


L, G, F, C = "https://www.linkedin.com", "https://github.com", "https://www.forexfactory.com", "https://calendar.google.com/calendar/u/0/r"
HERE = {  # {what's up: {where it goes: what you'd say}}
    LINKEDIN: {
        L + "/in/me/": ["Go to my profile", "Open my profile", "My profile", "Take me to my profile page", "Show me my profile", "Pull up my profile", "Can you go to my profile?"], L + "/in/me/recent-activity/all/": ["Go to my posts", "Show me my posts", "Show me my recent posts", "Pull up my activity", "Let me see my old posts"],
        L + "/analytics/creator/content/": ["Show me my analytics", "Go to my analytics", "Check my post analytics", "How are my posts doing?", "How many views does my post have?", "Show me my impressions", "How many impressions did my last post get?", "How's my post doing?", "Check the stats on my post", "How is my latest post doing?"],
        L + "/analytics/profile-views/": ["Who viewed my profile?", "Who's viewed my profile?", "See who looked at my profile", "Show me who's been looking at my profile", "Show me my profile views", "Who's been checking out my profile?"],
        L + "/messaging/": ["Go to my messages", "Open my messages", "Check my messages", "Check my DMs", "Show me my messages"], L + "/notifications/": ["Go to my notifications", "Check my notifications", "Open notifications", "Show me my notifications", "Notifications"],
        L + "/mynetwork/": ["Go to my network", "Open my network"], L + "/mynetwork/invitation-manager/": ["See who sent me requests", "Show me my connection requests", "Check my invitations", "Who wants to connect with me?", "Go to my invites", "Any new connection requests?"], L + "/mynetwork/invite-connect/connections/": ["Show me my connections", "Go to my connections"],
        L + "/jobs/": ["Go to jobs", "Open the jobs page", "Go to the jobs tab", "Show me jobs"], L + "/my-items/saved-posts/": ["Show me my saved posts", "Go to the posts I saved"], L + "/my-items/saved-jobs/": ["Show me my saved jobs", "Go to the jobs I've saved"], L + "/feed/": ["Go back to the feed", "Go to my feed", "Go to the home page", "Back to my feed"], L + "/dashboard/": ["Go to my dashboard"],
        L + "/feed/?shareActive=true": ["Start a post", "Write a new post", "Make a post", "Create a post", "Write a post", "New post", "Start a new post", "I want to write a post", "Let me make a new post"],
        L + "/feed/?shareActive=true&text=We+hit+3%2C000+views": ["Start a post that says we hit 3,000 views", "Write a post saying we hit 3,000 views"],
        L + "/jobs/search/?keywords=finance+internship&location=Denver": ["Show me finance internships in Denver", "Find finance internships in Denver", "Look for finance internships in Denver", "Search for finance internships in Denver", "Are there any finance internships in Denver?"], L + "/jobs/search/?keywords=wealth+management": ["Find me wealth management jobs", "Show me wealth management jobs", "Look up wealth management positions"],
        L + "/jobs/search/?keywords=remote+analyst": ["Show me remote analyst jobs", "Find remote analyst roles"],
    },
    GITHUB: {
        G + "/repos": ["Go to my repos", "Show me my repositories", "Open my repos"], G + "/issues": ["Go to my issues"], G + "/pulls": ["Show me my pull requests", "Go to my PRs"], G + "/notifications": ["Check my notifications", "Go to notifications"], G + "/stars": ["Show me my stars", "Go to my starred repos"], G + "/trending": ["What's trending?", "Show me what's trending", "Go to trending"],
        G + "/new": ["Make a new repo", "Create a new repository", "Start a new repo"], G + "/settings/profile": ["Go to settings", "Go to my settings", "Open my profile settings"],
    },
    REPO: {
        REPO + "/issues": ["Go to the issues", "Show me the issues", "Are there any issues?", "Open issues"], REPO + "/pulls": ["Go to pull requests", "Show me the pull requests", "Any pull requests?"], REPO + "/actions": ["Go to actions", "Show me the tests", "Did the tests pass?", "Check the actions", "How are the checks doing?"], REPO + "/graphs/traffic": ["Show me the traffic", "How many people have looked at it?", "Go to traffic", "How many views does it have?"],
        REPO + "/stargazers": ["Who starred it?", "Show me the stars", "Show me who starred it"], REPO + "/commits": ["Show me the commits", "Go to the commit history"], REPO + "/releases": ["Go to releases"], REPO + "/settings": ["Go to the settings", "Open the repo settings"], REPO: ["Go to the readme", "Go back to the code", "Back to the main page"], REPO + "/forks": ["Show me the forks"], REPO + "/pulse": ["Go to insights"],
        G + "/repos": ["Go to my repos", "Show me my repos"],
    },
    FOREX: {
        F + "/calendar?day=tomorrow": ["Go to tomorrow", "Show me tomorrow", "What's coming out tomorrow?", "What's on the calendar tomorrow?", "Any news tomorrow?", "Show me tomorrow's news"], F + "/calendar?day=today": ["Show me today", "What's coming out today?", "Any red folder news today?", "Go to today", "What news is there today?", "What's on the calendar today?"],
        F + "/calendar?week=next": ["Show me next week", "Go to next week", "What's coming out next week?", "Next week"], F + "/calendar?week=this": ["Show me this week", "What's coming out this week?", "Go back to this week", "Any big news this week?"], F + "/calendar?week=last": ["Go to last week", "Show me last week"], F + "/calendar?month=next": ["Show me next month"],
        F + "/news": ["Go to the news section", "Go to news"], F + "/forums": ["Go to the forums"],
    },
    GCAL: {"https://calendar.google.com/calendar/render?action=TEMPLATE": ["Make a new event", "Create an event", "New event"], C + "/settings": ["Go to the calendar settings"]},
    YAHOO: {"https://finance.yahoo.com/portfolios/": ["Go to my portfolio", "Open my watchlist"], "https://finance.yahoo.com/markets/stocks/gainers/": ["Show me the top gainers", "What are the biggest gainers?"], "https://finance.yahoo.com/markets/stocks/losers/": ["Show me the losers", "Biggest losers"], "https://finance.yahoo.com/markets/stocks/most-active/": ["Show me the most active stocks", "What's most active?"],
        "https://finance.yahoo.com/calendar/earnings": ["Go to the earnings calendar", "Show me the earnings calendar"]},
    REDDIT: {"https://www.reddit.com/user/me/saved/": ["Go to my saved posts", "Show me what I saved"], "https://www.reddit.com/user/me/": ["Go to my profile"], "https://www.reddit.com/r/popular/": ["Go to popular", "What's popular?"], "https://www.reddit.com/submit": ["Make a post", "Start a new post"], "https://www.reddit.com/notifications": ["Check my notifications"]},
    FACEBOOK: {"https://www.facebook.com/marketplace/": ["Go to marketplace", "Open marketplace"], "https://www.facebook.com/me": ["Go to my profile"], "https://www.facebook.com/friends/requests": ["Show me my friend requests"], "https://www.facebook.com/notifications": ["Check my notifications"]},
    NETFLIX: {"https://www.netflix.com/browse/my-list": ["Go to my list", "Show me my list", "What's on my list?"], "https://www.netflix.com/latest": ["What's new?", "Show me what's new", "Go to new and popular"]},
}
for page, there in HERE.items():
    for address, phrases in there.items():
        for said in phrases:
            did = ask(said, page)
            check(f"{page[8:30]} > {said}", did == ("url", address), did)

FROM_ANYWHERE = {  # naming the site works wherever you are
    L + "/in/me/": ["Go to my LinkedIn profile", "Open my LinkedIn profile", "Pull up my profile on LinkedIn"], L + "/notifications/": ["Go to my LinkedIn notifications", "Check my notifications on LinkedIn", "Check LinkedIn notifications"], L + "/messaging/": ["Open my LinkedIn messages", "Check my LinkedIn inbox", "Go to my messages on LinkedIn"],
    L + "/analytics/creator/content/": ["Show me my LinkedIn analytics", "How's my LinkedIn post doing?", "Check the stats on my LinkedIn post"], L + "/analytics/profile-views/": ["Who viewed my LinkedIn profile?", "See who looked at my LinkedIn"], L + "/feed/?shareActive=true": ["Start a LinkedIn post", "Write a new post on LinkedIn", "Start a post on LinkedIn", "Make a new LinkedIn post"],
    L + "/feed/?shareActive=true&text=Shannon+is+live+on+GitHub": ["Start a LinkedIn post that says Shannon is live on GitHub", "Post Shannon is live on GitHub to LinkedIn", "Write a post on LinkedIn saying Shannon is live on GitHub"], L + "/jobs/search/?keywords=finance+internship&location=Denver": ["Find finance internships in Denver on LinkedIn", "Search LinkedIn for finance internships in Denver", "Show me finance internships in Denver on LinkedIn"],
    "https://www.indeed.com/jobs?q=analyst&l=New+York": ["Search Indeed for analyst jobs in New York", "Find analyst jobs in New York on Indeed"], G + "/repos": ["Go to my GitHub repos", "Show me my repos on GitHub"], G + "/notifications": ["Check my GitHub notifications"], F + "/calendar?week=next": ["Go to next week on Forex Factory", "Show me next week on Forex Factory"], F + "/calendar?day=tomorrow": ["What's on Forex Factory tomorrow?"],
    "https://www.netflix.com/browse/my-list": ["Go to my Netflix list", "Open my list on Netflix"], "https://www.reddit.com/user/me/saved/": ["Show me my saved posts on Reddit"], "https://www.facebook.com/marketplace/": ["Go to Facebook Marketplace"], "https://www.instagram.com/direct/inbox/": ["Go to my Instagram messages", "Check my Instagram DMs", "Open my DMs on Instagram"], "https://x.com/notifications": ["Check my Twitter notifications"], "https://x.com/i/bookmarks": ["Go to my Twitter bookmarks"],
    "https://drive.google.com/drive/recent": ["Show me my recent files in Google Drive", "Go to recent on Google Drive"], "https://drive.google.com/drive/shared-with-me": ["Go to shared with me in Google Drive", "What's been shared with me on Google Drive?"],
}
for page in (NEWS, MAIL, ""):
    for address, phrases in FROM_ANYWHERE.items():
        for said in phrases:
            did = ask(said, page, "com.apple.Safari" if page else "com.apple.finder")
            check(f"from {page[8:24] or 'Finder'} > {said}", did == ("url", address), did)

# said some other way: what has to be said for it to be that is said
for page, there in {
    LINKEDIN: {L + "/notifications/": ["Do I have any notifications?", "What notifications do I have?"], L + "/analytics/profile-views/": ["Has anybody looked at my profile?", "How many people viewed my profile?", "Anyone check out my profile lately?"], L + "/analytics/creator/content/": ["Is my post getting any views?", "How's that post I made doing?", "Check how my posts are doing"], L + "/mynetwork/invitation-manager/": ["Did anyone send me a connection request?", "Do I have any connection requests?"],
        L + "/feed/?shareActive=true": ["Let's make a post", "Start writing a post"], L + "/my-items/saved-posts/": ["Where are the posts I saved?"], L + "/jobs/search/?keywords=summer+finance+internship": ["Look for a summer finance internship"], L + "/jobs/search/?keywords=finance&location=New+York": ["What finance jobs are there in New York?", "Any finance jobs in New York?"]},
    REPO: {REPO + "/actions": ["Did it pass?", "How'd the tests go?", "Check if the build passed"], REPO + "/graphs/traffic": ["How much traffic is it getting?", "Is anybody looking at my repo?", "How many visitors has it had?"], REPO + "/stargazers": ["Did anyone star it?", "How many stars do I have?"], REPO + "/issues": ["Does it have any open issues?", "Check for issues"], REPO: ["Back to the repo"]},
    GITHUB: {G + "/repos": ["Where are my repos?"]}, FOREX: {F + "/calendar?day=tomorrow": ["What do we have tomorrow?", "Show tomorrow's calendar"], F + "/calendar?week=next": ["What about next week?", "Skip to next week"], F + "/calendar?day=today": ["What's left today?"]},
    YAHOO: {"https://finance.yahoo.com/markets/stocks/gainers/": ["What's up the most today?", "Which stocks are up the most?"], "https://finance.yahoo.com/markets/stocks/losers/": ["What's down the most today?"]}, NEWS: {L + "/messaging/": ["Go on LinkedIn and check my messages"], L + "/in/me/": ["Open LinkedIn and go to my profile"], L + "/analytics/creator/content/": ["See how my LinkedIn post is doing"], L + "/analytics/profile-views/": ["Go see who viewed my LinkedIn"]},
}.items():
    for address, phrases in there.items():
        for said in phrases:
            did = ask(said, page)
            check(f"{page[8:30]} > {said}", did == ("url", address), did)
# a second round of other ways, and the ones that were taken for something else
for page, there in {
    LINKEDIN + "?r=3": {L + "/in/me/": ["Swing by my profile"], L + "/analytics/creator/content/": ["What's my post at?", "How many people reacted to my post?", "Is my post doing good?"], L + "/analytics/profile-views/": ["Who looked me up?", "Show me who viewed me"], L + "/jobs/search/?keywords=internship&location=Miami": ["What internships are there in Miami?", "Find me an internship in Miami"]},
    REPO + "?r=3": {REPO + "/actions": ["Are we green?"]}, "https://www.cnn.com/": {"https://www.google.com/search?q=internship+in+Charlotte&udm=8": ["Find me an internship in Charlotte"]},
    LINKEDIN: {L + "/analytics/profile-views/": ["How many profile views do I have?", "Am I getting any profile views?"], L + "/analytics/creator/content/": ["Is anyone seeing my posts?", "How's my post?"], L + "/feed/?shareActive=true": ["Gimme a new post", "I want to share something", "Time to post something"], L + "/jobs/": ["Take me to the job section", "Let's look at jobs"],
        L + "/jobs/search/?keywords=remote+finance": ["Remote finance jobs"], L + "/jobs/search/?keywords=wealth+management+internship&location=Savannah": ["See if there are any wealth management internships near Savannah", "Wealth management internships in Savannah"], L + "/jobs/search/?keywords=internship&location=Raleigh": ["Show me what internships are in Raleigh", "Internships in Raleigh"]},
    REPO: {REPO + "/actions": ["What's the build status?", "Did my last push pass?"], REPO + "/commits": ["What did I change last?", "Show me the last commits"]},
    FOREX: {F + "/calendar?day=tomorrow": ["What's tomorrow looking like?", "Flip to tomorrow"], F + "/calendar?week=next": ["Move it to next week"]},
    YAHOO: {"https://finance.yahoo.com/markets/stocks/gainers/": ["Show me what's up big today", "Show me what's up today"], "https://finance.yahoo.com/markets/stocks/losers/": ["What's getting crushed today?", "Show me what's down today"]},
    NETFLIX: {"https://www.netflix.com/browse/my-list": ["What have I got on my list?", "Pull up the shows I saved"]},
    NEWS: {L + "/analytics/creator/content/": ["How's my LinkedIn post?"], "https://www.google.com/search?q=finance+internships+near+Savannah&udm=8": ["Find finance internships near Savannah", "Are there any finance internships near Savannah?", "Finance internships near Savannah"], "https://www.google.com/search?q=jobs+near+me&udm=8": ["Jobs near me", "Find jobs near me"], "https://www.google.com/search?q=remote+analyst+jobs&udm=8": ["Find remote analyst jobs", "Look up remote analyst jobs"],
        "https://www.google.com/search?q=wealth+management+jobs+in+Atlanta&udm=8": ["Search for wealth management jobs in Atlanta", "What wealth management jobs are there in Atlanta?"]},
}.items():
    for address, phrases in there.items():
        for said in phrases:
            did = ask(said, page)
            check(f"{page[8:30]} > {said}", did == ("url", address), did)
did = ask("Go to the trips I have coming up", STAY)
check("the trips I have coming up", did == ("mine", ("trips", "Go to the trips I have coming up")), did)
for said in ("What jobs would I be good at?", "How do I get a job in finance?", "I need a job", "Great job", "How was work?", "Steve Jobs", "Who was Steve Jobs?", "Do a better job", "What's my job?", "Are there any roles you'd recommend?", "Help me find a job"):
    did = ask(said, NEWS)
    check(f"not looking for jobs: {said}", not did or "udm=8" not in str(did[1]), did)
did = ask("Find finance internships near Savannah", "", "com.anthropic.claudefordesktop")
check("typed to Claude, it's for Claude", not did, did)

for said in ("How do I get more views on my posts?", "Why isn't my post getting any views?", "What should I post next?", "Is my profile good enough for recruiters?", "Tell me how to get more connections", "Rewrite my post so it gets more likes", "What do people think of my profile?", "Accept all my connection requests", "Send him a connection request", "Write a post about the 93% win rate", "How would you make my post better?", "What does my post need?", "Look at my post and tell me what's missing"):
    did = ask(said, LINKEDIN)
    check(f"for Claude: {said}", not did or "linkedin.com" not in str(did[1]), did)
# these have the words, and mean something else
for said, page in {"Set a notification for my meeting": LINKEDIN, "Send me a notification an hour before my next event": LINKEDIN, "Design a pop-up notification for a phone app": LINKEDIN, "What is my name saved as?": LINKEDIN, "Was there any progress on my vacation request?": LINKEDIN, "I do not have any special requests": LINKEDIN, "Hey can you do something for me": LINKEDIN, "Write a letter to persuade the reader to do something": LINKEDIN,
                   "Create a 12-bar blues pattern in the key of A": LINKEDIN, "How many likes did I get on my cake post on YouTube?": LINKEDIN, "Name three government positions in the United States": LINKEDIN, "Suggest three careers in the medical field": LINKEDIN, "Put milk on my list": NETFLIX, "Is there a reminder for my meeting on my list?": NETFLIX, "What are the things I wanted to remember?": NETFLIX, "Buy everything on my list": NETFLIX,
                   "What are the main differences between top-down and bottom-up design?": YAHOO, "Which country has the most active volcanoes?": YAHOO, "What's up? How are you today?": YAHOO, "Name one job in the medical field": NEWS, "Show me my lists": STAY}.items():
    did = ask(said, page)
    check(f"the words are there, but no: {said}", not did or did[0] not in ("url", "mine") or did[0] == "url" and not any(place in did[1] for place in ("linkedin.com", "netflix.com", "finance.yahoo", "udm=8")), did)
for said in ("Are there any issues with this code?", "Is there an issue in the way it hears?", "Why did the tests fail?", "Fix the failing tests", "What does this project do?", "How does it work?", "Is this project any good?", "Star this", "How many lines of code is it?"):
    did = ask(said, REPO)
    check(f"for Claude: {said}", not did or "octocat" not in str(did[1]), did)
CHART = "https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21"
for said, day in {"What's coming out tomorrow?": "day=tomorrow", "What news is there this week?": "week=this", "What data comes out tomorrow?": "day=tomorrow", "Any releases tomorrow?": "day=tomorrow", "What's on the calendar this week?": "week=this", "Anything on the calendar tomorrow?": "day=tomorrow", "What do we have coming out next week?": "week=next"}.items():
    did = ask(said, CHART)
    check(f"on a chart: {said}", did == ("url", F + "/calendar?" + day), did)
for said in ("Show me today", "Go back to this week", "What about next week?", "What's it look like tomorrow?", "How did it do today?", "Show me this week"):
    did = ask(said, CHART)
    check(f"on a chart, that's about the chart: {said}", not did or "forexfactory" not in str(did[1]), did)
for said in ("What should I trade today?", "What am I doing tomorrow?", "Remind me tomorrow", "What's the weather tomorrow?", "How did I do last week?", "Is tomorrow a good day to trade?", "Which one matters most today?"):
    did = ask(said, FOREX)
    check(f"not the calendar: {said}", not did or "forexfactory" not in str(did[1]), did)

# what isn't a part of the site that's up
for said in ("Write a post about Shannon for LinkedIn", "Write me a LinkedIn post about my internship", "Post that on LinkedIn", "Rewrite my post", "What should I post?", "Is my profile any good?", "Fix my LinkedIn headline", "Help me with my LinkedIn profile", "How do I get more connections?", "Message him about the job", "Apply to this job", "Accept the request", "Delete my last post", "Connect with him", "Like this post",
        "Write a message to Sam on LinkedIn", "What do you think of my LinkedIn profile?", "Draft a post saying thanks to everyone and make it sound professional", "What jobs would I be good at?", "How do I find a job in finance?"):
    did = ask(said, LINKEDIN)
    check(f"for Claude, or somebody else: {said}", not did or "linkedin.com" not in str(did[1]), did)
# what other people say to an assistant, with LinkedIn up: none of it is about LinkedIn
for said in ("What are the different roles in marketing?", "What are the benefits of taking risks at work?", "Are there any accidents on my way to work?", "Is there any traffic on my way to work?", "Find emails about hours from work", "Are there any later openings?", "Great job", "Great job, thanks!", "I need to get home", "I would like to go home", "Take me home", "Home please", "My home please", "Check my inbox", "Open settings",
        "Open my settings", "Show me my contacts", "Show me my events", "Please create a new tweet", "Write a tweet", "Create a post that says something nice about your friend", "Find the salary of a given job in a given city", "Is there any good news?", "What is the job market like?", "Find me a better job", "How was work?"):
    did = ask(said, LINKEDIN)
    check(f"with LinkedIn up, but not about it: {said}", not did or "linkedin.com" not in str(did[1]), did)
for said, page in (("Show me my calendar", FOREX), ("Show me my trades", FOREX), ("Show me the market", FOREX), ("My list of ideas", NETFLIX), ("New list", NETFLIX), ("I need to get home", NETFLIX), ("What's the latest?", NETFLIX), ("How do I invest in the economy?", NEWS)):
    did = ask(said, page)
    check(f"not a page there: {said}", not did or did[0] != "url" or inside.host(did[1]) != inside.host(page), did)
for said, address in {"Post to Twitter that I'm doing well today": "https://x.com/intent/post?text=I%27m+doing+well+today", "Post on Twitter Shannon is live on GitHub": "https://x.com/intent/post?text=Shannon+is+live+on+GitHub", "Tweet Shannon is live on GitHub on Twitter": "https://x.com/intent/post?text=Shannon+is+live+on+GitHub", "Write a new tweet on Twitter": "https://x.com/intent/post", "Post to LinkedIn that Shannon is live on GitHub": L + "/feed/?shareActive=true&text=Shannon+is+live+on+GitHub",
        "Show me jobs in New York on LinkedIn": L + "/jobs/search/?keywords=&location=New+York", "Show me jobs in finance on LinkedIn": L + "/jobs/search/?keywords=finance", "Find internships in wealth management on LinkedIn": L + "/jobs/search/?keywords=wealth+management+internship", "Find me internships near me on LinkedIn": L + "/jobs/search/?keywords=internship"}.items():
    did = ask(said, NEWS)
    check(f"a post, or jobs: {said}", did == ("url", address), did)

# "go to my trips" on a site she has no list for: its own link with that name, or else Claude gets it
for page, phrases in {STAY: {"Go to my trips": "trips", "Open my trips": "trips", "Show me my bookings": "bookings", "Take me to my reservations": "reservations", "Pull up my account": "account", "Go to my wish list": "wish list"}, SCHOOL: {"Go to my courses": "courses", "Show me my grades": "grades", "Open my assignments": "assignments", "Go to my dashboard": "dashboard", "Can you go to my classes?": "classes", "Where are my courses?": "courses", "Open up my account page": "account", "What courses do I have?": "courses"},
        SHOP: {"Go to my cart": "cart", "Open my bag": "bag", "Show me my rewards": "rewards", "Go to my orders": "orders", "Check my points": "points", "Go to my gift cards": "gift cards"}}.items():
    for said, name in phrases.items():
        did = ask(said, page)
        check(f"{page[8:26]} > {said}", did == ("mine", (name, said)), did)
kept, commands.installed_apps = commands.installed_apps, lambda: {name.lower(): name for name in ("Tips", "Card", "Stocks", "Notes", "Calendar", "Photos", "Music", "Books", "Home", "Safari")}
for said, wanted in {"Go to my trips": ("mine", ("trips", "Go to my trips")), "Open my cart": ("mine", ("cart", "Open my cart")), "Show me my points": ("mine", ("points", "Show me my points")), "Open Tips": ("app", "Tips"), "Open my photos": ("app", "Photos"), "Go to my notes": ("app", "Notes")}.items():
    did = ask(said, STAY)
    check(f"with an app that sounds like it: {said}", did == wanted, did)
commands.installed_apps = kept
for said in ("Go to my trips", "Show me my grades", "Open my cart", "Go to my dashboard"):
    did = ask(said, "", "com.apple.finder")
    check(f"no page is up: {said}", not did or did[0] != "mine", did)
    did = ask(said, "", "com.anthropic.claudefordesktop")
    check(f"said to Claude: {said}", not did or did[0] != "mine", did)
for said, kind in {"Open my downloads": "folder", "Go to my settings": "app", "Check my messages": "app", "Check my inbox": "url"}.items():
    did = ask(said, STAY)
    check(f"your Mac's own, whatever's up: {said}", did and did[0] != "mine", did)
for said in ("Show me my mistakes", "Check my work", "Show me my options", "Look at my essay", "Check my math", "Show me my best trades"):
    did = ask(said, STAY)
    check(f"for Claude: {said}", not did or did[0] != "mine", did)

# which link on the page is yours
STORE = ["Skip to main content", "Women", "Add to cart", "Golf bags", "Bags", "Sign in or create an account", "Orders & Returns", "My Cart (2 items)", "Rewards", "Create an account", "Account", "Gift cards", "Empty cart"]
for name, link in {"cart": "My Cart (2 items)", "bag": "My Cart (2 items)", "account": "Account", "profile": "Account", "orders": "Orders & Returns", "rewards": "Rewards", "points": "Rewards", "gift cards": "Gift cards", "trips": None, "wish list": None, "grades": None}.items():
    found = inside.theirs(name, STORE)
    check(f"your {name} in a store", (None if found is None else STORE[found]) == link, found if found is None else STORE[found])
ONLY_ADDING = ["Add to cart", "Add to bag", "Remove from cart", "Create account", "Sign in", "Delete account", "Clear cart", "The best trips of 2026, and how to plan them"]
for name in ("cart", "bag", "account", "trips"):
    check(f"never something that changes it: {name}", inside.theirs(name, ONLY_ADDING) is None, inside.theirs(name, ONLY_ADDING))
for names, out in ((["Homes", "Log in or sign up", "Search"], True), (["Sign in", "Cart"], True), (["Sign In / Register"], True), (["Log in"], True), (["Hello, sign in Account & Lists"], True), (["Homes", "Pat Doe", "Log out"], False), (["How to sign in to your router", "Search"], False), (["Sign in to Windows 11: the fixes that work"], False), ([], False)):
    check(f"signed out: {names}", inside.signed_out(names) is out)
STUDENT = ["Dashboard", "My Courses", "Gradebook", "Homework 3 due Friday", "To do", "Calendar", "Inbox 4"]
for name, link in {"courses": "My Courses", "classes": "My Courses", "grades": "Gradebook", "dashboard": "Dashboard", "assignments": "To do"}.items():
    found = inside.theirs(name, STUDENT)
    check(f"your {name} at school", found is not None and STUDENT[found] == link, found if found is None else STUDENT[found])

for said in ("Go to my profile", "Start a post", "Check my notifications", "Go to my feed", "Go to jobs", "Show me next week", "Go to the issues", "What's trending?", "Go to my list", "Notifications", "Go to my dashboard", "Go to settings"):
    for page in (NEWS, MAIL, "https://www.tradingview.com/chart/?symbol=NVDA", "https://www.youtube.com/watch?v=aB3dE5gH7jK"):
        did = ask(said, page)
        check(f"no such site is up ({page[8:28]}) > {said}", not did or did[0] != "url" or not any(site in did[1] for site in ("linkedin.com", "github.com", "forexfactory", "netflix")), did)
for said in ("Go to my profile", "Start a post", "Check my notifications", "Go to jobs"):
    did = ask(said, "", "com.anthropic.claudefordesktop")
    check(f"typed to Claude: {said}", not did or "linkedin" not in str(did), did)
check("banks and brokers are left alone", all(not ask(said, "https://www.schwab.com/") or "schwab" not in str(ask(said, "https://www.schwab.com/")) for said in ("Go to my messages", "Go to my profile", "Check my notifications")))

# which tab: the one you're in when it's on that site, or one that's on a page there you can leave
tab = lambda address, current=False: {"window": "1", "index": "1", "current": current, "address": address, "title": ""}
feed, writing, news = tab(L + "/feed/", True), tab(L + "/sharing/compose", True), tab(NEWS, True)
check("the tab you're in", safari.tab_to_reuse(L + "/notifications/", [feed]) == (feed, L + "/notifications/"), safari.tab_to_reuse(L + "/notifications/", [feed]))
check("one that's open already", safari.tab_to_reuse(L + "/notifications/", [news, tab(L + "/feed/")]) == (tab(L + "/feed/"), L + "/notifications/"))
for left in (L + "/feed/foryou/", L + "/feed/", L + "/groups/", L + "/jobs-tracker/", L + "/jobs/search-results?keywords=finance", L + "/mypreferences/d/categories/account/", L + "/mynetwork/invitation-manager/received/", L + "/creator/grow/performance/"):
    check(f"nothing's lost by leaving {left[24:]}", safari.tab_to_reuse(L + "/notifications/", [tab(left)]) == (tab(left), L + "/notifications/"))
check("a post you're reading stays", safari.tab_to_reuse(L + "/notifications/", [tab(L + "/feed/update/urn:li:activity:7410000000000000000/")]) is None)
check("never one you're writing in", safari.tab_to_reuse(L + "/notifications/", [writing]) is None and safari.tab_to_reuse(L + "/notifications/", [news, tab(L + "/messaging/thread/2-abc/")]) is None)
check("a post gets a tab of its own", safari.tab_to_reuse(L + "/feed/?shareActive=true", [feed]) is None, safari.tab_to_reuse(L + "/feed/?shareActive=true", [feed]))
check("a repo's own pages stay in its tab", safari.tab_to_reuse(REPO + "/issues", [tab(REPO, True)]) == (tab(REPO, True), REPO + "/issues"))
check("another repo's tab is left alone", safari.tab_to_reuse(REPO + "/issues", [tab("https://github.com/someone/else/edit/main/README.md", True)]) is None)

print(f"{checked} checks on the parts of a site, {wrong} wrong")
sys.exit(bool(wrong))
