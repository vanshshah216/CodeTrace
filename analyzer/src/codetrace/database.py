"""Find where the code reads and writes data."""

from __future__ import annotations

import re

from .facts import Arg, Call, FileFacts
from .model import DbOp
from .resolve import Resolver

SQL = re.compile(r"^\s*(select|insert|update|delete|with|create|alter|drop|replace|merge)\s+\S", re.IGNORECASE)
SQL_TABLE = re.compile(
    r"\b(?:from|into|update|table(?:\s+if\s+(?:not\s+)?exists)?|join|\bon(?=\s+\w+\s+for\s+each))\s+[`\"\[]?(?!on\b)([\w.]+)",
    re.IGNORECASE,
)
SQL_CALLS = {"execute", "executemany", "query", "queryForObject", "queryForList", "prepare", "run", "all", "get",
             "raw", "exec", "fetch", "fetchrow", "fetchval", "none", "one", "any", "many", "text", "read_sql",
             "$queryRaw", "$executeRaw", "queryRaw", "createQuery", "createNativeQuery"}
SESSIONS = {"session", "db", "database", "s"}
PRISMA = {
    "findMany": "read", "findUnique": "read", "findFirst": "read", "findUniqueOrThrow": "read",
    "findFirstOrThrow": "read", "count": "read", "aggregate": "read", "groupBy": "read", "create": "write",
    "createMany": "write", "update": "write", "updateMany": "write", "upsert": "write", "delete": "delete",
    "deleteMany": "delete",
}
DOCUMENTS = {
    "find": "read", "findOne": "read", "findById": "read", "findAll": "read", "findByPk": "read", "exists": "read",
    "count": "read", "countDocuments": "read", "aggregate": "read", "findAndCountAll": "read", "distinct": "read",
    "create": "write", "insertMany": "write", "insertOne": "write", "updateOne": "write", "updateMany": "write",
    "findByIdAndUpdate": "write", "findOneAndUpdate": "write", "bulkCreate": "write", "update": "write",
    "bulkWrite": "write", "findOrCreate": "write", "upsert": "write", "deleteOne": "delete", "deleteMany": "delete",
    "findByIdAndDelete": "delete", "findOneAndDelete": "delete", "findByIdAndRemove": "delete", "destroy": "delete",
}
PYMONGO = {
    "find_one": "read", "count_documents": "read", "insert_one": "write", "insert_many": "write",
    "update_one": "write", "update_many": "write", "replace_one": "write", "delete_one": "delete",
    "delete_many": "delete", "find_one_and_update": "write", "find_one_and_delete": "delete",
}
# `db.insert(users)`: the table is the value in the brackets, and it was made with pgTable("users", ...).
DRIZZLE = {"from": "read", "leftJoin": "read", "innerJoin": "read", "rightJoin": "read", "fullJoin": "read", "insert": "write", "update": "write", "delete": "delete"}
DRIZZLE_TABLE, DRIZZLE_OWN = re.compile(r"(?:pg|mysql|sqlite|singlestore)Table"), re.compile(r"(?:pg|mysql|sqlite|singlestore)TableCreator")
MODEL_FACTORIES = {"mongoose.model", "model", "sequelize.define", "db.define", "mongoose.models.model"}
PYTHON_MODEL_BASES = {"SQLModel", "Base", "Model", "DeclarativeBase", "Document", "BaseModel"}


class Database:
    def __init__(self, resolver: Resolver):
        self.r = resolver
        self.prisma = any(i.module == "@prisma/client" for f in resolver.files.values() for i in f.imports.values())
        self.drizzle = self.drizzle_tables()
        self.ops: list[DbOp] = []
        self.understood: set[tuple[str, str]] = set()  # (caller, text) of every call that is one of these operations

    def run(self) -> None:
        ops: dict[tuple, DbOp] = {}
        for facts in self.r.files.values():
            reader = {"python": self.python, "java": self.java}.get(facts.language, self.javascript)
            for call in facts.calls:
                found = self.sql(facts, call) or reader(facts, call)
                if found:
                    action, target, api = found
                    self.understood.add((call.caller, call.text))
                    # A chained query such as `.filter(...).first()` is one operation.
                    chain = (call.caller, action, target, facts.path, call.start or call.line)
                    ops[chain] = DbOp(call.caller, action, target, api, facts.path, call.line)
        self.ops = list(ops.values())

    def sql(self, facts: FileFacts, call: Call) -> tuple[str, str | None, str] | None:
        if call.name not in SQL_CALLS or not call.args:
            return None
        parts = call.args[0].parts
        if parts is None and call.args[0].name:
            constant = self.r.constant(facts.path, call.caller, call.args[0].name)
            parts = constant[2] if constant else None
        statement = "".join(v if k == "s" else "?" for k, v in parts or [])
        match = SQL.match(statement)
        if not match:
            return None
        table = SQL_TABLE.search(statement)
        verb = match.group(1).lower()
        action = {"select": "read", "with": "read", "delete": "delete"}.get(verb, "write")
        return action, table.group(1).removeprefix("public.") if table else None, "SQL"

    # --- Python ---------------------------------------------------------

    def python(self, facts: FileFacts, call: Call) -> tuple[str, str | None, str] | None:
        first = call.args[0] if call.args else None
        if call.name in ("select", "insert", "update", "delete") and first and first.name:
            model = self.python_model(facts, call.caller, first.name)
            if model:
                return {"select": "read", "delete": "delete"}.get(call.name, "write"), model, "SQLAlchemy"
        if call.name in ("query", "get") and first and first.name and call.receiver:
            model = self.python_model(facts, call.caller, first.name)
            if model:
                return "read", model, "SQLAlchemy"
        if call.receiver and call.receiver[-1] in SESSIONS and call.name in ("add", "add_all", "merge", "delete"):
            kind = None
            if first and first.name:
                target = self.r.lookup(facts.path, call.caller, first.name)
                kind = self.r.symbols[target.value].name if target and target.kind == "instance" else None
            return "delete" if call.name == "delete" else "write", kind, "SQLAlchemy"
        for manager in ("objects", "query"):
            if manager in call.receiver and call.receiver.index(manager) == 1:
                model = self.python_model(facts, call.caller, call.receiver[0])
                if model:
                    action = {"create": "write", "update": "write", "delete": "delete", "bulk_create": "write",
                              "get_or_create": "write", "update_or_create": "write"}.get(call.name, "read")
                    return action, model, "Django ORM" if manager == "objects" else "Flask-SQLAlchemy"
        if call.name in PYMONGO and call.receiver:
            return PYMONGO[call.name], call.receiver[-1], "MongoDB"
        return None

    def python_model(self, facts: FileFacts, scope: str, name: str, depth: int = 0) -> str | None:
        target = self.r.resolve_name(facts.path, scope, name)
        if not target or target.kind != "symbol" or self.r.symbols[target.value].kind != "class":
            return None
        return self.r.symbols[target.value].name if self.is_model(target.value) else None

    def is_model(self, class_id: str, depth: int = 0) -> bool:
        facts = self.r.files[self.r.symbols[class_id].path]
        if (class_id, "__tablename__") in facts.strings:
            return True
        for base in facts.bases.get(class_id, []):
            if base.rsplit(".", 1)[-1] in PYTHON_MODEL_BASES:
                return True
            owner = self.r.instance_of(facts.path, base)
            if owner.kind == "instance" and depth < 8 and self.is_model(owner.value, depth + 1):
                return True
        return False

    # --- JavaScript and TypeScript --------------------------------------

    def javascript(self, facts: FileFacts, call: Call) -> tuple[str, str | None, str] | None:
        if len(call.receiver) >= 2 and call.name in PRISMA:
            client = call.receiver[-2].lower()
            if "prisma" in client or (client in ("db", "tx") and (self.prisma or call.name in ("findMany", "findUnique", "findFirst"))):
                return PRISMA[call.name], call.receiver[-1], "Prisma"
        if len(call.receiver) == 1 and call.name in DOCUMENTS:
            model = self.document_model(facts, call.caller, call.receiver[0])
            if model:
                return DOCUMENTS[call.name], model, "Mongoose or Sequelize"
        if call.name in ("save", "remove", "deleteOne", "destroy") and len(call.receiver) == 1:
            made = self.made_from(facts, call.caller, call.receiver[0])
            model = self.document_model(facts, call.caller, made) if made else None
            if model:
                return "write" if call.name == "save" else "delete", model, "Mongoose or Sequelize"
        if call.name == "from" and call.receiver and "supabase" in call.receiver[-1].lower():
            table = call.args[0].parts if call.args else None
            return self.supabase_action(facts, call), table[0][1] if table else None, "Supabase"
        if call.name in DRIZZLE and call.receiver and call.args and call.args[0].name:
            table = self.drizzle_table(facts, call.caller, call.args[0].name)
            return (DRIZZLE[call.name], table, "Drizzle") if table else None
        if call.name in ("findMany", "findFirst") and len(call.receiver) >= 3 and call.receiver[-2] == "query" and call.receiver[-1] in self.drizzle:
            return "read", call.receiver[-1], "Drizzle"
        return None

    def drizzle_table(self, facts: FileFacts, scope: str, name: str) -> str | None:
        """The name of the constant, because that is how the code calls the table everywhere."""
        whole, _, last = name.rpartition(".")
        target = self.r.resolve_chain(facts.path, scope, (*whole.split("."), last)) if whole else self.r.lookup(facts.path, scope, last)
        symbol = self.r.symbols.get(target.value) if target and target.kind == "symbol" else None
        return symbol.name if symbol and self.drizzle.get(symbol.name) and symbol.id in self.drizzle[symbol.name] else None

    def drizzle_tables(self) -> dict[str, set[str]]:
        """Every table that is made with Drizzle, also through a maker of the project's own, such as `createTable = pgTableCreator(...)`."""
        made = [(f, symbol, f.inits[symbol.parent or f.module_id, symbol.name]) for f in self.r.files.values() if any(i.module.startswith("drizzle-orm") for i in f.imports.values())
                for symbol in f.symbols.values() if (symbol.parent or f.module_id, symbol.name) in f.inits]
        makers = {symbol.name for _, symbol, init in made if DRIZZLE_OWN.fullmatch(init.name)}
        found: dict[str, set[str]] = {}
        for _, symbol, init in made:
            if DRIZZLE_TABLE.fullmatch(init.name) or (init.name in makers and not init.receiver):
                found.setdefault(symbol.name, set()).add(symbol.id)
        return found

    def supabase_action(self, facts: FileFacts, call: Call) -> str:
        """What follows in the same chain says it: `.from("books").select()` reads."""
        size = len(call.receiver)
        same = [c for c in facts.calls if c.caller == call.caller and c.start == call.start and c.receiver[:size] == call.receiver]
        after = {c.name for c in same if c.receiver[size : size + 1] == ("from()",)}
        found = [action for action, names in (("write", {"insert", "upsert", "update"}), ("delete", {"delete"}), ("read", {"select"})) if after & names]
        if sum(c.name == call.name and c.receiver == call.receiver for c in same) > 1 and len(found) > 1:
            return "query"  # several chains begin in this line, so it isn't clear which one does what
        return found[0] if found else "query"

    def made_from(self, facts: FileFacts, scope: str, name: str) -> str | None:
        """The model behind a document: `new User(...)` or `await User.findById(...)`."""
        if name.startswith("new "):
            return name[4:]
        at: str | None = scope
        while at:
            init = facts.inits.get((at, name))
            if init:
                if init.kind == "creates":
                    return init.text
                return init.receiver[0] if init.name in DOCUMENTS and len(init.receiver) == 1 else None
            at = self.r.symbols[at].parent if at in self.r.symbols else None
        return None

    def document_model(self, facts: FileFacts, scope: str, name: str) -> str | None:
        target = self.r.lookup(facts.path, scope, name)
        if target and target.kind == "module":
            target = self.r.exported(target.value, "default")
        if not target or target.kind != "symbol":
            return None
        symbol = self.r.symbols[target.value]
        home = self.r.files[symbol.path]
        if symbol.kind == "class":
            bases = home.bases.get(symbol.id, [])
            return symbol.name if any(b.rsplit(".", 1)[-1] == "Model" for b in bases) else None
        init = home.inits.get((symbol.parent or home.module_id, symbol.name))
        if init and (init.text in MODEL_FACTORIES or init.text.endswith(".model")):
            given: Arg | None = init.args[0] if init.args else None
            return given.parts[0][1] if given and given.parts else symbol.name
        return None

    # --- Java -----------------------------------------------------------

    def java(self, facts: FileFacts, call: Call) -> tuple[str, str | None, str] | None:
        if not call.receiver:
            return None
        owner = self.r.resolve_chain(facts.path, call.caller, call.receiver)
        if not owner or owner.kind != "instance":
            return None
        repository = self.r.files[self.r.symbols[owner.value].path]
        for base in repository.bases.get(owner.value, []):
            match = re.match(r"(?:\w*Repository|JpaSpecificationExecutor|BaseMapper)<\s*(\w+)", base)
            if match:
                name = call.name.lower()
                action = "delete" if name.startswith(("delete", "remove")) else (
                    "write" if name.startswith(("save", "insert", "update", "persist", "flush")) else "read")
                return action, match.group(1), "Spring Data"
        if any(d.target == owner.value and d.call.name == "Mapper" for d in repository.decorators):
            name = call.name.lower()
            action = "delete" if name.startswith(("delete", "remove")) else (
                "write" if name.startswith(("insert", "save", "update", "add", "create")) else "read")
            return action, self.r.symbols[owner.value].name.removesuffix("Mapper"), "MyBatis"
        return None
