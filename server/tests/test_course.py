"""The course of a project: what is stored, what is shown, and who gets to see it."""

from datetime import timedelta

import pytest
from sqlalchemy import select, text

from codetrace_server import db as tables
from codetrace_server.api import course as course_api


def outline(person, project):
    return person("GET", f"/projects/{project}/course", 200)


def lesson(person, project, name="http"):
    return person("GET", f"/projects/{project}/course/{name}", 200)


def solve(person, project, check, right=True, **more):
    """Looks the solution up, as somebody who knows it."""
    first = person("POST", f"/projects/{project}/checks", 200, json={"key": check["key"], "choice": 0, **more})
    if more or first["right"] == right:
        return first
    wanted = first["answer"] if right else (first["answer"] + 1) % len(check["options"])
    return person("POST", f"/projects/{project}/checks", 200, json={"key": check["key"], "choice": wanted})


def learn(person, project, name="http", right=True):
    found = lesson(person, project, name)
    for card in found["cards"]:
        person("POST", f"/projects/{project}/cards", 200, json={"key": card["key"], "known": True})
    for check in found["checks"]:
        solve(person, project, check, right)
    return person("PUT", f"/projects/{project}/course/{name}", 200, json={"done": True})


# --- lessons ------------------------------------------------------------


def test_the_roadmap_fits_the_project(ada, shop):
    found = outline(ada, shop)
    chapters = {c["id"]: c for c in found["chapters"]}
    assert "screen" not in chapters and {"project", "basics", "features", "data", "server", "safety"} <= set(chapters)
    assert found["next"]["id"] == "your-project" and found["lessons"]["done"] == 0 and found["cards"]["total"] > 200
    assert {x["state"] for c in found["chapters"] for x in c["lessons"]} == {"new"}


def test_a_lesson_has_no_solutions_until_it_is_answered(ada, shop):
    found = lesson(ada, shop)
    assert len(found["blocks"]) > 8 and len(found["cards"]) >= 5 and found["before"] and found["after"]
    assert not any({"answer", "reasons"} & set(c) for c in found["checks"])
    check = found["checks"][0]
    reply = solve(ada, shop, check)
    assert reply["right"] and len(reply["reasons"]) == len(check["options"])
    after = lesson(ada, shop)["checks"]
    assert after[0]["right"] and after[0]["answer"] == reply["answer"] and "answer" not in after[1]


def test_reading_alone_does_not_finish_a_lesson(ada, shop):
    assert ada("PUT", f"/projects/{shop}/course/http", 200, json={"done": False})["state"] == "started"
    assert outline(ada, shop)["next"] == {"id": "http", "title": lesson(ada, shop)["title"], "state": "started"}
    assert ada("PUT", f"/projects/{shop}/course/http", 200, json={"done": True})["state"] == "started"
    assert learn(ada, shop)["state"] == "done"
    found = outline(ada, shop)
    assert found["lessons"]["done"] == 1 and found["next"]["id"] == "your-project"
    # Opening it again doesn't take anything away.
    assert ada("PUT", f"/projects/{shop}/course/http", 200, json={"done": False})["state"] == "done"


def test_somebody_who_struggles_should_read_it_again(ada, shop):
    assert learn(ada, shop, right=False)["state"] == "again"
    found = outline(ada, shop)
    assert found["weak"][0]["id"] == "http" and found["lessons"]["done"] == 0
    assert learn(ada, shop)["state"] == "done"


def test_every_lesson_can_be_opened(ada, shop):
    for chapter in outline(ada, shop)["chapters"]:
        for one in chapter["lessons"]:
            found = lesson(ada, shop, one["id"])
            assert found["blocks"] and found["chapter"]["id"] == chapter["id"], one["id"]


def test_what_does_not_exist(ada, shop):
    place = f"/projects/{shop}"
    ada("GET", f"{place}/course/nothing", 404)
    ada("PUT", f"{place}/course/nothing", 404, json={"done": True})
    for key in ("card:http:0000000000", "card:http", "x", "check:http:1", "card:nothing:1", ""):
        ada("POST", f"{place}/cards", 404, json={"key": key, "known": True})
        ada("POST", f"{place}/checks", 404, json={"key": key, "choice": 0})
    ada("POST", f"{place}/checks", 404, json={"key": "quiz:nothing", "choice": 0, "chapter": "features"})
    ada("POST", f"{place}/checks", 422, json={"key": lesson(ada, shop)["checks"][0]["key"], "choice": 20})
    ada("GET", f"{place}/tests/library", 404)
    ada("POST", f"{place}/tests/nothing", 404)
    ada("GET", f"{place}/prepare/nothing", 404)
    ada("PUT", f"{place}/prepare/nothing", 404, json={"done": True})
    ada("POST", f"{place}/talks", 404, json={"lesson": "nothing", "form": "simpler"})


# --- cards --------------------------------------------------------------


def test_cards_come_back_later_and_later(ada, shop, roles):
    key = lesson(ada, shop)["cards"][0]["key"]

    def turn(known, days=0):
        with roles["owner"]() as db:
            mark = db.get(tables.Mark, (shop, key))
            if mark and days:
                mark.due -= timedelta(days=days)
                db.commit()
        reply = ada("POST", f"/projects/{shop}/cards", 200, json={"key": key, "known": known})
        return reply["state"], reply["box"]

    assert turn(True) == ("known", 1)
    assert turn(True) == ("known", 1)  # twice in a row is one repetition
    assert turn(True, 1) == ("known", 2)
    assert turn(True, 3) == ("known", 3)
    assert turn(False) == ("again", 0)
    found = {c["key"]: c for c in ada("GET", f"/projects/{shop}/cards", 200)}
    assert found[key]["state"] == "again" and found[key]["chapter"] == "server"
    assert ada("GET", f"/projects/{shop}/revision", 200)["hard"][0]["key"] == key


def test_a_known_card_is_due_one_day(ada, shop, roles):
    key = lesson(ada, shop)["cards"][0]["key"]
    ada("POST", f"/projects/{shop}/cards", 200, json={"key": key, "known": True})
    with roles["owner"]() as db:
        db.get(tables.Mark, (shop, key)).due -= timedelta(days=2)
        db.commit()
    assert lesson(ada, shop)["cards"][0]["state"] == "again"


# --- chapter tests ------------------------------------------------------


def begin(person, project, chapter="server"):
    return person("POST", f"/projects/{project}/tests/{chapter}", 201)


def finish(person, project, chapter, right):
    found = begin(person, project, chapter)
    solutions = {c["key"]: c for c in known_solutions(person, project, chapter)}
    for question in found["questions"]:
        answer = solutions[question["key"]]["answer"] if question["key"] in solutions else 0
        choice = answer if right else (answer + 1) % len(question["options"])
        person("POST", f"/projects/{project}/checks", 200, json={"key": question["key"], "choice": choice, "chapter": chapter})
    return person("GET", f"/projects/{project}/tests/{chapter}", 200)


def known_solutions(person, project, chapter):
    from sqlalchemy.orm import Session

    with Session(person.owner) as db:
        row = db.get(tables.Project, project)
        return course_api.course_of(row, db).pool(chapter)


@pytest.fixture
def ada(ada, roles):
    ada.owner = roles["owner"].kw["bind"]
    return ada


def test_a_chapter_test_is_answered_once(ada, shop):
    found = begin(ada, shop)
    assert 2 <= len(found["questions"]) <= 10 and not any("answer" in q for q in found["questions"])
    assert begin(ada, shop)["questions"] == found["questions"]  # it goes on
    first = found["questions"][0]
    given = {"key": first["key"], "choice": 0, "chapter": "server"}
    assert "reasons" in ada("POST", f"/projects/{shop}/checks", 200, json=given)
    ada("POST", f"/projects/{shop}/checks", 409, json=given)
    now = ada("GET", f"/projects/{shop}/tests/server", 200)
    assert "answer" in now["questions"][0] and "answer" not in now["questions"][1] and now["result"]["answered"] == 1


def test_a_question_of_another_test_does_not_count(ada, shop):
    begin(ada, shop)
    strange = lesson(ada, shop, "program")["checks"][0]["key"]
    ada("POST", f"/projects/{shop}/checks", 404, json={"key": strange, "choice": 0, "chapter": "server"})


def test_passing_and_failing(ada, shop):
    bad = finish(ada, shop, "basics", right=False)
    assert bad["result"]["finished"] and not bad["result"]["passed"] and bad["again"]
    chapter = next(c for c in outline(ada, shop)["chapters"] if c["id"] == "basics")
    assert not chapter["complete"] and chapter["result"]["times"] == 1
    good = finish(ada, shop, "basics", right=True)
    assert good["result"]["passed"] and good["again"] == [] and good["result"]["times"] == 2
    # A passed test without the lessons isn't a finished chapter either.
    assert not next(c for c in outline(ada, shop)["chapters"] if c["id"] == "basics")["complete"]


def test_computed_questions_are_part_of_a_test(ada, shop):
    asked = [q for chapter in ("architecture", "features", "code", "trouble") for q in begin(ada, shop, chapter)["questions"]]
    computed = [q for q in asked if q["key"].startswith("quiz:")]
    assert computed and not any("answer" in q for q in computed)


# --- the tutor ----------------------------------------------------------


def ask(person, project, status=201, **more):
    return person("POST", f"/projects/{project}/talks", status, json={"lesson": "http", **more})


def talks(person, project):
    return person("GET", f"/projects/{project}/talks?lesson=http", 200)


SAID = {"paragraphs": [{"about": "general", "text": "Picture two people passing notes."}, {"about": "project", "text": "`takeStock` lowers the stock, and `payBill` pays."}], "check": "Who writes first?"}


def test_the_first_press_of_a_button_needs_no_ai(ada, shop):
    found = ask(ada, shop, form="simpler")
    assert found["state"] == "done" and found["served_by"] == "lesson" and found["reply"]
    second = ask(ada, shop, form="simpler")
    assert second["state"] == "done" and second["reply"] != found["reply"]  # never the same explanation twice
    assert [t["question"] for t in talks(ada, shop)] == [found["question"]] * 2


def test_without_an_ai_the_course_is_searched(ada, shop):
    found = ask(ada, shop, question="What does await do?")
    assert "await" in found["reply"][1]["text"] and found["reply"][-1]["basis"] == "note"
    assert "no prepared answer" in ask(ada, shop, question="who ate my cake")["reply"][0]["text"]
    ask(ada, shop, 422)
    ask(ada, shop, 422, question="x" * 1001)


@pytest.fixture
def allowed(ada, shop, ai):
    ada("PUT", "/ai", 200, json={"service": "groq", "key": "gsk_" + "o" * 40})
    ada("PATCH", f"/projects/{shop}", 200, json={"ai_allowed": True})
    return ai


def test_an_ai_answers_with_the_lesson_and_the_project(ada, shop, allowed, work, roles):
    ask(ada, shop, form="simpler")
    allowed.replies = [SAID]
    waiting = ask(ada, shop, question="Who begins?")
    assert waiting["state"] == "waiting" and work("online") == ["done"]
    sent = allowed.got[0][1]["messages"][1]["content"]
    assert "Who begins?" in sent and "POST /api/orders" in sent and "SHOULD-NOT-BE-SEEN" not in sent and ada.name not in sent
    found = talks(ada, shop)[-1]
    assert [p["basis"] for p in found["reply"]] == ["ai", "unsure", "check"] and found["reply"][1]["names"] == ["payBill"] and found["served_by"] == "groq"
    with roles["owner"]() as db:
        assert db.scalars(select(tables.Talk.material)).all() == [None, None]  # nothing of it stays


def test_the_second_press_goes_to_the_ai(ada, shop, allowed, work):
    ask(ada, shop, form="simpler")
    allowed.replies = [SAID]
    assert ask(ada, shop, form="simpler")["state"] == "waiting" and work("online") == ["done"]
    assert "don't repeat it" in allowed.got[0][1]["messages"][1]["content"]


def test_an_ai_that_fails_says_so(ada, shop, allowed, work, roles):
    allowed.replies = [401]
    ask(ada, shop, question="Who begins?")
    assert work("online") == ["failed"]
    found = talks(ada, shop)[-1]
    assert found["state"] == "failed" and "did not accept" in found["error"]
    with roles["owner"]() as db:
        assert db.scalar(select(tables.Talk.material)) is None  # the code of the project isn't kept for nothing


def test_nothing_is_sent_without_permission(ada, shop, allowed, work):
    ada("PATCH", f"/projects/{shop}", 200, json={"ai_allowed": False})
    assert ask(ada, shop, question="What is a status code?")["state"] == "done"
    assert work("online") == [] and allowed.got == []


def test_a_talk_can_be_cleared(ada, shop):
    ask(ada, shop, form="simpler")
    ada("DELETE", f"/projects/{shop}/talks?lesson=http", 204)
    assert talks(ada, shop) == []


def test_too_many_questions(ada, shop, monkeypatch):
    monkeypatch.setattr(course_api, "TALKS_A_DAY", 2)
    for status in (201, 201, 429):
        ask(ada, shop, status, form="simpler")
    monkeypatch.setattr(course_api, "TALKS_A_DAY", 200)
    monkeypatch.setattr(course_api, "MOST_TALKS", 2)
    ask(ada, shop, 409, form="simpler")


# --- interview preparation and revision ---------------------------------


def test_preparation_has_categories_and_remembers_what_is_ready(ada, shop):
    found = ada("GET", f"/projects/{shop}/prepare", 200)
    assert len(found["categories"]) >= 12 and all(q["ready"] is None for c in found["categories"] for q in c["questions"])
    one = ada("GET", f"/projects/{shop}/prepare/click", 200)
    assert one["answer"] and one["follow"] and one["mistakes"] and one["before"] and one["after"]
    ada("PUT", f"/projects/{shop}/prepare/click", 200, json={"done": True})
    assert ada("GET", f"/projects/{shop}/prepare/click", 200)["ready"] is True


def test_what_the_author_writes_fills_the_gaps(ada, shop):
    def hardest():
        return ada("GET", f"/projects/{shop}/prepare/hardest", 200)["answer"][0]

    gap = hardest()
    assert gap["basis"] == "you"
    ada("PUT", f"/projects/{shop}/decisions", 200, json={"topic": gap["topic"], "reason": "Two people bought the last one."})
    assert (hardest()["basis"], hardest()["text"]) == ("words", "Two people bought the last one.")
    five = ada("GET", f"/projects/{shop}/revision", 200)["talks"][2]
    assert "Two people bought the last one." in [a["text"] for a in five["answer"]]


def test_everything_disappears_with_the_project(ada, shop, roles):
    learn(ada, shop)
    ask(ada, shop, form="simpler")
    ada("DELETE", f"/projects/{shop}", 204)
    with roles["owner"]() as db:
        assert db.execute(text("select (select count(*) from marks) + (select count(*) from talks)")).scalar() == 0
