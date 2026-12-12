from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from typing import Any
from unittest.mock import patch

from astrofairy import Capability, Context, FairyError, Workshop
from astrofairy._capabilities import atomic_write
from astrofairy._contracts import canonical, digest, parse_json
from astrofairy._graph import GraphRead
from astrofairy._task_graph import ref_key
from astrofairy.tests._support import WorkshopTest


def object_schema(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


class ReconciliationTests(WorkshopTest):
    def test_pinned_name_requires_exact_writer_even_with_a_broad_read_contract(self) -> None:
        seen = []

        def read(context: Context, parameters: dict[str, Any]) -> dict[str, Any]:
            seen.append(parameters)
            return (
                self.verify_receipt(context, parameters) if set(parameters) == {"call"} else {"outputs": []}
            )

        broad = Capability(
            "read",
            read,
            admission="context",
            description="Read with optional declared inputs",
            input_schema=object_schema(
                {"call": self.verifier.input_schema["properties"]["call"], "extra": {"type": "boolean"}}, []
            ),
        )
        self.workshop.register("receipt.verify", broad, replace=True)
        task = self.workshop.start("Preserve the exact recovery entry")
        self.assertEqual(self.workshop.invoke(task, "receipt.verify", {})["status"], "ok")
        self.prepare_task(task)
        writer = self.workshop.invoke(
            task,
            "receipt.write",
            {"text": "Original attempt"},
            expected_context=self.workshop.state(task).context,
        )
        self.assertEqual(writer["status"], "unknown")
        original = self.workshop.state(task).calls[ref_key(writer["call"])]
        self.workshop.submit(
            task,
            {
                "op": "answer",
                "kind": "context",
                "message_id": "recovery-context",
                "text": "Revise future work",
            },
        )
        self.assertFalse(self.workshop.state(task).work_ready())
        before = self.workshop.state(task).seq
        for parameters in (
            {},
            {"call": writer["call"], "extra": True},
            {"call": self.workshop.state(task).created},
        ):
            with self.subTest(parameters=parameters), self.assertRaises(FairyError) as caught:
                self.workshop.invoke(task, "receipt.verify", parameters)
            self.assertEqual(caught.exception.code, "permission")
            self.assertEqual(self.workshop.state(task).seq, before)
            self.assertEqual(len(seen), 1)
        self.workshop.register(
            "ordinary.read",
            Capability(
                "read",
                lambda _c, _p: {"outputs": []},
                admission="context",
                description="Unpinned declared read",
                input_schema=broad.input_schema,
            ),
        )
        ordinary = self.workshop.invoke(task, "ordinary.read", {"call": writer["call"]})
        self.assertIsNone(self.workshop.state(task).calls[ref_key(ordinary["call"])]["reconciles"])
        recovery = self.workshop.invoke(task, "receipt.verify", {"call": writer["call"]})
        current = self.workshop.state(task)
        recovered = current.calls[ref_key(recovery["call"])]
        self.assertEqual(recovery["status"], "ok")
        self.assertEqual(recovered["plan"], original["plan"])
        self.assertEqual(recovered["agreement"], original["agreement"])
        self.assertEqual(current.calls[ref_key(writer["call"])]["status"], "unknown")
        self.assertTrue(current.execution_settled())
        self.assertEqual(len(seen), 2)

    def setUp(self) -> None:
        super().setUp()
        self.ready, self.release = Event(), Event()
        self.mode = "unknown"
        self.proof_mode = "valid"
        self.authority = self.home.parent / "authority"
        self.executions = 0
        self.writer = Capability(
            "write",
            self.write_receipt,
            description="Create an attempt-correlated receipt",
            input_schema=object_schema({"text": {"type": "string"}}, ["text"]),
            output_schema=object_schema(
                {"outputs": {"type": "array"}, "receipt_id": {"type": "string"}}, ["outputs", "receipt_id"]
            ),
            reconciler="receipt.verify",
        )
        self.verifier = Capability(
            "read",
            self.verify_receipt,
            description="Inspect the authoritative attempt receipt",
            input_schema=object_schema(
                {
                    "call": {
                        "type": "object",
                        "properties": {
                            "store": {"type": "string"},
                            "commit": {"type": "string"},
                            "key": {"type": "string"},
                        },
                        "required": ["store", "commit", "key"],
                        "additionalProperties": False,
                    }
                },
                ["call"],
            ),
        )
        self.workshop.register("receipt.write", self.writer)
        self.workshop.register("receipt.verify", self.verifier)

    def result(self, context: Context, data: bytes) -> dict[str, Any]:
        body = parse_json(data.decode("utf-8"))
        return {
            "outputs": [
                {"ref": context.store.put(data), "path": "artifact.json", "media_type": "application/json"}
            ],
            "receipt_id": digest(canonical(body["call"])),
        }

    def write_receipt(self, context: Context, parameters: dict[str, Any]) -> dict[str, Any]:
        self.executions += 1
        self.assertIsNotNone(context.call_id)
        self.assertFalse(context.store.connection.in_transaction)
        with GraphRead.open(context.store.home, task=context.state.task) as reader:
            attempt = reader.task_view().calls[ref_key(context.call_id)]
        data = canonical(
            {
                "call": context.call_id,
                "text": parameters["text"],
                "operation": attempt["operation"],
                "contract_ref": attempt["contract_ref"],
            }
        )
        atomic_write(self.authority / digest(canonical(context.call_id)), data)
        self.ready.set()
        if self.mode.startswith("late") and not self.release.wait(30):
            raise RuntimeError("Fixture release timed out")
        if self.mode in {"unknown", "late_unknown"}:
            raise RuntimeError("Fixture observation lost after actual effect")
        if self.mode == "pending":
            raise KeyboardInterrupt
        result = self.result(context, data)
        if self.mode == "late_conflict":
            result["receipt_id"] = "different-positive-result"
        return result

    def verify_receipt(self, context: Context, parameters: dict[str, Any]) -> dict[str, Any]:
        target_id = parameters["call"]
        target = context.state.calls[ref_key(target_id)]
        if self.proof_mode == "nonfinal":
            return {"outputs": [], "reconciliation": {"final": False}}
        if self.proof_mode == "exception":
            raise RuntimeError("SYNTHETIC_SECRET")
        data = (self.authority / digest(canonical(target_id))).read_bytes()
        body = parse_json(data.decode("utf-8"))
        self.assertEqual(body["call"], target_id)
        self.assertEqual(body["operation"], target["operation"])
        self.assertEqual(body["contract_ref"], target["contract_ref"])
        restored = self.result(context, data)
        if self.proof_mode == "conflict":
            restored["receipt_id"] = "different-positive-result"
        proof = {
            "target": {
                "call": target_id,
                "operation": target["operation"],
                "contract_ref": target["contract_ref"],
            },
            "final": True,
            "result": restored,
            "basis": "Atomic authority object matches the original attempt and parameters",
        }
        if self.proof_mode == "wrong_target":
            proof["target"]["call"] = "0" * 32
        if self.proof_mode == "bad_result":
            del restored["receipt_id"]
        if self.proof_mode == "mutate_input":
            parameters["call"] = "0" * 32
        if self.proof_mode == "mutate_context":
            context.state.calls[ref_key(target_id)]["operation"] = "mutated"
        return {"outputs": restored["outputs"], "reconciliation": proof}

    def uncertain(self, task: str) -> dict[str, Any]:
        self.prepare_task(task)
        if self.mode == "pending":
            with self.assertRaises(KeyboardInterrupt):
                self.workshop.invoke(
                    task,
                    "receipt.write",
                    {"text": "agreed"},
                    expected_context=self.workshop.state(task).context,
                )
        else:
            self.assertEqual(
                self.workshop.invoke(
                    task,
                    "receipt.write",
                    {"text": "agreed"},
                    expected_context=self.workshop.state(task).context,
                )["status"],
                "unknown",
            )
        return next(
            call["id"]
            for call in self.workshop.state(task).calls.values()
            if call["capability"] == "receipt.write"
        )

    def confirm(self, task: str, identity: dict[str, Any]) -> dict[str, Any]:
        return self.workshop.invoke(task, "receipt.verify", {"call": identity})

    def test_unknown_and_pending_confirm_without_rewriting_original_observation(self) -> None:
        for mode in ("unknown", "pending"):
            with self.subTest(mode=mode):
                self.mode = mode
                task = self.workshop.start("Produce a correlated receipt")
                identity = self.uncertain(task)
                before = dict(self.workshop.state(task).calls[ref_key(identity)])
                result = self.confirm(task, identity)
                state = self.workshop.state(task)
                self.assertEqual(state.calls[ref_key(identity)]["status"], before["status"])
                self.assertEqual(state.calls[ref_key(identity)].get("result"), before.get("result"))
                self.assertTrue(state.execution_settled())
                self.assertEqual(self.workshop.next(task)["pending"], [])
                with self.assertRaises(FairyError):
                    self.workshop.invoke(
                        task,
                        "receipt.write",
                        {"text": "agreed"},
                        expected_context=self.workshop.state(task).context,
                    )
                self.publish(task, [result["outputs"][0]])
                self.finish(task)
                with Workshop(self.home) as reopened:
                    self.assertTrue(reopened.state(task).complete())
                    frozen = state.calls[ref_key(identity)]["reconciler"]["contract_ref"]
                    self.assertTrue(Context(reopened.store, reopened.state(task)).content(frozen))
                    self.assertEqual(
                        reopened.inspect_contract(task, frozen)["definition"]["name"], "receipt.verify"
                    )

    def test_nonfinal_exception_wrong_proof_and_frozen_output_schema_do_not_settle(self) -> None:
        for mode in ("nonfinal", "exception", "wrong_target", "bad_result"):
            with self.subTest(mode=mode):
                task = self.workshop.start("Produce a correlated receipt")
                identity = self.uncertain(task)
                self.proof_mode = mode
                result = self.confirm(task, identity)
                self.assertEqual(result["status"], "ok" if mode == "nonfinal" else "error")
                self.assertNotIn("SYNTHETIC_SECRET", json.dumps(result))
                self.assertFalse(self.workshop.state(task).execution_settled())
                self.proof_mode = "valid"

    def test_callback_mutation_cannot_change_the_committed_target(self) -> None:
        for mode in ("mutate_input", "mutate_context"):
            with self.subTest(mode=mode):
                task = self.workshop.start("Produce a correlated receipt")
                identity = self.uncertain(task)
                self.proof_mode = mode
                self.assertEqual(self.confirm(task, identity)["status"], "ok")
                self.assertTrue(self.workshop.state(task).execution_settled())
                self.proof_mode = "valid"

    def test_changed_verifier_extra_parameters_and_model_reports_cannot_confirm(self) -> None:
        task = self.workshop.start("Produce a correlated receipt")
        identity = self.uncertain(task)
        before = self.workshop.state(task).seq
        with self.assertRaises(FairyError):
            self.workshop.invoke(task, "receipt.verify", {"call": identity, "extra": True})
        with self.assertRaises(FairyError):
            self.workshop.submit(task, {"op": "report", "call": identity, "text": "It succeeded"})
        changed = Capability(
            "read",
            self.verify_receipt,
            description="Changed verification declaration",
            input_schema=self.verifier.input_schema,
        )
        self.workshop.register("receipt.verify", changed, replace=True)
        with self.assertRaises(FairyError):
            self.confirm(task, identity)
        self.assertEqual(self.workshop.state(task).seq, before)

    def test_positive_conflict_stays_after_matching_and_nonfinal_evidence(self) -> None:
        task = self.workshop.start("Produce a correlated receipt")
        identity = self.uncertain(task)
        self.confirm(task, identity)
        self.proof_mode = "conflict"
        self.confirm(task, identity)
        self.proof_mode = "valid"
        self.confirm(task, identity)
        self.proof_mode = "nonfinal"
        self.confirm(task, identity)
        state = self.workshop.state(task)
        self.assertTrue(state.execution_conflicts())
        self.assertFalse(state.execution_settled())
        self.assertEqual(state.next_action(), "inspect_conflict")
        with self.assertRaises(FairyError):
            self.workshop.submit(
                task,
                {"op": "close", "outcome": "complete", "expected_context": self.workshop.state(task).context},
            )

    def test_late_native_conflict_creates_new_receipt_and_survives_export_failure(self) -> None:
        self.mode = "late_conflict"
        task = self.workshop.start("Produce a correlated receipt")
        self.prepare_task(task)
        pool = ThreadPoolExecutor(max_workers=1)
        self.addCleanup(pool.shutdown)
        self.addCleanup(self.release.set)

        def running() -> dict[str, Any]:
            with Workshop(
                self.home, {"receipt.write": self.writer, "receipt.verify": self.verifier}
            ) as worker:
                return worker.invoke(
                    task, "receipt.write", {"text": "agreed"}, expected_context=worker.state(task).context
                )

        future = pool.submit(running)
        self.assertTrue(self.ready.wait(30))
        identity = next(iter(self.workshop.state(task).calls.values()))["id"]
        confirmed = self.confirm(task, identity)
        self.publish(task, [confirmed["outputs"][0]])
        closed = self.finish(task)
        with patch("astrofairy._delivery.atomic_write", side_effect=OSError("Fixture export failure")):
            self.release.set()
            late = future.result(timeout=30)
        self.assertEqual(late["status"], "ok")
        self.assertEqual(late["delivery"]["state"], "failed")
        self.assertTrue(late["delivery"]["committed"])
        self.assertEqual(late["delivery"]["error"]["error"], "storage_failed")
        state = self.workshop.state(task)
        self.assertEqual(state.outcome, "complete")
        self.assertTrue(state.execution_conflicts())
        self.assertFalse(state.complete())
        self.assertEqual(self.workshop.next(task)["action"], "inspect_conflict")
        refreshed = self.workshop.deliver(task)
        self.assertTrue(refreshed["execution_conflicts"])
        self.assertNotEqual(refreshed["receipt_path"], closed["receipt_path"])
        receipt = parse_json(Path(refreshed["receipt_path"]).read_text(encoding="utf-8"))
        self.assertEqual(receipt["seq"], state.seq)
        self.assertFalse(receipt["execution_settled"])
        self.assertTrue(receipt["execution_conflicts"])
        old = parse_json(Path(closed["receipt_path"]).read_text(encoding="utf-8"))
        self.assertEqual(old["seq"], closed["seq"])
        self.assertTrue(old["execution_settled"])
        self.assertEqual(old["execution_conflicts"], [])
