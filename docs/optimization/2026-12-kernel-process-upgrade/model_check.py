# ruff: noqa: INP001 - Standalone design model, not an importable runtime package.
from __future__ import annotations

import hashlib
import itertools
import json
import sys
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class _State:
    agreement: str = "a1"
    plan: str | None = "p1"
    plan_agreement: str | None = "a1"
    epoch: int = 0
    waived: bool = False
    ack: tuple[str, str, int] | None = ("a1", "p1", 0)
    pending: str | None = None
    closed: bool = False
    refined: bool = True
    pinned_reconciler: bool = True

    def expected(self) -> tuple[str, str | None, int]:
        return self.agreement, self.plan, self.epoch

    def ready(self) -> bool:
        return (
            not self.closed
            and self.refined
            and self.plan is not None
            and self.plan_agreement == self.agreement
            and self.pending is None
            and (self.waived or self.ack == (self.agreement, self.plan, self.epoch))
        )


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _hash(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _admit(state: _State, operation: str, expected: tuple[str, str | None, int] | None) -> bool:
    if operation == "read_view":
        return True
    if operation == "context_call":
        return not state.closed
    if operation in {"work", "complete_preconditions"}:
        return state.ready() and expected == state.expected()
    if operation == "existing_observation":
        return True
    if operation == "reconcile":
        return not state.closed and state.pinned_reconciler
    if operation == "cancel":
        return not state.closed
    raise ValueError("Unknown abstract operation")


def _decide(state: _State, decision: str, expected_epoch: int) -> _State:
    if state.closed or expected_epoch != state.epoch:
        raise ValueError("Stale or closed control decision")
    if decision == "require":
        return replace(state, epoch=state.epoch + 1, waived=False, ack=None)
    if decision == "skip_task":
        return replace(state, epoch=state.epoch + 1, waived=True, ack=None)
    if decision in {"accept", "skip_brief"} and state.plan is not None:
        return replace(state, ack=(state.agreement, state.plan, state.epoch))
    raise ValueError("Unknown control decision")


def _original_decide(state: _State, decision: str) -> _State:
    if decision == "skip_task":
        return replace(state, waived=True)
    if decision == "accept" and state.plan is not None:
        return replace(state, ack=(state.agreement, state.plan, state.epoch))
    raise ValueError("Unsupported original decision probe")


def _original_context(state: _State, reply: str | None) -> _State:
    if state.pending is not None and reply != state.pending:
        raise ValueError("Reply does not match the pending question")
    return replace(state, agreement=state.agreement + "+context", pending=None)


def _context(state: _State, reply: str | None, known_questions: frozenset[str]) -> _State:
    if state.closed or (reply is not None and reply not in known_questions):
        raise ValueError("Unknown reply or closed task")
    pending = None if reply is not None and reply == state.pending else state.pending
    return replace(state, agreement=state.agreement + "+context", pending=pending)


def _read_reference(ref: str, *, granted: frozenset[str], records: dict[str, str]) -> str:
    if ref not in granted:
        raise PermissionError("A valid endpoint does not grant disclosure")
    return records[ref]


def _preference_effective(
    *,
    adopted: bool,
    selected: bool,
    activation: bool,
    exact_version: bool,
    local_user: bool,
    conflict: bool,
) -> bool:
    return adopted and selected and activation and exact_version and local_user and not conflict


def _viewer_exit(*, clients: int, idle_seconds: int, timeout: int) -> bool:
    return clients == 0 and idle_seconds >= timeout


def _states() -> list[tuple[_State, dict[str, bool]]]:
    states = []
    axes = itertools.product(
        (False, True),
        ("a1", "a2"),
        ("missing", "current", "stale"),
        (0, 1),
        ("none", "current", "old_plan", "old_epoch", "waived"),
        (False, True),
        (False, True),
        (False, True),
    )
    for refined, agreement, plan_mode, epoch, consent, pending, closed, pinned in axes:
        plan = None if plan_mode == "missing" else "p1"
        plan_agreement = "other" if plan_mode == "stale" else agreement
        ack = {
            "none": None,
            "current": (agreement, "p1", epoch),
            "old_plan": (agreement, "p0", epoch),
            "old_epoch": (agreement, "p1", epoch - 1),
            "waived": None,
        }[consent]
        state = _State(
            agreement,
            plan,
            plan_agreement,
            epoch,
            consent == "waived",
            ack,
            "q1" if pending else None,
            closed,
            refined,
            pinned,
        )
        work_preconditions = (
            refined,
            plan_mode == "current",
            consent in {"current", "waived"},
            not pending,
            not closed,
        )
        oracle = {
            "read_view": True,
            "context_call": not closed,
            "work": all(work_preconditions),
            "complete_preconditions": all(work_preconditions),
            "existing_observation": True,
            "reconcile": not closed and pinned,
            "cancel": not closed,
        }
        states.append((state, oracle))
    return states


def _check() -> dict[str, Any]:
    cases = []

    def case(name: str, finding: str, observed: Any, *, expected: Any) -> None:
        cases.append(
            {
                "id": name,
                "finding": finding,
                "observed": observed,
                "expected": expected,
                "pass": observed == expected,
            }
        )

    base = _State()
    fork_a = {"task": "t", "revision": 3, "goal": "A", "previous": "root"}
    fork_b = {**fork_a, "goal": "B"}
    old_ref_a = (fork_a["task"], fork_a["revision"])
    old_ref_b = (fork_b["task"], fork_b["revision"])
    case("branch-old-reference-collides", "F01", old_ref_a == old_ref_b, expected=True)
    case("branch-anchored-reference-differs", "F01", _hash(fork_a) != _hash(fork_b), expected=True)

    required = _decide(base, "require", 0)
    case(
        "unversioned-task-skip-overwrites-require",
        "F02",
        _original_decide(required, "skip_task").ready(),
        expected=True,
    )
    case(
        "unversioned-brief-accept-overwrites-require",
        "F02",
        _original_decide(required, "accept").ready(),
        expected=True,
    )
    rejected = False
    try:
        _decide(required, "skip_task", 0)
    except ValueError:
        rejected = True
    case("stale-task-skip-rejected", "F02", rejected, expected=True)
    rejected = False
    try:
        _decide(required, "accept", 0)
    except ValueError:
        rejected = True
    case("stale-brief-accept-rejected", "F02", rejected, expected=True)
    case("fresh-brief-accept-works", "F02", _decide(required, "accept", 1).ready(), expected=True)

    changed = replace(base, agreement="a2", plan="p2", plan_agreement="a2", ack=("a2", "p2", 0))
    case("current-state-alone-admits-old-command", "F03", changed.ready(), expected=True)
    case("queued-old-command-rejected", "F03", _admit(changed, "work", base.expected()), expected=False)
    case(
        "matching-current-command-admitted", "F03", _admit(changed, "work", changed.expected()), expected=True
    )
    case(
        "late-old-call-observation-retained",
        "F03",
        _admit(replace(changed, closed=True), "existing_observation", None),
        expected=True,
    )

    pending = replace(base, pending="q2")
    rejected = False
    try:
        _original_context(pending, None)
    except ValueError:
        rejected = True
    case("old-rule-rejects-unsolicited-context", "F04", rejected, expected=True)
    unsolicited = _context(pending, None, frozenset({"q1", "q2"}))
    case("new-context-keeps-other-question", "F04", unsolicited.pending, expected="q2")
    late = _context(pending, "q1", frozenset({"q1", "q2"}))
    case("late-reply-keeps-current-question", "F04", late.pending, expected="q2")
    current = _context(pending, "q2", frozenset({"q1", "q2"}))
    case("exact-reply-clears-its-question", "F04", current.pending, expected=None)
    case("context-still-changes-agreement", "F04", unsolicited.agreement != pending.agreement, expected=True)

    visible = frozenset({"task:A/event:1"})
    records = {"task:A/event:1": "A", "task:B/event:2": "private B"}
    rejected = False
    try:
        _read_reference("task:B/event:2", granted=visible, records=records)
    except PermissionError:
        rejected = True
    case("existing-cross-task-ref-is-not-granted", "F05", rejected, expected=True)
    captured = frozenset({"snapshot:B-at-2"})
    case("captured-source-does-not-grant-later-source", "F05", "task:B/event:3" in captured, expected=False)

    profile_pass = True
    source_is_local = True
    case(
        "fitness-and-local-source-do-not-create-standing-directive",
        "F06",
        profile_pass and source_is_local,
        expected=True,
    )
    for adopted, selected, activation, exact_version, local_user, conflict in itertools.product(
        (False, True), repeat=6
    ):
        effective = _preference_effective(
            adopted=adopted,
            selected=selected,
            activation=activation,
            exact_version=exact_version,
            local_user=local_user,
            conflict=conflict,
        )
        expected_effective = (adopted, selected, activation, exact_version, local_user, conflict) == (
            True,
            True,
            True,
            True,
            True,
            False,
        )
        if effective != expected_effective:
            raise RuntimeError("Standing preference escaped explicit activation")
    case(
        "no-activation-keeps-default-wait",
        "F06",
        _preference_effective(
            adopted=True, selected=True, activation=False, exact_version=True, local_user=True, conflict=False
        ),
        expected=False,
    )
    case(
        "disabled-profile-cannot-apply-directive",
        "F06",
        _preference_effective(
            adopted=True, selected=False, activation=True, exact_version=True, local_user=True, conflict=False
        ),
        expected=False,
    )

    no_clients = True
    active_task = True
    idle_expired = True
    case(
        "old-viewer-rule-can-stay-forever",
        "F07",
        no_clients and not active_task and idle_expired,
        expected=False,
    )
    case(
        "idle-exit-does-not-require-task-close",
        "F07",
        _viewer_exit(clients=0, idle_seconds=600, timeout=300),
        expected=True,
    )
    for clients, elapsed in itertools.product((0, 1), (0, 299, 300, 600)):
        observed = _viewer_exit(clients=clients, idle_seconds=elapsed, timeout=300)
        if observed != (clients == 0 and elapsed >= 300):
            raise RuntimeError("Viewer timeout exceeded its finite envelope")

    receipt_inputs: dict[str, bytes] = {}
    original = _canonical({"text": "Proceed", "target": ["a1", "p1"], "epoch": 0})
    receipt_inputs["m1"] = original
    case(
        "same-message-retry-does-not-create-new-input",
        "none",
        receipt_inputs["m1"] == original,
        expected=True,
    )
    different = _canonical({"text": "Proceed", "target": ["a2", "p2"], "epoch": 1})
    case("same-message-cannot-be-retargeted", "none", receipt_inputs["m1"] != different, expected=True)

    operations = (
        "read_view",
        "context_call",
        "work",
        "complete_preconditions",
        "existing_observation",
        "reconcile",
        "cancel",
    )
    state_count = 0
    evaluations = 0
    for state, oracle in _states():
        state_count += 1
        expected_values = (state.expected(), ("stale", "stale", -1), None)
        for operation, (expectation_case, expected) in itertools.product(
            operations, enumerate(expected_values)
        ):
            result = _admit(state, operation, expected)
            evaluations += 1
            expected_admission = oracle[operation]
            if operation in {"work", "complete_preconditions"} and expectation_case != 0:
                expected_admission = False
            if result != expected_admission:
                raise RuntimeError("Guard result differs from the scenario-axis requirement table")

    if any(not item["pass"] for item in cases):
        raise RuntimeError("A recorded abstract case failed")
    return {
        "cases": cases,
        "state_count": state_count,
        "guard_evaluations": evaluations,
        "operations": list(operations),
        "standing_preference_combinations": 64,
    }


def main() -> None:
    result = _check()
    folder = Path(__file__).resolve().parent
    payload = {
        "format": 1,
        "recorded_at": datetime.now(UTC).isoformat(),
        "kind": "executor-finite-design-model",
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "product_runtime_imported": False,
        "independent_verification": False,
        "scope": "Necessary readiness/control/reference conditions in a bounded synthetic domain. "
        "Original-candidate counterexamples and proposed-rule checks; not product behavior, "
        "complete permissions/evidence checks, performance or real-user validation.",
        **result,
    }
    target = folder / "evidence/p4-model.json"
    target.write_bytes(json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8") + b"\n")
    sys.stdout.write(
        json.dumps(
            {
                "cases": len(result["cases"]),
                "states": result["state_count"],
                "guard_evaluations": result["guard_evaluations"],
                "output": target.name,
            }
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
