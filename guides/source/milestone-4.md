# The server

<p class="lead" markdown="1">Milestone 4 of CodeTrace: how the analyzer becomes a service for many people. How accounts, rights, jobs, practice and progress work, and where each part of the code is.</p>

<div class="box" markdown="1">
**In short.** The analyzer from Milestones 1 to 3 runs on one computer for one person. The server puts accounts, a database and a queue around it. The website asks the *API*. Slow or dangerous work is done by two *workers*, one with internet and one without.

The most important decision: the part that opens files from strangers has no internet and almost no rights in the database. If someone breaks it, there is nothing to steal and nowhere to send it.
</div>

**How to use this guide.** Read sections 1 to 3 first. Then pick one request and follow it through the code, as section 4 does. Section 12 has questions an interviewer may ask you. Section 13 lists every function.

Code places look like this: [[server/jobs.py:borrow]]. Files that start with `server/` are in `server/src/codetrace_server/`. The others are in `analyzer/src/codetrace/`. Line numbers are those of the code on 31 December 2026.

CONTENTS

## 1. The key idea: separate what is dangerous {: #idea .new }

A website that opens ZIP files from strangers has a problem. Reading them needs large, complicated libraries, and such libraries can have holes. So the question is not only “how do we avoid holes?”, but “what can someone do who has found one?”.

::: figure server.svg

| Part | Does | Can't |
|---|---|---|
| API | Accounts, rights, limits, questions, progress | Reach the internet, read an AI key, open a ZIP |
| Online worker | Downloads from GitHub, asks the AI | Read accounts or a project's files, open a ZIP |
| Offline worker | Unpacks and analyses projects | Reach the internet, or read accounts, keys and answers |

These limits aren't promises in the code. PostgreSQL enforces them, because each part logs in with its own name and its own rights (section 5).

## 2. What it can do

Everything the website shows comes from here:

| Area | What |
|---|---|
| Projects | Import a ZIP or a GitHub link, see architecture, code and points to check |
| Practice | Quiz, written answers, mock interview, system design, technologies, introduction |
| After an answer | Proof lines, follow-up questions, a harder question, an explanation, objections |
| Preparation | Coverage, weak areas, a plan until the interview, decision log, resume check |
| Accounts | Sign up, log in, recovery code, change the password, delete everything |

## 3. Where the code is

| File | Lines | Job |
|---|---|---|
| `server/main.py` | {{lines server/main.py}} | The entrance: size, origin, headers, log, errors |
| `server/api/common.py` | {{lines server/api/common.py}} | Who is asking, and what belongs to them |
| `server/api/accounts.py` | {{lines server/api/accounts.py}} | Accounts and the AI key |
| `server/api/projects.py` | {{lines server/api/projects.py}} | Import, read and delete projects |
| `server/api/practice.py` | {{lines server/api/practice.py}} | Quiz and interview |
| `server/api/preparation.py` | {{lines server/api/preparation.py}} | Progress, plan, decision log, resume check |
| `server/api/ideas.py` | {{lines server/api/ideas.py}} | The lessons (Milestone 7) |
| `server/db.py` | {{lines server/db.py}} | The tables |
| `server/jobs.py` | {{lines server/jobs.py}} | The queue |
| `server/worker.py` | {{lines server/worker.py}} | Both workers |
| `server/grading.py` | {{lines server/grading.py}} | From an answer to marks |
| `server/progress.py` | {{lines server/progress.py}} | Coverage and plan |
| `server/security.py` | {{lines server/security.py}} | Passwords, tokens, sealed AI keys |
| `server/included.py` | {{lines server/included.py}} | One AI key for everybody on this server |
| `server/limits.py` | {{lines server/limits.py}} | How often somebody may do something |
| `server/setup.py` | {{lines server/setup.py}} | Tables, secrets, and the rights of each part |
| `server/config.py`, `logs.py`, `status.py`, `errors.py` | | Settings, log lines, “is everything all right?”, errors for users |
| `report.py` | {{lines report.py}} | In the analyzer: everything a website needs about a project |
| `study.py` | {{lines study.py}} | In the analyzer: technologies, system design, points to check |
| `guide.py` | {{lines guide.py}} | In the analyzer: the whole project explained in sentences |

The tools: *FastAPI* for the addresses, *SQLAlchemy* for the database, *Alembic* for changes of the tables, *PostgreSQL 17* for everything that is stored.

## 4. One import, step by step {: .new }

Someone uploads a ZIP. This is the best way to read the code, because it touches almost every part.

**1. The entrance.** Every request goes through `Gate` ([[server/main.py:Gate]]) first. It refuses changes that another website sends, and stops reading when the body is too large. `refuse` ([[server/main.py:refuse]]) holds the rules:

::: code server/main.py | refuse

**2. The upload.** `upload` ([[server/api/projects.py:upload]]) checks the login and the limits *before* it reads the file. Three uploads at once are possible, each has two minutes, and each person has one at a time. Otherwise someone who sends one byte per minute could block everybody. The API only checks that the file begins like a ZIP. It never opens it.

**3. The job.** `_store` ([[server/api/projects.py:_store]]) saves the project, the ZIP and a job in *one* transaction. Either all three exist or none. The reply comes at once, with the status 202: “accepted, not finished”.

**4. The worker.** The offline worker borrows the job (section 6) and runs `analyze` ([[server/worker.py:analyze]]):

::: code server/worker.py | analyze

`run_limited` is the protected process from Milestone 1, with 5 minutes and 1.5 GB. `report_of_zip` ([[report.py:report_of_zip]]) runs in it and returns plain data.

**5. The end.** The function returns `save`. The worker calls it in the same transaction that ends the job. So the result is stored exactly once, even if a second worker has taken over in between. The ZIP is deleted.

**6. The website** has asked every second or two whether the state has changed, and now shows the project.

## 5. Rights: who may see what {: .new }

### Between people

Every address with a project, practice, answer or question gets it through one of the functions in `api/common.py`, such as `my_project`:

::: code server/api/common.py | my_project

The condition `Project.user_id == me.id` is part of the search itself. There is no step “load it, then check”, which someone could forget. A project of another person gives “404 not found” and not “403 forbidden”, because 403 would reveal that it exists.

A test goes through *all* addresses of the app and calls each one without a login and with a second account. It also covers addresses that are added later.

### Between the parts of the server

`setup.py` gives each part only the rights it needs ([[server/setup.py:set_rights]]). This is the whole list:

::: code server/setup.py | RIGHTS

Look at `ai_keys`: the API may store a key and see *which* service it is for, but the column `sealed` is missing from its list. And the offline worker can't read questions or files, not even those it wrote itself.

Rights apply to whole tables. For single rows there is *row level security* (`POLICIES`): the offline worker sees only its own jobs, and can change only projects that are waiting for it.

## 6. The queue: jobs.py

**File:** `server/jobs.py`. **Start reading at:** [[server/jobs.py:borrow]].

An analysis takes seconds, and the AI too. If the API waited for it, a few people could block all others. So the API writes a job into a table, and a worker takes it from there.

::: code server/jobs.py | borrow

`FOR UPDATE SKIP LOCKED` is the important part: two workers ask at the same moment, and the second one skips the row that the first one has locked. So nobody gets the same job, and nobody has to wait.

What if a worker dies in the middle? It has only *borrowed* the job for a minute and extends that every 20 seconds. If it stops, the minute runs out and the job is free again. After three tries the job fails with a message, because a project that kills its worker would otherwise do it forever.

**Why no Redis or Kafka?** They are faster, but this queue is in the same database as the results. So a job and its result are saved together, and there is one service less to run, secure and pay for.

## 7. Passwords, logins and keys: security.py {: .new }

**File:** `server/security.py`.

| What | How it is stored | Why |
|---|---|---|
| Password | *argon2id*, a function that is slow and needs 64 MB on purpose | Someone who steals the database can try only a few guesses per second |
| Login | A random number in a cookie. The database holds only its hash | A stolen database can't be used to log in |
| Recovery code | Only its hash | It replaces “forgot password”, because no e-mail is stored |
| AI key | Sealed with a public key | The API can close the envelope but not open it. Only the online worker has the private key |

::: code server/security.py | check_password

For a name that doesn't exist, it still checks a password (`_nobody`). Without that, an unknown name would be answered faster, and someone could find out who has an account.

**Why no JWT?** A JWT is valid until it expires, and nobody can take it back. Here a login is a row in the database. Logging out, or changing the password, ends it at once.

**One AI key for everybody.** So that testers don't need a key of their own, the person who runs CodeTrace can save one for all ([[server/included.py:ask]]). The key goes from the terminal into the folder of the online worker. The API only gets the *name* of the service, because that is all it needs to know. `ai_of` ([[server/api/practice.py:ai_of]]) decides whose key is used: the own one, the one for everybody, or none if the project isn't allowed.

The limit is checked before the job is saved ([[server/api/practice.py:used_up]]). It was the other way round once, and then the request was sent although the page said “not today”.

The limits against guessing are in `slow_down` ([[server/api/accounts.py:slow_down]]): 50 tries for each address, 10 for each name from one address, and 100 for each name from everywhere, in 15 minutes.

## 8. Practice and marks {: .new }

**Files:** `server/api/practice.py`, `server/grading.py`. **Start reading at:** [[server/api/practice.py:start]].

`start` chooses the questions. Up to half of the places go to weak and due questions, the rest to new ones. Questions that you have never seen come before those that you saw but didn't answer ([[server/api/practice.py:shown]]). A mock interview always begins with “Tell me about this project”, as real ones do.

An answer goes through these states:

| State | Means |
|---|---|
| `asked` | Not answered yet. The solution isn't sent to the browser |
| `grading` | A job is waiting for the AI |
| `follow-up` | A follow-up question is open |
| `self` | No AI, not allowed for this project, or the limit of the day is reached: you see the facts and mark each one yourself |
| `done`, `failed` | Finished, or the AI didn't answer. Then you can go on without it |

`show` ([[server/api/practice.py:show]]) builds what the browser gets, and adds the solution only after the answer. If it were always sent, anybody could read it in the browser's tools.

`with_ai` ([[server/grading.py:with_ai]]) uses exactly the functions of Milestone 3: `grade`, `next_point` and `follow_up`. An answer counts as good if it covers at least 70% of the facts and contradicts none. What you object to counts neither for nor against you.

## 9. Coverage and plan: progress.py

**File:** `server/progress.py`. **Start reading at:** [[server/progress.py:states]].

This file knows no database and no clock. It gets data and returns data, so it can be tested with invented days.

::: code server/progress.py | states

A right answer comes back after 1, 3, 7, 14 and 30 days, a wrong one on the next day. Things that are repeated with pauses stay longer in memory. Answering the same question five times in a row counts as one repetition.

`plan` ([[server/progress.py:plan]]) divides the days:

::: output plan | -

First the main flows, then the weak points, and the last quarter is for complete interviews. It is computed again each time from what you have already answered, so a missed day needs no repair.

## 10. What there is to talk about: study.py {: .new }

**File:** `study.py` in the analyzer. **Start reading at:** [[study.py:Study]].

An interview isn't only about facts in the code. `study.py` adds four things, and none of them comes from an AI:

| What | Where it comes from |
|---|---|
| Technologies | The imports show what you use. The lessons in `lessons.json` were written by hand |
| System design | Hand-written scenarios, filled with a real request of your project ([[study.py:Study.designs]]) |
| Introduction | Six points of a good two-minute introduction |
| Points to check | Rules that look for typical weak points ([[study.py:Study.findings]]) |

::: output findings | -

The text says “no check runs before the handler”, not “this is a security hole”. The handler could check it itself. What the program can't prove, it asks.

## 11. The whole project explained: guide.py {: .new }

**File:** `guide.py` in the analyzer. **Start reading at:** [[guide.py:Guide.build]].

The page “Whole project” explains a project in sentences. No AI writes them. Each sentence is a pattern that is filled with counted facts, and it comes with the lines that prove it:

::: output guide | -

| Part | What it says | Where |
|---|---|---|
| About | The project's own words: its README, or the title of its website | [[guide.py:Guide.about]] |
| How it works | Pages, server, data, protection, and what is outside | [[guide.py:Guide.pages]] and the four functions after it |
| One way through it | One request or page, step by step | [[guide.py:Guide.example]] |
| Every page | What it shows, reads, changes and can send | [[guide.py:Guide.screen]] |
| Every part | What each file is for | [[guide.py:Guide.sentence]] |
| What to read first | The files that explain the most | [[guide.py:Guide.first]] |

**The careful words matter.** “Nothing was found that uses it” is true. “It is unused” could be false, because something outside the code could use it. The sentence “only reading was found” is left out as soon as one unclear call could also write.

**What a README may do.** It is a text by a stranger. It is shown as plain text, without links and without e-mail addresses, at most 600 characters. Instructions and advertisements are skipped. A README with 50,000 open brackets kept the first version busy for ten seconds. Now every pattern has a limit, and a test tries 13 texts like that.

## 12. How it was tested

| Check | Result |
|---|---|
| 172 automatic tests, with a real PostgreSQL and the real, limited logins | All pass |
| 44 protections removed one at a time, to see whether the tests notice (`checks/weaken.py`) | All 44 noticed |
| 1,970 requests with hostile values to all 35 addresses | One weakness found and fixed |
| 20 people at the same time (`checks/load.py`), on one laptop | 139 requests per second, no error, 95 of 100 replies in under 0.36 s |
| 4 imports at the same moment | Finished after 5, 8, 12 and 15 seconds, one after the other |

What isn't known: how it behaves on a rented server with many real people, and whether the AI's marks are good (see the guide of Milestone 3).

## 13. Questions you may be asked {: .new }

### Why is the analysis not done inside the API?

It takes seconds and much memory, and it opens files from strangers. In the API it would block other people, and a hole in it would reach all accounts. In its own process with its own rights, neither happens.

### What happens if a worker crashes in the middle of an import?

The job was only borrowed. After a minute it is free again and another worker takes it. The result is saved in the same transaction that ends the job, and only by the worker that still owns it. So nothing is saved twice or by half.

### Why PostgreSQL and not MongoDB?

The data has many connections: a user has projects, they have questions, those have answers. Deleting a user has to delete everything below, and PostgreSQL does that with one rule. Where the form of the data varies, such as the overview of a project, a JSON column holds it.

### How would you scale it to a million users?

First measure. Logins, limits and jobs are in the database, so more copies of the API can run behind the same address. One thing would have to change: how many uploads run at once is counted in the memory of each copy. More workers can take jobs without a change. The queue in PostgreSQL would be a later limit, and then a separate queue would be worth its cost. Uploads would go to a file storage and not into the database.

### How do you know that no user can see the data of another?

Three ways: ownership is part of each search, one test calls every address with a second account, and another removes this protection on purpose to see that the test notices.

### Why doesn't the API push news to the browser?

Jobs take seconds. Asking every second or two is simple, works through every proxy, and costs little. A permanent connection would be worth it for a live interview with voice.

### What was the hardest mistake?

Limits count by address, and the address comes in a header that a visitor can invent. Next.js passed an invented address on. So Caddy now stands in front and replaces it. The guide of Milestone 6 tells the rest.

## 14. Every function, by file {: #reference .new }

The number is the line where the function starts.

::: reference server/main.py server/api/common.py server/api/accounts.py server/api/projects.py server/api/practice.py server/api/preparation.py server/db.py server/jobs.py server/worker.py server/grading.py server/progress.py server/security.py server/limits.py server/setup.py server/status.py server/config.py server/logs.py server/errors.py server/__main__.py report.py study.py guide.py
