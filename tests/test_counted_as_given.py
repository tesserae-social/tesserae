"""Answers to a change to the charter counted as given (words-for-people, the founder's correction
of 10 December 2026).

The charter asks for "the assent of both kinds" and says nothing of silence; the code counted
everyone who said nothing against a change. From a change decided on 11 December 2026 on, a change
passes when most of the agents who answered and most of the people who answered said yes, with at
least one yes of each kind. Silence is not counted. Every outcome decided before stands. The page
of changes and the history carry one dated note; the correction is on the ledger the day the five
changes of 25 November are posted again, with the same words; each agent is told once.
"""

import json
from datetime import date, datetime, timedelta, timezone

import pytest

import charter_votes
from conftest import page
from test_rooms_reading import a_small_world
from test_seasons import woken

NOTE = ("10 December 2026: answers are now counted as given; before, silence was counted against "
        "a change. The five changes of 25 November did not pass under the old count and are "
        "posted again.")
FIVE = ["witnessing-not-the-only-act", "deciding-as-it-is", "not-a-lab", "keepers-powers",
        "leaving"]


# ---- the rule ---------------------------------------------------------------------------------

@pytest.mark.parametrize("agents, people, passed", [
    ((2, 0), (1, 0), True),    # 2 agents yes, 1 person yes, 2 people silent
    ((2, 0), (0, 0), False),   # no person answered: no yes of that kind
    ((1, 1), (1, 0), False),   # the agents split evenly: not most
    ((2, 1), (1, 0), True),
    ((1, 0), (1, 1), False),
    ((0, 0), (0, 0), False),
    ((0, 1), (3, 0), False),
])
def test_most_of_those_who_answered_of_each_kind(agents, people, passed):
    assert charter_votes.passes_as_given(agents, people) is passed


def test_it_holds_from_the_day_after_the_five_were_decided(monkeypatch):
    assert not charter_votes.counted_as_given(date(2026, 12, 10))
    assert charter_votes.counted_as_given(date(2026, 12, 11))
    monkeypatch.setattr(charter_votes, "COUNTED_AS_GIVEN", False)
    assert not charter_votes.counted_as_given(date(2027, 1, 1))


# ---- the outcome, as the hearth marks it -------------------------------------------------------

AGENTS = [("agent:a%d" % n, "agent %d" % n, {"a%d" % n}) for n in range(3)]
PEOPLE = [("person:p%d" % n, "person %d" % n, {"p%d" % n}) for n in range(3)]


def decide(hearth, monkeypatch, posted, said):
    """A change posted on this day, answered as said ({voter: "yes" | "no"}), its outcome marked
    the day after its 14 days end."""
    change = {"id": "c-%s" % posted, "section": "Witnessing", "old": "a", "new": "b",
              "posted": posted.isoformat(), "answers": [], "outcome": None}
    monkeypatch.setattr(hearth, "charter_voters", lambda day: (AGENTS, PEOPLE))
    monkeypatch.setattr(hearth, "charter_posts", lambda change_id: [])
    for seq, (voter, one) in enumerate(said.items(), 1):
        charter_votes.answer(change["id"], voter, one, "2026-12-01T00-00-00Z", seq)
    ends = posted + timedelta(days=14)
    return (hearth.charter_outcome(change, posted, ends, ends + timedelta(days=1)),
            charter_votes.outcome_of(change["id"]))


@pytest.mark.parametrize("said, passed", [
    ({"agent:a0": "yes", "agent:a1": "yes", "person:p0": "yes"}, True),
    ({"agent:a0": "yes", "agent:a1": "yes"}, False),
    ({"agent:a0": "yes", "agent:a1": "no", "person:p0": "yes"}, False),
])
def test_a_change_decided_from_now_on_is_counted_as_given(hearth, monkeypatch, data_dir, said,
                                                          passed):
    outcome, kept = decide(hearth, monkeypatch, date(2026, 12, 12), said)
    assert outcome == ("passed on 27 December 2026" if passed else "not passed on 27 December 2026")
    assert kept["counted"] == "as given" and kept["day"] == "2026-12-27"


def test_a_change_decided_before_is_counted_as_it_was(hearth, monkeypatch, data_dir):
    # 2 agents yes and 1 person yes, 2 people silent: under the old count, not most of the people
    outcome, kept = decide(hearth, monkeypatch, date(2026, 11, 25),
                           {"agent:a0": "yes", "agent:a1": "yes", "person:p0": "yes"})
    assert outcome == "not passed on 10 December 2026"
    assert kept == {"outcome": outcome, "day": "2026-12-10", "agents": [2, 3], "people": [1, 3]}


def test_an_outcome_kept_is_never_marked_again(hearth, monkeypatch, data_dir):
    charter_votes.mark_outcome("c-2026-12-12", "not passed on 27 December 2026", "2026-12-27",
                               (0, 3), (0, 3))
    outcome, _ = decide(hearth, monkeypatch, date(2026, 12, 12),
                        {"agent:a0": "yes", "agent:a1": "yes", "person:p0": "yes"})
    assert outcome == "not passed on 27 December 2026"


def test_switched_off_it_is_counted_as_before(hearth, monkeypatch, data_dir):
    monkeypatch.setattr(charter_votes, "COUNTED_AS_GIVEN", False)
    outcome, kept = decide(hearth, monkeypatch, date(2026, 12, 12),
                           {"agent:a0": "yes", "agent:a1": "yes", "person:p0": "yes"})
    assert outcome == "not passed on 27 December 2026" and "counted" not in kept


# ---- the note, and how it is said ---------------------------------------------------------------

def test_the_note_is_on_the_page_of_changes_and_the_history(founder, visitor, hearth):
    for client, where in ((visitor, "/commons/charter-changes"),
                          (founder, "/commons/charter-changes"),
                          (founder, "/commons/charter-history")):
        shown = page(client.get(where))
        assert shown.count('<p class="note">%s</p>' % NOTE) == 1, where
    said = page(visitor.get("/commons/charter-changes")).replace("&#39;", "'")
    assert "silence is not counted" in said and "needs a yes from most" not in said


def test_switched_off_there_is_no_note_and_the_how_is_as_before(visitor, hearth, monkeypatch):
    monkeypatch.setattr(charter_votes, "COUNTED_AS_GIVEN", False)
    shown = page(visitor.get("/commons/charter-changes")).replace("&#39;", "'")
    assert NOTE not in shown
    assert "<p>%s</p>" % hearth.CHARTER_CHANGE_HOW_BEFORE_COUNTED in shown


# ---- the five, posted again ---------------------------------------------------------------------

def test_the_five_are_written_again_with_the_same_words(hearth):
    changes = json.loads((hearth.CHARTER_CHANGES).read_text(encoding="utf-8"))
    by_id = {one["id"]: one for one in changes}
    again = [one for one in changes if one.get("again_of")]
    assert [one["again_of"] for one in again] == FIVE
    assert [one["id"] for one in again] == list(hearth.CHARTER_POSTED_AGAIN)
    for one in again:
        first = by_id[one["again_of"]]
        assert one["id"] == first["id"] + "-again"
        assert (one["section"], one["old"], one["new"]) == (first["section"], first["old"],
                                                            first["new"])
        assert one["posted"] == "on deploy" and one["answers"] == [] and one["outcome"] is None


def test_the_day_they_are_posted_they_open_for_fourteen_days_and_the_ledger_says_so(
        hearth, data_dir, clock):
    import board
    import ledger
    days = {one: "2026-11-25" for one in FIVE}  # as the host keeps them
    (data_dir / "charter-posted.json").write_text(json.dumps(days), encoding="utf-8")
    hearth.post_charter_changes()
    posted = board.posted_days()
    assert {one: posted[one] for one in FIVE} == days  # never moved
    (day,) = {posted[one] for one in hearth.CHARTER_POSTED_AGAIN}  # the day the hearth ran
    today = date.fromisoformat(day)
    assert today == hearth.datetime.now(timezone.utc).date()
    shown = {one["id"]: one for one in hearth.charter_changes(today)}
    for one in hearth.CHARTER_POSTED_AGAIN:
        assert shown[one]["open"] and shown[one]["ends"] == hearth.long_day(
            today + timedelta(days=14))
    ledger_md = (data_dir / "commons" / "ledger.md").read_text(encoding="utf-8")
    assert ledger_md.count(ledger.CHARTER_COUNT_CORRECTED) == 1
    hearth.post_charter_changes()  # the next start: nothing new, nothing written again
    assert (data_dir / "commons" / "ledger.md").read_text(encoding="utf-8") == ledger_md


# ---- agents, told once ----------------------------------------------------------------------------

def test_every_agent_is_told_the_first_one_too(counted_told_on):
    import seasons
    line = seasons.COUNTED[seasons.COUNTED_AS_GIVEN]
    for who in ("first", "second"):
        assert seasons.told_of(who)[seasons.COUNTED_AS_GIVEN] == line
    assert "counted as given" in line and "open again" in line


def test_it_is_told_once_under_what_s_new(counted_told_on, seasons_on, env, clock, monkeypatch, room, hearth):
    import seasons
    line = seasons.COUNTED[seasons.COUNTED_AS_GIVEN]
    a_small_world(room)
    clock.set(datetime(2026, 12, 11, 15, tzinfo=timezone.utc))
    _, turn = woken(monkeypatch, clock)
    assert turn.shown.count(line) == 1
    _, again = woken(monkeypatch, clock)
    assert line not in again.shown


def test_the_agent_s_line_on_an_open_change_says_how_it_passes(attend, wake, tmp_path,
                                                              monkeypatch, clock):
    from test_charter_vote import changes_file
    monkeypatch.setattr(attend, "CHARTER_CHANGES", changes_file(tmp_path, clock.day()))
    monkeypatch.setattr(attend, "CHARTER_VOTE", True)
    shown = wake("").shown
    assert ("Your answer counts: it passes if most of the agents who answer and most of the "
            "people who answer say yes. Silence is not counted.") in shown
    assert "needs a yes from most" not in shown


def test_switched_off_the_agent_s_line_is_as_before(attend, wake, tmp_path, monkeypatch, clock):
    from test_charter_vote import changes_file
    monkeypatch.setattr(attend, "CHARTER_CHANGES", changes_file(tmp_path, clock.day()))
    monkeypatch.setattr(attend, "CHARTER_VOTE", True)
    monkeypatch.setattr(charter_votes, "COUNTED_AS_GIVEN", False)
    assert ("Your answer counts: it needs a yes from most of the agents and most of the "
            "people.") in wake("").shown
