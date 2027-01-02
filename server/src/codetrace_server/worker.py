"""Does the jobs. `online` downloads and asks the AI, `offline` opens the projects of strangers."""

from __future__ import annotations

import dataclasses
import logging
import os
import signal
import socket
import tempfile
import threading
import time
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from pathlib import Path

from codetrace.course import tutor as teacher
from codetrace.gateway import SERVICES, Gateway, GatewayError, Service
from codetrace.ingest import IngestError, Limits, fetch_github
from codetrace.isolate import run_limited
from codetrace.report import report_of_zip
from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from . import grading, included, jobs
from .config import LIMITS
from .db import AiKey, Answer, File, Job, Project, Question, Talk, Upload, sessions
from .limits import tidy
from .logs import place
from .security import unseal

log = logging.getLogger("codetrace.worker")
SECONDS, MEGABYTES = 300, 1_500  # for one analysis
MAX_QUESTIONS = 3_000
FAULT = "Something went wrong on our side. Please try again."
SHARED = threading.Lock()  # one request at a time with the key for everybody, because its limit for a minute is small


class Fatal(Exception):
    """Trying again would not help. The text is shown to the user."""


Save = Callable[[Session], None]  # writes the result, in the same transaction that ends the job


# --- the jobs. Each returns what has to be saved ----------------------


def download(job: Job) -> Save:
    with sessions()() as db:
        url = db.scalar(select(Project.url).where(Project.id == job.project_id))
        db.execute(update(Project).where(Project.id == job.project_id).values(state="downloading"))
        db.commit()
    with tempfile.TemporaryDirectory() as folder:
        archive = Path(folder, "project.zip")
        try:
            fetch_github(url, archive, Limits(total_bytes=LIMITS.upload_bytes))
        except IngestError as error:
            raise Fatal(str(error)) from error
        data = archive.read_bytes()

    def save(db: Session) -> None:
        db.execute(insert(Upload).values(project_id=job.project_id, data=data))
        db.execute(insert(Job).values(queue="offline", kind="analyze", user_id=job.user_id, project_id=job.project_id, state="waiting", tries=0, worker=""))
        db.execute(update(Project).where(Project.id == job.project_id).values(state="waiting"))

    return save


def analyze(job: Job) -> Save:
    with sessions()() as db:
        data = db.scalar(select(Upload.data).where(Upload.project_id == job.project_id))
        db.execute(update(Project).where(Project.id == job.project_id).values(state="analyzing"))
        db.commit()
    if data is None:
        raise Fatal("The uploaded file is gone. Please import the project again.")
    with tempfile.TemporaryDirectory() as folder:
        archive = Path(folder, "project.zip")
        archive.write_bytes(data)
        try:
            report = run_limited(report_of_zip, str(archive), seconds=SECONDS, megabytes=MEGABYTES)
        except IngestError as error:
            raise Fatal(str(error)) from error
    if not report["files"]:
        raise Fatal("No source code in Python, JavaScript, TypeScript or Java was found.")
    mine = {"project_id": job.project_id}
    files = [{**mine, **file} for file in report["files"]]
    questions = [{**mine, **row(form, q)} for form in ("quiz", "open") for q in report[form]]
    questions = list({q["key"]: q for q in questions}.values())[:MAX_QUESTIONS]

    def save(db: Session) -> None:
        for start in range(0, len(files), 200):
            db.execute(insert(File), files[start : start + 200])
        for start in range(0, len(questions), 500):
            db.execute(insert(Question), questions[start : start + 500])
        db.execute(update(Project).where(Project.id == job.project_id).values(state="ready", overview=report["overview"]))
        db.execute(Upload.__table__.delete().where(Upload.project_id == job.project_id))

    return save


def row(form: str, question: dict) -> dict:
    return {
        "key": question["id"], "form": form, "kind": question["kind"], "skill": question.get("skill") or grading.SKILLS[question["kind"]],
        "level": question["level"], "prompt": question["prompt"], "about": question["about"], "body": question,
    }


def grade(job: Job) -> Save:
    with sessions()() as db:
        answer = db.get(Answer, job.about)
        question = db.get(Question, answer.question_id)
        gateway = open_gateway(db, job)
    try:
        with turn(gateway):
            result = grading.with_ai(gateway, question.body, answer)
    except GatewayError as error:
        raise Fatal(str(error)) from error

    def save(db: Session) -> None:
        db.execute(update(Answer).where(Answer.id == answer.id).values(**result))

    return save


def explain(job: Job) -> Save:
    with sessions()() as db:
        question = db.get(Question, job.about)
        gateway = open_gateway(db, job)
    try:
        with turn(gateway):
            found = grading.explanation(gateway, question.body)
    except GatewayError as error:
        raise Fatal(str(error)) from error

    def save(db: Session) -> None:
        db.execute(update(Question).where(Question.id == question.id).values(explanation=found))

    return save


def tutor(job: Job) -> Save:
    """Everything that the AI may see was put into the talk by the API. The project itself is out of reach here."""
    with sessions()() as db:
        material = db.scalar(select(Talk.material).where(Talk.id == job.about))
        gateway = open_gateway(db, job)
    if not material:
        raise Fatal("This question is gone.")
    try:
        with turn(gateway):
            reply, service = teacher.reply(gateway, material["text"], material["names"], material["earlier"])
    except GatewayError as error:
        raise Fatal(str(error)) from error
    if not reply:
        raise Fatal("The AI had nothing to say. Please ask in other words.")

    def save(db: Session) -> None:
        db.execute(update(Talk).where(Talk.id == job.about).values(state="done", reply=reply, served_by=service, material=None))

    return save


def better(job: Job) -> Save:
    with sessions()() as db:
        answer = db.get(Answer, job.about)
        question = db.get(Question, answer.question_id)
        gateway = open_gateway(db, job)
    try:
        with turn(gateway):
            found = grading.better(gateway, question.body, answer)
    except GatewayError as error:
        raise Fatal(str(error)) from error

    def save(db: Session) -> None:
        db.execute(update(Answer).where(Answer.id == answer.id).values(better=found))

    return save


def open_gateway(db: Session, job: Job) -> Gateway:
    """The user's own key, or the one for everybody. And only if they allowed it for this project."""
    allowed = db.scalar(select(Project.ai_allowed).where(Project.id == job.project_id))
    saved = db.get(AiKey, job.user_id)
    service = service_of(saved, str(job.user_id)) if saved else included.service()
    if not allowed or not service:
        raise Fatal("No AI is set up for this project.")
    return Gateway(lambda *_: True, [service], None, tell=lambda _: None)


def turn(gateway: Gateway) -> AbstractContextManager:
    return SHARED if gateway.services[0].shared else nullcontext()


def service_of(saved: AiKey, user_id: str) -> Service | None:
    service = SERVICES.get(saved.service)
    if not service:
        return None
    if service.local:
        return included.local(service)
    key = unseal(user_id, saved.sealed) if saved.sealed else None
    return dataclasses.replace(service, own_key=key) if key else None


WORK = {"download": download, "analyze": analyze, "grade": grade, "explain": explain, "tutor": tutor, "better": better}


# --- the loop -------------------------------------------------------


def do(job: Job) -> str:
    """Returns how it ended."""
    stop = threading.Event()
    threading.Thread(target=keep, args=(job, stop), daemon=True).start()
    started = time.monotonic()
    try:
        save = WORK[job.kind](job)
        with sessions()() as db:
            if jobs.end(db, job, "done"):
                save(db)
                db.commit()
                return "done"
            return "lost"
    except Fatal as error:
        return give_up(job, str(error))
    except Exception as error:  # noqa: BLE001 - one bad job must not stop the worker
        log.error("job failed", extra={"job": job.id, "kind": job.kind, "place": place(error)})
        if job.tries >= jobs.TRIES:
            return give_up(job, FAULT)
        with sessions()() as db:
            jobs.later(db, job)
            db.commit()
        return "later"
    finally:
        stop.set()
        log.info("job", extra={"job": job.id, "kind": job.kind, "ms": round((time.monotonic() - started) * 1000)})


def give_up(job: Job, text: str) -> str:
    with sessions()() as db:
        if not jobs.end(db, job, "failed"):
            return "lost"
        if job.kind in ("download", "analyze"):
            db.execute(update(Project).where(Project.id == job.project_id).values(state="failed", error=text))
            if job.kind == "analyze":
                db.execute(Upload.__table__.delete().where(Upload.project_id == job.project_id))
        elif job.kind == "grade":
            db.execute(update(Answer).where(Answer.id == job.about).values(state="failed", error=text))
        elif job.kind == "tutor":
            db.execute(update(Talk).where(Talk.id == job.about).values(state="failed", error=text, material=None))
        elif job.kind == "better":
            db.execute(update(Answer).where(Answer.id == job.about).values(better={"error": text}))
        else:
            db.execute(update(Question).where(Question.id == job.about).values(explanation={"error": text}))
        db.commit()
    return "failed"


def keep(job: Job, stop: threading.Event) -> None:
    """Extend the time while the work goes on."""
    while not stop.wait(jobs.BORROWED.total_seconds() / 3):
        try:
            with sessions()() as db:
                if not jobs.extend(db, job):
                    return
        except Exception:  # noqa: BLE001 - the database may be back at the next try
            log.warning("could not extend job %s", job.id)


def loop(queue: str, stop: threading.Event, alive: Path | None = None) -> None:
    name = f"{socket.gethostname()}-{os.getpid()}-{threading.get_ident()}"
    while not stop.is_set():
        job = None
        try:
            if alive:
                alive.touch()
            with sessions()() as db:
                job = jobs.borrow(db, queue, name)
            # A job that killed its worker three times would do it forever.
            if job and job.tries > jobs.TRIES:
                give_up(job, FAULT)
            elif job:
                do(job)
        except Exception as error:  # noqa: BLE001 - for example, the database restarts
            log.error("the worker has a problem", extra={"place": place(error)})
            stop.wait(5)
        if not job:
            stop.wait(1)


def run(queue: str) -> None:
    stop = threading.Event()
    for name in ("SIGTERM", "SIGINT"):
        signal.signal(getattr(signal, name), lambda *_: stop.set())
    alive = Path(tempfile.gettempdir(), "alive")
    # Asking an AI is mostly waiting, so four at once are fine. An analysis can need more than a gigabyte.
    threads = [threading.Thread(target=loop, args=(queue, stop, alive)) for _ in range(4 if queue == "online" else 1)]
    for thread in threads:
        thread.start()
    log.info("worker %s is ready", queue)
    while not stop.wait(3600):
        if queue == "online":
            try:
                with sessions()() as db:
                    tidy(db)
                    db.commit()
            except Exception:  # noqa: BLE001
                log.warning("tidying up failed")
    for thread in threads:
        thread.join()
