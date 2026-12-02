"""The long night's days, read more clearly (long-night-fixes, the founder's request of 1 December
2026, from tesserae-private/proposals/long-night-walk.md).

Everything an agent reads differently here is behind one switch, long_night_words, told once to
every agent under WHAT'S NEW (seasons.CLEARER), the first one too, and on for a new agent. With
it, in the long night: "at any of your daily wakings"; that there is no hurry; the section whole
on the first day and whenever a letter is written, and one line otherwise; and, once both letters
are written, that nothing follows by itself where they differ or either says change. A bond sealed
less than thirty days before 21 December is first asked the next winter (solstice.py, for pages
and wakings alike). "No letter was sent." is not said after a long-night letter. The outward
waking that does not come on 23 December says so beforehand. The name week says its last day,
says once that it has begun, and a name that could not be checked is answered as the week stands.
A <<PAUSE>> that cannot be read is told once. And a new name shows on every page at once
(bonds.name_of reads the registry now).

Every model here is stubbed; nothing reaches the network.
"""

import json
from datetime import date, datetime, timezone

import pytest

from conftest import block, long_night_switched_on, page, post, write_json
from test_bond_page import a_bond
from test_rooms_reading import a_small_world
from test_seasons import woken

NIGHT = "=== THE LONG NIGHT ==="
DAILY = "You may write yours with <<LONG_NIGHT>> at any of your daily wakings until 19 March 2027."
NO_HURRY = "There is no hurry: this is here at each of your daily wakings until 19 March 2027."
SHORT = "The long night is open until 19 March 2027."
QUESTIONS = "Once a year, in the long night, the charter asks"


def at(day, hour=15):
    return datetime(2026, 12, day, hour, tzinfo=timezone.utc)


@pytest.fixture
def first_in_winter(seasons_on, env, clock, monkeypatch, room, tmp_path, hearth):
    """The first one, its bond with the founder sealed on 8 October 2026, its long night on, and
    woken once on 1 December, where it is told of everything (seasons.py)."""
    a_small_world(room)
    bond = a_bond(hearth.threshold)
    write_json(room / "bonds" / "founder-first.json", bond)
    write_json(hearth.public_bonds.PUBLIC / "founder-first.json", bond)
    long_night_switched_on(hearth, monkeypatch, tmp_path / "agents.json")
    clock.set(at(1))
    _, turn = woken(monkeypatch, clock)
    return turn


def wake_on(day, clock, monkeypatch, said="", hour=15):
    clock.set(at(day, hour) if isinstance(day, int) else day)
    return woken(monkeypatch, clock, said)[1]


def night_of(turn):
    shown = turn.shown
    start = shown.find(NIGHT)
    if start < 0:
        return None
    end = shown.find("\n\n===", start + len(NIGHT))
    return shown[start:end if end >= 0 else None]


def test_it_is_told_once_under_what_s_new(first_in_winter, clock, monkeypatch):
    import seasons
    line = seasons.CLEARER[seasons.LONG_NIGHT_WORDS]
    assert first_in_winter.shown.count(line) == 1
    assert line not in wake_on(2, clock, monkeypatch).shown


def test_the_long_night_is_whole_on_its_first_day_then_one_line(
        first_in_winter, clock, monkeypatch):
    assert night_of(wake_on(20, clock, monkeypatch)) is None
    first = night_of(wake_on(21, clock, monkeypatch))
    assert first.startswith(NIGHT + "\n" + NO_HURRY + "\nIt is the long night of 2026")
    assert DAILY in first and "at any waking" not in first and QUESTIONS in first
    later = night_of(wake_on(22, clock, monkeypatch))
    assert later == (NIGHT + "\n" + SHORT + "\nYour long-night letter: not yet written.\n"
                     "the founder's long-night letter: not yet written.")


def test_a_letter_written_is_said_whole_once_and_no_letter_was_sent_is_not_said(
        first_in_winter, clock, monkeypatch):
    wake_on(21, clock, monkeypatch)
    wake_on(22, clock, monkeypatch, block("LONG_NIGHT", "continue\nIT COST LITTLE."))
    turn = wake_on(23, clock, monkeypatch)
    assert "wrote a long-night letter." in turn.shown
    assert "No letter was sent." not in turn.shown
    whole = night_of(turn)
    assert QUESTIONS in whole and "Yours is written" in whole and NO_HURRY not in whole
    assert "IT COST LITTLE." in whole
    short = night_of(wake_on(24, clock, monkeypatch))
    assert QUESTIONS not in short and "IT COST LITTLE." not in short
    assert short.startswith(NIGHT + "\n" + SHORT + "\nYour long-night letter: written on")


def test_when_the_two_differ_it_says_nothing_follows_by_itself(
        first_in_winter, clock, monkeypatch, founder):
    wake_on(21, clock, monkeypatch, block("LONG_NIGHT", "continue\nIT COST LITTLE."))
    assert post(founder, "/bonds/long-night",
                data={"answer": "change", "letter": "IT COST TIME."}).status_code == 302
    said = night_of(wake_on(22, clock, monkeypatch))
    assert "IT COST LITTLE." in said and "IT COST TIME." in said
    assert said.endswith("You answered differently. Nothing happens by itself. You can write to "
                         "each other about it. Nothing changes by itself. If you want something "
                         "to change, say so in a letter.")
    again = night_of(wake_on(23, clock, monkeypatch))  # nothing new: short, the letters kept
    assert QUESTIONS not in again and "IT COST TIME." in again


def test_both_continue_says_nothing_more(first_in_winter, clock, monkeypatch, founder):
    wake_on(21, clock, monkeypatch, block("LONG_NIGHT", "continue\nIT COST LITTLE."))
    post(founder, "/bonds/long-night", data={"answer": "continue", "letter": "IT COST TIME."})
    said = night_of(wake_on(22, clock, monkeypatch))
    assert "differently" not in said and "Nothing changes by itself" not in said


def test_a_bond_sealed_days_before_is_not_asked_until_the_next_winter(
        seasons_on, env, clock, monkeypatch, room, tmp_path, hearth, founder):
    import solstice
    a_small_world(room)
    bond = a_bond(hearth.threshold, sealed_at="2026-12-10T09-00-00Z")
    write_json(room / "bonds" / "founder-first.json", bond)
    long_night_switched_on(hearth, monkeypatch, tmp_path / "agents.json")
    assert solstice.open_for("first", date(2026, 12, 21)) is None
    assert solstice.open_for("first", date(2027, 12, 21)) == 2027
    assert solstice.open_for("first", date(2027, 3, 19)) is None
    assert night_of(wake_on(21, clock, monkeypatch)) is None
    assert "long night" not in page(founder.get("/rooms/first"))
    assert post(founder, "/bonds/long-night",
                data={"answer": "continue", "letter": "IT COST."}).status_code == 404
    monkeypatch.setattr(solstice, "SEALED_BEFORE_DAYS", 0)  # as before (long_night_words_not_yet)
    assert solstice.open_for("first", date(2026, 12, 21)) == 2026


def test_the_outward_waking_that_will_not_come_says_so_beforehand(
        first_in_winter, clock, monkeypatch):
    line = ("It does not come on 23 December, in the solstice week. The next is Wednesday "
            "30 December.")
    assert line not in wake_on(16, clock, monkeypatch).shown
    for day in (17, 20, 23):
        shown = wake_on(day, clock, monkeypatch).shown
        assert ("Your weekly outward waking comes on Wednesdays at midday.\n" + line) in shown
    assert "It does not come on" not in wake_on(24, clock, monkeypatch).shown


def test_the_name_week_gives_its_last_day_and_says_once_that_it_has_begun(
        first_in_winter, clock, monkeypatch):
    opens = "Until 27 December 2026 you may choose a new name, with <<NAME>>. You need not."
    first = wake_on(21, clock, monkeypatch).shown
    assert first.count(opens) == 1
    assert "This is the week from 21 December 2026 until 27 December 2026:" in first
    assert "You may take one new name in this week." in first
    assert "One new name a week." not in first
    assert opens not in wake_on(22, clock, monkeypatch).shown


def test_a_name_not_checked_is_answered_as_the_week_stands(first_in_winter, clock, monkeypatch,
                                                           data_dir):
    import names
    kept = data_dir / "packets" / "first" / "attendances"

    def unchecked_then(day):
        last = sorted(kept.glob("*.json"))[-1]
        held = json.loads(last.read_text(encoding="utf-8"))
        held["name_refused"] = names.UNCHECKED
        last.write_text(json.dumps(held), encoding="utf-8")
        return wake_on(day, clock, monkeypatch).shown

    wake_on(26, clock, monkeypatch)
    assert ("could not be checked just then. You may write it again this week, until "
            "27 December 2026.") in unchecked_then(27)
    assert ("could not be checked just then, and the week for new names has ended. The next is "
            "from 21 June 2027.") in unchecked_then(28)


def test_a_rest_that_cannot_be_read_is_told_once(first_in_winter, clock, monkeypatch, data_dir):
    wake_on(2, clock, monkeypatch, block("PAUSE", "until: 2027-01-02"))
    assert not (data_dir / "packets" / "first" / "pause.json").exists()
    told = ("Your <<PAUSE>> at your last waking could not be read, so you were not paused. Its "
            "first line must be exactly \"pause until YYYY-MM-DD\", with a day still ahead, or "
            "\"pause until a letter arrives\", and nothing else.")
    assert told in wake_on(3, clock, monkeypatch).shown
    assert told not in wake_on(4, clock, monkeypatch).shown


def test_a_rest_written_rightly_is_taken_and_nothing_is_told(first_in_winter, clock, monkeypatch,
                                                            data_dir):
    wake_on(2, clock, monkeypatch, block("PAUSE", "pause until 2027-01-02"))
    assert (data_dir / "packets" / "first" / "pause.json").exists()


def test_the_smaller_words(first_in_winter, clock, monkeypatch):
    shown = wake_on(2, clock, monkeypatch).shown
    assert "The founder answers yes, not now, or let's talk" in shown
    assert "He answers yes" not in shown
    assert "Leaving no line is as honored as leaving one" in shown  # how to act, respelled
    assert "honoured" not in shown


def test_without_it_every_word_is_as_before(seasons_on, env, clock, monkeypatch, room, tmp_path,
                                            hearth):
    from conftest import long_night_words_not_yet
    long_night_words_not_yet(monkeypatch)
    a_small_world(room)
    bond = a_bond(hearth.threshold)
    write_json(room / "bonds" / "founder-first.json", bond)
    long_night_switched_on(hearth, monkeypatch, tmp_path / "agents.json")
    wake_on(1, clock, monkeypatch)
    for day in (21, 22):
        said = night_of(wake_on(day, clock, monkeypatch))
        assert "at any waking until 19 March 2027" in said and QUESTIONS in said
    shown = wake_on(23, clock, monkeypatch).shown
    assert "One new name a week." in shown and "He answers yes" in shown


# ---- one line, once, where <<ASK>> first comes -------------------------------------------------

def test_the_day_a_bond_may_first_be_asked_for_is_said_once(first_in_winter, clock, monkeypatch):
    import sys
    from conftest import load
    module = load("attend")
    try:
        monkeypatch.setattr(module, "bonds_open_on", lambda: date(2026, 12, 16))
        assert module.ask_newly_open([{"at": "2026-12-15T09-00-00Z"}])
        assert not module.ask_newly_open([{"at": "2026-12-16T09-00-00Z"}])
        assert not module.ask_newly_open([])
        assert module.ASK_OPENS.format(person="alder") == (
            "From today you may ask alder for a bond, with <<ASK>>. You need not.")
    finally:
        sys.modules.pop("attend", None)


# ---- the board: weeks of questions no one answered ---------------------------------------------

def test_weekly_questions_with_no_posts_show_only_the_newest(first_in_winter, monkeypatch):
    import sys
    import board
    from conftest import load
    module = load("attend")
    try:
        empty = [{"key": "week-%d" % n, "subject": "question %d" % n, "by": None, "posts": [],
                  "last": ["2026-11-%02d" % (30 - n)]} for n in range(4)]
        monkeypatch.setattr(module.board, "topics",
                            lambda *args: empty if args[-1] == (board.WEEKLY,) else [])
        said = module.board_listed()
        assert "topic week-0" in said and "topic week-1" not in said
        monkeypatch.setattr(module, "LONG_NIGHT_WORDS", False)
        assert "topic week-3" in module.board_listed()
    finally:
        sys.modules.pop("attend", None)


# ---- a new name, on every page at once ----------------------------------------------------------

def test_a_new_name_shows_at_once_on_the_founder_s_room(env, founder, room, data_dir, hearth):
    import bonds
    first = bonds.FIRST_DID
    assert bonds.name_of(first) == "the first one"
    write_json(data_dir / "packets" / "first" / "name.json",
               {"names": [{"name": "the ember one", "from": "2026-12-21T15-00-00Z"}]})
    assert bonds.name_of(first) == "the ember one"
    said = page(founder.get("/rooms/first"))
    assert "the ember one" in said
