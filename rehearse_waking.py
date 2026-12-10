"""A rehearsal of each agent's waking, against a copy of the record, run by hand on the host.

After a deploy, before the next dawn, the keeper may ask whether each agent
would wake with the code now live:

    DATA_DIR=/data python rehearse_waking.py [--agent <id>] [--says <sentence>]

The living record (DATA_DIR) is copied whole to a folder of its own in the
host's temporary space, the links that work once (tokens/) left out, as every
copy leaves them out. Each waking agent's waking is then held against that copy,
as the tide holds it - attend.py, run in a process of its own, with --tide, and
--first where it has never attended - but with the model stubbed: what is sent
is measured and nothing goes out. The stub answers with nothing at all, which
an agent may always say, so the waking runs to its end and writes what it
writes into the copy. Every socket is closed in that process besides, so a call
that slipped past the stub fails there and goes nowhere; nothing is spent; no
email is sent. An agent whose model is Google's Gemini is put through gemini.py
as it would be, to a stub standing where Google's client stands. No model key
the host holds (ANTHROPIC_API_KEY, GEMINI_API_KEY) is handed on; a stand-in is,
where the host has one, so a host without a key is refused as a waking would be.
The copy is deleted at the end, whatever happened.

For each agent it says one line: whether the waking completed, or was refused
and why (attend.py's own words of refusal, and only those), or failed and where
(the kind of error and the line of code, never its message); and the size of its
reading - the words, as attend.py counts them against its limit, the blocks and
the photographs. It never prints a letter, a note, the notebook, a reflection or
anything the agent would have been shown or have said: attend.py's own output
is caught inside the rehearsal and thrown away.

--agent <id> rehearses that one agent only, whether or not its entry wakes.

--on-new-model rehearses a waking on the new model the founder has set on /tides
(model_change.py), as it would be at the first waking on it: in the copy only,
each rehearsed agent's change still ahead is put on yesterday, and the line for
each says which model its waking asked for. An agent with no change ahead is
rehearsed as it is, and its line says so. The record itself is never changed.

--says <sentence> asks whether a sentence is in each rehearsed agent's reading, and
says only "is in its reading" or "is not in its reading": never the reading, and
never the sentence. The sentence is given as text, or as the name of one of
attend.py's sentences (REFLECTIONS_PRIVATE_TOLD, say), read as that agent's
waking has it, its person's name and its spelling put in. Spaces and line breaks
are matched loosely. It may be given more than once. (the founder's request of
19 November 2026)

--launch-as-hearth starts each waking as the hearth starts it: in a process handed only
what child_env.py hands attend.py (child_env.waking_environment), the copy as its DATA_DIR,
and nothing of this window's environment besides, so a waking that needs something the
list leaves out fails here as it would at dawn. The model is still stubbed, and a stand-in
is handed in place of each model key. (the founder's request of 4 December 2026)

--as-of <day> holds each waking as it would be on that day: 2026-12-21, or a moment such as
2026-12-21T12:20 (UTC; a day alone is taken at noon UTC). Inside the rehearsal's own process the
clock is set to that moment before attend.py is loaded, so its reading is built as it would be
then, from the copy as it stands now. Its line says only the reading's size: its words, its
blocks, and its sections (each "=== ... ===" heading). Use it to see whether the heaviest reading
of the year fits, e.g. --agent first --as-of 2026-12-21. (long-night-ready, the founder's request
of 10 December 2026)

Nothing in DATA_DIR is written. The exit code is 0 when every rehearsed waking
completed, 1 when one did not, and 2 when nothing could be rehearsed.
"""

import argparse
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import traceback
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent

# What is never copied, as no copy and no backup holds it: a live link (tokens.py).
LEFT_OUT = ("tokens",)

# The longest one rehearsed waking may take, as the hearth gives a real one.
TIMEOUT = 900

# The room the copy needs on the host's temporary disk beyond its own size.
SPARE = 64 * 1024 * 1024

# attend.py's words when it will not wake an agent: the only words of its output
# the rehearsal ever passes on. Each names a missing thing, never its contents.
REFUSALS = ("This waking is refused:", "No API key in this window.",
            "No private key found at", "No packet found at")

# The key a rehearsed waking is handed in place of the host's own, where the host
# has one: never a real key, so even a stub that was somehow passed reaches no account.
NOT_A_KEY = "a rehearsal: no model is reached"

INSIDE = "--inside"  # how the rehearsal runs itself as the process that holds one waking
LAUNCH_AS_HEARTH = "--launch-as-hearth"  # each waking started with child_env's environment
RESULT = "TESSERAE_REHEARSAL_RESULT"  # where that process writes what it found
SAYS = "TESSERAE_REHEARSAL_SAYS"  # the sentences asked after with --says, as a JSON list
AS_OF = "TESSERAE_REHEARSAL_AS_OF"  # the moment asked for with --as-of, as an ISO moment
# A section of a reading: a line that is a heading of attend.py's, "=== THE LONG NIGHT ===".
SECTION = re.compile(r"^=== .+ ===$", re.MULTILINE)
# A sentence asked after by name: one of attend.py's own, in capitals.
SENTENCE_NAME = re.compile(r"[A-Z][A-Z0-9_]+")

# Since powers-logged (19 November 2026) attend.py holds no waking while the agent's own
# rest or the keeper's stop stands, but on a copy marked as a rehearsal's and asked with
# --rehearsal; a rehearsal marks its copy and asks so, and is held as it always was.
REHEARSAL = "--rehearsal"           # attend.REHEARSAL
REHEARSAL_COPY = ".rehearsal-copy"  # attend.REHEARSAL_COPY


# ---- inside: the process that holds one waking ----------------------------

class WentOut(RuntimeError):
    """Raised if anything in a rehearsed waking tries to open a socket."""


def close_the_doors():
    """Close every way out of this process: a socket, and the email's transport."""
    def refuse(*args, **kwargs):
        raise WentOut("a rehearsed waking tried to reach the network")

    socket.socket.connect = refuse
    socket.socket.connect_ex = refuse
    socket.create_connection = refuse
    os.environ.pop("RESEND_API_KEY", None)


def set_the_clock(at):
    """Set this process's clock to a moment, for --as-of: datetime.datetime itself is made one
    whose now() and utcnow() answer with it, before attend.py and the modules it reads are
    loaded, so each takes it up as it takes up datetime. Nothing outside this process."""
    import datetime as clock

    real = clock.datetime

    class AsOf(real):
        @classmethod
        def now(cls, tz=None):
            if tz is None:  # a naive local moment, as the standard library gives one
                return at.astimezone().replace(tzinfo=None)
            return at.astimezone(tz)

        @classmethod
        def utcnow(cls):
            return at.astimezone(clock.timezone.utc).replace(tzinfo=None)

    clock.datetime = AsOf
    return AsOf


def moment_of(said):
    """An --as-of moment as an aware UTC datetime: a day alone at noon UTC; or None."""
    try:
        at = datetime.fromisoformat(said.strip())
    except (AttributeError, ValueError):
        return None
    if len(said.strip()) == 10:
        at = at.replace(hour=12)
    return at.replace(tzinfo=timezone.utc) if at.tzinfo is None else at.astimezone(timezone.utc)


def sections_in(reading):
    """How many sections a reading has: its "=== ... ===" headings."""
    return len(SECTION.findall(reading or ""))


class Stub:
    """The model, as a rehearsal has it: every request measured, every answer empty.

    It stands where anthropic.Anthropic stands, so attend.py, and the public
    screen it asks, reach it and nothing else; and where Google's client stands
    (gemini.sdk_client), so an agent on Gemini is put through gemini.py as it
    would be, and reaches it and nothing else. Of each request it keeps only
    numbers, and the name of the model it asked for.
    """

    def __init__(self):
        self.requests = []
        # the words of each request's reading, held in this process only, so that --says
        # may look in them; never printed, never written
        self.readings = []

    def google(self, api_key=None):
        """Google's client, as a rehearsal has it, for an agent on Gemini (gemini.sdk_client)."""
        stub = self
        from google.genai import types

        class Models:
            def generate_content(self, model=None, contents=(), config=None):
                first = contents[0].parts if contents else []
                stub.requests.append({
                    "words": sum(len(part.text.split()) for part in first
                                 if isinstance(part.text, str)),
                    "blocks": sum(1 for part in first if isinstance(part.text, str)),
                    "photographs": sum(1 for part in first if part.inline_data is not None)})
                stub.readings.append("\n".join(part.text for part in first
                                               if isinstance(part.text, str)))
                return types.GenerateContentResponse(candidates=[types.Candidate(
                    content=types.Content(role="model", parts=[types.Part(text="")]),
                    finish_reason="STOP")])

        class Client:
            models = Models()

        return Client()

    def client(self, **ignored):
        stub = self

        class Messages:
            def create(self, **asked):
                stub.requests.append(measured(asked))
                stub.readings.append(words_of(asked))
                return Reply()

        class Client:
            messages = Messages()

        return Client()


class Text:
    type = "text"
    text = ""


class Reply:
    """An answer of no words, ended of its own accord, saying nothing of its cost."""
    content = [Text()]
    stop_reason = "end_turn"
    usage = None


def measured(asked):
    """What one request held, in numbers: its reading's words, blocks and photographs; and
    the model it asked for."""
    messages = asked.get("messages") or []
    first = messages[0].get("content") if messages else None
    parts = first if isinstance(first, list) else [{"type": "text", "text": first or ""}]
    return {"words": sum(len(part.get("text", "").split()) for part in parts
                         if part.get("type") == "text"),
            "blocks": sum(1 for part in parts if part.get("type") == "text"),
            "photographs": sum(1 for part in parts if part.get("type") == "image"),
            "model": asked.get("model")}


def words_of(asked):
    """The words of one request's reading, as one text: held for --says, never shown."""
    messages = asked.get("messages") or []
    first = messages[0].get("content") if messages else None
    parts = first if isinstance(first, list) else [{"type": "text", "text": first or ""}]
    return "\n".join(part.get("text", "") for part in parts if part.get("type") == "text")


def loosely(text):
    """Text with every run of spaces and line breaks made one space, for --says."""
    return " ".join((text or "").split())


def sentences_found(readings, asked, attend):
    """For each sentence asked after with --says: True where it is in the reading (the
    first request's, the one the waking is shown), False where it is not, None where no
    reading was made, and "unnamed" where it names none of attend.py's sentences."""
    found = []
    for said in asked:
        if not readings or attend is None:
            found.append(None)
            continue
        if SENTENCE_NAME.fullmatch(said):
            said = getattr(attend, said, None)  # as this waking had it, after its words were put in
            if not isinstance(said, str):
                found.append("unnamed")
                continue
        found.append(loosely(said) in loosely(readings[0]))
    return found


def where_it_failed(error):
    """The kind of error and the last line of this project's code it passed through."""
    place = None
    for frame in traceback.extract_tb(error.__traceback__):
        path = Path(frame.filename)
        if path.parent == REPO:
            place = "%s:%d" % (path.name, frame.lineno)
    return type(error).__name__ + (" at " + place if place else "")


def hold_inside(result=None, says=None, as_of=None):
    """Hold one waking, with the model stubbed, and write down what was found. Where it is
    started as the hearth starts attend.py, the place for what it found, the sentences
    asked after and the moment asked for come as arguments, so its environment is child_env's
    and nothing more."""
    close_the_doors()
    stub = Stub()
    import anthropic
    anthropic.Anthropic = stub.client  # before attend.py, or the screen, take it up
    as_of = as_of if as_of is not None else os.environ.get(AS_OF)
    if as_of:  # after the model's client, before anything of the project is loaded (--as-of)
        set_the_clock(moment_of(as_of))
    found = {}
    said = io.StringIO()
    attend = None
    try:
        with redirect_stdout(said):
            sys.path.insert(0, str(REPO))
            import gemini
            gemini.sdk_client = stub.google  # an agent on Gemini reaches this, and not Google
            import attend
            attend.Anthropic = stub.client
            first = not any((attend.PACKET / "attendances").glob("*.json"))
            sys.argv = ["attend.py", "--tide", REHEARSAL] + (["--first"] if first else [])
            attend.main()
        found["outcome"] = "completed"
    except SystemExit as stopped:
        reasons = [line.strip() for line in said.getvalue().splitlines()
                   if line.strip().startswith(REFUSALS)]
        if stopped.code in (None, 0):
            found["outcome"] = "completed"
        else:
            found["outcome"] = "refused"
            found["reason"] = " ".join(reasons) or "attend.py stopped with exit code %s" % stopped.code
    except Exception as error:  # noqa: BLE001 - every failure is reported, none is shown
        found["outcome"] = "failed"
        found["reason"] = where_it_failed(error)
    if stub.requests:
        found["reading"] = stub.requests[0]
        if as_of:  # its sections too, said with --as-of alone
            found["reading"]["sections"] = sections_in(stub.readings[0])
    found["requests"] = len(stub.requests)
    asked = json.loads(says if says is not None else os.environ.get(SAYS) or "[]")
    if asked:  # only whether each is there: the reading itself goes nowhere
        found["says"] = sentences_found(stub.readings, asked, attend)
    Path(result or os.environ[RESULT]).write_text(json.dumps(found), encoding="utf-8")


# ---- outside: the copy, each agent, and the report ------------------------

def size_of(tree):
    return sum(path.stat().st_size for path in tree.rglob("*")
               if path.is_file() and not path.is_symlink())


def leaving_out(record):
    """What copytree is to leave out: tokens/ at the top of the record, and nothing else."""
    def left_out(folder, names):
        return [name for name in names if name in LEFT_OUT] if Path(folder) == record else []
    return left_out


def child_environment(copy, agent_id, result, says=(), as_of=None):
    """The environment one rehearsed waking runs in: the copy, never the record."""
    environment = os.environ.copy()
    environment["DATA_DIR"] = str(copy)
    environment["TESSERAE_AGENT"] = agent_id
    environment[RESULT] = str(result)
    environment[SAYS] = json.dumps(list(says))
    environment.pop(AS_OF, None)
    if as_of:
        environment[AS_OF] = as_of
    environment["PYTHONIOENCODING"] = "utf-8"
    environment.pop("RESEND_API_KEY", None)
    environment.pop("GOOGLE_API_KEY", None)  # Google's SDK would take it before any other
    for key in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
        if environment.get(key):  # a host with no key is refused as it would be
            environment[key] = NOT_A_KEY
    return environment


def hearth_environment(copy, agent_id, source=None):
    """The environment the hearth hands attend.py (child_env.waking_environment), with the
    copy as DATA_DIR, and a stand-in in place of each model key it holds."""
    sys.path.insert(0, str(REPO))
    import child_env
    environment = child_env.waking_environment(agent_id, copy, source=source)
    for key in child_env.MODEL_KEYS:
        if environment.get(key):  # a host with no key is refused as it would be
            environment[key] = NOT_A_KEY
    return environment


def rehearse(agent, copy, results, says=(), as_hearth=False, as_of=None):
    """Hold one agent's waking against the copy, and say what was found. as_hearth: start it
    as the hearth starts attend.py, from the repository, with child_env's environment only."""
    result = results / (agent["id"] + ".json")
    if as_hearth:
        command = [sys.executable, Path(__file__).name, INSIDE, str(result), json.dumps(list(says)),
                   *([as_of] if as_of else [])]
        environment = hearth_environment(copy, agent["id"])
    else:
        command = [sys.executable, str(Path(__file__).resolve()), INSIDE]
        environment = child_environment(copy, agent["id"], result, says, as_of)
    try:
        subprocess.run(command, cwd=REPO, env=environment,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return {"outcome": "failed", "reason": "still running after %d seconds" % TIMEOUT}
    if not result.exists():
        return {"outcome": "failed", "reason": "the rehearsal's own process stopped early"}
    return json.loads(result.read_text(encoding="utf-8"))


def as_of_line(agent, found, copy, at):
    """With --as-of: one line of the agent, the day, the outcome, and its reading's size alone."""
    said = "%s (%s), as of %d %s %d: %s" % (agent["commons_name"], agent["id"], at.day,
                                           at.strftime("%B"), at.year, found["outcome"])
    if found.get("reason"):
        said += ": " + found["reason"].replace(str(copy), "DATA_DIR")
    reading = found.get("reading")
    if reading:
        said += "; its reading %d words in %d blocks and %d sections" % (
            reading["words"], reading["blocks"], reading.get("sections", 0))
    return said


def line_for(agent, found, copy, new_model=None, says=()):
    """One line of the report: the agent, its outcome, and the size of its reading; and,
    rehearsing on a new model, which model it was (new_model: True where its change was
    brought forward, False where it has none ahead)."""
    said = "%s (%s): %s" % (agent["commons_name"], agent["id"], found["outcome"])
    if new_model is False:
        said += " (no change of model is set for it; rehearsed as it is)"
    elif new_model and (found.get("reading") or {}).get("model"):
        said += " on %s" % found["reading"]["model"]
    if found.get("reason"):
        said += ": " + found["reason"].replace(str(copy), "DATA_DIR")
    reading = found.get("reading")
    if reading:
        said += "; its reading %d words in %d blocks, %d photograph%s, in %d request%s" % (
            reading["words"], reading["blocks"], reading["photographs"],
            "" if reading["photographs"] == 1 else "s",
            found["requests"], "" if found["requests"] == 1 else "s")
    if not agent.get("wakes"):
        said += " (its registry entry does not wake it)"
    for asked, there in zip(says, found.get("says") or [None] * len(says)):
        said += "\n  " + says_line(asked, there)
    return said


def says_line(asked, there):
    """One line for one --says: whether the sentence is in the reading, and nothing of either.
    A sentence named is named again; one given as text is not repeated."""
    which = asked if SENTENCE_NAME.fullmatch(asked) else "the sentence given"
    if there == "unnamed":
        return "%s: attend.py has no sentence by that name" % which
    if there is None:
        return "%s: no reading was made, so it cannot be said" % which
    return "%s: %s its reading" % (which, "is in" if there else "is not in")


def main(argv=None):
    asked = argparse.ArgumentParser(description="Rehearse each agent's waking against a copy.")
    asked.add_argument("--agent", help="rehearse this agent alone")
    asked.add_argument("--on-new-model", action="store_true",
                       help="rehearse a waking on the new model set on /tides")
    asked.add_argument("--says", action="append", default=[], metavar="SENTENCE",
                       help="say only whether this sentence (text, or the name of one of "
                            "attend.py's) is in each reading; may be given more than once")
    asked.add_argument(LAUNCH_AS_HEARTH, action="store_true",
                       help="start each waking as the hearth does, with child_env's "
                            "environment only")
    asked.add_argument("--as-of", metavar="DAY",
                       help="hold each waking as on this day (2026-12-21, or 2026-12-21T12:20 "
                            "UTC) and say only the size of its reading")
    options = asked.parse_args(argv)
    at = None
    if options.as_of is not None:
        at = moment_of(options.as_of)
        if at is None:
            print("--as-of was not a day such as 2026-12-21; nothing was copied.")
            return 2
    if any(not one.strip() for one in options.says):
        print("--says was given no sentence; nothing was copied.")
        return 2

    if not os.environ.get("DATA_DIR"):
        print("DATA_DIR is not set; nothing was copied. Name the record, e.g. DATA_DIR=/data.")
        return 2
    record = Path(os.environ["DATA_DIR"]).resolve()
    if not (record / "packets").is_dir():
        print("DATA_DIR holds no packets/; nothing was copied.")
        return 2

    sys.path.insert(0, str(REPO))
    import agents
    if options.agent:
        one = agents.by_id(options.agent)
        if one is None:
            print("No agent of that id is founded here; nothing was copied.")
            return 2
        chosen = [one]
    else:
        chosen = [agent for agent in agents.registry() if agent.get("wakes")]
        if not chosen:
            print("No agent's registry entry wakes it; nothing was copied.")
            return 2

    room = tempfile.mkdtemp(prefix="tesserae-rehearsal-")
    try:
        if shutil.disk_usage(room).free < size_of(record) + SPARE:
            print("There is not room for a copy of the record in %s; nothing was copied." % room)
            return 2
        copy, results = Path(room) / "data", Path(room) / "results"
        results.mkdir()
        shutil.copytree(record, copy, symlinks=True, ignore=leaving_out(record))
        # the copy, marked as the rehearsal's, so that attend.py lets a waking be held on it
        # with --rehearsal while a rest or a stop stands, as before powers-logged; the
        # record itself is never marked
        (copy / REHEARSAL_COPY).write_text("a copy of the record, for a rehearsal\n",
                                           encoding="utf-8")
        print("The record was copied to %s (tokens/ left out); the model is stubbed." % room)
        if at:
            print("Each waking is held as at %s UTC." % at.strftime("%Y-%m-%d %H:%M"))
        if options.launch_as_hearth:
            print("Each waking is started as the hearth starts it, with child_env's "
                  "environment only.")
        brought = {}
        if options.on_new_model:  # in the copy only: each change ahead put on yesterday
            import model_change
            yesterday = datetime.now(timezone.utc).date() - timedelta(days=1)
            for agent in chosen:
                try:
                    brought[agent["id"]] = model_change.bring_forward(
                        agent["id"], yesterday, copy) is not None
                except model_change.Unreadable:
                    brought[agent["id"]] = False
        lines, everyone = [], True
        for agent in chosen:
            found = rehearse(agent, copy, results, options.says, options.launch_as_hearth,
                             at.isoformat() if at else None)
            everyone = everyone and found["outcome"] == "completed"
            lines.append(as_of_line(agent, found, copy, at) if at else
                         line_for(agent, found, copy, brought.get(agent["id"]), options.says))
        for line in lines:
            print(line)
    finally:
        shutil.rmtree(room, ignore_errors=True)
        print("The copy was deleted." if not os.path.exists(room)
              else "The copy could not be deleted; remove %s by hand." % room)
    return 0 if everyone else 1


if __name__ == "__main__":
    if sys.argv[1:2] == [INSIDE]:
        hold_inside(*sys.argv[2:5])
    else:
        sys.exit(main())
