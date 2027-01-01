# Shannon

Hold a key, talk, let go. Shannon does it on your Mac, or sends it to Claude.

![Hold right Option and talk. Your Mac turns your voice into text. If Shannon knows how, it happens right away. Anything else, Claude answers on your screen.](docs/how-it-works.svg)

It's named after Claude Shannon, who worked out how to measure information.

- "Search YouTube for golf tips and play the first one"
- "Pull up a five minute chart of Nvidia and tell me what you think"
- "Put Safari on the left and Notes on the right"
- "Remind me at 5 to call Katie"
- "When MNQ hits 22,000, let me know and open CNBC"
- "Whenever I open Zoom, turn on do not disturb"
- "Look this up" (the words you've highlighted)
- "Play my liked songs" (in Spotify's own app, and you stay where you are)
- "Make the subject lunch on Friday, and in the message say I'm buying" (fills in the email you have open)
- "What time is it in Tokyo?" ... "What about London?"
- "No, I meant the hourly"

Tap the key twice and you don't have to hold it: say one thing after another, and each one happens as you pause.
Stop halfway and it asks for the rest: "Open the..." gets "Open what?". When it hears you wrong, say "no": it takes that back and lists what else you could have said, "two" picks one, and it knows that one from then on.

Say a few things in one breath, and each part knows about the one before it: "find flights to Denver and then look at hotels there", "pull up AMD, switch it to the weekly and screenshot it",
"sort by price, then open the cheapest one with four stars". If there's a part Shannon can't do, the whole thing usually goes to Claude, so you don't get half of it.

It follows along, too: "look up Scottie Scheffler", then "pictures of him", then "now on YouTube", then "the second one", then "the next one".

And talk the way you talk. "Bro pull up Nvidia and like put it on the hourly" and "um go back to my charts and then uh make it MNQ" do what they should.
Or "find coffee near me", "which one has the best reviews?", "take me there", and it reads you the answers off the map. "What time does Costco close?" gets you the time, not a page to look for it on.
With a video, something in a store, a recipe or an article up, ask what you'd ask a person: "how long is this?", "how much is it?", "what's the next step?", "who wrote this?".

On LinkedIn, GitHub, Forex Factory, Reddit and the other sites people live in, the short way is enough: "who viewed my profile?", "did the tests pass?", "what's coming out tomorrow?". "Start a post that says we hit 3,000 views" writes it out, and leaves posting it to you.

Watching a lesson on YouTube? "Skip to the part about interest rates" reads what's said in it and goes there. "Summarize this video" and "what did he say about bonds?" send Claude every word of it, with the times.
Ask "what did you just do?" or "why did you do that?" and it tells you.

Speech is turned into text on your own computer, so there's nothing to pay for beyond the Claude app you already use.
Things Shannon knows how to do happen right away. It starts working out what you said while you're still holding the key, so there's less to wait for
when you let go, and with several things in one go, the first one opens while you're still talking. Everything else goes to Claude, along with the page, the words you've highlighted
or a picture of your screen when that's what you asked about. Claude's answer comes back to the bottom of your screen, whatever app you're in, as long as some of Claude's window is in view or its extension is installed.

[WHAT_TO_SAY.md](WHAT_TO_SAY.md) has the full list, but you don't have to learn it. Say it your own way, or ask "what can I say here?" for a few things that work in the app or site you're in.

## Set it up

You need a Mac and the Claude desktop app. Open Terminal and paste this:

```
git clone https://github.com/Zazbaztrz/shannon ~/shannon && ~/shannon/"Start Shannon.command"
```

If your Mac offers to install its developer tools, say yes, wait until they're in, and paste it again. They come with the Python that Shannon needs
(3.9 or newer, but not 3.14 on a Mac with an Intel chip).

The first run installs a few libraries and downloads the speech model (about 500 MB). After that it works offline, apart from Claude and the web.
Next time, double-click `Start Shannon.command` in the `shannon` folder in your home folder. Or say "Shannon, start when I log in", and it's there whenever your Mac is.

The first time it starts, Shannon tries the speech model on your Mac's graphics chip and moves there if that's quicker. While you're at your Mac it runs a bit of silence through the model every few minutes, so the first thing you say after a break isn't slow. While you're away it does nothing.

When it's running, say "Shannon, finish setting up" and it does whatever is left. That includes a second speech model (a 480 MB download). On an M1 MacBook Air it has your words in about a third of a second, where the first one takes a whole one.
It has to prove itself on your Mac first: if it isn't quicker there, or gets things wrong, it isn't used. When it's unsure of a word, the two of them work it out together.

macOS asks for a few permissions, all for Terminal, in System Settings > Privacy & Security:

| Permission | What it's for |
|---|---|
| Microphone | hearing you |
| Input Monitoring | noticing the talk key |
| System & App Protection Override (Accessibility before macOS 27, Device Control and Data Access on 27.0 to 27.2) | typing, scrolling, pressing buttons |
| Automation: Safari, System Events, Notes, Reminders | tabs, windows, notes and reminders |
| Screen & System Audio Recording | only for "look at my screen" and screenshots |
| Contacts | only for "text Katie...", "email Katie" and "call mom" |

**On macOS 27.3 or newer**, your Mac doesn't ask about System & App Protection Override, so you add it yourself. Shannon opens the page the first time it starts:

1. Press + and add Terminal. It's in Applications > Utilities.
2. Choose Override System Protections (Apple's help page calls it Bypass System Protections). With Choose Apps, your Mac lets Shannon look but not type, so nothing would reach Claude.
3. Your Mac lists what that lets a program do, which is nearly everything, and asks for your password.

That's what any tool needs to type and press buttons for you, and it's worth thinking about before you say yes. All of Shannon's code is in this folder, and
"What it won't do" says where it stops. If you gave the permission before updating to 27.3, it carries over. Your Mac shows a small sign in the menu bar while it's in use.

Say "Shannon, run a checkup" to see what works and what's still switched off.

## Let Claude do things on your Mac too

Shannon knows a lot, but it doesn't know what Claude knows. Install its extension and Claude can use Shannon's hands: when you ask for
something Shannon has never heard of, Claude can look at the page, open things, press buttons and type until it's done.

1. Say "Shannon, finish setting up", or double-click `Shannon.mcpb` in this folder.
2. Press Install in Claude's window. Shannon tells you when it's connected, or what's left to do if it isn't.

If no Install window shows up, open Settings > Desktop app in Claude, press Manage next to Extensions, and drag `Shannon.mcpb` onto that page. "Advanced settings" there
has "Install Extension…" and "Install Unpacked Extension…" too. For the second one, pick the `extension` folder.

What Claude does for you once, Shannon remembers: the next time you ask for it the same way, it doesn't need Claude. "What have you learned?" tells you what,
and "forget everything you learned" clears it. It's a plain file, `my_lessons.json`, and it can only do what you could ask for out loud.

Claude may ask before it uses each part for the first time. You see every step at the bottom of your screen, and saying "stop" ends it.
Claude has to follow the same rules as your voice, listed under "What it won't do", and it can't get around them, because Shannon is the one doing it.

## Let your Mac's own model help with wordings it doesn't know

macOS 27 comes with a small language model that runs on your Mac, for free. When no rule covers how you put something, Shannon can ask it to say the same thing in plain words,
and then the usual rules decide. Apple asks you to agree to its terms once. Open Terminal and type `sudo fm license`. Shannon notices within a few minutes, and "Shannon, run a checkup" says how it's doing.
Without it, those go to Claude. It can't add a name or a number you didn't say, it can't close or quit anything unless you said so, and texts, emails, orders and trades never go through it.

## What stays on your computer

- Your voice. The speech model runs locally and nothing is recorded to a file, with one exception: after "Shannon, learn my voice", what you read out loud is kept in the `my_voice` folder. The last few things you said stay in memory, so it can listen again when you say "no", and they're gone once you've said a few more.
- `my_words.py` (your own names and sites), `my_shortcuts.json` (phrases you've taught it), `my_lessons.json` (what it picked up from Claude and from your corrections, and the charts, sites and apps you use most), `missed.txt` (what didn't work), `times.txt` (how long things took, never what you said), `my_voice_test.txt` (your scores, and what it misheard), `checkup.txt` and `my_speed.json`.

What's on your screen goes to Claude only when you ask about it, or when Claude looks while doing something you asked for.

A banking page, a trading account or a password manager is never sent to Claude, even if you ask.

## What it won't do

Shannon never buys, books, sends, posts or submits anything. It won't press Enter where that would send a message or place an order,
and it keeps its hands off trading, banking and checkout pages, Terminal and password managers.

## Make it yours

- "Shannon, when I say morning routine, open TradingView and Gmail"
- "Shannon, when I say price check something, search Amazon for it" ... then "price check AirPods"
- "Every weekday at 9:15, pull up MNQ", "when I open my laptop in the morning, open Gmail and my calendar", "remind me to stretch when I close Zoom"
- Put names it keeps mishearing, your own sites and your apps in `my_words.py`. Look at `vocab.py` for the format.

## How well it works

Measured with computer voices in American, British and other accents, some with background noise. Real voices are next.

| Test | Result |
|---|---|
| 125 everyday requests it hadn't been tried on, each said by 2 voices it hadn't heard | the right thing the first time for 236 of 250 (94%) |
| 135 more, typed | right for 117 (87%). 9 went to Claude when they didn't need to, and 9 did the wrong thing. It has since been taught those |
| "Open...", "go to..." and "pull up..." for 109 websites it hadn't been tried on, each said by 2 voices | the right site for 195 of 218 (89%) |
| 329 names of sites, apps, YouTube channels, podcasts, golf courses and money terms it had been taught, in voices it hadn't heard | right for 308 (94%). Before that it was 88% |
| 215 names of people, songs, shows, places, brands and dishes, each said by 2 voices it hadn't heard | right for 382 of 430 (89%). Before it knew names by ear it was 80% |
| 78 things said right after another one, typed: "newest ones", "who's his caddie?", "from Greenville", "make it 4" | right for 66 (85%). Before it followed along it was half. It has since been taught the rest |
| "Pull up a chart of..." for 260 S&P 500 companies picked at random | the right chart for 209 (80%). The speech model on its own spelled 141 of the names right (54%) |
| 400 requests it hadn't been tried on, most with two to four things in one sentence, typed | right for 48%. 38% went to Claude whole, and 13% did something wrong or left a part out. It has since been taught those |
| 500 more, worded the way people really talk ("bro pull up Nvidia and like put it on the hourly"), half of them said one after another, typed | right for 73%. 21% went to Claude, and 7% did something wrong. It has since been taught those |
| 200 of those 500, said out loud by voices it hadn't heard | the same as when they're typed for 164 (82%). After it was taught the words it missed, 181 (90%) in other new voices |
| 300 more after that, about places, apps and sites, worded the same way, typed | right for 87%. 8% went to Claude, and 5% did something wrong. It has since been taught those |
| 156 of those 300, said out loud by voices it hadn't heard | the same as when they're typed for 137 (88%) |
| 2,000 requests written for other assistants, typed: songs, weather, movies, restaurants, things by their name | about 70% right, 9% wrong, and the rest went to Claude |
| 553 messages people sent to chatbots | acted on 1 by mistake |

It has the most trouble with names that sound like something else (Sysco and Cisco) and with strong accents.

See how it does with yours: say "Shannon, test my voice". It puts 20 things on the screen for you to read out loud, keeps score, and remembers how you say
the names it gets wrong. Nothing opens while it's going on.

"Shannon, learn my voice" is the long one: about a hundred of the hardest things to say ([hard_list.txt](hard_list.txt)), as many as you feel like at a time.
Put your own people and places in `my_voice_list.txt`, one on each line. From then on, a name that sounds like one of them is spelled your way.

## How it works

| File | What it does |
|---|---|
| `voice.py` | the main loop. Start here |
| `talk_key.py`, `mic.py` | the key you hold, and the microphone. It uses the Mac's own when you're wearing AirPods, and mutes what's playing while you talk |
| `ears.py`, `quick.py` | speech to text with two models: a quick one that answers when it's sure, and a careful one. The guess that makes sense wins |
| `flow.py` | talking without holding the key |
| `asking.py` | asks you back when half of it is missing, or when it sounded like something else |
| `chip.py` | another way to use the graphics chip, through Apple's mlx library, for when the speech library can't |
| `commands.py` | works out what you want: a page, an app, something on your Mac, or Claude |
| `apps.py` | what you can ask of the app in front of you: "next sheet", "mute me", "list view" |
| `controls.py`, `shopping.py`, `outings.py` | the rules for your Mac, for stores and food, and for trips and nights out |
| `everyday.py` | doing something later, lists, calls, new documents, calendar events and what you were working on |
| `pages.py` | the page in front of you: YouTube's own pages, Gmail's folders, the next page of results, a part of the site |
| `routines.py` | what it does over and over, like "every weekday at 9:15, pull up MNQ" |
| `lessons.py` | what it learns from Claude, and from you when you correct it |
| `voice_test.py`, `hard_list.txt` | reading out loud: the voice test, and the hardest things to say |
| `quiz.py` | practice tests: picks the answer you name, reads you the question |
| `price_watch.py` | "let me know when MNQ hits 22,000", going by the price in the chart's tab |
| `spotify.py` | music in Spotify's own app: your liked songs, playlists and artists, skip, shuffle, repeat |
| `filling.py` | fills in an email or a post box by box: "make the subject stocks" |
| `stocks.py` | which stock is in front of you, and its options, earnings, news, financials and filings |
| `money.py` | money math: points and ticks on futures, position sizes, growth, loans, yields |
| `right_now.py` | questions with a live answer: the weather, scores, prices, when the market closes |
| `pointing.py` | what "this" and "that" are: the words you've highlighted, the page you're on, the last thing you looked up |
| `following.py` | "what about London?", "and Friday?", "make that 6": the last thing you said, with one part changed |
| `onward.py` | "same thing on Amazon", "three more times", "put it back", "how tall is he?": what goes on from the last thing |
| `spots.py` | answers about places, read off Google Maps: "what time do they close?", "do they have outdoor seating?", "which one has the best reviews?", "take me to the best one", "call them" (the last press is yours) |
| `videos.py` | the YouTube video that's up: "skip to the part about rates", "what are the chapters?", "loop this", "put it in 1080p", "watch this later", and what's said in it, for Claude |
| `inside.py` | the pages inside the sites you use: "check my notifications", "how's my post doing?", "go to the issues", "find internships near Boston", and "go to my trips" on any site |
| `tells.py` | you ask something that opens a page, and Shannon says what it says: "what's coming out tomorrow?", "how's the market doing?", "did the tests pass?", "how's my post doing?" |
| `econ.py` | the economic calendar: "any red folder news tomorrow?", "when's CPI?", "what did jobless claims come in at?" |
| `facts.py` | what the page in front of you says about itself: "how long is this video?", "how much is it?", "when would it get here?", "who wrote this?", and a recipe one step at a time |
| `tabs.py` | your open tabs as a numbered list, then "four" or "close 3 and 5". "Which tab is that sound coming from?", then "mute it" |
| `picking.py` | "the second one", "the one from Golf Digest", "the next one": picks out of what's on the page. "Directions to the first one", with places on a map |
| `aware.py` | "what did you just do?", "why did you do that?", "how often do you get it right?", "is Spotify open?" |
| `on_device.py` | asks the language model on your Mac (macOS 27) to put a request in plain words, and checks what comes back |
| `questions.py` | "ask her if she's coming" -> "Are you coming?", for texts |
| `plainly.py` | takes off what people say around a request: "hold on, do me a favor and..." |
| `map_view.py` | the map itself on Google Maps: closer, from above, traffic, street view |
| `misheard.py` | words the microphone gets wrong in one particular app: "make that bowl" in a document is "make that bold" |
| `wording.py` | the same request put another way: "I gotta call my mom, remind me at six", "if I make 22 an hour, how much is that a year" |
| `choices.py` | what else it could have been, when you say "no" or say the same thing again |
| `meaning.py`, `meanings.json` | understands ways of asking that no rule covers |
| `mac.py`, `safari.py`, `screen.py`, `buttons.py`, `links.py` | does it |
| `scripts.py` | talks to your apps without starting a program each time |
| `hands.py`, `extension/` | lets Claude do it: the rules and the private door on Shannon's side, and the extension for Claude's app |
| `replies.py`, `shortcuts.py`, `hud.py`, `checkup.py` | brings you Claude's answers, your own phrases, messages on the screen, the self-check |
| `vocab.py`, `companies.py`, `sounds.py`, `shop_names.py`, `people.py` | names of sites, markets, companies and what they make, stores, places, artists, players and shows, and how they get misheard |
| `names.py`, `known_names.py` | about 9,000 more names of people, places, shows, brands, teams and subjects, found by how they sound. The recording decides whether you said one of them |

Run any `test_*.py` to check it. They use a pretend Mac, so nothing on yours is touched.

Shannon is a personal project. Claude wrote the code. Zach decided what it should do, used it out loud and reported what broke. It isn't made by or connected to Anthropic, Apple or any of the sites it opens. The lists it's built on are in [CREDITS.md](CREDITS.md).

Shannon is free to use and change under the [MIT license](LICENSE).
