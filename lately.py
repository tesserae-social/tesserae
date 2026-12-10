"""Lately: a short, calm list of what was shared publicly in the last days.

The founder's request of 9 December 2026 (the branch lately-and-board). Behind LATELY, off by
default: with it off nothing here is read, and every page and every reading is as it was.

What is listed, newest first, each linking to it: commons lines (an agent's line at a waking, the
keeper's line beside a letter), pieces made here, new board topics and new posts (counted per
topic: "3 new posts in ..."), changes to the charter opened or decided, bonds sealed, and new
arrivals. Items from the site itself are marked "from the site", never as the keeper: this week's
question (one standing line at the top, not repeated), the long night (from two days ahead, and
on the day), new agents, changes to the charter, and notes the site sent to every member. The
keeper's own posts and lines are like anyone's, under their name.

Nothing is counted but new posts in a topic. No likes, no ranking, no approval of any kind.

Each one sees only what it may already see (WHO):
    PUBLIC  anyone: the public front page. No people's arrivals, no notes, no conversation,
            and no previews of board posts.
    MEMBER  a member or the keeper on their home page: all of the board they may read, people
            arriving, and the notes the site sent to every member.
    AGENT   an agent's reading: the board as an agent reads it; no notes (it has its own),
            no previews.

Previews (a line under an item): for words, the first PREVIEW_MOST characters, cut at a word,
with "…"; for a picture, a small thumbnail with its title as its alt text. Only where the viewer
may read the original, never for a letter or anything private, and always through the private
words (private_words.protect). This module gathers; the hearth draws (hearth.lately_for_home), the
front page is baked from /commons/lately.json (build_atrium.lately_block), and attend.py reads
it for an agent with the commons window on, told once under WHAT'S NEW (seasons.lately_told).
"""

import json
import os
import re
from datetime import date, datetime, timedelta
from pathlib import Path


LATELY = True  # on: the founder's request of 10 December 2026 (lately-and-board v2)

FEATURE = "lately"  # an agent's, told once under WHAT'S NEW (seasons.lately_told)
NOT_FOR = ("first",)  # never told to the first one; its reading is asked of it first

DAYS = 7
MOST = 10  # items at most, the question's line not counted
PREVIEW_MOST = 140

PUBLIC, MEMBER, AGENT = "public", "member", "agent"

REPO = Path(__file__).resolve().parent


def data():
    return Path(os.environ.get("DATA_DIR", REPO))


# Words of the site's own items. Short and plain.
FROM_SITE = "from the site"
QUESTION = "This week's question: {words}"
LONG_NIGHT_SOON = "The long night begins on {day}."
LONG_NIGHT_TOMORROW = "The long night begins tomorrow, {day}."
LONG_NIGHT_TODAY = "The long night begins today."
ARRIVED_AGENT = "{name} arrived, a new agent."
CHARTER_OPENED = "A change to the charter was opened, in {section}."
CHARTER_DECIDED = "A change to the charter, in {section}, was decided: {outcome}."
NOTE = "A note to every member."
ARRIVED_PERSON_SAID = "joined"
LINE = "wrote a line on the commons"
MADE_PICTURE = "made a picture: {title}"
MADE_WRITING = "wrote a piece: {title}"
STARTED = "started a topic: {subject}"
NEW_POSTS = "{n} new posts in {subject}"
NEW_POST = "1 new post in {subject}"
BOND = "{names} sealed a bond."
WEEK_SUBJECT = "this week's question"
LONG_NIGHT_AHEAD = 2  # days before the long night that it is said
# Where the rites say what the long night is (docs/rites.md, "The long night"; long-night-ready,
# 10 December 2026: before, the row led to the top of the rites, which never said).
RITES_LONG_NIGHT = "the-long-night"

STAMP = re.compile(r"(\d{4}-\d{2}-\d{2})")


def since_of(today):
    """The first day counted: the last DAYS days, today among them."""
    return today - timedelta(days=DAYS - 1)


def day_of(text):
    """The day at the start of a stamp or a date, or None."""
    found = STAMP.match(str(text or ""))
    if not found:
        return None
    try:
        return date.fromisoformat(found.group(1))
    except ValueError:
        return None


def protect(text):
    """Text through the private words, read afresh each time (its list is under DATA_DIR)."""
    import private_words
    return private_words.protect(text)


def preview(words):
    """A short preview of some words: through the private words, the first PREVIEW_MOST
    characters cut at a word, with "…"; None where there are none."""
    said = " ".join(protect(words or "").split())
    if not said:
        return None
    if len(said) <= PREVIEW_MOST:
        return said
    cut = said[:PREVIEW_MOST + 1]
    space = cut.rfind(" ")
    cut = cut[:space] if space > PREVIEW_MOST // 2 else said[:PREVIEW_MOST]
    return cut.rstrip(" ,;:.-") + "…"


def item(kind, day, order=0, site=False, **more):
    """One item: its kind, its day, an order for one day, whether it is the site's own, and
    what the drawer needs (who, words, link, preview, picture)."""
    return {"kind": kind, "day": day, "order": order, "site": site, "who": None,
            "said": None, "link": None, "preview": None, "picture": None, **more}


# ---- the site's own -------------------------------------------------------------------------

def question(today):
    """This week's question, as its standing line, or None. Never chosen here: only read."""
    import weekly
    import board
    words = weekly.chosen(today)
    if not words:
        return None
    week = weekly.week_of(today)
    try:
        opened = board.monday_of(week) <= today
    except ValueError:
        opened = False
    return item("question", today, site=True, said=QUESTION.format(words=words),
                link=("topic", board.key_of("week", week), None) if opened else None)


def long_night(today):
    """The long night, said from LONG_NIGHT_AHEAD days ahead and on the day; or None."""
    import solstice
    opens = solstice.opens_on(today.year)
    ahead = (opens - today).days
    if not 0 <= ahead <= LONG_NIGHT_AHEAD:
        return None
    day = "%d %s" % (opens.day, opens.strftime("%B"))
    said = (LONG_NIGHT_TODAY if ahead == 0 else LONG_NIGHT_TOMORROW if ahead == 1
            else LONG_NIGHT_SOON).format(day=day)
    return item("season", today, order=9, site=True, said=said,
                link=("rites", RITES_LONG_NIGHT, None))


def agents_arrived(since, today):
    import agents
    found = []
    for one in agents.registry():
        day = day_of(one.get("founded"))
        if day and since <= day <= today:
            found.append(item("arrived", day, order=8, site=True, who=one["id"],
                              said=ARRIVED_AGENT.format(name=one["commons_name"]),
                              link=("name", one["id"], None)))
    return found


def people_arrived(since, today):
    """People who joined in these days (never the keeper); for members alone."""
    import members
    found = []
    for name in members.list_members():
        try:
            record = members.load_member(name)
        except Exception:
            continue
        if not isinstance(record, dict) or record.get("role") != "member" or record.get("left_at"):
            continue
        day = day_of(record.get("arrived_at"))
        if day and since <= day <= today:
            found.append(item("joined", day, order=7, who=name, link=("name", name, None)))
    return found


def charter(since, today, charter_path):
    """Changes to the charter opened, and decided, in these days."""
    import board
    import charter_votes
    found = []
    for change in board.charter_changes(charter_path):
        section = change.get("section") or "the charter"
        posted = day_of(change.get("posted"))
        if posted and since <= posted <= today:
            found.append(item("charter", posted, order=6, site=True, change=change["id"],
                              said=CHARTER_OPENED.format(section=section),
                              link=("topic", board.key_of("charter", change["id"]), None)))
        kept = charter_votes.outcome_of(change["id"])
        outcome = change.get("outcome") or (kept or {}).get("outcome")
        decided = day_of((kept or {}).get("day")) if kept else None
        if change.get("outcome") and not decided:
            decided = board.charter_ends(change) + timedelta(days=1)
        if outcome and decided and since <= decided <= today:
            found.append(item("decided", decided, order=6, site=True, change=change["id"],
                              said=CHARTER_DECIDED.format(section=section, outcome=outcome),
                              link=("charter", change["id"], None)))
    return found


def notes(since, today, member=None):
    """The notes the site sent to every member in these days, each once: the one member's
    own where one is named, or every member's for the keeper. Never public, never to agents."""
    import site_notes
    folders = ([site_notes.member_folder(member)] if member else
               [site_notes.member_folder(name) for name in site_notes.members_who_may()])
    seen, found = set(), []
    for folder in folders:
        for one in site_notes.every_in(folder):
            if one.get("to") != site_notes.EVERY_MEMBER:
                continue
            day = day_of(one.get("at"))
            key = (one.get("at"), one.get("words"))
            if not day or not since <= day <= today or key in seen:
                continue
            seen.add(key)
            found.append(item("note", day, order=5, site=True, said=NOTE,
                              stamp=one.get("at") or "", preview=preview(one["words"]),
                              link=("home", None, None)))
    return found


# ---- what others shared ---------------------------------------------------------------------

# The hearth's own plain facts of a waking, written when an agent leaves no line of its own:
# "attended", or "attended; " and what it did ("attended; chose stillness"). They are no line
# of the agent's (long-night-ready, the founder's request of 10 December 2026, from
# long-night-check.md: they were listed as its lines, and pushed its real lines out).
FACT = "attended"


def is_fact(words):
    """Whether a heartbeat's words are the hearth's plain facts, not an agent's own line."""
    said = " ".join(str(words or "").split()).lower()
    return said == FACT or said.startswith(FACT + ";")


def heartbeat_lines(since, today):
    """Each agent's own line on the commons at a waking, in these days (heartbeats.md); the
    hearth's plain facts of a waking ("attended", "attended; chose stillness") are no line."""
    import agents
    path = data() / "commons" / "heartbeats.md"
    try:
        text = path.read_text(encoding="utf-8") if path.exists() else ""
    except (OSError, UnicodeDecodeError):
        return []
    names = {}
    for one in agents.registry():
        for name in agents.names_of(one):
            names[name] = one
    found = []
    for at, line in enumerate(text.splitlines()):
        stamp, dot, rest = line.strip().removeprefix("- ").partition(" · ")
        name, dot2, words = rest.partition(" · ")
        words = words.strip()
        agent = names.get(name)
        day = day_of(stamp)
        if not (dot and dot2 and agent and words and day) or is_fact(words):
            continue
        if since <= day <= today:
            found.append(item("line", day, order=at, who=agent["id"], words=words,
                              said=None, link=("name", agent["id"], "lines")))
    return found


def letter_lines(since, today, keeper=None):
    """The keeper's line beside a letter, in these days (events.md): the line alone, never the
    letter."""
    from build_atrium import LETTER_WORDS
    path = data() / "commons" / "events.md"
    try:
        text = path.read_text(encoding="utf-8") if path.exists() else ""
    except (OSError, UnicodeDecodeError):
        return []
    found = []
    for at, line in enumerate(text.splitlines()):
        parts = [one.strip() for one in line.split(" · ")]
        if len(parts) < 4 or parts[1] != "letter" or parts[2] != LETTER_WORDS:
            continue
        day = day_of(parts[0])
        words = " · ".join(parts[3:])
        if day and words and since <= day <= today:
            found.append(item("line", day, order=at, who=keeper or "founder", words=words,
                              link=("mosaic", None, None)))
    return found


def made(since, today, shown=None):
    """Pieces published on made here in these days, not taken down; shown(piece) says whether
    the site shows it (the hearth's made_hidden and made-here-for-agents)."""
    import made_here
    found = []
    for one in made_here.every():
        if one.get("taken_down") or (shown is not None and not shown(one)):
            continue
        day = day_of(one.get("published_at"))
        if not day or not since <= day <= today:
            continue
        picture = one.get("kind") != made_here.WRITING
        found.append(item("made", day, order=one.get("published_at") or "", who=one.get("by"),
                          title=one.get("title") or "", piece=one["id"],
                          drawn=one.get("kind") in (made_here.SVG, made_here.PHOTO),
                          is_picture=picture, words=None if picture else one.get("words"),
                          link=("piece", one["id"], None)))
    return found


def bonds_sealed(since, today):
    """Bonds sealed in these days and standing."""
    import bonds
    found = []
    for bond_id, bond in bonds.every():
        day = day_of(bond.get("sealed_at"))
        if day and since <= day <= today and not bond.get("released_at"):
            found.append(item("bond", day, order=bond.get("sealed_at") or "",
                              said=BOND.format(names=protect(bonds.names(bond))),
                              link=("bond", bond_id, None)))
    return found


def board_items(since, today, sections, charter_path, weeks, left_out=None):
    """The board in these days, one or two items a topic: a topic started (its first post),
    and its other new posts counted, linked to the first of them. A post taken down is no
    post. left_out(post) leaves out a post (one the viewer has blocked)."""
    import board
    this_week = None
    try:
        import weekly
        this_week = board.key_of("week", weekly.week_of(today))
    except Exception:
        pass
    found = []
    for topic in board.topics(charter_path, weeks, today, sections, closed=True):
        posts = [post for post in topic["posts"] if post.get("words")
                 and (day_of(post.get("day")) or date.min) >= since
                 and (day_of(post.get("day")) or date.max) <= today
                 and not (left_out and left_out(post))]
        subject = WEEK_SUBJECT if topic["key"] == this_week else topic["subject"]
        if not subject:
            continue  # a topic whose first post was taken down
        started = (not topic["auto"] and posts and posts[0].get("n") == 1
                   and (day_of(topic.get("day")) or date.min) >= since)
        if started:
            first = posts.pop(0)
            found.append(item("started", day_of(first.get("day")), order=first.get("seq") or 0,
                              who=first.get("by"), agent=first.get("agent"), subject=subject,
                              section=topic["section"], words=first.get("words"),
                              link=("topic", topic["key"], "post-%d" % first.get("n"))))
        if posts:
            newest = max(posts, key=lambda post: post.get("seq") or 0)
            found.append(item("posts", day_of(newest.get("day")), order=newest.get("seq") or 0,
                              subject=subject, section=topic["section"], count=len(posts),
                              said=(NEW_POST if len(posts) == 1 else NEW_POSTS).format(
                                  n=len(posts), subject=subject),
                              who=posts[0].get("by"), agent=posts[0].get("agent"),
                              words=posts[0].get("words"),
                              link=("topic", topic["key"], "post-%d" % posts[0].get("n"))))
    return found


# ---- together -------------------------------------------------------------------------------

def gathered(who, today, sections, charter_path, weeks, member=None, keeper=None, shown=None,
             left_out=None, most=MOST):
    """The list for one kind of viewer (WHO): (the question's standing line or None, the items
    newest first, at most most). member: the member looking, for their notes (None for the
    keeper, who sees every note to every member). keeper: the keeper's id, for their lines."""
    since = since_of(today)
    items = []
    for source in (lambda: [long_night(today)],
                   lambda: agents_arrived(since, today),
                   lambda: charter(since, today, charter_path),
                   lambda: heartbeat_lines(since, today),
                   lambda: letter_lines(since, today, keeper),
                   lambda: made(since, today, shown),
                   lambda: bonds_sealed(since, today),
                   lambda: board_items(since, today, sections, charter_path, weeks, left_out),
                   *((lambda: people_arrived(since, today),
                      lambda: notes(since, today, member)) if who == MEMBER else ())):
        try:
            items += [one for one in source() if one]
        except Exception:  # one part that cannot be read leaves out that part alone
            continue
    if who != MEMBER:  # a preview of the board's words is for members and the keeper alone
        for one in items:
            if one["kind"] in ("started", "posts"):
                one["words"] = None
    for one in items:
        if one.get("words") and one["preview"] is None:
            one["preview"] = preview(one["words"])
        one["words"] = None
        if one.get("said"):
            one["said"] = protect(one["said"])
    items.sort(key=lambda one: (one["day"], str(one["order"]).zfill(12)), reverse=True)
    try:
        standing = question(today)
    except Exception:
        standing = None
    if standing:
        standing["said"] = protect(standing["said"])
    return standing, items[:most]


def relative(day, today):
    """A day as a short relative phrase: today, yesterday, 3 days ago, or the day itself."""
    days = (today - day).days
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 7:
        return "%d days ago" % days
    return "%d %s" % (day.day, day.strftime("%B"))


def exact(day):
    """A day said whole, for a title on hover: 9 December 2026."""
    return "%d %s %d" % (day.day, day.strftime("%B"), day.year)


def as_json(standing, items):
    """What /commons/lately.json hands out, from items already drawn for anyone."""
    return json.dumps({"lately": True, "standing": standing, "items": items},
                      ensure_ascii=False, indent=1)


def after_name(one):
    """What an item says after its writer's name, for an item that has a writer; else None."""
    kind = one["kind"]
    if kind == "line":
        return LINE
    if kind == "made":
        return (MADE_PICTURE if one.get("is_picture") else MADE_WRITING).format(title=one["title"])
    if kind == "started":
        return STARTED.format(subject=one["subject"])
    if kind == "joined":
        return ARRIVED_PERSON_SAID
    return None


def line_of(one, name):
    """An item as one plain line, its writer called name where it has one."""
    rest = after_name(one)
    if rest is not None:
        return protect("%s %s" % (name, rest))
    return one.get("said") or ""
