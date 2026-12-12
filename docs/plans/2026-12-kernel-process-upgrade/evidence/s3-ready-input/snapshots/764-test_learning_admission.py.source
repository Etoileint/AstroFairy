from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any
from unittest.mock import patch

from astrofairy import FairyError, Workshop
from astrofairy._contracts import canonical, parse_json
from astrofairy._sources import capture_source
from astrofairy._task_commands import task_record
from astrofairy.tests._support import WorkshopTest


class LearningAdmissionTests(WorkshopTest):
    def test_stale_learning_command_cannot_create_a_child_or_decision(self) -> None:
        task = self.workshop.start("Preserve stale learning admission")
        self.workshop.submit(task, {"op": "close", "outcome": "cancelled"})
        seq = self.workshop.state(task).seq
        self.workshop.submit(task, {"op": "feedback", "text": "New source fact"})
        tasks = self.task_ids()
        with self.assertRaises(FairyError) as caught:
            self.workshop.submit(task, {"op": "learn", "expected_seq": seq})
        self.assertEqual(caught.exception.code, "conflict")
        self.assertEqual(self.task_ids(), tasks)

    def test_learning_snapshot_child_and_decision_share_one_transaction(self) -> None:
        task = self.workshop.start("Work")
        self.prepare_task(task)
        self.produce(task)
        self.workshop.submit(task, {"op": "close", "outcome": "partial"})
        seq = self.workshop.state(task).seq
        with Workshop(self.home) as other:
            other.store.connection.execute("PRAGMA busy_timeout = 0")

            def capture_with_writer(*args: Any, **kwargs: Any) -> Any:
                with self.assertRaises(FairyError) as busy:
                    other.submit(task, {"op": "feedback", "text": "Concurrent update"})
                self.assertEqual(busy.exception.code, "storage_failed")
                self.assertEqual(busy.exception.details["transaction"], "begin")
                self.assertFalse(busy.exception.details["committed"])
                self.assertIsInstance(busy.exception.__cause__.__cause__, sqlite3.OperationalError)
                return capture_source(*args, **kwargs)

            with patch("astrofairy._task_learning.capture_source", side_effect=capture_with_writer):
                child = self.workshop.submit(task, {"op": "learn", "expected_seq": seq})["learning_task"]
        summary = parse_json(self.workshop.store.get(self.workshop.state(child).inputs[0]["ref"]).decode())
        self.assertEqual((summary["task"], summary["seq"]), (task, seq))
        after = self.workshop.state(task).seq
        self.assertEqual(after, seq + 1)
        decision = self.workshop.state(task).learning_decisions[-1]
        self.assertEqual((decision["decision"], decision["learning_task"]), ("maintain", child))
        repeated = self.workshop.submit(task, {"op": "learn", "expected_seq": after})["learning_task"]
        self.assertNotEqual(child, repeated)

    def test_learning_decision_failure_rolls_back_child_and_allows_same_revision_retry(self) -> None:
        for native in (False, True):
            with self.subTest(native=native):
                task = self.workshop.start("Work")
                self.workshop.submit(task, {"op": "close", "outcome": "cancelled"})
                seq = self.workshop.state(task).seq
                history = canonical(self.workshop.inspect(task, history=True))
                tasks = self.task_ids()
                blobs = self.workshop.store.connection.execute("SELECT count(*) FROM blobs").fetchone()[0]

                def injecting_birth(*args: Any, **kwargs: Any) -> dict[str, Any]:
                    self.workshop.store.connection.execute(
                        "CREATE TRIGGER fail_learning BEFORE INSERT ON graph_commits "
                        'WHEN instr(CAST(NEW.payload AS TEXT), \'"kind":"learning.decision"\') > 0 '
                        "BEGIN SELECT RAISE(ABORT, 'injected decision failure'); END"
                    )
                    return task_record(*args, **kwargs)

                try:
                    with (
                        patch("astrofairy._task_learning.task_record", side_effect=injecting_birth),
                        self.assertRaises(FairyError) as caught,
                    ):
                        if native:
                            self.workshop.learning_task(task, seq)
                        else:
                            self.workshop.submit(task, {"op": "learn", "expected_seq": seq})
                finally:
                    self.workshop.store.connection.execute("DROP TRIGGER IF EXISTS fail_learning")
                self.assertEqual(caught.exception.code, "storage_failed")
                self.assertFalse(caught.exception.details["committed"])
                self.assertIsInstance(caught.exception.__cause__.__cause__, sqlite3.IntegrityError)
                self.assertEqual(self.task_ids(), tasks)
                self.assertEqual(canonical(self.workshop.inspect(task, history=True)), history)
                self.assertEqual(
                    self.workshop.store.connection.execute("SELECT count(*) FROM blobs").fetchone()[0],
                    blobs,
                )
                result = self.workshop.submit(task, {"op": "learn", "expected_seq": seq})
                child = result["learning_task"]
                self.assertEqual(set(self.task_ids()) - set(tasks), {child})
                self.assertEqual(result["seq"], seq + 1)
                decisions = self.workshop.state(task).learning_decisions
                self.assertEqual(len(decisions), 1)
                self.assertEqual(decisions[0]["learning_task"], child)
                summary = parse_json(
                    self.workshop.store.get(self.workshop.state(child).inputs[0]["ref"]).decode()
                )
                self.assertEqual((summary["task"], summary["seq"]), (task, seq))
                with self.assertRaises(FairyError) as caught:
                    self.workshop.learning_task(task, seq)
                self.assertEqual(caught.exception.code, "conflict")
                self.assertEqual(set(self.task_ids()) - set(tasks), {child})

    def test_child_failure_rolls_back_summary_blob_and_events(self) -> None:
        task = self.workshop.start("Work")
        self.workshop.submit(task, {"op": "close", "outcome": "cancelled"})
        tasks = self.task_ids()
        blobs = self.workshop.store.connection.execute("SELECT count(*) FROM blobs").fetchone()[0]
        with (
            patch("astrofairy._task_learning.task_record", side_effect=OSError("fixture failure")),
            self.assertRaises(OSError),
        ):
            self.workshop.learning_task(task)
        self.assertEqual(self.task_ids(), tasks)
        self.assertEqual(
            self.workshop.store.connection.execute("SELECT count(*) FROM blobs").fetchone()[0], blobs
        )

    def test_learn_export_failure_keeps_decision_and_child(self) -> None:
        task = self.workshop.start("Learn late")
        self.prepare_task(task)
        self.produce(task)
        self.finish(task)
        with patch(
            "astrofairy._runtime.deliver_bag",
            side_effect=FairyError("integrity", "learning export failure"),
        ):
            response = self.workshop.submit(task, {"op": "learn", "decision": "maintain"})
        child = response["learning_task"]
        self.assertEqual(response["delivery"]["state"], "failed")
        self.assertTrue(response["delivery"]["committed"])
        self.assertEqual(self.workshop.state(task).learning_decisions[-1]["learning_task"], child)
        self.assertIn(child, self.task_ids())
        self.assertEqual(self.workshop.next(task)["action"], "deliver")
        recovered = self.workshop.deliver(task)
        receipt = parse_json(Path(recovered["receipt_path"]).read_text(encoding="utf-8"))
        self.assertEqual(receipt["learning_decisions"][-1]["learning_task"], child)
        self.assertEqual(self.workshop.state(task).learning_decisions[-1]["learning_task"], child)
