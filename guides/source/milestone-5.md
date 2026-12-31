# The website

<p class="lead" markdown="1">Milestone 5 of CodeTrace: what people see. How the pages are built, where their data comes from, how a stranger's code is shown safely, and where each part of the code is.</p>

<div class="box" markdown="1">
**In short.** The website has 22 pages, made with Next.js, React and TypeScript. It holds no knowledge of its own: everything it shows comes from the API of Milestone 4.

One rule shapes the whole design: **the yellow marker means “this line proves it”**. Every statement about your code stands next to its line, and one click opens the file at that place.
</div>

**How to use this guide.** Look at sections 1 and 2 first, with the website open. Then read sections 4 to 8 with the code beside you. Section 10 has questions an interviewer may ask you. Section 11 lists every file.

Code places look like this: [[web/lib/api.ts:api]]. Files that start with `web/` are in `web/src/`. Line numbers are those of the code on 31 December 2026.

CONTENTS

## 1. The key idea: never a statement without its line {: #idea .new }

An AI tool that explains code usually shows text. You have to believe it. CodeTrace can do better, because each fact comes with its place in the code. So the design has one job: show this connection everywhere.

::: picture page-marks.png | After a written answer: each fact, what you said about it, and the lines that prove it

The marker is used for nothing else, except for your own words and choices. If a decoration were yellow too, it would lose its meaning. Green and red only say “right” and “wrong”, and always stand next to a sign or a word, because not everyone can tell the two colours apart.

## 2. The pages {: .new }

The menu follows the way someone prepares: first understand, then learn, then practise, then defend.

| Group | Page | What it is for |
|---|---|---|
| Understand | Overview | The project in one picture, and what an interviewer could ask about |
| | Whole project | Everything explained in sentences: how it works, one way through it, every page, every file |
| | Requests | Each request from the screen to the database |
| | Code | Every file, with a sentence above each line, what each function uses and what uses it |
| Learn | Lessons | The ideas behind the project, each with your own code as the example |
| | System design | The project as a system: its parts, rough numbers, the first bottlenecks |
| | Technologies | What you use, where, and typical questions about it |
| Practise | Practice | Quiz, written answers, mock interview, system design |
| | Progress | What you can defend, what is weak, the last three weeks |
| | Plan | What to do on each day until the interview |
| Defend | Introduction | Your two-minute introduction, with its length when spoken |
| | Decisions | Why you chose something, what else was possible, and its drawback |
| | Resume check | Each line of your resume compared with the code |

The two new pages, “Lessons” and “System design”, have their own guide: Milestone 7.

Outside a project there are the start page, the page about accuracy, login, sign up, recovery, settings and the list of projects.

::: picture page-overview.png | The overview of the example shop

::: picture page-explained.png | The page that explains the whole project

::: picture page-code.png | The code page. The marked line is the one that a fact pointed to

## 3. Where the code is

| Folder or file | What it holds |
|---|---|
| `web/app/` | One folder for each address. `projects/[id]/plan/page.tsx` is the page `/projects/…/plan` |
| `web/components/` | Parts that several pages share |
| `web/lib/` | Logic without a screen, so that it can be tested alone |
| `web/proxy.ts` | Runs before every page and sets the security rules |
| `web/app/globals.css` | All colours, in light and dark |

Few outside packages are used: *SWR* loads data, *lowlight* colours code, *lucide* draws the icons. Buttons, fields and dialogs are our own, in `web/components/ui.tsx`.

## 4. How a page gets its data {: .new }

**File:** `web/lib/api.ts`. **Start reading at:** [[web/lib/api.ts:api]].

Every request goes through one function:

::: code web/lib/api.ts | api

It has one important job besides sending: whatever goes wrong becomes a sentence that a person understands. No connection, a page from some proxy instead of JSON, or an error of the server all end in an `ApiError` with a text.

`useApi` ([[web/lib/api.ts:useApi]]) uses this function for reading. SWR keeps the last reply in memory, so going back to a page shows it at once, and loads it again in the background.

**Waiting for work.** An import or a comparison by the AI takes seconds. The page asks again while the state says so, and stops by itself. This is all it takes, in `ProjectShell` ([[web/components/project.tsx:ProjectShell]]):

::: code web/components/project.tsx | ProjectShell | useApi<Project> | useApi<Project>

**Private pages.** `Private` ([[web/components/session.tsx:Private]]) asks the API who is logged in, and leads everyone else to the login. This is only for comfort. The protection is in the API, which checks every request itself. Somebody who tricks the website sees empty pages, but no data.

## 5. Safety in the browser {: .new }

The website shows code from strangers. A file could contain HTML, and even a file *name* could. If the browser ran it, it could act in the name of the person who looks at it.

**No HTML, ever.** React turns all text into text. Colouring code is the dangerous moment, because most libraries return HTML. Here `lines` ([[web/lib/highlight.ts:lines]]) takes the coloured pieces apart into plain data, and React shows them as text:

::: code web/lib/highlight.ts | lines

**A second wall.** Should a script get in anyway, the browser refuses to run it. `proxy` ([[web/proxy.ts:proxy]]) sends a *content security policy* with each page. It holds a random number that is new for each view, and only scripts with this number may run:

::: code web/proxy.ts | proxy | const policy | join

**No trap after the login.** An address such as `/login?next=//evil.com` could lead to a foreign page that looks like ours. `inside` ([[web/components/account-forms.tsx:inside]]) accepts only addresses of our own website:

::: code web/components/account-forms.tsx | inside

**Logging out is honest.** If the connection fails during logout, the page says “You are still logged in”. Before a test found this, it looked like a success. On a shared computer that would be dangerous.

Nothing is loaded from other servers: no fonts, no scripts, no trackers. The login is in a cookie that scripts can't read.

## 6. The architecture picture

**Files:** `web/lib/architecture.ts` (what to draw) and `web/components/architecture.tsx` (how). **Start reading at:** [[web/lib/architecture.ts:architecture]].

The picture isn't drawn by an AI, and nobody arranges it by hand. It is computed from the requests in four columns: screens, requests, server code, data. A line exists only if the analyzer proved the connection.

A page that asks a hosted database itself, without the project's own server, gets a direct line from “Screens” to “Data”.

Three problems came up with real projects:

- **Too many boxes.** More than nine in a column can't be read. So the most used ones are shown, and the rest becomes one box such as “9 more”.
- **Too many crossing lines.** `untangle` ([[web/lib/architecture.ts:untangle]]) moves each box to the average height of the boxes it is connected with, column by column. Drawing a graph with the fewest crossings is a hard problem, but this simple rule already makes it readable.
- **Lines that lied.** A direct line ran behind the box of a server file, so it looked as if that file used the table. Now such a table never stands higher than the first page that uses it.

::: code web/lib/architecture.ts | untangle

`around` ([[web/lib/architecture.ts:around]]) finds everything that belongs to one box, in both directions. That is a breadth-first search, the same idea as `must` in Milestone 2.

## 7. The practice room {: .new }

**File:** `web/app/practice/[id]/page.tsx`. **Start reading at:** [[web/app/practice/[id]/page.tsx:PracticeRoom]].

One page shows all kinds of practice. It asks the server for the state of each question (see the table in the guide of Milestone 4) and shows the part that fits:

| Part | For |
|---|---|
| `Quiz` ([[web/components/quiz.tsx:Quiz]]) | One answer, several answers, or an order. Works with the keys A, B, C and Enter |
| `Written` ([[web/components/written.tsx:Written]]) | An answer in words, with follow-up questions like in a conversation |
| `MarkYourself` ([[web/components/feedback.tsx:MarkYourself]]) | Without an AI: compare your answer with the facts yourself |
| `Feedback` ([[web/components/feedback.tsx:Feedback]]) | The marks, the lines, an explanation, “I disagree” |

In a mock interview, `Written` gets the setting `quiet`. Then nothing is shown between the questions, and all feedback comes at the end, because a real interviewer doesn't tell you either.

**Marking yourself is not a gap filler.** The facts come from the code, so you compare with something true. The page asks you to be strict: “an interviewer only counts what you said, not what you meant”.

::: picture page-progress.png | Progress. Days without an answer are shown too, otherwise a break would look like none

## 8. For everyone {: .new }

| What | How |
|---|---|
| Light and dark | Each colour in `globals.css` has two values, and the browser takes the one that fits your computer |
| Phone | Every page fits 375 pixels. The menu opens with a button |
| Keyboard | Everything can be reached and used without a mouse |
| Screen reader | Headings, labels and messages are announced. Pictures of data also exist as a table or as text |
| Time zones | “Today” is your today. The browser tells the server how far its clock is from Greenwich |

These are not only intentions. A test opens every page in light, in dark and on a phone, and checks the rules of WCAG 2.2 AA, as far as a program can check them.

## 9. How it was tested

| Check | Result |
|---|---|
| 28 small tests of the logic in `web/lib` | All pass |
| 22 steps in a real browser: two people sign up, import a project, read lessons, take a quiz and an interview, plan, forget their password, and delete everything | All pass |
| The same 22 steps with a real shop project from GitHub | All pass, after three repairs |
| Accessibility rules on every page, light, dark and phone | No problem found |
| Types and code style | Clean |
| Known flaws in the JavaScript libraries | None |

The real project was worth it. It showed links that were hard to see, tangled lines in the picture, and long addresses that broke in the middle of a word. The small example had hidden all three.

Writing this guide found one more: the answer field took 4,000 characters, but the server only 3,000. A test now reads both numbers and compares them.

**Not known:** no person who uses a screen reader every day has tried it, and no student has practised with it for a week.

## 10. Questions you may be asked {: .new }

### Why Next.js, if the pages load their data in the browser anyway?

It gives the structure of pages, splits the code so that each page loads only what it needs, and sends the security rules with a new number for each view. Loading in the browser was a decision: so the web server never handles a project, and the login cookie is removed before a request reaches it. There is less to protect.

### How do you prevent cross-site scripting?

In three layers. React escapes all text. Coloured code is turned into data and not into HTML. And the content security policy refuses every script without the number of this page view. A test looks for broken rules on every page.

### Where do you keep the state?

On the server. The page holds only what isn't sent yet, such as a half-written answer. So you can close the browser in the middle of an interview and go on later, also on another computer.

### Why no library for the parts, such as Material UI?

The website needs about ten parts. Our own are 250 lines, fit the design exactly, and can't break with an update. For a larger team or many forms, a library would be right.

### Why do you ask the server again and again?

It is the simplest thing that works for jobs of a few seconds, and it stops when the work is done. For a live interview with voice, a permanent connection would be better.

### How do you test a user interface?

The logic is separate from the screen, so small tests cover it quickly. One long test uses the finished website like a person: it clicks what is visible and looks for what a person would see. So it doesn't break when the code inside changes, only when the behaviour does.

## 11. Every file {: #reference .new }

### The core

| File | Lines | Job |
|---|---|---|
| `web/proxy.ts` | {{lines web/proxy.ts}} | Security rules for each page |
| `web/lib/api.ts` | {{lines web/lib/api.ts}} | `api` sends, `useApi` reads, `message` turns an error into text |
| `web/lib/types.ts` | {{lines web/lib/types.ts}} | The form of all data from the server |
| `web/lib/text.ts` | {{lines web/lib/text.ts}} | Names, lists, dates and the texts of modes, skills and tasks |
| `web/lib/architecture.ts` | {{lines web/lib/architecture.ts}} | What the picture of the parts shows |
| `web/lib/highlight.ts` | {{lines web/lib/highlight.ts}} | Coloured code as data |
| `web/lib/tree.ts` | {{lines web/lib/tree.ts}} | Files as folders |
| `web/lib/learn.ts` | {{lines web/lib/learn.ts}} | Lessons in order, the search, and the rough numbers (Milestone 7) |
| `web/lib/days.ts` | {{lines web/lib/days.ts}} | The last three weeks, with empty days |

### Parts that pages share

| File | Lines | Job |
|---|---|---|
| `web/components/ui.tsx` | {{lines web/components/ui.tsx}} | Buttons, fields, messages, dialogs, the lines that prove something |
| `web/components/session.tsx` | {{lines web/components/session.tsx}} | Who is logged in, the bar at the top, logging out |
| `web/components/account-forms.tsx` | {{lines web/components/account-forms.tsx}} | Login, sign up, recovery, change the password, delete the account |
| `web/components/project.tsx` | {{lines web/components/project.tsx}} | The frame around all pages of a project, the import, deleting |
| `web/components/import-form.tsx` | {{lines web/components/import-form.tsx}} | GitHub link or ZIP |
| `web/components/architecture.tsx` | {{lines web/components/architecture.tsx}} | Draws the picture of the parts |
| `web/components/trace.tsx` | {{lines web/components/trace.tsx}} | One request, step by step |
| `web/components/quiz.tsx` | {{lines web/components/quiz.tsx}} | A question with options |
| `web/components/written.tsx` | {{lines web/components/written.tsx}} | A question that is answered in words |
| `web/components/feedback.tsx` | {{lines web/components/feedback.tsx}} | Marks, marking yourself, disagreeing, explanations |
| `web/components/learn.tsx`, `load.tsx` | | Links to lessons, and the calculator (Milestone 7) |
| `web/components/practise.tsx` | {{lines web/components/practise.tsx}} | Starts a practice about a chosen thing |
| `web/components/ai-permission.tsx` | {{lines web/components/ai-permission.tsx}} | Whether an AI may see parts of this project |
| `web/components/brand.tsx` | {{lines web/components/brand.tsx}} | The name and its sign |

### The pages

| File in `web/app/` | Lines | Page |
|---|---|---|
| `page.tsx` | {{lines web/app/page.tsx}} | The start page |
| `accuracy/page.tsx` | {{lines web/app/accuracy/page.tsx}} | How often CodeTrace is right |
| `(account)/…/page.tsx` | | Login, sign up, recovery |
| `settings/page.tsx` | {{lines web/app/settings/page.tsx}} | AI key, password, account |
| `projects/page.tsx`, `projects/new/page.tsx` | | List of projects, import |
| `projects/[id]/page.tsx` | {{lines web/app/projects/[id]/page.tsx}} | Overview |
| `projects/[id]/explained/page.tsx` | {{lines web/app/projects/[id]/explained/page.tsx}} | Whole project |
| `projects/[id]/requests/page.tsx` | {{lines web/app/projects/[id]/requests/page.tsx}} | Requests |
| `projects/[id]/code/page.tsx` | {{lines web/app/projects/[id]/code/page.tsx}} | Code |
| `projects/[id]/learn/page.tsx` | {{lines web/app/projects/[id]/learn/page.tsx}} | Lessons |
| `projects/[id]/learn/[lesson]/page.tsx` | {{lines web/app/projects/[id]/learn/[lesson]/page.tsx}} | One lesson |
| `projects/[id]/design/page.tsx` | {{lines web/app/projects/[id]/design/page.tsx}} | System design |
| `projects/[id]/technologies/page.tsx` | {{lines web/app/projects/[id]/technologies/page.tsx}} | Technologies |
| `projects/[id]/practice/page.tsx` | {{lines web/app/projects/[id]/practice/page.tsx}} | Choose a practice |
| `projects/[id]/progress/page.tsx` | {{lines web/app/projects/[id]/progress/page.tsx}} | Progress |
| `projects/[id]/plan/page.tsx` | {{lines web/app/projects/[id]/plan/page.tsx}} | Plan |
| `projects/[id]/introduction/page.tsx` | {{lines web/app/projects/[id]/introduction/page.tsx}} | Introduction |
| `projects/[id]/decisions/page.tsx` | {{lines web/app/projects/[id]/decisions/page.tsx}} | Decision log |
| `projects/[id]/resume/page.tsx` | {{lines web/app/projects/[id]/resume/page.tsx}} | Resume check |
| `practice/[id]/page.tsx` | {{lines web/app/practice/[id]/page.tsx}} | The practice room |
| `error.tsx`, `not-found.tsx`, `layout.tsx` | | A fault, a wrong address, the frame of all pages |

### The tests, in `web/tests/`

| File | Job |
|---|---|
| `unit/*.test.ts` | Small tests of `web/lib` |
| `e2e/journey.spec.ts` | One person, from the first visit to the deleted account |
| `e2e/prepare.spec.ts` | A second person: interview, plan, introduction, resume |
| `e2e/look.ts` | Checks a page in light, in dark, on a phone, and for screen readers |
| `e2e/fake-ai.ts` | A stand-in for the AI, so that the test needs no key |
