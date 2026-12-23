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
    for address in ("https://www.tradingview.com/chart/", "https://client.schwab.com/app", "https://www.chase.com", "https://www.paypal.com/x", "https://dashboard.topstep.com"):
        check(links.hands_off(address), ("hands off", address))
    for address in (RESULTS, SHOP, NEWS, "https://www.google.com", "https://en.wikipedia.org/wiki/Bank"):
        check(not links.hands_off(address), ("fine to click", address))

    # the whole path, with a stand-in for Safari (test_mac.py has many more of these)
    import safari as browser

    browser.time = types.SimpleNamespace(sleep=lambda s: None, time=time.time)
    now = {"address": RESULTS}
    pages = {RESULTS: SEARCH, W + "u2ah9tWTkmk": WATCH, SHOP: SHOP_PAGE, "https://www.tradingview.com/chart/?symbol=NVDA": "<a href='/x'>First idea</a>"}

    def run(command, **_):
        out = ""
        if browser.LIST_TABS in command:
            out = f"77\t1\tfalse\thttps://mail.google.com/x\tInbox\n77\t2\ttrue\t{now['address']}\tA page\n"
        elif browser.PAGE_SOURCE in command:
            out = pages.get(now["address"], "<html></html>")
        elif browser.GO_IN_TAB in command:
            now["address"] = command[6] or now["address"]
            out = "ok"
        return types.SimpleNamespace(stdout=out, returncode=0, stderr="")

    browser.subprocess = browser.scripts.subprocess = types.SimpleNamespace(run=run)
    browser.tell = lambda *a, **k: None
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
    print(f"{checked} clicks checked, {wrong} wrong")
    return wrong


if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
