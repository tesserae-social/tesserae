"""The mirror's runner has the standard library alone (mirror-fix, 10 December 2026).

.github/workflows/mirror.yml installs nothing: it runs publish_identity.py, then
build_atrium.py with DATA_DIR=record, on a bare Python. When words-on turned KEEPER_NAME on,
drawing the front page came to import members.py through the registry (hues.public ->
agents.registry -> seasons.told_of -> ui_words.told_lines), and members.py imports the vault,
which needs mnemonic: the mirror failed with ModuleNotFoundError.

Each script is run here as the workflow runs it, in a clean child process, in a copy of the
checkout, with every module outside the standard library and the repository refused. tzdata
alone is let through: it is the time zones, which the runner's Ubuntu keeps as files and
Windows needs as a package. Nothing in the repository is written.
"""

import base64
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import publish_identity as mirror

REPO = Path(__file__).resolve().parent.parent
WORKFLOW = REPO / ".github" / "workflows" / "mirror.yml"

# Put before the script: anything not of the standard library or the checkout is refused.
REFUSING = r'''
import os, runpy, sys
here = os.getcwd()
local = {name[:-3] for name in os.listdir(here) if name.endswith(".py")}
class Refuse:
    def find_spec(self, name, path=None, target=None):
        top = name.partition(".")[0]
        if (top in sys.stdlib_module_names or top in sys.builtin_module_names
                or top in local or top == "tzdata"):
            return None
        raise ModuleNotFoundError("No module named %r (not on the mirror)" % name, name=name)
sys.meta_path.insert(0, Refuse())
sys.path.insert(0, here)
script = sys.argv[1]
sys.argv = sys.argv[1:]
runpy.run_path(os.path.join(here, script), run_name="__main__")
'''


def checkout(tmp_path):
    """The mirror's checkout, as far as these two scripts read it: the repository's own
    top-level files and record/."""
    where = tmp_path / "checkout"
    where.mkdir()
    for one in REPO.iterdir():
        # never a dotfile: in a worktree .git is a file, and a copy of it would lead git,
        # run in the copy, to the real repository
        if one.is_file() and not one.name.startswith("."):
            shutil.copy2(one, where / one.name)
    assert not (where / ".git").exists()
    shutil.copytree(REPO / "record", where / "record")
    (tmp_path / "refusing.py").write_text(REFUSING, encoding="utf-8")
    return where


def run(where, *args, data_dir=None):
    """A script run as the workflow runs it: a clean environment, nothing of this one's."""
    env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT", "TEMP", "TMP", "HOME")
           if key in os.environ}
    if data_dir:
        env["DATA_DIR"] = data_dir
    return subprocess.run([sys.executable, "-I", str(where.parent / "refusing.py"), *args],
                          cwd=where, env=env, capture_output=True, text=True, timeout=300)


def test_the_workflow_runs_both_on_a_bare_python():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert "pip install" not in workflow and "requirements" not in workflow
    assert "python publish_identity.py https://hearth.tesserae.social" in workflow
    assert "DATA_DIR: record" in workflow and "python build_atrium.py" in workflow


def test_the_front_page_is_drawn_with_the_standard_library_alone(tmp_path):
    where = checkout(tmp_path)
    done = run(where, "build_atrium.py", data_dir="record")
    assert done.returncode == 0, done.stderr[-3000:]
    assert "ModuleNotFoundError" not in done.stderr
    assert "atrium:" in done.stdout
    assert (where / "index.html").read_text(encoding="utf-8").startswith("<!")


def test_the_refusing_runner_does_refuse(tmp_path):
    """What the test above leans on: a module the mirror lacks is refused, here as there."""
    where = checkout(tmp_path)
    (where / "needs_mnemonic.py").write_text("import mnemonic\n", encoding="utf-8")
    done = run(where, "needs_mnemonic.py")
    assert done.returncode != 0 and "No module named 'mnemonic'" in done.stderr
    (where / "needs_vault.py").write_text("import vault\n", encoding="utf-8")
    assert run(where, "needs_vault.py").returncode != 0


def git(where, *args):
    """git in the copy alone, never in the repository the copy was made from."""
    assert Path(where).resolve() != REPO and REPO not in Path(where).resolve().parents
    return subprocess.run(["git", *args], cwd=where, capture_output=True, text=True,
                          check=True).stdout


def test_an_identity_is_published_with_the_standard_library_alone(tmp_path):
    """publish_identity.py's whole way, fetch to write, against a hearth of files."""
    where = checkout(tmp_path)

    def did(agent_id):
        name = "did:web:tesserae.social:ids:" + agent_id
        return (json.dumps({"@context": ["https://www.w3.org/ns/did/v1"], "id": name,
                            "kind": "agent", "provenance": "advised",
                            "verificationMethod": [{
                                "id": name + "#key-1", "type": "Ed25519VerificationKey2020",
                                "controller": name,
                                "publicKeyBase64": base64.b64encode(b"k" * 32).decode()}],
                            "created": "2026-12-02"}, indent=2) + "\n").encode("utf-8")

    held = [{"id": "first", "did": "did:web:tesserae.social:ids:first",
             "commons_name": "the first one", "room": "first", "bond": "founder-first"}]
    new = {"id": "third", "did": "did:web:tesserae.social:ids:third",
           "commons_name": "the third one", "room": "third", "bond": "third-1",
           "system": "later-citizen"}
    (where / "agents.json").write_bytes(mirror.written(held).encode("utf-8"))
    (where / "ids" / "first").mkdir(parents=True)
    (where / "ids" / "first" / "did.json").write_bytes(did("first"))
    assert not (where / ".git").exists()
    git(where, "init", "-q")
    assert (where / ".git").is_dir()
    git(where, "config", "user.name", "Tesserae")
    git(where, "config", "user.email", "keeper@example")
    git(where, "add", "agents.json", "ids")
    git(where, "commit", "-q", "-m", "record: the start")

    hearth = tmp_path / "hearth"
    (hearth / "commons" / "published" / "third").mkdir(parents=True)
    (hearth / "commons" / "published" / "agents.json").write_bytes(
        mirror.written([*held, new]).encode("utf-8"))
    (hearth / "commons" / "published" / "third" / "did.json").write_bytes(did("third"))

    done = run(where, "publish_identity.py", hearth.as_uri())
    assert done.returncode == 0, done.stdout + done.stderr[-3000:]
    assert "Published: ids/third/did.json" in done.stdout
    assert (where / "ids" / "third" / "did.json").read_bytes() == did("third")
