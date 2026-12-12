from __future__ import annotations

import base64
import hashlib
import heapq
import hmac
import os
import re
import sqlite3
import time
import uuid
from collections import OrderedDict
from collections.abc import Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import UTC, datetime, timedelta
from functools import cache
from itertools import islice
from typing import TYPE_CHECKING, Any, Literal, Self, cast

from astrofairy._contracts import (
    CAPABILITY_NAME,
    NAME,
    ResourcePolicy,
    SchemaContract,
    canonical,
    content_ref,
    digest,
    media_type_value,
    object_value,
    parse_json,
    process_definitions,
    relative_path,
    snapshot_value,
)
from astrofairy._errors import FairyError
from astrofairy._limits import LIMITS, Budget

type _SchemaDispatch = tuple[str, dict[str | frozenset[str], tuple[int, dict[str, Any]]]]

_READ_DEADLINE: ContextVar[float | None] = ContextVar("process_read_deadline", default=None)
_READ_BUDGET: ContextVar[Budget | None] = ContextVar("process_read_budget", default=None)
_READ_COMMITS: ContextVar[_ReadCommits | None] = ContextVar("process_read_commits", default=None)


@contextmanager
def _read_operation() -> Iterator[tuple[Budget, float]]:
    budget = _READ_BUDGET.get()
    if budget is None:
        budget = Budget()
    deadline = _READ_DEADLINE.get()
    if deadline is None:
        deadline = time.monotonic() + LIMITS.read_deadline_seconds
    commits = _READ_COMMITS.get()
    outer = commits is None or commits.closed
    if commits is None or commits.closed:
        commits = _ReadCommits()
    budget_token = _READ_BUDGET.set(budget)
    deadline_token = _READ_DEADLINE.set(deadline)
    commits_token = _READ_COMMITS.set(commits)
    try:
        yield budget, deadline
    finally:
        _READ_COMMITS.reset(commits_token)
        if outer:
            commits.close()
        _READ_BUDGET.reset(budget_token)
        _READ_DEADLINE.reset(deadline_token)


def _operation_commits(budget: Budget) -> _ReadCommits | None:
    commits = _READ_COMMITS.get()
    if budget is _READ_BUDGET.get() and commits is not None and not commits.closed:
        return commits
    return None


if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path

    from jsonschema.exceptions import ValidationError
    from jsonschema.protocols import Validator

    from astrofairy._kernel import TaskView


@dataclass(frozen=True, slots=True)
class Owner:
    type: Literal["task", "library"]
    key: str

    def __post_init__(self) -> None:
        validate("Owner", self.value())

    @classmethod
    def parse(cls, value: Any) -> Owner:
        validate("Owner", value)
        return cls(value["type"], value["id"] if value["type"] == "task" else value["scope"])

    def value(self) -> dict[str, str]:
        return {"type": self.type, "id" if self.type == "task" else "scope": self.key}


@dataclass(frozen=True, slots=True)
class RecordRef:
    store: str
    commit: str
    key: str

    def __post_init__(self) -> None:
        validate("RecordRef", self.value())

    @classmethod
    def parse(cls, value: Any) -> RecordRef:
        validate("RecordRef", value)
        return cls(value["store"], value["commit"], value["key"])

    def value(self) -> dict[str, str]:
        return {"store": self.store, "commit": self.commit, "key": self.key}


@dataclass(frozen=True, slots=True)
class LocalRef:
    local: str

    def __post_init__(self) -> None:
        validate("LocalRef", self.value())

    @classmethod
    def parse(cls, value: Any) -> LocalRef:
        validate("LocalRef", value)
        return cls(value["local"])

    def value(self) -> dict[str, str]:
        return {"local": self.local}


@dataclass(frozen=True, slots=True)
class StreamHead:
    commit: str
    seq: int

    def __post_init__(self) -> None:
        validate("StreamHead", self.value())

    @classmethod
    def parse(cls, value: Any) -> StreamHead:
        validate("StreamHead", value)
        return cls(value["commit"], value["seq"])

    def value(self) -> dict[str, Any]:
        return {"commit": self.commit, "seq": self.seq}


@dataclass(frozen=True, slots=True)
class CommitAuthority:
    """Trusted command admission, never a task/model input or a proof-derived grant."""

    writers: frozenset[str]
    read_owners: frozenset[Owner]
    write_owners: frozenset[Owner]
    records: frozenset[RecordRef] = frozenset()


_WRITER_RULES = {
    "start": {"start"},
    "start|revise|answer.context": {"start", "revise", "answer.context"},
    "agreement builder only": {"start", "revise", "answer.context"},
    "plan|plan.patch": {"plan", "plan.patch"},
    "request|invoke|check or registered reconciler": {"request", "invoke", "check"},
    "runtime observation|report": {"observation", "report"},
    "observation builder only": {"observation", "report"},
    "capture or typed codec only": {"capture", "publish", "prepare-delivery", "package"},
    "publish|prepare-delivery": {"publish", "prepare-delivery"},
    "publish": {"publish"},
    "review|check": {"review", "check"},
    "ask.open|ask.replace": {"ask.open", "ask.replace"},
    "ask.replace|ask.withdraw": {"ask.replace", "ask.withdraw"},
    "answer only, origin user_report fixed by trusted adapter": {"answer.context", "answer.decision"},
    "feedback, origin user_report": {"feedback"},
    "learn": {"learn"},
    "learning/validation capture builder": {"learn", "validation"},
    "prepare-delivery": {"prepare-delivery"},
    "delivery adapter": {"prepare-delivery", "deliver"},
    "close": {"close"},
    "PackageCodec only": {"package"},
    "validation/adopt builder": {"validation", "adopt"},
    "propose/import/adopt/retire domain commands": {"package", "adopt", "retire"},
    "choice, origin user_report": {"choice"},
    "activate/revoke, local user source only": {"activate", "revoke"},
    "disclose via assets.disclosure / Library.disclosure; actual user relay only": {"disclose"},
}

_HEAD_WRITERS = {
    "start/revise/context": {"start", "revise", "answer.context"},
    "plan/patch": {"plan", "plan.patch"},
    "brief accept/skip": {"answer.decision"},
    "initial/task skip/require": {"start", "answer.context", "answer.decision"},
    "prepare-delivery": {"prepare-delivery"},
    "close": {"close"},
    "ask/answer/control": {"ask.open", "ask.replace", "ask.withdraw", "answer.context", "answer.decision"},
    "publish": {"publish"},
    "asset.activation, H=digest(canonical(package_ref/entry_key))": {"activate", "revoke"},
    "asset.choice, H=digest(canonical(scope/name))": {"choice"},
    "asset.choice, exact canonical package": {"choice"},
    "asset.quality, exact canonical package": {"package", "adopt", "retire"},
    "asset.disclosure, exact canonical Offer": {"disclose"},
}


def validate_authority(commit: Commit, authority: CommitAuthority, history: GraphHistory) -> None:
    registered = set().union(*_WRITER_RULES.values())
    if not authority.writers or not authority.writers.issubset(registered):
        raise FairyError("forbidden", "A registered trusted command writer is required")
    body = commit.value()
    for footprint in body["footprints"]:
        owner = Owner.parse(footprint["owner"])
        permitted = (
            authority.write_owners
            if footprint["access"] == "write"
            else authority.read_owners | authority.write_owners
        )
        if owner not in permitted:
            raise FairyError("forbidden", "The command lacks a required owner grant")
    for record in body["records"]:
        declaration = _model()["kinds"]["records"][record["kind"]]["writers"]
        if not authority.writers.intersection(_WRITER_RULES.get(declaration, set())):
            raise FairyError("forbidden", "The command cannot create this record kind")
    for head in body["heads"]:
        declaration = _head_rule(head["slot"])["writers"]
        if not authority.writers.intersection(_HEAD_WRITERS.get(declaration, set())):
            raise FairyError("forbidden", "The command cannot change this semantic head")
    for reference in _references(body):
        if "local" not in reference:
            record = history.record(reference)
            if (
                Owner.parse(record["owner"]) not in authority.read_owners | authority.write_owners
                and RecordRef.parse(reference) not in authority.records
            ):
                raise FairyError("forbidden", "A sealed reference is outside the command grant")


@dataclass(frozen=True, slots=True)
class Commit:
    payload_bytes: bytes
    _digest: str = dataclass_field(init=False, repr=False)
    _body: dict[str, Any] | None = dataclass_field(default=None, init=False, repr=False, compare=False)
    _validated_limits: object = dataclass_field(default=None, init=False, repr=False, compare=False)
    _metrics: tuple[tuple[str, int], ...] = dataclass_field(default=(), init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_digest", digest(self.payload_bytes))

    @property
    def digest(self) -> str:
        return self._digest

    def _decoded(self) -> dict[str, Any]:
        if self._body is None:
            object.__setattr__(self, "_body", object_value(parse_json(self.payload_bytes.decode("utf-8"))))
        return cast("dict[str, Any]", self._body)

    def value(self, *fields: str) -> dict[str, Any]:
        body = self._decoded()
        return deepcopy({key: body[key] for key in fields} if fields else body)

    def work_units(self) -> int:
        return _commit_work(self._decoded())

    def revalidate_cached(self) -> bool:
        if self._validated_limits != LIMITS:
            return False
        budget = Budget()
        for field, count in self._metrics:
            budget.measure(field, count)
        return True

    def reference(self, key: str) -> RecordRef:
        body = self.value()
        if key not in {record["key"] for record in body["records"]}:
            raise FairyError("missing", "Record key does not belong to this sealed batch")
        return RecordRef(body["store"], self.digest, key)


class _ReadCommits(Mapping[bytes, Commit]):
    def __init__(self) -> None:
        self._values: dict[bytes, Commit] | None = {}

    @property
    def closed(self) -> bool:
        return self._values is None

    def __getitem__(self, key: bytes) -> Commit:
        values = self._values
        if values is None:
            raise KeyError(key)
        return values[key]

    def __iter__(self) -> Iterator[bytes]:
        values = self._values
        return iter(()) if values is None else iter(values)

    def __len__(self) -> int:
        values = self._values
        return 0 if values is None else len(values)

    def remember(self, key: bytes, commit: Commit) -> None:
        values = self._values
        if values is not None:
            values[key] = commit

    def close(self) -> None:
        values = self._values
        self._values = None
        if values is not None:
            values.clear()


@cache
def _model_bytes() -> bytes:
    body = process_definitions()
    if set(body) != {"format", "kinds", "relations", "heads", "commands", "policies"}:
        raise FairyError("invalid_contract", "Process model has an unknown root field")
    if type(body["format"]) is not int or body["format"] != 1:
        raise FairyError("invalid_contract", "Unsupported process model format")
    for binding in body["policies"]["budget_bindings"]:
        target: Any = body
        parts = binding["pointer"].split("/")[1:]
        for part in parts[:-1]:
            target = target[int(part)] if isinstance(target, list) else target[part]
        target[parts[-1]] = getattr(LIMITS, binding["field"])
    return canonical(body)


@cache
def _model() -> dict[str, Any]:
    return object_value(parse_json(_model_bytes().decode("utf-8")))


def model_manifest() -> dict[str, Any]:
    return object_value(parse_json(_model_bytes().decode("utf-8")))


def model_identity() -> str:
    return digest(_model_bytes())


def schema_for(name: str) -> dict[str, Any]:
    model = model_manifest()
    definitions = model["kinds"]["definitions"]
    records = model["kinds"]["records"]
    properties = {
        "key": {"type": "string", "format": "machine-name"},
        "owner": {"$ref": "#/$defs/Owner"},
        "kind": {"enum": sorted(records)},
        "format": {"const": 1, "type": "integer"},
        "value": {"type": "object"},
    }
    variants = []
    for kind, definition in records.items():
        value_name = "Value_" + kind
        definitions[value_name] = definition["value_schema"]
        variants.append({"properties": {"kind": {"const": kind}, "value": {"$ref": "#/$defs/" + value_name}}})
    definitions["Record"] = {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
        "oneOf": variants,
    }
    definitions["Relation"]["properties"]["kind"] = {"enum": sorted(model["relations"])}
    definitions["Relation"]["oneOf"] = [
        {"properties": {"kind": {"const": role}, "value": rule["value_schema"]}}
        for role, rule in model["relations"].items()
    ]
    definitions["SafeRecord"] = {
        "type": "object",
        "properties": {
            "ref": {"$ref": "#/$defs/RecordRef"},
            **{key: rule for key, rule in properties.items() if key != "key"},
            "relations": {"type": "array", "items": {"$ref": "#/$defs/FrameRelation"}},
        },
        "required": ["ref", "owner", "kind", "format", "value", "relations"],
        "additionalProperties": False,
        "oneOf": variants,
    }
    definitions["Commit"] = {
        "type": "object",
        "properties": {
            "format": {"const": 1, "type": "integer"},
            "model": {"const": model_identity()},
            "store": definitions["RecordRef"]["properties"]["store"],
            "nonce": definitions["RecordRef"]["properties"]["store"],
            "footprints": {
                "type": "array",
                "items": {"$ref": "#/$defs/Footprint"},
                "minItems": 1,
                "maxItems": LIMITS.commit_participants,
            },
            "records": {
                "type": "array",
                "items": {"$ref": "#/$defs/Record"},
                "maxItems": LIMITS.commit_records,
            },
            "relations": {
                "type": "array",
                "items": {"$ref": "#/$defs/Relation"},
                "maxItems": LIMITS.commit_relations,
            },
            "heads": {"type": "array", "items": {"$ref": "#/$defs/HeadChange"}},
        },
        "required": ["format", "model", "store", "nonce", "footprints", "records", "relations", "heads"],
        "additionalProperties": False,
    }
    if name.startswith("command:"):
        command = model["commands"].get(name.removeprefix("command:"))
        if command is None:
            raise FairyError("invalid", "Unknown process command schema")
        selected = command["schema"]
    elif name in definitions:
        selected = definitions[name]
    else:
        raise FairyError("invalid", "Unknown process structure schema")
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "unevaluatedProperties": False,
        "$defs": definitions,
        **selected,
    }


@cache
def _verified_schema_registry() -> None:
    # Every named validator shares these definitions. Prove the trusted registry
    # once, including command roots, rather than rechecking every shared subtree
    # for every selected structure during one cold operation.
    schema = schema_for("Commit")
    for operation, command in _model()["commands"].items():
        key = "command:" + operation
        if key in schema["$defs"]:
            raise FairyError("invalid_contract", "Process schema registry has a duplicate definition")
        schema["$defs"][key] = command["schema"]
    SchemaContract(schema)


@cache
def _validator(name: str) -> Validator:
    from jsonschema import Draft202012Validator, FormatChecker  # noqa: PLC0415 - dependency readiness stays explicit.
    from jsonschema.validators import extend  # noqa: PLC0415

    schema = schema_for(name)
    if schema.get("type") != "object" or len(canonical(schema)) > LIMITS.schema_bytes:
        raise FairyError("invalid_contract", "Process schema root or detail budget is invalid")
    _verified_schema_registry()
    checker = FormatChecker()

    def text(value: Any) -> bool:
        if not isinstance(value, str):
            return True
        try:
            return bool(value.strip()) and len(value.encode("utf-8")) <= LIMITS.text_field_bytes
        except UnicodeError:
            return False

    def path(value: Any) -> bool:
        try:
            relative_path(value)
        except FairyError:
            return False
        return True

    def media(value: Any) -> bool:
        try:
            media_type_value(value)
        except FairyError:
            return False
        return True

    def utc_time(value: Any) -> bool:
        if not isinstance(value, str):
            return True
        pattern = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|\+00:00)"
        if len(value) > LIMITS.text_field_bytes or re.fullmatch(pattern, value) is None:
            return False
        try:
            return datetime.fromisoformat(value).utcoffset() == timedelta(0)
        except ValueError:
            return False

    checker.checks("utf8-text")(text)
    checker.checks("utc-time")(utc_time)
    checker.checks("sha256")(
        lambda value: not isinstance(value, str) or re.fullmatch(r"[a-f0-9]{64}", value) is not None
    )
    checker.checks("uuid-hex")(
        lambda value: not isinstance(value, str) or re.fullmatch(r"[a-f0-9]{32}", value) is not None
    )
    checker.checks("utf8-string")(
        lambda value: not isinstance(value, str) or len(value.encode("utf-8")) <= LIMITS.text_field_bytes
    )
    checker.checks("member-path")(path)
    checker.checks("media-type")(media)
    checker.checks("machine-name")(
        lambda value: not isinstance(value, str) or NAME.fullmatch(value) is not None
    )
    checker.checks("capability-name")(
        lambda value: not isinstance(value, str) or CAPABILITY_NAME.fullmatch(value) is not None
    )
    checker.checks("registered-kind")(
        lambda value: isinstance(value, str) and value in _model()["kinds"]["records"]
    )
    checker.checks("registered-role")(lambda value: isinstance(value, str) and value in _model()["relations"])
    dispatches: dict[int, tuple[list[dict[str, Any]], _SchemaDispatch | None]] = {}

    def one_of(
        validator: Any, alternatives: list[dict[str, Any]], instance: Any, schema: dict[str, Any]
    ) -> Iterator[ValidationError]:
        yield from _typed_one_of(validator, alternatives, instance, schema, dispatches)

    strict = extend(
        Draft202012Validator,
        validators={"oneOf": one_of},
        type_checker=Draft202012Validator.TYPE_CHECKER.redefine(
            "integer", lambda _checker, value: type(value) is int
        ),
    )
    return cast("Validator", strict(schema, format_checker=checker))


def _typed_one_of(
    validator: Any,
    alternatives: list[dict[str, Any]],
    instance: Any,
    schema: dict[str, Any],
    dispatches: dict[int, tuple[list[dict[str, Any]], _SchemaDispatch | None]],
) -> Iterator[ValidationError]:
    from jsonschema import Draft202012Validator  # noqa: PLC0415 - same upstream validation engine as the parent.

    _read_deadline(_READ_DEADLINE.get())
    cached = dispatches.get(id(alternatives))
    if cached is None or cached[0] is not alternatives:
        cached = (alternatives, _schema_dispatch(alternatives))
        dispatches[id(alternatives)] = cached
    dispatch = cached[1]
    if isinstance(instance, dict) and dispatch is not None:
        discriminator, branches = dispatch
        key = instance.get("kind") if discriminator == "kind" else frozenset(instance)
        selected = branches.get(key) if isinstance(key, (str, frozenset)) else None
        if selected is not None:
            # Distinct constants or closed required key sets make the other branches impossible.
            index, branch = selected
            yield from validator.descend(instance, branch, schema_path=index)
            return
    yield from Draft202012Validator.VALIDATORS["oneOf"](validator, alternatives, instance, schema)


def _schema_dispatch(alternatives: list[dict[str, Any]]) -> _SchemaDispatch | None:
    for mode in ("kind", "keys"):
        branches: dict[str | frozenset[str], tuple[int, dict[str, Any]]] = {}
        for index, alternative in enumerate(alternatives):
            if not isinstance(alternative, dict):
                break
            if mode == "kind":
                properties = alternative.get("properties")
                if (
                    set(alternative) != {"properties"}
                    or not isinstance(properties, dict)
                    or set(properties) != {"kind", "value"}
                ):
                    break
                kind = properties["kind"]
                if not isinstance(kind, dict) or set(kind) != {"const"} or not isinstance(kind["const"], str):
                    break
                key: str | frozenset[str] = kind["const"]
            else:
                if set(alternative) != {"$ref"} or not alternative["$ref"].startswith("#/$defs/"):
                    break
                definition = _model()["kinds"]["definitions"].get(
                    alternative["$ref"].removeprefix("#/$defs/"), {}
                )
                if (
                    not set(definition).issubset(
                        {"type", "properties", "required", "additionalProperties", "title", "description"}
                    )
                    or definition.get("type") != "object"
                    or definition.get("additionalProperties") is not False
                ):
                    break
                required = definition.get("required", [])
                if set(required) != set(definition.get("properties", {})):
                    break
                key = frozenset(required)
            if key in branches:
                break
            branches[key] = (index, alternative)
        else:
            return mode, branches
    return None


def validate(name: str, value: Any) -> None:
    deadline = _READ_DEADLINE.get()
    _read_deadline(deadline)
    encoded = canonical(value)
    if name == "Commit":
        limit = LIMITS.commit_bytes
    elif name in {"SafeRecord", "ProcessFrame", "Assessment"}:
        limit = LIMITS.read_commit_bytes
    else:
        limit = LIMITS.command_json_bytes
    if len(encoded) > limit:
        raise FairyError("limit", "Process input exceeds its byte budget")
    pending = [value]
    while pending:
        _read_deadline(deadline)
        item = pending.pop()
        if isinstance(item, dict):
            object_value(item)
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    errors = list(islice(_validator(name).iter_errors(value), 4))
    if errors:
        raise FairyError(
            "invalid",
            "Process value does not satisfy its closed contract",
            details={
                "structure": name,
                "rules": [
                    {"keyword": error.validator, "path": list(error.absolute_schema_path)} for error in errors
                ],
            },
        )
    if name == "ResourcePolicy":
        ResourcePolicy.restore(value)


def validate_command(value: Any) -> dict[str, Any]:
    body = object_value(value)
    operation = body.get("op")
    if not isinstance(operation, str) or operation not in _model()["commands"]:
        raise FairyError("invalid", "Unknown process command")
    validate("command:" + operation, body)
    return object_value(parse_json(canonical(body).decode("utf-8")))


def _references(body: dict[str, Any]) -> Iterator[dict[str, Any]]:
    for relation in body["relations"]:
        for field in ("anchor", "source", "target"):
            yield relation[field]
    for head in body["heads"]:
        for field in ("expected", "next"):
            if head[field] is not None:
                yield head[field]
        yield from head["basis"]


def _head_rule(slot: str) -> dict[str, Any]:
    for template, rule in _model()["heads"].items():
        pattern = re.sub(
            r"<[^>]+>", "[a-f0-9]{64}", re.escape(template).replace(r"\<", "<").replace(r"\>", ">")
        )
        if re.fullmatch(pattern, slot):
            return cast("dict[str, Any]", rule)
    raise FairyError("invalid", "Unregistered semantic head slot")


def _work(budget: Budget | None, count: int = 1) -> None:
    if budget is not None:
        budget.charge("read_records_and_relations", count)


def _commit_work(body: dict[str, Any]) -> int:
    return 1 + sum(
        len(items)
        for field in ("footprints", "records", "relations", "heads")
        if isinstance(items := body.get(field), list)
    )


def parse_commit(value: Any, *, read_budget: Budget | None = None) -> Commit:
    _read_deadline(_READ_DEADLINE.get())
    if isinstance(value, Commit):
        raw = value
    elif isinstance(value, bytes):
        raw = Commit(value)
    else:
        raw = None
    if raw is not None and len(raw.payload_bytes) > LIMITS.commit_bytes:
        raise FairyError("limit", "Process input exceeds its byte budget")
    if raw is not None and raw.revalidate_cached():
        _work(read_budget, raw.work_units())
        return raw
    try:
        body = raw.value() if raw is not None else value
    except UnicodeError as exc:
        raise FairyError("invalid", "Process input must be valid UTF-8") from exc
    if isinstance(body, dict):
        _work(read_budget, _commit_work(body))
    validate("Commit", body)
    body = object_value(parse_json(canonical(body).decode("utf-8"))) if raw is None else object_value(body)
    footprints = {canonical(entry["owner"]): entry for entry in body["footprints"]}
    if len(footprints) != len(body["footprints"]):
        raise FairyError("invalid", "Duplicate owner footprint")
    for footprint in footprints.values():
        if footprint["access"] == "write":
            expected = footprint["expected_head"]
            if footprint["next_seq"] != (1 if expected is None else expected["seq"] + 1):
                raise FairyError("invalid", "Write sequence does not follow the declared prestate")
    records = {entry["key"]: entry for entry in body["records"]}
    all_keys = [entry["key"] for entry in [*body["records"], *body["relations"]]]
    if len(all_keys) != len(set(all_keys)):
        raise FairyError("invalid", "Batch keys share one unique namespace")
    for record in records.values():
        definition = _model()["kinds"]["records"][record["kind"]]
        owner = record["owner"]
        if (
            owner["type"] not in definition["owner_types"]
            or footprints.get(canonical(owner), {}).get("access") != "write"
        ):
            raise FairyError("invalid", "Record owner requires a declared write footprint")
        if record["kind"] in {"agreement", "task.created"}:
            ResourcePolicy.restore(record["value"]["resources"])
    for reference in _references(body):
        if "local" in reference:
            if reference["local"] not in records:
                raise FairyError("invalid", "Local references must name new records")
        elif reference["store"] != body["store"]:
            raise FairyError("invalid", "Record reference belongs to a different logical store")
    counts: dict[tuple[str, str], int] = {}
    for relation in body["relations"]:
        anchor = relation["anchor"]
        if set(anchor) != {"local"}:
            raise FairyError("invalid", "Relation anchor must be born in this batch")
        record = records[anchor["local"]]
        rule = _model()["relations"][relation["kind"]]
        if rule["anchor_kind"] != record["kind"]:
            raise FairyError("invalid", "Relation role does not belong to its anchor kind")
        if rule["source_is_anchor"] and relation["source"] != anchor:
            raise FairyError("invalid", "Relation source must equal its anchor")
        for field, allowed in [("source", rule["source_kinds"]), ("target", rule["target_kinds"])]:
            endpoint = relation[field]
            if "local" in endpoint:
                actual = records[endpoint["local"]]
                if "*record" not in allowed and actual["kind"] not in allowed:
                    raise FairyError("invalid", "Local relation endpoint has the wrong kind")
                if rule["same_task"] and actual["owner"] != record["owner"]:
                    raise FairyError("invalid", "Relation endpoint belongs to a different task")
        key = (anchor["local"], relation["kind"])
        counts[key] = counts.get(key, 0) + 1
    for record in records.values():
        for role, rule in _model()["relations"].items():
            if rule["anchor_kind"] != record["kind"]:
                continue
            count = counts.get((record["key"], role), 0)
            if count < rule["minimum"] or (rule["maximum"] is not None and count > rule["maximum"]):
                raise FairyError("invalid", "Relation cardinality violates its sealed declaration")
        if record["kind"] == "call":
            Budget().measure(
                "call_link_refs",
                sum(
                    counts.get((record["key"], role), 0)
                    for role in ("call.declares_intent", "call.responds_to", "call.input")
                ),
            )
    slots = set()
    for head in body["heads"]:
        key = (canonical(head["owner"]), head["slot"])
        if key in slots or footprints.get(key[0], {}).get("access") != "write":
            raise FairyError("invalid", "Head slot is duplicated or lacks a write footprint")
        slots.add(key)
        rule = _head_rule(head["slot"])
        if rule.get("new_occurrence") and (head["next"] is None or "local" not in head["next"]):
            raise FairyError(
                "invalid_contract", "This semantic head must select a new occurrence in its batch"
            )
        if head["owner"]["type"] != rule["owner_type"] or (head["next"] is None and not rule["nullable"]):
            raise FairyError("invalid", "Head change violates its registered owner or nullability")
        if head["next"] is not None and "local" in head["next"]:
            target = records[head["next"]["local"]]
            if target["owner"] != head["owner"] or target["kind"] not in rule["target_kinds"]:
                raise FairyError("invalid", "Head target violates its registered kind or owner")
    budget = Budget()
    budget.measure("commit_participants", len(footprints))
    budget.measure("commit_records", len(body["records"]))
    budget.measure("commit_relations", len(body["relations"]))
    budget.measure("commit_existing_refs", sum("local" not in ref for ref in _references(body)))
    body["records"].sort(key=lambda record: record["key"])
    body["relations"].sort(key=lambda relation: relation["key"])
    body["footprints"].sort(key=lambda footprint: canonical(footprint["owner"]))
    body["heads"].sort(key=lambda head: (canonical(head["owner"]), head["slot"]))
    encoded = canonical(body)
    budget.measure("commit_bytes", len(encoded))
    result = raw if raw is not None and raw.payload_bytes == encoded else Commit(encoded)
    object.__setattr__(result, "_body", body)
    metrics = (
        ("commit_participants", len(footprints)),
        ("commit_records", len(body["records"])),
        ("commit_relations", len(body["relations"])),
        ("commit_existing_refs", sum("local" not in reference for reference in _references(body))),
        ("commit_bytes", len(encoded)),
        *(
            (
                "call_link_refs",
                sum(
                    counts.get((record["key"], role), 0)
                    for role in ("call.declares_intent", "call.responds_to", "call.input")
                ),
            )
            for record in records.values()
            if record["kind"] == "call"
        ),
    )
    object.__setattr__(result, "_metrics", metrics)
    object.__setattr__(result, "_validated_limits", LIMITS)
    return result


def expand_reference(reference: dict[str, Any], store_id: str, identity: str) -> dict[str, str]:
    if "local" in reference:
        return {"store": store_id, "commit": identity, "key": reference["local"]}
    return dict(reference)


def select_history(
    store_id: str,
    commits: dict[str, Commit],
    requested: list[dict[str, Any]],
    budget: Budget,
    *,
    deadline: float | None = None,
    roots: tuple[RecordRef, ...] = (),
) -> GraphHistory:
    positions: dict[bytes, dict[int, str]] = {}
    bodies: dict[str, dict[str, Any]] = {}

    def body_at(identity: str) -> dict[str, Any]:
        if identity not in bodies:
            _read_deadline(deadline)
            bodies[identity] = commits[identity].value()
        return bodies[identity]

    for identity, sealed in commits.items():
        _read_deadline(deadline)
        footprints = sealed.value("footprints")["footprints"]
        _work(budget, 1 + len(footprints))
        for footprint in footprints:
            if footprint["access"] == "write":
                entries = positions.setdefault(canonical(footprint["owner"]), {})
                if footprint["next_seq"] in entries:
                    raise FairyError("integrity_failure", "Owner history contains a fork")
                entries[footprint["next_seq"]] = identity
    explicit: dict[bytes, int] = {}
    pending: list[tuple[int, str, bytes]] = []
    prefix_requests: dict[bytes, list[tuple[int, int]]] = {}
    position_depths: dict[tuple[bytes, int], int] = {}
    scopes: set[bytes] = set()
    references: set[bytes] = set()

    def prefix(owner: dict[str, Any], head: dict[str, Any] | None, depth: int) -> None:
        key = canonical(owner)
        scopes.add(key)
        budget.measure("read_scopes", len(scopes))
        seq = 0 if head is None else head["seq"]
        if key in explicit and seq > explicit[key]:
            raise FairyError("cut_conflict", "A dependency exceeds an explicitly requested head")
        if head is not None and positions.get(key, {}).get(seq) != head["commit"]:
            raise FairyError("cut_conflict", "A fixed owner head is unavailable")
        previous = prefix_requests.setdefault(key, [])
        if any(high >= seq and cost <= depth for high, cost in previous):
            return
        previous.append((seq, depth))
        for number in range(1, seq + 1):
            _read_deadline(deadline)
            _work(budget)
            identity = positions.get(key, {}).get(number)
            if identity is None:
                raise FairyError("integrity_failure", "A required owner prefix is missing")
            position = (key, number)
            if position not in position_depths or depth < position_depths[position]:
                position_depths[position] = depth
                budget.measure("read_ref_total", len(references) + len(position_depths))
                heapq.heappush(pending, (depth, identity, key))

    for entry in requested:
        owner = canonical(entry["owner"])
        if owner in explicit:
            raise FairyError("invalid_cut", "Requested cut repeats an owner")
        explicit[owner] = 0 if entry["head"] is None else entry["head"]["seq"]
    for entry in requested:
        prefix(entry["owner"], entry["head"], 0)
    for root_reference in roots:
        if root_reference.store != store_id:
            raise FairyError("integrity_failure", "A proof root belongs to another logical store")
        birth = None if root_reference.commit not in commits else body_at(root_reference.commit)
        record = (
            None
            if birth is None
            else next((r for r in birth["records"] if r["key"] == root_reference.key), None)
        )
        if record is None:
            raise FairyError("integrity_failure", "An explicit proof root is unavailable")
        references.add(canonical(root_reference.value()))
        heapq.heappush(pending, (0, root_reference.commit, canonical(record["owner"])))
    selected: set[str] = set()
    while pending:
        _read_deadline(deadline)
        depth, identity, context = heapq.heappop(pending)
        if identity in selected:
            continue
        budget.measure("read_ref_depth", depth)
        commit = commits.get(identity)
        if commit is None:
            raise FairyError("integrity_failure", "A sealed reference birth batch is unavailable")
        selected.add(identity)
        body = body_at(identity)
        _work(budget, _commit_work(body))
        for footprint in body["footprints"]:
            head = (
                {"commit": identity, "seq": footprint["next_seq"]}
                if footprint["access"] == "write"
                else footprint["expected_head"]
            )
            cost = depth if canonical(footprint["owner"]) == context else depth + 1
            prefix(footprint["owner"], head, cost)
        for reference in _references(body):
            if "local" not in reference:
                references.add(canonical(reference))
                birth = None if reference["commit"] not in commits else body_at(reference["commit"])
                target = (
                    None
                    if birth is None
                    else next((r for r in birth["records"] if r["key"] == reference["key"]), None)
                )
                if target is None:
                    raise FairyError("integrity_failure", "A sealed reference birth record is unavailable")
                heapq.heappush(pending, (depth + 1, reference["commit"], canonical(target["owner"])))
        budget.measure("read_ref_total", len(references) + len(position_depths))
    return GraphHistory(
        store_id, {identity: commits[identity] for identity in selected}, deadline=deadline, budget=budget
    )


def _read_deadline(deadline: float | None) -> None:
    if deadline is not None and time.monotonic() >= deadline:
        raise FairyError("deadline", "History verification exceeded its read deadline")


def capture_heads(
    commits: dict[str, Commit], owners: list[dict[str, Any]], *, budget: Budget | None = None
) -> list[dict[str, Any]]:
    selected = {canonical(owner): owner for owner in owners}
    heads: dict[bytes, dict[str, Any]] = {}
    for identity, commit in commits.items():
        footprints = commit.value("footprints")["footprints"]
        _work(budget, 1 + len(footprints))
        for footprint in footprints:
            key = canonical(footprint["owner"])
            if (
                key in selected
                and footprint["access"] == "write"
                and footprint["next_seq"] > heads.get(key, {"seq": 0})["seq"]
            ):
                heads[key] = {"commit": identity, "seq": footprint["next_seq"]}
    return [{"owner": selected[key], "head": heads.get(key)} for key in sorted(selected)]


class GraphHistory:
    """Verified immutable batches; every lookup is derived from their sealed bytes."""

    def __init__(
        self,
        store_id: str,
        commits: Mapping[str, bytes | Commit],
        *,
        deadline: float | None = None,
        budget: Budget | None = None,
    ) -> None:
        self.store_id = store_id
        self._deadline = deadline
        self.budget = budget
        self._commits: dict[str, Commit] = {}
        self._bodies: dict[str, dict[str, Any]] = {}
        self._records: dict[tuple[str, str], dict[str, Any]] = {}
        self._relations: dict[tuple[str, str], dict[str, Any]] = {}
        self._anchors: dict[tuple[str, str], list[tuple[str, str]]] = {}
        self._streams: dict[bytes, dict[int, str]] = {}
        self._owners: dict[bytes, dict[str, str]] = {}
        self._dependencies: dict[str, set[str]] = {}
        nonces: set[str] = set()
        for identity, raw in commits.items():
            _read_deadline(deadline)
            payload = raw.payload_bytes if isinstance(raw, Commit) else raw
            if budget is not None:
                budget.charge_once("read_commit_bytes", ("commit", identity), len(payload))
            commit = parse_commit(raw, read_budget=budget)
            if commit.digest != identity or commit.payload_bytes != payload:
                raise FairyError("integrity_failure", "Commit bytes do not match their sealed identity")
            body = commit.value()
            if body["store"] != store_id or body["nonce"] in nonces:
                raise FairyError("integrity_failure", "Commit store or occurrence identity is invalid")
            if not any(footprint["access"] == "write" for footprint in body["footprints"]):
                raise FairyError("integrity_failure", "A fact commit requires a write participant")
            nonces.add(body["nonce"])
            self._commits[identity] = commit
            self._bodies[identity] = body
            for record in body["records"]:
                self._records[(identity, record["key"])] = record
            for relation in body["relations"]:
                relation_key = (identity, relation["key"])
                self._relations[relation_key] = relation
                self._anchors.setdefault((identity, relation["anchor"]["local"]), []).append(relation_key)
            for footprint in body["footprints"]:
                owner = canonical(footprint["owner"])
                self._owners[owner] = footprint["owner"]
                if footprint["access"] == "write":
                    stream = self._streams.setdefault(owner, {})
                    seq = footprint["next_seq"]
                    if seq in stream:
                        raise FairyError("integrity_failure", "Owner history contains a fork")
                    stream[seq] = identity
        for stream in self._streams.values():
            if sorted(stream) != list(range(1, len(stream) + 1)):
                raise FairyError("integrity_failure", "Owner history is missing a required prefix")
        for identity, body in self._bodies.items():
            _read_deadline(deadline)
            _work(budget, 1 + len(body["footprints"]))
            dependencies: set[str] = set()
            for footprint in body["footprints"]:
                owner = canonical(footprint["owner"])
                expected = footprint["expected_head"]
                if expected is not None:
                    if self._streams.get(owner, {}).get(expected["seq"]) != expected["commit"]:
                        raise FairyError(
                            "integrity_failure", "Footprint history does not contain its fixed head"
                        )
                    dependencies.add(expected["commit"])
                if footprint["access"] == "write":
                    seq = footprint["next_seq"]
                    previous = None if seq == 1 else {"commit": self._streams[owner][seq - 1], "seq": seq - 1}
                    if expected != previous:
                        raise FairyError(
                            "integrity_failure", "Write footprint does not follow its exact predecessor"
                        )
            for reference in _references(body):
                if "local" not in reference:
                    self._lookup(reference)
                    dependencies.add(reference["commit"])
            if not dependencies.issubset(self._commits):
                raise FairyError("integrity_failure", "Commit dependency is unavailable")
            self._dependencies[identity] = dependencies
            self._verify_endpoints(identity)
        ordering = {identity: set(dependencies) for identity, dependencies in self._dependencies.items()}
        for identity, body in self._bodies.items():
            _work(budget, 1 + len(body["footprints"]))
            for footprint in body["footprints"]:
                if footprint["access"] == "read":
                    previous = footprint["expected_head"]
                    next_seq = 1 if previous is None else previous["seq"] + 1
                    successor = self._streams.get(canonical(footprint["owner"]), {}).get(next_seq)
                    if successor is not None:
                        ordering[successor].add(identity)
        incoming = {identity: len(dependencies) for identity, dependencies in ordering.items()}
        following: dict[str, list[str]] = {identity: [] for identity in incoming}
        for identity, dependencies in ordering.items():
            for dependency in dependencies:
                following[dependency].append(identity)
        ready = [identity for identity, count in incoming.items() if count == 0]
        heapq.heapify(ready)
        self.order: list[str] = []
        while ready:
            _read_deadline(deadline)
            _work(budget)
            identity = heapq.heappop(ready)
            self.order.append(identity)
            for successor in following[identity]:
                incoming[successor] -= 1
                if incoming[successor] == 0:
                    heapq.heappush(ready, successor)
        if len(self.order) != len(self._commits):
            raise FairyError("integrity_failure", "Commit dependencies contain a cycle")
        self._roles: dict[bytes, dict[str, list[dict[str, Any]]]] = {}
        for relation in self.relations():
            roles = self._roles.setdefault(canonical(relation["anchor"]), {})
            roles.setdefault(relation["kind"], []).append(relation)
        self._verify_heads()
        self._verify_values()

    def _verify_values(self) -> None:
        for record in self.records():
            _read_deadline(self._deadline)
            _validate_record_value(record, self._roles.get(canonical(record["ref"]), {}), self._lookup)

    def consume(self, count: int = 1) -> None:
        _read_deadline(self._deadline)
        _read_deadline(_READ_DEADLINE.get())
        _work(self.budget, count)

    def record(self, reference: dict[str, Any]) -> dict[str, Any]:
        validate("RecordRef", reference)
        return deepcopy(self._lookup(reference))

    @property
    def deadline(self) -> float | None:
        return self._deadline

    def _lookup(self, reference: dict[str, Any]) -> dict[str, Any]:
        self.consume()
        if reference["store"] != self.store_id:
            raise FairyError("integrity_failure", "Reference belongs to another logical store")
        raw = self._records.get((reference["commit"], reference["key"]))
        if raw is None:
            raise FairyError("integrity_failure", "Reference does not name a sealed record")
        return raw

    def _verify_endpoints(self, identity: str) -> None:
        _work(self.budget, len(self._bodies[identity]["relations"]))
        for relation in self._bodies[identity]["relations"]:
            _validate_relation(relation, self.store_id, identity, self._lookup)

    def _verify_heads(self) -> None:
        for owner, stream in self._streams.items():
            state: dict[str, dict[str, str]] = {}
            for seq in sorted(stream):
                _work(self.budget)
                identity = stream[seq]
                changes = [h for h in self._bodies[identity]["heads"] if canonical(h["owner"]) == owner]
                _work(self.budget, len(self._bodies[identity]["heads"]))
                for head in changes:
                    if head["expected"] != state.get(head["slot"]):
                        raise FairyError(
                            "integrity_failure", "Semantic head does not match its single prestate"
                        )
                    if head["next"] is not None:
                        record = self._lookup(expand_reference(head["next"], self.store_id, identity))
                        rule = _head_rule(head["slot"])
                        if record["owner"] != head["owner"] or record["kind"] not in rule["target_kinds"]:
                            raise FairyError(
                                "integrity_failure", "Semantic head target has an incompatible owner or kind"
                            )
                        if head["owner"]["type"] == "library":
                            reference = expand_reference(head["next"], self.store_id, identity)
                            _validate_library_head(
                                head["slot"],
                                head["owner"],
                                record,
                                self._roles.get(canonical(reference), {}),
                                self._lookup,
                            )
                for head in changes:
                    if head["next"] is None:
                        state.pop(head["slot"], None)
                    else:
                        state[head["slot"]] = expand_reference(head["next"], self.store_id, identity)

    def heads(self) -> list[dict[str, Any]]:
        _work(self.budget, len(self._streams))
        return [
            {"owner": dict(self._owners[owner]), "head": {"commit": stream[len(stream)], "seq": len(stream)}}
            for owner, stream in sorted(self._streams.items())
        ]

    def head(self, owner: dict[str, Any]) -> dict[str, Any] | None:
        _work(self.budget)
        validate("Owner", owner)
        stream = self._streams.get(canonical(owner), {})
        return None if not stream else {"commit": stream[len(stream)], "seq": len(stream)}

    def sequences(self, owner: dict[str, Any]) -> dict[str, int]:
        validate("Owner", owner)
        stream = self._streams.get(canonical(owner), {})
        self.consume(1 + len(stream))
        return {identity: sequence for sequence, identity in stream.items()}

    def semantic_heads(self, owner: dict[str, Any]) -> dict[str, dict[str, str]]:
        state: dict[str, dict[str, str]] = {}
        for identity in self.order:
            _work(self.budget, 1 + len(self._bodies[identity]["heads"]))
            for head in self._bodies[identity]["heads"]:
                if head["owner"] != owner:
                    continue
                if head["next"] is None:
                    state.pop(head["slot"], None)
                else:
                    state[head["slot"]] = expand_reference(head["next"], self.store_id, identity)
        return state

    def close(self, requested: list[dict[str, Any]], budget: Budget | None = None) -> GraphHistory:
        return select_history(
            self.store_id,
            self._commits,
            requested,
            Budget() if budget is None else budget,
            deadline=self._deadline,
        )

    def proof(self) -> str:
        _work(self.budget, len(self._commits))
        return digest(
            canonical({"store": self.store_id, "model": model_identity(), "commits": sorted(self._commits)})
        )

    def sealed(self) -> dict[str, bytes]:
        _work(self.budget, len(self._commits))
        return {identity: commit.payload_bytes for identity, commit in self._commits.items()}

    def commits(self) -> dict[str, Commit]:
        _work(self.budget, len(self._commits))
        return dict(self._commits)

    def records(self) -> list[dict[str, Any]]:
        _work(self.budget, len(self._records))
        return [
            {
                "ref": {"store": self.store_id, "commit": identity, "key": key},
                **deepcopy(raw),
            }
            for (identity, key), raw in sorted(self._records.items())
        ]

    def relations(
        self, *, anchor: dict[str, Any] | None = None, kind: str | None = None
    ) -> list[dict[str, Any]]:
        if kind is not None:
            if anchor is None:
                raise FairyError("invalid_query", "A relation-kind lookup requires its exact anchor")
            reference = RecordRef.parse(anchor).value()
            self._lookup(reference)
            values = self._roles.get(canonical(reference), {}).get(kind, [])
            self.consume(len(values))
            return deepcopy(values)
        if anchor is None:
            selected = self._relations.items()
        else:
            reference = RecordRef.parse(anchor).value()
            self._lookup(reference)
            selected = {
                key: self._relations[key]
                for key in self._anchors.get((reference["commit"], reference["key"]), [])
            }.items()
        _work(self.budget, len(selected))
        values = []
        for (identity, key), raw in sorted(selected):
            relation = deepcopy(raw)
            values.append(
                {
                    **relation,
                    "ref": {"store": self.store_id, "commit": identity, "key": key},
                    **{
                        field: expand_reference(relation[field], self.store_id, identity)
                        for field in ("anchor", "source", "target")
                    },
                }
            )
        return values


def library_slot(prefix: str, selector: dict[str, Any]) -> str:
    if prefix in {"q", "c.v"} and set(selector) == {"package_ref"}:
        return prefix + "." + content_ref(selector["package_ref"])
    if prefix == "d" and set(selector) == {"offer_ref"}:
        return prefix + "." + content_ref(selector["offer_ref"])
    if prefix == "c.f" and set(selector) == {"scope", "name"}:
        validate("FamilyOrPackage", selector)
        return prefix + "." + digest(canonical(selector))
    if prefix == "a" and set(selector) == {"package_ref", "entry_key"}:
        content_ref(selector["package_ref"])
        if isinstance(selector["entry_key"], str) and NAME.fullmatch(selector["entry_key"]):
            return prefix + "." + digest(canonical(selector))
    raise FairyError("invalid_contract", "Unknown library head key or selector")


def _validate_library_head(
    slot: str,
    owner: dict[str, Any],
    record: dict[str, Any],
    roles: dict[str, list[dict[str, Any]]],
    resolve: Callable[[dict[str, Any]], dict[str, Any]],
) -> None:
    kind, value = record["kind"], record["value"]
    if kind == "asset.choice" and "scope" in value["target"]:
        if value["target"]["scope"] != owner["scope"] or slot != library_slot("c.f", value["target"]):
            raise FairyError("integrity_failure", "Family choice head does not match its exact target")
        return
    links = roles.get(kind + ".package", [])
    if len(links) != 1:
        raise FairyError("integrity_failure", "A versioned library head needs its exact package occurrence")
    package = resolve(links[0]["target"])
    package_ref = package["value"]["package_ref"]
    if package["owner"] != owner:
        raise FairyError("integrity_failure", "Library head package belongs to a different scope")
    if kind == "asset.quality":
        expected = library_slot("q", {"package_ref": package_ref})
    elif kind == "asset.choice":
        if value["target"]["package_ref"] != package_ref:
            raise FairyError("integrity_failure", "Version choice value and occurrence disagree")
        expected = library_slot("c.v", value["target"])
    elif kind == "asset.activation":
        expected = library_slot("a", {"package_ref": package_ref, "entry_key": value["entry_key"]})
    elif kind == "asset.disclosure":
        expected = library_slot("d", {"offer_ref": value["offer_ref"]})
    else:
        raise FairyError("invalid_contract", "Unregistered library head target policy")
    if slot != expected:
        raise FairyError("integrity_failure", "Library head key and target occurrence disagree")


def _validate_relation(
    raw: dict[str, Any],
    store_id: str,
    identity: str,
    resolve: Callable[[dict[str, Any]], dict[str, Any]],
) -> dict[str, Any]:
    relation = {
        **raw,
        "ref": {"store": store_id, "commit": identity, "key": raw["key"]},
        **{
            field: expand_reference(raw[field], store_id, identity)
            for field in ("anchor", "source", "target")
        },
    }
    rule = _model()["relations"][relation["kind"]]
    anchor = resolve(relation["anchor"])
    for field in ("source", "target"):
        endpoint = resolve(relation[field])
        allowed = rule[field + "_kinds"]
        if ("*record" not in allowed and endpoint["kind"] not in allowed) or (
            rule["same_task"] and endpoint["owner"] != anchor["owner"]
        ):
            raise FairyError("integrity_failure", "A relation endpoint has an incompatible kind or owner")
    if relation["kind"] == "call.reconciles":
        target = resolve(relation["target"])
        if "local" in raw["target"] or target["value"]["effect"] != "write":
            raise FairyError("integrity_failure", "Reconciliation requires an earlier sealed writer")
    return relation


def _validate_record_value(
    record: dict[str, Any],
    roles: dict[str, list[dict[str, Any]]],
    resolve: Callable[[dict[str, Any]], dict[str, Any]],
) -> None:
    kind, value = record["kind"], record["value"]
    if kind in {"member", "output"}:
        content = resolve(roles[kind + ".content"][0]["target"])["value"]
        if content["ref"] != value["ref"] or content["bytes"] != value["bytes"]:
            raise FairyError("integrity_failure", "A content occurrence disagrees with its value descriptor")
    if kind == "asset.package":
        content = resolve(roles["asset.package.package_content"][0]["target"])["value"]
        if content["ref"] != value["package_ref"]:
            raise FairyError("integrity_failure", "Package occurrence and canonical content disagree")
    if kind == "snapshot":
        members = [resolve(relation["target"])["value"] for relation in roles.get("snapshot.has_member", [])]
        if snapshot_value(members)["ref"] != value["ref"]:
            raise FairyError("integrity_failure", "Snapshot members disagree with its canonical value")
    if kind == "review":
        snapshot = resolve(roles["review.snapshot"][0]["target"])
        if snapshot["value"]["ref"] != value["snapshot"]:
            raise FairyError(
                "integrity_failure", "Review snapshot value disagrees with its publication reference"
            )
    if kind == "plan":
        _validate_plan(value, roles, resolve)


def _validate_plan(
    value: dict[str, Any],
    roles: dict[str, list[dict[str, Any]]],
    resolve: Callable[[dict[str, Any]], dict[str, Any]],
) -> None:
    members = [relation["target"] for relation in roles.get("plan.has_intent", [])]
    identities = {canonical(reference) for reference in members}
    names = [resolve(reference)["value"]["key"] for reference in members]
    if (
        not members
        or len(identities) != len(members)
        or len(set(names)) != len(names)
        or set(names) != set(value["order"])
    ):
        raise FairyError(
            "integrity_failure", "Plan order must contain its exact uniquely keyed intent membership"
        )
    dependencies = roles.get("plan.depends_on", [])
    edges = {(canonical(edge["source"]), canonical(edge["target"])) for edge in dependencies}
    if len(edges) != len(dependencies) or any(
        source == target or source not in identities or target not in identities for source, target in edges
    ):
        raise FairyError("integrity_failure", "Plan dependencies require unique member endpoints")
    pending: dict[bytes, set[bytes]] = {identity: set() for identity in identities}
    for source, target in edges:
        pending[source].add(target)
    while pending:
        ready = {identity for identity, before in pending.items() if not before}
        if not ready:
            raise FairyError("integrity_failure", "Plan dependencies contain a cycle")
        for identity in ready:
            del pending[identity]
        for before in pending.values():
            before.difference_update(ready)


class GraphRead:
    def __init__(self, home: Path, *, task: str | None = None, scope: str | None = None) -> None:
        from astrofairy._store import Store  # noqa: PLC0415 - storage consumes the common graph definitions.

        if (task is None) == (scope is None):
            raise FairyError("invalid", "A reader requires exactly one trusted task or Library context")
        self._owner = Owner("task", task) if task is not None else Owner("library", scope or "")
        self._context_owners: tuple[Owner, ...] = (self._owner,)
        try:
            self._store = Store.read_only(home)
        except FairyError as exc:
            if exc.code == "deadline":
                raise
            code = (
                "integrity_failure"
                if exc.code in {"version", "integrity", "invalid"}
                else "source_unavailable"
            )
            raise FairyError(code, "The read source is unavailable") from exc
        except (OSError, sqlite3.Error) as exc:
            raise FairyError("source_unavailable", "The read source is unavailable") from exc
        self._store_id = self._store.store_id
        self._model_id = self._store.model
        stat = (self._store.home / "workshop.sqlite3").stat()
        self._file_identity = stat.st_dev, stat.st_ino
        self._instance = uuid.uuid4().hex
        self._secret = os.urandom(hashlib.sha256().digest_size)
        self._descriptors: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._closed = False

    @classmethod
    def open(cls, home: Path, *, task: str) -> GraphRead:
        return cls(home, task=task)

    @classmethod
    def open_library(cls, home: Path, *, scope: str | None = None) -> GraphRead:
        reader = cls(home, scope="personal" if scope is None else scope)
        if scope is None:
            reader._context_owners = (Owner("library", "personal"), Owner("library", "team"))
        return reader

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def close(self) -> None:
        if not self._closed:
            self._store.close()
            self._descriptors.clear()
            self._closed = True

    @contextmanager
    def _source(self, *, check_indexes: bool = True) -> Iterator[tuple[dict[str, Commit], Budget, float]]:
        with (
            _read_operation() as (budget, deadline),
            self._source_snapshot(check_indexes=check_indexes, budget=budget, deadline=deadline) as source,
        ):
            yield source

    @contextmanager
    def _source_snapshot(
        self, *, check_indexes: bool, budget: Budget, deadline: float
    ) -> Iterator[tuple[dict[str, Commit], Budget, float]]:
        from astrofairy._store import sqlite_source  # noqa: PLC0415 - source layout belongs to the storage boundary.

        if self._closed:
            raise FairyError("source_unavailable", "The read context is closed")
        path = self._store.home / "workshop.sqlite3"
        if path.is_symlink() or not path.is_file() or os.path.lexists(self._store.home / "restore.pending"):
            raise FairyError("source_unavailable", "The source is unavailable")
        stat = path.stat()
        if (stat.st_dev, stat.st_ino) != self._file_identity:
            raise FairyError("source_unavailable", "The source identity changed")
        try:
            sqlite_source(path)
        except (FairyError, OSError) as exc:
            raise FairyError("source_unavailable", "The source layout is unavailable") from exc
        connection = self._store.connection
        self._store.read_deadline(deadline)
        connection.set_progress_handler(lambda: int(time.monotonic() >= deadline), 1000)
        try:
            connection.execute("BEGIN")
            catalog = self._store.catalog(budget=budget, deadline=deadline)
            if self._store.store_id != self._store_id or self._store.model != self._model_id:
                raise FairyError("source_unavailable", "The source identity changed")
            if check_indexes:
                self._store.check_indexes(catalog, budget=budget)
            yield catalog, budget, deadline
            self._deadline(deadline)
        except sqlite3.Error as exc:
            code = "deadline" if time.monotonic() >= deadline else "source_unavailable"
            raise FairyError(code, "The source read could not be completed") from exc
        except FairyError as exc:
            if exc.code == "limit":
                raise FairyError("read_budget", "The proof exceeds its declared budget") from exc
            if exc.code in {"integrity", "missing", "version", "invalid", "invalid_contract"}:
                raise FairyError(
                    "integrity_failure", "The source does not satisfy its integrity contract"
                ) from exc
            raise
        finally:
            connection.set_progress_handler(None, 0)
            self._store.read_deadline(None)
            if connection.in_transaction:
                connection.execute("ROLLBACK")

    @staticmethod
    def _deadline(deadline: float) -> None:
        if time.monotonic() >= deadline:
            raise FairyError("deadline", "The read exceeded its declared deadline")

    def _current(self, catalog: dict[str, Commit], budget: Budget, owner: Owner) -> dict[str, Any] | None:
        head = None
        for identity, commit in catalog.items():
            footprints = commit.value("footprints")["footprints"]
            _work(budget, 1 + len(footprints))
            for footprint in footprints:
                if (
                    footprint["owner"] == owner.value()
                    and footprint["access"] == "write"
                    and (head is None or footprint["next_seq"] > head["seq"])
                ):
                    head = {"commit": identity, "seq": footprint["next_seq"]}
        return head

    def _history(
        self, catalog: dict[str, Commit], budget: Budget, cut: Any, deadline: float | None = None
    ) -> tuple[GraphHistory, dict[str, Any]]:
        if cut is None:
            requested = [
                {"owner": owner.value(), "head": self._current(catalog, budget, owner)}
                for owner in self._context_owners
            ]
            if requested[0]["head"] is None and self._owner.type == "task":
                raise FairyError("not_found", "The requested task is unavailable")
            proof = None
        else:
            try:
                cut = object_value(parse_json(canonical(cut).decode("utf-8")))
                validate("CutRequest", cut)
            except FairyError as exc:
                raise FairyError("invalid_cut", "The cut does not satisfy its closed contract") from exc
            if cut["store"] != self._store_id or cut["model"] != self._model_id:
                raise FairyError("invalid_cut", "The cut belongs to another source")
            requested, proof = cut["heads"], cut["proof"]
            if any(Owner.parse(entry["owner"]) not in self._context_owners for entry in requested):
                raise FairyError("forbidden", "The cut selects an owner outside this context")
            if requested != sorted(requested, key=lambda entry: canonical(entry["owner"])):
                raise FairyError("invalid_cut", "Cut heads must use canonical order")
        history = select_history(self._store_id, catalog, requested, budget, deadline=deadline)
        self._store.verify_roots(history, deadline=deadline, budget=budget)
        actual_proof = history.proof()
        if proof is not None and proof != actual_proof:
            raise FairyError("cut_conflict", "The cut proof differs from its reconstructed closure")
        public = {
            "format": 1,
            "store": self._store_id,
            "model": self._model_id,
            "heads": requested,
            "proof": actual_proof,
        }
        return history, public

    def _grant(self, history: GraphHistory) -> frozenset[bytes]:
        owners = tuple(owner.value() for owner in self._context_owners)
        owned = []
        for record in history.records():
            _read_deadline(_READ_DEADLINE.get())
            if record["owner"] in owners:
                owned.append(record)
        own = {canonical(record["ref"]) for record in owned}
        created = [record for record in owned if record["kind"] == "task.created"]
        if len(created) > 1:
            raise FairyError("integrity_failure", "The task has ambiguous fixed sources")
        if created:
            anchor = created[0]["ref"]
            for relation in history.relations():
                if relation["anchor"] == anchor and relation["kind"] in {
                    "task.created.applied_asset",
                    "task.created.applied_activation",
                    "task.created.captured_source",
                    "task.created.input",
                }:
                    own.add(canonical(relation["target"]))
        for record in owned:
            if record["kind"] in {"call", "agreement"}:
                for relation in history.relations(anchor=record["ref"]):
                    if (
                        relation["kind"] in {"call.input", "agreement.governance"}
                        and history.record(relation["target"])["kind"] == "asset.package"
                    ):
                        own.add(canonical(relation["target"]))
        return frozenset(own)

    def _visible_relation(self, relation: dict[str, Any], grant: frozenset[bytes]) -> dict[str, Any] | None:
        if canonical(relation["anchor"]) not in grant or canonical(relation["source"]) not in grant:
            return None
        return {key: relation[key] for key in ("ref", "kind", "anchor", "source", "target", "value")} | {
            "target_visibility": "visible" if canonical(relation["target"]) in grant else "reference-only"
        }

    @staticmethod
    def _reference(ref: RecordRef | dict[str, Any]) -> dict[str, str]:
        try:
            return ref.value() if isinstance(ref, RecordRef) else RecordRef.parse(ref).value()
        except FairyError as exc:
            raise FairyError("invalid_ref", "The reference does not satisfy its closed contract") from exc

    def resolve(self, ref: RecordRef | dict[str, Any], *, cut: Any = None) -> dict[str, Any]:
        reference = self._reference(ref)
        with self._source(check_indexes=cut is not None) as (catalog, budget, deadline):
            if cut is None:
                return self._local_record(reference, catalog, budget, deadline)
            history, _public = self._history(catalog, budget, cut, deadline)
            grant = self._grant(history)
            if canonical(reference) not in grant:
                raise FairyError("not_found", "The requested record is unavailable")
            record = history.record(reference)
            relations = []
            for relation in history.relations():
                if relation["anchor"] == reference:
                    visible = self._visible_relation(relation, grant)
                    if visible is not None:
                        relations.append(visible)
            result = {
                "ref": reference,
                **{key: record[key] for key in ("owner", "kind", "format", "value")},
                "relations": relations,
            }
            validate("SafeRecord", result)
            self._deadline(deadline)
            return result

    def _local_record(
        self, reference: dict[str, str], catalog: dict[str, Commit], budget: Budget, deadline: float
    ) -> dict[str, Any]:
        records: dict[bytes, dict[str, Any]] = {}
        grant: set[bytes] = set()
        owners = tuple(owner.value() for owner in self._context_owners)
        anchors: dict[str, set[str]] = {}
        scopes = {canonical(owner.value()) for owner in self._context_owners}
        references: set[bytes] = set()
        budget.measure("read_scopes", len(scopes))
        budget.measure("read_ref_depth", 0)
        source_roots = []
        for identity, commit in catalog.items():
            _read_deadline(deadline)
            body = commit.value("records", "footprints")
            _work(budget, 1 + len(body["records"]) + len(body["footprints"]))
            initial = any(
                f["owner"] in owners
                and f["access"] == "write"
                and f["next_seq"] == 1
                and f["expected_head"] is None
                for f in body["footprints"]
            )
            for record in body["records"]:
                _read_deadline(deadline)
                ref = {"store": self._store_id, "commit": identity, "key": record["key"]}
                key = canonical(ref)
                records[key] = {**record, "ref": ref}
                if record["owner"] in owners:
                    grant.add(key)
                    if record["kind"] in {"call", "agreement"}:
                        anchors.setdefault(identity, set()).add(record["key"])
                    if record["kind"] == "task.created" and initial:
                        source_roots.append((identity, record["key"]))
        if len(source_roots) > 1:
            raise FairyError("integrity_failure", "The task has ambiguous fixed birth sources")

        def resolve(ref: dict[str, Any]) -> dict[str, Any]:
            _read_deadline(deadline)
            _work(budget)
            key = canonical(ref)
            references.add(key)
            budget.measure("read_ref_total", len(references))
            budget.measure("read_ref_depth", 0 if ref["commit"] == reference["commit"] else 1)
            target = records.get(key)
            if target is None:
                raise FairyError("integrity_failure", "A birth value reference is unavailable")
            scopes.add(canonical(target["owner"]))
            budget.measure("read_scopes", len(scopes))
            return target

        for identity, root in source_roots:
            source_relations = catalog[identity].value("relations")["relations"]
            _work(budget, len(source_relations))
            for relation in source_relations:
                if relation["anchor"] == {"local": root} and relation["kind"] in {
                    "task.created.applied_asset",
                    "task.created.applied_activation",
                    "task.created.captured_source",
                    "task.created.input",
                }:
                    checked = _validate_relation(relation, self._store_id, identity, resolve)
                    grant.add(canonical(checked["target"]))
        for identity, keys in anchors.items():
            _read_deadline(deadline)
            for relation in catalog[identity].value("relations")["relations"]:
                if relation["anchor"].get("local") in keys and relation["kind"] in {
                    "call.input",
                    "agreement.governance",
                }:
                    checked = _validate_relation(relation, self._store_id, identity, resolve)
                    if resolve(checked["target"])["kind"] == "asset.package":
                        grant.add(canonical(checked["target"]))
        key = canonical(reference)
        if key not in grant or key not in records:
            raise FairyError("not_found", "The requested record is unavailable")
        record = resolve(reference)
        relations = []
        roles: dict[str, list[dict[str, Any]]] = {}
        for raw in catalog[reference["commit"]].value("relations")["relations"]:
            _work(budget)
            if raw["anchor"] != {"local": reference["key"]}:
                continue
            relation = _validate_relation(raw, self._store_id, reference["commit"], resolve)
            roles.setdefault(relation["kind"], []).append(relation)
            visible = self._visible_relation(relation, frozenset(grant))
            if visible is not None:
                relations.append(visible)

        _validate_record_value(record, roles, resolve)
        self._store.verify_roots(
            [record],
            deadline=deadline,
            budget=budget,
            relations=[relation for values in roles.values() for relation in values],
            resolve=resolve,
            history_at=lambda heads: select_history(
                self._store_id, catalog, heads, budget, deadline=deadline
            ),
            commit_at=lambda identity: catalog[identity],
        )
        result = {
            "ref": reference,
            **{field: record[field] for field in ("owner", "kind", "format", "value")},
            "relations": relations,
        }
        validate("SafeRecord", result)
        self._deadline(deadline)
        return result

    def heads(self, owner: Owner | dict[str, Any]) -> dict[str, Any]:
        owner = owner if isinstance(owner, Owner) else Owner.parse(owner)
        if owner not in self._context_owners:
            raise FairyError("not_found", "The requested owner is unavailable")
        with self._source() as (catalog, budget, deadline):
            history, _public = self._history(catalog, budget, None, deadline)
            self._deadline(deadline)
            return {"owner": owner.value(), "head": history.head(owner.value())}

    def neighborhood(
        self, ref: RecordRef | dict[str, Any], roles: list[str] | None = None, cursor: str | None = None
    ) -> dict[str, Any]:
        query: dict[str, Any] = {
            "kind": "neighborhood",
            "roots": [self._reference(ref)],
            "direction": "both",
            "depth": 1,
        }
        if roles is not None:
            query["roles"] = roles
        return self.query(query, cursor=cursor)

    def _cursor(self, value: dict[str, Any]) -> str:
        data = canonical(value)
        signature = hmac.new(self._secret, data, hashlib.sha256).digest()
        return base64.urlsafe_b64encode(data + signature).decode("ascii").rstrip("=")

    def _decode_cursor(self, token: str) -> dict[str, Any]:
        try:
            if (
                not isinstance(token, str)
                or not token
                or len(token) > LIMITS.command_json_bytes
                or re.fullmatch(r"[A-Za-z0-9_-]+", token) is None
            ):
                raise ValueError
            raw = base64.b64decode(token + "=" * (-len(token) % 4), altchars=b"-_", validate=True)
            data, signature = raw[: -hashlib.sha256().digest_size], raw[-hashlib.sha256().digest_size :]
            if not hmac.compare_digest(hmac.new(self._secret, data, hashlib.sha256).digest(), signature):
                raise ValueError
            value = object_value(parse_json(data.decode("utf-8")))
            if (
                set(value)
                != {"format", "instance", "descriptor", "cut", "query", "grant", "nodes", "relations"}
                or type(value["format"]) is not int
                or value["format"] != 1
                or value["instance"] != self._instance
                or any(type(value[key]) is not int or value[key] < 0 for key in ("nodes", "relations"))
            ):
                raise ValueError
            if not isinstance(value["descriptor"], str):
                raise TypeError
            descriptor = self._descriptors.get(value["descriptor"])
            if descriptor != {key: value[key] for key in ("cut", "query", "grant")}:
                raise ValueError
        except (TypeError, ValueError, UnicodeError, FairyError) as exc:
            raise FairyError("cursor_stale", "The cursor is unavailable in this read context") from exc
        return value

    def _descriptor(self, public: dict[str, Any], query: dict[str, Any], grant: str) -> str:
        value = {
            "cut": object_value(parse_json(canonical(public).decode("utf-8"))),
            "query": digest(canonical(query)),
            "grant": grant,
        }
        for identity, existing in self._descriptors.items():
            if existing == value:
                self._descriptors.move_to_end(identity)
                return identity
        identity = uuid.uuid4().hex
        self._descriptors[identity] = value
        while len(self._descriptors) > LIMITS.cut_descriptor_cache_entries:
            self._descriptors.popitem(last=False)
        return identity

    def query(self, query: Any, *, cut: Any = None, cursor: str | None = None) -> dict[str, Any]:
        try:
            normalized = object_value(parse_json(canonical(query).decode("utf-8")))
            validate("Query", normalized)
        except FairyError as exc:
            raise FairyError("invalid_query", "The query does not satisfy its closed contract") from exc
        if normalized["kind"] in {"neighborhood", "issues"}:
            normalized.setdefault("node_limit", LIMITS.node_page_default)
            normalized.setdefault("relation_limit", LIMITS.relation_page_default)
        if normalized["kind"] == "neighborhood":
            normalized.setdefault("direction", "both")
            normalized.setdefault("depth", 1)
            normalized["roots"].sort(key=canonical)
            if "roles" in normalized:
                normalized["roles"].sort()
        position = None if cursor is None else self._decode_cursor(cursor)
        if position is not None:
            if position["query"] != digest(canonical(normalized)) or (
                cut is not None and cut != position["cut"]
            ):
                raise FairyError("cursor_stale", "The cursor selects another query or cut")
            cut = position["cut"]
        with self._source() as (catalog, budget, deadline):
            history, public = self._history(catalog, budget, cut, deadline)
            grant = self._grant(history)
            grant_identity = digest(canonical(sorted(item.decode("utf-8") for item in grant)))
            if position is not None and position["grant"] != grant_identity:
                raise FairyError("cursor_stale", "The cursor selects another grant")
            result = self._frame(
                history,
                public,
                normalized,
                grant,
                position=position,
                grant_identity=grant_identity,
                deadline=deadline,
                budget=budget,
            )
            self._deadline(deadline)
            return result

    def _frame(
        self,
        history: GraphHistory,
        public: dict[str, Any],
        query: dict[str, Any],
        grant: frozenset[bytes],
        *,
        position: dict[str, Any] | None,
        grant_identity: str,
        deadline: float,
        budget: Budget,
    ) -> dict[str, Any]:
        checks: list[dict[str, Any]] = []
        if query["kind"] == "issues":
            from astrofairy._kernel import TaskView  # noqa: PLC0415 - one pure task projection for text and graph.

            view = TaskView.from_history(
                history,
                self._owner.key,
                lambda ref: self._store.read_blob(ref, budget=budget, deadline=deadline),
            )
            checks = view.mechanical_issues()
            context = [view.agreement, *[ref for ref in view.facts.heads.values() if ref is not None]]
            values = {canonical(ref): ref for ref in context}
            for check in checks:
                values.update({canonical(ref): ref for ref in check["targets"] + check["basis"]})
            roots = [values[key] for key in sorted(values)]
        else:
            roots = [query["ref"]] if query["kind"] == "record" else query["roots"]
        if any(canonical(root) not in grant for root in roots):
            raise FairyError("not_found", "A requested record is unavailable")
        records = {
            canonical(record["ref"]): record
            for record in history.records()
            if canonical(record["ref"]) in grant
        }
        visible_relations = [
            visible
            for relation in history.relations()
            if (visible := self._visible_relation(relation, grant)) is not None
        ]
        chosen_nodes = {canonical(root) for root in roots}
        chosen_relations: dict[bytes, dict[str, Any]] = {}
        boundaries: set[str] = set()
        if query["kind"] == "record":
            _work(history.budget, len(visible_relations))
            for relation in visible_relations:
                if relation["anchor"] == query["ref"]:
                    chosen_relations[canonical(relation["ref"])] = relation
        elif query["kind"] == "issues":
            roots_set = set(chosen_nodes)
            _work(history.budget, len(visible_relations))
            for relation in visible_relations:
                anchor, source, target = (canonical(relation[key]) for key in ("anchor", "source", "target"))
                if roots_set.intersection({anchor, source, target}):
                    chosen_relations[canonical(relation["ref"])] = relation
                    chosen_nodes.update(key for key in (anchor, source, target) if key in grant)
        else:
            frontier = set(chosen_nodes)
            depth = query["depth"]
            for _hop in range(depth):
                self._deadline(deadline)
                _work(history.budget, len(visible_relations))
                next_nodes: set[bytes] = set()
                for relation in visible_relations:
                    if "roles" in query and relation["kind"] not in query["roles"]:
                        continue
                    source, target = canonical(relation["source"]), canonical(relation["target"])
                    incident = (query["direction"] in {"out", "both"} and source in frontier) or (
                        query["direction"] in {"in", "both"} and target in frontier
                    )
                    if incident:
                        chosen_relations[canonical(relation["ref"])] = relation
                        next_nodes.update(
                            key for key in (source, target) if key in grant and key not in chosen_nodes
                        )
                chosen_nodes.update(next_nodes)
                frontier = next_nodes
            _work(history.budget, len(visible_relations))
            for relation in visible_relations:
                if "roles" in query and relation["kind"] not in query["roles"]:
                    continue
                source, target = canonical(relation["source"]), canonical(relation["target"])
                if canonical(relation["ref"]) not in chosen_relations and (
                    (query["direction"] in {"out", "both"} and source in frontier)
                    or (query["direction"] in {"in", "both"} and target in frontier)
                ):
                    boundaries.add("query-depth")
        external = any(
            relation["target_visibility"] == "reference-only" for relation in chosen_relations.values()
        )
        if external:
            boundaries.add("grant")
        nodes = []
        _work(history.budget, len(chosen_nodes) + len(chosen_relations))
        label_fields = _LABEL_FIELDS
        for key in sorted(chosen_nodes):
            record = records[key]
            label = record["value"].get(label_fields.get(record["kind"]))
            label = str(label) if isinstance(label, (str, int, float, bool)) else record["kind"]
            nodes.append(
                {
                    "ref": record["ref"],
                    "owner": record["owner"],
                    "kind": record["kind"],
                    "format": 1,
                    "label": label[: LIMITS.label_characters],
                    "indications": [
                        {"code": check["code"], "basis": check["basis"]}
                        for check in checks
                        if key in {canonical(ref) for ref in check["targets"]}
                    ],
                }
            )
        relations = [chosen_relations[key] for key in sorted(chosen_relations)]
        node_start, relation_start = (
            (0, 0) if position is None else (position["nodes"], position["relations"])
        )
        if node_start > len(nodes) or relation_start > len(relations):
            raise FairyError("cursor_stale", "The cursor position is unavailable")
        node_end = min(len(nodes), node_start + query.get("node_limit", LIMITS.node_page_default))
        relation_end = min(
            len(relations), relation_start + query.get("relation_limit", LIMITS.relation_page_default)
        )
        if node_start > 0 or node_end < len(nodes):
            boundaries.add("node-page")
        if relation_start > 0 or relation_end < len(relations):
            boundaries.add("relation-page")
        following = None
        descriptor = self._descriptor(public, query, grant_identity)
        if node_end < len(nodes) or relation_end < len(relations):
            following = self._cursor(
                {
                    "format": 1,
                    "instance": self._instance,
                    "descriptor": descriptor,
                    "cut": public,
                    "query": digest(canonical(query)),
                    "grant": grant_identity,
                    "nodes": node_end,
                    "relations": relation_end,
                }
            )
        birth = query["kind"] == "record"
        result = {
            "format": 1,
            "cut": public,
            "nodes": nodes[node_start:node_end],
            "relations": relations[relation_start:relation_end],
            "coverage": {
                "status": "partial" if birth or boundaries else "complete",
                "scope": "authorized-projection",
                "history": "birth-only" if birth else "full-required",
                "node_set_complete": node_start == 0 and node_end == len(nodes),
                "relation_set_complete": relation_start == 0 and relation_end == len(relations),
                "external_references": external,
                "boundaries": sorted(boundaries),
                "returned_nodes": node_end - node_start,
                "returned_relations": relation_end - relation_start,
                "next_cursor": following,
            },
            "integrity": {
                "status": "verified",
                "model": self._model_id,
                "cut_proof": public["proof"],
                "verification": "record-birth" if birth else "full-required-history",
                "reasons": [],
            },
        }
        validate("ProcessFrame", result)
        return result

    def task_view(self, *, cut: Any = None) -> TaskView:
        from astrofairy._kernel import TaskView  # noqa: PLC0415 - pure domain projection consumes the graph.

        with self._source() as (catalog, budget, deadline):
            history, _public = self._history(catalog, budget, cut, deadline)
            return TaskView.from_history(
                history,
                self._owner.key,
                lambda ref: self._store.read_blob(ref, budget=budget, deadline=deadline),
            )

    def document_owner(self, document: str, *, cut: Any) -> str | None:
        with self._source() as (catalog, budget, deadline):
            history, _public = self._history(catalog, budget, cut, deadline)
            grant = self._grant(history)
            owners = {
                record["value"]["source"]
                for record in history.records()
                if canonical(record["ref"]) in grant
                and record["kind"] == "source.captured"
                and record["value"]["document"] == document
            }
            self._deadline(deadline)
            return next(iter(owners)) if len(owners) == 1 else None

    def assessment(self, *, cut: Any) -> dict[str, Any]:
        from astrofairy._kernel import TaskView  # noqa: PLC0415 - assessment uses the same pure Task projection.

        if self._owner.type != "task":
            raise FairyError("forbidden", "Assessment requires a trusted task context")
        with self._source() as (catalog, budget, deadline):
            history, public = self._history(catalog, budget, cut, deadline)
            view = TaskView.from_history(
                history,
                self._owner.key,
                lambda ref: self._store.read_blob(ref, budget=budget, deadline=deadline),
            )
            result = {
                "format": 1,
                "cut": public,
                "observed_at": datetime.now(UTC).isoformat(),
                "inputs": {
                    "model": self._model_id,
                    "checker_registry": None,
                    "library_cut": None,
                    "external_observation": None,
                },
                "coverage": {
                    "status": "partial",
                    "scope": "authorized-projection",
                    "history": "full-required",
                    "node_set_complete": False,
                    "relation_set_complete": False,
                    "external_references": False,
                    "boundaries": ["source-missing"],
                    "returned_nodes": 0,
                    "returned_relations": 0,
                    "next_cursor": None,
                },
                "checks": [
                    {
                        "code": issue["code"],
                        "targets": issue["targets"],
                        "basis": issue["basis"],
                        "applicable": None,
                        "reason": "Current checker registry and external observations are not supplied",
                    }
                    for issue in view.mechanical_issues()
                ],
                "export_observations": [],
            }
            result["identity"] = digest(canonical(result))
            self._deadline(deadline)
            return result

    def library_view(self, *, cut: Any = None) -> Any:
        from astrofairy._library_policy import LibraryView  # noqa: PLC0415 - Library projection consumes the common read context.

        if self._owner.type != "library":
            raise FairyError("forbidden", "A task reader cannot expand its grant to the Library")
        with self._source() as (catalog, budget, deadline):
            history, _public = self._history(catalog, budget, cut, deadline)
            return LibraryView(
                history,
                lambda ref: self._store.read_blob(ref, budget=budget, deadline=deadline),
                scope=self._owner.key if len(self._context_owners) == 1 else None,
            )

    def library_snapshot(self) -> dict[str, Any]:
        from astrofairy._library_policy import LibraryView  # noqa: PLC0415 - fixed derived retrieval input.

        if self._owner.type != "library":
            raise FairyError("forbidden", "A task reader cannot expand its grant to the Library")
        with self._source() as (catalog, budget, deadline):
            history, cut = self._history(catalog, budget, None, deadline)
            view = LibraryView(
                history,
                lambda ref: self._store.read_blob(ref, budget=budget, deadline=deadline),
                scope=self._owner.key if len(self._context_owners) == 1 else None,
            )
            generation = sum((entry["head"] or {}).get("seq", 0) for entry in cut["heads"])
            return {
                "generation": generation,
                "heads": view.governance(None, None),
                "pointer": self._store.projection(),
                "cut": cut,
            }


_LABEL_FIELDS = {
    "task.created": "request",
    "agreement": "goal",
    "criterion": "description",
    "intent": "intention",
    "plan": "reason",
    "call": "capability",
    "observation": "status",
    "output": "path",
    "content": "ref",
    "member": "path",
    "snapshot": "ref",
    "question": "question",
    "question.control": "reason",
    "input": "text",
    "feedback": "text",
    "learning.decision": "decision",
    "delivery.progress": "status",
    "outcome": "outcome",
    "asset.package": "package_ref",
    "asset.quality": "status",
    "asset.choice": "text",
    "asset.activation": "text",
}
