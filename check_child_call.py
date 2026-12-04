"""Make one tiny real model call from a child process started as the hearth starts attend.py.

Run by hand on the host, after a deploy (the founder's request of 4 December 2026):

    DATA_DIR=/data python check_child_call.py <agent id>
    DATA_DIR=/data python check_child_call.py <agent id> --no-spend

A child process is started from the repository with the environment the hearth hands
attend.py for that agent (child_env.waking_environment) and nothing else. Inside it, one
request goes to the agent's model, "Reply with one word.", as ping_model.py sends it. It
prints the names of what the child was handed (never a value), then the model's short
answer, or the kind of error. A key is never printed.

--no-spend hands the child a stand-in in place of each model key. The model's server then
refuses the call, which shows the call reached it over HTTPS, and nothing is spent.

Nothing is written. Exit code 0 when the call worked (or, with --no-spend, was refused by
the model's server for its key), 1 when it did not, 2 when nothing could be tried.
"""

import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent

INSIDE = "--inside"  # how this script runs itself as the child
NO_SPEND = "--no-spend"
TIMEOUT = 120  # seconds the child may take

# A key no account has: with --no-spend the model's server is to refuse it.
STAND_IN = "a-stand-in-key-no-account-has"

# The kinds of error that mean the server was reached and refused the key.
REFUSED_KEY = ("AuthenticationError", "PermissionDeniedError", "ClientError")

ERROR_KIND = re.compile(r"^([A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception|Exit|Interrupt))\b")


def model_for(agent):
    """The model the agent wakes on today: a change in force, else its entry's."""
    import model_change
    return model_change.model_of(agent, datetime.now(timezone.utc).date())


def child_environment(agent_id, data, no_spend=False, source=None):
    """What the hearth hands attend.py for this agent; with no_spend, a stand-in for each key."""
    import child_env
    environment = child_env.waking_environment(agent_id, data, source=source)
    if no_spend:
        for key in child_env.MODEL_KEYS:
            if key in environment:
                environment[key] = STAND_IN
    return environment


def hidden(text, environment):
    """Text with every model key's value in it put out of sight."""
    import child_env
    for key in child_env.MODEL_KEYS:
        value = environment.get(key) or os.environ.get(key)
        if value and value != STAND_IN:
            text = text.replace(value, "(a key)")
    return text


def kind_of(stderr):
    """The kind of error a child stopped on, from its last line of error output; never its message."""
    for line in reversed((stderr or "").strip().splitlines()):
        found = ERROR_KIND.match(line.strip())
        if found:
            return found.group(1).rsplit(".", 1)[-1]
    return None


def inside(model):
    """In the child: one request, as ping_model.py makes it. Prints one line."""
    import ping_model
    ok, said = ping_model.ping(model)
    print(said)
    return 0 if ok else 1


def check(agent_id, data, no_spend=False, run=subprocess.run):
    """(exit code, lines to print) for one agent."""
    sys.path.insert(0, str(REPO))
    import agents
    agent = agents.by_id(agent_id)
    if agent is None:
        return 2, ["No agent of that id is founded here; nothing was tried."]
    model = model_for(agent)
    if not model:
        return 2, ["Its registry entry names no model; nothing was tried."]
    environment = child_environment(agent_id, data, no_spend)
    lines = ["The child is handed: " + ", ".join(sorted(environment)) + "."]
    try:
        finished = run([sys.executable, Path(__file__).name, INSIDE, model], cwd=REPO,
                       env=environment, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return 1, lines + ["The child was still running after %d seconds, so it was stopped."
                           % TIMEOUT]
    said = hidden((finished.stdout or "").strip(), environment)
    if not said:
        kind = kind_of(finished.stderr)
        return 1, lines + ["The child stopped with exit code %s%s, before it said anything." % (
            finished.returncode, " on " + kind if kind else "")]
    lines.append(said.splitlines()[-1])
    if no_spend:
        if finished.returncode != 0 and said.rstrip().endswith(REFUSED_KEY):
            lines.append("The model's server refused the stand-in key: the call reached it "
                         "over HTTPS. Nothing was spent.")
            return 0, lines
        if "no key for" in said:
            lines.append("The host holds no key for this model, so the child was handed none.")
            return 1, lines
        lines.append("The call did not reach the model's server as expected.")
        return 1, lines
    return (0 if finished.returncode == 0 else 1), lines


def main(args):
    if args[:1] == [INSIDE] and len(args) == 2:
        return inside(args[1])
    no_spend = NO_SPEND in args
    named = [one for one in args if one != NO_SPEND]
    if len(named) != 1 or named[0].startswith("-"):
        print("Say one agent: python check_child_call.py <agent id> [--no-spend]")
        return 2
    data = os.environ.get("DATA_DIR")
    if not data:
        print("DATA_DIR is not set; nothing was tried. Name the record, e.g. DATA_DIR=/data.")
        return 2
    code, lines = check(named[0], Path(data).resolve(), no_spend)
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
