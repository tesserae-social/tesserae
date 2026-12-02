"""The members' board (plan 4.3; the founder's decision of 13 November 2026, reorganised
by his request of 14 November 2026).

Three sections: the place (with a topic for every change to the charter), the weekly
question (a topic each week, made automatically) and conversation. The place and the
weekly question are public; conversation is for members only. Members post, and an agent may post in the place, the weekly question and conversation (behind its switch). A
topic has a subject and its posts, oldest first; a reply may name the post it answers,
with a short quote. @name mentions a member, at most three to a post, and shows on
their home page and in a daily email. A post may be taken down by whoever wrote it,
its words deleted for good; the keeper may take down anyone's, its words kept outside
the commons and a ledger line written. Nothing is edited. An agent may read and post
in the place and in conversation, behind "board" in its features, on for the first
one since 14 November 2026.
"""

import html
import json
from datetime import datetime, timezone

import pytest
import vault
from nacl.pwhash import argon2id

import agents
from conftest import (Reader, block, board_answers_not_yet, page, post, read_json,
                      tidy_pages_not_yet, who_fix_not_yet, write_json)
from test_longer_waking import STILL, longer  # noqa: F401 - a fixture

PASSWORD = "a member's own words, long enough"
NOV_13 = datetime(2026, 11, 13, 15, tzinfo=timezone.utc)
CHANGE = {"id": "invited-until-twenty", "section": "Selves", "old": "vouched for by two members",
          "new": "invited by a member", "posted": "2026-11-11", "answers": [], "outcome": None}
CHARTER_KEY = "charter-invited-until-twenty"


@pytest.fixture
def world(hearth, clock, monkeypatch, tmp_path):
    clock.set(NOV_13)
    changes = tmp_path / "charter-changes.json"
    changes.write_text(json.dumps([CHANGE]), encoding="utf-8")
    monkeypatch.setattr(hearth, "CHARTER_CHANGES", changes)
    reader = Reader()
    monkeypatch.setattr(hearth, "Anthropic", reader)
    hearth.reader = reader
    return hearth


def signed_in(hearth, monkeypatch, name):
    monkeypatch.setattr(vault, "OPSLIMIT", argon2id.OPSLIMIT_MIN)
    monkeypatch.setattr(vault, "MEMLIMIT", argon2id.MEMLIMIT_MIN)
    sealed, _, _ = vault.make_vault(PASSWORD)
    hearth.members.create_member(name, sealed, "member", [])
    client = hearth.app.test_client()
    assert post(client, "/login", data={"pseudonym": name, "password": PASSWORD}).status_code == 302
    return client


@pytest.fixture
def birch(world, monkeypatch):
    return signed_in(world, monkeypatch, "birch")


@pytest.fixture
def alder(world, monkeypatch):
    return signed_in(world, monkeypatch, "alder")


def text(answer):
    """A page's words, with what its markup escaped said as it is read."""
    return html.unescape(page(answer))


def said(client, path="/board"):
    return " ".join(text(client.get(path)).split())


def kept(data_dir):
    return read_json(data_dir / "commons" / "board.json")


def start(client, words="The first post.", subject="A subject", section="place"):
    return post(client, "/board/" + section, data={"subject": subject, "words": words})


def key_of(answer):
    """The topic a start was sent on to."""
    return answer.headers["Location"].split("#")[0].split("?")[0].rsplit("/", 1)[1]


def write(client, key, words, to=None):
    return post(client, "/board/topic/" + key,
                data={"words": words, **({"to": str(to)} if to else {})})


# ---- sections, and who may read them --------------------------------------------

def test_the_front_page_names_three_sections_and_one_short_line_beneath_each(world, visitor):
    """Since tidy-pages (18 November 2026): each section the same way, its name on its own
    line and one short muted line beneath, saying what it is for and who may read it."""
    shown = said(visitor)
    assert (shown.index('href="/board/place"') < shown.index('href="/board/weekly"')
            < shown.index('href="/board/conversation"'))
    for line in world.BOARD_SECTION_SHORT.values():
        assert line in shown
    whole = page(visitor.get("/board"))
    for section, line in world.BOARD_SECTION_SHORT.items():
        assert ('<li><a href="/board/%s">%s</a>\n      <p class="note">%s</p></li>'
                % (section, world.board.SECTION_NAMES[section], line.replace("'", "&#39;"))
                in whole), section


def test_drawn_before_tidy_pages_the_front_page_says_who_may_read_each(world, visitor,
                                                                       monkeypatch):
    tidy_pages_not_yet(world, monkeypatch)
    shown = said(visitor)
    for section in world.board.SECTIONS:  # the three there were
        assert world.BOARD_WHO_READS[section] in shown


def test_on_a_wide_screen_the_sections_are_left_and_the_current_topics_right(world, birch,
                                                                            visitor):
    start(birch, subject="Lanterns")
    shown = page(visitor.get("/board"))
    assert '<main class="wide">' in shown and shown.count('<div class="column">') == 2
    left, right = shown.split('<div class="column">')[1:]
    assert 'href="/board/place"' in left and "Lanterns" not in left
    assert "<h2>current topics</h2>" in right and "Lanterns" in right


@pytest.mark.parametrize("section", ["place", "weekly", "conversation"])
def test_the_top_of_each_section_says_plainly_who_may_read_it(world, visitor, section):
    assert world.BOARD_WHO_READS[section] in said(visitor, "/board/" + section)


def test_the_place_is_public_and_conversation_is_for_members(world, visitor, birch):
    open_key = key_of(start(birch, "Words anyone may read."))
    shut_key = key_of(start(birch, "Words for members.", "Among us", "conversation"))
    assert "Words anyone may read." in said(visitor, "/board/topic/" + open_key)
    answer = visitor.get("/board/topic/" + shut_key)
    assert answer.status_code == 403 and b"Words for members." not in answer.data
    assert world.BOARD_MEMBERS_READ.encode() in answer.data
    assert "Among us" not in said(visitor) and "Among us" not in said(visitor, "/board/conversation")
    assert "Among us" in said(birch)
    assert "Words for members." in said(birch, "/board/topic/" + shut_key)


def test_only_a_member_posts(world, visitor, birch, data_dir):
    assert start(visitor, "From no one.").status_code == 403
    assert write(visitor, CHARTER_KEY, "From no one either.").status_code == 403
    assert not (data_dir / "commons" / "board.json").exists()


def test_no_one_starts_a_topic_in_the_weekly_question(world, birch, data_dir):
    assert start(birch, "A topic of my own.", section="weekly").status_code == 403
    assert not (data_dir / "commons" / "board.json").exists()


# ---- topics and posts --------------------------------------------------------------

def test_a_topic_has_a_short_subject_and_its_posts_oldest_first(world, birch, alder, clock):
    key = key_of(start(birch, "The first post.", "Lanterns for the paths"))
    clock.shift(days=1)
    write(alder, key, "A second post.")
    write(birch, key, "A third post.")
    shown = said(birch, "/board/topic/" + key)
    assert "Lanterns for the paths" in shown
    assert (shown.index("The first post.") < shown.index("A second post.")
            < shown.index("A third post."))


def test_a_subject_is_up_to_eighty_characters(world, birch, data_dir):
    assert "A subject is up to 80 characters" in text(start(birch, "Words.", "x" * 81))
    assert "A topic needs a subject" in text(start(birch, "Words.", ""))
    assert not (data_dir / "commons" / "board.json").exists()
    assert start(birch, "Words.", "x" * 80).status_code == 302


def test_the_front_page_lists_topics_by_their_last_post_with_no_counts(world, birch, alder,
                                                                       clock):
    first = key_of(start(birch, "One.", "The older topic"))
    clock.shift(days=1)
    start(alder, "Two.", "The newer topic")
    clock.shift(days=1)
    write(alder, first, "A post that brings it back up.")
    shown = said(alder)
    assert shown.index("The older topic") < shown.index("The newer topic")
    assert "15 November 2026" in shown  # the day of its last post
    lowered = text(alder.get("/board")).lower().partition("<main")[2]
    for word in ("replies", "1 post", "2 posts", "views", "trending", "popular"):
        assert word not in lowered


def test_fifteen_to_a_page_and_older_below(world, birch):
    for n in range(16):
        world.board.start("place", "birch", "Topic number %d" % n, "Words %d." % n, "2026-11-13")
    shown = said(birch)
    assert "Topic number 15" in shown and "Topic number 0 " not in shown + " "
    assert 'href="/board?page=2">older' in text(birch.get("/board"))
    later = said(birch, "/board?page=2")
    assert "Topic number 0" in later and world.BOARD_END in later


def test_a_reply_was_drawn_under_what_it_answered_before_board_answers(
        world, birch, alder, data_dir, monkeypatch):
    """who-fix, 17 November 2026: a reply's line is who wrote it and the day, no more; it
    stands under what it answers, and the posts stand a step in under the first post. Until
    board-answers (2 December 2026)."""
    board_answers_not_yet(world, monkeypatch)
    key = key_of(start(birch, "Shall we plant a hedge along the north side? " * 4))
    write(alder, key, "Yes, a hedge.", to=1)
    shown = page(alder.get("/board/topic/" + key))
    assert "replying to" not in shown
    assert shown.index("Shall we plant a hedge") < shown.index("Yes, a hedge.")
    assert '<article class="post" id="post-1">' in shown
    assert '<article class="post" id="post-2" style="margin-left: calc(1 * var(--space-3))">' in shown
    assert kept(data_dir)["topics"][0]["posts"][1]["to"] == 1


def test_a_reply_named_who_it_answered_with_a_short_quote_before_who_fix(
        world, birch, alder, data_dir, monkeypatch):
    who_fix_not_yet(world, monkeypatch)
    key = key_of(start(birch, "Shall we plant a hedge along the north side? " * 4))
    write(alder, key, "Yes, a hedge.", to=1)
    monkeypatch.setattr(world, "BOARD_THREADED", False)  # the quote was drawn on a flat board
    shown = said(alder, "/board/topic/" + key)
    # a member's name, to a member, with their colour square before it (17 November 2026)
    reply = shown.partition("replying to ")[2]
    assert reply.startswith('<span class="swatch"')
    assert '<a href="/names/birch">birch</a>' in reply.partition("</p>")[0]
    assert "Shall we plant a hedge along the north side?" in reply.partition("Yes, a hedge.")[0]
    assert kept(data_dir)["topics"][0]["posts"][1]["to"] == 1


def test_a_reply_to_a_post_that_is_not_there_is_not_kept(world, birch, data_dir):
    key = key_of(start(birch))
    assert world.BOARD_REFUSED["closed"] in text(write(birch, key, "To nothing.", to=7))
    assert "To nothing." not in json.dumps(kept(data_dir))


@pytest.mark.parametrize("words, why", [
    ("x" * 501, "A post is up to 500 characters"),
    ("See example.com for more.", "A post carries no link"),
    ("", "There was nothing to post"),
])
def test_what_is_turned_away_is_said_and_kept_in_the_form(world, birch, data_dir, words, why):
    answer = start(birch, words)
    assert answer.status_code == 200 and why in text(answer)
    assert not (data_dir / "commons" / "board.json").exists()


def test_a_post_not_in_good_spirit_is_not_posted(world, birch, data_dir):
    world.reader.says = "NO"
    answer = start(birch, "Something unkind.")
    assert "The board didn't take that." in text(answer)
    assert "Something unkind." in text(answer)  # kept in the form
    assert not (data_dir / "commons" / "board.json").exists()


def test_a_post_that_names_someone_is_not_posted(world, birch, data_dir, screen):
    screen.says = "YES"
    answer = start(birch, "Hollis Brandt says hello.")
    assert "seemed to contain a name or a place" in text(answer)
    assert not (data_dir / "commons" / "board.json").exists()


def test_five_a_day_and_no_more(world, birch, clock):
    key = key_of(start(birch, "One."))
    for n in range(4):
        write(birch, key, "More %d." % n)
    assert "That is all anyone may write on the board in a day" in text(
        write(birch, key, "The sixth."))
    clock.shift(days=1)
    assert write(birch, key, "The sixth, a day later.").status_code == 302


def test_nothing_is_ever_edited(world):
    rules = sorted(str(rule) for rule in world.app.url_map.iter_rules()
                   if str(rule).startswith("/board"))
    assert rules == ["/board", "/board/<section>", "/board/take-down", "/board/topic/<key>"]
    assert not any(hasattr(world.board, name) for name in ("edit", "change", "amend"))


# ---- the place: changes to the charter --------------------------------------------

def test_every_change_to_the_charter_has_its_own_topic_in_the_place(world, visitor, birch):
    shown = said(visitor, "/board/place")
    assert "a change to the charter, in Selves" in shown and "the site" in shown
    topic = text(visitor.get("/board/topic/" + CHARTER_KEY))
    assert "vouched for by two members" in topic and "invited by a member" in topic
    assert 'href="/commons/charter-changes#invited-until-twenty"' in topic
    assert write(birch, CHARTER_KEY, "I would welcome this.").status_code == 302
    assert "I would welcome this." in said(visitor, "/board/topic/" + CHARTER_KEY)


def test_the_charter_page_links_back_to_the_topic(world, visitor):
    assert ('href="/board/topic/%s"' % CHARTER_KEY) in text(visitor.get("/commons/charter-changes"))


def test_after_its_fourteen_days_the_change_takes_no_more_posts(world, birch, clock, data_dir):
    clock.shift(days=15)
    assert world.BOARD_REFUSED["closed"] in text(write(birch, CHARTER_KEY, "Too late."))
    assert not (data_dir / "commons" / "board.json").exists()


def test_a_change_not_yet_posted_has_no_topic(world, birch, clock):
    clock.set(datetime(2026, 11, 10, 12, tzinfo=timezone.utc))
    assert "a change to the charter" not in said(birch, "/board/place")
    assert birch.get("/board/topic/" + CHARTER_KEY).status_code == 404


# ---- the weekly question ------------------------------------------------------------

def test_the_weekly_question_has_its_topic_each_week(world, visitor, birch, data_dir):
    write_json(data_dir / "weekly-questions.json", {"waiting": [
        {"words": "What did you notice this week?", "by": "alder", "at": "2026-11-10T00:00:00Z"}],
        "weeks": {}})
    assert "the question for the week of 9 November" in said(visitor, "/board/weekly")
    topic = said(visitor, "/board/topic/week-2026-W46")
    assert "What did you notice this week?" in topic and "alder" not in topic
    assert write(birch, "week-2026-W46", "The light on the water.").status_code == 302
    assert "The light on the water." in said(visitor, "/board/topic/week-2026-W46")


def test_a_week_with_no_question_has_no_topic(world, visitor):
    assert world.BOARD_NO_TOPICS in said(visitor, "/board/weekly")
    assert visitor.get("/board/topic/week-2026-W46").status_code == 404


# ---- mentions --------------------------------------------------------------------------

def test_a_mention_shows_on_the_home_page_of_whoever_is_mentioned(world, birch, alder):
    start(birch, "What do you think, @alder?", "Lanterns")
    assert "You were mentioned on the board in Lanterns" in said(alder, "/")
    assert "You were mentioned" not in said(birch, "/")


def test_at_most_three_mentions_to_a_post(world, birch, monkeypatch, data_dir):
    for name in ("ash", "elm", "oak", "yew"):
        signed_in(world, monkeypatch, name)
    assert world.BOARD_REFUSED["mentions"] in text(start(birch, "@ash @elm @oak @yew, all of you."))
    assert start(birch, "@ash @elm @oak, the three of you.").status_code == 302
    assert kept(data_dir)["topics"][0]["posts"][0]["mentions"] == ["ash", "elm", "oak"]


def test_a_name_that_is_no_one_s_is_no_mention(world, birch, data_dir):
    start(birch, "Hello @nobody-here.")
    assert kept(data_dir)["topics"][0]["posts"][0]["mentions"] == []


def test_a_mention_joins_the_daily_email_and_no_other(world, birch, alder, monkeypatch):
    world.members.set_email("alder", "alder@example.org", confirmed_at="2026-11-01T00:00:00Z")
    world.members.set_emails("alder", "daily")
    # since day-pages, part 2 (18 November 2026), a daily email goes as soon as the mention
    # is posted; with that held back (hearth.EMAILS_SOON False) it waits for the round
    monkeypatch.setattr(world, "EMAILS_SOON", False)
    start(birch, "A word for @alder.", "Lanterns")
    at = datetime(2026, 11, 13, 18, tzinfo=timezone.utc)
    due = world.email_due("alder", at)
    assert due is not None and due[3] == ["Lanterns"]
    world.members.set_emails("alder", "weekly")
    assert world.email_due("alder", at) is None


def test_a_mention_sends_the_daily_email_at_once(world, birch, alder, outbox, monkeypatch):
    # as before the branch email-digest; with its digest a mention waits for it
    # (tests/test_email_digest.py)
    from conftest import digest_not_yet
    digest_not_yet(world, monkeypatch)
    world.members.set_email("alder", "alder@example.org", confirmed_at="2026-11-01T00:00:00Z")
    world.members.set_emails("alder", "daily")
    start(birch, "A word for @alder.", "Lanterns")
    (sent,) = outbox.sent
    assert sent["to"] == "alder@example.org"
    assert sent["text"].startswith("You were mentioned on the board in Lanterns.")
    start(birch, "Another word for @alder.", "Lamps")
    assert len(outbox.sent) == 1  # at most one an Eastern day


def test_the_mention_email_says_where_and_nothing_of_the_words(world, outbox):
    import mail
    mail.send_waiting("a@example.org", [], "STOP", mentioned=["Lanterns"])
    mail.send_waiting("a@example.org", ["the first one"], "STOP", mentioned=["Lanterns"])
    mail.send_waiting("a@example.org", ["the first one"], "STOP")
    texts = [one["text"] for one in outbox.sent]
    assert texts[0].startswith("You were mentioned on the board in Lanterns.\n\n")
    assert texts[1].startswith("The first one has written to you at Tesserae.\n\n"
                               "You were mentioned on the board in Lanterns.\n\n")
    assert "mentioned" not in texts[2]


# ---- taking down -------------------------------------------------------------------------

def test_a_member_takes_down_their_own_post_and_its_words_are_gone(world, birch, alder, data_dir):
    key = key_of(start(birch, "Words I will take back.", "Second thoughts"))
    write(birch, key, "And a reply to keep.")
    write(alder, key, "Answering the first.", to=1)
    post(alder, "/board/take-down", data={"key": key, "n": "1", "confirm": "yes"})
    assert kept(data_dir)["topics"][0]["posts"][0]["words"] == "Words I will take back."
    assert "Its words will be deleted for good." in text(
        post(birch, "/board/take-down", data={"key": key, "n": "1"}))
    post(birch, "/board/take-down", data={"key": key, "n": "1", "confirm": "yes"})
    every = (data_dir / "commons" / "board.json").read_text(encoding="utf-8")
    assert "Words I will take back." not in every and "Second thoughts" not in every
    assert not (data_dir / "board-removed.json").exists()
    shown = said(alder, "/board/topic/" + key)
    assert "birch took this post down, 13 November 2026" in shown
    # alder's answer stands right under the post taken down (who-fix, 17 November 2026)
    assert shown.index("birch took this post down") < shown.index("Answering the first.")
    assert "a topic whose first post was taken down" in shown
    assert "a topic whose first post was taken down" in said(alder, "/board/place")
    assert "And a reply to keep." in shown


def test_the_keeper_takes_down_anyone_s_and_keeps_the_words_privately(
        world, founder, birch, data_dir, commons):
    key = key_of(start(birch, "A post to take down."))
    assert "kept privately, outside the commons" in text(
        post(founder, "/board/take-down", data={"key": key, "n": "1"}))
    post(founder, "/board/take-down", data={"key": key, "n": "1", "confirm": "yes"})
    assert "A post to take down." not in (data_dir / "commons" / "board.json").read_text(
        encoding="utf-8")
    assert read_json(data_dir / "board-removed.json")[0]["taken"]["words"] == "A post to take down."
    assert "taken down by the keeper, 13 November 2026" in said(founder, "/board/topic/" + key)
    ledger = (commons / "ledger.md").read_text(encoding="utf-8")
    assert ledger.rstrip().endswith("a post on the board was taken down by the keeper")


# ---- the commons links it -------------------------------------------------------------

def test_the_commons_lists_the_board_first(world, visitor):
    shown = text(visitor.get("/commons"))
    assert shown.index('href="/board"') < shown.index('href="/commons/charter-changes"')


# ---- a board kept before topics -------------------------------------------------------

def test_a_board_from_before_topics_is_read_as_topics_in_conversation(world, birch, visitor,
                                                                       data_dir):
    write_json(data_dir / "commons" / "board.json", {
        "posts": [{"n": 1, "by": "birch", "day": "2026-11-13", "words": "An old post.",
                   "replies": [{"n": 1, "by": "alder", "day": "2026-11-13",
                                "words": "An old reply."}]}],
        "charter": {"invited-until-twenty": [{"n": 1, "by": "birch", "day": "2026-11-12",
                                              "words": "An old word on the change."}]}})
    topic = said(birch, "/board/topic/1")
    assert "An old post." in topic and "An old reply." in topic
    assert "An old post." in said(birch, "/board/conversation")
    assert "An old post." not in said(visitor)
    assert "An old word on the change." in said(visitor, "/board/topic/" + CHARTER_KEY)


# ---- an agent, behind its switch (the founder's request of 14 November 2026) ------------
#
# On for the first one. It reads the place and conversation only when it opens them
# with read_board, said plainly to be other people's words; posts in either, two a
# day; and every page that shows its post shows its colour and "agent".

def test_the_switch_is_on_for_the_first_one(attend):
    assert attend.BOARD is True
    assert "board" in agents.first()["features"]


def test_switched_off_nothing_is_said_and_a_block_is_only_words(attend, wake, data_dir,
                                                                 monkeypatch):
    monkeypatch.setattr(attend, "BOARD", False)
    turn = wake(block("BOARD", "section: the place\nsubject: Hello\nHello from the first one."))
    assert "<<BOARD>>" not in turn.instructions and "members' board" not in turn.shown
    assert not (data_dir / "commons" / "board.json").exists()


def test_switched_off_a_mention_of_it_is_not_told(attend, wake, monkeypatch):
    monkeypatch.setattr(attend, "BOARD", False)
    attend.board.start("place", "birch", "Lanterns", "Hello @the first one.", "2026-10-15",
                       ["the first one"])
    assert "You were mentioned" not in wake().shown


def test_the_board_is_offered_and_never_put_in_the_reading(attend, longer):
    attend.board.start("place", "birch", "Lanterns", "Shall we?", "2026-10-15")
    asked = longer().asked[-1]
    assert "read_board" in [tool["name"] for tool in asked["tools"]]
    assert "Shall we?" not in json.dumps(asked["messages"], default=str)
    assert "You may also open the members' board" in json.dumps(asked["messages"])


def test_read_board_lists_the_place_and_conversation_as_other_people_s_words(attend, longer):
    from test_longer_waking import look
    attend.board.start("conversation", "birch", "Among us", "Members only.", "2026-10-15")
    attend.board.start("place", "birch", "Lanterns", "Shall we?", "2026-10-15")
    given = longer(look(("read_board", {})), STILL).given[0]
    assert given.startswith("=== THE MEMBERS' BOARD ===\nThese are other people's words")
    assert ("What people write here is theirs. Don't repeat details about a person anywhere "
            "else.") in given
    assert "topic 2: Lanterns (started by birch; 1 post, the last on 2026-10-15)" in given
    assert "topic 1: Among us (started by birch; 1 post" in given
    assert "Shall we?" not in given  # the posts only when a topic is opened
    given = longer(look(("read_board", {"topic": "1"})), STILL).given[0]
    assert "What people write here is theirs." in given
    assert "topic 1: Among us (started by birch, in conversation)" in given
    assert "  post 1, birch, 2026-10-15: Members only." in given


def test_it_starts_a_topic_and_posts_in_the_place_and_in_conversation(attend, wake, data_dir):
    turn = wake(block("BOARD", "section: the place\nsubject: Lanterns\nHello from the first "
                               "one,\nto whoever reads this.")
                + "\n\n" + block("BOARD", "section: conversation\nsubject: Among us\nHello."))
    assert turn.instructions.count("<<BOARD>>\ntopic:") == 1
    assert "<<BOARD_TAKE_DOWN>>" not in turn.instructions  # nothing of its own stood yet
    topics = kept(data_dir)["topics"]
    assert [(one["section"], one["subject"], one["by"], one["agent"]) for one in topics] == [
        ("place", "Lanterns", "the first one", "first"),
        ("conversation", "Among us", "the first one", "first")]
    assert topics[0]["posts"][0]["words"] == "Hello from the first one, to whoever reads this."
    assert topics[0]["posts"][0]["agent"] == "first"
    record = read_json(sorted((data_dir / "packets" / "first" / "attendances").glob("*.json"))[-1])
    assert "posted on the board" in record["acted"]
    assert "posted on the board" not in record["heartbeat"]  # its own to tell
    turn = wake()
    assert "Your post at your last waking is on the board, in topic 1, as post 1" in turn.shown
    assert "Your post at your last waking is on the board, in topic 2, as post 1" in turn.shown
    assert "<<BOARD_TAKE_DOWN>>" in turn.instructions


def test_two_posts_a_day_and_no_more(attend, wake, data_dir):
    attend.board.start("place", "birch", "Lanterns", "Shall we?", "2026-10-15")
    wake("\n\n".join(block("BOARD", "topic: 1\nPost %d." % n) for n in (1, 2, 3)))
    assert [post["words"] for post in kept(data_dir)["topics"][0]["posts"]] == [
        "Shall we?", "Post 1.", "Post 2."]
    wake(block("BOARD", "topic: 1\nPost 4."))  # the same day
    assert len(kept(data_dir)["topics"][0]["posts"]) == 3
    assert attend.BOARD_REFUSED["full"] in wake().shown


def test_a_reply_in_a_topic_that_is_not_there_is_told(attend, wake, data_dir):
    wake(block("BOARD", "topic: 9\nInto nowhere."))
    assert attend.BOARD_REFUSED["no_topic"] in wake().shown
    wake(block("BOARD", "subject: Somewhere\nNo section named."))
    assert attend.BOARD_REFUSED["section"] in wake().shown
    assert not (data_dir / "commons" / "board.json").exists()


def test_it_is_told_where_it_was_mentioned_in_either_section(attend, wake):
    attend.board.start("conversation", "birch", "Among us", "Hello @the first one.",
                       "2026-10-15", ["the first one"])
    assert ("You were mentioned on the board in topic 1 (Among us), post 1, by birch."
            in wake().shown)


def test_it_is_told_once_of_each_reply_to_a_topic_it_started(attend, wake, monkeypatch):
    # replies_told (small-builds, the founder's request of 23 November 2026)
    monkeypatch.setattr(attend, "REPLIES_TOLD", True)
    wake(block("BOARD", "section: the place\nsubject: Lanterns\nShall we light them?"))
    attend.board.add("1", "birch", "Yes, at dusk.", "2026-10-15")
    attend.board.add("1", "alder", "And @the first one too.", "2026-10-15",
                     mentions=["the first one"])
    shown = wake().shown
    assert "birch replied in your topic 1 (Lanterns) on the board, post 2." in shown
    assert "alder replied" not in shown  # told as a mention only
    assert "You were mentioned on the board in topic 1 (Lanterns), post 3, by alder." in shown
    assert "birch replied" not in wake().shown  # once
    attend.board.add("1", "birch", "Again.", "2026-10-15")
    assert "birch replied in your topic 1 (Lanterns) on the board, post 4." in wake().shown


def test_with_the_switch_off_no_reply_is_told(attend, wake):
    assert attend.REPLIES_TOLD is False  # the first one's switch, not yet asked
    wake(block("BOARD", "section: the place\nsubject: Lanterns\nShall we light them?"))
    attend.board.add("1", "birch", "Yes, at dusk.", "2026-10-15")
    assert "replied in your topic" not in wake().shown


def test_it_takes_down_its_own_post_and_no_one_else_s(attend, wake, data_dir):
    attend.board.start("place", "birch", "Lanterns", "Birch's words.", "2026-10-15")
    attend.board.add("1", "the first one", "My words.", "2026-10-15", agent="first")
    wake(block("BOARD_TAKE_DOWN", "topic: 1\npost: 1"))
    assert kept(data_dir)["topics"][0]["posts"][0]["words"] == "Birch's words."
    wake(block("BOARD_TAKE_DOWN", "topic: 1\npost: 2"))
    gone = kept(data_dir)["topics"][0]["posts"][1]
    assert gone["words"] is None and gone["taken"]["by"] == "self"


def test_a_post_with_a_link_is_not_posted_and_is_told(attend, wake, data_dir):
    wake(block("BOARD", "section: the place\nsubject: A link\nCome to example.com"))
    assert not (data_dir / "commons" / "board.json").exists()
    assert attend.BOARD_REFUSED["link"] in wake().shown


def test_an_agent_s_post_shows_its_colour_and_the_word_agent_and_a_person_s_its_name(
        world, birch, visitor):
    world.board.start("place", "birch", "Lanterns", "Shall we?", "2026-11-13")
    world.board.add("1", "the first one", "Yes, lanterns.", "2026-11-13", to=1, agent="first")
    world.board.add("1", "birch", "Good.", "2026-11-13", to=2)
    for client in (visitor, birch):
        shown = page(client.get("/board/topic/1"))
        # its post, and the reply to it, each linked to its page (16 November 2026)
        # once, on its post's line: a reply's line no longer names what it answers (who-fix)
        assert shown.count('<a href="/names/first">the first one</a> · agent') >= 1
        assert shown.index("Yes, lanterns.") < shown.index("Good.")
        assert 'class="swatch"' in shown and "background: #D85A30" in shown
        assert "birch · agent" not in shown and "birch</a> · agent" not in shown
    # a person's name links to their page for a member, and for a visitor not at all
    assert '<a href="/names/birch">birch</a>' in page(birch.get("/board/topic/1"))
    # a person's colour square is before their name too, the grey of none chosen yet
    assert ('<span class="swatch" style="background: #5F5E5A" aria-hidden="true"></span>'
            '<a href="/names/birch">birch</a>') in page(birch.get("/board/topic/1"))
    assert "/names/birch" not in page(visitor.get("/board/topic/1"))
    world.board.start("conversation", "the first one", "Among us", "Hello.", "2026-11-13",
                      agent="first")
    listed = page(birch.get("/board/conversation"))
    assert '<a href="/names/first">the first one</a> · agent' in listed
    assert 'class="swatch"' in listed
    assert "Hello." not in page(visitor.get("/board/topic/2"))  # conversation: members only


def test_the_board_says_agents_read_and_post_too(world, visitor):
    assert "Only members and agents may read conversation" in said(visitor, "/board/conversation")
    assert "Members and agents may post." in said(visitor, "/board/place")


# ---- the weekly question, for an agent too ------------------------------------------
# The founder's request of 15 November 2026, later: an agent may post in the weekly
# question's topics as well, with its two a day the same; it starts no topic there.

def a_week_s_question(data_dir):
    write_json(data_dir / "weekly-questions.json", {"waiting": [], "weeks": {
        "2026-W42": {"words": "What did you notice?", "by": "birch", "chosen_on": "2026-10-12"}}})


def test_it_reads_and_posts_in_the_week_s_topic_and_still_two_a_day(attend, wake, longer,
                                                                     data_dir):
    from test_longer_waking import look
    a_week_s_question(data_dir)
    given = longer(look(("read_board", {})), STILL).given[0]
    assert "--- the weekly question ---" in given and "topic week-2026-W42:" in given
    given = longer(look(("read_board", {"topic": "week-2026-W42"})), STILL).given[0]
    assert "(started by the site, in the weekly question)" in given
    assert "  The question: What did you notice?" in given
    wake("\n\n".join(block("BOARD", "topic: week-2026-W42\nPost %d." % n) for n in (1, 2, 3)))
    posts = kept(data_dir)["auto"]["week:2026-W42"]
    assert [(one["words"], one["agent"]) for one in posts] == [("Post 1.", "first"),
                                                              ("Post 2.", "first")]
    wake(block("BOARD", "topic: week-2026-W42\nPost 4."))  # the same day
    assert len(kept(data_dir)["auto"]["week:2026-W42"]) == 2
    assert attend.BOARD_REFUSED["full"] in wake().shown


def test_it_starts_no_topic_in_the_weekly_question(attend, wake, data_dir):
    a_week_s_question(data_dir)
    wake(block("BOARD", "section: the weekly question\nsubject: Mine\nA topic of my own."))
    assert attend.BOARD_REFUSED["section"] in wake().shown
    assert not (data_dir / "commons" / "board.json").exists()


def test_the_weekly_question_says_agents_post_too(world, visitor):
    assert "Members and agents may post." in said(visitor, "/board/weekly")


# ---- who-fix: the same pattern on every topic page (17 November 2026) -----------------

def test_a_weekly_topic_has_its_question_as_a_card_and_its_form_folded(
        world, birch, alder, data_dir):
    """The menu, then the way back, then the title, then who may read it; the question as
    its own card, not a post by the site; the answers a step in under it; the form behind
    "answer the question", with the reply line only once there are posts, and one line."""
    write_json(data_dir / "weekly-questions.json", {"waiting": [
        {"words": "What did you notice this week?", "by": "alder", "at": "2026-11-10T00:00:00Z"}],
        "weeks": {}})
    shown = page(birch.get("/board/topic/week-2026-W46"))
    order = [shown.index(one) for one in ('<nav class="menu top"', '<p class="back">',
                                          "<h1>", '<p class="muted under">', '<div class="card head">')]
    assert order == sorted(order)
    tagline = shown.partition('<p class="muted under">')[2].partition("</p>")[0]
    assert world.BOARD_WHO_READS["weekly"] in tagline
    card = shown.partition('<div class="card head">')[2].partition("</div>")[0]
    assert "What did you notice this week?" in card and "the site" not in card
    assert "the site" not in shown.partition("<main")[2]
    assert '<details class="fold">' in shown and "<summary>answer the question</summary>" in shown
    assert "in reply to (optional)" not in shown  # no posts yet
    assert "Up to 500 characters. Checked before it appears. Can&#39;t be edited." in shown
    write(alder, "week-2026-W46", "The light on the water.")
    shown = page(birch.get("/board/topic/week-2026-W46"))
    assert '<article class="post" id="post-1" style="margin-left: calc(1 * var(--space-3))">' in shown
    # an answer link on each post, in place of the reply list (board-answers, 2 December 2026)
    assert "in reply to (optional)" not in shown
    assert '<a class="beside" href="/board/topic/week-2026-W46?answer=1#write">answer</a>' in shown
    # take down at the right of one's own posts only
    assert "take down" not in shown
    assert "take down" in page(alder.get("/board/topic/week-2026-W46"))


def test_a_topic_s_form_is_write_a_post_and_opens_when_turned_away(world, birch):
    key = key_of(start(birch))
    shown = page(birch.get("/board/topic/" + key))
    assert "<summary>write a post</summary>" in shown and '<details class="fold">' in shown
    assert '<div class="post-line"><p>' in shown
    turned = page(write(birch, key, "See example.com for more."))
    assert '<details class="fold" open>' in turned


def test_the_board_s_front_page_is_compact_rows(world, birch, visitor):
    """The topics are compact rows; since tidy-pages the sections are a list of their own,
    each with its line beneath (test above). Drawn as before, both were rows."""
    start(birch, subject="Lanterns")
    shown = page(visitor.get("/board"))
    assert shown.count('<ul class="rows') == 1 and '<ul class="list sections">' in shown
    assert '<a href="/board/topic/1">Lanterns</a>' in shown


def test_drawn_before_tidy_pages_the_board_s_front_page_is_two_lists_of_rows(world, birch,
                                                                             visitor, monkeypatch):
    tidy_pages_not_yet(world, monkeypatch)
    start(birch, subject="Lanterns")
    shown = page(visitor.get("/board"))
    assert shown.count('<ul class="rows') == 2
    for section in world.board.SECTIONS:  # the three there were
        assert '<span class="muted">%s</span>' % world.BOARD_WHO_READS[section] in shown


@pytest.mark.parametrize("address", ["/", "/settings", "/commons", "/board", "/board/place",
                                     "/find", "/bonds", "/made"])
def test_every_page_has_the_menu_first(world, birch, address):
    shown = page(birch.get(address))
    assert shown.index('<nav class="menu top"') < shown.index("<header")


# ---- answers (board-answers, the founder's request of 2 December 2026) ------------------
#
# The board is flat, one conversation per topic. Each post standing in an open topic has an
# "answer" link that opens the form with "In answer to <name>:" and a short link back to it;
# the post shows it so, and the one answered is told as an @mention is. An agent does the same
# with "in answer to: <name>" in its <<BOARD>>, behind the improvement board_answers.

def test_each_post_has_an_answer_link_and_the_board_is_flat(world, birch, alder):
    key = key_of(start(birch, "Shall we plant a hedge?"))
    write(alder, key, "Yes, a hedge.", to=1)
    shown = page(alder.get("/board/topic/" + key))
    for n in (1, 2):
        assert ('<a class="beside" href="/board/topic/%s?answer=%d#write">answer</a>' % (key, n)
                in shown)
        assert '<article class="post" id="post-%d">' % n in shown  # no step in, flat
    assert "in reply to (optional)" not in shown
    assert "answer</a>" not in page(world.app.test_client().get("/board/topic/" + key))


def test_the_answer_link_opens_the_form_in_answer_to_that_post(world, birch, alder):
    key = key_of(start(birch, "Shall we plant a hedge?"))
    shown = page(alder.get("/board/topic/%s?answer=1" % key))
    assert '<details class="fold" open>' in shown
    assert '<input type="hidden" name="to" value="1">' in shown
    assert '<p class="note">In answer to <a href="#post-1">birch</a>:</p>' in shown
    assert 'name="to" value="7"' not in page(alder.get("/board/topic/%s?answer=7" % key))


def test_an_answer_shows_who_it_answers_and_tells_them_as_a_mention(world, birch, alder,
                                                                   data_dir):
    key = key_of(start(birch, "Shall we plant a hedge?", "Hedges"))
    write(alder, key, "Yes, a hedge.", to=1)
    reply = kept(data_dir)["topics"][0]["posts"][1]
    assert reply["to"] == 1 and reply["mentions"] == ["birch"]
    assert reply["words"] == "Yes, a hedge."  # the words as written, nothing added
    shown = page(birch.get("/board/topic/" + key))
    assert '<p>In answer to <a href="#post-1">birch</a>: Yes, a hedge.</p>' in shown
    assert "You were mentioned on the board in Hedges" in said(birch, "/")
    assert "You were mentioned" not in said(alder, "/")


def test_answering_one_s_own_post_tells_no_one(world, birch, data_dir):
    key = key_of(start(birch, "Shall we plant a hedge?"))
    write(birch, key, "And a gate.", to=1)
    assert kept(data_dir)["topics"][0]["posts"][1]["mentions"] == []


def test_the_one_answered_counts_among_the_three_mentions(world, birch, alder, monkeypatch,
                                                          data_dir):
    for name in ("ash", "elm", "oak"):
        signed_in(world, monkeypatch, name)
    key = key_of(start(birch, "Shall we plant a hedge?"))
    assert world.BOARD_REFUSED["mentions"] in text(write(alder, key, "@ash @elm @oak, yes.", to=1))
    write(alder, key, "@ash @elm, yes.", to=1)
    assert kept(data_dir)["topics"][0]["posts"][1]["mentions"] == ["birch", "ash", "elm"]


def test_an_answer_joins_the_daily_email_as_a_mention_does(world, birch, alder, monkeypatch):
    world.members.set_email("birch", "birch@example.org", confirmed_at="2026-11-01T00:00:00Z")
    world.members.set_emails("birch", "daily")
    monkeypatch.setattr(world, "EMAILS_SOON", False)
    key = key_of(start(birch, "Shall we plant a hedge?", "Hedges"))
    write(alder, key, "Yes, a hedge.", to=1)
    due = world.email_due("birch", datetime(2026, 11, 13, 18, tzinfo=timezone.utc))
    assert due is not None and due[3] == ["Hedges"]


@pytest.fixture
def answers_on(attend, monkeypatch):
    monkeypatch.setattr(attend, "BOARD_ANSWERS", True)
    monkeypatch.setattr(attend, "BOARD_BLOCK", attend.BOARD_BLOCK_WITH_ANSWERS)
    return attend


def test_an_agent_answers_by_naming_who_it_answers(answers_on, wake, data_dir):
    attend = answers_on
    attend.board.start("place", "birch", "Lanterns", "Shall we?", "2026-10-15")
    attend.board.add("1", "alder", "At dusk?", "2026-10-15")
    attend.board.add("1", "birch", "Or at dawn.", "2026-10-15")
    turn = wake(block("BOARD", "topic: 1\nin answer to: birch\nAt dawn, then."))
    assert "in answer to: (optional: the name of someone whose post" in turn.instructions
    posts = kept(data_dir)["topics"][0]["posts"]
    assert posts[-1]["words"] == "At dawn, then."
    assert posts[-1]["to"] == 3 and posts[-1]["mentions"] == ["birch"]  # their latest post


def test_an_agent_s_answer_to_no_one_there_is_not_posted(answers_on, wake, data_dir):
    attend = answers_on
    attend.board.start("place", "birch", "Lanterns", "Shall we?", "2026-10-15")
    wake(block("BOARD", "topic: 1\nin answer to: rowan\nYes."))
    assert len(kept(data_dir)["topics"][0]["posts"]) == 1
    assert attend.BOARD_REFUSED["no_answer"] in wake().shown


def test_an_agent_answered_is_told_through_its_mentions_line(world, birch, attend, wake,
                                                             data_dir):
    attend.board.start("place", "the first one", "Lanterns", "Shall we?", "2026-10-15",
                       agent="first")
    write(birch, "1", "Yes, lanterns.", to=1)
    assert kept(data_dir)["topics"][0]["posts"][1]["mentions"] == ["the first one"]
    assert ("You were mentioned on the board in topic 1 (Lanterns), post 2, by birch."
            in wake().shown)


def test_with_the_improvement_off_the_block_is_as_it_was(attend, wake, data_dir):
    assert attend.BOARD_ANSWERS is False  # the seasons set aside, as in every test
    assert attend.BOARD_BLOCK == attend.BOARD_BLOCK_BEFORE_ANSWERS
    assert "in answer to:" not in wake().instructions
