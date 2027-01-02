# CodeTrace

CodeTrace reads your software project and prepares you for the interview about it. It asks what an interviewer would ask, and checks each answer against the lines of code that prove it.

**The idea:** a program works out the facts from the code, and only then an AI compares your answer with them. The AI never decides what is true. So every correction comes with the line that proves it, and most of CodeTrace works without any AI.

Works with JavaScript, TypeScript, Python and Java. Free, and it runs on your own computer.

## Start it

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```powershell
docker compose up -d --build --wait
```

Then open http://localhost:4180, create an account and import a ZIP file or a public GitHub link. More in [operations](docs/08-operations.md).

## What it does

| Understand | Learn | Practise | Defend |
|---|---|---|---|
| The whole project explained, from its pages to its data | A course in up to twelve chapters, from "what is a program?" to your own code | Flashcards after each lesson, a test after each chapter | "Tell me about this project", in one, three and five minutes |
| Each request, from the click to the database | A tutor in each lesson, who knows your project | Quizzes: which function, what happens if, find the mistake | 19 to 63 interview questions, each with an answer that you can say aloud |
| Code, with who uses what | Each line of code in plain words | Mock interviews in five styles, with follow-up questions | Why you chose this, and what else you could have used |
| The system design: parts, rough numbers, the first bottlenecks | Your technologies, with their drawbacks | Progress, weak spots, and a plan up to the day of the interview | Which claims of your resume the code supports |

## How it works

```mermaid
flowchart LR
  P[Your project] --> T[Tree-sitter reads the code]
  T --> M[Map: routes, calls, checks, data]
  M --> F[Facts with their lines]
  F --> Q[Questions]
  Q --> Y[Your answer]
  Y --> A[AI compares]
  F --> A
  A --> C[Program checks each quote]
  C --> R[Feedback with proof]
```

The [course](docs/09-the-course.md) joins texts that were written once with the same facts. No AI writes it. Only the tutor uses one, for your own questions, and its answers are marked.

The code of your project is never run. How often CodeTrace is right was measured on real public projects: see [questions](docs/04-question-accuracy.md), [analyzer](docs/03-analyzer-accuracy.md) and [grading](docs/06-milestone-3-design.md#stage-3-as-built).

## Where things are

| Folder | What it holds |
|---|---|
| [analyzer](analyzer) | Python. Reads projects, writes questions, grades answers. Also works alone in a terminal |
| [server](server) | Python, FastAPI, PostgreSQL. Accounts, jobs, practice, progress |
| [web](web) | TypeScript, Next.js. The website |
| [deploy](deploy), `compose.yaml` | Containers, backups, checks |
| [docs](docs) | Research, design, measurements, [security](docs/05-security.md), [operations](docs/08-operations.md) |
| [guides](guides) | A PDF for each milestone: what was built, where the code is and how it works |

## Use it in a terminal

Only the analyzer, without a server. You need [uv](https://docs.astral.sh/uv/). In the `analyzer` folder:

```powershell
uv run codetrace ..\guides\source\example --route "POST /api/orders"
uv run codetrace quiz ..\guides\source\example
uv run codetrace interview ..\guides\source\example
```
