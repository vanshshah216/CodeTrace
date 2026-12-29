# Analyzer accuracy (milestone 1)

Measured on 24 December 2026.

**On six projects it had never seen, 99.7% of the links the analyzer made were correct, and it found 97.9% of the links that independent tools found.**

## How it was measured

A "link" is one call, object creation, component use or decorator, connected to the definition it refers to. The analyzer's links were compared with three tools that share no code with it: the TypeScript compiler, the Java compiler, and Jedi for Python.

There were three rounds of six public projects. Bugs were fixed after each round, so only a round's **first run** is a fair test.

| Round | Correct links | Links found | Fair test? |
|---|---|---|---|
| 2, first run | 2,081 of 2,095 (99.3%) | 2,076 of 2,172 (95.6%) | Yes |
| **3, first run** | **1,814 of 1,819 (99.7%)** | **1,785 of 1,823 (97.9%)** | **Yes** |
| All 18 projects, after fixes | 6,409 of 6,421 (99.8%) | 6,366 of 6,409 (99.3%) | No, tuned on these |

The weakest first run was the Express project in round 2, where only 69% of links were found. The cause was a common pattern that is now supported.

The 12 remaining disagreements were checked by hand. In all of them the compiler stops at a re-export or `export default` line, while the analyzer continues to the real definition. They are still counted as errors above.

## Routes and frontend requests

| Check | Result |
|---|---|
| Routes in 8 projects with an outside list (published API, README, generated client or folder layout) | 145 of 145 found |
| Routes in 9 more projects, against a text search | Same count in 8. In the ninth the analyzer has 25 and the search 24, because the search missed `app.get('*')` |
| Frontend requests in 5 projects, against a text search | Same count in 4. The fifth has 21 against 20, not investigated |
| Database operations, 64 random samples checked by hand | 61 correct. The 3 errors had one cause, now fixed |

These were run after fixes. On first runs, two round 2 projects failed badly: one lost all 19 of its Flask routes, and one lost the `/v1/...` prefixes of its Express routes.

## What these numbers don't show

- **Links found is a best case.** The independent tools can't resolve everything either, especially without a project's libraries installed. If every unresolved call that shares a name with a project function were a real miss, round 3 would drop from 97.9% to about 90%.
- **Python is the weakest language.** Without declared types, calls such as `user.save()` often stay unresolved. They are reported as gaps, not guessed.
- **A matching count is weaker proof than a matching list.** It could hide one missed and one extra item, or a wrong path. In `bulletproof-nodejs` all 6 routes are found but lack their `/api` prefix. They are marked `likely`, not `exact`.
- **Some database support has only small tests.** Django ORM, PyMongo and Sequelize were not in any of the 18 projects.
- **These are mostly well-known, tidy projects.** Student projects may be messier.
- **Crashes were not part of this test.** Milestone 2 tried 10 more unseen projects and one crashed the analyzer, on a variable that is set from itself (`df = df.dropna()`). It is fixed and has a test. The next 6 new projects all ran.
- **Complete flows were only checked by reading examples.** Each part was measured, but not whole paths from screen to database.
