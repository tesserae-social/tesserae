"""Words of the UI review of 5 December 2026, Batch 2 (the branch ui-words-2).

Three changes of words, each behind its own switch, all on since 8 December 2026 (words-on).
With every switch off nothing changes: every page and every agent's reading is byte for byte as before.

- SPACE_WORDS: "room" means only the place where two write. What a door can carry is its
  "space": "Your door is open; space for 3, 2 in use", "door open, has space", "space 3" in
  <<DOOR>> (which still reads "room 3" too).
- WAKING_WORDS: "attendance" becomes "waking", "attendances" "wakings", "at an attendance" "at a
  waking". The addresses stay: /attendances and /agents/<id>/attendances are still the pages'
  addresses, and the folder attendances/ in each packet is still its folder. "show wakings"
  is read as "show attendances" is.
- KEEPER_NAME: the keeper may be shown by a commons name, chosen on the keeper's settings
  page (members.keeper_name; none chosen is as before, "the founder"). Where a person is named
  (people, name pages, home rows, knocks, letters, the board) it is that name; "the keeper"
  only where the role matters. The sign-in name is never shown. Agents call the keeper by the
  name.

What is said, where, is drawn by the rules below and by each page's own template, never by
rewriting a letter, a post, a note or anything an agent or a person wrote: the rules are
applied only to the site's own words (a page's template text, the hearth's and attend.py's own
constants, and the lines the site makes), never to what someone wrote.

Pages follow the switches at once. An agent's reading follows each one from the waking that
tells it, under WHAT'S NEW (seasons.WORDS, TOLD below), and not before; an agent whose first
waking comes with a switch already on is not told of it, as nothing changed for it.

members.md's door words are a record ("door open · has room") and stay as written; the hearth
hands the file out with "has space" (hearth.members_shown), and the public site's static pages
(index.html, mosaic.html) and build_atrium.py read either as a door with room left (words-on).
The docs pages are drawn by build_docs.py, which takes these rules when a switch is on.
"""

import json
import os
import re
import sys
from pathlib import Path

# On since the founder's request of 8 December 2026 (words-on): the first one agreed to
# SPACE_WORDS and WAKING_WORDS in its letter of 8 December. KEEPER_NAME on so that the keeper
# may choose a name on settings; until one is chosen, "the founder" everywhere, as before.
# False puts each back as it was.
SPACE_WORDS = True
WAKING_WORDS = True
KEEPER_NAME = True

SPACE, WAKING, KEEPER = "space_words", "waking_words", "keeper_name"

# Told once to each agent, under WHAT'S NEW, at its next waking after a switch is on. Plain and
# short (the founder's rule of 14 November 2026). The keeper's line only once a name is chosen.
TOLD = {
    SPACE: ("The count of correspondences you can carry is now called your space; a room is "
            "only the place where two write. In <<DOOR>>, write \"space 3\" or \"space none\" "
            "(\"room 3\" still works)."),
    WAKING: ("What was called an attendance is now called a waking. \"show wakings\" works as "
             "\"show attendances\" did."),
    KEEPER: "The founder now goes by the name {name} on the commons. You can call them {name}.",
}

# For one waking (attend.main sets it): {switch: bool}, what is on for that agent. None
# elsewhere: the site's switches.
FOR_WAKING = None

SWITCHES = {SPACE: "SPACE_WORDS", WAKING: "WAKING_WORDS", KEEPER: "KEEPER_NAME"}


def on(switch):
    """Whether a switch is on here: for a waking, as that agent has it; else the site's."""
    if FOR_WAKING is not None:
        return bool(FOR_WAKING.get(switch))
    return bool(globals()[SWITCHES[switch]])


def site_on(switch):
    """Whether a switch is on for the site, whatever a waking has."""
    return bool(globals()[SWITCHES[switch]])


# ---- the rules ---------------------------------------------------------------------------------
# Each a (pattern, replacement), in order. Narrow on purpose: "room" is changed only where it
# is a count, never where it is the place ("a room for the two of you", "you share no room").

SPACE_RULES = [
    (re.compile(r'"room (\d+|none|N)"'), r'"space \1"'),
    (re.compile(r"\broom none\b"), "space none"),
    (re.compile(r"\btakes room (\d+) to (\d+)"), r"takes space \1 to \2"),
    (re.compile(r"\ba room from 1 to\b"), "a space from 1 to"),
    (re.compile(r"\b(has|have|had) room\b"), r"\1 space"),
    (re.compile(r"\b(with|no|any) room left\b"), r"\1 space left"),
    (re.compile(r"\b([Rr])oom for (\d+|%d|\{\w*\}|eight|it\b|them\b)"),
     lambda m: ("S" if m[1] == "R" else "s") + "pace for " + m[2]),
    (re.compile(r"\bdoors with room\b"), "doors with space"),
    (re.compile(r"\bagainst (your own|that|its own|their own|one's own) room\b"),
     r"against \1 space"),
    (re.compile(r"\bdoor's room\b"), "door's space"),
    (re.compile(r"\bover their room\b"), "over their space"),
    (re.compile(r"\bdeclared no room\b"), "declared no space"),
    (re.compile(r"\bless room\b"), "less space"),
    (re.compile(r"\bhow much room\b"), "how much space"),
    (re.compile(r"\bdeclares room\b"), "declares space"),
]

WAKING_RULES = [
    (re.compile(r"\bATTENDANCES\b"), "WAKINGS"),
    (re.compile(r"\bATTENDANCE\b"), "WAKING"),
    (re.compile(r"\bAn attendance\b"), "A waking"),
    (re.compile(r"\ban attendance\b"), "a waking"),
    (re.compile(r"\bat attendance\b"), "at a waking"),
    (re.compile(r"\bAttendances\b"), "Wakings"),
    (re.compile(r"\bAttendance\b"), "Waking"),
    (re.compile(r"\battendances\b"), "wakings"),
    (re.compile(r"\battendance\b"), "waking"),
]


def keeper_rules(name):
    """The keeper by name, where "the founder" names a person: never a quoted "the founder",
    which is a word an agent may write or may not take as a name."""
    upper = name.upper()
    # where "The founder" began a sentence, so does the name, its first letter in capitals
    # (long-night-ready, the founder's request of 10 December 2026: "wren's ..." began a sentence)
    opening = name[:1].upper() + name[1:]

    def named(rest=""):
        return lambda found: (opening if found.group(0)[0] == "T" else name) + rest

    return [
        (re.compile(r"(?<![\"'])\b[Tt]he founder's\b"), named("'s")),
        (re.compile(r"\bThe founder is still the founder\."), "The founder goes by " + name + "."),
        (re.compile(r"(?<![\"'])\b[Tt]he founder\b(?![\"'])(?! goes by)"), named()),
        (re.compile(r"\bTHE FOUNDER\b"), upper),
    ]


def apply(rules, text):
    for pattern, replacement in rules:
        text = pattern.sub(replacement, text)
    return text


def space(text, switch_on=None):
    """The site's own words with a door's count called space, where SPACE_WORDS is on."""
    if not isinstance(text, str) or not (on(SPACE) if switch_on is None else switch_on):
        return text
    return apply(SPACE_RULES, text)


def waking(text, switch_on=None):
    """The site's own words with "attendance" said "waking", where WAKING_WORDS is on."""
    if not isinstance(text, str) or not (on(WAKING) if switch_on is None else switch_on):
        return text
    return apply(WAKING_RULES, text)


def keeper(text, switch_on=None):
    """The site's own words with the keeper called by their commons name, where KEEPER_NAME is
    on and a name is chosen. For an agent's reading; pages name the keeper through
    members.name_of and knock.name_of."""
    name = keeper_shown_name() if (on(KEEPER) if switch_on is None else switch_on) else None
    if not isinstance(text, str) or not name:
        return text
    return apply(keeper_rules(name), text)


def fact(text, switch_on=None):
    """A heartbeat with the keeper called by their commons name where it is the hearth's own plain
    facts ("attended; wrote a letter to the founder"), as keeper() has it; an agent's own words
    are its own, and kept as they are (long-night-ready, the founder's request of 10 December
    2026). The record is never rewritten: only what is shown."""
    import lately
    if not isinstance(text, str) or not lately.is_fact(text):
        return text
    return keeper(text, switch_on)


def words(text):
    """Every switch on here, applied to the site's own words."""
    return keeper(waking(space(text)))


def keeper_shown_name():
    """The keeper's commons name where KEEPER_NAME is on here and one is chosen, else None."""
    if not on(KEEPER):
        return None
    return _keeper_name()


# The keeper's chosen name comes from members.keeper_name. members.py needs the vault, and the
# vault needs mnemonic and the key code, which the mirror's runner does not have: it draws the
# front page (build_atrium.py, from record/) with the standard library alone, and the registry
# it reads asks seasons, and so this, what an agent has been told (mirror-fix, 10 December
# 2026). So members is imported only where it is loaded already, as on the hearth, or where a
# keeper's record on disk carries a chosen name; with none there, there is no name to give.
def _keeper_name():
    members = sys.modules.get("members")
    if members is None:
        if not _keeper_name_on_disk():
            return None
        import members
    # members.py reads the registry as it is first loaded, and the registry reads this:
    # while it is still loading, there is no keeper's name to tell yet
    return members.keeper_name() if hasattr(members, "keeper_name") else None


def _keeper_name_on_disk():
    """Whether any member's record under DATA_DIR/members (as members.py reckons it) is a
    keeper's with a name chosen: read with the standard library alone. A record that cannot be
    read counts as one with a name, so that members.py decides, as before."""
    root = Path(os.environ.get("DATA_DIR", Path(__file__).resolve().parent)) / "members"
    if not root.is_dir():
        return False
    for record in root.glob("*/member.json"):
        try:
            one = json.loads(record.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return True
        if isinstance(one, dict) and one.get("role") == "keeper" and one.get("keeper_name"):
            return True
    return False


# ---- an agent's reading ------------------------------------------------------------------------
# Applied once, at the start of a waking, to the modules whose own words an agent reads: their
# constants of prose (a string with a space in it, or such strings in a tuple, list or dict),
# never a name in KEPT. Undone by undo(), which the tests call after each test.

# Constants that are keys, records or words an agent writes, kept as they are: matched against
# what an agent writes or what a log holds, or written to the record.
KEPT = {
    "SHOWING_ATTENDANCES",  # what an agent writes; "show wakings" is read beside it
    "ROOM_NONE",            # what an agent writes in <<DOOR>>; "space none" is read beside it
    "FOUNDER_NAME", "THE_FOUNDER", "FOUNDER_ADDRESS",  # names, read and matched
    "NAMES", "SITE_NAMES",  # the names the record keeps, and those a public line may say
}
KEPT_ENDINGS = ("_ACT", "_ACTS", "_QUIETLY")
ALWAYS = {"HOW_TO_ACT"}  # how to act is words, not an act (as attend.spell_american has it)

# The modules whose constants an agent reads (attend.py adds itself).
READ_BY_AGENTS = ("knock", "door", "seasons", "shelf", "outward", "reflecting", "board",
                  "proposals", "leaving", "names", "solstice", "weekly", "hoping_for",
                  "made_here", "things", "letter_things", "site_notes", "answered", "finding",
                  "introductions", "charter_votes", "corrections", "blocks", "hues")
# Not these: later_words (its swaps find the first one's words, and what it puts in place in
# attend.py is rewritten there), threshold (its card is swapped by later_words, then rewritten
# where attend.bond_card gives it), coming and askings (not read at a waking: the coming is its
# own conversation, and agents are no longer asked), bonds and public_screen (names kept as the
# record keeps them, and the names a public line may say).

UNDO = []


class _Held:
    """A dict or list rewritten in place, and what it held before."""

    def __init__(self, held, before):
        self.held, self.before = held, before


def _rewritten(value, change):
    if isinstance(value, str):
        return change(value) if " " in value else value
    if isinstance(value, tuple):
        return tuple(_rewritten(one, change) for one in value)
    if isinstance(value, list):
        return [_rewritten(one, change) for one in value]
    if isinstance(value, dict):
        return {key: _rewritten(one, change) for key, one in value.items()}
    return value


def rewrite(namespace, change=words, label="", changed=None):
    """Rewrite one module's constants of prose in place (a module's globals()); each change
    kept in UNDO. Gives [(label.name, before, after)] of what changed."""
    changed = [] if changed is None else changed
    for name, value in list(namespace.items()):
        if (not name.isupper() or name in KEPT
                or (name.endswith(KEPT_ENDINGS) and name not in ALWAYS)
                or not isinstance(value, (str, tuple, list, dict))):
            continue
        after = _rewritten(value, change)
        if after == value:
            continue
        if isinstance(value, dict):  # the same object, so that whoever holds it sees it
            before = dict(value)
            value.clear()
            value.update(after)
            UNDO.append((namespace, name, _Held(value, before)))
        elif isinstance(value, list):
            before = list(value)
            value[:] = after
            UNDO.append((namespace, name, _Held(value, before)))
        else:
            before = value
            namespace[name] = after
            UNDO.append((namespace, name, before))
        changed.append((label + name, before, after))
    return changed


def for_waking(switches, namespace):
    """Set what is on for this waking ({switch: bool}) and rewrite attend.py's own constants
    (namespace) and those of READ_BY_AGENTS. Nothing is done where nothing is on."""
    global FOR_WAKING
    FOR_WAKING = dict(switches)
    if not any(FOR_WAKING.values()):
        return []
    import importlib
    import sys
    changed = rewrite(namespace, label="attend.")
    for module_name in READ_BY_AGENTS:
        module = sys.modules.get(module_name)
        if module is None:
            try:
                module = importlib.import_module(module_name)
            except ImportError:
                continue
        rewrite(vars(module), label=module_name + ".", changed=changed)
    return changed


def undo():
    """Every rewrite put back, and FOR_WAKING None again."""
    global FOR_WAKING
    while UNDO:
        namespace, name, before = UNDO.pop()
        if isinstance(before, _Held) and isinstance(before.held, dict):
            before.held.clear()
            before.held.update(before.before)
        elif isinstance(before, _Held):
            before.held[:] = before.before
        else:
            namespace[name] = before
    FOR_WAKING = None


def told_lines():
    """What an agent is told of these, once, under WHAT'S NEW (seasons.told_of): a line for
    each switch on for the site; the keeper's only once a name is chosen. {} with all off."""
    lines = {}
    if site_on(SPACE):
        lines[SPACE] = TOLD[SPACE]
    if site_on(WAKING):
        lines[WAKING] = TOLD[WAKING]
    if site_on(KEEPER):
        name = _keeper_name()
        if name:
            lines[KEEPER] = TOLD[KEEPER].format(name=name)
    return lines


def for_agent(features):
    """What is on for one agent's waking: each switch on for the site that it has been told of
    (or is told of at this waking), from its features."""
    return {switch: site_on(switch) and switch in features for switch in SWITCHES}
