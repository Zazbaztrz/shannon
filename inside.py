"""The pages inside the sites you use: "go to my profile", "check my notifications", "how's my post doing?", "show me next week".

With the site up, the short name is enough. From anywhere else, say which one: "go to my LinkedIn notifications".
"Start a post that says..." only writes it out, and "find finance internships in Boston" only looks: posting and applying are yours to press.
"""

import re
from urllib.parse import urlencode, urlsplit

import controls
import tabs
from onward import plain
from videos import FIRST, LAST

GO = r"(?:(?:let's |let us )?(?:go|take me|get me|head|jump|switch|bring me|hop|get|flip)(?: back| over)*(?: (?:to|on|in|into|onto))?|back to|open(?: up)?|show me|let me see|let me look at|pull up|bring up|check(?: out| on| in on)?|see|visit|view|click(?: on)?|look at|let's (?:see|look at|check)|give me|swing by|stop by)"
MINE = r"(?:(?:the|my|our|any|all|all of|new|latest|own) )*"
PAGE = r"(?: (?:page|tab|section|screen|button|list|area|part))?"
MANY = r"(?:do|does|did|have|has|is|are|'s)"
POSTS = r"(?:(?:last|latest|recent|newest|new|most recent) )?posts?"

SITES = {  # {its address: (what you'd call it, ((what you'd call one of its pages, or the whole question, where that is), ...))}
    "linkedin.com": (r"linked ?in", (
        (r"profile|>page", "/in/me/"),
        (r"(?:(?:past|old|recent|previous|earlier) )?posts|(?:recent )?activity|?(?:what|see what|show me what) (?:are )?(?:people|everyone|everybody|they)(?: are|'re)? (?:saying|commenting|said|commented|think)(?: (?:on|about|under))+ my (?:(?:last|latest|new) )?posts?|?(?:read|see|show me|check) (?:me )?the comments (?:on|under) my (?:(?:last|latest|new) )?posts?|posts i(?:'ve| have)? (?:made|posted|written)", "/in/me/recent-activity/all/"),
        (rf"(?:(?:post|content|creator) )?(?:analytics|stats|statistics|impressions|insights|metrics|numbers)(?: (?:on|for|of) {MINE}{POSTS})?|(?:views|likes) (?:on|for) {MINE}{POSTS}", "/analytics/creator/content/"),
        (rf"?how (?:is|are|did) {MINE}{POSTS} (?:doing|performing|going|do|looking)|?how is my (?:(?:last|latest|new) )?post|?what is my (?:(?:last|latest|new) )?post (?:at|up to)|?how many (?:people )?(?:views?|impressions|likes|reactions|people|comments)(?: (?:does|did|do|has|have|saw|seen|looked at|liked))* {MINE}{POSTS}(?: (?:have|get|got|gotten|at|received))?", "/analytics/creator/content/"),
        (r"(?:creator )?dashboard", "/dashboard/"),
        (r"profile (?:views|viewers|visitors)|?who (?:has |is |have |all )*(?:been )?(?:viewed|viewing|views|looked at|looking at|looks at|seen|sees|visited|visiting|checked out|checking out|stalking) my (?:profile|page)", "/analytics/profile-views/"),
        (r"messages?|messaging|!inbox|dms?|d\.m\.s|chats?|conversations", "/messaging/"), (r"notifications?|alerts", "/notifications/"), (r"network", "/mynetwork/"), (r"connections|!contacts", "/mynetwork/invite-connect/connections/"),
        (r"(?:(?:connection|pending|friend) )*(?:requests?|invitations?|invites?)|?who (?:has |is )?(?:sent|sending|sends) me (?:a |any )?(?:connection )?(?:requests?|invites?|invitations?)|?who (?:wants|is trying|tried) to (?:connect(?: with me)?|add me)", "/mynetwork/invitation-manager/"),
        (r"saved (?:jobs|job posts)|jobs i(?:'ve| have)? saved", "/my-items/saved-jobs/"), (r"saved (?:posts|items|articles|stuff)|(?:posts|things|stuff|articles|what) i(?:'ve| have)? saved|bookmarks", "/my-items/saved-posts/"), (r"jobs|job (?:board|listings|section|page|tab)|!job", "/jobs/"),
        (r"(?:news ?)?feed|home ?(?:page|feed|screen)|timeline|main page|!home", "/feed/"), (r"groups", "/groups/"), (r"!events", "/events/"), (r"(?:account|profile) settings|>settings", "/mypreferences/d/categories/account"))),
    "github.com": (r"git ?hub", (
        (r"repos|repositor(?:y|ies)", "/repos"), (r"issues", "/issues"), (r"(?:pull requests|prs|p\.?r\.?s|pulls)", "/pulls"), (r"notifications?|alerts|!inbox", "/notifications"), (r"stars|starred(?: repos(?:itories)?)?|(?:repos|things|what) i(?:'ve| have)? starred", "/stars"),
        (r"trending(?: repos(?:itories)?)?|?what is trending|what is trending", "/trending"), (r"explore", "/explore"), (r"(?:account|profile|github) settings|>settings", "/settings/profile"), (r"codespaces", "/codespaces"),
        (r"?(?:(?:make|create|start|open|begin|add|set up) (?:a |another )?)?new repo(?:sitory)?|?(?:make|create|start) (?:a|another) repo(?:sitory)?", "/new"), (r"home ?page|feed|dashboard|!home", "/"))),
    "x.com": (r"twitter|x(?='s| (?:notifications|messages|dms|bookmarks|feed|timeline|profile|lists))|(?<=on )x", (
        (r"notifications?|mentions|alerts", "/notifications"), (r"messages?|dms?|!inbox|chats?", "/messages"), (r"bookmarks|saved (?:posts|tweets)|(?:posts|tweets) i(?:'ve| have)? (?:saved|bookmarked)", "/i/bookmarks"), (r"explore|trending(?: topics)?|?what is trending", "/explore"),
        (r"(?:news ?)?feed|home ?(?:page|feed)|timeline|!home", "/home"), (r"(?:account|profile) settings|>settings", "/settings"))),
    "instagram.com": (r"instagram|insta|ig", ((r"messages?|dms?|d\.m\.s|!inbox|chats?", "/direct/inbox/"), (r"explore", "/explore/"), (r"reels", "/reels/"), (r"(?:news ?)?feed|home ?(?:page|feed)|timeline|!home", "/"), (r"(?:account|profile) settings|>settings", "/accounts/edit/"))),
    "facebook.com": (r"facebook|fb", (
        (r"profile|timeline", "/me"), (r"messages?|messenger|!inbox|dms?|chats?", "/messages/t/"), (r"notifications?|alerts", "/notifications"), (r"market ?place", "/marketplace/"), (r"groups", "/groups/feed/"), (r"events", "/events/"), (r"friend requests?|?who (?:sent me|wants to be) .*friend.*", "/friends/requests"), (r"friends", "/friends"),
        (r"saved(?: (?:posts|items|things|videos|stuff))?|(?:posts|things|stuff|what) i(?:'ve| have)? saved", "/saved"), (r"memories", "/memories"), (r"(?:news ?)?feed|home ?(?:page|feed)|!home", "/"), (r"(?:account|profile) settings|>settings", "/settings"))),
    "reddit.com": (r"reddit", (
        (r"saved(?: (?:posts|items|things|stuff))?|(?:posts|things|stuff|what) i(?:'ve| have)? saved", "/user/me/saved/"), (r"profile", "/user/me/"), (r"(?:own |old |past )?posts", "/user/me/submitted/"), (r"comments", "/user/me/comments/"), (r"notifications?|alerts|!inbox", "/notifications"),
        (r"popular(?: posts)?|?what is (?:popular|trending|hot)", "/r/popular/"), (r"(?:news ?)?feed|home ?(?:page|feed)|front page|!home", "/"), (r"(?:account|profile) settings|>settings", "/settings"))),
    "netflix.com": (r"netflix", (
        (r"list|watch ?list|saved (?:shows|movies)|?what (?:is|do i have|have i got) (?:on|in) my (?:watch ?)?list", "/browse/my-list"), (r"new and popular|new releases|latest|?what is new|what is new", "/latest"), (r"movies|films", "/browse/genre/34399"), (r"(?:tv )?shows|series", "/browse/genre/83"), (r"account", "/account"), (r"home ?page|!home", "/browse"))),
    "forexfactory.com": (r"forex ?factory|ff", ((r"~news", "/news"), (r"~forums?", "/forums"), (r"~trades", "/trades"), (r"market (?:page|tab|section)|!market", "/market"), (r"~calendar|home ?page|!home", "/calendar"))),
    "calendar.google.com": (r"google calendar|(?:the )?google cal", ((r"?(?:(?:make|create|start|add|set up) (?:a |an |another )?)?(?:new )?(?:calendar )?event|?schedule (?:a|an) (?:new )?event", "/calendar/render?action=TEMPLATE"), (r"calendar settings|>settings", "/calendar/u/0/r/settings"), (r"tasks", "/calendar/u/0/r/tasks"))),
    "drive.google.com": (r"google drive|(?:my )?drive", (
        (r"recents?(?: (?:files|docs|documents|stuff))?|(?:files|docs|documents) i(?:'ve| have)? (?:opened|used|worked on) (?:recently|lately)", "/drive/recent"), (r"shared(?: with me)?|(?:files|docs|documents|things|stuff) (?:people )?(?:have )?shared with me|?what (?:(?:has|is) been |is |was )?shared with me", "/drive/shared-with-me"),
        (r"starred(?: files)?", "/drive/starred"), (r"trash|bin", "/drive/trash"), (r"drive|files|home ?page|!home", "/drive/my-drive"), (r"storage", "/drive/quota"))),
    "finance.yahoo.com": (r"yahoo finance|yahoo", (
        (r"portfolios?|watch ?lists?", "/portfolios/"), (r"(?:(?:top|biggest|day's|today's) )*gainers|?what (?:are|is) (?:the )?(?:(?:top|biggest|today's) )*(?:gainers|winners)(?: today)?", "/markets/stocks/gainers/"), (r"(?:(?:top|biggest|day's|today's) )*losers|?what (?:are|is) (?:the )?(?:(?:top|biggest|today's) )*losers(?: today)?", "/markets/stocks/losers/"),
        (r"most active(?: stocks)?|?what is (?:the )?most active(?: today)?", "/markets/stocks/most-active/"), (r"trending(?: (?:stocks|tickers))?|?what is trending", "/markets/stocks/trending/"), (r"earnings(?: calendar)?", "/calendar/earnings"), (r"economic calendar", "/calendar/economic"), (r"ipo(?:s| calendar)?", "/calendar/ipo"), (r"news", "/news/"))),
    "cnbc.com": (r"cnbc", ((r"~markets", "/markets/"), (r"~pre-? ?markets?", "/markets/pre-markets/"), (r"live (?:tv|stream)|?watch (?:it )?live", "/live-tv/"), (r"~investing", "/investing/"), (r"~tech(?:nology)?(?: news)?", "/technology/"), (r"~politics", "/politics/"), (r"watch ?list", "/watchlist/"), (r"~earnings", "/earnings/"), (r"~economy", "/economy/"), (r"~pro", "/pro/"))),
    "substack.com": (r"substack", ((r"!inbox|subscriptions", "/inbox"), (r"activity|notifications?", "/activity"), (r"chats?|messages", "/chat"), (r"home ?page|feed|notes|!home", "/home"), (r"explore", "/explore"))),
    "canva.com": (r"canva", ((r"projects|designs", "/projects"), (r"templates", "/templates/"), (r"home ?page|!home", "/"))),
}
A_REPO = (  # the pages of the one that's up
    (r"issues|?(?:are there|is there|has|have) (?:any )?(?:open )?issues", "/issues"), (r"pull requests|prs|p\.?r\.?s|pulls|?(?:are there )?any (?:open )?(?:pull requests|prs)", "/pulls"),
    (r"actions|workflows|tests|checks|builds|runs|?(?:did|have|are|is|how are|how did|do) (?:the |its |all )*(?:tests|checks|builds?|actions|runs?)(?: (?:pass|passed|passing|doing|go|run|okay|ok|green|working|done|finished|look))?", "/actions"),
    (r"traffic|views|visitors|?how many (?:people|views|visitors|visits|clones)(?: (?:have|has|does|did|looked|seen|visited|viewed|looking|been|at|it|this|get|got|the repo|my repo|there|are))*|?who (?:has |is )?(?:looked|been looking|visited|viewed)(?: at)? (?:it|this|my repo|the repo)", "/graphs/traffic"),
    (r"stars|stargazers|?who (?:has |have )?starred (?:it|this|my repo|the repo)|?how many stars(?: (?:does|do) (?:it|this|i) have| has it got| are there)?", "/stargazers"),
    (r"commits?(?: history)?|history|changes", "/commits"), (r"releases", "/releases"), (r"(?:repo|repository|repo's) settings|>settings", "/settings"), (r"forks", "/forks"), (r"insights|pulse", "/pulse"), (r"contributors", "/graphs/contributors"), (r"wiki", "/wiki"), (r"branches", "/branches"), (r"discussions", "/discussions"),
    (r"read ?me|code|files|main page|home ?page|front page", ""))
NOT_A_REPO = {"settings", "notifications", "issues", "pulls", "stars", "trending", "explore", "marketplace", "orgs", "topics", "new", "login", "features", "about", "codespaces", "sponsors", "search", "repos", "collections", "apps", "users", "join", "pricing"}
WHEN = {"today": "day=today", "tomorrow": "day=tomorrow", "yesterday": "day=yesterday", "this week": "week=this", "next week": "week=next", "last week": "week=last", "this month": "month=this", "next month": "month=next", "last month": "month=last"}
ON_THE_CALENDAR = re.compile(  # Forex Factory: "what's coming out tomorrow?"
    rf"(?:{GO} )?(?:the )?(?P<a>{'|'.join(WHEN)})(?:'s)?(?: (?:news|calendar|events?|releases?|numbers|data|schedule|reports?))?"
    rf"|(?:what|what is|is there|are there|any|anything|what news is|what news|which|do we have|have we got)(?: (?:is|are|there|any|anything|coming|out|up|on|the|calendar|big|major|important|red|folder|high|impact|news|events?|reports?|data|numbers?|happening|going|scheduled|releasing|released|being|due|economic|for))* (?P<b>{'|'.join(WHEN)})", re.I)


def host(page):
    return re.sub(r"^www\.", "", urlsplit(page or "").netloc.lower())


def on_it(page, site):
    return host(page) == site or host(page).endswith("." + site) and site not in ("x.com",)


def repo(page):
    """"https://github.com/octocat/hello-world" for any page of that repo, or ""."""
    match = re.match(r"https://github\.com/([\w.-]+)/([\w.-]+)", page or "")
    return match[0] if match and match[1].lower() not in NOT_A_REPO else ""


def home_of(site):
    return "https://" + ("" if site in ("x.com", "github.com", "substack.com", "calendar.google.com", "drive.google.com", "finance.yahoo.com") else "www.") + site


def which(said, pages, here):
    """The page that's meant, out of these, or None. How a name is marked: "?" a whole question of its own, "!" only when you name the site, "~" never "my ...", ">" only with "go to"."""
    for names, address in pages:
        for name in split_up(names):
            mark, name = (name[0], name[1:]) if name[0] in "?!~>" else ("", name)
            if mark == "?":
                if re.fullmatch(rf"(?:{GO} |see |tell me |any )?(?:{name})", said, re.I):
                    return address
            elif mark == "!" and here or mark == "~" and re.search(r"\bmy\b", said, re.I) or mark == ">" and not re.match(r"(?:go|take|get|head|jump|switch|bring|hop)\b", said, re.I):
                continue
            elif re.fullmatch(rf"{GO} (?:back )?{MINE}(?:{name}){PAGE}", said, re.I) or here and mark != ">" and re.fullmatch(rf"(?!new\b){MINE}(?:{name}){PAGE}", said, re.I):
                return address
    return None


def split_up(names):
    """The choices in "a|b(?:c|d)|e", without splitting inside the brackets."""
    found, deep, now = [], 0, ""
    for letter in names:
        deep += (letter == "(") - (letter == ")")
        if letter == "|" and not deep:
            found.append(now)
            now = ""
        else:
            now += letter
    return [*found, now]


A_POST = re.compile(r"(?:start|write|make|create|draft|compose|do|open|begin|put up|type(?: up| out)?)(?: me| up| out)? (?:a |an |another |the )?(?:(?:new|quick|fresh|short) )*(?:post|status(?: update)?|tweet|update)(?:,? (?:that says|that reads|which says|saying|with the words)[\s:,]+(?P<x>.+))?|(?:a )?new (?:post|tweet)|(?:post|tweet) something", re.I)
POST_IT = re.compile(r"(?:post|tweet|share)[\s,:]+(?!(?:to|in|on)\b)(?!(?:that|this|it|these|those|something|about|my|a|an|the)\b)(?P<x>\S+(?: \S+){2,})", re.I)
TO_WRITE = {"linkedin.com": ("https://www.linkedin.com/feed/?shareActive=true", "text"), "x.com": ("https://x.com/intent/post", "text"), "reddit.com": ("https://www.reddit.com/submit", "title")}
FOR_A_WRITER = re.compile(r"^(?:something|about|how|why|what|thanks to|thank you to)\b|\b(?:your|you)\b|\b(?:and|but|then) (?:make|keep|have|let|add|put|include|mention|don't|do not)\b|\bsounds?\b|\bprofessional(?:ly)?\b", re.I)
FIND = r"(?:show me(?: what)?|see (?:if )?(?:there(?:'s| is| are))(?: any)?|find(?: me)?|search(?: for)?|look(?:ing)?(?: up| for)?|look at|pull up|get me|give me|are there(?: any)?|is there(?: any| an?)?|do they have(?: any)?|let me see|see|any|what|which)"
NOT_A_JOB = r"(?:up|me|us|it|them|i|my|saved|these|those|this|his|her|their|your|more|other|good|best|better|later|different|given|salary|what|which|that|than|of|to|from|on|at|about|with|for|and|or|an?|the|is|are|was|there|some|any|great|nice|find|show|search|look|looking|pull|get|give|see|do|does|did|have|help|need|want|apply|go|open|take|how|who|when|why|steve|name|suggest|list|describe|one|two|three|four|five|six|ten|several|\d+)"
FIELDS = r"finance|marketing|accounting|(?:investment )?banking|wealth management|private equity|asset management|venture capital|trading|sales|tech(?:nology)?|software|engineering|health ?care|nursing|education|teaching|real estate|construction|law|consulting|insurance|data science|design|media|hospitality|retail|economics|golf|sports|the (?:golf|finance|tech|sports) industry"
ANY_KIND = r"(?:(?:some|any|the|new|open|all|all the|a|an) )*"
WHERE_TO = r"(?: (?:are|is) (?:there|out there|open|available))?(?: (?P<n>in|near|around|based in|out of) (?P<c>[\w .,'-]+?))?(?: (?:right now|today|this week|for me|that are open|open))?"
JOBS = re.compile(rf"(?P<f>{FIND} )?{ANY_KIND}(?P<w>(?!jobs?\b)(?!{NOT_A_JOB}\b)[\w&/+'-]+(?: (?!(?:{NOT_A_JOB}|in|near|around)\b)[\w&/+'-]+){{0,4}}?) (?P<k>jobs?|internships?|positions|openings|roles|careers|job (?:openings|listings|postings)){WHERE_TO}", re.I)
ANY_JOBS = re.compile(rf"(?P<f>{FIND} )?{ANY_KIND}(?P<k>jobs?|internships?|job openings) (?:(?:are|is) (?:there )?)?(?P<n>in|near|around) (?P<c>[\w .,'-]+?)", re.I)


LATELY = re.compile(r"(?:,? and|,)? (?:filter(?:ed)?(?: (?:it|them|those|these))? (?:by|to|for)|only(?: show)?(?: me)?(?: the)?(?: ones?)?(?: (?:from|in|posted(?: in)?))?|(?:that were |that are )?posted(?: in| within)?|from|in) (?:the )?(?P<t>(?:past|last) (?:week|24 hours|day|month))$", re.I)


def search_jobs(said, site, here=False):
    """LinkedIn or Indeed when one of them is up or named, and Google's jobs page from anywhere else. Only looking: applying is yours."""
    lately = LATELY.search(said)
    said = said[: lately.start()].strip(" ,") if lately else said
    match = JOBS.fullmatch(said) or ANY_JOBS.fullmatch(said)
    if not match or re.search(r"\b(?:filter|sort)\b", said, re.I) or site not in ("linkedin.com", "indeed.com", "") or not (match["f"] or match["c"] or here):
        return None
    what, where = match.groupdict().get("w") or "", match["c"] or ""
    if re.fullmatch(FIELDS, where, re.I):  # "jobs in finance"
        what, where = f"{what} {re.sub(r'^the ', '', where, flags=re.I)}".strip(), ""
    what = what[:1].lower() + what[1:] if what[1:].islower() else what
    if not site:
        posted = f"posted in the {lately['t'].lower()}" if lately else ""
        return "https://www.google.com/search?" + urlencode({"q": " ".join(filter(None, (what, match["k"].lower(), f"{match['n']} {where}" if where else "", posted))), "udm": "8"})
    what = f"{what} internship".strip() if match["k"].lower().startswith("intern") else what
    where = "" if re.fullmatch(r"(?:me|here|my area|the area|this area)", where, re.I) else where.strip(" ,.")
    if site == "indeed.com":
        return "https://www.indeed.com/jobs?" + urlencode({"q": what, **({"l": where} if where else {})})
    since = {"day": 86400, "24 hours": 86400, "week": 604800, "month": 2592000}.get(re.sub(r"^(?:past|last) ", "", lately["t"].lower())) if lately else None
    return "https://www.linkedin.com/jobs/search/?" + urlencode({"keywords": what, **({"location": where} if where else {}), **({"f_TPR": f"r{since}"} if since else {})})


def to_write(said, site, named):
    """The page for a new post, with the words in it when you gave them."""
    import commands

    match = A_POST.fullmatch(said) or named and POST_IT.fullmatch(said)
    if not match or site not in TO_WRITE:
        return None
    page, box = TO_WRITE[site]
    words = (match.groupdict().get("x") or "").strip(" ,\"\u201c\u201d")
    if FOR_A_WRITER.search(words):
        return None  # that's for Claude to write
    if words:
        page += ("&" if "?" in page else "?") + urlencode({box: words[:1].upper() + words[1:]})
    commands.NOTES[page] = "It's written out. Read it over, and the Post button is yours." if words else "Here's a new post. Write away, and the Post button is yours."
    return page


def asked(text, by_name=False):
    """("url", address) for "check my notifications" with LinkedIn up, or "go to my LinkedIn profile" from anywhere. None otherwise."""
    front = controls.FRONT
    if controls.CLAUDE_APP.search(front.get("app") or "") and not by_name or len(text.split()) > 60:
        return None
    said = re.sub(rf"^{FIRST}", "", plain(text), flags=re.I)
    said = re.sub(r"\b(who|what|how)'s\b", r"\1 is", said, flags=re.I)
    short = re.sub(rf"{LAST}$", "", said, flags=re.I).strip(" ,.?!")
    page = front.get("page") or ""
    if repo(page):
        there = which(re.sub(r"\b(?:the|this|my) repo(?:sitory)?'?s\b|\bits\b", "the", re.sub(r" (?:for|of|on|in) (?:it|this|the repo|this repo|my repo)$", "", short, flags=re.I), flags=re.I), A_REPO, True) if not re.search(r"\bmy (?!repo)", short, re.I) else None
        if there is not None:
            return "url", repo(page) + there
    for site, (called, pages) in [*SITES.items(), ("indeed.com", (r"indeed", ()))]:
        here = on_it(page, site)
        named = re.search(rf"\b(?:{called})\b", short, re.I) if not here or site != "github.com" else re.search(r"\bgit ?hub\b", short, re.I)
        if not here and not named or site != "x.com" and not named and re.search(r"\btweets?\b", short, re.I):
            continue
        rest, whole = short, said
        if named:
            whole, rest = (without(words, called) for words in (said, short))
        written = to_write(rest if not re.search(r"\b(?:that says|saying|that reads|which says)\b", whole, re.I) and not POST_IT.fullmatch(whole) else whole, site, bool(named))
        if written:
            return "url", written
        if len(rest.split()) > 16:
            continue
        there = search_jobs(rest, site, here)
        if there:
            return "url", there
        when = ON_THE_CALENDAR.fullmatch(rest) if site == "forexfactory.com" else None
        if when:
            return "url", f"https://www.forexfactory.com/calendar?{WHEN[(when['a'] or when['b']).lower()]}"
        there = which(rest, pages, here)
        if there is not None:
            return "url", home_of(site) + there
    there = search_jobs(short, "") if len(short.split()) <= 14 else None
    return ("url", there) if there else None


def without(said, called):
    """"Go to my LinkedIn profile" -> "go to my profile", "check my notifications on LinkedIn" -> "check my notifications"."""
    said = re.sub(rf"^(post|tweet|share) (?:to|on|in) (?:my )?(?:{called})(?: page| feed| profile| account)?,? (?:that |saying |which says )?(?=\S)", r"\1 ", said, flags=re.I)
    said = re.sub(rf"\b(viewed|viewing|looked at|looking at|looks at|seen|visited|visiting|checked out|checking out|stalking) my (?:{called})$", r"\1 my profile", said, flags=re.I)
    said = re.sub(rf"^(?:go (?:to|on|onto|in|into)|open(?: up)?|on|in|get on|hop on|jump on|head to|pull up) (?:my |the )?(?:{called})(?: and(?: then)?|,| then) (?:(?:just |go )(?=see |check |look |make |start |find ))?", "", said, flags=re.I)
    said = re.sub(rf"\s*,? (?:on|in|from|at|to|with|using|for) (?:my |the )?(?:{called})(?: (?:page|site|website|app|tab|account))?(?=$| (?:posted|(?:from|in) the (?:past|last)|,? ?and filter|filter|that says|saying|that reads|which says)\b)", "", said, flags=re.I)
    said = re.sub(rf"^search (?:my |the )?(?:{called}) for ", "search for ", said, flags=re.I)
    said = re.sub(rf"\bmy (?:{called})$", "my profile", said, flags=re.I)
    return re.sub(rf"\b(?:{called})(?:'s)? ", "", said, flags=re.I).strip()


# ---------------------------------------------------------------- a second look, for when nothing else knows what it is

ANYONE, HOW_IS = r"\b(?:who|anyone|anybody|someone|somebody|people|many|much|any|has|have|did)\b", r"\b(?:how|how'd|is|are|did|any|what|what's|check|show|see|pull|who|anyone|anybody|get|getting)\b"
LOOKED = r"\b(?:view(?:ed|s|ers?|ing)?|look(?:ed|ing|s)?|seen|see|saw|visit(?:s|ed|ors?|ing)?|check(?:ed|ing)?(?: \w+){0,2} out|check out|been (?:on|to|in)|stopped by|stalking)\b"
BY_WORDS = {  # {site: ((where it is, what has to be said for it to be that), ...)}
    "linkedin.com": (
        ("/notifications/", r"\bnotifications?\b"),
        ("/analytics/profile-views/", r"\bprofile (?:views?|visits?|visitors?|viewers?)\b"), ("/analytics/profile-views/", r"\bwho(?:'s| is| has|'d| all)?(?: been)? (?:(?:viewed|viewing|looking at|looked at) me|look(?:ed|ing) me up)\b"), ("/analytics/profile-views/", r"\bmy (?:profile|page|linkedin)\b", LOOKED, r"\b(?:who|anyone|anybody|someone|somebody|people|many)\b"),
        ("/analytics/creator/content/", r"\bposts?\b", r"\b(?:views?|viewed|likes?|liked|impressions|reactions|reacted|comments|commented|numbers|stats|doing|do|perform(?:ing|ed)?|reach|saw|see(?:n|ing)?|blowing up|traction|engagement)\b", r"\b(?:my|i|i've|our)\b", HOW_IS),
        ("/mynetwork/invitation-manager/", r"\b(?:connect|connections?|invitations?|invites?|requests?)\b", r"\b(?:any|anyone|anybody|who|pending|new|waiting|somebody|someone)\b", r"\b(?:sent|send|have|got|get|see|check|show|pull|open|trying|wants?|is|are|there|tried)\b"),
        ("/my-items/saved-posts/", r"\b(?:saved|bookmarked)\b", r"\b(?:i|i've|my)\b", r"\b(?:posts?|stuff|things|articles?|items?)\b"),
        ("/feed/?shareActive=true", r"^(?:(?:i want to|i wanna|time to|let's|gotta|need to|i'm gonna|i'd like to) )?(?:post|share) something(?: (?:new|real quick|quick|now))?$"), ("/feed/?shareActive=true", r"^(?:gimme|give me|get me|i need|i want) (?:a|another) (?:new )?post$"),
        ("/feed/?shareActive=true", r"^(?:(?:let's|let me|i'm gonna|i am going to|i'll|i need to|i want to|i wanna|i'd like to|time to|gonna|gotta) )?(?:make|start|write|writing|create|put up|do|begin|open)(?: up)? (?:a|another|my next)(?: new| quick)? post(?: for me)?(?: (?:real )?quick| now)?$"), ("/feed/?shareActive=true", r"^start(?: writing| typing)? (?:a|another) (?:new )?post$"),
        ("/in/me/", r"\bmy (?:own )?profile\b", r"\b(?:go|open|pull|see|show|bring|take|look at|get|view)\b")),
    "a repo": (
        ("/actions", r"\bbuild status\b|\bstatus of the (?:build|tests)\b"), ("/actions", r"\b(?:tests?|checks|builds?|workflows?|actions?|push|commit)\b", r"\b(?:pass(?:ed|ing)?|fail(?:ed|ing)?|green|red|go|went|running|finish(?:ed)?|done|broken?|broke)\b"), ("/actions", r"^are we green$"), ("/actions", r"^(?:did|does|is|has) (?:it|everything)\b", r"\b(?:pass(?:ed|ing)?|fail(?:ed|ing)?|green|red|building)\b"),
        ("/graphs/traffic", r"\b(?:traffic|visitors?|visits?|views?|clones?)\b", r"\b(?:how|any|check|see|show|what|who|get|getting)\b"), ("/graphs/traffic", LOOKED, ANYONE, r"\b(?:it|this|repo|project)\b"),
        ("/commits", r"\bcommits\b", r"\b(?:last|latest|recent|newest|show|see|what|new)\b"), ("/commits", r"^what did (?:i|we) (?:change|do|push|commit) (?:last|lately|recently|most recently)$"), ("/stargazers", r"\b(?:star|stars|starred)\b", ANYONE), ("/issues", r"\bissues?\b(?! (?:with|in|on)\b)", r"\b(?:any|open|check|see|new|look at)\b"), ("/pulls", r"\b(?:pull requests?|prs?)\b", r"\b(?:any|open|check|see|new|look at)\b"),
        ("", r"\bback to (?:the|my) (?:repo|repository|code|project|main page)\b"), ("", r"\bthe read ?-?me\b(?: file)?$")),
    "github.com": (("/repos", r"\bmy (?:repos|repositories)\b", r"\b(?:where|see|show|go|open|find|list|what)\b"),),
    "netflix.com": (("/browse/my-list", r"\bi(?:'ve)? (?:saved?|added|want(?:ed)?)\b", r"\b(?:watch|shows?|movies?)\b", r"^(?:what|show|the|pull|go|open|see|where)\b"),),
    "finance.yahoo.com": (("/markets/stocks/gainers/", r"^(?!.*\byou\b)", r"\b(?:up|winning|ripping|gaining|flying|green|mooning)\b", r"\b(?:most|biggest|winning|today|top|big)\b", r"\b(?:what|which|who|stocks?)\b"), ("/markets/stocks/losers/", r"\b(?:down|losing|dropping|tanking|falling|red|crashing|crushed|hammered|killed|wrecked|smoked|bleeding)\b", r"\b(?:most|biggest|losing|today|worst|big)\b", r"\b(?:what|which|who|stocks?)\b"),
        ("/markets/stocks/most-active/", r"\b(?:trading|traded|active|volume)\b", r"\bmost\b")),
}
DAY_TALK = set("come comes what what's is are there any anything news calendar event events red folder folders high impact big major important coming out up on the for do does we i have got show me see let go to skip jump back over left later rest of scheduled happening look looks like about how releases release data numbers number economic reports report still due today today's all check pull open just and a move flip turn it looking see seeing".split())
FOR_CLAUDE = re.compile(  # wanting to be told something, or something written, isn't wanting to go somewhere
    r"\b(?:how (?:do|can|could|should|would|to)|why|should|could i|would|think|help|rewrite|improve|better|fix|make my|good|best|ideas?|explain|because|if|tips?|advice|sounds?|about|reply|respond|tell (?:him|her|them)|delete|remove|accept|decline|ignore|apply|withdraw|mean|means|worth|compare|summari[sz]e|draft|using|instead|says|saying|next time)\b", re.I)


PLAIN = set("""a an the is are was were am be been being has have had having do does did done i i've i'm i'd me my we we've our you your it it's its this that these those they they're them there there's here to of on in at for from with and or so just really very yet still now
    today tonight lately recently week weekend month yesterday day days hour hours morning far ever since then all any some new newest old last latest recent past other more many much lot lots how how's how'd what what's which who who's where where's can could will let let's see show check look get gets got getting gotten give go goes going gone
    pull open up down out over back bring take took tell know want wanna need gonna gotta please real quick quickly right away anyone anybody someone somebody anything everything everybody people person folks own whole else okay ok good well made make posted wrote written put up section page tab waiting even count total number numbers yours mine one ones not no 's 'd 're 've""".split())


def nothing_else(said, needs):
    """True when every word is one of the plain ones or one that settled it. "Set a notification for my meeting" has the word, and it's about a meeting."""
    left = said.lower()
    for need in needs:
        left = re.sub(need, " ", left, flags=re.I)
    return all(word in PLAIN for word in re.findall(r"[a-z0-9'\-]+", left))


def second_look(text):
    """("url", address) for "did it pass?" on GitHub or "has anybody looked at my profile?" on LinkedIn: what has to be said for it to be that one is said, and nothing else is."""
    front = controls.FRONT
    page = front.get("page") or ""
    if controls.CLAUDE_APP.search(front.get("app") or ""):
        return None
    said = re.sub(rf"{LAST}$", "", re.sub(rf"^{FIRST}", "", plain(text), flags=re.I), flags=re.I).strip(" ,.?!")
    said = re.sub(r"\b(check|see|find out|tell me) (?:if|whether)\b", r"\1", re.sub(r"\bdoing (?:good|better|okay|ok)$", "doing", said, flags=re.I), flags=re.I)
    for site, places in BY_WORDS.items():
        called = SITES[site][0] if site in SITES else r"\0"
        here = bool(repo(page)) if site == "a repo" else on_it(page, site)
        named = site in SITES and re.search(rf"\b(?:{called})\b", said, re.I)
        if not here and not named:
            continue
        rest = without(re.sub(r"^(?:go |just )+(?=see|check|look)", "", said, flags=re.I), called) if named else said
        if not 2 <= len(rest.split()) <= 11 or FOR_CLAUDE.search(rest):
            continue
        for address, *needs in places:
            if all(re.search(need, rest, re.I) for need in needs) and nothing_else(rest, needs):
                return to_page(repo(page) + address if site == "a repo" else home_of(site) + address)
    on_a_chart = page.startswith("https://www.tradingview.com/chart") and re.search(r"\b(?:news|coming out|comes? out|releases?|reports?|data|red folder|high impact|economic|on the calendar)\b", said, re.I)  # there, "tomorrow" alone is about the chart
    when = re.search(rf"\b({'|'.join(WHEN)})\b", said, re.I) if on_it(page, "forexfactory.com") or on_a_chart else None
    if when and len(said.split()) <= 10 and all(word in DAY_TALK for word in re.sub(re.escape(when[1]) + r"(?:'s)?", " ", said.lower()).split()):
        return "url", f"https://www.forexfactory.com/calendar?{WHEN[when[1].lower()]}"
    return None


def to_page(address):
    import commands

    if "shareActive" in address:
        commands.NOTES[address] = "Here's a new post. Write away, and the Post button is yours."
    return "url", address


# ---------------------------------------------------------------- "go to my trips", on any site

BUY, ACCOUNT, STAYS, SAVED = ("cart", "bag", "basket", "shopping cart", "shopping bag", "view cart", "view bag", "view basket"), ("account", "profile", "account settings", "account overview", "view profile", "account and lists"), ("trips", "bookings", "reservations", "travel", "stays", "trips and bookings"), ("saved", "favorites", "favourites", "wish list", "wishlist", "saved items", "likes", "save for later")
CLASSES, BOUGHT = ("courses", "classes", "learning", "course list", "enrolled courses", "enrolled"), ("orders", "order history", "purchases", "purchase history", "orders and returns", "returns and orders", "order status")
CALLED = {  # {what you'd say: what a site might call it}
    **{name: BUY for name in ("cart", "shopping cart", "bag", "shopping bag", "basket")}, **{name: ACCOUNT for name in ("account", "profile")}, **{name: STAYS for name in ("trips", "bookings", "reservations", "stays")},
    **{name: SAVED for name in ("favorites", "favourites", "wish list", "wishlist", "saved items", "saved stuff", "saved homes", "saved listings", "saved recipes", "saved articles", "saved searches")}, **{name: CLASSES for name in ("courses", "classes")}, **{name: BOUGHT for name in ("orders", "order history", "purchases")},
    "grades": ("grades", "gradebook", "grade book", "scores"), "assignments": ("assignments", "homework", "to do"), "rewards": ("rewards", "points", "loyalty", "perks"), "points": ("points", "rewards", "loyalty"), "dashboard": ("dashboard", "overview", "home"), "library": ("library", "collection"),
    "membership": ("membership", "plan", "subscription"), "plan": ("plan", "membership", "subscription"), "subscription": ("subscription", "subscriptions", "plan", "membership"), "subscriptions": ("subscriptions", "subscription"), "appointments": ("appointments", "visits", "appointments and visits"), "tickets": ("tickets", "orders"), "teams": ("teams", "team"), "team": ("team", "teams", "roster"),
    "tee times": ("tee times", "reservations", "bookings"), "rounds": ("rounds", "scores", "scorecards"), "handicap": ("handicap", "handicap index"), "gift cards": ("gift cards", "gift card"), "coupons": ("coupons", "offers", "deals", "clipped coupons"), "offers": ("offers", "deals", "coupons"), "prescriptions": ("prescriptions", "pharmacy", "medications"),
}
ALSO = "league|matchup|roster|lineup|bracket|watch ?list|collections|projects|applications|activity|addresses|listings|reviews|recipes|registry|benefits|transcript|designs|templates|workouts|stats|history|watch history|scorecards|courses taken|syllabus|discussions|quizzes|submissions|resume|resumes|store|shop|deliveries|returns|statements"
THINGS = rf"(?:{'|'.join(sorted(map(re.escape, CALLED), key=len, reverse=True))}|{ALSO})"
WHICH = r"(?:(?:upcoming|current|past|old|recent|next|own|whole|saved) )*"
OF_YOURS = re.compile(rf"{GO} the (?P<n3>{THINGS}) (?:that )?(?:i've|i have|i got|i) (?:got |have )?(?:coming up|booked|saved|made|placed|left)|(?:{GO} |where(?:'s| is| are) |what(?:'s| is) in )?(?:to )?my {WHICH}(?P<n>{THINGS}){PAGE}|what {WHICH}(?P<n2>{THINGS}) (?:do|have) i (?:have|got)(?: (?:coming up|booked|left|saved))?", re.I)
NOT_THERE = re.compile(r"(?:^|\.)(?:google|youtube|tradingview|apple|spotify)\.com$")  # she has these down already, or they're apps


def of_yours(text):
    """"Go to my trips" on a site she has no list for: ("mine", ("trips", what you said)). It's the page's own link with that name, and when there isn't one Claude gets it."""
    front = controls.FRONT
    page = front.get("page") or ""
    if controls.CLAUDE_APP.search(front.get("app") or "") or not page.startswith("http") or NOT_THERE.search(host(page)):
        return None
    text = re.sub(r"(?<=\w) (?:again|once more|one more time)(?: please)?(?=[\s.?!]*$)", "", text, flags=re.I)
    found = OF_YOURS.fullmatch(re.sub(rf"{LAST}$", "", re.sub(rf"^{FIRST}", "", plain(text), flags=re.I), flags=re.I).strip(" ,.?!"))
    return ("mine", ((found["n"] or found["n2"] or found["n3"]).lower(), text.strip())) if found else None


def bare(title):
    """"My Cart (2 items)" -> "cart"."""
    title = re.sub(r"\(?\b\d+\b\+?(?: (?:items?|new|unread))?\)?", " ", title.lower().replace("&", " and "))
    return " ".join(re.sub(r"^(?:go to |view |see |open |show )?(?:my|your|the)? ?|[^a-z0-9 ]", " ", " ".join(title.split())).split())


def theirs(name, titles):
    """Which of these names on the page is the one you mean, by its place in the list, or None. "Add to cart" never is."""
    wanted = CALLED.get(name, (name, name.rstrip("s")))
    plain_ones = [bare(title) for title in titles]
    for want in dict.fromkeys((name, *wanted)):
        for place, title in enumerate(plain_ones):
            if title == bare(want):
                return place
    return next((place for place, title in enumerate(plain_ones) if len(title.split()) <= 3 and re.match(rf"(?!add\b|remove\b|sign\b|log\b|create\b|delete\b|empty\b|clear\b)(?:\w+ )?{re.escape(name)}\b", title)), None)


def signed_out(names):
    """True when the page offers to sign you in."""
    return any(re.fullmatch(r"(?:hello,? )?(?:log|sign)[ -]?(?:in|on)(?: ?(?:or|/|,|&) ?(?:sign|log|register|join|create)[\w ]*| account & lists)?", name.strip(), re.I) for name in names)


def go_to_yours(found):
    """Follows the link. "ask" when the page has none, and you're signed in as far as she can tell."""
    import buttons
    import links
    import mac
    import safari
    import screen

    name, _ = found
    tab = safari.front_tab()
    if not tab or not tab["address"].startswith("http") or links.hands_off(tab["address"]):
        mac.tell("I don't press things on trading or banking sites. That one's yours." if tab else "Open the page in Safari first.")
        return False
    there = [link for link in safari.read_page(tab) if len(link.title.split()) <= 8]
    choice = theirs(name, [link.title for link in there])
    open_already = next((one for one in safari.read_tabs() or [] if not one["current"] and re.search(rf"\bmy {re.escape(name)}\b", one["title"], re.I)), None) if choice is None else None
    if open_already and safari.go_to(open_already):
        mac.tell(f"Switched to {tabs.called(open_already['address'], open_already['title'])[0]}")
        return True
    if choice is not None and not links.hands_off(there[choice].address) and safari.go_to(tab, there[choice].address):
        mac.tell(f"Opening your {name}")
        safari.TRAIL.append((tab["address"], there[choice].address))
        return True
    place = mac.front()
    app = screen.ready(place)
    if app is None:
        return False
    showing = [thing for thing in buttons.things(app) if thing.role in buttons.PRESS and 0 < len(thing.name) < 60]
    choice = theirs(name, [thing.name for thing in showing])
    if choice is not None and screen.fine_to_press(app, showing[choice], place):
        mac.tell(f"Pressing \"{showing[choice].name[:50]}\"")
        mac.wait_for_your_hand()
        return buttons.press(showing[choice])
    if signed_out([thing.name for thing in showing]):
        mac.tell(f"It looks like you're signed out here, so I can't get to your {name}. Sign in, and ask me again.", 7)
        return False
    if not mac.OUT_LOUD:
        mac.tell(f"I don't see a link to your {name} on this page.")
    return "ask"


# ---------------------------------------------------------------- which tab

def spot(page):
    parts = urlsplit(page)
    return parts.netloc.lower(), parts.path.rstrip("/")


THERE = {spot(home_of(site) + address) for site, (_, pages) in SITES.items() for _, address in pages}  # (host, path) of every one of them
FINE_TO_LEAVE = re.compile(  # and where those turn into something else: your own name in place of "me"
    r"https://(?:www\.linkedin\.com/(?:$|feed(?:/\w+)?/?$|in/[^/]+/?$|in/[^/]+/recent-activity/|creator/|analytics/|jobs/|jobs-tracker/|my-items/|mynetwork/|search/|notifications/)|github\.com/[\w.-]+/[\w.-]+/?$|github\.com/[\w.-]+/[\w.-]+/(?:issues|pulls|actions|commits(?:/[\w./-]+)?|releases|settings|forks|pulse|stargazers|branches|wiki|discussions|graphs/\w+)/?$"
    r"|github\.com/[\w.-]*/?(?:\?tab=\w+)?$|www\.forexfactory\.com/(?:calendar|news|forums|trades|market(?:/\w+)?)?/?(?:\?.*)?$|www\.netflix\.com/(?:browse|latest)|www\.reddit\.com/(?:r/[^/]+/?|user/[^/]+/?(?:\w+/?)?)?$|calendar\.google\.com/calendar/(?:u/\d/)?r/?(?:day|week|month|year|agenda)?(?:/[\d/]+)?$)")


def is_one(page):
    """True for a page of one of these sites that can go in the tab you already have there. Something you're writing gets a tab of its own."""
    return "shareActive" not in page and "/submit" not in page and "/intent/" not in page and "action=TEMPLATE" not in page and page != "https://github.com/new" and (spot(page) in THERE or bool(repo(page)) and bool(FINE_TO_LEAVE.match(page)) or "forexfactory.com/calendar" in page or "/jobs/search/" in page and "linkedin.com" in page)


def can_leave(page):
    """True when a tab shows one of these pages, so going to another one there loses nothing."""
    return bool(FINE_TO_LEAVE.match(page)) or spot(page) in THERE and not re.search(r"/messag|/direct/|/chat|/render|/new$|/submit", urlsplit(page).path)
