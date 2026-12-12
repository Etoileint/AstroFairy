from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import replace
from typing import Any
from unittest.mock import patch

from astrofairy._contracts import parse_json
from astrofairy._documents import freeze
from astrofairy._errors import FairyError
from astrofairy._graph import CommitAuthority, GraphRead, Owner, RecordRef
from astrofairy._kernel import TaskView
from astrofairy._library_policy import LibraryView
from astrofairy._presentation import read_document
from astrofairy._sources import capture_source, source_payload
from astrofairy._task_commands import task_record
from astrofairy._task_graph import TaskBatch
from astrofairy.tests._support import WorkshopTest
from astrofairy.tests.test_process_package import proposal


class ProcessLearningTests(WorkshopTest):
    def test_library_read_closes_all_dependencies_without_unrelated_task_roots(self) -> None:
        source = self.closed_source()
        child = self.workshop.learning_task(source)
        captured = self.workshop.state(child).captured_sources[0]
        value = proposal()
        value["evidence"] = [
            {"id": "fixed", "type": "local", "records": [captured["ref"]], "note": "Exact source"}
        ]
        ref = self.workshop.library.propose(value)
        unrelated = self.workshop.start("Unrelated task is outside the Library read context")
        full = self.workshop.store.graph()
        expected = LibraryView(full, self.workshop.store.get).get(ref)
        with patch.object(
            self.workshop.store, "verify_roots", wraps=self.workshop.store.verify_roots
        ) as roots:
            view = self.workshop.library.view()
        selected = roots.call_args.args[0]
        owners = {record["owner"].get("id") for record in selected.records()}
        self.assertTrue({source, child} <= owners)
        self.assertNotIn(unrelated, owners)
        self.assertIn(unrelated, {record["owner"].get("id") for record in full.records()})
        self.assertEqual(view.get(ref), expected)
        with closing(sqlite3.connect(self.home / "documents.sqlite3")) as database, database:
            database.execute("UPDATE nodes SET payload = ? WHERE ref = ?", (b"corrupt", captured["document"]))
        with self.assertRaises(FairyError) as corrupted:
            self.workshop.library.view()
        self.assertEqual(corrupted.exception.code, "integrity_failure")

    def test_library_scope_still_checks_unrelated_raw_catalog_and_global_indexes(self) -> None:
        self.workshop.start("Global raw and index checks still cover this unrelated task")
        self.workshop.library.view()
        self.workshop.store.connection.execute("DELETE FROM graph_records")
        with self.assertRaises(FairyError) as indexed:
            self.workshop.library.view()
        self.assertEqual(indexed.exception.code, "integrity_failure")
        self.workshop.store.rebuild_indexes()
        self.workshop.library.view()
        self.workshop.store.connection.execute("UPDATE graph_commits SET payload = ?", (b"corrupt",))
        with self.assertRaises(FairyError) as raw:
            self.workshop.library.view()
        self.assertEqual(raw.exception.code, "integrity_failure")

    def test_source_encoding_uses_the_existing_history_budget_and_deadline(self) -> None:
        task = self.closed_source()
        history = self.workshop.store.graph()
        historical = TaskView.from_history(history, task, self.workshop.store.get)
        assessment = {
            "checker_contracts": historical.checker_contracts,
            "issues": historical.issues(),
            "unresolved_failures": historical.unresolved_failures(),
            "acceptance_complete": historical.complete(),
        }
        with patch("astrofairy._sources.freeze", wraps=freeze) as encoded:
            capture_source(self.home, historical, assessment)
        self.assertIs(encoded.call_args.kwargs.get("budget"), history.budget)
        self.assertIsNotNone(history.deadline)
        self.assertEqual(encoded.call_args.kwargs.get("deadline"), history.deadline)
        fixed = history.close(history.heads(), history.budget)
        self.assertIs(fixed.budget, history.budget)
        self.assertEqual(fixed.deadline, history.deadline)

    def test_library_projection_reuses_verified_roles_and_owner_streams(self) -> None:
        task = self.workshop.start("Task relations do not need a second Library index")
        self.prepare_task(task)
        ref = self.workshop.library.propose(proposal())
        history = self.workshop.store.graph()
        with (
            patch.object(history, "relations", wraps=history.relations) as relations,
            patch.object(history, "commits", wraps=history.commits) as commits,
        ):
            view = LibraryView(history, self.workshop.store.get)
        self.assertEqual(view.status(ref), "candidate")
        self.assertEqual(commits.call_count, 0)
        self.assertTrue(all(call.kwargs.get("anchor") is not None for call in relations.call_args_list))
        package = view.record(ref)["ref"]
        quality = history.semantic_heads(Owner("library", "personal").value())
        target = next(value for value in quality.values() if history.record(value)["kind"] == "asset.quality")
        self.assertEqual(view.targets(target, "package"), [package])

    def test_task_projection_reuses_verified_roles_and_owner_streams(self) -> None:
        task = self.workshop.start("Use the shared verified graph indices")
        self.prepare_task(task)
        expected_plan = self.workshop.state(task).plan
        self.workshop.start("Other owner is not a task projection participant")
        history = self.workshop.store.graph()
        with (
            patch.object(history, "relations", wraps=history.relations) as relations,
            patch.object(history, "commits", wraps=history.commits) as commits,
        ):
            view = TaskView.from_history(history, task, self.workshop.store.get)
        self.assertEqual(view.plan, expected_plan)
        self.assertEqual(commits.call_count, 0)
        self.assertTrue(all(call.kwargs.get("anchor") is not None for call in relations.call_args_list))
        owner = Owner("task", task)
        expected = {
            identity: footprint["next_seq"]
            for identity, commit in history.commits().items()
            for footprint in commit.value()["footprints"]
            if footprint["owner"] == owner.value() and footprint["access"] == "write"
        }
        self.assertEqual(history.sequences(owner.value()), expected)
        if expected_plan is None:
            raise AssertionError("Fixture plan is absent")
        anchor = expected_plan["ref"]
        expected_relations = [
            item for item in history.relations(anchor=anchor) if item["kind"] == "plan.has_intent"
        ]
        selected = history.relations(anchor=anchor, kind="plan.has_intent")
        self.assertEqual(selected, expected_relations)
        selected[0]["target"].clear()
        self.assertEqual(history.relations(anchor=anchor, kind="plan.has_intent"), expected_relations)
        if history.budget is None:
            raise AssertionError("Fixture history has no shared budget")
        history.budget.exhausted = True
        for query in (
            lambda: history.sequences(owner.value()),
            lambda: history.relations(anchor=anchor, kind="plan.has_intent"),
        ):
            with self.assertRaises(FairyError) as caught:
                query()
            self.assertEqual(caught.exception.code, "limit")

    def test_history_projection_copies_records_once_and_keeps_relation_accounting(self) -> None:
        task = self.workshop.start("Preserve a bounded task history")
        self.prepare_task(task)
        self.workshop.start("Foreign task must stay outside the history")
        history = self.workshop.store.graph()
        view = TaskView.from_history(history, task, self.workshop.store.get)
        facts = view.facts
        relations = history.relations()
        expected = {
            "records": [history.record(item["ref"]) | {"ref": item["ref"]} for item in facts.records],
            "relations": [
                item for item in relations if history.record(item["anchor"])["owner"] == facts.owner.value()
            ],
        }
        self.assertIsNotNone(history.budget)
        if history.budget is None:
            raise AssertionError("Fixture history has no shared budget")
        before = history.budget.snapshot()["read_records_and_relations"]
        with patch.object(facts, "record", wraps=facts.record) as lookups:
            actual = view.history()
        self.assertEqual(actual, expected)
        self.assertLessEqual(lookups.call_count, len(facts.records))
        self.assertEqual(
            history.budget.snapshot()["read_records_and_relations"] - before,
            len(facts.records) + 2 * len(relations),
        )
        actual["records"][0]["value"].clear()
        actual["relations"].clear()
        self.assertEqual(view.history(), expected)
        history.budget.exhausted = True
        with self.assertRaises(FairyError) as caught:
            view.history()
        self.assertEqual(caught.exception.code, "limit")

    def closed_source(self) -> str:
        task = self.workshop.start("Preserve original task facts")
        self.workshop.submit(task, {"op": "close", "outcome": "cancelled"})
        return task

    def test_source_decision_and_new_child_are_one_atomic_occurrence(self) -> None:
        task = self.closed_source()
        before = self.workshop.state(task)
        reply = self.workshop.submit(task, {"op": "learn", "expected_seq": before.seq})
        child = self.workshop.state(reply["learning_task"])
        source = self.workshop.state(task)
        self.assertEqual((source.seq, child.seq), (before.seq + 1, 1))
        self.assertEqual(source.learning_decisions[-1]["learning_task"], child.task)
        self.assertEqual(child.captured_sources[0]["ref"], reply["source"])
        self.assertEqual(child.created["commit"], reply["record"]["commit"])
        self.assertEqual(reply["source"]["commit"], reply["record"]["commit"])
        self.assertIsNone(child.plan)
        self.assertFalse(child.confirmation_satisfied)
        with self.assertRaises(FairyError) as caught:
            self.workshop.submit(
                child.task,
                {
                    "op": "request",
                    "purpose": "Skip approval",
                    "expected_context": {
                        "agreement": child.agreement,
                        "plan": child.created,
                        "confirmation_epoch": child.confirmation_epoch,
                    },
                },
            )
        self.assertEqual(caught.exception.code, "not_ready")
        with GraphRead.open(self.home, task=child.task) as reader:
            captured = reader.resolve(reply["source"])
        self.assertEqual(captured["value"]["history_cut"]["heads"][0]["head"]["seq"], before.seq)
        locator = parse_json(self.workshop.store.get(child.inputs[0]["ref"]).decode("utf-8"))
        self.assertEqual((locator["task"], locator["seq"]), (task, before.seq))

    def test_defer_and_no_change_are_source_only_and_todos_follow_latest_fact(self) -> None:
        task = self.closed_source()
        ids = self.task_ids()
        reply = self.workshop.submit(
            task, {"op": "learn", "decision": "defer", "note": "Wait for another sample"}
        )
        self.assertNotIn("learning_task", reply)
        self.assertEqual(self.task_ids(), ids)
        self.assertEqual(self.workshop.todos()[0]["task"], task)
        self.workshop.submit(task, {"op": "learn", "decision": "no_change", "expected_seq": reply["seq"]})
        self.assertEqual(self.workshop.todos(), [])
        self.assertEqual(self.task_ids(), ids)

    def test_fixed_source_is_readable_but_never_grants_source_future_history(self) -> None:
        task = self.closed_source()
        reply = self.workshop.submit(task, {"op": "learn"})
        child = self.workshop.state(reply["learning_task"])
        root = child.captured_sources[0]["document"]
        before = read_document(self.home, root, task=child.task, pointer="/feedback")
        self.assertEqual(parse_json(before["text"]), [])
        late = self.workshop.submit(task, {"op": "feedback", "text": "A later source correction"})
        after = read_document(self.home, root, task=child.task, pointer="/feedback")
        self.assertEqual(after["text"], before["text"])
        with GraphRead.open(self.home, task=child.task) as reader:
            with self.assertRaises(FairyError) as denied:
                reader.resolve(late["record"])
            self.assertEqual(denied.exception.code, "not_found")
            with self.assertRaises(FairyError):
                reader.heads(Owner("task", task))

    def test_learning_insert_failure_rolls_back_child_parent_and_locator_blob(self) -> None:
        task = self.closed_source()
        before = self.workshop.state(task).seq
        ids = self.task_ids()
        proof = self.workshop.store.graph().proof()
        blobs = self.workshop.store.connection.execute("SELECT count(*) FROM blobs").fetchone()[0]

        def injecting_birth(*args: Any, **kwargs: Any) -> dict[str, Any]:
            self.workshop.store.connection.execute(
                "CREATE TRIGGER fail_learning BEFORE INSERT ON graph_commits "
                'WHEN instr(CAST(NEW.payload AS TEXT), \'"kind":"learning.decision"\') > 0 '
                "BEGIN SELECT RAISE(ABORT, 'injected learning failure'); END"
            )
            return task_record(*args, **kwargs)

        try:
            with (
                patch("astrofairy._task_learning.task_record", side_effect=injecting_birth),
                self.assertRaises(FairyError) as caught,
            ):
                self.workshop.submit(task, {"op": "learn", "expected_seq": before})
        finally:
            self.workshop.store.connection.execute("DROP TRIGGER IF EXISTS fail_learning")
        self.assertEqual(caught.exception.code, "storage_failed")
        self.assertFalse(caught.exception.details["committed"])
        self.assertEqual(self.workshop.store.graph().proof(), proof)
        self.assertEqual(self.task_ids(), ids)
        self.assertEqual(
            self.workshop.store.connection.execute("SELECT count(*) FROM blobs").fetchone()[0], blobs
        )
        retry = self.workshop.submit(task, {"op": "learn", "expected_seq": before})
        self.assertEqual(set(self.task_ids()) - set(ids), {retry["learning_task"]})

    def test_child_builder_failure_does_not_leave_a_learning_decision(self) -> None:
        task = self.closed_source()
        proof = self.workshop.store.graph().proof()
        ids = self.task_ids()
        with (
            patch("astrofairy._task_learning.task_record", side_effect=OSError("controlled child failure")),
            self.assertRaises(OSError),
        ):
            self.workshop.learning_task(task)
        self.assertEqual(self.workshop.store.graph().proof(), proof)
        self.assertEqual(self.task_ids(), ids)
        self.assertEqual(self.workshop.state(task).learning_decisions, [])

    def test_stale_learning_is_rejected_before_new_child_or_decision(self) -> None:
        task = self.closed_source()
        seq = self.workshop.state(task).seq
        self.workshop.submit(task, {"op": "feedback", "text": "New source information"})
        ids = self.task_ids()
        proof = self.workshop.store.graph().proof()
        with self.assertRaises(FairyError) as caught:
            self.workshop.learning_task(task, seq)
        self.assertEqual(caught.exception.code, "conflict")
        self.assertEqual(self.workshop.store.graph().proof(), proof)
        self.assertEqual(self.task_ids(), ids)

    def test_validation_captures_candidate_without_advancing_library_or_auto_approval(self) -> None:
        ref = self.workshop.library.propose(proposal())
        owner = Owner("library", "personal")
        head = self.workshop.store.graph().head(owner.value())
        task = self.workshop.validation_task(ref)
        view = self.workshop.state(task)
        self.assertEqual(view.assets, [ref])
        self.assertEqual(view.snapshot["members"][0]["ref"], ref)
        self.assertEqual(view.snapshot["members"][0]["role"], "candidate")
        self.assertIsNone(view.plan)
        self.assertFalse(view.confirmation_satisfied)
        self.assertEqual(self.workshop.store.graph().head(owner.value()), head)
        with self.assertRaises(FairyError) as caught:
            self.workshop.check(task, expected_context={})
        self.assertEqual(caught.exception.code, "not_ready")
        self.prepare_task(task)
        self.finish(task, "asset-fitness")
        self.assertEqual(self.workshop.library.status(ref), "candidate")
        self.assertEqual(self.workshop.store.graph().head(owner.value()), head)

    def test_validation_pins_only_explicit_captured_evidence_and_keeps_source_heads(self) -> None:
        source = self.closed_source()
        learning = self.workshop.submit(source, {"op": "learn"})
        ref = self.workshop.library.propose(
            {
                **proposal(),
                "evidence": [
                    {
                        "id": "source",
                        "type": "local",
                        "records": [learning["source"]],
                        "note": "Use only this already frozen source snapshot",
                    }
                ],
            }
        )
        before = self.workshop.state(source).cut
        task = self.workshop.validation_task(ref)
        view = self.workshop.state(task)
        self.assertEqual(view.captured_sources[0]["ref"], learning["source"])
        self.assertEqual(self.workshop.state(source).cut, before)
        document = view.captured_sources[0]["document"]
        self.assertEqual(
            parse_json(read_document(self.home, document, task=task, pointer="/feedback")["text"]), []
        )
        future = self.workshop.submit(source, {"op": "feedback", "text": "A later correction"})["record"]
        with GraphRead.open(self.home, task=task) as reader, self.assertRaises(FairyError) as denied:
            reader.resolve(future)
        self.assertEqual(denied.exception.code, "not_found")

    def test_authenticated_but_false_source_projection_cannot_commit(self) -> None:
        task = self.closed_source()
        for attack in ("historical-goal", "cut-proof", "assessment", "wrong-owner"):
            with self.subTest(attack=attack):
                proof = self.workshop.store.graph().proof()
                ids = self.task_ids()

                def forged(home: Any, historical: Any, assessment: Any, case: str = attack) -> Any:
                    value, locator = capture_source(home, historical, assessment)
                    if case in {"historical-goal", "wrong-owner"}:
                        body = source_payload(historical, assessment)
                        body["spec"] = {**body["spec"], "goal": "A fabricated historical goal"}
                        value["document"] = freeze(
                            home, body, task=task if case == "historical-goal" else "0" * 32
                        )["document"]
                    elif case == "cut-proof":
                        value["history_cut"]["proof"] = "0" * 64
                    else:
                        value["assessment_identity"] = "0" * 64
                    return value, locator

                with (
                    patch("astrofairy._task_learning.capture_source", side_effect=forged),
                    self.assertRaises(FairyError) as refused,
                ):
                    self.workshop.learning_task(task)
                self.assertEqual(refused.exception.code, "integrity_failure")
                self.assertEqual(self.workshop.store.graph().proof(), proof)
                self.assertEqual(self.task_ids(), ids)

    def test_maintenance_cannot_reuse_a_child_born_in_an_earlier_commit(self) -> None:
        task = self.closed_source()
        first = self.workshop.submit(task, {"op": "learn"})
        old_child = self.workshop.state(first["learning_task"]).created
        proof = self.workshop.store.graph().proof()
        ids = self.task_ids()
        link = TaskBatch.link

        def reuse(batch: Any, anchor: Any, role: str, target: Any, **kwargs: Any) -> Any:
            return link(batch, anchor, role, old_child if role == "creates" else target, **kwargs)

        def grant_old_child(*args: Any, **kwargs: Any) -> CommitAuthority:
            authority = CommitAuthority(*args, **kwargs)
            return replace(authority, records=authority.records | {RecordRef.parse(old_child)})

        with (
            patch.object(TaskBatch, "link", side_effect=reuse, autospec=True),
            patch("astrofairy._task_learning.CommitAuthority", side_effect=grant_old_child),
            self.assertRaises(FairyError) as refused,
        ):
            self.workshop.learning_task(task)
        self.assertEqual(refused.exception.code, "integrity_failure")
        self.assertEqual(self.workshop.store.graph().proof(), proof)
        self.assertEqual(self.task_ids(), ids)
