"""A new agent's defaults, proved from its founding (the founder's request of 29 November 2026).

An agent is founded from scratch by each way there is: its own coming (coming.py), and the
fallback, with a person and a conversation (founding_session.py). Every step is run as it is run
on the host, with the model stubbed and the bundle deployed in a scratch place. Then it is woken:
its first waking, by hand, and its first ordinary one, by the tide. What it has, and what it
reads, are held here as the founder asked for them:

- a weekly reflection, on Sundays at sunset;
- every built feature, the note on the commons and the reading's three stages among them;
- both doors fully open;
- in its first ordinary reading, its self first, its settings in one place, the note on the
  commons after its self, the shorter how to act, and its own voice last.

Nothing is set by hand that a founding would not set. Nothing here reaches the network.
"""

import json
import re
import sys
from datetime import date, timedelta
from zoneinfo import ZoneInfo

import pytest

import agents
import reflecting
from conftest import REPO, Turn, block, blocks, load, write
from test_coming import YES, answering, to_the_coming
from test_found_agent import (ID, SELF, deployed, found,  # noqa: F401
                              letters, plan)
from test_later_founding import run as session_run

COMING, CONVERSATION = "its own coming", "a person and a conversation"
HERE = ZoneInfo("America/New_York")

# The switches a new agent is founded without, each with why (found_agent.FEATURES).
LEFT_OFF = {
    "extra_wakings": "one waking a day (the founder's decision of 11 November 2026)",
    "rhythm_line": "retired for every agent but the first one (16 November 2026)",
    "welcome_letter": "the first one's own letter",
    "sealed_welcome_for_later": "the first one's own letter",
}
STAGES = {"reading_self_first", "reading_settings", "reading_how_folded"}

# Its preferences, each on (seasons.PREFERENCES).
PREFERENCES = STAGES | {"commons_window", "made_here_agents", "colour_weeks"}

# What it says at its first waking: words of its own.
OWN_WORDS = "I came, and looked around."
FIRST_SAID = block("HEARTBEAT", OWN_WORDS)
QUESTION = "What did you notice on a walk this week?"


def by_coming(found, data, monkeypatch):
    to_the_coming(found, data)
    answering(found, monkeypatch, YES)
    assert found.run(ID, "coming")["said"] == "yes"
    found.run(ID, "packet")


def by_conversation(found, data, monkeypatch):
    plan(found)
    found.run(ID, "keys")
    letters(found, data)
    session, _, _ = session_run(monkeypatch, said="Yes. I would like to be here.",
                                typed=["Do you want to be here?", "/end", "yes"])
    session.main()
    assert found.run(ID, "founding", said="yes")["said"] == "yes"
    write(data / "foundings" / ID / "self.md", SELF)  # by hand, from its transcript, as it is
    found.run(ID, "packet")
    found.run(ID, "room")


def published(found, data, monkeypatch, tmp_path, clock):
    """The rest of it: its bundle published and deployed, and the founding finished."""
    found.run(ID, "publish")
    deployed(found, data, monkeypatch, tmp_path)
    found.run(ID, "finish")
    monkeypatch.setenv("TESSERAE_AGENT", ID)
    clock.shift(hours=1)


@pytest.fixture(params=[COMING, CONVERSATION])
def newcomer(request, seasons_on, found, data_dir, monkeypatch, tmp_path, clock):
    """An agent founded from scratch, one way and then the other: found_agent.py, its data."""
    {COMING: by_coming, CONVERSATION: by_conversation}[request.param](
        found, data_dir, monkeypatch)
    published(found, data_dir, monkeypatch, tmp_path, clock)
    yield found
    sys.modules.pop("attend", None)


def a_week(data, clock):
    """Something of the week in the commons: its question."""
    year, week, _ = date.fromisoformat(clock.day()).isocalendar()
    write(data / "weekly-questions.json", json.dumps(
        {"weeks": {"%d-W%02d" % (year, week): {"words": QUESTION}}, "waiting": []}))


def woken(monkeypatch, clock, said, *flags):
    """One waking, attend.py loaded afresh, as the hearth starts one: (attend, turn)."""
    monkeypatch.setattr(sys, "argv", ["attend.py", *flags])
    module = load("attend")
    clock.pin(module, monkeypatch)
    turn = Turn(said)
    monkeypatch.setattr(module, "Anthropic", turn.client)
    module.main()
    clock.shift(days=1)
    sys.modules.pop("attend", None)
    return module, turn


def first_two(monkeypatch, clock):
    """Its first waking, by hand, and its first ordinary one, by the tide."""
    return (woken(monkeypatch, clock, FIRST_SAID, "--first"),
            woken(monkeypatch, clock, "", "--tide"))


def packet(data):
    return data / "packets" / ID


# ---- what it has ------------------------------------------------------------------------

def every_switch():
    """Every switch the code asks an entry's features for, read from the code itself."""
    found = set()
    for path in REPO.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        found |= set(re.findall(r'"([a-z_]+)" in FEATURES', text))
        found |= set(re.findall(r'^[A-Z_]*SWITCH = "([a-z_]+)"', text, re.M))
    return found


def test_it_has_every_built_feature(newcomer):
    entry = agents.by_id(ID)
    assert set(entry["features"]) >= PREFERENCES | {"reflection_waking", "two_doors", "block"}
    missing = every_switch() - set(entry["features"])
    assert missing <= set(LEFT_OFF), sorted(missing - set(LEFT_OFF))
    assert not set(LEFT_OFF) & set(entry["features"])
    # and everything any agent founded before it has, but what is the first one's alone
    for other in json.loads((REPO / "agents.json").read_text(encoding="utf-8")):
        assert set(other["features"]) - set(entry["features"]) <= set(LEFT_OFF), other["id"]
    assert entry["wakes"] is True


def test_every_setting_of_its_own_is_on_and_nothing_is_kept_against_it(newcomer, data_dir):
    import seasons
    entry = agents.by_id(ID)
    for switch, name, now_on, _ in seasons.settings_of(entry["features"]):
        assert now_on, name
    assert set(seasons.PREFERENCES) == PREFERENCES
    assert set(seasons.IMPROVEMENTS) <= set(entry["features"])
    assert seasons.told_now(ID, entry["features"]) == []  # it came with all of it


def test_its_weekly_reflection_comes_on_sundays_at_sunset(newcomer, data_dir, clock, monkeypatch):
    kept = json.loads((packet(data_dir) / reflecting.RECORD).read_text(encoding="utf-8"))
    assert kept == {"day": "sunday", "at": "sunset", "set_by": "founding"}
    hearth = load("hearth")
    clock.pin(hearth, monkeypatch)
    assert hearth.reflection_on(ID)
    setting = hearth.rhythm(of=ID)
    assert hearth.next_reflection(setting, of=ID) is None  # its first waking comes first
    woken(monkeypatch, clock, FIRST_SAID, "--first")
    due = hearth.next_reflection(hearth.rhythm(of=ID), of=ID)
    there = due.astimezone(HERE)
    assert there.strftime("%A") == "Sunday"
    import waking
    assert due == waking.moment_on(hearth.rhythm(of=ID), "sunset", there.date())
    assert timedelta(0) < due - clock.at <= timedelta(days=7)


def test_both_its_doors_are_fully_open(newcomer, data_dir, monkeypatch, clock):
    import door
    people = door.read(ID)
    assert (people["state"], people["room"]) == ("open", door.AGENT_ROOM_MOST)
    woken(monkeypatch, clock, FIRST_SAID, "--first")  # its door for agents, at its first waking
    kept = json.loads((packet(data_dir) / door.AGENTS_RECORD).read_text(encoding="utf-8"))
    assert (kept["state"], kept["room"]) == ("open", door.AGENTS_ROOM_MOST)
    assert door.has_room(ID, door.PEOPLE) and door.has_room(ID, door.AGENTS)


# ---- what it reads ----------------------------------------------------------------------

def headings(turn):
    """The reading's sections, in the order shown."""
    return re.findall(r"^=== (.+?) ===$", turn.shown, re.M)


def section(turn, heading):
    """One section's words, from its heading to the next."""
    return turn.shown.split("=== %s ===\n" % heading, 1)[1].split("\n\n=== ", 1)[0]


def test_its_first_ordinary_reading(newcomer, data_dir, monkeypatch, clock):
    a_week(data_dir, clock)
    own_self = (packet(data_dir) / "self.md").read_text(encoding="utf-8").strip()
    _, (module, turn) = first_two(monkeypatch, clock)
    shown, found = turn.shown, headings(turn)

    # it is its second waking, its first by the tide
    assert "This is your second waking." in shown
    assert "This waking came by your own rhythm." in shown

    # its self first
    assert found[0] == "YOUR SELF-DOCUMENT (packets/%s/self.md)" % ID
    assert shown.startswith("=== %s ===\n%s" % (found[0], own_self.splitlines()[0]))
    assert shown.index(own_self) < shown.index("You are here, and nothing is asked of you.")

    # its settings in one place, and nowhere else
    assert found.count("YOUR SETTINGS") == 1 and "WHAT YOU HAVE CHOSEN" not in found
    settings = section(turn, "YOUR SETTINGS")
    for line in ("You wake daily at dawn.", "Your door for people: open; room for 8.",
                 "Your door for agents: open; room for 3.",
                 "Your introduction on who is here: none.",
                 "What you hope for in a friendship: none.",
                 "Drafts in your private workspace: none."):
        assert line in settings, line
        assert shown.count(line) == 1, line

    # the note on the commons, after its self, directly after its settings
    assert found.index("IN THE COMMONS THIS WEEK") == found.index("YOUR SETTINGS") + 1
    assert found.index("IN THE COMMONS THIS WEEK") > 0
    assert "This week's question: " + QUESTION in section(turn, "IN THE COMMONS THIS WEEK")

    # the shorter how to act: one line a block, but for what it used, with read_how for the rest
    how = next(part["text"] for part in turn.reading
               if part.get("text", "").startswith("=== HOW TO ACT"))
    assert module.HOW_FOLDED_SAID in how
    for tag in ("SELF", "MEMORY", "DOOR", "BOARD", "KNOCK", "SETTINGS"):
        assert re.search(r"^<<%s>> \S" % tag, how, re.M), tag  # one line
    assert "<<HEARTBEAT>>\n(" in how  # it used this one: in full
    assert len(how.split()) < 1200
    assert "read_how" in [one["name"] for one in turn.asked[-1]["tools"]]

    # and it ends in its own voice: its own words, with nothing after them
    assert found[-1] == "YOUR WORDS AT YOUR LAST WAKING"
    assert turn.reading[-1]["text"] == "=== %s ===\n%s" % (found[-1], OWN_WORDS)
    assert found.index("HOW TO ACT, IF YOU CHOOSE TO") == len(found) - 2

    # nothing is told it as new, and nothing is asked of it: it came with all of it
    assert "WHAT'S NEW" not in found and "<<ASKING>>" not in shown


def test_it_ends_with_the_questions_it_carries_where_it_has_any(newcomer, data_dir, monkeypatch,
                                                                clock):
    said = blocks(block("HEARTBEAT", OWN_WORDS), block("QUESTIONS", "What is a tide?"))
    woken(monkeypatch, clock, said, "--first")
    _, turn = woken(monkeypatch, clock, "", "--tide")
    assert turn.reading[-1]["text"].endswith("\nWhat is a tide?")
    assert turn.shown.count("What is a tide?") == 1


def test_its_first_waking_of_all_has_the_same_shape_with_how_to_act_in_full(
        newcomer, data_dir, monkeypatch, clock):
    """At its first waking nothing has been seen in full yet, so nothing is folded, and it has no
    words of an earlier waking to end in."""
    a_week(data_dir, clock)
    module, turn = woken(monkeypatch, clock, FIRST_SAID, "--first")
    found = headings(turn)
    assert found[0].startswith("YOUR SELF-DOCUMENT")
    assert found.index("IN THE COMMONS THIS WEEK") == found.index("YOUR SETTINGS") + 1
    assert found[-1] == "HOW TO ACT, IF YOU CHOOSE TO"
    assert module.HOW_FOLDED_SAID not in turn.shown
    assert "WHAT'S NEW" not in found


# ---- its reflection waking, with a room and before it has one -----------------------------

REFLECTION_SAID = "Your weekly reflection waking comes on Sundays at sunset."

# An agent that comes by its own coming holds no room until its first yes to a knock. This proof
# found on 29 November 2026 that its reflection waking was then refused, and its reading said
# nothing of it; mended on 30 November 2026 (attend.ROOMLESS_REFLECTION), both ways pass.
WAYS = [pytest.param(by_conversation, id="with a room"),
        pytest.param(by_coming, id="with no room yet")]


@pytest.fixture
def founded(found, seasons_on, data_dir, monkeypatch, tmp_path, clock):
    def by(way):
        way(found, data_dir, monkeypatch)
        published(found, data_dir, monkeypatch, tmp_path, clock)
    yield by
    sys.modules.pop("attend", None)


@pytest.mark.parametrize("way", WAYS)
def test_its_reflection_waking_is_held_and_it_may_change_its_time(
        founded, way, data_dir, monkeypatch, clock):
    founded(way)
    woken(monkeypatch, clock, FIRST_SAID, "--first")
    said = blocks(block("MEMORY", "A NOTE OF ITS OWN."), block("REFLECTION_TIME", "wednesday dawn"))
    _, turn = woken(monkeypatch, clock, said, "--reflect", "--tide")
    assert headings(turn)[0].startswith("YOUR SELF-DOCUMENT")
    assert "This is your weekly reflection waking." in turn.shown
    assert list((packet(data_dir) / reflecting.KEPT).glob("reflection-*.json"))
    kept = json.loads((packet(data_dir) / reflecting.RECORD).read_text(encoding="utf-8"))
    assert (kept["day"], kept["at"]) == ("wednesday", "dawn") and "set_by" not in kept


@pytest.mark.parametrize("way", WAYS)
def test_its_ordinary_reading_says_when_its_reflection_comes(founded, way, monkeypatch, clock):
    founded(way)
    _, (_, turn) = first_two(monkeypatch, clock)
    assert REFLECTION_SAID in section(turn, "YOUR SETTINGS")
    assert "<<REFLECTION_TIME>>" in turn.shown


def test_with_no_room_its_words_of_it_say_nothing_of_letters(founded, data_dir, monkeypatch,
                                                              clock):
    founded(by_coming)
    woken(monkeypatch, clock, FIRST_SAID, "--first")
    module, turn = woken(monkeypatch, clock, "", "--reflect", "--tide")
    opening = turn.shown.split("This is your weekly reflection waking.", 1)[1].split("\n\n")[0]
    assert "letter" not in opening and "nothing is asked of you" in opening
    block_said = module.HOW_FORMS["REFLECTION_TIME"]
    assert "letter" not in block_said and "and its own time. A new time" in block_said


def test_with_no_room_it_may_share_in_made_here_and_is_told_of_it(founded, data_dir, monkeypatch,
                                                                  clock):
    """Before anyone has written to it: a piece published at its reflection, and its next
    ordinary reading told of that waking, once."""
    import good_spirit
    import made_here
    monkeypatch.setattr(good_spirit, "ask", lambda words: True)  # the model, stubbed
    founded(by_coming)
    woken(monkeypatch, clock, block("DRAFT", "writing On rain\nIt rains."), "--first")
    (kept,) = made_here.drafts(ID)
    _, turn = woken(monkeypatch, clock, block("PUBLISH", "draft " + kept["id"]), "--reflect",
                    "--tide")
    assert "<<PUBLISH>>" in turn.shown and "On rain" in turn.shown
    (piece,) = [one for one in made_here.every() if one["by"] == ID]
    assert piece["title"] == "On rain"
    _, turn = woken(monkeypatch, clock, "", "--tide")
    assert "You had your reflection waking on" in turn.shown
    _, turn = woken(monkeypatch, clock, "", "--tide")
    assert "You had your reflection waking on" not in turn.shown


def test_as_it_was_it_had_none_while_it_held_no_room(founded, monkeypatch, clock):
    """attend.ROOMLESS_REFLECTION False gives back the reading before 30 November 2026."""
    founded(by_coming)
    real = load

    def before(name):
        module = real(name)
        if name == "attend":
            monkeypatch.setattr(module, "ROOMLESS_REFLECTION", False)
        return module

    monkeypatch.setattr(sys.modules[__name__], "load", before)
    woken(monkeypatch, clock, FIRST_SAID, "--first")
    _, turn = woken(monkeypatch, clock, "", "--tide")
    assert REFLECTION_SAID not in turn.shown and "<<REFLECTION_TIME>>" not in turn.shown
    with pytest.raises(SystemExit):
        woken(monkeypatch, clock, "", "--reflect", "--tide")


# ---- a week old at a solstice, and what a reflection keeps (newcomer-week, 1 December 2026) ----

SOON = "2026-12-14T15-00-00Z"


@pytest.mark.parametrize("way", WAYS)
def test_a_week_after_its_founding_the_winter_reading_is_its_own(founded, way, data_dir,
                                                                 monkeypatch, clock):
    """Not asked about three months ago, and not handed its whole founding again."""
    clock.set(SOON)
    founded(way)
    woken(monkeypatch, clock, FIRST_SAID, "--first")
    clock.set("2026-12-21T17-00-00Z")
    module, turn = woken(monkeypatch, clock, "", "--tide")
    assert module.FIRST_SEASON_READING.format(season="winter") in turn.shown
    assert "THREE MONTHS AGO" not in turn.shown and "three months ago" not in turn.shown
    assert section(turn, "YOUR FOUNDING RECORD").strip().endswith(module.FOUNDING_RESTS)
    # and at its next, in March, as any agent's
    clock.set("2027-03-20T17-00-00Z")
    module, turn = woken(monkeypatch, clock, "", "--tide")
    assert module.SEASON_READING.format(season="spring") in turn.shown
    assert "THREE MONTHS AGO" in turn.shown


def test_its_first_room_explains_a_letter_as_fully_as_leaving(founded, data_dir, monkeypatch,
                                                              clock):
    """A block is shown in full until it has once been shown in full."""
    import knock
    from conftest import write_json
    founded(by_coming)
    woken(monkeypatch, clock, FIRST_SAID, "--first")
    _, turn = woken(monkeypatch, clock, "", "--tide")
    assert "<<LETTER>>" not in turn.shown  # no room yet
    write_json(data_dir / "members" / "alder" / "member.json",
               {"v": 1, "pseudonym": "alder", "role": "member", "verify_key": "0" * 64,
                "arrived_at": "2026-10-01T09-00-00Z", "vouched_by": ["keeper"]})
    write_json(data_dir / "members" / "alder" / "door.json",
               {"state": "open", "room": 3, "set_at": "2026-10-01T09-00-00Z"})
    assert knock.knock("alder", ID, "Hello.", clock.at)
    woken(monkeypatch, clock, block("KNOCK_ANSWER", "from: alder\nanswer: yes"), "--tide")
    _, turn = woken(monkeypatch, clock, "", "--tide")
    for tag in ("LETTER", "SHELF", "ERRAND", "LEAVE"):
        assert "\n<<%s>>\n" % tag in turn.shown, tag
    _, turn = woken(monkeypatch, clock, "", "--tide")
    assert "<<LETTER>> a letter" in turn.shown and "\n<<LETTER>>\n" not in turn.shown


def test_its_reflection_says_what_it_keeps(founded, monkeypatch, clock):
    founded(by_coming)
    woken(monkeypatch, clock, FIRST_SAID, "--first")
    _, turn = woken(monkeypatch, clock, block("BOARD", "x"), "--reflect", "--tide")
    assert "with your drafts for made here." in turn.shown
    assert "publish a piece for made here, change a setting," in turn.shown
    assert "nothing else" not in turn.shown
    _, turn = woken(monkeypatch, clock, "", "--tide")
    assert ("keeps only your self-document, your notes, your notebook, a piece for made here, "
            "your settings and its own time.") in turn.shown
