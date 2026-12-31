"""One AI key of the person who runs this server, for everybody who has no key of their own.

Two files in the volume `secrets`: the API only learns the name of the service, and only the online worker can read the key.
They are read again each time, so a new key counts at once.
"""

from __future__ import annotations

import dataclasses
import getpass
import os
import sys
from pathlib import Path

from codetrace.ai import EXAMPLE, EXAMPLE_FORM, EXAMPLE_TASK
from codetrace.gateway import SERVICES, Gateway, GatewayError, Service

from .config import settings

LONGEST = 150  # characters. The keys of all three services are shorter, and two of them pasted together are mostly longer
NAME, KEY = "api/included_service", "online/included_key"  # the key file holds the name in the first line, and the key in the second


def offered() -> str | None:
    """The name of the service, for the API."""
    name = (_read("INCLUDED_SERVICE") or [""])[0]
    return name if name in SERVICES and (not SERVICES[name].local or settings().ollama) else None


def service() -> Service | None:
    """With its key, for the online worker."""
    name, key = (*_read("INCLUDED_KEY"), "", "")[:2]
    found = SERVICES.get(name)
    if found and found.local:
        return local(found)
    return dataclasses.replace(found, own_key=key, shared=True) if found and key else None


def local(found: Service) -> Service | None:
    address = settings().ollama
    return dataclasses.replace(found, url=f"{address}/v1/chat/completions") if address else None


def _read(name: str) -> list[str]:
    try:
        return Path(os.environ[f"{name}_FILE"]).read_text("utf-8").split("\n")
    except (KeyError, OSError):
        return os.environ.get(name, "").split("\n")


# --- for the person who runs the server ---------------------------------


def save(place: Path, name: str, key: str) -> None:
    for file, text in ((KEY, f"{name}\n{key}"), (NAME, name)):
        new = place / f"{file}.new"
        new.touch(mode=0o600)
        new.write_text(text, "utf-8")
        new.replace(place / file)  # nobody can read half a file


def remove(place: Path) -> None:
    for file in (NAME, KEY):
        (place / file).unlink(missing_ok=True)


def ask(place: Path, name: str) -> str:
    """Asks for the key without showing it. It goes from the terminal into the volume, and nowhere else."""
    if name == "off":
        remove(place)
        return "The AI for everybody is off, and the key is deleted here. Delete it at the service too if you don't need it any more."
    if name not in SERVICES or SERVICES[name].local:
        raise SystemExit(f"Choose one of these: {', '.join(n for n, s in SERVICES.items() if not s.local)}, off")
    print(f"Paste the key for {name} ONCE and press Enter. You see a star for each character.")
    for _ in range(5):  # after a mistake, it asks again. Otherwise the next try would end up in the command line, where everybody can read it
        key = typed("Key: ").strip()
        problem = wrong(key)
        if not problem:
            save(place, name, key)
            return f"Saved ({len(key)} characters). Everybody on this server can now use {name}."
        print(f"{problem} Nothing was changed. Please try again, or press Ctrl+C to stop.")
    raise SystemExit("Nothing was changed.")


def wrong(key: str) -> str:
    if len(key) < 20:
        return "That is too short for a key."
    if len(key) > LONGEST or key.find(key[:8], 1) > 0:
        return f"That were {len(key)} characters, so the key was probably pasted more than once."
    if not key.isascii() or not key.isprintable() or " " in key:
        return "There is something in it that doesn't belong to a key."
    return ""


def typed(prompt: str) -> str:
    """Like `getpass`, but with a star for each character. If nothing is shown at all, people paste a second time."""
    if not sys.stdin.isatty() or sys.platform == "win32":
        return getpass.getpass(prompt)
    import termios
    import tty

    print(prompt, end="", flush=True)
    before = termios.tcgetattr(sys.stdin)
    text = ""
    try:
        tty.setcbreak(sys.stdin)
        while (one := sys.stdin.read(1)) not in ("", "\r", "\n"):
            if one in "\x7f\b":
                text = text[:-1]
                print("\b \b", end="", flush=True)
            else:
                text += one
                print("*", end="", flush=True)
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSAFLUSH, before)  # also throws away what was typed after it
        print()
    return text


def test() -> int:
    """One small built-in example, to see whether the key and the service work."""
    found = service()
    if not found:
        print("There is no AI for everybody. Save a key first.")
        return 1
    try:
        reply = Gateway(lambda *_: True, [found], None, tell=lambda _: None).ask(EXAMPLE_TASK, EXAMPLE, EXAMPLE_FORM)
    except GatewayError as error:
        print(error)
        return 1
    right = reply.data["verdict"] == "stated"
    print(f"{found.name} works with {found.model}, and got the example {'right' if right else 'WRONG. Do not let it judge answers'}.")
    return 0 if right else 1
