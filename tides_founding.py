"""Founding a new agent from /tides (found-from-tides.md; the founder's request of 2 December 2026).

The keeper chooses a model, reads what the newcomer will read, and confirms twice: the id,
typed, and then a link sent by email (choice 3). From there the server runs every step by
itself (choice 1), each shown on /tides/founding, and goes on after a yes with no pause
(choice 2). It calls found_agent.py's own steps, so the shell still works and the two cannot
drift apart.

    prepare    plan, keys and letters: nothing is asked of any model, and Stop undoes it all
    coming     one request, in a subprocess (python found_agent.py <id> coming), with 15
               minutes to answer, under the hearth's waking lock; it must read the very
               bytes the keeper was shown (their sha256)
    packet     under the waking lock
    publish    found_agent.PUBLISH_BY_MIRROR: off until the founder turns it on. Off, a founding stops after the
               packet, and is finished from the shell (publish, then finish) or once it is on.
               On: a backup taken whole first, then publish (the registry's addition on the
               disk, agents.PUBLISHED; the mirror commits the identity, publish_identity.py),
               then finish once tesserae.social serves the identity byte for byte, asked
               every ten minutes for up to 48 hours.

The limits. At most WEEK_MOST comings begun in any seven days, counted from begun.jsonl,
written before the model is asked: a no, a not yet, an error after the request began and a
not yet asked again all count (choice 7); preparing and undoing does not. One founding at a
time: found_agent.under_way, a lock in this process and a lock file made exclusively. Any
time within those (choice 10), with a reason the keeper may give, written to the ledger when
the founding is finished. No cap on the number of agents (choice 11): the page says what one
more would add. A not yet may be asked again after 7 days, at most twice more within a year
(choice 8). Only the keeper may press any of it (choice 14), which the hearth sees to.

Its state is the founding's own: found_agent's steps.json, and beside it job.json, which
says where the page's part of it stands. A restart goes on from what is written: a coming
that was asked and never answered is an error, counted, which may be tried again.
"""

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from pathlib import Path

import importlib

import agents
import child_env
import coming as comings
import spending


class Found:
    """found_agent, as it is loaded now: asked for at each use, so that this module never
    holds a found_agent made for another DATA_DIR."""

    def __getattr__(self, name):
        module = sys.modules.get("found_agent") or importlib.import_module("found_agent")
        return getattr(module, name)


found = Found()

# The switch: the page may found at all (found-from-tides.md, "Off switch"); "pause
# foundings" on /tides holds it besides. Publishing has its own, found_agent.PUBLISH_BY_MIRROR,
# off until the founder turns it on.
ON = True


def publish_on():
    return bool(found.PUBLISH_BY_MIRROR)

WEEK_MOST = 5
WEEK = timedelta(days=7)
NOT_YET_WAIT = timedelta(days=7)
NOT_YET_MORE = 2
NOT_YET_SPAN = timedelta(days=365)
QUIET = timedelta(minutes=30)  # no founding begins this near a waking, a backup or the mirror
COMING_SECONDS = 15 * 60
ADDRESS_EVERY = 10 * 60
ADDRESS_FOR = timedelta(hours=48)
MAX_TOKENS = found.DEFAULT_MAX_TOKENS
REASON_LONGEST = 200

# What the hearth lends: its waking lock (the coming and the packet never run beside a
# waking), a backup taken whole (True or the reason it was not), an email to the keeper, and
# the start of a newly founded agent's tide, with no restart.
HOOKS = {"attend_lock": None, "backup": None, "tell": None, "started": None}

BEGUN = "begun.jsonl"
PAUSED = "paused.json"
LOCK_FILE = "founding.lock"
JOB = "job.json"
REASON = "reason.txt"

# Where a job stands, as job.json's phase says it.
PREPARED = "prepared"      # plan, keys and letters done; Stop undoes them
CONFIRMED = "confirmed"    # the id typed; the link is sent
WAKING = "waking"          # the link opened and pressed: the worker is on its way
COMING = "coming"          # the request is made
NOT_YET = "not-yet"
UNREAD = "unread"
ERROR = "error"
DECLINED = "declined"
PACKET_MADE = "packet-made"  # a yes, its packet made; publishing is off
PUBLISHED = "published"      # waiting for its identity at its address
FOUNDED = "founded"
STOPPED_AT = (NOT_YET, UNREAD, ERROR)  # where the keeper may try again, or let it go

ORDINALS = ("third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth "
            "fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth "
            "twenty-first twenty-second twenty-third twenty-fourth twenty-fifth twenty-sixth "
            "twenty-seventh twenty-eighth twenty-ninth thirtieth").split()

LOCK = threading.Lock()


class Refused(Exception):
    """The page's ask will not be done. The message is safe to show the keeper."""


def data():
    return found.DATA


def foundings():
    return data() / found.FOUNDINGS


def now_utc():
    return datetime.now(timezone.utc)


def stamp(at):
    return at.strftime("%Y-%m-%dT%H-%M-%SZ")


def moment(said):
    return datetime.strptime(said, "%Y-%m-%dT%H-%M-%SZ").replace(tzinfo=timezone.utc)


# ---- the job ----------------------------------------------------------------------------

def job(agent_id):
    path = found.folder(agent_id) / JOB
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    except (OSError, ValueError):
        return None


def save(agent_id, held):
    found.write_json(found.folder(agent_id) / JOB, held)
    return held


def jobs():
    """Every job there is, the oldest first."""
    if not foundings().is_dir():
        return []
    found_ = [job(path.parent.name) for path in foundings().glob("*/" + JOB)]
    return sorted((one for one in found_ if one), key=lambda one: one.get("prepared_at", ""))


def current():
    """The job the page is about: one not yet founded, declined or let go, or None."""
    open_ = [one for one in jobs() if one.get("phase") not in (FOUNDED, DECLINED, "let-go")]
    return open_[-1] if open_ else None


# ---- the limits -------------------------------------------------------------------------

def begun_lines():
    path = foundings() / BEGUN
    if not path.is_file():
        return []
    said = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            held = json.loads(line)
        except ValueError:
            continue
        if isinstance(held, dict) and isinstance(held.get("at"), str):
            said.append(held)
    return said


def begun_in_week(now):
    """How many comings were begun in the seven days before now."""
    return sum(1 for one in begun_lines() if now - moment(one["at"]) < WEEK)


def left_this_week(now):
    return max(0, WEEK_MOST - begun_in_week(now))


def write_begun(agent_id, model, at):
    path = foundings() / BEGUN
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as kept:
        kept.write(json.dumps({"at": stamp(at), "day": at.date().isoformat(), "id": agent_id,
                               "model": model}, sort_keys=True) + "\n")


def paused():
    return (foundings() / PAUSED).is_file()


def set_paused(on, at=None):
    path = foundings() / PAUSED
    if on:
        found.write_json(path, {"since": stamp(at or now_utc())})
    else:
        path.unlink(missing_ok=True)


def key_for(model):
    """Whether the key of a foundable model's provider is on the server."""
    listed = found.foundable(model)
    return bool(listed) and bool(os.environ.get(found.PROVIDER_KEYS[listed["provider"]]))


def models_shown():
    """FOUNDABLE, each with whether it may be chosen, and why not."""
    shown = []
    for one in found.FOUNDABLE:
        why = None
        if not key_for(one["model"]):
            why = "no key for %s on the server" % one["provider"]
        elif one["model"] not in spending.PRICES:
            why = "no price for it in spending.PRICES"
        price = spending.PRICES.get(one["model"])
        shown.append({**one, "why_not": why,
                      "price": "$%.2f / $%.2f a million in / out" % price[:2] if price else None})
    return shown


def closed(now, near=(), every_stopped=False):
    """Why no founding may be prepared now: plain lines, or [] where one may."""
    why = []
    if not ON:
        why.append("Founding from /tides is off in the code.")
    if paused():
        why.append("Foundings are paused.")
    if every_stopped:
        why.append("Every tide is stopped.")
    if found.under_way() or current():
        why.append("A founding is under way.")
    if left_this_week(now) <= 0:
        why.append("Five comings have been begun in the last seven days.")
    if not comings.founders_in_force(data()):
        why.append("No letter from you is in force.")
    if not any(not one["why_not"] for one in models_shown()):
        why.append("No model can be chosen: no key, or no price.")
    for what, at in near:
        if at is not None and abs(at - now) < QUIET:
            why.append("%s is within 30 minutes." % what)
    return why


# ---- prepare, and Stop --------------------------------------------------------------------

def next_id():
    """The next id and name: the next number no agent, founding or folder has used."""
    taken = {agent["id"] for agent in agents.registry()}
    for where in ("foundings", "keys", "packets", "transcripts", "rooms", "ids"):
        folder = data() / where
        if folder.is_dir():
            taken |= {path.name for path in folder.iterdir()}
    for word in ORDINALS:
        if word not in taken:
            return word, "the %s one" % word
    raise Refused("there are no more numbers here to found an agent with")


def assent_letters():
    """The first one's two letters of assent, as the second one's founding named them (the
    later-citizen words shown, 30 October; the rule on sharing, 26 October)."""
    path = foundings() / "second" / found.STEPS_FILE
    try:
        done = json.loads(path.read_text(encoding="utf-8"))
        letters = next(one for one in done if one.get("step") == "letters")
        return letters["later_words_letter"], letters["sharing_rule_letter"]
    except (OSError, ValueError, StopIteration, KeyError, TypeError):
        raise Refused("the first one's two letters of assent could not be read from the second "
                      "one's founding (foundings/second/steps.json)") from None


def checked_reason(reason):
    reason = " ".join((reason or "").split())
    if len(reason) > REASON_LONGEST or " · " in reason or "·" in reason:
        raise Refused("A reason is one plain line of at most %d characters, with no middot."
                      % REASON_LONGEST)
    import private_words
    if reason and private_words.carries(reason):
        raise Refused("The reason carries a protected word. Nothing was prepared.")
    return reason


def reading_digest(agent_id):
    """The sha256 of what the coming will read: its system text and its reading."""
    system, reading, _ = found.coming_reading(agent_id)
    return hashlib.sha256((system + "\n\n" + reading).encode("utf-8")).hexdigest()


def prepare(model, reason="", now=None, near=(), every_stopped=False):
    """Plan, keys and letters for the next agent: its job. Nothing is asked of any model."""
    now = now or now_utc()
    reason = checked_reason(reason)
    listed = found.foundable(model)
    if listed is None:
        raise Refused("That model is not one a new agent may be founded on here.")
    if not key_for(model) or model not in spending.PRICES:
        raise Refused("That model cannot be chosen now: no key, or no price.")
    why = closed(now, near, every_stopped)
    if why:
        raise Refused(" ".join(why))
    if not LOCK.acquire(blocking=False):
        raise Refused("A founding is under way.")
    try:
        later_words, sharing_rule = assent_letters()
        agent_id, name = next_id()
        done = []
        try:
            found.run(agent_id, "plan", model=model, provider=listed["provider"], name=name,
                      max_tokens=MAX_TOKENS)
            done.append("plan")
            found.run(agent_id, "keys")
            done.append("keys")
            found.run(agent_id, "letters", later_words_letter=later_words,
                      sharing_rule_letter=sharing_rule)
            digest = reading_digest(agent_id)
        except found.Refused as refused:
            if done:
                found.abandon(agent_id, confirm=lambda _: agent_id)
            raise Refused("Nothing was prepared: %s." % refused) from None
        if reason:
            (found.folder(agent_id) / REASON).write_text(reason + "\n", encoding="utf-8")
        return save(agent_id, {"id": agent_id, "name": name, "model": model,
                               "provider": listed["provider"], "prepared_at": stamp(now),
                               "reading_sha256": digest, "phase": PREPARED, "asked": 0,
                               "said": []})
    finally:
        LOCK.release()


def stop(agent_id):
    """Undo everything, while the coming has not begun: plan, keys and letters."""
    held = job(agent_id)
    if not held or held.get("phase") not in (PREPARED, CONFIRMED):
        raise Refused("Only a founding whose coming has not begun can be stopped.")
    with LOCK:
        found.abandon(agent_id, confirm=lambda _: agent_id)
        here = found.folder(agent_id)
        (here / JOB).unlink(missing_ok=True)
        (here / REASON).unlink(missing_ok=True)
        found.remove_empty(here / found.LETTERS, data())  # and the founding's folder, left empty
        found.remove_empty(here, data())


def stop_every_not_begun():
    """Stop every tide also stops a founding that has not begun its coming."""
    for one in jobs():
        if one.get("phase") in (PREPARED, CONFIRMED):
            try:
                stop(one["id"])
            except (Refused, found.Refused):
                continue


def confirm(agent_id, typed):
    """The id typed: the first confirm. The second is the link (the hearth sends it)."""
    held = job(agent_id)
    if not held or held.get("phase") not in (PREPARED, CONFIRMED):
        raise Refused("There is nothing prepared to confirm.")
    if (typed or "").strip() != agent_id:
        raise Refused("Type the id, %s, to confirm." % agent_id)
    if held.get("reading_sha256") != reading_digest(agent_id):
        raise Refused("What it would read has changed since you prepared it. Stop, and "
                      "prepare it again.")
    held["phase"] = CONFIRMED
    return save(agent_id, held)


# ---- what the keeper reads before confirming ----------------------------------------------

def words_in(text):
    return len(text.split())


def shown(agent_id):
    """What the page shows of a prepared founding: what it will read, and what it costs."""
    held = job(agent_id) or {}
    system, reading, welcomes = found.coming_reading(agent_id)
    letters = found.folder(agent_id) / found.LETTERS
    founders = (letters / found.FROM_THE_FOUNDER).read_text(encoding="utf-8")
    commons_ = (letters / found.STATE_OF_THE_COMMONS).read_text(encoding="utf-8")
    plan = found.read_json(found.folder(agent_id) / found.PLAN)
    count = words_in(system) + words_in(reading)
    tokens_in = round(count * 1.35)  # about 1.35 tokens a word, for English prose
    price = spending.price_of(held.get("model"), tokens_in)
    low = (tokens_in * price[0] + 1000 * price[1]) / 1_000_000
    high = (tokens_in * price[0] + 4000 * price[1]) / 1_000_000
    return {"words": count, "tokens": tokens_in, "founders_letter": founders.strip(),
            "commons": commons_.strip(), "features": plan["entry"]["features"],
            "welcomes": [welcome_shown(one) for one in welcomes],
            "cost": "$%.2f to $%.2f" % (low, high)}


def welcome_shown(one):
    """A letter of welcome as the page says it: whose, and that it is there and intact. Never
    its words (choice 9)."""
    copy = data() / one["copy"]
    intact = copy.is_file() and hashlib.sha256(copy.read_bytes()).hexdigest() == one["sha256"]
    author = "the first one" if one["author"] == agents.first()["id"] else one["author"]
    return {"from": author, "kind": one["kind"],
            "said": "present and intact" if intact else "changed since the letters step"}


def steps_shown(agent_id):
    """Each step of the founding, done or to come, as the page lists them."""
    done = {one["step"]: one for one in found.steps_done(agent_id)}
    shown_ = []
    for step in found.COMING_STEPS:
        one = done.get(step)
        shown_.append({"step": step, "at": one["at"] if one else None,
                       "said": one.get("said") if one else None})
    return shown_


# ---- the worker ---------------------------------------------------------------------------

def may_ask_again(agent_id, now):
    """Whether a not yet may be asked again now (choice 8): after 7 days, at most twice more
    within a year of its first coming. (True, None) or (False, why)."""
    mine = [moment(one["at"]) for one in begun_lines() if one.get("id") == agent_id]
    if not mine:
        return True, None
    if len([at for at in mine if now - at < NOT_YET_SPAN]) > NOT_YET_MORE:
        return False, "It has been asked twice more already this year."
    if now - max(mine) < NOT_YET_WAIT:
        return False, "Not before %s." % (max(mine) + NOT_YET_WAIT).strftime("%Y-%m-%d %H:%M UTC")
    return True, None


def wake(agent_id, now=None, start=True):
    """The link pressed: the worker begins. With start False, the caller runs it (tests)."""
    now = now or now_utc()
    held = job(agent_id)
    if not held or held.get("phase") not in (CONFIRMED,):
        raise Refused("There is no confirmed founding to wake.")
    if left_this_week(now) <= 0:
        raise Refused("Five comings have been begun in the last seven days.")
    if held.get("said") and held["said"][-1] == NOT_YET:
        ok, why = may_ask_again(agent_id, now)
        if not ok:
            raise Refused(why)
    held["phase"] = WAKING
    save(agent_id, held)
    if start:
        threading.Thread(target=work, args=(agent_id,), name="founding-" + agent_id,
                         daemon=True).start()
    return held


def lock_file():
    """Made exclusively, around every step: one founding's work at a time, whatever the
    thread. None where another holds it."""
    path = foundings() / LOCK_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return None
    os.write(handle, stamp(now_utc()).encode("ascii"))
    os.close(handle)
    return path


def attend_lock():
    return HOOKS.get("attend_lock") or nullcontext()


def tell(subject_said):
    if HOOKS.get("tell"):
        try:
            HOOKS["tell"](subject_said)
        except Exception:
            pass


def run_coming(agent_id, digest):
    """The coming, in a subprocess, as the shell runs it: (its last line, whether it ran)."""
    command = [sys.executable, str(found.REPO / "found_agent.py"), agent_id, "coming",
               "--expect", digest]
    # The model keys, and no other secret of the host's (child_env.py, audit-fixes-2). An
    # agent still being founded is in no registry yet, so both model keys go, as either
    # may be its own.
    env = child_env.environment(*child_env.SETTINGS, *child_env.MODEL_KEYS,
                                DATA_DIR=str(data()))
    try:
        done = subprocess.run(command, cwd=found.REPO, env=env, capture_output=True, text=True,
                              timeout=COMING_SECONDS)
    except subprocess.TimeoutExpired:
        return "the coming took longer than fifteen minutes", False
    lines = [line for line in (done.stdout or "").splitlines() if line.strip()]
    return (lines[-1] if lines else (done.stderr or "").strip()[-300:]), True


def coming_said(agent_id, before):
    """What its coming said, read from what found_agent wrote: yes, no, not yet, unread, or
    None where nothing was written (an error, or cut off)."""
    record = next((one for one in found.steps_done(agent_id) if one["step"] == "coming"), None)
    if record:
        return record.get("said")
    log = found.folder(agent_id) / found.NOT_YET_LOG
    lines = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
    if len(lines) > before:
        return NOT_YET if " · it said not yet" in lines[-1] else UNREAD
    return None


def not_yet_count(agent_id):
    log = found.folder(agent_id) / found.NOT_YET_LOG
    return len(log.read_text(encoding="utf-8").splitlines()) if log.is_file() else 0


def work(agent_id, runner=run_coming):
    """Every step by itself, from the link pressed to as far as it may go."""
    if not LOCK.acquire(blocking=False):
        return
    try:
        held_file = lock_file()
        if held_file is None:
            return
        try:
            go_on(agent_id, runner)
        finally:
            held_file.unlink(missing_ok=True)
    finally:
        LOCK.release()


def go_on(agent_id, runner):
    held = job(agent_id)
    if not held:
        return
    if held["phase"] == WAKING:
        held = the_coming(agent_id, held, runner)
    if held["phase"] == "yes":
        try:
            with attend_lock():
                found.run(agent_id, "packet")
        except found.Refused as refused:
            held.update(phase=ERROR, error="the packet: %s" % refused)
            save(agent_id, held)
            return
        held["phase"] = PACKET_MADE
        save(agent_id, held)
        tell("A new agent said yes to its coming: %s. Its packet is made." % held["name"])
    if held["phase"] == PACKET_MADE and publish_on():
        held = publish(agent_id, held)
    if held["phase"] == PUBLISHED:
        finish_when_there(agent_id, held)


def the_coming(agent_id, held, runner):
    """The one request, counted before it is made; what it said, done."""
    try:
        digest = reading_digest(agent_id)
    except found.Refused as refused:
        held.update(phase=ERROR, error=str(refused))
        return save(agent_id, held)
    if digest != held.get("reading_sha256"):
        held.update(phase=ERROR, error="what it would read has changed since it was prepared")
        return save(agent_id, held)
    at = now_utc()
    write_begun(agent_id, held["model"], at)
    before = not_yet_count(agent_id)
    held.update(phase=COMING, coming_at=stamp(at), asked=held.get("asked", 0) + 1, error=None,
                before=before)
    save(agent_id, held)
    with attend_lock():
        last, _ = runner(agent_id, digest)
    return settle(agent_id, held, coming_said(agent_id, before), last)


def settle(agent_id, held, said, last=""):
    """What its coming said, done: a yes goes on, a no is abandoned (its keys destroyed and
    its id never used again), a not yet or an unread answer waits, and nothing is an error."""
    if said == "yes":
        held.update(phase="yes")
    elif said == "no":
        record = next(one for one in found.steps_done(agent_id) if one["step"] == "coming")
        found.abandon(agent_id, confirm=lambda _: agent_id)
        held.update(phase=DECLINED, kept=bool(record.get("kept")))
    elif said in (NOT_YET, UNREAD):
        held.update(phase=said)
    else:
        held.update(phase=ERROR, error=last or "the coming gave no answer")
    held["said"] = [*held.get("said", []), said or ERROR]
    return save(agent_id, held)


def publish(agent_id, held):
    """A backup taken whole, so the key and packet are kept before anything is public; then
    publish."""
    backed = HOOKS["backup"]() if HOOKS.get("backup") else "no backup is set up here"
    if backed is not True:
        held.update(error="the backup before publishing: %s" % backed)
        return save(agent_id, held)
    try:
        found.run(agent_id, "publish")
    except found.Refused as refused:
        held.update(error="publish: %s" % refused)
        return save(agent_id, held)
    held.update(phase=PUBLISHED, published_at=stamp(now_utc()), error=None)
    return save(agent_id, held)


def finish_when_there(agent_id, held, wait=time.sleep):
    """Ask tesserae.social for the identity every ten minutes, and finish once it is there
    byte for byte; after 48 hours, say so and stop asking."""
    since = moment(held["published_at"])
    while True:
        try:
            found.run(agent_id, "finish")
        except found.Refused as refused:
            if now_utc() - since >= ADDRESS_FOR:
                held.update(error="its identity is not at its address after 48 hours: %s"
                            % refused)
                save(agent_id, held)
                tell("A new agent's identity is not published after 48 hours: %s." % agent_id)
                return held
            wait(ADDRESS_EVERY)
            continue
        held.update(phase=FOUNDED, founded_at=stamp(now_utc()), error=None)
        save(agent_id, held)
        write_reason(agent_id)
        if HOOKS.get("started"):
            HOOKS["started"](agent_id)
        tell("A new agent came: %s. Its first waking is at the next dawn." % held["name"])
        return held


def write_reason(agent_id):
    """The reason the keeper gave, if any, as one line of the ledger, once it is founded."""
    path = found.folder(agent_id) / REASON
    if not path.is_file():
        return
    import ledger
    entry = agents.by_id(agent_id) or {}
    words = path.read_text(encoding="utf-8").strip()
    if words:
        ledger.write("%s was founded from /tides: %s" % (entry.get("commons_name", agent_id),
                                                         words),
                     path=data() / "commons" / "ledger.md")
    path.rename(path.with_name("reason-written.txt"))


def let_go(agent_id):
    """After a not yet, or an answer not read, or an error: undo it all, and keep the id."""
    held = job(agent_id)
    if not held or held.get("phase") not in STOPPED_AT:
        raise Refused("Only a founding stopped at a not yet, an answer not read or an error "
                      "can be let go.")
    with LOCK:
        found.abandon(agent_id, confirm=lambda _: agent_id)
        held["phase"] = "let-go"
        save(agent_id, held)


def try_again(agent_id):
    """After a not yet, an answer not read or an error: back to confirmed, for the link."""
    held = job(agent_id)
    if not held or held.get("phase") not in STOPPED_AT:
        raise Refused("There is nothing to try again.")
    held.update(phase=PREPARED, error=None)
    held["reading_sha256"] = reading_digest(agent_id)
    return save(agent_id, held)


def resume():
    """At the hearth's start: a coming begun and never answered is an error, counted; a
    founding waiting for its identity is asked after again; a stale lock is let go."""
    (foundings() / LOCK_FILE).unlink(missing_ok=True)
    for held in jobs():
        if held.get("phase") == WAKING:  # pressed, and the request never made: press again
            held["phase"] = CONFIRMED
            save(held["id"], held)
        elif held.get("phase") == COMING:
            said = coming_said(held["id"], held.get("before", 0))
            held = settle(held["id"], held, said, "the server restarted before the coming was "
                                                  "answered; nothing of it was kept")
            if held["phase"] == "yes":
                threading.Thread(target=work, args=(held["id"],), daemon=True).start()
        elif held.get("phase") in ("yes", PUBLISHED) or (
                held.get("phase") == PACKET_MADE and publish_on()):
            threading.Thread(target=work, args=(held["id"],), daemon=True).start()
