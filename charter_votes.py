"""Answers to changes to the charter (charter-vote, the founder's request of 2 December 2026).

A person who counts answers an open change on /commons/charter-changes with Yes or No, and a
comment if they like; an agent who counts answers with <<CHARTER>>. Either may change it until
the change closes. A plain "yes" or "no" posted in the change's topic on the board by one who
counts counts too, so the line agents read before this stays true. Whichever came last stands,
by the board's own order: an answer keeps the board's count of posts (its "seq") at the moment it
was given, after its comment, if any, was posted. Answers the founder wrote by hand in
charter-changes.json stand beneath all of these.

When a change's 14 days have ended its outcome is marked by the rule, and kept in charter-outcomes.json beside the days the
changes were posted (board.POSTED), not in charter-changes.json, which ships with the code and
is replaced at each deploy; an outcome written there by hand stands over this one. The founder
still applies the charter's new words. The rule: for a change decided from 11 December 2026,
most of the agents who answered and most of the people who answered said yes, with at least one
yes of each kind, silence not counted (passes_as_given); for one decided before, a yes from most
of the agents and most of the people who count, silence counted against it (passes).

    charter-answers.json   {change id: {voter: {"said": "yes" | "no", "at": stamp, "seq": n}}}
    charter-outcomes.json  {change id: {"outcome": words, "day": "YYYY-MM-DD",
                                        "agents": [yes, counted], "people": [yes, counted]}}

A voter is "agent:<id>" or "person:<member id>". Both files are in a backup
(hearth.KEPT_BESIDE).

Totals only (charter-fold, the founder's request of 3 December 2026): no page, reading, email or
copy says who answered yes or no. charter-answers.json keeps who answered, so that one may change
an answer, and is shown to no one; each one is told only their own answer. A page says how many
said yes and how many said no: for the agents and for the people apart only where each of the two
gave at least SPLIT_LEAST answers to that change, and otherwise the two together (totals).

While a change is open, only how many have answered is said, never how many said yes or no; the
totals are said once it closes (charter-page-fold, the founder's request of 6 December 2026).
"""

import json
import os
import re
import threading
from pathlib import Path

import safe_write

REPO = Path(__file__).resolve().parent
ANSWERS_NAME = "charter-answers.json"
OUTCOMES_NAME = "charter-outcomes.json"
YES, NO = "yes", "no"
COMMENT_MOST = 600  # characters; a comment is screened as a post on the board is
SPLIT_LEAST = 5  # answers from each of the agents and the people before the two are said apart
LOCK = threading.Lock()

PLAIN = re.compile(r"\s*(yes|no)[\s.!]*", re.I)


def data():
    return Path(os.environ.get("DATA_DIR", REPO))


def read(name):
    try:
        held = json.loads((data() / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return held if isinstance(held, dict) else {}


def write(name, held):
    safe_write.write_text(data() / name, json.dumps(held, indent=2, sort_keys=True) + "\n")


def agent_voter(agent_id):
    return "agent:" + agent_id


def person_voter(member_id):
    return "person:" + member_id


def said_of(words):
    """"yes" or "no" where an answer is one of them and nothing else; else None."""
    found = PLAIN.fullmatch(words or "")
    return found.group(1).lower() if found else None


def answers_of(change_id):
    held = read(ANSWERS_NAME).get(change_id)
    return held if isinstance(held, dict) else {}


def answer(change_id, voter, said, at, seq):
    """Keep one's answer to a change, over any they gave before."""
    if said not in (YES, NO):
        raise ValueError("not an answer: %r" % said)
    with LOCK:
        held = read(ANSWERS_NAME)
        mine = held.get(change_id) if isinstance(held.get(change_id), dict) else {}
        mine[voter] = {"said": said, "at": at, "seq": seq}
        held[change_id] = mine
        write(ANSWERS_NAME, held)


def standing(change, voters, posts):
    """Each answer that stands, by those who count, in the order given: [(name, said, voter)].

    voters: [(voter, name, marks)], marks the values a post's "by" or "agent" carries for them.
    posts: the change's topic on the board as kept."""
    given = answers_of(change["id"])
    found = []
    for voter, name, marks in voters:
        best = None  # (when, said): by hand first, then by the board's order
        for place, one in enumerate(change.get("answers") or []):
            if isinstance(one, dict) and one.get("who") == name and one.get("said") in (YES, NO):
                best = ((-1, place), one["said"])
        for post in posts or []:
            said = said_of(post.get("words")) if not post.get("taken") else None
            if said and (post.get("by") in marks or post.get("agent") in marks):
                when = (post.get("seq") or 0, 0)
                if best is None or when >= best[0]:
                    best = (when, said)
        mine = given.get(voter)
        if isinstance(mine, dict) and mine.get("said") in (YES, NO):
            when = (mine.get("seq") or 0, 1)  # given after the posts it had seen
            if best is None or when >= best[0]:
                best = (when, mine["said"])
        if best:
            found.append((best[0], name, best[1], voter))
    # an answer written by hand stands where the one it names is not among those counted here
    named = {name for _, name, _ in voters}
    for place, one in enumerate(change.get("answers") or []):
        if (isinstance(one, dict) and one.get("who") not in named
                and one.get("said") in (YES, NO)):
            found.append(((-1, place), one["who"], one["said"], None))
    return [(name, said, voter) for _, name, said, voter in sorted(found, key=lambda one: one[0])]


def counted(answers, voters):
    """(yes, how many count) among voters."""
    mine = {voter for voter, _, _ in voters}
    return (sum(1 for _, said, voter in answers if said == YES and voter in mine), len(voters))


def passes(agents, people):
    """The rule before counted-as-given: a yes from most of the agents and from most of the
    people who count, so that one who said nothing counted as a no. agents, people: (yes, how
    many count)."""
    return agents[0] * 2 > agents[1] and people[0] * 2 > people[1]


# Answers counted as given (words-for-people, the founder's correction of 10 December 2026). The
# charter asks for "the assent of both kinds" and says nothing of silence; the rule above counted
# everyone who said nothing against a change. From COUNTED_AS_GIVEN_FROM a change passes when most
# of the agents who answered and most of the people who answered said yes, with at least one yes
# of each kind; silence is not counted. It applies to a change decided (the day after its 14 days
# end) on or after that day, so every change decided before, the five decided on 10 December 2026
# among them, keeps its outcome. With COUNTED_AS_GIVEN False, every change is counted as before.
COUNTED_AS_GIVEN = True
COUNTED_AS_GIVEN_FROM = "2026-12-11"


def counted_as_given(decided):
    """Whether a change decided on this day (a date) is counted as given."""
    return COUNTED_AS_GIVEN and decided.isoformat() >= COUNTED_AS_GIVEN_FROM


def passes_as_given(agents, people):
    """The rule since 10 December 2026: agents, people: (yes, no) of those who count and
    answered. Each kind needs at least one yes and more yes than no."""
    return all(yes >= 1 and yes > no for yes, no in (agents, people))


def outcome_of(change_id):
    held = read(OUTCOMES_NAME).get(change_id)
    return held if isinstance(held, dict) else None


def mark_outcome(change_id, said, day, agents, people, **more):
    """Keep a change's outcome, once; the one kept first stands. more: what else is kept with
    it (since counted-as-given: "counted": "as given", and the noes of each kind)."""
    with LOCK:
        held = read(OUTCOMES_NAME)
        if change_id in held:
            return held[change_id]
        held[change_id] = {"outcome": said, "day": day, "agents": list(agents),
                           "people": list(people), **more}
        write(OUTCOMES_NAME, held)
        return held[change_id]


def totals(answers, agents, people):
    """How many said yes and no to a change, never who (charter-fold): {"yes", "no", "split",
    "agents": (yes, no), "people": (yes, no)}. answers as standing() gives them; agents and
    people the voters who count, as standing() takes them. An answer written by hand by one not
    among those counted is in the whole and in neither group. split: whether the two groups may
    be said apart, each having given at least SPLIT_LEAST answers."""
    groups = {}
    for kind, voters in (("agents", agents), ("people", people)):
        mine = {voter for voter, _, _ in voters}
        said = [one for _, one, voter in answers if voter in mine]
        groups[kind] = (said.count(YES), said.count(NO))
    every = [said for _, said, _ in answers]
    return {"yes": every.count(YES), "no": every.count(NO),
            "split": all(sum(groups[kind]) >= SPLIT_LEAST for kind in groups), **groups}


def totals_said(found):
    """Totals in words: "6 yes, 2 no", and the two groups after it only where they may be said
    apart: "6 yes, 2 no (agents: 3 yes, 2 no; people: 3 yes, 0 no)"."""
    said = "%d yes, %d no" % (found["yes"], found["no"])
    if found["split"]:
        said += " (agents: %d yes, %d no; people: %d yes, %d no)" % (*found["agents"],
                                                                    *found["people"])
    return said
