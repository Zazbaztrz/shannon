"""Filling in an email or a post by voice, one box at a time or all at once.

    "Make the subject stocks", "type into recipients Taylor", "in the message write let's plan for another class"
    "To Taylor, subject stocks, and in the message say let's plan for another class"

It puts the cursor in the box you named, makes sure it's really there, and types. It never sends anything: that's yours to press.
"""
import re
import time

import controls

THE = r"(?:the |my |that |this |your |a )?"
PART = r"(?: (?:line|field|box|bar|part|section|area|spot))?"
BOXES = {
    "subject": rf"subjects?{PART}|title{PART}|headline{PART}",
    "bcc": rf"b ?c ?c{PART}", "cc": rf"c ?c{PART}",
    "to": rf"recipients?'?s?(?: list)?{PART}|receivers?{PART}|(?:to|two|2)[ \-](?:line|field|box|part|section)",
    "message": rf"(?:(?:message|e-?mail|mail|main) )?(?:body|paragraph)s?(?: text)?{PART}(?: of (?:the|my|this) (?:e-?mail|message))?|message{PART}|text (?:box|field|area)|(?:e-?mail|mail) itself",
    "comment": rf"comments?{PART}", "caption": rf"caption{PART}", "description": rf"description{PART}", "reply": rf"reply{PART}",
}
BOX = "|".join(f"(?P<{name}>{words})" for name, words in BOXES.items())
ANY_BOX = "|".join(BOXES.values())
SAY = r"(?:(?:let's |have it |make it |i want (?:it )?to |it should |just |please )?(?:type|put|write|right|say|says|enter|add|insert)(?: in)?)"  # "write" is often heard as "right"
SO = r"(?:(?:ok|okay|now|then|and|also|next|so|alright|i guess|i think|let's|can you|could you|please|just|go ahead and)[\s,]+)*"
Q = r"(?P<q>\S.*)"
INTO = re.compile(rf"{SO}(?:type|pipe|tape|tight|tied|put|write|right|enter|add|insert|fill)(?: (?:it|this))?(?: in)?[\s,]+(?:into|in to|in|to|inside|under|for|on) {THE}(?:{BOX})(?: with| to say)?[\s,.:]+(?:(?:type|put|write|say)[\s,:]+)?{Q}", re.I)
FILL = re.compile(rf"{SO}fill (?:in |out )?{THE}(?:{BOX}) (?:with|as|to say)[\s,:]+{Q}", re.I)
WORDS_FIRST = re.compile(rf"{SO}(?:{SAY}|set|use|have|make|(?P<but>but|foot))[\s,:]+(?P<q>\S.*?)[\s,.]+(?:in|into|in to|on|as|to|for|under|inside) {THE}(?:{BOX})", re.I)
BOX_FIRST = re.compile(rf"{SO}(?:in|for|on|under|inside|into|from) {THE}(?:{BOX})(?: (?:or|and)(?: (?:from|for|in|on))? {THE}(?:{ANY_BOX}))?(?P<gap>[\s,.:]+)(?P<v>{SAY}[\s,:]+)?{Q}", re.I)
MAKE_IT = re.compile(rf"{SO}(?P<v>make|set|change|switch|update|rename) {THE}(?:{BOX})(?: (?:to say|to read|to be|to|say|read|as|into|be))?[\s,.:]+{Q}", re.I)
IT_IS = re.compile(rf"{SO}{THE}(?:{BOX})(?:(?P<is> (?:is|should be|should say|says|will be|can be|needs to be|needs to say|reads|would be|as))|(?P<gap>[,.:]))[\s,.:]*{Q}", re.I)
SUBJECT = re.compile(rf"{SO}(?:with )?(?:the )?subject(?P<line> line)? {Q}", re.I)
BODY = re.compile(rf"{SO}(?:with )?(?:the )?(?:message|body|paragraph) {Q}", re.I)
TO = re.compile(rf"{SO}(?:(?:(?:address|send|make) (?:it|this|that|the (?:e-?mail|message))(?: out)?|type|put|enter|add|e-?mail|it's|this is)?[\s,]*to|(?:type|put|enter)[\s,]+(?:two|2))[\s,:]+{Q}", re.I)
NOT_WORDS = re.compile(r"(?:of|from|in|on|so|and|make|that|which|line|verb|matter)\b", re.I)  # "change the subject of this sentence"
A_REMARK = re.compile(r"(?:of|from|in|on|at|to|with|for|about|so|and|that|which|is|was|are|were|has|had|have|looks?|needs?|sounds?|seems?|feels?|reads?|should|could|would|will|can|isn't|wasn't|doesn't|didn't|won't|box|field|itself|line|part)\b", re.I)  # "the message is loud and clear"
SOMEONE = re.compile(r"[\w.+-]+@[\w.-]+\.\w+|(?!(?:it|this|that|me|the|a|an|my|your|do|be|go|get|say|see|make|put|page|top|bottom)\b)[A-Za-z][\w.'\-]*(?: (?!(?:and|then|in|on|at|for|about|the|with|make|subject|message)\b)[A-Za-z][\w.'\-]*){0,2}", re.I)
AND_THEN = re.compile(r"(?:[\s,.;]*\b(?:and|then|also|with|next)\b[\s,]*)+|[,.;]\s+", re.I)
COMPOSING = re.compile(r"mail\.google\.com/\S*(?:compose=|view=cm)|outlook\.\S*compose|mail\.yahoo\.com/\S*compose|mail\.proton\.me/\S*compose", re.I)
LOOKS = re.compile(r"(?:(?:a )?(?:little|bit|lot|much|way|even|more|less)(?: bit)? )*(?:bigger|smaller|larger|longer|shorter|better|bold|italic|bolder|wider|centered|catchier|clearer|simpler|stronger|punchier|nicer|different|red|blue|green|black|white|all caps|uppercase|lowercase|more \w+|less \w+|pop|stand out|sound .+)", re.I)


def composing():
    """True with a new email open."""
    return bool(COMPOSING.search(controls.FRONT.get("page") or "")) or controls.FRONT.get("app") == "com.apple.mail"


def tidied(box, words):
    words = words.strip(" ,;:")
    if box in ("to", "cc", "bcc"):
        words = words.strip(" .?!")
        return re.sub(r"\btailor\b", "Taylor", words, flags=re.I) if "@" in words else " ".join(word[:1].upper() + word[1:] for word in re.sub(r"\btailor\b", "Taylor", words, flags=re.I).split())
    if box in ("subject", "caption", "description"):
        words = words.strip(" .") if box == "subject" else words
        return words[:1].upper() + words[1:]
    words = words[:1].upper() + words[1:]
    return words + "." if re.search(r"\w$", words) and len(words.split()) > 2 else words


def one(text, more=False):
    """(which box, the words, True to put them in place of what's there), or None. more: it comes after another box in the same sentence."""
    for asks in (FILL, INTO, BOX_FIRST, MAKE_IT, IT_IS):
        match = asks.fullmatch(text)
        if not match:
            continue
        box = next(name for name in BOXES if match[name])
        if asks is BOX_FIRST and not match["v"] and not re.search(r"[,.:]", match["gap"]):
            continue  # "in the subject of math"
        if asks is IT_IS and box not in ("subject", "to") and (match["gap"] not in (":",) if match["gap"] else not re.search("say|read|should", match["is"], re.I)):
            continue  # "the message is loud and clear"
        if asks is MAKE_IT and (NOT_WORDS.match(match["q"]) or LOOKS.fullmatch(match["q"]) or box in ("comment", "reply") or match["v"].lower() == "rename"):
            continue  # "make the title bigger"
        return box, match["q"], asks is MAKE_IT  # "change the message to ...". Otherwise what you've written stays
    if composing():
        as_it = re.fullmatch(rf"{SO}(?:put|set|make|have|type|write)(?: in)? (?:the |a |my )?subject(?: line)? (?:as|to|to be|to say|be|is) (?P<q>\S.*)", text, re.I)  # "put subject as weekly update"
        if as_it:
            return "subject", as_it["q"], True
        match = SUBJECT.fullmatch(text)
        if match and not A_REMARK.match(match["q"]):
            return "subject", match["q"], True
        match = BODY.fullmatch(text)
        if match and not A_REMARK.match(match["q"]) and (more or re.match(rf"{SO}(?:with )?the ", text, re.I)):  # "message mom I'm late" is a text
            return "message", match["q"], False
        match = TO.fullmatch(text)
        who = match and SOMEONE.match(match["q"])
        if who and re.match(r"[A-Z]|\S+@", match["q"]) and (who.end() == len(match["q"]) or AND_THEN.match(match["q"], who.end())):
            return "to", match["q"], False
    return None


def parse(text):
    """[("fill", (box, words, instead)), ...] as one action, or None. Only when there's something to fill in: a page, or an email in Mail."""
    if controls.CLAUDE_APP.search(controls.FRONT.get("app") or "") or not ((controls.FRONT.get("page") or "").startswith("http") or controls.FRONT.get("app") == "com.apple.mail"):
        return None
    text = re.sub(r"\s+", " ", text.replace("\u2019", "'")).strip()
    if len(text.split()) > 80:
        return None
    steps = pieces(text)
    if not steps:
        return None
    return steps[0] if len(steps) == 1 else ("steps", steps)


def single(text, more=False):
    """One box, said either way round: "in the subject put stocks" or "put stocks in the subject"."""
    first = one(text, more)
    last = WORDS_FIRST.fullmatch(text) if not first or re.match(rf"{SO}{SAY}\b(?! (?:into|in to|in|to) )", text, re.I) else None
    if last and not (last["but"] and not last["to"]) and not re.fullmatch(r"(?:it|this|that|something|anything|them|a line|a space)", last["q"], re.I):
        first = next(name for name in BOXES if last[name]), last["q"], False
    if not first:
        return None
    box, words, instead = first
    if box == "subject" and re.match(r"(?:bold|bolder|bigger|smaller|larger|cent(?:er|re)(?:ed)?|italics?|underlined?|red|blue|black|green|all caps|capital)\b", words.strip(), re.I):
        return None  # "make the title bold" is how it looks
    return "fill", (box, tidied(box, words), instead or box == "subject" and not re.match(rf"{SO}(?:add|insert)\b", text, re.I))  # a subject is one line, so a new one takes its place


def pieces(text, more=False):
    """The boxes in a sentence, one after the other: "to Casey, subject stocks, and in the message say let's plan for another class"."""
    for join in AND_THEN.finditer(text):
        left = join.start() and single(text[: join.start()], more)
        rest = left and pieces(text[join.end():], True)
        if rest and rest[0][1][0] != left[1][0]:
            return [left] + rest
    whole = single(text, more)
    return [whole] if whole else None


# ---------------------------------------------------------------- doing it

CALLED = {  # what those boxes call themselves
    "subject": ("Subject", "Subject line", "Add a subject", "Title", "Add a title", "Headline"), "to": ("To recipients", "Recipients", "To", "Add recipients", "Send to"), "cc": ("CC recipients", "Cc"), "bcc": ("BCC recipients", "Bcc"),
    "message": ("Message Body", "Message", "Body", "Email body", "Write a message", "Write your message", "Type a message", "Text editor for creating content", "Compose email", "Reply"),
    "comment": ("Add a comment", "Write a comment", "Comment", "Leave a comment", "Join the conversation"), "caption": ("Write a caption", "Caption", "Add a caption"), "description": ("Description", "Add a description"),
    "reply": ("Reply", "Write a reply", "Post your reply", "Message Body"),
}


def the_box(found, box):
    import buttons

    fields = [thing for thing in found if thing.role in buttons.FIELDS]
    for name in CALLED[box]:
        choice = next((thing for thing in fields if thing.name.lower().strip(" *:") == name.lower()), None) or buttons.best(fields, name, "field")
        if choice:
            return choice
    return None


WROTE = {}  # the box Shannon wrote in last, and when


def do(what):
    import hud
    import buttons
    import mac
    import screen

    box, words, instead = what
    place = mac.front()
    app = screen.ready(place)
    if app is None:
        return False
    if not mac.safe_to_type(place):
        return False
    choice = the_box(buttons.things(app), box)
    if not choice and box in ("to", "cc", "bcc"):  # Gmail folds these up into one line
        folded = buttons.best([thing for thing in buttons.things(app) if thing.role not in buttons.FIELDS], "Recipients")
        if folded:
            buttons.press(folded)
            time.sleep(0.3)
            choice = the_box(buttons.things(app), box)
    name = {"to": "recipients", "cc": "Cc", "bcc": "Bcc"}.get(box, box)
    if not choice:
        hud.tell(f"I don't see a box for the {name} here." + (" Say \u201cclick compose\u201d first." if "mail.google.com" in place["page"] else ""), 7)
        return False
    mac.wait_for_your_hand()
    if not buttons.put_cursor_in(app, choice):
        hud.tell(f"I couldn't get the cursor into the {name}. Click in it, then say \u201ctype\u201d and the words.", 7)
        return False
    who = mac.email_for(words) if box in ("to", "cc", "bcc") and "@" not in words else (None, None)
    if who[1]:
        words = who[1]
    there = buttons.words(buttons.ask(choice.element, "AXValue")[0])
    if there and (instead or box == "subject"):
        mac.press(*(("a", "command") if instead else ("right", "command")))
        time.sleep(0.05)
    more = there and not instead and (box == "subject" or WROTE.get("in") == (box, place["page"]) and time.time() - WROTE["time"] < 120)  # right after what's there
    words = mac.with_lines(words) if box == "message" else words
    if not mac.paste(f" {words}" if more else words):
        return False
    WROTE.update({"in": (box, place["page"]), "time": time.time()})
    mac.TYPED = time.time()
    hud.tell(f"To {who[0]}, {who[1]}" if who[1] else f"{words} is in. If the list shows them, pick the right one." if box in ("to", "cc", "bcc") and "@" not in words else f"{name[:1].upper()}{name[1:]}: {words[:80]}", 5)
    return True


DOES = {"fill": do}
