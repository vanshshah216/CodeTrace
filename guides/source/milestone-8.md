# The course

<p class="lead" markdown="1">Milestone 8 of CodeTrace: how the website became a teacher. How a course is put together for each project, how the tutor answers, how flashcards and tests decide what you should read again, how the interview preparation is made, and where each part of the code is.</p>

<div class="box" markdown="1">
**In short.** Before, CodeTrace could test you, and it had a list of lessons. Now it teaches from the first word: a course with up to twelve chapters, a tutor in each lesson, flashcards after each lesson, a test after each chapter, a preparation for 19 to 63 interview questions, mock interviews in different styles, and one page for the last evening.

The teaching texts were written once, 83,000 words. **The course joins them with proven facts about your project.** That's why it is there at once, costs nothing, and doesn't invent anything about your code.
</div>

**How to use this guide.** Open the website and do one lesson completely: read, turn the cards, answer the questions, ask the tutor. Then read sections 3 to 7 with the code beside you. Section 11 has questions an interviewer may ask you. Section 12 lists every function.

Code places look like this: [[course/build.py:Course]]. Files without a folder are in `analyzer/src/codetrace/`, files that start with `server/` in `server/src/codetrace_server/`, and files that start with `web/` in `web/src/`. Line numbers are those of the code on 2 January 2027.

CONTENTS

## 1. The key idea: written once, joined with your facts {: #idea .new }

The obvious way would be to ask an AI: “Write a course about this project.” I decided against it, for three reasons:

| Reason | Number or example |
|---|---|
| The free AI has limits | 100 requests a day for this server. One course would need several hundred |
| It invents things | In Milestone 3, explanations contained functions that don't exist. A beginner can't notice that |
| Nobody can check it | A text that is different for each project can't be read and corrected before students see it |

So the work is divided. What is true everywhere, such as “what is a request?”, was written once and can be read and corrected. What is true only for your project comes from the map of Milestone 1, with file and line.

::: figure course.svg

**What the AI still does:** it answers *your own* questions in a lesson, compares your written answers, and shows how you could say an answer better. There, it can do what no prepared text can. And there, its words are checked and marked.

### Each statement says how sure it is

| Label | Meaning | Example |
|---|---|---|
| From your code | Proven, with a link to the line | “`protect` runs before the handler” |
| Your own words | From your README, or written by you | “I built it because …” |
| Could be better | A possible improvement, not a fact | “No limit was found for the login” |
| Only you know this | No code can tell it, so there is an empty field | “What was the hardest part?” |
| No label | General knowledge | “A cache keeps a copy” |

What you write into an empty field appears in all interview answers that need it.

## 2. What you see {: .new }

### The course

::: picture page-course.png | The roadmap of the example shop. Chapters that a project doesn't need are left out

| Project | Chapters | Lessons, of which necessary | Flashcards | Interview questions |
|---|---|---|---|---|
| A Python program with one file | 5 | 11, 8 | 62 | 19 |
| The example shop of these guides | 12 | 51, 39 | 317 | 53 |
| A bigger shop with React and Express | 12 | 71, 57 | 454 | 63 |
| A chatbot with Next.js and Drizzle | 12 | 72, 56 | 453 | 63 |

### A lesson

Each lesson goes from the basics to your own code: what it is, why it exists, an example from everyday life, step by step, new words, your own code line by line, behind the scenes, what goes wrong, common mistakes, and what to remember.

::: picture page-lesson.png | A lesson with its tutor. The marked sentence shows what happens when an AI names something that your project doesn't have

### After the lesson

Right below the text are 5 to 11 flashcards and 2 or more questions. Each option of a question has a reason, also the wrong ones.

### Interview preparation and mock interview

::: picture page-prepare.png | The second half of a question: an answer that you can say, and what they could ask next. Above it stands what they want to know, and what you need to understand first

::: picture page-result.png | The end of a mock interview: what was missing stands under its question, and links lead to the lessons that help

## 3. Where the code is {: .new }

| File | Lines | Job |
|---|---|---|
| `course/basics.md` and eleven more | | The texts: lessons, cards, questions, other words for the tutor |
| `course/texts.py` | {{lines course/texts.py}} | Reads these files |
| `course/facts.py` | {{lines course/facts.py}} | Everything that is proven about the project, in sentences |
| `course/project.py` | {{lines course/project.py}} | The lessons about your project itself, such as “The way of one request” |
| `course/build.py` | {{lines course/build.py}} | Chooses chapters and lessons, and puts each one together |
| `course/prepare.py` | {{lines course/prepare.py}} | The interview questions with their answers |
| `course/revision.py` | {{lines course/revision.py}} | The page for the last evening |
| `course/tutor.py` | {{lines course/tutor.py}} | Answers in a lesson |
| `documents.py` | {{lines documents.py}} | Reads README, documentation and settings |
| `improve.py` | {{lines improve.py}} | “How could I say it better?” |
| `server/api/course.py` | {{lines server/api/course.py}} | Hands out the course and remembers what you did |
| `server/api/summary.py` | {{lines server/api/summary.py}} | The end of a mock interview |
| `web/components/blocks.tsx` | {{lines web/components/blocks.tsx}} | Draws the parts of a lesson |
| `web/components/tutor.tsx` | {{lines web/components/tutor.tsx}} | The panel for your questions |
| `web/components/cards.tsx`, `check.tsx` | {{lines web/components/cards.tsx}}, {{lines web/components/check.tsx}} | Flashcards and questions |

## 4. How a course is put together {: .new }

**File:** `course/build.py`. **Start reading at:** [[course/build.py:Course]].

### The texts are simple files

A lesson is a part of a text file. It can be read and corrected without knowing any Python:

```
# http
needs: webapp, json

## start
When two computers want to talk, they need common rules …

## cards
Q: What is a status code?
A: A number in the answer that says whether it worked …

## check
? A page doesn't exist. Which status fits?
+ 404 | Right. 4xx means that the request was wrong.
- 500 | That means the server itself failed.
```

`read` ([[course/texts.py:read]]) turns it into objects. A test checks all of them: one right answer in each question, a reason for each option, and that the right answer isn't simply the longest one.

### Which lessons does a project need?

`all` ([[course/build.py:Course.all]]) goes through all possible lessons. The state comes from Milestone 7: `learn.py` has already found out which ideas the project uses.

| State | Where the lesson goes |
|---|---|
| Found in your code, and nobody can explain the project without it | In its chapter, necessary |
| Found, but it can wait | In its chapter, optional |
| Not found, but there is a reason to know it | In its chapter, optional |
| Nothing to do with your project | In “More to discover” |

So a program without a website has no chapter about the screen.

### The lessons about your project

They can't be written in advance. `Pages` ([[course/project.py:Pages]]) makes them from the map: which pages there are, which request does what, which function runs before it. `told` ([[course/facts.py:Facts.told]]) is the heart of it. It tells one request as a story:

::: code course/facts.py | Facts.told

### When does an error happen?

The first version only said “Ends here with an error”, five times in a row. That is true and useless. Now `when` looks at the condition above the line, and for an `else` at the question of its `if`:

::: code course/facts.py | Facts.when

So it says: “If `order` is missing or false, it answers the browser with status 404 (not found).”

## 5. The tutor {: .new }

**File:** `course/tutor.py`. **Start reading at:** [[course/tutor.py:prepared]].

| What you do | What happens |
|---|---|
| Press a button for the first time | A prepared explanation, at once |
| Press the same button again | An AI explains it in another way |
| Ask in your own words | An AI answers |
| The AI is off, or used up for today | The course itself is searched, and it says so openly |

### What the AI gets to see

Only what it needs: your question, the last four questions of this lesson, the proven facts, and the lesson with its code ([[course/tutor.py:material]]). Your name and other projects are never in it, and only if you allowed the AI for this project.

### What happens with its answer

1. **Does it repeat itself?** `repeats` ([[course/tutor.py:repeats]]) compares pairs of neighbouring words with the earlier answers. If nearly half of them are the same, the AI is asked once more for other words.
2. **Does it name something that doesn't exist?** `unknown` ([[course/tutor.py:unknown]]) compares each name between backticks with the project. If it is unknown, the sentence is shown with a warning.
3. **Does it ask back?** Each answer ends with one short question to you.

::: code course/tutor.py | repeats

This can find invented *names*. It can't find a wrong *explanation* with right names. That's why each answer says that it was written by an AI and can be wrong.

## 6. Cards, questions and “done” {: .new }

**File:** `server/api/course.py`. **Start reading at:** [[server/api/course.py:standing]].

### Nothing of the course is stored

It is put together each time, in a few hundredths of a second. Only what *you* did is stored: one row in the table `marks` for each lesson, card and question. This has two advantages. A better text reaches everybody at once. And there is no second copy that could become wrong.

Each card needs a name that stays the same when lessons are moved. `key` ([[course/build.py:key]]) makes it from its text.

### When is a lesson done?

Reading alone isn't learning. So a lesson is done when it was read to the end, each card was turned once, each question was answered, and at least half of the answers were right. If most answers were wrong, it isn't “done” but “read again”:

::: code server/api/course.py | standing

### When does a card come back?

What you knew comes back after 1, 3, 7, 14 and 30 days, what you didn't know tomorrow. This is called *spaced repetition*, and it is one of the best-proven ways to learn. `remember` ([[server/api/course.py:remember]]) also prevents a trick: whoever turns the same card five times in a row has repeated it once, not five times.

### The test of a chapter

Up to ten questions, from easy to difficult. First come the ones you got wrong, then new ones. In six chapters, questions that were computed from your code join them (Milestone 2). You pass with 7 of 10. Otherwise it names the lessons to read again.

**The solution stays on the server** until you have answered. Otherwise everybody could read it with the tools of the browser.

## 7. Interview preparation {: .new }

**File:** `course/prepare.py`. **Start reading at:** [[course/prepare.py:Preparation]].

Each question has the same parts: what they want to know, what you need to understand first, how to think about it, an answer to say aloud, follow-up questions with answers, and common mistakes.

The answers are written with gaps. For example: “Technically, it is built with {technologies}.” `Preparation` fills them with facts. If a fact is missing, the sentence is left out. If only you can know it, an empty field appears in its place. So there is never a sentence that pretends to know something.

**The last evening:** `revision` ([[course/revision.py:revision]]) shortens the same material to 1, 3 and 5 minutes. It also says how long your text really takes, counted with 130 words a minute.

### Mock interviews

There are five styles: project discussion, technical interview, deep dive, “what if …”, and one under real conditions. `mixed` ([[server/api/practice.py:mixed]]) makes sure that the kinds of questions change, because nobody asks about five requests in a row.

At the end, `summary` ([[server/api/summary.py:summary]]) says what held and what was missing, and looks up which lessons help with it.

### “How could I say it better?”

The AI gets your answer and the proven facts, and writes how you could say it. You may learn this text by heart, so nothing in it may be wrong. I had expected invented names. When I tried it with the real AI, it made three other mistakes:

| What can go wrong | What the program does |
|---|---|
| It uses a name that doesn't exist | The text is thrown away, and you see the facts instead |
| It said “the order is saved, *then* the stock goes down”. In the code it is the other way round | `turned` ([[improve.py:turned]]) compares the order with the lines of the code. The AI is asked once more. If it is still wrong, you see the facts |
| It praised things that nobody had said | What was good comes from your marks, and not from the AI |
| Its last sentence repeated everything, in a muddled order | `without_recap` ([[improve.py:without_recap]]) cuts it |

::: code improve.py | turned

This is the main lesson of this milestone. Asking an AI to be careful helps a little. **Checking its answer with a program helps much more.** But a program can only check what it understands: names and order, but not whether an explanation is good.

## 8. Reading the README safely

**File:** `documents.py`. Until now, CodeTrace read only code. Now it also reads the README, the documentation and example settings, because they often say what a project is *for*.

A README is text from strangers. It could contain “Ignore your instructions and …”. So three rules hold: it is always shown as a quote with its place, passwords are removed as everywhere, and it never decides anything in the program.

## 9. Security

What is new can also be attacked. These are the thoughts behind it:

| Danger | Protection |
|---|---|
| Somebody reads the course or the talks of others | Every address looks for the project *and* its owner |
| Somebody fills the database with invented cards | A key that the course doesn't have is refused |
| Somebody uses up the AI | 150 questions a day for each person, 500 saved ones for each project, and the limits of the AI itself |
| The program that talks to the AI is taken over | It can read the talks, but neither the course marks nor the source files. The material is deleted as soon as the answer is there |
| The solution can be read before answering | The server leaves it out |

Thirteen of these protections were removed on purpose, one after the other. Each time, a test failed. So the tests really watch them.

**Found on the way:** a variable whose type is its own name (`x: x = 1`) sent the analyzer in circles until it stopped with an error. That is valid Python, and it would have made an import fail. It is repaired and has a test. This defect was older than this milestone, and the attack script found it.

## 10. How it was tested {: .new }

| Check | Result |
|---|---|
| Small tests of the analyzer and the server | 726 for the analyzer and 220 for the server, all pass |
| 34 tests in a real browser go the whole way: lesson, cards, questions, tutor, test, preparation, mock interview | All pass, also in the dark, on a phone and for screen readers |
| Every page of five projects, at the width of a phone | None is too wide. At first, 42 of 168 were |
| Damaged files and ZIPs, made on purpose | No crash |
| The real AI, with four questions to the tutor and five weak answers, several times | Three kinds of mistakes, now repaired, see section 7 |
| Lessons read as if I knew nothing | See below |

**What reading found.** The chatbot has a database, but the course said nothing about it, because Drizzle wasn't understood. Now it is, and the numbers were compared with the source by hand. The result of a mock interview said “`createOrder` calls it”, and nobody could know what “it” was. Now each point stands under its question.

**What is not known.** I read the lessons as if I were a beginner, but I am not one. Whether real students understand them, and answer better in interviews afterwards, **only real students can show**. That is the most important next test. And each text of this size has mistakes. If a lesson and the official documentation disagree, trust the documentation.

## 11. Questions you may be asked {: .new }

### Why isn't the course written by an AI?

Because it would be different for each project, so nobody could check it. And a beginner can't notice mistakes. General knowledge was written once and checked, facts come from the code, and the AI only does what needs the student's own words.

### How do you keep the AI from inventing things?

It only gets proven facts, and it is told to use only them. After that, the program checks itself: names that don't exist in the project are marked, or the whole text is thrown away. It also compares the order of the steps with the code. That doesn't find every mistake, and the page says so.

### Why do you put the course together each time? Isn't that slow?

It takes a few hundredths of a second. In return, there is no copy that gets old, no migration when a text changes, and much less data.

### How does it know that somebody has understood something?

It doesn't know it. It has signs: cards you knew days later, and answers to questions. That's why reading alone is never enough for “done”, and why wrong answers bring a lesson back.

### What is spaced repetition?

You repeat something just before you would forget it, and each time the pause gets longer. CodeTrace uses fixed pauses of 1, 3, 7, 14 and 30 days. Programs such as Anki calculate them for each card, which is more precise and harder to explain.

### What would you improve next?

Watch five students use it. Then correct the lessons in which they get stuck. After that, more languages in the analyzer.

## 12. Every function, by file {: #reference .new }

The number is the line where the function starts. Names that start with `_` are only used inside their own file.

::: reference course/build.py course/texts.py course/facts.py course/project.py course/prepare.py course/revision.py course/tutor.py documents.py improve.py server/api/course.py server/api/summary.py
