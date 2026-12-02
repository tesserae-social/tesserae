"""Founding a new agent from /tides: the worker (tides_founding.py; found-from-tides.md, step 4).

Every model is stubbed, the coming is run in this process instead of a subprocess, and
nothing reaches the network. Publishing is off, as it is built: a founding stops after its
packet. One test turns it on, with the backup and the address stubbed, to see the rest run.
"""

import json
import sys
from datetime import datetime, timedelta, timezone

import pytest

import agents
from conftest import block, blocks, write, write_json
from test_coming import FOUNDERS, YES, answering
from test_found_agent import ASSENTED, SHOWN, first_ones, found  # noqa: F401

AT = "2026-10-15T10-00-00Z"
NO = blocks(block("COMING", "no\nkeep\nA FAKE NO, FOR THE TESTS."))
NOT_YET = blocks(block("COMING", "not yet\nkeep\nA FAKE NOT YET, FOR THE TESTS."))


@pytest.fixture
def tf(found, data_dir, monkeypatch):
    """tides_founding, over this test's found_agent, with a letter in force, both keys on the
    server, and the second one's founding naming the two letters of assent."""
    sys.modules.pop("tides_founding", None)
    import tides_founding as module
    found.comings.write_founders_letter(FOUNDERS, AT, data_dir)
    write_json(data_dir / "foundings" / "second" / "steps.json",
               [{"step": "letters", "later_words_letter": SHOWN, "sharing_rule_letter": ASSENTED}])
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a-fake-key")
    monkeypatch.setenv("GEMINI_API_KEY", "a-fake-key")
    monkeypatch.setattr(module, "HOOKS", {"attend_lock": None, "backup": None, "tell": None})
    yield module
    sys.modules.pop("tides_founding", None)


def in_process(found):
    """The coming, run here as the shell runs it."""
    def runner(agent_id, digest):
        try:
            found.run(agent_id, "coming", expect=digest)
        except found.NotYet as said:
            return "Not yet: %s" % said, True
        except found.Refused as said:
            return "Refused: %s" % said, True
        return "Done: coming", True
    return runner


def to_the_link(tf, **how):
    held = tf.prepare("claude-haiku-5-5", **how)
    tf.confirm(held["id"], held["id"])
    tf.wake(held["id"], start=False)
    return held["id"]


# ---- prepare, confirm, Stop --------------------------------------------------------------

def test_prepare_makes_the_plan_keys_and_letters_and_asks_no_model(tf, found, data_dir):
    before = first_ones(data_dir)
    held = tf.prepare("claude-haiku-5-5")
    assert (held["id"], held["name"], held["phase"]) == ("third", "the third one", "prepared")
    assert [one["step"] for one in found.steps_done("third")] == ["plan", "keys", "letters"]
    plan = found.read_json(data_dir / "foundings" / "third" / "plan.json")["entry"]
    assert (plan["model"], plan["max_tokens"], plan["commons_name"]) == (
        "claude-haiku-5-5", 8000, "the third one")
    assert "provider" not in plan  # Anthropic's, said as an entry says it
    shown = tf.shown("third")
    assert FOUNDERS in shown["founders_letter"] and shown["words"] > 1000
    assert "# The state of the commons" in shown["commons"]
    assert tf.begun_in_week(datetime.now(timezone.utc)) == 0  # preparing counts nothing
    assert "A founding is under way." in tf.closed(datetime.now(timezone.utc))
    assert first_ones(data_dir) == before


def test_a_model_not_foundable_or_with_no_key_is_refused(tf, monkeypatch):
    with pytest.raises(tf.Refused, match="not one a new agent"):
        tf.prepare("gemini-4-neon")
    monkeypatch.delenv("GEMINI_API_KEY")
    assert next(one for one in tf.models_shown()
                if one["model"] == "gemini-4-hydrogen")["why_not"].startswith("no key")
    with pytest.raises(tf.Refused, match="no key"):
        tf.prepare("gemini-4-hydrogen")


def test_stop_undoes_everything_and_the_id_may_be_used_again(tf, found, data_dir):
    tf.prepare("claude-haiku-5-5")
    tf.stop("third")
    assert not (data_dir / "keys" / "third").exists()
    assert not (data_dir / "foundings" / "third").exists()
    assert tf.next_id() == ("third", "the third one")


def test_the_id_must_be_typed_and_what_it_reads_must_not_change(tf, data_dir):
    tf.prepare("claude-haiku-5-5")
    with pytest.raises(tf.Refused, match="Type the id"):
        tf.confirm("third", "fourth")
    (data_dir / "foundings" / "third" / "letters" / "from-the-founder.md").write_text(
        "changed\n", encoding="utf-8")
    with pytest.raises(tf.Refused):
        tf.confirm("third", "third")


def test_a_reason_must_be_one_plain_line(tf):
    with pytest.raises(tf.Refused, match="middot"):
        tf.prepare("claude-haiku-5-5", reason="one · two")


def test_five_comings_in_seven_days_close_the_form(tf):
    now = datetime.now(timezone.utc)
    for n in range(5):
        tf.write_begun("other-%d" % n, "claude-haiku-5-5", now - timedelta(days=n))
    assert "Five comings have been begun in the last seven days." in tf.closed(now)
    assert tf.left_this_week(now + timedelta(days=3)) == 1  # the oldest is seven days old then


def test_paused_and_near_a_waking_close_the_form(tf):
    now = datetime.now(timezone.utc)
    tf.set_paused(True)
    assert "Foundings are paused." in tf.closed(now)
    tf.set_paused(False)
    assert tf.closed(now, near=[("The next waking", now + timedelta(minutes=20))]) == [
        "The next waking is within 30 minutes."]


# ---- the coming, and what follows -------------------------------------------------------

def test_a_yes_goes_on_to_the_packet_and_stops_there_while_publishing_is_off(
        tf, found, data_dir, monkeypatch):
    agent_id = to_the_link(tf)
    answering(found, monkeypatch, YES)
    tf.work(agent_id, runner=in_process(found))
    held = tf.job(agent_id)
    assert held["phase"] == "packet-made" and held["said"] == ["yes"]
    assert [one["step"] for one in found.steps_done(agent_id)] == [
        "plan", "keys", "letters", "coming", "packet"]
    assert not (data_dir / "foundings" / agent_id / "publish").exists()
    assert not agents.published_file().exists()
    assert tf.begun_in_week(datetime.now(timezone.utc)) == 1


def test_a_no_is_abandoned_its_keys_destroyed_and_its_id_never_used_again(
        tf, found, data_dir, monkeypatch):
    agent_id = to_the_link(tf)
    answering(found, monkeypatch, NO)
    tf.work(agent_id, runner=in_process(found))
    held = tf.job(agent_id)
    assert held["phase"] == "declined" and held["kept"] is True
    assert not (data_dir / "keys" / agent_id).exists()
    assert tf.next_id()[0] == "fourth"
    assert tf.begun_in_week(datetime.now(timezone.utc)) == 1  # a no counts


def test_a_not_yet_waits_and_may_be_asked_again_after_seven_days(tf, found, monkeypatch):
    agent_id = to_the_link(tf)
    answering(found, monkeypatch, NOT_YET)
    tf.work(agent_id, runner=in_process(found))
    assert tf.job(agent_id)["phase"] == "not-yet"
    now = datetime.now(timezone.utc)
    ok, why = tf.may_ask_again(agent_id, now)
    assert not ok and why.startswith("Not before")
    assert tf.may_ask_again(agent_id, now + timedelta(days=8)) == (True, None)
    # at most twice more within a year
    for days in (8, 16):
        tf.write_begun(agent_id, "claude-haiku-5-5", now + timedelta(days=days))
    assert tf.may_ask_again(agent_id, now + timedelta(days=30))[0] is False


def test_an_error_keeps_nothing_and_counts(tf, found):
    agent_id = to_the_link(tf)
    tf.work(agent_id, runner=lambda agent_id, digest: ("Refused: the coming waking failed", True))
    held = tf.job(agent_id)
    assert held["phase"] == "error" and "failed" in held["error"]
    assert tf.begun_in_week(datetime.now(timezone.utc)) == 1
    tf.let_go(agent_id)
    assert not (found.DATA / "keys" / agent_id).exists()


def test_a_restart_during_the_coming_is_an_error_counted(tf, found):
    agent_id = to_the_link(tf)
    held = tf.job(agent_id)
    tf.write_begun(agent_id, held["model"], datetime.now(timezone.utc))
    held.update(phase="coming", before=0)
    tf.save(agent_id, held)
    tf.resume()
    held = tf.job(agent_id)
    assert held["phase"] == "error" and "restarted" in held["error"]


def test_the_coming_refuses_a_reading_that_is_not_the_one_shown(tf, found, monkeypatch):
    agent_id = to_the_link(tf)
    answering(found, monkeypatch, YES)
    with pytest.raises(found.Refused, match="not the one the founder was shown"):
        found.run(agent_id, "coming", expect="0" * 64)
    assert not any(one["step"] == "coming" for one in found.steps_done(agent_id))


def test_with_publishing_on_it_is_published_and_finished_and_its_reason_kept(
        tf, found, data_dir, monkeypatch):
    monkeypatch.setattr(found, "PUBLISH_BY_MIRROR", True)
    monkeypatch.setattr(tf, "HOOKS", {"attend_lock": None, "backup": lambda: True, "tell": None})
    agent_id = to_the_link(tf, reason="people are waiting at every door")
    answering(found, monkeypatch, YES)
    identity = lambda one: (data_dir / "foundings" / one / "publish" / "ids" / one
                            / "did.json").read_bytes()
    monkeypatch.setattr(found, "identity_at_address", identity)
    tf.work(agent_id, runner=in_process(found))
    held = tf.job(agent_id)
    assert held["phase"] == "founded"
    assert agents.by_id(agent_id)["commons_name"] == "the third one"
    ledger = (data_dir / "commons" / "ledger.md").read_text(encoding="utf-8")
    assert "the third one was founded from /tides: people are waiting at every door" in ledger
