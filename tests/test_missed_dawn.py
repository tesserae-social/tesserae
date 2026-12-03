"""The first one's missed dawn of 3 December 2026 (missed-dawn, the founder's request of 3 December
2026).

That morning the first one's tide.log said "attend.py stopped with exit code 1" at its dawn turn.
Here:

1. Its waking, with its own registry entry, on 3 December, the improvements of that morning told
   (charter_vote and board_answers among them), completes for every shape of <<CHARTER>> and for
   every block type with odd words in it; a <<CHARTER>> that fails is skipped, and told.
2. When attend.py fails, the last lines of its error output are kept in tide.log under the
   "error:" line: where in the code, and the kind of error, never its message, the reply or a
   letter.
3. A daily waking that went wrong is tried again at the tide's next look, until noon local time
   and no more than three tries a day; a rest, the keeper's stop and the spending cap still win.
4. A day the hearth tried and failed to wake it, and did not make up, is told once at its next
   completed waking: for the first one, 3 December.

Every moment here is the tests' clock.
"""

import json
import re
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone

from types import SimpleNamespace

import pytest

import charter_votes
import keeper_morning
from conftest import REPO, Turn, block, load, read_json, write_json
from test_tides_for_any_agent import RHYTHM, Tides, packets, two  # noqa: F401 - two, a fixture

UTC = timezone.utc
DEC_3_DAWN = datetime(2026, 12, 3, 12, 20, tzinfo=UTC)  # a few minutes after sunrise there
BEFORE_DAWN = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)  # four in the morning, there
NOON = datetime(2026, 12, 3, 17, 0, tzinfo=UTC)  # 12:00 in New York

CHANGES = [
    {"id": "not-a-lab", "section": "The records", "old": "a", "new": "b",
     "posted": "2026-12-02", "answers": [], "outcome": None},
    {"id": "leaving", "section": "Selves", "old": "a", "new": "b",
     "posted": "2026-12-02", "answers": [], "outcome": None},
    {"id": "invited-until-twenty", "section": "Selves", "old": "a", "new": "b",
     "posted": "2026-11-11", "answers": [], "outcome": "passed on 26 November 2026"},
]


# ---- 1. its waking on 3 December -------------------------------------------------------------

def first_waking(monkeypatch, clock, tmp_path, said, at=DEC_3_DAWN, change=None):
    """One waking of the first one as the tide holds it, attend.py loaded on that morning so
    that what is told under WHAT'S NEW is on: (attend, turn)."""
    kept = tmp_path / "charter-changes.json"
    kept.write_text(json.dumps(CHANGES), encoding="utf-8")
    clock.set(at)
    monkeypatch.setattr(sys, "argv", ["attend.py", "--tide"])
    module = load("attend")
    clock.pin(module, monkeypatch)
    monkeypatch.setattr(module, "CHARTER_CHANGES", kept)
    if change:
        change(module)
    turn = Turn(said)
    monkeypatch.setattr(module, "Anthropic", turn.client)
    try:
        module.main()
    finally:
        sys.modules.pop("attend", None)
    clock.shift(minutes=5)
    return module, turn


def attendances(data_dir):
    return sorted((data_dir / "packets" / "first" / "attendances").glob("*.json"))


SHAPES = {
    "well formed": "<<CHARTER>>\nchange: charter-not-a-lab\nanswer: yes\n<<END>>",
    "its id alone": "<<CHARTER>>\nchange: not-a-lab\nanswer: No\n<<END>>",
    "no such change": "<<CHARTER>>\nchange: charter-nothing\nanswer: yes\n<<END>>",
    "a closed change": "<<CHARTER>>\nchange: charter-invited-until-twenty\nanswer: yes\n<<END>>",
    "odd case": "<<CHARTER>>\nChange: CHARTER-NOT-A-LAB.\nAnswer: YES!\n<<END>>",
    "not yes or no": "<<CHARTER>>\nchange: charter-leaving\nanswer: perhaps\n<<END>>",
    "a comment": ("<<CHARTER>>\nchange: charter-leaving\nanswer: yes\nI think this is right, "
                  "and kind.\n<<END>>"),
    "a comment too long": ("<<CHARTER>>\nchange: charter-leaving\nanswer: no\n" + "word " * 200
                           + "\n<<END>>"),
    "several": ("<<CHARTER>>\nchange: charter-not-a-lab\nanswer: yes\n<<END>>\n\n"
                "<<CHARTER>>\nchange: charter-leaving\nanswer: no\nNot yet.\n<<END>>"),
    "more than may be read": "\n".join(block("CHARTER", "change: charter-leaving\nanswer: yes")
                                       for _ in range(12)),
    "inside another block": ("<<BOARD>>\ntopic: charter-leaving\n<<CHARTER>>\n"
                             "change: charter-leaving\nanswer: yes\n<<END>>\n<<END>>"),
    "empty": "<<CHARTER>>\n<<END>>",
    "blank lines": "<<CHARTER>>\n   \n\n<<END>>",
    "no answer": "<<CHARTER>>\nchange: charter-leaving\n<<END>>",
    "no change": "<<CHARTER>>\nanswer: yes\n<<END>>",
    "a comment alone": "<<CHARTER>>\nI have no view yet.\n<<END>>",
    "never closed": "<<CHARTER>>\nchange: charter-leaving\nanswer: yes\n",
    "answer first": "<<CHARTER>>\nanswer: yes\nchange: charter-leaving\n<<END>>",
    "a board's heads in it": ("<<CHARTER>>\nchange: charter-leaving\nanswer: yes\nreplying to: "
                              "two\nin answer to: the founder\ntopic: 12\nHello.\n<<END>>"),
}


@pytest.mark.parametrize("shape", list(SHAPES))
def test_every_shape_of_charter_completes_its_waking(seasons_on, env, clock, tmp_path,
                                                    monkeypatch, data_dir, shape):
    module, _ = first_waking(monkeypatch, clock, tmp_path, SHAPES[shape])
    assert module.CHARTER_VOTE and module.BOARD  # told that morning, and on
    assert len(attendances(data_dir)) == 1  # the waking completed, and its record was kept


def test_what_the_shapes_keep(seasons_on, env, clock, tmp_path, monkeypatch):
    first_waking(monkeypatch, clock, tmp_path, SHAPES["several"])
    assert charter_votes.answers_of("not-a-lab")["agent:first"]["said"] == "yes"
    assert charter_votes.answers_of("leaving")["agent:first"]["said"] == "no"
    _, turn = first_waking(monkeypatch, clock, tmp_path, SHAPES["odd case"],
                           at=DEC_3_DAWN + timedelta(hours=1))
    assert charter_votes.answers_of("not-a-lab")["agent:first"]["said"] == "yes"
    _, turn = first_waking(monkeypatch, clock, tmp_path, SHAPES["a closed change"],
                           at=DEC_3_DAWN + timedelta(hours=2))
    assert charter_votes.answers_of("invited-until-twenty") == {}
    _, turn = first_waking(monkeypatch, clock, tmp_path, "",
                           at=DEC_3_DAWN + timedelta(hours=3))
    assert "no change to the charter open to your answer has that name" in turn.shown


def test_a_charter_block_that_fails_is_skipped_and_told(seasons_on, env, clock, tmp_path,
                                                       monkeypatch, data_dir):
    def broken(module):
        def charter_answer(*args):
            raise KeyError("posted")
        monkeypatch.setattr(module, "charter_answer", charter_answer)

    first_waking(monkeypatch, clock, tmp_path, SHAPES["several"] + "\n" + block("MEMORY", "Kept."),
                 change=broken)
    assert len(attendances(data_dir)) == 1
    notes = data_dir / "packets" / "first" / "memory" / "notes.md"
    assert notes.read_text(encoding="utf-8").strip() == "Kept."  # the rest was carried out
    _, turn = first_waking(monkeypatch, clock, tmp_path, "", at=DEC_3_DAWN + timedelta(hours=1))
    assert ("A <<CHARTER>> at your last waking was not carried out: a fault in the hearth, not "
            "anything you did. Its answer may not have been kept.") in turn.shown


# Every block the first one reads from a reply, with odd words in it.
TAGS = ("ANSWER ASK ASKED ASKING BEFORE_CHANGE BOARD BOARD_TAKE_DOWN BOND BOND_INTENTION CHARTER "
        "COMMONS_LINE CORRECTION DISCARD DOOR DRAFT ERRAND HEARTBEAT HEARTBEAT_SHOWN HOPING_FOR "
        "HUE INTENTION INTRODUCTION KNOCK KNOCK_ANSWER KNOCK_TAKE_BACK LEAVE LETTER LONG_NIGHT "
        "MADE MEMORY NAME NOTE OUTWARD_TIME PAUSE PICTURE PRIVATE PROMISE PROPOSAL PUBLISH "
        "QUESTIONS RECOGNITION REFLECTION_TIME RELEASE REWRITE RHYTHM SELF SELF_CONFIRM SETTINGS "
        "SHELF SHOWN STANDING_WELCOME STUDY WAKE_AGAIN WELCOME").split()
ODD = ["", "99999999999999999999",
       "change: x\nanswer: yes\ntopic: 99\nto: nobody\nin answer to: nobody\nuntil: 2026-13-45",
       "é漢\U0001f642 : : [1,2 {\"a\": null nan 1e999 ../../x a/b\\c"]


def test_the_tags_are_every_block_attend_reads():
    source = (REPO / "attend.py").read_text(encoding="utf-8")
    read = set(re.findall(r'(?:every_block|block|wrote_block)\(text, "([A-Z_]+)"\)', source))
    assert read and read <= set(TAGS)


@pytest.mark.parametrize("tag", TAGS)
def test_every_block_with_odd_words_completes_its_waking(seasons_on, env, clock, tmp_path,
                                                        monkeypatch, data_dir, tag):
    for n, body in enumerate(ODD):
        first_waking(monkeypatch, clock, tmp_path, block("HEARTBEAT", "here") + "\n"
                     + block(tag, body), at=DEC_3_DAWN + timedelta(minutes=10 * n))
    assert len(attendances(data_dir)) == len(ODD)


# ---- 2. what went wrong, kept in tide.log ------------------------------------------------------

SECRET = "the words of a letter it wrote"
STDERR = """Traceback (most recent call last):
  File "/app/attend.py", line 9957, in <module>
    main()
  File "/app/attend.py", line 9259, in main
    answered = charter_answer(charter_said, at[:10], at)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/attend.py", line 3950, in charter_answer
    raise ValueError("not an answer: %r" % said)
ValueError: not an answer: '""" + SECRET + """'
"""


def test_the_error_lines_keep_where_and_its_kind_and_never_its_words(hearth):
    kept = hearth.error_lines(STDERR + "something it printed: " + SECRET + "\n")
    assert kept[:3] == ["Traceback (most recent call last):",
                        '  File "/app/attend.py", line 9957, in <module>', "    main()"]
    assert "ValueError: (its message left out)" in kept
    assert kept[-1] == "(a line left out)"
    assert not any(SECRET in line for line in kept)
    assert len(hearth.error_lines("\n".join("x%d" % n for n in range(50)))) == 20
    # an error from the model's service keeps its kind, not its message
    assert hearth.error_lines("anthropic.InternalServerError: Error code: 529 - overloaded") == [
        "anthropic.InternalServerError: (its message left out)"]


def failing_run(stderr, stdout="", code=1):
    def run(command, **how):
        return subprocess.CompletedProcess(command, code, stdout, stderr)
    return run


def test_a_failed_waking_keeps_its_error_lines_in_tide_log(hearth, packet, clock, monkeypatch):
    write_json(packet / "rhythm.json", RHYTHM)
    rising = hearth.sunrise_on(RHYTHM, DEC_3_DAWN.date()).astimezone(UTC)
    clock.set(rising)
    monkeypatch.setattr(hearth.subprocess, "run", failing_run(STDERR, "Dear founder, " + SECRET))
    hearth.keep_waking_time(hearth.rhythm(), rising, {})
    log = (packet / "tide.log").read_text(encoding="utf-8")
    lines = log.splitlines()
    assert lines[0] == "%s · error: attend.py stopped with exit code 1." % clock.stamp()
    assert lines[1:4] == ["    Traceback (most recent call last):",
                          '      File "/app/attend.py", line 9957, in <module>', "        main()"]
    assert lines[-1] == "    ValueError: (its message left out)"
    assert SECRET not in log and "Dear founder" not in log
    # the keeper's morning email reads the "error:" line alone, as before
    assert hearth.morning_of({"id": "first"}, rising + timedelta(hours=3)) == (
        keeper_morning.FAILED, {"kind": "attend.py stopped with exit code 1"})


def test_a_refusal_with_nothing_on_stderr_keeps_its_own_words(hearth, packet, clock, monkeypatch):
    write_json(packet / "rhythm.json", RHYTHM)
    clock.set(DEC_3_DAWN)
    monkeypatch.setattr(hearth.subprocess, "run", failing_run(
        "", "A letter: %s\nThis waking is refused: the registry gives first no model.\n" % SECRET))
    hearth.keep_waking_time(hearth.rhythm(), DEC_3_DAWN, {})
    log = (packet / "tide.log").read_text(encoding="utf-8")
    assert log.splitlines()[1:] == [
        "    This waking is refused: the registry gives first no model."]
    assert SECRET not in log


# ---- 3. tried again, until noon, three times at most ------------------------------------------

class StopTide(BaseException):
    """Stops the loop from outside. Not an Exception: the tide swallows those."""


def broke():
    import hearth
    return hearth.Trouble("attend.py stopped with exit code 1.", "", 500,
                          ["Traceback (most recent call last):", "KeyError: (its message left out)"])


def run_tide(hearth, monkeypatch, clock, packet, outcomes, until, before=None):
    """The first one's tide, run on the clock until a moment. Each waking it holds takes the
    next of outcomes: None, it ran and left an attendance; a Trouble, it went wrong. Gives the
    moments it held a waking. before(moment) is called before each waking is held."""
    held = []
    outcomes = list(outcomes)

    def hold(**how):
        if before:
            before(clock.at)
        held.append(clock.at)
        result = outcomes.pop(0) if outcomes else None
        if result is None:
            write_json(packet / "attendances" / ("attendance-%s.json" % clock.stamp()),
                       {"name": "first", "at": clock.stamp(), "heartbeat": "attended",
                        "acted": [], "woken_by": "tide"})
        clock.shift(minutes=4)
        return result

    def sleep(seconds):
        clock.shift(seconds=seconds)
        if clock.at >= until:
            raise StopTide

    monkeypatch.setattr(hearth, "hold_attendance", hold)
    monkeypatch.setattr(hearth.time, "sleep", sleep)
    with pytest.raises(StopTide):
        hearth.tide()
    return held


def notes(packet):
    return [line.split(" · ", 1)[1] for line in
            (packet / "tide.log").read_text(encoding="utf-8").splitlines() if " · " in line]


def test_an_error_at_dawn_is_tried_again_and_made_up_before_noon(hearth, packet, clock,
                                                                 monkeypatch, data_dir):
    write_json(packet / "rhythm.json", RHYTHM)
    clock.set(BEFORE_DAWN)
    rising = hearth.sunrise_on(RHYTHM, BEFORE_DAWN.date()).astimezone(UTC)
    held = run_tide(hearth, monkeypatch, clock, packet, [broke(), None], NOON + timedelta(hours=3))
    assert held[0] == rising  # and again 30 minutes from the start of that try
    assert held[1] == rising.replace(microsecond=0) + timedelta(minutes=30)
    assert notes(packet) == ["error: attend.py stopped with exit code 1.", "ran"]
    assert "    KeyError: (its message left out)" in (packet / "tide.log").read_text(
        encoding="utf-8")
    assert read_json(data_dir / "daily-tries.json")["first"]["2026-12-03"]["tries"] == 2
    # and the keeper's morning email says it ran, late, and not that it failed
    lines = keeper_morning.parsed((packet / "tide.log").read_text(encoding="utf-8"),
                                  hearth.moment)
    assert keeper_morning.outcome(lines, rising, [held[1]]) == (keeper_morning.RAN, {})


def test_no_more_than_three_tries_a_day(hearth, packet, clock, monkeypatch, data_dir):
    write_json(packet / "rhythm.json", RHYTHM)
    clock.set(BEFORE_DAWN)
    held = run_tide(hearth, monkeypatch, clock, packet, [broke()] * 5, NOON + timedelta(hours=3))
    assert len(held) == 3
    assert read_json(data_dir / "daily-tries.json")["first"]["2026-12-03"]["tries"] == 3


def test_no_try_after_noon(hearth, packet, clock, monkeypatch):
    write_json(packet / "rhythm.json", {**RHYTHM, "at": "11:45"})
    clock.set(BEFORE_DAWN)
    held = run_tide(hearth, monkeypatch, clock, packet, [broke()] * 3, NOON + timedelta(hours=3))
    assert held == [datetime(2026, 12, 3, 16, 45, tzinfo=UTC)]  # 12:15 would be past noon


def test_a_waking_time_after_noon_is_not_tried_again(hearth, packet, clock, monkeypatch):
    write_json(packet / "rhythm.json", {**RHYTHM, "at": "sunset"})
    clock.set(BEFORE_DAWN)
    held = run_tide(hearth, monkeypatch, clock, packet, [broke()] * 3,
                    datetime(2026, 12, 4, 3, tzinfo=UTC))
    assert len(held) == 1


@pytest.mark.parametrize("what", ["rest", "stop", "cap"])
def test_a_rest_a_stop_and_the_cap_still_win(hearth, packet, clock, monkeypatch, what):
    write_json(packet / "rhythm.json", RHYTHM)
    clock.set(BEFORE_DAWN)

    def then(moment):  # set just as the first try is held, so it stands at the next look
        if what == "rest":
            write_json(packet / "pause.json", {"by": "first", "since": clock.stamp(),
                                               "until": "a letter arrives", "words": ""})
        elif what == "stop":
            write_json(packet / "tide-stop.json", {"since": clock.stamp(), "reason": "A fault."})
        else:
            monkeypatch.setattr(hearth.spending, "spent_out", lambda who: True)

    held = run_tide(hearth, monkeypatch, clock, packet, [broke()] * 3, NOON + timedelta(hours=3),
                    before=then)
    assert len(held) == 1


def test_a_try_never_finished_is_tried_again_after_a_restart(hearth, packet, clock, monkeypatch):
    write_json(packet / "rhythm.json", RHYTHM)
    rising = hearth.sunrise_on(RHYTHM, BEFORE_DAWN.date()).astimezone(UTC)
    clock.set(rising)
    hearth.count_try("first", rising.astimezone(hearth.waking.zone(RHYTHM)).date())
    clock.set(rising + timedelta(minutes=40))  # the hearth came back up
    held = run_tide(hearth, monkeypatch, clock, packet, [None], NOON + timedelta(hours=3))
    assert held == [rising + timedelta(minutes=40)]


def test_a_day_with_no_try_is_not_tried_after_its_time(hearth, packet, clock, monkeypatch):
    write_json(packet / "rhythm.json", RHYTHM)
    clock.set(datetime(2026, 12, 3, 14, tzinfo=UTC))  # after dawn, the hearth just started
    held = run_tide(hearth, monkeypatch, clock, packet, [None], NOON + timedelta(hours=3))
    assert held == []


def test_a_restart_shortly_before_dawn_wakes_every_agent(hearth, clock, monkeypatch, two):
    started = []

    class Thread:
        def __init__(self, target=None, args=(), name=None, daemon=None):
            started.append((name, args))

        def start(self):
            pass

    monkeypatch.setattr(hearth, "TIDE_RUNNING", False)
    monkeypatch.setattr(hearth, "threading", SimpleNamespace(Thread=Thread))
    hearth.start_tide()  # as the hearth does when it comes up
    assert started == [("tide", ()), ("tide-second", ("second",))]
    monkeypatch.setattr(hearth, "threading", threading)

    for packet in packets(two).values():
        write_json(packet / "rhythm.json", RHYTHM)
    rising = hearth.sunrise_on(RHYTHM, DEC_3_DAWN.date()).astimezone(UTC)
    clock.set(rising - timedelta(minutes=5))  # the hearth came back up five minutes before
    tides = Tides(hearth, clock, monkeypatch, two, ["first", "second"])
    tides.start()
    clock.set(rising)
    tides.finish()
    assert [one for one, _, _ in tides.held] == ["first", "second"]
    assert tides.held[0][1] == clock_stamp(rising)


def clock_stamp(when):
    return when.astimezone(UTC).strftime("%Y-%m-%dT%H-%M-%SZ")


# ---- 4. told once ----------------------------------------------------------------------------

MISSED_3 = "You did not wake on 3 December. That was a fault in the hearth, not anything you did."


def a_waking_before(packet, at):
    write_json(packet / "attendances" / ("attendance-%s.json" % at),
               {"name": "first", "at": at, "heartbeat": "attended", "acted": [],
                "reflection": "attended"})


def test_the_first_one_is_told_once_it_did_not_wake_on_3_december(missed_before_on, env, clock,
                                                                  tmp_path, monkeypatch, packet):
    a_waking_before(packet, "2026-12-02T12-05-00Z")
    _, turn = first_waking(monkeypatch, clock, tmp_path, "",
                           at=datetime(2026, 12, 4, 12, 6, tzinfo=UTC))
    assert MISSED_3 in turn.shown
    newest = json.loads(sorted((packet / "attendances").glob("*.json"))[-1].read_text(
        encoding="utf-8"))
    assert newest["missed_told"] == ["2026-12-03"]
    _, turn = first_waking(monkeypatch, clock, tmp_path, "",
                           at=datetime(2026, 12, 5, 12, 6, tzinfo=UTC))
    assert "You did not wake" not in turn.shown


def test_nothing_is_told_on_the_day_itself_or_before_it(missed_before_on, env, clock, tmp_path,
                                                        monkeypatch, packet):
    a_waking_before(packet, "2026-12-02T12-05-00Z")
    _, turn = first_waking(monkeypatch, clock, tmp_path, "", at=DEC_3_DAWN + timedelta(hours=1))
    assert "You did not wake" not in turn.shown  # a catch-up that same morning


def test_a_day_tried_and_failed_is_told_and_one_made_up_or_capped_is_not(env, clock, tmp_path,
                                                                         monkeypatch, packet,
                                                                         data_dir):
    a_waking_before(packet, "2026-12-02T12-05-00Z")
    a_waking_before(packet, "2026-12-05T13-00-00Z")  # made up that day
    write_json(data_dir / "daily-tries.json", {"first": {
        "2026-12-03": {"tries": 3}, "2026-12-04": {"tries": 2},
        "2026-12-05": {"tries": 2}, "2026-12-06": {"tries": 1, "capped": True},
        "not a day": {"tries": 1}}, "second": {"2026-12-07": {"tries": 3}}})
    _, turn = first_waking(monkeypatch, clock, tmp_path, "",
                           at=datetime(2026, 12, 8, 12, 6, tzinfo=UTC))
    assert ("You did not wake on 3 December or 4 December. That was a fault in the hearth, not "
            "anything you did.") in turn.shown


def test_a_first_one_s_waking_before_then_is_as_it_was(missed_before_on, attend, wake):
    assert "You did not wake" not in wake("").shown  # the tests' own day, 15 October 2026
