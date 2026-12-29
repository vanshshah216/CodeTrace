# Security check

Checked on 24 December 2026, after Milestones 1 and 2. The check is repeated after every milestone.

**Result:** nothing from an uploaded project was ever run, and no file landed outside its folder. But the check found 9 weaknesses, mostly ways to crash the program or keep it busy. All 9 are fixed.

## What was attacked

CodeTrace opens projects from strangers. So the question was: what can someone do with a ZIP, a link or a source file made to cause harm?

| Attack | Amount |
|---|---|
| ZIP files with dangerous names, conflicts or damage | 40 made by hand, about 4,300 damaged at random |
| Source files damaged at random | about 31,000 |
| Whole projects damaged at random, with map and questions | about 850 |
| Code made to use endless time or memory | 31 kinds |
| Downloads that are too large, too slow, missing or sent to another site | 4, on a test server on this computer |
| Known flaws in the libraries used (`pip-audit`) | none found |

The amounts are for the final version, where none of them got through.

## What was found and fixed

| # | Weakness | What could happen | Fix |
|---|---|---|---|
| 1 | One unfinished JavaScript function stopped everything | The whole analysis failed. A typo was enough | The reader skips the missing part. Any other file that can't be read is listed as skipped |
| 2 | No limit on time | A 300 KB file would keep the program busy for over an hour (estimated from smaller files) | The analysis runs in its own process, which is stopped after 3 minutes |
| 3 | No limit on memory | A 14 MB ZIP can hold 158 MB of code. A fifth of that already needed more than 500 MB of memory | The same process is stopped at 2 GB |
| 4 | The time limit for GitHub downloads didn't work | With a stand-in for git whose helper program keeps running, a limit of 2 seconds took 14 | Git is no longer used, see below |
| 5 | The size of a GitHub project was checked after the download | It could fill the disk first | Bytes are counted during the download |
| 6 | ZIP names such as `a?.py`, or two dots with a space after them | A crash, and copies of the project that stayed on the disk | Dangerous names are refused. Names that Windows can't store are left out |
| 7 | Damaged ZIP files | A crash | A clear message |
| 8 | Settings files and code nested thousands of levels deep | A crash | They are ignored or read without recursion |
| 9 | Text from the project was printed unchanged by the map command | It could send commands to the terminal, or show code in another order than it runs ([Trojan Source](https://trojansource.codes/)) | Such characters are removed |

**Why git was replaced:** GitHub also offers every project as a ZIP. Now a link goes through the same checks as an uploaded ZIP. That removes an outside program with many settings, and the code became simpler.

## Did the fixes break anything?

- 30 real projects and two old copies of CodeTrace gave exactly the same map and the same 2,202 questions before and after.
- All 173 tests pass. 27 of them are new.
- The largest project, with 10.5 MB of code, takes about 70 seconds and 1.1 GB, so the limits leave room.

## Repeat the check

From the `analyzer` folder, with any folder that holds projects:

```powershell
uv run pytest
uv run python eval/attack.py C:\path\to\projects
uv run --with pip-audit pip-audit --skip-editable
```

The attack script was tested too: three old weaknesses were put back in a copy, and it found all three.

## Since then: the AI gateway

Stage 1 of Milestone 3 removes secrets before anything is sent to an AI, asks first, and keeps the AI key away from the process that reads a project. The attacks on it, the miss rates and the open points are in [the Milestone 3 document](06-milestone-3-design.md#stage-1-as-built). The full check follows when the milestone is finished.

Stage 2 lets an AI explain the code. The attack script now also builds the open questions from hostile projects, and nothing got through. What a misled AI can and can't get past the check is in [the same document](06-milestone-3-design.md#stage-2-as-built).

Stage 3 grades answers. The AI gets the question, the facts and your answer, but no lines of code. What it says only counts if the words it quotes are in your answer and fit the fact. Cases you disagree with are saved in `.codetrace/disputes` in your user folder, after the same removal of passwords and keys. The result of the attacks is in [the same document](06-milestone-3-design.md#stage-3-as-built).

To repeat the numbers about hidden keys, run `uv run python eval/hidden_keys.py`.

## What is not protected yet

Most of these points need parts that don't exist yet. They are part of the milestone in the last column.

| Risk | Why it is open | Milestone |
|---|---|---|
| A secret without a telling name or form is sent to an AI | It looks like any other text. You can read the exact text before you agree | Stays open |
| Text in a project gives orders to the AI | It is marked as material, and comments are not sent. Names and lines in explanations are checked, and so are quotes from answers. Wrong sentences that use real names can still pass | Stays open |
| One user sees another user's project | There are no users yet | 4 |
| Someone uploads hundreds of projects to block the server | There is no server yet | 4 |
| The process that reads a project can still open files and the network | A flaw in the Tree-sitter library could be used for that. On a server it needs a locked container | 4 |
| Login, sessions and attacks through the browser | There is no website yet | 5 |

## Limits of this check

- Claude wrote the code and also attacked it. A person who does security work should check it before strangers can use it.
- Random attacks can miss a rare problem. "None found" does not mean "none exist".
- The download was tested on a local server, and GitHub's real answer was checked without downloading a project.
- Files left out because of their name, or because they are over 20 MB, are not listed for the user yet.
