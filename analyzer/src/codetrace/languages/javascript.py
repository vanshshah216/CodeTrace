from __future__ import annotations

import tree_sitter_javascript
import tree_sitter_typescript
from tree_sitter import Language, Node

from ..facts import Arg, Call, FileFacts, Import, Parts
from .base import Extractor, line, text

JAVASCRIPT = Language(tree_sitter_javascript.language())
TYPESCRIPT = Language(tree_sitter_typescript.language_typescript())
TSX = Language(tree_sitter_typescript.language_tsx())

FUNCTIONS = {"arrow_function", "function_expression", "function", "generator_function"}
CLASSES = {"class_declaration", "abstract_class_declaration", "class"}
WRAPPED = {
    "parenthesized_expression",
    "await_expression",
    "non_null_expression",
    "as_expression",
    "satisfies_expression",
}
VERBS = {"get", "post", "put", "patch", "delete", "all", "use", "head", "options"}
# `const f = wrapper(() => ...)` where f still behaves like the inner function.
FUNCTION_WRAPPERS = {
    "memo", "forwardref", "usecallback", "observer", "debounce", "throttle", "cache",
    "asynchandler", "expressasynchandler", "catchasync", "catchasyncerror", "catchasyncerrors",
    "asyncwrapper", "wrapasync", "asyncwrap", "trycatch", "createasyncthunk", "useeffectevent",
}
CALLBACK_KEYS = {"queryFn", "mutationFn", "loader", "action"}


def grammar_for(path: str) -> Language:
    return TSX if path.endswith(".tsx") else TYPESCRIPT if path.endswith(".ts") else JAVASCRIPT


def extract(path: str, source: bytes, language: str) -> FileFacts:
    return _JavaScript(path, source, language, grammar_for(path)).run()


def unwrap(node: Node) -> Node:
    while node.type in WRAPPED and node.named_children:
        node = node.named_children[0]
    return node


def is_call(node: Node, name: str) -> bool:
    return node.type == "call_expression" and text(node.child_by_field_name("function")) == name


class _JavaScript(Extractor):
    def run(self) -> FileFacts:
        for child in self.root.children:
            self.visit(child, self.module)
        return self.facts

    def visit(self, node: Node | None, scope: str) -> None:
        if node is None or not node.is_named:  # a part missing from broken code, or a bare keyword
            return
        if node.type in CLASSES:
            self.visit_class(node, scope)
        elif node.type in FUNCTIONS:  # anonymous: its calls belong to the enclosing symbol
            self.read_parameters(node, scope)
            self.visit(node.child_by_field_name("body"), scope)
        else:
            handler = getattr(self, f"visit_{node.type}", None)
            if handler:
                handler(node, scope)
            else:
                for child in node.children:
                    self.visit(child, scope)

    # --- modules --------------------------------------------------------

    def visit_import_statement(self, node: Node, scope: str) -> None:
        source = node.child_by_field_name("source")
        clause = next((c for c in node.children if c.type == "import_clause"), None)
        if source is None or clause is None:
            return
        module = text(source)[1:-1]
        for child in clause.named_children:
            if child.type == "identifier":
                self.facts.imports[text(child)] = Import(module, "default", line(node))
            elif child.type == "namespace_import":
                self.facts.imports[text(child.named_children[0])] = Import(module, None, line(node))
            elif child.type == "named_imports":
                for spec in child.named_children:
                    name = text(spec.child_by_field_name("name"))
                    alias = text(spec.child_by_field_name("alias")) or name
                    self.facts.imports[alias] = Import(module, name, line(node))

    def visit_export_statement(self, node: Node, scope: str) -> None:
        source = node.child_by_field_name("source")
        module = text(source)[1:-1] if source else None
        clause = next((c for c in node.children if c.type == "export_clause"), None)
        if clause:
            for spec in clause.named_children:
                name = text(spec.child_by_field_name("name"))
                alias = text(spec.child_by_field_name("alias")) or name
                if module:
                    self.facts.reexports.append((alias, module, name))
                else:
                    self.facts.exports[alias] = name
            return
        if module:
            self.facts.reexports.append(("*", module, "*"))
            return
        is_default = any(c.type == "default" for c in node.children)
        declaration = node.child_by_field_name("declaration") or node.child_by_field_name("value")
        if declaration is None:
            return
        if is_default:
            self.export_value("default", declaration, scope)
            return
        before = set(self.facts.symbols)
        self.visit(declaration, scope)
        for name in self.declared_names(declaration):
            self.facts.exports[name] = name
        for symbol_id in set(self.facts.symbols) - before:
            symbol = self.facts.symbols[symbol_id]
            if symbol.parent is None:
                self.facts.exports[symbol.name] = symbol.name

    def declared_names(self, node: Node) -> list[str]:
        if node.type in ("lexical_declaration", "variable_declaration"):
            names = [d.child_by_field_name("name") for d in node.named_children]
            return [text(n) for n in names if n is not None and n.type == "identifier"]
        name = node.child_by_field_name("name")
        return [text(name)] if name else []

    def export_value(self, exported: str, node: Node, scope: str) -> None:
        """`export default <node>`, `module.exports = <node>` or `exports.x = <node>`."""
        node = unwrap(node)
        if is_call(node, "require") and (module := self.required_module(node)):
            self.facts.reexports.append((exported, module, None))
            return
        if node.type == "identifier":
            self.facts.exports[exported] = text(node)
            return
        if node.type in ("function_declaration", "generator_function_declaration", *CLASSES):
            name = text(node.child_by_field_name("name"))
            if name:
                self.visit(node, scope)
                self.facts.exports[exported] = name
                return
        if node.type == "object" and exported == "default":
            for name, value in self.object_entries(node):
                if value.type == "identifier":
                    self.facts.exports[name] = text(value)
                elif is_call(value, "require"):
                    self.export_value(name, value, scope)
                elif value.type == "member_expression":
                    self.visit(value, scope)
                else:
                    self.define(name, value, value, scope)
                    self.facts.exports[name] = name
            return
        if node.type == "call_expression":  # export default memo(Page), connect(a)(Page)
            arguments = node.child_by_field_name("arguments")
            named = [c for c in arguments.named_children if c.type == "identifier"]
            known = {text(c): self.facts.symbols.get(f"{self.facts.path}::{text(c)}") for c in named}
            local = [c for c in named if known[text(c)] and known[text(c)].kind in ("function", "class")]
            if local:
                self.visit(node, scope)
                self.facts.exports[exported] = text(local[0])
                return
        self.define(exported, node, node, scope)
        self.facts.exports[exported] = exported

    def object_entries(self, node: Node):
        for child in node.named_children:
            if child.type == "pair":
                yield text(child.child_by_field_name("key")).strip("'\""), child.child_by_field_name("value")
            elif child.type == "shorthand_property_identifier":
                yield text(child), child
            elif child.type == "method_definition":
                yield text(child.child_by_field_name("name")), child

    def visit_shorthand_property_identifier(self, node: Node, scope: str) -> None:
        return

    # --- declarations ---------------------------------------------------

    def visit_function_declaration(self, node: Node, scope: str) -> None:
        self.define_function(text(node.child_by_field_name("name")), node, node, scope)

    visit_generator_function_declaration = visit_function_declaration

    def define_function(self, name: str, function: Node, whole: Node, scope: str, kind: str = "function") -> str:
        fid = self.add_symbol(whole, name, kind, scope)
        self.facts.params[fid] = self.read_parameters(function, fid)
        self.read_return_type(function, fid)
        body = function.child_by_field_name("body")
        if body is not None:
            self.visit(body, fid)
        return fid

    def read_return_type(self, function: Node, fid: str) -> None:
        returns = function.child_by_field_name("return_type")
        declared = returns.named_children[0] if returns is not None and returns.named_children else None
        if declared is not None and declared.type == "generic_type":
            arguments = declared.child_by_field_name("type_arguments")
            if text(declared.child_by_field_name("name")) == "Promise" and arguments and arguments.named_children:
                declared = arguments.named_children[0]
        if declared is not None and declared.type == "type_identifier":
            self.facts.returns[fid] = text(declared)

    def define(self, name: str, value: Node, whole: Node, scope: str) -> str:
        """Create a symbol for `name = value` and visit the value inside it."""
        value = unwrap(value)
        if value.type in FUNCTIONS or value.type == "method_definition":
            return self.define_function(name, value, whole, scope)
        if value.type == "call_expression":
            callee = self.read_chain(value.child_by_field_name("function"))
            inner = [c for c in value.child_by_field_name("arguments").named_children if c.type in FUNCTIONS]
            if callee and callee[-1].replace("_", "").lower() in FUNCTION_WRAPPERS and inner:
                fid = self.define_function(name, inner[0], whole, scope)
                self.add_call(Call(fid, callee[:-1], callee[-1], line(value)))
                return fid
        sid = self.add_symbol(whole, name, "variable", scope)
        self.remember_value((scope, name), value)
        if value.type == "object":
            self.define_members(value, sid)
        else:
            self.visit(value, sid)
        return sid

    def define_members(self, node: Node, owner: str) -> None:
        for name, value in self.object_entries(node):
            inner = unwrap(value)
            if inner.type in FUNCTIONS or inner.type == "method_definition":
                self.define_function(name, inner, value, owner, "method")
            elif inner.type == "object":
                self.define_members(inner, self.add_symbol(value, name, "variable", owner))
            else:
                self.visit(value, owner)

    def visit_class(self, node: Node, scope: str) -> None:
        class_id = self.add_symbol(node, text(node.child_by_field_name("name")) or "default", "class", scope)
        heritage = next((c for c in node.children if c.type == "class_heritage"), None)
        bases: list[str] = []
        for clause in heritage.named_children if heritage else []:
            if clause.type == "identifier":  # JavaScript grammar has no extends_clause
                bases.append(text(clause))
            else:
                bases += [text(c).split("<")[0] for c in clause.named_children if c.type != "type_arguments"]
        self.facts.bases[class_id] = bases
        body = node.child_by_field_name("body")
        for member in body.named_children if body is not None else []:
            name = text(member.child_by_field_name("name") or member.child_by_field_name("property"))
            if member.type == "method_definition":
                self.define_function(name, member, member, class_id, "method")
            elif member.type in ("public_field_definition", "field_definition"):
                self.read_annotation(member, class_id, name)
                value = member.child_by_field_name("value")
                if value is None:
                    continue
                if unwrap(value).type in FUNCTIONS:
                    self.define_function(name, unwrap(value), member, class_id, "method")
                else:
                    self.remember_value((class_id, name), unwrap(value))
                    self.visit(value, class_id)

    def visit_interface_declaration(self, node: Node, scope: str) -> None:
        self.add_symbol(node, text(node.child_by_field_name("name")), "interface", scope)

    def visit_type_alias_declaration(self, node: Node, scope: str) -> None:
        return

    def visit_variable_declarator(self, node: Node, scope: str) -> None:
        target, value = node.child_by_field_name("name"), node.child_by_field_name("value")
        if target is None:
            return
        if target.type != "identifier":
            self.read_destructuring(target, value, scope, line(node))
            if value is not None and not is_call(value, "require"):
                self.visit(value, scope)
            return
        name = text(target)
        if value is None:
            self.facts.locals.add((scope, name))
            self.read_annotation(node, scope, name)
            return
        inner = unwrap(value)
        if is_call(inner, "require") and (module := self.required_module(inner)):
            self.facts.imports[name] = Import(module, None, line(node))
            return
        if inner.type == "member_expression":
            owner = inner.child_by_field_name("object")
            if is_call(owner, "require") and (module := self.required_module(owner)):
                prop = text(inner.child_by_field_name("property"))
                self.facts.imports[name] = Import(module, prop, line(node))
                return
        self.read_annotation(node, scope, name)
        # Callbacks share the scope around them, so check that this really is a top-level declaration.
        around = node.parent.parent  # None in some broken code
        top = scope == self.module and around is not None and around.type in ("program", "export_statement")
        callee = self.read_chain(inner.child_by_field_name("function")) if inner.type == "call_expression" else None
        wraps = callee is not None and callee[-1].replace("_", "").lower() in FUNCTION_WRAPPERS
        structured = inner.type in ("call_expression", "new_expression", "object", "binary_expression")
        if inner.type in FUNCTIONS or wraps or (top and structured):
            self.define(name, inner, node, scope)
            return
        self.facts.locals.add((scope, name))
        self.note_assignment((scope, name))
        self.remember_value((scope, name), inner)
        if inner.type == "array":
            self.facts.lists[(scope, name)] = self.read_argument(inner, scope).items
        self.visit(value, scope)

    def required_module(self, node: Node) -> str | None:
        arguments = node.child_by_field_name("arguments").named_children
        return text(arguments[0])[1:-1] if arguments and arguments[0].type == "string" else None

    def read_destructuring(self, target: Node, value: Node | None, scope: str, at: int) -> None:
        module = self.required_module(unwrap(value)) if value is not None and is_call(unwrap(value), "require") else None
        for child in target.named_children:
            if child.type == "shorthand_property_identifier_pattern":
                original = local = text(child)
            elif child.type == "pair_pattern":
                original, local = text(child.child_by_field_name("key")), text(child.child_by_field_name("value"))
            else:
                self.bind_pattern(child, scope)
                continue
            if module:
                self.facts.imports[local] = Import(module, original, at)
            else:
                self.facts.locals.add((scope, local))

    def read_parameters(self, function: Node, scope: str) -> list[str]:
        single = function.child_by_field_name("parameter")
        group = function.child_by_field_name("parameters")
        names: list[str] = []
        for param in [single] if single else (group.named_children if group else []):
            pattern = param.child_by_field_name("pattern") or param
            if pattern.type == "assignment_pattern":
                pattern = pattern.child_by_field_name("left")
            names.append(text(pattern) if pattern.type == "identifier" else "")
            self.bind_pattern(pattern, scope)
            if names[-1]:
                self.read_annotation(param, scope, names[-1])
                modifiers = {c.type for c in param.children}
                owner = self.enclosing_class(scope)
                if owner and modifiers & {"accessibility_modifier", "readonly", "override_modifier"}:
                    self.read_annotation(param, owner, names[-1])
        return names

    def bind_pattern(self, node: Node, scope: str) -> None:
        if node.type in ("identifier", "shorthand_property_identifier_pattern"):
            self.facts.locals.add((scope, text(node)))
        elif node.type in ("object_pattern", "array_pattern", "rest_pattern", "pair_pattern",
                           "assignment_pattern", "object_assignment_pattern"):
            for child in node.named_children:
                self.bind_pattern(child, scope)

    def visit_catch_clause(self, node: Node, scope: str) -> None:
        parameter = node.child_by_field_name("parameter")
        if parameter is not None:
            self.bind_pattern(parameter, scope)
        self.visit(node.child_by_field_name("body"), scope)

    def visit_for_in_statement(self, node: Node, scope: str) -> None:
        self.bind_pattern(node.child_by_field_name("left"), scope)
        for child in node.children:
            self.visit(child, scope)

    def read_annotation(self, node: Node, scope: str, name: str) -> None:
        annotation = node.child_by_field_name("type")
        if annotation is None or not annotation.named_children:
            return
        declared = annotation.named_children[0]
        if declared.type == "generic_type":
            declared = declared.child_by_field_name("name")
        if declared is not None and declared.type == "type_identifier":
            self.facts.types[(scope, name)] = text(declared)

    def remember_value(self, key: tuple[str, str], value: Node) -> None:
        if value.type == "binary_expression":  # cached ?? new Client(), models.X || model(...)
            right = unwrap(value.child_by_field_name("right"))
            if right.type in ("new_expression", "call_expression"):
                value = right
        if value.type == "new_expression":
            chain = self.read_chain(value.child_by_field_name("constructor"))
            if chain:
                self.facts.types.setdefault(key, ".".join(chain))
                self.facts.inits[key] = self.read_call(value, key[0])
        elif value.type == "call_expression":
            call = self.read_call(value, key[0])
            if call:
                self.facts.inits[key] = call
        else:
            parts = self.read_string(value)
            if parts is not None:
                self.facts.strings[key] = parts

    def visit_assignment_expression(self, node: Node, scope: str) -> None:
        left, right = node.child_by_field_name("left"), node.child_by_field_name("right")
        target = text(left)
        value = unwrap(right)
        if scope == self.module and target == "module.exports":
            self.export_value("default", right, scope)
        elif scope == self.module and target.startswith(("exports.", "module.exports.")):
            self.export_value(target.rsplit(".", 1)[1], right, scope)
        elif target.startswith("this.") and target.count(".") == 1 and (owner := self.enclosing_class(scope)):
            name = target[5:]
            if value.type in FUNCTIONS:
                self.define_function(name, value, node, owner, "method")
                return
            if value.type == "identifier" and (scope, text(value)) in self.facts.types:
                self.facts.types.setdefault((owner, name), self.facts.types[(scope, text(value))])
            else:
                self.remember_value((owner, name), value)
            self.note_assignment((owner, name))
            self.visit(right, scope)
        elif value.type in FUNCTIONS and left.type == "member_expression":
            self.define_function(target, value, node, scope)
        else:
            if left.type == "identifier":
                self.note_change(scope, target)
            self.visit(right, scope)

    def visit_augmented_assignment_expression(self, node: Node, scope: str) -> None:
        left, right = node.child_by_field_name("left"), node.child_by_field_name("right")
        added = self.read_string(right)
        # Adding a query string leaves the path of a URL as it was.
        if left.type == "identifier" and not (added and added[0][1].startswith(("?", "&"))):
            self.note_change(scope, text(left))
        self.visit(right, scope)

    def note_change(self, scope: str, name: str) -> None:
        """Assigning to a variable that may belong to a surrounding function."""
        at: str | None = scope
        while at and (at, name) not in self._assigned and (at, name) not in self.facts.locals:
            at = self.facts.symbols[at].parent
        self.facts.reassigned.add((at or self.module, name))

    # --- expressions ----------------------------------------------------

    def visit_call_expression(self, node: Node, scope: str) -> None:
        call = self.read_call(node, scope)
        arguments = node.child_by_field_name("arguments")
        inline: set[int] = set()
        if call and call.name in VERBS and arguments.type == "arguments":
            path = call.kwargs.get("route path") or (call.args[0] if call.args else None)
            for index, child in enumerate(c for c in arguments.named_children if c.type != "comment"):
                function = self.inline_handler(child)
                if function is not None and path is not None and path.parts is not None:
                    shown = "".join(value for _, value in path.parts) or "/"
                    fid = self.define_function(f"{call.name.upper()} {shown}", function, child, scope, "handler")
                    call.args[index] = Arg(name=fid, is_function=True)
                    inline.add(child.id)
        if call:
            self.add_call(call)
            if call.name == "forEach" and len(call.receiver) == 1:  # routes.forEach((r) => router.use(r.path, r.route))
                callback = next((c for c in arguments.named_children if c.type in FUNCTIONS), None)
                item = self.read_parameters(callback, scope)[:1] if callback else None
                if item and item[0]:
                    self.facts.loops.append((scope, item[0], call.receiver[0], line(callback), callback.end_point[0] + 1))
        self.visit(node.child_by_field_name("function"), scope)
        for child in arguments.children:
            if child.id not in inline:
                self.visit(child, scope)

    def inline_handler(self, node: Node) -> Node | None:
        """An inline route handler, including `asyncHandler(async (req, res) => ...)`."""
        node = unwrap(node)
        if node.type in FUNCTIONS:
            return node
        if node.type == "call_expression":
            callee = self.read_chain(node.child_by_field_name("function"))
            inner = [c for c in node.child_by_field_name("arguments").named_children if c.type in FUNCTIONS]
            if callee and callee[-1].replace("_", "").lower() in FUNCTION_WRAPPERS and inner:
                return inner[0]
        return None

    def visit_new_expression(self, node: Node, scope: str) -> None:
        call = self.read_call(node, scope)
        if call:
            self.add_call(call)
        arguments = node.child_by_field_name("arguments")
        if arguments is not None:
            self.visit(arguments, scope)

    def read_call(self, node: Node, scope: str) -> Call | None:
        is_new = node.type == "new_expression"
        callee = node.child_by_field_name("constructor" if is_new else "function")
        chain = self.read_chain(callee)
        if chain == ("require()",) and (module := self.required_module(unwrap(callee))):  # require("./routes")(app)
            chain = (f"require:{module}",)
            self.facts.imports[chain[0]] = Import(module, None, line(node))
        if chain is None:
            return None
        name = unwrap(callee).child_by_field_name("property") or node  # in a chain over several lines, the name proves the call
        call = Call(scope, chain[:-1], chain[-1], line(name), "creates" if is_new else "calls", start=line(node))
        arguments = node.child_by_field_name("arguments")
        if arguments is not None and arguments.type == "arguments":
            call.args = [self.read_argument(c, scope) for c in arguments.named_children if c.type != "comment"]
        # router.route("/x").get(a).post(b): remember the path given to route()
        owner = unwrap(callee).child_by_field_name("object") if callee.type == "member_expression" else None
        while owner is not None and owner.type == "call_expression":
            inner = owner.child_by_field_name("function")
            if inner.type != "member_expression":
                break
            if text(inner.child_by_field_name("property")) == "route":
                given = owner.child_by_field_name("arguments").named_children
                if given:
                    call.kwargs["route path"] = self.read_argument(given[0], scope)
                break
            owner = inner.child_by_field_name("object")
        return call

    def read_chain(self, node: Node) -> tuple[str, ...] | None:
        node = unwrap(node)
        if node.type in ("identifier", "this", "super", "import"):
            return (text(node),)
        if node.type == "member_expression":
            head = self.read_chain(node.child_by_field_name("object"))
            return (*(head or ("?",)), text(node.child_by_field_name("property")))
        if node.type == "call_expression":
            head = self.read_chain(node.child_by_field_name("function"))
            return (*head[:-1], head[-1] + "()") if head else None
        if node.type == "new_expression":
            head = self.read_chain(node.child_by_field_name("constructor"))
            return ("new " + ".".join(head),) if head else None
        return None

    def read_argument(self, node: Node, scope: str) -> Arg:
        node = unwrap(node)
        if node.type in ("identifier", "member_expression", "shorthand_property_identifier"):
            return Arg(name=text(node))
        if node.type in ("call_expression", "new_expression"):
            return Arg(call=self.read_call(node, scope))
        if node.type == "object":
            return Arg(fields={name: self.read_argument(value, scope) for name, value in self.object_entries(node)})
        if node.type == "array":
            return Arg(items=[self.read_argument(c, scope) for c in node.named_children])
        if node.type in FUNCTIONS:
            return Arg(is_function=True)
        return Arg(parts=self.read_string(node))

    def visit_pair(self, node: Node, scope: str) -> None:
        value = node.child_by_field_name("value")
        if text(node.child_by_field_name("key")) in CALLBACK_KEYS:
            self.add_reference(value, scope, "event")
        self.visit(value, scope)

    def add_reference(self, node: Node, scope: str, kind: str) -> None:
        node = unwrap(node)
        if node.type in ("identifier", "member_expression"):
            chain = self.read_chain(node)
            if chain:
                self.add_call(Call(scope, chain[:-1], chain[-1], line(node), kind))

    # --- JSX ------------------------------------------------------------

    def visit_jsx_opening_element(self, node: Node, scope: str) -> None:
        tag = node.child_by_field_name("name")
        name = text(tag)
        if name[:1].isupper() or "." in name:
            *receiver, last = name.split(".")
            self.add_call(Call(scope, tuple(receiver), last, line(node), "renders"))
        for attribute in node.children_by_field_name("attribute"):
            self.visit(attribute, scope)

    visit_jsx_self_closing_element = visit_jsx_opening_element

    def visit_jsx_attribute(self, node: Node, scope: str) -> None:
        name = text(node.named_children[0])
        value = node.named_children[1] if len(node.named_children) > 1 else None
        if value is None or value.type != "jsx_expression" or not value.named_children:
            return
        expression = unwrap(value.named_children[0])
        if name == "action" or (name.startswith("on") and name[2:3].isupper()):
            self.add_reference(expression, scope, "event")
            if expression.type == "call_expression":  # onSubmit={handleSubmit(save)}
                for argument in expression.child_by_field_name("arguments").named_children:
                    self.add_reference(argument, scope, "event")
        self.visit(expression, scope)

    # --- strings --------------------------------------------------------

    def read_string(self, node: Node) -> Parts | None:
        node = unwrap(node)
        if node.type == "string":
            return [("s", text(node)[1:-1])]
        if node.type == "template_string":
            parts: Parts = []
            for child in node.named_children:
                if child.type == "template_substitution":
                    parts.append(("v", text(child.named_children[0]) if child.named_children else ""))
                elif child.type == "string_fragment":
                    parts.append(("s", text(child)))
            return parts or [("s", text(node).strip("`"))]
        if node.type == "binary_expression":
            operator = text(node.child_by_field_name("operator"))
            left, right = node.child_by_field_name("left"), node.child_by_field_name("right")
            if operator in ("||", "??"):  # process.env.API_URL || "http://localhost:5000"
                fallback = self.read_string(right)
                return fallback if fallback != [("s", "")] else [("v", text(left))]
            if operator == "+":
                a, b = self.read_string(left), self.read_string(right)
                if a is None and b is None:
                    return None
                return (a or [("v", text(left))]) + (b or [("v", text(right))])
        return None
