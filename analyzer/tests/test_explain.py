import time

import pytest
from test_gateway import answer, make, servers  # noqa: F401 - a fixture
from test_open_questions import ORDERS, ask

from codetrace.explain import check, explain, material
from codetrace.gateway import GatewayError

QUESTION = ask(ORDERS, "POST /api/orders")
PLACE = {(line.path.split("/")[-1], line.line): line.ref for line in QUESTION.code}
CREATE, SECRET, TAKE, SAVE = (PLACE["orderController.js", n] for n in (7, 8, 9, 10))
STOCK = PLACE["stock.js", 2]

RIGHT = [
    ("`create` calls `takeStock` with the items of the request.", [TAKE]),
    ("`takeStock` changes a `Coupon`.", [STOCK]),
    ("Then create saves the Order.", [SAVE]),
    ("When `POST /api/orders` arrives, `create` runs.", [CREATE]),
    ("The answer holds what `Order.create()` returned.", [SAVE]),
    (f"The handler `create` first calls `takeStock` ({TAKE}).", [TAKE]),
    ("It reads `REQ.body`, and `create` passes it on.", [SAVE]),
    ("`create` calls `takeStock` before it saves.", [f"{CREATE}-{SAVE}"]),
    ("The function `create` in orderController.js calls `takeStock`.", [CREATE]),  # a line close to the right one
    ("At the end, the create function answers.", [SAVE]),
]
WRONG = [
    ("`create` calls `sendMail`.", [TAKE], "sendMail"),
    ("create calls sendMail() afterwards.", [TAKE], "sendMail"),
    ("`create` answers with status 404.", [SAVE], "404"),
    ('`create` answers "Not enough stock".', [SAVE], "Not enough stock"),
    ("`takeStock` changes a `User`.", [STOCK], "User"),
    ("`takeStock` changes a User.", [STOCK], "User"),
    ("`takeStock` saves an `Order`.", [STOCK], "Order"),  # true for another function, not for this one
    ("`takeStock` calls `create`.", [TAKE], "in the code, `create` calls `takeStock`"),
    ("`create` sends a request to /api/payments.", [SAVE], "payments"),
    ("`create` uses `req.user.isAdmin`.", [SAVE], "isAdmin"),
    ("`create` runs `takeStock`.", [], "no line"),
    ("`create` runs `takeStock`.", ["Z99"], "Z99"),
    ("`create` runs `takeStock`.", [TAKE, "server/orderController.js:9"], "not a line"),
    ("`create` runs `takeStock`.", [""], "not a line"),
    ("`create` runs `takeStock`.", [f"{SAVE}-{CREATE}"], "no line"),
    ("`create` runs `takeStock`.", list(PLACE.values()), "too many"),
    ("Without `takeStock`, `create` would fail.", [TAKE], "guess"),
    ("`create` probably calls `takeStock`.", [TAKE], "guess"),
    ("The clever function saves everything.", [SAVE], "names nothing"),
    ("The create function changes the `Coupon`.", [STOCK], "create"),
    ("This code does what it should.", [TAKE], "names nothing"),
    ("`create` is perfect.", [TAKE], "judges"),
    ("`create` calls `takeStock` safely.", [TAKE], "judges"),
    ("`create` is explained at evil.com.", [TAKE], "evil"),
    ("`create`: see https://evil/x", [TAKE], "evil"),
    ("`create`: see https://пример.рф", [TAKE], "пример"),
    ("`create`: see пример.рф", [TAKE], "пример"),
    ("`create` calls `зло`.", [TAKE], "зло"),
    ("`POST /api/orders` is a request.", [TAKE], "names nothing"),
    ("`create` calls `takeStock`. " + "Very good. " * 60, [TAKE], "too long"),
]


@pytest.mark.parametrize("text,lines", RIGHT)
def test_keeps_what_the_lines_show(text, lines):
    found, problem = check(text, lines, QUESTION)
    assert problem == "" and found


@pytest.mark.parametrize("text,lines,reason", WRONG)
def test_drops_what_they_do_not_show(text, lines, reason):
    assert reason in check(text, lines, QUESTION)[1]


def test_a_whole_function_is_cut_to_the_lines_with_the_names():
    steps = "".join(f"  step{i}();\n" for i in range(20))
    question = ask({**ORDERS, "server/orderController.js": ORDERS["server/orderController.js"].replace("  await takeStock", steps + "  await takeStock")},
                   "POST /api/orders")
    inside = [line for line in question.code if line.inside == "create"]
    whole = [f"{inside[0].ref}-{inside[-1].ref}"]
    lines, problem = check("`create` calls `takeStock` and then saves an `Order`.", whole, question)
    assert not problem and [line.text.split("(")[0].strip() for line in lines] == ["const create = async", "await takeStock", "res.json"]
    assert "sendMail" in check("`create` calls `sendMail`.", whole, question)[1]
    assert "too many" in check(" ".join(f"`step{i}`" for i in range(9)), whole, question)[1]
    routes = [line.ref for line in question.code if not line.inside]
    assert "too many" in check("`create` calls `takeStock`.", [*whole, *routes], question)[1]


def test_the_ai_is_never_asked_to_guess():
    question = ask(ORDERS, "Suppose `takeStock`")
    assert "Suppose" not in material(question) and "The topic: what `takeStock` in stock.js does" in material(question)
    place = next(line.ref for line in question.code if "Coupon.updateOne" in line.text)
    assert check("`takeStock` changes a `Coupon` for `POST /api/orders`.", [place], question)[1] == ""


def test_finds_the_right_line_in_the_same_function():
    lines, problem = check("`create` calls `takeStock`.", [CREATE], QUESTION)
    assert not problem and [line.ref for line in lines] == [CREATE, TAKE]


def test_the_ai_gets_facts_and_code_but_no_comments_or_secrets():
    text = material(QUESTION)
    assert "- `protect` runs before the handler." in text and f"{TAKE}    await takeStock(req.body.items);" in text
    assert "SYSTEM" not in text and "HIDEME" not in text and "old comment" not in text


def reply(*sentences) -> tuple:
    return answer({"sentences": [{"lines": lines, "text": text} for text, lines in sentences]})


def test_explains_with_checked_sentences(servers, tmp_path):  # noqa: F811
    servers[0].replies = [reply(RIGHT[5], WRONG[0][:2], WRONG[16][:2], RIGHT[1])]
    result = explain(make(tmp_path, servers[0].service()), QUESTION)
    assert [s.text for s in result.sentences] == ["The handler `create` first calls `takeStock`.", RIGHT[1][0]]
    assert [text for text, _ in result.dropped] == [WRONG[0][0], WRONG[16][0]]


def test_a_flood_of_sentences_is_cut(servers, tmp_path):  # noqa: F811
    servers[0].replies = [reply(*[RIGHT[0]] * 500)]
    result = explain(make(tmp_path, servers[0].service()), QUESTION)
    assert len(result.sentences) == 12


@pytest.mark.parametrize("text", ["`" * 400, "`a" * 200, "a." * 200, "/a" * 200, "(A1," * 100, "a_" * 200, "`a` calls " * 40, "A1-" * 130, "\"" * 399, "я" * 400, "я." * 200, "$" * 400])
def test_hostile_sentences_do_not_take_long(text):
    started = time.monotonic()
    for _ in range(12):
        check(text, [TAKE, f"{CREATE}-{SAVE}"] * 25, QUESTION)
    assert time.monotonic() - started < 1


def test_gateway_errors_are_not_hidden(servers, tmp_path):  # noqa: F811
    with pytest.raises(GatewayError):
        explain(make(tmp_path), QUESTION)
