"""The conversation in the terminal, with a fake AI and typed answers."""

import json

import pytest
from test_gateway import answer, make, servers, waits  # noqa: F401 - three of them are fixtures
from test_grade import CHANGE, CHOICE, QUESTION, reply
from test_open_questions import ORDERS, build

from codetrace import disputes, interview
from codetrace.ai import ai
from codetrace.grade import CONTRADICTED, MISSING, STATED, Mark
from codetrace.interview import Interview

POOL = list(build(ORDERS).values())
FULL = "placeOrder sends it, protect runs first, create handles it, it saves the order, takeStock updates the coupon"
ALL = reply(*[(n, part, STATED) for n, part in enumerate(FULL.split(", "), 1)])


@pytest.fixture
def talk(tmp_path):
    """Runs an interview with these typed lines, and returns everything that was printed."""

    def run(typed: list[str], *questions, gateway=None, pool=()) -> str:
        said: list[str] = []

        def type_next(prompt):
            said.append(prompt)
            if not typed:
                raise EOFError
            return typed.pop(0)

        run.interview = Interview(gateway, list(pool), type_next, said.append, tmp_path / "disputes")
        run.interview.run(list(questions))
        return "\n".join(said)

    return run


def test_without_an_ai_the_facts_come_after_the_answer(talk):
    assert "takeStock" not in talk([], QUESTION)
    assert "takeStock" not in talk(["q"], QUESTION, CHANGE)
    said = talk(["it is saved", "", "Q"], QUESTION, CHANGE)
    assert said.count("proves 5 facts") == 1 and "server/stock.js:2" in said and "proven facts" not in said


def test_a_complete_answer_gets_a_harder_question(talk, servers, tmp_path):  # noqa: F811
    servers[0].replies = [ALL, reply(*[(n, "", MISSING) for n in range(1, 5)])]
    said = talk([FULL, "", "", "x", "", "", "", ""], QUESTION, gateway=make(tmp_path, servers[0].service()), pool=POOL)
    assert "You covered 5 of 5 proven facts." in said and "A harder one" in said and "Suppose `" in said.split("A harder one")[1]
    assert said.count("A harder one") == 1


def test_asks_at_most_two_follow_ups(talk, servers, tmp_path):  # noqa: F811
    first = reply((1, "", MISSING), (2, "anyone can order", CONTRADICTED), (3, "", MISSING), (4, "saves the order", STATED), (5, "", MISSING))
    servers[0].replies = [first, reply((1, "protect runs before", STATED)), reply((1, "", MISSING))]
    said = talk(["anyone can order, and it saves the order", "", "ah, protect runs before", "", "no idea", "", ""],
                QUESTION, gateway=make(tmp_path, servers[0].service()), pool=POOL)
    assert 'Follow-up 1: You said: "anyone can order"' in said and "Follow-up 2: What else does this code change" in said
    assert "Follow-up 3" not in said and "A harder one" not in said
    assert "[Stated after a hint] `protect`" in said and "In this interview you covered 2 of 5" in said
    assert said.count("covered 2 of 5 proven facts, 1 of them after a hint.") == 2
    assert len(servers[0].got) == 3


def test_an_empty_reply_to_a_follow_up_changes_nothing(talk, servers, tmp_path):  # noqa: F811
    servers[0].replies = [reply((1, "", MISSING), (2, "anyone can order", CONTRADICTED), (3, "", MISSING), (4, "", MISSING), (5, "", MISSING))]
    said = talk(["anyone can order", "", "", "", ""], QUESTION, gateway=make(tmp_path, servers[0].service()))
    assert "[Contradicted] `protect`" in said and len(servers[0].got) == 1


def test_a_dispute_no_longer_counts_and_is_saved(talk, servers, tmp_path, monkeypatch, capsys):  # noqa: F811
    servers[0].replies = [reply((1, "create sends the request", CONTRADICTED), (2, "", MISSING), (3, "", MISSING), (4, "saves the order", STATED), (5, "", MISSING))]
    said = talk(["create sends the request, me@example.com saves the order", "", "", "", "d 1", "x", "v", "D 9", "D 2", "", ""],
                QUESTION, gateway=make(tmp_path, servers[0].service()))
    assert "It no longer counts." in said and "That is not possible here" in said and "covered 1 of 4 proven facts" in said
    monkeypatch.setattr(disputes, "FOLDER", tmp_path / "disputes")
    (case,) = disputes.load(tmp_path / "disputes")
    assert case["wrong"] == "verdict" and case["fact"].startswith("`placeOrder`") and case["verdict"] == CONTRADICTED
    assert "example.com" not in json.dumps(case) and "saves the order" in case["answer"]
    (tmp_path / "disputes" / "broken.json").write_text("{", "utf-8")
    (tmp_path / "disputes" / "list.json").write_text("[1]", "utf-8")
    assert ai(["disputes"]) == 0 and "`placeOrder`" in capsys.readouterr().out
    assert ai(["forget"]) == 0 and disputes.load(tmp_path / "disputes") == [] and not list((tmp_path / "disputes").iterdir())


def test_a_dispute_that_cannot_be_saved_still_counts(tmp_path):
    (tmp_path / "file").write_text("x", "utf-8")
    assert disputes.save(Mark(QUESTION.facts[0]), "x", "fact", tmp_path / "file") is False


def test_a_decision_gets_no_verdict_about_its_truth(talk, servers, tmp_path):  # noqa: F811
    text = "it was easy to start with, PostgreSQL is another one"
    servers[0].replies = [reply((1, "easy to start with", STATED), (2, "PostgreSQL is another one", STATED), (3, "", MISSING)), reply((1, "", MISSING))]
    said = talk([text, "", "no idea", "", "e", ""], CHOICE, gateway=make(tmp_path, servers[0].service()))
    assert "2 of 3 points" in said and "only you can judge" in said and "What is a drawback" in said
    assert "proven facts" not in said and "E: explain" not in said


def test_explains_on_request(talk, servers, tmp_path):  # noqa: F811
    place = next(line.ref for line in QUESTION.code if "takeStock(req" in line.text)
    sentences = [{"lines": [place], "text": "`create` calls `takeStock`."}, {"lines": [place], "text": "`create` calls `sendMail`."}]
    servers[0].replies = [ALL, answer({"sentences": sentences})]
    said = talk([FULL, "", "E", ""], QUESTION, gateway=make(tmp_path, servers[0].service()))
    assert "`create` calls `takeStock`." in said and "sendMail" not in said and "can still be wrong" in said and "1 more sentence didn't" in said


@pytest.mark.parametrize("allow,replies,says", [(lambda *_: False, [ALL], "you said no"), (lambda *_: True, [answer("{}")], "wrong form")])
def test_without_a_reply_the_facts_are_shown(talk, servers, waits, tmp_path, allow, replies, says):  # noqa: F811
    servers[0].replies = replies
    said = talk(["x", ""], QUESTION, gateway=make(tmp_path, servers[0].service(), allow=allow))
    assert "Not graded" in said and says in said and "proves 5 facts" in said


def test_stops_anywhere(talk, servers, tmp_path):  # noqa: F811
    servers[0].replies = [reply(*[(n, "", MISSING) for n in range(1, 6)])]
    for number, typed in enumerate((["x", ""], ["x", "", "q"], ["x", "", "", "", "q"], ["x", "", "", "", "d 1"])):
        said = talk(list(typed), QUESTION, CHANGE, gateway=make(tmp_path / str(number), servers[0].service()))
        assert "Suppose" not in said and "covered 0 of 5" in said


def test_a_project_and_an_ai_cannot_control_the_terminal(talk, servers, tmp_path):  # noqa: F811
    hostile = type(QUESTION).from_dict(QUESTION.to_dict())
    hostile.facts[0].text += "\x1b[2J\u202e"
    hostile.facts[1].evidence[0].text += "\x1b]0;x\x07"
    servers[0].replies = [reply((1, "x\x1b[2J", STATED), *[(n, "", MISSING) for n in range(2, 6)])]
    for gateway in (None, make(tmp_path, servers[0].service())):
        assert "\x1b" not in talk(["x\x1b[2J", "", "", "", ""], hostile, gateway=gateway)


def test_the_command(tmp_path, monkeypatch, capsys):
    for path, text in ORDERS.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text, "utf-8")
    assert interview.interview([str(tmp_path), "--facts", "--find", "post /api/orders"]) == 0
    assert "`create` calls `takeStock`" in capsys.readouterr().out
    assert interview.interview([str(tmp_path), "--find", "nothing like this"]) == 1
    assert interview.interview([str(tmp_path), "--ai", "groq"]) == 2 and "GROQ_API_KEY" in capsys.readouterr().err
