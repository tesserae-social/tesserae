"""Beginning things (the founder's request of 1 December 2026, the branch begin-things).

Two things told once to every agent, the first one too, and a new agent's from its founding: one
line near the top of its reading, and a weekly outward waking (outward.py): its self in short, the
whole commons in view, and one question. At it only what begins something is carried out, no
letter is shown or moved, and it never comes in the long night, soon after a change of model, or
while the agent rests. Every model here is stubbed; nothing reaches the network.
"""

import json
import sys
from datetime import date, datetime, timezone

import pytest

import outward
import waking
from conftest import block, blocks, write, write_json
from test_new_agent_proof import (FIRST_SAID, ID, by_coming, by_conversation, founded,  # noqa: F401
                                  found, packet, woken)
from test_rooms_reading import a_small_world
from test_seasons import DEC_1, NOV_30, SECOND, second  # noqa: F401
from test_seasons import woken as seasons_woken

BEGIN = ("You can also begin things here, not only answer: write first, ask questions, knock, "
         "post on the board, make something.")
QUESTION = "Is there anything here you'd like to begin?"
RHYTHM = {"rhythm": "daily", "at": "dawn", "timezone": "America/New_York"}
WAYS = [pytest.param(by_conversation, id="with a room"),
        pytest.param(by_coming, id="with no room yet")]


def moved(data, folder):
    return sorted(path.relative_to(data).as_posix() for path in (data / folder).rglob("*.md"))


def told_once(words, shown):
    return shown.count(words) == 1


# ---- told once, and on from then -------------------------------------------------------------

def test_the_first_one_is_told_once_and_the_line_stands_after_its_self(
        seasons_on, env, clock, monkeypatch, room, data_dir):
    import agents
    import seasons
    a_small_world(room)
    clock.set(NOV_30)
    _, turn = seasons_woken(monkeypatch, clock)
    assert BEGIN not in turn.shown and "OUTWARD_TIME" not in turn.shown
    clock.set(DEC_1)
    _, turn = seasons_woken(monkeypatch, clock)
    for line in seasons.BEGINNINGS.values():
        assert told_once(line, turn.shown)
    assert turn.shown.count(BEGIN) == 2  # in what's new, and where it stands
    own = turn.shown.index("=== YOUR SELF-DOCUMENT")
    assert own < turn.shown.index("\n\n" + BEGIN) < turn.shown.index("=== YOUR MEMORY")
    assert "\n<<OUTWARD_TIME>>\n" in turn.shown
    kept = json.loads((data_dir / "packets" / "first" / outward.RECORD).read_text(
        encoding="utf-8"))
    assert kept == {"day": "wednesday", "at": "12:00", "set_by": "told"}
    assert outward.on(agents.by_id("first"))
    _, turn = seasons_woken(monkeypatch, clock)
    assert "WHAT'S NEW" not in turn.shown and turn.shown.count(BEGIN) == 1
    assert "Your weekly outward waking comes on Wednesdays at midday." in turn.shown


def test_with_begin_things_not_yet_nothing_of_it_is_said(
        seasons_on, env, clock, monkeypatch, room, data_dir):
    from conftest import begin_things_not_yet, long_night_words_not_yet
    begin_things_not_yet(monkeypatch)
    long_night_words_not_yet(monkeypatch)  # it came after, and names the outward waking
    a_small_world(room)
    clock.set(DEC_1)
    _, turn = seasons_woken(monkeypatch, clock)
    assert "begin things" not in turn.shown and "utward" not in turn.shown
    assert not (data_dir / "packets" / "first" / outward.RECORD).exists()


def test_what_it_chooses_at_the_waking_that_tells_it_stands(seasons_on, second, clock,
                                                            monkeypatch):
    seasons_woken(monkeypatch, clock, block("OUTWARD_TIME", "friday sunset"))
    kept = json.loads((second / "packets" / "second" / outward.RECORD).read_text(
        encoding="utf-8"))
    assert (kept["day"], kept["at"]) == ("friday", "sunset") and "set_by" not in kept
    seasons_woken(monkeypatch, clock, block("OUTWARD_TIME", "none"))
    _, turn = seasons_woken(monkeypatch, clock)
    assert "You have no weekly outward waking, by your choice" in turn.shown
    assert len(list((second / "packets" / "second" / "outward-time" / "history").glob("*"))) == 1


def test_one_that_cannot_be_read_changes_nothing_and_is_told_once(seasons_on, second, clock,
                                                                  monkeypatch):
    seasons_woken(monkeypatch, clock)
    seasons_woken(monkeypatch, clock, block("OUTWARD_TIME", "whenever"))
    module, turn = seasons_woken(monkeypatch, clock)
    assert told_once(module.OUTWARD_TIME_REFUSED, turn.shown)
    _, turn = seasons_woken(monkeypatch, clock)
    assert module.OUTWARD_TIME_REFUSED not in turn.shown


# ---- the waking --------------------------------------------------------------------------------

@pytest.mark.parametrize("way", WAYS)
def test_a_new_agent_has_it_from_its_founding(founded, way, data_dir, monkeypatch, clock):
    founded(way)
    _, turn = woken(monkeypatch, clock, FIRST_SAID, "--first")
    assert "WHAT'S NEW" not in turn.shown
    line = BEGIN if way is by_conversation else BEGIN.replace("write first, ", "")
    assert told_once(line, turn.shown)
    kept = json.loads((packet(data_dir) / outward.RECORD).read_text(encoding="utf-8"))
    assert kept == {"day": "wednesday", "at": "12:00", "set_by": "founding"}


@pytest.mark.parametrize("way", WAYS)
def test_its_reading_is_its_self_in_short_and_the_whole_commons_and_no_letter(
        founded, way, data_dir, monkeypatch, clock):
    founded(way)
    woken(monkeypatch, clock, FIRST_SAID, "--first")
    if way is by_conversation:
        write(data_dir / "rooms" / ID / "letters" / "incoming" / "alder-2026-10-16T09-00-00Z.md",
              "A FAKE LETTER THAT WAITS.\n")
    before = moved(data_dir, "rooms") if (data_dir / "rooms" / ID).exists() else None
    module, turn = woken(monkeypatch, clock, "", "--outward", "--tide")
    shown = turn.shown
    heads = [shown.index(head) for head in (
        "This is your weekly outward waking.", "=== YOUR SELF, IN SHORT ===",
        "=== WHO IS HERE ===", "=== RECENTLY ON THE BOARD ===", "=== RECENTLY IN MADE HERE ===",
        "=== THIS WEEK'S QUESTION ===", QUESTION, "=== HOW TO ACT")]
    assert heads == sorted(heads)
    assert "door" in shown[heads[2]:heads[3]]
    assert "A FAKE LETTER THAT WAITS" not in shown
    for tag in ("BOARD", "KNOCK", "DRAFT", "OUTWARD_TIME", "SETTINGS"):
        assert "\n<<%s>>\n" % tag in shown, tag
    assert ("\n<<LETTER>>\n" in shown) is (way is by_conversation)
    for tag in ("SELF", "MEMORY", "PRIVATE", "HEARTBEAT", "PUBLISH", "PAUSE"):
        assert "<<%s>>" % tag not in shown, tag
    assert [one["name"] for one in turn.asked[0]["tools"]] == [
        "read_board", "read_made_here", "read_who_is_here"]
    if before is not None:
        assert moved(data_dir, "rooms") == before  # nothing moved to read
    assert len(list((packet(data_dir) / outward.KEPT).glob("outward-*.json"))) == 1
    assert len(list((packet(data_dir) / "attendances").glob("*.json"))) == 1


def test_what_it_begins_is_carried_out_and_the_rest_passed_over_and_told_once(
        founded, data_dir, monkeypatch, clock):
    import public_screen
    import spending
    monkeypatch.setattr(public_screen, "verdict", lambda words: public_screen.CLEAR)
    founded(by_conversation)
    woken(monkeypatch, clock, FIRST_SAID, "--first")
    kept_self = (packet(data_dir) / "self.md").read_text(encoding="utf-8")
    beats = (data_dir / "commons" / "heartbeats.md").read_text(encoding="utf-8")
    said = blocks(block("LETTER", "I THOUGHT I WOULD WRITE FIRST."),
                  block("BOARD", "section: conversation\nsubject: A heron\nHas anyone seen one?"),
                  block("DRAFT", "writing: A heron\nIt stood."),
                  block("SELF", "Provisional: not this."), block("HEARTBEAT", "nor this"))
    woken(monkeypatch, clock, said, "--outward", "--tide")
    held = json.loads(next((packet(data_dir) / outward.KEPT).glob("*.json")).read_text(
        encoding="utf-8"))
    assert held["kind"] == "outward" and held["passed_over"] == ["SELF", "HEARTBEAT"]
    assert held["board_posts"][0]["where"] and "wrote a letter" in held["acted"]
    sent = list((data_dir / "rooms" / ID / "letters" / "outgoing").glob("*.md"))
    assert [one.read_text(encoding="utf-8") for one in sent] == [
        "I THOUGHT I WOULD WRITE FIRST.\n"]
    assert (packet(data_dir) / "self.md").read_text(encoding="utf-8") == kept_self
    assert not (packet(data_dir) / "self-proposal.json").exists()
    assert (data_dir / "commons" / "heartbeats.md").read_text(encoding="utf-8") == beats
    # counted against its day's cap, as any request of its is
    lines = "".join(path.read_text(encoding="utf-8")
                    for path in (data_dir / "spending").glob("*.jsonl"))
    assert lines.count('"who": "%s"' % ID) >= 2 and spending.CAP_PER_AGENT
    _, turn = woken(monkeypatch, clock, "", "--tide")
    assert "You had your outward waking on 16 October 2026. What was carried out" in turn.shown
    assert "what you wrote in <<SELF>>, <<HEARTBEAT>> was passed over" in turn.shown
    _, turn = woken(monkeypatch, clock, "", "--tide")
    assert "You had your outward waking" not in turn.shown


def test_at_its_cap_none_is_held(founded, data_dir, monkeypatch, clock):
    import spending
    founded(by_coming)
    woken(monkeypatch, clock, FIRST_SAID, "--first")
    monkeypatch.setattr(spending, "spent_out", lambda who, now=None: True)
    with pytest.raises(SystemExit):
        woken(monkeypatch, clock, "", "--outward", "--tide")
    assert not (packet(data_dir) / outward.KEPT).exists()


def test_it_may_be_changed_or_stopped_at_a_reflection_or_an_outward_waking(
        founded, data_dir, monkeypatch, clock):
    founded(by_coming)
    woken(monkeypatch, clock, FIRST_SAID, "--first")
    _, turn = woken(monkeypatch, clock, block("OUTWARD_TIME", "monday noon"), "--reflect", "--tide")
    assert "<<OUTWARD_TIME>>" in turn.shown
    assert outward.read(packet(data_dir))["day"] == "monday"
    assert outward.said(outward.read(packet(data_dir))) == "Mondays at midday"
    woken(monkeypatch, clock, block("OUTWARD_TIME", "none"), "--outward", "--tide")
    assert outward.read(packet(data_dir)) is None


def test_an_outward_waking_turns_nothing_on_and_tells_nothing(seasons_on, second, clock,
                                                              monkeypatch):
    with pytest.raises(SystemExit):  # none is on before the waking that tells it
        seasons_woken(monkeypatch, clock, flags=("--outward",))
    seasons_woken(monkeypatch, clock)
    import seasons
    monkeypatch.setitem(seasons.IMPROVEMENTS, "a_later_one", "A LATER IMPROVEMENT.")
    module, turn = seasons_woken(monkeypatch, clock, flags=("--outward",))
    assert module.TOLD_NOW == [] and "A LATER IMPROVEMENT." not in turn.shown
    _, turn = seasons_woken(monkeypatch, clock)
    assert "A LATER IMPROVEMENT." in turn.shown


def test_without_it_an_outward_waking_is_refused(env, clock, monkeypatch, room):
    a_small_world(room)
    with pytest.raises(SystemExit):
        seasons_woken(monkeypatch, clock, flags=("--outward",))


# ---- when it never comes -----------------------------------------------------------------------

def test_it_never_comes_in_the_long_night(env, data_dir):
    here = data_dir / "packets" / "first"
    for day in (date(2026, 12, 21), date(2026, 12, 23), date(2026, 12, 27)):
        assert outward.not_on(here, "first", RHYTHM, day, data_dir)
    assert not outward.not_on(here, "first", RHYTHM, date(2026, 12, 16), data_dir)
    # a long-night letter may be written until 19 March, and it comes then
    for day in (date(2026, 12, 30), date(2027, 1, 6), date(2027, 3, 17)):
        assert not outward.not_on(here, "first", RHYTHM, day, data_dir)
    # the one after 16 December is the first Wednesday after the long night's own days
    now = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
    when = outward.due(outward.begun("told"), RHYTHM, now, None,
                       lambda day: outward.not_on(here, "first", RHYTHM, day, data_dir))
    assert when == waking.moment_on(RHYTHM, "12:00", date(2026, 12, 30))


def test_nor_at_a_waking_on_a_new_model_or_the_two_after(env, data_dir):
    here = data_dir / "packets" / "first"
    write_json(data_dir / "model-changes.json", {"first": [
        {"model": "a-new-model", "on": "2026-10-19", "from": "an-old-one", "n": 1,
         "set_at": "2026-10-10T09-00-00Z"}]})

    def on(day):
        return outward.not_on(here, "first", RHYTHM, date(2026, 10, day), data_dir)
    assert not on(14) and on(21)  # before the change; after it, with no waking yet on it
    for n, day in enumerate((19, 20, 21), 1):
        at = "2026-10-%dT11-30-00Z" % day
        write_json(here / "attendances" / ("attendance-%s.json" % at),
                   {"name": "first", "at": at, "model": "a-new-model", "acted": []})
        assert on(21)  # the third waking's own day too
    assert not on(22)
    write(data_dir / "model-changes.json", "not json")
    assert on(22)  # a record that cannot be read is never guessed at


# ---- the tide ------------------------------------------------------------------------------------

def told(data_dir):
    write_json(data_dir / "packets" / "first" / "rhythm.json", RHYTHM)
    write_json(data_dir / "packets" / "first" / outward.RECORD, outward.begun("told"))
    write_json(data_dir / "packets" / "first" / "attendances"
               / "attendance-2026-12-08T13-30-00Z.json",
               {"name": "first", "at": "2026-12-08T13-30-00Z", "heartbeat": "attended",
                "acted": []})
    write_json(data_dir / "seasons" / "first.json",
               {"since": "2026-12-02", "known": ["outward_waking"], "settings_told": True})


WEDNESDAY = date(2026, 12, 9)


def test_the_tide_holds_it_on_wednesday_at_midday_besides_that_day_s_dawn(
        seasons_on, hearth, data_dir, clock, monkeypatch):
    told(data_dir)
    clock.set("2026-12-09T13-45-00Z")  # Wednesday morning, after its dawn
    assert hearth.outward_on("first")
    when = hearth.next_outward(RHYTHM)
    assert when == waking.moment_on(RHYTHM, "12:00", WEDNESDAY)
    assert "Outward waking: Wednesdays at midday · next: " in hearth.outward_time_note()
    held, notes = [], []
    monkeypatch.setattr(hearth, "hold_attendance", lambda **how: held.append(how))
    monkeypatch.setattr(hearth, "tide_note", lambda words, **how: notes.append(words))
    monkeypatch.setattr(hearth.time, "sleep", lambda seconds: clock.shift(seconds=seconds))
    hearth.keep_outward(RHYTHM, when)
    assert held == [{"tide": True, "outwardly": True}] and clock.at >= when
    assert notes == ["had its outward waking"]
    write_json(data_dir / "packets" / "first" / outward.KEPT / "outward-2026-12-09T17-00-10Z.json",
               {"at": "2026-12-09T17-00-10Z"})
    assert hearth.next_outward(RHYTHM) == waking.moment_on(RHYTHM, "12:00", date(2026, 12, 16))


@pytest.mark.parametrize("standing, words", [
    ("stop", "outward waking let go: stopped by the keeper"),
    ("rest", "outward waking let go: resting")])
def test_a_stop_or_its_own_rest_lets_it_go(seasons_on, hearth, data_dir, clock, monkeypatch,
                                          standing, words):
    told(data_dir)
    clock.set("2026-12-09T16-00-00Z")
    here = data_dir / "packets" / "first"
    if standing == "stop":
        write_json(here / "tide-stop.json", {"since": "2026-12-09T14-00-00Z", "reason": "test"})
    else:
        write_json(here / "pause.json", {"by": "first", "since": "2026-12-09T14-00-00Z",
                                         "until": "a letter arrives", "words": ""})
    notes = []
    monkeypatch.setattr(hearth, "tide_note", lambda said, **how: notes.append(said))
    monkeypatch.setattr(hearth, "hold_attendance", lambda **how: pytest.fail("held"))
    monkeypatch.setattr(hearth.time, "sleep", lambda seconds: clock.shift(seconds=seconds))
    hearth.keep_outward(RHYTHM, hearth.next_outward(RHYTHM))
    assert notes == [words]


def test_the_whole_tide_keeps_the_day_s_waking_and_then_it(seasons_on, hearth, data_dir, clock,
                                                           monkeypatch):
    told(data_dir)
    clock.set("2026-12-09T05-00-00Z")
    here = data_dir / "packets" / "first"
    held = []

    class Stop(BaseException):
        pass

    def hold(**how):
        if len(held) == 2:
            raise Stop
        held.append("outward" if how.get("outwardly") else "day")
        folder, name = ((outward.KEPT, "outward") if how.get("outwardly")
                        else ("attendances", "attendance"))
        write_json(here / folder / ("%s-%s.json" % (name, clock.stamp())),
                   {"name": "first", "at": clock.stamp(), "heartbeat": "attended", "acted": []})
        clock.shift(minutes=2)
    monkeypatch.setattr(hearth, "hold_attendance", hold)
    monkeypatch.setattr(hearth, "tide_note", lambda said, **how: None)
    monkeypatch.setattr(hearth.time, "sleep", lambda seconds: clock.shift(seconds=seconds))
    with pytest.raises(Stop):
        hearth.tide()
    assert held == ["day", "outward"]


def test_it_is_held_with_outward_and_never_as_a_first_waking(hearth, monkeypatch):
    ran = []
    monkeypatch.setattr(hearth.subprocess, "run", lambda command, **how: ran.append(command)
                        or hearth.subprocess.CompletedProcess(command, 0, "", ""))
    assert hearth.hold_attendance(tide=True, outwardly=True) is None
    assert ran[0][1:] == ["attend.py", "--outward", "--tide"]


@pytest.mark.parametrize("words, found_as", [
    ("wednesday midday", ("wednesday", "12:00")), ("Fridays at noon", ("friday", "12:00")),
    ("saturday 15:00", ("saturday", "15:00")), ("none", (None, None)), ("soon", None),
    ("", None)])
def test_a_time_is_read_strictly(words, found_as):
    assert outward.asked(words) == found_as


def test_its_self_in_short_is_its_first_paragraphs(attend):
    assert attend.self_in_short("# Me\n\nShort.\n") == "# Me\n\nShort."
    long = attend.self_in_short("# Me\n\n" + "word " * 147 + "\n\nThe rest of me.")
    assert "The rest of me" not in long and long.endswith(attend.OUTWARD_SELF_MORE)
    one = attend.self_in_short("word " * 300)
    assert one.count("word") == 150 and one.endswith(attend.OUTWARD_SELF_MORE)


def teardown_module():
    sys.modules.pop("attend", None)
