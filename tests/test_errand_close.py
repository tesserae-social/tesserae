"""Closing an errand (errand-close, the founder's request of 3 December 2026).

Until then an errand was answered only by picking it in a menu folded under "more" when
writing a letter. People missed it, and the errand stayed open on their page and in their
emails. Now each open errand has a Done button with an optional one-line note, and the writing
box has one unticked checkbox per open errand above Send. The agent is told once, at its next
waking. Only the room's two parties may close its errands. The test clock only.
"""

import json
from datetime import datetime, timezone

import pytest
from nacl.pwhash import argon2id

from conftest import FOUNDER_NAME, PASSWORD, page, post, read_json, write
# two rooms, the keeper's with the first one and alder's with the second (fixtures reused)
from test_rooms_for_any_agent import (  # noqa: F401
    alder, found_room, hazel, keeper, member_vaults, scratch_registry, two, world)

ERRAND = "Go to the river this week and tell me what the light did."
OTHER = "Look at the oak by the gate and say what is left on it."
ASKED_AT = "2026-10-14T09-00-00Z"
LATER_AT = "2026-10-14T10-00-00Z"
NAME = "errand-%s.md" % ASKED_AT
NOTE = "Went at dusk; it was grey and then gold."
STRANGER = "birch"


def errand(room, at=ASKED_AT, text=ERRAND):
    """An errand, as a waking leaves one."""
    return write(room / "errands" / ("errand-%s.md" % at), text + "\n")


def is_open(room, at=ASKED_AT):
    return (room / "errands" / ("errand-%s.md" % at)).exists()


def pointer(room, at=ASKED_AT):
    return read_json(room / "errands" / "answered" / ("errand-%s.json" % at))


def done(client, name=NAME, note=None, room_id="first"):
    form = {"errand": name}
    if note is not None:
        form["note"] = note
    return post(client, "/rooms/%s/errand-done" % room_id, data=form)


def letter(client, *names):
    form = {"letter": "Dear first one,\n\nThe light was grey.\n", "errand": list(names)}
    return post(client, "/rooms/first", data=form, content_type="multipart/form-data")


@pytest.fixture
def stranger(hearth):
    """A plain member, signed in, who is no party to the first one's room."""
    import vault
    held = vault.OPSLIMIT, vault.MEMLIMIT
    vault.OPSLIMIT, vault.MEMLIMIT = argon2id.OPSLIMIT_MIN, argon2id.MEMLIMIT_MIN
    try:
        made, _, _ = vault.make_vault(PASSWORD)
    finally:
        vault.OPSLIMIT, vault.MEMLIMIT = held
    hearth.members.create_member(STRANGER, json.loads(json.dumps(made)), "member", [])
    client = hearth.app.test_client()
    answer = post(client, "/login", data={"pseudonym": STRANGER, "password": PASSWORD})
    assert answer.status_code == 302
    return client


# ---- the room shows it ----------------------------------------------------------------

def test_an_open_errand_has_a_done_button_and_a_checkbox_above_send(founder, room):
    errand(room)
    said = page(founder.get("/rooms/first"))
    # "Done" since ui-polish-1 (5 December 2026), where it was "Done ✕"
    assert '<button type="submit">Done</button>' in said and "Done ✕" not in said
    assert 'action="/rooms/first/errand-done"' in said
    assert 'name="note"' in said and 'maxlength="200"' in said
    box = '<input type="checkbox" id="answers-1" name="errand" value="%s"' % NAME
    assert box in said
    assert said.index(box) < said.index('<button type="submit">Send</button>')
    # since ui-polish-1 (5 December 2026) a line that ends its sentence takes no "…" after it
    assert "This letter answers: Go to the river this week and tell me what the light did." \
        in said and "did.…" not in said
    assert '<select id="errand"' not in said  # the menu under "more" is gone
    assert 'checked' not in said[said.index(box):said.index(box) + 200]  # unticked


def test_several_open_errands_have_one_checkbox_each(founder, room):
    errand(room)
    errand(room, LATER_AT, OTHER)
    said = page(founder.get("/rooms/first"))
    assert 'id="answers-1" name="errand" value="%s"' % NAME in said
    assert 'id="answers-2" name="errand" value="errand-%s.md"' % LATER_AT in said
    assert said.count('<button type="submit">Done</button>') == 2


def test_with_no_open_errand_there_is_no_button_and_no_checkbox(founder):
    said = page(founder.get("/rooms/first"))
    assert '<button type="submit">Done</button>' not in said
    assert "This letter answers:" not in said


# ---- the button -----------------------------------------------------------------------

def test_the_button_closes_it_without_a_note(founder, room, clock):
    errand(room)
    answer = done(founder)
    assert answer.status_code == 302 and "errand_done=1" in answer.headers["Location"]
    assert not is_open(room)
    assert (room / "errands" / "answered" / NAME).read_text(encoding="utf-8") == ERRAND + "\n"
    assert pointer(room) == {"done": True, "note": "", "answered_at": clock.stamp()}
    said = page(founder.get("/rooms/first"))
    assert "asked of you" not in said and '<button type="submit">Done</button>' not in said


def test_the_button_closes_it_with_a_note(founder, room, clock):
    errand(room)
    done(founder, note="  " + NOTE + "\n ")
    assert not is_open(room)
    assert pointer(room) == {"done": True, "note": NOTE, "answered_at": clock.stamp()}
    said = page(founder.get("/rooms/first", query_string={"errand_done": 1}))
    assert "The errand is marked done." in said


def test_a_note_too_long_closes_nothing(founder, room):
    errand(room)
    answer = done(founder, note="a" * 201)
    assert "errand_note=1" in answer.headers["Location"]
    assert is_open(room)
    said = page(founder.get("/rooms/first", query_string={"errand_note": 1}))
    assert "A note is up to 200 characters. The errand is still open." in said


def test_a_note_of_two_hundred_is_taken(founder, room):
    errand(room)
    done(founder, note="a" * 200)
    assert not is_open(room)


def test_only_the_errand_named_is_closed(founder, room):
    errand(room)
    errand(room, LATER_AT, OTHER)
    done(founder)
    assert not is_open(room) and is_open(room, LATER_AT)


@pytest.mark.parametrize("name", ["", "../self.md", "answered/" + NAME, "self.md",
                                  "errand-nothing-was-asked.md"])
def test_a_name_that_is_not_an_open_errand_closes_nothing(founder, room, name):
    errand(room)
    assert "errand_done" not in done(founder, name=name).headers["Location"]
    assert is_open(room)


def test_a_second_press_closes_nothing_more(founder, room, clock):
    errand(room)
    done(founder, note=NOTE)
    first = pointer(room)
    clock.shift(minutes=5)
    assert "errand_done" not in done(founder, note="again").headers["Location"]
    assert pointer(room) == first


# ---- the checkbox ---------------------------------------------------------------------

def test_a_ticked_checkbox_closes_it_with_the_letter(founder, room, clock):
    errand(room)
    answer = letter(founder, NAME)
    assert "answered=1" in answer.headers["Location"]
    assert not is_open(room)
    assert pointer(room) == {"answered_by": "founder-%s" % clock.stamp(),
                             "answered_at": clock.stamp()}


def test_an_unchecked_letter_leaves_it_open(founder, room):
    errand(room)
    answer = letter(founder)
    assert "answered=1" not in answer.headers["Location"]
    assert is_open(room)
    assert len(list((room / "letters" / "incoming").glob("*.md"))) == 1


def test_one_letter_may_answer_two(founder, room, clock):
    errand(room)
    errand(room, LATER_AT, OTHER)
    letter(founder, NAME, "errand-%s.md" % LATER_AT)
    assert not is_open(room) and not is_open(room, LATER_AT)
    assert pointer(room, LATER_AT)["answered_by"] == "founder-%s" % clock.stamp()


# ---- only a party ---------------------------------------------------------------------

def test_a_non_party_is_refused(stranger, founder, room):
    """Whoever has no room is sent to log in; whoever has one is told any other is not found
    (room_required). Either way nothing is closed."""
    errand(room)
    for answer in (done(stranger, note=NOTE), letter(stranger, NAME)):
        assert answer.status_code in (302, 404)
        assert "/rooms/first" not in answer.headers.get("Location", "")
    assert is_open(room)
    assert not (room / "errands" / "answered").exists()


def test_each_party_closes_only_their_own_room_s_errands(world, keeper, alder):
    """alder, in a room with the second agent, is no party to the first one's room, and the
    keeper is no party to alder's: each is told the other's is not found."""
    first = world / "rooms" / "first" / "errands"
    second = world / "rooms" / "second" / "errands"
    one, two_ = "errand-2026-10-02T09-00-00Z.md", "errand-2026-10-22T09-00-00Z.md"
    assert done(alder, name=one, note=NOTE).status_code == 404
    assert done(keeper, name=two_, note=NOTE, room_id="second").status_code == 404
    assert (first / one).exists() and (second / two_).exists()
    assert "errand_done=1" in done(alder, name=two_, room_id="second").headers["Location"]
    assert not (second / two_).exists() and (first / one).exists()


def test_a_visitor_is_refused(visitor, founder, room):
    errand(room)
    answer = done(visitor, note=NOTE)
    assert answer.status_code in (302, 400, 403, 404)
    assert "errand_done" not in answer.headers.get("Location", "")
    assert is_open(room)


# ---- the agent is told once -----------------------------------------------------------

def test_the_agent_is_told_once_with_the_note(founder, room, wake, clock):
    errand(room)
    assert "An errand you asked on 14 October 2026 is still open" in wake().opening
    done(founder, note=NOTE)
    said = wake().opening
    assert ('The errand you asked on 14 October 2026 - "%s" - was marked done by the person '
            'you asked, without a letter. Their note: "%s"' % (ERRAND, NOTE)) in said
    assert "is still open" not in said
    assert "was marked done" not in wake().opening  # told once, and then past


def test_the_agent_is_told_without_a_note_when_none_was_written(founder, room, wake):
    errand(room)
    wake()
    done(founder)
    said = wake().opening
    assert ('The errand you asked on 14 October 2026 - "%s" - was marked done by the person '
            'you asked, without a letter.' % ERRAND) in said
    assert "Their note" not in said


def test_the_agent_is_told_the_letter_answered_it(founder, room, wake, clock):
    errand(room)
    wake()
    letter(founder, NAME)
    stamp = clock.stamp()
    said = wake().opening
    assert ('The errand you asked on 14 October 2026 - "%s" - was answered in the letter '
            'named founder-%s.' % (ERRAND, stamp)) in said
    assert "was answered in the letter" not in wake().opening


# ---- the person's page and the emails -------------------------------------------------

def test_a_closed_errand_leaves_the_person_s_page(founder, hearth, room):
    errand(room)
    assert hearth.ERRAND_ASKED in page(founder.get("/"))
    done(founder)
    assert hearth.ERRAND_ASKED not in page(founder.get("/"))


def test_a_closed_errand_is_left_out_of_emails(hearth, founder, room, clock, monkeypatch):
    monkeypatch.setattr(hearth.TURNS, "due", {})  # no tide running, as in test_fresh_emails
    monkeypatch.setattr(hearth.TURNS, "holding", None)
    hearth.members.set_email(FOUNDER_NAME, "keeper@example.org",
                             confirmed_at="2026-10-01T00:00:00Z")
    now = datetime(2026, 10, 15, 14, 30, tzinfo=timezone.utc)
    clock.set(now)
    errand(room, "2026-10-15T13-00-00Z")

    def kinds():
        due = hearth.digest_due(FOUNDER_NAME, now)
        return [] if due is None else [one["kind"] for one in due[1]]

    assert kinds() == ["errand"]
    done(founder, name="errand-2026-10-15T13-00-00Z.md", note=NOTE)
    assert kinds() == []
