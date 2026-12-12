from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from astrofairy._contracts import canonical, content_ref, member_value, object_value, parse_json
from astrofairy._errors import FairyError
from astrofairy._task_input import verify_input

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from astrofairy._graph import Commit, GraphHistory
    from astrofairy._limits import Budget


@dataclass(frozen=True)
class CodecContext:
    read: Callable[[str], bytes]
    resolve: Callable[[dict[str, Any]], dict[str, Any]]
    home: Path
    history_at: Callable[[list[dict[str, Any]]], GraphHistory] | None
    commit_at: Callable[[str], Commit] | None
    budget: Budget | None = None
    deadline: float | None = None
    verified_sources: set[bytes] = field(default_factory=set, repr=False, compare=False)
    verified_library: set[bytes] = field(default_factory=set, repr=False, compare=False)
    verifying_library: set[bytes] = field(default_factory=set, repr=False, compare=False)


def _input(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    value = record["value"]
    raw = context.read(value["canonical_input_ref"])
    command = object_value(parse_json(raw.decode("utf-8")))
    if raw != canonical(command):
        raise FairyError("integrity_failure", "InputCodec requires canonical original command bytes")
    roles = {relation["kind"].removeprefix("input."): relation["target"] for relation in relations}
    verify_input(command, value, roles)


def _package(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    _library(record, relations, context)


def _source(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    from astrofairy._sources import verify_source  # noqa: PLC0415 - fixed domain codec needs verified task projection.

    verify_source(record, relations, context)


def _learning(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    from astrofairy._sources import verify_learning  # noqa: PLC0415 - fixed learning/source birth contract.

    verify_learning(record, relations, context)


def _library(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    from astrofairy._library_codec import verify_library  # noqa: PLC0415 - fixed domain codecs consume the shared read context.

    verify_library(record, relations, context)


_CODECS = {
    "input": _input,
    "task.created": _library,
    "call": _library,
    "asset.package": _package,
    "asset.validation": _library,
    "asset.quality": _library,
    "asset.choice": _library,
    "asset.activation": _library,
    "asset.disclosure": _library,
    "source.captured": _source,
    "learning.decision": _learning,
}


def codec_kinds() -> frozenset[str]:
    return frozenset(_CODECS)


def direct_blob_refs(record: dict[str, Any]) -> list[str]:
    from astrofairy._graph import _model  # noqa: PLC0415 - use the same cached trusted definitions as root verification.

    definition = _model()["kinds"]["records"][record["kind"]]
    roots = set()
    for path in definition["blob_fields"]:
        value: Any = record["value"]
        for part in path.split("."):
            value = value.get(part) if isinstance(value, dict) else None
        if value is not None:
            roots.add(content_ref(value))
    for name, schema in definition["value_schema"].get("properties", {}).items():
        if schema.get("$ref") == "#/$defs/Member" and name in record["value"]:
            roots.add(member_value(record["value"][name])["ref"])
    return sorted(roots)


def verify_record(record: dict[str, Any], relations: list[dict[str, Any]], context: CodecContext) -> None:
    codec = _CODECS.get(record["kind"])
    if codec is None:
        return
    try:
        codec(record, relations, context)
    except FairyError as exc:
        if exc.code in {"limit", "deadline", "storage_busy", "view_unavailable"}:
            raise
        raise FairyError("integrity_failure", "Record codec rejected authenticated content") from exc
    except UnicodeError as exc:
        raise FairyError("integrity_failure", "Record codec rejected authenticated content") from exc
