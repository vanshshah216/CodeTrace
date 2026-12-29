"""Each test process gets a database of its own. API and workers log in with their real, limited roles."""

import io
import json
import os
import secrets
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer

import psycopg
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

SERVER = os.environ.get("CODETRACE_TEST_DB", "postgres:test@127.0.0.1:55432")
NAME = f"test_{os.environ.get('CODETRACE_TEST_NAME', '')}{os.environ.get('PYTEST_XDIST_WORKER', 'one')}"
PASSWORDS = {"api": "api-test", "online": "online-test", "offline": "offline-test"}
ORIGIN = "http://localhost:3000"
GOOD = "correct horse battery"


def address(user: str, driver: str = "postgresql+psycopg") -> str:
    login = f"codetrace_{user}:{PASSWORDS[user]}" if user in PASSWORDS else SERVER.rsplit("@", 1)[0]
    return f"{driver}://{login}@{SERVER.rsplit('@', 1)[1]}/{NAME}"


from codetrace_server.security import new_seal

PRIVATE, PUBLIC = new_seal()
os.environ |= {"DATABASE_URL": address("owner"), "ORIGIN": ORIGIN, "SEAL_PUBLIC_KEY": PUBLIC, "SEAL_PRIVATE_KEY": PRIVATE, "PROXIES": "1",
               "OLLAMA_URL": "http://127.0.0.1:9"}

from fastapi.testclient import TestClient

from codetrace_server import config, db, jobs, setup, worker
from codetrace_server.main import create_app

FILES = {
    "app.js": """const express = require('express');
const { protect, admin } = require('./auth');
const { show, change, remove } = require('./products');
const { list, create } = require('./orders');
const app = express();
app.get('/api/orders', protect, list);
app.post('/api/orders', protect, create);
app.get('/api/products', show);
app.put('/api/products/:id', protect, admin, change);
app.delete('/api/products/:id', protect, admin, remove);
""",
    "auth.js": """const jwt = require('jsonwebtoken');
const { User } = require('./models');
const protect = async (req, res, next) => {
  const found = jwt.verify(req.headers.authorization, 'SHOULD-NOT-BE-SEEN');
  req.user = await User.findById(found.id);
  next();
};
const admin = (req, res, next) => {
  if (!req.user.isAdmin) return res.status(403).end();
  next();
};
module.exports = { protect, admin };
""",
    "orders.js": """const { Order } = require('./models');
const { takeStock } = require('./stock');
const list = async (req, res) => { res.json(await Order.find({})); };
const create = async (req, res) => {
  await takeStock(req.body.items);
  res.json(await Order.create(req.body));
};
module.exports = { list, create };
""",
    "products.js": """const { Product } = require('./models');
const show = async (req, res) => { res.json(await Product.find({})); };
const change = async (req, res) => { res.json(await Product.findByIdAndUpdate(req.params.id, req.body)); };
const remove = async (req, res) => { await Product.findByIdAndDelete(req.params.id); res.end(); };
module.exports = { show, change, remove };
""",
    "stock.js": """const { Product } = require('./models');
const takeStock = async (items) => {
  await Product.updateOne({ id: items[0] }, { $inc: { stock: -1 } });
};
module.exports = { takeStock };
""",
    "models.js": """const mongoose = require('mongoose');
exports.Order = mongoose.model('Order', new mongoose.Schema({}));
exports.Product = mongoose.model('Product', new mongoose.Schema({}));
exports.User = mongoose.model('User', new mongoose.Schema({}));
""",
}


def zipped(files: dict[str, str] = FILES) -> bytes:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as bundle:
        for path, text in files.items():
            bundle.writestr(path, text)
    return data.getvalue()


@pytest.fixture(scope="session")
def database():
    with psycopg.connect(address("owner", "postgresql").rsplit("/", 1)[0] + "/postgres", autocommit=True) as admin:
        admin.execute(f"drop database if exists {NAME} with (force)")
        admin.execute(f"create database {NAME}")
        admin.execute("select pg_advisory_lock(1)")  # the roles are shared by all test processes
        setup.upgrade()
        setup.set_rights(PASSWORDS)
        admin.execute("select pg_advisory_unlock(1)")
    engines = {user: create_engine(address(user)) for user in ("owner", *PASSWORDS)}
    yield {user: sessionmaker(engine, expire_on_commit=False) for user, engine in engines.items()}
    for engine in engines.values():
        engine.dispose()


@pytest.fixture
def roles(database, monkeypatch):
    """The API works as `api`. A worker gets its own role in `work`."""
    monkeypatch.setenv("DATABASE_URL", address("api"))
    config.settings.cache_clear()
    db.sessions.cache_clear()
    yield database
    db.sessions().kw["bind"].dispose()
    db.sessions.cache_clear()
    config.settings.cache_clear()
    with database["owner"]() as owner:
        owner.execute(db.User.__table__.delete())
        owner.execute(db.Rate.__table__.delete())
        owner.commit()


class Person:
    """A browser with an account."""

    def __init__(self, app, name: str):
        self.http = TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN}, raise_server_exceptions=False)
        self.name = name

    def __call__(self, method: str, path: str, status: int | None = None, **more):
        reply = self.http.request(method, f"/api{path}", **more)
        if status is not None:
            assert reply.status_code == status, f"{method} {path}: {reply.status_code} {reply.text[:300]}"
        return reply.json() if reply.content else None

    def signup(self):
        return self("POST", "/auth/signup", 201, json={"name": self.name, "password": GOOD})

    def project(self, files: dict[str, str] = FILES) -> str:
        return self("POST", "/projects/upload?name=shop.zip", 202, content=zipped(files))["id"]


@pytest.fixture
def app(roles):
    return create_app()


@pytest.fixture
def visitor(app):
    return Person(app, "nobody")


@pytest.fixture
def ada(app):
    person = Person(app, "Ada-" + secrets.token_hex(3))
    person.signup()
    return person


@pytest.fixture
def bob(app):
    person = Person(app, "Bob-" + secrets.token_hex(3))
    person.signup()
    return person


@pytest.fixture
def work(roles, monkeypatch):
    """Do all waiting jobs of one queue. Returns how each one ended."""

    def run(queue: str) -> list[str]:
        monkeypatch.setattr(worker, "sessions", lambda: roles[queue])
        ended = []
        while True:
            with roles[queue]() as session:
                job = jobs.borrow(session, queue, "tester")
            if not job:
                return ended
            ended.append(worker.do(job))

    return run


@pytest.fixture
def shop(ada, work):
    """The number of an analyzed project of Ada."""
    number = ada.project()
    assert work("offline") == ["done"]
    return number


class FakeAi:
    def __init__(self):
        self.got, self.replies = [], []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["content-length"])))
                fake.got.append((self.headers["authorization"], body))
                reply = fake.replies.pop(0) if len(fake.replies) > 1 else fake.replies[0]
                status = reply if isinstance(reply, int) else 200
                text = json.dumps({"choices": [{"message": {"content": json.dumps(reply)}}]}).encode()
                self.send_response(status)
                self.send_header("content-length", str(len(text)))
                self.end_headers()
                self.wfile.write(text)

            def log_message(self, *_):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


@pytest.fixture
def ai(monkeypatch):
    """Takes the place of Groq."""
    import dataclasses

    fake = FakeAi()
    monkeypatch.setitem(worker.SERVICES, "groq", dataclasses.replace(worker.SERVICES["groq"], url=fake.url))
    yield fake
    fake.server.shutdown()
    fake.server.server_close()
