"""Works Safari's tabs: opens pages in the tab you already have, switches and closes tabs, and clicks links on the page.

Shannon reads Safari's list of tabs and the page's own source. It never types into a web page to do this: on TradingView,
Shift+B and Shift+S place orders. Clicking a link opens its address, the same as if you had followed it.
"""

import re
import time
from difflib import SequenceMatcher
from urllib.parse import parse_qs, urlparse

import buttons
import commands
import links
import mac
import outings
import inside
import picking
import price_watch
import scripts
import spots
import spotify
import tabs as tab_list
import tells
from hud import tell

KEPT = globals()  # these survive when Shannon picks up new versions of its files

def on_site(address, site):
    """True when an address is on that site: "x.com" is x.com and mobile.x.com, but not netflix.com. "google.com" isn't Gmail, and "google.com/maps" is only the maps."""
    parts, (host, _, path) = links.urlsplit(address.lower()), site.lower().partition("/")
    there = re.sub(r"^www\.", "", parts.hostname or "")
    return (there == host or there.endswith(f".{host}") and host != "google.com") and (parts.path.lstrip("/") + ("?" + parts.query if parts.query else "")).startswith(path)


def shows(tab, looks):
    """True when a tab is one of those: a site, or words in its name or its address."""
    for look in looks:
        if re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/.*)?", look, re.I):
            if on_site(tab["address"], look):
                return True
        elif re.search(r"[=%/+]", look) and look.lower() in tab["address"].lower() or re.search(rf"(?<![a-z0-9]){re.escape(look)}(?![a-z])", tab["address"], re.I):
            return True
        if re.search(rf"(?<!\w){re.escape(look)}(?!\w)", tab["title"], re.I):
            return True
    return False


def close_tabs(needle, limit, name):
    """Closes matching Safari tabs. Closes nothing if there are more of them than you said."""
    tabs = read_tabs()
    if tabs is None:
        tell("I couldn't see your tabs. If your Mac asks, let Terminal control Safari.")
        return False
    found = [tab for tab in tabs if shows(tab, [needle] + ([name] if name and name not in commands.SITES else []))] if needle else [tab for tab in tabs if tab["current"]][:1]
    if not found:
        tell(f"No {name} tabs are open.")
    elif limit and len(found) > limit:
        tell(f"Found {len(found)} {name} tabs, so I didn't close any. Say how many, or say \"close all the {name} tabs\".")
    elif close_these(found, quiet=True):
        tell(f"Closed {len(found)} {name} tab{'' if len(found) == 1 else 's'}." if needle else "Closed that tab.")
        return True
    return False


CLOSE_THESE = """
on run argv
    set howMany to 0
    set total to count of argv
    repeat with k from 1 to total by 3
        set theWindow to (item k of argv) as integer
        set theTab to (item (k + 1) of argv) as integer
        set expected to item (k + 2) of argv
        tell application "Safari"
            try
                set pageAddress to URL of tab theTab of window id theWindow
                if pageAddress is missing value then set pageAddress to ""
                if pageAddress is expected then
                    close tab theTab of window id theWindow
                    set howMany to howMany + 1
                end if
            end try
        end tell
    end repeat
    return "closed " & howMany
end run
"""  # the ones furthest right go first, so the numbers of the others stay the same


def close_these(tabs, quiet=False):
    """Closes exactly these tabs, and only if they still show what they did."""
    tabs = sorted(tabs, key=lambda tab: (tab["window"], -int(tab["index"])))
    worked, said, complaint = mac.run(CLOSE_THESE, *(part for tab in tabs for part in (tab["window"], tab["index"], tab["address"])))
    done = int(said.strip().rpartition(" ")[2] or 0) if worked and said.strip().startswith("closed") else 0
    if not worked:
        tell(f"I couldn't close it. If your Mac asks, let Terminal control Safari. ({complaint})")
    elif quiet:
        pass
    elif done == 1 and len(tabs) == 1:
        tell(f"Closed {tab_list.called(tabs[0]['address'], tabs[0]['title'])[0]}")
    elif done:
        tell(f"Closed {done} tabs.")
    return done > 0


KINDS = {  # what makes a tab a shopping tab
    "shopping": ("amazon.com", "walmart.com", "target.com", "ebay.com", "etsy.com", "bestbuy.com", "costco.com", "samsclub.com", "homedepot.com", "lowes.com", "wayfair.com", "ikea.com", "westelm.com", "potterybarn.com", "crateandbarrel.com", "nordstrom.com", "macys.com", "kohls.com", "nike.com", "adidas.com",
                 "lululemon.com", "gap.com", "jcrew.com", "patagonia.com", "rei.com", "dickssportinggoods.com", "pgatoursuperstore.com", "golfgalaxy.com", "titleist.com", "callawaygolf.com", "taylormadegolf.com", "stockx.com", "goat.com", "temu.com", "shein.com", "aliexpress.com", "sephora.com", "ulta.com",
                 "chewy.com", "petsmart.com", "publix.com", "kroger.com", "instacart.com", "facebook.com/marketplace", "craigslist.org", "offerup.com", "poshmark.com", "mercari.com", "depop.com", "apple.com/shop", "google.com/shopping", "udm=28"),
    "news": ("cnn.com", "foxnews.com", "nytimes.com", "wsj.com", "washingtonpost.com", "bbc.com", "bbc.co.uk", "reuters.com", "apnews.com", "cnbc.com", "bloomberg.com", "npr.org", "usatoday.com", "politico.com", "axios.com", "theguardian.com", "nypost.com", "news.google.com", "news.yahoo.com", "abcnews.go.com",
             "cbsnews.com", "nbcnews.com", "msnbc.com", "marketwatch.com", "businessinsider.com", "barrons.com", "ft.com", "thehill.com", "newsweek.com", "time.com", "theatlantic.com", "forbes.com"),
    "social": ("facebook.com", "instagram.com", "x.com", "twitter.com", "tiktok.com", "reddit.com", "linkedin.com", "snapchat.com", "threads.net", "threads.com", "pinterest.com", "discord.com", "bsky.app", "tumblr.com"),
    "video": ("youtube.com", "netflix.com", "hulu.com", "disneyplus.com", "max.com", "primevideo.com", "peacocktv.com", "paramountplus.com", "tv.apple.com", "twitch.tv", "vimeo.com", "tiktok.com"),
    "market": ("tradingview.com", "finviz.com", "finance.yahoo.com", "stocktwits.com", "investing.com", "barchart.com", "stockanalysis.com", "seekingalpha.com", "morningstar.com", "koyfin.com", "marketwatch.com", "unusualwhales.com", "optionstrat.com", "google.com/finance"),
    "music": ("open.spotify.com", "music.apple.com", "music.youtube.com", "soundcloud.com", "pandora.com", "bandcamp.com", "tidal.com"),
}


def is_a(tab, kind):
    """Whether this tab is a shopping tab, a news tab and so on, by the site it's on."""
    address = re.sub(r"^https?://(?:www\.|m\.)?", "", tab["address"].lower())
    host = address.partition("/")[0]
    return any(host == site or host.endswith("." + site) or "/" in site and address.startswith(site) or "=" in site and site in address for site in KINDS[kind]) or kind == "news" and bool(re.search(r"\bnews\b", tab["title"], re.I)) and not is_a(tab, "video")


def close_some(how, what):
    """Closes tabs by their place ("first", "last", "numbers", "right", "left"), by what's in them ("each"), or all "but" some."""
    tabs = read_tabs()
    current = next((tab for tab in tabs or [] if tab["current"]), None)
    if not current:
        if tabs is not None:
            tell("I don't see any tabs open.")
        return False
    row = [tab for tab in tabs if tab["window"] == current["window"]]
    spot = row.index(current)
    if how in ("first", "last"):
        found = row[:what] if how == "first" else row[-what:]
        if len(found) < what or len(found) == len(row) > 1:
            tell(f"You have {len(row)} tab{'' if len(row) == 1 else 's'} open, so I left them.")
            return False
    elif how == "numbers":
        found = [row[number - 1] for number in what if 0 < number <= len(row)]
        if len(found) < len(what):
            tell(f"You have {len(row)} tab{'' if len(row) == 1 else 's'} open, so I left them.")
            return False
    elif how in ("right", "left"):
        side = row[spot + 1 :] if how == "right" else row[:spot][::-1]
        found = side[:1] if what else side
    elif how == "playing":  # the one with sound
        found = [one[0] for one in tab_list.with_sound(tabs) or [] if not one[1]]
        if len(found) > 1 and not what:
            tell(f"{len(found)} of them are playing: {tab_list.in_a_row([tab_list.name_of(tab) for tab in found])}. Say which one to close.")
            return False
        if not found:
            tell("None of your tabs is making a sound.")
            return False
    elif how == "listed":  # by the numbers on the list she showed you
        if max(what) > len(tab_list.LISTED["tabs"]):
            tell(f"There are only {len(tab_list.LISTED['tabs'])} on the list, so I left them.")
            return False
        found = [tab for tab in tab_list.still_there(what, tabs) if tab]
        if not found:
            tell("That's closed already.")
            return False
    elif how == "kind":
        found = [tab for tab in tabs if is_a(tab, what)]
        if not found:
            tell(f"I don't see any {what} tabs open.")
            return False
    elif how == "but":
        keep = [tab for tab in row if shows(tab, what)]
        if not keep:
            tell("I don't see the one to keep, so I didn't close anything.")
            return False
        found = [tab for tab in row if tab not in keep]
        if found and current in found:
            go_to(keep[0])
    else:  # one for each thing you named
        found = []
        for looks in what:
            these = [tab for tab in tabs if shows(tab, looks)]
            these = [current] if current in these else these
            if len(these) > 1:
                tell(f"Found {len(these)} of those, so I didn't close any. Say which one, like \u201cclose the first one\u201d, or go to it and say \u201cclose this tab\u201d.")
                return False
            found += [tab for tab in these if tab not in found]
    if not found:
        tell("I don't see that one open." if how == "each" else "There's nothing there to close.")
        return False
    return close_these(found)


def close_if_there(words):
    """Closes the tab with all of these words in its name. None, without saying anything, when there isn't one."""
    found = [tab for tab in read_tabs() or [] if has_words(tab, words)]
    current = next((tab for tab in found if tab["current"]), None)
    if not found:
        return None
    if len(found) > 1 and not current:
        tell(f"Found {len(found)} of those, so I didn't close any. Go to the one you mean and say \u201cclose this tab\u201d.")
        return False
    return close_these([current or found[0]])


LIST_TABS = """
on run
    set sep to character id 9
    set newLine to character id 10
    set output to ""
    if application "Safari" is not running then return ""
    tell application "Safari"
        set windowIDs to id of every window
        repeat with oneID in windowIDs
            try
                set thisID to contents of oneID
                set w to window id thisID
                set currentIndex to index of current tab of w
                repeat with i from 1 to (count of tabs of w)
                    set pageAddress to URL of tab i of w
                    if pageAddress is missing value then set pageAddress to ""
                    set pageTitle to name of tab i of w
                    if pageTitle is missing value then set pageTitle to ""
                    set output to output & thisID & sep & i & sep & (i is currentIndex) & sep & pageAddress & sep & pageTitle & newLine
                end repeat
            end try
        end repeat
    end tell
    return output
end run
"""
ALL_AT_ONCE = """
on run
    set sep to character id 9
    set newLine to character id 10
    set output to ""
    if application "Safari" is not running then return ""
    tell application "Safari"
        set windowIDs to id of every window
        repeat with oneID in windowIDs
            try
                set thisID to contents of oneID
                set currentIndex to index of current tab of window id thisID
                set theAddresses to URL of every tab of window id thisID
                set theTitles to name of every tab of window id thisID
                repeat with i from 1 to (count of theAddresses)
                    set pageAddress to item i of theAddresses
                    if pageAddress is missing value then set pageAddress to ""
                    set pageTitle to item i of theTitles
                    if pageTitle is missing value then set pageTitle to ""
                    set output to output & thisID & sep & i & sep & (i is currentIndex) & sep & pageAddress & sep & pageTitle & newLine
                end repeat
            end try
        end repeat
    end tell
    return output
end run
"""  # the same list from a handful of questions, however many tabs there are. Used once the self-check has seen it give the same answer here
GO_IN_TAB = """
on run argv
    set windowID to (item 1 of argv) as integer
    set i to (item 2 of argv) as integer
    set expected to item 3 of argv
    set newAddress to item 4 of argv
    tell application "Safari"
        set w to window id windowID
        if (URL of tab i of w) is not expected then return "moved"
        if newAddress is not "" then set URL of tab i of w to newAddress
        set current tab of w to tab i of w
        set index of w to 1
        activate
    end tell
    return "ok"
end run
"""
CHART_TAB = re.compile(r"^https?://(?:\w+\.)?tradingview\.com/chart/(?:(\w{8})/)?(?:[?#].*)?$")


def without_www(address):
    return re.sub(r"^https?://(?:www\.)?", "", address).rstrip("/")


def came_from(address, site):
    """True when this page was picked off a list on that site, so another search there can go in the same tab."""
    return any(without_www(after).split("&")[0] == without_www(address).split("&")[0] and without_www(before).split("/")[0] == site for before, after in TRAIL)


def tab_to_reuse(page, tabs, exact=False):
    """Finds an open tab for this page. Returns (tab, the address to load there), or None for a new tab.

    An empty address means the tab already shows it, so just bring it forward.
    """
    tabs = sorted(tabs, key=lambda t: not t["current"])  # the ones you're looking at come first
    if page.startswith(commands.CHART_PAGE):
        for tab in tabs:
            match = CHART_TAB.match(tab["address"])
            if match and not price_watch.needs(tab, page):  # keep your saved layout: /chart/AbCd1234/
                layout = f"{commands.CHART_PAGE}{match[1]}/" if match[1] else commands.CHART_PAGE
                return tab, "" if page == commands.CHART_PAGE else page.replace(commands.CHART_PAGE, layout, 1)
        return None
    path = without_www(page.partition("?")[0])
    if inside.is_one(page):  # "check my notifications": in the tab you have there, unless you're in the middle of something in it
        return next(((tab, page) for tab in tabs if inside.host(tab["address"]) == inside.host(page) and (not inside.repo(page) or inside.repo(tab["address"]) == inside.repo(page)) and inside.can_leave(tab["address"])), None)
    if any(page in parts.values() for parts in commands.SECTIONS.values()):  # "the Shorts tab": stay on the site you're on
        for tab in tabs:
            if tab["current"] and without_www(tab["address"]).split("/")[0] == path.split("/")[0]:
                return tab, page
    for part in ("google.com/maps", "google.com/travel", "finance.yahoo.com/quote", "sec.gov/cgi-bin/browse-edgar", "forexfactory.com/calendar", "finviz.com/quote"):  # these rewrite their own address once they load
        if path.startswith(part):
            return next(((tab, page) for tab in tabs if without_www(tab["address"]).startswith(part)), None)
    if "?" in page and path in {without_www(base.partition("?")[0]) for base in commands.SITE_SEARCH.values()}:
        home = path.split("/")[0]
        for tab in tabs if exact else []:  # you said "in that tab", so use it even if it's on a video
            if without_www(tab["address"]).split("/")[0].split("?")[0] == home:
                return tab, page
        for tab in tabs:  # another search, or the site's front page. Never a video or a form you're in the middle of.
            if without_www(tab["address"].partition("?")[0]) in (path, home) or tab["current"] and came_from(tab["address"], home):
                return tab, page
        return None
    for base in commands.SITE_SEARCH.values():  # stores with addresses like homedepot.com/s/drills
        if base.endswith("/") and page.startswith(base):
            for tab in tabs:
                same_site = without_www(tab["address"]).split("/")[0] == without_www(base).split("/")[0]
                if tab["address"].startswith(base) or (exact and same_site) or tab["current"] and came_from(tab["address"], without_www(base).split("/")[0]):
                    return tab, page
            return None
    if page in commands.SITES.values() and "/" not in path and path != "google.com":
        for tab in tabs:
            if without_www(tab["address"]).split("/")[0] == path:
                return tab, ""
    return None


PAGE_SOURCE = """
on run argv
    tell application "Safari"
        return source of tab ((item 2 of argv) as integer) of window id ((item 1 of argv) as integer)
    end tell
end run
"""
PAGE_WORDS = """
on run argv
    tell application "Safari"
        return text of tab ((item 2 of argv) as integer) of window id ((item 1 of argv) as integer)
    end tell
end run
"""
TRAIL = KEPT.get("TRAIL", [])  # (page you were on, page you clicked to), so "go back" returns to the list
PRESSED = KEPT.get("PRESSED", [])  # (when, the page a button was pressed on), for the same reason
VISITED = KEPT.get("VISITED", [])  # addresses you've been on, newest last, so "go back" works


def read_tabs(quietly=False):
    """Every open Safari tab, front window first. None if the Mac won't let us look. quietly: Shannon's looking by itself, not for something you said."""
    worked, said, _ = mac.run(ALL_AT_ONCE if scripts.settings().get("tabs") == "all at once" else LIST_TABS)
    if not worked:
        if not quietly:
            tell("I can't see your Safari tabs. Let Terminal control Safari under Privacy & Security > Automation.")
        return None
    tabs = []
    for line in said.split("\n"):
        parts = line.split("\t", 4)
        if len(parts) == 5:
            tabs.append(dict(zip(("window", "index", "current", "address", "title"), parts), current=parts[2] == "true"))
    here = next((t["address"] for t in tabs if t["current"]), None) if not quietly else None
    if here and here not in VISITED[-1:]:
        VISITED.append(here)
        del VISITED[:-30]
    return tabs


def in_sight(tab):
    """Whether you can see any of that page: its tab is the one showing, and no other window covers all of it. None when the Mac won't say. Safari stops updating the others."""
    if not tab["current"]:
        return False
    try:
        from Quartz import CGWindowListCopyWindowInfo

        windows = CGWindowListCopyWindowInfo(1 | 16, 0) or []  # what's on the screen, front to back
        place = next((n for n, one in enumerate(windows) if str(one.get("kCGWindowNumber")) == str(tab["window"])), None)
        if place is None:  # minimized, or on another desktop
            return False
        boxes = [[float(one["kCGWindowBounds"][side]) for side in ("X", "Y", "Width", "Height")] for one in windows[: place + 1] if one.get("kCGWindowLayer") == 0 and one.get("kCGWindowAlpha", 1) >= 0.99]
        x, y, wide, high = [float(windows[place]["kCGWindowBounds"][side]) for side in ("X", "Y", "Width", "Height")]
        spots = [(x + wide * (across + 0.5) / 24, y + high * (down + 0.5) / 24) for across in range(24) for down in range(24)]
        covers = boxes[:-1]
        return any(not any(left <= spot[0] <= left + width and top <= spot[1] <= top + height for left, top, width, height in covers) for spot in spots)
    except Exception as error:
        print(f"I couldn't tell whether that page shows: {error}")
        return None


def go_to(tab, address=""):
    def went(at):
        return mac.run(GO_IN_TAB, tab["window"], tab["index"], at, address)[1].strip() == "ok"

    if went(tab["address"]):
        return True
    now = next((t["address"] for t in read_tabs(True) or [] if (t["window"], t["index"]) == (tab["window"], tab["index"])), "")
    return now != tab["address"] and links.host(now) == links.host(tab["address"]) and went(now)  # some sites, like Google Maps, rewrite their own address as they settle


def front_tab():
    return next((t for t in read_tabs() or [] if t["current"]), None)


def page_source(tab):
    worked, said, _ = mac.run(PAGE_SOURCE, tab["window"], tab["index"])
    return said if worked else ""


def page_words(tab):
    """The words on its page as they are now, whether or not you can see it."""
    worked, said, _ = mac.run(PAGE_WORDS, tab["window"], tab["index"])
    return said if worked else ""


FRAME = re.compile(r"\u00b7\s*(?P<n>\d+)?(?P<u>[smhDWM])?\s*\u00b7")  # "Micro E-mini Nasdaq-100 Index Futures \u00b7 5 \u00b7 CME"


def same_chart(tab):
    """The address that brings back the chart you're on, or "" when reloading does. Change the chart on the page and the address can still have the one it was opened with."""
    named = price_watch.IN_THE_NAME.match(tab["title"])
    if not CHART_TAB.match(tab["address"]) or not named:
        return ""
    asked = {key: found[0] for key, found in parse_qs(tab["address"].partition("?")[2]).items()}
    ticker, shown = named["s"], FRAME.search(page_words(tab))
    frame = ""
    if shown and (shown["n"] or shown["u"]):
        many, unit = int(shown["n"] or 1), shown["u"] or "m"
        frame = str(many * 60) if unit == "h" else str(many) if unit == "m" else f"{many}{unit}".replace("s", "S")
    elif (commands.LAST.get("symbol") or "").split(":")[-1] == ticker:  # the page doesn't say, so it's the one you asked for
        frame = commands.LAST.get("frame") or ""
    if asked.get("symbol", "").split(":")[-1] == ticker and (not frame or frame == asked.get("interval", frame)):
        return ""
    known = commands.one_market(re.sub(r"\d?!$", "", ticker)) or ticker
    page = commands.chart_url(known if known.split(":")[-1] == ticker else ticker, frame)
    return page.replace(commands.CHART_PAGE, tab["address"].partition("?")[0], 1)


def in_view(tab, whole=False):
    """The links you can see in Safari right now, or [] if the Mac won't say. whole: the ones you'd have to scroll to as well."""
    try:
        place = mac.front()
        if place["name"] != "Safari" or not place["pid"] or not buttons.allowed():
            return []
        return links.in_view(tab["address"], buttons.links_in_view(buttons.program(place["pid"], "Safari"), "/maps/search" in tab["address"], whole))
    except Exception as error:  # reading the page's own code still works
        print(f"I couldn't look at the links on the screen: {error}")
        return []


def scrolled_down():
    try:
        place = mac.front()
        return bool(place["name"] == "Safari" and place["pid"] and buttons.allowed() and buttons.scrolled(buttons.program(place["pid"], "Safari")))
    except Exception:
        return False


def read_page(tab):
    """The links on the page in front of you. If you've moved around inside the site since it opened, it goes by what's on the screen, or loads the page again."""
    only_links = []
    for attempt in range(9):
        source = page_source(tab)
        if source and (links.up_to_date(tab["address"], source) or attempt > 5):  # by then it has loaded again
            on_page = links.on_page(tab["address"], source)
            if any(link.kind != "link" for link in on_page):
                return on_page
            only_links = on_page or only_links
            on_screen = in_view(tab, True)  # some stores only fill their shelves in once the page is open
            if any(link.kind != "link" for link in on_screen):
                return on_screen
            if only_links and attempt >= (8 if picking.a_list(tab["address"]) else 0):
                return only_links
        if not only_links:
            if attempt == 1:
                on_screen = in_view(tab)
                if any(link.kind != "link" for link in on_screen):
                    return on_screen
            if attempt == 2 and not go_to(tab, tab["address"]):
                break
        time.sleep(0.5)
    return only_links



INSTEAD = {}  # {"action": what it came to in the end}, for "directions to the second one"


def click(said, number, kind, skip=0, where=""):
    """Follows a link on the page you're looking at, by its place in the list or by the words in it. Then tries the buttons."""
    import screen  # it needs this file too

    tab = front_tab()
    if not tab or not tab["address"].startswith("http"):
        if said:
            return screen.press((said, ""))
        tell("Open a page in Safari first, then tell me what to click.")
        return False
    if links.hands_off(tab["address"]):
        tell("I don't click on trading or banking sites. That one's yours.")
        return False
    if said and buttons.risky(said, "Safari", tab["address"]):
        tell(f"\"{said}\" is yours to press.")
        return False
    if said and not screen.in_safari():  # you're in another app, so it's probably a button there
        pressed = screen.press((said, ""), quiet=True)
        if pressed is not None:
            return pressed
    places = "google." in links.host(tab["address"]) and "/maps/search" in tab["address"]
    on_page = in_view(tab) if places or number and scrolled_down() else []  # "the first one" is the first one you can see
    choice = links.pick(on_page, said, number, kind, skip)
    if not choice:
        on_page = read_page(tab)
        choice = links.pick(on_page, said, number, kind, skip)
    if not choice and said:  # some pages only fill in once they're open
        choice = links.pick(in_view(tab), said, number, kind, skip)
    if choice and links.hands_off(choice.address):
        tell("That goes to a trading or banking site, so I'll leave it to you.")
        return False
    if choice and where.startswith("directions"):
        INSTEAD["action"] = "url", picking.way_to(choice.address, choice.title, where[11:])
        return open_page(INSTEAD["action"][1])
    if choice:
        picking.picked(("click", ("", number or links.place_of(on_page, choice), choice.kind)), tab["address"], choice.address)
    if choice and where == "new tab":
        return open_page(choice.address, new_tab=True)
    if choice and go_to(tab, choice.address):
        name = choice.title.partition(" \u00b7 ")[0] if places else choice.title
        because = places and said.startswith("best ") and spots.why(choice.title, said[5:])
        tell(f"Opening {name[:80]}" + (f": {because}" if because else ""))
        TRAIL.append((tab["address"], choice.address))
        del TRAIL[:-20]
        VISITED.append(choice.address)
        return True
    whose = said and not choice and re.match(r"(?:from|by) (?=\S)", said)
    if whose and "youtube.com" not in tab["address"]:
        tell(f"I don't see one {said} here." + (" I can see: " + "; ".join(link.title[:45] for link in on_page if link.kind == "result")[:240] if any(link.kind == "result" for link in on_page) else ""), 7)
        return False
    if said and not choice:
        pressed = screen.press((said, ""), quiet=links.host(tab["address"]).endswith("youtube.com"))
        if pressed is not None:
            return pressed
        tell("I don't see that one here, so I'm searching YouTube for it.")
        return open_page(commands.search_site("youtube", re.sub(r"^(?:by|from) ", "", said)))
    if screen.blocked():
        return False
    listed = [link for link in on_page if link.kind != "link"] or on_page
    tell("I couldn't find that on this page." + (" I can see: " + "; ".join(link.title[:45] for link in listed[:5]) if listed else ""))
    return False


AT_MOST = 6  # tabs opened at once


def click_each(how_many, kind=""):
    """Opens the first few links in tabs of their own: "open the first three". The page they came from stays where it is."""
    tab = front_tab()
    if not tab or not tab["address"].startswith("http"):
        tell("Open a page in Safari first, then tell me which ones.")
        return False
    if links.hands_off(tab["address"]):
        tell("I don't click on trading or banking sites. That one's yours.")
        return False
    chosen = []
    for look in ([in_view] if scrolled_down() else []) + [read_page]:
        on_page = look(tab)
        picked = [links.pick(on_page, "", number, kind) for number in range(1, min(how_many, AT_MOST) + 1)]
        chosen = [link for link in {link.address: link for link in picked if link}.values() if not links.hands_off(link.address)]
        if chosen:
            break
    if not chosen:
        tell("I couldn't find those on this page.")
        return False
    tell(f"Opening {len(chosen)} tab{'s' if len(chosen) > 1 else ''}: " + "; ".join(link.title[:40] for link in chosen))
    done = [scripts.command(["open", "-a", "Safari", link.address], capture_output=True).returncode == 0 for link in chosen]
    VISITED.extend(link.address for link in chosen)
    return all(done)


def go_back():
    """After a click, "go back" returns to the page you clicked from."""
    tab = front_tab() if TRAIL or PRESSED else None
    if not tab:
        return False
    for before, after in reversed(TRAIL):
        if without_www(tab["address"]).split("&")[0] == without_www(after).split("&")[0]:
            TRAIL.remove((before, after))
            return go_to(tab, before)
    if PRESSED and time.time() - PRESSED[-1][0] < 15 * 60 and tab["address"] not in ("", PRESSED[-1][1]):  # a button brought you here
        PRESSED.pop()
        return go_to(tab) and mac.press("[", "command")
    return False


def closest_title(look, tabs):
    """Matches long or misheard names: "NASA Series 65 practice test" finds "Free NASAA Series 65 Practice Test"."""
    said = [w for w in commands.norm(look).split() if w not in ("the", "a", "an", "of", "for", "and", "tab", "page")]
    best, choice = 0, None
    for tab in tabs:
        title = commands.norm(tab["title"]).split()
        hits = sum(any(w == t or (len(w) > 3 and SequenceMatcher(None, w, t).ratio() >= 0.8) for t in title) for w in said)
        if said and hits / len(said) > best:
            best, choice = hits / len(said), tab
    return choice if best >= 0.6 else None


def pick_tab(how, looks, tabs, visited):
    """Chooses the tab you asked for, or None."""
    current = next((t for t in tabs if t["current"]), None)
    if not current:
        return None
    row = [t for t in tabs if t["window"] == current["window"]]
    spot = row.index(current)
    if how in ("next", "previous"):
        return row[(spot + (1 if how == "next" else -1)) % len(row)] if len(row) > 1 else None
    if how.isdigit():
        return row[int(how) - 1] if int(how) <= len(row) else None
    if how == "end":
        return row[-1]
    if how.startswith("over:"):  # "go two tabs over"
        return row[max(0, min(len(row) - 1, spot + int(how[5:])))]
    others = [t for t in tabs if t is not current]
    if how == "back":
        for address in reversed(visited):
            for tab in others:
                if tab["address"] == address:
                    return tab
        return others[0] if len(others) == 1 else None
    matches = lambda tab, look: shows(tab, [look])
    if how.startswith("find:"):  # "the second YouTube tab"
        found = [t for t in tabs if any(matches(t, look) for look in looks)]
        number = int(how[5:])
        return found[number - 1] if number <= len(found) else None
    found = next((t for look in looks for t in others + [current] if matches(t, look)), None)
    if not found and looks:
        found = closest_title(looks[-1], others + [current])
    if found and how.startswith("beside:"):  # "the tab next to IonQ"
        row = [t for t in tabs if t["window"] == found["window"]]
        spot = row.index(found)
        right, left = row[spot + 1 : spot + 2], row[max(spot - 1, 0) : spot]
        return next(iter(right + left if how.endswith("right") else left + right), None)
    return found


def has_words(tab, words):
    names = commands.norm(tab["title"]).split() + re.split(r"[^a-z0-9]+", without_www(tab["address"]).lower())
    return all(any(word == name or len(word) > 4 and len(name) > 3 and (name.startswith(word.rstrip("s")) or SequenceMatcher(None, word, name).ratio() >= 0.88) for name in names) for word in words)


def open_if_there(words, elsewhere=False):
    """Goes to the tab with all of these words in its name. False, without saying anything, when there isn't one. elsewhere: the one you're on doesn't count."""
    tabs = [tab for tab in read_tabs() or [] if not (elsewhere and tab["current"])]
    found = next((tab for tab in sorted(tabs, key=lambda one: one["current"]) if has_words(tab, words)), None)
    if not found or not go_to(found):
        return False
    tell(f"Switched to {tab_list.called(found['address'], found['title'])[0]}")
    VISITED.append(found["address"])
    return True


def switch_tab(how, looks, page):
    """Goes to a tab that's already open. If it isn't there, opens the page instead."""
    if how == "back" and go_back():
        return True
    tabs = read_tabs()
    if tabs is None:
        return open_page(page, new_tab=True) if page else False
    if how in ("list", "count", "which", "where", "what"):
        return tab_list.show(how, tabs, looks) if tabs else tell("I don't see any tabs open.") or False
    if how in ("which plays", "to sound", "mute", "unmute"):
        return tab_list.sound(how, looks, page, tabs)
    if how == "listed":
        if looks[0] > len(tab_list.LISTED["tabs"]):
            tell(f"There are only {len(tab_list.LISTED['tabs'])} on the list.")
            return False
        tab = tab_list.still_there(looks, tabs)[0]
        if not tab:
            tell("That one's closed now.")
            return False
    else:
        tab = pick_tab(how, looks, tabs, VISITED)
    if tab and go_to(tab):
        tell(f"Switched to {tab_list.called(tab['address'], tab['title'])[0]}")
        VISITED.append(tab["address"])
        return True
    if page:
        return open_page(page, new_tab=True)
    if looks and how.startswith("find"):  # "click the Reviews tab" can be a tab on the page itself
        import screen

        if screen.in_safari() and screen.press((looks[0], "tab"), quiet=True):
            return True
    tell("I couldn't find that tab. You have: " + ", ".join(tab_list.called(tab["address"], tab["title"])[0][:40] for tab in tabs[:8]))
    return False


def back_to(page):
    """Back to the list you picked something from: its own tab if it's still there, or else the one you're in."""
    parts = links.urlsplit(page)
    about = lambda address: (links.host(address), links.urlsplit(address).path.rstrip("/"), commands.search_words(("url", address)))
    tabs = read_tabs() or []
    there = next((tab for tab in tabs if tab["address"] == page), None) or (next((tab for tab in tabs if about(tab["address"]) == about(page)), None) if parts.query else None)
    here = next((tab for tab in tabs if tab["current"]), None)
    if there:
        return there["current"] or go_to(there)
    if here and TRAIL and TRAIL[-1][0] == page and without_www(TRAIL[-1][1]).split("/")[0] == without_www(here["address"]).split("/")[0] and go_to(here) and mac.press("[", "command"):
        for _ in range(12):  # one page away, so Safari still has it the way it was
            time.sleep(0.12)
            now = front_tab()
            if now and about(now["address"]) == about(page):
                return True
            here = now or here
    return go_to(here, page) if here and not links.hands_off(here["address"]) else open_page(page)


def open_in_same_tab(page):
    """Uses a tab you already have open. Returns False if there isn't one."""
    tabs = read_tabs()
    if not tabs:
        return False
    reuse = tab_to_reuse(page, tabs, commands.EXACT_TAB)
    if not reuse:
        return False
    return go_to(*reuse)


def open_page(page, new_tab=False):
    """Opens a page in the tab you're already using for that site, or in a new one. Spotify's pages open in its app, if you have it."""
    if spotify.takes(page):
        return spotify.page(page)
    symbol = commands.PRICE_OF.pop(page, None)
    if symbol:  # "what's IonQ at?", and its chart is open somewhere
        import price_watch

        price = price_watch.off_a_tab(symbol)
        if price:
            return mac.speak(price)
        symbol = symbol if not new_tab else None
    note = commands.NOTES.pop(page, None)
    tell(note or (f"Opening {without_www(page)[:90]}" if page else "Opening Safari"))
    if page == commands.CHART_PAGE and not note:
        tell("Which chart? Hold the key and just say the name, like Nvidia or MCL.")
    page, button = outings.fares(page)
    before = looking_at() if button else ("", "")
    opened = bool(page) and not new_tab and open_in_same_tab(page) or scripts.command(["open", "-a", "Safari"] + ([page] if page else []), capture_output=True).returncode == 0
    if opened and button:  # "the cheapest flight to Denver"
        import screen

        wait_for_page(page, before, 8, lambda: bool(mac.HOLDING))
        screen.press_when_there((button, ""))
    elif opened and not new_tab and "google.com/maps/dir/" in page:
        import screen

        screen.the_way_there(page)
    elif opened and not new_tab and symbol:  # it had to be opened, so the price is in its name in a moment
        tells.price_when_up(symbol)
    elif opened and not new_tab:
        tells.then(page)
    return opened


def where_they_are(pages):
    """The tabs those charts are up in already, because you've just had her pull them up: "make them both the hourly" changes those. [] when they aren't all there."""
    what = lambda address: parse_qs(urlparse(address).query).get("symbol", [""])[0]
    asked = [what(page) for page in pages if page.startswith(commands.CHART_PAGE)]
    lately = {what(page) for when, page in commands.OPENED if time.time() - when < 1800 and page not in pages and page.startswith(commands.CHART_PAGE)}
    if len(asked) < 2 or len(asked) != len(pages) or len(set(asked)) < len(asked) or not set(asked) <= lately - {""}:
        return []
    tabs, found = read_tabs() or [], []
    for symbol in asked:
        found += [tab for tab in reversed(tabs) if tab["address"].startswith(commands.CHART_PAGE) and what(tab["address"]) == symbol][:1]
    return found if len(found) == len(asked) else []


def open_pages(pages):
    """Each one in a tab of its own."""
    there = where_they_are(pages)
    if there:
        tell("Changing both." if len(pages) == 2 else f"Changing all {len(pages)}.")
        return all([go_to(tab, page) for tab, page in zip(there, pages)])
    return all([open_page(page, new_tab=True) for page in pages])


def looking_at():
    """(address, source) of the page in front of you, to tell later whether a new one has arrived."""
    tab = front_tab()
    return (tab["address"], page_source(tab)) if tab else ("", "")


def wait_for_page(address, before, limit=9.0, enough=lambda: False, settle=0.4):
    """Gives a page time to open, so the next step doesn't act on the one you just left. enough() ends it early."""
    wanted, start, last = without_www(address), time.time(), None
    while time.time() - start < limit and not enough():
        tab = front_tab()
        here = without_www(tab["address"]) if tab else ""
        same = here.split("#")[0].split("&")[0] == wanted.split("#")[0].split("&")[0]
        moved = bool(tab) and tab["address"] != before[0] and here.split("/")[0] == wanted.split("/")[0]
        if here and (same or moved or tab["address"] != before[0] and time.time() - start > limit / 2):
            source = page_source(tab)
            new = source and (source != before[1] or without_www(before[0]) == here)
            if new and links.up_to_date(tab["address"], source) and ("</html" in source[-3000:].lower() or source == last):
                time.sleep(settle)
                return True
            last = source
        time.sleep(0.25)
    return False


DOES = {
    "url": open_page, "urls": open_pages, "back to": back_to, "tab": lambda what: switch_tab(*what), "close": lambda what: close_tabs(*what), "close tabs": lambda what: close_some(*what), "click": lambda what: click(*what), "click each": lambda what: click_each(*what),
}
