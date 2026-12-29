"""How fast does the API answer, with many people at the same time?

    python checks/load.py http://127.0.0.1:8100 http://localhost:4180 project.zip [people] [seconds]

Creates accounts, imports a project for the first one, and lets everybody read and practise. Deletes the accounts at the end.
Use it only on an installation of your own.
"""

import collections
import secrets
import statistics
import sys
import threading
import time
from pathlib import Path

import httpx

BASE, ORIGIN, ZIP = sys.argv[1], sys.argv[2], Path(sys.argv[3]).read_bytes()
PEOPLE, SECONDS = int(sys.argv[4]) if len(sys.argv) > 4 else 20, int(sys.argv[5]) if len(sys.argv) > 5 else 20
times, codes, lock = collections.defaultdict(list), collections.Counter(), threading.Lock()


class Person:
    def __init__(self, number: int):
        # Every person comes from an address of their own, as they would through the proxy.
        self.http = httpx.Client(base_url=BASE, timeout=30, headers={"origin": ORIGIN, "x-forwarded-for": f"10.9.{number // 250}.{number % 250 + 1}"})
        self.password = secrets.token_urlsafe(16)
        self("signup", "POST", "/api/auth/signup", json={"name": f"load-{secrets.token_hex(5)}", "password": self.password})

    def __call__(self, name: str, method: str, path: str, **more):
        start = time.perf_counter()
        reply = self.http.request(method, path, **more)
        with lock:
            times[name].append((time.perf_counter() - start) * 1000)
            codes[name, reply.status_code] += 1
        return reply.json() if reply.content and "json" in reply.headers.get("content-type", "") else None

    def project(self) -> str:
        made = self("upload", "POST", "/api/projects/upload?name=load.zip", content=ZIP)
        if "id" not in made:
            sys.exit(f"The upload failed: {made}")
        number = made["id"]
        start = time.monotonic()
        while (state := self("poll", "GET", f"/api/projects/{number}")["state"]) not in ("ready", "failed"):
            time.sleep(0.5)
        print(f"import: {state} after {time.monotonic() - start:.1f} s")
        return number

    def use(self, project: str, until: float) -> None:
        while time.monotonic() < until:
            self("projects", "GET", "/api/projects")
            self("overview", "GET", f"/api/projects/{project}")
            files = self("files", "GET", f"/api/projects/{project}/files")
            self("file", "GET", f"/api/projects/{project}/file", params={"path": files[0]["path"]})
            self("progress", "GET", f"/api/projects/{project}/progress")
            made = self("practice", "POST", f"/api/projects/{project}/practices", json={"mode": "quiz", "count": 5})
            if "id" not in made:
                continue
            for item in self("read practice", "GET", f"/api/practices/{made['id']}")["answers"]:
                choice = list(range(len(item["options"]))) if item["type"] == "order" else [0]
                self("answer", "POST", f"/api/answers/{item['id']}", json={"choice": choice})


def main() -> None:
    people = [Person(n) for n in range(PEOPLE)]
    projects = [None] * PEOPLE
    many = [threading.Thread(target=lambda n=n: projects.__setitem__(n, people[n].project())) for n in range(min(PEOPLE, 4))]
    [t.start() for t in many]
    [t.join() for t in many]
    start = time.monotonic()
    # Four accounts with a project, each used in several browsers at the same time.
    users = [threading.Thread(target=people[n % 4].use, args=(projects[n % 4], start + SECONDS)) for n in range(PEOPLE)]
    [t.start() for t in users]
    [t.join() for t in users]
    seconds = time.monotonic() - start
    print(f"{PEOPLE} at the same time, {sum(map(len, times.values())) / seconds:.0f} requests per second")
    for name, found in times.items():
        found.sort()
        states = ", ".join(f"{code}: {number}" for (what, code), number in sorted(codes.items()) if what == name)
        print(f"{name:14} {len(found):6}  middle {statistics.median(found):6.0f} ms  slowest 5% from {found[int(len(found) * 0.95)]:6.0f} ms  {states}")
    for person in people:
        person("leave", "DELETE", "/api/auth/me", json={"password": person.password})


main()
