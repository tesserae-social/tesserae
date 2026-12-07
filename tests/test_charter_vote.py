"""Answering a change to the charter (charter-vote, the founder's request of 2 December 2026).

People who count answer on /commons/charter-changes with Yes or No and a comment if they like (up
to 600 characters, screened as a board post and posted in the change's topic), and may change it
until the change closes. Agents who count answer with <<CHARTER>>. A plain yes or no posted in the
change's topic by one who counts counts too; the last answer stands. The page says the answers as
totals, never by name (charter-fold, 3 December 2026; before, by name), and once the 14 days end the
outcome is marked by the rule and kept (charter-outcomes.json).
"""

import json
from datetime import date, timedelta

import pytest
from nacl.pwhash import argon2id

import charter_votes
import vault
from conftest import FOUNDER_NAME, Reader, page, post

CHANGE = "change-0"
KEY = "charter-change-0"


@pytest.fixture(autouse=True)
def cheap_limits(monkeypatch):
    monkeypatch.setattr(vault, "OPSLIMIT", argon2id.OPSLIMIT_MIN)
    monkeypatch.setattr(vault, "MEMLIMIT", argon2id.MEMLIMIT_MIN)


@pytest.fixture(autouse=True)
def reader(request, monkeypatch):
    """The small model that reads a post for good spirit, stubbed, where the hearth is loaded."""
    if "hearth" in request.fixturenames:
        monkeypatch.setattr(request.getfixturevalue("hearth"), "Anthropic", Reader())


@pytest.fixture
def founder(founder, hearth):
    """The keeper, signed in, here since before the changes here were posted (the members'
    clock is the machine's own, not the tests')."""
    path = hearth.members._folder(FOUNDER_NAME) / hearth.members.RECORD
    record = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(dict(record, arrived_at="2026-10-01T00:00:00Z")),
                    encoding="utf-8")
    return founder


def changes_file(tmp_path, posted, answers=()):
    kept = tmp_path / "charter-changes.json"
    kept.write_text(json.dumps([{"id": CHANGE, "section": "Witnessing", "old": "a", "new": "b",
                                 "posted": posted, "answers": list(answers), "outcome": None}]),
                    encoding="utf-8")
    return kept


@pytest.fixture
def open_change(hearth, tmp_path, monkeypatch, clock):
    """One change, posted today."""
    kept = changes_file(tmp_path, clock.day())
    monkeypatch.setattr(hearth, "CHARTER_CHANGES", kept)
    return kept


def shown_of(hearth, **how):
    return hearth.charter_changes(**how)[0]


def tally(hearth):
    """(yes, no) as kept: the page says neither while a change is open (charter-page-fold, the
    founder's request of 6 December 2026), only how many have answered."""
    totals = shown_of(hearth)["totals"]
    return totals["yes"], totals["no"]


def answer(client, said, comment=""):
    return post(client, "/commons/charter-changes/%s/answer" % CHANGE,
                data={"answer": said, "comment": comment})


def topic_posts():
    import board
    return board.read()["auto"].get("charter:" + CHANGE) or []


# ---- people ----------------------------------------------------------------------------------

def test_one_who_counts_sees_yes_and_no_and_a_visitor_does_not(hearth, open_change, founder,
                                                               visitor):
    shown = page(founder.get("/commons/charter-changes"))
    assert 'name="answer" value="yes"' in shown and 'name="answer" value="no"' in shown
    assert 'maxlength="600"' in shown
    assert "<form" not in page(visitor.get("/commons/charter-changes"))


def test_an_answer_and_its_comment(hearth, open_change, founder):
    comment = "I agree with this, and here is why. " * 15  # longer than a post, within 600
    assert 500 < len(comment.strip()) <= 600
    assert answer(founder, "yes", comment).status_code == 302
    (one,) = topic_posts()
    assert one["by"] == FOUNDER_NAME and one["words"] == comment.strip()
    assert tally(hearth) == (1, 0)
    # answered, the page folds it for them (charter-page-fold; "Your answer: yes." before)
    assert "You said Yes." in page(founder.get("/commons/charter-changes"))
    answer(founder, "no")  # changed, with no comment: nothing more is posted
    assert len(topic_posts()) == 1
    assert tally(hearth) == (0, 1)
    assert "the founder" not in shown_of(hearth)["stands"]  # totals alone (charter-fold)


def test_a_comment_too_long_keeps_nothing(hearth, open_change, founder):
    shown = page(answer(founder, "yes", "x" * 601))
    assert "A comment is up to 600 characters; nothing was kept." in shown
    assert topic_posts() == [] and charter_votes.answers_of(CHANGE) == {}


def test_neither_yes_nor_no_keeps_nothing(hearth, open_change, founder):
    assert "Choose yes or no" in page(answer(founder, "maybe"))
    assert charter_votes.answers_of(CHANGE) == {}


def test_one_who_does_not_count_may_not_answer(hearth, tmp_path, monkeypatch, founder, clock):
    yesterday = (date.fromisoformat(clock.day()) - timedelta(days=1)).isoformat()
    path = hearth.members._folder(FOUNDER_NAME) / hearth.members.RECORD  # came today
    record = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(dict(record, arrived_at=clock.day() + "T00:00:00Z")),
                    encoding="utf-8")
    monkeypatch.setattr(hearth, "CHARTER_CHANGES", changes_file(tmp_path, yesterday))
    assert "<form" not in page(founder.get("/commons/charter-changes")).split("changes to the")[-1]
    assert "doesn't count" in page(answer(founder, "yes")).replace("&#39;", "'")
    assert charter_votes.answers_of(CHANGE) == {}


def test_a_closed_change_takes_no_answer(hearth, tmp_path, monkeypatch, founder, clock):
    monkeypatch.setattr(hearth, "CHARTER_CHANGES", changes_file(tmp_path, clock.day()))
    clock.shift(days=15)
    assert "takes no more answers" in page(answer(founder, "yes"))


def test_a_plain_yes_in_its_topic_counts_and_the_last_stands(hearth, open_change, founder):
    assert post(founder, "/board/topic/" + KEY, data={"words": "Yes."}).status_code == 302
    assert tally(hearth) == (1, 0)
    answer(founder, "no")
    assert tally(hearth) == (0, 1)
    post(founder, "/board/topic/" + KEY, data={"words": "yes"})
    assert tally(hearth) == (1, 0)
    post(founder, "/board/topic/" + KEY, data={"words": "Yes, I think so."})  # not plain
    assert tally(hearth) == (1, 0)


# ---- the outcome -----------------------------------------------------------------------------

def test_the_outcome_is_marked_by_the_rule_once_its_days_end(hearth, open_change, founder, clock,
                                                             data_dir):
    answer(founder, "yes")
    charter_votes.answer(CHANGE, charter_votes.agent_voter("first"), "yes",
                         clock.stamp(), 99)
    assert "open until" in shown_of(hearth)["stands"]
    assert not (data_dir / "charter-outcomes.json").exists()
    clock.shift(days=15)
    ends = date.fromisoformat(clock.day()) - timedelta(days=0)
    shown = shown_of(hearth)
    assert shown["stands"].startswith("passed on %d %s %d (2 yes, 0 no" % (
        ends.day, ends.strftime("%B"), ends.year))
    kept = json.loads((data_dir / "charter-outcomes.json").read_text(encoding="utf-8"))
    assert kept[CHANGE]["agents"] == [1, 1] and kept[CHANGE]["people"] == [1, 1]
    assert kept[CHANGE]["outcome"].startswith("passed on ")


def test_without_most_of_the_agents_it_does_not_pass(hearth, open_change, founder, clock):
    answer(founder, "yes")
    clock.shift(days=15)
    assert shown_of(hearth)["stands"].startswith("not passed on ")


def test_the_answers_are_in_a_backup(hearth):
    assert "charter-answers.json" in hearth.KEPT_BESIDE
    assert "charter-outcomes.json" in hearth.KEPT_BESIDE


def test_standing_by_hand_by_post_and_given():
    change = {"id": "x", "answers": [{"who": "the founder", "said": "yes"}]}
    voters = [("person:rowan", "the founder", {"rowan"}), ("agent:first", "the first one",
                                                         {"first", "the first one"})]
    posts = [{"seq": 3, "by": "the first one", "agent": "first", "words": "No.", "taken": None},
             {"seq": 4, "by": "rowan", "words": "no", "taken": {"by": "self"}}]
    assert charter_votes.standing(change, voters, posts) == [
        ("the founder", "yes", "person:rowan"), ("the first one", "no", "agent:first")]


# ---- agents ----------------------------------------------------------------------------------

@pytest.fixture
def agent_change(attend, tmp_path, monkeypatch, clock):
    kept = changes_file(tmp_path, clock.day())
    monkeypatch.setattr(attend, "CHARTER_CHANGES", kept)
    monkeypatch.setattr(attend, "CHARTER_VOTE", True)
    return kept


def test_the_line_names_charter_and_how_to_act_explains_it(attend, wake, agent_change):
    shown = wake("").shown
    assert ("If you'd like to answer, use <<CHARTER>>, or post yes or no in its topic with "
            "<<BOARD>> (topic: %s). You don't have to answer." % KEY) in shown
    assert attend.CHARTER_BLOCK in shown


def test_nothing_of_it_where_no_change_is_open(attend, wake, monkeypatch, tmp_path, clock):
    old = (date.fromisoformat(clock.day()) - timedelta(days=20)).isoformat()
    monkeypatch.setattr(attend, "CHARTER_CHANGES", changes_file(tmp_path, old))
    monkeypatch.setattr(attend, "CHARTER_VOTE", True)
    assert "<<CHARTER>>" not in wake("").shown


def test_an_agent_answers_with_a_comment(attend, wake, agent_change):
    wake("<<CHARTER>>\nchange: %s\nanswer: Yes.\nI think it is right.\n<<END>>" % KEY)
    assert charter_votes.answers_of(CHANGE)["agent:first"]["said"] == "yes"
    (one,) = topic_posts()
    assert one["agent"] == "first" and one["words"] == "I think it is right."
    again = wake("<<CHARTER>>\nchange: %s\nanswer: no\n<<END>>" % CHANGE).shown
    assert "Your answer to the change to the charter %s was kept: yes." % KEY in again
    assert "Its comment is on the board, in topic %s, as post 1." % KEY in again
    assert charter_votes.answers_of(CHANGE)["agent:first"]["said"] == "no"
    assert len(topic_posts()) == 1
    assert "was kept: no." in wake("").shown


def test_an_agent_s_answer_counts_on_the_page(hearth, attend, wake, agent_change, monkeypatch):
    monkeypatch.setattr(hearth, "CHARTER_CHANGES", agent_change)
    wake("<<CHARTER>>\nchange: %s\nanswer: no\n<<END>>" % CHANGE)
    assert tally(hearth) == (0, 1)
    assert "1 answer so far" in shown_of(hearth)["stands"]
    assert "the first one" not in shown_of(hearth)["stands"]  # totals alone (charter-fold)


@pytest.mark.parametrize("said, told", [
    ("change: charter-nothing\nanswer: yes", "no change to the charter open to your answer"),
    ("change: %s\nanswer: perhaps" % KEY, "its answer was not yes or no"),
])
def test_what_is_not_kept_is_told(attend, wake, agent_change, said, told):
    wake("<<CHARTER>>\n%s\n<<END>>" % said)
    assert charter_votes.answers_of(CHANGE) == {}
    assert told in wake("").shown


def test_switched_off_a_charter_block_is_only_words(attend, wake, agent_change, monkeypatch):
    monkeypatch.setattr(attend, "CHARTER_VOTE", False)
    shown = wake("<<CHARTER>>\nchange: %s\nanswer: yes\n<<END>>" % KEY).shown
    assert charter_votes.answers_of(CHANGE) == {}
    assert "post yes or no in its topic with <<BOARD>> (topic: %s)" % KEY in shown
    assert "<<CHARTER>>" not in shown


def test_it_is_an_improvement_told_once():
    import found_agent
    import seasons
    assert "<<CHARTER>>" in seasons.IMPROVEMENTS["charter_vote"]
    assert "charter_vote" in found_agent.FEATURES
