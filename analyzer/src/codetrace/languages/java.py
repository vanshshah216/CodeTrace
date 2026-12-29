from __future__ import annotations

import tree_sitter_java
from tree_sitter import Language, Node

from ..facts import Arg, Call, Decorator, FileFacts, Import, Parts
from .base import Extractor, line, text

GRAMMAR = Language(tree_sitter_java.language())
TYPES = {
    "class_declaration": "class",
    "record_declaration": "class",
    "enum_declaration": "class",
    "interface_declaration": "interface",
}


LITERALS = {
    "string_literal": "String", "decimal_integer_literal": "int", "true": "boolean", "false": "boolean",
    "character_literal": "char", "decimal_floating_point_literal": "double",
}


def extract(path: str, source: bytes, language: str) -> FileFacts:
    return _Java(path, source, language, GRAMMAR).run()


class _Java(Extractor):
    def run(self) -> FileFacts:
        for child in self.root.children:
            self.visit(child, self.module)
        return self.facts

    def visit(self, node: Node, scope: str) -> None:
        if node.type in TYPES:
            self.visit_type(node, scope, TYPES[node.type])
            return
        handler = getattr(self, f"visit_{node.type}", None)
        if handler:
            handler(node, scope)
        else:
            for child in node.children:
                self.visit(child, scope)

    def visit_package_declaration(self, node: Node, scope: str) -> None:
        self.facts.package = text(node.named_children[-1])

    def visit_import_declaration(self, node: Node, scope: str) -> None:
        full = text(next(c for c in node.named_children if "identifier" in c.type))
        static = any(c.type == "static" for c in node.children)
        if any(c.type == "asterisk" for c in node.children):
            (self.facts.static_imports if static else self.facts.star_imports).append(full)
        else:
            module, _, name = full.rpartition(".")
            self.facts.imports[name] = Import(module, name, line(node))

    def visit_type(self, node: Node, scope: str, kind: str) -> None:
        class_id = self.add_symbol(node, text(node.child_by_field_name("name")), kind, scope)
        bases: list[str] = []
        for child in node.children:
            if child.type == "superclass":
                bases += [text(c) for c in child.named_children]
            elif child.type in ("super_interfaces", "extends_interfaces"):
                bases += [text(c) for lst in child.named_children for c in lst.named_children]
        self.facts.bases[class_id] = bases
        self.read_annotations(node, class_id)
        if node.type == "record_declaration":
            for param in node.child_by_field_name("parameters").named_children:
                self.declare(class_id, param.child_by_field_name("name"), param.child_by_field_name("type"))
        for child in node.child_by_field_name("body").children:
            self.visit(child, class_id)

    def visit_field_declaration(self, node: Node, scope: str) -> None:
        for declarator in node.children_by_field_name("declarator"):
            name = declarator.child_by_field_name("name")
            self.declare(scope, name, node.child_by_field_name("type"))
            value = declarator.child_by_field_name("value")
            if value is not None:
                parts = self.read_string(value)
                if parts is not None:
                    self.facts.strings[(scope, text(name))] = parts
                self.visit(value, scope)

    def visit_method_declaration(self, node: Node, scope: str) -> None:
        mid = self.add_symbol(node, text(node.child_by_field_name("name")), "method", scope)
        names = []
        for param in node.child_by_field_name("parameters").named_children:
            name = param.child_by_field_name("name")
            if name is not None:
                names.append(text(name))
                self.facts.locals.add((mid, text(name)))
                self.declare(mid, name, param.child_by_field_name("type"))
        self.facts.params[mid] = names
        self.facts.signatures[mid] = [
            text(p.child_by_field_name("type")).split("<")[0] for p in node.child_by_field_name("parameters").named_children
        ]
        returns = node.child_by_field_name("type")
        if returns is not None and returns.type != "void_type":
            self.facts.returns[mid] = text(returns).split("<")[0]
        self.read_annotations(node, mid)
        body = node.child_by_field_name("body")
        for child in body.children if body else []:
            self.visit(child, mid)

    visit_constructor_declaration = visit_method_declaration

    def visit_local_variable_declaration(self, node: Node, scope: str) -> None:
        for declarator in node.children_by_field_name("declarator"):
            name, value = declarator.child_by_field_name("name"), declarator.child_by_field_name("value")
            self.facts.locals.add((scope, text(name)))
            declared = node.child_by_field_name("type")
            if text(declared) == "var" and value is not None:
                declared = None
                if value.type == "object_creation_expression":
                    declared = value.child_by_field_name("type")
                elif value.type == "method_invocation":
                    self.facts.inits[(scope, text(name))] = self.read_invocation(value, scope)
            self.declare(scope, name, declared)
            if value is not None:
                parts = self.read_string(value)
                if parts is not None:
                    self.facts.strings[(scope, text(name))] = parts
                self.visit(value, scope)

    def visit_enhanced_for_statement(self, node: Node, scope: str) -> None:
        name = node.child_by_field_name("name")
        self.facts.locals.add((scope, text(name)))
        self.declare(scope, name, node.child_by_field_name("type"))
        for child in node.children:
            self.visit(child, scope)

    def declare(self, scope: str, name: Node | None, type_node: Node | None) -> None:
        if name is None or type_node is None:
            return
        base = type_node.named_children[0] if type_node.type == "generic_type" else type_node
        if base.type in ("type_identifier", "scoped_type_identifier"):
            self.facts.types[(scope, text(name))] = text(base)

    def visit_method_invocation(self, node: Node, scope: str) -> None:
        self.add_call(self.read_invocation(node, scope))
        for child in node.children:
            self.visit(child, scope)

    def visit_method_reference(self, node: Node, scope: str) -> None:
        if len(node.named_children) == 2:  # Type::method; Type::new has one named child
            owner, name = node.named_children
            chain = self.read_chain(owner)
            if chain:
                self.add_call(Call(scope, chain, text(name), line(node), "calls"))

    def visit_object_creation_expression(self, node: Node, scope: str) -> None:
        type_node = node.child_by_field_name("type")
        base = type_node.named_children[0] if type_node.type == "generic_type" else type_node
        arguments = [self.read_argument(a, scope) for a in node.child_by_field_name("arguments").named_children]
        self.add_call(Call(scope, (), text(base), line(node), "creates", arguments))
        for child in node.children:
            self.visit(child, scope)

    def read_invocation(self, node: Node, scope: str) -> Call:
        target = node.child_by_field_name("object")
        receiver = () if target is None else (self.read_chain(target) or ("?",))
        name = node.child_by_field_name("name")
        arguments = [self.read_argument(a, scope) for a in node.child_by_field_name("arguments").named_children]
        return Call(scope, receiver, text(name), line(name), "calls", arguments)

    def read_chain(self, node: Node) -> tuple[str, ...] | None:
        if node.type in ("identifier", "this", "super", "type_identifier"):
            return (text(node),)
        if node.type == "field_access":
            head = self.read_chain(node.child_by_field_name("object"))
            return (*(head or ("?",)), text(node.child_by_field_name("field")))
        if node.type == "method_invocation":
            target = node.child_by_field_name("object")
            head = () if target is None else (self.read_chain(target) or ("?",))
            return (*head, text(node.child_by_field_name("name")) + "()")
        return None

    def read_annotations(self, node: Node, target: str) -> None:
        modifiers = next((c for c in node.children if c.type == "modifiers"), None)
        for annotation in modifiers.children if modifiers else []:
            if annotation.type not in ("annotation", "marker_annotation"):
                continue
            call = Call(target, (), text(annotation.child_by_field_name("name")), line(annotation))
            arguments = annotation.child_by_field_name("arguments")
            for child in arguments.named_children if arguments else []:
                if child.type == "element_value_pair":
                    call.kwargs[text(child.child_by_field_name("key"))] = self.read_argument(
                        child.child_by_field_name("value"), target
                    )
                else:
                    call.args.append(self.read_argument(child, target))
            self.facts.decorators.append(Decorator(target, call))

    def read_argument(self, node: Node, scope: str) -> Arg:
        if node.type in ("identifier", "field_access"):
            return Arg(name=text(node))
        if node.type == "class_literal":
            return Arg(name=text(node.named_children[0]))
        if node.type == "element_value_array_initializer":
            return Arg(items=[self.read_argument(c, scope) for c in node.named_children])
        if node.type == "method_invocation":
            return Arg(call=self.read_invocation(node, scope))
        return Arg(parts=self.read_string(node), type=LITERALS.get(node.type))

    def read_string(self, node: Node) -> Parts | None:
        if node.type == "string_literal":
            raw = text(node)
            return [("s", raw.strip('"').strip() if raw.startswith('"""') else raw[1:-1])]
        if node.type == "binary_expression" and text(node.child_by_field_name("operator")) == "+":
            left = self.read_string(node.child_by_field_name("left"))
            right = self.read_string(node.child_by_field_name("right"))
            if left is None and right is None:
                return None
            return (left or [("v", text(node.child_by_field_name("left")))]) + (
                right or [("v", text(node.child_by_field_name("right")))]
            )
        return None
