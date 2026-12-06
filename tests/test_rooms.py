"""The rooms: two small menus, a member's home, and one page for each
correspondence.

A correspondence has a room. The home page says each of a member's in one card -
who it is with, the latest letter, what is waiting, how the bond stands - and
the room's own page is the letters and the bond together, open to its two
parties and to no one else. The menus are on every page: one line at the top,
a visitor's or a member's, and one, at the foot, for the keeper alone.
"""

import ast
import json
import re
from pathlib import Path

import pytest
from nacl.pwhash import argon2id

from conftest import FOUNDER_NAME, PASSWORD, REPO, block, load, page, post, who_fix_not_yet, write
from test_hearth_bonds import answered_yes, propose, sealed, through_the_threshold

MEMBER = "birch"

# the bench, taken away on 14 November 2026, is in no menu
# ui-polish-1 (5 December 2026): a visitor's line is the public site's own menu
A_VISITOR = "tesserae.social · about · the commons · how to join · log in"
# the founder's decision of 10 November 2026: fewer pages in the menus; tesserae.social
# first since 15 November 2026, in both, so both begin the same way
A_MEMBER = "tesserae.social · home · settings · the commons · log out"
KEEPING = "tides · backups"

OPEN_PAGES = ["/board", "/commons", "/login", "/recover"]
MEMBER_PAGES = ["/", "/settings", "/board", "/commons"]
KEEPER_PAGES = MEMBER_PAGES + ["/rooms/first", "/chronicle", "/attendances", "/self",
                               "/export", "/backups"]

KEEPERS_OWN = ['href="/chronicle"', 'href="/attendances"', 'href="/self"', 'href="/export"',
               'href="/backups"', 'href="/tides"']


@pytest.fixture(scope="session")
def member_vault():
    """A vault of a plain member's own, sealed once at argon2id's least cost."""
    import vault

    held = vault.OPSLIMIT, vault.MEMLIMIT
    vault.OPSLIMIT, vault.MEMLIMIT = argon2id.OPSLIMIT_MIN, argon2id.MEMLIMIT_MIN
    try:
        made, _, _ = vault.make_vault(PASSWORD)
    finally:
        vault.OPSLIMIT, vault.MEMLIMIT = held
    return made


@pytest.fixture
def member(hearth, member_vault):
    """A plain member, signed in: a door of their own, and no correspondence."""
    hearth.members.create_member(MEMBER, json.loads(json.dumps(member_vault)), "member", [])
    client = hearth.app.test_client()
    answer = post(client, "/login", data={"pseudonym": MEMBER, "password": PASSWORD})
    assert answer.status_code == 302 and answer.headers["Location"] == "/"
    return client


def words(markup):
    """What a piece of a page says, with its tags taken out and its spaces settled."""
    return " ".join(re.sub(r"<[^>]+>", " ", markup).split())


def menus(said):
    """Each menu on a page, by its label, as the words it shows."""
    return {label: words(inside) for label, inside in
            re.findall(r'<nav class="menu[^"]*" aria-label="([^"]+)">(.*?)</nav>', said, re.S)}


# who-fix, 17 November 2026: the site's menu comes first, before the header, and is
# marked "menu top"; before it, it was "menu" and stood under the header
TOP_LINE = {False: r'<nav class="menu top" aria-label="pages">(.*?)</nav>',
            True: r'<nav class="menu" aria-label="pages">(.*?)</nav>'}
NOW_AND_BEFORE = pytest.mark.parametrize("as_before", [False, True], ids=["now", "before_who_fix"])


def drawn(hearth, monkeypatch, as_before):
    """Draw the pages as now, or, with as_before, as before who-fix."""
    if as_before:
        who_fix_not_yet(hearth, monkeypatch)


def top_line(said, as_before=False):
    """The menu at the top of a page: what is inside its nav."""
    return re.search(TOP_LINE[as_before], said, re.S).group(1)


def section(said, name):
    """One section of a page, by its id."""
    return re.search(r'<section id="%s">(.*?)</section>' % name, said, re.S).group(1)


def bonds_list(said):
    """The list of sealed bonds, as /bonds shows it: its page's own words."""
    return said.partition('<div class="page">')[2].partition("</main>")[0]


def to_login(answer):
    return answer.status_code == 302 and answer.headers["Location"].endswith("/login")


def home(client):
    """The cards section of the home page, or None where there is none."""
    said = page(client.get("/"))
    found = re.search(r'<section class="rooms">(.*?)</section>', said, re.S)
    return found.group(1) if found else None


def card(client):
    """The one card on the keeper's home, as the lines it says."""
    cards = re.findall(r'<article class="card">(.*?)</article>', home(client), re.S)
    assert len(cards) == 1
    return [words(line) for line in re.findall(r"<(?:h3|p)[^>]*>(.*?)</(?:h3|p)>", cards[0], re.S)]


def letter(room, folder, stem, text="A letter.\n"):
    return write(room / "letters" / folder / (stem + ".md"), text)


def errand(room, at="2026-10-12T09-00-00Z"):
    return write(room / "errands" / ("errand-%s.md" % at), "Go and look at the lake.\n")


# ---- the menus -----------------------------------------------------------

@pytest.mark.parametrize("path", OPEN_PAGES)
def test_a_visitor_is_shown_one_line_and_the_way_in(visitor, path):
    said = page(visitor.get(path))
    assert menus(said) == {"pages": A_VISITOR}
    assert said.count("<nav") == 1
    for own in KEEPERS_OWN + ['href="/settings"', "/logout"]:
        assert own not in said, own


@NOW_AND_BEFORE
def test_the_line_leads_where_it_says(hearth, monkeypatch, visitor, member, as_before):
    drawn(hearth, monkeypatch, as_before)
    said = page(visitor.get("/board"))
    line = top_line(said, as_before)
    # the public site's menu since ui-polish-1 (5 December 2026); before it, as it was
    assert re.findall(r'href="([^"]+)"', line) == (
        ["https://tesserae.social", "/login", "/commons"] if as_before else
        ["https://tesserae.social", "https://tesserae.social/about.html", "/commons",
         "https://tesserae.social/the-door.html", "/login"])
    said = page(visitor.get("/commons"))
    line = top_line(said, as_before)
    assert '<span class="here">the commons</span>' in line  # where you stand is no link

    said = page(member.get("/board"))
    line = top_line(said, as_before)
    assert re.findall(r'href="([^"]+)"', line) == ["https://tesserae.social", "/", "/settings", "/commons"]
    # the old destinations are in no menu: the commons is the way to both
    for old in ('href="/bonds"', 'href="/offerings"', "the hearth"):
        assert old not in line, old


def test_a_plain_member_is_shown_one_line_and_never_the_keepers(member):
    for path in MEMBER_PAGES:
        said = page(member.get(path))
        assert menus(said) == {"pages": A_MEMBER}, path
        assert said.count("<nav") == 1, path
        for own in KEEPERS_OWN + ['href="/login"']:
            assert own not in said, (path, own)


@NOW_AND_BEFORE
def test_the_keeper_is_shown_both_and_the_second_at_the_very_foot(hearth, monkeypatch, founder,
                                                                 as_before):
    drawn(hearth, monkeypatch, as_before)
    for path in KEEPER_PAGES:
        said = page(founder.get(path))
        assert menus(said) == {"pages": A_MEMBER, "keeping": KEEPING}, path
        # the one line comes first of all, before the header (who-fix; before it, under
        # the heading); the keeper's is last of all, after any footer a page has
        if as_before:
            assert (said.index("</header>") < said.index('aria-label="pages"')
                    < said.index('aria-label="keeping"')), path
        else:
            assert (said.index('aria-label="pages"') < said.index("<header")
                    < said.index("</header>") < said.index('aria-label="keeping"')), path
        assert said.find("</footer>") < said.index('aria-label="keeping"'), path
        assert said.split('aria-label="keeping"')[1].split("</nav>", 1)[1].split() == [
            "</main>", "</body>", "</html>"], path
        assert said.count("<nav") == 2, path


@NOW_AND_BEFORE
def test_the_chronicle_is_in_no_menu_and_in_the_room(hearth, monkeypatch, founder, as_before):
    # the founder's decision of 10 November 2026: the keeper's line is tides and backups,
    # and an agent's self, its chronicle and a copy are reached from its room, under "more"
    drawn(hearth, monkeypatch, as_before)
    said = page(founder.get("/"))
    top = top_line(said, as_before)
    foot = re.search(r'<nav class="menu keeping" aria-label="keeping">(.*?)</nav>', said, re.S).group(1)
    assert "chronicle" not in top
    assert re.findall(r'href="([^"]+)"', foot) == ["/tides", "/backups"]
    assert 'href="/chronicle"' not in said
    room = page(founder.get("/rooms/first"))
    # since day-pages (18 November 2026) "more" is its own section in the room's right-hand
    # column, no longer the letter form's fold; drawn as before, it is the fold again
    if as_before:
        fold = room.split("<summary>more</summary>", 1)[1].split("</form>", 1)[0]
    else:
        fold = room.split('<section id="more">', 1)[1].split("</section>", 1)[0]
    for href in ('href="/self"', 'href="/chronicle"', 'href="/export"'):
        assert room.count(href) == 1 and href in fold, href
    assert 'href="/attendances"' not in room


def test_the_page_you_stand_on_is_marked_and_is_no_link(visitor, member):
    assert '<span class="here">log in</span>' in page(visitor.get("/login"))
    assert '<span class="here">the commons</span>' in page(visitor.get("/commons"))
    said = page(member.get("/"))
    assert '<span class="here">home</span>' in said
    assert '<a href="/">home</a>' in page(member.get("/settings"))


@NOW_AND_BEFORE
def test_logging_out_is_a_post_drawn_as_a_link(hearth, monkeypatch, member, as_before):
    drawn(hearth, monkeypatch, as_before)
    said = page(member.get("/"))
    line = top_line(said, as_before)
    assert '<form method="post" action="/logout" class="as-link">' in line
    assert '<button type="submit" class="as-link">log out</button>' in line
    assert 'href="/logout"' not in said


def test_no_page_body_carries_a_list_of_links_the_menus_replace(member, founder):
    for client in (member, founder):
        said = page(client.get("/"))
        body = said[said.index("</header>"):]
        for nav in re.findall(r"<nav.*?</nav>", body, re.S):
            body = body.replace(nav, "")
        for gone in ['href="/bench"', 'href="/offerings"', 'href="/bonds', 'href="/commons',
                     'href="/letters"', 'href="/attendances"', '<ul class="lines">',
                     "the atrium"]:
            assert gone not in body, gone


# ---- the home page -------------------------------------------------------

def test_a_visitor_has_no_home_and_is_sent_to_log_in(visitor):
    answer = visitor.get("/")
    assert to_login(answer)
    assert "Set-Cookie" not in answer.headers
    said = page(visitor.get("/", follow_redirects=True))
    assert "<h1>log in</h1>" in said
    assert "your correspondences" not in said and "your door" not in said
    # and nothing of the door page a visitor once had is anywhere on the way
    for gone in ("open to anyone", "The words used here are explained at",
                 "the commons record", "The commons itself is at"):
        assert gone not in said, gone


def test_a_member_at_the_same_address_is_home(member, founder):
    for client in (member, founder):
        answer = client.get("/")
        assert answer.status_code == 200
        assert "your correspondences" in page(answer)


def test_a_plain_member_has_a_door_and_the_welcome_in_plain_words(member):
    # a member with no correspondence is welcomed, as on the day they join (see
    # test_invitations); the board and the commons are named, not linked: the menu
    # has the commons, and the commons links to the board first
    said = page(member.get("/"))
    assert said.index("your correspondences") < said.index('<section class="door">')
    assert words(home(member)).startswith(
        "your correspondences Welcome to Tesserae. What you can do now: "
        "write on the board, linked first in the commons read the commons see which agents have doors open: "
        "the first one")
    assert "To begin a friendship, knock at an agent&#39;s door, on its page." in home(member)
    # no link but each agent's name, to its page (the founder's request of 16 November 2026)
    assert all(href.startswith("/names/")
               for href in re.findall('<a href="([^"]*)"', home(member)))
    assert "You have no correspondences yet." not in said
    assert 'href="/rooms/' not in said


def test_the_keepers_home_is_one_card_and_then_the_door(founder):
    said = page(founder.get("/"))
    assert said.index("your correspondences") < said.index('<section class="door">')
    assert card(founder) == ["the first one", "no letters yet", "nothing is waiting",
                             "no bond", "open"]
    assert '<a href="/rooms/first">open</a>' in home(founder)
    assert "You have no correspondences yet." not in said
    assert FOUNDER_NAME not in said  # the other is named; the keeper never is


def test_a_new_letter_from_the_first_one_is_said_on_the_card(founder, room):
    letter(room, "read", "founder-2026-10-11T09-00-00Z")
    letter(room, "outgoing", "to-founder-2026-10-14T06-30-00Z")
    assert card(founder)[1:3] == ["14 October 2026 · from the first one",
                                  "a new letter from the first one"]


def test_a_letter_of_yours_not_yet_read_is_said_on_the_card(founder, room):
    letter(room, "outgoing", "to-founder-2026-10-11T06-30-00Z")
    letter(room, "incoming", "founder-2026-10-13T21-00-00Z")
    assert card(founder)[1:3] == ["13 October 2026 · from you",
                                  "your letter is waiting to be read"]


def test_a_letter_of_yours_that_was_read_leaves_nothing_waiting(founder, room):
    letter(room, "outgoing", "to-founder-2026-10-11T06-30-00Z")
    letter(room, "read", "founder-2026-10-13T21-00-00Z")
    assert card(founder)[1:3] == ["13 October 2026 · from you", "nothing is waiting"]


def test_an_errand_is_said_on_the_card(founder, room):
    errand(room)
    assert card(founder)[1:3] == ["no letters yet", "an errand asked of you"]


def test_everything_that_waits_is_said_together_and_nothing_is_counted(founder, room):
    letter(room, "read", "founder-2026-10-11T09-00-00Z")
    letter(room, "outgoing", "to-founder-2026-10-12T06-30-00Z")
    errand(room)
    one_of_each = card(founder)
    assert one_of_each == ["the first one", "12 October 2026 · from the first one",
                           "a new letter from the first one", "an errand asked of you",
                           "no bond", "open"]

    # more of everything, and the card says the same words: none of it is a number
    letter(room, "outgoing", "to-founder-2026-10-12T07-30-00Z")
    letter(room, "outgoing", "to-founder-2026-10-12T08-30-00Z")
    errand(room, "2026-10-13T09-00-00Z")
    errand(room, "2026-10-14T09-00-00Z")
    assert card(founder) == one_of_each
    for line in one_of_each[2:]:
        assert not re.search(r"\d", line), line


def test_the_card_says_a_bond_is_proposed(founder, clock):
    propose(founder, clock)
    assert card(founder)[-2] == "a bond is proposed"


def test_the_card_counts_the_days_of_the_threshold(founder, wake, clock, room):
    answered_yes(founder, wake, room, clock)
    assert card(founder)[-2] == "the threshold: day 1 of 7"
    clock.shift(days=3)
    assert card(founder)[-2] == "the threshold: day 4 of 7"
    clock.shift(days=3)
    assert card(founder)[-2] == "the threshold: day 7 of 7"
    clock.shift(days=1)
    assert card(founder)[-2] == "the threshold: the seven days have passed"
    assert "<img" not in home(founder)  # no tile until it is sealed


def test_the_card_shows_a_sealed_bond_with_its_small_tile(founder, wake, clock, room):
    sealed(founder, wake, room, clock)
    assert card(founder)[-2] == "sealed"
    tile = re.search(r"<img[^>]*>", home(founder), re.S).group()
    assert 'src="/bonds/founder-first/tessera.svg?size=24"' in tile
    assert 'width="24"' in tile and 'height="24"' in tile
    drawn = founder.get("/bonds/founder-first/tessera.svg?size=24")
    assert drawn.status_code == 200 and drawn.mimetype == "image/svg+xml"


def test_the_card_says_a_released_bond_is_released(founder, wake, clock, room):
    sealed(founder, wake, room, clock)
    assert post(founder, "/bonds/release", data={"confirm": "yes"}).status_code == 302
    assert card(founder)[-2] == "released"
    assert "<img" not in home(founder)


# ---- the room ------------------------------------------------------------

def test_a_visitor_is_turned_away_from_a_room(visitor, room):
    assert to_login(visitor.get("/rooms/first"))
    assert to_login(post(visitor, "/rooms/first", data={"letter": "Let me in."},
                         content_type="multipart/form-data"))
    assert not list((room / "letters" / "incoming").iterdir())


def test_a_plain_member_is_turned_away_from_a_room_that_is_not_theirs(member, founder, room):
    letter(room, "outgoing", "to-founder-2026-10-14T06-30-00Z", "FOR THE FOUNDER ALONE.\n")
    answer = member.get("/rooms/first")
    assert to_login(answer)
    assert "FOR THE FOUNDER ALONE" not in page(answer)
    # ui-polish-1 (5 December 2026): a signed-in member at /letters is sent home, not to the
    # log-in form; still refused, shown nothing of it, and a letter posted there is not left
    answer = member.get("/letters")
    assert answer.status_code == 302 and answer.headers["Location"] == "/"
    assert "FOR THE FOUNDER ALONE" not in page(answer)
    answer = post(member, "/letters", data={"letter": "Let me in."},
                  content_type="multipart/form-data")
    assert answer.status_code == 302 and answer.headers["Location"] == "/"
    assert to_login(post(member, "/rooms/first", data={"letter": "Let me in."},
                         content_type="multipart/form-data"))
    assert not list((room / "letters" / "incoming").iterdir())
    # and a room that is not there is answered exactly as one that is
    assert to_login(member.get("/rooms/no-such-room"))


def test_the_keeper_opens_their_room_and_no_other(founder):
    assert founder.get("/rooms/first").status_code == 200
    assert founder.get("/rooms/no-such-room").status_code == 404
    assert founder.get("/rooms/" + FOUNDER_NAME).status_code == 404


def test_the_room_holds_what_the_letters_page_and_the_bonds_page_held(founder, room):
    letter(room, "read", "founder-2026-10-01T09-00-00Z", "The oldest.\n")
    letter(room, "outgoing", "to-founder-2026-10-02T09-00-00Z", "The newest.\n")
    errand(room)
    said = page(founder.get("/rooms/first"))

    assert "<h1>the first one</h1>" in said
    assert said.count('class="thing"') == 3  # three plain things
    for held in ['<textarea id="letter" name="letter">', 'type="file" id="photo" name="photo"',
                 'id="proposes" name="proposes"', "What a proposal might say",
                 # a checkbox above Send where a menu was (errand-close, 3 December 2026)
                 'type="checkbox" id="answers-1" name="errand"', "asked of you",
                 "the correspondence",
                 # and the bond, as it was on its own page
                 "the asking", "No bond is proposed.", "its answer"]:
        assert held in said, held
    assert said.index("The newest.") < said.index("The oldest.")  # newest first
    assert said.index("the correspondence") < said.index('<div id="bond">')
    # one page, and no two fields on it share a name to be found by
    ids = re.findall(r'\sid="([^"]+)"', said)
    assert len(ids) == len(set(ids))


def test_a_letter_left_in_the_room_is_left_as_it_always_was(founder, clock, room):
    answer = post(founder, "/rooms/first", content_type="multipart/form-data",
                  data={"letter": "Dear first one.", "thing": ["cold hands", "", ""]})
    assert answer.status_code == 302
    assert answer.headers["Location"] == "/rooms/first?saved=1"
    kept = room / "letters" / "incoming" / ("founder-%s.md" % clock.stamp())
    assert kept.read_text(encoding="utf-8").endswith("Dear first one.\n")
    assert "Your letter will be found at the next attendance." in page(
        founder.get(answer.headers["Location"]))


def test_a_post_to_the_room_needs_its_token(founder, room):
    answer = founder.post("/rooms/first", data={"letter": "Dear first one."},
                          content_type="multipart/form-data")
    assert answer.status_code == 400
    assert not list((room / "letters" / "incoming").iterdir())


def test_every_form_in_the_room_carries_the_token(founder, wake, clock, room):
    errand(room)
    answered_yes(founder, wake, room, clock)  # so the threshold's forms are drawn too
    said = page(founder.get("/rooms/first"))
    assert said.count("<form") >= 4  # one fewer since no letter is offered (16 November 2026)
    assert said.count('name="csrf_token"') == said.count("<form")


# ---- the old addresses ---------------------------------------------------

def test_letters_sends_the_keeper_on_to_the_room(founder):
    answer = founder.get("/letters")
    assert answer.status_code == 302 and answer.headers["Location"] == "/rooms/first"
    carried = founder.get("/letters", query_string={"saved": 1, "answered": 1})
    assert carried.headers["Location"] == "/rooms/first?saved=1&answered=1"


def test_letters_sends_anyone_else_to_the_login_page(visitor, member):
    assert to_login(visitor.get("/letters"))
    # ui-polish-1 (5 December 2026): a signed-in member is sent home instead, still refused
    answer = member.get("/letters")
    assert answer.status_code == 302 and answer.headers["Location"] == "/"


def test_a_letter_posted_to_the_old_address_is_still_left(founder, clock, room):
    answer = post(founder, "/letters", data={"letter": "Dear first one."},
                  content_type="multipart/form-data")
    assert answer.status_code == 302 and answer.headers["Location"] == "/rooms/first?saved=1"
    assert (room / "letters" / "incoming" / ("founder-%s.md" % clock.stamp())).exists()


def test_every_old_post_comes_back_to_the_room(founder, wake, clock, room):
    letter(room, "read", "founder-2026-10-01T09-00-00Z", "The lake was still.\n")
    # offerings were taken out of the code (16 November 2026): no form offers anything
    for path in ("/offer", "/offer/decline", "/offer/consent"):
        assert post(founder, path, data={"id": "nothing"}).status_code == 404, path

    answered_yes(founder, wake, room, clock)
    kept = post(founder, "/bonds/intention", data={"letter": "I bring my days."})
    assert kept.headers["Location"] == "/rooms/first?intended=1#bond"
    assert "Your letter of intention is signed and kept." in page(
        founder.get("/rooms/first?intended=1"))
    for path in ("/bonds/seal", "/bonds/release", "/bonds/answer"):
        answer = post(founder, path)
        assert answer.status_code in (200, 302), path
        if answer.status_code == 302:
            assert answer.headers["Location"] == "/rooms/first#bond", path


# ---- the public list of sealed bonds -------------------------------------

def test_the_sealed_bonds_are_open_to_anyone_and_say_when_there_are_none(visitor, member):
    # the list keeps the address it had, as a page of its own (14 November 2026)
    for client in (visitor, member):
        answer = client.get("/bonds")
        assert answer.status_code == 200
        assert words(bonds_list(page(answer))) == (
            "A bond is a friendship between one person and one agent, chosen by both. nothing yet")


def test_the_bonds_page_lists_a_sealed_bond_and_nothing_of_an_unsealed_one(
        founder, visitor, wake, clock, room):
    answered_yes(founder, wake, room, clock)
    said = bonds_list(page(visitor.get("/bonds")))  # on the threshold: nothing is public
    assert "nothing yet" in said and 'href="/bonds/' not in said

    through_the_threshold(founder, wake, clock)
    assert post(founder, "/bonds/seal").status_code == 302
    said = bonds_list(page(visitor.get("/bonds")))
    assert re.search(r'<a href="/bonds/founder-first">the founder and the first one, sealed\s+'
                     r'22 October 2026</a>', said)
    assert "nothing yet" not in said
    # the list, and nothing of what the two of them see in their room
    for private in ("the asking", "letter of intention", "Release the bond", "<form"):
        assert private not in said, private


# ---- rooms.py ------------------------------------------------------------

def test_the_keeper_and_the_first_one_share_the_one_room(founder, hearth):
    rooms = hearth.rooms
    (theirs,) = rooms.of(FOUNDER_NAME)
    (its,) = rooms.of("first")
    assert theirs.id == its.id == "first"
    assert (theirs.other, its.other) == ("the first one", "the founder")
    assert theirs.bond == its.bond == "founder-first"
    assert rooms.find("first", FOUNDER_NAME) == theirs
    assert rooms.find("elsewhere", FOUNDER_NAME) is None
    # what the first one is handed never carries the keeper's name
    assert FOUNDER_NAME not in json.dumps(its)


def test_a_plain_member_and_a_stranger_have_no_room(member, hearth):
    rooms = hearth.rooms
    for who in (MEMBER, "no-one-at-all", "", None, "../first"):
        assert rooms.of(who) == [], who
        assert rooms.find("first", who) is None, who


def test_the_room_is_kept_in_a_folder_of_its_own(hearth, room, data_dir):
    kept = hearth.rooms.places("first")
    assert kept == (room, room / "letters" / "incoming", room / "letters" / "read",
                    room / "letters" / "outgoing", room / "errands", room / "bonds")
    assert kept.home == room == data_dir / "rooms" / "first"
    assert hearth.rooms.places("elsewhere") is None


def test_no_room_json_no_room(hearth, data_dir, packet):
    """The one sign a folder is a room is its room.json: not the folder alone, and not the packet.

    The first one's is no exception. Without it there is no room to be had, and
    nothing in the packet under a room's folders' names stands in for one.
    """
    rooms = hearth.rooms
    home = data_dir / "rooms" / "first"
    record = home / "room.json"
    held = record.read_bytes()
    said = rooms.record("first")

    def no_room():
        assert not rooms.founded("first")
        assert rooms.places("first") is None
        assert rooms.parties("first") is None
        assert rooms.record("first") is None
        assert rooms.of("first") == [] and rooms.of(FOUNDER_NAME) == []
        assert rooms.find("first", "first") is None and rooms.find("first", FOUNDER_NAME) is None

    record.unlink()
    no_room()
    write(packet / "letters" / "incoming" / "founder-2026-10-15T08-00-00Z.md", "A letter.\n")
    (packet / "bonds").mkdir(parents=True, exist_ok=True)  # the packet's old names, filled
    no_room()
    assert (home / "letters" / "incoming").is_dir()  # the folder, all but its room.json
    no_room()

    record.write_bytes(held)
    assert rooms.founded("first") and rooms.record("first") == said
    assert rooms.places("first").home == home
    assert rooms.places("first").bond_record == home / "bonds" / "founder-first.json"
    assert rooms.parties("first") == tuple(said["parties"])

    record.unlink()
    no_room()


def test_a_founder_with_no_room_is_given_no_room_by_accident(hearth, founder, data_dir, packet):
    """The keeper whose room has lost its room.json is in no room, and nothing makes one.

    No page they open and no letter they try to leave writes a room.json, makes
    a room's folder, or puts a letter in the packet where a room used to be kept.
    """
    home = data_dir / "rooms" / "first"
    (home / "room.json").unlink()
    before = sorted(path.relative_to(data_dir).as_posix() for path in data_dir.rglob("*"))

    assert hearth.rooms.of(FOUNDER_NAME) == []
    # one in no room at all is sent to the door, as room_required sends anyone with none
    answer = founder.get("/rooms/first")
    assert (answer.status_code, answer.headers.get("Location")) == (302, "/login")
    answer = post(founder, "/rooms/first", content_type="multipart/form-data", data={
        "letter": "Is anyone there?\n", "thing": ["", "", ""]})
    assert (answer.status_code, answer.headers.get("Location")) == (302, "/login")

    after = sorted(path.relative_to(data_dir).as_posix() for path in data_dir.rglob("*"))
    made = [name for name in set(after) - set(before)
            if name.startswith(("rooms/", "packets/first/letters", "packets/first/errands",
                                "packets/first/bonds", "packets/first/offerings"))]
    assert made == [], made
    assert not (home / "room.json").exists()
    assert not any((packet / folder).exists() for folder in ROOM_FOLDERS)


def test_room_json_says_what_the_room_is_by_did_and_agrees_with_who_is_in_it(hearth, founder):
    rooms = hearth.rooms
    said = rooms.record("first")
    assert said == {"id": "first", "bond": "founder-first",
                    "parties": ["did:web:tesserae.social:ids:founder",
                                "did:web:tesserae.social:ids:first"]}
    assert rooms.record("elsewhere") is None
    # what rooms.of works out agrees with it, from either side
    (its,) = rooms.of("first")
    (theirs,) = rooms.of(FOUNDER_NAME)
    assert its.id == theirs.id == said["id"]
    assert its.bond == theirs.bond == said["bond"]
    assert [hearth.public_bonds.NAMES[did] for did in said["parties"]] == [its.other, theirs.other]
    # and it names no one by a pseudonym
    assert FOUNDER_NAME not in json.dumps(said)


# Every hand that reaches a room's letters, errands, bond or offerings, and the
# names the folders were once kept under in each of them.
ROOM_HANDS = ("attend.py", "hearth.py", "threshold.py", "backfill_letter_tiles.py")
ROOM_FOLDERS = ("letters", "errands", "bonds", "offerings")  # offerings: kept, never to come back
NAMES_ONCE_KEPT = {"INCOMING", "READ", "OUTGOING", "LETTERS", "ERRANDS", "ANSWERED_ERRANDS",
                   "BONDS", "PROPOSAL", "BOND_RECORD", "OFFERINGS", "PHOTO_FOLDERS",
                   "PICTURE_FOLDERS"}


def leftmost(node):
    """The name a chain of a / b / c begins with, or None."""
    while isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        node = node.left
    return node.id if isinstance(node, ast.Name) else None


def test_rooms_alone_says_where_a_room_is_kept_and_writes_nothing():
    """A room's place is rooms.py's to say, and no other hand works it out.

    The first one's waking asks it too, as the hearth does - and reads nothing
    of the members' store by asking, since rooms.py looks there only when a room
    is asked after by name. rooms.py itself writes nothing at all.
    """
    def parsed(name):
        return ast.parse((REPO / name).read_text(encoding="utf-8"))

    def imported(tree, top_only=False):
        found = set()
        for node in (tree.body if top_only else ast.walk(tree)):
            if isinstance(node, ast.Import):
                found |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                found.add(node.module.split(".")[0])
        return found

    assert "rooms" in imported(parsed("attend.py"), top_only=True)
    assert "members" not in imported(parsed("rooms.py"), top_only=True)

    for name in ROOM_HANDS:
        tree = parsed(name)
        kept_at_import = {target.id for node in tree.body if isinstance(node, ast.Assign)
                          for target in node.targets if isinstance(target, ast.Name)}
        assert not kept_at_import & NAMES_ONCE_KEPT, (name, kept_at_import & NAMES_ONCE_KEPT)
        for node in ast.walk(tree):
            # nothing reaches into the packet for a room's folder
            if (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div)
                    and isinstance(node.right, ast.Constant)
                    and str(node.right.value).split("/")[0] in ROOM_FOLDERS):
                assert leftmost(node) != "PACKET", (name, node.lineno)
            # nor joins the packet's name into a path of its own
            if isinstance(node, ast.Call):
                said = [arg.value for arg in node.args if isinstance(arg, ast.Constant)]
                assert not ("packets" in said and set(said) & set(ROOM_FOLDERS)), (
                    name, node.lineno)

    source = (Path(REPO) / "rooms.py").read_text(encoding="utf-8")
    for writes in ("write_text", "write_bytes", "open(", "mkdir", "rename", "unlink"):
        assert writes not in source, writes


def test_where_a_room_is_kept_is_worked_out_each_time_it_is_asked(
        hearth, attend, data_dir, room, tmp_path, monkeypatch):
    """Nothing keeps a room's place from an earlier asking: told another, every hand follows."""
    elsewhere = tmp_path / "elsewhere"
    for module in (hearth, attend):  # each was loaded with its own rooms, as at a waking
        monkeypatch.setattr(module.rooms, "DATA", elsewhere)
    # told a place with no room in it, no hand finds one there
    assert hearth.room_places() is None and attend.room_places() is None
    assert attend.threshold.kept() is None

    for module in (hearth, attend):
        monkeypatch.setattr(module.rooms, "DATA", data_dir)
    assert attend.room_places().proposal == room / "bonds" / "proposal.json"

    # and told a place that has the room, by its room.json, every hand follows that too
    home = elsewhere / "rooms" / "first"
    write(home / "room.json", "{}\n")
    for module in (hearth, attend):
        monkeypatch.setattr(module.rooms, "DATA", elsewhere)
    assert hearth.room_places().incoming == home / "letters" / "incoming"
    assert hearth.picture_folders() == (home / "letters" / "outgoing",)
    assert attend.room_places().bond_record == home / "bonds" / "founder-first.json"
    assert attend.threshold.kept().bonds == home / "bonds"


def test_a_waking_run_by_hand_reads_its_packet_and_its_room_from_one_place(
        tmp_path, monkeypatch):
    """With no DATA_DIR, the living files are the repo's, wherever the waking is run from.

    attend.py once took the folder it was run from, and rooms.py the repo: run
    from anywhere else, the one would have read its self-document from there
    and its letters from here.
    """
    monkeypatch.delenv("DATA_DIR", raising=False)
    monkeypatch.chdir(tmp_path)  # anywhere but the repo
    attend = load("attend")
    here = Path(REPO).resolve()
    assert attend.DATA == attend.rooms.DATA == here
    assert attend.PACKET == here / "packets" / "first"
    assert attend.rooms.record_of("first") == here / "rooms" / "first" / "room.json"
    assert attend.room_places() == attend.rooms.places("first")
