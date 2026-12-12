from __future__ import annotations

import sqlite3
from contextlib import AbstractContextManager
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from astrofairy._capabilities import Capability, builtins
from astrofairy._contracts import (
    CAPABILITY_NAME,
    MODEL_CAPABILITY,
    ResourcePolicy,
    canonical,
    command_value,
    digest,
    object_value,
    parse_json,
    task_spec_value,
    text_value,
)
from astrofairy._delivery import deliver as deliver_bag
from astrofairy._errors import FairyError, _CoreError
from astrofairy._graph import GraphRead
from astrofairy._kernel import (
    TaskView,
    require_sequence,
)
from astrofairy._library import Library
from astrofairy._limits import LIMITS
from astrofairy._store import Store
from astrofairy._task_commands import TaskCommands
from astrofairy._task_delivery import TaskDelivery
from astrofairy._task_learning import TaskLearning
from astrofairy._task_presentation import TaskPresentation
from astrofairy._task_work import TaskWork

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from astrofairy._sharing import SharingHost


class Workshop(AbstractContextManager["Workshop"]):
    def __init__(
        self,
        home: Path,
        capabilities: dict[str, Capability] | None = None,
        search: Any = None,
        *,
        sharing_host: SharingHost | None = None,
    ) -> None:
        self._capabilities: dict[str, Capability] = {}
        for name, capability in (builtins() if capabilities is None else capabilities).items():
            self.register(name, capability)
        self.store = Store(home)
        self.library = Library(self.store, search, sharing_host=sharing_host)
        self._commands = TaskCommands(self.store)
        self._work = TaskWork(self.store, self._capabilities, search=search)
        self._deliveries = TaskDelivery(self._work)
        self._learning = TaskLearning(self.store, self._work)
        self._presentation = TaskPresentation(self.store.home, self._capabilities)

    def state(self, task: str) -> TaskView:
        return self._work.read(task)

    def _historical_state(self, task: str) -> TaskView:
        with GraphRead.open(self.store.home, task=task) as reader:
            return reader.task_view()

    def start(
        self,
        request: str,
        *,
        spec: dict[str, Any] | None = None,
        resources: ResourcePolicy | None = None,
        effects: list[str] | None = None,
        inputs: list[Path] | None = None,
    ) -> str:
        normalized = task_spec_value(request, spec, resources, effects)

        def capture() -> list[dict[str, Any]]:
            captured = []
            sizes: dict[str, int] = {}
            for path in inputs or []:
                ref, size = self.store.put_file(path, limit=LIMITS.content_bytes)
                sizes[ref] = size
                if sum(sizes.values()) > LIMITS.task_capture_bytes:
                    raise FairyError("limit", "Initial inputs exceed the task aggregate capture budget")
                captured.append({"ref": ref, "bytes": size})
            return captured

        task = self._commands.start(normalized, [], capture=capture)
        try:
            (self.store.home / "workspaces" / task).mkdir(parents=True, exist_ok=False, mode=0o700)
        except OSError as exc:
            raise _CoreError(
                "storage_failed",
                "Task facts committed but its workspace could not be prepared",
                details={"task": task, "committed": True, "stage": "post_commit"},
                controls={"task": task, "committed": True, "recovery": {"command": "next " + task}},
            ) from exc
        return task

    def invoke(
        self,
        task: str,
        capability: str,
        parameters: dict[str, Any],
        *,
        expected_context: dict[str, Any] | None = None,
        expected_seq: int | None = None,
        intent_refs: list[dict[str, Any]] | None = None,
        responds_to: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        command: dict[str, Any] = {"op": "invoke", "capability": capability, "parameters": parameters}
        command.update(
            {
                key: value
                for key, value in (
                    ("expected_context", expected_context),
                    ("expected_seq", expected_seq),
                    ("intent_refs", intent_refs),
                    ("responds_to", responds_to),
                )
                if value is not None
            }
        )
        result = self._work.invoke(task, command_value(command))
        result["delivery"] = self._export_after_commit(task, operation="invoke", committed_seq=result["seq"])
        return result

    def check(
        self,
        task: str,
        criterion: str | None = None,
        *,
        expected_context: dict[str, Any],
        expected_seq: int | None = None,
    ) -> dict[str, Any]:
        command: dict[str, Any] = {"op": "check", "expected_context": expected_context}
        if criterion is not None:
            command["criterion"] = criterion
        if expected_seq is not None:
            command["expected_seq"] = expected_seq
        return self._work.check(task, command)

    def prepare_delivery(
        self, task: str, plan: Any, *, expected_context: dict[str, Any], expected_seq: int | None = None
    ) -> dict[str, Any]:
        return self._deliveries.prepare(
            task, plan, expected_context=expected_context, expected_seq=expected_seq
        )

    def submit(self, task: str, value: dict[str, Any]) -> dict[str, Any]:
        command = command_value(value)
        operation = command["op"]
        if operation in {"request", "report", "invoke", "check", "publish", "review"}:
            handler = {
                "request": self._work.request,
                "report": self._work.report,
                "invoke": self._work.invoke,
                "check": self._work.check,
                "publish": self._work.publish,
                "review": self._work.review,
            }[operation]
            result = handler(task, command)
        elif operation == "learn":
            result = self._learning.learn(task, command)
        else:
            result = self._commands.apply(task, command)
        if operation in {"close", "report", "feedback", "invoke", "learn"}:
            result["delivery"] = self._export_after_commit(
                task, operation=operation, committed_seq=result["seq"]
            )
        return result

    def todos(self) -> list[dict[str, Any]]:
        return self._learning.todos()

    def validation_task(self, ref: str) -> str:
        return self._learning.validation_task(ref)

    @property
    def capabilities(self) -> Mapping[str, Capability]:
        return MappingProxyType(self._capabilities)

    def register(self, name: str, capability: Capability, *, replace: bool = False) -> None:
        if (
            not isinstance(name, str)
            or not CAPABILITY_NAME.fullmatch(name)
            or name == MODEL_CAPABILITY
            or not isinstance(capability, Capability)
        ):
            raise FairyError("invalid_contract", "Invalid capability name or definition")
        if name in self._capabilities and not replace:
            raise FairyError("conflict", "Capability already registered; replacement must be explicit")
        capability.definition(name)
        self._capabilities[name] = capability

    def __exit__(self, *_: object) -> None:
        self.store.close()

    def _checker_contracts(self) -> dict[str, str]:
        return {
            name: digest(canonical(self._capabilities[name].definition(name)))
            for name in ("content.check", "snapshot.check")
            if name in self._capabilities
        }

    def _export_after_commit(self, task: str, *, operation: str, committed_seq: int) -> dict[str, Any]:
        selected: int | None = None
        try:
            state = self._historical_state(task)
            selected = state.seq
            if state.outcome is None:
                return {"state": "not_applicable", "task": task, "seq": None}
            inspection = self._presentation.inspect(state)
            result = deliver_bag(self.store.home, state, self.store, inspection)
            return {**result, "operation": operation, "committed_seq": committed_seq}
        except (FairyError, OSError, sqlite3.Error) as exc:
            if isinstance(exc, FairyError):
                diagnostic = exc.as_dict()
            elif isinstance(exc, sqlite3.Error):
                diagnostic = {
                    "error": "storage_failed",
                    "message": "Delivery export failed; recorded state is preserved",
                    "sqlite_code": getattr(exc, "sqlite_errorcode", None),
                    "sqlite_name": getattr(exc, "sqlite_errorname", None),
                }
            else:
                diagnostic = {
                    "error": "storage_failed",
                    "message": "Delivery export failed; recorded state is preserved",
                }
            target = None if selected is None else str(self.store.home / "deliveries" / task / str(selected))
            return {
                "state": "failed",
                "task": task,
                "operation": operation,
                "committed": True,
                "committed_seq": committed_seq,
                "selection": "unknown" if selected is None else "selected",
                "selected_seq": selected,
                "target": target,
                "error": diagnostic,
                "recovery": {"command": f"deliver {task}", "repeats_effect": False},
            }

    def identity(self, task: str | None = None) -> dict[str, Any]:
        return identity(self.store.home, task=task)

    def governance(self, scope: str | None = None) -> dict[str, Any]:
        return {"scope": scope, "assets": self.library.governance(scope)}

    def inspect_contract(self, task: str, ref: str) -> dict[str, Any]:
        state = self.state(task)
        if not any(
            call["capability"] != MODEL_CAPABILITY
            and (call["contract_ref"] == ref or (call.get("reconciler") or {}).get("contract_ref") == ref)
            for call in state.calls.values()
        ):
            raise FairyError("permission", "Definition is not recorded for this task")
        definition = object_value(parse_json(self.store.get(ref).decode("utf-8")))
        return {"task": task, "seq": state.seq, "contract_ref": ref, "definition": definition}

    def deliver(self, task: str, *, expected_seq: int | None = None, repair: bool = False) -> dict[str, Any]:
        return self._delivery(task, expected_seq=expected_seq, repair=repair)

    def _delivery(
        self, task: str, *, expected_seq: int | None = None, repair: bool = False
    ) -> dict[str, Any]:
        state = self._historical_state(task)
        require_sequence(state, expected_seq)
        return deliver_bag(
            self.store.home, state, self.store, self._presentation.inspect(state), repair=repair
        )

    def learning_task(self, task: str, expected_seq: int | None = None) -> str:
        command: dict[str, Any] = {"op": "learn", "decision": "maintain"}
        if expected_seq is not None:
            command["expected_seq"] = expected_seq
        return text_value(self.submit(task, command)["learning_task"], "learning task")

    def catalog(
        self, query: str = "", limit: int = LIMITS.catalog_default_limit, cursor: str | None = None
    ) -> dict[str, Any]:
        return self._presentation.catalog(query, limit, cursor)

    def describe(self, name: str) -> dict[str, Any]:
        return self._presentation.describe(name)

    def next(self, task: str) -> dict[str, Any]:
        return self._presentation.next(self.state(task))

    def inspect(self, task: str, *, history: bool = False) -> dict[str, Any]:
        return self._presentation.inspect(self.state(task), history=history)


def identity(home: Path, *, task: str | None = None) -> dict[str, Any]:
    with GraphRead.open_library(home) as reader:
        library = reader.library_view()
        controls = library.controls()
        experience = [
            {
                "package": package,
                "source": library.record(package["ref"])["ref"],
                "selection": library.metadata(package["ref"]),
            }
            for package in library.governance(None, None)
        ]
    result: dict[str, Any] = {
        "definition": {
            "source": "installed skill and registered capability definitions",
            "role": "Task organization, recorded evidence, reusable assets and delivery",
            "capabilities": sorted(builtins()),
        },
        "adopted_experience": experience,
        "user_controls": controls,
        "limits": "Asset and user-source views; no access to host memory, psychology or other devices",
    }
    if task is not None:
        with GraphRead.open(home, task=task) as reader:
            state = reader.task_view()
            facts = state.facts
            activations = []
            for reference in facts.targets(state.created, "applied_activation"):
                record = facts.record(reference, "asset.activation")
                activations.append(
                    {
                        "ref": reference,
                        "value": record["value"],
                        "source": facts.targets(reference, "based_on"),
                    }
                )
            result["task"] = {
                "task": task,
                "created": state.created,
                "agreement": state.agreement,
                "confirmation_policy": state.confirmation_policy,
                "confirmation_epoch": state.confirmation_epoch,
                "fixed_assets": state.assets,
                "applied_activations": activations,
            }
    return result
