"""Do the tests notice a missing protection?

    python checks/weaken.py [number ...]

Puts one weakness at a time into a copy of the server, and runs the tests against it. A weakness that no test notices is a gap in the tests.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent.parent
ACCOUNTS, RIGHTS, PROJECTS, PRACTICE, COURSE, MOCK = (f"tests/test_{name}.py" for name in ("accounts", "rights", "projects", "practice", "course", "mock"))
WEAKNESSES = [
    ("one person uses up the AI of everybody", "api/practice.py", "limits.DAY) > settings().included_each", "limits.DAY) > 10**9", "tests/test_included.py"),
    ("no limit for the AI of everybody", "api/practice.py", "limits.DAY) > settings().included_a_day", "limits.DAY) > 10**9", "tests/test_included.py"),
    ("AI of everybody without permission", "api/practice.py", "    if not project.ai_allowed:\n        return \"\"\n", "", "tests/test_included.py"),
    ("key of everybody in the folder of the API", "included.py", "(NAME, name))", "(NAME, f\"{name}\\n{key}\"))", "tests/test_included.py"),
    ("projects of others", "api/common.py", "Project.id == project_id, Project.user_id == me.id", "Project.id == project_id", RIGHTS),
    ("practices of others", "api/common.py", "Practice.id == practice_id, Project.user_id == me.id", "Practice.id == practice_id", RIGHTS),
    ("answers of others", "api/common.py", "Answer.id == answer_id, Project.user_id == me.id", "Answer.id == answer_id", RIGHTS),
    ("questions of others", "api/common.py", "Question.id == question_id, Project.user_id == me.id", "Question.id == question_id", RIGHTS),
    ("logins never end", "api/common.py", ", Login.expires > datetime.now(UTC)", "", ACCOUNTS),
    ("believe any forwarded address", "api/common.py", "entries[-trusted]", "entries[0]", ACCOUNTS),
    ("changes from other websites", "main.py", 'headers.get(b"origin") != settings().origin', "False", ACCOUNTS),
    ("origin only has to begin right", "main.py", 'headers.get(b"origin") != settings().origin', 'not headers.get(b"origin", "").startswith(settings().origin)', ACCOUNTS),
    ("any size without a stated length", "main.py", "if size > most:", "if False:", PROJECTS),
    ("null characters in a body", "api/common.py", 'if isinstance(value, str) and "\\0" in value:', "if False:", "tests/test_hostile.py"),
    ("null characters in an address", "main.py", 'or b"%00" in scope["query_string"]', "", "tests/test_hostile.py"),
    ("no protective headers", "main.py", ", *HEADERS,", ",", ACCOUNTS),
    ("cookie readable for scripts", "api/accounts.py", "max_age=DAYS * 86_400, httponly=True", "max_age=DAYS * 86_400, httponly=False", ACCOUNTS),
    ("cookie without https", "api/accounts.py", 'samesite="lax", secure=settings().secure, path="/")\n\n\ndef log_out', 'samesite="lax", path="/")\n\n\ndef log_out', ACCOUNTS),
    ("tokens saved as they are", "security.py", "return hashlib.sha256(text.encode()).hexdigest()", "return text", ACCOUNTS),
    ("unknown names answer faster", "security.py", "        try:\n            return _hasher", "        if not saved:\n            return False\n        try:\n            return _hasher", ACCOUNTS),
    ("weak passwords", "security.py", 'return "Use at least 12 characters. Several words are easy to remember."', 'return ""', ACCOUNTS),
    ("endless guessing", "api/accounts.py", 'limits.limit(db, f"login:{caller}:{name.lower()}", 10', 'limits.limit(db, f"login:{caller}:{name.lower()}", 10_000', ACCOUNTS),
    ("recovery code works again", "api/accounts.py", "user.password, user.recovery = security.hash_password(recovery.password), security.code_fingerprint(code)",
     "user.password = security.hash_password(recovery.password)", ACCOUNTS),
    ("recovery keeps old logins", "api/accounts.py", "    log_out_everywhere(db, user)\n", "", ACCOUNTS),
    ("new password keeps old logins", "api/accounts.py", "    log_out_everywhere(db, me)\n", "", ACCOUNTS),
    ("delete an account without the password", "api/accounts.py", "check_password(me.password, confirmed.password)", "check_password(me.password, confirmed.password) and False", ACCOUNTS),
    ("closed signup is open", "api/accounts.py", "if not settings().signup:", "if False:", ACCOUNTS),
    ("AI key of somebody else", "security.py", "return key if owner == user_id else None", "return key", ACCOUNTS),
    ("AI key saved openly", "security.py", "return box.encrypt(json.dumps([user_id, key]).encode())", "return json.dumps([user_id, key]).encode()", ACCOUNTS),
    ("solution before the answer", "api/practice.py", 'if answer.state == "done":\n            found |=', "if True:\n            found |=", PRACTICE),
    ("facts during the interview", "api/practice.py", 'if answer.state in ("self", "done", "failed"):', "if True:", PRACTICE),
    ("AI after the permission ended", "worker.py", "if not allowed or not service:", "if not service:", PRACTICE),
    ("user text in the log", "logs.py", 'return f"{type(error).__name__} in', 'return f"{error} {type(error).__name__} in', PRACTICE),
    ("a lost job still saves", "jobs.py", "Job.id == job.id, Job.worker == job.worker, Job.tries == job.tries, Job.state == \"running\")\n    return db", "Job.id == job.id)\n    return db", PROJECTS),
    ("two workers, one job", "jobs.py", '(Job.state == "running") & (Job.borrowed < now)', 'Job.state == "running"', PROJECTS),
    ("one person fills the queue", "jobs.py", "if waiting_mine >= LIMITS.waiting_each:", "if False:", PROJECTS),
    ("any number of projects", "api/projects.py", ">= LIMITS.projects:", ">= 10_000:", PROJECTS),
    ("slow uploads keep their place", "api/projects.py", "_in_time(_read(request), UPLOAD,", "_in_time(_read(request), 1000,", PROJECTS),
    ("the ZIP stays after a failure", "worker.py", '            if job.kind == "analyze":\n', "            if False:\n", PROJECTS),
    ("files that are no ZIP", "api/projects.py", 'if not data.startswith(b"PK"):', "if False:", PROJECTS),
    ("offline worker reads accounts", "setup.py", "grant select, delete on uploads to codetrace_offline;", "grant select, delete on uploads, users to codetrace_offline;", RIGHTS),
    ("offline worker sees all jobs", "setup.py", "using (queue = 'offline') with check (queue = 'offline')", "using (true) with check (true)", RIGHTS),
    ("offline worker changes finished projects", "setup.py", "using (state in ('waiting', 'analyzing')) with check (true)", "using (true) with check (true)", RIGHTS),
    ("API reads sealed keys", "setup.py", "grant select (user_id, service, created), insert, delete on ai_keys", "grant select, insert, delete on ai_keys", RIGHTS),
    ("solution of a lesson before the answer", "api/course.py", 'if k not in ("answer", "reasons", "evidence")}', "if k}", COURSE),
    ("a test question answered twice", "api/course.py", 'if check.key in test.given["answers"]:', "if False:", COURSE),
    ("a question that isn't in the test", "api/course.py", 'if not test or check.key not in test.given["keys"]:', "if not test:", COURSE),
    ("any text as a card", "api/course.py", 'if lesson not in course.lessons or not any(c["key"] == card.key for c in course.content(lesson)["cards"]):', "if False:", COURSE),
    ("any text as an interview question", "api/course.py", "    if question not in Preparation(course).questions:\n        raise NotFound\n", "", COURSE),
    ("the tutor sends without permission", "api/course.py", "        whose = ai_of(db, me, project)\n", "        whose = \"own\"\n", COURSE),
    ("any number of questions to the tutor", "api/course.py", "TALKS_A_DAY, limits.DAY", "10**9, limits.DAY", COURSE),
    ("any number of saved talks", "api/course.py", ">= MOST_TALKS:", ">= 10**9:", COURSE),
    ("the code for the AI stays in the talk", "worker.py", "served_by=service, material=None", "served_by=service", COURSE),
    ("the code stays after a failure", "worker.py", 'state="failed", error=text, material=None', 'state="failed", error=text', COURSE),
    ("the better answer before one's own", "api/practice.py", 'if answer.state != "done" or question.form != "open" or not (answer.given or {}).get("text"):', "if False:", MOCK),
    ("online worker reads what was learned", "setup.py", "grant select on talks to codetrace_online;", "grant select on talks, marks to codetrace_online;", RIGHTS),
    ("API rewrites what the tutor said", "setup.py", "grant select, insert, delete on talks to codetrace_api;", "grant select, insert, update, delete on talks to codetrace_api;", RIGHTS),
]


def check(number: int) -> tuple[int, bool, str]:
    _, file, old, new, tests = WEAKNESSES[number]
    with tempfile.TemporaryDirectory() as folder:
        for part in ("src", "tests", "migrations"):
            shutil.copytree(HERE / part, Path(folder, part), ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(HERE / "pyproject.toml", folder)
        path = Path(folder, "src/codetrace_server", file)
        text = path.read_text("utf-8")
        if text.count(old) != 1:
            return number, False, f"found {text.count(old)} times: {old[:50]!r}"
        path.write_text(text.replace(old, new), "utf-8")
        env = os.environ | {"PYTHONPATH": str(Path(folder, "src")), "CODETRACE_TEST_NAME": f"w{number}_", "PYTHONDONTWRITEBYTECODE": "1"}
        done = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", tests], cwd=folder, env=env, capture_output=True, text=True, encoding="utf-8", check=False)
        failed = [line.removeprefix("FAILED ").split(" - ")[0] for line in done.stdout.splitlines() if line.startswith("FAILED ")]
        return number, done.returncode == 1 and bool(failed), failed[0] if failed else done.stdout[-300:]


def main() -> None:
    chosen = [int(n) for n in sys.argv[1:]] or range(len(WEAKNESSES))
    unnoticed = 0
    with ThreadPoolExecutor(3) as pool:
        for number, noticed, how in pool.map(check, chosen):
            unnoticed += not noticed
            print(f"{'noticed ' if noticed else 'NOT SEEN'} {number:3} {WEAKNESSES[number][0]:42} {how}", flush=True)
    print(f"{len(chosen) - unnoticed} of {len(chosen)} weaknesses noticed")
    sys.exit(bool(unnoticed))


main()
