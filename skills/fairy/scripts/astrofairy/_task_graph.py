from __future__ import annotations

from copy import deepcopy
from typing import TYPE_CHECKING, Any, Literal, overload

from astrofairy._contracts import canonical, object_value
from astrofairy._errors import FairyError
from astrofairy._graph import Owner
from astrofairy._graph_batch import GraphBatch

if TYPE_CHECKING:
    from astrofairy._graph import Commit, GraphHistory


def ref_key(reference: dict[str, Any]) -> str:
    return canonical(reference).decode("utf-8")


class TaskFacts:
    """One verified task cut and typed birth relations, never a separate fact store."""

    def __init__(self, history: GraphHistory, task: str) -> None:
        self.history = history
        self.owner = Owner("task", task)
        self.head = history.head(self.owner.value())
        self.heads = history.semantic_heads(self.owner.value())
        self._records = {ref_key(item["ref"]): item for item in history.records()}
        sequence = history.sequences(self.owner.value())
        self.records = sorted(
            (item for item in self._records.values() if item["owner"] == self.owner.value()),
            key=lambda item: (sequence[item["ref"]["commit"]], item["key"]),
        )
        self.sequences = sequence

    def _charge(self, count: int = 1) -> None:
        self.history.consume(count)

    def record(self, reference: dict[str, Any], kind: str | None = None) -> dict[str, Any]:
        self._charge()
        item = self._records.get(ref_key(reference))
        if item is None or (kind is not None and item["kind"] != kind):
            raise FairyError("integrity_failure", "Task relation does not name the required fact")
        return deepcopy(item)

    def own(self, reference: dict[str, Any], kind: str | None = None) -> dict[str, Any]:
        item = self.record(reference, kind)
        if item["owner"] != self.owner.value():
            raise FairyError("permission", "Reference does not belong to this task")
        return item

    def of_kind(self, kind: str) -> list[dict[str, Any]]:
        self._charge(len(self.records))
        return [deepcopy(item) for item in self.records if item["kind"] == kind]

    def relations(self, reference: dict[str, Any], role: str) -> list[dict[str, Any]]:
        item = self.record(reference)
        return self.history.relations(anchor=reference, kind=item["kind"] + "." + role)

    def targets(self, reference: dict[str, Any], role: str) -> list[dict[str, Any]]:
        return [item["target"] for item in self.relations(reference, role)]

    @overload
    def one(
        self, reference: dict[str, Any], role: str, *, optional: Literal[False] = False
    ) -> dict[str, Any]: ...

    @overload
    def one(
        self, reference: dict[str, Any], role: str, *, optional: Literal[True]
    ) -> dict[str, Any] | None: ...

    def one(self, reference: dict[str, Any], role: str, *, optional: bool = False) -> dict[str, Any] | None:
        targets = self.targets(reference, role)
        if len(targets) == 1:
            return targets[0]
        if not targets and optional:
            return None
        raise FairyError("integrity_failure", "Required task relation has invalid cardinality")

    def value(self, reference: dict[str, Any], kind: str | None = None) -> dict[str, Any]:
        return object_value(self.record(reference, kind)["value"])


class TaskBatch:
    """Task-scoped names over the shared atomic commit constructor."""

    def __init__(
        self,
        history: GraphHistory,
        task: str,
        *,
        reads: tuple[Owner, ...] = (),
        shared: GraphBatch | None = None,
        prefix: str = "",
    ) -> None:
        self.facts = TaskFacts(history, task)
        self._shared = shared if shared is not None else GraphBatch(history)
        if self._shared.history is not history:
            raise FairyError(
                "invalid_contract", "A shared batch must use the same verified admission history"
            )
        self._shared.write(self.facts.owner)
        for owner in reads:
            self._shared.read(owner)
        self._prefix = prefix
        self.records = self._shared.records
        self.relations = self._shared.relations
        self.heads = self._shared.heads

    def add(self, key: str, kind: str, value: dict[str, Any]) -> dict[str, str]:
        return self._shared.add(self.facts.owner, self._prefix + key, kind, value)

    def link(
        self,
        anchor: dict[str, Any],
        role: str,
        target: dict[str, Any],
        *,
        source: dict[str, Any] | None = None,
    ) -> None:
        self._shared.link(anchor, role, target, source=source)

    def select(self, slot: str, target: dict[str, Any] | None, *, basis: list[dict[str, Any]]) -> None:
        self._shared.select(self.facts.owner, "task." + slot, target, basis=basis)

    def seal(self) -> Commit:
        return self._shared.seal()
