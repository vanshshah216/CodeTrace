import json
import logging
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, update

from codetrace_server import worker
from codetrace_server.api.preparation import check_line
from codetrace_server.db import Answer, Question

KEY = "gsk_" + "k" * 40


def start(person, project, mode="quiz", count=5, status=201, **more):
    made = person("POST", f"/projects/{project}/practices", status, json={"mode": mode, "count": count, **more})
    return made["id"] if status == 201 else made


def read(person, practice):
    return person("GET", f"/practices/{practice}", 200)["answers"]


def solution(roles, answer) -> dict:
    with roles["owner"]() as db:
        return db.scalar(select(Question.body).where(Question.id == answer["question_id"]))


def interview(person, project):
    """A practice that starts with the question about `POST /api/orders`."""
    practice = start(person, project, "open", 1, about="route::POST /api/orders")
    return practice, read(person, practice)[0]


@pytest.fixture
def with_ai(ada, shop, ai):
    ada("PUT", "/ai", 200, json={"service": "groq", "key": KEY})
    ada("PATCH", f"/projects/{shop}", 200, json={"ai_allowed": True})
    return ai


def verdicts(*items):
    return {"facts": [{"number": n, "quote": quote, "verdict": verdict} for n, (verdict, quote) in enumerate(items, 1)]}


# --- quiz -----------------------------------------------------------


def test_a_quiz_tells_nothing_before_the_answer(ada, shop, roles):
    practice = start(ada, shop)
    answers = read(ada, practice)
    assert len(answers) == 5
    for answer in answers:
        assert not {"answer", "text", "evidence", "facts", "marks"} & set(answer)
        body = solution(roles, answer)
        assert body["explanation"] not in json.dumps(answer)
        reply = ada("POST", f"/answers/{answer['id']}", 200, json={"choice": body["answer"]})
        assert reply == {"state": "done", "right": True}
    done = read(ada, practice)
    assert all(a["right"] and a["evidence"] and a["marked_by"] == "code" for a in done)


def test_a_wrong_choice_is_wrong_and_final(ada, shop, roles):
    answer = next(a for a in read(ada, start(ada, shop, count=20)) if a["type"] == "single")
    wrong = next(n for n in range(len(answer["options"])) if [n] != solution(roles, answer)["answer"])
    assert ada("POST", f"/answers/{answer['id']}", 200, json={"choice": [wrong]})["right"] is False
    ada("POST", f"/answers/{answer['id']}", 409, json={"choice": [wrong]})


@pytest.mark.parametrize("choice", [[], [0, 1, 2, 3, 4, 5], [19], [0, 0], None])
def test_impossible_choices(ada, shop, choice):
    answer = next(a for a in read(ada, start(ada, shop, count=20)) if a["type"] == "single")
    ada("POST", f"/answers/{answer['id']}", 422, json={"choice": choice})


def test_practice_can_be_about_one_thing(ada, shop):
    stock = read(ada, start(ada, shop, "open", 20, about="stock.js"))
    assert stock and all("takeStock" in a["prompt"] or "POST" in a["prompt"] or "stock" in json.dumps(a) for a in stock)
    assert all("Express" in a["prompt"] or "Error" in a["prompt"] or "error" in a["prompt"] for a in read(ada, start(ada, shop, "technology", 20, about="Express")))
    assert {a["skill"] for a in read(ada, start(ada, shop, "quiz", 20, skill="api"))} == {"api"}
    start(ada, shop, "quiz", about="%", status=404)
    start(ada, shop, "quiz", about="no-such-file.js", status=404)


def test_questions_about_an_idea(ada, shop):
    lessons = ada("GET", "/ideas", 200)
    learned = ada("GET", f"/projects/{shop}", 200)["overview"]["learn"]["ideas"]
    titles = {i["id"]: i["title"] for i in lessons["ideas"]}
    assert {i["group"] for i in lessons["ideas"]} == {g["id"] for g in lessons["groups"]} and all(i["id"] in titles for i in learned)
    asked = read(ada, start(ada, shop, "ideas", 20, about=titles["rest"]))
    prompts = [q["prompt"] for i in lessons["ideas"] if i["id"] == "rest" for q in i["ask"]]
    assert asked and {a["prompt"] for a in asked} <= set(prompts) and {a["skill"] for a in asked} == {"ideas"}
    assert not {a["kind"] for a in read(ada, start(ada, shop, "open", 20)) + read(ada, start(ada, shop, "interview", 20))} & {"idea"}


def test_weak_questions_come_back(ada, shop, roles):
    assert "Nothing is weak" in start(ada, shop, "weak", status=404)["error"]
    answer = next(a for a in read(ada, start(ada, shop, count=20)) if a["type"] == "single")
    wrong = next(n for n in range(len(answer["options"])) if [n] != solution(roles, answer)["answer"])
    ada("POST", f"/answers/{answer['id']}", 200, json={"choice": [wrong]})
    again = read(ada, start(ada, shop, "weak"))
    assert [a["question_id"] for a in again] == [answer["question_id"]]
    assert answer["question_id"] in {a["question_id"] for a in read(ada, start(ada, shop, count=3))}


def test_questions_that_nobody_has_seen_come_first(ada, shop):
    """Also if the earlier ones were never answered, as when somebody only looks at them."""
    first, second = ({a["question_id"] for a in read(ada, start(ada, shop, count=8))} for _ in range(2))
    assert len(first) == len(second) == 8 and not first & second


def test_a_short_quiz_does_not_always_hold_the_same_kinds(ada, shop):
    assert len({a["kind"] for _ in range(8) for a in read(ada, start(ada, shop, count=1))}) > 2


# --- written answers --------------------------------------------------


def test_without_an_ai_the_user_marks_the_answer(ada, shop):
    practice, answer = interview(ada, shop)
    assert ada("POST", f"/answers/{answer['id']}", 200, json={"text": "protect runs first"})["state"] == "self"
    shown = next(a for a in read(ada, practice) if a["id"] == answer["id"])
    facts = [f["text"] for f in shown["facts"]]
    assert facts[0] == "`protect` runs before the handler." and shown["facts"][0]["evidence"][0]["line"]
    ada("POST", f"/answers/{answer['id']}/marks", 422, json={"verdicts": ["stated"]})
    assert ada("POST", f"/answers/{answer['id']}/marks", 200, json={"verdicts": ["stated"] * len(facts)})["right"]
    ada("POST", f"/answers/{answer['id']}/marks", 409, json={"verdicts": ["stated"] * len(facts)})
    done = next(a for a in read(ada, practice) if a["id"] == answer["id"])
    assert (done["score"], done["marked_by"]) == (1, "self")


def test_nothing_is_sent_without_permission(ada, shop, ai, work):
    ada("PUT", "/ai", 200, json={"service": "groq", "key": KEY})
    _, answer = interview(ada, shop)
    assert ada("POST", f"/answers/{answer['id']}", 200, json={"text": "protect runs first"})["state"] == "self"
    assert work("online") == [] and ai.got == []


def test_permission_can_be_withdrawn_while_an_answer_waits(ada, shop, with_ai, work):
    practice, answer = interview(ada, shop)
    ada("POST", f"/answers/{answer['id']}", 200, json={"text": "protect runs first"})
    ada("PATCH", f"/projects/{shop}", 200, json={"ai_allowed": False})
    assert work("online") == ["failed"] and with_ai.got == []
    assert read(ada, practice)[0]["state"] == "failed"


def test_an_ai_compares_the_answer_with_the_facts(ada, shop, with_ai, work):
    practice, answer = interview(ada, shop)
    text = "First protect runs. Then create saves the order. The stock is not touched."
    with_ai.replies = [
        verdicts(("stated", "First protect runs"), ("stated", "Then create"), ("stated", "saves the order"), ("contradicted", "stock is not touched")),
        verdicts(("stated", "takeStock lowers the stock of the product")),
    ]
    assert ada("POST", f"/answers/{answer['id']}", 200, json={"text": text})["state"] == "grading"
    assert work("online") == ["done"]
    shown = next(a for a in read(ada, practice) if a["id"] == answer["id"])
    assert shown["state"] == "follow-up" and "facts" not in shown and "marks" not in shown
    authorization, body = with_ai.got[0]
    assert authorization == f"Bearer {KEY}"
    sent = json.dumps(body)
    assert text in sent and "SHOULD-NOT-BE-SEEN" not in sent and ada.name not in sent

    assert "stock.js" in shown["follow_ups"][0]["text"]  # the line that proves the opposite

    ada("POST", f"/answers/{answer['id']}/follow-up", 200, json={"text": "takeStock lowers the stock of the product"})
    assert work("online") == ["done"]
    shown = next(a for a in read(ada, practice) if a["id"] == answer["id"])
    assert (shown["state"], shown["marked_by"], shown["score"], shown["right"]) == ("done", "groq", 1, True)
    assert [m["hinted"] for m in shown["marks"]] == [False, False, False, True]
    assert len(shown["marks"]) == len(shown["facts"])


def test_a_follow_up_can_be_skipped(ada, shop, with_ai, work):
    practice, answer = interview(ada, shop)
    with_ai.replies = [verdicts(*[("missing", "")] * 4)]
    ada("POST", f"/answers/{answer['id']}", 200, json={"text": "no idea"})
    work("online")
    ada("POST", f"/answers/{answer['id']}/follow-up", 200, json={"text": ""})
    shown = next(a for a in read(ada, practice) if a["id"] == answer["id"])
    assert (shown["state"], shown["score"], shown["right"], shown["follow_ups"]) == ("done", 0, False, [])


def test_an_ai_that_refuses_the_key(ada, shop, with_ai, work):
    practice, answer = interview(ada, shop)
    with_ai.replies = [401]
    ada("POST", f"/answers/{answer['id']}", 200, json={"text": "protect runs first"})
    assert work("online") == ["failed"]
    shown = next(a for a in read(ada, practice) if a["id"] == answer["id"])
    assert shown["state"] == "failed" and "key" in shown["error"] and KEY not in str(shown)
    assert ada("POST", f"/answers/{answer['id']}/self", 200)["state"] == "self"


def test_objections_do_not_count(ada, shop, roles):
    practice, answer = interview(ada, shop)
    ada("POST", f"/answers/{answer['id']}", 200, json={"text": "something"})
    facts = next(a for a in read(ada, practice) if a["id"] == answer["id"])["facts"]
    ada("POST", f"/answers/{answer['id']}/marks", 200, json={"verdicts": ["stated"] * (len(facts) - 1) + ["contradicted"]})
    assert not next(a for a in read(ada, practice) if a["id"] == answer["id"])["right"]
    reply = ada("POST", f"/answers/{answer['id']}/disputes", 200, json={"fact": len(facts) - 1, "wrong": "fact"})
    assert reply == {"right": True, "score": 1}
    ada("POST", f"/answers/{answer['id']}/disputes", 422, json={"fact": 29, "wrong": "fact"})
    quiz = read(ada, start(ada, shop, count=1))[0]
    ada("POST", f"/answers/{quiz['id']}", 200, json={"choice": solution(roles, quiz)["answer"]})
    assert ada("POST", f"/answers/{quiz['id']}/disputes", 200, json={"fact": -1, "wrong": "fact"}) == {"right": None, "score": None}


def test_a_complete_answer_leads_to_a_harder_one(ada, shop):
    practice, answer = interview(ada, shop)
    ada("POST", f"/answers/{answer['id']}/harder", 409)
    ada("POST", f"/answers/{answer['id']}", 200, json={"text": "all of it"})
    count = len(read(ada, practice)[0]["facts"])
    ada("POST", f"/answers/{answer['id']}/marks", 200, json={"verdicts": ["stated"] * count})
    assert ada("POST", f"/answers/{answer['id']}/harder", 200) == {"added": True}
    assert ada("POST", f"/answers/{answer['id']}/harder", 200) == {"added": False}
    assert [a["kind"] for a in read(ada, practice)] == ["request", "change"]


def test_an_explanation_shows_its_lines(ada, shop, with_ai, work, roles):
    _, answer = interview(ada, shop)
    body = solution(roles, answer)
    line = next(c for c in body["code"] if "takeStock(req" in c["text"])
    with_ai.replies = [{"sentences": [{"lines": [line["ref"]], "text": "`create` calls `takeStock`."}, {"lines": [line["ref"]], "text": "It is perfect."}]}]
    path = f"/questions/{answer['question_id']}/explanation"
    assert ada("GET", path, 200) == {}
    assert ada("POST", path, 202) == {"waiting": True}
    assert work("online") == ["done"]
    found = ada("GET", path, 200)
    assert [s["text"] for s in found["sentences"]] == ["`create` calls `takeStock`."] and found["dropped"] == 1
    assert found["sentences"][0]["lines"][0]["line"] == line["line"]


def test_logs_hold_no_personal_text(ada, shop, with_ai, work, caplog, monkeypatch):
    caplog.set_level(logging.INFO)
    _, answer = interview(ada, shop)
    ada("POST", f"/answers/{answer['id']}", 200, json={"text": "MY-VERY-OWN-WORDS"})

    def fault(job):
        raise ValueError("MY-VERY-OWN-WORDS")

    monkeypatch.setitem(worker.WORK, "grade", fault)
    assert work("online") == ["later"]
    monkeypatch.setattr("codetrace_server.api.practice.choose", lambda *_: fault(None))
    assert "our side" in start(ada, shop, status=500)["error"]
    from codetrace_server.logs import Lines

    text = "\n".join(Lines().format(r) for r in caplog.records if r.name.startswith("codetrace"))
    assert '"route": "/answers/{answer_id}"' in text
    assert text.count("ValueError in ") == 2  # what happened, and where
    assert not any(secret in text for secret in ("MY-VERY-OWN-WORDS", ada.name, KEY, answer["id"]))


# --- progress, plan, decisions, resume ----------------------------------


def test_progress(ada, shop, roles):
    before = ada("GET", f"/projects/{shop}/progress", 200)
    assert before["total"]["new"] == before["total"]["total"] > 20 and before["days"] == []
    for answer in read(ada, start(ada, shop, count=4)):
        ada("POST", f"/answers/{answer['id']}", 200, json={"choice": solution(roles, answer)["answer"]})
    after = ada("GET", f"/projects/{shop}/progress", 200)
    assert after["total"]["defended"] == 4 and after["days"][0]["right"] == 4
    assert after["practices"][0] | {"id": 0, "created": 0} == {"id": 0, "created": 0, "mode": "quiz", "questions": 4, "done": 4}
    assert {"orders.js", "products.js"} <= {f["name"] for f in after["files"]}
    with roles["owner"]() as db:
        db.execute(update(Answer).values(answered=datetime.now(UTC) - timedelta(days=2)))
        db.commit()
    assert ada("GET", f"/projects/{shop}/progress", 200)["total"]["due"] == 4


def test_plan(ada, shop):
    assert ada("GET", f"/projects/{shop}/plan", 200)["days"] == []
    interview_on = (datetime.now(UTC).date() + timedelta(days=8)).isoformat()
    ada("PUT", f"/projects/{shop}/plan", 200, json={"interview": interview_on, "minutes": 60})
    plan = ada("GET", f"/projects/{shop}/plan", 200)
    assert len(plan["days"]) == 8 and plan["days"][-1]["focus"] == "rehearse"
    ada("PUT", f"/projects/{shop}/plan", 422, json={"interview": "2001-01-01", "minutes": 60})
    ada("PUT", f"/projects/{shop}/plan", 422, json={"interview": interview_on, "minutes": 0})


def test_decision_log(ada, shop):
    entry = {"topic": "the server: Express", "reason": "I knew it.", "option": "Fastify", "drawback": ""}
    ada("PUT", f"/projects/{shop}/decisions", 200, json=entry)
    ada("PUT", f"/projects/{shop}/decisions", 200, json={**entry, "drawback": "No checks"})
    assert [d["drawback"] for d in ada("GET", f"/projects/{shop}/decisions", 200)] == ["No checks"]
    # A lesson asks only for the reason. The rest must not disappear.
    ada("PUT", f"/projects/{shop}/decisions", 200, json={"topic": entry["topic"], "reason": "It is small."})
    (found,) = ada("GET", f"/projects/{shop}/decisions", 200)
    assert (found["reason"], found["option"], found["drawback"]) == ("It is small.", "Fastify", "No checks")
    ada("PUT", f"/projects/{shop}/decisions", 200, json={"topic": entry["topic"]})
    assert ada("GET", f"/projects/{shop}/decisions", 200) == []


def test_resume_check(ada, shop):
    text = "- Built a shop with Express, MongoDB and Redis\n\n• Secured the API with JWT and cut load times by 40%"
    first, second = ada("POST", f"/projects/{shop}/claims", 200, json={"text": text})
    kinds = {n["name"]: n["kind"] for n in first["notes"] + second["notes"]}
    assert kinds == {"Express": "found", "MongoDB": "found", "Redis": "unknown", "JWT": "found", "40%": "number"}


def test_resume_check_does_not_confuse_names():
    overview = {"technologies": [{"name": "React", "files": 1, "evidence": [{"path": "a", "line": 1}]}], "summary": {"languages": {"javascript": 3}}}
    names = {n["name"]: n["kind"] for n in check_line("Wrote JavaScript and React code, reactive and expressive, in Java", overview)["notes"]}
    assert names == {"React": "found", "JavaScript": "found", "Java": "missing"}


def test_resume_check_does_not_accuse_somebody_whose_database_is_behind_a_library():
    overview = {"technologies": [{"name": "Prisma", "files": 1, "evidence": [{"path": "a", "line": 1}]}], "summary": {"languages": {"typescript": 3}}}
    notes = {n["name"]: n for n in check_line("Stored orders in Postgres with Prisma, and sessions in Redis. Sent mails with Nodemailer", overview)["notes"]}
    assert {name: n["kind"] for name, n in notes.items()} == {"Postgres": "unknown", "Prisma": "found", "Redis": "unknown", "Nodemailer": "missing"}
    assert "leave it out" not in notes["Postgres"]["text"]


def test_an_interview_begins_with_the_introduction(ada, shop):
    for _ in range(4):
        answers = read(ada, start(ada, shop, "interview", 5))
        assert [a["kind"] for a in answers].count("pitch") == 1 and answers[0]["kind"] == "pitch" and len(answers) == 5
        levels = [a["level"] for a in answers[1:]]
        assert levels == sorted(levels) and len({a["skill"] for a in answers}) >= 4
    assert [a["kind"] for a in read(ada, start(ada, shop, "interview", 1))] == ["pitch"]


def test_an_answer_belongs_to_the_day_of_the_user(ada, shop, roles):
    practice = start(ada, shop)
    answer = read(ada, practice)[0]
    ada("POST", f"/answers/{answer['id']}", 200, json={"choice": solution(roles, answer)["answer"]})
    with roles["owner"]() as db:
        db.get(Answer, answer["id"]).answered = datetime(2026, 12, 29, 20, 0, tzinfo=UTC)
        db.commit()

    def days(ahead):
        return [one["day"] for one in ada("GET", f"/projects/{shop}/progress?ahead={ahead}", 200)["days"]]

    assert days(0) == days(-300) == ["2026-12-29"] and days(330) == ["2026-12-30"]  # half past one at night in India
    ada("GET", f"/projects/{shop}/progress?ahead=9000", 422)
