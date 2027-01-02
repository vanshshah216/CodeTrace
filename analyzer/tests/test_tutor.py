"""The teacher inside a lesson: what it knows in advance, and what it may say with the words of an AI."""

from types import SimpleNamespace

import pytest
from test_course import SHOP, TINY
from test_course import material as project

from codetrace.course import TEXTS, Course
from codetrace.course.tutor import (
    BUTTONS,
    FORM,
    MOST_MATERIAL,
    OTHER_WORDS,
    TASK,
    names_of,
    prepared,
    repeats,
    reply,
    search,
    told,
)
from codetrace.course.tutor import material as material_for
from codetrace.gateway import MAX_CHARACTERS, RULES
from codetrace.improve import from_facts, improve, material, turned, without_recap
from codetrace.open_questions import Fact, OpenQuestion
from codetrace.questions import Evidence


@pytest.fixture
def shop(tmp_path):
    return Course(project(SHOP, tmp_path)[0])


class Ai:
    """Gives the prepared replies, one after the other."""

    def __init__(self, *replies):
        self.replies, self.asked = list(replies), []

    def ask(self, task, text, schema):
        assert schema is FORM
        self.asked.append(text)
        return SimpleNamespace(data=self.replies.pop(0), service="fake")


def say(*paragraphs, check="And now you?"):
    return {"paragraphs": [{"about": about, "text": text} for about, text in paragraphs], "check": check}


# --- an answer, said better ---------------------------------------------


def test_the_facts_follow_the_lines_of_the_function():
    """In `createOrder`, the stock is taken first and the order is saved afterwards. Nobody should learn it the other way round."""
    def fact(text, path, line, kind="operation"):
        return Fact(text, [Evidence(path, line, "")], kind)

    question = OpenQuestion("request", 1, "What happens?", "", [fact("`protect` runs first.", "auth.js", 30, "guard"), fact("It saves the order.", "order.js", 14),
                                                            fact("It asks the bank.", "pay.js", 2), fact("It takes the stock.", "order.js", 13)])
    assert from_facts(question)["answer"] == "`protect` runs first. It takes the stock. It asks the bank. It saves the order."
    sent = material(question, ["I don't know"], {})
    assert "2. It takes the stock.\n3. It asks the bank. (Its moment isn't known.)\n4. It saves the order.\n" in sent


def test_steps_told_the_wrong_way_round_are_noticed():
    def fact(text, line):
        return Fact(text, [Evidence("order.js", line, "")], "operation")

    question = OpenQuestion("request", 1, "What happens?", "", [fact("`createOrder` can write to `Order`.", 14), fact("`createOrder` calls `takeStock`, which can write to `Product`.", 13)])
    wrong = "`createOrder` saves the `Order`, and after that it calls `takeStock`."
    right = "`createOrder` calls `takeStock` first. After that, it saves the `Order`."
    assert turned(wrong, question) and not turned(right, question)
    assert not turned("`createOrder` saves the `Order` and also calls `takeStock`.", question)  # this names no order
    assert not turned("The server saves it.", question)

    ai = Better(wrong, right)
    assert improve(ai, question, ["..."], {question.facts[0].text: " (Left out.)"})["answer"] == right
    assert "can write to `Order`. (Left out.)" in ai.asked[0] and "comes first: `createOrder` calls `takeStock`" in ai.asked[1]
    assert improve(Better(wrong, wrong), question, ["..."])["service"] == ""  # then the facts are better


class Better(Ai):
    def __init__(self, *answers):
        super().__init__(*({"answer": a, "tip": "x"} for a in answers))

    def ask(self, task, text, schema):
        self.asked.append(text)
        return SimpleNamespace(data=self.replies.pop(0), service="fake")


def test_a_recap_at_the_end_is_cut():
    long = "The browser sends the request. Then `protect` in auth.js checks who it is. " + "After that, `createOrder` takes the stock and saves the order. " * 4
    for recap in ("So the flow is: order, stock, check.", "In short, `api.js` sends it, and everything is saved.", "Overall, it works."):
        assert without_recap(long + recap) == long.strip()
    kept = long + "So the stock can't be wrong. I would add a transaction."  # not the last sentence
    assert without_recap(kept) == kept
    assert without_recap("It sends the order. So it is saved.") == "It sends the order. So it is saved."  # nothing would be left


# --- written in advance -------------------------------------------------


def test_every_lesson_has_simpler_words_and_another_example(shop, tmp_path_factory):
    for course in (shop, Course(project(TINY, tmp_path_factory.mktemp("tiny"))[0])):
        for lesson in course.lessons:
            for form in ("simpler", "again", "another"):
                assert prepared(course, lesson, form), (lesson, form)


def test_another_example_is_a_new_one():
    for text in TEXTS.values():
        if text.parts.get("another"):
            lesson = [" ".join(text.parts[p]) for p in ("example", "start") if text.parts.get(p)]
            assert not repeats(" ".join(text.parts["another"]), lesson), text.name
    for name, parts in OTHER_WORDS.items():
        assert not repeats(" ".join(parts["another"]), [" ".join(parts["simpler"])]), name


def test_why_it_is_in_this_project_comes_from_the_code(shop):
    found = prepared(shop, "middleware", "why")
    assert found[0]["basis"] == "code" and "`protect`" in found[0]["text"]


def test_step_by_step_follows_a_real_request(shop):
    found = prepared(shop, "your-way", "steps")
    assert found[0]["text"].startswith("1. ") and "`POST /api/orders`" in found[0]["text"] and {p["basis"] for p in found} == {"code"}


def test_no_button_fails(shop):
    for lesson in shop.lessons:
        for form, _ in BUTTONS:
            assert all(p["text"] and p["basis"] for p in prepared(shop, lesson, form))
        assert prepared(shop, lesson, "nonsense") == []


# --- a question without an AI -------------------------------------------


@pytest.mark.parametrize(("question", "word"), [("What does await do?", "await"), ("what is a middleware", "handler"), ("difference between PUT and PATCH", "PATCH")])
def test_the_course_can_be_searched(shop, question, word):
    assert word in search(shop, "http", question)[0]["text"]


def test_it_says_nothing_rather_than_something_wrong(shop):
    for question in ("who ate my cake", "", "???", "the a of", "x" * 2000):
        assert search(shop, "http", question) == []


# --- what the AI gets ---------------------------------------------------


def test_the_ai_knows_the_lesson_the_project_and_what_was_said(shop):
    text = material_for(shop, "middleware", "Who checks it?", [{"question": "What is it?", "reply": [{"text": "A station before the answer."}]}])
    for part in ("Who checks it?", "A station before the answer.", "`protect`", "POST /api/orders", "Express", "`next()`"):
        assert part in text, part


def test_the_material_is_never_too_long(shop):
    long = [{"question": "q" * 1000, "reply": [{"text": "r" * 5000}]}] * 30
    for lesson in shop.lessons:
        text = material_for(shop, lesson, "w" * 1000, long)
        assert len(text) <= MOST_MATERIAL and text.endswith("w" * 1000)
    assert MOST_MATERIAL + len(RULES) + len(TASK) + 300 < MAX_CHARACTERS


def test_every_block_can_be_read_to_the_ai(shop):
    for lesson in shop.lessons:
        for block in shop.content(lesson)["blocks"]:
            assert all(isinstance(line, str) for line in told(block)), (lesson, block["kind"])


# --- what it may say ----------------------------------------------------


def names(shop):
    return names_of(shop, ["protect", "create"], list(SHOP))


def test_a_name_that_the_project_does_not_have_is_marked(shop):
    ai = Ai(say(("project", "`protect` runs first in `auth.js`."), ("project", "Then `checkStock` looks at the shelf."), ("general", "A function such as `save()` can call another one."),
                ("general", "You will find it in `src/shelf.js`.")))
    found, service = reply(ai, "material", names(shop), [])
    assert [p["basis"] for p in found] == ["ai", "unsure", "ai", "unsure", "check"] and service == "fake"
    assert found[1]["names"] == ["checkStock"] and found[3]["names"] == ["src/shelf.js"]


def test_an_ai_that_repeats_itself_is_asked_once_more(shop):
    old = "Think of a guard at a door who looks at each ticket before anybody may go in."
    new = "Imagine water in a pipe with a filter. Dirt stays there, and only clean water reaches your glass."
    ai = Ai(say(("general", old)), say(("general", new)))
    found, _ = reply(ai, "material", names(shop), [old])
    assert found[0]["text"] == new and len(ai.asked) == 2 and "Use another picture" in ai.asked[1]
    stubborn = Ai(say(("general", old)), say(("general", old)))
    assert reply(stubborn, "material", names(shop), [old])[0][0]["text"] == old and len(stubborn.asked) == 2


def test_empty_and_endless_replies(shop):
    assert reply(Ai(say(("general", "  "), check=" ")), "m", [], []) == ([], "fake")
    found, _ = reply(Ai(say(*[("general", f"{n} " + "word " * 900) for n in range(50)])), "m", [], [])
    assert len(found) == 9 and all(len(p["text"]) <= 900 for p in found)
