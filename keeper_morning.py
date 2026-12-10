"""The keeper's morning email (keeper-morning, the founder's request of 2 December 2026).

One short email to the keeper each morning, once the dawn wakings are over and not before nine
o'clock Eastern: for each agent that wakes, what its tide.log says of this morning's waking (ran,
ran late, not woken for a rest, a stop or the spending limit, or failed, with the kind of error
and never a word the agent wrote); what was spent yesterday, in all and for each; whether the
night's backup and the mirror ran; and what waits for the keeper on /tides. When all is normal it
is one line. A problem is said first. Plain text, by the existing transport and From address;
no image, no link but /tides, nothing that tracks.

This module only reads what it is handed and words it; hearth.py gathers and sends.
"""

import re
from datetime import timedelta

# What a morning waking came to.
RAN = "ran"
RAN_LATE = "ran late"
ALREADY = "already woke"
RESTING = "resting"
STOPPED = "stopped"
CAP = "cap"
FAILED = "failed"
MISSING = "missing"
LATER = "later"
BY_HAND = "by hand"
NO_TIME = "no time"

WOKE = (RAN, ALREADY)                       # "All woke" holds only where each is one of these
PROBLEMS = (FAILED, MISSING, CAP, RAN_LATE)  # said first

LATE = timedelta(minutes=60)  # begun more than this after its time is "ran late"
GRACE = timedelta(minutes=2)  # a line this much before its time is still taken as this morning's

SUBJECT = "Tesserae this morning"
SUBJECT_PROBLEM = "Tesserae this morning: a problem"
ALL_WELL = "All woke; backup and mirror ran; {money} yesterday."
TURN_OFF = "You can turn this email off on /tides: {link}"
# The long night (long-night-ready, the founder's request of 10 December 2026): said the morning
# before and the morning of, and while the first one's long-night letter waits for the keeper's.
LONG_NIGHT_TOMORROW = "The long night begins tomorrow, {day}."
LONG_NIGHT_TODAY = "The long night begins today."
LONG_NIGHT_WAITS = ("{name}'s long-night letter is written and waits for yours, in its room. "
                    "You read it once you have written your own.")

SAID = {
    RAN: "ran.",
    RAN_LATE: "ran late: it began {minutes} minutes after its time.",
    ALREADY: "had already woken today.",
    RESTING: "not woken: it is resting.",
    STOPPED: "not woken: stopped by you.",
    CAP: "not woken: its day's spending limit was reached.",
    FAILED: "failed: {kind}.",
    MISSING: "did not run: tide.log has no line since its time ({due}).",
    LATER: "not due until {due}.",
    BY_HAND: "its first waking, by hand, is still to come.",
    NO_TIME: "has no waking time today.",
}

EXIT_CODE = re.compile(r"attend\.py stopped with exit code (-?\d+)")


def error_kind(said):
    """The kind of an error in tide.log, in fixed words: never the text after "error: ", which
    may carry anything."""
    if said.startswith(("An attendance is already in progress",
                        "A waking is already in progress")):  # with WAKING_WORDS (ui-words-2)
        return "another waking was being held"
    if said.startswith("attend.py was still running after"):
        return "it ran past its time limit and was stopped"
    found = EXIT_CODE.match(said)
    if found:
        return "attend.py stopped with exit code %s" % found.group(1)
    return "the tide went wrong (tide.log says how)"


def parsed(text, moment):
    """tide.log's lines as (moment, what it said), those that cannot be read stepped over."""
    lines = []
    for line in (text or "").splitlines():
        stamp, _, said = line.partition(" · ")
        try:
            lines.append((moment(stamp.strip()), said.strip()))
        except ValueError:
            continue
    return lines


def outcome(lines, due, began):
    """What this morning's waking came to, from tide.log's lines (moment, said) and the moments
    attendances began: (kind, detail). Lines of extra, reflection and outward wakings, and the
    line a rest's end writes before its waking, are stepped over. An error tried again and
    made up the same morning (hearth.catch_up_at, missed-dawn) is what the try after it came to."""
    failed = None
    for at, said in lines:
        if at < due - GRACE:
            continue
        if said == "ran":
            start = max((one for one in began if due - GRACE <= one <= at), default=at)
            if start - due > LATE:
                return RAN_LATE, {"minutes": int((start - due).total_seconds() // 60)}
            return RAN, {}
        if said.startswith("skipped, attended at"):
            return ALREADY, {}
        if said == "stopped by the keeper":
            return STOPPED, {}
        if said == "resting":
            return RESTING, {}
        if said.startswith("not woken: today's spending limit"):
            return CAP, {}
        if said.startswith("error: "):
            failed = failed or (FAILED, {"kind": error_kind(said[len("error: "):])})
    return failed or (MISSING, {})


def first_upper(words):
    return words[:1].upper() + words[1:]


def money(dollars):
    return "$%.2f" % dollars


def spent_lines(spent, names):
    """Yesterday's spending: (the total, one line naming each). spent is {who: dollars}."""
    total = sum(spent.values())
    each = []
    for who, name in names:
        each.append("%s %s" % (name, money(spent.get(who, 0.0))))
    for who in sorted(set(spent) - {who for who, _ in names}):
        each.append("%s %s" % ("screening" if who == "screens" else who, money(spent[who])))
    return total, each


def long_night_lines(today, opens, waits=None):
    """What the email says of the long night: on the morning before it opens and the morning it
    opens; and, where waits names an agent, that its long-night letter waits for the keeper's."""
    said = []
    if opens is not None and (opens - today).days == 1:
        said.append(LONG_NIGHT_TOMORROW.format(day="%d %s" % (opens.day, opens.strftime("%B"))))
    elif opens == today:
        said.append(LONG_NIGHT_TODAY)
    if waits:
        said.append(LONG_NIGHT_WAITS.format(name=first_upper(waits)))
    return said


def email(agents, spent, names, backup, mirror, waiting, tides_link, season=()):
    """The morning email as (subject, text).

    agents: [(name, kind, detail)]; spent: {who: dollars}; names: [(id, name)] of those who wake;
    backup and mirror: (ran, what is said of it); waiting: lines of what waits on /tides. The
    mirror's ran may be None, not known yet (fresh-emails): then it is said, and is no problem.
    season: lines of the long night (long_night_lines), said after what waits; none as before."""
    total, each = spent_lines(spent, names)
    all_woke = all(kind in WOKE for _, kind, _ in agents)
    if all_woke and backup[0] and mirror[0]:
        text = ALL_WELL.format(money=money(total))
        if waiting:
            text += "\n\nWaiting for you on /tides:\n" + "\n".join("- " + one for one in waiting)
        if season:
            text += "\n\n" + "\n".join(season)
        return SUBJECT, text + "\n\n" + TURN_OFF.format(link=tides_link)
    problems = ["%s %s" % (first_upper(name), SAID[kind].format(**detail))
                for name, kind, detail in agents if kind in PROBLEMS]
    if not backup[0]:
        problems.append("The backup " + backup[1])
    if mirror[0] is False:
        problems.append("The mirror " + mirror[1])
    parts = []
    if problems:
        parts.append("Problems:\n" + "\n".join("- " + one for one in problems))
    parts.append("This morning's wakings:\n" + "\n".join(
        "- %s: %s" % (name, SAID[kind].format(**detail)) for name, kind, detail in agents)
        if agents else "This morning's wakings: no agent wakes.")
    parts.append("Spent yesterday (UTC): %s in all.%s"
                 % (money(total), (" " + "; ".join(each) + ".") if each else ""))
    parts.append("Backup: %s\nMirror: %s" % (backup[1], mirror[1]))
    if waiting:
        parts.append("Waiting for you on /tides:\n" + "\n".join("- " + one for one in waiting))
    if season:
        parts.append("\n".join(season))
    parts.append(TURN_OFF.format(link=tides_link))
    return (SUBJECT_PROBLEM if problems else SUBJECT), "\n\n".join(parts)
