"""A restore wakes each agent as it was woken (the founder's request of 30 November 2026).

Every file on the host that decides how an agent wakes, or whether it does, is in the nightly
encrypted backup, and a restore brings each back byte for byte: above all model-changes.json,
without which the first one would wake on the model it was founded with. Here a backup is made,
opened by restore_backup.py as the founder opens it, and an agent is woken from what came out.
"""

import io
import json
import re
import sys
import tarfile

import agents
import model_change
from conftest import REPO, Turn, load, write, write_json
from test_backup import KEY, NAME, bucket, run_restore  # noqa: F401 - bucket is a fixture

NEW = "claude-sonnet-5-5"

# What a waking reads off the disk to know how, and whether, it wakes: each by its name there.
DECIDES = {
    "model-changes.json": {"first": [{"model": NEW, "on": "2026-10-01", "from":
                                      "claude-sonnet-4-5",
                                      "set_at": "2026-09-30T09-00-00Z"}]},
    "spending/spending-2026-10-15.jsonl": {"who": "first", "model": NEW, "dollars": 0.25},
    "seasons/first.json": {"since": "2026-10-01", "set": {}, "known": []},
    "askings/agents/first.json": {"answers": {}},
    "packets/first/rhythm.json": {"rhythm": "daily", "at": "dawn",
                                  "timezone": "America/New_York"},
    "packets/first/reflection-time.json": {"day": "sunday", "at": "sunset"},
    "packets/first/preferences.json": {"reflection": "private"},
    "packets/first/pause.json": {"until": "letter", "since": "2026-10-01T09-00-00Z"},
    "packets/first/tide-stop.json": {"since": "2026-10-01T09-00-00Z"},
    "packets/first/door.json": {"state": "open", "room": 3, "set_at": "2026-10-01T09:00:00Z"},
    "packets/first/door-agents.json": {"state": "closed", "room": None,
                                       "set_at": "2026-10-01T09:00:00Z"},
    "packets/first/name.json": {"names": []},
}


def restored(hearth, bucket, clock, tmp_path):
    """One backup, taken as it is each night, and opened into an empty folder."""
    said = hearth.back_up(clock.at)
    assert " backed up" in said, said
    archive = tmp_path / NAME
    archive.write_bytes(bucket.objects["backups/" + NAME])
    key_file = tmp_path / "backup.key"
    key_file.write_text(KEY + "\n", encoding="utf-8")
    out = tmp_path / "restored"
    done = run_restore(str(archive), str(key_file), str(out))
    assert done.returncode == 0, done.stdout + done.stderr
    return out


def test_every_file_that_decides_how_an_agent_wakes_comes_back(
        hearth, bucket, packet, commons, data_dir, clock, tmp_path):
    for name, held in DECIDES.items():
        write_json(data_dir / name, held)
    write(data_dir / "private-words.txt", "a made-up word\n")
    out = restored(hearth, bucket, clock, tmp_path)
    for name in [*DECIDES, "private-words.txt"]:
        assert (out / name).read_bytes() == (data_dir / name).read_bytes(), name


def test_after_a_restore_the_first_one_wakes_on_the_model_it_was_on(
        hearth, bucket, packet, commons, room, data_dir, clock, tmp_path, monkeypatch):
    write_json(data_dir / "model-changes.json", DECIDES["model-changes.json"])
    out = restored(hearth, bucket, clock, tmp_path)
    assert agents.first()["model"] != NEW  # the registry says the model it was founded with

    def woken(where):
        monkeypatch.setenv("DATA_DIR", str(where))
        attend = load("attend")
        clock.pin(attend, monkeypatch)
        turn = Turn("")
        monkeypatch.setattr(attend, "Anthropic", turn.client)
        monkeypatch.setattr(sys, "argv", ["attend.py", "--tide"])
        attend.main()
        clock.shift(minutes=5)
        sys.modules.pop("attend", None)
        return turn.asked[-1]["model"]

    assert woken(out) == NEW
    (out / "model-changes.json").unlink()  # as every restore was, before
    assert woken(out) == agents.first()["model"]


def test_after_a_restore_a_spent_day_is_still_spent(
        hearth, bucket, packet, commons, data_dir, clock, tmp_path, monkeypatch):
    import spending
    day = spending.today(clock.at)
    write(data_dir / "spending" / ("spending-%s.jsonl" % day),
          json.dumps({"who": "first", "model": NEW, "dollars": 1.25}) + "\n")
    out = restored(hearth, bucket, clock, tmp_path)
    monkeypatch.setenv("DATA_DIR", str(out))
    assert spending.spent_out("first", clock.at)


def test_they_are_in_the_backup_and_never_in_a_copy(hearth, packet, commons, data_dir):
    import zipfile
    write_json(data_dir / "model-changes.json", DECIDES["model-changes.json"])
    write(data_dir / "spending" / "spending-2026-10-15.jsonl", "{}\n")
    with tarfile.open(fileobj=io.BytesIO(hearth.backup_archive()), mode="r:gz") as bundle:
        names = bundle.getnames()
    assert "model-changes.json" in names and "spending/spending-2026-10-15.jsonl" in names
    with zipfile.ZipFile(hearth.export_zip()) as copy:
        assert not any(name.startswith(("model-changes", "spending")) for name in copy.namelist())


# Files at the root of the data disk that are in no backup, each with why.
NOT_IN_A_BACKUP = {
    "tokens": "links that work once: a restore brings back no live link",
    "backup.log": "what the backups did; decides no waking",
    "mail.log": "what emails went; decides no waking",
    "email-round.json": "the day the older emails went",
    "digest-round.json": "the day the digest went",
    "acts-written.json": "which day's line of acts was written",
    "ledger-watch.json": "what the ledger last saw; it begins again",
    "signed-out.json": "sign-ins signed out of, for 14 days (audit-fixes)",
    "mirror-seen.json": "when the mirror last took a page; decides no waking (keeper-morning)",
}


def test_every_place_the_code_keeps_on_the_disk_is_in_the_backup_or_left_out_with_a_reason(hearth):
    """Read from the code itself: a new file at the root of the disk must be put in one list."""
    found = set()
    for path in REPO.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        found |= set(re.findall(r'(?:\bDATA|\bdata\(\)) / "([a-z0-9.\-]+)"', text))
    found |= {model_change.KEPT_NAME, "spending", "mail.log", "foundings"}
    trees = {tree.split("/")[0] for tree in hearth.BACKUP_TREES} | {"foundings"}
    # "ids" is only ever looked for on the disk, never written there (found_agent.step_keys)
    assert found - trees - set(NOT_IN_A_BACKUP) - {"ids"} == set()
