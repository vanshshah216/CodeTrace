# Question accuracy (milestone 2)

Measured on 24 December 2026.

**On six new projects, all 210 answer keys that needed checking were right.** The goal was three projects with no wrong key.

An earlier test on other new projects found 1 wrong key in a sample of 95. The cause was fixed before the test above.

## What is asked

| Kind | Example | Skill |
|---|---|---|
| Handler | Which function handles this route? | API |
| Full path | This file says `/:id`. What does a client request? | Architecture |
| Matching | Two routes fit this URL. Which one gets it? | API |
| Checks | Which functions run before this handler? | Security |
| Request | Which backend route does this button lead to? | Architecture |
| Data change | Which models can this request change? | Data |
| Callers | This function changes. Which others must change too? | Change |
| Sequence | Put the steps of one request in order | Architecture |
| Drill: route order | This route moves up. What breaks? | Debugging |
| Drill: renamed path | A path is renamed. Which screens lose their route? | Debugging |
| Drill: removed check | A login check is removed. Which requests are now open? | Security |
| Drill: changed line | One line was changed. Which one? | Debugging |

No AI is used, and the project's code is never run.

## Results on projects it had never seen

The code was frozen before each round. Only first runs are counted.

| | Round 1 | Round 2, after fixes |
|---|---|---|
| New projects | 10 | 6 |
| Crashed | 1 | 0 |
| Stopped for taking too long | 1 | 0 |
| Questions made | 351 | 269 |
| Keys checked by hand | 95, a random sample | 210, every question except "changed line" |
| **Wrong keys** | **1** | **0** |

- **The wrong key** was a "removed check" drill. The code used the check three times, and the question didn't say which one was removed. Three of the 351 questions had this flaw. The drill now shows the code after the change.
- **"Changed line" needs no check.** The program makes the change itself, so it knows the line.
- **Both failures in round 1 are fixed.** The project that took too long has 303,000 lines and now takes just under a minute.

## Checks against independent tools

These ran on the final code, and include projects used while building it.

| Check | Questions | Wrong |
|---|---|---|
| Routing keys against the real Express, FastAPI and Flask, with the project's routes rebuilt around empty handlers | 336 | 0 |
| "Callers" keys against Python's own parser | 96 (480 options) | 0 |
| "Data change" keys in three shop projects, read by hand | 38 | 0 |

The first two checks were also given deliberately wrong input, to confirm that they report errors.

The automated tests include about 50 ways to hide a function call, such as passing it through a constructor or choosing it from a table. Writing them exposed several gaps in how wrong options were proven. All are fixed.

## Nine more kinds, added on 30 December 2026

Almost all questions above start from a request to a server. A project that reads a hosted database directly had hardly any: one real project got 5 quiz questions. Nine new kinds ask about pages, tables, components, effects, replies, settings and packages. The same project now gets 64.

| Check | Result |
|---|---|
| About 90 random samples from 27 projects, compared with the code by hand | No wrong key. Clumsy or too easy ones were repaired |
| 40 samples after the repairs | No wrong key |
| A small website whose answers were worked out by hand first | Its tests pass |

This is weaker proof than the two rounds above, because these projects had been used before, and no independent tool has checked the new kinds.

## What these numbers don't show

- **No second person has checked the keys.** Claude built the generator and also checked the keys against the source. A research paper would need independent reviewers.
- **Zero errors in 210 is not proof of zero.** If the questions were a random sample, the true error rate could still be up to about 1.4%. The six projects are also small.
- **Some projects get few or no questions.** Across the 18 projects from milestone 1 there are 1,289 questions, but one project gets none and one gets a single question. Both load their routes in ways the analyzer can't prove.
- **“Data change” questions are rare.** They appeared in 3 of those 18 projects. Prisma, raw SQL and most SQLAlchemy projects get none, because a hidden change can't be ruled out.
- **Spring routing was not tested against the real framework.** That covers 62 questions. The Spring keys in both rounds were read by hand instead.
- **Right is not the same as useful.** Many questions are easy, and nobody preparing for an interview has tried them yet.
- **The deeper questions are still missing.** Why a design was chosen, how it would scale and what could be better need the AI milestones.

## Repeat it

The commands are in [the analyzer's README](../analyzer/README.md#tests-and-accuracy).
