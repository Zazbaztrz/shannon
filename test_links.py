"""Checks clicking: reading the links on a page and choosing the right one. Run: python3 test_links.py"""

import json
import time
import types

import commands
import links

commands.CAN_CLOSE = commands.CAN_SWITCH = commands.CAN_CLICK = True


def video(number, title):
    return {"videoRenderer": {"videoId": number, "title": {"runs": [{"text": title}]}}}


def short(number, title):
    return {"shortsLockupViewModel": {"overlayMetadata": {"primaryText": {"content": title}}, "onTap": {"innertubeCommand": {"commandMetadata": {"webCommandMetadata": {"url": f"/shorts/{number}"}}}}}}


def card(number, title):
    return {"lockupViewModel": {"contentId": number, "contentType": "LOCKUP_CONTENT_TYPE_VIDEO", "metadata": {"lockupMetadataViewModel": {"title": {"content": title}}}}}


def page(contents, query="alex+warren+ordinary", watching=None):
    data = {"currentVideoEndpoint": {"watchEndpoint": {"videoId": watching}}, "contents": contents, "filters": [{"url": f"/results?search_query={query}&sp=EgIQAQ%253D%253D"}]}
    return f"<html><script>var ytInitialData = {json.dumps(data)};</script><script>var other = {{}};</script></html>"


RESULTS = "https://www.youtube.com/results?search_query=alex+warren+ordinary"
SEARCH = page([
    {"searchPyvRenderer": {"ads": [{"adSlotRenderer": {"content": video("AD000000000", "Sponsored: learn guitar fast")}}]}},
    {"channelRenderer": {"channelId": "UC1", "title": {"simpleText": "Alex Warren"}, "navigationEndpoint": {"commandMetadata": {"webCommandMetadata": {"url": "/@AlexWarren"}}}}},
    video("u2ah9tWTkmk", "Alex Warren - Ordinary (Official Video)"), video("yiEO-ikQ47Q", "Alex Warren - Ordinary (Lyrics)"),
    {"gridShelfViewModel": {"contents": [short("SH1", "Alex Warren Performs Ordinary"), short("SH2", "Ordinary lyrics")]}},
    video("RQorrnJIc2Q", "Alex Warren - Carry You Home (Official Wedding Video)"), video("w9LzO5xRh64", "Ordinary - Claire and the Crosby Family (Alex Warren Cover)"),
])
WATCH = page([{"videoOwnerRenderer": {"title": {"runs": [{"text": "Alex Warren"}]}, "navigationEndpoint": {"commandMetadata": {"webCommandMetadata": {"url": "/@AlexWarren"}}}}}, card("_LTyJ49uGOM", "Luke Combs & Alex Warren - Ordinary (Live)"), card("PP8IctW9aMw", "Teddy Swims - Lose Control")], watching="u2ah9tWTkmk")
W = "https://www.youtube.com/watch?v="
GOOGLE = "https://www.google.com/search?q=golf+slice"
GOOGLE_PAGE = """<a href="https://maps.google.com/x">Maps</a><a href="/search?q=golf&udm=2">Images</a><div>Sponsored</div><a href="https://www.google.com/aclk?sa=L&adurl=x"><h3>Buy Clubs Now</h3></a>
<a href="https://golf.com/fix-slice"><h3>How to Fix Your Slice for Good</h3><cite>golf.com</cite></a><a href="/url?q=https://www.pga.com/slice&amp;sa=U"><h3>5 Drills to Stop Slicing | PGA</h3></a><a href="https://support.google.com/x">Help</a>"""
SHOP = "https://www.amazon.com/s?k=golf+balls"
SHOP_PAGE = """<a href="/">Amazon</a><a href="/gp/cart/view.html">Cart</a><a href="/ap/signout">Sign Out</a><a href="/sspa/click?url=/dp/B00AD"><h2>Sponsored balls</h2></a>
<a href="/Titleist-Pro-V1/dp/B0TITLEIST"><h2>Titleist Pro V1 Golf Balls (One Dozen)</h2></a><a href="/Callaway-Supersoft/dp/B0CALLAWAY"><h2>Callaway Supersoft Golf Balls</h2></a><a href="/dp/B0TITLEIST/buy">Buy Now</a>"""
NEWS = "https://www.example.com/news"
NEWS_PAGE = """<script>var a = '<a href="/fake">Fake</a>';</script><a href="#top">Skip</a><a href="javascript:void(0)">Menu</a><h2><a href="/story-1">Fed holds rates steady</a></h2><a href="/story-2"><h3>Denver flooding closes roads</h3></a><a href="/about">About us</a><a href="/logout">Log out</a>"""
PLAIN = "https://www.example.org/"
PLAIN_PAGE = """<p>See <a href="/one">the first part</a> and <a href="/two">the second part</a>.</p>"""

# page, what's on it, what you'd say -> where it goes (None: it should find nothing)
CLICKS = [
    (RESULTS, SEARCH, "Click on the first video and play it.", W + "u2ah9tWTkmk"),
    (RESULTS, SEARCH, "Click on Alex Warden ordinary official video and play it", W + "u2ah9tWTkmk"),
    (RESULTS, SEARCH, "Play the second video", W + "yiEO-ikQ47Q"), (RESULTS, SEARCH, "Click the last video", W + "w9LzO5xRh64"), (RESULTS, SEARCH, "Click on number three", W + "RQorrnJIc2Q"),
    (RESULTS, SEARCH, "Click on the first short", "https://www.youtube.com/shorts/SH1"), (RESULTS, SEARCH, "Click on this profile picture", "https://www.youtube.com/@AlexWarren"),
    (RESULTS, SEARCH, "Click on carry you home", W + "RQorrnJIc2Q"), (RESULTS, SEARCH, "Click on the lyrics one", W + "yiEO-ikQ47Q"), (RESULTS, SEARCH, "Click on the Crosby family cover", W + "w9LzO5xRh64"),
    (RESULTS, SEARCH, "Click on the tenth video", None), (RESULTS, SEARCH, "Click on Taylor Swift Fortnight", None),
    (W + "u2ah9tWTkmk", WATCH, "Play the next video", W + "_LTyJ49uGOM"), (W + "u2ah9tWTkmk", WATCH, "Go to his channel", "https://www.youtube.com/@AlexWarren"), (W + "u2ah9tWTkmk", WATCH, "Click on Teddy Swims", W + "PP8IctW9aMw"),
    (GOOGLE, GOOGLE_PAGE, "Click the first result", "https://golf.com/fix-slice"), (GOOGLE, GOOGLE_PAGE, "Open the second link", "https://www.pga.com/slice"), (GOOGLE, GOOGLE_PAGE, "Click the first link", "https://golf.com/fix-slice"), (GOOGLE, GOOGLE_PAGE, "Click on the last link", "https://www.pga.com/slice"), (SHOP, SHOP_PAGE, "Click the first link", "https://www.amazon.com/Titleist-Pro-V1/dp/B0TITLEIST"), (NEWS, NEWS_PAGE, "Click the second link", "https://www.example.com/story-2"), (PLAIN, PLAIN_PAGE, "Click the second link", "https://www.example.org/two"), (GOOGLE, GOOGLE_PAGE, "Click the second result", "https://www.pga.com/slice"), (GOOGLE, GOOGLE_PAGE, "Click on how to fix your slice", "https://golf.com/fix-slice"),
    (SHOP, SHOP_PAGE, "Click the first one", "https://www.amazon.com/Titleist-Pro-V1/dp/B0TITLEIST"), (SHOP, SHOP_PAGE, "Click on the Callaway Supersoft", "https://www.amazon.com/Callaway-Supersoft/dp/B0CALLAWAY"), (SHOP, SHOP_PAGE, "Click on buy now", None), (SHOP, SHOP_PAGE, "Click on sign out", None),
    (NEWS, NEWS_PAGE, "Click the first article", "https://www.example.com/story-1"), (NEWS, NEWS_PAGE, "Click on Denver flooding", "https://www.example.com/story-2"), (NEWS, NEWS_PAGE, "Click on About us", "https://www.example.com/about"), (NEWS, NEWS_PAGE, "Click on log out", None),
]
SECTIONS = {
    "Go to the Shorts tab on YouTube under Home": "https://www.youtube.com/shorts", "Go to the Shorts tab": "https://www.youtube.com/shorts", "Open YouTube Shorts": "https://www.youtube.com/shorts", "Go to YouTube Shorts": "https://www.youtube.com/shorts",
    "Click on Shorts": "https://www.youtube.com/shorts", "Go to my YouTube history": "https://www.youtube.com/feed/history", "Open my YouTube subscriptions": "https://www.youtube.com/feed/subscriptions", "Go to Watch Later on YouTube": "https://www.youtube.com/playlist?list=WL",
}
CLAUDE = """Click on the link you sent
Click on the blue button in my app
Click send
Press enter
Click it
Select the second option
Choose the first option
Go with the first one
Pick the first one
Click the search bar and type golf swings
How do I click on a link in Python
Why does the first video not play
The first video was better
What was the first one again
Write a caption for the first video
Show me the first option
Go to the first one""".split("\n")


def main():
    checked = wrong = 0

    def check(ok, message):
        nonlocal checked, wrong
        checked += 1
        if not ok:
            wrong += 1
            print("FAILED", message)

    for address, source, text, wanted in CLICKS:
        commands.LAST.clear()
        commands.OPENED[:] = [(time.time(), address)]
        action = commands.parse(commands.fix_words(text))
        found = links.pick(links.on_page(address, source), *action[1]) if action and action[0] == "click" else action
        found = found.address if isinstance(found, links.Link) else found
        check(found == wanted, (text, found, wanted))
        check(links.up_to_date(address, source), ("up to date", address))
    # every product has several links: its picture, its name, how many reviews, its price. That's one thing, not four
    shelf = links.on_page(SHOP, """<a href="/Sticks-One/dp/B0AAAAAAA1/ref=sr_1_5?dib=x"><img alt=""></a><a href="/Sticks-One/dp/B0AAAAAAA1/ref=sr_1_5?dib=x&amp;k=2"><span>4.6</span></a><a href="/Sticks-One/dp/B0AAAAAAA1/ref=sr_1_5?dib=x"><h2>SuperStroke Alignment Sticks</h2></a>
        <a href="/Sticks-One/dp/B0AAAAAAA1/ref=sr_1_5?dib=x&amp;th=1#customerReviews">(886)</a><a href="/Sticks-One/dp/B0AAAAAAA1/ref=sr_1_5?dib=y">$12.99</a><a href="/Rods/dp/B0BBBBBBB2/ref=sr_1_6?dib=z"><h2>Fiberglass Rods, 2 Pack</h2></a><a href="/Rods/dp/B0BBBBBBB2/ref=sr_1_6?dib=z#customerReviews">(12)</a><a href="/Mats/dp/B0CCCCCCC3/ref=sr_1_7"><h2>Putting Mat</h2></a>""")
    for number, wanted in ((1, "SuperStroke Alignment Sticks"), (2, "Fiberglass Rods, 2 Pack"), (3, "Putting Mat"), (4, None)):
        found = links.pick(shelf, "", number, "")
        check((found and found.title) == wanted, ("one product, several links", number, found))
    rated = links.on_page("https://www.bestbuy.com/site/searchpage.jsp?st=headphones", """<a href="/product/jvc-headphones/J7GH/sku/6595662"><img alt="JVC Headphones"></a><a href="/product/jvc-headphones/J7GH/sku/6595662">JVC Over the Ear Headphones - Black</a>
        <a href="/product/jvc-headphones/J7GH/sku/6595662#tabbed-customerreviews">Rating 4.4 out of 5 stars with 96 reviews 4.4 (96 reviews)</a><a href="/product/sony-wh/K8/sku/1">Sony WH-1000XM6 Wireless Headphones</a><a href="/product/sony-wh/K8/sku/1#tabbed-customerreviews">Rating 4.7 out of 5 stars with 2,113 reviews 4.7 (2,113 reviews)</a>""")
    for number, title, address in ((1, "JVC Over the Ear Headphones - Black", "sku/6595662"), (2, "Sony WH-1000XM6 Wireless Headphones", "sku/1")):
        found = links.pick(rated, "", number, "")
        check(found and found.title == title and found.address.endswith(address), ("its name, not its stars", number, found))
    # a front page where the headlines are only links
    front = links.on_page("https://www.cnbc.com/", """<a href="/markets/">Markets</a><a href="/pro/">PRO</a><a href="/2026/12/29/fed-holds-rates-steady-again.html"><img alt="a picture"></a><a href="/2026/12/29/fed-holds-rates-steady-again.html">Fed holds rates steady again</a><a href="/2026/12/29/nvidia-has-a-new-chip.html">Nvidia has a new chip and it's fast</a>
        <a href="/id/100727362/">Latest Market News</a><a href="/video/2026/12/29/oil-climbs-as-supply-tightens.html">Oil climbs as supply tightens</a><a href="/about-us-and-what-we-do/">About</a><a href="/terms-of-service-and-privacy/">Terms of Service and Privacy</a>""")
    for number, wanted in ((1, "Fed holds rates steady again"), (2, "Nvidia has a new chip and it's fast"), (3, "Oil climbs as supply tightens"), (4, None)):
        found = links.pick(front, "", number, "result")
        check((found and found.title) == wanted, ("a front page", number, found))
    # a store's filters aren't what it sells
    drills = links.on_page("https://www.homedepot.com/b/Tools-Hand-Tools-Measuring-Tools-Tape-Measures/N-5yc1vZc256", """<a href="/b/Tools-Hand-Tools-Measuring-Tools-Tape-Measures/16-ft/N-5yc1vZc256Z1z1zh23">Tape Length (ft.): 16 ft</a><a href="/b/Tools-Hand-Tools-Measuring-Tools-Tape-Measures/DEWALT/N-5yc1vZc256Z4j2">DEWALT tape measures on sale</a>
        <a href="/c/ab/best-tape-measures-for-your-next-project/9ba683603be9fa5395fab">Best Tape Measures for Your Project</a><a href="/p/DEWALT-Tough-25-ft-Tape/312345678">DEWALT Tough 25 ft. Tape Measure Opens in a new window or tab</a><a href="/p/Stanley-FatMax-16-ft/312345679">Stanley FatMax 16 ft. Tape Measure</a>""")
    for number, wanted in ((1, "DEWALT Tough 25 ft. Tape Measure"), (2, "Stanley FatMax 16 ft. Tape Measure"), (3, None)):
        found = links.pick(drills, "", number, "result")
        check((found and found.title) == wanted, ("what it sells", number, found))
    # whose it is, when its headline doesn't say
    several = links.on_page(GOOGLE, """<a href="https://www.golfdigest.com/story/lag"><h3>Seven drills that fix three-putts</h3></a><a href="https://www.reddit.com/r/golf/1"><h3>What drills actually work?</h3></a><a href="https://golf.com/x"><h3>Golf Digest readers' favorite drills</h3></a>""")
    for said, wanted in {"from Golf Digest": "https://www.golfdigest.com/story/lag", "from Reddit": "https://www.reddit.com/r/golf/1", "Reddit": "https://www.reddit.com/r/golf/1", "from golf.com": "https://golf.com/x", "from the New York Times": None}.items():
        found = links.pick(several, said, 0, "")
        check((found and found.address) == wanted, (said, found))
    places = links.in_view("https://www.google.com/maps/search/coffee/@39.7,-89.6,12z", [("Menu", "https://www.google.com/maps/", False), ("First Cup \u00b7 4.8 stars \u00b7 12 Main St", "https://www.google.com/maps/place/First+Cup/data=!19sChIJ1", False), ("Second Cup \u00b7 4.1 stars \u00b7 624 Oak Rd", "https://www.google.com/maps/place/Second+Cup/data=!19sChIJ2", False), ("Privacy", "https://policies.google.com/privacy", False)])
    wordy = links.in_view("https://www.google.com/maps/search/coffee/@39.7,-89.6,12z", [("Third Cup \u00b7 4.9 stars 12 Reviews \u00b7 " + "a very long line about the place " * 6 + "\u00b7 Open \u00b7 Closes 9 PM", "https://www.google.com/maps/place/Third+Cup/data=!19sChIJ3", False)])
    check(wordy[0].title.endswith("Closes 9 PM"), wordy)
    for number, said, wanted in ((2, "", "Second"), (0, "Main Street", "First"), (0, "Oak Road", "Second"), (0, "Second Cup", "Second"), (3, "", None)):
        found = links.pick(places, said, number, "")
        check((found and wanted in found.title) if wanted else found is None, ("places", number, said, found))
    check(not links.up_to_date("https://www.youtube.com/results?search_query=mrbeast", SEARCH), "an older search shouldn't count as this page")
    check(links.up_to_date("https://www.youtube.com/results?search_query=alex+warden+ordinary", SEARCH), "YouTube corrected the spelling")
    check(not links.up_to_date(W + "PP8IctW9aMw", WATCH), "an older video shouldn't count as this page")
    # a news site's menus are made of headlines too, and the stories are the ones with a date in the address
    front = links.on_page("https://www.cnbc.com/world/", """<h3><a href="/pro/news/">Pro News and Analysis</a></h3><h3><a href="/analyst-calls-of-the-day/">Calls of the Day</a></h3><h2><a href="/markets/">Markets</a></h2>
        <h2><a href="/2026/12/31/stock-market-today-live-updates.html">Stocks close out a strong year</a></h2><a href="/2026/12/31/oil-prices-slip.html">Oil slips on the last day of trading</a><h3><a href="https://www.cnbc.com/2026/12/30/fed-minutes.html">Fed minutes show a split</a></h3><a href="/video/2026/12/31/what-to-watch.html">What to watch in January</a>""")
    check([links.pick(front, "", number, "result").title[:12] for number in (1, 2, 3)] == ["Stocks close", "Oil slips on", "Fed minutes "], ("the first stories on a news site", [(link.kind, link.title) for link in front]))
    check(links.pick(front, "calls of the day", 0, "").title == "Calls of the Day", ("its menu still works by name", front))
    small = links.on_page("https://www.example-times.com/", """<h3><a href="/politics/council-votes-on-the-new-bridge-plan">Council votes on the new bridge plan</a></h3><h3><a href="/sports/tigers-win-big-again-on-friday-night">Tigers win big again</a></h3>""")
    check(links.pick(small, "", 2, "result").title == "Tigers win big again", ("no dates to go by", small))
    # a channel's tabs: going from Home to Videos changes the page, and not what Safari says is in it
    on_tab = lambda which: page({"tabs": [{"tabRenderer": {"title": name, "selected": name == which, "endpoint": {"commandMetadata": {"webCommandMetadata": {"url": f"/@Someone/{name.lower()}"}}}}} for name in ("Featured", "Videos", "Shorts")]})
    for where, which, wanted in (("@Someone/videos", "Videos", True), ("@Someone/videos", "Featured", False), ("@someone/shorts", "Videos", False), ("@Someone", "Featured", True), ("@Someone", "Videos", False), ("@Someone/featured", "Featured", True)):
        check(links.up_to_date(f"https://www.youtube.com/{where}", on_tab(which)) == wanted, (where, "with", which, "in the page"))
    check(links.up_to_date("https://www.youtube.com/@Someone/videos", "<html>/@Someone</html>"), "no tabs to go by")
    for text, wanted in SECTIONS.items():
        commands.LAST.clear()
        commands.OPENED.clear()
        action = commands.parse(commands.fix_words(text))
        check(action == ("url", wanted), (text, action))
    for text in CLAUDE:
        commands.LAST.clear()
        commands.OPENED.clear()
        action = commands.parse(commands.fix_words(text))
        check(action is None, (text, action))
    # Google's ads go straight to the advertiser's own address now, so it's what's around the link that gives them away
    ads = '''<div id="tads" aria-label="Ads"><div class="uEierd" data-text-ad="1"><div><a href="https://www.puttingacademy.com/free" data-rw="https://www.google.com/aclk?sa=L&ai=1"><div role="heading"><h3>Free Putting Academy</h3></div></a></div><a href="https://www.puttingacademy.com/more">Free download of drills</a></div></div>
    <div id="rso"><div><a href="https://www.golfdigest.com/drills"><h3>Best putting drills</h3></a></div><div data-text-ad="1"><a href="https://www.clubs.com/sale"><h3>Clubs on sale</h3></a></div><div><a href="https://www.pga.com/putting"><h3>Putting tips from the PGA</h3></a></div>
    <div><a href="https://www.wedges.com/x" data-pcu="https://www.wedges.com/,https://www.googleadservices.com/pagead"><h3>Wedge deals</h3></a></div></div><a href="https://www.golf.com/last"><h3>The last one</h3></a>'''
    search = "https://www.google.com/search?q=putting+drills"
    check([link.address for link in links.on_page(search, ads) if link.kind == "result"] == ["https://www.golfdigest.com/drills", "https://www.pga.com/putting", "https://www.golf.com/last"], ("ads aren't results", links.on_page(search, ads)))
    check(not any("puttingacademy" in link.address for link in links.on_page(search, ads)), ("nothing else in an ad counts either", links.on_page(search, ads)))
    check(len([link for link in links.on_page("https://www.golf.com/", ads) if "clubs.com" in link.address]) == 0, ("on any site", links.on_page("https://www.golf.com/", ads)))
    for address in ("https://www.tradingview.com/chart/", "https://client.schwab.com/app", "https://www.chase.com", "https://www.paypal.com/x", "https://dashboard.topstep.com"):
        check(links.hands_off(address), ("hands off", address))
    for address in (RESULTS, SHOP, NEWS, "https://www.google.com", "https://en.wikipedia.org/wiki/Bank"):
        check(not links.hands_off(address), ("fine to click", address))

    # the whole path, with a stand-in for Safari (test_mac.py has many more of these)
    import safari as browser

    browser.time = types.SimpleNamespace(sleep=lambda s: None, time=time.time)
    now, opened, told = {"address": RESULTS}, [], []
    pages = {RESULTS: SEARCH, W + "u2ah9tWTkmk": WATCH, SHOP: SHOP_PAGE, "https://www.tradingview.com/chart/?symbol=NVDA": "<a href='/x'>First idea</a>"}

    def run(command, **_):
        out = ""
        if browser.LIST_TABS in command:
            out = f"77\t1\tfalse\thttps://mail.google.com/x\tInbox\n77\t2\ttrue\t{now['address']}\tA page\n"
        elif browser.PAGE_SOURCE in command:
            out = pages.get(now["address"], "<html></html>")
        elif browser.GO_IN_TAB in command and command[5] != now["address"]:
            out = "moved"
        elif browser.GO_IN_TAB in command:
            now["address"] = command[6] or now["address"]
            now["tab"] = command[5]
            out = "ok"
        elif command[:3] == ["open", "-a", "Safari"]:
            opened.append(command[3])
        return types.SimpleNamespace(stdout=out, returncode=0, stderr="")

    browser.subprocess = browser.scripts.subprocess = types.SimpleNamespace(run=run)
    browser.tell = lambda words, *a, **k: told.append(words)
    check(browser.click("", 1, "video") and now["address"] == W + "u2ah9tWTkmk", ("first video", now))
    check(browser.click("", 1, "video") and now["address"] == W + "_LTyJ49uGOM", ("next video", now))
    check(browser.switch_tab("back", [], None) and now["address"] == W + "u2ah9tWTkmk", ("back once", now))
    check(browser.switch_tab("back", [], None) and now["address"] == RESULTS, ("back twice", now))
    # Google Maps rewrites its own address while the list settles. That's still the same tab
    settling, place = {"window": "77", "index": "2", "address": "https://www.google.com/maps/search/?api=1&query=coffee", "title": "", "current": True}, "https://www.google.com/maps/place/Cup/"
    now["address"] = "https://www.google.com/maps/search/coffee/@39.7,-89.6,13z"
    check(browser.go_to(settling, place) and now["address"] == place, ("a map that changed its own address", now))
    now["address"] = "https://mail.example.com/inbox"
    check(not browser.go_to(settling, place) and now["address"] == "https://mail.example.com/inbox", ("but not a tab you've moved on with", now))
    now["address"] = "https://www.tradingview.com/chart/?symbol=NVDA"
    check(not browser.click("", 1, "link") and now["address"].endswith("NVDA"), ("never on a chart", now))
    now["address"] = SHOP
    check(not browser.click("buy now", 0, "") and now["address"] == SHOP, ("never buys", now))
    now["address"] = RESULTS
    check(browser.open_page("https://www.youtube.com/shorts") and now["address"] == "https://www.youtube.com/shorts", ("same tab for Shorts", now))
    # "open the first three": each in a tab of its own, in order, and the page you were on is still there
    now["address"] = RESULTS
    check(browser.click_each(3, "video") and opened == [W + "u2ah9tWTkmk", *opened[1:]] and len(set(opened)) == 3 and now["address"] == RESULTS, ("the first three videos", opened))
    check(any("3 tabs" in words for words in told), ("it says how many", told[-1:]))
    opened.clear()
    check(browser.click_each(60, "video") and 1 < len(opened) <= 6, ("no more than six", opened))
    opened.clear()
    now["address"] = "https://www.tradingview.com/chart/?symbol=NVDA"
    check(not browser.click_each(2, "link") and not opened, ("never on a chart", opened))
    now["address"] = "https://example.com/empty"
    check(not browser.click_each(2, "result") and not opened, ("nothing there to open", opened))
    pages["https://example.com/bank"] = "<a href='https://www.chase.com/pay'>Pay your bill at Chase today</a><a href='https://www.golf.com/tips'>Seven tips for better putting</a>"
    now["address"] = "https://example.com/bank"
    check(browser.click_each(2, "link") and opened == ["https://www.golf.com/tips"], ("a bank's page is left out", opened))
    # the next search goes in the same tab when what's there came off the last one. A page you got to yourself is left alone
    opened.clear(), browser.TRAIL.clear()
    now["address"] = RESULTS
    browser.click("", 1, "video")
    again = "https://www.youtube.com/results?search_query=golf+tips"
    check(browser.open_page(again) and now["address"] == again and not opened, ("another search, from a video she opened", now, opened))
    now["address"] = W + "PP8IctW9aMw"
    check(browser.open_page(RESULTS) and now["address"] == W + "PP8IctW9aMw" and opened == [RESULTS], ("a video you found yourself stays", now, opened))
    opened.clear()
    now["address"], pages[GOOGLE] = GOOGLE, GOOGLE_PAGE
    browser.click("", 1, "")
    check(browser.open_page("https://www.google.com/search?q=putters") and now["address"].endswith("q=putters") and not opened, ("from a result on another site, back to Google in that tab", now, opened))
    # eBay's list starts with something that isn't for sale and doesn't show
    shelf = links.on_page("https://www.ebay.com/sch/i.html?_nkw=putters", """<a href="https://ebay.com/itm/123456?hash=item"><h3>Shop on eBay</h3></a><a href="https://www.ebay.com/itm/820536979437?x=1"><h3>Used blade putter</h3></a><a href="https://www.ebay.com/itm/820536979438?x=1"><h3>Mallet putter</h3></a>""")
    check(links.pick(shelf, "", 1, "").title == "Used blade putter" and links.pick(shelf, "", 2, "").title == "Mallet putter", ("eBay's first one", shelf))
    # "the cheapest one" is the cheapest of what you searched for, and not of what goes with it
    def a_shelf(*titles):
        return [links.Link("result", title, f"https://www.amazon.com/dp/B0{place:08d}") for place, title in enumerate(titles)]
    gloves = a_shelf("Golf Gloves Stretcher, 2 Pack Plastic Rack Holder", "Golf Glove Bag Clip", "Flag Golf Gloves for Men and Women", "Players Golf Glove, All-Weather Grip")
    for query, shelf, wanted in (
        ("golf gloves", gloves, 2), ("golf glove stretcher", gloves, 0), ("golf gloves under $20", gloves, 2), ("cheapest golf gloves Prime", gloves, 2), ("golf glove bag clip", gloves, 1),
        ("airpods", a_shelf("Case Cover for AirPods Pro", "Ear Tips for AirPods", "Apple AirPods 4 Wireless Earbuds"), 2), ("putting mat", a_shelf("Golf Tees 100 Pack", "Putting Mat with Ball Return"), 1),
        ("running shoes", a_shelf("No Tie Shoe Laces for Running Shoes", "Shoe Cleaner Kit", "Men's Running Shoes Lightweight"), 2), ("golf towel", a_shelf("Golf Towel with Clip", "Golf Brush"), 0), ("tacos", a_shelf("Something else", "Another"), 0),
    ):
        got = links.pick(shelf, f"itself {query}", 1, "")
        check(got == shelf[wanted], (f"the first {query} that is one", got))
    check(links.pick([], "itself golf gloves", 1, "") is None, ("nothing on the page", None))
    print(f"{checked} clicks checked, {wrong} wrong")
    return wrong


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
