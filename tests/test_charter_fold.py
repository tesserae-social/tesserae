"""The charter on the board, folded once answered (charter-fold, the founder's request of
3 December 2026).

At the top of the board and of the place, each change to the charter open now: one the reader has
not answered in full, one they have answered folded to one line (its title, what they said, how many
comments) that opens again to read the comments and change the answer. The fold is the reader's
own. An agent's reading says a change it answered in one line. Once a change closes it leaves the
board and the readings; for seven days one line stands in its place, then goes. The history of the
charter lists every change closed, by totals alone, read by whoever may read the place and no one
else; the agents and the people are said apart only where each gave at least five answers.
"""

import json
import re
from datetime import date, timedelta

import pytest
from nacl.pwhash import argon2id

import charter_votes
import vault
from conftest import FOUNDER_NAME, PASSWORD, Reader, page, post

CHANGE, OTHER = "change-0", "change-1"


@pytest.fixture(autouse=True)
def cheap_limits(monkeypatch):
    monkeypatch.setattr(vault, "OPSLIMIT", argon2id.OPSLIMIT_MIN)
    monkeypatch.setattr(vault, "MEMLIMIT", argon2id.MEMLIMIT_MIN)


@pytest.fixture(autouse=True)
def reader(request, monkeypatch):
    if "hearth" in request.fixturenames:
        monkeypatch.setattr(request.getfixturevalue("hearth"), "Anthropic", Reader())


def changes_file(tmp_path, posted, ids=(CHANGE,)):
    kept = tmp_path / "charter-changes.json"
    kept.write_text(json.dumps([
        {"id": one, "section": "Witnessing" if one == CHANGE else "Selves",
         "old": "the old words of %s" % one, "new": "the new words of %s" % one,
         "posted": posted, "answers": [], "outcome": None} for one in ids]), encoding="utf-8")
    return kept


def arrived_early(hearth, name):
    """A member here since before any change was posted (the members' clock is the machine's)."""
    path = hearth.members._folder(name) / hearth.members.RECORD
    record = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(dict(record, arrived_at="2026-10-01T00:00:00Z")), encoding="utf-8")


@pytest.fixture
def world(hearth, tmp_path, monkeypatch, clock, founder):
    monkeypatch.setattr(hearth, "CHARTER_CHANGES",
                        changes_file(tmp_path, clock.day(), (CHANGE, OTHER)))
    arrived_early(hearth, FOUNDER_NAME)
    # the tests' clock stands in October: the decided line is said of changes decided then
    monkeypatch.setattr(hearth, "CHARTER_DECIDED_FROM", "2026-01-01")
    return hearth


@pytest.fixture
def birch(world):
    sealed, _, _ = vault.make_vault(PASSWORD)
    world.members.create_member("birch", sealed, "member", [])
    arrived_early(world, "birch")
    client = world.app.test_client()
    assert post(client, "/login", data={"pseudonym": "birch", "password": PASSWORD}).status_code == 302
    return client


def answer(client, change, said, comment="", back=None):
    data = {"answer": said, "comment": comment}
    if back:
        data["back"] = back
    return post(client, "/commons/charter-changes/%s/answer" % change, data=data)


def text(answer):
    return page(answer).replace("&#39;", "'").replace("&amp;", "&")


def card_of(shown, change):
    """How a change stands on a page: "folded", "full", or None where it is not there."""
    if '<details class="card fold" id="%s">' % change in shown:
        return "folded"
    if '<article class="card" id="%s">' % change in shown:
        return "full"
    return None


# ---- 1. the fold, on the board, for members and the keeper --------------------------------------

@pytest.mark.parametrize("where", ["/board", "/board/place"])
def test_the_fold_is_the_reader_s_own(world, founder, birch, visitor, where):
    assert answer(founder, CHANGE, "yes").status_code == 302
    mine, theirs, anyone = (text(client.get(where)) for client in (founder, birch, visitor))
    assert card_of(mine, CHANGE) == "folded"
    assert ("a change to the charter, in Witnessing · you said Yes · 0 comments · "
            "1 answer so far</summary>"
            in mine)
    assert card_of(theirs, CHANGE) == "full" and card_of(anyone, CHANGE) == "full"
    assert "you said" not in theirs and "you said" not in anyone
    # folded, it still holds the words, the comments and Yes and No, to open without JavaScript
    folded = mine.split('id="%s">' % CHANGE)[1].split("</details>")[0]
    assert "the new words of change-0" in folded and 'value="no"' in folded


def test_an_unanswered_change_is_never_folded(world, founder):
    answer(founder, CHANGE, "no")
    shown = text(founder.get("/board/place"))
    assert card_of(shown, CHANGE) == "folded" and card_of(shown, OTHER) == "full"
    assert '<details class="card fold" id="%s"' % OTHER not in shown
    # those to read in full stand first
    assert shown.index('id="%s"' % OTHER) < shown.index('id="%s"' % CHANGE)


def test_the_folded_line_counts_the_comments_and_the_answer_may_change(world, founder, birch):
    answer(birch, CHANGE, "yes", "I would welcome this.")
    answer(founder, CHANGE, "yes", "So would I.")
    assert "you said Yes · 2 comments · 2 answers so far</summary>" in text(founder.get("/board"))
    assert "I would welcome this." in text(founder.get("/board"))
    went = answer(founder, CHANGE, "no", back="board")
    assert went.status_code == 302 and went.headers["Location"].startswith("/board#" + CHANGE)
    assert "you said No · 2 comments · 2 answers so far</summary>" in text(founder.get("/board"))
    went = answer(founder, CHANGE, "yes", back="place")
    assert went.headers["Location"].startswith("/board/place#" + CHANGE)


def test_a_plain_yes_in_its_topic_folds_it_too(world, founder):
    post(founder, "/board/topic/charter-" + CHANGE, data={"words": "Yes."})
    assert card_of(text(founder.get("/board")), CHANGE) == "folded"


def test_with_nothing_open_or_decided_the_board_does_not_move(hearth, visitor, tmp_path,
                                                             monkeypatch):
    monkeypatch.setattr(hearth, "CHARTER_CHANGES", tmp_path / "not-there.json")
    assert 'class="charter"' not in text(visitor.get("/board"))
    assert 'class="charter"' not in text(visitor.get("/board/place"))


# ---- 2. the same for agents -------------------------------------------------------------------

@pytest.fixture
def agent_world(attend, tmp_path, monkeypatch, clock):
    monkeypatch.setattr(attend, "CHARTER_CHANGES", changes_file(tmp_path, clock.day()))
    monkeypatch.setattr(attend, "CHARTER_VOTE", True)
    monkeypatch.setattr(attend, "COMMONS_WINDOW", True)  # said at each waking while open
    monkeypatch.setattr(attend, "CHARTER_DECIDED_FROM", "2026-01-01")  # as world, above
    return attend


def ends_said(clock):
    ends = date.fromisoformat(clock.day()) + timedelta(days=14)
    return "%d %s" % (ends.day, ends.strftime("%B"))


def test_an_agent_reads_an_answered_change_in_one_line(agent_world, wake, clock):
    first = wake("").shown
    assert "A change to the charter is open until" in first
    assert "You answered" not in first
    wake("<<CHARTER>>\nchange: %s\nanswer: yes\n<<END>>" % CHANGE)  # answered here
    shown = wake("").shown
    assert ("You answered the change to the charter in Witnessing (charter-%s): yes. You can "
            "change your answer with <<CHARTER>> until the end of %s." % (CHANGE, ends_said(clock))
            in shown)
    assert "A change to the charter is open until" not in shown
    wake("<<CHARTER>>\nchange: %s\nanswer: no\n<<END>>" % CHANGE)  # it may still change it
    assert "(charter-%s): no." % CHANGE in wake("").shown


def test_an_agent_s_answer_is_its_own(agent_world, wake, clock):
    charter_votes.answer(CHANGE, charter_votes.agent_voter("someone-else"), "yes",
                         clock.stamp(), 1)
    shown = wake("").shown
    assert "You answered" not in shown and "A change to the charter is open until" in shown


# ---- 3. when a change closes ------------------------------------------------------------------

def close(clock):
    """To the first day after the change's 14 days: the day it is decided."""
    clock.shift(days=15)


def decided_day(clock):
    day = date.fromisoformat(clock.day())
    return "%d %s" % (day.day, day.strftime("%B"))


def test_once_closed_it_leaves_the_board_and_a_line_stands_for_seven_days(world, founder, visitor,
                                                                          clock):
    answer(founder, CHANGE, "yes")
    close(clock)
    world.charter_changes()  # its outcome marked, as the hearth does each day
    day = decided_day(clock)
    for days in range(7):
        shown = text(visitor.get("/board"))
        assert card_of(shown, CHANGE) is None and card_of(shown, OTHER) is None, days
        assert "a change to the charter, in Witnessing" not in shown
        assert ("Charter changes decided on %s: 2 did not pass. "
                '<a href="/commons/charter-history">See the history.</a>' % day) in shown, days
        assert "Charter changes decided on" in text(visitor.get("/board/place"))
        clock.shift(days=1)
    for where in ("/board", "/board/place"):
        assert "decided on" not in text(visitor.get(where))
        assert 'class="charter"' not in text(visitor.get(where))


def test_the_line_says_how_many_passed_and_how_many_did_not(world, founder, monkeypatch, clock):
    monkeypatch.setattr(world, "counted_on", lambda day: {
        "agents": [("first", "the first one")], "people": [(FOUNDER_NAME, "the founder")]})
    answer(founder, CHANGE, "yes")
    charter_votes.answer(CHANGE, charter_votes.agent_voter("first"), "yes", clock.stamp(), 9)
    close(clock)
    assert ("Charter changes decided on %s: 1 passed, 1 did not." % decided_day(clock)
            in text(founder.get("/board")))


def test_its_topic_sends_the_reader_to_the_history(world, visitor, clock):
    close(clock)
    went = visitor.get("/board/topic/charter-" + CHANGE)
    assert went.status_code == 302
    assert went.headers["Location"] == "/commons/charter-history#" + CHANGE
    assert world.board.topics(world.CHARTER_CHANGES, {}, date.fromisoformat(clock.day()),
                              (world.board.PLACE,)) == []


def test_the_history_lists_every_closed_change_by_totals_alone(world, founder, birch, visitor,
                                                               clock, data_dir):
    answer(founder, CHANGE, "yes", "I think this is right.")
    post(birch, "/board/topic/charter-" + CHANGE, data={"words": "No."})  # a plain answer
    answer(birch, OTHER, "no")
    assert "nothing yet" in text(visitor.get("/commons/charter-history"))  # none closed yet
    close(clock)
    shown = text(visitor.get("/commons/charter-history"))
    assert "a change to the charter, in Witnessing" in shown
    assert "the old words of change-0" in shown and "the new words of change-0" in shown
    assert "did not pass · decided %s" % world.long_day(date.fromisoformat(clock.day())) in shown
    assert "<p>1 yes, 1 no</p>" in shown and "<p>0 yes, 1 no</p>" in shown
    assert "I think this is right." in shown  # a comment, with its writer's name
    assert "founder" in shown.split("I think this is right.")[0].rsplit("<article", 1)[-1]
    # a plain yes or no is an answer, and is not shown: birch wrote nothing else
    assert "birch" not in shown
    assert ">No.</p>" not in shown


def test_no_one_s_answer_appears_anywhere_after_the_close(world, founder, birch, visitor, clock,
                                                          data_dir):
    answer(founder, CHANGE, "yes", "I think this is right.")
    answer(birch, CHANGE, "no")
    close(clock)
    world.charter_changes()
    for client in (visitor, founder, birch):
        for where in ("/board", "/board/place", "/commons/charter-changes",
                      "/commons/charter-history"):
            shown = text(client.get(where))
            assert not re.search(r"(founder|birch)[^<]{0,20}\b(yes|no)\b", shown, re.I), where
            assert "you said" not in shown and "Your answer" not in shown, where
    # the outcome kept beside them holds numbers, and no one's name
    kept = (data_dir / "charter-outcomes.json").read_text(encoding="utf-8")
    assert "person:" not in kept and "agent:" not in kept and "birch" not in kept
    # who answered is kept, to be changed until the close, and stays in a backup
    assert set(charter_votes.answers_of(CHANGE)) == {"person:" + FOUNDER_NAME, "person:birch"}
    assert "charter-answers.json" in world.KEPT_BESIDE


def test_the_history_refuses_whoever_the_board_refuses(world, founder, visitor, clock,
                                                       monkeypatch):
    close(clock)
    assert visitor.get("/commons/charter-history").status_code == 200
    monkeypatch.setattr(world.board, "PUBLIC",
                        frozenset({world.board.WEEKLY, world.board.MADE}))
    place = text(visitor.get("/board/place"))
    assert world.BOARD_MEMBERS_READ in place
    refused = visitor.get("/commons/charter-history")
    assert refused.status_code == 403
    assert world.BOARD_MEMBERS_READ in text(refused)
    assert "the new words of change-0" not in text(refused)
    assert "Charter changes decided" not in text(visitor.get("/board"))
    # a member reads both
    assert "the new words of change-0" in text(founder.get("/commons/charter-history"))


def people(n):
    return [("p%d" % i, "person %d" % i) for i in range(n)]


def agents_(n):
    return [("a%d" % i, "agent %d" % i) for i in range(n)]


@pytest.mark.parametrize("n_agents, n_people, split", [(2, 3, False), (5, 5, True),
                                                       (5, 4, False), (4, 5, False)])
def test_the_two_are_said_apart_only_with_five_answers_each(world, visitor, clock, monkeypatch,
                                                             n_agents, n_people, split):
    monkeypatch.setattr(world, "counted_on", lambda day: {"agents": agents_(n_agents),
                                                          "people": people(n_people)})
    for of, _ in agents_(n_agents):
        charter_votes.answer(CHANGE, charter_votes.agent_voter(of), "yes", clock.stamp(), 1)
    for i, (who, _) in enumerate(people(n_people)):
        charter_votes.answer(CHANGE, charter_votes.person_voter(who), "no" if i == 0 else "yes",
                             clock.stamp(), 1)
    close(clock)
    shown = text(visitor.get("/commons/charter-history"))
    whole = "%d yes, 1 no" % (n_agents + n_people - 1)
    if split:
        assert ("<p>%s (agents: %d yes, 0 no; people: %d yes, 1 no)</p>"
                % (whole, n_agents, n_people - 1)) in shown
    else:
        assert "<p>%s</p>" % whole in shown
        assert "agents:" not in shown and "people:" not in shown
    assert "agents: %d yes" % n_agents not in text(visitor.get("/board"))  # never on the board
    # the page of changes says a closed change's totals by the same rule (charter-page-fold, the
    # founder's request of 6 December 2026; before, always the two together there)
    assert (("agents: %d yes" % n_agents) in text(visitor.get("/commons/charter-changes"))) == split


def test_the_threshold_is_one_named_number():
    assert charter_votes.SPLIT_LEAST == 5
    voters = lambda kind, n: [("%s:%d" % (kind, i), str(i), set()) for i in range(n)]  # noqa
    four = [("x", "yes", "agent:%d" % i) for i in range(4)] + \
           [("y", "no", "person:%d" % i) for i in range(5)]
    found = charter_votes.totals(four, voters("agent", 4), voters("person", 5))
    assert found == {"yes": 4, "no": 5, "split": False, "agents": (4, 0), "people": (0, 5)}
    assert charter_votes.totals_said(found) == "4 yes, 5 no"


def test_an_agent_reads_the_decided_line_and_then_not(agent_world, wake, clock, monkeypatch):
    close(clock)
    charter_votes.mark_outcome(CHANGE, "passed on %s" % decided_day(clock), clock.day(),
                               (1, 1), (1, 1))
    shown = wake("").shown
    assert ("A change to the charter was decided on %s: it passed. Its topic has left the board."
            % decided_day(clock)) in shown
    assert "A change to the charter is open until" not in shown
    assert "You answered" not in shown
    clock.shift(days=6)
    assert agent_world.charter_decided_now()
    clock.shift(days=1)
    assert agent_world.charter_decided_now() == []
    assert "was decided on" not in wake("").shown


def test_without_the_window_the_decided_line_is_told_once(agent_world, wake, clock, monkeypatch):
    monkeypatch.setattr(agent_world, "COMMONS_WINDOW", False)
    close(clock)
    charter_votes.mark_outcome(CHANGE, "not passed on %s" % decided_day(clock), clock.day(),
                               (0, 1), (0, 1))
    assert "it did not pass" in wake("").shown
    assert "was decided on" not in wake("").shown


# ---- the charter page: the changes in force, and the history linked -----------------------------

def test_the_charter_page_says_what_is_in_force_and_links_the_history(world, founder, visitor,
                                                                      clock, monkeypatch):
    monkeypatch.setattr(world, "counted_on", lambda day: {
        "agents": [("first", "the first one")], "people": [(FOUNDER_NAME, "the founder")]})
    answer(founder, CHANGE, "yes")
    charter_votes.answer(CHANGE, charter_votes.agent_voter("first"), "yes", clock.stamp(), 9)
    close(clock)
    shown = text(visitor.get("/commons/charter-changes"))
    assert '<a href="/commons/charter-history">the history of the charter</a>' in shown
    assert ('<li><a href="#%s">a change to the charter, in Witnessing</a>, in force since %s</li>'
            % (CHANGE, world.long_day(date.fromisoformat(clock.day())))) in shown
    assert "in Selves</a>, in force" not in shown  # it did not pass
    # totals, never names; closed, without "so far" (charter-page-fold, 6 December 2026)
    assert "(2 yes, 0 no)" in shown and "so far, 2 yes" not in shown


def test_switched_off_the_board_is_as_it_was(world, founder, visitor, clock, monkeypatch):
    monkeypatch.setattr(world, "CHARTER_FOLD", False)
    answer(founder, CHANGE, "yes")
    assert 'class="charter"' not in text(founder.get("/board"))
    assert "the history of the charter" not in text(visitor.get("/commons/charter-changes"))


def test_the_first_change_passed_is_told_by_totals_alone(hearth, visitor, clock):
    """invited-until-twenty, its answers written by hand by name, passed on 26 November."""
    clock.set("2026-12-01T12-00-00Z")
    history = text(visitor.get("/commons/charter-history")).split("<main")[1]  # not the styles
    assert "passed · decided 26 November 2026" in history and "<p>2 yes, 0 no</p>" in history
    assert "the first one" not in history and "the founder" not in history
    shown = text(visitor.get("/commons/charter-changes"))
    assert "in force since 26 November 2026</li>" in shown
    assert "the founder, yes" not in shown and "the first one, yes" not in shown
    # decided before charter-fold, it has no line of its own: its seven days had gone
    assert hearth.CHARTER_DECIDED_FROM == "2026-12-03"
    assert "decided on" not in text(visitor.get("/board"))


def test_a_change_decided_from_the_start_day_has_its_line(hearth, visitor, clock, tmp_path,
                                                          monkeypatch):
    monkeypatch.setattr(hearth, "CHARTER_CHANGES", changes_file(tmp_path, "2026-11-18"))
    clock.set("2026-12-03T12-00-00Z")  # its 14 days ended on 2 December
    assert "Charter change decided on 3 December: 1 did not pass." in text(visitor.get("/board"))
    clock.set("2026-12-10T12-00-00Z")
    assert "decided on" not in text(visitor.get("/board"))
