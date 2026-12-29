"""`codetrace ai`: see which AI services are set up, and ask the user before anything is sent to one."""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from . import disputes, gateway
from .gateway import SERVICES, Gateway, GatewayError, Service, forget
from .quiz import plain
from .redact import excerpt

EXAMPLE = """The code:
    1  def add(a, b):
    2      return a + b
The fact: add returns the sum of its two arguments.
The answer: It adds both numbers and gives back the result."""
EXAMPLE_TASK = "Does the answer say the fact? Quote the words of the answer that show it."
EXAMPLE_FORM = {
    "type": "object",
    "properties": {"quote": {"type": "string"}, "verdict": {"type": "string", "enum": ["stated", "missing"]}},
    "required": ["quote", "verdict"],
    "additionalProperties": False,
}


def ai(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="codetrace ai", description=__doc__)
    actions = parser.add_subparsers(dest="action")
    actions.add_parser("services", help="list the AI services and what they do with your text (default)")
    preview = actions.add_parser("preview", help="show a code file the way an AI would get it. Sends nothing")
    preview.add_argument("file", type=Path)
    test = actions.add_parser("test", help="send a small built-in example, to check that a service works")
    test.add_argument("service", choices=SERVICES)
    actions.add_parser("disputes", help="show the verdicts you disagreed with")
    actions.add_parser("forget", help="delete all saved replies and disputes")
    options = parser.parse_args(argv)
    try:
        if options.action == "preview":
            source = options.file.read_text("utf-8", errors="replace")
            print(plain(excerpt(source, 1, source.count("\n") + 1)))
        elif options.action == "test":
            print(_try_out(SERVICES[options.service]))
        elif options.action == "forget":
            print(f"{forget(gateway.FOLDER)} saved replies and {disputes.forget(disputes.FOLDER)} disputes deleted.")
        elif options.action == "disputes":
            cases = disputes.load(disputes.FOLDER)
            print(plain("\n\n".join(map(_case, cases))) or "There are no disputes.")
        else:
            print("\n".join(map(_describe, SERVICES.values())))
    except (GatewayError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    return 0


def permission(service: Service, text: str, removed: int) -> bool:
    """Ask in the terminal. Only a clear yes counts."""
    print(
        f"\nCodeTrace wants to send {len(text):,} characters to {service.name} ({urlsplit(service.url).hostname}).\n"
        f"  There:     {service.data_use}\n"
        f"  Removed:   {removed} passwords, keys or e-mail addresses. One in an unusual form can be missed.\n"
        "  A yes counts for this project until the program ends. Later requests hold your answers, and lines\n"
        "  of its code if you ask for an explanation."
    )
    while True:
        try:
            answer = input("Send it? yes / no / show the text: ").strip().lower()
        except EOFError:
            return False
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        if answer in ("s", "show"):
            print(f"\n{text}\n")


def _describe(service: Service) -> str:
    state = "runs on this computer" if service.local else "ready" if service.ready else f"no key in {service.key_name}"
    return f"{service.name:<11} {service.model}  ({state})\n{'':<11} {service.data_use}"


def _case(case: dict) -> str:
    return "\n".join(f"{name + ':':<10}{' | '.join(value) if isinstance(value, list) else value}" for name, value in case.items() if value)


def _try_out(service: Service) -> str:
    if not service.ready:
        raise GatewayError(f"There is no key in the environment variable {service.key_name}.")
    with tempfile.TemporaryDirectory() as folder:  # a saved reply would hide that the service no longer works
        reply = Gateway(permission, [service], Path(folder)).ask(EXAMPLE_TASK, EXAMPLE, EXAMPLE_FORM)
    if reply.data["verdict"] != "stated":
        return f"{service.name} replies, but {service.model} got this easy example wrong. Don't let it judge your answers."
    return f'{service.name} works, and got the example right. It quoted: "{reply.data["quote"]}"'
