from datetime import UTC, date, datetime, timedelta

import pytest

from codetrace_server.progress import coverage, plan, states, wanted

NOW = datetime(2026, 5, 10, 12, tzinfo=UTC)


def ago(days: float) -> datetime:
    return NOW - timedelta(days=days)


def test_the_last_answer_counts():
    known = states([("a", True, ago(3)), ("a", False, ago(1)), ("b", False, ago(3)), ("b", True, ago(1))])
    assert (known["a"].name, known["b"].name) == ("weak", "defended")


def test_pauses_grow_with_each_right_answer():
    history = [("a", True, ago(12)), ("a", True, ago(11)), ("a", True, ago(8))]
    assert states(history[:1])["a"].due == ago(11)
    assert states(history[:2])["a"].due == ago(8)
    assert states(history)["a"].due == ago(1)


def test_five_right_answers_in_a_row_are_one():
    known = states([("a", True, ago(0.01 * n)) for n in range(5, 0, -1)])
    assert known["a"].streak == 1


def test_a_mistake_starts_again():
    known = states([("a", True, ago(9)), ("a", True, ago(8)), ("a", False, ago(1))])
    assert known["a"].streak == 0 and known["a"].due == NOW


def test_what_is_asked_first():
    known = states([("weak", False, NOW), ("due", True, ago(5)), ("fresh", True, NOW)])
    assert [wanted(known.get(q), NOW) for q in ("weak", "due", "new", "fresh")] == [0, 0, 1, 2]


def test_coverage_counts_each_question():
    known = states([("a", True, NOW), ("b", False, ago(3))])
    api, data = coverage({"data": ["c"], "api": ["a", "b", "c"]}, known, NOW)
    assert api == {"name": "api", "total": 3, "defended": 1, "weak": 1, "new": 1, "due": 1}
    assert data["new"] == 1


@pytest.mark.parametrize("days", [1, 2, 3, 7, 14, 45])
def test_every_day_has_something_to_do_and_the_end_is_for_rehearsing(days):
    today = date(2026, 5, 10)
    made = plan(today, today + timedelta(days=days), 60, {"quiz": 100, "open": 40}, 4)
    assert len(made) == days and all(d["tasks"] for d in made)
    assert made[0]["day"] == "2026-05-10" and made[-1]["day"] == (today + timedelta(days=days - 1)).isoformat()
    if days > 1:
        assert made[-1]["focus"] == "rehearse" and "interview" in {t["kind"] for t in made[-1]["tasks"]}
    new = [sum(t["count"] for d in made for t in d["tasks"] if t["kind"] == kind) for kind in ("quiz", "open")]
    assert new[0] <= 100 and new[1] <= 40


def test_on_the_day_itself():
    made = plan(date(2026, 5, 10), date(2026, 5, 10), 60, {"quiz": 100, "open": 40}, 4)
    assert [t["kind"] for t in made[0]["tasks"]] == ["introduction", "weak"]
