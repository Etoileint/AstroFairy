from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from astrofairy._contracts import (
    ResourcePolicy,
    canonical,
    criterion_fingerprint,
    digest,
    effect_value,
    integer,
    object_value,
    parse_json,
    snapshot_value,
    text_value,
)
from astrofairy._errors import FairyError
from astrofairy._graph import model_identity
from astrofairy._task_graph import TaskFacts, ref_key
from astrofairy._task_input import verify_input

if TYPE_CHECKING:
    from collections.abc import Callable

    from astrofairy._graph import GraphHistory


@dataclass
class TaskView:
    task: str
    spec: dict[str, Any]
    seq: int = 0
    revision: int = 1
    calls: dict[str, dict[str, Any]] = field(default_factory=dict)
    snapshots: list[dict[str, Any]] = field(default_factory=list)
    reviews: list[dict[str, Any]] = field(default_factory=list)
    inputs: list[dict[str, Any]] = field(default_factory=list)
    feedback: list[dict[str, Any]] = field(default_factory=list)
    assets: list[str] = field(default_factory=list)
    learning_decisions: list[dict[str, Any]] = field(default_factory=list)
    captured_sources: list[dict[str, Any]] = field(default_factory=list)
    delivery_plan: dict[str, Any] | None = None
    delivery_progress: dict[str, dict[str, Any]] = field(default_factory=dict)
    question: dict[str, Any] | None = None
    question_count: int = 0
    outcome: str | None = None
    checker_contracts: dict[str, str] = field(default_factory=dict)
    live_checkers: bool = False

    _facts: TaskFacts | None = field(default=None, repr=False)
    created: dict[str, Any] = field(default_factory=dict)
    agreement: dict[str, Any] = field(default_factory=dict)
    plan: dict[str, Any] | None = None
    confirmation_epoch: dict[str, Any] = field(default_factory=dict)
    confirmation_policy: str = "require"
    confirmation_satisfied: bool = False
    canonical_inputs: dict[str, dict[str, Any]] = field(default_factory=dict, repr=False)

    @classmethod
    def from_history(cls, history: GraphHistory, task: str, content: Callable[[str], bytes]) -> TaskView:
        return _project_task(history, task, content)

    @property
    def facts(self) -> TaskFacts:
        if self._facts is None:
            raise FairyError("integrity_failure", "Task view requires verified facts")
        return self._facts

    @property
    def cut(self) -> dict[str, Any]:
        if self._facts is None:
            raise FairyError("integrity_failure", "Task view requires a verified graph cut")
        return {
            "format": 1,
            "store": self._facts.history.store_id,
            "model": model_identity(),
            "heads": [{"owner": self._facts.owner.value(), "head": self._facts.head}],
            "proof": self._facts.history.proof(),
        }

    @property
    def plan_head(self) -> dict[str, Any] | None:
        if self._facts is None:
            raise FairyError("integrity_failure", "Task view requires verified facts")
        reference = self._facts.heads.get("task.plan")
        return None if reference is None else dict(reference)

    def history(self) -> dict[str, Any]:
        if self._facts is None:
            raise FairyError("integrity_failure", "Task view requires verified facts")
        records = [
            self._facts.record(record["ref"]) | {"ref": record["ref"]} for record in self._facts.records
        ]
        anchors = {ref_key(record["ref"]) for record in records}
        relations = []
        for relation in self._facts.history.relations():
            self._facts.history.consume()
            if ref_key(relation["anchor"]) in anchors:
                relations.append(relation)
        return {"records": records, "relations": relations}

    @property
    def user_updates(self) -> list[dict[str, Any]]:
        if self._facts is None:
            raise FairyError("integrity_failure", "Task view requires verified facts")
        return [
            {
                "ref": deepcopy(item["ref"]),
                "seq": self._facts.sequences[item["ref"]["commit"]],
                "payload": deepcopy(item["command"]),
            }
            for item in self.canonical_inputs.values()
            if item["command"]["kind"] == "context"
        ]

    @property
    def context(self) -> dict[str, Any] | None:
        if self.plan is None:
            return None
        return {
            "agreement": self.agreement,
            "plan": self.plan["ref"],
            "confirmation_epoch": self.confirmation_epoch,
        }

    def brief_ready(self) -> bool:
        return (
            not self.spec.get("provisional", False)
            and self.plan is not None
            and self.confirmation_satisfied
            and self.question is None
        )

    def work_ready(self) -> bool:
        return self.outcome is None and self.brief_ready()

    @property
    def snapshot(self) -> dict[str, Any] | None:
        return self.snapshots[-1] if self.snapshots else None

    @property
    def outputs(self) -> list[dict[str, Any]]:
        return [item for call in self.calls.values() for item in call["outputs"]]

    def current_targets(self, criterion: dict[str, Any]) -> list[dict[str, Any]]:
        snapshot = self.snapshot
        if snapshot is None:
            return []
        members = snapshot["members"]
        by_path = {member["path"]: member for member in members}
        present = {member["ref"] for member in members}
        scope = criterion["scope"]
        target = criterion["target"]
        if scope == "content":
            if target is None:
                refs = sorted(present)
            elif isinstance(target, str):
                refs = [target] if target in present else []
            else:
                refs = [] if any(ref not in present for ref in target) else target
            return [{"scope": "content", "ref": ref} for ref in refs]
        if scope == "member":
            if not isinstance(target, str) or target not in by_path:
                return []
            return [{"scope": "member", "member": by_path[target]}]
        if target is None:
            selected = members
        else:
            if any(path not in by_path for path in target):
                return []
            selected = [by_path[path] for path in target]
        return [
            {
                "scope": "collection",
                "snapshot": snapshot["ref"],
                "paths": [member["path"] for member in selected],
            }
        ]

    def _review_applies(
        self, review: dict[str, Any], criterion: dict[str, Any], target: dict[str, Any]
    ) -> bool:
        if (
            review["criterion"] != criterion["id"]
            or review["criterion_fingerprint"] != criterion_fingerprint(criterion)
            or review["revision"] != self.revision
            or review.get("agreement") != self.agreement
            or canonical(review["target"]) != canonical(target)
        ):
            return False
        snapshot = self.snapshot
        if review["producer"] == "model":
            return (
                snapshot is not None
                and review.get("snapshot") == snapshot["ref"]
                and review_is_grounded(self, review, self.checker_contracts)
            )
        return review_is_grounded(self, review, self.checker_contracts)

    def active_reviews(self) -> list[dict[str, Any]]:
        if self.snapshot is None:
            return []
        criteria = {criterion["id"]: criterion for criterion in self.spec["criteria"]}
        eligible = []
        for review in self.reviews:
            criterion = criteria.get(review.get("criterion"))
            if criterion is None:
                continue
            targets = self.current_targets(criterion)
            if any(self._review_applies(review, criterion, target) for target in targets):
                eligible.append(review)
        replaced = {ref_key(identity) for review in eligible for identity in review["replaces"]}
        return [review for review in eligible if ref_key(review["id"]) not in replaced]

    def mechanical_issues(self) -> list[dict[str, Any]]:
        from astrofairy._diagnostics import mechanical_issues  # noqa: PLC0415 - fixed historical diagnostic policy.

        return mechanical_issues(self)

    def issues(self) -> list[dict[str, Any]]:
        reviews = self.active_reviews()
        issues = []
        for criterion in self.spec["criteria"]:
            targets = self.current_targets(criterion)
            if not targets:
                issues.append(
                    {"criterion": criterion, "targets": [], "reviews": [], "reason": "target_missing"}
                )
                continue
            for target in targets:
                group = [
                    review
                    for review in reviews
                    if review["criterion"] == criterion["id"]
                    and canonical(review["target"]) == canonical(target)
                ]
                if not group:
                    issues.append(
                        {
                            "criterion": criterion,
                            "targets": [target],
                            "reviews": [],
                            "reason": "missing_check",
                        }
                    )
                elif any(review["verdict"] != "pass" for review in group):
                    issues.append(
                        {"criterion": criterion, "targets": [target], "reviews": group, "reason": "failed"}
                    )
        return issues

    def unresolved_failures(self) -> list[dict[str, Any]]:
        criteria = {criterion["id"]: criterion for criterion in self.spec["criteria"]}
        replaced = {ref_key(identity) for review in self.reviews for identity in review["replaces"]}
        return [
            {
                **review,
                "criterion_required": criteria[review["criterion"]]["required"],
                "criterion_scope": criteria[review["criterion"]]["scope"],
                "current_targets": self.current_targets(criteria[review["criterion"]]),
            }
            for review in self.reviews
            if review["verdict"] != "pass"
            and review["revision"] == self.revision
            and review.get("agreement") == self.agreement
            and review["criterion"] in criteria
            and ref_key(review["id"]) not in replaced
        ]

    def role_coverage(self) -> dict[str, int]:
        snapshot = self.snapshot
        if snapshot is None:
            return {}
        roles = sorted(member["role"] for member in snapshot["members"])
        return {role: roles.count(role) for role in set(roles)}

    def missing_roles(self) -> list[str]:
        present = set(self.role_coverage())
        return [role for role in self.spec.get("required_roles", []) if role not in present]

    def missing_governance(self) -> list[str]:
        return [ref for ref in self.spec.get("governance", []) if ref not in self.assets]

    def missing_delivery_members(self) -> list[str]:
        if self.delivery_plan is None or self.snapshot is None:
            return (
                []
                if self.delivery_plan is None
                else [member["path"] for member in self.delivery_plan["members"]]
            )
        by_path = {member["path"]: member for member in self.snapshot["members"]}
        return [
            member["path"]
            for member in self.delivery_plan["members"]
            if member["path"] not in by_path
            or by_path[member["path"]]["role"] != member["role"]
            or by_path[member["path"]]["media_type"] != member["media_type"]
        ]

    def complete(self) -> bool:
        return (
            self.brief_ready()
            and bool(self.snapshot)
            and not self.spec.get("provisional", False)
            and self.question is None
            and not self.missing_roles()
            and not self.missing_governance()
            and not self.missing_delivery_members()
            and not any(issue["criterion"]["required"] for issue in self.issues())
            and not any(item["criterion_required"] for item in self.unresolved_failures())
            and self.execution_settled()
        )

    def next_action(self) -> str:
        if self.execution_conflicts():
            return "inspect_conflict"
        if self.outcome is not None:
            return "closed"
        if self.complete():
            return "close"
        if self.question is not None:
            return "wait_for_answer"
        if not self.execution_settled():
            return "resolve_pending"
        if self.spec.get("provisional", False):
            return "refine"
        if self.plan is None:
            return "plan"
        if not self.confirmation_satisfied:
            return "confirm_plan"
        if self.delivery_plan is not None and self.missing_delivery_members():
            return "prepare_delivery"
        if self.snapshot is None:
            if self.outputs:
                return "publish"
            return "produce" if self.budget_left() else "close_failed"
        if self.missing_roles():
            return "publish" if self.outputs else "produce"
        failures = [failure for failure in self.unresolved_failures() if failure["criterion_required"]]
        if failures:
            if not self.budget_left() and any(
                failure["producer"].startswith("tool:") for failure in failures
            ):
                return "close_partial"
            return "review"
        issues = [issue for issue in self.issues() if issue["criterion"]["required"]]
        if not self.budget_left():
            return (
                "review"
                if all(issue["criterion"]["checker"] == "semantic" for issue in issues)
                else "close_partial"
            )
        return "repair" if any(issue["reviews"] for issue in issues) else "review"

    def execution_conflicts(self) -> list[dict[str, Any]]:
        return [
            {"call": call["id"], "first": call["positive"], "conflicts": call["conflicts"]}
            for call in self.calls.values()
            if call.get("conflicts")
        ]

    def execution_settled(self) -> bool:
        return not self.execution_conflicts() and all(
            call["status"] not in {"pending", "unknown"} or call.get("confirmation")
            for call in self.calls.values()
        )

    def counted_calls(self) -> int:
        return sum(1 for call in self.calls.values() if call.get("counted", True))

    def budget_left(self) -> int:
        return max(0, ResourcePolicy.restore(self.spec["resources"]).work_calls - self.counted_calls())

    def resource_status(self) -> dict[str, Any]:
        policy = ResourcePolicy.restore(self.spec["resources"])
        used = self.counted_calls()
        return {
            **policy.snapshot(),
            "used_calls": used,
            "free_calls": len(self.calls) - used,
            "remaining_calls": self.budget_left(),
            "warning": used >= policy.warning_calls,
            "exhausted": self.budget_left() == 0,
        }


def _project_task(history: GraphHistory, task: str, content: Callable[[str], bytes]) -> TaskView:
    facts = TaskFacts(history, task)
    created = facts.of_kind("task.created")
    if len(created) != 1 or facts.head is None:
        raise FairyError("missing", "Task requires exactly one authenticated creation")
    creation = created[0]
    initial = facts.one(creation["ref"], "initial_agreement")
    agreement = facts.heads.get("task.agreement")
    if agreement is None:
        raise FairyError("integrity_failure", "Task has no selected agreement")
    revisions: dict[str, int] = {}

    def ordinal(reference: dict[str, Any]) -> int:
        chain = []
        current = reference
        while ref_key(current) not in revisions:
            if current in chain:
                raise FairyError("integrity_failure", "Agreement revision history contains a cycle")
            chain.append(current)
            record = facts.own(current, "agreement")
            previous = facts.one(record["ref"], "revises", optional=True)
            if previous is None:
                if current != initial:
                    raise FairyError("integrity_failure", "Agreement is detached from task creation")
                revisions[ref_key(current)] = 1
                break
            current = previous
        for ancestor in reversed(chain):
            if ref_key(ancestor) not in revisions:
                previous = facts.one(ancestor, "revises")
                revisions[ref_key(ancestor)] = revisions[ref_key(previous)] + 1
        return revisions[ref_key(reference)]

    spec = facts.value(agreement, "agreement")
    spec["request"] = creation["value"]["request"]
    spec["criteria"] = [facts.value(ref, "criterion") for ref in facts.targets(agreement, "criterion")]
    spec["governance"] = [
        facts.value(ref, "asset.package")["package_ref"] for ref in facts.targets(agreement, "governance")
    ]
    ResourcePolicy.restore(spec["resources"])
    if spec["resources"] != creation["value"]["resources"] or spec["effects"] != creation["value"]["effects"]:
        raise FairyError("integrity_failure", "Agreement changed the fixed task policy")
    view = TaskView(task, spec, seq=facts.head["seq"], revision=ordinal(agreement), _facts=facts)
    view.created, view.agreement = creation["ref"], agreement
    view.inputs = [
        {
            **facts.value(ref, "content"),
            "name": "input-" + str(index),
            "path": "input-" + str(index),
            "media_type": "application/octet-stream",
        }
        for index, ref in enumerate(facts.targets(creation["ref"], "input"), 1)
    ]
    view.captured_sources = [
        {**facts.value(ref, "source.captured"), "ref": ref}
        for ref in facts.targets(creation["ref"], "captured_source")
    ]
    asset_sources = facts.targets(creation["ref"], "applied_asset")
    asset_sources.extend(facts.targets(agreement, "governance"))
    for call in facts.of_kind("call"):
        asset_sources.extend(
            ref for ref in facts.targets(call["ref"], "input") if facts.record(ref)["kind"] == "asset.package"
        )
    view.assets = sorted({facts.value(ref, "asset.package")["package_ref"] for ref in asset_sources})
    plan = facts.heads.get("task.plan")
    if plan is not None and facts.one(plan, "agreement") == agreement:
        intents = [{**facts.value(ref, "intent"), "ref": ref} for ref in facts.targets(plan, "has_intent")]
        by_ref = {ref_key(item["ref"]): item["key"] for item in intents}
        view.plan = {
            **facts.value(plan, "plan"),
            "ref": plan,
            "agreement": agreement,
            "intents": intents,
            "dependencies": [
                {"after": by_ref[ref_key(edge["source"])], "before": by_ref[ref_key(edge["target"])]}
                for edge in facts.relations(plan, "depends_on")
            ],
        }
    policy = facts.heads.get("task.confirmation_policy")
    if policy is None:
        raise FairyError("integrity_failure", "Task has no confirmation policy")
    view.confirmation_epoch = policy
    view.confirmation_policy = (
        creation["value"]["initial_policy"]
        if policy == creation["ref"]
        else facts.value(policy, "input")["action"]
    )
    for item in facts.of_kind("input"):
        value, reference = item["value"], item["ref"]
        command = object_value(parse_json(content(value["canonical_input_ref"]).decode("utf-8")))
        roles = {
            role: facts.one(reference, role)
            for role in ("reply_to", "about_task", "about_agreement", "about_plan", "confirmation_epoch")
            if facts.targets(reference, role)
        }
        verify_input(command, value, roles)
        if value["message_id"] in view.canonical_inputs:
            raise FairyError("integrity_failure", "Task contains duplicate message identities")
        view.canonical_inputs[value["message_id"]] = {"ref": reference, "command": command}
    decision = facts.heads.get("task.confirmation_decision")
    view.confirmation_satisfied = view.confirmation_policy == "skip"
    if decision is not None:
        value = facts.value(decision, "input")
        view.confirmation_satisfied |= (
            value["scope"] == "brief"
            and value["action"] in {"accept", "skip"}
            and facts.one(decision, "about_agreement") == agreement
            and view.plan is not None
            and facts.one(decision, "about_plan") == view.plan["ref"]
            and facts.one(decision, "confirmation_epoch") == policy
        )
    question = facts.heads.get("task.pending_question")
    view.question = None if question is None else {**facts.value(question, "question"), "ref": question}
    view.question_count = len(facts.of_kind("question"))
    for item in facts.of_kind("call"):
        reference, value = item["ref"], item["value"]
        linked_agreement = facts.one(reference, "agreement", optional=True)
        view.calls[ref_key(reference)] = {
            **value,
            "id": reference,
            "status": "pending",
            "outputs": [],
            "agreement": linked_agreement,
            "plan": facts.one(reference, "plan", optional=True),
            "confirmation_epoch": facts.one(reference, "confirmation_epoch"),
            "intent_refs": facts.targets(reference, "declares_intent"),
            "responds_to": facts.targets(reference, "responds_to"),
            "reconciles": facts.one(reference, "reconciles", optional=True),
            "revision": ordinal(linked_agreement) if linked_agreement else 1,
            "invoked_seq": facts.sequences[reference["commit"]],
        }
    for item in facts.of_kind("observation"):
        reference = item["ref"]
        call_ref = facts.one(reference, "observes")
        call = view.calls[ref_key(call_ref)]
        value = item["value"]
        outputs = [facts.value(ref, "output") for ref in facts.targets(reference, "has_output")]
        observation = {**value, "outputs": outputs, "call": call_ref, "ref": reference}
        call.setdefault("observations", []).append(observation)
        call.update(value, outputs=outputs)
        if call["effect"] == "write" and value["origin"] == "tool" and value["status"] == "ok":
            _positive(call, value["result"], call_ref, facts.sequences[reference["commit"]])
        proof = reconciliation_for(view, ref_key(call_ref), observation)
        if proof is not None:
            target = view.calls[ref_key(call["reconciles"])]
            fact = _positive(target, proof["result"], call_ref, facts.sequences[reference["commit"]])
            target.setdefault("confirmation", {**fact, "basis": proof["basis"]})
    for item in facts.of_kind("snapshot"):
        members = [facts.value(ref, "member") for ref in facts.targets(item["ref"], "has_member")]
        view.snapshots.append(
            {
                **item["value"],
                "record": item["ref"],
                "members": snapshot_value(members)["members"],
                "seq": facts.sequences[item["ref"]["commit"]],
            }
        )
    for item in facts.of_kind("review"):
        reference, value = item["ref"], item["value"]
        checker = value["checker"]
        linked_agreement = facts.one(reference, "agreement")
        if value["revision"] != ordinal(linked_agreement):
            raise FairyError("integrity_failure", "Review revision differs from its exact agreement")
        view.reviews.append(
            {
                **value,
                "id": reference,
                "agreement": linked_agreement,
                "criterion": facts.value(facts.one(reference, "assesses"), "criterion")["id"],
                "target": value["target_value"],
                "producer": checker["producer"],
                "checker_capability": checker["capability"],
                "checker_contract": checker["contract_ref"],
                "call": facts.one(reference, "producer", optional=True),
                "snapshot_record": facts.one(reference, "snapshot"),
                "replaces": facts.targets(reference, "replaces"),
                "evidence": facts.targets(reference, "evidence"),
            }
        )
    view.feedback = [{**item["value"], "ref": item["ref"]} for item in facts.of_kind("feedback")]
    delivery = facts.heads.get("task.delivery_plan")
    view.delivery_plan = (
        None
        if delivery is None
        else {**facts.value(delivery, "delivery.plan")["members"], "record": delivery}
    )
    view.delivery_progress = {
        item["value"]["member"]["path"]: item["value"]["member"]
        for item in facts.of_kind("delivery.progress")
        if item["value"]["status"] == "done"
    }
    for item in facts.of_kind("learning.decision"):
        child = facts.one(item["ref"], "creates", optional=True)
        capture = facts.one(item["ref"], "captured_from", optional=True)
        learning: dict[str, Any] = {
            **item["value"],
            "ref": item["ref"],
            "seq": facts.sequences[item["ref"]["commit"]],
        }
        if child is not None:
            learning["learning_task"] = facts.record(child, "task.created")["owner"]["id"]
        if capture is not None:
            learning["source"] = capture
        view.learning_decisions.append(learning)
    outcome = facts.heads.get("task.outcome")
    view.outcome = None if outcome is None else facts.value(outcome, "outcome")["outcome"]
    return view


def _positive(call: dict[str, Any], result: Any, source: dict[str, Any], seq: int) -> dict[str, Any]:
    fact = {"source_call": source, "seq": seq, "result_digest": digest(canonical(result))}
    first = call.setdefault("positive", fact)
    if first["result_digest"] != fact["result_digest"]:
        call.setdefault("conflicts", []).append(fact)
    return fact


def reconciliation_for(state: TaskView, identity: str, observation: dict[str, Any]) -> dict[str, Any] | None:
    source = state.calls[identity]
    target_id = source.get("reconciles")
    if target_id is None or observation["origin"] != "tool" or observation["status"] != "ok":
        return None
    target = state.calls[ref_key(target_id)]
    if (
        target["effect"] != "write"
        or source["effect"] != "read"
        or target["invoked_seq"] >= source["invoked_seq"]
        or source["parameters"] != {"call": target_id}
        or target["reconciler"] != {"name": source["capability"], "contract_ref": source["contract_ref"]}
    ):
        raise FairyError("invalid", "Verification does not match its committed authority")
    proof = observation["result"].get("reconciliation")
    if proof is None:
        return None
    proof = object_value(proof)
    if type(proof.get("final")) is not bool:
        raise FairyError("invalid", "Verification must declare boolean finality")
    if not proof["final"]:
        return None
    expected = {"call": target_id, "operation": target["operation"], "contract_ref": target["contract_ref"]}
    if set(proof) != {"target", "final", "result", "basis"} or canonical(proof["target"]) != canonical(
        expected
    ):
        raise FairyError("invalid", "Final confirmation must bind the exact attempt")
    object_value(proof["result"])
    text_value(proof["basis"], "confirmation basis")
    return proof


def admit_call(state: TaskView, effect: str, operation: str, *, counted: bool = True) -> None:
    require_open(state)
    effect_value(effect)
    if effect not in state.spec["effects"]:
        raise FairyError("permission", "Capability effect is outside this task's scope")
    if counted and state.budget_left() == 0:
        raise FairyError("budget", "Invocation budget exhausted; deliver honestly or request help")
    if any(
        call["operation"] == operation
        and (call["status"] in {"pending", "unknown"} or call.get("confirmation") or call.get("conflicts"))
        for call in state.calls.values()
    ):
        raise FairyError("unknown", "Previous execution is unresolved or confirmed; do not repeat it")


def require_open(state: TaskView) -> None:
    if state.outcome is not None:
        raise FairyError("closed", "Task is closed; late observations and feedback remain recordable")


def require_sequence(state: TaskView, expected_seq: int | None) -> None:
    if expected_seq is not None and state.seq != integer(expected_seq, "expected sequence"):
        raise FairyError("conflict", "Task changed; inspect before submitting")


def review_is_grounded(
    state: TaskView, review: dict[str, Any], checker_contracts: dict[str, str] | None = None
) -> bool:
    criterion = next((item for item in state.spec["criteria"] if item["id"] == review.get("criterion")), None)
    if criterion is None or review.get("verdict") not in {"pass", "fail", "unknown"}:
        return False
    if not isinstance(review.get("basis"), str) or not review["basis"].strip():
        return False
    if criterion["checker"] == "semantic":
        return (
            review.get("producer") == "model"
            and review.get("call") is None
            and review.get("checker_contract") is None
        )
    capability = "snapshot.check" if criterion["scope"] == "collection" else "content.check"
    if review.get("producer") != "tool:" + criterion["checker"]:
        return False
    call_id = review.get("call")
    call = state.calls.get(ref_key(call_id)) if isinstance(call_id, dict) else None
    if (
        call is None
        or call["capability"] != capability
        or call["status"] != "ok"
        or call["origin"] != "tool"
        or call["revision"] != review.get("revision")
        or call.get("agreement") != review.get("agreement")
        or review.get("checker_capability") != capability
        or review.get("checker_contract") != call["contract_ref"]
    ):
        return False
    recorded_contract = None if checker_contracts is None else checker_contracts.get(capability)
    if state.live_checkers:
        if recorded_contract != call["contract_ref"]:
            return False
    elif recorded_contract is not None and recorded_contract != call["contract_ref"]:
        return False
    target = review.get("target")
    if not isinstance(target, dict):
        return False
    if criterion["scope"] == "content":
        expected = {
            "ref": target.get("ref"),
            "checker": criterion["checker"],
            "parameters": criterion["parameters"],
        }
    elif criterion["scope"] == "member":
        member = target.get("member")
        if not isinstance(member, dict):
            return False
        expected = {
            "ref": member.get("ref"),
            "checker": criterion["checker"],
            "parameters": criterion["parameters"],
        }
    else:
        expected = {
            "snapshot": target.get("snapshot"),
            "paths": target.get("paths"),
            "checker": criterion["checker"],
            "parameters": criterion["parameters"],
        }
    if canonical(call["parameters"]) != canonical(expected):
        return False
    result = call["result"]
    return (
        canonical(result.get("checked")) == canonical(expected)
        and result.get("verdict") == review["verdict"]
        and result.get("basis") == review["basis"]
    )


def admit_review(state: TaskView, review: dict[str, Any]) -> None:
    require_open(state)
    if state.snapshot is None:
        raise FairyError("not_ready", "Publish a snapshot before reviewing it")
    if review["revision"] != state.revision or review.get("agreement") != state.agreement:
        raise FairyError("stale", "Review must bind the current task revision")
    criterion = next((item for item in state.spec["criteria"] if item["id"] == review.get("criterion")), None)
    if criterion is None or review.get("verdict") not in {"pass", "fail", "unknown"}:
        raise FairyError("invalid", "Unknown criterion or verdict")
    if review.get("criterion_fingerprint") != criterion_fingerprint(criterion):
        raise FairyError("stale", "Review must bind the current criterion definition")
    targets = state.current_targets(criterion)
    if not any(canonical(target) == canonical(review.get("target")) for target in targets):
        raise FairyError("not_ready", "Criterion target is not present in the current snapshot")
    expected = "model" if criterion["checker"] == "semantic" else "tool:" + criterion["checker"]
    if review.get("producer") != expected:
        raise FairyError("permission", "Review producer does not match the criterion's checker")
    if review["producer"] == "model" and review.get("snapshot") != state.snapshot["ref"]:
        raise FairyError("stale", "Semantic review must bind the current snapshot")
    if not review_is_grounded(state, review, state.checker_contracts):
        raise FairyError("invalid", "Review must match its recorded check invocation and observation")
    replaced = {ref_key(identity) for item in state.reviews for identity in item["replaces"]}
    for identity in review["replaces"]:
        previous = next((item for item in state.reviews if item["id"] == identity), None)
        if (
            previous is None
            or previous["criterion"] != review["criterion"]
            or previous["verdict"] == "pass"
            or ref_key(identity) in replaced
        ):
            raise FairyError("conflict", "Review replacement has no matching unresolved failure")


def admit_question(state: TaskView) -> None:
    require_open(state)
    if state.question is not None:
        raise FairyError("limit", "A question is already pending; forward its answer before asking another")


def admit_close(state: TaskView, outcome: str) -> None:
    require_open(state)
    if outcome not in {"complete", "partial", "failed", "cancelled"}:
        raise FairyError("invalid", "Unknown outcome")
    if outcome == "complete" and not state.complete():
        raise FairyError("not_ready", "Required checks, answers or execution results remain unresolved")
    if outcome == "partial" and not state.snapshot:
        raise FairyError("not_ready", "Partial delivery requires a snapshot")
