# Platform design: server and web app (Milestones 4 to 6)

The analyzer, the questions and the grading exist. This document describes what turns them into a website that many people can use safely.

## Parts

```mermaid
flowchart LR
  B[Browser] --> C[caddy: the only door]
  C --> W[web: Next.js]
  C -- "/api/*" --> A[api: FastAPI]
  A --> D[(db: PostgreSQL)]
  D --> O[online worker]
  D --> F[offline worker]
  O -- "public ZIP" --> G[github.com]
  O -- "facts and answer" --> I[AI service]
  F --> P[analyzer in its own process]
```

| Part | Does | Can't |
|---|---|---|
| `caddy` | HTTPS, size limits, and the real address of the caller. The browser knows only this one address | Reach the database |
| `web` | Delivers the pages | Reach the API, the database or the internet, or see a login |
| `api` | Accounts, rights, limits, quizzes, progress | Reach the internet, read an AI key, open a ZIP |
| `online worker` | Downloads from GitHub, asks the AI | Open a ZIP or read a project's files from it |
| `offline worker` | Unpacks and analyzes projects of strangers | Reach the internet, or read accounts, keys and answers |
| `db` | Stores everything, also the job queue | Be reached from outside |

Both workers are the same program with a different role. They are separate for one reason: the part that opens files from strangers has no internet and almost no rights in the database. If someone finds a hole in a parser, there is nothing to steal and nowhere to send it.

## Decisions

| # | Decision | Why | What would change it |
|---|---|---|---|
| 1 | Jobs wait in a PostgreSQL table (`FOR UPDATE SKIP LOCKED`) | No extra service. A job and its result are saved together or not at all | Thousands of jobs per minute |
| 2 | A worker borrows a job for one minute and keeps extending it | If the worker dies, the job is free again by itself. After three tries it fails with a message | Nothing |
| 3 | The browser asks for news every second or two while something runs | Jobs take seconds. A permanent connection is more to build, secure and host | Live interviews with voice |
| 4 | Username and password, no email address | There is no mail server, so an address would only be a risk. A recovery code replaces "forgot password" | A mail service |
| 5 | Sessions are rows in the database, not JWTs | Logging out, or changing the password, must end them at once | Many separate services |
| 6 | AI keys are sealed with a public key (NaCl sealed box) | The API can store a key but never read it. Only the online worker can | Nothing |
| 7 | Source text is stored after secrets were removed. The uploaded ZIP is deleted after the analysis | The user wants to see code next to a question. A password in it should never be kept | Nothing |
| 8 | Deleting a project or an account deletes all rows that belong to it (`ON DELETE CASCADE`) | One rule in the database is safer than many in the code | Nothing |
| 9 | Caddy stands in front of the website and the API. Next.js could pass `/api` on itself, but it believes an address that the visitor made up | The limits for logins and new accounts count by address. With a made-up address for each try, they would be useless | Nothing |
| 10 | The pages load their data in the browser, not on the web server | The web server never sees a login or a project, so there is less to protect | Pages that a search engine should find |
| 11 | Without an AI, the user marks their own answer against the proven facts | The product works for free and without sending anything | Nothing |

## Data

```mermaid
erDiagram
  users ||--o{ logins : has
  users ||--o| ai_keys : has
  users ||--o{ projects : owns
  projects ||--o| uploads : "until analyzed"
  projects ||--o{ files : contains
  projects ||--o{ questions : "asks about"
  projects ||--o{ decisions : "explained by"
  projects ||--o| plans : "prepared by"
  projects ||--o{ marks : "learned in"
  projects ||--o{ talks : "asked about"
  projects ||--o{ practices : "trained in"
  practices ||--o{ answers : holds
  questions ||--o{ answers : gets
  answers ||--o{ disputes : "objected to"
  projects ||--o{ jobs : "worked on by"
```

`projects.overview` holds the computed picture of the project as JSON: languages, technologies, routes, flows, models and points to check. It is written once and read as a whole, so splitting it into tables would only add joins. Questions, answers and files are rows, because they are searched, counted and joined.

## Jobs

| Kind | Worker | Input | Result |
|---|---|---|---|
| `download` | online | GitHub link | The ZIP in `uploads`, and an `analyze` job |
| `analyze` | offline | The ZIP | Overview, files and questions. The ZIP is deleted |
| `grade` | online | Answer and facts | A mark for each fact |
| `explain` | online | Question and its lines of code | Sentences with the lines that prove them |
| `tutor` | online | A question in a lesson, with the lesson and its facts | Paragraphs, each with a label |
| `better` | online | Answer and facts | How the answer could be said |

States: `waiting`, `running`, `done`, `failed`. An error that the user can fix (private repository, damaged ZIP) fails at once. Anything else is tried three times.

## API

Everything is JSON below `/api`. Errors have the form `{"error": "text for the user"}`. A thing that belongs to somebody else gives 404, not 403, so nobody can find out that it exists.

| Method and path | Does |
|---|---|
| `POST /auth/signup`, `/auth/login`, `/auth/logout`, `/auth/recover`, `/auth/password` | Accounts. Signup and recovery return a new recovery code, once |
| `GET /auth/me`, `DELETE /auth/me` | Who am I. Delete everything |
| `PUT /ai`, `DELETE /ai` | Save or remove an AI key of one's own. It can never be read back. Without one, the key for everybody is used, if the operator saved one |
| `GET /projects`, `POST /projects/github`, `POST /projects/upload` | List and import |
| `GET, PATCH, DELETE /projects/{id}` | Overview, name and AI permission, delete |
| `GET /projects/{id}/files`, `GET /projects/{id}/file?path=` | Files, functions and source text |
| `GET /projects/{id}/lessons/{name}` | The questions about a technology, with the points of a good answer |
| `POST /projects/{id}/practices`, `GET /practices/{id}` | Start and read a quiz or interview. Solutions are only included after the answer |
| `POST /answers/{id}`, `POST /answers/{id}/follow-up` | Answer, and answer a follow-up question or skip it |
| `POST /answers/{id}/harder` | After a complete answer: add a "what if this function did nothing?" question |
| `POST /answers/{id}/self`, `POST /answers/{id}/marks` | Continue without the AI, and mark each point yourself |
| `POST /answers/{id}/disputes` | Object to a question, a fact or a mark. It no longer counts |
| `POST, GET /questions/{id}/explanation` | Explain the code behind a question |
| `GET /projects/{id}/progress?ahead=` | Coverage, weak areas, what is due. `ahead` is the time difference, so that an answer at night belongs to the right day |
| `GET, PUT /projects/{id}/plan` | Days until the interview and what to do on each |
| `GET, PUT /projects/{id}/decisions` | The decision log |
| `GET /projects/{id}/course`, `GET, PUT /projects/{id}/course/{lesson}` | The [course](09-the-course.md) with everything that was done, one lesson, and “I read it” |
| `GET, POST /projects/{id}/cards`, `POST /projects/{id}/checks` | Flashcards, and answers to questions |
| `GET, POST /projects/{id}/tests/{chapter}` | The test of a chapter |
| `GET, POST, DELETE /projects/{id}/talks` | The tutor |
| `GET /projects/{id}/prepare`, `GET, PUT /projects/{id}/prepare/{question}`, `GET /projects/{id}/revision` | Interview questions, and the page for the last evening |
| `GET /practices/{id}/summary`, `POST /answers/{id}/better` | The end of an interview, and how to say an answer better |
| `POST /projects/{id}/claims` | Compare lines of a resume with the code. Nothing is stored |
| `GET /health` | For the container |

## Threats and answers

| Threat | Answer |
|---|---|
| Reading someone else's project | Every query starts from the logged-in user. A test calls every address with a second account |
| Guessing passwords | argon2id, limits per account and per address, the same reply and time for unknown names |
| Stolen database | Passwords, sessions and recovery codes are only hashes. AI keys need a private key that isn't in the database |
| A foreign website acting for the user (CSRF) | `SameSite` cookie, and every change must come from our own origin |
| Script in a project's file name or code (XSS) | React escapes all text, code is coloured without HTML, and a content security policy allows only our own scripts |
| A link that leads to a foreign page after the login | Only addresses inside the website are followed |
| A made-up address to avoid the limits | Only Caddy tells the API who is calling, and it replaces what the visitor sent |
| One container is taken over | Own networks, own secrets, own database rights, no disk to write to. See [operations](08-operations.md#what-runs) |
| Hostile project | Limits on size, files, time and memory, a separate process, a container without internet, rights or a writable disk |
| Hostile text to the AI | Only facts and lines are sent, marked as material. The program checks every reply |
| Using the server as a proxy (SSRF) | Only `github.com` and `codeload.github.com` can be downloaded, only fixed AI addresses can be called |
| Filling the disk or the queue | Limits per user on projects, imports, AI requests, waiting jobs and body size. An upload has two minutes, and each person has one at a time |
| Leaks in logs | Logs hold the route, status, time and user number. No bodies, names, answers or keys |

## Coverage and plan

Each question belongs to a skill and to the files and routes it is about. The last answer decides its state: *defended*, *weak*, or *not asked*. A right answer comes back after 1, 3, 7, 14 and 30 days, a wrong one the next day, because things that are repeated with pauses stay longer in memory.

The plan divides the days until the interview: first the main flows, then weak and due questions, then complete mock interviews on the last days. It is computed fresh from the coverage every time, so it is never out of date.

## What this design leaves out

Microservices, Kafka, Redis, Kubernetes, a vector database, voice and avatars. None of them solves a problem that this product has today.
