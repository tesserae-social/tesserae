"""The keeper's queue of weekly questions on /tides (keeper-questions, the founder's
request of 2 December 2026): several at once, in order, each with the week it is for or
none, screened as a member's proposal is, and changed or taken back until its week begins.
Members' proposals go on working and take their place by date."""

from conftest import page, post, read_json
from test_weekly import ASKS, LATER, birch, shown_line, top_of_room, world  # noqa: F401

THIRD = "What is a place you would like to sit for an hour?"


def queue(client, *rows):
    data = {}
    for row, (words, week) in enumerate(rows):
        data["question-%d" % row] = words
        data["week-%d" % row] = week
    return post(client, "/tides/weekly-questions", data=data)


def kept(data_dir):
    return read_json(data_dir / "weekly-questions.json")


def test_tides_shows_the_section(world, founder):
    shown = page(founder.get("/tides"))
    assert 'id="weekly-questions"' in shown and "Queue these" in shown


def test_several_queued_in_order_one_for_its_week(world, founder, clock, data_dir):
    # 16 November 2026 is in 2026-W47
    assert queue(founder, (ASKS, ""), (LATER, "2026-W49"), (THIRD, "")).status_code == 302
    shown = []
    for _ in range(4):
        shown.append(top_of_room(founder))
        clock.shift(days=7)
    assert shown_line(ASKS) in shown[0]
    assert shown_line(THIRD) in shown[1]  # the one for W49 waits for its week
    assert shown_line(LATER) in shown[2]
    assert "This week" not in shown[3]
    assert [one["words"] for one in kept(data_dir)["weeks"].values()] == [ASKS, THIRD, LATER]


def test_members_proposals_take_their_place_by_date(world, founder, birch, clock,  # noqa: F811
                                                     data_dir):
    post(birch, "/account/weekly-question", data={"question": LATER})
    clock.shift(minutes=1)
    queue(founder, (ASKS, ""), (THIRD, ""))
    assert [one["words"] for one in kept(data_dir)["waiting"]] == [LATER, ASKS, THIRD]
    # the keeper's queue is no proposal of the member's own on /account
    assert "Your question waits its turn" in page(birch.get("/settings"))
    assert shown_line(LATER) in top_of_room(founder)


def test_a_refused_one_queues_nothing_and_keeps_what_was_written(world, founder, data_dir):
    answer = page(queue(founder, (ASKS, ""), ("See example.com", "")))
    assert "Question 2: A question carries no link; nothing was queued." in answer
    assert 'value="' + ASKS + '"' in answer.replace("&#39;", "'")
    assert not (data_dir / "weekly-questions.json").exists()


def test_a_week_begun_or_taken_or_twice_is_refused(world, founder, data_dir):
    assert "has not begun" in page(queue(founder, (ASKS, "2026-W47")))
    assert "same week" in page(queue(founder, (ASKS, "2026-W50"), (LATER, "2026-W50")))
    assert "not a week" in page(queue(founder, (ASKS, "next week")))
    queue(founder, (ASKS, "2026-W50"))
    assert "2026-W50 has a question already" in page(queue(founder, (LATER, "2026-W50")))
    assert [one["words"] for one in kept(data_dir)["waiting"]] == [ASKS]


def test_changed_or_taken_back_until_its_week_begins(world, founder, clock, data_dir):
    queue(founder, (ASKS, "2026-W48"), (LATER, ""))
    first, second = kept(data_dir)["waiting"]
    post(founder, "/tides/weekly-questions/change",
         data={"id": first["id"], "question": THIRD, "week": "2026-W48"})
    post(founder, "/tides/weekly-questions/change", data={"id": second["id"], "take_back": "1"})
    assert [(one["words"], one.get("for")) for one in kept(data_dir)["waiting"]] == [
        (THIRD, "2026-W48")]
    clock.shift(days=7)  # 2026-W48 has begun
    answer = page(post(founder, "/tides/weekly-questions/change",
                       data={"id": first["id"], "take_back": "1"}))
    assert "week has begun" in answer
    assert shown_line(THIRD) in top_of_room(founder)


def test_a_changed_one_is_screened_again(world, founder, data_dir):
    queue(founder, (ASKS, ""))
    key = kept(data_dir)["waiting"][0]["id"]
    world.reader.says = "NO"
    answer = page(post(founder, "/tides/weekly-questions/change",
                       data={"id": key, "question": LATER, "week": ""}))
    assert "wasn&#39;t taken; nothing was changed" in answer
    assert kept(data_dir)["waiting"][0]["words"] == ASKS


def test_tides_only_looks(world, founder, data_dir):
    queue(founder, (ASKS, ""))
    assert "has no question yet" in page(founder.get("/tides"))
    assert kept(data_dir)["weeks"] == {}


def test_only_the_keeper_queues(world, birch, data_dir):  # noqa: F811
    answer = queue(birch, (ASKS, ""))
    assert answer.status_code == 302 and "/login" in answer.headers["Location"]
    assert not (data_dir / "weekly-questions.json").exists()
