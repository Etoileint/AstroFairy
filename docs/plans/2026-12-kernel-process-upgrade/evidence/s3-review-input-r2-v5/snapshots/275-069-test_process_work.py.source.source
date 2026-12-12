from __future__ import annotations

from dataclasses import replace
from typing import Any
from unittest.mock import patch

from astrofairy._capabilities import Capability, Context, builtins
from astrofairy._errors import FairyError
from astrofairy._limits import LIMITS
from astrofairy._task_graph import ref_key
from astrofairy._task_work import TaskWork
from astrofairy.tests._process_task_support import ProcessTaskCase

EMPTY_INPUT_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "properties": {},
    "additionalProperties": False,
}


class ProcessWorkTests(ProcessTaskCase):
    def test_context_read_is_available_before_a_plan_but_never_after_closure(self) -> None:
        seen = []

        def handler(_context: Context, _parameters: dict[str, Any]) -> dict[str, Any]:
            seen.append("read")
            return {"outputs": [], "preview": "Local source context"}

        self.capabilities["context.preview"] = Capability(
            "read",
            handler,
            admission="context",
            description="Read preparation context",
            input_schema=EMPTY_INPUT_SCHEMA,
        )
        command = {"op": "invoke", "capability": "context.preview", "parameters": {}}
        self.assertEqual(self.work.invoke(self.task, command)["status"], "ok")
        self.assertIsNone(self.view().plan)
        self.send({"op": "close", "outcome": "cancelled"})
        with self.assertRaises(FairyError) as caught:
            self.work.invoke(self.task, command)
        self.assertEqual(caught.exception.code, "closed")
        self.assertEqual(seen, ["read"])

    def setUp(self) -> None:
        super().setUp()
        self.capabilities = builtins()
        self.work = TaskWork(self.store, self.capabilities)

    def ready(self) -> None:
        self.plan()
        self.send(self.decision(message="ready"))

    def test_call_reference_admission_consumes_named_limit_before_commit(self) -> None:
        self.ready()
        view = self.view()
        assert view.plan is not None
        intents = [item["ref"] for item in view.plan["intents"]]
        command = {
            "op": "request",
            "purpose": "Inspect declared work",
            "expected_context": view.context,
            "intent_refs": intents,
        }
        with patch("astrofairy._task_work.LIMITS", replace(LIMITS, call_link_refs=2)):
            with self.assertRaises(FairyError) as caught:
                self.work.request(self.task, command)
            self.assertEqual(caught.exception.code, "limit")
            self.assertEqual(self.view().seq, view.seq)
            self.assertEqual(self.view().calls, {})
            admitted = self.work.request(self.task, {**command, "intent_refs": intents[:2]})
        self.assertIn(ref_key(admitted["call"]), self.view().calls)
        self.assertEqual(admitted["seq"], view.seq + 1)

    def test_model_call_requires_exact_context_and_report_keeps_original_plan(self) -> None:
        self.ready()
        previous = self.view()
        begun = self.work.request(
            self.task, {"op": "request", "purpose": "Inspect facts", "expected_context": previous.context}
        )
        self.send(
            {
                "op": "plan.patch",
                "expected_agreement": previous.agreement,
                "base_plan": previous.plan["ref"],
                "reason": "Change only dependencies",
                "dependencies": [],
            }
        )
        result = self.work.report(
            self.task, {"op": "report", "call": begun["call"], "text": "Original call result"}
        )
        call = self.view().calls[ref_key(begun["call"])]
        self.assertEqual(call["plan"], previous.plan["ref"])
        self.assertEqual(call["status"], "ok")
        self.assertEqual(self.store.get(result["outputs"][0]["ref"]), b"Original call result")
        with self.assertRaises(FairyError):
            self.work.request(
                self.task, {"op": "request", "purpose": "Stale work", "expected_context": previous.context}
            )

    def test_actual_tool_effect_follows_committed_call(self) -> None:
        self.ready()
        seen = []

        def handler(context: Context, _parameters: dict[str, Any]) -> dict[str, Any]:
            seen.append(self.view().calls[ref_key(context.call_id)]["status"])
            return {"outputs": []}

        self.capabilities["observe.call"] = Capability(
            "read", handler, description="Inspect committed call", input_schema=EMPTY_INPUT_SCHEMA
        )
        result = self.work.invoke(
            self.task,
            {
                "op": "invoke",
                "capability": "observe.call",
                "parameters": {},
                "expected_context": self.view().context,
            },
        )
        self.assertEqual(seen, ["pending"])
        self.assertEqual(result["status"], "ok")
        self.assertTrue(self.view().execution_settled())

    def test_unknown_write_is_not_blindly_repeated(self) -> None:
        self.ready()
        seen = []

        def handler(_context: Context, _parameters: dict[str, Any]) -> dict[str, Any]:
            seen.append("effect may have occurred")
            raise OSError("controlled lost result")

        self.capabilities["write.uncertain"] = Capability(
            "write", handler, description="Controlled unknown", input_schema=EMPTY_INPUT_SCHEMA
        )
        command = {
            "op": "invoke",
            "capability": "write.uncertain",
            "parameters": {},
            "expected_context": self.view().context,
        }
        self.assertEqual(self.work.invoke(self.task, command)["status"], "unknown")
        with self.assertRaises(FairyError) as caught:
            self.work.invoke(self.task, command)
        self.assertEqual(caught.exception.code, "unknown")
        self.assertEqual(len(seen), 1)
        self.assertFalse(self.view().execution_settled())

    def test_context_read_cannot_create_formal_outputs(self) -> None:
        def handler(context: Context, _parameters: dict[str, Any]) -> dict[str, Any]:
            return {
                "outputs": [
                    {
                        "ref": context.store.put(b"not formal"),
                        "path": "source.txt",
                        "media_type": "text/plain",
                    }
                ]
            }

        self.capabilities["context.source"] = Capability(
            "read", handler, description="Read context", admission="context", input_schema=EMPTY_INPUT_SCHEMA
        )
        result = self.work.invoke(
            self.task, {"op": "invoke", "capability": "context.source", "parameters": {}}
        )
        self.assertEqual(result["status"], "error")
        self.assertEqual(self.view().outputs, [])

    def test_publication_and_grounded_semantic_review_use_graph_occurrences(self) -> None:
        self.ready()
        context = self.view().context
        call = self.work.request(
            self.task, {"op": "request", "purpose": "Produce result", "expected_context": context}
        )
        output = self.work.report(self.task, {"op": "report", "call": call["call"], "text": "Result"})[
            "outputs"
        ][0]
        published = self.work.publish(
            self.task, {"op": "publish", "members": [{**output, "role": "main"}], "expected_context": context}
        )
        self.work.review(
            self.task,
            {
                "op": "review",
                "criterion": "faithful",
                "verdict": "pass",
                "basis": "Compared the result with the requested facts",
                "expected_context": context,
            },
        )
        view = self.view()
        self.assertEqual(view.reviews[0]["snapshot_record"], published["record"])
        self.assertTrue(view.complete())

    def test_multiple_outputs_share_one_unique_capture_budget(self) -> None:
        self.ready()

        def handler(context: Context, _parameters: dict[str, Any]) -> dict[str, Any]:
            return {
                "outputs": [
                    {"ref": context.store.put(value), "path": str(index) + ".txt", "media_type": "text/plain"}
                    for index, value in enumerate((b"first", b"second"))
                ]
            }

        for effect, status in (("read", "error"), ("write", "unknown")):
            self.capabilities["budget." + effect] = Capability(
                effect, handler, description="Controlled batch capture", input_schema=EMPTY_INPUT_SCHEMA
            )
            with patch("astrofairy._capabilities.LIMITS", replace(LIMITS, task_capture_bytes=10)):
                result = self.work.invoke(
                    self.task,
                    {
                        "op": "invoke",
                        "capability": "budget." + effect,
                        "parameters": {},
                        "expected_context": self.view().context,
                    },
                )
            self.assertEqual(result["status"], status)
            self.assertEqual(result["result"]["error"], "limit")
            self.assertEqual(self.view().outputs, [])

    def test_snapshot_bytes_are_usable_as_exact_model_inputs(self) -> None:
        self.ready()
        context = self.view().context
        call = self.work.request(
            self.task, {"op": "request", "purpose": "Produce", "expected_context": context}
        )
        output = self.work.report(self.task, {"op": "report", "call": call["call"], "text": "Result"})[
            "outputs"
        ][0]
        publication = self.work.publish(
            self.task, {"op": "publish", "members": [{**output, "role": "main"}], "expected_context": context}
        )
        reference = publication["snapshot"]["ref"]
        result = self.work.request(
            self.task,
            {
                "op": "request",
                "purpose": "Inspect exact snapshot",
                "refs": [reference],
                "expected_context": context,
            },
        )
        self.assertEqual(result["refs"], [reference])
