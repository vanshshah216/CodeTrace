# codetrace

Reads a project and maps how it works, from the button a user clicks to the database row it changes. The map, the quiz and the facts use no AI, and the project's code is never run. Every link points to a file and line.

It then uses that map to ask interview questions whose answers are computed from the code, not guessed.

## Use it

```powershell
uv sync
uv run codetrace https://github.com/bradtraversy/proshop_mern
uv run codetrace C:\path\to\project --route /orders
uv run codetrace project.zip --json map.json
```

If Windows says "The filename or extension is too long", the project folder is too deep. Move it somewhere short, or put only the environment there before running the commands again:

```powershell
$env:UV_PROJECT_ENVIRONMENT = "C:\codetrace-env"
```

### Quiz

```powershell
uv run codetrace quiz https://github.com/bradtraversy/proshop_mern
uv run codetrace quiz project.zip --count 5 --skill security
uv run codetrace quiz project.zip --answers
uv run codetrace quiz project.zip --json questions.json
```

The first two ask questions and score the replies. `--answers` prints questions with their answers, and `--json` writes every question to a file. The skills are `architecture`, `api`, `security`, `data`, `change` and `debugging`.

### Interview

```powershell
uv run codetrace interview C:\path\to\project
uv run codetrace interview C:\path\to\project --find "POST /api/orders"
uv run codetrace interview C:\path\to\project --facts
uv run codetrace interview C:\path\to\project --ai groq
```

Asks open questions, such as "What happens when someone sends `POST /api/orders`?". You answer in your own words, then you see the facts that the code proves, with their lines. You compare the two yourself, and nothing is sent.

With `--ai`, an AI compares your answer with these facts. For each one you see "stated", "contradicted", "missing" or "can't tell", and the words of your answer it rests on. There are up to two follow-up questions. An AI can be wrong, so after each result you can type:

| Key | What it does |
|---|---|
| `D 2` | You disagree with number 2. It no longer counts, and the case is saved on your computer |
| `E` | The AI explains the code. Sentences whose names or lines don't match the code are left out |
| Enter | Next question |
| `Q` | Stop |

For this, the question, the facts and your answer are sent to the AI, after it asked you. Lines of code are only sent if you type `E`. The small local model (`--ai ollama`) is too weak for grading. It mostly says "can't tell".

`--find` picks questions with a text in them, and `--facts` prints them without asking.

### AI services

`codetrace interview --ai` is the only command that sends your answers or code to an AI. These commands help you choose and check a service:

```powershell
uv run codetrace ai
uv run codetrace ai preview C:\path\to\file.js
uv run codetrace ai test groq
uv run codetrace ai disputes
uv run codetrace ai forget
```

The first lists the services and what each does with your text. `preview` shows a file the way an AI would get it, with secrets removed, and sends nothing. `test` sends a small built-in example after asking you. `disputes` shows the verdicts you disagreed with. `forget` deletes them and all saved replies.

An online service needs a free key that you create on its website. This asks for it in the terminal window, shows only stars, and keeps it until you close that window. Unlike a key typed into a command, it doesn't end up in the command history:

```powershell
$env:GROQ_API_KEY = [Net.NetworkCredential]::new("", (Read-Host "Groq key" -AsSecureString)).Password
```

### Example of the map

```text
PUT /api/orders/:id/pay  (express, exact)
  screen    OrderScreen  [frontend/src/screens/OrderScreen.js:19] event
  screen    OrderScreen.successPaymentHandler  [frontend/src/screens/OrderScreen.js:79] calls
  request   payOrder  [frontend/src/actions/orderActions.js:105] sends PUT /api/orders/{}/pay  (line 125)
  guard     protect  [backend/middleware/authMiddleware.js:5]
  handler   updateOrderToPaid  [backend/controllers/orderController.js:60]
  data      read Order via Mongoose or Sequelize  [backend/controllers/orderController.js:61]
  data      write Order via Mongoose or Sequelize  [backend/controllers/orderController.js:73]
```

## How it works

| Step | File | What it does |
|---|---|---|
| 1. Import | `ingest.py` | Opens a folder, ZIP or GitHub link. Blocks unsafe paths, links, and archives and downloads that are too large |
| 2. Choose files | `discover.py` | Keeps the user's own source. Records what was skipped and why |
| 3. Read each file | `languages/` | Uses Tree-sitter to list functions, classes, imports and calls |
| 4. Connect files | `resolve.py` | Follows scope, imports and declared types to the real definition |
| 5. Find the web layer | `web.py`, `urls.py` | Finds routes, their full paths and middleware, then matches frontend requests to them |
| 6. Find the database | `database.py` | Finds reads, writes and deletes |
| 7. Build flows | `flows.py` | Joins it all into one path per request |
| 8. Rule things out | `reach.py`, `matching.py` | Works out what a function *might* reach, and which route really gets a request |
| 9. Write questions | `questions.py`, `parts.py`, `screens.py`, `drills.py`, `syntax.py` | Builds 17 kinds of question and 4 kinds of break-it drill |
| 10. Ask them | `quiz.py` | Picks a mix, checks replies, shows the lines that prove the answer |
| 11. Open questions | `open_questions.py`, `interview.py` | Builds open questions with their proven facts, and asks them |
| 12. Explain | `explain.py` | Lets an AI explain the code, and drops every sentence that doesn't match it |
| 13. Grade | `grade.py`, `disputes.py` | Lets an AI compare an answer with the facts, checks the words it quotes, picks follow-ups, and saves verdicts you disagree with |
| 14. Teach | `walk.py`, `learn.py` | Says what each line does, finds the ideas of `ideas.json` in the project, and describes its system design |
| 15. Talk to an AI | `redact.py`, `keys.py`, `gateway.py`, `ai.py` | Removes secrets, asks the user, and gets a checked reply |

`analyze.py` runs steps 2 to 6. `model.py` defines the result. `isolate.py` runs steps 2 to 9, and the building of open questions, in a separate process, which is stopped after 3 minutes or at 2 GB of memory.

**The rule for the map: never guess.** A link is `exact` when it is proven, `likely` when something is unknown (for example, a router that nothing mounts), or listed as unresolved with a reason.

**The rule for questions: prove both sides.** A right answer needs a chain of `exact` links. A wrong option needs proof too, because the analyzer may simply have missed a link. So `reach.py` follows every name a function mentions to everything it could stand for. Only what stays outside that wide net may be a wrong option. If the code picks functions while it runs, the question is dropped.

**Break-it drills** change one thing in a copy of the source in memory, such as a route's path or a login check. The analyzer reads the changed project again, and the difference between the two maps is the answer.

## Supported

- **Languages:** Python, JavaScript, TypeScript, Java
- **Routes:** FastAPI, Flask, Express, Next.js, Spring
- **Requests:** fetch, axios, wrapper functions around them, generated API clients
- **Databases:** raw SQL, SQLAlchemy, Django ORM, Prisma, Mongoose, Sequelize, PyMongo, Supabase, Spring Data, MyBatis

Not supported yet: Django URL files, GraphQL, NestJS, Vue and Svelte files.

Questions about changed data need certainty about every write a request can cause. In tests they came only from Mongoose and Spring Data projects. Prisma, raw SQL and MyBatis never get them, because they can change more than the code shows.

## Tests and accuracy

```powershell
uv run pytest
```

Results and limits are in the reports on [the map](../docs/03-analyzer-accuracy.md) and [the questions](../docs/04-question-accuracy.md). To repeat them in Git Bash, install `typescript` and `express@4` with npm in any folder, and `fastapi`, `httpx` and `flask` with pip. Then:

```bash
bash eval/run.sh "round1 round2 round3" <checkout folder> <folder with node_modules> <python>
python eval/check_routes.py <checkout folder>
python eval/check_routing.py <checkout folder> <folder with node_modules>
python eval/check_callers.py <project folder> <its questions.json>
```

The [security report](../docs/05-security.md) explains how to repeat the attacks. `python eval/hidden_keys.py` measures how many random keys the secret removal misses, and `python eval/check_explanations.py <folder with projects>` how many wrong sentences the check of explanations finds.
