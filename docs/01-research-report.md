# Phase 1: Research and feasibility

Date: 24 December 2026. Constraint: zero budget.

## 1. The short version

**Build it, but not as first described.** "Upload a repo, get AI interview questions" already exists at least ten times over as small projects. Several have the features we assumed were new: code parsing, file-and-line citations, weak-topic tracking and spaced review.

What none of the ones I read can show is that **their questions, answer keys and grades are correct**. That is the opening.

**The product in one sentence:** an interview coach whose questions have answers computed from your code, whose grades you can check, and which tells you how much of your own project you can actually defend.

| Question | Answer |
|---|---|
| Is the problem real? | Yes. In one study, 27% of students whose program worked still got at least one simple question about it wrong ([Lehtinen et al.](https://arxiv.org/abs/2306.16267)) |
| Is it technically feasible? | Yes for student-sized projects in a few languages. Not for "any repo, any language, fully accurate" |
| Is it feasible at zero cost? | Yes for building, demos and a small user base. No for thousands of users |
| Is the idea unique? | No. The proof of correctness would be |
| Biggest risk | Wrong grading. A coach that marks right answers wrong is worse than none |

## 2. What already exists

### 2.1 Direct competitors (they interview you about your own project)

Read from their documentation or source on 24 December 2026. All of the GitHub projects had 0 to 5 stars.

| Tool | What it reads | Strong point | Limitation |
|---|---|---|---|
| [ai-interviewer-app](https://github.com/DeshDeepakKant/ai-interviewer-app) | Code, via Tree-sitter graph, git blame, pgvector | The most complete design; questions must cite real lines | Its accuracy table says "not measured yet". Python and JS/TS only. Built for hiring reviewers, not learners |
| [interview-coach](https://github.com/sayantika-mlsec/interview-coach) | Code, pinned to a commit | Checks every citation without AI; grades only against the cited lines | Parses Python only. No learning plan |
| [Retrace](https://github.com/Ritika-Lund/Retrace) | File structure, dependencies, commits | Weak topics return after 1, 3, 7 and 14 days | No accuracy figures. That schedule doesn't fit a three-day deadline |
| [CodeSage](https://github.com/DanielDeshmukh/CodeSage) | Code, via Tree-sitter and Qdrant | Viva, interview and review modes | No accuracy figures in its README |
| [DevContext.AI](https://github.com/Rounakneema/DevContext.AI) | Code, cut at 50,000 tokens | Distinguishes your code from boilerplate | Larger projects are truncated |
| [RepoViva](https://github.com/Vanshika8082/RepoViva) | Code chunks by similarity | Simple | Plain retrieval, which is the weakest method in section 3 |
| [RepoDigger](https://github.com/rehankhansahu/RepoDigger) | Digest made in the browser | Uses the user's own API key and about one AI call per quiz | Multiple choice only |
| [SlothPrep](https://github.com/meenanoolu/SlothPrep) | Some real files | Day-by-day plan with no AI | Company question lists are the main focus |
| [Owl](https://github.com/shiks2/owl) | The most significant files | Clean real-time design | Works from an AI-written summary of the repo |
| [MockMate](https://github.com/anmolrautela22/MockMate) | **README only**, capped at 6,000 characters (confirmed in its source) | Voice practice, free | Never sees the code |

Commercial tools are mostly resume-based. [CrackTheOffer](https://www.cracktheoffer.com/resume-based-mock-interviews) and [PrepNPlaced](https://www.prepnplaced.com/project-interview-practice) work from resume projects. [OneCompiler](https://onecompiler.com/ai-interviewer/interviews/resume/project-deep-dive) has a free project deep-dive but doesn't say what it reads.

I could not open CodeViva (blocked) or BackendNeuron/ai-interviewer (now gone), so they are not assessed.

### 2.2 Code understanding tools (they explain, but don't teach or test)

| Tool | Status | Why it matters |
|---|---|---|
| [DeepWiki](https://docs.devin.ai/work-with-devin/deepwiki) | Free for public repos; up to 30 pages per wiki | Makes "explain my repo" a free commodity |
| [Google Code Wiki](https://developers.googleblog.com/en/introducing-code-wiki-accelerating-your-code-understanding/) | Public preview since November 2025 | Same, with chat |
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | MIT, about 50,000 stars | Very strong code graph, already links HTTP calls to routes |
| [GitNexus](https://github.com/abhigyanpatwari/GitNexus) | About 49,000 stars, **noncommercial licence** | We can't build a SaaS on it |
| [deepwiki-open](https://github.com/AsyncFuncAI/deepwiki-open) | MIT, about 18,600 stars | Open wiki generator |

**Conclusion:** explanations alone are not a product any more. They should be a supporting feature.

### 2.3 What is still missing

1. **Correct answer keys.** No tool above reports how often its key or grade is wrong.
2. **Real drills.** Output prediction and debugging tasks where the right answer is known because the code was run or deliberately broken.
3. **A coverage measure.** "You can defend 40% of this project; authentication is untouched."
4. **Honesty about "why".** Code shows what was done, not why. Tools tend to invent a reason.
5. **Deadline-aware planning** built on that coverage.

## 3. What the research says

### 3.1 Finding the right code: graph first, then read the source

| Evidence | Result | Caution |
|---|---|---|
| [AST graph vs LLM graph vs plain RAG](https://arxiv.org/abs/2601.08773), 45 questions, 3 Java repos | Correct answers: **AST graph 43, LLM-built graph 38, plain RAG 31** | One author. On one of the three repos, plain RAG tied |
| Same paper, indexing | AST graph took 2.8 s, LLM-built 200 s; the LLM skipped 377 of 1,210 files | One repo (Shopizer) |
| [Codebase-Memory](https://arxiv.org/html/2603.27277v1), 31 languages | Graph answers scored 0.83; an agent reading files scored **0.92** but used about 10 times the tokens | Graded by the first author |
| [SWE-QA](https://arxiv.org/html/2509.14635v2), 720 questions | GPT-5.1: no retrieval 61.4, RAG 66.8, agent 70.8 out of 100. 77.6% of questions span files | AI judge; Python only |
| [SWE-QA-Pro](https://arxiv.org/abs/2603.16124) | Models can answer from memory on popular repos; on lesser-known repos, exploring the code beat answering directly by 13 points (Claude Sonnet 4.5) | A student's project is always the unknown kind |

**Decision:** build the graph with a parser (fast, free, complete), use it to find the relevant code, then give the AI the real source lines. Do not ask an AI to build the graph. Add keyword search next, and embeddings only if tests show a gain.

### 3.2 Static analysis has known limits, so confidence must be visible

- [PyCG](https://arxiv.org/abs/2103.00587) for Python: 99.2% precision but 69.9% recall. The links it finds are right; about 30% are missed.
- [JavaScript tools](https://arxiv.org/abs/2405.07206): the best had over 99% precision and over 90% of the links found by five tools combined. Measured [against real execution](https://arxiv.org/pdf/2205.06780), recall falls to about 81% at 52% precision.

**Decision:** every link carries a confidence level and the evidence line. Questions use only high-confidence links. "I couldn't resolve this" is shown, never hidden.

### 3.3 A valid citation is not a correct answer

This is the most useful finding for us.

- `interview-coach` reports its citation checker rejected **0 of 122** questions across two runs. The AI copies the line numbers it was given, so they are almost always valid.
- [Citation-grounded code comprehension](https://arxiv.org/html/2512.12117v1) reports 92% citation accuracy, but its check covers location only, not whether the answer is right.

Citation checks are cheap and worth having. They don't solve hallucination. Correctness needs its own check.

### 3.4 Asking is easy; grading is hard

- [TAMIGO](https://arxiv.org/html/2407.16805v1) (411 students, GPT-3.5): generated viva questions were rated 90 to 100% correct, but its **feedback on answers was only 55 to 73% correct**. It reported errors that weren't there.
- [Rubric grading study](https://arxiv.org/html/2601.08843v1) (Qwen 2.5 72B): right/wrong grading agreed with experts 76% of the time; a five-level scale only 57%. Letting it skip uncertain cases raised the first figure to 81%, while still grading 86% of answers.
- [Autorubric](https://arxiv.org/html/2603.00077): one yes/no check per criterion reached 80.7%.
- [NYU voice exams](https://arxiv.org/html/2603.18221): three AI graders agreed more after discussion, at about $0.29 per exam. The authors stress that agreement is not the same as being right.

**Decision:** don't ask an AI for a score out of 10. Break each answer into yes/no facts, compute as many as possible from the code, allow "can't tell", and let the user dispute a grade.

### 3.5 Learning and planning

- Practice testing beats rereading: effect size 0.50 in [Rowland's meta-analysis](https://pubmed.ncbi.nlm.nih.gov/25150680/). So the product should ask before it explains.
- Spaced repetition algorithms such as FSRS are benchmarked on long review histories. I found no evidence for three-day deadlines.

**Decision:** schedule by (importance x weakness ÷ time left), not FSRS.

### 3.6 Agents

[A study of 7 multi-agent systems](https://arxiv.org/html/2503.13657) found failure rates of 41% to 86.7%, often from the design and from agents misunderstanding each other.

**Decision:** I'd push back on "multi-agent architecture". Use one ordinary pipeline for analysis and one state machine for the interview, with AI calls at fixed points. It is cheaper, testable and easier to defend in an interview.

## 4. Technology comparison

| Need | Choice | Rejected, and why |
|---|---|---|
| Parsing | **Tree-sitter** (MIT): fast, many languages, copes with broken code, never runs it | SCIP and language servers: more exact but usually need the project installed. Joern and CodeQL: heavy, aimed at security. stack-graphs: archived |
| Code graph | **Our own small analyzer** on Tree-sitter | codebase-memory-mcp is excellent and MIT. We build our own because grading needs evidence and confidence on every link, and because it is the core engineering of this project. We should benchmark against it |
| Graph storage | **PostgreSQL tables** | Neo4j: another server to host for graphs of a few thousand nodes |
| Search | **PostgreSQL full text, then pgvector** if tests justify it | Qdrant: very good, not needed at this size |
| AI access | **Thin adapter over several providers, with users' own keys** | One provider: free limits are small and change |
| Interview flow | **Plain state machine** | LangGraph: useful later, adds a layer now |
| Backend | **Python + FastAPI** | Node: weaker fit with the analysis code |
| Frontend | **Next.js + TypeScript** | None seriously; you already work with React |

## 5. Biggest technical challenges

1. **Grading accuracy.** Addressed by computed facts, yes/no criteria, abstaining and disputes.
2. **Missing links** from dynamic code, dependency injection and frameworks. Addressed by framework-specific detectors and visible confidence.
3. **Frontend to backend matching.** A URL built from variables has to be matched to a route pattern.
4. **Free AI limits.** Addressed by doing most work without AI, caching, and users' own keys.
5. **Hostile uploads.** Zip bombs, path traversal, symlinks and text in a repo that tries to instruct the AI. [OWASP](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x20-V12-Files-Resources.md) covers the file risks. We never run uploaded code on the server.
6. **Private code.** Google states free-tier Gemini data is used to improve its products. We need consent, secret removal and a local-model option.

## 6. Three kinds of truth

The core idea of the design. Every statement the product makes belongs to one tier and is labelled.

| Tier | Example | Source of truth |
|---|---|---|
| **Computed** | "Which function handles `POST /api/orders`?" | The analyzer. No AI involved |
| **Cited** | "This middleware rejects expired tokens" | AI explanation tied to exact lines, checked |
| **Judgment** | "Why PostgreSQL and not MongoDB?" | No single right answer. Graded on reasoning, and we ask **you** for the real reason |

## 7. Features

**Must have**
- Import from ZIP or GitHub, with safe extraction
- Project map: modules, routes, database access, and the full path from a button click to the database
- Computed questions with verified keys
- Mock interview with follow-ups, graded per fact
- Defence coverage map
- Plan by interview date

**What makes it stand out**
- **Break-it drills:** we remove a line, such as an auth check, and ask what fails. The key is known because we made the change
- **Decision log:** you record why you chose things, before an interviewer asks
- **Resume claim check:** "you wrote 'microservices', but the code is one service"
- **A published accuracy page**, updated from our own tests

**Later**
- Voice, scale-to-a-million scenarios, system design rounds, output prediction by running small pure functions in the user's own browser

**Leave out**
- Lip-synced avatars, leaderboards, a general coding-question bank, and hiring or cheating detection

## 8. The research paper

In my last message I suggested testing whether a code graph beats plain RAG. **A January 2026 paper has already tested that** (section 3.1), so it's no longer a strong choice.

A better question, building on section 3.3:

> When an AI writes an interview question about a repository with a valid citation, how often is the answer key or the grade still wrong, and how much do code-computed keys reduce that?

It is measurable without money, and it is the same test the product needs anyway. I found no paper that answers it, but this was not a full literature review.

## 9. Feasibility

| Part | Verdict |
|---|---|
| Parsing Python, JS/TS and Java | High confidence |
| Tracing requests across the stack for common frameworks | Good; must be measured per framework |
| Any language, any framework | Not realistic. Support four languages well |
| Thousands of files | Parsing is fine: Codebase-Memory reports about 6 s for Django. Free AI limits are the bottleneck |
| Reliable grading of factual answers | Good if facts are computed |
| Reliable grading of design opinions | Weak. Give feedback, not a score |
| Zero-cost operation for a small user base | Yes, with users' own keys |

## 10. How far to trust this report

- Several papers are single-author preprints with small samples. The key ones are flagged above.
- I read parts of four long papers through extracted summaries, so check a number against the PDF before quoting it in your own paper.
- Competitor details come from their own documentation. I didn't run them.
- Nobody has interviewed real students yet. Talk to 5 to 10 people preparing for placements before building the interface.
