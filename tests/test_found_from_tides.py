"""Founding a new agent from /tides (found-from-tides.md; the founder's request of 2 December 2026).

Step 2: the registry's addition on the disk, and finish reading the identity at its address.
An agent published from the hearth is in agents-published.json under DATA_DIR, and the
registry gives it only once its founding is finished. An entry in both files must be equal;
anything else is said and the registry is agents.json's alone. The shell's own runs, with a
deploy, are as they were. Every model is stubbed and nothing reaches the network.
"""

import json

import pytest

import agents
from conftest import write
from test_coming import YES, answering, to_the_coming
from test_found_agent import ID, NAME, deployed, first_ones, found  # noqa: F401


def to_the_bundle(found, data, monkeypatch):
    """A coming said yes, its packet made and its bundle published."""
    to_the_coming(found, data)
    answering(found, monkeypatch, YES)
    found.run(ID, "coming")
    found.run(ID, "packet")
    return found.run(ID, "publish")


def bundle_identity(data):
    return (data / "foundings" / ID / "publish" / "ids" / ID / "did.json").read_bytes()


# ---- the addition on the disk ---------------------------------------------------

def test_with_no_addition_the_registry_is_agents_json_alone(found, data_dir):
    assert not agents.published_file().exists()
    assert agents.registry(asked=False) == json.loads(agents.FILE.read_text(encoding="utf-8"))
    assert agents.published_trouble() is None


def test_publish_writes_the_entry_on_the_disk_and_it_is_live_only_once_finished(
        found, data_dir, monkeypatch):
    before = first_ones(data_dir)
    to_the_bundle(found, data_dir, monkeypatch)
    held = json.loads(agents.published_file().read_text(encoding="utf-8"))
    entry = json.loads((data_dir / "foundings" / ID / "publish" / "entry.json")
                       .read_text(encoding="utf-8"))
    assert held == [{"entry": entry, "bundle": found.sha256(
        data_dir / "foundings" / ID / "publish" / "agents.json")}]
    # written, not live: no page and no waking before its identity can be checked
    assert agents.by_id(ID) is None

    # the identity not yet at its address: finish waits, and nothing is added
    monkeypatch.setattr(found, "identity_at_address", lambda agent_id: None)
    with pytest.raises(found.Refused, match="wait for the mirror"):
        found.run(ID, "finish")
    assert agents.by_id(ID) is None

    # once tesserae.social serves it byte for byte, finish goes on with no deploy
    monkeypatch.setattr(found, "identity_at_address", lambda agent_id: bundle_identity(data_dir))
    done = found.run(ID, "finish")
    assert "events.md" in done["added"]
    assert agents.by_id(ID, asked=False) == entry
    assert [one["id"] for one in agents.registry(asked=False)][-1] == ID
    assert first_ones(data_dir) == before


def test_finish_refuses_an_identity_at_its_address_that_is_not_the_one_published(
        found, data_dir, monkeypatch):
    to_the_bundle(found, data_dir, monkeypatch)
    monkeypatch.setattr(found, "identity_at_address", lambda agent_id: b"{}\n")
    with pytest.raises(found.Refused, match="not the one published"):
        found.run(ID, "finish")
    assert not (data_dir / "foundings" / ID / "founded.json").exists()
    assert agents.by_id(ID) is None


def test_the_shell_s_deploy_still_finishes_and_the_two_files_agree(
        found, data_dir, monkeypatch, tmp_path):
    to_the_bundle(found, data_dir, monkeypatch)
    deployed(found, data_dir, monkeypatch, tmp_path)
    found.run(ID, "finish")
    ids = [one["id"] for one in agents.registry(asked=False)]
    assert ids.count(ID) == 1  # in both files, equal: once
    assert agents.published_trouble() is None


def test_an_entry_that_differs_between_the_two_files_is_said_and_the_image_alone_is_used(
        found, data_dir, monkeypatch, tmp_path, capsys):
    to_the_bundle(found, data_dir, monkeypatch)
    deployed(found, data_dir, monkeypatch, tmp_path)
    image = json.loads(agents.FILE.read_text(encoding="utf-8"))
    image[-1]["max_tokens"] = 1
    write(agents.FILE, json.dumps(image, indent=2))
    assert agents.registry(asked=False) == image
    trouble = agents.published_trouble()
    assert "is not the one agents.json holds" in trouble
    assert trouble in capsys.readouterr().err


def test_an_addition_that_cannot_be_read_is_said_and_the_image_alone_is_used(found, data_dir):
    write(agents.published_file(), "not json")
    assert agents.registry(asked=False) == json.loads(agents.FILE.read_text(encoding="utf-8"))
    assert "cannot be read" in agents.published_trouble()


def test_an_addition_that_would_repeat_a_name_is_said_and_not_used(found, data_dir):
    first = agents.registry(asked=False)[0]
    twin = {**first, "id": "twin", "did": "did:web:tesserae.social:ids:twin", "room": "twin",
            "bond": "twin-1"}
    write(agents.published_file(), json.dumps([{"entry": twin, "bundle": "x"}]))
    write(data_dir / "foundings" / "twin" / "founded.json", "{}")
    assert agents.by_id("twin") is None
    assert "two agents share the commons_name" in agents.published_trouble()


def test_the_same_id_is_never_added_twice(found, data_dir, monkeypatch):
    to_the_bundle(found, data_dir, monkeypatch)
    entry = agents.published_entry_of(ID)
    with pytest.raises(agents.RegistryError, match="already"):
        agents.add_published(entry, "x")


def test_an_agent_founded_with_no_deploy_is_in_the_backup_with_the_addition(
        found, data_dir, monkeypatch, hearth):
    to_the_bundle(found, data_dir, monkeypatch)
    monkeypatch.setattr(found, "identity_at_address", lambda agent_id: bundle_identity(data_dir))
    found.run(ID, "finish")
    assert ID in [one["id"] for one in agents.registry()]
    # the hearth started before it was founded: its trees are taken beside the foundings
    assert hearth.staged_trees() == ("foundings", agents.PUBLISHED, "packets/" + ID,
                                     "keys/" + ID)


# ---- step 3: what the mirror is served ------------------------------------------------------

def test_nothing_is_served_for_the_mirror_while_publishing_by_it_is_off(
        found, data_dir, monkeypatch, visitor):
    to_the_bundle(found, data_dir, monkeypatch)
    assert found.PUBLISH_BY_MIRROR is False
    assert visitor.get("/commons/published/agents.json").status_code == 404
    assert visitor.get(f"/commons/published/{ID}/did.json").status_code == 404


def test_with_it_on_the_bundle_is_served_byte_for_byte_until_finished(
        found, data_dir, monkeypatch, visitor):
    to_the_bundle(found, data_dir, monkeypatch)
    monkeypatch.setattr(found, "PUBLISH_BY_MIRROR", True)
    bundle = data_dir / "foundings" / ID / "publish"
    assert visitor.get("/commons/published/agents.json").data == (
        bundle / "agents.json").read_bytes()
    assert visitor.get(f"/commons/published/{ID}/did.json").data == bundle_identity(data_dir)
    assert visitor.get("/commons/published/first/did.json").status_code == 404
    # the served registry is what the mirror's own check takes: the image's, one added
    import publish_identity
    entry = publish_identity.checked_registry(
        visitor.get("/commons/published/agents.json").data,
        publish_identity.written(agents.registry(asked=False)))
    assert entry["id"] == ID
    monkeypatch.setattr(found, "identity_at_address", lambda agent_id: bundle_identity(data_dir))
    found.run(ID, "finish")
    assert visitor.get("/commons/published/agents.json").status_code == 404
