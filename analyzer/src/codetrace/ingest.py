"""Bring a project onto disk safely. Nothing in the project is ever executed."""

from __future__ import annotations

import contextlib
import os
import re
import shutil
import stat
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
import zlib
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

GITHUB_URL = re.compile(
    r"https://github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/([A-Za-z0-9._-]{1,100}?)(?:\.git)?/?(?:tree/[^\s]*)?"
)
DOWNLOAD_HOSTS = ("https://github.com/", "https://codeload.github.com/")
LEFT_OUT = {".git", "node_modules", "__macosx"}
# Names that Windows can't store, or takes for a device such as the printer.
UNUSABLE = re.compile(r'[<>"|?*\x00-\x1f]|[. ]$|^(con|prn|aux|nul|conin\$|conout\$|(com|lpt)[\d¹²³])\s*(\..*)?$', re.IGNORECASE)
CHUNK = 1 << 16


class IngestError(Exception):
    """The project can't be used. The message is safe to show to the user."""


@dataclass(frozen=True)
class Limits:
    total_bytes: int = 200 * 1024 * 1024
    file_bytes: int = 20 * 1024 * 1024
    files: int = 20_000
    depth: int = 40
    download_seconds: int = 120


@contextlib.contextmanager
def open_project(source: str, limits: Limits = Limits()) -> Iterator[Path]:
    """Yield a folder holding the project. Temporary copies are removed afterwards."""
    local = Path(source)
    if local.is_dir():
        yield local.resolve()
        return
    work = _long(Path(tempfile.mkdtemp(prefix="codetrace-")))
    try:
        if local.is_file():
            extract_zip(local, work, limits)
        elif source.startswith(("http://", "https://")):
            download_github(source, work, limits)
        else:
            raise IngestError("Give a folder, a .zip file or a https://github.com/owner/repo link.")
        repo = work / "repo"
        yield repo if source.startswith("https://") and repo.is_dir() else work
    finally:
        shutil.rmtree(work, onexc=_force_remove)


def extract_zip(archive: Path, destination: Path, limits: Limits = Limits()) -> None:
    if not zipfile.is_zipfile(archive):
        raise IngestError("This file is not a valid ZIP archive.")
    root = _long(destination)
    written = count = 0
    try:
        with zipfile.ZipFile(archive) as bundle:
            for entry in bundle.infolist():
                if entry.is_dir():
                    continue
                if stat.S_ISLNK(entry.external_attr >> 16):
                    continue  # a link can point outside the project
                if entry.flag_bits & 0x1:
                    raise IngestError("This ZIP is password-protected.")
                if entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                    raise IngestError("This ZIP is packed in an unusual way. Pack it again as a normal ZIP.")
                path = _safe_path(entry.filename, limits)
                if path is None or LEFT_OUT & {part.lower() for part in path.parts}:
                    continue
                count += 1
                if count > limits.files:
                    raise IngestError(f"This project has more than {limits.files:,} files.")
                target = root.joinpath(*path.parts)
                if not target.resolve().is_relative_to(root):
                    raise IngestError("This ZIP contains an unsafe path.")
                if target.exists():
                    continue  # duplicate entry, or a name that differs only by case
                try:
                    target.parent.mkdir(parents=True, exist_ok=True)
                except (FileExistsError, NotADirectoryError):
                    continue  # one name used for both a file and a folder
                # Sizes in the ZIP header can lie, so count the bytes as they are written.
                with bundle.open(entry) as src, open(target, "xb") as out:
                    size = 0
                    while chunk := src.read(CHUNK):
                        size += len(chunk)
                        written += len(chunk)
                        if written > limits.total_bytes:
                            raise IngestError("This project is too large once unpacked.")
                        if size > limits.file_bytes:
                            break
                        out.write(chunk)
                if size > limits.file_bytes:
                    target.unlink()
    except (zipfile.BadZipFile, zlib.error, NotImplementedError, EOFError, ValueError) as error:
        raise IngestError("This ZIP is damaged or uses an unsupported format.") from error
    except OSError as error:
        raise IngestError("This ZIP couldn't be unpacked. It may be damaged, or the disk may be full.") from error


def _safe_path(name: str, limits: Limits) -> PurePosixPath | None:
    """Where an entry of a ZIP may go. None for a name that some computers can't store."""
    path = PurePosixPath(name.replace("\\", "/"))
    # Windows ignores dots and spaces at the end of a name, so `.. ` can be as dangerous as `..`.
    climbs = any(":" in part or not part.strip(". ") for part in path.parts)
    if climbs or path.is_absolute() or not path.parts or len(path.parts) > limits.depth:
        raise IngestError("This ZIP contains an unsafe path.")
    if any(UNUSABLE.search(part) or len(part.encode()) > 255 for part in path.parts) or len(str(path).encode()) > 2000:
        return None
    return path


class _GitHubOnly(urllib.request.HTTPRedirectHandler):
    """GitHub passes a download on to codeload.github.com. Follow it there and nowhere else."""

    def redirect_request(self, request, response, code, message, headers, url):
        if not url.startswith(DOWNLOAD_HOSTS):
            raise IngestError("GitHub sent this download to another site, so it was stopped.")
        return super().redirect_request(request, response, code, message, headers, url)


def github_archive(url: str) -> tuple[str, str]:
    """The name of a repository and the address of its latest version as a ZIP."""
    match = GITHUB_URL.fullmatch(url.strip())
    if not match or not match.group(2).strip("."):
        raise IngestError("Only links like https://github.com/owner/repo are supported.")
    return match.group(2), f"https://github.com/{match.group(1)}/{match.group(2)}/archive/HEAD.zip"


def fetch_github(url: str, archive: Path, limits: Limits = Limits()) -> None:
    """Save the latest version as a ZIP, without opening it."""
    clean = github_archive(url)[1]
    deadline, size = time.monotonic() + limits.download_seconds, 0
    try:
        opener = urllib.request.build_opener(_GitHubOnly)
        with opener.open(clean, timeout=20) as response, open(archive, "xb") as out:
            while chunk := response.read1(CHUNK):
                size += len(chunk)
                if size > limits.total_bytes:
                    raise IngestError("This repository is too large.")
                if time.monotonic() > deadline:
                    raise IngestError("The download took too long. The repository may be too large.")
                out.write(chunk)
    except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
        raise IngestError("Couldn't download this repository. Check that it exists and is public.") from error


def download_github(url: str, destination: Path, limits: Limits = Limits()) -> None:
    """Put the latest version in `destination/repo`. It arrives as a ZIP, so the ZIP checks protect it too."""
    archive, unpacked = destination / "download.zip", destination / "unpacked"
    fetch_github(url, archive, limits)
    unpacked.mkdir()
    extract_zip(archive, unpacked, limits)
    archive.unlink()
    top = next(unpacked.iterdir(), None)  # GitHub puts everything in one folder, `repo-version`
    if top is None:
        raise IngestError("This repository has no files.")
    top.rename(destination / "repo")
    unpacked.rmdir()


def _long(folder: Path) -> Path:
    """The full path, in the form that lets Windows use names longer than 260 characters."""
    full = str(folder.resolve())
    return Path("\\\\?\\" + full) if os.name == "nt" and not full.startswith("\\\\") else Path(full)


def _force_remove(function, path, _error) -> None:
    """Windows refuses to delete a read-only file."""
    os.chmod(path, stat.S_IWRITE)
    function(path)
