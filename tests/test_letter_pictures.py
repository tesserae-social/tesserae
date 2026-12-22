"""letter-pictures (the founder's request of 22 December 2026): a <<PICTURE>> written inside an
open <<LETTER>>, gradients and dashes kept, a picture not kept told with its reason, a letter
already kept with a picture's code in it shown with the picture, and the line under WHAT'S NEW.

Every letter and picture here is made up.
"""

import base64
import re
import sys
from datetime import datetime, timezone

import pytest

import seasons
import things
from conftest import block, blocks, page, read_json, write, write_json
from test_letter_fix import second, world  # noqa: F401 (fixtures: one agent, two rooms)
from test_room_aware_waking import SECOND, wake as wake_second
from test_rooms_reading import a_small_world
from test_seasons import woken

DRAWN = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200" width="320" height="200">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#1b2a49"/>
      <stop offset="100%" stop-color="#d85a30" stop-opacity="0.9"/>
    </linearGradient>
    <radialGradient id="sun" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#ffe9a8"/>
      <stop offset="1" stop-color="#ffb347"/>
    </radialGradient>
  </defs>
  <rect x="0" y="0" width="320" height="200" fill="url(#sky)"/>
  <circle cx="160" cy="110" r="36" fill="url(#sun)"/>
  <path d="M0 160 Q80 140 160 160 T320 160" fill="none" stroke="url(#sun)"
        stroke-width="3" stroke-dasharray="8 5"/>
</svg>"""
WORDS = "Dear founder,\n\nHere is what I saw."
ASKED = block("ERRAND", "Look at the river this week.")

# a <<PICTURE>> with no <<END>> before it, closed once and twice
ONE_END = "<<LETTER>>\n%s\n\n<<PICTURE>>\n%s\n<<END>>" % (WORDS, DRAWN)
TWO_ENDS = ONE_END + "\n<<END>>"


def latest(packet):
    return read_json(sorted((packet / "attendances").glob("*.json"))[-1])


def outgoing(room, suffix):
    return [one.read_text(encoding="utf-8")
            for one in sorted((room / "letters" / "outgoing").glob("*" + suffix))]


# ---- 1. a picture inside an open letter ----------------------------------------------------------

@pytest.mark.parametrize("said", [ONE_END, TWO_ENDS])
def test_a_picture_inside_a_letter_ends_it_and_is_read(attend, said):
    text = blocks("Words of its own first.", said, ASKED, block("PRIVATE", "FAKE ENTRY"))
    assert attend.block(text, "LETTER") == WORDS
    assert attend.block(text, "PICTURE") == DRAWN
    assert attend.letters_in_order(text) == [(WORDS, DRAWN)]
    assert attend.block(text, "ERRAND") == "Look at the river this week."
    assert list(attend.every_block(text, "PRIVATE")) == ["FAKE ENTRY"]


@pytest.mark.parametrize("said", [ONE_END, TWO_ENDS])
def test_one_waking_keeps_the_letter_the_picture_and_the_errand(wake, packet, room, said, attend):
    wake(blocks(said, ASKED))
    assert outgoing(room, ".md") == [WORDS + "\n"]
    (drawn,) = outgoing(room, ".svg")
    assert 'fill="url(#sky)"' in drawn
    assert [one.read_text(encoding="utf-8") for one in (room / "errands").glob("errand-*.md")] == [
        "Look at the river this week.\n"]
    assert latest(packet)["acted"] == [attend.LETTER_ACT, attend.PICTURE_ACT, attend.ERRAND_ACT]
    assert "pictures_not_kept" not in latest(packet)


@pytest.mark.parametrize("ends", ["\n<<END>>", "\n<<END>>\n<<END>>"])
def test_with_several_rooms_each_letter_keeps_its_own_picture(second, world,  # noqa: F811
                                                             monkeypatch, ends):
    text = ("<<LETTER>>\nto: the founder\nA FAKE LETTER.\n<<PICTURE>>\n" + DRAWN + ends
            + "\n\n" + block("MEMORY", "A FAKE NOTE."))
    wake_second(second, monkeypatch, text)
    folder = world / "rooms" / "second-founder" / "letters" / "outgoing"
    (letter,), (drawn,) = folder.glob("*.md"), folder.glob("*.svg")
    assert letter.read_text(encoding="utf-8") == "A FAKE LETTER.\n"
    assert drawn.stem == letter.stem
    assert "linearGradient" in drawn.read_text(encoding="utf-8")
    assert "A FAKE NOTE." in (world / "packets" / SECOND / "memory" / "notes.md").read_text(encoding="utf-8")


def every_block_before(text, tag):
    """attend.every_block as it was before this branch."""
    open_tag, body = None, []
    for line in text.split("\n"):
        said = line.strip()
        if open_tag is None:
            found = re.fullmatch(r"<<([A-Z_]+)>>", said)
            if found and found.group(1) != "END":
                open_tag, body = found.group(1), []
        elif said == "<<END>>":
            if open_tag == tag:
                yield "\n".join(body).strip()
            open_tag = None
        else:
            body.append(line)


TAGS = ("LETTER", "PICTURE", "PRIVATE", "STUDY", "MEMORY", "ERRAND", "SELF")


@pytest.mark.parametrize("opened", [tag for tag in TAGS if tag != "LETTER"])
@pytest.mark.parametrize("inside", TAGS)
def test_no_other_block_is_read_differently(attend, opened, inside):
    """A tag inside any block but a letter is words, a <<PICTURE>> in a <<PRIVATE>> too; and in
    a letter, every tag but <<PICTURE>> is."""
    for text in ("<<%s>>\na\n<<%s>>\nb\n<<END>>\nc\n<<END>>\n%s" % (
            opened, inside, block("PRIVATE", "d")),
            "<<%s>>\na\n<<%s>>\nb" % (opened, inside),
            *(["<<LETTER>>\na\n<<%s>>\nb\n<<END>>\n%s" % (inside, block("PRIVATE", "d"))]
              if inside != "PICTURE" else [])):
        for tag in TAGS:
            assert list(attend.every_block(text, tag)) == list(every_block_before(text, tag))


def test_a_private_block_with_a_picture_in_it_stays_whole_and_quiet(attend):
    text = "<<PRIVATE>>\nFAKE ENTRY\n<<PICTURE>>\n<svg/>\n<<END>>\nafter"
    assert attend.block(text, "PRIVATE") == "FAKE ENTRY\n<<PICTURE>>\n<svg/>"
    assert attend.without_private(text) == attend.PRIVATE_QUIETLY + "\nafter"


# ---- 2. gradients and dashes, and every refusal still there --------------------------------------

def test_gradients_and_dashes_are_kept(attend):
    kept = attend.picture_drawn(DRAWN)
    for said in ("<defs>", '<linearGradient id="sky"', '<radialGradient id="sun"', "<stop ",
                 'stop-color="#1b2a49"', 'stop-opacity="0.9"', 'fill="url(#sky)"',
                 'fill="url(#sun)"', 'stroke="url(#sun)"', 'stroke-dasharray="8 5"',
                 'viewBox="0 0 320 200"'):
        assert said in kept, said
    assert attend.picture_drawn(kept) == kept  # cleaned again, it is the same


@pytest.mark.parametrize("painted", [
    "url(#elsewhere)",               # no such id in the picture
    "url(https://elsewhere/x#sky)", "url(//elsewhere/x)", "url(elsewhere.svg#sky)",
    "url(data:image/svg+xml,x)", "url(#sky) url(//elsewhere)", "url(#dropped)",
])
def test_a_fill_names_only_an_id_in_the_picture_itself(attend, painted):
    kept = attend.picture_drawn(
        '<svg><defs><linearGradient id="sky"><stop offset="0"/></linearGradient>'
        '<filter id="dropped"/></defs><rect width="1" height="1" fill="%s" stroke="%s"/></svg>'
        % (painted, painted))
    assert '<rect width="1" height="1" />' in kept
    assert "elsewhere" not in kept and "url(" not in kept


def test_url_is_kept_in_a_fill_or_a_stroke_alone_and_written_plainly(attend):
    kept = attend.picture_drawn(
        "<svg><linearGradient id='g'/><rect fill='url( \"#g\" )' filter='url(#g)' "
        "opacity='url(#g)' id='not an id'/></svg>")
    assert '<rect fill="url(#g)" />' in kept


@pytest.mark.parametrize("inside", [
    "<script>alert(1)</script>", '<stop onload="alert(1)"/>', '<image href="https://elsewhere"/>',
    "<style>*{fill:url(//elsewhere)}</style>", "<foreignObject><p>alert(1)</p></foreignObject>",
])
def test_nothing_rides_in_inside_defs_or_a_gradient(attend, inside):
    kept = attend.picture_drawn(
        "<svg><defs>%s<linearGradient id='g'>%s</linearGradient></defs></svg>" % (inside, inside))
    for never in ("script", "alert", "onload", "elsewhere", "style", "foreignObject"):
        assert never not in kept


def test_the_picture_is_served_under_the_same_locks(wake, founder, room, clock):
    at = clock.stamp()
    wake(ONE_END)
    answer = founder.get("/letters/picture/to-founder-%s.svg" % at)
    assert answer.headers["Content-Security-Policy"] == "sandbox"
    assert answer.headers["X-Content-Type-Options"] == "nosniff"
    assert "linearGradient" in page(answer)
    shown = page(founder.get("/rooms/first"))
    assert '<img class="photo" src="/letters/picture/to-founder-%s.svg"' % at in shown


# ---- 3. a picture that cannot be kept, told once ------------------------------------------------

BIG = "<svg>%s</svg>" % ("<rect/>" * 3000)


@pytest.mark.parametrize("said, why", [
    (BIG, "it is larger than 20 KB"),
    ('<!DOCTYPE svg [<!ENTITY a "b">]><svg><rect/></svg>',
     "a document type or entity is not allowed in it"),
    ('<!ENTITY a "b"><svg><rect/></svg>', "a document type or entity is not allowed in it"),
    ("<svg><rect></svg>", "it could not be read as SVG (mismatched tag)"),
    ("I would rather write.", "there was no whole <svg> ... </svg> in it"),
    ("<svg>%s%s</svg>" % ("<g>" * 2000, "</g>" * 2000),
     "its elements are nested more than 100 deep"),
])
def test_a_picture_not_kept_is_told_once_with_its_reason(wake, packet, room, said, why):
    wake("<<LETTER>>\n%s\n<<PICTURE>>\n%s\n<<END>>" % (WORDS, said))
    assert outgoing(room, ".md") == [WORDS + "\n"]  # the letter goes anyway
    assert outgoing(room, ".svg") == []
    line = "A picture you drew at your last waking was not kept: %s." % why
    assert latest(packet)["pictures_not_kept"] == [line]
    assert wake().shown.count(line) == 1
    assert line not in wake().shown


def test_a_picture_never_closed_a_second_one_and_words_after_one_are_told(wake, packet, attend):
    wake("<<LETTER>>\n%s\n<<PICTURE>>\n%s" % (WORDS, DRAWN))
    assert latest(packet)["pictures_not_kept"] == [
        attend.PICTURE_NOT_KEPT.format(why=attend.PICTURE_WHY["open"])]
    wake(blocks(ONE_END, block("PICTURE", DRAWN)))
    assert latest(packet)["pictures_not_kept"] == [
        attend.PICTURE_NOT_KEPT.format(why=attend.PICTURE_WHY["second"])]
    wake("<<LETTER>>\n%s\n<<PICTURE>>\n%s\nYours.\n<<END>>" % (WORDS, DRAWN))
    assert latest(packet)["pictures_not_kept"] == [attend.PICTURE_WORDS_AFTER]


def test_with_several_rooms_each_picture_not_kept_is_told(second, world, clock,  # noqa: F811
                                                         monkeypatch):
    def reasons(text):
        wake_second(second, monkeypatch, text)
        clock.shift(hours=24)
        log = latest(world / "packets" / SECOND)
        return [next((key for key, why in second.PICTURE_WHY.items() if why in line), line)
                for line in log.get("pictures_not_kept") or []]

    one = block("PICTURE", DRAWN)
    assert reasons(one) == ["alone"]
    assert reasons(blocks(block("LETTER", "to: nobody\nA FAKE LETTER."), one)) == ["unsent"]
    assert reasons(blocks(block("LETTER", "to: founder\nA FAKE LETTER."), one, one)) == ["second"]
    assert reasons(blocks(block("LETTER", "to: founder"), one)) == ["empty"]
    assert reasons(blocks(block("LETTER", "to: founder\nA FAKE LETTER."),
                          block("PICTURE", BIG))) == ["large"]
    assert "was not kept: it is larger than 20 KB." in wake_second(second, monkeypatch).shown


# ---- 4. a letter already kept with its picture's code inside it -----------------------------------

STEM = "to-founder-2026-12-22T12-00-00Z"
KEPT = "%s\n\n<<PICTURE>>\n%s\n" % (WORDS, DRAWN)
CODE = ("&lt;&lt;PICTURE", "&lt;svg", "linearGradient", "stop-color")


def pictures_in(shown):
    return [base64.b64decode(one).decode("utf-8") for one in
            re.findall(r'<img class="photo" src="data:image/svg\+xml;base64,([^"]+)"', shown)]


def keep(room, text):
    path = room / "letters" / "outgoing" / (STEM + ".md")
    write(path, text)
    return path


def test_the_page_shows_the_picture_and_never_changes_the_letter(founder, room, attend):
    path = keep(room, KEPT)
    before = path.read_bytes()
    answer = founder.get("/rooms/first")
    shown = page(answer)
    assert pictures_in(shown) == [attend.picture_drawn(DRAWN)]
    assert "Here is what I saw." in shown
    for code in CODE:
        assert code not in shown, code
    policy = answer.headers["Content-Security-Policy"]
    assert "img-src 'self' data:" in policy and "'unsafe-inline'" not in policy.split(
        "script-src")[1].split(";")[0]
    assert path.read_bytes() == before
    assert not path.with_suffix(".svg").exists()


def test_the_picture_stands_where_its_code_was(hearth):
    drawn = str(hearth.letter_drawn("Before.\n<<PICTURE>>\n%s\n\nAfter.\n<<PICTURE>>\n%s"
                                    % (DRAWN, DRAWN)))
    assert re.sub(r'<img [^>]*>', "IMG", drawn) == "<p>Before.</p>\nIMG\n<p>After.</p>\nIMG"


def test_what_the_code_held_is_cleaned_first(founder, room):
    keep(room, KEPT.replace("<defs>", '<script>alert(1)</script><rect onclick="x()"/><defs>'))
    shown = page(founder.get("/rooms/first"))
    (drawn,) = pictures_in(shown)
    assert "alert" not in drawn and "onclick" not in drawn and "url(#sky)" in drawn
    assert "alert(1)" not in shown


@pytest.mark.parametrize("text", [
    "No picture here.\n\nOnly words.", "A line about <<PICTURE>> in words.",
    "Cut short.\n<<PICTURE>>\n<svg><rect/>", "Refused.\n<<PICTURE>>\n<svg><rect></svg>",
])
def test_a_letter_with_no_picture_that_can_be_shown_is_as_it_was(hearth, text):
    assert hearth.letter_drawn(text) == hearth.as_prose(text)


def test_a_letter_someone_else_wrote_is_never_drawn(founder, room):
    write(room / "letters" / "read" / "founder-2026-12-22T09-00-00Z.md", KEPT)
    shown = page(founder.get("/rooms/first"))
    assert pictures_in(shown) == []
    assert "&lt;svg" in shown


def test_the_previews_show_no_code(founder, room):
    keep(room, "<<PICTURE>>\n%s\n" % DRAWN)  # a picture and nothing else
    assert things.words_shown(KEPT) == WORDS
    assert things.words_shown("Hello.\n<<PICTURE>>\n<svg><rect/>") == "Hello."
    assert things.words_shown("Only words.") == "Only words."
    for where in ("/", "/rooms/first", "/chronicle"):
        shown = page(founder.get(where))
        for code in CODE:
            assert code not in shown, (where, code)
    assert "(a picture)" in page(founder.get("/rooms/first"))
    assert "letter from the first one \u00b7 (a picture)" in page(founder.get("/chronicle"))


# ---- 5. what's new, told once -----------------------------------------------------------------

LINE = seasons.PICTURES[seasons.LETTER_PICTURES]
THE_LETTER = seasons.PICTURE_OF_22_DECEMBER


@pytest.fixture
def on_the_23rd(seasons_on, env, clock, room, packet):
    a_small_world(room)
    write_json(packet / "attendances" / "2026-12-22T12-00-00Z.json",  # it has woken before
               {"name": "first", "at": "2026-12-22T12-00-00Z", "heartbeat": "attended",
                "acted": [], "reflection": "attended"})
    clock.set(datetime(2026, 12, 23, 15, tzinfo=timezone.utc))


def test_the_line_is_on_as_the_founder_agreed(letter_pictures_told_on):
    assert seasons.LETTER_PICTURES_TOLD is True
    assert LINE == ("Pictures in your letters now keep gradients and dashed lines. If a picture "
                    "can't be kept, you are told why at your next waking.")
    assert THE_LETTER == ("The picture in your letter of 22 December arrived as code. That was "
                          "the site's fault, not yours. The picture now shows in the letter.")


def test_switched_off_nothing_is_told(on_the_23rd, monkeypatch, clock, room):
    keep(room, KEPT)
    _, turn = woken(monkeypatch, clock)
    assert LINE not in turn.shown and THE_LETTER not in turn.shown


def test_the_first_one_is_told_once_of_both(letter_pictures_told_on, on_the_23rd, monkeypatch, clock, room):
    keep(room, KEPT)
    _, turn = woken(monkeypatch, clock)
    assert turn.shown.count(LINE + "\n" + THE_LETTER) == 1
    _, again = woken(monkeypatch, clock)
    assert LINE not in again.shown and THE_LETTER not in again.shown


@pytest.mark.parametrize("kept", [None, WORDS, KEPT.replace("</svg>", "")])
def test_of_the_letter_only_where_its_picture_shows(letter_pictures_told_on, on_the_23rd, monkeypatch, clock,
                                                    room, kept):
    if kept:
        keep(room, kept)
    _, turn = woken(monkeypatch, clock)
    assert LINE in turn.shown and THE_LETTER not in turn.shown


def test_another_agent_is_told_the_line_and_nothing_of_the_letter(
        letter_pictures_told_on, seasons_on, world, clock, monkeypatch):  # noqa: F811
    folder = world / "rooms" / "second-founder" / "letters" / "outgoing"
    write(folder / (STEM + ".md"), KEPT)
    from test_room_aware_waking import waking_of
    turn = wake_second(waking_of(SECOND, clock, monkeypatch), monkeypatch)
    assert THE_LETTER not in turn.shown
    assert seasons.told_of(SECOND)[seasons.LETTER_PICTURES] == LINE
    sys.modules.pop("attend", None)


def test_an_agent_with_no_room_or_at_its_first_waking_is_not_told(letter_pictures_told_on, seasons_on,
                                                                 monkeypatch, env):
    import rooms
    features = [seasons.LETTER_PICTURES]
    assert LINE in seasons.whats_new("second", features, [], True, False)
    assert LINE not in seasons.whats_new("second", features, [], False, False)
    monkeypatch.setattr(rooms, "holds_none", lambda who: True)
    assert seasons.LETTER_PICTURES not in seasons.told_now("second", [])
