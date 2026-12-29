"""Study a stranger's project in a separate process, which can be stopped if it takes too much."""

from __future__ import annotations

import json
import multiprocessing
import signal
import time
import traceback
from collections.abc import Callable
from multiprocessing.connection import Connection
from pathlib import Path

import psutil

from .ingest import IngestError

SECONDS = 180
MEGABYTES = 2_000


def run_limited(work: Callable, *arguments, seconds: float = SECONDS, megabytes: float = MEGABYTES):
    """Call `work(*arguments)` in its own process and return the result, which must be plain data."""
    context = multiprocessing.get_context("spawn")  # a fresh process, with nothing copied from this one
    receiver, sender = context.Pipe(duplex=False)
    process = context.Process(target=_child, args=(sender, work, arguments), daemon=True)
    process.start()
    sender.close()  # so that this side notices when the child stops without an answer
    try:
        deadline = time.monotonic() + seconds
        while not receiver.poll(0.1):
            if time.monotonic() > deadline:
                raise IngestError(f"Stopped after {seconds:g} seconds. This project is too complicated to study.")
            if _memory(process.pid) > megabytes:
                raise IngestError(f"Stopped at {megabytes:g} MB of memory. This project is too large to study.")
        reply = json.loads(receiver.recv_bytes())  # JSON can only hold data. Pickle could run code here.
    except (EOFError, OSError) as error:
        raise IngestError("The analyzer stopped unexpectedly on this project.") from error
    finally:
        process.kill()
        process.join()
        receiver.close()
    if "error" in reply:
        raise IngestError(reply["error"])
    return reply["result"]


def _child(sender: Connection, work: Callable, arguments: tuple) -> None:
    signal.signal(signal.SIGINT, signal.SIG_IGN)  # Ctrl+C is for the parent, which then stops this process
    try:
        reply = {"result": work(*arguments)}
    except IngestError as error:
        reply = {"error": str(error)}
    except Exception as error:  # noqa: BLE001 - the message could hold text from the project, so give only the place
        frame = traceback.extract_tb(error.__traceback__)[-1]
        place = f"{type(error).__name__} in {Path(frame.filename).name}, line {frame.lineno}"
        reply = {"error": f"CodeTrace has a bug that this project sets off ({place})."}
    sender.send_bytes(json.dumps(reply).encode())


def _memory(pid: int) -> float:
    """Megabytes in use. Windows can move some to disk, where only `private` still counts it."""
    try:
        used = psutil.Process(pid).memory_info()
    except psutil.Error:  # it has just ended
        return 0
    return max(used.rss, getattr(used, "private", 0)) / 1e6
