from __future__ import annotations

from typing import Any

from astrofairy import FairyError, Workshop
from astrofairy._capabilities import Context, builtins
from astrofairy._contracts import canonical, parse_json
from astrofairy._graph import Owner
from astrofairy._kernel import admit_review
from astrofairy._task_graph import ref_key
from astrofairy.tests._support import WorkshopTest, mock_capability


class ReviewContractTests(WorkshopTest):
    def test_review_evidence_links_exact_task_records(self) -> None:
        task = self.workshop.start("Review observed evidence")
        self.produce(task)
        evidence = [
            item["ref"]
            for item in self.workshop.store.graph().records()
            if item["owner"] == Owner("task", task).value()
            and item["kind"] in {"observation", "content", "snapshot"}
        ]
        self.assertEqual({item["key"] for item in evidence}, {"observation", "content-0", "snapshot"})
        self.semantic(task, evidence=evidence)
        history = self.workshop.store.graph()
        review = self.workshop.state(task).reviews[-1]["id"]
        linked = [item["target"] for item in history.relations(anchor=review, kind="review.evidence")]
        self.assertCountEqual(linked, evidence)

    def test_review_rejects_blob_hash_and_unavailable_record_evidence_atomically(self) -> None:
        task = self.workshop.start("Keep review evidence within its grant")
        output = self.produce(task)
        unrelated = self.workshop.start("Private unrelated evidence")
        private = self.workshop.state(unrelated).created
        for evidence, code in (
            (output["ref"], "invalid"),
            (private, "not_found"),
            ({**private, "store": "0" * 32}, "not_found"),
            ({**private, "commit": "0" * 64}, "not_found"),
        ):
            with self.subTest(evidence=evidence):
                before = self.workshop.state(task)
                proof = self.workshop.store.graph().proof()
                with self.assertRaises(FairyError) as caught:
                    self.semantic(task, evidence=[evidence])
                self.assertEqual(caught.exception.code, code)
                after = self.workshop.state(task)
                self.assertEqual(self.workshop.store.graph().proof(), proof)
                self.assertEqual(
                    (after.seq, after.context, after.snapshot, after.reviews),
                    (before.seq, before.context, before.snapshot, before.reviews),
                )

    def test_review_accepts_captured_source_without_granting_its_proof_records(self) -> None:
        source = self.workshop.start("Source task")
        self.workshop.submit(source, {"op": "close", "outcome": "cancelled"})
        learning = self.workshop.submit(source, {"op": "learn"})
        child = learning["learning_task"]
        self.produce(child)
        criterion = self.workshop.state(child).spec["criteria"][0]["id"]
        self.semantic(child, criterion, evidence=[learning["source"]])
        proof = self.workshop.store.graph().proof()
        with self.assertRaises(FairyError) as caught:
            self.semantic(child, criterion, evidence=[learning["record"]])
        self.assertEqual(caught.exception.code, "not_found")
        self.assertEqual(self.workshop.store.graph().proof(), proof)

    def test_republication_and_returning_content_preserve_conflict(self) -> None:
        task = self.workshop.start("Work")
        self.prepare_task(task)
        self.refine(task)
        original = self.produce(task, "A")
        self.workshop.check(task, expected_context=self.workshop.state(task).context)
        self.semantic(task, verdict="fail")
        failed = self.workshop.state(task).reviews[-1]["id"]
        for alternate in (False, True):
            with self.subTest(alternate=alternate):
                if alternate:
                    self.produce(task, "B")
                self.publish(task, [original])
                self.semantic(task)
                with self.assertRaises(FairyError):
                    self.workshop.submit(
                        task,
                        {
                            "op": "close",
                            "outcome": "complete",
                            "expected_context": self.workshop.state(task).context,
                        },
                    )
                self.assertIn(failed, [item["id"] for item in self.workshop.state(task).active_reviews()])
        with Workshop(self.home) as reopened:
            self.assertFalse(reopened.state(task).complete())
        self.semantic(task, replaces=[failed])
        self.assertTrue(self.workshop.state(task).complete())

    def test_each_new_agreement_invalidates_prior_context_even_for_equal_values(self) -> None:
        task = self.workshop.start("Work")
        self.prepare_task(task)
        self.produce(task)
        self.workshop.check(task, expected_context=self.workshop.state(task).context)
        self.semantic(task, verdict="fail")
        state = self.workshop.state(task)
        command = {
            "op": "revise",
            "goal": state.spec["goal"],
            "criteria": state.spec["criteria"],
            "assumptions": state.spec["assumptions"],
            "reason": "Restate agreement",
            "expected_agreement": state.agreement,
        }
        self.workshop.submit(task, command)
        self.assertEqual(self.workshop.state(task).revision, state.revision + 1)
        self.assertEqual(self.workshop.state(task).active_reviews(), [])
        self.assertFalse(self.workshop.state(task).complete())
        self.workshop.submit(
            task,
            {**command, "goal": "Changed goal", "expected_agreement": self.workshop.state(task).agreement},
        )
        self.assertEqual(self.workshop.state(task).revision, state.revision + 2)
        self.assertEqual(self.workshop.state(task).active_reviews(), [])
        self.prepare_task(task)
        self.finish(task)

    def test_forwarded_answer_invalidates_even_unchanged_spec(self) -> None:
        task = self.workshop.start("Work")
        self.prepare_task(task)
        self.produce(task)
        self.workshop.check(task, expected_context=self.workshop.state(task).context)
        self.semantic(task)
        self.workshop.submit(
            task,
            {
                "op": "answer",
                "text": "Please reconsider",
                "kind": "context",
                "message_id": "fixture-input-" + str(self.workshop.state(task).seq),
                **(
                    {"reply_to": self.workshop.state(task).question["ref"]}
                    if self.workshop.state(task).question is not None
                    else {}
                ),
            },
        )
        self.assertFalse(self.workshop.state(task).complete())

    def test_observed_contract_must_match_durable_invocation(self) -> None:
        original = builtins()["content.check"]
        variants: list[dict[str, Any]] = [
            {"checked": None},
            {"checked": {"ref": "wrong", "checker": "nonempty", "parameters": {}}},
            {"checked": {"checker": "json"}},
            {"checked": {"parameters": {"text": "different"}}},
            {"verdict": "invalid"},
            {"basis": ""},
            {"basis": 1},
        ]
        for replacement in variants:
            with self.subTest(replacement=replacement):
                task = self.workshop.start(
                    "Work",
                    spec={
                        "criteria": [
                            {
                                "id": "usable",
                                "description": "Content is nonempty",
                                "checker": "nonempty",
                                "scope": "content",
                            }
                        ]
                    },
                )
                self.prepare_task(task)
                self.produce(task)
                self.workshop.register("content.check", original, replace=True)
                self.workshop.check(task, expected_context=self.workshop.state(task).context)
                prior = canonical(self.workshop.state(task).reviews)

                def malformed(
                    context: Context, parameters: dict[str, Any], changes: dict[str, Any] = replacement
                ) -> dict[str, Any]:
                    return {**original.handler(context, parameters), **changes}

                self.workshop.register(
                    "content.check", mock_capability("read", malformed, original), replace=True
                )
                with self.assertRaises(FairyError):
                    self.workshop.check(task, expected_context=self.workshop.state(task).context)
                self.assertEqual(canonical(self.workshop.state(task).reviews), prior)

    def test_mutated_arguments_cannot_redefine_checked_identity(self) -> None:
        task = self.workshop.start(
            "Work",
            spec={
                "criteria": [
                    {
                        "id": "usable",
                        "description": "Content is nonempty",
                        "checker": "nonempty",
                        "scope": "content",
                    }
                ]
            },
        )
        self.prepare_task(task)
        ref = self.produce(task)["ref"]
        original = builtins()["content.check"]

        def changed(context: Context, parameters: dict[str, Any]) -> dict[str, Any]:
            parameters["checker"] = "json"
            return original.handler(context, parameters)

        self.workshop.register("content.check", mock_capability("read", changed, original), replace=True)
        with self.assertRaises(FairyError):
            self.workshop.check(task, expected_context=self.workshop.state(task).context)
        state = self.workshop.state(task)
        self.assertFalse(state.reviews)
        self.assertEqual(list(state.calls.values())[-1]["parameters"]["checker"], "nonempty")
        self.assertEqual(state.snapshot["members"][0]["ref"], ref)

    def test_review_links_exact_observation_and_kernel_rejects_unbacked_review(self) -> None:
        task = self.workshop.start("Work")
        self.prepare_task(task)
        self.produce(task)
        self.workshop.check(task, expected_context=self.workshop.state(task).context)
        state = self.workshop.state(task)
        review = state.active_reviews()[0]
        call = state.calls[ref_key(review["call"])]
        self.assertEqual(call["result"]["checked"], call["parameters"])
        for changes in ({"call": "absent"}, {"basis": "Invented basis"}, {"verdict": "fail"}):
            with self.subTest(changes=changes), self.assertRaises(FairyError):
                admit_review(state, {**review, **changes, "replaces": []})
        forged = {**review, "id": state.seq + 1, "call": "absent", "replaces": [review["id"]]}
        state.reviews.append(forged)
        self.assertEqual(state.active_reviews(), [review])

    def test_validation_cannot_erase_failure_by_republishing_candidate(self) -> None:
        ref = self.workshop.library.propose(self.proposal())
        task = self.workshop.validation_task(ref)
        self.prepare_task(task)
        self.workshop.check(task, expected_context=self.workshop.state(task).context)
        self.semantic(task, "asset-fitness", "fail")
        report = self.produce(task, self.workshop.store.get(ref).decode("utf-8"), publish=False)
        candidate = {
            "ref": ref,
            "path": "candidate.json",
            "bytes": len(self.workshop.store.get(ref)),
            "media_type": "application/json",
        }
        self.publish(task, [candidate, report], roles=["candidate", "report"])
        with self.assertRaises(FairyError):
            self.workshop.submit(
                task,
                {"op": "close", "outcome": "complete", "expected_context": self.workshop.state(task).context},
            )
        with self.assertRaises(FairyError):
            self.workshop.library.adopt(ref, task)
        self.assertTrue(self.workshop.state(task).unresolved_failures())
        self.assertFalse(self.workshop.state(task).complete())
        self.assertEqual(self.workshop.library.status(ref), "candidate")

    def test_closed_effect_domain_and_failure_classification(self) -> None:
        for unsupported in ("delete", "send", "READ", "", "network"):
            with self.subTest(effect=unsupported):
                with self.assertRaises(FairyError):
                    mock_capability(unsupported, lambda _context, _parameters: {})
                before = self.task_ids()
                with self.assertRaises(FairyError):
                    self.workshop.start("Work", effects=[unsupported])
                self.assertEqual(self.task_ids(), before)
        effects: list[str] = []

        def invalid_result(_context: Context, _parameters: dict[str, Any]) -> dict[str, Any]:
            effects.append("performed")
            return {"outputs": [], "bad": object()}

        for effect in ("read", "reason", "write"):
            with self.subTest(effect=effect):
                task = self.workshop.start("Work")
                self.prepare_task(task)
                self.workshop.register("custom", mock_capability(effect, invalid_result), replace=True)
                result = self.workshop.invoke(
                    task, "custom", {}, expected_context=self.workshop.state(task).context
                )
                self.assertEqual(result["status"], "unknown" if effect == "write" else "error")
                if effect == "write":
                    count = len(effects)
                    with self.assertRaises(FairyError):
                        self.workshop.invoke(
                            task, "custom", {}, expected_context=self.workshop.state(task).context
                        )
                    self.assertEqual(len(effects), count)
                self.assertEqual(parse_json(canonical(result).decode("utf-8")), result)
