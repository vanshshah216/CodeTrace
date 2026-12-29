"""The user's AI keys. They move out of the environment at once, because every program that is started later gets a copy of it."""

from __future__ import annotations

import os

_KEYS = {name: os.environ.pop(name, "").strip() for name in ("GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY")}


def key(name: str) -> str:
    """The key, or "" if there is none. Never print, save or log it."""
    return _KEYS.get(name, "")
