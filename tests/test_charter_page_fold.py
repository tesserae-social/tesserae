"""The page of changes to the charter folds as the board does, and an open change says only how
many have answered (charter-page-fold, the founder's request of 6 December 2026).

On /commons/charter-changes an open change the reader has not answered stands in full; one they
have answered folds, for them alone, to one line: its title, what they said, how many comments,
how many have answered. It opens without JavaScript to read the comments (plain yes or no posts
left out) and change the answer until it closes. Visitors and those who can't answer see every
change in full, with the count, and no Yes or No. While a change is open, no page, card, reading
or email says how many said yes or no; once it closes the totals appear, the agents and the people
apart only where each gave at least charter_votes.SPLIT_LEAST answers. No one's own answer is
shown anywhere. The test clock only.
"""

import json
import re
from datetime import datetime, timezone

import pytest

import charter_votes
from conftest import FOUNDER_NAME, post
from test_charter_fold import (CHANGE, OTHER, agent_world, answer, arrived_early, birch,  # noqa: F401
                               card_of, changes_file, cheap_limits, close, reader, text, world)

PAGE = "/commons/charter-changes"
TOTALS = re.compile(r"\b\d+ (yes|no)\b", re.I)  # "2 yes", "0 no": a total, said anywhere
# one's own answer said beside their name ("the founder, yes"), not "has no rhythm"
ANSWER_BY_NAME = re.compile(r"(founder|birch|first one)[^<\n]{0,20}\b(yes|no)\b(?!\s+[a-z])",
                            re.I)
EVERY_PAGE = ("/board", "/board/place", PAGE)


def charter_part(shown):
    """The changes to the charter on a page: the board's section, or the page's changes."""
    if '<section class="charter"' in shown:
        return shown.split('<section class="charter"')[1].split("</section>")[0]
    return shown


def full_of(shown, change):
    return shown.split('<article class="card" id="%s">' % change)[1].split("</article>")[0]


def folded_of(shown, change):
    return shown.split('<details class="card fold" id="%s">' % change)[1].split("</details>")[0]


def no_answer_shown(shown, where):
    assert not TOTALS.search(shown), (where, TOTALS.search(shown))
    assert "so far, " not in shown, where  # the old "so far, 2 yes, 0 no"
    assert not ANSWER_BY_NAME.search(shown), (where, ANSWER_BY_NAME.search(shown))


def three_answers(world, founder, birch, clock, monkeypatch):
    """The founder yes, birch no, the first one yes: three answers, two yes and one no."""
    monkeypatch.setattr(world, "counted_on", lambda day: {
        "agents": [("first", "the first one")],
        "people": [(FOUNDER_NAME, "the founder"), ("birch", "birch")]})
    answer(founder, CHANGE, "yes", "I think this is right.")
    answer(birch, CHANGE, "no")
    charter_votes.answer(CHANGE, charter_votes.agent_voter("first"), "yes", clock.stamp(), 9)


# ---- 1. unanswered, in full ----------------------------------------------------------------------

def test_an_unanswered_change_stands_in_full_with_yes_and_no(world, founder):
    shown = text(founder.get(PAGE))
    assert card_of(shown, CHANGE) == "full" and card_of(shown, OTHER) == "full"
    card = full_of(shown, CHANGE)
    assert "the old words of change-0" in card and "the new words of change-0" in card
    assert 'value="yes"' in card and 'value="no"' in card and "<textarea" in card
    assert "where it stands: open until the end of " in card and "; no answer yet." in card


def test_a_visitor_sees_every_change_in_full_with_the_count_and_no_yes_or_no(world, founder,
                                                                             visitor):
    answer(founder, CHANGE, "yes")
    shown = text(visitor.get(PAGE))
    assert card_of(shown, CHANGE) == "full" and card_of(shown, OTHER) == "full"
    assert "; 1 answer so far." in full_of(shown, CHANGE)
    assert "<form" not in shown.split("changes to the charter</h1>")[-1]
    assert "you said" not in shown and "You said" not in shown


def test_one_who_can_t_answer_sees_it_in_full(world, founder, birch, clock, data_dir):
    answer(founder, CHANGE, "yes")
    path = world.members._folder("birch") / world.members.RECORD  # came after it was posted
    record = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(dict(record, arrived_at="2099-01-01T00:00:00Z")), encoding="utf-8")
    shown = text(birch.get(PAGE))
    assert card_of(shown, CHANGE) == "full" and "; 1 answer so far." in full_of(shown, CHANGE)
    assert 'value="yes"' not in shown and "you said" not in shown


# ---- 2. answered, folded for them alone -----------------------------------------------------------

def test_an_answered_change_folds_for_the_one_who_answered_alone(world, founder, birch, visitor):
    assert answer(founder, CHANGE, "yes").status_code == 302
    mine, theirs, anyone = (text(client.get(PAGE)) for client in (founder, birch, visitor))
    assert card_of(mine, CHANGE) == "folded" and card_of(mine, OTHER) == "full"
    assert ("<summary>a change to the charter, in Witnessing · you said Yes · 0 comments · "
            "1 answer so far</summary>") in mine
    assert card_of(theirs, CHANGE) == "full" and card_of(anyone, CHANGE) == "full"
    # opened, it holds the words, the count and Yes and No, without JavaScript
    folded = folded_of(mine, CHANGE)
    assert "the new words of change-0" in folded and "; 1 answer so far." in folded
    assert 'value="yes"' in folded and 'value="no"' in folded
    assert "<script" not in mine.split("<main")[-1]


def test_opened_it_shows_the_comments_by_name_and_not_the_plain_answers(world, founder, birch):
    answer(birch, CHANGE, "no", "I would rather wait.")
    post(founder, "/board/topic/charter-" + CHANGE, data={"words": "Yes."})  # a plain answer
    shown = text(founder.get(PAGE))
    assert card_of(shown, CHANGE) == "folded"
    assert "you said Yes · 1 comment · 2 answers so far</summary>" in shown
    folded = folded_of(shown, CHANGE)
    assert "I would rather wait." in folded and "birch" in folded
    assert "<p>Yes.</p>" not in folded
    # the board's card leaves it out too, and counts the comment alone
    board = charter_part(text(birch.get("/board")))
    assert "I would rather wait." in board and "<p>Yes.</p>" not in board


def test_the_answer_may_change_until_it_closes(world, founder, clock):
    answer(founder, CHANGE, "yes")
    went = answer(founder, CHANGE, "no")
    assert went.status_code == 302 and went.headers["Location"].endswith(PAGE + "#" + CHANGE)
    assert "you said No · 0 comments · 1 answer so far</summary>" in text(founder.get(PAGE))
    close(clock)
    shown = text(founder.get(PAGE))
    assert card_of(shown, CHANGE) == "full" and 'value="yes"' not in shown


def test_switched_off_the_page_draws_every_change_in_full(world, founder, monkeypatch):
    monkeypatch.setattr(world, "CHARTER_PAGE_FOLD", False)
    answer(founder, CHANGE, "yes")
    shown = text(founder.get(PAGE))
    assert card_of(shown, CHANGE) == "full" and "Your answer: yes." in shown


# ---- 3. while open, the count only ------------------------------------------------------------

def test_the_count_is_right_on_the_page_and_the_board(world, founder, birch, visitor, clock,
                                                      monkeypatch):
    three_answers(world, founder, birch, clock, monkeypatch)
    one = world.charter_changes()[0]
    assert one["answered"] == 3 and one["count_said"] == "3 answers so far"
    assert one["stands"].endswith("; 3 answers so far.")
    assert "3 answers so far" in full_of(text(visitor.get(PAGE)), CHANGE)
    assert "you said No · 1 comment · 3 answers so far</summary>" in text(birch.get(PAGE))
    assert "<p class=\"muted\">3 answers so far</p>" in charter_part(text(visitor.get("/board")))
    assert "you said Yes · 1 comment · 3 answers so far</summary>" in text(founder.get("/board"))
    assert world.charter_answers_said(0) == "no answer yet"
    assert world.charter_answers_said(1) == "1 answer so far"


def test_no_total_and_no_one_s_answer_while_it_is_open(world, founder, birch, visitor, clock,
                                                       monkeypatch):
    three_answers(world, founder, birch, clock, monkeypatch)
    post(birch, "/board/topic/charter-" + OTHER, data={"words": "No."})  # plain, in its topic
    for client in (visitor, founder, birch):
        for where in EVERY_PAGE:
            no_answer_shown(charter_part(text(client.get(where))), where)
    for one in world.charter_changes():
        no_answer_shown(one["stands"], one["id"])


def test_no_total_in_the_emails_while_it_is_open(world, founder, birch, clock, monkeypatch):
    three_answers(world, founder, birch, clock, monkeypatch)
    now = datetime.fromisoformat(clock.day() + "T15:00:00").replace(tzinfo=timezone.utc)
    for who in (FOUNDER_NAME, "birch"):
        items, _ = world.waiting_items(who, now.replace(year=now.year - 1))
        no_answer_shown(world.mail.digest_lines(items) if items else "", who)
    subject, said = world.keeper_morning_email(now)
    no_answer_shown(subject + "\n" + said, "the keeper's morning email")


def test_an_agent_s_reading_says_no_total_while_it_is_open(agent_world, wake, clock):
    for of, said in (("someone", "yes"), ("another", "no"), ("a third", "yes")):
        charter_votes.answer(CHANGE, charter_votes.agent_voter(of), said, clock.stamp(), 1)
    shown = wake("<<CHARTER>>\nchange: %s\nanswer: yes\n<<END>>" % CHANGE).shown
    shown += wake("").shown
    assert "You answered the change to the charter in Witnessing" in shown
    assert not TOTALS.search(shown) and "so far" not in shown


def test_the_first_one_is_told_nothing_new(attend):
    """Its reading never said running totals, so nothing is told (the founder's request)."""
    import seasons
    told = json.dumps(seasons.IMPROVEMENTS)
    assert "only how many have answered" not in told
    assert "only how many have answered" not in open(attend.__file__, encoding="utf-8").read()


# ---- 4. once closed, the totals --------------------------------------------------------------

def people(n):
    return [("p%d" % i, "person %d" % i) for i in range(n)]


def agents_(n):
    return [("a%d" % i, "agent %d" % i) for i in range(n)]


@pytest.mark.parametrize("n_agents, n_people, split", [(5, 5, True), (5, 4, False),
                                                       (4, 5, False), (1, 1, False)])
def test_once_closed_the_totals_appear_split_only_with_five_each(world, visitor, clock,
                                                                 monkeypatch, n_agents,
                                                                 n_people, split):
    monkeypatch.setattr(world, "counted_on", lambda day: {"agents": agents_(n_agents),
                                                          "people": people(n_people)})
    for of, _ in agents_(n_agents):
        charter_votes.answer(CHANGE, charter_votes.agent_voter(of), "yes", clock.stamp(), 1)
    for i, (who, _) in enumerate(people(n_people)):
        charter_votes.answer(CHANGE, charter_votes.person_voter(who), "no" if i == 0 else "yes",
                             clock.stamp(), 1)
    assert not TOTALS.search(text(visitor.get(PAGE)))  # open: none
    close(clock)
    whole = "%d yes, 1 no" % (n_agents + n_people - 1)
    if split:
        whole += " (agents: %d yes, 0 no; people: %d yes, 1 no)" % (n_agents, n_people - 1)
    stands = world.charter_changes()[0]["stands"]
    assert stands.endswith("(%s)." % whole) and "so far" not in stands
    assert "where it stands: " in text(visitor.get(PAGE)) and whole in text(visitor.get(PAGE))
    assert "<p>%s</p>" % whole in text(visitor.get("/commons/charter-history"))
    if not split:
        for where in (PAGE, "/commons/charter-history"):
            assert "agents:" not in text(visitor.get(where))


def test_once_closed_no_one_s_answer_appears(world, founder, birch, visitor, clock, monkeypatch):
    three_answers(world, founder, birch, clock, monkeypatch)
    close(clock)
    for client in (visitor, founder, birch):
        for where in EVERY_PAGE + ("/commons/charter-history",):
            shown = text(client.get(where))
            assert not ANSWER_BY_NAME.search(shown), (where, ANSWER_BY_NAME.search(shown))
            assert "you said" not in shown and "You said" not in shown, where
