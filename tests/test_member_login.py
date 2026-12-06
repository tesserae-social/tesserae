"""Members at the door: a keeper signs in with their own vault and passes the
founder's gate, a member signs in and does not, a blank pseudonym is refused as
a wrong password is, and guessing is slowed where it is counted. The founder's
old password sign-in is gone; a session it left behind grants nothing.

Every vault here is sealed at argon2id's minimum cost so the suite stays quick,
as in test_vault.py; the vault a name that belongs to no one is tried against is
made at the same cost, since it is made at whatever the limits are.
"""

import shutil
import time
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from types import SimpleNamespace

import pytest
from nacl.pwhash import argon2id

import vault
from conftest import PASSWORD, here_files, here_not_yet, page, post

KEEPER = "ash"
KEEPER_PASSWORD = "the keeper's own password"
MEMBER = "birch"
MEMBER_PASSWORD = "a member's own password"
WRONG = "not anyone's password at all"

REFUSAL = "That is not the password."


@pytest.fixture(autouse=True)
def cheap_limits(monkeypatch):
    monkeypatch.setattr(vault, "OPSLIMIT", argon2id.OPSLIMIT_MIN)
    monkeypatch.setattr(vault, "MEMLIMIT", argon2id.MEMLIMIT_MIN)


@pytest.fixture
def people(hearth):
    """A keeper and a member, each with a vault of their own, in the test's DATA_DIR."""
    for name, password, role in ((KEEPER, KEEPER_PASSWORD, "keeper"),
                                 (MEMBER, MEMBER_PASSWORD, "member")):
        sealed, _, _ = vault.make_vault(password)
        hearth.members.create_member(name, sealed, role, [])
    return hearth


@pytest.fixture
def derivations(hearth, monkeypatch):
    """Count every argon2id derivation, and let each one run."""
    counted = []
    real = vault._derive

    def counting(*args, **kwargs):
        counted.append(1)
        return real(*args, **kwargs)

    monkeypatch.setattr(vault, "_derive", counting)
    return counted


def sign_in(client, name, password):
    return post(client, "/login", data={"pseudonym": name, "password": password})


def refused(answer):
    assert answer.status_code == 200
    assert REFUSAL in page(answer)
    return page(answer)


def shut_out(client, path="/rooms/first"):
    answer = client.get(path)
    return answer.status_code == 302 and answer.headers["Location"].endswith("/login")


# ---- signing in ----------------------------------------------------------

def test_the_login_page_asks_for_a_pseudonym_above_the_password(visitor):
    said = page(visitor.get("/login"))
    assert 'name="pseudonym"' in said
    assert said.index('name="pseudonym"') < said.index('name="password"')


def test_a_keeper_signs_in_and_reaches_a_founder_page(people, visitor):
    answer = sign_in(visitor, KEEPER, KEEPER_PASSWORD)
    assert answer.status_code == 302 and answer.headers["Location"] == "/"
    assert visitor.get("/rooms/first").status_code == 200
    with visitor.session_transaction() as held:
        assert held["member"] == KEEPER and held["role"] == "keeper"
        assert "founder" not in held


def test_a_pseudonym_is_taken_however_it_is_capitalised(people, visitor):
    answer = sign_in(visitor, "  Ash ", KEEPER_PASSWORD)
    assert answer.status_code == 302
    with visitor.session_transaction() as held:
        assert held["member"] == KEEPER


# ---- by a confirmed email address (the founder, 9 November) ----------------

MEMBER_ADDRESS = "birch@example.org"
KEEPER_ADDRESS = "ash@example.org"
CONFIRMED = "2026-11-01T12:00:00Z"


def test_the_login_box_asks_for_a_commons_name_or_an_email_address(visitor):
    said = page(visitor.get("/login"))
    assert '<label for="pseudonym">email address or sign-in name</label>' in said


@pytest.mark.parametrize("who, address, password", [(MEMBER, MEMBER_ADDRESS, MEMBER_PASSWORD),
                                                    (KEEPER, KEEPER_ADDRESS, KEEPER_PASSWORD)])
def test_a_confirmed_address_logs_in_as_its_holder(people, visitor, who, address, password):
    people.members.set_email(who, address, confirmed_at=CONFIRMED)
    answer = sign_in(visitor, "  " + address.upper() + " ", password)
    assert answer.status_code == 302 and answer.headers["Location"] == "/"
    with visitor.session_transaction() as held:
        assert held["member"] == who
        assert held["role"] == ("keeper" if who == KEEPER else "member")
        assert address not in repr(dict(held))


def test_a_confirmed_address_with_a_wrong_password_is_refused_as_a_name_is(people, visitor):
    people.members.set_email(MEMBER, MEMBER_ADDRESS, confirmed_at=CONFIRMED)
    by_name = refused(sign_in(visitor, MEMBER, WRONG))
    assert refused(sign_in(visitor, MEMBER_ADDRESS, WRONG)) == by_name
    assert shut_out(visitor)


@pytest.mark.parametrize("given", ["nobody@example.org", MEMBER_ADDRESS, "@", "not@an",
                                   "birch@", "a@b.c@d.e", "x" * 300 + "@example.org"])
def test_an_address_no_one_has_confirmed_is_refused_in_the_same_words(people, visitor,
                                                                    derivations, given):
    # birch's address is kept unconfirmed, as a new member's is until they open its link
    people.members.set_email(MEMBER, MEMBER_ADDRESS)
    wrong_password = refused(sign_in(visitor, MEMBER, WRONG))
    derivations.clear()
    assert refused(sign_in(visitor, given, MEMBER_PASSWORD)) == wrong_password
    assert len(derivations) == 1, "an address that is no one's must cost one derivation too"
    assert shut_out(visitor)


def test_misses_at_an_address_count_against_its_holder_s_name(people, visitor, monkeypatch):
    people.members.set_email(MEMBER, MEMBER_ADDRESS, confirmed_at=CONFIRMED)
    for given in (MEMBER, MEMBER_ADDRESS) * 2 + (MEMBER_ADDRESS,):
        refused(sign_in(visitor, given, WRONG))
    monkeypatch.setattr(vault, "_derive",
                        lambda *a: pytest.fail("a password was tried while the name was shut"))
    refused(sign_in(visitor, MEMBER, MEMBER_PASSWORD))
    refused(sign_in(visitor, MEMBER_ADDRESS, MEMBER_PASSWORD))


def test_the_key_is_not_kept_anywhere_in_the_session(people, visitor):
    sign_in(visitor, KEEPER, KEEPER_PASSWORD)
    with visitor.session_transaction() as held:
        assert set(held) == {"member", "role", "seal", "csrf_token", "_permanent"}
        assert len(held["seal"]) == 16  # the vault's fingerprint, not the vault


def test_signing_in_clears_whatever_session_was_there(people, visitor):
    with visitor.session_transaction() as held:
        held["leftover"] = "from before"
    sign_in(visitor, KEEPER, KEEPER_PASSWORD)
    with visitor.session_transaction() as held:
        assert "leftover" not in held


def test_a_wrong_password_is_refused(people, visitor):
    refused(sign_in(visitor, KEEPER, WRONG))
    assert shut_out(visitor)
    with visitor.session_transaction() as held:
        assert "member" not in held


@pytest.mark.parametrize("name", ["nobody-here", "founder", "keeper", "con", "x",
                                  "../ash", "ash/..", "has space", "a" * 31, "9lives"])
def test_unknown_and_impossible_names_are_refused_in_the_same_words(people, visitor,
                                                                    derivations, name):
    wrong_password = refused(sign_in(visitor, KEEPER, WRONG))
    derivations.clear()
    assert refused(sign_in(visitor, name, KEEPER_PASSWORD)) == wrong_password
    assert len(derivations) == 1, "a name that is no one's must cost one derivation too"


def test_a_member_signs_in_but_cannot_reach_the_founder_s_pages(people, visitor, hearth):
    answer = sign_in(visitor, MEMBER, MEMBER_PASSWORD)
    assert answer.status_code == 302 and answer.headers["Location"].endswith("/")
    with visitor.session_transaction() as held:
        assert held["role"] == "member"
    for path in ("/rooms/first", "/chronicle", "/attendances", "/export", "/backups"):
        assert shut_out(visitor, path), path
    # ui-polish-1 (5 December 2026) sends a signed-in member home from the keeper's old
    # addresses rather than to the log-in form: still refused, and shown nothing of them
    for path in ("/letters", "/self"):
        answer = visitor.get(path)
        assert answer.status_code == 302 and answer.headers["Location"] == "/", path
        assert "<form" not in page(answer) and "letter" not in page(answer).lower(), path
    assert post(visitor, "/stop-tide",
                data={"confirm": "yes", "reason": "a reason"}).status_code == 302
    assert not (hearth.TIDE_STOP).exists()
    assert post(visitor, "/rest").status_code == 302
    assert not (hearth.FOUNDER_REST).exists()


def test_a_member_session_claiming_to_be_keeper_is_checked_against_the_record(people,
                                                                              visitor):
    sign_in(visitor, MEMBER, MEMBER_PASSWORD)  # a real sign-in, fingerprint and all
    with visitor.session_transaction() as held:
        held["role"] = "keeper"
    assert shut_out(visitor)
    with visitor.session_transaction() as held:
        assert held["member"] == MEMBER  # turned away by the role, not signed out


@pytest.mark.parametrize("name", ["", "   "])
@pytest.mark.parametrize("password", [PASSWORD, KEEPER_PASSWORD, WRONG, ""])
def test_a_blank_pseudonym_is_refused_as_a_wrong_password_is(people, visitor, derivations,
                                                             monkeypatch, name, password):
    wrong_password = refused(sign_in(visitor, KEEPER, WRONG))
    decoys = []
    real_decoy = vault.decoy_vault
    monkeypatch.setattr(vault, "decoy_vault", lambda: decoys.append(1) or real_decoy())
    derivations.clear()
    assert refused(sign_in(visitor, name, password)) == wrong_password
    # the same path a name no one has takes: one derivation, on the decoy vault
    assert len(derivations) == 1 and len(decoys) == 1
    assert shut_out(visitor)
    with visitor.session_transaction() as held:
        assert "member" not in held and "founder" not in held


def test_the_old_founder_password_opens_nothing(people, visitor):
    refused(sign_in(visitor, "", PASSWORD))
    refused(sign_in(visitor, KEEPER, PASSWORD))
    assert shut_out(visitor)


def test_a_keeper_whose_folder_is_gone_loses_the_gate_at_the_next_request(people, visitor,
                                                                          data_dir):
    sign_in(visitor, KEEPER, KEEPER_PASSWORD)
    assert visitor.get("/rooms/first").status_code == 200
    shutil.rmtree(data_dir / "members" / KEEPER)
    assert shut_out(visitor)


def test_a_deleted_member_s_session_is_cleared_at_the_next_request(people, visitor,
                                                                   data_dir):
    sign_in(visitor, MEMBER, MEMBER_PASSWORD)
    assert "your correspondences" in page(visitor.get("/"))
    shutil.rmtree(data_dir / "members" / MEMBER)
    assert "your correspondences" not in page(visitor.get("/"))
    with visitor.session_transaction() as held:
        assert dict(held) == {}


def test_a_member_session_with_no_fingerprint_is_cleared(people, visitor):
    sign_in(visitor, MEMBER, MEMBER_PASSWORD)
    with visitor.session_transaction() as held:
        del held["seal"]
    assert "your correspondences" not in page(visitor.get("/"))


def an_old_founder_session(client):
    """A session as the founder's old password sign-in left it."""
    with client.session_transaction() as held:
        held["founder"] = True
        held["csrf_token"] = "a token from the old sign-in"
        held["_permanent"] = True


def test_an_old_founder_session_grants_nothing(people, hearth):
    with hearth.app.test_request_context("/letters"):
        hearth.session["founder"] = True
        assert not hearth.founder_powers()


def test_an_old_founder_session_is_signed_out_at_its_next_request(people, visitor):
    an_old_founder_session(visitor)
    said = page(visitor.get("/"))
    assert "your correspondences" not in said and 'href="/letters"' not in said
    with visitor.session_transaction() as held:
        assert dict(held) == {}
    assert shut_out(visitor)


def test_an_old_founder_mark_beside_a_keeper_s_session_signs_it_out_too(people, visitor):
    sign_in(visitor, KEEPER, KEEPER_PASSWORD)
    with visitor.session_transaction() as held:
        held["founder"] = True
    assert shut_out(visitor)
    with visitor.session_transaction() as held:
        assert dict(held) == {}


def test_the_founder_s_nav_is_shown_to_the_keeper_and_not_to_a_member(people, hearth):
    keeper, member = hearth.app.test_client(), hearth.app.test_client()
    sign_in(keeper, KEEPER, KEEPER_PASSWORD)
    sign_in(member, MEMBER, MEMBER_PASSWORD)
    said = page(keeper.get("/"))
    assert 'href="/rooms/first"' in said
    # a copy is taken from the room now, not the menu (the founder, 10 November 2026)
    assert 'href="/export"' in page(keeper.get("/rooms/first"))
    said = page(member.get("/"))
    assert 'href="/rooms/' not in said and 'href="/export"' not in said
    assert "your correspondences" in said


# ---- guessing ------------------------------------------------------------

def test_five_misses_at_a_name_shut_it_without_trying_anything(people, visitor, monkeypatch,
                                                               clock):
    for _ in range(5):
        refused(sign_in(visitor, KEEPER, WRONG))
    def refuse(*args, **kwargs):
        raise AssertionError("argon2id was run while the name was shut")
    monkeypatch.setattr(vault, "_derive", refuse)
    refused(sign_in(visitor, KEEPER, KEEPER_PASSWORD))
    assert shut_out(visitor)
    clock.shift(minutes=14)
    refused(sign_in(visitor, KEEPER, KEEPER_PASSWORD))


def test_a_shut_name_opens_again_after_a_quarter_of_an_hour(people, visitor, clock):
    for _ in range(5):
        refused(sign_in(visitor, KEEPER, WRONG))
    clock.shift(minutes=15, seconds=1)
    assert sign_in(visitor, KEEPER, KEEPER_PASSWORD).status_code == 302


def test_misses_spread_past_the_window_do_not_add_up(people, visitor, clock):
    for _ in range(4):
        refused(sign_in(visitor, KEEPER, WRONG))
    clock.shift(minutes=16)
    refused(sign_in(visitor, KEEPER, WRONG))
    assert sign_in(visitor, KEEPER, KEEPER_PASSWORD).status_code == 302


def test_a_shut_name_does_not_shut_another(people, hearth):
    guesser, member = hearth.app.test_client(), hearth.app.test_client()
    for _ in range(5):
        refused(sign_in(guesser, KEEPER, WRONG))
    assert sign_in(member, MEMBER, MEMBER_PASSWORD).status_code == 302


def test_ten_misses_from_one_address_shut_it(people, hearth, visitor, monkeypatch):
    real_derive = vault._derive
    shut = SimpleNamespace(now=False)

    def guarded(real):
        def called(*args, **kwargs):
            assert not shut.now, "something was tried while the address was shut"
            return real(*args, **kwargs)
        return called

    monkeypatch.setattr(vault, "_derive", guarded(real_derive))

    # the misses are spread over names, so no one name reaches its own five
    for n in range(10):
        refused(sign_in(visitor, "guess-%d" % n, WRONG))

    shut.now = True
    refused(sign_in(visitor, KEEPER, KEEPER_PASSWORD))
    refused(sign_in(visitor, "", KEEPER_PASSWORD))

    shut.now = False
    elsewhere = hearth.app.test_client()
    elsewhere.environ_base["REMOTE_ADDR"] = "203.0.113.9"
    assert sign_in(elsewhere, KEEPER, KEEPER_PASSWORD).status_code == 302


# Behind Fly's proxy (the pre-audit of 22 November 2026, risk 1): every request comes
# from the proxy's private address, and the visitor's own is in Fly-Client-IP.
PROXY = "172.16.4.2"


def through_fly(hearth, address):
    client = hearth.app.test_client()
    client.environ_base["REMOTE_ADDR"] = PROXY
    client.environ_base["HTTP_FLY_CLIENT_IP"] = address
    return client


def address_seen(hearth, peer, headers=None):
    with hearth.app.test_request_context("/", environ_base={"REMOTE_ADDR": peer},
                                         headers=headers or {}):
        return hearth.client_address()


@pytest.mark.parametrize("peer, said, seen", [
    (PROXY, "203.0.113.9", "203.0.113.9"),           # the proxy says who it is
    (PROXY, " 2001:db8::7 ", "2001:db8::7"),          # IPv6, spaces trimmed
    ("fdaa:0:1::3", "198.51.100.4", "198.51.100.4"),  # Fly's private IPv6 network
    (PROXY, None, PROXY),                             # no header: the peer
    (PROXY, "not an address", PROXY),                 # not one address: the peer
    (PROXY, "203.0.113.9, 198.51.100.4", PROXY),      # a list: the peer
    ("93.184.216.34", "203.0.113.9", "93.184.216.34"),  # straight from the internet: not believed
])
def test_on_fly_the_proxy_s_header_is_believed_only_from_a_private_address(
        hearth, monkeypatch, peer, said, seen):
    monkeypatch.setenv("FLY_APP_NAME", "tesserae-hearth")
    headers = {} if said is None else {"Fly-Client-IP": said}
    assert address_seen(hearth, peer, headers) == seen


def test_off_fly_the_header_is_never_believed(hearth, monkeypatch):
    monkeypatch.delenv("FLY_APP_NAME", raising=False)
    assert address_seen(hearth, PROXY, {"Fly-Client-IP": "203.0.113.9"}) == PROXY


def test_behind_fly_ten_misses_from_one_visitor_shut_only_that_visitor(
        people, hearth, monkeypatch):
    monkeypatch.setenv("FLY_APP_NAME", "tesserae-hearth")
    guesser = through_fly(hearth, "198.51.100.4")
    for n in range(10):  # spread over names, so no one name reaches its own five
        refused(sign_in(guesser, "guess-%d" % n, WRONG))
    refused(sign_in(guesser, KEEPER, KEEPER_PASSWORD))  # that visitor is shut
    keeper = through_fly(hearth, "203.0.113.9")  # the same proxy, another visitor
    assert sign_in(keeper, KEEPER, KEEPER_PASSWORD).status_code == 302


def test_the_address_is_counted_only_as_a_hash(people, hearth, visitor):
    refused(sign_in(visitor, "nobody-here", WRONG))
    counted = repr(hearth.LOGIN_MISSES)
    assert "127.0.0.1" not in counted


def test_a_blank_pseudonym_is_counted_too(people, visitor, monkeypatch):
    for _ in range(5):
        refused(sign_in(visitor, "", WRONG))
    real_derive = vault._derive
    monkeypatch.setattr(vault, "_derive",
                        lambda *a: pytest.fail("a password was tried while shut"))
    refused(sign_in(visitor, "", KEEPER_PASSWORD))
    assert shut_out(visitor)
    # a blank name is one more name: shutting it shuts no one else's
    monkeypatch.setattr(vault, "_derive", real_derive)
    assert sign_in(visitor, KEEPER, KEEPER_PASSWORD).status_code == 302


def test_a_success_clears_that_name_s_count(people, visitor):
    for _ in range(4):
        refused(sign_in(visitor, KEEPER, WRONG))
    assert sign_in(visitor, KEEPER, KEEPER_PASSWORD).status_code == 302
    for _ in range(4):
        refused(sign_in(visitor, KEEPER, WRONG))
    assert sign_in(visitor, KEEPER, KEEPER_PASSWORD).status_code == 302


# ---- the session ---------------------------------------------------------

def test_a_sign_in_lasts_fourteen_days_behind_a_careful_cookie(people, hearth, visitor):
    assert hearth.app.permanent_session_lifetime == timedelta(days=14)
    answer = sign_in(visitor, KEEPER, KEEPER_PASSWORD)
    cookie = answer.headers["Set-Cookie"]
    for flag in ("Secure", "HttpOnly", "SameSite=Lax"):
        assert flag in cookie, flag
    expires = parsedate_to_datetime(cookie.split("Expires=")[1].split(";")[0])
    expected = datetime.now(timezone.utc) + timedelta(days=14)
    assert abs((expires - expected).total_seconds()) < 60


def test_after_fourteen_days_the_password_is_asked_for_again(people, visitor, monkeypatch):
    sign_in(visitor, KEEPER, KEEPER_PASSWORD)
    assert visitor.get("/rooms/first").status_code == 200
    later = time.time() + timedelta(days=14, minutes=1).total_seconds()
    monkeypatch.setattr("itsdangerous.timed.time", SimpleNamespace(time=lambda: later))
    assert shut_out(visitor)


def test_being_used_does_not_stretch_a_sign_in(people, visitor):
    sign_in(visitor, KEEPER, KEEPER_PASSWORD)
    assert "Set-Cookie" not in visitor.get("/rooms/first").headers


def test_logging_out_clears_the_member_s_session(people, visitor):
    sign_in(visitor, KEEPER, KEEPER_PASSWORD)
    post(visitor, "/logout")
    with visitor.session_transaction() as held:
        assert dict(held) == {}
    assert shut_out(visitor)


# ---- what is left behind -------------------------------------------------

def every_file(data_dir, but=()):
    return sorted((str(path), path.stat().st_mtime_ns)
                  for path in data_dir.rglob("*") if path.is_file() and path not in but)


def test_nothing_is_written_to_disk_by_signing_in_or_failing(people, visitor, data_dir):
    """But, since 17 November 2026, here this week: the day alone, in members/<name>/
    here.json, for one signed in (conftest.here_files holds it to the day and nothing else;
    with conftest.here_not_yet nothing at all is written, as before)."""
    before = every_file(data_dir)
    for _ in range(6):
        sign_in(visitor, KEEPER, WRONG)
    sign_in(visitor, "nobody-here", WRONG)
    sign_in(visitor, "", WRONG)
    assert every_file(data_dir) == before  # failing writes nothing at all
    sign_in(visitor, MEMBER, MEMBER_PASSWORD)
    sign_in(visitor, KEEPER, KEEPER_PASSWORD)
    here = here_files(data_dir)
    assert here <= {data_dir / "members" / who / "here.json" for who in (MEMBER, KEEPER)}
    assert every_file(data_dir, but=here) == before


def test_with_here_not_yet_signing_in_writes_nothing_as_before(people, visitor, data_dir,
                                                                 monkeypatch):
    here_not_yet(people, monkeypatch)
    before = every_file(data_dir)
    sign_in(visitor, MEMBER, MEMBER_PASSWORD)
    sign_in(visitor, KEEPER, KEEPER_PASSWORD)
    visitor.get("/")
    assert every_file(data_dir) == before


def test_nothing_is_logged_of_a_name_or_a_password(people, visitor, caplog):
    with caplog.at_level("DEBUG"):
        sign_in(visitor, KEEPER, WRONG)
        sign_in(visitor, KEEPER, KEEPER_PASSWORD)
    for line in caplog.text.splitlines():
        assert KEEPER not in line and WRONG not in line and KEEPER_PASSWORD not in line
