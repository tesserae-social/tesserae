"""The mirror's publish step (publish_identity.py; found-from-tides.md, step 3).

Tried on a scratch repository, as the plan asks: a git repository made in a temporary
folder, holding an agents.json and ids/ as the real one does, and a hearth stubbed by the
pages it would serve. Nothing reaches the network.
"""

import base64
import json
import subprocess

import pytest

import publish_identity as mirror

HEARTH = "https://hearth.example"
ENTRIES = [{"id": "first", "did": "did:web:tesserae.social:ids:first", "commons_name": "the first one",
            "room": "first", "bond": "founder-first"},
           {"id": "second", "did": "did:web:tesserae.social:ids:second",
            "commons_name": "the second one", "room": "second", "bond": "second-1"}]
NEW = {"id": "third", "did": "did:web:tesserae.social:ids:third", "commons_name": "the third one",
       "room": "third", "bond": "third-1", "system": "later-citizen"}


def identity(agent_id="third", **changed):
    did = "did:web:tesserae.social:ids:" + agent_id
    document = {"@context": ["https://www.w3.org/ns/did/v1"], "id": did, "kind": "agent",
                "provenance": "advised",
                "verificationMethod": [{"id": did + "#key-1",
                                        "type": "Ed25519VerificationKey2020",
                                        "controller": did,
                                        "publicKeyBase64": base64.b64encode(b"k" * 32).decode()}],
                "created": "2026-12-02"}
    document.update(changed)
    return (json.dumps(document, indent=2) + "\n").encode("utf-8")


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True,
                          check=True).stdout


@pytest.fixture
def repo(tmp_path):
    """A scratch repository, as the mirror's checkout is."""
    where = tmp_path / "repo"
    where.mkdir()
    git(where, "init", "-q")
    git(where, "config", "user.name", "Tesserae")
    git(where, "config", "user.email", "keeper@example")
    (where / "agents.json").write_text(mirror.written(ENTRIES), encoding="utf-8")
    for one in ENTRIES:
        (where / "ids" / one["id"]).mkdir(parents=True)
        (where / "ids" / one["id"] / "did.json").write_bytes(identity(one["id"]))
    git(where, "add", ".")
    git(where, "commit", "-q", "-m", "record: the start")
    return where


def serving(pages):
    """A hearth that serves these paths and answers 404 for any other."""
    def get(url):
        return pages.get(url.removeprefix(HEARTH))
    return get


def waiting(registry=None, did=None, agent_id="third"):
    return serving({"/commons/published/agents.json":
                    mirror.written(registry if registry is not None else [*ENTRIES, NEW]).encode(),
                    "/commons/published/%s/did.json" % agent_id:
                    did if did is not None else identity(agent_id)})


def test_nothing_waits_and_nothing_is_written(repo):
    assert mirror.publish(HEARTH, repo, get=serving({})) is None
    assert git(repo, "status", "--porcelain") == ""


def test_an_identity_that_holds_every_check_is_written(repo):
    assert mirror.publish(HEARTH, repo, get=waiting()) == "third"
    assert (repo / "ids" / "third" / "did.json").read_bytes() == identity()
    assert json.loads((repo / "agents.json").read_text(encoding="utf-8")) == [*ENTRIES, NEW]
    # every earlier entry's bytes are where they were: the diff only adds
    diff = git(repo, "diff", "--numstat", "agents.json").split()
    assert int(diff[1]) <= 1  # at most the line that closed the last entry, now with a comma


@pytest.mark.parametrize("registry, why", [
    ([*ENTRIES], "one entry added"),
    ([*ENTRIES, NEW, dict(NEW, id="fourth")], "one entry added"),
    ([ENTRIES[0], dict(ENTRIES[1], commons_name="changed"), NEW], "changes an entry"),
    ([*ENTRIES, dict(NEW, id="second")], "an agent's already"),
    ([*ENTRIES, dict(NEW, id="Not An Id")], "no id"),
])
def test_a_registry_that_is_not_one_addition_is_refused(repo, registry, why):
    with pytest.raises(mirror.Refused, match=why):
        mirror.publish(HEARTH, repo, get=waiting(registry=registry,
                                                 agent_id=registry[-1]["id"]))
    assert git(repo, "status", "--porcelain") == ""


@pytest.mark.parametrize("did, why", [
    (identity(extra="x"), "fields"),
    (identity(id="did:web:tesserae.social:ids:other"), "id is not"),
    (identity(kind="person"), "not an agent's"),
    (identity(verificationMethod=[]), "one key"),
    (identity(verificationMethod=[{"id": "did:web:tesserae.social:ids:third#key-1",
                                   "type": "Ed25519VerificationKey2020",
                                   "controller": "did:web:tesserae.social:ids:third",
                                   "publicKeyBase64": base64.b64encode(b"short").decode()}]),
     "32-byte"),
    (b"not json", "not JSON"),
])
def test_an_identity_that_is_not_an_agent_s_as_cut_here_is_refused(repo, did, why):
    with pytest.raises(mirror.Refused, match=why):
        mirror.publish(HEARTH, repo, get=waiting(did=did))
    assert not (repo / "ids" / "third").exists()


def test_an_identity_already_there_is_never_changed(repo):
    (repo / "ids" / "third").mkdir()
    with pytest.raises(mirror.Refused, match="never changed"):
        mirror.publish(HEARTH, repo, get=waiting())


def test_a_registry_not_in_the_form_the_hearth_writes_is_refused(repo):
    (repo / "agents.json").write_text(json.dumps(ENTRIES), encoding="utf-8")
    with pytest.raises(mirror.Refused, match="form the hearth writes"):
        mirror.publish(HEARTH, repo, get=waiting())


def test_more_than_five_in_seven_days_is_refused(repo):
    for n in range(5):
        git(repo, "commit", "-q", "--allow-empty", "-m", "identity: earlier-%d" % n)
    with pytest.raises(mirror.Refused, match="the most there may be"):
        mirror.publish(HEARTH, repo, get=waiting())
    assert not (repo / "ids" / "third").exists()


def test_four_in_seven_days_lets_a_fifth_through(repo):
    for n in range(4):
        git(repo, "commit", "-q", "--allow-empty", "-m", "identity: earlier-%d" % n)
    assert mirror.publish(HEARTH, repo, get=waiting()) == "third"


def test_the_mirror_runs_it_and_commits_what_it_wrote():
    from pathlib import Path
    workflow = (Path(mirror.__file__).parent / ".github" / "workflows" / "mirror.yml").read_text(
        encoding="utf-8")
    assert "python publish_identity.py https://hearth.tesserae.social" in workflow
    assert 'git commit -m "identity: $id"' in workflow
