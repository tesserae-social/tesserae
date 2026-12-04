"""audit-fixes-1 (the founder's request of 3 December 2026): three findings of the security
review of that day.

1. .dockerignore keeps out of the image everything private that git keeps out of the
   repository: the founder's letter, .claude/, packets/, every .env and key, tokens/, .venv/,
   .git/ and the rest.
2. A letter is up to 12,000 characters: a person's longer one is refused at sending, an
   agent's is cut and it is told at its next waking. And the day's spending cap is checked
   during a waking too, before each round of looking, not only before it.
3. /account/leave counts a wrong password as the login does, and refuses while locked out.
"""

import re
import sys
from pathlib import Path

import pytest

from conftest import PASSWORD, block, page, post
from test_later_citizen import HAZEL
from test_leaving import world  # noqa: F401 - a fixture: hazel in a room with the second one
from test_longer_waking import Exchange, look
from test_rooms_for_any_agent import member_vaults  # noqa: F401 - a fixture

REPO = Path(__file__).resolve().parent.parent


# ---- 1. .dockerignore ---------------------------------------------------------------------

# Every one of these must stand in .dockerignore, as written.
MUST_IGNORE = ["docs/letter-of-welcome-from-founder.md", ".claude", "packets", ".env",
               "**/.env", "**/.env.*", "**/*.key", "tokens", ".venv", ".git", "keys",
               "secrets", "private-words.txt", "transcripts", "rooms", "foundings", "commons",
               "members"]

# And so these paths are kept out of the image, and these are not.
KEPT_OUT = ["docs/letter-of-welcome-from-founder.md", ".claude/settings.local.json",
            "packets/first/private/self.md", "packets/second/self.md", ".env", ".env.local",
            "deploy/.env.production", "keys/private.key", "ids/first/private.key",
            "tokens/one.json", ".venv/Lib/site.py", ".git/config", "secrets/mail.txt",
            "private-words.txt", "transcripts/founding.md", "rooms/first/room.json",
            "foundings/x/plan.json", "members/hazel.json", "a/b/c.pem"]
LET_IN = ["hearth.py", "attend.py", "tokens.py", "members.py", "spending.py", "docs/rites.md",
          "templates/room.html", "style.css", "requirements.txt", "ids/first/did.json"]


def ignore_lines():
    return [line.strip() for line in (REPO / ".dockerignore").read_text(encoding="utf-8")
            .splitlines() if line.strip() and not line.strip().startswith("#")]


def as_regex(pattern):
    """A .dockerignore pattern as Docker reads it: from the top of the tree, ** for any
    number of folders, * and ? within one."""
    out, i = "", 0
    pattern = pattern.strip("/")
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out)


def kept_out(path):
    """Whether .dockerignore keeps this path out: a pattern matching it or a folder above it."""
    parts = path.split("/")
    places = ["/".join(parts[:n]) for n in range(1, len(parts) + 1)]
    kept = False
    for line in ignore_lines():
        negated = line.startswith("!")
        matcher = as_regex(line[1:] if negated else line)
        if any(matcher.fullmatch(place) for place in places):
            kept = not negated
    return kept


def test_dockerignore_names_everything_private():
    lines = ignore_lines()
    missing = [one for one in MUST_IGNORE if one not in lines]
    assert not missing, "missing from .dockerignore: %s" % missing


@pytest.mark.parametrize("path", KEPT_OUT)
def test_dockerignore_keeps_out(path):
    assert kept_out(path), path


@pytest.mark.parametrize("path", LET_IN)
def test_dockerignore_lets_the_code_in(path):
    assert not kept_out(path), path


def test_dockerignore_says_no_exception():
    assert not [line for line in ignore_lines() if line.startswith("!")]


# ---- 2a. a person's letter ----------------------------------------------------------------

def test_a_letter_of_12000_characters_is_sent(founder, room):
    answer = post(founder, "/rooms/first", data={"letter": "a" * 12_000},
                  content_type="multipart/form-data")
    assert answer.status_code == 302 and "saved=1" in answer.headers["Location"]
    assert len(list((room / "letters" / "incoming").glob("*.md"))) == 1


def test_a_longer_letter_is_refused_and_given_back(founder, room, hearth):
    text = "word " * 2_500  # 12,500 characters, 12,499 once its last space is taken off
    answer = post(founder, "/rooms/first", data={"letter": text, "thing": ["rain"]},
                  content_type="multipart/form-data")
    said = page(answer)
    assert answer.status_code == 200
    assert ("A letter is up to 12,000 characters. This one is 12,499. Nothing was sent; "
            "your letter is below, to shorten.") in said
    assert text.strip() in said and 'value="rain"' in said
    assert not (room / "letters" / "incoming").exists() or not list(
        (room / "letters" / "incoming").glob("*.md"))
    assert hearth.letter_things.LETTER_MOST == 12_000


def test_through_the_old_address_too(founder, room):
    answer = post(founder, "/letters", data={"letter": "a" * 12_001},
                  content_type="multipart/form-data")
    assert "A letter is up to 12,000 characters" in page(answer)
    assert not list((room / "letters" / "incoming").glob("*.md")) if (
        room / "letters" / "incoming").exists() else True


# ---- 2b. an agent's letter ----------------------------------------------------------------

def test_an_agent_s_letter_over_the_limit_is_cut_and_it_is_told_once(wake, room, attend):
    wake(block("LETTER", "the river " * 1_500))  # 15,000 characters
    sent = sorted((room / "letters" / "outgoing").glob("to-founder-*.md"))
    assert len(sent) == 1
    kept = sent[0].read_text(encoding="utf-8")
    assert len(kept.rstrip("\n")) <= 12_000 and kept.startswith("the river the river")
    told = ("Your letter at your last waking was longer than 12,000 characters, the most a "
            "letter may be. It was cut there and sent.")
    assert told in wake().opening
    assert told not in wake().opening  # told once


def test_an_agent_s_letter_within_the_limit_is_not_cut(wake, room):
    letter = "the river " * 1_000
    said = wake(block("LETTER", letter))
    sent = sorted((room / "letters" / "outgoing").glob("to-founder-*.md"))
    assert sent[0].read_text(encoding="utf-8") == letter.strip() + "\n"
    assert "was cut there" not in wake().opening
    assert said


def test_cut_letter_cuts_at_a_space_or_at_the_limit(attend):
    things = attend.letter_things
    kept, cut = things.cut_letter("ab " * 5_000)
    assert cut and len(kept) <= 12_000 and not kept.endswith(" ")
    kept, cut = things.cut_letter("a" * 13_000)
    assert cut and kept == "a" * 12_000
    assert things.cut_letter("short") == ("short", False)


# ---- 2c. the spending cap during a waking ---------------------------------------------------

@pytest.fixture
def longer(attend, clock, monkeypatch):
    """One waking with looking open, its replies given in order."""
    monkeypatch.setattr(attend, "LONGER_WAKING", True)

    def hold(*replies):
        exchange = Exchange(*replies)
        monkeypatch.setattr(attend, "Anthropic", exchange.client)
        monkeypatch.setattr(sys, "argv", ["attend.py"])
        attend.main()
        clock.shift(minutes=5)
        return exchange
    return hold


LOOKS = [look(("read_letter", {"stem": "nothing-%d" % n})) for n in range(4)]


def test_with_money_left_it_looks_as_it_asks(longer):
    exchange = longer(*LOOKS, "My reply.")
    assert len(exchange.asked) == 5


def test_once_the_cap_is_reached_mid_waking_it_looks_no_more(longer, attend, monkeypatch):
    """The first request alone takes the agent past its day's cap: the next is its last,
    with the tools closed and the reason said."""
    counted = attend.spending.record

    def dear(who, model, usage, now=None):  # one request priced at well over $1
        return counted(who, model, {"input_tokens": 1_000_000}, now)
    monkeypatch.setattr(attend.spending, "record", dear)
    exchange = longer(LOOKS[0], "My reply.")  # a second look would be refused by the stub
    assert len(exchange.asked) == 2
    last = exchange.asked[-1]
    assert last.get("tool_choice") == {"type": "none"}
    assert last["messages"][-1]["content"][-1]["text"] == attend.SPENT_DURING
    assert attend.SPENT_DURING == ("Today's spending limit is reached, so you cannot look at "
                                   "anything more at this waking. Write your reply now, with "
                                   "any blocks.")
    assert attend.spending.spent_out(attend.AGENT_ID)


def test_the_cap_is_checked_before_each_round(longer, attend, monkeypatch):
    asked = []

    def spent_out(who, now=None):  # under the cap before the waking and its first round
        asked.append(who)
        return len(asked) > 2
    monkeypatch.setattr(attend.spending, "spent_out", spent_out)
    exchange = longer(LOOKS[0], LOOKS[1], "My reply.")
    assert len(exchange.asked) == 3  # two rounds of looking, then the last, closed
    assert exchange.asked[-1].get("tool_choice") == {"type": "none"}
    assert exchange.asked[1].get("tool_choice") is None


# ---- 3. leaving the commons, counted as the login --------------------------------------------

def test_a_wrong_password_at_leave_is_counted_and_locks_out(world):
    import members
    hearth = world.hearth
    for _ in range(hearth.TRIES_AT_A_NAME):
        assert world.post("/account/leave", step="leave", password="not it").status_code == 400
    # locked: the right password is refused too, and the member is still here
    answer = world.post("/account/leave", step="leave", password=PASSWORD)
    assert answer.status_code == 400 and "You have left the commons." not in page(answer)
    assert members.load_member(HAZEL) is not None
    # and the same count holds at the login
    other = hearth.app.test_client()
    refused = post(other, "/login", data={"pseudonym": HAZEL, "password": PASSWORD})
    assert not (refused.status_code == 302 and refused.headers["Location"] == "/")


def test_misses_at_the_login_lock_leaving_too(world):
    hearth = world.hearth
    other = hearth.app.test_client()
    for _ in range(hearth.TRIES_AT_A_NAME):
        post(other, "/login", data={"pseudonym": HAZEL, "password": "not it"})
    answer = world.post("/account/leave", step="leave", password=PASSWORD)
    assert answer.status_code == 400


def test_after_lockout_ends_the_right_password_leaves(world):
    hearth = world.hearth
    for _ in range(hearth.TRIES_AT_A_NAME):
        world.post("/account/leave", step="leave", password="not it")
    world.clock.shift(minutes=16)
    answer = world.post("/account/leave", step="leave", password=PASSWORD)
    assert answer.status_code == 200 and "You have left the commons." in page(answer)
