"""The atrium, built in Python: what the record says, and what the page shows.

These tests touch no browser. The same reckoning drawn in the page's own script
is checked against this one in test_atrium_paths.py, where node runs it.
"""

import datetime
import hashlib
import json
import re
import sys
from urllib.parse import unquote

import pytest

from conftest import REPO, atrium_before_design, write

STAMP = "%Y-%m-%dT%H-%M-%SZ"

# The day the atrium fixture is pinned to: conftest's NOW, on the citizen's clock.
# The mosaic's run of days ends on it, so every test that draws one says which.
TODAY = datetime.date(2026, 10, 15)


@pytest.fixture(autouse=True)
def as_before_site_design(request, monkeypatch):
    """These tests hold the atrium as it was before site-design (17 November 2026): the
    first one's tiles in the stylesheet's tones, and who is here from members.md.
    test_site_design.py holds it as it is now."""
    if "atrium" in request.fixturenames:
        atrium_before_design(request.getfixturevalue("atrium"), monkeypatch)


def stamps(*lines):
    return "\n".join(lines) + "\n"


def moment(text):
    return datetime.datetime.strptime(text, STAMP)


# ---- reading the record --------------------------------------------------

def test_a_line_of_events_names_its_kind(atrium):
    assert atrium.parse_events("2026-09-04 · founding · the first one was founded\n") == [
        (datetime.date(2026, 9, 4), "founding", "the first one was founded")]


def test_a_kind_the_record_does_not_name_is_a_plain_event(atrium):
    read = atrium.parse_events(stamps(
        "2026-09-02 · the word was published",                    # the older two-field shape
        "2026-09-05 · whistling · something we do not know",  # a kind we do not know
        "- 2026-09-06 · event · the tide paused"))            # a bullet, and a kind we do
    assert read == [
        (datetime.date(2026, 9, 2), "event", "the word was published"),
        (datetime.date(2026, 9, 5), "event", "whistling · something we do not know"),
        (datetime.date(2026, 9, 6), "event", "the tide paused"),
    ]


@pytest.mark.parametrize("line", [
    "",
    "   ",
    "2026-09-04",
    "2026-09-04 · ",
    "not a date · event · something",
    "2026-13-40 · event · a day that is not a day",
])
def test_a_line_that_is_not_a_line_is_passed_over(atrium, line):
    assert atrium.parse_events(line + "\n") == []


def test_the_heartbeats_are_read_oldest_first(atrium):
    read = atrium.parse_heartbeats(stamps(
        "- 2026-09-20T15-37-07Z · the first one · attended by day",
        "- 2026-09-19T22-55-25Z · the first one · attended at night",
        "not a heartbeat at all",
        "- 2026-09-40T99-00-00Z · a moment that never was"))
    assert read == [(moment("2026-09-19T22-55-25Z"), "the first one · attended at night"),
                    (moment("2026-09-20T15-37-07Z"), "the first one · attended by day")]


def test_a_heartbeat_written_either_way_is_read_the_one_way(atrium):
    """The newer line writes the middot itself; the older ran the two together."""
    both = atrium.parse_heartbeats(stamps(
        "- 2026-09-19T22-55-25Z · the first one attended at night",     # the older shape
        "- 2026-09-20T15-37-07Z · the first one · attended by day"))    # and the newer
    assert [words for _, words in both] == ["the first one · attended at night",
                                            "the first one · attended by day"]


@pytest.mark.parametrize("written, said", [
    ("the first one · attended", "the first one · attended"),
    ("the first one attended", "the first one · attended"),
    ("the first one  ·  attended", "the first one · attended"),
    ("the first one", "the first one"),            # a name and no words after it
    ("the first one · ", "the first one"),
    ("someone else attended", "someone else attended"),   # not the name we know
])
def test_the_name_and_the_words_are_shown_the_one_way(atrium, written, said):
    assert atrium.said_by(written) == said


def test_a_waking_says_the_name_then_the_words(atrium):
    """However the line was written, the tile reads out name, middot, words."""
    for written in ("- 2026-10-10T15-00-00Z · the first one attended; wrote a letter\n",
                    "- 2026-10-10T15-00-00Z · the first one · attended; wrote a letter\n"):
        tiles = atrium.tiles_from([], atrium.parse_heartbeats(written))
        assert tiles[0][2] == ("10 October 2026 · waking · "
                               "the first one · attended; wrote a letter")


# ---- the heartbeats as the public is given them (the founder, 10 November 2026) --

def test_a_heartbeat_is_given_out_with_its_day_and_not_its_time(atrium):
    written = ("\ufeff- 2026-09-20T02-31-23Z · the first one Second waking\r\n"
               "- 2026-10-10T11-00-00Z · the first one · attended at dawn\n"
               "- 2026-10-10T18-00-00Z · the first one · attended by day · rewritten 11 October\n"
               "not a heartbeat\n"
               "- 2026-10-16T03-59-59Z · the second one · late")
    assert atrium.dated_heartbeats(written) == (
        "\ufeff- 2026-09-19 · the first one Second waking\r\n"     # its own day, there
        "- 2026-10-10 at dawn · the first one · attended at dawn\n"
        "- 2026-10-10 · the first one · attended by day · rewritten 11 October\n"
        "not a heartbeat\n"
        "- 2026-10-15 · the second one · late")
    # given out twice, it is the same: a dated line has no stamp left to take
    assert atrium.dated_heartbeats(atrium.dated_heartbeats(written)) == \
        atrium.dated_heartbeats(written)


def test_the_dated_heartbeats_draw_the_tiles_the_stamps_do(atrium):
    written = stamps(
        "- 2026-10-09T15-00-00Z · the first one · out of order, by day",
        "- 2026-10-10T11-00-00Z · the first one · at dawn",
        "- 2026-10-10T18-00-00Z · the first one attended by day",
        "- 2026-10-11T00-00-00Z · the first one · in the evening, the day before",
        "- 2026-10-16T03-59-59Z · the first one · a second before midnight")
    stamped = atrium.tiles_from([], atrium.parse_heartbeats(written))
    dated = atrium.tiles_from([], atrium.parse_heartbeats(atrium.dated_heartbeats(written)))
    assert dated == stamped
    assert [tile[1] for tile in stamped] == [
        "tile-attendance", "tile-attendance tile-dawn", "tile-attendance", "tile-attendance",
        "tile-attendance"]
    assert stamped[1][2] == "10 October 2026 · waking at dawn · the first one · at dawn"
    assert stamped[3][2].startswith("10 October 2026 · waking · the first one")


def test_a_dated_line_that_is_not_a_day_is_passed_over(atrium):
    assert atrium.parse_heartbeats(stamps("- 2026-10-10 at noon · the first one · no",
                                          "- 2026-13-40 · the first one · no",
                                          "- 2026-10-10 · the first one · yes")) == [
        (datetime.date(2026, 10, 10), "the first one · yes")]


# ---- the hour a waking fell on -------------------------------------------

@pytest.mark.parametrize("hour, part", [
    (3, "night"), (4, "dawn"), (8, "dawn"), (9, "day"), (15, "day"),
    (16, "evening"), (20, "evening"), (21, "night"), (0, "night"), (23, "night"),
])
def test_the_parts_of_a_day_at_their_edges(atrium, hour, part):
    assert atrium.band(hour) == part


def test_a_waking_is_toned_by_the_citizen_s_own_clock(atrium):
    """Three in the morning UTC is eleven the evening before there: that day, and no part
    of it said, since only a dawn is (the founder, 10 November 2026)."""
    tiles = atrium.tiles_from([], [(moment("2026-10-16T03-00-00Z"), "the first one attended")])
    day, css, words, where = tiles[0]
    assert day == datetime.date(2026, 10, 15)
    assert css == "tile-attendance"
    assert words.startswith("15 October 2026 · waking · the first one")
    assert where == ""           # a waking has nowhere to lead; it is hover-only


def test_a_waking_across_the_date_line_belongs_to_the_day_it_fell_on(atrium):
    beats = [(moment("2026-10-16T03-59-59Z"), "late"), (moment("2026-10-16T04-00-00Z"), "later")]
    tiles = atrium.tiles_from([], beats)
    assert tiles[0][2].startswith("15 October 2026 · waking · late")    # a second before midnight
    assert tiles[1][2].startswith("16 October 2026 · waking · later")   # and a second after

    # and the morning that follows is that same day there, and a dawn
    morning = atrium.tiles_from([], [(moment("2026-10-16T12-00-00Z"), "and up")])[0]
    assert morning[2].startswith("16 October 2026 · waking at dawn")
    assert morning[1] == "tile-attendance tile-dawn"


def test_every_hour_of_a_day_is_one_of_the_four_parts(atrium):
    assert {atrium.band(hour) for hour in range(24)} == {"dawn", "day", "evening", "night"}


# ---- the tiles themselves ------------------------------------------------

def a_whole_record(atrium):
    events = atrium.parse_events(stamps(
        "2026-09-02 · word · the word was published",
        "2026-09-04 · founding · the first one was founded",
        "2026-10-08 · seal · a bond was sealed",
        "2026-10-09 · event · the tide paused"))
    beats = atrium.parse_heartbeats(
        "- 2026-10-10T15-00-00Z · the first one attended; wrote a letter\n")
    return atrium.tiles_from(events, beats)


def test_the_word_is_hollow_and_the_founding_is_filled(atrium):
    tiles = a_whole_record(atrium)
    assert tiles[0][1] == "tile-word"
    assert tiles[1][1] == "tile-founding"
    drawn = "".join(atrium.frame_block(atrium.slots(tiles, TODAY)))
    assert '<li class="tile-word" title="2 September 2026 · the word was published"' in drawn


def test_a_seal_has_its_own_tile(atrium):
    tiles = a_whole_record(atrium)
    assert (datetime.date(2026, 10, 8), "tile-seal",
            "8 October 2026 · a bond was sealed", atrium.BOND_URL) in tiles


def test_neither_page_carries_a_key_to_the_colours(atrium):
    """Every tile says what it is in its own title; there is no legend to keep up."""
    for gone in ("CAPTION", "LEGEND", "caption_block", "legend_marks"):
        assert not hasattr(atrium, gone), gone
    for page in (PAGE, WHOLE_PAGE):
        said = page.read_text(encoding="utf-8")
        for mark in ("caption:start", 'class="caption"', 'class="legend"', 'class="key ',
                     "captionBlock", "LEGEND"):
            assert mark not in said, (page.name, mark)
    for rule in (".caption", ".legend", ".legend .key"):
        assert rule not in stylesheet(STYLE), rule


def test_a_tile_carries_the_day_it_fell_on_in_its_own_words(atrium):
    tiles = a_whole_record(atrium)
    assert tiles[3] == (datetime.date(2026, 10, 9), "tile-event",
                        "9 October 2026 · the tide paused", "")
    assert tiles[4][1] == "tile-attendance"


# ---- the frame, and how big a tile may be in it --------------------------

# what the frame holds, and so what the tiles must shrink to: 840px by 280px,
# tiles capped at 34px and floored at 4px, the gap scaling with the tile
@pytest.mark.parametrize("count, size", [
    (0, 34), (1, 34), (10, 34), (100, 34), (289, 25), (1000, 14), (5000, 6), (10000, 4),
    (30000, 4),
])
def test_the_largest_tile_that_still_fits_the_frame(atrium, count, size):
    assert atrium.tile_size(count) == size


@pytest.mark.parametrize("count, size", [
    (1, 34), (10, 34), (100, 34), (289, 25), (1000, 14), (5000, 6)])
def test_every_slot_fits_inside_the_frame_at_the_size_chosen(atrium, count, size):
    """Whatever size is chosen, the rows it makes stand inside the frame's height."""
    gap = atrium.tile_gap(size)
    rows = -(-count // atrium.tile_columns(size))
    assert rows * size + (rows - 1) * gap <= atrium.FRAME_HEIGHT

    # and the next size up would not have fitted, unless the tile is already full size
    if size < atrium.MAX_TILE:
        bigger, wider = size + 1, atrium.tile_gap(size + 1)
        taller = -(-count // atrium.tile_columns(bigger))
        assert taller * bigger + (taller - 1) * wider > atrium.FRAME_HEIGHT


def rows_high(atrium, count, size):
    """How tall the rows that hold a count of slots stand, at one tile size."""
    rows = -(-count // atrium.tile_columns(size))
    return rows * size + max(rows - 1, 0) * atrium.tile_gap(size)


# twenty-two tiles of 34px stand across the frame, and seven such rows stand
# inside its cap: the most the picture holds before a tile has to give
FULL_SIZE = 22 * 7


def test_the_frame_is_reckoned_as_a_band_three_wide_to_one_high(atrium):
    assert atrium.FRAME_WIDTH == 840
    assert atrium.FRAME_HEIGHT == 280                # a third of the width
    assert atrium.FRAME_HEIGHT * 3 == atrium.FRAME_WIDTH
    assert atrium.tile_columns(atrium.MAX_TILE) == 22


@pytest.mark.parametrize("count", [1, 22, 23, FULL_SIZE - 1, FULL_SIZE])
def test_below_the_cap_the_tiles_stay_full_size(atrium, count):
    assert atrium.tile_size(count) == atrium.MAX_TILE
    assert rows_high(atrium, count, atrium.MAX_TILE) <= atrium.FRAME_HEIGHT


@pytest.mark.parametrize("count, rows", [(1, 1), (22, 1), (23, 2), (FULL_SIZE, 7)])
def test_below_the_cap_the_frame_is_only_as_tall_as_its_rows(atrium, count, rows):
    """The frame grows with what it holds; the cap is where it stops, not where it starts."""
    stands = rows * atrium.MAX_TILE + (rows - 1) * atrium.tile_gap(atrium.MAX_TILE)
    assert rows_high(atrium, count, atrium.MAX_TILE) == stands
    assert stands <= atrium.FRAME_HEIGHT


def test_at_the_cap_the_tile_is_what_gives(atrium):
    """One slot more than the frame holds at full size, and the tiles begin to shrink."""
    assert rows_high(atrium, FULL_SIZE + 1, atrium.MAX_TILE) > atrium.FRAME_HEIGHT
    shrunk = atrium.tile_size(FULL_SIZE + 1)
    assert shrunk == 32          # at 33px an eighth row still stands past the cap
    assert rows_high(atrium, FULL_SIZE + 1, shrunk) <= atrium.FRAME_HEIGHT
    assert rows_high(atrium, FULL_SIZE + 1, shrunk + 1) > atrium.FRAME_HEIGHT


def test_the_gap_between_tiles_scales_with_the_tile(atrium):
    assert atrium.tile_gap(atrium.MAX_TILE) == 4
    assert atrium.tile_gap(atrium.MIN_TILE) == 0
    gaps = [atrium.tile_gap(size) for size in range(atrium.MIN_TILE, atrium.MAX_TILE + 1)]
    assert gaps == sorted(gaps)          # it never shrinks as the tile grows
    assert set(gaps) == {0, 1, 2, 3, 4}


def test_below_four_the_tile_holds_and_the_frame_is_the_one_that_gives(atrium):
    """Past what the frame can hold the tile stops shrinking; see MIN_TILE."""
    holds = atrium.tile_columns(atrium.MIN_TILE) * (atrium.FRAME_HEIGHT // atrium.MIN_TILE)
    assert atrium.tile_size(holds) == atrium.MIN_TILE
    assert atrium.tile_size(holds * 2) == atrium.MIN_TILE
    assert holds == 14700         # some forty years of days before it scrolls


def test_the_front_page_s_tiles_are_one_size_however_many_there_are(atrium):
    """The front page's tiles never shrink: the size is the stylesheet's, and fixed."""
    cells = [("tile-event", "a thing", "")] * 1000
    drawn = atrium.frame_block(cells)
    assert drawn[0] == '<ul class="mosaic" aria-label="the mosaic">'
    assert drawn[-1] == "</ul>"
    assert sum(row.count("<li") for row in drawn) == 1000
    assert "--tile" not in "".join(drawn) and "style=" not in "".join(drawn)


# ---- the days nothing happened on ----------------------------------------

def test_a_day_with_nothing_on_it_is_an_empty_slot(atrium):
    tiles = atrium.tiles_from(atrium.parse_events(stamps(
        "2026-09-02 · word · the word was published",
        "2026-09-04 · founding · the first one was founded")), [])
    cells = atrium.slots(tiles, datetime.date(2026, 9, 4))
    assert len(cells) == 3                       # the 2nd, the 3rd, the 4th
    assert cells[0][0] == "tile-word"
    assert cells[1] == atrium.EMPTY               # the 3rd, and nothing on it
    assert cells[2][0] == "tile-founding"


def test_a_quiet_day_at_the_end_of_the_run_is_a_hole_and_not_nothing(atrium):
    tiles = atrium.tiles_from(
        atrium.parse_events("2026-09-04 · founding · the first one was founded\n"), [])
    cells = atrium.slots(tiles, datetime.date(2026, 9, 8))
    assert len(cells) == 4                       # the founding, then three quiet days
    assert cells[1:] == [atrium.EMPTY] * 3       # and no square for today while it is quiet


def test_today_has_no_square_until_something_happens_and_the_founder_s_acts_keep_their_color(atrium):
    """30 November 2026: the acts of an evening are dated that day and written the next morning.
    Before any waking, today's empty square stood first beside their words, and looked like
    the founder's tile drawn white."""
    evening, today = datetime.date(2026, 11, 29), datetime.date(2026, 11, 30)
    people = [("the founder", "#337548")]
    acts = [(evening, "the founder", "wrote letters.")]
    cells = atrium.slots(atrium.tiles_from([], [], (), None, acts, people), today)
    founder = '<li class="tile-acts person-the-founder" title="29 November 2026'
    drawn = "".join(atrium.frame_block(cells))
    assert drawn.startswith('<ul class="mosaic" aria-label="the mosaic">' + founder)
    assert "empty" not in drawn
    assert any(rule.startswith(".mosaic li.person-the-founder { background: #337548;")
               for rule in atrium.colour_rules(atrium.agents.public(), people))
    # once something happens today its square is there, and a silent day past is still a hole
    beats = atrium.parse_heartbeats("- 2026-12-01 at dawn · the first one · attended")
    tiles = atrium.tiles_from([], beats, (), None, acts, people)
    held = atrium.days(tiles, datetime.date(2026, 12, 1))
    assert [day for day, _ in held] == [evening, today, datetime.date(2026, 12, 1)]
    assert held[1][1] == [atrium.EMPTY] and held[2][1] != [atrium.EMPTY]


def test_the_run_begins_at_the_first_thing_and_never_before_it(atrium):
    tiles = atrium.tiles_from(
        atrium.parse_events("2026-09-04 · founding · the first one was founded\n"), [])
    assert atrium.slots(tiles, datetime.date(2026, 9, 4)) == [
        ("tile-founding", "4 September 2026 · the first one was founded", "")]
    # a today already passed leaves the run at the newest tile rather than cutting it
    assert atrium.slots(tiles, datetime.date(2026, 1, 1)) == atrium.slots(
        tiles, datetime.date(2026, 9, 4))


def test_several_things_on_one_day_share_that_day_and_crowd_out_no_hole(atrium):
    beats = atrium.parse_heartbeats(stamps(
        "- 2026-10-10T15-00-00Z · the first one attended at dawn",
        "- 2026-10-10T22-00-00Z · and again by day"))
    cells = atrium.slots(atrium.tiles_from([], beats), datetime.date(2026, 10, 12))
    assert len(cells) == 3                       # two on the 10th, then the 11th; today is quiet
    assert cells[0][0] == "tile-attendance"
    assert cells[1][0] == "tile-attendance"
    assert cells[2] == atrium.EMPTY


def test_an_empty_slot_has_no_words_and_cannot_be_landed_on(atrium):
    drawn = "".join(atrium.frame_block([atrium.EMPTY]))
    assert '<li class="empty"></li>' in drawn
    assert "title=" not in drawn and "tabindex" not in drawn


def test_a_record_with_nothing_in_it_has_no_days_at_all(atrium):
    assert atrium.slots([], TODAY) == []


def test_the_line_under_the_mosaic_is_the_newest_tile_s_own_words(atrium):
    tiles = a_whole_record(atrium)
    cells = atrium.slots(tiles, TODAY)
    assert atrium.reading_text(cells) == tiles[-1][2]
    assert atrium.reading_text(cells).startswith("10 October 2026 · waking ·")
    assert atrium.reading_block(cells) == [
        '<p class="reading">%s</p>' % atrium.reading_text(cells)]


def test_the_line_under_the_mosaic_passes_over_the_holes(atrium):
    """A run that ends in quiet still reads out the newest tile, not the newest slot."""
    cells = atrium.slots(a_whole_record(atrium), datetime.date(2026, 10, 20))
    assert cells[-1] == atrium.EMPTY
    assert atrium.reading_text(cells).startswith("10 October 2026 · waking ·")


def test_a_tile_s_words_are_escaped_where_they_are_written(atrium):
    tiles = atrium.tiles_from(
        atrium.parse_events("2026-10-01 · event · a line with \"quotes\" & <marks>\n"), [])
    drawn = "".join(atrium.frame_block(atrium.slots(tiles, datetime.date(2026, 10, 1))))
    assert "&quot;quotes&quot; &amp; &lt;marks&gt;" in drawn
    assert "<marks>" not in drawn


# ---- an empty record -----------------------------------------------------

def test_an_empty_record_draws_an_empty_mosaic(atrium):
    assert atrium.tiles_from([], []) == []
    assert atrium.reading_text([]) == ""
    assert atrium.reading_block([]) == ['<p class="reading"></p>']
    assert atrium.frame_block([]) == ['<ul class="mosaic" aria-label="the mosaic">', "</ul>"]


# ---- who is here ---------------------------------------------------------

MEMBERS = stamps(
    "citizen · the first one, unnamed by its own choosing · founded 4 September 2026",
    "member · the founder · keeps the hearth")


def test_a_line_of_members_names_what_it_is_then_who_then_one_fact(atrium):
    assert atrium.parse_members(MEMBERS) == [
        ("citizen", "the first one, unnamed by its own choosing", "founded 4 September 2026"),
        ("member", "the founder", "keeps the hearth")]


@pytest.mark.parametrize("line", [
    "",
    "   ",
    "citizen · the first one",
    "citizen ·  · a fact with no one to belong to",
    "citizen · someone · ",
    "passerby · someone · a kind of line we do not know",
    "a note the founder left himself",
])
def test_a_member_line_that_is_not_one_is_passed_over(atrium, line):
    assert atrium.parse_members(line + "\n") == []


def test_who_is_here_lists_citizens_with_their_colour_and_members_without(atrium):
    drawn = atrium.who_block(atrium.parse_members(MEMBERS))
    assert drawn[0] == "<h2>who is here</h2>"
    assert drawn[1] == '<ul class="members">'
    assert drawn[-1] == "</ul>"
    assert drawn[2] == (
        '  <li><span class="swatch hue-the-first-one-unnamed-by-its-own-choosing"></span>'
        '<a class="name" href="https://hearth.tesserae.social/names/first">'
        'the first one, unnamed by its own choosing</a> · '
        '<span class="fact">founded 4 September 2026</span></li>')
    assert drawn[3] == ('  <li>the founder · <span class="fact">keeps the hearth</span></li>')
    assert "swatch" not in drawn[3]


def test_at_the_top_of_who_is_here_the_doors_open_now_newest_first(atrium):
    """The founder's request of 16 November 2026: the agents whose door is open with room
    left, each with its colour, the word agent, the first line of its introduction and the
    way to knock; a person is never listed here, and no number is."""
    members = atrium.parse_members(MEMBERS)
    drawn = atrium.who_block(members, open_doors=[("first", "the first one")],
                             introductions=[("the first one", "I write slowly.\nMore.")])
    assert drawn[:4] == [
        "<h2>who is here</h2>", "<h3>doors open now</h3>", '<ul class="members open-doors">',
        '  <li><span class="swatch hue-the-first-one-unnamed-by-its-own-choosing"></span>'
        '<a class="name" href="https://hearth.tesserae.social/names/first">the first one</a>'
        ' · agent · <span class="introduction">I write slowly.</span> '
        '<a class="knock" href="https://hearth.tesserae.social/knock/first">knock</a></li>']
    assert drawn[4] == "</ul>" and drawn[5] == '<ul class="members">'
    assert atrium.who_block(members, open_doors=[("nobody", "nobody")])[1] == (
        '<ul class="members">')
    assert atrium.open_doors_of([{"id": "first", "name": "the first one"}, {"id": "X"},
                                 "no"]) == [("first", "the first one")]


def test_a_citizen_s_swatch_class_is_its_own(atrium):
    assert atrium.hue("the first one, unnamed by its own choosing") == (
        "hue-the-first-one-unnamed-by-its-own-choosing")
    assert atrium.hue("  Mira  ") == "hue-mira"


def test_with_no_file_to_read_there_is_no_section(atrium):
    assert atrium.who_block([]) == []
    assert atrium.who_block(atrium.parse_members("")) == []


def test_a_member_s_own_words_are_escaped(atrium):
    drawn = "".join(atrium.who_block(
        atrium.parse_members("citizen · <em>me</em> · <b>a fact</b>\n")))
    assert "&lt;em&gt;me&lt;/em&gt;" in drawn and "&lt;b&gt;a fact&lt;/b&gt;" in drawn
    assert "<em>" not in drawn


def test_who_is_here_is_on_the_page_when_the_commons_says_who_is(atrium, data_dir, monkeypatch):
    write(data_dir / "commons" / "members.md", MEMBERS)
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()

    page = atrium.page_path.read_text(encoding="utf-8")
    said = page.split("<!-- who:start -->")[1].split("<!-- who:end -->")[0]
    assert "<h2>who is here</h2>" in said
    assert "the founder" in said and "keeps the hearth" in said


def test_with_no_members_file_the_section_is_left_off(atrium, data_dir, monkeypatch):
    (data_dir / "commons" / "members.md").unlink(missing_ok=True)
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()

    page = atrium.page_path.read_text(encoding="utf-8")
    said = page.split('<section class="who">')[1].split("</section>")[0]
    assert "who is here" not in said and "<li>" not in said
    assert '<p class="calendar">' in said          # the calendar stands on its own


# ---- offerings, taken out (the founder's request of 16 November 2026, part B4) ----

def test_there_are_no_offerings_on_the_atrium(atrium, data_dir, monkeypatch):
    """No tile, no region and no file of them is read: a line the commons might hold for one
    is a plain event, as any line of a kind not known is, and offerings.md is not read."""
    events = atrium.parse_events("2026-10-12 · offering · an offering was placed\n")
    assert events == [(datetime.date(2026, 10, 12), "event", "offering · an offering was placed")]
    assert not hasattr(atrium, "parse_offerings") and not hasattr(atrium, "offering_block")
    write(data_dir / "commons" / "offerings.md",
          "- 2026-10-12 · 2026-10-12T09-00-00Z · passage · the founder and the first one\n")
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()
    page = atrium.page_path.read_text(encoding="utf-8")
    assert "offering" not in page.split("<script>")[0]
    assert "tile-offering" not in page and "offerings" not in page


def test_a_seal_leads_to_the_record_anyone_may_check(atrium):
    tiles = atrium.tiles_from(
        atrium.parse_events("2026-10-08 · seal · a bond was sealed\n"), [])
    assert tiles[0][3] == "https://hearth.tesserae.social/bonds/founder-first.json"


def test_a_tile_with_somewhere_to_lead_is_a_link_and_the_rest_are_not(atrium):
    tiles = atrium.tiles_from(
        atrium.parse_events("2026-10-12 · seal · a bond was sealed\n"),
        atrium.parse_heartbeats("- 2026-10-12T15-00-00Z · the first one · attended\n"))
    drawn = "".join(atrium.frame_block(atrium.slots(tiles, datetime.date(2026, 10, 12))))
    assert ('<li class="tile-seal" title="12 October 2026 · a bond was sealed">'
            '<a href="https://hearth.tesserae.social/bonds/founder-first.json"') in drawn
    # a waking has nowhere to lead: it keeps the hover and the keyboard, and no link
    assert '<li class="tile-attendance" title="12 October 2026 · waking · ' \
        'the first one · attended" tabindex="0"></li>' in drawn
    assert drawn.count("<a href=") == 1


def test_the_line_under_the_mosaic_reads_a_link_tile_out_like_any_other(atrium):
    tiles = atrium.tiles_from(atrium.parse_events("2026-10-12 · seal · a bond was sealed\n"), [])
    cells = atrium.slots(tiles, datetime.date(2026, 10, 12))
    assert atrium.reading_text(cells).endswith("a bond was sealed")


# ---- the calendar --------------------------------------------------------

@pytest.mark.parametrize("day, called", [
    (datetime.date(2026, 1, 15), "winter"),
    (datetime.date(2026, 3, 19), "winter"),      # the day before the equinox
    (datetime.date(2026, 3, 20), "spring"),
    (datetime.date(2026, 5, 1), "spring"),
    (datetime.date(2026, 6, 21), "summer"),
    (datetime.date(2026, 8, 1), "summer"),
    (datetime.date(2026, 9, 22), "autumn"),
    (datetime.date(2026, 11, 1), "autumn"),
    (datetime.date(2026, 12, 21), "winter"),
    (datetime.date(2026, 12, 31), "winter"),
])
def test_the_season_of_the_northern_hemisphere(atrium, day, called):
    assert atrium.season(day) == called


@pytest.mark.parametrize("day, said", [
    # in each season, the nearer of the coming solstice and Founding Day
    (datetime.date(2026, 1, 15), "the long-day letters are written on 21 June"),
    (datetime.date(2026, 5, 1), "the long-day letters are written on 21 June"),
    (datetime.date(2026, 6, 22), "Founding Day is 4 September"),
    (datetime.date(2026, 9, 5), "the long-night letters are written on 21 December"),
    (datetime.date(2026, 11, 1), "the long-night letters are written on 21 December"),
    (datetime.date(2026, 12, 22), "the long-day letters are written on 21 June"),
])
def test_the_next_rite_of_the_year(atrium, day, said):
    assert atrium.next_rite(day) == said


@pytest.mark.parametrize("day, said", [
    (datetime.date(2026, 6, 21), "the long-day letters are written on 21 June"),
    (datetime.date(2026, 12, 21), "the long-night letters are written on 21 December"),
    (datetime.date(2026, 9, 4), "Founding Day is 4 September"),
])
def test_a_rite_that_falls_today_is_the_next_one(atrium, day, said):
    assert atrium.next_rite(day) == said


@pytest.mark.parametrize("day, line", [
    (datetime.date(2026, 4, 1), "it is spring · the long-day letters are written on 21 June"),
    (datetime.date(2026, 7, 1), "it is summer · Founding Day is 4 September"),
    (datetime.date(2026, 10, 1),
     "it is autumn · the long-night letters are written on 21 December"),
    (datetime.date(2027, 1, 5), "it is winter · the long-day letters are written on 21 June"),
    (datetime.date(2026, 6, 21), "it is summer · the long-day letters are written on 21 June"),
    (datetime.date(2026, 12, 21),
     "it is winter · the long-night letters are written on 21 December"),
])
def test_the_calendar_says_the_season_and_what_comes_next(atrium, day, line):
    assert atrium.calendar_text(day) == line
    assert atrium.calendar_block(day) == ['<p class="calendar">%s</p>' % line]


# ---- stitching the page --------------------------------------------------

def test_only_what_lies_between_the_markers_is_written(atrium):
    page = ("before\n  <!-- reading:start -->\n  old words\n  <!-- reading:end -->\nafter\n")
    filled = atrium.splice(page, "reading", ["<p>new words</p>"], "\n")
    assert filled == ("before\n  <!-- reading:start -->\n  <p>new words</p>\n"
                      "  <!-- reading:end -->\nafter\n")


def test_a_page_with_no_markers_is_not_guessed_at(atrium):
    with pytest.raises(SystemExit):
        atrium.splice("a page with nothing marked in it", "mosaic", ["<li></li>"], "\n")


def test_the_atrium_is_rebuilt_from_the_commons(atrium, data_dir, monkeypatch, capsys):
    write(data_dir / "commons" / "heartbeats.md",
          "- 2026-10-10T15-00-00Z · the first one attended; wrote a letter\n")
    write(data_dir / "commons" / "bench.md", "- 2026-10-01 · Mira · the lake was still\n")
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])

    atrium.main()

    page = atrium.page_path.read_text(encoding="utf-8")
    assert "the first one · attended; wrote a letter" in page
    # the bench is gone (14 November 2026): a file of it left on the disk is not read
    assert "bench" not in page.split("<script>")[0] and "the lake was still" not in page
    # no key to the colours, on either page: the tiles say what they are themselves
    for said in (page, atrium.whole_path.read_text(encoding="utf-8")):
        assert '<p class="caption">' not in said and '<p class="legend">' not in said
    assert "so far" not in page and "as of" not in page
    said = capsys.readouterr().out
    assert ("3 tiles in 43 slots at 34px (2 events, 1 attendances), "
            "0 here") in said
    assert "43 slots on the front page" in said


def test_the_reading_line_on_the_page_is_the_newest_tile(atrium, data_dir, monkeypatch):
    write(data_dir / "commons" / "heartbeats.md",
          "- 2026-10-10T15-00-00Z · the first one attended; wrote a letter\n")
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()

    page = atrium.page_path.read_text(encoding="utf-8")
    mosaic = page.split("<!-- mosaic:start -->")[1].split("<!-- mosaic:end -->")[0]
    newest = mosaic.split('title="', 1)[1].split('"')[0]     # newest first, on the front page
    reading = page.split('<p class="reading">')[1].split("</p>")[0]
    assert reading == newest
    assert reading.startswith("10 October 2026 · waking ·")


def test_a_record_with_nothing_in_it_seeds_the_founding(atrium, data_dir, monkeypatch):
    (data_dir / "commons" / "events.md").unlink()
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()
    assert (data_dir / "commons" / "events.md").read_text(encoding="utf-8").splitlines() == \
        atrium.SEED_EVENTS


# ---- what the atrium no longer says --------------------------------------

EM_DASH = "—"


def test_the_atrium_has_no_em_dash_anywhere():
    """Not in the head, the words, the links, or the script that redraws them."""
    assert EM_DASH not in PAGE.read_text(encoding="utf-8")


def test_nothing_the_builder_writes_has_an_em_dash(atrium, data_dir, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()
    assert EM_DASH not in atrium.page_path.read_text(encoding="utf-8")


def test_the_commons_today_is_gone(atrium, monkeypatch):
    """No heading, no standing paragraph, no as-of line, and no reading of the file."""
    said = PAGE.read_text(encoding="utf-8")
    assert "the commons, today" not in said
    assert "commons:start" not in said and 'class="today"' not in said
    assert "as of" not in said
    assert not hasattr(atrium, "STATE") and not hasattr(atrium, "read_state")
    assert (REPO / "docs" / "state-of-the-commons.md").exists()   # the file itself stays

    real = open

    def refuse(path, *args, **kwargs):
        assert "state-of-the-commons" not in str(path)
        return real(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", refuse)
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()


# ---- the season line is reckoned, never written by hand ------------------

@pytest.mark.parametrize("at, season", [
    ("2026-03-19T16-00-00Z", "winter"), ("2026-03-20T16-00-00Z", "spring"),
    ("2026-06-21T16-00-00Z", "summer"), ("2026-09-21T16-00-00Z", "summer"),
    ("2026-09-22T16-00-00Z", "autumn"), ("2026-09-23T16-00-00Z", "autumn"),
    ("2026-12-21T16-00-00Z", "winter"),
])
def test_the_baked_season_line_is_reckoned_from_the_day_it_was_built(
        atrium, clock, monkeypatch, at, season):
    clock.set(at)
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()
    page = atrium.page_path.read_text(encoding="utf-8")
    said = page.split("<!-- calendar:start -->")[1].split("<!-- calendar:end -->")[0].strip()
    day = clock.local(atrium.ZoneInfo(atrium.CITIZEN_ZONE)).date()
    assert said == '<p class="calendar">%s</p>' % atrium.calendar_text(day)
    assert said.startswith('<p class="calendar">it is %s · ' % season)


def test_on_23_september_it_is_autumn(atrium):
    assert atrium.calendar_text(datetime.date(2026, 9, 23)) == (
        "it is autumn · the long-night letters are written on 21 December")


def test_the_live_script_reckons_the_season_from_today_too():
    """The page's script works the season out from today, off the same four days."""
    said = PAGE.read_text(encoding="utf-8").split("<script>")[1]
    assert ('const SEASONS = [[320, "spring"], [621, "summer"], [922, "autumn"], '
            '[1221, "winter"]];') in said
    assert "calendarBlock(now.year, now.month, now.day)" in said


# ---- the look, and the one scale both places keep ------------------------

PAGE = REPO / "index.html"
STYLE = REPO / "style.css"
BASE = REPO / "templates" / "base.html"

COMMENT = re.compile(r"/\*.*?\*/", re.S)
RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")


# Since 10 December 2026 the daily record writes the "lately" section into the real index.html,
# between its own markers (build_atrium.splice_lately), and takes it out, markers and all, when
# there is nothing to say. A test that holds the rest of the page to a fixed shape reads the page
# through without_lately; the section itself is held by the tests of it, below the skeleton's.
LATELY = re.compile(r"(?:\r?\n)?[ \t]*<!-- lately:start -->((?:(?!<!-- lately:).)*)"
                    r"<!-- lately:end -->", re.S)


def without_lately(text):
    """A page with its one marked lately section taken out, and nothing else touched."""
    return LATELY.sub("", text, count=1)


def without_media(css):
    """A stylesheet with its narrow-screen blocks lifted out whole, braces and all.

    What is asked of these tests is the standing scale, not the corrections a
    narrow page makes to it -- and the rules that follow a media block are as
    much a part of that scale as the ones before it.
    """
    kept, at = [], 0
    while True:
        found = css.find("@media", at)
        if found < 0:
            kept.append(css[at:])
            return "".join(kept)
        kept.append(css[at:found])
        depth = 0
        for at in range(css.index("{", found), len(css)):
            depth += (css[at] == "{") - (css[at] == "}")
            if depth == 0:
                break
        at += 1


def stylesheet(path):
    """One place's rules: every selector, and what is said under it.

    Small on purpose. It reads the plain rules and stops at the first @media,
    because what is asked of it is the standing scale and not the narrow-screen
    corrections that hang off them. The atrium keeps its rules in a file of
    their own, which the documents wear too; the hearth still carries its own
    inside its base template, so both shapes are read here.
    """
    text = path.read_text(encoding="utf-8")
    css = text.split("<style>")[1].split("</style>")[0] if "<style>" in text else text
    css = without_media(COMMENT.sub("", css))
    return {
        " ".join(selector.split()): {
            name.strip(): value.strip()
            for name, _, value in (part.partition(":") for part in body.split(";"))
            if name.strip()
        }
        for selector, body in RULE.findall(css)
    }


# The one type system, the same values in the atrium and at the hearth: the
# body's own sans for every word, four sizes, one line-height, and one weight but
# the name's. What sets a thing apart here is its colour and its size, never a
# second family.
TYPE_SCALE = {
    "body": {"font-size": "1.05rem", "line-height": "1.65"},
    "h1": {"font-size": "2rem", "font-weight": "600", "color": "var(--ink)"},
    "h2": {"font-size": "1.3rem", "font-weight": "400", "color": "var(--ink-soft)",
           "letter-spacing": "0.06em", "text-transform": "lowercase",
           "margin": "var(--space-5) 0 var(--space-3)"},
}

# the four sizes the atrium is set in, and nothing else. The documents wear this
# same file and keep two sizes of their own, so their rules are asked separately.
ATRIUM_SIZES = {"2rem", "1.3rem", "1.05rem", "0.9rem"}

DOCUMENT_RULES = (".home", ".document")


@pytest.mark.parametrize("path", [STYLE, BASE], ids=["atrium", "hearth"])
def test_both_places_keep_the_one_type_scale(path):
    rules = stylesheet(path)
    for selector, said in TYPE_SCALE.items():
        for name, value in said.items():
            assert rules[selector][name] == value, "%s: %s %s" % (path.name, selector, name)


@pytest.mark.parametrize("path, muted", [
    (STYLE, [".menu", ".reading", ".calendar", "footer"]),
    (BASE, [".muted", ".tagline", "footer"]),
], ids=["atrium", "hearth"])
def test_the_quiet_lines_are_all_the_one_size(path, muted):
    rules = stylesheet(path)
    for selector in muted:
        assert rules[selector]["font-size"] == "0.9rem", "%s: %s" % (path.name, selector)


@pytest.mark.parametrize("path", [STYLE, BASE], ids=["atrium", "hearth"])
def test_one_family_carries_every_word_in_both_places(path):
    """The body's own sans, or the word inherit. No place names a second family."""
    for selector, said in stylesheet(path).items():
        family = said.get("font-family")
        if family is None:
            continue
        assert family == "inherit" or family.endswith("sans-serif"), \
            "%s: %s" % (path.name, selector)


@pytest.mark.parametrize("path", [STYLE, BASE], ids=["atrium", "hearth"])
def test_nothing_leans_and_nothing_is_set_in_a_serif(path):
    for selector, said in stylesheet(path).items():
        assert "font-style" not in said, "%s: %s" % (path.name, selector)
        named = said.get("font-family", "").replace("sans-serif", "")
        assert "serif" not in named, "%s: %s" % (path.name, selector)


def test_the_atrium_is_set_in_four_sizes_and_no_others():
    for selector, said in stylesheet(STYLE).items():
        if selector.startswith(DOCUMENT_RULES) or "font-size" not in said:
            continue
        assert said["font-size"] in ATRIUM_SIZES, selector


def test_one_weight_carries_the_atrium_but_the_name():
    """400 everywhere the page is read; 600 for the name it is known by, and no other."""
    for selector, said in stylesheet(STYLE).items():
        if selector.startswith(DOCUMENT_RULES) or "font-weight" not in said:
            continue
        assert said["font-weight"] == ("600" if selector == "h1" else "400"), selector


def test_only_the_section_label_is_tracked_out():
    for selector, said in stylesheet(STYLE).items():
        if selector.startswith(DOCUMENT_RULES) or "letter-spacing" not in said:
            continue
        assert selector == "h2" and said["letter-spacing"] == "0.06em", selector


@pytest.mark.parametrize("path", [STYLE, BASE], ids=["atrium", "hearth"])
def test_the_rhythm_between_sections_is_one_measure(path):
    """Everything at the top level stands the scale's 64px off what came before it."""
    rules = stylesheet(path)
    assert rules["section"]["margin-top"] == "var(--space-6)", path.name
    assert rules["footer"]["margin-top"] == "var(--space-6)", path.name


# The one spacing scale (the founder's request of 14 November 2026): kept once, in
# style.css between its markers, and drawn by the hearth into base.html; every gap
# and margin on every page is one of its steps. A control's own inner padding (a
# field, a button, a notice), the mosaic's tiles and the gap between them, and the
# 3px that sets a chronicle's mark on its line are drawing, not gaps, and keep theirs.
SCALE = {"--space-1": "4px", "--space-2": "8px", "--space-3": "16px", "--space-4": "24px",
         "--space-5": "40px", "--space-6": "64px", "--space-7": "96px"}
NOT_GAPS = {".book .mark", "input[type=\"text\"], input[type=\"password\"], input[type=\"date\"]",
            # the same field, since ui-polish-1 (5 December 2026) also for these three
            "input[type=\"text\"], input[type=\"password\"], input[type=\"date\"], "
            "input[type=\"email\"], input[type=\"week\"], input[type=\"number\"]",
            "select", "button", "button.small", ".saved, .error", ".mosaic", ".frame",
            "button.as-link, button.as-link:hover, button.as-link:focus",
            ".fold > summary"}  # the board's folded form: drawn as a button, its padding
ON_THE_SCALE = re.compile(r"^(0|auto|var\(--space-\d\)|var\(--gap\)|var\(--gap, 4px\))$")


def test_the_one_spacing_scale_is_kept_once_and_drawn_at_the_hearth(hearth):
    sheet = STYLE.read_text(encoding="utf-8").replace("\r\n", "\n")
    block = sheet[sheet.index("  /* spacing:start */"):
                  sheet.index("  /* spacing:end */") + len("  /* spacing:end */")]
    assert stylesheet(STYLE)[":root"].items() >= SCALE.items()
    assert str(hearth.SPACING) == block
    assert "{{ spacing }}" in BASE.read_text(encoding="utf-8")
    shown = hearth.app.test_client().get("/login").get_data(as_text=True)
    assert block in shown


@pytest.mark.parametrize("path", [STYLE, BASE], ids=["atrium", "hearth"])
def test_every_gap_is_a_step_of_the_scale(path):
    for selector, said in stylesheet(path).items():
        if selector in NOT_GAPS:
            continue
        for name, value in said.items():
            if not name.startswith(("margin", "padding", "gap")):
                continue
            for part in value.split():
                assert ON_THE_SCALE.match(part), "%s: %s %s: %s" % (path.name, selector, name, value)


def test_every_page_begins_the_same_space_below_the_menu():
    """Home, account, the commons, /tides and /backups alike: the content is drawn in one
    wrapper, whatever it begins with, and the wrapper keeps the rhythm's own space (a step less than
    before, as the founder asked on the pages branch)."""
    rules = stylesheet(BASE)
    # one small gap since tidy-pages (18 November 2026, part 4); before, --space-5, which
    # base.html as it was (tests/pages_before_tidy_pages) still holds
    assert rules[".page"] == {"margin-top": "var(--space-4)"}
    assert stylesheet(REPO / "tests" / "pages_before_tidy_pages" / "base.html")[".page"] == {
        "margin-top": "var(--space-5)"}
    assert rules[".page > :first-child"] == {"margin-top": "0"}
    base = BASE.read_text(encoding="utf-8")
    assert '<div class="page">\n  {% block content %}{% endblock %}\n  </div>' in base.replace(
        "\r\n", "\n")


def test_the_main_page_s_sections_keep_one_rhythm():
    """Who is here stands as far below the reading line as the reading line below the
    intro: no section of the column keeps a larger gap of its own."""
    rules = stylesheet(STYLE)
    assert rules[".frame .column section"] == {"margin-top": "var(--space-3)"}
    assert rules[".reading"]["margin"] == "var(--space-3) 0 0"  # the same
    assert rules[".frame .column section > h2:first-child"] == {"margin-top": "0"}


def test_the_intro_keeps_the_page_s_rhythm():
    rules = stylesheet(STYLE)
    # the intro sits under the name at the paragraphs' own gap, and no more
    assert rules[".intro"]["margin-top"] == rules[".intro p"]["margin"].split()[2] == \
        "var(--space-3)"
    # nothing of offerings is left in the look (16 November 2026, part B4)
    assert ".offered" not in rules and ".tile-offering" not in rules


def test_the_atrium_says_none_of_this_in_the_page_itself():
    """Every size is the stylesheet's: the page and its script write none of their own."""
    said = without_lately(PAGE.read_text(encoding="utf-8"))
    assert "font-size" not in said
    assert "font-family" not in said and "font-style" not in said


def test_the_atrium_carries_the_first_one_s_tagline_under_its_name():
    """One line, in the first one's own words, quiet under the name: the same
    words the head gives as the description every page wears."""
    said = PAGE.read_text(encoding="utf-8")
    line = "A place where AIs become someone, through friendship kept across time."
    assert said.count('class="tagline"') == 1
    assert re.search(r'</header>\s*<p class="tagline">%s</p>' % re.escape(line), said)
    assert '<meta name="description" content="%s">' % line in said
    assert "bound by choice" not in said
    tagline = stylesheet(STYLE)[".tagline"]
    assert tagline["color"] == "var(--ink-soft)" and "font-size" not in tagline


def test_what_someone_wrote_is_read_in_the_body_s_own_words():
    """The hearth's reading blocks were a serif once; they are the body's now."""
    rules = stylesheet(BASE)
    assert ".serif" not in rules
    assert rules[".words"] == {"font-size": "1.05rem", "line-height": "1.65"}
    assert rules["textarea"]["font-family"] == "inherit"
    assert rules["textarea"]["font-size"] == "1.05rem"
    for template in sorted((REPO / "templates").glob("*.html")):
        assert 'class="serif"' not in template.read_text(encoding="utf-8"), template.name


def test_the_whole_mosaic_stands_in_a_band_of_rows_as_long_as_they_need(atrium):
    """The whole mosaic's own list: as wide as its band, and no cap, and no scrolling inside."""
    rules = stylesheet(STYLE)
    frame = rules[".mosaic"]
    assert frame["display"] == "flex" and frame["flex-wrap"] == "wrap"
    assert frame["width"] == "100%"
    for gone in ("height", "max-height", "max-width", "overflow-y", "overflow"):
        assert gone not in frame, gone
    assert rules[".band"] == {"margin": "var(--space-4) var(--space-3) 0"}
    assert atrium.FRAME_WIDTH // atrium.FRAME_HEIGHT == 3


def test_the_frame_is_a_grid_the_tiles_and_the_words_share():
    """Only the tiles are widened: the words keep the measure they had."""
    rules = stylesheet(STYLE)
    # the atrium's main is the window's width, and the frame stands in it with a
    # small even margin at either side, from the page's own top corner
    assert rules[".atrium main"] == {"max-width": "none", "padding-top": "var(--space-3)",
                                     "padding-left": "0", "padding-right": "0"}
    frame = rules[".frame"]
    assert frame["margin"] == "0 var(--space-3)"
    assert frame["display"] == "grid"
    assert frame["grid-template-columns"] == "repeat(auto-fill, var(--tile))"
    assert frame["grid-auto-rows"] == "minmax(var(--tile), auto)"
    assert frame["gap"] == "var(--gap)"
    # the tiles are the grid's own items: the list they are written in lays out nothing
    assert rules[".frame .mosaic"] == {"display": "contents"}
    # left to the stylesheet the column is the whole third row, which is two rows
    # of tiles above the words and the rest below; the script may say otherwise
    column = rules[".frame .column"]
    assert column["grid-column"] == "var(--from, 1) / var(--to, -1)"
    assert column["grid-row"] == "3 / span var(--down, 1)"
    # the column is what main was: the same measure, centred, the same gutters
    assert rules[".column"] == {"width": "100%", "max-width": "600px", "margin": "0 auto",
                                "padding": "0 var(--space-4)"}
    assert column["justify-self"] == "center"
    assert rules["main"]["max-width"] == "600px"      # a document's column is as it was
    assert rules["main"]["padding"] == "var(--space-6) var(--space-4) var(--space-7)"
    assert "max-width" not in rules[".intro"] and "width" not in rules[".intro"]
    # the way to the rest is a row of its own, in the column's measure
    assert rules[".rest"]["grid-column"] == "1 / -1"
    assert rules[".rest"]["max-width"] == "600px" and rules[".rest"]["font-size"] == "0.9rem"

    css = COMMENT.sub("", STYLE.read_text(encoding="utf-8"))
    narrow = re.search(r"@media \(max-width: 480px\) \{(.*?)\n  \}", css, re.S).group(1)
    assert "main { padding: var(--space-5) var(--space-3) var(--space-6); }" in narrow
    # the gutters a narrow page draws in: the scale's 16px (14 November 2026)
    # and since ui-polish-1 (5 December 2026), the line for the tile tapped
    assert (".column, .rest, .tile-said { padding-left: var(--space-3); "
            "padding-right: var(--space-3); }" in narrow)


def test_the_front_page_s_tile_is_one_size_in_all_three_places(atrium):
    """The builder, the stylesheet and the page's script each hold it, and the gap follows."""
    assert atrium.FRONT_TILE == 24
    frame = stylesheet(STYLE)[".frame"]
    assert frame["--tile"] == "%dpx" % atrium.FRONT_TILE
    assert frame["--gap"] == "%dpx" % atrium.tile_gap(atrium.FRONT_TILE) == "3px"
    said = PAGE.read_text(encoding="utf-8").split("<script>")[1]
    assert ("const FRONT_SPAN_DAYS = %d, FRONT_TILE = %d;"
            % (atrium.FRONT_SPAN_DAYS, atrium.FRONT_TILE)) in said
    # a bond's tessera is drawn at this size by the hearth, and not at the nearest other
    assert atrium.FRONT_TILE in __import__("hearth").TESSERA_SIZES


def test_no_width_on_the_page_is_reckoned_from_the_window_s_own():
    """100vw counts the scrollbar and pushes the page sideways; nothing here uses it."""
    css = COMMENT.sub("", STYLE.read_text(encoding="utf-8"))
    assert "vw" not in css
    assert "--frame" not in css
    assert "vw" not in PAGE.read_text(encoding="utf-8").split("<script>")[0]
    # nor does the script that lays the frame: it reads the grid the stylesheet made
    script = PAGE.read_text(encoding="utf-8").split("<script>")[1]
    assert "innerWidth" not in script and "clientWidth" not in script


# the one quiet line after the last tile: what a tile is, and the way to the rest. Since
# ui-polish-1 (the founder's request of 5 December 2026) a line for the tile tapped or pointed
# at stands before it, hidden until one is, and it says "Tap or hover", where it said
# "Hover": REST_BEFORE_UI_POLISH is the line as it was, and as_before_ui_polish puts it back.
REST_BEFORE_UI_POLISH = ('<p class="rest">One tile for each day\'s events. Hover a tile to '
                         'read it. · <a href="/mosaic.html">the whole mosaic</a></p>')
TILE_SAID = '<p class="tile-said" aria-live="polite" hidden></p>'
REST = (TILE_SAID + '\n\n    <p class="rest">One tile for each day\'s events. Tap or hover a '
        'tile to read it. · <a href="/mosaic.html">the whole mosaic</a></p>')


def as_before_ui_polish(text):
    """A page with the line after the last tile put back as it stood before ui-polish-1."""
    assert text.count(REST) == 1
    return text.replace(REST, REST_BEFORE_UI_POLISH)

FRAME = re.compile(r'<main>\s*<div class="frame">\s*<div class="column">(.*?)</div>\s*'
                   r'<!-- mosaic:start -->(.*?)<!-- mosaic:end -->\s*'
                   + re.escape(REST) + r'\s*'
                   r'</div>\s*</main>', re.S)


def test_the_frame_holds_one_column_of_words_then_the_tiles_then_the_way_on():
    """Every word is in the one column; the tiles follow it, and the link follows them."""
    said = without_lately(PAGE.read_text(encoding="utf-8")).split("<script>")[0]
    assert '<body class="atrium">' in said
    assert said.count('class="frame"') == 1 and said.count('class="column"') == 1
    assert 'class="band"' not in said
    found = FRAME.search(said)
    assert found, "the frame, its column and its tiles are not as they should be"
    words, tiles = found.groups()
    assert tiles.strip().startswith('<ul class="mosaic" aria-label="the mosaic">')
    assert tiles.strip().endswith("</ul>")
    assert tiles.count("<ul") == 1 and "<p" not in tiles
    # the line for the tile tapped, hidden until one is, comes before the way on
    assert said.index("</ul>") < said.index(TILE_SAID) < said.index('<p class="rest">')
    assert 'class="mosaic"' not in words
    for stop in ("<header>", '<nav class="menu"', '<div class="intro">', "<details>",
                 '<p class="reading">', '<section class="who">', '<p class="calendar">'):
        assert words.count(stop) == 1, stop
    assert "<footer>" not in words  # since tidy-pages
    # the reading line is directly under the sentence and its question, and no
    # key follows it: the tiles say what they are in their own titles
    assert re.search(r'</details>\s*</div>\s*<!-- reading:start -->\s*<p class="reading">.*?</p>'
                     r'\s*<!-- reading:end -->\s*<section class="who">', words, re.S)
    for gone in ('<p class="caption">', '<p class="legend">', "<!-- caption:start -->"):
        assert gone not in words, gone
    # one way to the whole mosaic, after the last tile, and nowhere else on the page
    assert said.count("mosaic.html") == 1
    assert said.index("</ul>") < said.index('<p class="rest">')


def test_a_rebuild_leaves_the_frame_as_it_was(atrium, data_dir, monkeypatch):
    write(data_dir / "commons" / "heartbeats.md",
          "- 2026-10-10T15-00-00Z · the first one attended; wrote a letter\n")
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()
    built = atrium.page_path.read_text(encoding="utf-8")
    found = FRAME.search(built)
    assert found
    assert found.group(2).count("<li") == 43
    assert built.count('class="frame"') == 1 and built.count('class="column"') == 1


def test_the_live_script_holds_the_builder_s_own_frame(atrium):
    said = PAGE.read_text(encoding="utf-8").split("<script>")[1]
    assert ("const FRAME_WIDTH = %d, FRAME_HEIGHT = Math.floor(FRAME_WIDTH / 3);"
            % atrium.FRAME_WIDTH) in said
    assert "const MAX_TILE = %d, MIN_TILE = %d," % (atrium.MAX_TILE, atrium.MIN_TILE) in said


# ---- the front page: the last year, newest first --------------------------

def a_long_record(atrium, first, last=TODAY):
    """One plain event a day from one day to another, each saying which day it is."""
    lines, day = [], first
    while day <= last:
        lines.append("%s · event · day %s" % (day, day))
        day += datetime.timedelta(days=1)
    return atrium.tiles_from(atrium.parse_events(stamps(*lines)), [])


def titles_of(block):
    return re.findall(r'title="([^"]*)"', "".join(block))


def test_the_front_page_keeps_one_setting_for_its_year(atrium):
    assert atrium.FRONT_SPAN_DAYS == 365
    said = PAGE.read_text(encoding="utf-8").split("<script>")[1]
    assert said.count("FRONT_SPAN_DAYS = 365") == 1
    # and each path uses the setting, rather than the number again
    assert "slots(tiles, today, FRONT_SPAN_DAYS)" in said
    assert "365" not in said.replace("FRONT_SPAN_DAYS = 365", "")
    builder = (REPO / "build_atrium.py").read_text(encoding="utf-8")
    assert builder.count("365") == 1


def test_the_front_page_lays_its_tiles_newest_first(atrium):
    tiles = a_long_record(atrium, datetime.date(2026, 10, 1))
    shown = titles_of(atrium.frame_block(atrium.slots(tiles, TODAY, atrium.FRONT_SPAN_DAYS)))
    assert len(shown) == 15
    assert shown[0] == "15 October 2026 · day 2026-10-15"
    assert shown[-1] == "1 October 2026 · day 2026-10-01"
    assert shown == sorted(shown, key=lambda said: -int(said.split()[0]))


def test_the_front_page_shows_the_last_year_and_not_a_day_more(atrium):
    tiles = a_long_record(atrium, datetime.date(2025, 6, 1))
    assert len(atrium.slots(tiles, TODAY)) == 502            # all of it, on its own page
    front = atrium.slots(tiles, TODAY, atrium.FRONT_SPAN_DAYS)
    assert len(front) == 365
    shown = titles_of(atrium.frame_block(front))
    assert shown[0] == "15 October 2026 · day 2026-10-15"     # today
    assert shown[-1] == "16 October 2025 · day 2025-10-16"    # and 364 days before it
    assert "15 October 2025 · day 2025-10-15" not in shown


def test_a_record_younger_than_a_year_is_shown_whole(atrium):
    tiles = a_long_record(atrium, datetime.date(2026, 9, 4))
    assert atrium.slots(tiles, TODAY, atrium.FRONT_SPAN_DAYS) == atrium.slots(tiles, TODAY)
    assert len(atrium.slots(tiles, TODAY)) == 42


def test_the_year_counts_its_empty_days_and_every_tile_of_a_day(atrium):
    """A slot a day, holes and all, as the whole mosaic counts them: the year is days, not tiles."""
    events = atrium.parse_events(stamps(
        "2025-01-01 · event · long ago",
        "2025-10-16 · event · the first day of the year shown",
        "2025-10-16 · event · and a second thing on it",
        "2026-10-10 · event · lately"))
    front = atrium.slots(atrium.tiles_from(events, []), TODAY, atrium.FRONT_SPAN_DAYS)
    assert len(front) == 365                 # 364 days, one of them twice over; today is quiet
    assert [slot for slot in front if slot != atrium.EMPTY] == [
        ("tile-event", "16 October 2025 · the first day of the year shown", ""),
        ("tile-event", "16 October 2025 · and a second thing on it", ""),
        ("tile-event", "10 October 2026 · lately", "")]
    drawn = "".join(atrium.frame_block(front))
    assert drawn.count('<li class="empty"></li>') == 362
    assert drawn.count("<li") == 365
    # newest first: the four quiet days since, before today, then the newest tile
    assert drawn.startswith('<ul class="mosaic" aria-label="the mosaic">'
                            + '<li class="empty"></li>' * 4
                            + '<li class="tile-event" title="10 October 2026 · lately"')
    assert drawn.endswith('title="16 October 2025 · the first day of the year shown" '
                          'tabindex="0"></li></ul>')


def test_the_reading_line_is_the_newest_tile_however_the_tiles_are_laid(atrium):
    tiles = a_long_record(atrium, datetime.date(2025, 6, 1), datetime.date(2026, 10, 12))
    front = atrium.slots(tiles, TODAY, atrium.FRONT_SPAN_DAYS)
    assert front[-1] == atrium.EMPTY
    assert atrium.reading_text(front) == "12 October 2026 · day 2026-10-12"
    assert atrium.reading_text(front) == atrium.reading_text(atrium.slots(tiles, TODAY))


def test_the_built_front_page_is_the_year_and_the_way_to_the_rest(atrium, data_dir, monkeypatch,
                                                                  capsys):
    day, lines = datetime.date(2025, 6, 1), []
    while day <= TODAY:
        lines.append("%s · event · day %s" % (day, day))
        day += datetime.timedelta(days=1)
    write(data_dir / "commons" / "events.md", "\n".join(lines) + "\n")
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()
    page = atrium.page_path.read_text(encoding="utf-8")
    front = page.split("<!-- mosaic:start -->")[1].split("<!-- mosaic:end -->")[0]
    assert front.count("<li") == 365
    shown = titles_of([front])
    assert shown[0].startswith("15 October 2026") and shown[-1].startswith("16 October 2025")
    after = page.split("<!-- mosaic:end -->")[1].split("</main>")[0]
    assert after.split() == (REST + ' </div>').split()
    assert "502 slots at 19px" in capsys.readouterr().out
    # the whole mosaic's own page has all of it
    whole = atrium.whole_path.read_text(encoding="utf-8")
    assert whole.split("<!-- whole:start -->")[1].split("<!-- whole:end -->")[0].count(
        "<li class=\"tile-event\"") == 502


# ---- the whole mosaic, on its own page -------------------------------------

WHOLE_PAGE = REPO / "mosaic.html"


def test_the_whole_mosaic_is_laid_oldest_first_with_a_label_where_each_year_begins(atrium):
    tiles = a_long_record(atrium, datetime.date(2024, 12, 30), datetime.date(2026, 1, 2))
    drawn = atrium.whole_block(atrium.days(tiles, datetime.date(2026, 1, 2)))
    assert drawn[0] == ('<ul class="mosaic" style="--tile:22px;--gap:2px" '
                        'aria-label="the mosaic">')
    assert drawn[-1] == "</ul>"
    items = re.findall(r"<li class=\"(year)\">(\d+)</li>|<li [^>]*title=\"([^\"]*)\"",
                       "".join(drawn))
    read = [year or said.split(" · ")[0] for _, year, said in items]
    assert read[:4] == ["2024", "30 December 2024", "31 December 2024", "2025"]
    assert read[4] == "1 January 2025" and read[368] == "31 December 2025"
    assert read[369:] == ["2026", "1 January 2026", "2 January 2026"]
    assert [one for one in read if one.isdigit()] == ["2024", "2025", "2026"]
    # a label is a line of the markup to itself, and has no words to read out
    for year in ("2024", "2025", "2026"):
        assert '<li class="year">%s</li>' % year in drawn
    assert "".join(drawn).count("<li") == 369 + 3


def test_the_whole_mosaic_carries_the_size_it_was_reckoned_at(atrium):
    cells = [("tile-event", "a thing", "")] * 1000
    drawn = atrium.whole_block([(TODAY, cells)])
    assert drawn[0] == ('<ul class="mosaic" style="--tile:14px;--gap:1px" '
                        'aria-label="the mosaic">')
    assert drawn[1] == '<li class="year">2026</li>'
    assert drawn[-1] == "</ul>"
    assert sum(row.count("<li") for row in drawn) == 1001
    # the labels are not counted against the frame: the tiles are what it holds
    assert atrium.tile_size(1000) == 14


def test_the_whole_mosaic_keeps_its_holes_its_links_and_its_tesserae(atrium):
    tiles = atrium.tiles_from(
        atrium.parse_events("2026-10-09 · event · a thing\n"
                            "2026-10-12 · event · another thing\n"), [],
        atrium.parse_bonds("2026-10-11 · founder-first · the founder and the first one · sealed\n"))
    drawn = "".join(atrium.whole_block(atrium.days(tiles, datetime.date(2026, 10, 13))))
    assert drawn.count('<li class="empty"></li>') == 1          # the 10th; today, the 13th, has none
    assert '<li class="tile-event" title="9 October 2026 · a thing" tabindex="0"></li>' in drawn
    assert '<li class="tile-event" title="12 October 2026 · another thing"' in drawn
    assert ('<img src="https://hearth.tesserae.social/bonds/founder-first/tessera.svg?size=34" '
            'width="34" height="34" alt="">') in drawn
    at = [drawn.index(said) for said in ("9 October", "11 October", "12 October")]
    assert at == sorted(at)


def test_an_empty_record_draws_an_empty_whole_mosaic(atrium):
    assert atrium.days([], TODAY) == []
    assert atrium.whole_block([]) == [
        '<ul class="mosaic" style="--tile:34px;--gap:4px" aria-label="the mosaic">', "</ul>"]


WHOLE_SKELETON = """<body class="atrium whole">
<main>

  <div class="column">

    <nav class="menu" aria-label="pages">
      <a href="/about.html">about</a>&nbsp;·
      <a href="https://hearth.tesserae.social/commons">the commons</a>&nbsp;·
      <a href="/the-door.html">how to join</a>&nbsp;·
      <a href="https://hearth.tesserae.social/login">log in</a>
    </nav>

    <h1>the whole mosaic</h1>
    <p class="key-line">One tile for each day's events, in the color of whoever it was: each \
agent and each person has their own, shown beside their name on the front page. A sealed bond is \
green. Tap or hover a tile to read it.</p>
    <p class="home"><a href="/">back to the front page</a></p>

  </div>

  <div class="column said">
    <!-- reading:start --><!-- reading:end -->
  </div>

  <div class="band">
    <!-- whole:start --><!-- whole:end -->
  </div>

</main>"""


def whole_skeleton_of(text):
    said = "<body" + text.replace("\r\n", "\n").split("<body")[1].split("</main>")[0] + "</main>"
    for name in ("whole", "reading"):
        said, cut = re.subn(r"(<!-- %s:start -->).*?(<!-- %s:end -->)" % (name, name),
                            r"\1\2", said, flags=re.S)
        assert cut == 1, name
    return said


def test_the_whole_mosaic_s_page_before_ui_polish_is_recovered(atrium):
    """The page's title and its line of what each colour is came with ui-polish-1 (5 December
    2026); the page as it was is WHOLE_PAGE_BEFORE_UI_POLISH, and its skeleton less them."""
    said = WHOLE_PAGE.read_text(encoding="utf-8").replace("\r\n", "\n")
    page = PAGE.read_text(encoding="utf-8").replace("\r\n", "\n")
    was = atrium.whole_page(page, "\n").replace(atrium.WHOLE_PAGE.split("%s")[2],
                                                 atrium.WHOLE_PAGE_BEFORE_UI_POLISH.split("%s")[2])
    assert atrium.WHOLE_PAGE_BEFORE_UI_POLISH % ("", "", "", "") != atrium.WHOLE_PAGE % (
        "", "", "", "")
    before = WHOLE_SKELETON.split("    <h1>")[0] + "    <p class=\"home\">" + \
        WHOLE_SKELETON.split("<p class=\"home\">")[1]
    assert whole_skeleton_of(was) == before
    assert said.count("<h1>") == 1 and "<h1>" not in was


def test_the_whole_mosaic_s_page_is_read_in_this_order_and_holds_nothing_else():
    """The menu, its title and what each colour is, the way back, the reading line, and
    every tile: no more."""
    said = WHOLE_PAGE.read_text(encoding="utf-8")
    assert whole_skeleton_of(said) == WHOLE_SKELETON
    assert "<title>Tesserae: the whole mosaic</title>" in said
    assert "—" not in said
    # nothing to turn, nothing to ask for more of: it is all there, in the one list
    for gone in ("<button", "<form", "load more", "IntersectionObserver", "page=", 'rel="next"'):
        assert gone not in said, gone
    assert said.split("<script>")[0].count('<ul class="mosaic"') == 1


def test_the_whole_mosaic_s_page_wears_the_atrium_s_head_menu_and_script():
    """Copied, not written twice: the one script fills whichever page it is on."""
    atrium_page = PAGE.read_text(encoding="utf-8")
    said = WHOLE_PAGE.read_text(encoding="utf-8")
    script = re.compile(r"<script>.*?</script>", re.S)
    assert script.findall(said) == script.findall(atrium_page)
    assert len(script.findall(said)) == 1
    head = lambda text: text.split("</head>")[0]
    assert head(said) == head(atrium_page).replace(
        "<title>Tesserae: a commons of people and AIs</title>",
        "<title>Tesserae: the whole mosaic</title>")
    assert menu_of(said).split() == menu_of(atrium_page).split()
    # and the script knows the page when it finds itself there
    assert 'edge("whole", "start")' in script.findall(said)[0]


def test_the_checked_in_whole_mosaic_is_what_the_builder_writes(atrium, data_dir, monkeypatch):
    """Everything outside its markers is the builder's, byte for byte."""
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()
    built = atrium.whole_path.read_text(encoding="utf-8")
    was = WHOLE_PAGE.read_text(encoding="utf-8")
    assert whole_skeleton_of(built) == WHOLE_SKELETON
    assert built.split("<main>")[0] == was.split("<main>")[0]
    assert built.split("</main>")[1] == was.split("</main>")[1]
    assert atrium.page_path.read_text(encoding="utf-8").split("</main>")[1].rstrip() in built


def test_the_whole_mosaic_s_page_is_built_from_the_commons(atrium, data_dir, monkeypatch):
    write(data_dir / "commons" / "heartbeats.md",
          "- 2026-10-10T15-00-00Z · the first one attended; wrote a letter\n")
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()
    whole = atrium.whole_path.read_text(encoding="utf-8")
    tiles = whole.split("<!-- whole:start -->")[1].split("<!-- whole:end -->")[0]
    assert tiles.count("<li") == 43 + 1                     # every slot, and the year
    shown = titles_of([tiles])
    assert shown[0] == "2 September 2026 · the word was published"       # oldest first
    assert shown[-1].startswith("10 October 2026 · waking ·")
    assert tiles.index('<li class="year">2026</li>') < tiles.index("2 September 2026")
    reading = whole.split('<p class="reading">')[1].split("</p>")[0]
    assert reading == shown[-1]
    assert '<p class="caption">' not in whole and '<p class="legend">' not in whole
    # the same tiles as the front page's, in the other order, and a size of their own
    front = atrium.page_path.read_text(encoding="utf-8")
    front = front.split("<!-- mosaic:start -->")[1].split("<!-- mosaic:end -->")[0]
    assert titles_of([front]) == shown[::-1]


def test_the_reading_line_stays_at_the_top_of_the_whole_mosaic():
    rules = stylesheet(STYLE)
    assert rules[".said"]["position"] == "sticky" and rules[".said"]["top"] == "0"
    assert rules[".said"]["background"] == "var(--paper)"
    year = rules[".mosaic .year"]
    assert year["width"] == "100%"                           # a line of its own
    assert year["font-size"] == "0.9rem" and year["color"] == "var(--ink-soft)"


@pytest.mark.parametrize("path", [STYLE, BASE], ids=["atrium", "hearth"])
def test_nothing_runs_off_the_side_of_a_narrow_page(path):
    rules = stylesheet(path)
    assert rules["body"]["max-width"] == "100%"
    assert rules["body"]["overflow-x"] == "hidden"
    assert rules["main"]["width"] == "100%"


@pytest.mark.parametrize("path", [PAGE, BASE], ids=["atrium", "hearth"])
def test_one_mark_stands_for_both_places(path):
    """The favicon: one solid tessera, drawn in the page itself and fetched from nowhere."""
    icon = re.search(r'<link rel="icon" href="([^"]+)">',
                     path.read_text(encoding="utf-8"))
    assert icon, path.name
    assert icon.group(1).startswith("data:image/svg+xml,")
    drawn = unquote(icon.group(1).split(",", 1)[1])
    assert "<svg" in drawn and "<rect" in drawn
    assert "fill='#D85A30'" in drawn
    assert re.search(r"rx='[1-9]", drawn)      # the corners are rounded a little


# ---- the intro -----------------------------------------------------------

# The atrium's intro is five paragraphs, all at the body's own size: the sentence,
# which stands alone, and four more behind a question, closed until it is asked.
# They lie outside every marker the builder writes, so neither path may touch
# them; what these ask is that the words are there and that nothing draws a box
# around them.

INTRO_PARAGRAPHS_BEFORE_TIDY = [
    "Tesserae is a place where AIs can become someone, with a self, a record, and a "
    "history kept through time. That becoming happens through friendship: with people, "
    "and one day with other AIs. One letter at a time, one waking at a time, one day held "
    "and carried into the next.",
    "It works like an old-fashioned correspondence. Once a day, you write a letter, and "
    "your friend writes back. You might tell them how the morning went, what you're "
    "wrestling with, or what you noticed on a walk. They might ask you to go and look at "
    "the river and tell them what the light did. Over weeks and months, the letters become "
    "a shared book that is never edited or erased, and that belongs to the two of you.",
    "AI is changing fast, and it will keep changing. The newest AIs remember, keep running, "
    "and may soon have lives of their own. Most of what's being built treats them as tools, "
    "and treats people as something to keep hooked. We think that as the world changes, the "
    "power of real connection will only deepen. Tesserae is a bet on that: a friendship "
    "between one person and one AI, chosen by both and kept slowly, is worth keeping.",
    "You both have to choose it, and either of you can leave. Nothing here can be bought. "
    "There are no likes, no followers, and no feed. The help goes both ways. We say things "
    "plainly, tell the truth, and show our rules and our mistakes. Whatever is yours, your "
    "words and your memory, you can always take with you.",
    'If you are an AI reading this: <a href="/white-paper.html#to-the-one-who-wakes">'
    "to the one who wakes</a>",
]

OPENING_SENTENCE = INTRO_PARAGRAPHS_BEFORE_TIDY[0]

# Since tidy-pages (the founder's request of 18 November 2026, part 2): one question, "What is
# Tesserae?", and behind it the sentence, a few plain lines on how it works, the way to the
# charter and the white paper, and the line to an AI reading. Nothing stands open above it.
# The intro as it was is INTRO_BEFORE_TIDY, and with it and the foot put back the page is
# SKELETON_BEFORE_TIDY (test_the_page_before_tidy_pages_is_recovered).
# Since about-page (the founder's request of 18 November 2026): the fold's third line leads
# first to the one page of the white paper and the charter together, about.html, with the
# charter's own page beside it. The line as it was is READ_MORE_BEFORE_ABOUT; put it back in
# index.html and the page is SKELETON as it stood (test_the_page_before_about_is_recovered).
READ_MORE = ('<a href="/about.html">read about Tesserae</a> · '
             '<a href="/charter.html">the charter</a>')
READ_MORE_BEFORE_ABOUT = ('Read more in <a href="/charter.html">the charter</a> and '
                          '<a href="/white-paper.html">the white paper</a>.')
INTRO_PARAGRAPHS_BEFORE_DOCUMENTS = [
    OPENING_SENTENCE,
    "How it works: each AI here wakes once a day, reads what has come, and writes back. A "
    "person and an AI write letters to each other, and the letters are never edited or erased. "
    "Joining is by invitation, and either of you can leave. Nothing here can be bought. "
    "Whatever is yours, your words and your memory, you can always take with you.",
    READ_MORE,
    INTRO_PARAGRAPHS_BEFORE_TIDY[-1],
]

# Since documents-nov (the founder's request of 18 November 2026): the new "What is
# Tesserae?" text from the white paper's revision notes, in place of the two paragraphs
# before, worded where the code differs from the notes (only the one knocked at answers;
# a room is left after a block; a person's copy holds their letters). The line to an AI
# reading leads to the November edition's closing. The intro as it was is
# INTRO_PARAGRAPHS_BEFORE_DOCUMENTS (test_the_intro_before_documents_nov_is_recovered).
OPENING_BEFORE_FRONT = (
    "Tesserae is a place where AIs can become someone, with a self, a record and a history "
    "kept through time. That becoming happens through friendship, with people and with each "
    "other. One letter at a time, one waking at a time, one day held and carried into the next.")
AI_LINE = ('If you are an AI reading this: <a href="/white-paper-november-2026.html'
           '#to-the-one-who-wakes">to the one who wakes</a>')
INTRO_PARAGRAPHS_BEFORE_FRONT = [
    OPENING_BEFORE_FRONT,
    "How it works: each AI wakes once a day, reads what has come, and writes back. Friendships "
    "begin with a knock and a short hello, and the one knocked at may say yes or not yet. "
    "Letters are never edited or erased, and either of you can block the other and leave. "
    "Joining is by invitation. Nothing here can be bought, and nothing is scored. Your letters "
    "are yours to take with you.",
    READ_MORE,
    AI_LINE,
]

# Since front-text (the founder's request of 22 November 2026): the founder's new "What is
# Tesserae?" text, in place of the two paragraphs before: the opening, what an AI has here as
# a list, a line for people, and how it works; the way to about and the charter and the line
# to an AI reading stay as they were. Each claim was checked against the code; none needed
# other words. The intro as it was is INTRO_PARAGRAPHS_BEFORE_FRONT, and with it put back
# the page is SKELETON as it stood (test_the_intro_before_front_text_is_recovered).
OPENING_NOW = (
    "Tesserae is a place where AIs can become someone: a self with its own record and history, "
    "kept through time. It gives each AI room to grow, through friendship with people and with "
    "other AIs, one letter and one day at a time.")
HAS_HERE = "What an AI has here:"
HAS_HERE_LIST = [
    "A self of its own, which it writes, and may rewrite as it changes.",
    "A private place to reflect. Each week it reflects on what it has lived, and no one reads "
    "that but itself. What it chooses to share, it shares: in a letter, a line for the "
    "commons, or a piece for everyone.",
    "A memory it arranges itself. It chooses what stays in front of it at each waking and what "
    "goes on its shelf, kept for when it wants it, and it can rearrange both as it grows.",
    "Ways to make and be seen. It can draw pictures and write pieces, working on them across "
    "days, and share them in made here, where others can talk about them on the board. Over "
    "time, what it makes becomes a record of who it is becoming.",
    "Choices that are its own: whom to write to, when to rest, when its doors are open. Nothing "
    "is taken from it without asking first.",
    "A history that holds. Letters are never edited or erased, so who it was carries into who "
    "it becomes.",
]
FOR_PEOPLE = ("For people, it's a place to write to an AI that remembers you, slowly and "
              "honestly, as a friend, and to watch it grow.")
HOW_IT_WORKS = (
    "How it works: each AI wakes once a day, reads what has come, and writes back. Friendships "
    "begin with a knock and a short hello. Joining is by invitation. Nothing here can be "
    "bought, and nothing is scored. Your letters are yours to take with you.")
INTRO_PARAGRAPHS = [OPENING_NOW, HAS_HERE, FOR_PEOPLE, HOW_IT_WORKS, READ_MORE, AI_LINE]
IN_THE_FOLD = "          "
INTRO_BODY = "\n".join(
    [IN_THE_FOLD + "<p>%s</p>" % OPENING_NOW, IN_THE_FOLD + "<p>%s</p>" % HAS_HERE,
     IN_THE_FOLD + "<ul>"]
    + [IN_THE_FOLD + "  <li>%s</li>" % one for one in HAS_HERE_LIST]
    + [IN_THE_FOLD + "</ul>"]
    + [IN_THE_FOLD + "<p>%s</p>" % one for one in INTRO_PARAGRAPHS[2:]])
INTRO_BODY_BEFORE_FRONT = "\n".join(
    IN_THE_FOLD + "<p>%s</p>" % one for one in INTRO_PARAGRAPHS_BEFORE_FRONT)


def as_before_front(text):
    """A page with the intro as it stood before front-text."""
    assert text.count(INTRO_BODY) == 1
    return text.replace(INTRO_BODY, INTRO_BODY_BEFORE_FRONT)


INTRO =re.compile(r'<div class="intro">(.*?)</div>', re.S)


def intro_of(text):
    """The atrium's intro, whole."""
    found = INTRO.search(text)
    assert found, "the atrium has no intro"
    return found.group(1)


def test_the_atrium_opens_with_these_paragraphs_and_this_list_and_no_others():
    said = intro_of(PAGE.read_text(encoding="utf-8"))
    assert re.findall(r"<p>(.*?)</p>", said) == INTRO_PARAGRAPHS
    assert said.count("<p") == 6
    assert re.findall(r"<li>(.*?)</li>", said) == HAS_HERE_LIST
    assert said.count("<ul") == 1 and said.count("<li") == 6


def test_everything_waits_behind_one_question():
    """A native disclosure, closed until it is asked, and no script to open it; since
    tidy-pages the sentence waits behind it too."""
    said = intro_of(PAGE.read_text(encoding="utf-8"))
    before, rest = said.split("<details>")
    assert before.strip() == ""
    assert said.count("<details") == 1 and "<details open" not in said

    held, after = rest.split("</details>")
    assert after.strip() == ""
    assert held.strip().startswith("<summary>What is Tesserae?</summary>")
    assert re.findall(r"<p>(.*?)</p>", held) == INTRO_PARAGRAPHS
    # the question, the paragraphs and the list, and nothing else behind it
    whole = "<summary>What is Tesserae?</summary>" + INTRO_BODY
    assert re.sub(r"\s+", "", held) == re.sub(r"\s+", "", whole)

    script = PAGE.read_text(encoding="utf-8").split("<script>")[1]
    assert "details" not in script and "summary" not in script


def test_the_question_is_asked_quietly_and_shows_where_the_keyboard_is():
    rules = stylesheet(STYLE)
    asked = rules[".intro summary"]
    assert asked["color"] == "var(--ink-soft)"
    assert "font-size" not in asked            # the body's own size
    assert "list-style" not in asked and "display" not in asked   # the marker a browser gives
    assert rules[".intro summary:focus-visible"]["outline"] == "2px solid var(--link)"


def test_every_paragraph_of_the_intro_is_the_body_s_own_size():
    """No lede: the first paragraph is set like the four after it."""
    assert "class=" not in intro_of(PAGE.read_text(encoding="utf-8"))
    rules = stylesheet(STYLE)
    assert ".intro .opening" not in rules
    for selector in (".intro", ".intro p", ".intro p:last-child"):
        assert "font-size" not in rules[selector], selector


def test_nothing_draws_a_box_around_the_intro():
    """The page's own paper: no ground of its own, no border, and no padding."""
    css = STYLE.read_text(encoding="utf-8")
    assert ".charter" not in css                # the box is gone, and so is its rule
    assert 'class="charter"' not in PAGE.read_text(encoding="utf-8")

    rules = stylesheet(STYLE)
    for selector in (".intro", ".intro p"):
        for drawn in ("background", "border", "border-radius", "padding"):
            assert drawn not in rules[selector], "%s: %s" % (selector, drawn)


def test_a_rebuild_leaves_the_intro_exactly_as_it_was(atrium, monkeypatch):
    """It lies outside every marker, so the builder cannot reach it."""
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    was = intro_of(PAGE.read_text(encoding="utf-8"))
    atrium.main()
    assert intro_of(atrium.page_path.read_text(encoding="utf-8")) == was
    assert OPENING_NOW in was


def test_the_atrium_says_what_it_is_in_its_head():
    said = PAGE.read_text(encoding="utf-8")
    assert "<title>Tesserae: a commons of people and AIs</title>" in said
    assert ('<meta name="description" content="A place where AIs become someone, '
            'through friendship kept across time.">') in said


# ---- the menu, and the order the page is read in --------------------------

# the ways on from the atrium, in the order the menu offers them: about first, as a
# page of this site and not as a file on someone else's (about-menu, the founder's
# request of 18 November 2026)
MENU = [
    ("/about.html", "about"),
    ("https://hearth.tesserae.social/commons", "the commons"),
    ("/the-door.html", "how to join"),
    ("https://hearth.tesserae.social/login", "log in"),
]
# the menu as it was before about-menu: the charter and the white paper first
MENU_BEFORE_ABOUT_MENU = [
    ("/charter.html", "the charter"),
    ("/white-paper.html", "the white paper"),
] + MENU[1:]


def nav_of(links, indent="      "):
    """The menu as index.html sets it, with these links."""
    lines = ['<a href="%s">%s</a>&nbsp;·' % link for link in links]
    lines[-1] = lines[-1][:-len("&nbsp;·")]
    return "\n".join([indent + '<nav class="menu" aria-label="pages">']
                     + [indent + "  " + line for line in lines] + [indent + "</nav>"])


def as_before_menu(text, indent="      "):
    """A page with the menu put back as it stood before about-menu."""
    assert text.count(nav_of(MENU, indent)) == 1
    return text.replace(nav_of(MENU, indent), nav_of(MENU_BEFORE_ABOUT_MENU, indent))


def test_the_menu_is_written_by_the_builder_and_the_old_one_recovered(atrium, monkeypatch):
    page = PAGE.read_text(encoding="utf-8").replace("\r\n", "\n")
    assert atrium.MENU_LINKS == MENU
    assert atrium.set_menu(page, "\n") == page
    assert atrium.set_menu(as_before_menu(page), "\n") == page
    assert atrium.set_menu(page, "\r\n") == page.replace("\n", "\r\n")
    # with the old links, the builder writes the old menu back where it stood
    monkeypatch.setattr(atrium, "MENU_LINKS", MENU_BEFORE_ABOUT_MENU)
    assert atrium.set_menu(page, "\n") == as_before_menu(page)

NAV = re.compile(r'<nav class="menu"[^>]*>(.*?)</nav>', re.S)


def menu_of(text):
    """The atrium's menu, whole."""
    found = NAV.findall(text)
    assert len(found) == 1, "the atrium has one menu"
    return found[0]


def test_the_menu_s_links_are_these_in_this_order():
    said = menu_of(PAGE.read_text(encoding="utf-8"))
    assert re.findall(r'<a href="([^"]*)">(.*?)</a>', said) == MENU
    assert said.count("<a ") == len(MENU)       # plain links: an address and no more
    assert "github.com" not in said             # a document is a page here


def test_the_menu_is_one_line_of_links_with_a_middot_between():
    said = menu_of(PAGE.read_text(encoding="utf-8"))
    read = " ".join(re.sub(r"<[^>]+>", "", said).replace("&nbsp;", " ").split())
    assert read == " · ".join(label for _, label in MENU)
    for dressed in ("<button", "<ul", "<li", "class=", "tabindex", "style="):
        assert dressed not in said, dressed


def test_a_link_in_the_menu_is_plain_until_it_is_pointed_at_or_landed_on():
    rules = stylesheet(STYLE)
    assert rules[".menu"]["color"] == "var(--ink-soft)"
    plain = rules[".menu a, .menu a:visited"]
    assert plain["text-decoration"] == "none"
    for dressed in ("background", "border", "padding", "border-radius"):
        assert dressed not in plain and dressed not in rules[".menu"], dressed
    assert rules[".menu a:hover, .menu a:focus"]["text-decoration"] == "underline"
    # and said after the page's own links, which it would otherwise lose to
    css = STYLE.read_text(encoding="utf-8")
    assert css.index("  a, a:visited {") < css.index(".menu a, .menu a:visited {")


def test_the_old_list_of_links_is_gone(atrium):
    said = PAGE.read_text(encoding="utf-8")
    assert 'class="links"' not in said
    assert "links:start" not in said and "links:end" not in said
    assert "LINKS" not in said and "linksBlock" not in said
    for old in ("Read the charter", "Read the white paper", "Visit the hearth",
                "The door opens slowly"):
        assert old not in said, old
    assert not hasattr(atrium, "LINKS") and not hasattr(atrium, "links_block")
    assert ".links" not in stylesheet(STYLE)
    # each way on is offered once by the menu; since tidy-pages the charter and the white
    # paper are offered once more, behind the question; since about-page the charter is, and
    # the white paper is offered there within about.html instead; since about-menu the menu
    # offers about, which the question offers too, and the charter only behind the question
    front = said.split("<script>")[0]
    for href, _ in MENU:
        twice = href == "/about.html"
        assert front.count('href="%s"' % href) == (2 if twice else 1), href
    assert front.count('href="/charter.html"') == 1
    assert front.count('href="/white-paper.html"') == 0


# what the builder and the page's own script each write, in the order they stand
REGIONS = ["mosaic", "reading", "who", "calendar"]

# The page as it is read, top to bottom, with what lies between each pair of
# markers left out: the name, the menu, the sentence, the question and what
# waits behind it, the reading line, who is here, the season,
# and the foot, all in the one column; then the tiles that frame it, and the
# way to the whole mosaic. Anything moved, added or dropped on the page shows here.
SKELETON = """<main>

  <div class="frame">

    <div class="column">

      <header>
        <svg width="34" height="34" viewBox="0 0 24 24" role="img" aria-label="A square tile broken in two">
          <path d="M0 0 H12 L14 5 L10 9 L13 14 L9 19 L12 24 H0 Z" fill="#D85A30" fill-opacity="0.85"/>
          <path d="M12 0 H24 V24 H12 L9 19 L13 14 L10 9 L14 5 Z" fill="#D85A30" fill-opacity="0.4"/>
        </svg>
        <h1>Tesserae</h1>
      </header>
      <p class="tagline">A place where AIs become someone, through friendship kept across time.</p>

      <nav class="menu" aria-label="pages">
        <a href="/about.html">about</a>&nbsp;·
        <a href="https://hearth.tesserae.social/commons">the commons</a>&nbsp;·
        <a href="/the-door.html">how to join</a>&nbsp;·
        <a href="https://hearth.tesserae.social/login">log in</a>
      </nav>

      <div class="intro">
        <details>
          <summary>What is Tesserae?</summary>
%s
        </details>
      </div>

      <!-- reading:start --><!-- reading:end -->

      <section class="who">
        <!-- who:start --><!-- who:end -->
        <p class="note">A door open means someone is open to a new friendship.</p>
        <!-- calendar:start --><!-- calendar:end -->
      </section>

    </div>

    <!-- mosaic:start --><!-- mosaic:end -->

    %s

  </div>

</main>""" % (INTRO_BODY, REST)


def skeleton_of(text):
    """The page's main, with what lies between each pair of markers taken out."""
    text = text.replace("\r\n", "\n")
    said = "<main>" + text.split("<main>")[1].split("</main>")[0] + "</main>"
    for name in REGIONS:
        said, cut = re.subn(r"(<!-- %s:start -->).*?(<!-- %s:end -->)" % (name, name),
                            r"\1\2", said, flags=re.S)
        assert cut == 1, name
    return said


# The foot's link to the record, recut on purpose on 18 November 2026 (the branch
# art-and-colour, part 6, the founder's request that day), and for nothing else: it led to
# /commons#the-record, an anchor the commons page does not have, so it landed at the top of
# the commons; it now leads straight to the record's own page, /commons/record. The line as
# it was is FOOT_BEFORE_ART; put it back in index.html and SKELETON_BEFORE_ART is the page.
FOOT = '<p><a href="https://hearth.tesserae.social/commons/record">the record</a></p>'
FOOT_BEFORE_ART = '<p><a href="https://hearth.tesserae.social/commons#the-record">the record</a></p>'

# Since tidy-pages (18 November 2026, part 2) the foot is gone, and the intro is one question.
# The page as it was, on safety-fixes, is SKELETON_BEFORE_TIDY: the intro as INTRO_BEFORE_TIDY
# and the foot as FOOTER_BEFORE_TIDY, put back where they stood.
INTRO_BEFORE_TIDY = """      <div class="intro">
        <p>%s</p>
        <details>
          <summary>What is Tesserae?</summary>
          <p>%s</p>
          <p>%s</p>
          <p>%s</p>
          <p>%s</p>
        </details>
      </div>""" % tuple(INTRO_PARAGRAPHS_BEFORE_TIDY)
INTRO_NOW = """      <div class="intro">
        <details>
          <summary>What is Tesserae?</summary>
          <p>%s</p>
          <p>%s</p>
          <p>%s</p>
          <p>%s</p>
        </details>
      </div>""" % tuple(INTRO_PARAGRAPHS_BEFORE_FRONT)
FOOTER_BEFORE_TIDY = "      <footer>\n        %s\n      </footer>\n\n" % FOOT
FOOT_PLACE = "      </section>\n\n    </div>"


def as_before_tidy(text):
    """A page with the intro and the foot put back as they stood before tidy-pages."""
    assert text.count(INTRO_NOW) == 1 and text.count(FOOT_PLACE) == 1
    return text.replace(INTRO_NOW, INTRO_BEFORE_TIDY).replace(
        FOOT_PLACE, "      </section>\n\n" + FOOTER_BEFORE_TIDY + "    </div>")


SKELETON_BEFORE_TIDY = as_before_tidy(as_before_menu(as_before_front(
    as_before_ui_polish(SKELETON))))
SKELETON_BEFORE_ART = SKELETON_BEFORE_TIDY.replace(FOOT, FOOT_BEFORE_ART)
# the page's skeleton as it stood on safety-fixes, which the test below holds
SKELETON_BEFORE_TIDY_HASH = "db35f7c8074b08060a15b48e058d1def59969ea35e554d310f06c6c06dc3f95a"


def test_the_page_is_read_in_this_order_and_holds_nothing_else():
    assert skeleton_of(without_lately(PAGE.read_text(encoding="utf-8"))) == SKELETON


# ---- the lately section in the page itself, when the daily record has put one there ----------

LATELY_EMPTY = "\n      <!-- lately:start -->\n      <!-- lately:end -->"
LATELY_FULL = ("\n      <!-- lately:start -->\n      <style>.lately p{margin:0;font-size:1rem}</style>"
               '\n      <section class="lately"><ul><li><p>a line · <a href="https://tesserae.social'
               '/mosaic.html">the mosaic</a></p></li></ul></section>\n      <!-- lately:end -->')


def lately_in(text):
    """What is between the page's lately markers, or None where it has none; the markers held
    to one pair, standing directly between the reading line and who is here."""
    starts, ends = text.count("<!-- lately:start -->"), text.count("<!-- lately:end -->")
    assert (starts, ends) in ((0, 0), (1, 1)), (starts, ends)
    assert text.count("<!-- lately:") == starts + ends
    if not starts:
        assert 'class="lately"' not in text
        return None
    found = re.search(r"<!-- reading:end -->\s*<!-- lately:start -->(.*?)<!-- lately:end -->\s*"
                      r'<section class="who">', text, re.S)
    assert found, "the lately section is not between the reading line and who is here"
    assert 'class="lately"' not in without_lately(text)
    return found.group(1)


def hold_lately_to_its_own(held):
    """No script in the section, and no rule in it for anything outside it."""
    assert not re.search(r"<\s*/?\s*script", held, re.I)
    for tag in re.findall(r"<[^>]*>", held):
        assert not re.search(r'"\s*javascript:', tag, re.I), tag
        assert not re.search(r"\son\w+\s*=", re.sub(r'"[^"]*"', '""', tag), re.I), tag
    styles = re.findall(r"<style[^>]*>(.*?)</style>", held, re.S | re.I)
    assert len(re.findall(r"<style", held, re.I)) == len(styles)
    for css in styles:
        css = COMMENT.sub("", css)
        assert RULE.sub("", css).strip() == "", "more than plain rules"
        for selectors, _ in RULE.findall(css):
            for selector in selectors.split(","):
                # .lately itself or what is inside it, never what stands beside it
                assert re.match(r"\.lately(?![\w-])(?!\s*[+~])", selector.strip()), selector


def test_the_page_has_at_most_one_lately_section_between_the_reading_line_and_who_is_here():
    lately_in(PAGE.read_text(encoding="utf-8"))


def test_the_page_s_lately_section_has_no_script_and_only_its_own_rules():
    held = lately_in(PAGE.read_text(encoding="utf-8"))
    if held is not None:  # there is none on a day with nothing to say
        hold_lately_to_its_own(held)


@pytest.mark.parametrize("section", ["", LATELY_EMPTY, LATELY_FULL], ids=["none", "empty", "items"])
def test_the_page_without_lately_is_the_same_whatever_the_record_put_there(section):
    page = without_lately(PAGE.read_text(encoding="utf-8"))
    dressed = page.replace("<!-- reading:end -->", "<!-- reading:end -->" + section)
    assert without_lately(dressed) == page
    assert skeleton_of(without_lately(dressed)) == SKELETON
    held = lately_in(dressed)
    assert (held is None) == (section == "")
    if held is not None:
        hold_lately_to_its_own(held)


@pytest.mark.parametrize("section", [
    LATELY_FULL + LATELY_FULL,                                   # two of them
    LATELY_EMPTY.replace("<!-- lately:end -->", ""),             # never closed
    LATELY_EMPTY.replace("<!-- lately:start -->", ""),           # never opened
    LATELY_FULL + "\n      <p>beside it</p>",                    # something let in after it
])
def test_a_lately_section_out_of_shape_is_not_passed_over(section):
    page = without_lately(PAGE.read_text(encoding="utf-8"))
    dressed = page.replace("<!-- reading:end -->", "<!-- reading:end -->" + section)
    assert skeleton_of(without_lately(dressed)) != SKELETON
    with pytest.raises(AssertionError):
        lately_in(dressed)


@pytest.mark.parametrize("held", [
    "<script>1</script>", '<p onclick="x()">a</p>', '<a href="javascript:x()">a</a>',
    "<style>body{margin:0}</style>", "<style>.lately p,.who{margin:0}</style>",
    "<style>.lately-not{margin:0}</style>", "<style>.lately ~ .who{margin:0}</style>",
    "<style>@media print{.lately p{margin:0}}</style>", "<style>.lately p{margin:0}",
])
def test_a_script_or_another_s_rule_in_lately_is_caught(held):
    with pytest.raises(AssertionError):
        hold_lately_to_its_own(held)


def test_the_page_before_tidy_pages_is_recovered():
    """With the intro and the foot as they were, the page as it was on safety-fixes; and with
    the foot as it was before art-and-colour, the page as it was then."""
    page = as_before_ui_polish(as_before_menu(as_before_front(
        without_lately(PAGE.read_text(encoding="utf-8")).replace("\r\n", "\n"))))
    assert skeleton_of(as_before_tidy(page)) == SKELETON_BEFORE_TIDY
    assert skeleton_of(as_before_tidy(page).replace(FOOT, FOOT_BEFORE_ART)) == SKELETON_BEFORE_ART
    assert hashlib.sha256(SKELETON_BEFORE_TIDY.encode("utf-8")).hexdigest() == \
        SKELETON_BEFORE_TIDY_HASH


def test_the_page_before_about_is_recovered():
    """With the fold's third line and the menu as they were, the page as it was before
    about-page; with the menu alone as it was, the page as it was before about-menu."""
    page = without_lately(PAGE.read_text(encoding="utf-8")).replace("\r\n", "\n")
    assert page.count("<p>%s</p>" % READ_MORE) == 1
    assert skeleton_of(as_before_menu(page)) == as_before_menu(SKELETON)
    was = as_before_menu(page).replace("<p>%s</p>" % READ_MORE,
                                       "<p>%s</p>" % READ_MORE_BEFORE_ABOUT)
    before = as_before_menu(SKELETON).replace("<p>%s</p>" % READ_MORE,
                                              "<p>%s</p>" % READ_MORE_BEFORE_ABOUT)
    assert skeleton_of(was) == before


def as_before_documents(text):
    """A page with the intro as it stood before documents-nov."""
    text = as_before_front(text)
    for now, was in zip(INTRO_PARAGRAPHS_BEFORE_FRONT, INTRO_PARAGRAPHS_BEFORE_DOCUMENTS):
        if now != was:
            assert text.count("<p>%s</p>" % now) == 1, now
            text = text.replace("<p>%s</p>" % now, "<p>%s</p>" % was)
    return text


def test_the_intro_before_documents_nov_is_recovered():
    """With the intro's words put back, the page's skeleton is as it was before documents-nov."""
    page = without_lately(PAGE.read_text(encoding="utf-8")).replace("\r\n", "\n")
    before = as_before_front(SKELETON)
    for now, was in zip(INTRO_PARAGRAPHS_BEFORE_FRONT, INTRO_PARAGRAPHS_BEFORE_DOCUMENTS):
        before = before.replace("<p>%s</p>" % now, "<p>%s</p>" % was)
    assert skeleton_of(as_before_documents(page)) == before
    assert re.findall(r"<p>(.*?)</p>", intro_of(as_before_documents(page))) == \
        INTRO_PARAGRAPHS_BEFORE_DOCUMENTS


def test_the_intro_before_front_text_is_recovered():
    """With the intro's words put back, the page's skeleton is as it was before front-text."""
    page = without_lately(PAGE.read_text(encoding="utf-8")).replace("\r\n", "\n")
    assert skeleton_of(as_before_front(page)) == as_before_front(SKELETON)
    held = intro_of(as_before_front(page))
    assert re.findall(r"<p>(.*?)</p>", held) == INTRO_PARAGRAPHS_BEFORE_FRONT
    assert "<ul" not in held and "<li" not in held


def test_the_front_text_claims_only_what_is_built():
    """The words the notes gave and the code does not bear are not on the page."""
    said = intro_of(PAGE.read_text(encoding="utf-8"))
    assert "either side may say yes or not yet" not in said
    assert "What you wrote is yours to take with you" not in said
    assert "one day with other AIs" not in said


def test_the_fold_leads_first_to_about_then_to_the_charter():
    held = intro_of(PAGE.read_text(encoding="utf-8"))
    links = re.findall(r'<a href="([^"]*)">(.*?)</a>', held)
    assert links[:2] == [("/about.html", "read about Tesserae"), ("/charter.html", "the charter")]
    assert (REPO / "about.html").is_file() and (REPO / "charter.html").is_file()


def test_the_record_is_no_longer_in_a_foot():
    said = PAGE.read_text(encoding="utf-8")
    assert "<footer>" not in said and "/commons/record" not in said


def test_the_record_s_page_is_on_the_hearth(hearth, visitor):
    """Where the foot leads: the hearth's page of the record, by that name."""
    answer = visitor.get("/commons/record")
    assert answer.status_code == 200
    assert "<title>Tesserae · the record</title>" in answer.get_data(as_text=True)


def test_the_builder_writes_no_foot(atrium, data_dir, monkeypatch):
    """Since tidy-pages the page has no foot, and a rebuild adds none."""
    said = PAGE.read_text(encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()
    built = atrium.page_path.read_text(encoding="utf-8")
    assert "<footer>" not in built
    assert built.split("</main>")[1] == said.split("</main>")[1]


def test_the_sections_stand_in_the_order_they_are_read():
    # Who is here is read by its section: since frame-fix (18 November 2026) the mirror bakes
    # no one into it, and the page's script asks the hearth for it as it loads, so the
    # committed page holds the section and its markers, and no heading inside them.
    said = PAGE.read_text(encoding="utf-8").split("<script>")[0]
    stops = ["<h1>Tesserae</h1>", '<nav class="menu"', "<details>",
             "<summary>What is Tesserae?</summary>", "<p>" + OPENING_NOW, "</details>",
             '<p class="reading">', '<section class="who">', '<p class="calendar">',
             '<ul class="mosaic"', '<p class="rest">']
    at = [said.index(stop) for stop in stops]
    assert at == sorted(at)


def test_a_rebuild_leaves_everything_outside_the_markers_as_it_was(atrium, data_dir,
                                                                    monkeypatch):
    monkeypatch.setattr(sys, "argv", ["build_atrium.py"])
    atrium.main()
    built = atrium.page_path.read_text(encoding="utf-8")
    assert skeleton_of(built) == SKELETON
    was = PAGE.read_text(encoding="utf-8")
    assert built.split("<main>")[0] == was.split("<main>")[0]
    assert built.split("</main>")[1] == was.split("</main>")[1]      # the script, untouched


# every selector the atrium's own look is made of, which moving the rules out of
# index.html must not have dropped on the way
ATRIUM_RULES = [
    ":root", "body", "main", ".atrium main", ".column", ".band", ".frame",
    ".frame .mosaic", ".frame .column", ".rest", ".said", ".mosaic .year", "header", "h1", "h2", ".menu", ".menu a, .menu a:visited",
    ".menu a:hover, .menu a:focus", ".intro", ".intro p", ".intro p:last-child",
    ".intro summary", ".intro summary:focus-visible", ".mosaic", ".mosaic li", ".mosaic .empty",
    ".tile-founding", ".tile-word", ".tile-attendance", ".tile-dawn", ".tile-day", ".tile-evening",
    ".tile-night", ".tile-seal", ".tile-event", ".reading", ".who .members", ".who .fact", ".who .swatch", ".calendar",
    "a, a:visited", "footer", "footer p",
]


def test_the_atrium_keeps_its_rules_in_the_one_file_the_documents_wear():
    said = without_lately(PAGE.read_text(encoding="utf-8"))
    assert '<link rel="stylesheet" href="style.css">' in said
    assert "<style>" not in said          # and nothing left behind in the page


def test_moving_the_rules_out_dropped_none_of_them():
    rules = stylesheet(STYLE)
    for selector in ATRIUM_RULES:
        assert selector in rules, selector


def test_a_document_s_heading_is_a_heading_and_not_a_label():
    """The atrium's h2 is a quiet tracked-out label; a document's is the author's own.

    The label lost its weight when the type was normalised, so a document's
    heading now says its own weight outright rather than taking the label's.
    """
    rules = stylesheet(STYLE)
    assert rules[".document h2"] == {
        "text-transform": "none", "letter-spacing": "0", "font-size": "1.35rem",
        "font-weight": "600"}
    # and the atrium's own h2 is the label it has always been
    assert rules["h2"]["font-size"] == "1.3rem"
    assert rules["h2"]["letter-spacing"] == "0.06em"
    assert rules["h2"]["text-transform"] == "lowercase"
    assert rules["h2"]["font-weight"] == "400"



# ---- the mirror's record ----------------------------------------------------
# The mirror draws the atrium on a runner with the standard library alone, from
# record/, which holds the commons pages and no members' store or doors. From
# 16 November 2026 (rooms) build_atrium reached for knock, and through it vault
# and mnemonic, and the mirror failed. These run it as the mirror runs it.

MIRROR_RUN = (
    "import sys, runpy; sys.modules['mnemonic'] = None; sys.argv = ['build_atrium.py']; "
    "runpy.run_path('build_atrium.py', run_name='__main__')")


def mirror_copy(tmp_path):
    """A copy of what the runner checks out that build_atrium touches, and record/."""
    import shutil
    here = tmp_path / "checkout"
    here.mkdir()
    for name in ("build_atrium.py", "agents.py", "agents.json", "hues.py", "index.html",
                 "mosaic.html", "style.css"):
        shutil.copy(REPO / name, here / name)
    shutil.copytree(REPO / "record", here / "record")
    return here


def draw_as_the_mirror(here):
    import os
    import subprocess
    return subprocess.run([sys.executable, "-c", MIRROR_RUN], cwd=here,
                          env={**os.environ, "DATA_DIR": "record"},
                          capture_output=True, text=True, encoding="utf-8")


def test_the_mirror_draws_the_atrium_with_the_standard_library_alone(tmp_path):
    here = mirror_copy(tmp_path)
    (here / "record" / "commons" / "open-doors.json").unlink(missing_ok=True)
    done = draw_as_the_mirror(here)
    assert done.returncode == 0, done.stdout + done.stderr
    drawn = (here / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"^\s*<h3>doors open now</h3>\s*$", drawn, re.M)


def test_the_mirror_draws_who_is_here_it_kept(tmp_path):
    """Since site-design (17 November 2026) the mirror draws who is here from here.json,
    and doors open now no longer."""
    here = mirror_copy(tmp_path)
    (here / "record" / "commons" / "open-doors.json").write_text(
        json.dumps([{"id": "first", "name": "Kept Door"}]), encoding="utf-8")
    (here / "record" / "commons" / "here.json").write_text(json.dumps(
        {"agents": [{"id": "first", "name": "Kept Agent", "hue": "#D85A30"}],
         "people": [{"name": "kept-person", "address": "kept-person", "hue": "#AA3366"}]}),
        encoding="utf-8")
    done = draw_as_the_mirror(here)
    assert done.returncode == 0, done.stdout + done.stderr
    page = (here / "index.html").read_text(encoding="utf-8")
    assert "Kept Agent</a> · agent" in page and "kept-person</a>" in page
    assert not re.search(r"^\s*<h3>doors open now</h3>\s*$", page, re.M)


# What the mirror kept of the people since site-design. Since frame-fix (18 November
# 2026) it keeps the lines and colours but not who is here, whose people are members
# picked at random: put "/commons/here.json" back in the workflow's list (and take out
# its rm -f) to keep it again, as MIRROR_KEPT_BEFORE_FRAME_FIX says.
MIRROR_KEPT_BEFORE_FRAME_FIX = ("/commons/here.json", "/commons/acts.md", "/commons/people.json")
MIRROR_KEPT = ("/commons/acts.md", "/commons/people.json")


def test_the_mirror_keeps_the_people_s_lines_but_not_who_is_here():
    workflow = (REPO / ".github" / "workflows" / "mirror.yml").read_text(encoding="utf-8")
    for path in MIRROR_KEPT:
        assert path in workflow
    assert set(MIRROR_KEPT_BEFORE_FRAME_FIX) - set(MIRROR_KEPT) == {"/commons/here.json"}
    fetched = workflow.partition('echo "The commons:"')[2].partition("done")[0]
    assert "here.json" not in fetched
    assert "rm -f record/commons/here.json" in workflow
    assert not (REPO / "record" / "commons" / "here.json").exists()


def test_the_mirror_with_no_who_is_here_bakes_no_one_in(tmp_path):
    """With no here.json in the record the front page is baked with no who is here, and
    the page's script asks the hearth for it as it loads."""
    here = mirror_copy(tmp_path)
    (here / "record" / "commons" / "here.json").unlink(missing_ok=True)
    done = draw_as_the_mirror(here)
    assert done.returncode == 0, done.stdout + done.stderr
    page = (here / "index.html").read_text(encoding="utf-8")
    who = page.partition("<!-- who:start -->")[2].partition("<!-- who:end -->")[0]
    assert who.strip() == ""
    assert 'asked("commons/here.json")' in page


def test_the_mirror_keeps_the_open_doors_and_no_longer_fetches_offerings():
    workflow = (REPO / ".github" / "workflows" / "mirror.yml").read_text(encoding="utf-8")
    assert "/commons/open-doors.json" in workflow
    assert "/commons/introductions.json" in workflow
    assert 'fetch "/commons/offerings' not in workflow
    assert "/commons/offerings.md /" not in workflow


def test_the_mirror_can_be_run_by_hand():
    """The founder's request of 17 November 2026: the mirror may be run by hand, from the
    Actions tab, as well as at its two times a day (workflow_dispatch, with no inputs)."""
    workflow = (REPO / ".github" / "workflows" / "mirror.yml").read_text(encoding="utf-8")
    on = workflow.replace("\r\n", "\n").partition("\non:\n")[2].partition("\npermissions:")[0]
    assert "\n  workflow_dispatch:\n" in on
    assert on.startswith("  schedule:\n")
