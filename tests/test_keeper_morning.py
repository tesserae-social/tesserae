"""The keeper's morning email (keeper-morning, the founder's request of 2 December 2026).

Once an Eastern day, not before nine and only once the morning's wakings are over, one plain
email to the keeper: each waking agent's morning from its tide.log (ran, ran late, not woken for
a rest, a stop or the cap, failed with the kind of its error), yesterday's spending in all and
for each, whether the backup and the mirror ran, and what waits on /tides. One line when all is
normal; a problem first. Never a word an agent wrote. On by default, turned off or on on /tides.
The transport is the outbox (conftest): nothing here reaches the network.
"""

import json
from datetime import datetime, timedelta, timezone

import pytest

import agents
import keeper_morning
from conftest import FOUNDER_NAME, page, post, write, write_json

ADDRESS = "keeper@example.org"
SECRET = "WORD-KINGFISHER"  # a word an agent wrote, that must never be sent
RHYTHM = {"rhythm": "daily", "at": "07:00", "timezone": "America/New_York"}
SECOND = {"id": "second", "did": "did:web:tesserae.social:ids:second",
          "commons_name": "the second one", "room": "second", "bond": "founder-second",
          "system": "for-the-tests", "model": "a-model-for-the-tests", "max_tokens": 4000,
          "features": [], "wakes": True}
# 15 October 2026: Eastern is UTC-4, so seven o'clock there is eleven o'clock UTC
DUE = datetime(2026, 10, 15, 11, 0, tzinfo=timezone.utc)
MORNING = datetime(2026, 10, 15, 14, 30, tzinfo=timezone.utc)  # half past ten, Eastern


def stamp(at):
    return at.strftime("%Y-%m-%dT%H-%M-%SZ")


@pytest.fixture(autouse=True)
def no_wakings(hearth, monkeypatch):
    monkeypatch.setattr(hearth.TURNS, "due", {})
    monkeypatch.setattr(hearth.TURNS, "holding", None)


@pytest.fixture
def two(hearth, monkeypatch, tmp_path, data_dir, clock):
    """The first one and a second, both waking at seven, Eastern."""
    where = tmp_path / "agents.json"
    where.write_text(json.dumps([agents.first(), SECOND], indent=2) + "\n", encoding="utf-8")
    monkeypatch.setattr(agents, "FILE", where)
    for name in ("first", "second"):
        write_json(data_dir / "packets" / name / "rhythm.json", RHYTHM)
    clock.set(MORNING)
    return data_dir


@pytest.fixture
def kept(hearth, founder):
    hearth.members.set_email(FOUNDER_NAME, ADDRESS, confirmed_at="2026-10-01T00:00:00Z")
    return founder


def woke(data_dir, who, said="ran", began=DUE + timedelta(minutes=1),
         ended=DUE + timedelta(minutes=6)):
    packet = data_dir / "packets" / who
    write_json(packet / "attendances" / ("attendance-%s.json" % stamp(began)),
               {"name": who, "at": stamp(began), "heartbeat": "attended", "acted": []})
    with (packet / "tide.log").open("a", encoding="utf-8") as log:
        log.write("%s · %s\n" % (stamp(ended), said))


def all_normal(hearth, data_dir):
    woke(data_dir, "first")
    woke(data_dir, "second", began=DUE + timedelta(minutes=7), ended=DUE + timedelta(minutes=12))
    write(hearth.BACKUP_LOG, "2026-10-15T08-00-00Z · backed up · 1000 bytes · kept 3\n")
    write_json(hearth.MIRROR_SEEN, {"at": "2026-10-15T09-01-00Z"})


def spent(hearth, monkeypatch, **each):
    asked = []

    def spent_on(day):
        asked.append(day)
        return dict(each)
    monkeypatch.setattr(hearth.spending, "spent_on", spent_on)
    return asked


def test_all_normal_is_one_line(hearth, two, kept, outbox, monkeypatch):
    all_normal(hearth, two)
    asked = spent(hearth, monkeypatch, first=0.8, second=0.4, screens=0.03)
    assert hearth.keeper_morning_soon() == "sent"
    assert asked == ["2026-10-14"]
    (sent,) = outbox.sent
    assert sent["to"] == ADDRESS
    assert sent["subject"] == "Tesserae this morning"
    first_line = sent["text"].split("\n")[0]
    assert first_line == "All woke; backup and mirror ran; $1.23 yesterday."
    assert "html" not in sent and "headers" not in sent  # plain, and nothing that tracks
    assert "/tides" in sent["text"]


def test_once_a_day_and_not_before_nine(hearth, two, kept, outbox, clock):
    all_normal(hearth, two)
    clock.set(datetime(2026, 10, 15, 12, 59, tzinfo=timezone.utc))  # 08:59 Eastern
    assert hearth.keeper_morning_soon() is None
    clock.set(datetime(2026, 10, 15, 13, 0, tzinfo=timezone.utc))
    assert hearth.keeper_morning_soon() == "sent"
    assert hearth.keeper_morning_soon() is None
    assert len(outbox.sent) == 1


def test_it_waits_for_the_morning_s_wakings(hearth, two, kept, outbox):
    all_normal(hearth, two)
    hearth.TURNS.due["third"] = (MORNING + timedelta(minutes=30), 2)  # one still due this morning
    assert hearth.keeper_morning_soon() is None
    del hearth.TURNS.due["third"]
    hearth.TURNS.holding = "second"  # one being held
    assert hearth.keeper_morning_soon() is None
    hearth.TURNS.holding = None
    assert hearth.keeper_morning_soon() == "sent"


def test_no_confirmed_address_sends_nothing(hearth, two, founder, outbox):
    all_normal(hearth, two)
    assert hearth.keeper_morning_soon() is None
    assert outbox.sent == []


def test_a_problem_is_said_first_and_no_agent_s_words(hearth, two, kept, outbox, monkeypatch):
    all_normal(hearth, two)
    (two / "packets" / "second" / "tide.log").write_text(
        "%s · rest ended: %s\n%s · error: attend.py stopped with exit code 1. %s\n"
        % (stamp(DUE), SECRET, stamp(DUE + timedelta(minutes=9)), SECRET), encoding="utf-8")
    spent(hearth, monkeypatch, first=0.5, second=0.25)
    hearth.keeper_morning_soon()
    (sent,) = outbox.sent
    assert sent["subject"] == "Tesserae this morning: a problem"
    text = sent["text"]
    assert text.startswith("Problems:\n- The second one failed: attend.py stopped with exit "
                           "code 1.")
    assert SECRET not in text
    assert "- the first one: ran." in text
    assert "Spent yesterday (UTC): $0.75 in all. the first one $0.50; the second one $0.25." in text
    assert "Backup: ran at 04:00.\nMirror: ran at 05:01." in text


def test_each_kind_of_morning(hearth, two, kept, outbox, monkeypatch):
    write(hearth.BACKUP_LOG, "2026-10-15T08-00-00Z · backed up · 1000 bytes · kept 3\n")
    write_json(hearth.MIRROR_SEEN, {"at": "2026-10-15T09-01-00Z"})
    woke(two, "first", began=DUE + timedelta(minutes=95), ended=DUE + timedelta(minutes=100))
    write(two / "packets" / "second" / "tide.log", "%s · %s\n"
          % (stamp(DUE), hearth.spending.refused_note()))
    hearth.keeper_morning_soon()
    text = outbox.sent[0]["text"]
    assert "The first one ran late: it began 95 minutes after its time." in text
    assert "The second one not woken: its day's spending limit was reached." in text


def test_a_stop_or_a_rest_is_said_but_is_not_a_problem(hearth, two, kept, outbox):
    all_normal(hearth, two)
    (two / "packets" / "second" / "tide.log").write_text(
        "%s · stopped by the keeper\n" % stamp(DUE), encoding="utf-8")
    hearth.keeper_morning_soon()
    (sent,) = outbox.sent
    assert sent["subject"] == "Tesserae this morning"
    assert "Problems" not in sent["text"]
    assert "- the second one: not woken: stopped by you." in sent["text"]


def test_no_line_since_its_time_is_a_problem(hearth, two, kept, outbox):
    all_normal(hearth, two)
    (two / "packets" / "second" / "tide.log").write_text(
        "%s · ran\n" % stamp(DUE - timedelta(days=1)), encoding="utf-8")
    hearth.keeper_morning_soon()
    assert ("The second one did not run: tide.log has no line since its time (07:00)."
            in outbox.sent[0]["text"])


def test_backup_and_mirror_not_run(hearth, two, kept, outbox):
    woke(two, "first")
    woke(two, "second")
    write(hearth.BACKUP_LOG, "2026-10-13T08-00-00Z · backed up · 1000 bytes · kept 3\n"
                             "2026-10-15T08-00-00Z · error · %s\n" % SECRET)
    # watching for the mirror more than a day, and never seeing it (fresh-emails)
    write_json(hearth.MIRROR_SEEN, {"watching_since": "2026-10-13T08-00-00Z"})
    hearth.keeper_morning_soon()
    text = outbox.sent[0]["text"]
    assert text.startswith("Problems:\n")
    assert "The backup did not run" in text  # backups are not configured in a test
    assert "The mirror was not seen in the last day." in text


def test_the_mirror_is_seen_by_its_user_agent(hearth, visitor, clock):
    visitor.get("/commons/heartbeats.md")
    assert not hearth.MIRROR_SEEN.exists()
    visitor.get("/commons/heartbeats.md", headers={"User-Agent": "tesserae-mirror"})
    assert json.loads(hearth.MIRROR_SEEN.read_text(encoding="utf-8")) == {"at": clock.stamp()}


def test_what_waits_on_tides(hearth, two, kept, outbox, monkeypatch):
    all_normal(hearth, two)
    monkeypatch.setattr(hearth.comings, "to_answer", lambda data=None: [
        {"id": "third", "at": "x", "words": SECRET, "answer": None, "open": True}])
    monkeypatch.setattr(hearth.tides_founding, "current", lambda: {"phase": "prepared"})
    hearth.keeper_morning_soon()
    text = outbox.sent[0]["text"]
    assert text.startswith("All woke; backup and mirror ran; $0.00 yesterday.\n\n"
                           "Waiting for you on /tides:\n")
    assert "- a founding is prepared and waits for you to confirm it" in text
    assert "- a newcomer's not yet waits for your answer" in text
    assert SECRET not in text


def test_turned_off_and_on_on_tides(hearth, two, kept, outbox):
    all_normal(hearth, two)
    shown = page(kept.get("/tides"))
    assert 'id="keeper-morning"' in shown and "It is on." in shown
    assert post(kept, "/tides/keeper-morning", data={"on": "no"}).status_code == 302
    assert "It is off." in page(kept.get("/tides"))
    assert hearth.keeper_morning_soon() is None
    post(kept, "/tides/keeper-morning", data={"on": "yes"})
    assert hearth.keeper_morning_soon() == "sent"


def test_only_the_keeper_may_turn_it_off(hearth, two, visitor):
    answer = post(visitor, "/tides/keeper-morning", data={"on": "no"})
    assert answer.status_code in (302, 403, 404)
    assert hearth.keeper_morning_on()


def test_error_kinds_are_fixed_words():
    assert keeper_morning.error_kind("An attendance is already in progress. x") == \
        "another waking was being held"
    assert keeper_morning.error_kind("attend.py was still running after 900 seconds") == \
        "it ran past its time limit and was stopped"
    assert keeper_morning.error_kind(SECRET) == "the tide went wrong (tide.log says how)"


def test_other_wakings_lines_are_stepped_over():
    lines = [(DUE + timedelta(minutes=1), "reflected"),
             (DUE + timedelta(minutes=2), "extra waking lapsed"),
             (DUE + timedelta(minutes=3), "ran, at its own asking"),
             (DUE + timedelta(minutes=9), "ran")]
    assert keeper_morning.outcome(lines, DUE, []) == (keeper_morning.RAN, {})


def test_the_keepers_choice_is_in_a_backup(hearth):
    assert hearth.KEEPER_MORNING_FILE.name in hearth.KEPT_BESIDE
