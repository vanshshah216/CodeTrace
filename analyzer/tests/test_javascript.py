from helpers import analyze, links, routes

from codetrace.flows import build_flows

MERN = {
    "server/index.js": """
const express = require('express');
const userRoutes = require('./routes/users');
const { protect } = require('./middleware/auth');
const app = express();
app.use(express.json());
app.use('/api/users', userRoutes);
app.get('/health', (req, res) => { res.send('ok') });
app.use('/api/orders', protect, require('./routes/orders'));
""",
    "server/routes/users.js": """
const router = require('express').Router();
const express = require('express');
const r = express.Router();
const { getUser, createUser } = require('../controllers/users');
const { protect, admin } = require('../middleware/auth');
r.get('/:id', protect, getUser);
r.route('/').post(protect, admin, createUser);
module.exports = r;
""",
    "server/routes/orders.js": """
const express = require('express');
const router = express.Router();
const ctrl = require('../controllers/orders');
router.get('/', ctrl.list);
module.exports = router;
""",
    "server/controllers/orders.js": "exports.list = async (req, res) => { res.json([]) };",
    "server/controllers/users.js": """
const asyncHandler = require('express-async-handler');
const User = require('../models/user');
const getUser = asyncHandler(async (req, res) => {
  const user = await User.findById(req.params.id);
  res.json(user);
});
const createUser = asyncHandler(async (req, res) => {
  const user = new User(req.body);
  await user.save();
});
module.exports = { getUser, createUser };
""",
    "server/middleware/auth.js": "const protect = (req, res, next) => next();\nconst admin = (req, res, next) => next();\n"
                                 "module.exports = { protect, admin };",
    "server/models/user.js": "const mongoose = require('mongoose');\nconst schema = new mongoose.Schema({});\n"
                             "module.exports = mongoose.model('User', schema);",
    "client/src/api.js": """
import axios from 'axios';
const api = axios.create({ baseURL: process.env.REACT_APP_API || 'http://localhost:5000/api' });
export const fetchUser = (id) => api.get(`/users/${id}`);
export const addUser = (data) => api.post('/users', data);
""",
    "client/src/Profile.jsx": """
import React, { useEffect } from 'react';
import { fetchUser, addUser } from './api';
export default function Profile({ id }) {
  useEffect(() => { fetchUser(id) }, [id]);
  const handleSave = async () => { await addUser({ id }) };
  return <button onClick={handleSave}>Save</button>;
}
""",
    "client/src/App.jsx": "import Profile from './Profile';\nexport default function App() { return <Profile id={1} />; }",
}


def test_express_routes_with_mounts_and_middleware():
    project = analyze(MERN)
    found = routes(project)
    assert set(found) == {("GET", "/api/users/:id"), ("POST", "/api/users"), ("GET", "/health"), ("GET", "/api/orders")}
    auth = "server/middleware/auth.js::"
    guards = links(project, "middleware")
    assert {(found["POST", "/api/users"].id, auth + "protect"), (found["POST", "/api/users"].id, auth + "admin"),
            (found["GET", "/api/orders"].id, auth + "protect")} <= guards
    assert found["GET", "/api/orders"].handler == "server/controllers/orders.js::list"


def test_click_to_database():
    project = analyze(MERN)
    flow = next(f for f in build_flows(project) if f.route.method == "POST")
    assert flow.confidence == "exact"
    assert [(e.src.split("::")[1], e.kind) for e in flow.ui] == [
        ("App", "renders"), ("Profile", "event"), ("Profile.handleSave", "calls")]
    assert [(op.action, op.target) for op in flow.data] == [("write", "User")]


def test_axios_verbs_are_not_routes():
    project = analyze({"a.js": "import Axios from 'axios';\nAxios.get('/x');\nAxios.post('/y', () => 1);"})
    assert project.routes == [] and [(c.method, c.url) for c in project.http_calls] == [("GET", "/x"), ("POST", "/y")]


def test_fetch_wrappers_and_constants():
    project = analyze({
        "lib/http.ts": """
import { API } from './config';
export async function request(path: string, options = {}) {
  return fetch(`${API}${path}`, { headers: {}, ...options });
}
export const get = (path: string) => request(path);
""",
        "lib/config.ts": "export const API = import.meta.env.VITE_API ?? 'http://localhost:3000/api';",
        "page.tsx": """
import { request, get } from '@/lib/http';
export function Page({ id }) {
  get('/items');
  request(`/items/${id}?full=1`, { method: 'DELETE' });
  return null;
}
""",
    })
    assert {(c.method, c.url) for c in project.http_calls} == {
        ("GET", "//localhost:3000/api/items"), ("DELETE", "//localhost:3000/api/items/{}?full=1")}


def test_next_route_handlers():
    project = analyze({
        "src/app/(shop)/api/items/[id]/route.ts":
            "import { prisma } from '@/lib/db';\n"
            "export async function GET(req: Request) { return prisma.item.findUnique({}) }\n"
            "export const DELETE = async () => {};",
        "src/lib/db.ts": "import { PrismaClient } from '@prisma/client';\nexport const prisma = new PrismaClient();",
        "pages/api/users/index.js": "export default function handler(req, res) {}",
        "src/app/page.tsx": "export default function Page() { fetch(`/api/items/${1}`); return null }",
    })
    assert set(routes(project)) == {("GET", "/api/items/[id]"), ("DELETE", "/api/items/[id]"), ("ANY", "/api/users")}
    assert project.http_calls[0].route == "route::GET /api/items/[id]" and project.http_calls[0].confidence == "exact"
    assert [(o.action, o.target) for o in project.db_ops] == [("read", "item")]


def test_external_and_ambiguous_calls_are_not_linked():
    project = analyze({
        "s.js": "const express = require('express');\nconst app = express();\napp.get('/v1/charges', (q, s) => s.end());\n"
                "app.get('/a/:x', (q, s) => s.end());\napp.get('/a/:y', (q, s) => s.end());",
        "c.js": "fetch('https://api.stripe.com/v1/refunds');\nfetch('/a/1');\nfetch('/nothing');",
    })
    assert all(c.route is None for c in project.http_calls)
    assert [c.note.split(":")[0] for c in project.http_calls] == [
        "calls an external service", "matches more than one route", "no matching route in this project"]


def test_typescript_classes_fields_and_reexports():
    project = analyze({
        "a/service.ts": "export class Service { constructor(private repo: Repo) {} run() { this.repo.load(); } }\n"
                        "export class Repo { load() {} }",
        "a/index.ts": "export * from './service';",
        "main.ts": "import { Service } from './a';\nconst s = new Service(null);\nfunction go() { s.run(); }",
    })
    assert {("a/service.ts::Service.run", "a/service.ts::Repo.load"), ("main.ts::go", "a/service.ts::Service.run")} <= links(project)


def test_tsconfig_alias_with_comments():
    project = analyze(
        {"web/src/x.ts": "export function f() {}", "web/src/y.ts": "import { f } from '#/x';\nf();"},
        {"web/tsconfig.json": '{ // note\n "compilerOptions": { "baseUrl": ".", "paths": { "#/*": ["./src/*"], } } }'},
    )
    assert ("web/src/y.ts::", "web/src/x.ts::f") in links(project)


def test_routers_mounted_in_a_loop_and_index_files_that_reexport_modules():
    project = analyze({
        "app.js": "const express = require('express');\nconst routes = require('./routes');\nconst app = express();\n"
                  "app.use('/v1', routes);",
        "routes/index.js": """
const express = require('express');
const authRoute = require('./auth');
const docsRoute = require('./docs');
const router = express.Router();
const main = [{ path: '/auth', route: authRoute }];
const dev = [{ path: '/docs', route: docsRoute }];
main.forEach((route) => { router.use(route.path, route.route); });
if (process.env.DEV) { dev.forEach((route) => { router.use(route.path, route.route); }); }
module.exports = router;
""",
        "routes/auth.js": "const express = require('express');\nconst { authController } = require('../controllers');\n"
                          "const router = express.Router();\nrouter.post('/login', authController.login);\nmodule.exports = router;",
        "routes/docs.js": "const router = require('express').Router();\nrouter.get('/', (q, s) => s.end());\nmodule.exports = router;",
        "controllers/index.js": "module.exports.authController = require('./auth');",
        "controllers/auth.js": "const ApiError = require('../ApiError');\n"
                               "const login = () => { throw new ApiError(401) };\nmodule.exports = { login };",
        "ApiError.js": "class ApiError extends Error {}\nmodule.exports = ApiError;",
    })
    found = routes(project)
    assert set(found) == {("POST", "/v1/auth/login"), ("GET", "/v1/docs")}
    assert found["POST", "/v1/auth/login"].handler == "controllers/auth.js::login"
    assert found["POST", "/v1/auth/login"].confidence == "exact"
    assert ("controllers/auth.js::login", "ApiError.js::ApiError") in links(project, "creates")


def test_a_router_that_is_never_mounted_is_not_certain():
    project = analyze({"r.js": "const router = require('express').Router();\nrouter.get('/x', (q, s) => s.end());"})
    assert routes(project)["GET", "/x"].confidence == "likely"


def test_a_component_that_shares_its_name_with_an_interface():
    project = analyze({"a.tsx": "interface Box { x: number }\nexport const Box: FC<Box> = () => null;\n"
                                "export function Page() { return <Box x={1} /> }"})
    assert ("a.tsx::Page", "a.tsx::Box#2") in links(project, "renders")


def test_an_empty_fallback_does_not_make_a_url_known():
    project = analyze({"a.js": "const url = signed() || '';\nfetch(url);"})
    assert project.http_calls[0].note == "URL is not known"


def test_request_helper_that_takes_one_options_object():
    project = analyze({
        "util.js": "import { API_BASE_URL } from './constants';\n"
                   "const request = (options) => { return fetch(options.url, options); };\n"
                   "export function vote(data) { return request({ url: API_BASE_URL + '/polls/' + data.id + '/votes', method: 'POST' }); }",
        "constants.js": "export const API_BASE_URL = 'http://localhost:8080/api';",
        "Polls.java": "@RestController @RequestMapping(\"/api/polls\") class Polls { @PostMapping(\"/{id}/votes\") void vote() {} }",
    })
    assert [(c.method, c.route, c.confidence) for c in project.http_calls] == [
        ("POST", "route::POST /api/polls/{id}/votes", "exact")]


def test_app_passed_to_required_route_files():
    project = analyze({
        "server.js": "const express = require('express');\nconst app = express();\nrequire('./users')(app);",
        "users.js": "const router = require('express').Router();\nrouter.get('/:id', (q, s) => s.end());\n"
                    "module.exports = (server) => { server.use('/users', router); server.post('/x', (q, s) => s.end()); };",
    })
    assert {k: r.confidence for k, r in routes(project).items()} == {("GET", "/users/:id"): "exact", ("POST", "/x"): "exact"}


def test_a_parameter_inside_a_path_is_a_value_not_a_url():
    project = analyze({"a.js": """
import axios from 'axios';
export const getOne = (id) => axios.get(`/api/items/${id}`);
export const save = (item) => async () => { await axios.put(`/api/items/${item.id}`, item); };
const send = (endpoint) => fetch(`/api/${endpoint}`);
getOne(someId); send('users');
"""})
    assert {(c.caller.split("::")[1], c.method, c.url) for c in project.http_calls} == {
        ("getOne", "GET", "/api/items/{}"), ("save", "PUT", "/api/items/{}"), ("", "GET", "/api/users")}


def test_a_variable_that_changes_is_not_a_constant():
    project = analyze({"a.js": """
let base = '/api/a';
function pick() { base = '/api/b'; }
function one() { fetch(base); }
function two(q) { let url = '/api/c'; if (q) { url = other(); } fetch(url); }
function three(q) { let url = '/api/d'; if (q) { url += '?q=' + q; } fetch(url); }
"""})
    assert [(c.url, c.note.split(" in ")[0]) for c in project.http_calls] == [
        ("", "URL is not known"), ("", "URL is not known"), ("/api/d", "no matching route")]


def test_middleware_that_cannot_be_identified_is_recorded_as_a_gap():
    project = analyze({
        "app.js": "const express = require('express');\nconst cors = require('cors');\nconst { auth, admin } = require('./auth');\n"
                  "const app = express();\napp.use(cors());\napp.get('/a', auth, (q, s) => s.end());\n"
                  "app.use((req, res, next) => next());\napp.get('/b', [auth, admin], (q, s) => s.end());\n"
                  "app.get('/c', pick(), (q, s) => s.end());",
        "auth.js": "const auth = (q, s, n) => n();\nconst admin = (q, s, n) => n();\nmodule.exports = { auth, admin };",
    })
    found = {r.pattern: r for r in project.routes}
    assert found["/a"].gaps == []  # cors is a library
    assert found["/b"].gaps == ["an inline function"]
    assert found["/c"].gaps == ["an inline function", "pick"]
    assert {(s, d.split("::")[1]) for s, d in links(project, "middleware")} == {
        ("route::GET /a", "auth"), ("route::GET /b", "auth"), ("route::GET /b", "admin")}


def test_routes_remember_their_own_path_and_where_they_are_mounted():
    route = routes(analyze(MERN))["GET", "/api/users/:id"]
    assert (route.own, route.mounts) == ("/:id", [("server/index.js", 7, "/api/users")])


def test_unfinished_code_does_not_hide_the_rest():
    for broken in ("function f(", "const f = function", "class A", "class A {\n b(", "const = 1;", "let {"):
        project = analyze({"a.js": f"const app = require('express')();\napp.get('/x', h);\nfunction h() {{}}\n{broken}"})
        assert routes(project) and not project.skipped, broken


def test_a_chain_over_several_lines_is_proven_by_the_line_with_the_name():
    files = {
        "models.js": "const m = require('mongoose');\nexports.User = m.model('User', new m.Schema({}));\n",
        "app.js": "const express = require('express');\nconst { User } = require('./models');\nconst router = express.Router();\n"
                  "const guard = (req, res, next) => next();\nconst remove = async (req, res) => {\n  await User\n    .find({})\n    .sort('name');\n};\n"
                  "router\n  .route('/users/:id')\n  .get(remove)\n  .delete(guard, remove);\nconst app = express();\napp.use('/api', router);\n",
    }
    project = analyze(files)
    assert {r.method: r.line for r in project.routes} == {"GET": 12, "DELETE": 13}
    assert {(o.action, o.line) for o in project.db_ops} == {("read", 7)}
