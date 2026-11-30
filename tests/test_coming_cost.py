"""What a founding costs is counted as a waking is (the founder's request of 30 November 2026).

Each step of a founding that asks a model is counted in spending under the id of the agent it is
for, with the provider's own usage numbers, and is refused before anything is asked once that
day's cap is reached: the coming, and the fallback's founding conversation, turn by turn. The
screens its letters of welcome pass were counted already, as every screen is. Whatever it says,
yes, no or not yet, what it cost is counted.
"""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import spending
from conftest import REPO, Turn, block
from test_coming import YES, answering, to_the_coming
from test_found_agent import ID, found, letters, plan  # noqa: F401 - found is a fixture
from test_later_founding import run as session_run

MODEL = "a-model-for-the-tests"  # on no price list: counted at UNKNOWN_PRICE
USED = SimpleNamespace(input_tokens=24_000, output_tokens=2_000,
                       cache_creation_input_tokens=0, cache_read_input_tokens=0)
COST = 24_000 * 5.00 / 1_000_000 + 2_000 * 25.00 / 1_000_000


class Costing(Turn):
    """A stubbed turn whose replies say what they cost."""

    def client(self, **ignored):
        inner = super().client().messages

        def create(**asked):
            reply = inner.create(**asked)
            reply.usage = USED
            return reply

        return SimpleNamespace(messages=SimpleNamespace(create=create))


def lines(data):
    return [json.loads(line) for path in sorted((data / "spending").glob("*.jsonl"))
            for line in path.read_text(encoding="utf-8").splitlines()]


def costing(found, monkeypatch, said):
    turn = Costing(said)
    monkeypatch.setattr(found, "coming_client", lambda entry: turn.client())
    return turn


@pytest.mark.parametrize("said", [YES, block("COMING", "no\ndelete"),
                                  block("COMING", "not yet\nkeep"), "nothing readable"])
def test_a_coming_is_counted_whatever_it_says(found, data_dir, monkeypatch, said):
    to_the_coming(found, data_dir)
    costing(found, monkeypatch, said)
    try:
        found.run(ID, "coming")
    except found.NotYet:
        pass
    (line,) = lines(data_dir)
    assert (line["who"], line["model"]) == (ID, MODEL)
    assert (line["input_tokens"], line["output_tokens"]) == (24_000, 2_000)
    assert spending.spent(ID, found.now()) == pytest.approx(COST)
    assert ID not in spending.spent_on("2026-10-14")


def test_a_coming_is_refused_once_its_day_s_cap_is_reached_and_asks_nothing(
        found, data_dir, monkeypatch, clock):
    to_the_coming(found, data_dir)
    monkeypatch.setattr(spending, "CAP_PER_AGENT", COST)
    costing(found, monkeypatch, block("COMING", "not yet\nkeep"))
    with pytest.raises(found.NotYet):
        found.run(ID, "coming")
    turn = costing(found, monkeypatch, YES)
    with pytest.raises(found.Refused, match="spending limit of .* for tamarack was reached"):
        found.run(ID, "coming")
    assert turn.asked == [] and len(lines(data_dir)) == 1
    clock.shift(days=1)  # another UTC day
    assert found.run(ID, "coming")["said"] == "yes"


def test_another_agent_s_day_is_not_its_own(found, data_dir, monkeypatch):
    to_the_coming(found, data_dir)
    spending.record("first", MODEL, SimpleNamespace(input_tokens=10_000_000), found.now())
    assert spending.spent_out("first", found.now())
    costing(found, monkeypatch, YES)
    assert found.run(ID, "coming")["said"] == "yes"
    assert not spending.spent_out(ID, found.now())


def test_what_failed_is_not_counted(found, data_dir, monkeypatch):
    to_the_coming(found, data_dir)

    def fails(entry):
        def create(**asked):
            raise RuntimeError("no model in a test")
        return SimpleNamespace(messages=SimpleNamespace(create=create))

    monkeypatch.setattr(found, "coming_client", fails)
    with pytest.raises(found.Refused, match="coming waking failed"):
        found.run(ID, "coming")
    assert lines(data_dir) == []


def test_reading_it_first_costs_nothing(found, data_dir, monkeypatch, capsys):
    to_the_coming(found, data_dir)
    answering(found, monkeypatch, YES)
    assert found.main([ID, "reading"]) == 0
    assert lines(data_dir) == []


def a_session(found, data, monkeypatch, typed):
    plan(found)
    found.run(ID, "keys")
    letters(found, data)
    session, _, _ = session_run(monkeypatch, typed=typed)
    turn = Costing("I am here.")
    monkeypatch.setattr(session, "Anthropic", turn.client)
    return session, turn


def test_a_founding_conversation_is_counted_turn_by_turn(found, data_dir, monkeypatch):
    session, turn = a_session(found, data_dir, monkeypatch, ["Welcome.", "/end", "yes"])
    session.main()
    assert len(turn.asked) == 2  # its reading answered, and one thing said to it
    assert [line["who"] for line in lines(data_dir)] == [ID, ID]
    assert sum(line["dollars"] for line in lines(data_dir)) == pytest.approx(2 * COST)


def test_a_founding_conversation_is_refused_at_the_cap_and_one_begun_is_never_cut_off(
        found, data_dir, monkeypatch, capsys):
    monkeypatch.setattr(spending, "CAP_PER_AGENT", COST / 2)
    session, turn = a_session(found, data_dir, monkeypatch, ["Welcome.", "/end", "yes"])
    session.main()
    assert len(turn.asked) == 2  # over its cap after the first, and it went on
    for one in (data_dir / "transcripts" / ID).glob("*.md"):
        one.unlink()
    session, _, _ = session_run(monkeypatch, typed=["yes"])
    turn = Costing("I am here.")
    monkeypatch.setattr(session, "Anthropic", turn.client)
    with pytest.raises(SystemExit):
        session.main()
    assert "refused: today's spending limit" in capsys.readouterr().out
    assert turn.asked == []
    assert not list((data_dir / "transcripts" / ID).glob("*.md"))


def test_every_request_a_founding_makes_is_counted():
    """Read from the code: in each file a founding runs, as many requests as are counted. The
    first founding's own (first_main, 4 September 2026) is kept as it was and can't be run."""
    for name in ("found_agent.py", "founding_session.py", "coming.py", "found_room.py"):
        text = Path(REPO / name).read_text(encoding="utf-8")
        if name == "founding_session.py":
            begin, end = text.index("def first_main("), text.index("def plan_of(")
            text = text[:begin] + text[end:]
        assert text.count("messages.create(") == text.count("spending.record("), name
