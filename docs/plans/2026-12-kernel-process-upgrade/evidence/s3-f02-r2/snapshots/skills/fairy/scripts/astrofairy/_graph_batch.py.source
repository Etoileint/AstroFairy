from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from astrofairy._errors import FairyError
from astrofairy._graph import Owner, model_identity, parse_commit

if TYPE_CHECKING:
    from collections.abc import Iterable

    from astrofairy._graph import Commit, GraphHistory


class GraphBatch:
    """Private construction of one atomic commit; never a fact writer or public graph API."""

    def __init__(
        self,
        history: GraphHistory,
        *,
        writes: Iterable[Owner] = (),
        reads: Iterable[Owner] = (),
    ) -> None:
        self.history = history
        self.records: list[dict[str, Any]] = []
        self.relations: list[dict[str, Any]] = []
        self.heads: list[dict[str, Any]] = []
        self._records: dict[str, dict[str, Any]] = {}
        self._writes = set(writes)
        self._reads = set(reads)
        self._nonce = uuid.uuid4().hex

    def write(self, owner: Owner) -> None:
        self._writes.add(owner)

    def read(self, owner: Owner) -> None:
        self._reads.add(owner)

    def add(self, owner: Owner, key: str, kind: str, value: dict[str, Any]) -> dict[str, str]:
        if owner not in self._writes:
            raise FairyError("forbidden", "A record requires an explicitly declared write participant")
        if key in self._records:
            raise FairyError("invalid_contract", "Commit record keys must be unique across participants")
        record = {"key": key, "owner": owner.value(), "kind": kind, "format": 1, "value": value}
        self.records.append(record)
        self._records[key] = record
        return {"local": key}

    def link(
        self,
        anchor: dict[str, Any],
        role: str,
        target: dict[str, Any],
        *,
        source: dict[str, Any] | None = None,
    ) -> None:
        record = self._records.get(anchor.get("local", ""))
        if record is None:
            raise FairyError("invalid_contract", "A relation requires its new record anchor in this batch")
        self.relations.append(
            {
                "key": "edge-" + str(len(self.relations)),
                "kind": record["kind"] + "." + role,
                "format": 1,
                "anchor": anchor,
                "source": anchor if source is None else source,
                "target": target,
                "value": {},
            }
        )

    def select(
        self,
        owner: Owner,
        slot: str,
        target: dict[str, Any] | None,
        *,
        basis: list[dict[str, Any]],
    ) -> None:
        if owner not in self._writes:
            raise FairyError("forbidden", "A semantic head requires an explicitly declared write participant")
        self.heads.append(
            {
                "owner": owner.value(),
                "slot": slot,
                "expected": self.history.semantic_heads(owner.value()).get(slot),
                "next": target,
                "basis": basis,
            }
        )

    def seal(self) -> Commit:
        footprints = []
        for owner in self._writes | self._reads:
            head = self.history.head(owner.value())
            footprint: dict[str, Any] = {
                "owner": owner.value(),
                "access": "write" if owner in self._writes else "read",
                "expected_head": head,
            }
            if owner in self._writes:
                footprint["next_seq"] = 1 if head is None else head["seq"] + 1
            footprints.append(footprint)
        return parse_commit(
            {
                "format": 1,
                "model": model_identity(),
                "store": self.history.store_id,
                "nonce": self._nonce,
                "footprints": footprints,
                "records": self.records,
                "relations": self.relations,
                "heads": self.heads,
            }
        )
