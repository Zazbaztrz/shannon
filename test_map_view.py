"""Checks what you can say about the map itself on Google Maps: closer, from above, traffic, street view.

Run it anywhere:  python3 test_map_view.py
"""

import sys

import commands
import controls
import following
import map_view

commands.CAN_CONTROL = commands.CAN_CLICK = commands.CAN_SWITCH = commands.CAN_CLOSE = True
commands.installed_apps = lambda: {"safari": "Safari", "spotify": "Spotify", "notes": "Notes"}
SAFARI, MAPS = "com.apple.Safari", "https://www.google.com/maps/"
PLACES = {  # what's in front: (app, page, title)
    "results": (SAFARI, MAPS + "search/pizza+places+near+me/@32.8090662,-79.988048,13z?entry=ttu", "pizza places near me - Google Maps"),
    "from above": (SAFARI, MAPS + "search/pizza+places+near+me/@32.8090662,-79.988048,12626m/data=!3m1!1e3?entry=ttu", "pizza places near me - Google Maps"),
    "a place": (SAFARI, MAPS + "place/Toast/@32.78,-79.93,17z/data=!3m1!4b1!4m6!3m5!1s0x88fe:0x1!8m2!3d32.7812!4d-79.9312!16s", "Toast - Google Maps"),
    "a route": (SAFARI, MAPS + "dir/Springfield/Shelbyville/@32.4,-80.5,9z", "Springfield to Shelbyville - Google Maps"),
    "just opened": (SAFARI, MAPS + "search/?api=1&query=pizza+places+near+me", "Google Maps"),
    "bike lanes": (SAFARI, MAPS + "@32.78,-79.93,13z/data=!5m1!1e3?entry=ttu", "Google Maps"), "traffic from above": (SAFARI, MAPS + "@32.81,-80.12,25251m/data=!3m1!1e3!5m1!1e1?entry=ttu", "Google Maps"),
    "traffic": (SAFARI, MAPS + "@32.78,-79.93,13z/data=!5m1!1e1?entry=ttu", "Google Maps"),
    "the news": (SAFARI, "https://www.cnbc.com/", "CNBC"), "a chart": (SAFARI, "https://www.tradingview.com/chart/?symbol=MNQ", "MNQ 22,000 +0.4%"), "Claude": ("com.anthropic.claudefordesktop", "", "Claude"),
}
checked = wrong = 0


def check(name, saw, wanted):
    global checked, wrong
    checked += 1
    if saw != wanted:
        wrong += 1
        print(f"WRONG  {name}\n       {saw}\n       wanted {wanted}")


def say(place, text):
    app, page, title = PLACES[place]
    following.forget(), commands.DID.clear(), commands.LAST.clear(), commands.OPENED.clear()
    commands.LAST.update({"symbol": None, "site": None, "query": None})
    controls.FRONT.update(app=app, page=page, title=title, name="Safari" if page else "Claude")
    return commands.parse(commands.fix_words(text))


show = lambda more: ("url", f"{MAPS}@?api=1&map_action=map{more}")
closer, wider, above, flat = ("browser", "zoom in"), ("browser", "zoom out"), ("map view", "satellite"), ("map view", "map")
already = lambda words: ("answer", ("say", words))
find = lambda query: ("url", f"{MAPS}search/?api=1&query={query}")
AROUND = "&center=32.8090662%2C-79.988048&zoom=13"
for place, asked in {
    "results": {
        "Zoom in on the map": closer, "Zoom the map in": closer, "Zoom in a little on the map": closer, "Make the map bigger": closer, "Get a closer look at the map": closer, "Zoom out on the map": wider, "Zoom the map out": wider,
        "Zoom out on this map": wider, "Zoom way out on the map": ("browser", "zoom out a lot"), "Zoom way in": ("browser", "zoom in a lot"), "Zoom in": closer, "Zoom out": wider, "Zoom out a bit": wider,
        "Zoom in on Springfield": find("Springfield"), "Zoom in on the Old Mill": find("the+Old+Mill"),
        "Satellite view": above, "Show me the satellite view": above, "Switch to satellite": above, "Satellite": above, "Make it satellite": above, "Turn on satellite": above, "Put it on satellite": above, "Can I see it from above?": above,
        "Show me the aerial view": above, "Change the map to satellite": above, "Switch to satellite mode": above, "Can you show me this from above": above,
        "Map view": already("It's on the regular map already."), "Show traffic": show(AROUND + "&layer=traffic"), "Show me the traffic": show(AROUND + "&layer=traffic"), "Turn on traffic": show(AROUND + "&layer=traffic"),
        "Can I see the traffic?": show(AROUND + "&layer=traffic"), "How's the traffic": show(AROUND + "&layer=traffic"), "Show me the traffic on the map": show(AROUND + "&layer=traffic"),
        "Show me bike lanes": show(AROUND + "&layer=bicycling"), "Show the bus lines": show(AROUND + "&layer=transit"), "Show me the terrain": show(AROUND + "&basemap=terrain"), "Turn on transit": show(AROUND + "&layer=transit"),
        "Search this area": ("press", ("search this area", "button")), "Search here": ("press", ("search this area", "button")), "Redo the search in this area": ("press", ("search this area", "button")),
        "Center on me": ("press", ("show your location", "")), "My location": ("press", ("show your location", "")), "Show my location": ("press", ("show your location", "")),
        "Sort by rating": ("spot", ("best", "rated", 0)), "Highest rated first": ("spot", ("best", "rated", 0)), "Try sushi instead": find("sushi+near+me"), "Sushi instead": find("sushi+near+me"), "How about an Italian place instead": find("Italian+place+near+me"), "No, let's try coffee shops instead": find("coffee+shops+near+me"),
        "Copy the link": ("browser", "copy link"), "What about sushi": find("sushi+near+me"),
    },
    "from above": {
        "Satellite view": already("It's on satellite already."), "Map view": flat, "Go back to the regular map": flat, "Turn off satellite": flat, "Turn satellite off": flat, "Normal view": flat, "Switch back to the map": flat, "Regular map": flat,
        "Show traffic": show("&center=32.8090662%2C-79.988048&layer=traffic"), "Zoom in": closer,
    },
    "a place": {
        "Street view": ("url", f"{MAPS}@?api=1&map_action=pano&viewpoint=32.7812%2C-79.9312"), "Show me the street view": ("url", f"{MAPS}@?api=1&map_action=pano&viewpoint=32.7812%2C-79.9312"),
        "What does it look like from the street?": ("url", f"{MAPS}@?api=1&map_action=pano&viewpoint=32.7812%2C-79.9312"), "Satellite view": above, "Share this place": ("browser", "copy link"), "Show traffic": show("&center=32.78%2C-79.93&zoom=17&layer=traffic"),
    },
    "bike lanes": {"Satellite view": above, "Regular map": already("It's on the regular map already.")}, "traffic from above": {"Regular map": flat, "Satellite view": already("It's on satellite already.")},
    "a route": {"Satellite view": above, "Show traffic": already("The colors on the route are the traffic: blue is clear, orange is slow, and red is barely moving."), "Zoom out": wider},
    "just opened": {"Show traffic": show("&layer=traffic"), "Satellite view": above, "Street view": ("map view", "street")},
    "traffic": {"Turn off traffic": show("&center=32.78%2C-79.93&zoom=13"), "Hide the traffic": show("&center=32.78%2C-79.93&zoom=13"), "No traffic": show("&center=32.78%2C-79.93&zoom=13")},
    "the news": {
        "Show me a satellite view of Augusta National": ("steps", [find("Augusta+National"), above]), "What does Augusta National look like from above?": ("steps", [find("Augusta+National"), above]), "How's the traffic": show("&layer=traffic"), "Show me the traffic map": show("&layer=traffic"),
        "Pull up a map": ("url", "https://www.google.com/maps"), "Open the map": ("url", "https://www.google.com/maps"), "Show me a map": ("url", "https://www.google.com/maps"),
    },
}.items():
    for text, wanted in asked.items():
        check(f"[{place}] {text}", say(place, text), wanted)
for place, text in (
    ("the news", "Satellite view"), ("the news", "Street view"), ("the news", "Search this area"), ("the news", "My location"), ("a chart", "Map view"), ("a chart", "Show traffic"), ("a chart", "Zoom in on Tuesday"), ("Claude", "Satellite view"),
    ("Claude", "Show traffic to my website"), ("results", "Zoom in on the details of this plan"), ("results", "Why is traffic so bad today?"), ("results", "Write me a poem about a satellite"), ("results", "Can I get salami instead"), ("results", "How about we change the restaurant instead"), ("results", "I'll take that instead"),
    ("results", "Can we move it to 8:30"), ("a place", "Send me the location"), ("the news", "Sort by rating"), ("a chart", "Normal view"),
):
    got = say(place, text)
    check(f"[{place}] {text}: not about a map", bool(got) and (got in (above, flat) or "map_action" in str(got) or "maps/search" in str(got) or got in (("press", ("search this area", "button")), ("browser", "copy link"))), False)
check("it only has to look when there's a map", [map_view.on(text) for text in ("Good morning", "satellite")], [None, None])

print(f"{checked} things about a map checked, {wrong} wrong")
sys.exit(bool(wrong))
