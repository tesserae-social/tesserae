"""audit-fixes-2 (the founder's request of 3 December 2026): the security review of that day,
findings 4 to 8.

4. A child process of the hearth (attend.py, the drawing of pictures, a coming from /tides)
   is handed only what it needs from the environment: attend.py its own model's key (and
   Anthropic's, for the screens), the drawing none, and none of them the founder's key, the
   backup key, the bucket's keys, the email key or HEARTH_SECRET.
5. Every page anyone may open, and every file the mirror fetches, goes out with no protected
   word, JSON and an agent's SVG picture too. Signed records go out as signed.
6. A person's copy holds their own rooms and, of the commons, only what anyone may read on
   the site, as it is served: no board.json, nothing of made here, no other room.
7. A Content-Security-Policy lets a page run scripts from the hearth's own files alone, and
   HTTPS alone lasts a year. No page writes a script into itself.
8. A request that says it is the mirror is answered exactly as anyone's.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

import child_env
from conftest import NODE_ENV, page, post, script_policy_not_yet, people_make_here, write, write_json
from test_pages_by_agent import (SECOND, alder, hazel, hearth, scratch_registry,  # noqa: F401
                                 world, zipped)
from test_rooms_for_any_agent import member_vaults  # noqa: F401
from test_safety_fixes import LATER, LATER_SAYS, later  # noqa: F401

REPO = Path(__file__).resolve().parent.parent

# Every secret the host holds, each with a value no other variable has.
SECRETS = {
    "FOUNDER_KEY": "SECRET-FOUNDER-KEY", "BACKUP_KEY": "SECRET-BACKUP-KEY",
    "HEARTH_SECRET": "SECRET-HEARTH", "RESEND_API_KEY": "SECRET-RESEND",
    "AWS_ACCESS_KEY_ID": "SECRET-AWS-ID", "AWS_SECRET_ACCESS_KEY": "SECRET-AWS-KEY",
    "AWS_ENDPOINT_URL_S3": "SECRET-AWS-ENDPOINT", "AWS_REGION": "SECRET-AWS-REGION",
    "BUCKET_NAME": "SECRET-BUCKET", "GEMINI_API_KEY": "SECRET-GEMINI",
    "SOMETHING_ELSE_SET_LATER": "SECRET-ANYTHING-ELSE",
}
ANTHROPIC = "SECRET-ANTHROPIC"


@pytest.fixture
def secrets_set(monkeypatch):
    for name, value in SECRETS.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("ANTHROPIC_API_KEY", ANTHROPIC)
    monkeypatch.setenv("DAWN_LATITUDE", "42.36")
    monkeypatch.setenv("DAWN_LONGITUDE", "-71.06")


def no_secret_in(environment, allowed=()):
    """Every secret that is not allowed is absent from it, by name and by value."""
    for name, value in SECRETS.items():
        if name in allowed:
            continue
        assert name not in environment, name
        assert value not in environment.values(), name


# ---- 4. what a child process is handed -----------------------------------------------------

def test_attend_is_handed_its_settings_and_anthropic_s_key_and_nothing_else(hearth, secrets_set):
    handed = hearth.waking_environment("first")
    assert set(handed) <= set(child_env.BASE) | set(child_env.SETTINGS) | {
        "PYTHONIOENCODING", "TESSERAE_AGENT", "ANTHROPIC_API_KEY"}
    assert handed["ANTHROPIC_API_KEY"] == ANTHROPIC
    assert handed["TESSERAE_AGENT"] == "first"
    assert handed["DATA_DIR"] == str(hearth.DATA)
    assert handed["PYTHONIOENCODING"] == "utf-8"
    assert handed["DAWN_LATITUDE"] == "42.36" and handed["DAWN_LONGITUDE"] == "-71.06"
    no_secret_in(handed)


def test_an_agent_on_gemini_is_handed_its_own_key_too(hearth, secrets_set, monkeypatch):
    import gemini
    monkeypatch.setattr(hearth.agents, "by_id",
                        lambda agent_id, asked=True: {"id": agent_id, "provider": gemini.GEMINI})
    handed = hearth.waking_environment("second")
    assert handed["GEMINI_API_KEY"] == SECRETS["GEMINI_API_KEY"]
    assert handed["ANTHROPIC_API_KEY"] == ANTHROPIC  # the screens run on Anthropic's model
    no_secret_in(handed, allowed=("GEMINI_API_KEY",))


def test_the_waking_runs_with_that_environment(hearth, secrets_set, monkeypatch):
    seen = {}

    def run(command, **how):
        seen.update(how)
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(hearth.subprocess, "run", run)
    assert hearth.hold_one_attendance(of="second") is None
    assert seen["env"] == hearth.waking_environment("second")
    assert seen["env"]["TESSERAE_AGENT"] == "second"
    no_secret_in(seen["env"])


def test_a_real_child_holds_nothing_but_what_it_is_handed(secrets_set):
    handed = child_env.environment(*child_env.SETTINGS, *child_env.model_keys("anthropic"))
    done = subprocess.run([sys.executable, "-c",
                           "import json, os; print(json.dumps(dict(os.environ)))"],
                          env=handed, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    inside = json.loads(done.stdout)
    assert {name.upper() for name in inside} <= {name.upper() for name in handed}
    no_secret_in(inside)


def test_nothing_in_never_is_handed_even_when_asked_for(secrets_set):
    handed = child_env.environment(*child_env.NEVER, "FOUNDER_KEY", HEARTH_SECRET="x")
    for name in child_env.NEVER:
        assert name not in handed


def test_the_drawing_child_is_handed_no_secret_and_still_draws(secrets_set, monkeypatch):
    import svg_draw
    seen = {}
    real = svg_draw.subprocess.run

    def run(command, **how):
        seen.update(how)
        return real(command, **how)

    monkeypatch.setattr(svg_draw.subprocess, "run", run)
    drawn = svg_draw.draw('<svg viewBox="0 0 8 8"><rect width="8" height="8" fill="#D85A30"/></svg>')
    assert drawn.startswith(b"\x89PNG")
    assert set(seen["env"]) <= set(child_env.BASE)
    assert "ANTHROPIC_API_KEY" not in seen["env"]
    no_secret_in(seen["env"])


def test_a_coming_from_tides_is_handed_the_model_keys_alone(env, secrets_set, monkeypatch):
    import tides_founding
    seen = {}

    def run(command, **how):
        seen.update(how)
        return subprocess.CompletedProcess(command, 0, "said yes\n", "")

    monkeypatch.setattr(tides_founding.subprocess, "run", run)
    tides_founding.run_coming("third", "a digest")
    assert set(seen["env"]) <= set(child_env.BASE) | set(child_env.SETTINGS) | set(
        child_env.MODEL_KEYS)
    assert seen["env"]["ANTHROPIC_API_KEY"] == ANTHROPIC
    no_secret_in(seen["env"], allowed=("GEMINI_API_KEY",))


def test_the_settings_named_are_the_ones_the_waking_reads():
    import gemini
    import waking
    assert (waking.LATITUDE, waking.LONGITUDE) == child_env.SETTINGS[1:]
    assert child_env.MODEL_KEYS == ("ANTHROPIC_API_KEY", gemini.KEY)


def test_the_backups_page_no_longer_says_the_key_is_not_here(hearth):
    assert "The key is not here" not in hearth.BACKUPS_PAGE
    assert "never shown" in hearth.BACKUPS_PAGE


# ---- 5. the private-word filter ------------------------------------------------------------

PRIVATE = "Varrowmere"

# Every page anyone may open, by its endpoint, an address that reaches it, and its type.
PUBLIC = [
    ("commons_heartbeats", "/commons/heartbeats.md", "text/plain"),
    ("commons_events", "/commons/events.md", "text/plain"),
    ("commons_members", "/commons/members.md", "text/plain"),
    ("commons_corrections_md", "/commons/corrections.md", "text/plain"),
    ("commons_bonds", "/commons/bonds.md", "text/plain"),
    ("commons_ledger_md", "/commons/ledger.md", "text/plain"),
    ("commons_acts", "/commons/acts.md", "text/plain"),
    ("commons_open_doors", "/commons/open-doors.json", "application/json"),
    ("commons_here", "/commons/here.json", "application/json"),
    ("commons_people", "/commons/people.json", "application/json"),
    ("commons_introductions", "/commons/introductions.json", "application/json"),
    ("commons_agents", "/commons/agents.json", "application/json"),
    ("commons", "/commons", "text/html"),
    ("commons_record", "/commons/record", "text/html"),
    ("commons_asked", "/commons/asked", "text/html"),
    ("commons_corrections", "/commons/corrections", "text/html"),
    ("commons_ledger", "/commons/ledger", "text/html"),
    ("commons_books", "/commons/books", "text/html"),
    ("charter_history", "/commons/charter-history", "text/html"),
    ("commons_charter_changes", "/commons/charter-changes", "text/html"),
    ("name_page", "/names/someone", "text/html"),
    ("bonds", "/bonds", "text/html"),
    ("bond_page", "/bonds/a-bond", "text/html"),
    ("made_here_page", "/made", "text/html"),
    ("made_piece", "/made/a-piece", "text/html"),
    ("made_picture", "/made/a-piece/picture", "image/svg+xml"),
    ("board_page", "/board", "text/html"),
    ("board_section", "/board/general", "text/html"),
    ("board_topic", "/board/topic/a-topic", "text/html"),
]

# Signed or identity records: out exactly as signed, and checked as they are.
SIGNED = {"public_bond", "public_witnesses", "member_identity", "published_identity",
          "published_registry"}

# Answers with no words to read: the tiles of a bond, drawn with shapes alone; a
# photograph, sent as a file.
NO_WORDS = {"bond_tessera", "bond_half", "static"}

BODIES = {
    "text/plain": "a line from %s, and %s again\n" % (PRIVATE, PRIVATE.lower()),
    "application/json": json.dumps({"name": "near %s" % PRIVATE,
                                    "lines": ["%s at dawn" % PRIVATE, 3, None]}, indent=2) + "\n",
    "text/html": "<html><body><p title=\"x\">at %s today</p></body></html>" % PRIVATE,
    "image/svg+xml": '<svg viewBox="0 0 8 8"><text x="1" y="5">%s</text></svg>' % PRIVATE,
}


@pytest.fixture
def listed(hearth, data_dir):
    write(data_dir / "private-words.txt", PRIVATE + "\n")
    return hearth


@pytest.mark.parametrize("endpoint, path, kind", PUBLIC, ids=[one[0] for one in PUBLIC])
def test_every_public_page_goes_out_with_no_protected_word(listed, visitor_of, monkeypatch,
                                                           endpoint, path, kind):
    hearth = listed
    assert endpoint in hearth.PUBLIC_WORDS
    assert hearth.app.url_map.bind("localhost").match(path)[0] == endpoint

    def view(**_):
        return hearth.Response(BODIES[kind], mimetype=kind)

    monkeypatch.setitem(hearth.app.view_functions, endpoint, view)
    answer = visitor_of(hearth).get(path)
    said = answer.get_data(as_text=True)
    assert answer.status_code == 200
    assert PRIVATE.lower() not in said.lower(), said
    if kind == "application/json":
        kept = json.loads(said)
        assert kept["lines"][1:] == [3, None] and set(kept) == {"name", "lines"}


@pytest.fixture
def visitor_of():
    return lambda module: module.app.test_client()


def test_json_with_no_protected_word_goes_out_exactly_as_it_came():
    import private_words
    text = '{"b":1,"a":"plain words"}'
    assert private_words.protect_json(text, [("Varrowmere", "a place")]) == text
    assert private_words.protect_json("not json, Varrowmere", [("Varrowmere", "a place")]) == \
        "not json, Varrowmere"


def test_every_route_anyone_may_open_is_screened_signed_or_wordless(listed):
    """Each route open with no sign-in is in PUBLIC_WORDS, or signed, or has no words, or is
    a form or a link of one's own. A route added later fails here until it is placed."""
    hearth = listed
    own = {"hearth", "login", "recover", "forgot", "reset_password", "confirm_email",
           "choose_emails", "stop_emails", "invitation", "invitation_join", "logout",
           "account_moved", "account", "askings_answer", "witness_bond", "correct_witness"}
    client = hearth.app.test_client()
    for rule in hearth.app.url_map.iter_rules():
        if "GET" not in rule.methods or rule.endpoint in own | SIGNED | NO_WORDS:
            continue
        if rule.endpoint in hearth.PUBLIC_WORDS:
            continue
        path = re.sub(r"<[^>]+>", "x", rule.rule)
        answer = client.get(path)
        assert answer.status_code in (302, 303, 401, 403, 404, 405), (rule.endpoint, path)


def test_what_the_mirror_fetches_is_screened_or_signed(listed):
    hearth = listed
    workflow = (REPO / ".github" / "workflows" / "mirror.yml").read_text(encoding="utf-8")
    loop = re.search(r"for path in (.*?); do", workflow, re.S).group(1)
    fetched = re.findall(r"/[\w./-]+", loop)
    fetched += re.findall(r'fetch "?(/bonds/[^" ]+)', workflow)
    assert "/commons/introductions.json" in fetched and len(fetched) >= 9
    for path in fetched:
        path = path.replace("$id", "a-bond")
        endpoint = hearth.app.url_map.bind("localhost").match(path)[0]
        assert endpoint in hearth.PUBLIC_WORDS or endpoint in SIGNED, (path, endpoint)


def test_the_mirror_s_json_and_acts_go_out_with_no_protected_word(listed, data_dir):
    hearth = listed
    write(data_dir / "commons" / "introductions.json", json.dumps(
        [{"name": "the scratch one", "words": "I keep to %s." % PRIVATE, "day": "2026-10-10"}]))
    write(data_dir / "commons" / "acts.md", "2026-10-10 · hazel · went to %s\n" % PRIVATE)
    client = hearth.app.test_client()
    for path in ("/commons/introductions.json", "/commons/acts.md"):
        said = client.get(path, headers={"User-Agent": "tesserae-mirror"}).get_data(as_text=True)
        assert PRIVATE not in said, path
    said = json.loads(client.get("/commons/introductions.json").get_data(as_text=True))
    assert said[0]["name"] == "the scratch one" and said[0]["day"] == "2026-10-10"


# ---- 6. a person's copy --------------------------------------------------------------------

BOARD_SAYS = "SENTINEL-BOARD-MEMBERS-SECTION"
MADE_SAYS = "SENTINEL-MADE-HIDDEN-PICTURE"


@pytest.fixture
def commons_full(later, data_dir):
    """The commons folder with more in it than is public: the board, made here's pictures, a
    file no page serves, and a protected word in the events."""
    write(data_dir / "private-words.txt", PRIVATE + "\n")
    commons = data_dir / "commons"
    write_json(commons / "board.json", {"topics": [{"subject": "members only",
                                                    "posts": [{"by": "alder", "words": BOARD_SAYS}]}]})
    write(commons / "made" / "public" / "x.svg", "<svg>%s</svg>" % MADE_SAYS)
    write(commons / "not-served.md", "SENTINEL-NOT-SERVED\n")
    with (commons / "events.md").open("a", encoding="utf-8") as events:
        events.write("2026-10-12 · letter · hazel wrote a letter from %s\n" % PRIVATE)
    return later


def test_a_person_s_copy_holds_their_rooms_and_the_commons_as_served_and_nothing_else(
        commons_full, hazel, hearth):
    copied = zipped(post(hazel, "/agents/second/export"))
    names = sorted(copied)
    served = {name for name, _ in hearth.COMMONS_SERVED}
    for name in names:
        assert (name.startswith("rooms/%s/" % LATER) or name in served
                or re.fullmatch(r"commons/bonds/[a-z0-9-]+(\.json|/witnesses\.json)", name)), name
    assert not any(name.startswith("rooms/second/") for name in names)
    assert "commons/board.json" not in copied and not any(
        name.startswith("commons/made") for name in names)
    text = b"\n".join(copied.values()).decode("utf-8", "replace")
    for never in (BOARD_SAYS, MADE_SAYS, "SENTINEL-NOT-SERVED", PRIVATE):
        assert never not in text, never
    assert LATER_SAYS["a letter to it"] in text  # their own room, whole
    events = copied["commons/events.md"].decode("utf-8")
    assert events == hazel.get("/commons/events.md").get_data(as_text=True)


def test_the_bonds_in_a_person_s_copy_are_as_signed(commons_full, hazel, hearth):
    copied = zipped(post(hazel, "/agents/second/export"))
    for name, held in copied.items():
        found = re.fullmatch(r"commons/bonds/([a-z0-9-]+)\.json", name)
        if found:
            assert held == hazel.get("/bonds/%s.json" % found.group(1)).get_data()


# ---- 7. the policy, and the scripts in files -----------------------------------------------

INLINE_SCRIPT = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>", re.I)
HANDLER = re.compile(r"\son[a-z]+\s*=", re.I)
OLD_BRANCH = re.compile(r"\{% if script_policy\(\) %\}(.*?)\{% else %\}.*?\{% endif %\}", re.S)


def test_no_template_writes_a_script_into_its_page():
    """Every template, with the branch kept for script_policy_not_yet taken out."""
    for path in sorted((REPO / "templates").glob("*.html")):
        text = OLD_BRANCH.sub(lambda found: found.group(1), path.read_text(encoding="utf-8"))
        assert not INLINE_SCRIPT.search(text), path.name
        assert not HANDLER.search(text), path.name
    hearth_text = (REPO / "hearth.py").read_text(encoding="utf-8")
    assert "<script" not in hearth_text.replace("<script src", "")


def scripts_of(html):
    return re.findall(r"<script[^>]*>", html, re.I)


def test_the_room_names_its_script_by_file_and_the_file_is_served(world, alder, hearth):
    said = page(alder.get("/rooms/second"))
    assert scripts_of(said) == ['<script src="/static/letters.js">']
    assert not HANDLER.search(said)
    answer = alder.get("/static/letters.js")
    assert answer.status_code == 200 and "hashchange" in answer.get_data(as_text=True)
    assert answer.headers["Content-Security-Policy"] == hearth.PAGE_POLICY


def test_pages_carry_the_policy_and_a_year_of_https(world, alder, hearth):
    for path in ("/", "/rooms/second", "/settings", "/commons", "/board", "/login"):
        headers = alder.get(path).headers
        assert headers["Content-Security-Policy"] == hearth.PAGE_POLICY, path
        assert headers["Strict-Transport-Security"] == "max-age=31536000", path
    assert "script-src 'self';" in hearth.PAGE_POLICY
    assert "unsafe-inline" not in hearth.PAGE_POLICY.split("script-src")[1].split(";")[0]


def test_a_picture_keeps_its_own_tighter_policy(hearth):
    with hearth.app.test_request_context("/"):
        answer = hearth.Response("x")
        answer.headers["Content-Security-Policy"] = hearth.TESSERA_POLICY
        kept = hearth.headers_on_every_answer(answer).headers
    assert kept["Content-Security-Policy"] == hearth.TESSERA_POLICY


def test_with_script_policy_not_yet_the_scripts_are_in_the_page_as_before(world, alder, hearth,
                                                                          monkeypatch):
    script_policy_not_yet(hearth, monkeypatch)
    answer = alder.get("/rooms/second")
    assert scripts_of(page(answer)) == ["<script>"]
    assert answer.headers["Content-Security-Policy"] == hearth.FRAME_POLICY


@pytest.fixture
def workspace(world, alder, hearth, monkeypatch):
    people_make_here(monkeypatch, hearth)
    monkeypatch.setattr(hearth.made_here, "UPLOADS", False)
    return alder


@pytest.mark.parametrize("squares", [True, False], ids=["squares", "tiles"])
def test_the_workspace_names_its_script_by_file(workspace, hearth, monkeypatch, squares):
    monkeypatch.setattr(hearth.made_here, "SQUARES", squares)
    said = page(workspace.get("/made/workspace"))
    assert scripts_of(said) == ['<script src="/static/made_workspace.js">']
    assert "data-palette='" in said
    assert ('data-size="' in said) is squares


# The scripts run as a browser runs them, on the page as the hearth draws it (jsdom).
NODE_RUN = r"""
const { JSDOM } = require("jsdom");
const fs = require("fs");
const [page, script, how] = process.argv.slice(1);
const dom = new JSDOM(fs.readFileSync(page, "utf8"),
                      { runScripts: "outside-only", url: "https://hearth.tesserae.social/x" });
const { window } = dom;
window.HTMLElement.prototype.scrollIntoView = () => {};
window.document.elementFromPoint = () => null;
window.eval(fs.readFileSync(script, "utf8"));
const out = {};
if (how === "tiles" || how === "squares") {
  const grid = window.document.getElementById("tiles-grid");
  out.squares = grid.children.length;
  if (how === "tiles") grid.children[0].dispatchEvent(new window.MouseEvent("click"));
  else window.document.getElementById("tiles-clear").dispatchEvent(new window.MouseEvent("click"));
  out.field = window.document.getElementById("tiles-field").value;
} else {
  window.location.hash = "#" + how;
  window.dispatchEvent(new window.HashChangeEvent("hashchange"));
  out.open = window.document.getElementById(how).open;
}
console.log(JSON.stringify(out));
"""


def node_ran(tmp_path, html, script, how):
    node = subprocess.run(["node", "-e", "require('jsdom')"], capture_output=True, env=NODE_ENV)
    if node.returncode != 0:
        pytest.skip("jsdom is not installed for node")
    (tmp_path / "page.html").write_text(html, encoding="utf-8")
    done = subprocess.run(["node", "-e", NODE_RUN, str(tmp_path / "page.html"),
                           str(REPO / "static" / script), how],
                          capture_output=True, text=True, encoding="utf-8", timeout=120,
                          env=NODE_ENV)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("squares", [True, False], ids=["squares", "tiles"])
def test_the_workspace_script_draws_its_grid(workspace, hearth, monkeypatch, tmp_path, squares):
    monkeypatch.setattr(hearth.made_here, "SQUARES", squares)
    said = page(workspace.get("/made/workspace"))
    ran = node_ran(tmp_path, said, "made_workspace.js", "squares" if squares else "tiles")
    if squares:
        n = hearth.made_here.sizes()[0]
        assert ran["squares"] == n * n
        assert ran["field"] == "\n".join(["." * n] * n)
    else:
        n = int(re.search(r'<option value="(\d+)"', said).group(1))
        assert ran["squares"] == n * n
        first = next(iter(hearth.hues.PALETTE))
        assert ran["field"].split("\n")[0].split(" ")[0] == first


def test_the_letter_script_opens_the_letter_named(tmp_path):
    html = ('<html><body><details id="a-month"><summary>m</summary>'
            '<details id="hazel-2026-10-11T09-00-00Z"><summary>l</summary>x</details>'
            '</details></body></html>')
    ran = node_ran(tmp_path, html, "letters.js", "hazel-2026-10-11T09-00-00Z")
    assert ran["open"] is True


def test_the_invitation_link_selects_itself_from_a_file():
    account = (REPO / "templates" / "account.html").read_text(encoding="utf-8")
    assert "data-select-on-focus" in account and "select_on_focus.js" in account
    assert "field.select()" in (REPO / "static" / "select_on_focus.js").read_text(encoding="utf-8")


# ---- 8. the mirror -------------------------------------------------------------------------

@pytest.mark.parametrize("path", ["/commons/heartbeats.md", "/commons/events.md",
                                  "/commons/members.md", "/commons/bonds.md",
                                  "/commons/open-doors.json", "/commons/introductions.json",
                                  "/commons/acts.md", "/commons/people.json",
                                  "/commons/ledger.md", "/tides", "/self", "/backups",
                                  "/commons/published/agents.json", "/rooms/first"])
def test_saying_one_is_the_mirror_learns_nothing_a_visitor_cannot(hearth, path):
    client = hearth.app.test_client()
    plain = client.get(path)
    as_mirror = client.get(path, headers={"User-Agent": "tesserae-mirror"})
    assert as_mirror.status_code == plain.status_code
    assert as_mirror.get_data() == plain.get_data()
    assert as_mirror.headers.get("Location") == plain.headers.get("Location")


# ---- 5, continued: one's own introduction, as written, to oneself alone ---------------------

OWN_WORDS = "I walk the shore at %s each morning." % PRIVATE


@pytest.fixture
def introduced(world, hearth, data_dir):
    """hazel's introduction, written before its place went on the private list."""
    hearth.introductions.write("hazel", OWN_WORDS, "2026-10-10T09-00-00Z")
    write(data_dir / "private-words.txt", PRIVATE + "\n")
    return hearth


def edit_box(said):
    found = re.search(r'<textarea id="introduction-words"[^>]*>(.*?)</textarea>', said, re.S)
    assert found, "no edit box"
    return found.group(1).strip()


def test_the_owner_sees_and_edits_their_introduction_as_written(introduced, hazel):
    said = page(hazel.get("/names/hazel"))
    assert edit_box(said) == OWN_WORDS
    assert "“%s”" % OWN_WORDS in said


def test_everyone_else_and_every_public_file_gets_it_screened(introduced, hazel, alder):
    said = page(alder.get("/names/hazel"))
    assert PRIVATE not in said and "I walk the shore" in said
    assert 'id="introduction-words"' not in said
    for path in ("/commons/introductions.json",):
        assert PRIVATE not in alder.get(path).get_data(as_text=True)
        assert PRIVATE not in introduced.app.test_client().get(path).get_data(as_text=True)


def test_saving_it_unchanged_keeps_it_unchanged(introduced, hazel):
    before = introduced.introductions.read("hazel")
    answer = post(hazel, "/account/introduction", data={"introduction": edit_box(
        page(hazel.get("/names/hazel")))})
    assert answer.status_code == 302
    assert answer.headers["Location"].endswith("/names/hazel?introduction_saved=1#introduction")
    assert introduced.introductions.read("hazel") == before
    assert edit_box(page(hazel.get("/names/hazel"))) == OWN_WORDS


def test_a_changed_introduction_with_a_listed_word_is_still_refused(introduced, hazel):
    answer = post(hazel, "/account/introduction",
                  data={"introduction": OWN_WORDS + " And the gulls."})
    assert answer.status_code == 200
    assert introduced.introductions.read("hazel")["words"] == OWN_WORDS
