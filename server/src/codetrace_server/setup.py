"""Create or update the tables, and give each part of the server only the rights that it needs."""

from __future__ import annotations

import secrets
from pathlib import Path

from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy import create_engine

from .config import read, settings
from .security import new_seal

ROLES = ("api", "online", "offline")
# Deleting a project removes its rows in all tables. PostgreSQL does that as the owner, so no role needs these rights.
RIGHTS = """
    grant select, insert, update, delete on users, logins, projects, practices, answers, disputes, decisions, plans, rates, marks to codetrace_api;
    grant select, insert, delete on talks to codetrace_api;
    grant select, update on questions to codetrace_api;
    grant select on files to codetrace_api;
    grant insert on uploads to codetrace_api;
    grant select (user_id, service, created), insert, delete on ai_keys to codetrace_api;
    grant select, insert on jobs to codetrace_api;

    grant select, insert, update on jobs to codetrace_online;
    grant select, update on answers, questions to codetrace_online;
    grant select (id, user_id, url, ai_allowed), update (state, error) on projects to codetrace_online;
    grant select on talks to codetrace_online;
    grant update (state, material, reply, served_by, error) on talks to codetrace_online;
    grant select on ai_keys to codetrace_online;
    grant insert on uploads to codetrace_online;
    grant select, delete on rates to codetrace_online;

    grant select, update on jobs to codetrace_offline;
    grant select, delete on uploads to codetrace_offline;
    grant insert on files, questions to codetrace_offline;
    grant select (id), update (state, error, overview) on projects to codetrace_offline;

    grant usage on all sequences in schema public to codetrace_api, codetrace_online;
"""
# The offline worker opens projects of strangers. It sees no other jobs, and it can change only projects that wait for it.
POLICIES = """
    alter table jobs enable row level security;
    drop policy if exists others on jobs;
    create policy others on jobs to codetrace_api, codetrace_online using (true) with check (true);
    drop policy if exists analyzing on jobs;
    create policy analyzing on jobs to codetrace_offline using (queue = 'offline') with check (queue = 'offline');
    alter table projects enable row level security;
    drop policy if exists others on projects;
    create policy others on projects to codetrace_api, codetrace_online using (true) with check (true);
    drop policy if exists analyzing on projects;
    create policy analyzing on projects for update to codetrace_offline using (state in ('waiting', 'analyzing')) with check (true);
    drop policy if exists finding on projects;
    create policy finding on projects for select to codetrace_offline using (true);
"""


def make_secrets(place: Path, host: str = "db", name: str = "codetrace") -> None:
    """A folder of passwords and keys for each container of compose.yaml. It mounts only its own, so a container that is taken over
    knows nothing about the others. What exists stays: with another seal key, no saved AI key could be opened any more."""
    if (place / "done").exists():
        return
    owner, *passwords = (secrets.token_hex(24) for _ in range(4))
    own = dict(zip(ROLES, passwords, strict=True))
    private, public = new_seal()
    urls = {role: f"postgresql+psycopg://codetrace_{role}:{password}@{host}/{name}" for role, password in own.items()}
    files = {
        "db/password": owner,
        "migrate/database_url": f"postgresql+psycopg://postgres:{owner}@{host}/{name}",
        **{f"migrate/{role}": password for role, password in own.items()},
        **{f"{role}/database_url": url for role, url in urls.items()},
        "api/seal_public": public, "online/seal_public": public, "online/seal_private": private,
        "done": "",
    }
    for file, text in files.items():
        (place / file).parent.mkdir(exist_ok=True)
        (place / file).write_text(text, "utf-8")


def migrate() -> None:
    upgrade()
    set_rights({role: read(f"{role.upper()}_DB_PASSWORD") for role in ROLES})


def upgrade() -> None:
    config = Config()
    config.set_main_option("script_location", str(folder()))
    command.upgrade(config, "head")


def folder() -> Path:
    here = Path(__file__).parent
    return next(p for p in (here / "migrations", here.parent.parent / "migrations") if p.is_dir())


def set_rights(passwords: dict[str, str]) -> None:
    engine = create_engine(settings().database, hide_parameters=True)
    with engine.begin() as connection, connection.connection.cursor() as cursor:
        cursor.execute("revoke all on schema public from public")
        for role, password in passwords.items():
            if not password:
                raise SystemExit(f"{role.upper()}_DB_PASSWORD is missing.")
            name = sql.Identifier(f"codetrace_{role}")
            cursor.execute("select 1 from pg_roles where rolname = %s", [f"codetrace_{role}"])
            if not cursor.fetchone():
                cursor.execute(sql.SQL("create role {}").format(name))
            cursor.execute(sql.SQL("alter role {} login password {}").format(name, sql.Literal(password)))
            cursor.execute(sql.SQL("grant usage on schema public to {}").format(name))
            cursor.execute(sql.SQL("revoke all on all tables in schema public from {}").format(name))
        cursor.execute(RIGHTS)
        cursor.execute(POLICIES)
    engine.dispose()
