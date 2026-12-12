from __future__ import annotations

import ast
import fnmatch
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IGNORED = {
    ".git",
    ".venv",
    ".fairy",
    ".test-runs",
    ".evaluation",
    ".reference",
    ".tools",
    ".tmp",
    ".cache",
    "build",
    "dist",
    "__pycache__",
}
# Frozen design/review records stay bound to their Git baseline; their relative source links are historical.
HISTORICAL_DOC_ROOTS = (
    "docs/reviews",
    "docs/optimization/2026-11-plan",
    "docs/optimization/2026-11-use-feedback",
    "docs/optimization/2026-11-implementation/handoff",
)
BYTE_EXACT_ROOTS = (
    "dev/vendor/",
    "dev/model_profiles/",
    "dev/viewer_sources/",
    "docs/plans/",
    "docs/optimization/",
    "docs/audit/",
    "docs/development/notes/",
)
BYTE_ATTRIBUTES = ("text", "eol", "ident", "filter", "working-tree-encoding")


def byte_attribute_checks(root: Path, files: list[Path]) -> list[str]:
    names = sorted(
        path.relative_to(root).as_posix()
        for path in files
        if path.suffix == ".source" or path.relative_to(root).as_posix().startswith(BYTE_EXACT_ROOTS)
    )
    if not names:
        return ["No byte-exact authority inputs were discovered"]
    git_program = shutil.which("git")
    if git_program is None:
        return ["Git is required to verify byte-exact authority attributes"]
    result = subprocess.run(
        [git_program, "check-attr", "-z", "--stdin", *BYTE_ATTRIBUTES],
        cwd=root,
        input=b"\0".join(name.encode("utf-8") for name in names) + b"\0",
        capture_output=True,
        check=False,
    )
    if result.returncode or not result.stdout.endswith(b"\0"):
        return ["Effective Git byte attributes could not be verified"]
    parts = result.stdout[:-1].split(b"\0")
    if len(parts) != len(names) * len(BYTE_ATTRIBUTES) * 3:
        return ["Effective Git byte attribute coverage is incomplete"]
    expected = {(name, attribute) for name in names for attribute in BYTE_ATTRIBUTES}
    errors = []
    for index in range(0, len(parts), 3):
        name, attribute, value = (part.decode("utf-8") for part in parts[index : index + 3])
        key = (name, attribute)
        if key not in expected:
            errors.append("Unexpected or duplicate effective Git attribute: " + str(key))
        else:
            expected.remove(key)
        if value != "unset":
            errors.append(f"Byte-exact authority allows a Git projection: {name}: {attribute}={value}")
    if expected:
        errors.append("Effective Git byte attribute coverage is incomplete")
    return errors


def project_files() -> list[Path]:
    result: list[Path] = []
    for base, directories, files in os.walk(ROOT):
        directories[:] = [
            name for name in directories if name not in IGNORED and not name.endswith(".egg-info")
        ]
        result.extend(Path(base) / name for name in files)
    return result


def document_targets(root: Path) -> set[str]:
    git_program = shutil.which("git")
    if git_program is None:
        raise FileNotFoundError("Git is required to verify document references")
    paths = subprocess.check_output(
        [git_program, "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=root
    )
    targets = {name.decode("utf-8") for name in paths.split(b"\0") if name}
    for name in tuple(targets):
        parent = name.rpartition("/")[0]
        while parent and parent not in targets:
            targets.add(parent)
            parent = parent.rpartition("/")[0]
    targets.add(".")
    return targets


def structural_checks() -> list[str]:
    config = tomllib.loads((ROOT / "governance.toml").read_text(encoding="utf-8"))
    errors = []
    surfaces = {ROOT / surface["path"] for surface in config["tests"]["surfaces"]}
    if (ROOT / "tests").exists():
        errors.append("Tests belong to their owner; root tests/ is forbidden")
    errors.extend(
        f"Declared test surface is missing or empty: {surface.relative_to(ROOT)}"
        for surface in surfaces
        if not surface.is_dir() or not list(surface.rglob(config["tests"]["pattern"]))
    )
    files = project_files()
    errors.extend(byte_attribute_checks(ROOT, files))
    targets = document_targets(ROOT)
    for path in files:
        if path.suffix == ".py":
            source = path.read_text(encoding="utf-8")
            ast.parse(source, filename=str(path))
            if re.search(r"#\s*type:\s*ignore\s*(?:$|#)", source, re.MULTILINE):
                errors.append(f"Bare typing suppression: {path.relative_to(ROOT)}")
            if fnmatch.fnmatchcase(path.name, config["tests"]["pattern"]) and not any(
                path.is_relative_to(surface) for surface in surfaces
            ):
                errors.append(f"Unregistered test: {path.relative_to(ROOT)}")
        if path.suffix == ".md":
            if any(path.is_relative_to(ROOT / root) for root in HISTORICAL_DOC_ROOTS):
                continue
            source = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.DOTALL)
            for raw_target in re.findall(r"\]\(([^)]+)\)", source):
                target = raw_target.split("#", 1)[0].strip("<>")
                if not target or "://" in target or target.startswith("mailto:"):
                    continue
                destination = (path.parent / target).resolve()
                if (
                    Path(target).is_absolute()
                    or not destination.is_relative_to(ROOT)
                    or destination.relative_to(ROOT).as_posix() not in targets
                    or not destination.exists()
                ):
                    errors.append(f"Unavailable document reference in {path.relative_to(ROOT)}: {target}")
    return errors


def main() -> int:
    errors = structural_checks()
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    config = tomllib.loads((ROOT / "governance.toml").read_text(encoding="utf-8"))
    commands = [
        ["-m", "dev.run_tests", surface["path"], surface["top"], config["tests"]["pattern"]]
        for surface in config["tests"]["surfaces"]
    ] + config["checks"]["commands"]
    for arguments in commands:
        result = subprocess.run([sys.executable, "-B", *arguments], cwd=ROOT, check=False)
        if result.returncode:
            return result.returncode
    core_lines = sum(
        len((ROOT / path).read_text(encoding="utf-8").splitlines())
        for path in config["architecture"]["core_files"]
    )
    skill_bytes = (ROOT / "skills/fairy/SKILL.md").stat().st_size
    print(f"Architecture metrics: skill_bytes={skill_bytes} core_lines={core_lines}; reviewed, not capped.")
    print("Tests, typing, style and document references passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
