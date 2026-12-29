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

# page, what's on it, what you'd say -> where it goes (None: it should find nothing)
CLICKS = [
    (RESULTS, SEARCH, "Click on the first video and play it.", W + "u2ah9tWTkmk"),
    (RESULTS, SEARCH, "Click on Alex Warden ordinary official video and play it", W + "u2ah9tWTkmk"),
    (RESULTS, SEARCH, "Play the second video", W + "yiEO-ikQ47Q"), (RESULTS, SEARCH, "Click the last video", W + "w9LzO5xRh64"), (RESULTS, SEARCH, "Click on number three", W + "RQorrnJIc2Q"),
    (RESULTS, SEARCH, "Click on the first short", "https://www.youtube.com/shorts/SH1"), (RESULTS, SEARCH, "Click on this profile picture", "https://www.youtube.com/@AlexWarren"),
    (RESULTS, SEARCH, "Click on carry you home", W + "RQorrnJIc2Q"), (RESULTS, SEARCH, "Click on the lyrics one", W + "yiEO-ikQ47Q"), (RESULTS, SEARCH, "Click on the Crosby family cover", W + "w9LzO5xRh64"),
    (RESULTS, SEARCH, "Click on the tenth video", None), (RESULTS, SEARCH, "Click on Taylor Swift Fortnight", None),
    (W + "u2ah9tWTkmk", WATCH, "Play the next video", W + "_LTyJ49uGOM"), (W + "u2ah9tWTkmk", WATCH, "Go to his channel", "https://www.youtube.com/@AlexWarren"), (W + "u2ah9tWTkmk", WATCH, "Click on Teddy Swims", W + "PP8IctW9aMw"),
    (GOOGLE, GOOGLE_PAGE, "Click the first result", "https://golf.com/fix-slice"), (GOOGLE, GOOGLE_PAGE, "Open the second link", None), (GOOGLE, GOOGLE_PAGE, "Click the second result", "https://www.pga.com/slice"), (GOOGLE, GOOGLE_PAGE, "Click on how to fix your slice", "https://golf.com/fix-slice"),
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
        if text == "Open the second link":  # any second link will do, as long as it isn't an ad
            check(found and "aclk" not in found, (text, found))
        else:
            check(found == wanted, (text, found, wanted))
        check(links.up_to_date(address, source), ("up to date", address))
    check(not links.up_to_date("https://www.youtube.com/results?search_query=mrbeast", SEARCH), "an older search shouldn't count as this page")
    check(links.up_to_date("https://www.youtube.com/results?search_query=alex+warden+ordinary", SEARCH), "YouTube corrected the spelling")
    check(not links.up_to_date(W + "PP8IctW9aMw", WATCH), "an older video shouldn't count as this page")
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
    print(f"{checked} clicks checked, {wrong} wrong")
    return wrong


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
