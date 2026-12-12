from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from astrofairy._contracts import canonical, member_value, snapshot_value, task_spec_value
from astrofairy._errors import FairyError, _CoreError
from astrofairy._graph import CommitAuthority, Owner, RecordRef, expand_reference
from astrofairy._graph_batch import GraphBatch
from astrofairy._kernel import TaskView, require_sequence
from astrofairy._library_policy import LibraryView, validation_criteria
from astrofairy._package_codec import local_references
from astrofairy._sources import capture_source
from astrofairy._task_commands import task_record
from astrofairy._task_graph import TaskBatch

if TYPE_CHECKING:
    from astrofairy._graph import Commit, GraphHistory
    from astrofairy._store import Store
    from astrofairy._task_work import TaskWork


def _libraries() -> tuple[Owner, Owner]:
    return Owner("library", "personal"), Owner("library", "team")


def learning_spec() -> dict[str, Any]:
    return task_spec_value(
        "Learn from actual task performance",
        {
            "goal": (
                "Extract grounded successes, failures and corrections; "
                "revise reusable knowledge only when useful"
            ),
            "criteria": [
                {
                    "id": "grounded",
                    "description": (
                        "Every proposed improvement has observed evidence, applicability "
                        "and a concrete destination; no change is acceptable"
                    ),
                    "checker": "semantic",
                    "scope": "collection",
                },
                {
                    "id": "usable",
                    "description": "Maintenance result is nonempty",
                    "checker": "nonempty",
                    "scope": "collection",
                },
            ],
        },
        effects=["read", "reason"],
    )


class TaskLearning:
    def __init__(self, store: Store, work: TaskWork) -> None:
        self.store, self.work = store, work

    def _workspace(self, child: str, commit: Commit, *, source: str | None = None) -> None:
        try:
            parent = self.store.home / "workspaces"
            parent.mkdir(mode=0o700, exist_ok=True)
            (parent / child).mkdir(mode=0o700, exist_ok=False)
        except OSError as exc:
            raise _CoreError(
                "storage_failed",
                "Child facts committed but its workspace could not be prepared",
                details={
                    "committed": True,
                    "commit": commit.digest,
                    "task": child,
                    "source": source,
                    "stage": "post_commit",
                    "repeats_effect": False,
                },
                controls={
                    "task": source or child,
                    "learning_task" if source is not None else "validation_task": child,
                    "committed": True,
                    "commit": commit.digest,
                    "recovery": {"command": "next " + child, "inspect_before_retry": True},
                },
            ) from exc

    def learn(self, task: str, command: dict[str, Any]) -> dict[str, Any]:
        owner = Owner("task", task)
        decision = command.get("decision", "maintain")
        child = uuid.uuid4().hex if decision == "maintain" else None
        child_owner = None if child is None else Owner("task", child)
        writes = frozenset({owner} if child_owner is None else {owner, child_owner})
        reads = frozenset(_libraries() if child is not None else ())
        result: dict[str, Any] = {"task": task, "decision": decision}
        known_seq: int | None = None

        def build(history: GraphHistory) -> Commit:
            nonlocal known_seq
            source_owner = owner.value()
            head = history.head(source_owner)
            fixed = history.close([{"owner": source_owner, "head": head}], history.budget)
            historical = TaskView.from_history(fixed, task, self.store.get)
            known_seq = historical.seq
            require_sequence(historical, command.get("expected_seq"))
            if historical.outcome is None:
                raise FairyError("not_ready", "Learning decisions follow delivery")
            shared = GraphBatch(history, writes=writes, reads=reads)
            source_batch = TaskBatch(history, task, shared=shared, prefix="source-")
            record = source_batch.add(
                "learning",
                "learning.decision",
                {
                    "decision": decision,
                    "note": command.get("note", ""),
                    "basis": command.get("basis", "Host decision after delivery"),
                },
            )
            if child is not None and child_owner is not None:
                if history.head(child_owner.value()) is not None:
                    raise FairyError("conflict", "Child identity already belongs to a task")
                if LibraryView(history, self.store.get).governance(None, None):
                    raise FairyError(
                        "not_ready", "Maintenance selection requires integrated Library governance"
                    )
                current = self.work.view(fixed, task)
                assessment = {
                    "checker_contracts": current.checker_contracts,
                    "issues": current.issues(),
                    "unresolved_failures": current.unresolved_failures(),
                    "acceptance_complete": current.complete(),
                }
                captured, locator = capture_source(self.store.home, historical, assessment)
                encoded = canonical(locator)
                locator_ref = self.store.put(encoded)
                batch = TaskBatch(history, child, shared=shared, prefix="child-")
                capture = batch.add("source", "source.captured", captured)
                batch.link(capture, "captured_from", historical.created)
                created = task_record(
                    batch,
                    learning_spec(),
                    [{"ref": locator_ref, "bytes": len(encoded)}],
                    read=self.store.get,
                    force_require=True,
                )
                batch.link(created, "captured_source", capture)
                source_batch.link(record, "captured_from", capture)
                source_batch.link(record, "creates", created)
                result.update(learning_task=child, source=capture)
            result["record"] = record
            return shared.seal()

        try:
            commit = self.store.commit(
                build,
                authority=CommitAuthority(frozenset({"learn", "start", "capture"}), reads, writes),
            )
        except FairyError as exc:
            details = dict(exc.details or {})
            details.setdefault("committed", False)
            details.update(task=task, operation="learn", stage="admission", seq=known_seq)
            if child is not None:
                details["learning_task"] = child
            recovery = dict(exc.controls) if isinstance(exc, _CoreError) else {}
            recovery.update(task=task, seq=known_seq)
            if child is not None:
                recovery["learning_task"] = child
            recovery["recovery"] = {"command": "inspect " + task + " --history", "inspect_before_retry": True}
            raise _CoreError(exc.code, exc.message, details=details, controls=recovery) from exc
        result["seq"] = next(
            f["next_seq"] for f in commit.value()["footprints"] if f["owner"] == owner.value()
        )
        result["commit"] = commit.digest
        for field in ("record", "source"):
            if field in result:
                result[field] = expand_reference(result[field], self.store.store_id, commit.digest)
        if child is not None:
            self._workspace(child, commit, source=task)
        return result

    def validation_task(self, ref: str) -> str:
        initial = LibraryView(self.store.graph(), self.store.get).get(ref)
        citations = local_references(initial)
        child = uuid.uuid4().hex
        owner = Owner("task", child)

        def build(history: GraphHistory) -> Commit:
            if history.head(owner.value()) is not None:
                raise FairyError("conflict", "Validation identity already belongs to a task")
            library = LibraryView(history, self.store.get)
            package = library.get(ref)
            library.status(ref)
            spec = task_spec_value(
                "Validate a reusable workshop asset",
                {
                    "goal": "Check applicability, usefulness and dependencies of " + package["name"],
                    "criteria": validation_criteria(ref),
                    "required_roles": ["candidate"],
                },
                effects=["read", "reason"],
            )
            size = self.store.length(ref)
            batch = TaskBatch(history, child, reads=_libraries())
            created = task_record(
                batch, spec, [{"ref": ref, "bytes": size}], read=self.store.get, force_require=True
            )
            batch.link(created, "applied_asset", library.record(ref)["ref"])
            for cited in citations:
                captured = history.record(cited)
                if captured["kind"] == "source.captured":
                    batch.link(created, "captured_source", cited)
            member = member_value(
                {
                    "ref": ref,
                    "path": "candidate.json",
                    "bytes": size,
                    "media_type": "application/json",
                    "role": "candidate",
                }
            )
            content = next(
                item for item in batch.records if item["kind"] == "content" and item["value"]["ref"] == ref
            )
            target = batch.add("candidate", "member", member)
            batch.link(target, "content", {"local": content["key"]})
            snapshot = snapshot_value([member])
            self.store.put(canonical({"format": 1, "members": snapshot["members"]}))
            published = batch.add("snapshot", "snapshot", {"format": 1, "ref": snapshot["ref"]})
            batch.link(published, "has_member", target)
            batch.select("snapshot", published, basis=[published])
            return batch.seal()

        commit: Commit | None = None
        try:
            commit = self.store.commit(
                build,
                authority=CommitAuthority(
                    frozenset({"start", "capture", "publish", "validation"}),
                    frozenset(_libraries()),
                    frozenset({owner}),
                    records=frozenset(RecordRef.parse(cited) for cited in citations),
                ),
            )
            self._workspace(child, commit)
        except FairyError as exc:
            details = dict(exc.details or {})
            if commit is not None:
                details.update(committed=True, commit=commit.digest)
            else:
                details.setdefault("committed", False)
            details.setdefault("task", child)
            details.setdefault("operation", "validation_task")
            details.setdefault("stage", "admission" if commit is None else "post_commit")
            recovery: dict[str, Any] = (
                dict(exc.controls) if isinstance(exc, _CoreError) else {"committed": False}
            )
            recovery.update(task=child, validation_task=child)
            if commit is not None:
                recovery.update(committed=True, commit=commit.digest)
            recovery["recovery"] = {
                "command": ("assets validate " + ref) if recovery["committed"] is False else "next " + child,
                "inspect_before_retry": recovery["committed"] is not False,
            }
            raise _CoreError(exc.code, exc.message, details=details, controls=recovery) from exc
        except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
            raise _CoreError(
                "operation_failed",
                "Validation task preparation failed; inspect recorded state before retrying",
                details={
                    "task": child,
                    "operation": "validation_task",
                    "stage": "admission" if commit is None else "post_commit",
                    "committed": "unknown" if commit is None else True,
                    **({"commit": commit.digest} if commit is not None else {}),
                },
                controls={
                    "task": child,
                    "validation_task": child,
                    "committed": "unknown" if commit is None else True,
                    **({"commit": commit.digest} if commit is not None else {}),
                    "recovery": {"command": "next " + child, "inspect_before_retry": True},
                },
            ) from exc
        return child

    def todos(self) -> list[dict[str, Any]]:
        history = self.store.graph()
        tasks = {
            record["owner"]["id"] for record in history.records() if record["kind"] == "learning.decision"
        }
        result = []
        for task in sorted(tasks):
            view = TaskView.from_history(history, task, self.store.get)
            latest = view.learning_decisions[-1]
            if latest["decision"] == "defer":
                result.append(
                    {"task": task, **{key: latest[key] for key in ("seq", "decision", "note", "basis")}}
                )
        return result
