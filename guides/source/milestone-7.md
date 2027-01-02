# Learning

<p class="lead" markdown="1">Milestone 7 of CodeTrace: how the website teaches. How each line of code gets a sentence in plain words, how the lessons find their place in your project, how the page about the system design is computed, and where each part of the code is.</p>

<div class="box" markdown="1">
**In short.** Practising only helps if you can also look things up. So the website now has a place to learn: 53 lessons about ideas, a page about the design of the whole system, and a sentence above each important line of code.

No AI writes any of this. The lessons were written by hand once. The sentences are patterns that are filled with names from your code. So it costs nothing, it is the same each time, and **every example is a line of your own project**.
</div>

**How to use this guide.** Open the website next to it and look at the three pages in section 2. Then read sections 4 to 6 with the code beside you. Section 10 has questions an interviewer may ask you. Section 11 lists every function.

Code places look like this: [[walk.py:Walk]]. Files without a folder are in `analyzer/src/codetrace/`, files that start with `server/` in `server/src/codetrace_server/`, and files that start with `web/` in `web/src/`. Line numbers are those of the code on 2 January 2027.

**Since then:** Milestone 8 turned the lessons into a course with a tutor, flashcards and tests. What this guide explains is still the basis: the sentences about your code and the ideas that were found. The pictures of the lessons show the first version.

CONTENTS

## 1. The key idea: your own code is the example {: #idea .new }

A book explains a cache with an invented shop. You understand it, and in the interview you can't say where your own project has one. CodeTrace turns this around: the explanation is general, but the example is always yours.

::: figure learning.svg

Three kinds of work come together:

| What | Who does it | Can it be wrong? |
|---|---|---|
| The lessons | Written by hand, in `ideas.json` | Like any text. Each one links to the official documentation |
| The sentences about lines | Patterns, filled by `walk.py` | Checked with random samples, see section 9 |
| What your project has to do with it | Counted by `learn.py` from the map of Milestone 1 | Only what was found is said |

**Why no AI?** A language model could write nicer sentences. But it sometimes writes false ones, and a learner is the person who can notice that least. It would also cost time and a key for every project.

## 2. What you see {: .new }

### Lessons

Each lesson has the same parts: the idea in one sentence, how it works step by step, when you need it, what it costs, common mistakes, the words you should know, and questions to try. The box “In your project” shows where your code does it.

::: picture page-lessons.png | The lessons. On the right stands what each one has to do with the project

| Group | Lessons |
|---|---|
| How the code works | Modules, async and await, callbacks, lists, destructuring, null, errors, types, classes, decorators, big O |
| What the visitor sees | Components, state, effects, rendering, routing, forms, context and stores, loading states |
| The server | HTTP, REST, middleware, validation, layers, environment variables, dependency injection, WebSockets, uploads |
| The data | Models, relations, ORM, indexes, the N+1 problem, transactions, pagination |
| Safety | Password hashing, sessions and tokens, authorization, row level security, injection, rate limiting, CORS |
| System design | Architecture, scaling, caching, queues, replication, fault tolerance, microservices, estimates, monitoring |
| Working like a professional | Testing, CI/CD |

The search field also finds 178 explained words, such as *idempotent* or *load balancer*.

### System design

::: picture page-design.png | The page about the system design

It follows the order in which people talk about a system in an interview: what must it do, how many people come, which parts are there, what breaks first, what is missing, and then you say it yourself.

::: picture page-parts.png | Each part: what it does here, what happens without it, and how it grows

### Code in plain words

The code page has a new box: “Explain each line in plain words”. The first line that uses an idea links to its lesson.

## 3. Where the code is {: .new }

| File | Lines | Job |
|---|---|---|
| `walk.py` | {{lines walk.py}} | Goes through a file and says what each line does |
| `learn.py` | {{lines learn.py}} | Finds the ideas in the project, and describes its design |
| `ideas.json` | {{lines ideas.json}} | The 53 lessons |
| `lessons.json` | {{lines lessons.json}} | The older lessons about technologies, now with Redis, MySQL, Drizzle, TypeORM and MyBatis |
| `server/api/ideas.py` | {{lines server/api/ideas.py}} | Hands out the lessons |
| `0002_plain_words.py` in `server/migrations/versions/` | | A new column for the sentences of each file |
| `web/lib/learn.ts` | {{lines web/lib/learn.ts}} | Order, search and the rough numbers |
| `web/components/learn.tsx` | {{lines web/components/learn.tsx}} | Loads the lessons, links to them |
| `web/components/load.tsx` | {{lines web/components/load.tsx}} | The calculator |
| `web/app/projects/[id]/learn/page.tsx` | {{lines web/app/projects/[id]/learn/page.tsx}} | The list of lessons, with the search. Since Milestone 8, it is the course |
| `web/app/projects/[id]/learn/[lesson]/page.tsx` | {{lines web/app/projects/[id]/learn/[lesson]/page.tsx}} | One lesson |
| `web/app/projects/[id]/design/page.tsx` | {{lines web/app/projects/[id]/design/page.tsx}} | The system design |

## 4. A sentence for each line: walk.py {: .new }

**File:** `walk.py`. **Start reading at:** [[walk.py:Walk.statement]].

Here is a real file of the example shop with its sentences:

::: output told | server/orderController.js

### How it works

Tree-sitter has already turned the file into a tree (Milestone 1). `Walk` goes through this tree from top to bottom. `statement` looks at the kind of each node and calls the function with the fitting name:

::: code walk.py | Walk.statement

So an `if` goes to `on_if_statement`, and a `return` to `on_return_statement`. This is a simple form of the *visitor pattern*: one small function for each kind of node. A kind without a function gets no sentence. That is on purpose, because **no sentence is better than a wrong one**.

The value on the right side of a line is described by `evaluate` ([[walk.py:Walk.evaluate]]). It gives back a small object, `Doing` ([[walk.py:Doing]]), which says one of two things: something *is done* (“calls `f`”) or something *is there* (“`a.b`”). The sentence around it depends on that:

| Code | What `evaluate` finds | Sentence |
|---|---|---|
| `const a = f(b)` | Something is done | Calls `f` and keeps the answer as `a`. |
| `const a = b.c` | Something is there | Keeps `b.c` as `a`. |
| `const a = 5` | Nothing worth saying | No sentence |

### What it knows from before

Some lines need more than the line itself. In `Order.create(…)`, only the map knows that `Order` is a table. So `walks` ([[learn.py:walks]]) hands three things of the map to each `Walk`: which line works with which data, which line sends which request, and which function answers which address. That is why it can say “Saves to `Order` in the database” instead of “Calls `Order.create`”.

### Three details that took longest

- **`return {…}`.** In a FastAPI function this is the answer to the browser. In a helper function it is only a value. `body` ([[walk.py:Walk.body]]) therefore remembers whether it is inside a function that answers a request.
- **`navigate("/")`.** The name alone proves nothing. But if it came from `useNavigate()`, it is certain. So the names of such functions are remembered when they are created.
- **`.render(…)`.** In Django it fills a page, in React it draws one, and elsewhere it can mean anything. The language of the file and the kind of the first value decide.

### Secrets and hostile files

A line with a password must not appear in a sentence either. `Walk` gets the lines twice, with and without secrets. Where they differ, `hidden` ([[walk.py:Walk.hidden]]) says so, and `quote` ([[walk.py:Walk.quote]]) shows nothing:

::: code walk.py | Walk.quote

A file could also be built to keep the program busy. So there are limits: 40 blocks inside each other, 1,500 sentences for a file and 60,000 for a project. The attacks of Milestone 6 now try to break this part too.

## 5. Which ideas a project uses: learn.py {: .new }

**File:** `learn.py`. **Start reading at:** [[learn.py:Learn.build]].

There are three ways to find an idea:

| Way | Example | Where |
|---|---|---|
| The walk through the code met it | `await` belongs to “Async and await” | `WALKED` |
| A package or certain words show it | `express-rate-limit` belongs to “Rate limiting” | `SIGNS` |
| The map proves it | A query inside a loop belongs to “The N+1 problem” | [[learn.py:Learn.look_data]] and its neighbours |

`best` ([[learn.py:Learn.best]]) then chooses which lines to show. Files that answer requests or show a page come first, because an interview is about them.

### “Good to know next”

If an idea is missing, that isn't automatically a gap. A small shop needs no queue. So an idea is only called “good to know next” if the project gives a **reason**. All reasons stand in `gaps` ([[learn.py:Learn.gaps]]):

| Idea | Reason |
|---|---|
| Transactions | One request changes two things, and nothing joins these changes |
| Rate limiting | There is a login, and nothing was found that limits it |
| Pagination | A function seems to load a whole table |
| Queues | A request waits for a mail server or another service |

The words are careful: “*Nothing was found* that limits …”. The limit could be in a server in front of the project, where this program can't see it.

## 6. The project as a system {: .new }

**Start reading at:** [[learn.py:Learn._parts]].

The page has six sections. Four of them are computed:

| Section | Where it comes from |
|---|---|
| What it has to do | Every kind of data, with the pages and requests that read or change it ([[learn.py:Learn.things]]) |
| The parts | Browser, server, database, memory of the server, other services ([[learn.py:Learn._parts]]) |
| The first bottlenecks | Places that get slow or unreliable with many people ([[learn.py:Learn.tight]]) |
| What isn't there yet | Ideas about system design that weren't found |

This is what it says about the example shop:

::: output design | -

### Bottlenecks that a visitor waits for

A script that fills the database with test data may take a minute. Nobody waits for it, so it isn't a bottleneck. `visited` ([[learn.py:Learn.visited]]) collects every function that a request or a page *might* run. It uses `may` from Milestone 2, the search that rather finds too much than too little:

::: code learn.py | Learn.visited

### When something isn't understood

Some libraries for databases, such as Drizzle, aren't understood in detail yet. The first version then left out the database without a word, and the page looked complete. That was worse than an error. Now the part is always there, and it says openly: “Which data it reads and changes wasn't recognised, so begin with the lines below and find it out.”

## 7. The rough numbers {: .new }

**File:** `web/lib/learn.ts`. **Start reading at:** [[web/lib/learn.ts:calculate]].

Almost every interview about system design begins with an estimate. The calculator shows the usual way:

::: code web/lib/learn.ts | calculate

| Step | With the numbers at the start |
|---|---|
| People × requests | 100,000 × 20 = 2 million requests a day |
| ÷ seconds of a day | ÷ 100,000 = 20 per second |
| × 5 at the busiest time | 100 per second |
| × trips to the database | 200 trips per second with two for each request |

A day has 86,400 seconds, but everyone calculates with 100,000, because then you can do it in your head. The factor 5 is a common rule of thumb and not a measurement. The page says so: “What your project really manages, only a measurement can tell.”

The number of database trips starts with what your busiest page really reads ([[learn.py:Learn.busiest]]).

## 8. The way to the website

1. **During the import**, `build_report` calls `Learn` and stores the result with the project. The sentences are stored with each file, in the new column `steps`.
2. **The lessons** are the same for everybody. So `GET /api/ideas` sends them once, and the browser keeps them ([[web/components/learn.tsx:useLessons]]).
3. **The order** comes from the course since Milestone 8: `outline` ([[course/build.py:Course.outline]]) places first what your project uses, then what is good to know next, and at the end the rest.

**Projects from before** have no sentences yet, because they are written during the import. The pages say so and offer a button: a GitHub project is loaded again with one click, a ZIP has to be chosen again. The change of the database itself only adds an empty list, so nothing is lost.

**Practice.** Each lesson has questions with points of a good answer. They are ordinary written questions with their own kind, “ideas”. So follow-ups, marks, progress and the plan work with them almost without new code.

## 9. How it was tested {: .new }

| Check | Result |
|---|---|
| 45 new small tests for sentences, ideas and design | All pass |
| Random sentences from 26 real projects, read one by one next to their code | See below |
| The design page of the same 26 projects | Read completely, three faults repaired |
| All 53 lessons in three widths, from 320 pixels | None is too wide |
| Three new parts of the test in a real browser | All pass, also in the dark, on a phone and for screen readers |
| About 6,700 damaged files, 2,700 damaged ZIPs and 36 pieces of code made to run forever | No crash, none too slow |
| A project with secrets: are they in a sentence? | No |

**What the samples found.** In the last two samples of about 100 sentences each, three were wrong. All three are repaired and have a test: a slider that was called a server (`SwiperCore.use`), a React page that was “filled with data”, and an invented answer in a test that was called a real query. Earlier samples had more.

This means: **a few wrong sentences will still be there.** From 3 wrong ones in 210, the true share before the repairs could be up to about 4%. If a sentence and the code disagree, trust the code.

**The browser test found a fault as well.** One lesson was wider than a phone, because a long line of code pushed its column apart.

**Not known:** whether students really learn better with it. Nobody has tried that yet.

## 10. Questions you may be asked {: .new }

### Why don't you let an AI explain the code?

It would sound better and be wrong sometimes, and a learner can't tell when. Here each sentence follows from the kind of the statement and from proven facts. It is also free, takes a second or two instead of minutes, and nothing leaves the computer. An AI explanation still exists as an extra, and it is checked against the code (Milestone 3).

### How do you explain code that you don't know?

By going through its syntax tree. Each kind of statement has one sentence with gaps, and names from the code fill them. For well-known functions, such as `bcrypt.hash`, a table says what they do. Everything else is described neutrally: “Calls `x`”.

### How do you decide what is a bottleneck?

By rules that need proof: a query in the body of a loop, a query without a limit, a page that reads many things, a request that waits for another service. And only if a request or a page can reach the code. How slow it really is, only a measurement can tell.

### Why are the lessons in a JSON file and not in the database?

They are part of the program. They change with a new version, they are checked by tests, and Git shows who changed what. In the database, they would need an extra tool for editing and a migration for each correction.

### What does it cost to run?

One walk through each tree, so the time grows with the size of the code. Most of the 26 projects took less than three seconds for the *whole* analysis, the largest about 18.

### What would you improve next?

Understand the queries of Drizzle and of prepared SQL files, so that the design page can name their data. And watch a few students use it, because only they can say which lesson is missing.

## 11. Every function, by file {: #reference .new }

The number is the line where the function starts. The files are in `analyzer/src/codetrace/`. Names that start with `_` are only used inside their own file.

::: reference walk.py learn.py
