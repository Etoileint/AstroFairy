from __future__ import annotations

import argparse
import json
import re
import tomllib
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path

from dev._records import (
    ROOT,
    atomic_write,
    blob,
    check_links,
    commit_id,
    digest_bytes,
    git,
    git_files,
    json_bytes,
    read_object,
    relative_name,
    source_file,
    worktree_changes,
)

KINDS = {"checkpoint", "handoff", "retrospective"}
SECTIONS = (
    "Context and scope",
    "Work and observations",
    "Decisions and reasons",
    "Uncertainty and remaining work",
    "Continuation",
    "References",
)
METADATA = {"id", "title", "recorded_at", "occurred_on", "kind", "topics", "baseline_commit", "state_sha256"}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")


def notes_root(root: Path) -> Path:
    return root / "docs/development/notes"


def timestamp() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def parse_note(path: Path, *, root: Path = ROOT, content: bool = True) -> tuple[dict[str, Any], str]:
    source_file(path, root=root)
    text = path.read_text(encoding="utf-8")
    if not text.startswith("+++\n") or "\n+++\n" not in text[4:]:
        raise ValueError("Notes require TOML front matter: " + str(path))
    header, body = text[4:].split("\n+++\n", 1)
    metadata = tomllib.loads(header)
    if set(metadata) != METADATA:
        raise ValueError("Missing or unknown note metadata fields: " + str(path))
    for key in METADATA - {"topics"}:
        if not isinstance(metadata[key], str) or not metadata[key].strip():
            raise ValueError("Note metadata requires nonempty strings: " + key)
    if metadata["id"] != path.parent.name or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*", metadata["id"]
    ):
        raise ValueError("Note identity must equal its dated folder name")
    created = datetime.fromisoformat(metadata["recorded_at"])
    occurred = date.fromisoformat(metadata["occurred_on"])
    if (
        created.tzinfo is None
        or occurred > created.date()
        or metadata["id"][:10] != created.date().isoformat()
    ):
        raise ValueError("Note dates need a timezone and an honest occurrence date")
    if metadata["kind"] not in KINDS:
        raise ValueError("Unknown note kind")
    topics = metadata["topics"]
    if not isinstance(topics, list) or not topics or len(set(topics)) != len(topics):
        raise ValueError("Notes require unique topics")
    if not all(isinstance(topic, str) and SLUG.fullmatch(topic) for topic in topics):
        raise ValueError("Topics must be lowercase slugs")
    commit_id(metadata["baseline_commit"], root=root)
    state_path = path.with_name("state.json")
    source_file(state_path, root=root)
    data = state_path.read_bytes()
    if digest_bytes(data)["sha256"] != metadata["state_sha256"]:
        raise ValueError("The note's source-state digest does not match")
    state = read_object(state_path)
    if (
        set(state) != {"format", "note_id", "baseline_commit", "captured_at", "excluded", "changes"}
        or state["format"] != 1
        or state["note_id"] != metadata["id"]
        or state["baseline_commit"] != metadata["baseline_commit"]
        or state["excluded"] != ["docs/development/notes/"]
    ):
        raise ValueError("Invalid source-state envelope")
    if datetime.fromisoformat(state["captured_at"]).tzinfo is None:
        raise ValueError("Source-state capture needs an explicit timezone")
    names = set()
    for row in state["changes"]:
        name = relative_name(row["path"])
        if name in names or name.startswith("docs/development/notes/"):
            raise ValueError("Duplicate or self-referential source-state entry")
        names.add(name)
        expected = (
            {"path", "kind"} if row["kind"] == "deleted" else {"path", "kind", "mode", "bytes", "sha256"}
        )
        if set(row) != expected or row["kind"] not in {"file", "symlink", "deleted"}:
            raise ValueError("Invalid source-state member")
        if row["kind"] != "deleted" and (
            type(row["bytes"]) is not int
            or row["bytes"] < 0
            or not isinstance(row["sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", row["sha256"])
            or row["mode"] not in ({"120000"} if row["kind"] == "symlink" else {"100644", "100755"})
        ):
            raise ValueError("Invalid source-state member identity")
    if content:
        if "<!-- FILL -->" in body:
            raise ValueError("Finish the note's authored sections before checking it")
        for heading in SECTIONS:
            match = re.search(
                r"^## " + re.escape(heading) + r"\n(.*?)(?=^## |\Z)", body, re.MULTILINE | re.DOTALL
            )
            if not match or not match[1].strip():
                raise ValueError("Missing note section: " + heading)
        check_links(body, path, root=root)
    return metadata, body


def render(metadata: dict[str, Any], body: str) -> bytes:
    lines = [key + " = " + json.dumps(value, ensure_ascii=False) for key, value in metadata.items()]
    return ("+++\n" + "\n".join(lines) + "\n+++\n" + body).encode("utf-8")


def capture(path: Path, *, root: Path = ROOT) -> None:
    metadata, body = parse_note(path, root=root, content=False)
    state = {
        "format": 1,
        "note_id": metadata["id"],
        "baseline_commit": metadata["baseline_commit"],
        "captured_at": timestamp(),
        "excluded": ["docs/development/notes/"],
        "changes": worktree_changes(metadata["baseline_commit"], root=root),
    }
    data = json_bytes(state)
    metadata["state_sha256"] = digest_bytes(data)["sha256"]
    atomic_write(path.with_name("state.json"), data)
    atomic_write(path, render(metadata, body))


def create(
    slug: str, title: str, topics: list[str], kind: str, occurred_on: str | None, *, root: Path = ROOT
) -> Path:
    if not SLUG.fullmatch(slug) or not title.strip() or any(ord(c) < 32 for c in title):
        raise ValueError("Provide a canonical slug and a single-line title")
    if kind not in KINDS or not topics or not all(SLUG.fullmatch(t) for t in topics):
        raise ValueError("Invalid note kind or topics")
    if kind == "retrospective" and occurred_on is None:
        raise ValueError("Retrospective notes require their actual occurrence date")
    now = timestamp()
    note_id = now[:10] + "-" + slug
    baseline = git("rev-parse", "HEAD", root=root).decode().strip()
    folder = notes_root(root) / note_id
    folder.mkdir(parents=True, exist_ok=False)
    state = {
        "format": 1,
        "note_id": note_id,
        "baseline_commit": baseline,
        "captured_at": now,
        "excluded": ["docs/development/notes/"],
        "changes": worktree_changes(baseline, root=root),
    }
    data = json_bytes(state)
    metadata = {
        "id": note_id,
        "title": title,
        "recorded_at": now,
        "occurred_on": occurred_on or now[:10],
        "kind": kind,
        "topics": sorted(set(topics)),
        "baseline_commit": baseline,
        "state_sha256": digest_bytes(data)["sha256"],
    }
    body = "\n# " + title + "\n\n" + "\n\n".join("## " + s + "\n\n<!-- FILL -->" for s in SECTIONS) + "\n"
    (folder / "state.json").write_bytes(data)
    path = folder / "README.md"
    path.write_bytes(render(metadata, body))
    return path


def collect(*, root: Path = ROOT) -> list[tuple[dict[str, Any], Path]]:
    records = []
    for folder in sorted(notes_root(root).iterdir()):
        if folder.is_file():
            if folder.name not in {"README.md", "INDEX.md"}:
                raise ValueError("Unexpected file in note index root: " + folder.name)
            continue
        if folder.is_symlink() or {p.name for p in folder.iterdir()} != {"README.md", "state.json"}:
            raise ValueError("Incomplete or redirected note folder: " + folder.name)
        metadata, _body = parse_note(folder / "README.md", root=root)
        records.append((metadata, folder / "README.md"))
    return sorted(records, key=lambda row: row[0]["id"], reverse=True)


def index(*, root: Path = ROOT) -> bytes:
    lines = [
        "# Developer notes index",
        "",
        "Generated by `python -m dev.notes index --write`; read the relevant topics only.",
        "",
        "| Recorded | Note | Kind | Topics |",
        "|---|---|---|---|",
    ]
    for record, path in collect(root=root):
        title = record["title"].replace("|", "\\|").replace("[", "\\[").replace("]", "\\]")
        lines.append(
            f"| {record['recorded_at'][:10]} | [{title}]"
            f"({path.relative_to(notes_root(root)).as_posix()}) | {record['kind']} | "
            f"{', '.join(record['topics'])} |"
        )
    return ("\n".join(lines) + "\n").encode("utf-8")


def verify_state(path: Path, against: str, *, root: Path = ROOT) -> None:
    metadata, _body = parse_note(path, root=root)
    baseline = git_files(metadata["baseline_commit"], root=root)
    target = git_files(commit_id(against, root=root), root=root)
    changes = []
    for name in sorted(set(baseline) | set(target)):
        if name.startswith("docs/development/notes/") or baseline.get(name) == target.get(name):
            continue
        if name not in target:
            changes.append({"path": name, "kind": "deleted"})
        else:
            mode, object_id = target[name]
            changes.append(
                {
                    "path": name,
                    "kind": "symlink" if mode == "120000" else "file",
                    "mode": mode,
                    **digest_bytes(blob(object_id, root=root)),
                }
            )
    if changes != read_object(path.with_name("state.json"))["changes"]:
        raise ValueError("The commit does not reproduce the note's captured source changes")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create, capture and discover bounded developer work records"
    )
    modes = parser.add_subparsers(dest="operation", required=True)
    new = modes.add_parser("new")
    new.add_argument("slug")
    new.add_argument("--title", required=True)
    new.add_argument("--topic", action="append", required=True)
    new.add_argument("--kind", choices=sorted(KINDS), default="checkpoint")
    new.add_argument("--occurred-on")
    modes.add_parser("check")
    listing = modes.add_parser("list")
    listing.add_argument("--topic")
    updating = modes.add_parser("index")
    updating.add_argument("--write", action="store_true")
    updating.add_argument("--check", action="store_true")
    capturing = modes.add_parser("capture")
    capturing.add_argument("note")
    verifying = modes.add_parser("verify-state")
    verifying.add_argument("note")
    verifying.add_argument("--commit", required=True)
    args = parser.parse_args()
    if args.operation == "new":
        print(create(args.slug, args.title, args.topic, args.kind, args.occurred_on))
    elif args.operation in {"capture", "verify-state"}:
        path = notes_root(ROOT) / relative_name(args.note) / "README.md"
        if args.operation == "capture":
            capture(path)
        else:
            verify_state(path, args.commit)
        print("Note source state verified or captured: " + args.note)
    elif args.operation == "list":
        print(
            json.dumps(
                [r for r, _p in collect() if not args.topic or args.topic in r["topics"]],
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        expected = index()
        path = notes_root(ROOT) / "INDEX.md"
        if args.operation == "index" and args.write:
            atomic_write(path, expected)
        elif not path.exists() or path.read_bytes() != expected:
            raise ValueError("Developer note index is stale; run python -m dev.notes index --write")
        print("Developer notes and derived index agree")


if __name__ == "__main__":
    main()
