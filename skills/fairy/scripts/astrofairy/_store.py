from __future__ import annotations

import hashlib
import os
import sqlite3
import tempfile
import time
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from astrofairy._contracts import (
    MAX_CONTENT_BYTES,
    STREAM_CHUNK_BYTES,
    canonical,
    content_ref,
    digest,
    member_value,
    parse_json,
    strings,
)
from astrofairy._errors import FairyError, _CoreError
from astrofairy._graph import (
    _READ_DEADLINE,
    Commit,
    CommitAuthority,
    GraphHistory,
    _commit_work,
    _model,
    _operation_commits,
    _read_operation,
    _work,
    capture_heads,
    expand_reference,
    model_identity,
    parse_commit,
    select_history,
    validate_authority,
)
from astrofairy._limits import LIMITS, Budget
from astrofairy._paths import native_path

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Iterator, Mapping

    from _typeshed import SupportsLenAndGetItem

    from astrofairy._graph import Owner

STORE_VERSION = 11

_INDEX_SCHEMA: dict[str, tuple[tuple[str, str, int, int], ...]] = {
    "graph_owner_entries": (("owner", "BLOB", 1, 1), ("seq", "INTEGER", 1, 2), ("commit", "TEXT", 1, 0)),
    "graph_records": (
        ("commit", "TEXT", 1, 1),
        ("key", "TEXT", 1, 2),
        ("owner", "BLOB", 1, 0),
        ("kind", "TEXT", 1, 0),
    ),
    "graph_relations": (
        ("commit", "TEXT", 1, 1),
        ("key", "TEXT", 1, 2),
        ("kind", "TEXT", 1, 0),
        ("anchor", "BLOB", 1, 0),
        ("source", "BLOB", 1, 0),
        ("target", "BLOB", 1, 0),
    ),
    "graph_heads": (("owner", "BLOB", 1, 1), ("slot", "TEXT", 1, 2), ("ref", "BLOB", 1, 0)),
}


def sqlite_source(path: Path) -> None:
    if not path.is_file() or path.is_symlink():
        raise FairyError("source_unavailable", "An existing regular source database is required")
    with path.open("rb") as stream:
        header = stream.read(20)
    if not header.startswith(b"SQLite format 3\x00") or header[18:20] != b"\x01\x01":
        raise FairyError("version", "Unsupported SQLite journal layout; preserve the original source")


class _ReadConnection(sqlite3.Connection):
    deadline: float | None = None
    busy_seconds: float = LIMITS.sqlite_busy_seconds

    def execute(
        self, sql: str, parameters: SupportsLenAndGetItem[Any] | Mapping[str, Any] = (), /
    ) -> sqlite3.Cursor:
        if self.deadline is not None:
            remaining = self.deadline - time.monotonic()
            if remaining <= 0:
                raise FairyError("deadline", "The source read exceeded its deadline")
            milliseconds = int(min(self.busy_seconds, remaining) * 1000)
            super().execute("PRAGMA busy_timeout = " + str(milliseconds))
        try:
            return super().execute(sql, parameters)
        except sqlite3.Error as exc:
            code = getattr(exc, "sqlite_errorcode", 0) & 0xFF
            if (
                self.deadline is not None
                and code in {sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED}
                and int(max(0, self.deadline - time.monotonic()) * 1000) == 0
            ):
                raise FairyError("deadline", "The source read exhausted its remaining wait budget") from exc
            raise


def read_connection(
    path: Path, *, deadline: float | None = None, busy_seconds: float = LIMITS.sqlite_busy_seconds
) -> _ReadConnection:
    sqlite_source(path)
    connection = sqlite3.connect(
        path.as_uri() + "?mode=ro",
        uri=True,
        isolation_level=None,
        timeout=busy_seconds,
        factory=_ReadConnection,
    )
    connection.deadline = deadline
    connection.busy_seconds = busy_seconds
    return connection


def _transaction_failure(
    exc: sqlite3.Error,
    *,
    stage: str,
    certainty: str,
    rollback: dict[str, Any] | None = None,
) -> FairyError:
    details: dict[str, Any] = {
        "transaction": stage,
        "commit": certainty,
        "committed": False if certainty == "not_committed" else "unknown",
        "sqlite_code": getattr(exc, "sqlite_errorcode", None),
        "sqlite_name": getattr(exc, "sqlite_errorname", None),
    }
    if rollback:
        details["rollback"] = rollback
    if certainty == "unknown":
        message = "The recorded-state transaction could not be confirmed; inspect before retrying"
    elif stage == "begin":
        message = "The recorded-state transaction could not begin"
    else:
        message = "The recorded-state transaction failed and was rolled back"
    return _CoreError(
        "storage_failed",
        message,
        details=details,
        controls={"transaction": stage, "committed": details["committed"]},
    )


def _search_text(name: str, summary: str, tags: str) -> str:
    return " ".join([name, summary, *strings(parse_json(tags), "asset tags")]).casefold()


def _connect(database: Path | str) -> sqlite3.Connection:
    connection = sqlite3.connect(database, isolation_level=None, timeout=LIMITS.sqlite_busy_seconds)
    try:
        connection.row_factory = sqlite3.Row
        connection.create_function("astrofairy_search_text", 3, _search_text, deterministic=True)
        connection.execute("PRAGMA foreign_keys = ON")
        row = connection.execute("PRAGMA foreign_keys").fetchone()
        if row is None or row[0] != 1:
            raise sqlite3.NotSupportedError("Foreign-key enforcement is unavailable")
    except BaseException:
        connection.close()
        raise
    return connection


def sqlite_runtime() -> dict[str, Any]:
    try:
        connection = _connect(":memory:")
        try:
            row = connection.execute(
                "WITH capability AS MATERIALIZED (SELECT astrofairy_search_text(?, ?, ?) AS text) "
                "SELECT ROW_NUMBER() OVER (), text FROM capability",
                ("probe", "Straße", canonical(["ÉTUDE"]).decode("utf-8")),
            ).fetchone()
            if row is None or tuple(row) != (1, "probe strasse étude"):
                raise sqlite3.NotSupportedError("SQLite capability control failed")
        finally:
            connection.close()
    except sqlite3.Error:
        return {
            "ready": False,
            "version": sqlite3.sqlite_version,
            "error": "runtime_setup_required",
            "message": (
                "Use a Python/SQLite build with window functions, materialized CTEs, "
                "deterministic callbacks and foreign keys"
            ),
        }
    return {"ready": True, "version": sqlite3.sqlite_version}


class Store:
    def __init__(self, home: Path) -> None:
        runtime = sqlite_runtime()
        if not runtime["ready"]:
            raise FairyError("runtime_setup_required", runtime["message"])
        self.home = home.resolve()
        if os.path.lexists(self.home / "restore.pending"):
            raise FairyError("incomplete_restore", "Restore did not finish; preserve this directory")
        database = self.home / "workshop.sqlite3"
        if database.is_symlink():
            raise FairyError("integrity_failure", "The main database must be a regular file")
        self.home.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            descriptor = os.open(database, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            fresh = False
        else:
            os.close(descriptor)
            fresh = True
        if not fresh:
            sqlite_source(database)
        self.connection = _connect(database)
        try:
            if fresh:
                self.store_id = uuid.uuid4().hex
                self.model = model_identity()
                self._initialize()
            else:
                self._require_version()
            self.home.chmod(0o700)
            database.chmod(0o600)
        except BaseException:
            self.connection.close()
            raise

    @classmethod
    def read_only(cls, home: Path) -> Store:
        return cls._read_only(home)

    @classmethod
    def _read_only(cls, home: Path, *, allow_pending: bool = False) -> Store:
        instance = cls.__new__(cls)
        instance.home = home.resolve()
        if not allow_pending and os.path.lexists(instance.home / "restore.pending"):
            raise FairyError("incomplete_restore", "Restore did not finish; preserve this directory")
        database = instance.home / "workshop.sqlite3"
        deadline = _READ_DEADLINE.get()
        if deadline is None:
            deadline = time.monotonic() + LIMITS.read_deadline_seconds
        instance.connection = read_connection(
            database,
            deadline=deadline,
            busy_seconds=min(LIMITS.sqlite_busy_seconds, LIMITS.read_deadline_seconds),
        )
        instance.connection.row_factory = sqlite3.Row
        try:
            instance.connection.execute("PRAGMA query_only=ON")
            cls._require_version(instance)
        except BaseException:
            instance.connection.close()
            raise
        instance.read_deadline(None)
        return instance

    def read_deadline(self, deadline: float | None) -> None:
        if not isinstance(self.connection, _ReadConnection):
            raise FairyError("invalid_contract", "A read deadline requires a read-only connection")
        self.connection.deadline = deadline

    def _require_version(self) -> None:
        try:
            columns = self.connection.execute("PRAGMA table_info(metadata)").fetchall()
            if [(r["name"], r["type"], r["notnull"], r["pk"]) for r in columns] != [
                ("version", "INTEGER", 1, 0),
                ("store_id", "TEXT", 1, 0),
                ("model", "TEXT", 1, 0),
            ]:
                raise FairyError("version", "Unsupported store metadata; use a fresh home")
            rows = self.connection.execute(
                "SELECT version, store_id, model, typeof(version) FROM metadata LIMIT 2"
            ).fetchall()
            if len(rows) != 1 or rows[0][0] != STORE_VERSION or rows[0][3] != "integer":
                raise FairyError("version", "Unsupported store version; use a fresh home")
            if (
                self.connection.execute(
                    "SELECT 1 FROM sqlite_master WHERE type IN ('trigger', 'view') LIMIT 1"
                ).fetchone()
                is not None
            ):
                raise FairyError("version", "Unexpected executable schema; use a fresh home")
            self.store_id, self.model = rows[0][1], rows[0][2]
            if (
                not isinstance(self.store_id, str)
                or len(self.store_id) != 32
                or any(c not in "0123456789abcdef" for c in self.store_id)
            ):
                raise FairyError("version", "Invalid logical store identity")
            if self.model != model_identity():
                raise FairyError("version", "Unsupported process model identity")
            tables = {
                row[0] for row in self.connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            if not {"blobs", "graph_commits"}.issubset(tables) or tables.intersection(
                {"events", "assets", "asset_events"}
            ):
                raise FairyError("version", "Unsupported fact schema; use a fresh home")
            for table, expected in {
                "blobs": [("ref", "TEXT", 0, 1), ("data", "BLOB", 1, 0)],
                "graph_commits": [("digest", "TEXT", 0, 1), ("payload", "BLOB", 1, 0)],
            }.items():
                actual = self.connection.execute("PRAGMA table_info(" + table + ")").fetchall()
                if [(r["name"], r["type"], r["notnull"], r["pk"]) for r in actual] != expected:
                    raise FairyError("version", "Unsupported fact schema; use a fresh home")
        except sqlite3.DatabaseError as exc:
            code = getattr(exc, "sqlite_errorcode", 0) & 0xFF
            if code in {sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB}:
                raise FairyError("version", "Unreadable store metadata; use a fresh home") from exc
            raise

    def _initialize(self) -> None:
        with self.transaction():
            for statement in (
                (
                    "CREATE TABLE metadata (version INTEGER NOT NULL, "
                    "store_id TEXT NOT NULL, model TEXT NOT NULL)"
                ),
                "CREATE TABLE blobs (ref TEXT PRIMARY KEY, data BLOB NOT NULL)",
                "CREATE TABLE graph_commits (digest TEXT PRIMARY KEY, payload BLOB NOT NULL)",
                (
                    "CREATE TABLE search_projection (id INTEGER PRIMARY KEY CHECK (id = 1), "
                    "epoch TEXT NOT NULL, generation INTEGER NOT NULL, profile TEXT NOT NULL, "
                    "table_name TEXT NOT NULL, lance_version INTEGER NOT NULL, updated TEXT NOT NULL)"
                ),
            ):
                self.connection.execute(statement)
            self.connection.execute(
                "INSERT INTO metadata VALUES (?, ?, ?)", (STORE_VERSION, self.store_id, self.model)
            )
            self._replace_indexes(GraphHistory(self.store_id, {}))

    def catalog(self, *, budget: Budget | None = None, deadline: float | None = None) -> dict[str, Commit]:
        budget = Budget() if budget is None else budget
        sqlite_source(self.home / "workshop.sqlite3")
        self._require_version()
        commits: dict[str, Commit] = {}
        nonces: set[str] = set()
        cache = _operation_commits(budget)
        for row in self.connection.execute("SELECT digest, length(payload) FROM graph_commits"):
            if deadline is not None and time.monotonic() >= deadline:
                raise FairyError("deadline", "History verification exceeded its deadline")
            size = row[1]
            if type(size) is not int or size > LIMITS.commit_bytes:
                raise FairyError("read_budget", "Commit exceeds its declared byte budget")
            budget.charge_once("read_commit_bytes", ("commit", row[0]), size)
            payload = self.connection.execute(
                "SELECT payload FROM graph_commits WHERE digest = ?", (row[0],)
            ).fetchone()
            if payload is None or not isinstance(payload[0], bytes):
                raise FairyError("integrity_failure", "Commit bytes are unavailable")
            try:
                cached = None if cache is None else cache.get(payload[0])
                commit = parse_commit(payload[0] if cached is None else cached, read_budget=budget)
            except FairyError as exc:
                if budget.exhausted or exc.code == "deadline":
                    raise
                raise FairyError(
                    "integrity_failure", "Stored batch does not satisfy its sealed contract"
                ) from exc
            body = commit.value("store", "nonce")
            if (
                commit.digest != row[0]
                or commit.payload_bytes != payload[0]
                or body["store"] != self.store_id
                or body["nonce"] in nonces
            ):
                raise FairyError("integrity_failure", "Stored batch identity does not match its bytes")
            nonces.add(body["nonce"])
            if cache is not None:
                cache.remember(payload[0], commit)
            commits[commit.digest] = commit
        return commits

    def graph(self, *, check_indexes: bool = True, owners: Iterable[Owner] | None = None) -> GraphHistory:
        with _read_operation() as (budget, deadline):
            previous = self.connection.deadline if isinstance(self.connection, _ReadConnection) else None
            if isinstance(self.connection, _ReadConnection):
                self.connection.deadline = deadline
            try:
                commits = self.catalog(budget=budget, deadline=deadline)
                if owners is None:
                    history = GraphHistory(self.store_id, commits, budget=budget, deadline=deadline)
                else:
                    requested = capture_heads(commits, [owner.value() for owner in owners], budget=budget)
                    history = select_history(self.store_id, commits, requested, budget, deadline=deadline)
                self.verify_roots(history, budget=budget, deadline=deadline)
                if check_indexes:
                    self.check_indexes(commits, budget=budget)
                return history
            finally:
                if isinstance(self.connection, _ReadConnection):
                    self.connection.deadline = previous

    def check_indexes(self, commits: dict[str, Commit], *, budget: Budget | None = None) -> None:
        try:
            for table, rows in self._locator_rows(commits, budget=budget).items():
                columns = self.connection.execute("PRAGMA table_info(" + table + ")").fetchall()
                if [(row["name"], row["type"], row["notnull"], row["pk"]) for row in columns] != list(
                    _INDEX_SCHEMA[table]
                ):
                    raise FairyError(
                        "integrity_failure",
                        "Derived index schema is invalid; explicit rebuilding is required",
                    )
                count = self.connection.execute("SELECT count(*) FROM " + table).fetchone()[0]  # noqa: S608 - fixed registry identifiers only.
                _work(budget, count)
                if count != len(rows):
                    raise FairyError("integrity_failure", "Derived graph indexes disagree with sealed facts")
                actual = [tuple(row) for row in self.connection.execute("SELECT * FROM " + table)]  # noqa: S608 - identifiers are exclusively the fixed index registry.
                if set(actual) != set(rows) or len(actual) != len(rows):
                    raise FairyError("integrity_failure", "Derived graph indexes disagree with sealed facts")
        except sqlite3.DatabaseError as exc:
            raise FairyError(
                "integrity_failure", "Derived indexes are unavailable; explicit rebuilding is required"
            ) from exc

    def _index_rows(self, history: GraphHistory) -> dict[str, list[tuple[Any, ...]]]:
        return self._locator_rows(history.commits(), budget=history.budget)

    def _locator_rows(
        self, commits: dict[str, Commit], *, budget: Budget | None = None
    ) -> dict[str, list[tuple[Any, ...]]]:
        rows: dict[str, list[tuple[Any, ...]]] = {name: [] for name in _INDEX_SCHEMA}
        latest: dict[tuple[bytes, str], tuple[int, bytes | None]] = {}
        for identity, commit in commits.items():
            body = commit.value()
            _work(budget, _commit_work(body))
            seqs = {
                canonical(f["owner"]): f["next_seq"] for f in body["footprints"] if f["access"] == "write"
            }
            for owner, seq in seqs.items():
                rows["graph_owner_entries"].append((owner, seq, identity))
            for record in body["records"]:
                rows["graph_records"].append(
                    (identity, record["key"], canonical(record["owner"]), record["kind"])
                )
            for relation in body["relations"]:
                endpoints = tuple(
                    canonical(expand_reference(relation[field], self.store_id, identity))
                    for field in ("anchor", "source", "target")
                )
                rows["graph_relations"].append((identity, relation["key"], relation["kind"], *endpoints))
            for head in body["heads"]:
                key = (canonical(head["owner"]), head["slot"])
                if seqs[key[0]] > latest.get(key, (0, None))[0]:
                    value = (
                        None
                        if head["next"] is None
                        else canonical(expand_reference(head["next"], self.store_id, identity))
                    )
                    latest[key] = (seqs[key[0]], value)
        rows["graph_heads"] = [
            (owner, slot, value) for (owner, slot), (_seq, value) in latest.items() if value is not None
        ]
        return rows

    def _replace_indexes(self, history: GraphHistory) -> dict[str, int]:
        rows = self._index_rows(history)
        for table, fields in _INDEX_SCHEMA.items():
            columns = [
                f'"{name}" {kind}' + (" NOT NULL" if required else "") for name, kind, required, _pk in fields
            ]
            primary = [
                f'"{name}"' for name, _kind, _required, pk in sorted(fields, key=lambda field: field[3]) if pk
            ]
            schema = "(" + ",".join([*columns, "PRIMARY KEY(" + ",".join(primary) + ")"]) + ")"
            self.connection.execute("DROP TABLE IF EXISTS " + table)
            self.connection.execute("CREATE TABLE " + table + schema)
            for row in rows[table]:
                self.connection.execute(
                    "INSERT INTO " + table + " VALUES (" + ",".join("?" for _ in row) + ")",  # noqa: S608 - identifiers come only from the trusted index schema registry; row values are bound.
                    row,
                )
        return {name: len(values) for name, values in rows.items()}

    def rebuild_indexes(self) -> dict[str, int]:
        with self.transaction():
            history = self.graph(check_indexes=False)
            counts = self._replace_indexes(history)
            self.graph()
        return counts

    def commit(self, build: Callable[[GraphHistory], Commit], *, authority: CommitAuthority) -> Commit:
        with _read_operation() as (budget, deadline), self.transaction():
            catalog = self.catalog(budget=budget, deadline=deadline)
            self.check_indexes(catalog, budget=budget)
            requested = capture_heads(
                catalog,
                [owner.value() for owner in authority.read_owners | authority.write_owners],
                budget=budget,
            )
            history = select_history(
                self.store_id, catalog, requested, budget, roots=tuple(authority.records), deadline=deadline
            )
            candidate = build(history)
            if not isinstance(candidate, Commit):
                raise FairyError("invalid", "Command admission must produce a sealed batch")
            parsed = parse_commit(candidate)
            if parsed.payload_bytes != candidate.payload_bytes:
                raise FairyError("invalid", "The admitted batch must already have canonical sealed bytes")
            candidate = parsed
            body = candidate.value()
            if body["store"] != self.store_id:
                raise FairyError("invalid", "Batch belongs to another logical store")
            validate_authority(candidate, authority, history)
            sealed = history.commits()
            if candidate.digest in catalog:
                return candidate
            if not any(footprint["access"] == "write" for footprint in body["footprints"]):
                raise FairyError("invalid", "A fact commit requires a write participant")
            for stored in catalog.values():
                if stored.value("nonce")["nonce"] == body["nonce"]:
                    raise FairyError("conflict", "An occurrence identity cannot be reused")
            for footprint in body["footprints"]:
                if footprint["expected_head"] != history.head(footprint["owner"]):
                    raise FairyError("conflict", "An owner changed; inspect before retrying")
            updated = GraphHistory(
                self.store_id, {**sealed, candidate.digest: candidate}, budget=budget, deadline=deadline
            )
            self.verify_roots(updated, budget=budget, deadline=deadline)
            old_rows = self._locator_rows(catalog, budget=budget)
            new_rows = self._locator_rows({**catalog, candidate.digest: candidate}, budget=budget)
            self.connection.execute(
                "INSERT INTO graph_commits VALUES (?, ?)", (candidate.digest, candidate.payload_bytes)
            )
            for table in ("graph_owner_entries", "graph_records", "graph_relations"):
                existing = set(old_rows[table])
                for row in new_rows[table]:
                    if row not in existing:
                        self.connection.execute(
                            "INSERT INTO " + table + " VALUES (" + ",".join("?" for _ in row) + ")",  # noqa: S608 - the table is a literal index name; values remain bound.
                            row,
                        )
            for head in body["heads"]:
                self.connection.execute(
                    "DELETE FROM graph_heads WHERE owner = ? AND slot = ?",
                    (canonical(head["owner"]), head["slot"]),
                )
            for row in new_rows["graph_heads"]:
                if (row[0], row[1]) in {(canonical(h["owner"]), h["slot"]) for h in body["heads"]}:
                    self.connection.execute("INSERT INTO graph_heads VALUES (?, ?, ?)", row)
        return candidate

    def verify_roots(
        self,
        history: GraphHistory | list[dict[str, Any]],
        *,
        deadline: float | None = None,
        budget: Budget | None = None,
        relations: list[dict[str, Any]] | None = None,
        resolve: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
        history_at: Callable[[list[dict[str, Any]]], GraphHistory] | None = None,
        commit_at: Callable[[str], Commit] | None = None,
    ) -> tuple[list[str], list[dict[str, Any]]]:
        from astrofairy._documents import select  # noqa: PLC0415 - document archive is an independent owner.
        from astrofairy._record_codecs import CodecContext, codec_kinds, direct_blob_refs, verify_record  # noqa: PLC0415 - codecs share verified history and local reads.

        if deadline is None and isinstance(history, GraphHistory):
            deadline = history.deadline
        if budget is None and isinstance(history, GraphHistory):
            budget = history.budget
        if budget is None:
            budget = Budget()

        records = history.records() if isinstance(history, GraphHistory) else history
        resolver: Callable[[dict[str, Any]], dict[str, Any]]
        if isinstance(history, GraphHistory):
            resolver = history.record
        elif resolve is not None:
            resolver = resolve
        else:
            indexed = {canonical(item["ref"]): item for item in records}

            def local_resolve(reference: dict[str, Any]) -> dict[str, Any]:
                item = indexed.get(canonical(reference))
                if item is None:
                    raise FairyError(
                        "integrity_failure", "Codec reference is absent from its verified context"
                    )
                return item

            resolver = local_resolve

        if isinstance(history, GraphHistory):
            verified_history = history
            sealed = verified_history.commits()

            def source_history(heads: list[dict[str, Any]]) -> GraphHistory:
                return select_history(verified_history.store_id, sealed, heads, budget, deadline=deadline)

            def source_commit(identity: str) -> Commit:
                return sealed[identity]

            history_at = source_history
            commit_at = source_commit
        read_blobs: dict[str, bytes] = {}

        def read_blob(reference: str) -> bytes:
            if deadline is not None and time.monotonic() >= deadline:
                raise FairyError("deadline", "Codec read exceeded its operation deadline")
            budget.charge("read_records_and_relations", 0)
            if reference not in read_blobs:
                read_blobs[reference] = self.read_blob(reference, budget=budget, deadline=deadline)
            return read_blobs[reference]

        context = CodecContext(read_blob, resolver, self.home, history_at, commit_at, budget, deadline)
        _work(budget, len(records))
        kinds = codec_kinds()
        coded = {canonical(record["ref"]): record["ref"] for record in records if record["kind"] in kinds}
        roles: dict[bytes, list[dict[str, Any]]] = {}
        if isinstance(history, GraphHistory):
            for identity, reference in coded.items():
                roles[identity] = history.relations(anchor=reference)
        elif coded:
            for relation in relations or []:
                _work(budget)
                anchor = canonical(relation["anchor"])
                if anchor in coded:
                    roles.setdefault(anchor, []).append(relation)

        blobs: set[str] = set()
        documents: dict[bytes, dict[str, Any]] = {}
        for record in records:
            _work(budget)
            if deadline is not None and time.monotonic() >= deadline:
                raise FairyError("deadline", "Root verification exceeded its read deadline")
            if record["kind"] in kinds:
                verify_record(record, roles.get(canonical(record["ref"]), []), context)
            definition = _model()["kinds"]["records"][record["kind"]]
            for value in direct_blob_refs(record):
                if value not in blobs:
                    self.hash_ref(value, deadline=deadline, budget=budget)
                    blobs.add(value)
            if (
                record["kind"] in {"content", "member", "output"}
                and self.length(record["value"]["ref"]) != record["value"]["bytes"]
            ):
                raise FairyError("integrity_failure", "Content length differs from its immutable descriptor")
            for field, schema in definition["value_schema"].get("properties", {}).items():
                if schema.get("$ref") == "#/$defs/Member" and field in record["value"]:
                    member = member_value(record["value"][field])
                    if self.length(member["ref"]) != member["bytes"]:
                        raise FairyError(
                            "integrity_failure", "Embedded member disagrees with its captured content"
                        )
            for path in definition["authenticated_document_fields"]:
                root = record["value"][path]
                content_ref(root)
                with select(
                    self.home, root, task=record["value"]["source"], deadline=deadline, budget=budget
                ) as (
                    _node,
                    audited,
                ):
                    handle = {key: audited[key] for key in ("document", "task", "bytes")}
                documents[canonical(handle)] = handle
        blobs.update(read_blobs)
        return sorted(blobs), [documents[key] for key in sorted(documents)]

    def close(self) -> None:
        self.connection.close()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        try:
            self.connection.execute("BEGIN IMMEDIATE")
        except sqlite3.Error as exc:
            raise _transaction_failure(exc, stage="begin", certainty="not_committed") from exc
        try:
            yield
        except BaseException as exc:
            certainty = "not_committed"
            rollback: dict[str, Any] = {}
            try:
                self.connection.execute("ROLLBACK")
            except sqlite3.Error as retry:
                certainty = "unknown"
                rollback = {
                    "sqlite_code": getattr(retry, "sqlite_errorcode", None),
                    "sqlite_name": getattr(retry, "sqlite_errorname", None),
                }
            else:
                rollback = {"state": "rolled_back"}
            if isinstance(exc, FairyError):
                details = dict(exc.details or {})
                details.setdefault("commit", certainty)
                details.setdefault("committed", False if certainty == "not_committed" else "unknown")
                details.setdefault("rollback", rollback)
                raise _CoreError(
                    exc.code,
                    exc.message,
                    details=details,
                    controls={"committed": False if certainty == "not_committed" else "unknown"},
                ) from exc
            if isinstance(exc, sqlite3.Error):
                raise _transaction_failure(exc, stage="body", certainty=certainty, rollback=rollback) from exc
            raise
        try:
            self.connection.execute("COMMIT")
        except sqlite3.Error as exc:
            active = self.connection.in_transaction
            certainty = "not_committed" if active else "unknown"
            commit_rollback: dict[str, Any] = {}
            if active:
                try:
                    self.connection.execute("ROLLBACK")
                except sqlite3.Error as retry:
                    certainty = "unknown"
                    commit_rollback = {
                        "sqlite_code": getattr(retry, "sqlite_errorcode", None),
                        "sqlite_name": getattr(retry, "sqlite_errorname", None),
                    }
                else:
                    commit_rollback = {"state": "rolled_back"}
            raise _transaction_failure(
                exc, stage="commit", certainty=certainty, rollback=commit_rollback
            ) from exc

    def put(self, data: bytes) -> str:
        if len(data) > LIMITS.blob_bytes:
            raise FairyError("limit", "Content exceeds the blob budget")
        ref = digest(data)
        self.connection.execute("INSERT OR IGNORE INTO blobs VALUES (?, ?)", (ref, data))
        return ref

    def get(self, ref: str) -> bytes:
        with _read_operation() as (budget, deadline):
            return self.read_blob(ref, budget=budget, deadline=deadline)

    def _blob_value(self, ref: str) -> bytes:
        row = self.connection.execute("SELECT data FROM blobs WHERE ref = ?", (ref,)).fetchone()
        if row is None:
            raise FairyError("missing", "Unknown content reference")
        data = bytes(row[0])
        if digest(data) != ref:
            raise FairyError("integrity", "Stored content digest does not match")
        return data

    def read_blob(self, ref: str, *, budget: Budget, deadline: float | None = None) -> bytes:
        content_ref(ref)
        previous = self.connection.deadline if isinstance(self.connection, _ReadConnection) else None
        if isinstance(self.connection, _ReadConnection) and deadline is not None:
            self.connection.deadline = deadline if previous is None else min(previous, deadline)
        try:
            size = self.length(ref)
            if size > LIMITS.blob_bytes:
                raise FairyError("limit", "Verified blob exceeds its declared byte budget")
            self.hash_ref(ref, deadline=deadline, budget=budget)
            data = self._blob_value(ref)
            if deadline is not None and time.monotonic() >= deadline:
                raise FairyError("deadline", "Blob read exceeded its operation deadline")
            return data
        finally:
            if isinstance(self.connection, _ReadConnection):
                self.connection.deadline = previous

    def length(self, ref: str) -> int:
        row = self.connection.execute("SELECT length(data) FROM blobs WHERE ref = ?", (ref,)).fetchone()
        if row is None:
            raise FairyError("missing", "Unknown content reference")
        return int(row[0])

    def hash_ref(self, ref: str, *, deadline: float | None = None, budget: Budget | None = None) -> str:
        row = self.connection.execute(
            "SELECT rowid, length(data) FROM blobs WHERE ref = ?", (ref,)
        ).fetchone()
        if row is None:
            raise FairyError("missing", "Unknown content reference")
        digest_state = hashlib.sha256()
        size = 0
        if budget is not None:
            budget.charge_once("read_commit_bytes", ("blob", ref), int(row[1]))
            _work(budget)
        with self.connection.blobopen("blobs", "data", int(row[0]), readonly=True) as blob:
            while chunk := blob.read(LIMITS.stream_chunk_bytes):
                if deadline is not None and time.monotonic() >= deadline:
                    raise FairyError("deadline", "Content verification exceeded its read deadline")
                size += len(chunk)
                _work(budget)
                digest_state.update(chunk)
        if size != int(row[1]) or digest_state.hexdigest() != ref:
            raise FairyError("integrity", "Stored content digest does not match")
        return ref

    def projection(self) -> dict[str, Any] | None:
        row = self.connection.execute("SELECT * FROM search_projection WHERE id = 1").fetchone()
        return None if row is None else dict(row)

    def set_projection(
        self,
        *,
        epoch: str,
        generation: int,
        profile: str,
        table_name: str,
        lance_version: int,
    ) -> None:
        self.connection.execute(
            "INSERT OR REPLACE INTO search_projection"
            "(id, epoch, generation, profile, table_name, lance_version, updated) "
            "VALUES (1, ?, ?, ?, ?, ?, ?)",
            (
                epoch,
                generation,
                profile,
                table_name,
                lance_version,
                datetime.now(UTC).isoformat(),
            ),
        )

    def hash_file(self, path: Path, *, limit: int = MAX_CONTENT_BYTES) -> tuple[str, int]:
        digest_state = hashlib.sha256()
        size = 0
        with path.open("rb") as source:
            while chunk := source.read(STREAM_CHUNK_BYTES):
                size += len(chunk)
                if size > limit:
                    raise FairyError("limit", "Content exceeds its byte budget")
                digest_state.update(chunk)
        return digest_state.hexdigest(), size

    def put_file(self, path: Path, *, limit: int = MAX_CONTENT_BYTES) -> tuple[str, int]:
        if self.connection.in_transaction:
            return self._put_file(path, limit)
        with self.transaction():
            return self._put_file(path, limit)

    def _put_file(self, path: Path, limit: int) -> tuple[str, int]:
        descriptor, temporary = tempfile.mkstemp(prefix=".capture-", dir=self.home)
        digest_state = hashlib.sha256()
        size = 0
        try:
            with os.fdopen(descriptor, "wb") as output, path.open("rb") as source:
                while chunk := source.read(STREAM_CHUNK_BYTES):
                    size += len(chunk)
                    if size > limit:
                        raise FairyError("limit", "Content exceeds its byte budget")
                    digest_state.update(chunk)
                    output.write(chunk)
                output.flush()
                os.fsync(output.fileno())
            ref = digest_state.hexdigest()
            existing = self.connection.execute(
                "SELECT rowid, length(data) FROM blobs WHERE ref = ?", (ref,)
            ).fetchone()
            if existing is None:
                self.connection.execute("INSERT INTO blobs(ref, data) VALUES (?, zeroblob(?))", (ref, size))
                row = self.connection.execute("SELECT rowid FROM blobs WHERE ref = ?", (ref,)).fetchone()
                if row is None:
                    raise FairyError("integrity", "Captured content row was not created")
                rowid = int(row[0])
            else:
                if int(existing[1]) != size:
                    raise FairyError("integrity", "Stored content length does not match its digest")
                rowid = int(existing[0])
            with (
                Path(temporary).open("rb") as source,
                self.connection.blobopen("blobs", "data", rowid) as target,
            ):
                while chunk := source.read(STREAM_CHUNK_BYTES):
                    target.write(chunk)
            return ref, size
        finally:
            Path(temporary).unlink(missing_ok=True)

    def copy_to_file(self, ref: str, target: Path) -> int:
        target = native_path(target)
        content_ref(ref)
        row = self.connection.execute(
            "SELECT rowid, length(data) FROM blobs WHERE ref = ?", (ref,)
        ).fetchone()
        if row is None:
            raise FairyError("missing", "Unknown content reference")
        size = int(row[1])
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        descriptor, temporary = tempfile.mkstemp(prefix=".copy-", dir=target.parent)
        digest_state = hashlib.sha256()
        try:
            with (
                os.fdopen(descriptor, "wb") as output,
                self.connection.blobopen("blobs", "data", row[0], readonly=True) as source,
            ):
                while chunk := source.read(STREAM_CHUNK_BYTES):
                    digest_state.update(chunk)
                    output.write(chunk)
                output.flush()
                os.fsync(output.fileno())
            if digest_state.hexdigest() != ref:
                raise FairyError("integrity", "Copied content digest does not match")
            Path(temporary).chmod(0o600)
            Path(temporary).replace(target)
            target.chmod(0o600)
            return size
        finally:
            Path(temporary).unlink(missing_ok=True)
