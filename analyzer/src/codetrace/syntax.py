"""Look at the shape of a piece of source code: its statements and its operators."""

from __future__ import annotations

from collections.abc import Iterator

from tree_sitter import Node, Parser

from .languages import java, javascript, python

BLOCKS = {"program", "module", "block", "statement_block", "class_body", "constructor_body"}


def parse(path: str, source: str) -> Node:
    if path.endswith(".py"):
        grammar = python.GRAMMAR
    elif path.endswith(".java"):
        grammar = java.GRAMMAR
    else:
        grammar = javascript.grammar_for(path)
    return Parser(grammar).parse(source.encode()).root_node


def statement_at(root: Node, line: int) -> Node | None:
    """The innermost whole statement that covers a line (counted from 1)."""
    found, node = None, root
    while node is not None:
        inner = next((c for c in node.named_children if c.start_point[0] < line <= c.end_point[0] + 1), None)
        if inner is not None and node.type in BLOCKS and inner.type != "comment":
            found = inner
        node = inner
    return found


def is_conditional(root: Node, line: int) -> bool:
    """Whether a line sits inside an `if`, so it may never run."""
    node: Node | None = root
    while node is not None:
        if node.type in ("if_statement", "elif_clause", "else_clause", "switch_statement", "conditional_expression"):
            return True
        node = next((c for c in node.named_children if c.start_point[0] < line <= c.end_point[0] + 1), None)
    return False


def inside(node: Node) -> Iterator[Node]:
    """A node and everything in it, in the order it is written."""
    waiting = [node]
    while waiting:
        node = waiting.pop()
        yield node
        waiting += reversed(node.named_children)


def leaves(node: Node) -> Iterator[Node]:
    waiting = [node]  # a list and not recursion, which would fail on code that is nested very deeply
    while waiting:
        node = waiting.pop()
        if not node.children:
            yield node
        waiting += reversed(node.children)


def value_at(text: str, start: int) -> str:
    """The value given to a property. In JSX the next attribute follows without a comma."""
    value = balanced(text, start)
    if value[:1] in "\"'`" and value:
        end = value.find(value[0], 1)
        return value[: end + 1] if end > 0 else value
    if value[:1] == "{":
        inner = balanced(value, 1)
        return value[: len(inner) + 2] if value[len(inner) + 1 : len(inner) + 2] == "}" else value
    return value


def balanced(text: str, start: int) -> str:
    """The expression that begins at `start`: up to the `,`, `;` or line end that closes it."""
    depth, quote = 0, ""
    for i in range(start, len(text)):
        c = text[i]
        if quote:
            if c == quote and text[i - 1] != "\\":
                quote = ""
        elif c in "\"'`":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if depth < 0:
                return text[start:i]
        elif depth == 0 and (c in ",;" or (c == "\n" and text[start:i].strip() and not text[start:i].rstrip().endswith(("=>", "=", "(", "&&", "||", "?", ":"))
                                          and not text[i:].lstrip().startswith((".", "?", ":", "&&", "||")))):
            return text[start:i]
    return text[start:]
