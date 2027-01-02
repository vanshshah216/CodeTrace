# The course

How CodeTrace teaches a project to the person who built it, from the first word to the interview. Built on 2 January 2027. The guide "Milestone 8" explains the code.

## Decisions

| Decision | Why | What it costs |
|---|---|---|
| The teaching texts are written once, by hand | They can be read and corrected before anybody learns from them. An AI would write them anew for each project, and a beginner can't notice its mistakes. The free AI also allows only about 100 requests a day | 83,000 words to keep correct. Two different projects get the same explanation of HTTP |
| Facts about the project come only from the map | Each one has a file and a line | What the analyzer doesn't understand is missing |
| The course isn't stored | It is put together in less than 0.3 seconds. A corrected text reaches everybody at once | Each page does this work again |
| The AI answers only free questions | There, no prepared text can help | Without an AI, the tutor only searches the course, and says so |
| What only the person knows is an empty field | Inventing a reason for a decision would be dangerous in an interview | The answers are incomplete until the fields are filled in |

## What each statement says about itself

| Label | `basis` | Where it comes from |
|---|---|---|
| From your code | `code` | The map, with a file and a line |
| Your own words | `words` | README, documentation, or written by the user |
| No label | `general` | The teaching texts |
| Could be better | `better` | A possible improvement |
| Only you know this | `you` | Nobody yet. An empty field |
| Written by an AI | `ai` | The tutor |
| Please check | `unsure` | The tutor used a name that the project doesn't have |

## Writing a lesson

The texts are in `analyzer/src/codetrace/course/`. `# name` begins a lesson and `## part` a part of it.

| File | What it holds |
|---|---|
| `basics.md` | Eight lessons for somebody who has never programmed |
| `code.md`, `screen.md`, `server.md`, `data.md`, `safety.md`, `design.md`, `work.md` | 53 ideas |
| `tech.md` | 36 technologies |
| `project.md` | The general parts of the lessons about the project itself |
| `tests.md` | Situations for the chapter tests |
| `prepare.md` | Interview questions, with gaps for facts |
| `other-words.md` | Simpler words for lessons about the project |

Tests check every file: each question has one right answer and a reason for each option, each link leads somewhere, each gap has a value, and the right option isn't usually the longest.

## Rules for progress

| Thing | Rule |
|---|---|
| A lesson is done | It was read, each card was turned once, each question was answered, and at least half of the answers were right |
| Read again | At least two answers, and less than half of them right |
| A chapter test is passed | 70 of 100 |
| A card comes back | After 1, 3, 7, 14 and 30 days. What wasn't known comes back tomorrow |

These numbers are common choices and not the result of a measurement.

## What isn't known

- **Whether it works.** No student has learned with it yet. The next step is to watch a few of them, and to compare their answers before and after.
- **Whether each text is right.** They were written by Claude and checked by reading. Nobody else has read them.
- **How good the free AI is as a tutor.** Names that don't exist are marked. A wrong explanation with the right names isn't noticed.
- **How often "How could I say it better?" is wrong.** With the real AI, the last five of five texts were right, after the first ones had told the steps in the wrong order. The program checks names and the order of steps now. Five texts about one request are a try and not a measurement.
