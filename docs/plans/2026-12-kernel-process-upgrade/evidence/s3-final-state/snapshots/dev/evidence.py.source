from __future__ import annotations

import argparse
import base64
import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast, override
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker, ValidationError

from dev._records import (
    ROOT,
    atomic_write,
    commit_id,
    digest_file,
    json_bytes,
    json_value,
    new_output,
    read_object,
    relative_name,
    repository_id,
    source_file,
)

if TYPE_CHECKING:
    from collections.abc import Iterator
    from http.client import HTTPResponse


def catalog(*, root: Path = ROOT) -> dict[str, Any]:
    value = read_object(root / "docs/development/evidence-index.json")
    schema = read_object(ROOT / "dev/evidence.schema.json")
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(value)
    if value["repository"] != repository_id(root=root):
        raise ValueError("Evidence repository differs from the project authority")
    identifiers = set()
    releases = set()
    for record in value["records"]:
        if record["id"] in identifiers:
            raise ValueError("Duplicate evidence record id")
        identifiers.add(record["id"])
        commit_id(record["source_commit"], root=root)
        for commit in record.get("related_commits", {}).values():
            commit_id(commit, root=root)
        for report in record["reports"]:
            name = relative_name(report)
            source_file(root / name, root=root)
        names = [artifact["name"] for artifact in record["artifacts"]]
        if len(names) != len(set(names)):
            raise ValueError("Duplicate artifact name")
        provider = record["acquisition"]["provider"]
        if (provider == "maintainer-transfer") != (record["availability"] == "maintainer-transfer"):
            raise ValueError("Acquisition and availability disagree")
        if provider != "github-release" and len(names) != 1:
            raise ValueError("A bundle acquisition has exactly one artifact")
        if provider == "github-release":
            if record["kind"] != "release":
                raise ValueError("Release acquisition requires a release record")
            if record["acquisition"]["tag"] in releases:
                raise ValueError("Duplicate release acquisition")
            releases.add(record["acquisition"]["tag"])
        hint = record["acquisition"].get("local_hint")
        if hint and not relative_name(hint).startswith(".evaluation/"):
            raise ValueError("A local hint must identify ignored execution evidence")
    if value["current_release"] not in releases:
        raise ValueError("The current release needs a registered acquisition")
    return value


def render_index(value: dict[str, Any]) -> bytes:
    lines = [
        "# Evidence catalog",
        "",
        "Generated from evidence-index.json by `python -m dev.evidence index --write`.",
        "Byte identity and acquisition routes; conclusions retain the scope and limits of their reports.",
        "",
        "Current published baseline: `" + value["current_release"] + "`.",
        "",
        "| ID | Scope | Availability | Report |",
        "|---|---|---|---|",
    ]
    for record in value["records"]:
        scope = record["scope"].replace("|", "\\|")
        report = (Path("../..") / record["reports"][0]).as_posix()
        lines.append(f"| `{record['id']}` | {scope} | {record['availability']} | [Record]({report}) |")
    return ("\n".join(lines) + "\n").encode("utf-8")


class HttpsRedirect(urllib.request.HTTPRedirectHandler):
    @override
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        if urlsplit(newurl).scheme != "https":
            raise ValueError("Evidence transport refuses an HTTPS downgrade")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


@contextmanager
def https_stream(url: str) -> Iterator[HTTPResponse]:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Evidence transport requires HTTPS without embedded credentials")
    opener = urllib.request.build_opener(HttpsRedirect())
    opener.addheaders = [("User-Agent", "AstroFairy-evidence")]
    with opener.open(url, timeout=60) as response:
        yield cast("HTTPResponse", response)


def read_url(url: str, limit: int) -> bytes:
    with https_stream(url) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Source response exceeds its declared bound")
    return data


def comment_packet(body: str, acquisition: dict[str, Any]) -> dict[str, Any]:
    lines = body.splitlines()
    if not lines or lines[0] != acquisition["header"]:
        raise ValueError("Unexpected comment envelope")
    payload = "\n".join(lines[1:]).strip()
    if acquisition["framing"] == "markdown-json":
        if not payload.startswith("```json\n") or not payload.endswith("\n```"):
            raise ValueError("Missing declared JSON code fence")
        payload = payload[8:-4]
    value = json_value(payload)
    if not isinstance(value, dict) or set(value) != {
        "name",
        "bytes",
        "sha256",
        "part",
        "parts",
        "encoding",
        "data",
    }:
        raise ValueError("Invalid comment packet fields")
    return value


def reconstruct(bodies: list[str], record: dict[str, Any]) -> bytes:
    artifact = record["artifacts"][0]
    acquisition = record["acquisition"]
    packets = [comment_packet(body, acquisition) for body in bodies]
    if len(packets) != len(acquisition["comments"]):
        raise ValueError("Incomplete comment acquisition")
    parts = {}
    for packet in packets:
        if any(packet[key] != artifact[key] for key in ("name", "bytes", "sha256")):
            raise ValueError("Comment artifact identity differs from the catalog")
        if (
            type(packet["part"]) is not int
            or type(packet["parts"]) is not int
            or packet["parts"] != len(packets)
            or packet["part"] in parts
            or packet["encoding"] != "base64"
            or not isinstance(packet["data"], str)
        ):
            raise ValueError("Duplicate or inconsistent comment parts")
        parts[packet["part"]] = packet["data"]
    if set(parts) != set(range(1, len(packets) + 1)):
        raise ValueError("Comment parts are not contiguous")
    encoded = "".join(parts[number] for number in sorted(parts))
    if len(encoded) != 4 * ((artifact["bytes"] + 2) // 3):
        raise ValueError("Encoded bundle size differs from the catalog")
    data = base64.b64decode(encoded, validate=True)
    if len(data) != artifact["bytes"] or hashlib.sha256(data).hexdigest() != artifact["sha256"]:
        raise ValueError("Reconstructed bundle failed identity verification")
    return data


def verify(directory: Path, record: dict[str, Any]) -> list[dict[str, Any]]:
    if {p.name for p in directory.iterdir() if p.name != "receipt.json"} != {
        a["name"] for a in record["artifacts"]
    }:
        raise ValueError("Downloaded artifact set differs from the catalog")
    rows = []
    for artifact in record["artifacts"]:
        path = directory / artifact["name"]
        if path.is_symlink() or digest_file(path) != {k: artifact[k] for k in ("bytes", "sha256")}:
            raise ValueError("Evidence failed byte identity verification: " + artifact["name"])
        rows.append(artifact)
    return rows


def fetch(
    value: dict[str, Any],
    record: dict[str, Any],
    output: Path,
    *,
    supplied: Path | None = None,
    gh: Path | None = None,
    root: Path = ROOT,
) -> dict[str, Any]:
    acquisition = record["acquisition"]
    if acquisition["provider"] == "maintainer-transfer" and supplied is None:
        return {"state": "unavailable", "id": record["id"], "request": acquisition["request"]}
    destination = new_output(output, root=root)
    if acquisition["provider"] == "github-comments":
        bodies = []
        bound = 8192 + 8 * ((record["artifacts"][0]["bytes"] + 2) // 3)
        for comment in acquisition["comments"]:
            endpoint = f"repos/{value['repository']}/issues/comments/{comment}"
            raw = (
                subprocess.check_output([str(gh), "api", endpoint])
                if gh is not None
                else read_url("https://api.github.com/" + endpoint, bound)
            )
            if len(raw) > bound:
                raise ValueError("Comment response exceeds declared bundle bounds")
            response = json_value(raw)
            if (
                not isinstance(response, dict)
                or response.get("id") != comment
                or not isinstance(response.get("body"), str)
            ):
                raise ValueError("Comment response identity differs")
            bodies.append(response["body"])
        (destination / record["artifacts"][0]["name"]).write_bytes(reconstruct(bodies, record))
    elif acquisition["provider"] == "maintainer-transfer":
        if supplied is None:
            raise ValueError("Transfer input is required")
        artifact = record["artifacts"][0]
        if supplied.is_symlink() or digest_file(supplied) != {k: artifact[k] for k in ("bytes", "sha256")}:
            raise ValueError("Transferred file differs from the registered identity")
        shutil.copyfile(supplied, destination / artifact["name"])
    else:
        for artifact in record["artifacts"]:
            url = f"https://github.com/{value['repository']}/releases/download/{acquisition['tag']}/{artifact['name']}"
            remaining = artifact["bytes"]
            pending = destination / (artifact["name"] + ".partial")
            with https_stream(url) as response, pending.open("xb") as stream:
                while remaining:
                    chunk = response.read(min(1024 * 1024, remaining))
                    if not chunk:
                        raise ValueError("Evidence response ended before its declared size")
                    stream.write(chunk)
                    remaining -= len(chunk)
                if response.read(1):
                    raise ValueError("Evidence exceeds its declared size")
            if digest_file(pending) != {k: artifact[k] for k in ("bytes", "sha256")}:
                raise ValueError("Downloaded artifact failed byte identity verification")
            pending.rename(destination / artifact["name"])
    rows = verify(destination, record)
    receipt = {
        "state": "verified",
        "id": record["id"],
        "source_commit": record["source_commit"],
        "files": rows,
        "meaning": "Byte identity only; archive programs were not executed",
    }
    atomic_write(destination / "receipt.json", json_bytes(receipt))
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Discover and explicitly acquire registered development evidence"
    )
    modes = parser.add_subparsers(dest="operation", required=True)
    modes.add_parser("list")
    modes.add_parser("check")
    indexing = modes.add_parser("index")
    indexing.add_argument("--write", action="store_true")
    acquiring = modes.add_parser("fetch")
    acquiring.add_argument("id")
    acquiring.add_argument("--out", type=Path, required=True)
    acquiring.add_argument("--from-file", type=Path)
    acquiring.add_argument("--gh", type=Path)
    checking = modes.add_parser("verify")
    checking.add_argument("id")
    checking.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    try:
        value = catalog()
        result: list[dict[str, Any]] | dict[str, Any]
        if args.operation == "list":
            result = [
                {key: r[key] for key in ("id", "scope", "availability", "source_commit")}
                for r in value["records"]
            ]
        elif args.operation in {"check", "index"}:
            expected = render_index(value)
            path = ROOT / "docs/development/evidence-catalog.md"
            if args.operation == "index" and args.write:
                atomic_write(path, expected)
            elif not path.exists() or path.read_bytes() != expected:
                raise ValueError("Evidence navigation is stale; run python -m dev.evidence index --write")
            result = {"state": "checked", "records": len(value["records"]), "network": False}
        else:
            record = next((r for r in value["records"] if r["id"] == args.id), None)
            if record is None:
                raise ValueError("Unknown evidence identity")
            if args.operation == "fetch":
                result = fetch(value, record, args.out, supplied=args.from_file, gh=args.gh)
            else:
                result = {"state": "verified", "files": verify(args.directory, record)}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if isinstance(result, dict) and result.get("state") == "unavailable":
            sys.exit(2)
    except (OSError, ValueError, TypeError, ValidationError, subprocess.SubprocessError) as exc:
        print(json.dumps({"state": "failed", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
