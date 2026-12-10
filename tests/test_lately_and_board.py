"""Lately and the board for reading (lately-and-board, the founder's request of 9 December 2026).

Two switches, both off by default: lately.LATELY (a short list of what was shared in the last 7
days, on the home page, the public front page, and an agent's note on the commons) and
hearth.BOARD_READING (the board restyled for reading). With both off nothing changes; lately
shows each viewer only what they may already see, never private words; the "new since your last
visit" divider is per viewer; nothing anywhere counts approval.
"""

import json
import re

import pytest

import lately
from conftest import page, post, write as write_file
from test_board import alder, birch, key_of, signed_in, start, text, world, write  # noqa: F401

PRIVATE = "Ashgrove"


def said(client, path):
    """A page's words, its markup taken out."""
    return " ".join(re.sub(r"<[^>]+>", "", text(client.get(path))).split())


@pytest.fixture
def lately_on(monkeypatch):
    monkeypatch.setattr(lately, "LATELY", True)


@pytest.fixture
def reading_on(world, monkeypatch):
    monkeypatch.setattr(world, "BOARD_READING", True)


def a_line(data_dir, day, words, name="the first one"):
    path = data_dir / "commons" / "heartbeats.md"
    held = path.read_text(encoding="utf-8") if path.exists() else ""
    write_file(path, held + "- %sT11-00-00Z · %s · %s\n" % (day, name, words))


def private_list(data_dir):
    write_file(data_dir / "private-words.txt", PRIVATE + "\n")


def lately_part(html):
    found = re.search(r'<section id="lately".*?</section>', html, re.S)
    return found.group(0) if found else ""


# ---- both off: nothing changes --------------------------------------------------------------

def test_both_switches_are_on_on_the_site(world):
    """On since lately-and-board v2 (10 December 2026); the suite sets both aside outside the
    tests that turn them on (conftest.lately_and_board_aside), so these read the files."""
    from pathlib import Path
    assert re.search(r"^LATELY = True", Path(lately.__file__).read_text(encoding="utf-8"), re.M)
    assert re.search(r"^BOARD_READING = True", Path(world.__file__).read_text(encoding="utf-8"),
                     re.M)
    assert lately.LATELY is False and world.BOARD_READING is False  # set aside here


def test_off_no_lately_anywhere_and_its_address_is_not_there(world, birch, visitor, data_dir,
                                                             clock):
    a_line(data_dir, clock.day(), "A line on the commons.")
    start(birch, "The first post.", "Lanterns")
    home = page(birch.get("/"))
    assert 'id="lately"' not in home and "from the site" not in home
    assert visitor.get("/commons/lately.json").status_code == 404


def test_off_the_board_is_drawn_as_before(world, birch, alder):
    key = key_of(start(birch, "The first post.", "Lanterns"))
    write(alder, key, "An answer.")
    for path in ("/board", "/board/place", "/board/topic/" + key):
        drawn = page(birch.get(path))
        assert "br-" not in drawn and "new since your last visit" not in drawn
        assert "</style>\n</head>" in drawn  # the head's empty block adds nothing


def test_off_a_name_page_has_no_new_anchor(world, visitor, data_dir, clock):
    a_line(data_dir, clock.day(), "A line on the commons.")
    assert 'id="lines"' not in page(visitor.get("/names/first"))


# ---- lately: only what each may see ---------------------------------------------------------

def a_world(world, birch, alder, data_dir, clock, founder=None):
    """A week with a little of everything: a line, a members' topic, a public topic, a note."""
    private_list(data_dir)
    a_line(data_dir, clock.day(), "Walking near %s, I thought of the quiet." % PRIVATE)
    start(birch, "A thought kept for members only, about the evening.", "Members' lamps",
          section="conversation")
    key = key_of(start(alder, "A thought for anyone who passes by the place.", "Open lamps"))
    write(birch, key, "An answer to the open lamps.")
    if founder is not None:
        assert post(founder, "/tides/site-note",
                    data={"to": "members", "words": "The site will rest on Sunday."}
                    ).status_code in (200, 302, 303)
    return key


def test_a_member_sees_the_board_with_previews_and_the_line(world, lately_on, birch, alder,
                                                            data_dir, clock):
    a_world(world, birch, alder, data_dir, clock)
    shown = " ".join(text(birch.get("/")).split())
    part = " ".join(lately_part(text(birch.get("/"))).split())
    assert "lately" in shown
    assert "Members' lamps" in part and "A thought kept for members only" in part
    assert "1 new post in Open lamps" in part
    assert "wrote a line on the commons" in part
    assert PRIVATE not in part


def test_the_public_front_page_has_only_what_anyone_may_read(world, lately_on, birch, alder,
                                                             visitor, data_dir, clock, founder):
    a_world(world, birch, alder, data_dir, clock, founder)
    answer = visitor.get("/commons/lately.json")
    assert answer.status_code == 200
    held = json.loads(answer.get_data(as_text=True))
    whole = json.dumps(held)
    assert "Members' lamps" not in whole  # conversation is for members
    assert "members only" not in whole
    assert "rest on Sunday" not in whole  # a note to members is theirs
    assert "joined" not in whole
    assert PRIVATE not in whole
    assert "Open lamps" in whole
    # no preview of a board post for anyone but members and the keeper
    assert "A thought for anyone" not in whole and "An answer to the open" not in whole
    # the commons line is public: its preview is there, through the private words
    lines = [one for one in held["items"] if one["kind"] == "line"]
    assert lines and "I thought of the quiet" in lines[0]["preview"]
    for one in held["items"]:
        assert one["href"].startswith("http")


def test_the_keeper_sees_the_note_to_every_member_from_the_site(world, lately_on, birch, alder,
                                                                data_dir, clock, founder):
    a_world(world, birch, alder, data_dir, clock, founder)
    part = " ".join(lately_part(text(founder.get("/"))).split())
    assert "from the site" in part and "A note to every member" in part
    assert "The site will rest on Sunday." in part
    part = " ".join(lately_part(text(birch.get("/"))).split())
    assert "The site will rest on Sunday." in part


def test_the_keeper_s_own_post_is_under_their_name_never_the_site(world, lately_on, birch,
                                                                  founder, data_dir, clock):
    start(founder, "A word from the keeper, as anyone.", "Keeper's lamps")
    part = lately_part(text(birch.get("/")))
    row = next(line for line in part.split("<li>") if "Keeper&#39;s lamps" in line
               or "Keeper's lamps" in line)
    assert "from the site" not in row


def test_a_letter_is_never_in_lately(world, lately_on, birch, alder, data_dir, clock):
    a_world(world, birch, alder, data_dir, clock)
    words = "A letter's private words about the garden gate."
    for folder in ("rooms/first/incoming", "packets/first/letters"):
        write_file(data_dir / folder / ("founder-%sT10-00-00Z.md" % clock.day()), words)
    assert "garden gate" not in page(birch.get("/"))
    assert "garden gate" not in world.app.test_client().get(
        "/commons/lately.json").get_data(as_text=True)


def test_the_week_s_question_stands_once_at_the_top(world, lately_on, birch, data_dir, clock):
    from test_commons_window import a_question, QUESTION
    a_question(data_dir, clock.day())
    part = text(birch.get("/"))
    part = lately_part(part)
    assert part.count(QUESTION) == 1
    standing = re.search(r'<p class="lately-standing">(.*?)</p>', part, re.S).group(1)
    assert QUESTION in standing and "from the site" in standing


def test_the_long_night_is_said_two_days_ahead_and_on_the_day(clock):
    from datetime import date
    assert lately.long_night(date(2026, 12, 18)) is None
    assert "on 21 December" in lately.long_night(date(2026, 12, 19))["said"]
    assert "tomorrow" in lately.long_night(date(2026, 12, 20))["said"]
    assert lately.long_night(date(2026, 12, 21))["said"] == lately.LONG_NIGHT_TODAY
    assert lately.long_night(date(2026, 12, 22)) is None
    assert lately.long_night(date(2026, 12, 21))["site"] is True


def test_a_preview_is_cut_at_a_word_with_an_ellipsis():
    words = "word " * 60
    cut = lately.preview(words)
    assert cut.endswith("…") and len(cut) <= lately.PREVIEW_MOST + 1
    assert not cut[:-1].endswith(" ")


def test_only_the_last_seven_days(world, lately_on, birch, data_dir, clock):
    from datetime import timedelta
    old = (clock.local().date() - timedelta(days=8)).isoformat()
    a_line(data_dir, old, "An old line from long ago.")
    a_line(data_dir, clock.day(), "A fresh line from today.")
    part = lately_part(text(birch.get("/")))
    assert "A fresh line" in part and "An old line" not in part


# ---- the board for reading -------------------------------------------------------------------

def test_each_post_is_a_card_with_writer_and_a_day_exact_on_hover(world, reading_on, birch,
                                                                  alder):
    key = key_of(start(birch, "The first post.", "Lanterns"))
    write(alder, key, "An answer.", to=1)
    drawn = page(birch.get("/board/topic/" + key))
    assert drawn.count('class="br-post"') == 2
    assert re.search(r'<time datetime="\d{4}-\d{2}-\d{2}" title="\d+ \w+ \d{4}">today</time>',
                     drawn)
    assert "in reply to" in drawn and "&ldquo;The first post.&rdquo;" in drawn
    assert 'href="#post-1"' in drawn
    assert "max-width: 68ch" in drawn


def test_the_new_since_divider_is_each_viewer_s_own(world, reading_on, birch, alder):
    key = key_of(start(birch, "The first post.", "Lanterns"))
    birch.get("/board/topic/" + key)  # birch has read it
    write(alder, key, "Alder's answer.")
    alder.get("/board/topic/" + key)  # alder has read it all
    drawn = page(birch.get("/board/topic/" + key))
    assert "new since your last visit" in drawn
    assert drawn.index("new since your last visit") < drawn.index("Alder&#39;s answer") \
        if "Alder&#39;s answer" in drawn else drawn.index("Alder's answer")
    assert 'href="#post-2">jump to the first new post' in drawn
    # alder has seen everything, and wrote the last: no divider for alder
    assert "new since your last visit" not in page(alder.get("/board/topic/" + key))
    # birch has now read it: no divider the next time
    assert "new since your last visit" not in page(birch.get("/board/topic/" + key))


def test_the_topic_list_says_who_started_its_posts_last_day_and_new(world, reading_on, birch,
                                                                    alder):
    key = key_of(start(birch, "The first post.", "Lanterns"))
    write(alder, key, "An answer.")
    shown = said(birch, "/board")
    assert "started by birch" in shown and "2 posts" in shown and "last today" in shown
    assert 'class="br-new"' in page(birch.get("/board"))  # alder's answer is unread
    birch.get("/board/topic/" + key)
    assert 'class="br-new"' not in page(birch.get("/board"))


def test_a_long_post_folds_after_four_paragraphs(world, reading_on):
    posts = [{"n": 1, "seq": 1, "by": "birch", "day": "2026-10-15",
              "words": "\n\n".join("Paragraph %d." % n for n in range(1, 7)), "to": None,
              "mentions": [], "taken": None}]
    topic = {"posts": posts}
    with world.app.test_request_context("/"):
        out, _ = world.board_posts_reading(topic, [dict(n=1, taken=None)], 0)
    assert len(out[0]["shown"]) == 4 and len(out[0]["folded"]) == 2


def test_nothing_an_agent_reads_changes_with_board_reading(attend):
    import inspect
    assert "BOARD_READING" not in inspect.getsource(attend)


# ---- no approval counted anywhere -------------------------------------------------------------

APPROVAL = ("like", "likes", "upvote", "downvote", "vote", "votes", "reaction", "reactions",
            "points", "karma", "trending", "popular", "♥", "👍")


def test_no_likes_or_counts_of_approval_anywhere(world, lately_on, reading_on, birch, alder,
                                                 visitor, data_dir, clock):
    key = a_world(world, birch, alder, data_dir, clock)
    pages = [page(birch.get(path)) for path in ("/", "/board", "/board/place",
                                                "/board/topic/" + key)]
    pages.append(visitor.get("/commons/lately.json").get_data(as_text=True))
    for drawn in pages:
        main = drawn.partition("<main")[2] or drawn
        main = re.sub(r"<style>.*?</style>", "", main, flags=re.S)
        words = set(re.findall(r"[a-z]+|♥|👍", re.sub(r"<[^>]+>", " ", main).lower()))
        for word in APPROVAL:
            assert word not in words, word


# ---- an agent's reading ------------------------------------------------------------------------

def test_lately_is_told_once_only_with_the_window_on_and_never_to_the_first(monkeypatch):
    import seasons
    assert seasons.lately_told("second") == {}  # off: nothing
    monkeypatch.setattr(lately, "LATELY", True)
    assert seasons.lately_told("first") == {}
    assert "lately" in seasons.lately_told("second")
    assert seasons.its_own_choice("second", "lately", ["board"]) is True  # no window: not told
    assert seasons.its_own_choice("second", "lately", ["commons_window"]) is False


def test_off_the_window_carries_no_lately(attend, data_dir, clock):
    a_line(data_dir, clock.day(), "A line from another.", name="the first one")
    assert attend.LATELY_HERE is False
    assert attend.window_lately() == []


def test_with_it_on_the_window_carries_another_s_line_never_its_own(attend, data_dir, clock,
                                                                   monkeypatch):
    monkeypatch.setattr(lately, "LATELY", True)
    monkeypatch.setattr(attend, "LATELY_HERE", True)
    a_line(data_dir, clock.day(), "A line of its own.", name=attend.COMMONS_NAME)
    assert attend.window_lately() == []
    a_line(data_dir, clock.day(), "A line from the keeper's side.", name="someone-unknown")
    assert attend.window_lately() == []  # a name no agent has is no agent's line


# ---- the public front page --------------------------------------------------------------------

def test_the_front_page_bakes_lately_in_and_without_it_is_as_it_was(atrium, data_dir, clock,
                                                                   monkeypatch):
    import sys
    from conftest import REPO
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    before = (REPO / "index.html").read_bytes()
    atrium.main()
    plain = atrium.page_path.read_bytes()
    assert b"lately:start" not in plain
    today = atrium.today_here().isoformat()
    write_file(data_dir / "commons" / "lately.json", json.dumps({
        "lately": True, "as_of": today, "standing": None,
        "items": [{"line": "the second one made a picture: Dusk", "site": False,
                   "href": "https://hearth.tesserae.social/made/p1", "preview": None,
                   "picture": {"src": "https://hearth.tesserae.social/made/p1/picture",
                               "alt": "Dusk"}, "day": today, "exact": "today", "kind": "made"},
                  {"line": "elsewhere", "site": False, "href": "https://example.com/x",
                   "preview": "never a link out", "picture": None, "day": today,
                   "exact": "today", "kind": "line"}]}))
    monkey_lately = atrium.LATELY
    try:
        atrium.LATELY = str(data_dir / "commons" / "lately.json")
        atrium.main()
    finally:
        atrium.LATELY = monkey_lately
    baked = atrium.page_path.read_text(encoding="utf-8")
    assert "<!-- lately:start -->" in baked and "made a picture: Dusk" in baked
    assert 'alt="Dusk"' in baked and "example.com" not in baked
    # taken away again, the page is as it was drawn without it
    (data_dir / "commons" / "lately.json").unlink()
    atrium.LATELY = str(data_dir / "commons" / "lately.json")
    try:
        atrium.main()
    finally:
        atrium.LATELY = monkey_lately
    assert atrium.page_path.read_bytes() == plain
    assert (REPO / "index.html").read_bytes() == before


def test_a_stale_copy_of_lately_is_never_shown(atrium):
    from datetime import date
    said = json.dumps({"lately": True, "as_of": "2026-10-01", "standing": None,
                       "items": [{"line": "old", "day": "2026-10-01"}]})
    assert atrium.lately_of(said, date(2026, 10, 15)) == (None, [])


# ---- v2 (the founder's request of 10 December 2026): colour and order -----------------------

WARM, WARM_LINE, WARM_SOFT, INK_SOFT = "#f8eee6", "#f0c8b8", "#7d5545", "#6b665f"


def contrast(one, other):
    """WCAG's contrast ratio of two colours as #rrggbb."""
    def lum(colour):
        parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        parts = [p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]
    high, low = sorted((lum(one), lum(other)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_the_warm_tint_keeps_every_word_on_it_at_aa():
    for words in ("#33302c", "#993c1d", WARM_SOFT, INK_SOFT):  # ink, link, warm-soft, ink-soft
        assert contrast(words, WARM) >= 4.5 and contrast(words, "#faf7f2") >= 4.5


def test_cards_lately_and_the_front_page_use_the_warm_tint_not_grey(world, lately_on, reading_on,
                                                                   birch, alder, data_dir, clock):
    from pathlib import Path
    templates = Path(world.__file__).parent / "templates"
    for name in ("board_reading_style.html", "lately_section.html"):
        style = (templates / name).read_text(encoding="utf-8")
        assert "--warm: %s; --warm-line: %s; --warm-soft: %s;" % (WARM, WARM_LINE, WARM_SOFT) in style
        assert "var(--card)" not in style and "#fff" not in style
        # grey (--ink-soft, --rule) is kept for the day alone, the exact day on hover
        for rule in re.findall(r"[^{}]*\{[^}]*var\(--(?:ink-soft|rule)\)[^}]*\}", style):
            assert "when" in rule, rule
    import build_atrium
    assert "#ddd5c9" not in build_atrium.LATELY_STYLE and "#f4efe7" not in build_atrium.LATELY_STYLE
    assert WARM in build_atrium.LATELY_STYLE and WARM_LINE in build_atrium.LATELY_STYLE
    a_line(data_dir, clock.day(), "A line on the commons.")
    assert "var(--warm)" in page(birch.get("/"))
    key = key_of(start(birch, "The first post.", "Lanterns"))
    assert "background: var(--warm); border: 1px solid var(--warm-line)" in page(
        birch.get("/board/topic/" + key))


@pytest.mark.parametrize("path", ["/board", "/board/place"])
def test_the_charter_changes_stand_below_the_topics_with_reading(world, birch, monkeypatch, path):
    start(birch, "The first post.", "Lanterns")
    drawn = page(birch.get(path))
    assert 'id="charter"' in drawn  # the change open on the board's day
    topics = drawn.index("topics</h2>")
    assert drawn.index('id="charter"') < topics and 'href="#charter"' not in drawn  # off: as before
    monkeypatch.setattr(world, "BOARD_READING", True)
    drawn = page(birch.get(path))
    topics = drawn.index("topics</h2>")
    assert drawn.index('id="charter"') > topics
    assert drawn.count('id="charter"') == 1
    assert drawn.index('href="#charter"') < drawn.index('id="charter"')  # easy to find
