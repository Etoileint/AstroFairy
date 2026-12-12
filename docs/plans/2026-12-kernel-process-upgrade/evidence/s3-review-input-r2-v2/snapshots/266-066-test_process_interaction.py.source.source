from __future__ import annotations

from copy import deepcopy

from astrofairy._errors import FairyError
from astrofairy.tests._process_task_support import ProcessTaskCase


class ProcessInteractionTests(ProcessTaskCase):
    def test_user_context_cannot_authorize_repeated_requirement_weakening(self) -> None:
        answer = self.send(
            {"op": "answer", "kind": "context", "message_id": "change", "text": "Change requirements"}
        )
        basis = answer["record"]
        changed = [
            {
                "id": "faithful",
                "description": "First clarified requirement",
                "origin": "user",
                "checker": "semantic",
            }
        ]
        self.send(
            {
                "op": "revise",
                "expected_agreement": self.view().agreement,
                "criteria": changed,
                "user_basis": basis,
                "goal": "Clarified goal",
                "reason": "Forwarded clarification",
            }
        )
        changed[0]["description"] = "Another changed requirement"
        with self.assertRaises(FairyError) as caught:
            self.send(
                {
                    "op": "revise",
                    "expected_agreement": self.view().agreement,
                    "criteria": changed,
                    "user_basis": basis,
                    "goal": "Another goal",
                    "reason": "Attempt to reuse previous user context",
                }
            )
        self.assertEqual(caught.exception.code, "permission")

    def test_idempotency_precedes_stale_guards_but_rejects_changed_input(self) -> None:
        self.plan()
        command = self.decision(message="same-id")
        command["expected_seq"] = self.view().seq
        first = self.send(command)
        self.assertTrue(self.send(command)["duplicate"])
        self.assertEqual(self.view().seq, first["seq"])
        changed = deepcopy(command)
        changed["text"] = "Different user words"
        with self.assertRaises(FairyError) as caught:
            self.send(changed)
        self.assertEqual(caught.exception.code, "conflict")

    def test_context_without_reply_preserves_question_and_invalidates_plan(self) -> None:
        self.plan()
        self.send(self.decision(message="confirmed"))
        self.send(
            {"op": "ask", "action": "open", "question": "Which source?", "recommendation": "Use primary"}
        )
        previous = self.view()
        self.send(
            {"op": "answer", "kind": "context", "message_id": "new-context", "text": "Correct the source"}
        )
        view = self.view()
        self.assertEqual(view.question, previous.question)
        self.assertNotEqual(view.agreement, previous.agreement)
        self.assertEqual(view.revision, previous.revision + 1)
        self.assertIsNone(view.plan)
        self.assertFalse(view.work_ready())

    def test_task_control_allows_explicit_no_plan_and_require_advances_epoch(self) -> None:
        initial = self.view()
        self.send(self.decision(message="skip-task", action="skip", scope="task"))
        self.assertNotEqual(self.view().confirmation_epoch, initial.confirmation_epoch)
        self.plan()
        self.assertTrue(self.view().work_ready())
        self.send(self.decision(message="require-task", action="require", scope="task"))
        self.assertFalse(self.view().work_ready())
        self.send(self.decision(message="new-accept"))
        self.assertTrue(self.view().work_ready())

    def test_stale_task_target_and_epoch_never_refresh_implicitly(self) -> None:
        self.plan()
        old = self.decision(message="old-skip", action="skip", scope="task")
        self.send(self.decision(message="epoch-change", action="require", scope="task"))
        with self.assertRaises(FairyError) as caught:
            self.send(old)
        self.assertEqual(caught.exception.code, "stale")

    def test_mixed_context_control_compares_one_prestate_then_changes_agreement(self) -> None:
        self.plan()
        command = self.decision(message="mixed", action="skip", scope="task")
        command.update(kind="context", text="New requirements and explicit task skip")
        previous = self.view()
        self.send(command)
        view = self.view()
        self.assertNotEqual(view.agreement, previous.agreement)
        self.assertIsNone(view.plan)
        self.assertEqual(view.confirmation_policy, "skip")
        self.assertFalse(view.work_ready())

    def test_historical_answer_does_not_clear_a_replacement_question(self) -> None:
        first = self.send({"op": "ask", "action": "open", "question": "First?", "recommendation": "First"})[
            "record"
        ]
        second = self.send(
            {
                "op": "ask",
                "action": "replace",
                "target": first,
                "question": "Second?",
                "recommendation": "Second",
                "reason": "Clarification changed",
            }
        )
        pending = self.view().question
        self.send(
            {
                "op": "answer",
                "kind": "context",
                "message_id": "late-answer",
                "text": "Answer to first",
                "reply_to": first,
            }
        )
        self.assertEqual(self.view().question, pending)
        self.assertNotEqual(second["record"], first)
