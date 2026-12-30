# Milestone 3: AI gateway and grading

**Status (29 December 2026): built and measured with a strong AI. The goal of 5% is not proven.** On our own answers about code, no praise was wrong (0 of 23). On public answers about school science, 6 of 16 were. See [stage 1](#stage-1-as-built), [stage 2](#stage-2-as-built) and [stage 3 as built](#stage-3-as-built). Of stage 4, only the comparison with a person's marks is missing. See [the results](#groq-gpt-oss-120b).

## Goal

The quiz has fixed options. A real interviewer asks "explain what happens when an order is placed" and listens. Milestone 3 adds such open questions and judges written answers, without trusting an AI about what is true.

## The main idea

**The analyzer knows the facts. The AI only compares.**

Take the example shop and the question "What happens when someone sends `POST /api/orders`?". The map already proves four facts:

1. `protect` runs first.
2. `createOrder` handles the request.
3. It writes an `Order`.
4. It also changes the stock through `takeStock`.

The AI gets these facts and the answer. For each fact it gives one of four verdicts, and it must quote the words that show it:

| Verdict | Meaning |
|---|---|
| Stated | The answer says this |
| Contradicted | The answer says something else |
| Missing | The answer doesn't mention it |
| Can't tell | It is unclear |

The program then checks the quote. If those words aren't in the answer, the verdict becomes "can't tell". The user sees "3 of 4 facts covered", with the proof lines, and no score out of 10. An AI can't explain why something is a 7 and not a 6.

## Three kinds of question

| Kind | Example | Who knows the answer |
|---|---|---|
| Explain a request | What happens when someone sends `POST /api/orders`? | The map |
| Explain a change | What stops working if `takeStock` is removed, and why? | The map |
| Explain a choice | Why did you choose MongoDB? | Only the user. The AI gives feedback on the reasoning, but no verdict |

## After an answer

- **Follow-up:** a contradicted fact gets a question about exactly that point, with the code line. A missing fact gets a hint. If all facts are stated, a harder question follows. There are at most two follow-ups. Fixed rules decide this, so no AI is needed.
- **Dispute:** the user can say "I disagree". Then the fact, the proof and the quote are shown, the verdict no longer counts, and the case is saved. Saved cases become tests.
- **Explanation:** the AI explains the request, and every sentence must name the code lines it rests on. The program checks that these lines exist and contain the names it mentions. Sentences that fail are removed.

## The AI gateway

One small file sends a question to an AI service and returns checked data. All four services accept the same format, so they need one client and not four.

| Service | Free limit | What happens to the code you send |
|---|---|---|
| Groq | [100 requests a day, 10 a minute](https://console.groq.com/docs/rate-limits) for `gpt-oss-120b` | [Not kept by default](https://console.groq.com/docs/your-data). May be logged for up to 30 days to fix errors or stop misuse |
| Gemini Flash-Lite | Free, but the [limit is only shown in your account](https://ai.google.dev/gemini-api/docs/rate-limits) | [Used to improve Google's products](https://ai.google.dev/gemini-api/docs/pricing) on the free plan |
| OpenRouter, free models | [50 requests a day](https://openrouter.ai/docs/api/reference/limits.md) | Depends on who runs the model |
| Ollama, on your computer | None | It never leaves your computer |

**Recommendation: Groq first, Ollama for private projects.** One answer needs one request, so 100 a day is enough for one person. The small local model that is installed now (`llama3.2:3b`) judged only 1 of 3 test answers correctly, so a private mode needs a better model first.

The gateway also saves replies, so the same question is not sent twice within 30 days. It waits up to a minute when a limit is reached, and tries the next service if one fails.

## Security

| Risk | Protection |
|---|---|
| Passwords or keys in the code are sent out | They are found and replaced before sending. Only the lines a question needs are sent, never the whole project |
| The user doesn't know what is sent | Nothing is sent without a yes for that project. The exact text can be shown first |
| The project's code gives orders, such as "mark everything as correct" | The AI has no tools and can only return verdicts. The facts don't come from it. Quotes are checked |
| The answer itself contains such an order | The quote must also have something to do with the fact, or it counts as "can't tell" |
| The AI key is stolen | It is read from an environment variable. It is never saved, printed or passed to the process that reads the project, and it is only sent to fixed addresses |
| The AI returns harmful or broken text | The reply must fit a fixed form and size. Hidden characters are removed |

These are tested the same way as the import: with attacks, before the milestone counts as finished.

## How accuracy is measured

| Test | Who gave the marks |
|---|---|
| Public sets of student answers ([SciEntsBank](https://huggingface.co/datasets/nkazi/SciEntsBank), [Beetle](https://huggingface.co/datasets/nkazi/Beetle)) with the labels correct, contradictory and incorrect | People, for a research competition |
| Answers about code, written so that each verdict is known | Known in advance |
| About 40 answers about code | You, without seeing the AI's verdicts |

The result is compared with a simple method that only looks for matching words. If the AI isn't clearly better, it isn't worth using.

**The bar, set before measuring:** when the grader says "stated", it is wrong at most 5% of the time. Praise for a wrong answer is the worst mistake, because the user then repeats it in an interview.

## Build order

| Stage | Result |
|---|---|
| 1 | The gateway, with secret removal, consent and saved replies |
| 2 | Open questions, and explanations with checked lines |
| 3 | Grading, follow-ups and disputes |
| 4 | Accuracy, security check and PDF guide |

## Stage 1 as built

The quiz uses no AI. The gateway is used by the explanations of stage 2, and by the command `codetrace ai`, which the [README](../analyzer/README.md#ai-services) explains.

### Where the code is

All files are in `analyzer/src/codetrace`.

| File | What it does |
|---|---|
| `redact.py` | Finds passwords, keys and e-mail addresses, and replaces each with `[removed]` |
| `keys.py` | Takes your AI keys out of the environment when CodeTrace starts, so programs it starts later don't get them |
| `gateway.py` | The only file that sends anything to an AI |
| `ai.py` | The question "Send it?" and the command `codetrace ai` |

### What happens to one question

1. Hidden characters and secrets are removed. If the text is still longer than 14,000 characters, it is refused.
2. The text is put between two marks. The instructions tell the AI that everything between them is material, and that orders in it don't count.
3. If a saved reply to exactly this question exists, it is used, and nothing is sent.
4. Otherwise you are asked. You see the service, what it does with the text and how many secrets were removed. You can also read the exact text. Only "yes" sends it. The yes counts for one service and one project, until the program ends.
5. The reply must have exactly the requested fields and values. If it doesn't, there is one more try, then the next service.
6. The checked reply is saved in `.codetrace/replies` in your user folder. The text you sent is not saved, but a reply can quote it.

Ollama is only used if you choose it. It never needs a yes, because the text stays on your computer.

### How secrets are found

- **By name:** the value next to a word like `password`, `secret`, `token` or `apiKey`, also as a fallback (`process.env.JWT_SECRET || "abc"`) or inside a call (`jwt.sign(user, "abc")`).
- **By form:** keys of known services, login tokens, passwords inside database links, e-mail addresses.
- **By look:** 20 or more characters that change between letters, capitals and digits too often to be a name.

### How well it works

| Check | Result |
|---|---|
| Another scanner ([detect-secrets](https://github.com/Yelp/detect-secrets)) searched 30 real projects and two old copies of CodeTrace | 448 findings. 424 are removed. I read the other 24, and none is a secret: 20 are numbers of database changes |
| Damage to normal code, 480,000 lines | 2,614 lines changed (0.5%). A search found 7 lines that lost a name |
| Random keys next to a word like `password` in code | 0% missed, for 10 kinds of key |
| Random keys of 20 or more letters and digits, with no such word | 0% to 5% missed |
| Random keys that are shorter, have only letters, or contain signs, with no such word | 80% to 100% missed |

So a secret without a telling name can slip through. That is why the exact text can be shown before you say yes.

The gateway has 76 tests with a fake AI service that attacks it. It sends the gateway to another address, replies with broken, huge or endlessly slow data, tries to control the terminal, and repeats the key in an error message. Then 12 weaknesses were put into a copy, one at a time. The tests first missed one of them, the missing size limit. That test was repaired, and now all 12 are found.

### What is not proven yet

- **Only Groq was used with a real key** (29 December 2026). The first request failed, although all tests with the fake service passed: Groq blocks programs that send Python's own name, before it looks at the key. Now CodeTrace sends its name. Gemini and OpenRouter were only asked with a made-up key, and refuse it as they should.
- **The local model is too weak.** `llama3.2:3b` answered correctly in form, but judged 3 of 4 tiny examples right, and got the example in `codetrace ai test` wrong every time.
- **Orders hidden in the code** can still influence a verdict. The marks help, but the real protection is the check of quotes in [stage 3](#stage-3-as-built).
- **Your AI key** is hidden from the process that reads a project. But any program that you run yourself could still read it from CodeTrace's memory.

## Stage 2 as built

The new command is `codetrace interview`. It asks an open question, you answer in your own words, and then it shows the facts that the code proves. With `--ai groq` (or another service), an AI can also explain the code. Since stage 3 it does this when you type `E` after a result. The [README](../analyzer/README.md#interview) lists the options.

### Where the code is

| File in `analyzer/src/codetrace` | What it does |
|---|---|
| `open_questions.py` | Builds the questions, their proven facts, and the lines of code an explanation needs. No AI |
| `explain.py` | Asks the AI for an explanation and checks every sentence |
| `interview.py` | The command: asks, shows the facts, shows the explanation. Stage 3 added the grading |

### Where the facts come from

Facts come from the map of Milestone 1, and only from links that are `exact`. For `POST /api/orders`, the program follows the request from the route to the functions and tables it can reach. Each fact keeps the lines that prove it. If there are too few proven facts, the question is not asked.

Three rules keep the facts fair:

- **"Can", not "does".** "`createOrder` can write to `Order`" is proven. Whether it happens on every request is not.
- **One function for `GET` and `POST`.** Form pages often work like this, and usually only the `POST` changes data. So only the `POST` is asked about.
- **The list may be incomplete.** The program says so, because the analyzer can miss a link.

### What happens to one explanation

1. The AI gets the topic, the proven facts and up to 8,000 characters of code. Every line has a number. Comments are removed first, because they can be outdated or hold orders to the AI. Secrets are removed too.
2. It must return sentences, each with the numbers of the lines it rests on.
3. The program checks each sentence. It is dropped if:
   - a cited line doesn't exist, or the lines come from too many places
   - a name, number or quoted text is not in the cited lines or their function
   - it says that A calls B, but the map proves only the opposite
   - it names nothing from the code, guesses ("probably", "would"), or judges ("secure", "perfect")
4. You see the sentences that are left, with their places in the code, and how many were dropped.

**This check compares names, not meaning.** "`createOrder` deletes the `Order`" would pass if both names are on the cited lines. That is why the proven facts come first, and the explanation says that its meaning can be wrong.

### How well it works

I took 1,077 proven sentences from 21 real projects and made each one wrong in several ways:

| Sentence | Dropped |
|---|---|
| Unchanged, so it should stay | 5% |
| With an invented name or number | 100% |
| With a function from elsewhere in the project | 99.8% |
| Caller and called function swapped | 100% |
| Cites lines from another file | 93% |
| **Right names, wrong meaning** ("..., unless the user is an admin") | **5%, the same as for right sentences** |

Then the small local model (`llama3.2:3b`) explained 10 questions about 10 real projects, and I compared its 37 sentences with the code:

| | Kept | Dropped |
|---|---|---|
| Right | 22 | 13 |
| Wrong | 1 | 1 |

So the check costs many right sentences, mostly ones without any name, such as "The server updates the data". 37 sentences are too few for a reliable rate, and Claude judged them, not an independent person. The check was also improved while reading some of them, so it may do worse on new projects.

I also read 40 random facts next to their proof lines. All were true, but one was unfair: it was about a form page with `GET` and `POST`. That led to the rule above.

### Security

| Check | Result |
|---|---|
| 80 tests, many with a fake AI that lies, cites lines it never saw, or sends far too much | All pass |
| 19 weaknesses put into a copy, one at a time | At first 3 were missed. One was code that was not needed, and two needed better tests. Now all 19 are found |
| About 5,000 damaged files, projects and ZIP files, and code made to run for hours | Nothing got through |
| A misled AI tries to pass on a web address or praise | Two ways worked at first: names in other alphabets, and praise next to a real name. Both are closed |

### What is not proven yet

- **A wrong sentence with real names can pass**, also if an order hidden in a project asks for it. Praise in other words can pass too, and so can a web address that is written like normal words ("evil .com").
- **No online service was used**, because there is no key yet. All results above come from the small local model. It needs 30 to 90 seconds for one explanation.
- **Some facts are missing.** For example, `db.session.add(Note())` is seen as a write, but not to which table, so it isn't listed.

## Stage 3 as built

`codetrace interview --ai groq` now compares your answer with the proven facts. Without `--ai` nothing changed: you see the facts and compare them yourself.

### Where the code is

| File | What it does |
|---|---|
| `src/codetrace/grade.py` | Sends the answer and the facts to the AI, checks each verdict, and picks the next question |
| `src/codetrace/disputes.py` | Saves, shows and deletes the verdicts you disagree with |
| `src/codetrace/interview.py` | The conversation: question, answer, follow-ups, result, "I disagree" |
| `eval/answers.json` | 33 answers about the example shop, with the right verdict for each fact |
| `eval/check_grading.py`, `check_public.py` | Measure the grading with our own and with public answers |
| `eval/measure.py` | Runs both in the right order, and stops before the test answers if the practice answers go badly |

### What happens to one answer

1. An empty answer is "missing" everywhere, and nothing is sent.
2. The AI gets the question, the numbered facts and your answer. It gets no lines of code. For a check such as `protect`, it also gets single words from its code, such as `jwt` and `verify`, because people say "the token is checked" and not `protect`.
3. For each fact, it returns a verdict and the words of your answer that show it.
4. The program checks each verdict. It becomes "can't tell" if:
   - the quoted words are not in your answer, or are longer than 250 characters
   - they don't fit the fact, for example because they name another function, another table, or "delete" when the code writes
   - they contain "no" or "not", but the verdict is "stated"
   - the AI gave no verdict for the fact, or two different ones
5. You see "You covered 3 of 4 proven facts", with your words and the lines of code. The line also says how many of them you only named after a hint.

For a decision ("Why did you choose MongoDB?") no code can prove an answer. There the AI only looks for a reason, another option and a drawback.

### Follow-ups and disputes

Fixed rules pick the follow-up, so it needs no AI:

- First comes what you got wrong. You see the line of code that proves it, and the question what it tells you.
- Then comes what is missing or unclear, the database first. The hint doesn't give the answer away.
- After two follow-ups the result is shown. If your first answer was complete, a harder question follows: what if one of these functions did nothing any more?

If you type `D 2`, number 2 no longer counts. You say if the fact itself is wrong or only the verdict, because the first is a mistake of the analyzer and the second one of the AI. `codetrace ai disputes` lists these cases, so that they can become tests. That step is done by hand.

### How well the check works

Here the AI is replaced by two extremes, to see what the program's check does alone. The **always-right AI** knows every correct verdict. The **flattering AI** says "stated" about everything and picks the best-fitting words of the answer. The rules were adjusted with one half of the answers. The other half was used only once, at the end.

| | Half used for adjusting | Other half |
|---|---|---|
| Right verdicts lost (always-right AI) | 1 of 44 | **5 of 34** |
| Wrong praise that gets through (flattering AI) | 2 of 38 | **4 of 27** |

**The right column is the honest one: about 15% of the wrong praise gets through.** So the check alone doesn't reach the bar of 5%. It lowers the damage, but the AI has to be good as well.

I also used 1,433 facts from 21 real projects, with a short sentence for each that a program wrote. The right sentence was never lost. When a fact was left out of the answer, the other sentences were wrongly accepted for it in 3 of 1,433 cases. These sentences are simpler than what people write, and the rules were adjusted with them.

### The small local model

`llama3.2:3b` graded the same answers. "Only words" is the simple method that looks for matching words.

| | Half used for adjusting | Other half |
|---|---|---|
| Right verdicts, local model | 20 of 74 | 11 of 54 |
| Right verdicts, only words | 43 of 74 | 32 of 54 |
| "Stated" was wrong, local model | 0 of 5 | **1 of 4** |
| "Stated" was wrong, only words | 17 of 47 | 12 of 33 |

The local model is too weak. It often quotes the facts instead of the answer, and the check turns that into "can't tell". So it rarely praises, but it also misses most of what is right. Nine "stated" verdicts are far too few to say anything about the bar of 5%.

Only looking for words is no solution either: more than a third of its praise is wrong, and it can't notice a contradiction.

### Groq, gpt-oss-120b

Measured on 29 December 2026 with one command, `eval/measure.ps1`. The order was fixed before: first the practice answers, and the rest only if those go well. Nothing was changed after the first result.

**Our own answers about the example shop.** The other half was never used for adjusting:

| | Half used for adjusting | Other half |
|---|---|---|
| "Stated" was wrong, with the program's check | 0 of 31 | **0 of 23** |
| "Stated" was wrong, the AI alone | 1 of 33 | **3 of 29** |
| "Stated" was wrong, only words | 17 of 47 | 12 of 33 |
| Right verdicts, with the program's check | 60 of 74 | 43 of 54 |
| Right verdicts, the AI alone | 61 of 74 | 45 of 54 |
| Right verdicts, only words | 43 of 74 | 32 of 54 |
| Contradictions noticed | 6 of 8 | **3 of 7** |

**The check earns its place.** On the other half it stopped all 3 cases of wrong praise, and cost 3 right "stated" verdicts. For example, the AI took "`listOrders` deletes old orders" as proof that it *reads* orders. The check saw another action and said "can't tell".

**Public answers.** 40 answers of real students about school science, 10 for each mark that people gave them:

| | Groq | Only words |
|---|---|---|
| Right verdicts | 24 of 40 | 10 of 40 |
| "Stated" was wrong | **6 of 16** | 4 of 6 |

This misses the goal by far. Two of the six were marked "partly correct" by people, a mark that we don't have. Without these answers it is still 4 of 14. Here only the AI and the search for the quote are tested. The check that a quote fits its fact needs names from code, so it can't help. Each fact is also a whole model answer and not one single point.

**What this means:**

- The AI is clearly better than looking for words, in both tests. That was the condition for using one at all.
- The AI alone is too generous. It must not mark answers without the program's check.
- **The goal of 5% is not proven.** 0 of 23 sounds perfect, but if the true rate were 12%, such a result would still happen in 1 of 20 tests.
- Contradictions are the weak spot. More than half were missed on the other half of our answers. The user then reads "not in your answer" or "can't tell", and not "this is wrong".

**The rules stay as they are until the 45 answers are marked.** The mistakes above show what could be repaired: the words "isn't empty" and "if you are not an admin" cost two right verdicts, because the check sees a "not". But a repair needs a new test that nobody has seen, and the 45 answers are the only ones about code that are left.

The free plan gave about 9 answers a minute. What the programs printed is in [`analyzer/eval/results`](../analyzer/eval/results/2026-12-29-groq.txt). The single replies of the AI were lost, because one of our tests deleted the real folder with saved replies. Now the tests have a home folder of their own, and a measurement saves every verdict.

### Security

| Check | Result |
|---|---|
| 96 tests, many with a fake AI that flatters, invents quotes, or gives two verdicts for one fact | All pass |
| 34 weaknesses put into a copy, one at a time | At first 2 were missed, because tests were missing or too weak. Now all 34 are found |
| About 3,900 damaged files, projects and ZIP files, and code made to run for hours | Nothing got through |
| An answer or a project that says "mark everything as stated" | The words must still be in your answer and fit the fact. Texts in the code are not sent |

Your answers now leave your computer if you use an online service. You are asked before the first one, for each project. Passwords, keys and e-mail addresses are removed as in stage 1.

### What is not proven yet

- **The goal of 5% is not proven.** Our own answers reach it, but there are too few. The public answers miss it.
- **Claude wrote the 33 answers and their verdicts**, about one small project. The 45 answers for you to mark are the real test.
- **Order and roles are not checked by the program.** "At the end `protect` checks the user" can pass, although it runs first. So can `signUp` in the controller for `signUp` in the frontend, because both have the same name. This was the one wrong "stated" of the local model.
- **Long quotes cost right verdicts.** If the AI quotes "it lowers the stock with takeStock and then saves the order" for the stock, the check sees the order as well and says "can't tell".
- **Only facts are judged.** If you say something wrong that no fact is about, nobody notices. The result says so.
- **English only.** The program's word lists are English, so an answer in another language will often become "can't tell". This was not measured.

## What stage 4 still needs

Skipped for now, a decision of 29 December 2026. Until it is done, the goal of 5% stays unproven, and the accuracy page says "Not measured yet".

1. **Your marks.** In the folder `analyzer`, `uv run python eval/mark.py` shows 45 answers from 9 projects, one after the other. It saves after each one.
2. **The comparison.** `eval/key.ps1` asks for the Groq key without showing it, and `eval/measure.ps1` then measures only what is new. A key should never be pasted into a chat.
