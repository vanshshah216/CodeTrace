# Design and build order

This is the short design needed to start building safely. It is not the full Phase 2 document: detailed API contracts, ER diagrams and scaling design come with the milestones that need them.

## System overview

```mermaid
flowchart LR
  U[User] --> W[Web app: Next.js]
  W --> A[API: FastAPI]
  A --> DB[(PostgreSQL)]
  A --> Q[Job queue in PostgreSQL]
  Q --> K[Worker]
  K --> I[Safe import] --> P[Analyzer: no AI] --> DB
  A --> T[Question and grading engine]
  T --> DB
  T --> G[AI gateway: user keys, cache, fallback]
  G --> X[Gemini / Groq / OpenRouter / local Ollama]
```

One API, one worker, one database. No microservices, no Kafka, no graph database. Each can be split out later if a measurement shows it is needed.

## Decisions

| # | Decision | Why | What would change it |
|---|---|---|---|
| 1 | The analyzer never uses AI and never runs user code | Free, repeatable, safe, and it supplies the answer keys | Nothing |
| 2 | Every link stores file, line, confidence and how it was found | Grading and disputes need evidence | Nothing |
| 3 | Unresolved items are recorded, not hidden | Wrong confidence is worse than a gap | Nothing |
| 4 | The analyzer is a separate package with a command line | Testable without the website | Nothing |
| 5 | Job queue lives in PostgreSQL | One less service to host for free | Sustained load that PostgreSQL can't handle |
| 6 | A project is read in a separate process with limits on time and memory | One hostile project can't stop the program | A locked container replaces it on the server |
| 7 | Four languages: Python, JavaScript, TypeScript, Java | Covers the stated stack; depth beats breadth | User demand |

## Analyzer pipeline

```mermaid
flowchart LR
  S[Folder / ZIP / GitHub] --> D[Pick source files]
  D --> F[Parse each file into facts]
  F --> R[Resolve imports, types, calls]
  R --> H[Find routes, HTTP calls, database access]
  H --> M[Match frontend calls to backend routes]
  M --> O[Graph + full-stack flows]
```

**Confidence levels**

| Level | Meaning | Used for questions? |
|---|---|---|
| `exact` | Proven through scope, import or declared type | Yes |
| `likely` | Reasonable match, such as a unique URL ending | Shown, but not used as an answer key |
| unresolved | Recorded with a reason | Shown as a gap |

## Build order

| Milestone | Result | Done when |
|---|---|---|
| **M1. Analyzer** (built, [results](03-analyzer-accuracy.md)) | Repo in, verified graph and flows out | Accuracy measured on real projects against independent references |
| **M2. Computed questions** (built, [results](04-question-accuracy.md)) | Questions and keys from the graph, plus break-it drills. No AI | Keys hand-checked on 3 projects with no wrong key |
| **M3. AI gateway and grading** (built, [design](06-milestone-3-design.md)) | Cited explanations, follow-ups, yes/no grading, disputes | Measured with Groq: good on our own answers about code, too generous on public answers about science. **Skipped for now:** 45 answers about code marked by a person |
| **M4. API, database, worker** (built, [design](07-platform-design.md)) | Projects, sessions and progress stored | Failed jobs recover; users can't see each other's data |
| **M5. Web app** (built) | Import, project map, quiz, interview, coverage, planner | **Open:** 5 real students complete a session |
| **M6. Hardening and launch** (built, [operations](08-operations.md)) | Security, load tests, monitoring, deployment | Load test and security check pass, all containers run together. **Open:** a real server on the internet |

Every milestone ends with a [security check](05-security.md) and a PDF guide.

M1 and M2 come first because they hold the product's main promise and cost nothing to run. If they fail, we learn it before building a website around them.
