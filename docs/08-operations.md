# Operations: start, publish, watch, repair

All commands are run in the project folder.

## Start on your own computer

You need Docker Desktop.

```powershell
docker compose up -d --build --wait
```

Open http://localhost:4180. The first start takes some minutes, because the images are built. It also creates all passwords and keys, and nobody has to choose or see them. Only your own computer can open the page.

| Task | Command |
|---|---|
| Stop | `docker compose stop` |
| Start again | `docker compose start` |
| Is everything all right? | `docker compose exec api python -m codetrace_server status` |
| Read the logs | `docker compose logs --tail 100 api online offline` |
| Check the protection between the containers | `sh deploy/check.sh` (on Windows in Git Bash) |

`docker compose down` removes the containers and keeps the data. **With `-v` it also deletes the accounts, the projects, the keys and the backups.**

## Where everything is saved

| What | Where |
|---|---|
| Accounts, projects, questions, answers, marks, decisions | In PostgreSQL, in the Docker volume `codetrace_database` on this computer |
| A copy of it for each of the last 14 days | In the Docker volume `codetrace_backups`, also on this computer |
| The uploaded ZIP file | Nowhere. It is deleted after the import |
| In the browser | Only the login cookie. No answers |

If an AI is allowed for a project, the question, its facts and the answer go to the chosen service. Without that, nothing leaves the computer.

**Docker Desktop's "Reset to factory defaults" and "Clean / Purge data" delete all of this.** Copy the backups to another place first, see [Backups](#backups).

## Let everybody use an AI

Without an AI, everything works except the automatic comparison of written answers. People can then compare them themselves. There are three ways to have an AI:

**One key for everybody.** Good for a few testers, because they don't have to set up anything. Run this and paste a key from https://console.groq.com/keys. You see a star for each character, and it isn't written into any file of the project:

```powershell
docker compose run --rm keys ai-key /secrets
```

Then see whether it works:

```powershell
docker compose exec online python -m codetrace_server ai-test
```

| What you want | What to do |
|---|---|
| Another service | Add `gemini` or `openrouter` at the end of the first command |
| Another key | Run the first command again. The new key counts at once |
| Turn it off | Add `off` at the end of the first command. It also deletes the key here |
| Allow more requests | Set `INCLUDED_A_DAY` in `.env` and start again. All together get 90 a day, and one person gets a third of it |

Groq's free plan allows 100 requests a day and 10 a minute for the whole account (31 December 2026). An answer needs one, and each follow-up question one more. So it is enough for about four testers a day.

Each person still has to allow the AI for each project, because parts of their code and their answers go to the service. You are responsible for what is sent with your key, so tell the testers which service it is.

**An own key for each person.** They enter it in the settings. It comes before the key for everybody and has its own limit.

**An AI on your own computer.** It sends nothing outside, but a small one marks badly (see the [measurements](06-milestone-3-design.md)). To offer Ollama to everyone on this server, set this in `.env` and start again:

```
OLLAMA_URL=http://host.docker.internal:11434
```

## What runs

| Container | Its job | Can reach |
|---|---|---|
| `caddy` | The only door: HTTPS, size limits, the real address of the caller | `web`, `api` |
| `web` | Delivers the pages | Nothing |
| `api` | Accounts, questions, progress | The database |
| `online` | Loads from GitHub, talks to the AI | The internet, the database |
| `offline` | Opens and analyses projects of strangers | Only the database |
| `db` | PostgreSQL. It also holds the waiting jobs | Nothing |
| `backup` | A copy each day | The database |
| `keys`, `migrate` | Run once at the start and end | |

No container can write to its own disk. All rights of the operating system are taken away, except that `caddy` may use the ports 80 and 443. Each part has its own login to the database with its own limited rights, and sees no secret of another part.

## Publish it on the internet

You need a server with Docker (2 processors and 8 GB of memory are enough to begin with, because the limits of all containers add up to about 7 GB) and a domain that points to it. Only the ports 80, 443 and the one for SSH should be open.

1. Copy the project to the server.
2. Copy `.env.example` to `.env`. Set `COMPOSE_FILE` and `DOMAIN`.
3. Run `docker compose up -d --build --wait`.
4. Open the domain and create your account. Caddy gets the HTTPS certificate itself.
5. Run `sh deploy/check.sh`.
6. Try to log in with a wrong password 11 times from your phone, without WLAN. The last try has to say that it was too often. On your computer, the login must still work. If it doesn't, the server doesn't see the real addresses of the visitors.

Before strangers use it, there are three things that no code can do for you:

- **Say who you are and what you store.** Most countries require a contact and a privacy statement. The facts for it are in [05-security.md](05-security.md).
- **Keep a backup somewhere else.** The daily copies are on the same server. See below.
- **Decide about new accounts.** `SIGNUP=off` closes the registration. There is no e-mail in CodeTrace, so nobody can prove who they are. The limits for each account and address keep one person from using everything up.

## Backups

One copy each day, kept for 14 days. Each one is opened again before it counts, and old ones are only deleted after a good new one. Uploaded ZIP files are not in it, because they are deleted after the analysis anyway.

| Task | Command |
|---|---|
| Make one now | `docker compose exec backup sh /backup.sh now` |
| List them | `docker compose exec backup sh /backup.sh list` |
| Copy them out | `docker compose cp backup:/var/lib/postgresql/data ./backups` |

A copy contains accounts and answers, so keep it as safe as the server. The saved AI keys in it can only be opened with the private key in the volume `secrets`. The key for everybody is only in that volume, so it is in no copy. If you lose that volume, people must enter their AI keys again, but nothing else is lost.

To go back to a copy:

```powershell
docker compose stop api online offline
docker compose exec backup sh /backup.sh restore 2027-01-15-031500.dump
docker compose up -d --wait
```

## Update

```powershell
docker compose exec backup sh /backup.sh now
docker compose build --pull
docker compose up -d --wait
```

`migrate` changes the tables before the new version starts. Dependabot proposes updates of the libraries each week, and the automatic checks run them all.

Some new features need something that is only worked out during the import. Projects from before stay as they are. The website then says so and offers to import them again.

## Watch it

`status` prints the numbers and ends with 1 if something is wrong. A program that watches can call it every five minutes. From the outside, `https://your-domain/api/health` answers `{"ok": true}` as long as the API reaches the database.

It reports:

- a job that waits longer than five minutes: a worker stands still, or there is too much to do
- a kind of job that fails in more than 20 of 100 cases
- how long people waited, from the click to the result
- how often people disagreed with a fact or with a mark. This is the most honest number about quality, so look at it often

Each container is restarted when it crashes, and `docker compose ps` shows which one is not healthy.

## Logs

Each line of the API and the workers is one JSON object with time, level and text. Each reply has a number in its header `X-Request-Id` (the browser shows it in its developer tools), and the same number is in the log. Logs never contain code, answers, passwords or keys. Docker keeps up to 50 MB for each container.

## When something is wrong

| What you see | Why, and what to do |
|---|---|
| The start waits for `db` | Read `docker compose logs db`. Mostly the disk is full |
| `status` says a worker is too slow | `docker compose restart offline` (or `online`). Jobs that were interrupted start again by themselves |
| "Port is already allocated" | Another program uses 4180. Set `PORT` and `ORIGIN` in `.env` |
| The login fails after you changed the address | `ORIGIN` must be exactly what the address line of the browser shows |
| People can't get in from other computers | Correct on your own computer: it only listens to itself. Use the way with a domain |
| A key or a password may have been stolen | See the last part of [05-security.md](05-security.md) |
