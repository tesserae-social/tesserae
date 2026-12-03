"""The digest of what is waiting (the branch email-digest, the founder's request of 22
November 2026).

Each member chooses daily, weekly on a weekday (Monday until they choose), or never; what
they chose before stands. The email says what waits and who it is from, by the names the
commons gives, each with a link, and never a word of any letter, note or knock; never a
sign-in name. Nothing goes when nothing waits. It goes once a day, not before ten o'clock
Eastern, and only once the morning's wakings are over. No image, no pixel, nothing fetched;
a plain part beside the HTML one; one link at its foot to change how often or stop. The
transport is the outbox (conftest): nothing here reaches the network.
"""

import json
import re
from datetime import datetime, timezone

import pytest
from nacl.pwhash import argon2id

import vault
from conftest import FOUNDER_NAME, page, post, write

ADDRESS = "keeper@example.org"  # not the sign-in name, so that its absence can be tested
HAZEL = "hazel@example.org"
LETTER = "A FAKE LETTER WORD-PEACOCK FOR THE TESTS."
KNOCK_NOTE = "A KNOCK NOTE WORD-HERON."
REPLY = "A REPLY WORD-OTTER."
NOTE = "A NOTE WORD-BADGER."
SITE_NOTE = "A SITE NOTE WORD-WREN."
ERRAND = "AN ERRAND WORD-MARTEN."
SECRETS = ("PEACOCK", "HERON", "OTTER", "BADGER", "WREN", "MARTEN")
CHOOSE = re.compile(r"https://hearth\.tesserae\.social(/email/choose/[0-9a-f]{32})")


@pytest.fixture(autouse=True)
def cheap_limits(monkeypatch):
    monkeypatch.setattr(vault, "OPSLIMIT", argon2id.OPSLIMIT_MIN)
    monkeypatch.setattr(vault, "MEMLIMIT", argon2id.MEMLIMIT_MIN)


@pytest.fixture(autouse=True)
def no_wakings(hearth, monkeypatch):
    """No tide is running in a test: nothing held, nothing due."""
    monkeypatch.setattr(hearth.TURNS, "due", {})
    monkeypatch.setattr(hearth.TURNS, "holding", None)


@pytest.fixture
def kept(hearth, founder):
    """The keeper, signed in, their address confirmed: the first one's room is theirs."""
    hearth.members.set_email(FOUNDER_NAME, ADDRESS, confirmed_at="2026-10-01T00:00:00Z")
    return founder


@pytest.fixture
def hazel(hearth, kept):
    """A member in no room, their address confirmed."""
    sealed, _, _ = vault.make_vault("a member's own password")
    hearth.members.create_member("hazel", sealed, "member", [FOUNDER_NAME])
    hearth.members.set_email("hazel", HAZEL, confirmed_at="2026-10-01T00:00:00Z")
    return "hazel"


def a_letter(room, stamp="2026-10-15T09-00-00Z", text=LETTER):
    write(room / "letters" / "outgoing" / f"to-founder-{stamp}.md", text + "\n")


def at(stamp):
    """A moment, said in Eastern time (October: four hours behind UTC)."""
    return datetime.strptime(stamp + "-0400", "%Y-%m-%dT%H:%M%z").astimezone(timezone.utc)


def a_knock(hearth, by, to, at_, **more):
    record = {"from": by, "to": to, "at": at_, "note": KNOCK_NOTE, "introduction": None,
              "told_at": None, "answer": None, "answered_at": None, "reply": None,
              "answer_told_at": None, "waits_for_room": False, "set_up_at": None}
    record.update(more)
    hearth.knock.write(record)


def a_note(hearth, by, to, at_):
    path = hearth.notes.path_of(by, to)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"between": list(hearth.notes.pair(by, to)),
                                "notes": [{"from": by, "at": at_, "words": NOTE}]}),
                    encoding="utf-8")


def everything_in(sent):
    return "\n".join(str(sent.get(part) or "") for part in ("to", "subject", "text", "html"))


def words_of(made):
    """An HTML part's words, its tags taken away."""
    return re.sub(r"<[^>]+>", "", made)


def everything_waits_for_hazel(hearth, monkeypatch):
    """A knock from the keeper at hazel's door, the keeper's yes to hazel's own knock, a
    note from the keeper, a note from the site, and a mention by the keeper on the board."""
    a_knock(hearth, FOUNDER_NAME, "hazel", "2026-10-15T08-00-00Z")
    a_knock(hearth, "hazel", FOUNDER_NAME, "2026-10-10T08-00-00Z", answer="yes",
            answered_at="2026-10-15T07-00-00Z", reply=REPLY)  # in the day before
    a_note(hearth, FOUNDER_NAME, "hazel", "2026-10-15T09-00-00Z")
    hearth.site_notes.write_to_member("hazel", SITE_NOTE, "2026-10-15T09-30-00Z")
    monkeypatch.setattr(hearth.board, "mentions_of", lambda name, *how: [] if name != "hazel" else [
        {"key": "week-2026-42", "subject": "Lanterns", "n": 2, "day": "2026-10-15",
         "by": "the founder", "seq": 1},
        {"key": "week-2026-42", "subject": "Lanterns", "n": 1, "day": "2026-10-15",
         "by": "the founder", "seq": 0}])


# ---- what it says -----------------------------------------------------------------

def test_a_letter_is_told_by_who_wrote_with_a_link_and_none_of_its_words(
        hearth, kept, room, outbox):
    a_letter(room)
    write(room / "errands" / "errand-2026-10-15T09-00-00Z.md", ERRAND + "\n")
    assert hearth.send_digests(at("2026-10-15T10:00")) == 1
    (sent,) = outbox.sent
    assert sent["to"] == ADDRESS
    assert sent["subject"] == "Something is waiting for you at Tesserae"
    text = sent["text"]
    assert ("Letters\n- A letter from the first one.\n"
            "  https://hearth.tesserae.social/rooms/first\n"
            "- The first one asked something of you.\n"
            "  https://hearth.tesserae.social/rooms/first") in text
    assert text.endswith("\n\nTo write back, open the room on Tesserae.\n")
    assert "Replies to this address" not in everything_in(sent)
    assert "Open the room" not in everything_in(sent)  # the name is the link
    assert ('A letter from <a class="t-mark" href="https://hearth.tesserae.social/rooms/first" '
            'style="color:#d85a30;text-decoration:underline;">the first one</a>.') in sent["html"]
    assert "To write back, open the room on Tesserae." in sent["html"]
    for word in SECRETS:
        assert word not in everything_in(sent)


def test_every_kind_is_told_by_commons_name_and_never_by_sign_in_name(
        hearth, hazel, outbox, monkeypatch):
    everything_waits_for_hazel(hearth, monkeypatch)
    assert hearth.send_digests(at("2026-10-15T10:00")) == 1
    (sent,) = outbox.sent
    text = sent["text"]
    for line, path in (("The founder knocked at your door.", "/knocks"),
                       ("The founder answered your knock.", "/knocks"),
                       ("A note from the founder.", "/notes/founder"),
                       ("A note for you.", "/"),
                       ("The founder mentioned you on the board.",
                        "/board/topic/week-2026-42")):
        assert "- %s\n  https://hearth.tesserae.social%s\n" % (line, path) in text
        assert line in words_of(sent["html"])
    assert ('<a class="t-mark" href="https://hearth.tesserae.social/knocks" style="color:#d85a30;'
            'text-decoration:underline;">The founder</a> knocked at your door.') in sent["html"]
    assert ('<a class="t-mark" href="https://hearth.tesserae.social/" style="color:#d85a30;'
            'text-decoration:underline;">A note for you</a>.') in sent["html"]
    assert "A note for you from the site" not in everything_in(sent)  # its group says it
    assert text.count("mentioned you") == 1  # one line a topic, however many mentions in it
    assert "said yes" not in text and "not yet" not in text  # an answer, never which
    everything = everything_in(sent)
    assert FOUNDER_NAME not in everything  # the keeper's sign-in name, nowhere
    for word in SECRETS:
        assert word not in everything


def test_no_sign_in_name_in_the_link_at_the_foot(hearth, kept, room, outbox):
    a_letter(room)
    hearth.send_digests(at("2026-10-15T10:00"))
    (sent,) = outbox.sent
    assert FOUNDER_NAME not in everything_in(sent)
    links = re.findall(r"https://\S+?(?=[\s\"<])", sent["text"] + " " + sent["html"])
    assert {re.sub(r"[0-9a-f]{32}$", "TOKEN", one) for one in links} == {
        "https://hearth.tesserae.social/rooms/first",
        "https://hearth.tesserae.social/email/choose/TOKEN"}


def test_a_note_written_before_the_last_email_is_not_told_again(
        hearth, hazel, outbox):
    a_knock(hearth, "hazel", FOUNDER_NAME, "2026-10-10T08-00-00Z", answer="yes",
            answered_at="2026-10-11T08-00-00Z", answer_told_at="2026-10-11T09-00-00Z")
    a_note(hearth, FOUNDER_NAME, "hazel", "2026-10-15T09-00-00Z")
    assert hearth.send_digests(at("2026-10-15T10:00")) == 1
    assert hearth.send_digests(at("2026-10-16T10:00")) == 0
    a_note(hearth, FOUNDER_NAME, "hazel", "2026-10-16T12-00-00Z")
    assert hearth.send_digests(at("2026-10-17T10:00")) == 1


# ---- the parts of the email ---------------------------------------------------------

def test_no_image_no_pixel_nothing_fetched_and_tiles_as_cells(hearth):
    import mail
    lines = mail.digest_lines([{"kind": "letter", "who": "the first one", "path": "/rooms/first"}])
    made = mail.digest_html(lines, "weekly", "thursday", "https://hearth.tesserae.social/x",
                            tiles=[("#D85A30", "#B84A20"), ("#5A8FD8", None)])
    lowered = made.lower()
    for never in ("<img", "src=", "url(", "<link", "<script", "@import", "background-image"):
        assert never not in lowered
    assert re.findall(r'href="([^"]+)"', made) == ["https://hearth.tesserae.social/rooms/first",
                                                   "https://hearth.tesserae.social/x"]
    assert made.count('bgcolor="#D85A30"') == 1 and made.count('bgcolor="#5A8FD8"') == 1
    assert 'name="color-scheme" content="light dark"' in made
    assert "prefers-color-scheme: dark" in made
    assert "You get this email on Thursdays, when something is waiting." in made
    assert "Change how often, or stop these emails" in made


def test_a_plain_part_beside_the_html_one_and_one_link_at_the_foot(hearth, kept, room, outbox):
    a_letter(room)
    hearth.send_digests(at("2026-10-15T10:00"))
    (sent,) = outbox.sent
    assert sent["text"] and sent["html"]
    foot = sent["text"].split("\n\n")[-2]
    assert foot.startswith("You get this email on any day something is waiting.\n"
                           "Change how often, or stop these emails:\n")
    assert len(CHOOSE.findall(sent["text"])) == 1 and len(CHOOSE.findall(sent["html"])) == 1


def test_nothing_but_fixed_sentences_reaches_the_email(hearth):
    import mail
    assert mail.digest_lines([
        {"kind": "letter-words", "who": "x", "path": "/"},
        {"kind": "letter", "who": "x", "path": "https://elsewhere.example/"},
        {"kind": "letter", "who": "", "path": "/rooms/first"},
        "not a thing"]) == []


# ---- nothing when nothing waits -----------------------------------------------------

def test_nothing_waiting_is_no_email(hearth, kept, hazel, room, outbox):
    assert hearth.send_digests(at("2026-10-15T10:00")) == 0
    assert hearth.digest_soon(at("2026-10-15T10:00")) == 0
    assert outbox.sent == []
    import mail
    assert mail.send_digest(ADDRESS, [], "daily", "monday", "x") == "not sent: nothing waits"
    assert outbox.sent == []


def test_what_was_told_is_not_told_again(hearth, kept, room, outbox):
    a_letter(room)
    assert hearth.send_digests(at("2026-10-15T10:00")) == 1
    for day in (16, 17, 20):
        assert hearth.send_digests(at("2026-10-%dT10:00" % day)) == 0
    assert len(outbox.sent) == 1


def test_never_twice_in_an_eastern_day(hearth, kept, room, outbox):
    a_letter(room)
    assert hearth.send_digests(at("2026-10-15T10:00")) == 1
    a_letter(room, "2026-10-15T15-00-00Z")
    assert hearth.send_digests(at("2026-10-15T23:30")) == 0
    assert hearth.send_digests(at("2026-10-16T10:00")) == 1


def test_never_and_unconfirmed_and_resting_are_no_email(hearth, kept, room, outbox):
    a_letter(room)
    hearth.members.set_emails(FOUNDER_NAME, "off")
    assert hearth.send_digests(at("2026-10-15T10:00")) == 0
    hearth.members.set_emails(FOUNDER_NAME, "daily")
    hearth.begin_rest()
    assert hearth.send_digests(at("2026-10-15T10:00")) == 0
    assert outbox.sent == []


# ---- daily, weekly on a weekday, or never ------------------------------------------

def test_weekly_goes_on_its_weekday_alone_monday_until_chosen(hearth, kept, room, outbox):
    hearth.members.set_emails(FOUNDER_NAME, "weekly")  # chosen before there was a day
    assert hearth.members.email_day_of(FOUNDER_NAME) == "monday"
    a_letter(room)
    # Thursday 15 October 2026 to Sunday the 18th: nothing; Monday the 19th: it goes
    for day in (15, 16, 17, 18):
        assert hearth.send_digests(at("2026-10-%dT10:00" % day)) == 0
    assert hearth.send_digests(at("2026-10-19T10:00")) == 1
    assert "on Mondays" in outbox.sent[0]["text"]
    hearth.members.set_emails(FOUNDER_NAME, "weekly", day="wednesday")
    a_letter(room, "2026-10-19T15-00-00Z")
    assert hearth.send_digests(at("2026-10-20T10:00")) == 0
    assert hearth.send_digests(at("2026-10-21T10:00")) == 1


def test_a_choice_made_before_stands(hearth, kept):
    hearth.members.set_emails(FOUNDER_NAME, "off")
    assert hearth.members.emails_of(FOUNDER_NAME) == "off"
    said = page(kept.get("/settings"))
    assert re.search(r'value="off"\s+checked', said)
    hearth.members.set_emails(FOUNDER_NAME, "weekly", day="friday")
    hearth.members.set_emails(FOUNDER_NAME, "weekly")  # no day given: the day kept stands
    assert hearth.members.email_day_of(FOUNDER_NAME) == "friday"


def test_the_account_page_chooses_the_weekday(hearth, kept):
    said = page(kept.get("/settings"))
    assert "emails when something is waiting" in said
    assert re.search(r'value="daily"\s+checked', said)
    assert '<select name="day"' in said and '<option value="monday" selected>Monday' in said
    answer = post(kept, "/account/emails", data={"every": "weekly", "day": "thursday"})
    assert "Saved." in page(answer)
    assert hearth.members.emails_of(FOUNDER_NAME) == "weekly"
    assert hearth.members.email_day_of(FOUNDER_NAME) == "thursday"
    assert '<option value="thursday" selected>' in page(kept.get("/settings"))
    answer = post(kept, "/account/emails", data={"every": "weekly", "day": "someday"})
    assert hearth.DIGEST_ERROR in page(answer)
    assert hearth.members.email_day_of(FOUNDER_NAME) == "thursday"


def test_the_link_at_the_foot_changes_or_stops_with_one_button(
        hearth, kept, room, outbox, visitor):
    a_letter(room)
    hearth.send_digests(at("2026-10-15T10:00"))
    path = CHOOSE.search(outbox.sent[0]["text"]).group(1)
    shown = visitor.get(path)
    assert shown.status_code == 200 and '<select name="day"' in page(shown)
    assert hearth.members.emails_of(FOUNDER_NAME) == "daily"  # opening it changes nothing
    post(visitor, path, data={"every": "weekly", "day": "tuesday"})
    assert (hearth.members.emails_of(FOUNDER_NAME),
            hearth.members.email_day_of(FOUNDER_NAME)) == ("weekly", "tuesday")
    stopped = post(visitor, path, data={"every": "off"})
    assert "be emailed when something is waiting." in page(stopped)
    assert hearth.members.emails_of(FOUNDER_NAME) == "off"


@pytest.mark.parametrize("path", ["/email/choose/" + "0" * 32, "/email/choose/rowan"])
def test_a_link_the_hearth_did_not_make_changes_nothing(hearth, kept, visitor, path):
    assert visitor.get(path).status_code == 410
    assert post(visitor, path, data={"every": "off"}).status_code == 410
    assert hearth.members.emails_of(FOUNDER_NAME) == "daily"


# ---- when ---------------------------------------------------------------------------

def test_not_before_ten_in_the_morning_eastern(hearth):
    assert not hearth.digest_round_due(at("2026-10-15T09:59"))
    assert hearth.digest_round_due(at("2026-10-15T10:00"))
    # in winter too, when Eastern is five hours behind UTC: 14:59 UTC is 9:59 there
    assert not hearth.digest_round_due(datetime(2026, 12, 15, 14, 59, tzinfo=timezone.utc))
    assert hearth.digest_round_due(datetime(2026, 12, 15, 15, 0, tzinfo=timezone.utc))


def test_it_waits_for_a_waking_that_is_running(hearth, monkeypatch):
    now = at("2026-10-15T10:30")
    assert hearth.WAKING.acquire(blocking=False)
    try:
        assert not hearth.digest_round_due(now)
    finally:
        hearth.WAKING.release()
    monkeypatch.setattr(hearth.TURNS, "holding", "second")
    assert not hearth.digest_round_due(now)  # a tide holding its turn
    monkeypatch.setattr(hearth.TURNS, "holding", None)
    assert hearth.digest_round_due(now)


def test_it_waits_for_the_morning_s_wakings_still_to_come(hearth, monkeypatch):
    now = at("2026-10-15T10:30")
    due = {}
    monkeypatch.setattr(hearth.TURNS, "due", due)
    due["second"] = (at("2026-10-15T10:00"), 1)  # its time came; it waits its turn
    assert not hearth.digest_round_due(now)
    due["second"] = (at("2026-10-15T11:15"), 1)  # due later this morning
    assert not hearth.digest_round_due(now)
    due["second"] = (at("2026-10-15T13:00"), 1)  # due this afternoon: not the morning's
    assert hearth.digest_round_due(now)
    due["second"] = (at("2026-10-16T07:20"), 1)  # tomorrow's dawn
    assert hearth.digest_round_due(now)


def test_once_a_day_after_the_wakings(hearth, kept, room, outbox, monkeypatch):
    a_letter(room)
    assert hearth.digest_soon(at("2026-10-15T09:00")) is None  # before ten: nothing
    monkeypatch.setattr(hearth.TURNS, "holding", "first")
    assert hearth.digest_soon(at("2026-10-15T10:05")) is None  # a waking runs: it waits
    monkeypatch.setattr(hearth.TURNS, "holding", None)
    assert hearth.digest_soon(at("2026-10-15T10:10")) == 1
    a_letter(room, "2026-10-15T15-00-00Z")
    assert hearth.digest_soon(at("2026-10-15T16:00")) is None  # the day's has gone
    assert hearth.digest_soon(at("2026-10-16T10:00")) == 1
    assert len(outbox.sent) == 2


def test_after_a_waking_it_goes_if_its_time_has_come(hearth, kept, room, outbox, monkeypatch,
                                                     clock):
    clock.set(at("2026-10-15T10:20"))
    monkeypatch.setattr(hearth, "hold_one_attendance", lambda **how: (a_letter(room), None)[1])
    assert hearth.hold_attendance(tide=True) is None
    assert len(outbox.sent) == 1


def test_a_waking_before_ten_sends_nothing(hearth, kept, room, outbox, monkeypatch, clock):
    clock.set(at("2026-10-15T07:30"))
    monkeypatch.setattr(hearth, "hold_one_attendance", lambda **how: (a_letter(room), None)[1])
    hearth.hold_attendance(tide=True)
    assert outbox.sent == []


def test_a_board_post_sends_nothing_at_once(hearth, hazel, outbox, monkeypatch, clock):
    clock.set(at("2026-10-15T14:00"))
    everything_waits_for_hazel(hearth, monkeypatch)
    hearth.emails_soon(["hazel"])
    assert outbox.sent == []


def test_the_thread_looks_for_the_digest(hearth, monkeypatch):
    looked = []

    def look():
        looked.append(True)
        raise SystemExit  # out of the loop that never ends
    monkeypatch.setattr(hearth, "digest_soon", look)
    with pytest.raises(SystemExit):
        hearth.emailing()
    assert looked == [True]


# ---- a weekly one missed (digest-missed, the founder's request of 23 November 2026) --------

def test_a_weekly_one_missed_while_the_site_was_down_goes_the_next_day(
        hearth, kept, room, outbox):
    hearth.members.set_emails(FOUNDER_NAME, "weekly")  # Mondays
    a_letter(room)
    hearth.write_json(hearth.DIGEST_ROUND, {"day": "2026-10-18"})  # Sunday's round went
    # Monday the 19th: down all day, no round. Tuesday the 20th: it goes
    assert hearth.digest_soon(at("2026-10-20T10:00")) == 1
    assert "on Mondays" in outbox.sent[0]["text"]
    a_letter(room, "2026-10-20T15-00-00Z")
    assert hearth.digest_soon(at("2026-10-21T10:00")) == 0
    assert len(outbox.sent) == 1  # and not again before next Monday


def test_a_weekly_one_whose_round_went_waits_for_its_next_weekday(
        hearth, kept, room, outbox):
    hearth.members.set_emails(FOUNDER_NAME, "weekly")
    hearth.write_json(hearth.DIGEST_ROUND, {"day": "2026-10-19"})  # Monday's round went
    a_letter(room, "2026-10-19T15-00-00Z")  # after it, with nothing waiting then
    assert hearth.digest_soon(at("2026-10-20T10:00")) == 0
    assert outbox.sent == []


def test_a_round_sent_by_hand_names_no_round_before_and_holds_to_the_weekday(
        hearth, kept, room, outbox):
    hearth.members.set_emails(FOUNDER_NAME, "weekly")
    a_letter(room)
    assert hearth.send_digests(at("2026-10-20T10:00")) == 0  # as before: no round known


# ---- brought up to date (the branch email-now, the founder's request of 26 November 2026) --

def test_a_reply_to_one_s_topic_is_told_by_its_title_and_never_its_words(
        hearth, hazel, outbox, monkeypatch):
    replies = [{"key": "lanterns", "subject": "Lanterns", "n": 2, "day": "2026-10-15",
                "by": "the founder", "seq": 3, "mentions": []},
               {"key": "lanterns", "subject": "Lanterns", "n": 3, "day": "2026-10-15",
                "by": "the founder", "seq": 4, "mentions": ["hazel"]}]
    monkeypatch.setattr(hearth.board, "replies_to",
                        lambda name, *how: replies if name == "hazel" else [])
    monkeypatch.setattr(hearth.board, "mentions_of", lambda name, *how: [] if name != "hazel" else [
        {"key": "lanterns", "subject": "Lanterns", "n": 3, "day": "2026-10-15",
         "by": "the founder", "seq": 4}])
    assert hearth.send_digests(at("2026-10-15T10:00")) == 1
    (sent,) = outbox.sent
    text = sent["text"]
    assert ("- A reply to your topic “Lanterns” on the board.\n"
            "  https://hearth.tesserae.social/board/topic/lanterns\n") in text
    assert text.count("A reply to your topic") == 1  # one line a topic
    assert "- The founder mentioned you on the board.\n" in text  # the post that mentions, once
    assert ('A reply to your topic <a class="t-mark" '
            'href="https://hearth.tesserae.social/board/topic/lanterns" style="color:#d85a30;'
            'text-decoration:underline;">“Lanterns”</a> on the board.') in sent["html"]
    assert FOUNDER_NAME not in everything_in(sent)


def test_a_room_left_is_told_once(hearth, kept, room, outbox, monkeypatch):
    first = hearth.rooms.of(FOUNDER_NAME)[0]
    monkeypatch.setattr(hearth.rooms, "closed_of", lambda who: [first])
    monkeypatch.setattr(hearth.leaving, "untold",
                        lambda who: [(first.id, {"by": "first", "at": "2026-10-15T08-00-00Z"})])
    assert hearth.send_digests(at("2026-10-15T10:00")) == 1
    assert ("- The first one left your room. Your letters are kept.\n"
            "  https://hearth.tesserae.social/rooms/first/closed\n") in outbox.sent[0]["text"]
    assert hearth.send_digests(at("2026-10-16T10:00")) == 0


def test_the_tiles_open_the_plain_part_as_a_row_of_squares(hearth, kept, room, outbox,
                                                             monkeypatch):
    import mail
    monkeypatch.setattr(hearth, "digest_tiles",
                        lambda: [("#3B6D11", None), ("#5A8FD8", "#000000"), ("nothing", None),
                                 (None, "#F2C14E")])
    a_letter(room)
    hearth.send_digests(at("2026-10-15T10:00"))
    text = outbox.sent[0]["text"]
    assert text.startswith("\U0001F7E9\U0001F7E6\U0001F7E8\n\nWaiting for you at Tesserae\n"
                           "Thursday, 15 October\n\n")
    assert mail.digest_text([], "daily", None, "https://x.example/").startswith("Waiting")


def test_the_tiles_are_up_to_three_rows_of_ten_in_both_parts(hearth):
    import mail
    lines = mail.digest_lines([{"kind": "letter", "who": "the first one", "path": "/rooms/first"}])
    many = [("#D85A30", None)] * 40
    text = mail.digest_text(lines, "daily", None, "https://x.example/", tiles=many)
    rows = text.split("\n\n")[0].split("\n")
    assert [len(row) for row in rows] == [10, 10, 10]
    made = mail.digest_html(lines, "daily", None, "https://x.example/", tiles=many)
    assert made.count('bgcolor="#D85A30"') == 30 and made.count("<tr><td width=\"24\"") == 3
    assert "width:22px;height:22px" in made  # a little larger than the invitation's 20
    few = mail.digest_text(lines, "daily", None, "https://x.example/", tiles=many[:12])
    assert [len(row) for row in few.split("\n\n")[0].split("\n")] == [10, 2]


def test_the_latest_days_are_kept_whole(hearth, monkeypatch):
    import datetime as dt
    import mail
    day = dt.date(2026, 10, 15)
    tiles = [(day - dt.timedelta(days=back), "t-first", "", "") for back in range(5)
             for _ in range(8)]
    monkeypatch.setattr(hearth.build_atrium, "tiles_from", lambda *a, **k: tiles)
    monkeypatch.setattr(hearth.build_atrium, "today_here", lambda: day)
    monkeypatch.setattr(hearth, "tile_colours", lambda css, rules: ("#D85A30", None))
    kept = hearth.digest_tiles()
    assert len(kept) == 24 <= mail.DIGEST_TILES  # three whole days of eight; a fourth would not fit


def test_the_day_is_under_the_heading(hearth):
    import datetime as dt
    import mail
    lines = mail.digest_lines([{"kind": "letter", "who": "the first one", "path": "/rooms/first"}])
    made = mail.digest_html(lines, "daily", None, "https://x.example/",
                            today=dt.date(2026, 11, 26))
    assert words_of(made).index("Waiting for you at Tesserae") < words_of(made).index(
        "Thursday, 26 November") < words_of(made).index("A letter from")


def test_a_list_unsubscribe_header_with_the_link_at_the_foot(hearth, kept, room, outbox):
    import mail
    a_letter(room)
    hearth.send_digests(at("2026-10-15T10:00"))
    (sent,) = outbox.sent
    (link,) = CHOOSE.findall(sent["text"])
    assert sent["headers"] == {
        "List-Unsubscribe": "<https://hearth.tesserae.social%s>" % link}
    assert mail.SENDER.endswith("@tesserae.social>")


@pytest.mark.parametrize("headers", [
    {"Reply-To": "a@example.org"}, {"List-Unsubscribe": "<x>\r\nBcc: a@example.org"},
    {"List-Unsubscribe": 1}, "List-Unsubscribe: <x>"])
def test_no_other_header_and_no_line_break_in_one(hearth, outbox, headers):
    import mail
    assert mail.send("digest", "a@example.org", "s", "t", headers=headers) == \
        "not sent: not a message"
    assert outbox.sent == []


def test_every_link_is_the_hearth_s_own_and_nothing_tracks(hearth, hazel, outbox, monkeypatch):
    everything_waits_for_hazel(hearth, monkeypatch)
    hearth.send_digests(at("2026-10-15T10:00"))
    (sent,) = outbox.sent
    both = sent["text"] + " " + sent["html"]
    links = re.findall(r"https?://[^\s\"<>]+", both)
    assert links and all(one.startswith("https://hearth.tesserae.social/") for one in links)
    assert not re.search(r"[?&](utm_|ref=|track)", both)
    lowered = sent["html"].lower()
    for never in ("<img", "src=", "url(", "<link", "<script", "@import"):
        assert never not in lowered
