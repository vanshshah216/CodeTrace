"""python -m codetrace_server api | worker online | worker offline | migrate | keys | secrets FOLDER | status
| ai-key FOLDER [SERVICE | off] | ai-test"""

from __future__ import annotations

import sys
from pathlib import Path

from . import logs
from .config import read


def main() -> None:
    command = sys.argv[1:]
    if command == ["keys"]:
        from .security import new_seal

        private, public = new_seal()
        print(f"SEAL_PRIVATE_KEY={private}\nSEAL_PUBLIC_KEY={public}")
        return
    logs.start()
    if command == ["api"]:
        import uvicorn

        from .main import create_app

        uvicorn.run(create_app(), host=read("HOST", "127.0.0.1"), port=int(read("PORT", "8000")), log_config=None, server_header=False, proxy_headers=False,
                    timeout_keep_alive=65, limit_concurrency=200, h11_max_incomplete_event_size=32_000)
    elif command[:1] == ["worker"] and command[1:] in (["online"], ["offline"]):
        from .worker import run

        run(command[1])
    elif command == ["migrate"]:
        from .setup import migrate

        migrate()
    elif command[:1] == ["secrets"] and len(command) == 2:
        from .setup import make_secrets

        make_secrets(Path(command[1]))
    elif command[:1] == ["ai-key"] and len(command) in (2, 3):
        from .included import ask

        print(ask(Path(command[1]), command[2] if len(command) == 3 else "groq"))
    elif command == ["ai-test"]:
        from .included import test

        sys.exit(test())
    elif command == ["status"]:
        from .status import show

        sys.exit(show())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
