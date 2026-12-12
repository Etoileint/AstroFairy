from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path, PurePosixPath
from typing import Any, cast
from urllib.parse import unquote, urlsplit

from astrofairy._paths import native_path

ROOT = Path(__file__).resolve().parents[1]
OBJECT_ID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")


def tool_environment() -> dict[str, str]:
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_") and key not in {"PYTHONPATH", "PYTHONHOME"}
    }
    environment.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_TERMINAL_PROMPT="0",
        GIT_NO_REPLACE_OBJECTS="1",
        GIT_GRAFT_FILE=os.devnull,
    )
    return environment


def git(*arguments: str, root: Path = ROOT) -> bytes:
    program = shutil.which("git")
    if program is None:
        raise FileNotFoundError("Git is required")
    return subprocess.run(
        [program, *arguments],
        cwd=root,
        env=tool_environment(),
        capture_output=True,
        check=True,
    ).stdout


def commit_id(value: str, *, root: Path = ROOT) -> str:
    if not OBJECT_ID.fullmatch(value):
        raise ValueError("Use a full immutable Git commit object id")
    if git("cat-file", "-t", value, root=root).strip() != b"commit":
        raise ValueError("The source object must be a Git commit")
    return value


def relative_name(value: str) -> str:
    path = PurePosixPath(value)
    if (
        not value
        or path.is_absolute()
        or "\\" in value
        or ":" in value
        or any(part in {".", "..", ""} for part in value.split("/"))
        or any(ord(character) < 32 for character in value)
        or path.as_posix() != value
    ):
        raise ValueError("Expected a canonical relative POSIX path")
    return value


def source_file(path: Path, *, root: Path = ROOT) -> Path:
    boundary = root.resolve()
    if not path.absolute().is_relative_to(root.absolute()):
        raise ValueError("Source references must belong to the checkout")
    for parent in (path, *path.parents):
        if parent.absolute() == root.absolute():
            break
        if parent.is_symlink() or parent.is_junction():
            raise ValueError("Source references must not redirect")
    if not path.resolve().is_relative_to(boundary) or not path.is_file():
        raise ValueError("Source reference is missing or not an ordinary file")
    return path


def digest_file(path: Path) -> dict[str, Any]:
    with native_path(path.absolute()).open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
        size = os.fstat(stream.fileno()).st_size
    return {"bytes": size, "sha256": checksum}


def digest_bytes(data: bytes) -> dict[str, Any]:
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def json_value(data: str | bytes) -> Any:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON member: " + key)
            result[key] = value
        return result

    def constant(value: str) -> Any:
        raise ValueError("Non-JSON numeric constant: " + value)

    return json.loads(data, object_pairs_hook=pairs, parse_constant=constant)


def read_object(path: Path) -> dict[str, Any]:
    value = json_value(native_path(path.absolute()).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError("Expected a JSON object: " + str(path))
    return cast("dict[str, Any]", value)


def atomic_write(path: Path, data: bytes) -> None:
    target = native_path(path.absolute())
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=".af-record-", dir=target.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def evaluation_path(path: Path, *, root: Path = ROOT) -> Path:
    checkout = root.resolve()
    native_checkout = native_path(checkout)
    allowed = native_checkout / ".evaluation"
    lexical = path.absolute()
    result = native_path(lexical.resolve())
    if result == allowed or not result.is_relative_to(allowed):
        raise ValueError("New execution outputs belong below this checkout's .evaluation directory")
    for parent in (lexical, *lexical.parents):
        if parent in (checkout, native_checkout):
            break
        if parent.is_symlink() or parent.is_junction():
            raise ValueError("Execution evidence paths must not redirect")
    return result


def new_output(path: Path, *, root: Path = ROOT) -> Path:
    result = evaluation_path(path, root=root)
    result.mkdir(parents=True, exist_ok=False)
    return result


def git_files(commit: str, *, root: Path = ROOT) -> dict[str, tuple[str, str]]:
    commit_id(commit, root=root)
    result = {}
    for record in git("ls-tree", "-rz", "--full-tree", commit, root=root).split(b"\0"):
        if not record:
            continue
        identity, raw_name = record.split(b"\t", 1)
        mode, kind, object_id = identity.decode("ascii").split()
        name = relative_name(raw_name.decode("utf-8"))
        if kind != "blob" or mode not in {"100644", "100755", "120000"}:
            raise ValueError("Unsupported source-tree entry: " + name)
        result[name] = (mode, object_id)
    return result


def blob(object_id: str, *, root: Path = ROOT) -> bytes:
    if not OBJECT_ID.fullmatch(object_id):
        raise ValueError("Invalid Git blob identity")
    return git("cat-file", "blob", object_id, root=root)


def worktree_changes(commit: str, *, root: Path = ROOT) -> list[dict[str, Any]]:
    commit_id(commit, root=root)
    raw = git("diff", "--no-renames", "--raw", "-z", commit, "--", root=root).split(b"\0")
    modes = {}
    for offset in range(0, len(raw) - 1, 2):
        if raw[offset]:
            modes[raw[offset + 1].decode("utf-8")] = raw[offset].split()[1].decode("ascii")
    baseline = git_files(commit, root=root)
    listed = git("ls-files", "--cached", "--others", "--exclude-standard", "-z", root=root)
    result = []
    names = set(baseline) | {item.decode("utf-8") for item in listed.split(b"\0") if item}
    for name in sorted(names):
        relative_name(name)
        if name.startswith("docs/development/notes/"):
            continue
        path = root / name
        for parent in path.parents:
            if parent == root:
                break
            if parent.is_symlink() or parent.is_junction():
                raise ValueError("Source capture refuses redirected ancestors: " + name)
        if path.is_symlink():
            data = os.fsencode(path.readlink())
            object_hash = hashlib.new("sha1" if len(commit) == 40 else "sha256", usedforsecurity=False)
            object_hash.update(b"blob " + str(len(data)).encode("ascii") + b"\0" + data)
            row = {"kind": "symlink", "mode": "120000", **digest_bytes(data)}
            object_id = object_hash.hexdigest()
        elif path.is_file():
            mode = modes.get(
                name, baseline.get(name, ("100755" if path.stat().st_mode & 0o111 else "100644", ""))[0]
            )
            with native_path(path.absolute()).open("rb") as stream:
                before = os.fstat(stream.fileno())
                object_hash = hashlib.new("sha1" if len(commit) == 40 else "sha256", usedforsecurity=False)
                object_hash.update(b"blob " + str(before.st_size).encode("ascii") + b"\0")
                content_hash = hashlib.sha256()
                while chunk := stream.read(1024 * 1024):
                    object_hash.update(chunk)
                    content_hash.update(chunk)
                after = os.fstat(stream.fileno())
                if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                    after.st_size,
                    after.st_mtime_ns,
                    after.st_ctime_ns,
                ):
                    raise ValueError("Source changed during note capture: " + name)
            row = {"kind": "file", "mode": mode, "bytes": before.st_size, "sha256": content_hash.hexdigest()}
            object_id = object_hash.hexdigest()
        elif not path.exists() or (name in baseline and path.is_dir()):
            row = {"kind": "deleted"}
            object_id = ""
        else:
            raise ValueError("Unsupported changed source entry: " + name)
        if row["kind"] != "deleted" and baseline.get(name) == (row["mode"], object_id):
            continue
        result.append({"path": name, **row})
    return result


def repository_id(*, root: Path = ROOT) -> str:
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    homepage = project["project"]["urls"]["Homepage"]
    if not isinstance(homepage, str):
        raise TypeError("Project Homepage must be a string")
    url = urlsplit(homepage)
    name = url.path.strip("/")
    if (
        url.scheme != "https"
        or url.netloc != "github.com"
        or url.query
        or url.fragment
        or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", name)
    ):
        raise ValueError("The release/evidence profile requires a canonical public GitHub repository URL")
    return name


def check_links(text: str, path: Path, *, root: Path = ROOT) -> None:
    source = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    repository = repository_id(root=root)
    for raw in re.findall(r"\]\(([^)]+)\)", source):
        target = raw.strip("<>")
        url = urlsplit(target)
        if url.scheme or target.startswith("#"):
            prefix = "/" + repository + "/blob/"
            if url.netloc == "github.com" and url.path.startswith(prefix):
                reference, separator, name = url.path.removeprefix(prefix).partition("/")
                commit_id(reference, root=root)
                if not separator:
                    raise ValueError("A pinned source reference needs a path")
                name = relative_name(unquote(name))
                git("cat-file", "-e", reference + ":" + name, root=root)
            continue
        name = unquote(url.path)
        if not name:
            continue
        resolved = (path.parent / name).resolve()
        if Path(name).is_absolute() or not resolved.is_relative_to(root.resolve()) or not resolved.exists():
            raise ValueError("Missing or foreign live reference: " + target)
