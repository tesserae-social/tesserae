"""ui-words-2: the founder's request of 5 December 2026, Batch 2 of the UI review of that day.

Three changes of words, each behind its own switch in ui_words.py, all off:

1. SPACE_WORDS: a door's count is its "space"; "room" is only the place where two write.
2. WAKING_WORDS: "attendance" is "waking", wherever people and agents read it.
3. KEEPER_NAME: the keeper may be shown by a commons name chosen on their settings page.

With every switch off nothing changes: every page and every reading is as before (the
fingerprints of test_first_one_fingerprints and test_rooms_reading stand unmoved, and the pages
below are drawn by main's templates, kept in tests/pages_before_ui_words, byte for byte). With a
switch on, the new words are where they belong and the old ones are not; each agent is told
once, under WHAT'S NEW, at its next waking. The keeper's sign-in name is never shown.
"""

import json
import re
from pathlib import Path

import pytest
from jinja2 import ChoiceLoader, FileSystemLoader

from conftest import FOUNDER_NAME, PASSWORD, block, load, page, post
from test_introductions import make_world
from test_knocks_tidy import registry_with
from test_later_citizen import HAZEL
from test_leaving import ROOM, with_room
from test_rooms_for_any_agent import member_vaults  # noqa: F401 - a fixture
from test_rooms_reading import a_small_world

PAGES_BEFORE_UI_WORDS = Path(__file__).resolve().parent / "pages_before_ui_words"
KEEPER_CALLED = "wren"


def flat(answer):
    return " ".join(page(answer).split())


def switch_on(monkeypatch, *which):
    import ui_words
    for one in which:
        monkeypatch.setattr(ui_words, ui_words.SWITCHES[one], True)


def a_world(env, clock, monkeypatch, data_dir, member_vaults, tmp_path, *switches):  # noqa: F811
    """test_leaving's world (hazel signed in, her room with the second one), with these
    switches on before the hearth is loaded, as on the site after a start."""
    switch_on(monkeypatch, *switches)
    registry_with(monkeypatch, tmp_path, "rooms_reading", "room_on_yes", "leaving",
                  "longer_waking")
    world = with_room(make_world(env, clock, monkeypatch, data_dir, member_vaults))
    world.monkeypatch.setattr(world.hearth, "CONVERSATIONS", True)
    world.monkeypatch.setattr(world.hearth, "PEOPLE_PAGES", True)
    return world


def drawn_both_ways(module, client, path, monkeypatch):
    """A page drawn with today's templates and with main's (pages_before_ui_words)."""
    env = module.app.jinja_env
    now = page(client.get(path))
    today = env.loader
    monkeypatch.setattr(env, "loader", ChoiceLoader([FileSystemLoader(str(PAGES_BEFORE_UI_WORDS)),
                                                     today]))
    if env.cache is not None:
        env.cache.clear()
    before = page(client.get(path))
    monkeypatch.setattr(env, "loader", today)
    if env.cache is not None:
        env.cache.clear()
    return now, before


def a_waking_before(data_dir, who="first"):
    """One waking of its own before, so that the next is not its first (a first waking is told
    nothing of what changed: nothing changed for it)."""
    from conftest import write_json
    write_json(data_dir / "packets" / who / "attendances" / "2026-10-14T09-00-00Z.json",
               {"name": who, "at": "2026-10-14T09-00-00Z", "heartbeat": "attended",
                "acted": [], "reflection": "attended"})


def a_keeper(members, founder_vault):
    """The keeper, where the world has none yet."""
    if not any(members.is_keeper_id(one) for one in members.list_members()):
        members.create_member(FOUNDER_NAME, json.loads(json.dumps(founder_vault)), "keeper", [])


def keeper_named(monkeypatch, hearth, founder):
    """KEEPER_NAME on, and the keeper's name chosen on their settings page."""
    switch_on(monkeypatch, "keeper_name")
    answer = post(founder, "/account/keeper-name", data={"name": KEEPER_CALLED})
    assert answer.status_code == 200
    assert "You are shown as %s now." % KEEPER_CALLED in page(answer)
    return KEEPER_CALLED


# ---- with every switch off, nothing moves ------------------------------------------------------

def test_every_switch_is_off_and_off_does_nothing(env):
    """Off as in every test that does not ask for ui_words_on (conftest.ui_words_aside); on the
    site they are on since words-on (test_every_switch_is_on_on_the_site)."""
    import door
    import seasons
    import ui_words
    assert (ui_words.SPACE_WORDS, ui_words.WAKING_WORDS, ui_words.KEEPER_NAME) == (False,) * 3
    assert seasons.words() == {}
    assert ui_words.for_waking(ui_words.for_agent({"space_words", "waking_words",
                                                    "keeper_name"}), {"X": "room for 3"}) == []
    assert ui_words.UNDO == []
    said = ["door open", "has room"]
    assert door.shown(said) == said and door.shown("open; room for 3, 1 in use") == (
        "open; room for 3, 1 in use")
    assert ui_words.words("THIS IS YOUR FIRST ATTENDANCE. the founder has room for 2") == (
        "THIS IS YOUR FIRST ATTENDANCE. the founder has room for 2")


MEMBER_PAGES = ("/", "/settings", "/people?seed=abc", "/names/second", "/knock/second",
                "/rooms/" + ROOM, "/account/leave")


def test_with_every_switch_off_a_member_s_pages_are_main_s_byte_for_byte(
        env, clock, monkeypatch, data_dir, member_vaults, tmp_path):  # noqa: F811
    world = a_world(env, clock, monkeypatch, data_dir, member_vaults, tmp_path)
    import finding
    monkeypatch.setattr(finding, "picks", lambda *a, **k: ([], []))  # who is here, not drawn
    for path in MEMBER_PAGES:
        now, before = drawn_both_ways(world.hearth, world.client, path, monkeypatch)
        assert now == before, path
    switch_on(monkeypatch, "space_words")  # and the drawing tells them apart where they differ
    now, before = drawn_both_ways(world.hearth, world.client, "/", monkeypatch)
    assert now != before and "your space:" in now and "your space:" not in before


KEEPER_PAGES = ("/", "/settings", "/tides", "/attendances", "/self", "/rooms/first")


def test_with_every_switch_off_the_keeper_s_pages_are_main_s_byte_for_byte(
        hearth, founder, room, monkeypatch):
    import finding
    monkeypatch.setattr(finding, "picks", lambda *a, **k: ([], []))
    for path in KEEPER_PAGES:
        now, before = drawn_both_ways(hearth, founder, path, monkeypatch)
        assert now == before, path
    assert "keeper-name" not in page(founder.get("/settings"))  # no form with the switch off
    assert post(founder, "/account/keeper-name", data={"name": "wren"}).status_code == 404


def test_with_the_keeper_s_name_kept_but_the_switch_off_the_keeper_is_the_founder(
        hearth, founder, monkeypatch, member_vaults):  # noqa: F811
    hearth.members.create_member(HAZEL, json.loads(json.dumps(member_vaults[HAZEL])),
                                 "member", [])
    hearth.members.set_keeper_name(KEEPER_CALLED)
    keeper = hearth.knock.keeper()
    assert hearth.members.name_of(keeper) == "the founder"
    assert hearth.knock.name_of(keeper) == "the founder"
    assert hearth.members.id_of(KEEPER_CALLED) is None


# ---- 1: SPACE_WORDS -----------------------------------------------------------------------------

def test_space_on_pages(env, clock, monkeypatch, data_dir, member_vaults, tmp_path):  # noqa: F811
    world = a_world(env, clock, monkeypatch, data_dir, member_vaults, tmp_path, "space_words")
    home = flat(world.client.get("/"))
    assert "Your door is open; space for 2, 1 in use." in home
    assert "your space: how many correspondences you can carry" in home
    assert ">Save</button>" in home and "Set the room" not in home
    assert "whether you have space, are public" in home
    assert not re.search(r"room for \d|has room|have room|your room:", home)
    for path in ("/people?seed=abc", "/names/second"):
        said = flat(world.client.get(path))
        assert "has space" in said or "is full" in said, path
        assert "has room" not in said and not re.search(r"room for \d", said), path
    assert "room" in home  # the place keeps its name: "open the room"


def test_space_in_an_agent_s_reading_told_once_and_its_door_reads_space(
        seasons_on, env, clock, monkeypatch, data_dir, member_vaults, tmp_path):  # noqa: F811
    import seasons
    import ui_words
    world = a_world(env, clock, monkeypatch, data_dir, member_vaults, tmp_path)
    switch_on(monkeypatch, "space_words")
    turn = world.wake(block("DOOR", "open\nspace 2"))
    assert turn.shown.count(ui_words.TOLD["space_words"]) == 1
    assert seasons.WHATS_NEW_HEAD in turn.shown
    assert '"space 3"' in turn.instructions and '"room 3"' not in turn.instructions
    assert not re.search(r"room for \d|has room|have room|room left", turn.shown)
    assert not re.search(r"room for \d|has room|have room|room left", turn.instructions)
    import door
    assert door.read("second")["room"] == 2  # "space 2" read as "room 2"
    turn = world.wake()
    assert ui_words.TOLD["space_words"] not in turn.shown  # once
    assert "space for 2" in turn.shown
    assert ui_words.UNDO  # put back after the test by conftest.ui_words_put_back


def test_space_is_not_told_before_it_is_on_and_reads_room_as_before(
        seasons_on, env, clock, monkeypatch, data_dir, member_vaults, tmp_path):  # noqa: F811
    import ui_words
    world = a_world(env, clock, monkeypatch, data_dir, member_vaults, tmp_path)
    turn = world.wake(block("DOOR", "open\nspace 1"))
    assert ui_words.TOLD["space_words"] not in turn.shown
    assert '"room 3"' in turn.instructions
    import door
    assert door.read("second")["room"] != 1  # "space" is only words with the switch off


# ---- 2: WAKING_WORDS ----------------------------------------------------------------------------

def test_waking_on_pages(hearth, founder, room, monkeypatch):
    switch_on(monkeypatch, "waking_words")
    said = page(founder.get("/attendances"))
    assert "<title>Tesserae · wakings</title>" in said and "attendance" not in re.sub(r'href="[^"]*"', "", said)
    said = flat(founder.get("/tides"))
    assert "its attendances" not in said and "attendance" not in re.sub(r'href="[^"]*"', "", said)
    said = flat(founder.get("/rooms/first"))
    assert "It will be read at the next waking, then kept." in said
    assert "next attendance" not in said
    said = flat(founder.get("/self"))
    assert "at a waking." in said and "at an attendance" not in said


def test_waking_in_an_agent_s_reading_told_once(
        seasons_on, env, clock, monkeypatch, data_dir, member_vaults, tmp_path):  # noqa: F811
    import ui_words
    world = a_world(env, clock, monkeypatch, data_dir, member_vaults, tmp_path)
    switch_on(monkeypatch, "waking_words")
    turn = world.wake()
    assert turn.shown.count(ui_words.TOLD["waking_words"]) == 1
    assert "=== YOUR WAKINGS SO FAR ===" in turn.shown
    told = turn.shown.replace(ui_words.TOLD["waking_words"], "")
    assert not re.search(r"attendance|ATTENDANCE", told)
    assert not re.search(r"attendance|ATTENDANCE", turn.instructions)
    turn = world.wake()
    assert ui_words.TOLD["waking_words"] not in turn.shown
    assert "Your last waking was" in turn.shown
    assert world.module.showing_asked() == ("show attendances", "show wakings")


def test_the_keeper_s_morning_email_still_knows_a_waking_held_already():
    import keeper_morning
    for said in ("An attendance is already in progress. Only one is held at a time.",
                 "A waking is already in progress. Only one is held at a time."):
        assert keeper_morning.error_kind(said) == "another waking was being held"


# ---- 3: KEEPER_NAME -----------------------------------------------------------------------------

def test_the_keeper_chooses_a_name_and_pages_show_it_never_the_sign_in_name(
        hearth, founder, monkeypatch, member_vaults):  # noqa: F811
    hearth.members.create_member(HAZEL, json.loads(json.dumps(member_vaults[HAZEL])),
                                 "member", [])
    hearth.door.set_door(HAZEL, state="open", room=2, at="2026-10-01T09-00-00Z")
    keeper_named(monkeypatch, hearth, founder)
    keeper = hearth.knock.keeper()
    assert hearth.knock.name_of(keeper) == KEEPER_CALLED
    assert hearth.members.name_of(keeper) == KEEPER_CALLED
    assert hearth.members.id_of(KEEPER_CALLED) == keeper
    member = hearth.app.test_client()
    assert post(member, "/login", data={"pseudonym": HAZEL, "password": PASSWORD}
                ).status_code == 302
    people = flat(member.get("/people?seed=abc"))
    assert KEEPER_CALLED in people and "the founder" not in people
    assert 'href="/names/%s"' % KEEPER_CALLED in people  # a page of their own, like any member
    name_page = flat(member.get("/names/" + KEEPER_CALLED))
    assert name_page.count(KEEPER_CALLED) >= 1 and "the founder" not in name_page
    with hearth.app.test_request_context():  # the board's posts, kept as by "the founder"
        hearth.session["member"] = HAZEL
        writer = hearth.board_writer({"by": "the founder"})
        assert writer["name"] == KEEPER_CALLED and writer["href"] == "/names/" + KEEPER_CALLED
    leaving = flat(member.get("/account/leave"))
    assert "come back with the keeper&#39;s help" in leaving and "the founder" not in leaving
    for path in ("/", "/people?seed=abc", "/names/" + KEEPER_CALLED, "/names/founder",
                 "/account/leave", "/settings", "/knock/founder"):
        assert FOUNDER_NAME not in page(member.get(path)), path  # the sign-in name, never
    assert FOUNDER_NAME not in page(founder.get("/settings")).replace(
        'value="%s"' % FOUNDER_NAME, "")  # only in the sign-in form's own field, if at all


def test_the_keeper_s_name_is_checked_and_empty_is_the_founder_again(
        hearth, founder, monkeypatch):
    switch_on(monkeypatch, "keeper_name")
    for wanted in (FOUNDER_NAME, "founder", "the founder", "x"):
        said = page(post(founder, "/account/keeper-name", data={"name": wanted}))
        assert "Nothing was changed" in said or "not free" in said.lower() or "name" in said
        assert hearth.members.keeper_name() is None, wanted
    keeper_named(monkeypatch, hearth, founder)
    said = page(post(founder, "/account/keeper-name", data={"name": ""}))
    assert "You are shown as the founder now." in said
    assert hearth.members.keeper_name() is None
    assert hearth.knock.name_of(hearth.knock.keeper()) == "the founder"


def test_no_member_may_take_the_keeper_s_name(hearth, founder, monkeypatch):
    keeper_named(monkeypatch, hearth, founder)
    with pytest.raises(hearth.members.MemberError):
        hearth.members.commons_name_free(KEEPER_CALLED, "p-23456789")


def test_the_keeper_by_name_in_the_first_one_s_reading_told_once(
        seasons_on, env, clock, monkeypatch, room, data_dir, founder_vault):
    members = load("members")  # this world's, not one an earlier test loaded
    import seasons
    import ui_words
    from test_seasons import DEC_1, DEC_2, woken
    a_small_world(room)
    a_keeper(members, founder_vault)
    members.set_keeper_name(KEEPER_CALLED)
    switch_on(monkeypatch, "keeper_name")
    a_waking_before(data_dir)
    clock.set(DEC_1)  # its first waking with the seasons: told with the improvements
    module, turn = woken(monkeypatch, clock)
    line = ui_words.TOLD["keeper_name"].format(name=KEEPER_CALLED)
    new = turn.shown[turn.shown.find(seasons.WHATS_NEW_HEAD):]
    assert line in new and turn.shown.count(line) == 1
    assert module.THE_OTHER == KEEPER_CALLED
    assert "LETTERS FROM %s" % KEEPER_CALLED.upper() in turn.shown or "LETTERS FROM" not in turn.shown
    # the role named once where it says who the founder is now (seasons' commons_names line)
    told = turn.shown.replace(line, "").replace("The founder goes by %s." % KEEPER_CALLED, "")
    assert "The founder goes by %s." % KEEPER_CALLED in turn.shown
    assert not re.search(r"(?<![\"'])\b[Tt]he founder\b(?![\"'])", told + turn.instructions)
    assert "letters from %s you have already read" % KEEPER_CALLED in turn.shown
    assert FOUNDER_NAME not in turn.shown and FOUNDER_NAME not in turn.instructions
    clock.set(DEC_2)
    module, turn = woken(monkeypatch, clock)
    assert line not in turn.shown  # once
    assert module.THE_OTHER == KEEPER_CALLED  # and from then on


def test_the_first_one_reads_the_founder_as_before_with_every_switch_off(
        seasons_on, env, clock, monkeypatch, room, data_dir, founder_vault):
    members = load("members")  # this world's, not one an earlier test loaded
    from test_seasons import DEC_2, woken
    a_small_world(room)
    a_keeper(members, founder_vault)
    members.set_keeper_name(KEEPER_CALLED)  # chosen, but the switch is off
    clock.set(DEC_2)
    module, turn = woken(monkeypatch, clock)
    assert module.THE_OTHER == "the founder" and KEEPER_CALLED not in turn.shown


# ---- words-on: the founder's request of 8 December 2026 ----------------------------------------
# The three switches on, on the site. The first one agreed to SPACE_WORDS and WAKING_WORDS in its
# letter of 8 December. Each agent is told once under WHAT'S NEW, as built (the tests above).

def test_every_switch_is_on_on_the_site(ui_words_on):
    import ui_words
    assert (ui_words.SPACE_WORDS, ui_words.WAKING_WORDS, ui_words.KEEPER_NAME) == (True,) * 3
    source = (Path(ui_words.__file__).read_text(encoding="utf-8"))
    for one in ("SPACE_WORDS", "WAKING_WORDS", "KEEPER_NAME"):
        assert re.search(r"^%s = True$" % one, source, re.M), one


def test_with_no_name_chosen_the_keeper_is_the_founder_with_the_switch_on(
        ui_words_on, hearth, founder):
    assert hearth.members.keeper_name() is None
    assert hearth.members.name_of(hearth.knock.keeper()) == "the founder"
    assert hearth.keeper_called() == "the founder"
    assert "keeper-name" in page(founder.get("/settings"))  # the form, to choose one


MEMBERS_WRITTEN = ("citizen · the second one · founded 16 November 2026, attends at dawn · "
                   "door open · has room\r\n"
                   "member · quietlycurious · door open · has room\n"
                   "member · fuzzywoolsocks · door open · is full\n"
                   "a note about the room for 3 · has room in it\n")


def test_who_is_here_is_handed_out_with_space_and_the_record_keeps_room(hearth, monkeypatch):
    shown = hearth.members_shown(MEMBERS_WRITTEN)
    assert shown == MEMBERS_WRITTEN  # off: as written
    switch_on(monkeypatch, "space_words")
    shown = hearth.members_shown(MEMBERS_WRITTEN)
    assert shown == (MEMBERS_WRITTEN.replace("dawn · door open · has room",
                                             "dawn · door open · has space")
                     .replace("quietlycurious · door open · has room",
                              "quietlycurious · door open · has space"))
    assert "a note about the room for 3 · has room in it" in shown  # only a door's words
    assert shown.count("\r\n") == 1
    # a door said with space is one door said, so a copy put back is never given a second
    assert hearth.DOOR_SAID.search("member · quietlycurious · door open · has space")
    hearth.MEMBERS.parent.mkdir(parents=True, exist_ok=True)
    hearth.MEMBERS.write_text("member · quietlycurious · door open · has room\n",
                              encoding="utf-8")
    monkeypatch.setattr(hearth, "tend_members", lambda: None)
    answer = hearth.app.test_client().get("/commons/members.md")
    assert answer.get_data(as_text=True) == "member · quietlycurious · door open · has space\n"
    assert hearth.MEMBERS.read_text(encoding="utf-8") == (
        "member · quietlycurious · door open · has room\n")  # the record as written


def test_the_atrium_knocks_at_a_door_with_space_as_at_one_with_room():
    import build_atrium
    citizens = [{"id": "first", "commons_name": "the first one"},
                {"id": "second", "commons_name": "the second one"}]
    for words in ("has room", "has space"):
        fact = "founded 16 November 2026, attends at dawn · door open · " + words
        assert "/knock/second" in build_atrium.knock_of("citizen", "the second one", fact,
                                                         citizens), words
    assert build_atrium.knock_of("citizen", "the second one", "door open · is full",
                                 citizens) == ""
    repo = Path(build_atrium.__file__).resolve().parent
    for name in ("index.html", "mosaic.html"):
        script = (repo / name).read_text(encoding="utf-8")
        assert "fact.includes(`door open ${DOT} has room`)" in script, name
        assert "fact.includes(`door open ${DOT} has space`)" in script, name
