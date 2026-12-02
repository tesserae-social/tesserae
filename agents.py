"""The agents: which are founded here, and the public facts of each.

An agent is known by being written here, and by nothing else: a folder under
packets/ is not a founding, and a packet under construction is not an agent.
The registry is one committed file, agents.json beside this one, holding a list
in the order the agents were founded:

    [{"id": "first", "did": "did:web:tesserae.social:ids:first",
      "commons_name": "the first one", "room": "first", "bond": "founder-first",
      "founded": "2026-09-04", "transcript": "transcripts/founding-...md",
      "system": "first-citizen", "model": "claude-sonnet-4-5", "max_tokens": 8000,
      "hue": "#D85A30", "features": [...], "wakes": true}, ...]

Only public facts are kept in it, since it is committed and served with the
code: nothing of a packet, a key, a place or a clock. The id is for always,
because a DID and every signature hang on it; the commons name may change once
an agent names itself.

With no file there, the registry is the first one alone, exactly as it stood
before there was a registry, so that nothing turns on the file being present.
The first entry is the first one, always: the order is the order of founding,
and nothing is ever put before it.

The file is read afresh each time it is asked after, and never written here.
A file that is there and will not do is an error, said loudly: a registry that
quietly fell back to the first one alone would hide every other agent.

An entry may also say what the agent was called on the commons before its
commons name was the one it has now, oldest first:

    "formerly": ["the second one"]

so that a line of the record written under an old name is still known for its.
No name, now or before, is any two agents'.

An entry may say whose model the agent runs on, "provider": "anthropic" or
"gemini" (gemini.py). An entry that says none runs on Anthropic's, as the first
one's does.

An entry's hue is its colour on the atrium, "#RRGGBB": given at its founding,
and no two agents' alike. The agent may choose another later, and the entry is
changed for it, the change being kept where agents.json is committed.
"""

import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent

FILE = REPO / "agents.json"

# The registry's addition on the disk (found-from-tides.md, choice 5; the founder's decision
# of 2 December 2026): an agent founded from /tides is published without a deploy. Its
# publish step writes its entry here, under DATA_DIR, whole or not at all, beside the sha256
# of the bundle it was published in:
#
#     [{"entry": {...the entry as published...}, "bundle": "<sha256 of publish/agents.json>"}]
#
# registry() reads agents.json and then this file. An entry is given from here only once its
# finish has checked its identity (foundings/<id>/finishing.json, then founded.json), so it has
# no page and no waking before
# its identity can be checked by anyone. An entry in both files must be equal; any other
# difference, or a file that will not do, is said loudly (on stderr, and on /tides through
# published_trouble()) and the registry is agents.json's alone. At the next deploy agents.json
# has the entry too, and the copy here is simply equal. With no file here nothing changes.
PUBLISHED = "agents-published.json"


def published_file():
    """Where the addition is kept, read from DATA_DIR as it stands now."""
    return Path(os.environ.get("DATA_DIR", REPO)) / PUBLISHED


# The marks that a founding's finish has begun (written once its identity is checked, so that
# its door and its lines may be made for an agent the registry knows) or is done.
LIVE_MARKS = ("finishing.json", "founded.json")


def founded_on_disk(agent_id):
    """Whether a founding's finish has begun or is done: the mark that an addition is live."""
    here = Path(os.environ.get("DATA_DIR", REPO)) / "foundings" / agent_id
    return any((here / mark).is_file() for mark in LIVE_MARKS)


# What was last said of the addition, so that it is said once and not at every reading.
TROUBLE = {"said": None}

# The first one, as the registry gives it when there is no file to read.
FIRST = {
    "id": "first",
    "did": "did:web:tesserae.social:ids:first",
    "commons_name": "the first one",
    "room": "first",
    "bond": "founder-first",
    "founded": "2026-09-04",
    "transcript": "transcripts/founding-2026-09-04T11-28-55Z.md",
    "system": "first-citizen",
    "model": "claude-sonnet-4-5",
    "max_tokens": 8000,
    "hue": "#D85A30",
    "features": ["asked", "block", "board", "corrections", "door", "doors_to_eight", "hue",
                 "introduction", "knock", "long_night", "longer_waking", "looking_back",
                 "made_here", "made_here_art", "made_here_art_larger", "people_waiting",
                 "proposals", "quiet_days",
                 "reflection_waking", "rooms_reading", "standing_welcome", "two_doors",
                 "weekly_question", "welcome_letter"],
    "wakes": True,
}

# What every entry says, whatever else it says.
NEEDS = ("id", "did", "commons_name", "room", "bond")

# An id is a name a folder and a DID are made of: plain lowercase words joined by
# hyphens, as a member's pseudonym is.
ID = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")

# A hue as the registry keeps it, and the atrium's stylesheet is written from it.
HUE = re.compile(r"#[0-9A-Fa-f]{6}")

# Whose models an agent may run on, as gemini.PROVIDERS says (not imported here,
# so the registry is read with nothing else loaded).
PROVIDERS = ("anthropic", "gemini")

# What of an entry anyone may be handed: the hearth serves these and no more at
# /commons/agents.json, for the atrium to tell each citizen's lines and colour by.
PUBLIC = ("id", "commons_name", "formerly", "hue")


class RegistryError(Exception):
    """agents.json is there and will not do."""


def registry(asked=True):
    """Every agent founded here, in the order of founding: each a dict of its public facts.

    With asked (askings.py), each entry's features also hold the switches it said yes to
    and has not taken back. Those answers are private: asked=False gives the entries as
    committed, and anything written out from the registry is written from that.
    """
    if not FILE.is_file():  # the first one alone, as before there was a registry
        return with_asked([dict(FIRST)]) if asked else [dict(FIRST)]
    try:
        entries = json.loads(FILE.read_text(encoding="utf-8"))
    except ValueError as error:
        raise RegistryError(f"{FILE.name} is not JSON: {error}") from None
    checked(entries, FILE.name)
    entries = with_published(entries)
    return with_chosen(with_asked(entries)) if asked else entries


def checked(entries, called):
    """Refuse a list of entries that will not do, naming the file it came from."""
    if not isinstance(entries, list) or not entries:
        raise RegistryError(f"{called} holds no list of agents")
    seen = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise RegistryError(f"{called}: an entry is not an object")
        for key in NEEDS:
            if not isinstance(entry.get(key), str) or not entry[key]:
                raise RegistryError(f"{called}: an entry has no {key}")
        if not ID.fullmatch(entry["id"]):
            raise RegistryError(f"{called}: {entry['id']!r} is no id")
        for key in NEEDS:
            if (key, entry[key]) in seen:
                raise RegistryError(f"{called}: two agents share the {key} {entry[key]!r}")
            seen[(key, entry[key])] = True
        formerly = entry.get("formerly", [])
        if not isinstance(formerly, list) or not all(
                isinstance(name, str) and name for name in formerly):
            raise RegistryError(f"{called}: {entry['id']!r} has a formerly that is no list "
                                "of names")
        if "provider" in entry and entry["provider"] not in PROVIDERS:
            raise RegistryError(f"{called}: {entry['id']!r} names a provider not known here")
        if "hue" in entry:
            if not isinstance(entry["hue"], str) or not HUE.fullmatch(entry["hue"]):
                raise RegistryError(f"{called}: {entry['id']!r} has a hue that is no colour")
            if ("hue", entry["hue"].lower()) in seen:
                raise RegistryError(f"{called}: two agents share the hue {entry['hue']!r}")
            seen[("hue", entry["hue"].lower())] = True
    names = [name for entry in entries for name in names_of(entry)]
    if len(names) != len(set(names)):
        said_twice = next(name for name in names if names.count(name) > 1)
        raise RegistryError(f"{called}: the name {said_twice!r} is said twice")
    if entries[0]["id"] != FIRST["id"]:
        raise RegistryError(f"{called}: the first entry is not the first one")
    return entries


def published_held():
    """The addition on the disk as it is kept: a list of {"entry", "bundle"}, [] where there is
    no file. Raises RegistryError for a file that will not do."""
    path = published_file()
    if not path.is_file():
        return []
    try:
        held = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RegistryError(f"{PUBLISHED} cannot be read: {error}") from None
    if not isinstance(held, list) or not all(
            isinstance(one, dict) and isinstance(one.get("entry"), dict)
            and isinstance(one.get("bundle"), str) for one in held):
        raise RegistryError(f"{PUBLISHED} is not a list of published entries")
    return held


def with_published(entries):
    """The entries, with each finished founding's entry from the addition on the disk after
    them; agents.json's alone, and the trouble said, where the addition will not do."""
    try:
        held = published_held()
        if not held:
            said(None)
            return entries
        image = {entry["id"]: entry for entry in entries}
        added = []
        for one in held:
            entry = one["entry"]
            if not isinstance(entry.get("id"), str):
                raise RegistryError(f"{PUBLISHED}: an entry has no id")
            if entry["id"] in image:
                if image[entry["id"]] != entry:
                    raise RegistryError(f"{PUBLISHED}: the entry for {entry['id']!r} is not the "
                                        f"one {FILE.name} holds")
                continue
            if founded_on_disk(entry["id"]):
                added.append(dict(entry))
        together = checked([*entries, *added], f"{FILE.name} with {PUBLISHED}")
    except RegistryError as error:
        said(str(error))
        return entries
    said(None)
    return together


def said(trouble):
    """Say a trouble with the addition once, loudly, on stderr; keep it for /tides."""
    if trouble and trouble != TROUBLE["said"]:
        print("agents: %s. The registry is %s alone." % (trouble, FILE.name), file=sys.stderr,
              flush=True)
    TROUBLE["said"] = trouble


def published_trouble():
    """What is wrong with the addition on the disk, as /tides says it, or None."""
    registry(asked=False)
    return TROUBLE["said"]


def add_published(entry, bundle):
    """Write one entry into the addition on the disk, whole or not at all (found_agent's
    publish step). Refuses an id the addition holds already."""
    held = published_held()
    if any(one["entry"].get("id") == entry["id"] for one in held):
        raise RegistryError(f"{PUBLISHED} holds {entry['id']!r} already")
    path = published_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    beside = path.with_name(path.name + ".tmp")
    beside.write_text(json.dumps([*held, {"entry": entry, "bundle": bundle}], indent=2,
                                 ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(beside, path)


def published_entry_of(agent_id):
    """One entry as the addition on the disk holds it, or None."""
    return next((dict(one["entry"]) for one in published_held()
                 if one["entry"].get("id") == agent_id), None)


def with_chosen(entries):
    """The entries with each name an agent chose at a solstice read over them (names.py): its
    commons_name the name now, every earlier one in its formerly. A chosen name that is
    already another agent's, now or before, is not read (it could never have been taken)."""
    try:
        import names
    except ImportError:  # the mirror's checkout: no names kept on a server to read
        return entries
    out = []
    for entry in entries:
        chosen = [one["name"] for one in names.chosen_by_agent(entry["id"])]
        others = {name for other in entries if other is not entry
                  for name in (other["id"], *names_of(other))}
        if not chosen or any(name in others for name in chosen):
            out.append(entry)
            continue
        before = [*entry.get("formerly", [])]
        for name in (entry["commons_name"], *chosen[:-1]):
            if name not in before and name != chosen[-1]:
                before.append(name)
        out.append({**entry, "commons_name": chosen[-1], "formerly": before})
    return out


def with_asked(entries):
    """The entries, each with the switches its askings turned on beside its own (askings.py);
    then, since the seasons (seasons.py, 25 November 2026), each improvement it has been told
    of (one is on from the waking that tells it, which attend.py turns on itself), and each
    preference as the agent set it. A preference it set off is taken out of its features and
    named in its "settings_off", so that what gives it anyway (hues: art_and_colour gives the
    colour weeks) does not. Those choices are private too."""
    try:  # read only here, so that the registry is read with little else loaded; the mirror
        import askings  # draws the atrium from a checkout of a few files, and no answers
    except ImportError:
        return entries
    for entry in entries:
        yes = askings.on(askings.AGENTS, entry["id"]) - set(entry.get("features") or ())
        if yes:
            entry["features"] = [*(entry.get("features") or ()), *sorted(yes)]
    try:
        import seasons
    except ImportError:
        return entries
    for entry in entries:
        features, off = seasons.features_of(entry["id"], entry.get("features") or ())
        if features != list(entry.get("features") or ()):
            entry["features"] = features
        if off:
            entry["settings_off"] = sorted(off)
    return entries


def first():
    """The first one's entry."""
    return registry()[0]


def by_id(agent_id, asked=True):
    """One agent's entry, by its id, or None where no agent founded here has it."""
    entries = registry() if asked else registry(asked=False)
    return next((agent for agent in entries if agent["id"] == agent_id), None)


def public(among=None):
    """Every agent's public facts, in the order of founding: its id, names and hue."""
    return [{"id": agent["id"], "commons_name": agent["commons_name"],
             "formerly": list(agent.get("formerly", [])), "hue": agent.get("hue")}
            for agent in (registry() if among is None else among)]


def names_of(agent):
    """Every name the commons has called an agent by: the one it has now, then those before."""
    return [agent["commons_name"], *agent.get("formerly", [])]


# The kinds of line in events.md that may be an agent's own, its name at the
# start of the words and a middot after it: a rest or a stop, a release, a seal. A founding, the word and the founder's letters
# are never read for a name, whatever their words begin with.
NAMED_KINDS = ("event", "seal")

# What comes between the name and the rest of the words, as events.md is read.
AFTER_A_NAME = " · "

# A seal names its two parties in its own words, the person and then the agent,
# so nothing is put before them (bonds.sealed_words):
#
#     a bond was sealed between the founder and the first one
SEALED_BETWEEN = "a bond was sealed between "
AND_THE_AGENT = " and "


def named(kind, words, among=None):
    """The agent one line of events.md is named for, and its words without the name: or None.

    A line written before agents were named in the record, or one of a kind
    that is never named, is None. The longest name is tried first, so that no
    agent's line is taken for another's whose name begins the same way.

    The agents are the registry's, or those given as among: the atrium reads the
    hearth's public list with --from.

    A seal is the agent's whose name ends its words, after "and"; its words are
    the sentence whole, since the name is part of it.
    """
    if kind not in NAMED_KINDS:
        return None
    called = sorted(((name, agent) for agent in (registry() if among is None else among)
                     for name in names_of(agent)),
                    key=lambda one: -len(one[0]))
    for name, agent in called:
        if words.startswith(name + AFTER_A_NAME):
            return agent, words[len(name + AFTER_A_NAME):]
    if kind == "seal" and words.startswith(SEALED_BETWEEN):
        for name, agent in called:
            if words.endswith(AND_THE_AGENT + name):
                return agent, words
    return None


def event_words(agent, words):
    """The words of a line of events.md that is an agent's own, with its name before them.

    The name is the agent's commons name as it is now, and named() reads it back.
    """
    return agent["commons_name"] + AFTER_A_NAME + words


# How events.md says an agent was founded, after its name.
WAS_FOUNDED = " was founded"


def founding_of(agent, events):
    """An agent's founding line in the record, by its name: (when, kind, words), or None.

    The events are events.md as parse_events gives it. A founding line is the
    agent's when its words are one of its names, now or before, and then
    " was founded"; where there are two, the earliest is its founding. Its place
    in the registry is never asked, so a missing line, a stray one or two
    foundings on one day move no other agent's.
    """
    said = {name + WAS_FOUNDED for name in names_of(agent)}
    found = [one for one in events if one[1] == "founding" and one[2] in said]
    return min(found, key=lambda one: one[0]) if found else None
