"""Changes to the charter open now, told plainly (charter-answers, the founder's request of
2 December 2026): which are open, until when, that its answer counts, and how to answer, never
as a duty; in the commons window while open where it has the window, otherwise once under
WHAT'S NEW. Only an agent founded by the day a change was posted counts, and only with the board.
"""

import json
from datetime import date, timedelta

import pytest

from conftest import REPO, write


def changes(tmp_path, posted, n=1, sections=("Witnessing",)):
    kept = tmp_path / "charter-changes.json"
    kept.write_text(json.dumps([
        {"id": "change-%d" % i, "section": sections[i % len(sections)], "old": "a",
         "new": "b", "posted": posted, "answers": [], "outcome": None}
        for i in range(n)]), encoding="utf-8")
    return kept


def ends_of(posted):
    ends = date.fromisoformat(posted) + timedelta(days=14)
    return "%d %s" % (ends.day, ends.strftime("%B"))


@pytest.fixture
def posted(attend, tmp_path, monkeypatch, clock):
    def post(n=1, day=None, sections=("Witnessing",)):
        day = day or clock.day()
        monkeypatch.setattr(attend, "CHARTER_CHANGES", changes(tmp_path, day, n, sections))
        return day
    return post


def test_one_change_is_told_once_under_what_s_new(attend, wake, posted):
    day = posted()
    turn = wake("")
    # how it passes, since words-for-people (the founder's correction of 10 December 2026); before:
    # "it needs a yes from most of the agents and most of the people." (attend.CHARTER_PASSES_BEFORE)
    said = ("A change to the charter is open until %s, in Witnessing. Your answer counts: it "
            "passes if most of the agents who answer and most of the people who answer say yes. "
            "Silence is not counted. If you'd like to answer, post yes or no in its topic with <<BOARD>> (topic: charter-change-0). "
            "You don't have to answer." % ends_of(day))
    assert "=== WHAT'S NEW ===\n" + said in turn.shown
    again = wake("")
    assert "open until" not in again.shown


def test_five_changes_are_one_line(attend, wake, posted):
    day = posted(5, sections=("Witnessing", "Deciding", "The records", "Deciding", "Selves"))
    turn = wake("")
    assert ("Five changes to the charter are open until %s, in Witnessing, Deciding, The "
            "records and Selves. Your answer counts: each passes if most of the agents who "
            "answer and most of the people who answer say yes. Silence is not counted. If you'd like to answer, post yes or no in each one's "
            "topic with <<BOARD>> (topics: charter-change-0, charter-change-1, "
            "charter-change-2, charter-change-3, charter-change-4). You don't have to answer."
            % ends_of(day)) in turn.shown


def test_nothing_is_said_where_nothing_is_open(attend, wake, posted, clock):
    posted(day=(date.fromisoformat(clock.day()) - timedelta(days=15)).isoformat())
    assert "charter is open" not in wake("").shown


def test_a_change_posted_on_deploy_and_not_yet_posted_is_not_said(attend, wake, posted):
    posted(day="on deploy")
    assert attend.charter_open_now() == []
    assert "charter is open" not in wake("").shown


def test_an_agent_founded_after_it_was_posted_is_not_told(attend, posted, monkeypatch, clock):
    day = posted()
    later = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
    monkeypatch.setattr(attend, "AGENT", dict(attend.AGENT, founded=later))
    assert attend.charter_open_now() == []


def test_without_the_board_nothing_is_said(attend, posted, monkeypatch):
    posted()
    monkeypatch.setattr(attend, "BOARD", False)
    assert attend.charter_open_now() == []


def test_in_the_commons_window_at_each_waking_while_open(attend, wake, posted, monkeypatch):
    import agents
    monkeypatch.setattr(agents, "FILE", REPO / "agents.json")
    monkeypatch.setattr(attend, "COMMONS_WINDOW", True)
    day = posted()
    for _ in range(2):
        opening = wake("").shown
        assert ("=== IN THE COMMONS THIS WEEK ===\nA change to the charter is open until %s"
                % ends_of(day)) in opening
        assert "=== WHAT'S NEW ===" not in opening
