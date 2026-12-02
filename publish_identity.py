"""The mirror's publish step: a new agent's identity and registry entry, taken from the hearth.

found-from-tides.md, "Publishing without the laptop" (the founder's decision of 2 December
2026, choice 4: the mirror publishes by itself, with its checks; the laptop stays the
fallback). Run by .github/workflows/mirror.yml at each of its runs, in its checkout of the
repository, with the standard library alone:

    python publish_identity.py https://hearth.tesserae.social

The hearth serves two things while a founding is published and not yet finished, and
nothing at those addresses at any other time:

    /commons/published/agents.json        the registry as it is to be: agents.json with one
                                          entry added at the end
    /commons/published/<id>/did.json      the new agent's identity

This writes ids/<id>/did.json and agents.json into the checkout, and the workflow commits
them as "identity: <id>" and pushes. It never changes or deletes an identity, and it refuses
- and writes nothing - unless every check holds:

  1. agents.json from the hearth is the repository's list with exactly one entry added at
     the end, every earlier entry the same, and the repository's file in the form the hearth
     writes (so that no earlier entry's bytes move);
  2. the new id is an id, is no agent's already, and ids/<id>/ is not there yet;
  3. did.json has only the fields an agent's identity has, its id is
     did:web:tesserae.social:ids:<id> and the entry's did, and its key is a 32-byte Ed25519
     key;
  4. no more than 4 identities were published in the last 7 days by the git log, so that
     this one is at most the fifth.

Exit 0 with nothing written where nothing waits (a 404), 0 with the two files written once
published, and 1 for a refusal, which the job log says in full. The hearth holds no key to
the repository; the identity can only be changed or taken back by a commit by hand.
"""

import base64
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

DOMAIN = "tesserae.social"
ID = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")  # as agents.ID
SUBJECT = "identity: "  # the commit subject the workflow writes, and the count reads
MOST_A_WEEK = 5
DAYS = 7

# The fields an agent's identity has (cut_keys.cut), and its one key's.
FIELDS = {"@context", "id", "kind", "provenance", "verificationMethod", "created"}
KEY_FIELDS = {"id", "type", "controller", "publicKeyBase64"}


class Refused(Exception):
    """A check did not hold. Nothing is written."""


def fetch(url):
    """The body at a URL, or None for a 404. Anything else is a refusal."""
    try:
        with urllib.request.urlopen(urllib.request.Request(
                url, headers={"Cache-Control": "no-cache"}), timeout=60) as answer:
            return answer.read()
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise Refused("%s answered %d" % (url, error.code)) from None
    except (urllib.error.URLError, OSError) as error:
        raise Refused("%s could not be reached: %s" % (url, error)) from None


def written(entries):
    """A registry in the form the hearth writes it (found_agent.step_publish)."""
    return json.dumps(entries, indent=2, ensure_ascii=False) + "\n"


def checked_registry(fetched, held_text):
    """The new entry, where the fetched registry is the held one with one entry added."""
    try:
        new = json.loads(fetched.decode("utf-8"))
        old = json.loads(held_text)
    except ValueError:
        raise Refused("agents.json, the hearth's or the repository's, is not JSON") from None
    if fetched.decode("utf-8") != written(new):
        raise Refused("the hearth's agents.json is not in the form the hearth writes")
    if held_text != written(old):
        raise Refused("the repository's agents.json is not in the form the hearth writes")
    if not isinstance(new, list) or not isinstance(old, list) or len(new) != len(old) + 1:
        raise Refused("the hearth's agents.json is not the repository's with one entry added")
    if new[:-1] != old:
        raise Refused("the hearth's agents.json changes an entry the repository holds")
    entry = new[-1]
    if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) \
            or not ID.fullmatch(entry["id"]):
        raise Refused("the added entry has no id")
    if any(one.get("id") == entry["id"] for one in old):
        raise Refused("the added entry's id is an agent's already")
    return entry


def checked_identity(fetched, entry):
    """The identity's own checks: only known fields, its id, its key."""
    try:
        document = json.loads(fetched.decode("utf-8"))
    except ValueError:
        raise Refused("did.json is not JSON") from None
    did = "did:web:%s:ids:%s" % (DOMAIN, entry["id"])
    if not isinstance(document, dict) or set(document) - FIELDS:
        raise Refused("did.json has fields an identity here does not have")
    if document.get("id") != did or entry.get("did") != did:
        raise Refused("did.json's id is not %s, or not the entry's" % did)
    if document.get("kind") != "agent":
        raise Refused("did.json is not an agent's")
    methods = document.get("verificationMethod")
    if not isinstance(methods, list) or len(methods) != 1 or not isinstance(methods[0], dict) \
            or set(methods[0]) != KEY_FIELDS:
        raise Refused("did.json does not name one key")
    key = methods[0]
    if key["id"] != did + "#key-1" or key["controller"] != did \
            or key["type"] != "Ed25519VerificationKey2020":
        raise Refused("did.json's key is not named as an agent's is")
    try:
        raw = base64.b64decode(key["publicKeyBase64"], validate=True)
    except (ValueError, TypeError):
        raw = b""
    if len(raw) != 32:
        raise Refused("did.json's key is not a 32-byte Ed25519 key")


def published_lately(repo):
    """How many identities the git log says were published in the last DAYS days."""
    said = subprocess.run(["git", "log", "--since=%d days ago" % DAYS, "--format=%s"],
                          cwd=repo, capture_output=True, text=True, check=True).stdout
    return sum(line.startswith(SUBJECT) for line in said.splitlines())


def publish(hearth, repo=".", get=fetch):
    """Check and write what waits: the id written, or None where nothing waits."""
    repo = Path(repo)
    registry = get(hearth.rstrip("/") + "/commons/published/agents.json")
    if registry is None:
        return None
    entry = checked_registry(registry, (repo / "agents.json").read_text(encoding="utf-8"))
    agent_id = entry["id"]
    there = repo / "ids" / agent_id
    if there.exists():
        raise Refused("ids/%s/ is there already; an identity is never changed" % agent_id)
    identity = get(hearth.rstrip("/") + "/commons/published/%s/did.json" % agent_id)
    if identity is None:
        raise Refused("the hearth serves no did.json for %s" % agent_id)
    checked_identity(identity, entry)
    if published_lately(repo) >= MOST_A_WEEK:
        raise Refused("%d identities were published in the last %d days, the most there may be"
                      % (MOST_A_WEEK, DAYS))
    there.mkdir(parents=True)
    (there / "did.json").write_bytes(identity)
    (repo / "agents.json").write_bytes(registry)
    return agent_id


def main(args):
    if len(args) != 1:
        print("Say the hearth: python publish_identity.py https://hearth.tesserae.social")
        return 1
    try:
        agent_id = publish(args[0])
    except Refused as refused:
        print("Not published: %s. Nothing was written." % refused)
        return 1
    if agent_id is None:
        print("No identity waits to be published.")
    else:
        print("Published: ids/%s/did.json and agents.json." % agent_id)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
