from __future__ import annotations

import hashlib
import math
import os
import sqlite3
import time
from datetime import UTC, datetime
from functools import cache
from typing import TYPE_CHECKING, Any

from astrofairy._capabilities import atomic_write
from astrofairy._contracts import SchemaContract, canonical, content_ref, object_value, parse_json
from astrofairy._documents import audit_archive
from astrofairy._errors import FairyError
from astrofairy._graph import GraphHistory, _read_operation, model_identity, schema_for, validate
from astrofairy._limits import LIMITS
from astrofairy._store import STORE_VERSION, Store, sqlite_source

if TYPE_CHECKING:
    from pathlib import Path
    from typing import NoReturn

_FILES = ("workshop.sqlite3", "documents.sqlite3")
_EXCLUDES = [
    "uncaptured_workspace_files",
    "exported_deliveries",
    "uncaptured_environment_and_credentials",
    "external_service_state",
    "viewer_runtime",
]


def _invalid() -> NoReturn:
    raise FairyError("integrity", "Recorded state or backup does not satisfy its integrity contract")


def _require(condition: bool) -> None:  # noqa: FBT001 - validates a predicate, not a behavior switch.
    if not condition:
        _invalid()


def _regular(path: Path) -> None:
    _require(path.is_file() and not path.is_symlink())


def _fingerprint(path: Path) -> dict[str, Any]:
    _regular(path)
    with path.open("rb") as stream:
        size = os.fstat(stream.fileno()).st_size
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"bytes": size, "sha256": digest}


def _new_directory(path: Path, source: Path) -> Path:
    target = path.absolute()
    _require(not target.is_symlink())
    target = target.resolve()
    source = source.resolve()
    _require(not target.is_relative_to(source) and not source.is_relative_to(target))
    target.mkdir(mode=0o700, parents=False)
    return target


def _copy_database(source: Path, target: Path, deadline_seconds: float) -> None:
    _regular(source)
    sqlite_source(source)
    descriptor = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)
    incoming = sqlite3.connect(
        source.as_uri() + "?mode=ro",
        uri=True,
        isolation_level=None,
        timeout=LIMITS.backup_busy_seconds,
    )
    try:
        incoming.execute("BEGIN")
        incoming.execute("SELECT name FROM sqlite_master LIMIT 1").fetchone()
        outgoing = sqlite3.connect(target, isolation_level=None, timeout=LIMITS.backup_busy_seconds)
        try:
            deadline = time.monotonic() + deadline_seconds

            def progress(_status: int, _remaining: int, _total: int) -> None:
                if time.monotonic() > deadline:
                    raise FairyError(
                        "storage_busy", "Backup exceeded its time budget; preserve the partial directory"
                    )

            incoming.backup(
                outgoing,
                pages=LIMITS.backup_pages,
                progress=progress,
                sleep=LIMITS.backup_sleep_seconds,
            )
            _require(outgoing.execute("PRAGMA journal_mode=DELETE").fetchone() == ("delete",))
        finally:
            outgoing.close()
    finally:
        incoming.close()
    with target.open("r+b") as stream:
        os.fsync(stream.fileno())


@cache
def _manifest_schema() -> SchemaContract:
    definitions = schema_for("PublicCut")["$defs"]
    definitions["BackupFile"] = {
        "type": "object",
        "required": ["bytes", "sha256"],
        "additionalProperties": False,
        "properties": {
            "bytes": {"type": "integer", "minimum": 0},
            "sha256": {"type": "string", "format": "sha256"},
        },
    }
    hashes = {"type": "array", "uniqueItems": True, "items": {"type": "string", "format": "sha256"}}
    properties = {
        "format": {"const": 2, "type": "integer"},
        "store": {"const": STORE_VERSION, "type": "integer"},
        "store_id": {"type": "string", "format": "uuid-hex"},
        "model": {"const": model_identity()},
        "created": {"type": "string", "minLength": 1},
        "cut": {"$ref": "#/$defs/PublicCut"},
        "commits": hashes,
        "content": {
            "type": "object",
            "required": ["blobs", "documents"],
            "additionalProperties": False,
            "properties": {
                "blobs": hashes,
                "documents": {
                    "type": "array",
                    "uniqueItems": True,
                    "items": {"$ref": "#/$defs/DocumentHandle"},
                },
            },
        },
        "files": {
            "type": "object",
            "required": [_FILES[0]],
            "additionalProperties": False,
            "properties": {name: {"$ref": "#/$defs/BackupFile"} for name in _FILES},
        },
        "excludes": {"const": _EXCLUDES},
    }
    return SchemaContract(
        {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "required": list(properties),
            "additionalProperties": False,
            "properties": properties,
            "$defs": definitions,
        }
    )


def _inventory(store: Store, history: GraphHistory) -> dict[str, Any]:
    blobs, documents = store.verify_roots(history)
    return {
        "store_id": store.store_id,
        "model": store.model,
        "cut": {
            "format": 1,
            "store": store.store_id,
            "model": store.model,
            "heads": history.heads(),
            "proof": history.proof(),
        },
        "commits": sorted(history.sealed()),
        "content": {"blobs": blobs, "documents": documents},
    }


def _inspect(home: Path, *, allow_pending: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
    with _read_operation() as (budget, deadline):
        store = Store._read_only(home, allow_pending=allow_pending)  # noqa: SLF001 - only explicit restore management may audit its pending target.
        store.read_deadline(deadline)
        store.connection.set_progress_handler(lambda: int(time.monotonic() >= deadline), 1000)
        try:
            store.connection.execute("BEGIN")
            _require([tuple(row) for row in store.connection.execute("PRAGMA integrity_check")] == [("ok",)])
            _require(not store.connection.execute("PRAGMA foreign_key_check").fetchall())
            history = store.graph()
            if history.budget is not budget:
                raise FairyError("invalid_contract", "Management verification requires one operation budget")
            budget.measure("read_scopes", len(history.heads()))
            blobs = 0
            for row in store.connection.execute("SELECT ref FROM blobs"):
                content_ref(row[0])
                store.hash_ref(row[0], budget=budget, deadline=deadline)
                blobs += 1
            document_counts = {"document_nodes": 0, "documents": 0}
            if os.path.lexists(store.home / _FILES[1]):
                _regular(store.home / _FILES[1])
                document_counts = audit_archive(store.home, budget=budget, deadline=deadline)
            records = history.records()
            counts = {
                "store": STORE_VERSION,
                "tasks": sum(entry["owner"]["type"] == "task" for entry in history.heads()),
                "owners": len(history.heads()),
                "commits": len(history.sealed()),
                "records": len(records),
                "relations": len(history.relations()),
                "blobs": blobs,
                "assets": len(
                    {
                        record["value"]["package_ref"]
                        for record in records
                        if record["kind"] == "asset.package"
                    }
                ),
                **document_counts,
                "limits": {"whole_store_rollback": "not_detectable_without_external_anchor"},
            }
            return counts, _inventory(store, history)
        except sqlite3.Error as exc:
            if time.monotonic() >= deadline:
                raise FairyError("deadline", "Management audit exceeded its read deadline") from exc
            raise FairyError("integrity_failure", "The stored graph could not be audited") from exc
        finally:
            store.close()


def audit_state(home: Path) -> dict[str, Any]:
    return _inspect(home)[0]


def backup_state(
    home: Path, target: Path, *, deadline_seconds: float = LIMITS.backup_deadline_seconds
) -> dict[str, Any]:
    if (
        type(deadline_seconds) not in {int, float}
        or not math.isfinite(deadline_seconds)
        or deadline_seconds <= 0
    ):
        raise FairyError("invalid", "Backup deadline must be a positive finite number of seconds")
    source = Store.read_only(home)
    admitted_identity = source.store_id, source.model
    source.close()
    destination = _new_directory(target, home)
    files = {}
    _copy_database(home.resolve() / _FILES[0], destination / _FILES[0], deadline_seconds)
    captured = Store.read_only(destination)
    try:
        captured.connection.execute("BEGIN")
        _require((captured.store_id, captured.model) == admitted_identity)
        catalog = captured.catalog()
        captured.check_indexes(catalog)
        history = GraphHistory(
            captured.store_id, {identity: commit.payload_bytes for identity, commit in catalog.items()}
        )
        fixed = {
            "store_id": captured.store_id,
            "model": captured.model,
            "cut": {
                "format": 1,
                "store": captured.store_id,
                "model": captured.model,
                "heads": history.heads(),
                "proof": history.proof(),
            },
            "commits": sorted(history.sealed()),
        }
    finally:
        captured.close()
    documents = home.resolve() / _FILES[1]
    if os.path.lexists(documents):
        _copy_database(documents, destination / _FILES[1], deadline_seconds)
    _require(not os.path.lexists(home.resolve() / "restore.pending"))
    for name in _FILES:
        if (destination / name).exists():
            files[name] = _fingerprint(destination / name)
    counts, inventory = _inspect(destination)
    _require(all(inventory[key] == value for key, value in fixed.items()))
    manifest = {
        "format": 2,
        "store": STORE_VERSION,
        "created": datetime.now(UTC).isoformat(),
        **inventory,
        "files": files,
        "excludes": _EXCLUDES,
    }
    _manifest_schema().validate(manifest)
    encoded = canonical(manifest)
    if len(encoded) > LIMITS.backup_manifest_bytes:
        raise FairyError("limit", "Backup manifest exceeds its byte budget; preserve the partial directory")
    atomic_write(destination / "manifest.json", encoded)
    return {"backup": str(destination), "verified": True, "counts": counts, "excludes": list(_EXCLUDES)}


def _manifest(directory: Path) -> dict[str, Any]:
    _require(directory.is_dir() and not directory.is_symlink())
    path = directory / "manifest.json"
    _regular(path)
    with path.open("rb") as stream:
        data = stream.read(LIMITS.backup_manifest_bytes + 1)
    _require(len(data) <= LIMITS.backup_manifest_bytes)
    try:
        manifest = object_value(parse_json(data.decode("utf-8")))
        _manifest_schema().validate(manifest)
        _require(canonical(manifest) == data)
        _require(type(manifest["format"]) is int and type(manifest["store"]) is int)
        _require(datetime.fromisoformat(manifest["created"]).tzinfo is not None)
        validate("PublicCut", manifest["cut"])
        _require(
            manifest["store_id"] == manifest["cut"]["store"] and manifest["model"] == manifest["cut"]["model"]
        )
        for values in (manifest["commits"], manifest["content"]["blobs"]):
            _require(values == sorted(values))
            for identity in values:
                content_ref(identity)
        for handle in manifest["content"]["documents"]:
            validate("DocumentHandle", handle)
        _require(manifest["content"]["documents"] == sorted(manifest["content"]["documents"], key=canonical))
        for expected in manifest["files"].values():
            _require(type(expected["bytes"]) is int and expected["bytes"] >= 0)
            content_ref(expected["sha256"])
    except (ValueError, UnicodeError, KeyError, TypeError) as exc:
        raise FairyError(
            "integrity_failure", "Backup manifest does not satisfy its integrity contract"
        ) from exc
    return manifest


def _verify(directory: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    for name, expected in manifest["files"].items():
        _require(_fingerprint(directory / name) == expected)
    _require({path.name for path in directory.iterdir()} == {"manifest.json", *manifest["files"]})
    counts, inventory = _inspect(directory)
    _require(all(manifest[key] == value for key, value in inventory.items()))
    _require((directory / "manifest.json").read_bytes() == canonical(manifest))
    for name, expected in manifest["files"].items():
        _require(_fingerprint(directory / name) == expected)
    return {"verified": True, "counts": counts, "excludes": list(_EXCLUDES)}


def verify_backup(directory: Path) -> dict[str, Any]:
    return _verify(directory, _manifest(directory))


def restore_state(directory: Path, target: Path) -> dict[str, Any]:
    manifest = _manifest(directory)
    _verify(directory, manifest)
    destination = _new_directory(target, directory)
    marker = destination / "restore.pending"
    atomic_write(marker, b"Restore incomplete; preserve this directory until investigated.\n")
    for name, expected in manifest["files"].items():
        _regular(directory / name)
        with (directory / name).open("rb") as incoming, (destination / name).open("xb") as outgoing:
            (destination / name).chmod(0o600)
            state = hashlib.sha256()
            size = 0
            while chunk := incoming.read(LIMITS.restore_chunk_bytes):
                outgoing.write(chunk)
                state.update(chunk)
                size += len(chunk)
            outgoing.flush()
            os.fsync(outgoing.fileno())
        _require({"bytes": size, "sha256": state.hexdigest()} == expected)
    _require((directory / "manifest.json").read_bytes() == canonical(manifest))
    counts, inventory = _inspect(destination, allow_pending=True)
    _require(all(manifest[key] == value for key, value in inventory.items()))
    workspace_root = destination / "workspaces"
    workspace_root.mkdir(mode=0o700)
    for entry in inventory["cut"]["heads"]:
        if entry["owner"]["type"] == "task":
            (workspace_root / entry["owner"]["id"]).mkdir(mode=0o700)
    connection = sqlite3.connect(destination / _FILES[0])
    try:
        if (
            connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='search_projection'"
            ).fetchone()
            is not None
        ):
            connection.execute("DELETE FROM search_projection WHERE id = 1")
            connection.commit()
    finally:
        connection.close()
    marker.unlink()
    return {"home": str(destination), "restored": True, "counts": counts, "excludes": list(_EXCLUDES)}
