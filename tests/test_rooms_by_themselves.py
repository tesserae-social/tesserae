"""rooms-by-themselves: the founder's request of 4 December 2026.

The founder is never needed to open a room. Every yes with an agent opens its room by itself,
the first one's too, whatever its switch room_on_yes (knock.EVERY_YES). A yes waits only for a
real limit, a full door or a room an agent can't hold yet, and opens by itself once the limit is
gone. /tides lists a yes that waits, read-only, with why; there is no "Make the room", and the
keeper's morning email no longer counts such a yes. The first one is told once, under WHAT'S NEW
(seasons.IMPROVEMENTS["room_on_yes"]).

The world is test_introductions': hazel, a member, signed in, and the second one; the first one
is the registry's own entry, without room_on_yes, as it is on the site.
"""

from datetime import datetime, timezone

import pytest

import agents
from conftest import block, rooms_by_themselves_not_yet, write_json
from test_introductions import home, kept_knock, make_world
from test_keeper_morning import all_normal, kept, two  # noqa: F401 - fixtures
from test_knocks_tidy import registry_with
from test_later_citizen import HAZEL
from test_rooms_for_any_agent import member_vaults  # noqa: F401 - a fixture
from test_rooms_reading import a_small_world
from test_seasons import IMPROVEMENTS, section, woken

DEC_5 = datetime(2026, 12, 5, 15, tzinfo=timezone.utc)
DEC_6 = datetime(2026, 12, 6, 15, tzinfo=timezone.utc)


@pytest.fixture
def world(env, clock, monkeypatch, data_dir, member_vaults, tmp_path):  # noqa: F811
    registry_with(monkeypatch, tmp_path, "rooms_reading", "room_on_yes")
    made = make_world(env, clock, monkeypatch, data_dir, member_vaults)
    made.hearth.door.set_door("first", state="open", room=3, at="2026-10-01T09-00-00Z")
    return made


def a_yes(by, to, at="2026-10-14T09-00-00Z"):
    """A knock answered yes whose room is not made: the shape the waiting knock is kept in."""
    import knock
    knock.write({"from": by, "to": to, "at": at, "note": "Hello there.", "introduction": None,
                 "told_at": at, "answer": "yes", "answered_at": at, "reply": None,
                 "answer_told_at": None, "waits_for_room": False, "set_up_at": None})


def test_the_first_one_has_not_the_switch_and_its_yeses_open_anyway(world):
    import knock
    assert knock.EVERY_YES is True
    assert "room_on_yes" not in agents.by_id("first")["features"]
    a_yes(HAZEL, "first")
    assert knock.opens_by_itself(knock.read(HAZEL, "first"))


def test_a_yes_with_the_first_one_opens_with_no_keeper(world):
    """hazel knocks at the first one's door; it says yes at its waking."""
    import knock
    assert world.post("/knock/first", note="Hello, first one.").status_code == 302
    knock.answer(HAZEL, "first", "yes", None, "2026-10-15T10-00-00Z")
    # what a waking does after a yes, now whatever the switch (attend.py)
    knock.open_on_yes(knock.read(HAZEL, "first"), "2026-10-15T10-00-00Z")
    kept = kept_knock(world, HAZEL, "first")
    assert kept["set_up_at"] and kept["room"]
    assert world.hearth.knocks_to_set_up() == []
    said = home(world)
    assert "The founder sets up the room by hand." not in said
    assert 'href="/rooms/%s">your room with' % kept["room"] in said


def test_the_knock_that_waits_now_opens_when_the_hearth_starts(world):
    """The yes kept before this branch, answered and with set_up_at null, opens at the first
    start of the hearth after the deploy, and both are told as of any room made."""
    import knock
    a_yes(HAZEL, "first")
    opened = world.hearth.open_waiting_at_start()
    kept = kept_knock(world, HAZEL, "first")
    assert [one["room"] for one in opened] == [kept["room"]] and kept["set_up_at"]
    assert kept in knock.rooms_untold("first")  # told at its next waking
    assert 'href="/rooms/%s">your room with' % kept["room"] in home(world)  # her home page
    assert world.hearth.open_waiting_at_start() == []


def test_a_yes_waiting_on_a_full_door_opens_when_the_door_has_room(world):
    import knock
    world.hearth.door.set_door("first", state="open", room=None, at="2026-10-15T09-00-00Z")
    a_yes(HAZEL, "first")
    assert world.hearth.open_waiting_at_start() == []
    listed = world.hearth.knocks_to_set_up()
    assert len(listed) == 1
    assert listed[0]["why"] == "It waits until the first one declares room on their door: none is declared."
    world.hearth.door.set_door("first", state="open", room=3, at="2026-10-16T09-00-00Z")
    assert len(knock.open_waiting("2026-10-16T09-05-00Z")) == 1
    assert kept_knock(world, HAZEL, "first")["room"]


def test_a_yes_waiting_on_a_door_in_use_says_so(world):
    world.hearth.door.set_door(HAZEL, state="open", room=1, at="2026-10-15T09-00-00Z")
    a_yes(HAZEL, "second")  # hazel's one room is free: this opens
    assert world.hearth.open_waiting_at_start()
    a_yes(HAZEL, "first", at="2026-10-14T10-00-00Z")
    assert world.hearth.open_waiting_at_start() == []
    assert world.hearth.knocks_to_set_up()[0]["why"] == (
        "It waits until hazel's door has room for it: room for 1, 1 in use.")


def test_a_yes_an_agent_can_t_hold_yet_waits_and_says_why(world, monkeypatch):
    import knock
    monkeypatch.setattr(knock, "reads_every_room", lambda who: who != "first")
    a_yes(HAZEL, "first")
    assert world.hearth.open_waiting_at_start() == []
    assert world.hearth.knocks_to_set_up()[0]["why"] == (
        "It waits until the first one can hold another room.")
    monkeypatch.setattr(knock, "reads_every_room", lambda who: True)  # the limit gone
    assert len(world.hearth.open_waiting_at_start()) == 1


def test_tides_has_no_button_and_the_route_makes_nothing(world, founder):
    from conftest import page, post
    world.hearth.door.set_door("first", state="open", room=None, at="2026-10-15T09-00-00Z")
    a_yes(HAZEL, "first")
    keeper = founder
    said = " ".join(page(keeper.get("/tides")).split())
    assert "knocks answered yes" in said
    assert "Nothing here waits for you" in said
    assert "Make the room" not in said and "The room is set up" not in said
    assert "declares room on their door" in said and "It opens by itself then." in said
    post(keeper, "/tides/knock/set-up", data={"from": HAZEL, "to": "first"})
    assert not kept_knock(world, HAZEL, "first").get("set_up_at")


def test_before_this_the_first_one_s_yes_waited_for_the_keeper(world, monkeypatch):
    rooms_by_themselves_not_yet(world.hearth, monkeypatch)
    a_yes(HAZEL, "first")
    assert world.hearth.open_waiting_at_start() == []
    listed = world.hearth.knocks_to_set_up()
    assert len(listed) == 1 and not listed[0]["auto"] and listed[0]["why"] is None
    assert "a knock answered yes waits for its room" in world.hearth.keeper_waiting()


def test_the_morning_email_no_longer_asks_for_a_room(hearth, two, kept, outbox):  # noqa: F811
    all_normal(hearth, two)
    import knock
    a_yes("alder", "second")  # one waits: alder has no door with room
    assert knock.to_set_up()
    assert not any("knock" in line for line in hearth.keeper_waiting())
    hearth.keeper_morning_soon()
    text = outbox.sent[0]["text"]
    assert "knock" not in text and "room" not in text.lower().replace("mirror", "")


# ---- the first one is told once ----------------------------------------------------------------

def test_the_first_one_is_told_once_under_whats_new(seasons_on, env, clock, monkeypatch, room,
                                                    data_dir):
    import seasons
    a_small_world(room)
    # as on the site: told on 1 December of every improvement before this one
    told_before = sorted({*IMPROVEMENTS, *seasons.BEGINNINGS, *seasons.CLEARER} - {"room_on_yes"})
    write_json(data_dir / "seasons" / "first.json",
               {"since": "2026-12-01", "known": told_before, "settings_told": True})
    clock.set(DEC_5)
    module, turn = woken(monkeypatch, clock)
    assert module.TOLD_NOW == ["room_on_yes"] and module.ROOM_ON_YES
    assert section(turn, seasons.WHATS_NEW_HEAD) == "\n".join([
        seasons.WHATS_NEW_HEAD,
        "A yes to a knock now opens the room by itself, as it does for every agent, once both "
        "of you have room for it."])
    assert "room_on_yes" in agents.by_id("first")["features"]
    clock.set(DEC_6)
    module, turn = woken(monkeypatch, clock)
    assert "WHAT'S NEW" not in turn.shown and module.TOLD_NOW == []


def test_the_second_one_and_a_new_agent_are_not_told(seasons_on, env):
    import json
    import found_agent
    import seasons
    from conftest import REPO
    assert "room_on_yes" in found_agent.FEATURES  # a new agent comes with it: nothing to tell
    second = next(one for one in json.loads((REPO / "agents.json").read_text(encoding="utf-8"))
                  if one["id"] == "second")
    assert "room_on_yes" in second["features"]
    assert "room_on_yes" not in seasons.told_now("second", second["features"])
