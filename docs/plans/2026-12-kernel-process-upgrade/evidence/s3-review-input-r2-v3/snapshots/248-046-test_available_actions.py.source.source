from __future__ import annotations

from typing import TYPE_CHECKING, Any
from unittest.mock import patch

from astrofairy import FairyError, ResourcePolicy, Workshop
from astrofairy.tests._support import WorkshopTest, mock_capability

if TYPE_CHECKING:
    from astrofairy._capabilities import Context


class AvailableActionTests(WorkshopTest):
    def test_next_uses_one_coherent_event_snapshot(self) -> None:
        task = self.workshop.start("Work")
        self.prepare_task(task)
        self.produce(task)
        expected = self.workshop.state(task).seq
        read = self.workshop._work.read
        count = 0

        def interleave(identity: str) -> Any:
            nonlocal count
            result = read(identity)
            count += 1
            if count == 1:
                with Workshop(self.home) as other:
                    other.submit(
                        task,
                        {
                            "op": "answer",
                            "text": "Later steering",
                            "kind": "context",
                            "message_id": "fixture-input-" + str(other.state(task).seq),
                            **(
                                {"reply_to": other.state(task).question["ref"]}
                                if other.state(task).question is not None
                                else {}
                            ),
                        },
                    )
            return result

        with patch.object(self.workshop._work, "read", side_effect=interleave):
            packet = self.workshop.next(task)
        self.assertEqual(packet["seq"], expected)
        self.assertEqual(packet["revision"], 2)
        self.assertEqual(packet["user_updates"], [])
        self.assertEqual(count, 1)
        self.assertEqual(self.workshop.state(task).revision, 3)

    def test_last_call_can_report_publish_review_and_complete_without_new_budget(self) -> None:
        task = self.workshop.start(
            "Work",
            resources=ResourcePolicy(work_calls=1, warning_calls=1),
            spec={"criteria": [{"id": "goal", "description": "Relevant"}]},
        )
        self.prepare_task(task)
        call = self.workshop.submit(
            task,
            {
                "op": "request",
                "purpose": "Produce result",
                "expected_context": self.workshop.state(task).context,
            },
        )["call"]
        self.assertEqual(self.workshop.next(task)["action"], "resolve_pending")
        result = self.workshop.submit(task, {"op": "report", "call": call, "text": "Useful content"})[
            "outputs"
        ][0]
        seq = self.workshop.state(task).seq
        for _ in range(2):
            packet = self.workshop.next(task)
            self.assertEqual(packet["action"], "publish")
            self.assertEqual(packet["payload"]["members"][0]["ref"], result["ref"])
        self.assertEqual(self.workshop.state(task).seq, seq)
        self.publish(task, [result])
        self.assertEqual(self.workshop.next(task)["action"], "review")
        self.semantic(task)
        self.assertEqual(self.workshop.next(task)["action"], "close")
        self.workshop.submit(
            task,
            {"op": "close", "outcome": "complete", "expected_context": self.workshop.state(task).context},
        )
        self.assertEqual(self.workshop.next(task)["action"], "verify_delivery")
        self.assertEqual(len(self.workshop.state(task).calls), 1)

    def test_answer_and_explicit_reassessment_remain_available_at_zero_budget(self) -> None:
        task = self.workshop.start(
            "Work",
            resources=ResourcePolicy(work_calls=1, warning_calls=1),
            spec={"criteria": [{"id": "goal", "description": "Relevant"}]},
        )
        self.prepare_task(task)
        self.produce(task)
        self.workshop.submit(
            task, {"op": "ask", "question": "Audience?", "recommendation": "Internal", "action": "open"}
        )
        self.assertEqual(self.workshop.next(task)["action"], "wait_for_answer")
        self.workshop.submit(
            task,
            {
                "op": "answer",
                "text": "Internal",
                "kind": "context",
                "message_id": "fixture-input-" + str(self.workshop.state(task).seq),
                **(
                    {"reply_to": self.workshop.state(task).question["ref"]}
                    if self.workshop.state(task).question is not None
                    else {}
                ),
            },
        )
        self.assertEqual(self.workshop.next(task)["action"], "plan")
        self.prepare_task(task)
        self.semantic(task, verdict="fail")
        failure = self.workshop.state(task).reviews[-1]["id"]
        self.assertEqual(self.workshop.next(task)["action"], "review")
        self.semantic(task)
        self.assertFalse(self.workshop.state(task).complete())
        self.semantic(task, replaces=[failure])
        self.assertEqual(self.workshop.next(task)["action"], "close")

    def test_mechanical_deficit_still_requires_budget_and_optional_issue_does_not(self) -> None:
        task = self.workshop.start(
            "Work",
            resources=ResourcePolicy(work_calls=1, warning_calls=1),
            spec={
                "criteria": [
                    {"id": "goal", "description": "Relevant"},
                    {
                        "id": "usable",
                        "description": "Deliver nonempty content",
                        "checker": "nonempty",
                        "scope": "collection",
                    },
                ]
            },
        )
        self.prepare_task(task)
        self.produce(task)
        self.assertEqual(self.workshop.next(task)["action"], "close_partial")
        with self.assertRaises(FairyError):
            self.workshop.check(task, expected_context=self.workshop.state(task).context)
        self.assertFalse(self.workshop.state(task).complete())
        optional = self.workshop.start(
            "Work",
            resources=ResourcePolicy(work_calls=1, warning_calls=1),
            spec={
                "criteria": [
                    {"id": "goal", "description": "Relevant"},
                    {"id": "extra", "description": "Optional JSON", "checker": "json", "required": False},
                ]
            },
        )
        self.produce(optional)
        self.semantic(optional)
        self.assertEqual(self.workshop.next(optional)["action"], "close")

    def test_unknown_call_remains_visible_at_zero_budget_and_can_be_cancelled(self) -> None:
        def uncertain(_context: Context, _parameters: dict[str, object]) -> dict[str, object]:
            raise OSError("Uncertain fixture effect")

        task = self.workshop.start("Work", resources=ResourcePolicy(work_calls=1, warning_calls=1))
        self.prepare_task(task)
        self.workshop.register("uncertain", mock_capability("write", uncertain))
        self.workshop.invoke(task, "uncertain", {}, expected_context=self.workshop.state(task).context)
        packet = self.workshop.next(task)
        self.assertEqual(packet["action"], "resolve_pending")
        self.assertEqual(packet["pending"][0]["status"], "unknown")
        with self.assertRaises(FairyError):
            self.workshop.submit(
                task,
                {"op": "close", "outcome": "complete", "expected_context": self.workshop.state(task).context},
            )
        self.workshop.submit(task, {"op": "close", "outcome": "cancelled"})

    def test_no_output_and_no_budget_can_honestly_end_failed(self) -> None:
        task = self.workshop.start(
            "Work",
            resources=ResourcePolicy(work_calls=1, warning_calls=1),
            spec={"criteria": [{"id": "goal", "description": "Relevant"}]},
        )
        self.prepare_task(task)
        self.workshop.invoke(
            task,
            "content.check",
            {"ref": "0" * 64, "checker": "nonempty"},
            expected_context=self.workshop.state(task).context,
        )
        self.assertEqual(self.workshop.next(task)["action"], "close_failed")
