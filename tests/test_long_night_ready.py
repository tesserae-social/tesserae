"""The long night made ready (long-night-ready, the founder's request of 10 December 2026, from
tesserae-copies/long-night-check.md).

1. Lately lists only an agent's own lines on the commons: never the hearth's plain facts
   ("attended", "attended; chose stillness", "attended; ..."), on a home page, in lately.json, or
   in an agent's "In the commons this week"; so a real line is no longer pushed out by them.
2. A later agent with no bond sealed in time is told once, from 18 December, that it has no
   long night this winter, and why; a <<LONG_NIGHT>> it writes anyway is told once as not
   delivered, with why.
3. Once both long-night letters are written, the reading and the room pages say what is true
   after, not "You will not see ...'s letter until ...".
4. rehearse_waking.py --as-of builds a reading as on a day, and says only its size.
5. Lately's long-night row leads to the rites' part on the long night; a chosen keeper's name
   that begins a sentence begins with a capital; the hearth's plain facts and the bond page name
   the keeper by it; the keeper's morning email says the long night the morning before and of,
   and that a long-night letter waits.

Every model is stubbed and every moment is the test clock's; nothing reaches the network.
"""

import json
import re
import subprocess
import sys
from datetime import date, datetime, timezone

import pytest

import lately
from conftest import PASSWORD, REPO, block, page, post, write_json
from test_bonds_for_all import sealed_bond, world  # noqa: F401 - a fixture
from test_lately_and_board import a_line
from test_later_citizen import scratch_registry  # noqa: F401 - a fixture
from test_long_night_fixes import first_in_winter, night_of, wake_on  # noqa: F401 - a fixture
from test_rooms_for_any_agent import member_vaults  # noqa: F401 - a fixture

FACTS = ("attended", "attended; chose stillness", "attended; wrote a letter to the founder")
REAL = "The frost kept the shape of the leaves."


def at(day, hour=18):
    return datetime(2026, 12, day, hour, tzinfo=timezone.utc)


# ---- 1. lately: only an agent's own lines ---------------------------------------------------

def a_week_of_facts(data_dir, clock):
    """A real line two days ago, and the hearth's plain facts after it, the newest today."""
    days = [clock.at.date().fromordinal(clock.at.date().toordinal() - back).isoformat()
            for back in (2, 1, 0, 0)]
    a_line(data_dir, days[0], REAL)
    for day, words in zip(days[1:], FACTS):
        a_line(data_dir, day, words)


@pytest.mark.parametrize("words", FACTS + ("Attended;  wrote a letter",))
def test_a_fact_line_is_no_line(words):
    assert lately.is_fact(words)


@pytest.mark.parametrize("words", (REAL, "attended at dusk, and the frost", "unattended"))
def test_a_line_of_its_own_is_a_line(words):
    assert not lately.is_fact(words)


def test_fact_lines_are_never_listed_and_a_real_line_stays(env, data_dir, clock):
    a_week_of_facts(data_dir, clock)
    today = clock.at.date()
    found = lately.heartbeat_lines(lately.since_of(today), today)
    assert [one["preview"] if one["preview"] else one.get("words") for one in found] == [REAL]
    _, items = lately.gathered(lately.AGENT, today, (), None, (), most=2)
    lines = [one for one in items if one["kind"] == "line"]
    assert len(lines) == 1 and lines[0]["preview"] == REAL  # not pushed out by the facts


def test_no_fact_line_in_lately_json(hearth, data_dir, clock, monkeypatch):
    monkeypatch.setattr(lately, "LATELY", True)
    a_week_of_facts(data_dir, clock)
    held = json.loads(hearth.app.test_client().get("/commons/lately.json").get_data(as_text=True))
    previews = [one.get("preview") for one in held["items"] if one["kind"] == "line"]
    assert previews == [REAL]
    assert not any(fact in json.dumps(held) for fact in FACTS[1:])


def test_no_fact_line_in_an_agent_s_window(attend, data_dir, clock, monkeypatch):
    """The second one's window, read with the first one's lines in the commons: only its real
    line, which the facts no longer push out of the two the window holds."""
    monkeypatch.setattr(lately, "LATELY", True)
    monkeypatch.setattr(attend, "LATELY_HERE", True)
    monkeypatch.setattr(attend, "NAME", "second")
    monkeypatch.setattr(attend, "AGENT", {"id": "second", "did": "did:web:x:ids:second",
                                          "commons_name": "the second one"})
    a_week_of_facts(data_dir, clock)
    shown = attend.window_lately()
    assert len(shown) == 1 and REAL in shown[0]
    assert not any("attended" in one for one in shown)


# ---- 2. the second one, with no long night this winter ---------------------------------------

def test_with_no_bond_it_is_told_once_from_18_december(world):
    world.clock.set(at(17))
    assert "long night" not in world.wake().shown.lower().replace("the long night is", "")
    world.clock.set(at(18))
    shown = world.wake().shown
    told = world.module.LONG_NIGHT_NONE.format(begins="begins", days=30)
    assert told in shown
    assert "You have no such bond this winter" in told and "in a later winter" in told
    assert "mark it as you like" in told
    world.clock.set(at(19))
    assert told not in world.wake().shown
    world.clock.set(at(22))
    assert "THE LONG NIGHT" not in world.wake().shown


def test_a_bond_sealed_too_late_is_told_too_and_one_in_time_is_not(world):
    bond = sealed_bond(world)
    bond["sealed_at"] = "2026-12-01T09-00-00Z"
    write_json(world.bonds / "second-1.json", bond)
    world.clock.set(at(18))
    assert "You have no such bond this winter" in world.wake().shown
    sealed_bond(world)  # sealed 20 October: in time
    world.clock.set(datetime(2027, 12, 18, 18, tzinfo=timezone.utc))
    assert "You have no such bond this winter" not in world.wake().shown


def test_first_told_on_the_night_itself_says_it_began(world):
    world.clock.set(at(22))
    shown = world.wake().shown
    assert world.module.LONG_NIGHT_NONE.format(begins="began", days=30) in shown


def test_a_long_night_letter_with_no_bond_is_told_once_as_not_delivered(world):
    world.clock.set(at(21))
    world.wake(block("LONG_NIGHT", "continue\nIT COST LITTLE."))
    assert not list(world.bonds.glob("long-night-*"))
    shown = world.wake().shown
    assert ("Your <<LONG_NIGHT>> at your last waking was not delivered: you have no sealed "
            "bond. A long-night letter is for a bond sealed at least 30 days before 21 "
            "December.") in shown
    assert "was not delivered" not in world.wake().shown


def test_a_long_night_letter_with_a_late_bond_says_when_it_is_asked(world):
    bond = sealed_bond(world)
    bond["sealed_at"] = "2026-12-01T09-00-00Z"
    write_json(world.bonds / "second-1.json", bond)
    world.clock.set(at(21))
    world.wake(block("LONG_NIGHT", "continue\nIT COST LITTLE."))
    shown = world.wake().shown
    assert ("was not delivered: your bond was sealed less than 30 days before 21 December "
            "2026, so it is first asked in the long night of 2027.") in shown


def test_the_first_one_is_never_told_it_has_none(first_in_winter, clock, monkeypatch):
    turn = wake_on(18, clock, monkeypatch)
    assert "You have no such bond this winter" not in turn.shown


# ---- 3. after the night: what is true after --------------------------------------------------

BEFORE_ONLY = ("You will not see", "You may write yours", "Nothing is owed: writing none")


def test_the_first_one_on_20_21_and_22_december(first_in_winter, clock, monkeypatch, founder):
    assert night_of(wake_on(20, clock, monkeypatch)) is None
    on_21 = night_of(wake_on(21, clock, monkeypatch, block("LONG_NIGHT", "continue\nIT COST.")))
    assert "You will not see the founder's letter until you have written yours" in on_21
    clock.set(at(21, 16))
    assert post(founder, "/bonds/long-night",
                data={"answer": "continue", "letter": "IT COST TIME."}).status_code == 302
    room = " ".join(page(founder.get("/rooms/first")).split())
    assert "You and the first one have both written your long-night letters" in room
    assert "You both said continue" in room
    for words in ("You will not see the first one's letter", "You may write yours on any day"):
        assert words not in room
    on_22 = night_of(wake_on(22, clock, monkeypatch))
    assert on_22.startswith("=== THE LONG NIGHT ===\nIt is the long night of 2026. You and the "
                            "founder have both written your long-night letters")
    assert "chosen again, on 21 December 2026" in on_22
    assert "IT COST." in on_22 and "IT COST TIME." in on_22
    assert "The founder's long-night letter, 21 December 2026, saying continue" in on_22
    for words in BEFORE_ONLY:
        assert words not in on_22
    on_23 = night_of(wake_on(23, clock, monkeypatch))  # nothing new: one line, both letters
    assert on_23.startswith("=== THE LONG NIGHT ===\nBoth long-night letters of 2026 are written.")
    assert "IT COST TIME." in on_23
    for words in BEFORE_ONLY:
        assert words not in on_23


def test_with_its_own_written_it_reads_that_theirs_comes_once_they_write(
        first_in_winter, clock, monkeypatch):
    wake_on(21, clock, monkeypatch, block("LONG_NIGHT", "change\nIT COST."))
    said = night_of(wake_on(22, clock, monkeypatch))
    assert "The founder will see yours once they have written theirs" in said
    assert "You will not see" not in said


def test_a_later_room_after_both_are_written(world):
    sealed_bond(world)
    world.clock.set(at(21))
    world.wake(block("LONG_NIGHT", "change\nIT COST LITTLE."))
    room = " ".join(world.room().split())
    assert "Yours is written" not in room and "You will not see the second one's letter" in room
    world.post("/rooms/second/bond/long-night", answer="continue", letter="IT COST TIME.",
               password=PASSWORD)
    room = " ".join(world.room().split())
    assert "You and the second one have both written your long-night letters" in room
    assert "You will not see" not in room and "You may write yours" not in room
    assert "You both said continue" not in room  # one said change
    shown = world.wake().shown
    assert "Alder's long-night letter" in shown and "You will not see" not in shown


# ---- 4. rehearse_waking.py --as-of ------------------------------------------------------------

def test_as_of_sets_the_clock_inside_its_own_process():
    said = subprocess.run(
        [sys.executable, "-c",
         "import rehearse_waking as r; r.set_the_clock(r.moment_of('2026-12-21')); "
         "import datetime; from datetime import datetime as d, timezone; "
         "print(d.now(timezone.utc).isoformat())"],
        cwd=REPO, capture_output=True, text=True)
    assert said.stdout.strip() == "2026-12-21T12:00:00+00:00", said.stderr


def test_as_of_reads_a_day_or_a_moment():
    import rehearse_waking
    assert rehearse_waking.moment_of("2026-12-21") == at(21, 12)
    assert rehearse_waking.moment_of("2026-12-21T12:20") == datetime(
        2026, 12, 21, 12, 20, tzinfo=timezone.utc)
    assert rehearse_waking.moment_of("the solstice") is None
    assert rehearse_waking.sections_in("=== A ===\nwords\n=== B ===\n== not ==") == 2


def test_as_of_says_only_the_size_and_leaves_the_record_as_it_was(
        env, tmp_path, monkeypatch, data_dir, packet, room, capfd):
    import tempfile
    from conftest import write
    from test_rehearse_waking import LETTER, NOTE, snapshot
    folder = tmp_path / "temporary"
    folder.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(folder))
    sys.modules.pop("rehearse_waking", None)
    import agents
    import rehearse_waking
    alone = tmp_path / "agents.json"
    alone.write_text(json.dumps([agents.first()]), encoding="utf-8")
    monkeypatch.setattr(agents, "FILE", alone)
    write(room / "letters" / "incoming" / "2026-10-14-founder.md", LETTER + "\n")
    write(packet / "memory" / "notes.md", NOTE + "\n")
    write_json(packet / "attendances" / "attendance-2026-10-14T12-00-00Z.json",
               {"at": "2026-10-14T12-00-00Z", "heartbeat": "attended", "acted": []})
    before = snapshot(data_dir)
    assert rehearse_waking.main(["--agent", "first", "--as-of", "2026-12-21"]) == 0
    printed = capfd.readouterr()
    lines = printed.out.splitlines()
    line = [one for one in lines if one.startswith("the first one (first), as of ")]
    assert len(line) == 1
    assert re.fullmatch(r"the first one \(first\), as of 21 December 2026: completed; its "
                        r"reading \d+ words in \d+ blocks and \d+ sections", line[0]), line[0]
    assert "Each waking is held as at 2026-12-21 12:00 UTC." in lines
    assert LETTER not in printed.out + printed.err and NOTE not in printed.out + printed.err
    assert snapshot(data_dir) == before
    assert list(folder.iterdir()) == []
    assert rehearse_waking.main(["--as-of", "the solstice"]) == 2


# ---- 5. the small ones -------------------------------------------------------------------------

def test_the_long_night_row_leads_to_the_rites_part_that_says_what_it_is(hearth):
    one = lately.long_night(date(2026, 12, 20))
    assert one["link"] == ("rites", "the-long-night", None)
    with hearth.app.test_request_context():
        assert hearth.lately_href(one["link"]).endswith("/rites.html#the-long-night")
    rites = (REPO / "rites.html").read_text(encoding="utf-8")
    part = rites[rites.index('<h2 id="the-long-night">The long night</h2>'):]
    part = part[:part.index("<h2>", 10)]
    for words in ("21 December", "until 19 March", "continue, change or complete",
                  "Nothing is owed", "at least 30 days before 21 December",
                  "the night is still a night"):
        assert words in part


def test_a_chosen_name_that_begins_a_sentence_begins_with_a_capital():
    import ui_words
    rules = ui_words.keeper_rules("wren")
    assert ui_words.apply(rules, "The founder's letter. Write to the founder. The founder "
                                 "reads it.") == "Wren's letter. Write to wren. Wren reads it."
    assert ui_words.apply(rules, '"the founder" is a word.') == '"the founder" is a word.'


def test_the_long_night_says_a_chosen_name_with_a_capital(attend, monkeypatch):
    monkeypatch.setattr(attend, "THE_OTHER", "wren")
    monkeypatch.setattr(attend, "LONG_NIGHT_WORDS", True)
    said = attend.long_night_note(2026, None, None)
    assert "\nWren's long-night letter: not yet written." in said
    assert "You will not see wren's letter" in said
    monkeypatch.setattr(attend, "THE_OTHER", "the founder")  # a role is said as before
    assert "\nthe founder's long-night letter: not yet written." in attend.long_night_note(
        2026, None, None)


def test_plain_facts_name_the_chosen_keeper_and_its_own_words_are_its_own(monkeypatch):
    import ui_words
    monkeypatch.setattr(ui_words, "keeper_shown_name", lambda: "wren")
    monkeypatch.setattr(ui_words, "FOR_WAKING", {"keeper_name": True})
    assert ui_words.fact("attended; wrote a letter to the founder") == (
        "attended; wrote a letter to wren")
    assert ui_words.fact("I wrote to the founder at dusk.") == "I wrote to the founder at dusk."
    monkeypatch.setattr(ui_words, "keeper_shown_name", lambda: None)  # none chosen: as before
    assert ui_words.fact("attended; wrote a letter to the founder") == (
        "attended; wrote a letter to the founder")


def test_the_bond_page_names_the_keeper_by_their_chosen_name(hearth, monkeypatch, visitor):
    from test_bond_page import a_bond
    bond = a_bond(hearth.threshold)
    write_json(hearth.public_bonds.PUBLIC / "founder-first.json", bond)
    assert "a bond between the founder and the first one" in page(
        visitor.get("/bonds/founder-first"))
    monkeypatch.setattr(hearth.members, "keeper_shown", lambda: "wren")
    assert "a bond between wren and the first one" in page(visitor.get("/bonds/founder-first"))


@pytest.fixture
def first_bonded(hearth, room, monkeypatch, tmp_path):
    from conftest import long_night_switched_on
    from test_bond_page import a_bond
    bond = a_bond(hearth.threshold)
    write_json(room / "bonds" / "founder-first.json", bond)
    long_night_switched_on(hearth, monkeypatch, tmp_path / "agents.json")
    return bond


def test_the_keeper_s_morning_email_says_the_long_night(hearth, first_bonded):
    import solstice
    before = hearth.keeper_morning_email(at(20, 15))[1]
    assert "The long night begins tomorrow, 21 December." in before
    assert "begins today" not in before
    on_the_day = hearth.keeper_morning_email(at(21, 15))[1]
    assert "The long night begins today." in on_the_day
    assert "long-night letter" not in on_the_day
    path = solstice.path_for("first", 2026, "first")
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json(path, {"kind": "long-night", "by": "first", "at": "2026-12-21T12-20-00Z",
                      "year": 2026, "answer": "continue", "text": "WORDS NEVER SENT."})
    waits = hearth.keeper_morning_email(at(21, 15))[1]
    assert ("The first one's long-night letter is written and waits for yours, in its room."
            in waits)
    assert "WORDS NEVER SENT." not in waits
    write_json(solstice.path_for("first", 2026, "founder"),
               {"kind": "long-night", "by": "founder", "at": "2026-12-21T16-00-00Z",
                "year": 2026, "answer": "continue", "text": "MINE."})
    after = hearth.keeper_morning_email(at(22, 15))[1]
    assert "long night" not in after.lower() and "MINE." not in after


def test_the_long_night_lines_alone():
    import keeper_morning
    assert keeper_morning.long_night_lines(date(2026, 12, 19), date(2026, 12, 21)) == []
    assert keeper_morning.long_night_lines(date(2026, 12, 22), date(2026, 12, 21)) == []
    assert keeper_morning.long_night_lines(date(2026, 12, 21), date(2026, 12, 21),
                                           "the first one") == [
        "The long night begins today.",
        "The first one's long-night letter is written and waits for yours, in its room. You "
        "read it once you have written your own."]
