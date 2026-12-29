from codetrace.discover import spring_prefix
from codetrace.questions import Evidence, Question
from codetrace.quiz import explain, is_right, pick, read_reply, run, show


def question(kind="handler", type="single", answer=(1,), level=1, about=(), prompt="Which?", id="x"):
    return Question(kind, "api", level, type, prompt, ["a", "b", "c", "d"], list(answer), "Because.",
                    [Evidence("a.js", 3, "code")], about=list(about), id=id)


def test_replies():
    single, multi, order = question(), question(type="multi", answer=(0, 2)), question(type="order", answer=(2, 0, 1, 3))
    assert read_reply(single, " b ") == [1] and is_right(single, [1]) and not is_right(single, [0])
    assert read_reply(single, "ab") is None and read_reply(single, "z") is None and read_reply(single, "") is None
    assert is_right(multi, read_reply(multi, "C, a")) and not is_right(multi, [0]) and not is_right(multi, [0, 1, 2])
    assert is_right(order, read_reply(order, "c > a > b > d")) and not is_right(order, [0, 1, 2, 3])
    assert read_reply(order, "cab") is None and read_reply(order, "caab") is None


def test_pick_mixes_kinds_and_avoids_repeats():
    pool = [question("handler", about=[f"r{i}"], id=f"h{i}") for i in range(9)] + [
        question("checks", level=2, about=["r1"], id="c1"), question("checks", level=2, about=["s"], id="c2")]
    chosen = pick(pool, 4, seed=1)
    assert [q.kind for q in chosen] == ["handler", "handler", "checks", "checks"] and len({q.id for q in chosen}) == 4
    assert [q.id for q in pick(pool, 4, seed=1)] == [q.id for q in chosen]
    assert len(pick(pool, 99)) == len(pool)


def test_a_session():
    replies, said = iter(["huh", "b", "a", "s", "q"]), []
    assert run([question() for _ in range(5)], ask=lambda _: next(replies), say=said.append) == (1, 2)
    assert any("Score: 1 of 2" in line for line in said)


def test_code_cannot_control_the_terminal():
    hostile = question(prompt="\x1b[2J\x1b]0;owned\x07Which?")
    assert "\x1b" not in show(hostile) + explain(hostile) and "\x07" not in show(hostile)


def test_code_cannot_look_different_from_what_it_does():
    trick = question(prompt="if admin:  # \u202e\u2066 only for the owner\u2069")  # see trojansource.codes
    assert show(trick).count("if admin:  #  only for the owner") == 1


def test_spring_paths_in_settings():
    assert spring_prefix("server.port=1\nserver.servlet.context-path = /api\n", True) == "/api"
    assert spring_prefix("server:\n  servlet:\n    context-path: '/shop/v1' # base\nother:\n  servlet:\n    context-path: /no\n", False) == "/shop/v1"
    assert spring_prefix("server.contextPath: /old\nspring:\n  mvc:\n    servlet:\n      path: /web\n", False) == "/old/web"
    assert spring_prefix("spring.datasource.password=secret\n", True) == "/"
