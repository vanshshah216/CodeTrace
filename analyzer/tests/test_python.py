from helpers import analyze, links, routes

from codetrace.flows import build_flows

FASTAPI = {
    "backend/app/main.py": """
from fastapi import FastAPI
from app.api import router
from app.config import settings
app = FastAPI()
app.include_router(router, prefix=settings.API)
""",
    "backend/app/config.py": """
class Settings:
    API: str = "/api/v1"
settings = Settings()
""",
    "backend/app/api/__init__.py": """
from fastapi import APIRouter
from app.api import users
router = APIRouter()
router.include_router(users.router, prefix="/users")
""",
    "backend/app/api/users.py": """
from typing import Annotated
from fastapi import APIRouter, Depends
from app.service import UserService
from app.deps import CurrentUser, admin_only
router = APIRouter()

@router.get("/{user_id}")
async def read_user(user_id: int, me: CurrentUser):
    service = UserService()
    return service.find(user_id)

@router.delete("/{user_id}", dependencies=[Depends(admin_only)])
def remove(user_id: int, service: UserService = Depends()):
    return service.missing(user_id)
""",
    "backend/app/deps.py": """
from typing import Annotated
from fastapi import Depends
from app.models import User
def get_user() -> User: ...
CurrentUser = Annotated[User, Depends(get_user)]
def admin_only(user: CurrentUser): ...
""",
    "backend/app/models.py": """
from sqlmodel import SQLModel
class User(SQLModel, table=True):
    id: int
""",
    "backend/app/service.py": """
from sqlmodel import select
from app.models import User
class Base:
    def log(self): ...
class UserService(Base):
    def __init__(self, session): self.session = session
    def find(self, id):
        self.log()
        return self.session.exec(select(User).where(User.id == id)).first()
""",
}


def test_fastapi_from_route_to_database():
    project = analyze(FASTAPI)
    found = routes(project)
    assert set(found) == {("GET", "/api/v1/users/{user_id}"), ("DELETE", "/api/v1/users/{user_id}")}
    assert all(r.confidence == "exact" for r in found.values())
    users, service = "backend/app/api/users.py::", "backend/app/service.py::"
    assert (users + "read_user", service + "UserService.find") in links(project, "calls")
    assert (service + "UserService.find", service + "Base.log") in links(project, "calls")
    assert (users + "read_user", "backend/app/deps.py::CurrentUser") in links(project, "depends")
    assert ("backend/app/deps.py::CurrentUser", "backend/app/deps.py::get_user") in links(project, "depends")
    get = next(f for f in build_flows(project) if f.route.method == "GET")
    assert [(op.action, op.target) for op in get.data] == [("read", "User")]
    delete = next(f for f in build_flows(project) if f.route.method == "DELETE")
    assert delete.guards == ["backend/app/deps.py::admin_only"]


def test_a_missing_method_is_reported_not_invented():
    project = analyze(FASTAPI)
    assert any(u.text == "service.missing" and u.reason == "not-found" for u in project.unresolved)


def test_flask_blueprint_prefix():
    project = analyze({
        "app.py": "from flask import Flask\nfrom views import bp\n"
                  "def create():\n    app = Flask(__name__)\n    app.register_blueprint(bp, url_prefix='/shop')\n",
        "views.py": "from flask import Blueprint\nbp = Blueprint('x', __name__, url_prefix='/old')\n"
                    "@bp.route('/items/<int:id>', methods=['GET', 'POST'])\ndef items(id): pass\n",
    })
    assert set(routes(project)) == {("GET", "/shop/items/<int:id>"), ("POST", "/shop/items/<int:id>")}


def test_names_in_scope_are_not_confused_with_imports():
    project = analyze({
        "a.py": "def save(): ...\n",
        "b.py": "from a import save\ndef run(save):\n    save()\ndef other():\n    save()\n",
    })
    assert links(project, "calls") == {("b.py::other", "a.py::save")}


def test_sql_strings():
    project = analyze({"a.py": "def f(cur, id):\n    cur.execute(f'DELETE FROM users WHERE id = {id}')\n"
                               "    cur.execute('select * from orders')\n    d.get('update')\n"})
    assert [(o.action, o.target) for o in project.db_ops] == [("delete", "users"), ("read", "orders")]


def test_flask_methods_in_a_tuple_and_an_unregistered_blueprint():
    project = analyze({
        "app.py": "from flask import Flask\nfrom shop import views\napp = Flask(__name__)\n"
                  "app.register_blueprint(views.bp)\n",
        "shop/__init__.py": "",
        "shop/views.py": "from flask import Blueprint\nbp = Blueprint('x', __name__)\n"
                         "@bp.route('/a', methods=('POST',))\ndef a(): pass\n",
        "lost.py": "from flask import Blueprint\nbp = Blueprint('y', __name__)\n@bp.route('/b')\ndef b(): pass\n",
    })
    found = routes(project)
    assert found["POST", "/a"].confidence == "exact"
    assert found["GET", "/b"].confidence == "likely"  # nothing registers it, so its prefix is unknown


def test_cls_creates_an_object_of_the_class():
    project = analyze({"a.py": "class A:\n    @classmethod\n    def make(cls):\n        x = cls()\n        x.save()\n"
                               "    def save(self): ...\n"})
    assert ("a.py::A.make", "a.py::A.save") in links(project, "calls")


def test_access_checks_written_as_decorators_guard_the_route():
    project = analyze({
        "app.py": "from flask import Flask\nfrom rules import permission_required\napp = Flask(__name__)\n"
                  "@app.route('/a')\n@permission_required('admin')\ndef a(): pass\n",
        "rules.py": "def permission_required(name):\n    def wrap(f): return f\n    return wrap\n",
    })
    assert ("app.py::a", "rules.py::permission_required") in links(project, "decorates")
    assert (routes(project)["GET", "/a"].id, "rules.py::permission_required") in links(project, "middleware")


def test_app_passed_to_a_setup_function():
    project = analyze({
        "main.py": "from fastapi import FastAPI\nfrom setup import add\ndef create():\n    app = FastAPI()\n    add(target=app)\n",
        "setup.py": "from users import router\ndef add(target):\n    target.include_router(router, prefix='/users')\n",
        "users.py": "from fastapi import APIRouter\nrouter = APIRouter()\n@router.get('/{id}')\ndef one(id: int): ...\n",
    })
    assert routes(project)["GET", "/users/{id}"].confidence == "exact"


def test_a_test_folder_that_mirrors_the_source_is_not_imported():
    files = {"core/auth.py": "def check(): ...\n", "tests/__init__.py": "", "tests/core/__init__.py": "",
             "tests/core/auth.py": "", "tests/core/test_auth.py": "from core.auth import check\ncheck()\n"}
    assert ("tests/core/test_auth.py::", "core/auth.py::check") in links(analyze(files))


def test_trigger_names_its_table():
    sql = "CREATE TRIGGER t BEFORE UPDATE ON users FOR EACH ROW EXECUTE PROCEDURE f();"
    project = analyze({"a.py": f'def up(op):\n    op.execute("{sql}")\n'})
    assert [(o.action, o.target) for o in project.db_ops] == [("write", "users")]


def test_functions_that_run_before_every_request():
    project = analyze({"app.py": "from flask import Flask, Blueprint\napp = Flask(__name__)\nbp = Blueprint('b', __name__)\n"
                                 "app.register_blueprint(bp)\n@bp.before_request\ndef check(): ...\n"
                                 "@bp.route('/a')\ndef a(): ...\n@app.route('/b')\ndef b(): ...\n"})
    assert links(project, "middleware") == {("route::GET /a", "app.py::check")}


def test_a_variable_made_from_itself_does_not_loop():
    for source in ("import pandas as pd\ndf = pd.read_csv('x')\ndf = df.dropna()\n", "df = df.dropna()\n", "a = b.c()\nb = a.d()\n"):
        assert analyze({"app.py": source}).edges == []


def test_a_variable_that_names_itself_as_its_type():
    """Valid Python. It used to send the search for the type in circles."""
    for source in ("x: x = 1\ndef show():\n    return x.y()\n", "a: b = 1\nb: a = 2\ndef show():\n    return a.y() + b.z()\n"):
        assert "app.py::show" in analyze({"app.py": source}).symbols
