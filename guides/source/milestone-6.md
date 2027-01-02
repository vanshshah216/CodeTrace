# Running it safely

<p class="lead" markdown="1">Milestone 6 of CodeTrace: how all parts start with one command, how they are locked away from each other, how data is backed up and watched, and how the whole platform was attacked before anybody else could do it.</p>

<div class="box" markdown="1">
**In short.** Seven containers run all the time, and two more only once at the start. Each one gets only what it needs: its own secrets, its own networks, no rights in the operating system, and a disk it can't write to. All passwords are made by the program on the first start. Nobody chooses or sees them.

**What is proven.** All containers were built, started and tested together on this computer, also with HTTPS. What is missing is a real server on the internet. Section 10 has the details.
</div>

**How to use this guide.** Read sections 1 to 3 first. `docs/08-operations.md` is the short version with all commands. Section 11 has questions an interviewer may ask you.

Files that start with `root/` are in the main folder of the project. Line numbers are those of the code on 2 January 2027.

CONTENTS

## 1. The key idea: assume that one part falls {: #idea .new }

Every program has mistakes that nobody knows yet. So the question isn't only “how do we keep attackers out?”. It is also “someone controls one of our containers. What can they reach now?”.

::: figure containers.svg

| If this part is taken over | the attacker gets | but not |
|---|---|---|
| `web` | The pages. It could show visitors a changed page | Saved data, login cookies, the API |
| `offline`, the most likely one | The project that is open right now | The internet, accounts, keys, answers, other projects |
| `online` | Saved AI keys, questions and answers, the internet | Passwords, logins, the uploaded files |
| `api` | Accounts, projects and answers | Saved AI keys in readable form, the internet |

The table also shows that this is no magic. The API needs the data, so whoever controls it has the data. That is why the API opens no files from strangers and has no way out.

## 2. Where the files are

| File | Lines | Job |
|---|---|---|
| `root/compose.yaml` | {{lines root/compose.yaml}} | All containers, their networks, secrets and limits |
| `root/compose.public.yaml` | {{lines root/compose.public.yaml}} | The changes for a server on the internet |
| `root/Caddyfile` | {{lines root/Caddyfile}} | The door: HTTPS, sizes, where a request goes |
| `root/server/Dockerfile`, `root/web/Dockerfile` | {{lines root/server/Dockerfile}}, {{lines root/web/Dockerfile}} | How the two images are built |
| `root/.env.example` | {{lines root/.env.example}} | The few settings that somebody may want to change |
| `root/deploy/backup.sh` | {{lines root/deploy/backup.sh}} | Copies of the database |
| `root/deploy/check.sh` | {{lines root/deploy/check.sh}} | Checks the protection from inside the running containers |
| `root/deploy/new-secrets.sh` | {{lines root/deploy/new-secrets.sh}} | New passwords and keys after a theft |
| `root/.github/workflows/checks.yml` | {{lines root/.github/workflows/checks.yml}} | Runs every test after each change |
| `server/setup.py`, `server/status.py` | {{lines server/setup.py}}, {{lines server/status.py}} | Makes the secrets, and says if everything is all right |

## 3. The start, step by step

```powershell
docker compose up -d --build --wait
```

1. **The images are built.** `uv sync --frozen` and `npm ci` install exactly the versions of the lock files and compare their checksums. The finished images hold no package manager, because only an attacker would miss it.
2. **`keys` runs once.** `make_secrets` ([[server/setup.py:make_secrets]]) makes four passwords and one pair of keys, and puts them into a folder for each container. If they exist already, it does nothing.
3. **`db` starts** and gets only its own password.
4. **`migrate` runs once.** It creates or changes the tables, and gives each part its rights (guide of Milestone 4, section 5).
5. **`api`, `online` and `offline` start**, then `web`, and at last `caddy`. Each one waits until the one before says that it is healthy.

This order is written in `compose.yaml` with `depends_on`. No script with waiting times is needed.

This is how the most dangerous container is described:

::: code root/compose.yaml | - | # Opens projects of strangers | 420

`subpath: offline` is the important detail. All secrets are in one volume, but this container sees only its own folder.

## 4. The locks

::: code root/compose.yaml | - | x-locked | max-file

| Lock | Stops |
|---|---|
| `read_only` | Someone who gets in can't change the program or leave something behind. Only `/tmp` can be written, and it is gone after a restart |
| `cap_drop: [ALL]` | Special rights of the operating system, such as changing the network |
| `no-new-privileges` | Becoming root through another program |
| A user without rights in each image | The same, one step earlier |
| `mem_limit`, `pids_limit`, `cpus` | One project that uses up the whole computer |
| `internal: true` for the networks | Every connection to the internet that isn't needed |
| `127.0.0.1` in front of the port | Other computers in your WLAN can't open the page |

## 5. The door: Caddy

**File:** `root/Caddyfile`.

At first there was no door. Next.js can pass requests on to the API itself, so it seemed unnecessary. Then a test showed a hole:

- The API limits how often someone may try a password, for each address.
- The address stands in the header `X-Forwarded-For`, which a proxy in front writes.
- A visitor can send this header too. **Next.js passed it on unchanged.**

So an attacker could invent a new address for each try, and the limit never applied. Caddy replaces the header with the real address. And in the finished website, passing on requests is switched off completely, so nobody can take the old way by accident.

::: code root/Caddyfile | - | handle /api | header -Server

Caddy also removes the login cookie before a request goes to `web`. The pages don't need it, and so nobody who takes over the website can collect logins.

For a real domain, Caddy gets the HTTPS certificate by itself and renews it.

This is a good story for an interview, because each part was correct alone. The mistake was in the assumption between them.

## 6. Backups

**File:** `root/deploy/backup.sh`.

One copy each day, kept for 14 days. The script first writes a file with the ending `.part` and renames it when it is complete, so a half copy never looks like a whole one.

**A backup that was never restored is only a hope.** So this was tried: 503 accounts, a copy, 111 of them deleted, the copy put back. All 503 were there again, and the tables, rights and rows were identical.

The first try had proved nothing. The test accounts had been refused by the database, so there was nothing to lose and nothing to bring back. It only showed because the rows were counted before *and* after.

**A backup that nobody looks at is only a hope as well.** The first version made its copy before the database was ready, on 30 and 31 December 2026. Both files were empty, and nobody noticed for three days. Now each copy is opened again before it counts, a failed one is tried again after five minutes, and without a good copy from the last 26 hours the container is called unhealthy.

The copies are on the same computer. On a real server they must also be somewhere else, and the operations document says how.

## 7. Watching it

**File:** `server/status.py`. **Start reading at:** [[server/status.py:report]].

```powershell
docker compose exec api python -m codetrace_server status
```

It says how many jobs are waiting, how long people waited, how many jobs failed, and how often people disagreed with a fact or a mark. The last number is the most honest one about quality. If something is wrong, it ends with 1, so another program can watch it.

**Logs** are lines of JSON with time, address pattern, status and duration. They never hold names, answers, code or keys. Not even error messages are written, because they often repeat what the user typed. Only their kind and place are:

::: code server/logs.py | place

**Why no Prometheus, Grafana or Sentry?** They need more memory than CodeTrace itself, and someone has to watch them. For one server, `status` and the logs answer the same questions. Many servers would change that.

**Is the protection really there?** `root/deploy/check.sh` asks the running containers themselves: it tries to reach the internet from `offline`, to write to each disk, and to read secrets of others.

Its first version had a mistake that is easy to make. It said “ok” when a connection failed, for whatever reason. So a container that didn't run at all looked perfectly safe. Now only the expected answer counts, and three connections *must* work. They prove that the script would notice an open one.

## 8. The automatic checks

**File:** `root/.github/workflows/checks.yml`.

After each change, five jobs run: the analyzer, the server, the website, a search for known flaws in all libraries, and at last everything together. The last one starts all containers, uses the website with a browser, and runs `check.sh`.

Two details protect the checks themselves. The actions of others are named by their exact commit and not by a version, because a version can be moved to other code later. And the job may only read the project (`contents: read`).

It runs only on GitHub, and nothing was uploaded there. So the file itself was only checked for its form. The same commands were run by hand here.

## 9. How the platform was attacked {: .new }

| Attack | Result |
|---|---|
| Every private address is called without a login, and with the login of another person | Closed |
| 2,971 requests with hostile values, bodies and addresses | One weakness |
| The logins of the three parts are used directly in the database | Each one reaches only its own work |
| Five links that should lead to a foreign page after the login | Nobody leaves the website |
| 57 protections are removed one at a time | The tests notice each one |
| 34 checks from inside the running containers | All as intended |
| Twelve wrong passwords, each with another made-up address | Refused from the eleventh on |
| A worker is killed in the middle of an import | The import is finished by the next one |
| Known flaws in all libraries | None |

The fifth line is the most important one. A test that passes proves little, because it might not look at the right place. So `checks/weaken.py` takes a protection out of a copy, such as “only the owner sees the project”, and runs the tests. If they still pass, the *test* has a gap. This idea is called *mutation testing*.

**What was found and fixed:**

| # | Weakness | What could happen |
|---|---|---|
| 1 | Next.js believed an address that the visitor made up | Guessing passwords without a limit |
| 2 | An error message repeated the user's text | It could end up in the logs |
| 3 | A failed logout looked like a real one | The next person at a shared computer is still logged in |
| 4 | The website could reach the API directly | One more way for someone who controls the website |
| 5 | A null character in a name or path gave “error 500” | Nothing leaked, but the log could be filled |
| 6 | The website got the login cookie with every page, although it never needs it | Whoever takes over the website could collect logins |
| 7 | On a public server, all visitors with IPv6 would seem to have one address | One of them could block the login for all |
| 8 | `check.sh` said “ok” when a check couldn't run | A gap would stay hidden |

Number 6 was found while writing this guide: the sentence “the website never sees a login” had to be checked, and it was wrong.

## 10. What is proven, and what is not {: .new }

| Part | State |
|---|---|
| All containers together, first start in 29 seconds | Tested |
| The steps in the browser: small example, real shop project, and with HTTPS | All pass |
| A project of 45 MB through the door | Ready after 7 seconds |
| Backup, restore, complete stop and start | Everything is still there |
| New secrets after a theft | 42 seconds, no project lost |
| HTTPS with a real domain, and visitors with IPv6 | **Not tried.** It needs a server on the internet |
| The checks on GitHub | **Not run yet.** It needs your own account |
| A download from the real GitHub | Worked with one real project, on 30 December 2026 |

And one thing no program can change: Claude wrote the code and also attacked it. Before strangers use the platform, a person who does security work should look at it.

## 11. Questions you may be asked

### Isn't a container already safe?

It separates programs, but by default it has a network, a disk it can write to and some special rights. If the program in it is taken over, all of that is useful to the attacker. So each of them is taken away unless it is needed.

### Where are the passwords?

In a Docker volume that is filled on the first start. They are in no file of the project, no image and no environment variable. The settings hold only the path of a file (`DATABASE_URL_FILE`), and each container sees only its own folder.

### What do you do if the database is stolen?

Passwords, logins and recovery codes in it are only hashes, and AI keys are sealed. Names, answers and source code without its secrets could be read. All logins are ended with one command, and the people have to be told. The steps are in `docs/05-security.md`.

### Why Docker Compose and not Kubernetes?

Kubernetes spreads containers over many computers. This platform fits on one, and it would add more parts to learn, secure and repair than it solves. If one server isn't enough any more, the containers stay the same and only the description changes.

### How do you update without an interruption?

Honestly: there is a short one, of some seconds, while the containers restart. Jobs in progress start again by themselves. For no interruption at all, a second copy of the API would have to run while the first one is replaced, and each change of the tables would have to fit both versions.

### What would you do next?

Put it on a real server, keep the backups on a second computer, and have a person test the security.

## 12. The remaining code {: #reference }

The backup, the check and the new secrets, complete:

::: code root/deploy/backup.sh | -

::: code root/deploy/check.sh | -

::: code root/deploy/new-secrets.sh | -
