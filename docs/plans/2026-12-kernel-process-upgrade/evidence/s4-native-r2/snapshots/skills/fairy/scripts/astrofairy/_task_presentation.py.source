from __future__ import annotations

from typing import TYPE_CHECKING, Any

from astrofairy._capabilities import builtins
from astrofairy._contracts import (
    MODEL_CAPABILITY,
    STAGE_PACKET_VERSION,
    canonical,
    digest,
    object_value,
    parse_json,
)
from astrofairy._delivery import observe as observe_delivery
from astrofairy._errors import FairyError
from astrofairy._graph import GraphRead
from astrofairy._limits import LIMITS
from astrofairy._pagination import encode_cursor, offset_cursor
from astrofairy._store import Store

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from astrofairy._capabilities import Capability
    from astrofairy._kernel import TaskView


class TaskPresentation:
    def __init__(self, home: Path, capabilities: Mapping[str, Capability]) -> None:
        self.home = home
        self.capabilities = capabilities

    def _payload(self, state: TaskView, action: str) -> dict[str, Any] | None:
        if action == "plan":
            return {
                "op": "plan",
                "expected_agreement": state.agreement,
                "base_plan": state.plan_head,
                "reason": "<explain the concrete approach>",
                "intents": [{"key": "produce", "intention": "<state the concrete work>"}],
                "order": ["produce"],
                "dependencies": [],
            }
        if action == "confirm_plan":
            if state.plan is None:
                raise FairyError("integrity_failure", "Confirmation requires an applicable plan")
            return {
                "op": "answer",
                "message_id": "<unique-user-message-id>",
                "kind": "decision",
                "text": "<verbatim user instruction>",
                "decision": {
                    "action": "accept",
                    "scope": "brief",
                    "target": {"agreement": state.agreement, "plan": state.plan["ref"]},
                    "expected_confirmation_epoch": state.confirmation_epoch,
                },
            }
        payload = self._payload_raw(state, action)
        if payload is not None:
            if (
                payload.get("op") in {"request", "check", "review", "publish"}
                or (payload.get("op") == "close" and payload.get("outcome") == "complete")
                or action == "prepare_delivery"
            ):
                payload["expected_context"] = state.context
            if payload.get("op") == "revise":
                payload["expected_agreement"] = state.agreement
        return payload

    def next(self, state: TaskView) -> dict[str, Any]:
        task = state.task
        action = state.next_action()
        delivery = self._delivery_observation(state)
        if action == "closed":
            action = {"absent": "deliver", "unverified": "verify_delivery", "unsafe": "inspect_delivery"}[
                delivery["state"]
            ]
        return {
            "stage_packet_version": STAGE_PACKET_VERSION,
            "task": task,
            "cut": state.cut,
            "seq": state.seq,
            "revision": state.revision,
            "action": action,
            "payload": self._payload(state, action),
            "expected_context": state.context,
            "agreement": state.agreement,
            "plan": state.plan,
            "confirmation": {
                "policy": state.confirmation_policy,
                "epoch": state.confirmation_epoch,
                "satisfied": state.confirmation_satisfied,
            },
            "ready": state.work_ready(),
            "acceptance": self._acceptance(state),
            "delivery": delivery,
            "deliver_command": None if state.outcome is None else f"deliver {task}",
            "recovery": self._recovery(state),
            "goal": state.spec["goal"],
            "criteria": state.spec["criteria"],
            "assumptions": state.spec["assumptions"],
            "provisional": state.spec["provisional"],
            "resources": state.resource_status(),
            "budget_left": state.budget_left(),
            "inputs": state.inputs,
            "outputs": state.outputs,
            "user_updates": state.user_updates,
            "snapshot": state.snapshot,
            "pending": [
                call
                for call in state.calls.values()
                if call["status"] in {"pending", "unknown"} and not call.get("confirmation")
            ],
            "question": state.question,
            "execution_settled": state.execution_settled(),
            "execution_conflicts": state.execution_conflicts(),
            "issues": state.issues(),
            "unresolved_failures": state.unresolved_failures(),
            "workspace": str(self.home / "workspaces" / task),
            "capabilities": self.catalog()["matches"],
            "capability_count": len(self.capabilities),
            "discover_capabilities_via": "capabilities --query TEXT",
            "learning": self._learning_status(state),
            "captured_sources": state.captured_sources,
            "mechanical_issues": state.mechanical_issues(),
        }

    @staticmethod
    def _learning_status(state: TaskView) -> dict[str, Any]:
        if state.outcome is None:
            return {"state": "not_applicable", "reason": "Learning decisions follow delivery"}
        return {
            "state": "available" if not state.learning_decisions else "recorded",
            "latest": None if not state.learning_decisions else state.learning_decisions[-1],
            "payload": {"op": "learn", "decision": "maintain", "expected_seq": state.seq},
            "decisions": ["maintain", "defer", "no_change"],
        }

    def inspect(self, state: TaskView, *, history: bool = False) -> dict[str, Any]:
        result = self._inspection(state)
        result.update(
            agreement=state.agreement,
            plan=state.plan,
            expected_context=state.context,
            confirmation_epoch=state.confirmation_epoch,
            ready=state.work_ready(),
        )
        if history:
            result.update(state.history())
        return result

    def describe(self, name: str) -> dict[str, Any]:
        capability = self.capabilities.get(name)
        if capability is None:
            raise FairyError("missing", "Capability is not registered")
        definition = capability.definition(name)
        return {**definition, "contract_ref": digest(canonical(definition))}

    def _publish_members(self, state: TaskView) -> list[dict[str, Any]]:
        required = state.spec.get("required_roles", [])
        members: dict[str, dict[str, Any]] = {}
        if state.snapshot is not None:
            for member in state.snapshot["members"]:
                members[member["path"]] = {
                    key: member[key] for key in ("ref", "path", "bytes", "media_type", "role")
                }
        for output in state.outputs:
            role = members.get(output["path"], {}).get("role", required[0] if len(required) == 1 else "main")
            members[output["path"]] = {**output, "role": role}
        return [members[path] for path in sorted(members)]

    def _review_payload(
        self,
        state: TaskView,
        criterion: dict[str, Any],
        targets: list[dict[str, Any]],
        failure: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        if not targets:
            return None
        if criterion["checker"] != "semantic":
            return {"op": "check", "criterion": criterion["id"], "expected_seq": state.seq}
        target = targets[0]
        if target["scope"] == "content":
            selector = target["ref"]
            evidence = [target["ref"]]
        elif target["scope"] == "member":
            selector = target["member"]["path"]
            evidence = [target["member"]["ref"]]
        else:
            selector = target["snapshot"]
            snapshot = state.snapshot
            by_path = {} if snapshot is None else {member["path"]: member for member in snapshot["members"]}
            evidence = [by_path[path]["ref"] for path in target["paths"] if path in by_path]
        payload: dict[str, Any] = {
            "op": "review",
            "criterion": criterion["id"],
            "target": selector,
            "verdict": "pass",
            "basis": "<explain the concrete comparison; change the verdict if it is not a pass>",
            "evidence": evidence,
            "expected_seq": state.seq,
        }
        if failure is not None:
            payload["replaces"] = [failure["id"]]
        return payload

    def _payload_raw(self, state: TaskView, action: str) -> dict[str, Any] | None:
        if action == "prepare_delivery":
            if state.delivery_plan is None:
                return None
            return {"members": state.delivery_plan["members"]}
        if action == "refine":
            return {
                "op": "revise",
                "goal": state.spec["goal"],
                "criteria": state.spec["criteria"],
                "assumptions": state.spec["assumptions"],
                "required_roles": state.spec.get("required_roles", []),
                "governance": state.spec.get("governance", []),
                "reason": "<explain the task-specific refinement>",
                "expected_seq": state.seq,
            }
        if action == "produce":
            return {
                "op": "request",
                "purpose": "<state the concrete work unit>",
                "refs": [item["ref"] for item in state.inputs] + state.spec.get("governance", []),
                "expected_seq": state.seq,
            }
        if action == "publish":
            members = self._publish_members(state)
            if not members:
                return None
            return {"op": "publish", "members": members, "expected_seq": state.seq}
        if action in {"review", "repair"}:
            failures = state.unresolved_failures()
            if failures:
                criterion = next(
                    (item for item in state.spec["criteria"] if item["id"] == failures[0]["criterion"]),
                    None,
                )
                if criterion is not None:
                    payload = self._review_payload(
                        state, criterion, failures[0]["current_targets"], failures[0]
                    )
                    if payload is not None:
                        return payload
            for issue in state.issues():
                if not issue["criterion"]["required"]:
                    continue
                payload = self._review_payload(state, issue["criterion"], issue["targets"])
                if payload is not None:
                    return payload
            members = self._publish_members(state)
            return {"op": "publish", "members": members, "expected_seq": state.seq} if members else None
        if action == "check":
            return {"op": "check", "expected_seq": state.seq}
        if action == "close":
            return {"op": "close", "outcome": "complete", "expected_seq": state.seq}
        if action == "close_partial":
            return {
                "op": "close",
                "outcome": "partial",
                "note": "<state the concrete gap>",
                "expected_seq": state.seq,
            }
        if action == "close_failed":
            return {
                "op": "close",
                "outcome": "failed",
                "note": "<state the specific blocker>",
                "expected_seq": state.seq,
            }
        if action == "resolve_pending":
            for call in state.calls.values():
                if call["status"] not in {"pending", "unknown"} or call.get("confirmation"):
                    continue
                if call["capability"] == MODEL_CAPABILITY:
                    return {
                        "op": "report",
                        "call": call["id"],
                        "path": "result.md",
                        "text": "<actual result>",
                        "expected_seq": state.seq,
                    }
                if call.get("reconciler"):
                    return {
                        "op": "invoke",
                        "capability": call["reconciler"]["name"],
                        "parameters": {"call": call["id"]},
                        "expected_seq": state.seq,
                    }
                return None
        return None

    def _acceptance(self, state: TaskView) -> dict[str, Any]:
        required_checkers = {
            "snapshot.check" if criterion["scope"] == "collection" else "content.check"
            for criterion in state.spec["criteria"]
            if criterion["checker"] != "semantic"
        }
        return {
            "complete": state.complete(),
            "provisional_refined": not state.spec.get("provisional", False),
            "snapshot_ref": None if state.snapshot is None else state.snapshot["ref"],
            "required_roles": state.spec.get("required_roles", []),
            "missing_roles": state.missing_roles(),
            "governance": state.spec.get("governance", []),
            "missing_governance": state.missing_governance(),
            "delivery_plan": state.delivery_plan,
            "missing_delivery_members": state.missing_delivery_members(),
            "required_criteria": [
                criterion["id"] for criterion in state.spec["criteria"] if criterion["required"]
            ],
            "open_issues": [
                {
                    "criterion": issue["criterion"]["id"],
                    "reason": issue["reason"],
                    "targets": issue["targets"],
                }
                for issue in state.issues()
            ],
            "unresolved_failures": [
                {"id": failure["id"], "criterion": failure["criterion"]}
                for failure in state.unresolved_failures()
            ],
            "question_pending": state.question is not None,
            "execution_settled": state.execution_settled(),
            "assessment": {
                "checker_contracts": state.checker_contracts,
                "missing_checkers": sorted(required_checkers - set(state.checker_contracts)),
            },
        }

    def _delivery_observation(self, state: TaskView) -> dict[str, Any]:
        if state.outcome is None:
            return {
                "state": "not_closed",
                "task": state.task,
                "seq": state.seq,
                "target": None,
                "validation": "not_checked",
            }
        return observe_delivery(self.home, state.task, state.seq)

    def _recovery(self, state: TaskView) -> dict[str, Any]:
        return {
            "task": state.task,
            "cut": state.cut,
            "seq": state.seq,
            "revision": state.revision,
            "workspace": str(self.home / "workspaces" / state.task),
            "snapshot_ref": None if state.snapshot is None else state.snapshot["ref"],
            "delivery_plan": state.delivery_plan,
            "delivery_progress": sorted(state.delivery_progress),
            "pending_calls": [
                call["id"]
                for call in state.calls.values()
                if call["status"] in {"pending", "unknown"} and not call.get("confirmation")
            ],
            "read_via": "read DOCUMENT --task TASK --pointer /FIELD",
        }

    def catalog(
        self, query: str = "", limit: int = LIMITS.catalog_default_limit, cursor: str | None = None
    ) -> dict[str, Any]:
        if not 1 <= limit <= LIMITS.catalog_max_limit:
            raise FairyError(
                "limit",
                f"Capability lookup limit must be between 1 and {LIMITS.catalog_max_limit}",
            )
        names = [name for name in sorted(self.capabilities) if query.casefold() in name.casefold()]
        identity = {
            "query": digest(query.encode("utf-8")),
            "catalog": digest(canonical(names)),
        }
        offset = 0 if cursor is None else offset_cursor(cursor, fields=identity)
        page = names[offset : offset + limit]
        result: dict[str, Any] = {
            "matches": [
                {
                    key: value
                    for key, value in self.describe(name).items()
                    if key in {"name", "effect", "admission", "description", "contract_ref"}
                }
                for name in page
            ],
            "total": len(names),
        }
        if offset + len(page) < len(names):
            result["next_cursor"] = encode_cursor({"offset": offset + len(page), **identity})
        return result

    def _inspection(self, state: TaskView) -> dict[str, Any]:
        return {
            "task": state.task,
            "cut": state.cut,
            "seq": state.seq,
            "revision": state.revision,
            "spec": state.spec,
            "resources": state.resource_status(),
            "outcome": state.outcome,
            "execution_settled": state.execution_settled(),
            "execution_conflicts": state.execution_conflicts(),
            "inputs": state.inputs,
            "user_updates": state.user_updates,
            "snapshots": state.snapshots,
            "snapshot": state.snapshot,
            "delivery_plan": state.delivery_plan,
            "delivery_progress": sorted(state.delivery_progress),
            "missing_delivery_members": state.missing_delivery_members(),
            "governance": state.spec.get("governance", []),
            "missing_governance": state.missing_governance(),
            "learning_decisions": state.learning_decisions,
            "captured_sources": state.captured_sources,
            "mechanical_issues": state.mechanical_issues(),
            "role_coverage": state.role_coverage(),
            "missing_roles": state.missing_roles(),
            "reviews": state.reviews,
            "issues": state.issues(),
            "unresolved_failures": state.unresolved_failures(),
            "feedback": state.feedback,
            "assets": state.assets,
            "calls": list(state.calls.values()),
        }


def read_task(home: Path, task: str, *, next_step: bool = False, history: bool = False) -> dict[str, Any]:
    capabilities = builtins()
    with GraphRead.open(home, task=task) as reader:
        view = reader.task_view()
    view.checker_contracts = {
        name: digest(canonical(capabilities[name].definition(name)))
        for name in ("content.check", "snapshot.check")
        if name in capabilities
    }
    view.live_checkers = True
    presenter = TaskPresentation(home, capabilities)
    return presenter.next(view) if next_step else presenter.inspect(view, history=history)


def read_contract(home: Path, task: str, reference: str) -> dict[str, Any]:
    with GraphRead.open(home, task=task) as reader:
        view = reader.task_view()
    if not any(
        call["contract_ref"] == reference or (call.get("reconciler") or {}).get("contract_ref") == reference
        for call in view.calls.values()
    ):
        raise FairyError("permission", "Definition is not recorded for this task")
    store = Store.read_only(home)
    try:
        definition = object_value(parse_json(store.get(reference).decode("utf-8")))
    finally:
        store.close()
    return {"task": task, "seq": view.seq, "contract_ref": reference, "definition": definition}
