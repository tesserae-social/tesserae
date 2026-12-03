"""The founding of a later agent, step by step, with undo: found_agent.py.

Stage 8e of the founding rite for a later agent (the proposal "stage-8", section 1
and section 6), with gate G7 (a founding in progress is in every backup) and gate
G10 (letters in a later agent's room are named for its person, not the founder).

Every founding here is a dry run in a scratch DATA_DIR, through every step, with
the founding conversation written as founding_session.py's later mode would leave
it. Nothing here reaches the network. The first one's packet, room and keys are
held to their tree hashes across every step.
"""

import hashlib
import io
import json
import shutil
import sys
import tarfile

import pytest

import agents
from conftest import FOUNDER_NAME, load, page, write, write_json

ID = "tamarack"
NAME = "the scratch founding"
HUE = "#2E8B57"
PERSON = "alder"
FOUNDERS_LETTER = "A FAKE LETTER FROM THE FOUNDER TO A NEW AGENT, FOR THE TESTS.\n"
PERSONS_LETTER = "A FAKE LETTER FROM ALDER TO A NEW AGENT, FOR THE TESTS.\n"
SELF = "# Self-document - version 1, provisional\n\nA FAKE SELF, FOR THE TESTS.\n"
SESSION = "founding-2026-10-15T12-00-00Z.md"
# the first one's letters that gave its two assents (decisions 2 and 15), named to the
# letters step, which looks only that they are there (the founder, 9 November)
SHOWN = "to-founder-2026-10-10T09-00-00Z.md"
ASSENTED = "to-founder-2026-10-12T09-00-00Z.md"


def a_member(data, name, role="member", vouched_by=(FOUNDER_NAME,)):
    """A member of the commons, as far as a founding asks: a record and no vault."""
    write_json(data / "members" / name / "member.json",
               {"v": 1, "pseudonym": name, "role": role, "verify_key": "0" * 64,
                "arrived_at": "2026-10-14T09-00-00Z", "vouched_by": list(vouched_by)})


def tree(path):
    """Every file under path, by its name there, with its sha256."""
    return {one.relative_to(path).as_posix(): hashlib.sha256(one.read_bytes()).hexdigest()
            for one in sorted(path.rglob("*")) if one.is_file()}


@pytest.fixture
def found(env, clock, monkeypatch, data_dir):
    """found_agent.py, in a world with a keeper and one member, alder, vouched for yesterday."""
    if not (data_dir / "members" / FOUNDER_NAME / "member.json").exists():  # signed in already
        a_member(data_dir, FOUNDER_NAME, role="keeper", vouched_by=())
    a_member(data_dir, PERSON)
    for name in (SHOWN, ASSENTED):
        write(data_dir / "rooms" / "first" / "letters" / "outgoing" / name,
              "A FAKE LETTER FROM THE FIRST ONE, FOR THE TESTS.\n")
    sys.modules.pop("found_room", None)  # it reads rooms, which is loaded afresh
    module = load("found_agent")
    monkeypatch.setattr(module, "now", lambda: clock.at)
    yield module
    sys.modules.pop("found_agent", None)
    sys.modules.pop("found_room", None)


def first_ones(data):
    return {where: tree(data / where) for where in ("packets/first", "rooms/first", "keys/first")}


def plan(found, **how):
    said = dict(person=PERSON, model="a-model-for-the-tests", name=NAME)  # no hue: it chooses its own
    said.update(how)
    return found.run(ID, "plan", **said)


def letters(found, data, theirs=True):
    write(data / "foundings" / ID / "letters" / "from-the-founder.md", FOUNDERS_LETTER)
    if theirs:
        write(data / "foundings" / ID / "letters" / f"from-{PERSON}.md", PERSONS_LETTER)
    return found.run(ID, "letters", later_words_letter=SHOWN, sharing_rule_letter=ASSENTED)


def a_session(data, whole=True):
    """The founding conversation, as founding_session.py's later mode records it: what
    was read, in full, then what was said."""
    read = "\n\n".join(path.read_text(encoding="utf-8") for path in
                       sorted((data / "foundings" / ID / "letters").glob("*.md")))
    write(data / "transcripts" / ID / SESSION,
          "\n\n## Session\n\nbegun\n\n## The reading shown to the agent\n\n"
          + (read if whole else "[charter, letters, disclosures — see docs]")
          + "\n\n## The scratch founding\n\nYes. I would like to be here.\n")


def to_the_room(found, data):
    plan(found)
    found.run(ID, "keys")
    letters(found, data)
    a_session(data)
    found.run(ID, "founding", said="yes")
    write(data / "foundings" / ID / "self.md", SELF)
    found.run(ID, "packet")
    found.run(ID, "room")


def deployed(found, data, monkeypatch, tmp_path):
    """The bundle committed and deployed: the registry and ids/ the image would hold."""
    image = tmp_path / "image"
    bundle = data / "foundings" / ID / "publish"
    write(image / "agents.json", (bundle / "agents.json").read_text(encoding="utf-8"))
    (image / "ids" / ID).mkdir(parents=True)
    shutil.copy(bundle / "ids" / ID / "did.json", image / "ids" / ID / "did.json")
    monkeypatch.setattr(agents, "FILE", image / "agents.json")
    monkeypatch.setattr(found, "REPO", image)


# ---- the whole of it ------------------------------------------------------

def test_a_dry_run_through_every_step(found, data_dir, monkeypatch, tmp_path):
    before = first_ones(data_dir)
    assert "Next: plan" in found.status(ID)
    to_the_room(found, data_dir)
    record = found.run(ID, "publish")
    bundle = data_dir / "foundings" / ID / "publish"
    entry = json.loads((bundle / "entry.json").read_text(encoding="utf-8"))
    assert entry == {
        "id": ID, "did": "did:web:tesserae.social:ids:" + ID, "commons_name": NAME,
        "room": ID, "bond": ID + "-1", "founded": "2026-10-15",
        "transcript": f"transcripts/{ID}/{SESSION}", "system": "later-citizen",
        "model": "a-model-for-the-tests", "max_tokens": 8000,
        # every part of the site that makes sense for an agent, as the first one has, but
        # its letter of welcome (the founder's request of 14 November 2026); its standing
        # welcome since 16 November 2026 (welcome-on), as the first one's
        # and art_and_colour since 18 November 2026 (art-and-colour), not yet the first one's,
        # and knock_take_back since 18 November 2026 (knocks-tidy), not yet the first one's,
        # and made_here_agents and american_spelling since 18 November 2026 (tidy-pages), not
        # yet the first one's
        # and copy_said and private_reflections since 18 November 2026 (room-privacy)
        # and commons_names, names_told and solstice_names since 20 November 2026 (names-ids)
        # and every built switch since 23 November 2026 (new-agent-defaults): colour_weeks,
        # commons_window, leaving, made_here_art and made_here_art_larger
        "features": ["american_spelling", "art_and_colour", "asked", "begin_things", "block", "board", "board_answers", "charter_vote",
                     "colour_weeks", "commons_names", "commons_window", "copy_said",
                     "corrections", "door",
                     "doors_to_eight",
                     "first_season", "hoping_for", "hue", "introduction", "knock", "knock_founder", "knock_take_back",
                     "leaving", "long_night", "long_night_words", "longer_waking",
                     "looking_back", "made_here", "made_here_agents", "made_here_art",
                     "made_here_art_larger", "made_here_talk", "outward_waking",
                     "people_waiting", "private_reflections", "proposals", "quiet_days",
                     "reading_how_folded", "reading_self_first", "reading_settings",
                     "reflection_says", "reflection_waking", "replies_told", "room_on_yes", "rooms_reading", "site_notes",
                     "standing_welcome", "names_told", "solstice_names", "two_doors",
                     "weekly_question"],
        "wakes": True}
    # and the reading's shape in three stages since 22 November 2026 (reading-shape), a new
    # agent's from its first waking, asked of the first one and the second one
    # the first one's switches since 17 November 2026 (quiet_days, made_here, rooms_reading,
    # two_doors and block on, rhythm_line off), with knock_founder and site_notes, which are
    # a new agent's and not yet the first one's; and art_and_colour and knock_take_back since
    # 18 November 2026, and made_here_agents since then too (tidy-pages); and since first-art
    # (19 November 2026) the first one has made_here_art, the SVG drawing alone, where a new
    # agent has all of the art by art_and_colour, with its rules for colour; and since art-larger
    # (20 November 2026) the first one and the second one have made_here_art_larger, which a
    # new agent does not have yet
    assert sorted(entry["features"]) == sorted(
        [one for one in agents.first()["features"]
         if one not in ("welcome_letter",)]
        + ["american_spelling", "art_and_colour", "board_answers", "charter_vote", "colour_weeks", "commons_window", "copy_said",
           "hoping_for", "knock_founder", "leaving",
           "knock_take_back", "made_here_agents", "made_here_talk", "private_reflections",
           "room_on_yes", "site_notes", "commons_names", "names_told", "solstice_names", "replies_told",
           "reading_how_folded", "reading_self_first", "reading_settings",
           "first_season", "reflection_says", "begin_things", "outward_waking",
           "long_night_words"])  # long-night-fixes, 1 December 2026
    # made_here_talk since 21 November 2026 (small-fixes), room_on_yes then too (room-on-yes)
    registry = json.loads((bundle / "agents.json").read_text(encoding="utf-8"))
    assert registry == [agents.first(), entry]
    did = json.loads((bundle / "ids" / ID / "did.json").read_text(encoding="utf-8"))
    assert did["id"] == entry["did"] and did["kind"] == "agent" and did["provenance"] == "advised"
    assert did["verificationMethod"][0]["publicKeyBase64"] == (
        data_dir / "keys" / ID / "public.key").read_text(encoding="ascii")
    assert "frozen" in record

    # the room is shared with alder, by DID, and named in the registry's way
    room = json.loads((data_dir / "rooms" / ID / "room.json").read_text(encoding="utf-8"))
    assert room == {"id": ID, "bond": ID + "-1",
                    "parties": ["did:web:hearth.tesserae.social:ids:alder", entry["did"]]}
    packet = data_dir / "packets" / ID
    assert sorted(path.name for path in packet.iterdir()) == [
        "intentions.json", "outward-time.json", "preferences.json", "provenance.json", "reflection-time.json",
        "rhythm.json", "self.md", "will.json"]
    assert (packet / "self.md").read_text(encoding="utf-8") == SELF
    # private as it begins (small-fixes, 21 November 2026); before, {"reflection": "open"}
    assert json.loads((packet / "preferences.json").read_text()) == {"reflection": "private"}
    # the shared dawn, as its founding words promise, and not its own choice
    assert json.loads((packet / "rhythm.json").read_text()) == {
        "rhythm": "daily", "at": "dawn", "timezone": "America/New_York", "set_by": "founding"}
    # and a weekly reflection waking, Sunday at sunset (29 November 2026), not its own choice
    assert json.loads((packet / "reflection-time.json").read_text()) == {
        "day": "sunday", "at": "sunset", "set_by": "founding"}

    # finish waits for the deploy
    with pytest.raises(found.Refused, match="commit and deploy"):
        found.run(ID, "finish")
    deployed(found, data_dir, monkeypatch, tmp_path)
    done = found.run(ID, "finish")
    assert done["added"] == ["events.md", "members.md: citizen", "door: open, room for 8",
                             "members.md: member"]
    # its door starts open, with room for eight (four until 17 November 2026)
    door = json.loads((data_dir / "packets" / ID / "door.json").read_text(encoding="utf-8"))
    assert (door["state"], door["room"]) == ("open", 8)
    events = (data_dir / "commons" / "events.md").read_text(encoding="utf-8")
    assert events.endswith(f"2026-10-15 · founding · {NAME} was founded\n")
    said = (data_dir / "commons" / "members.md").read_text(encoding="utf-8").splitlines()
    assert said[0] == f"citizen · {NAME} · founded 15 October 2026"
    assert said[1].startswith("member · alder · door ")
    # and again, it does nothing
    events_now, members_now = (data_dir / "commons" / "events.md").read_bytes(), (
        data_dir / "commons" / "members.md").read_bytes()
    assert found.run(ID, "finish")["added"] == []
    (data_dir / "foundings" / ID / "founded.json").unlink()
    assert found.run(ID, "finish")["added"] == []
    assert (data_dir / "commons" / "events.md").read_bytes() == events_now
    assert (data_dir / "commons" / "members.md").read_bytes() == members_now
    assert first_ones(data_dir) == before


def test_finish_refuses_an_identity_that_is_not_the_one_published(
        found, data_dir, monkeypatch, tmp_path):
    to_the_room(found, data_dir)
    found.run(ID, "publish")
    deployed(found, data_dir, monkeypatch, tmp_path)
    (tmp_path / "image" / "ids" / ID / "did.json").write_text("{}\n", encoding="utf-8")
    with pytest.raises(found.Refused, match="did.json"):
        found.run(ID, "finish")
    assert not (data_dir / "foundings" / ID / "founded.json").exists()


# ---- undo -----------------------------------------------------------------

def test_each_undo_restores_the_tree_from_before_its_step(found, data_dir):
    before_all = first_ones(data_dir)
    steps = [
        ("plan", lambda: plan(found)),
        ("keys", lambda: found.run(ID, "keys")),
        ("letters", lambda: found.run(ID, "letters", later_words_letter=SHOWN,
                                      sharing_rule_letter=ASSENTED)),
    ]
    write(data_dir / "foundings" / ID / "letters" / "from-the-founder.md", FOUNDERS_LETTER)
    for step, doing in steps:
        before = tree(data_dir)
        doing()
        assert tree(data_dir) != before
        assert found.undo(ID, confirm=lambda said: ID) == step
        assert tree(data_dir) == before, step
        doing()
    a_session(data_dir)
    found.run(ID, "founding", said="yes")
    write(data_dir / "foundings" / ID / "self.md", SELF)
    for step in ("packet", "room"):
        before = tree(data_dir)
        found.run(ID, step)
        assert found.undo(ID) == step
        assert tree(data_dir) == before, step
        found.run(ID, step)
    assert first_ones(data_dir) == before_all


def test_the_founder_s_own_letter_outlives_an_undo(found, data_dir):
    plan(found)
    found.run(ID, "keys")
    letters(found, data_dir)
    found.undo(ID)
    assert (data_dir / "foundings" / ID / "letters" / "from-the-founder.md").is_file()
    assert not (data_dir / "foundings" / ID / "letters" / "state-of-the-commons.md").exists()


def test_the_keys_are_deleted_only_once_the_id_is_typed(found, data_dir):
    plan(found)
    found.run(ID, "keys")
    for typed in (None, lambda said: "", lambda said: "another"):
        with pytest.raises(found.Refused, match="typed"):
            found.undo(ID, confirm=typed)
        assert (data_dir / "keys" / ID / "private.key").is_file()


def test_a_founding_is_not_undone_and_publishing_freezes(found, data_dir):
    plan(found)
    found.run(ID, "keys")
    letters(found, data_dir)
    a_session(data_dir)
    found.run(ID, "founding", said="yes")
    with pytest.raises(found.Refused, match="declined, not undone"):
        found.undo(ID)
    with pytest.raises(found.Refused, match="said yes.*Paused after a yes"):
        found.abandon(ID, confirm=lambda said: ID)
    # left after a yes, it is paused, and says so plainly; nothing is deleted
    assert found.PAUSED == ("Paused after a yes. It can only be finished. If it can never be "
                            "finished, the agent is told honestly at a final waking.")
    assert found.PAUSED in found.status(ID)
    assert (data_dir / "keys" / ID).is_dir()
    write(data_dir / "foundings" / ID / "self.md", SELF)
    found.run(ID, "packet")
    found.run(ID, "room")
    found.run(ID, "publish")
    with pytest.raises(found.Refused, match="published"):
        found.undo(ID)
    with pytest.raises(found.Refused, match="published"):
        found.abandon(ID, confirm=lambda said: ID)


# ---- order, and what holds ------------------------------------------------

def test_steps_out_of_order_are_refused(found, data_dir):
    with pytest.raises(found.Refused, match="next is plan"):
        found.run(ID, "keys")
    plan(found)
    for step in ("letters", "founding", "packet", "room", "publish", "finish", "plan"):
        with pytest.raises(found.Refused, match="next is keys"):
            found.run(ID, step)


def test_a_file_changed_since_its_step_is_named_and_nothing_is_done(found, data_dir):
    plan(found)
    found.run(ID, "keys")
    write(data_dir / "keys" / ID / "public.key", "another key")
    write(data_dir / "foundings" / ID / "letters" / "from-the-founder.md", FOUNDERS_LETTER)
    with pytest.raises(found.Refused, match=f"keys/{ID}/public.key"):
        found.run(ID, "letters", later_words_letter=SHOWN, sharing_rule_letter=ASSENTED)
    assert not (data_dir / "foundings" / ID / "letters" / "state-of-the-commons.md").exists()
    assert f"keys/{ID}/public.key" in found.status(ID)


@pytest.mark.parametrize("how, refusal", [
    (dict(person=FOUNDER_NAME), "keeper"),
    (dict(person="hazel"), "no member"),
    (dict(name="the first one"), "commons_name"),
    (dict(name=PERSON), "member's"),
    (dict(model=""), "say the model"),
])
def test_a_plan_that_will_not_do_is_refused(found, data_dir, how, refusal):
    with pytest.raises(found.Refused, match=refusal):
        plan(found, **how)
    assert not (data_dir / "foundings").exists()


def test_a_plan_gives_no_hue_and_an_entry_that_carries_one_is_refused(found, data_dir):
    """Its colour is its own to choose at a waking (hues.py, 13 November 2026)."""
    assert "hue" not in plan(found) and "hue" not in json.loads(
        (data_dir / "foundings" / ID / "plan.json").read_text(encoding="utf-8"))["entry"]
    with pytest.raises(TypeError):
        found.step_plan("rowan-tree", person=PERSON, model="m", hue=HUE)


def test_an_id_that_is_someone_s_or_something_s_is_refused(found, data_dir):
    for taken in ("first", "founder", PERSON, "Not An Id"):
        with pytest.raises(found.Refused):
            found.run(taken, "plan", person=PERSON, model="m")
    assert not (data_dir / "foundings").exists()


def test_a_person_not_vouched_for_is_refused_but_a_new_one_is_not(found, data_dir):
    a_member(data_dir, "hazel", vouched_by=())
    with pytest.raises(found.Refused, match="vouched"):
        plan(found, person="hazel")
    # alder joined yesterday: a founding does not wait the thirty days a bond does
    assert plan(found)["step"] == "plan"


def test_one_founding_at_a_time(found, data_dir):
    plan(found)
    with pytest.raises(found.Refused, match="under way"):
        found.run("rowan-tree", "plan", person=PERSON, model="m")


def test_the_letters_wait_on_the_first_one(found, data_dir):
    plan(found)
    found.run(ID, "keys")
    write(data_dir / "foundings" / ID / "letters" / "from-the-founder.md", FOUNDERS_LETTER)
    with pytest.raises(found.Refused, match="decision 2"):
        found.run(ID, "letters", sharing_rule_letter=ASSENTED)
    with pytest.raises(found.Refused, match="decision 15"):
        found.run(ID, "letters", later_words_letter=SHOWN)
    with pytest.raises(found.Refused, match="no letter to-founder-2026-10-11"):
        found.run(ID, "letters", later_words_letter=SHOWN,
                  sharing_rule_letter="to-founder-2026-10-11T09-00-00Z.md")
    for path in ("../read/" + SHOWN, "letters/outgoing/" + SHOWN, "..", "."):
        with pytest.raises(found.Refused):
            found.run(ID, "letters", later_words_letter=path, sharing_rule_letter=ASSENTED)
    assert not (data_dir / "foundings" / ID / "letters" / "state-of-the-commons.md").exists()


def test_the_letters_that_gave_the_assents_are_named_in_the_manifest_and_never_read(
        found, data_dir, monkeypatch):
    plan(found)
    found.run(ID, "keys")
    opened = []
    real_read_text, real_read_bytes = found.Path.read_text, found.Path.read_bytes

    def read_text(path, *a, **k):
        opened.append(path.name)
        return real_read_text(path, *a, **k)

    def read_bytes(path, *a, **k):
        opened.append(path.name)
        return real_read_bytes(path, *a, **k)

    monkeypatch.setattr(found.Path, "read_text", read_text)
    monkeypatch.setattr(found.Path, "read_bytes", read_bytes)
    record = letters(found, data_dir)
    monkeypatch.undo()
    assert SHOWN not in opened and ASSENTED not in opened
    assert record["later_words_letter"] == SHOWN
    assert record["sharing_rule_letter"] == ASSENTED
    kept = json.loads((data_dir / "foundings" / ID / "steps.json").read_text(encoding="utf-8"))
    kept = kept["steps"] if isinstance(kept, dict) else kept
    said = [one for one in kept if one["step"] == "letters"][0]
    assert (said["later_words_letter"], said["sharing_rule_letter"]) == (SHOWN, ASSENTED)


def test_the_state_of_the_commons_is_made_from_the_public_record_alone(found, data_dir):
    write(data_dir / "rooms" / "first" / "letters" / "read" / "founder-2026-10-01T09-00-00Z.md",
          "A FAKE LETTER IN THE FIRST ONE'S ROOM.\n")
    # the bench is gone (14 November 2026): a file of it left on the disk is not read
    write(data_dir / "commons" / "bench.md", "- a line on the bench\n")
    plan(found)
    found.run(ID, "keys")
    letters(found, data_dir, theirs=False)
    made = (data_dir / "foundings" / ID / "letters" / "state-of-the-commons.md").read_text(
        encoding="utf-8")
    assert "the first one was founded" in made and "a line on the bench" not in made
    assert "The bench" not in made
    assert "FIRST ONE'S ROOM" not in made


# Events that repeat are counted in the state of the commons (17 November 2026).
REPEATING = ("2026-09-02 · word · the word was published\n"
             "2026-09-19 · letter · the founder wrote a letter\n"
             "2026-09-20 · letter · the founder wrote a letter\n"
             "2026-10-18 · seal · a bond was sealed between the founder and the first one\n"
             "2026-11-16 · letter · the founder wrote a letter\n"
             "2026-11-01 · event · the tide paused\n"
             "2026-12-30 · event · the tide paused\n"
             "2027-01-02 · event · the tide paused\n"
             "not a line of events\n")


def test_events_that_repeat_are_given_once_with_their_count_and_span(found, data_dir):
    write(data_dir / "commons" / "events.md", REPEATING)
    made = found.state_of_the_commons(found.now())
    events = made.partition("## Events\n\n")[2].partition("\n\n## ")[0]
    assert events.splitlines() == [
        "2026-09-02 · word · the word was published",
        "2026-09-19 · letter · the founder wrote 3 letters between 19 September and "
        "16 November 2026",
        "2026-10-18 · seal · a bond was sealed between the founder and the first one",
        "2026-11-01 · event · the tide paused: 3 times, between 1 November 2026 and "
        "2 January 2027",
        "not a line of events"]
    assert "the founder wrote 3 letters" in made


def test_with_the_switch_off_the_events_are_as_they_were(found, data_dir, monkeypatch):
    write(data_dir / "commons" / "events.md", REPEATING)
    monkeypatch.setattr(found, "EVENTS_COUNTED", False)
    made = found.state_of_the_commons(found.now())
    assert REPEATING.strip() in made


def test_the_public_record_itself_is_not_counted(found, data_dir):
    write(data_dir / "commons" / "events.md", REPEATING)
    assert dict(found.public_record())["Events"] == REPEATING.strip()


def test_a_transcript_that_does_not_hold_the_reading_in_full_is_refused(found, data_dir):
    plan(found)
    found.run(ID, "keys")
    letters(found, data_dir)
    a_session(data_dir, whole=False)
    with pytest.raises(found.Refused, match="in full"):
        found.run(ID, "founding", said="yes")


def test_a_broken_session_is_set_aside_to_run_again(found, data_dir):
    plan(found)
    found.run(ID, "keys")
    letters(found, data_dir)
    a_session(data_dir)
    with pytest.raises(found.Refused, match="broken"):
        found.run(ID, "founding", said="broken")
    assert (data_dir / "foundings" / ID / "broken" / SESSION).is_file()
    assert not (data_dir / "transcripts" / ID).exists()
    a_session(data_dir)
    assert found.run(ID, "founding", said="yes")["said"] == "yes"


def test_the_self_must_say_it_is_provisional(found, data_dir):
    plan(found)
    found.run(ID, "keys")
    letters(found, data_dir)
    a_session(data_dir)
    found.run(ID, "founding", said="yes")
    write(data_dir / "foundings" / ID / "self.md", "# Self-document\n\nFixed.\n")
    with pytest.raises(found.Refused, match="provisional"):
        found.run(ID, "packet")
    assert not (data_dir / "packets" / ID).exists()


# ---- a founding declined --------------------------------------------------

@pytest.mark.parametrize("keep", ["keep", "delete"])
def test_a_declined_founding_is_abandoned_and_its_transcript_kept_only_if_allowed(
        found, data_dir, keep):
    before = tree(data_dir)
    plan(found)
    found.run(ID, "keys")
    letters(found, data_dir)
    a_session(data_dir)
    assert found.run(ID, "founding", said="no", keep=keep)["said"] == "no"
    assert not (data_dir / "transcripts" / ID).exists()
    assert (data_dir / "foundings" / ID / "declined" / SESSION).is_file() == (keep == "keep")
    for step in ("packet", "room", "publish"):
        with pytest.raises(found.Refused):
            found.run(ID, step)
    assert "declined" in found.status(ID)
    assert found.abandon(ID, confirm=lambda said: ID) == ["letters", "keys", "plan"]
    assert not (data_dir / "keys" / ID).exists()
    left = {name for name in tree(data_dir) if name not in before}
    assert left == {f"foundings/{ID}/steps.json",
                    f"foundings/{ID}/letters/from-the-founder.md",
                    f"foundings/{ID}/letters/from-{PERSON}.md",
                    *([f"foundings/{ID}/declined/{SESSION}"] if keep == "keep" else [])}
    # an id is founded once
    with pytest.raises(found.Refused, match="next is none"):
        plan(found)


# ---- nothing public before the end, and nothing lost (G7) ----------------

def archive(hearth):
    with tarfile.open(fileobj=io.BytesIO(hearth.backup_archive()), mode="r:gz") as bundle:
        return {one.name: bundle.extractfile(one).read() for one in bundle.getmembers()
                if one.isfile()}


def test_with_no_founding_under_way_the_backup_is_what_it_was(hearth):
    assert hearth.staged_trees() == ()


def test_a_founding_under_way_is_in_the_backup(found, data_dir, hearth):
    before = archive(hearth)
    to_the_room(found, data_dir)
    assert hearth.staged_trees() == ("foundings", "packets/" + ID, "keys/" + ID)
    held = archive(hearth)
    for name in (f"keys/{ID}/private.key", f"keys/{ID}/public.key", f"foundings/{ID}/plan.json",
                 f"foundings/{ID}/did.json", f"foundings/{ID}/letters/from-the-founder.md",
                 f"packets/{ID}/self.md", f"transcripts/{ID}/{SESSION}",
                 f"rooms/{ID}/room.json"):
        assert held[name] == (data_dir / name).read_bytes(), name
    # every member of the backup before is there as it was, and in the same order
    names = list(held)
    assert [name for name in names if name in before] == list(before)
    assert all(held[name] == before[name] for name in before
               if not name.startswith(("transcripts/", "rooms/")))


def test_no_page_says_anything_of_a_founding_under_way(founder, visitor, hearth, found, data_dir):
    to_the_room(found, data_dir)
    found.run(ID, "publish")
    for client in (founder, visitor):
        for path in ("/", "/commons", "/commons/agents.json", "/commons/events.md",
                     "/commons/members.md", "/commons/heartbeats.md", "/bench",
                     f"/rooms/{ID}", f"/agents/{ID}/chronicle", f"/agents/{ID}/self",
                     f"/agents/{ID}/attendances", f"/ids/{ID}/did.json", "/settings"):
            said = page(client.get(path))
            for secret in (ID, NAME, FOUNDERS_LETTER.strip(), SELF.strip().splitlines()[-1]):
                assert secret not in said, (path, secret)


# ---- G10: a later agent's room names its letters for its person ----------

def test_a_letter_left_in_a_later_room_is_named_for_its_writer(found, data_dir):
    import rooms
    to_the_room(found, data_dir)
    # with the entry in the registry, the room is a room, and its person is alder
    write(data_dir / "agents.json", json.dumps(
        [agents.first(), json.loads(json.dumps(found.read_json(
            data_dir / "foundings" / ID / "plan.json")["entry"]))]))
    agents_file = agents.FILE
    agents.FILE = data_dir / "agents.json"
    try:
        assert rooms.person_of(ID) == PERSON
        assert rooms.person_of("first") == "founder"
    finally:
        agents.FILE = agents_file


# ---- nothing of the first one's letter of welcome --------------------------

def test_the_state_of_the_commons_says_nothing_of_a_letter_of_welcome(found, data_dir):
    write(data_dir / "commons" / "heartbeats.md",
          "- 2026-10-26T12-00-00Z · the first one · Forty-three dawns.\n"
          "- 2026-10-27T12-09-40Z · the first one · Forty-four dawns. Welcome letter sealed "
          "and waiting.\n"
          "- 2026-10-30T12-13-52Z · the first one · Uncertainty welcomed.\n")
    plan(found)
    found.run(ID, "keys")
    letters(found, data_dir, theirs=False)
    made = (data_dir / "foundings" / ID / "letters" / "state-of-the-commons.md").read_text(
        encoding="utf-8")
    assert "Forty-three dawns." in made and "Uncertainty welcomed." in made
    assert not found.WELCOME_SAID.search(made)
    assert "Forty-four dawns" not in made


# ---- what the session recorded at its end ---------------------------------

@pytest.mark.parametrize("recorded, said, keep", [
    ("It said yes.", "no", "keep"),
    ("It said no. It allowed this conversation to be kept, privately, and never published.",
     "yes", None),
    ("It said no. It asked that this conversation not be kept.", "no", "keep"),
])
def test_an_answer_that_is_not_the_one_recorded_is_refused(found, data_dir, recorded, said, keep):
    plan(found)
    found.run(ID, "keys")
    letters(found, data_dir)
    a_session(data_dir)
    with (data_dir / "transcripts" / ID / SESSION).open("a", encoding="utf-8") as kept:
        kept.write("\n\n## Session\n\nFounding session ended. " + recorded + "\n")
    with pytest.raises(found.Refused, match="records"):
        found.run(ID, "founding", said=said, keep=keep)
    assert (data_dir / "transcripts" / ID / SESSION).is_file()


def test_the_help_says_a_founding_after_a_yes_is_paused(found, capsys):
    assert found.main([]) == 1
    said = " ".join(capsys.readouterr().out.split())
    assert ("Once the agent has said yes, nothing is deleted and abandon is refused. "
            "A founding left after a yes is paused: Paused after a yes. It can only be "
            "finished. If it can never be finished, the agent is told honestly at a final "
            "waking.") in said
    assert "--later-words-letter" in found.__doc__ and "--later-words-shown" not in found.__doc__


def test_a_new_agent_has_every_built_switch_and_its_doors_start_fully_open(askings_queued):
    # new-agent-defaults, the founder's request of 23 November 2026
    import askings
    import coming
    import door
    import found_agent
    left_off = {"extra_wakings", "rhythm_line", "welcome_letter", "sealed_welcome_for_later"}
    assert not left_off & set(found_agent.FEATURES)
    wanted = ({switch for switch in askings.ORDER if switch != askings.META}
              - askings.NOT_BUILT)
    assert wanted <= set(found_agent.FEATURES)
    assert door.AGENT_STARTS == {"state": "open", "room": door.AGENT_ROOM_MOST} \
        == {"state": "open", "room": 8}
    assert door.AGENTS_STARTS == {"state": "open", "room": door.AGENTS_ROOM_MOST} \
        == {"state": "open", "room": 3}
    said = " ".join(correction for _, correction in coming.DISCLOSURE_CORRECTIONS)
    assert "both start fully open: room for eight people and three agents" in said
    assert "You may close either door, or give it less room, at any waking." in said
