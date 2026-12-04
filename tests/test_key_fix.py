"""key-fix (the founder's request of 4 December 2026): a daily waking builds its model's
client with the key from its environment, whatever its last waking did on the board.

On 3 and 4 December both agents' daily wakings were refused (Anthropic 401, Gemini
ClientError) because attend.main, saying what became of its last waking's board post
or take-down, put the post's topic into the name that held the API key. The key is
now api_key, and the topic is topic. Each test here fails on 2433ef5's attend.py.

The keys are fake values; no client here reaches a model.
"""

import json
import sys

import pytest

import gemini
from conftest import FakeGoogle, Turn, load
from test_any_agent_wakes import FAKE_SYSTEM, a_first_one_s_world, a_second_agent
from test_gemini import GEMINI_SECOND, registry_of

ANTHROPIC_KEY = "fake-anthropic-key-for-key-fix"
GEMINI_KEY = "fake-gemini-key-for-key-fix"

POSTED = {"board_posts": [{"words": "A post.", "where": "place/7"}]}
TAKEN = {"board_taken": "place/3"}
BOTH = {**POSTED, **TAKEN}
LAST_WAKINGS = pytest.mark.parametrize("last", [POSTED, TAKEN, BOTH],
                                       ids=["posted", "took-down", "both"])


def with_last_waking(packet_dir, last):
    """Add what its newest attendance did on the board, as a waking would have kept it."""
    newest = sorted((packet_dir / "attendances").glob("*.json"))[-1]
    record = json.loads(newest.read_text(encoding="utf-8"))
    newest.write_text(json.dumps({**record, **last}), encoding="utf-8")


def told_of_board(shown, last):
    """Its reading says what became of the post, so the lines that misnamed the key ran."""
    if "board_posts" in last:
        assert "as post 7" in shown and "topic place" in shown
    if "board_taken" in last:
        assert "took your post 3 in topic place down" in shown


# ---- an agent on Anthropic's model (the first one) ---------------------------

@LAST_WAKINGS
def test_anthropic_waking_after_the_board_uses_its_own_key(attend, clock, monkeypatch, data_dir,
                                                            last):
    assert attend.BOARD
    monkeypatch.setenv("ANTHROPIC_API_KEY", ANTHROPIC_KEY)
    keys = []

    def wake():
        turn = Turn("")

        def client(api_key=None, **rest):
            keys.append(api_key)
            return turn.client()

        monkeypatch.setattr(attend, "Anthropic", client)
        monkeypatch.setattr(sys, "argv", ["attend.py", "--tide"])
        attend.main()
        clock.shift(minutes=5)
        return turn

    wake()
    with_last_waking(data_dir / "packets" / "first", last)
    turn = wake()
    assert keys == [ANTHROPIC_KEY, ANTHROPIC_KEY]
    told_of_board(turn.shown, last)


# ---- an agent on Gemini ------------------------------------------------------

@pytest.fixture
def on_gemini_with_board(env, clock, monkeypatch, tmp_path, data_dir, room, packet):
    """A second agent on Gemini with the board switched on, as the hearth would start it."""
    registry_of(monkeypatch, tmp_path,
                {**GEMINI_SECOND, "features": [*GEMINI_SECOND["features"], "board"]})
    a_first_one_s_world(data_dir, room, packet)
    a_second_agent(data_dir)
    monkeypatch.setenv("TESSERAE_AGENT", "second")
    monkeypatch.setenv("GEMINI_API_KEY", GEMINI_KEY)
    module = load("attend")
    clock.pin(module, monkeypatch)
    monkeypatch.setattr(module, "SYSTEM", FAKE_SYSTEM)
    yield module
    sys.modules.pop("attend", None)


@LAST_WAKINGS
def test_gemini_waking_after_the_board_uses_its_own_key(on_gemini_with_board, clock, monkeypatch,
                                                         data_dir, last):
    attend = on_gemini_with_board
    assert attend.BOARD and attend.PROVIDER == gemini.GEMINI
    monkeypatch.setattr(attend, "Anthropic", None)  # Anthropic's client is never made for it
    monkeypatch.setattr(sys, "argv", ["attend.py", "--tide"])

    first = FakeGoogle(FakeGoogle.said("<<HEARTBEAT>>\nhere\n<<END>>"))
    monkeypatch.setattr(gemini, "sdk_client", first)
    attend.main()
    assert first.key == GEMINI_KEY
    clock.shift(minutes=5)

    with_last_waking(data_dir / "packets" / "second", last)
    second = FakeGoogle(FakeGoogle.said("<<HEARTBEAT>>\nhere again\n<<END>>"))
    monkeypatch.setattr(gemini, "sdk_client", second)
    attend.main()
    assert second.key == GEMINI_KEY
    shown = "\n".join(part.text for part in second.asked[0]["contents"][0].parts if part.text)
    told_of_board(shown, last)
