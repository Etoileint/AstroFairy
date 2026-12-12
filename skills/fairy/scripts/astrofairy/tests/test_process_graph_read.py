from __future__ import annotations

import copy
import sqlite3
import tempfile
import time
import unittest
import uuid
from collections import Counter
from contextvars import copy_context
from dataclasses import replace
from pathlib import Path
from typing import Any
from unittest.mock import patch

from astrofairy import GraphRead, _graph
from astrofairy._contracts import canonical
from astrofairy._errors import FairyError
from astrofairy._graph import GraphHistory, Owner, model_identity, parse_commit, select_history, validate
from astrofairy._limits import LIMITS, Budget
from astrofairy._store import Store
from astrofairy.tests._process_support import (
    captured_pair,
    change,
    plan,
    record,
    relation,
    save,
    start,
    start_records,
)


class ProcessGraphReadTests(unittest.TestCase):
    def test_copied_context_cannot_keep_a_completed_operation_commit_cache_alive(self) -> None:
        with _graph._read_operation() as (budget, deadline):
            self.store.catalog(budget=budget, deadline=deadline)
            original = _graph._operation_commits(budget)
            self.assertTrue(original)
            copied = copy_context()
        self.assertFalse(original)

        def later() -> Any:
            with _graph._read_operation() as (shared, expires):
                self.assertIs(shared, budget)
                self.assertEqual(expires, deadline)
                self.store.catalog(budget=shared, deadline=expires)
                active = _graph._operation_commits(shared)
                self.assertTrue(active)
            return active

        released = copied.run(later)
        self.assertFalse(released)
        self.assertFalse(original)
        self.assertIsNotNone(original)
        if original is not None:
            commit = next(iter(self.store.catalog().values()))
            original.remember(commit.payload_bytes, commit)
            self.assertFalse(original)

    def test_operation_commit_reuse_preserves_work_bytes_caps_and_lifetime(self) -> None:
        with _graph._read_operation() as (budget, deadline):
            first = self.store.catalog(budget=budget, deadline=deadline)
            charged = budget.snapshot()
            units = sum(commit.work_units() for commit in first.values())
            second = self.store.catalog(budget=budget, deadline=deadline)
            self.assertTrue(all(second[key] is commit for key, commit in first.items()))
            cache = _graph._operation_commits(budget)
            self.assertIsNotNone(cache)
            self.assertEqual(set(cache or {}), {commit.payload_bytes for commit in first.values()})
            self.assertEqual(
                budget.snapshot()["read_records_and_relations"] - charged["read_records_and_relations"],
                units,
            )
            self.assertEqual(budget.snapshot()["read_commit_bytes"], sum(len(raw) for raw in cache or {}))
            with _graph._read_operation() as (nested, expires):
                self.assertIs(nested, budget)
                self.assertEqual(expires, deadline)
                self.assertIs(_graph._operation_commits(nested), cache)
            self.assertTrue(cache)
            reduced = replace(LIMITS, commit_records=0)
            with (
                patch("astrofairy._graph.LIMITS", reduced),
                patch("astrofairy._graph.Budget", side_effect=lambda: Budget(reduced)),
                self.assertRaises(FairyError),
            ):
                self.store.catalog(budget=budget, deadline=deadline)
        self.assertFalse(cache)
        with _graph._read_operation() as (fresh, expires):
            third = self.store.catalog(budget=fresh, deadline=expires)
            self.assertTrue(all(third[key] is not commit for key, commit in first.items()))
        with self.assertRaises(RuntimeError), _graph._read_operation() as (aborted, expires):
            self.store.catalog(budget=aborted, deadline=expires)
            abandoned = _graph._operation_commits(aborted)
            self.assertTrue(abandoned)
            raise RuntimeError
        self.assertFalse(abandoned)

    def test_operation_commit_reuse_rechecks_current_bytes_identity_and_indexes(self) -> None:
        with _graph._read_operation() as (budget, deadline):
            first = self.store.catalog(budget=budget, deadline=deadline)
            identity, commit = next(iter(first.items()))
            changed = commit.payload_bytes + b" "
            self.store.connection.execute(
                "UPDATE graph_commits SET payload = ? WHERE digest = ?", (changed, identity)
            )
            with self.assertRaises(FairyError) as altered:
                self.store.catalog(budget=budget, deadline=deadline)
            self.assertEqual(altered.exception.code, "integrity_failure")
            self.assertNotIn(changed, _graph._operation_commits(budget) or {})
            self.store.connection.execute(
                "UPDATE graph_commits SET payload = ? WHERE digest = ?", (commit.payload_bytes, identity)
            )
            self.store.connection.execute("DELETE FROM graph_records")
            with self.assertRaises(FairyError) as index:
                self.store.graph()
            self.assertEqual(index.exception.code, "integrity_failure")

    def test_grant_projection_reads_the_verified_record_set_once(self) -> None:
        history = self.store.graph()
        expected = self.read._grant(history)
        with patch.object(history, "records", wraps=history.records) as records:
            actual = self.read._grant(history)
        self.assertEqual(actual, expected)
        self.assertEqual(records.call_count, 1)

    def test_birth_resolution_avoids_unrelated_body_copies_and_owner_revalidation(self) -> None:
        other = Owner("task", uuid.uuid4().hex)
        born = start(self.store, other)
        unrelated = plan(self.store, other, born.reference("agreement"))
        expected = self.read.resolve(self.plan.reference("plan"))
        original_value = _graph.Commit.value
        original_validate = _graph.validate
        copied: list[tuple[str, tuple[str, ...]]] = []
        rechecked: list[dict[str, Any]] = []

        def value(commit: _graph.Commit, *fields: str) -> dict[str, Any]:
            copied.append((commit.digest, fields))
            return original_value(commit, *fields)

        def checked(name: str, item: Any) -> None:
            if name == "Owner" and item == other.value():
                rechecked.append(item)
            original_validate(name, item)

        with (
            patch.object(_graph.Commit, "value", new=value),
            patch("astrofairy._graph.validate", side_effect=checked),
        ):
            actual = self.read.resolve(self.plan.reference("plan"))
        self.assertEqual(actual, expected)
        self.assertEqual(copied.count((unrelated.digest, ())), 1)
        self.assertEqual(rechecked, [])
        actual["value"]["reason"] = "Caller mutation"
        self.assertEqual(self.read.resolve(self.plan.reference("plan")), expected)
        with self.assertRaises(FairyError) as private:
            self.read.resolve(unrelated.reference("plan"))
        self.assertEqual(private.exception.code, "not_found")

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name) / "home"
        self.store = Store(self.home)
        self.addCleanup(self.store.close)
        self.owner = Owner("task", uuid.uuid4().hex)
        self.created = start(self.store, self.owner)
        self.plan = plan(self.store, self.owner, self.created.reference("agreement"))
        self.read = GraphRead.open(self.home, task=self.owner.key)
        self.addCleanup(self.read.close)

    def query(self) -> dict:
        return {"kind": "neighborhood", "roots": [self.plan.reference("plan").value()], "depth": 1}

    def test_public_reader_is_pure_and_returns_exact_closed_shapes(self) -> None:
        before = {path.name: path.read_bytes() for path in self.home.iterdir() if path.is_file()}
        with patch(
            "astrofairy._documents.freeze", side_effect=AssertionError("A pure graph read cannot freeze")
        ):
            frame = self.read.query(self.query())
            value = self.read.resolve(self.plan.reference("plan"), cut=frame["cut"])
        self.assertEqual(set(frame), {"format", "cut", "nodes", "relations", "coverage", "integrity"})
        self.assertEqual(set(value), {"ref", "owner", "kind", "format", "value", "relations"})
        validate("ProcessFrame", frame)
        validate("SafeRecord", value)
        self.assertNotIn("assessment", frame)
        self.assertEqual(
            before, {path.name: path.read_bytes() for path in self.home.iterdir() if path.is_file()}
        )
        self.assertFalse((self.home / "documents.sqlite3").exists())

    def test_missing_home_pending_restore_and_closed_context_do_not_create_a_store(self) -> None:
        absent = self.home.parent / "absent"
        with self.assertRaises(FairyError):
            GraphRead.open(absent, task=self.owner.key)
        self.assertFalse(absent.exists())
        (self.home / "restore.pending").write_bytes(b"pending")
        with self.assertRaises(FairyError):
            self.read.query(self.query())
        with self.assertRaises(FairyError):
            GraphRead.open(self.home, task=self.owner.key)
        (self.home / "restore.pending").unlink()
        self.read.close()
        with self.assertRaises(FairyError):
            self.read.query(self.query())

    def test_unknown_query_fields_refs_roles_and_conflicting_heads_fail_closed(self) -> None:
        for query in [
            {},
            {"kind": "whole-home"},
            {**self.query(), "scope": "team"},
            {**self.query(), "depth": True},
            {**self.query(), "roles": ["invented.role"]},
            {**self.query(), "roots": self.query()["roots"] * 2},
        ]:
            with self.subTest(query=query), self.assertRaises(FairyError) as caught:
                self.read.query(query)
            self.assertEqual(caught.exception.code, "invalid_query")
        with self.assertRaises(FairyError) as caught:
            self.read.resolve({"local": "plan"})
        self.assertEqual(caught.exception.code, "invalid_ref")
        frame = self.read.query(self.query())
        for cut in [
            dict(frame["cut"], extra=True),
            dict(frame["cut"], model="0" * 64),
            dict(frame["cut"], heads=frame["cut"]["heads"] * 2),
        ]:
            with self.subTest(cut=cut), self.assertRaises(FairyError):
                self.read.query(self.query(), cut=cut)
        private = Owner("task", uuid.uuid4().hex)
        with self.assertRaises(FairyError):
            self.read.heads(private)
        with self.assertRaises(FairyError):
            self.read.query(
                self.query(), cut={**frame["cut"], "heads": [{"owner": private.value(), "head": None}]}
            )

    def test_pages_stay_on_the_same_cut_after_new_commits_and_bind_query_and_context(self) -> None:
        query = {**self.query(), "node_limit": 1, "relation_limit": 1}
        frame = self.read.query(query)
        expected = self.read.query(self.query(), cut=frame["cut"])
        nodes, relations = list(frame["nodes"]), list(frame["relations"])
        token = frame["coverage"]["next_cursor"]
        self.assertIsNotNone(token)
        body = change(
            self.store,
            (self.owner,),
            [record(self.owner, "feedback", "feedback", {"text": "Later fact", "kind": "comment"})],
        )
        save(self.store, body, writers=("feedback",), write=(self.owner,))
        while token is not None:
            following = self.read.query(query, cursor=token)
            self.assertEqual(following["cut"], frame["cut"])
            self.assertEqual(following["coverage"]["status"], "partial")
            nodes.extend(following["nodes"])
            relations.extend(following["relations"])
            token = following["coverage"]["next_cursor"]
        self.assertEqual(nodes, expected["nodes"])
        self.assertEqual(relations, expected["relations"])
        old = frame["coverage"]["next_cursor"]
        for query_variant in [{**query, "depth": 0}, {**query, "roles": []}]:
            with self.assertRaises(FairyError) as caught:
                self.read.query(query_variant, cursor=old)
            self.assertEqual(caught.exception.code, "cursor_stale")
        with GraphRead.open(self.home, task=self.owner.key) as other, self.assertRaises(FairyError) as caught:
            other.query(query, cursor=old)
        self.assertEqual(caught.exception.code, "cursor_stale")
        with self.assertRaises(FairyError):
            self.read.query(query, cursor=old[:-1] + ("A" if old[-1] != "A" else "B"))

    def test_descriptor_eviction_never_resurrects_an_old_cursor(self) -> None:
        query = {**self.query(), "node_limit": 1, "relation_limit": 1}
        with patch("astrofairy._graph.LIMITS", replace(LIMITS, cut_descriptor_cache_entries=1)):
            first = self.read.query(query)
            self.read.query({**query, "depth": 0})
            self.read.query(query)
            with self.assertRaises(FairyError) as caught:
                self.read.query(query, cursor=first["coverage"]["next_cursor"])
        self.assertEqual(caught.exception.code, "cursor_stale")

    def test_record_birth_authentication_does_not_claim_complete_task_history(self) -> None:
        frame = self.read.query({"kind": "record", "ref": self.plan.reference("plan").value()})
        self.assertEqual(frame["coverage"]["history"], "birth-only")
        self.assertEqual(frame["coverage"]["status"], "partial")
        self.store.connection.execute("DELETE FROM graph_records")
        local = self.read.resolve(self.plan.reference("plan"))
        self.assertEqual(
            local["value"], {"order": ["step-0", "step-1", "step-2"], "reason": "Synthetic component plan"}
        )
        with self.assertRaises(FairyError):
            self.read.query(self.query())
        with self.assertRaises(FairyError):
            self.read.resolve(self.plan.reference("plan"), cut=frame["cut"])

    def test_partial_depth_roles_and_caller_output_mutation_are_explicit(self) -> None:
        shallow = self.read.query({**self.query(), "depth": 0})
        self.assertIn("query-depth", shallow["coverage"]["boundaries"])
        self.assertEqual(len(shallow["nodes"]), 1)
        self.assertFalse(shallow["relations"])
        no_edges = self.read.query({**self.query(), "roles": []})
        self.assertFalse(no_edges["relations"])
        paged = self.read.query({**self.query(), "node_limit": 1, "relation_limit": 1})
        token = paged["coverage"]["next_cursor"]
        original = copy.deepcopy(paged["cut"])
        paged["cut"]["proof"] = "0" * 64
        following = self.read.query({**self.query(), "node_limit": 1, "relation_limit": 1}, cursor=token)
        self.assertEqual(following["cut"], original)

    def test_proof_closure_keeps_only_required_prefixes_and_never_grants_the_private_owner(self) -> None:
        private = Owner("task", uuid.uuid4().hex)
        private_created = start(self.store, private)
        body = change(
            self.store,
            (self.owner,),
            [
                record(
                    self.owner, "feedback", "feedback", {"text": "Authorized declaration", "kind": "comment"}
                )
            ],
            [
                relation(
                    "basis", "feedback.based_on", "feedback", private_created.reference("agreement").value()
                )
            ],
        )
        saved = save(
            self.store,
            body,
            writers=("feedback",),
            write=(self.owner,),
            refs=(private_created.reference("agreement"),),
        )
        query = {
            "kind": "neighborhood",
            "roots": [saved.reference("feedback").value()],
            "direction": "out",
            "depth": 1,
        }
        frame = self.read.query(query)
        self.assertEqual(len(frame["nodes"]), 1)
        self.assertEqual(frame["relations"][0]["target_visibility"], "reference-only")
        self.assertEqual(frame["coverage"]["boundaries"], ["grant"])
        self.assertEqual(
            frame["cut"]["heads"],
            [{"owner": self.owner.value(), "head": self.store.graph().head(self.owner.value())}],
        )
        with self.assertRaises(FairyError) as caught:
            self.read.resolve(private_created.reference("agreement"))
        self.assertEqual(caught.exception.code, "not_found")
        future = change(
            self.store,
            (private,),
            [
                record(
                    private,
                    "private",
                    "feedback",
                    {"text": "Private future must remain private", "kind": "comment"},
                )
            ],
        )
        save(self.store, future, writers=("feedback",), write=(private,))
        self.assertEqual(self.read.query(query), frame)
        catalog = self.store.catalog()
        with self.assertRaises(FairyError) as caught:
            select_history(
                self.store.store_id,
                catalog,
                [
                    {"owner": self.owner.value(), "head": self.store.graph().head(self.owner.value())},
                    {"owner": private.value(), "head": None},
                ],
                Budget(),
            )
        self.assertEqual(caught.exception.code, "cut_conflict")

    def test_read_budget_and_deadline_never_yield_a_complete_frame(self) -> None:
        with (
            patch("astrofairy._graph.Budget", lambda: Budget(replace(LIMITS, read_scopes=0))),
            self.assertRaises(FairyError) as caught,
        ):
            self.read.query(self.query())
        self.assertEqual(caught.exception.code, "read_budget")
        with (
            patch("astrofairy._graph.time.monotonic", side_effect=[0, LIMITS.read_deadline_seconds + 1]),
            self.assertRaises(FairyError) as caught,
        ):
            self.read.query(self.query())
        self.assertEqual(caught.exception.code, "deadline")

    def test_verified_byte_budget_includes_content_and_authenticated_document_roots(self) -> None:
        value = b"A captured byte root" * 1024
        blob = self.store.put(value)
        content = save(
            self.store,
            change(
                self.store,
                (self.owner,),
                [
                    record(self.owner, "content", "content", {"ref": blob, "bytes": len(value)}),
                ],
            ),
            writers=("capture",),
            write=(self.owner,),
        )
        payload_bytes = sum(len(commit.payload_bytes) for commit in self.store.catalog().values())
        with patch(
            "astrofairy._graph.Budget", lambda: Budget(replace(LIMITS, read_commit_bytes=payload_bytes))
        ):
            for operation in (
                lambda: self.read.resolve(content.reference("content")),
                lambda: self.read.query({"kind": "record", "ref": content.reference("content").value()}),
            ):
                with self.subTest(operation=operation), self.assertRaises(FairyError) as caught:
                    operation()
                self.assertEqual(caught.exception.code, "read_budget")
        with patch(
            "astrofairy._graph.Budget",
            lambda: Budget(replace(LIMITS, read_commit_bytes=payload_bytes + len(value))),
        ):
            self.assertEqual(self.read.resolve(content.reference("content"))["value"]["bytes"], len(value))
        pair = captured_pair(self.store)
        payload_bytes = sum(len(commit.payload_bytes) for commit in self.store.catalog().values())
        with GraphRead.open(self.home, task=pair["child"].key) as reader:
            ref = pair["shared"].reference("capture")
            for full in (False, True):
                cap = payload_bytes
                with (
                    patch(
                        "astrofairy._graph.Budget",
                        lambda cap=cap: Budget(replace(LIMITS, read_commit_bytes=cap)),
                    ),
                    self.subTest(full=full),
                    self.assertRaises(FairyError) as caught,
                ):
                    if full:
                        reader.query({"kind": "record", "ref": ref.value()})
                    else:
                        reader.resolve(ref)
                self.assertEqual(caught.exception.code, "read_budget")
            self.assertEqual(reader.resolve(ref)["kind"], "source.captured")
            connection = sqlite3.connect((self.home / "documents.sqlite3").as_uri() + "?mode=ro", uri=True)
            try:
                document_bytes = connection.execute("SELECT sum(length(payload)) FROM nodes").fetchone()[0]
            finally:
                connection.close()
            measured = []

            def complete_budget() -> Budget:
                budget = Budget()
                measured.append(budget)
                return budget

            with patch("astrofairy._graph.Budget", complete_budget):
                self.assertEqual(reader.resolve(ref)["kind"], "source.captured")
                self.assertEqual(
                    reader.query({"kind": "record", "ref": ref.value()})["nodes"][0]["kind"],
                    "source.captured",
                )
            accounted = [
                budget.snapshot()["read_commit_bytes"]
                for budget in measured
                if "read_commit_bytes" in budget.snapshot()
            ]
            self.assertEqual(len(accounted), 2)
            for verified_bytes in accounted:
                self.assertGreaterEqual(verified_bytes, payload_bytes + document_bytes)

    def test_work_budget_covers_history_and_footprints_and_is_shared_through_projection(self) -> None:
        commits = self.store.catalog()
        bodies = [commit.value() for commit in commits.values()]
        entities = sum(len(body["records"]) + len(body["relations"]) for body in bodies)
        with (
            patch(
                "astrofairy._graph.Budget",
                lambda: Budget(replace(LIMITS, read_records_and_relations=entities)),
            ),
            self.assertRaises(FairyError) as caught,
        ):
            self.read.query(self.query())
        self.assertEqual(caught.exception.code, "read_budget")
        measured = []

        def factory() -> Budget:
            value = Budget()
            measured.append(value)
            return value

        with patch("astrofairy._graph.Budget", factory):
            frame = self.read.query(self.query())
        work = max(budget.snapshot().get("read_records_and_relations", 0) for budget in measured)
        self.assertGreater(work, entities + sum(len(body["footprints"]) for body in bodies))
        with patch(
            "astrofairy._graph.Budget", lambda: Budget(replace(LIMITS, read_records_and_relations=int(work)))
        ):
            self.assertEqual(self.read.query(self.query()), frame)

    def test_a_frame_decodes_each_sealed_batch_once_and_returns_detached_values(self) -> None:
        payloads = {commit.payload_bytes.decode("utf-8") for commit in self.store.catalog().values()}
        counts = Counter()
        original = _graph.parse_json

        def tracked(text: str) -> Any:
            if text in payloads:
                counts[text] += 1
            return original(text)

        with patch.object(_graph, "parse_json", tracked):
            frame = self.read.query(self.query())
        self.assertEqual(set(counts), payloads)
        self.assertEqual(set(counts.values()), {1})
        first = self.plan.value()
        first["records"].clear()
        self.assertTrue(self.plan.value()["records"])
        self.assertEqual(self.read.query(self.query()), frame)

    def test_task_view_is_real_and_cannot_expand_into_library_context(self) -> None:
        view = self.read.task_view()
        self.assertEqual(view.task, self.owner.key)
        self.assertIsNotNone(view.plan)
        self.assertFalse(view.work_ready())
        with self.assertRaises(FairyError) as caught:
            self.read.library_view()
        self.assertEqual(caught.exception.code, "forbidden")

    def test_local_authentication_obeys_scope_and_reference_budgets_without_claiming_history(self) -> None:
        ref = self.plan.reference("intent-0")
        frame = self.read.query({"kind": "record", "ref": ref.value()})
        for field in ("read_scopes", "read_ref_total", "read_commit_bytes"):
            limits = replace(LIMITS, **{field: 0})
            with patch("astrofairy._graph.Budget", lambda limits=limits: Budget(limits)):
                for operation in (
                    lambda: self.read.resolve(ref),
                    lambda: self.read.resolve(ref, cut=frame["cut"]),
                    lambda: self.read.query({"kind": "record", "ref": ref.value()}),
                ):
                    with (
                        self.subTest(field=field, operation=operation),
                        self.assertRaises(FairyError) as caught,
                    ):
                        operation()
                    self.assertEqual(caught.exception.code, "read_budget")
        with patch(
            "astrofairy._graph.Budget", lambda: Budget(replace(LIMITS, read_scopes=1, read_ref_total=1))
        ):
            self.assertEqual(self.read.resolve(ref)["kind"], "intent")
        self.store.connection.execute("DELETE FROM graph_records")
        self.assertEqual(self.read.resolve(ref)["kind"], "intent")
        with self.assertRaises(FairyError):
            self.read.query({"kind": "record", "ref": ref.value()})

    def test_source_mutation_after_cursor_is_still_rechecked(self) -> None:
        query = {**self.query(), "node_limit": 1, "relation_limit": 1}
        frame = self.read.query(query)
        self.store.connection.execute("DELETE FROM graph_relations")
        with self.assertRaises(FairyError) as caught:
            self.read.query(query, cursor=frame["coverage"]["next_cursor"])
        self.assertEqual(caught.exception.code, "integrity_failure")

    def test_malicious_labels_remain_plain_source_text(self) -> None:
        payload = '<img src=x onerror="globalThis.pwned=true">你好'
        body = change(
            self.store,
            (self.owner,),
            [record(self.owner, "feedback", "feedback", {"text": payload, "kind": "comment"})],
        )
        saved = save(self.store, body, writers=("feedback",), write=(self.owner,))
        frame = self.read.query({"kind": "record", "ref": saved.reference("feedback").value()})
        self.assertEqual(frame["nodes"][0]["label"], payload)
        self.assertEqual(self.read.resolve(saved.reference("feedback"))["value"]["text"], payload)
        self.assertNotIn("html", canonical(frame).decode("utf-8"))

    def test_shared_commit_closure_authenticates_document_without_granting_source_history(self) -> None:
        pair = captured_pair(self.store)
        child = pair["child"]
        with GraphRead.open(self.home, task=child.key) as reader:
            frame = reader.query({"kind": "record", "ref": pair["shared"].reference("capture").value()})
            self.assertEqual(frame["nodes"][0]["kind"], "source.captured")
            self.assertEqual(frame["coverage"]["history"], "birth-only")
            value = reader.resolve(pair["shared"].reference("capture"), cut=frame["cut"])
            self.assertEqual(value["value"]["document"], pair["document"]["document"])
            with self.assertRaises(FairyError) as caught:
                reader.resolve(pair["shared"].reference("decision"))
            self.assertEqual(caught.exception.code, "not_found")
            before = reader.query({"kind": "neighborhood", "roots": [value["ref"]], "depth": 1})
            later = change(
                self.store,
                (pair["source"],),
                [
                    record(
                        pair["source"],
                        "private",
                        "feedback",
                        {"text": "Private later fact", "kind": "comment"},
                    )
                ],
            )
            save(self.store, later, writers=("feedback",), write=(pair["source"],))
            self.assertEqual(
                reader.query({"kind": "neighborhood", "roots": [value["ref"]], "depth": 1}), before
            )

    def test_initial_input_grants_only_its_exact_historical_record(self) -> None:
        source = Owner("task", uuid.uuid4().hex)
        child = Owner("task", uuid.uuid4().hex)
        ref = self.store.put(b"Public input")
        hidden = self.store.put(b"Private sibling")
        content = save(
            self.store,
            change(
                self.store,
                (source,),
                [
                    record(source, "input", "content", {"ref": ref, "bytes": 12}),
                    record(source, "private", "content", {"ref": hidden, "bytes": 15}),
                ],
            ),
            writers=("capture",),
            write=(source,),
        )
        future = save(
            self.store,
            change(
                self.store,
                (source,),
                [
                    record(source, "later", "feedback", {"text": "Private later history", "kind": "comment"}),
                ],
            ),
            writers=("feedback",),
            write=(source,),
        )
        records, relations, heads = start_records(child)
        relations.append(
            relation("input", "task.created.input", "created", content.reference("input").value())
        )
        created = save(
            self.store,
            change(self.store, (child,), records, relations, heads),
            writers=("start",),
            write=(child,),
            refs=(content.reference("input"),),
        )
        self.assertEqual(self.store.graph().head(source.value()), {"seq": 2, "commit": future.digest})
        with GraphRead.open(self.home, task=child.key) as reader:
            frame = reader.query(
                {"kind": "neighborhood", "roots": [created.reference("created").value()], "depth": 1}
            )
            self.assertIn(content.reference("input").value(), [node["ref"] for node in frame["nodes"]])
            self.assertEqual(reader.resolve(content.reference("input"))["value"], {"ref": ref, "bytes": 12})
            with (
                patch("astrofairy._graph.Budget", lambda: Budget(replace(LIMITS, read_scopes=1))),
                self.assertRaises(FairyError) as caught,
            ):
                reader.resolve(content.reference("input"))
            self.assertEqual(caught.exception.code, "read_budget")
            for private in (content.reference("private"), future.reference("later")):
                with self.subTest(private=private), self.assertRaises(FairyError) as caught:
                    reader.resolve(private)
                self.assertEqual(caught.exception.code, "not_found")

    def test_linear_history_is_not_cross_scope_depth_and_proof_budgets_fail_closed(self) -> None:
        catalog = {}
        cross = {}
        previous = None
        previous_owner = None
        cross_head = None
        for number in range(LIMITS.read_ref_depth + 2):
            owner = Owner("task", uuid.uuid4().hex)
            body = {
                "format": 1,
                "model": model_identity(),
                "store": self.store.store_id,
                "nonce": uuid.uuid4().hex,
                "footprints": [
                    {
                        "owner": self.owner.value(),
                        "access": "write",
                        "expected_head": previous,
                        "next_seq": number + 1,
                    }
                ],
                "records": [
                    record(self.owner, "intent", "intent", {"key": "step", "intention": "Linear history"})
                ],
                "relations": [],
                "heads": [],
            }
            commit = parse_commit(body)
            catalog[commit.digest] = commit
            previous = {"seq": number + 1, "commit": commit.digest}
            dependencies = (
                []
                if previous_owner is None
                else [{"owner": previous_owner.value(), "access": "read", "expected_head": cross_head}]
            )
            body["nonce"] = uuid.uuid4().hex
            body["footprints"] = [
                {"owner": owner.value(), "access": "write", "expected_head": None, "next_seq": 1},
                *dependencies,
            ]
            body["records"] = [
                record(owner, "intent", "intent", {"key": "step", "intention": "Cross-scope dependency"})
            ]
            dependency = parse_commit(body)
            cross[dependency.digest] = dependency
            previous_owner = owner
            cross_head = {"seq": 1, "commit": dependency.digest}
        history = select_history(
            self.store.store_id, catalog, [{"owner": self.owner.value(), "head": previous}], Budget()
        )
        self.assertEqual(len(history.sealed()), LIMITS.read_ref_depth + 2)
        for limits in [replace(LIMITS, read_ref_total=1), replace(LIMITS, read_records_and_relations=1)]:
            with self.subTest(limits=limits), self.assertRaises(FairyError) as caught:
                select_history(
                    self.store.store_id,
                    catalog,
                    [{"owner": self.owner.value(), "head": previous}],
                    Budget(limits),
                )
            self.assertEqual(caught.exception.code, "limit")
        with self.assertRaises(FairyError) as caught:
            select_history(
                self.store.store_id, cross, [{"owner": previous_owner.value(), "head": cross_head}], Budget()
            )
        self.assertEqual(caught.exception.code, "limit")

    def test_wal_source_is_refused_without_creating_read_sidecars(self) -> None:
        self.read.close()
        self.store.close()
        path = self.home / "workshop.sqlite3"
        connection = sqlite3.connect(path)
        try:
            self.assertEqual(connection.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
        finally:
            connection.close()
        before = {item.name: item.read_bytes() for item in self.home.iterdir() if item.is_file()}
        with self.assertRaises(FairyError) as caught:
            GraphRead.open(self.home, task=self.owner.key)
        self.assertEqual(caught.exception.code, "integrity_failure")
        self.assertEqual(
            before, {item.name: item.read_bytes() for item in self.home.iterdir() if item.is_file()}
        )

    def test_sql_wait_uses_remaining_deadline_and_transient_lock_is_not_corruption(self) -> None:
        self.read.query(self.query())
        original = Store.catalog
        observed = []

        def delayed(instance: Store, **kwargs: Any) -> Any:
            time.sleep(0.7)
            observed.append(instance.connection.execute("PRAGMA busy_timeout").fetchone()[0])
            return original(instance, **kwargs)

        lock = sqlite3.connect(self.home / "workshop.sqlite3", isolation_level=None)
        try:
            lock.execute("BEGIN EXCLUSIVE")
            with (
                patch("astrofairy._graph.LIMITS", replace(LIMITS, read_deadline_seconds=1)),
                patch.object(Store, "catalog", delayed),
                self.assertRaises(FairyError) as caught,
            ):
                self.read.query(self.query())
            self.assertEqual(caught.exception.code, "deadline")
            self.assertTrue(observed)
            self.assertLessEqual(observed[0], 300)
            lock.execute("ROLLBACK")
            self.assertEqual(self.read.resolve(self.plan.reference("plan"))["kind"], "plan")
        finally:
            lock.close()

    def test_authenticated_document_lock_keeps_the_same_read_deadline(self) -> None:
        pair = captured_pair(self.store)
        with GraphRead.open(self.home, task=pair["child"].key) as reader:
            ref = pair["shared"].reference("capture")
            reader.resolve(ref)
            lock = sqlite3.connect(self.home / "documents.sqlite3", isolation_level=None)
            try:
                lock.execute("BEGIN EXCLUSIVE")
                with (
                    patch("astrofairy._graph.LIMITS", replace(LIMITS, read_deadline_seconds=1)),
                    self.assertRaises(FairyError) as caught,
                ):
                    reader.resolve(ref)
                self.assertEqual(caught.exception.code, "deadline")
                lock.execute("ROLLBACK")
                self.assertEqual(reader.resolve(ref)["value"]["document"], pair["document"]["document"])
            finally:
                lock.close()

    def test_impossible_cross_scope_read_prestates_cannot_authenticate_a_complete_history(self) -> None:
        other = Owner("task", uuid.uuid4().hex)
        old_other = start(self.store, other)
        task_head = {"seq": 2, "commit": self.plan.digest}
        bodies = []
        for owner, old_head, dependency_owner, dependency_head in [
            (self.owner, task_head, other, {"seq": 1, "commit": old_other.digest}),
            (other, {"seq": 1, "commit": old_other.digest}, self.owner, task_head),
        ]:
            body = change(
                self.store,
                (owner,),
                [record(owner, "new", "feedback", {"text": "Read skew", "kind": "comment"})],
            )
            body["footprints"] = [
                {
                    "owner": owner.value(),
                    "access": "write",
                    "expected_head": old_head,
                    "next_seq": old_head["seq"] + 1,
                },
                {"owner": dependency_owner.value(), "access": "read", "expected_head": dependency_head},
            ]
            bodies.append(parse_commit(body))
        sealed = self.store.graph().sealed()
        sealed.update({commit.digest: commit.payload_bytes for commit in bodies})
        with self.assertRaises(FairyError) as caught:
            GraphHistory(self.store.store_id, sealed)
        self.assertEqual(caught.exception.code, "integrity_failure")
