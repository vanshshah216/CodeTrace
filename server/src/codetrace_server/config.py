"""Settings come from the environment. A secret can also be a file: `NAME_FILE` holds its path."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import cache
from pathlib import Path


def read(name: str, default: str = "") -> str:
    file = os.environ.get(f"{name}_FILE")
    return Path(file).read_text("utf-8").strip() if file else os.environ.get(name, default).strip()


@dataclass(frozen=True)
class Settings:
    database: str  # postgresql+psycopg://user:password@host/name
    origin: str  # the public address, such as https://codetrace.example
    seal_public: str  # hex. Anyone with it can seal an AI key
    seal_private: str  # hex. Only the online worker has it
    proxies: int  # how many proxies stand in front of the API and add the caller's address
    signup: bool  # new accounts are possible
    ollama: str  # address of a local AI, if the operator offers one
    included_a_day: int  # requests to the AI that the operator offers to everybody, all together

    @property
    def included_each(self) -> int:
        """One person can't use up everything."""
        return max(1, self.included_a_day // 3)

    @property
    def secure(self) -> bool:
        return self.origin.startswith("https://")


@cache
def settings() -> Settings:
    return Settings(
        database=read("DATABASE_URL"),
        origin=read("ORIGIN", "http://localhost:3000").rstrip("/"),
        seal_public=read("SEAL_PUBLIC_KEY"),
        seal_private=read("SEAL_PRIVATE_KEY"),
        proxies=int(read("PROXIES", "0")),
        signup=read("SIGNUP", "on") == "on",
        ollama=read("OLLAMA_URL").rstrip("/"),
        included_a_day=int(read("INCLUDED_A_DAY") or 90),  # Groq's free plan allows 100. Some are needed when it is busy
    )


@dataclass(frozen=True)
class Limits:
    """What one user, or everybody together, can use."""

    upload_bytes: int = 50_000_000
    json_bytes: int = 64_000
    projects: int = 20
    imports_a_day: int = 20
    waiting_jobs: int = 200  # of all users
    waiting_each: int = 20
    ai_a_day: int = 200
    practices_a_day: int = 100


LIMITS = Limits()
