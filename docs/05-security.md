# Security check

The analyzer was checked on 24 December 2026, after Milestones 1 and 2. The [server, the website and the containers](#the-server-the-website-and-the-containers) followed on 29 December. The check is repeated after every milestone.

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

Two more weaknesses were found and fixed on 30 December 2026, while the page "Whole project" was added:

| Weakness | What could happen | Fix |
|---|---|---|
| A README with 50,000 open brackets | It kept the analysis busy for ten seconds, and a longer one for minutes | Every pattern has a limit, and only the beginning is read. A test tries 13 such texts |
| Passwords in commands, such as `--password hunter2` or `mysql -phunter2` | They were not removed from commands in a project's code or `package.json` | They are removed now, in everything that is shown or sent |

The attack script now also damages the README, `package.json` and the other settings files, and builds the explanation from them. Four runs over 26 real projects tried 53,000 damaged files, 121 damaged projects and 2,600 damaged ZIP files. Nothing got through.

The new page shows text from strangers (README, page titles, commands). It is shown as plain text, never as HTML or as a link, and secrets and e-mail addresses are removed first.

Checked again on 31 December 2026, when the lessons, the page "System design" and the sentences above each line were added:

| New part | What could go wrong | What prevents it |
|---|---|---|
| Sentences about lines quote code | A password could appear in a sentence, although it is removed from the code beside it | A line with a secret is never quoted. Tests look for secrets in the sentences, in the analyzer and in the reply of the server |
| The walk through each file | A file with thousands of blocks inside each other could keep it busy | Limits: 40 blocks deep, 1,500 sentences for a file, 60,000 for a project. The attack script now tries to break it |
| The address `/api/ideas` | One more way in | It needs a login, reads nothing from the database, and sends the same lessons to everybody |
| The new column in the database | A change could damage saved projects | It only adds an empty list. A backup was made first, and all counts were the same afterwards |

Two runs of the attack script over 26 real projects tried 6,700 damaged files, 89 damaged projects, 2,700 damaged ZIP files and 36 pieces of code that are made to run forever. Nothing got through. All 41 protections of the server were removed one at a time again, and the tests noticed each one. No known flaws were found in the Python and JavaScript libraries.

Checked again on 31 December 2026, when one AI key for everybody was added:

| What could go wrong | What prevents it |
|---|---|
| Somebody reads the key | Only the online worker can. The API just knows the name of the service. The key is typed without being shown, and it is in no file of the project, no log, no copy of the database and no reply |
| One person uses up the requests of all | Each person gets a third of the day's requests, and there is a limit for all together |
| Something is sent although nobody agreed | Without the permission for the project, nothing is sent. This is the same check as for an own key |
| Two requests at once break the limit for a minute | They wait for each other |

While this was built, an old mistake was found: after the daily limit of the AI, people saw a message, but the request was sent all the same. Now the limit is checked before. Four more protections are removed one at a time by `checks/weaken.py`, and the tests notice each one.

## The server, the website and the containers

Checked on 29 December 2026, after Milestones 4 to 6. Now strangers can reach CodeTrace, so the question is: what can someone do from the outside, and what if one part is taken over anyway? The [design](07-platform-design.md#threats-and-answers) lists each threat with its answer.

### How it was checked

| Check | Result |
|---|---|
| Every address is called without a login, and with the login of another person | Closed. A test does this for each address, also for new ones |
| 1,970 requests with hostile values, bodies and addresses are sent to all 35 addresses | One weakness (number 5 below), fixed |
| The three logins to the database are used directly, as if a part had been taken over | Each one only reaches its own work |
| 44 protections are removed one at a time, to see whether the tests notice | All 44 are noticed |
| Two end-to-end tests with the finished website, which also try five links to foreign pages after the login | Nobody leaves the website. No script of others can run |
| All containers run together, locked. `sh deploy/check.sh` tries 34 things from the inside that must or must not work | All as intended |
| The door gets faked addresses, a login cookie on the way to the website, odd spellings of `/api`, and requests that are too large | The faked address is replaced, the cookie stays outside, and what is too large is refused |
| Twelve wrong passwords, each with a different made-up address | Refused from the eleventh on |
| Secrets are replaced with `deploy/new-secrets.sh` | New passwords and keys, old logins and AI keys are gone, projects stay |
| Public mode with HTTPS, with a certificate for this computer only | All end-to-end tests pass, and the login cookie is only sent over HTTPS |
| Known flaws in the 38 Python and all JavaScript libraries | None found |

### What was found and fixed

| # | Weakness | What could happen | Fix |
|---|---|---|---|
| 1 | Next.js believes an address that the visitor made up | Someone could try passwords without limit, with a new made-up address each time | Caddy stands in front and replaces it |
| 2 | An error message repeated the text of the user | It could end up in the logs | Messages only name the field |
| 3 | A failed logout looked like a real one | On a shared computer, the next person would still be logged in | The page says so |
| 4 | The website could reach the API directly in its network | One more way, if the website is taken over | Separate networks |
| 5 | A null character in a name or path | "Error 500". Nothing leaked, but the log would fill up | Refused at one place for all addresses |
| 6 | The website got the login cookie with every page, although it never needs it | If the website is taken over, logins could be collected | Caddy removes the cookie |
| 7 | In public mode, all visitors with IPv6 would seem to have one address, because Docker translates it | They would share the limits, so one of them could block the login for all | The public network has IPv6. This can only be tested on a real server |
| 8 | `check.sh` said "ok" when a check could not run at all | A gap would stay hidden | Only the expected answer counts, and three connections must be open |

### If something was stolen

| What | Do this |
|---|---|
| A person's password or recovery code | They set a new password in the settings. All other logins end at once |
| A copy of the database | Passwords, logins and recovery codes in it are only hashes, and AI keys are sealed. Names, code without secrets, and answers can be read. End all logins: `docker compose exec db psql -U postgres -d codetrace -c "delete from logins"`, and tell the people |
| The volume `secrets` | Run `sh deploy/new-secrets.sh`. It makes everything new, logs everybody out and deletes the saved AI keys. Tell the people to delete their old AI key at the service |

## The course, the tutor and the preparation

Checked on 2 January 2027, after Milestone 8.

| Check | Result |
|---|---|
| All 53 addresses are called without a login, and with the login of another person | Closed |
| 2,971 requests with hostile values, bodies and addresses | A clear answer to each one |
| 57 protections are removed one at a time, 13 of them new | All 57 are noticed |
| 2,980 damaged files, 37 damaged projects, 1,085 damaged ZIP files and 36 pieces of code made to run forever | Nothing got through |
| The containers from the inside, with `sh deploy/check.sh` | All as intended |

| What is new | What protects it |
|---|---|
| A README, documents and example settings are read | They are shown as quotes, without links and secrets. They decide nothing. Word and PowerPoint files are ZIPs inside, so each of their parts may have 3 MB at most |
| The tutor sends a lesson and its code to an AI | Only if it is allowed for this project. The worker with internet can't read the files or the marks. It gets the prepared material and deletes it after the answer, also after a failure |
| Free questions could use everything up | 150 a day for each person, 500 saved ones for each project, and the limits for the AI |
| Every card and question saves a row | A key that the course doesn't have is refused |
| Solutions of questions | They stay on the server until the question is answered. In a test, each one counts once |

| # | Weakness | What could happen | Fix |
|---|---|---|---|
| 9 | A variable whose type has its own name, such as `x: x = 1`, sent the analyzer in circles | Such a project could not be imported. Nothing leaked | It stops when it meets a name again |
| 10 | The automatic backup saved an empty file when the database wasn't ready | The copies of 30 and 31 December 2026 were worthless, and nobody was told | Each copy is opened again before it counts. The container is "unhealthy" without a good one |

## What stays open

| Risk | Why it is open |
|---|---|
| A secret without a telling name or form is sent to an AI | It looks like any other text. You can read the exact text before you agree |
| Text in a project gives orders to the AI | It is marked as material, and comments are not sent. Names and lines in explanations are checked, and so are quotes from answers and names in replies of the tutor. Wrong sentences that use real names can still pass |
| One person makes many accounts | There is no e-mail to prove who somebody is. Limits for each address slow it down. `SIGNUP=off` closes the registration |
| Many computers attack at the same time | That needs a service in front of the server, such as Cloudflare |
| A flaw in Docker or in the operating system | Install updates |

## Limits of this check

- Claude wrote the code and also attacked it. A person who does security work should check it before strangers can use it.
- Random attacks can miss a rare problem. "None found" does not mean "none exist".
- The download was tested with attacks on a local server. From the real GitHub, one project was downloaded, without problems (30 December 2026).
- Files left out because of their name, or because they are over 20 MB, are not listed for the user yet.
