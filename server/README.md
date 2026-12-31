# CodeTrace server

The API, the job queue and both workers. The design and its reasons are in [docs/07](../docs/07-platform-design.md).

```
src/codetrace_server/
  main.py        entrance: size, origin, headers, log, errors
  api/           accounts, projects, practice, preparation (progress, plan, decisions, resume), ideas (the lessons)
  worker.py      online: GitHub and AI. offline: opens the projects of strangers
  jobs.py        the queue in PostgreSQL
  grading.py     from an answer to marks
  progress.py    coverage and plan, without database or clock
  security.py    passwords, tokens, sealed AI keys
  included.py    one AI key for everybody on this server
  setup.py       tables, passwords, and the rights of each part
  status.py      is everything all right?
migrations/      the tables, step by step
tests/           against a real PostgreSQL, with the real, limited roles
checks/          load.py measures, weaken.py puts 41 weaknesses back and sees whether the tests notice
```

## Start it for development

It needs PostgreSQL 17. Settings come from the environment, see [config.py](src/codetrace_server/config.py).

```powershell
uv run python -m codetrace_server keys             # a new pair of keys for sealing
uv run python -m codetrace_server migrate          # tables and rights, as the owner of the database
uv run python -m codetrace_server api
uv run python -m codetrace_server worker online
uv run python -m codetrace_server worker offline
```

## Test it

```powershell
docker run -d --name codetrace-test-db -p 127.0.0.1:55432:5432 -e POSTGRES_PASSWORD=test --tmpfs /var/lib/postgresql/data postgres:17-alpine
uv run pytest -n 4
uv run python checks/weaken.py
```
