"""Download one public repository without running anything in it. Usage: fetch.py <owner/repo> <folder>"""

import sys
from pathlib import Path

from codetrace.ingest import IngestError, download_github

name, folder = sys.argv[1], Path(sys.argv[2]) / sys.argv[1].replace("/", "_")
if not (folder / "repo").exists():
    folder.mkdir(parents=True, exist_ok=True)
    try:
        download_github(f"https://github.com/{name}", folder)
    except IngestError as error:
        sys.exit(f"{name}: {error}")
