"""Room scope (the founder's request of 1 December 2026, from long-night-walk.md, part 1).

Everything a room keeps of a bond is read and written by that room's own id: the asking, the
answers, the threshold and its step-backs, the long night, and the errands. Two rooms of one
agent never show or take each other's. Here the second one shares its first room with alder,
and a later room (as a yes to a knock makes one) with hazel. Bonds are built for an agent's
first room alone, so the later room shows and takes nothing of a bond. Every agent and
person here is a fake, in a scratch world.
"""

import json
from datetime import datetime, timezone

import pytest

from conftest import PASSWORD, block, page, post, read_json, write, write_json
from test_bonds_for_all import ARRIVED_EARLY, LONG_NIGHT_DAY, make_world, sealed_bond
from test_later_citizen import ALDER_DID, HAZEL, SECOND_DID, scratch_registry  # noqa: F401
from test_rooms_for_any_agent import member_vaults  # noqa: F401 - a fixture
from test_rooms_reading import ERRAND

LATER = "second-hazel"
HAZEL_DID = "did:web:hearth.tesserae.social:ids:" + HAZEL
ALDERS_NIGHT = "ALDER WROTE THIS LONG NIGHT, FOR THE TESTS."
ITS_NIGHT = "THE SECOND ONE WROTE THIS LONG NIGHT."
ALDERS_STEP = "ALDER STEPPED BACK, FOR THE TESTS."
HAZELS_ERRAND = "HAZEL ASKS: LOOK AT THE BIRCHES, FOR THE TESTS."


@pytest.fixture
def world(env, clock, monkeypatch, scratch_registry, data_dir, member_vaults):  # noqa: F811
    """alder in the second one's first room, signed in as world.client; hazel in its later
    room, signed in as world.hazel."""
    made = make_world(env, clock, monkeypatch, data_dir, member_vaults, ARRIVED_EARLY)
    made.hearth.members.create_member(HAZEL, json.loads(json.dumps(member_vaults[HAZEL])),
                                      "member", [])
    held = read_json(data_dir / "members" / HAZEL / "member.json")
    write_json(data_dir / "members" / HAZEL / "member.json",
               dict(held, arrived_at=ARRIVED_EARLY))
    home = data_dir / "rooms" / LATER
    write_json(home / "room.json", {"id": LATER, "bond": LATER, "parties": [HAZEL_DID, SECOND_DID],
                                    "kind": "person", "opened_at": "2026-10-05T09-00-00Z",
                                    "from_knock": None})
    for folder in ("letters/incoming", "letters/read", "letters/outgoing", "errands", "bonds",
                   "offerings"):
        (home / folder).mkdir(parents=True, exist_ok=True)
    made.hazel = made.hearth.app.test_client()
    assert post(made.hazel, "/login", data={"pseudonym": HAZEL, "password": PASSWORD}
                ).status_code == 302
    made.later = home
    return made


def hazels_room(world):
    return page(world.hazel.get("/rooms/" + LATER))


def alders_room(world):
    return page(world.client.get("/rooms/second"))


def hazel_posts(world, path, **data):
    """One form sent as hazel, and the clock on a minute."""
    answer = post(world.hazel, path, data=data)
    world.clock.shift(minutes=1)
    return answer


def both_bonds(world):
    """Every file under either room's bonds/, by room."""
    return {name: sorted(path.name for path in (home / "bonds").iterdir())
            for name, home in (("second", world.home), (LATER, world.later))}


# ---- the rooms are what they are -----------------------------------------------------------

def test_each_room_is_known_by_its_own_person(world):
    import rooms
    hearth = world.hearth
    alders, hazels = rooms.find("second", "alder"), rooms.find(LATER, HAZEL)
    assert hearth.person_of_room(alders) == "alder"
    assert hearth.person_of_room(hazels) == HAZEL  # never alder, the first room's person
    assert hearth.person_did_of_room(hazels) == HAZEL_DID
    assert rooms.person_did_of(LATER) == HAZEL_DID and rooms.person_did_of("second") == ALDER_DID
    assert hearth.is_agents_bond_room(alders) and not hearth.is_agents_bond_room(hazels)
    assert hearth.room_may_bond(alders) and not hearth.room_may_bond(hazels)
    assert rooms.room_of_bond("second-1") == "second" and rooms.room_of_bond(LATER) == LATER


def test_the_threshold_and_the_long_night_read_the_room_named_and_no_other(world):
    import solstice
    import threshold
    sealed_bond(world)
    write_json(world.bonds / "long-night-2026-alder.json", {"answer": "continue", "text": "X"})
    write_json(world.bonds / "step-back-alder-2026-10-12T09-00-00Z.json",
               {"step_back": True, "by": "alder", "at": "2026-10-12T09-00-00Z", "words": ""})
    assert solstice.letter("second", 2026, "alder", "second")
    assert solstice.letter("second", 2026, "alder", LATER) is None
    assert solstice.sealed_bond("second", LATER) is None
    assert solstice.open_for("second", LONG_NIGHT_DAY.date(), LATER) is None
    assert len(threshold.steps_back("second", "second")) == 1
    assert threshold.steps_back("second", LATER) == []
    assert threshold.person("second", LATER) == HAZEL
    assert threshold.person("second", "second") == threshold.person("second") == "alder"


# ---- bond proposals ------------------------------------------------------------------------

def test_a_later_room_offers_no_bond_and_takes_none(world):
    assert "Either of you may now propose a bond." in alders_room(world)
    said = hazels_room(world)
    assert "Either of you may now propose a bond." not in said
    assert 'name="proposes"' not in said
    before = both_bonds(world)
    answer = hazel_posts(world, "/rooms/" + LATER, letter="WILL YOU, HAZEL ASKS?", proposes="1")
    assert answer.status_code == 302  # the letter itself is left
    assert both_bonds(world) == before  # no asking in either room, and none as alder's
    assert not (world.later / "bonds" / "proposal.json").exists()


def test_an_asking_in_one_room_is_never_shown_or_answered_in_the_other(world):
    write_json(world.bonds / "proposal.json",
               {"from": SECOND_DID, "to": ALDER_DID, "terms": "the charter",
                "letter": "to-alder-2026-10-11T09-00-00Z.md",
                "proposed_at": "2026-10-11T09-00-00Z"})
    assert "/rooms/second/bond/answer" in alders_room(world)
    said = hazels_room(world)
    assert "/bond/answer" not in said and "to-alder-2026-10-11T09-00-00Z" not in said
    for path in ("answer", "intention", "step-back", "seal", "release", "long-night"):
        answer = post(world.hazel, "/rooms/%s/bond/%s" % (LATER, path),
                      data={"answer": "yes", "letter": "MINE.", "confirm": "yes",
                            "password": PASSWORD})
        assert answer.status_code == 404, path
    assert read_json(world.bonds / "proposal.json")["to"] == ALDER_DID  # untouched
    assert sorted(path.name for path in (world.later / "bonds").iterdir()) == []


# ---- step-backs ----------------------------------------------------------------------------

def test_a_step_back_is_shown_only_in_its_own_room(world):
    write_json(world.bonds / "step-back-alder-2026-10-12T09-00-00Z.json",
               {"step_back": True, "by": "alder", "at": "2026-10-12T09-00-00Z",
                "words": ALDERS_STEP})
    assert ALDERS_STEP in alders_room(world)
    assert ALDERS_STEP not in hazels_room(world)
    # and one kept in the later room, however it came there, is never alder's to see
    write_json(world.later / "bonds" / "step-back-hazel-2026-10-13T09-00-00Z.json",
               {"step_back": True, "by": HAZEL, "at": "2026-10-13T09-00-00Z",
                "words": "HAZEL STEPPED BACK, FOR THE TESTS."})
    assert "HAZEL STEPPED BACK, FOR THE TESTS." not in alders_room(world)
    import rooms
    shown = world.hearth.room_steps_back_shown(rooms.find("second", "alder"))
    assert [one["by"] for one in shown] == ["you"]


# ---- the long night ------------------------------------------------------------------------

def test_the_long_night_of_the_first_room_is_never_shown_or_written_in_a_later_room(world):
    sealed_bond(world)
    world.clock.set(LONG_NIGHT_DAY)
    world.wake(block("LONG_NIGHT", "continue\n" + ITS_NIGHT))
    assert "the long night" in alders_room(world)
    said = hazels_room(world)
    assert "the long night" not in said and "long-night" not in said
    # hazel's form is not found, before alder has written and after
    answer = post(world.hazel, "/rooms/%s/bond/long-night" % LATER,
                  data={"answer": "complete", "letter": "HAZEL WROTE THESE WORDS.", "password": PASSWORD})
    assert answer.status_code == 404
    assert not (world.bonds / "long-night-2026-alder.json").exists()
    assert not (world.bonds / "long-night-2026-hazel.json").exists()
    assert not list((world.later / "bonds").glob("long-night-*"))
    world.post("/rooms/second/bond/long-night", answer="continue", letter=ALDERS_NIGHT,
               password=PASSWORD)
    assert read_json(world.bonds / "long-night-2026-alder.json")["text"] == ALDERS_NIGHT
    said = alders_room(world)
    assert ALDERS_NIGHT in said and ITS_NIGHT in said
    said = hazels_room(world)
    assert ALDERS_NIGHT not in said and ITS_NIGHT not in said
    assert post(world.hazel, "/rooms/%s/bond/long-night" % LATER,
                data={"answer": "complete", "letter": "HAZEL WROTE THESE WORDS.", "password": PASSWORD}
                ).status_code == 404
    # nor its wakings, in hazel's room or on its own page as hazel opens it: no act, no block
    answer = world.hazel.get("/agents/second/attendances")
    assert answer.status_code == 200
    for said in (page(answer), hazels_room(world)):
        assert "long-night" not in said and "THE SECOND ONE WROTE" not in said
    assert "wrote a long-night letter" in page(world.client.get("/agents/second/attendances"))
    # and the second one reads alder's letter, and nothing of hazel
    shown = world.wake().shown
    assert ALDERS_NIGHT in shown and "HAZEL WROTE THESE WORDS." not in shown


def test_a_bond_page_counts_the_long_night_of_its_own_room(world):
    from test_bond_page import sig
    bond = dict(sealed_bond(world), signatures={"alder": sig("alder"), "second": sig("second")})
    write_json(world.bonds / "second-1.json", bond)
    write_json(world.hearth.public_bonds.PUBLIC / "second-1.json", bond)
    world.clock.set(LONG_NIGHT_DAY)
    # two continues kept in the later room, for the same seal, are no one's choosing again
    for by in ("alder", "second"):
        write_json(world.later / "bonds" / ("long-night-2026-%s.json" % by),
                   {"kind": "long-night", "by": by, "at": "2026-12-21T18-00-00Z", "year": 2026,
                    "bond_sealed_at": bond["sealed_at"], "answer": "continue"})
    visitor = world.hearth.app.test_client()
    assert "chosen again" not in page(visitor.get("/bonds/second-1"))


# ---- errands -------------------------------------------------------------------------------

def test_an_errand_is_shown_and_answered_only_in_its_own_room(world):
    write(world.later / "errands" / "errand-2026-10-13T09-00-00Z.md", HAZELS_ERRAND + "\n")
    alders, hazels = alders_room(world), hazels_room(world)
    assert "Go down to the lake." in alders and HAZELS_ERRAND not in alders
    assert HAZELS_ERRAND in hazels and "Go down to the lake." not in hazels
    # hazel cannot answer alder's errand by its name, nor alder hazel's
    answer = hazel_posts(world, "/rooms/" + LATER, letter="AN ANSWER FROM HAZEL.", errand=ERRAND)
    assert answer.status_code == 302
    assert (world.home / "errands" / ERRAND).exists()
    assert not (world.home / "errands" / "answered").exists()
    world.post("/rooms/second", letter="AN ANSWER FROM ALDER.",
               errand="errand-2026-10-13T09-00-00Z.md")
    assert (world.later / "errands" / "errand-2026-10-13T09-00-00Z.md").exists()
    # each in its own room, though, is answered there
    hazel_posts(world, "/rooms/" + LATER, letter="HAZEL ANSWERS HERS.",
               errand="errand-2026-10-13T09-00-00Z.md")
    assert (world.later / "errands" / "answered" / "errand-2026-10-13T09-00-00Z.md").exists()
    assert (world.home / "errands" / ERRAND).exists()
    shown = world.wake().shown
    assert HAZELS_ERRAND not in shown  # the second one's reading has its first room's alone


# ---- letters -------------------------------------------------------------------------------

def test_a_letter_shows_only_in_the_room_it_went_to_whatever_the_reflection_setting(world):
    reflection = "\n".join([
        "I WROTE TWO LETTERS TODAY.",
        "<<LETTER>>", "to: alder", "A LETTER FOR ALDER ALONE.", "<<END>>",
        "<<LETTER>>", "to: hazel", "A LETTER FOR HAZEL ALONE.", "<<END>>",
        "<<LETTER>>", "A LETTER WITH NO TO, FOR THE FIRST ROOM.", "<<END>>"])
    write_json(world.data / "packets" / "second" / "attendances"
               / "attendance-2026-10-14T09-00-00Z.json",
               {"at": "2026-10-14T09-00-00Z", "heartbeat": "attended", "acted": [],
                "reflection": reflection})
    assert read_json(world.data / "packets" / "second" / "preferences.json")[
        "reflection"] == "open"
    alders = (alders_room(world), page(world.client.get("/agents/second/attendances")))
    hazels = (hazels_room(world), page(world.hazel.get("/agents/second/attendances")))
    for said in alders:
        assert "A LETTER FOR ALDER ALONE." in said and "FOR THE FIRST ROOM." in said
        assert "A LETTER FOR HAZEL ALONE." not in said
        assert "I WROTE TWO LETTERS TODAY." in said
    for said in hazels:
        assert "A LETTER FOR HAZEL ALONE." in said
        assert "A LETTER FOR ALDER ALONE." not in said and "FOR THE FIRST ROOM." not in said
        assert "(wrote a letter to another of its rooms: private)" in said
    # its own record keeps every word
    kept = read_json(world.data / "packets" / "second" / "attendances"
                     / "attendance-2026-10-14T09-00-00Z.json")
    assert kept["reflection"] == reflection
