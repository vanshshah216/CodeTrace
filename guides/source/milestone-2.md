# Computed questions

<p class="lead" markdown="1">Milestone 2 of the interview platform: how `codetrace quiz` writes questions about a project and proves the answers, where each part of the code is, and why it works that way.</p>

<div class="box" markdown="1">
**In short.** Milestone 1 built a map of a project. Milestone 2 turns that map into a quiz. There are 21 kinds of question. In four of them, the program changes one thing in a copy of your code and asks what breaks.

The program works out every answer itself. It uses no AI and never runs the project. If it can't prove an answer, it doesn't ask the question.
</div>

**How to use this guide.** Read sections 1 to 4 first. They explain the idea without much code. Then read sections 5 to 10 with the code open beside you. Section 13 has the design questions an interviewer is likely to ask. Section 14 lists every function.

Code places look like this: [[matching.py:choose]]. That means the file `matching.py`, line {{line matching.py choose}}, inside `analyzer/src/codetrace/`. Line numbers are those of the code after the security check on 24 December 2026.

CONTENTS

## 1. What it does {: #what .new }

This guide uses the same small shop as the first one, in `guides/source/example/`. Here is one real question about it:

::: output question | removed check

To answer this, you have to know three things about the shop:

1. The line in `index.js` covers every route in `orderRoutes.js`.
2. The user routes name `protect` themselves, in `userRoutes.js`.
3. So the change opens the two order routes, and nothing else.

That is what an interviewer means by “do you understand your own project?”. No single file shows the answer.

After each reply, the quiz shows the answer, an explanation and the lines that prove it. At the end it shows a score for each skill, so you can see where you are weak.

## 2. Where the code is

All of these files are in `analyzer/src/codetrace/`:

| File | Lines | Job |
|---|---|---|
| `reach.py` | {{lines reach.py}} | Says what a function certainly reaches, and what it might reach |
| `matching.py` | {{lines matching.py}} | Says which route gets a request when several fit |
| `questions.py` | {{lines questions.py}} | Writes eight kinds of question |
| `screens.py` | {{lines screens.py}} | Finds the pages of a website, and what is behind each of them |
| `parts.py` | {{lines parts.py}} | Writes nine more kinds: pages, tables, components, effects, replies, settings, packages |
| `drills.py` | {{lines drills.py}} | Writes four kinds of “break it” question |
| `syntax.py` | {{lines syntax.py}} | Finds whole statements and operators, for the drills |
| `quiz.py` | {{lines quiz.py}} | Chooses questions, asks them and checks replies |

Two files from Milestone 1 got new parts: `analyze.py` has the `Workspace` ([[analyze.py:Workspace]]), and `cli.py` has the `quiz` command ([[cli.py:quiz]]).

The tests are in `analyzer/tests/`: `test_reach.py`, `test_questions.py`, `test_parts.py` and `test_quiz.py`.

This is how the parts work together:

1. `Workspace` holds the map from Milestone 1 and the source code.
2. `Builder` in `questions.py` goes through the map and tries to write every kind of question.
3. For each option it asks `reach.py` or `matching.py` for proof.
4. `Parts` in `parts.py` does the same for pages, tables and everything else that isn't a request to a server.
5. `Drills` in `drills.py` compares the map with the map of a changed copy.
6. `quiz.py` picks a mix and asks you.

## 3. The key idea: prove both sides

This is the most important section. If you only remember one thing for an interview, take this one.

A question has right options and wrong options. It is easy to forget that **the wrong options need proof too**. Suppose the quiz says “`refund` is not called by this route”, but the program just failed to see the call. Then you would learn something false.

The map can miss links. Milestone 1 says so openly, with `unresolved`. So “there is no link in the map” does not prove “there is no link”.

That is why the program works out two answers to “does A reach B?”:

::: figure reach.svg

- **`must`** follows only proven links. It may be too small, but everything in it is true.
- **`may`** follows every name in the code to everything that name could mean. It is usually too big. But if something is not in it, there is no way to get there.

Everything between the two is unknown. No question may depend on it.

Here is a small example:

```js
const actions = { save: saveOrder };
export function submit() { actions.save(); }
```

Does `submit` reach `saveOrder`? A person can see that it does. The map has no proven link, because the call goes through an object. So:

- `saveOrder` is not in `must`, and can't be a right answer.
- `saveOrder` is in `may`, and can't be a wrong option either.

The question is simply not asked. This costs questions, but it avoids wrong answers.

**The right words for this.** In program analysis, `must` is an *under-approximation* and `may` is an *over-approximation*. Compilers use the same two ideas.

### When nothing can be ruled out

Some code chooses a function while it runs, such as `actions[name]()`. Reading the code can't show which function that is. Then `may` is marked `opaque`, which means “not see-through”, and no wrong option can be proven from it.

## 4. The kinds of question

These twelve came first. Section 9 has nine more.

| Kind | Asks | Where |
|---|---|---|
| Handler | Which function handles this route? | [[questions.py:Builder.handlers]] |
| Full path | What is the full address of this route? | [[questions.py:Builder.full_paths]] |
| Matching | Two routes fit this address. Which one gets the request? | [[questions.py:Builder.matching]] |
| Checks | Which functions run before the handler? | [[questions.py:Builder.checks]] |
| Request | Which route can this click send a request to? | [[questions.py:Builder.requests]] |
| Data change | Which models does this route change? | [[questions.py:Builder.changes]] |
| Callers | This function changes. Which others must change too? | [[questions.py:Builder.callers]] |
| Sequence | Put the steps of one request in order | [[questions.py:Builder.sequences]] |
| Route order | A route is moved up. Who answers now? | [[drills.py:Drills.order]] |
| Renamed path | A path is renamed on the server. What stops working? | [[drills.py:Drills.path]] |
| Removed check | A check is removed. Which routes lose it? | [[drills.py:Drills.guard]] |
| Changed line | One line was changed. Which one? | [[drills.py:Drills.line]] |

This is how each kind proves its options:

| Kind | A right option is proven by | A wrong option is proven by |
|---|---|---|
| Handler | The route names the function | It is the handler of another route |
| Full path | All prefixes from the app down are known | It is a different address |
| Matching | The rules of the framework | The same rules |
| Checks | It is attached to the route or to a router above it | `may` of everything that runs before |
| Request | A chain of proven calls to the request | `may` of the click, plus axios interceptors |
| Data change | A proven chain to a write or delete | `may_change`, see section 5 |
| Callers | A proven direct call | The function mentions the name nowhere, under any alias |
| Sequence | Each step has a proven link | There are no wrong options, only a wrong order |
| The four drills | The difference between two maps, or the edit itself | The part that stayed the same |

## 5. What can reach what: reach.py

**File:** `reach.py`. **Start reading at:** [[reach.py:Reach.must]], then [[reach.py:Reach.may]].

### The proven side

`must` is a plain breadth-first search over the links of the map. It ignores every link that isn't `exact`:

::: code reach.py | Reach.must

`found` stores the chain of links that leads to each function. Breadth-first search finds the shortest chain first, and that chain becomes the evidence under the answer. A list is used as the queue: Python lets you add to a list while you loop over it.

### The possible side

`may` works the same way, but on more than functions. It has three kinds of node:

| Node | Example | Why it is needed |
|---|---|---|
| symbol | the function `saveOrder` | The normal case |
| property | `.save` | Code says `actions.save()`, and `save` is given a value somewhere else |
| variable | `go` in one function | Code says `let go = saveOrder`, then `go()` |

`_step` ([[reach.py:Reach._step]]) gives the direct neighbours of one node. For a function, it takes **every name in its text**, not only the calls. So it doesn't matter how a function is passed on: as an argument, in a list, in an object or as a React property.

This is what the engine says about the handler for a new order:

::: output reach | server/orderController.js::createOrder

`may` also holds the database models, because the code mentions them. That is harmless: being in `may` only means “not used as a wrong option”.

This is the search itself. `opaque` keeps the first reason why nothing can be ruled out:

::: code reach.py | Reach.may

### What makes code opaque

| Sign | Example |
|---|---|
| A computed name | `actions[name]()` |
| Python's `getattr`, `eval` and similar | `getattr(service, name)()` |
| Sending an event to listeners | `bus.emit("saved")` |
| Calling a parameter | `function run(callback) { callback(); }` |
| Hooks made by a library | `useGetUserQuery()` |
| Too many possibilities | More than 4,000 (`TOO_MANY`, [[reach.py:TOO_MANY]]) |

Calling a parameter has one exception. If the search started further out and already contains the code that passes the function in, the function is known, and the search can go on.

### The frontend and the backend are separate

Both sides often have a function called `login`. They can't call each other directly, only over HTTP. `_programs` ([[reach.py:Reach._programs]]) groups files that import each other. It uses *union-find*, a classic data structure for merging groups. Names are only followed inside one group.

### Which data can change

`may_change` ([[reach.py:Reach.may_change]]) answers a harder question: which models could this route change? It gives up, with a reason, in these cases:

- something on the way is opaque
- there is a call such as `x.save()` and nobody knows what `x` is
- the library hides the target. Prisma can write to related models, and SQL is plain text.

That is why projects with Prisma or SQL get no data questions. It also looks for database hooks, which are functions that run by themselves after a save.

## 6. Which route wins: matching.py

**File:** `matching.py`. **Start reading at:** [[matching.py:choose]].

`GET /users/profile` fits two routes: `/users/profile` and `/users/:id`. Which one answers depends on the framework:

- **Express and FastAPI** take the first route that fits, in the order of registration.
- **Flask, Spring and Next.js** prefer a fixed word to a parameter, whatever the order.

::: code matching.py | choose

Read it as a list of reasons to say “I don't know”:

1. No route fits, or one of them isn't proven, or two frameworks are mixed.
2. A route only accepts some values, such as `/:id(\d+)`.
3. The order can't be compared, because the routes are registered in unrelated files.

`registered_first` ([[matching.py:registered_first]]) compares two routes level by level, from the app down:

- Same file, different lines: the earlier line wins.
- Same line, because both are in the same router: it goes one level deeper.
- Different files: the order isn't known.

This small file was tested against the real frameworks. Section 11 has the result.

## 7. Writing questions: questions.py

**File:** `questions.py`. **Start reading at:** [[questions.py:Builder.ask]], then [[questions.py:Builder.handlers]].

### Only certain routes

Every question about a route starts from `certain` ([[questions.py:Builder.certain]]). Only “callers” doesn't need it, because it is about functions. A route is certain if:

- its full path is proven
- it really gets its own requests, so no other route stands in front of it
- it isn't registered inside an `if`

### One example from start to end

`handlers` is the simplest kind, and all the others have the same shape:

::: code questions.py | Builder.handlers

1. Go through the certain routes.
2. Collect right options and wrong options.
3. Sort the wrong options, so the ones from the same file come first. They are harder to rule out than a function from another part of the project.
4. Give everything to `ask`, with an explanation and the evidence.
5. `yield` hands over one question at a time.

### Making the question

`ask` puts the options together, or refuses:

::: code questions.py | Builder.ask | right = list(dict | evidence, code, list(about), key)

- **At least two wrong options.** Otherwise the question would be too easy to guess.
- **`key` is a hash of the content.** It is the id of the question, and also the seed for mixing the options. So the same project always gives the same question with the same letters. That makes tests and bug reports possible.

### The kinds that need care

**Checks.** `before` ([[questions.py:Builder.before]]) gives the functions that certainly run before the handler. `might_run_before` ([[questions.py:Builder.might_run_before]]) gives the ones that could. A function can only be a wrong option if it isn't in the second group.

**Callers.** `_mentions` ([[questions.py:Builder._mentions]]) looks for the function's name in the other function, and for every other name it was imported or stored under.

**Request.** An axios interceptor runs with every request, and may send a request of its own. So `around_requests` ([[reach.py:Reach.around_requests]]) is added to what a click might do.

**Sequence.** This is the only kind where the order of the reply counts:

::: output question | sequence

## 8. Break-it drills: changing a copy

**Files:** `drills.py`, `syntax.py` and `analyze.py`. **Start reading at:** [[analyze.py:Workspace.with_change]], then [[drills.py:Drills.path]].

::: figure drill.svg

The idea: don't reason about what a change would break. **Make the change, build the map again, and compare.**

::: code analyze.py | Workspace.with_change

`{**self.files, …}` is a copy of the facts with one file replaced. Only that file is read again, because Milestone 1 reads each file alone. Then all files are connected again. Nothing is written to disk.

### Renamed path

The program renames part of an address on the server, and then checks every request in the frontend. This is the heart of the drill:

::: code drills.py | Drills.path | for call in self.b.calls: | lost[call.caller] = call

`now` holds the same requests in the changed project. Each one goes into one of three groups:

- **unclear**: something about it isn't proven. It is not used.
- **kept**: it still reaches the same handler. It can be a wrong option.
- **lost**: it reaches nothing, or another handler. It is a right answer.

The result for the shop:

::: output question | renamed path

### Route order

`move_above` ([[drills.py:Drills.move_above]]) moves one route above another in the file. Then `choose` from section 6 says who wins on the new map.

### Removed check

`without` ([[drills.py:Drills.without]]) removes one use of a check. Then a second `Builder` is made for the changed project, and both are asked what runs before each route. This also works with a check that is attached in two places: a route that has it twice doesn't lose it.

### Changed line

This is the only drill that doesn't need a second map. The program changes one operator, so it knows which line is wrong:

::: code drills.py | SWAPS

It can also remove a `!`, `not` or `await`. The operator is found through the syntax tree and not by searching the text, so a `<` inside a string is never touched. Afterwards the file is parsed again: if the edit caused a syntax error, it is thrown away.

### Editing code safely

`statement_at` ([[syntax.py:statement_at]]) finds the whole statement on a line, even if it is spread over several lines. `replace` ([[drills.py:Drills.replace]]) changes text only inside that statement.

### How much work it is

The first three drills build the map once per change. So each of them stops after 12 questions (`PER_KIND`). A project with 303,000 lines takes about a minute. The whole quiz is made in the separate process from Milestone 1, which is stopped after 3 minutes.

## 9. Questions for every kind of project: screens.py, parts.py {: .new }

**Files:** `screens.py` and `parts.py`. **Start reading at:** [[parts.py:Parts.build]].

**Why they were added.** The first twelve kinds almost all start from a request to a server. A website that asks a hosted database directly, such as Supabase, has hardly any. One real project had 13 pages, 13 tables and one request. It got only five quiz questions, so every practice felt the same. Now it gets more than 60.

`Screens` ([[screens.py:Screens]]) finds the pages. In Next.js the folders decide the address, and in React Router a `<Route>` does. For each page it follows only proven links to what the page reads, changes, sends and shows.

| Kind | Asks | Where |
|---|---|---|
| Page | Which component shows this address? | [[parts.py:Parts.pages]] |
| Page data | Which pages use this table? | [[parts.py:Parts.page_data]] |
| Page request | Which pages can send this request? | [[parts.py:Parts.page_requests]] |
| Table | A table changes. Which functions use it? | [[parts.py:Parts.tables]] |
| Component | A component needs a new property. Who shows it? | [[parts.py:Parts.components]] |
| Effect | Which value makes this effect run again? | [[parts.py:Parts.effects]] |
| Reply | Which status does the browser get if this is true? | [[parts.py:Parts.replies]] |
| Setting | A setting is missing. Which files read it? | [[parts.py:Parts.missing_settings]] |
| Package | A package is replaced. Which files import it? | [[parts.py:Parts.replaced_packages]] |

The rule stays the same: a right option has a proof, and a wrong one is impossible. Three examples of what that means:

- **Effect.** If `long` is computed from `search`, a change of `search` also changes `long`. So `search` can't be a wrong option next to `long`, and the question isn't asked.
- **Reply.** If the project has its own error handler, a 404 could still become something else. Then the question isn't asked.
- **Page data.** `/books` as the only address with that word would give the answer away. Then the question isn't asked either.

**Against repetition.** At most 12 questions of each kind are kept, and at most two with the same right answer. The quiz also mixes the kinds in a different order each time ([[quiz.py:pick]]).

**What is left out.** Parts that were copied into the project, such as the buttons of shadcn/ui, were not written by the author. `ready_made` ([[discover.py:ready_made]]) recognises them by their names, and nothing is asked about them.

## 10. The quiz: quiz.py

**File:** `quiz.py`. **Start reading at:** [[quiz.py:run]].

`pick` ([[quiz.py:pick]]) chooses the questions. It takes one of each kind in turn, so you don't get ten questions of the same type. It prefers questions about code that hasn't come up yet, and puts easy ones first.

::: code quiz.py | pick | while len(chosen) | return sorted

`explain` ([[quiz.py:explain]]) prints the answer and the proof. Both `show` and `explain` pass their text through `plain` ([[quiz.py:plain]]), which removes hidden characters. A stranger's code could contain some that change your terminal, or that show a line in another order than it runs.

Try it from the `analyzer` folder:

```powershell
uv run codetrace quiz ..\guides\source\example
```

Useful options:

| Option | What it does |
|---|---|
| `--count 5` | Asks 5 questions instead of 10 |
| `--skill security` | Only one skill: architecture, api, security, data, change or debugging |
| `--answers` | Prints questions with answers, without asking |
| `--seed 1` | Chooses the same questions each time |
| `--json questions.json` | Saves all questions to a file. The website can use this later |

## 11. What changed in the Milestone 1 code

| Change | Why |
|---|---|
| `Workspace` ([[analyze.py:Workspace]]) | The drills need the source code, not only the map |
| `Route.own` and `Route.mounts` ([[model.py:Route]]) | To show how a full path is put together, and to compare the order |
| `Route.gaps` | To know when something unidentified runs before the handler |
| `Database.understood` ([[database.py:Database]]) | To tell a known read from a call that might be a write |
| Prefix from Spring's settings ([[discover.py:spring_prefix]]) | Without it, full paths were wrong in Spring projects that set a prefix there |

Testing Milestone 2 also found a crash in Milestone 1. Ordinary code such as `df = df.dropna()` made the program run in circles. It is fixed.

## 12. How it was tested

### Small tests

80 of the automatic tests cover this milestone. The most important ones are in `test_reach.py`. They contain about 50 ways to hide a function call, such as passing it through a constructor or choosing it from a table. Each test checks that `may` doesn't miss it.

### Projects it had never seen

The code was frozen before each round:

| | Round 1 | Round 2, after fixes |
|---|---|---|
| New projects | 10 | 6 |
| Questions made | 351 | 269 |
| Answers checked by hand | 95, a random sample | 210, all except “changed line” |
| **Wrong answers** | **1** | **0** |
| Crashed or too slow | 2 projects | none |

The wrong answer was a “removed check” question. The code used the check three times, and the question didn't say which one was removed. Now it shows the code after the change.

### Independent tools

| Check | Questions | Wrong |
|---|---|---|
| Route answers against the real Express, FastAPI and Flask | 336 | 0 |
| “Callers” answers against Python's own parser | 96 | 0 |
| “Data change” answers, read by hand | 38 | 0 |

The first two checks were also given wrong input on purpose, to make sure that they notice mistakes. The scripts are `check_routing.py` and `check_callers.py` in `analyzer/eval/`.

### The nine newer kinds

They were tried on 27 projects. About 90 random samples were compared with the code by hand, and clumsy ones were repaired. In a second sample of 40 after the repairs, no wrong answer was found. These projects had been used before, so this is a weaker proof than the two rounds above.

### Limits

- **“Proven” depends on the rules in `reach.py`.** A way to hide a call that nobody thought of could still cause a wrong option.
- **No second person has checked the answers.** Claude wrote the program and also checked them. A research paper needs independent reviewers.
- **0 of 210 is not proof of 0.** If the questions were a random sample, the true error rate could still be up to about 1.4%.
- **Some projects get few questions.** Of 18 test projects, one gets none and one gets a single question.
- **Data questions are rare.** They appeared in 3 of those 18 projects.
- **Right is not the same as useful.** Many questions are easy, and no student has tried the quiz yet.
- **There are no “why” questions yet.** Design reasons and trade-offs need the AI milestones.

All numbers are in `docs/04-question-accuracy.md`.

## 13. Questions you may be asked

### Why doesn't an AI write the questions?

An AI can write good questions, but it can't promise that the answer is right. Here the answer is computed from the code, so it can be proven and repeated, and it costs nothing. The AI comes later, for questions that can't be computed, such as “why did you choose MongoDB?”.

### How do you know that a wrong option is really wrong?

The program doesn't rely on a missing link. It computes an over-approximation, which is everything the code could possibly reach. Only what lies outside it can be a wrong option. If the code chooses functions while it runs, the question is dropped.

### Isn't it impossible to analyse a program perfectly?

Yes. In general, no program can decide this for every other program. That is why there is a third answer, “unknown”, and why questions are dropped. The aim is to be right when it speaks, not to speak about everything.

### Why does it change the code instead of working out the effect?

Working out the effect would need a special rule for each kind of change. Rebuilding the map uses the code that already exists and has been tested. The idea is close to *mutation testing*, where small mistakes are put into a program on purpose.

### What does it cost to run?

`must` is a breadth-first search, so it takes time in proportion to the functions and links it visits. `may` is similar, but remembers the neighbours of each node, because many functions share them. The drills cost the most, because each one connects the whole project again. That is why they are limited to 12 per kind.

### Why is the same question always the same?

The id and the order of the options come from a hash of the content. So a test can compare results, and a user can report a question by its id.

### How was it tested without trusting its own code?

With things that share no code with it: the real web frameworks, Python's own parser, and reading the source by hand. The two automatic checks were also given wrong input, to see that they can fail.

### What went wrong, and what was learned?

One question didn't say which of three checks was removed. The computed answer was correct for the program, but not for the reader. So a proven answer is not enough: the wording has to be exact too.

### What would you improve next?

Ask real students to try it and measure which questions teach something. Then add support for Prisma, because many student projects use it.

## 14. Every function, by file {: #reference .new }

The number is the line where the function starts. The files are in `analyzer/src/codetrace/`. Names that start with `_` are only used inside their own file.

::: reference reach.py matching.py questions.py screens.py parts.py drills.py syntax.py quiz.py
