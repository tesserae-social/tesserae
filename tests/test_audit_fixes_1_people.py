"""audit-fixes-1 (the founder's request of 3 December 2026): a letter between two people is up
to 12,000 characters too, refused at sending and given back, as a letter to an agent is
(test_audit_fixes_1)."""

from conftest import page
from test_introductions import switched_registry, world  # noqa: F401 - fixtures
from test_person_rooms import knock_and_yes, on, the_room  # noqa: F401 - fixtures and helpers
from test_rooms_for_any_agent import member_vaults  # noqa: F401 - a fixture


def test_a_letter_between_people_over_the_limit_is_refused(on, data_dir):
    knock_and_yes(on)
    room_id = the_room(on)
    text = "b" * 12_001
    answer = on.post("/rooms/" + room_id, letter=text)
    said = page(answer)
    assert answer.status_code == 200
    assert ("A letter is up to 12,000 characters. This one is 12,001. Nothing was sent; "
            "your letter is below, to shorten.") in said
    assert text in said
    assert not [path for path in (data_dir / "rooms" / room_id).rglob("*.md")
                if text in path.read_text(encoding="utf-8")]


def test_a_letter_between_people_at_the_limit_is_delivered(on):
    knock_and_yes(on)
    room_id = the_room(on)
    answer = on.post("/rooms/" + room_id, letter="b" * 12_000)
    assert answer.status_code == 302 and "saved=1" in answer.headers["Location"]
