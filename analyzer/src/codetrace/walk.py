"""Say in plain words what the lines of a file do.

No AI writes here. Each kind of statement has its own sentence, filled with names from the code.
Where no sentence is certain, there is none. Lines that hold a secret are described without quoting them.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from tree_sitter import Node

from .syntax import inside

MOST = 1500  # sentences for one file
DEEPEST = 40  # blocks inside blocks
LONGEST = 64  # characters of quoted code

STATUS = {
    "200": "it worked", "201": "created", "202": "accepted, not finished", "204": "done, nothing to send back", "301": "moved", "302": "go to another address",
    "304": "nothing changed", "400": "the request is wrong", "401": "not logged in", "403": "not allowed", "404": "not found", "405": "wrong method",
    "409": "conflict with what is there", "410": "gone", "413": "too large", "415": "wrong kind of file", "422": "a value is not valid", "429": "too many requests",
    "500": "the server failed", "502": "another server failed", "503": "not available right now",
}
STATUS_NAMES = {"OK": "200", "CREATED": "201", "NO_CONTENT": "204", "BAD_REQUEST": "400", "UNAUTHORIZED": "401", "FORBIDDEN": "403", "NOT_FOUND": "404", "CONFLICT": "409",
                "UNPROCESSABLE_ENTITY": "422", "INTERNAL_SERVER_ERROR": "500", ".ok(": "200", ".created(": "201", ".noContent(": "204", ".badRequest(": "400", ".notFound(": "404"}
# What well-known functions do. The key is the end of the name that is called.
KNOWN = {
    "JSON.parse": "turns text into data", "JSON.stringify": "turns data into text", "json.loads": "turns text into data", "json.dumps": "turns data into text",
    "Promise.all": "does several things at the same time and waits for all of them", "asyncio.gather": "does several things at the same time and waits for all of them",
    "bcrypt.hash": "turns the password into a hash, which nobody can turn back", "bcrypt.hashSync": "turns the password into a hash, which nobody can turn back",
    "bcrypt.compare": "checks whether the password fits the saved hash", "bcrypt.compareSync": "checks whether the password fits the saved hash",
    "bcrypt.checkpw": "checks whether the password fits the saved hash", "check_password_hash": "checks whether the password fits the saved hash",
    "generate_password_hash": "turns the password into a hash, which nobody can turn back",
    "jwt.sign": "makes a signed token", "jwt.verify": "checks whether the token is real and not too old", "jwt.encode": "makes a signed token",
    "jwt.decode": "opens the token", "Object.keys": "lists the names of the fields", "Object.values": "lists the values of the fields",
    "Object.entries": "lists the names and values of the fields", "Date.now": "looks at the clock", "parseInt": "turns text into a whole number",
    "parseFloat": "turns text into a number", "setTimeout": "does the part inside later", "setInterval": "does the part inside again and again", "clearTimeout": "cancels what was planned for later",
    "clearInterval": "stops what is repeated", "preventDefault": "stops the browser from doing what it usually does, such as loading the page again",
    "stopPropagation": "keeps the event from reaching the elements around it", "addEventListener": "waits for an event and then runs a function",
    "removeEventListener": "stops waiting for an event", "localStorage.getItem": "reads something that the browser has kept", "localStorage.setItem": "keeps something in the browser",
    "localStorage.removeItem": "removes something that the browser has kept", "createContext": "makes a place for data that many components share",
    "express.json": "reads JSON in requests", "Router": "makes a group of addresses", "APIRouter": "makes a group of addresses", "Blueprint": "makes a group of addresses",
    "express": "creates the server", "FastAPI": "creates the server", "Flask": "creates the server", "app.listen": "starts the server, which now waits for requests",
    "server.listen": "starts the server, which now waits for requests", "app.run": "starts the server, which now waits for requests", "mongoose.connect": "connects with the database",
    "mongoose.model": "describes a kind of document in the database", "createClient": "prepares the connection with a service", "createTransport": "prepares the connection with the mail server",
    "sendMail": "sends an e-mail", "cors": "decides which other websites may ask this server",
    "console.log": "writes a line to the log", "console.error": "writes an error to the log", "console.warn": "writes a warning to the log", "print": "prints text",
    "System.out.println": "prints text", "logger.info": "writes a line to the log", "logger.error": "writes an error to the log", "logger.exception": "writes an error to the log",
    "process.exit": "ends the program", "router.push": "goes to another page", "scrollIntoView": "scrolls until the element can be seen", "window.scrollTo": "scrolls the page",
    "abort": "ends the request with an error", "render_template": "fills an HTML page with data for the browser", "redirect": "sends the browser to another address",
    "render": "fills an HTML page with data for the browser", "flash": "keeps a message for the next page that is shown", "url_for": "finds the address of a page", "login_user": "logs the user in",
    "logout_user": "logs the user out",
    "orElseThrow": "takes the value, and stops with an error if there is none", "orElse": "takes the value, or another one if there is none",
    "db.commit": "makes the changes permanent", "db.rollback": "takes the changes back", "session.commit": "makes the changes permanent", "session.rollback": "takes the changes back",
}
ENOUGH = ("render_template", "redirect", "abort", "render")  # these are the answer to the browser
IDEAS = {"Promise.all": "async", "asyncio.gather": "async", "createContext": "shared-state", "cors": "cors", "preventDefault": "forms",
         **dict.fromkeys(("bcrypt.hash", "bcrypt.hashSync", "bcrypt.compare", "bcrypt.compareSync", "bcrypt.checkpw", "check_password_hash", "generate_password_hash"), "passwords"),
         **dict.fromkeys(("jwt.sign", "jwt.verify", "jwt.encode", "jwt.decode"), "login"), "orElseThrow": "missing", "orElse": "missing"}
LISTS = {
    "map": "makes a new list from {of}, with one entry for each", "flatMap": "makes a new list from {of}", "filter": "keeps only the entries of {of} that fit",
    "find": "looks for the first entry of {of} that fits", "findIndex": "looks for the place of the first entry of {of} that fits",
    "reduce": "turns {of} into a single value, entry by entry", "forEach": "goes through {of}, one entry after the other", "some": "checks whether at least one entry of {of} fits",
    "every": "checks whether all entries of {of} fit", "sort": "sorts {of}",
}
PIECES = {
    "push": "adds an entry to the end of {of}", "append": "adds something to {of}", "trim": "removes the spaces around {of}", "strip": "removes the spaces around {of}",
    "toLowerCase": "turns {of} into small letters", "lower": "turns {of} into small letters", "toUpperCase": "turns {of} into capital letters", "upper": "turns {of} into capital letters",
    "split": "cuts {of} into pieces", "join": "puts the entries of {of} together into one text", "replace": "replaces something in {of}", "replaceAll": "replaces something in {of}",
    "slice": "takes a part of {of}", "includes": "checks whether {of} contains something", "startsWith": "checks how {of} begins", "startswith": "checks how {of} begins",
    "toFixed": "rounds {of} and turns it into text",
}
NO_PIECES = re.compile(r"router|history|navigat|location|redirect|os\.path|path\.join|Path|socket|io\b", re.IGNORECASE)  # here, `push` and `join` mean something else
HOOKS = {
    "useRef": "Keeps {names} between two drawings, without drawing again when it changes.", "useRouter": "Gets {names}, which can lead to another page.",
    "useNavigate": "Gets {names}, which can lead to another page.", "useParams": "Gets the changing parts of the address as {names}.",
    "useSearchParams": "Gets the part of the address after the `?` as {names}.", "usePathname": "Gets the address of the page as {names}.",
    "useLocation": "Gets the address of the page as {names}.", "useDispatch": "Gets {names}, which sends a change to the shared store.",
    "useSelector": "Reads {names} from the shared store, and draws again when it changes.", "useContext": "Reads {names}, which a component further up shares.",
    "useMemo": "Calculates {names} only when something it depends on has changed.", "useCallback": "Keeps the same function {names} until something it depends on changes.",
}
LEADS = {"useNavigate": "goes to another page", "useDispatch": "sends a change to the shared store"}  # what the function that such a hook gives back does
HOOK_IDEAS = {"useRouter": "routing", "useNavigate": "routing", "useParams": "routing", "useDispatch": "shared-state", "useSelector": "shared-state", "useContext": "shared-state"}
EVENTS = {"onClick": "A click runs", "onSubmit": "Sending the form runs", "onChange": "Each change of the field runs", "onInput": "Each change of the field runs",
          "onKeyDown": "Pressing a key runs", "onBlur": "Leaving the field runs", "onFocus": "Entering the field runs", "onLoad": "Once it is loaded, it runs",
          "onError": "If it can't be loaded, it runs", "onMouseEnter": "Pointing at it runs", "onScroll": "Scrolling runs"}
ANNOTATIONS = {
    "RestController": "This class answers requests. What its methods give back is sent as JSON.", "Controller": "This class answers requests.",
    "Service": "This class holds the rules of the application. Spring creates it and hands it to others.", "Repository": "This class works with the database.",
    "Component": "Spring creates one object of this class and hands it to whoever needs it.", "Configuration": "This class sets up parts of the application.",
    "Bean": "Spring keeps what this method gives back, and hands it to whoever needs it.", "Entity": "Each object of this class is one row of a table.",
    "Autowired": "Spring puts the right object in here.", "Transactional": "Everything in here is saved together, or nothing is.", "Id": "This field tells one row from all others.",
    "GeneratedValue": "The database chooses the value.", "OneToMany": "One of these belongs to many of the other.", "ManyToOne": "Many of these belong to one of the other.",
    "ManyToMany": "Many of these belong to many of the other.", "OneToOne": "One of these belongs to exactly one of the other.", "Override": "Replaces a method of the class or interface above it.",
    "SpringBootApplication": "The application starts here. Spring looks for its parts from this folder on.", "PreAuthorize": "Checks the rights of the user before the method runs.",
    "Scheduled": "Runs by itself at fixed times.", "Async": "Runs on the side, so that nobody has to wait for it.", "Test": "This method is a test.",
    "ControllerAdvice": "Handles errors of all classes that answer requests.", "RestControllerAdvice": "Handles errors of all classes that answer requests.",
    "ExceptionHandler": "Runs when this error happens.", "CrossOrigin": "Lets other websites ask this address.", "Data": "Lombok writes the methods to read and set each field.",
}
ANNOTATION_IDEAS = {"Autowired": "dependencies", "Service": "layers", "Repository": "layers", "Transactional": "transactions", "Entity": "models", "OneToMany": "relations", "ManyToOne": "relations",
                    "ManyToMany": "relations", "OneToOne": "relations", "CrossOrigin": "cors", "PreAuthorize": "permissions", "Scheduled": "queues", "Async": "queues", "Test": "tests"}
DECORATORS = {
    "property": "This method is used like a field, without brackets.", "staticmethod": "This method belongs to the class and needs no object.",
    "classmethod": "This method gets the class itself, not one object.", "dataclass": "Python writes the usual methods of this class by itself.",
    "login_required": "Only for people who are logged in.", "before_request": "Runs before every request.", "before_app_request": "Runs before every request.",
    "after_request": "Runs after every request.", "errorhandler": "Runs when this error happens.", "exception_handler": "Runs when this error happens.",
    "user_loader": "Finds the user who belongs to a login.", "permission_required": "Only for people with this right.", "admin_required": "Only for administrators.",
    "middleware": "Runs around every request.", "fixture": "Prepares something that tests need.", "receiver": "Runs when this signal is sent.", "task": "Can run on the side, so that nobody has to wait for it.",
    "shared_task": "Can run on the side, so that nobody has to wait for it.", "abstractmethod": "Each class that builds on this one has to write this method itself.",
}

FUNCTIONS = {"function_declaration", "generator_function_declaration", "function_definition", "method_definition", "method_declaration", "constructor_declaration"}
VALUES = {"arrow_function", "function_expression", "function", "generator_function", "lambda", "lambda_expression"}  # functions that are values
CLASSES = {"class_declaration", "class_definition", "abstract_class_declaration", "interface_declaration", "enum_declaration", "record_declaration"}
CALLS = {"call_expression", "call", "method_invocation"}
AWAITS = {"await_expression", "await"}
CREATES = {"new_expression", "object_creation_expression"}
WRAPPERS = {"parenthesized_expression", "as_expression", "non_null_expression", "satisfies_expression", "type_assertion", "cast_expression"}
PLAIN = {"number", "string", "template_string", "true", "false", "null", "undefined", "none", "integer", "float", "regex", "unary_expression", "decimal_integer_literal",
         "decimal_floating_point_literal", "string_literal", "null_literal", "identifier", "unary_operator"}
JSX = {"jsx_element", "jsx_self_closing_element", "jsx_fragment"}
NOTHING = {"comment", "line_comment", "block_comment", "empty_statement", "pass_statement"}


@dataclass
class Doing:
    """What a value stands for: something that is done ("calls `f`"), or something that is there ("`a.b`")."""

    does: str = ""
    thing: str = ""
    waits: bool = False
    ideas: list[str] = field(default_factory=list)


class Walk:
    def __init__(self, path: str, root: Node, lines: list[str], safe: list[str], own: Callable[[str], str | None] = lambda module: None):
        self.path, self.root = path, root
        self.secret = {number for number, (a, b) in enumerate(zip(lines, safe, strict=False)) if a != b}
        self.own = own  # the project's own file behind an import, or None for a package
        self.data: dict[int, tuple[str, str]] = {}  # line -> what is done in the database, and to what
        self.requests: dict[int, str] = {}  # line -> `POST /api/orders`
        self.routes: dict[int, list[tuple[str, str]]] = {}  # line -> address and function
        self.states: set[str] = set()  # functions that change a state
        self.leads: dict[str, str] = {}  # functions from hooks, and what they do
        self.answering = False  # inside a function that answers a request
        self.said: dict[int, list[str]] = defaultdict(list)
        self.ideas: dict[int, list[str]] = defaultdict(list)
        self.used: dict[str, int] = {}  # idea -> first line

    def build(self) -> list[dict]:
        self.block(self.root, 0)
        found = [{"line": n, "text": " ".join(self.said[n][:2]), "ideas": self.ideas.get(n, [])} for n in sorted(self.said)]
        return found[:MOST]

    # --- words ----------------------------------------------------------

    def say(self, node: Node, text: str, *ideas: str) -> None:
        line = node.start_point[0] + 1
        if text and text not in self.said[line]:
            self.said[line].append(text)
        for idea in ideas:
            self.idea(idea, line)

    def idea(self, name: str, line: int) -> None:
        if name not in self.used:
            self.used[name] = line
            self.ideas[line].append(name)

    def hidden(self, node: Node) -> bool:
        return any(n in self.secret for n in range(node.start_point[0], node.end_point[0] + 1)) if self.secret else False

    def quote(self, node: Node | None, most: int = LONGEST) -> str:
        """The code itself, short enough to read. Empty if it holds a secret."""
        if node is None or self.hidden(node):
            return ""
        if node.end_byte - node.start_byte > 4000:
            return ""
        text = " ".join(_text(node).split()).replace("`", "'")
        return f"`{text}`" if len(text) <= most else f"`{text[: most - 2].rstrip()} …`"

    def names(self, nodes: Iterable[Node], most: int = 5) -> str:
        found = [f"`{_text(n)}`" for n in nodes if len(_text(n)) <= 60 and "`" not in _text(n)]
        return listed(found, most)

    # --- statements -----------------------------------------------------

    def block(self, node: Node, depth: int) -> None:
        if depth > DEEPEST:
            return
        for child in node.named_children:
            if len(self.said) > MOST:
                return
            self.statement(child, depth + 1)

    def statement(self, node: Node, depth: int) -> None:
        if node.type in NOTHING or depth > DEEPEST:
            return
        if node.type in FUNCTIONS:
            return self.function(node, depth)
        if node.type in CLASSES:
            return self.a_class(node, depth)
        handler = getattr(self, f"on_{node.type}", None)
        if handler:
            return handler(node, depth)
        if node.type in ("statement_block", "block", "class_body", "constructor_body", "module", "program"):
            return self.block(node, depth)
        return None

    # imports and exports

    def on_import_statement(self, node: Node, depth: int) -> None:
        source = node.child_by_field_name("source")
        if source is None:  # Python: import a, b
            self.say(node, f"Gets the module{'s' if len(node.named_children) > 1 else ''} {self.names(node.named_children)}.", "modules")
            return
        module = _text(source).strip("'\"")
        names = [n.child_by_field_name("alias") or n.child_by_field_name("name") for n in inside(node) if n.type == "import_specifier"]
        clause = next((c for c in node.named_children if c.type == "import_clause"), None)
        if clause is not None:
            names = [c for c in clause.named_children if c.type == "identifier"] + [c.named_children[-1] for c in clause.named_children if c.type == "namespace_import"] + names
        self.gets(node, names, module)

    def on_import_from_statement(self, node: Node, depth: int) -> None:
        module = node.child_by_field_name("module_name")
        names = [n.child_by_field_name("alias") or n if n.type == "aliased_import" else n for n in node.children_by_field_name("name")]
        if _text(module) != "__future__":
            self.gets(node, names, _text(module))

    def gets(self, node: Node, names: list, module: str, shown: str = "") -> None:
        file = self.own(module)
        place = f"the project's own file `{file}`" if file else f"`{module}`"
        if len(module) > 80 or "`" in module:
            return
        shown = shown or self.names([n for n in names if n is not None], 5)
        if module.endswith((".css", ".scss")):
            self.say(node, f"Adds the look from `{module}`.")
        else:
            self.say(node, f"Gets {shown} from {place}." if shown else f"Runs {place} once.", "modules")

    def on_export_statement(self, node: Node, depth: int) -> None:
        inner = node.child_by_field_name("declaration") or node.child_by_field_name("value")
        if inner is None:
            names = [n.child_by_field_name("name") for n in inside(node) if n.type == "export_specifier"]
            if names:
                self.say(node, f"Lets other files use {self.names(names)}.", "modules")
        elif inner.type in FUNCTIONS | CLASSES or getattr(self, f"on_{inner.type}", None):
            self.statement(inner, depth)
        elif inner.type == "identifier":
            self.say(node, f"Lets other files use {self.quote(inner)}.", "modules")
        elif inner.type in VALUES:
            self.function(inner, depth)
        else:
            self.explore(inner, depth)

    # values that get a name

    def on_lexical_declaration(self, node: Node, depth: int) -> None:
        for one in node.named_children:
            if one.type == "variable_declarator":
                value = one.child_by_field_name("value")
                if value is not None:
                    self.keep(one, one.child_by_field_name("name"), value, depth)

    on_variable_declaration = on_local_variable_declaration = on_lexical_declaration

    def on_field_declaration(self, node: Node, depth: int) -> None:  # Java
        self.marks(node)
        one = node.child_by_field_name("declarator")
        value = one.child_by_field_name("value") if one is not None else None
        if value is not None:
            self.keep(node, one.child_by_field_name("name"), value, depth)
        elif one is not None and node.child_by_field_name("type") is not None:
            self.say(one, f"Each object has {self.quote(one.child_by_field_name('name'))}, of the type {self.quote(node.child_by_field_name('type'))}.")

    def on_public_field_definition(self, node: Node, depth: int) -> None:
        value = node.child_by_field_name("value")
        if value is not None:
            self.keep(node, node.child_by_field_name("name"), value, depth)

    def keep(self, node: Node, name: Node, value: Node, depth: int) -> None:
        value = unwrapped(value)
        if value.type in VALUES:
            return self.function(value, depth, name, node)
        call = unwrapped(value.named_children[0]) if value.type in AWAITS and value.named_children else value
        if call.type in CALLS and self.callee(call) == "require" and _arguments(call):
            return self.gets(node, [name], _text(_arguments(call)[0]).strip("'\""), self.targets(name))
        hook = self.callee(call).rsplit(".", 1)[-1] if call.type in CALLS else ""
        if hook == "useState" and name.type == "array_pattern" and name.named_children:
            return self.a_state(node, name, call)
        if hook in ("forwardRef", "memo") or hook in ("useCallback", "asyncHandler", "catchAsync", "expressAsyncHandler"):
            inner = next((a for a in _arguments(call) if a.type in VALUES), None)
            if inner is not None:
                return self.function(inner, depth, name, node)
        names = self.targets(name)
        if not names:
            return None
        if hook in HOOKS:
            self.say(node, HOOKS[hook].format(names=names), *filter(None, [HOOK_IDEAS.get(hook)]))
            if hook in LEADS:
                self.leads[_text(name)] = LEADS[hook]
            return self.explore(value, depth)
        doing = self.evaluate(value)
        taken = name.type in ("object_pattern", "array_pattern", "pattern_list", "tuple_pattern")
        ideas = [*doing.ideas, *(["unpacking"] if taken else [])]
        if doing.does:
            self.say(node, joined(doing, f"takes {names} out of {{it}}" if taken else f"keeps {{it}} as {names}"), *ideas)
        elif doing.thing and value.type not in PLAIN:  # `const LIMIT = 5` needs no words
            self.say(node, f"Takes {names} out of {doing.thing}." if taken else f"Keeps {doing.thing}{',' if ',' in doing.thing else ''} as {names}.", *ideas)
        elif self.hidden(value):
            self.say(node, f"Keeps a value as {names}. It looks secret, so it isn't shown.", "settings")
        return self.explore(value, depth)

    def a_state(self, node: Node, name: Node, call: Node) -> None:
        parts = [c for c in name.named_children if c.type == "identifier"]
        start = next(iter(_arguments(call)), None)
        first = self.evaluate(unwrapped(start)).thing if start is not None and start.type not in VALUES else ""
        begins = f", which starts as {first}" if first else ""
        if len(parts) > 1:
            self.states.add(_text(parts[1]))
            self.say(node, f"The component remembers `{_text(parts[0])}`{begins}. `{_text(parts[1])}` changes it and draws the component again.", "state")
        elif parts:
            self.say(node, f"The component remembers `{_text(parts[0])}`{begins}.", "state")

    def targets(self, name: Node | None) -> str:
        """The names that get a value."""
        if name is None:
            return ""
        if name.type in ("object_pattern", "array_pattern", "pattern_list", "tuple_pattern"):
            found = []
            for one in name.named_children:
                if one.type == "pair_pattern":
                    one = one.child_by_field_name("value")
                if one is not None and one.type in ("object_assignment_pattern", "assignment_pattern"):
                    one = one.child_by_field_name("left")
                if one is not None and one.type in ("identifier", "shorthand_property_identifier_pattern", "attribute"):
                    found.append(one)
            return self.names(found, 6)
        return self.quote(name)

    # expressions as statements

    def on_expression_statement(self, node: Node, depth: int) -> None:
        for one in node.named_children[:3]:
            self.expression(node, unwrapped(one), depth)

    def expression(self, node: Node, value: Node, depth: int) -> None:
        if value.type in ("string", "comment", "concatenated_string"):  # a docstring, or "use client"
            if _text(value).strip("'\"") == "use client":
                self.say(node, "This file also runs in the browser, so it may react to clicks and remember things.", "rendering")
            return
        if value.type in ("assignment_expression", "assignment"):
            left, right = value.child_by_field_name("left"), value.child_by_field_name("right")
            if right is None:  # Python: `name: str`
                kind = value.child_by_field_name("type")
                return self.say(node, f"There is a field {self.quote(left)}, of the type {self.quote(kind)}.", "types") if kind is not None else None
            if right.type in ("assignment_expression", "assignment"):
                return self.expression(node, right, depth + 1) if depth < DEEPEST else None
            text = _text(left)
            if text in ("module.exports", "exports") or text.startswith("exports."):
                names = [c.child_by_field_name("key") or c for c in right.named_children if c.type in ("pair", "shorthand_property_identifier")] if right.type == "object" else [
                    right] if right.type == "identifier" else []
                self.say(node, f"Lets other files use {self.names(names) or 'this'}.", "modules")
                return self.explore(right, depth)
            if self.is_field(node) or left.type in ("identifier", "pattern_list", "tuple_pattern", "object_pattern", "array_pattern"):
                return self.keep(node, left, right, depth)
            right = unwrapped(right)
            if right.type in VALUES:
                return self.function(right, depth, left, node)
            doing = self.evaluate(right)
            if doing.does:
                self.say(node, joined(doing, f"puts {{it}} into {self.quote(left)}"), *doing.ideas)
            elif doing.thing and self.quote(left):
                self.say(node, f"Sets {self.quote(left)} to {doing.thing}.", *doing.ideas)
            elif self.quote(left):
                self.say(node, f"Sets {self.quote(left)}.")
            return self.explore(right, depth)
        if value.type in ("augmented_assignment_expression", "augmented_assignment"):
            left, right = self.quote(value.child_by_field_name("left")), self.quote(value.child_by_field_name("right"))
            sign = _text(value.child_by_field_name("operator"))
            if left and right:
                words = {"+=": f"Adds {right} to {left}.", "-=": f"Takes {right} away from {left}.", "*=": f"Multiplies {left} by {right}."}
                self.say(node, words.get(sign, ""))
            return None
        if value.type == "update_expression":
            return self.say(node, f"Counts {self.quote(value.child_by_field_name('argument') or value.named_children[0])} {'up' if '++' in _text(value) else 'down'} by one.")
        if value.type in ("yield", "yield_expression"):
            what = self.quote(value.named_children[0]) if value.named_children else ""
            return self.say(node, f"Hands out {what or 'a value'} and goes on from here the next time.")
        route = self.routes.get(node.start_point[0] + 1)
        if route and value.type in CALLS:
            address, function = route[0]
            self.say(node, f"When {address} arrives, {function} answers.", "http")
            return self.explore(value, depth)
        if value.type in CALLS | AWAITS | CREATES:
            return self.a_call(node, value, depth)
        if value.type in ("ternary_expression", "binary_expression"):
            sign = _text(value.child_by_field_name("operator"))
            left, right = value.child_by_field_name("left"), value.child_by_field_name("right")
            if sign == "&&" and self.quote(left):
                self.say(node, f"Only if {self.quote(left)}: {self.evaluate(unwrapped(right)).does or 'goes on with the rest'}.")
        return self.explore(value, depth)

    @staticmethod
    def is_field(node: Node) -> bool:
        return node.parent is not None and node.parent.type == "block" and node.parent.parent is not None and node.parent.parent.type == "class_definition"

    def a_call(self, node: Node, value: Node, depth: int) -> None:
        call = unwrapped(value.named_children[0]) if value.type in AWAITS and value.named_children else value
        name = self.callee(call) if call.type in CALLS else ""
        last = name.rsplit(".", 1)[-1]
        arguments = _arguments(call)
        if last in ("useEffect", "useLayoutEffect") and arguments:
            depends = arguments[1] if len(arguments) > 1 else None
            if depends is None:
                when = "after every drawing"
            elif depends.type == "array" and not depends.named_children:
                when = "once, after the first drawing"
            elif depends.type == "array":
                when = f"after the first drawing, and again whenever {listed([q for q in map(self.quote, depends.named_children) if q], 4).replace(' and ', ' or ')} changes"
            else:
                when = "after drawing"
            self.say(node, f"Runs the code below {when}.", "effects")
            return self.explore(call, depth)
        if name in self.states and len(arguments) == 1:
            new = unwrapped(arguments[0])
            thing = self.evaluate(new).thing if new.type not in VALUES else ""
            self.say(node, f"Changes what the component remembers{f' to {thing}' if thing else ''}, and draws it again.", "state")
            return self.explore(call, depth)
        if name == "next" and not self.path.endswith((".py", ".java")):
            return self.say(node, "Passes the error on." if arguments else "Lets the request go on to the next function.", "middleware")
        # `passport.use(…)` and `SwiperCore.use(…)` have nothing to do with requests.
        if last == "use" and re.search(r"(?:app|server|routes?|router|api)\.use$", name, re.IGNORECASE) and arguments and not self.path.endswith((".py", ".java")):
            begins = self.quote(arguments[0]) if arguments[0].type == "string" else ""
            then = listed([q for q in (self.quote(a, 44) for a in arguments[bool(begins):]) if q], 4)
            self.say(node, (f"Requests that begin with {begins} go through {then}." if begins else f"Every request from here on goes through {then}.") if then else "", "middleware")
            return self.explore(call, depth)
        reply = self.reply(node)
        if reply:
            self.say(node, reply, "http")
            return self.explore(call, depth)
        doing = self.evaluate(value)
        if doing.does:
            self.say(node, f"{_upper(doing.does)}{' and waits until it is done' if doing.waits and not doing.does.startswith('checks ') else ''}.", *doing.ideas)
        return self.explore(call, depth)

    def reply(self, node: Node) -> str:
        """An answer to the browser: `res.status(404).json(…)`, `NextResponse.json(…, { status: 400 })`, `raise HTTPException(404)`."""
        if node.end_byte - node.start_byte > 6000:
            return ""
        text = _text(node)
        # `response.json()` without a value reads an answer that has arrived.
        if re.match(r"(?:return\s+)?(?:await\s+)?(?:res|response|reply)\s*\.\s*(?:json\(\s*[^\s)]|(?:status|send|sendStatus|redirect|render|end|sendFile)\()", text):
            status = re.search(r"\.\s*(?:status|sendStatus)\(\s*(\d{3})\s*\)", text)
        elif re.match(r"(?:return\s+)?(?:new\s+)?(?:Next)?Response\b", text):
            status = re.search(r"\bstatus:\s*(\d{3})\b", text)
        elif re.match(r"raise\s+(?:\w+\.)?HTTPException\b|(?:return\s+)?abort\(", text):
            status = re.search(r"\(\s*(?:status_code\s*=\s*)?(?:status\.HTTP_)?(\d{3})", text)
            if not status:
                return "Ends the request with an error."
        elif re.match(r"return\s+(?:new\s+)?ResponseEntity\b", text):  # Spring
            name = re.search(r"HttpStatus\.([A-Z_]+)|(\.(?:ok|created|noContent|badRequest|notFound)\()", text)
            number = STATUS_NAMES.get(name.group(1) or name.group(2), "") if name else ""
            return f"Answers the browser with status {number} ({STATUS[number]})." if number else "Sends the answer to the browser."
        elif re.match(r"return\s+(?:jsonify\(|JsonResponse\(" + (r"|\{)" if self.answering else ")"), text):
            status = re.search(r"(?:,\s*|\bstatus=)(\d{3})\s*\)?\s*$", text)
        else:
            return ""
        number = status.group(1) if status else ""
        used = next((self.data[n] for n in range(node.start_point[0] + 1, min(node.end_point[0] + 1, node.start_point[0] + 8) + 1) if n in self.data), None)
        if used and not number:
            return f"{'Reads' if used[0] == 'read' else 'Works with'} `{used[1]}` in the database and sends the answer to the browser."
        return f"Answers the browser with status {number}{f' ({STATUS[number]})' if number in STATUS else ''}." if number else "Sends the answer to the browser."

    # decisions and repetition

    def on_if_statement(self, node: Node, depth: int) -> None:
        condition = unwrapped(node.child_by_field_name("condition"))
        if _text(condition).replace("'", '"') == '__name__ == "__main__"':
            self.say(node, "The part below only runs when this file is started directly, and not when another file imports it.")
        else:
            quoted = self.quote(condition, 90)
            then = node.child_by_field_name("consequence")
            end = self.outcome(then) or (":" if then is not None and then.end_point[0] != node.start_point[0] else ".")
            self.say(node, f"Only if {quoted}{end}" if quoted else "Only under this condition:", *self.missing(condition))
        for part in node.children_by_field_name("consequence"):
            self.inner(part, depth)
        for other in node.children_by_field_name("alternative"):
            self.otherwise(other, depth)

    def outcome(self, then: Node | None) -> str:
        """`, stops here.`, if that is all the block does and it stands on the same line."""
        if then is None or then.parent is None or then.end_point[0] != then.parent.start_point[0]:
            return ""
        body = [c for c in then.named_children if c.type not in NOTHING] if then.type in ("statement_block", "block") else [then]
        if len(body) == 1 and body[0].type == "return_statement" and not body[0].named_children:
            return ", stops here."
        return ""

    def otherwise(self, node: Node, depth: int) -> None:
        if depth > DEEPEST:
            return None
        if node.type == "elif_clause":
            quoted = self.quote(node.child_by_field_name("condition"), 90)
            self.say(node, f"Otherwise, if {quoted}:" if quoted else "Otherwise, under this condition:")
            return self.inner(node.child_by_field_name("consequence"), depth)
        inner = node.child_by_field_name("body") if node.type == "else_clause" and node.child_by_field_name("body") else node
        if node.type == "else_clause" and inner is node and node.named_children:
            inner = node.named_children[-1]
        if inner.type == "if_statement":
            quoted = self.quote(unwrapped(inner.child_by_field_name("condition")), 90)
            line = inner.start_point[0] + 1
            self.said[line] = [f"Otherwise, if {quoted}:" if quoted else "Otherwise, under this condition:"]
            for part in inner.children_by_field_name("consequence"):
                self.inner(part, depth)
            for other in inner.children_by_field_name("alternative"):
                self.otherwise(other, depth + 1)
            return None
        self.say(inner if node.type != "else_clause" else node, "Otherwise:")
        return self.inner(inner, depth)

    def inner(self, node: Node | None, depth: int) -> None:
        if node is None:
            return
        if node.type in ("statement_block", "block", "switch_block"):
            self.block(node, depth)
        else:
            self.statement(node, depth + 1)

    def on_for_in_statement(self, node: Node, depth: int) -> None:
        left, right = self.quote(node.child_by_field_name("left")), self.quote(node.child_by_field_name("right"))
        if left and right:
            of = _text(node.child_by_field_name("operator")) == "of"
            self.say(node, f"Repeats the part below for each {left} of {right}." if of else f"Repeats the part below for each name of a field in {right}, here called {left}.")
        self.inner(node.child_by_field_name("body"), depth)

    def on_for_statement(self, node: Node, depth: int) -> None:
        left, right = self.quote(node.child_by_field_name("left")), self.quote(node.child_by_field_name("right"))
        condition = self.quote(node.child_by_field_name("condition"))
        if left and right:  # Python
            self.say(node, f"Repeats the part below for each {left} in {right}.")
        elif condition:
            self.say(node, f"Repeats the part below as long as {condition}.")
        self.inner(node.child_by_field_name("body"), depth)

    def on_enhanced_for_statement(self, node: Node, depth: int) -> None:
        name, value = self.quote(node.child_by_field_name("name")), self.quote(node.child_by_field_name("value"))
        if name and value:
            self.say(node, f"Repeats the part below for each {name} in {value}.")
        self.inner(node.child_by_field_name("body"), depth)

    def on_while_statement(self, node: Node, depth: int) -> None:
        condition = self.quote(unwrapped(node.child_by_field_name("condition")))
        self.say(node, f"Repeats the part below as long as {condition}." if condition else "")
        self.inner(node.child_by_field_name("body"), depth)

    def on_switch_statement(self, node: Node, depth: int) -> None:
        value = self.quote(unwrapped(node.child_by_field_name("value") or node.child_by_field_name("condition") or node))
        self.say(node, f"Chooses one of the cases below, depending on {value}." if value else "")
        body = node.child_by_field_name("body")
        for case in body.named_children if body is not None else ():
            value = self.quote(case.child_by_field_name("value"))
            if case.type == "switch_case" and value:
                self.say(case, f"If it is {value}:")
            elif case.type == "switch_default":
                self.say(case, "In all other cases:")
            for part in case.children_by_field_name("body"):
                self.statement(part, depth + 1)

    on_switch_expression = on_switch_statement

    def on_try_statement(self, node: Node, depth: int) -> None:
        self.say(node, "Tries the part below. If something in it fails, the program doesn't stop, but goes on where the error is caught.", "errors")
        self.inner(node.child_by_field_name("body"), depth)
        for part in node.named_children:
            if part.type in ("catch_clause", "except_clause", "except_group_clause"):
                kind = part.child_by_field_name("value") or next((c for c in part.named_children if c.type == "catch_formal_parameter"), None)
                shown = self.quote(kind) if kind is not None else ""
                self.say(part, f"Runs only if {'this error happens: ' + shown if shown else 'something above failed'}.")
                self.inner(part.child_by_field_name("body") or next((c for c in part.named_children if c.type == "block"), None), depth)
            elif part.type == "finally_clause":
                self.say(part, "Runs at the end in any case, with or without an error.")
                self.inner(part.child_by_field_name("body") or part.named_children[-1], depth)
            elif part.type == "else_clause":
                self.say(part, "Runs only if nothing failed.")
                self.inner(part.child_by_field_name("body") or part.named_children[-1], depth)

    on_try_with_resources_statement = on_try_statement

    def on_with_statement(self, node: Node, depth: int) -> None:
        clause = next((c for c in node.named_children if c.type == "with_clause"), None)
        shown = self.quote(clause) if clause is not None else ""
        self.say(node, f"Uses {shown}, and cleans up afterwards in any case." if shown else "")
        self.inner(node.child_by_field_name("body"), depth)

    # leaving

    def on_return_statement(self, node: Node, depth: int) -> None:
        value = unwrapped(node.named_children[0]) if node.named_children and node.named_children[0].type not in NOTHING else None
        if value is None:
            return self.say(node, "Stops here.") if node.start_point[0] + 1 not in self.said else None
        if value.type in JSX:
            pieces = list(dict.fromkeys(_text(n) for n in map(_tag, inside(value)) if n is not None and _text(n)[:1].isupper() and len(_text(n)) < 40))
            shown = listed([f"`{p}`" for p in pieces], 5)
            self.say(node, f"Draws this on the screen{f', with the help of {shown}' if shown else ''}.", *(["components"] if pieces else []))
            return self.drawing(value, depth)
        reply = self.reply(node)
        if reply:
            self.say(node, reply, "http")
            return self.explore(value, depth)
        if value.type in VALUES:
            effect = self.cleaning(node)
            self.say(node, "Gives back a function that cleans up. React runs it before the next time, and when the component disappears." if effect else "Gives back a function.",
                     *([] if effect else ["callbacks"]))
            return self.explore(value, depth)
        doing = self.evaluate(value)
        if doing.does and value.type in CALLS and self.callee(value) in ENOUGH and self.path.endswith(".py"):
            self.say(node, f"{_upper(doing.does)}.", *doing.ideas)
        elif doing.does:
            self.say(node, joined(doing, "gives {it} back"), *doing.ideas)
        elif doing.thing:
            self.say(node, f"Gives back {doing.thing}.", *doing.ideas)
        return self.explore(value, depth)

    @staticmethod
    def cleaning(node: Node) -> bool:
        """Whether this `return` stands right in the function given to `useEffect`."""
        outer = node.parent.parent if node.parent is not None else None
        call = outer.parent.parent if outer is not None and outer.type in VALUES and outer.parent is not None else None
        return call is not None and call.type == "call_expression" and _text(call.child_by_field_name("function")).endswith("Effect")

    def on_throw_statement(self, node: Node, depth: int) -> None:
        value = self.quote(node.named_children[0]) if node.named_children else ""
        self.say(node, self.reply(node) or (f"Stops with an error: {value}." if value else "Stops with an error."), "errors")

    on_raise_statement = on_throw_statement

    def on_assert_statement(self, node: Node, depth: int) -> None:
        value = self.quote(node.named_children[0], 90) if node.named_children else ""
        self.say(node, f"Checks that {value}. If not, it stops here with an error." if value else "")

    def on_break_statement(self, node: Node, depth: int) -> None:
        if node.parent is not None and node.parent.type not in ("switch_case", "switch_default", "switch_block_statement_group"):
            self.say(node, "Ends the repetition.")

    def on_continue_statement(self, node: Node, depth: int) -> None:
        self.say(node, "Goes on with the next one.")

    # --- functions and classes ------------------------------------------

    def function(self, node: Node, depth: int, name: Node | None = None, place: Node | None = None) -> None:
        name = name or node.child_by_field_name("name")
        place = place or (name if node.type in ("method_declaration", "constructor_declaration") and name is not None else node)  # in Java, marks stand above
        self.marks(node)
        given = self.parameters(node)
        waits = re.match(r"(?:(?:export|default|public|private|static)\s+)*async\b", _text(node)[:80]) is not None
        shown = self.quote(name) if name is not None else ""
        gets = f" It is given {given}." if given else ""
        ideas = ["async"] if waits else []
        body = node.child_by_field_name("body")
        if node.type == "constructor_declaration" or shown in ("`constructor`", "`__init__`"):
            self.say(place, f"Runs when a new object is created.{gets}", "classes")
        elif shown and self.path.endswith(("x", "js")) and shown[1:2].isupper() and body is not None and any(n.type in JSX for n in inside(body)):
            self.say(place, f"The component {shown}.{gets}", "components", *ideas)
        elif shown:
            self.say(place, f"The function {shown}.{gets}", *ideas)
        elif gets and node.parent is not None and node.parent.type == "export_statement":
            self.say(place, f"The function that other files get.{gets}", *ideas)
        if any(n.type in ("type_annotation", "type") for n in (node.child_by_field_name("parameters") or node).named_children for n in n.named_children):
            self.idea("types", place.start_point[0] + 1)
        self.body(node, depth)

    def body(self, node: Node, depth: int) -> None:
        """What a function does. An arrow function can consist of a single value."""
        body = node.child_by_field_name("body")
        if body is None:
            return
        if body.type in ("statement_block", "block", "constructor_body"):
            self.block(body, depth)
        elif unwrapped(body).type in JSX:
            self.drawing(unwrapped(body), depth)
        else:
            doing = self.evaluate(body)
            line = node.start_point[0] + 1
            told = any(part in said for said in self.said.get(line, []) for part in (doing.does, _upper(doing.does), doing.does[6:-1] if doing.does.startswith("calls `") else doing.does))
            if doing.does and not told and (line in self.said or body.start_point[0] + 1 != line):
                self.say(body, f"It {doing.does}{' and waits until that is done' if doing.waits else ''}." if body.start_point[0] + 1 == line else f"{_upper(doing.does)}.", *doing.ideas)
            self.explore(body, depth)

    def parameters(self, node: Node) -> str:
        found = []
        single = node.child_by_field_name("parameter")
        for one in [single] if single is not None else getattr(node.child_by_field_name("parameters"), "named_children", []):
            name = one.child_by_field_name("pattern") or one.child_by_field_name("name") or one
            if name.type == "typed_parameter" and name.named_children:
                name = name.named_children[0]
            if name.type == "assignment_pattern":
                name = name.child_by_field_name("left")
            if name.type in ("object_pattern", "array_pattern"):
                for part in name.named_children:
                    part = part.child_by_field_name("left") or part.child_by_field_name("value") or part
                    if part.type in ("identifier", "shorthand_property_identifier_pattern"):
                        found.append(part)
            elif name.type == "identifier" and _text(name) not in ("self", "cls", "_"):
                found.append(name)
        return self.names(found, 6)

    def a_class(self, node: Node, depth: int) -> None:
        self.marks(node)
        name = self.quote(node.child_by_field_name("name"))
        above = [n for n in inside(node) if n.type in ("superclass", "class_heritage", "extends_type_clause")][:1] or node.children_by_field_name("superclasses")
        bases = [b for b in (n for a in above for n in inside(a)) if b.type in ("identifier", "type_identifier")]
        kind = "interface" if node.type == "interface_declaration" else "class"
        if kind == "interface" and self.path.endswith((".ts", ".tsx")):
            return self.a_shape(node, name, node.child_by_field_name("body"))
        if node.type == "enum_declaration":
            return self.say(node, f"The fixed choices of {name}.", "types")
        body = node.child_by_field_name("body")
        on_top = f" It builds on {self.names(bases[:3])}." if bases else ""
        self.say(node.child_by_field_name("name") or node, f"The {kind} {name}{', which says what others have to offer' if kind == 'interface' else ''}.{on_top}", "classes")
        if body is not None:
            self.block(body, depth)
        return None

    def on_decorated_definition(self, node: Node, depth: int) -> None:
        for one in node.named_children:
            if one.type == "decorator":
                name = re.match(r"@([\w.]+)", _text(one))
                last = name.group(1).rsplit(".", 1)[-1] if name else ""
                route = self.routes.get(one.start_point[0] + 1) or self.routes.get(node.named_children[-1].start_point[0] + 1)
                if last in ("get", "post", "put", "patch", "delete", "route", "api_route", "websocket") and route:
                    self.say(one, f"The function below answers {listed([a for a, _ in route], 3)}.", "http", "decorators")
                elif last in DECORATORS:
                    self.say(one, DECORATORS[last], "decorators")
                elif name:
                    self.say(one, f"`@{name.group(1)}` is wrapped around the function below and can change what it does.", "decorators")
        definition = node.child_by_field_name("definition")
        if definition is not None:
            before, self.answering = self.answering, bool(self.routes.get(node.start_point[0] + 1) or self.routes.get(definition.start_point[0] + 1))
            self.statement(definition, depth)
            self.answering = before

    def marks(self, node: Node) -> None:
        """The annotations of Java."""
        found = next((c for c in node.named_children if c.type == "modifiers"), None)
        for one in found.named_children if found is not None else ():
            if one.type not in ("marker_annotation", "annotation"):
                continue
            name = _text(one.child_by_field_name("name"))
            route = self.routes.get(one.start_point[0] + 1) or self.routes.get(node.start_point[0] + 1)
            if name.endswith("Mapping") and route and node.type == "method_declaration":
                self.say(one, f"The method below answers {listed([a for a, _ in route], 3)}.", "http", "decorators")
            elif name == "RequestMapping" and self.quote(one):
                self.say(one, f"All addresses in here begin like this: {self.quote(one)}.", "http")
            elif name in ANNOTATIONS:
                self.say(one, ANNOTATIONS[name], "decorators", *filter(None, [ANNOTATION_IDEAS.get(name)]))

    # types

    def on_type_alias_declaration(self, node: Node, depth: int) -> None:
        value = node.child_by_field_name("value")
        name = self.quote(node.child_by_field_name("name"))
        if value is not None and value.type == "object_type":
            self.a_shape(node, name, value)
        elif value is not None and self.quote(value):
            self.say(node, f"The type {name} stands for {self.quote(value)}.", "types")

    def a_shape(self, node: Node, name: str, body: Node | None) -> None:
        fields = [c.child_by_field_name("name") for c in body.named_children if c.type in ("property_signature", "method_signature")] if body is not None else []
        shown = self.names([f for f in fields if f is not None], 6)
        self.say(node, f"The type {name} says what such a value looks like{f': it has {shown}' if shown else ''}.", "types")

    # --- values ---------------------------------------------------------

    def evaluate(self, node: Node, depth: int = 0) -> Doing:
        node = unwrapped(node)
        line = node.start_point[0] + 1
        if node.type in AWAITS and node.named_children:
            inner = self.evaluate(node.named_children[0], depth + 1) if depth < 3 else Doing()
            return Doing(inner.does or (f"waits for {inner.thing}" if inner.thing else ""), "", bool(inner.does), ["async", *inner.ideas])
        if node.type in CALLS:
            return self.calling(node, line, depth)
        if node.type in CREATES:
            kind = self.quote(node.child_by_field_name("constructor") or node.child_by_field_name("type"))
            return Doing(f"creates a new {kind}" if kind else "")
        if node.type in ("list_comprehension", "set_comprehension", "dictionary_comprehension", "generator_expression"):
            loop = next((c for c in node.named_children if c.type == "for_in_clause"), None)
            of = self.quote(loop.child_by_field_name("right")) if loop is not None else ""
            fits = " that fits" if any(c.type == "if_clause" for c in node.named_children) else ""
            return Doing(f"goes through {of} and collects a value for each entry{fits}" if of else "", ideas=["lists"])
        if _text(node) in ("''", '""', "``"):
            return Doing(thing="an empty text")
        if node.type in ("array", "list") and not node.named_children:
            return Doing(thing="an empty list")
        if node.type in ("array", "list") and (len(node.named_children) > 3 or node.start_point[0] != node.end_point[0]):
            number = sum(c.type not in NOTHING for c in node.named_children)
            return Doing(thing=f"a list with {number} {'entry' if number == 1 else 'entries'}", ideas=["unpacking"] if any(c.type == "spread_element" for c in node.named_children) else [])
        if node.type in ("object", "dictionary") and not node.named_children:
            return Doing(thing="an empty object" if node.type == "object" else "an empty dictionary")
        if node.type in ("object", "dictionary"):
            fields = [c.child_by_field_name("key") or c for c in node.named_children if c.type in ("pair", "shorthand_property_identifier")]
            spread = any(c.type in ("spread_element", "dictionary_splat") for c in node.named_children)
            shown = self.names(fields, 5) if not self.hidden(node) else ""
            return Doing(thing=f"an object with {shown}" if shown else "an object", ideas=["unpacking"] if spread else [])
        if node.type in ("ternary_expression", "conditional_expression"):
            parts = [node.child_by_field_name(n) for n in ("condition", "consequence", "alternative")] if node.child_by_field_name("condition") else [
                node.named_children[1], node.named_children[0], node.named_children[2]] if len(node.named_children) == 3 else []
            shown = [self.quote(p, 44) for p in parts]
            return Doing(thing=f"{shown[1]} if {shown[0]}, and {shown[2]} if not") if len(shown) == 3 and all(shown) else Doing()
        if node.type in ("binary_expression", "boolean_operator"):
            sign = _text(node.child_by_field_name("operator"))
            left, right = self.quote(node.child_by_field_name("left"), 44), self.quote(node.child_by_field_name("right"), 44)
            if left and right and sign in ("??", "||", "or"):
                return Doing(thing=f"{left}, or {right} if {'that is missing' if sign == '??' else 'that is empty or missing'}", ideas=["missing"])
        if node.type in VALUES:
            return Doing(thing="a function", ideas=["callbacks"])
        if node.type in JSX:
            return Doing(thing="a piece of the screen")
        return Doing(thing=self.quote(node), ideas=self.missing(node))

    @staticmethod
    def checked(node: Node) -> Node | None:
        """`reply.status` in `expect(reply.status).toBe(400)`."""
        for _ in range(8):
            owner = _owner(node)
            if owner is None:
                break
            node = owner
        found = _arguments(node) if node.type in CALLS else []
        return found[0] if len(found) == 1 and found[0].type not in VALUES else None

    def calling(self, node: Node, line: int, depth: int = 0) -> Doing:
        name, ideas = self.callee(node), []
        lines = range(line, min(node.end_point[0] + 1, line + 8) + 1)
        used = next((self.data[n] for n in lines if n in self.data), None)
        sent = next((self.requests[n] for n in lines if n in self.requests), None)
        last = name.rsplit(".", 1)[-1]
        arguments = _arguments(node)
        name = name.replace("bcryptjs.", "bcrypt.")
        if name in self.states:
            return Doing("changes what the component remembers", ideas=["state"])
        if name in self.leads:
            return Doing(self.leads[name])
        if last in ("then", "catch", "finally") and _owner(node) is not None and not self.path.endswith(".py"):
            inner = unwrapped(_owner(node))
            for _ in range(10):
                if inner.type not in CALLS or self.callee(inner).rsplit(".", 1)[-1] not in ("then", "catch", "finally") or _owner(inner) is None:
                    break
                inner = unwrapped(_owner(inner))
            first = self.evaluate(inner, depth + 1) if depth < 3 else Doing()
            if first.does:
                return Doing(f"{first.does}, and goes on with the code inside when the answer is there", ideas=["async", *first.ideas])
        if last in ("on", "emit") and "." in name and arguments and arguments[0].type == "string" and self.quote(arguments[0]):
            live = ["realtime"] if re.search(r"socket|\bio\b", name, re.IGNORECASE) else []
            return Doing(f"waits for {self.quote(arguments[0])} and then runs the code inside" if last == "on" else f"sends out {self.quote(arguments[0])} to whoever waits for it", ideas=live)
        if name.startswith("styled.") and not arguments:
            return Doing(f"makes a component from {self.quote(node.child_by_field_name('function'))} with a look of its own", ideas=["components"])
        if name in ("it", "test", "describe") and arguments and self.quote(arguments[0], 90):
            return Doing(f"{'groups tests' if name == 'describe' else 'is a test'}: {self.quote(arguments[0], 90)}", ideas=["tests"])
        if name.startswith("expect(…)"):
            return Doing(f"checks {self.quote(self.checked(node)) or 'the result'}, and the test fails if it isn't as expected", ideas=["tests"])
        if last in LISTS and "." in name and any(a.type in VALUES | {"identifier"} for a in arguments[:1]) and not used:
            of = self.quote(unwrapped(_owner(node) or node), 44)
            return Doing(LISTS[last].format(of=of or "the list"), ideas=["lists"])
        if used:
            action, target = used
            if re.match(r"(?:select|insert|update|delete)\b", name):  # SQLAlchemy: the query is sent later
                return Doing(f"prepares a query for `{target}`", ideas=["orm"])
            verb = {"read": f"reads `{target}` from the database", "write": f"saves to `{target}` in the database", "delete": f"deletes from `{target}` in the database"}.get(
                action, f"works with `{target}` in the database")
            return Doing(verb, ideas=["orm"])
        if sent:
            return Doing(f"sends {sent} to the server", ideas=["http"])
        if last == "render" and not (name == "render" and self.path.endswith(".py")):  # only Django fills a page with a bare `render`
            if arguments and arguments[0].type.startswith("jsx_"):
                return Doing("draws this on the page", ideas=["components"])
            return Doing(f"calls {self.quote(node.child_by_field_name('function')) or '`render`'}")
        known = next((k for k in (name, ".".join(name.split(".")[-2:]), last) if k in KNOWN), None)
        if known and (known == name or "." in known or last not in ("abort", "cors", "print", "redirect")):
            return Doing(KNOWN[known], ideas=[IDEAS[known]] if known in IDEAS else ideas)
        if last in PIECES and "." in name and not used and not NO_PIECES.search(name):
            of = _owner(node)
            while of is not None and of.type in CALLS and self.callee(of).rsplit(".", 1)[-1] == last and _owner(of) is not None:
                of = _owner(of)  # `a.replace(…).replace(…)`
            shown = self.quote(unwrapped(of), 44) if of is not None else ""
            if shown:
                return Doing(PIECES[last].format(of=shown))
        if last == "fetch" and arguments and self.quote(arguments[0]):
            return Doing(f"sends a request to {self.quote(arguments[0])}", ideas=["http"])
        if name == "require" and arguments:
            module = _text(arguments[0]).strip("'\"")
            file = self.own(module)
            return Doing(thing=f"the project's own file `{file}`" if file else f"the package `{module}`", ideas=["modules"]) if len(module) < 80 and "`" not in module else Doing()
        if self.path.endswith(".py") and re.match(r"[A-Z]\w*[a-z]\w*$", last) and name == last:
            return Doing(f"creates a new `{name}`")
        return Doing(f"calls `{name}`" if name else "", ideas=["callbacks"] if any(a.type in VALUES for a in arguments) else [])

    def callee(self, call: Node) -> str:
        """`supabase.from(…).select` for a chain of calls. Empty if it is too long or secret."""
        if self.hidden(call) and self.hidden(call.child_by_field_name("function") or call):
            return ""
        parts: list[str] = []
        node: Node | None = call
        for _ in range(12):
            if node is None:
                break
            if node.type == "method_invocation":
                parts.append(_text(node.child_by_field_name("name")) + ("" if node is call else "(…)"))
                node = node.child_by_field_name("object")
            elif node.type in CALLS:
                if node is not call:
                    parts.append("(…)")
                node = node.child_by_field_name("function")
            elif node.type in ("member_expression", "attribute", "field_access"):
                last = node.child_by_field_name("property") or node.child_by_field_name("attribute") or node.child_by_field_name("field")
                parts.append(_text(last))
                node = node.child_by_field_name("object")
            elif node.type in ("identifier", "this", "super", "type_identifier"):
                parts.append(_text(node))
                break
            else:
                node = unwrapped(node)
                if node.type in WRAPPERS | AWAITS or node.type not in CALLS | {"member_expression", "attribute"}:
                    parts.append("…")
                    break
        text = ""
        for part in reversed(parts):
            text += part if part == "(…)" or not text else f".{part}"
        return text if text and len(text) <= 80 and "`" not in text else ""

    def missing(self, node: Node | None) -> list[str]:
        """`a?.b`: the value may not be there."""
        return ["missing"] if node is not None and re.search(r"\?\.[\w\[(]", _text(node)[:300]) and not self.path.endswith(".py") else []

    def explore(self, node: Node, depth: int) -> None:
        """Functions inside a value, such as the one given to `useEffect`, and what is drawn there."""
        if depth > DEEPEST:
            return
        waiting = [node]
        while waiting:
            one = waiting.pop()
            if one.type in VALUES:
                self.body(one, depth + 1)
            elif one.type in JSX:
                self.drawing(one, depth + 1)
            elif one.type == "method_definition" or one.type in CLASSES:
                self.statement(one, depth + 1)
            else:
                waiting += reversed(one.named_children)

    # --- JSX ------------------------------------------------------------

    def drawing(self, node: Node, depth: int) -> None:
        """What decides about the screen: repetitions, conditions and events."""
        if depth > DEEPEST:
            return
        waiting = [node]
        while waiting:
            one = waiting.pop()
            if one.type == "jsx_attribute":
                self.attribute(one, depth)
            elif one.type == "jsx_expression" and one.named_children:
                self.inserted(one, unwrapped(one.named_children[0]), depth)
            else:
                waiting += reversed(one.named_children)

    def attribute(self, node: Node, depth: int) -> None:
        name = _text(node.named_children[0])
        value = node.named_children[1] if len(node.named_children) > 1 else None
        inner = unwrapped(value.named_children[0]) if value is not None and value.type == "jsx_expression" and value.named_children else None
        if name == "dangerouslySetInnerHTML":
            self.say(node, "Puts text on the page as HTML. That is only safe if no stranger can write this text.", "injections")
        elif name in EVENTS and inner is not None:
            what = inner.child_by_field_name("body") if inner.type in VALUES else inner
            shown = self.quote(what) if what is not None and what.type != "statement_block" else ""
            self.say(node, f"{EVENTS[name]} {shown or 'the code in the brackets'}.", *(["forms"] if name == "onSubmit" else ["callbacks"]))
        if inner is not None:
            self.explore(inner, depth)

    def inserted(self, node: Node, value: Node, depth: int) -> None:
        if value.type == "binary_expression" and _text(value.child_by_field_name("operator")) == "&&":
            condition = self.quote(value.child_by_field_name("left"))
            self.say(node, f"The part below is only shown if {condition}." if condition else "")
        elif value.type == "ternary_expression":
            condition = self.quote(value.child_by_field_name("condition"))
            self.say(node, f"Shows the first part if {condition}, and the second one if not." if condition else "")
        elif value.type == "call_expression" and self.callee(value).endswith(".map"):
            of = self.quote(_owner(value))
            self.say(node, f"Repeats the part below for each entry of {of or 'the list'}.", "lists")
        self.explore(value, depth)


def unwrapped(node: Node) -> Node:
    """Without brackets and notes for TypeScript around it."""
    for _ in range(20):
        if node.type not in WRAPPERS or not node.named_children:
            break
        node = node.named_children[-1] if node.type in ("cast_expression", "type_assertion") else node.named_children[0]
    return node


def listed(names: list[str], most: int) -> str:
    shown = [*names[: most - 1], f"{len(names) - most + 1} more"] if len(names) > most else names
    return "" if not shown else shown[0] if len(shown) == 1 else f"{', '.join(shown[:-1])} and {shown[-1]}"


def joined(doing: Doing, then: str) -> str:
    """`Calls f, waits for the answer and keeps it as x.`"""
    if doing.waits:
        return f"{_upper(doing.does)}, waits for the answer and {then.format(it='it')}."
    then = then.format(it="the answer")
    return f"{_upper(doing.does)}. {_upper(then)}." if re.search(r" and |,|^keeps", doing.does) else f"{_upper(doing.does)} and {then}."


def _text(node: Node | None) -> str:
    return node.text.decode("utf-8", "replace") if node is not None and node.text else ""


def _upper(text: str) -> str:
    return text[:1].upper() + text[1:]


def _arguments(call: Node) -> list[Node]:
    found = call.child_by_field_name("arguments")
    return [c for c in found.named_children if c.type not in NOTHING] if found is not None else []


def _owner(call: Node) -> Node | None:
    """`items` in `items.map(…)`."""
    function = call.child_by_field_name("function")
    return (function if function is not None else call).child_by_field_name("object")


def _tag(node: Node) -> Node | None:
    return node.child_by_field_name("name") if node.type in ("jsx_opening_element", "jsx_self_closing_element") else None
