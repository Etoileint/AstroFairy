from __future__ import annotations

from typing import TYPE_CHECKING, Any
from unittest.mock import patch

from astrofairy import FairyError, Workshop
from astrofairy._contracts import canonical
from astrofairy.tests._support import WorkshopTest, mock_capability

if TYPE_CHECKING:
    from astrofairy._capabilities import Context


class AdmissionTests(WorkshopTest):
    def test_stale_commands_share_admission_without_new_effects(self) -> None:
        for operation in ("feedback", "invoke", "check"):
            with self.subTest(operation=operation):
                task = self.workshop.start("Work")
                self.produce(task)
                old = self.workshop.state(task).seq
                context = self.workshop.state(task).context
                self.workshop.submit(task, {"op": "feedback", "text": "New information"})
                commands = {
                    "feedback": {"op": "feedback", "text": "Old request"},
                    "invoke": {
                        "op": "invoke",
                        "capability": "content.read",
                        "parameters": {"ref": self.workshop.state(task).snapshot["members"][0]["ref"]},
                        "expected_context": context,
                    },
                    "check": {"op": "check", "expected_context": context},
                }
                before = canonical(self.workshop.inspect(task, history=True))
                heads = self.workshop.store.graph().heads()
                for expected in (old, 0):
                    with self.assertRaises(FairyError) as caught:
                        self.workshop.submit(task, {**commands[operation], "expected_seq": expected})
                    self.assertEqual(caught.exception.code, "conflict")
                self.assertEqual(self.workshop.store.graph().heads(), heads)
                self.assertEqual(canonical(self.workshop.inspect(task, history=True)), before)

    def test_first_check_invocation_rechecks_sequence_at_its_write_boundary(self) -> None:
        task = self.workshop.start("Work")
        self.produce(task)
        initial = self.workshop.state(task)
        invoke = self.workshop._work.invoke

        def interleave(identity: str, command: dict[str, Any]) -> dict[str, Any]:
            with Workshop(self.home) as other:
                other.submit(
                    task,
                    {
                        "op": "answer",
                        "kind": "context",
                        "message_id": "interleaved-user-input",
                        "text": "Changed context",
                    },
                )
            return invoke(identity, command)

        with (
            patch.object(self.workshop._work, "invoke", side_effect=interleave),
            self.assertRaises(FairyError) as caught,
        ):
            self.workshop.submit(
                task, {"op": "check", "expected_context": initial.context, "expected_seq": initial.seq}
            )
        self.assertEqual(caught.exception.code, "conflict")
        self.assertEqual(len(self.workshop.state(task).calls), 1)
        self.assertEqual(self.workshop.state(task).reviews, [])

    def test_check_target_is_not_reselected_between_criteria(self) -> None:
        task = self.workshop.start(
            "Work",
            spec={
                "criteria": [
                    {"id": "bytes", "description": "Nonempty", "checker": "nonempty"},
                    {"id": "syntax", "description": "JSON", "checker": "json"},
                ]
            },
        )
        output = self.produce(task, "{}")
        initial = self.workshop.state(task)
        invoke = self.workshop._work.invoke
        count = 0

        def interleave(identity: str, command: dict[str, Any]) -> dict[str, Any]:
            nonlocal count
            observed = invoke(identity, command)
            count += 1
            if count == 1:
                with Workshop(self.home) as other:
                    replacement = other.invoke(
                        task,
                        "text.write",
                        {"path": "changed.json", "text": "[]"},
                        expected_context=initial.context,
                    )
                    other.submit(
                        task,
                        {
                            "op": "publish",
                            "members": [{**replacement["outputs"][0], "role": "main"}],
                            "expected_context": initial.context,
                        },
                    )
            return observed

        with (
            patch.object(self.workshop._work, "invoke", side_effect=interleave),
            self.assertRaises(FairyError) as caught,
        ):
            self.workshop.submit(task, {"op": "check", "expected_context": initial.context})
        self.assertEqual(caught.exception.code, "stale")
        checked = [
            call for call in self.workshop.state(task).calls.values() if call["capability"] == "content.check"
        ]
        self.assertEqual(len(checked), 1)
        self.assertEqual(checked[0]["parameters"]["ref"], output["ref"])
        self.assertEqual(checked[0]["status"], "ok")
        self.assertEqual(self.workshop.state(task).reviews, [])

    def test_non_target_feedback_during_handler_is_allowed_without_holding_transaction(self) -> None:
        task = self.workshop.start("Work")
        self.produce(task)
        template = self.workshop.capabilities["snapshot.check"]

        def handler(context: Context, parameters: dict[str, Any]) -> dict[str, Any]:
            self.assertFalse(context.store.connection.in_transaction)
            with Workshop(self.home) as other:
                other.submit(task, {"op": "feedback", "text": "Concurrent non-target feedback"})
            return template.handler(context, parameters)

        self.workshop.register("snapshot.check", mock_capability("read", handler, template), replace=True)
        result = self.workshop.submit(
            task, {"op": "check", "expected_context": self.workshop.state(task).context}
        )
        self.assertTrue(all(item["status"] == "ok" for item in result["checks"]))
        self.assertEqual(self.workshop.state(task).feedback[-1]["text"], "Concurrent non-target feedback")
        self.assertTrue(self.workshop.state(task).reviews)

    def test_empty_check_set_still_checks_sequence(self) -> None:
        task = self.workshop.start(
            "Work",
            spec={"criteria": [{"id": "meaning", "description": "Semantic only", "checker": "semantic"}]},
        )
        self.produce(task)
        initial = self.workshop.state(task)
        self.workshop.submit(task, {"op": "feedback", "text": "Advance only the stream"})
        with self.assertRaises(FairyError) as caught:
            self.workshop.submit(
                task, {"op": "check", "expected_context": initial.context, "expected_seq": initial.seq}
            )
        self.assertEqual(caught.exception.code, "conflict")
        result = self.workshop.submit(task, {"op": "check", "expected_context": initial.context})
        self.assertEqual(result["checks"], [])
