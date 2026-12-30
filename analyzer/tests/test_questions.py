"""Every answer key here was worked out by hand from the small project above it."""

from codetrace.analyze import read_workspace
from codetrace.matching import choose
from codetrace.questions import build_questions

SHOP = {
    "server/index.js": """const express = require('express');
const { protect } = require('./auth');
const app = express();
app.use('/api/users', require('./users'));
app.use('/api/orders', protect, require('./orders'));
app.get('/health', (req, res) => res.end());
""",
    "server/auth.js": """const protect = (req, res, next) => { next(); };
const admin = (req, res, next) => { next(); };
module.exports = { protect, admin };
""",
    "server/users.js": """const router = require('express').Router();
const { protect, admin } = require('./auth');
const { profile, getUser, removeUser, addUser } = require('./userController');
router.get('/profile', protect, profile);
router.get('/:id', protect, getUser);
router.delete('/:id', protect, admin, removeUser);
router.post('/', addUser);
module.exports = router;
""",
    "server/orders.js": """const router = require('express').Router();
const { list, create } = require('./orderController');
router.get('/', list);
router.post('/', create);
module.exports = router;
""",
    "server/models.js": """const mongoose = require('mongoose');
const User = mongoose.model('User', new mongoose.Schema({}));
const Order = mongoose.model('Order', new mongoose.Schema({}));
const Coupon = mongoose.model('Coupon', new mongoose.Schema({}));
module.exports = { User, Order, Coupon };
""",
    "server/userController.js": """const { User, Coupon } = require('./models');
const profile = async (req, res) => { res.json(await User.findById(req.user.id)); };
const getUser = async (req, res) => { res.json(await User.findById(req.params.id)); };
const removeUser = async (req, res) => {
  const user = await User.findById(req.params.id);
  if (user === null) {
    return res.status(404).end();
  }
  await user.remove();
  res.json({ removed: true });
};
const addUser = async (req, res) => {
  const user = new User(req.body);
  await user.save();
  await Coupon.create({ user: user._id });
  res.json(user);
};
module.exports = { profile, getUser, removeUser, addUser };
""",
    "server/orderController.js": """const { Order } = require('./models');
const list = async (req, res) => { res.json(await Order.find()); };
const create = async (req, res) => { res.json(await Order.create(req.body)); };
module.exports = { list, create };
""",
    "client/api.js": """import axios from 'axios';
export const signUp = (data) => axios.post('/api/users', data);
export const loadProfile = () => axios.get('/api/users/profile');
export const placeOrder = (data) => axios.post('/api/orders', data);
export const loadOrders = () => axios.get('/api/orders');
""",
    "client/Pages.jsx": """import { signUp, loadProfile, placeOrder, loadOrders } from './api';
export function SignUp() { const submit = async () => { await signUp({}); }; return <form onSubmit={submit} />; }
export function Profile() { const show = () => { loadProfile(); }; return <button onClick={show} />; }
export function Cart() { const order = () => { placeOrder({}); }; return <button onClick={order} />; }
export function Orders() { const refresh = () => { loadOrders(); }; return <button onClick={refresh} />; }
""",
}


def build(files):
    space = read_workspace({path: text.encode() for path, text in files.items()})
    return space, build_questions(space)


SPACE, QUESTIONS = build(SHOP)


def keys(kind, questions=QUESTIONS):
    """prompt -> the text of the right options"""
    return {q.prompt: [q.options[i] for i in q.answer] for q in questions if q.kind == kind}


def one(kind, *parts, questions=QUESTIONS):
    found = [q for q in questions if q.kind == kind and all(p in q.prompt + q.code for p in parts)]
    assert len(found) == 1, [q.prompt for q in questions if q.kind == kind]
    return found[0], [found[0].options[i] for i in found[0].answer]


def test_every_question_is_well_formed():
    assert {q.kind for q in QUESTIONS} == {
        "handler", "full path", "matching", "checks", "request", "data change", "sequence", "route order", "renamed path",
        "removed check", "changed line", "table", "reply", "package"}
    for q in QUESTIONS:
        assert len(set(q.options)) == len(q.options) >= 3, q
        assert q.answer and all(0 <= i < len(q.options) for i in q.answer), q
        assert q.type != "single" or len(q.answer) == 1, q
        assert q.evidence and all(e.text for e in q.evidence), q
    assert len({q.id for q in QUESTIONS}) == len(QUESTIONS)


def test_the_same_project_gives_the_same_questions():
    assert [q.to_dict() for q in build(SHOP)[1]] == [q.to_dict() for q in QUESTIONS]


def test_handlers_and_full_paths():
    assert keys("handler")["Which function handles `DELETE /api/users/:id`?"] == ["`removeUser` in userController.js"]
    _, right = one("full path", "router.delete('/:id'")
    assert right == ["`/api/users/:id`"]


def test_matching_follows_registration_order():
    assert one("matching", "GET /api/users/profile")[1] == ["`GET /api/users/profile`"]


def test_checks_include_what_the_router_is_mounted_with():
    found = keys("checks")
    ask = "Which of these functions from your project does `{}` go through before its handler?".format
    assert set(found[ask("DELETE /api/users/:id")]) == {"`protect` in auth.js", "`admin` in auth.js"}
    assert found[ask("GET /api/orders")] == ["`protect` in auth.js"]
    assert found[ask("POST /api/users")] == ["None of these"]


def test_requests_and_their_wrong_options():
    question, right = one("request", "`Cart.order`")
    assert right == ["`POST /api/orders`"]
    assert "`GET /api/orders`" in question.options


def test_data_changes_follow_objects_to_their_model():
    changed = {p.split("`")[1]: set(k) for p, k in keys("data change").items()}
    assert changed == {"DELETE /api/users/:id": {"`User`"}, "POST /api/orders": {"`Order`"}}  # addUser changes 2 of 3: too few wrong options


def test_a_model_changed_by_a_save_hook_is_never_a_wrong_option():
    hook = "const { Coupon } = require('./coupon');\nmongoose.Schema.prototype.pre('save', async function () { await Coupon.create({}); });\n"
    _, questions = build({**SHOP, "server/hook.js": "const mongoose = require('mongoose');\n" + hook})
    assert all("`Coupon`" not in q.options for q in questions if q.kind == "data change")


def test_unknown_writes_block_data_questions():
    changed = SHOP["server/orderController.js"].replace("res.json(await Order.create(req.body));", "await Order.create(req.body); await audit.save();")
    _, questions = build({**SHOP, "server/orderController.js": changed})
    assert not any("POST /api/orders" in p for p in keys("data change", questions))


def test_the_steps_of_a_request_are_in_order():
    right = next(
        [q.options[i] for i in q.answer] for q in QUESTIONS if q.kind == "sequence" and "route::POST /api/orders" in q.about)
    assert right == [
        "`Cart.order` in Pages.jsx runs in the browser",
        "`placeOrder` in api.js runs in the browser",
        "The browser sends `POST /api/orders`",
        "`protect` in auth.js runs on the server",
        "`create` in orderController.js runs on the server",
        "`create` in orderController.js changes `Order` in the database",
    ]


def test_callers():
    _, questions = build({
        "a.py": "def price(x):\n    return x\n\ndef total():\n    return price(1)\n\ndef receipt():\n    return price(2)\n\n"
                "def ship():\n    pass\n\ndef greet():\n    pass\n\ndef log():\n    pass\n"})
    _, right = one("callers", "`price`", questions=questions)
    assert set(right) == {"`total` in a.py", "`receipt` in a.py"}


# --- drills -----------------------------------------------------------------


def test_moving_a_general_route_up_hides_the_fixed_one():
    question, right = one("route order", "GET /api/users/profile")
    assert right == ["`GET /api/users/:id`"] and question.code == "router.get('/:id', protect, getUser);"


def test_renaming_a_mount_breaks_everything_below_it():
    _, right = one("renamed path", "`/api/orders` becomes `/api/order`")
    assert set(right) == {"`placeOrder` in api.js", "`loadOrders` in api.js"}


def test_removing_a_check_shows_the_code_afterwards():
    question, right = one("removed check", "removes `protect` from one place in index.js")
    assert question.code == "app.use('/api/orders', require('./orders'));" and question.level == 3
    assert set(right) == {"`GET /api/orders`", "`POST /api/orders`"}
    question, right = one("removed check", "router.get('/:id', getUser);")
    assert right == ["`GET /api/users/:id`"] and question.level == 2


def test_removing_one_of_several_checks_in_a_chain_says_what_is_left():
    files = {**SHOP, "server/users.js": SHOP["server/users.js"].replace(
        "router.get('/:id', protect, getUser);\nrouter.delete('/:id', protect, admin, removeUser);",
        "router.route('/:id').get(protect, getUser).delete(protect, admin, removeUser);")}
    for q in build(files)[1]:
        if q.kind == "removed check" and "route('/:id')" in q.code and "`protect`" in q.prompt:
            assert q.code == "router.route('/:id').get(getUser).delete(protect, admin, removeUser);"
            assert [q.options[i] for i in q.answer] == ["`GET /api/users/:id`"]
            break
    else:
        raise AssertionError("no question about the chain")


def test_the_changed_line_is_the_one_that_differs():
    question, right = one("changed line", "removeUser")
    row = int(right[0].split()[1].rstrip(":"))
    shown = dict(line.strip().split("  ", 1) for line in question.code.split("\n"))
    original = SHOP["server/userController.js"].split("\n")
    assert [int(n) for n, text in shown.items() if text != original[int(n) - 1]] == [row]


def test_changed_line_options_are_never_comments():
    _, questions = build({"a.py": '''from flask import Flask
app = Flask(__name__)
@app.get("/a")
def a(x, y):
    """Explains a (in words) = more.
    Second line (with brackets)."""
    # a comment (here) = yes
    total = add(x, y)
    if total > 10:
        return big(total)
    left = other(total, x)
    return small(left, y)
'''})
    question, _ = one("changed line", "a.py", questions=questions)
    assert not any("words" in o or "comment" in o or "Second" in o for o in question.options)


def test_drills_leave_the_project_as_it_was():
    before = dict(SPACE.sources)
    changed = SPACE.with_change("server/orders.js", "// nothing")
    assert SPACE.sources == before and changed.sources["server/orders.js"] != before["server/orders.js"]
    assert len(changed.project.routes) == len(SPACE.project.routes) - 2


# --- cases where no question may be asked ------------------------------------


def app(body):
    return {"app.js": "const express = require('express');\nconst app = express();\n" + body}


def test_a_route_hidden_by_an_earlier_one_is_not_used():
    space, questions = build(app("app.get('*', a);\napp.get('/x', b);\napp.get('/y', c);\napp.get('/z', d);\n"
                                 "function a() {}\nfunction b() {}\nfunction c() {}\nfunction d() {}"))
    assert choose(space.project.routes, "GET", "/x").pattern == "/*"
    assert not any("/x" in q.prompt for q in questions if q.kind == "handler")


def test_a_route_inside_an_if_is_not_used():
    _, questions = build(app("if (process.env.DEV) { app.get('/x', b); }\napp.get('/y', c);\napp.get('/z', d);\napp.get('/w', e);\n"
                             "function b() {}\nfunction c() {}\nfunction d() {}\nfunction e() {}"))
    assert {p.split("`")[1] for p in keys("handler", questions)} == {"GET /y", "GET /z", "GET /w"}


def test_no_checks_question_when_some_middleware_is_unknown():
    _, questions = build(app("function auth(q, s, next) { next(); }\napp.get('/a', auth, x);\napp.get('/b', pick(), x);\napp.get('/c', y);\n"
                             "function x() {}\nfunction y() {}\nfunction z() {}\napp.get('/d', z);"))
    assert {p.split("`")[1] for p in keys("checks", questions)} == {"GET /a", "GET /c", "GET /d"}


def test_a_dependency_that_is_built_while_running_blocks_the_question():
    _, questions = build({"a.py": '''from fastapi import FastAPI, Depends
app = FastAPI()
def db(): ...
def settings(): ...
def user(): ...
def checker(role):
    def check(s=Depends(settings)): ...
    return check
@app.get("/a")
def a(d=Depends(db)): ...
@app.get("/b")
def b(c=Depends(checker("admin"))): ...
@app.get("/c")
def c(u=Depends(user), d=Depends(db)): ...
'''})
    assert {p.split("`")[1] for p in keys("checks", questions)} == {"GET /a", "GET /c"}


def test_an_interceptor_that_sends_a_request_is_never_a_wrong_option():
    files = {**SHOP, "client/setup.js": "import axios from 'axios';\nimport { loadOrders } from './api';\n"
                                        "axios.interceptors.response.use((r) => { loadOrders(); return r; });"}
    _, questions = build(files)
    assert all("`GET /api/orders`" not in q.options for q in questions if q.kind == "request" and "Orders" not in q.prompt)


def test_a_write_hidden_in_a_chain_blocks_data_questions():
    changed = SHOP["server/orderController.js"].replace("await Order.create(req.body)", "await Order.create(req.body), await User.find({}).remove()")
    _, questions = build({**SHOP, "server/orderController.js": changed.replace("{ Order }", "{ Order, User }")})
    assert all("`User`" in [q.options[i] for i in q.answer] or "`User`" not in q.options
               for q in questions if q.kind == "data change" and "POST /api/orders" in q.prompt)
