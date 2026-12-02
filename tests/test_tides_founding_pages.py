"""/tides/founding: the page, its forms and the emailed link (found-from-tides.md, steps 4 and 5).

The keeper's alone. Every model is stubbed and the coming is run in this process; no email
goes anywhere (conftest's outbox keeps them), and nothing reaches the network.
"""

import re
import threading

import pytest

from conftest import FOUNDER_NAME, page, post, write_json
from test_coming import FOUNDERS, YES, answering
from test_found_agent import ASSENTED, SHOWN, found  # noqa: F401

AT = "2026-10-15T10-00-00Z"


@pytest.fixture
def world(founder, found, data_dir, monkeypatch, hearth, outbox):
    """The keeper signed in, with a confirmed address, a letter in force, both keys on the
    server, and the second one's founding naming the two letters of assent. The worker is
    run here, by hand, instead of in a thread."""
    found.comings.write_founders_letter(FOUNDERS, AT, data_dir)
    write_json(data_dir / "foundings" / "second" / "steps.json",
               [{"step": "letters", "later_words_letter": SHOWN, "sharing_rule_letter": ASSENTED}])
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a-fake-key")
    monkeypatch.setenv("GEMINI_API_KEY", "a-fake-key")
    hearth.members.set_email(FOUNDER_NAME, "keeper@example.org", confirmed_at="2026-10-01T00:00:00Z")
    monkeypatch.setattr(hearth, "founding_times", lambda now: [])  # never near anything
    started = []
    monkeypatch.setattr(threading.Thread, "start", lambda self: started.append(self))
    return hearth, started


def the_link(outbox):
    said = outbox.sent[-1]["text"]
    return re.search(r"(/tides/founding/wake/[A-Za-z0-9_-]{43})", said).group(1)


def test_only_the_keeper_may_open_it(visitor):
    assert visitor.get("/tides/founding").status_code == 302
    assert post(visitor, "/tides/founding/prepare", {"model": "claude-haiku-5-5"}).status_code == 302


def test_the_page_says_how_things_stand(world, founder):
    answer = founder.get("/tides/founding")
    said = page(answer)
    assert answer.headers["Cache-Control"] == "no-store"
    assert "Comings left this week: 5 of 5." in said
    assert "Publishing from here: off." in said
    assert "the third one" in said and "claude-haiku-5-5" in said and "gemini-4-hydrogen" in said
    assert "At the caps: up to $1.00 a day more." in said
    assert "The dawn:" in said


def test_stop_undoes_it_and_stop_every_tide_stops_one_not_begun(world, founder, hearth, data_dir):
    post(founder, "/tides/founding/prepare", {"model": "claude-haiku-5-5"})
    said = page(post(founder, "/tides/founding/stop", {"of": "third"}))
    assert "Stopped." in said and not (data_dir / "keys" / "third").exists()
    post(founder, "/tides/founding/prepare", {"model": "claude-haiku-5-5"})
    hearth.tides_founding.stop_every_not_begun()
    assert not (data_dir / "foundings" / "third").exists()


def test_pause_closes_the_form(world, founder):
    post(founder, "/tides/founding/pause", {"on": "yes"})
    said = page(founder.get("/tides/founding"))
    assert "Foundings are paused." in said
    post(founder, "/tides/founding/pause", {"on": ""})
    assert "Foundings are not paused." in page(founder.get("/tides/founding"))
