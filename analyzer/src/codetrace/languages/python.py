from __future__ import annotations

import tree_sitter_python
from tree_sitter import Language, Node

from ..facts import Arg, Call, Decorator, FileFacts, Import, Parts
from .base import Extractor, line, text

GRAMMAR = Language(tree_sitter_python.language())
INJECTORS = {"Depends", "Security"}


def extract(path: str, source: bytes, language: str) -> FileFacts:
    return _Python(path, source, language, GRAMMAR).run()


class _Python(Extractor):
    def run(self) -> FileFacts:
        for child in self.root.children:
            self.visit(child, self.module)
        return self.facts

    # --- statements -----------------------------------------------------

    def visit(self, node: Node, scope: str) -> None:
        handler = getattr(self, f"visit_{node.type}", None)
        if handler:
            handler(node, scope)
        else:
            for child in node.children:
                self.visit(child, scope)

    def visit_import_statement(self, node: Node, scope: str) -> None:
        for name in node.children_by_field_name("name"):
            if name.type == "aliased_import":
                module = text(name.child_by_field_name("name"))
                self.facts.imports[text(name.child_by_field_name("alias"))] = Import(
                    module, None, line(node)
                )
            else:
                module = text(name)
                self.facts.imports[module] = Import(module, None, line(node))

    def visit_import_from_statement(self, node: Node, scope: str) -> None:
        module = text(node.child_by_field_name("module_name"))
        if any(c.type == "wildcard_import" for c in node.children):
            self.facts.star_imports.append(module)
        for name in node.children_by_field_name("name"):
            if name.type == "aliased_import":
                original = text(name.child_by_field_name("name"))
                local = text(name.child_by_field_name("alias"))
            else:
                original = local = text(name)
            self.facts.imports[local] = Import(module, original, line(node))

    def visit_decorated_definition(self, node: Node, scope: str) -> None:
        definition = node.child_by_field_name("definition")
        target = self.visit(definition, scope) or self._last_defined
        for child in node.children:
            if child.type != "decorator":
                continue
            expression = child.named_children[0]
            call = (
                self.read_call(expression, scope)
                if expression.type == "call"
                else self.reference(expression, scope)
            )
            if call:
                self.facts.decorators.append(Decorator(target, call))
                self.add_call(Call(target, call.receiver, call.name, call.line, "decorates", call.args, call.kwargs))
            if expression.type == "call":
                self.visit(expression.child_by_field_name("arguments"), target)

    def visit_class_definition(self, node: Node, scope: str) -> None:
        class_id = self.add_symbol(node, text(node.child_by_field_name("name")), "class", scope)
        supers = node.child_by_field_name("superclasses")
        self.facts.bases[class_id] = (
            [text(c) for c in supers.named_children if c.type in ("identifier", "attribute")]
            if supers
            else []
        )
        for child in node.child_by_field_name("body").children:
            self.visit(child, class_id)
        self._last_defined = class_id

    def visit_function_definition(self, node: Node, scope: str) -> None:
        in_class = self.facts.symbols[scope].kind == "class"
        name = text(node.child_by_field_name("name"))
        fid = self.add_symbol(node, name, "method" if in_class else "function", scope)
        self.read_parameters(node.child_by_field_name("parameters"), fid, scope if in_class else None)
        returns = node.child_by_field_name("return_type")
        if returns is not None and (type_name := self.read_type(returns, fid)):
            self.facts.returns[fid] = type_name
        for child in node.child_by_field_name("body").children:
            self.visit(child, fid)
        self._last_defined = fid

    def read_parameters(self, node: Node, fid: str, class_id: str | None) -> None:
        names: list[str] = []
        for index, param in enumerate(node.named_children):
            target = param if param.type == "identifier" else param.child_by_field_name("name")
            if target is None:  # typed_parameter keeps its name as the first child
                target = param.named_children[0] if param.named_children else None
            name = text(target).lstrip("*")
            if not name:
                continue
            if index == 0 and class_id and name in ("self", "cls"):
                continue
            names.append(name)
            self.facts.locals.add((fid, name))
            annotation = param.child_by_field_name("type")
            if annotation is not None:
                type_name = self.read_type(annotation, fid)
                if type_name:
                    self.facts.types[(fid, name)] = type_name
                    self.facts.param_types.setdefault(fid, []).append((type_name, line(param)))
            default = param.child_by_field_name("value")
            if default is not None:
                self.visit(default, fid)
        self.facts.params[fid] = names

    def read_type(self, node: Node, scope: str) -> str | None:
        """The class a value has: `X`, `X | None`, `Optional[X]`, `Annotated[X, Depends(f)]`."""
        inner = node.named_children[0] if node.type == "type" and node.named_children else node
        if inner.type in ("identifier", "attribute"):
            return text(inner)
        if inner.type == "binary_operator":
            options = [t for c in inner.named_children if (t := self.read_type(c, scope)) not in (None, "None")]
            return options[0] if len(options) == 1 else None
        if inner.type in ("generic_type", "subscript"):
            head = text(inner.named_children[0])
            arguments = [c for c in inner.named_children[1:]]
            if len(arguments) == 1 and arguments[0].type == "type_parameter":
                arguments = arguments[0].named_children
            if head.endswith("Annotated"):
                for extra in arguments[1:]:
                    self.visit(extra, scope)
            if head.split(".")[-1] in ("Annotated", "Optional") and arguments:
                return self.read_type(arguments[0], scope)
        return None

    def visit_assignment(self, node: Node, scope: str) -> None:
        left, right = node.child_by_field_name("left"), node.child_by_field_name("right")
        annotation = node.child_by_field_name("type")
        key = self.assignment_key(left, scope)
        value_scope = scope
        if key and scope == self.module and right is not None:
            if right.type in ("call", "subscript"):
                value_scope = self.add_symbol(node, key[1], "variable", scope)
        elif key and key[0] == scope and self.facts.symbols[scope].kind != "class":
            self.facts.locals.add(key)
        elif left is not None and left.type in ("pattern_list", "tuple_pattern"):
            for child in left.named_children:
                if child.type == "identifier":
                    self.facts.locals.add((scope, text(child)))
        if key:
            self.note_assignment(key)
            if annotation is not None and (declared := self.read_type(annotation, scope)):
                self.facts.types[key] = declared
            if right is not None:
                self.remember_value(key, right, scope)
        if right is not None:
            if right.type == "subscript" and self.read_type(right, value_scope):
                return  # Alias = Annotated[X, Depends(f)], already visited
            self.visit(right, value_scope if right.type != "call" else scope)

    def assignment_key(self, left: Node | None, scope: str) -> tuple[str, str] | None:
        if left is None:
            return None
        if left.type == "identifier":
            return (scope, text(left))
        if left.type == "attribute" and text(left.child_by_field_name("object")) == "self":
            class_id = self.enclosing_class(scope)
            if class_id:
                return (class_id, text(left.child_by_field_name("attribute")))
        return None

    def remember_value(self, key: tuple[str, str], right: Node, scope: str) -> None:
        if right.type == "await":
            right = right.named_children[0]
        if right.type == "call":
            call = self.read_call(right, scope)
            if call:
                self.facts.inits[key] = call
                last = call.name
                if last[:1].isupper() and key not in self.facts.types:
                    self.facts.types[key] = call.text
        elif right.type == "identifier" and (scope, text(right)) in self.facts.types:
            self.facts.types.setdefault(key, self.facts.types[(scope, text(right))])
        else:
            parts = self.read_string(right)
            if parts is not None:
                self.facts.strings[key] = parts

    def visit_for_statement(self, node: Node, scope: str) -> None:
        self.bind_targets(node.child_by_field_name("left"), scope)
        for child in node.children:
            self.visit(child, scope)

    def visit_as_pattern(self, node: Node, scope: str) -> None:
        value, target = node.named_children[0], node.child_by_field_name("alias")
        self.bind_targets(target, scope)
        if value.type == "call" and target is not None:
            self.remember_value((scope, text(target)), value, scope)
        for child in node.children:
            self.visit(child, scope)

    def bind_targets(self, node: Node | None, scope: str) -> None:
        if node is None:
            return
        if node.type == "identifier":
            self.facts.locals.add((scope, text(node)))
        for child in node.named_children:
            if child.type in ("identifier", "tuple_pattern", "pattern_list"):
                self.bind_targets(child, scope)

    # --- expressions ----------------------------------------------------

    def visit_call(self, node: Node, scope: str) -> None:
        call = self.read_call(node, scope)
        if call:
            if call.name in INJECTORS:
                for argument in call.args[:1]:
                    if argument.name:
                        *receiver, name = argument.name.split(".")
                        self.add_call(Call(scope, tuple(receiver), name, call.line, "depends"))
            else:
                self.add_call(call)
        for child in node.children:
            self.visit(child, scope)

    def read_call(self, node: Node, scope: str) -> Call | None:
        call = self.reference(node.child_by_field_name("function"), scope)
        if call is None:
            return None
        arguments = node.child_by_field_name("arguments")
        for child in arguments.named_children if arguments else []:
            if child.type == "keyword_argument":
                call.kwargs[text(child.child_by_field_name("name"))] = self.read_argument(
                    child.child_by_field_name("value"), scope
                )
            elif child.type != "comment":
                call.args.append(self.read_argument(child, scope))
        return call

    def reference(self, node: Node, scope: str) -> Call | None:
        chain = self.read_chain(node)
        name = node.child_by_field_name("attribute") or node  # in a chain over several lines, the name proves the call
        return Call(scope, chain[:-1], chain[-1], line(name), start=line(node)) if chain else None

    def read_chain(self, node: Node) -> tuple[str, ...] | None:
        if node.type == "identifier":
            return (text(node),)
        if node.type == "attribute":
            head = self.read_chain(node.child_by_field_name("object"))
            return (*(head or ("?",)), text(node.child_by_field_name("attribute")))
        if node.type == "call":
            head = self.read_chain(node.child_by_field_name("function"))
            return (*head[:-1], head[-1] + "()") if head else None
        return None

    def read_argument(self, node: Node, scope: str) -> Arg:
        if node.type in ("identifier", "attribute"):
            return Arg(name=text(node))
        if node.type == "call":
            return Arg(call=self.read_call(node, scope))
        if node.type in ("list", "tuple", "set"):
            return Arg(items=[self.read_argument(c, scope) for c in node.named_children])
        if node.type == "lambda":
            return Arg(is_function=True)
        return Arg(parts=self.read_string(node))

    def read_string(self, node: Node) -> Parts | None:
        if node.type == "concatenated_string":
            joined = [self.read_string(c) for c in node.named_children]
            return [p for parts in joined for p in (parts or [])]
        if node.type == "binary_operator" and text(node.child_by_field_name("operator")) == "+":
            left = self.read_string(node.child_by_field_name("left"))
            right = self.read_string(node.child_by_field_name("right"))
            if left is None and right is None:
                return None
            return (left or [("v", text(node.child_by_field_name("left")))]) + (
                right or [("v", text(node.child_by_field_name("right")))]
            )
        if node.type != "string":
            return None
        parts: Parts = []
        for child in node.children:
            if child.type == "string_content":
                parts.append(("s", text(child)))
            elif child.type == "interpolation":
                parts.append(("v", text(child.child_by_field_name("expression"))))
        return parts or [("s", "")]
