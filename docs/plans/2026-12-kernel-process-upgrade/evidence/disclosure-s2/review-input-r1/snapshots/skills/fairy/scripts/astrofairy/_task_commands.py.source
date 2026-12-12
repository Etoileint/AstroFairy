from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from astrofairy._contracts import canonical, criteria_value, task_spec_value
from astrofairy._errors import FairyError, _CoreError
from astrofairy._graph import CommitAuthority, Owner, expand_reference, validate_command
from astrofairy._kernel import TaskView, admit_close, require_open, require_sequence
from astrofairy._library_policy import LibraryView
from astrofairy._task_graph import TaskBatch, TaskFacts, ref_key
from astrofairy._task_input import input_roles, input_value

if TYPE_CHECKING:
    from collections.abc import Callable

    from astrofairy._graph import Commit, GraphHistory
    from astrofairy._store import Store


def require_context(view: TaskView, expected: Any) -> None:
    require_open(view)
    if not view.work_ready():
        raise FairyError(
            "not_ready", "Work requires a refined agreement, applicable confirmed plan and no question"
        )
    if canonical(expected) != canonical(view.context):
        raise FairyError("stale", "Work context differs from the exact admitted agreement, plan or epoch")


def agreement_record(
    batch: TaskBatch,
    spec: dict[str, Any],
    *,
    previous: dict[str, Any] | None = None,
    basis: list[dict[str, Any]] | None = None,
    read: Callable[[str], bytes] | None = None,
) -> dict[str, Any]:
    value = {
        key: spec[key]
        for key in (
            "goal",
            "assumptions",
            "required_roles",
            "resources",
            "effects",
            "provisional",
            "governance_scope",
        )
    }
    reference = batch.add("agreement", "agreement", value)
    for index, criterion in enumerate(spec["criteria"]):
        target = batch.add("criterion-" + str(index), "criterion", criterion)
        batch.link(reference, "criterion", target)
    if previous is not None:
        batch.link(reference, "revises", previous)
    for basis_ref in basis or []:
        batch.link(reference, "based_on", basis_ref)
    previous_sources = (
        {}
        if previous is None
        else {
            batch.facts.value(ref, "asset.package")["package_ref"]: ref
            for ref in batch.facts.targets(previous, "governance")
        }
    )
    library = None
    for package in spec.get("governance", []):
        governance_ref = previous_sources.get(package)
        if governance_ref is None:
            if library is None:
                if read is None:
                    raise FairyError("not_ready", "New governance requires a trusted Library reader")
                library = LibraryView(batch.facts.history, read)
            if not library.selectable(package):
                raise FairyError("not_ready", "New governance requires a selectable adopted package")
            governance_ref = library.record(package)["ref"]
        batch.link(reference, "governance", governance_ref)
    batch.select("agreement", reference, basis=basis or [reference])
    return reference


def task_record(
    batch: TaskBatch,
    spec: dict[str, Any],
    inputs: list[dict[str, Any]],
    *,
    read: Callable[[str], bytes],
    force_require: bool = False,
) -> dict[str, Any]:
    library = LibraryView(batch.facts.history, read)
    selected = {ref: library.record(ref)["ref"] for ref in spec.get("governance", [])}
    for scope in spec.get("governance_scope", []):
        for package in library.governance(scope, "constraint"):
            selected[package["ref"]] = library.record(package["ref"])["ref"]
    spec = {**spec, "governance": sorted(selected)}
    policy = library.applied_policy()
    agreement = agreement_record(batch, spec, read=read)
    created = batch.add(
        "created",
        "task.created",
        {
            "request": spec["request"],
            "effects": spec["effects"],
            "resources": spec["resources"],
            "initial_policy": "require" if force_require else policy["policy"],
        },
    )
    batch.link(created, "initial_agreement", agreement)
    for source in policy["sources"]:
        selected[source["package"]["key"] + source["package"]["commit"]] = source["package"]
        batch.link(created, "applied_activation", source["activation"])
    for reference in sorted({canonical(ref): ref for ref in selected.values()}.values(), key=canonical):
        batch.link(created, "applied_asset", reference)
    for index, item in enumerate(inputs):
        target = batch.add("input-" + str(index), "content", {"ref": item["ref"], "bytes": item["bytes"]})
        batch.link(created, "input", target)
    batch.select("confirmation_policy", created, basis=[created])
    return created


class TaskCommands:
    def __init__(self, store: Store) -> None:
        self.store = store

    def start(
        self,
        spec: dict[str, Any],
        inputs: list[dict[str, Any]],
        *,
        capture: Callable[[], list[dict[str, Any]]] | None = None,
    ) -> str:
        task = uuid.uuid4().hex
        owner = Owner("task", task)
        libraries = (Owner("library", "personal"), Owner("library", "team"))

        def build(history: GraphHistory) -> Commit:
            if history.head(owner.value()) is not None:
                raise FairyError("conflict", "Task identity already belongs to a sealed stream")
            batch = TaskBatch(history, task, reads=libraries)
            task_record(batch, spec, inputs if capture is None else capture(), read=self.store.get)
            return batch.seal()

        try:
            self.store.commit(
                build,
                authority=CommitAuthority(
                    frozenset({"start", "capture"}), frozenset(libraries), frozenset({owner})
                ),
            )
        except FairyError as exc:
            recovery = dict(exc.controls) if isinstance(exc, _CoreError) else {}
            recovery.update(task=task, recovery={"command": "inspect " + task + " --history"})
            raise _CoreError(exc.code, exc.message, details=exc.details, controls=recovery) from exc
        return task

    def apply(self, task: str, incoming: dict[str, Any]) -> dict[str, Any]:
        command = validate_command(incoming)
        operation = command["op"]
        owner = Owner("task", task)
        writer = (
            "answer." + command["kind"]
            if operation == "answer"
            else "ask." + command["action"]
            if operation == "ask"
            else operation
        )
        result: dict[str, Any] = {}
        known_seq: int | None = None
        libraries = (Owner("library", "personal"), Owner("library", "team")) if operation == "revise" else ()

        def build(history: GraphHistory) -> Commit:
            nonlocal known_seq
            view = TaskView.from_history(history, task, self.store.get)
            known_seq = view.seq
            if operation == "answer":
                previous = view.canonical_inputs.get(command["message_id"])
                if previous is not None:
                    if canonical(previous["command"]) != canonical(command):
                        raise FairyError(
                            "conflict", "Message identity is already bound to different canonical input"
                        )
                    reference = previous["ref"]
                    if command["kind"] == "context":
                        effective = reference in TaskFacts(history, task).targets(view.agreement, "based_on")
                    elif command["decision"]["scope"] == "task":
                        effective = reference == view.confirmation_epoch
                    else:
                        effective = (
                            reference == TaskFacts(history, task).heads.get("task.confirmation_decision")
                            and view.confirmation_satisfied
                            and command["decision"]["target"]
                            == {
                                "agreement": view.agreement,
                                "plan": None if view.plan is None else view.plan["ref"],
                            }
                            and command["decision"]["expected_confirmation_epoch"] == view.confirmation_epoch
                        )
                    result.update(
                        record=reference,
                        duplicate=True,
                        current_seq=view.seq,
                        current_confirmation_satisfied=view.confirmation_satisfied,
                        original_effective=effective,
                    )
                    return history.commits()[previous["ref"]["commit"]]
            require_sequence(view, command.get("expected_seq"))
            if operation != "feedback":
                require_open(view)
            batch = TaskBatch(history, task, reads=libraries)
            if operation in {"plan", "plan.patch"}:
                reference = self._plan(batch, view, command)
            elif operation == "answer":
                reference = self._answer(batch, view, command)
            elif operation == "ask":
                reference = self._question(batch, view, command)
            elif operation == "revise":
                reference = self._revise(batch, view, command)
            elif operation == "feedback":
                reference = batch.add(
                    "feedback",
                    "feedback",
                    {"text": command["text"], "kind": command.get("kind", "observation")},
                )
            elif operation == "close":
                if command["outcome"] == "complete":
                    require_context(view, command.get("expected_context"))
                admit_close(view, command["outcome"])
                result["outcome"] = command["outcome"]
                reference = batch.add(
                    "outcome", "outcome", {"outcome": command["outcome"], "note": command.get("note", "")}
                )
                if view.snapshot is not None:
                    batch.link(reference, "snapshot", view.snapshot["record"])
                batch.select("outcome", reference, basis=[reference])
            else:
                raise FairyError("invalid", "Command is not a task control operation")
            result["record"] = reference
            return batch.seal()

        try:
            commit = self.store.commit(
                build,
                authority=CommitAuthority(frozenset({writer}), frozenset(libraries), frozenset({owner})),
            )
        except FairyError as exc:
            details = dict(exc.details or {})
            details.setdefault("committed", False)
            details.update(task=task, operation=operation, stage="admission", seq=known_seq)
            recovery = dict(exc.controls) if isinstance(exc, _CoreError) else {}
            recovery.update(task=task, seq=known_seq)
            raise _CoreError(exc.code, exc.message, details=details, controls=recovery) from exc
        reference = expand_reference(result.pop("record"), self.store.store_id, commit.digest)
        seq = next(
            item["next_seq"] for item in commit.value()["footprints"] if item["owner"] == owner.value()
        )
        return {"task": task, "seq": seq, "record": reference, "commit": commit.digest, **result}

    @staticmethod
    def _plan(batch: TaskBatch, view: TaskView, command: dict[str, Any]) -> dict[str, Any]:
        facts = batch.facts
        base = facts.heads.get("task.plan")
        if command["expected_agreement"] != view.agreement or command["base_plan"] != base:
            raise FairyError("stale", "Plan requires the exact current agreement and base plan")
        old: dict[str, dict[str, Any]] = {}
        if base is not None:
            old = {facts.value(ref, "intent")["key"]: ref for ref in facts.targets(base, "has_intent")}
        patch = command["op"] == "plan.patch"
        if patch and base is None:
            raise FairyError("invalid", "A partial plan change requires an existing base plan")
        members = dict(old) if patch else {}
        removed = command.get("remove", [])
        if any(key not in old for key in removed):
            raise FairyError("invalid", "Removed intent does not belong to the base plan")
        for key in removed:
            members.pop(key)
        supplied = command.get("upsert", []) if patch else command["intents"]
        seen = set()
        replacement_keys: dict[str, str] = {}
        old_by_ref = {ref_key(ref): key for key, ref in old.items()}
        for index, item in enumerate(supplied):
            if "store" in item:
                record = facts.own(item, "intent")
                key, reference = record["value"]["key"], item
            else:
                key = item["key"]
                prior = item.get("revises")
                if prior is not None:
                    prior_key = old_by_ref.get(ref_key(prior))
                    if prior_key is None or prior_key in replacement_keys or prior_key in removed:
                        raise FairyError(
                            "invalid", "Intent replacement must map one exact base member unambiguously"
                        )
                    if key in old and key != prior_key:
                        raise FairyError("invalid", "Replacement key collides with another base member")
                    replacement_keys[prior_key] = key
                    if patch and prior_key != key:
                        members.pop(prior_key)
                if key in old and prior is None:
                    raise FairyError(
                        "invalid", "Changed existing intent requires an explicit revises mapping"
                    )
                value = {name: item[name] for name in ("key", "intention", "reason") if name in item}
                reference = batch.add("intent-" + str(index), "intent", value)
                if prior is not None:
                    batch.link(reference, "revises", prior)
            if key in seen or key in removed:
                raise FairyError("invalid", "Plan contains duplicate or ambiguously removed intents")
            seen.add(key)
            members[key] = reference
        if "order" in command:
            order = command["order"]
        else:
            if base is None:
                raise FairyError("invalid", "Plan order inheritance requires a base plan")
            old_order = facts.value(base, "plan")["order"]
            order = [
                replacement_keys.get(key, key)
                for key in old_order
                if replacement_keys.get(key, key) in members
            ]
            order.extend(key for key in members if key not in order)
        dependencies = command.get("dependencies")
        if dependencies is None:
            if base is None:
                raise FairyError("invalid", "Dependency inheritance requires a base plan")
            by_ref = {ref_key(ref): replacement_keys.get(key, key) for key, ref in old.items()}
            dependencies = [
                {"after": by_ref[ref_key(edge["source"])], "before": by_ref[ref_key(edge["target"])]}
                for edge in facts.relations(base, "depends_on")
                if by_ref[ref_key(edge["source"])] in members and by_ref[ref_key(edge["target"])] in members
            ]
        if not members or set(order) != set(members) or len(order) != len(members):
            raise FairyError("invalid", "Plan order must cover each final member exactly once")
        reference = batch.add("plan", "plan", {"reason": command["reason"], "order": order})
        batch.link(reference, "agreement", view.agreement)
        if base is not None:
            batch.link(reference, "replaces", base)
        for member in members.values():
            batch.link(reference, "has_intent", member)
        for edge in dependencies:
            if edge["after"] not in members or edge["before"] not in members:
                raise FairyError("invalid", "Plan dependency endpoint is not a final member")
            batch.link(reference, "depends_on", members[edge["before"]], source=members[edge["after"]])
        for basis in command.get("basis", []):
            facts.own(basis)
            batch.link(reference, "based_on", basis)
        batch.select("plan", reference, basis=[view.agreement])
        return reference

    def _answer(self, batch: TaskBatch, view: TaskView, command: dict[str, Any]) -> dict[str, Any]:
        roles = input_roles(command)
        if command.get("reply_to") is not None:
            batch.facts.own(command["reply_to"], "question")
        decision = command.get("decision")
        if decision is not None:
            expected = {"agreement": view.agreement, "plan": None if view.plan is None else view.plan["ref"]}
            if decision["scope"] == "task":
                expected["task"] = view.created
            if (
                decision["target"] != expected
                or decision["expected_confirmation_epoch"] != view.confirmation_epoch
            ):
                raise FairyError(
                    "stale", "User decision must match the original target and confirmation epoch"
                )
            if decision["scope"] == "brief" and view.plan is None:
                raise FairyError("not_ready", "Brief confirmation needs a current applicable plan")
        content = self.store.put(canonical(command))
        reference = batch.add("input", "input", input_value(command, content))
        for role, target in roles.items():
            batch.facts.own(target)
            batch.link(reference, role, target)
        if view.question is not None and command.get("reply_to") == view.question["ref"]:
            batch.select("pending_question", None, basis=[reference])
        if command["kind"] == "context":
            spec = {**view.spec, "assumptions": [*view.spec["assumptions"], command["text"]]}
            agreement_record(batch, spec, previous=view.agreement, basis=[reference])
        if decision is not None:
            slot = "confirmation_policy" if decision["scope"] == "task" else "confirmation_decision"
            batch.select(slot, reference, basis=[reference])
        return reference

    @staticmethod
    def _question(batch: TaskBatch, view: TaskView, command: dict[str, Any]) -> dict[str, Any]:
        action = command["action"]
        current = None if view.question is None else view.question["ref"]
        if action == "open" and current is not None:
            raise FairyError("limit", "A question is already pending")
        if action != "open" and (current is None or command["target"] != current):
            raise FairyError("stale", "Question control requires the exact current question")
        question = None
        if action != "withdraw":
            question = batch.add(
                "question",
                "question",
                {
                    "question": command["question"],
                    "recommendation": command["recommendation"],
                    "options": command.get("options", []),
                },
            )
            for basis in command.get("basis", []):
                batch.facts.own(basis)
                batch.link(question, "based_on", basis)
        reference = question
        if action != "open":
            reference = batch.add(
                "question-control", "question.control", {"action": action, "reason": command["reason"]}
            )
            if current is None:
                raise FairyError("stale", "Question control requires a current question")
            batch.link(reference, "target", current)
            if question is not None:
                batch.link(reference, "replacement", question)
        if reference is None:
            raise FairyError("invalid", "Question command produced no declaration")
        batch.select("pending_question", question, basis=[reference])
        return reference

    def _revise(self, batch: TaskBatch, view: TaskView, command: dict[str, Any]) -> dict[str, Any]:
        if command["expected_agreement"] != view.agreement:
            raise FairyError("stale", "Revision requires the exact current agreement")
        criteria = criteria_value(command["criteria"])
        proposed = {item["id"]: item for item in criteria}
        protected = [
            item
            for item in view.spec["criteria"]
            if item["origin"] in {"user", "policy"} and proposed.get(item["id"]) != item
        ]
        if any(item["origin"] == "policy" for item in protected):
            raise FairyError("permission", "Runtime policy criteria cannot be weakened")
        basis = command.get("user_basis")
        if protected:
            record = batch.facts.own(basis, "input") if basis is not None else None
            if (
                record is None
                or record["value"]["kind"] != "context"
                or record["ref"]["commit"] != view.agreement["commit"]
                or basis not in batch.facts.targets(view.agreement, "based_on")
            ):
                raise FairyError(
                    "permission", "Changed user requirements need the current agreement's exact user context"
                )
        options = {
            key: command.get(key, view.spec.get(key))
            for key in ("goal", "assumptions", "required_roles", "governance", "governance_scope")
        }
        spec = task_spec_value("revision", {**options, "criteria": criteria})
        spec.update(resources=view.spec["resources"], effects=view.spec["effects"], provisional=False)
        library = LibraryView(batch.facts.history, self.store.get)
        governance = set(spec["governance"])
        for scope in command.get("governance_scope", []):
            governance.update(package["ref"] for package in library.governance(scope, "constraint"))
        spec["governance"] = sorted(governance)
        return agreement_record(
            batch, spec, previous=view.agreement, basis=[] if basis is None else [basis], read=self.store.get
        )
