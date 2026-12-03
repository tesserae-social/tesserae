"""Fresher emails (fresh-emails, the founder's request of 3 December 2026).

On 3 December the keeper's daily update told an errand the founder had already answered, and
a reply on the board the founder had already read. Now a daily update tells only what came
since the last email to that reader (a day back where none went yet), and only what they have
not dealt with on the site: an errand answered, or one whose room they opened since it came, is
left out, and so is a reply or mention on a topic they opened since it was posted. A day with
nothing left sends no daily update; the keeper's morning email still goes.

And the mirror: the hearth keeps when it began watching for it, so a morning email before it
has watched a whole day says "not seen yet", not "not seen".

Every moment here is the test clock's; nothing reads the real date.
"""

from datetime import datetime, timedelta, timezone

import pytest

from conftest import FOUNDER_NAME, write, write_json

ADDRESS = "keeper@example.org"
ERRAND = "AN ERRAND WORD-MARTEN."
LETTER = "A FAKE LETTER WORD-PEACOCK."


@pytest.fixture(autouse=True)
def no_wakings(hearth, monkeypatch):
    """No tide is running in a test: nothing held, nothing due."""
    monkeypatch.setattr(hearth.TURNS, "due", {})
    monkeypatch.setattr(hearth.TURNS, "holding", None)


@pytest.fixture
def kept(hearth, founder):
    hearth.members.set_email(FOUNDER_NAME, ADDRESS, confirmed_at="2026-10-01T00:00:00Z")
    return founder


def at(stamp):
    """A moment, said in Eastern time (October: four hours behind UTC)."""
    return datetime.strptime(stamp + "-0400", "%Y-%m-%dT%H:%M%z").astimezone(timezone.utc)


def a_letter(room, stamp):
    write(room / "letters" / "outgoing" / f"to-founder-{stamp}.md", LETTER + "\n")


def an_errand(room, stamp):
    write(room / "errands" / f"errand-{stamp}.md", ERRAND + "\n")


def kinds(hearth, now):
    due = hearth.digest_due(FOUNDER_NAME, now)
    return [] if due is None else [one["kind"] for one in due[1]]


def a_topic_with_a_reply(hearth, day="2026-10-15"):
    """A topic the keeper began, and a reply to it by someone else; its key."""
    key = hearth.board.start("place", FOUNDER_NAME, "Lanterns", "Shall we?", day)
    hearth.board.add(key, "hazel", "Yes, at dusk.", day)
    return key


# ---- an errand answered or seen ----------------------------------------------------

def test_an_errand_answered_is_left_out(hearth, kept, room, clock):
    now = at("2026-10-15T10:30")
    clock.set(now)
    an_errand(room, "2026-10-15T11-00-00Z")
    assert kinds(hearth, now) == ["errand"]
    assert hearth.answer_errand("errand-2026-10-15T11-00-00Z.md",
                                "founder-2026-10-15T12-00-00Z", "first")
    assert kinds(hearth, now) == []


def test_an_errand_whose_room_was_opened_since_is_left_out(hearth, kept, room, clock):
    """As on 3 December: the founder read the errand in its room and wrote back without
    picking it in the letter's menu, so it stayed open."""
    now = at("2026-10-15T10:30")
    clock.set(now)
    a_letter(room, "2026-10-15T11-00-00Z")
    an_errand(room, "2026-10-15T11-00-00Z")  # the same waking
    assert kinds(hearth, now) == ["letter", "errand"]
    assert kept.get("/rooms/first").status_code == 200
    assert kinds(hearth, now) == []
    assert hearth.send_digests(now) == 0


def test_a_new_errand_after_the_room_was_opened_is_kept(hearth, kept, room, clock):
    now = at("2026-10-15T10:30")
    clock.set(now)
    a_letter(room, "2026-10-15T11-00-00Z")
    kept.get("/rooms/first")
    an_errand(room, "2026-10-15T12-00-00Z")  # a later waking, the room not opened since
    assert kinds(hearth, now) == ["errand"]


# ---- the board: read on the site or not --------------------------------------------

def test_a_board_reply_read_on_the_site_before_the_email_is_left_out(
        hearth, kept, room, outbox, clock):
    now = at("2026-10-15T10:30")
    clock.set(now)
    key = a_topic_with_a_reply(hearth)
    assert kinds(hearth, now) == ["reply"]
    assert kept.get("/board/topic/" + key).status_code == 200
    assert kinds(hearth, now) == []
    assert hearth.send_digests(now) == 0
    assert outbox.sent == []


def test_an_unread_board_reply_is_kept(hearth, kept, room, outbox, clock):
    now = at("2026-10-15T10:30")
    clock.set(now)
    key = a_topic_with_a_reply(hearth)
    assert hearth.send_digests(now) == 1
    assert "A reply to your topic" in outbox.sent[0]["text"]
    assert "/board/topic/" + key in outbox.sent[0]["text"]


def test_a_reply_after_the_topic_was_read_is_kept(hearth, kept, room, clock):
    now = at("2026-10-15T10:30")
    clock.set(now)
    key = a_topic_with_a_reply(hearth)
    kept.get("/board/topic/" + key)
    hearth.board.add(key, "hazel", "And lanterns.", "2026-10-15")
    assert kinds(hearth, now) == ["reply"]


def test_reading_a_topic_marks_nothing_for_a_visitor(hearth, kept, visitor, clock):
    clock.set(at("2026-10-15T10:30"))
    key = a_topic_with_a_reply(hearth)
    visitor.get("/board/topic/" + key)
    assert hearth.members.board_seen(FOUNDER_NAME) == {}


# ---- only what came since the last email -------------------------------------------

def test_an_item_from_before_the_last_email_is_left_out(hearth, kept, room, clock):
    # a reply and a letter, both before the last email (the keeper read neither on the site)
    clock.set(at("2026-10-14T09:00"))
    a_topic_with_a_reply(hearth, day="2026-10-14")
    a_letter(room, "2026-10-14T12-00-00Z")
    last = at("2026-10-14T10:30")
    hearth.members.set_told(FOUNDER_NAME, ["letter:first:2026-10-14T12-00-00Z"], last,
                            board_seq=hearth.board.count())
    now = at("2026-10-15T10:30")
    clock.set(now)
    assert kinds(hearth, now) == []  # nothing came since: no email
    a_letter(room, "2026-10-15T11-00-00Z")
    assert kinds(hearth, now) == ["letter"]


def test_with_no_email_before_only_the_last_day_is_told(hearth, kept, room, clock):
    now = at("2026-10-15T10:30")
    clock.set(now)
    an_errand(room, "2026-10-14T13-00-00Z")  # more than a day back
    assert kinds(hearth, now) == []
    an_errand(room, "2026-10-15T13-00-00Z")
    assert kinds(hearth, now) == ["errand"]


def test_a_board_reply_on_the_day_of_the_last_email_is_not_told_twice(
        hearth, kept, room, outbox, clock):
    """The board keeps a post's day, not its hour: the board's count at the last email says
    what came after it."""
    clock.set(at("2026-10-14T09:00"))
    key = a_topic_with_a_reply(hearth, day="2026-10-14")
    assert hearth.send_digests(at("2026-10-14T10:30")) == 1
    clock.set(at("2026-10-15T10:30"))
    assert kinds(hearth, at("2026-10-15T10:30")) == []
    hearth.board.add(key, "hazel", "And lanterns.", "2026-10-15")
    assert kinds(hearth, at("2026-10-15T10:30")) == ["reply"]


# ---- a day with nothing new; the keeper's morning email still goes ------------------

def test_a_day_with_nothing_new_sends_no_daily_update_but_the_keeper_s_morning_goes(
        hearth, kept, room, outbox, clock):
    clock.set(at("2026-10-14T09:00"))
    a_letter(room, "2026-10-14T12-00-00Z")
    assert hearth.send_digests(at("2026-10-14T10:30")) == 1
    now = at("2026-10-15T10:30")
    clock.set(now)
    assert hearth.digest_soon(now) == 0
    assert len(outbox.sent) == 1  # yesterday's only
    assert hearth.keeper_morning_soon(now) == "sent"
    assert len(outbox.sent) == 2
    assert outbox.sent[1]["subject"].startswith("Tesserae this morning")


# ---- the mirror ---------------------------------------------------------------------

def test_the_mirror_not_seen_by_a_hearth_watching_less_than_a_day_is_no_problem(
        hearth, kept, clock):
    now = at("2026-10-15T10:30")
    clock.set(now - timedelta(hours=3))
    hearth.mirror_watched()  # the hearth starts at 07:30
    assert hearth.load(hearth.MIRROR_SEEN) == {"watching_since": "2026-10-15T11-30-00Z"}
    clock.set(now)
    ran, said = hearth.mirror_of_the_night(now)
    assert ran is None
    assert said.startswith("not seen yet: the hearth has watched for it only since 07:30")
    subject, text = hearth.keeper_morning_email(now)
    assert "Mirror: not seen yet" in text
    assert "The mirror" not in text.split("This morning's wakings")[0]  # not among problems


def test_a_hearth_that_has_watched_a_day_and_not_seen_it_says_so(hearth, kept, clock):
    now = at("2026-10-15T10:30")
    write_json(hearth.MIRROR_SEEN, {"watching_since": "2026-10-14T11-30-00Z"})
    clock.set(now)
    assert hearth.mirror_of_the_night(now) == (False, "was not seen in the last day.")
    subject, text = hearth.keeper_morning_email(now)
    assert "- The mirror was not seen in the last day." in text


def test_with_no_file_the_hearth_begins_watching_when_first_asked(hearth, kept, clock):
    now = at("2026-10-15T10:30")
    clock.set(now)
    assert not hearth.MIRROR_SEEN.exists()
    assert hearth.mirror_of_the_night(now)[0] is None
    assert hearth.load(hearth.MIRROR_SEEN) == {"watching_since": "2026-10-15T14-30-00Z"}


def test_the_mirror_seen_since_is_said_as_ran(hearth, kept, visitor, clock):
    clock.set(at("2026-10-15T05:00"))
    hearth.mirror_watched()
    visitor.get("/commons/heartbeats.md", headers={"User-Agent": "tesserae-mirror"})
    now = at("2026-10-15T10:30")
    clock.set(now)
    assert hearth.mirror_of_the_night(now) == (True, "ran at 05:00.")
    hearth.mirror_watched()  # a restart keeps what was seen
    assert "at" in hearth.load(hearth.MIRROR_SEEN)
