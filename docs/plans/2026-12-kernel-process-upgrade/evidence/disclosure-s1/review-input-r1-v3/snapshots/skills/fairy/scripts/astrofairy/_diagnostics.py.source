from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from astrofairy._contracts import canonical

if TYPE_CHECKING:
    from astrofairy._kernel import TaskView


def _unique(refs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    values = {canonical(ref): ref for ref in refs}
    return [values[key] for key in sorted(values)]


def mechanical_issues(state: TaskView) -> list[dict[str, Any]]:
    state = replace(state, live_checkers=False, checker_contracts={})
    facts = state.facts
    result = []

    def add(code: str, targets: list[dict[str, Any]], basis: list[dict[str, Any]], reason: str) -> None:
        facts.history.consume(1 + len(targets) + len(basis))
        result.append({"code": code, "targets": _unique(targets), "basis": _unique(basis), "reason": reason})

    if state.plan is None:
        if state.plan_head is None:
            add(
                "plan_missing", [state.agreement], [state.agreement], "No plan is declared for this agreement"
            )
        else:
            add(
                "stale_plan",
                [state.plan_head],
                [state.agreement, state.plan_head],
                "The selected plan belongs to an earlier agreement",
            )
    if not state.confirmation_satisfied:
        targets = [state.agreement] + ([] if state.plan is None else [state.plan["ref"]])
        add(
            "confirmation_required",
            targets,
            [*targets, state.confirmation_epoch],
            "The current plan has no effective confirmation",
        )
    if state.question is not None:
        ref = state.question["ref"]
        add("waiting_answer", [ref], [ref], "A recorded question still awaits its answer")
    for call in state.calls.values():
        ref = call["id"]
        basis = [ref, *[obs["ref"] for obs in call.get("observations", [])]]
        if call.get("conflicts"):
            add(
                "context_conflict",
                [ref],
                basis,
                "Conflicting positive execution observations remain recorded",
            )
        elif call["status"] in {"pending", "unknown"} and not call.get("confirmation"):
            add("unknown_call", [ref], basis, "An execution has no settled result")
    criteria = {
        facts.value(ref, "criterion")["id"]: ref for ref in facts.targets(state.agreement, "criterion")
    }
    snapshot = [] if state.snapshot is None else [state.snapshot["record"]]
    for issue in state.issues():
        criterion = criteria[issue["criterion"]["id"]]
        basis = [state.agreement, criterion, *snapshot]
        if issue["reviews"]:
            for review in issue["reviews"]:
                add(
                    "failed_check",
                    [review["id"]],
                    [*basis, review["id"], facts.one(review["id"], "target")],
                    "A recorded review does not pass this exact target",
                )
        else:
            add(
                "missing_check",
                [criterion],
                basis,
                "The exact criterion target or its recorded assessment is missing",
            )
    for failure in state.unresolved_failures():
        ref = failure["id"]
        add(
            "failed_check",
            [ref],
            [ref, failure["agreement"], facts.one(ref, "target")],
            "A failed or unknown review has not been explicitly replaced",
        )
    if state.missing_roles():
        add(
            "missing_role",
            snapshot or [state.agreement],
            [state.agreement, *snapshot],
            "Required publication roles are absent: " + ", ".join(state.missing_roles()),
        )
    unique = {canonical(row): row for row in result}
    return [unique[key] for key in sorted(unique)]
