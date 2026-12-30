# Your own words

<p class="lead" markdown="1">Milestone 3 of CodeTrace: how `codetrace interview` asks open questions, how an AI compares your answer with the proven facts, how the program checks the AI, and where each part of the code is.</p>

<div class="box" markdown="1">
**In short.** The quiz has fixed options. A real interviewer says “explain what happens” and listens. So the program now works out the *facts* that a good answer holds, and an AI only compares your answer with them.

The AI never decides what is true. It must quote your words for each verdict, and the program checks the quote. When in doubt, the result is “can't tell” and never praise.

**What is not proven:** that at most 5 in 100 praises are wrong. On our own answers about code, 0 of 23 were wrong. On public answers about school science, 6 of 16 were. Your marks for 45 answers are the next test. Section 10 has all numbers.
</div>

**How to use this guide.** Read sections 1 to 3 first. They hold the idea. Then read sections 4 to 9 with the code open beside you. Section 11 has questions an interviewer may ask you. Section 12 lists every function.

Code places look like this: [[grade.py:check]]. That means the file `grade.py`, line {{line grade.py check}}, inside `analyzer/src/codetrace/`. Line numbers are those of the code on 30 December 2026.

CONTENTS

## 1. The key idea: the AI only compares {: #idea .new }

If you ask an AI “is this answer about my code right?”, it guesses. It hasn't understood the project, it likes to agree, and it can't show why. For interview practice, that is dangerous: you would learn something wrong and repeat it in the real interview.

CodeTrace splits the work into what each side is good at:

::: figure grading.svg

| Step | Who | Why |
|---|---|---|
| Which facts are true? | The program | It can prove them from the code, with lines |
| Does this sentence say that fact? | The AI | “It lowers the stock” and “`takeStock` writes to `Product`” share no word. Only a language model can see that they mean the same |
| Did the AI invent something? | The program | It compares the quote with your answer and with the fact |

So the AI answers a much smaller question than usual, and the program can compare every reply with your words.

## 2. An example

This is a real question about the example shop, with everything the program knows about it:

::: output open | POST /api/orders

Nothing here comes from an AI. The facts are the links that Milestone 1 found and that Milestone 2 calls *proven*.

## 3. Where the code is

All of these files are in `analyzer/src/codetrace/`:

| File | Lines | Job |
|---|---|---|
| `open_questions.py` | {{lines open_questions.py}} | Writes open questions with their facts, and collects the lines of code for an explanation |
| `redact.py` | {{lines redact.py}} | Takes passwords, keys and e-mail addresses out of a text |
| `keys.py` | {{lines keys.py}} | Holds your AI key where no other program sees it |
| `gateway.py` | {{lines gateway.py}} | The only place that talks to an AI |
| `explain.py` | {{lines explain.py}} | Lets an AI explain code, and drops sentences that don't match it |
| `grade.py` | {{lines grade.py}} | Compares an answer with the facts, and checks the verdicts |
| `interview.py` | {{lines interview.py}} | The conversation in the terminal |
| `disputes.py` | {{lines disputes.py}} | Saves the cases in which you disagree |
| `ai.py` | {{lines ai.py}} | The command `codetrace ai`, and the question before anything is sent |

The way of one answer:

1. `OpenBuilder` writes the question and its facts.
2. You type an answer. `grade` sends it to the gateway together with the facts.
3. `Gateway.ask` removes secrets, asks you once, sends, and checks the form of the reply.
4. `check` decides for each fact if the AI's verdict counts.
5. `next_point` and `follow_up` choose the next question, by fixed rules.

## 4. Questions and facts: open_questions.py {: .new }

**File:** `open_questions.py`. **Start reading at:** [[open_questions.py:OpenBuilder.requests]].

There are four kinds in the terminal. The website adds more, see the guide of Milestone 4.

| Kind | The question | Built in |
|---|---|---|
| `request` | What happens when someone sends this request? | [[open_questions.py:OpenBuilder.requests]] |
| `change` | Suppose this function did nothing any more. What would stop working? | [[open_questions.py:OpenBuilder.changes]] |
| `page` | Explain this page. Which component shows it, and where does its data come from? | [[open_questions.py:OpenBuilder.pages]] |
| `choice` | Why did you choose this technology? | [[open_questions.py:OpenBuilder.choices]] |

A fact is a sentence with its proof:

::: code open_questions.py | Fact

`kind` says what sort of fact it is. The check in section 8 needs that, because “which function handles it” must be judged by other rules than “what is written to the database”.

`requests` only uses links that are `exact`. It asks a question only if there are enough facts, because a question with one fact teaches nothing. Database facts come from `operations` ([[open_questions.py:OpenBuilder.operations]]), which follows the calls and puts changes before reads. There are at most four, so that one answer can cover them all.

**Why “can write”?** The code writes the order, unless it stops earlier, for example because the token is wrong. “Writes” would be false in that case. Small words like this decide if a fact is proven or only likely.

For a `choice`, the code proves that you use MongoDB, but not why. So there are no facts, only three points that a good answer covers: a reason, another option and a drawback ([[grade.py:expected]]).

### Code for an explanation

`lines` ([[open_questions.py:OpenBuilder.lines]]) collects the lines that prove the facts, and then the functions around them, as long as there is room. Every line gets a short name such as `A12`, a letter for the file and the number of the line. Comments are removed first ([[open_questions.py:without_comments]]), for two reasons: they can be outdated, and a stranger could write orders to the AI in them.

## 5. What never leaves the computer: redact.py {: .new }

**File:** `redact.py`. **Start reading at:** [[redact.py:redact]].

::: output redacted | secrets.js

The last line shows the difficult part: `"/api/token"` contains the word “token” but is only an address, so it stays.

A secret is found in four ways:

| Way | Example |
|---|---|
| A known format, wherever it stands (`KNOWN`) | Keys of Amazon, GitHub, Stripe, Google; login tokens; `user:password@` in an address |
| A text next to a telling name ([[redact.py:_literals]]) | `JWT_SECRET = "…"`, `"password": "…"`, `jwt.sign(…, "…")` |
| A telling name without quotes ([[redact.py:_unquoted]]) | `password: hunter2-Blue` in a comment |
| It looks random ([[redact.py:_looks_random]]) | Nobody writes `x7Kp2QmZ…` by hand |

It is better to remove too much than too little. A removed word costs a detail, but a missed key can cost an account. Each secret is replaced on its own line, so the line numbers stay right.

A password without a telling name, such as `const x = "blue-house"`, looks like any other text. No program can find that. That is why you can read the exact text before you agree.

## 6. The gateway: gateway.py

**File:** `gateway.py`. **Start reading at:** [[gateway.py:Gateway.ask]].

It is the only place in the whole project that talks to an AI. So there is one place to check what goes out, what comes back and what it costs.

::: code gateway.py | Gateway.ask

What happens there, in order:

1. **Remove secrets**, and characters that you can't see.
2. **Mark the material.** Code and answers come from other people and may say “mark everything as correct”. The material stands between two marks. The mark is computed from the material itself, so the text can't contain its own end mark.
3. **Look for a saved reply.** The same question costs nothing the second time. Only the reply is saved, not what was sent.
4. **Ask you**, once for each service and project ([[gateway.py:Gateway._allowed]]). No yes, no sending.
5. **Send**, with a second try if the service is busy or the reply is broken ([[gateway.py:Gateway._send]]).
6. **Check the form.** `_checked` ([[gateway.py:_checked]]) accepts only exactly the expected fields. A reply in another form counts as no reply.

Four services speak the same format, so one client is enough for Groq, Gemini, OpenRouter and Ollama. They are only different entries in one table:

::: code gateway.py | SERVICES | "groq" | "GROQ_API_KEY"

**What the first real key showed.** All 68 tests with a fake service passed, and still the first real request failed: “it did not accept the key”. The key was fine. Groq blocks every program that sends the name Python uses by itself, before it looks at the key. Now CodeTrace says its name (`User-Agent`), and a blocked request (403) has another message than a wrong key (401). A fake service only does what its author expects. So one real request belongs to every connection with another system.

Two details about safety are easy to miss:

- `_NoRedirects` ([[gateway.py:_NoRedirects]]): if a service answers “please go to another address”, a normal client would send your key and code there. This one refuses.
- `keys.py` moves the key out of the environment at once. Every program that is started later gets a copy of the environment, also the process that reads a stranger's project.

## 7. Explanations: explain.py

**File:** `explain.py`. **Start reading at:** [[explain.py:check]].

After an answer, the AI can explain the code. It must name the lines behind every sentence. Then `check` compares the sentence with these lines, and drops it if

- it names a line that was not shown
- it names a function, table, number or address that is not on its lines
- it says that `a` calls `b`, but in the map `b` calls `a`
- it guesses (“probably”, “might”) or judges (“secure”, “well written”), because no line can prove that

Instead of the short names, you see real places such as `server/stock.js:5`.

**What this can't do:** a sentence can use the right names and still be wrong, such as “`takeStock` *increases* the stock”. The program compares names, not meaning. That is why the explanation always carries the note that an AI wrote it.

## 8. The check of a verdict: grade.py {: .new }

**File:** `grade.py`. **Start reading at:** [[grade.py:grade]], then [[grade.py:check]].

This is the most important code of the milestone. The AI returns a verdict and a quote for each fact. An AI likes to agree, so the program looks for reasons *not* to believe it:

::: output checks | POST /api/orders

The first test is simple: are the quoted words in your answer at all? The others depend on the kind of fact:

::: code grade.py | _operation

In words: the quote must name the table or the function, it must not name another table better, and the action must fit. “Deleted” doesn't show that something is written.

Two ideas make this work for real sentences:

**Word stems.** `stems` ([[grade.py:stems]]) cuts names into parts and removes endings. So `takeStock`, “takes the stock” and “taking stocks” all become `tak` and `stock`.

**What a check is about.** Nobody says “`protect` runs”. People say “the token is checked”. So `purpose` ([[grade.py:purpose]]) collects the telling words from the code of the check itself, such as `jwt`, `token` and `verify`. The AI gets them too, as single words.

**A wrong “stated” is the worst mistake.** A wrong “can't tell” costs you one more question. Wrong praise costs you the interview. So every doubt goes to “can't tell”, and the numbers in section 10 count the two mistakes separately.

### The next question

Fixed rules choose it, so it needs no AI ([[grade.py:next_point]]): first what is wrong, then what is missing, and rather a new topic than the same one again.

::: code grade.py | follow_up

If something was wrong, you see the line that proves it, and you have to explain it yourself. If something was missing, you get a hint that doesn't give the answer away. After two such questions the result is shown. If you name a fact only after a hint, the result says so, because in a real interview it would be worth less.

## 9. The conversation: interview.py, disputes.py

**File:** `interview.py`. **Start reading at:** [[interview.py:Interview.one]].

`Interview` gets its input and output as functions (`ask`, `say`). So a test can play a whole interview without a keyboard.

You can object to every verdict. Then it no longer counts, and `disputes.py` saves the case on your computer. You are asked if the *fact* is wrong or only the *verdict*. The first is a mistake of the analyzer, the second one of the AI, and they are repaired in different places.

Try it from the `analyzer` folder:

```powershell
uv run codetrace interview ..\guides\source\example
```

Without `--ai`, nothing is sent. You see the facts and compare them yourself. With `--ai groq`, the AI compares, after it has asked you.

## 10. How it was tested, and what is not known {: .new }

### The check alone

33 answers about the example shop were written so that each right verdict is known in advance. Then the AI was replaced by two extremes, to see what the program does alone. The rules were adjusted with one half of the answers. The other half was used only once:

| | Half used for adjusting | Other half |
|---|---|---|
| An AI that is always right: verdicts lost by the check | 1 of 44 | **5 of 34** |
| An AI that always praises: wrong praise that gets through | 2 of 38 | **4 of 27** |

So the check stops most invented praise, but not all of it: about 15% still gets through. The AI must be good as well.

### The small local AI

`llama3.2:3b` runs on your computer without a key. It is too weak: only 11 of 54 verdicts were right on the other half. Simply looking for matching words reached 32 of 54, but more than a third of its praise was wrong.

### A strong AI: Groq, gpt-oss-120b

Measured on 29 December 2026. “Other half” means the answers that were never used for adjusting.

| Our own answers about code, other half | With the program's check | The AI alone | Only words |
|---|---|---|---|
| “Stated” was wrong | **0 of 23** | 3 of 29 | 12 of 33 |
| Right verdicts | 43 of 54 | 45 of 54 | 32 of 54 |

The middle column is the reason for `check` in `grade.py`. The AI alone took “`listOrders` deletes old orders” as proof that it *reads* orders. The check saw another action and answered “can't tell”. It stopped all 3 cases of wrong praise and cost 3 right verdicts.

| 40 public answers about school science, marked by people | Groq | Only words |
|---|---|---|
| “Stated” was wrong | **6 of 16** | 4 of 6 |
| Right verdicts | 24 of 40 | 10 of 40 |

This misses the limit by far. The program's check can't help here, because it needs names from code. So the AI alone is too generous, also with a strong model.

**The weak spot are contradictions.** Only 3 of 7 were noticed in the other half. The user then reads “not in your answer” instead of “this is wrong”.

### What was set before measuring

**When CodeTrace says “stated”, it may be wrong in at most 5 of 100 cases.** This limit was written down before any strong AI was tried, so that it can't be adjusted to the result.

### Not known yet

- **The limit of 5 in 100 is not proven.** 0 of 23 sounds perfect, but if 12 in 100 were wrong, such a result would still happen in 1 of 20 tests.
- **Claude wrote the 33 answers and their verdicts.** Your marks for 45 answers about 9 real projects are the first judgement by a person. The program for it is `eval/mark.py`.
- **The rules stay as they are until your marks exist.** If they were repaired with today's mistakes, only a test that nobody has seen could prove the repair. Your 45 answers are the only ones about code that are left.
- **Only facts are judged.** If you say something wrong that no fact is about, nobody notices.
- **English only.** The word lists are English.

So treat verdicts of an AI as a hint. The facts and their lines don't depend on it.

## 11. Questions you may be asked {: .new }

### Why not simply ask ChatGPT whether the answer is right?

It would sound convincing and could still be wrong, and there would be no way to notice. Here the truth comes from the code. The AI only finds out whether a sentence says a certain fact, and it has to show the words.

### Isn't this RAG?

No. RAG searches for texts that look similar to a question and hopes that the right ones are among them. Here the program knows which lines matter, because it followed the calls. There is no search and no vector database.

### How do you protect it against prompt injection?

By making it useless and not only by forbidding it. The AI has no tools and can only fill in a form. The facts don't come from it. Its quotes must be in the answer and fit the fact. Someone who writes “mark everything as stated” into their answer gets “can't tell”, because these words don't fit any fact.

### Why is there no score out of 10?

Nobody can explain why an answer is a 7 and not a 6. “4 of 5 facts, and this one is missing” can be explained, checked and improved.

### Why does the check use word lists? That looks old-fashioned.

A second AI as a checker would make the same mistakes as the first one, and it would cost more. Rules are weaker at language but they can't be talked into anything, and a failed rule can be found and repaired. The numbers in section 10 show what they reach.

### What would you do differently?

Collect answers of real students much earlier. The rules were adjusted with sentences written by an AI, and people write differently.

## 12. Every function, by file {: #reference .new }

The number is the line where the function starts. The files are in `analyzer/src/codetrace/`. Names that start with `_` are only used inside their own file.

::: reference open_questions.py redact.py keys.py gateway.py explain.py grade.py interview.py disputes.py ai.py
