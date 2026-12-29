import io
import os
import stat
import zipfile

import pytest

from codetrace.analyze import open_workspace
from codetrace.ingest import GITHUB_URL, IngestError, Limits, _GitHubOnly, download_github, extract_zip, open_project


def make_zip(path, entries):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as bundle:
        for name, data in entries:
            bundle.writestr(name, data)
    return path


def test_extracts_normal_files(tmp_path):
    archive = make_zip(tmp_path / "a.zip", [("src/app.py", "x = 1"), ("node_modules/x/i.js", "no")])
    out = tmp_path / "out"
    out.mkdir()
    extract_zip(archive, out)
    assert (out / "src/app.py").read_text() == "x = 1"
    assert not (out / "node_modules").exists()


@pytest.mark.parametrize(
    "name",
    ["../evil.py", "a/../../evil.py", "/etc/passwd", "C:/evil.py", "..\\evil.py", "a.py:stream", ".. /evil.py", "a/.. /.. /evil.py",
     "//server/share/evil.py"],
)
def test_rejects_unsafe_paths(tmp_path, name):
    archive = make_zip(tmp_path / "a.zip", [(name, "bad")])
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(IngestError):
        extract_zip(archive, out)
    assert not list(out.rglob("*")) and not (tmp_path / "evil.py").exists()


@pytest.mark.parametrize("name", ["con.py", "aux", "com¹.py", "a?.py", "a\nb.py", "\x1b[2Ja.py", "a.py ", "a.py.", "x" * 300 + ".py"])
def test_leaves_out_names_that_some_computers_cannot_store(tmp_path, name):
    entry = zipfile.ZipInfo("placeholder")
    entry.filename = name  # ZipInfo would tidy the name up
    archive = make_zip(tmp_path / "a.zip", [(entry, "bad"), ("ok.py", "")])
    with open_project(str(archive)) as root:
        assert [p.name for p in root.iterdir()] == ["ok.py"]
    assert not root.exists()


def test_paths_longer_than_windows_allows(tmp_path):
    name = "/".join(["d" * 60] * 8) + "/a.py"
    with open_project(str(make_zip(tmp_path / "a.zip", [(name, "x = 1")]))) as root:
        assert list(open_workspace(root).files) == [name]
    assert not root.exists()


def test_a_name_used_for_a_file_and_a_folder(tmp_path):
    for number, names in enumerate((["a", "a/b.py"], ["a", "a/b/c.py"], ["a/b.py", "a"])):
        with open_project(str(make_zip(tmp_path / f"{number}.zip", [(n, "x = 1") for n in names]))) as root:
            assert [p.name for p in root.iterdir()] == ["a"]


def test_a_damaged_zip(tmp_path):
    archive = make_zip(tmp_path / "a.zip", [("a.py", "x = 1\n" * 5000)])
    data = bytearray(archive.read_bytes())
    data[40:60] = b"\xff" * 20
    archive.write_bytes(data)
    with pytest.raises(IngestError, match="damaged"), open_project(str(archive)):
        pass


def test_skips_symlinks(tmp_path):
    link = zipfile.ZipInfo("link.py")
    link.external_attr = (stat.S_IFLNK | 0o777) << 16
    archive = make_zip(tmp_path / "a.zip", [(link, "/etc/passwd"), ("ok.py", "")])
    out = tmp_path / "out"
    out.mkdir()
    extract_zip(archive, out)
    assert [p.name for p in out.iterdir()] == ["ok.py"]


def test_stops_a_zip_bomb(tmp_path):
    archive = make_zip(tmp_path / "a.zip", [(f"{i}.py", b"0" * 1_000_000) for i in range(5)])
    assert archive.stat().st_size < 50_000
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(IngestError, match="too large"):
        extract_zip(archive, out, Limits(total_bytes=2_000_000))
    assert sum(p.stat().st_size for p in out.iterdir()) <= 2_000_000


def test_limits_file_count_and_size(tmp_path):
    many = make_zip(tmp_path / "many.zip", [(f"{i}.py", "") for i in range(11)])
    big = make_zip(tmp_path / "big.zip", [("big.py", b"0" * 5000), ("small.py", b"0")])
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(IngestError, match="files"):
        extract_zip(many, out, Limits(files=10))
    other = tmp_path / "other"
    other.mkdir()
    extract_zip(big, other, Limits(file_bytes=1000))
    assert [p.name for p in other.iterdir()] == ["small.py"]


def test_rejects_something_that_is_not_a_zip(tmp_path):
    fake = tmp_path / "a.zip"
    fake.write_bytes(b"hello")
    with pytest.raises(IngestError, match="not a valid ZIP"), open_project(str(fake)):
        pass


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/a/b", "https://github.com.evil.com/a/b", "https://evil.com/a/b", "https://github.com/a",
        "https://user:pw@github.com/a/b", "https://github.com/--upload-pack=x/b", "https://github.com/a/..",
        "file:///etc", "https://github.com/a/b --x", "ext::sh -c id",
    ],
)
def test_rejects_other_links_without_opening_them(tmp_path, url, monkeypatch):
    monkeypatch.setattr("urllib.request.build_opener", lambda *a: pytest.fail("nothing may be opened"))
    with pytest.raises(IngestError):
        download_github(url, tmp_path)


@pytest.mark.parametrize("url", ["https://github.com/a/b", "https://github.com/a/b.git", "https://github.com/a/b/",
                                 "https://github.com/a-1/b.c_d/tree/main/src"])
def test_accepts_github_links(url):
    assert GITHUB_URL.fullmatch(url)


def test_temporary_copy_is_removed(tmp_path):
    archive = make_zip(tmp_path / "a.zip", [("a.py", "x = 1")])
    with open_project(str(archive)) as root:
        os.chmod(root / "a.py", stat.S_IREAD)
        assert (root / "a.py").exists()
    assert not root.exists()


class FakeGitHub:
    """Stands in for the network: answers every request with the same bytes."""

    def __init__(self, data):
        self.data, self.opened = data, []

    def open(self, url, timeout):
        self.opened.append(url)
        return io.BufferedReader(io.BytesIO(self.data))


def test_paths_from_a_github_link_start_at_the_project_root(tmp_path, monkeypatch):
    archive = make_zip(tmp_path / "a.zip", [("b-123abc/app.py", "x = 1"), ("b-123abc/src/c.py", "")])
    github = FakeGitHub(archive.read_bytes())
    monkeypatch.setattr("urllib.request.build_opener", lambda *a: github)
    with open_project("https://github.com/a/b/tree/main") as root:
        assert sorted(p.name for p in root.iterdir()) == ["app.py", "src"]
    assert github.opened == ["https://github.com/a/b/archive/HEAD.zip"] and not root.exists()


def test_a_github_download_stops_at_its_limits(tmp_path, monkeypatch):
    monkeypatch.setattr("urllib.request.build_opener", lambda *a: FakeGitHub(b"0" * 1_000_000))
    with pytest.raises(IngestError, match="too large"):
        download_github("https://github.com/a/b", tmp_path, Limits(total_bytes=200_000))
    assert (tmp_path / "download.zip").stat().st_size <= 200_000
    (tmp_path / "download.zip").unlink()
    with pytest.raises(IngestError, match="too long"):
        download_github("https://github.com/a/b", tmp_path, Limits(download_seconds=-1))


@pytest.mark.parametrize("url", ["http://github.com/a", "https://github.com.evil.com/a", "http://169.254.169.254/", "file:///etc/passwd"])
def test_a_github_download_cannot_be_sent_elsewhere(url):
    with pytest.raises(IngestError, match="another site"):
        _GitHubOnly().redirect_request(None, None, 302, "Found", {}, url)
