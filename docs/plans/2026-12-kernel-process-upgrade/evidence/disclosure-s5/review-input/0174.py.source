from __future__ import annotations

import re
from contextlib import suppress
from typing import TYPE_CHECKING, Any

from astrofairy import _documents
from astrofairy._contracts import canonical, integer
from astrofairy._errors import FairyError
from astrofairy._graph import RecordRef
from astrofairy._limits import LIMITS

if TYPE_CHECKING:
    from pathlib import Path

    from astrofairy._limits import Budget

_REF = re.compile(r"[a-f0-9]{64}\Z")
_TASK = re.compile(r"[a-f0-9]{32}\Z")
_IDENTITIES = {"task", "learning_task", "validation_task"}
_SCALARS = {
    "seq",
    "revision",
    "action",
    "status",
    "outcome",
    "committed",
    "committed_seq",
    "commit",
    "transaction",
    "partial",
    "budget_left",
    "execution_settled",
    "ready",
    "resource_warning",
    "provisional",
}
_PHASE_SCALARS = {
    "state",
    "task",
    "seq",
    "target",
    "committed",
    "committed_seq",
    "selected_seq",
    "commit",
    "transaction",
}


def _phase_control(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    summary = {
        key: item
        for key, item in value.items()
        if key in _PHASE_SCALARS
        and (
            type(item) in {int, bool, type(None)}
            or (isinstance(item, str) and len(item.encode("utf-8")) <= LIMITS.control_scalar_bytes)
        )
    }
    error = value.get("error")
    if isinstance(error, dict) and isinstance(error.get("error"), str):
        summary["error"] = error["error"]
    recovery = value.get("recovery")
    if (
        isinstance(recovery, dict)
        and isinstance(recovery.get("command"), str)
        and len(recovery["command"].encode("utf-8")) <= LIMITS.control_scalar_bytes
    ):
        summary["recovery"] = recovery["command"]
    return summary


def controls(value: dict[str, Any], task: str | None) -> dict[str, Any]:
    result: dict[str, Any] = {
        key: item
        for key, item in value.items()
        if key in _IDENTITIES and isinstance(item, str) and _TASK.fullmatch(item)
    }
    if task is not None and _TASK.fullmatch(task):
        result.setdefault("task", task)
    if value.get("call") is not None:
        with suppress(FairyError):
            result["call"] = RecordRef.parse(value["call"]).value()
    result.update(
        (key, item)
        for key, item in value.items()
        if key in _SCALARS
        and (
            type(item) in {int, bool, type(None)}
            or (isinstance(item, str) and len(item.encode("utf-8")) <= LIMITS.control_scalar_bytes)
        )
    )
    ref = value.get("ref")
    if isinstance(ref, str) and _REF.fullmatch(ref):
        result["ref"] = ref
    for key in ("delivery", "validation"):
        phase = _phase_control(value.get(key))
        if phase:
            result[key] = phase
    recovery = value.get("recovery")
    if (
        isinstance(recovery, dict)
        and isinstance(recovery.get("command"), str)
        and len(recovery["command"].encode("utf-8")) <= LIMITS.control_scalar_bytes
    ):
        result["recovery"] = {
            key: item
            for key, item in recovery.items()
            if key == "command" or (key in {"inspect_before_retry", "repropose"} and type(item) is bool)
        }
    return result


def encode_response(home: Path, value: dict[str, Any], *, task: str | None = None) -> bytes:
    encoded = canonical(value) + b"\n"
    if len(encoded) <= LIMITS.response_bytes:
        return encoded
    safe = controls(value, task)
    descriptor = _documents.freeze(home, value, task=safe.get("task"))
    summary: dict[str, Any] = {
        "deferred": True,
        **descriptor,
        "control": safe,
        "counts": {key: len(item) for key, item in value.items() if isinstance(item, list)},
        "read_via": "read DOCUMENT [--task TASK] --pointer /FIELD",
    }
    for key in ("pending", "execution_conflicts"):
        items = value.get(key)
        if isinstance(items, list) and items and isinstance(items[0], dict):
            candidate = items[0].get("id" if key == "pending" else "call")
            with suppress(FairyError):
                summary[key + "_first_call"] = RecordRef.parse(candidate).value()
    for key in ("snapshot", "publish_candidate"):
        item = value.get(key)
        if isinstance(item, dict) and isinstance(item.get("ref"), str) and _REF.fullmatch(item["ref"]):
            summary[key + "_ref"] = item["ref"]
    result = canonical(summary) + b"\n"
    if len(result) > LIMITS.response_bytes:
        raise FairyError("limit", "Document control envelope exceeds the response budget")
    return result


def read_document(
    home: Path,
    ref: str,
    *,
    task: str | None = None,
    pointer: str = "",
    offset: int = 0,
    limit: int = LIMITS.document_read_characters,
) -> dict[str, Any]:
    integer(offset, "document offset")
    integer(limit, "document fragment limit", 1)
    if limit > LIMITS.document_read_characters:
        raise FairyError("limit", "Document fragment limit exceeds the context budget")
    try:
        return _read_document_fragment(home, ref, task=task, pointer=pointer, offset=offset, limit=limit)
    except FairyError as denied:
        if denied.code != "permission" or task is None:
            raise
        from astrofairy._graph import GraphRead  # noqa: PLC0415 - cross-task access only through fixed typed sources.

        try:
            with GraphRead.open(home, task=task) as reader:
                view = reader.task_view()
        except FairyError as unavailable:
            if unavailable.code in {"not_found", "missing"}:
                raise denied from unavailable
            raise
        owners = {source["source"] for source in view.captured_sources if source["document"] == ref}
        if len(owners) != 1:
            raise
        return _read_document_fragment(
            home, ref, task=owners.pop(), pointer=pointer, offset=offset, limit=limit
        )


def _read_document_fragment(
    home: Path,
    ref: str,
    *,
    task: str | None = None,
    pointer: str = "",
    offset: int = 0,
    limit: int = LIMITS.document_read_characters,
    deadline: float | None = None,
    budget: Budget | None = None,
) -> dict[str, Any]:
    with _documents.select(home, ref, task=task, pointer=pointer, deadline=deadline, budget=budget) as (
        node,
        metadata,
    ):
        if offset > node.characters:
            raise FairyError("invalid", "Document offset exceeds the selected value")
        text = node.archive.fragment(node, offset, min(limit, node.characters - offset))
        result = {**metadata, "offset": offset}
        low, high = 0, len(text)
        while low < high:
            count = (low + high + 1) // 2
            result.update(
                text=text[:count],
                next_offset=offset + count if offset + count < node.characters else None,
            )
            if len(canonical(result)) + 1 <= LIMITS.response_bytes:
                low = count
            else:
                high = count - 1
        if low == 0 and offset < node.characters:
            raise FairyError("limit", "Document metadata leaves no fragment capacity")
        result.update(text=text[:low], next_offset=offset + low if offset + low < node.characters else None)
        return result
