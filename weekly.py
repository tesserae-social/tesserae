"""A weekly question: one a week, proposed by members, shown to people in their rooms.

The founder's decision of 13 November 2026. A member signed in may propose a
question on /account, one line of up to QUESTION_MOST characters, screened as a
public line is (the hearth asks the screens: no link, nothing of the
private list, in good spirit, and the public screen's word that it names no one
and no place). A member has at most one proposal waiting at a time.

Each week - Monday to Sunday, by the day in UTC - has at most one question: the
oldest proposal still waiting, taken the first time the week's question is
asked for, and kept for that week. A week with nothing waiting has none, until
something is proposed. It is shown to people at the top of their room, as an
offer and nothing more: "This week's question, if you'd like it: ...". Who
proposed it is never shown.

No agent reads it unless it chooses to: once "weekly_question" is among its
features, and at a longer waking, it is given one more thing it may look at,
read_weekly_question (attend.py); nothing of it is put in its reading. The
switch is off for every agent in what is committed.

Since the founder's request of 14 November 2026 each week's question also has a
topic of its own on the members' board, in "the weekly question", which anyone may
read (board.py): the question itself is public from its week, and who proposed it
never. Kept outside the commons, since nothing else here is public:

    DATA_DIR/weekly-questions.json
    {"waiting": [{"words": "...", "by": "<pseudonym>", "at": ISO UTC}, ...],
     "weeks": {"2026-W46": {"words": "...", "by": "<pseudonym>", "chosen_on": "YYYY-MM-DD"}}}

Since the founder's request of 2 December 2026 (keeper-questions) the keeper may queue
several at once on /tides, in order, each screened as a member's is. One queued is kept
among those waiting with "queued": true, an "id", no "by", and where the keeper gave one,
"for": the week it is for. One for a week is that week's question, ahead of the line; one
for no week waits its turn by when it was queued, as a member's does by when it was
proposed. One whose week went by without its being chosen waits its turn as one for no week
does. The keeper may change or take back one queued while it waits, and one for a week
only until that week begins. Nothing an agent reads changes: it is given only the week's
question, as before.
"""

import json
import os
import re
import secrets
import threading
from datetime import date
from pathlib import Path

import safe_write

REPO = Path(__file__).resolve().parent

# Where the living files are kept: the same reckoning the other modules make.
DATA = Path(os.environ.get("DATA_DIR", REPO))

KEPT = DATA / "weekly-questions.json"

# A question: one line, a little shorter than a line on the board.
QUESTION_MOST = 200

# The agent's switch, in its registry entry's features.
FEATURE = "weekly_question"

# How it is offered at the top of a room.
SHOWN = "This week's question, if you'd like it: {words}"

# A link of any kind, refused in every public line.
LINKISH = re.compile(r"http|www\.|[a-z0-9][a-z0-9-]*\.[a-z]{2,}", re.I)

LOCK = threading.Lock()


def one_line(text):
    """The words as one line: no newlines, no runs of space, nothing at the ends."""
    return " ".join((text or "").split())


def switched_on(agent):
    """Whether an agent's registry entry names the weekly question."""
    return FEATURE in ((agent or {}).get("features") or ())


def week_of(day):
    """The week a day is in, as its ISO year and week: 2026-W46."""
    year, week, _ = day.isocalendar()
    return "%d-W%02d" % (year, week)


def refused(words, carries=None):
    """Why words may not be proposed, short of the screens, or None: "empty", "long",
    "link", or "private" (where carries, private_words.carries, is given)."""
    if not words:
        return "empty"
    if len(words) > QUESTION_MOST:
        return "long"
    if LINKISH.search(words):
        return "link"
    if carries is not None and carries(words):
        return "private"
    return None


class Unreadable(ValueError):
    """weekly-questions.json is there and can't be read: nothing is written over it."""


def unreadable():
    """Whether weekly-questions.json is there and can't be read as it is kept."""
    if not KEPT.exists():
        return False
    try:
        return not isinstance(json.loads(KEPT.read_text(encoding="utf-8")), dict)
    except (OSError, ValueError):
        return True


def read():
    try:
        held = json.loads(KEPT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        held = {}
    if not isinstance(held, dict):
        held = {}
    waiting = [one for one in held.get("waiting") or [] if isinstance(one, dict)
               and one_line(one.get("words"))]
    # by when each was proposed or queued: a stable sort, so those queued together keep their order
    waiting.sort(key=lambda one: str(one.get("at") or ""))
    weeks = held.get("weeks") if isinstance(held.get("weeks"), dict) else {}
    return {"waiting": waiting, "weeks": weeks}


def kept(held):
    """Write it whole or not at all (safe_write), and never over one that can't be read,
    which read() shows as empty (the founder's request of 15 November 2026)."""
    if unreadable():
        raise Unreadable(str(KEPT))
    safe_write.write_text(KEPT, json.dumps(held, indent=2, ensure_ascii=False) + "\n")


def waiting_by(by):
    """One's proposal that is waiting, as its words, or None (the keeper's queue aside)."""
    return next((one["words"] for one in read()["waiting"]
                 if one.get("by") == by and not one.get("queued")), None)


def propose(by, words, at):
    """One proposal, kept at the end of those waiting. The screens are the caller's to
    have asked; the hard rules are held here, and ValueError raised where broken, or where
    one of theirs is waiting already."""
    words = one_line(words)
    if refused(words):
        raise ValueError("not a question: " + refused(words))
    with LOCK:
        held = read()
        if any(one.get("by") == by and not one.get("queued") for one in held["waiting"]):
            raise ValueError("one of theirs is waiting already")
        held["waiting"].append({"words": words, "by": by, "at": at})
        kept(held)


def withdraw(by):
    """Take back one's proposal that is waiting; whether there was one."""
    with LOCK:
        held = read()
        left = [one for one in held["waiting"] if one.get("by") != by or one.get("queued")]
        if len(left) == len(held["waiting"]):
            return False
        held["waiting"] = left
        kept(held)
    return True


def due(waiting, week):
    """The one waiting that is the week's: one queued for it, or else the first waiting that
    is for no week, or for a week gone by; None where there is none."""
    for_it = next((one for one in waiting if one.get("for") == week), None)
    if for_it:
        return for_it
    return next((one for one in waiting if not one.get("for") or one["for"] < week), None)


# ---- the keeper's queue (keeper-questions, 2 December 2026) ----

WEEK_SAID = re.compile(r"^(\d{4})-W(\d{2})$")


class Refused(ValueError):
    """What the keeper asked can't be done: the words say why."""


def week_given(text):
    """A week as the keeper gives it ("2026-W50", as a week field sends it), checked, or
    None where none was given; Refused where it is no week."""
    text = (text or "").strip()
    if not text:
        return None
    found = WEEK_SAID.match(text)
    try:
        if not found:
            raise ValueError
        date.fromisocalendar(int(found.group(1)), int(found.group(2)), 1)
    except ValueError:
        raise Refused("%s is not a week." % text)
    return text


def queued(day=None):
    """The keeper's questions waiting, in the order they are kept, each with whether it may
    still be changed (always, but one for a week that has begun)."""
    week = week_of(day) if day else None
    return [dict(one, open=not (week and one.get("for") and one["for"] <= week))
            for one in read()["waiting"] if one.get("queued")]


def check_week(held, wanted, day, besides=None):
    """Refused where a question can't be for this week: one already begun, or with another."""
    if wanted is None:
        return
    if wanted <= week_of(day):
        raise Refused("A question can be queued only for a week that has not begun.")
    if wanted in held["weeks"] or any(one.get("for") == wanted and one.get("id") != besides
                                      for one in held["waiting"]):
        raise Refused("%s has a question already." % wanted)


def queue(asked, at, day):
    """The keeper's questions, [(words, week or None), ...], kept in order at the end of
    those waiting, all or none. Each is screened by the caller first; the hard rules are
    held here, and Refused raised where broken."""
    asked = [(one_line(words), week) for words, week in asked]
    weeks = [week for _, week in asked if week]
    if len(weeks) != len(set(weeks)):
        raise Refused("Two questions were for the same week; nothing was queued.")
    with LOCK:
        held = read()
        for words, week in asked:
            if refused(words):
                raise Refused("not a question: " + refused(words))
            check_week(held, week, day)
        for words, week in asked:
            one = {"words": words, "at": at, "queued": True, "id": secrets.token_hex(4)}
            if week:
                one["for"] = week
            held["waiting"].append(one)
        kept(held)


def change_queued(key, words, week, day):
    """Change one queued that waits and may still be changed; Refused where it can't be."""
    words = one_line(words)
    if refused(words):
        raise Refused("not a question: " + refused(words))
    with LOCK:
        held = read()
        one = open_one(held, key, day)
        check_week(held, week, day, besides=key)
        one["words"] = words
        one.pop("for", None)
        if week:
            one["for"] = week
        kept(held)


def take_back_queued(key, day):
    """Take back one queued that waits and may still be changed; Refused where it can't be."""
    with LOCK:
        held = read()
        one = open_one(held, key, day)
        held["waiting"].remove(one)
        kept(held)


def open_one(held, key, day):
    one = next((one for one in held["waiting"]
                if one.get("queued") and one.get("id") == key), None)
    if one is None:
        raise Refused("That question isn't waiting any more; nothing was changed.")
    if one.get("for") and one["for"] <= week_of(day):
        raise Refused("That question's week has begun; nothing was changed.")
    return one


def chosen(day):
    """This week's question where one is chosen already, as its words, or None: choosing
    nothing (for /tides, which only looks)."""
    held = read()["weeks"].get(week_of(day))
    return one_line(held.get("words")) or None if isinstance(held, dict) else None


def this_week(day):
    """This week's question, as its words, or None: the one chosen for the week, or the
    one due (due), chosen now and kept for the week."""
    week = week_of(day)
    held = read()
    if week in held["weeks"]:
        return one_line(held["weeks"][week].get("words")) or None
    if not due(held["waiting"], week):
        return None
    with LOCK:
        held = read()
        if week not in held["weeks"]:
            oldest = due(held["waiting"], week)
            if not oldest:
                return None
            held["waiting"].remove(oldest)
            held["weeks"][week] = {"words": oldest["words"], "by": oldest.get("by"),
                                   "chosen_on": day.isoformat()}
            kept(held)
        return one_line(held["weeks"][week].get("words")) or None
