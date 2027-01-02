"""The mock interview: its four styles, the summary at the end, and how an answer could be said better."""

import pytest
from test_practice import read, start, verdicts

KEY = "gsk_" + "k" * 40
SAID = "listOrders sends the request, then createOrder runs and the order is saved."


def say(person, answer, text=SAID, status=200):
    return person("POST", f"/answers/{answer['id']}", status, json={"text": text})


def mark(person, answer, *marks):
    """Marks an answer by hand. Without an AI, that's how it works."""
    say(person, answer)
    found = next(a for a in read(person, answer["practice"]) if a["id"] == answer["id"])
    return person("POST", f"/answers/{answer['id']}/marks", 200, json={"verdicts": [marks[n % len(marks)] for n in range(len(found["facts"]))]})


def answers(person, practice):
    return [{**a, "practice": practice} for a in read(person, practice)]


@pytest.fixture
def with_ai(ada, shop, ai):
    ada("PUT", "/ai", 200, json={"service": "groq", "key": KEY})
    ada("PATCH", f"/projects/{shop}", 200, json={"ai_allowed": True})
    return ai


# --- styles -------------------------------------------------------------


@pytest.mark.parametrize(("style", "kinds", "first"), [
    ("mock-basic", {"pitch", "technology", "choice"}, "pitch"), ("mock-technical", {"pitch", "request", "technology", "design"}, "pitch"),
    ("mock-deep", {"request", "change", "design", "idea"}, None), ("mock-scenario", {"change", "design"}, None),
])
def test_each_style_asks_its_own_kind_of_questions(ada, shop, style, kinds, first):
    for _ in range(3):
        asked = read(ada, start(ada, shop, style, 6))
        found = [a["kind"] for a in asked]
        assert set(found) == kinds and len(found) == 6, style
        assert first is None or found[0] == first
        levels = [a["level"] for a in asked[1:]]
        assert levels == sorted(levels)


def test_a_second_interview_asks_something_else(ada, shop):
    first, second = ({a["question_id"] for a in read(ada, start(ada, shop, "mock-deep", 6))} for _ in range(2))
    assert len(first & second) <= 2


# --- the summary --------------------------------------------------------


def test_the_summary_says_what_held_and_what_to_prepare(ada, shop):
    practice = start(ada, shop, "mock-technical", 5)
    asked = answers(ada, practice)
    design = next(a for a in asked if a["kind"] == "design")
    request = next(a for a in asked if a["kind"] == "request")
    mark(ada, request, "missing")
    mark(ada, design, "stated")
    found = ada("GET", f"/practices/{practice}/summary", 200)
    assert (found["questions"], found["counted"], found["right"]) == (5, 2, 1) and found["score"] == 0.5
    assert [s["prompt"] for s in found["strong"]] == [design["prompt"]] and found["level"] == 3
    lost = found["missing"]
    facts = [f["text"] for a in answers(ada, practice) if a["id"] == request["id"] for f in a["facts"]]
    assert lost == [{"prompt": request["prompt"], "facts": facts[:3], "more": max(0, len(facts) - 3)}] and not found["wrong"]
    assert "http" in {p["id"] for p in found["prepare"]} and found["prepare"][0]["questions"] == [request["prompt"]]


def test_a_summary_of_nothing(ada, shop):
    found = ada("GET", f"/practices/{start(ada, shop, 'mock-basic', 3)}/summary", 200)
    assert found["counted"] == 0 and found["score"] is None and found["strong"] == found["prepare"] == []


def test_the_summary_does_not_give_away_open_questions(ada, shop):
    practice = start(ada, shop, "mock-deep", 4)
    asked = answers(ada, practice)
    mark(ada, asked[0], "missing")
    text = ada.http.get(f"/api/practices/{practice}/summary").text
    assert not any(a["prompt"] in text for a in asked[1:])


# --- said better --------------------------------------------------------


def better(person, answer, status=202):
    return person("POST", f"/answers/{answer['id']}/better", status)


@pytest.fixture
def request_answer(ada, shop):
    return answers(ada, start(ada, shop, "open", 1, about="route::POST /api/orders"))[0]


def test_without_an_ai_the_facts_are_shown(ada, request_answer):
    better(ada, request_answer, 409)  # first your own words
    mark(ada, request_answer, "missing")
    found = better(ada, request_answer)
    assert found["service"] == "" and "`" in found["answer"] and "your own words" in found["tip"]
    assert better(ada, request_answer) == found


def graded(ada, answer, ai, work):
    ai.replies = [verdicts(*[("missing", "")] * 9)]
    say(ada, answer)
    work("online")
    while next(a for a in read(ada, answer["practice"]))["state"] == "follow-up":
        ada("POST", f"/answers/{answer['id']}/follow-up", 200, json={"text": ""})
        work("online")


def test_an_ai_says_it_with_the_words_of_the_student(ada, with_ai, request_answer, work):
    graded(ada, request_answer, with_ai, work)
    with_ai.replies = [{"answer": "When an order is placed, `createOrder` takes over and saves it.", "tip": "Begin with the click."}]
    assert better(ada, request_answer) == {"waiting": True} and better(ada, request_answer) == {"waiting": True}
    assert work("online") == ["done"]
    sent = with_ai.got[-1][1]["messages"][1]["content"]
    assert SAID in sent and "SHOULD-NOT-BE-SEEN" not in sent
    found = answers(ada, request_answer["practice"])[0]["better"]
    assert found["answer"].startswith("When an order") and found["service"] == "groq" and found["tip"] and found["good"] == ""  # no fact was marked as said


def test_the_praise_comes_from_the_marks(ada, request_answer):
    """An AI praises things that nobody said."""
    mark(ada, request_answer, "stated")
    facts = answers(ada, request_answer["practice"])[0]["facts"]
    assert better(ada, request_answer)["good"] == " ".join(f["text"] for f in facts)


def test_an_invented_name_throws_the_text_away(ada, with_ai, request_answer, work):
    graded(ada, request_answer, with_ai, work)
    with_ai.replies = [{"answer": "First `checkFraud` looks at the card, then `createOrder` saves it.", "tip": "y"}]
    better(ada, request_answer)
    work("online")
    found = answers(ada, request_answer["practice"])[0]["better"]
    assert "checkFraud" not in found["answer"] and found["service"] == ""


def test_a_failure_can_be_tried_again(ada, with_ai, request_answer, work):
    graded(ada, request_answer, with_ai, work)
    with_ai.replies = [401]
    better(ada, request_answer)
    assert work("online") == ["failed"]
    assert answers(ada, request_answer["practice"])[0]["better"]["error"]
    assert better(ada, request_answer) == {"waiting": True}
