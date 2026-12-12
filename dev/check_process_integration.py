from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def identity(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def _bound(row: dict[str, Any]) -> Path:
    path = Path(row["path"])
    actual = identity(path)
    if any(actual[key] != row[key] for key in ("bytes", "sha256")):
        raise ValueError("Supplied evidence identity changed")
    return path


def supplies(path: Path) -> dict[str, Any]:
    import astrofairy  # noqa: PLC0415 - after selected-interpreter admission.

    from dev._records import git  # noqa: PLC0415
    from dev._release_artifacts import Profile, verify_artifacts  # noqa: PLC0415

    envelope = json.loads(path.read_text(encoding="utf-8"))
    report = json.loads(_bound(envelope["report"]).read_text(encoding="utf-8"))
    verification = json.loads(_bound(envelope["verification"]).read_text(encoding="utf-8"))
    if verification["finding_counts"]["open_product_defects"] != 0:
        raise ValueError("Supplied component review still has open product defects")
    if report.get("status") != "passed" or report.get("browser", {}).get("status") != "passed":
        raise ValueError("Required actual browser report is incomplete")
    browser = report["browser"]
    if (
        not report["main_source_unchanged"]
        or not browser["fragment_cleared"]
        or browser["CSP_violations_normal"]
        or browser["credential_in_network_url"]
        or browser["external_requests"]
        or not browser["forced_fallback_text_visible"]
        or not browser["forced_fallback_violations"]
    ):
        raise ValueError("Required actual browser controls did not pass")
    package = Path(astrofairy.__file__).parent
    expected = {
        p.relative_to(package).as_posix()
        for p in package.rglob("*")
        if p.is_file()
        and "tests" not in p.relative_to(package).parts
        and p.name != "_version.py"
        and p.suffix in {".py", ".json", ".js", ".css", ".html", ".txt"}
    }
    if {row["name"] for row in envelope["sources"]} != expected:
        raise ValueError("Browser evidence omits a current consumer source")
    for row in envelope["sources"]:
        name = Path(row["name"])
        if name.is_absolute() or ".." in name.parts:
            raise ValueError("Invalid source member")
        actual = identity(package / name)
        if actual["sha256"] != row["sha256"] or actual["bytes"] != row["bytes"]:
            raise ValueError("S5 consumer source changed; affected browser recheck required")
    artifacts = [_bound(row) for row in envelope["artifacts"]]
    if len(artifacts) != 3 or len({p.parent for p in artifacts}) != 1:
        raise ValueError("The three current artifact identities are required")
    names = frozenset(
        x.decode("utf-8")
        for x in git("ls-files", "--cached", "--others", "--exclude-standard", "-z", root=ROOT).split(b"\0")
        if x and (ROOT / x.decode("utf-8")).is_file()
    )
    profile = Profile(ROOT, names)
    if {artifact.name for artifact in artifacts} != set(profile.artifacts):
        raise ValueError("The three current artifact identities are required")
    mappings = verify_artifacts(profile, artifacts[0].parent)
    return {
        "envelope": identity(path),
        "browser": envelope["report"],
        "verification": envelope["verification"],
        "artifacts": envelope["artifacts"],
        "artifact_mappings": mappings,
        "browser_sources_verified": len(envelope["sources"]),
        "limits": (
            "External verification supplied by caller; hashes and mandatory observations checked. "
            "Finite Linux/controlled-host results, no signature/real-human/platform certificate."
        ),
    }


def run(root: Path, supplied: dict[str, Any]) -> dict[str, Any]:
    import unittest  # noqa: PLC0415 - selected candidate only.

    from dev._process_cases import combined  # noqa: PLC0415
    from dev._process_extensions import description_extension  # noqa: PLC0415
    from dev.verify_recovery import verify  # noqa: PLC0415

    case_map = json.loads((ROOT / "dev/process_integration_cases.json").read_text(encoding="utf-8"))
    combined_result = combined(root)
    extension = description_extension(root)
    recovery = verify(root / "retained-recovery")
    sys.path.insert(0, str(ROOT / "skills/fairy/scripts"))
    suite = unittest.defaultTestLoader.loadTestsFromNames(case_map["native_cases"])
    with (root / "native-cases.log").open("x", encoding="utf-8") as stream:
        native = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    if not native.wasSuccessful() or native.skipped or native.testsRun != len(case_map["native_cases"]):
        raise RuntimeError("Required native integration counterexamples did not all run successfully")
    return {
        "format": 1,
        "status": "passed",
        "scope": "Finite current-source Linux synthetic technical integration",
        "supplies": supplied,
        "combined": combined_result,
        "description_extension": extension,
        "retained_recovery": recovery,
        "native_cases": {
            "run": native.testsRun,
            "failed": len(native.failures),
            "errors": len(native.errors),
            "skipped": native.skipped,
            "ids": case_map["native_cases"],
            "log": identity(root / "native-cases.log"),
        },
        "coverage": case_map["coverage"],
        "coverage_limit": (
            "Evidence correspondence, not an ID-count proof of semantic sufficiency. Independent review "
            "must assess R/T/X/K/F/G and remaining obligations. Owner cases include controlled fixtures; "
            "SDK compound, HTTP, actual browser and artifact results are separate observations."
        ),
        "limits": [
            "No model inference or downloads",
            "No real human/rights or native-agent session",
            "No other-platform/long-term/SLO/external-anchor rollback certification",
            "No commit/push/release or automatic user technical acceptance",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Current-source process integration with mandatory bound supplies"
    )
    parser.add_argument("--python", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--browser-report", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.python.absolute() != Path(sys.executable).absolute():
        return subprocess.run(
            [str(args.python), "-B", str(Path(__file__)), *(sys.argv[1:] if argv is None else argv)],
            env=dict(os.environ, ORT_DISABLE_TELEMETRY="1", PYTHONDONTWRITEBYTECODE="1"),
            check=False,
            timeout=900,
        ).returncode
    if args.root.exists() or args.out.exists():
        raise FileExistsError("Integration requires new fixture and result paths")
    started = time.monotonic()
    try:
        supplied = supplies(args.browser_report)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        result = {
            "format": 1,
            "status": "incomplete",
            "reason": "Required source/browser/artifact supply unavailable or mismatched",
            "error_type": type(exc).__name__,
        }
        code = 2
    else:
        args.root.mkdir(parents=True, exist_ok=False)
        try:
            result = run(args.root, supplied)
        except Exception as exc:  # noqa: BLE001 - fail the harness without disclosing host/credential exception text.
            import traceback  # noqa: PLC0415 - preserve private fault evidence without printing it.

            failure = args.root / "failure.private.txt"
            descriptor = os.open(failure, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                stream.write("".join(traceback.format_exception(exc)))
            result = {
                "format": 1,
                "status": "failed",
                "reason": "An actual required integration check failed",
                "error_type": type(exc).__name__,
            }
            code = 1
        else:
            code = 0
    result["seconds"] = time.monotonic() - started
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("Process integration " + str(result["status"]) + "; inspect its bound artifact")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
