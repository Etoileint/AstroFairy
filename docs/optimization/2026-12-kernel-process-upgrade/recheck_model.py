# ruff: noqa: INP001 - Standalone design verification, not a runtime package.
# ruff: noqa: SLF001 - Reuses private helpers of the standalone model; no product API is involved.
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from types import ModuleType


def _load(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("_fairy_design_recheck", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load the independent design model")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _check(model: ModuleType) -> list[dict[str, Any]]:
    cases = []

    def case(name: str, observed: Any, *, expected: Any, findings: list[str]) -> None:
        cases.append(
            {
                "id": name,
                "findings": findings,
                "observed": observed,
                "expected": expected,
                "pass": observed == expected,
            }
        )

    initial = model._State()
    required = model._decide(initial, "require", initial.epoch)
    waived = model._decide(required, "skip_task", required.epoch)
    required_again = model._decide(waived, "require", waived.epoch)
    case(
        "require-skip-require-controls-are-ordered",
        required_again.ready(),
        expected=False,
        findings=["F02", "F03"],
    )
    case(
        "fresh-waiver-does-not-change-agreement",
        waived.agreement,
        expected=initial.agreement,
        findings=["F02"],
    )
    for label, old in (("initial", initial), ("prior-require", required), ("waived", waived)):
        rejected = False
        try:
            model._decide(required_again, "accept", old.epoch)
        except ValueError:
            rejected = True
        case("reject-first-arrival-from-" + label, rejected, expected=True, findings=["F02"])

    new_plan = replace(initial, plan="p2")
    case("plan-revision-needs-new-brief", new_plan.ready(), expected=False, findings=["F02", "F03"])
    accepted = model._decide(new_plan, "accept", new_plan.epoch)
    case(
        "old-plan-command-remains-rejected-after-new-accept",
        model._admit(accepted, "work", initial.expected()),
        expected=False,
        findings=["F02", "F03"],
    )
    case(
        "current-plan-command-can-proceed",
        model._admit(accepted, "work", accepted.expected()),
        expected=True,
        findings=["F03"],
    )

    pending = replace(initial, pending="q2")
    changed = model._context(pending, None, frozenset({"q1", "q2"}))
    replanned = replace(changed, plan="p3", plan_agreement=changed.agreement)
    replanned = model._decide(replanned, "accept", replanned.epoch)
    case(
        "accept-does-not-clear-unrelated-question", replanned.pending, expected="q2", findings=["F02", "F04"]
    )
    case(
        "unrelated-question-still-blocks-new-work",
        model._admit(replanned, "work", replanned.expected()),
        expected=False,
        findings=["F03", "F04"],
    )
    late = model._context(replanned, "q1", frozenset({"q1", "q2"}))
    case("late-old-reply-does-not-clear-new-question", late.pending, expected="q2", findings=["F04"])
    answered = model._context(late, "q2", frozenset({"q1", "q2"}))
    case("correct-reply-clears-only-its-question", answered.pending, expected=None, findings=["F04"])
    case("answer-still-requires-replanned-context", answered.ready(), expected=False, findings=["F03", "F04"])
    withdrawn = replace(pending, pending=None)
    case("withdrawal-does-not-create-waiver", withdrawn.waived, expected=pending.waived, findings=["F04"])
    case("withdrawal-does-not-create-an-ack", withdrawn.ack, expected=pending.ack, findings=["F04"])

    terminal = replace(accepted, closed=True, pending="q2")
    case(
        "late-observation-survives-terminal-and-pending",
        model._admit(terminal, "existing_observation", None),
        expected=True,
        findings=["F03", "F04"],
    )
    case(
        "closed-task-cannot-start-context-call",
        model._admit(terminal, "context_call", None),
        expected=False,
        findings=["F03"],
    )
    case(
        "closed-task-cannot-start-reconciler",
        model._admit(terminal, "reconcile", None),
        expected=False,
        findings=["F03"],
    )

    records = {"A/1": "A", "B/cut2": "captured B", "B/3": "later B", "C/1": "ungranted C"}
    granted = frozenset({"A/1", "B/cut2"})
    case(
        "captured-source-is-readable",
        model._read_reference("B/cut2", granted=granted, records=records),
        expected="captured B",
        findings=["F05"],
    )
    for ref in ("B/3", "C/1"):
        rejected = False
        try:
            model._read_reference(ref, granted=granted, records=records)
        except PermissionError:
            rejected = True
        case("known-reference-does-not-expand-grant-" + ref, rejected, expected=True, findings=["F05"])

    prefix = {"task": "t", "revision": 2, "previous": "root", "goal": "shared"}
    left = {**prefix, "revision": 3, "goal": "left"}
    right = {**prefix, "revision": 3, "goal": "right"}
    case(
        "shared-prefix-has-same-anchor",
        model._hash(prefix.copy()),
        expected=model._hash(prefix),
        findings=["F01"],
    )
    case(
        "fork-revision-has-different-anchor",
        model._hash(left) == model._hash(right),
        expected=False,
        findings=["F01"],
    )

    selected = {
        "adopted": True,
        "selected": True,
        "activation": True,
        "exact_version": True,
        "local_user": True,
        "conflict": False,
    }
    case(
        "explicit-exact-active-preference-can-apply",
        model._preference_effective(**selected),
        expected=True,
        findings=["F06"],
    )
    for label, update in (
        ("new-version", {"exact_version": False}),
        ("disabled", {"selected": False}),
        ("activation-revoked", {"activation": False}),
        ("imported", {"local_user": False}),
        ("conflicting", {"conflict": True}),
    ):
        case(
            "standing-directive-defaults-to-wait-" + label,
            model._preference_effective(**{**selected, **update}),
            expected=False,
            findings=["F06"],
        )
    original_task = replace(initial, waived=True, ack=None)
    new_task = replace(initial, waived=False, ack=None)
    case("library-stop-does-not-rewrite-old-task", original_task.ready(), expected=True, findings=["F06"])
    case("new-task-without-applicable-activation-waits", new_task.ready(), expected=False, findings=["F06"])
    case(
        "require-overrides-old-task-policy",
        model._decide(original_task, "require", 0).ready(),
        expected=False,
        findings=["F02", "F06"],
    )

    first_exit = next(
        second for second in range(601) if model._viewer_exit(clients=0, idle_seconds=second, timeout=300)
    )
    case("no-client-viewer-has-bounded-exit", first_exit, expected=300, findings=["F07"])
    case(
        "connected-client-is-not-idle-expiry",
        model._viewer_exit(clients=1, idle_seconds=600, timeout=300),
        expected=False,
        findings=["F07"],
    )
    if any(not item["pass"] for item in cases):
        raise RuntimeError("A cross-rule recheck case failed")
    return cases


def main() -> None:
    folder = Path(__file__).resolve().parent
    source = folder / "model_check.py"
    model = _load(source)
    original_checks = model._check()
    cases = _check(model)
    if any(name == "astrofairy" or name.startswith("astrofairy.") for name in sys.modules):
        raise RuntimeError("A product runtime was imported into the design recheck")
    manifest_path = folder / "evidence/p4-recheck-input/manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for item in manifest["files"]:
        raw = (folder / Path(item["path"]).name).read_bytes()
        if len(raw) != item["bytes"] or hashlib.sha256(raw).hexdigest() != item["sha256"]:
            raise RuntimeError("Merged design no longer matches the recheck input")
    result = {
        "format": 1,
        "recorded_at": datetime.now(UTC).isoformat(),
        "kind": "executor-design-recheck",
        "product_runtime_imported": False,
        "independent_verification": False,
        "model_source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "runner_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "input_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "original_model": original_checks,
        "cross_rule_cases": cases,
        "limits": "Finite design models and cross-rule examples; not all reachable states, product "
        "implementation, complete permissions/evidence checks, HTTP/GUI or usability verification.",
    }
    (folder / "evidence/p4-recheck-model.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    sys.stdout.write(
        json.dumps(
            {
                "original_cases": len(original_checks["cases"]),
                "states": original_checks["state_count"],
                "guard_evaluations": original_checks["guard_evaluations"],
                "cross_rule_cases": len(cases),
            }
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
