from __future__ import annotations

import copy
import os
import sqlite3
import stat
import tempfile
import time
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from threading import Barrier
from typing import Any
from unittest.mock import patch

from astrofairy._contracts import canonical
from astrofairy._errors import FairyError
from astrofairy._graph import Commit, CommitAuthority, Owner, library_slot, model_identity, parse_commit
from astrofairy._limits import LIMITS, Budget
from astrofairy._store import STORE_VERSION, Store
from astrofairy.tests._process_support import change, record, relation, save, start_records
from astrofairy.tests.test_delivery_hardening import _CommitProxy


class _InsertFault(_CommitProxy):
    def __init__(self, connection: sqlite3.Connection, table: str) -> None:
        super().__init__(connection)
        self.table = table

    def execute(self, sql: str, *parameters: Any) -> sqlite3.Cursor:
        if sql.startswith("INSERT INTO " + self.table + " "):
            raise sqlite3.OperationalError("controlled graph insert failure")
        return super().execute(sql, *parameters)


def authority(*owners: Owner, writer: str = "plan", read: tuple[Owner, ...] = ()) -> CommitAuthority:
    return CommitAuthority(frozenset({writer}), frozenset(read), frozenset(owners))


def intent_batch(store: Store, owner: Owner, *, key: str = "intent") -> dict[str, Any]:
    head = store.graph().head(owner.value())
    return {
        "format": 1,
        "model": model_identity(),
        "store": store.store_id,
        "nonce": uuid.uuid4().hex,
        "footprints": [
            {
                "owner": owner.value(),
                "access": "write",
                "expected_head": head,
                "next_seq": 1 if head is None else head["seq"] + 1,
            }
        ],
        "records": [
            {
                "key": key,
                "owner": owner.value(),
                "kind": "intent",
                "format": 1,
                "value": {"key": key, "intention": "Inspect a fixed observation"},
            }
        ],
        "relations": [],
        "heads": [],
    }


class ProcessGraphTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name) / "home"
        self.store = Store(self.home)
        self.addCleanup(self.store.close)
        self.owner = Owner("task", uuid.uuid4().hex)

    def save(self, body: dict[str, Any], *, writer: str = "plan") -> Commit:
        return self.store.commit(
            lambda _history: parse_commit(body), authority=authority(self.owner, writer=writer)
        )

    def test_commit_field_projection_preserves_sealed_bytes_and_copy_isolation(self) -> None:
        commit = self.save(intent_batch(self.store, self.owner))
        complete = commit.value()
        payload, identity = commit.payload_bytes, commit.digest
        selected = commit.value("footprints", "records")
        self.assertEqual(selected, {key: complete[key] for key in ("footprints", "records")})
        selected["footprints"][0]["owner"].clear()
        selected["records"][0]["value"].clear()
        self.assertEqual(commit.value(), complete)
        self.assertEqual((commit.payload_bytes, commit.digest), (payload, identity))

    def test_cached_parse_keeps_work_accounting_without_copying_the_body(self) -> None:
        commit = self.save(intent_batch(self.store, self.owner))
        complete = commit.value()
        expected = 1 + sum(len(complete[key]) for key in ("footprints", "records", "relations", "heads"))
        budget = Budget()
        with patch.object(Commit, "value", side_effect=AssertionError("Copied the cached body")):
            self.assertIs(parse_commit(commit, read_budget=budget), commit)
        self.assertEqual(budget.snapshot()["read_records_and_relations"], expected)
        budget.exhausted = True
        with self.assertRaises(FairyError) as exhausted:
            parse_commit(commit, read_budget=budget)
        self.assertEqual(exhausted.exception.code, "limit")

    def test_fixed_history_does_not_copy_unselected_commit_bodies(self) -> None:
        own = self.save(intent_batch(self.store, self.owner))
        foreign = Owner("task", uuid.uuid4().hex)
        other = self.store.commit(
            lambda _history: parse_commit(intent_batch(self.store, foreign)),
            authority=authority(foreign),
        )
        history = self.store.graph()
        requested = [{"owner": self.owner.value(), "head": history.head(self.owner.value())}]
        original = Commit.value
        calls = []

        def tracked(commit: Commit, *fields: str) -> dict[str, Any]:
            calls.append((commit.digest, fields))
            return original(commit, *fields)

        budget = Budget()
        with patch.object(Commit, "value", tracked):
            fixed = history.close(requested, budget)
        self.assertNotIn((other.digest, ()), calls)
        self.assertIn((other.digest, ("footprints",)), calls)
        self.assertEqual(set(fixed.commits()), {own.digest})
        self.assertEqual(fixed.head(self.owner.value()), requested[0]["head"])
        self.assertIs(fixed.budget, budget)
        budget.exhausted = True
        with self.assertRaises(FairyError) as exhausted:
            history.close(requested, budget)
        self.assertEqual(exhausted.exception.code, "limit")

    def test_fixed_history_checks_deadline_before_copying_any_commit(self) -> None:
        self.save(intent_batch(self.store, self.owner))
        history = self.store.graph()
        requested = [{"owner": self.owner.value(), "head": history.head(self.owner.value())}]
        with (
            patch("astrofairy._graph.time.monotonic", return_value=time.monotonic() + 100),
            patch.object(Commit, "value", autospec=True, side_effect=Commit.value) as copied,
            self.assertRaises(FairyError) as expired,
        ):
            history.close(requested, Budget())
        self.assertEqual(expired.exception.code, "deadline")
        self.assertEqual(copied.call_count, 0)

    def test_new_identity_and_schema_have_one_fact_authority(self) -> None:
        self.assertEqual(STORE_VERSION, 11)
        row = self.store.connection.execute("SELECT * FROM metadata").fetchone()
        self.assertEqual(tuple(row), (11, self.store.store_id, model_identity()))
        tables = {
            r[0] for r in self.store.connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        self.assertTrue(
            {
                "blobs",
                "graph_commits",
                "graph_owner_entries",
                "graph_records",
                "graph_relations",
                "graph_heads",
            }.issubset(tables)
        )
        self.assertFalse(tables.intersection({"events", "assets", "asset_events"}))
        for name in ("events", "append", "tasks"):
            self.assertFalse(hasattr(self.store, name))
        database = (self.home / "workshop.sqlite3").stat()
        self.assertTrue(stat.S_ISREG(database.st_mode))
        if os.name == "nt":
            self.assertFalse(database.st_file_attributes & stat.FILE_ATTRIBUTE_READONLY)
        else:
            self.assertEqual(stat.S_IMODE(database.st_mode), 0o600)

    def test_occurrences_canonical_replay_and_same_body_have_distinct_identity(self) -> None:
        body = intent_batch(self.store, self.owner)
        first = self.save(body)
        self.assertEqual(self.save(body), first)
        other = intent_batch(self.store, self.owner)
        second = self.save(other)
        self.assertNotEqual(first.reference("intent"), second.reference("intent"))
        self.assertEqual(first.value()["records"], second.value()["records"])
        self.assertEqual(self.store.graph().head(self.owner.value()), {"seq": 2, "commit": second.digest})
        other["nonce"] = body["nonce"]
        other["footprints"][0].update(expected_head={"seq": 2, "commit": second.digest}, next_seq=3)
        with self.assertRaises(FairyError):
            self.save(other)
        self.assertEqual(len(self.store.graph().sealed()), 2)

    def test_cross_batch_endpoint_kind_owner_and_old_anchor_fail_atomically(self) -> None:
        first = self.save(intent_batch(self.store, self.owner))
        valid = intent_batch(self.store, self.owner, key="revised")
        valid["relations"] = [
            {
                "key": "revision",
                "kind": "intent.revises",
                "format": 1,
                "anchor": {"local": "revised"},
                "source": {"local": "revised"},
                "target": first.reference("intent").value(),
                "value": {},
            }
        ]
        for field, replacement in [
            ("target", {"store": "0" * 32, "commit": first.digest, "key": "intent"}),
            ("target", {"store": self.store.store_id, "commit": "0" * 64, "key": "intent"}),
            ("target", {"store": self.store.store_id, "commit": first.digest, "key": "absent"}),
            ("anchor", first.reference("intent").value()),
        ]:
            bad = copy.deepcopy(valid)
            bad["relations"][0][field] = replacement
            with self.subTest(field=field, change=replacement), self.assertRaises(FairyError):
                self.save(bad)
            self.assertEqual(len(self.store.graph().sealed()), 1)
        revised = self.save(valid)
        self.assertEqual(self.store.graph().relations()[0]["target"], first.reference("intent").value())
        self.assertEqual(self.store.graph().relations()[0]["anchor"], revised.reference("revised").value())

    def test_two_connections_conflict_and_read_only_footprint_does_not_advance(self) -> None:
        source = Owner("task", uuid.uuid4().hex)
        raw = intent_batch(self.store, source)
        source_commit = self.store.commit(lambda _h: parse_commit(raw), authority=authority(source))
        body = intent_batch(self.store, self.owner)
        body["footprints"].append(
            {
                "owner": source.value(),
                "access": "read",
                "expected_head": {"seq": 1, "commit": source_commit.digest},
            }
        )
        self.store.commit(lambda _h: parse_commit(body), authority=authority(self.owner, read=(source,)))
        self.assertEqual(self.store.graph().head(source.value()), {"seq": 1, "commit": source_commit.digest})
        stale = intent_batch(self.store, self.owner)
        other = Store(self.home)
        self.addCleanup(other.close)
        newer = intent_batch(other, self.owner)
        other.commit(lambda _h: parse_commit(newer), authority=authority(self.owner))
        with self.assertRaises(FairyError) as caught:
            self.save(stale)
        self.assertEqual(caught.exception.code, "conflict")
        self.assertEqual(len(self.store.graph().sealed()), 3)

    def test_unknown_or_wrong_writer_and_owner_grant_are_rejected(self) -> None:
        body = intent_batch(self.store, self.owner)
        for permit in [
            authority(self.owner, writer="unregistered"),
            authority(self.owner, writer="close"),
            authority(),
        ]:
            with self.subTest(permit=permit), self.assertRaises(FairyError):
                self.store.commit(lambda _h: parse_commit(body), authority=permit)
        self.assertFalse(self.store.graph().sealed())

    def test_index_omissions_refuse_then_explicit_rebuild_restores_same_graph(self) -> None:
        self.save(intent_batch(self.store, self.owner))
        original = self.store.graph().proof()
        for table in ("graph_owner_entries", "graph_records", "graph_relations", "graph_heads"):
            with self.subTest(table=table):
                self.store.connection.execute("DROP TABLE " + table)
                with self.assertRaises(FairyError):
                    self.store.graph()
                self.store.rebuild_indexes()
                self.assertEqual(self.store.graph().proof(), original)
        self.store.connection.execute("DELETE FROM graph_records")
        with self.assertRaises(FairyError):
            self.store.graph()
        self.store.rebuild_indexes()
        self.assertEqual(self.store.graph().proof(), original)
        self.store.connection.execute("UPDATE graph_commits SET payload = ?", (b"{}",))
        with self.assertRaises(FairyError):
            self.store.rebuild_indexes()

    def test_reject_old_or_fake_metadata_without_changing_existing_file_bytes(self) -> None:
        for version in (10, 11):
            home = Path(self.temporary.name) / ("old-" + str(version))
            home.mkdir()
            path = home / "workshop.sqlite3"
            connection = sqlite3.connect(path)
            connection.execute("CREATE TABLE metadata (version INTEGER NOT NULL)")
            connection.execute("INSERT INTO metadata VALUES (?)", (version,))
            connection.commit()
            connection.close()
            before = path.read_bytes()
            with self.assertRaises(FairyError):
                Store(home)
            self.assertEqual(path.read_bytes(), before)
        connection = self.store.connection
        connection.execute("UPDATE metadata SET model = ?", ("0" * 64,))
        path = self.home / "workshop.sqlite3"
        before = path.read_bytes()
        with self.assertRaises(FairyError):
            Store(self.home)
        self.assertEqual(path.read_bytes(), before)

    def test_deleted_nonempty_relation_and_semantic_head_rows_cannot_claim_completeness(self) -> None:
        records, relations, heads = start_records(self.owner)
        self.save(change(self.store, (self.owner,), records, relations, heads), writer="start")
        original = self.store.graph()
        for statement in (
            "DELETE FROM graph_relations WHERE rowid = (SELECT min(rowid) FROM graph_relations)",
            "DELETE FROM graph_heads WHERE rowid = (SELECT min(rowid) FROM graph_heads)",
            "DELETE FROM graph_records WHERE rowid = (SELECT min(rowid) FROM graph_records)",
            "DELETE FROM graph_owner_entries WHERE rowid = (SELECT min(rowid) FROM graph_owner_entries)",
        ):
            with self.subTest(statement=statement):
                self.store.connection.execute(statement)
                with self.assertRaises(FairyError):
                    self.store.graph()
                self.store.rebuild_indexes()
                repaired = self.store.graph()
                self.assertEqual(repaired.proof(), original.proof())
                self.assertEqual(repaired.records(), original.records())
                self.assertEqual(repaired.relations(), original.relations())
                self.assertEqual(
                    repaired.semantic_heads(self.owner.value()), original.semantic_heads(self.owner.value())
                )

    def test_content_root_is_verified_before_commit_and_rolls_back(self) -> None:
        body = intent_batch(self.store, self.owner)
        body["records"] = [
            {
                "key": "content",
                "owner": self.owner.value(),
                "kind": "content",
                "format": 1,
                "value": {"ref": "0" * 64, "bytes": 1},
            }
        ]
        with self.assertRaises(FairyError):
            self.save(body, writer="capture")
        ref = self.store.put(b"source")
        body["records"][0]["value"] = {"ref": ref, "bytes": 6}
        self.save(body, writer="capture")
        self.assertEqual(self.store.get(ref), b"source")
        self.assertEqual(
            canonical(self.store.graph().records()[0]["value"]), canonical({"ref": ref, "bytes": 6})
        )

    def test_every_insert_failure_rolls_back_fact_and_all_derived_rows(self) -> None:
        records, relations, heads = start_records(self.owner)
        body = change(self.store, (self.owner,), records, relations, heads)
        tables = ("graph_commits", "graph_owner_entries", "graph_records", "graph_relations", "graph_heads")
        real = self.store.connection
        for table in tables:
            with self.subTest(table=table):
                self.store.connection = _InsertFault(real, table)
                try:
                    with self.assertRaises(FairyError) as caught:
                        self.save(body, writer="start")
                finally:
                    self.store.connection = real
                self.assertEqual(caught.exception.details["committed"], False)
                self.assertFalse(real.in_transaction)
                for name in tables:
                    self.assertEqual(real.execute("SELECT count(*) FROM " + name).fetchone()[0], 0)  # noqa: S608 - test identifiers are a fixed literal tuple.
        self.save(body, writer="start")
        self.assertEqual(len(self.store.graph().sealed()), 1)

    def test_lost_commit_acknowledgment_preserves_fact_and_unknown(self) -> None:
        body = intent_batch(self.store, self.owner)
        real = self.store.connection
        self.store.connection = _CommitProxy(real, lose_acknowledgment=True)
        try:
            with self.assertRaises(FairyError) as caught:
                self.save(body)
        finally:
            self.store.connection = real
        self.assertEqual(caught.exception.details["committed"], "unknown")
        self.assertEqual(caught.exception.details["transaction"], "commit")
        self.assertEqual(list(self.store.graph().sealed()), [parse_commit(body).digest])
        self.assertEqual(self.save(body), parse_commit(body))

    def test_failed_commit_and_rollback_remain_unknown(self) -> None:
        real = self.store.connection
        body = intent_batch(self.store, self.owner)
        self.store.connection = _CommitProxy(real, fail_commit_and_rollback=True)
        try:
            with self.assertRaises(FairyError) as caught:
                self.save(body)
        finally:
            self.store.connection = real
            if real.in_transaction:
                real.execute("ROLLBACK")
        self.assertEqual(caught.exception.details["committed"], "unknown")
        self.assertIn("rollback", caught.exception.details)
        self.assertFalse(self.store.graph().sealed())

    def test_simultaneous_connections_have_exactly_one_cas_winner(self) -> None:
        first = intent_batch(self.store, self.owner)
        second = copy.deepcopy(first)
        second["nonce"] = uuid.uuid4().hex
        barrier = Barrier(2)

        def compete(body: dict[str, Any]) -> str:
            connection = Store(self.home)
            try:
                barrier.wait(timeout=10)
                try:
                    connection.commit(lambda _h: parse_commit(body), authority=authority(self.owner))
                except FairyError as exc:
                    return exc.code
                return "committed"
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(compete, body) for body in (first, second)]
            self.assertCountEqual(
                [future.result(timeout=20) for future in futures], ["committed", "conflict"]
            )
        self.assertEqual(len(self.store.graph().sealed()), 1)

    def test_historical_ref_grant_cannot_override_same_task_rule(self) -> None:
        source = Owner("task", uuid.uuid4().hex)
        old = save(self.store, intent_batch(self.store, source), writers=("plan",), write=(source,))
        latest = save(self.store, intent_batch(self.store, source), writers=("plan",), write=(source,))
        body = intent_batch(self.store, self.owner)
        body["relations"] = [
            {
                "key": "old",
                "kind": "intent.revises",
                "format": 1,
                "anchor": {"local": "intent"},
                "source": {"local": "intent"},
                "target": old.reference("intent").value(),
                "value": {},
            }
        ]
        # Same-task is independent of the exact-record grant.
        with self.assertRaises(FairyError):
            save(self.store, body, writers=("plan",), write=(self.owner,), refs=(old.reference("intent"),))
        self.assertEqual(self.store.graph().head(source.value()), {"seq": 2, "commit": latest.digest})
        local = intent_batch(self.store, source, key="revision")
        local["relations"] = [
            {**body["relations"][0], "anchor": {"local": "revision"}, "source": {"local": "revision"}}
        ]
        saved = save(self.store, local, writers=("plan",), write=(source,), refs=(old.reference("intent"),))
        self.assertEqual(self.store.graph().head(source.value()), {"seq": 3, "commit": saved.digest})

    def test_existing_reference_budget_counts_role_occurrences_before_sealing(self) -> None:
        previous = self.save(intent_batch(self.store, self.owner))
        body = change(
            self.store,
            (self.owner,),
            [
                record(self.owner, "feedback", "feedback", {"text": "Two reference uses", "kind": "comment"}),
            ],
            [
                relation(
                    f"basis-{number}", "feedback.based_on", "feedback", previous.reference("intent").value()
                )
                for number in range(2)
            ],
        )
        with (
            patch("astrofairy._graph.Budget", lambda: Budget(replace(LIMITS, commit_existing_refs=1))),
            self.assertRaises(FairyError) as caught,
        ):
            parse_commit(body)
        self.assertEqual(caught.exception.code, "limit")
        self.assertEqual(len(self.store.graph().sealed()), 1)
        with patch("astrofairy._graph.Budget", lambda: Budget(replace(LIMITS, commit_existing_refs=2))):
            self.assertEqual(len(parse_commit(body).value()["relations"]), 2)

    def test_direct_commit_must_already_have_canonical_identity(self) -> None:
        body = intent_batch(self.store, self.owner)
        candidate = parse_commit(body)
        raw = canonical(body) + b" "
        with self.assertRaises(FairyError):
            self.store.commit(lambda _h: Commit(raw), authority=authority(self.owner))
        self.assertFalse(self.store.graph().sealed())
        self.assertEqual(self.save(body), candidate)

    def test_library_head_and_package_content_bind_the_exact_package_value(self) -> None:
        library = Owner("library", "personal")
        package = canonical(
            {
                "format": 2,
                "version": 1,
                "base": None,
                "name": "fixture-guide",
                "scope": "personal",
                "kind": "guide",
                "summary": "Synthetic package",
                "tags": [],
                "content": "Use exact values",
                "evidence": [{"id": "external", "type": "external", "source": "Fixture", "note": "Claim"}],
            }
        )
        ref = self.store.put(package)
        body = change(
            self.store,
            (library,),
            [
                record(library, "content", "content", {"ref": ref, "bytes": len(package)}),
                record(library, "package", "asset.package", {"package_ref": ref, "origin": "proposed"}),
                record(library, "quality", "asset.quality", {"status": "candidate"}),
            ],
            [
                relation("content-link", "asset.package.package_content", "package", {"local": "content"}),
                relation("package-link", "asset.quality.package", "quality", {"local": "package"}),
            ],
            [
                {
                    "owner": library.value(),
                    "slot": library_slot("q", {"package_ref": ref}),
                    "expected": None,
                    "next": {"local": "quality"},
                    "basis": [{"local": "package"}],
                }
            ],
        )
        for field in ("slot", "package_ref"):
            bad = copy.deepcopy(body)
            if field == "slot":
                bad["heads"][0]["slot"] = library_slot("q", {"package_ref": "0" * 64})
            else:
                bad["records"][1]["value"]["package_ref"] = self.store.put(b"Different package")
            with self.subTest(field=field), self.assertRaises(FairyError):
                save(self.store, bad, writers=("package",), write=(library,))
            self.assertFalse(self.store.graph().sealed())
        committed = save(self.store, body, writers=("package",), write=(library,))
        self.assertEqual(
            self.store.graph().semantic_heads(library.value()),
            {body["heads"][0]["slot"]: committed.reference("quality").value()},
        )
