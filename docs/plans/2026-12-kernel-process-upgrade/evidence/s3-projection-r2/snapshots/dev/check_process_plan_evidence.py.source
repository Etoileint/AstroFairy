from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {
    "executor": {"router", "main", "protocol", "formats", "executor", "template"},
    "verifier": {"router", "main", "protocol", "formats", "verifier", "template"},
    "recorder": {"router", "main", "protocol", "formats"},
}


def _path(root: Path, name: str) -> Path:
    relative = PurePosixPath(name)
    if not name or relative.is_absolute() or ".." in relative.parts or "\\" in name:
        raise ValueError("Evidence paths must stay within their declared root")
    target = root
    for part in relative.parts:
        target /= part
        if target.is_symlink():
            raise ValueError("Evidence sources must not redirect through symlinks")
    target.resolve().relative_to(root.resolve())
    if not target.is_file():
        raise ValueError("Required evidence file is absent")
    return target


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _pointer(value: Any, pointer: str) -> Any:
    if not pointer.startswith("/"):
        raise ValueError("Receipt bindings require explicit JSON pointers")
    for part in pointer.split("/")[1:]:
        key = part.replace("~1", "/").replace("~0", "~")
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def _receipt(binding: dict[str, Any], frozen: dict[str, Path], sha256: str) -> None:
    source = frozen[binding["path"]]
    entry = _pointer(_json(source), binding["pointer"])
    if "identity_key" in binding:
        if not isinstance(entry, dict) or entry.get(binding["identity_key"]) != sha256:
            raise ValueError("Receipt method-key identity does not bind the declared bytes")
        return
    if not isinstance(entry, dict) or entry.get("sha256") != sha256:
        raise ValueError("Receipt entry does not bind the declared method bytes")
    identity_field = binding["identity_field"]
    if entry.get(identity_field) != binding["identity"]:
        raise ValueError("Receipt method identity differs from its binding")


def check(
    manifest_path: Path,
    role_path: Path,
    reference_path: Path,
    *,
    root: Path = ROOT,
    method_source: Path | None = None,
    require_original: bool = False,
) -> dict[str, Any]:
    errors: list[str] = []
    frozen: dict[str, Path] = {}
    manifest = _json(manifest_path)
    for row in manifest["files"]:
        try:
            source = _path(root, row["path"])
            snapshot = _path(manifest_path.parent, row["snapshot"])
            if row["path"] in frozen:
                raise ValueError("Duplicate manifest source")
            if source.stat().st_size != row["bytes"] or _digest(source) != row["sha256"]:
                raise ValueError("Current source differs from its frozen identity")
            if source.read_bytes() != snapshot.read_bytes():
                raise ValueError("Frozen snapshot differs from its declared source")
            frozen[row["path"]] = source
        except (OSError, ValueError, KeyError):
            errors.append("B-IN: missing, redirected or mismatched frozen source: " + str(row.get("path")))
    for supplied in (role_path, reference_path):
        try:
            relative = supplied.resolve().relative_to(root.resolve()).as_posix()
            if relative not in frozen:
                raise ValueError("Evidence configuration is not frozen")
        except ValueError:
            errors.append("B-IN: role/reference configuration is outside the frozen input")
    loads = _json(role_path)
    for role, required in REQUIRED.items():
        try:
            entry = loads["roles"][role]
            unit = entry["unit_binding"]
            if _pointer(_json(frozen[unit["path"]]), unit["pointer"]) != entry["unit"]:
                raise ValueError("Declared role unit differs from its current receipt")
            methods = entry["methods"]
            if (
                not entry["unit"]
                or {item["id"] for item in methods} != required
                or len(methods) != len(required)
            ):
                raise ValueError("Required role or method/template coverage differs")
            supply = entry["supply"]
            if _pointer(_json(frozen[supply["path"]]), supply["pointer"]) is not True:
                raise ValueError("Current role supply is not explicitly available")
            for item in methods:
                for receipt_type in ("current", "original"):
                    _receipt(item[receipt_type], frozen, item["sha256"])
                full = item["full_read"]
                observed = _pointer(_json(frozen[full["path"]]), full["pointer"])
                if not full["value"] or observed != full["value"]:
                    raise ValueError("Original full-load trajectory claim is missing")
                if (
                    method_source is not None
                    and _digest(_path(method_source, item["external_path"])) != item["sha256"]
                ):
                    raise ValueError("Authorized original method bytes differ")
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            errors.append(
                "B-IN: required current/original/full-load/supply binding missing or mismatched: " + role
            )
    try:
        if loads["roles"]["executor"]["unit"] == loads["roles"]["verifier"]["unit"]:
            errors.append("B-IN: executor and verifier are the same declared unit")
        if loads["roles"]["recorder"]["unit"] in {
            loads["roles"]["executor"]["unit"],
            loads["roles"]["verifier"]["unit"],
        }:
            errors.append("B-IN: recorder is also a producer")
    except KeyError:
        errors.append("B-IN: role identities missing")
    references = _json(reference_path)
    for reference in references["references"] if isinstance(references, dict) else references:
        try:
            path = frozen[reference["path"]]
            headings = set(
                re.findall(
                    r"^#{1,6}\s+(\d+(?:\.\d+)*)(?=[.、\s:\uFF1A]|$)",
                    path.read_text(encoding="utf-8"),
                    re.MULTILINE,
                )
            )
            if not reference["sections"] or not reference["phrase"].strip():
                raise ValueError("Intent anchor lacks section or phrase")
            for section in reference["sections"]:
                endpoints = re.split(r"[\u2013\u2014~-]", section)
                if not all(endpoint.strip() in headings for endpoint in endpoints):
                    raise ValueError("Referenced section or range endpoint does not exist")
        except (OSError, ValueError, KeyError, TypeError):
            errors.append("B-PL: missing frozen reference, phrase or actual section endpoint")
    try:
        coverage = loads["coverage"]
        scopes = set(manifest["coverage_scope"])
        policy = _json(frozen[coverage["source_policy"]])
        policy_rows = [row for row in policy["rows"] if row["owner_slice"] in scopes]
        if not scopes or {row["owner_slice"] for row in policy_rows} != scopes:
            raise ValueError("Frozen owner scope does not resolve in the approved policy")
        expected = {
            (row["id"], row["owner_slice"], step["step"]): step
            for row in policy_rows
            for step in row["mechanical_steps"]
        }
        required_rows = {(row["output"], row["owner"], row["step"]) for row in coverage["required"]}
        if required_rows != set(expected):
            raise ValueError("Declared requirements differ from the frozen policy")
        actual = set()
        for row in coverage["mappings"]:
            key = (row["output"], row["owner"], row["step"])
            rule = expected[key]
            source = frozen[row["path"]]
            if row["path"] != rule["path"] or _digest(source) != row["sha256"]:
                raise ValueError("Coverage source identity differs")
            lines = source.read_text(encoding="utf-8").splitlines()
            start, end = row["line_start"], row["line_end"]
            if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
                raise ValueError("Coverage line interval is absent")
            if not start <= rule["line"] <= end or lines[rule["line"] - 1] != rule["text"]:
                raise ValueError("Coverage lines differ from the frozen policy")
            actual.add(key)
        if not required_rows or not required_rows.issubset(actual):
            raise ValueError("Required output/owner/step mapping is absent")
    except (OSError, ValueError, KeyError, TypeError):
        errors.append("B-CV: missing or mismatched required output/step/source/line binding")
    if require_original and method_source is None:
        errors.append("B-IN: formal send requires the authorized original method source")
    status = "failed" if errors else "verified" if method_source is not None else "original-unverified"
    return {
        "format": 1,
        "status": status,
        "exit_code": 1 if errors else 0 if method_source is not None else 2,
        "errors": errors,
        "frozen_sources": len(frozen),
        "original_bytes_checked": method_source is not None,
        "limits": (
            "Byte identities and recorded loading claims only; not proof of reading, understanding, "
            "semantic sufficiency or human identity. Section meaning and coverage completeness "
            "remain independently reviewed."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check frozen process-plan evidence without executing the product"
    )
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--role-loads", type=Path, required=True)
    parser.add_argument("--references", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--method-source", type=Path)
    parser.add_argument("--require-original", action="store_true")
    args = parser.parse_args()
    try:
        result = check(
            args.input,
            args.role_loads,
            args.references,
            method_source=args.method_source,
            require_original=args.require_original,
        )
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        result = {
            "format": 1,
            "status": "failed",
            "exit_code": 1,
            "errors": ["Malformed or inaccessible evidence input"],
        }
    with args.out.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"status": result["status"], "exit_code": result["exit_code"]}))
    return int(result["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
