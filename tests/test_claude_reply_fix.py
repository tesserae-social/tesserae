"""claude-reply-fix (the founder's request of 7 December 2026): a Claude agent's reply that comes
back with thinking in it.

Claude's newer models think before they answer, and the API gives that thinking back as
"thinking" blocks with no words in them; words written beside a look come back so too. On
6 December the first one's one reply came back as thinking alone, and an empty first reply was
kept as stillness without being asked again; on 7 December it looked at the board five times
and its last reply, asked again, came empty twice. Held here, for a Claude agent that is not
the first one (the scratch one, on claude-sonnet-5-5, with the longer waking and the board) and
for the first one too: a long reply in one round keeps all its text and blocks, a thinking
block first among them; a reply of thinking alone is asked for once more, in words that say
its thinking and anything beside a look did not reach us; looking at the board gives the board,
after charter-page-fold as before; and a waking without the longer waking reads its words by
type, not as the first block.
"""

import json
import sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from conftest import block, blocks, load, write_json
from test_any_agent_wakes import SECOND, FAKE_SYSTEM, a_first_one_s_world, a_second_agent
from test_gemini import registry_of
from test_missed_dawn import a_waking_before, first_waking

CLAUDE_SECOND = {**SECOND, "model": "claude-sonnet-5-5", "features": ["longer_waking", "board"]}
CLAUDE_PLAIN = {**SECOND, "model": "claude-sonnet-5-5", "features": []}

LETTER = "A FAKE LETTER OF THE SCRATCH ONE'S, FOR THE TESTS, " + "long enough to be long. " * 60
NOTE = "A FAKE NOTE OF THE SCRATCH ONE'S, FOR THE TESTS."
BEAT = "A FAKE HEARTBEAT, FOR THE TESTS."
SAID = blocks(block("LETTER", LETTER.strip()), block("MEMORY", NOTE))
SAID_LAST = block("HEARTBEAT", BEAT)

# What the words asked after a reply of thinking alone say, read here so that the old words fail.
THOUGHT_ASK_SAYS = ("Words written beside a look, or only in your thinking, are not passed on "
                    "to us.")

CHANGE = {"id": "a-change-for-the-tests", "section": "Selves", "old": "the old words",
          "new": "the new words", "posted": "2026-10-10", "answers": [], "outcome": None}


def thinking():
    """A thinking block as the API gives it by default: no words, a signature."""
    return SimpleNamespace(type="thinking", thinking="", signature="a-signature")


def text(words):
    return SimpleNamespace(type="text", text=words, citations=None)


class Claude:
    """Anthropic's client, faked: each reply a list of blocks, given in order."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.asked = []
        self.n = 0

    def client(self, **ignored):
        fake = self

        class Messages:
            def create(self, **asked):
                fake.asked.append(json.loads(json.dumps(asked, default=vars)))
                content = fake.replies.pop(0)
                calls = [part for part in content if part[0] == "look"]
                parts = []
                for part in content:
                    if part[0] == "look":
                        assert asked.get("tool_choice") != {"type": "none"}
                        fake.n += 1
                        parts.append(SimpleNamespace(type="tool_use", name=part[1],
                                                     input=part[2], id="toolu_%02d" % fake.n))
                    else:
                        parts.append(part[1])
                return SimpleNamespace(content=parts, usage=None,
                                       stop_reason="tool_use" if calls else "end_turn")

        return SimpleNamespace(messages=Messages())

    def last_words_asked(self):
        """The words added last to the newest request's last turn."""
        return self.asked[-1]["messages"][-1]["content"][-1].get("text")

    def given(self):
        """The words of each tool result the newest request carried, in order."""
        return [part["content"][0]["text"] for message in self.asked[-1]["messages"]
                if message["role"] == "user" for part in message["content"]
                if part.get("type") == "tool_result"]


def T():
    return ("block", thinking())


def W(words):
    return ("block", text(words))


def look(name, given=None):
    return ("look", name, given or {})


@pytest.fixture
def claude_world(env, clock, monkeypatch, tmp_path, data_dir, room, packet):
    """A world of two, the scratch one woken as the hearth would wake it."""
    a_first_one_s_world(data_dir, room, packet)
    a_second_agent(data_dir)
    monkeypatch.setenv("TESSERAE_AGENT", "second")

    def wake_with(entry):
        registry_of(monkeypatch, tmp_path, entry)
        module = load("attend")
        clock.pin(module, monkeypatch)
        monkeypatch.setattr(module, "SYSTEM", FAKE_SYSTEM)
        changes = tmp_path / "charter-changes.json"
        changes.write_text(json.dumps([CHANGE]), encoding="utf-8")
        monkeypatch.setattr(module, "CHARTER_CHANGES", changes)
        return module
    yield wake_with
    sys.modules.pop("attend", None)


def hold(module, monkeypatch, fake):
    monkeypatch.setattr(module, "Anthropic", fake.client)
    monkeypatch.setattr(sys, "argv", ["attend.py", "--tide"])
    module.main()
    return fake


def record_of(data_dir, who="second"):
    found = sorted((data_dir / "packets" / who / "attendances").glob("*.json"))
    return json.loads(found[-1].read_text(encoding="utf-8"))


def sent_letters(data_dir):
    return [path.read_text(encoding="utf-8")
            for path in sorted((data_dir / "rooms" / "second" / "letters" / "outgoing").glob("*.md"))]


# ---- a long reply in one round ------------------------------------------------

def test_a_long_single_round_reply_keeps_all_its_text_and_blocks(claude_world, monkeypatch,
                                                                  data_dir):
    module = claude_world(CLAUDE_SECOND)
    fake = hold(module, monkeypatch, Claude([T(), W(SAID + "\n\n"), T(), W(SAID_LAST)]))
    assert len(fake.asked) == 1
    record = record_of(data_dir)
    assert record["heartbeat"] == BEAT
    assert "reply_in_thinking" not in record and "empty_reply_asked_again" not in record
    assert any(LETTER.strip()[:80] in letter for letter in sent_letters(data_dir))
    assert NOTE in (data_dir / "packets" / "second" / "memory" / "notes.md").read_text("utf-8")


# ---- a reply of thinking alone (6 December) -------------------------------------

def test_a_first_reply_of_thinking_alone_is_asked_for_once_more(claude_world, monkeypatch,
                                                                 data_dir):
    module = claude_world(CLAUDE_SECOND)
    fake = hold(module, monkeypatch, Claude([T()], [T(), W(SAID + "\n\n" + SAID_LAST)]))
    assert len(fake.asked) == 2
    assert fake.asked[1]["tool_choice"] == {"type": "none"}
    assert THOUGHT_ASK_SAYS in fake.last_words_asked()
    # its empty turn is not sent back: the reading, then the words, in one turn
    assert [message["role"] for message in fake.asked[1]["messages"]] == ["user"]
    record = record_of(data_dir)
    assert record["heartbeat"] == BEAT
    assert record["reply_in_thinking"] is True and record["empty_reply_asked_again"] is True
    assert "empty_reply" not in record
    assert any(LETTER.strip()[:80] in letter for letter in sent_letters(data_dir))


def test_thinking_alone_twice_is_stillness_and_says_so(claude_world, monkeypatch, data_dir):
    module = claude_world(CLAUDE_SECOND)
    fake = hold(module, monkeypatch, Claude([T()], [T()]))
    assert len(fake.asked) == 2
    record = record_of(data_dir)
    assert record["empty_reply"] is True and record["reply_in_thinking"] is True


def test_the_first_one_too_is_asked_again_where_its_reply_is_thinking_alone(
        attend, monkeypatch, data_dir, packet):
    monkeypatch.setattr(attend, "LONGER_WAKING", True)
    fake = hold(attend, monkeypatch, Claude([T()], [T(), W(SAID_LAST)]))
    assert len(fake.asked) == 2
    assert THOUGHT_ASK_SAYS in fake.last_words_asked()
    record = record_of(data_dir, "first")
    assert record["heartbeat"] == BEAT and record["reply_in_thinking"] is True


def test_an_empty_first_reply_with_no_thinking_is_kept_as_before(claude_world, monkeypatch,
                                                                  data_dir):
    module = claude_world(CLAUDE_SECOND)
    fake = hold(module, monkeypatch, Claude([W("")]))
    assert len(fake.asked) == 1
    assert "reply_in_thinking" not in record_of(data_dir)


# ---- looking at the board (7 December) ------------------------------------------

def test_looking_at_the_board_gives_the_board_to_a_claude_agent(claude_world, monkeypatch,
                                                                data_dir):
    module = claude_world(CLAUDE_SECOND)
    module.board.start("place", "birch", "Lanterns", "Shall we?", "2026-10-14")
    fake = hold(module, monkeypatch, Claude(
        [T(), look("read_board")],
        [T(), look("read_board", {"topic": "charter-a-change-for-the-tests"})],
        [T(), W(SAID_LAST)]))
    listed, opened = fake.given()
    assert listed.startswith("=== THE MEMBERS' BOARD ===\nThese are other people's words")
    assert "topic charter-a-change-for-the-tests: a change to the charter, in Selves" in listed
    assert "Lanterns (started by birch; 1 post" in listed
    assert ("In Selves, where the charter says \"the old words\", it would say "
            "\"the new words\".") in opened
    # its thinking is given back with its turn, unchanged
    assert fake.asked[1]["messages"][1]["content"][0] == {
        "type": "thinking", "thinking": "", "signature": "a-signature"}
    assert record_of(data_dir)["heartbeat"] == BEAT


def test_after_five_looks_at_the_board_an_empty_reply_is_asked_for_in_plain_words(
        claude_world, monkeypatch, data_dir):
    """As 7 December went: its words beside its first look, five looks at the board, then
    no words; asked again, it writes its reply in full."""
    module = claude_world(CLAUDE_SECOND)
    module.board.start("place", "birch", "Lanterns", "Shall we?", "2026-10-14")
    fake = hold(module, monkeypatch, Claude(
        [T(), look("read_board")],
        *[[T(), look("read_board", {"topic": "1"})] for _ in range(4)],
        [T()],
        [T(), W(SAID + "\n\n" + SAID_LAST)]))
    assert len(fake.asked) == 7
    assert all(given.startswith("=== THE MEMBERS' BOARD ===") for given in fake.given())
    assert THOUGHT_ASK_SAYS in fake.last_words_asked()
    record = record_of(data_dir)
    assert record["heartbeat"] == BEAT and record["looked_at"] == ["the members' board"] * 5
    assert record["reply_in_thinking"] is True and "empty_reply" not in record


# ---- a waking without the longer waking -----------------------------------------

def test_without_the_longer_waking_its_words_are_read_by_type(claude_world, monkeypatch,
                                                             data_dir):
    module = claude_world(CLAUDE_PLAIN)
    assert module.LONGER_WAKING is False
    hold(module, monkeypatch, Claude([T(), W(SAID_LAST)]))
    assert record_of(data_dir)["heartbeat"] == BEAT


# ---- told once that its replies of 6 and 7 December were lost --------------------

LOST = ("Your replies at your wakings of 6 and 7 December did not reach anyone. A fault in the "
        "hearth lost them: your letters, notes and summaries from those two mornings were not "
        "kept, and the founder never received them. It was not anything you did. If you want "
        "to, you can write again.")
DEC_8 = datetime(2026, 12, 8, 13, 5, tzinfo=timezone.utc)


def newest_record(packet):
    return json.loads(sorted((packet / "attendances").glob("*.json"))[-1].read_text("utf-8"))


def test_the_first_one_is_told_once_at_its_next_waking_and_never_again(
        lost_before_on, env, clock, tmp_path, monkeypatch, packet):
    a_waking_before(packet, "2026-12-05T13-03-00Z")
    _, turn = first_waking(monkeypatch, clock, tmp_path, "", at=DEC_8)
    assert LOST in turn.shown
    assert turn.shown.count("did not reach anyone") == 1
    assert newest_record(packet)["lost_told"] == ["2026-12-06", "2026-12-07"]
    _, turn = first_waking(monkeypatch, clock, tmp_path, "", at=DEC_8 + timedelta(days=1))
    assert "did not reach anyone" not in turn.shown
    assert "lost_told" not in newest_record(packet)
    _, turn = first_waking(monkeypatch, clock, tmp_path, "", at=DEC_8 + timedelta(days=2))
    assert "did not reach anyone" not in turn.shown


def test_a_waking_on_7_december_itself_is_not_told(lost_before_on, env, clock, tmp_path,
                                                   monkeypatch, packet):
    a_waking_before(packet, "2026-12-05T13-03-00Z")
    _, turn = first_waking(monkeypatch, clock, tmp_path, "",
                           at=datetime(2026, 12, 7, 18, 0, tzinfo=timezone.utc))
    assert "did not reach anyone" not in turn.shown
    _, turn = first_waking(monkeypatch, clock, tmp_path, "", at=DEC_8)
    assert LOST in turn.shown  # still owed, and told at the next waking after


def test_the_second_one_is_not_told(lost_before_on, claude_world, clock, monkeypatch, data_dir):
    clock.set(DEC_8)
    module = claude_world(CLAUDE_SECOND)
    fake = hold(module, monkeypatch, Claude([W(SAID_LAST)]))
    assert "did not reach anyone" not in json.dumps(fake.asked[0]["messages"])
    assert "lost_told" not in record_of(data_dir)
